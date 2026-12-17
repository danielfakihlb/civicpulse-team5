"""CivicPulse pipeline: one command rebuilds everything from the raw files.

Run it with:
    python -m pipeline.run

Right now this is the starting version (a "stub"). It finds the monthly
request files in data/raw/, counts the rows in each one, and writes a run log.
The real loading, checking and measures are added in the next weeks.

The raw files are never changed. They contain names and phone numbers,
so they stay out of the repository (see .gitignore).
"""

import csv
import glob
import json
import os
import time
from datetime import datetime, timezone

RAW_DIR = os.path.join("data", "raw")
LOG_DIR = "logs"
FILE_PATTERN = "AEFS_requests_20*.csv"  # the twelve monthly files, not the targets file


def count_rows(path):
    """Return the number of data rows in a CSV file (the header is not counted)."""
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.reader(f)
        next(reader, None)
        return sum(1 for _ in reader)


def run():
    files = sorted(glob.glob(os.path.join(RAW_DIR, FILE_PATTERN)))
    os.makedirs(LOG_DIR, exist_ok=True)

    if not files:
        print(f"No monthly files found in {RAW_DIR}/. Put the client's CSV files there and run again.")
        return []

    entries = []
    for path in files:
        start = time.perf_counter()
        rows_read = count_rows(path)
        # Stub: nothing is checked yet, so every row counts as loaded.
        rows_loaded = rows_read
        rows_set_aside = 0
        entries.append({
            "file": os.path.basename(path),
            "rows_read": rows_read,
            "rows_loaded": rows_loaded,
            "rows_set_aside": rows_set_aside,
            "seconds": round(time.perf_counter() - start, 3),
            "notes": "stub run: no checks applied yet",
        })

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_path = os.path.join(LOG_DIR, f"run_{stamp}.json")
    with open(log_path, "w") as f:
        json.dump(entries, f, indent=2)

    total = sum(e["rows_read"] for e in entries)
    print(f"{'File':32} {'Read':>7} {'Loaded':>7} {'Set aside':>10}")
    for e in entries:
        print(f"{e['file']:32} {e['rows_read']:>7} {e['rows_loaded']:>7} {e['rows_set_aside']:>10}")
    print(f"{'TOTAL':32} {total:>7}")
    print(f"Run log written to {log_path}")
    return entries


if __name__ == "__main__":
    run()
