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
   - Then derives `languages.status` from entry status via `language_status.py`
     (RELEVANT iff the language has ≥1 RELEVANT entry); guarded one-time live
     migration is `migrate_language_status.py` (already run Dec 26, without
     dropping the DB: 2,734 RELEVANT / 2,428 IRRELEVANT, 0 mismatches)

## Schema (etygraph)

- **entries**: `line_no` INTEGER PK | `word` TEXT | `lang_code` TEXT | `pos` TEXT | `etymology_number` TEXT | `json` JSONB | `status` TEXT NOT NULL DEFAULT 'IRRELEVANT'
  - `status = 'RELEVANT'` iff at least one linked `etymology_templates` row joins to `etymology_template_types.status = 'RELEVANT'`; every other entry is `IRRELEVANT` (binary CHECK constraint)
  - `entries_pkey(line_no)` remains unchanged for row identity and foreign keys
  - partial index `entries_natural_key` ON `(word, lang_code, pos, etymology_number) WHERE status = 'RELEVANT'` — non-unique; queries must include the status predicate to use it
  - a status-first composite index would still contain all 11.1M rows; the partial index contains only relevant rows. Neither deletes table rows, so deletion can still win for sequential scans, storage, vacuum, and cache behavior
- **languages**: `name` TEXT | `code` TEXT PK | `entry_count` INTEGER | `diacritic_stripping` BOOLEAN NOT NULL DEFAULT FALSE | `status` TEXT NOT NULL DEFAULT 'IRRELEVANT'
  - `status = 'RELEVANT'` iff the language has ≥1 RELEVANT entry (derived from
    `entries.status`; binary CHECK constraint); IRRELEVANT languages are excluded
    from the UI dropdowns. Live counts (Dec 26): 2,734 RELEVANT / 2,428 IRRELEVANT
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
- **edges**: `id` BIGSERIAL PK | `source_line_no` INTEGER FK → entries(line_no) | `target_line_no` INTEGER FK → entries(line_no) | `template_name` TEXT FK → etymology_template_types(name) | `relation` TEXT | `role` TEXT | `match_type` TEXT | `raw_args` JSONB | `raw_target_lang` TEXT | `raw_target_word` TEXT | `created_at` TIMESTAMP
  - **Direction: source = ascendant (referenced etymon/component), target = descendant**
    (the entry carrying the template). Reversed from raw data because graph traversal
    starts from descendants and walks up to ascendants.
  - CHECK constraint `edges_no_self_loop` prevents source = target
  - Indexes: `edges_source_idx`, `edges_target_idx`, `edges_template_idx`, `edges_source_target_idx`
  - `match_type` records the resolution rule: `exact`, `reconstruction` (leading-* removed),
    `diacritic_fold` (NFD combining-mark strip, flagged languages only),
    `diacritic_fold_reconstruction`, plus `_ambiguous` suffix when multiple candidates remain
  - `relation` = template name or `:keyword` from packed refs (e.g. `inh`, `bor`, `afeq`);
    `role` = component role (`base`, `suffix`, `prefix`, `component`, `root`, `alternate`)
  - `raw_args`/`raw_target_lang`/`raw_target_word` preserve provenance for audit
  - Built by **`build_edges.py`** (~17 min): two-pass approach — Pass 1 collects unique
    (lang_code, word) pairs + source line_nos from all RELEVANT templates; bulk-loads
    matching entries + source POS into memory; Pass 2 streams templates via server-side
    cursor on a read connection while a separate write connection does batched INSERTs
  - Diacritic folding uses `languages.diacritic_stripping` flag (preloaded at build start);
    fold tried only when exact + reconstruction all miss AND target lang is flagged
  - Live counts (Dec 25): **6,663,991 edges** from 4,659,160 RELEVANT templates;
    888,072 distinct sources, 2,155,529 distinct targets; edges table ~1.6 GB
  - Match type breakdown: exact 3,719,096 / exact_ambiguous 2,092,369 /
    reconstruction 365,106 / reconstruction_ambiguous 58,591 /
    diacritic_fold 291,571 / diacritic_fold_ambiguous 136,190 /
    diacritic_fold_reconstruction 855 / diacritic_fold_reconstruction_ambiguous 213
  - Unresolved refs: 1,145,041 (down from 1,489,093 baseline before diacritic folding)
  - Schema DDL in **`create_edges_table.py`**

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
- `languages.status`: 2,734 RELEVANT / 2,428 IRRELEVANT (Dec 26 migration, 0
  mismatches vs distinct relevant lang_codes); UI verified via Flask test_client —
  `/api/languages` offers only RELEVANT codes, IRRELEVANT languages unfindable by
  code or name, `loi` chips skip them; word lookup and `/entry` regressions pass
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

