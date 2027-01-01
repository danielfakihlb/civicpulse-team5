-- dim_category: one row per category with its priority.
-- Priority comes from the category, never from what was typed in the file (decision 3).
-- The rows come from pipeline/rules.py (CATEGORY_PRIORITY), loaded into `category_raw`.
-- LIFT and POWER FAILURE are confirmed P1. The rest are provisional until the client
-- sends the full category-to-priority list.

CREATE OR REPLACE TABLE dim_category AS
SELECT
    category,
    priority,
    CASE priority WHEN 'P1' THEN 'Emergency' WHEN 'P2' THEN 'Urgent' ELSE 'Routine' END AS priority_name,
    confirmed
FROM category_raw
ORDER BY priority, category;
