"""Full load: all monthly files, in any order, with no duplicate rows.

Run it with:
    python -m pytest tests/test_full_load.py -v -s

The first test uses three small made-up months, so it also runs on GitHub.
The second uses the client's twelve real files when they are in data/raw/,
and is skipped otherwise.
"""

import glob
import os

import duckdb
import pytest

from pipeline import load

HEADER = "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
TARGETS = ("SITE,P1_HRS,P2_HRS,P3_HRS,HOURS_BASIS,P1_RATE,P2_RATE,P3_RATE,MONTHLY_CAP_RS\n"
           "PALM COURT,2,12,72,WORKING,3000,300,100,45000\n")

DUPLICATE_CHECK = """
    SELECT req_no, count(*) AS copies
    FROM fact_request
    GROUP BY req_no
    HAVING count(*) > 1
"""


def load_all(files):
    """Load the files in the given order into a fresh database. Return what the checks need."""
    con = duckdb.connect()
    for f in files:
        load.load_month(f, con)
    per_month = con.execute(
        "SELECT month, count(*) FROM fact_request GROUP BY month ORDER BY month").fetchall()
    run_log_months = con.execute(
        "SELECT month, count(*) FROM run_log GROUP BY month ORDER BY month").fetchall()
    duplicates = con.execute(DUPLICATE_CHECK).fetchall()
    rejected = con.execute("SELECT count(*) FROM rejected_rows").fetchone()[0]
    return per_month, run_log_months, duplicates, rejected


def check_forward_and_reverse(files, expected_months):
    fwd = load_all(sorted(files))
    rev = load_all(sorted(files, reverse=True))
    print(f"\nforward: {sum(n for _, n in fwd[0])} loaded, {fwd[3]} set aside, months={len(fwd[0])}")
    print(f"reverse: {sum(n for _, n in rev[0])} loaded, {rev[3]} set aside, months={len(rev[0])}")
    print(f"duplicate check rows: forward={len(fwd[2])} reverse={len(rev[2])}")

    per_month, run_log_months, duplicates, _ = fwd
    assert len(per_month) == expected_months                        # every month in the table
    assert all(n == 1 for _, n in run_log_months)                   # each month once in the run log
    assert len(run_log_months) == expected_months
    assert rev[0] == fwd[0] and rev[3] == fwd[3]                    # reverse order = forward order
    assert duplicates == [] and rev[2] == []                        # no duplicate request numbers


def test_full_load_made_up_months(tmp_path, monkeypatch):
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    (raw / "AEFS_requests_targets.csv").write_text(TARGETS)
    months = {"2025_11": "11-2025", "2025_12": "12-2025", "2026_01": "01-2026"}
    for i, (name, mmyyyy) in enumerate(months.items()):
        row = f"AE{i},05-{mmyyyy} 10:00,,PLUMBING,PALM COURT,OPEN,APP,X.,9,T1-1,P2\n"
        (raw / f"AEFS_requests_{name}.csv").write_text(HEADER + row + row)  # second copy is a duplicate
    monkeypatch.chdir(tmp_path)

    check_forward_and_reverse(glob.glob(str(raw / "AEFS_requests_20*.csv")), expected_months=3)


REAL_FILES = glob.glob(os.path.join("data", "raw", "AEFS_requests_20*.csv"))


@pytest.mark.skipif(len(REAL_FILES) < 12, reason="client data not present (it is never in the repo)")
def test_full_load_real_twelve_months():
    check_forward_and_reverse(REAL_FILES, expected_months=12)
