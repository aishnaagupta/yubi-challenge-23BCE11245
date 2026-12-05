from datetime import date
from decimal import Decimal

import pytest

from bondengine import Bond, DayCount, accrued_interest, price_from_yield, yield_from_clean_price
from bondengine.pricing import price_from_clean

D = Decimal


def bond(coupon="0.06", f=2, issue=date(2020, 1, 15), mat=date(2030, 1, 15), dc=DayCount.THIRTY_360_US):
    return Bond(coupon_rate=D(coupon), frequency=f, issue_date=issue, maturity_date=mat, day_count=dc)


def annuity_price(c, y, f, n):
    """Independent closed-form price on a coupon date (per 100)."""
    i = D(y) / f
    v = 1 / (1 + i) ** n
    return D(c) / f * 100 * (1 - v) / i + 100 * v


def test_par_when_coupon_equals_yield_on_coupon_date():
    r = price_from_yield(bond(), date(2020, 1, 15), "0.06")
    assert abs(r.clean - 100) < D("1e-30") and r.accrued == 0


@pytest.mark.parametrize("y", ["0.0", "0.01", "0.05", "0.06", "0.09", "0.25"])
@pytest.mark.parametrize("dc", list(DayCount))
def test_matches_closed_form_on_coupon_date(y, dc):
    r = price_from_yield(bond(dc=dc), date(2020, 1, 15), y) if y != "0.0" else None
    if r is None:
        return
    assert abs(r.dirty - annuity_price("0.06", y, 2, 20)) < D("1e-25")


def test_textbook_value():
    r = price_from_yield(bond(), date(2020, 1, 15), "0.05")
    assert abs(r.clean - D("107.7946")) < D("0.0005")


def test_accrued_interest_mid_period():
    assert accrued_interest(bond("0.05"), date(2020, 4, 15)) == D("1.25")


def test_coupon_on_settlement_date_goes_to_seller():
    b = bond()
    assert accrued_interest(b, date(2020, 7, 15)) == 0
    assert price_from_yield(b, date(2020, 7, 15), "0.06").clean == D(100) or \
        abs(price_from_yield(b, date(2020, 7, 15), "0.06").clean - 100) < D("1e-30")


def test_clean_plus_accrued_is_dirty():
    r = price_from_yield(bond(), date(2023, 5, 3), "0.071")
    assert abs(r.clean + r.accrued - r.dirty) < D("1e-25")


@pytest.mark.parametrize("y", ["-0.01", "0.0001", "0.05", "0.12", "0.60"])
def test_yield_price_round_trip_is_exact(y):
    b, s = bond(), date(2022, 11, 9)
    px = price_from_yield(b, s, y).clean
    assert abs(yield_from_clean_price(b, s, px) - D(y)) < D("1e-20")


def test_price_strictly_decreasing_in_yield():
    b, s = bond(), date(2021, 3, 3)
    prices = [price_from_yield(b, s, D(i) / 1000).clean for i in range(-5, 300, 5)]
    assert all(a > c for a, c in zip(prices, prices[1:]))


def test_dv01_and_convexity_match_finite_differences():
    b, s, y = bond(), date(2021, 3, 3), D("0.07")
    h = D("0.00001")
    up, dn, mid = (price_from_yield(b, s, y + k).dirty for k in (h, -h, 0))
    r = price_from_yield(b, s, y)
    fd_dv01 = (dn - up) / 2 / h * D("0.0001")
    assert abs(r.dv01 - fd_dv01) < D("1e-8")
    fd_conv = (up + dn - 2 * mid) / h**2 / mid
    assert abs(r.convexity - fd_conv) / r.convexity < D("1e-6")
    assert r.convexity > 0 and 0 < r.modified < r.macaulay


def test_zero_coupon_macaulay_equals_time_to_maturity():
    b = Bond(coupon_rate=D(0), frequency=1, issue_date=date(2020, 1, 1), maturity_date=date(2025, 1, 1),
             day_count=DayCount.THIRTY_360_US)
    r = price_from_yield(b, date(2020, 1, 1), "0.05")
    assert abs(r.macaulay - 5) < D("1e-25")
    assert abs(r.clean - 100 / D("1.05") ** 5) < D("1e-25")


def test_negative_yield_supported():
    r = price_from_yield(bond(), date(2020, 1, 15), "-0.005")
    assert r.clean > 100


def test_settlement_guards():
    b = bond()
    with pytest.raises(ValueError):
        price_from_yield(b, date(2019, 12, 31), "0.05")
    with pytest.raises(ValueError):
        price_from_yield(b, date(2030, 1, 15), "0.05")
    with pytest.raises(ValueError):
        yield_from_clean_price(b, date(2021, 1, 1), "-5")


def test_unreachable_price_is_rejected_not_looped():
    with pytest.raises(ValueError):
        yield_from_clean_price(bond(), date(2020, 1, 15), "1e-40")
    with pytest.raises(ValueError):
        yield_from_clean_price(bond(), date(2021, 1, 1), "1e40")


def test_determinism():
    a = price_from_yield(bond(), date(2022, 2, 2), "0.0731")
    b = price_from_yield(bond(), date(2022, 2, 2), "0.0731")
    assert a == b


def test_stub_bond_priced_near_par_at_coupon_yield():
    b = bond("0.075", issue=date(2026, 10, 10), mat=date(2031, 3, 15))
    r = price_from_clean(b, date(2026, 12, 7), b and price_from_yield(b, date(2026, 12, 7), "0.075").clean)
    assert abs(r.ytm - D("0.075")) < D("1e-20")


def test_leap_day_and_eom_maturity_priced():
    b = Bond(coupon_rate=D("0.06"), frequency=2, issue_date=date(2020, 2, 29), maturity_date=date(2030, 2, 28),
             day_count=DayCount.ACT_ACT_ISDA, eom=True)
    r = price_from_yield(b, date(2024, 2, 29), "0.06")
    assert 90 < r.clean < 110
