"""Run each project independently with deterministic examples or CSV data."""
import argparse
import csv
from datetime import date, timedelta
from math import exp, sin
import json
from random import Random

from backtest import Bar, crossover, metrics, simulate
from options import black_scholes, monte_carlo
from risk import risk_model
from strategy import study

def demo_bars():
    rng = Random(7)
    day, close = date(2020, 1, 1), 100.0
    bars = []
    while len(bars) < 1_250:
        if day.weekday() < 5:
            opening = close * exp(rng.gauss(0, 0.002))
            close = opening * exp(0.0002 + 0.004 * sin(len(bars) / 28) + rng.gauss(0, 0.01))
            bars.append(Bar(day.isoformat(), opening, close))
        day += timedelta(days=1)
    return bars

def load_bars(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        return [Bar(date.fromisoformat(row["date"]).isoformat(), float(row["open"]), float(row["close"]))
                for row in csv.DictReader(file)]

def load_returns(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        assets = {name: [] for name in reader.fieldnames or [] if name != "date"}
        previous = None
        for row in reader:
            current = date.fromisoformat(row["date"])
            if previous is not None and current <= previous:
                raise ValueError("Returns dates must be increasing")
            previous = current
            for name, series in assets.items():
                series.append(float(row[name]))
        return assets

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="project", required=True)
    for name in ("backtest", "strategy", "risk"):
        commands.add_parser(name).add_argument("--csv")
    options = commands.add_parser("options")
    for name, default in (("spot", 100), ("strike", 100), ("rate", 0.05), ("vol", 0.2), ("years", 1)):
        options.add_argument("--" + name, type=float, default=default)
    options.add_argument("--kind", choices=("call", "put"), default="call")
    options.add_argument("--paths", type=int, default=10_000)
    args = parser.parse_args()
    if args.project == "options":
        values = (args.spot, args.strike, args.rate, args.vol, args.years, args.kind)
        result = {"black_scholes": black_scholes(*values), **monte_carlo(*values, paths=args.paths)}
    elif args.project == "risk":
        rng = Random(12)
        common = [rng.gauss(0, 0.008) for _ in range(600)]
        assets = load_returns(args.csv) if args.csv else {
            name: [beta * factor + rng.gauss(0, noise) for factor in common]
            for name, beta, noise in (("A", 1, 0.005), ("B", 0.5, 0.009), ("C", -0.2, 0.004))}
        result = risk_model(assets)
    else:
        bars = load_bars(args.csv) if args.csv else demo_bars()
        if args.project == "strategy":
            result = study(bars)
        else:
            equity, fills = simulate(bars, crossover(20, 50))
            result = {"bars": len(bars), "fills": len(fills), "final_equity": equity[-1], **metrics(equity)}
    if args.project != "options":
        result["data_source"] = "user-supplied CSV" if args.csv else "synthetic demonstration"
    print(json.dumps(result, indent=2, allow_nan=False))

if __name__ == "__main__":
    main()
