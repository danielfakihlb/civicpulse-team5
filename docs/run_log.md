# Run log: full load of all twelve months

Produced by `python -m pipeline.run` on 17 December 2026. The same rows are in the `run_log` table in DuckDB.

| File | Month | Rows read | Rows loaded | Rows set aside | Corrections applied |
|---|---|---:|---:|---:|---|
| AEFS_requests_2025_11.csv | 2025-11 | 2,321 | 1,882 | 439 | category_spelling=360; site_name=40; blank_site_to_unallocated=82; status_case=189 |
| AEFS_requests_2025_12.csv | 2025-12 | 2,297 | 1,802 | 495 | category_spelling=365; site_name=24; blank_site_to_unallocated=108; status_case=190 |
| AEFS_requests_2026_01.csv | 2026-01 | 2,326 | 1,844 | 482 | category_spelling=336; site_name=49; blank_site_to_unallocated=88; status_case=169 |
| AEFS_requests_2026_02.csv | 2026-02 | 2,193 | 1,765 | 428 | category_spelling=379; site_name=26; blank_site_to_unallocated=76; status_case=202 |
| AEFS_requests_2026_03.csv | 2026-03 | 2,112 | 1,695 | 417 | category_spelling=327; site_name=29; blank_site_to_unallocated=81; status_case=160 |
| AEFS_requests_2026_04.csv | 2026-04 | 2,693 | 2,161 | 532 | category_spelling=403; site_name=52; blank_site_to_unallocated=122; status_case=214 |
| AEFS_requests_2026_05.csv | 2026-05 | 2,843 | 2,278 | 565 | category_spelling=443; site_name=34; blank_site_to_unallocated=123; status_case=240 |
| AEFS_requests_2026_06.csv | 2026-06 | 2,331 | 1,880 | 451 | category_spelling=387; site_name=47; blank_site_to_unallocated=104; status_case=185; utc_to_ist_plus_5h30=2331 |
| AEFS_requests_2026_07.csv | 2026-07 | 3,904 | 3,196 | 708 | category_spelling=558; site_name=57; blank_site_to_unallocated=148; status_case=309 |
| AEFS_requests_2026_08.csv | 2026-08 | 4,006 | 3,186 | 820 | category_spelling=607; site_name=60; blank_site_to_unallocated=187; status_case=310 |
| AEFS_requests_2026_09.csv | 2026-09 | 2,256 | 1,800 | 456 | category_spelling=342; site_name=27; blank_site_to_unallocated=84; status_case=179 |
| AEFS_requests_2026_10.csv | 2026-10 | 2,440 | 1,933 | 507 | category_spelling=366; site_name=41; blank_site_to_unallocated=91; status_case=176 |
| **Total** | | **31,722** | **25,422** | **6,300** | |

Rows read = rows loaded + rows set aside for every file.

## Rows set aside, by reason

| Reason code | Rows |
|---|---:|
| OUT_OF_SCOPE | 5,105 |
| CHANNEL_DUPLICATE | 548 |
| EXACT_DUPLICATE | 274 |
| CLOSED_BEFORE_OPENED | 244 |
| TEST_ROW | 129 |

Corrections change a row without rejecting it: category spelling, site name variants, blank site to UNALLOCATED, status case, and for June the UTC to IST conversion (+5 h 30 min). No resident name or mobile number is stored in any table.
