# etyxplore

Etymology graph explorer. Processes Wiktionary data into a PostgreSQL graph
database and serves a Flask web app that generates etymology relationship
PDFs via Graphviz.

## Quick start

```bash
# 1. Build the database (one-time, ~50 min total)
python trim_wiktextract.py       # raw dump → trimmed JSONL
python build_db.py               # → PostgreSQL base tables
python create_edges_table.py     # edges DDL
python build_edges.py            # → edges
python build_closure.py          # → transitive closure

# 2. Run the web app
python app.py                    # → http://127.0.0.1:5000

# 3. Run tests
PYTHONIOENCODING=utf-8 python test_graph.py
```

## What it does

Enter a word + language, list your known languages, get a PDF showing:
- All ancestors of the word (any language, any depth)
- Descendants of those ancestors in your known languages
- The connecting paths between them

## Documentation

- [`.vibe/OVERVIEW.md`](.vibe/OVERVIEW.md) — project overview, current status,
  architecture, key decisions
- [`db_documentation.md`](db_documentation.md) — database schema reference
- [`template_lookup.md`](template_lookup.md) — template argument resolver guide
- [`template_analysis.md`](template_analysis.md) — template args schemas
- [`static/TEST_CASES.md`](static/TEST_CASES.md) — desired graph behaviors

## Requirements

- PostgreSQL 19+
- Python 3.13+ with psycopg3, Flask, pypdf
- Graphviz (`dot` binary)
- Input: `input/wiktextract.jsonl` (25 GB Wiktionary dump, not included)
