# AtillAI Expense Tracker — مدیریت هزینه شخصی

![محیط اپ](docs/screenshot.png)

![Demo month: expenses by category and budgets](docs/assets/results.svg)

![Architecture](docs/assets/architecture.svg)

*Charts are computed from the built-in demo seed (`atillai-expense demo`), not
real finances. Regenerate with `python3 scripts/make_visuals.py`.*

**A Persian-first, zero-dependency personal expense tracker: income/expense
entries, monthly budgets per category, and Jalali-month summaries with a
pure-CSS bar chart — CLI and a built-in RTL web UI, all in one SQLite file.**

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-orange)](#)
[![AtillAI](https://img.shields.io/badge/by-AtillAI-orange)](https://atillai.ir)

Personal-finance apps rarely speak Persian properly: Gregorian months, Latin
digits, no Toman. This tracker is built the other way around — months are
Jalali (آذر ۱۴۰۵, not "December"), amounts render as `۴۵٬۰۰۰٬۰۰۰ تومان`, the
interface is right-to-left, and the whole thing runs on the Python standard
library with your data in one SQLite file you own.

## Features

- **Income & expense entries** with Persian categories — درآمد: حقوق، فروش،
  سایر درآمد؛ هزینه: خوراک، حمل‌ونقل، مسکن، قبوض، درمان، آموزش، تفریح، خرید، سایر
- **Monthly budgets per category** — spent vs. budget with remaining amount
  and percent used; over-budget bars turn red in the UI
- **Jalali-month summary** — income, expense and balance for the current (or
  any) Jalali month; the Gregorian↔Jalali conversion is implemented in this
  repo (`jalali.py`, arithmetic calendar algorithm, round-trip tested)
- **Bar chart** — expense-by-category chart rendered with pure CSS in the web
  UI (and as text blocks in the CLI); no JavaScript, no chart library
- **Balance** — all-time balance plus per-month balance
- **Persian numbers** — Persian digits and Toman formatting everywhere; the
  CLI accepts Persian-digit input (`atillai-expense add expense ۲۵۰۰۰۰ خوراک`)
- **Two interfaces** — `atillai-expense` CLI and a white/orange Persian RTL
  web UI served by the standard library (`http.server`)
- **SQLite storage** — one portable `.db` file; back it up by copying it

## Quickstart

```bash
pip install git+https://github.com/AtillaAiGroup/expense-tracker-fa.git

atillai-expense demo             # seed sample entries + budgets into ./expenses.db
atillai-expense serve            # web UI at http://127.0.0.1:8001
```

Or from a clone: `pip install .` in this directory. Python 3.10+.

```bash
atillai-expense add income 45000000 حقوق --note "حقوق آذر"
atillai-expense add expense ۲۳۰۰۰۰۰ خوراک --note "خرید هفتگی"
atillai-expense budget خوراک 6000000            # this Jalali month
atillai-expense summary                        # current Jalali month
atillai-expense summary --month 1405-09        # a specific Jalali month
atillai-expense list && atillai-expense balance
```

Use `--db path/to/file.db` (before the subcommand) for several databases.
Docker: `docker build -t expense-tracker . && docker run -p 8001:8001 -v exp-data:/data expense-tracker`.

## Python API

```python
from atillai_expense_tracker import ExpenseStore, gregorian_to_jalali
from datetime import date

store = ExpenseStore("expenses.db")
store.add_entry("expense", 2_300_000, "خوراک", note="خرید هفتگی")
summary = store.current_month_summary()
print(summary.label, summary.balance_toman)     # آذر 1405 …
print(gregorian_to_jalali(date(2026, 12, 11)))  # (1405, 9, 20)
```

## Honest limits

- Single-user and local by design: no accounts, no bank sync, no multi-device
  sync. Entry dates are entered/stored as Gregorian ISO dates and *reported*
  in Jalali months (a Jalali date picker is on the roadmap).
- The web UI has no authentication — don't expose it directly to the
  internet; put it behind a reverse proxy with auth if you must.

## Roadmap

- [ ] Jalali date input/picker in CLI and web UI
- [ ] Recurring entries (rent, subscriptions) and reminders
- [ ] CSV/Excel export and yearly report
- [ ] Savings goals with progress tracking

## Production version & enterprise support

This open-source app is complete and usable as-is — it is not a crippled demo.
What [AtillAI](https://atillai.ir) offers commercially is the layer around it:
hosted multi-user deployment with accounts and backups, bank/SMS transaction
import, Persian AI categorisation and spending insights, and custom financial
dashboards for teams and small businesses. Engagements start with a technical
assessment of your needs, not a sales call: **[atillai.ir](https://atillai.ir)**.

## License

MIT — see [LICENSE](LICENSE). Built and maintained by
[AtillAI](https://atillai.ir), Tabriz, Iran.

---

## خلاصه فارسی

«مدیریت هزینه شخصی» برنامه‌ای فارسی‌محور برای ثبت درآمد و هزینه با
دسته‌بندی‌های فارسی، تعیین بودجه ماهانه برای هر دسته، و مشاهده خلاصه هر ماه
جلالی (مثلاً «آذر ۱۴۰۵») همراه با نمودار میله‌ای هزینه‌ها و موجودی کلی است.
تبدیل تاریخ میلادی به جلالی در خود پروژه پیاده‌سازی شده، مبالغ با ارقام
فارسی و تومان نمایش داده می‌شوند و رابط وب راست‌چین با تم سفید و نارنجی و
رابط خط فرمان هر دو روی یک فایل SQLite و بدون هیچ وابستگی خارجی کار می‌کنند.
شروع سریع:

```bash
pip install git+https://github.com/AtillaAiGroup/expense-tracker-fa.git
atillai-expense demo && atillai-expense serve   # http://127.0.0.1:8001
```

نسخه حرفه‌ای (میزبانی‌شده و چندکاربره، ورود تراکنش بانکی/پیامکی، دسته‌بندی
هوشمند فارسی و داشبورد مالی سفارشی) از طریق [atillai.ir](https://atillai.ir)
ارائه می‌شود.
