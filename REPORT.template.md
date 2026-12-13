# Which NHS trusts are getting worse on waiting times? A checked answer

Project 1. NHS England Referral to Treatment (RTT) waiting times, {{m0}} to {{m1}}.

## The question
A regional manager asks: **since {{m0}}, which NHS trusts are getting worse on the 18-week waiting standard, and where should we act first?**

## The data
NHS England publishes one file a month. It counts people still waiting for hospital treatment, by trust and specialty. I used {{n_months}} files ({{raw_rows}} rows). Source: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/ . File links and the download date (10 December 2026) are in `data/SOURCES.md`.

## What I cleaned, and why
I wrote {{checks_total}} data checks before any analysis: {{checks_pass}} pass, {{checks_fail}} fail, and every failure is handled (`outputs/checks_report.md`). I also proved the checks can fail (`src/selftest.py`: known-bad data turns them red). After the analysis, {{cross_pass}} of {{cross_total}} cross-checks confirmed that SQL and pandas give the same answers. Four fixes change the result:

- **A Total row sits inside the data.** Adding every row gives {{naive_total}} people waiting in {{m1}}, {{naive_ratio}} times too many. I keep the specialty rows only. The right figure is {{waiting_m1}}.
- **Code NONC.** {{nonc_m1}} people sit under a commissioner code with no name. NHS England leaves them out of its headline. Without them, my totals match the published ones in all {{n_matches}} months. With them, {{m1}} would be {{nonc_m1}} too high.
- **Blank cells.** The file leaves week cells blank for zero. I count blanks as zero. All {{r11_rows}} rows still add up to the file's own total.
- **{{n_not_comparable}} trusts cannot be tracked.** {{nc_missing}} skip some months and {{nc_jump}} has a one-month jump over 30% ({{nc_jump_name}}, probably a merger). I leave them out of the ranking and list them in `outputs/trusts_not_comparable.csv`. They held {{nc_waiting}} waiting people at their last report.

## Findings
1. **England improved.** The share waiting 18 weeks or less rose from {{pct0}}% to {{pct1}}% ({{change_pp}} points). People waiting over 52 weeks fell from {{over52_0}} to {{over52_1}}. {{n_spec_improved}} of {{n_spec}} specialty groups improved. The lowest: {{lowest3}}.
2. **{{n_flagged}} of {{n_tested}} trusts are getting worse on a steady trend.** {{n_worse}} ended lower than they started. Only {{n_flagged}} also show a downward trend unlikely to be chance (q-value below 0.05, after allowing for {{n_tested}} trusts tested). "Extra people" means more people past 18 weeks than if the trust had kept its {{m0}} share.

{{priority_table}}

3. **The loss sits in a few specialties.**

{{hotspot_lines}}

4. **A simple ranking would mislead.** Ranking by points lost puts {{naive_top_name}} first ({{naive_top_pp}} points). Its q-value is {{naive_top_q}}, so it is not on the list. Its share swung between {{naive_top_min}}% and {{naive_top_max}}%, and it reports {{naive_top_nspec}} specialty.

## Recommendation
1. **Act first on {{top2_names}}.** They hold {{top2_excess}} of the {{top_extra_late_total}} extra late people across the {{n_flagged}} flagged trusts. Their 52-week waits rose by {{top2_over52_rise}}.
2. **Start with the named specialties** in finding 3.
3. **First ask each trust: did what you report change?** {{top_name}}'s list jumped {{top_jump}}% in one month, which can mean a reporting change, not worse care. Jumps of 15% or more: {{jump_flags}}.
4. **Ask NHS England to chase the {{n_not_comparable}} untracked trusts.**

## What remains uncertain
- **The trend test ranks, it does not prove.** Months follow each other, so the 13 points are not independent. About 1 in 20 flagged trusts may be a false alarm: {{expected_false}} of {{n_flagged}}.
- **The size rule matters a little.** I rank trusts with 5,000 or more waiting. At {{sens_lo_size}} the list has {{sens_lo_flagged}} trusts and keeps {{sens_lo_overlap}} of my {{n_flagged}}. At {{sens_hi_size}} it has {{sens_hi_flagged}} and keeps {{sens_hi_overlap}}.
- **I see counts, not causes.** The data cannot say if staffing, strikes or a reporting change moved a number.
- **Coverage.** Tracked trusts hold {{share_covered}}% of the national list. Independent providers and trusts with gaps are out.
