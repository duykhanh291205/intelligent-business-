"""Run against the dedicated salespulse_test database with TEST_DATABASE_URL set."""
from pathlib import Path
import os
import tempfile
import unittest

from import_postgres import import_csvs
from postgres_source import load_postgres_rossmann

TEST_URL = os.environ.get("TEST_DATABASE_URL")


@unittest.skipUnless(TEST_URL, "Set TEST_DATABASE_URL to the isolated salespulse_test database")
class PostgresIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg
        cls.psycopg = psycopg
        with psycopg.connect(TEST_URL) as connection:
            if connection.info.dbname != "salespulse_test":
                raise RuntimeError("Integration tests require the dedicated salespulse_test database")
            connection.execute(Path("database/schema.sql").read_text(encoding="utf-8"))

    def setUp(self):
        with self.psycopg.connect(TEST_URL) as connection:
            connection.execute("TRUNCATE public.sales_history, public.future_calendar, public.stores")
        self.directory = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2])
        self.addCleanup(self.directory.cleanup)
        self.stores = Path(self.directory.name) / "stores.csv"
        self.train = Path(self.directory.name) / "train.csv"
        self.stores.write_text("Store,StoreType,Assortment,CompetitionDistance,CompetitionOpenSinceMonth,CompetitionOpenSinceYear,Promo2,Promo2SinceWeek,Promo2SinceYear,PromoInterval\n1,c,a,,,,0,,,\n", encoding="utf-8")
        self.train.write_text("Store,DayOfWeek,Date,Sales,Customers,Open,Promo,StateHoliday,SchoolHoliday\n1,3,2025-01-01,100,10,1,0,0,0\n1,5,2025-01-03,0,0,0,0,0,0\n", encoding="utf-8")

    def test_import_is_repeatable_and_preserves_typed_rows(self):
        first = import_csvs(TEST_URL, self.train, self.stores)
        second = import_csvs(TEST_URL, self.train, self.stores)
        self.assertEqual(first, second)
        self.assertEqual(first['rows'], {'stores': 1, 'sales_history': 2, 'future_calendar': 0})
        data = load_postgres_rossmann(TEST_URL)
        self.assertEqual(data['stores']['1']['open'], [1, 0, 0])
        self.assertEqual(data['stores']['1']['observed'], [True, False, True])
        self.assertEqual(data['metadata']['1']['Promo2'], '0')
        self.assertEqual(data['metadata']['1']['CompetitionDistance'], '')
        self.assertEqual(data['future_context'], {})

    def test_invalid_history_rolls_back_store_updates(self):
        import_csvs(TEST_URL, self.train, self.stores)
        self.stores.write_text(self.stores.read_text().replace('1,c,a', '1,d,a'))
        self.train.write_text(self.train.read_text().replace(',100,10,', ',-100,10,'))
        with self.assertRaises(self.psycopg.errors.CheckViolation):
            import_csvs(TEST_URL, self.train, self.stores)
        result = load_postgres_rossmann(TEST_URL)
        self.assertEqual(result['metadata']['1']['StoreType'], 'c')
        self.assertEqual(result['stores']['1']['sales'][0], 100)

    def test_foreign_key_failure_rolls_back_entire_import(self):
        self.train.write_text(self.train.read_text().replace('\n1,', '\n99,'))
        with self.assertRaises(self.psycopg.errors.ForeignKeyViolation):
            import_csvs(TEST_URL, self.train, self.stores)
        with self.psycopg.connect(TEST_URL) as connection:
            count = connection.execute('SELECT count(*) FROM public.stores').fetchone()[0]
        self.assertEqual(count, 0)

    def test_reordered_header_is_rejected_before_loading_wrong_columns(self):
        self.train.write_text(self.train.read_text().replace('Date,Sales,Customers', 'Date,Customers,Sales'))
        with self.assertRaises(ValueError):
            import_csvs(TEST_URL, self.train, self.stores)

    def test_actual_future_calendar_is_read(self):
        future = Path(self.directory.name) / 'test.csv'
        future.write_text('Id,Store,DayOfWeek,Date,Open,Promo,StateHoliday,SchoolHoliday\n1,1,6,2025-01-04,0,1,a,0\n')
        import_csvs(TEST_URL, self.train, self.stores, future)
        data = load_postgres_rossmann(TEST_URL)
        context = next(iter(data['future_context'].values()))
        self.assertEqual(context, {'open': 0, 'promo': 1, 'state_holiday': 1, 'school_holiday': 0})


if __name__ == '__main__':
    unittest.main()
