"""Synthetic unit fixtures test scoring behaviour only, never published as outcomes."""

import json
import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from forward import BASE, filing_test, weekly_model
from prepare_transfer import FIRMS
from settle import filing, score, weekly_actual


class ForecastTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.book = json.loads((BASE / "forecasts.json").read_text())

    def test_snapshot(self):
        self.assertEqual(sum(len(r["values"]) for r in self.book.values()), 57)
        self.assertIsNone(self.book["factory"]["replay"]["ci"])
        w = np.array(list(self.book["clusters"]["values"].values()))
        np.testing.assert_allclose(w.sum(axis=0), 1)
        self.assertTrue((w >= 0).all())
        self.assertEqual(
            self.book["paths"]["values"].keys(), self.book["clusters"]["values"].keys()
        )
        for values in self.book["paths"]["values"].values():
            self.assertTrue(all(-100 < lo < hi for lo, hi in values))

    def test_empty_score(self):
        report = score(self.book, self.folder, date(2027, 2, 1))
        self.assertEqual(sum(s["pending"] for s in report.values()), 57)
        self.assertTrue(all("mean_loss" not in s for s in report.values()))

    def test_missing_stocks(self):
        for i, s in enumerate(self.book["paths"]["values"]):
            (self.folder / (s + ".csv")).write_text(
                "timestamp,adjusted_close\n2026-12-31,100\n2027-01-29,101\n"
            )
            if i == 0:
                x = score(self.book, self.folder, date(2027, 2, 1))
                self.assertNotIn("net_return", x["clusters"])
                self.assertEqual(x["paths"]["pending"], 23)
        report = score(self.book, self.folder, date(2027, 2, 1))
        np.testing.assert_allclose(report["clusters"]["net_return"], [0.899] * 3)
        self.assertEqual(report["paths"]["pending"], 0)
        before = score(self.book, self.folder, date(2027, 1, 20))
        self.assertEqual(before["paths"]["pending"], 24)

    def test_filing_revision(self):
        cik = FIRMS["AA"]
        facts = [
            {
                "start": "2027-01-01",
                "end": "2027-03-31",
                "filed": day,
                "form": "10-Q",
                "accn": "fixture",
                "val": val,
            }
            for day, val in [("2027-05-01", 4), ("2027-04-15", 2)]
        ]
        (self.folder / f"{cik:010d}").write_text(
            json.dumps(
                {
                    "cik": cik,
                    "facts": {
                        "us-gaap": {
                            "EarningsPerShareDiluted": {"units": {"USD/shares": facts}}
                        }
                    },
                }
            )
        )
        self.assertIsNone(filing(self.folder, "AA", "2026-12-25", date(2027, 4, 1)))
        self.assertEqual(
            filing(self.folder, "AA", "2026-12-25", date(2027, 6, 1))["actual"], 2
        )

    def test_daily_calendar(self):
        p = self.folder / "CBBTCUSD"
        end = date(2027, 1, 3)
        rows = [f"{end - timedelta(days=i)},100" for i in range(8)]
        p.write_text("observation_date,CBBTCUSD\n" + "\n".join(rows))
        self.assertIsNone(weekly_actual(p, p.name, end))
        self.assertEqual(weekly_actual(p, p.name, end + timedelta(days=1)), 0)
        p.write_text(p.read_text() + "\n" + rows[0])
        with self.assertRaises(ValueError):
            weekly_actual(p, p.name, date(2027, 1, 6))
        p = self.folder / "DCOILBRENTEU"
        p.write_text(
            "observation_date,DCOILBRENTEU\n"
            + "\n".join(f"2026-12-{i},80" for i in (24, 29, 30, 31))
        )
        self.assertEqual(weekly_actual(p, p.name, date(2027, 1, 7)), 0)

    def test_information_cutoff(self):
        rows = [
            [str(date(2026, 12, 20) - timedelta(weeks=i)), 10 + i % 7]
            for i in reversed(range(112))
        ]
        before = weekly_model(rows, "2026")[0]
        rows[-2][1] = 900
        after = weekly_model(rows, "2026")[0]
        self.assertEqual(before[-1], after[-1])
        with self.assertRaises(ValueError):
            weekly_model(rows[:-1], "2026")

    def test_unavailable_filings(self):
        rows = [(f"{y}-03-31", "AA", f"{y}-04-30", 1, "") for y in range(2018, 2026)]
        rows.append(("2026-03-31", "AA", "2026-04-30", 2, ""))
        before = filing_test(rows)
        rows.append(("2026-12-30", "AA", "2027-02-02", 100, ""))
        self.assertEqual(before, filing_test(rows))
