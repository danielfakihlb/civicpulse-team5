-- Review figure 1: requests raised in April 2026, all sites.
-- Dashboard: Overview, Date raised 01 Apr 2026 to 30 Apr 2026, card "Requests".
-- Expected: 2161
SELECT count(*) AS requests
FROM request_measures
WHERE month = '2026-04';
