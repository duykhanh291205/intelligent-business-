"""Integration tests to run in the patched SalesPulse worktree."""
from datetime import date, timedelta
import math
import unittest
from unittest.mock import patch

from forecast_models import EXTRA_MODELS, extra_model_status, contiguous_start
from rossmann import load_rossmann, evaluate_and_forecast
from app import train_forecast


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names, reason = extra_model_status()
        if names != EXTRA_MODELS:
            raise RuntimeError(f'Full comparison requires scikit-learn: {reason}')
        cls.dates = [date(2025, 1, 1) + timedelta(days=i) for i in range(180)]
        cls.values = [1000 + 2*i + 100*math.sin(i*2*math.pi/7) for i in range(180)]
        cls.contexts = [{'open': 1, 'promo': i % 2, 'state_holiday': 0, 'school_holiday': 0} for i in range(180)]
        cls.future = [cls.dates[-1] + timedelta(days=i) for i in range(1, 15)]

    def test_rossmann_comparison(self):
        args = (self.dates, self.values, self.contexts, 14, self.future, self.contexts[:14])
        result = evaluate_and_forecast(*args)
        self.assertEqual(set(result['results']), {'Seasonal baseline', 'Linear Regression', 'Random Forest', *EXTRA_MODELS})
        self.assertEqual(result['validation_dates'], self.dates[-14:])
        for item in result['results'].values():
            self.assertEqual(len(item['validation']), 14)
            self.assertEqual(len(item['forecast']), 14)
            self.assertTrue(all(math.isfinite(v) for v in item['forecast']))
        modified = self.values[:-14] + [999999.0] * 14
        changed = evaluate_and_forecast(self.dates, modified, self.contexts, 14, self.future, self.contexts[:14])
        for name, item in result['results'].items():
            self.assertEqual(item['validation'], changed['results'][name]['validation'], name)

    def test_generic_comparison(self):
        reference = None
        for name in ('Naive baseline', 'Linear Regression', 'Random Forest', *EXTRA_MODELS):
            validation, prediction, future, forecast, metrics = train_forecast(self.dates, self.values, 'Ngày', 14, name)
            self.assertEqual(len(prediction), len(validation))
            self.assertEqual(len(forecast), 14)
            self.assertTrue(all(math.isfinite(v) for v in forecast))
            self.assertIn('mae', metrics)
            if reference is None:
                reference = validation
            self.assertEqual(validation, reference)

    def test_generic_holdout_targets_do_not_change_validation_predictions(self):
        modified = self.values[:-14] + [999999.0] * 14
        for name in ('Naive baseline', 'Linear Regression', 'Random Forest', *EXTRA_MODELS):
            with self.subTest(model=name):
                reference = train_forecast(self.dates, self.values, 'Ngày', 14, name)
                changed = train_forecast(self.dates, modified, 'Ngày', 14, name)
                self.assertEqual(reference[1], changed[1])

    def test_rossmann_without_optional_models(self):
        with patch('rossmann.extra_model_status', return_value=((), 'unavailable')):
            result = evaluate_and_forecast(
                self.dates, self.values, self.contexts, 14, self.future, self.contexts[:14])
        self.assertEqual(set(result['results']), {'Seasonal baseline', 'Linear Regression', 'Random Forest'})
        self.assertTrue(all(len(item['forecast']) == 14 for item in result['results'].values()))

    def test_zero_sales_comparison_keeps_metrics_undefined(self):
        zeros = [0.0] * len(self.dates)
        result = evaluate_and_forecast(
            self.dates, zeros, self.contexts, 14, self.future, self.contexts[:14])
        for item in result['results'].values():
            self.assertIsNone(item['metrics']['wape'])
            self.assertIsNone(item['metrics']['rmspe'])
            self.assertTrue(all(value == 0 for value in item['forecast']))

    def test_missing_record_not_closed_store(self):
        data = load_rossmann(b'Store,Date,Sales,Open,Promo,StateHoliday,SchoolHoliday,Customers\n1,2025-01-01,100,1,0,0,0,10\n1,2025-01-03,0,0,0,0,0,0\n')
        store = data['stores']['1']
        self.assertEqual(store['observed'], [True, False, True])
        self.assertEqual(contiguous_start(store['observed']), 2)
        self.assertEqual(store['sales'][-1], 0)


if __name__ == '__main__':
    unittest.main()
