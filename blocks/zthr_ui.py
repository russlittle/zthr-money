"""Catalog Block: zthr_ui (@zthr/ui, Patterns 1, 2, 9, 14).

The ZTHR Factory Inspection-Report Design System:
- Pages drafted in blue ink (#0b6680 / #5fd0e6 dark) on cool graph-ruled paper
- Tabular numerals (`font-variant-numeric: tabular-nums`)
- `.readings` tolerance gauges (`what was measured`, `what it must reach`, and
  whether it `Held`, fell `Below floor`, went `Over the limit`, or `Not measured`)
- `.kpis` readout strips (figures in one flat sheet divided by vertical rules)
- `console_shell` with grouped left navigation and top `zbar` surface bar.
"""
from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Sequence


def esc(val: object) -> str:
    return html.escape(str(val), quote=True)


def chip(text: str, tone: str | None = None) -> str:
    cls = f"chip {tone}" if tone in ("ok", "warn", "bad") else "chip"
    return f'<span class="{cls}">{esc(text)}</span>'


def bar(fraction: float, label: str) -> str:
    pct = max(0.0, min(1.0, float(fraction))) * 100.0
    return f'<div class="bar" role="img" aria-label="{esc(label)}"><i style="width:{pct:.1f}%"></i></div>'


def kpis(items: Sequence[tuple[str | int | float, str]]) -> str:
    inner = "".join(
        f'<div class="kpi"><div class="n">{esc(val)}</div><div class="l">{esc(lbl)}</div></div>'
        for val, lbl in items
    )
    return f'<div class="kpis">{inner}</div>'


def section(title: str, body: str, aside: str = "") -> str:
    return f'<div class="sec"><h2>{esc(title)}</h2>{aside}</div>{body}'


def table(
    headers: Sequence[str],
    rows_data: Sequence[Sequence[object]],
    *,
    raw: Sequence[bool] | None = None,
    caption: str | None = None,
) -> str:
    aria = esc(caption or ", ".join(h for h in headers if h) or "Table")
    cap_html = (
        f'<caption class="small muted" style="text-align:left;padding:8px 0">{esc(caption)}</caption>'
        if caption
        else ""
    )
    th_html = "".join(f'<th scope="col">{esc(h)}</th>' for h in headers)
    tr_list: list[str] = []
    for r in rows_data:
        tds: list[str] = []
        for i, cell in enumerate(r):
            is_raw = bool(raw and i < len(raw) and raw[i])
            tds.append(f"<td>{cell if is_raw else esc(cell)}</td>")
        tr_list.append(f"<tr>{''.join(tds)}</tr>")
    return (
        f'<div class="panel" style="overflow:auto" tabindex="0" role="region" aria-label="{aria}">'
        f'<table class="t">{cap_html}<thead><tr>{th_html}</tr></thead><tbody>{"" .join(tr_list)}</tbody></table></div>'
    )


@dataclass(frozen=True)
class Reading:
    label: str
    value: float | int | None
    of: float | int | None = None
    floor: float | int | None = None
    ceiling: float | int | None = None
    unit: str = ""
    note: str = ""
    href: str = ""
    places: int | None = None
    pass_word: str = "Held"
    fail_word: str = ""


