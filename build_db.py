"""Build the etygraph PostgreSQL DB from input/trimmed-wiktextract.jsonl in one pass.

Parses each line in Python, extracts word/lang_code/pos/etymology_number into
dedicated columns, and COPYs everything (plus the raw line as json JSONB) in a
single pass. The composite index is built after the load, then a languages
table (name, code, entry_count), an etymology_templates table (one row per
template object in each entry's json, FK to entries.line_no, with a
denormalized entry_count per template name), and the etymology_template_types
registry (one status per distinct name, parent of the template-name FK) are
populated from entries.
Drops and recreates the database first.

COLLATION: the database is created with LC_COLLATE/LC_CTYPE='C' (byte order).
The Windows locale collation (English_United States.1252) mis-orders
multilingual (CJK) word values, which deterministically corrupts btree indexes
on `word` (verified with amcheck: "item order invariant violated"). Index
condition scans on a corrupt index return wrong, non-deterministic counts while
seq scans stay correct. Byte-order collation builds clean indexes on this data.

Replaces the old two-step approach (build_db.py + add_entry_columns.py):
no UPDATE pass, no row-version bloat, no VACUUM needed.
"""
import json
import time

import psycopg

from template_types import create_template_types

INPUT_PATH = "input/trimmed-wiktextract.jsonl"
DB_NAME = "etygraph"
PROGRESS_EVERY = 500_000

t0 = time.perf_counter()

# Drop and recreate the database (FORCE terminates any lingering connections).
# C collation: see module docstring — Windows locale collation corrupts
# btree indexes on multilingual word data.
with psycopg.connect(dbname="postgres", user="postgres", autocommit=True) as conn:
    conn.execute(f"DROP DATABASE IF EXISTS {DB_NAME} WITH (FORCE)")
    conn.execute(f"CREATE DATABASE {DB_NAME} WITH TEMPLATE template0 ENCODING 'UTF8' LC_COLLATE 'C' LC_CTYPE 'C'")
print(f"Database '{DB_NAME}' dropped and recreated (C collation). [{time.perf_counter() - t0:.1f}s]", flush=True)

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

# Languages table: one row per lang_code, name taken from json->>'lang',
# entry_count = number of entries rows for that language. Rows with NULL
# lang_code (hard-redirect stubs) are not attributable to any language.
t_lang = time.perf_counter()
cur.execute("""
    CREATE TABLE languages (
        name TEXT,
        code TEXT PRIMARY KEY,
        entry_count INTEGER NOT NULL
    )
""")
cur.execute("""
    INSERT INTO languages (name, code, entry_count)
    SELECT MAX(json->>'lang'), lang_code, COUNT(*)
    FROM entries
    WHERE lang_code IS NOT NULL
    GROUP BY lang_code
""")
conn.commit()
n_lang = cur.execute("SELECT COUNT(*) FROM languages").fetchone()[0]
sum_lang = cur.execute("SELECT SUM(entry_count) FROM languages").fetchone()[0]
print(f"Languages: {n_lang:,} rows, {sum_lang:,} entries tallied. [{time.perf_counter() - t_lang:.1f}s]", flush=True)

# etymology_templates table: one row per object in each entry's
# json->'etymology_templates' array (name -> TEXT, args -> JSONB), FK to
# entries.line_no. No ordinal column: template order within an entry is
# not preserved. The CASE guard skips entries where the node is missing,
# JSON null, or not an array. entry_count is the denormalized total number
# of rows sharing the same template name, computed in the same pass via a
# window function (avoids a separate UPDATE and its MVCC bloat; verified
# equal to GROUP BY counts for all 1,113 names).
t_tmpl = time.perf_counter()
cur.execute("""
    CREATE TABLE etymology_templates (
        line_no INTEGER NOT NULL REFERENCES entries(line_no),
        name TEXT,
        args JSONB,
        entry_count INTEGER
    )
""")
cur.execute("""
    INSERT INTO etymology_templates (line_no, name, args, entry_count)
    SELECT e.line_no,
           t.obj->>'name' AS name,
           t.obj->'args' AS args,
           COUNT(*) OVER (PARTITION BY t.obj->>'name') AS entry_count
    FROM entries e
    CROSS JOIN LATERAL jsonb_array_elements(
        CASE WHEN jsonb_typeof(e.json->'etymology_templates') = 'array'
             THEN e.json->'etymology_templates'
             ELSE '[]'::jsonb
        END
    ) AS t(obj)
""")

# One status per distinct template name. RARE is assigned first; see
# template_types.py for the agreed classification precedence and FK direction.
create_template_types(cur)
cur.execute("CREATE INDEX etymology_templates_line_no_idx ON etymology_templates (line_no)")
cur.execute("ANALYZE etymology_templates")
conn.commit()
n_types = cur.execute("SELECT COUNT(*) FROM etymology_template_types").fetchone()[0]
n_distinct_names = cur.execute("SELECT COUNT(DISTINCT name) FROM etymology_templates").fetchone()[0]
if n_types != n_distinct_names:
    print(f"WARNING: template-type coverage mismatch registry={n_types:,} distinct={n_distinct_names:,}", flush=True)
else:
    print(f"etymology_template_types: {n_types:,} names (matches distinct template names).", flush=True)
n_tmpl = cur.execute("SELECT COUNT(*) FROM etymology_templates").fetchone()[0]
expected_tmpl = cur.execute("""
    SELECT COALESCE(SUM(jsonb_array_length(json->'etymology_templates')), 0)
    FROM entries
    WHERE jsonb_typeof(json->'etymology_templates') = 'array'
""").fetchone()[0]
if expected_tmpl != n_tmpl:
    print(f"WARNING: etymology_templates mismatch table={n_tmpl:,} json={expected_tmpl:,}", flush=True)
else:
    print(f"etymology_templates: {n_tmpl:,} rows (matches json ground truth). [{time.perf_counter() - t_tmpl:.1f}s]", flush=True)

# Sanity check: index-condition scans and full scans must agree.
# Guards against corrupt indexes (see OVERVIEW.md, "Index corruption incident").
chk = cur.execute("""
    SELECT (SELECT COUNT(*) FROM entries WHERE lang_code IS NOT NULL) AS via_index,
           (SELECT COUNT(*) FILTER (WHERE lang_code IS NOT NULL) FROM entries) AS via_scan
""").fetchone()
if chk[0] != chk[1]:
    print(f"WARNING: count mismatch index={chk[0]:,} seqscan={chk[1]:,} — index may be corrupt!", flush=True)
else:
    print(f"Sanity check OK: {chk[0]:,} rows with lang_code (all scan forms agree).", flush=True)

total = cur.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
null_word = cur.execute("SELECT COUNT(*) FROM entries WHERE word IS NULL").fetchone()[0]
cur.close()
conn.close()
print(f"Done: {total:,} rows, {null_word:,} with NULL word. Total: {time.perf_counter() - t0:.1f}s", flush=True)
