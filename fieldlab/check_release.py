"""Rebuild all model results in isolation and verify the saved dashboard."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import json
import numpy as np


def equivalent(a, b):
    if isinstance(a, dict):
        if not isinstance(b, dict) or a.keys() != b.keys():
            raise ValueError("Different keys")
        for k in a:
            equivalent(a[k], b[k])
    elif isinstance(a, list):
        if len(a) != len(b):
            raise ValueError("Different row count")
        for v, w in zip(a, b):
            equivalent(v, w)
    elif isinstance(a, (float, int)):
        if not np.isclose(a, b, rtol=1e-6, atol=1e-7):
            raise ValueError(f"{a} != {b}")
    elif a != b:
        raise ValueError(f"{a} != {b}")


def read(path):
    if path.suffix == ".json":
        return json.loads(path.read_text())
    with path.open(newline="") as f:
        header, *rows = csv.reader(f)
    return [header, *[[r[0], r[1], *map(float, r[2:])] for r in rows]]


def main(browser):
    root = Path(__file__).resolve().parent
    with TemporaryDirectory() as folder:
        dest = Path(folder)
        shutil.copytree(root / "data", dest / "data")
        for p in [*root.glob("*.py"), root / "template.html"]:
            shutil.copy(p, dest)

        def run(*args):
            subprocess.run([sys.executable, *args], cwd=dest, check=True)

        shutil.copy(root / "outcomes.js", dest)
        shutil.copy(root / "quarter.json", dest)
        with (dest / "heat_sensitivity.json").open("w") as f:
            subprocess.run(
                [sys.executable, "heat_sensitivity.py"], cwd=dest, stdout=f, check=True
            )
        equivalent(
            read(root / "heat_sensitivity.json"), read(dest / "heat_sensitivity.json")
        )
        shutil.copy(root / "heat_sensitivity.json", dest)
        with (dest / "furnace.json").open("w") as f:
            subprocess.run([sys.executable, "furnace.py"], cwd=dest, stdout=f, check=True)
        equivalent(read(root / "furnace.json"), read(dest / "furnace.json"))
        shutil.copy(root / "furnace.json", dest)
        with (dest / "basis.json").open("w") as f:
            subprocess.run([sys.executable, "basis.py"], cwd=dest, stdout=f, check=True)
        equivalent(read(root / "basis.json"), read(dest / "basis.json"))
        shutil.copy(root / "basis.json", dest)
        with (dest / "watch.json").open("w") as f:
            subprocess.run([sys.executable, "watch.py"], cwd=dest, stdout=f, check=True)
        equivalent(read(root / "watch.json"), read(dest / "watch.json"))
        shutil.copy(root / "watch.json", dest)
        shutil.copy(root / "dec27.json", dest)
        with (dest / "local.json").open("w") as f:
            subprocess.run([sys.executable, "local_test.py"], cwd=dest, stdout=f, check=True)
        equivalent(read(root / "local.json"), read(dest / "local.json"))
        equivalent(read(root / "dec27.json"), read(dest / "local.json")["pending"])
        shutil.copy(root / "local.json", dest)
        with (dest / "cross.json").open("w") as f:
            subprocess.run([sys.executable, "cross.py"], cwd=dest, stdout=f, check=True)
        equivalent(read(root / "cross.json"), read(dest / "cross.json"))
        shutil.copy(root / "cross.json", dest)
        with (dest / "revisit.json").open("w") as f:
            subprocess.run([sys.executable, "revisit.py"], cwd=dest, stdout=f, check=True)
        equivalent(read(root / "revisit.json"), read(dest / "revisit.json"))
        shutil.copy(root / "revisit.json", dest)
        with (dest / "field.json").open("w") as f:
            subprocess.run(
                [sys.executable, "field_models.py"], cwd=dest, stdout=f, check=True
            )
        equivalent(read(root / "field.json"), read(dest / "field.json"))
        shutil.copy(root / "field.json", dest)
        with (dest / "lead.json").open("w") as f:
            subprocess.run([sys.executable, "lead.py"], cwd=dest, stdout=f, check=True)
        equivalent(read(root / "lead.json"), read(dest / "lead.json"))
        shutil.copy(root / "lead.json", dest)
        with (dest / "external.json").open("w") as f:
            subprocess.run(
                [sys.executable, "external.py"], cwd=dest, stdout=f, check=True
            )
        equivalent(read(root / "external.json"), read(dest / "external.json"))
        shutil.copy(root / "external.json", dest)
        with (dest / "mill.json").open("w") as f:
            subprocess.run(
                [sys.executable, "mill_test.py"], cwd=dest, stdout=f, check=True
            )
        equivalent(read(root / "mill.json"), read(dest / "mill.json"))
        shutil.copy(root / "mill.json", dest)
        for script in ["validate.py", "replication.py", "early_oil.py"]:
            run(script)
        for group in ("results", "replications"):
            expected = {
                p.name
                for p in (root / group).glob("*")
                if p.suffix in {".csv", ".json"}
            }
            if expected != {p.name for p in (dest / group).glob("*")}:
                raise ValueError("Result file inventory changed")
            for name in expected:
                equivalent(read(root / group / name), read(dest / group / name))
        with (dest / "forecasts.json").open("w") as f:
            subprocess.run(
                [sys.executable, "forward.py"], cwd=dest, stdout=f, check=True
            )
        equivalent(read(root / "forecasts.json"), read(dest / "forecasts.json"))
        shutil.copy(root / "forecasts.json", dest)
        with (dest / "diagnostics.json").open("w") as f:
            subprocess.run(
                [sys.executable, "diagnostics.py"], cwd=dest, stdout=f, check=True
            )
        equivalent(read(root / "diagnostics.json"), read(dest / "diagnostics.json"))
        shutil.copy(root / "diagnostics.json", dest)
        with (dest / "challenge.json").open("w") as f:
            subprocess.run(
                [sys.executable, "challenge.py"], cwd=dest, stdout=f, check=True
            )
        equivalent(read(root / "challenge.json"), read(dest / "challenge.json"))
        shutil.copy(root / "challenge.json", dest)
        run("transfer.py")
        equivalent(read(root / "transfer.json"), read(dest / "transfer.json"))
        # After numerical verification, render the exact published decimals.
        # BLAS implementations can differ in the least significant digits.
        for group in ("results", "replications"):
            shutil.copytree(root / group, dest / group, dirs_exist_ok=True)
        shutil.copy(root / "transfer.json", dest)
        run("run.py")
        run("-m", "unittest", "-q")
        if browser:
            run("browser_check.py")
            run("outcome_check.py")
        if (dest / "report.html").read_bytes() != (root / "report.html").read_bytes():
            print(
                "Dashboard differs bytewise. Check dependency versions and generated HTML."
            )
            raise SystemExit(1)
        print("All result files reproduced. Dashboard matched exactly.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", action="store_true")
    main(parser.parse_args().browser)
