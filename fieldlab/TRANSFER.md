# Do the models hold up on other data?

[Five test definitions](https://github.com/robro19/quant-projects/commit/070cd656fa96cc98864d681ef7af278edc61ce49) were saved before scoring. The later implementation precomputes period totals for speed. The two calculations agreed within numerical tolerance. These are retrospective tests on additional series. Several dates overlap earlier experiments. The targets differ from the original image and options studies.

![Comparing portfolio models by year](comparison.png)

## Scores

Lower is better. EPS and weekly risk use mean absolute error. The interval score charges width plus 20 times the distance beyond the nearer bound on a miss. Portfolio risk uses annualized sample standard deviation of net monthly returns.

| Study | Scored observations | Reference | Second benchmark | Candidate | Candidate wins by year vs second |
|---|---:|---:|---:|---:|---:|
| Metals EPS, dollars per share | 180 filings | Last 0.923 | Median 0.910 | Weighted 0.880 | 4/8 |
| Brent weekly risk, volatility points | 1,033 weeks | Last 14.63 | Median 12.89 | Log HAR 11.58 | 19/25 |
| Industry return ranges, interval score | 8,640 industry months | GBM 29.36 | Adaptive 26.81 | Blended 26.72 | 12/24 |
| Industry portfolio risk | 288 months | Equal 17.08% | Minimum variance 12.45% | Blended 12.98% | 7/24 |
| BTC weekly risk, volatility points | 195 weeks | Last 34.03 | Median 30.66 | Log HAR 27.22 | 4/4 |

The two volatility forecasts beat both benchmarks in paired block comparisons. Improvements over the median were 1.31 points for Brent (95% interval 0.54 to 2.31) and 3.43 for Bitcoin (0.97 to 6.09). These are realized risk forecasts. They provide no evidence of profitable price direction, tank inventory measurement or options pricing.

Keep minimum variance as the portfolio reference. Its risk was lower than the blend by 0.53 percentage points (0.27 to 0.78). The blended range covered 90.87% against a 90% target, close to the existing adaptive model's 90.91%. Its small score advantage over adaptive remains uncertain. The earnings model beat the last filing, but its interval versus the median includes zero. This test cannot establish the incremental value of heat.

[Full estimates](transfer.json) include calendar years, both comparisons and 2,000 paired circular bootstrap draws summarized by 95% intervals. Resampling keeps firms together within a date or calendar quarter. Blocks span eight eligible weekly observations or three monthly or quarterly periods. Gaps can separate eligible weeks. Intervals are exploratory, with no adjustment across tests. Some boundary years are partial.

## Reproduce

Use the environment in [README](README.md). The frozen [input](data/transfer.json) is sufficient. Large BLAS thread pools can slow small portfolio optimizations. On a Unix shell run the following from fieldlab.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python transfer.py --rows /tmp/fieldlab-forecasts
python check_release.py --browser
```

The export requires a new directory. It writes one CSV per study. Industry bounds and portfolio returns are percentages. The portfolio cash column is a zero reference. To rebuild the published scores instead, run `python transfer.py` followed by `python run.py`. The release check recomputes the numbers to tolerance, then uses the saved precision to verify the rendered file byte for byte. Omit `--browser` if Chromium and Playwright are unavailable.

## Data and timing

[prepare_transfer.py](prepare_transfer.py) takes a raw directory and a new output filename. The following names refer to files inside that directory. Current downloads can include revisions.

- **Earnings.** Save [SEC Company Facts](https://data.sec.gov/api/xbrl/companyfacts/CIK0001163302.json) for the eight CIKs in FIRMS as ten-digit filenames without extensions. Use the first 10-Q diluted EPS fact for 80 to 100 days filed within 90 days of each period end in 2010 through 2025. Fourth quarters are generally absent. For each 2018 onward observation require six previous reports filed strictly before period end. Use 70% latest EPS plus 30% median of three. Firms were selected retrospectively, include US Steel and represent different businesses.
- **Risk.** Save [Brent](https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU) and [Coinbase BTC](https://fred.stlouisfed.org/graph/fredgraph.csv?id=CBBTCUSD) as DCOILBRENTEU and CBBTCUSD. Group log returns to Sunday. Require at least three Brent changes or seven Bitcoin changes. Annualize root mean square by 252 or 365 days. The log volatility regression uses one, four and thirteen week histories with ridge penalty 12 and 78 to 260 past examples. Brent adds one reporting week to both feature and training cutoffs. Exclude gaps in the feature-to-target window. FRED snapshots are revised histories. The reporting delay is an assumption.
- **Industries.** Save [Kenneth French's 30 daily industry portfolios](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/30_Industry_Portfolios_daily_CSV.zip) as ind.zip. Use the value-weighted series from 1995 through 2023 and score 2000 through 2023. These are portfolios, not individual stock predictions. Compound daily returns monthly and estimate realized risk from daily log returns. Combine 35% Gaussian and 65% adaptive interval endpoints fitted on past data. Use 36 trailing months for minimum variance with 20% diagonal shrinkage. The challenger assigns 25% to inverse volatility and 75% to minimum variance. Charge 10 basis points on each dollar traded including initial purchases. These historical portfolios have no execution or tax model.
