import io
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

import clusters
import crash
import factory
import paths
import tanks
from extract import extract
from run import read
from signals import evaluate


class Studies(unittest.TestCase):
    def test_scene_files_and_scaling(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            zone = np.array([[1] * 5, [2] * 5], dtype="uint8")
            dn = np.where(zone == 1, 45000, 44000).astype("uint16")
            qa = np.zeros_like(dn)
            for name, band in [("t", dn), ("q", qa), ("z", zone)]:
                Image.fromarray(band).save(root / (name + ".tif"))
            path = root / "manifest.csv"
            path.write_text(
                "date,thermal,qa,zones,surprise_pp\n2022,t.tif,q.tif,z.tif,5"
            )
            result = io.StringIO()
            extract(path, result)
            self.assertAlmostEqual(
                float(result.getvalue().splitlines()[1].split(",")[1]), 3.41802
            )
            qa[0, :3] = 8
            with self.assertRaises(ValueError):
                factory.anomaly(dn, qa, zone)

    def test_rotated_shadows(self):
        y, x = np.indices((101, 101)) - 50
        image = np.where(y + np.sqrt(np.maximum(0, 45**2 - x * x)) < 15, 15, 180)
        for k in range(4):
            value = tanks.inspect(np.rot90(image, -k), 50, 50, 45, 0.5, 20, 45, k * 90)
            self.assertAlmostEqual(value["fill"], 0.625, delta=0.025)
        with self.assertRaises(ValueError):
            tanks.inspect(image * 0, 50, 50, 45, 0.5, 20, 45, 0)

    def test_future_target_isolation(self):
        x = np.arange(20.0)
        y = 2 * x - 3
        expected = evaluate(x, y)
        self.assertAlmostEqual(expected["mae"], 0)
        y[13:] += 1000
        np.testing.assert_allclose(
            evaluate(x, y)["forecast"][:6], expected["forecast"][:6]
        )

    def test_constant_feature(self):
        d = evaluate(np.ones(12), np.arange(12))
        np.testing.assert_equal(d["forecast"], d["baseline"])

    def test_simulation(self):
        d = paths.simulate(days=40)
        self.assertLess(abs(d["mean"] - d["expected"]), 5 * d["se"])
        self.assertTrue((np.diff(d["bands"][1:], axis=0) >= 0).all())
        np.testing.assert_equal(d["bands"], paths.simulate(days=40)["bands"])

    def test_deterministic(self):
        d = paths.simulate(vol=0, days=20, count=10)
        self.assertAlmostEqual(d["mean"], d["expected"])
        self.assertEqual(d["breach"], 0)

    def test_clusters(self):
        a, b = np.random.default_rng(10).normal(0, 0.02, (2, 60))
        r = np.stack([a, a * 2, b, b * 3], axis=1)
        result = clusters.allocate(list("ABCD"), r, 2)
        weights = result["weights"]
        self.assertAlmostEqual(weights.sum(), 1)
        self.assertAlmostEqual(weights[result["groups"] == 1].sum(), 0.5)
        ids = dict(zip(result["names"], result["groups"]))
        self.assertEqual(ids["A"], ids["B"])
        r[42:] *= 4
        np.testing.assert_equal(
            clusters.allocate(list("ABCD"), r, 2)["weights"], weights
        )

    def test_crash(self):
        result = crash.replay(crash.SCENARIO)
        np.testing.assert_equal(result["peak_lag"], [0, 1, 2])
        self.assertEqual(result["inverted"], 7)
        with self.assertRaises(ValueError):
            crash.replay([[1, 2, np.nan]] * 4)

    def test_dates(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "data.csv"
            p.write_text("date,A,B\n2021,1,2\n2021,3,4")
            with self.assertRaises(ValueError):
                read(p)
