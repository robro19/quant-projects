"""Chronological forecasting experiments. Forecasts are made before scoring."""

import csv
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

import clusters
from datasets import rows

ROOT = Path(__file__).with_name("data") / "validation"


def read(name):
    with (ROOT / name).open() as f:
        return list(csv.DictReader(f))


def ridge(x, y, current, penalty=10):
    """Standardization and fit use the training window exclusively."""
    x = np.asarray(x, float)
    center = x.mean(axis=0)
    scale = x.std(axis=0)
    scale = np.where(scale < 1e-10, 1, scale)
    z = (x - center) / scale
    coef = np.linalg.solve(z.T @ z + penalty * np.eye(z.shape[1]), z.T @ (y - y.mean()))
    return y.mean() + ((current - center) / scale) @ coef


def ols(x, y, v):
    dx = x - x.mean()
    return (
        y.mean() + (v - x.mean()) * (dx @ y) / (dx @ dx)
        if dx @ dx > 1e-12
        else y.mean()
    )


def heat():
    scenes = {}
    for r in rows("landsat.csv") + read("landsat.csv"):
        scenes.setdefault(r["quarter"], []).append(
            (float(r["site_dn"]) - float(r["control_dn"])) * 0.00341802
        )
    records = [r for r in rows("clf.csv") + read("clf.csv") if r["quarter"] in scenes]
    dates = np.array([r["end"] for r in records])
    filed = np.array([r["filed"] for r in records])
    x = np.array([np.median(scenes[r["quarter"]]) for r in records])
    y = np.array([float(r["eps"]) for r in records])
    result = []
    for i in range(6, len(dates)):
        mask = filed[:i] < dates[i]
        xx, yy = x[:i][mask], y[:i][mask]
        last = yy[-1]
        recent = np.median(yy[-3:])
        thermal = ridge(xx[:, None], yy, x[i : i + 1], 10)
        result.append(
            (
                dates[i],
                y[i],
                yy.mean(),
                ols(xx, yy, x[i]),
                recent,
                0.65 * last + 0.35 * thermal,
                0.5 * last + 0.5 * recent,
            )
        )
    return result


def oil(weekly=False):
    r = read("weekly.csv") if weekly else rows("crude.csv") + read("crude.csv")
    dates = [v["friday" if weekly else "month"] for v in r]
    price = np.array([float(v["wti_avg" if weekly else "wti_usd"]) for v in r])
    stocks = np.array([float(v["stocks_kb"]) for v in r])
    annual, delay, start = (52, 3, 156) if weekly else (12, 4, 40)
    features = []
    for i in range(annual, len(price) - delay):
        features.append(
            [
                stocks[i] / stocks[i - annual] - 1,
                stocks[i] / stocks[i - 1] - 1,
                stocks[i] / stocks[i - 4] - 1,
                price[i] - price[i - 1],
                price[i] - price[i - 4],
            ]
        )
    x = np.array(features)
    y = np.diff(price)[annual + delay - 1 :]
    if not weekly:
        y = y / price[annual + delay - 1 : -1] * 100
    result = []
    for j in range(start, len(price)):
        i = j - annual - delay
        # Decide at t+delay-2. End training strictly before this month/week.
        end = i - 2
        xx, yy = x[:end], y[:end]
        limit = np.quantile(abs(yy), 0.92)
        capped = yy.clip(-limit, limit)
        hist = ols(xx[:, 0], yy, x[i, 0])
        prediction = ridge(xx, capped, x[i], len(yy) * 1.5)
        result.append(
            (
                dates[j],
                y[i],
                0.0,
                hist,
                yy.mean(),
                prediction,
                np.median(yy[-24:]),
                0.5 * prediction,
            )
        )
    return result


def equity_inputs():
    names, ret = clusters.history()
    records = read("equities.csv")
    if list(records[0])[1:] != names:
        raise ValueError("Equity order mismatch")
    dates = list(clusters.prices()[2][1:]) + [r["end"] for r in records]
    fresh = np.array([[float(r[name]) for name in names] for r in records])
    return dates, np.vstack((ret, fresh)), names


def stock():
    dates, r, names = equity_inputs()
    result = []
    intervals = []
    for t in range(60, len(r)):
        log = np.log1p(r[t - 60 : t])
        center = log.mean(axis=0)
        sd = log.std(axis=0, ddof=1)
        pooled = center.mean()
        robust = np.median(log, axis=0)
        shrunk = 0.2 * center + 0.8 * 0.005
        for j, name in enumerate(names):
            result.append(
                (
                    dates[t],
                    r[t, j] * 100,
                    0.0,
                    *list(
                        100
                        * np.expm1(
                            [
                                center[j],
                                shrunk[j],
                                pooled,
                                0.25 * robust[j] + 0.75 * 0.005,
                            ]
                        )
                    ),
                )
            )
            intervals.append((name, sd[j]))
    return result, intervals


