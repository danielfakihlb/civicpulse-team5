"""Every measure is defined once, here (R10). The dashboard and the statements read the results.

For each request in fact_request this adds:

  clock_hours        hours from raised to completed, counting every hour
  contract_hours     the same, on the site's own terms: at WORKING sites, P2 and P3
                     count only 9 am to 6 pm, Monday to Saturday; P1 always counts
                     every hour (decision 2)
  allowed_hours      hours the site's contract allows for the request's priority
  due_at             when the allowed time runs out
  within_time        completed within the allowed hours
  breached           completed late, or still open when the allowed time ran out before
                     the end of the month it was raised in (decision 7 still pending)

The result is the table request_measures. The SQL files in pipeline/sql build the
daily table and the site statements from it.

The five measures the dashboard and the report show are defined below, once each, in
MEASURES. Nothing else calculates them: the dashboard calls summary() and the
penalty_exposure() function from this module.

  volume            requests raised
  median_hours      median hours to complete (completed requests, every hour counted)
  p90_hours         90th percentile hours to complete
  open_backlog      requests not completed
  within_time_pct   share completed within the time allowed, % to one decimal
                    (requests at sites with a contract)
"""

from datetime import datetime, timedelta

import pandas as pd

DAY_START, DAY_END = 9, 18          # working hours, 9 am to 6 pm
WORKING_WEEKDAYS = set(range(6))    # Monday (0) to Saturday (5); Sunday excluded


def working_hours_between(start, end):
    """Hours between two times that fall inside working hours."""
    if pd.isna(start) or pd.isna(end) or end <= start:
        return 0.0
    total = 0.0
    day = start.replace(hour=0, minute=0, second=0, microsecond=0)
    while day <= end:
        if day.weekday() in WORKING_WEEKDAYS:
            open_t = day.replace(hour=DAY_START)
            close_t = day.replace(hour=DAY_END)
            overlap = (min(end, close_t) - max(start, open_t)).total_seconds()
            if overlap > 0:
                total += overlap / 3600
        day += timedelta(days=1)
    return total


def add_working_hours(start, hours):
    """The time when `hours` working hours have passed after `start`."""
    t = start
    remaining = hours * 3600.0
    while True:
        if t.weekday() in WORKING_WEEKDAYS:
            open_t = t.replace(hour=DAY_START, minute=0, second=0, microsecond=0)
            close_t = t.replace(hour=DAY_END, minute=0, second=0, microsecond=0)
            if t < open_t:
                t = open_t
            if t < close_t:
                available = (close_t - t).total_seconds()
                if remaining <= available:
                    return t + timedelta(seconds=remaining)
                remaining -= available
        t = (t + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)


def month_end(month):
    """'2026-04' -> 2026-05-01 00:00, the moment the month closes."""
    y, m = map(int, month.split("-"))
    return datetime(y + (m == 12), m % 12 + 1, 1)


