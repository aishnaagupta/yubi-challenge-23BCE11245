"""Runtime invariant audit over randomized bonds (also reused by the tests)."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from .pricing import price_from_yield, yield_from_clean_price
from .serialization import bond_from_dict
from .synthetic import random_requests

YIELD_TOL = Decimal("1e-14")
PRICE_TOL = Decimal("1e-12")


def audit(n: int = 1500, seed: int = 11) -> dict:
    """Return a dict of invariant -> number of violations (all should be 0)."""
    viol = {
        "price_yield_round_trip": 0,
        "clean_plus_accrued_equals_dirty": 0,
        "price_decreasing_in_yield": 0,
        "accrued_non_negative": 0,
        "convexity_positive": 0,
    }
    for req in random_requests(n, seed):
        bond = bond_from_dict(req["bond"])
        settle = date.fromisoformat(req["settle"])
        y = Decimal(req["ytm"])
        r = price_from_yield(bond, settle, y)
        if abs(yield_from_clean_price(bond, settle, r.clean) - y) > YIELD_TOL:
            viol["price_yield_round_trip"] += 1
        if abs(r.clean + r.accrued - r.dirty) > PRICE_TOL:
            viol["clean_plus_accrued_equals_dirty"] += 1
        if price_from_yield(bond, settle, y + Decimal("0.001")).clean >= r.clean:
            viol["price_decreasing_in_yield"] += 1
        if r.accrued < 0:
            viol["accrued_non_negative"] += 1
        if r.convexity <= 0:
            viol["convexity_positive"] += 1
    return viol
