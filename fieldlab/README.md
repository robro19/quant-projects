# Field Lab

Five quantitative research projects inspired by [Dylan’s reel](https://www.instagram.com/reel/DhQDf9VtuZl/). Open **report.html** after downloading the repository to explore the saved run offline. Switch studies, scrub through observations, replay the volatility shock or export a study as JSON. No API keys, brokerage connections or network requests are needed.

## Reproduce the report

Use Python 3.11 or 3.12 from the fieldlab directory. An isolated environment is recommended.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python run.py --out local.html
python run.py --spot 150 --drift 0.05 --vol 0.35 --days 126 --count 100000 --seed 42 --out stress.html
```

The checked-in report used Python 3.12, NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0 and Matplotlib 3.10.8. Running without --out replaces report.html. Keep reports generated from private inputs outside version control. JSON exports contain the displayed study data.

| Study | Default observations | What the run found |
| --- | --- | --- |
| [Factory heat](factory.py) | 36 synthetic quarters | Holdout MAE of 2.29 percentage points vs 2.81 for the prior mean |
| [Oil storage](tanks.py) | 52 synthetic tank images | Holdout MAE of 1.76 points vs 1.89 for the prior mean |
| [Stock paths](paths.py) | 100,000 simulated years | Mean terminal price 107.17 vs theoretical 107.25. About 30.44% of paths touched 80 or below at a daily close |
| [Stock clustering](clusters.py) | Seven stocks, 2015–2021 | Annualized volatility was 25.23% vs 21.22% for equal weighting over 25 holdout months |
| [BTC options](crash.py) | Three reported skew checkpoints and a separate simulated IV shock | In the scenario, 30-day and 90-day IV peaked one and two observations after 7-day IV |

The synthetic experiments demonstrate the measurement and evaluation pipeline. Their outcomes were generated with a relationship to the inputs. They cannot establish that the signals predict real earnings or oil returns.

## Supply observations

Use UTF-8 CSV files in ascending order with unique, consistently formatted ISO dates or UTC timestamps. Align each row to the time the signal was available. The reader checks ordering lexically. Standardize time zones before import. Use equal intervals for annualization and lag interpretation. Each option replaces only its own study.

```sh
python run.py --factory heat.csv --oil storage.csv --returns returns.csv --periods 252 --groups 3 --btc iv.csv --out local.html
```

| Option | Header | Definition |
| --- | --- | --- |
| --factory | date,heat_c,surprise_pp | Plant minus control temperature in °C and earnings surprise in percentage points relative to a frozen consensus |
| --oil | date,fill_pct,next_return_pct | Fill from 0 to 100 and subsequent simple percentage price change |
| --returns | date,AAPL,MSFT,IBM,XRX | Replace names with your symbols. Use decimal returns, at least 12 rows and two assets. Supply 12 periods for monthly or 252 for trading days |
| --btc | date,iv7,iv30,iv90 | At least three synchronized ATM implied volatility observations in annual percentage points. Enter 60 for 60% |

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

Both studies use [expanding least squares](signals.py) after eight training rows, with a historical mean benchmark. Use at least nine rows. Each prior outcome must be known before the next observation. These models assume non-overlapping horizons and don't infer release delays.

### 03 · Stock simulation

The geometric Brownian motion update uses log drift (annual drift minus half variance) divided by 252 and a Gaussian shock scaled by annual volatility divided by the square root of 252. The simulation keeps current prices and running minima in memory and records up to 65 checkpoints. Percentile curves are cross-sectional at each checkpoint. They don't represent individual paths. This model excludes jumps and changes in volatility. Drift is an assumption, not a fitted forecast.

### 04 · Equity clustering

The default uses [Matplotlib’s Stocks.csv](https://github.com/matplotlib/matplotlib/blob/v3.10.8/lib/matplotlib/mpl-data/sample_data/Stocks.csv), attributed there to Yahoo Finance. It takes 84 monthly prices per stock and computes 83 returns. The first 58 estimate correlations, average-linkage groups using distance sqrt((1 − correlation)/2), and within-group inverse volatility weights. The remaining 25 compare two portfolios rebalanced each month without charges. Concentration in a small cluster can outweigh diversification benefits. The stock selection is retrospective and excludes delistings.

### 05 · Bitcoin options

Use **Next checkpoint** for three observations of weekly put premium around August 5, 2024 from [Imran Lakha’s August 7 market review](https://insights.deribit.com/industry/crypto-rocked-by-volatility-surge/). The final bar uses 7.5 as the midpoint of the reported 7–8 range. This is a coarse historical replay.

The separate replay slider shows a stylized ATM term structure. Import a historical options surface with --btc to replace the scenario. Use constant maturities and a common mark time. The spread is 7-day minus 90-day IV, and peak lags are relative to the first maximum in 7-day IV. A positive spread counts as an inversion. Peak detection uses the full event window and is retrospective. Neither chart establishes a causal transmission mechanism.
