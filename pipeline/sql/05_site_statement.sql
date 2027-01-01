-- site_statement: the monthly site statement (R22), in the client's layout.
-- One row per site, month and priority: requests, completed within time, breaches,
-- penalty rate and exposure before the cap.
-- A request belongs to the month it was raised (business rule 1), so a month's
-- statement uses only that month's requests and does not change when later months
-- are loaded (R23). UNALLOCATED has no contract, so it is not in the statement.

CREATE OR REPLACE TABLE site_statement AS
SELECT
    r.site,
    r.month,
    r.priority,
    count(*)                                              AS requests,
    count(*) FILTER (WHERE r.within_time)                 AS within_time,
    count(*) FILTER (WHERE r.breached)                    AS breaches,
    count(*) FILTER (WHERE r.breached AND NOT r.on_hold_now)    AS breaches_excl_on_hold,
    count(*) FILTER (WHERE r.breached AND NOT r.shift_end_flag) AS breaches_excl_shift_end,
    CASE r.priority WHEN 'P1' THEN s.p1_rate WHEN 'P2' THEN s.p2_rate ELSE s.p3_rate END AS rate,
    count(*) FILTER (WHERE r.breached)
      * CASE r.priority WHEN 'P1' THEN s.p1_rate WHEN 'P2' THEN s.p2_rate ELSE s.p3_rate END AS exposure,
    -- Change request 1 (restated statement): the same, leaving out requests that ended on hold.
    count(*) FILTER (WHERE r.breached AND NOT r.on_hold_now)
      * CASE r.priority WHEN 'P1' THEN s.p1_rate WHEN 'P2' THEN s.p2_rate ELSE s.p3_rate END AS exposure_excl_on_hold
FROM request_measures r
JOIN dim_site s USING (site)
WHERE r.site <> 'UNALLOCATED'
GROUP BY r.site, r.month, r.priority, s.p1_rate, s.p2_rate, s.p3_rate
ORDER BY r.site, r.month, r.priority;

-- site_month: one row per site and month, with the monthly cap applied (R20).
CREATE OR REPLACE TABLE site_month AS
SELECT
    st.site,
    st.month,
    sum(st.requests)                 AS requests,
    sum(st.within_time)              AS within_time,
    round(100.0 * sum(st.within_time) / sum(st.requests), 1) AS within_time_pct,
    sum(st.breaches)                 AS breaches,
    sum(st.exposure)                 AS exposure_before_cap,
    s.monthly_cap,
    least(sum(st.exposure), s.monthly_cap) AS exposure,
    -- Change request 1: restated, leaving out requests that ended on hold, cap applied.
    sum(st.breaches_excl_on_hold)    AS breaches_excl_on_hold,
    sum(st.exposure_excl_on_hold)    AS exposure_excl_on_hold_before_cap,
    least(sum(st.exposure_excl_on_hold), s.monthly_cap) AS exposure_excl_on_hold
FROM site_statement st
JOIN dim_site s USING (site)
GROUP BY st.site, st.month, s.monthly_cap
ORDER BY st.site, st.month;
