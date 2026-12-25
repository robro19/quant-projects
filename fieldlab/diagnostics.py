"""Post-issue context. These calculations never edit the forecast archive."""

import json
from datetime import date, timedelta
from math import ceil

import numpy as np

from forward import BASE, bounds, earnings_model, weekly_model
from replication import panel


def band(history, point, positive):
    # Finite-sample order statistic. Time dependence prevents a coverage guarantee.
    errors = np.array([r[1] for r in history])
    if len(errors) < 10:
        raise ValueError("Insufficient error history")
    width = np.sort(errors, axis=0)[ceil((len(errors) + 1) * 0.8) - 1]
    if positive:
        return np.array([point * np.exp(-width), point * np.exp(width)])
    return np.array([point - width, point + width])


def context(examples, point, positive):
    errors = []
    checks = []
    for cutoff, available, y, guess in examples:
        past = [r for r in errors if r[0] <= cutoff][-104:]
        if len(past) >= 10:
            lo, hi = band(past, guess, positive)
            checks.append((lo <= y) & (y <= hi))
        errors.append((available, np.abs(np.log(y / guess) if positive else y - guess)))
    use = errors[-104:]
    return {
        "range": band(use, np.array(point), positive).T.tolist(),
        "history": len(use),
        "tested": len(checks),
        "coverage": np.mean(checks, axis=0).tolist() if checks else None,
    }


def diagnostics(book):
    data = json.loads((BASE / "data/transfer.json").read_text())
    extra = json.loads((BASE / "data/extension.json").read_text())
    result = {"factory": {}, "paths": {}, "clusters": []}
    for symbol, point in book["factory"]["values"].items():
        rows = sorted(
            r
            for r in data["eps"] + extra["filings"]
            if r[1] == symbol and r[2] <= "2026-12-24"
        )
        replay = []
        for d, _, filed, y, _ in rows:
            history = [r[3] for r in rows if r[2] < d]
            if len(history) >= 6:
                replay.append(
                    (
                        str(date.fromisoformat(d) - timedelta(days=1)),
                        filed,
                        y,
                        np.array(earnings_model(history)),
                    )
                )
        result["factory"][symbol] = context(replay, point, False)
    for key, name, series in [("oil", "Brent", "brent"), ("btc", "BTC", "bitcoin")]:
        rows = data[series] + extra[key]
        records, point = weekly_model(rows, "2016")
        np.testing.assert_allclose(point, book[key]["values"][name])
        replay = [
            (str(date.fromisoformat(d) - timedelta(days=14)), d, y, np.array(p))
            for d, _, y, *p in records
        ]
        result[key] = {name: context(replay, point, True)}
    dates, names, r, v = panel()
    tests = []
    for t in range(25, len(dates)):
        p = bounds(r[: t - 1], v[: t - 1]).reshape(len(names), 3, 2)
        actual = r[t, :, None] * 100
        tests.append((p[:, :, 0] <= actual) & (actual <= p[:, :, 1]))
    for j, n in enumerate(names):
        result["paths"][n] = {
            "coverage": np.mean(tests, axis=0)[j].tolist(),
            "tested": len(tests),
        }
    w = np.array([book["clusters"]["values"][name] for name in names])
    for weights in w.T:
        order = np.argsort(-weights)
        hypothetical = r @ weights
        worst = int(np.argmin(hypothetical))
        result["clusters"].append(
            {
                "largest": names[order[0]],
                "top": float(weights[order[:5]].sum()),
                "effective": float(1 / (weights @ weights)),
                "worst": float(hypothetical[worst]),
                "month": dates[worst],
                "tested": len(r),
            }
        )
    return result


if __name__ == "__main__":
    print(
        json.dumps(
            diagnostics(json.loads((BASE / "forecasts.json").read_text())),
            allow_nan=False,
            indent=2,
        )
    )
