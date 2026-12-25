"""Bounded-memory geometric Brownian motion with pointwise quantile bands."""
import numpy as np


def simulate(spot=100, drift=.07, vol=.25, days=252, count=100_000, seed=19):
    if not np.isfinite([spot, drift, vol]).all() or spot <= 0 or vol < 0:
        raise ValueError("Invalid price or annual parameters")
    if not 1 <= days <= 1260 or not 1 <= count <= 1_000_000:
        raise ValueError("Days or path count outside supported range")
    rng = np.random.default_rng(seed)
    prices = np.full(count, spot, float)
    low = prices.copy()
    bands, sample = [], []
    checkpoints = set(np.linspace(0, days, min(days+1, 65), dtype=int))
    with np.errstate(over='raise', invalid='raise', under='raise'):
        for day in range(days+1):
            if day:
                shocks = rng.standard_normal(count)
                prices *= np.exp((drift-vol**2/2)/252 + vol/np.sqrt(252)*shocks)
                np.minimum(prices, low, out=low)
            if day in checkpoints:
                bands.append([day, *np.quantile(prices, [.05, .5, .95])])
                sample.append(prices[:8].copy())
    return dict(bands=np.array(bands).T, sample=np.array(sample).T, mean=prices.mean(),
                expected=spot*np.exp(drift*days/252), paths=count,
                loss=(prices < spot).mean(), breach=(low <= .8*spot).mean(),
                se=prices.std()/np.sqrt(count))
