"""Collect frozen quarterly SEC facts and early Landsat, PADD 5, Bitstamp and equity data."""

import csv
import functools
import json
import operator
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

from desk_sources import prices

ROOT = Path(__file__).resolve().parent
GROUPS = {
    "Consumer": ["NKE", "LOW", "SBUX", "TJX", "ROST", "YUM", "CMG", "AZO"],
    "Industrial": ["CTAS", "PCAR", "CARR", "JCI", "GD", "GE", "RTX", "LHX"],
    "Finance": ["USB", "PNC", "TFC", "AIG", "STT", "SCHW", "CB", "TRV"],
    "Energy": ["OXY", "EOG", "VLO", "MPC", "PSX", "KMI", "WMB", "HAL"],
    "Chips": ["KLAC", "AMAT", "LRCX", "MU", "ADI", "MCHP", "NXPI", "AVGO"],
}


def reports(raw, through="2026-09-30", as_of="2026-12-24"):
    if raw["cik"] != 1598428:
        raise ValueError("Incorrect issuer")
    facts = {}
    for tag in [
        "SalesRevenueGoodsNet",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "GrossProfit",
    ]:
        for r in raw["facts"]["us-gaap"][tag]["units"]["USD"]:
            if (
                r["form"] not in ("10-Q", "10-K")
                or not "2014" <= r["end"] <= through
                or r["filed"] > as_of
            ):
                continue
            if (
                not 0
                < (date.fromisoformat(r["filed"]) - date.fromisoformat(r["end"])).days
                <= 100
            ):
                continue
            key = (r["start"], r["end"], r["filed"], r["accn"], r["form"])
            facts.setdefault(key, {})["gross" if tag == "GrossProfit" else "sales"] = r[
                "val"
            ]
    periods = {}
    for (start, end, filed, acc, form), values in sorted(facts.items()):
        if len(values) == 2:
            periods.setdefault(
                (start, end, form), [filed, acc, values["sales"], values["gross"]]
            )
    result = []
    for year in range(2014, 2027):
        for start, end in [
            ("01-01", "03-31"),
            ("04-01", "06-30"),
            ("07-01", "09-30"),
            ("10-01", "12-31"),
        ]:
            d = f"{year}-{end}"
            if d > through:
                continue
            if end == "12-31":
                annual = periods.get((f"{year}-01-01", d, "10-K"))
                nine = periods.get((f"{year}-01-01", f"{year}-09-30", "10-Q"))
                if not annual or not nine:
                    continue
                if nine[0] >= annual[0]:
                    raise ValueError("Late nine month filing")
                result.append(
                    [
                        d,
                        annual[0],
                        annual[1],
                        annual[2] - nine[2],
                        annual[3] - nine[3],
                        nine[1],
                    ]
                )
            else:
                q = periods.get((f"{year}-{start}", d, "10-Q"))
                if q:
                    result.append([d, *q, None])
    return result


def bitstamp(path, iv):
    with path.open() as f:
        next(f)
        bars = sorted(
            (datetime.fromisoformat(r["date"]), float(r["close"]))
            for r in csv.DictReader(f)
            if "2023-01-01" <= r["date"] < "2025-04-15"
        )
    start = datetime(2023, 1, 1)
    if len(bars) != (datetime(2025, 4, 15) - start).days * 24 or any(
        t != start + timedelta(hours=j) or not np.isfinite(p) or p <= 0
        for j, (t, p) in enumerate(bars)
    ):
        raise ValueError("Invalid hourly input")
    log = np.log([v for _, v in bars[23:]])
    rv = 100 * np.sqrt(365 * (np.diff(log).reshape(-1, 24) ** 2).sum(axis=1))
    return [
        [d, round(float(x), 6), iv[d]]
        for j, x in enumerate(rv)
        for d in [(start.date() + timedelta(days=j + 1)).isoformat()]
    ]


def west(path, national):
    import xlrd

    book = xlrd.open_workbook(str(path))
    sheet = book.sheet_by_index(1)
    if "PADD 5" not in sheet.cell_value(2, 1):
        raise ValueError("Wrong region")
    days = {
        xlrd.xldate_as_datetime(sheet.cell_value(i, 0), book.datemode)
        .date()
        .isoformat(): sheet.cell_value(i, 1)
        for i in range(3, sheet.nrows)
    }
    return [[d, days[d], v] for d, v in sorted(national.items())]


def collect(raw, market):
    from ohio_scenes import select

    base = json.loads((ROOT / "data/external.json").read_text())
    sc = []
    for fourth in (False, True):
        for item in select(raw, True, fourth):
            name = item["id"]
            sc.append(
                [
                    name,
                    item["properties"]["datetime"][:10],
                    *json.loads((raw / (name + ".json")).read_text()),
                ]
            )
    return {
        "reports": reports(json.loads((raw / "sec").read_text())),
        "scenes": sorted(sc, key=lambda x: x[1]),
        "prices": base["prices"],
        "stocks": sorted(
            prices(market, functools.reduce(operator.iadd, GROUPS.values(), []))
        ),
        "groups": GROUPS,
        "btc": bitstamp(raw / "stamp", {d: v for d, _, v in base["gemini"]}),
        "oil": west(market / "WCESTP51", {d: v for d, _, v in base["gulf"]}),
    }


if __name__ == "__main__":
    result = collect(Path(sys.argv[1]), Path(sys.argv[2]))
    with Path(sys.argv[3]).open("x") as f:
        json.dump(result, f, separators=(",", ":"), allow_nan=False)
