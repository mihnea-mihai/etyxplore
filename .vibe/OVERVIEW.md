# etyxplore — Project Overview

Etymology graph explorer. Processes Wiktionary wiktextract data into a queryable
PostgreSQL graph and serves a Flask web app that generates etymology relationship
PDFs via Graphviz.

## What it does

A user enters a word + language and lists their known languages. The app shows
an etymology graph: all ancestors of the word (any language, any depth), plus
descendants of those ancestors in the user's known languages. Output is a
Graphviz PDF download. Every node is clickable in the PDF — it links to the
real Wiktionary page (`https://en.wiktionary.org/wiki/<word>#<Language>`;
reconstructions under `Reconstruction:<Language>/<word>`), via the node URL
attribute emitted by `graph.wiktionary_url()` in `build_dot`.

## Session note — biomass→bios link (RESOLVED, committed)

**Status: COMPLETE.** Edge fixes committed in `bcd5baf`; full edges+closure
rebuild done (edges 10,101,700; closure 7,875,509 rows, `RESULT OK`). The
render-time relabel approach in point 3 was **superseded** by the sânge
session's live up-BFS (commit `be2bc15`): step 5 unfiltered draw kept, step 5b
removed as redundant. End-to-end validated — see bottom of this note.

Three changes were made, all user-approved:

1. **`build_edges.py` — component-role POS filter + dash variants.**
   `ROLE_POS = {"prefix": "prefix", "suffix": "suffix"}`. Refs carrying
   role=prefix/suffix (from `{{prefix}}` arg2 / `{{suffix}}` arg3) now try a
   dash-affixed variant (`bio`→`bio-`, `able`→`-able`) and filter matches to
   the role's POS. Strict: if no role-POS entry exists for any variant, NO
   edge (was: wrong-POS homograph). Fixes ~1.4K distinct wrong-POS prefix refs
   (redirect) and drops ~522 with no prefix entry. New match_types:
   `dash_append` / `dash_prepend`.

2. **`build_edges.py` — Greek tonos-preserving fold.** `fold_greek_tonos()`
   NFD-decomposes, strips all combining marks EXCEPT tonos (U+0301), recomposes
   (NFC). `TONOS_FOLD_CODES = {"grc"}`. Fixes refs like `βῐ́ος` (iota+breve+
   tonos) → entry `βίος` (precomposed tonos). Separate from the strip-all
   `fold_diacritics` (grc deliberately NOT in diacritic_stripping). New
   match_type: `tonos_fold`. `collect_pair_words()` mirrors all variant
   generation for bulk preloading (pass 1 + pass 3a).

3. **`graph.py` — render-time history reproduction (SUPERSEDED by `be2bc15`).**
   Closure TABLE stays affix-filtered (user decision: no recursive closure for
   combining forms). Step 5 drew ALL edges between already-present nodes
   (affix filter removed) — KEPT in `be2bc15`. Step 5b
   (`_relabel_render_ancestors`) relabelled the trigger's upward chain as blue
   ancestors — REMOVED in `be2bc15` as redundant: the sânge session's
   `_up_bfs_ancestors` (live upward BFS over ALL edge types, form_of +
   affix-role included) labels the upward chain directly and is a superset
   walk. See the sânge session note below for the final render design.

**Why biomass didn't link to bios (root causes):** (a) `{{prefix|en|bio|mass}}`
resolved `bio` to the homograph NOUN `bio` not the prefix `bio-`; (b) grc
`βιο-`'s etymon ref `βῐ́ος` (breve+tonos) never matched entry `βίος` (tonos) —
Unicode mismatch, no edge; (c) even with correct edges, the affix-hub filter
kept bio-→biomass and βιο-→bio- out of the traversal graph. All three
addressed above. Validated via `attic/validate_fixes.py`,
`attic/validate_relabel.py`, and `attic/test_biomass_graph.py` (all PASS).

