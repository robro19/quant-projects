"""Average-linkage correlation clusters with a chronological risk comparison."""

import numpy as np
from scipy.cluster.hierarchy import cut_tree, leaves_list, linkage
from scipy.spatial.distance import squareform


def prices():
    from pathlib import Path

    from matplotlib import get_data_path

    source = Path(get_data_path()) / "sample_data" / "Stocks.csv"
    raw = np.genfromtxt(source, delimiter=",", skip_header=2, dtype=str)
    selected = raw[(raw[:, 0] >= "2005") & (raw[:, 0] < "2022") & (raw[:, 1] != "")]
    prices = selected[:, [1, 2, 3, 4, 5, 7, 8]].astype(float)
    if len(prices) != 204:
        raise ValueError("Unexpected Stocks.csv vintage. Supply a returns CSV")
    return "IBM AAPL MSFT XRX AMZN GOOGL ADBE".split(), prices, selected[:, 0]


def history():
    names, p, _ = prices()
    return names, p[1:] / p[:-1] - 1


def allocate(names, returns, groups=3, periods=12):
    r = np.asarray(returns, float)
    n = len(names)
    if r.ndim != 2 or r.shape[1] != n or len(r) < 12 or not 1 <= groups <= n or n < 2:
        raise ValueError("Check observations, assets and cluster count")
    if not np.isfinite(r).all() or np.any(r < -1) or periods <= 0:
        raise ValueError("Invalid returns or frequency")
    train, test = np.split(r, [int(len(r) * 0.7)])
    weights, ids, corr, order = fit_weights(train, groups)

    def risk(series):
        return series.std(ddof=1) * np.sqrt(periods)

    return dict(
        names=np.array(names)[order],
        matrix=corr[np.ix_(order, order)],
        weights=weights[order],
        groups=ids[order] + 1,
        train=len(train),
        test=len(test),
        vol=risk(test @ weights),
        equal=risk(test.mean(axis=1)),
    )


def fit_weights(train, groups):
    n = train.shape[1]
    sigma = train.std(axis=0, ddof=1)
    if np.any(sigma < 1e-12):
        raise ValueError("Constant training series")
    corr = np.corrcoef(train.T)
    distance = np.sqrt(np.maximum(0, (1 - corr) / 2))
    tree = linkage(
        squareform(distance, checks=False), method="average", optimal_ordering=True
    )
    ids = cut_tree(tree, n_clusters=[groups]).ravel()
    weights = np.zeros(n)
    for group in range(groups):
        members = ids == group
        inverse = 1 / sigma[members]
        weights[members] = inverse / inverse.sum() / groups
    order = leaves_list(tree)
    return weights, ids, corr, order


def rolling(names, returns, groups=3, periods=12, fee_bps=10):
    """Trailing-window portfolios. Rebalance after drift, charging traded notional."""
    if not np.isfinite(fee_bps) or not 0 <= fee_bps < 5000:
        raise ValueError("Invalid fee")
    r = np.asarray(returns, float)
    result = allocate(names, r, groups, periods)
    window = min(result["train"], max(8, periods * 5))
    n = len(names)
    prior = np.zeros((2, n))
    history, turnover = [], []
    for t in range(window, len(r)):
        weights, *_ = fit_weights(r[t - window : t], groups)
        target = np.array([weights, np.full(n, 1 / n)])
        traded = abs(target - prior).sum(axis=1)
        holdings = target * (1 + r[t])
        gross = holdings.sum(axis=1)
        if np.any(gross <= 0):
            raise ValueError("Portfolio exhausted")
        history.append(gross * (1 - traded * fee_bps / 10000) - 1)
        turnover.append(traded)
        prior = holdings / gross[:, None]
    net = np.array(history)
    curves = np.vstack([np.ones(2), (1 + net).cumprod(axis=0)])
    dd = curves / np.maximum.accumulate(curves, axis=0) - 1
    return dict(
        result,
        rolling_vol=net.std(axis=0, ddof=1) * np.sqrt(periods),
        max_dd=dd.min(axis=0),
        wealth=curves.T,
        window=window,
        trades=np.mean(turnover, axis=0),
        fee=fee_bps,
    )
