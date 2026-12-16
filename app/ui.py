from __future__ import annotations

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>ZTHR Money — Plain-Answer Household Cashflow</title>
  <style>
    :root {
      --bg: #f8f6f2;
      --surface: #ffffff;
      --ink: #1e242b;
      --muted: #5a6470;
      --border: #dfd9ce;
      --accent: #1d5b4c;
      --accent-soft: #e6f2ee;
      --warn: #8c4a14;
      --warn-soft: #fdf2e6;
      --radius: 12px;
      --font: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }
    @media (prefers-reduced-motion: reduce) {
      * { transition: none !important; animation: none !important; }
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: var(--font);
      line-height: 1.5;
    }
    header {
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      padding: 16px 24px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .brand { font-size: 1.2rem; font-weight: 700; display: flex; align-items: center; gap: 10px; }
    .badge {
      font-size: 0.78rem; font-weight: 600; padding: 4px 10px; border-radius: 999px;
      background: var(--accent-soft); color: var(--accent);
    }
    main { max-width: 1080px; margin: 24px auto; padding: 0 20px 60px; display: grid; gap: 20px; }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px 22px;
      position: relative;
    }
    .card-head {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 12px;
    }
    .card-title { margin: 0; font-size: 1.05rem; font-weight: 700; }
    .help-btn {
      min-width: 44px; min-height: 44px;
      width: 44px; height: 44px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      font-size: 1.1rem;
      font-weight: 700;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }
    .help-btn:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible {
      outline: 3px solid #0b57d0;
      outline-offset: 2px;
    }
    .help-box {
      display: none;
      margin: 8px 0 14px;
      padding: 12px 14px;
      background: #f2f4f7;
      border-left: 4px solid var(--accent);
      border-radius: 6px;
      font-size: 0.92rem;
    }
    .help-box.open { display: block; }
    .answer-banner {
      padding: 18px 20px;
      border-radius: 10px;
      background: var(--accent-soft);
      border: 1px solid #bfd9d1;
    }
    .answer-banner.steady_alert, .answer-banner.cautious {
      background: var(--warn-soft);
      border-color: #ebc9a8;
    }
    .answer-main { font-size: 1.25rem; font-weight: 700; margin: 0 0 6px; }
    .answer-next { margin: 0; color: var(--muted); font-size: 0.98rem; }
    .kpis {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 12px;
      margin-top: 16px;
    }
    .kpi {
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px 14px;
      background: #fcfbf9;
    }
    .kpi-label { font-size: 0.82rem; color: var(--muted); }
    .kpi-val { font-size: 1.3rem; font-weight: 700; font-variant-numeric: tabular-nums; margin-top: 4px; }
    .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 20px; }
    label { display: block; font-size: 0.88rem; font-weight: 600; margin-bottom: 4px; }
    input, select {
      width: 100%;
      min-height: 44px;
      padding: 8px 12px;
      border: 1px solid #bfc6ce;
      border-radius: 8px;
      font-size: 0.96rem;
      font-family: inherit;
      background: #fff;
    }
    .row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 12px; }
    .btn {
      min-height: 44px;
      padding: 10px 16px;
      border-radius: 8px;
      border: 1px solid var(--accent);
      background: var(--accent);
      color: #fff;
      font-weight: 600;
      font-size: 0.95rem;
      cursor: pointer;
    }
    .btn.secondary {
      background: #fff;
      color: var(--ink);
      border-color: var(--border);
    }
    .toggle-wrap {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 10px 12px;
      border: 1px solid var(--border);
      border-radius: 8px;
      background: #fcfbf9;
      margin-bottom: 12px;
      min-height: 48px;
    }
    .toggle-wrap input[type="checkbox"] { width: 22px; height: 22px; min-height: 22px; margin: 0; }
    table { width: 100%; border-collapse: collapse; font-size: 0.92rem; font-variant-numeric: tabular-nums; }
    th, td { text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); }
    th { font-size: 0.82rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }
    .num { text-align: right; font-family: var(--mono); }
    .neg { color: var(--warn); font-weight: 700; }
    .pos { color: var(--accent); font-weight: 600; }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <span>ZTHR Money</span>
      <span class="badge">Zero Sign-In · Offline-First · Exact Cents</span>
    </div>
    <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
      <select id="personaSelect" aria-label="Load a household persona scenario" style="width:auto; min-width:260px;"></select>
      <button class="btn secondary" id="exportBtn" type="button">Export My Data (JSON)</button>
      <button class="help-btn" type="button" aria-label="Help for navigation and ZTHR Money overview" data-help="help-nav">ⓘ</button>
    </div>
  </header>

  <main>
    <div id="help-nav" class="help-box" role="region" aria-label="Navigation help">
      <strong>How ZTHR Money works:</strong> No bank login or AI is required. Pick any household persona at the top (or enter your own balances), test a purchase, toggle off an expected paycheck, and inspect every cent of the math below. Clicking any ⓘ button opens inline help for that section.
    </div>

    <!-- Warm First Screen (UX01): One answer, one next step -->
    <section class="card" aria-labelledby="answer-heading">
      <div class="card-head">
        <h2 id="answer-heading" class="card-title">Where You Stand</h2>
        <button class="help-btn" type="button" aria-label="Help for Where You Stand answer" data-help="help-answer">ⓘ</button>
      </div>
      <div id="help-answer" class="help-box">
        Shows your plain-English cashflow answer first, your opening liquid cash, and the single tightest day across the next 30 days. Deficits are never celebrated.
      </div>
      <div id="answerBanner" class="answer-banner">
        <p id="plainAnswer" class="answer-main">Loading cashflow...</p>
        <p id="nextStep" class="answer-next"></p>
      </div>
      <div class="kpis">
        <div class="kpi"><div class="kpi-label">Opening Liquid Cash</div><div id="kpiOpening" class="kpi-val">—</div></div>
        <div class="kpi"><div class="kpi-label">Tightest Day</div><div id="kpiTightDate" class="kpi-val">—</div></div>
        <div class="kpi"><div class="kpi-label">Tightest Balance</div><div id="kpiTightBal" class="kpi-val">—</div></div>
        <div class="kpi"><div class="kpi-label">30-Day Ending Cash</div><div id="kpiEnding" class="kpi-val">—</div></div>
      </div>
    </section>

    <div class="grid-2">
      <!-- Try a Purchase & Paycheck Stress Test (M04, M05, M15) -->
      <section class="card" aria-labelledby="whatif-heading">
        <div class="card-head">
          <h2 id="whatif-heading" class="card-title">Try a Purchase &amp; Paycheck Stress Test</h2>
          <button class="help-btn" type="button" aria-label="Help for Try a Purchase and Paycheck Stress Test" data-help="help-whatif">ⓘ</button>
        </div>
        <div id="help-whatif" class="help-box">
          Test a planned purchase or toggle off expected paychecks without changing your saved baseline. Useful for checking if you can survive a late paycheck (M05).
        </div>

        <label class="toggle-wrap" for="dropPaycheckChk">
          <input id="dropPaycheckChk" type="checkbox" />
          <span><strong>Remove expected paychecks</strong> (test surviving a missed/late paycheck)</span>
        </label>

        <div class="row">
          <div>
            <label for="purchaseLabel">Purchase label</label>
            <input id="purchaseLabel" type="text" value="Groceries &amp; Winter Coat" />
          </div>
          <div>
            <label for="purchaseAmt">Amount ($)</label>
            <input id="purchaseAmt" type="number" step="0.01" min="0" value="85.00" />
          </div>
        </div>
        <div class="row">
          <div>
            <label for="purchaseDate">Planned date</label>
            <input id="purchaseDate" type="date" />
          </div>
          <div style="display:flex; align-items:flex-end; gap:8px;">
            <button id="tryPurchaseBtn" class="btn" type="button" style="width:100%;">Test Purchase</button>
          </div>
        </div>
        <button id="clearPurchaseBtn" class="btn secondary" type="button">Reset Test</button>
      </section>

      <!-- Add Income / Bill / Expense (M02, M07, M11) -->
      <section class="card" aria-labelledby="entry-heading">
        <div class="card-head">
          <h2 id="entry-heading" class="card-title">Add an Item (Exact Cents)</h2>
          <button class="help-btn" type="button" aria-label="Help for adding income or expense items" data-help="help-entry">ⓘ</button>
        </div>
        <div id="help-entry" class="help-box">
          Add any income, bill, or purchase. Categories are optional (M02), and identical purchases on the same date are preserved as separate entries (M11).
        </div>

        <div class="row">
          <div>
            <label for="entryKind">Type</label>
            <select id="entryKind">
              <option value="expense">Expense / Purchase</option>
              <option value="bill">Bill</option>
              <option value="income">Income / Paycheck</option>
            </select>
          </div>
          <div>
            <label for="entryAmt">Amount ($)</label>
            <input id="entryAmt" type="number" step="0.01" min="0.01" value="15.00" />
          </div>
        </div>
        <div class="row">
          <div>
            <label for="entryLabel">Label</label>
            <input id="entryLabel" type="text" value="Pharmacy copay" />
          </div>
          <div>
            <label for="entryDate">Date</label>
            <input id="entryDate" type="date" />
          </div>
        </div>
        <button id="addEntryBtn" class="btn" type="button" style="width:100%;">Add to Active Scenario</button>
      </section>
    </div>

    <!-- Inspect Every Cent (M31) -->
    <section class="card" aria-labelledby="math-heading">
      <div class="card-head">
        <h2 id="math-heading" class="card-title">Inspect Every Cent (Math Trail)</h2>
        <button class="help-btn" type="button" aria-label="Help for Inspect Every Cent math trail" data-help="help-math">ⓘ</button>
      </div>
      <div id="help-math" class="help-box">
        Every dollar and cent in the answer above comes directly from these chronological additions and subtractions—no hidden formulas or rounded estimates.
      </div>
      <div style="overflow-x:auto;">
        <table>
          <thead>
            <tr><th>#</th><th>Date</th><th>Item</th><th class="num">Change</th><th class="num">Running Balance</th></tr>
          </thead>
          <tbody id="mathBody"></tbody>
        </table>
      </div>
    </section>
  </main>

  <script>
    let activeScenarioId = "baseline";
    let activePurchase = null;

    function todayISO() {
      return new Date().toISOString().slice(0, 10);
    }

    document.querySelectorAll('.help-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const box = document.getElementById(btn.getAttribute('data-help'));
        if (box) box.classList.toggle('open');
      });
    });

    async function refreshProjection() {
      const excludePay = document.getElementById('dropPaycheckChk').checked;
      const body = {
        scenario_id: activeScenarioId,
        horizon_days: 30,
        exclude_expected_paychecks: excludePay,
        hypothetical_purchase: activePurchase
      };
      const res = await fetch('/api/money/project', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      });
      const data = await res.json();
      const banner = document.getElementById('answerBanner');
      banner.className = 'answer-banner ' + (data.tone || 'clear');
      document.getElementById('plainAnswer').textContent = data.plain_answer;
      document.getElementById('nextStep').textContent = data.next_step;
      document.getElementById('kpiOpening').textContent = data.opening_usd;
      document.getElementById('kpiTightDate').textContent = data.tightest_day.date;
      document.getElementById('kpiTightBal').textContent = data.tightest_day.projected_usd;
      document.getElementById('kpiEnding').textContent = data.ending_usd;

      const tbody = document.getElementById('mathBody');
      tbody.innerHTML = '';
      for (const row of data.math_trail) {
        const tr = document.createElement('tr');
        const deltaStr = row.delta_usd || row.running_usd;
        const cls = row.delta_cents < 0 ? 'neg' : 'pos';
        const balCls = row.running_cents < 0 ? 'neg' : '';
        tr.innerHTML = `<td>${row.step}</td><td>${row.date}</td><td>${row.event}</td><td class="num ${cls}">${deltaStr}</td><td class="num ${balCls}">${row.running_usd}</td>`;
        tbody.appendChild(tr);
      }
    }

    async function loadPersonas() {
      const res = await fetch('/api/money/personas');
      const data = await res.json();
      const sel = document.getElementById('personaSelect');
      sel.innerHTML = '<option value="baseline">Baseline Household</option>';
      for (const p of data.personas) {
        const opt = document.createElement('option');
        opt.value = p.id;
        opt.textContent = `${p.id}: ${p.name} ($${p.opening_liquid_usd} opening)`;
        sel.appendChild(opt);
      }
      sel.addEventListener('change', async () => {
        if (sel.value === 'baseline') {
          activeScenarioId = 'baseline';
          await refreshProjection();
          return;
        }
        const r = await fetch('/api/money/personas/' + encodeURIComponent(sel.value) + '/load', { method: 'POST' });
        const loaded = await r.json();
        activeScenarioId = loaded.scenario_id;
        await refreshProjection();
      });
    }

    document.getElementById('dropPaycheckChk').addEventListener('change', refreshProjection);
    document.getElementById('tryPurchaseBtn').addEventListener('click', () => {
      activePurchase = {
        label: document.getElementById('purchaseLabel').value,
        amount_usd: document.getElementById('purchaseAmt').value,
        due_date: document.getElementById('purchaseDate').value || todayISO()
      };
      refreshProjection();
    });
    document.getElementById('clearPurchaseBtn').addEventListener('click', () => {
      activePurchase = null;
      document.getElementById('dropPaycheckChk').checked = false;
      refreshProjection();
    });
    document.getElementById('addEntryBtn').addEventListener('click', async () => {
      await fetch('/api/money/entries', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          scenario_id: activeScenarioId,
          kind: document.getElementById('entryKind').value,
          label: document.getElementById('entryLabel').value,
          amount_usd: document.getElementById('entryAmt').value,
          due_date: document.getElementById('entryDate').value || todayISO(),
          is_expected_paycheck: document.getElementById('entryKind').value === 'income'
        })
      });
      await refreshProjection();
    });
    document.getElementById('exportBtn').addEventListener('click', async () => {
      const res = await fetch('/api/money/export?scenario_id=' + encodeURIComponent(activeScenarioId));
      const blob = new Blob([await res.text()], { type: 'application/json' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `zthr-money-${activeScenarioId}.json`;
      a.click();
    });

    document.getElementById('purchaseDate').value = todayISO();
    document.getElementById('entryDate').value = todayISO();
    loadPersonas().then(refreshProjection);
  </script>
</body>
</html>
"""
