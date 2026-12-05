"""One-command end-to-end run: price sample data, audit invariants, benchmark."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from . import benchmark, elasticity, invariants
from .batch import price_batch

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "sample_requests.json"
RESULTS = ROOT / "results"


def main() -> int:
    t_start = time.perf_counter()
    RESULTS.mkdir(exist_ok=True)

    print("== 1. Pricing sample term sheets ==")
    reqs = json.loads(DATA.read_text())
    out = price_batch(reqs)
    print(f"{'ISIN':<14}{'clean':>12}{'dirty':>12}{'accrued':>10}{'ytm':>14}{'modDur':>9}")
    for o in out:
        if "error" in o:
            print(f"{o['isin']:<14}ERROR {o['error']}")
            continue
        print(f"{o['isin']:<14}{o['clean_price']:>12}{o['dirty_price']:>12}"
              f"{o['accrued_interest']:>10}{o['ytm']:>14}{o['modified_duration']:>9}")
    (RESULTS / "sample_output.json").write_text(json.dumps(out, indent=2))

    print("\n== 2. Invariant audit (1,500 random out-of-sample bonds) ==")
    viol = invariants.audit(1500)
    for k, v in viol.items():
        print(f"  {k:<36} violations: {v}")
    ok = all(v == 0 for v in viol.values())

    print("\n== 3. Price elasticity of demand ==")
    prices = [96.0, 98.0, 100.0, 102.0, 104.0]
    qty = [1900.0, 1450.0, 1000.0, 760.0, 590.0]
    fit = elasticity.fit_constant_elasticity(prices, qty)
    print(f"  fitted elasticity = {fit.epsilon:.3f}  (R^2 = {fit.r_squared:.4f})")
    if fit.epsilon > 1:
        print(f"  profit-maximising quote for unit cost 98.0 = "
              f"{elasticity.revenue_maximising_price(98.0, fit.epsilon):.3f}")

    print("\n== 4. Benchmark (20,000 synthetic bonds) ==")
    bench = benchmark.run(20000, workers=min(4, os.cpu_count() or 1))
    (RESULTS / "benchmark.json").write_text(json.dumps(bench, indent=2))
    print(json.dumps(bench, indent=2))
    ok = ok and bench["parallel_matches_serial_exactly"]

    print(f"\nDone in {time.perf_counter() - t_start:.1f}s - "
          f"{'ALL CHECKS PASSED' if ok else 'CHECK FAILURES'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
