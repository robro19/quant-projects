"""Package a standalone forecasting page from local snapshots."""

import json
from pathlib import Path
from build_btc import aggregate, read_chunks

ROOT = Path(__file__).resolve().parent


def inputs():
    data = ROOT / "data"
    extra = json.loads((data / "challenge.json").read_text())
    oil = "date,cushing_kb,us_kb\n" + "\n".join(
        ",".join(map(str, r)) for r in extra["oil"]
    )
    btc = (
        (data / "validation/btc.csv").read_text().strip()
        + "\n"
        + "\n".join(",".join(map(str, r)) for r in extra["btc"])
    )
    btc += "\n" + ",".join(map(str, aggregate(read_chunks([data / "dec25.csv"]))[0]))
    return [
        (data / "desk/firms.csv").read_text(),
        oil,
        (data / "desk/stocks.csv").read_text(),
        btc,
    ]


def sector_csv():
    source = json.loads((ROOT / "data/lead.json").read_text())
    labels = {n: k for k, g in source["groups"].items() for n in g}
    return "month,symbol,return_pct,vol_pct,sector\n" + "\n".join(
        ",".join(map(str, [*r, labels[r[1]]])) for r in source["stocks"]
    )


if __name__ == "__main__":
    raw = json.dumps(inputs() + [sector_csv()], allow_nan=False).replace("<", r"\u003c")
    page = (
        (ROOT / "desk_template.html")
        .read_text()
        .replace("/*ENGINE*/", (ROOT / "desk.js").read_text())
        .replace("/*SCREEN*/", (ROOT / "screen.js").read_text())
        .replace("__SOURCES__", raw)
    )
    (ROOT / "desk.html").write_text(page, encoding="utf8")
