# Can satellite heat identify a steelmaking shutdown?

Download [report.html](report.html), then choose **Factory heat → Compare models → Granite City activity**. Move the slider between test scenes, switch the cell outlines off and on, or export the observations. The grid is measured surface temperature relative to the scene's local median. It is not a simulated image.

![Granite City thermal readings](granite.png)

## What worked

A nine-cell model trained on 59 pre-2020 images matched 48 of 57 later monthly operating labels. Its main advantage over measuring the map center was recognizing idle periods. It missed six idle months and three active months. The same site appears in training and evaluation. This is a test of recognizing a contemporaneous operating phase, not of future production, sales, EPS or profitability.

| Method | Accuracy | Balanced accuracy | Brier score |
|---|---:|---:|---:|
| Training frequency | 64.9% | 50.0% | 0.230 |
| Center of plant map | 64.9% | 51.1% | 0.243 |
| Nine learned cells | 84.2% | 80.9% | 0.132 |

At the fixed 50% threshold the learned model recognized 34/37 active months and 14/20 idle months. Balanced accuracy averages these two rates. Brier score averages squared probability errors, so smaller is better. The [fixed model](https://github.com/robro19/quant-projects/commit/1db59b4efa17feff426417856e4290b2302c0f74) preceded scoring. It has no independent site validation. There was only one extended idle phase in the later test. Treating its months as independent shutdowns would overstate the evidence.

| Test year | Operating phase | Correct months |
|---|---|---:|
| 2021 | Active | 10/11 |
| 2022 | Active | 10/11 |
| 2023 through August | Active | 6/7 |
| 2024 | Idle | 6/10 |
| 2025 through November | Idle | 8/10 |
| 2026 from April through November | Active | 8/8 |

## How the labels were assigned

The phase labels approximate the reported operating configuration of iron and steelmaking at the [Granite City Works site](https://www.gem.wiki/U.S._Steel_Granite_City_Works). They cannot verify furnace status at the moment each satellite passed. Downstream processing can continue when steelmaking is idle.

- Training uses April 2013 through October 2015 as active, January 2016 through February 2018 as idle and July 2018 through December 2019 as active. See U.S. Steel's [December 2015 idling disclosure](https://www.sec.gov/Archives/edgar/data/1163302/000116330217000065/x201793010q.htm) and [2018 restarts](https://www.sec.gov/Archives/edgar/data/1163302/000116330219000088/form10q190930.htm).
- The later windows exclude 2020, the end of 2023 and the December 2025 through March 2026 restart period. See the [2023 quarterly filing](https://www.sec.gov/Archives/edgar/data/1163302/000116330223000101/x-20230930.htm), [annual filing](https://www.sec.gov/Archives/edgar/data/1163302/000116330224000009/x-20231231.htm) and [March 30, 2026 restart announcement](https://www.ussteel.com/media/newsroom/-/blogs/u-s-steel-restarts-granite-city-s-blast-furnace-b). The study does not measure how quickly the model would detect the transitions.

## Satellite procedure

1. Use the [Landsat Collection 2 Level 2 catalog](https://planetarycomputer.microsoft.com/dataset/landsat-c2-l2). Choose one Tier 1 Landsat 8/9 L2SP scene per eligible month with scene cloud cover below 35%, ordered by lowest cover then identifier. Of 129 candidate scenes, 116 had at least 70% valid local pixels.
2. Center a 105 by 105 grid of 30 m pixels on 38.695049 N, 90.136073 W. Require positive thermal DN and QA_PIXEL bits 0 through 5 clear. A 150 m square needs at least 15 of 25 valid pixels. Calculate its median minus the valid local median, multiply by 0.00341802 and round to 0.01 °C. The display saturates at -8 and +12 °C. Scores use the underlying values.
3. Retain cells available in at least 75% of training scenes. Fill missing classifier inputs using that cell's training median. Masked cells remain grey on the display. Rank active minus idle mean contrast divided by the square root of one plus both within-phase variances. Average the top nine cells. The fixed alternative averages eligible cells within the central five by five square.
4. Fit separate standardized logistic regressions on these two summaries, with a squared slope penalty and an unpenalized intercept. Neither the cell selection nor fitting sees later outcomes. Some heat can originate from nearby operations. Retrospective cloud selection and historical reprocessing limit operational conclusions.

## Additional comparisons

All three columns within each row cover the same dates. Lower scores are better. These are additional regional, fund and trading venue tests with overlapping calendar dates and shared national or implied-volatility predictors.

| Study | Test sample | First | Second | Third |
|---|---:|---:|---:|---:|
| East Coast inventory MAE, million barrels | 521 weeks | No change 0.626 | Ridge 0.586 | Adjusted 0.592 |
| Midwest inventory MAE, million barrels | 521 weeks | No change 1.496 | Ridge 1.325 | Adjusted 1.324 |
| Rocky Mountain inventory MAE, million barrels | 521 weeks | No change 0.339 | Ridge 0.329 | Adjusted 0.330 |
| ETF return ranges, interval score | 840 fund months | Gaussian 22.74 | Blend 21.16 | Zero drift blend 21.10 |
| ETF portfolio, annualized volatility | 35 months | Equal 8.37% | Minimum variance 4.97% | Bounded 7.32% |
| Binance BTC/USDT realized volatility MAE | 718 days | HAR 15.058 | With DVOL 15.078 | With shocks 15.114 |
| Bitfinex BTC/USD realized volatility MAE | 926 days | HAR 14.008 | With DVOL 13.883 | With shocks 13.925 |

- **Oil.** Fit a slope from the preceding 104 pairs of ridge forecasts and observed changes, restricted to [0,1]. This did not reliably beat ridge. Regions share dates and the national aggregate. Weekly reference dates precede publication.
- **Ranges.** The existing blend combines 35% Gaussian and 65% volatility-scaled empirical endpoints. Removing estimated Gaussian drift covered 750/840 observations against a 90% target. Its small score gain over the existing blend was inconclusive. Interval score charges width plus 20 times any distance outside the range.
- **Allocation.** A new optimizer penalizes departures from equal weighting and caps each fund at 8.33%, versus 30% for the existing minimum variance rule. It reduced concentration at a cost of 2.36 percentage points of annualized volatility. Both use 24 prior months and 20% diagonal shrinkage. Costs are 10 basis points per dollar including entry and rebalancing from drifted holdings. The 24 funds overlap in exposures. Results assume execution at closing prices with a surviving sample.
- **Bitcoin.** Only complete days with a unique preceding close qualify. A missing or duplicated hourly bar excludes the affected observation and any 30-day lookback using it. A 365-example rolling fit predicts annualized realized volatility from prior log volatility. The last method adds mean absolute daily log-volatility change over a week and the gap below its seven-day peak. Both venues performed worse with those features than with DVOL alone. The last eligible Binance forecast falls in April 2025. The Bitfinex window ends in October 2025.

[Results](field.json) include paired 95% circular block intervals for the four financial studies. They use 2,000 draws of eight eligible weekly or daily periods, or three monthly periods with all funds kept together. Gaps can separate eligible dates. Each interval subtracts the third score from one of the other scores. No multiple-comparison correction was applied.

## Rebuild

Run `python field_models.py` from fieldlab using [thermal grids](data/granite.json) and [financial inputs](data/field.json). Run `python check_release.py --browser` with Playwright Chromium for the full verification.

To refresh inputs, use a temporary directory outside the repository, with pyproj and xlrd installed. For [field_sources.py](field_sources.py), save each [EIA regional workbook](https://www.eia.gov/dnav/pet/hist_xls/WCESTP11w.xls) as WCESTP11, WCESTP21 or WCESTP41. Save hourly [Binance](https://www.cryptodatadownload.com/cdd/Binance_BTCUSDT_1h.csv) and [Bitfinex](https://www.cryptodatadownload.com/cdd/Bitfinex_BTCUSD_1h.csv) files as Binance_BTCUSDT and Bitfinex_BTCUSD. Save [Stock Analysis ETF histories](https://stockanalysis.com/api/symbol/e/SPY/history?range=5Y) under the 24 tickers in FUNDS. Rolling histories may no longer match the snapshot. The normalizer reuses existing national inventory and Deribit data.

For [granite_source.py](granite_source.py), set raw to that temporary folder. The token is temporary and must stay private.

```sh
set -eu
catalog='https://planetarycomputer.microsoft.com/api/stac/v1/search?collections=landsat-c2-l2&bbox=-90.1362,38.6949,-90.1359,38.6952'
for span in 2013-04-01/2019-12-31 2021-01-01/2023-08-31 2024-01-01/2026-11-30
do
  curl -fsSL "$catalog&datetime=$span&limit=1000" > "$raw/${span%%-*}"
done
curl -fsSL 'https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2' > "$raw/access.json"
python granite_source.py "$raw" "$raw/granite.json"
rm "$raw/access.json"
python field_sources.py "$raw" "$raw/field.json"
```
