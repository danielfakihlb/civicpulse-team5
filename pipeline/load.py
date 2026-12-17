"""Load one monthly file into DuckDB, check every row, and write a run log row.

Each row ends up in exactly one place:
  fact_request   rows that passed every check
  rejected_rows  rows set aside, with a reason code (never dropped, never silently fixed)

So for every file: rows read = rows loaded + rows set aside.
Loading the same month again replaces that month; it never adds a second copy.
"""

import os
import re
import time
from datetime import datetime, timezone

import duckdb
import pandas as pd

from pipeline import rules

DB_PATH = os.path.join("data", "processed", "civicpulse.duckdb")
TARGETS_FILE = os.path.join("data", "raw", "AEFS_requests_targets.csv")


def file_month(path):
    """AEFS_requests_2026_06.csv -> '2026-06'."""
    m = re.search(r"(\d{4})_(\d{2})\.csv$", os.path.basename(path))
    if not m:
        raise ValueError(f"Cannot tell the month from the file name: {path}")
    return f"{m.group(1)}-{m.group(2)}"


def read_raw(path):
    """Read a raw file as text, drop personal columns, keep the source row number."""
    raw = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8",
                      encoding_errors="replace")
    raw = raw.drop(columns=[c for c in rules.PERSONAL_COLUMNS if c in raw.columns])
    raw.insert(0, "source_row", range(2, len(raw) + 2))  # row 1 is the header
    raw.insert(0, "source_file", os.path.basename(path))
    return raw


def known_sites():
    if not os.path.exists(TARGETS_FILE):
        raise FileNotFoundError(f"Targets file missing: {TARGETS_FILE}")
    return pd.read_csv(TARGETS_FILE, dtype=str)["SITE"].str.strip().str.upper().tolist()


def check_rows(raw, month):
    """Apply the corrections, then the row checks in the order of design section 4.

    Returns (good, rejected, corrections) where corrections counts rows changed by each rule.
    """
    df = raw.copy()
    corrections = {}

    df["category"] = rules.clean_category(df["CATEGORY"])
    corrections["category_spelling"] = int((df["category"].notna()
                                            & (df["category"] != df["CATEGORY"].str.strip())).sum())

    df["site"], site_ok = rules.clean_site(df["SITE"], known_sites())
    corrections["site_name"] = int((df["SITE"].str.strip().str.upper().isin(rules.SITE_MAP)).sum())
    corrections["blank_site_to_unallocated"] = int((df["site"] == rules.UNALLOCATED).sum())

    df["status"] = rules.clean_status(df["STATUS"])
    corrections["status_case"] = int((df["status"] != df["STATUS"].str.strip()).sum())

    df["flat"] = rules.clean_flat(df["FLAT"])
    df["source"] = df["SOURCE"].str.strip().str.upper()

    df["raised_at"] = rules.parse_dates(df["RAISED_ON"])
    df["completed_at"] = rules.parse_dates(df["COMPLETED_ON"])
    if month in rules.UTC_MONTHS:
        df["raised_at"] += rules.IST_OFFSET
        df["completed_at"] += rules.IST_OFFSET
        corrections["utc_to_ist_plus_5h30"] = len(df)

    df["priority"] = df["category"].map(rules.CATEGORY_PRIORITY)
    df["shift_end_flag"] = rules.shift_end_flag(df["completed_at"])
    df["on_hold_now"] = df["status"] == "ON HOLD"

    # Row checks, in order. A row keeps the first reason it fails.
    df["reason_code"] = pd.NA
    df["reason_detail"] = pd.NA

    def reject(mask, code, detail):
        new = mask & df["reason_code"].isna()
        df.loc[new, "reason_code"] = code
        df.loc[new, "reason_detail"] = detail[new] if isinstance(detail, pd.Series) else detail

    raw_cols = rules.KEEP_COLUMNS
    reject(df["category"] == "TEST", "TEST_ROW", "category is TEST")
    reject(df["category"].isin(rules.OUT_OF_SCOPE_CATEGORIES), "OUT_OF_SCOPE",
           "category " + df["category"].fillna(""))
    reject(df.duplicated(subset=raw_cols, keep="first"), "EXACT_DUPLICATE",
           "same values as an earlier row")
    # Channel duplicates: same request number from another channel. We keep the row
    # raised first (rule pending with the client, decision 10).
    order = df.sort_values(["raised_at", "source_row"]).index
    still_in = df.loc[order, "reason_code"].isna()
    dup = df.loc[order][still_in].duplicated(subset=["REQ_NO"], keep="first")
    reject(df.index.isin(dup[dup].index), "CHANNEL_DUPLICATE",
           "request number already loaded from another channel")
    reject(df["raised_at"].isna(), "BAD_RAISED_DATE", "raised: " + df["RAISED_ON"])
    reject(df["completed_at"].isna() & (df["COMPLETED_ON"].str.strip() != ""),
           "BAD_COMPLETED_DATE", "completed: " + df["COMPLETED_ON"])
    reject(df["completed_at"] < df["raised_at"], "CLOSED_BEFORE_OPENED",
           "completed " + df["COMPLETED_ON"] + " before raised " + df["RAISED_ON"])
    reject(df["category"].isna(), "UNKNOWN_CATEGORY", "category: " + df["CATEGORY"])
    reject(~site_ok, "UNKNOWN_SITE", "site: " + df["SITE"])
    reject((df["status"] == "COMPLETED") & df["completed_at"].isna(), "STATUS_DATE_MISMATCH",
           "COMPLETED with no completion date")
    reject((df["status"] != "COMPLETED") & df["completed_at"].notna(), "STATUS_DATE_MISMATCH",
           df["status"] + " with a completion date")
    reject(df["raised_at"].dt.strftime("%Y-%m") != month, "WRONG_MONTH_FILE",
           "raised " + df["raised_at"].dt.strftime("%Y-%m-%d") + " in the " + month + " file")

    good_mask = df["reason_code"].isna()
    good = df.loc[good_mask, ["source_file", "source_row", "REQ_NO", "raised_at", "completed_at",
                              "site", "category", "priority", "status", "source", "flat",
                              "shift_end_flag", "on_hold_now"]].rename(columns={"REQ_NO": "req_no"})
    good.insert(3, "month", month)
    rejected = df.loc[~good_mask, ["source_file", "source_row", "REQ_NO",
                                   "reason_code", "reason_detail"]].rename(columns={"REQ_NO": "req_no"})
    rejected.insert(2, "month", month)
    return good, rejected, corrections


