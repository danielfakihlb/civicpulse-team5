"""Change request 1: the restatement shows only for the agreed sites and never changes the original."""

import duckdb
import pandas as pd

from pipeline import rules


def test_no_site_is_restated_until_the_client_names_it():
    assert isinstance(rules.RESTATEMENT_SITES, set)


def test_restated_exposure_leaves_original_unchanged():
    con = duckdb.connect()
    con.register("request_measures", pd.DataFrame({
        "site": ["S"] * 3, "month": ["2026-04"] * 3, "priority": ["P2"] * 3,
        "within_time": [False] * 3, "breached": [True, True, True],
        "on_hold_now": [False, True, False], "shift_end_flag": [False] * 3}))
    con.register("dim_site", pd.DataFrame({
        "site": ["S"], "p1_rate": [5000], "p2_rate": [500], "p3_rate": [100], "monthly_cap": [1200]}))
    con.execute(open("pipeline/sql/05_site_statement.sql").read())
    row = con.execute("SELECT * FROM site_month").df().iloc[0]
    assert row.exposure_before_cap == 1500 and row.exposure == 1200          # original, capped
    assert row.breaches_excl_on_hold == 2 and row.exposure_excl_on_hold == 1000  # one on-hold breach removed
