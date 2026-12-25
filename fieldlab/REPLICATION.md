# Seven historical stress tests

The original [nine tests](VALIDATION.md) remain visible. These additional tests use different companies or earlier dates. The stock samples share calendar months with earlier work. All results are historical. None establishes live performance.

| Target | Test sample | Simple benchmark | Second comparison | New model |
|---|---|---:|---:|---:|
| Diluted EPS, mean absolute error in dollars | 47 reports from 2021 onward | Last filing 1.0353 | EPS regression 1.1084 | With heat 1.1116 |
| Weekly WTI change, mean absolute error in dollars per barrel | 365 weeks, 2007 to 2013 | No change 2.5445 | Price only 2.5412 | With stocks 2.5403 |
| Absolute WTI move, same units | Same 365 weeks | Slow median 1.6409 | Fast median 1.6012 | Blend 1.5792 |
| Absolute WTI move, same units | 313 weeks, 1993 to 1998 | Slow median 0.3457 | Blend 0.3465 | Daily features 0.3514 |
| Monthly stock interval score | 840 forecasts over 35 months | GBM 44.56 | Zero drift 44.03 | Adaptive 42.48 |
| Annualized portfolio volatility after costs | 35 months | Equal 15.15% | Clusters 15.36% | Shrinkage 11.63% |
| Next-day BTC volatility, mean absolute error in points | 365 days in 2022 | Previous day 22.14 | HAR blend 18.25 | HAR with DVOL 18.07 |

Lower scores are better within each row. Only Bitcoin's improvement over the previous day clearly excluded zero in the paired 95% intervals. Its gain over the stronger blend remained uncertain. The steel test gives no reason to add heat to the earnings model. The oil blend lost its small advantage in the earlier period.

[Model definitions](replication.py) and the [earlier oil experiment](early_oil.py) were committed separately before scoring their respective tests. Each fit uses earlier observations. The [dated results](replications/) include two comparisons per model. We resampled dates jointly across firms in 2,000 circular block draws, using 14 days for Bitcoin, eight weeks for 2007 to 2013 oil and three periods elsewhere. A positive difference favours the new model. Intervals are exploratory and unadjusted for multiple comparisons.

## Inputs and limitations

- [Steel filings and scenes](data/replication/mills.csv) pair first reported quarterly diluted EPS from SEC Company Facts with 99 usable Landsat 8 and 9 observations. See [Butler](https://www.gem.wiki/Steel_Dynamics_Butler_plant), [Decatur](https://www.gem.wiki/Nucor_Steel_Decatur_plant) and [Texas](https://www.gem.wiki/CMC_Steel_Texas_plant). Compare median surface temperature in a 15-pixel radius with a control 58 pixels south. Require at least 426 clear pixels per circle. Both regressions train on the same prior quarters. A single site covers only part of each firm's business. Historical scene selection cannot guarantee real-time availability.
- [EIA commercial inventories](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=WCESTUS1&f=W) and [FRED WTI](https://fred.stlouisfed.org/series/DCOILWTICO) use Friday weeks and averages of available daily quotes. Predict changes in weekly averages with inputs through three weeks before the target. The national series cannot validate individual tank estimates. Revisions remain possible.
- [Adjusted stock prices](https://stockanalysis.com/stocks/nvda/history/) provide monthly returns and annualized root mean squared daily log returns. January 2022 through December 2023 supplies the initial window. January 2024 through November 2026 supplies the evaluation. The adaptive range uses prior standardized returns. Its 90% bands covered 89.4% versus 87.0% for GBM. The score charges interval width plus 20 times the distance outside it. Portfolios pay 10 basis points per dollar traded including startup. The sample excludes delisted firms and has only 35 monthly observations.
- [Deribit](fetch_event.py) provides hourly BTC perpetual closes and DVOL. The first of 610 UTC days seeds the [daily calculation](build_btc.py). The rolling regression uses lagged daily, weekly and monthly volatility and implied volatility. The target measures volatility, not price direction.

## Daily CSV replay

Run `python daily_panel.py /path/to/quotes` with 24 distinct ticker files such as NVDA.csv. The reader accepts Alpha Vantage style daily adjusted CSV columns `timestamp` (YYYY-MM-DD) and `adjusted_close`. Supply matching US trading dates spanning at least 28 months. It discards the outer months, keeps the previous closing price as an anchor and trains for 24 months. Check the exchange calendar separately since sessions missing across all files may escape detection. The command prints JSON without touching the saved results. This interface was tested with the Stock Analysis observations converted to that schema.

## Verify the release

Run `python check_release.py` after installing the dependencies listed in [README](README.md). Add `--browser` with Playwright and Chromium installed. The check rebuilds the analyses in a temporary directory, compares saved values, runs unit tests and checks the report against the published HTML.