def readings(items: Sequence[Reading]) -> str:
    """Measurements against their tolerances. Unmeasured never counts as a pass."""
    out: list[str] = []
    for r in items:
        measured = r.value is not None
        fail_w = r.fail_word or ("Over the limit" if r.ceiling is not None else "Below floor")
        if not measured:
            state_cls, state_txt = "unk", "Not measured"
        elif r.ceiling is not None:
            state_cls, state_txt = ("pass", r.pass_word) if float(r.value) <= float(r.ceiling) else ("fail", fail_w)
        elif r.floor is None:
            state_cls, state_txt = "count", "Recorded"
        elif float(r.value) >= float(r.floor):
            state_cls, state_txt = "pass", r.pass_word
        else:
            state_cls, state_txt = "fail", fail_w

        mark = r.floor if r.floor is not None else r.ceiling
        scale = float(r.of) if r.of is not None else 0.0
        if measured and scale > 0:
            pct = max(0.0, min(100.0, (float(r.value) / scale) * 100.0))
            tick = (
                f'<b style="left:{(float(mark) / scale) * 100.0:.1f}%"></b>'
                if mark is not None and float(mark) < scale
                else ""
            )
            aria_g = f"{r.value} of {r.of}"
            if r.floor is not None:
                aria_g += f", must reach {r.floor}"
            elif r.ceiling is not None:
                aria_g += f", must stay at or under {r.ceiling}"
            gauge_html = f'<div class="gauge" role="img" aria-label="{esc(aria_g)}"><i style="width:{pct:.1f}%"></i>{tick}</div>'
        else:
            gauge_html = '<div class="gauge none" aria-hidden="true"></div>'

        if not measured:
            v_html = "<span>not measured</span>"
        elif r.unit == "%":
            v_html = f"{float(r.value):.1f}<span>%</span>"
        else:
            val_str = f"{float(r.value):.{r.places}f}" if r.places is not None else f"{int(r.value) if float(r.value).is_integer() else r.value:,}"
            of_str = f"<span> / {int(r.of) if float(r.of).is_integer() else r.of:,}</span>" if r.of is not None else ""
            v_html = f"{val_str}{of_str}"

        note_html = f"<small>{esc(r.note)}</small>" if r.note else ""
        inner = (
            f'<span class="l">{esc(r.label)}{note_html}</span>'
            f'<span class="v">{v_html}</span>'
            f"{gauge_html}"
            f'<span class="state {state_cls}">{esc(state_txt)}</span>'
        )
        if r.href:
            out.append(f'<a class="reading {state_cls}" href="{esc(r.href)}">{inner}</a>')
        else:
            out.append(f'<div class="reading {state_cls}">{inner}</div>')
    return f'<div class="readings">{"" .join(out)}</div>'


@dataclass(frozen=True)
class RowItem:
    title: str
    sub: str = ""
    chip_text: str = ""
    chip_tone: str | None = None
    href: str = ""


def rows(items: Sequence[RowItem], empty: str = "Nothing here yet.") -> str:
    if not items:
        return f'<div class="panel"><p class="empty">{esc(empty)}</p></div>'
    lis: list[str] = []
    for r in items:
        t_html = f'<a href="{esc(r.href)}"><b>{esc(r.title)}</b></a>' if r.href else f"<b>{esc(r.title)}</b>"
        s_html = f"<span>{esc(r.sub)}</span>" if r.sub else ""
        c_html = chip(r.chip_text, r.chip_tone) if r.chip_text else ""
        lis.append(f'<li><div class="grow">{t_html}{s_html}</div>{c_html}</li>')
    return f'<div class="panel"><ul class="rows">{"" .join(lis)}</ul></div>'


