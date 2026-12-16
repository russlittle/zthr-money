from __future__ import annotations

import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from app.ledger_engine import MoneyLedgerEngine, fmt_usd, to_cents
from app.server import create_app_runtime, load_persona_scenario, make_handler


def test_exact_cents_and_negative_rejection():
    assert to_cents("12.345") == 1235
    assert fmt_usd(-500) == "-$5.00"
    eng = MoneyLedgerEngine(":memory:")
    with pytest.raises(ValueError):
        eng.set_account("baseline", "Bad", "-1.00", account_type="checking")
    with pytest.raises(ValueError):
        eng.add_entry("baseline", "Zero", "0.00", "2026-12-20")
    eng.close()


def test_walk_w01_jules_and_isolated_what_if():
    eng = MoneyLedgerEngine(":memory:")
    eng.set_account("baseline", "Jules Cash", "12.00", account_type="cash")
    eng.add_entry("baseline", "Bus pass", "8.00", "2026-12-18", kind="expense")
    lunch = eng.add_entry("baseline", "School lunch", "9.00", "2026-12-19", kind="expense")

    base_proj = eng.project_cashflow("baseline", start_date="2026-12-16", horizon_days=7)
    assert base_proj["tightest_day"]["projected_cents"] == -500
    assert base_proj["tightest_day"]["projected_usd"] == "-$5.00"
    assert base_proj["tone"] == "steady_alert"

    alt = eng.clone_scenario("baseline", "Drop lunch what-if")
    alt_id = alt["scenario_id"]
    eng._conn.execute("DELETE FROM entries WHERE scenario_id = ? AND label = ?", (alt_id, lunch["label"]))
    eng._conn.commit()

    alt_proj = eng.project_cashflow(alt_id, start_date="2026-12-16", horizon_days=7)
    assert alt_proj["tightest_day"]["projected_cents"] == 400
    assert alt_proj["tightest_day"]["projected_usd"] == "$4.00"

    # Baseline must remain -$5.00 untouched
    base_again = eng.project_cashflow("baseline", start_date="2026-12-16", horizon_days=7)
    assert base_again["tightest_day"]["projected_cents"] == -500
    eng.close()


def test_identical_purchases_price_creep_and_paycheck_drop():
    eng = MoneyLedgerEngine(":memory:")
    eng.set_account("baseline", "Checking", "100.00", account_type="checking")
    eng.add_entry("baseline", "Coffee", "4.50", "2026-12-17", kind="expense")
    eng.add_entry("baseline", "Coffee", "4.50", "2026-12-17", kind="expense")
    eng.add_entry("baseline", "Paycheck", "300.00", "2026-12-19", kind="income", is_expected_paycheck=True)
    eng.add_entry("baseline", "Internet", "65.00", "2026-12-21", kind="bill", prior_amount_usd="55.00")

    with_pay = eng.project_cashflow("baseline", start_date="2026-12-16", horizon_days=10)
    assert with_pay["ending_cents"] == 32600  # 100 - 9 + 300 - 65
    assert len(with_pay["price_creep_alerts"]) == 1
    assert with_pay["price_creep_alerts"][0]["increase_usd"] == "$10.00"

    no_pay = eng.project_cashflow(
        "baseline",
        start_date="2026-12-16",
        horizon_days=10,
        exclude_expected_paychecks=True,
        hypothetical_purchase={"label": "Winter Boots", "amount_usd": "40.00", "due_date": "2026-12-20"},
    )
    assert no_pay["ending_cents"] == -1400  # 100 - 9 - 40 - 65 = -$14.00
    assert no_pay["tightest_day"]["projected_usd"] == "-$14.00"
    eng.close()


def test_debt_payoff_avalanche_vs_snowball():
    eng = MoneyLedgerEngine(":memory:")
    eng.set_account("baseline", "High APR Card", "1200.00", account_type="credit_card", apr_bps=2400, min_due_usd="35.00")
    eng.set_account("baseline", "Small Loan", "400.00", account_type="loan", apr_bps=600, min_due_usd="25.00")
    res = eng.compare_payoff_paths("baseline", extra_monthly_usd="150.00")
    assert res["has_debt"] is True
    assert res["avalanche"]["total_interest_cents"] <= res["snowball"]["total_interest_cents"]
    eng.close()


def test_all_30_household_personas_and_live_http_ui(tmp_path: Path):
    rt = create_app_runtime(tmp_path / "money.db")
    assert len(rt["personas"]) == 30
    for p in rt["personas"]:
        sc = load_persona_scenario(rt, p["id"])
        proj = rt["engine"].project_cashflow(sc["scenario_id"], horizon_days=30)
        assert proj["plain_answer"]
        assert proj["next_step"]
        assert len(proj["math_trail"]) >= 1

    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(rt))
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        html = urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5).read().decode("utf-8")
        assert "ZTHR Money" in html
        assert "data-help=\"help-whatif\"" in html
        assert "Remove expected paychecks" in html

        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/money/project",
            data=json.dumps({"scenario_id": "baseline", "exclude_expected_paychecks": True}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        proj = json.loads(urllib.request.urlopen(req, timeout=5).read().decode("utf-8"))
        assert proj["tightest_day"]["projected_usd"] == "-$55.00"
    finally:
        srv.shutdown()
        rt["engine"].close()
