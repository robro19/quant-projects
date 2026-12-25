"""Fixed tests of earlier quarter estimates, concentration limits and forecast calibration."""

import functools
import json
import operator
from pathlib import Path

import numpy as np

from challenge import inventory, options
from external import score, thermal
from mill_test import month
from replication import stock_bands
from research import minimum_variance, ridge

ROOT = Path(__file__).resolve().parent


def mills(data, margin, target=None):
    if any(int(s[1][5:7]) % 3 == 0 for s in data["scenes"]):
        raise ValueError("Image past cutoff")
    obs = thermal(data)
    history = []
    examples = []
    out = []
    reports = [r for r in data["reports"] if not target or r[0] < target]
    for row in [*reports, *([None] if target else [])]:
        d = target if row is None else row[0]
        cutoff = d[:7] + "-01"
        known = [r for r in history if r[1] < cutoff]
        if row is not None:
            d, f, _, sales, gross, _nine = row
            if d >= f or (history and history[-1][0] >= d) or sales <= 0:
                raise ValueError("Invalid quarter")
            actual = 100 * gross / sales if margin else sales / 1e6
            history.append((d, f, actual))
        if len(known) < 4 or d[:7] not in obs:
            continue
        last = known[-1][2]
        prior = [v for e, _, v in known if e[5:7] == d[5:7]]
        if not prior:
            continue

        def price(end):
            return np.array(data["prices"][month(end, 3)])

        steel, scrap = np.log(price(d) / price(known[-1][0]))
        features = np.array(
            [
                last,
                last - np.median([r[2] for r in known[-3:]]),
                last - prior[-1],
                steel,
                steel - scrap,
                obs[d[:7]]["signal"],
            ]
        )
        train = [r for r in examples if r[0] < cutoff]
        if len(train) >= 8 and d >= "2020":
            preds = [
                last
                + ridge(
                    [r[1][:k] for r in train],
                    np.array([r[2] for r in train]),
                    features[:k],
                    12,
                )
                for k in (5, 6)
            ]
            if row is None:
                return [last, *preds]
            out.append((d, "MTUS", actual, last, *preds))
        if row is not None:
            examples.append((f, features, actual - last))
    if target:
        raise ValueError("Insufficient prior history or no usable satellite pair")
    return out


def weights(train, groups):
    # Each sleeve owns 1/5 of capital. Lower volatility stocks receive more capital.
    vol = train.std(axis=0, ddof=1)
    if np.any(vol <= 0) or not np.isfinite(vol).all():
        raise ValueError("Invalid training volatility")
    w = np.zeros(len(vol))
    if sorted(functools.reduce(operator.iadd, groups, [])) != list(range(len(vol))):
        raise ValueError("Incomplete groups")
    for ids in groups:
        z = 1 / vol[ids]
        # Bound deviation from equal weight without breaking sleeve totals.
        z = z / z.mean() - 1
        w[ids] = (1 + z / max(1, 2 * np.max(np.abs(z)))) / len(ids) / len(groups)
    return w


