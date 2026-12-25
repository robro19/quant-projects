"""Join the Gary Works measurements to SEC facts and archived monthly prices."""

import csv
import json
import sys
from datetime import date
from pathlib import Path


def capture(folder):
    from gary import select

    scenes = []
    for item in select(json.loads((folder / "gary").read_text())["features"]):
        zones = json.loads((folder / (item["id"] + ".json")).read_text())
        scenes.append([item["id"], item["properties"]["datetime"][:10], *zones])
    facts = json.loads((folder / "0001163302").read_text())["facts"]["us-gaap"]
    series = {}
    for key, unit in [
        ("Revenues", "USD"),
        ("OperatingIncomeLoss", "USD"),
        ("EarningsPerShareDiluted", "USD/shares"),
    ]:
        for r in facts[key]["units"][unit]:
            if r["form"] != "10-Q" or not "2014" <= r["end"] <= "2025-03-31":
                continue
            end = date.fromisoformat(r["end"])
            if (
                not 80 <= (end - date.fromisoformat(r["start"])).days <= 100
                or not 0 < (date.fromisoformat(r["filed"]) - end).days <= 90
            ):
                continue
            series.setdefault((r["end"], r["filed"], r["accn"]), {})[key] = r["val"]
    reports = [
        [d, f, a, r["Revenues"], r["OperatingIncomeLoss"], r["EarningsPerShareDiluted"]]
        for (d, f, a), r in sorted(series.items())
        if len(r) == 3
    ]
    if len(reports) != 34 or len(set(r[0] for r in reports)) != 34:
        raise ValueError("Quarterly SEC facts changed")
    prices = {}
    for key in ("WPU1017", "WPU1012"):
        with (folder / key).open() as f:
            for r in csv.DictReader(f):
                d = r["observation_date"][:7]
                if "2013" <= d < "2025-03":
                    prices.setdefault(d, []).append(float(r[key]))
    return dict(scenes=scenes, reports=reports, prices=prices)


if __name__ == "__main__":
    data = capture(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)
