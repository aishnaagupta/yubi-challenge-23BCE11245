"""Latency / throughput benchmark on seeded synthetic bonds."""
from __future__ import annotations

import os
import platform
import statistics
import sys
import time

from .batch import price_batch
from .serialization import price_request
from .synthetic import random_requests


def _pct(sorted_vals: list, q: float) -> float:
    return sorted_vals[min(len(sorted_vals) - 1, int(q * len(sorted_vals)))]


def _latency(reqs: list) -> dict:
    lat = []
    for r in reqs:
        t0 = time.perf_counter_ns()
        price_request(r)
        lat.append((time.perf_counter_ns() - t0) / 1000)
    lat.sort()
    return {
        "p50_us": round(_pct(lat, 0.50), 1),
        "p95_us": round(_pct(lat, 0.95), 1),
        "p99_us": round(_pct(lat, 0.99), 1),
        "mean_us": round(statistics.fmean(lat), 1),
    }


def run(n: int = 20000, workers: int | None = None, seed: int = 7) -> dict:
    workers = workers or os.cpu_count() or 1
    ytm_reqs = random_requests(n, seed, "ytm")
    px_reqs = random_requests(n, seed, "clean_price")

    price_request(ytm_reqs[0])
    res = {
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "bonds": n,
            "seed": seed,
            "workers_used": workers,
        },
        "price_from_yield_latency": _latency(ytm_reqs[: min(n, 5000)]),
        "yield_from_price_latency": _latency(px_reqs[: min(n, 5000)]),
    }
    t0 = time.perf_counter()
    out1 = price_batch(ytm_reqs, workers=1)
    t1 = time.perf_counter() - t0
    res["single_process_bonds_per_sec"] = round(n / t1)
    t0 = time.perf_counter()
    outN = price_batch(ytm_reqs, workers=workers)
    tN = time.perf_counter() - t0
    res["multi_process_bonds_per_sec"] = round(n / tN)
    res["multi_process_speedup"] = round(t1 / tN, 2)
    res["parallel_matches_serial_exactly"] = out1 == outN
    res["errors_in_batch"] = sum(1 for o in out1 if "error" in o)
    return res
