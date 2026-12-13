-- 01_national_trend.sql
-- England, every month: how many people wait, and what share has waited 18 weeks or less.
-- Published columns come from NHS England's own time series, so anyone can see ours matches theirs.
SELECT c.month,
       SUM(c.waiting)                                          AS waiting,
       SUM(c.within_18)                                        AS within_18,
       SUM(c.waiting) - SUM(c.within_18)                       AS over_18,
       ROUND(100.0 * SUM(c.within_18) / SUM(c.waiting), 2)     AS pct_within_18,
       SUM(c.over_52)                                          AS over_52,
       ANY_VALUE(p.within_18)                                  AS published_within_18,
       ROUND(100.0 * ANY_VALUE(p.pct_within_18), 2)            AS published_pct_within_18,
       SUM(c.within_18) - ANY_VALUE(p.within_18)               AS diff_vs_published
FROM clean_rtt c
LEFT JOIN published_headline p USING (month)
GROUP BY c.month
ORDER BY c.month
