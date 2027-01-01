"""CivicPulse dashboard for Aravali Estates (R25 to R28).

Run it:
    streamlit run dashboard/app.py

It reads the files in dashboard/data/, which `python -m pipeline.run` writes.
Every figure comes from a SQL query on those files; open "Show the query" under
a section to see it (R28).
"""

import os
import sys

import duckdb
import pandas as pd
import streamlit as st

# ---- Settings that are easy to change --------------------------------------
TOP_SITES = 14            # how many sites the ranked table shows
DEFAULT_MONTH = "2026-10" # month shown first in the statement tab
# -----------------------------------------------------------------------------

DATA = os.path.join(os.path.dirname(__file__), "data")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import measures, rules  # noqa: E402  every measure comes from this one module (R10)
st.set_page_config(page_title="CivicPulse · Aravali Estates", layout="wide")
st.markdown("""<style>
    html, body, [class*="css"] { font-size: 18px; }
    div[data-testid="stMetricValue"] { font-size: 2.4rem; }
    div[data-testid="stMetricLabel"] p { font-size: 1.05rem; }
</style>""", unsafe_allow_html=True)


@st.cache_resource
def db():
    con = duckdb.connect()
    for name in ["requests", "daily_site_category", "site_statement", "site_month",
                 "dim_site", "dim_category"]:
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM "
                    f"read_parquet('{os.path.join(DATA, name + '.parquet')}')")
    return con


@st.cache_data
def q(sql, params=()):
    return db().execute(sql, list(params)).df()


@st.cache_data
def m_summary(where, params, by=None, extra=False, table="requests"):
    return measures.summary(db(), table, where, params, by, extra)


@st.cache_data
def m_exposure(where, params):
    return measures.penalty_exposure(db(), "requests", where, params)


def rupees(x):
    return f"₹{int(round(x or 0)):,}"


def show_query(sql, params):
    with st.expander("Show the query"):
        text = sql
        for p in params:
            text = text.replace("?", f"'{p}'" if isinstance(p, str) else str(p), 1)
        st.code(text.strip(), language="sql")


# ---- Filters (R25) -------------------------------------------------------------
bounds = q("SELECT min(raised_at)::DATE AS lo, max(raised_at)::DATE AS hi FROM requests").iloc[0]
all_sites = q("SELECT DISTINCT site FROM requests ORDER BY site")["site"].tolist()
all_cats = q("SELECT DISTINCT category FROM requests ORDER BY category")["category"].tolist()

# Finance opens the plain link and sees every site. A site manager gets a link ending in
# ?site=<SITE NAME> (for example ?site=PALM%20COURT), which locks the whole dashboard to that site.
locked = st.query_params.get("site", "").strip().upper()
if locked and locked not in all_sites:
    st.error(f"Unknown site in the link: {locked}")
    st.stop()

st.sidebar.title("Filters")
dates = st.sidebar.date_input("Date raised", (bounds.lo, bounds.hi),
                              min_value=bounds.lo, max_value=bounds.hi)
start, end = (dates if isinstance(dates, tuple) and len(dates) == 2 else (bounds.lo, bounds.hi))
if locked:
    sites = [locked]
    st.sidebar.markdown(f"**Site:** {locked.title()}  \n_Site manager view: this link shows one site only._")
else:
    sites = st.sidebar.multiselect("Site", all_sites, placeholder="All sites")
cats = st.sidebar.multiselect("Category", all_cats, placeholder="All categories")
prios = st.sidebar.multiselect("Priority", ["P1", "P2", "P3"], placeholder="All priorities")
st.sidebar.caption("Priority comes from the category. Amenity bookings, visitor passes "
                   "and TEST rows are not requests and are never counted.")

where = ["raised_at::DATE BETWEEN ? AND ?"]
params = [str(start), str(end)]
for col, chosen in (("site", sites), ("category", cats), ("priority", prios)):
    if chosen:
        where.append(f"{col} IN ({', '.join('?' * len(chosen))})")
        params += chosen
W = " AND ".join(where)

st.title("Service requests: Aravali Estates")
st.caption(f"Requests raised {start:%d %b %Y} to {end:%d %b %Y}"
           + (f" · {', '.join(sites)}" if sites else " · all sites")
           + (f" · {', '.join(cats)}" if cats else "")
           + (f" · {', '.join(prios)}" if prios else ""))

