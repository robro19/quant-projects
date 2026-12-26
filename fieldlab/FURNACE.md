# Furnace location and inventory forecasting

## Test plan before scoring

At Redcar use the published blast furnace coordinate (54.624265 N, 1.124739 W). This test requires no training at the site. Compare a single central cell and the mean of the hottest three in a centred 3 by 3 square against the 90th percentile of the surrounding grid outside the central 5 by 5. Classify operating when the contrast exceeds 2 °C. A third method compares the three-cell average to the 90th percentile of background plus 2 °C and uses a trailing median of up to three contrasts over 90 days before thresholding. Use one Landsat 8 Tier 1 L2SP image per acquisition day below 60% cloud, at least 70% local validity, a clear centre and at least seven clear cells in the small square. Use April 2013 through August 2015 as operating, November 2015 through December 2019 as idle. Exclude the transition. Primary metric is balanced accuracy. These records represent one shutdown.

For weekly stocks compare no change, existing ridge and a ridge with training response clipped to its 5th and 95th percentiles and a second annual sine/cosine pair. Preserve the 260-week window, penalty 40 and all existing predictors. Test from 2015 or the first eligible target on East and Gulf Coast kerosene-type jet fuel, Midwest and Gulf Coast propane/propylene and the previously studied Cushing crude history. Never clip the scored outcomes.

For equity ranges compare zero-drift blend, midpoint and a new blend using 50% adaptive and 50% zero-drift Gaussian endpoints. For allocation compare equal weights and the 24-month minimum variance rule with an alternative holding 75% of the new optimizer weights and 25% of drifted holdings after entry. Use the same 10 basis points per dollar and no cash. Use the Kenneth French North America and Asia Pacific excluding Japan 25 size and value portfolios, January 1991 through September 2026. Report interval score and annualized volatility.

On Binance BTC/GBP, BTC/AUD and BTC/TRY compare HAR with DVOL, the weekend version and separate Saturday and Sunday indicators. Keep the existing history and complete-hour rules and 365-observation training window. Report all eligible results even when a change fails. The calendar effects share Bitcoin exposure.

## Observed results

The [Redcar location](https://www.industrialhistoryonline.co.uk/yiho/site.php?site=NYK00579.703) and [closure chronology](https://researchbriefings.files.parliament.uk/documents/CDP-2018-0247/CDP-2018-0247.pdf#page=3) define the test. The rolling rule matched 10 operating and 27 idle images from 89 candidates. The centre matched 36 of 37 and the hottest three matched 35. The last usable operating scene was June 12, 2015. The first usable idle scene was January 29, 2016. That 231-day gap precludes a precise detection delay. A documented operating period does not prove production on any individual date.

- Clipping raised Cushing weekly error from 0.883 to 0.902 million barrels. Both jet fuel regions worsened. Both propane regions improved slightly, with uncertain differences. See the [spread follow-up](BASIS.md).
- The 50/50 range scored 28.871 in Asia Pacific excluding Japan and 23.605 in North America, each over 10,125 portfolio months. It beat both alternatives in the former. Midpoint scored 23.592 in the latter. Lower scores reward narrow intervals and penalize misses.
- Across 405 months including entry, gradual trading cut mean monthly turnover from 25.68% to 20.91% in Asia Pacific excluding Japan and from 19.70% to 15.78% in North America. Annualized volatility rose slightly in both.
- Separate weekend indicators reduced mean absolute volatility error from 12.49 to 12.13 points for GBP, 25.74 to 24.66 for AUD and 12.87 to 12.59 for TRY. The samples contain 300, 89 and 718 days. They share an exchange and underlying asset.

## Reproduction

Run `python furnace.py > furnace.json` from fieldlab with the bundled inputs. For a new extract, set raw to a temporary directory outside the checkout. The upstream files can change.

1. Save this [Landsat catalogue response](https://planetarycomputer.microsoft.com/api/stac/v1/search?collections=landsat-c2-l2&bbox=-1.1248,54.6242,-1.1247,54.6243&datetime=2013-04-01/2019-12-31&limit=1000) as 2013. Follow the [temporary access instructions](GRANITE.md) and run `python redcar_source.py "$raw" data/redcar.json`.
2. Save [EIA weekly workbooks](https://www.eia.gov/dnav/pet/hist_xls/WKJSTUS1w.xls) using the codes WKJSTUS1, WKJSTP11, WKJSTP31, WPRSTUS1, WPRSTP21 and WPRSTP31. Replace the code before w.xls in the URL and save under the bare code.
3. Save [Binance hourly files](https://www.cryptodatadownload.com/cdd/Binance_BTCTRY_1h.csv) for BTCGBP, BTCAUD and BTCTRY under the pair name. Save the [Kenneth French daily 25 portfolios](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/North_America_25_Portfolios_ME_BE-ME_Daily_CSV.zip) ZIP files for North_America and Asia_Pacific_ex_Japan under those region names without extensions. Run `python furnace_source.py "$raw" data/furnace.json`.