SCHEMA = """
CREATE TABLE IF NOT EXISTS fact_request (
    source_file VARCHAR, source_row INTEGER, req_no VARCHAR, month VARCHAR,
    raised_at TIMESTAMP, completed_at TIMESTAMP, site VARCHAR, category VARCHAR,
    priority VARCHAR, status VARCHAR, source VARCHAR, flat VARCHAR,
    shift_end_flag BOOLEAN, on_hold_now BOOLEAN);
CREATE TABLE IF NOT EXISTS rejected_rows (
    source_file VARCHAR, source_row INTEGER, month VARCHAR, req_no VARCHAR,
    reason_code VARCHAR, reason_detail VARCHAR);
CREATE TABLE IF NOT EXISTS run_log (
    run_at TIMESTAMP, source_file VARCHAR, month VARCHAR, rows_read INTEGER,
    rows_loaded INTEGER, rows_set_aside INTEGER, seconds DOUBLE, corrections VARCHAR);
"""


def load_month(path, con=None):
    """Load one monthly file end to end. Returns the run log entry as a dict."""
    start = time.perf_counter()
    month = file_month(path)
    own_con = con is None
    if own_con:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        con = duckdb.connect(DB_PATH)
    con.execute(SCHEMA)

    raw = read_raw(path)
    good, rejected, corrections = check_rows(raw, month)

    # Replace this month, so loading it again changes nothing
    con.execute("DELETE FROM fact_request WHERE month = ?", [month])
    con.execute("DELETE FROM rejected_rows WHERE month = ?", [month])
    con.execute("INSERT INTO fact_request SELECT * FROM good")
    con.execute("INSERT INTO rejected_rows SELECT * FROM rejected")

    entry = {
        "run_at": datetime.now(timezone.utc).replace(tzinfo=None),
        "source_file": os.path.basename(path),
        "month": month,
        "rows_read": len(raw),
        "rows_loaded": len(good),
        "rows_set_aside": len(rejected),
        "seconds": round(time.perf_counter() - start, 3),
        "corrections": ", ".join(f"{k}={v}" for k, v in corrections.items() if v),
    }
    if entry["rows_read"] != entry["rows_loaded"] + entry["rows_set_aside"]:
        raise RuntimeError(f"Row counts do not add up for {path}: {entry}")
    con.execute("INSERT INTO run_log VALUES (?, ?, ?, ?, ?, ?, ?, ?)", list(entry.values()))
    if own_con:
        con.close()
    return entry
