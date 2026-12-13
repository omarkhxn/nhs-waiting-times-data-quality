"""Rebuild everything from the raw NHS files, with one command:   python run_all.py

Options:
  --download   fetch the 13 raw monthly files (about 46 MB) from NHS England first
  --quick      no raw files needed: start from the committed clean tables in data/clean/
               (runs the self-test, the clean-data checks, the analysis, the charts and the report;
               the raw checks R01 to R16 are not re-run and checks_report.md is left as it is)

Steps (each one only starts if the one before it worked):
  0. Check the raw files have not changed (SHA-256). Download them first only if asked: --download
     Self-test: feed the checks known-bad data and confirm they turn red
  1. Run the data quality checks on every raw monthly file, clean the data, run the clean-data checks
  2. SQL analysis (duckdb) + pandas cross-checks + trend tests
  3. Write the checks report (stops here if any blocking check failed)
  4. Charts
  5. REPORT.md (numbers are filled in from the output files)
"""
import hashlib
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
if hasattr(sys.stdout, "reconfigure"):                       # Windows consoles: never crash on a odd character
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import analysis      # noqa: E402
import build_clean   # noqa: E402
import charts        # noqa: E402
import checks        # noqa: E402
import download      # noqa: E402
import report        # noqa: E402
import selftest      # noqa: E402
from common import RAW, make_dirs  # noqa: E402


def step(title):
    print(f"\n[{time.strftime('%H:%M:%S')}] {title}", flush=True)


def verify_raw_files():
    expected = {}
    for line in (ROOT / "data" / "CHECKSUMS.sha256").read_text(encoding="utf-8").splitlines():
        digest, name = line.split(maxsplit=1)
        expected[name.strip()] = digest
    for name, digest in expected.items():
        path = RAW / name
        if not path.exists():
            raise SystemExit(f"Missing raw file {name}. Run:  python run_all.py --download   (or  python run_all.py --quick  to skip the raw files)")
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        if h.hexdigest() != digest:
            raise SystemExit(f"Raw file changed since download: {name}")
    print(f"  {len(expected)} raw files match their recorded SHA-256")


def main():
    t0 = time.time()
    make_dirs()
    quick = "--quick" in sys.argv
    if "--download" in sys.argv:
        step("Step 0a: download raw files")
        download.download_all(print)
    if quick:
        step("Step 0: quick mode, raw files not used")
    else:
        step("Step 0: verify raw files")
        verify_raw_files()

    step("Step 0b: self-test the checks (known-bad data must turn them red)")
    selftest.run(print)

    step("Step 1: raw checks on each month, clean, clean-data checks" if not quick else "Step 1: load the clean table, clean-data checks")
    if quick:
        con, raw_summary, clean_results = build_clean.build_from_clean(print)
    else:
        con, raw_summary, clean_results = build_clean.build(print)

    step("Step 2: analysis (SQL + pandas cross-check + trend tests)")
    _, _, _, cross = analysis.run(con, print)

    step("Step 3: checks report")
    checks.enforce(cross)
    if quick:
        bad = [r["id"] for r in list(clean_results) + list(cross) if r["rows_affected"] > 0]
        print(f"  quick mode: {len(clean_results)} clean checks and {len(cross)} cross-checks run; "
              f"failing: {', '.join(bad) or 'none'}. checks_report.md not rewritten.")
    else:
        passes, fails = checks.write_report(raw_summary, clean_results, cross)
        print(f"  {passes + fails} checks: {passes} PASS, {fails} FAIL (every FAIL is handled, see outputs/checks_report.md)")

    step("Step 4: charts")
    charts.run()
    print("  4 charts saved in charts/")

    step("Step 5: REPORT.md")
    report.write_report()
    print("  REPORT.md written")

    print(f"\nDONE in {time.time() - t0:.0f} seconds. Open REPORT.md first.")


if __name__ == "__main__":
    try:
        main()
    except checks.BlockingCheckFailed as err:
        print(f"\nSTOPPED: {err}")
        sys.exit(1)
