# Full load check: all twelve months, any order, no duplicates

Run on 17 December 2026 with the client's twelve monthly files.

## How to run

```
python -m pipeline.run            # all twelve months, oldest first
python -m pipeline.run --reverse  # all twelve months, newest first
python -m pytest tests/test_full_load.py -v -s
```

A full run starts from an empty database, so the run log shows each month exactly once. Loading a single month with `--month` replaces that month only.

## Results

| Check | Forward order | Reverse order |
|---|---:|---:|
| Months in `fact_request` | 12 | 12 |
| Rows loaded | 25,422 | 25,422 |
| Rows set aside | 6,300 | 6,300 |
| Rows in `run_log` (one per month) | 12 | 12 |
| Duplicate check rows | 0 | 0 |

Rows loaded per month are the same in both orders:

| Month | Rows loaded |
|---|---:|
| 2025-11 | 1,882 |
| 2025-12 | 1,802 |
| 2026-01 | 1,844 |
| 2026-02 | 1,765 |
| 2026-03 | 1,695 |
| 2026-04 | 2,161 |
| 2026-05 | 2,278 |
| 2026-06 | 1,880 |
| 2026-07 | 3,196 |
| 2026-08 | 3,186 |
| 2026-09 | 1,800 |
| 2026-10 | 1,933 |
| **Total** | **25,422** |

## Duplicate check query

The key column is `req_no`. This returns every request number that appears more than once:

```sql
SELECT req_no, count(*) AS copies
FROM fact_request
GROUP BY req_no
HAVING count(*) > 1;
```

Result: 0 rows. Exact copies and the same request logged from two channels are set aside in `rejected_rows` as `EXACT_DUPLICATE` and `CHANNEL_DUPLICATE` (see `docs/rejects_check.md`).

The test `tests/test_full_load.py` checks all of the above automatically: on three made-up months on every pull request, and on the twelve real files when they are present.
