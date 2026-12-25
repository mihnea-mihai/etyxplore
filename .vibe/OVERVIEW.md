# etyxplore — Project Overview

Etymology graph explorer. Processing wiktextract data into a queryable graph.

## Pipeline (current state)

1. **`input/wiktextract.jsonl`** — raw wiktextract dump (25 GB, 11,121,531 lines). Gitignored.
2. **`trim_wiktextract.py`** → **`input/trimmed-wiktextract.jsonl`** (2.1 GB)
   - Keeps only: `word`, `lang_code`, `pos`, `etymology_number`,
     `senses` (first 3, `glosses` only), `etymology_templates` (no `expansion`)
3. **`build_db.py`** → **PostgreSQL database `etygraph`** — single script, one pass:
   - Drops and recreates the DB (`DROP DATABASE ... WITH (FORCE)`)
   - Creates `entries` with all 6 columns from the start
   - Parses each line in Python (`json.loads`), extracts the 4 query columns,
     COPYs everything in one pass (raw line text → `json` JSONB column)
   - Builds composite index + ANALYZE after the load
   - Measured (Dec 25): **total 136 s** = drop/create 0.8 s + load 61 s (~180K rows/s)
     + index/ANALYZE 48 s. Replaces the old two-step approach (COPY then batched
     UPDATE, ~1 h+ and 2x table bloat). `add_entry_columns.py` was merged in and deleted.

## entries table (schema)

| Column | Type | Notes |
|---|---|---|
| `line_no` | INTEGER PK | 1-based line number in the JSONL |
| `word` | TEXT | NULL on 50,133 hard-redirect stubs (`{"pos": "hard-redirect"}`) |
| `lang_code` | TEXT | e.g. `en`, `ar`, `gem-pro` |
| `pos` | TEXT | e.g. `noun`, `verb`, `hard-redirect` |
| `etymology_number` | TEXT | Often NULL (no etymology section) |
| `json` | JSONB | Full trimmed entry (senses, etymology_templates) |

Index: `entries_natural_key` btree on `(word, lang_code, pos, etymology_number)` — **non-unique** (see below). Prefix lookups (word+lang, word+lang+pos) also use it. Full 4-field lookup measured at ~0.09 ms.

Verified after rebuild: 11,121,531 rows; 50,133 NULL word; **0 mismatches** between
Python-extracted columns and `json->>...` across the whole table
(`IS DISTINCT FROM` check). DB size 3.9 GB (old UPDATE-bloated DB was 7.0 GB).

## Data findings (important for graph design)

- **The 4-field tuple is NOT unique**: ~109,791 duplicate groups. Most are homograph entries with NULL `etymology_number` (e.g. same Egyptian noun ×15, Chinese character ×9). Some are true duplicates even with etymology_number set (e.g. `(وجه, ar, verb, 1)` at line_no 550503 AND 550504, consecutive lines).
- **Consequence**: use `line_no` as row identity, not the natural key. Expect multiple rows per (word, lang, pos, etym) lookup.
- 50,133 rows are `hard-redirect` stubs with no word/lang_code — decide whether to keep or filter them for graph building.

## Key facts

- PostgreSQL 19 on Windows, service `postgresql-x64-19`; auth: `psql -U postgres` (local trust, no password)
- Python driver: psycopg3 (3.3.10); Windows console is cp1252 — use `PYTHONIOENCODING=utf-8` when printing non-ASCII
- A separate `etygraph_lite` DB (~8.6 MB) also exists on the server; leftover from a deleted session, not part of this pipeline — don't drop it without asking
- Input data gitignored; `.gitignore` has an uncommitted user change (don't stage it blindly)
- Monitor COPY progress live: `SELECT tuples_processed FROM pg_stat_progress_copy;`

## Next steps (inferred)

- Build etymology graph edges from `etymology_templates`
- Flask webapp for exploration (mentioned in earlier commit history)
