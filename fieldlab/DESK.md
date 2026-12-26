# Forecast desk

Download [desk.html](desk.html) using GitHub's Download raw file button. Open the saved file in a browser. It contains the data and models, runs offline and requires no installation. The [original report](report.html) keeps the satellite, clustering and options research, along with the separate [dated forecast archive](FORECASTS.md).

![Monthly forecast and earlier results for Albemarle](desk.png)

## Run a forecast

1. Select a study, company where applicable and model. **Latest** estimates the observation after the last row of the file. Check the input date. The estimate may already be in the past.
2. Step back one observation. The chart and comparison table stop before the target. **Export** saves that forecast as JSON. **Reveal outcome** adds the observation to subsequent exports for this selection. This is a practice tool. The full history is inside the file.
3. Open **Data files** and download an example. Replace it with a full history using the same plain CSV header, no quoted values, a maximum of 2 MB and up to 15,000 records. Imports recalculate locally. Rejected files leave the previous results in place. Reload to discard imports. Stock ranges and allocation share one dataset.
4. Save the input separately for reproducibility. The JSON records the selected model, cutoff and estimates. Allocation weights follow the exported symbol order. Inventory estimates and ranges in JSON measure changes in millions of barrels. Add the last level for the forecast level.

## Additional model choices

The [latest comparison](FURNACE.md) adds Split weekend for separate Saturday and Sunday effects, Gradual for trading 75% of the way to target weights, 50/50 range for equal weighting of adaptive and zero-drift Gaussian endpoints, and Clipped ridge for limiting extreme training responses. The [four-week Cushing study](BASIS.md) runs separately in the report. The desk estimates one weekly change.

- Bitcoin now defaults to Weekend HAR. It adds a UTC weekend flag to the regression with DVOL. All five options have separate rolling ranges. The file includes [December 25](data/dec25.csv). The next daily estimate from this file is distinct from the frozen [two-day forecast](dec27.json).
- Stock ranges adds Zero drift and Midpoint. The first replaces estimated Gaussian drift with zero in the blend. The second averages that blend with the zero-drift Gaussian endpoints. Neither is consistently best in the [international tests](CROSS.md).
- Allocation adds Recent weights, with a 30% cap and 12-month half-life on the 24 observations. It holds the same shrinkage and fee settings as the other optimizers. This model is separate from the sector allocation.

## Sector allocations

In **Allocation → Data files**, choose **Load 40 stocks** to try the [five-sector comparison](LEAD.md). With sector data selected, the example CSV includes a fifth column called sector. The original four-column equity format still works. To use custom groups, include two or more fixed sector labels. Each label starts with a letter and can contain letters, digits, spaces, ampersands, periods and hyphens, up to 32 characters. A stock must keep the same label across months.

The extra model assigns equal capital to each sector. In a small sector, one stock can carry a large allocation. Check the holdings table before interpreting results. JSON exports include the sector labels in symbol order.

## Inputs and timing

| Study | Example header | Required history |
|---|---|---|
| Earnings | end,symbol,filed,eps,accession | At least eight quarterly filings per issuer, first reported diluted EPS in dollars. Use ISO dates and uppercase symbols. |
| Oil | date,cushing_kb,us_kb | At least 315 consecutive Fridays. EIA Cushing and US commercial stocks excluding SPR in thousands of barrels. |
| Stock ranges and allocation | month,symbol,return_pct,vol_pct | 7 to 40 names with the same 27 to 240 completed YYYY-MM months. Supply simple adjusted returns and annualized daily log-return RMS in percent. Enter 5 for 5%. |
| Bitcoin | date,rv,dvol | At least 397 consecutive completed UTC days. Realized volatility and closing DVOL in annualized percent. |

Earnings uses filings available before the target period ended. The next report means the next qualifying 10-Q. Fourth quarters are generally absent. Prior reports can reflect different share counts after splits. Oil uses observation dates. Actual publication occurs later, so the Friday estimate has less than a full week's lead time. Equity weights assume information and execution at month-end, with no execution delay. The Bitcoin model needs both readings after the UTC day closes.

