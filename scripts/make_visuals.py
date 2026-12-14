#!/usr/bin/env python3
"""Regenerate docs/assets/{results,architecture}.svg (stdlib only).

The results chart is computed live from the package's own demo seed
(``ExpenseStore.seed_demo``) in an in-memory database at a fixed reference
date, so every number shown is exactly what ``atillai-expense demo`` creates.
Run:  python3 scripts/make_visuals.py
"""
from __future__ import annotations

import math
import sys
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from atillai_expense_tracker.jalali import gregorian_to_jalali, month_label  # noqa: E402
from atillai_expense_tracker.store import ExpenseStore  # noqa: E402

REF = date(2026, 12, 14)  # fixed so the Jalali month is reproducible
OUT = ROOT / "docs" / "assets"
FONT = "'Segoe UI', Tahoma, 'Noto Sans Arabic', sans-serif"
PALETTE = ["#b45309", "#d97706", "#f59e0b", "#a16207", "#ca8a04", "#92400e"]


def _arc(cx, cy, r, a0, a1, color):
    """Donut slice as a stroked arc (stroke-width = ring thickness)."""
    x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
    x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
    large = 1 if a1 - a0 > math.pi else 0
    return (f'<path d="M{x0:.1f} {y0:.1f} A{r} {r} 0 {large} 1 {x1:.1f} {y1:.1f}" '
            f'fill="none" stroke="{color}" stroke-width="64"/>')


