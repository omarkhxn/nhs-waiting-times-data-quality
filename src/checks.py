"""Data quality checks. Written BEFORE any analysis, and run BEFORE any analysis.

Two stages:
  1. RAW checks  - run on each monthly NHS file exactly as downloaded (table `raw`, every column is text).
  2. CLEAN checks - run on the cleaned table `clean_rtt` and against the published NHS England headline figures.

Every check is one SQL query that returns three things:
    rows_checked, rows_affected, example
A check PASSES when rows_affected = 0. A check marked blocking stops the whole pipeline if it fails,
because the analysis would then rest on wrong numbers. Other failures are known file quirks:
we record them and say what the clean step does about each one.
"""
import csv

from common import OUT, PART_TYPES, SPECIALTY_CODES, FIRST_MONTH

PART2 = "\"RTT Part Type\" = 'Part_2'"          # incomplete pathways: people still waiting at month end
TOTAL_ALL = "TRY_CAST(\"Total All\" AS BIGINT)"

# --------------------------------------------------------------------------------------
# RAW checks. Each tuple: id, group, title, blocking, what we do about a failure, sql
# --------------------------------------------------------------------------------------
RAW_CHECKS = [
    ("R01", "Missing values", "Provider code and provider name are filled in", True,
     "Stop. Cannot analyse a trust without an identifier.",
     """SELECT COUNT(*),
               COUNT(*) FILTER (WHERE trim(coalesce("Provider Org Code",'')) = ''
                                   OR trim(coalesce("Provider Org Name",'')) = ''),
               ''
        FROM raw"""),

    ("R02", "Missing values", "Commissioner code is filled in", True,
     "Stop. We need it to apply the NONC rule (R16).",
     """SELECT COUNT(*),
               COUNT(*) FILTER (WHERE trim(coalesce("Commissioner Org Code",'')) = ''), ''
        FROM raw"""),

    ("R03", "Missing values", "Commissioner name is filled in (incomplete-pathway rows)", False,
     "Not used in the analysis (we analyse by provider). Rows with code NONC are removed, see R16.",
     f"""SELECT COUNT(*),
                COUNT(*) FILTER (WHERE trim(coalesce("Commissioner Org Name",'')) = ''),
                'code ' || coalesce(any_value("Commissioner Org Code")
                    FILTER (WHERE trim(coalesce("Commissioner Org Name",'')) = ''), '-')
         FROM raw WHERE {PART2}"""),

    ("R04", "Missing values", "'Total' column is filled in (incomplete-pathway rows)", False,
     "The file leaves 'Total' empty for incomplete pathways and puts the count in 'Total All'. "
     "We use 'Total All' and rebuild the total from the week columns (proved equal in R11).",
     f"""SELECT COUNT(*), COUNT(*) FILTER (WHERE trim(coalesce("Total",'')) = ''), ''
         FROM raw WHERE {PART2}"""),

    ("R05", "Missing values", "Week-band cells are filled in (incomplete-pathway rows)", False,
     "Blank cells are counted as 0. Safe because the row still adds up to 'Total All' (R11).",
     f"""WITH c AS (SELECT n FROM raw UNPIVOT INCLUDE NULLS (n FOR band IN (COLUMNS('^Gt ')))
                    WHERE {PART2})
         SELECT COUNT(*), COUNT(*) FILTER (WHERE trim(coalesce(n,'')) = ''), '' FROM c"""),

    ("R06", "Duplicates", "No repeated row for the same month, provider, commissioner, part and specialty", True,
     "Stop. A repeat would double count patients.",
     """WITH k AS (SELECT count(*) AS n FROM raw
                 GROUP BY "Period","Provider Org Code","Commissioner Org Code",
                          "RTT Part Type","Treatment Function Code")
        SELECT sum(n), sum(n - 1), '' FROM k"""),

    ("R07", "Types", "Period column matches the month of the file", True,
     "Stop. The file would be the wrong month.",
     """SELECT COUNT(*), COUNT(*) FILTER (WHERE "Period" <> '{period}'), '' FROM raw"""),

    ("R08", "Types", "Every week-band cell is a whole number or blank (no text such as '*' or '-')", True,
     "Stop. Text in a count column would break the sums.",
     """WITH c AS (SELECT n FROM raw UNPIVOT (n FOR band IN (COLUMNS('^Gt '))))
        SELECT COUNT(*), COUNT(*) FILTER (WHERE TRY_CAST(n AS BIGINT) IS NULL), '' FROM c"""),

    ("R09", "Types", "'Total All' is a whole number on every row", True,
     "Stop.",
     """SELECT COUNT(*), COUNT(*) FILTER (WHERE TRY_CAST("Total All" AS BIGINT) IS NULL), '' FROM raw"""),

    ("R10", "Ranges", "No negative counts", True,
     "Stop.",
     """WITH c AS (SELECT n FROM raw UNPIVOT (n FOR band IN (COLUMNS('^Gt '))))
        SELECT COUNT(*), COUNT(*) FILTER (WHERE TRY_CAST(n AS BIGINT) < 0), '' FROM c"""),

    ("R11", "Totals", "'Total All' equals the sum of the week bands (incomplete-pathway rows)", True,
     "Stop. If the row does not add up, we cannot trust the bands.",
     f"""WITH p AS (SELECT row_number() OVER () AS rid, * FROM raw WHERE {PART2}),
             s AS (SELECT rid, any_value({TOTAL_ALL}) AS total_all,
                          sum(coalesce(TRY_CAST(n AS BIGINT), 0)) AS band_sum
                   FROM p UNPIVOT INCLUDE NULLS (n FOR band IN (COLUMNS('^Gt ')))
                   GROUP BY rid)
        SELECT COUNT(*), COUNT(*) FILTER (WHERE total_all IS DISTINCT FROM band_sum), '' FROM s"""),

    ("R12", "Totals", "Specialty rows add up to the 'Total' specialty row (C_999)", True,
     "Stop. The clean table keeps the specialty rows and drops C_999, "
     "because adding both would count every patient twice.",
     f"""WITH t AS (
            SELECT "Provider Org Code" AS p, "Commissioner Org Code" AS c,
                   sum({TOTAL_ALL}) FILTER (WHERE "Treatment Function Code" = 'C_999') AS total_row,
                   sum({TOTAL_ALL}) FILTER (WHERE "Treatment Function Code" <> 'C_999') AS specialty_rows
            FROM raw WHERE {PART2} GROUP BY 1, 2)
        SELECT COUNT(*), COUNT(*) FILTER (WHERE total_row IS DISTINCT FROM specialty_rows), '' FROM t"""),

    ("R13", "Allowed values", "RTT Part Type is one of the five known parts", True,
     "Stop.",
     "SELECT COUNT(*), COUNT(*) FILTER (WHERE \"RTT Part Type\" NOT IN ("
     + ",".join(f"'{p}'" for p in PART_TYPES) + ")), '' FROM raw"),

    ("R14", "Allowed values", "Treatment Function Code is one of the 24 known codes", True,
     "Stop. A new code would need a decision (is it a total or a specialty?).",
     "SELECT COUNT(*), COUNT(*) FILTER (WHERE \"Treatment Function Code\" NOT IN ("
     + ",".join(f"'{s}'" for s in SPECIALTY_CODES) + ")), '' FROM raw"),

    ("R15", "Totals", "'Incomplete with decision to admit' (Part_2A) is never bigger than 'Incomplete' (Part_2)", False,
     "We do not use Part_2A at all, so nothing is changed. Logged so nobody uses it by mistake.",
     """WITH t AS (
            SELECT "Provider Org Code" AS p, "Commissioner Org Code" AS c, "Treatment Function Code" AS f,
                   sum(TRY_CAST("Total All" AS BIGINT)) FILTER (WHERE "RTT Part Type" = 'Part_2')  AS p2,
                   sum(TRY_CAST("Total All" AS BIGINT)) FILTER (WHERE "RTT Part Type" = 'Part_2A') AS p2a
            FROM raw GROUP BY 1, 2, 3)
        SELECT COUNT(*) FILTER (WHERE p2a IS NOT NULL),
               COUNT(*) FILTER (WHERE p2a IS NOT NULL AND (p2 IS NULL OR p2a > p2)), ''
        FROM t"""),

    ("R16", "Business rule", "No pathways under commissioner code NONC (no commissioner, blank name)", False,
     "Removed. NHS England's published headline leaves them out; the totals only reconcile (K03) without them.",
     f"""SELECT COUNT(*),
               COUNT(*) FILTER (WHERE "Commissioner Org Code" = 'NONC'),
               format('{{:,}}', coalesce(sum({TOTAL_ALL}) FILTER (WHERE "Commissioner Org Code" = 'NONC'
                                                 AND "Treatment Function Code" = 'C_999'), 0)) || ' pathways'
        FROM raw WHERE {PART2}"""),
]

