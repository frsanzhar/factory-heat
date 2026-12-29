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
