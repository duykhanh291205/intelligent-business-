"""Read the SalesPulse PostgreSQL tables directly into the forecasting pipeline."""
from rossmann import load_rossmann_rows


def load_postgres_rossmann(conninfo="", **connection_options):
    import psycopg
    from psycopg.rows import dict_row

    with psycopg.connect(conninfo, connect_timeout=5, row_factory=dict_row,
                         **connection_options) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        connection.execute("SET LOCAL statement_timeout = '60s'")
        stores = connection.execute('SELECT * FROM public.stores ORDER BY "Store"').fetchall()
        future = connection.execute('SELECT * FROM public.future_calendar ORDER BY "Date", "Store"').fetchall()

        def history_rows():
            with connection.cursor(name="salespulse_history", row_factory=dict_row) as cursor:
                cursor.itersize = 5000
                cursor.execute('SELECT * FROM public.sales_history ORDER BY "Date", "Store"')
                yield from cursor

        data = load_rossmann_rows(history_rows, stores, future)
    data["source"] = "PostgreSQL · Rossmann Store Sales"
    return data
