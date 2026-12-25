# Additional model comparisons

Each study now opens a second set of results under **Compare models**. Choose a test, year and benchmark. Move the chart slider or use the arrow keys to read individual dates. The line chart starts on the model with the lowest full-period score. This is a retrospective display choice. The December [forecast archive](FORECASTS.md) remains unchanged.

![Cushing inventory chart and model comparison](cushing.png)

## Results

The [model rules and snapshot](https://github.com/robro19/quant-projects/commit/ff80e3aaa6a8cb91ec3675b4792fe3e4b4b367d6) were stored before scoring. These five historical tests contain 11,855 scored rows. The two equity tests use the same 359 months, and firms in the sales study share calendar quarters. The 11,855 rows do not represent independent trials.

| Study | Sample | First control | Second control | Candidate | 95% interval for reduction vs second control |
|---|---|---:|---:|---:|---:|
| Sales growth error, percentage points | 47 filings in 24 quarters | Flat 10.440 | History 8.843 | With heat 8.961 | −0.390 to 0.184 |
| Cushing change error, million barrels | 625 weeks | No change 1.095 | Four-week drift 1.023 | Ridge 0.883 | 0.091 to 0.197 |
| Industry 90% interval score | 10,770 industry months | Adaptive 22.294 | Prior blend 21.795 | Local tails 22.201 | −0.717 to −0.110 |
| Portfolio annualized volatility after costs | 359 months | Equal 13.825% | 36 months 11.040% | 60 months 11.033% | −0.260 to 0.266 |
| BTC volatility error, annualized points | 54 days | Previous day 26.943 | Log HAR 22.283 | With DVOL 21.772 | −2.052 to 3.508 |

Lower scores are better. Positive differences favour the candidate. Sales, storage and BTC scores use mean absolute error. Periods are resampled jointly using [the same 2,000 paired block draws](transfer.py) as the earlier tests. Blocks are three quarters, eight weeks, three months or eight days, respectively. Intervals are exploratory and unadjusted across comparisons.

### Factory heat

The study matched 115 previously identified 10-Q accessions to reported sales. It estimates the percentage change since the most recent available standalone quarterly report. The interval can span a fourth quarter with no standalone filing. Only 47 records had enough prior history and usable imagery in the scoring window from 2021 onward. The baseline uses lagged sales ratios and seasonal terms. Its competitor adds the difference between current site heat and the historical median for the same fiscal end month. Both use the same company-specific training observations and ridge penalty of 18. Filings must predate the target period end. Scene dates are acquisition dates, with no allowance for processing latency.

Adding heat slightly increased error. Retain history alone. This result does not establish an earnings signal. Several projects use previously studied observations here, including the [same scenes](REPLICATION.md) in a new target comparison.

### Cushing

The model fits the latest 260 available weekly changes using local stocks, local momentum, changes in the rest of the US and seasonal terms. The target is the next weekly observation after the most recently published inventory. The EIA normally publishes with a lag, so this is a short-horizon estimate of an upcoming report. The historical snapshot can contain revisions. Historical releases and their exact publication times were not reconstructed.

From January 2015 through December 18, 2026, ridge reduced error by 13.68% against the four-week drift and won on mean absolute error in all 12 calendar years, including partial years. This is the clearest improvement. It says nothing about tank shadow accuracy or oil price direction. The estimate of **25.992 million barrels for December 25** is unscored and is separate from the December Brent volatility forecast.

### Stock ranges and risk

[Thirty value-weighted US industries](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/30_Industry_Portfolios_daily_CSV.zip) supply returns from 1935 through 1969. The tests begin February 1940 after 60 training months and a one-month gap. The candidate interval mixes 75% pooled quantiles with 25% industry-specific quantiles on up to 120 trailing standardized returns. Keep the earlier blend, which covered 89.78% and scored better than the candidate. Interval score is width plus 20 times the distance outside the interval on a miss.

The 60-month portfolio uses 40% diagonal shrinkage against the earlier 36-month model's 20%. Both cap each industry at 30% and charge ten basis points per dollar traded including the initial purchase. Neither minimum-variance model clearly beat the other on risk. Equal weighting finished with more wealth in this sample, despite its higher volatility. The chart shows hypothetical growth after fees, with cash fixed at 100. Filtering years preserves the original starting balance.

### Bitcoin options

The daily test adds November 1 through December 24, 2026 to [earlier training observations](data/validation/btc.csv). Each ridge regression uses 365 preceding examples and lagged daily, weekly and monthly log realized volatility. The second adds the previous closing DVOL. Its 2.29% relative error reduction against the matched regression is uncertain. No option trades or directional forecasts were evaluated.

[Deribit](https://www.deribit.com/) supplied all hourly BTC perpetual closes and all required 23:00 UTC DVOL bars. The first day's final price seeds returns. A missing 20:00 UTC DVOL bar on November 20 is unused. The extractor performs no interpolation. It rejects missing hourly prices or missing closing index values.

## Reproduction

The [frozen inputs](data/challenge.json) run offline with the existing requirements. The command below prints the full JSON report and exports one CSV per study into a new directory. Running with no arguments prints JSON only. Use one BLAS thread to reduce overhead on small portfolio optimizations.

```sh
OPENBLAS_NUM_THREADS=1 python challenge.py --rows /tmp/model-rows
```

For a Cushing update, install xlrd 2.x and save the EIA [local workbook](https://www.eia.gov/dnav/pet/hist_xls/W_EPC0_SAX_YCUOK_MBBLw.xls) as cushing.xls and [national workbook](https://www.eia.gov/dnav/pet/hist_xls/WCESTUS1w.xls) as stocks.xls. Use the same directory for both. Run `python challenge.py --storage /path/to/workbooks`. Check the last observation date in the returned JSON before using an estimate.

To rebuild the source snapshot, place both workbooks, the industry ZIP as ind.zip, and SEC Company Facts JSON files for [STLD](https://data.sec.gov/api/xbrl/companyfacts/CIK0001022671.json), [NUE](https://data.sec.gov/api/xbrl/companyfacts/CIK0000073309.json) and [CMC](https://data.sec.gov/api/xbrl/companyfacts/CIK0000022444.json) in one folder. Use the ten-digit CIK alone as the filing filename. Run `python capture.py /path/to/sources /tmp/new-snapshot.json` with curl installed and internet access to Deribit. The output path must be new. Suppliers may revise historical values.
