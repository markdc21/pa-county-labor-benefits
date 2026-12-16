"""Load the processed tables into DuckDB and run the analyst queries in sql/.

Writes data/pa_labor.duckdb (git-ignored) and output/sql/<query>.csv for every query.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/pa_labor.duckdb"


def build(con):
    for t in ["county_metrics", "county_sectors", "county_trend"]:
        con.execute(f"""CREATE OR REPLACE TABLE {t} AS
                        SELECT * FROM read_csv_auto('{ROOT / 'data/processed' / (t + '.csv')}',
                                                    types={{'area_fips': 'VARCHAR'}})""")


def main():
    out = ROOT / "output/sql"
    out.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB))
    build(con)
    for q in sorted((ROOT / "sql").glob("*.sql")):
        df = con.execute(q.read_text()).df()
        df.to_csv(out / f"{q.stem}.csv", index=False)
        print(f"\n== {q.stem} ({len(df)} rows)\n{df.head(8).to_string(index=False)}")
    con.close()


if __name__ == "__main__":
    main()
