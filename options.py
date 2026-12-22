"""Question 3: price an ATM put with Black-Scholes and find the monthly expiry dates.

Kite does not provide data for expired options, so past premiums must be modelled.
"""
from math import exp, log, sqrt
from statistics import NormalDist

import pandas as pd

import config as cfg

N = NormalDist().cdf


def put_price(spot, strike, years, vol, r=cfg.RISK_FREE, q=cfg.DIVIDEND_YIELD):
    if years <= 0:
        return max(strike - spot, 0.0)
    d1 = (log(spot / strike) + (r - q + vol**2 / 2) * years) / (vol * sqrt(years))
    d2 = d1 - vol * sqrt(years)
    return strike * exp(-r * years) * N(-d2) - spot * exp(-q * years) * N(-d1)


def monthly_expiries(index):
    """Last Thursday of the month (last Tuesday from September 2025).

    If that day is a holiday, the expiry moves to the previous trading day.
    """
    expiries = []
    for month in pd.period_range(index[0].to_period("M"), index[-1].to_period("M") + 1):
        weekday = 1 if month >= pd.Period("2025-09") else 3
        day = month.end_time.normalize()
        while day.weekday() != weekday:
            day -= pd.Timedelta(days=1)
        if day > index[-1]:              # still in the future: use the scheduled date
            expiries.append(day)
            break
        trading_days = index[index <= day]
        if len(trading_days):
            expiries.append(trading_days[-1])
    return pd.DatetimeIndex(expiries).unique()
