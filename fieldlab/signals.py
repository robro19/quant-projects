"""One-step expanding regressions shared by the two satellite studies."""

import numpy as np


def evaluate(signal, target, warmup=8, origins=None, available=None):
    x, y = map(lambda v: np.asarray(v, float), (signal, target))
    if x.ndim != 1 or x.shape != y.shape or len(x) <= warmup or warmup < 3:
        raise ValueError("Need aligned observations and at least one holdout")
    if not np.isfinite([x, y]).all():
        raise ValueError("Non-finite observation")

    if origins is None and available is None:
        origins = available = np.arange(len(x))
    if (
        origins is None
        or available is None
        or len(origins) != len(x)
        or len(available) != len(x)
    ):
        raise ValueError("Supply one origin and availability time per row")
    available = np.asarray(available)
    test = range(warmup, len(x))
    estimates, baseline, counts = [], [], []
    for i in test:
        eligible = available[:i] < origins[i]
        history, outcomes = x[:i][eligible], y[:i][eligible]
        if len(history) < 3:
            raise ValueError("Fewer than three known training labels")
        counts.append(len(history))
        centered = history - history.mean()
        variance = centered @ centered
        slope = centered @ outcomes / variance if variance >= 1e-12 else 0
        baseline.append(outcomes.mean())
        estimates.append(outcomes.mean() + slope * (x[i] - history.mean()))
    estimates, baseline = np.array(estimates), np.array(baseline)
    observed = y[warmup:]
    return dict(
        training_counts=counts,
        actual=observed,
        forecast=estimates,
        baseline=baseline,
        mae=np.mean(abs(estimates - observed)),
        baseline_mae=np.mean(abs(baseline - observed)),
    )
