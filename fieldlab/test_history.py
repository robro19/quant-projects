"""Snapshot integrity, timing, and out-of-sample regression tests."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

import clusters
import datasets
import paths
import tanks
from run import read
from signals import evaluate


class HistoricalTests(unittest.TestCase):
    def test_plant_join_and_release_lag(self):
        d = datasets.earnings()
        self.assertEqual((d["quarters"], d["scenes"]), (13, 38))
        self.assertEqual(d["training_counts"][-3:], [10] * 3)
        self.assertAlmostEqual(d["mae"], 0.99067, places=4)

    def test_delayed_outcomes_do_not_enter_training(self):
        x = np.arange(16.0)
        y = x.copy()
        y[6:8] = 1000
        result = evaluate(x, y, 8, x, x + 2)
        self.assertAlmostEqual(result["forecast"][0], 8)
        self.assertEqual(result["training_counts"][0], 6)

    def test_inventory_horizon(self):
        d = datasets.inventories()
        self.assertEqual(d["labels"][-1], "2025-12")
        self.assertEqual(len(d["labels"]), 80)
        rows = datasets.rows("crude.csv")
        self.assertAlmostEqual(
            d["actual"][-1],
            (float(rows[-1]["wti_usd"]) / float(rows[-2]["wti_usd"]) - 1) * 100,
        )
        self.assertEqual(d["training_counts"][0], 22)

    def test_real_image(self):
        a, b = tanks.cushing()["profiles"]
        self.assertAlmostEqual(a[1], 29.5, delta=1)
        self.assertAlmostEqual(b[1], 21.5, delta=1)
        self.assertTrue(a[0] < a[2])

    def test_no_calibration_leak(self):
        _, p, _ = clusters.prices()
        s = p[:, 2].copy()
        first = paths.calibrated(s, count=120)
        s[-12:] *= 2
        second = paths.calibrated(s, count=120)
        np.testing.assert_equal(first["bands"], second["bands"])
        np.testing.assert_equal(first["empirical"], second["empirical"])
        self.assertEqual(first["actual"] * 2, second["actual"])

    def test_rolling_timing_and_fees(self):
        r = np.random.default_rng(15).normal(0, 0.03, (40, 4))
        args = (list("ABCD"), r, 2)
        free = clusters.rolling(*args, fee_bps=0)
        paid = clusters.rolling(*args, fee_bps=20)
        self.assertTrue((paid["wealth"][:, -1] < free["wealth"][:, -1]).all())
        r[-1, 0] += 0.08
        other = clusters.rolling(*args, fee_bps=0)
        np.testing.assert_equal(other["wealth"][:, :-1], free["wealth"][:, :-1])
        self.assertTrue((other["wealth"][:, -1] > free["wealth"][:, -1]).all())

    def test_minimum_history(self):
        r = np.random.default_rng(7).normal(0, 0.02, (12, 2))
        self.assertEqual(clusters.rolling(["A", "B"], r, 2)["wealth"].shape, (2, 5))

    def test_utc_alignment(self):
        event = datasets.event()
        self.assertEqual(event["peak_time"], "2024-08-05 07:00")
        self.assertEqual(event["lag"], -6)
        self.assertEqual(len(event["labels"]), 193)
        rows = datasets.rows("deribit.csv")
        with patch("datasets.rows", return_value=rows[:80] + rows[81:]):
            with self.assertRaises(ValueError):
                datasets.event()

    def test_bad_timestamp(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "bad.csv"
            p.write_text("date,A,B\n2024-02-30,1,2")
            with self.assertRaises(ValueError):
                read(p)