def compute(requests, sites):
    """Add the measure columns to a fact_request table. `sites` is dim_site."""
    df = requests.merge(sites, on="site", how="left")
    df["allowed_hours"] = [
        {"P1": r.p1_hours, "P2": r.p2_hours, "P3": r.p3_hours}.get(r.priority)
        for r in df.itertuples()
    ]
    df["allowed_hours"] = pd.to_numeric(df["allowed_hours"], errors="coerce").astype(float)
    working = (df["hours_basis"] == "WORKING") & (df["priority"] != "P1")

    df["clock_hours"] = (df["completed_at"] - df["raised_at"]).dt.total_seconds() / 3600

    contract = df["clock_hours"].copy()
    idx = working & df["completed_at"].notna()
    contract[idx] = [working_hours_between(a, b)
                     for a, b in zip(df.loc[idx, "raised_at"], df.loc[idx, "completed_at"])]
    df["contract_hours"] = contract

    due = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    has_terms = df["allowed_hours"].notna()
    clock_terms = has_terms & ~working
    due[clock_terms] = df.loc[clock_terms, "raised_at"] + pd.to_timedelta(
        df.loc[clock_terms, "allowed_hours"].astype(float), unit="h")
    work_terms = has_terms & working
    due[work_terms] = [add_working_hours(a, float(h)) for a, h in
                       zip(df.loc[work_terms, "raised_at"], df.loc[work_terms, "allowed_hours"])]
    df["due_at"] = due

    done = df["completed_at"].notna()
    hours = df["contract_hours"].astype(float)
    df["within_time"] = (has_terms & done & (hours <= df["allowed_hours"])).astype(bool)
    late_done = (has_terms & done & (hours > df["allowed_hours"])).astype(bool)
    closes = df["month"].map(month_end)
    late_open = (has_terms & ~done & (df["due_at"] < closes)).astype(bool)
    df["breached"] = late_done | late_open
    df["breach_type"] = None
    df.loc[late_done, "breach_type"] = "completed late"
    df.loc[late_open, "breach_type"] = "open past time"

    keep = list(requests.columns) + ["allowed_hours", "clock_hours", "contract_hours",
                                     "due_at", "within_time", "breached", "breach_type"]
    return df[keep]


# ---- The five measures, each defined once --------------------------------------------
# Each is a SQL expression over request_measures (or any table with the same columns).
MEASURES = {
    "volume":          "count(*)",
    "median_hours":    "round(median(clock_hours), 1)",
    "p90_hours":       "round(quantile_cont(clock_hours, 0.9), 1)",
    "open_backlog":    "count(*) FILTER (WHERE completed_at IS NULL)",
    "within_time_pct": "round(100.0 * count(*) FILTER (WHERE within_time)"
                       " / nullif(count(*) FILTER (WHERE site <> 'UNALLOCATED'), 0), 1)",
}
EXTRA = {
    "breaches":         "count(*) FILTER (WHERE breached)",
    "breaches_on_hold": "count(*) FILTER (WHERE breached AND on_hold_now)",
}


def summary_sql(table="request_measures", where="TRUE", by=None, extra=False):
    """The SQL that computes the five measures (and breaches if extra), optionally grouped."""
    cols = dict(MEASURES, **(EXTRA if extra else {}))
    select = ",\n       ".join(f"{expr} AS {name}" for name, expr in cols.items())
    group = f"{by},\n       " if by else ""
    sql = f"SELECT {group}{select}\nFROM {table}\nWHERE {where}"
    if by:
        sql += f"\nGROUP BY {by}\nORDER BY {by}"
    return sql


def summary(con, table="request_measures", where="TRUE", params=(), by=None, extra=False):
    """Run the measures on a DuckDB connection. Returns a DataFrame and the SQL used."""
    sql = summary_sql(table, where, by, extra)
    return con.execute(sql, list(params)).df(), sql


def penalty_exposure_sql(table="request_measures", where="TRUE"):
    """Breaches x the site's rate per priority, capped per site and month (R20)."""
    return f"""WITH per_priority AS (
    SELECT r.site, r.month, r.priority, count(*) AS breaches,
           CASE r.priority WHEN 'P1' THEN s.p1_rate WHEN 'P2' THEN s.p2_rate ELSE s.p3_rate END AS rate,
           s.monthly_cap
    FROM {table} r JOIN dim_site s USING (site)
    WHERE r.breached AND r.site <> 'UNALLOCATED' AND {where}
    GROUP BY ALL)
SELECT site, month,
       sum(breaches * rate)                          AS exposure_before_cap,
       max(monthly_cap)                              AS monthly_cap,
       least(sum(breaches * rate), max(monthly_cap)) AS exposure
FROM per_priority GROUP BY site, month ORDER BY site, month"""


def penalty_exposure(con, table="request_measures", where="TRUE", params=()):
    sql = penalty_exposure_sql(table, where)
    return con.execute(sql, list(params)).df(), sql
