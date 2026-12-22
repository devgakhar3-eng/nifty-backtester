import sys
from datetime import date, datetime
from math import exp
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import backtest as bt
import kite_loader
from metrics import cagr, max_drawdown
from options import monthly_expiries, put_price


def candles(rows):
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close"], dtype=float)
    df.index = pd.bdate_range("2024-01-01", periods=len(df))
    return df


def test_cagr_doubling_in_ten_years_is_about_7_percent():
    eq = pd.Series([100, 200], index=pd.to_datetime(["2010-01-01", "2020-01-01"]))
    assert cagr(eq) == pytest.approx(0.0718, abs=1e-3)


def test_drawdown():
    assert max_drawdown(pd.Series([100, 120, 60, 130])) == pytest.approx(-0.5)


def test_put_matches_textbook_value():
    # Hull: S=42, K=40, r=10%, vol=20%, T=0.5 gives a put worth 0.81
    assert put_price(42, 40, 0.5, 0.2, r=0.10, q=0) == pytest.approx(0.81, abs=0.005)


def test_put_at_expiry_is_intrinsic_value():
    assert put_price(90, 100, 0, 0.2) == 10
    assert put_price(110, 100, 0, 0.2) == 0


def test_put_never_below_its_lower_bound():
    assert put_price(50, 100, 1, 0.2, r=0.06, q=0) >= 100 * exp(-0.06) - 50 - 1e-9


def test_expiry_moves_back_on_holiday():
    days = pd.bdate_range("2024-01-01", "2024-02-28").drop("2024-01-25")
    assert monthly_expiries(days)[0] == pd.Timestamp("2024-01-24")


def test_put_limits_loss_in_a_crash():
    df = candles([[100] * 4] * 3 + [[60] * 4] * 25)
    df["iv"] = 0.2
    assert bt.with_put(df).iloc[-1] > bt.buy_and_hold(df).iloc[-1] + 0.2


def test_profit_is_booked_at_exactly_two_percent():
    df = candles([[100, 100, 100, 100], [100, 105, 100, 104], [104, 104, 104, 104]])
    assert bt.book_profit(df, cost=0).tolist() == pytest.approx([1, 1.02, 1.02])


def test_gap_above_target_fills_at_the_open():
    df = candles([[100, 100, 100, 100], [103, 105, 103, 104]])
    assert bt.book_profit(df, cost=0).iloc[-1] == pytest.approx(1.03)


def test_no_lookahead():
    """The crash day itself must be suffered: the signal only acts on the next open."""
    df = candles([[100] * 4, [100, 100, 80, 80], [80, 80, 70, 70]])
    signal = pd.Series([True, False, False], index=df.index)
    eq = bt.trend_strategy(df, signal, cost=0, cash_rate=0)
    assert eq.tolist() == pytest.approx([1, 0.8, 0.8])


def test_changing_the_future_does_not_change_the_past():
    df = candles([[100 + i, 101 + i, 99 + i, 100 + i] for i in range(60)])
    df["sma"] = df["close"].rolling(5).mean()
    other = df.copy()
    other.iloc[40:] = 1.0
    a, b = (bt.trend_strategy(x, bt.trend_signal(x)) for x in (df, other))
    pd.testing.assert_series_equal(a[:40], b[:40])


def test_kite_download_is_split_and_joined(monkeypatch):
    calls = []

    class FakeKite:
        def historical_data(self, token, start, end, interval):
            calls.append((start, end))
            return [dict(date=datetime(start.year, start.month, start.day), open=1, high=2,
                         low=0.5, close=1.5, volume=0)]

    monkeypatch.setattr(kite_loader.time, "sleep", lambda s: None)
    df = kite_loader.fetch_daily(FakeKite(), 256265, date(2000, 1, 1), date(2015, 1, 1))
    assert len(df) == len(calls) == 3
    assert all((b - a).days < 2000 for a, b in calls)
    assert calls[0][0] == date(2000, 1, 1) and calls[-1][1] == date(2015, 1, 1)
