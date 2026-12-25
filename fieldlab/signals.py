"""One-step expanding regressions shared by the two satellite studies."""
import numpy as np


def evaluate(signal, target, warmup=8):
    x, y = map(lambda v: np.asarray(v, float), (signal, target))
    if x.ndim != 1 or x.shape != y.shape or len(x) <= warmup or warmup < 3:
        raise ValueError("Need aligned observations and at least one holdout")
    if not np.isfinite([x, y]).all():
        raise ValueError("Non-finite observation")

    def predict(i, current):
        centered = x[:i] - x[:i].mean()
        variance = centered @ centered
        if variance < 1e-12:
            return y[:i].mean()
        slope = centered @ y[:i] / variance
        return y[:i].mean() + slope * (current - x[:i].mean())

    test = range(warmup, len(x))
    estimates = np.array([predict(i, x[i]) for i in test])
    baseline = np.array([y[:i].mean() for i in test])
    observed = y[warmup:]
    return dict(actual=observed, forecast=estimates, baseline=baseline,
                mae=np.mean(abs(estimates - observed)),
                baseline_mae=np.mean(abs(baseline - observed)))
