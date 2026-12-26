"""Migrate the live etygraph DB to entry statuses without rebuilding it.

This is a one-time, guarded migration for a database that already has the
entries/templates/template-type tables but no entries.status column. It uses
the same entry_status module as build_db.py, verifies every flag before
commit, and then vacuums/analyzes entries to clean up UPDATE dead tuples.
"""
import time

import psycopg

from entry_status import create_entry_status

DB_NAME = "etygraph"

RELEVANT_COUNT_SQL = """
SELECT COUNT(DISTINCT t.line_no)
FROM etymology_templates AS t
JOIN etymology_template_types AS tt ON tt.name = t.name
WHERE tt.status = 'RELEVANT'
"""

MISMATCH_COUNT_SQL = """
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


def main():
    started = time.perf_counter()
    conn = psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=False)
    try:
        with conn.cursor() as cur:
            already_present = cur.execute("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'entries' AND column_name = 'status'
                )
            """).fetchone()[0]
            if already_present:
                raise RuntimeError("entries.status already exists; refusing to rerun the migration")

            create_entry_status(cur)
            cur.execute("ANALYZE entries")

            status_counts = dict(cur.execute("""
                SELECT status, COUNT(*) FROM entries GROUP BY status
            """).fetchall())
            expected_relevant = cur.execute(RELEVANT_COUNT_SQL).fetchone()[0]
            actual_relevant = status_counts.get("RELEVANT", 0)
            mismatch_count = cur.execute(MISMATCH_COUNT_SQL).fetchone()[0]
            natural_def, pkey_def = cur.execute("""
                SELECT pg_get_indexdef('entries_natural_key'::regclass),
                       pg_get_indexdef('entries_pkey'::regclass)
            """).fetchone()

            if expected_relevant != actual_relevant or mismatch_count:
                raise RuntimeError(
                    f"status verification failed: expected={expected_relevant:,} "
                    f"actual={actual_relevant:,} mismatches={mismatch_count:,}"
                )
            if "WHERE" not in natural_def or "RELEVANT" not in natural_def:
                raise RuntimeError(f"natural index is not RELEVANT-only: {natural_def}")
            if "UNIQUE" not in pkey_def or "(line_no)" not in pkey_def:
                raise RuntimeError(f"line_no primary key changed unexpectedly: {pkey_def}")

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    print(
        f"Committed entries.status: {status_counts}; "
        f"mismatches=0; partial index and line_no PK verified. "
        f"[{time.perf_counter() - started:.1f}s]",
        flush=True,
    )

    # VACUUM cannot run inside the migration transaction. It reclaims the
    # dead row versions produced by the status UPDATE and refreshes stats.
    with psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=True) as conn:
        conn.execute("VACUUM (ANALYZE) entries")
    print(f"VACUUM (ANALYZE) entries complete. [{time.perf_counter() - started:.1f}s]", flush=True)


if __name__ == "__main__":
    main()