# --------------------------------------------------------------------------------------
# CLEAN checks (after all months are loaded into clean_rtt)
# --------------------------------------------------------------------------------------
CLEAN_CHECKS = [
    ("K01", "Ranges", "Clean rows: waiting > 0, 0 <= within 18 <= waiting, 0 <= over 52 <= waiting", True,
     "Stop.",
     """SELECT COUNT(*),
               COUNT(*) FILTER (WHERE NOT (waiting > 0 AND within_18 BETWEEN 0 AND waiting
                                           AND over_52 BETWEEN 0 AND waiting)), ''
        FROM clean_rtt"""),

    ("K02", "Duplicates", "Clean table has one row per month, provider and specialty", True,
     "Stop.",
     """WITH k AS (SELECT count(*) AS n FROM clean_rtt GROUP BY month, provider_code, specialty_code)
        SELECT sum(n), sum(n - 1), '' FROM k"""),

    ("K03", "Reconciliation", "Our national totals equal the published NHS England headline "
                              "(within 18 weeks, over 18 weeks, over 52 weeks; 13 months x 3 figures)", True,
     "Stop. If we cannot match the published number, we do not publish ours.",
     """WITH ours AS (
            SELECT month, sum(within_18) AS within_18, sum(waiting - within_18) AS over_18, sum(over_52) AS over_52
            FROM clean_rtt GROUP BY month),
        diffs AS (
            SELECT o.month,
                   (o.within_18 <> p.within_18)::INT + (o.over_18 <> p.over_18)::INT + (o.over_52 <> p.over_52)::INT AS n_bad
            FROM ours o JOIN published_headline p USING (month))
        SELECT (SELECT count(*) FROM ours) * 3, coalesce(sum(n_bad), 0),
               (SELECT count(*) FROM ours) - (SELECT count(*) FROM diffs) || ' months missing from published file'
        FROM diffs"""),

    ("K04", "Completeness", "Every NHS trust (3-character code starting with R) is present in all 13 months", False,
     "Trusts with missing months cannot be tracked over time. They are left out of the trend ranking "
     "and listed in outputs/trusts_not_comparable.csv so someone can chase them.",
     """WITH t AS (SELECT provider_code, count(DISTINCT month) AS m FROM clean_rtt
                 WHERE regexp_matches(provider_code, '^R..$') GROUP BY 1)
        SELECT COUNT(*), COUNT(*) FILTER (WHERE m < (SELECT count(DISTINCT month) FROM clean_rtt)),
               (SELECT sum((SELECT count(DISTINCT month) FROM clean_rtt) - m) FROM t) || ' trust-months missing'
        FROM t"""),

    ("K05", "Outliers", "No NHS trust with 5,000+ waiting changes by more than 30% in one month", False,
     "A jump this big is usually a merger or a reporting change, not a real change in waits. "
     "The trust is left out of the trend ranking and listed in outputs/trusts_not_comparable.csv.",
     """WITH t AS (
            SELECT provider_code, month, sum(waiting) AS w FROM clean_rtt
            WHERE regexp_matches(provider_code, '^R..$') GROUP BY 1, 2),
        j AS (SELECT provider_code, month, w,
                     lag(w) OVER (PARTITION BY provider_code ORDER BY month) AS prev,
                     lag(month) OVER (PARTITION BY provider_code ORDER BY month) AS prev_month
              FROM t)
        SELECT COUNT(*) FILTER (WHERE prev >= 5000 AND prev_month = month - INTERVAL 1 MONTH),
               COUNT(*) FILTER (WHERE prev >= 5000 AND prev_month = month - INTERVAL 1 MONTH
                                AND abs(w / prev - 1) > 0.30),
               coalesce(string_agg(provider_code || ' ' || strftime(month, '%b %Y'), ', ' ORDER BY provider_code, month)
                        FILTER (WHERE prev >= 5000 AND prev_month = month - INTERVAL 1 MONTH
                                AND abs(w / prev - 1) > 0.30), '')
        FROM j"""),

    ("K06", "Outliers", "National waiting list never moves more than 5% between months", False,
     "Nothing needed if it passes.",
     """WITH m AS (SELECT month, sum(waiting) AS w FROM clean_rtt GROUP BY 1),
        j AS (SELECT w, lag(w) OVER (ORDER BY month) AS prev FROM m)
        SELECT COUNT(*) FILTER (WHERE prev IS NOT NULL),
               COUNT(*) FILTER (WHERE prev IS NOT NULL AND abs(w / prev - 1) > 0.05), '' FROM j"""),

    ("K07", "Consistency", "Each provider code keeps one name over the 13 months", False,
     "Cosmetic. The analysis uses the most recent name for each code.",
     """WITH n AS (SELECT provider_code, count(DISTINCT provider_name) AS names FROM clean_rtt GROUP BY 1)
        SELECT COUNT(*), COUNT(*) FILTER (WHERE names > 1),
               string_agg(provider_code, ', ' ORDER BY provider_code) FILTER (WHERE names > 1)
        FROM n"""),
]


