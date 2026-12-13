# NHS waiting times: a data quality check, then a recommendation

> **In plain words:** Before analysing NHS waiting lists, I checked the data and found a mistake: a Total row that doubled the count. After the fix, my totals matched the published NHS England figures in all 13 months, and 4 of 126 trusts were getting worse on a steady trend.

**Question:** since October 2025, which NHS trusts in England are getting worse on the 18-week waiting standard, and where should a manager act first?

I built this to show how I work with messy public data: write the data quality checks first, prove the checks can fail, reconcile my totals to the official published figures, and only then rank trusts. The one-page answer is [`REPORT.md`](REPORT.md). The full list of checks is [`outputs/checks_report.md`](outputs/checks_report.md).

> Built with AI assistance (Claude Code); I designed and verified the checks.

## Data source and licence

NHS England, Referral to Treatment (RTT) waiting times: 13 monthly files, October 2025 to October 2026, plus NHS England's published headline time series (used only to check my totals).

- Page: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/
- Exact file links and download date (10 December 2026): [`data/SOURCES.md`](data/SOURCES.md)
- Licence: Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Contains public sector information licensed under the OGL v3.0.

The 13 monthly zips are about 46 MB, so they are not stored here. `python run_all.py --download` fetches them (and the published headline Excel file) and checks each one against its SHA-256 in `data/CHECKSUMS.sha256`. The repo does hold the cleaned table and the headline figures I read from the Excel file (`data/clean/`, 4 MB), which lets you rerun the analysis without the download.

## How to run it

You need Python 3.10 or newer (I tested on 3.12). Check with `python --version` (Windows) or `python3 --version` (Mac).

**Windows (PowerShell):**

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run_all.py --quick
```

**Mac / Linux:**

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_all.py --quick
```

- `python run_all.py --quick` needs no download. It takes under a minute. It runs the self-test, the clean-data checks, the analysis, the charts and the report from the committed clean table.
- `python run_all.py --download` is the full run. It fetches the 13 raw files, runs the raw checks on every one, rebuilds the clean table and then does everything above. It takes a few minutes, mostly for the download.

Both stop at the first blocking problem and print what failed.

## What the checks are

`src/checks.py` holds 23 checks. Each one is a single SQL query (DuckDB) that counts the rows it looked at and the rows that broke the rule. A check passes at 0 rows affected.

- **R01 to R16** run on each raw monthly file: missing codes, names and cells, repeated rows, text in count cells, negative counts, rows that do not add up to the file's own total, specialty codes outside the allowed list, and the no-name commissioner code NONC.
- **K01 to K07** run on the clean table: totals against NHS England's published headline (K03), trusts missing months, big month-to-month jumps, one name per provider code.
- **X01 to X04** rebuild the key tables in pandas and must equal the SQL answers.
- **Self-test** (`src/selftest.py`): feeds the checks deliberately broken data and fails the run unless each break turns its check red. A green check only means something if it can go red.

Blocking checks stop the run. The other failures are known quirks of the NHS file, and each one has a handled fix recorded in the checks report.

## Results

All numbers below come from `REPORT.md` and `outputs/`, which the code writes.

- 13 files, 2,362,317 rows. 23 checks: 15 pass, 8 fail, and every failure is handled. 4 of 4 SQL-versus-pandas cross-checks agree.
- **A Total row sits inside the data.** Adding every row gives 14,221,438 people waiting in October 2026, 2.0 times too many. Keeping the specialty rows only gives 7,080,417.
- **Code NONC.** 30,302 people sit under a commissioner code with no name. NHS England leaves them out of its headline. Without them, my totals match the published ones in all 13 months.
- **10 trusts cannot be tracked** (9 skip months, 1 has a one-month jump over 30%). They are listed in `outputs/trusts_not_comparable.csv`, not ranked.
- **England improved.** The share waiting 18 weeks or less rose from 61.7% to 65.8%. People waiting over 52 weeks fell from 170,759 to 114,120.
- **4 of 126 trusts are getting worse on a steady trend** (Mann-Kendall test, Benjamini-Hochberg q below 0.05, 126 trusts tested): County Durham and Darlington, University Hospitals of North Midlands, North Tees and Hartlepool, Midlands Partnership University. The first two hold 5,706 of the 7,781 extra people past 18 weeks across the four.
- A simple ranking by points lost would put Sussex Community first (-18.2 points). Its q-value is 0.13, so it is not flagged.

## Limitations

- Months follow each other, so the 13 points per trust are not independent. The trend test ranks trusts; it does not prove anything. About 1 in 20 flagged trusts may be a false alarm (0.2 of 4).
- The 5,000-people size rule is my choice. I tested 2,500 and 10,000: the main trusts stay (`outputs/sensitivity_size_rule.csv`).
- The data are counts of people waiting. They cannot say why (staffing, strikes, or a change in what a trust reports). A merger or reporting change can look like a decline.
- Reported data only, no estimates for missing trusts. Independent providers and trusts with gaps are out. The 126 tracked trusts hold about 90% of the national list.
- The NONC patients are not in my trust numbers, because the official headline leaves them out too.

## Folder map

```
run_all.py               one command, runs everything (--quick or --download)
REPORT.md                the one-page answer (built from REPORT.template.md)
data/SOURCES.md          exact URLs, download date, licence
data/DATA_DICTIONARY.md  every column: meaning, type, allowed values
data/CHECKSUMS.sha256    SHA-256 of every raw file
data/clean/              clean table and published headline figures
data/raw/                empty until you run --download
sql/                     cleaning rules and the analysis, in DuckDB SQL
src/                     checks, self-test, analysis, charts, report
outputs/                 every table the report uses, and the checks report
charts/                  4 png charts
```

## Licence

Code: MIT (see `LICENSE`). Data: Open Government Licence v3.0, from NHS England (see above).
