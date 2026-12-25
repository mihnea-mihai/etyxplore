"""Build the etygraph PostgreSQL DB from input/trimmed-wiktextract.jsonl in one pass.

Parses each line in Python, extracts word/lang_code/pos/etymology_number into
dedicated columns, and COPYs everything (plus the raw line as json JSONB) in a
single pass. A languages table (name, code, entry_count, diacritic_stripping
flag for the curated fold-fallback subset), an
etymology_templates table (one row per template object in each entry's json,
FK to entries.line_no, with a denormalized entry_count per template name), and
the etymology_template_types registry (one status per distinct name, parent of
the template-name FK) are populated from entries. Entry status is then derived
from the registry and the natural-key index is rebuilt as a RELEVANT-only
partial index; language status is derived from entry status afterwards
(RELEVANT iff the language has at least one RELEVANT entry).
Drops and recreates the database first.

COLLATION: the database is created with LC_COLLATE/LC_CTYPE='C' (byte order).
The Windows locale collation (English_United States.1252) mis-orders
multilingual (CJK) word values, which deterministically corrupts btree indexes
on `word` (verified with amcheck: "item order invariant violated"). Index
condition scans on a corrupt index return wrong, non-deterministic counts while
seq scans stay correct. Byte-order collation builds clean indexes on this data.

Replaces the old two-step approach (build_db.py + add_entry_columns.py):
the bulk load remains one pass; the later entry-status UPDATE touches only
RELEVANT rows and is followed by ANALYZE.
"""
import json
import time

import psycopg

from entry_status import create_entry_status
from language_status import create_language_status
from template_types import create_template_types
from diacritic_languages import apply_diacritic_flags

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

# The natural-key index is created after the template registry: entry status
# determines which rows belong in its RELEVANT-only partial index. The index
# remains non-unique because the 4-field tuple has ~110K duplicate groups.

# Languages table: one row per lang_code, name taken from json->>'lang',
# entry_count = number of entries rows for that language. Rows with NULL
# lang_code (hard-redirect stubs) are not attributable to any language.
# diacritic_stripping flags the hand-reviewed subset of languages where an
# NFD combining-mark fold is a useful fallback spelling candidate (see
# diacritic_languages.py and template_lookup.md section 7); it defaults to
# FALSE and is set per curated code below.
t_lang = time.perf_counter()
cur.execute("""
    CREATE TABLE languages (
        name TEXT,
        code TEXT PRIMARY KEY,
        entry_count INTEGER NOT NULL,
        diacritic_stripping BOOLEAN NOT NULL DEFAULT FALSE
    )
""")
cur.execute("""
    INSERT INTO languages (name, code, entry_count)
    SELECT MAX(json->>'lang'), lang_code, COUNT(*)
    FROM entries
    WHERE lang_code IS NOT NULL
    GROUP BY lang_code
""")
n_flagged, missing_codes = apply_diacritic_flags(cur)
conn.commit()
n_lang = cur.execute("SELECT COUNT(*) FROM languages").fetchone()[0]
sum_lang = cur.execute("SELECT SUM(entry_count) FROM languages").fetchone()[0]
print(f"Languages: {n_lang:,} rows, {sum_lang:,} entries tallied. [{time.perf_counter() - t_lang:.1f}s]", flush=True)
print(f"diacritic_stripping=TRUE on {n_flagged} languages.", flush=True)
if missing_codes:
    print(f"WARNING: curated diacritic codes with no languages row: {missing_codes}", flush=True)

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

# Derive the binary entry flag only after the template registry is ready.
# This also replaces any old four-column natural index with the partial one.
# Language relevance derives from entry status, so it comes right after.
t_entry_status = time.perf_counter()
create_entry_status(cur)
cur.execute("ANALYZE entries")
create_language_status(cur)
conn.commit()
print(f"Entry status + partial natural index done. [{time.perf_counter() - t_entry_status:.1f}s]", flush=True)
lang_status_counts = cur.execute(
    "SELECT status, COUNT(*) FROM languages GROUP BY status ORDER BY status"
).fetchall()
print(f"Language status: {lang_status_counts}.", flush=True)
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

# Sanity check: every entry flag must agree with an independent join through
# the template registry. The partial index itself is checked separately with
# amcheck after a build (see OVERVIEW.md, "Index corruption incident").
status_counts = cur.execute("""
    SELECT status, COUNT(*) FROM entries GROUP BY status ORDER BY status
""").fetchall()
mismatch_count = cur.execute("""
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
""").fetchone()[0]
if mismatch_count:
    print(f"WARNING: {mismatch_count:,} entries have an incorrect status!", flush=True)
else:
    print(f"Entry status sanity check OK: {status_counts}.", flush=True)

# Same sanity check for language flags: every language must agree with an
# independent distinct-lang_code derivation from RELEVANT entries.
lang_mismatch_count = cur.execute("""
    WITH relevant_codes AS (
        SELECT DISTINCT lang_code
        FROM entries
        WHERE status = 'RELEVANT'
    )
    SELECT COUNT(*)
    FROM languages AS l
    LEFT JOIN relevant_codes AS r ON r.lang_code = l.code
    WHERE l.status <> CASE WHEN r.lang_code IS NULL THEN 'IRRELEVANT' ELSE 'RELEVANT' END
""").fetchone()[0]
if lang_mismatch_count:
    print(f"WARNING: {lang_mismatch_count:,} languages have an incorrect status!", flush=True)
else:
    print(f"Language status sanity check OK: {lang_status_counts}.", flush=True)

total = cur.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
null_word = cur.execute("SELECT COUNT(*) FROM entries WHERE word IS NULL").fetchone()[0]
cur.close()
conn.close()
print(f"Done: {total:,} rows, {null_word:,} with NULL word. Total: {time.perf_counter() - t0:.1f}s", flush=True)
