"""Mappings and correction rules agreed with the client.

Every correction lives here as a named rule, so it can be explained and changed
in one place. See docs/design.md and docs/decision_log.md.
"""

import re

import pandas as pd

# Columns we keep from the raw files. RESIDENT and MOBILE are personal data
# and are dropped as soon as a file is read (business rule 9).
KEEP_COLUMNS = ["REQ_NO", "RAISED_ON", "COMPLETED_ON", "CATEGORY", "SITE",
                "STATUS", "SOURCE", "FLAT", "PRIORITY"]
PERSONAL_COLUMNS = ["RESIDENT", "MOBILE"]

# Spelling variants -> one category name (design 3.5)
CATEGORY_MAP = {
    "PLUMBING": "PLUMBING",
    "TAP LEAK": "PLUMBING",
    "PLUMBING - LEAKAGE": "PLUMBING",
    "ELECTRICAL": "ELECTRICAL",
    "MCB TRIPPING": "ELECTRICAL",
    "ELECTRICAL - NO POWER IN FLAT": "POWER FAILURE",
    "POWER FAILURE": "POWER FAILURE",
    "LIFT": "LIFT",
    "LIFT STUCK": "LIFT",
    "LIFT NOT WORKING": "LIFT",
    "CARPENTRY": "CARPENTRY",
    "SEEPAGE": "SEEPAGE",
    "INTERCOM": "INTERCOM",
    "PEST CONTROL": "PEST CONTROL",
    "PAINTING": "PAINTING",
    "AMENITY BOOKING": "AMENITY BOOKING",
    "VISITOR PASS": "VISITOR PASS",
    "TEST": "TEST",
}

# Priority comes from the category, never from what was typed (decision 3).
# LIFT and POWER FAILURE are confirmed P1; the rest are provisional.
CATEGORY_PRIORITY = {
    "LIFT": "P1",
    "POWER FAILURE": "P1",
    "PLUMBING": "P2",
    "ELECTRICAL": "P2",
    "SEEPAGE": "P2",
    "INTERCOM": "P2",
    "CARPENTRY": "P3",
    "PAINTING": "P3",
    "PEST CONTROL": "P3",
}

OUT_OF_SCOPE_CATEGORIES = {"AMENITY BOOKING", "VISITOR PASS"}

# Site name variants -> the name in the targets file
SITE_MAP = {
    "ARAVALI HTS S-57": "ARAVALI HEIGHTS",
    "PALM COURT S-65": "PALM COURT",
    "GROVE": "THE GROVE",
}

UNALLOCATED = "UNALLOCATED"

# The June 2026 file was exported in UTC; add 5 h 30 min (decision 6)
UTC_MONTHS = {"2026-06"}
IST_OFFSET = pd.Timedelta(hours=5, minutes=30)

DATE_FORMATS = ["%d-%m-%Y %H:%M", "%d/%m/%y %I:%M %p", "%Y-%m-%dT%H:%M:%S"]


def parse_dates(values):
    """Read the three date styles used in the files. Unreadable values become NaT."""
    values = values.fillna("").astype(str).str.strip()
    result = pd.Series(pd.NaT, index=values.index, dtype="datetime64[ns]")
    for fmt in DATE_FORMATS:
        missing = result.isna() & (values != "")
        if not missing.any():
            break
        result[missing] = pd.to_datetime(values[missing], format=fmt, errors="coerce")
    return result


def clean_category(values):
    key = values.fillna("").astype(str).str.strip().str.upper()
    return key.map(CATEGORY_MAP)  # unknown spellings become NaN


def clean_site(values, known_sites):
    key = values.fillna("").astype(str).str.strip().str.upper()
    key = key.replace(SITE_MAP)
    key = key.where(key != "", UNALLOCATED)
    # Anything not in the targets file is left as written, and the checks reject it
    return key, key.isin(set(known_sites) | {UNALLOCATED})


def clean_status(values):
    return values.fillna("").astype(str).str.strip().str.upper()


def clean_flat(values):
    """T8-804, 8-804 and 'Tower 8 / 804' all become T8-804. COMMON stays COMMON."""
    def one(v):
        v = str(v).strip().upper()
        m = re.match(r"^(?:TOWER\s*|T)?(\d+)\s*[-/]\s*(\d+)$", v)
        return f"T{m.group(1)}-{m.group(2)}" if m else v
    return values.fillna("").map(one)


def shift_end_flag(completed):
    """Completed between 5:45 pm and 6:15 pm (decision 1)."""
    minutes = completed.dt.hour * 60 + completed.dt.minute
    return completed.notna() & minutes.between(17 * 60 + 45, 18 * 60 + 15)


# Change request 1: sites whose association agreed that time waiting for the resident
# does not count. Only these sites get a restated statement (requests that ended on hold
# left out), shown beside the original, which stays the deduction basis.
# Add the site name here once the client confirms it, e.g. {"PALM COURT"}.
RESTATEMENT_SITES = set()
