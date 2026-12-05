"""Train a crossover on the first segment and evaluate on a held-out segment."""
from random import Random
from backtest import crossover, metrics, simulate

PARAMETERS = [(5, 20), (10, 40), (20, 50), (30, 90)]

def study(bars, trials=100, seed=7):
    if len(bars) < 180 or trials < 1:
        raise ValueError("Expected at least 180 bars and one placebo trial")
    split = int(len(bars) * 0.7)
    training, holdout = bars[:split], bars[split:]
    scores = {pair: metrics(simulate(training, crossover(*pair))[0])["total_return"]
              for pair in PARAMETERS}
    chosen = max(scores, key=scores.get)
    policy = crossover(*chosen)
    history = tuple(bar.close for bar in training[-chosen[1]:])
    output, _ = simulate(holdout, lambda closes: policy(history + closes))
    benchmark, _ = simulate(holdout, lambda _: 1.0)
    targets = [policy(history + tuple(bar.close for bar in holdout[:i]))
               for i in range(1, len(holdout))]
    # Rotate the target schedule to preserve exposure and most holding periods.
    rng = Random(seed)
    placebo = []
    for _ in range(trials):
        shift = rng.randrange(1, len(targets))
        schedule = targets[shift:] + targets[:shift]
        path, _ = simulate(holdout, lambda closes: schedule[len(closes) - 1]
                           if len(closes) <= len(schedule) else 0.0)
        placebo.append(metrics(path)["total_return"])
    results = metrics(output)
    return {"windows": chosen, "holdout_start": holdout[0].date,
            "holdout_bars": len(holdout), "strategy": results,
            "benchmark": metrics(benchmark), "placebo_trials": trials,
            "placebos_matching_or_beating_strategy": sum(x >= results["total_return"] for x in placebo)}
