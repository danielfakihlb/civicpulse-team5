"""Automatic checks for the pipeline. They run on every pull request (GitHub Actions).

Each validation rule has its own test, using a small made-up file with no personal data.
"""

import duckdb
import pandas as pd
import pytest

from pipeline import load

HEADER = "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
GOOD = "AE1,05-11-2025 10:00,05-11-2025 12:00,PLUMBING,PALM COURT,COMPLETED,APP,X.,9000000000,T1-101,P2\n"


@pytest.fixture
def project(tmp_path, monkeypatch):
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    (raw / "AEFS_requests_targets.csv").write_text(
        "SITE,P1_HRS,P2_HRS,P3_HRS,HOURS_BASIS,P1_RATE,P2_RATE,P3_RATE,MONTHLY_CAP_RS\n"
        "PALM COURT,2,12,72,WORKING,3000,300,100,45000\n"
        "THE GROVE,4,24,96,CLOCK,2500,250,50,90000\n")
    monkeypatch.chdir(tmp_path)
    return raw


def write(raw, name, rows):
    path = raw / name
    path.write_text(HEADER + "".join(rows))
    return str(path)


def reasons(path):
    good, rejected, _ = load.check_rows(load.read_raw(path), load.file_month(path))
    return good, dict(zip(rejected["req_no"], rejected["reason_code"]))


def test_good_row_is_loaded(project):
    good, rej = reasons(write(project, "AEFS_requests_2025_11.csv", [GOOD]))
    assert len(good) == 1 and rej == {}


def test_personal_data_is_dropped(project):
    raw = load.read_raw(write(project, "AEFS_requests_2025_11.csv", [GOOD]))
    assert "RESIDENT" not in raw.columns and "MOBILE" not in raw.columns


@pytest.mark.parametrize("row, code", [
    ("AE2,05-11-2025 10:00,,TEST,PALM COURT,OPEN,APP,X.,9,T1-1,P3\n", "TEST_ROW"),
    ("AE3,05-11-2025 10:00,,VISITOR PASS,PALM COURT,OPEN,APP,X.,9,T1-1,P3\n", "OUT_OF_SCOPE"),
    ("AE4,not a date,,PLUMBING,PALM COURT,OPEN,APP,X.,9,T1-1,P3\n", "BAD_RAISED_DATE"),
    ("AE5,05-11-2025 10:00,yesterday,PLUMBING,PALM COURT,COMPLETED,APP,X.,9,T1-1,P3\n", "BAD_COMPLETED_DATE"),
    ("AE6,05-11-2025 10:00,05-11-2025 09:00,PLUMBING,PALM COURT,COMPLETED,APP,X.,9,T1-1,P3\n", "CLOSED_BEFORE_OPENED"),
    ("AE7,05-11-2025 10:00,,GARDENING,PALM COURT,OPEN,APP,X.,9,T1-1,P3\n", "UNKNOWN_CATEGORY"),
    ("AE8,05-11-2025 10:00,,PLUMBING,MOON TOWERS,OPEN,APP,X.,9,T1-1,P3\n", "UNKNOWN_SITE"),
    ("AE9,05-11-2025 10:00,,PLUMBING,PALM COURT,COMPLETED,APP,X.,9,T1-1,P3\n", "STATUS_DATE_MISMATCH"),
    ("AE10,05-12-2025 10:00,,PLUMBING,PALM COURT,OPEN,APP,X.,9,T1-1,P3\n", "WRONG_MONTH_FILE"),
])
def test_each_check_sets_the_row_aside(project, row, code):
    _, rej = reasons(write(project, "AEFS_requests_2025_11.csv", [row]))
    assert list(rej.values()) == [code]


def test_exact_and_channel_duplicates(project):
    channel = GOOD.replace(",APP,", ",HELPDESK,").replace("10:00", "10:30")
    path = write(project, "AEFS_requests_2025_11.csv", [GOOD, GOOD, channel])
    good, rejected, _ = load.check_rows(load.read_raw(path), "2025-11")
    assert len(good) == 1
    assert sorted(rejected["reason_code"]) == ["CHANNEL_DUPLICATE", "EXACT_DUPLICATE"]


def test_corrections_do_not_reject(project):
    row = "AE11,14/11/25 06:22 PM,,Tap leak,Palm Court S-65,open,APP,X.,9,Tower 4 / 402,Urgent\n"
    blank_site = "AE12,2025-11-14T08:40:00,,Lift stuck,,OPEN,APP,X.,9,4-402,\n"
    good, rej = reasons(write(project, "AEFS_requests_2025_11.csv", [row, blank_site]))
    assert rej == {}
    g = good.set_index("req_no")
    assert g.loc["AE11", "category"] == "PLUMBING" and g.loc["AE11", "site"] == "PALM COURT"
    assert g.loc["AE11", "status"] == "OPEN" and g.loc["AE11", "flat"] == "T4-402"
    assert g.loc["AE12", "site"] == "UNALLOCATED" and g.loc["AE12", "priority"] == "P1"


def test_june_is_moved_from_utc(project):
    row = "AE13,10-06-2026 04:30,,PLUMBING,PALM COURT,OPEN,APP,X.,9,T1-1,P3\n"
    good, _ = reasons(write(project, "AEFS_requests_2026_06.csv", [row]))
    assert good.iloc[0]["raised_at"] == pd.Timestamp("2026-06-10 10:00")


def test_shift_end_flag(project):
    row = GOOD.replace("05-11-2025 12:00", "05-11-2025 18:05")
    good, _ = reasons(write(project, "AEFS_requests_2025_11.csv", [row]))
    assert bool(good.iloc[0]["shift_end_flag"])


def test_rows_read_equals_loaded_plus_set_aside_and_run_log(project):
    bad = GOOD.replace("PLUMBING", "TEST").replace("AE1,", "AE99,")
    path = write(project, "AEFS_requests_2025_11.csv", [GOOD, bad, GOOD])
    con = duckdb.connect()
    entry = load.load_month(path, con)
    assert (entry["rows_read"], entry["rows_loaded"], entry["rows_set_aside"]) == (3, 1, 2)
    assert con.execute("SELECT count(*) FROM run_log").fetchone()[0] == 1


def test_loading_a_month_twice_changes_nothing(project):
    path = write(project, "AEFS_requests_2025_11.csv", [GOOD])
    con = duckdb.connect()
    load.load_month(path, con)
    load.load_month(path, con)
    assert con.execute("SELECT count(*) FROM fact_request").fetchone()[0] == 1
    assert con.execute("SELECT count(*) FROM run_log").fetchone()[0] == 2
