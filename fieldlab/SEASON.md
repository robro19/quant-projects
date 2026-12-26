# Port Talbot seasonal follow-up

The first [test](WATCH.md) suffered summer misses. This follow-up uses other acquisitions from the same shutdown. Keep the original 2013–19 baseline, cell locations and clearance rules. Exclude every original scene ID before choosing the lowest-cloud remaining scene each month from January 2020 through November 2026. No original test images enter the replay.

Compare the original single-image rule, a seasonal rule and a stateful version of the seasonal rule. Regress training contrast on an intercept and one annual sine/cosine pair using day of year and a 365.25-day period. Classify a reading as cold when its residual is at least 1.5 scaled median absolute deviations below the median training residual. Floor the scale at 1 °C. Start the state as operating, then switch only after two consecutive readings agree within 90 days. A gap over 90 days resets the streak, but preserves the last confirmed state. Report all three methods regardless of performance, including false alarms and misses. Repeated acquisitions are correlated. This is not a second shutdown.

## Results

[Locked method](https://github.com/robro19/quant-projects/commit/6791d401bf962402dc959e6e657c96ff6f003939) · [Inputs](data/wales_extra.json) · [Reproduction](WATCH.md#rebuild)

Of 48 additional monthly selections, 26 passed the clearance rules. No selected image was reused from the first evaluation.

| Method | False alarms out of 16 | Recognized idle out of 10 | Balanced accuracy | First idle flag after closure |
|---|---:|---:|---:|---:|
| Fixed threshold | 3 | 7 | 75.6% | 145 days |
| Seasonal threshold | 5 | 6 | 64.4% | 145 days |
| Seasonal with confirmation | 0 | 4 | 70.0% | 553 days |

Keep the fixed threshold for screening. The seasonal adjustment missed more idle readings and raised more false alarms. Confirmation was slow when cloud cover limited repeat observations. The delays depend on the available acquisition schedule. Comparing the rules on identical dates is more informative than comparing delays across the two samples.
