from __future__ import annotations

import json
import os
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from app.ledger_engine import MoneyLedgerEngine
from app.ui import HTML_PAGE
from blocks.deterministic_sandwich import DeterministicSandwich
from blocks.unforgettable_memory import UnforgettableMemoryEngine

ROOT_DIR = Path(__file__).resolve().parent.parent
INTENT_PATH = ROOT_DIR / "intent" / "ZTHR-Money-Intent-v1.6.json"
DB_PATH = Path(os.environ.get("ZTHR_MONEY_DB", str(ROOT_DIR / "zthr_money.db")))


def _load_public_personas() -> list[dict[str, Any]]:
    if not INTENT_PATH.is_file():
        return []
    data = json.loads(INTENT_PATH.read_text(encoding="utf-8"))
    return list(data.get("personas", []))


def create_app_runtime(db_path: str | Path | None = None) -> dict[str, Any]:
    engine = MoneyLedgerEngine(db_path or DB_PATH)
    memory = UnforgettableMemoryEngine(seed_core=True)
    memory.pin_rule(
        memory_id="mem:money-exact-cents",
        title="Exact-Cent Math & Zero Celebratory Deficits",
        rule_logic="Compute all cashflow with exact integer cents and never show celebratory copy for a negative balance.",
        scope="all_agents",
        kind="invariant",
        enforcement_mode="auto_inject",
    )
    sandwich = DeterministicSandwich()

    # Seed baseline household with realistic sample cashflow if empty
    proj = engine.project_cashflow("baseline")
    if proj["opening_cents"] == 0 and len(proj["math_trail"]) <= 1:
        today = date.today()
        engine.set_account("baseline", "Household Checking", "420.00", account_type="checking", account_id="chk_main")
        engine.add_entry("baseline", "Rent", "380.00", (today + timedelta(days=4)).isoformat(), kind="bill", account_id="chk_main")
        engine.add_entry("baseline", "Expected Paycheck", "650.00", (today + timedelta(days=7)).isoformat(), kind="income", account_id="chk_main", is_expected_paycheck=True)
        engine.add_entry("baseline", "Electric & Water", "95.00", (today + timedelta(days=10)).isoformat(), kind="bill", account_id="chk_main")

    return {"engine": engine, "memory": memory, "sandwich": sandwich, "personas": _load_public_personas()}


def load_persona_scenario(runtime: dict[str, Any], persona_id: str) -> dict[str, Any]:
    engine: MoneyLedgerEngine = runtime["engine"]
    personas: list[dict[str, Any]] = runtime["personas"]
    p = next((x for x in personas if x.get("id") == persona_id), None)
    if not p:
        raise ValueError(f"Persona not found: {persona_id}")
    sid = f"persona:{persona_id.lower()}"
    sc = engine.create_scenario(f"{p['id']}: {p['name']}", scenario_id=sid, is_baseline=False)
    today = date.today()
    opening = max(0.0, float(p.get("opening_liquid_usd", 0) or 0))
    engine.set_account(sid, f"{p['name']} Liquid Cash", f"{opening:.2f}", account_type="checking", account_id=f"acc_{persona_id.lower()}")
    monthly_in = float(p.get("typical_monthly_cash_in_usd", 0) or 0)
    if monthly_in > 0:
        half = round(monthly_in / 2.0, 2)
        engine.add_entry(sid, "Expected Paycheck 1", f"{half:.2f}", (today + timedelta(days=5)).isoformat(), kind="income", is_expected_paycheck=True)
        engine.add_entry(sid, "Expected Paycheck 2", f"{half:.2f}", (today + timedelta(days=19)).isoformat(), kind="income", is_expected_paycheck=True)
        est_bill = round(max(5.0, opening * 0.7 + monthly_in * 0.35), 2)
        engine.add_entry(sid, "Essential Bills & Groceries", f"{est_bill:.2f}", (today + timedelta(days=3)).isoformat(), kind="bill")
    return sc


def make_handler(runtime: dict[str, Any]):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, ctype: str = "application/json") -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, obj: Any) -> None:
            self._send(code, json.dumps(obj).encode("utf-8"), "application/json")

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            raw = self.rfile.read(min(length, 512 * 1024)).decode("utf-8") if length > 0 else "{}"
            return json.loads(raw or "{}")

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)
            engine: MoneyLedgerEngine = runtime["engine"]

            if path in ("/healthz", "/readyz"):
                return self._json(200, {"ok": True, "service": "zthr-money", "exact_cents": True})
            if path == "/" or path == "/index.html":
                return self._send(200, HTML_PAGE.encode("utf-8"), "text/html; charset=utf-8")
            if path == "/api/money/personas":
                summaries = [
                    {
                        "id": p.get("id"),
                        "name": p.get("name"),
                        "situation": p.get("situation"),
                        "opening_liquid_usd": p.get("opening_liquid_usd"),
                        "question": p.get("question"),
                    }
                    for p in runtime["personas"]
                ]
                return self._json(200, {"count": len(summaries), "personas": summaries})
            if path == "/api/money/export":
                sid = qs.get("scenario_id", ["baseline"])[0]
                return self._json(200, engine.export_full_packet(sid))
            if path == "/api/money/payoff":
                sid = qs.get("scenario_id", ["baseline"])[0]
                extra = qs.get("extra_monthly_usd", ["100"])[0]
                return self._json(200, engine.compare_payoff_paths(sid, extra))
            return self._json(404, {"error": f"Not found: {path}"})

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            engine: MoneyLedgerEngine = runtime["engine"]
            try:
                if path == "/api/money/project":
                    data = self._read_json()
                    res = engine.project_cashflow(
                        str(data.get("scenario_id") or "baseline"),
                        start_date=data.get("start_date"),
                        horizon_days=int(data.get("horizon_days", 30)),
                        exclude_expected_paychecks=bool(data.get("exclude_expected_paychecks", False)),
                        delay_paychecks_days=int(data.get("delay_paychecks_days", 0)),
                        hypothetical_purchase=data.get("hypothetical_purchase"),
                    )
                    return self._json(200, res)
                if path == "/api/money/entries":
                    data = self._read_json()
                    res = engine.add_entry(
                        str(data.get("scenario_id") or "baseline"),
                        str(data.get("label") or "Item"),
                        data.get("amount_usd", 0),
                        str(data.get("due_date") or date.today().isoformat()),
                        kind=str(data.get("kind") or "expense"),
                        is_expected_paycheck=bool(data.get("is_expected_paycheck", False)),
                    )
                    return self._json(201, res)
                if path.startswith("/api/money/personas/") and path.endswith("/load"):
                    pid = path.split("/")[4]
                    sc = load_persona_scenario(runtime, pid)
                    return self._json(200, sc)
                return self._json(404, {"error": f"Not found: {path}"})
            except Exception as exc:
                return self._json(400, {"error": str(exc)})

    return Handler


def main() -> None:
    port = int(os.environ.get("PORT", "8080"))
    runtime = create_app_runtime()
    srv = ThreadingHTTPServer(("0.0.0.0", port), make_handler(runtime))
    print(f"ZTHR Money listening on http://0.0.0.0:{port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
