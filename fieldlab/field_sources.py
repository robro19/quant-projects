"""Prepare the regional crude, ETF and hourly BTC inputs for the field tests."""

import csv
import json
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from desk_sources import prices

ROOT = Path(__file__).parent
FUNDS = [
    "SPY",
    "QQQ",
    "IWM",
    "DIA",
    "EFA",
    "EEM",
    "EWJ",
    "EWZ",
    "TLT",
    "IEF",
    "LQD",
    "HYG",
    "GLD",
    "SLV",
    "DBC",
    "USO",
    "VNQ",
    "XLU",
    "XLP",
    "XLV",
    "XLE",
    "XLF",
    "XLI",
    "XLK",
]


def bitcoin(path, iv):
    # Use a full UTC day only when it and the preceding closing bar are unambiguous.
    with path.open() as f:
        next(f)
        rows = [
            (datetime.fromisoformat(r[1]), float(r[6]))
            for r in csv.reader(f)
            if "2021-05" <= r[1] < "2026-12-25"
        ]
    counts = Counter(t for t, _ in rows)
    bars = {t: p for t, p in rows if counts[t] == 1 and np.isfinite(p) and p > 0}
    result = []
    for d, level in sorted(iv.items()):
        start = datetime.fromisoformat(d)
        px = [bars.get(start + timedelta(hours=i)) for i in range(-1, 24)]
        if None in px:
            continue
        rv = 100 * np.sqrt(365 * np.sum(np.diff(np.log(px)) ** 2))
        if rv > 0:
            result.append([d, round(float(rv), 6), level])
    return result


def oil(root, padd, national):
    import xlrd

    book = xlrd.open_workbook(str(root / f"WCESTP{padd}1"))
    sheet = book.sheet_by_index(1)
    if f"PADD {padd}" not in sheet.cell_value(2, 1):
        raise ValueError("Unexpected region")
    values = {
        xlrd.xldate_as_datetime(sheet.cell_value(i, 0), book.datemode)
        .date()
        .isoformat(): sheet.cell_value(i, 1)
        for i in range(3, sheet.nrows)
    }
    return [[d, values[d], v] for d, v in sorted(national.items())]


def collect(root):
    existing = json.loads((ROOT / "data/external.json").read_text())
    iv = {d: v for d, _, v in existing["gemini"]}
    with (ROOT / "data/replication/btc.csv").open() as f:
        iv.update({r["date"]: float(r["dvol"]) for r in csv.DictReader(f)})
    national = {d: v for d, _, v in existing["gulf"]}
    return {
        "oil": {k: oil(root, k, national) for k in (1, 2, 4)},
        "funds": sorted(prices(root, FUNDS)),
        "btc": {
            k: bitcoin(root / k, iv) for k in ("Binance_BTCUSDT", "Bitfinex_BTCUSD")
        },
    }


if __name__ == "__main__":
    x = collect(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x") as f:
        json.dump(x, f, allow_nan=False, separators=(",", ":"))
