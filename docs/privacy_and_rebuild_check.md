# Privacy and rebuild check

Team No 5. Run on 1 January 2027 by Daniel Fakih.

## 1. No personal data outside the raw files

The requirements document lists the personal fields as the resident's name (`RESIDENT`) and mobile number (`MOBILE`). Business rule 9: residents are never shown by name or mobile number.

**How the pipeline keeps them out.** `pipeline/load.py` drops `RESIDENT` and `MOBILE` the moment a file is read (`read_raw`), before any check or table. The test `test_personal_data_is_dropped` checks this on every pull request. The raw files stay in `data/raw/`, which `.gitignore` keeps out of the repository.

**What was searched, and the result:**

| Searched | How | Result |
|---|---|---|
| All 10 DuckDB tables | Column names containing resident, mobile, phone, name, address or email; every text value compared with the 81 resident names and checked for 10-digit mobile numbers | 0 hits |
| All Parquet files (`data/processed/`, `dashboard/data/`) | Same checks | 0 hits |
| Every text file in the repository (code, SQL, docs, report, `figures.json`) | Resident names and mobile number patterns | 0 real hits. The only match was a made-up test value (`9000000000`), now changed to `0000000000` |
| The whole GitHub history | File names (no CSV, ZIP, AEFS or DuckDB file was ever committed) and mobile number patterns | Only the same made-up test value |
| Dashboard (https://civicpulse-team5.onrender.com) | Reads only `dashboard/data/`, checked above; the breached-request list shows request number and flat | No names or mobiles |

**Note on flats.** Tower and flat (for example `T8-804`) appear in the breached-request list, because R21 asks for breaches "by request number and flat; no names". No street address exists in the data.

Result: **no name or mobile number appears anywhere outside the raw files** (acceptance point 7).

## 2. The pipeline rebuilds with one command

Steps:

1. Deleted `data/processed/civicpulse.duckdb` and every Parquet file in `data/processed/`.
2. Ran the one command:

```
python -m pipeline.run
```

Result: finished without errors (exit code 0) in about 4 seconds. It rebuilt all 10 tables: `fact_request`, `rejected_rows`, `run_log`, `dim_site`, `dim_category`, `dim_calendar`, `request_measures`, `daily_site_category`, `site_statement` and `site_month`, plus the Parquet copies and the dashboard data.

| Check after the rebuild | Result |
|---|---|
| Rows read = loaded + set aside | 31,722 = 25,422 + 6,300 |
| `python -m pipeline.review` (the three review figures) | PASS, PASS, PASS |
| `python -m pytest` | all tests pass |

Result: **deleting the database and running one command rebuilds every table without errors** (acceptance point 8).
