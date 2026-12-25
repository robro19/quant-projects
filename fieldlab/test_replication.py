import json
import unittest
from unittest.mock import patch
from datetime import date
import numpy as np

import replication as rep


class ReplicationTests(unittest.TestCase):
    def test_range_score(self):
        np.testing.assert_allclose(
            rep.interval_score(np.array([-3.0, 0.0, 4.0]), -2.0, 2.0), [24.0, 4.0, 44.0]
        )

    def test_equity_interval_is_ex_ante(self):
        dates, symbols, r, vol = rep.panel()
        expected = rep.stock_bands(dates, symbols, r, vol)
        vol[-1] *= 10
        r[-1] = 0.8
        actual = rep.stock_bands(dates, symbols, r, vol)
        self.assertNotEqual(expected[-1][2], actual[-1][2])
        np.testing.assert_equal([x[3:] for x in expected], [x[3:] for x in actual])
        self.assertTrue(
            all(
                row[3] < row[4] and row[5] < row[6] and row[7] < row[8]
                for row in expected
            )
        )

    def test_disjoint_companies(self):
        from research import equity_inputs, read

        old = set(equity_inputs()[2]) | set(read("sector_risk.csv")[0])
        self.assertFalse(old.intersection(rep.panel()[1]))

    def test_cost_and_one_sided_weights(self):
        dates, _, returns, _ = rep.panel()
        uncharged = rep.allocations(dates[:26], returns[:26], 0)
        paid = rep.allocations(dates[:26], returns[:26])
        np.testing.assert_allclose(uncharged[0][3], 100 * returns[24].mean())
        self.assertTrue(np.all(np.array(uncharged[0][3:]) > paid[0][3:]))
        returns[25] = -0.9
        self.assertEqual(uncharged[0], rep.allocations(dates[:26], returns[:26], 0)[0])

    def test_thermal_quality(self):
        for row in rep.load("mills.csv"):
            if row["scene"]:
                self.assertTrue(row["start"] <= row["captured"] <= row["end"])
                self.assertGreaterEqual(
                    min(int(row[k]) for k in ["plant_valid", "control_valid"]), 426
                )
            self.assertGreater(row["filed"], row["end"])

    def test_thermal_ablation(self):
        group = [x for x in rep.load("mills.csv") if x["symbol"] == "STLD"]
        first = rep.mill_records(group)[-1]
        current = next(r for r in group if r["end"] == first[0])
        current["plant_dn"] = 51000
        current["eps"] = 1000
        second = rep.mill_records(group)[-1]
        self.assertEqual(first[3:5], second[3:5])
        self.assertNotEqual(first[-1], second[-1])

    def test_oil_no_future_prices(self):
        rows = rep.load("weekly.csv")
        with patch("replication.load", return_value=rows):
            old = rep.oil()
            rows[-2].update(wti_avg="930", stocks_kb="8")
            new = rep.oil()
        for a, b in zip(old, new):
            self.assertEqual(a[-1][3:], b[-1][3:])
            self.assertNotEqual(a[-1][2], b[-1][2])

    def test_btc_close_anchor(self):
        rows = rep.load("btc.csv")
        with patch("replication.load", return_value=rows):
            a = rep.btc()[-1]
            rows[-1].update(rv="110", dvol="140")
            b = rep.btc()[-1]
        self.assertEqual(a[3:], b[3:])
        self.assertNotEqual(a[2], b[2])

    def test_calendar_continuity(self):
        for name, field, stride in [
            ("btc.csv", "date", 1),
            ("weekly.csv", "friday", 7),
        ]:
            dates = [date.fromisoformat(row[field]) for row in rep.load(name)]
            self.assertTrue(
                all((b - a).days == stride for a, b in zip(dates, dates[1:]))
            )

    def test_saved_scores(self):
        import csv

        directory = rep.ROOT.parents[1] / "replications"
        results = json.loads((directory / "summary.json").read_text())
        for key, stats in results.items():
            with (directory / (key + ".csv")).open() as f:
                lines = list(csv.reader(f))[1:]
            data = [(*row[:2], *map(float, row[2:])) for row in lines]
            self.assertEqual(len(data), stats["count"])
            self.assertTrue(all(x[0] >= rep.TESTS[key][0] for x in data))
            loss = rep.measure(key, data)
            expected = (
                loss.std(axis=0, ddof=1) * np.sqrt(12)
                if key == "allocation"
                else loss.mean(axis=0)
            )
            np.testing.assert_allclose(expected, stats["scores"], atol=1e-7)

    def test_early_stress_timing(self):
        import early_oil

        rows = rep.load("earlier_wti.csv")
        before = early_oil.forecasts(rows)
        rows[-2].update(daily_move=5000, last_quote=600, stocks_kb=500000)
        self.assertEqual(before, early_oil.forecasts(rows))
        test = [row for row in before if row[0] >= "1993"]
        summary = json.loads(
            (rep.ROOT.parents[1] / "replications/earlier.json").read_text()
        )
        self.assertEqual(summary["count"], len(test))
        np.testing.assert_allclose(
            rep.measure("earlier", test).mean(axis=0), summary["scores"]
        )
