"""CivicPulse pipeline: one command rebuilds everything from the raw files.

Load every monthly file:
    python -m pipeline.run

Load one month only:
    python -m pipeline.run --month 2025-11

Put the client's CSV files (and the targets file) in data/raw/ first.
The raw files are never changed, and they stay out of the repository.
"""

import argparse
import glob
import os

from pipeline.load import DB_PATH, file_month, load_month

RAW_DIR = os.path.join("data", "raw")
FILE_PATTERN = "AEFS_requests_20*.csv"  # the twelve monthly files, not the targets file


def monthly_files(month=None):
    files = sorted(glob.glob(os.path.join(RAW_DIR, FILE_PATTERN)))
    if month:
        files = [f for f in files if file_month(f) == month]
    return files


def run(month=None):
    files = monthly_files(month)
    if not files:
        print(f"No monthly files found in {RAW_DIR}/" + (f" for {month}" if month else "")
              + ". Put the client's CSV files there and run again.")
        return []

    entries = [load_month(f) for f in files]

    print(f"{'File':30} {'Read':>7} {'Loaded':>7} {'Set aside':>10}")
    for e in entries:
        print(f"{e['source_file']:30} {e['rows_read']:>7} {e['rows_loaded']:>7} {e['rows_set_aside']:>10}")
    if len(entries) > 1:
        tot = {k: sum(e[k] for e in entries) for k in ("rows_read", "rows_loaded", "rows_set_aside")}
        print(f"{'TOTAL':30} {tot['rows_read']:>7} {tot['rows_loaded']:>7} {tot['rows_set_aside']:>10}")
    print(f"Saved to {DB_PATH} (tables: fact_request, rejected_rows, run_log)")
    return entries


def main():
    parser = argparse.ArgumentParser(description="CivicPulse pipeline")
    parser.add_argument("--month", help="load one month only, e.g. 2025-11")
    run(parser.parse_args().month)


if __name__ == "__main__":
    main()
