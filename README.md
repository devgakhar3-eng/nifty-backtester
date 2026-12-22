# Nifty 50 Backtesting and Downside Protection

Tests three ways of holding the Nifty 50 from its base date (3 November 1995) to 21 December 2026,
then uses the results to design a trading rule.

| Full period | CAGR | Volatility | Sharpe | Max drawdown | Rs 1 lakh becomes |
|---|---|---|---|---|---|
| Buy and hold | 10.97% | 22.4% | 0.39 | -59.9% | 25.6 lakh |
| Hold + monthly ATM put (modelled) | 5.28% | 12.6% | 0.13 | -49.9% | 5.0 lakh |
| Book profit at +2%, buy back next open | 1.75% | 19.9% | -0.03 | -71.3% | 1.7 lakh |
| Trend filter (200-day average) | 8.61% | 16.1% | 0.33 | -42.1% | 13.1 lakh |

![Growth](results/growth.png)

## Findings

1. **CAGR.** Price-only CAGR to 27 Feb 2026 is 11.23%, equal to the figure NSE published for that date.
2. **ATM put.** Halves volatility but costs most of the return. The answer depends heavily on the
   volatility assumption: 20% lower gives 12.35% CAGR, 20% higher gives -1.30%.
3. **Booking at +2%.** Hurts even with zero cost (4.24%). After the target was hit, the index kept
   rising by 0.14% on average to the close and 0.10% more by the next open.
4. **Trend filter.** Hold above the 200-day average, move to cash below it (2% band).
   It was chosen on 1995-2010 data. From 2011 onwards it cut the worst fall from -38% to -23%, but
   returned 5.5% a year against 9.3%, with a lower Sharpe (0.15 against 0.37).
   It is a way to reduce risk, not a way to beat the index.

## Run

    pip install -r requirements.txt
    python main.py            # all tables and charts
    python -m pytest          # 12 tests

To download the data from Zerodha instead of using the bundled CSVs, you need a paid Kite Connect app:

    export KITE_API_KEY=...        # on Windows: set KITE_API_KEY=...
    export KITE_API_SECRET=...
    python kite_loader.py

## Files

| File | Purpose |
|---|---|
| `config.py` | All assumptions |
| `kite_loader.py` | Login, instrument lookup, download in 2000-day pieces |
| `data.py` | Cleaning, moving average, volatility series |
| `metrics.py` | CAGR, Sharpe, drawdown |
| `options.py` | Black-Scholes put, monthly expiry dates |
| `backtest.py` | The simulations |
| `main.py`, `plots.py` | Tables and charts |

## Assumptions and limits

- **Dividends are ignored** in every strategy. Idle cash earns 4.5% (6% less 1.5% missed dividends).
- **Put prices are modelled** with Black-Scholes, because Kite has no expired option data. Volatility
  is India VIX from 2010. Before that it is 20-day realised volatility, scaled by the later median
  ratio of VIX to realised volatility, which uses information from the future.
- VIX covers all strikes, so it tends to sit above true ATM volatility and may overstate the put's cost.
- Nifty options did not exist before June 2001, so earlier put results are hypothetical.
- Costs are 0.05% per side for the index and 2% of premium for options. Taxes are ignored.
- The index cannot be traded directly. A real version would use an ETF or futures.

## Bundled data

Public GitHub copies of NSE index data: Sdaas/nifty-analysis (to May 2019),
kalilurrahman/NIFTY_50_STOCK_DATA (to April 2026), AriyanMosrang/nifty50-volatility-benchmark
(to November 2026, and VIX), prathmeshgupta/nse-iv-surface-and-pcr (recent VIX) and
technovusin/nifty50-historical-data (December 2026 and special sessions, built from 1-minute candles).
Overlapping daily closes agree. The underlying data belongs to NSE, so `.gitignore` keeps it out of GitHub.
