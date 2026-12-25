"""Migrate the live etygraph DB to languages.diacritic_stripping without rebuilding.

This is a one-time, guarded migration for a database that already has the
languages table but no diacritic_stripping column. It uses the same
diacritic_languages module as build_db.py, verifies every flag before
commit, and then analyzes languages to refresh stats.
"""
import time

import psycopg

from diacritic_languages import (
    ADD_DIACRITIC_COLUMN_SQL,
    DIACRITIC_STRIPPING_CODES,
    apply_diacritic_flags,
)

DB_NAME = "etygraph"


def main():
    started = time.perf_counter()
    conn = psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=False)
    try:
        with conn.cursor() as cur:
            already_present = cur.execute("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'languages' AND column_name = 'diacritic_stripping'
                )
            """).fetchone()[0]
            if already_present:
                raise RuntimeError(
                    "languages.diacritic_stripping already exists; refusing to rerun the migration"
                )

            cur.execute(ADD_DIACRITIC_COLUMN_SQL)
            n_flagged, missing_codes = apply_diacritic_flags(cur)

            flagged_codes = {row[0] for row in cur.execute(
                "SELECT code FROM languages WHERE diacritic_stripping"
            ).fetchall()}
            expected_codes = set(DIACRITIC_STRIPPING_CODES) - set(missing_codes)
            stray_codes = {row[0] for row in cur.execute("""
                SELECT code FROM languages
                WHERE diacritic_stripping AND NOT (code = ANY(%s))
            """, (sorted(DIACRITIC_STRIPPING_CODES),)).fetchall()}

            if flagged_codes != expected_codes or stray_codes or n_flagged != len(expected_codes):
                raise RuntimeError(
                    f"flag verification failed: flagged={sorted(flagged_codes)} "
                    f"expected={sorted(expected_codes)} stray={sorted(stray_codes)} "
                    f"missing={missing_codes}"
                )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    print(
        f"Committed languages.diacritic_stripping: {n_flagged} languages flagged "
        f"{sorted(flagged_codes)}; missing curated codes: {missing_codes}; "
        f"stray flags: 0. [{time.perf_counter() - started:.1f}s]",
        flush=True,
    )

    with psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=True) as conn:
        conn.execute("ANALYZE languages")
    print(f"ANALYZE languages complete. [{time.perf_counter() - started:.1f}s]", flush=True)


if __name__ == "__main__":
    main()
