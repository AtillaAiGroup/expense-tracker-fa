"""AtillAI Expense Tracker — Persian-first personal finance, zero dependencies."""
from .fa import fa_digits, format_toman, parse_number
from .jalali import format_jalali, gregorian_to_jalali, jalali_to_gregorian, month_label
from .store import (
    CATEGORIES, EXPENSE_CATEGORIES, INCOME_CATEGORIES,
    BudgetStatus, Entry, ExpenseStore, MonthlySummary,
)

__version__ = "0.1.0"
__all__ = ["CATEGORIES", "EXPENSE_CATEGORIES", "INCOME_CATEGORIES", "BudgetStatus",
           "Entry", "ExpenseStore", "MonthlySummary", "fa_digits", "format_jalali",
           "format_toman", "gregorian_to_jalali", "jalali_to_gregorian",
           "month_label", "parse_number", "__version__"]
