import os
import json
import requests
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv(), override=False)

BASE_URL = "https://api.twelvedata.com"


class TwelveDataRateLimitError(RuntimeError):
    pass


class TwelveDataTransientError(RuntimeError):
    pass


def _key() -> str:
    k = os.getenv("TWELVEDATA_API_KEY")
    if not k:
        raise RuntimeError("TWELVEDATA_API_KEY not set")
    return k


def _get(path: str, params: dict):
    params = {**params, "apikey": _key(), "format": "JSON"}
    r = requests.get(f"{BASE_URL}{path}", params=params, timeout=30)

    # Twelve Data uses HTTP 429 for rate limiting. [web:59]
    if r.status_code == 429:
        retry_after = r.headers.get("Retry-After")
        msg = f"429 rate limited. Retry-After={retry_after}. Body={r.text[:200]}"
        raise TwelveDataRateLimitError(msg)

    # Optional: treat 5xx as transient (to allow fallback). [web:59]
    if 500 <= r.status_code <= 599:
        raise TwelveDataTransientError(r.text[:300])

    r.raise_for_status()

    data = r.json()
    # Twelve Data also returns a JSON error object with status/code/message. [web:59]
    if isinstance(data, dict) and data.get("status") == "error":
        code = data.get("code")
        if code == 429:
            raise TwelveDataRateLimitError(data.get("message", "Twelve Data rate limit"))
        raise RuntimeError(data.get("message", "Twelve Data error"))

    return data


def get_stock(
    symbol: str,
    start_date: str | None = None,
    end_date: str | None = None,
    interval: str = "1day",
    exchange: str | None = None,
    outputsize: int = 5000,
    **_,
):
    params = {"symbol": symbol, "interval": interval, "outputsize": outputsize}
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    if exchange:
        params["exchange"] = exchange
    return json.dumps(_get("/time_series", params))


def get_indicator(
    symbol: str,
    function: str,
    interval: str = "1day",
    start_date: str | None = None,
    end_date: str | None = None,
    exchange: str | None = None,
    outputsize: int = 5000,
    **kwargs,
):
    path = f"/{function.lower()}"
    params = {"symbol": symbol, "interval": interval, "outputsize": outputsize, **kwargs}
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    if exchange:
        params["exchange"] = exchange
    return json.dumps(_get(path, params))


# Stubs (so interface.py imports succeed)
def get_fundamentals(*args, **kwargs):
    raise NotImplementedError("twelvedata: get_fundamentals not implemented")


def get_balance_sheet(*args, **kwargs):
    raise NotImplementedError("twelvedata: get_balance_sheet not implemented")


def get_cashflow(*args, **kwargs):
    raise NotImplementedError("twelvedata: get_cashflow not implemented")


def get_income_statement(*args, **kwargs):
    raise NotImplementedError("twelvedata: get_income_statement not implemented")


def get_insider_transactions(*args, **kwargs):
    raise NotImplementedError("twelvedata: get_insider_transactions not implemented")


def get_news(*args, **kwargs):
    raise NotImplementedError("twelvedata: get_news not implemented")


def get_global_news(*args, **kwargs):
    raise NotImplementedError("twelvedata: get_global_news not implemented")
