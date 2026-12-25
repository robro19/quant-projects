# Forward tests on recorded data

The [dashboard](report.html) includes a test selector under each original study. Open **Inspect individual predictions** to see each target and forecast. Stock tables include a company filter. The bundled results are research benchmarks, separate from the original shorter examples at the top of each tab. Imported data does not inherit historical scores.

## What held up

The strongest evidence concerns the magnitude of risk. There is little evidence here of predictable stock or oil returns. These are historical walk-forward experiments using data available at retrieval time. They are not a record of forecasts issued in real time.

| Holdout and target | Reference | Comparison | Selected challenger | Assessment |
| --- | ---: | ---: | ---: | --- |
| [Cleveland-Cliffs EPS](results/heat.csv), three 2026 quarters | Prior mean 0.501 | Heat OLS 0.339 | Lag + median 0.300 | Too few reports. The selected rule ignores heat |
| [Monthly WTI return](results/oil.csv), Jan–Sep 2026 | Flat 11.845 | Inventory OLS 11.408 | Half ridge 11.602 | Lost to inventory OLS |
| [WTI weekly change](results/weekly.csv), 100 weeks from Jan 2025 | Flat 3.306 | Inventory OLS 3.308 | Half ridge 3.299 | Little separation |
| [WTI absolute weekly move](results/oil_size.csv), same weeks | Long median 2.331 | Last size 2.899 | Blend 2.051 | Lower error than both controls |
| [Seven stocks, monthly return](results/stock.csv), 245 forecasts from Jan 2024 | Flat 8.357 | GBM 8.208 | Robust drift 8.329 | Retain GBM as the comparison model |
| [Seven stocks, absolute return](results/stock_size.csv), same dates | Long median 5.294 | Last size 6.703 | Scaled RMS 5.402 | Lost to long median |
| [Separate 12-stock monthly volatility](results/sector.csv), 420 forecasts from Jan 2024 | Prior month 6.892 | Annual geometric mean 5.549 | Pooled log risk 5.612 | Beat persistence but lost to annual average |
| [Portfolio risk](results/clusters.csv), 35 months from Jan 2024 | Equal 24.48% | Original clusters 33.99% | 20% shrinkage 19.38% | Lower annualized volatility, with costs |
| [BTC next-day volatility](results/btc.csv), 669 days from Jan 2025 | Prior day 16.063 | DVOL 15.081 | HAR blend 12.702 | Lower error than both controls |

All values except portfolio risk are mean absolute errors. EPS uses USD/share. WTI weekly changes use USD/barrel. Stock and oil returns use percentage points. Volatility errors use annualized volatility points. The portfolio file contains realized net monthly returns in percent, with a zero cash comparator. The portfolio score is their annualized sample standard deviation. Lower is better for every primary score.

## Evaluation rules

1. The [first model commit](https://github.com/robro19/quant-projects/commit/60d33d79871f7fe5a3edd22bc36422efd60fb640) records the original split dates, feature recipes and scoring before the first aggregate holdout run. The [12-stock extension](https://github.com/robro19/quant-projects/commit/da8aab4755923744c36eb550f5430e5ee17fcd01) followed that run. It uses different companies and preserves all eight earlier score sets. These commits document the work sequence. They are not third-party preregistration.
2. The first two columns of each study are comparison rules. Among the remaining candidates only, the lowest development loss selects one challenger. Earlier test labels may enter later fits after the specified lag. No holdout score selects the challenger. Some other candidates scored better on the test set. All remain visible. Switching to a winner after inspection would require a fresh evaluation.
3. [summary.json](results/summary.json) gives development and test losses, the zero-based challenger index, the comparison with the first reference and stock interval coverage. A paired circular block bootstrap draws 2,000 samples of consecutive dates, using 14 days for BTC, eight weeks for signed WTI changes and three dates elsewhere. The absolute WTI study uses three weeks. All companies on a date stay together. Intervals are central 95% percentiles of reference loss minus challenger loss. They are conditional on the predictions and do not correct for multiple experiments or refit the models. Fewer than 12 dates suppresses the interval.
4. Model selection and scores use [research.py](research.py) and [validate.py](validate.py). All regressions standardize on prior training rows. Arithmetic is based on unrounded results. The CSVs round to eight decimals.

## Why the benchmarks matter

**Earnings.** Eight more local Landsat measurements cover the first three 2026 quarters. The thermal regression uses the matching quarter's temperature anomaly, so this is a quarter-end nowcast. Filing dates limit access to previous EPS. Acquisition dates stand in for imagery availability. The selected challenger averages the last known EPS and median of the last three. A lag-plus-heat regression scored 0.177 on the three test cases, but it was not selected in development. No claim that the imagery adds value is warranted.

**Oil.** The monthly test uses the existing lagged national inventory model. The weekly test uses weekly mean WTI changes in dollars so the model can include prices near zero. For inventory week t, inputs include year-over-year and one- and four-week stock changes and absolute-dollar price differences ending at t. The decision follows t+1, and the forecast covers the change in weekly averages from t+2 to t+3. Monthly horizons are one period later. Labels must end before the decision period. Ridge regression caps training targets at the 92nd percentile of absolute moves and shrinks coefficients. Half ridge halves its prediction. The size study separately estimates absolute dollar moves using prior 13- and 104-week medians, weighting the short estimate 65%. It uses no imagery. An improvement in size prediction carries no direction signal.

**Stocks.** Each monthly forecast fits 60 completed months. The GBM control uses the analytic lognormal median, avoiding random sampling error. The selected drift uses 25% historical median log return and 75% of a fixed 0.5% monthly assumption. The nominal 90% interval covered 86.12% of the holdout. The separate size study scales a trailing 12-month root mean square by 0.67449. Neither challenger convincingly improved on its controls.

The additional panel forecasts monthly realized volatility across 12 different stocks. The pooled model learns from prior complete months only. It uses the last log volatility and its three- and twelve-month averages. The first six development forecast dates select the challenger. Cross-company observations share market shocks. The 420 rows represent only 35 test months.

**Portfolios.** At each rebalance, the prior 60 monthly returns estimate the covariance matrix. The selected optimizer shrinks 20% toward the diagonal and minimizes portfolio variance under long-only weights, a 30% cap and a fully invested budget. The original clusters, equal weights, mixed portfolio and another shrinkage level remain available. All are charged 10 basis points per dollar bought or sold, starting in cash and carrying drifted weights into each rebalance. No final liquidation fee. No taxes, liquidity limits or intraday execution model. Thirty-five months is a limited sample. The reduced volatility does not establish higher expected returns.

**BTC.** Daily realized volatility is 100 times the square root of 365 times the sum of 24 squared hourly log returns. The previous UTC day's close is the first return's anchor. Heterogeneous autoregression (HAR) uses logged realized volatility over the prior day, week and 30 days. One version includes lagged DVOL. Training uses up to 365 preceding labels. The selected prediction blends the log forecast with the prior week's mean log volatility equally before exponentiation. DVOL reflects a different horizon. The model estimates volatility, not price direction, and cannot establish an options trading profit.

## Reproduction and limitations

From the fieldlab folder, run the following commands with the dependencies in requirements.txt.

```sh
python validate.py
python run.py
python -m unittest -v
python browser_check.py
```

The last command requires Playwright and Chromium as described in the [README](README.md). The pipeline is offline. [Source notes](data/validation/README.md) explain the inputs. A rerun on these snapshots is a reproducibility check. It cannot turn the same dates into fresh data. A stronger claim requires forward collection, timestamped publication vintages, a larger issuer panel and independent market regimes.
