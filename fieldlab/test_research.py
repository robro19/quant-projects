"""Anti-leakage and scoring checks for the forward studies."""

import unittest
from unittest.mock import patch

import numpy as np

import research as m
import validate as v


class ResearchTests(unittest.TestCase):
    def test_blind_selection(self):
        rows = [("2023-12-31", 1, 0, 0, 1, 2, 3), ("2024-01-31", 1, 0, 0, 7, 1, 2)]
        winner, scores = v.selection("stock", rows)
        self.assertEqual(winner, 2)
        rows[-1] = ("2024-01-31", 1, 0, 0, -100000, 1, 1)
        self.assertEqual(v.selection("stock", rows)[0], winner)

    def test_weights(self):
        train = np.random.default_rng(0).normal(size=(60, 7))
        w = m.minimum_variance(train, 0.2)
        self.assertAlmostEqual(w.sum(), 1)
        self.assertTrue((w >= 0).all() and (w <= 0.300001).all())

    def test_holdout_target_excluded(self):
        dates, values, names = m.equity_inputs()
        original = m.stock()[0]
        values[-1, :] = 0.45
        with patch("research.equity_inputs", return_value=(dates, values, names)):
            altered = m.stock()[0]
        self.assertNotEqual(original[-1][1], altered[-1][1])
        self.assertEqual(original[-1][2:], altered[-1][2:])

    def test_late_filing_excluded(self):
        baseline = m.heat()
        source = m.read

        def delayed(name):
            rows = source(name)
            if name == "clf.csv":
                rows[0]["filed"] = "2099-01-01"
                rows[0]["eps"] = 100000
            return rows

        with patch("research.read", side_effect=delayed):
            after = m.heat()
        self.assertEqual(after[-3][2:], baseline[-3][2:])
        self.assertLess(max(abs(x) for x in after[-1][2:]), 20)

    def test_market_close_timing(self):
        obs = [dict(rv=20 + i % 10, dvol=40 + i % 5, date=str(i)) for i in range(130)]
        with patch("research.read", return_value=obs):
            before = m.bitcoin()
            obs[-1].update(rv=900, dvol=1000)
            after = m.bitcoin()
        self.assertEqual(before[-1][2:], after[-1][2:])
        self.assertEqual(after[-1][1], 900)

    def test_oil_lag(self):
        obs = m.read("weekly.csv")
        with patch("research.read", return_value=obs):
            before = m.oil(True)[-1]
            obs[-2]["wti_avg"] = 999
            obs[-2]["stocks_kb"] = 1
            after = m.oil(True)[-1]
        self.assertNotEqual(before[1], after[1])
        self.assertEqual(before[2:], after[2:])

    def test_intervals(self):
        a = np.tile([1.0, 0.0, 0.0, 1.0], (35, 1))
        self.assertIsNone(v.paired("stock", a, 2))
        np.testing.assert_allclose(v.paired("weekly", a, 2), [1, 1])

    def test_real_calendar_is_complete(self):
        from datetime import date

        records = m.read("btc.csv")
        days = [date.fromisoformat(r["date"]) for r in records]
        self.assertEqual(len(days), (days[-1] - days[0]).days + 1)
        self.assertTrue(all((b - a).days == 1 for a, b in zip(days, days[1:])))
        dates, returns, names = m.equity_inputs()
        self.assertEqual(returns.shape, (len(dates), 7))
        self.assertEqual(len(set(x[:7] for x in dates)), len(dates))
        self.assertTrue(np.isfinite(returns).all() and (returns > -1).all())

    def test_aggregation_rejects_gaps(self):
        from datetime import datetime, timedelta
        from build_btc import aggregate

        hours = [
            (str(datetime(2025, 1, 1) + timedelta(hours=i)), 50, 100 + i)
            for i in range(48)
        ]
        self.assertEqual(aggregate(hours)[0][0], "2025-01-02")
        with self.assertRaises(ValueError):
            aggregate(hours[:30] + hours[31:])

    def test_sector_no_contemporaneous_leak(self):
        obs = m.read("sector_risk.csv")
        with patch("research.read", return_value=obs):
            before, names = m.sector_risk()
            obs[-1][names[-1]] = 500
            after, _ = m.sector_risk()
        self.assertNotEqual(before[-1][1], after[-1][1])
        np.testing.assert_equal(
            [x[2:] for x in before[-12:]], [x[2:] for x in after[-12:]]
        )

    def test_exported_scores_match_predictions(self):
        import json
        import csv

        folder = m.ROOT.parents[1] / "results"
        results = json.loads((folder / "summary.json").read_text())
        self.assertEqual(set(results), set(v.SPECS))
        for key, result in results.items():
            with self.subTest(key=key):
                with (folder / (key + ".csv")).open() as f:
                    header, *data = csv.reader(f)
                self.assertEqual(header[3:], result["models"])
                self.assertEqual(len(data), result["n"])
                values = np.array([r[2:] for r in data], float)
                np.testing.assert_allclose(
                    v.scores(values, key == "clusters"), result["scores"], atol=1e-7
                )
                self.assertTrue(all(r[0] >= v.SPECS[key][0] for r in data))
