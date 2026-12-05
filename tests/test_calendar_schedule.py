from datetime import date
from decimal import Decimal

import pytest

from bondengine.bond import Bond, add_months
from bondengine.calendars import BusinessDayConvention as B
from bondengine.calendars import Calendar
from bondengine.daycount import DayCount


def test_business_day_conventions():
    cal = Calendar()
    sat = date(2026, 10, 31)
    assert cal.adjust(sat, B.FOLLOWING) == date(2026, 11, 2)
    assert cal.adjust(sat, B.MODIFIED_FOLLOWING) == date(2026, 10, 30)
    assert cal.adjust(sat, B.PRECEDING) == date(2026, 10, 30)
    assert cal.adjust(sat, B.UNADJUSTED) == sat


def test_holidays_are_skipped():
    cal = Calendar(holidays=[date(2026, 12, 7)])
    assert cal.adjust(date(2026, 12, 6), B.FOLLOWING) == date(2026, 12, 8)
    assert cal.add_business_days(date(2026, 12, 4), 1) == date(2026, 12, 8)


def test_add_months_clamps_and_eom():
    assert add_months(date(2024, 8, 31), 6) == date(2025, 2, 28)
    assert add_months(date(2023, 2, 28), 6, eom=True) == date(2023, 8, 31)
    assert add_months(date(2023, 2, 28), 6, eom=False) == date(2023, 8, 28)


def mk(**kw):
    base = dict(coupon_rate=Decimal("0.06"), frequency=2, issue_date=date(2020, 1, 15),
                maturity_date=date(2030, 1, 15), day_count=DayCount.THIRTY_360_US)
    base.update(kw)
    return Bond(**base)


def test_regular_schedule_dates_and_coupons():
    s = mk().schedule()
    assert len(s) == 20
    assert s[0].ref_end == date(2020, 7, 15) and s[-1].ref_end == date(2030, 1, 15)
    assert all(p.coupon == Decimal(3) for p in s)
    assert all(a.ref_end == b.ref_start for a, b in zip(s, s[1:]))


def test_short_first_stub_coupon_is_pro_rated():
    s = mk(issue_date=date(2020, 3, 1), maturity_date=date(2022, 1, 15)).schedule()
    first = s[0]
    assert first.ref_start == date(2020, 1, 15) and first.accrual_start == date(2020, 3, 1)
    assert Decimal(0) < first.coupon < Decimal(3)
    assert all(p.coupon == Decimal(3) for p in s[1:])


def test_eom_maturity_schedule_uses_month_ends():
    s = mk(issue_date=date(2023, 1, 1), maturity_date=date(2025, 2, 28), eom=True).schedule()
    assert [p.ref_end for p in s][:2] == [date(2023, 2, 28), date(2023, 8, 31)]


def test_pay_dates_are_adjusted_but_accrual_dates_are_not():
    s = mk(issue_date=date(2026, 1, 1), maturity_date=date(2028, 8, 15)).schedule()
    sat = next(p for p in s if p.ref_end == date(2027, 8, 15))
    assert sat.pay_date == date(2027, 8, 16)


@pytest.mark.parametrize("kw", [
    {"frequency": 3}, {"coupon_rate": Decimal("-0.01")},
    {"maturity_date": date(2020, 1, 15)},
])
def test_invalid_term_sheets_rejected(kw):
    with pytest.raises(ValueError):
        mk(**kw)
