"""Step 1 and 2: read the raw NHS files, run the raw checks, build the clean table, run the clean checks.

Output files:
  data/clean/rtt_incomplete_clean.csv   one row per month, provider, specialty (incomplete pathways)
  data/clean/published_headline.csv     NHS England's own national figures, used only to check ours
  data/clean/raw_totals.csv             totals straight from the raw files (used for the 'naive sum' chart)
  outputs/checks_results.csv, outputs/checks_report.md  (written later by run_all.py, after the analysis cross-checks)
"""
import datetime
import json

import duckdb
import openpyxl

import checks
from common import CLEAN, OUT, RAW, SQL, extract_csv, make_dirs, month_zips, period_label, temp_dir


def load_published_headline(con):
    """Read NHS England's published national time series (Excel) into table published_headline."""
    path = next(RAW.glob("RTT-Overview-Timeseries-*.xlsx"))
    sheet = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    rows = list(sheet.iter_rows(values_only=True))
    header = next(r for r in rows if r and "Median wait (weeks)" in r)          # the second header row
    col = {name: header.index(name) for name in
           ("No. within 18 weeks", "No. > 18 weeks", "No. > 52 weeks", "% within 18 weeks")}
    out = []
    for r in rows:
        month = r[2]
        if isinstance(month, datetime.datetime) and isinstance(r[col["No. within 18 weeks"]], (int, float)):
            out.append((month.date(), int(r[col["No. within 18 weeks"]]), int(r[col["No. > 18 weeks"]]),
                        int(r[col["No. > 52 weeks"]]), float(r[col["% within 18 weeks"]])))
    con.execute("CREATE OR REPLACE TABLE published_headline "
                "(month DATE, within_18 BIGINT, over_18 BIGINT, over_52 BIGINT, pct_within_18 DOUBLE)")
    con.executemany("INSERT INTO published_headline VALUES (?, ?, ?, ?, ?)", out)


def build(log=print):
    """Returns (connection, raw_summary, clean_results). Raises BlockingCheckFailed on a blocking failure."""
    make_dirs()
    con = duckdb.connect()                      # in memory; rebuilt from raw on every run
    con.execute("""CREATE TABLE clean_rtt (month DATE, provider_code VARCHAR, provider_name VARCHAR,
                   specialty_code VARCHAR, specialty_name VARCHAR,
                   waiting BIGINT, within_18 BIGINT, over_52 BIGINT)""")
    con.execute("CREATE TABLE raw_totals (month DATE, all_rows BIGINT, total_rows BIGINT, nonc_total_rows BIGINT)")
    clean_sql = (SQL / "00_clean_month.sql").read_text(encoding="utf-8")

    per_month = []
    for month, zip_path in month_zips():
        with temp_dir() as tmp:
            csv_path = extract_csv(zip_path, tmp)
            con.execute("CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv(?, all_varchar=true)",
                        [str(csv_path)])
            results = checks.run_raw_checks(con, period_label(month))
            per_month.append((month, results))
            con.execute("""INSERT INTO raw_totals
                           SELECT CAST(? AS DATE),
                                  SUM(TRY_CAST("Total All" AS BIGINT)),
                                  SUM(TRY_CAST("Total All" AS BIGINT)) FILTER (WHERE "Treatment Function Code" = 'C_999'),
                                  SUM(TRY_CAST("Total All" AS BIGINT)) FILTER (WHERE "Treatment Function Code" = 'C_999'
                                                                           AND "Commissioner Org Code" = 'NONC')
                           FROM raw WHERE "RTT Part Type" = 'Part_2'""", [str(month)])
            checks.enforce(results)             # stop here, before cleaning, if a blocking check failed
            con.execute(clean_sql, {"month": str(month)})
            n_fail = sum(r["rows_affected"] > 0 for r in results)
            log(f"  {month:%b %Y}: {len(results)} raw checks, {n_fail} failed, "
                f"{con.execute('SELECT count(*) FROM clean_rtt WHERE month = ?', [str(month)]).fetchone()[0]:,} clean rows")
    con.execute("DROP TABLE raw")

    load_published_headline(con)
    raw_summary = checks.summarise_raw(per_month)
    clean_results = checks.run_clean_checks(con)
    checks.enforce(clean_results)

    con.execute(f"COPY (SELECT * FROM clean_rtt ORDER BY month, provider_code, specialty_code) "
                f"TO '{(CLEAN / 'rtt_incomplete_clean.csv').as_posix()}' (HEADER, DELIMITER ',')")
    con.execute(f"COPY (SELECT * FROM published_headline ORDER BY month) "
                f"TO '{(CLEAN / 'published_headline.csv').as_posix()}' (HEADER, DELIMITER ',')")
    con.execute(f"COPY (SELECT * FROM raw_totals ORDER BY month) "
                f"TO '{(CLEAN / 'raw_totals.csv').as_posix()}' (HEADER, DELIMITER ',')")
    return con, raw_summary, clean_results


def build_from_clean(log=print):
    """Quick mode: skip the 13 raw zips and start from the committed clean tables in data/clean/.
    Runs the clean-data checks (K01 to K07), including the match to NHS England's published headline.
    Returns (connection, None, clean_results). The raw checks (R01 to R16) are not re-run."""
    make_dirs()
    con = duckdb.connect()
    con.execute("""CREATE TABLE clean_rtt (month DATE, provider_code VARCHAR, provider_name VARCHAR,
                   specialty_code VARCHAR, specialty_name VARCHAR,
                   waiting BIGINT, within_18 BIGINT, over_52 BIGINT)""")
    con.execute("CREATE TABLE published_headline "
                "(month DATE, within_18 BIGINT, over_18 BIGINT, over_52 BIGINT, pct_within_18 DOUBLE)")
    for table, name in (("clean_rtt", "rtt_incomplete_clean.csv"), ("published_headline", "published_headline.csv")):
        con.execute(f"COPY {table} FROM '{(CLEAN / name).as_posix()}' (HEADER, DELIMITER ',')")
    clean_results = checks.run_clean_checks(con)
    checks.enforce(clean_results)
    n = con.execute("SELECT count(*) FROM clean_rtt").fetchone()[0]
    log(f"  loaded {n:,} clean rows from data/clean/")
    return con, None, clean_results


if __name__ == "__main__":
    build()
