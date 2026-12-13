-- 00_clean_month.sql
-- Turns ONE raw monthly NHS file (table `raw`, every column is text) into tidy rows for `clean_rtt`.
-- The month is passed in as $month. Run once per month by src/build_clean.py.
--
-- Cleaning rules (each one is justified by a check in src/checks.py):
--   1. Keep Part_2 only            = incomplete pathways = people still waiting at month end.
--   2. Drop specialty C_999        = the file's own 'Total' row. Keeping it would count everyone twice (R12).
--   3. Drop commissioner NONC      = no commissioner. NHS England's headline excludes it (R16, K03).
--   4. Add up commissioners        = we want one row per provider and specialty.
--   5. Blank week cells count as 0 (R05, R11).
--   6. Turn the 105 week columns into three numbers:
--        within_18 = people waiting 18 weeks or less     (bands 'Gt 00 To 01' ... 'Gt 17 To 18')
--        over_52   = people waiting more than 52 weeks   (bands 'Gt 52 To 53' ... 'Gt 104 Weeks')
--        waiting   = everyone in every band

INSERT INTO clean_rtt
WITH incomplete AS (
    SELECT *
    FROM raw
    WHERE "RTT Part Type" = 'Part_2'
      AND "Treatment Function Code" <> 'C_999'
      AND "Commissioner Org Code" <> 'NONC'
),
by_provider_specialty AS (
    SELECT "Provider Org Code"        AS provider_code,
           any_value("Provider Org Name") AS provider_name,
           "Treatment Function Code"  AS specialty_code,
           any_value("Treatment Function Name") AS specialty_name,
           SUM(TRY_CAST(COLUMNS('^Gt ') AS BIGINT)) AS "\0"
    FROM incomplete
    GROUP BY "Provider Org Code", "Treatment Function Code"
),
long AS (
    -- one row per provider, specialty and week band. Blank cells are dropped by UNPIVOT, which equals 0.
    SELECT provider_code, provider_name, specialty_code, specialty_name, band, n,
           TRY_CAST(regexp_extract(band, '^Gt (\d+) ', 1) AS INTEGER) AS week_from
    FROM by_provider_specialty
    UNPIVOT (n FOR band IN (COLUMNS('^Gt ')))
)
SELECT CAST($month AS DATE)                              AS month,
       provider_code,
       provider_name,
       specialty_code,
       specialty_name,
       SUM(n)                                            AS waiting,
       COALESCE(SUM(n) FILTER (WHERE week_from < 18), 0)  AS within_18,
       COALESCE(SUM(n) FILTER (WHERE week_from >= 52), 0) AS over_52
FROM long
GROUP BY provider_code, provider_name, specialty_code, specialty_name
HAVING SUM(n) > 0;
