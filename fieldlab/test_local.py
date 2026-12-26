from datetime import date
from pathlib import Path
import unittest
import numpy as np

from local_test import history, issue, local, read, settle, training


class LocalTests(unittest.TestCase):
    def test_separation(self):
        source, second = read("zug.json"), read("zug_extra.json")
        with self.assertRaises(ValueError):
            local(source, second + [source[0]])
        out = local(source, second)
        self.assertTrue(all(not training(r["day"]) for r in out["series"]))
        for r in source:
            if not training(r[1]):
                r[3] = [900] * 441
        self.assertEqual(out, local(source, second))

    def test_two_day_cutoff(self):
        rows = history()
        result = issue(rows)
        self.assertEqual(result["target"], "2026-12-27")
        self.assertEqual(result["status"], "pending")
        self.assertTrue(np.isfinite(result["forecasts"]).all())
        with self.assertRaises(ValueError):
            issue(rows[:-2] + rows[-1:])

    def test_refuse_unsettled_or_wrong_dates(self):
        path = Path(__file__).parent / "data/dec25.csv"
        with self.assertRaisesRegex(ValueError, "still open"):
            settle(path, date(2026, 12, 27))
        with self.assertRaisesRegex(ValueError, "Expected Dec"):
            settle(path, date(2026, 12, 28))
