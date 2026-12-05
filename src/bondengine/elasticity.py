"""Price elasticity of demand for bonds.

Model: constant-elasticity demand  Q(P) = A * P^(-eps),  eps > 0.
Fitted by log-log OLS on observed (clean price, quantity) pairs - e.g. order
book / RFQ fills at different price levels. This is an analytics layer that
sits *beside* the deterministic pricing core (it never feeds back into it).

Link to the pricing core: since d ln P / d y = -ModifiedDuration, an observed
sensitivity of demand to yield converts into a price elasticity.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class DemandFit:
    epsilon: float
    scale: float
    r_squared: float
    n: int

    def demand(self, price: float) -> float:
        return self.scale * price ** (-self.epsilon)


def fit_constant_elasticity(prices: Sequence[float], quantities: Sequence[float]) -> DemandFit:
    if len(prices) != len(quantities) or len(prices) < 3:
        raise ValueError("need >= 3 matching (price, quantity) observations")
    if min(prices) <= 0 or min(quantities) <= 0:
        raise ValueError("prices and quantities must be positive")
    xs = [math.log(p) for p in prices]
    ys = [math.log(q) for q in quantities]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        raise ValueError("prices must not all be identical")
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys))
    r2 = 1.0 if ss_tot == 0 else 1 - ss_res / ss_tot
    return DemandFit(epsilon=-slope, scale=math.exp(intercept), r_squared=r2, n=n)


def arc_elasticity(p1: float, q1: float, p2: float, q2: float) -> float:
    """Midpoint (arc) elasticity between two observed points."""
    if p1 + p2 == 0 or q1 + q2 == 0 or p1 == p2:
        raise ValueError("degenerate points")
    return ((q2 - q1) / ((q1 + q2) / 2)) / ((p2 - p1) / ((p1 + p2) / 2))


def revenue_maximising_price(unit_cost: float, epsilon: float) -> float:
    """argmax (P - c) * A P^-eps  =>  P* = c * eps / (eps - 1), requires eps > 1."""
    if epsilon <= 1:
        raise ValueError("profit is unbounded in price when elasticity <= 1")
    if unit_cost <= 0:
        raise ValueError("unit_cost must be positive")
    return unit_cost * epsilon / (epsilon - 1)


def elasticity_from_yield_sensitivity(dlnq_dy: float, modified_duration: float) -> float:
    """eps_P = -(dlnQ/dy) / (-D_mod)... returned as a positive magnitude.

    dlnQ/dlnP = (dlnQ/dy) / (dlnP/dy) = (dlnQ/dy) / (-D_mod).
    Demand normally rises with yield (dlnQ/dy > 0) and price falls with yield,
    so the elasticity dlnQ/dlnP is negative; we report its magnitude.
    """
    if modified_duration <= 0:
        raise ValueError("modified duration must be positive")
    return abs(dlnq_dy / (-modified_duration))
