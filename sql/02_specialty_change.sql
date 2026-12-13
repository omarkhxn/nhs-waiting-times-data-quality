-- 02_specialty_change.sql
-- For each specialty (England): the first month in our data against the last month (Oct 2025 vs Oct 2026).
-- excess_late_patients = how many MORE people are past 18 weeks than if the specialty had kept
--   last year's share. Positive = worse. Negative = better.
WITH bounds AS (SELECT MIN(month) AS m0, MAX(month) AS m1 FROM clean_rtt),
s AS (
    SELECT specialty_code,
           ARG_MAX(specialty_name, month)                         AS specialty_name,
           SUM(waiting)    FILTER (WHERE month = m0)              AS waiting_0,
           SUM(waiting)    FILTER (WHERE month = m1)              AS waiting_1,
           SUM(within_18)  FILTER (WHERE month = m0)              AS within_18_0,
           SUM(within_18)  FILTER (WHERE month = m1)              AS within_18_1,
           SUM(over_52)    FILTER (WHERE month = m0)              AS over_52_0,
           SUM(over_52)    FILTER (WHERE month = m1)              AS over_52_1
    FROM clean_rtt, bounds
    WHERE month IN (m0, m1)
    GROUP BY specialty_code
)
SELECT specialty_code, specialty_name,
       waiting_0, waiting_1,
       ROUND(100.0 * within_18_0 / waiting_0, 2)                  AS pct_within_18_0,
       ROUND(100.0 * within_18_1 / waiting_1, 2)                  AS pct_within_18_1,
       ROUND(100.0 * within_18_1 / waiting_1 - 100.0 * within_18_0 / waiting_0, 2) AS change_pp,
       waiting_1 - within_18_1                                    AS over_18_1,
       over_52_0, over_52_1,
       over_52_1 - over_52_0                                      AS change_over_52,
       ROUND((within_18_0 * 1.0 / waiting_0 - within_18_1 * 1.0 / waiting_1) * waiting_1) AS excess_late_patients
FROM s
ORDER BY change_pp, specialty_code
