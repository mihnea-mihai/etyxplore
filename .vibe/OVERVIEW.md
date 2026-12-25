# etyxplore — Project Overview

Etymology graph explorer. Processing wiktextract data into a queryable graph.

## Pipeline

1. **`input/wiktextract.jsonl`** — raw wiktextract dump (25 GB, 11,121,531 lines). Gitignored.
2. **`trim_wiktextract.py`** → **`input/trimmed-wiktextract.jsonl`** (~2.3 GB, ~7 min)
   - Keeps: `word`, `lang_code`, `lang`, `pos`, `etymology_number`,
     `senses` (first 3, `glosses` only), `etymology_templates` (no `expansion`)
3. **`build_db.py`** → **PostgreSQL DB `etygraph`** (~3 min)
   - Drops/recreates the DB **with `ENCODING 'UTF8' LC_COLLATE 'C' LC_CTYPE 'C'`** (see incident below)
   - One-pass Python parse + COPY of all columns (raw line → `json` JSONB)
   - `languages`, `etymology_templates`, and the `etymology_template_types` registry
     (including the template-name FK and child name index)
   - Derives `entries.status` from the registry, then builds the RELEVANT-only
     partial `entries_natural_key` index and checks every entry flag against an
     independent registry join
   - Shared status/index logic is in `entry_status.py`; the guarded one-time live
     migration is `migrate_entry_status.py` (already run, without dropping the DB)

## Schema (etygraph)

- **entries**: `line_no` INTEGER PK | `word` TEXT | `lang_code` TEXT | `pos` TEXT | `etymology_number` TEXT | `json` JSONB | `status` TEXT NOT NULL DEFAULT 'IRRELEVANT'
  - `status = 'RELEVANT'` iff at least one linked `etymology_templates` row joins to `etymology_template_types.status = 'RELEVANT'`; every other entry is `IRRELEVANT` (binary CHECK constraint)
  - `entries_pkey(line_no)` remains unchanged for row identity and foreign keys
  - partial index `entries_natural_key` ON `(word, lang_code, pos, etymology_number) WHERE status = 'RELEVANT'` — non-unique; queries must include the status predicate to use it
  - a status-first composite index would still contain all 11.1M rows; the partial index contains only relevant rows. Neither deletes table rows, so deletion can still win for sequential scans, storage, vacuum, and cache behavior
- **languages**: `name` TEXT | `code` TEXT PK | `entry_count` INTEGER | `diacritic_stripping` BOOLEAN NOT NULL DEFAULT FALSE
  - populated from entries `GROUP BY lang_code` (NULL-lang_code rows excluded)
  - `diacritic_stripping = TRUE` only for the hand-reviewed fold-fallback subset curated in
    **`diacritic_languages.py`** (ang, ar, be, bg, goh, gmh, la, lt, odt, ru, uk — the
    template_lookup.md §7 candidates without a review warning; cv/he/sh/syc/yo deliberately
    excluded pending linguistic review). Exact matches always win; the flag only permits an
    additional NFD combining-mark folded candidate on a miss.
  - the same `apply_diacritic_flags(cur)` is shared by `build_db.py` and the one-off live
    migration `migrate_diacritic_flags.py` (guarded, already run Dec 25: 11 flagged,
    0 missing curated codes, 0 stray flags, verified via psql)
- **etymology_templates**: `line_no` INTEGER FK → entries(line_no) | `name` TEXT | `args` JSONB | `entry_count` INTEGER
  - one row per object in each entry's `json->'etymology_templates'` array
    (every object has exactly `name` + `args`; `expansion` was trimmed away)
  - `entry_count` = total rows sharing the same `name` (denormalized, repeated on
    every row; build_db.py computes it in the same INSERT pass via
    `COUNT(*) OVER (PARTITION BY name)` — no UPDATE, no MVCC bloat)
  - index `etymology_templates_line_no_idx` ON (line_no)
  - no ordinal column: template order within an entry is not preserved
- **etymology_template_types**: `name` TEXT PRIMARY KEY | `status` TEXT NOT NULL
  - status CHECK allows `RELEVANT`, `IRRELEVANT`, `METADATA`, `RARE`
  - one row for every distinct template name; parent of FK
    `etymology_templates_name_fk` on `etymology_templates(name)`
  - child index `etymology_templates_name_idx` supports FK checks and status/name joins
  - **RARE has first precedence**: rank names by `row_count DESC, name`; ranks after
    the established top 25 (bottom ~10% by cumulative row coverage) are `RARE` and
    receive no later semantic checks (1,088 names)
  - within the top 25: lateral `cog`/`doublet` = `IRRELEVANT` (2);
    `yesno`/`glossary`/`etymid`/`m-g`/`lit` = `METADATA` (5);
    the other 18 directional/component templates = `RELEVANT`
  - lateral variants outside the top 25 therefore remain `RARE`, not `IRRELEVANT`
  - live verified counts: 18 RELEVANT, 2 IRRELEVANT, 5 METADATA, 1,088 RARE = 1,113

## Verified ground truth (Dec 25 — file == DB, all query forms agree)

- 11,121,531 entries; 11,071,398 with word/lang_code; 50,133 hard-redirect stubs (`{"pos": "hard-redirect"}` only)
- en: 1,499,161 entries; 5,162 languages; top: en 1,499,161, la 893,463, es 814,137, it 624,122
- etymology_templates: 6,509,434 rows from 3,009,471 entries — file == json == table
  (full-file Python count matches; EXCEPT ALL both directions = 0 on sample entries
  incl. line_no 1, 550503, 107674/107695; 0 orphans; 0 NULL name/args)
