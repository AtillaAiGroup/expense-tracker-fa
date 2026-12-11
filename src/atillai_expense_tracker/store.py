"""Core expense-tracker logic and SQLite storage.

Entries are stored with Gregorian ISO dates (unambiguous sorting) and grouped
for reporting by their Jalali year/month. Budgets are per category per Jalali
month, keyed ``YYYY-MM`` in Jalali terms.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from .jalali import gregorian_to_jalali, month_label

INCOME_CATEGORIES: tuple[str, ...] = ("حقوق", "فروش", "سایر درآمد")
EXPENSE_CATEGORIES: tuple[str, ...] = (
    "خوراک", "حمل‌ونقل", "مسکن", "قبوض", "درمان", "آموزش", "تفریح", "خرید", "سایر")
CATEGORIES: tuple[str, ...] = INCOME_CATEGORIES + EXPENSE_CATEGORIES
KINDS = ("income", "expense")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS entries(
  id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL CHECK(kind IN ('income','expense')),
  amount_toman INTEGER NOT NULL CHECK(amount_toman > 0), category TEXT NOT NULL,
  note TEXT DEFAULT '', entry_date TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS budgets(
  category TEXT NOT NULL, jalali_month TEXT NOT NULL, amount_toman INTEGER NOT NULL CHECK(amount_toman >= 0),
  PRIMARY KEY(category, jalali_month));
"""


@dataclass(frozen=True)
class Entry:
    id: int; kind: str; amount_toman: int; category: str; note: str; entry_date: str

    @property
    def jalali(self) -> tuple[int, int, int]:
        return gregorian_to_jalali(date.fromisoformat(self.entry_date))


@dataclass(frozen=True)
class BudgetStatus:
    category: str; budget_toman: int; spent_toman: int

    @property
    def remaining_toman(self) -> int:
        return self.budget_toman - self.spent_toman

    @property
    def percent_used(self) -> float:
        return round(100.0 * self.spent_toman / self.budget_toman, 1) if self.budget_toman else 0.0


@dataclass(frozen=True)
class MonthlySummary:
    jalali_year: int; jalali_month: int; income_toman: int; expense_toman: int
    by_category: dict[str, int]; budgets: list[BudgetStatus]

    @property
    def balance_toman(self) -> int:
        return self.income_toman - self.expense_toman

    @property
    def label(self) -> str:
        return month_label(self.jalali_year, self.jalali_month)


def month_key(jy: int, jm: int) -> str:
    return f"{jy:04d}-{jm:02d}"


def parse_month_key(text: str) -> tuple[int, int]:
    try:
        jy_s, jm_s = text.strip().split("-")
        jy, jm = int(jy_s), int(jm_s)
    except ValueError:
        raise ValueError(f"ماه جلالی باید به شکل YYYY-MM باشد: {text}") from None
    if not 1 <= jm <= 12:
        raise ValueError(f"ماه جلالی نامعتبر: {text}")
    return jy, jm


