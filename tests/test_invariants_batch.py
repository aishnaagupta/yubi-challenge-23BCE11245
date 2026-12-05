import json
from pathlib import Path

from bondengine import invariants
from bondengine.batch import price_batch
from bondengine.synthetic import random_requests

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample_requests.json"


def test_randomized_invariant_audit_has_zero_violations():
    assert all(v == 0 for v in invariants.audit(400, seed=3).values())


def test_out_of_sample_seeds_also_clean():
    assert all(v == 0 for v in invariants.audit(200, seed=12345).values())


def test_batch_never_raises_and_isolates_bad_rows():
    reqs = json.loads(SAMPLE.read_text())
    out = price_batch(reqs)
    assert len(out) == len(reqs)
    assert "error" in out[-1] and all("error" not in o for o in out[:-1])


def test_malformed_requests_return_errors():
    out = price_batch([{}, {"bond": {}}, {"bond": None, "settle": "x"}])
    assert all("error" in o for o in out)


def test_parallel_equals_serial_bit_for_bit():
    reqs = random_requests(1200, seed=5)
    assert price_batch(reqs, workers=1) == price_batch(reqs, workers=2, chunk_size=300)


def test_clean_price_mode_round_trips_in_batch():
    reqs = random_requests(150, seed=9, mode="clean_price")
    for o in price_batch(reqs):
        if "error" not in o:
            assert o["clean_price"] is not None
