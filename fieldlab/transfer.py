"""Fixed transfer tests. Fit only with observations available before each target."""

import argparse
import csv
import json
from datetime import date
from pathlib import Path

import numpy as np

from replication import interval_score, stock_bands
from research import minimum_variance, ridge

BASE = Path(__file__).resolve().parent
LABELS = {
    "factory": (
        "Metals earnings",
        "USD / share",
        ["Last filing", "Three-report median", "Shrunk EPS"],
        "Eight metals firms. Tests the earnings baseline only. No satellite data enter this comparison.",
    ),
    "oil": (
        "Brent weekly volatility",
        "Volatility points",
        ["Last available", "13-week median", "Log HAR"],
        "Daily Brent spot returns, with an extra reporting week. This measures risk and cannot establish a tank signal.",
    ),
    "paths": (
        "Industry return ranges",
        "Interval score",
        ["GBM", "Adaptive", "Blended range"],
        "30 US industries. A 90% range pays a penalty for both width and missed observations.",
    ),
    "clusters": (
        "Industry portfolio risk",
        "Annualized %",
        ["Equal weight", "Minimum variance", "Risk blend"],
        "30 industries with 10 basis points charged per dollar traded. The blend puts one quarter in inverse volatility.",
    ),
    "btc": (
        "Bitcoin weekly volatility",
        "Volatility points",
        ["Previous week", "13-week median", "Log HAR"],
        "Coinbase daily returns before the Deribit study. No options data or directional bets.",
    ),
}


def earnings(rows):
    result = []
    for d, n, issued, value, _ in rows:
        prev = [r[3] for r in rows if r[1] == n and r[0] < d and r[2] < d]
        if d < "2018" or len(prev) < 6:
            continue
        last = prev[-1]
        median = np.median(prev[-3:])
        # Reduce single-report shocks without discarding recent information.
        result.append((d, n, value, last, median, 0.7 * last + 0.3 * median))
    return result


def risk(rows, start, delay):
    dates = [date.fromisoformat(r[0]) for r in rows]
    values = np.array([r[1] for r in rows])
    if np.any(values <= 0) or not np.isfinite(values).all():
        raise ValueError("Invalid risk")
    logs = np.log(values)
    history = []
    result = []
    for i in range(13 + delay, len(rows)):
        t = i - delay
        if (dates[i] - dates[t - 13]).days != 7 * (13 + delay):
            continue
        x = np.array([logs[t - 1], logs[t - 4 : t].mean(), logs[t - 13 : t].mean()])
        train = [r for r in history if r[0] < t][-260:]
        if rows[i][0] >= start and len(train) >= 78:
            pred = ridge([r[1] for r in train], np.array([r[2] for r in train]), x, 12)
            result.append(
                (
                    rows[i][0],
                    "",
                    values[i],
                    values[t - 1],
                    np.median(values[t - 13 : t]),
                    np.exp(pred),
                )
            )
        history.append((i, x, logs[i]))
    return result


def equities(panel):
    dates, r, v = zip(*panel["months"], strict=True)
    r = np.array(r)
    bands = []
    for d, n, y, l, h, _, _, a, b in stock_bands(dates, panel["names"], r, np.array(v)):
        if d >= "2000":
            bands.append(
                (d, n, y, l, h, a, b, 0.35 * l + 0.65 * a, 0.35 * h + 0.65 * b)
            )
    portfolio = []
    prev = np.zeros((3, r.shape[1]))
    for i, d in enumerate(dates):
        if d < "2000":
            continue
        train = r[i - 36 : i]
        mv = minimum_variance(train, 0.2)
        inv = 1 / train.std(axis=0)
        w = np.vstack(
            [np.ones(len(mv)) / len(mv), mv, 0.75 * mv + 0.25 * inv / inv.sum()]
        )
        cost = 0.001 * abs(w - prev).sum(axis=1)
        holdings = w * (1 + r[i])
        gross = holdings.sum(axis=1)
        prev = holdings / gross[:, None]
        portfolio.append((d, "", 0, *((gross * (1 - cost) - 1) * 100)))
    return bands, portfolio


def summarize(key, rows):
    title, unit, models, note = LABELS[key]
    a = np.array([r[2:] for r in rows])
    if not np.isfinite(a).all():
        raise ValueError(key)
    if key == "paths":
        low, high = a[:, 1::2], a[:, 2::2]
        errors = interval_score(a[:, :1], low, high)
    elif key == "clusters":
        errors = a[:, 1:]
    else:
        errors = abs(a[:, :1] - a[:, 1:])

    def score(z):
        return (
            z.std(axis=0, ddof=1) * np.sqrt(12) if key == "clusters" else z.mean(axis=0)
        )

    groups = {}
    years = {}
    for j, (d, *_) in enumerate(rows):
        period = d[:4] + str((int(d[5:7]) - 1) // 3) if key == "factory" else d
        groups.setdefault(period, []).append(j)
        years.setdefault(d[:4], []).append(j)
    groups = list(groups.values())
    count = len(groups)
    block = 8 if key in ("oil", "btc") else 3
    rng = np.random.default_rng(917)
    # Precompute each period's contribution so repeated firms stay together.
    totals = np.array([errors[g].sum(axis=0) for g in groups])
    sizes = np.array([len(g) for g in groups])
    deltas = []
    for starts in rng.integers(count, size=(2000, (count + block - 1) // block)):
        idx = ((starts[:, None] + np.arange(block)) % count).flatten()[:count]
        if key == "clusters":
            s = score(errors[idx])
        else:
            s = totals[idx].sum(axis=0) / sizes[idx].sum()
        deltas.append(s[:2] - s[2])
    result = {
        "title": title,
        "unit": unit,
        "models": models,
        "note": note,
        "start": rows[0][0],
        "end": rows[-1][0],
        "n": len(rows),
        "periods": count,
        "scores": score(errors).tolist(),
        "by_year": {y: score(errors[ii]).tolist() for y, ii in years.items()},
        "ci": np.quantile(deltas, [0.025, 0.975], axis=0).T.tolist(),
    }
    if key == "paths":
        result["coverage"] = (
            ((a[:, :1] >= low) & (a[:, :1] <= high)).mean(axis=0).tolist()
        )
    return result


def export_rows(folder, studies):
    folder.mkdir(parents=True, exist_ok=False)
    for key, rows in studies.items():
        names = LABELS[key][2]
        if key == "paths":
            names = [
                model + " " + bound for model in names for bound in ["low", "high"]
            ]
        with (folder / (key + ".csv")).open("x", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(
                ["date", "symbol", "cash" if key == "clusters" else "actual", *names]
            )
            writer.writerows(rows)


def build(folder=None):
    raw = json.loads((BASE / "data/transfer.json").read_text())
    paths, port = equities(raw["industries"])
    studies = {
        "factory": earnings(raw["eps"]),
        "oil": risk(raw["brent"], "2000", 1),
        "paths": paths,
        "clusters": port,
        "btc": risk(raw["bitcoin"], "2017", 0),
    }
    if folder is not None:
        export_rows(folder, studies)
    return {k: summarize(k, v) for k, v in studies.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--rows",
        type=Path,
        help="Export forecasts to a new directory without editing the dashboard",
    )
    args = parser.parse_args()
    results = build(args.rows)
    if args.rows is None:
        (BASE / "transfer.json").write_text(
            json.dumps(results, allow_nan=False, indent=2) + "\n"
        )
