"""Frozen operating-only detector and PADD flow comparisons from WATCH.md."""

import json
from datetime import date
import numpy as np

from challenge import inventory
from external import score
from revisit import read

CLOSURE = date(2024, 9, 30)
REGIONS = ["East Coast", "Midwest", "Gulf Coast", "Rocky Mountain", "West Coast"]


def calendar(day):
    angle = 2 * np.pi * (date.fromisoformat(day).timetuple().tm_yday - 1) / 365.25
    return [1, np.sin(angle), np.cos(angle)]


def seasonal_test(original, other):
    ids = {r[0] for r in original}
    if any(r[0] in ids or r[1] < "2020" for r in other):
        raise ValueError("Repeated or ineligible scene")
    return detector([r for r in original if r[1] < "2020"] + other, seasonal=True)


def detector(rows, seasonal=False):
    clean = []
    last = ""
    for name, d, n, g in rows:
        date.fromisoformat(d)
        if (
            d[:7] <= last
            or name.split("_")[3] != d.replace("-", "")
            or not 0 <= n <= 105**2
        ):
            raise ValueError("Invalid scene calendar")
        last = d[:7]
        if n < 0.7 * 105**2:
            continue
        grid = np.array(g, float)
        if grid.shape != (441,) or np.isinf(grid).any() or np.isfinite(grid).sum() < 9:
            raise ValueError("Invalid thermal grid")
        clean.append((d, grid - np.nanquantile(grid, 0.75)))
    train = np.array([g for d, g in clean if d < "2020"])
    if len(train) < 12:
        raise ValueError("Insufficient operating history")
    eligible = np.flatnonzero(np.isfinite(train).mean(0) >= 0.75)
    if len(eligible) < 9:
        raise ValueError("Insufficient stable cells")
    selected = eligible[
        np.argsort(-np.nanmedian(train[:, eligible], axis=0), kind="stable")[:9]
    ]
    values = [
        (d, float(np.nanmedian(g[selected])))
        for d, g in clean
        if np.isfinite(g[selected]).sum() >= 6
    ]
    base = np.array([v for d, v in values if d < "2020"])
    if len(base) < 12:
        raise ValueError("Insufficient clear baseline")
    center = float(np.median(base))
    spread = max(1.0, 1.4826 * float(np.median(abs(base - center))))
    threshold = center - 1.5 * spread
    if seasonal:
        X = np.array([calendar(d) for d, _ in values if d < "2020"])
        beta = np.linalg.lstsq(X, base, rcond=None)[0]
        residual = base - X @ beta
        median = np.median(residual)
        limit = median - 1.5 * max(1.0, 1.4826 * np.median(abs(residual - median)))
    series = []
    previous = None
    idle = False
    prior_cold = None
    for d, v in values:
        if d < "2020":
            continue
        today = date.fromisoformat(d)
        cold = v <= threshold
        confirmed = cold and previous is not None and (today - previous).days <= 90
        flags = [1, int(not cold), int(not confirmed)]
        cutoff = threshold
        if seasonal:
            cutoff = float(calendar(d) @ beta + limit)
            now = v <= cutoff
            if (
                previous is not None
                and (today - previous).days <= 90
                and now == prior_cold
            ):
                idle = now
            prior_cold = now
            flags = [int(not cold), int(not now), int(not idle)]
        series.append(
            dict(
                day=d,
                active=int(today <= CLOSURE),
                signal=v,
                p=flags,
                cutoff=cutoff,
            )
        )
        previous = today if seasonal or cold else None
    y = np.array([r["active"] for r in series])
    if len(set(y)) != 2:
        raise ValueError("Both eras required for evaluation")
    hit = np.array([r["p"] for r in series]) == y[:, None]
    delays = [
        next(
            (
                (date.fromisoformat(r["day"]) - CLOSURE).days
                for r in series
                if not r["active"] and not r["p"][j]
            ),
            None,
        )
        for j in range(3)
    ]
    return dict(
        title="Seasonal shutdown test" if seasonal else "Port Talbot shutdown",
        seasonal=seasonal,
        site="Port Talbot, Wales",
        start=series[0]["day"],
        watch=True,
        train=len(base),
        n=len(series),
        candidates=len(rows),
        models=(
            ["Fixed", "Seasonal", "Confirmed"]
            if seasonal
            else ["Always on", "One cold image", "Two cold images"]
        ),
        selected=selected.tolist(),
        series=series,
        threshold=threshold,
        center=center,
        spread=spread,
        delays=delays,
        scores=(~hit).mean(0).tolist(),
        accuracy=hit.mean(0).tolist(),
        balanced=np.mean([hit[y == i].mean(0) for i in (0, 1)], 0).tolist(),
        phases=[
            dict(n=int((y == i).sum()), correct=hit[y == i].sum(0).tolist())
            for i in (0, 1)
        ],
    )


def regions():
    panels = read("field.json")["oil"]
    panels.update({"3": read("external.json")["gulf"], "5": read("lead.json")["oil"]})
    flows = read("flows.json")
    out = []
    for i, name in enumerate(REGIONS, 1):
        rates = flows[str(i)]
        rows = [r for r in panels[str(i)] if r[0] >= rates[0][0]]
        # Preserve the original regional calendar for both seasonal terms.
        offset = len(panels[str(i)]) - len(rows)
        plain = inventory(rows, start="2000", week_offset=offset)
        augmented = inventory(rows, start="2000", flows=rates, week_offset=offset)
        matched = []
        for a, b in zip(plain, augmented, strict=True):
            if a[:3] != b[:3]:
                raise ValueError("Unequal weekly targets")
            matched.append((a[0], name, a[2], 0, a[-1], b[-1]))
        for earlier in [True, False]:
            sample = [r for r in matched if (r[0] < "2015") == earlier]
            label = "early" if earlier else "recent"
            result = score(
                "oil",
                sample,
                f"{name} crude flows ({label})",
                "Million barrels",
                ["No change", "Stock ridge", "With flows"],
                "One release ahead. The final model adds lagged refinery input and import rates. Reference dates precede publication. Revised historical inputs can differ from first reports.",
            )
            out.append(result)
    return out


if __name__ == "__main__":
    print(
        json.dumps(
            dict(
                oil=regions(),
                factory=detector(read("wales.json")),
                seasonal=seasonal_test(read("wales.json"), read("wales_extra.json")),
            ),
            separators=(",", ":"),
            allow_nan=False,
        )
    )
