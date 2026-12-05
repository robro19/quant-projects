"""European call and put pricing under geometric Brownian motion."""
from math import erf, exp, isfinite, log, sqrt
from random import Random
from statistics import mean, stdev

def validate(spot, strike, rate, vol, years, kind):
    if (not all(map(isfinite, (spot, strike, rate, vol, years)))
            or min(spot, strike) <= 0 or min(vol, years) < 0 or kind not in ("call", "put")):
        raise ValueError("Invalid option parameters")

def black_scholes(spot, strike, rate, vol, years, kind="call"):
    validate(spot, strike, rate, vol, years, kind)
    discounted = strike * exp(-rate * years)
    if vol == 0 or years == 0:
        return max(spot - discounted if kind == "call" else discounted - spot, 0)
    scale = vol * sqrt(years)
    d1 = (log(spot / strike) + (rate + vol**2 / 2) * years) / scale
    d2 = d1 - scale
    def cdf(x):
        return 0.5 * (1 + erf(x / sqrt(2)))
    if kind == "call":
        return spot * cdf(d1) - discounted * cdf(d2)
    return discounted * cdf(-d2) - spot * cdf(-d1)

def monte_carlo(spot, strike, rate, vol, years, kind="call", paths=10_000, seed=42):
    validate(spot, strike, rate, vol, years, kind)
    if paths < 2:
        raise ValueError("At least two paths are required")
    rng = Random(seed)
    drift = (rate - vol**2 / 2) * years
    scale = vol * sqrt(years)
    discount = exp(-rate * years)
    sign = 1 if kind == "call" else -1
    payoffs = []
    for _ in range(paths):
        terminal = spot * exp(drift + scale * rng.gauss(0, 1))
        payoffs.append(discount * max(sign * (terminal - strike), 0))
    estimate = mean(payoffs)
    error = stdev(payoffs) / sqrt(paths)
    return {"estimate": estimate, "standard_error": error,
            "ci95": [estimate - 1.96 * error, estimate + 1.96 * error]}