class BlockingCheckFailed(Exception):
    pass


def _run(con, spec, extra=None):
    cid, group, title, blocking, action, sql = spec
    if extra:
        sql = sql.replace("{period}", extra)
    checked, bad, example = con.execute(sql).fetchone()
    return {"id": cid, "group": group, "check": title, "blocking": blocking, "action": action,
            "rows_checked": int(checked or 0), "rows_affected": int(bad or 0),
            "example": str(example or "")}


def run_raw_checks(con, period_text):
    """Run every raw check on the table `raw` (one month). Returns a list of result dicts."""
    return [_run(con, spec, extra=period_text) for spec in RAW_CHECKS]


def run_clean_checks(con):
    return [_run(con, spec) for spec in CLEAN_CHECKS]


def summarise_raw(per_month):
    """per_month = [(month, [result, ...]), ...]. Add up over months: one result row per check."""
    merged = {}
    for month, results in per_month:
        for r in results:
            m = merged.setdefault(r["id"], dict(r, rows_checked=0, rows_affected=0, months_failing=0, example=""))
            m["rows_checked"] += r["rows_checked"]
            m["rows_affected"] += r["rows_affected"]
            if r["rows_affected"] > 0:
                m["months_failing"] += 1
            m["example"] = r["example"]          # keeps the most recent month's example
    return list(merged.values())


