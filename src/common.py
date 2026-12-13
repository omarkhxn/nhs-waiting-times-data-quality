"""Shared paths and small helpers. Nothing clever in here."""
import re
import tempfile
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
SQL = ROOT / "sql"
OUT = ROOT / "outputs"
CHARTS = ROOT / "charts"

MONTHS_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_FULL = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]

# Allowed values, copied from the NHS England file layout (see data/DATA_DICTIONARY.md)
PART_TYPES = ["Part_1A", "Part_1B", "Part_2", "Part_2A", "Part_3"]
SPECIALTY_CODES = (
    ["C_100", "C_101", "C_110", "C_120", "C_130", "C_140", "C_150", "C_160", "C_170", "C_300",
     "C_301", "C_320", "C_330", "C_340", "C_400", "C_410", "C_430", "C_502", "C_999",
     "X02", "X03", "X04", "X05", "X06"]
)

FIRST_MONTH = date(2025, 10, 1)   # the 12 months we compare: Oct 2025 against Oct 2026
LAST_MONTH = date(2026, 10, 1)


def make_dirs():
    for d in (CLEAN, OUT, CHARTS):
        d.mkdir(parents=True, exist_ok=True)


def month_zips():
    """Find the monthly zip files in data/raw. Returns [(month_start_date, zip_path)] oldest first."""
    found = []
    for z in sorted(RAW.glob("Full-CSV-data-file-*.zip")):
        m = re.search(r"Full-CSV-data-file-([A-Za-z]{3})(\d{2})-", z.name)
        if not m:
            continue
        month = MONTHS_ABBR.index(m.group(1)) + 1
        found.append((date(2000 + int(m.group(2)), month, 1), z))
    return sorted(found)


def period_label(month):
    """The text the NHS file uses in its Period column, e.g. RTT-October-2026."""
    return f"RTT-{MONTHS_FULL[month.month - 1]}-{month.year}"


def extract_csv(zip_path, into_dir):
    """Unzip the one CSV inside a monthly zip into into_dir and return its path."""
    with zipfile.ZipFile(zip_path) as zf:
        names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if len(names) != 1:
            raise RuntimeError(f"{zip_path.name}: expected one CSV, found {names}")
        zf.extract(names[0], into_dir)
    return Path(into_dir) / names[0]


def temp_dir():
    return tempfile.TemporaryDirectory(prefix="rtt_")
