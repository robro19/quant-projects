# Cushing inventory and crude price spreads

## Second test design

Clipping large training changes did worse in the earlier Cushing comparison. This exploratory follow-up asks if delayed market prices help predict the change in crude stocks over one and four weeks. Cushing history has been used before. No part of this test is a prospective result.

Compare no change, stock ridge and an expanded ridge with Brent minus WTI using EIA daily spot prices. Average only dates with both quotes for each Friday-ending week, carrying forward the last paired weekly mean if a full week is missing. Add two weeks of delay relative to the last available stock reference Friday. Use the spread in dollars per barrel, its one- and four-week changes and the deviation from its trailing 13-week average. Keep the stock features, a 40 ridge penalty and 260 settled targets. For a four-week forecast the latest training target must end by the origin. Use the full change across the four weeks.

Score all targets ending from 2015 through December 18, 2026, then compare 2015–19, 2020–22 and 2023–26 separately. Report MAE and the existing eight-week paired block intervals. Four-week outcomes overlap. Price revisions and the gap between measurement and release constrain real-world interpretation.

## Results

Mean absolute change error in millions of barrels, 625 target Fridays per horizon.

| Horizon | No change | Stocks | Stocks plus lagged spread |
| --- | ---: | ---: | ---: |
| 1 week | 1.095 | 0.883 | 0.894 |
| 4 weeks | 3.277 | 2.876 | 2.932 |

Stocks alone cut error by 19.3% and 12.2% against no change. The additional spread reduced four-week error in 2015–19 but increased it in both later periods. Both paired intervals for the spread improvement include zero. Keep the simpler model. This test uses reported aggregate stocks. It cannot validate tank volumes inferred from imagery.

Rebuild with `python basis.py > basis.json` from fieldlab. The included [paired prices](data/basis.json) record the week, number of shared quote dates, WTI and Brent. To refresh them save the EIA [WTI](https://www.eia.gov/dnav/pet/hist_xls/RWTCd.xls) and [Brent](https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls) spreadsheets as RWTC and RBRTE in a temporary folder. With xlrd installed, run `python basis.py --collect "$raw" > data/basis.json` where raw points to that folder. Keep the stock history in [challenge inputs](data/challenge.json) aligned to the same snapshot.
