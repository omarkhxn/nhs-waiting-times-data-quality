-- 07_hotspots.sql
-- Inside each priority trust: which specialties lost the most ground? (specialty lists of 500+ people only)
WITH bounds AS (SELECT MIN(month) AS m0, MAX(month) AS m1 FROM clean_rtt),
s AS (
    SELECT c.provider_code, c.specialty_code, ARG_MAX(c.specialty_name, c.month) AS specialty_name,
           SUM(waiting)   FILTER (WHERE month = m0) AS waiting_0,
           SUM(waiting)   FILTER (WHERE month = m1) AS waiting_1,
           SUM(within_18) FILTER (WHERE month = m0) AS within_18_0,
           SUM(within_18) FILTER (WHERE month = m1) AS within_18_1,
           SUM(over_52)   FILTER (WHERE month = m1) AS over_52_1
    FROM clean_rtt c, bounds
    WHERE c.month IN (m0, m1) AND c.provider_code IN (SELECT provider_code FROM "06_priority_trusts")
    GROUP BY c.provider_code, c.specialty_code
),
r AS (
    SELECT p.rank, p.provider_name, s.*,
           ROUND(100.0 * within_18_0 / waiting_0, 1) AS pct_within_18_0,
           ROUND(100.0 * within_18_1 / waiting_1, 1) AS pct_within_18_1,
           ROUND((within_18_0 * 1.0 / waiting_0 - within_18_1 * 1.0 / waiting_1) * waiting_1) AS excess_late_patients
    FROM s JOIN "06_priority_trusts" p USING (provider_code)
    WHERE waiting_0 > 0 AND waiting_1 >= 500
),
ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY provider_code ORDER BY excess_late_patients DESC, specialty_code) AS rn FROM r
)
SELECT rank, provider_code, provider_name, specialty_code, specialty_name, waiting_1 AS waiting_now,
       pct_within_18_0, pct_within_18_1, excess_late_patients, over_52_1
FROM ranked
WHERE rn <= 3 AND excess_late_patients > 0
ORDER BY rank, excess_late_patients DESC, specialty_code
