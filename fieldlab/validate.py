"""Select only on development rows. Score a fixed rule on later dates."""

import argparse
import csv
import json
from pathlib import Path
import numpy as np
import research as m

# id, start of holdout, units, reference, original, challengers
SPECS = {
    "heat": (
        "2026",
        "USD/share",
        ["Prior mean", "Heat OLS", "Recent median", "Lag + heat", "Lag + median"],
    ),
    "oil": (
        "2026",
        "pp",
        [
            "No change",
            "Inventory OLS",
            "Prior mean",
            "Robust ridge",
            "Recent median",
            "Half ridge",
        ],
    ),
    "weekly": (
        "2025",
        "USD/bbl",
        [
            "No change",
            "Inventory OLS",
            "Prior mean",
            "Robust ridge",
            "Recent median",
            "Half ridge",
        ],
    ),
    "stock": (
        "2024",
        "pp",
        ["Flat price", "GBM median", "Shrunk drift", "Pooled drift", "Robust drift"],
    ),
    "clusters": (
        "2024",
        "% annualized",
        ["Equal weight", "Clusters", "Cluster blend", "55% shrinkage", "20% shrinkage"],
    ),
    "oil_size": (
        "2025",
        "USD/bbl",
        ["Long median", "Last move", "Recent median", "Blend", "Scaled RMS"],
    ),
    "stock_size": (
        "2024",
        "pp",
        ["Long median", "Last move", "Recent median", "Blend", "Scaled RMS"],
    ),
    "sector": (
        "2024",
        "vol points",
        [
            "Prior month",
            "Annual geometric mean",
            "Pooled log risk",
            "Smoothed risk",
            "Risk blend",
        ],
    ),
    "btc": (
        "2025",
        "vol points",
        ["Prior day", "DVOL", "HAR + DVOL", "HAR", "HAR blend"],
    ),
}


def scores(a, risk):
    if risk:
        return a[:, 1:].std(axis=0, ddof=1) * np.sqrt(12)
    return np.abs(a[:, 1:] - a[:, :1]).mean(axis=0)


def selection(key, records):
    cutoff, _, names = SPECS[key]
    dev = np.asarray([r[1:] for r in records if r[0] < cutoff])
    metrics = scores(dev, key == "clusters")
    if len(metrics) != len(names) or not np.isfinite(metrics).all():
        raise ValueError("Invalid development data")
    winner = 2 + int(metrics[2:].argmin())
    return winner, metrics


def paired(key, values, chosen):
    # Resample full dates together so contemporaneous stocks remain correlated.
    size = 12 if key == "sector" else 7 if key.startswith("stock") else 1
    a = values.reshape(-1, size, values.shape[-1])
    n = len(a)
    if n < 12:
        return None
    block = {"weekly": 8, "btc": 14}.get(key, 3)
    rng = np.random.default_rng(107)
    start = rng.integers(n, size=(2000, (n + block - 1) // block))
    indices = ((start[:, :, None] + np.arange(block)) % n).reshape(len(start), -1)[
        :, :n
    ]
    sample = a[indices].reshape(len(start), n * size, -1)
    if key == "clusters":
        loss = sample[:, :, 1:].std(axis=1, ddof=1) * np.sqrt(12)
    else:
        loss = abs(sample[:, :, 1:] - sample[:, :, :1]).mean(axis=1)
    return np.quantile(loss[:, 0] - loss[:, chosen], [0.025, 0.975]).tolist()


def evaluate(key, records, intervals=None):
    cutoff, unit, names = SPECS[key]
    winner, dev = selection(key, records)
    test = [r for r in records if r[0] >= cutoff]
    a = np.array([r[1:] for r in test])
    if not np.isfinite(a).all():
        raise ValueError("Invalid holdout")
    score = scores(a, key == "clusters")
    result = dict(
        start=test[0][0],
        end=test[-1][0],
        n=len(test),
        dates=len(set(t[0] for t in test)),
        unit=unit,
        models=names,
        chosen=winner,
        dev=dev.tolist(),
        scores=score.tolist(),
        ci=paired(key, a, winner),
    )
    if key == "stock":
        intervals = intervals[-len(a) :]
        center = np.log1p(a[:, winner + 1] / 100)
        width = np.array([s for _, s in intervals]) * 1.644853627
        result["coverage"] = np.mean(abs(np.log1p(a[:, 0] / 100) - center) <= width)
        result["per_symbol"] = {
            s: scores(a[j::7], False).tolist() for j, (s, _) in enumerate(intervals[:7])
        }
    if key == "clusters":
        curves = np.cumprod(1 + a[:, 1:] / 100, axis=0)
        result["ending_100"] = (100 * curves[-1]).tolist()
    return result


def studies():
    stock, intervals = m.stock()
    return dict(
        heat=m.heat(),
        oil=m.oil(),
        weekly=m.oil(True),
        stock=stock,
        clusters=m.portfolios(),
        oil_size=m.magnitude(False),
        stock_size=m.magnitude(True),
        sector=m.sector_risk()[0],
        btc=m.bitcoin(),
    ), intervals


def export(out):
    data, intervals = studies()
    results = {}
    out.mkdir(exist_ok=True, parents=True)
    sector_names = list(m.read("sector_risk.csv")[0])[1:]
    for key, records in data.items():
        result = evaluate(key, records, intervals)
        with (out / (key + ".csv")).open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(
                [
                    "date",
                    "symbol",
                    "actual" if key != "clusters" else "cash_return",
                    *result["models"],
                ]
            )
            for i, row in enumerate(records):
                if row[0] >= SPECS[key][0]:
                    w.writerow(
                        [
                            row[0],
                            sector_names[i % 12]
                            if key == "sector"
                            else intervals[i][0]
                            if key.startswith("stock")
                            else "",
                            *[round(v, 8) for v in row[1:]],
                        ]
                    )
        results[key] = result
    (out / "summary.json").write_text(
        json.dumps(results, indent=2, allow_nan=False) + "\n"
    )
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("results"))
    args = parser.parse_args()
    for k, v in export(args.out).items():
        print(k, v["n"], v["models"][v["chosen"]], np.round(v["scores"], 3), v["ci"])
