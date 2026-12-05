from datetime import date
from decimal import Decimal

import pytest

from bondengine import Bond, DayCount
from bondengine.curve import ZeroCurve, clean_from_curve, z_spread
from bondengine.daycount import year_fraction
from bondengine import elasticity as el

D = Decimal
VAL = date(2026, 12, 7)


def curve(rate="0.05"):
    return ZeroCurve(VAL, ((date(2027, 12, 7), D(rate)), (date(2036, 12, 7), D(rate))))


def test_flat_curve_discount_factor():
    c = curve()
    t = year_fraction(VAL, date(2030, 12, 7), DayCount.ACT_365F)
    assert abs(c.discount_factor(date(2030, 12, 7)) - (-D("0.05") * t).exp()) < D("1e-25")


def test_curve_interpolation_and_extrapolation():
    c = ZeroCurve(VAL, ((date(2027, 12, 7), D("0.04")), (date(2029, 12, 7), D("0.06"))))
    assert c.zero_rate(date(2026, 12, 8)) == D("0.04")
    assert c.zero_rate(date(2040, 1, 1)) == D("0.06")
    assert D("0.04") < c.zero_rate(date(2028, 12, 7)) < D("0.06")


def test_z_spread_round_trip():
    b = Bond(coupon_rate=D("0.07"), frequency=2, issue_date=date(2024, 6, 1), maturity_date=date(2031, 6, 1),
             day_count=DayCount.THIRTY_360_US)
    c = curve()
    px = clean_from_curve(b, VAL, c, D("0.0123"))
    assert abs(z_spread(b, VAL, c, px) - D("0.0123")) < D("1e-15")


def test_zero_spread_prices_off_curve_and_spread_lowers_price():
    b = Bond(coupon_rate=D("0.07"), frequency=2, issue_date=date(2024, 6, 1), maturity_date=date(2031, 6, 1))
    c = curve()
    assert clean_from_curve(b, VAL, c, D("0.01")) < clean_from_curve(b, VAL, c)


def test_curve_validation():
    with pytest.raises(ValueError):
        ZeroCurve(VAL, ())
    with pytest.raises(ValueError):
        ZeroCurve(VAL, ((date(2028, 1, 1), D(1)), (date(2027, 1, 1), D(1))))


def test_fit_recovers_known_elasticity():
    prices = [90.0, 95.0, 100.0, 105.0, 110.0]
    qty = [1000 * p ** -1.5 for p in prices]
    fit = el.fit_constant_elasticity(prices, qty)
    assert fit.epsilon == pytest.approx(1.5, abs=1e-9) and fit.r_squared == pytest.approx(1.0)
    assert fit.demand(100.0) == pytest.approx(1000 * 100 ** -1.5)


def test_optimal_price_beats_neighbours():
    eps, cost = 2.5, 98.0
    p_star = el.revenue_maximising_price(cost, eps)
    profit = lambda p: (p - cost) * p ** -eps
    assert profit(p_star) > profit(p_star * 0.99) and profit(p_star) > profit(p_star * 1.01)


def test_elasticity_edge_cases():
    with pytest.raises(ValueError):
        el.revenue_maximising_price(98.0, 0.9)
    with pytest.raises(ValueError):
        el.fit_constant_elasticity([100, 100, 100], [1, 2, 3])
    with pytest.raises(ValueError):
        el.fit_constant_elasticity([1, 2], [1, 2])
    assert el.arc_elasticity(100, 1000, 110, 800) < 0
    assert el.elasticity_from_yield_sensitivity(2.0, 4.0) == pytest.approx(0.5)
