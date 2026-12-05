"""High-throughput batch pricing (process pool, order-preserving, deterministic)."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from typing import Iterable

from .serialization import price_request


def _chunk_worker(chunk: list) -> list:
    return [price_request(r) for r in chunk]


def price_batch(requests: Iterable[dict], workers: int = 1, chunk_size: int = 500) -> list:
    reqs = list(requests)
    if workers <= 1 or len(reqs) <= chunk_size:
        return _chunk_worker(reqs)
    chunks = [reqs[i : i + chunk_size] for i in range(0, len(reqs), chunk_size)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        out: list = []
        for part in pool.map(_chunk_worker, chunks):
            out.extend(part)
    return out
