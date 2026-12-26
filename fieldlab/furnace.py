"""Locked furnace, weekly inventory and market comparisons from FURNACE.md."""

import json
from datetime import date
import numpy as np

from challenge import inventory
from external import score
from field_models import bitcoin, markets
from revisit import read


def redcar(rows, *, ashland=False):
    start, end, stop = (
        ("2015-12", "2016-01", "2018") if ashland else ("2015-09", "2015-11", "2020")
    )
    selected = [i * 21 + j for i in range(9, 12) for j in range(9, 12)]
    mask = np.ones((21, 21), bool)
    mask[8:13, 8:13] = False
    series = []
    recent = []
    last = ""
    for name, d, n, grid in rows:
        today = date.fromisoformat(d)
        if (
            d <= last
            or d.replace("-", "") != name.split("_")[3]
            or not 0 <= n <= 105**2
            or start <= d < end
            or not "2013-04" <= d < stop
        ):
            raise ValueError("Invalid or repeated acquisition")
        last = d
        g = np.array(grid, float)
        if g.shape != (441,) or np.isinf(g).any():
            raise ValueError("Invalid thermal grid")
        cells = g[selected]
        cells = cells[np.isfinite(cells)]
        if n < 0.7 * 105**2 or len(cells) < 7 or not np.isfinite(g[220]):
            continue
        outside = g[mask.ravel()]
        if np.isfinite(outside).sum() < 100:
            raise ValueError("Incomplete reference")
        bg = np.nanquantile(outside, 0.9)
        delta = np.sort(cells)[-3:].mean() - bg
        recent = [(dt, v) for dt, v in recent[-2:] if (today - dt).days <= 90] + [
            (today, delta)
        ]
        smooth = float(np.median([v for _, v in recent]))
        series.append(
            dict(
                day=d,
                active=int(d < start),
                signal=smooth,
                cutoff=2.0,
                raw=float(delta),
                center=float(g[220] - bg),
                window=len(recent),
                p=[int(v > 2) for v in (g[220] - bg, delta, smooth)],
            )
        )
    y = np.array([r["active"] for r in series])
    if len(set(y)) != 2:
        raise ValueError("Both eras required")
    hit = np.array([r["p"] for r in series]) == y[:, None]
    return dict(
        title="Ashland furnace" if ashland else "Redcar furnace",
        ashland=ashland,
        start=series[0]["day"],
        site="Ashland, Kentucky" if ashland else "Redcar, England",
        redcar=True,
        watch=True,
        train=0,
        selected=selected,
        series=series,
        candidates=len(rows),
        n=len(series),
        models=["Centre", "Hottest three", "Rolling median"],
        balanced=np.mean([hit[y == k].mean(0) for k in (0, 1)], 0).tolist(),
        accuracy=hit.mean(0).tolist(),
        scores=(~hit).mean(0).tolist(),
        phases=[
            dict(n=int((y == k).sum()), correct=hit[y == k].sum(0).tolist())
            for k in (0, 1)
        ],
    )


def fuel(rows):
    for a, b in zip(inventory(rows), inventory(rows, clipped=True), strict=True):
        if a[:3] != b[:3]:
            raise ValueError("Target mismatch")
        yield (*a[:4], a[-1], b[-1])


def crypto(rows):
    for a, b in zip(
        bitcoin(rows, weekend=True), bitcoin(rows, split=True), strict=True
    ):
        if a[:3] != b[:3]:
            raise ValueError("Target mismatch")
        yield (*a[:3], a[-2], a[-1], b[-1])


def ranges(bands):
    for d, n, y, l, h, _, _, a, b in bands:
        w = np.sqrt((100 + h) / (100 + l))
        z = np.array([100 * (1 / w - 1), 100 * (w - 1)])
        base = np.array([a, b])
        adaptive = (base - 0.35 * z) / 0.65
        yield (d, n, y, a, b, *((base + z) / 2), *((adaptive + z) / 2))


def build(data):
    out = {k: [] for k in ["oil", "btc", "clusters", "paths"]}
    labels = {
        "WKJST1": "East Coast jet fuel",
        "WKJST3": "Gulf Coast jet fuel",
        "WPRST2": "Midwest propane mix",
        "WPRST3": "Gulf Coast propane mix",
        "cushing": "Cushing tail sensitivity",
    }
    for key, rows in {**data["oil"], "cushing": read("challenge.json")["oil"]}.items():
        out["oil"].append(
            score(
                "oil",
                list(fuel(rows)),
                labels[key],
                "Million barrels",
                ["No change", "Ridge", "Clipped ridge"],
                "The trial limits training changes to the previous 260 observations’ 5th and 95th percentiles and adds a half-year cycle. Scoring uses the full observed changes. Dates precede publication.",
            )
        )
    for key, rows in data["btc"].items():
        out["btc"].append(
            score(
                "btc",
                list(crypto(rows)),
                f"Binance {key} calendar",
                "Volatility points",
                ["With DVOL", "Weekend", "Split weekend"],
                "Next-day annualized volatility from complete hourly observations. The last model estimates Saturday and Sunday separately. These pairs share Bitcoin and exchange exposure.",
            )
        )
    for key, rows in data["equity"].items():
        region = key.replace("_", " ")
        bands, alloc, details = markets(rows, gradual=True)
        out["paths"].append(
            score(
                "paths",
                list(ranges(bands)),
                region + " intervals",
                "Interval score",
                ["Zero drift", "Midpoint", "50/50"],
                "25 size and value portfolios. The final range puts equal weight on empirical and zero-drift Gaussian endpoints. Lower scores favour narrower ranges with fewer or smaller misses.",
            )
        )
        result = score(
            "clusters",
            alloc,
            region + " rebalancing",
            "Annualized volatility (%)",
            ["Equal", "Minimum variance", "Gradual"],
            "After entry, trade 75% of the distance to each new minimum variance target. Drift can carry actual holdings above the optimizer’s 30% cap. Costs are 10 basis points per dollar traded.",
        )
        result["exposure"] = details
        out["clusters"].append(result)
    return out


if __name__ == "__main__":
    results = build(read("furnace.json"))
    results["ashland"] = redcar(read("ashland.json"), ashland=True)
    results["factory"] = redcar(read("redcar.json"))
    print(json.dumps(results, separators=(",", ":"), allow_nan=False))
