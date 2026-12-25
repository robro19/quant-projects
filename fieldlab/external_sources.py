"""Normalize Ohio SEC facts, EIA workbooks, healthcare prices and Gemini hourly bars."""

import csv
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

import desk_sources
from ohio_scenes import select

ROOT = Path(__file__).resolve().parent
NAMES = [
    "ABT",
    "MDT",
    "SYK",
    "BDX",
    "ZTS",
    "TMO",
    "DHR",
    "BMY",
    "GILD",
    "REGN",
    "VRTX",
    "CI",
    "HUM",
    "CVS",
    "ELV",
    "HCA",
    "BSX",
    "DXCM",
    "IDXX",
    "MCK",
]


UTILITIES = [
    "SO",
    "NEE",
    "D",
    "AEP",
    "EXC",
    "SRE",
    "XEL",
    "PEG",
    "WEC",
    "ED",
    "ETR",
    "ES",
    "AEE",
    "CMS",
    "DTE",
    "PPL",
    "FE",
    "CNP",
    "NI",
    "LNT",
]


def filings(folder):
    raw = json.loads((folder / "sec").read_text())
    if raw["cik"] != 1598428:
        raise ValueError("Wrong company")
    groups = {}
    for k in [
        "SalesRevenueGoodsNet",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "GrossProfit",
        "EarningsPerShareDiluted",
    ]:
        unit = "USD/shares" if k.startswith("Earnings") else "USD"
        for r in raw["facts"]["us-gaap"][k]["units"][unit]:
            if (
                r["form"] != "10-Q"
                or not "2014" <= r["end"] <= "2026-09-30"
                or r["filed"] > "2026-12-24"
            ):
                continue
            d = date.fromisoformat(r["end"])
            if (
                not 80 <= (d - date.fromisoformat(r["start"])).days <= 100
                or not 0 < (date.fromisoformat(r["filed"]) - d).days <= 90
            ):
                continue
            key = r["end"], r["filed"], r["accn"]
            groups.setdefault(key, {})[k] = r["val"]
    first = {}
    for (d, f, a), v in sorted(groups.items()):
        sales = v.get(
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            v.get("SalesRevenueGoodsNet"),
        )
        if sales and {"GrossProfit", "EarningsPerShareDiluted"} <= v.keys():
            first.setdefault(
                d, [d, f, a, sales, v["GrossProfit"], v["EarningsPerShareDiluted"]]
            )
    return list(first.values())


def inventory(folder):
    import xlrd

    def levels(name, region):
        book = xlrd.open_workbook(str(folder / name))
        s = book.sheet_by_index(1)
        if region not in s.cell_value(2, 1):
            raise ValueError(name)
        return {
            xlrd.xldate_as_datetime(s.cell_value(i, 0), book.datemode)
            .date()
            .isoformat(): s.cell_value(i, 1)
            for i in range(3, s.nrows)
        }

    gulf = levels("WCESTP31", "Gulf Coast")
    us = levels("WCESTUS1", "U.S.")
    return [[d, gulf[d], us[d]] for d in sorted(gulf) if "1990" <= d <= "2026-12-18"]


def gemini(folder):
    iv = {}
    for name in ["replication", "validation"]:
        with (ROOT / "data" / name / "btc.csv").open() as f:
            iv.update({r["date"]: float(r["dvol"]) for r in csv.DictReader(f)})
    iv.update(
        {
            d: v
            for d, _, v in json.loads((ROOT / "data/challenge.json").read_text())["btc"]
        }
    )
    # No DVOL observation on the boundary. Restart rather than fill the gap.
    with (folder / "btc").open() as f:
        next(f)
        bars = sorted(
            (r["date"], float(r["close"]))
            for r in csv.DictReader(f)
            if "2023-01-01" <= r["date"] < "2026-12-25"
        )
    if len(bars) != 24 * (date(2026, 12, 25) - date(2023, 1, 1)).days:
        raise ValueError("Missing hour")
    start = datetime(2023, 1, 1)
    if any(
        datetime.fromisoformat(d) != start + timedelta(hours=i)
        or not np.isfinite(p)
        or p <= 0
        for i, (d, p) in enumerate(bars)
    ):
        raise ValueError("Invalid Gemini hourly close")
    squared = np.diff(np.log([p for _, p in bars][23:])).reshape(-1, 24) ** 2
    return [
        [bars[24 * (i + 1)][0][:10], round(float(v), 6), iv[bars[24 * (i + 1)][0][:10]]]
        for i, v in enumerate(100 * np.sqrt(365 * squared.sum(axis=1)))
    ]


def prepare(folder):
    prices = {}
    for k in ["WPU1017", "WPU1012"]:
        with (folder / k).open() as f:
            for r in csv.DictReader(f):
                if "2013" <= r["observation_date"] < "2026-10":
                    prices.setdefault(r["observation_date"][:7], []).append(float(r[k]))
    scenes = []
    for item in select(folder):
        name = item["id"]
        scenes.append(
            [
                name,
                item["properties"]["datetime"][:10],
                *json.loads((folder / (name + ".json")).read_text()),
            ]
        )
    return {
        "reports": filings(folder),
        "prices": prices,
        "scenes": scenes,
        "gulf": inventory(folder),
        "gemini": gemini(folder),
        "utilities": sorted(desk_sources.prices(folder / "util", UTILITIES)),
        "health": sorted(desk_sources.prices(folder, NAMES)),
    }


if __name__ == "__main__":
    payload = prepare(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x") as f:
        json.dump(payload, f, allow_nan=False, separators=(",", ":"))
