"""Bounded-memory geometric Brownian motion with pointwise quantile bands."""

import numpy as np


def simulate(spot=100, drift=0.07, vol=0.25, days=252, count=100_000, seed=19):
    if not np.isfinite([spot, drift, vol]).all() or spot <= 0 or vol < 0:
        raise ValueError("Invalid price or annual parameters")
    if not 1 <= days <= 1260 or not 1 <= count <= 1_000_000:
        raise ValueError("Days or path count outside supported range")
    rng = np.random.default_rng(seed)
    prices = np.full(count, spot, float)
    low = prices.copy()
    bands, sample = [], []
    checkpoints = set(np.linspace(0, days, min(days + 1, 65), dtype=int))
    with np.errstate(over="raise", invalid="raise", under="raise"):
        for day in range(days + 1):
            if day:
                shocks = rng.standard_normal(count)
                prices *= np.exp(
                    (drift - vol**2 / 2) / 252 + vol / np.sqrt(252) * shocks
                )
                np.minimum(prices, low, out=low)
            if day in checkpoints:
                bands.append([day, *np.quantile(prices, [0.05, 0.5, 0.95])])
                sample.append(prices[:8].copy())
    return dict(
        bands=np.array(bands).T,
        histogram=np.histogram(prices, bins=40),
        sample=np.array(sample).T,
        mean=prices.mean(),
        expected=spot * np.exp(drift * days / 252),
        paths=count,
        loss=(prices < spot).mean(),
        breach=(low <= 0.8 * spot).mean(),
        se=prices.std() / np.sqrt(count),
    )


def calibrated(prices, seed=19, count=100_000):
    """Compare a GBM with monthly resampling, keeping the final year unseen."""
    p = np.asarray(prices, float)
    if p.ndim != 1 or len(p) < 73 or not np.isfinite(p).all() or p.min() <= 0:
        raise ValueError("Need at least 73 positive monthly prices")
    log = np.diff(np.log(p))
    sample = log[-72:-12]
    sigma = sample.std(ddof=1) * np.sqrt(12)
    drift = 12 * sample.mean() + sigma**2 / 2
    spot = p[-13]
    model = simulate(spot, drift, sigma, 252, count, seed)
    rng = np.random.default_rng(seed + 1)
    sums = np.zeros(count)
    for _ in range(12):
        sums += rng.choice(sample, count)
    empirical = np.quantile(spot * np.exp(sums), [0.05, 0.5, 0.95])
    # One forecast each December with 60 prior monthly returns.
    years = []
    for i in range(len(p) - 13, 59, -12):
        train = log[i - 60 : i]
        low, high = p[i] * np.exp(
            12 * train.mean()
            + np.array([-1, 1]) * 1.644853627 * train.std(ddof=1) * np.sqrt(12)
        )
        years.append([low, p[i + 12], high])
    coverage = sum(bool(l <= a <= h) for l, a, h in years)
    return dict(
        model,
        drift=drift,
        vol=sigma,
        spot=spot,
        actual=p[-1],
        seed=seed,
        empirical=empirical,
        coverage=coverage,
        windows=years[::-1],
    )
