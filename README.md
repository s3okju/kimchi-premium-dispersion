# Monetizing Cross-Coin Differences in the Kimchi Premium

Coins trade at a premium on Korean exchanges, and the size of that premium differs from coin to coin. This project measures the gap across 92 coins listed on both Upbit and Binance, and studies a strategy that captures it by transferring coins only, without moving won across the border.

**[Read the paper (PDF)](paper/paper.pdf)**

![Daily spread between the highest and lowest Kimchi premium](paper/figures/premium_spread.png)

## Result

Compounding the daily max-minus-min premium over one year from July 2023 gives a theoretical cumulative return of about 56,700%. This is a **gross upper bound**. It ignores fees, slippage, inventory risk and transfer delays, and assumes execution at the same closing prices used to pick the coins. It is not an achievable return.

## Method

1. Collect daily closes from Upbit (KRW) and Binance (USDT), and USD/KRW from Yahoo Finance, aligned to UTC.
2. Compute each coin's premium: `(Upbit - Binance × FX) / (Binance × FX) × 100`.
3. Take the daily spread between the highest and lowest premium.
4. Compound the spread to get the cumulative gross return.

## Run

```bash
pip install -r requirements.txt
python src/kimchi_premium.py --start 2023-07-01 --end 2024-07-01
```

Charts and CSV files are written to `results/`. Offline tests: `pip install pytest && pytest`.

Numbers will not match the paper exactly. Coins since delisted from either exchange are skipped, and the original run used the 365 days available when it was executed in July 2024.

## Contents

| Path | Description |
|---|---|
| `paper/` | Paper (PDF, LaTeX source, original figures) |
| `src/kimchi_premium.py` | Cleaned-up version of the original code, with fixed time zones, date ranges and error handling |
| `original/` | Original 2024 notebook (Korean comments, outputs removed). It is kept for reference and does not run as is |

## Background

By Seok Ju Kim, Department of Financial Engineering, Ajou University. **Top Excellence Award (최우수상)**, 2024 Ajou University Basic Software Education SOFTCON, October 2024 ([official winners list](https://www.ajou.ac.kr/aiedu/swuniv/swcvg-program02.do), in Korean). The paper is an English adaptation of the original Korean poster.

For research and education only. Not investment advice.
