import unittest
from datetime import date
from study import aggregate, contrast, forecast, observations


class Study(unittest.TestCase):
    def test_grid(self):
        t, qc = [14000]*81, [0]*81
        t[40] += 100
        self.assertEqual(contrast(t, qc), 2)
        qc[40] = 129
        self.assertIsNone(contrast(t, qc))
        qc[40] = 0
        self.assertIsNone(contrast([0]*40 + t[40:41] + [0]*40, qc))

    def test_pilot(self):
        results = dict((q, (n, v)) for q, n, v in aggregate(observations()))
        self.assertEqual(results["2024Q1"], (8, .76))
        self.assertEqual(results["2023Q1"], (7, 1.09))

    def test_walk_forward(self):
        eps = {"2019Q4": (date(2020, 1, 20), 1)}
        features = []
        for i in range(13):
            year, n = 2020+i//4, 1+i%4
            q = f"{year}Q{n}"
            eps[q] = (date(year+n//4, n*3%12+1, 20), 1+(i+1)*(i+2)/2)
            features.append((q, 10, i+1))
        rows = list(forecast(features, eps))
        self.assertIsNone(rows[-2][4])
        self.assertEqual(rows[-1][4], rows[-1][5])
        eps["2022Q4"] = (date(2023, 4, 1), 79)
        self.assertIsNone(list(forecast(features, eps))[-1][4])

class Decade(unittest.TestCase):
    def test_archive(self):
        import csv
        import json
        from pathlib import Path
        from datetime import timedelta
        from study import dates_used, quarter
        with open("earnings.csv") as f:
            rows = list(csv.DictReader(f))
        expected = [f"{y}Q{n}" for y in range(2016, 2026) for n in range(1, 5)]
        self.assertEqual([r["quarter"] for r in rows], ["2015Q4"] + expected)
        for r, q in zip(rows, expected):
            self.assertEqual(quarter(date.fromisoformat(r['reported'])), q)
        self.assertEqual(len(set(r['source'] for r in rows)), 41)
        bands = []
        for path in Path('raw').glob('butler-*.json'):
            data = json.loads(path.read_text())
            self.assertIn("latitude=41.37064&longitude=-84.917454", data["header"])
            bands.extend((r['calendar_date'], r['band']) for r in data['subset'])
        self.assertCountEqual(bands, [
            ((date(y, 1, 1)+timedelta(days=k)).isoformat(), b)
            for y in range(2016, 2026) for k in range(0, 365, 8) if (y, k) != (2022, 288)
            for b in ("LST_Night_1km", "QC_Night")])
        for q in expected:
            cutoff = date(int(q[:4]), int(q[-1])*3, 28)
            self.assertLessEqual(dates_used(q)[-1]+timedelta(days=7), cutoff)

    def test_score_boundaries(self):
        from evaluate import scores
        rows = [('a', 8, 1, 2, 2.25, 2.5), ('b', 9, 1, 2, 2.25, 1.75)]
        self.assertEqual(scores(rows, 4), (2, .375, .39528, 1, 2, 1, 1))
