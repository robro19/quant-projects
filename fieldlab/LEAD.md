# How early can the models forecast?

Open [report.html](report.html) locally and select **Compare models**. The early sales and margin studies show the readings used for each quarter. The five-sector chart shows how many holdings contributed to diversification, the largest position and turnover at each rebalance.

## Metallus before the final month

The [previous timing check](OHIO.md) removed images from a sample chosen at quarter-end. This test starts the selection again using only the first two months of each quarter. It includes 51 additional images and 12 additional fourth-quarter reports. The [fixed inputs and specifications](https://github.com/robro19/quant-projects/commit/2b36a37721df1a5ef9c92c09cfccc67b7c26017e) preceded scoring.

Of 90 candidate Landsat scenes, 56 passed all four masks across 41 quarters. The evaluation covers 24 matched quarters from March 2020 through September 2026. Both regressions use the same observations.

| Mean absolute error | Last available report | History and prices | Add heat | Reduction from heat, 95% interval |
|---|---:|---:|---:|---:|
| Sales, USD millions | 33.93 | 33.69 | 33.45 | -0.85 to 1.22 |
| Gross margin, percentage points | 5.14 | 5.58 | 5.64 | -0.15 to 0.04 |

Early heat adds little here. The sales difference amounts to $235,000 on average, with uncertainty in both directions. The last available report did best for gross margin. The issuer and some dates and images overlap the prior study. Sales and margin are related outcomes, not independent trials.

### A forecast awaiting the annual report

[December 25, 2026 record](quarter.json) for the quarter ending December 31, 2026. The two heat readings are from October 6 and 22. The November 3 filing and September steel and scrap prices were available in the snapshot. December 25 is the actual issue date. The input cutoff does not establish a December 1 publication.

| Forecast | Last available report | History and prices | Add heat |
|---|---:|---:|---:|
| Sales, USD millions | 337.20 | 330.31 | 330.48 |
| Gross margin | 10.77% | 8.67% | 8.62% |

Run `python quarter.py` to regenerate the estimates. When the first eligible 10-K is available, download [Metallus Companyfacts](https://data.sec.gov/api/xbrl/companyfacts/CIK0001598428.json) as facts.json. Run `python quarter.py --facts facts.json` to calculate the actuals and errors separately. It stays pending without matched facts. Keep quarter.json unchanged. This separate forecast leaves the original [57-row archive](FORECASTS.md) intact.

### Method

- Use at most two distinct acquisition dates per quarter, ranked by cloud cover then scene ID. Both Faircrest and Harrison and their controls must each have at least 426 valid pixels. See [pixel masks and coordinates](OHIO.md). Subtract the site's median contrast for the same quarter in prior years. Clip each deviation to ±10 °C and average the two.
- For fourth quarters, subtract first-reported nine-month sales and gross profit from the first annual figures. Compute the margin from these differences. Never subtract EPS or percentages. The [inputs](data/lead.json) include both accession numbers. Changes in accounting between reports can distort derived quarters.
- At the first day of the last month, only earlier filings qualify. The price observation month precedes quarter-end by three months. The price model uses the latest known value, deviations from the recent median and last matching quarter, and steel and scrap price moves. Predict the change using expanding standardized ridge regression with penalty 12 and at least eight prior examples. The third model adds the thermal anomaly. Earlier acquisitions do not guarantee timely processing or revision-free economic data.

## Four other comparisons

| Study and sample | Reference | Existing model | New model |
|---|---:|---:|---:|
| PADD 5 weekly change, 573 weeks, MAE in million barrels | No change 1.139 | Ridge 1.101 | Adjusted 1.107 |
| Monthly range score, 1,160 stock months | Gaussian 42.31 | Blend 39.59 | Recalibrated 39.61 |
| Annualized volatility after costs, 35 months | Equal 13.83% | Minimum variance 12.54% | Sector limits 13.45% |
| Bitstamp daily volatility, 350 days, MAE in points | Yesterday 20.53 | HAR with DVOL 16.22 | Adjusted 16.05 |

Lower scores are better. These are rolling historical tests. The companies, region and venue change, but dates overlap previous studies. The national oil and Deribit inputs are shared. See [scores by year and paired intervals](lead.json). Each interval subtracts the third score from the first or second. The 2,000 circular block draws use three observed quarterly or monthly periods or eight weekly or daily periods. Stocks stay together within months. All four new models' intervals against their existing alternatives include zero. Multiple comparisons increase the risk of chance findings.

- **Oil.** West Coast estimates reuse the Cushing regression and add half the median signed error over 52 prior weeks. The adjustment made errors slightly larger. Observation dates precede actual releases.
- **Stock ranges.** The 35/65 blend covered 87.59%, against a 90% target. Scaling its widths by the 90th percentile of absolute midpoint errors divided by half-widths over 6 to 12 prior months, bounded to 0.8 through 1.4, covered 87.33%. Neither met the target. The score is width plus 20 times miss distance.
- **Portfolio.** The new rule gives each of five groups 20%. Within each group the deviation of normalized inverse volatility from equal weight is scaled down proportionally when any deviation exceeds 50%. With eight names per group the largest permitted weight is 3.75%. Effective holdings averaged 38.25 versus 7.74 for minimum variance, measured as one divided by the sum of squared weights. The extra diversification came with higher realized volatility. All strategies include opening purchases and rebalancing from drifted weights at 10 basis points per dollar. Calculations assume closing execution. The 40 names have complete histories, so survivorship bias remains.
- **Bitcoin.** The Bitstamp sample ends April 14, 2025 before a missing run of hourly bars. It uses 24 UTC hourly returns per day with the previous Deribit DVOL close. Adding half the prior 60 days' median log error reduced MAE by 0.17 points. The 95% interval runs from -0.03 to 0.40.

## Try the allocation model

Download [desk.html](desk.html). Choose **Allocation**, then **Data files → Load 40 stocks**. Close the data panel and expand the holdings table. Change fees or move the time slider to compare positions and costs. **Example CSV** downloads the sector dataset while it is selected. The same file drives Stock ranges. The experimental range recalibration and risk adjustments are available in the report only.

![Allocation with 40 stocks and five sectors](sectors.png)

## Reproduce

From fieldlab, run the following with the [project dependencies](README.md). The optional desk checks use Node.js and Playwright Chromium.

```sh
python lead.py
python quarter.py
python check_release.py --browser
python desk_build.py
python desk_verify.py
python desk_check.py
```

For a source refresh, follow the [Ohio catalog instructions](OHIO.md) for the SEC and Landsat folder. Run `python ohio_scenes.py "$raw" --early` and repeat with `--early --fourth`. Save [Bitstamp BTC/USD hourly data](https://www.cryptodatadownload.com/cdd/Bitstamp_BTCUSD_1h.csv) as stamp in that folder. In a second folder, save [EIA West Coast](https://www.eia.gov/dnav/pet/hist_xls/WCESTP51w.xls) as WCESTP51 and [Stock Analysis](https://stockanalysis.com/api/symbol/s/AIG/history?range=5Y) JSON files under the ticker names in [GROUPS](lead_sources.py). Run `python lead_sources.py "$raw" "$market" rebuilt.json`. The five-year stock window rolls, so later downloads may fail the vintage check. The frozen national stocks, commodity prices and DVOL come from data/external.json. The separate [fourth-quarter scenes](data/quarter.json) use the same catalog box and October 1 to November 30, 2026.