## Tests on additional companies

The [model snapshot](https://github.com/robro19/quant-projects/commit/f868038d8be4088a381445666261e09255cd5c44) contains the comparison rules and normalized inputs before scoring. These tests extend the set of companies. Calendar dates overlap earlier research, and selecting companies with complete histories introduces survivorship bias. They cannot establish live performance.

| Test | Baseline | Alternative | Third model |
|---|---:|---:|---:|
| 103 quarterly EPS forecasts, 2020 to 2026, mean absolute error | Last $0.662 | 70/30 blend $0.631 | Adaptive blend $0.645 |
| 700 company months, Jan 2024 to Nov 2026, 90% interval score | Gaussian 33.97 | Adaptive 34.84 | Blended 33.64 |
| Same 35 months, annualized volatility after costs | Equal 15.39% | 30% cap 13.43% | 15% cap 14.04% |

Lower is better for these metrics. The earnings blend uses 70% last EPS and 30% median of the last three. The adaptive version weights the last EPS and the blend by recent error. Its extra complexity did not improve the result. No satellite readings enter this test.

The stock blend uses 35% Gaussian and 65% adaptive endpoints. It covered 633 of 700 observations. The interval score adds 20 times the distance outside the range to its width. The advantage over Gaussian remains uncertain, with a 95% interval of -0.82 to +1.34 score points. Allocation uses 20% diagonal shrinkage over 24 months. Costs start at 10 basis points per dollar bought or sold, including entry and rebalancing after drift. The tighter cap limited exposure but increased measured volatility in this sample.

[Saved scores](desk_scores.json) include yearly results. Each ci entry compares baseline or alternative minus the third model using 2,000 paired circular block draws, with three consecutive calendar quarters for earnings and three consecutive months for equities. Companies in each period stay together. The desk itself displays all earlier eligible forecasts for the chosen company or portfolio.

## Historical checks on existing series

New rolling ranges use the ceil(0.90 × (n + 1)) ranked absolute error from the previous n settled forecasts. Inventory uses 104 weekly changes. Bitcoin uses 180 daily log volatility errors. Before that history exists the desk shows only point estimates.

| Study | Replay window | Observations | Coverage in model order |
|---|---|---:|---|
| Cushing change | Apr 2012 to Dec 2026 | 768 | No change 91.15%, drift 90.36%, ridge 89.45%, clipped ridge 89.84% |
| Bitcoin volatility | Jul 2024 to Dec 2026 | 879 | Prior day 90.10%, HAR 89.99%, HAR with DVOL 89.87%, weekend HAR 89.99%, split weekend 90.10% |

These histories were reused. Volatility regimes shift, so future coverage can differ. Coverage alone cannot distinguish a sharp forecast from an excessively broad range.

## Reproduction

Use the existing Python environment, Node.js 22 or later and Playwright Chromium. Run from fieldlab.

```sh
python desk_build.py
python desk_verify.py
python desk_check.py
python check_release.py --browser
```

The first three commands build the desk, compare saved results and independent calculations, then exercise all five views offline at 1280 and 390 pixels. The last command separately rebuilds the original report. To regenerate scores after a deliberate model change, run python desk_verify.py --write and review the diff.

The [normalizer](desk_sources.py) takes a source directory and an empty output directory. Save [SEC Companyfacts](https://data.sec.gov/api/xbrl/companyfacts/CIK0000026172.json) responses under each ten-digit CIK and [Stock Analysis daily histories](https://stockanalysis.com/api/symbol/s/LMT/history?range=5Y) under each ticker, without extensions. Source windows change. Use the included [filings](data/desk/firms.csv) and [monthly panel](data/desk/stocks.csv) for the frozen run. The panel discards both boundary months and uses adjusted closes for 20 names. The SEC extract contains 249 quarterly observations from CMI, KMT, MLI, MTW and SNA through the December 24, 2026 cutoff. Oil and Bitcoin reuse the [challenge](CHALLENGE.md) and [validation](VALIDATION.md) inputs.
