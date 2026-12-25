"""Average-linkage correlation clusters with a chronological risk comparison."""
import numpy as np
from scipy.cluster.hierarchy import linkage, cut_tree, leaves_list
from scipy.spatial.distance import squareform


def history():
    from matplotlib import get_data_path
    from pathlib import Path
    source = Path(get_data_path()) / 'sample_data' / 'Stocks.csv'
    raw = np.genfromtxt(source, delimiter=',', skip_header=2, dtype=str)
    selected = raw[(raw[:, 0] >= '2015') & (raw[:, 0] < '2022') & (raw[:, 1] != '')]
    prices = selected[:, [1, 2, 3, 4, 5, 7, 8]].astype(float)
    if len(prices) != 84:
        raise ValueError("Unexpected Stocks.csv vintage. Supply a returns CSV")
    return 'IBM AAPL MSFT XRX AMZN GOOGL ADBE'.split(), prices[1:]/prices[:-1]-1


def allocate(names, returns, groups=3, periods=12):
    r = np.asarray(returns, float)
    n = len(names)
    if r.ndim != 2 or r.shape[1] != n or len(r) < 12 or not 1 <= groups <= n or n < 2:
        raise ValueError("Check observations, assets and cluster count")
    if not np.isfinite(r).all() or np.any(r < -1) or periods <= 0:
        raise ValueError("Invalid returns or frequency")
    train, test = np.split(r, [int(len(r)*.7)])
    sigma = train.std(axis=0, ddof=1)
    if np.any(sigma < 1e-12):
        raise ValueError("Constant training series")
    corr = np.corrcoef(train.T)
    distance = np.sqrt(np.maximum(0, (1-corr)/2))
    tree = linkage(squareform(distance, checks=False), method='average', optimal_ordering=True)
    ids = cut_tree(tree, n_clusters=[groups]).ravel()
    weights = np.zeros(n)
    for group in range(groups):
        members = ids == group
        inverse = 1/sigma[members]
        weights[members] = inverse / inverse.sum() / groups
    order = leaves_list(tree)
    def risk(series):
        return series.std(ddof=1)*np.sqrt(periods)
    return dict(names=np.array(names)[order], matrix=corr[np.ix_(order, order)],
                weights=weights[order], groups=ids[order]+1, train=len(train), test=len(test),
                vol=risk(test @ weights), equal=risk(test.mean(axis=1)))
