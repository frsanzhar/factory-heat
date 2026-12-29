import json
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from expanded import SITES, inputs, compare, price_features, read, ridge, score
from mills import BANDS


class Expanded(unittest.TestCase):
    def test_mills(self):
        expected = [((date(y, 1, 1) + timedelta(days=d)).isoformat(), band)
                    for y in range(2016, 2026) for d in range(0, 365, 8)
                    if (y, d) != (2022, 288) for band in BANDS]
        for site, (lat, lon) in SITES.items():
            keys = []
            for path in Path("raw").glob(f"{site}-*.json"):
                payload = json.loads(path.read_text())
                self.assertIn(f"latitude={lat}&longitude={lon}", payload["header"])
                for r in payload["subset"]:
                    self.assertEqual(len(r["data"]), 81)
                    keys.append((r["calendar_date"], r["band"]))
            self.assertCountEqual(keys, expected)

    def test_reproduce_original(self):
        with patch("expanded.save"):
            features, eps = inputs()
        old = read("backtest.csv")
        new = compare(features, eps)
        self.assertEqual(len(new), 26)
        self.assertEqual([r["quarter"] for r in new], [r["quarter"] for r in old])
        for a, b in zip(new, old):
            self.assertEqual(a["butler"], float(b["model_eps"]))
            self.assertEqual(a["prior"], float(b["prior_eps"]))
            self.assertEqual(a["actual"], float(b["actual_eps"]))
            self.assertEqual(a["drift"], float(b["drift_eps"]))
        self.assertEqual(score(new, "butler")[:5], (26, .68043, .83477, 12, 14))

    def test_no_lookahead(self):
        with patch("expanded.save"):
            data, eps = inputs()
        ref = compare(data, eps)
        for r in data:
            if r['quarter'] >= '2024Q1':
                eps[r['quarter']] = (r['released'], 10000)
                r['actual'] = 10000
        for a, b in zip(ref, compare(data, eps)):
            if a['quarter'] <= '2024Q1':
                for name in ['butler','prices','three_mills','combined']:
                    self.assertEqual(a[name], b[name])
        units = {'2020Q4': (814, 279)}
        rows = read('ppi.csv')
        cutoff = date(2021, 3, 28)
        a = price_features(cutoff, rows, units)
        units['2021Q1'] = (10000, 10000)
        for r in rows:
            if r['cutoff'] > cutoff.isoformat():
                r['WPU1017'] = 10000
        self.assertEqual(a, price_features(cutoff, rows, units))

    def test_price_vintages(self):
        rows = read('ppi.csv')
        self.assertEqual(len(rows), 240)
        self.assertEqual(len({(r["cutoff"], r["month"]) for r in rows}), 240)
        for r in rows:
            self.assertLess(r['month'][:7], r['cutoff'][:7])
            self.assertGreater(float(r["WPU1017"]), 0)
            self.assertGreater(float(r["WPU1012"]), 0)
        self.assertEqual(price_features(date(2025, 12, 28), rows, {"2025Q3": (1119, 381)}),
                         (date(2025, 9, 1), 0, 0, 0))

    def test_missing_site_uses_training_mean(self):
        train = [dict(heat=h, prior=1, actual=y) for h, y in [(2, 2), (4, 3), (None, 1)]]
        self.assertEqual(ridge(train, dict(prior=3, heat=None), ['heat']), 4)
        self.assertEqual(ridge(train, dict(prior=3, heat=3), ['heat']), 4)
