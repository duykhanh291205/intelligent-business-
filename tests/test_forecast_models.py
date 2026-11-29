import unittest
import math
from forecast_models import (EXTRA_MODELS, extra_model_status, fit_extra, predict_extra,
                             score, rank_models, percent_text, minimum_periods, contiguous_start)


class ForecastTests(unittest.TestCase):
    def test_models_fit_and_predict(self):
        names, reason = extra_model_status()
        self.assertEqual(names, EXTRA_MODELS, reason)
        x = [[i, i % 7] for i in range(60)]
        y = [100 + 2 * i + 4 * (i % 7) for i in range(60)]
        for name in names:
            with self.subTest(name=name):
                model = fit_extra(name, x[:45], y[:45])
                predictions = [predict_extra(model, row) for row in x[45:]]
                self.assertEqual(len(predictions), 15)
                self.assertTrue(all(math.isfinite(v) for v in predictions))
                self.assertGreaterEqual(score(y[45:], predictions)["mae"], 0)

    def test_metrics(self):
        result = score([100, 200], [90, 220], percent_scale=100)
        self.assertAlmostEqual(result["mae"], 15)
        self.assertAlmostEqual(result["rmse"], math.sqrt(250))
        self.assertAlmostEqual(result["wape"], 10)
        self.assertAlmostEqual(result["rmspe"], 10)

    def test_zero_denominator(self):
        result = score([0, 0], [10, 20])
        self.assertIsNone(result["wape"])
        self.assertIsNone(result["rmspe"])
        self.assertEqual(result["mae"], 15)
        self.assertEqual(percent_text(None), "N/A")
        self.assertEqual(rank_models({"a": result, "b": score([0, 0], [0, 0])}, "wape"), (["b", "a"], "mae"))

    def test_validation_guards(self):
        for actual, predicted in [([], []), ([1], [1, 2]), ([float("nan")], [1])]:
            with self.assertRaises(ValueError):
                score(actual, predicted)
        self.assertEqual(contiguous_start([True, False, True, True]), 2)
        with self.assertRaises(ValueError):
            contiguous_start([True, False])

    def test_minimum_periods(self):
        for lag in (28, 13, 3):
            for horizon in (3, 7, 14, 30):
                n = minimum_periods(lag, horizon)
                self.assertGreaterEqual(n - lag, 8)
                self.assertGreaterEqual(n - min(max(3, horizon), max(3, n // 5)) - lag, 5)


if __name__ == "__main__":
    unittest.main()
