"""HTTP smoke tests for the local UI and JSON pricing endpoint."""
from __future__ import annotations

import json
import threading
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen

import pytest

from bondengine.server import Handler


@pytest.fixture()
def base_url():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_health_endpoint(base_url):
    with urlopen(f"{base_url}/health") as response:
        assert response.status == 200
        assert json.loads(response.read()) == {"status": "ok"}


def test_homepage_serves_bond_pricing_ui(base_url):
    with urlopen(base_url) as response:
        page = response.read().decode("utf-8")
    assert "Bond pricer" in page
    assert "The bond" in page
    assert "Result" in page


def test_price_api_returns_valuation(base_url):
    payload = {
        "bond": {
            "coupon_rate": "0.0725",
            "frequency": 2,
            "issue_date": "2024-03-15",
            "maturity_date": "2034-03-15",
            "day_count": "30/360",
        },
        "settle": "2026-12-06",
        "ytm": "0.07",
    }
    request = Request(
        f"{base_url}/api/price",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request) as response:
        result = json.loads(response.read())
    assert "error" not in result
    assert result["ytm"] == "0.0700000000"
    assert result["clean_price"]
    assert result["dv01"]
