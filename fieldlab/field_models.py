"""Fixed holdout protocols. Fit thermal features before 2020 only."""

import json
from datetime import date
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from challenge import inventory
from external import score
from replication import stock_bands
from research import minimum_variance, ridge

ROOT = Path(__file__).resolve().parent


def active(d):
    m = d[:7]
    if (
        "2013-04" <= m <= "2015-10"
        or "2018-07" <= m <= "2019-12"
        or "2021-01" <= m <= "2023-08"
        or "2026-04" <= m <= "2026-11"
    ):
        return 1
    if "2016-01" <= m <= "2018-02" or "2024-01" <= m <= "2025-11":
        return 0
    raise ValueError("Unknown operating period")


def logistic(x, y):
    center = x.mean()
    scale = max(x.std(), 0.01)
    X = np.stack([np.ones(len(x)), (x - center) / scale], axis=1)

    def objective(b):
        z = X @ b
        return np.sum(np.logaddexp(0, z) - y * z) + b[1] ** 2, X.T @ (expit(z) - y) + [
            0,
            2 * b[1],
        ]

    fit = minimize(objective, np.zeros(2), jac=True, method="BFGS")
    if not fit.success:
        raise ValueError("Logistic fit failed")
    return expit(X @ fit.x), [center, scale, *fit.x]


def heat(rows, *, multiple=False, phase=active, training=lambda day: day < "2020"):
    if len({r[1] if multiple else r[1][:7] for r in rows}) != len(rows) or [
        r[1] for r in rows
    ] != sorted(r[1] for r in rows):
        raise ValueError("Duplicate or unordered month")
    good = [r for r in rows if r[2] >= 0.7 * 105**2]
    x = np.array([r[3] for r in good], float)
    y = np.array([phase(r[1]) for r in good])
    train = np.array([training(r[1]) for r in good], dtype=bool)
    if x.shape[1] != 441 or min(np.bincount(y[train], minlength=2)) < 6:
        raise ValueError("Insufficient training")
    # Median imputation and standardized effect sizes use only the development period.
    usable = np.isfinite(x[train]).mean(0) >= 0.75
    idx = np.flatnonzero(usable)
    if len(idx) < 9:
        raise ValueError("Too few eligible cells")
    z = x[:, idx]
    z = np.where(np.isnan(z), np.nanmedian(z[train], axis=0), z)
    on, off = z[train & (y == 1)], z[train & (y == 0)]
    effect = (on.mean(0) - off.mean(0)) / np.sqrt(1 + on.var(0) + off.var(0))
    top = np.argsort(-effect, kind="stable")[:9]
    # Contrast fixed center against local background, then learn the locations.
    center = np.array(
        [
            j
            for j, i in enumerate(idx)
            if abs(i % 21 - 10) <= 2 and abs(i // 21 - 10) <= 2
        ]
    )
    if len(center) < 5:
        raise ValueError("Insufficient center")
    estimates = [np.full(len(y), y[train].mean())]
    signals = []
    for selected in [center, top]:
        s = z[:, selected].mean(1)
        signals.append(s)
        _, (location, scale, b0, b1) = logistic(s[train], y[train])
        estimates.append(expit(b0 + b1 * (s - location) / scale))
    probs = np.stack(estimates, axis=1)
    test = ~train
    actual = y[test, None]
    costs = (probs[test] - actual) ** 2
    hits = (probs[test] >= 0.5) == actual
    balanced = 0.5 * (hits[y[test] == 1].mean(0) + hits[y[test] == 0].mean(0))
    series = [
        {
            "day": r[1],
            "active": int(y[i]),
            "p": probs[i].tolist(),
            "signal": [float(s[i]) for s in signals],
        }
        for i, r in enumerate(good)
        if test[i]
    ]
    return {
        "candidates": len(rows),
        "train": int(train.sum()),
        "n": len(series),
        "selected": idx[top].tolist(),
        "models": ["Training rate", "Fixed center", "Learned cells"],
        "scores": costs.mean(0).tolist(),
        "accuracy": hits.mean(0).tolist(),
        "balanced": balanced.tolist(),
        "series": series,
    }


def bitcoin(rows, *, weekend=False, split=False):
    if len({r[0] for r in rows}) != len(rows) or rows != sorted(rows):
        raise ValueError("Duplicate or unordered day")
    dates, v, iv = zip(*rows, strict=True)
    tday = [date.fromisoformat(d).toordinal() for d in dates]
    log = np.log(v)
    history = []
    result = []
    for t in range(30, len(dates)):
        if tday[t] - tday[t - 30] != 30:
            continue
        h = log[t - 30 : t]
        x = [
            h[-1],
            h[-7:].mean(),
            h.mean(),
            np.log(iv[t - 1]),
            np.mean(np.abs(np.diff(h[-8:]))),
            max(h[-7:]) - h[-1],
        ]
        if split:
            day = date.fromisoformat(dates[t]).weekday()
            x = x[:4] + [int(day == 5), int(day == 6)]
        elif weekend:
            x = x[:4] + [int(date.fromisoformat(dates[t]).weekday() >= 5)]
        if len(history) >= 365 and dates[t] >= "2023":
            X, Y = zip(*history[-365:], strict=True)
            preds = [
                np.exp(ridge(np.array(X)[:, :k], np.array(Y), np.array(x[:k]), 10))
                for k in (3, 4, len(x))
            ]
            result.append((dates[t], "BTC", v[t], *preds))
        history.append((x, log[t]))
    return result


def crude(rows):
    past = []
    result = []
    for d, n, y, naive, _, p in inventory(rows):
        if len(past) >= 104:
            # Constrain a trailing least-squares slope to [0,1] to avoid amplifying signals.
            yh, ph = np.array(past[-104:]).T
            slope = np.clip(yh @ ph / (ph @ ph + 1e-10), 0, 1)
            result.append((d, n, y, naive, p, slope * p))
        past.append((y, p))
    return result


def markets(rows, *, risk_cap=None, half_life=None, gradual=False):
    names = sorted({r[1] for r in rows})
    dates = sorted({r[0] for r in rows})
    if [(d, n) for d, n, *_ in rows] != [(d, n) for d in dates for n in names]:
        raise ValueError("Missing fund month")
    r, v = (
        np.array([row[2:] for row in rows])
        .reshape(len(dates), len(names), 2)
        .transpose(2, 0, 1)
        / 100
    )
    alloc = []
    details = []
    equal = np.ones(len(names)) / len(names)
    prior = np.zeros((3, len(names)))
    for t in range(24, len(dates)):
        train = r[t - 24 : t]
        mv = minimum_variance(train, 0.2)
        if gradual:
            limited = mv if t == 24 else 0.75 * mv + 0.25 * prior[2]
        elif half_life is not None:
            if half_life <= 0 or risk_cap is not None:
                raise ValueError("Expected positive half-life and default cap")
            weights = 2.0 ** (-np.arange(len(train) - 1, -1, -1) / half_life)
            limited = minimum_variance(train, 0.2, weights=weights)
        elif risk_cap is not None:
            limited = minimum_variance(train, 0.2, risk_cap)
        else:
            cov = np.cov(train.T)
            cov = 0.8 * cov + 0.2 * np.diag(np.diag(cov))
            cov /= np.trace(cov)

            # Ridge toward equal holdings, constrained to twice the uniform allocation.
            def objective(w, c=cov):
                return w @ c @ w + 0.02 * np.sum((w - equal) ** 2), 2 * c @ w + 0.04 * (
                    w - equal
                )

            fit = minimize(
                objective,
                equal,
                method="SLSQP",
                jac=True,
                bounds=[(0, 2 / len(names))] * len(names),
                constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}],
                options={"ftol": 1e-10},
            )
            if not fit.success:
                raise ValueError("Allocation fit failed")
            limited = fit.x
        w = np.stack([equal, mv, limited])
        turnover = abs(w - prior).sum(1)
        held = w * (1 + r[t])
        gross = held.sum(1)
        prior = held / gross[:, None]
        alloc.append((dates[t], "", 0.0, *(100 * (gross * (1 - 0.001 * turnover) - 1))))
        details.append(
            {
                "date": dates[t],
                "largest": (w.max(1) * 100).tolist(),
                "effective": (1 / (w * w).sum(1)).tolist(),
                "turnover": (100 * turnover).tolist(),
            }
        )
    bands = []
    for d, n, y, l, h, _, _, a, b in stock_bands(dates, names, r, v):
        # Shrink noisy sample drift to zero within the Gaussian component.
        width = np.sqrt((1 + h / 100) / (1 + l / 100))
        bands.append(
            (
                d,
                n,
                y,
                l,
                h,
                0.35 * l + 0.65 * a,
                0.35 * h + 0.65 * b,
                35 * (1 / width - 1) + 0.65 * a,
                35 * (width - 1) + 0.65 * b,
            )
        )
    return bands, alloc, details


