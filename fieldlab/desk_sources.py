"""Normalize the additional industrial company holdouts. See DESK.md."""

import csv
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np

from daily_panel import aggregate

CIKS = {"KMT": 55242, "MLI": 89439, "SNA": 91440, "MTW": 61986, "CMI": 26172}
STOCKS = [
    "LMT",
    "ETN",
    "PH",
    "MAR",
    "DUK",
    "EMR",
    "SHW",
    "NOC",
    "ITW",
    "FCX",
    "TGT",
    "FDX",
    "APD",
    "CMI",
    "FAST",
    "ROK",
    "MLM",
    "VMC",
    "SNA",
    "ALB",
]


def filings(root):
    for name, cik in CIKS.items():
        entity = json.loads((root / f"{cik:010d}").read_text())
        if int(entity["cik"]) != cik:
            raise ValueError(name)
        series = entity["facts"]["us-gaap"]["EarningsPerShareDiluted"]["units"][
            "USD/shares"
        ]
        seen = set()
        for r in sorted(series, key=lambda r: r["filed"]):
            if (
                r["form"] != "10-Q"
                or r["filed"] > "2026-12-24"
                or r["end"] < "2010"
                or r["end"] in seen
            ):
                continue
            period = date.fromisoformat(r["end"])
            if (
                not 80 <= (period - date.fromisoformat(r["start"])).days <= 100
                or not 0 < (date.fromisoformat(r["filed"]) - period).days <= 90
            ):
                continue
            seen.add(r["end"])
            yield [r["end"], name, r["filed"], r["val"], r["accn"]]


def prices(root, symbols=STOCKS):
    cols = []
    for symbol in symbols:
        rows = json.loads((root / symbol).read_text())["data"]
        prices = {date.fromisoformat(row["t"]): row["a"] for row in rows}
        if len(prices) != len(rows) or min(prices.values()) <= 0:
            raise ValueError(symbol)
        if cols and prices.keys() != cols[0].keys():
            raise ValueError("Different sessions")
        cols.append(prices)
    days = sorted(cols[0])
    labels, r, v = aggregate(days, np.array([[col[d] for col in cols] for d in days]))
    if labels[0] != "2022-01" or labels[-1] != "2026-11":
        raise ValueError("Changed source vintage")
    for t, month in enumerate(labels):
        for j, symbol in enumerate(symbols):
            yield [month, symbol, round(100 * r[t, j], 8), round(100 * v[t, j], 8)]


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    out = Path(sys.argv[2])
    for name, head, rows in [
        ("firms", "end,symbol,filed,eps,accession", filings(folder)),
        ("stocks", "month,symbol,return_pct,vol_pct", prices(folder)),
    ]:
        data = sorted(rows)
        with (out / (name + ".csv")).open("x", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(head.split(","))
            writer.writerows(data)
