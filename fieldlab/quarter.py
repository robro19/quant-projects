"""Rebuild the frozen December Metallus estimates or score a subsequent filing."""

import argparse
import json
from datetime import date
from pathlib import Path

from external import thermal
from lead import mills

ROOT = Path(__file__).resolve().parent
TARGET = "2026-12-31"
ISSUED = "2026-12-25"


def issue():
    data = json.loads((ROOT / "data/lead.json").read_text())
    latest = json.loads((ROOT / "data/quarter.json").read_text())
    if len(latest) != 2 or any(not "2026-10-01" <= s[1] < "2026-12-01" for s in latest):
        raise ValueError("Unexpected acquisition window")
    data["scenes"].extend(latest)
    return {
        "issued": ISSUED,
        "target": TARGET,
        "issuer": "MTUS",
        "models": ["Last report", "History + prices", "Early heat"],
        "sales_millions": mills(data, False, TARGET),
        "gross_margin_pct": mills(data, True, TARGET),
        "thermal": thermal(data)[TARGET[:7]],
        "status": "pending",
    }


def score_filing(raw, today):
    from lead_sources import reports

    record = json.loads((ROOT / "quarter.json").read_text())
    from check_release import equivalent

    equivalent(record, issue())
    if record["target"] != TARGET:
        raise ValueError("Forecast changed")
    matches = [r for r in reports(raw, TARGET, today) if r[0] == TARGET]
    if not matches:
        return record
    _, filed, annual, sales, gross, nine = matches[0]
    if not TARGET < filed <= today or not nine or sales <= 0:
        raise ValueError("Invalid fourth quarter")
    prior = json.loads((ROOT / "data/lead.json").read_text())["reports"][-1]
    if prior[2] != nine:
        raise ValueError("Confirm the original nine-month filing")
    actual = {"sales_millions": sales / 1e6, "gross_margin_pct": 100 * gross / sales}
    return dict(
        **{k: v for k, v in record.items() if k != "status"},
        status="settled",
        actual=actual,
        annual=annual,
        nine_month=nine,
        filed=filed,
        absolute_errors={k: [abs(p - y) for p in record[k]] for k, y in actual.items()},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--facts",
        type=Path,
        help="SEC Companyfacts JSON downloaded after the annual report",
    )
    facts = parser.parse_args().facts
    result = (
        score_filing(json.loads(facts.read_text()), date.today().isoformat())
        if facts
        else issue()
    )
    print(json.dumps(result, indent=2, allow_nan=False))
