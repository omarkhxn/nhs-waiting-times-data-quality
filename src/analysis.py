"""Step 3: the analysis.

Order of work:
  1. Run SQL files 01 to 05 (duckdb). Each result is saved to outputs/<file name>.csv.
  2. Repeat the key numbers in pandas, from the clean CSV file, and compare (cross-checks X01 to X03).
  3. Trend test for every trackable trust (Mann-Kendall, Theil-Sen slope, Benjamini-Hochberg correction).
  4. Run SQL files 06 and 07 (the action list and the specialty hotspots).
  5. Sensitivity: does the action list change if we change the 5,000 size rule?
"""
import json
import math

import duckdb
import numpy as np
import pandas as pd

from common import CLEAN, OUT, SQL

MIN_SIZE = 5000          # trusts below this many people waiting are too small for stable percentages
ALPHA = 0.05             # false discovery rate we accept


# ---------------------------------------------------------------- SQL runner
def run_sql(con, stem):
    """Run sql/<stem>.sql, keep the result as a table called <stem>, and save it as outputs/<stem>.csv."""
    query = (SQL / f"{stem}.sql").read_text(encoding="utf-8").strip().rstrip(";")
    con.execute(f'CREATE OR REPLACE TABLE "{stem}" AS {query}')
    df = con.execute(f'SELECT * FROM "{stem}"').df().convert_dtypes()   # whole numbers stay whole
    df.to_csv(OUT / f"{stem}.csv", index=False)
    return df


# ---------------------------------------------------------------- statistics (no scipy needed)
def mann_kendall(y):
    """Mann-Kendall trend test. Returns (S, p_value two-sided). S > 0 means mostly going up.
    It only looks at whether each later month is above or below each earlier month, so one odd month
    cannot drag the answer far."""
    y = np.asarray(y, dtype=float)
    n = len(y)
    s = sum(np.sign(y[j] - y[i]) for i in range(n - 1) for j in range(i + 1, n))
    _, counts = np.unique(y, return_counts=True)
    var = (n * (n - 1) * (2 * n + 5) - sum(t * (t - 1) * (2 * t + 5) for t in counts)) / 18.0
    if s > 0:
        z = (s - 1) / math.sqrt(var)
    elif s < 0:
        z = (s + 1) / math.sqrt(var)
    else:
        z = 0.0
    return s, math.erfc(abs(z) / math.sqrt(2))          # two-sided p from the normal curve


def theil_sen(y):
    """Median of all pairwise slopes: a trend line that outliers do not bend. Unit = points per month."""
    y = np.asarray(y, dtype=float)
    n = len(y)
    return float(np.median([(y[j] - y[i]) / (j - i) for i in range(n - 1) for j in range(i + 1, n)]))


def benjamini_hochberg(p):
    """Turn p-values into q-values. Keeping q < 0.05 means about 5% of what we flag may be false alarms,
    even though we test many trusts at once."""
    p = np.asarray(p, dtype=float)
    m = len(p)
    order = np.argsort(p)
    q = np.empty(m)
    running = 1.0
    for rank_from_end, idx in enumerate(order[::-1]):
        k = m - rank_from_end                       # rank of this p-value, 1 = smallest
        running = min(running, p[idx] * m / k)
        q[idx] = running
    return q


def trend_tests(trust_month, trust_codes):
    rows = []
    for code in trust_codes:
        series = trust_month[trust_month.provider_code == code].sort_values("month")["pct_within_18"].to_numpy()
        s, p = mann_kendall(series)
        rows.append({"provider_code": code, "n_months": len(series), "mk_s": int(s),
                     "mk_p_value": p, "slope_pp_per_month": theil_sen(series)})
    out = pd.DataFrame(rows)
    out["mk_q_value"] = benjamini_hochberg(out["mk_p_value"])
    return out


