"""Market-data pricing off a zero curve, plus z-spread solver."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .bond import Bond
from .daycount import DayCount, year_fraction
from .numerics import ctx, solve_decreasing
from .pricing import _prepare


@dataclass(frozen=True)
class ZeroCurve:
    """Continuously-compounded zero rates, linear interpolation in the rate,
    flat extrapolation, ACT/365F time axis."""

    valuation_date: date
    points: tuple

    def __post_init__(self) -> None:
        if not self.points:
            raise ValueError("curve needs at least one point")
        ds = [d for d, _ in self.points]
        if any(b <= a for a, b in zip(ds, ds[1:])):
            raise ValueError("curve dates must be strictly increasing")

    def _t(self, d: date) -> Decimal:
        return year_fraction(self.valuation_date, d, DayCount.ACT_365F)

    def zero_rate(self, d: date) -> Decimal:
        ts = [(self._t(pd), Decimal(r)) for pd, r in self.points]
        t = self._t(d)
        if t <= ts[0][0]:
            return ts[0][1]
        if t >= ts[-1][0]:
            return ts[-1][1]
        for (t0, r0), (t1, r1) in zip(ts, ts[1:]):
            if t0 <= t <= t1:
                return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
        raise AssertionError("unreachable")

    def discount_factor(self, d: date, spread: Decimal = Decimal(0)) -> Decimal:
        with ctx():
            t = self._t(d)
            return (-(self.zero_rate(d) + spread) * t).exp()


def dirty_from_curve(bond: Bond, settle: date, curve: ZeroCurve, spread: Decimal = Decimal(0)) -> Decimal:
    with ctx():
        prep = _prepare(bond, settle)
        total = Decimal(0)
        for cf, p in zip(prep.cashflows, prep.periods):
            pay = max(p.pay_date, settle)
            total += cf * curve.discount_factor(pay, spread)

        return total / curve.discount_factor(settle, spread) if settle != curve.valuation_date else total


def clean_from_curve(bond: Bond, settle: date, curve: ZeroCurve, spread: Decimal = Decimal(0)) -> Decimal:
    with ctx():
        return dirty_from_curve(bond, settle, curve, spread) - _prepare(bond, settle).accrued


def z_spread(bond: Bond, settle: date, curve: ZeroCurve, clean: Decimal | str) -> Decimal:
    """Constant spread over the zero curve that reprices the bond to ``clean``."""
    with ctx():
        target = Decimal(clean) + _prepare(bond, settle).accrued
        return solve_decreasing(
            lambda s: dirty_from_curve(bond, settle, curve, s) - target,
            None,
            Decimal("-0.5"), Decimal(5), Decimal("0.01"),
        )
