"""Cross-coin dispersion in the Kimchi premium.

Downloads daily closes from Upbit (KRW) and Binance (USDT) plus the USD/KRW
rate, computes each coin's Kimchi premium, and compounds the daily gap between
the highest and lowest premium. The result is a gross, frictionless upper
bound, not a tradable return.

Usage: python src/kimchi_premium.py --start 2023-07-01 --end 2024-07-01
"""
import argparse
import time
from pathlib import Path

import pandas as pd

# The 92 coins in the original study, listed on both Upbit and Binance in mid-2024.
COINS = """
BTC ETH NEO MTL XRP ETC SNT WAVES XEM QTUM LSK STEEM XLM ARDR ARK STORJ ADA POWR ICX EOS
TRX SC ONT ZIL POLYX ZRX LOOM BCH BAT IOST CVC IQ IOTA HIFI ONG GAS ELF KNC THETA QKC
TFUEL MANA ANKR AERGO ATOM MBL WAXP HBAR STPT ORBS VET CHZ STMX HIVE KAVA LINK XTZ JST
SXP DOT GLM SAND DOGE PUNDIX FLOW AXS STX SOL MATIC AAVE 1INCH ALGO NEAR AVAX T CELO GMT
APT SHIB MASK ARB EGLD SUI GRT BLUR IMX SEI MINA ASTR ID PYTH STG
""".split()


def _by_utc_date(series):
    """Index a daily series by timezone-naive UTC calendar date."""
    idx = pd.DatetimeIndex(series.index)
    if idx.tz is not None:
        idx = idx.tz_localize(None)  # keep the label date of the daily bar
    out = pd.Series(series.to_numpy(dtype=float), index=idx.normalize())
    return out[~out.index.duplicated(keep="last")].sort_index()


def fetch_usdkrw(start, end):
    import yfinance as yf

    df = yf.download("KRW=X", start=start, end=end, progress=False)
    if df is None or df.empty:
        raise RuntimeError("No USD/KRW data returned by Yahoo Finance")
    close = df["Close"]
    if isinstance(close, pd.DataFrame):  # recent yfinance returns MultiIndex columns
        close = close.iloc[:, 0]
    return _by_utc_date(close)


def fetch_upbit(coin, start, end):
    """Upbit daily candles open at 09:00 KST, which is 00:00 UTC of the same date."""
    import pyupbit

    days = (pd.Timestamp(end) - pd.Timestamp(start)).days
    to = pd.Timestamp(end).strftime("%Y-%m-%d 09:00:00")
    df = pyupbit.get_ohlcv(f"KRW-{coin}", interval="day", count=days + 1, to=to)
    if df is None or df.empty:
        raise ValueError("no Upbit data")
    return _by_utc_date(df["close"])


def fetch_binance(coin, start, end, exchange):
    since = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
    stop = int(pd.Timestamp(end, tz="UTC").timestamp() * 1000)
    rows = []
    while since < stop:
        batch = exchange.fetch_ohlcv(f"{coin}/USDT", timeframe="1d", since=since, limit=500)
        if not batch:
            break
        rows += batch
        since = batch[-1][0] + 86_400_000
    if not rows:
        raise ValueError("no Binance data")
    idx = pd.to_datetime([r[0] for r in rows], unit="ms")
    return _by_utc_date(pd.Series([r[4] for r in rows], index=idx))


def kimchi_premium(upbit_krw, binance_usdt, usdkrw):
    """Premium in percent, on dates where all three prices exist (FX trading days)."""
    df = pd.concat([upbit_krw, binance_usdt, usdkrw], axis=1, join="inner").dropna()
    df.columns = ["upbit", "binance", "fx"]
    fair = df["binance"] * df["fx"]
    return (df["upbit"] - fair) / fair * 100


def premium_spread(premiums):
    """Daily max-minus-min premium across coins, in percentage points."""
    return premiums.max(axis=1) - premiums.min(axis=1)


def cumulative_return(spread):
    """Compounded gross return in percent, using spread/100 as the daily return.

    This is the original study's approximation. The exact gross return of one
    round trip is (1 + p_max) / (1 + p_min) - 1.
    """
    return ((1 + spread / 100).cumprod() - 1) * 100


def collect(start, end, coins=COINS):
    import ccxt

    fx = fetch_usdkrw(start, end)
    exchange = ccxt.binance({"enableRateLimit": True})
    premiums, skipped = {}, {}
    for coin in coins:
        try:
            p = kimchi_premium(fetch_upbit(coin, start, end),
                               fetch_binance(coin, start, end, exchange), fx)
            premiums[coin] = p[(p.index >= start) & (p.index < end)]
        except Exception as exc:  # e.g. coin since delisted from one exchange
            skipped[coin] = str(exc)
        time.sleep(0.1)  # Upbit public API rate limit
    if not premiums:
        raise RuntimeError(f"No usable coins. Errors: {skipped}")
    return pd.DataFrame(premiums), skipped


def plot(series, title, ylabel, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 5))
    series.plot(ax=ax)
    ax.set(title=title, xlabel="Date", ylabel=ylabel)
    ax.grid(True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--start", default="2023-07-01")
    ap.add_argument("--end", default="2024-07-01", help="exclusive")
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    premiums, skipped = collect(args.start, args.end)
    spread = premium_spread(premiums)
    cumulative = cumulative_return(spread)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    premiums.to_csv(out / "premiums.csv")
    pd.DataFrame({"spread_pp": spread, "cumulative_return_pct": cumulative}).to_csv(out / "summary.csv")
    plot(spread, "Daily Difference between Maximum and Minimum Kimchi Premium",
         "Percentage points", out / "premium_spread.png")
    plot(cumulative, "Cumulative Gross Return (no costs)", "Percent", out / "cumulative_return.png")

    print(f"Coins used: {premiums.shape[1]}, skipped: {len(skipped)} {sorted(skipped)}")
    print(f"Days: {len(spread)}, mean spread: {spread.mean():.2f} pp")
    print(f"Cumulative gross return: {cumulative.iloc[-1]:,.0f}%")


if __name__ == "__main__":
    main()
