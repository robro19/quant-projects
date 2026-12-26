"""Align EIA crude import and refinery input rates to the saved inventory calendar."""

import json
import sys
from pathlib import Path

from market_revisit import inventory_levels
from revisit import read


def collect(folder):
    dates = [r[0] for r in read("field.json")["oil"]["1"] if r[0] >= "1992-09-11"]
    result = {}
    for i in range(1, 6):
        area = f"PADD {i}"
        imports = inventory_levels(
            folder / f"WCEIMP{i}2", area, "Commercial Crude Oil Imports"
        )
        usage = inventory_levels(
            folder / f"WCRRIP{i}2", area, "Refiner Net Input of Crude Oil"
        )
        result[str(i)] = [[d, imports[d], usage[d]] for d in dates]
    return result


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(
        json.dumps(collect(Path(sys.argv[1])), allow_nan=False, separators=(",", ":"))
    )
