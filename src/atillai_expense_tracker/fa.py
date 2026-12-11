"""Persian digit / money formatting helpers (stdlib only)."""
from __future__ import annotations

_FA = "۰۱۲۳۴۵۶۷۸۹"
_TO_FA = str.maketrans("0123456789", _FA)
_TO_EN = str.maketrans(_FA + "٠١٢٣٤٥٦٧٨٩", "0123456789" * 2)


def fa_digits(value: object) -> str:
    """Return *value* as text with Persian digits."""
    return str(value).translate(_TO_FA)


def parse_number(text: str | int | float) -> int:
    """Parse an integer written with Latin/Persian/Arabic digits and separators."""
    if isinstance(text, (int, float)):
        return int(text)
    cleaned = str(text).translate(_TO_EN).replace(",", "").replace("٬", "").replace(" ", "").strip()
    if not cleaned:
        raise ValueError("عدد خالی است")
    return int(float(cleaned))


def format_toman(amount: int) -> str:
    """Format an amount in Toman with thousand separators and Persian digits."""
    sign = "-" if amount < 0 else ""
    grouped = f"{abs(int(amount)):,}".replace(",", "٬")
    return f"{sign}{fa_digits(grouped)} تومان"
