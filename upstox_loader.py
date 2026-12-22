"""Question 1, free option: download Nifty 50 and India VIX daily candles from Upstox.

    export UPSTOX_TOKEN="your Analytics Token"
    python upstox_loader.py

Upstox has daily data from January 2000, so the older rows already in data/ are kept.
The original files are copied to data_backup/ first.
"""
import os
import shutil
import time
from datetime import date, timedelta
from urllib.parse import quote

import pandas as pd
import requests

URL = "https://api.upstox.com/v3/historical-candle/{key}/days/1/{end}/{start}"
CHUNK_DAYS = 9 * 365        # Upstox allows up to 10 years per request
COLUMNS = ["open", "high", "low", "close"]


def fetch_daily(key, start, end, token=""):
    """Download daily candles in pieces and join them."""
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    rows = []
    while start <= end:
        stop = min(start + timedelta(days=CHUNK_DAYS), end)
        url = URL.format(key=quote(key, safe=""), start=start, end=stop)
        reply = requests.get(url, headers=headers, timeout=30)
        if reply.status_code != 200:
            raise SystemExit(f"Upstox returned error {reply.status_code}: {reply.text[:300]}")
        rows += reply.json()["data"]["candles"]
        start = stop + timedelta(days=1)
        time.sleep(0.5)
    if not rows:
        raise SystemExit(f"Upstox returned no candles for {key}")
    # Each candle is [time, open, high, low, close, volume, open interest]
    df = pd.DataFrame([r[:5] for r in rows], columns=["date"] + COLUMNS)
    df["date"] = pd.to_datetime(df["date"].str[:10])
    return df.drop_duplicates("date").set_index("date").sort_index()


def merge(old, new, name):
    """Use the downloaded rows, and keep old rows for dates that were not downloaded."""
    both = old.index.intersection(new.index)
    column = old.columns[-1]
    gap = (new.loc[both, column] / old.loc[both, column] - 1).abs()
    print(f"{name}: downloaded {len(new)} days ({new.index[0].date()} to {new.index[-1].date()})")
    print(f"  compared {len(both)} days with the old file: "
          f"{(gap > 0.005).sum()} differ by more than 0.5%")
    return new.combine_first(old).sort_index()


def read(path):
    return pd.read_csv(path, parse_dates=["date"], index_col="date")


def main():
    token = os.environ.get("UPSTOX_TOKEN", "").strip()
    today = date.today()
    nifty = fetch_daily("NSE_INDEX|Nifty 50", date(2000, 1, 1), today, token)
    vix = fetch_daily("NSE_INDEX|India VIX", date(2010, 1, 1), today, token)
    vix = vix.loc[vix["close"] > 0, ["close"]].rename(columns={"close": "vix"})

    nifty = merge(read("data/nifty50_daily.csv"), nifty, "Nifty 50")[COLUMNS]
    vix = merge(read("data/india_vix_daily.csv"), vix, "India VIX")

    if not os.path.exists("data_backup"):
        shutil.copytree("data", "data_backup")
    nifty.to_csv("data/nifty50_daily.csv")
    vix.to_csv("data/india_vix_daily.csv")
    print("Saved. Now run: python main.py")


if __name__ == "__main__":
    main()