tab_overview, tab_statement, tab_week, tab_breaches = st.tabs(
    ["Overview", "Monthly site statement", "Weekly position", "Breached requests"])

# ---- Overview -----------------------------------------------------------------
with tab_overview:
    kdf, kpi_sql = m_summary(W, tuple(params))
    k = kdf.iloc[0]
    exposure, exposure_sql = m_exposure(W.replace("raised_at", "r.raised_at"), tuple(params))

    c = st.columns(3)
    c[0].metric("Requests", f"{int(k.volume):,}")
    c[1].metric("Within contract time", f"{(k.within_time_pct or 0):.1f}%")
    c[2].metric("Penalty exposure (capped)", rupees(exposure["exposure"].sum()),
                help=f"Before caps: {rupees(exposure['exposure_before_cap'].sum())}")
    c = st.columns(3)
    c[0].metric("Still open", f"{int(k.open_backlog):,}")
    c[1].metric("Median hours to complete", f"{(k.median_hours or 0):.1f}")
    c[2].metric("90th percentile hours", f"{(k.p90_hours or 0):.1f}")
    st.caption(f"Penalty exposure before caps: {rupees(exposure['exposure_before_cap'].sum())}. "
               "The cap applies to each site's own monthly total.")
    st.caption("Hours to complete count every hour from raised to completed. Within contract time "
               "uses each site's own terms. Exposure is breaches × the site's rate, capped per site "
               "and month. Unallocated requests have no contract and carry no penalty.")
    show_query(kpi_sql + ";\n\n-- penalty exposure:\n" + exposure_sql, params + params)

    st.subheader("Sites ranked by penalty exposure")
    ranked, rank_sql = m_summary(W + " AND site <> 'UNALLOCATED'", tuple(params), by="site", extra=True)
    ranked = ranked.merge(exposure.groupby("site", as_index=False)[["exposure_before_cap", "exposure"]].sum(),
                          on="site", how="left")
    ranked["exposure_before_cap"] = ranked["exposure_before_cap"].fillna(0).astype(int)
    ranked["exposure"] = ranked["exposure"].fillna(0).astype(int)
    ranked = ranked.sort_values("exposure", ascending=False).head(TOP_SITES)
    ranked.insert(0, "rank", range(1, len(ranked) + 1))
    ranked = ranked[["rank", "site", "volume", "within_time_pct", "breaches", "breaches_on_hold",
                     "median_hours", "exposure_before_cap", "exposure"]]
    st.dataframe(
        ranked.rename(columns={"site": "Site", "rank": "#", "volume": "Requests",
                               "within_time_pct": "Within time %", "breaches": "Breaches",
                               "breaches_on_hold": "of which on hold", "median_hours": "Median hours",
                               "exposure_before_cap": "Exposure before cap (₹)",
                               "exposure": "Exposure (₹, capped)"}),
        hide_index=True, width="stretch",
        column_config={"Exposure (₹, capped)": st.column_config.NumberColumn(format="localized"),
                       "Exposure before cap (₹)": st.column_config.NumberColumn(format="localized")})
    unalloc = q(f"SELECT count(*) AS n FROM requests WHERE {W} AND site = 'UNALLOCATED'", params).n[0]
    st.caption(f"Unallocated requests in this view: {unalloc:,} (no site, so no contract terms).")
    show_query(rank_sql, params)

    left, right = st.columns(2)
    with left:
        st.subheader("Daily trend")
        trend, trend_sql = m_summary(W, tuple(params), by="day", extra=True,
                                     table="(SELECT *, raised_at::DATE AS day FROM requests)")
        trend = trend.set_index("day")[["volume", "breaches"]].rename(
            columns={"volume": "raised", "breaches": "breached"}).astype(float)
        trend = trend.rolling(7, min_periods=1).mean().round(1)
        st.line_chart(trend, y=["raised", "breached"], color=["#2563eb", "#dc2626"], height=320)
        st.caption("Requests raised and breached per day, 7-day average.")
        show_query(trend_sql, params)
    with right:
        st.subheader("Backlog trend")
        bw = ["day BETWEEN ? AND ?"]
        bp = [str(start), str(end)]
        for col, chosen in (("site", sites), ("category", cats)):
            if chosen:
                bw.append(f"{col} IN ({', '.join('?' * len(chosen))})")
                bp += chosen
        if prios:
            bw.append(f"category IN (SELECT category FROM dim_category WHERE priority IN "
                      f"({', '.join('?' * len(prios))}))")
            bp += prios
        backlog_sql = f"""
            SELECT d.day, c.priority, sum(d.open_end_of_day) AS open_requests
            FROM daily_site_category d JOIN dim_category c USING (category)
            WHERE {' AND '.join('d.' + x if x.startswith(('day', 'site', 'category')) else x for x in bw)}
            GROUP BY d.day, c.priority ORDER BY d.day"""
        backlog = q(backlog_sql, bp).pivot(index="day", columns="priority", values="open_requests").fillna(0)
        st.area_chart(backlog, color=["#dc2626", "#f59e0b", "#94a3b8"][:len(backlog.columns)], height=320)
        st.caption("Requests still open at the end of each day, by priority (P1 red, P2 amber, P3 grey).")
        show_query(backlog_sql, bp)

