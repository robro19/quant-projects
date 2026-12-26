"""Build monthly equity panels and transfer inputs from unmodified public files."""

import csv
import json
import sys
from datetime import datetime
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile
import numpy as np

from field_sources import ROOT, bitcoin
from market_revisit import inventory_levels


def portfolios(path):
    with ZipFile(path) as z:
        lines = z.read(z.namelist()[0]).decode("latin1").splitlines()
    start = next(
        j
        for j, s in enumerate(lines)
        if "Average Value Weighted Returns" in s and "Daily" in s
    )
    names = [v.strip() for v in lines[start + 1].split(",")[1:]]
    if len(set(names)) != 25 or len(names) != 25:
        raise ValueError("Unexpected portfolio names")
    days = []
    for line in lines[start + 2 :]:
        if not line.strip():
            break
        stamp, *values = line.split(",")
        day = datetime.strptime(stamp.strip(), "%Y%m%d").date().isoformat()
        if "1991-01" <= day[:7] <= "2026-09":
            r = np.array(values, float)
            if len(r) != 25 or not np.isfinite(r).all() or min(r) <= -99:
                raise ValueError(day)
            if days and day <= days[-1][0]:
                raise ValueError("Duplicate or unordered return")
            days.append((day, np.log1p(r / 100)))
    output = []
    for month, rows in groupby(days, key=lambda r: r[0][:7]):
        x = np.array([v for _, v in rows])
        if len(x) < 15:
            raise ValueError(month)
        ret = 100 * np.expm1(x.sum(0))
        vol = 100 * np.sqrt(252 * np.mean(x * x, axis=0))
        output.extend(
            [month, n, round(a, 7), round(b, 7)]
            for n, a, b in zip(names, ret, vol, strict=True)
        )
    if len(output) != 429 * 25:
        raise ValueError("Missing month")
    return sorted(output)


def collect(folder):
    dates = [
        r[0] for r in json.loads((ROOT / "data/field.json").read_text())["oil"]["1"]
    ]
    product = "Distillate Fuel Oil"
    national = inventory_levels(folder / "WDISTUS1", "U.S.", product)
    oil = {}
    for k in ["1", "3"]:
        r = inventory_levels(folder / f"WDISTP{k}1", "PADD " + k, product)
        oil[k] = [[d, r[d], national[d]] for d in dates]
    iv = {
        d: v
        for d, _, v in json.loads((ROOT / "data/external.json").read_text())["gemini"]
    }
    with (ROOT / "data/replication/btc.csv").open() as f:
        iv.update({r["date"]: float(r["dvol"]) for r in csv.DictReader(f)})
    return dict(
        oil=oil,
        btc={k: bitcoin(folder / ("Binance_BTC" + k), iv) for k in ["EUR", "BRL"]},
        equity={
            k: portfolios(folder / (k + "_25_Portfolios_ME_BE-ME_Daily"))
            for k in ["Europe", "Japan"]
        },
    )


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(
        json.dumps(collect(Path(sys.argv[1])), allow_nan=False, separators=(",", ":"))
    )
