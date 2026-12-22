"""Every assumption in the project lives here, so it can be questioned and changed."""

START = "1995-11-03"        # Nifty base date (index = 1000). Use "1996-04-22" for the launch date.
TRADING_DAYS = 252

# Trading cost as a fraction of trade value, per side (brokerage + taxes + slippage).
COST = 0.0005               # 0.05% when buying or selling the index
OPTION_COST = 0.02          # 2% of the premium when buying or selling an option

# All results are on a PRICE basis (dividends ignored). Holding the index would also have
# earned about 1.5% a year in dividends, so idle cash is credited 6.0% - 1.5% = 4.5%.
RISK_FREE = 0.06
DIVIDEND_YIELD = 0.015
CASH_RATE = RISK_FREE - DIVIDEND_YIELD

PROFIT_TARGET = 0.02       # question 4: book profit at +2% from the previous close

SMA_DAYS = 200              # question 5: trend filter
BAND = 0.02                 # price must cross the average by 2% before we act
IN_SAMPLE_END = "2010-12-31"
