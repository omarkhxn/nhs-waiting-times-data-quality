-- 06_priority_trusts.sql
-- The action list: trusts whose 18-week share fell over the year AND whose 13-month trend is a
-- real downward trend (Mann-Kendall test, corrected for testing many trusts at once: q < 0.05).
-- Ranked by how many extra people are now past 18 weeks. `trust_tests` is built in Python (src/analysis.py).
SELECT ROW_NUMBER() OVER (ORDER BY c.excess_late_patients DESC, c.provider_code, c.provider_code) AS rank,
       c.provider_code, c.provider_name,
       c.waiting_1                AS waiting_now,
       c.pct_within_18_0, c.pct_within_18_1, c.change_pp,
       c.excess_late_patients,
       c.over_52_0, c.over_52_1, c.change_over_52,
       t.slope_pp_per_month, t.mk_p_value, t.mk_q_value,
       e.max_monthly_jump_pct
FROM "05_trust_change" c
JOIN trust_tests t USING (provider_code)
JOIN "03_trust_eligibility" e USING (provider_code)
WHERE c.eligible
  AND c.change_pp < 0
  AND t.slope_pp_per_month < 0
  AND t.mk_q_value < 0.05
ORDER BY c.excess_late_patients DESC
