"""Stock Data Engine: fetches Indian stock data from Yahoo Finance."""

import math
import re
import sys

import pandas as pd
import yfinance as yf
from yfinance.exceptions import YFRateLimitError

PRICE_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]
VALID_PERIODS = ["1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "max"]

# Our key name -> Yahoo's field name, for numeric company details.
NUMBER_FIELDS = {
    "market_cap": "marketCap",
    "pe_ratio": "trailingPE",
    "week_52_high": "fiftyTwoWeekHigh",
    "week_52_low": "fiftyTwoWeekLow",
}


class StockDataError(Exception):
    """A stock data problem, described in plain language."""


def normalize_symbol(symbol):
    """Clean up a symbol and check its format.

    .NS means NSE and .BO means BSE. A symbol without either is treated as NSE.
    """
    cleaned = str(symbol or "").strip().upper()
    if cleaned and "." not in cleaned:
        cleaned += ".NS"
    # Allowed: letters, digits, & and -, followed by .NS or .BO
    if not re.fullmatch(r"[A-Z0-9&-]+\.(NS|BO)", cleaned):
        raise StockDataError(
            f"Invalid symbol '{symbol}'. Use a form like TCS.NS or 500325.BO."
        )
    return cleaned


def _explain(error, symbol):
    """Turn a yfinance or network error into a helpful message."""
    if isinstance(error, YFRateLimitError):
        return "Yahoo Finance rate limit reached. Wait a few minutes and try again."
    # yfinance uses the curl_cffi library for its internet requests.
    if isinstance(error, (ConnectionError, TimeoutError)) or type(
        error
    ).__module__.startswith("curl_cffi"):
        return "Could not connect to Yahoo Finance. Check your internet connection."
    return f"Yahoo Finance failed for {symbol}: {error}"


def fetch_stock_data(symbol, period="1y"):
    """Return historical Open, High, Low, Close and Volume as a DataFrame."""
    symbol = normalize_symbol(symbol)
    if period not in VALID_PERIODS:
        raise StockDataError(
            f"Invalid period '{period}'. Choose one of: {', '.join(VALID_PERIODS)}."
        )

    try:
        history = yf.Ticker(symbol).history(period=period)
    except Exception as error:
        raise StockDataError(_explain(error, symbol)) from error

    no_data = (
        f"No price data for {symbol}. Check the symbol; Yahoo Finance may also "
        "be temporarily unavailable or your connection may be down."
    )
    if history is None or history.empty:
        raise StockDataError(no_data)

    missing = [column for column in PRICE_COLUMNS if column not in history.columns]
    if missing:
        raise StockDataError(f"Yahoo data is missing columns: {', '.join(missing)}.")

    # Keep only what we need and drop days with incomplete prices.
    # We never fill gaps with made-up values.
    history = history[PRICE_COLUMNS].dropna(subset=["Open", "High", "Low", "Close"])
    if history.empty:
        raise StockDataError(no_data)
    return history


def _clean_text(value):
    """Return non-empty text, otherwise None."""
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _clean_number(value):
    """Return a real, finite number, otherwise None."""
    if isinstance(value, (int, float)) and math.isfinite(value):
        return value
    return None


def fetch_stock_info(symbol):
    """Return basic company details. Unavailable fields are None."""
    symbol = normalize_symbol(symbol)
    try:
        raw = yf.Ticker(symbol).info or {}
    except Exception as error:
        raise StockDataError(_explain(error, symbol)) from error

    info = {
        "company_name": _clean_text(raw.get("longName"))
        or _clean_text(raw.get("shortName")),
        "symbol": symbol,
        "sector": _clean_text(raw.get("sector")),
        "industry": _clean_text(raw.get("industry")),
    }
    for our_name, yahoo_name in NUMBER_FIELDS.items():
        info[our_name] = _clean_number(raw.get(yahoo_name))
    return info


def get_stock_data(symbol, period="1y"):
    """Fetch price history and company details together.

    Returns a dictionary with "symbol", "history", "info" and "info_warning".
    Price history is essential, so its errors are raised. Company details are
    optional, so if they fail we keep going and record a warning.
    """
    symbol = normalize_symbol(symbol)
    history = fetch_stock_data(symbol, period)

    info_warning = None
    try:
        info = fetch_stock_info(symbol)
    except StockDataError as error:
        info = {"company_name": None, "symbol": symbol, "sector": None,
                "industry": None}
        info.update({name: None for name in NUMBER_FIELDS})
        info_warning = str(error)

    return {
        "symbol": symbol,
        "history": history,
        "info": info,
        "info_warning": info_warning,
    }


# This part runs only when you test this file directly.
if __name__ == "__main__":
    symbol = sys.argv[1] if len(sys.argv) > 1 else "RELIANCE.NS"
    period = sys.argv[2] if len(sys.argv) > 2 else "1y"

    try:
        data = get_stock_data(symbol, period)
    except StockDataError as error:
        print("ERROR:", error)
        sys.exit(1)

    print(f"Symbol: {data['symbol']}\n")
    print("COMPANY INFORMATION")
    for name, value in data["info"].items():
        print(f"  {name}: {'Not available' if value is None else value}")
    if data["info_warning"]:
        print("Warning:", data["info_warning"])

    history = data["history"]
    print(f"\nPRICE HISTORY: {len(history)} trading days")
    print(f"From {history.index[0].date()} to {history.index[-1].date()}")
    print(history.tail().round(2).to_string())