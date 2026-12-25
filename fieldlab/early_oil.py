"""Cross-era WTI forecast with the same two-week information embargo."""

from pathlib import Path
import csv
import json
import numpy as np
from research import ridge
from replication import load, estimate, TESTS

TESTS["earlier"] = (
    "1993",
    "USD/bbl",
    ["104-week median", "Median blend", "Daily activity"],
    "Oil risk before 1999",
)


def forecasts(rows):
    p = np.array([float(r["wti_avg"]) for r in rows])
    stock = np.array([float(r["stocks_kb"]) for r in rows])
    daily = np.array([float(r["daily_move"]) for r in rows])
    close = np.array([float(r["last_quote"]) for r in rows])
    changes = np.abs(np.diff(p))
    models = []
    features = []
    labels = []
    for j in range(107, len(rows)):
        # Latest available Friday is j-3. Predict absolute change from j-1 to j.
        i = j - 3
        prior = changes[i - 104 : i]
        slow = np.median(prior)
        fast = np.median(prior[-13:])
        x = np.log(
            np.maximum(
                [
                    daily[i],
                    daily[i - 3 : i + 1].mean(),
                    daily[i - 12 : i + 1].mean(),
                    abs(close[i] - p[i]),
                    slow,
                    fast,
                    p[i],
                    abs(stock[i] / stock[i - 4] - 1),
                ],
                0.001,
            )
        )
        if len(features) >= 107:
            # Features for j-2 and j-1 have outcomes beyond the embargo.
            train = np.array(features[-262:-2])
            y = np.array(labels[-262:-2])
            prediction = np.exp(ridge(train, y, x, 40))
            models.append(
                (
                    rows[j]["friday"],
                    "",
                    changes[j - 1],
                    slow,
                    0.65 * fast + 0.35 * slow,
                    prediction,
                )
            )
        labels.append(np.log(max(changes[j - 1], 0.005)))
        features.append(x)
    return models


def export(folder):
    test = [r for r in forecasts(load("earlier_wti.csv")) if r[0] >= "1993"]
    result = estimate("earlier", test)
    with (folder / "earlier.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "symbol", "actual", *result["models"]])
        w.writerows(test)
    (folder / "earlier.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    return result


if __name__ == "__main__":
    print(export(Path(__file__).with_name("replications")))
