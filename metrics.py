"""Question 2: performance numbers, starting with CAGR."""
import numpy as np
import pandas as pd

import config as cfg


def years_between(index):
    return (index[-1] - index[0]).days / 365.25


def cagr(equity):
    """CAGR = (final value / starting value) ** (1 / years) - 1"""
    return (equity.iloc[-1] / equity.iloc[0]) ** (1 / years_between(equity.index)) - 1


def max_drawdown(equity):
    """Largest fall from a previous peak."""
    return (equity / equity.cummax() - 1).min()


def summary(equity):
    r = equity.pct_change().dropna()
    volatility = r.std() * np.sqrt(cfg.TRADING_DAYS)
    daily_cash = (1 + cfg.CASH_RATE) ** (1 / cfg.TRADING_DAYS) - 1
    sharpe = (r.mean() - daily_cash) / r.std() * np.sqrt(cfg.TRADING_DAYS)
    dd = max_drawdown(equity)
    return pd.Series({
        "CAGR %": cagr(equity) * 100,
        "Volatility %": volatility * 100,
        "Sharpe": sharpe,
        "Max drawdown %": dd * 100,
        "Calmar": cagr(equity) / abs(dd),
        "Rs 1 lakh becomes": 100_000 * equity.iloc[-1] / equity.iloc[0],
    })
