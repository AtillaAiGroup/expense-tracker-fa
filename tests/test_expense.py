from datetime import date, timedelta

import pytest

from atillai_expense_tracker import (
    ExpenseStore, fa_digits, format_toman, gregorian_to_jalali,
    jalali_to_gregorian, month_label, parse_number,
)
from atillai_expense_tracker.cli import main
from atillai_expense_tracker.jalali import format_jalali, is_leap_jalali
from atillai_expense_tracker.web import render_dashboard

# 2026-12-11 is 20 Azar 1405.
TODAY = date(2026, 12, 11)


@pytest.fixture()
def store():
    s = ExpenseStore(":memory:")
    yield s
    s.close()


def test_jalali_known_anchors():
    assert gregorian_to_jalali(date(2024, 3, 20)) == (1403, 1, 1)
    assert gregorian_to_jalali(date(2025, 3, 21)) == (1404, 1, 1)
    assert gregorian_to_jalali(date(2026, 12, 11)) == (1405, 9, 20)
    assert gregorian_to_jalali(date(1979, 2, 11)) == (1357, 11, 22)
    assert format_jalali(TODAY) == "1405/09/20"
    assert month_label(1405, 9) == "آذر 1405"


def test_jalali_roundtrip_and_leap():
    d = date(1995, 1, 1)
    for i in range(0, 365 * 35, 37):
        cur = d + timedelta(days=i)
        assert jalali_to_gregorian(*gregorian_to_jalali(cur)) == cur
    assert is_leap_jalali(1403) and not is_leap_jalali(1404)
    assert jalali_to_gregorian(1403, 12, 30) == date(2025, 3, 20)
    with pytest.raises(ValueError):
        jalali_to_gregorian(1404, 12, 30)  # 1404 is not a leap year


def test_add_entry_and_balance(store):
    store.add_entry("income", 10_000_000, "حقوق", entry_date="2026-12-01")
    store.add_entry("expense", 2_500_000, "خوراک", entry_date="2026-12-02")
    assert store.balance() == 7_500_000
    assert [e.category for e in store.list_entries()] == ["خوراک", "حقوق"]


def test_entry_validation(store):
    with pytest.raises(ValueError):
        store.add_entry("expense", 100, "حقوق")       # income category as expense
    with pytest.raises(ValueError):
        store.add_entry("income", 100, "خوراک")
    with pytest.raises(ValueError):
        store.add_entry("expense", 0, "خوراک")
    with pytest.raises(ValueError):
        store.add_entry("gift", 100, "خوراک")


def test_monthly_summary_jalali_grouping(store):
    store.add_entry("income", 45_000_000, "حقوق", entry_date="2026-12-01")   # Azar 1405
    store.add_entry("expense", 3_000_000, "خوراک", entry_date="2026-12-05")
    store.add_entry("expense", 1_000_000, "خوراک", entry_date="2026-12-10")
    store.add_entry("expense", 9_000_000, "مسکن", entry_date="2026-10-25")   # Aban 1405
    s = store.monthly_summary(1405, 9)
    assert s.label == "آذر 1405"
    assert s.income_toman == 45_000_000 and s.expense_toman == 4_000_000
    assert s.balance_toman == 41_000_000 and s.by_category == {"خوراک": 4_000_000}


def test_budgets_and_status(store):
    store.add_entry("expense", 4_000_000, "خوراک", entry_date="2026-12-05")
    store.set_budget("خوراک", "1405-09", 6_000_000)
    store.set_budget("خوراک", "1405-09", 5_000_000)  # upsert
    (b,) = store.monthly_summary(1405, 9).budgets
    assert b.budget_toman == 5_000_000 and b.spent_toman == 4_000_000
    assert b.remaining_toman == 1_000_000 and b.percent_used == 80.0
    with pytest.raises(ValueError):
        store.set_budget("حقوق", "1405-09", 100)
    with pytest.raises(ValueError):
        store.set_budget("خوراک", "1405-13", 100)


def test_chart_data_percentages(store):
    store.add_entry("expense", 4_000_000, "خوراک", entry_date="2026-12-05")
    store.add_entry("expense", 1_000_000, "تفریح", entry_date="2026-12-06")
    chart = store.chart_data(1405, 9)
    assert chart[0] == {"category": "خوراک", "amount_toman": 4_000_000, "percent": 100.0}
    assert chart[1]["percent"] == 25.0
    assert store.chart_data(1405, 1) == []


def test_delete_entry(store):
    e = store.add_entry("expense", 100, "خرید", entry_date="2026-12-01")
    store.delete_entry(e.id)
    assert store.balance() == 0
    with pytest.raises(KeyError):
        store.delete_entry(e.id)


def test_persian_formatting():
    assert fa_digits("1405/09/20") == "۱۴۰۵/۰۹/۲۰"
    assert format_toman(45_000_000) == "۴۵٬۰۰۰٬۰۰۰ تومان"
    assert parse_number("۴۵٬۰۰۰") == 45000 and parse_number("1,500") == 1500


def test_seed_demo_idempotent(store):
    assert store.seed_demo(TODAY) == 8
    assert store.seed_demo(TODAY) == 0
    s = store.current_month_summary(TODAY)
    assert s.income_toman == 50_000_000 and s.expense_toman > 0
    assert len(s.budgets) == 4


def test_dashboard_renders_chart_and_rtl(store):
    store.seed_demo(TODAY)
    page = render_dashboard(store, TODAY)
    assert 'dir="rtl"' in page and "مدیریت هزینه" in page
    assert "آذر ۱۴۰۵" in page and "bar-fill" in page and "بودجه ماهانه" in page


def test_dashboard_escapes_html(store):
    store.add_entry("expense", 100, "خرید", note="<b>x</b>", entry_date="2026-12-01")
    page = render_dashboard(store, TODAY)
    assert "<b>x</b>" not in page and "&lt;b&gt;" in page


def test_cli_demo_summary_balance(tmp_path, capsys):
    db = str(tmp_path / "exp.db")
    assert main(["--db", db, "demo"]) == 0
    assert main(["--db", db, "summary"]) == 0
    assert main(["--db", db, "balance"]) == 0
    out = capsys.readouterr().out
    assert "تراکنش نمونه" in out and "موجودی کلی" in out


def test_cli_add_persian_amount_and_month(tmp_path, capsys):
    db = str(tmp_path / "exp.db")
    assert main(["--db", db, "add", "expense", "۲۵۰۰۰۰", "خوراک", "--date", "2026-12-05"]) == 0
    assert main(["--db", db, "summary", "--month", "1405-09"]) == 0
    out = capsys.readouterr().out
    assert "آذر ۱۴۰۵" in out and "۲۵۰٬۰۰۰ تومان" in out
