# etyxplore — Project Overview

Etymology graph explorer. Processing wiktextract data into a queryable graph.

## Pipeline (current state)

1. **`input/wiktextract.jsonl`** — raw wiktextract dump (25 GB, 11,121,531 lines). Gitignored.
2. **`trim_wiktextract.py`** → **`input/trimmed-wiktextract.jsonl`** (2.1 GB)
   - Keeps only: `word`, `lang_code`, `pos`, `etymology_number`,
     `senses` (first 3, `glosses` only), `etymology_templates` (no `expansion`)
3. **`build_db.py`** → **PostgreSQL database `etygraph`** (3.1 GB)
   - Table `entries`: `line_no` (INT PK), `json` (JSONB)
   - 11,121,531 rows loaded via COPY
   - Connect: `psql -U postgres -d etygraph`

## Key facts

- PostgreSQL 19 on Windows, running as service `postgresql-x64-19`
- Auth: `psql -U postgres` (no password, local trust)
- Python driver: psycopg3 (3.3.10)
- Input data is gitignored (`.gitignore`: `input/*.jsonl`)

## Next steps (inferred)

- Build etymology graph edges from `etymology_templates`
- Flask webapp for exploration (mentioned in earlier commit history)
