"""Bond term-sheet model and coupon-schedule generation."""
from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from functools import lru_cache

from .calendars import BusinessDayConvention, Calendar
from .daycount import DayCount, year_fraction

VALID_FREQUENCIES = (1, 2, 4, 12)
HUNDRED = Decimal(100)


@dataclass(frozen=True)
class Bond:
    """Fixed-rate bullet bond. Cash flows are expressed per 100 nominal."""

    coupon_rate: Decimal
    frequency: int
    issue_date: date
    maturity_date: date
    day_count: DayCount = DayCount.THIRTY_360_US
    bdc: BusinessDayConvention = BusinessDayConvention.FOLLOWING
    eom: bool = False
    redemption: Decimal = HUNDRED
    face: Decimal = HUNDRED
    holidays: frozenset = field(default_factory=frozenset)
    isin: str = ""

    def __post_init__(self) -> None:
        if self.frequency not in VALID_FREQUENCIES:
            raise ValueError(f"frequency must be one of {VALID_FREQUENCIES}")
        if self.coupon_rate < 0:
            raise ValueError("coupon_rate must be >= 0")
        if self.maturity_date <= self.issue_date:
            raise ValueError("maturity_date must be after issue_date")
        if self.redemption <= 0 or self.face <= 0:
            raise ValueError("redemption and face must be positive")

    @property
    def calendar(self) -> Calendar:
        return Calendar(self.holidays)

    def schedule(self) -> tuple["Period", ...]:
        return build_schedule(self)


@dataclass(frozen=True)
class Period:
    ref_start: date
    ref_end: date
    accrual_start: date
    pay_date: date
    coupon: Decimal


def add_months(d: date, months: int, eom: bool = False) -> date:
    idx = d.year * 12 + (d.month - 1) + months
    y, m = divmod(idx, 12)
    m += 1
    last = calendar.monthrange(y, m)[1]
    if eom and d.day == calendar.monthrange(d.year, d.month)[1]:
        return date(y, m, last)
    return date(y, m, min(d.day, last))


@lru_cache(maxsize=8192)
def build_schedule(bond: Bond) -> tuple[Period, ...]:
    """Backward-generated schedule from maturity; short first stub if needed."""
    step = 12 // bond.frequency
    ends = [bond.maturity_date]
    k = 1
    while True:
        d = add_months(bond.maturity_date, -k * step, bond.eom)
        if d <= bond.issue_date:
            first_ref_start = d
            break
        ends.append(d)
        k += 1
    ends.reverse()
    cal = bond.calendar
    f = Decimal(bond.frequency)
    regular = HUNDRED * bond.coupon_rate / f
    periods = []
    prev = first_ref_start
    for end in ends:
        accrual_start = max(prev, bond.issue_date)
        if accrual_start > prev:
            frac = year_fraction(accrual_start, end, bond.day_count, prev, end, bond.frequency) * f
            coupon = regular * frac
        else:
            coupon = regular
        periods.append(
            Period(prev, end, accrual_start, cal.adjust(end, bond.bdc), coupon)
        )
        prev = end
    return tuple(periods)
