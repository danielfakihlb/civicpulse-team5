# Rejects table check

How rows that fail a check are kept, and proof that none are lost. Run on 17 December 2026 against all twelve monthly files.

## The table

`rejected_rows` in `data/processed/civicpulse.duckdb`:

| Column | Meaning |
|---|---|
| source_file | The raw file the row came from |
| source_row | Line number in that file (line 1 is the header) |
| month | Month of the file |
| req_no | Request number as written |
| reason_code | Why it was set aside (see `docs/design.md`, section 4) |
| reason_detail | The value that failed |

Rows are never dropped and never silently corrected. A failing row keeps the first reason it fails. Resident names and mobile numbers are not in this table.

## Looking up a known bad row

```sql
SELECT req_no, source_file, source_row, reason_code, reason_detail
FROM rejected_rows
WHERE req_no = 'AE103608';
```

| req_no | source_file | source_row | reason_code | reason_detail |
|---|---|---|---|---|
| AE103608 | AEFS_requests_2025_11.csv | 259 | CLOSED_BEFORE_OPENED | completed 21-11-2025 12:33 before raised 22-11-2025 07:33 |

One example of each reason found in the data:

| req_no | source_file | source_row | reason_code | reason_detail |
|---|---|---|---|---|
| AE102643 | AEFS_requests_2025_11.csv | 268 | TEST_ROW | category is TEST |
| AE102451 | AEFS_requests_2025_11.csv | 4 | OUT_OF_SCOPE | category VISITOR PASS |
| AE103129 | AEFS_requests_2025_11.csv | 403 | EXACT_DUPLICATE | same values as an earlier row |
| AE101078 | AEFS_requests_2025_11.csv | 280 | CHANNEL_DUPLICATE | request number already loaded from another channel |
| AE103608 | AEFS_requests_2025_11.csv | 259 | CLOSED_BEFORE_OPENED | completed before raised |

The other reason codes (BAD_RAISED_DATE, BAD_COMPLETED_DATE, UNKNOWN_CATEGORY, UNKNOWN_SITE, STATUS_DATE_MISMATCH, WRONG_MONTH_FILE) did not occur in these files after the agreed corrections. Each one has its own automatic test in `tests/test_pipeline.py`, using a small made-up row with that error, so we know it works.

## Counts add up

```sql
SELECT r.source_file, r.rows_read,
       (SELECT count(*) FROM fact_request f  WHERE f.source_file = r.source_file) AS loaded,
       (SELECT count(*) FROM rejected_rows j WHERE j.source_file = r.source_file) AS set_aside
FROM run_log r;
```

For every one of the twelve files, rows read = loaded + set aside. In total: 31,722 = 25,422 + 6,300. Full table in `docs/run_log.md`.

Every row in `rejected_rows` has a reason code and a source file (0 rows missing either).
