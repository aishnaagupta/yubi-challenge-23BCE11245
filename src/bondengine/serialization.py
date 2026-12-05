"""JSON <-> domain object mapping (strings for decimals, ISO dates)."""
from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation

from .bond import Bond
from .calendars import BusinessDayConvention
from .daycount import DayCount
from .pricing import price_from_clean, price_from_yield


def _dec(v, name: str) -> Decimal:
    try:
        return Decimal(str(v))
    except InvalidOperation as exc:
        raise ValueError(f"invalid decimal for {name}: {v!r}") from exc


def _date(v, name: str) -> date:
    try:
        return date.fromisoformat(str(v))
    except ValueError as exc:
        raise ValueError(f"invalid date for {name}: {v!r}") from exc


def bond_from_dict(d: dict) -> Bond:
    return Bond(
        coupon_rate=_dec(d["coupon_rate"], "coupon_rate"),
        frequency=int(d["frequency"]),
        issue_date=_date(d["issue_date"], "issue_date"),
        maturity_date=_date(d["maturity_date"], "maturity_date"),
        day_count=DayCount(d.get("day_count", "30/360")),
        bdc=BusinessDayConvention(d.get("bdc", "FOLLOWING")),
        eom=bool(d.get("eom", False)),
        redemption=_dec(d.get("redemption", 100), "redemption"),
        face=_dec(d.get("face", 100), "face"),
        holidays=frozenset(_date(h, "holiday") for h in d.get("holidays", [])),
        isin=str(d.get("isin", "")),
    )


def price_request(req: dict) -> dict:
    """Price one request; never raises - errors are returned per item."""
    try:
        bond = bond_from_dict(req["bond"])
        settle = _date(req["settle"], "settle")
        if "ytm" in req and req["ytm"] is not None:
            res = price_from_yield(bond, settle, _dec(req["ytm"], "ytm"))
        elif "clean_price" in req and req["clean_price"] is not None:
            res = price_from_clean(bond, settle, _dec(req["clean_price"], "clean_price"))
        else:
            raise ValueError("request needs 'ytm' or 'clean_price'")
        out = res.rounded()
        out["market_value"] = str((res.dirty * bond.face / 100).quantize(Decimal("0.01")))
        out["isin"] = bond.isin
        return out
    except Exception as exc:  # noqa: BLE001 - isolation boundary by design
        return {"error": f"{type(exc).__name__}: {exc}", "isin": (req.get("bond") or {}).get("isin", "")}
