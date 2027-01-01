"""Build the warehouse tables after all months are loaded.

Order:
  1. dim_site       from the targets file         (sql/01_dim_site.sql)
  2. dim_category   from pipeline/rules.py        (sql/02_dim_category.sql)
  3. dim_calendar   one row per day               (sql/03_dim_calendar.sql)
  4. request_measures  fact_request + measures    (pipeline/measures.py)
  5. daily_site_category  the daily table         (sql/04_daily_site_category.sql)
  6. site_statement, site_month                   (sql/05_site_statement.sql)
  7. Parquet copies in data/processed/ and the dashboard extract in dashboard/data/
"""

import glob
import os

import duckdb
import pandas as pd

from pipeline import measures, rules
from pipeline.load import DB_PATH, TARGETS_FILE

SQL_DIR = os.path.join(os.path.dirname(__file__), "sql")
PROCESSED_DIR = os.path.join("data", "processed")
DASHBOARD_DIR = os.path.join("dashboard", "data")
CONFIRMED_P1 = {"LIFT", "POWER FAILURE"}


def run_sql(con, name):
    with open(os.path.join(SQL_DIR, name)) as f:
        con.execute(f.read())


def build(con=None):
    own = con is None
    if own:
        con = duckdb.connect(DB_PATH)

    targets_raw = pd.read_csv(TARGETS_FILE, dtype=str)
    con.register("targets_raw", targets_raw)
    run_sql(con, "01_dim_site.sql")

    category_raw = pd.DataFrame(
        [(c, p, c in CONFIRMED_P1 or c == "SEEPAGE") for c, p in rules.CATEGORY_PRIORITY.items()],
        columns=["category", "priority", "confirmed"])
    con.register("category_raw", category_raw)
    run_sql(con, "02_dim_category.sql")
    run_sql(con, "03_dim_calendar.sql")

    facts = con.execute("SELECT * FROM fact_request").df()
    sites = con.execute("SELECT * FROM dim_site").df()
    request_measures = measures.compute(facts, sites)
    con.register("rm_df", request_measures)
    con.execute("CREATE OR REPLACE TABLE request_measures AS SELECT * FROM rm_df")

    run_sql(con, "04_daily_site_category.sql")
    run_sql(con, "05_site_statement.sql")

    os.makedirs(PROCESSED_DIR, exist_ok=True)
    os.makedirs(DASHBOARD_DIR, exist_ok=True)
    tables = ["dim_site", "dim_category", "dim_calendar", "request_measures",
              "daily_site_category", "site_statement", "site_month"]
    for t in tables:
        con.execute(f"COPY {t} TO '{os.path.join(PROCESSED_DIR, t + '.parquet')}' (FORMAT PARQUET)")

    # The dashboard extract: no resident names or mobiles exist in these tables.
    for old in glob.glob(os.path.join(DASHBOARD_DIR, "*.parquet")):
        os.remove(old)
    con.execute(f"""COPY (SELECT req_no, month, raised_at, completed_at, site, category, priority,
                          status, source, flat, shift_end_flag, on_hold_now, allowed_hours,
                          clock_hours, contract_hours, due_at, within_time, breached, breach_type
                          FROM request_measures)
                    TO '{os.path.join(DASHBOARD_DIR, 'requests.parquet')}' (FORMAT PARQUET)""")
    for t in ["daily_site_category", "site_statement", "site_month", "dim_site", "dim_category"]:
        con.execute(f"COPY {t} TO '{os.path.join(DASHBOARD_DIR, t + '.parquet')}' (FORMAT PARQUET)")

    if own:
        con.close()
    return tables
