"""A check that cannot fail is worthless. This file proves the checks can go red.

It builds a tiny fake raw table that looks like the NHS file, runs the raw checks on it,
then breaks it one way at a time. Each break must turn the matching check red.
If a break does NOT turn its check red, the pipeline stops before touching the real data.
"""
import duckdb

import checks

COLS = ['Period', 'Provider Org Code', 'Provider Org Name', 'Commissioner Org Code', 'Commissioner Org Name',
        'RTT Part Type', 'Treatment Function Code', 'Gt 00 To 01 Weeks SUM 1', 'Gt 01 To 02 Weeks SUM 1',
        'Total', 'Total All']
PERIOD = "RTT-October-2026"

# (provider, commissioner, specialty, week0, week1, total_all). Part_2 rows. C_999 = sum of the two specialties.
GOOD = [
    ("R01", "C1", "C_100", "3", "2", "5"),
    ("R01", "C1", "C_110", "4", None, "4"),        # blank band cell = 0, as in the real file
    ("R01", "C1", "C_999", "7", "2", "9"),
]

# name of the break -> (function that edits a copy of GOOD rows, the check that must turn red)
BREAKS = {
    "repeat one row":                  (lambda r: r + [r[0]], "R06"),
    "text '*' in a count cell":        (lambda r: [r[0][:3] + ("*",) + r[0][4:]] + r[1:], "R08"),
    "negative count":                  (lambda r: [r[0][:3] + ("-1", "2", "5")] + r[1:], "R10"),
    "row does not add up":             (lambda r: [r[0][:5] + ("99",)] + r[1:], "R11"),
    "Total row does not match":        (lambda r: r[:2] + [("R01", "C1", "C_999", "7", "2", "10")], "R12"),
    "unknown specialty code":          (lambda r: r + [("R01", "C1", "C_777", "1", None, "1")], "R14"),
    "blank provider code":             (lambda r: [("",) + r[0][1:]] + r[1:], "R01"),
    "commissioner NONC appears":       (lambda r: r + [("R01", "NONC", "C_100", "1", None, "1")], "R16"),
}


def build(con, rows, period=PERIOD):
    con.execute("DROP TABLE IF EXISTS raw")
    con.execute("CREATE TABLE raw (" + ", ".join(f'"{c}" VARCHAR' for c in COLS) + ")")
    for prov, comm, spec, w0, w1, total in rows:
        con.execute("INSERT INTO raw VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    [period, prov, "A TRUST", comm, "A COMMISSIONER", "Part_2", spec, w0, w1, None, total])


def red_ids(con, rows, period=PERIOD):
    build(con, rows, period)
    return {r["id"] for r in checks.run_raw_checks(con, PERIOD) if r["rows_affected"] > 0}


def run(log=print):
    con = duckdb.connect()
    problems = []
    clean_red = red_ids(con, GOOD) & {r[0] for r in checks.RAW_CHECKS if r[3]}      # blocking checks only
    if clean_red:
        problems.append(f"good sample wrongly failed: {sorted(clean_red)}")
    for name, (edit, expected) in BREAKS.items():
        got = red_ids(con, edit(list(GOOD)))
        ok = expected in got
        log(f"  break '{name}': {expected} {'turned red' if ok else 'DID NOT TURN RED'}")
        if not ok:
            problems.append(f"{name}: {expected} stayed green")
    wrong_month = red_ids(con, GOOD, period="RTT-September-2026")
    log(f"  break 'file is the wrong month': R07 {'turned red' if 'R07' in wrong_month else 'DID NOT TURN RED'}")
    if "R07" not in wrong_month:
        problems.append("wrong month: R07 stayed green")
    # clean-stage checks: a published figure that is off by one must turn K03 red; a repeated row must turn K02 red
    con.execute("DROP TABLE IF EXISTS clean_rtt")
    con.execute("""CREATE TABLE clean_rtt AS SELECT DATE '2026-10-01' AS month, 'R01' AS provider_code,
                   'A TRUST' AS provider_name, 'C_100' AS specialty_code, 'x' AS specialty_name,
                   10::BIGINT AS waiting, 6::BIGINT AS within_18, 1::BIGINT AS over_52""")
    for published_within, expected_bad in ((6, 0), (7, 1)):
        con.execute("DROP TABLE IF EXISTS published_headline")
        con.execute("CREATE TABLE published_headline AS SELECT DATE '2026-10-01' AS month, "
                    f"{published_within}::BIGINT AS within_18, 4::BIGINT AS over_18, 1::BIGINT AS over_52, 0.6 AS pct_within_18")
        k03 = next(r for r in checks.run_clean_checks(con) if r["id"] == "K03")
        ok = (k03["rows_affected"] > 0) == bool(expected_bad)
        log(f"  published within-18 {'matches' if not expected_bad else 'is off by one'}: "
            f"K03 {'red' if k03['rows_affected'] else 'green'} {'(as it should)' if ok else '(WRONG)'}")
        if not ok:
            problems.append("K03 reconciliation check does not react")
    con.execute("INSERT INTO clean_rtt SELECT * FROM clean_rtt")
    k02 = next(r for r in checks.run_clean_checks(con) if r["id"] == "K02")
    log(f"  repeated clean row: K02 {'turned red' if k02['rows_affected'] else 'DID NOT TURN RED'}")
    if not k02["rows_affected"]:
        problems.append("K02 stayed green")
    if problems:
        raise SystemExit("Self-test failed: " + "; ".join(problems))
    log(f"  self-test passed: the good sample is green and all {len(BREAKS) + 3} breaks turn the right check red")


if __name__ == "__main__":
    run()
