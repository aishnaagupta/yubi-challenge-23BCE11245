"""Day-count conventions.

All year fractions are exact ``Decimal`` values (no float is ever involved).
"""
from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal
from enum import Enum


class DayCount(str, Enum):
    THIRTY_360_US = "30/360"
    THIRTY_E_360 = "30E/360"
    ACT_360 = "ACT/360"
    ACT_365F = "ACT/365F"
    ACT_ACT_ISDA = "ACT/ACT ISDA"
    ACT_ACT_ICMA = "ACT/ACT ICMA"


def _is_last_feb(d: date) -> bool:
    return d.month == 2 and d.day == calendar.monthrange(d.year, 2)[1]


def days_between(start: date, end: date, dc: DayCount) -> int:
    """Day count between two dates under ``dc`` (30/360 count or actual days)."""
    if end < start:
        raise ValueError(f"end {end} is before start {start}")
    if dc in (DayCount.THIRTY_360_US, DayCount.THIRTY_E_360):
        d1, d2 = start.day, end.day
        if dc is DayCount.THIRTY_360_US:
            if _is_last_feb(start) and _is_last_feb(end):
                d2 = 30
            if _is_last_feb(start):
                d1 = 30
            if d2 == 31 and d1 >= 30:
                d2 = 30
            if d1 == 31:
                d1 = 30
        else:
            d1, d2 = min(d1, 30), min(d2, 30)
        return (
            360 * (end.year - start.year)
            + 30 * (end.month - start.month)
            + (d2 - d1)
        )
    return (end - start).days


def _days_in_year(y: int) -> int:
    return 366 if calendar.isleap(y) else 365


def year_fraction(
    start: date,
    end: date,
    dc: DayCount,
    ref_start: date | None = None,
    ref_end: date | None = None,
    frequency: int | None = None,
) -> Decimal:
    """Exact year fraction between ``start`` and ``end``.

    ``ref_start``/``ref_end``/``frequency`` are required for ACT/ACT ICMA only.
    """
    days = days_between(start, end, dc)
    if dc in (DayCount.THIRTY_360_US, DayCount.THIRTY_E_360, DayCount.ACT_360):
        return Decimal(days) / 360
    if dc is DayCount.ACT_365F:
        return Decimal(days) / 365
    if dc is DayCount.ACT_ACT_ISDA:
        if start.year == end.year:
            return Decimal(days) / _days_in_year(start.year)
        first = (date(start.year + 1, 1, 1) - start).days
        last = (end - date(end.year, 1, 1)).days
        return (
            Decimal(first) / _days_in_year(start.year)
            + Decimal(end.year - start.year - 1)
            + Decimal(last) / _days_in_year(end.year)
        )
    if dc is DayCount.ACT_ACT_ICMA:
        if ref_start is None or ref_end is None or not frequency:
            raise ValueError("ACT/ACT ICMA needs ref_start, ref_end and frequency")
        ref_days = (ref_end - ref_start).days
        return Decimal(days) / (Decimal(frequency) * ref_days)
    raise ValueError(f"unsupported day count {dc}")
