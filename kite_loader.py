"""Question 1: download historical candles from Zerodha using Kite Connect.

Needs a paid Kite Connect app (the free Personal plan has no historical data).

    export KITE_API_KEY=xxxx
    export KITE_API_SECRET=xxxx
    python kite_loader.py
"""
import os
import time
from datetime import date, timedelta

import pandas as pd

MAX_DAYS = 2000             # Kite allows about 2000 days per request for daily candles
PAUSE = 0.35                # Kite allows 3 historical requests per second


def login():
    """Log in through the browser and return a client that is ready to use."""
    from kiteconnect import KiteConnect

    kite = KiteConnect(api_key=os.environ["KITE_API_KEY"])
    print("1. Open this link and log in:", kite.login_url())
    print("2. You are redirected to a URL that contains request_token=...")
    request_token = input("3. Paste the request_token here: ").strip()
    session = kite.generate_session(request_token, api_secret=os.environ["KITE_API_SECRET"])
    kite.set_access_token(session["access_token"])   # expires every morning
    return kite


def find_token(kite, symbol, exchange="NSE"):
    """Kite identifies instruments by a number, so look the symbol up."""
    for row in kite.instruments(exchange):
        if row["tradingsymbol"] == symbol:
            return row["instrument_token"]
    raise ValueError(f"{symbol} not found on {exchange}")


def date_chunks(start, end, max_days=MAX_DAYS):
    """Split a long date range into pieces that do not overlap."""
    while start <= end:
        stop = min(start + timedelta(days=max_days - 1), end)
        yield start, stop
        start = stop + timedelta(days=1)


def fetch_daily(kite, token, start, end):
    """Download daily candles piece by piece and join them."""
    rows = []
    for a, b in date_chunks(start, end):
        rows += kite.historical_data(token, a, b, "day")
        time.sleep(PAUSE)
    df = pd.DataFrame(rows)
    if df.empty:
        raise ValueError("Kite returned no candles")
    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize()
    df = df.drop_duplicates("date").set_index("date").sort_index()
    return df[["open", "high", "low", "close"]]


if __name__ == "__main__":
    client = login()
    today = date.today()
    nifty = fetch_daily(client, find_token(client, "NIFTY 50"), date(1994, 6, 1), today)
    nifty.to_csv("data/nifty50_daily.csv")
    vix = fetch_daily(client, find_token(client, "INDIA VIX"), date(2008, 1, 1), today)
    vix["close"].rename("vix").to_csv("data/india_vix_daily.csv")
    print(f"Saved {len(nifty)} Nifty candles and {len(vix)} VIX candles")