def markets(data):
    panel = data["stocks"]
    names = sorted({n for _, n, *_ in panel})
    dates = sorted({d for d, *_ in panel})
    if [(d, n) for d, n, *_ in panel] != [(d, n) for d in dates for n in names] or any(
        month(dates[i], 1) != dates[i - 1] for i in range(1, len(dates))
    ):
        raise ValueError("Stock alignment")
    groups = [[names.index(n) for n in g] for g in data["groups"].values()]
    r, v = (
        np.array([row[2:] for row in panel])
        .reshape(len(dates), len(names), 2)
        .transpose(2, 0, 1)
        / 100
    )
    previous = np.zeros((3, len(names)))
    portfolios = []
    trail = []
    for t in range(24, len(dates)):
        train = r[t - 24 : t]
        w = np.vstack(
            [
                np.ones(len(names)) / len(names),
                minimum_variance(train, 0.2),
                weights(train, groups),
            ]
        )
        turnover = abs(previous - w).sum(axis=1)
        holdings = w * (1 + r[t])
        gross = holdings.sum(axis=1)
        net = 100 * ((1 - 0.001 * turnover) * gross - 1)
        portfolios.append((dates[t], "", 0.0, *net))
        trail.append(
            {
                "date": dates[t],
                "effective": (1 / (w * w).sum(axis=1)).tolist(),
                "largest": (100 * w.max(axis=1)).tolist(),
                "turnover": (100 * turnover).tolist(),
            }
        )
        previous = holdings / gross[:, None]
    # Pool only settled prior months. Scale both endpoints about the predicted midpoint.
    bands = []
    history = []
    current = []
    for d, n, y, l, h, _, _, a, b in stock_bands(dates, names, r, v):
        if n == names[0]:
            if current:
                history.append(current)
            current = []
            ratio = (
                np.clip(np.quantile(history[-12:], 0.9), 0.8, 1.4)
                if len(history) >= 6
                else 1
            )
        lo = 0.35 * l + 0.65 * a
        hi = 0.35 * h + 0.65 * b
        center = (lo + hi) / 2
        radius = (hi - lo) / 2
        current.append(abs(y - center) / radius)
        if len(history) >= 6:
            bands.append(
                (
                    d,
                    n,
                    y,
                    l,
                    h,
                    lo,
                    hi,
                    max(-100, center - radius * ratio),
                    center + radius * ratio,
                )
            )
    return bands, portfolios, trail


def adjust(rows, span, log):
    errors = []
    out = []
    for d, n, y, naive, _other, p in rows:
        if len(errors) >= span:
            bias = 0.5 * np.median(errors[-span:])
            out.append((d, n, y, naive, p, p * np.exp(bias) if log else p + bias))
        errors.append(np.log(y / p) if log else y - p)
    return out


def build(data):
    result = {"factory": []}
    for margin in (False, True):
        rows = mills(data, margin)
        title = "Early gross margin" if margin else "Early sales"
        s = score(
            "factory",
            rows,
            title,
            "Percentage points" if margin else "USD millions",
            ["Last known", "History + prices", "Early heat"],
            "First two months of each quarter only. Includes fourth quarters derived from annual filings. Earlier publication of the imagery is not assured.",
        )
        s["line"] = "Gross margin (%)" if margin else "Revenue ($ millions)"
        s["early"] = {d: thermal(data)[d[:7]] for d, *_ in rows}
        result["factory"].append(s)
    bands, alloc, trail = markets(data)
    result["paths"] = [
        score(
            "paths",
            bands,
            "Five sectors",
            "Interval score",
            ["Gaussian", "Blended", "Recalibrated"],
            "40 companies. Widths adjust to the prior 6 to 12 months of settled misses. All three methods are scored on the same dates.",
        )
    ]
    s = score(
        "clusters",
        alloc,
        "Five-sector allocation",
        "Annualized volatility (%)",
        ["Equal", "Minimum variance", "Sector limits"],
        "Equal capital per sector. Within each sector, inverse volatility tilts cannot move an allocation more than halfway from equal weight. Costs are 10 bps per dollar traded.",
    )
    s["exposure"] = trail
    result["clusters"] = [s]
    result["oil"] = [
        score(
            "oil",
            adjust(inventory(data["oil"]), 52, False),
            "West Coast storage",
            "Million barrels",
            ["No change", "Ridge", "Adjusted ridge"],
            "PADD 5 weekly changes. The adjustment adds half the median forecast error over the preceding 52 weeks.",
        )
    ]
    result["btc"] = [
        score(
            "btc",
            adjust(options(data["btc"], "2024-03-01"), 60, True),
            "Bitstamp volatility",
            "Volatility points",
            ["Prior day", "HAR + DVOL", "Adjusted HAR"],
            "Daily volatility from consecutive hourly Bitstamp closes. Adjust by half the median log error over the preceding 60 days. The window ends before a gap in the hourly file.",
        )
    ]
    return result


if __name__ == "__main__":
    print(
        json.dumps(
            build(json.loads((ROOT / "data/lead.json").read_text())),
            separators=(",", ":"),
            allow_nan=False,
        )
    )
