# Local calibration after the Michigan transfer failed

The first Michigan sample is now development data. Keep the failed transfer in the report. Train the existing nine-location method only on original Michigan scenes from 2013 through 2016 and 2023 through 2024. Use the existing pixel rules, logistic penalty, training frequency and 30-day filter. Test on the next lowest cloud scene per month after excluding every original scene ID, restricted to 2017 through June 2019 and 2025 through November 2026. Never mix the two sets to initialise the filter. This separates both years and scene IDs, but uses both operating eras for training, so it cannot establish future shutdown detection.

Apply the weekend model unchanged to earlier Deribit and Gemini dollar histories. Compare with HAR and HAR with DVOL. These are secondary tests on existing histories. For prospective evaluation, use Deribit data through December 25 to forecast December 27 UTC realized volatility, skipping December 26 entirely. The two-day model uses inputs ending two calendar days before each target, fits the latest 365 available examples and retains a 30-day lookback. Do not score until all target hours are closed.

## Michigan results

[Locked follow-up](https://github.com/robro19/quant-projects/commit/aee95f8d1307e6547e5d71a7df543d2c427f57f4) · [Original transfer failure](CROSS.md) · [Test data](data/zug_extra.json) · [Results](local.json)

Open [report.html](report.html) locally and choose **Factory heat → Compare models → Michigan calibration**. Use **Next missed image** to inspect December 2, 2018, the only classification error. On that date the model estimated a 33.1% chance of the operating era.

The 44 training images established cell rankings, imputation and logistic coefficients. Of 77 additional images, 33 fell in designated test years and 23 passed the 70% clearance rule. Local training uses 2023–24 idle scenes to interpret earlier operating years. This is a retrospective recognition task. Calendar, satellite and land-use changes may correlate with the era. The learned locations have no verified equipment identities.

| Method | Operating | Idle | Accuracy | Balanced accuracy | Brier loss |
|---|---:|---:|---:|---:|---:|
| Training frequency | 8/8 | 0/15 | 34.8% | 50.0% | 0.257 |
| Local cells | 7/8 | 15/15 | 95.7% | 93.8% | 0.059 |
| Local cells with history | 7/8 | 15/15 | 95.7% | 93.8% | 0.043 |

History improved probability loss but changed no classifications. The failed transfer used a different sample. These rates cannot establish the size of the improvement from local calibration, validate profit forecasts or measure the speed of shutdown detection.

## Bitcoin results

| One-day forecast | Days | Log HAR | With DVOL | With DVOL and weekend | 95% paired interval for reduction vs DVOL |
|---|---:|---:|---:|---:|---:|
| Deribit | 1,059 | 14.23 | 14.07 | 12.44 | 1.19 to 2.03 |
| Gemini | 1,058 | 14.08 | 13.90 | 12.22 | 1.26 to 2.06 |

Mean absolute errors use annualized volatility points. Both series share market dates and DVOL. The [other two currency tests](CROSS.md) showed the same direction. No comparison measures price direction, options execution or returns.

The [December 27 forecast](https://github.com/robro19/quant-projects/commit/4940c720ce822714ba50e38280889a7a9aeb4d2c) has a separate two-day horizon. The weekend estimate is 32.14% annualized realized volatility, compared with 49.03% using DVOL and 48.91% for plain HAR. The full UTC outcome is pending. Keep the original forecast file unchanged.

## Rebuild and score

From fieldlab, use `python local_test.py > local.json` and `python run.py`. Run `python check_release.py --browser` with Playwright Chromium installed. The rebuild compares the independent [forecast record](dec27.json) to the output from the frozen [Deribit bars](data/dec25.csv) plus preceding history.

For a source refresh use the [Michigan catalog setup](CROSS.md), then `python zug_source.py "$raw" data/zug_extra.json data/zug.json`. Remove the temporary token. Retrieve the last two input days with `python fetch_event.py 2026-12-24 2026-12-25 input.csv` into a new file.

After December 28 begins in UTC, run the following commands. December 26 provides the prior close needed for the first return on December 27. The scorer checks continuity, target date, forecast reproduction and the UTC clock before returning errors.

```sh
python fetch_event.py 2026-12-26 2026-12-27 outcome.csv
python local_test.py --settle outcome.csv
```
