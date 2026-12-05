"""Business-day calendar and adjustment conventions."""
from __future__ import annotations

from datetime import date, timedelta
from enum import Enum
from typing import Iterable


class BusinessDayConvention(str, Enum):
    UNADJUSTED = "UNADJUSTED"
    FOLLOWING = "FOLLOWING"
    MODIFIED_FOLLOWING = "MODIFIED_FOLLOWING"
    PRECEDING = "PRECEDING"


class Calendar:
    """Weekend (Sat/Sun by default) plus an explicit holiday set."""

    def __init__(self, holidays: Iterable[date] = (), weekend: tuple[int, ...] = (5, 6)):
        self.holidays = frozenset(holidays)
        self.weekend = tuple(weekend)

    def is_business_day(self, d: date) -> bool:
        return d.weekday() not in self.weekend and d not in self.holidays

    def adjust(self, d: date, bdc: BusinessDayConvention) -> date:
        if bdc is BusinessDayConvention.UNADJUSTED or self.is_business_day(d):
            return d
        if bdc is BusinessDayConvention.FOLLOWING:
            return self._roll(d, 1)
        if bdc is BusinessDayConvention.PRECEDING:
            return self._roll(d, -1)
        if bdc is BusinessDayConvention.MODIFIED_FOLLOWING:
            nxt = self._roll(d, 1)
            return nxt if nxt.month == d.month else self._roll(d, -1)
        raise ValueError(f"unsupported convention {bdc}")

    def add_business_days(self, d: date, n: int) -> date:
        step = 1 if n >= 0 else -1
        remaining = abs(n)
        cur = d
        while remaining:
            cur += timedelta(days=step)
            if self.is_business_day(cur):
                remaining -= 1
        return cur

    def _roll(self, d: date, step: int) -> date:
        cur = d
        while not self.is_business_day(cur):
            cur += timedelta(days=step)
        return cur