FACTORY_CSS = """
:root{--paper:#f3f6f8;--surface:#ffffff;--calm:#e7eef2;--tint:#dff1f5;--ink:#10222b;--muted:#425863;--line:#c8d6de;--action:#0b6680;--mark:#8a6a12;--alert:#b2412a;--focus:#b04300;--side:#eaf0f3;--side-ink:#10222b;--side-muted:#425863;--side-active:#d4e5ec;--r-sm:10px;--r-md:14px;--r-lg:18px;--display:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--rule:rgba(11,102,128,.06);--r-pass:#1d7a55;--r-fail:#b2412a;--r-unk:#8a6a12;--r-gauge:#dfe8ed}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--paper:#0d161b;--surface:#132028;--calm:#1a2b35;--tint:#15323d;--ink:#e7eff3;--muted:#9ab0bc;--line:#263944;--action:#5fd0e6;--mark:#e8c066;--alert:#f08a6c;--focus:#ffb067;--side:#0a1216;--side-ink:#e7eff3;--side-muted:#9ab0bc;--side-active:#17323d;--rule:rgba(95,208,230,.05);--r-pass:#5fd39e;--r-fail:#f08a6c;--r-unk:#e8c066;--r-gauge:#1d2f38}}
*{box-sizing:border-box}
html{background:var(--paper);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-text-size-adjust:100%}
body{margin:0;min-height:100vh}
h1,h2,h3,.brand{font-family:var(--display);letter-spacing:-.015em;line-height:1.18;margin:0}
h1{font-size:clamp(28px,3.2vw,38px);font-weight:700;line-height:1.08}
h2{font-size:20px;font-weight:650}
p{margin:.45em 0}
.muted{color:var(--muted)}
.small{font-size:14px}
a{color:var(--action);text-underline-offset:3px;text-decoration-thickness:1.5px}
code{font-size:.9em;background:color-mix(in srgb,var(--action) 8%,transparent);padding:1px 5px;border-radius:5px}
pre.code,pre.mermaid{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px;overflow:auto;font-size:13px}
.zbar{background:#0b1318;color:#d8e3e9;font-size:13px;border-bottom:1px solid #1f313b}
.zbar-in{max-width:1400px;margin:0 auto;padding:7px 16px;display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.zbar a{color:#c9d7df;text-decoration:none;padding:4px 9px;border-radius:6px;font-weight:600}
.zbar a:hover{color:#fff;background:rgba(255,255,255,.07)}
.zbar a[aria-current="page"]{background:#e7eff3;color:#0b1318}
.zbar .zg{display:inline-flex;align-items:center;gap:2px;padding:2px 6px;border-radius:8px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07)}
.zbar .zl{color:#8fa6b3;font-weight:700;padding:0 6px 0 3px;display:inline-flex;align-items:center;gap:6px}
.zbar .dot{width:7px;height:7px;border-radius:50%;display:inline-block;background:#5fd0e6}
.console{display:grid;grid-template-columns:238px 1fr;min-height:100vh}
.side{background:var(--side);color:var(--side-ink);border-right:1px solid var(--line);padding:16px 12px;position:sticky;top:0;height:100vh;overflow:auto}
.side a{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:8px;color:var(--side-ink);text-decoration:none;font-weight:600;font-size:14.5px;position:relative}
.side a:hover{background:color-mix(in srgb,var(--side-active) 70%,transparent)}
.side a[aria-current="page"]{background:var(--side-active);color:var(--action)}
.side a[aria-current="page"]::before{content:"";position:absolute;left:-12px;top:7px;bottom:7px;width:3px;border-radius:0 3px 3px 0;background:var(--action)}
.side .grp{font-size:12.5px;font-weight:700;color:var(--side-muted);margin:18px 10px 5px;padding-top:10px;border-top:1px solid var(--line)}
.side .brand{margin:2px 6px 8px;font-size:16px;font-weight:700}
main.con{background-image:linear-gradient(var(--rule) 1px,transparent 1px),linear-gradient(90deg,var(--rule) 1px,transparent 1px);background-size:24px 24px;padding:30px clamp(16px,3vw,44px) 72px;min-width:0}
main.con>*{max-width:1100px}
main.con>h1+p.muted,main.con>h1+p{font-size:17px;max-width:74ch}
table.t,.kpi .n,.reading .v{font-variant-numeric:tabular-nums}
.sec{margin:28px 0 10px;display:flex;align-items:baseline;justify-content:space-between;gap:12px}
.panel{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:6px 18px}
.rows{list-style:none;margin:0;padding:0}
.rows li{display:flex;align-items:center;gap:12px;padding:13px 0;border-bottom:1px solid var(--line);position:relative}
.rows li:last-child{border-bottom:0}
.rows .grow{flex:1;min-width:0}
.rows .grow b{display:block;font-size:16.5px;font-weight:650}
.rows .grow span{font-size:14px;color:var(--muted)}
.rows .grow>a{text-decoration:none;color:var(--ink);display:block}
.rows .grow>a b::after{content:"";display:inline-block;width:7px;height:7px;margin-left:9px;border:solid var(--action);border-width:2px 2px 0 0;transform:translateY(-2px) rotate(45deg)}
.rows .grow>a:hover b{color:var(--action)}
.chip{display:inline-block;font-size:12.5px;padding:2px 9px;border-radius:7px;background:var(--calm);color:var(--ink);font-weight:700}
.chip.ok{background:color-mix(in srgb,var(--r-pass) 18%,transparent);color:var(--r-pass)}
.chip.warn{background:color-mix(in srgb,var(--r-unk) 25%,transparent);color:var(--r-unk)}
.chip.bad{background:color-mix(in srgb,var(--r-fail) 20%,transparent);color:var(--r-fail)}
.kpis{display:grid;gap:0;background:var(--surface);border:1px solid var(--line);border-radius:14px;overflow:hidden;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));margin:14px 0}
.kpi{border:0;border-right:1px solid var(--line);padding:15px 18px}
.kpi:last-child{border-right:0}
.kpi .n{font-size:29px;font-weight:650;letter-spacing:-.02em}
.kpi .l{font-size:13.5px;color:var(--muted)}
.bar{height:10px;border-radius:5px;background:var(--line);overflow:hidden;min-width:90px}
.bar>i{display:block;height:100%;background:var(--action)}
.readings{background:var(--surface);border:1px solid var(--line);border-radius:16px;margin:18px 0 8px;padding:6px 22px}
.reading{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(120px,.8fr) minmax(0,1.5fr) 114px;gap:18px;align-items:center;padding:14px 0;border-bottom:1px solid var(--line);color:var(--ink);text-decoration:none}
.reading:last-child{border-bottom:0}
a.reading:hover .l{color:var(--action)}
.reading .l{font-weight:650;font-size:16.5px}
.reading .l small{display:block;font-weight:400;font-size:13px;color:var(--muted)}
.reading .v{font-size:24px;font-weight:650;letter-spacing:-.02em;text-align:right;white-space:nowrap}
.reading .v span{font-size:14.5px;color:var(--muted);font-weight:500}
.gauge{position:relative;height:12px;border-radius:6px;background:var(--r-gauge)}
.gauge i{position:absolute;left:0;top:0;bottom:0;border-radius:6px;background:var(--action)}
.gauge b{position:absolute;top:-5px;bottom:-5px;width:2px;background:var(--ink);border-radius:1px}
.gauge.none{background:repeating-linear-gradient(90deg,var(--r-gauge) 0 6px,transparent 6px 10px)}
.state{justify-self:end;display:inline-flex;align-items:center;gap:7px;font-weight:700;font-size:13.5px}
.state::before{content:"";width:10px;height:10px;border-radius:50%;background:currentColor}
.state.pass{color:var(--r-pass)}.state.fail{color:var(--r-fail)}.state.unk{color:var(--r-unk)}.state.count{color:var(--muted)}.state.count::before{border-radius:2px;width:9px;height:9px}
.reading.fail .gauge i{background:var(--r-fail)}
table.t{width:100%;border-collapse:collapse;font-size:14.5px}
table.t th,table.t td{text-align:left;padding:10px 8px;border-bottom:1px solid var(--line);vertical-align:top}
table.t th{font-size:12.5px;font-weight:700;color:var(--muted);border-bottom:1.5px solid var(--ink)}
table.t tr:hover td{background:color-mix(in srgb,var(--action) 4%,transparent)}
.prose{max-width:76ch}
@media (max-width:860px){.console{grid-template-columns:1fr}.side{position:static;height:auto;display:flex;flex-wrap:wrap;gap:4px}.side .grp{flex-basis:100%}}
"""


