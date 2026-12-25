# Quant Projects

## Interactive research studies

[Field Lab](fieldlab/) adds five studies covering factory heat, floating-roof oil storage, 100,000 stock paths, equity clustering and Bitcoin options. Download the repository and open [fieldlab/report.html](fieldlab/report.html) locally for the offline dashboard. The [research notes](fieldlab/README.md) distinguish historical inputs from simulations and explain how to run your own data.

## Original Python tools

Four runnable Python projects inspired by [YeahFinance's quant roadmap](https://www.instagram.com/reel/DgHymlQIJdX/). Python 3.10+ is sufficient. No external packages or API keys are required.

| Project | Run | What it does |
| --- | --- | --- |
| Backtesting engine | `python demo.py backtest` | Simulates a long-only, single-asset allocation policy with next-open fills, fractional shares, fees, slippage, and an equity curve. The demo uses a 20/50-day moving-average rule. |
| Options pricer | `python demo.py options` | Compares Black-Scholes and seeded Monte Carlo for European calls and puts. Reports standard error and a 95% confidence interval. |
| Strategy validation | `python demo.py strategy` | Selects a crossover on the first 70% of the data and scores it on the last 30%, alongside buy-and-hold and 100 rotated target schedules. |
| Portfolio risk model | `python demo.py risk` | Reports inverse-volatility weights, dollar allocations, correlations, annualized volatility, historical VaR, and expected shortfall. |

## Inputs and assumptions

- Use `--csv prices.csv` with the backtester or strategy study. The header is `date,open,close`. Dates must be unique and increasing, with comparable open and close prices adjusted consistently for corporate actions. Annualized statistics assume 252 trading observations per year.
- Use `--csv returns.csv` for the risk model. The first column is `date` and each other column is an asset with a decimal daily return. Each row must contain returns for all assets on the same date. Historical VaR is the smallest loss in the selected worst tail. Expected shortfall averages those losses. Inverse-volatility sizing assigns smaller weights to higher-volatility assets and does not solve for equal risk contributions.
- Run `python demo.py options --help` for inputs. Rates and volatility are decimal values, maturity is in years, and the model assumes zero dividends. Monte Carlo samples terminal prices directly because European payoffs only depend on the terminal price.
- The default market datasets are synthetic. The rotated schedules are a diagnostic for timing sensitivity, and the proportion that beats the strategy is descriptive. Holdout performance is reported after costs, with no claim of a tradeable edge.

## Verification

`python -m unittest -v`

## Reproduce the checks

```sh
python -m unittest -v
python demo.py backtest --details > backtest.json
python demo.py strategy --walk-forward
python demo.py strategy --fee-bps 20 --slippage-bps 20
python demo.py options --paths 100000
python demo.py risk
```

- The fill log records dates, execution prices, quantities, and fees. Allocation targets are solved against equity after execution costs. The final position is marked at the last close.
- The walk-forward study refits on 504 prior bars, then trades the next 126 bars. One account carries cash and positions across fold boundaries. Buy-and-hold enters at the first test open with the same cost settings. The output reports incomplete trailing bars excluded from evaluation.
- The risk report compares inverse-volatility sizing with an equal-weight baseline using the same returns. Variance contributions can be negative when an asset hedges the portfolio. Historical tail estimates use the same sample as the weights.
- The options tests cover a known Black-Scholes value, put-call parity, expiry, and a fixed-seed Monte Carlo estimate.

## Example outputs

These numbers use the bundled synthetic inputs except for the options row, which uses the model parameters shown by the CLI defaults. The price generator includes recurring trends that can favour moving-average strategies.

| Check | Observed result |
| --- | --- |
| Backtest | 19 fills across 1,250 bars and 29.93 in fees on 10,000 starting capital |
| Holdout cost sensitivity | Total return fell from 53.35% to 49.43% when fees rose from 1 to 20 bps and slippage rose from 2 to 20 bps per fill |
| Walk-forward | Five complete folds and 630 evaluated bars. Strategy max drawdown was 10.38%, versus 31.76% for buy-and-hold |
| Options | Black-Scholes 10.45. Monte Carlo 10.31 with 10,000 draws and a 95% interval of 10.02 to 10.60 |
| Risk | Annualized sample volatility of 5.92% at inverse-volatility weights and 7.99% at equal weights |