- ~~Build etymology graph edges~~ **DONE** (Dec 25): `edges` table populated with 6.66M edges
  from 4.66M RELEVANT templates via `build_edges.py`. Includes exact, reconstruction,
  and diacritic-fold matching with POS/id/etymology_number disambiguation.
- **Deduplicate edges**: same source→target pair appears via multiple templates
  (e.g. `ety` + `inh` both pointing to the same etymon). Need a dedup strategy —
  keep all provenance rows or collapse to one edge per (source, target, relation)?
- **Precompute transitive ancestor closures** per entry (user chose edges + closures).
  Watch total DB size vs 20 GB VPS disk (currently 8.3 GB).
- Scope decisions are in `.vibe/SCOPE.md`; coordinate before changing shared schema
  or documentation. Graph-source scans can use `entries.status = 'RELEVANT'` with
  the partial index; target recall needs separate review.
- Flask webapp for exploration

## Webapp (Dec 25 — `app.py`, `templates/`, `static/app.js`)

- Run: `python app.py` → http://127.0.0.1:5000 (DSN env `ETYGRAPH_DSN`, default
  `dbname=etygraph user=postgres`). Flask dev server; use gunicorn on the VPS later.
- `/` search page: global word combobox (HTMX, 1 s debounce, min 3 chars with
  exact-match fallback below that), single language combobox (the pick shows in
  the input itself as "Name (code)"; hidden `#lang-code` inside the form carries
  the submission value; typing in the box clears the pick; focusing with an
  active pick selects the whole label so typing replaces it; clicking the box
  queries with `q=''` via `htmx.ajax` in app.js so the top languages by entry
  count show even when it holds a pick — the `focus` trigger was removed from
  `hx-trigger` to avoid a racing query with the box's current value), languages-of-interest
  multiselect persisted in cookie `loi` (server renders chips from the cookie;
  `static/app.js` manages add/remove — chips are only used for this multi-select).
- Word lookup is **RELEVANT-only, all languages** (user decision): byte-range
  `word >= p AND word < succ(p)` where succ increments the last non-U+10FFFF code
  point (UTF-8 preserves code-point order → exact under C collation, same rewrite
  as LIKE 'p%') → index-only scan on partial `entries_natural_key`, ~0.2 ms.
  Suggestions = distinct words ordered by **edge count DESC** (distinct edges
  touching any of the word's entries, both directions, UNION-deduped; badge shows
  the edge count, tooltip the entry count). Inputs shorter than MIN_WORD_PREFIX
  (3) get only an exact whole-word match (`word = p`, same partial index), so
  short words like "to" (889 edges) / "I" (124) still get a clickable
  confirmation; verified via Flask test_client, incl. /entry click-through.
- `/api/languages`: substring filter on name/code, **RELEVANT languages only**
  (`languages.status = 'RELEVANT'`), ordered `entry_count DESC`, top 20
  (5,162 rows — trivial scan). Same fragment serves both pickers
  (`mode=single|multi` switches the onclick action). `loi` cookie chips also
  skip IRRELEVANT languages.
- `/entry` permalink: natural key `?word=&lang=&pos=&etym=` (any subset,
  RELEVANT only) → 0 matches = not-found page, 1 = details, >1 = disambiguation
  table (language/POS/etym/first gloss, cap 50 + total count). Option links carry
  the full natural key **plus `line`** — `line` wins over other params and fetches
  any status — required because ~110k natural-key groups are duplicated
  (e.g. تنصر/ar/verb/1 ×7, verified). Details page shows a canonical permalink
  box (absolute URL, natural key + line).
- Entry details: word, language, POS/etym/status/line badges, sense glosses,
  etymology-templates table and raw JSON (all from `json`). No graph yet.
- Stack: Bootstrap 5.3.3 + htmx 2.0.4 via pinned jsDelivr CDN; psycopg3 dict_row,
  one connection per request. Verified via curl: disambiguation, true duplicates,
  Unicode (percent-encode test URLs — Git Bash mangles non-ASCII args to native
  programs via cp1252), cookie chips, not-found, redirects, CDN URLs 200.
- Known limits: `loi` cookie ~4 KB (keep the list small); no index on `word`
  alone, so including IRRELEVANT entries in lookups would seq-scan 11.1M rows —
  add an index after the edges build if ever needed. No browser panel available
  in this environment: htmx client behavior verified statically + via endpoints,
  not by clicking.
