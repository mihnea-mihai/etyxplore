"""Build the etygraph PostgreSQL DB from input/trimmed-wiktextract.jsonl in one pass.

Parses each line in Python, extracts word/lang_code/pos/etymology_number into
dedicated columns, and COPYs everything (plus the raw line as json JSONB) in a
single pass. The composite index is built after the load. Drops and recreates
the database first.

Replaces the old two-step approach (build_db.py + add_entry_columns.py):
no UPDATE pass, no row-version bloat, no VACUUM needed.
"""
import json
import time

import psycopg

INPUT_PATH = "input/trimmed-wiktextract.jsonl"
DB_NAME = "etygraph"
PROGRESS_EVERY = 500_000

t0 = time.perf_counter()

# Drop and recreate the database (FORCE terminates any lingering connections)
with psycopg.connect(dbname="postgres", user="postgres", autocommit=True) as conn:
    conn.execute(f"DROP DATABASE IF EXISTS {DB_NAME} WITH (FORCE)")
    conn.execute(f"CREATE DATABASE {DB_NAME}")
print(f"Database '{DB_NAME}' dropped and recreated. [{time.perf_counter() - t0:.1f}s]", flush=True)

conn = psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=False)
cur = conn.cursor()
cur.execute("""
    CREATE TABLE entries (
        line_no INTEGER PRIMARY KEY,
        word TEXT,
        lang_code TEXT,
        pos TEXT,
        etymology_number TEXT,
        json JSONB NOT NULL
    )
""")
conn.commit()

# One pass: parse in Python, COPY all columns. The json column gets the
# original line text unchanged (PG parses it into JSONB on input).
t_load = time.perf_counter()
with cur.copy("COPY entries (line_no, word, lang_code, pos, etymology_number, json) FROM STDIN") as copy:
    with open(INPUT_PATH, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            copy.write_row((
                line_no,
                obj.get("word"),
                obj.get("lang_code"),
                obj.get("pos"),
                obj.get("etymology_number"),
                line,
            ))
            if line_no % PROGRESS_EVERY == 0:
                print(f"  {line_no:,} rows... [{time.perf_counter() - t_load:.1f}s]", flush=True)
conn.commit()
print(f"Load committed. [{time.perf_counter() - t_load:.1f}s]", flush=True)

# Index after load (faster than maintaining it during COPY). Non-unique:
# the 4-field tuple has ~110K duplicate groups in this data (see OVERVIEW.md).
t_idx = time.perf_counter()
cur.execute("""
    CREATE INDEX entries_natural_key
    ON entries (word, lang_code, pos, etymology_number)
""")
cur.execute("ANALYZE entries")
conn.commit()
print(f"Index + ANALYZE done. [{time.perf_counter() - t_idx:.1f}s]", flush=True)

total = cur.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
null_word = cur.execute("SELECT COUNT(*) FROM entries WHERE word IS NULL").fetchone()[0]
cur.close()
conn.close()
print(f"Done: {total:,} rows, {null_word:,} with NULL word. Total: {time.perf_counter() - t0:.1f}s", flush=True)
