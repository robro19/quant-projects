# Can a steel mill model work in a different state?

## Protocol recorded before scoring

Train exclusively on the 59 accepted pre-2020 Granite City scenes. In each image average the nine hottest valid 150 m cells, then subtract the 90th percentile of valid cell values. Fit the existing penalized logistic regression to this contrast. This replaces fixed map positions because mill layouts differ. Compare the training frequency, this classifier and the existing 30-day half-life filter without changing its prior or reset rule. Use a 50% cutoff, balanced accuracy and Brier loss. Score every eligible Zug Island month in April 2013 to June 2019 as the operating era and January 2023 to November 2026 as the idle era. Select one scene per month, using Granite City's cloud and pixel rules. This is a geographic test with overlapping dates, not a forward forecast. No Michigan labels or pixels enter training.

Additional tests keep the earlier scores, fees and intervals. Use the same evaluation dates in each comparison.

- East and Gulf Coast distillate fuel oil. Compare no change and ridge to ridge plus half the mean residual from 52, 104 and 156 weeks earlier. Use ridge until all three exist.
- Binance BTC/EUR and BTC/BRL. Compare log HAR and HAR with DVOL against the latter with a weekend indicator for the target date, using the existing rolling 365-example fit.
- Kenneth French Europe and Japan daily value-weighted size and book-to-market portfolios. Start in January 1991 and end in September 2026. Evaluate from month 25. Compare Gaussian and zero-drift blend intervals to the midpoint of the blend and the two-year zero-drift Gaussian interval.
- Compare equal weighting and existing 24-month minimum variance to minimum variance using exponential covariance weights with a 12-month half-life over the same 24 months. Both use 20% diagonal shrinkage and a 30% position limit.

Retain all comparisons regardless of result. Each panel has correlated dates and instruments.

## Results

[Protocol commit](https://github.com/robro19/quant-projects/commit/2c25cdfe114fb84670ae3858db5c4de9d901e9fe) · [Scores, dates and intervals](cross.json) · [Local follow-up](LOCAL.md)

The classifier failed at the new site. It called all 79 accepted Michigan scenes idle, including 42 from the operating era. Both hot-cell methods scored 50% balanced accuracy. With history the Brier loss was 0.476 versus 0.434 for one image and 0.276 for the training frequency. Heat contrast at this location did not separate the two eras reliably. Do not use this classifier at a new site without validation.

The [Zug Island centre](https://en.wikipedia.org/wiki/Zug_Island) is a map reference, not a surveyed furnace coordinate. U.S. Steel [announced the planned shutdown](https://www.sec.gov/Archives/edgar/data/1163302/000116330219000095/ex992signopadjf4q2019.htm) and [reported the subsequent permanent idling](https://www.sec.gov/Archives/edgar/data/1163302/000116330223000016/R38.htm). See also the [2022 annual report](https://www.sec.gov/Archives/edgar/data/1163302/000110465923030780/tm231813d6_ars.pdf#page=58). These are broad era labels. Operating days, outages and other industrial heat sources can differ within an era.

| Test | Observations | Baseline | Existing model | Trial | 95% interval for existing minus trial |
|---|---:|---:|---:|---:|---:|
| East Coast distillate MAE, million barrels | 521 | 1.190 | 1.149 | 1.155 | −0.034 to 0.026 |
| Gulf Coast distillate MAE, million barrels | 521 | 1.298 | 1.281 | 1.320 | −0.068 to −0.010 |
| BTC/EUR volatility MAE, points | 718 | 14.96 | 14.99 | 13.19 | 1.33 to 2.26 |
| BTC/BRL volatility MAE, points | 718 | 14.51 | 14.48 | 12.63 | 1.38 to 2.35 |
| Europe interval score | 10,125 | 24.44 | 22.84 | 22.92 | −0.42 to 0.22 |
| Japan interval score | 10,125 | 26.88 | 26.45 | 25.72 | 0.26 to 1.19 |
| Europe portfolio volatility | 405 | 17.39% | 15.54% | 15.54% | −0.08 to 0.09 |
| Japan portfolio volatility | 405 | 18.77% | 17.22% | 17.10% | −0.02 to 0.26 |

Lower losses are better. The [paired block intervals](GRANITE.md) are descriptive, without correction for multiple tests. Keep the inventory ridge model. The weekend feature helped both currency pairs, which share Bitcoin and exchange exposure. In Japan the trial cut coverage from 93.3% to 91.1% against a 90% goal while improving interval score. Europe showed no convincing gain. Neither change in portfolio risk was decisive. Research portfolios ignore underlying implementation costs beyond the assumed fee. Distillate transfer does not validate tank imagery.

## Sources and reproduction

From fieldlab run `python cross.py > cross.json`, then follow [the local rebuild](LOCAL.md). Refresh in a temporary directory with pyproj and xlrd. Raw source vintages can change.

- Use [the Granite City catalog instructions](GRANITE.md) with bbox `-83.1115,42.2827,-83.1113,42.2829`, date spans 2013-04-01/2019-06-30 and 2021-01-01/2026-11-30 saved as 2013 and 2021. Run `python zug_source.py "$raw" data/zug.json`. The extractor uses the midpoint listed above and excludes 2021–22.
- Download the Kenneth French [Europe](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/Europe_25_Portfolios_ME_BE-ME_Daily_CSV.zip) and [Japan](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/Japan_25_Portfolios_ME_BE-ME_Daily_CSV.zip) daily ZIPs, removing the _CSV.zip suffix only. Use the first value-weighted table. Compound daily returns and annualize root mean squared daily log returns with 252 days.
- Save EIA [US](https://www.eia.gov/dnav/pet/hist_xls/WDISTUS1w.xls), [East](https://www.eia.gov/dnav/pet/hist_xls/WDISTP11w.xls) and [Gulf](https://www.eia.gov/dnav/pet/hist_xls/WDISTP31w.xls) spreadsheets without the w.xls suffix. Save CryptoDataDownload [EUR](https://www.cryptodatadownload.com/cdd/Binance_BTCEUR_1h.csv) and [BRL](https://www.cryptodatadownload.com/cdd/Binance_BTCBRL_1h.csv) without the _1h.csv suffix. Run `python cross_source.py "$raw" data/cross.json`. Strict hourly completeness and the DVOL join limit both tests to February 2023 through April 2025.
