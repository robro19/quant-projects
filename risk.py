"""Historical portfolio risk and inverse-volatility allocation."""
from math import ceil, isfinite, sqrt
from statistics import correlation, covariance, mean, stdev

def risk_model(assets, confidence=0.95, capital=10_000):
    if not assets or not 0 < confidence < 1 or not isfinite(capital) or capital <= 0:
        raise ValueError("Expected assets, positive capital, and confidence between zero and one")
    counts = {len(series) for series in assets.values()}
    if len(counts) != 1 or min(counts) < 2:
        raise ValueError("Series must be date-aligned and contain at least two returns")
    if any(not isfinite(value) or value < -1 for series in assets.values() for value in series):
        raise ValueError("Invalid simple return")
    volatility = {name: stdev(series) for name, series in assets.items()}
    if min(volatility.values()) == 0:
        raise ValueError("Each asset needs nonzero volatility")
    normalization = sum(1 / value for value in volatility.values())
    weights = {name: 1 / (value * normalization) for name, value in volatility.items()}
    portfolio = [sum(weights[name] * assets[name][i] for name in assets)
                 for i in range(min(counts))]
    losses = sorted(-value for value in portfolio)
    tail_size = max(1, ceil(round((1 - confidence) * len(losses), 12)))
    tail = losses[-tail_size:]
    equal_weight = [mean(series[i] for series in assets.values()) for i in range(min(counts))]
    portfolio_vol = stdev(portfolio)
    risk_share = {name: weights[name] * covariance(series, portfolio) / portfolio_vol**2
                  for name, series in assets.items()} if portfolio_vol else None
    return {"weights": weights, "variance_contribution_share": risk_share,
            "equal_weight_annualized_volatility": stdev(equal_weight) * sqrt(252), "position_dollars": {name: weight * capital for name, weight in weights.items()},
            "correlation": {a: {b: correlation(assets[a], assets[b]) for b in assets} for a in assets},
            "annualized_volatility": portfolio_vol * sqrt(252),
            "historical_var_dollars": tail[0] * capital,
            "historical_expected_shortfall_dollars": mean(tail) * capital,
            "tail_observations": tail_size}
