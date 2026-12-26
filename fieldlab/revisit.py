"""Locked transfer protocols from REVISIT.md."""

import json
from datetime import date
from itertools import groupby

import numpy as np
from scipy.special import expit, logit

from external import score
from field_models import ROOT, bitcoin, crude, heat, markets


def filtered(series):
    previous = None
    post = None
    for row in series:
        today = date.fromisoformat(row["day"])
        base, _, single = row["p"]
        prior = base
        if previous is not None:
            days = (today - previous).days
            if days <= 0:
                raise ValueError("Non-increasing scene dates")
            if days <= 60:
                prior += (post - base) * 2 ** (-days / 30)
        post = float(expit(logit(prior) + logit(single) - logit(base)))
        previous = today
        yield post


def scenes(original, additional):
    ids = {r[0] for r in original}
    for name, day, count, grid in additional:
        if (
            name in ids
            or day < "2021"
            or day.replace("-", "") != name.split("_")[3]
            or not 0 <= count <= 105**2
            or len(grid) != 441
            or any(v is not None and not np.isfinite(v) for v in grid)
        ):
            raise ValueError("Invalid or repeated scene")
        ids.add(name)
    train = [r for r in original if r[1] < "2020"]
    result = heat(train + additional, multiple=True)
    series = result["series"]
    estimates = list(filtered(series))
    for row, estimate in zip(series, estimates, strict=True):
        row["p"] = [*row["p"][1:], estimate]
    p = np.array([r["p"] for r in series])
    y = np.array([r["active"] for r in series])
    if len(set(y)) != 2:
        raise ValueError("Both phases required")
    hit = (p >= 0.5) == y[:, None]
    rates = [hit[y == k].mean(0) for k in (0, 1)]
    result.update(
        title="Additional overpasses",
        start=series[0]["day"],
        candidates=len(additional),
        models=["Fixed center", "Nine cells", "With history"],
        scores=((p - y[:, None]) ** 2).mean(0).tolist(),
        accuracy=hit.mean(0).tolist(),
        balanced=np.mean(rates, 0).tolist(),
        phases=[
            dict(n=int((y == k).sum()), correct=hit[y == k].sum(0).tolist())
            for k in (0, 1)
        ],
    )
    return result


def corrected(rows, log=False):
    residuals = []
    window = 60 if log else 52
    for d, n, y, base, pred, _ in rows:
        adjust = 0.5 * np.median(residuals[-window:]) if len(residuals) >= window else 0
        revised = pred * np.exp(adjust) if log else pred + adjust
        yield d, n, y, base, pred, revised
        residuals.append(np.log(y / pred) if log else y - pred)


def scaled(bands):
    ratios = []
    for _, group in groupby(bands, key=lambda r: r[0]):
        factor = (
            np.clip(np.quantile(ratios[-12:], 0.9), 0.8, 1.25)
            if len(ratios) >= 12
            else 1
        )
        month = []
        for d, n, y, l, h, _, _, a, b in group:
            if not a < 0 < b:
                raise ValueError("Interval must contain zero")
            yield d, n, y, l, h, a, b, factor * a, factor * b
            month.append(y / (a if y < 0 else b))
        ratios.append(month)


def build(data):
    result = {"oil": [], "btc": []}
    for k, rows in data["gas"].items():
        result["oil"].append(
            score(
                "oil",
                list(corrected(crude(rows))),
                ("East" if k == "1" else "Gulf") + " Coast gasoline",
                "Million barrels",
                ["No change", "Ridge", "Adjusted"],
                "Transfer to weekly gasoline inventories. The adjustment adds half the median error over 52 earlier forecasts. Dates refer to stock measurements, before publication.",
            )
        )
    for k, rows in data["btc"].items():
        result["btc"].append(
            score(
                "btc",
                list(corrected(bitcoin(rows), True)),
                k.replace("_", " "),
                "Volatility points",
                ["Log HAR", "With DVOL", "Adjusted"],
                "Next-day volatility from hourly closes. The correction uses half the median log error over 60 earlier predictions. Gaps exclude incomplete lookbacks.",
            )
        )
    bands, alloc, details = markets(data["funds"], risk_cap=0.15)
    result["paths"] = [
        score(
            "paths",
            list(scaled(bands)),
            "Vanguard ranges",
            "Interval score",
            ["Gaussian", "Zero drift blend", "Scaled blend"],
            "24 funds. After 12 months of errors, scale each range by the trailing 90th percentile of returns relative to the matching side of the range, limited to 80–125%.",
        )
    ]
    portfolio = score(
        "clusters",
        alloc,
        "Vanguard allocation",
        "Annualized volatility (%)",
        ["Equal", "30% cap", "15% cap"],
        "24 funds with overlapping exposures. Both optimizers use 24 prior months and 20% covariance shrinkage. Costs include entry and rebalancing at 10 basis points per dollar.",
    )
    portfolio["exposure"] = details
    result["clusters"] = [portfolio]
    return result


def read(name):
    return json.loads((ROOT / "data" / name).read_text())


if __name__ == "__main__":
    out = build(read("markets2.json"))
    out["factory"] = scenes(read("granite.json"), read("revisit.json"))
    print(json.dumps(out, allow_nan=False, separators=(",", ":")))
