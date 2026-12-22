"""Load and clean the daily data, and build the volatility series used to price options."""
import numpy as np
import pandas as pd

import config as cfg


def load(folder="data"):
    df = pd.read_csv(f"{folder}/nifty50_daily.csv", parse_dates=["date"], index_col="date")
    vix = pd.read_csv(f"{folder}/india_vix_daily.csv", parse_dates=["date"], index_col="date")["vix"]
    df = df.sort_index()
    if df.index.has_duplicates:
        raise ValueError("duplicate dates in price data")

    # The earliest rows have a close only. Treat those days as flat candles.
    for col in ["open", "high", "low"]:
        df[col] = df[col].fillna(df["close"])

    df["iv"], df["iv_is_real"] = implied_vol(df["close"], vix)
    df["sma"] = df["close"].rolling(cfg.SMA_DAYS).mean()
    return df


def implied_vol(close, vix):
    """Use India VIX where we have it. Before that, scale past realised volatility.

    VIX is normally higher than realised volatility, so realised volatility is multiplied
    by the median VIX / realised ratio measured in the years when both exist.
    """
    realised = np.log(close).diff().rolling(20).std() * np.sqrt(cfg.TRADING_DAYS)
    vix = (vix / 100).reindex(close.index)
    first = vix.first_valid_index()
    ratio = (vix / realised).median()
    iv = vix.ffill().fillna((realised * ratio).clip(0.10, 0.90))
    return iv, close.index >= first
