"""Optional step 0: download the raw NHS England files again (python run_all.py --download).
The files are already in data/raw, so a normal run does not need the internet.
Source page: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/
"""
import urllib.request

from common import RAW

BASE = "https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/"
FILES = [
    "2025/12/Full-CSV-data-file-Oct25-ZIP-4M-SrRW6y.zip",
    "2026/01/Full-CSV-data-file-Nov25-ZIP-4M-1Xmjkk.zip",
    "2026/07/Full-CSV-data-file-Dec25-ZIP-3M-revised.zip",
    "2026/03/Full-CSV-data-file-Jan26-ZIP-4M-WL5BiP.zip",
    "2026/04/Full-CSV-data-file-Feb26-ZIP-4M-9j03fJT.zip",
    "2026/07/Full-CSV-data-file-Mar26-ZIP-3M-revised.zip",
    "2026/06/Full-CSV-data-file-Apr26-ZIP-3M-X7gGnn.zip",
    "2026/07/Full-CSV-data-file-May26-ZIP-3M-3jBgba.zip",
    "2026/08/Full-CSV-data-file-Jun26-ZIP-3M-6jPlxd.zip",
    "2026/09/Full-CSV-data-file-Jul26-ZIP-4M-97ylx5.zip",
    "2026/10/Full-CSV-data-file-Aug26-ZIP-3M-vjgRdG.zip",
    "2026/11/Full-CSV-data-file-Sep26-ZIP-3M-ojyW5x.zip",
    "2026/12/Full-CSV-data-file-Oct26-ZIP-4M-OxlPCI.zip",
]
HEADLINE = ("2026/12/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Oct26-XLS-140K-OxlPCI.xlsx",
            "RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Oct26.xlsx")


def download_all(log=print):
    RAW.mkdir(parents=True, exist_ok=True)
    jobs = [(BASE + f, f.split("/")[-1]) for f in FILES] + [(BASE + HEADLINE[0], HEADLINE[1])]
    for url, name in jobs:
        target = RAW / name
        if target.exists():
            continue
        log(f"  downloading {name}")
        urllib.request.urlretrieve(url, target)


if __name__ == "__main__":
    download_all()
