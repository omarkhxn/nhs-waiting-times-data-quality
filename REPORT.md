# Which NHS trusts are getting worse on waiting times? A checked answer

Project 1. NHS England Referral to Treatment (RTT) waiting times, October 2025 to October 2026.

## The question
A regional manager asks: **since October 2025, which NHS trusts are getting worse on the 18-week waiting standard, and where should we act first?**

## The data
NHS England publishes one file a month. It counts people still waiting for hospital treatment, by trust and specialty. I used 13 files (2,362,317 rows). Source: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/ . File links and the download date (10 December 2026) are in `data/SOURCES.md`.

## What I cleaned, and why
I wrote 23 data checks before any analysis: 15 pass, 8 fail, and every failure is handled (`outputs/checks_report.md`). I also proved the checks can fail (`src/selftest.py`: known-bad data turns them red). After the analysis, 4 of 4 cross-checks confirmed that SQL and pandas give the same answers. Four fixes change the result:

- **A Total row sits inside the data.** Adding every row gives 14,221,438 people waiting in October 2026, 2.0 times too many. I keep the specialty rows only. The right figure is 7,080,417.
- **Code NONC.** 30,302 people sit under a commissioner code with no name. NHS England leaves them out of its headline. Without them, my totals match the published ones in all 13 months. With them, October 2026 would be 30,302 too high.
- **Blank cells.** The file leaves week cells blank for zero. I count blanks as zero. All 833,225 rows still add up to the file's own total.
- **10 trusts cannot be tracked.** 9 skip some months and 1 has a one-month jump over 30% (Bristol, probably a merger). I leave them out of the ranking and list them in `outputs/trusts_not_comparable.csv`. They held 428,772 waiting people at their last report.

## Findings
1. **England improved.** The share waiting 18 weeks or less rose from 61.7% to 65.8% (+4.1 points). People waiting over 52 weeks fell from 170,759 to 114,120. 23 of 23 specialty groups improved. The lowest: oral surgery (54.9%), ear nose and throat (57.1%), plastic surgery (59.4%).
2. **4 of 126 trusts are getting worse on a steady trend.** 21 ended lower than they started. Only 4 also show a downward trend unlikely to be chance (q-value below 0.05, after allowing for 126 trusts tested). "Extra people" means more people past 18 weeks than if the trust had kept its October 2025 share.

| Rank | Trust | Waiting now | % within 18 weeks, before and now | Extra people past 18 weeks | Over 52 weeks, before and now | Trend test q-value |
|---:|---|---:|---|---:|---|---:|
| 1 | County Durham and Darlington | 56,409 | 68.7 to 63.5 | 2,922 | 553 to 1,530 | 0.004 |
| 2 | University Hospitals of North Midlands | 73,905 | 63.9 to 60.1 | 2,784 | 1,328 to 2,217 | 0.031 |
| 3 | North Tees and Hartlepool | 24,180 | 73.8 to 68.4 | 1,311 | 191 to 227 | 0.014 |
| 4 | Midlands Partnership University | 7,626 | 96.3 to 86.3 | 764 | 1 to 0 | <0.001 |

3. **The loss sits in a few specialties.**

- **County Durham and Darlington:** Trauma and Orthopaedic 86.1% to 77.0% (925 extra late); Dermatology 59.2% to 49.1% (620 extra late).
- **University Hospitals of North Midlands:** Neurology 74.5% to 46.5% (1,959 extra late); General Surgery 64.2% to 59.3% (484 extra late).
- **North Tees and Hartlepool:** Other - Paediatric Services 81.5% to 45.8% (771 extra late); Gynaecology 61.8% to 50.8% (330 extra late).
- **Midlands Partnership University:** Rheumatology 94.1% to 77.5% (758 extra late).

4. **A simple ranking would mislead.** Ranking by points lost puts Sussex Community first (-18.2 points). Its q-value is 0.13, so it is not on the list. Its share swung between 52.5% and 72.5%, and it reports 1 specialty.

## Recommendation
1. **Act first on County Durham and Darlington and University Hospitals of North Midlands.** They hold 5,706 of the 7,781 extra late people across the 4 flagged trusts. Their 52-week waits rose by 1,866.
2. **Start with the named specialties** in finding 3.
3. **First ask each trust: did what you report change?** County Durham and Darlington's list jumped 22.7% in one month, which can mean a reporting change, not worse care. Jumps of 15% or more: County Durham and Darlington (22.7%); Midlands Partnership University (17.3%).
4. **Ask NHS England to chase the 10 untracked trusts.**

## What remains uncertain
- **The trend test ranks, it does not prove.** Months follow each other, so the 13 points are not independent. About 1 in 20 flagged trusts may be a false alarm: 0.2 of 4.
- **The size rule matters a little.** I rank trusts with 5,000 or more waiting. At 2,500 the list has 6 trusts and keeps 4 of my 4. At 10,000 it has 3 and keeps 3.
- **I see counts, not causes.** The data cannot say if staffing, strikes or a reporting change moved a number.
- **Coverage.** Tracked trusts hold 90% of the national list. Independent providers and trusts with gaps are out.
