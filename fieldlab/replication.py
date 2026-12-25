"""Independent replications. No candidate ranking or re-selection on the test rows."""

from collections import defaultdict
from pathlib import Path
import csv
import json
import numpy as np

from research import ridge, minimum_variance
from clusters import fit_weights

ROOT = Path(__file__).with_name("data") / "replication"
# Order: primary reference, second reference, predeclared challenger.
TESTS = {
    "mills": (
        "2021",
        "USD/share",
        ["Last EPS", "EPS regression", "EPS + heat"],
        "Earnings with vs without heat",
    ),
    "oil_move": (
        "2007",
        "USD/bbl",
        ["No change", "Price only", "Price + stocks"],
        "Weekly WTI change",
    ),
    "oil_risk": (
        "2007",
        "USD/bbl",
        ["104-week median", "13-week median", "Median blend"],
        "Weekly absolute move",
    ),
    "bands": (
        "2024",
        "pp",
        ["GBM", "Zero drift", "Adaptive interval"],
        "90% return interval score",
    ),
    "allocation": (
        "2024",
        "% annualized",
        ["Equal weight", "Clusters", "Shrunk covariance"],
        "Portfolio volatility",
    ),
    "stress": (
        "2022",
        "vol points",
        ["Prior day", "HAR blend", "HAR + DVOL"],
        "Next-day BTC volatility",
    ),
}


def load(name):
    with (ROOT / name).open() as f:
        return list(csv.DictReader(f))


def mill_records(rows):
    """Identical fitted histories, with and without a seasonal heat anomaly."""
    history = []
    examples = []
    forecasts = []
    for row in rows:
        end = row["end"]
        known = [r for r in history if r["filed"] < end]
        if row["scene"] and len(known) >= 3:
            if not row["start"] <= row["captured"] <= end:
                raise ValueError("Scene outside quarter")
            heat = (float(row["plant_dn"]) - float(row["control_dn"])) * 0.00341802
            seasonal = [
                v for date, v in examples if abs(int(date[5:7]) - int(end[5:7])) <= 1
            ]
            examples.append((end, heat))
            if seasonal:
                eps = [float(r["eps"]) for r in known]
                row = dict(
                    row,
                    features=[eps[-1], np.median(eps[-3:]), heat - np.median(seasonal)],
                )
                train = [r for r in known if "features" in r]
                if len(train) >= 6:
                    x = np.array([r["features"] for r in train])
                    y = np.array([float(r["eps"]) for r in train])
                    current = np.array(row["features"])
                    predictions = [ridge(x[:, :k], y, current[:k], 10) for k in (2, 3)]
                    forecasts.append(
                        (end, row["symbol"], float(row["eps"]), eps[-1], *predictions)
                    )
        history.append(row)
    return forecasts


def mills():
    groups = defaultdict(list)
    for row in load("mills.csv"):
        groups[row["symbol"]].append(row)
    return sorted(f for group in groups.values() for f in mill_records(group))


def oil():
    rows = load("weekly.csv")
    p = np.array([float(r["wti_avg"]) for r in rows])
    s = np.array([float(r["stocks_kb"]) for r in rows])
    changes = np.diff(p)
    x = np.array(
        [
            [
                p[i] - p[i - 1],
                p[i] - p[i - 4],
                s[i] / s[i - 1] - 1,
                s[i] / s[i - 4] - 1,
                s[i] / s[i - 52] - 1,
            ]
            for i in range(52, len(p) - 3)
        ]
    )
    y = changes[54:]
    level, size = [], []
    for j in range(156, len(p)):
        t = j - 55
        past = y[: t - 2]
        cap = np.quantile(abs(past), 0.92)
        values = past.clip(-cap, cap)
        pred = [
            0.5 * ridge(x[: t - 2, :k], values, x[t, :k], len(values) * 1.5)
            for k in (2, 5)
        ]
        level.append((rows[j]["friday"], "", y[t], 0.0, *pred))
        recent = abs(changes[j - 107 : j - 3])
        slow = np.median(recent)
        fast = np.median(recent[-13:])
        size.append(
            (rows[j]["friday"], "", abs(y[t]), slow, fast, 0.65 * fast + 0.35 * slow)
        )
    return level, size


def panel():
    by_month = defaultdict(dict)
    for row in load("panel.csv"):
        group = by_month[row["month"]]
        if row["symbol"] in group:
            raise ValueError("Duplicate company-month")
        group[row["symbol"]] = (float(row["return"]), float(row["vol"]))
    dates = sorted(by_month)
    names = sorted(by_month[dates[0]])
    if len(names) != 24 or any(sorted(x) != names for x in by_month.values()):
        raise ValueError("Unbalanced equity panel")
    cube = np.array([[by_month[d][n] for n in names] for d in dates])
    if (
        not np.isfinite(cube).all()
        or cube[:, :, 0].min() <= -1
        or cube[:, :, 1].min() <= 0
    ):
        raise ValueError("Invalid market observation")
    return dates, names, cube[:, :, 0], cube[:, :, 1]


def interval_score(actual, low, high):
    """Central 90% interval score in return percentage points."""
    return (
        high - low + 20 * (np.maximum(low - actual, 0) + np.maximum(actual - high, 0))
    )


