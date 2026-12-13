-- 03_trust_eligibility.sql
-- Which NHS trusts can we fairly track for 13 months?  One row per trust (code = 3 characters, starts with R).
-- A trust is left out of the trend ranking if it:
--   (a) is missing from any month            -> cannot draw a line through a gap
--   (b) has a one-month jump above 30%        -> usually a merger or reporting change (check K05)
--   (c) has fewer than 5,000 people waiting   -> percentages on small lists swing too much
WITH bounds AS (SELECT MIN(month) AS m0, MAX(month) AS m1, COUNT(DISTINCT month) AS n_months FROM clean_rtt),
names AS (
    SELECT provider_code, ARG_MAX(provider_name, month) AS provider_name FROM clean_rtt GROUP BY provider_code
),
t AS (
    SELECT provider_code, month, SUM(waiting) AS waiting
    FROM clean_rtt
    WHERE REGEXP_MATCHES(provider_code, '^R..$')
    GROUP BY provider_code, month
),
j AS (
    SELECT provider_code, month, waiting,
           LAG(waiting) OVER (PARTITION BY provider_code ORDER BY month) AS prev,
           LAG(month)   OVER (PARTITION BY provider_code ORDER BY month) AS prev_month
    FROM t
),
per_trust AS (
    SELECT provider_code,
           COUNT(*)                                       AS months_present,
           MAX(month)                                     AS last_month_seen,
           ARG_MAX(waiting, month)                        AS waiting_last_seen,
           MAX(CASE WHEN prev >= 5000 AND prev_month = month - INTERVAL 1 MONTH
                    THEN ABS(waiting * 1.0 / prev - 1) END) AS max_monthly_jump
    FROM j GROUP BY provider_code
)
SELECT p.provider_code, n.provider_name, p.months_present, p.last_month_seen, p.waiting_last_seen,
       ROUND(100 * COALESCE(p.max_monthly_jump, 0), 1)    AS max_monthly_jump_pct,
       (p.months_present = b.n_months AND COALESCE(p.max_monthly_jump, 0) <= 0.30) AS structural_ok,
       (p.months_present = b.n_months AND COALESCE(p.max_monthly_jump, 0) <= 0.30
            AND p.waiting_last_seen >= 5000)              AS eligible,
       CASE WHEN p.months_present < b.n_months                 THEN 'missing months'
            WHEN COALESCE(p.max_monthly_jump, 0) > 0.30        THEN 'one-month jump over 30% (merger or reporting change)'
            WHEN p.waiting_last_seen < 5000                    THEN 'fewer than 5,000 waiting'
            ELSE 'ok' END                                 AS status
FROM per_trust p
JOIN names n USING (provider_code)
CROSS JOIN bounds b
ORDER BY eligible DESC, waiting_last_seen DESC, provider_code
