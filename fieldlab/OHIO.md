# Two Ohio steel mills and four additional model tests

Open [report.html](report.html) locally. Choose a project, then **Compare models** and the relevant study. In either Metallus study, use the date slider to inspect both sites and the error difference for the selected quarter.

## Does the temperature signal help?

Adding heat reduced average errors on 21 previously unscored Metallus quarters from March 2020 through September 2026. This is one company and two related outcomes. It does not resolve the weaker results at [Gary Works](GARY.md).

| Mean absolute error | Last report | History and prices | Add both mills | Reduction vs prices, 95% block interval |
|---|---:|---:|---:|---:|
| Diluted EPS, dollars | 0.331 | 0.316 | 0.301 | 0.004 to 0.027 |
| Gross margin, percentage points | 4.386 | 4.182 | 3.928 | 0.081 to 0.438 |

![Two-site temperature and timing checks in the report](ohio.png)

The input contains 38 reports and 76 candidate scenes. The masks accepted 59 scenes covering 36 calendar quarters. Heat improved EPS in 13 of 21 reports and gross margin in 15. The reduction stayed positive when omitting each evaluation year in turn and after removing the largest gain. These checks omit scores without retraining on a different sample.

[Post-test sensitivity checks](heat_sensitivity.json) also show a weakness. Removing imagery from the final 14 days of every quarter and refitting left 17 forecasts, with reductions of $0.016 and 0.188 percentage points. Removing the final 30 days left 13 forecasts and increased errors by $0.008 and 0.189 percentage points. These are acquisition cutoffs on the selected scenes. They also change the sample and cannot establish real-time availability. Faircrest alone scored better than the pair on these dates, while Harrison alone increased gross-margin error. The single-site comparisons are exploratory. The original two-site model remains the reported test.