**End-to-end result (rebuilt DB + `be2bc15`):** the chain
`*gʷeyh₃- → βίος → βιο- → bio- → biomass` now renders — bio-/βιο-/βίος appear
as blue ancestors (via up-BFS) and all three chain edges survive
prepare_render. Visible under the default 1000-node cap for langs =
[]/grc/fr; langs=[en] is refused (2660 nodes — the pre-existing huge English
`*gʷeyh₃-` descendant cloud, unrelated to these fixes). Full suite 117/117 OK.

## Current status

**Pipeline: fully built and live.** All 5 stages have been run. The database
is populated and the Flask app serves graphs.

**Live database `etygraph` (~9.5 GB):**

| Table | Rows | Notes |
|---|---:|---|
| `entries` | 11,121,531 | 2,909,138 RELEVANT / 8,212,393 IRRELEVANT |
| `languages` | 5,162 | 2,755 RELEVANT / 2,407 IRRELEVANT; 11 with diacritic_stripping |
| `etymology_templates` | 6,509,434 | From 3,009,471 entries |
| `etymology_template_types` | 1,114 | 143 RELEVANT / 6 IRRELEVANT / 5 METADATA / 960 RARE |
| `edges` | 10,023,149 | 4,576,083 template + 5,447,066 form_of; 66,447 via lang_parent |
| `closure` | 7,767,979 | Max depth 14; 738 MB |

**Web app:** Flask dev server on `127.0.0.1:5000`. Not currently running
(killed by a DB rebuild). Start with `python app.py`.

**Tests:** `test_graph.py` — 101 tests, all passing. Run:
`PYTHONIOENCODING=utf-8 python test_graph.py`

---

## Pipeline (5 stages, independently re-runnable)

```
input/wiktextract.jsonl (25 GB, 11.1M lines, gitignored)
  │
  ├─[1] trim_wiktextract.py          ~7 min   raw → trimmed JSONL
  │       → input/trimmed-wiktextract.jsonl (~2.6 GB, gitignored)
  │
  ├─[2] build_db.py                  ~11 min   trimmed → PostgreSQL base tables
  │       DROPS and recreates DB etygraph (C collation)
  │       Creates: entries, languages, etymology_templates,
  │       etymology_template_types + derives all status flags
  │
  ├─[3] create_edges_table.py        instant   edges table DDL
  │
  ├─[4] build_edges.py               ~21 min   templates → edges
  │       Pass 1: collect unique (lang, word) ref pairs
  │       Bulk:   load candidate entries into memory
  │       Pass 2: resolve template refs → edges
  │       Pass 3: form_of refs → lemma→inflection edges
  │
  └─[5] build_closure.py             ~12 min   edges → transitive closure
          Affix-filtered, form_of-excluded, per-source BFS (min-depth)
          DROPS and recreates closure table
```

### Re-run scope (what a change costs)

| Change | Stages to re-run |
|---|---|
| Trim logic (what fields are kept) | 1→5 (full rebuild) |
| Base schema / status derivation | 2→5 |
| Edge extraction / resolution rules | 3→5 |
| Closure filter / BFS logic | 5 only |
| Graph rendering / trimming | none (restart app) |
| Template type registry | 2→5 (status cascades) |

### Stage details

**[1] `trim_wiktextract.py`** — Reads raw wiktextract JSONL, keeps per line:
`word`, `lang_code`, `lang`, `pos`, `etymology_number`, first 3 `senses`
(`glosses` + `form_of`), `etymology_templates` (without `expansion`).

**[2] `build_db.py`** — One-pass Python parse + COPY into PostgreSQL.
Creates the DB with `LC_COLLATE 'C' LC_CTYPE 'C'` (byte order — Windows
locale collation corrupts btree indexes on multilingual text). Populates
all base tables, then derives:
- `entries.status` = RELEVANT iff any of its templates is RELEVANT
  (via `entry_status.py`)
- `languages.status` = RELEVANT iff ≥1 RELEVANT entry
  (via `language_status.py`)
