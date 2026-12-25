"""Reduce downloaded source files to the frozen inputs used by transfer.py."""

import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from zipfile import ZipFile

import numpy as np

FIRMS = {
    "ATI": 1018963,
    "RS": 861884,
    "CRS": 17843,
    "AA": 1675149,
    "WOR": 108516,
    "CENX": 949157,
    "KALU": 811596,
    "X": 1163302,
}


def earnings(root, stop="2026"):
    out = []
    for ticker, cik in FIRMS.items():
        facts = json.loads((root / f"{cik:010d}").read_text())
        series = facts["facts"]["us-gaap"]["EarningsPerShareDiluted"]["units"][
            "USD/shares"
        ]
        seen = set()
        for r in sorted(series, key=lambda r: r["filed"]):
            end = r["end"]
            if r["form"] != "10-Q" or end in seen or not "2010" <= end < stop:
                continue
            if (
                not 80
                <= (date.fromisoformat(end) - date.fromisoformat(r["start"])).days
                <= 100
            ):
                continue
            if (
                not 0
                < (date.fromisoformat(r["filed"]) - date.fromisoformat(end)).days
                <= 90
            ):
                continue
            seen.add(end)
            out.append([end, ticker, r["filed"], r["val"], r["accn"]])
    return sorted(out)


def industries(root, start=1995, stop=2024):
    with ZipFile(root / "ind.zip") as z:
        rows = iter(csv.reader(z.read(z.namelist()[0]).decode("latin1").splitlines()))
        names = next(r for r in rows if len(r) == 31 and r[1].strip() == "Food")[1:]
        groups = {}
        for row in rows:
            if not row:
                break
            if str(start) <= row[0] < str(stop):
                groups.setdefault(row[0][:4] + "-" + row[0][4:6], []).append(
                    list(map(float, row[1:]))
                )
    if len(groups) != 12 * (stop - start):
        raise ValueError("Incomplete industry history")
    result = []
    for month, values in groups.items():
        y = np.array(values) / 100
        if y.min() <= -0.9999 or len(y) < 15:
            raise ValueError(month)
        ret = np.prod(1 + y, axis=0) - 1
        vol = np.sqrt(252 * np.mean(np.log1p(y) ** 2, axis=0))
        result.append([month, ret.round(8).tolist(), vol.round(8).tolist()])
    return {"names": [n.strip() for n in names], "months": result}


def weekly(path, start, end, days):
    weeks = {}
    prior = None
    with path.open() as f:
        reader = csv.reader(f)
        next(reader)
        for d, v in reader:
            if not v:
                continue
            day = date.fromisoformat(d)
            close = float(v)
            if prior and start <= d < end:
                sunday = day + timedelta(days=6 - day.weekday())
                weeks.setdefault(sunday, []).append(np.log(close / prior))
            prior = close
    return [
        [str(d), round(100 * np.sqrt(days * np.mean(np.square(r))), 6)]
        for d, r in weeks.items()
        if len(r) >= (3 if days == 252 else 7) and str(d) < end
    ]


if __name__ == "__main__":
    root = Path(sys.argv[1])
    snapshot = {
        "eps": earnings(root),
        "industries": industries(root),
        "brent": weekly(root / "DCOILBRENTEU", "1990", "2025", 252),
        "bitcoin": weekly(root / "CBBTCUSD", "2015", "2021", 365),
    }
    with Path(sys.argv[2]).open("x") as f:
        json.dump(snapshot, f, separators=(",", ":"), allow_nan=False)