# ---- Monthly site statement (R22, client layout) ------------------------------------
with tab_statement:
    months = q("SELECT DISTINCT month FROM site_month ORDER BY month")["month"].tolist()
    contract_sites = [locked] if locked else [s for s in all_sites if s != "UNALLOCATED"]
    a, b = st.columns(2)
    s_site = a.selectbox("Site", contract_sites,
                         index=contract_sites.index(sites[0]) if sites and sites[0] in contract_sites else 0)
    s_month = b.selectbox("Month", months, index=months.index(DEFAULT_MONTH) if DEFAULT_MONTH in months else 0)

    stmt_sql = """
        SELECT CASE priority WHEN 'P1' THEN 'P1 Emergency' WHEN 'P2' THEN 'P2 Urgent' ELSE 'P3 Routine' END AS Priority,
               requests AS Requests, within_time AS "Within time", breaches AS Breaches,
               rate AS "Rate (₹)", exposure AS "Exposure (₹)"
        FROM site_statement WHERE site = ? AND month = ? ORDER BY priority"""
    stmt = q(stmt_sql, (s_site, s_month))
    tot = q("SELECT * FROM site_month WHERE site = ? AND month = ?", (s_site, s_month))
    st.subheader(f"Monthly site statement: {s_site.title()}, {pd.Timestamp(s_month + '-01'):%B %Y}")
    st.dataframe(stmt, hide_index=True, width="stretch")
    if len(tot):
        t = tot.iloc[0]
        x = st.columns(4)
        x[0].metric("Exposure before cap", rupees(t.exposure_before_cap))
        x[1].metric("Monthly cap", rupees(t.monthly_cap))
        x[2].metric("Exposure with cap", rupees(t.exposure))
        x[3].metric("Within time", f"{t.within_time_pct:.1f}%")
    restate_sql = """
        SELECT CASE priority WHEN 'P1' THEN 'P1 Emergency' WHEN 'P2' THEN 'P2 Urgent' ELSE 'P3 Routine' END AS Priority,
               breaches                                  AS "Breaches (original)",
               breaches - breaches_excl_on_hold          AS "Removed: ended on hold",
               breaches_excl_on_hold                     AS "Breaches (restated)",
               rate                                      AS "Rate (₹)",
               exposure - exposure_excl_on_hold          AS "Removed (₹)",
               exposure_excl_on_hold                     AS "Restated exposure (₹)"
        FROM site_statement WHERE site = ? AND month = ? ORDER BY priority"""
    if len(tot) and s_site not in rules.RESTATEMENT_SITES:
        st.caption("No restatement is agreed for this site. The statement above is the deduction basis.")
    if len(tot) and s_site in rules.RESTATEMENT_SITES:
        st.divider()
        st.subheader("Restatement: time waiting for the resident excluded")
        st.warning("RESTATEMENT ONLY (change request 1). This does not replace the original statement "
                   "above, which remains the deduction basis.")
        st.dataframe(q(restate_sql, (s_site, s_month)), hide_index=True, width="stretch")
        r = st.columns(4)
        r[0].metric("Original exposure with cap", rupees(t.exposure))
        r[1].metric("Removed: requests that ended on hold",
                    f"{int(t.breaches - t.breaches_excl_on_hold):,} breaches")
        r[2].metric("Restated before cap", rupees(t.exposure_excl_on_hold_before_cap))
        r[3].metric("Restated with cap", rupees(t.exposure_excl_on_hold))
        st.caption("Only requests whose current status is ON HOLD can be removed: the files keep no "
                   "hold history, so requests held earlier and later completed are still counted. "
                   "From January, recorded hold start and end times will replace this.")
        show_query(restate_sql, (s_site, s_month))
        st.divider()
    hold = q("SELECT sum(breaches) b, sum(breaches_excl_on_hold) h, sum(breaches_excl_shift_end) s "
             "FROM site_statement WHERE site = ? AND month = ?", (s_site, s_month)).iloc[0]
    st.caption(f"Breaches: {int(hold.b or 0)} in all · {int(hold.h or 0)} without requests on hold now · "
               f"{int(hold.s or 0)} without completions logged at shift end (5:45–6:15 pm). "
               "Response time for emergencies is not recorded in the files, so P1 is measured on completion. "
               "Still-open requests count as breaches when their time ran out before the month ended.")
    show_query(stmt_sql, (s_site, s_month))

