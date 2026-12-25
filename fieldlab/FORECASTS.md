# December 25, 2026 forecast archive

Open **Forecasts** in any study of the downloaded [dashboard](report.html). Each table compares three models. Use the selector on small screens to see one model alongside its eventual outcome. Download CSV includes all three models regardless of the selection.

![Forecast table for adjusted stock returns](forecasts.png)

[forecasts.json](forecasts.json) is the dated forecast record. This batch contains seven EPS rows, two weekly risk rows, 24 return ranges and 24 portfolio weights. The same January stock returns settle the ranges and portfolio. These are 57 rows, not 57 independent trials. No live track record exists yet. The page runs offline. It does not refresh or place trades.

| Study | Last input | What settles the forecast |
|---|---|---|
| Metals | Filings through Dec 24 | First eligible quarterly diluted EPS for a period ending on or after Dec 25, per issuer |
| Brent | Week ending Dec 20 | Annualized root mean squared daily log return for Dec 28 to Jan 3, scaled by √252 |
| Stock ranges | November 2026 | Adjusted close change from Dec 31 to Jan 29, in percent |
| Portfolio | November 2026 | Same 24 returns, full initial purchase at 10 basis points per dollar. One month cannot establish annualized risk |
| Bitcoin | Week ending Dec 20 | Seven Coinbase log returns for Dec 28 to Jan 3, scaled by √365 |

## What the historical replay found

The [frozen rules and inputs](https://github.com/robro19/quant-projects/commit/03e43b11dfbc9d98c25e69d4e32d9b0cfad49ed4) preceded the score calculation. The released version suppresses bootstrap intervals for fewer than 12 periods. The three quarterly dates in the EPS replay would otherwise form a single resampling block. All numbers below come from history, separately from the prospective entries above.

| Evaluation | Rows | Distinct periods | First reference | Second reference | Challenger |
|---|---:|---:|---:|---:|---:|
| 2026 EPS absolute error in USD | 19 | 3 quarters | Last 1.007 | Median 1.254 | Weighted 1.010 |
| 2025 to Dec 2026 Brent volatility error | 103 | 103 weeks | Last 20.74 | Median 18.08 | Log HAR 17.35 |
| 1975 to 1994 industry interval score | 7,200 | 240 months | GBM 28.06 | Adaptive 26.63 | Blend 26.52 |
| 1975 to 1994 industry annualized volatility | 240 | 240 months | Equal 16.66% | Minimum variance 12.78% | Blend 13.29% |
| 2021 to Dec 2026 Bitcoin volatility error | 312 | 312 weeks | Last 23.04 | Median 18.11 | Log HAR 17.99 |

Lower is better. The 90% blended ranges covered 90.92% of industry returns. Neither weekly model clearly beat its median control in the paired 95% block intervals. Minimum variance beat the blend. Individual stock results can differ from industry results. The tests overlap earlier work in calendar time and underlying markets. No returns came from trading. These tests assess filing and price models. They cannot establish the incremental value of imagery or option prices.

### Timing and data

The weekly model fits a ridge regression on one, four and thirteen weeks of log volatility using at most 260 fully observed examples. The latest completed week and the target have an intervening week. The monthly forecast also leaves one complete month between input and target. Industry bounds pool past standardized log returns across companies with this same lag. The blend uses 35% Gaussian and 65% adaptive endpoints. Minimum variance uses 36 months of returns, 20% diagonal shrinkage and a 30% weight cap. The portfolio blend puts 25% into inverse volatility. Earnings use 70% latest EPS and 30% median of three reports. Quarterly facts generally omit the fourth fiscal quarter.

[freeze.py](freeze.py) uses the [source filenames](TRANSFER.md#data-and-timing) to extract the extension stored in [data/extension.json](data/extension.json). The issue also uses [monthly stock data](data/replication/panel.csv) and [the previous snapshot](data/transfer.json). To reproduce the forecasts from these frozen inputs, run `python forward.py` from fieldlab. It prints JSON without modifying the archive. For numerical verification and dashboard checks run `python check_release.py --browser`.

## Score outcomes when available

Create a local directory for outcomes. Each source is optional. Supply original filenames as follows.

- Save the [Brent](https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU) and [Coinbase](https://fred.stlouisfed.org/graph/fredgraph.csv?id=CBBTCUSD) FRED CSVs as DCOILBRENTEU and CBBTCUSD without extensions. Include the preceding close. Brent requires Dec 24 and Dec 29 through 31 and includes extra quotes if present. A different holiday calendar may leave it pending.
- Save [SEC Company Facts](https://data.sec.gov/api/xbrl/companyfacts/CIK0001675149.json) as ten-digit CIKs without extensions for AA, ATI, CENX, CRS, KALU, RS and WOR. See FIRMS in [prepare_transfer.py](prepare_transfer.py). Only 80 to 100 day 10-Q facts filed within 90 days of period end qualify. The scorer preserves the earliest qualifying disclosure and its accession.
- Use one adjusted daily CSV per stock, named by symbol such as AMD.csv, with timestamp and adjusted_close columns. Both endpoint dates must be present. The scorer keeps the portfolio pending until it receives all 24 returns. Save each source vintage separately to preserve any subsequent revisions.

Run from fieldlab with an existing source folder and a fresh HTML output path.

```sh
python settle.py /path/to/outcomes
python run.py --outcomes /path/to/outcomes --out scored.html
```

The first command emits losses, interval hits, pending counts and any complete portfolio returns. The second creates a local report while preserving the issued dashboard. Missing data stay pending. Partial averages reflect only available outcomes. The CSV download uses percentage points for weights and returns. JSON weights are fractions.