- `etymology_template_types` registry (via `template_types.py`)
- `languages.diacritic_stripping` flags (via `diacritic_languages.py`)
- Partial index `entries_natural_key` ON (word, lang_code, pos, etymology_number)
  WHERE status='RELEVANT'

**[3] `create_edges_table.py`** — DDL for the `edges` table and its indexes.

**[4] `build_edges.py`** — Resolves etymology template references into edges.
Direction: **source = ascendant** (referenced etymon), **target = descendant**
(entry carrying the template). Two-pass approach for performance at 6.5M
template rows. Handles:
- 18 template families (inh, der, bor, af, suffix, prefix, compound, root,
  surf, ety, etymon, etc.) — see `template_lookup.md`
- Match types: `exact`, `reconstruction` (leading-* removed),
  `diacritic_fold` (NFD strip, flagged languages only),
  `lang_parent:<code>:` (etymology-only language fallback via
  `etymology_only_languages.csv`)
- Disambiguation: inline `<id:...>` hints → POS hint → etymology number →
  source POS match → noun fallback. Ambiguous refs produce NO edge.
- Pass 3: `form_of` edges from senses (lemma → inflection), same-language
  assumption, excluded from closure traversal.

**[5] `build_closure.py`** — Precomputes transitive closure over the
affix-filtered graph. Excludes edges where source has affix POS
(suffix/prefix/interfix/circumfix/infix/combining_form) OR role is affix.
Excludes `form_of` edges entirely. Per-source BFS guarantees min depth.
Result: `closure(source_line_no, target_line_no, depth, source_lang, target_lang)`.

---

## Database schema

Full human-readable docs: **`db_documentation.md`** (regenerate with
`python document_db.py`). Same comments applied as `COMMENT ON` catalog
comments (visible in psql `\d+`).

### `entries`
`line_no` INTEGER PK | `word` TEXT | `lang_code` TEXT | `pos` TEXT |
`etymology_number` TEXT | `json` JSONB | `status` TEXT

- `line_no` is the row identity — the natural key (word, lang_code, pos,
  etymology_number) is NOT unique (~110K duplicate groups)
- `status` = RELEVANT/IRRELEVANT (binary CHECK), drives the partial index
  and UI visibility
- `json` holds the trimmed wiktextract payload

### `languages`
`name` TEXT | `code` TEXT PK | `entry_count` INTEGER |
`diacritic_stripping` BOOLEAN | `status` TEXT

- One row per lang_code observed in entries
- `diacritic_stripping=TRUE` for 11 hand-reviewed languages (ang, ar, be, bg,
  goh, gmh, la, lt, odt, ru, uk) — permits NFD-fold fallback on exact miss
- IRRELEVANT languages excluded from UI dropdowns

### `etymology_templates`
`line_no` INTEGER FK → entries | `name` TEXT | `args` JSONB | `entry_count` INTEGER

- One row per object in each entry's `json->'etymology_templates'` array
- `entry_count` = total rows sharing the same name (denormalized)
- FK to `etymology_template_types(name)`

### `etymology_template_types`
`name` TEXT PK | `status` TEXT (RELEVANT / IRRELEVANT / METADATA / RARE)

- Registry of every distinct template name + `form_of`
- RARE = bottom 1% by cumulative row coverage (960 names, assigned first)
- IRRELEVANT = lateral relations (cog, doublet, ncog, ...) — no edges
- METADATA = display templates (yesno, glossary, etymid, m-g, lit)
- RELEVANT = everything else; only 18 known families generate edges

### `edges`
`id` BIGSERIAL PK | `source_line_no` FK → entries | `target_line_no` FK → entries |
`template_name` FK → etymology_template_types | `relation` TEXT | `role` TEXT |
`match_type` TEXT | `raw_args` JSONB | `raw_target_lang` TEXT |
`raw_target_word` TEXT | `created_at` TIMESTAMP

