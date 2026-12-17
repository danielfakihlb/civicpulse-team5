"""Repeat-load test: loading the same month twice must leave the row counts unchanged.

Run it with:
    python -m pytest tests/test_repeat_load.py -v -s

The first test uses a small made-up month, so it also runs on GitHub (no client data there).
The second test uses the client's real November 2025 file when it is in data/raw/,
and is skipped otherwise.
"""

import os

import duckdb
import pytest

from pipeline import load

HEADER = "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
ROWS = [
    "AE1,05-11-2025 10:00,05-11-2025 12:00,PLUMBING,PALM COURT,COMPLETED,APP,X.,9,T1-101,P2\n",
    "AE2,06-11-2025 09:00,,LIFT,THE GROVE,OPEN,HELPDESK,X.,9,T2-202,P1\n",
    "AE3,07-11-2025 11:00,,TEST,PALM COURT,OPEN,APP,X.,9,T1-101,P3\n",            # set aside
    "AE1,05-11-2025 10:00,05-11-2025 12:00,PLUMBING,PALM COURT,COMPLETED,APP,X.,9,T1-101,P2\n",  # duplicate
]


def counts(con, month):
    loaded = con.execute("SELECT count(*) FROM fact_request WHERE month = ?", [month]).fetchone()[0]
    set_aside = con.execute("SELECT count(*) FROM rejected_rows WHERE month = ?", [month]).fetchone()[0]
    return loaded, set_aside


def load_twice(path, month):
    con = duckdb.connect()  # a fresh in-memory database for the test
    load.load_month(path, con)
    first = counts(con, month)
    load.load_month(path, con)
    second = counts(con, month)
    print(f"\n{os.path.basename(path)}: first load loaded={first[0]} set aside={first[1]}; "
          f"second load loaded={second[0]} set aside={second[1]}")
    return first, second


def test_repeat_load_made_up_month(tmp_path, monkeypatch):
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    (raw / "AEFS_requests_targets.csv").write_text(
        "SITE,P1_HRS,P2_HRS,P3_HRS,HOURS_BASIS,P1_RATE,P2_RATE,P3_RATE,MONTHLY_CAP_RS\n"
        "PALM COURT,2,12,72,WORKING,3000,300,100,45000\n"
        "THE GROVE,4,24,96,CLOCK,2500,250,50,90000\n")
    path = raw / "AEFS_requests_2025_11.csv"
    path.write_text(HEADER + "".join(ROWS))
    monkeypatch.chdir(tmp_path)

    first, second = load_twice(str(path), "2025-11")

    assert first == (2, 2)
    assert second == first


REAL_FILE = os.path.join("data", "raw", "AEFS_requests_2025_11.csv")


@pytest.mark.skipif(not os.path.exists(REAL_FILE), reason="client data not present (it is never in the repo)")
def test_repeat_load_real_november_file():
    first, second = load_twice(REAL_FILE, "2025-11")
    assert second == first
    assert sum(first) == load.read_raw(REAL_FILE).shape[0]
