"""Guard the observation cutoffs used by the furnace and oil demos."""

from unittest import TestCase
from basis import forecast
from challenge import inventory
from furnace import redcar
from revisit import read


class FurnaceTests(TestCase):
    def test_only_trailing_heat(self):
        rows = read("redcar.json")
        series = redcar(rows)["series"]
        first_idle = next(r for r in series if not r["active"])
        self.assertEqual(first_idle["window"], 1)
        self.assertEqual(first_idle["signal"], first_idle["raw"])
        for _, day, _, grid in rows:
            if day > first_idle["day"]:
                grid[220] = 500
        after = redcar(rows)["series"]
        end = series.index(first_idle) + 1
        self.assertEqual(after[:end], series[:end])
        self.assertNotEqual(after[end:], series[end:])

    def test_duplicate_and_invalid_date(self):
        rows = read("redcar.json")
        with self.assertRaises(ValueError):
            redcar([rows[0], *rows])
        rows[0][1] = "2015-09-15"
        with self.assertRaises(ValueError):
            redcar(rows)


class StorageTests(TestCase):
    def setUp(self):
        self.s = read("challenge.json")["oil"][-350:]
        self.p = read("basis.json")[-350:]

    def test_one_week_matches_existing(self):
        self.assertEqual(
            [r[4] for r in forecast(self.s, self.p, 1)],
            [r[-1] for r in inventory(self.s)],
        )

    def test_unreleased_observations(self):
        before = forecast(self.s, self.p, 4)[-1]
        for r in self.s[-4:]:
            r[1] += 2000
        for r in self.p[-6:]:
            r[2] += 100
        after = forecast(self.s, self.p, 4)[-1]
        self.assertEqual(before[3:], after[3:])
        self.assertAlmostEqual(after[2] - before[2], 2)

    def test_unclipped_target(self):
        before = inventory(self.s, clipped=True)[-1]
        self.s[-1][1] += 10000
        after = inventory(self.s, clipped=True)[-1]
        self.assertEqual(before[3:], after[3:])
        self.assertAlmostEqual(after[2] - before[2], 10)

    def test_reject_misaligned_or_nonfinite(self):
        with self.assertRaises(ValueError):
            forecast(self.s, self.p[1:], 4)
        self.p[-1][2] = float("nan")
        with self.assertRaises(ValueError):
            forecast(self.s, self.p, 4)

    def test_window_methods_use_settled_history(self):
        for method in ["blend", "expand"]:
            for h in [1, 4]:
                with self.subTest(method=method, h=h):
                    before = forecast(self.s, self.p, h, method=method)
                    changed = [list(row) for row in self.s]
                    for row in changed[-h:]:
                        row[1] += 5000
                    after = forecast(changed, self.p, h, method=method)
                    self.assertEqual([r[3:] for r in before], [r[3:] for r in after])
                    self.assertAlmostEqual(after[-1][2] - before[-1][2], 5)
                    self.assertEqual(before[-1][4], forecast(self.s, self.p, h)[-1][4])


class AshlandTests(TestCase):
    def test_phase_boundaries(self):
        rows = read("ashland.json")
        result = redcar(rows, ashland=True)
        for record in result["series"]:
            self.assertFalse(record["day"].startswith("2015-12"))
            self.assertEqual(record["active"], int(record["day"] < "2015-12"))
        self.assertEqual(result["selected"], redcar(read("redcar.json"))["selected"])
        self.assertEqual(result["train"], 0)
        self.assertEqual(result["n"], sum(r["n"] for r in result["phases"]))


class TimingTests(TestCase):
    def test_only_settled_errors_enter_range(self):
        from basis import uncertainty

        rows = [[str(i), "Cushing", i, 0, 2, 4] for i in range(109)]
        original = uncertainty(rows, 4)
        self.assertEqual(list(original["bands"]), ["107", "108"])
        for r in rows[104:]:
            r[2] += 999
        revised = uncertainty(rows, 4)
        self.assertEqual(original["bands"]["107"], revised["bands"]["107"])
        self.assertEqual(original["bands"]["107"][0], [-93, 93])
