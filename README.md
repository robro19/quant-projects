# Quant Projects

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