- entry_count populated on all 6,509,434 rows; window-COUNT approach verified equal
  to GROUP BY counts for all 1,113 names (EXCEPT both directions = 0)
- template-type registry covers 1,113/1,113 distinct names; orphan template rows = 0;
  FK and status CHECK constraints are validated; status counts match the rule above
- `entries.status`: 2,671,368 RELEVANT / 8,450,163 IRRELEVANT; independent
  `EXISTS` comparison found 0 mismatches and 0 invalid/NULL statuses
- Filtered 4-field lookup used the partial index at 0.099 ms in one `EXPLAIN ANALYZE`
  run; the same lookup without the status predicate used a parallel sequential scan
  at 460 ms (illustrative single run, not a benchmark)
- Partial natural index: 121 MB; entries heap: 4,611 MB; amcheck reported no problems
  for either entries index and the extension was dropped afterward
- Build sanity check now prints `Entry status sanity check OK`; the full destructive
  rebuild has not been rerun since the entry-status change

## Index corruption incident (Dec 25) — RESOLVED

- **Symptom**: `lang_code` column counts via index-condition scans returned wrong, non-deterministic
  values (nn 11,071,204 / 11,071,017, en drifting 1,498,9xx–1,499,140) while seq scans and
  json-expression queries were correct; row-wise `IS DISTINCT FROM` column-vs-json = 0. Mutually
  inconsistent reads.
- **Root cause**: DB was created with the Windows locale collation (`English_United States.1252`),
  which mis-orders multilingual (CJK) word values (offending rows: 腦/腫, ja, line_no 107674/107695).
  Btree on (word, ...) deterministically violated the order invariant (amcheck:
  "item order invariant violated", same tids every build, serial and parallel). Index-condition
  scans binary-search the mis-ordered index → wrong/flapping counts; full index scans, seq scans
  and json-expression queries stayed correct. No external writer was involved.
- **Fix**: `build_db.py` now creates the DB with `LC_COLLATE 'C' LC_CTYPE 'C'` (byte order).
  Rebuilt DB: amcheck clean, all query forms agree with file ground truth. A `COLLATE "C"`
  composite index was verified clean on this data before adopting the fix.
- **Lesson**: never build btree indexes on multilingual text under Windows NLS collations —
  use C (byte order) or a consistent ICU collation. Verify with amcheck after builds on this dataset.
  Heavy seq scans after checkpoints also cause WAL storms (hint-bit full-page writes) — normal.

## Data findings

- (word, lang_code, pos, etymology_number) is **NOT unique**: ~109,791 duplicate groups (mostly
  NULL-`etymology_number` homographs; some true duplicates, e.g. (وجه, ar, verb, 1) at line_no
  550503 and 550504). **Use `line_no` as row identity.**
- 50,133 hard-redirect stubs have no word/lang — excluded from languages tallies
  (SUM(entry_count) = 11,071,398 ≠ total rows).
- Every `etymology_templates` object in the trimmed data has exactly `name` (str) + `args` (dict);
  no missing/null names or args in 6.5M rows.
- Template usage: 1,113 distinct names over 6,509,434 rows; the **top 25 names cover ≥90% of all
  rows** (ety 1,752,987 ≈ 26.9%, cog 748,057, inh 578,003, der 506,689, af 327,634; #25 lbor
  27,267 → 90.07% cumulative; the bottom 112 names by rank hold only 0.002% of rows).
  All args values observed are **strings**; keys are positional `1`..`n` plus optional named keys
  (`t`/`tr`/`ts`, `id`, `tree`, `text`, `nocat`/`nocap`, `pos`, `sort`, `sc`, `alt1/2`,
  `gloss1/2`, `infl1`, `lit`, `g`/`g2`/`g3`). Per-template args schemas inferred from 30 random
  examples each, with the examples: **`template_analysis.md`** (committed).
- **Template resolver guide: `template_lookup.md`** — maps the top-25 template args to target
  `(lang_code, word)` candidates, including component/base/affix roles, packed `ety`/`etymon`
  references, POS/etymology disambiguation, and unresolved-reference reporting. Reconstructions
  are valid targets: try raw and one-leading-`*`-removed forms; do not strip `-pro` or trailing
  root hyphens. Section 7 records observed, opt-in diacritic-fold candidates for `ang`, `ar`,
  `be`, `bg`, `cv`, `goh`, `gmh`, `he`, `la`, `lt`, `odt`, `ru`, `sh`, `syc`, `uk`, and `yo`;
  these are not applied globally and need separate review (especially `cv`, `he`, `syc`, `yo`).

## Key facts

- PostgreSQL 19, service `postgresql-x64-19`, `-D "D:\PSQL DBs"`, port 5432; auth: `psql -U postgres` (local trust, no password)
- Python driver psycopg3 3.3.10; Windows console is cp1252 → use `PYTHONIOENCODING=utf-8` for non-ASCII output
- Git Bash `/tmp` is NOT shared with native Windows Python — use project-relative paths for file handoffs
- `etygraph_lite` DB also exists on the server; not part of this pipeline
- OneDrive is running on this machine; D: is fixed NTFS (checked: no on-demand markers on data files)
- VS Code (Pylance) is typically open on this machine

## Next steps (inferred)

- Build etymology graph edges from `etymology_templates` joined to
  `etymology_template_types`, processing only `RELEVANT` names and using `template_lookup.md`;
  start with exact positional lookups, then add reviewed normalization and packed-parser rules
- Scope decisions are in `.vibe/SCOPE.md` (committed at `73d0803`); coordinate before
  changing shared schema or documentation. Graph-source scans can use
  `entries.status = 'RELEVANT'` with the partial index; target recall needs separate review
- Flask webapp for exploration
