"""Local calibration and USD checks from LOCAL.md. Never modify prior forecasts."""

import csv
import json
import argparse
from datetime import date, timedelta, datetime, timezone
from pathlib import Path

import numpy as np

from build_btc import aggregate, read_chunks
from challenge import continuous
from cross import operating
from external import score
from field_models import ROOT, heat, bitcoin
from research import ridge
from revisit import read, filtered


def training(day):
    return day[:4] <= "2016" or "2023" <= day[:4] <= "2024"


def local(original, extra):
    seen = {r[0] for r in original}
    for name, day, _, _ in extra:
        if name in seen or day.replace("-", "") != name.split("_")[3]:
            raise ValueError("Repeated or misdated acquisition")
        seen.add(name)
        operating(day)
    train = [r for r in original if training(r[1])]
    test = [r for r in extra if not training(r[1])]
    out = heat(
        sorted(train + test, key=lambda r: r[1]), phase=operating, training=training
    )
    series = out["series"]
    for r, p in zip(series, list(filtered(series)), strict=True):
        r["p"] = [r["p"][0], r["p"][2], p]
        r["signal"] = r["signal"][1]
    y = np.array([r["active"] for r in series])
    if len(set(y)) != 2:
        raise ValueError("Both phases required")
    p = np.array([r["p"] for r in series])
    hit = (p >= 0.5) == y[:, None]
    out.update(
        title="Michigan calibration",
        start=series[0]["day"],
        candidates=len(test),
        models=["Training rate", "Local cells", "With history"],
        scores=((p - y[:, None]) ** 2).mean(0).tolist(),
        accuracy=hit.mean(0).tolist(),
        balanced=np.mean([hit[y == i].mean(0) for i in (0, 1)], 0).tolist(),
        phases=[
            dict(n=int((y == i).sum()), correct=hit[y == i].sum(0).tolist())
            for i in (0, 1)
        ],
    )
    return out


def history():
    with (ROOT / "data/validation/btc.csv").open() as f:
        rows = [
            [r["date"], float(r["rv"]), float(r["dvol"])] for r in csv.DictReader(f)
        ]
    rows.extend(read("challenge.json")["btc"])
    day, rv, iv = aggregate(read_chunks([ROOT / "data/dec25.csv"]))[0]
    rows.append([day, rv, float(iv)])
    continuous([r[0] for r in rows], 1)
    if day != "2026-12-25":
        raise ValueError("Wrong cutoff")
    return rows


def issue(rows):
    days, v, iv = zip(*rows, strict=True)
    continuous(days, 1)
    if len(days) < 396 or min(v) <= 0 or min(iv) <= 0 or not np.isfinite([v, iv]).all():
        raise ValueError("Invalid history")
    values = np.log(v)

    def features(i):
        target = date.fromisoformat(days[i]) + timedelta(days=2)
        return [
            values[i],
            values[i - 6 : i + 1].mean(),
            values[i - 29 : i + 1].mean(),
            np.log(iv[i]),
            int(target.weekday() >= 5),
        ]

    X = np.array([features(j - 2) for j in range(len(days) - 365, len(days))])
    now = np.array(features(len(days) - 1))
    preds = [np.exp(ridge(X[:, :k], values[-365:], now[:k], 10)) for k in (3, 4, 5)]
    return dict(
        cutoff=days[-1],
        target=str(date.fromisoformat(days[-1]) + timedelta(days=2)),
        models=["HAR", "With DVOL", "Weekend"],
        forecasts=preds,
        status="pending",
    )


def settle(path, now):
    from check_release import equivalent

    saved = json.loads((ROOT / "dec27.json").read_text())
    equivalent(saved, issue(history()))
    if now <= date.fromisoformat(saved["target"]):
        raise ValueError("Target day still open")
    records = aggregate(read_chunks([path]))
    if len(records) != 1 or records[0][0] != saved["target"]:
        raise ValueError("Expected Dec 26 and 27 UTC bars")
    actual = records[0][1]
    return dict(
        saved,
        status="settled",
        actual=actual,
        errors=[abs(x - actual) for x in saved["forecasts"]],
    )


def dollar():
    rows = history()
    studies = []
    for name, panel in [("Deribit", rows), ("Gemini", read("external.json")["gemini"])]:
        studies.append(
            score(
                "btc",
                bitcoin(panel, weekend=True),
                name + " weekend test",
                "Volatility points",
                ["HAR", "With DVOL", "Weekend"],
                "Secondary test on previously studied dollar histories. A Saturday or Sunday flag uses only the target calendar. This is a one-day horizon.",
            )
        )
    return dict(btc=studies, pending=issue(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settle", type=Path)
    args = parser.parse_args()
    if args.settle:
        out = settle(args.settle, datetime.now(timezone.utc).date())
    else:
        out = dollar()
        out["factory"] = local(read("zug.json"), read("zug_extra.json"))
    print(json.dumps(out, allow_nan=False, separators=(",", ":")))
