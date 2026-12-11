"""Command-line interface: ``atillai-expense``."""
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import date

from .fa import fa_digits, format_toman, parse_number
from .jalali import format_jalali, gregorian_to_jalali
from .store import CATEGORIES, ExpenseStore, month_key, parse_month_key
from .web import serve


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="atillai-expense", description="مدیریت هزینه شخصی (AtillAI)")
    p.add_argument("--db", default="expenses.db", help="مسیر فایل SQLite (پیش‌فرض: expenses.db)")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("add", help="ثبت درآمد یا هزینه")
    a.add_argument("kind", choices=("income", "expense"))
    a.add_argument("amount", help="مبلغ به تومان (ارقام فارسی هم قبول است)")
    a.add_argument("category", choices=CATEGORIES)
    a.add_argument("--note", default=""); a.add_argument("--date", default=None, help="YYYY-MM-DD میلادی")

    ls = sub.add_parser("list", help="فهرست تراکنش‌ها"); ls.add_argument("--limit", type=int, default=30)
    s = sub.add_parser("summary", help="خلاصه ماه جلالی")
    s.add_argument("--month", default=None, help="ماه جلالی YYYY-MM (پیش‌فرض: ماه جاری)")
    b = sub.add_parser("budget", help="تعیین بودجه ماهانه یک دسته هزینه")
    b.add_argument("category"); b.add_argument("amount")
    b.add_argument("--month", default=None, help="ماه جلالی YYYY-MM (پیش‌فرض: ماه جاری)")
    sub.add_parser("balance", help="موجودی کلی")
    d = sub.add_parser("delete", help="حذف تراکنش"); d.add_argument("entry_id", type=int)
    sub.add_parser("demo", help="پر کردن پایگاه داده خالی با داده نمونه")
    sv = sub.add_parser("serve", help="اجرای رابط وب فارسی")
    sv.add_argument("--host", default="127.0.0.1"); sv.add_argument("--port", type=int, default=8001)
    return p


def _month_arg(text: str | None) -> tuple[int, int]:
    if text:
        return parse_month_key(text)
    jy, jm, _ = gregorian_to_jalali(date.today())
    return jy, jm


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    store = ExpenseStore(args.db)
    try:
        if args.command == "add":
            e = store.add_entry(args.kind, parse_number(args.amount), args.category,
                                args.note, args.date)
            print(f"ثبت شد: {'درآمد' if e.kind == 'income' else 'هزینه'} {format_toman(e.amount_toman)} "
                  f"({e.category}) در {fa_digits(format_jalali(date.fromisoformat(e.entry_date)))}")
        elif args.command == "list":
            for e in store.list_entries(args.limit):
                sign = "+" if e.kind == "income" else "−"
                print(f"#{fa_digits(e.id)}\t{fa_digits(format_jalali(date.fromisoformat(e.entry_date)))}\t"
                      f"{e.category}\t{sign} {format_toman(e.amount_toman)}\t{e.note}")
        elif args.command == "summary":
            jy, jm = _month_arg(args.month)
            s = store.monthly_summary(jy, jm)
            print(f"خلاصه {fa_digits(s.label)}: درآمد {format_toman(s.income_toman)} | "
                  f"هزینه {format_toman(s.expense_toman)} | تراز {format_toman(s.balance_toman)}")
            for row in store.chart_data(jy, jm):
                blocks = "█" * max(1, round(float(row["percent"]) / 5))  # type: ignore[arg-type]
                print(f"  {row['category']}\t{blocks}\t{format_toman(int(row['amount_toman']))}")  # type: ignore[arg-type]
            for b in s.budgets:
                print(f"  بودجه {b.category}: {format_toman(b.spent_toman)} از "
                      f"{format_toman(b.budget_toman)} ({fa_digits(b.percent_used)}٪) — "
                      f"باقی‌مانده {format_toman(b.remaining_toman)}")
        elif args.command == "budget":
            jy, jm = _month_arg(args.month)
            store.set_budget(args.category, month_key(jy, jm), parse_number(args.amount))
            print(f"بودجه {args.category} برای {fa_digits(month_key(jy, jm))}: "
                  f"{format_toman(parse_number(args.amount))}")
        elif args.command == "balance":
            print(f"موجودی کلی: {format_toman(store.balance())}")
        elif args.command == "delete":
            store.delete_entry(args.entry_id); print("تراکنش حذف شد ✓")
        elif args.command == "demo":
            added = store.seed_demo()
            print(f"{fa_digits(added)} تراکنش نمونه افزوده شد." if added
                  else "پایگاه داده خالی نیست؛ داده نمونه افزوده نشد.")
        elif args.command == "serve":
            serve(store, args.host, args.port)
    except (ValueError, KeyError) as exc:
        print(f"خطا: {exc}", file=sys.stderr)
        return 1
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
