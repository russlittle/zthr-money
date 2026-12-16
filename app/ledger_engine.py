from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


def to_cents(amount_usd: float | int | str | Decimal) -> int:
    """Convert a dollar amount to exact integer cents using ROUND_HALF_UP."""
    d = Decimal(str(amount_usd)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int(d * 100)


def fmt_usd(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    abs_c = abs(int(cents))
    return f"{sign}${abs_c // 100:,}.{abs_c % 100:02d}"


def _clamp_day(year: int, month: int, day: int) -> date:
    """Handle awkward dates (M08: e.g., 31st in Feb/Apr -> last valid day of month)."""
    import calendar

    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(max(1, day), last_day))


@dataclass(frozen=True)
class LedgerEntry:
    entry_id: str
    scenario_id: str
    account_id: str
    kind: str  # "income" | "expense" | "bill" | "future_expense" | "tax_paid"
    label: str
    amount_cents: int
    due_date: str  # YYYY-MM-DD
    category: str
    recurring_day: int | None
    is_expected_paycheck: bool
    is_active: bool
    created_at: str


class MoneyLedgerEngine:
    """
    ZTHR Money Exact-Cent Cashflow & Household Ledger Engine.
    Zero bank login required. Zero floating-point math. Supports isolated what-if
    scenarios, paycheck-drop stress tests, identical purchases (M11), price-creep
    detection (M09), and full cent-by-cent math trails (M31).
    """

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self.db_path = str(db_path)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def close(self) -> None:
        self._conn.close()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS scenarios (
                scenario_id        TEXT PRIMARY KEY,
                name               TEXT NOT NULL,
                is_baseline        INTEGER NOT NULL DEFAULT 0,
                last_checked_at    TEXT,
                stale_gap_days     INTEGER NOT NULL DEFAULT 0,
                created_at         TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS accounts (
                account_id     TEXT PRIMARY KEY,
                scenario_id    TEXT NOT NULL,
                name           TEXT NOT NULL,
                account_type   TEXT NOT NULL, -- checking | cash | savings | credit_card | loan
                balance_cents  INTEGER NOT NULL,
                apr_bps        INTEGER NOT NULL DEFAULT 0,
                min_due_cents  INTEGER NOT NULL DEFAULT 0,
                balance_known  INTEGER NOT NULL DEFAULT 1,
                updated_at     TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS entries (
                entry_id              TEXT PRIMARY KEY,
                scenario_id           TEXT NOT NULL,
                account_id            TEXT NOT NULL,
                kind                  TEXT NOT NULL,
                label                 TEXT NOT NULL,
                amount_cents          INTEGER NOT NULL,
                due_date              TEXT NOT NULL,
                category              TEXT NOT NULL DEFAULT '',
                recurring_day         INTEGER,
                is_expected_paycheck  INTEGER NOT NULL DEFAULT 0,
                is_active             INTEGER NOT NULL DEFAULT 1,
                prior_amount_cents    INTEGER,
                created_at            TEXT NOT NULL
            );
            """
        )
        self._conn.commit()
        if not self.list_scenarios():
            self.create_scenario("Baseline Household", scenario_id="baseline", is_baseline=True)

    def create_scenario(
        self,
        name: str,
        *,
        scenario_id: str | None = None,
        is_baseline: bool = False,
        stale_gap_days: int = 0,
    ) -> dict[str, Any]:
        sid = scenario_id or f"sc:{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc).isoformat()
        self._conn.execute(
            """INSERT OR REPLACE INTO scenarios (scenario_id, name, is_baseline, last_checked_at, stale_gap_days, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (sid, name.strip() or "Scenario", 1 if is_baseline else 0, now, int(stale_gap_days), now),
        )
        self._conn.commit()
        return {"scenario_id": sid, "name": name, "is_baseline": is_baseline, "stale_gap_days": int(stale_gap_days)}

    def clone_scenario(self, source_scenario_id: str, new_name: str) -> dict[str, Any]:
        """Create an isolated what-if scenario without mutating the baseline (W01)."""
        new_sc = self.create_scenario(new_name, is_baseline=False)
        new_sid = new_sc["scenario_id"]
        now = datetime.now(timezone.utc).isoformat()
        for acc in self._conn.execute("SELECT * FROM accounts WHERE scenario_id = ?", (source_scenario_id,)).fetchall():
            self._conn.execute(
                """INSERT INTO accounts (account_id, scenario_id, name, account_type, balance_cents, apr_bps, min_due_cents, balance_known, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (f"acc:{uuid.uuid4().hex[:8]}", new_sid, acc["name"], acc["account_type"], acc["balance_cents"], acc["apr_bps"], acc["min_due_cents"], acc["balance_known"], now),
            )
        for ent in self._conn.execute("SELECT * FROM entries WHERE scenario_id = ?", (source_scenario_id,)).fetchall():
            self._conn.execute(
                """INSERT INTO entries (entry_id, scenario_id, account_id, kind, label, amount_cents, due_date, category, recurring_day, is_expected_paycheck, is_active, prior_amount_cents, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (f"ent:{uuid.uuid4().hex[:8]}", new_sid, ent["account_id"], ent["kind"], ent["label"], ent["amount_cents"], ent["due_date"], ent["category"], ent["recurring_day"], ent["is_expected_paycheck"], ent["is_active"], ent["prior_amount_cents"], now),
            )
        self._conn.commit()
        return new_sc

    def list_scenarios(self) -> list[dict[str, Any]]:
        rows = self._conn.execute("SELECT * FROM scenarios ORDER BY is_baseline DESC, created_at ASC").fetchall()
        return [dict(r) for r in rows]

    def set_account(
        self,
        scenario_id: str,
        name: str,
        balance_usd: float | int | str | Decimal,
        *,
        account_type: str = "checking",
        account_id: str | None = None,
        apr_bps: int = 0,
        min_due_usd: float | int | str = 0,
        balance_known: bool = True,
    ) -> dict[str, Any]:
        aid = account_id or f"acc:{uuid.uuid4().hex[:8]}"
        bal_cents = to_cents(balance_usd)
        min_cents = to_cents(min_due_usd)
        if bal_cents < 0 and account_type in {"checking", "cash", "savings"}:
            raise ValueError("Liquid account opening balance cannot be negative; record obligations as bills/debt.")
        now = datetime.now(timezone.utc).isoformat()
        self._conn.execute(
            """INSERT OR REPLACE INTO accounts (account_id, scenario_id, name, account_type, balance_cents, apr_bps, min_due_cents, balance_known, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (aid, scenario_id, name.strip(), account_type, bal_cents, int(apr_bps), min_cents, 1 if balance_known else 0, now),
        )
        self._conn.commit()
        return {"account_id": aid, "scenario_id": scenario_id, "name": name.strip(), "account_type": account_type, "balance_cents": bal_cents, "balance_usd": fmt_usd(bal_cents), "balance_known": balance_known}

    def add_entry(
        self,
        scenario_id: str,
        label: str,
        amount_usd: float | int | str | Decimal,
        due_date: str,
        *,
        kind: str = "expense",
        account_id: str = "default",
        category: str = "",
        recurring_day: int | None = None,
        is_expected_paycheck: bool = False,
        prior_amount_usd: float | int | str | Decimal | None = None,
    ) -> dict[str, Any]:
        """Add an entry. Preserves identical purchases on the same date (M11) with unique entry_id."""
        cents = to_cents(amount_usd)
        if cents <= 0:
            raise ValueError("Entry amount must be strictly positive (> $0.00).")
        if kind not in {"income", "expense", "bill", "future_expense", "tax_paid"}:
            raise ValueError(f"Unsupported entry kind: {kind}")
        date.fromisoformat(due_date)
        eid = f"ent:{uuid.uuid4().hex[:8]}"
        prior_cents = to_cents(prior_amount_usd) if prior_amount_usd is not None else None
        now = datetime.now(timezone.utc).isoformat()
        self._conn.execute(
            """INSERT INTO entries (entry_id, scenario_id, account_id, kind, label, amount_cents, due_date, category, recurring_day, is_expected_paycheck, is_active, prior_amount_cents, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)""",
            (eid, scenario_id, account_id, kind, label.strip(), cents, due_date, category.strip(), recurring_day, 1 if is_expected_paycheck else 0, prior_cents, now),
        )
        self._conn.commit()
        return {"entry_id": eid, "scenario_id": scenario_id, "label": label.strip(), "kind": kind, "amount_cents": cents, "amount_usd": fmt_usd(cents), "due_date": due_date}

    def set_entry_active(self, entry_id: str, active: bool) -> dict[str, Any]:
        cur = self._conn.execute("UPDATE entries SET is_active = ? WHERE entry_id = ?", (1 if active else 0, entry_id))
        self._conn.commit()
        if cur.rowcount == 0:
            raise ValueError(f"Entry not found: {entry_id}")
        return {"entry_id": entry_id, "is_active": active}

    def remove_entry(self, entry_id: str) -> None:
        self._conn.execute("DELETE FROM entries WHERE entry_id = ?", (entry_id,))
        self._conn.commit()

    def project_cashflow(
        self,
        scenario_id: str = "baseline",
        *,
        start_date: str | None = None,
        horizon_days: int = 30,
        exclude_expected_paychecks: bool = False,
        delay_paychecks_days: int = 0,
        hypothetical_purchase: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Compute exact-cent day-by-day cashflow, tightest day (M04), paycheck-drop
        impact (M05), purchase tradeoff (M15), price creep alerts (M09), and full
        cent-by-cent math trail (M31).
        """
        start = date.fromisoformat(start_date) if start_date else date.today()
        horizon = max(1, min(180, int(horizon_days)))
        end = start + timedelta(days=horizon)

        sc_row = self._conn.execute("SELECT * FROM scenarios WHERE scenario_id = ?", (scenario_id,)).fetchone()
        if not sc_row:
            raise ValueError(f"Scenario not found: {scenario_id}")

        accounts = [dict(r) for r in self._conn.execute("SELECT * FROM accounts WHERE scenario_id = ?", (scenario_id,)).fetchall()]
        liquid_accounts = [a for a in accounts if a["account_type"] in {"checking", "cash", "savings"}]
        debt_accounts = [a for a in accounts if a["account_type"] in {"credit_card", "loan"}]

        unknown_balances = any(a["balance_known"] == 0 for a in liquid_accounts)
        opening_cents = sum(int(a["balance_cents"]) for a in liquid_accounts)

        raw_entries = [
            dict(r)
            for r in self._conn.execute(
                "SELECT * FROM entries WHERE scenario_id = ? AND is_active = 1 ORDER BY due_date ASC, created_at ASC",
                (scenario_id,),
            ).fetchall()
        ]

        # Build dated events inside [start, end]
        events_by_day: dict[str, list[dict[str, Any]]] = {}
        price_creep_alerts: list[dict[str, Any]] = []
        tax_paid_cents = 0

        for e in raw_entries:
            if e["prior_amount_cents"] is not None and int(e["amount_cents"]) > int(e["prior_amount_cents"]):
                diff = int(e["amount_cents"]) - int(e["prior_amount_cents"])
                price_creep_alerts.append({
                    "entry_id": e["entry_id"],
                    "label": e["label"],
                    "prior_usd": fmt_usd(int(e["prior_amount_cents"])),
                    "current_usd": fmt_usd(int(e["amount_cents"])),
                    "increase_usd": fmt_usd(diff),
                })

            if e["kind"] == "tax_paid":
                tax_paid_cents += int(e["amount_cents"])

            is_pay = bool(e["is_expected_paycheck"])
            if is_pay and exclude_expected_paychecks:
                continue

            ev_date = date.fromisoformat(e["due_date"])
            if is_pay and delay_paychecks_days > 0:
                ev_date = ev_date + timedelta(days=int(delay_paychecks_days))

            if start <= ev_date <= end:
                ds = ev_date.isoformat()
                signed = int(e["amount_cents"]) if e["kind"] == "income" else -int(e["amount_cents"])
                events_by_day.setdefault(ds, []).append({
                    "entry_id": e["entry_id"],
                    "label": e["label"],
                    "kind": e["kind"],
                    "signed_cents": signed,
                    "usd": fmt_usd(signed),
                    "is_expected_paycheck": is_pay,
                })

        if hypothetical_purchase:
            p_cents = to_cents(hypothetical_purchase.get("amount_usd", 0))
            p_date = str(hypothetical_purchase.get("due_date") or start.isoformat())
            p_label = str(hypothetical_purchase.get("label") or "Planned purchase").strip()
            if p_cents > 0:
                events_by_day.setdefault(p_date, []).append({
                    "entry_id": "hypothetical",
                    "label": p_label,
                    "kind": "hypothetical_purchase",
                    "signed_cents": -p_cents,
                    "usd": fmt_usd(-p_cents),
                    "is_expected_paycheck": False,
                })

        # Walk day by day from start to end
        running = opening_cents
        timeline: list[dict[str, Any]] = []
        math_trail: list[dict[str, Any]] = [
            {"step": 0, "date": start.isoformat(), "event": "Opening liquid balance", "delta_cents": opening_cents, "running_cents": running, "running_usd": fmt_usd(running)}
        ]
        tightest_day: dict[str, Any] = {"date": start.isoformat(), "projected_cents": running, "projected_usd": fmt_usd(running)}

        step_num = 0
        for offset in range(horizon + 1):
            cur = start + timedelta(days=offset)
            ds = cur.isoformat()
            day_events = events_by_day.get(ds, [])
            for ev in day_events:
                step_num += 1
                running += int(ev["signed_cents"])
                math_trail.append({
                    "step": step_num,
                    "date": ds,
                    "event": ev["label"],
                    "kind": ev["kind"],
                    "delta_cents": ev["signed_cents"],
                    "delta_usd": ev["usd"],
                    "running_cents": running,
                    "running_usd": fmt_usd(running),
                })
            if running < int(tightest_day["projected_cents"]):
                tightest_day = {"date": ds, "projected_cents": running, "projected_usd": fmt_usd(running)}
            timeline.append({"date": ds, "end_of_day_cents": running, "end_of_day_usd": fmt_usd(running), "events": day_events})

        tight_cents = int(tightest_day["projected_cents"])
        # UX01: Calm, plain-English answer first; never celebratory for a deficit; handle unknown balances honestly
        if unknown_balances:
            tone = "cautious"
            plain_answer = f"Some account balances are marked unknown. Known cash reaches a low of {fmt_usd(tight_cents)} on {tightest_day['date']}."
            next_step = "Confirm your current checking or cash balance to tighten this estimate."
        elif int(sc_row["stale_gap_days"]) >= 14:
            tone = "calm_welcome"
            plain_answer = f"Welcome back. Based on recorded items, your tightest day is {tightest_day['date']} at {fmt_usd(tight_cents)}."
            next_step = "Review your current balance and any bills that changed while you were away."
        elif tight_cents < 0:
            tone = "steady_alert"
            shortfall = abs(tight_cents)
            plain_answer = f"Wait or adjust: your tightest day is {tightest_day['date']}, when cash dips {fmt_usd(shortfall)} below zero ({fmt_usd(tight_cents)})."
            next_step = f"Free up or delay {fmt_usd(shortfall)} before {tightest_day['date']}, or test dropping a flexible item."
        else:
            tone = "clear"
            plain_answer = f"Covered: you stay positive through {end.isoformat()}, with {fmt_usd(tight_cents)} left on your tightest day ({tightest_day['date']})."
            next_step = "Try a purchase or toggle off an expected paycheck to test your cushion."

        return {
            "scenario_id": scenario_id,
            "scenario_name": sc_row["name"],
            "tone": tone,
            "plain_answer": plain_answer,
            "next_step": next_step,
            "opening_cents": opening_cents,
            "opening_usd": fmt_usd(opening_cents),
            "ending_cents": running,
            "ending_usd": fmt_usd(running),
            "tightest_day": tightest_day,
            "exclude_expected_paychecks": exclude_expected_paychecks,
            "delay_paychecks_days": delay_paychecks_days,
            "tax_paid_cents": tax_paid_cents,
            "tax_paid_usd": fmt_usd(tax_paid_cents),
            "price_creep_alerts": price_creep_alerts,
            "debt_accounts": debt_accounts,
            "timeline": timeline,
            "math_trail": math_trail,
        }

    def compare_payoff_paths(self, scenario_id: str = "baseline", extra_monthly_usd: float | str = 100) -> dict[str, Any]:
        """M20: Compare Avalanche (highest APR) vs Snowball (smallest balance) debt payoff."""
        debts = [
            dict(r)
            for r in self._conn.execute(
                "SELECT account_id, name, balance_cents, apr_bps, min_due_cents FROM accounts WHERE scenario_id = ? AND account_type IN ('credit_card', 'loan') AND balance_cents > 0",
                (scenario_id,),
            ).fetchall()
        ]
        extra_cents = max(0, to_cents(extra_monthly_usd))
        if not debts:
            return {"has_debt": False, "avalanche": None, "snowball": None, "note": "No active debt accounts in this scenario."}

        def _simulate(strategy: str) -> dict[str, Any]:
            items = [{"name": d["name"], "bal": int(d["balance_cents"]), "apr": int(d["apr_bps"]), "min": max(2500, int(d["min_due_cents"]))} for d in debts]
            months = 0
            total_interest = 0
            while any(x["bal"] > 0 for x in items) and months < 240:
                months += 1
                for x in items:
                    if x["bal"] > 0:
                        interest = (x["bal"] * x["apr"] + 600_000) // 1_200_000  # monthly bps exact integer rounding
                        x["bal"] += interest
                        total_interest += interest
                        pay = min(x["bal"], x["min"])
                        x["bal"] -= pay
                rem_extra = extra_cents
                order = sorted(
                    [x for x in items if x["bal"] > 0],
                    key=(lambda x: (-x["apr"], x["bal"])) if strategy == "avalanche" else (lambda x: (x["bal"], -x["apr"])),
                )
                for x in order:
                    if rem_extra <= 0:
                        break
                    pay = min(x["bal"], rem_extra)
                    x["bal"] -= pay
                    rem_extra -= pay
            return {"strategy": strategy, "months_to_payoff": months, "total_interest_cents": total_interest, "total_interest_usd": fmt_usd(total_interest)}

        av = _simulate("avalanche")
        sb = _simulate("snowball")
        return {
            "has_debt": True,
            "extra_monthly_usd": fmt_usd(extra_cents),
            "avalanche": av,
            "snowball": sb,
            "interest_saved_by_avalanche_usd": fmt_usd(max(0, sb["total_interest_cents"] - av["total_interest_cents"])),
        }

    def export_full_packet(self, scenario_id: str = "baseline") -> dict[str, Any]:
        """M28 / M30: Export all user data & projections cleanly with zero lock-in."""
        sc = self._conn.execute("SELECT * FROM scenarios WHERE scenario_id = ?", (scenario_id,)).fetchone()
        accounts = [dict(r) for r in self._conn.execute("SELECT * FROM accounts WHERE scenario_id = ?", (scenario_id,)).fetchall()]
        entries = [dict(r) for r in self._conn.execute("SELECT * FROM entries WHERE scenario_id = ?", (scenario_id,)).fetchall()]
        proj = self.project_cashflow(scenario_id)
        payload = {"schema": "zthr.money.export/1.6", "scenario": dict(sc) if sc else None, "accounts": accounts, "entries": entries, "projection": proj}
        payload["sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        return payload
