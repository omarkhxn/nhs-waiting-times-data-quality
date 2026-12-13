# Data quality checks report

27 checks. 19 passed. 8 failed.

A check passes when 0 rows are affected. 'Rows checked' and 'rows affected' are added up over the 13 monthly files (Oct 2025 to Oct 2026) for R checks. K checks run once on the clean table. X checks compare the SQL answers with an independent pandas calculation.
A failed check is not always a disaster. Some are known quirks of the NHS file. The last column says what the clean step does about each one. Blocking checks stop the pipeline.

| ID | Check | Result | Rows checked | Rows affected | Blocking | What was done |
|---|---|---|---:|---:|---|---|
| R01 | Provider code and provider name are filled in | **PASS** | 2,362,317 | 0 | yes | Nothing needed. |
| R02 | Commissioner code is filled in | **PASS** | 2,362,317 | 0 | yes | Nothing needed. |
| R03 | Commissioner name is filled in (incomplete-pathway rows) | **FAIL** | 833,225 | 13,783 | no | Not used in the analysis (we analyse by provider). Rows with code NONC are removed, see R16. Example: code NONC. |
| R04 | 'Total' column is filled in (incomplete-pathway rows) | **FAIL** | 833,225 | 833,225 | no | The file leaves 'Total' empty for incomplete pathways and puts the count in 'Total All'. We use 'Total All' and rebuild the total from the week columns (proved equal in R11). |
| R05 | Week-band cells are filled in (incomplete-pathway rows) | **FAIL** | 87,488,625 | 11,355,576 | no | Blank cells are counted as 0. Safe because the row still adds up to 'Total All' (R11). |
| R06 | No repeated row for the same month, provider, commissioner, part and specialty | **PASS** | 2,362,317 | 0 | yes | Nothing needed. |
| R07 | Period column matches the month of the file | **PASS** | 2,362,317 | 0 | yes | Nothing needed. |
| R08 | Every week-band cell is a whole number or blank (no text such as '*' or '-') | **PASS** | 172,672,041 | 0 | yes | Nothing needed. |
| R09 | 'Total All' is a whole number on every row | **PASS** | 2,362,317 | 0 | yes | Nothing needed. |
| R10 | No negative counts | **PASS** | 172,672,041 | 0 | yes | Nothing needed. |
| R11 | 'Total All' equals the sum of the week bands (incomplete-pathway rows) | **PASS** | 833,225 | 0 | yes | Nothing needed. |
| R12 | Specialty rows add up to the 'Total' specialty row (C_999) | **PASS** | 168,006 | 0 | yes | Nothing needed. |
| R13 | RTT Part Type is one of the five known parts | **PASS** | 2,362,317 | 0 | yes | Nothing needed. |
| R14 | Treatment Function Code is one of the 24 known codes | **PASS** | 2,362,317 | 0 | yes | Nothing needed. |
| R15 | 'Incomplete with decision to admit' (Part_2A) is never bigger than 'Incomplete' (Part_2) | **FAIL** | 395,582 | 47 | no | We do not use Part_2A at all, so nothing is changed. Logged so nobody uses it by mistake. |
| R16 | No pathways under commissioner code NONC (no commissioner, blank name) | **FAIL** | 833,225 | 13,382 | no | Removed. NHS England's published headline leaves them out; the totals only reconcile (K03) without them. Example: 30,302 pathways. |
| K01 | Clean rows: waiting > 0, 0 <= within 18 <= waiting, 0 <= over 52 <= waiting | **PASS** | 46,345 | 0 | yes | Nothing needed. |
| K02 | Clean table has one row per month, provider and specialty | **PASS** | 46,345 | 0 | yes | Nothing needed. |
| K03 | Our national totals equal the published NHS England headline (within 18 weeks, over 18 weeks, over 52 weeks; 13 months x 3 figures) | **PASS** | 39 | 0 | yes | Nothing needed. |
| K04 | Every NHS trust (3-character code starting with R) is present in all 13 months | **FAIL** | 149 | 9 | no | Trusts with missing months cannot be tracked over time. They are left out of the trend ranking and listed in outputs/trusts_not_comparable.csv so someone can chase them. Example: 31 trust-months missing. |
| K05 | No NHS trust with 5,000+ waiting changes by more than 30% in one month | **FAIL** | 1,579 | 1 | no | A jump this big is usually a merger or a reporting change, not a real change in waits. The trust is left out of the trend ranking and listed in outputs/trusts_not_comparable.csv. Example: RA7 Jul 2026. |
| K06 | National waiting list never moves more than 5% between months | **PASS** | 12 | 0 | no | Nothing needed. |
| K07 | Each provider code keeps one name over the 13 months | **FAIL** | 554 | 4 | no | Cosmetic. The analysis uses the most recent name for each code. Example: RA7, RRF, RWW, RXG. |
| X01 | National waiting, within-18 and over-52 per month: pandas equals SQL | **PASS** | 39 | 0 | yes | Nothing needed. |
| X02 | Specialty change in 18-week share and extra late patients: pandas equals SQL | **PASS** | 46 | 0 | yes | Nothing needed. |
| X03 | The set of trusts we can track: pandas equals SQL | **PASS** | 149 | 0 | yes | Nothing needed. |
| X04 | Top 10 of the action list: pandas equals SQL | **PASS** | 10 | 0 | yes | Nothing needed. |