The [initial model snapshot](https://github.com/robro19/quant-projects/commit/16213642cc999597a675acef32088278daffeaa9) specifies the two-site comparison, healthcare panel, Gulf Coast inventory test and Gemini forecasts. A later extractor fix accepts both projection field names used by the Landsat catalog. The [utility test](https://github.com/robro19/quant-projects/commit/ed2c4afd3160066b5c81e75c81c827d3704ba0c1) followed the healthcare result. None of these tests changes the [dated forecasts](FORECASTS.md).

### Measurement

- Both sites belong to Metallus, formerly TimkenSteel. Coordinates come from Global Energy Monitor for [Faircrest](https://www.gem.wiki/Metallus_Faircrest_steel_plant) and [Harrison](https://www.gem.wiki/Timken_Harrison_steel_plant). Use the two lowest scene cloud fractions under 35% per calendar quarter, January through September. Only Tier 1 Landsat 8 and 9 L2SP products qualify. Some adjacent images can come from the same pass. The statistical unit is the quarter.
- For each image, sample a 15-cell radius around each site and another circle 58 cells south. Require at least 426 of 709 valid pixels in **each** circle, with positive thermal DN and bits 0 through 5 clear in QA_PIXEL. Subtract reference median from site median, multiply by 0.00341802 and take the quarterly median for each site. Differences are in °C.
- Subtract each site's median over earlier observations of the same calendar quarter, clip deviations at ±10 °C and average the two deviations. Use zero until there is prior seasonal history. A warm surface can reflect factors beyond output. Land use, snow and local weather can change the contrast.
- Use the first matched quarterly SEC 10-Q facts for diluted EPS, gross profit and sales. Gross margin is 100 times gross profit divided by sales. Operating income was unavailable as a consistent series after 2019. Fourth quarters are excluded. The company totals cover more than these two locations.
- Predict the change from the last known filing using its level, deviation from the last three filings' median, log steel price change and steel less scrap log price change. Both models use the same matched reports, expanding ridge regression with penalty 12, and at least six prior examples. Only the last model receives the thermal anomaly. Only reports filed before the target quarter ends enter training. Price indices lag two months. Retrospective scene selection, processing delays and revised prices can overstate what was available at the time.

## Other results

Lower scores are better. Each comparison uses the same dates for all three models.

| Target | Test size | First | Second | Third |
|---|---:|---:|---:|---:|
| Gulf Coast crude inventory change, MAE in million barrels | 625 weeks | No change 3.515 | Drift 3.685 | Ridge 3.389 |
| Healthcare 90% return interval score | 700 stock months | Gaussian 39.46 | Adaptive 38.76 | Blend 38.09 |
| Utilities 90% return interval score | 700 stock months | Gaussian 22.82 | Adaptive 25.79 | Blend 24.15 |
| Healthcare portfolio volatility | 35 months | Equal 14.72% | Clusters 17.06% | Minimum variance 16.39% |
| Utilities portfolio volatility | 35 months | Equal 15.26% | Minimum variance 15.65% | 50/50 blend 15.33% |
| Gemini BTC/USD realized volatility MAE | 1,029 days | Prior 17.69 | Log HAR 14.09 | With DVOL 13.91 |

- **Oil.** The Cushing regression transferred to a larger region, PADD 3. Its error reduction versus no change was 0.126 million barrels, with a 95% interval of 0.034 to 0.224. The regional series overlaps the national predictor and the original calendar window. Publication lag shortens the forecast horizon.
- **Stocks.** The 35/65 Gaussian and adaptive blend covered 89% for healthcare and 87% for utilities. It beat both competitors in healthcare. Gaussian scored better in utilities. The score adds 20 times any miss distance to range width. Each group has 20 surviving stocks with complete histories and only 35 common test months, January 2024 through November 2026.
- **Allocation.** Equal weight gave the lowest annualized volatility in both groups. Both alternatives in the first sector lost to this simple reference. After seeing that result, we tested an equal split between minimum variance and equal weighting on utilities. It recovered most of the difference, without beating equal weight. All strategies train on 24 trailing months and pay 10 basis points per dollar bought or sold including entry and trades after drift. Execution assumes closing prices.
- **Bitcoin.** The target uses 24 hourly Gemini log returns per UTC day, annualized by multiplying the sum of squares by 365 before taking its square root. Models refit on 365 prior examples. Adding the previous closing Deribit DVOL to lagged daily, weekly and monthly log volatility reduced error by 0.180 points, with a 95% interval from -0.047 to 0.414. The exchange changes, but the dates and implied volatility inputs overlap past work.

[Scores and plotted series](external.json) include paired 95% intervals from 2,000 circular block resamples. Each interval subtracts the third score from the first or second. Blocks contain three observed quarters or months for company data and eight observations for oil and Bitcoin. All stocks in a given month stay together. Intervals are exploratory, without multiple-testing adjustment. These historical tests do not measure prospective accuracy or trading profits.

## Reproduce

The core calculations use only the [normalized inputs](data/external.json) and existing Python dependencies. Run from fieldlab.

```sh
python external.py > /tmp/external-replay.json
python heat_sensitivity.py > /tmp/thermal-checks.json
python -m unittest -q test_external
python check_release.py --browser
```

The last command needs Playwright and Chromium. It rebuilds both files, checks them numerically, rebuilds the original report and tests the dashboard at two widths.

To obtain an updated source snapshot, install xlrd and pyproj in addition to the base requirements. Use a temporary folder outside the repository. Product availability, revised figures and rolling price windows can change. The normalizer checks the price window and rejects a mismatched vintage.

1. Download the [Metallus SEC Companyfacts](https://data.sec.gov/api/xbrl/companyfacts/CIK0001598428.json) response as sec and the [steel products](https://fred.stlouisfed.org/graph/fredgraph.csv?id=WPU1017) and [scrap](https://fred.stlouisfed.org/graph/fredgraph.csv?id=WPU1012) CSVs as WPU1017 and WPU1012. Use a compliant SEC identification header.
2. Save EIA workbooks [Gulf Coast](https://www.eia.gov/dnav/pet/hist_xls/WCESTP31w.xls) and [US](https://www.eia.gov/dnav/pet/hist_xls/WCESTUS1w.xls) as WCESTP31 and WCESTUS1. Save [Gemini hourly prices](https://www.cryptodatadownload.com/cdd/Gemini_BTCUSD_1h.csv) as btc. Closing DVOL observations come from the project's existing Deribit data.
3. Save [Stock Analysis adjusted data](https://stockanalysis.com/api/symbol/s/ABT/history?range=5Y) under each ticker in NAMES from [external_sources.py](external_sources.py). Put the UTILITIES responses under util/ in that folder. The normalizer checks common sessions and drops boundary months.
4. Set raw to the temporary folder. Fetch both catalog windows to cover the 1,000-item limit. Keep temporary credentials private. The extractor uses only the read token and saves local temperature summaries. Do not publish the token.

```sh
set -eu
catalog='https://planetarycomputer.microsoft.com/api/stac/v1/search?collections=landsat-c2-l2&bbox=-81.4395,40.7552,-81.4392,40.7555'
curl -fsSL "$catalog&datetime=2014-01-01/2026-09-30&limit=1000" > "$raw/fair"
curl -fsSL "$catalog&datetime=2014-01-01/2018-12-31&limit=1000" > "$raw/early"
curl -fsSL 'https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2' > "$raw/access.json"
python ohio_scenes.py "$raw"
rm "$raw/access.json"
python external_sources.py "$raw" "$raw/rebuilt.json"
```
