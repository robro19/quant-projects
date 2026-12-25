"""Matched earnings and margin tests on a fourth steel site."""

import json
from pathlib import Path

import numpy as np

from research import ridge
from transfer import summarize


def month(d, back):
    year, m = map(int, d[:7].split("-"))
    y, k = divmod(year * 12 + m - 1 - back, 12)
    return f"{y:04d}-{k + 1:02d}"


def run(data, margin):
    history = []
    training = []
    out = []
    seasonal = {}
    ready = 0
    for d, filing, accession, revenue, income, eps in data["reports"]:
        y = 100 * income / revenue if margin else eps
        known = [r for r in history if r[1] < d]
        history.append((d, filing, y))
        heat = [
            0.00341802 * (p[1] - c[1])
            for _, day, p, c in data["scenes"]
            if month(d, 2) <= day[:7] <= d[:7] and day <= d and min(p[0], c[0]) >= 426
        ]
        if not heat:
            continue
        ready += 1
        prior = seasonal.setdefault(d[5:7], [])
        now = np.median(heat)
        anomaly = now - np.median(prior) if prior else 0
        prior.append(now)
        if len(known) < 3:
            continue
        # Leave an entire month for index publication. Price data can still be revised.
        prices = np.array(data["prices"][month(d, 2)])
        lag = np.array(data["prices"][month(known[-1][0], 2)])
        mill, scrap = np.log(prices / lag)
        last = known[-1][2]
        features = np.array(
            [
                last,
                last - np.median([r[2] for r in known[-3:]]),
                mill,
                mill - scrap,
                np.clip(anomaly, -10, 10),
            ]
        )
        rows = [r for r in training if r[0] < d]
        if d >= "2020" and len(rows) >= 6:
            pred = [
                last
                + ridge(
                    [r[1][:k] for r in rows],
                    np.array([r[2] for r in rows]),
                    features[:k],
                    12,
                )
                for k in (4, 5)
            ]
            out.append((d, "X", y, last, *pred))
        training.append((filing, features, y - last))
    return out, ready


def assessment(data):
    if len(set(r[0] for r in data["scenes"])) != len(data["scenes"]):
        raise ValueError("Duplicate Landsat ID")
    dates = [r[0] for r in data["reports"]]
    if dates != sorted(set(dates)) or any(
        d >= filed for d, filed, *_ in data["reports"]
    ):
        raise ValueError("Invalid SEC chronology")
    result = {}
    for key in ("eps", "margin"):
        records, n = run(data, key == "margin")
        summary = summarize("factory", records)
        result[key] = {
            k: summary[k]
            for k in ("start", "end", "n", "scores", "ci", "periods", "by_year")
        }
        if summary["periods"] < 12:
            result[key]["ci"] = None
        result[key]["series"] = [[d, y, *preds] for d, _, y, *preds in records]
        result[key]["models"] = ["Last report", "History + prices", "With heat"]
        result[key]["title"] = "Gary Works · " + (
            "EPS" if key == "eps" else "Operating margin"
        )
        result[key]["unit"] = "USD per share" if key == "eps" else "Percentage points"
        result[key]["line"] = (
            "Diluted earnings per share ($)" if key == "eps" else "Operating margin (%)"
        )
    result["scenes"] = len(data["scenes"])
    result["clear"] = sum(min(p[0], c[0]) >= 426 for _, _, p, c in data["scenes"])
    result["quarters"] = n
    for k in ("eps", "margin"):
        result[k]["note"] = (
            f"U.S. Steel · {result['clear']} clear Landsat scenes from {result['scenes']} candidates. Both regressions share filings and steel prices. Only the third model adds heat. Its incremental effect remains uncertain."
        )
    return result


if __name__ == "__main__":
    print(
        json.dumps(
            assessment(
                json.loads(
                    Path(__file__).with_name("data").joinpath("gary.json").read_text()
                )
            ),
            indent=2,
            allow_nan=False,
        )
    )