def minimum_variance(train, shrink, cap=0.30, *, weights=None):
    """Long only with a per-name cap and diagonal covariance shrinkage."""
    cov = np.cov(train.T, aweights=weights)
    cov = (1 - shrink) * cov + shrink * np.diag(np.diag(cov))
    cov = cov / np.trace(cov)
    n = len(cov)
    sol = minimize(
        lambda w: w @ cov @ w,
        np.ones(n) / n,
        jac=lambda w: 2 * cov @ w,
        method="SLSQP",
        bounds=[(0, max(cap, 1 / n))] * n,
        constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}],
        options={"ftol": 1e-10},
    )
    if not sol.success:
        raise ValueError(sol.message)
    return sol.x


def portfolios(fee=0.001):
    dates, r, names = equity_inputs()
    prior = np.zeros((5, len(names)))
    result = []
    for t in range(60, len(r)):
        train = r[t - 60 : t]
        w, *_ = clusters.fit_weights(train, 3)
        equal = np.ones(len(names)) / len(names)
        shrunk = minimum_variance(train, 0.55)
        targets = np.stack(
            [equal, w, 0.25 * w + 0.75 * shrunk, shrunk, minimum_variance(train, 0.2)]
        )
        traded = abs(targets - prior).sum(axis=1)
        gross = targets * (1 + r[t])
        wealth = gross.sum(axis=1)
        prior = gross / wealth[:, None]
        result.append((dates[t], 0.0, *((wealth * (1 - traded * fee) - 1) * 100)))
    return result


def bitcoin():
    r = read("btc.csv")
    rv = np.array([float(v["rv"]) for v in r])
    iv = np.array([float(v["dvol"]) for v in r])
    log = np.log(rv)
    features = np.array(
        [
            [
                log[t - 1],
                log[t - 7 : t].mean(),
                log[t - 30 : t].mean(),
                np.log(iv[t - 1]),
            ]
            for t in range(30, len(r))
        ]
    )
    result = []
    for t in range(120, len(r)):
        x = features[t - 30]
        start = max(30, t - 365)
        train = features[start - 30 : t - 30]
        labels = log[start:t]
        har = ridge(train, labels, x)
        plain = ridge(train[:, :3], labels, x[:3])
        result.append(
            (
                r[t]["date"],
                rv[t],
                rv[t - 1],
                iv[t - 1],
                np.exp(har),
                np.exp(plain),
                np.exp(0.5 * har + 0.5 * x[1]),
            )
        )
    return result


def magnitude(equities):
    """Median absolute changes, separate from signed return experiments."""
    if equities:
        dates, r, _ = equity_inputs()
        changes = abs(r * 100)
        window, short, lag = 60, 12, 0
    else:
        weekly = read("weekly.csv")
        dates = [v["friday"] for v in weekly][1:]
        changes = abs(np.diff([float(v["wti_avg"]) for v in weekly]))[:, None]
        window, short, lag = 104, 13, 2
    result = []
    for i in range(window + lag, len(changes)):
        past = changes[i - lag - window : i - lag]
        slow = np.median(past, axis=0)
        fast = np.median(past[-short:], axis=0)
        blended = 0.65 * fast + 0.35 * slow
        scaled = np.sqrt((past[-short:] ** 2).mean(axis=0)) * 0.67449
        for j, value in enumerate(changes[i]):
            result.append(
                (dates[i], value, slow[j], past[-1, j], fast[j], blended[j], scaled[j])
            )
    return result


def sector_risk():
    """Pooled log-risk forecasts on a disjoint universe. One row per ticker-month."""
    panel = read("sector_risk.csv")
    names = list(panel[0])[1:]
    x = np.array([[float(r[s]) for s in names] for r in panel])
    if len(names) != 12 or not np.isfinite(x).all() or np.any(x <= 0):
        raise ValueError("Expected twelve positive monthly volatility series")
    logs = np.log(x)
    observations = []
    labels = []
    forecasts = []
    for t in range(12, len(panel)):
        features = np.column_stack(
            [logs[t - 1], logs[t - 3 : t].mean(axis=0), logs[t - 12 : t].mean(axis=0)]
        )
        if t >= 18:
            train = np.vstack(observations)
            target = np.concatenate(labels)
            for j, z in enumerate(features):
                pooled = np.exp(ridge(train, target, z, 10))
                smooth = np.exp(0.3 * z[0] + 0.4 * z[1] + 0.3 * z[2])
                forecasts.append(
                    (
                        panel[t]["month"],
                        x[t, j],
                        x[t - 1, j],
                        np.exp(z[2]),
                        pooled,
                        smooth,
                        0.5 * (pooled + smooth),
                    )
                )
        observations.append(features)
        labels.append(logs[t])
    return forecasts, names