- Direction: source = ascendant, target = descendant
- `relation` = template name or `:keyword` (inh, bor, af, form_of, ...)
- `role` = component role (base, suffix, prefix, component, root, alternate)
  — stores `''` not NULL for non-component edges
- `match_type` records the resolution rule used
- `raw_*` columns preserve provenance for audit
- CHECK: no self-loops

### `closure`
`source_line_no` FK → entries | `target_line_no` FK → entries |
`depth` SMALLINT | `source_lang` TEXT | `target_lang` TEXT

- Every reachable (ascendant, descendant) pair in the affix-filtered graph
- `depth` = minimum hops (1 = direct edge)
- UNIQUE(source_line_no, target_line_no); indexes on (target_line_no) and
  (source_line_no, target_lang)
- Built from DISTINCT filtered pairs, not raw edge rows

---

## Web app

**Run:** `python app.py` → http://127.0.0.1:5000
**DSN:** `ETYGRAPH_DSN` env, default `dbname=etygraph user=postgres`

### Routes

| Route | Purpose |
|---|---|
| `/` | Search page: word combobox, language picker, languages-of-interest (cookie `loi`) |
| `/entry` | Entry permalink + details. `?line=` wins; else natural-key lookup with disambiguation |
| `/graph` | Serves Graphviz PDF directly. Same entry params + `&langs=<csv>` target languages |
| `/api/words` | HTMX word suggestions (RELEVANT only, ordered by edge count DESC) |
| `/api/languages` | HTMX language options (RELEVANT only, ordered by entry_count DESC) |

### Lookup performance

Word prefix search uses a byte-range (`word >= p AND word < succ(p)`) served
as an index-only scan on the partial `entries_natural_key` index (~0.2 ms).
Inputs shorter than 3 chars get only an exact whole-word match.

### Graph generation (`graph.py`)

**Node set** (`fetch_graph`): trigger + ALL ancestors (from closure) +
descendants of those ancestors in target languages + path nodes (ancestors of
descendants ∩ descendants of ancestors, keeping the subgraph connected through
real edges only).

**Render-time trimming** (`prepare_render`, 7 steps):
1. Same-language edge cuts (except trigger's chain, trigger's downward links,
   grey path→path tissue, and form_of identity links)
