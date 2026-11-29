"""Offline model comparison on an untouched Rossmann historical test window."""
import argparse
import hashlib
import json
from pathlib import Path

from forecast_models import EXTRA_MODELS, contiguous_start, extra_model_status, rank_models, score
from rossmann import load_rossmann, evaluate_and_forecast, store_contexts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('train_csv', type=Path)
    parser.add_argument('--store', default='1', help='Preselect a store before looking at test scores')
    parser.add_argument('--horizon', type=int, choices=(14, 28, 42), default=42)
    parser.add_argument('--output', type=Path, default=Path('rossmann_benchmark.json'))
    args = parser.parse_args()
    names, reason = extra_model_status()
    if names != EXTRA_MODELS:
        parser.error(f'Install requirements-ml.txt for full comparison: {reason}')
    payload = args.train_csv.read_bytes()
    data = load_rossmann(payload)
    if args.store not in data['stores']:
        parser.error('Unknown store ID')
    store = data['stores'][args.store]
    start = contiguous_start(store['observed'])
    dates = data['dates'][start:]
    values = store['sales'][start:]
    contexts = store_contexts(store)[start:]
    h = args.horizon
    if len(dates) < 28 + 2 * h + 10:
        parser.error('Not enough contiguous history for training, validation and test')
    result = evaluate_and_forecast(dates[:-h], values[:-h], contexts[:-h], h,
                                   dates[-h:], contexts[-h:])
    results = result['results']
    ranked, metric = rank_models({name: v['metrics'] for name, v in results.items()}, 'rmspe')
    report = {
        'dataset_sha256': hashlib.sha256(payload).hexdigest(),
        'store': args.store, 'horizon': h,
        'history_start': dates[0].isoformat(),
        'validation_start': result['validation_dates'][0].isoformat(),
        'validation_end': result['validation_dates'][-1].isoformat(),
        'test_start': dates[-h].isoformat(), 'test_end': dates[-1].isoformat(),
        'selection_metric': metric, 'selected_on_validation': ranked[0],
        'models': {name: {'validation': results[name]['metrics'],
                          'independent_test': score(values[-h:], results[name]['forecast'], percent_scale=100)}
                   for name in ranked},
        'note': 'Selection uses validation only. Test covariates assumed known in advance. One store is not a dataset-wide result.',
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