class ExpenseStore:
    """SQLite-backed store. ``path=':memory:'`` works for tests."""

    def __init__(self, path: str | Path = "expenses.db") -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(_SCHEMA)
        self._db.commit()

    def close(self) -> None:
        self._db.close()

    def add_entry(self, kind: str, amount_toman: int, category: str,
                  note: str = "", entry_date: str | None = None) -> Entry:
        if kind not in KINDS:
            raise ValueError("نوع تراکنش باید income یا expense باشد")
        allowed = INCOME_CATEGORIES if kind == "income" else EXPENSE_CATEGORIES
        if category not in allowed:
            raise ValueError(f"دسته‌بندی نامعتبر برای {kind}: {category} (گزینه‌ها: {'، '.join(allowed)})")
        if int(amount_toman) <= 0:
            raise ValueError("مبلغ باید مثبت باشد")
        entry_date = entry_date or date.today().isoformat()
        date.fromisoformat(entry_date)
        cur = self._db.execute(
            "INSERT INTO entries(kind,amount_toman,category,note,entry_date) VALUES(?,?,?,?,?)",
            (kind, int(amount_toman), category, note.strip(), entry_date))
        self._db.commit()
        row = self._db.execute("SELECT * FROM entries WHERE id=?", (cur.lastrowid,)).fetchone()
        return Entry(**dict(row))

    def list_entries(self, limit: int = 100) -> list[Entry]:
        rows = self._db.execute(
            "SELECT * FROM entries ORDER BY entry_date DESC, id DESC LIMIT ?", (limit,)).fetchall()
        return [Entry(**dict(r)) for r in rows]

    def delete_entry(self, entry_id: int) -> None:
        cur = self._db.execute("DELETE FROM entries WHERE id=?", (entry_id,))
        self._db.commit()
        if cur.rowcount == 0:
            raise KeyError(f"تراکنش {entry_id} یافت نشد")

    def balance(self) -> int:
        row = self._db.execute(
            "SELECT COALESCE(SUM(CASE kind WHEN 'income' THEN amount_toman ELSE -amount_toman END),0) b "
            "FROM entries").fetchone()
        return int(row["b"])

    def set_budget(self, category: str, jalali_month: str, amount_toman: int) -> None:
        if category not in EXPENSE_CATEGORIES:
            raise ValueError(f"بودجه فقط برای دسته‌های هزینه است: {category}")
        parse_month_key(jalali_month)
        if int(amount_toman) < 0:
            raise ValueError("بودجه نمی‌تواند منفی باشد")
        self._db.execute(
            "INSERT INTO budgets(category,jalali_month,amount_toman) VALUES(?,?,?) "
            "ON CONFLICT(category,jalali_month) DO UPDATE SET amount_toman=excluded.amount_toman",
            (category, jalali_month, int(amount_toman)))
        self._db.commit()

    def monthly_summary(self, jy: int, jm: int) -> MonthlySummary:
        entries = [e for e in self.list_entries(limit=100_000) if e.jalali[:2] == (jy, jm)]
        income = sum(e.amount_toman for e in entries if e.kind == "income")
        expense = sum(e.amount_toman for e in entries if e.kind == "expense")
        by_category: dict[str, int] = {}
        for e in entries:
            if e.kind == "expense":
                by_category[e.category] = by_category.get(e.category, 0) + e.amount_toman
        by_category = dict(sorted(by_category.items(), key=lambda kv: -kv[1]))
        rows = self._db.execute(
            "SELECT category, amount_toman FROM budgets WHERE jalali_month=? ORDER BY category",
            (month_key(jy, jm),)).fetchall()
        budgets = [BudgetStatus(r["category"], int(r["amount_toman"]),
                                by_category.get(r["category"], 0)) for r in rows]
        return MonthlySummary(jy, jm, income, expense, by_category, budgets)

    def current_month_summary(self, today: date | None = None) -> MonthlySummary:
        jy, jm, _ = gregorian_to_jalali(today or date.today())
        return self.monthly_summary(jy, jm)

    def chart_data(self, jy: int, jm: int) -> list[dict[str, object]]:
        """Bar-chart rows for the UI: category, amount, width percent of the max."""
        by_category = self.monthly_summary(jy, jm).by_category
        peak = max(by_category.values(), default=0)
        return [{"category": c, "amount_toman": v,
                 "percent": round(100.0 * v / peak, 1) if peak else 0.0}
                for c, v in by_category.items()]

    def seed_demo(self, today: date | None = None) -> int:
        """Insert demo entries/budgets (only into an empty database)."""
        if self.list_entries(limit=1):
            return 0
        today = today or date.today()
        jy, jm, _ = gregorian_to_jalali(today)
        samples: list[tuple[str, int, str, str, int]] = [
            ("income", 45_000_000, "حقوق", "حقوق ماهانه", -10),
            ("expense", 6_500_000, "مسکن", "اجاره خانه", -9),
            ("expense", 2_300_000, "خوراک", "خرید هفتگی بازار", -6),
            ("expense", 850_000, "حمل‌ونقل", "بنزین و اسنپ", -4),
            ("expense", 1_200_000, "قبوض", "برق و اینترنت", -3),
            ("expense", 1_750_000, "خوراک", "رستوران با خانواده", -1),
            ("income", 5_000_000, "فروش", "فروش پروژه فریلنسری", 0),
            ("expense", 900_000, "تفریح", "سینما و کتاب", 0),
        ]
        for kind, amount, category, note, offset in samples:
            self.add_entry(kind, amount, category, note,
                           (today + timedelta(days=offset)).isoformat())
        for category, amount in (("خوراک", 6_000_000), ("حمل‌ونقل", 2_000_000),
                                 ("تفریح", 1_500_000), ("مسکن", 7_000_000)):
            self.set_budget(category, month_key(jy, jm), amount)
        return len(samples)
