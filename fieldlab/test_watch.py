"""Guard the release calendar and operating-only baseline."""

import unittest
from copy import deepcopy

from challenge import inventory
from watch import detector, read, seasonal_test


class WatchTests(unittest.TestCase):
    def test_operating_only(self):
        rows = read("wales.json")
        result = detector(rows)
        original = deepcopy(rows)
        for row in rows:
            if row[1] >= "2020":
                row[3] = [0] * 441
        after = detector(rows)
        for key in ("train", "threshold", "selected", "spread"):
            self.assertEqual(result[key], after[key])
        with self.assertRaises(ValueError):
            detector(original + original[-1:])

    def test_confirmation(self):
        data = detector(read("wales.json"))
        self.assertEqual(data["delays"], [None, 17, 57])
        self.assertEqual(data["phases"][1]["correct"][2], 29)
        for r in data["series"]:
            if r["p"][2] == 0:
                self.assertEqual(r["p"][1], 0)

    def test_new_acquisitions(self):
        source = read("wales.json")
        extra = read("wales_extra.json")
        with self.assertRaises(ValueError):
            seasonal_test(source, extra + source[-1:])
        baseline = seasonal_test(source, extra)
        dates = {r[1] for r in source}
        self.assertTrue(all(r["day"] not in dates for r in baseline["series"]))
        for r in source:
            if r[1] >= "2020":
                r[3] = [800] * 441
        self.assertEqual(baseline, seasonal_test(source, extra))

    def test_flows_are_lagged(self):
        rates = read("flows.json")["3"][-400:]
        rows = read("external.json")["gulf"][-400:]
        self.assertEqual(len(inventory(rows, flows=rates)), len(rows) - 313)
        first = inventory(rows, flows=rates)[-1]
        rates[-1][1] *= 3
        rows[-1][1] += 100
        last = inventory(rows, flows=rates)[-1]
        self.assertNotEqual(first[2], last[2])
        self.assertEqual(first[-1], last[-1])
        self.assertAlmostEqual(
            inventory(rows[:-1], upcoming=True, flows=rates[:-1])["change"], first[-1]
        )
        with self.assertRaises(ValueError):
            inventory(rows, flows=rates[:-1])
        rates[-1][1] = float("nan")
        with self.assertRaises(ValueError):
            inventory(rows, flows=rates)

    def test_reference_reproduction(self):
        rates = read("flows.json")["1"]
        rows = read("field.json")["oil"]["1"]
        short = rows[-len(rates) :]
        # Preserve the seasonal phase after cutting unavailable early flow dates.
        old = inventory(rows)
        self.assertEqual(old, inventory(short, week_offset=len(rows) - len(short)))
