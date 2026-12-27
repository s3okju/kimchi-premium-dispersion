# Monetizing Cross-Coin Differences in the Kimchi Premium

Coins trade at a premium on Korean exchanges, and the size of that premium differs from coin to coin. This project measures the gap across 92 coins listed on both Upbit and Binance, and studies a strategy that captures it by transferring coins only, without moving won across the border.

**[Read the paper (PDF)](paper/paper.pdf)**

> **Note:** The code no longer runs correctly because the data sources and libraries it relies on have changed. See [code status](#code-status-no-longer-runs-correctly).

![Daily spread between the highest and lowest Kimchi premium](paper/figures/premium_spread.png)

## Result

Compounding the daily max-minus-min premium over one year from July 2023 gives a theoretical cumulative return of about 56,700%. This is a **gross upper bound**. It ignores fees, slippage, inventory risk and transfer delays, and assumes execution at the same closing prices used to pick the coins. It is not an achievable return.

## Method

1. Collect daily closes from Upbit (KRW) and Binance (USDT), and USD/KRW from Yahoo Finance, aligned to UTC.
2. Compute each coin's premium: `(Upbit - Binance × FX) / (Binance × FX) × 100`.
3. Take the daily spread between the highest and lowest premium.
4. Compound the spread to get the cumulative gross return.

## Code status: no longer runs correctly

> **The code no longer runs correctly and is kept for reference only.** It depends on live data from Upbit, Binance and Yahoo Finance, and those sources and their client libraries have changed since the study was done in July 2024. There are no plans to update it. The results in the paper come from the original 2024 run.

Known causes in the original notebook:

1. **Yahoo Finance dates (`yfinance`).** The notebook calls `tz_convert('UTC')` on the exchange-rate dates. Current `yfinance` returns daily dates without a time zone by default, so this stops with `TypeError: Cannot convert tz-naive timestamps`.
2. **Upbit requests (`pyupbit`).** `pyupbit` returns `None` when a request fails, for example for a market that no longer exists. The notebook does not check for this and stops with `'NoneType' object has no attribute 'index'`. This error was recorded in a February 2025 run; the coin and the reason for the failed request were not logged.
3. **Moving data window.** The notebook asks Upbit for the latest 365 days only, so the study period (July 2023 to July 2024) is now out of reach. The saved copy also has its dates set to a single test day.
4. **Changed listings.** The list of 92 coins is fixed as of mid-2024. Some are no longer available on both exchanges, such as WAVES and XEM, which [Binance removed in June 2024](https://www.theblock.co/news/markets/2024-06-03-binance-to-delist-waves-omg-and-xem-on-june-17-sparking-price-plunges-298063). One failed coin stops the whole notebook.

`src/kimchi_premium.py` was written to avoid these errors, but it has only been tested offline with invented prices, never against the live services. Even if it runs, it skips unavailable coins, so it would not reproduce the paper's figures.

## Contents

| Path | Description |
|---|---|
| `paper/` | Paper (PDF, LaTeX source, original figures) |
| `src/kimchi_premium.py` | Cleaned-up version of the original code, for reference. Not verified against live data |
| `original/` | Original 2024 notebook (Korean comments, outputs removed). No longer runs, see [code status](#code-status-no-longer-runs-correctly) |

## Background

By Seok Ju Kim, Department of Financial Engineering, Ajou University. **Top Excellence Award (최우수상)**, 2024 Ajou University Basic Software Education SOFTCON, October 2024 ([official winners list](https://www.ajou.ac.kr/aiedu/swuniv/swcvg-program02.do), in Korean). The paper is an English adaptation of the original Korean poster.

For research and education only. Not investment advice.