# ---------------------------------------------------------------- independent pandas version
def pandas_cross_checks(sql_tables):
    """Rebuild the key tables in pandas from data/clean/rtt_incomplete_clean.csv and compare with SQL.
    Returns result dicts in the same shape as the other checks (rows_affected = number of mismatches)."""
    df = pd.read_csv(CLEAN / "rtt_incomplete_clean.csv", parse_dates=["month"])
    m0, m1 = df.month.min(), df.month.max()
    results = []

    def result(cid, title, checked, bad, action):
        results.append({"id": cid, "group": "Cross-check (SQL vs pandas)", "check": title, "blocking": True,
                        "action": action, "rows_checked": int(checked), "rows_affected": int(bad),
                        "example": "", "months_failing": ""})

    # X01 national, every month
    nat = df.groupby("month")[["waiting", "within_18", "over_52"]].sum().reset_index()
    sql = sql_tables["01_national_trend"].assign(month=lambda d: pd.to_datetime(d.month))
    j = nat.merge(sql, on="month", suffixes=("_pd", "_sql"))
    bad = sum((j[f"{c}_pd"] != j[f"{c}_sql"]).sum() for c in ("waiting", "within_18", "over_52"))
    result("X01", "National waiting, within-18 and over-52 per month: pandas equals SQL", len(j) * 3, bad,
           "Stop. Two ways of adding up the same file must agree.")

    # X02 specialties, first vs last month
    sp = df[df.month.isin([m0, m1])].groupby(["specialty_code", "month"])[["waiting", "within_18"]].sum().unstack()
    pct0 = sp[("within_18", m0)] / sp[("waiting", m0)]
    pct1 = sp[("within_18", m1)] / sp[("waiting", m1)]
    excess = ((pct0 - pct1) * sp[("waiting", m1)]).round()
    sql = sql_tables["02_specialty_change"].set_index("specialty_code")
    bad = int((~np.isclose(excess.reindex(sql.index), sql.excess_late_patients, atol=1)).sum()
              + (~np.isclose((100 * (pct1 - pct0)).reindex(sql.index), sql.change_pp, atol=0.01)).sum())
    result("X02", "Specialty change in 18-week share and extra late patients: pandas equals SQL", len(sql) * 2, bad,
           "Stop.")

    # X03 trusts: which are eligible, and their change
    tr = df[df.provider_code.str.match(r"^R..$")].groupby(["provider_code", "month"]).waiting.sum().reset_index()
    n_months = df.month.nunique()
    g = tr.sort_values("month").groupby("provider_code")
    present = g.month.count()
    last_waiting = g.waiting.last()
    tr["prev"] = g.waiting.shift(1)
    tr["prev_month"] = g.month.shift(1)
    consecutive = tr.prev_month == (tr.month - pd.offsets.MonthBegin(1))
    jump = ((tr.waiting / tr.prev - 1).abs()).where((tr.prev >= 5000) & consecutive)
    max_jump = jump.groupby(tr.provider_code).max().fillna(0)
    eligible_pd = set(present[(present == n_months) & (max_jump.reindex(present.index) <= 0.30)
                              & (last_waiting >= MIN_SIZE)].index)
    sql = sql_tables["03_trust_eligibility"]
    eligible_sql = set(sql[sql.eligible].provider_code)
    bad = len(eligible_pd ^ eligible_sql)
    result("X03", "The set of trusts we can track: pandas equals SQL", len(present), bad, "Stop.")
    return results


# ---------------------------------------------------------------- sensitivity
def sensitivity(change, tests, trust_month):
    """Rebuild the action list with a different size rule and see how much the top 10 moves."""
    base = None
    rows = []
    for size in (2500, MIN_SIZE, 10000):
        pool = change[change.waiting_1 >= size]
        t = trend_tests(trust_month, pool.provider_code)
        d = pool.merge(t, on="provider_code")
        flagged = d[(d.change_pp < 0) & (d.slope_pp_per_month < 0) & (d.mk_q_value < ALPHA)]
        flagged = flagged.sort_values("excess_late_patients", ascending=False)
        top = list(flagged.provider_code.head(10))
        if size == MIN_SIZE:
            base = top
        rows.append({"min_waiting": size, "trusts_tested": len(pool), "trusts_flagged": len(flagged),
                     "_top10": top})
    for r in rows:
        r["top10_overlap_with_5000_rule"] = len(set(r["_top10"]) & set(base))
        del r["_top10"]
    return pd.DataFrame(rows), base


# ---------------------------------------------------------------- main entry
def run(con, log=print):
    sql_tables = {}
    for stem in ("01_national_trend", "02_specialty_change", "03_trust_eligibility",
                 "04_trust_month", "05_trust_change"):
        sql_tables[stem] = run_sql(con, stem)
        log(f"  {stem}: {len(sql_tables[stem])} rows")

    cross = pandas_cross_checks(sql_tables)

    elig = sql_tables["03_trust_eligibility"]
    trust_month = sql_tables["04_trust_month"]
    change = sql_tables["05_trust_change"]
    tests = trend_tests(trust_month, elig[elig.eligible].provider_code)
    tests.to_csv(OUT / "trust_trend_tests.csv", index=False)
    con.register("trust_tests_df", tests)
    con.execute("CREATE OR REPLACE TABLE trust_tests AS SELECT * FROM trust_tests_df")
    log(f"  trend tests run on {len(tests)} trusts (this is the number of tries behind every p-value)")

    sql_tables["06_priority_trusts"] = run_sql(con, "06_priority_trusts")
    sql_tables["07_hotspots"] = run_sql(con, "07_hotspots")
    log(f"  06_priority_trusts: {len(sql_tables['06_priority_trusts'])} rows;"
        f" 07_hotspots: {len(sql_tables['07_hotspots'])} rows")

    sens, top10_5000 = sensitivity(change, tests, trust_month)
    sens.to_csv(OUT / "sensitivity_size_rule.csv", index=False)
    pri = sql_tables["06_priority_trusts"]
    # cross-check X04: the pandas action list (5,000 rule) equals the SQL one
    pd_list = [c for c in top10_5000]
    same = pd_list == list(pri.provider_code.head(10))
    cross.append({"id": "X04", "group": "Cross-check (SQL vs pandas)", "blocking": True,
                  "check": "Top 10 of the action list: pandas equals SQL", "action": "Stop.",
                  "rows_checked": 10, "rows_affected": 0 if same else 1, "example": "", "months_failing": ""})

    # trusts we could not compare
    notc = elig[~elig.eligible & (elig.status != "fewer than 5,000 waiting")]
    notc.to_csv(OUT / "trusts_not_comparable.csv", index=False)
    return sql_tables, tests, sens, cross


if __name__ == "__main__":
    import build_clean
    con, _, _ = build_clean.build()
    run(con)