def results_svg() -> str:
    store = ExpenseStore(":memory:")
    store.seed_demo(REF)
    jy, jm, _ = gregorian_to_jalali(REF)
    s = store.monthly_summary(jy, jm)
    cats = sorted(s.by_category.items(), key=lambda kv: -kv[1])
    total_exp = s.expense_toman

    slices, legend, angle = [], [], -math.pi / 2
    for i, (cat, amount) in enumerate(cats):
        sweep = 2 * math.pi * amount / total_exp
        slices.append(_arc(262, 402, 122, angle + 0.012, angle + sweep - 0.012,
                           PALETTE[i % len(PALETTE)]))
        angle += sweep
        y = 262 + i * 46
        legend.append(
            f'<rect x="452" y="{y - 15}" width="18" height="18" rx="4" fill="{PALETTE[i % len(PALETTE)]}"/>'
            f'<text x="482" y="{y}" font-size="19" fill="#44403c">{escape(cat)}</text>'
            f'<text x="688" y="{y}" text-anchor="end" font-size="17" fill="#78716c">'
            f'{amount / 1e6:g}M · {100 * amount / total_exp:.1f}%</text>'
        )

    budgets = []
    for i, b in enumerate(sorted(s.budgets, key=lambda b: -b.percent_used)):
        y = 250 + i * 78
        pct = b.percent_used
        color = "#dc2626" if pct > 100 else "#b45309" if pct >= 85 else "#65a30d"
        budgets.append(
            f'<text x="716" y="{y}" font-size="19" font-weight="600" fill="#44403c">{escape(b.category)}</text>'
            f'<text x="1140" y="{y}" text-anchor="end" font-size="16" fill="#78716c">'
            f'{b.spent_toman / 1e6:g}M / {b.budget_toman / 1e6:g}M تومان ({pct:.1f}%)</text>'
            f'<rect x="716" y="{y + 12}" width="424" height="16" rx="8" fill="#e7e5e4"/>'
            f'<rect x="716" y="{y + 12}" width="{424 * min(pct, 100) / 100:.0f}" height="16" rx="8" fill="{color}"/>'
        )

    kpis = [("Income درآمد", s.income_toman), ("Expenses هزینه", total_exp),
            ("Balance مانده", s.balance_toman)]
    kpi_svg = "".join(
        f'<rect x="{56 + i * 218}" y="128" width="202" height="76" rx="14" fill="#ffffff" stroke="#fde68a"/>'
        f'<text x="{157 + i * 218}" y="158" text-anchor="middle" font-size="15" fill="#a8a29e">{label}</text>'
        f'<text x="{157 + i * 218}" y="188" text-anchor="middle" font-size="24" font-weight="700" fill="#78350f">{v / 1e6:g}M تومان</text>'
        for i, (label, v) in enumerate(kpis)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="675" viewBox="0 0 1200 675" font-family="{FONT}">
<rect width="1200" height="675" fill="#fff7e8"/>
<text x="56" y="62" font-size="34" font-weight="700" fill="#451a03">Where the money went — {escape(month_label(jy, jm))}</text>
<text x="56" y="96" font-size="17" fill="#a8a29e">Demo seed data — ExpenseStore.seed_demo() · {len(store.list_entries())} sample entries · reference date {REF.isoformat()}</text>
{kpi_svg}
<text x="56" y="244" font-size="19" font-weight="700" fill="#78350f">Expenses by category</text>
{''.join(slices)}
<text x="262" y="396" text-anchor="middle" font-size="26" font-weight="700" fill="#451a03">{total_exp / 1e6:g}M</text>
<text x="262" y="422" text-anchor="middle" font-size="14" fill="#a8a29e">تومان هزینه</text>
{''.join(legend)}
<text x="716" y="214" font-size="19" font-weight="700" fill="#78350f">Monthly budgets — spent vs. budget</text>
{''.join(budgets)}
<text x="1144" y="650" text-anchor="end" font-size="13" fill="#d6d3d1">scripts/make_visuals.py</text>
</svg>
'''


def architecture_svg() -> str:
    # Hub-and-spoke: ExpenseStore at the centre, interfaces and helpers around it.
    cx, cy = 600, 368
    spokes = [
        (196, 196, "CLI · cli.py", "atillai-expense (argparse)", "#d97706"),
        (1004, 196, "Web UI · web.py", "http.server · Persian RTL · CSS chart", "#b45309"),
        (196, 540, "jalali.py", "Gregorian ↔ Jalali conversion", "#65a30d"),
        (1004, 540, "fa.py", "Persian digits · Toman parsing", "#a16207"),
    ]
    lines = "".join(
        f'<line x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" stroke="#f59e0b" stroke-width="2.5" stroke-dasharray="7 6"/>'
        for x, y, *_ in spokes
    )
    boxes = "".join(
        f'<rect x="{x - 150}" y="{y - 46}" width="300" height="92" rx="16" fill="#ffffff" stroke="{c}" stroke-width="2"/>'
        f'<text x="{x}" y="{y - 6}" text-anchor="middle" font-size="20" font-weight="700" fill="#451a03">{t}</text>'
        f'<text x="{x}" y="{y + 22}" text-anchor="middle" font-size="14" fill="#78716c">{sub}</text>'
        for x, y, t, sub, c in spokes
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="675" viewBox="0 0 1200 675" font-family="{FONT}">
<rect width="1200" height="675" fill="#fff7e8"/>
<text x="56" y="62" font-size="34" font-weight="700" fill="#451a03">Architecture</text>
<text x="56" y="96" font-size="17" fill="#a8a29e">Zero runtime dependencies — Python standard library only</text>
{lines}
{boxes}
<circle cx="{cx}" cy="{cy}" r="118" fill="#78350f"/>
<text x="{cx}" y="{cy - 26}" text-anchor="middle" font-size="23" font-weight="700" fill="#fff7e8">ExpenseStore</text>
<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="15" fill="#fde68a">store.py</text>
<text x="{cx}" y="{cy + 34}" text-anchor="middle" font-size="14" fill="#fde68a">entries · budgets</text>
<text x="{cx}" y="{cy + 58}" text-anchor="middle" font-size="14" fill="#fde68a">Jalali summaries → SQLite</text>
<text x="1144" y="650" text-anchor="end" font-size="13" fill="#d6d3d1">atillai_expense_tracker</text>
</svg>
'''


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.svg").write_text(results_svg(), encoding="utf-8")
    (OUT / "architecture.svg").write_text(architecture_svg(), encoding="utf-8")
    print("wrote", OUT / "results.svg", "and", OUT / "architecture.svg")
