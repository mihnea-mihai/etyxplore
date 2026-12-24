# etyxplore — Project Overview

Etymology graph explorer. Processing wiktextract data into a queryable graph.

## Pipeline (current state)

1. **`input/wiktextract.jsonl`** — raw wiktextract dump (25 GB, 11,121,531 lines). Gitignored.
2. **`trim_wiktextract.py`** → **`input/trimmed-wiktextract.jsonl`** (2.1 GB)
   - Keeps only: `word`, `lang_code`, `pos`, `etymology_number`,
     `senses` (first 3, `glosses` only), `etymology_templates` (no `expansion`)
3. **`build_db.py`** → **PostgreSQL database `etygraph`**
   - Loads JSONL via COPY into `entries(line_no INTEGER PK, json JSONB)`
4. **`add_entry_columns.py`** — in-place migration (no reload, no rewrite):
   - `ALTER TABLE ADD COLUMN` word/lang_code/pos/etymology_number (TEXT, nullable)
   - Batched UPDATE (500K/batch) populating them from `json->>...`
   - Composite index `entries_natural_key` on `(word, lang_code, pos, etymology_number)`
   - `VACUUM ANALYZE` afterwards

## entries table (current schema)

| Column | Type | Notes |
|---|---|---|
| `line_no` | INTEGER PK | 1-based line number in the JSONL |
| `json` | JSONB | Full trimmed entry (senses, etymology_templates) |
| `word` | TEXT | From `json->>'word'`; NULL on 50,133 hard-redirect stubs (`{"pos": "hard-redirect"}`) |
| `lang_code` | TEXT | e.g. `en`, `ar`, `gem-pro` |
| `pos` | TEXT | e.g. `noun`, `verb`, `hard-redirect` |
| `etymology_number` | TEXT | Often NULL (no etymology section) |

Index: `entries_natural_key` btree on `(word, lang_code, pos, etymology_number)` — **non-unique** (see below). Prefix lookups (word+lang, word+lang+pos) also use it. Full 4-field lookup measured at ~0.06 ms.

## Data findings (important for graph design)

- **The 4-field tuple is NOT unique**: ~109,791 duplicate groups. Most are homograph entries with NULL `etymology_number` (e.g. same Egyptian noun ×15, Chinese character ×9). Some are true duplicates even with etymology_number set (e.g. `(وجه, ar, verb, 1)` at line_no 550503 AND 550504, consecutive lines).
- **Consequence**: use `line_no` as row identity, not the natural key. Expect multiple rows per (word, lang, pos, etym) lookup.
- 50,133 rows are `hard-redirect` stubs with no word/lang_code — decide whether to keep or filter them for graph building.

## Key facts

- PostgreSQL 19 on Windows, service `postgresql-x64-19`; auth: `psql -U postgres` (local trust, no password)
- Python driver: psycopg3 (3.3.10); Windows console is cp1252 — use `PYTHONIOENCODING=utf-8` when printing non-ASCII
- DB size ~7 GB (table ~6 GB incl. reusable free space after UPDATE bloat + VACUUM; index ~515 MB)
- Input data gitignored (`.gitignore`: `input/*.jsonl`)
- Note: `build_db.py` still builds the original 2-column shape; `add_entry_columns.py` must be run after it (or merge both into one script later)

## Next steps (inferred)

- Build etymology graph edges from `etymology_templates`
- Flask webapp for exploration (mentioned in earlier commit history)
