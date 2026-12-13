-- 05_trust_change.sql
-- Each trackable trust: first month against last month (Oct 2025 vs Oct 2026).
-- excess_late_patients: how many MORE people are past 18 weeks than if the trust had kept last year's share.
WITH bounds AS (SELECT MIN(month) AS m0, MAX(month) AS m1 FROM clean_rtt),
a AS (
    SELECT provider_code, provider_name,
           SUM(waiting)   FILTER (WHERE month = m0) AS waiting_0,
           SUM(waiting)   FILTER (WHERE month = m1) AS waiting_1,
           SUM(within_18) FILTER (WHERE month = m0) AS within_18_0,
           SUM(within_18) FILTER (WHERE month = m1) AS within_18_1,
           SUM(over_52)   FILTER (WHERE month = m0) AS over_52_0,
           SUM(over_52)   FILTER (WHERE month = m1) AS over_52_1
    FROM "04_trust_month", bounds
    WHERE month IN (m0, m1)
    GROUP BY provider_code, provider_name
)
SELECT a.provider_code, a.provider_name, e.eligible,
       waiting_0, waiting_1,
       ROUND(100.0 * within_18_0 / waiting_0, 2) AS pct_within_18_0,
       ROUND(100.0 * within_18_1 / waiting_1, 2) AS pct_within_18_1,
       ROUND(100.0 * within_18_1 / waiting_1 - 100.0 * within_18_0 / waiting_0, 2) AS change_pp,
       over_52_0, over_52_1, over_52_1 - over_52_0 AS change_over_52,
       ROUND((within_18_0 * 1.0 / waiting_0 - within_18_1 * 1.0 / waiting_1) * waiting_1) AS excess_late_patients
FROM a
JOIN "03_trust_eligibility" e USING (provider_code)
ORDER BY change_pp, provider_code
