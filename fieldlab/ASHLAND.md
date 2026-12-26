# Transfer to Ashland and shorter oil histories

## Plan before scoring

Apply the [Redcar detector](FURNACE.md) without refitting at the Ashland Works blast furnace stoves stack in Kentucky. Use the [reported stack coordinates](https://downloads.regulations.gov/EPA-HQ-OAR-2002-0083-0711/content.pdf#page=8) of 38.500128 N, 82.672161 W. [AK Steel's 2017 annual filing](https://www.sec.gov/Archives/edgar/data/918160/000091816018000065/form10-k2017.htm) identifies December 2015 as the idling month. Label April 2013 through November 2015 operating and January 2016 through December 2017 idle. Drop December 2015. Preserve the Redcar cloud, grid, contrast, threshold and trailing window rules. Report both class counts and balanced accuracy. This is one additional historical event.

For Cushing at one and four weeks compare no change, the 260-week stock model and an equal average of 52, 104 and 260-week stock predictions. Standardize separately in each window. Scale the ridge penalty with sample size to keep the per-observation penalty constant. Retain the [settled target cutoff](BASIS.md), 625 dates and three historical periods. Primary metric is mean absolute change error. This is exploratory reuse of the same history.

## What transferred

[Recorded design](https://github.com/robro19/quant-projects/commit/80d8599031a7b7abf8b11cf3850a2a53857e44e5) · [Thermal grids](data/ashland.json) · [Results](furnace.json)

Of 107 candidates, 67 passed local visibility checks. The last usable operating image was November 26, 2015. The first idle image on February 5, 2016 was misclassified. March 8 was the first correct idle call. Later false operating calls continued through October 2017. The plot marks the beginning of the excluded month because the label has monthly precision.

| Fixed rule | Correct operating | Correct idle | Balanced accuracy |
| --- | ---: | ---: | ---: |
| Centre | 38/39 | 16/28 | 77.3% |
| Hottest three | 38/39 | 15/28 | 75.5% |
| Rolling median | 39/39 | 15/28 | 76.8% |

The Redcar result did not generalize. At Ashland the rolling rule had the best operating recall and lower balanced accuracy than the centre cell. The phase records describe one shutdown and cannot identify the equipment active during an overpass.

### Exploratory local adjustment

Use the slider below the fixed results. Half the median raw contrast of 24 scenes before 2015 is 3.43 °C. At that threshold, the rolling rule matched 15/15 operating and 19/28 idle images from 2015 onward, or 83.9% balanced accuracy versus 76.8% on the same dates with 2 °C. The 10th percentile of those early raw readings gave nearly the same threshold and the same counts. Both choices were explored after viewing the misses. They need another site test. The slider lets you see the tradeoff. It leaves the original predictions and export unchanged.

## Inventory results

Each value is mean absolute error in millions of barrels across 625 target weeks. A lower value is better. The second trial added an expanding window after the shorter histories had been scored. It used the same penalty per observation, starting at the first eligible 2005 origin.

| Horizon | No change | Five years | Three windows | Expanding |
| --- | ---: | ---: | ---: | ---: |
| One week | 1.0950 | 0.8834 | 0.9077 | 0.9007 |
| Four weeks | 3.2769 | 2.8764 | 3.1449 | 2.8762 |

Shorter windows hurt in every period. The four-week expanding estimate differed from five years by less than 0.001 million barrels in average error, with a paired interval spanning zero. Keep five years. The comparisons reuse revised EIA histories. They measure aggregate stocks and cannot establish tank-level accuracy.

Each Cushing comparison shows a nominal 90% range for the selected model. Take the upper empirical 90th percentile of the last 104 absolute errors whose target dates have passed by the forecast origin. Add and subtract that width from the point estimate. Five-year coverage was 462/521 at one week and 462/518 at four weeks. The first 104 or 107 rows have no range. Serial dependence and overlapping targets mean these are historical coverage rates without a guarantee for future dates.

## Inspect poor periods

Choose a plotted model and a score year, then use the button below the historical chart. The jump searches the displayed period, with ties resolved by earliest date. The summaries use the rounded chart data.

- **North America intervals.** In August 1998 all three ranges missed every portfolio. The rolling display averages up to 12 displayed monthly coverage rates. The target is 90%.
- **North America rebalancing.** Minimum variance fell 50.54% from its previous peak in February 2009. Gradual trading fell 50.73%. Peak wealth includes earlier years even if the chart is filtered.
- **Binance TRY calendar.** The split model missed August 5, 2024 by 140.01 annualized volatility points. Compare its 30-observation average error with the signed bias. Positive bias means overprediction.
- **Cushing.** The 13-observation summary ends at the selected target. It describes errors after outcomes arrived. Range construction separately enforces the forecast cutoff.

## Reproduce

From fieldlab run the following with the bundled data.

```sh
python furnace.py > furnace.json
python basis.py > basis.json
python run.py
python check_release.py --browser
python launch_check.py
```

For a fresh satellite extraction, save the [catalogue](https://planetarycomputer.microsoft.com/api/stac/v1/search?collections=landsat-c2-l2&bbox=-82.6722,38.5001,-82.6721,38.5002&datetime=2013-04-01/2017-12-31&limit=1000) as 2013 in a separate temporary folder. Follow the [access instructions](GRANITE.md) and run `python redcar_source.py "$raw" data/ashland.json --ashland`. See [BASIS.md](BASIS.md) for the inventory and price histories.
