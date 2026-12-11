"""Built-in Persian RTL web UI (stdlib ``http.server`` only, pure-CSS chart)."""
from __future__ import annotations

import html
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .fa import fa_digits, format_toman, parse_number
from .jalali import format_jalali, gregorian_to_jalali
from .store import EXPENSE_CATEGORIES, INCOME_CATEGORIES, ExpenseStore, month_key

CSS = """
*{box-sizing:border-box}body{margin:0;font-family:Tahoma,'Segoe UI',sans-serif;background:#fff8f1;color:#2b2118}
header{background:linear-gradient(135deg,#ff7a00,#ff9e2c);color:#fff;padding:28px 20px}
header h1{margin:0;font-size:28px}header p{margin:6px 0 0;opacity:.92}
main{max-width:1080px;margin:0 auto;padding:20px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin-bottom:20px}
.card{background:#fff;border:1px solid #ffe3c2;border-top:4px solid #ff7a00;border-radius:14px;padding:16px;box-shadow:0 2px 10px #0000000d}
.card b{font-size:22px;display:block;color:#e65100}.card span{color:#7a6a5c;font-size:13px}
section{background:#fff;border:1px solid #ffe3c2;border-radius:14px;padding:18px;margin-bottom:18px}
h2{margin:0 0 14px;font-size:19px;color:#e65100}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:9px 8px;border-bottom:1px solid #f3e7da;text-align:right}
th{color:#7a6a5c}.income{color:#2e7d32;font-weight:bold}.expense{color:#c62828;font-weight:bold}
form.inline{display:flex;gap:8px;flex-wrap:wrap}
input,select{padding:9px 11px;border:1px solid #f0d9bf;border-radius:9px;font-family:inherit;background:#fffdfa}
button{background:#ff7a00;color:#fff;border:0;border-radius:9px;padding:9px 18px;cursor:pointer;font-family:inherit}
button:hover{background:#e65100}.muted{color:#8a7a6b;font-size:13px}
.bar-row{display:grid;grid-template-columns:110px 1fr 150px;gap:10px;align-items:center;margin:8px 0;font-size:14px}
.bar-track{background:#fff1e0;border-radius:8px;height:22px;overflow:hidden}
.bar-fill{background:linear-gradient(90deg,#ff9e2c,#ff7a00);height:100%;border-radius:8px;min-width:2px}
.bar-fill.over{background:linear-gradient(90deg,#ef5350,#c62828)}
footer{text-align:center;color:#8a7a6b;padding:18px;font-size:13px}footer a{color:#e65100}
"""


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def render_dashboard(store: ExpenseStore, today: date | None = None) -> str:
    today = today or date.today()
    jy, jm, _ = gregorian_to_jalali(today)
    summary = store.monthly_summary(jy, jm)
    chart = store.chart_data(jy, jm)
    entries = store.list_entries(limit=30)
    bars = "".join(
        f'<div class="bar-row"><span>{_e(r["category"])}</span>'
        f'<div class="bar-track"><div class="bar-fill" style="width:{r["percent"]}%"></div></div>'
        f'<span>{_e(format_toman(int(r["amount_toman"])))}</span></div>'
        for r in chart) or '<p class="muted">در این ماه هزینه‌ای ثبت نشده است.</p>'
    budget_bars = "".join(
        f'<div class="bar-row"><span>{_e(b.category)}</span>'
        f'<div class="bar-track"><div class="bar-fill{" over" if b.percent_used > 100 else ""}" '
        f'style="width:{min(b.percent_used, 100)}%"></div></div>'
        f'<span>{_e(format_toman(b.spent_toman))} از {_e(format_toman(b.budget_toman))} '
        f'({fa_digits(b.percent_used)}٪)</span></div>'
        for b in summary.budgets) or '<p class="muted">بودجه‌ای برای این ماه تعیین نشده است.</p>'
    rows = "".join(
        f"<tr><td>{_e(fa_digits(format_jalali(date.fromisoformat(e.entry_date))))}</td>"
        f"<td>{'درآمد' if e.kind == 'income' else 'هزینه'}</td><td>{_e(e.category)}</td>"
        f"<td>{_e(e.note)}</td>"
        f"<td class={e.kind}>{'+' if e.kind == 'income' else '−'} {_e(format_toman(e.amount_toman))}</td></tr>"
        for e in entries) or '<tr><td colspan=5 class=muted>تراکنشی ثبت نشده است.</td></tr>'
    all_categories = "".join(f"<option>{_e(c)}</option>" for c in EXPENSE_CATEGORIES + INCOME_CATEGORIES)
    expense_categories = "".join(f"<option>{_e(c)}</option>" for c in EXPENSE_CATEGORIES)
    return f"""<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>مدیریت هزینه شخصی | AtillAI</title><style>{CSS}</style></head><body>
<header><h1>💰 مدیریت هزینه شخصی</h1>
<p>امروز: {_e(fa_digits(format_jalali(today)))} — خلاصه {_e(fa_digits(summary.label))}</p></header>
<main>
<div class="cards">
<div class="card"><b>{_e(format_toman(store.balance()))}</b><span>موجودی کلی</span></div>
<div class="card"><b>{_e(format_toman(summary.income_toman))}</b><span>درآمد این ماه</span></div>
<div class="card"><b>{_e(format_toman(summary.expense_toman))}</b><span>هزینه این ماه</span></div>
<div class="card"><b>{_e(format_toman(summary.balance_toman))}</b><span>تراز این ماه</span></div>
</div>
<section><h2>هزینه‌ها به تفکیک دسته — {_e(fa_digits(summary.label))}</h2>{bars}</section>
<section><h2>بودجه ماهانه دسته‌ها</h2>{budget_bars}<br>
<form class="inline" method="post" action="/budgets">
<select name="category">{expense_categories}</select>
<input name="amount_toman" required placeholder="سقف بودجه (تومان)">
<button>تعیین بودجه {_e(fa_digits(summary.label))}</button></form></section>
<section><h2>ثبت تراکنش</h2>
<form class="inline" method="post" action="/entries">
<select name="kind"><option value="expense">هزینه</option><option value="income">درآمد</option></select>
<select name="category">{all_categories}</select>
<input name="amount_toman" required placeholder="مبلغ (تومان)">
<input name="note" placeholder="توضیح">
<input name="entry_date" type="date" value="{today.isoformat()}">
<button>ثبت</button></form>
<p class="muted">دسته‌های درآمد: {'، '.join(INCOME_CATEGORIES)} — دسته‌های هزینه: {'، '.join(EXPENSE_CATEGORIES)}</p>
</section>
<section><h2>تراکنش‌های اخیر</h2>
<table><tr><th>تاریخ جلالی</th><th>نوع</th><th>دسته</th><th>توضیح</th><th>مبلغ</th></tr>{rows}</table>
</section>
</main><footer>ساخته‌شده با ❤️ توسط <a href="https://atillai.ir">AtillAI</a> — نسخه حرفه‌ای در atillai.ir</footer>
</body></html>"""


