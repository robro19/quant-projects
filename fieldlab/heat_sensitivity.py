"""Post-score checks on the fixed Ohio model. No tuning or model selection."""

import calendar
import json
from datetime import date
from pathlib import Path

import numpy as np

from external import mill


def lead(scene):
    d = date.fromisoformat(scene[1])
    return (
        calendar.monthrange(d.year, 3 * ((d.month + 2) // 3))[1] - d.day
        if d.month % 3 == 0
        else 31
    )


def difference(rows):
    return np.array([abs(y - p) - abs(y - h) for _, _, y, _, p, h in rows])


def check(data, margin):
    base = mill(data, margin)
    diffs = difference(base)
    years = np.array([r[0][:4] for r in base])
    stats = {
        "omit_test_year": {
            str(y): float(diffs[years != y].mean()) for y in np.unique(years)
        },
        "wins": int((diffs > 0).sum()),
        "count": len(base),
        "omit_largest_gain": float(np.delete(diffs, diffs.argmax()).mean()),
    }
    for days in (14, 30):
        reduced = {**data, "scenes": [s for s in data["scenes"] if lead(s) >= days]}
        match = mill(reduced, margin)
        stats[str(days) + "_days"] = {
            "n": len(match),
            "gain": float(difference(match).mean()) if match else None,
        }
    for site, idx in [("Faircrest", 2), ("Harrison", 4)]:
        # Duplicate the retained site in the average after enforcing both masks.
        rows = [
            [s[0], s[1], *(s[idx : idx + 2] * 2)]
            for s in data["scenes"]
            if min(z[0] for z in s[2:]) >= 426
        ]
        result = mill({**data, "scenes": rows}, margin)
        if [r[:5] for r in result] != [r[:5] for r in base]:
            raise ValueError("Unmatched dates or baseline")
        stats[site] = float(difference(result).mean())
    return stats


if __name__ == "__main__":
    data = json.loads((Path(__file__).parent / "data/external.json").read_text())
    print(
        json.dumps(
            {k: check(data, k == "gross_margin") for k in ["eps", "gross_margin"]},
            indent=2,
            allow_nan=False,
        )
    )
