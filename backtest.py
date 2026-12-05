"""Close-generated allocation signals executed at the next open."""
from dataclasses import dataclass
from math import isfinite, sqrt
from statistics import mean, stdev

@dataclass(frozen=True)
class Bar:
    date: str
    open: float
    close: float

@dataclass(frozen=True)
class Fill:
    date: str
    shares: float
    price: float
    fee: float

def simulate(bars, signal, cash=10_000, fee_bps=1, slippage_bps=2, *, initial_target=0.0):
    if not all(isfinite(n) for n in (cash, fee_bps, slippage_bps)) or cash <= 0:
        raise ValueError("Expected positive capital and finite costs")
    if not 0 <= fee_bps < 10_000 or not 0 <= slippage_bps < 10_000:
        raise ValueError("Costs must be between zero and 10,000 bps")
    if not 0 <= initial_target <= 1:
        raise ValueError("Initial allocation must be between zero and one")
    shares, target = 0.0, initial_target
    equity, fills, closes = [], [], []
    previous = ""
    fee_rate, slip = fee_bps / 10_000, slippage_bps / 10_000
    for bar in bars:
        if bar.date <= previous or any(not isfinite(p) or p <= 0 for p in (bar.open, bar.close)):
            raise ValueError("Expected increasing dates and positive finite prices")
        previous = bar.date
        # Solve for the requested weight using equity after execution costs.
        target_gap = target * (cash + shares * bar.open) - shares * bar.open
        buying = target_gap > 0
        price = bar.open * (1 + slip if buying else 1 - slip)
        cash_per_share = price * (1 + fee_rate if buying else 1 - fee_rate)
        change = target_gap / (bar.open + target * (cash_per_share - bar.open))
        if abs(change) > 1e-10:
            fee = abs(change) * price * fee_rate
            cash -= change * price + fee
            shares += change
            fills.append(Fill(bar.date, change, price, fee))
        equity.append(cash + shares * bar.close)
        closes.append(bar.close)
        target = signal(tuple(closes))
        if not 0 <= target <= 1:
            raise ValueError("Allocation must be between zero and one")
    return equity, fills

def crossover(fast, slow):
    if not 0 < fast < slow:
        raise ValueError("Expected 0 < fast < slow")
    return lambda closes: float(len(closes) >= slow and mean(closes[-fast:]) > mean(closes[-slow:]))

def metrics(equity, initial=10_000):
    if not equity:
        raise ValueError("At least one equity observation is required")
    peak, drawdown = initial, 0.0
    for value in equity:
        peak = max(peak, value)
        drawdown = min(drawdown, value / peak - 1)
    returns = [value / prior - 1 for prior, value in zip([initial, *equity], equity)]
    volatility = stdev(returns) if len(returns) > 1 else 0
    return {"total_return": equity[-1] / initial - 1,
            "annualized_return": (equity[-1] / initial) ** (252 / len(equity)) - 1,
            "sharpe_zero_rate": sqrt(252) * mean(returns) / volatility if volatility else None,
            "max_drawdown": drawdown}