def stock_bands(dates, names, returns, vol):
    logs = np.log1p(returns)
    residuals = []
    records = []
    for t in range(6, len(dates)):
        # Volatility available at the previous close only.
        scale = np.exp(
            0.5 * np.log(vol[t - 1]) + 0.5 * np.log(vol[t - 6 : t]).mean(axis=0)
        ) / np.sqrt(12)
        if t >= 24:
            h = logs[t - 24 : t]
            width = h.std(axis=0, ddof=1) * 1.644853627
            offsets = np.quantile(np.vstack(residuals), [0.05, 0.95])
            bounds = [
                (h.mean(axis=0) - width, h.mean(axis=0) + width),
                (-width, width),
                (scale * offsets[0], scale * offsets[1]),
            ]
            converted = [(100 * np.expm1(l), 100 * np.expm1(u)) for l, u in bounds]
            for j, n in enumerate(names):
                records.append(
                    (
                        dates[t],
                        n,
                        100 * returns[t, j],
                        *[v[j] for pair in converted for v in pair],
                    )
                )
        residuals.append(logs[t] / scale)
    return records


def allocations(dates, returns, fee=0.001):
    prior = np.zeros((3, returns.shape[1]))
    results = []
    for t in range(24, len(dates)):
        train = returns[t - 24 : t]
        w = fit_weights(train, 5)[0]
        targets = np.vstack([np.ones(len(w)) / len(w), w, minimum_variance(train, 0.2)])
        traded = abs(targets - prior).sum(axis=1)
        total = targets * (1 + returns[t])
        gross = total.sum(axis=1)
        prior = total / gross[:, None]
        results.append((dates[t], "", 0.0, *((gross * (1 - traded * fee) - 1) * 100)))
    return results


def btc():
    rows = load("btc.csv")
    rv = np.array([float(r["rv"]) for r in rows])
    log = np.log(rv)
    features = []
    results = []
    for t in range(30, len(rows)):
        x = np.array(
            [
                log[t - 1],
                log[t - 7 : t].mean(),
                log[t - 30 : t].mean(),
                np.log(float(rows[t - 1]["dvol"])),
            ]
        )
        if t >= 120:
            pred = ridge(np.array(features[-365:]), log[max(t - 365, 30) : t], x, 10)
            results.append(
                (
                    rows[t]["date"],
                    "",
                    rv[t],
                    rv[t - 1],
                    np.exp(0.5 * (pred + x[1])),
                    np.exp(pred),
                )
            )
        features.append(x)
    return results


def measure(key, records):
    a = np.array([r[2:] for r in records])
    if not len(a) or not np.isfinite(a).all():
        raise ValueError("Empty or invalid replication")
    if key == "bands":
        low, high = a[:, 1::2], a[:, 2::2]
        return interval_score(a[:, :1], low, high)
    if key == "allocation":
        return a[:, 1:]
    return abs(a[:, 1:] - a[:, :1])


def estimate(key, records):
    """Resample calendar blocks jointly across firms. Show uncertainty vs both controls."""
    losses = measure(key, records)
    dates = [r[0] for r in records]

    def loss(x):
        if key == "allocation":
            return x.std(axis=-2, ddof=1) * np.sqrt(12)
        return x.mean(axis=-2)

    if key == "mills":
        groups = [str(int(d[:4]) * 4 + (int(d[5:7]) - 1) // 3) for d in dates]
    else:
        groups = dates
    ordered = list(dict.fromkeys(groups))
    block = {"stress": 14, "oil_risk": 8, "oil_move": 8}.get(key, 3)
    indices = [np.where(np.array(groups) == g)[0] for g in ordered]
    rng = np.random.default_rng(592)
    n = len(ordered)
    intervals = None
    if n >= 12:
        gaps = []
        for start in rng.integers(0, n, size=(2000, (n + block - 1) // block)):
            ids = ((start[:, None] + np.arange(block)) % n).flatten()[:n]
            sample = loss(losses[np.concatenate([indices[j] for j in ids])])
            gaps.append(sample[:2] - sample[2])
        intervals = np.quantile(gaps, [0.025, 0.975], axis=0).T.tolist()
    d = dict(
        start=dates[0],
        end=dates[-1],
        count=len(records),
        periods=n,
        title=TESTS[key][3],
        unit=TESTS[key][1],
        models=TESTS[key][2],
        scores=loss(losses).tolist(),
        intervals=intervals,
    )
    if key == "bands":
        a = np.array([r[2:] for r in records])
        d["coverage"] = (
            ((a[:, :1] >= a[:, 1::2]) & (a[:, :1] <= a[:, 2::2])).mean(axis=0).tolist()
        )
    if key == "mills":
        d["firms"] = {
            symbol: dict(n=len(rows), scores=loss(measure(key, rows)).tolist())
            for symbol in sorted(set(r[1] for r in records))
            if (rows := [r for r in records if r[1] == symbol])
        }
    return d


def export(folder):
    folder.mkdir(exist_ok=True, parents=True)
    monthly, names, returns, vol = panel()
    signed, size = oil()
    tests = dict(
        mills=mills(),
        oil_move=signed,
        oil_risk=size,
        bands=stock_bands(monthly, names, returns, vol),
        allocation=allocations(monthly, returns),
        stress=btc(),
    )
    summary = {}
    for key, records in tests.items():
        cutoff, unit, models, title = TESTS[key]
        test = [r for r in records if r[0] >= cutoff]
        summary[key] = estimate(key, test)
        header = (
            [m + s for m in models for s in (" low", " high")]
            if key == "bands"
            else models
        )
        with (folder / (key + ".csv")).open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(
                ["date", "symbol", "actual" if key != "allocation" else "cash", *header]
            )
            for r in test:
                w.writerow([*r[:2], *[round(float(v), 9) for v in r[2:]]])
    (folder / "summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n"
    )
    return summary


if __name__ == "__main__":
    for key, value in export(Path(__file__).with_name("replications")).items():
        print(key, value["count"], np.round(value["scores"], 4), value["intervals"])
