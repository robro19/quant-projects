"""Train a crossover on the first segment and evaluate on a held-out segment."""
from random import Random
from backtest import crossover, metrics, simulate

PARAMETERS = [(5, 20), (10, 40), (20, 50), (30, 90)]

def study(bars, trials=100, seed=7, *, fee_bps=1, slippage_bps=2):
    if len(bars) < 180 or trials < 1:
        raise ValueError("Expected at least 180 bars and one placebo trial")
    split = int(len(bars) * 0.7)
    training, holdout = bars[:split], bars[split:]
    costs = dict(fee_bps=fee_bps, slippage_bps=slippage_bps)
    scores = {pair: metrics(simulate(training, crossover(*pair), **costs)[0])["total_return"]
              for pair in PARAMETERS}
    chosen = max(scores, key=scores.get)
    policy = crossover(*chosen)
    history = tuple(bar.close for bar in training[-chosen[1]:])
    output, _ = simulate(holdout, lambda closes: policy(history + closes),
                         initial_target=policy(history), **costs)
    benchmark, _ = simulate(holdout, lambda _: 1.0, initial_target=1.0, **costs)
    targets = [policy(history + tuple(bar.close for bar in holdout[:i]))
               for i in range(len(holdout))]
    # Rotate the target schedule to preserve exposure and most holding periods.
    rng = Random(seed)
    placebo = []
    for _ in range(trials):
        shift = rng.randrange(1, len(targets))
        schedule = targets[shift:] + targets[:shift]
        path, _ = simulate(holdout, lambda closes: schedule[min(len(closes), len(schedule) - 1)],
                           initial_target=schedule[0], **costs)
        placebo.append(metrics(path)["total_return"])
    results = metrics(output)
    return {"windows": chosen, "holdout_start": holdout[0].date,
            "holdout_bars": len(holdout), "fee_bps": fee_bps, "slippage_bps": slippage_bps, "strategy": results,
            "benchmark": metrics(benchmark), "placebo_trials": trials,
            "placebos_matching_or_beating_strategy": sum(x >= results["total_return"] for x in placebo)}

def walk_forward(bars, train_bars=504, test_bars=126, *, fee_bps=1, slippage_bps=2):
    """Refit on a rolling window and execute one continuous out-of-sample account."""
    if train_bars <= max(slow for _, slow in PARAMETERS) or test_bars < 1:
        raise ValueError("Training must exceed the longest window and testing needs at least one bar")
    if len(bars) < train_bars + test_bars:
        raise ValueError("Insufficient history for a complete test window")
    if any(left.date >= right.date for left, right in zip(bars, bars[1:])):
        raise ValueError("Expected increasing dates")
    costs = dict(fee_bps=fee_bps, slippage_bps=slippage_bps)
    targets, folds = [], []
    end = train_bars
    for start in range(train_bars, len(bars) - test_bars + 1, test_bars):
        training = bars[start - train_bars:start]
        end = start + test_bars
        def training_return(pair):
            equity, _ = simulate(training, crossover(*pair), **costs)
            return metrics(equity)["total_return"]
        best = max(PARAMETERS, key=training_return)
        policy = crossover(*best)
        closes = tuple(bar.close for bar in bars[start - best[1]:end - 1])
        for i in range(test_bars):
            targets.append(policy(closes[i:i + best[1]]))
        folds.append({"training_end": training[-1].date, "test_start": bars[start].date,
                      "test_end": bars[end - 1].date, "windows": best})
    test = bars[train_bars:end]
    equity, fills = simulate(test, lambda closes: targets[min(len(closes), len(targets) - 1)],
                             initial_target=targets[0], **costs)
    benchmark, _ = simulate(test, lambda _: 1.0, initial_target=1.0, **costs)
    return {"folds": folds, "test_bars": len(test), "unused_trailing_bars": len(bars) - end,
            "strategy": metrics(equity), "buy_and_hold": metrics(benchmark),
            "fill_count": len(fills), "total_fees": sum(fill.fee for fill in fills), **costs}