def make_handler(store: ExpenseStore) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            pass

        def _send(self, body: str, status: int = 200) -> None:
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            if urlparse(self.path).path != "/":
                self._send("<h1>404</h1>", 404); return
            self._send(render_dashboard(store))

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length") or 0)
            form = {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode("utf-8")).items()}
            try:
                if self.path == "/entries":
                    store.add_entry(form.get("kind", "expense"),
                                    parse_number(form.get("amount_toman", "")),
                                    form.get("category", ""), form.get("note", ""),
                                    form.get("entry_date") or None)
                elif self.path == "/budgets":
                    jy, jm, _ = gregorian_to_jalali(date.today())
                    store.set_budget(form.get("category", ""), month_key(jy, jm),
                                     parse_number(form.get("amount_toman", "")))
                else:
                    self._send("<h1>404</h1>", 404); return
            except (ValueError, KeyError) as exc:
                self._send(f"<p dir=rtl>خطا: {_e(exc)}</p><a href='/'>بازگشت</a>", 400); return
            self.send_response(303); self.send_header("Location", "/"); self.end_headers()

    return Handler


def make_server(store: ExpenseStore, host: str = "127.0.0.1", port: int = 8001) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(store))


def serve(store: ExpenseStore, host: str = "127.0.0.1", port: int = 8001) -> None:
    server = make_server(store, host, port)
    print(f"مدیریت هزینه در http://{host}:{server.server_address[1]} در حال اجراست (Ctrl+C برای توقف)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
