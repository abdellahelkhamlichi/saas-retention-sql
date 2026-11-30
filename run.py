"""Run every query in sql/ against DuckDB and save the results."""
import pathlib
import duckdb
import pandas as pd

con = duckdb.connect()
con.execute("CREATE TABLE accounts AS SELECT * FROM read_csv_auto('data/accounts.csv')")
con.execute("CREATE TABLE subscription_months AS SELECT * FROM read_csv_auto('data/subscription_months.csv')")

out = pathlib.Path("outputs"); out.mkdir(exist_ok=True)
for f in sorted(pathlib.Path("sql").glob("*.sql")):
    df = con.execute(f.read_text()).df()
    name = f.stem.split("_", 1)[1]
    df.to_csv(out / f"{name}.csv", index=False)
    print(f"\n=== {f.name}  ->  {len(df)} rows")
    print(df.head(6).to_string(index=False))
