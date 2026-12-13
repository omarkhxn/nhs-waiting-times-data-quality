# Data sources

All data is public and official. Downloaded on **10 December 2026** (UTC) from NHS England.
`python run_all.py --download` saves the files into `data/raw/` exactly as downloaded. Nothing in that folder is edited.
The 13 monthly zips (about 46 MB) and the published-headline Excel file are not stored in this repo (the Excel file carries NHS staff names in its document properties). `data/clean/published_headline.csv` holds the headline figures I read from it.
`CHECKSUMS.sha256` holds the SHA-256 of every raw file. `run_all.py` checks it first, so a changed file is caught.

Licence: the NHS England statistics site names the Open Government Licence v3.0 (https://www.england.nhs.uk/statistics/). Licence text: https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/ . Contains public sector information licensed under the Open Government Licence v3.0.

## 1. RTT full extracts, one zip per month (13 files)

Referral to Treatment (RTT) waiting times, England. One CSV per month, one row per provider, commissioner,
RTT part and specialty. Each zip holds one CSV of about 80 MB with 121 columns.

Index pages (the zip links are on these pages):
- 2025-26 data: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2025-26/
- 2026-27 data: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2026-27/

| Month | Exact file URL |
|---|---|
| Oct 2025 | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2025/12/Full-CSV-data-file-Oct25-ZIP-4M-SrRW6y.zip |
| Nov 2025 | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/01/Full-CSV-data-file-Nov25-ZIP-4M-1Xmjkk.zip |
| Dec 2025 (revised 9 Jul 2026) | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/07/Full-CSV-data-file-Dec25-ZIP-3M-revised.zip |
| Jan 2026 | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/03/Full-CSV-data-file-Jan26-ZIP-4M-WL5BiP.zip |
| Feb 2026 | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/04/Full-CSV-data-file-Feb26-ZIP-4M-9j03fJT.zip |
| Mar 2026 (revised 9 Jul 2026) | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/07/Full-CSV-data-file-Mar26-ZIP-3M-revised.zip |
| Apr 2026 | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/06/Full-CSV-data-file-Apr26-ZIP-3M-X7gGnn.zip |
| May 2026 | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/07/Full-CSV-data-file-May26-ZIP-3M-3jBgba.zip |
| Jun 2026 | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/08/Full-CSV-data-file-Jun26-ZIP-3M-6jPlxd.zip |
| Jul 2026 | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/09/Full-CSV-data-file-Jul26-ZIP-4M-97ylx5.zip |
| Aug 2026 | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/10/Full-CSV-data-file-Aug26-ZIP-3M-vjgRdG.zip |
| Sep 2026 | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/11/Full-CSV-data-file-Sep26-ZIP-3M-ojyW5x.zip |
| Oct 2026 | https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/12/Full-CSV-data-file-Oct26-ZIP-4M-OxlPCI.zip |

The index page says December 2025 and March 2026 were revised on 9 July 2026. We use the revised files,
because they are the current official version.

## 2. Published headline figures (used only to check our totals)

RTT Overview Timeseries Including Estimates for Missing Trusts, October 2026 edition (Excel):
https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/12/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Oct26-XLS-140K-OxlPCI.xlsx

Saved as `data/raw/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Oct26.xlsx`.
We use the "reported" columns (not the "with estimates for missing data" columns), because our extract holds reported data only.

## Why this dataset

It is messy in the way real work data is messy: wide layout (105 week columns), a Total row inside the data,
a code with no name (NONC), blank cells that mean zero, trusts that merge, rename or stop reporting,
and a published headline to reconcile to. It is also a question a manager really asks.
