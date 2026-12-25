"""Matched two-mill test and four independent data transfers. See OHIO.md."""

import itertools
import json
from datetime import date
from pathlib import Path

import numpy as np

from challenge import inventory, options, timeline
from mill_test import month
from replication import allocations, stock_bands
from research import minimum_variance, ridge
from transfer import summarize

BASE = Path(__file__).resolve().parent


def thermal(data):
    ids = set()
    quarters = {}
    for name, day, *zones in data["scenes"]:
        date.fromisoformat(day)
        if name in ids or day.replace("-", "") != name.split("_")[3] or len(zones) != 4:
            raise ValueError("Inconsistent scene")
        ids.add(name)
        if any(
            not 0 <= n <= 709 or (n and (v is None or not 0 < v < 65536))
            for n, v in zones
        ):
            raise ValueError("Invalid pixel count or temperature")
        if min(n for n, _ in zones) < 426:
            continue
        key = day[:4] + "-" + str(3 * ((int(day[5:7]) + 2) // 3)).zfill(2)
        values = [0.00341802 * (zones[i][1] - zones[i + 1][1]) for i in (0, 2)]
        quarters.setdefault(key, []).append(values)
    out = {}
    seasons = {}
    for k, samples in sorted(quarters.items()):
        level = np.median(samples, axis=0)
        prior = seasons.setdefault(k[-2:], [])
        anomaly = (
            np.clip(level - np.median(prior, axis=0), -10, 10) if prior else np.zeros(2)
        )
        out[k] = {
            "scenes": len(samples),
            "sites": level.tolist(),
            "signal": float(anomaly.mean()),
            "years": len(prior),
        }
        prior.append(level)
    return out


def mill(data, margin):
    quarters = thermal(data)
    training = []
    history = []
    records = []
    for d, filed, _, sales, gross, eps in data["reports"]:
        if d >= filed or (history and history[-1][0] >= d) or sales <= 0:
            raise ValueError("Invalid filing or order")
        y = 100 * gross / sales if margin else eps
        old = [r for r in history if r[1] < d]
        history.append((d, filed, y))
        if len(old) < 3 or d[:7] not in quarters:
            continue
        q = quarters[d[:7]]
        last = old[-1][2]

        def price(end):
            return np.array(data["prices"][month(end, 2)])

        steel, scrap = np.log(price(d) / price(old[-1][0]))
        features = np.array(
            [
                last,
                last - np.median([r[2] for r in old[-3:]]),
                steel,
                steel - scrap,
                q["signal"],
            ]
        )
        prior = [r for r in training if r[0] < d]
        if len(prior) >= 6 and d >= "2020":
            pred = [
                last
                + ridge(
                    [r[1][:k] for r in prior],
                    np.array([r[2] for r in prior]),
                    features[:k],
                    12,
                )
                for k in [4, 5]
            ]
            records.append((d, "MTUS", y, last, *pred))
        training.append((filed, features, y - last))
    return records


def health(rows, diversified=False):
    names = sorted({r[1] for r in rows})
    dates = sorted({r[0] for r in rows})
    if [(d, n) for d, n, *_ in rows] != [(d, n) for d in dates for n in names] or any(
        month(b, 1) != a for a, b in itertools.pairwise(dates)
    ):
        raise ValueError("Incomplete equity panel")
    r, v = (
        np.array([x[2:] for x in rows])
        .reshape(len(dates), len(names), 2)
        .transpose(2, 0, 1)
        / 100
    )
    if np.any(r <= -1) or np.any(v <= 0):
        raise ValueError("Invalid equity data")
    bands = []
    for d, n, y, l, h, _, _, a, b in stock_bands(dates, names, r, v):
        bands.append((d, n, y, l, h, a, b, 0.35 * l + 0.65 * a, 0.35 * h + 0.65 * b))
    if not diversified:
        return bands, allocations(dates, r)
    # A separate test following the healthcare failure. Trade from drifted weights.
    equal = np.full(len(names), 1 / len(names))
    previous = np.zeros((3, len(names)))
    portfolio = []
    for t in range(24, len(dates)):
        mv = minimum_variance(r[t - 24 : t], 0.2)
        w = np.array([equal, mv, 0.5 * (equal + mv)])
        turnover = np.abs(w - previous).sum(axis=1)
        held = w * (1 + r[t])
        gross = held.sum(axis=1)
        previous = held / gross[:, None]
        net = 100 * (gross * (1 - 0.001 * turnover) - 1)
        portfolio.append((dates[t], "", 0.0, *net))
    return bands, portfolio


def score(key, records, title, unit, models, note):
    s = summarize(key, records)
    if s["periods"] < 12:
        raise ValueError("Too few matched periods")
    s.update(
        title=title, unit=unit, models=models, note=note, series=timeline(key, records)
    )
    return s


def build(data):
    result = {"factory": []}
    q = thermal(data)
    for margin in [False, True]:
        rows = mill(data, margin)
        label = "Gross margin" if margin else "EPS"
        s = score(
            "factory",
            rows,
            "Metallus · " + label,
            "Percentage points" if margin else "USD per share",
            ["Last report", "History + prices", "Two mills"],
            "Faircrest and Harrison in Ohio. Both regressions use identical filings and price controls. Only the last adds local temperature anomalies. Select a report to inspect the satellite readings.",
        )
        s["line"] = "Gross margin (%)" if margin else "Diluted earnings per share ($)"
        s["thermal"] = {d: q[d[:7]] for d, *_ in rows}
        result["factory"].append(s)
    bands, port = health(data["health"])
    gulf = [(d, "PADD 3", *r) for d, _, *r in inventory(data["gulf"])]
    result["oil"] = [
        score(
            "oil",
            gulf,
            "Gulf Coast stocks",
            "Million barrels",
            ["No change", "Four-week drift", "Storage ridge"],
            "Weekly PADD 3 changes. The ridge specification transfers from Cushing. Publication delays reduce the actual forecast horizon.",
        )
    ]
    result["paths"] = [
        score(
            "paths",
            bands,
            "Healthcare ranges",
            "Interval score",
            ["Gaussian", "Adaptive", "Blended range"],
            "20 healthcare stocks. Monthly coverage is plotted against 90%. Scores penalize wide ranges and missed returns.",
        )
    ]
    result["clusters"] = [
        score(
            "clusters",
            port,
            "Healthcare portfolios",
            "Annualized volatility (%)",
            ["Equal", "Five clusters", "Minimum variance"],
            "24 months of trailing returns. Costs include opening positions and trading from drifted weights at 10 basis points per dollar. The chart shows cumulative growth, the table measures risk.",
        )
    ]
    result["btc"] = [
        score(
            "btc",
            options(data["gemini"], "2024-03-01"),
            "Gemini volatility",
            "Volatility points",
            ["Prior day", "Log HAR", "HAR + DVOL"],
            "Gemini hourly BTC/USD returns with the prior Deribit DVOL close. The exchange is new. The calendar dates and implied volatility series overlap earlier tests.",
        )
    ]
    utility, diversified = health(data["utilities"], True)
    result["paths"].append(
        score(
            "paths",
            utility,
            "Utility ranges",
            "Interval score",
            ["Gaussian", "Adaptive", "Blended range"],
            "A second group of 20 stocks. Identical interval rules and dates to the healthcare test.",
        )
    )
    result["clusters"].append(
        score(
            "clusters",
            diversified,
            "Utility portfolios",
            "Annualized volatility (%)",
            ["Equal", "Minimum variance", "50/50 blend"],
            "After the healthcare comparison, a separate test mixes minimum variance and equal weights equally at each rebalance. All three strategies pay the same cost rate.",
        )
    )
    return result


if __name__ == "__main__":
    print(
        json.dumps(
            build(json.loads((BASE / "data/external.json").read_text())),
            allow_nan=False,
            separators=(",", ":"),
        )
    )
