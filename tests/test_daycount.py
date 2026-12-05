from datetime import date
from decimal import Decimal

import pytest

from bondengine.daycount import DayCount, days_between, year_fraction


def test_30_360_us_month_end_rules():
    assert days_between(date(2020, 1, 31), date(2020, 3, 1), DayCount.THIRTY_360_US) == 31
    assert days_between(date(2021, 2, 28), date(2021, 3, 31), DayCount.THIRTY_360_US) == 30
    assert days_between(date(2021, 1, 30), date(2021, 3, 31), DayCount.THIRTY_360_US) == 60


def test_30e_360():
    assert days_between(date(2020, 1, 31), date(2020, 2, 29), DayCount.THIRTY_E_360) == 29
    assert days_between(date(2020, 1, 30), date(2020, 3, 31), DayCount.THIRTY_E_360) == 60


def test_actual_conventions_across_leap_year():
    assert year_fraction(date(2020, 1, 1), date(2021, 1, 1), DayCount.ACT_365F) == Decimal(366) / 365
    assert year_fraction(date(2020, 1, 1), date(2021, 1, 1), DayCount.ACT_360) == Decimal(366) / 360


def test_act_act_isda_splits_by_calendar_year():
    got = year_fraction(date(2019, 7, 1), date(2020, 7, 1), DayCount.ACT_ACT_ISDA)
    assert got == Decimal(184) / 365 + Decimal(182) / 366
    assert year_fraction(date(2021, 1, 1), date(2021, 7, 1), DayCount.ACT_ACT_ISDA) == Decimal(181) / 365

    assert year_fraction(date(2019, 1, 1), date(2021, 1, 1), DayCount.ACT_ACT_ISDA) == 2


def test_act_act_icma_full_period_is_one_over_frequency():
    got = year_fraction(date(2021, 1, 15), date(2021, 7, 15), DayCount.ACT_ACT_ICMA,
                        date(2021, 1, 15), date(2021, 7, 15), 2)
    assert got == Decimal(1) / 2


def test_icma_requires_reference_period():
    with pytest.raises(ValueError):
        year_fraction(date(2021, 1, 15), date(2021, 4, 15), DayCount.ACT_ACT_ICMA)


def test_reversed_dates_rejected():
    with pytest.raises(ValueError):
        days_between(date(2021, 2, 1), date(2021, 1, 1), DayCount.ACT_360)