# ---- Weekly request position (client layout) ------------------------------------------
with tab_week:
    weeks = q("SELECT DISTINCT date_trunc('week', raised_at)::DATE AS w FROM requests ORDER BY w")["w"]
    wk = st.selectbox("Week starting (Monday)", list(weeks)[::-1], format_func=lambda d: f"{d:%d %b %Y}")
    week_sql = """
        WITH w AS (SELECT ?::TIMESTAMP AS ws, ?::TIMESTAMP + INTERVAL 7 DAY AS we)
        SELECT site AS Site,
               count(*) FILTER (WHERE raised_at < ws AND (completed_at IS NULL OR completed_at >= ws)) AS "Brought fwd",
               count(*) FILTER (WHERE raised_at >= ws AND raised_at < we)                        AS Raised,
               count(*) FILTER (WHERE completed_at >= ws AND completed_at < we)                  AS Completed,
               count(*) FILTER (WHERE raised_at < we AND (completed_at IS NULL OR completed_at >= we)) AS Pending,
               count(*) FILTER (WHERE raised_at < we AND (completed_at IS NULL OR completed_at >= we)
                                AND due_at < we)                                                  AS "Beyond time"
        FROM requests, w
        WHERE ? = '' OR site = ?
        GROUP BY site ORDER BY site"""
    st.subheader(f"Weekly request position: week ending {wk + pd.Timedelta(days=6):%d %b %Y}")
    st.dataframe(q(week_sql, (str(wk), str(wk), locked, locked)), hide_index=True, width="stretch", height=600)
    st.caption("Emergencies of the week are in the Breached requests tab (filter Priority = P1).")
    show_query(week_sql, (str(wk), str(wk), locked, locked))

# ---- Breached requests (R21: by request number and flat, no names) ------------------------
with tab_breaches:
    list_sql = f"""
        SELECT req_no AS "Request", site AS Site, flat AS Flat, category AS Category, priority AS Priority,
               raised_at AS Raised, completed_at AS Completed, due_at AS "Due by",
               round(contract_hours, 1) AS "Hours (contract)", allowed_hours AS "Allowed",
               breach_type AS "Breach", status AS Status,
               CASE WHEN shift_end_flag THEN 'Yes' ELSE '' END AS "Completed 5:45–6:15 pm"
        FROM requests WHERE {W} AND breached
        ORDER BY site, raised_at"""
    lst = q(list_sql, params)
    st.subheader(f"Breached requests: {len(lst):,}")
    st.dataframe(lst, hide_index=True, width="stretch", height=600)
    st.download_button("Download as CSV", lst.to_csv(index=False), "breached_requests.csv")
    fl = int((lst["Completed 5:45–6:15 pm"] == "Yes").sum())
    st.caption(f"{fl:,} of these breaches were completed between 5:45 and 6:15 pm, when completions "
               "are often logged at shift end. P1 (emergency) is measured on completion time only: "
               "response time is not recorded. Residents are never shown by name or mobile number.")
    show_query(list_sql, params)
