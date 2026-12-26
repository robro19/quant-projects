# Additional overpasses and market transfers

## Granite City results

The [published protocol](https://github.com/robro19/quant-projects/commit/a21be748aa9f9b1f009b6800e8d83c7724619423) covered 136 additional Landsat images. Of these, 103 met the local clearance rule. Only these additional scenes enter the filter after the 59 original training images. Open [report.html](report.html) locally and select **Factory heat → Compare models → Additional overpasses**. Use **Next missed image** to inspect each error.

| Model | Active correct | Idle correct | Accuracy | Balanced accuracy | Brier loss |
|---|---:|---:|---:|---:|---:|
| Fixed centre | 52/57 | 1/46 | 51.5% | 46.7% | 0.304 |
| Nine cells | 43/57 | 28/46 | 68.9% | 68.2% | 0.192 |
| With history | 44/57 | 41/46 | 82.5% | 83.2% | 0.136 |

The filter avoided 14 errors on balance, 13 of them during idle periods. The original 84.2% result used a different selection of images. Compare methods within this table. The extra scenes revisit the same mill and the same long shutdown. Gaps around known changes reset the filter, so these results cannot measure detection delay. No test here establishes an earnings advantage.

## Protocol fixed before scoring

Keep the original Granite training data, nine cells and logistic fit. Test every other eligible overpass in the two published later windows, excluding all original IDs. Use the original 70% local clearance and 35% scene cloud rules. Compare single scenes to a two-state filter. Start at the training frequency. For each day elapsed, decay the previous posterior toward the training frequency with a 30-day half-life. Reset after 60 days. Multiply the resulting odds by the scene odds divided by training odds. Never use test labels for updates. Report Brier loss, accuracy and balanced accuracy across accepted scenes and accuracy by phase. These images share operating periods with earlier results.

Use 24 Vanguard ETFs, PADD 1 and 3 total gasoline and Bitfinex BTC/UST plus Binance BTC/BUSD. Reuse field_models with these changes to the final comparator only.

- For gasoline changes, shift the ridge forecast by half the median of 52 past signed residuals.
- For volatility, shift log HAR with DVOL by half the median log residual over the prior 60 eligible predictions.
- For return intervals, scale both zero-drift blend endpoints by the 90th percentile of the preceding 12 months of realized directional ratios across funds, clipped to [0.8,1.25]. Use the unscaled blend during warmup.
- For allocation, cap minimum variance at 15% per fund with the same covariance shrinkage as before. Compare with unconcentrated equal weights and the existing 30% cap.

Keep the existing losses, periods, fees and block intervals. These are retrospective transfers. Gasoline is a related product, not crude oil. ETFs overlap in holdings and Bitcoin pairs share market moves.

## Market results

The middle column of estimates had the lowest loss in all six tests. Retain those models as references. The tighter portfolio cap is useful for limiting concentration but carried higher realized risk. All numerical comparisons use matched dates per row. See [results and paired intervals](revisit.json) and the [original methods](GRANITE.md).

| Test | Sample | Baseline | Existing method | Trial |
|---|---:|---:|---:|---:|
| East Coast gasoline MAE, million barrels | 521 weeks | 1.353 | 1.274 | 1.278 |
| Gulf Coast gasoline MAE, million barrels | 521 weeks | 1.446 | 1.399 | 1.407 |
| Binance BTCBUSD volatility MAE, points | 286 days | 13.923 | 13.844 | 13.915 |
| Bitfinex BTCUST volatility MAE, points | 705 days | 14.314 | 14.181 | 14.185 |
| Vanguard return interval score | 840 fund months | 18.40 | 17.21 | 17.65 |
| Vanguard annualized portfolio volatility | 35 months | 9.78% | 5.95% | 8.02% |

Baselines are zero change, log HAR, Gaussian ranges and equal weights respectively. Existing methods are ridge, HAR with DVOL, zero-drift blend and the 30% cap. The scaled range covered 90.1% of returns versus 91.0% for the blend, closer to the 90% target, but had a worse interval score. Short histories, overlapping exposures and correlated dates limit inference. This tests realized volatility rather than traded option returns. Portfolio risk alone cannot establish profitability.

## Reproduction

From fieldlab run `python revisit.py > revisit.json`, then `python run.py`. Use `python check_release.py --browser` for a clean rebuild with Playwright and Chromium. The saved inputs require no downloads.

For source refresh, use a private temporary folder and install pyproj and xlrd.

- Follow [Granite City](GRANITE.md) for the 2021 and 2024 catalog windows and temporary token. Run `python revisit_source.py "$raw" data/revisit.json` and remove the token. The original monthly scene IDs are excluded before measuring any pixels.
- Save [EIA national](https://www.eia.gov/dnav/pet/hist_xls/WGTSTUS1w.xls), [East Coast](https://www.eia.gov/dnav/pet/hist_xls/WGTSTP11w.xls) and [Gulf Coast](https://www.eia.gov/dnav/pet/hist_xls/WGTSTP31w.xls) workbooks as WGTSTUS1, WGTSTP11 and WGTSTP31. Reference dates precede releases.
- Save [Binance](https://www.cryptodatadownload.com/cdd/Binance_BTCBUSD_1h.csv) and [Bitfinex](https://www.cryptodatadownload.com/cdd/Bitfinex_BTCUST_1h.csv) under the PAIRS names in [market_revisit.py](market_revisit.py). Save [Stock Analysis](https://stockanalysis.com/api/symbol/e/VTI/history?range=5Y) adjusted histories under each FUNDS ticker. Run `python market_revisit.py "$raw" data/markets2.json`. DVOL uses the existing snapshot. Later source vintages can change and the five-year ETF window rolls.
