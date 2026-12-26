# Detecting a shutdown with only operating years for training

## Plan recorded before scoring

Port Talbot, Wales. Select the lowest-cloud Tier 1 Landsat 8/9 L2SP scene per month from April 2013 to November 2026 with scene cloud cover below 50%. Use the existing 21 by 21 thermal grid and 70% local clearance rule. Use only 2013–19 images to select the nine cells with the highest median temperature relative to each image's 75th percentile. Require 75% training availability per cell and at least six visible selected cells in a scored scene. Use the median selected contrast. Standardize against its training median and 1.4826 times median absolute deviation, floored at 1 °C. Flag cooling at 1.5 standard deviations below baseline. Compare always operating, a single reading and a two-reading confirmation requiring consecutive cold readings at most 90 days apart. No imputation across gaps. Score all eligible readings from January 2020 through September 2024 as operating and October 2024 onward as idle. Count false alarms, missed idle readings and days to the first post-closure flag. The operating era can include partial outages.

## Crude inventory plan

For all five US petroleum regions, compare no change and the existing 260-week inventory ridge with an expanded ridge adding regional crude imports and refinery input. For each flow use last week, last week minus four-week mean and four-week minus thirteen-week mean. Keep the existing penalty and training standardization. Score January 2000 through 2014 separately from 2015 through December 18, 2026. The older window precedes the previous regional test. Later dates have been examined before. Use weekly changes in million barrels and mean absolute error. Compare the two ridges with paired eight-week block resampling. Report every region. Weekly records are indexed by measurement date. This is a one-release-ahead reconstruction on revised data.

## What happened

[Pre-scoring commit](https://github.com/robro19/quant-projects/commit/cc13a102f81e73f81ab4fff6ac653477c6a02a57) · [Observations and scores](watch.json) · [Seasonal follow-up](SEASON.md)

In [report.html](report.html) open **Factory heat → Compare models → Port Talbot shutdown**. Select **First image after closure**. The graph plots heat contrast by acquisition date. The orange marks fall below or on the threshold. The map uses the scene median for colour, while the detector subtracts the 75th percentile to reduce the influence of cold background areas.

The [plant location](https://www.gem.wiki/Port_Talbot_steel_plant) is a map centre, without surveyed furnace locations. [Tata Steel](https://www.tatasteeluk.com/corporate/news/looking-to-a-green-future-as-port-talbot-safely-closes-%E2%80%98heavy-end%E2%80%99) reported the final iron tap on September 30, 2024. This gives a known historical boundary. The test cannot establish equipment status at the precise overpass time or separate ongoing operations nearby.

Of 123 monthly selections, 31 training images and 44 test images passed the visibility rules. The median operating contrast was 7.39 °C. The cold threshold was 5.60 °C.

| Rule | False alarms in 29 operating images | Idle images recognized out of 15 | First post-closure flag | Balanced accuracy |
|---|---:|---:|---|---:|
| Always operating | 0 | 0 | None | 50.0% |
| Single observation | 5 | 10 | Oct 17, 2024, day 17 | 74.7% |
| Two cold observations | 0 | 6 | Nov 26, 2024, day 57 | 70.0% |

The second rule detected more idle images. Confirmation reduced false alarms but missed nine idle images. These delays use acquisition dates and retrospective cloud selection. An operational system would also have to wait for image publication. The 44 images span one closure and are correlated. No earnings or production estimate follows from this test.

## Weekly oil results

The 7,035 region-week observations cover 1,407 calendar weeks. MAE is in million barrels. The final column is the 95% paired block interval for the stock model's MAE minus the expanded model's MAE. Positive values favour including flows. The early period runs from 2000 to 2014 and the recent period runs from 2015 to December 2026.

| Region | Period | No change | Stock ridge | With flows | Interval |
|---|---|---:|---:|---:|---:|
| East Coast | Early | 0.8392 | 0.7490 | 0.7424 | −0.0051 to 0.0186 |
| East Coast | Recent | 0.6580 | 0.6290 | 0.6336 | −0.0152 to 0.0049 |
| Midwest | Early | 1.0271 | 0.9980 | 1.0045 | −0.0175 to 0.0043 |
| Midwest | Recent | 1.4856 | 1.3144 | 1.3020 | −0.0119 to 0.0370 |
| Gulf Coast | Early | 2.5098 | 2.4191 | 2.3948 | −0.0079 to 0.0576 |
| Gulf Coast | Recent | 3.5147 | 3.3886 | 3.2733 | −0.0025 to 0.2350 |
| Rocky Mountain | Early | 0.2384 | 0.2394 | 0.2370 | −0.0019 to 0.0069 |
| Rocky Mountain | Recent | 0.3445 | 0.3330 | 0.3328 | −0.0060 to 0.0066 |
| West Coast | Early | 1.2447 | 1.2024 | 1.1993 | −0.0203 to 0.0265 |
| West Coast | Recent | 1.1484 | 1.0980 | 1.0851 | −0.0117 to 0.0357 |

The added rates lowered errors in eight comparisons. Every interval crossed zero, so retain the existing reference. No test here validates tank geometry. Rates are in thousands of barrels per day and inventories in thousands of barrels. The first common flow week is September 11, 1992. Both fits preserve the seasonal clock of the original stock sample. Short histories now wait until 260 prior examples exist.

## Rebuild

Use the saved inputs from fieldlab with `python watch.py > watch.json`, then `python run.py`. Run `python check_release.py --browser` for a clean replay. See [desk instructions](DESK.md) for the separate interactive forecasts.

For a data refresh, install pyproj and xlrd. Use the [Landsat catalog and token instructions](GRANITE.md) with bbox `-3.7831,51.5773,-3.7829,51.5774`, dates 2013-04-01/2019-12-31 and 2020-01-01/2026-11-30 saved as 2013 and 2020 in a private temporary directory. Use the same directory for both extractions. Remove access.json after use. For regions 1 through 5 save EIA [commercial imports](https://www.eia.gov/dnav/pet/hist_xls/WCEIMP12w.xls) and [refiner inputs](https://www.eia.gov/dnav/pet/hist_xls/WCRRIP12w.xls) as `WCEIMP{i}2` and `WCRRIP{i}2`, replacing the placeholder with the region number.

```sh
python wales_source.py "$raw" data/wales.json
python wales_source.py "$raw" data/wales_extra.json data/wales.json
python flows_source.py "$raw" data/flows.json
```
