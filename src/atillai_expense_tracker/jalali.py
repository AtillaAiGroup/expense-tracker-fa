"""Gregorian <-> Jalali (Persian) calendar conversion, implemented from scratch.

Uses the arithmetic 33-year-cycle algorithm (the same family as the well-known
jalaali algorithm): leap years follow the 2820-year grand cycle breaks table,
which matches the official Iranian calendar for the years people actually use.
No third-party dependency.
"""
from __future__ import annotations

from datetime import date

MONTH_NAMES: tuple[str, ...] = (
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
)
_BREAKS = (-61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181, 1210,
           1635, 2060, 2097, 2192, 2262, 2324, 2394, 2456, 3178)


def _div(a: int, b: int) -> int:
    return int(a / b) if (a < 0) != (b < 0) and a % b else a // b


def _mod(a: int, b: int) -> int:
    return a - _div(a, b) * b


def _jal_cal(jy: int) -> tuple[int, int, int]:
    """Return (leap_indicator, gregorian_year, march_day_of_farvardin_1)."""
    bl, gy, leap_j, jp = len(_BREAKS), jy + 621, -14, _BREAKS[0]
    jump = 0
    for i in range(1, bl):
        jm = _BREAKS[i]
        jump = jm - jp
        if jy < jm:
            break
        leap_j += _div(jump, 33) * 8 + _div(_mod(jump, 33), 4)
        jp = jm
    n = jy - jp
    leap_j += _div(n, 33) * 8 + _div(_mod(n, 33) + 3, 4)
    if _mod(jump, 33) == 4 and jump - n == 4:
        leap_j += 1
    leap_g = _div(gy, 4) - _div((_div(gy, 100) + 1) * 3, 4) - 150
    march = 20 + leap_j - leap_g
    if jump - n < 6:
        n = n - jump + _div(jump + 4, 33) * 33
    leap = _mod(_mod(n + 1, 33) - 1, 4)
    if leap == -1:
        leap = 4
    return leap, gy, march


def is_leap_jalali(jy: int) -> bool:
    return _jal_cal(jy)[0] == 0


def jalali_month_days(jy: int, jm: int) -> int:
    if not 1 <= jm <= 12:
        raise ValueError(f"ماه جلالی نامعتبر: {jm}")
    if jm <= 6:
        return 31
    if jm <= 11:
        return 30
    return 30 if is_leap_jalali(jy) else 29


def gregorian_to_jalali(d: date) -> tuple[int, int, int]:
    """Convert a Gregorian ``date`` to ``(jalali_year, month, day)``."""
    gy, gm, gd = d.year, d.month, d.day
    jy = gy - 621
    leap, _, march = _jal_cal(jy)
    # Days since Farvardin 1 of jy (which falls on March `march` of gy).
    g_days = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    day_of_year = g_days[gm - 1] + gd + (1 if gm > 2 and _is_greg_leap(gy) else 0)
    march_doy = 59 + march + (1 if _is_greg_leap(gy) else 0)  # Jan31+Feb28 + march
    k = day_of_year - march_doy
    if k >= 0:
        if k <= 185:
            return jy, 1 + k // 31, k % 31 + 1
        k -= 186
    else:
        jy -= 1
        k += 179
        if leap == 1:  # previous Jalali year was a leap year
            k += 1
    return jy, 7 + k // 30, k % 30 + 1


def _is_greg_leap(gy: int) -> bool:
    return gy % 4 == 0 and (gy % 100 != 0 or gy % 400 == 0)


def jalali_to_gregorian(jy: int, jm: int, jd: int) -> date:
    """Convert a Jalali date to a Gregorian ``date`` (validates the day)."""
    if not 1 <= jd <= jalali_month_days(jy, jm):
        raise ValueError(f"روز جلالی نامعتبر: {jy}/{jm}/{jd}")
    _, gy, march = _jal_cal(jy)
    start = date(gy, 3, march)
    offset = (jm - 1) * 31 - (jm // 7) * (jm - 7) + jd - 1 if jm <= 7 else \
        186 + (jm - 7) * 30 + jd - 1
    from datetime import timedelta
    return start + timedelta(days=offset)


def month_label(jy: int, jm: int) -> str:
    """e.g. ``آذر ۱۴۰۵`` (with Latin digits; format with fa_digits for display)."""
    if not 1 <= jm <= 12:
        raise ValueError(f"ماه جلالی نامعتبر: {jm}")
    return f"{MONTH_NAMES[jm - 1]} {jy}"


def format_jalali(d: date) -> str:
    jy, jm, jd = gregorian_to_jalali(d)
    return f"{jy:04d}/{jm:02d}/{jd:02d}"
