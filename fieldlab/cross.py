"""Geographic and international tests specified in CROSS.md."""

import json
from datetime import date
import numpy as np
from scipy.special import expit

from external import score
from field_models import active, bitcoin, crude, logistic, markets
from revisit import filtered, read


def contrast(grid):
    values = np.array(grid, float)
    if values.shape != (441,) or np.isinf(values).any():
        raise ValueError("Bad grid")
    valid = np.flatnonzero(np.isfinite(values))
    if len(valid) < 9:
        raise ValueError("Insufficient clear cells")
    ids = valid[np.argsort(-values[valid], kind="stable")[:9]]
    return float(values[ids].mean() - np.quantile(values[valid], 0.9)), ids.tolist()


def operating(day):
    if "2013-04" <= day[:7] <= "2019-06":
        return 1
    if "2023-01" <= day[:7] <= "2026-11":
        return 0
    raise ValueError("Outside reference windows")


def transfer(source, target):
    train = [
        (contrast(g)[0], active(d))
        for _, d, n, g in source
        if d < "2020" and n >= 0.7 * 105**2
    ]
    x, y = np.array(train).T
    _, (center, scale, b0, b1) = logistic(x, y)
    base = float(y.mean())
    records = []
    last = ""
    for name, day, n, grid in target:
        date.fromisoformat(day)
        if (
            day[:7] <= last
            or name.split("_")[3] != day.replace("-", "")
            or not 0 <= n <= 105**2
        ):
            raise ValueError("Inconsistent monthly scene")
        last = day[:7]
        label = operating(day)
        if n < 0.7 * 105**2:
            continue
        level, ids = contrast(grid)
        p = float(expit(b0 + b1 * (level - center) / scale))
        records.append(
            dict(day=day, active=label, selected=ids, signal=level, p=[base, base, p])
        )
    for r, post in zip(records, list(filtered(records)), strict=True):
        r["p"] = [base, r["p"][2], post]
    actual = np.array([r["active"] for r in records])
    if len(set(actual)) != 2:
        raise ValueError("Both phases required")
    p = np.array([r["p"] for r in records])
    hit = (p >= 0.5) == actual[:, None]
    return dict(
        title="Zug Island transfer",
        start=records[0]["day"],
        train=len(train),
        n=len(records),
        candidates=len(target),
        models=["Training rate", "Hot cells", "With history"],
        selected=[],
        series=records,
        scores=((p - actual[:, None]) ** 2).mean(0).tolist(),
        accuracy=hit.mean(0).tolist(),
        balanced=np.mean([hit[actual == i].mean(0) for i in (0, 1)], 0).tolist(),
        phases=[
            dict(n=int((actual == i).sum()), correct=hit[actual == i].sum(0).tolist())
            for i in (0, 1)
        ],
    )


def seasonal(rows):
    errors = []
    for d, n, y, base, p, _ in rows:
        adjustment = (
            0.5 * np.mean([errors[-k] for k in (52, 104, 156)])
            if len(errors) >= 156
            else 0
        )
        yield d, n, y, base, p, p + adjustment
        errors.append(y - p)


def intervals(rows):
    for d, n, y, l, h, _, _, a, b in rows:
        factor = np.sqrt((100 + h) / (100 + l))
        yield d, n, y, l, h, a, b, (a + 100 * (1 / factor - 1)) / 2, (
            b + 100 * (factor - 1)
        ) / 2


def build(data):
    out = {k: [] for k in ("oil", "btc", "paths", "clusters")}
    for k, rows in data["oil"].items():
        out["oil"].append(
            score(
                "oil",
                list(seasonal(crude(rows))),
                ("East" if k == "1" else "Gulf") + " Coast distillate",
                "Million barrels",
                ["No change", "Ridge", "Seasonal"],
                "Weekly distillate stocks. The final forecast adds half the average ridge error from 52, 104 and 156 weeks ago. Reference dates precede publication.",
            )
        )
    for k, rows in data["btc"].items():
        out["btc"].append(
            score(
                "btc",
                bitcoin(rows, weekend=True),
                "Bitcoin in " + k,
                "Volatility points",
                ["HAR", "With DVOL", "Weekend"],
                "Binance hourly closes in local currency. The last regression adds a Saturday or Sunday indicator. These returns also reflect currency risk.",
            )
        )
    for k, rows in data["equity"].items():
        bands, alloc, details = markets(rows, half_life=12)
        out["paths"].append(
            score(
                "paths",
                list(intervals(bands)),
                k + " size and value ranges",
                "Interval score",
                ["Gaussian", "Zero drift blend", "Midpoint"],
                "25 size and book-to-market portfolios. Midpoint places half the weight on the zero-drift blend and half on a zero-drift Gaussian range.",
            )
        )
        result = score(
            "clusters",
            alloc,
            k + " allocation",
            "Annualized volatility (%)",
            ["Equal", "Minimum variance", "Recent weights"],
            "25 research portfolios. The last optimizer halves observation weights every 12 months. Both use 24 months, 20% shrinkage and a 30% cap. Costs are 10 basis points per dollar traded.",
        )
        result["exposure"] = details
        out["clusters"].append(result)
    return out


if __name__ == "__main__":
    result = build(read("cross.json"))
    result["factory"] = transfer(read("granite.json"), read("zug.json"))
    print(json.dumps(result, allow_nan=False, separators=(",", ":")))
