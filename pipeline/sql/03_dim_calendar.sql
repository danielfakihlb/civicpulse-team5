-- dim_calendar: one row per day from the first to the last month loaded.
-- is_working_day: Monday to Saturday (decision 2). Public holidays are not yet known.

CREATE OR REPLACE TABLE dim_calendar AS
SELECT
    CAST(d AS DATE)                          AS day,
    strftime(d, '%Y-%m')                     AS month,
    strftime(d, '%a')                        AS weekday,
    date_trunc('week', d)::DATE              AS week_start,
    dayofweek(d) <> 0                        AS is_working_day   -- 0 = Sunday
FROM range(
    (SELECT date_trunc('month', min(raised_at)) FROM fact_request),
    (SELECT date_trunc('month', max(raised_at)) + INTERVAL 1 MONTH FROM fact_request),
    INTERVAL 1 DAY
) AS t(d);
