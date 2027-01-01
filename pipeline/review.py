"""Check the three review figures: run each stored query and compare it with the recorded value.

Run it after `python -m pipeline.run`:
    python -m pipeline.review

Each file in docs/review_queries/ has a line "-- Expected: ..." with the figure recorded in
docs/measures.md. Several values on one row are separated by |.
"""

import glob
import os
import sys

import duckdb

from pipeline.load import DB_PATH

QUERY_DIR = os.path.join("docs", "review_queries")


def expected(sql_text):
    for line in sql_text.splitlines():
        if line.strip().startswith("-- Expected:"):
            return [v.strip() for v in line.split(":", 1)[1].split("|")]
    raise ValueError("No '-- Expected:' line")


def as_text(v):
    return str(int(v)) if float(v).is_integer() and "." not in str(v) else f"{float(v):.1f}"


def main():
    con = duckdb.connect(DB_PATH, read_only=True)
    ok = True
    for path in sorted(glob.glob(os.path.join(QUERY_DIR, "*.sql"))):
        text = open(path).read()
        want = expected(text)
        got = [as_text(v) for v in con.execute(text).fetchone()]
        match = got == want
        ok &= match
        print(f"{'PASS' if match else 'FAIL'}  {os.path.basename(path)}: got {' | '.join(got)}, "
              f"recorded {' | '.join(want)}")
    con.close()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
