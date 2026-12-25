# Does factory heat help once steel prices are known?

The Gary Works comparison adds a fourth steel site and a new operating-margin target. Open **Factory heat → Compare models** in the offline dashboard. Select **Gary Works · EPS** or **Gary Works · Operating margin**. The chart selector switches the plotted regression. The benchmark selector changes the comparison interval.

![Gary Works comparison](works.png)

## Results

The [model definitions](https://github.com/robro19/quant-projects/commit/b1424cdd3c28d14fe700d6332b378d06d9df787d) were committed before scoring. The [input snapshot](data/gary.json) includes 34 company reports, 62 Landsat scenes and monthly commodity prices. Of those scenes, 52 passed both local masks, covering 29 reported periods. Both targets use the same 15 historical test reports from March 2020 through March 2025. These reports include U.S. Steel EPS observations that appeared in an earlier study. The site, price controls and operating-margin comparison are new.

| Mean absolute error | Last filing | History and prices | Add heat | Error reduction from heat, 95% block interval |
|---|---:|---:|---:|---:|
| Diluted EPS, USD | 1.323 | 1.158 | 1.138 | −0.036 to 0.091 |
| Operating margin, percentage points | 8.485 | 6.573 | 6.631 | −0.223 to 0.096 |

Heat reduced mean EPS error by about two cents. It improved EPS in only two of six calendar years and increased the margin error. Both paired intervals contain zero. The sample is too small to establish a dependable gain. No previously issued forecasts were changed. See [mill.json](mill.json) for the forecast and outcome at every date.

## Method

1. Match the first standalone 10-Q diluted EPS, revenue and operating income facts for the same reporting period and accession. Operating margin equals 100 times operating income divided by revenue. The company aggregates other operations. One plant cannot isolate its performance.
2. Select at most two Tier 1 Landsat 8 or 9 L2SP scenes per January to September quarter with less than 35% scene cloud cover. Rank by cloud cover, then ID. Use the [Gary Works coordinate](https://www.gem.wiki/U.S._Steel_Gary_Works) at 41.620799 N, 87.348266 W. Measure the site and a reference 58 grid cells south with 15-pixel radius circles. Require 426 of 709 pixels with positive DN and bits 0 to 5 clear in QA_PIXEL in each zone.
3. Convert the difference in median thermal DN to degrees using 0.00341802. Take the quarterly median, subtract the prior median for that calendar quarter and clip at ±10 degrees. Acquisition time is a proxy for availability. Reprocessed imagery and selecting the clearest scene retrospectively may overstate operational availability.
4. Forecast the change from the previous filing. Both regressions use the last outcome, its deviation from a three-report median, the log change in steel product prices and the difference between log steel and scrap price changes. Use monthly indices two months before each period end, from the latest downloaded vintage. This leaves a publication lag but cannot remove revisions.
5. Fit expanding ridge regressions with penalty 12 on at least six matched prior observations. Require filing dates strictly earlier than each target quarter end. Only the last specification includes heat. Use 2,000 paired circular bootstrap samples of three observed quarters apiece. The estimates are exploratory.

## Rebuild

Run `python mill_test.py` from fieldlab to reproduce both scores offline. The main [release check](check_release.py) also rebuilds them and compares the dashboard.

For a fresh extraction, use Python with pyproj, Pillow, NumPy and curl. Keep the working folder outside the repository. The optional script below obtains a temporary public data token. Do not publish it.

```sh
set -eu
raw=$(mktemp -d)
curl -fsSL 'https://planetarycomputer.microsoft.com/api/stac/v1/search?collections=landsat-c2-l2&bbox=-87.3484,41.6207,-87.3481,41.6209&datetime=2013-04-01/2025-03-31&limit=1000' > "$raw/gary"
curl -fsSL 'https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2' > "$raw/access.json"
python gary.py "$raw"
rm "$raw/access.json"
curl -fsSL "https://fred.stlouisfed.org/graph/fredgraph.csv?id=WPU1017" > "$raw/WPU1017"
curl -fsSL "https://fred.stlouisfed.org/graph/fredgraph.csv?id=WPU1012" > "$raw/WPU1012"
curl -fsSL -A "${SEC_USER_AGENT:?Set SEC_USER_AGENT to your name and contact email}" 'https://data.sec.gov/api/xbrl/companyfacts/CIK0001163302.json' > "$raw/0001163302"
python mill_source.py "$raw" "$raw/snapshot.json"
```

The catalog in the saved run covered the full 2015 to March 2025 selection window on its first page. Verify coverage if a catalog refresh changes the search. The reader supports only the tiled 16-bit, deflate-compressed TIFF format used here. [SEC filings](https://data.sec.gov/api/xbrl/companyfacts/CIK0001163302.json), [steel mill products](https://fred.stlouisfed.org/series/WPU1017) and [iron and steel scrap](https://fred.stlouisfed.org/series/WPU1012) may be revised. Compare a fresh extraction to the snapshot before drawing conclusions.
