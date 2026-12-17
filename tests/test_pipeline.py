"""Automatic checks for the pipeline. They run on every pull request (GitHub Actions)."""

import json
import os

from pipeline import run as pipeline_run


def _write_csv(path, rows):
    with open(path, "w") as f:
        f.write("REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS\n")
        for i in range(rows):
            f.write(f"AE{i},01-11-2025 10:00,,PLUMBING,PALM COURT,OPEN\n")


def test_rows_read_equals_loaded_plus_set_aside(tmp_path, monkeypatch):
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    _write_csv(raw / "AEFS_requests_2025_11.csv", 5)
    _write_csv(raw / "AEFS_requests_2025_12.csv", 3)
    monkeypatch.chdir(tmp_path)

    entries = pipeline_run.run()

    assert len(entries) == 2
    for e in entries:
        assert e["rows_read"] == e["rows_loaded"] + e["rows_set_aside"]
    assert sum(e["rows_read"] for e in entries) == 8


def test_run_log_is_written(tmp_path, monkeypatch):
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    _write_csv(raw / "AEFS_requests_2025_11.csv", 2)
    monkeypatch.chdir(tmp_path)

    pipeline_run.run()

    logs = os.listdir(tmp_path / "logs")
    assert len(logs) == 1
    with open(tmp_path / "logs" / logs[0]) as f:
        assert json.load(f)[0]["file"] == "AEFS_requests_2025_11.csv"