def console_shell(
    *,
    title: str,
    brand: str,
    brand_href: str,
    groups: Sequence[tuple[str, Sequence[tuple[str, str, bool]]]],
    body: str,
    surface: str = "evidence",
    docs_href: str = "../docs/index.html",
    factory_href: str = "index.html",
) -> str:
    side_parts: list[str] = []
    for g_title, items in groups:
        if g_title:
            side_parts.append(f'<div class="grp">{esc(g_title)}</div>')
        for href, label, is_cur in items:
            cur_attr = ' aria-current="page"' if is_cur else ""
            side_parts.append(f'<a href="{esc(href)}"{cur_attr}>{esc(label)}</a>')
    ev_cur = ' aria-current="page"' if surface == "evidence" else ""
    doc_cur = ' aria-current="page"' if surface == "docs" else ""
    zbar_html = (
        '<nav class="zbar" aria-label="ZTHR Factory Surfaces"><div class="zbar-in">'
        '<span class="zg"><span class="zl"><i class="dot"></i>ZTHR Factory</span>'
        f'<a href="{esc(factory_href)}"{ev_cur}>Evidence</a>'
        f'<a href="{esc(docs_href)}"{doc_cur}>Docs &amp; Blocks</a>'
        "</span></div></nav>"
    )
    return (
        f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        f'<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{esc(title)}</title><style>{FACTORY_CSS}</style></head><body>"
        f"{zbar_html}"
        f'<div class="console"><nav class="side" aria-label="Console">'
        f'<a class="brand" href="{esc(brand_href)}">{esc(brand)}</a>'
        f"{''.join(side_parts)}</nav>"
        f'<main id="main" class="con">{body}</main></div></body></html>'
    )