def build(data):
    result = {"oil": [], "btc": []}
    for k, area in [("1", "East Coast"), ("2", "Midwest"), ("4", "Rocky Mountain")]:
        result["oil"].append(
            score(
                "oil",
                crude(data["oil"][k]),
                area + " inventory",
                "Million barrels",
                ["No change", "Ridge", "Slope adjusted"],
                "Weekly change in regional stocks. The last 104 settled estimates determine how strongly to shrink the next estimate toward zero.",
            )
        )
    for k, r in data["btc"].items():
        result["btc"].append(
            score(
                "btc",
                bitcoin(r),
                k.split("_")[0] + " volatility",
                "Volatility points",
                ["Log HAR", "With DVOL", "With shocks"],
                "Next-day realized volatility. The final model adds recent log volatility changes and distance from the seven-day peak. Missing or ambiguous hourly bars invalidate the affected lookback.",
            )
        )
    bands, alloc, details = markets(data["funds"])
    result["paths"] = [
        score(
            "paths",
            bands,
            "ETF ranges",
            "Interval score",
            ["Gaussian", "Blended", "Zero drift"],
            "24 US-listed funds. The final range removes estimated drift from the Gaussian component. Width and distance outside the range both affect the score.",
        )
    ]
    p = score(
        "clusters",
        alloc,
        "ETF allocation",
        "Annualized volatility (%)",
        ["Equal", "Minimum variance", "Bounded risk"],
        "The final optimizer penalizes deviations from equal weight and caps each position at twice its equal share. All methods pay 10 bps per dollar traded from drifted positions.",
    )
    p["exposure"] = details
    result["clusters"] = [p]
    return result


if __name__ == "__main__":
    data = json.loads((ROOT / "data/field.json").read_text())
    results = build(data)
    results["factory"] = heat(json.loads((ROOT / "data/granite.json").read_text()))
    print(json.dumps(results, separators=(",", ":"), allow_nan=False))
