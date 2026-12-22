"""Run every question in order, print the tables and save the charts:  python main.py"""
import pandas as pd

import backtest as bt
import config as cfg
import data
import plots
from metrics import cagr, summary, years_between
from options import monthly_expiries, put_price

OPTIONS_LAUNCH = "2001-06-04"     # Nifty index options started trading on NSE


def table(runs):
    return pd.DataFrame({name: summary(eq) for name, eq in runs.items()}).T.round(2)


def show(title, tbl, file=None):
    print(f"\n{title}\n{'-' * len(title)}\n{tbl.to_string()}")
    if file:
        tbl.to_csv(f"results/{file}.csv")


def main():
    full = data.load()
    signal = bt.trend_signal(full)              # needs earlier data to warm up the average
    df, signal = full[cfg.START:], signal[cfg.START:]
    print(f"Nifty 50 from {df.index[0].date()} to {df.index[-1].date()}, {len(df)} sessions")

    # Question 2: buy and hold, CAGR
    first, last, years = df["close"].iloc[0], df["close"].iloc[-1], years_between(df.index)
    print(f"\nCAGR = ({last:.2f} / {first:.2f}) ** (1 / {years:.2f}) - 1 = {cagr(df['close']):.2%}")
    print(f"Check: to 27 Feb 2026 = {cagr(df['close'][:'2026-02-27']):.2%}  (NSE published 11.23%)")
    hold = bt.buy_and_hold(df)

    # Question 3: ATM put
    expiry = monthly_expiries(df.index)
    expiry = expiry[expiry > df.index[0]][0]
    premium = put_price(first, first, (expiry - df.index[0]).days / 365, df["iv"].iloc[0])
    payoff = max(first - df["close"][expiry], 0)
    print(f"\nOne ATM put bought on day one: premium {premium:.1f}, payoff at expiry "
          f"({expiry.date()}) {payoff:.1f}, profit {payoff - premium:+.1f} index points")
    put = bt.with_put(df)
    show("Question 3: how the ATM put result depends on the volatility assumption", table({
        "IV 20% lower": bt.with_put(df, iv_scale=0.8),
        "IV 10% lower": bt.with_put(df, iv_scale=0.9),
        "IV as modelled": put,
        "IV 10% higher": bt.with_put(df, iv_scale=1.1),
        "IV 20% higher": bt.with_put(df, iv_scale=1.2),
    }), "q3_iv_sensitivity")
    since = df[OPTIONS_LAUNCH:]
    show("Question 3: only since index options really existed (June 2001)", table({
        "Buy and hold": bt.buy_and_hold(since), "Hold + ATM put": bt.with_put(since)}), "q3_since_2001")

    # Question 4: book profit at +2%
    book = bt.book_profit(df)
    show("Question 4: booking profit at +2%", table({
        "Buy and hold": hold,
        "Book, buy back next open": book,
        "Book, buy back same close": bt.book_profit(df, reentry="same_close"),
        "Book, next open, zero cost": bt.book_profit(df, cost=0),
        "Book, same close, zero cost": bt.book_profit(df, reentry="same_close", cost=0),
        "Intraday only, zero cost": bt.intraday_only(df, cost=0),
    }), "q4_profit_booking")
    prev = df["close"].shift()
    fill = (prev * (1 + cfg.PROFIT_TARGET)).combine(df["open"], max)
    hit = df["high"] >= prev * (1 + cfg.PROFIT_TARGET)
    print(f"Target hit on {hit.sum()} days. After the sale the index moved on average "
          f"{(df['close'] / fill - 1)[hit].mean():+.2%} by the close and a further "
          f"{(df['open'].shift(-1) / df['close'] - 1)[hit].mean():+.2%} by the next open")

    # Question 5: choose a rule on 1995-2010, then test it once on 2011 onwards
    def candidates(d, s):
        return {"Buy and hold": bt.buy_and_hold(d),
                "Downtrend: move to cash": bt.trend_strategy(d, s),
                "Downtrend: buy ATM put": bt.with_put(d, hedge=~s)}
    end = cfg.IN_SAMPLE_END
    out = df.index > end
    show("Question 5: in-sample, 1995-2010 (used to choose)", table(candidates(df[:end], signal[:end])), "q5_in_sample")
    show("Question 5: out-of-sample, 2011 onwards", table(candidates(df[out], signal[out])), "q5_out_of_sample")

    grid = {}
    for days in (100, 150, 200, 250, 300):
        trial = full.assign(sma=full["close"].rolling(days).mean())
        eq = bt.trend_strategy(df, bt.trend_signal(trial)[cfg.START:])
        grid[f"{days}-day average"] = eq
    show("Question 5: does it depend on the 200-day choice?", table(grid), "q5_sma_sensitivity")

    trend = bt.trend_strategy(df, signal)
    print(f"The strategy traded {trend.attrs['trades']} times in {years:.0f} years "
          f"and was invested {signal.mean():.0%} of the time")

    final = {"Buy and hold": hold, "Hold + ATM put": put, "Book at +2%": book, "Trend filter": trend}
    show("Final comparison, full period", table(final), "summary")
    pd.DataFrame(final).round(5).to_csv("results/equity_curves.csv")
    plots.growth(final)
    plots.drawdowns({k: final[k] for k in ["Buy and hold", "Trend filter"]})
    print("\nTables and charts saved in results/")


if __name__ == "__main__":
    main()