2. First-green-per-path pruning (a target-lang node survives only if reachable
   from the trigger's chain through non-green nodes)
2.5. Direct-beats-detour pruning (cut w3→w4 when w1→w2 direct exists and
   w1→w3→w4 is an af+bor detour)
2.6. Same-language derivative pruning (green node with green same-lang parent
   is redundant)
2.7. Neologism-crowding pruning (user decision Dec 26): at a rendered
   grc/la node (flag list: `neologism_languages.py`) with NO rendered
   same-language descendants, same-target-lang green descendants compete
   within chain classes (shortest rendered chain with no inh edge, ≥1
   intermediate, all intermediates one language); shallowest closure depth
   wins, exact ties keep one survivor across different words/chains
   (same-word duplicates and identical-chain ties all stay); cross-class
   greens never compete; the trigger never fires. Needs
   `stats["closure_same_lang"]` + `stats["closure_depths"]` from
   `fetch_graph`. E.g. viață/ro: grc βιωτικός fires, exactly one of
   oxibiotic/prebiotic(ro) survives (en-class tie at d3), biotic(ro)
   (fr chain) stays; grc βίος skipped (rendered grc children) so
   aerobic/biologie/etc. stay. Reference sim: `attic/simulate_final3.py`;
   live check: `attic/verify_step27.py`.
3. Transitive reduction (A→C omitted when A→B→C exists)
4. Foreign-leaf pruning (no leaf outside interested languages, trigger excepted)

**DOT styling** (`build_dot`): gold = trigger, blue = ancestors, green =
target-lang descendants, grey = path nodes. Dashed border = reconstruction.
Dark canvas (#2b2b2b). HTML-like infobox labels (language·pos / word lemma /
gloss). Edge labels show relation names. Node cap: 1000 (env `GRAPH_NODE_CAP`).

**PDF**: `dot -Tpdf` via stdin/stdout pipes, 120s timeout. PDF tab title
injected via pypdf (`word (lang) [langs]`).

---

## Key decisions (the "why")

- **All languages stay** — no language exclusions; relevance is per-entry
  via the template registry, not per-language
- **Templates only** for edge sources (Derived/Related terms sections may
  be added later)
- **Graph view**: all ancestors, then descendants in known languages —
  this surfaces cognates via shared ancestors
- **Known languages**: multi-select, cookie-persisted, no accounts
- **Homographs**: disambiguate first (POS / etymology_number)
- **Reconstructions**: included, marked with dashed borders
- **Precompute aggressively**: edges + closure table built offline;
  runtime queries are fast index lookups, not graph walking
- **Affix filter on traversal only**: the full `edges` table stays
  unfiltered for display/provenance; closure and graph rendering use the
  filtered graph
- **form_of edges excluded from closure**: ~5.4M inflection entries would
  explode the closure; they remain in `edges` for display
- **Ambiguous refs produce no edge**: better to miss an edge than draw a
  wrong one
- **C collation**: never build btree indexes on multilingual text under
  Windows NLS collations
- **Deployment target**: bare-metal VPS (20 GB disk, 1 GB RAM), no Docker,
  Flask + gunicorn + systemd + apt graphviz

---

## Reference documentation

| File | Contents |
|---|---|
| `db_documentation.md` | Auto-generated schema docs (regenerate: `python document_db.py`) |
| `template_analysis.md` | Per-template args schemas with 30 examples each |
| `template_lookup.md` | Resolver guide: template args → (lang_code, word) targets |
| `static/TEST_CASES.md` | User's desired graph behaviors (test cases) |
| `etymology_only_languages.csv` | Etymology-only language → parent code mapping (749 codes) |

## Shared modules

| File | Used by | Purpose |
|---|---|---|
| `entry_status.py` | `build_db.py` | entries.status derivation SQL |
| `language_status.py` | `build_db.py` | languages.status derivation SQL |
| `template_types.py` | `build_db.py` | Template registry classification SQL |
| `diacritic_languages.py` | `build_db.py` | Curated diacritic-stripping language list |
| `neologism_languages.py` | `graph.py` | Curated neologism-prone language flag (grc/la) for render-time step 2.7; render-time only, no pipeline re-run |
| `document_db.py` | standalone | Generates `db_documentation.md` from live DB |

## Key facts

- PostgreSQL 19, service `postgresql-x64-19`, `-D "D:\PSQL DBs"`, port 5432
- Auth: `psql -U postgres` (local trust, no password)
- Python driver: psycopg3 3.3.10
- Windows console is cp1252 → use `PYTHONIOENCODING=utf-8` for non-ASCII output
- Git Bash `/tmp` is NOT shared with native Windows Python — use project-relative paths
- Graphviz: `C:\Program Files\Graphviz\bin\dot.exe` (or set `ETYGRAPH_DOT`)
- pypdf required for PDF title injection (`pip install pypdf`)
- PDF font stack: `graph.GRAPHVIZ_FONT` (env `ETYGRAPH_FONT`), default
  `"Segoe UI, Noto Sans, DejaVu Sans, sans-serif"` — a pango family list
  applied at graph/node/edge level in `build_dot`. Old default `Helvetica`
  (→ Arial on Windows) rendered PIE subscript digits (U+2080–2089), Arabic
  and most non-Latin scripts as hex-box tofu (~21% of the 19k non-ASCII
  chars in RELEVANT entries rendered; new stack ~90%, rest are rare scripts
  needing script-specific Noto fonts). Detect tofu in a PDF: chars drawn
  under a Type3 font (pymupdf rawdict span font starts with "Type3").
  Verification scripts: `attic/font_test*.py`, `attic/char_inventory.py`,
  `attic/char_coverage.py`, `attic/verify_biomass.py`.

## Known limitations

- **Outdated dump**: wiktextract data is from 2026-10-01. Some Wiktionary
  pages have been edited since (e.g. grc χαρτί section added after the dump).
  Re-check data-limited cases after the next dump refresh.
- **Ambiguous refs dropped**: ~744K template refs + ~179K form_of refs are
  ambiguous (multiple candidates, disambiguation failed) and produce no edge.
  Gloss-based disambiguation prototypes are parked in `attic/`.
- **Unresolved refs**: ~1.07M template refs + ~120K form_of refs match no
  entry at all (target word doesn't exist in the dump).
- **cog/doublet templates extract 0 refs**: lateral cognate relations are
  IRRELEVANT by design; their args are not parsed for edges.
- **No index on `word` alone**: including IRRELEVANT entries in lookups
  would seq-scan 11.1M rows. The partial index is RELEVANT-only.
- **1 GB RAM VPS will be tight** for Postgres with a 9.5 GB DB — small
  shared_buffers, rely on indexes.
- **`loi` cookie ~4 KB limit** — keep the languages-of-interest list small.

## Attic

One-time migrations, parked prototypes, and investigation scripts are in
`attic/` — kept for reference, not part of the active pipeline. See
`attic/README.md`.

## In-flight session note — sânge session: live up-BFS (uncommitted WIP)

**Uncommitted: `graph.py` + this section.** Do not commit as orphaned work.

Design decision (user, Dec 26): the upward phase is a LIVE traversal over
the full edges table following EVERY edge type (form_of + affix-role edges
included — "any sort of edge should contribute to going up in the initial
phase"); the precomputed closure table (affix-filtered, form_of-excluded)
is used only for the descendants/relatives phase and path nodes.

Changes in `graph.py`:
- New `_up_bfs_ancestors(cur, trigger, cap)` helper: BFS up over
  `edges` via `edges_target_idx` (incoming edges per node are few; hub
  explosion is downward-only, where closure still applies). Cycle-safe,
  min-depth, cap-checked (provisional stats on early raise).
- `fetch_graph` step 1 now calls it (was: closure lookup). Step 2 skips
  closure-descendants that the up-BFS already reached (they render blue,
  never green — keeps stats/lang_counts coherent).
- Old step 5b (`_relabel_render_ancestors`, biomass WIP) REMOVED as
  redundant: the up-BFS is a superset walk and labels everything already.
- Step 5 (draw all edges among present nodes) kept — now draws form_of
  edges too, which the sânge chain needs.

Validated so far: 8 synthetic tests in `attic/test_up_bfs.py` (PASS);
live DB up-BFS from sânge (510955) = sanguinem d1 → sanguis d2 (form_of,
diacritic_fold) → sangwens d3 → h₁ésh₂r̥ d4 in 4 ms. `test_graph.py`:
108 non-DB tests pass; 9 DB-integration failures are IDENTICAL on
committed bcd5baf (mid-closure-rebuild noise + old-shape pins — need
user's call, biomass session flagged the same).

Status Dec 26 late: COMPLETE and committed. Full fetch_graph + render
validated for sânge (chain h₁ésh₂r̥ → sangwens → sanguis → sanguinem →
sânge renders, form_of edge survives prepare_render) and viață/ro
(86 render nodes vs 81 committed; +5 affix ancestors, all documented
pruning behaviors unchanged). biomass/en was already over the 1000-node
cap pre-change (user decision: accept 413s, cap unchanged). The 6 stale
DB-test pins were recalibrated to the new intended shapes with
history-attributed notes (rebuild delta vs up-BFS delta) — full suite
117/117 OK. Scripts: attic/test_up_bfs.py, attic/validate_up_bfs_e2e.py,
attic/validate_vitata.py, attic/diagnose_pins.py, attic/repro_sanguinem.py.
