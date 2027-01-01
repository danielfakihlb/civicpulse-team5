# CivicPulse Phase 1: Data Foundation and Service Analytics

Team No 5, Data Science & Analytics, LogicVeda internship (Month 1).
Client (simulated): Aravali Estates Facility Services Private Limited, Gurugram.

## What this project does

Aravali Estates maintains 14 residential societies. Each society's contract sets a time limit for each priority of repair request and a penalty when the limit is missed. The company has no figures of its own to check the penalties the associations deduct.

This repository turns twelve months of the client's request files (November 2025 to October 2026) into:

1. clean, checked data, with every rejected row kept and given a reason code;
2. measures per site: volume, time to complete, share completed within the contract time, open backlog;
3. a monthly statement per site showing breaches and penalty exposure, with the monthly cap applied;
4. a dashboard on a web address;
5. a findings report answering the client's question: which sites and categories cause most of the penalty exposure, and how much comes from requests on hold.

## Team roles

| Role | What it covers | Owner | Status |
|---|---|---|---|
| Loader | Reads the twelve monthly files, no duplicates, run log | Not confirmed | Asked in team chat on 8 Dec |
| Checks | Row checks and reason codes | Not confirmed | Asked in team chat on 8 Dec |
| Warehouse | Fact, dimension and daily tables in DuckDB | Not confirmed | Asked in team chat on 8 Dec |
| Measures | On-time share, breaches, penalty exposure | Not confirmed | Asked in team chat on 8 Dec |
| Dashboard | Streamlit dashboard with filters | Daniel Fakih | Confirmed |
| Report | Findings report and answer to the client's question | Daniel Fakih | Confirmed |

Also done by Daniel Fakih: client questions (week 1), repository setup.

## How to run it

You need Python 3.11 or later.

1. Put the client's CSV files in `data/raw/`. They are never committed, because they contain residents' names and phone numbers.
2. Run the whole pipeline with one command:

```
python -m pipeline.run
```

It loads each file into DuckDB (`data/processed/civicpulse.duckdb`), checks every row, and prints rows read, loaded and set aside. Load one month only with:

```
python -m pipeline.run --month 2025-11
```

Tables: `fact_request` (rows that passed every check), `rejected_rows` (rows set aside, with a reason code) and `run_log` (one row per file loaded). Loading a month again replaces it, so it never creates duplicates. The latest full run is in [`docs/run_log.md`](docs/run_log.md).

A full run also builds the warehouse and the measures (`pipeline/warehouse.py`, SQL in `pipeline/sql/`, measures in `pipeline/measures.py`): `dim_site`, `dim_category`, `dim_calendar`, `request_measures`, `daily_site_category`, `site_statement` and `site_month`. It writes Parquet copies to `data/processed/` and the dashboard data to `dashboard/data/`. Measure definitions and the three review figures are in [`docs/measures.md`](docs/measures.md); check the figures with `python -m pipeline.review`.

## Dashboard

```
streamlit run dashboard/app.py
```

Filters for date, site, category and priority; a ranked table of sites; daily and backlog trends; the monthly site statement and the weekly request position in the client's layouts; and the list of breached requests by request number and flat. Every section has a "Show the query" box with the SQL behind it.

With Docker instead:

```
docker build -t civicpulse .
docker run --rm -v "$(pwd)/data:/app/data" -v "$(pwd)/logs:/app/logs" civicpulse
```

Run the automatic checks:

```
python -m pytest
```

## Findings report and change request

- Findings report for management: [`report/findings.md`](report/findings.md). Rebuild its numbers and charts with `python -m report.build_report`.
- Change request 1 (restated statement without time on hold): [`docs/change_request_1.md`](docs/change_request_1.md).
- Privacy and rebuild check: [`docs/privacy_and_rebuild_check.md`](docs/privacy_and_rebuild_check.md).

## Folders

| Folder | Contents |
|---|---|
| `pipeline/` | The pipeline code |
| `tests/` | Automatic checks, run on every pull request |
| `data/raw/` | The client's files (not committed) |
| `dashboard/` | The Streamlit dashboard and its data (no personal data) |
| `docs/` | Decision log, design, measures, checks and change request |
| `report/` | Findings report, charts and the queries behind every number |

## Stack

Python 3.11+, DuckDB over Parquet, pandas, Streamlit for the dashboard, Docker, GitHub Actions.

## Rules we follow

- The raw files are never edited. Every correction is a rule in code, with a reason.
- No resident name or mobile number appears in the dashboard, report, logs, screenshots or this repository.
- Every change goes through a pull request, and each person commits from their own account.
- Client decisions are recorded in [`docs/decision_log.md`](docs/decision_log.md).
