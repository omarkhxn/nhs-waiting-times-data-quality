# Data dictionary

Three tables matter. (1) the raw NHS file, (2) our clean table, (3) the published headline used to check ours.

## 1. Raw NHS file: `data/raw/Full-CSV-data-file-<Mon><yy>-ZIP-*.zip`

One CSV per month, 121 columns, one row per provider, commissioner, RTT part and specialty.
Every column is read as text first, then converted. Source for every column: NHS England RTT monthly collection.

| Column | Meaning | Type | Allowed values |
|---|---|---|---|
| Period | Month of the file | text | `RTT-<MonthName>-<year>`, for example `RTT-October-2026`. One value per file. |
| Provider Parent Org Code | Code of the organisation that hosts the provider (an ICB) | text | 3 or 5 character code |
| Provider Parent Name | Name of that organisation | text | free text |
| Provider Org Code | Code of the hospital trust or other provider doing the treatment | text | NHS trusts: 3 characters starting with R. Independent providers: other codes (often start with N, 5 characters) |
| Provider Org Name | Name of the provider | text | free text. A code can change name over time (merger or rename) |
| Commissioner Parent Org Code | Code of the parent of the commissioner | text | blank for hubs and for NONC |
| Commissioner Parent Name | Name of that parent | text | free text, may be blank |
| Commissioner Org Code | Who pays for the care | text | 3 or 5 character code, or `NONC` (no commissioner, blank name) |
| Commissioner Org Name | Name of the commissioner | text | free text, blank for NONC and some codes |
| RTT Part Type | Which RTT measure the row belongs to | text | `Part_1A` completed admitted, `Part_1B` completed non-admitted, `Part_2` incomplete (still waiting), `Part_2A` incomplete with a decision to admit (a subset of Part_2), `Part_3` new RTT periods (clock starts) |
| RTT Part Description | Plain name for the part | text | one fixed text per part |
| Treatment Function Code | Specialty code | text | 24 codes: C_100 C_101 C_110 C_120 C_130 C_140 C_150 C_160 C_170 C_300 C_301 C_320 C_330 C_340 C_400 C_410 C_430 C_502 X02 X03 X04 X05 X06, and `C_999` which is the file's own Total row |
| Treatment Function Name | Specialty name | text | one fixed text per code |
| Gt 00 To 01 Weeks SUM 1 ... Gt 103 To 104 Weeks SUM 1 | People whose wait is more than N and up to N+1 weeks. 104 columns, one per week. `Gt 17 To 18` means waiting more than 17 and up to 18 weeks | whole number | 0 or more. A blank cell means 0 (proved in check R11) |
| Gt 104 Weeks SUM 1 | People waiting more than 104 weeks | whole number | 0 or more, blank means 0 |
| Total | Sum of week bands | whole number | filled for completed pathways (Part_1A, Part_1B). **Blank for Part_2, Part_2A and Part_3** |
| Patients with unknown clock start date | Completed pathways where the start date is not known | whole number | filled on some Part_1A and Part_1B rows. Blank on every Part_2, Part_2A and Part_3 row |
| Total All | Total people in the row (bands plus unknown clock start) | whole number | 1 or more. The column to use for incomplete pathways |

## 2. Clean table: `data/clean/rtt_incomplete_clean.csv`

Built by `sql/00_clean_month.sql`. One row per month, provider and specialty. Incomplete pathways only.
Commissioners are added up. Total rows (C_999) and commissioner NONC are removed.

| Column | Meaning | Type | Allowed values | Source |
|---|---|---|---|---|
| month | First day of the month | date | 2025-10-01 to 2026-10-01 | `Period` |
| provider_code | Provider code | text | as in raw | `Provider Org Code` |
| provider_name | Provider name as in that month | text | free text | `Provider Org Name` |
| specialty_code | Specialty code | text | the 23 codes above without C_999 | `Treatment Function Code` |
| specialty_name | Specialty name | text | free text | `Treatment Function Name` |
| waiting | People still waiting at month end | whole number | more than 0 | sum of all week bands |
| within_18 | People waiting 18 weeks or less | whole number | 0 to waiting | sum of bands `Gt 00 To 01` to `Gt 17 To 18` |
| over_52 | People waiting more than 52 weeks | whole number | 0 to waiting | sum of bands `Gt 52 To 53` to `Gt 104 Weeks` |

Derived figures used in the analysis: over 18 weeks = waiting minus within_18. Percent within 18 weeks = within_18 divided by waiting, times 100.

## 3. Published headline: `data/clean/published_headline.csv`

Copied from NHS England's own Excel time series (see `data/SOURCES.md`). Used only to check our totals.

| Column | Meaning | Type | Allowed values | Source |
|---|---|---|---|---|
| month | First day of the month | date | 2025-10-01 to 2026-10-01 here | Excel column "Month" |
| within_18 | People waiting 18 weeks or less, reported data | whole number | 0 or more | "No. within 18 weeks" |
| over_18 | People waiting more than 18 weeks, reported data | whole number | 0 or more | "No. > 18 weeks" |
| over_52 | People waiting more than 52 weeks, reported data | whole number | 0 or more | "No. > 52 weeks" |
| pct_within_18 | Share within 18 weeks, as a fraction | decimal | 0 to 1 | "% within 18 weeks" |

## 4. Raw totals helper: `data/clean/raw_totals.csv`

Only used for chart 4. Straight sums from the raw Part_2 rows: `all_rows` (every row, including Total rows and NONC),
`total_rows` (C_999 rows only), `nonc_total_rows` (C_999 rows for NONC only). All are counts of people.
