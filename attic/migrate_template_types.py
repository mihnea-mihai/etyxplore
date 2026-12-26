"""Migrate the live etygraph DB to the bottom-1% RARE rule without rebuilding.

Re-classifies etymology_template_types with the shared
CLASSIFY_TEMPLATE_TYPES_SQL from template_types.py (RARE = tail names that
together cover at most 1% of all template rows, ties kept together), then
re-derives entries.status and languages.status, which cascade from the
registry. The entries_natural_key partial index maintains itself on UPDATE,
so no index rebuild is needed. edges/closure are unaffected: build_edges.py
extracts refs only for its 18 known template families, all of which stay
RELEVANT, and returns no refs for every other name.

Guarded: refuses to run unless the registry still matches the old top-25
RARE rule. Verifies every entry and language flag before commit; rolls back
on any mismatch. VACUUMs afterwards to reclaim UPDATE dead tuples.
"""
import time
from decimal import Decimal

import psycopg

from template_types import CLASSIFY_TEMPLATE_TYPES_SQL

DB_NAME = "etygraph"

# Guard: the registry must still match the OLD rule (RARE iff rank > 25 by
# row count). If any name disagrees, the DB was already migrated or drifted.
OLD_RULE_DRIFT_SQL = """
WITH counts AS (
    SELECT name, COUNT(*) AS row_count
    FROM etymology_templates
    GROUP BY name
),
ranked AS (
    SELECT name,
           ROW_NUMBER() OVER (ORDER BY row_count DESC, name) AS rank
    FROM counts
)
SELECT COUNT(*)
FROM ranked AS r
JOIN etymology_template_types AS tt ON tt.name = r.name
WHERE (r.rank > 25) <> (tt.status = 'RARE')
"""

RECLASSIFY_SQL = (
    "UPDATE etymology_template_types AS tt\n"
    "SET status = c.status\n"
    "FROM (\n" + CLASSIFY_TEMPLATE_TYPES_SQL + "\n) AS c\n"
    "WHERE c.name = tt.name AND c.status <> tt.status"
)

# Forward-only UPDATEs; the mismatch checks below catch any entry/language
# that should have gone the other direction (expected: none, since the new
# RARE set is a subset of the old one and the IRRELEVANT/METADATA name
# lists are unchanged, so the RELEVANT template set only grows).
UPDATE_ENTRIES_SQL = """
UPDATE entries AS e
SET status = 'RELEVANT'
FROM (
    SELECT DISTINCT t.line_no
    FROM etymology_templates AS t
    JOIN etymology_template_types AS tt ON tt.name = t.name
    WHERE tt.status = 'RELEVANT'
) AS r
WHERE e.line_no = r.line_no AND e.status <> 'RELEVANT'
"""

ENTRY_MISMATCH_SQL = """
WITH relevant_entries AS (
    SELECT DISTINCT t.line_no
    FROM etymology_templates AS t
    JOIN etymology_template_types AS tt ON tt.name = t.name
    WHERE tt.status = 'RELEVANT'
)
SELECT COUNT(*)
FROM entries AS e
LEFT JOIN relevant_entries AS r ON r.line_no = e.line_no
WHERE e.status <> CASE WHEN r.line_no IS NULL THEN 'IRRELEVANT' ELSE 'RELEVANT' END
"""

UPDATE_LANGUAGES_SQL = """
UPDATE languages AS l
SET status = 'RELEVANT'
FROM (
    SELECT DISTINCT lang_code
    FROM entries
    WHERE status = 'RELEVANT'
) AS r
WHERE l.code = r.lang_code AND l.status <> 'RELEVANT'
"""

LANGUAGE_MISMATCH_SQL = """
SELECT COUNT(*)
FROM languages AS l
LEFT JOIN (
    SELECT DISTINCT lang_code
    FROM entries
    WHERE status = 'RELEVANT'
) AS r ON r.lang_code = l.code
WHERE l.status <> CASE WHEN r.lang_code IS NULL THEN 'IRRELEVANT' ELSE 'RELEVANT' END
"""

RARE_COVERAGE_SQL = """
WITH counts AS (
    SELECT name, COUNT(*) AS row_count
    FROM etymology_templates
    GROUP BY name
)
SELECT COUNT(*) FILTER (WHERE tt.status = 'RARE') AS rare_names,
       COALESCE(SUM(c.row_count) FILTER (WHERE tt.status = 'RARE'), 0) AS rare_rows,
       SUM(c.row_count) AS total_rows
FROM counts AS c
JOIN etymology_template_types AS tt ON tt.name = c.name
"""


def main():
    started = time.perf_counter()
    conn = psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=False)
    try:
        with conn.cursor() as cur:
            drift = cur.execute(OLD_RULE_DRIFT_SQL).fetchone()[0]
            if drift:
                raise RuntimeError(
                    f"registry does not match the old top-25 RARE rule "
                    f"({drift} names differ); refusing to migrate"
                )

            cur.execute(RECLASSIFY_SQL)
            print(f"Registry re-classified. [{time.perf_counter() - started:.1f}s]", flush=True)

            cur.execute(UPDATE_ENTRIES_SQL)
            print(f"Entries re-derived (rowcount={cur.rowcount}). "
                  f"[{time.perf_counter() - started:.1f}s]", flush=True)

            cur.execute(UPDATE_LANGUAGES_SQL)
            print(f"Languages re-derived (rowcount={cur.rowcount}). "
                  f"[{time.perf_counter() - started:.1f}s]", flush=True)

            entry_mismatch = cur.execute(ENTRY_MISMATCH_SQL).fetchone()[0]
            lang_mismatch = cur.execute(LANGUAGE_MISMATCH_SQL).fetchone()[0]
            rare_names, rare_rows, total_rows = cur.execute(RARE_COVERAGE_SQL).fetchone()
            status_counts = dict(cur.execute(
                "SELECT status, COUNT(*) FROM etymology_template_types GROUP BY status"
            ).fetchall())
            entry_counts = dict(cur.execute(
                "SELECT status, COUNT(*) FROM entries GROUP BY status"
            ).fetchall())

            if entry_mismatch or lang_mismatch:
                raise RuntimeError(
                    f"verification failed: entry mismatches={entry_mismatch:,} "
                    f"language mismatches={lang_mismatch:,}"
                )
            if rare_rows > Decimal("0.01") * total_rows:
                raise RuntimeError(
                    f"RARE coverage {rare_rows:,}/{total_rows:,} exceeds 1%"
                )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    print(
        f"Committed: templates={status_counts}; entries={entry_counts}; "
        f"RARE={rare_names} names / {rare_rows:,} of {total_rows:,} rows "
        f"({100.0 * float(rare_rows) / float(total_rows):.2f}%); mismatches=0. "
        f"[{time.perf_counter() - started:.1f}s]",
        flush=True,
    )

    # VACUUM cannot run inside the migration transaction. It reclaims the
    # dead row versions produced by the UPDATEs and refreshes stats.
    with psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=True) as conn:
        for table in ("etymology_template_types", "entries", "languages"):
            conn.execute(f"VACUUM (ANALYZE) {table}")
            print(f"VACUUM (ANALYZE) {table} complete. "
                  f"[{time.perf_counter() - started:.1f}s]", flush=True)


if __name__ == "__main__":
    main()
