# Field Lab

[Run all five studies](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#factory) · [Try the forecast desk](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/desk.html#btc) · [See examples on GitHub](../examples/README.md)

The browser links use GitHack to serve a fixed version of these files. Select **Open the page** if prompted.

### New model comparisons

[Ashland furnace](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#ashland) opens on a missed shutdown reading. The unchanged Redcar rule caught 15 of 28 idle images. Try the local threshold slider to see how much the result depends on calibration. [Test design and limitations](ASHLAND.md)

[Compare inventory histories](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#history) and [try an expanding window](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#expanding). Select **Largest miss** to inspect May 2020. The new 90% ranges use only errors available at each forecast origin. Use the same chart controls below for low coverage, portfolio drawdowns and volatility misses.

[Redcar furnace](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#redcar) matched all 37 usable images. A 231-day gap around one shutdown limits what we can infer about detection speed. [The four-week Cushing replay](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#four-week) shows why the inventory-only model beat the price spread alternative over 625 overlapping targets. [Clipping large changes](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#cushing) also raised one-week error.

Compare [stock ranges](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#intervals), [gradual rebalancing](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#rebalance) and [Saturday versus Sunday volatility](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#calendar). See [the test design and results](FURNACE.md) and [oil forecast timing](BASIS.md).

**[Port Talbot shutdown and five regional crude tests](WATCH.md)** · A detector trained entirely before the closure flagged cooling after 17 days. [Other overpasses](SEASON.md) show why the delay can be much longer. Open [report.html](report.html) locally and choose **Factory heat → Compare models → Port Talbot shutdown**. The [forecast desk](desk.html) now runs weekend volatility, zero-drift and midpoint ranges, and time-weighted allocations.

**[Michigan mill and Bitcoin weekend forecasts](LOCAL.md)** · On a second site, the Illinois model missed every operating image. A locally trained model matched 22 of 23 images in a separate test. Open [report.html](report.html) locally and choose **Factory heat → Compare models → Zug Island transfer** or **Michigan calibration**. [International comparisons](CROSS.md) include Europe, Japan, two distillate regions and two Bitcoin currencies. The [December 27 forecast](dec27.json) is pending.

[Additional satellite and market tests](REVISIT.md) · On 103 other Granite City images, using earlier heat readings raised correct classifications from 71 to 85. Download [report.html](report.html) and choose **Factory heat → Compare models → Additional overpasses** to inspect the 18 errors. The same report includes six comparisons on gasoline inventories, Vanguard ETFs and Bitcoin pairs.

**[Granite City thermal map and seven financial comparisons](GRANITE.md)** · Download [report.html](report.html) and open **Factory heat → Compare models → Granite City activity**. The classifier matched 48 of 57 later monthly operating labels at one site. The [separate earnings study](OHIO.md) measures financial forecast error.

![Granite City monthly thermal inspector](granite.png)

**[Download the forecast desk](desk.html)** to generate new estimates for all five studies. Open the downloaded HTML file locally, import a CSV or replay a past forecast before revealing the outcome. [Instructions, results and limitations](DESK.md)

[New early forecasts and sector limits](LEAD.md) includes a December 25 Metallus forecast awaiting an annual filing. In the desk, choose **Allocation → Data files → Load 40 stocks** to compare volatility, concentration and trading costs across five sectors.

![Stock range replay and model comparison](desk.png)

Five quantitative research projects inspired by [Dylan’s reel](https://www.instagram.com/reel/DhQDf9VtuZl/). Open **report.html** after downloading the repository to explore the saved run offline. Switch studies, scrub through observations, replay the volatility shock or export a study as JSON. No API keys, brokerage connections or network requests are needed.

![Desktop preview of the earnings analysis](preview.png)

## Use your own outcome files

Open **Load actual results** to score the December batch from local SEC, FRED or daily stock files. The report handles all five studies in your browser without Python. See [accepted formats and timing](FORECASTS.md#load-files-in-the-dashboard). Use **Forecasts** to compare models, check error ranges, review concentration and export data.

## Dated forecasts

[December 25 forecast archive](FORECASTS.md) covers all five studies. Open **Forecasts** in each tab to inspect the three models and download CSV. Results stay pending until actual filings and price observations arrive. [Scoring instructions](FORECASTS.md#score-outcomes-when-available) explain how to generate a separate report.

## Out-of-sample results

[Ohio steel mills and four additional studies](OHIO.md) tests the contribution of heat at two Metallus sites, Gulf Coast inventories, 40 healthcare and utility stocks, and Gemini volatility. Open **Compare models** in the downloaded report. The Metallus chart includes per-quarter temperature differences and a timing check.

[Gary Works](GARY.md) adds 62 satellite scenes and tests EPS and operating margin against matched regressions using steel prices. The data do not show a reliable gain from adding heat.

[Five additional model comparisons](CHALLENGE.md) cover local Cushing inventories, steel sales, earlier industry returns and new Bitcoin observations. Use **Compare models** to switch studies, choose a year and inspect dated predictions.

[Five new historical comparisons](TRANSFER.md) include 10,336 scored rows. Open **Compare models** in any study to switch years and benchmarks. The new tests use other markets and companies. Each study explains the limits of the comparison.


[Seven additional stress tests](REPLICATION.md) cover three steel producers, 24 new stocks, two earlier oil periods and Bitcoin in 2022. Each tab includes dated results and comparisons against two benchmarks. [Replay the stock tests from adjusted daily CSVs](REPLICATION.md#daily-csv-replay).

[Read the nine forward tests](VALIDATION.md) or open the validation section of each tab. The original examples below cover older windows. Each tab now has a dated comparison of models on later observations, including the ones that lost to simpler benchmarks.

- Bitcoin volatility error fell from 16.06 to 12.70 points over 669 days.
- The lower-risk allocation measured 19.38% annualized volatility after costs versus 24.48% for equal weighting over 35 months.
- The stock-return challenger lost to the original GBM median. Oil direction and earnings evidence remain limited.

## Original historical examples

| Study | Inputs | Result |
| --- | --- | --- |
| [Factory heat](factory.py) | 38 usable Landsat scenes and 13 quarterly EPS observations | Seven holdouts. Mean absolute error of $0.99 vs $1.08 per share for the expanding mean |
| [Oil storage](tanks.py) | Two tank roofs in a USDA orthophoto, plus a separate national inventory series | 80 forecast errors. MAE of 8.35 vs 8.37 percentage points for the historical mean |
| [Stock paths](paths.py) | 60 monthly MSFT returns ending December 2020 | Across 100,000 simulations the median was $295.30. The December 2021 adjusted close was $334.85 |
| [Equity clusters](clusters.py) | Seven stocks from 2005 to 2021 | Annualized holdout volatility of 20.58% vs 19.70% for equal weighting. The rolling model also had higher risk |
| [Bitcoin options](datasets.py) | Hourly Deribit DVOL and BTC perpetual closes | The peak hourly DVOL close of 77.37 preceded the lowest hourly perpetual close by six hours |

Check [data provenance and timing](data/README.md) before interpreting these results. They are retrospective. No study demonstrates a profitable trading rule. The default path study simulates future prices using historical calibration. The other four dashboards use recorded observations.

## Reproduce the report

Use Python 3.11 or 3.12 from the fieldlab directory. An isolated environment is recommended.

```sh
python -m pip install -r requirements.txt
python validate.py
python replication.py
python early_oil.py
python transfer.py
python -m unittest -v
python run.py --out local.html
python run.py --spot 150 --drift 0.05 --vol 0.35 --days 126 --count 100000 --seed 42 --out stress.html
```

The checked-in report used Python 3.12, NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0 and Matplotlib 3.10.8. Running without --out replaces report.html. Keep reports generated from private inputs outside version control. JSON exports contain the displayed study data.

### Optional browser verification

Install Playwright separately and run the acceptance test against the default report. To use a locally installed Chromium executable, set CHROMIUM_PATH to its absolute path.

```sh
python -m pip install playwright
python -m playwright install chromium
python browser_check.py
```

## Supply observations

Use UTF-8 CSV files in ascending order with unique, consistently formatted ISO dates or UTC timestamps. Align each row to the time the signal was available. The reader parses ISO timestamps before checking chronological order. Standardize time zones before import. Use equal intervals for annualization and lag interpretation. Each option replaces only its own study. Use unsuffixed UTC timestamps or a zero offset.

```sh
python run.py --factory heat.csv --oil storage.csv --returns returns.csv --periods 252 --groups 3 --btc iv.csv --out local.html
```

| Option | Header | Definition |
| --- | --- | --- |
| --factory | date,heat_c,surprise_pp | Plant minus control temperature in °C and earnings surprise in percentage points relative to a frozen consensus |
| --oil | date,fill_pct,next_return_pct | Fill from 0 to 100 and subsequent simple percentage price change |
| --returns | date,AAPL,MSFT,IBM,XRX | Replace names with your symbols. Use decimal returns, at least 12 rows and two assets. Supply 12 periods for monthly or 252 for trading days |
| --btc | date,iv7,iv30,iv90 | At least three synchronized ATM implied volatility observations in annual percentage points. Enter 60 for 60% |
| --prices | date,adjusted_close | At least 73 consecutive, positive monthly adjusted closes. This overrides the stock selection |
| --event | hour_utc,dvol_close,perp_close | Consecutive hourly UTC bar starts. Use this instead of --btc for index-level replay |

### 01 · Factory activity

Prepare aligned single-band crops of Landsat 8 or 9 Collection 2 Level-2 ST_B10, QA_PIXEL and a zone mask. Label factory pixels 1, matched control pixels 2 and background 0. Each crop must have the same grid and projection. Verify georeferencing before cropping. The loader checks shapes only. Use relative paths in a trusted local manifest.

```csv
date,thermal,qa,zones,surprise_pp
2024-03-28,plant.tif,quality.tif,zones.png,1.8
```

```sh
python extract.py plant_manifest.csv > heat.csv
python run.py --factory heat.csv --out earnings.html
```

The extractor skips zero thermal values and QA bits 0–5 (fill, dilated cloud, cirrus, cloud, shadow and snow). Each zone needs at least three clear pixels and 60% coverage. It applies [USGS scaling](https://www.usgs.gov/faqs/how-do-i-use-a-scale-factor-landsat-level-2-science-products) and subtracts median control temperature. Use one pre-release observation per earnings event. Repeating the same surprise across several acquisition dates leaks labels. Weather, emissivity and plant mix can dominate the result.

### 02 · Floating-roof oil tanks

Select a circular, near-nadir crop with a visible inner shadow. Mark the inner rim centre and radius in pixels. Provide the image scale in metres per pixel, usable height in metres, solar elevation in degrees and direction toward the sun clockwise from image up. Threshold is the grayscale cutoff on a 0–255 scale.

```csv
date,image,cx,cy,radius,metres_px,height,elevation,bearing,threshold,next_return_pct
2024-01-01,tank.png,100,100,80,0.35,20,45,180,90,-1.2
```

```sh
python extract.py tank_manifest.csv > storage.csv
python run.py --oil storage.csv --out storage.html
```

The estimator traces 15 parallel lines, requiring three consecutive bright pixels and at least ten usable lines. It reports the median width and median absolute deviation in fill fraction to standard error. Estimated empty height equals shadow length times the tangent of solar elevation. Inspect lighting, scale, roof offsets and occlusions manually. This geometry assumes a vertical cylinder and a roof that moves with the product. It does not apply to fixed roofs. One tank cannot represent national inventory.

For imported observations, both studies use [expanding least squares](signals.py) after eight training rows, with a historical mean benchmark. Use at least nine rows. Each prior outcome must be known before the next observation. These models assume non-overlapping horizons and don't infer release delays.

### 03 · Stock simulation

The geometric Brownian motion update uses log drift (annual drift minus half variance) divided by 252 and a Gaussian shock scaled by annual volatility divided by the square root of 252. The simulation keeps current prices and running minima in memory and records up to 65 checkpoints. Percentile curves are cross-sectional at each checkpoint. They don't represent individual paths. This model excludes jumps and changes in volatility. Drift is an assumption, not a fitted forecast.

For a historical calibration, use `python run.py --symbol AAPL --out apple.html` or supply --prices. The final 12 returns are withheld. The preceding 60 log returns determine annual volatility and drift. A second estimate resamples monthly log returns with replacement. The annual coverage check walks backwards in 12-month steps with a new five-year fit for each window. Manual --spot, --vol, --days or --drift selects a scenario instead. Unspecified scenario values default to 100, 25%, 252 and 7%, respectively.

### 04 · Equity clustering

The default uses [Matplotlib’s Stocks.csv](https://github.com/matplotlib/matplotlib/blob/v3.10.8/lib/matplotlib/mpl-data/sample_data/Stocks.csv). The first 142 of 203 monthly returns estimate correlations, average-linkage groups using distance sqrt((1 − correlation)/2), and within-group inverse volatility weights. The last 61 compare two constant-weight portfolios without costs.

A second test fits each portfolio using at most five prior years, then measures the next period. Both start in cash. The fee is 10 basis points per dollar bought or sold, calculated on pre-fee equity, including the initial allocation. The model carries drifted weights forward before rebalancing. Change --fee or --groups to test sensitivity. Concentration in a small cluster can outweigh diversification benefits. Selection is retrospective and excludes delistings.

### 05 · Bitcoin options

The default replay uses the hourly closing level of Deribit’s 30-day options volatility index and a trailing realized comparison. Use the slider or point at the chart to inspect a bar. The small price chart and headline statistics show the entire window. **Next checkpoint** displays three weekly put-premium observations from [Imran Lakha’s August 7 market review](https://insights.deribit.com/industry/crypto-rocked-by-volatility-surge/). The final bar uses 7.5 as the midpoint of 7–8.

Download another 2–30 completed UTC days with curl installed. The downloader rejects missing bars and existing output files.

```sh
python fetch_event.py 2024-08-01 2024-08-09 august.csv
python run.py --event august.csv --out august.html
```

For term structure, supply --btc with synchronized constant-maturity ATM quotes. The spread is 7-day minus 90-day IV. Peak lags are relative to the first maximum in 7-day IV. One inversion is counted per positive-spread observation. Peak timing is retrospective. The default DVOL series alone cannot measure transmission across expiries.
