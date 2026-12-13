-- 04_trust_month.sql
-- One row per trust and month for every trust we can track (structural_ok). Used for the trend test.
SELECT c.provider_code, e.provider_name, c.month,
       SUM(c.waiting)                                      AS waiting,
       SUM(c.within_18)                                    AS within_18,
       ROUND(100.0 * SUM(c.within_18) / SUM(c.waiting), 3) AS pct_within_18,
       SUM(c.over_52)                                      AS over_52
FROM clean_rtt c
JOIN "03_trust_eligibility" e USING (provider_code)
WHERE e.structural_ok
GROUP BY c.provider_code, e.provider_name, c.month
ORDER BY c.provider_code, c.month
