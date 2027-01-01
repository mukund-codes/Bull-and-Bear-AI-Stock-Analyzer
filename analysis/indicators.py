"""Technical Indicators Engine: turns price history into market indicators."""

import numpy as np
import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD, EMAIndicator, SMAIndicator

REQUIRED_COLUMNS = ["Close", "Volume"]

# These names are what the agents will see.
INDICATOR_COLUMNS = [
    "RSI (14)",
    "MACD",
    "MACD signal",
    "SMA 20",
    "SMA 50",
    "EMA 20",
    "1-day return (%)",
    "20-day return (%)",
    "Volume vs 20-day average",
]


def calculate_indicators(history):
    """Return a copy of the price history with indicator columns added.

    Every value uses only that day and earlier days (no look-ahead).
    Where there is not enough history, the value is NaN (missing).
    """
    if history is None or history.empty:
        raise ValueError("Price history is empty.")
    missing = [column for column in REQUIRED_COLUMNS if column not in history.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")

    # sort_index returns a new table (oldest first), so the original is untouched.
    data = history.sort_index().copy()
    close = data["Close"]
    volume = data["Volume"]

    data["RSI (14)"] = RSIIndicator(close, window=14).rsi()
    # 14 price changes need 15 closing prices, so blank the first 14 rows.
    data.loc[data.index[:14], "RSI (14)"] = np.nan

    macd = MACD(close, window_slow=26, window_fast=12, window_sign=9)
    data["MACD"] = macd.macd()
    data["MACD signal"] = macd.macd_signal()

    data["SMA 20"] = SMAIndicator(close, window=20).sma_indicator()
    data["SMA 50"] = SMAIndicator(close, window=50).sma_indicator()
    data["EMA 20"] = EMAIndicator(close, window=20).ema_indicator()

    data["1-day return (%)"] = close.pct_change(1, fill_method=None) * 100
    data["20-day return (%)"] = close.pct_change(20, fill_method=None) * 100

    # The 20-day average includes the current day.
    average_volume = volume.rolling(window=20).mean()
    # If the average is 0 we cannot divide, so treat it as missing.
    data["Volume vs 20-day average"] = volume / average_volume.replace(0, np.nan)

    return data


def get_latest_indicators(history):
    """Return the newest day's indicators as a dictionary (None if missing)."""
    latest = calculate_indicators(history).iloc[-1]

    result = {}
    for name in INDICATOR_COLUMNS:
        value = latest[name]
        result[name] = None if pd.isna(value) else round(float(value), 2)
    return result


def _print_values(values):
    for name, value in values.items():
        print(f"  {name}: {value}")


# This part runs only when you test this file directly.
if __name__ == "__main__":
    from stock_data import StockDataError, get_stock_data

    print("TEST 1: real data for RELIANCE.NS")
    try:
        history = get_stock_data("RELIANCE.NS")["history"]
        print(f"Latest date: {history.index[-1].date()}")
        _print_values(get_latest_indicators(history))
        print("\nLast 5 rows:")
        columns = ["Close", "Volume"] + INDICATOR_COLUMNS
        # .T flips the table so that it fits in the terminal.
        print(calculate_indicators(history)[columns].tail().T.round(2).to_string())
    except StockDataError as error:
        print("ERROR:", error)

    print("\nTEST 2: only 5 days of MADE-UP data (not real prices)")
    sample = pd.DataFrame(
        {"Close": [100, 102, 101, 103, 105], "Volume": [10, 12, 11, 13, 15]},
        index=pd.date_range("2026-01-05", periods=5, freq="B"),
    )
    _print_values(get_latest_indicators(sample))