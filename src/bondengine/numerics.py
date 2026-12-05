"""Shared numeric context and a safeguarded root finder (all Decimal)."""
from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Context, Decimal, localcontext
from typing import Callable



CTX = Context(prec=50, rounding=ROUND_HALF_EVEN)


def ctx():
    return localcontext(CTX)


def quantize(x: Decimal, dp: int) -> Decimal:
    with ctx():
        return x.quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_EVEN)


def solve_decreasing(
    f: Callable[[Decimal], Decimal],
    df: Callable[[Decimal], Decimal] | None,
    lo: Decimal,
    hi: Decimal,
    x0: Decimal,
    tol_f: Decimal = Decimal("1e-24"),
    tol_x: Decimal = Decimal("1e-30"),
    max_iter: int = 200,
) -> Decimal:
    """Root of a strictly decreasing ``f`` on [lo, hi].

    Newton steps are used while they stay strictly inside the maintained
    bracket; otherwise bisection. Convergence is therefore guaranteed.
    """
    flo, fhi = f(lo), f(hi)
    if flo < 0 or fhi > 0:
        raise ValueError("target is outside the solvable range")
    x = min(max(x0, lo), hi)
    for _ in range(max_iter):
        fx = f(x)
        if abs(fx) <= tol_f:
            return x
        if fx > 0:
            lo = x
        else:
            hi = x
        nxt = None
        if df is not None:
            d = df(x)
            if d != 0:
                cand = x - fx / d
                if lo < cand < hi:
                    nxt = cand
        if nxt is None:
            nxt = (lo + hi) / 2
        if abs(nxt - x) <= tol_x:
            return nxt
        x = nxt
    return x