def status(r):
    return "PASS" if r["rows_affected"] == 0 else "FAIL"


def enforce(results):
    bad = [r for r in results if r["blocking"] and r["rows_affected"] > 0]
    if bad:
        lines = ", ".join(f"{r['id']} ({r['rows_affected']} rows)" for r in bad)
        raise BlockingCheckFailed(f"Blocking data quality check failed: {lines}. Analysis not run.")


def write_report(raw_summary, clean_results, cross_checks=None):
    """Write outputs/checks_results.csv and outputs/checks_report.md. Returns (passes, fails)."""
    allr = list(raw_summary) + list(clean_results)
    if cross_checks:
        allr += cross_checks
    with open(OUT / "checks_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "group", "check", "result", "blocking", "rows_checked", "rows_affected",
                    "months_failing", "example", "what_was_done"])
        for r in allr:
            w.writerow([r["id"], r["group"], r["check"], status(r), r["blocking"], r["rows_checked"],
                        r["rows_affected"], r.get("months_failing", ""), r["example"], r["action"]])

    passes = sum(status(r) == "PASS" for r in allr)
    fails = len(allr) - passes
    lines = [
        "# Data quality checks report",
        "",
        f"{len(allr)} checks. {passes} passed. {fails} failed.",
        "",
        "A check passes when 0 rows are affected. 'Rows checked' and 'rows affected' are added up over the "
        "13 monthly files (Oct 2025 to Oct 2026) for R checks. K checks run once on the clean table. "
        "X checks compare the SQL answers with an independent pandas calculation.",
        "A failed check is not always a disaster. Some are known quirks of the NHS file. "
        "The last column says what the clean step does about each one. "
        "Blocking checks stop the pipeline.",
        "",
        "| ID | Check | Result | Rows checked | Rows affected | Blocking | What was done |",
        "|---|---|---|---:|---:|---|---|",
    ]
    for r in allr:
        ex = f" Example: {r['example']}." if r["example"] and status(r) == "FAIL" else ""
        done = (r["action"] + ex) if status(r) == "FAIL" else "Nothing needed."
        lines.append(f"| {r['id']} | {r['check']} | **{status(r)}** | {r['rows_checked']:,} | "
                     f"{r['rows_affected']:,} | {'yes' if r['blocking'] else 'no'} | {done} |")
    (OUT / "checks_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return passes, fails
