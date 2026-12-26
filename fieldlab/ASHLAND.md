# Transfer to Ashland and shorter oil histories

## Plan before scoring

Apply the [Redcar detector](FURNACE.md) without refitting at the Ashland Works blast furnace stoves stack in Kentucky. Use the [reported stack coordinates](https://downloads.regulations.gov/EPA-HQ-OAR-2002-0083-0711/content.pdf#page=8) of 38.500128 N, 82.672161 W. [AK Steel's 2017 annual filing](https://www.sec.gov/Archives/edgar/data/918160/000091816018000065/form10-k2017.htm) identifies December 2015 as the idling month. Label April 2013 through November 2015 operating and January 2016 through December 2017 idle. Drop December 2015. Preserve the Redcar cloud, grid, contrast, threshold and trailing window rules. Report both class counts and balanced accuracy. This is one additional historical event.

For Cushing at one and four weeks compare no change, the 260-week stock model and an equal average of 52, 104 and 260-week stock predictions. Standardize separately in each window. Scale the ridge penalty with sample size to keep the per-observation penalty constant. Retain the [settled target cutoff](BASIS.md), 625 dates and three historical periods. Primary metric is mean absolute change error. This is exploratory reuse of the same history.
