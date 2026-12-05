"""Seeded synthetic term-sheet generator (out-of-sample stress workloads)."""
from __future__ import annotations

import random
from datetime import date, timedelta

DAY_COUNTS = ["30/360", "30E/360", "ACT/360", "ACT/365F", "ACT/ACT ISDA", "ACT/ACT ICMA"]
BDCS = ["FOLLOWING", "MODIFIED_FOLLOWING", "PRECEDING", "UNADJUSTED"]


def random_requests(n: int, seed: int = 7, mode: str = "ytm") -> list:
    rng = random.Random(seed)
    base = date(2015, 1, 1)
    out = []
    for i in range(n):
        issue = base + timedelta(days=rng.randrange(0, 3650))
        maturity = issue + timedelta(days=rng.randrange(400, 365 * 30))
        settle = issue + timedelta(days=rng.randrange(0, (maturity - issue).days - 1))
        bond = {
            "isin": f"SYN{i:07d}",
            "coupon_rate": f"{rng.randrange(0, 1400) / 10000:.4f}",
            "frequency": rng.choice([1, 2, 4, 12]),
            "issue_date": issue.isoformat(),
            "maturity_date": maturity.isoformat(),
            "day_count": rng.choice(DAY_COUNTS),
            "bdc": rng.choice(BDCS),
            "eom": rng.random() < 0.3,
        }
        req = {"bond": bond, "settle": settle.isoformat()}
        if mode == "ytm":
            req["ytm"] = f"{rng.randrange(100, 1800) / 10000:.4f}"
        else:
            req["clean_price"] = f"{rng.uniform(55, 140):.4f}"
        out.append(req)
    return out
