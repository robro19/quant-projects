"""Comparisons on extra targets and periods. Keep December forecasts immutable."""

import csv
import json
from datetime import date
from pathlib import Path

import numpy as np

from forward import bounds
from replication import load
from research import minimum_variance, ridge
from transfer import summarize

ROOT = Path(__file__).resolve().parent
META = {
    "factory": (
        "Quarterly sales change",
        "Percentage points",
        ["Flat", "Sales history", "History + heat"],
        "Matched 10-Q sales and satellite observations. This estimates sales growth since the last reported quarter, not EPS.",
    ),
    "oil": (
        "Cushing inventory change",
        "Million barrels",
        ["No change", "4-week drift", "Storage ridge"],
        "Forecast the next EIA inventory change after the previous weekly release. The model uses local and national stocks. It has no roof imagery input.",
    ),
    "paths": (
        "Industry return ranges",
        "Interval score",
        ["Adaptive", "Prior blend", "Local tails"],
        "Target coverage is 90%. Local tails mix industry-specific and pooled quantiles. A lower score rewards narrower ranges and penalizes misses.",
    ),
    "clusters": (
        "Portfolio volatility",
        "Annualized %",
        ["Equal", "36-month MV", "60-month MV"],
        "Long-only minimum variance with a 30% cap. Includes 10 basis points on purchases and sales. The score measures risk, not profit.",
    ),
    "btc": (
        "Next-day Bitcoin risk",
        "Volatility points",
        ["Prior day", "Log HAR", "HAR + DVOL"],
        "A matched comparison isolates the contribution of the closing options index. The target is realized volatility, not price direction.",
    ),
}


def continuous(days, step):
    if not all(
        (date.fromisoformat(b) - date.fromisoformat(a)).days == step
        for a, b in zip(days, days[1:])
    ):
        raise ValueError("Missing or duplicate observation")


def sales(facts, rows):
    values = {a: v for a, _, v in facts}
    result = []
    for name in sorted({r["symbol"] for r in rows}):
        seen = []
        train = []
        temps = []
        for r in sorted(
            (r for r in rows if r["symbol"] == name), key=lambda r: r["end"]
        ):
            end = r["end"]
            value = values[r["accession"]]
            known = [v for d, v in seen if d < end]
            seen.append((r["filed"], value))
            if not r["scene"]:
                continue
            if not r["start"] <= r["captured"] <= end:
                raise ValueError("Invalid date")
            heat = 0.00341802 * (float(r["plant_dn"]) - float(r["control_dn"]))
            season = int(end[5:7])
            prior = [h for m, h in temps if m == season]
            temps.append((season, heat))
            if not prior or len(known) < 4:
                continue
            x = np.array(
                [
                    np.log(known[-1] / known[-2]),
                    np.log(known[-1] / np.median(known[-4:])),
                    np.sin(season * np.pi / 6),
                    np.cos(season * np.pi / 6),
                    np.clip(heat - np.median(prior), -10, 10),
                ]
            )
            y = 100 * (value / known[-1] - 1)
            eligible = [p for p in train if p[0] < end]
            if end >= "2021" and len(eligible) >= 6:
                preds = [
                    ridge(
                        [p[1][:k] for p in eligible],
                        np.array([p[2] for p in eligible]),
                        x[:k],
                        18,
                    )
                    for k in (4, 5)
                ]
                result.append((end, name, y, 0, *preds))
            train.append((r["filed"], x, y))
    return sorted(result)


def inventory(rows):
    days, c, n = zip(*rows, strict=True)
    continuous(days, 7)
    c = np.array(c) / 1000
    n = np.array(n) / 1000 - c
    x = []
    y = []
    result = []
    for t in range(53, len(c)):
        lag = c[t - 1]
        drift = (lag - c[t - 5]) / 4
        f = [
            lag - c[t - 2],
            drift,
            lag - c[t - 14],
            lag - c[t - 53],
            lag,
            np.mean(n[t - 4 : t]) - np.mean(n[t - 8 : t - 4]),
            n[t - 1] - n[t - 2],
            np.cos(t * 2 * np.pi / 52.18),
            np.sin(t * 2 * np.pi / 52.18),
        ]
        change = c[t] - lag
        if days[t] >= "2015":
            pred = ridge(x[-260:], np.array(y[-260:]), np.array(f), 40)
            result.append((days[t], "Cushing", change, 0, drift, pred))
        x.append(f)
        y.append(change)
    return result


def options(rows):
    days, r, iv = zip(*rows, strict=True)
    continuous(days, 1)
    log = np.log(r)
    features = []
    result = []
    for t in range(30, len(rows)):
        x = np.array(
            [
                log[t - 1],
                log[t - 7 : t].mean(),
                log[t - 30 : t].mean(),
                np.log(iv[t - 1]),
            ]
        )
        if days[t] >= "2026-11-01":
            preds = [
                np.exp(
                    ridge(np.array(features[-365:])[:, :k], log[t - 365 : t], x[:k], 10)
                )
                for k in (3, 4)
            ]
            result.append((days[t], "BTC", r[t], r[t - 1], *preds))
        features.append(x)
    return result


def markets(panel):
    dates, values, vol = zip(*panel["months"], strict=True)
    r, v = np.array(values), np.array(vol)
    bands = []
    port = []
    prev = np.zeros((3, r.shape[1]))
    for t, d in enumerate(dates):
        if d < "1940-02":
            continue
        # Use data through t-2 to mirror the forecast archive.
        train = r[: t - 1]
        lv = np.log(v[: t - 1])
        existing = bounds(train, v[: t - 1])
        rolling = np.lib.stride_tricks.sliding_window_view(lv, 6, axis=0).mean(axis=-1)
        scale = np.exp(0.5 * (rolling + lv[5:])) / np.sqrt(12)
        residual = np.log1p(train[7:]) / scale[:-2]
        levels = [0.05, 0.95]
        q = 0.75 * np.quantile(residual, levels)[:, None] + 0.25 * np.quantile(
            residual[-120:], levels, axis=0
        )
        local = 100 * np.expm1(q * scale[-1])
        for j, name in enumerate(panel["names"]):
            bands.append((d, name, 100 * r[t, j], *existing[j, 2:], *local[:, j]))
        w = np.vstack(
            [
                np.full(r.shape[1], 1 / r.shape[1]),
                minimum_variance(train[-36:], 0.2),
                minimum_variance(train[-60:], 0.4),
            ]
        )
        cost = 0.001 * abs(w - prev).sum(axis=1)
        positions = w * (1 + r[t])
        gross = positions.sum(axis=1)
        prev = positions / gross[:, None]
        port.append((d, "", 0, *((gross * (1 - cost) - 1) * 100)))
    return bands, port


def build():
    x = json.loads((ROOT / "data/challenge.json").read_text())
    with (ROOT / "data/validation/btc.csv").open() as f:
        old = [[r["date"], float(r["rv"]), float(r["dvol"])] for r in csv.DictReader(f)]
    paths, clusters = markets(x["industry"])
    studies = {
        "factory": sales(x["sales"], load("mills.csv")),
        "oil": inventory(x["oil"]),
        "paths": paths,
        "clusters": clusters,
        "btc": options(old + x["btc"]),
    }
    results = {}
    for k, records in studies.items():
        stats = summarize(k, records)
        stats["title"], stats["unit"], stats["models"], stats["note"] = META[k]
        results[k] = stats
    return results


if __name__ == "__main__":
    print(json.dumps(build(), allow_nan=False, indent=2))
