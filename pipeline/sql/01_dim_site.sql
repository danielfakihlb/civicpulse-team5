-- dim_site: one row per site, with its contract terms from the targets file.
-- Source: data/raw/AEFS_requests_targets.csv (read into the table `targets_raw` by the pipeline).
-- HOURS_BASIS is CLOCK (every hour counts) or WORKING (9 am to 6 pm, Monday to Saturday, for P2 and P3).
-- UNALLOCATED is added with no terms: requests with no site get no penalty (decision 8).

CREATE OR REPLACE TABLE dim_site AS
SELECT
    upper(trim(SITE))               AS site,
    CAST(P1_HRS AS INTEGER)         AS p1_hours,
    CAST(P2_HRS AS INTEGER)         AS p2_hours,
    CAST(P3_HRS AS INTEGER)         AS p3_hours,
    upper(trim(HOURS_BASIS))        AS hours_basis,
    CAST(P1_RATE AS INTEGER)        AS p1_rate,
    CAST(P2_RATE AS INTEGER)        AS p2_rate,
    CAST(P3_RATE AS INTEGER)        AS p3_rate,
    CAST(MONTHLY_CAP_RS AS INTEGER) AS monthly_cap
FROM targets_raw
UNION ALL
SELECT 'UNALLOCATED', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL;
