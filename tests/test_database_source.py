from datetime import date
import builtins
import csv
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rossmann import load_rossmann, load_rossmann_rows
from postgres_source import load_postgres_rossmann
from import_postgres import main as import_main


class DatabaseSourceTests(unittest.TestCase):
    def test_import_receipt_cannot_overwrite_input(self):
        with tempfile.TemporaryDirectory() as directory:
            sources = [Path(directory) / name for name in ('train.csv', 'store.csv', 'test.csv')]
            for source in sources:
                source.write_text('original CSV', encoding='utf-8')
            alias = Path(directory) / 'alias.csv'
            os.link(sources[0], alias)
            for output in [*sources, alias]:
                with self.subTest(output=output):
                    argv = ['import_postgres', '--train', str(sources[0]), '--stores', str(sources[1]),
                            '--test', str(sources[2]), '--output', str(output)]
                    with patch('sys.argv', argv), patch('import_postgres.import_csvs', return_value={}) as importer:
                        with self.assertRaises(SystemExit) as error:
                            import_main()
                        self.assertNotEqual(error.exception.code, 0)
                        importer.assert_not_called()
                    self.assertEqual(output.read_text(encoding='utf-8'), 'original CSV')

    def test_typed_rows_match_csv_including_zero_and_null_metadata(self):
        history = [
            {'Store': 1, 'Date': date(2025, 1, 1), 'Sales': 100, 'Customers': 10,
             'Open': 1, 'Promo': 0, 'StateHoliday': '0', 'SchoolHoliday': 0},
            {'Store': 1, 'Date': date(2025, 1, 3), 'Sales': 0, 'Customers': 0,
             'Open': 0, 'Promo': 0, 'StateHoliday': 'a', 'SchoolHoliday': 0},
        ]
        stores = [{'Store': 1, 'StoreType': 'c', 'Promo2': 0, 'CompetitionDistance': None}]

        def payload(rows):
            buffer = io.StringIO()
            writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
            return buffer.getvalue().encode()

        reference = load_rossmann(payload(history), payload(stores))
        actual = load_rossmann_rows(lambda: iter(history), iter(stores), iter(()))
        self.assertEqual(actual, reference)
        self.assertEqual(actual['metadata']['1']['Promo2'], '0')
        self.assertEqual(actual['metadata']['1']['CompetitionDistance'], '')
        self.assertEqual(actual['stores']['1']['observed'], [True, False, True])

    def test_empty_history_has_clear_validation_error(self):
        with self.assertRaises(ValueError):
            load_rossmann_rows(lambda: iter(()), (), ())

    def test_upload_path_does_not_require_psycopg(self):
        original_import = builtins.__import__

        def without_driver(name, *args, **kwargs):
            if name.startswith('psycopg'):
                raise ImportError('optional driver unavailable')
            return original_import(name, *args, **kwargs)

        with patch('builtins.__import__', side_effect=without_driver):
            data = load_rossmann(b'Store,Date,Sales\n1,2025-01-01,100\n')
            self.assertEqual(data['rows'], 1)
            with self.assertRaises(ImportError):
                load_postgres_rossmann('')


if __name__ == '__main__':
    unittest.main()
