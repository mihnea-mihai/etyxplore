"""Migrate the live etygraph DB to language statuses without rebuilding it.

This is a one-time, guarded migration for a database that already has
entries.status populated but no languages.status column. It uses the same
language_status module as build_db.py, verifies every flag before commit,
and then vacuums/analyzes languages to clean up UPDATE dead tuples.

A language is RELEVANT iff at least one of its entries is RELEVANT.
"""
import time

import psycopg

from language_status import create_language_status

DB_NAME = "etygraph"

MISMATCH_COUNT_SQL = """
WITH relevant_codes AS (
    SELECT DISTINCT lang_code
    FROM entries
    WHERE status = 'RELEVANT'
)
SELECT COUNT(*)
FROM languages AS l
LEFT JOIN relevant_codes AS r ON r.lang_code = l.code
WHERE l.status <> CASE WHEN r.lang_code IS NULL THEN 'IRRELEVANT' ELSE 'RELEVANT' END
"""


def main():
    started = time.perf_counter()
    conn = psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=False)
    try:
        with conn.cursor() as cur:
            already_present = cur.execute("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'languages' AND column_name = 'status'
                )
            """).fetchone()[0]
            if already_present:
                raise RuntimeError("languages.status already exists; refusing to rerun the migration")

            # Language relevance derives from entry status; refuse to run
            # against a DB where entries.status does not exist yet.
            entry_status_present = cur.execute("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'entries' AND column_name = 'status'
                )
            """).fetchone()[0]
            if not entry_status_present:
                raise RuntimeError("entries.status missing; run migrate_entry_status.py first")

            create_language_status(cur)
            cur.execute("ANALYZE languages")

            status_counts = dict(cur.execute("""
                SELECT status, COUNT(*) FROM languages GROUP BY status
            """).fetchall())
            # Every distinct non-NULL lang_code among RELEVANT entries has a
            # languages row (languages was built from entries GROUP BY
            # lang_code), so the RELEVANT counts must match exactly.
            expected_relevant = cur.execute("""
                SELECT COUNT(DISTINCT lang_code) FROM entries WHERE status = 'RELEVANT'
            """).fetchone()[0]
            actual_relevant = status_counts.get("RELEVANT", 0)
            mismatch_count = cur.execute(MISMATCH_COUNT_SQL).fetchone()[0]

            if expected_relevant != actual_relevant or mismatch_count:
                raise RuntimeError(
                    f"status verification failed: expected={expected_relevant:,} "
                    f"actual={actual_relevant:,} mismatches={mismatch_count:,}"
                )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    print(
        f"Committed languages.status: {status_counts}; "
        f"mismatches=0. [{time.perf_counter() - started:.1f}s]",
        flush=True,
    )

    # VACUUM cannot run inside the migration transaction. It reclaims the
    # dead row versions produced by the status UPDATE and refreshes stats.
    with psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=True) as conn:
        conn.execute("VACUUM (ANALYZE) languages")
    print(f"VACUUM (ANALYZE) languages complete. [{time.perf_counter() - started:.1f}s]", flush=True)


if __name__ == "__main__":
    main()
