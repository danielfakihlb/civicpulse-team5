"""Checks for the measures in pipeline/measures.py, with small made-up requests."""

from datetime import datetime

import pandas as pd

from pipeline import measures

SITES = pd.DataFrame([
    # site, P1/P2/P3 hours, basis, P1/P2/P3 rate, monthly cap
    ("CLOCK SITE", 2, 8, 48, "CLOCK", 5000, 500, 100, 6000),
    ("WORK SITE", 2, 12, 72, "WORKING", 3000, 300, 100, 45000),
    ("UNALLOCATED", None, None, None, None, None, None, None, None),
], columns=["site", "p1_hours", "p2_hours", "p3_hours", "hours_basis",
            "p1_rate", "p2_rate", "p3_rate", "monthly_cap"])


def req(req_no, site, priority, raised, completed=None, month="2026-04"):
    return {"req_no": req_no, "site": site, "priority": priority, "month": month,
            "raised_at": pd.Timestamp(raised),
            "completed_at": pd.Timestamp(completed) if completed else pd.NaT}


def run(rows):
    return measures.compute(pd.DataFrame(rows), SITES).set_index("req_no")


def test_working_hours_skip_nights_and_sunday():
    # Saturday 5 pm to Monday 10 am: 1 h Saturday + 0 Sunday + 1 h Monday
    assert measures.working_hours_between(datetime(2026, 4, 4, 17), datetime(2026, 4, 6, 10)) == 2.0


def test_add_working_hours_moves_past_closing_time():
    # Raised Friday 4 pm with 12 working hours: 2 h Friday, 9 h Saturday, 1 h Monday -> Monday 10 am
    assert measures.add_working_hours(datetime(2026, 4, 3, 16), 12) == datetime(2026, 4, 6, 10)


def test_clock_site_within_and_late():
    r = run([req("A", "CLOCK SITE", "P2", "2026-04-10 10:00", "2026-04-10 17:00"),    # 7 h of 8
             req("B", "CLOCK SITE", "P2", "2026-04-10 10:00", "2026-04-10 19:00")])   # 9 h of 8
    assert bool(r.loc["A", "within_time"]) and not bool(r.loc["A", "breached"])
    assert bool(r.loc["B", "breached"]) and r.loc["B", "breach_type"] == "completed late"


def test_working_site_counts_working_hours_for_p2_but_not_p1():
    # Friday 4 pm to Monday 9:30 am: 60 clock hours, but only 2 + 9 + 0.5 = 11.5 working hours
    r = run([req("C", "WORK SITE", "P2", "2026-04-03 16:00", "2026-04-06 09:30"),
             req("D", "WORK SITE", "P1", "2026-04-03 16:00", "2026-04-03 19:00")])
    assert r.loc["C", "contract_hours"] == 11.5 and bool(r.loc["C", "within_time"])
    assert r.loc["C", "clock_hours"] == 65.5
    assert r.loc["D", "contract_hours"] == 3.0 and bool(r.loc["D", "breached"])   # P1 runs all hours


def test_open_request_breaches_only_if_time_ran_out_in_its_month():
    r = run([req("E", "CLOCK SITE", "P3", "2026-04-10 10:00"),     # due 12 Apr: breach
             req("F", "CLOCK SITE", "P3", "2026-04-30 20:00")])    # due 2 May: not yet
    assert bool(r.loc["E", "breached"]) and r.loc["E", "breach_type"] == "open past time"
    assert not bool(r.loc["F", "breached"])


def test_unallocated_has_no_contract_and_no_breach():
    r = run([req("G", "UNALLOCATED", "P2", "2026-04-10 10:00", "2026-04-20 10:00")])
    assert not bool(r.loc["G", "breached"]) and not bool(r.loc["G", "within_time"])


# ---- The five measures against a hand-made set with known answers ------------------------
import duckdb  # noqa: E402

HAND_MADE = pd.DataFrame({
    "req_no":       ["H1", "H2", "H3", "H4", "H5", "H6"],
    "site":         ["CLOCK SITE"] * 5 + ["UNALLOCATED"],
    "month":        ["2026-04"] * 6,
    "priority":     ["P2", "P2", "P1", "P2", "P3", "P2"],
    "clock_hours":  [2.0, 4.0, 6.0, 10.0, None, 1.0],
    "completed_at": pd.to_datetime(["2026-04-01"] * 4 + [None] + ["2026-04-01"]),
    "within_time":  [True, True, False, False, False, False],
    "breached":     [False, False, True, True, True, False],
    "on_hold_now":  [False, False, False, False, True, False],
})


def measured():
    con = duckdb.connect()
    con.register("hand_made", HAND_MADE)
    df, _ = measures.summary(con, "hand_made", extra=True)
    return df.iloc[0]


def test_volume():
    assert measured().volume == 6


def test_median_hours():
    # completed: 1, 2, 4, 6, 10 -> median 4
    assert measured().median_hours == 4.0


def test_p90_hours():
    # 90th percentile of 1, 2, 4, 6, 10 (linear) = 6 + 0.6 * (10 - 6) = 8.4
    assert measured().p90_hours == 8.4


def test_open_backlog():
    assert measured().open_backlog == 1


def test_within_time_pct():
    # 2 within time out of 5 requests at sites with a contract -> 40.0 %
    assert measured().within_time_pct == 40.0


def test_penalty_exposure_applies_the_cap():
    con = duckdb.connect()
    rows = HAND_MADE.copy()
    con.register("hand_made", rows)
    con.register("dim_site", SITES)
    df, _ = measures.penalty_exposure(con, "hand_made")
    # breaches: P1 x 5000 + P2 x 500 + P3 x 100 = 5600, under the 6000 cap
    assert df.iloc[0].exposure_before_cap == 5600 and df.iloc[0].exposure == 5600
    rows.loc[rows.req_no == "H1", "breached"] = True          # one more P2 breach: 6100
    con.register("hand_made", rows)
    df, _ = measures.penalty_exposure(con, "hand_made")
    assert df.iloc[0].exposure_before_cap == 6100 and df.iloc[0].exposure == 6000
