"""Build an offline report from demonstrations or replacement time series."""

import argparse
import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

import clusters
import crash
import datasets
import paths
import tanks
from signals import evaluate


def read(path, columns=None):
    with open(path, encoding="utf-8-sig", newline="") as f:
        header, *rows = csv.reader(f)
    if not header or header[0] != "date" or (columns and header[1:] != columns):
        raise ValueError(f"Expected date and {columns or 'asset names'}")
    if len(set(header)) != len(header) or not all(
        re.fullmatch(r"[A-Za-z0-9_.^-]+", h) for h in header
    ):
        raise ValueError("Use distinct simple column names")
    if not rows or any(len(row) != len(header) for row in rows):
        raise ValueError("Empty or ragged input")
    dates = [row[0] for row in rows]
    stamps = [datetime.fromisoformat(d.replace("Z", "+00:00")) for d in dates]
    if any(d.utcoffset() not in (None, timezone.utc.utcoffset(None)) for d in stamps):
        raise ValueError("Use UTC dates")
    times = [d.replace(tzinfo=None) for d in stamps]
    if sorted(set(times)) != times:
        raise ValueError("Dates must be unique and increasing")
    return header[1:], dates, np.array([row[1:] for row in rows], float)


def build(a):
    data = {}
    for key, default, names in [
        ("factory", datasets.earnings, ["heat_c", "surprise_pp"]),
        ("oil", datasets.inventories, ["fill_pct", "next_return_pct"]),
    ]:
        path = getattr(a, key)
        if path:
            _, labels, rows = read(path, names)
            x, y = rows.T
        else:
            data[key] = default()
            continue
        if key == "oil" and not np.all((np.asarray(x) >= 0) & (np.asarray(x) <= 100)):
            raise ValueError("Fill outside 0 to 100")
        data[key] = dict(
            evaluate(x, y), labels=labels[8:], signal=x[8:], custom=bool(path)
        )
    data["oil"].update(tanks.cushing())
    manual = any(v is not None for v in [a.spot, a.drift, a.vol, a.days])
    if a.prices and manual:
        raise ValueError("Choose monthly calibration or manual parameters")
    if a.prices:
        _, months, px = read(a.prices, ["adjusted_close"])
        ordinals = [int(d[:4]) * 12 + int(d[5:7]) for d in months]
        if not np.all(np.diff(ordinals) == 1):
            raise ValueError("Monthly calibration requires consecutive months")
        data["paths"] = dict(
            paths.calibrated(px[:, 0], a.seed, a.count),
            symbol="Imported",
            start=months[-73][:7],
            end=months[-1][:7],
        )
    elif manual:
        params = dict(
            spot=a.spot if a.spot is not None else 100.0,
            drift=a.drift if a.drift is not None else 0.07,
            vol=a.vol if a.vol is not None else 0.25,
            days=a.days if a.days is not None else 252,
            seed=a.seed,
        )
        data["paths"] = dict(paths.simulate(**params, count=a.count), **params)
    else:
        symbols, prices, dates = clusters.prices()
        if a.symbol not in symbols:
            raise ValueError("Choose one of " + ", ".join(symbols))
        data["paths"] = dict(
            paths.calibrated(prices[:, symbols.index(a.symbol)], a.seed, a.count),
            symbol=a.symbol,
            start=dates[-73][:7],
            end=dates[-1][:7],
        )
    if a.returns:
        names, labels, r = read(a.returns)
        if not a.periods:
            raise ValueError("Supply --periods for your returns")
    else:
        names, r = clusters.history()
        labels = list(clusters.prices()[2][1:])
    data["clusters"] = dict(
        clusters.rolling(names, r, a.groups, a.periods if a.returns else 12, a.fee),
        dates=labels,
        custom=bool(a.returns),
    )
    if a.btc:
        _, labels, iv = read(a.btc, ["iv7", "iv30", "iv90"])
        data["btc"] = dict(crash.replay(iv), labels=labels, custom=True)
    else:
        data["btc"] = datasets.event(a.event) if a.event else datasets.event()
    # Show the pinned backtests only with the corresponding bundled study.
    audit = json.loads((Path(__file__).parent / "results/summary.json").read_text())
    replications = json.loads(
        (Path(__file__).parent / "replications/summary.json").read_text()
    )
    replications["earlier"] = json.loads(
        (Path(__file__).parent / "replications/earlier.json").read_text()
    )
    for key, study in replications.items():
        with (Path(__file__).parent / "replications" / (key + ".csv")).open(
            encoding="utf8"
        ) as f:
            reader = csv.reader(f)
            header = next(reader)
            study["rows"] = [[row[0], row[1], *map(float, row[2:])] for row in reader]
            if len(study["rows"]) != study["count"] or len(header) != (
                9 if key == "bands" else 6
            ):
                raise ValueError("Incomplete independent tests. Rebuild results.")
    panels = {
        "factory": ["mills"],
        "oil": ["oil_move", "oil_risk", "earlier"],
        "paths": ["bands"],
        "clusters": ["allocation"],
        "btc": ["stress"],
    }
    for key, result in audit.items():
        with (Path(__file__).parent / "results" / (key + ".csv")).open(
            encoding="utf8"
        ) as f:
            reader = csv.reader(f)
            header = next(reader)
            if header[3:] != result["models"]:
                raise ValueError("Validation columns changed. Rebuild results.")
            result["rows"] = [[row[0], row[1], *map(float, row[2:])] for row in reader]
            if len(result["rows"]) != result["n"]:
                raise ValueError("Incomplete validation results")
    external = json.loads(Path(__file__).with_name("external.json").read_text())
    sensitivity = json.loads(
        Path(__file__).with_name("heat_sensitivity.json").read_text()
    )
    for study, key in zip(external["factory"], ["eps", "gross_margin"], strict=True):
        study["sensitivity"] = sensitivity[key]
    field = json.loads(Path(__file__).with_name("field.json").read_text())
    granite = field.pop("factory")
    granite["title"] = "Granite City activity"
    granite["start"] = granite["series"][0]["day"]
    grids = {
        d: (name, values)
        for name, d, _, values in json.loads(
            (Path(__file__).parent / "data/granite.json").read_text()
        )
    }
    for record in granite["series"]:
        record["id"], record["grid"] = grids[record["day"]]
    for key, studies in field.items():
        external[key].extend(studies)
    revisit = json.loads(Path(__file__).with_name("revisit.json").read_text())
    repeat = revisit.pop("factory")
    extra_grids = {
        d: (name, values)
        for name, d, _, values in json.loads(
            (Path(__file__).parent / "data/revisit.json").read_text()
        )
    }
    for record in repeat["series"]:
        record["id"], record["grid"] = extra_grids[record["day"]]
    for key, studies in revisit.items():
        external[key].extend(studies)
    cross = json.loads(Path(__file__).with_name("cross.json").read_text())
    zug = cross.pop("factory")
    zug["site"] = "Zug Island, Michigan"
    site_grids = {
        d: (name, values)
        for name, d, _, values in json.loads(
            (Path(__file__).parent / "data/zug.json").read_text()
        )
    }
    for record in zug["series"]:
        record["id"], record["grid"] = site_grids[record["day"]]
    for key, studies in cross.items():
        external[key].extend(studies)
    local = json.loads(Path(__file__).with_name("local.json").read_text())
    calibrated = local["factory"]
    calibrated["site"] = "Zug Island, Michigan"
    calibrated["local"] = True
    second_grids = {
        d: (name, values)
        for name, d, _, values in json.loads(
            (Path(__file__).parent / "data/zug_extra.json").read_text()
        )
    }
    for record in calibrated["series"]:
        record["id"], record["grid"] = second_grids[record["day"]]
    local["btc"][0]["pending"] = local["pending"]
    external["btc"].extend(local["btc"])
    watch = json.loads(Path(__file__).with_name("watch.json").read_text())
    for key, name in [("factory","wales.json"), ("seasonal","wales_extra.json")]:
        grids = {d:(scene,g) for scene,d,_,g in json.loads((Path(__file__).parent/"data"/name).read_text())}
        for r in watch[key]["series"]:
            r["id"], r["grid"] = grids[r["day"]]
    external["oil"].extend(watch["oil"])
    external["oil"].extend(json.loads(Path(__file__).with_name("basis.json").read_text()))
    trials = json.loads(Path(__file__).with_name("furnace.json").read_text())
    redcar = trials.pop("factory")
    site_images = {d:(name,g) for name,d,_,g in json.loads((Path(__file__).parent/"data/redcar.json").read_text())}
    for record in redcar["series"]:
        record["id"],record["grid"]=site_images[record["day"]]
    ashland = trials.pop("ashland")
    site_images = {d:(name,g) for name,d,_,g in json.loads((Path(__file__).parent/"data/ashland.json").read_text())}
    for record in ashland["series"]:
        record["id"],record["grid"]=site_images[record["day"]]
    for key, studies in trials.items():
        external[key].extend(studies)
    lead = json.loads(Path(__file__).with_name("lead.json").read_text())
    for key, studies in lead.items():
        external[key].extend(studies)
    challenge = json.loads(Path(__file__).with_name("challenge.json").read_text())
    diagnostics = json.loads(Path(__file__).with_name("diagnostics.json").read_text())
    archive = json.loads(Path(__file__).with_name("forecasts.json").read_text())
    scored = {}
    if a.outcomes:
        from datetime import date
        from settle import score

        if (
            not a.outcomes.is_dir()
            or a.out.resolve() == Path(__file__).with_name("report.html").resolve()
            or a.out.exists()
        ):
            raise ValueError("Supply an outcomes directory and a new --out HTML path")
        scored = score(archive, a.outcomes, date.today())
    transfer = json.loads(Path(__file__).with_name("transfer.json").read_text())
    for name, keys in {
        "factory": ["heat"],
        "oil": ["oil", "weekly", "oil_size"],
        "paths": ["stock", "stock_size", "sector"],
        "clusters": ["clusters"],
        "btc": ["btc"],
    }.items():
        study = data[name]
        if study.get("custom") or study.get("imported"):
            continue
        if name == "paths" and study.get("symbol") not in (
            "MSFT",
            "IBM",
            "AAPL",
            "XRX",
            "AMZN",
            "GOOGL",
            "ADBE",
        ):
            continue
        if name == "clusters" and (a.groups != 3 or a.fee != 10):
            continue
        if name == "factory":
            study["granite"] = granite
            study["redcar"] = redcar
            study["ashland"] = ashland
            study["revisit"] = repeat
            study["zug"] = zug
            study["calibrated"] = calibrated
            study["wales"] = [watch["factory"],watch["seasonal"]]
            study["gary"] = json.loads(
                Path(__file__).with_name("mill.json").read_text()
            )
        study["diagnostics"] = diagnostics[name]
        study["batch"] = archive[name]
        if name in scored:
            study["settlement"] = scored[name]
        study["external"] = external[name]
        study["challenge"] = challenge[name]
        study["transfer"] = transfer[name]
        study["replications"] = {key: replications[key] for key in panels[name]}
        study["audit"] = {key: audit[key] for key in keys}
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--event", type=Path)
    mode.add_argument("--btc", type=Path)
    for name in ("factory", "oil", "returns", "prices"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--symbol", default="MSFT")
    for name in ("spot", "drift", "vol", "days"):
        parser.add_argument("--" + name, type=int if name == "days" else float)
    for name, default in dict(
        fee=10.0, count=100000, groups=3, seed=19, periods=0
    ).items():
        parser.add_argument("--" + name, type=type(default), default=default)
    parser.add_argument("--out", type=Path, default=Path("report.html"))
    parser.add_argument("--outcomes", type=Path)
    args = parser.parse_args()
    payload = json.dumps(build(args), default=lambda x: x.tolist(), allow_nan=False)
    template = Path(__file__).with_name("template.html").read_text(encoding="utf8")
    template = template.replace(
        "/*OUTCOMES*/",
        Path(__file__).with_name("outcomes.js").read_text(encoding="utf8"),
    )
    if (
        args.out.suffix != ".html"
        or args.out.resolve() == Path(__file__).with_name("template.html").resolve()
    ):
        parser.error("Choose an HTML output distinct from the template")
    args.out.write_text(
        template.replace("__STUDY_DATA__", payload.replace("<", r"\u003c")),
        encoding="utf8",
    )
    print(args.out.resolve())
