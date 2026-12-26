# Quant Projects

[**Launch the interactive report**](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#factory) · [**Open the forecast desk**](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/desk.html#btc) · [**View examples on GitHub**](examples/)

Five interactive studies run in your browser with bundled data. No install, account or API keys required. If GitHack shows a confirmation, select **Open the page**. The links use GitHack to serve a [fixed GitHub version](https://github.com/robro19/quant-projects/tree/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab).

### New model comparisons

[Ashland furnace](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#ashland) opens on a missed shutdown reading. The unchanged Redcar rule caught 15 of 28 idle images. Try the local threshold slider to see how much the result depends on calibration. [Test design and limitations](fieldlab/ASHLAND.md)

[Compare inventory histories](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#history) and [try an expanding window](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#expanding). Select **Largest miss** to inspect May 2020. The new 90% ranges use only errors available at each forecast origin. Use the same chart controls below for low coverage, portfolio drawdowns and volatility misses.

[Redcar furnace](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#redcar) matched all 37 usable images. A 231-day gap around one shutdown limits what we can infer about detection speed. [The four-week Cushing replay](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#four-week) shows why the inventory-only model beat the price spread alternative over 625 overlapping targets. [Clipping large changes](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#cushing) also raised one-week error.

Compare [stock ranges](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#intervals), [gradual rebalancing](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#rebalance) and [Saturday versus Sunday volatility](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#calendar). See [the test design and results](fieldlab/FURNACE.md) and [oil forecast timing](fieldlab/BASIS.md).

### All five projects

| Run a project | Try this first | Forecast tool |
| --- | --- | --- |
| [Factory heat](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#port-talbot) | Step forward from October 17 to November 26 to see when the shutdown detector changes its call. | [Quarterly earnings](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/desk.html#factory) |
| [Oil storage](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#oil) | Change the brightness cutoff on the Cushing aerial photo and compare the two measured shadows. | [Cushing stocks](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/desk.html#oil) |
| [100,000 stock paths](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#paths) | Drag the trading-day slider to see how the simulated price range widens. | [Monthly ranges](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/desk.html#paths) |
| [Equity clusters](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#clusters) | Compare the correlation matrix with the equal-weight portfolio and inspect drawdowns after costs. | [Portfolio allocation](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/desk.html#clusters) |
| [Bitcoin options](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#btc) | Replay the August 2024 selloff and compare implied and realized volatility. | [Bitcoin volatility](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/desk.html#btc) |

[![Stock path simulation with percentile curves and a terminal price histogram](examples/paths.png)](https://rawcdn.githack.com/robro19/quant-projects/9297649604b8e3d9320d3ae1e2d4e285b40b6ac0/fieldlab/report.html#paths)

**Try a forecast.** Open a forecast tool, move back one observation, choose a model and select **Reveal outcome**. The bundled files are historical snapshots. The [study notes](fieldlab/README.md) explain which inputs are measured and which results are simulated.

**Run offline.** Download [report.html](https://raw.githubusercontent.com/robro19/quant-projects/main/fieldlab/report.html) or [desk.html](https://raw.githubusercontent.com/robro19/quant-projects/main/fieldlab/desk.html) and open the saved HTML in a browser. If your browser shows source code, use Save As. Each file works on its own. For private data, use the offline desk and follow the [CSV guide](fieldlab/DESK.md).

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
