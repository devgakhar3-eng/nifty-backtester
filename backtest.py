"""The simulations. Each function returns a daily series of portfolio value, starting near 1."""
import pandas as pd

import config as cfg
from options import monthly_expiries, put_price


def buy_and_hold(df, cost=cfg.COST):
    """Question 2: buy once at the first close and never sell."""
    return (1 - cost) * df["close"] / df["close"].iloc[0]


def with_put(df, hedge=None, moneyness=1.0, iv_scale=1.0,
             cost=cfg.COST, option_cost=cfg.OPTION_COST):
    """Question 3: hold the index plus one put per unit, rolled at every monthly expiry.

    hedge: optional True/False series. True on day t-1 means hold a put from the close of day t.
           Leave it out to be hedged all the time.
    """
    close, iv, days = df["close"].to_numpy(), df["iv"].to_numpy(), df.index
    want = [True] * len(df) if hedge is None else [True] + list(hedge.astype(bool))[:-1]
    if hedge is not None:
        want[0] = False
    expiries = monthly_expiries(days)

    cash = 1.0
    units = cash * (1 - cost) / close[0]
    strike = expiry = None
    premium_paid = 0.0
    equity = []
    for i, day in enumerate(days):
        spot, vol = close[i], iv[i] * iv_scale

        put = 0.0
        if strike is not None:
            put = put_price(spot, strike, (expiry - day).days / 365, vol)
        value = units * (spot + put)

        expired = strike is not None and day >= expiry
        if strike is not None and (expired or not want[i]):      # settle or sell the put
            fee = 0 if expired else units * put * option_cost
            new_units = (value - fee) / spot
            value -= fee + abs(new_units - units) * spot * cost
            units, strike = value / spot, None

        if strike is None and want[i]:                           # buy a new put
            # The premium is paid by selling a little of the index.
            expiry = expiries[expiries > day][0]
            strike = spot * moneyness
            premium = put_price(spot, strike, (expiry - day).days / 365, vol)
            new_units = value / (spot + premium * (1 + option_cost))
            value -= abs(units - new_units) * spot * cost
            units = value / (spot + premium * (1 + option_cost))
            premium_paid += units * premium / value
            value = units * (spot + premium)
        equity.append(value)

    out = pd.Series(equity, index=days)
    out.attrs["premium_paid"] = premium_paid     # sum of premiums, each as a share of portfolio
    return out


def book_profit(df, target=cfg.PROFIT_TARGET, reentry="next_open", cost=cfg.COST):
    """Question 4: sell when the day's high reaches `target` above the previous close.

    reentry = "same_close": buy back at that day's close
    reentry = "next_open" : stay in cash overnight and buy back at the next open
    """
    o, h, c = (df[x].to_numpy() for x in ["open", "high", "close"])
    value, holding, booked = 1 - cost, True, 0
    equity = [value]
    for i in range(1, len(df)):
        if holding:
            base = c[i - 1]
        else:                                   # buy back at today's open
            value *= 1 - cost
            base, holding = o[i], True
        limit = c[i - 1] * (1 + target)
        if h[i] >= limit and base < limit:
            fill = max(limit, o[i])             # a gap above the limit fills at the open
            value *= fill / base * (1 - cost)
            booked += 1
            if reentry == "same_close":
                value *= 1 - cost
            else:
                holding = False
        else:
            value *= c[i] / base
        equity.append(value)
    out = pd.Series(equity, index=df.index)
    out.attrs["booked"] = booked
    return out


def intraday_only(df, target=cfg.PROFIT_TARGET, cost=cfg.COST):
    """Question 4, variation: buy every open, sell at +target or at the close, never overnight."""
    limit = df["open"] * (1 + target)
    exit_price = df["close"].where(df["high"] < limit, limit)
    daily = exit_price / df["open"] * (1 - cost) ** 2
    daily.iloc[0] = 1.0
    return daily.cumprod()


def trend_signal(df, band=cfg.BAND):
    """True = uptrend. Changes only when the close is `band` away from its moving average."""
    up, out = True, []
    for close, sma in zip(df["close"], df["sma"]):
        if close > sma * (1 + band):
            up = True
        elif close < sma * (1 - band):
            up = False
        out.append(up)
    return pd.Series(out, index=df.index)


def trend_strategy(df, signal, cost=cfg.COST, cash_rate=cfg.CASH_RATE):
    """Question 5: hold the index in an uptrend, otherwise hold cash.

    The signal uses the close of day t-1 and the trade happens at the open of day t,
    so the backtest never uses information it would not have had.
    """
    o, c, s, days = df["open"].to_numpy(), df["close"].to_numpy(), signal.to_numpy(), df.index
    holding = bool(s[0])
    value = 1 - cost if holding else 1.0
    equity, trades = [value], 0
    for i in range(1, len(df)):
        interest = (1 + cash_rate) ** ((days[i] - days[i - 1]).days / 365)
        want = bool(s[i - 1])
        if holding and want:
            value *= c[i] / c[i - 1]
        elif holding:                           # sell at the open
            value *= o[i] / c[i - 1] * (1 - cost)
            trades += 1
        elif want:                              # buy at the open
            value *= interest * (1 - cost) * c[i] / o[i]
            trades += 1
        else:
            value *= interest
        holding = want
        equity.append(value)
    out = pd.Series(equity, index=days)
    out.attrs["trades"] = trades
    return out
