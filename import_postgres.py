"""Create SalesPulse tables and transactionally import actual Rossmann CSV files."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path

TABLE_COLUMNS = {
    "stores": ("Store", "StoreType", "Assortment", "CompetitionDistance", "CompetitionOpenSinceMonth",
               "CompetitionOpenSinceYear", "Promo2", "Promo2SinceWeek", "Promo2SinceYear", "PromoInterval"),
    "sales_history": ("Store", "DayOfWeek", "Date", "Sales", "Customers", "Open", "Promo", "StateHoliday", "SchoolHoliday"),
    "future_calendar": ("Id", "Store", "DayOfWeek", "Date", "Open", "Promo", "StateHoliday", "SchoolHoliday"),
}


def import_csvs(conninfo, train_path, stores_path, test_path=None):
    import psycopg
    from psycopg import sql

    sources = {"stores": Path(stores_path), "sales_history": Path(train_path)}
    if test_path is not None:
        sources["future_calendar"] = Path(test_path)
    for table, path in sources.items():
        with path.open(encoding="utf-8-sig", newline="") as source:
            if tuple(next(csv.reader(source), ())) != TABLE_COLUMNS[table]:
                raise ValueError(f"CSV columns do not match {table}")
    hashes = {table: hashlib.sha256(path.read_bytes()).hexdigest() for table, path in sources.items()}
    with psycopg.connect(conninfo, connect_timeout=5) as connection:
        connection.execute("SELECT pg_advisory_xact_lock(hashtext('salespulse_rossmann_import'))")
        connection.execute(Path(__file__).with_name("database").joinpath("schema.sql").read_text(encoding="utf-8"))
        for table, path in sources.items():
            staging = sql.Identifier("stage_" + table)
            target = sql.Identifier("public", table)
            columns = TABLE_COLUMNS[table]
            identifiers = sql.SQL(", ").join(map(sql.Identifier, columns))
            connection.execute(sql.SQL("CREATE TEMP TABLE {} (LIKE {} INCLUDING DEFAULTS) ON COMMIT DROP").format(staging, target))
            with path.open("rb") as source:
                with connection.cursor().copy(sql.SQL("COPY {} ({}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE)").format(staging, identifiers)) as copy:
                    while block := source.read(1024 * 1024):
                        copy.write(block)
            key_columns = ("Store",) if table == "stores" else ("Store", "Date")
            keys = sql.SQL(", ").join(map(sql.Identifier, key_columns))
            updates = sql.SQL(", ").join(sql.SQL("{} = EXCLUDED.{}").format(sql.Identifier(column), sql.Identifier(column))
                                       for column in columns if column not in key_columns)
            connection.execute(sql.SQL("INSERT INTO {} ({}) SELECT {} FROM {} WHERE TRUE ON CONFLICT ({}) DO UPDATE SET {}")
                               .format(target, identifiers, identifiers, staging, keys, updates))
        counts = {table: connection.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier("public", table))).fetchone()[0]
                  for table in TABLE_COLUMNS}
    return {"rows": counts, "source_sha256": hashes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", required=True, type=Path)
    parser.add_argument("--stores", required=True, type=Path)
    parser.add_argument("--test", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        for source in (args.train, args.stores, args.test):
            if source is not None and (args.output.resolve() == source.resolve() or
                    (args.output.exists() and source.exists() and args.output.samefile(source))):
                parser.error("Tệp kết quả phải khác các tệp CSV đầu vào.")
    try:
        result = import_csvs(os.environ.get("SALESPULSE_DATABASE_URL", ""), args.train, args.stores, args.test)
    except Exception:
        parser.exit(1, "Không thể nhập dữ liệu. Kiểm tra kết nối, quyền ghi, cấu trúc và tính hợp lệ của các tệp CSV.\n")
    output = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
