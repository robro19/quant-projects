"""Build the December 25 forecast archive and a separate historical replay."""

import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from replication import panel
from research import minimum_variance, ridge
from transfer import summarize

BASE = Path(__file__).resolve().parent
ISSUE = "2026-12-25"
WEEK = "2027-01-03"
MONTH = "2027-01"


def earnings_model(values):
    last = values[-1]
    middle = np.median(values[-3:])
    return [last, middle, 0.7 * last + 0.3 * middle]


def filing_test(rows):
    forecasts = {}
    replay = []
    for symbol in sorted({r[1] for r in rows if r[0] >= "2026"}):
        history = [r for r in rows if r[1] == symbol and r[2] < ISSUE]
        for end, _, _, value, _ in history:
            if end < "2026":
                continue
            prior = [r[3] for r in history if r[2] < end]
            if len(prior) >= 6:
                replay.append((end, symbol, value, *earnings_model(prior)))
        forecasts[symbol] = earnings_model([r[3] for r in history])
    return sorted(replay), forecasts


def weekly_model(rows, start):
    """Use a full reporting week between the last feature and target week."""
    dates = [date.fromisoformat(d) for d, _ in rows]
    y = np.array([v for _, v in rows])
    if (
        dates != sorted(set(dates))
        or dates[-1] + timedelta(days=14) != date.fromisoformat(WEEK)
        or not np.isfinite(y).all()
        or min(y) <= 0
    ):
        raise ValueError("Invalid weekly snapshot")
    z = np.log(y)
    history = []
    replay = []
    # Each origin uses that week's close and forecasts two Sundays ahead.
    for i in range(12, len(y)):
        if (dates[i] - dates[i - 12]).days != 84:
            continue
        x = [z[i], z[i - 3 : i + 1].mean(), z[i - 12 : i + 1].mean()]
        target = dates[i] + timedelta(days=14)
        train = [r for r in history if r[0] <= i][-260:]
        if str(target) >= start and len(train) >= 78:
            pred = np.exp(
                ridge(
                    [r[1] for r in train],
                    np.array([r[2] for r in train]),
                    np.array(x),
                    12,
                )
            )
            guesses = [y[i], np.median(y[i - 12 : i + 1]), pred]
            if str(target) == WEEK:
                return replay, guesses
        if i + 2 < len(y) and dates[i + 2] == target:
            if str(target) >= start and len(train) >= 78:
                replay.append((str(target), "", y[i + 2], *guesses))
            history.append((i + 2, x, z[i + 2]))
    raise ValueError("Missing recent weekly observations")


def bounds(r, v):
    # Standardize each historical target with volatility ending two months earlier.
    logs = np.log1p(r)
    lv = np.log(v)
    rolling = np.lib.stride_tricks.sliding_window_view(lv, 6, axis=0).mean(axis=-1)
    scales = np.exp(0.5 * (lv[5:] + rolling)) / np.sqrt(12)
    quant = np.quantile(logs[7:] / scales[:-2], [0.05, 0.95])
    hist = logs[-24:]
    mid = hist.mean(axis=0)
    half = hist.std(axis=0, ddof=1) * 1.644853627
    gbm = np.expm1([mid - half, mid + half]) * 100
    adaptive = np.expm1(quant[:, None] * scales[-1]) * 100
    return np.vstack([gbm, adaptive, 0.35 * gbm + 0.65 * adaptive]).T


def weights(r):
    train = r[-36:]
    mv = minimum_variance(train, 0.2)
    inv = 1 / train.std(axis=0)
    return np.vstack(
        [np.full(len(mv), 1 / len(mv)), mv, 0.75 * mv + 0.25 * inv / inv.sum()]
    )


def old_market(panel_data):
    dates, values, vol = zip(*panel_data["months"], strict=True)
    r, v = np.array(values), np.array(vol)
    intervals, net = [], []
    prior = np.zeros((3, r.shape[1]))
    for t, month in enumerate(dates):
        if month < "1975":
            continue
        bands = bounds(r[: t - 1], v[: t - 1])
        for j, n in enumerate(panel_data["names"]):
            intervals.append((month, n, 100 * r[t, j], *bands[j]))
        w = weights(r[: t - 1])
        # Charge rebalancing against the actual drifted holdings at entry.
        cost = 0.001 * abs(w - prior).sum(axis=1)
        holding = w * (1 + r[t])
        gross = holding.sum(axis=1)
        prior = holding / gross[:, None]
        net.append((month, "", 0, *((gross * (1 - cost) - 1) * 100)))
    return intervals, net


def build():
    x = json.loads((BASE / "data/extension.json").read_text())
    past = json.loads((BASE / "data/transfer.json").read_text())
    eps, companies = filing_test(past["eps"] + x["filings"])
    oil, brent = weekly_model(past["brent"] + x["oil"], "2025")
    btc, coin = weekly_model(past["bitcoin"] + x["btc"], "2021")
    dates, names, r, v = panel()
    if dates[-1] != "2026-11":
        raise ValueError("Check stock vintage")
    paths, clusters = old_market(x["earlier"])
    book = {}

    def add(key, target, cutoff, labels, values, rows):
        stats = summarize(key, rows)
        if stats["periods"] < 12:
            stats["ci"] = None
        book[key] = {
            "issued": ISSUE,
            "target": target,
            "cutoff": cutoff,
            "models": labels,
            "values": values,
            "replay": {
                k: stats[k]
                for k in ["start", "end", "n", "scores", "ci", "periods", "coverage"]
                if k in stats
            },
        }

    add(
        "factory",
        "Next quarterly 10-Q ending on or after issue",
        "2026-12-24",
        ["Last EPS", "Median", "Weighted EPS"],
        companies,
        eps,
    )
    for k, symbol, output, history in [
        ("oil", "Brent", brent, oil),
        ("btc", "BTC", coin, btc),
    ]:
        add(
            k,
            WEEK,
            "2026-12-20",
            ["Last risk", "Median", "Log HAR"],
            {symbol: output},
            history,
        )
    add(
        "paths",
        MONTH,
        dates[-1],
        ["GBM", "Adaptive", "Blend"],
        dict(zip(names, bounds(r, v).reshape(-1, 3, 2).tolist(), strict=True)),
        paths,
    )
    add(
        "clusters",
        MONTH,
        dates[-1],
        ["Equal", "Min variance", "Blend"],
        dict(zip(names, weights(r).T.tolist(), strict=True)),
        clusters,
    )
    return book


if __name__ == "__main__":
    print(json.dumps(build(), allow_nan=False, indent=2))
