"""Bond pricing: accrued interest, price<->yield, risk measures.

Conventions (documented in README):
  * Yield is the street yield, compounded at the bond's coupon frequency.
  * Dirty price = sum_k CF_k * (1 + y/f)^-(w + k), w = fraction of the current
    period remaining; cash flows are per 100 nominal.
  * Accrued interest = regular coupon * period-fraction elapsed since accrual start.
  * Coupons paid ON the settlement date belong to the seller (not in the PV).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .bond import HUNDRED, Bond, Period
from .daycount import year_fraction
from .numerics import ctx, quantize, solve_decreasing

ONE = Decimal(1)
BP = Decimal("0.0001")


@dataclass(frozen=True)
class PriceResult:
    ytm: Decimal
    clean: Decimal
    dirty: Decimal
    accrued: Decimal
    macaulay: Decimal
    modified: Decimal
    convexity: Decimal
    dv01: Decimal

    def rounded(self, price_dp: int = 6, yield_dp: int = 10, risk_dp: int = 6) -> dict:
        return {
            "ytm": str(quantize(self.ytm, yield_dp)),
            "clean_price": str(quantize(self.clean, price_dp)),
            "dirty_price": str(quantize(self.dirty, price_dp)),
            "accrued_interest": str(quantize(self.accrued, price_dp)),
            "macaulay_duration": str(quantize(self.macaulay, risk_dp)),
            "modified_duration": str(quantize(self.modified, risk_dp)),
            "convexity": str(quantize(self.convexity, risk_dp)),
            "dv01": str(quantize(self.dv01, risk_dp)),
        }


@dataclass(frozen=True)
class _Prepared:
    cashflows: tuple
    periods: tuple
    w: Decimal
    accrued: Decimal
    frequency: int


def _period_fraction(bond: Bond, a: date, b: date, p: Period) -> Decimal:
    return year_fraction(a, b, bond.day_count, p.ref_start, p.ref_end, bond.frequency) * bond.frequency


def _validate_settle(bond: Bond, settle: date) -> None:
    if settle < bond.issue_date:
        raise ValueError("settlement is before issue date")
    if settle >= bond.maturity_date:
        raise ValueError("settlement must be before maturity")


def _prepare(bond: Bond, settle: date) -> _Prepared:
    _validate_settle(bond, settle)
    periods = bond.schedule()
    idx = next(i for i, p in enumerate(periods) if p.ref_end > settle)
    cur = periods[idx]
    f = Decimal(bond.frequency)
    elapsed = min(_period_fraction(bond, cur.ref_start, settle, cur), ONE)
    w = ONE - elapsed
    regular = HUNDRED * bond.coupon_rate / f
    accrued = regular * _period_fraction(bond, cur.accrual_start, settle, cur)
    rem = periods[idx:]
    cfs = [p.coupon for p in rem]
    cfs[-1] = cfs[-1] + bond.redemption
    return _Prepared(tuple(cfs), tuple(rem), w, accrued, bond.frequency)


def accrued_interest(bond: Bond, settle: date) -> Decimal:
    with ctx():
        return _prepare(bond, settle).accrued


def _dirty(prep: _Prepared, y: Decimal) -> Decimal:
    f = Decimal(prep.frequency)
    v = ONE / (ONE + y / f)
    term = v ** prep.w
    total = Decimal(0)
    for cf in prep.cashflows:
        total += cf * term
        term *= v
    return total


def _dirty_slope(prep: _Prepared, y: Decimal) -> Decimal:
    f = Decimal(prep.frequency)
    v = ONE / (ONE + y / f)
    term = v ** prep.w
    total = Decimal(0)
    for k, cf in enumerate(prep.cashflows):
        total += cf * (prep.w + k) * term
        term *= v
    return -total * v / f


def _risk(prep: _Prepared, y: Decimal, dirty: Decimal):
    f = Decimal(prep.frequency)
    v = ONE / (ONE + y / f)
    term = v ** prep.w
    s1 = s2 = Decimal(0)
    for k, cf in enumerate(prep.cashflows):
        t = prep.w + k
        pv = cf * term
        s1 += t * pv
        s2 += t * (t + 1) * pv
        term *= v
    macaulay = s1 / f / dirty
    modified = macaulay * v
    convexity = s2 * v * v / (f * f) / dirty
    return macaulay, modified, convexity, modified * dirty * BP


def price_from_yield(bond: Bond, settle: date, ytm: Decimal | str) -> PriceResult:
    with ctx():
        y = Decimal(ytm)
        prep = _prepare(bond, settle)
        if ONE + y / prep.frequency <= 0:
            raise ValueError("yield too negative for the coupon frequency")
        dirty = _dirty(prep, y)
        mac, mod, conv, dv01 = _risk(prep, y, dirty)
        return PriceResult(y, dirty - prep.accrued, dirty, prep.accrued, mac, mod, conv, dv01)


def yield_from_clean_price(bond: Bond, settle: date, clean: Decimal | str) -> Decimal:
    with ctx():
        clean = Decimal(clean)
        if clean <= 0:
            raise ValueError("clean price must be positive")
        prep = _prepare(bond, settle)
        target = clean + prep.accrued
        f = Decimal(prep.frequency)
        lo, hi = Decimal("-0.9") * f, Decimal(50)
        guess = bond.coupon_rate if bond.coupon_rate > 0 else Decimal("0.05")
        return solve_decreasing(
            lambda y: _dirty(prep, y) - target,
            lambda y: _dirty_slope(prep, y),
            lo, hi, guess,
        )


def price_from_clean(bond: Bond, settle: date, clean: Decimal | str) -> PriceResult:
    """Convenience: solve the yield, then return the full result."""
    y = yield_from_clean_price(bond, settle, clean)
    return price_from_yield(bond, settle, y)
