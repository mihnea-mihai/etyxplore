# etyxplore — Project Overview

Etymology graph explorer. Processing wiktextract data into a queryable graph.

## Pipeline

1. **`input/wiktextract.jsonl`** — raw wiktextract dump (25 GB, 11,121,531 lines). Gitignored.
2. **`trim_wiktextract.py`** → **`input/trimmed-wiktextract.jsonl`** (~2.3 GB, ~7 min)
   - Keeps: `word`, `lang_code`, `lang`, `pos`, `etymology_number`,
     `senses` (first 3, `glosses` + `form_of` — form_of added Dec 26, see
     "Form_of edges" section below; the coordinated rebuild RAN Dec 26 evening,
     see "Full pipeline rebuild" section above), `etymology_templates` (no `expansion`)
3. **`build_db.py`** → **PostgreSQL DB `etygraph`** (~11 min measured in the Dec 26 evening rebuild — the old "~3 min" figure was stale)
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

## Full pipeline rebuild (Dec 26, evening) — COMPLETED, all verifications passed

Run at user request ("regenerate everything" → full pipeline rebuild), runbook from
"Form_of edges" below; both coordinating sessions had concluded. Each step ran as a
background process with output checked between steps.

1. trim_wiktextract.py — exit 0, ~7 min. input/trimmed-wiktextract.jsonl = 11,121,531
   lines / 2,647,614,943 bytes (old 2.39 GB; growth = kept form_of). Spot-check: line
   3273562 (centenarium) keeps form_of in both senses.
2. build_db.py — exit 0, 652.6 s (~11 min; the "~3 min" in Pipeline above was STALE).
   All built-in sanity checks OK, counts identical to ground truth: entries 11,121,531
   (50,133 NULL word), languages 5,162 rows / 11,071,398 tallied, 11 diacritic flags,
   etymology_templates 6,509,434 (matches json), registry 1,113 names, entries.status
   2,909,138 RELEVANT / 8,212,393 IRRELEVANT, languages.status 2,755 / 2,407. No WARNINGs.
3. create_edges_table.py — ok.
4. build_edges.py — exit 0, 1286.4 s (~21 min). Template edges 4,576,083 + form_of edges
   5,447,066 = TOTAL 10,023,149. form_of refs 5,747,878 = edges + 119,844 unresolved +
   178,969 ambiguous + 1,918 self-loops + 81 duplicate pairs. Template-pass unresolved
   1,073,007 (old 1,145,041), ambiguous 749,209 (old 743,784). 'form_of' registered
   RELEVANT in etymology_template_types by the build (FK requirement).
5. build_closure.py — exit 0, 719.7 s (~12 min), RESULT OK. Audit: affix filter removed
   1,111,983 edge rows (11.1%); form_of_rows=5,447,066 excluded from traversal.
   filtered_pairs=2,538,045 (old 2,487,553; guard [1M, 3,228,687] passed),
   sources=741,627, nodes=2,260,098. Closure 7,767,979 rows (old 7,385,645) / 738 MB /
   max_depth 14 (old 13). Self-verify: depth1 == filtered_pairs, self_pairs=0,
   null_langs=0, witness sampled 261,901 with 0 violations.

Live counts after rebuild (supersede earlier "live counts" below):
- edges 10,023,149 = template 4,576,083 + form_of 5,447,066. Template match_types:
  exact 3,846,642 / reconstruction 366,097 / diacritic_fold 296,036 /
  diacritic_fold_reconstruction 861 — BYTE-IDENTICAL to the pre-rebuild build
  (determinism check passed) — plus 66,447 lang_parent:* edges (101 distinct parent
  codes; top la:exact 17,324, la:diacritic_fold 17,130, fa:exact 9,033, grc:exact 2,729).
  form_of match_types: exact 4,343,467 / diacritic_fold 1,103,539 / reconstruction 60.
- closure 7,767,979 rows / 738 MB / max depth 14. Depth histogram: 1: 2,538,045 /
  2: 2,333,865 / 3: 1,492,228 / 4: 795,377 / 5: 374,827 / 6: 154,688 / 7: 56,029 /
  8: 16,867 / 9: 4,396 / 10: 1,067 / 11: 346 / 12: 193 / 13: 49 / 14: 2.
- DB size 9,494 MB (~9.5 GB of the 20 GB VPS budget; was ~8.5 GB).

Runbook verification:
- centenarium (3273562) form_of edge from centenarius (3273561, la), match_type=
  diacritic_fold, relation=form_of — as predicted. PASS
- 0 form_of leakage into closure: pair (3273561,3273562) absent from closure; EXTRACT_SQL
  excludes template_name='form_of'; depth1 == filtered_pairs. PASS
- test_graph.py: 101 tests, 95 pass / 6 FAIL — all stale DB pins (expected per
  TEST_CASES breadcrumb): cap_refusal_boundary 501→512 & 1072→1079; default_cap_refusal
  1072→1079; energie_detours (83,86)→(87,90); vietui raw nodes 240→250; vitza
  (76,77)→(82,84); graph_too_large page 1072→1079. Pin re-measurement PENDING user
  decision — do not rewrite pins without asking.
- Pin re-measurement DONE (user approved, Dec 26 evening): all pins updated in
  test_graph.py, suite re-run 101/101 OK. New values: mother en+fr+de+la cap=500
  refuses at 512 (was 501), renders 564 at default cap (was 552); quickly en+fr
  1079 (was 1072), quickly fr 190 (was 189), quickly en 1074 (comment, was 1058);
  viețui/ro 250 raw -> 90/95 rendered (was 240 -> 83/87); energie/ro 232 raw ->
  87/90 no-rels -> 59/59 with-rels (was 227 -> 83/86 -> 55/55); viață/ro 82/84
  (was 76/77). Growth attribution verified: rendered-edge growth is form_of /
  lang_parent class (viețui 5+1 pairs, viață 5+1, energie 0+2, cântar 1+7,
  mother 1+3). ONE semantic pin change: viețișoară(ro) flipped from pruned to
  rendered in the viețui test — the rebuild added a form_of edge
  viață(996576) -> viețișoară(10268231) and prepare_render step 1(d) exempts
  form_of identity links from same-lang cuts (user decision Dec 26), so the
  link now survives by design; assertion flipped assertNotIn -> assertIn with
  an explanatory comment. Flagged to user for veto.
- TEST_CASES.md re-check (post-rebuild, programmatic via fetch_graph +
  prepare_render): viață [ro] — vitalitate NOT rendered, vital + viperin
  rendered (case holds). cântar [ro] — centenarium(la, 3273562) and
  centenarius(la, 3273561) BOTH rendered and the form_of edge
  3273561 -> 3273562 is drawn with edge_rels={form_of} (case 1 now passes
  live for the first time; rendered graph 89 nodes vs 67 pre-rebuild);
  cinquecentist(ro) pruned, cinquecento(ro) rendered (case 2 holds).
  carte/hârtie still ignorable (outdated dump).
- Flask :5000: server (PID 8624) was running at rebuild start; DROP ... WITH (FORCE)
  severed its connections and the process is now GONE (no listener). Restart is the
  user's word.

## Schema (etygraph)

Human-readable schema docs: **`db_documentation.md`** (regenerated Dec 26, commit
b4dea41, via `document_db.py`; same comments applied as `COMMENT ON` catalog
comments, visible in psql `\d+`).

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
  - **RARE has first precedence**: the tail names that together cover ≤1% of all
    template rows (bottom 1% by cumulative row coverage; ties kept together via a
    RANGE window in `template_types.py`) are `RARE` and receive no later semantic
    checks (960 names, 64,329 rows = 0.99%)
  - remaining names: lateral `cog`/`doublet` family = `IRRELEVANT` (6);
    `yesno`/`glossary`/`etymid`/`m-g`/`lit` = `METADATA` (5);
    everything else = `RELEVANT` (142) — but only the 18 known families generate
    edges (`build_edges.py extract_refs` returns no refs for unknown names)
  - lateral variants outside the old top 25 (e.g. `ncog`, `noncog`) now classify
    as `IRRELEVANT` instead of staying `RARE`
  - live verified counts: 142 RELEVANT, 6 IRRELEVANT, 5 METADATA, 960 RARE = 1,113
- **edges**: `id` BIGSERIAL PK | `source_line_no` INTEGER FK → entries(line_no) | `target_line_no` INTEGER FK → entries(line_no) | `template_name` TEXT FK → etymology_template_types(name) | `relation` TEXT | `role` TEXT | `match_type` TEXT | `raw_args` JSONB | `raw_target_lang` TEXT | `raw_target_word` TEXT | `created_at` TIMESTAMP
  - **Direction: source = ascendant (referenced etymon/component), target = descendant**
    (the entry carrying the template). Reversed from raw data because graph traversal
    starts from descendants and walks up to ascendants.
  - CHECK constraint `edges_no_self_loop` prevents source = target
  - Indexes: `edges_source_idx`, `edges_target_idx`, `edges_template_idx`, `edges_source_target_idx`
  - `match_type` records the resolution rule: `exact`, `reconstruction` (leading-* removed),
    `diacritic_fold` (NFD combining-mark strip, flagged languages only),
    `diacritic_fold_reconstruction`. (An older build also emitted `_ambiguous` suffixes; the
    current build_edges.py creates NO edges for ambiguous refs — resolve() returns [] — see
    live counts below.)
  - `relation` = template name or `:keyword` from packed refs (e.g. `inh`, `bor`, `afeq`);
    `role` = component role (`base`, `suffix`, `prefix`, `component`, `root`, `alternate`)
  - `raw_args`/`raw_target_lang`/`raw_target_word` preserve provenance for audit
  - Built by **`build_edges.py`** (~21 min measured Dec 26 evening rebuild, incl. form_of pass 3; old figure ~17 min): two-pass approach — Pass 1 collects unique
    (lang_code, word) pairs + source line_nos from all RELEVANT templates; bulk-loads
    matching entries + source POS into memory; Pass 2 streams templates via server-side
    cursor on a read connection while a separate write connection does batched INSERTs
  - Diacritic folding uses `languages.diacritic_stripping` flag (preloaded at build start);
    fold tried only when exact + reconstruction all miss AND target lang is flagged
  - SUPERSEDED Dec 26 evening (see "Full pipeline rebuild" section above for current counts). Pre-rebuild live counts (re-verified via psql after that build completed): **4,509,636 edges** = exact 3,846,642 /
    reconstruction 366,097 / diacritic_fold 296,036 / diacritic_fold_reconstruction 861.
    NO `_ambiguous` rows: build_edges.py (commit d588988, 'Etymology graph edges' session) now drops
    ambiguous refs entirely (no edge created). That session's build summary: **743,784 ambiguous refs**
    (no edges), 1,145,041 unresolved (no match at all). An earlier mid-build psql snapshot read
    3,500,024 rows — partial INSERT batches, not a different build.
  - Historical (superseded build, kept for reference): 6,663,991 edges from 4,659,160 RELEVANT templates
    with `_ambiguous` match_types (exact_ambiguous 2,092,369 etc.); unresolved refs then 1,145,041.
  - Schema DDL in **`create_edges_table.py`**
- **closure**: `source_line_no` INTEGER FK → entries(line_no) | `target_line_no` INTEGER FK → entries(line_no) | `depth` SMALLINT | `source_lang` TEXT | `target_lang` TEXT
  - Transitive **min-depth** closure over the **affix-filtered** graph (see "Closure table (Dec 26)" section): every reachable (ascendant, descendant) pair, `depth` = minimum hops (depth 1 = direct documented edge = "rank 0" of the original proposal). Direction matches edges (source = ascendant, target = descendant).
  - Constraints: `closure_no_self_loop` CHECK, `closure_unique_pair` UNIQUE (source_line_no, target_line_no) — the unique index also serves source-prefix scans
  - Indexes: `closure_target_idx` (target_line_no) for up-walks, `closure_source_lang_idx` (source_line_no, target_lang) for the known-languages relatives query
  - Built by **`build_closure.py`** (~12 min measured Dec 26 evening rebuild; old figure ~13 min, drops/recreates the table). SUPERSEDED live counts (pre-rebuild, Dec 26): **7,385,645 rows / 762 MB**, max depth 13 — current counts in "Full pipeline rebuild" section above

## Database documentation (Dec 26, commit b4dea41)

- **`db_documentation.md`** — human-readable docs for all 6 tables, generated by **`document_db.py`** (~17 s): per-table/per-column role comments, exact row counts + sizes, constraints/indexes, and notable values listed only when a value is >10% of table rows (exact GROUP BY, one seq scan per column; most common value named otherwise). Rerun: `python document_db.py`.
- The same role comments are applied to the DB catalog via `COMMENT ON` (psql `\d+` / `pg_description`); curated texts live in `document_db.py` (TABLE_COMMENTS / COLUMN_COMMENTS).
- Gotcha: **`edges.role` stores `''`, not NULL** — 2,816,195 rows (62.45%), 0 NULLs (build_edges.py default `role: str = ""`). `role IS NOT NULL` filters behave identically (`''` matches no role list/regex).
- Gotcha: **ANALYZE/pg_stats estimates are unreliable on this data** (entries.word distinct estimated 1.5M vs exact 9.2M) — use exact GROUP BY for statistics.

## Closure table (Dec 26) — precomputed transitive closure on the affix-filtered graph

User decisions (round 3): (1) build a closure table (the "rank column on edges" idea, corrected), (2) exclude affix edges via **POS + role combined** filter, (3) keep cyclic edges and dedupe by min depth.

**Why a separate table, not a rank column on `edges`**: edges carries provenance + duplicate pairs (4,509,636 rows vs 3,228,687 distinct pairs); derived rows would pollute provenance queries. Closure is built from DISTINCT filtered pairs.

**Affix filter (the "-er" problem)** — an edge is excluded from the traversal graph when its source entry has affix POS (`suffix, prefix, interfix, circumfix, infix, combining_form`) OR its role is affix (`suffix, prefix, infix, circumfix, interfix`, or regex `^\+(suf|pre|suffix|prefix|infix|affix|af|circumfix|interfix)$`). Neither filter alone suffices (measured): ly/un/non/ness have POS=noun but role=suffix/prefix (caught only by role); -re/-s- have affix POS but af/NULL-component roles (caught only by POS). Audit: **1,107,342 of 4,509,636 edge rows removed (24.6%)** = pos 937,860 + role 186,337 − both 16,855. `relation='af'` deliberately NOT filtered (its NULL-role edges include compounds). The full `edges` table stays unfiltered for display/provenance; closure is built on the filtered graph only. Residual: affix hubs keep 6–10 out-rows each (their role=component/NULL edges, e.g. "ly" analyzed as compound component) — down from ~10k; hubs have 0 in-rows. Verified: ly→quickly = 0 rows.

**Cycles**: 184 mutual pairs, ~6,220 nodes (0.2%) in cyclic regions, from ordinary relations (af/bor/bf/der — back-formations, mutual borrowings; e.g. semantic/semantics/semanticist, hexa-/hex-). NOT from l/m templates — those are absent from this dataset entirely (0 rows in etymology_templates, not in the 1,113-name registry, 0 edges; build_edges.py only processes status='RELEVANT' templates). Handled by min-depth dedupe (per-source BFS seen-set); self-pairs never emitted. If Derived/Related-terms sections are added later (planned), they will create mutual-mention cycles — mark them display-only, non-traversal.

**Build** (`build_closure.py`, ~13 min): audit counts → stream filtered DISTINCT pairs + langs (sanity guard aborts if pair count outside [1M, 3.23M]) → drop/recreate closure → per-source BFS over in-memory adjacency (min depth guaranteed, cycle-safe) → batched COPY (200k rows) → indexes → ANALYZE → self-verification. Filtered graph: **2,487,553 distinct pairs** / 735,014 sources / 2,242,256 nodes (from 3,228,687 unfiltered pairs).

**Result (live, Dec 26)**: 7,385,645 rows, 762 MB total (heap + 3 indexes), max depth 13. Depth histogram — 1: 2,487,553 / 2: 2,223,783 / 3: 1,400,675 / 4: 734,597 / 5: 337,203 / 6: 134,948 / 7: 47,118 / 8: 14,332 / 9: 3,954 / 10: 973 / 11: 307 / 12: 164 / 13: 38. The affix filter also cut closure size ~40% vs the ~12.5M-pair unfiltered estimate. Biggest descendant sets are now PIE roots (dʰeh₁- 15,214; steh₂- 13,855; h₃reǵ- 7,980; ǵenh₁- 7,794; bʰuH- 6,771) — the semantically meaningful hubs.

**Verification (all passed)**:
- depth=1 count == filtered pair count (2,487,553 == 2,487,553); self-pairs = 0; null langs = 0
- witness invariant on 244,381 sampled depth>1 rows (SQL join against a temp filtered-edges table — independent code path from the Python BFS): 0 violations
- independent cross-check: SQL recursive CTE with the filter inlined vs closure depths for 5 sample roots (mother, run, 2 random mid-size, PIE dʰeh₁-): 17,910 pairs compared, **0 depth mismatches, 0 missing, 0 extra**
- chain spot-checks: quickly(88619) → quick(adv)/quykly/cwiculice (d1) → PIE gʷeyh₃- (d2), ly→quickly = 0; mother(17921) → moder/modor/muþraz/méh₂tēr/mōder/mōdēr (d1) → múHtrom (d2); runner(185076) → run noun 34125 (d1, affix/component edge) → rinnan/rinna (d2) → PIE h₃er-/h₃reyH- (d2). Entry-level granularity note: "runner" resolves to run **noun** (34125, 114 out-rows); verb entry 34124 has 0 out-rows (no template references it)
- headline relatives query (ancestors of mother → descendants in 9 known langs): **1.1 ms**, index scans only (closure_target_idx → closure_source_lang_idx), 839 rows

**Runtime query sketches**:
```sql
-- ancestors of X (up), closest first
SELECT source_line_no, source_lang, depth FROM closure WHERE target_line_no = :x ORDER BY depth;
-- descendants of Y (down)
SELECT target_line_no, target_lang, depth FROM closure WHERE source_line_no = :y ORDER BY depth;
-- relatives of X in known languages (SCOPE headline query)
WITH anc AS (SELECT source_line_no FROM closure WHERE target_line_no = :x)
SELECT DISTINCT c.target_line_no, c.target_lang, min(c.depth) AS depth
FROM closure c JOIN anc a ON a.source_line_no = c.source_line_no
WHERE c.target_lang = ANY(:known_langs)
GROUP BY c.target_line_no, c.target_lang ORDER BY depth;
```

**Other graph measurements (Dec 26 probes)**: unfiltered distinct pairs 3,228,687; 756,999 sources / 2,044,354 targets; max in-degree 33 (up-branching tiny), max out-degree 10,167, avg 5.96; only 171 nodes have ≥1000 children, 3,036 have ≥100; 304,106 root nodes (no incoming edges); unfiltered full-closure estimate ≈ 12.5M pairs (top-30 hubs measured exactly: 179,870 descendants combined; random-source mean 16.3 descendants, typical depth ≤ 8); top-15 unfiltered hubs all affix-like (ly, un, -re, -s-, non, -mente, ness, -ness, -n-, -inen, -owy, -ny, -o-, -mento). Probe script closure_estimate.py deleted after use.

**Disk**: DB was 7,773 MB before closure; +762 MB → **~8.5 GB of the 20 GB VPS budget**. After the Dec 26 evening rebuild (form_of edges added): **9,494 MB (~9.5 GB)**.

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
- `entries.status`: 2,909,138 RELEVANT / 8,212,393 IRRELEVANT (bottom-1% RARE
  migration via `migrate_template_types.py`, +237,770 newly RELEVANT); full
  LEFT JOIN comparison found 0 mismatches and 0 invalid/NULL statuses
- `languages.status`: 2,755 RELEVANT / 2,407 IRRELEVANT (+21 from the same
  migration, 0 mismatches vs distinct relevant lang_codes); UI re-verified via
  Flask test_client after the migration — `/`, `/api/languages`, `/api/words`
  all 200; `pond` (line 153, RELEVANT via `clipping` alone) now offered by word
  search and its `/entry` page shows the `clipping` template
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
  references, POS/etymology disambiguation, and unresolved-reference reporting; **section 9**
  specs the 26 newly-RELEVANT templates (top 25 + `clipping`) with verified arg→target
  mappings for future `build_edges.py` support. Reconstructions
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

- ~~Build etymology graph edges~~ **DONE** (Dec 25, rebuilt by 'Etymology graph edges'
  session, commit d588988): `edges` table now holds **4,509,636 clean edges** via
  `build_edges.py` (exact / reconstruction / diacritic-fold matching with
  POS/id/etymology_number disambiguation). Ambiguous refs now produce ZERO edges:
  743,784 ambiguous, 1,145,041 unresolved.
- **Deduplicate edges**: same source→target pair appears via multiple templates
  (e.g. `ety` + `inh` both pointing to the same etymon). Need a dedup strategy —
  keep all provenance rows or collapse to one edge per (source, target, relation)?
- ~~Precompute transitive ancestor closures~~ **DONE** (Dec 26): `closure` table — 7,385,645 rows / 762 MB, min-depth, built on the affix-filtered graph by `build_closure.py`; see "Closure table (Dec 26)" section. DB now ~8.5 GB of the 20 GB VPS disk.
- ~~Wire closure queries into the Flask app~~ **DONE** (Dec 26, commits a3aa889 +
  2fc7a56): `/graph` permalink serves Graphviz PDFs directly — see "Graph generation"
  section below.
- ~~Language-internal derivations should not count~~ **DONE** (Dec 26, render-time
  trimming in `graph.prepare_render` — first-green-per-path + same-lang cuts;
  see "Graph generation" section and `.vibe/SCOPE.md` "Graph view refinements").
- ~~Flask webapp for exploration~~ **DONE** (Dec 25–26): search, entry permalinks,
  loi cookie, dark theme, graph PDFs.
- Scope decisions are in `.vibe/SCOPE.md`; coordinate before changing shared schema
  or documentation. Graph-source scans can use `entries.status = 'RELEVANT'` with
  the partial index; target recall needs separate review.
- **PARKED (user decision, Dec 26): gloss-based disambiguation** of the 743,784 ambiguous
  refs — prototypes committed, see "Gloss disambiguation prototypes" section below.
  Resume options only if the user revives the thread: (a) holdout eval — mask the explicit
  hints on build-resolved refs and check whether gloss scoring recovers the known answer
  (free precision estimate, no labeling); (b) hand-label a random ~150-case sample from
  `gloss_upgrades_rescore_output.csv` for a ±8% precision estimate. Do not continue
  without the user reviving the thread.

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
  IRRELEVANT templates (per `etymology_template_types` registry) are filtered
  out of the templates table in `render_entry()` (commit 8a874dc); a muted
  note shows the hidden count. Raw JSON still shows everything.
- Stack: Bootstrap 5.3.3 + htmx 2.0.4 via pinned jsDelivr CDN; psycopg3 dict_row,
  one connection per request. Verified via curl: disambiguation, true duplicates,
  Unicode (percent-encode test URLs — Git Bash mangles non-ASCII args to native
  programs via cp1252), cookie chips, not-found, redirects, CDN URLs 200.
- Known limits: `loi` cookie ~4 KB (keep the list small); no index on `word`
  alone, so including IRRELEVANT entries in lookups would seq-scan 11.1M rows —
  add an index after the edges build if ever needed. No browser panel available
  in this environment: htmx client behavior verified statically + via endpoints,
  not by clicking.
- Dark theme (Dec 26): `static/dark.css` linked from `base.html` (one `<link>` line) —
  pure CSS `@media (prefers-color-scheme: dark)` mirroring Bootstrap 5.3.3's own
  `[data-bs-theme="dark"]` variable set (extracted verbatim from the pinned CDN build)
  + navbar/btn-close rules + overrides re-mapping the hardcoded `bg-light`/`bg-white`/
  `text-bg-light` utilities in templates — no other template edits, light mode untouched,
  no JS toggle. Caveats learned: Jinja caches templates per process (a running server
  needs a restart for template changes; static files are read from disk per request), and
  Windows SO_REUSEADDR lets two `python app.py` processes LISTEN on :5000 simultaneously,
  serving mixed old/new templates — check `netstat -ano | grep :5000` (LISTENING) before
  assuming a restart took effect.

## Graph generation (Dec 26 — `graph.py`, `/graph` permalink; commits a3aa889, 2fc7a56)

- **`/graph` serves the Graphviz PDF directly** (`application/pdf`, inline;
  filename `etyxplore-<word>.pdf`). Entry params mirror `/entry` (`line=` wins;
  else word/lang/pos/etym natural-key lookup, disambiguation page links carry
  `line=` + `langs=` so permalinks are self-contained) plus `&langs=<csv>` target
  languages. Language resolution: URL param → loi cookie → entry's own language.
  30 s `statement_timeout` on graph queries; invalid langs → 400 page.
- **Node set** (`graph.fetch_graph`): trigger + ALL ancestors (closure
  `target_line_no = X`) + descendants of those ancestors in target languages
  (closure `source_line_no = ANY(ancestors) AND target_lang = ANY(langs)`) +
  **path nodes** = (ancestors of descendants) ∩ (descendants of ancestors), so the
  induced subgraph stays connected through real affix-filtered edges only (user
  chose greyed path nodes over dashed shortcut edges). Connectivity verified by
  BFS test on live data. Role precedence: trigger > ancestor > descendant > path.
- **DOT styling** (`graph.build_dot`): gold = trigger (highlighted), blue =
  ancestors, green = target-language descendants, grey = path nodes, dashed
  border = reconstruction (`*`-word or `-pro` lang code). Caption + legend at
  bottom, rankdir=TB. Canvas dark grey `#2b2b2b`, arrows very light grey
  `#d3d3d3`, caption font `#bfbfbf` so it stays readable (user decision, Dec 26).
- **Word infobox labels** (user decisions, Dec 26): nodes use Graphviz HTML-like
  labels (`label=<<TABLE>…</TABLE>>` inside the usual filled/rounded box, so
  role colors and dashed reconstruction borders are unchanged), three rows:
  (1) `Lang · pos` normal 11pt — language NAME only, no code (user decision,
  Dec 26; code remains only as fallback when an entry has no lang name),
  (2) word lemma 16pt bold with the
  etymology number appended as a `<SUP>` superscript when present, (3) gloss
  9pt italic. Gloss = first gloss of each of the first 3 senses, `"; "`-joined
  and numbered `1. …; 2. …; 3. …` when several, bare when single
  (`_concat_glosses`, built in Python in `fetch_graph` from `e.json->'senses'`);
  then whitespace-collapsed, hard-truncated to 120 chars via `...` ellipsis,
  force-wrapped every 30 chars (`_gloss_lines`, constants
  `GLOSS_MAX_CHARS`/`GLOSS_WRAP_CHARS`). Measured query-time cost of fetching
  the senses JSONB + concatenating: ~2-5 ms on a 552-node graph (min 2.6 ms
  without vs 4.9 ms with), 0.5 ms Python for 552 nodes → negligible at the
  1000-node cap, so NO extra `gloss` column was added (user's condition); a
  column migration remains an option if other consumers need it. Path-role
  greying is applied via `<FONT COLOR="#8c8c8c">` because node-level fontcolor
  does not style HTML-like labels. Verified visually via PNG render: mother/fr
  80 nodes, fully connected, numbered glosses + etym superscripts rendering.
- **Edges**: direct edges within the node set from the same affix-filtered graph
  the closure was built from — filter constants copied from `build_closure.py`
  (keep in sync; it is not importable, runs main() at module level). Note:
  `edges.role` stores `''` not NULL (2.8M rows) — filter behaves identically.
  Since the detour-pruning decision the query also selects `ed.relation` into
  `stats["edge_rels"]` = {(source, target): frozenset(relations)} — feeds
  prepare_render step 2.5 via build_dot; app.py untouched.
- **Edge labels on arrows** (user decision, Dec 26): every drawn arrow carries
  its relation name(s) as a Graphviz edge label — raw `edges.relation` values
  (`inh`, `bor`, `der`, `af`, …; user chose raw names over readable expansions)
  from `stats["edge_rels"]`, sorted and '+'-joined when a pair carries several
  (e.g. `af+suf`; ~3.4% of all edge pairs are multi-relation), DOT-escaped via
  `_esc`. Edge-default styling extended with `fontname="Helvetica",
  fontsize=9, fontcolor="#bfbfbf"` — the default black 14pt label text would be
  invisible on the dark canvas. Edges without relation info (callers lacking
  `edge_rels`) stay bare, backward compatible. Verified: mother/fr DOT 52/52
  drawn edges labeled, PNG render legible; `TestEdgeLabels` (7 tests).
- **Node cap**: `GRAPH_NODE_CAP` env, default **1000** (raised from 500 on user
  decision after measuring PIE-root hubs). Over cap → 413 HTML page with
  per-language descendant counts. Measured (rendered nodes incl. path nodes):
  mother/en+fr = 466, mother/en+fr+de+la = 552, quickly/fr = 189,
  quickly/en = 1058 (refused at 1000), quickly/en+fr = 1072 (refused).
- **Transitive reduction** (user decision, Dec 26): `graph.transitive_reduction()`
  omits shortcut edges — A->C is not rendered when A->B->C exists. Reachability
  between all node pairs is preserved. DAGs take a fast bitset path (reverse
  topo, children tried biggest-reach first); cyclic graphs go through SCC
  condensation + per-candidate BFS re-check that never traverses the edge
  itself (mutual pairs keep both edges). Measured: mother/fr
  101->81 edges, mother/en+fr 538->476, mother/en+fr+de+la 636->564,
  quickly/fr 252->202 — all in ms, reachability verified equal before/after.
- **Render-time trimming** (user decisions Dec 26): `graph.prepare_render()`,
  called inside `build_dot` (route untouched; fetch_graph only adds the
  edge-relation provenance column for step 2.5).
  (1) Same-language edges cut except: trigger's upward chain (both endpoints
  ancestors/trigger), trigger's downward links, and grey connective tissue
  (path→path same-lang edges). (2) First-green-per-path node pruning: a green
  (target-language descendant) node survives only if some path from the
  trigger's chain reaches it through non-green nodes only; then undirected
  connectivity prune from the trigger. (2.5) **Direct-beats-detour pruning**
  (user decision, Dec 26, this session; `_prune_detours`, literal af/bor
  variant): on the living graph, a triangle w1(l1) -af-> w3(l1) [same-lang,
  relation 'af'], w1 -bor-> w2(l2) [direct into target lang], w3 -bor-> w4(l2)
  [detour into the same l2] means w4 is just the borrowing of an l1-internal
  derivative of a word whose own l2 borrowing is already shown → cut w3->w4,
  and w1->w3 when w3 dangles without them (fixpoint, so chained detours lose
  intermediate grey nodes; w3's non-detour children keep their route). w1/w3
  must be ancestor/path (never green/trigger), w4 a green descendant, w2 a
  green descendant or the trigger in w4's language; needs stats["edge_rels"].
  **Supersedes the earlier pin** that biologic(ro)/microbiologie(ro) survive
  via French chains — user decision this session: "biologic to go away is
  fine — we have biologie (fr) > biologie (ro) anyway which is one step closer
  to the original French and provides enough insights for this family".
  Accepted collateral (no structural signal — POS/substring/gloss — separates
  these from inorganic): semantically distinct derivatives are pruned when
  their base is shown directly (antibiotic(ro) via biotic(ro), materia(en)
  via mater(en), microbiologie(ro) via biologie(ro)). (3) Transitive
  reduction on the final graph. (4) **Foreign-leaf pruning** (user decision,
  Dec 26, this session; `_prune_foreign_leaves`): after all other trimming no
  leaf node (out-degree 0) remains whose lang_code is not one of the
  interested languages — the trigger excepted. Removal iterates to a
  fixpoint (dropping a leaf can turn its parent into a leaf) and re-runs the
  undirected connectivity prune (dropping a leaf can strand a node whose only
  link ran through it). lang_codes is threaded from build_dot; direct callers
  without it infer the set from descendant-role nodes (fetch_graph creates
  those only in interested languages; empty set → step skipped). Reported
  bug: vivacité(fr) dangled as a final node in the viață/ro graph (only ro
  interested), keeping only incoming edges after the earlier cuts; removing
  it cascaded to vivacitas(la). Pinned: viețui/ro 240 raw → 139/144 without
  the detour rule → 93/98 with it → **91/95** with step 4
  (test_prepare_render_vietui); viață/ro 90/94 → **88/91**
  (test_prepare_render_vitza_no_foreign_leaves); energie/ro 227 raw → 83/86 →
  **67/70** unchanged (test_prepare_render_energie_detours: inorganic,
  interorganic, alergic, antialergic, entropic, orgasmic, orgiac, ergonomist
  + grey parents removed; organic, organicitate, bioenergie, organism,
  alergen kept — alergen survives because its same-lang step is 'blend', not
  'af'); mother/en+fr 152 → 148. mother/fr and quickly/fr unchanged. Cap
  stays pre-trim (user choice).
- **PDF**: `dot -Tpdf` over stdin/stdout pipes, 120 s timeout; binary via
  `ETYGRAPH_DOT` env → PATH → common paths (here:
  `C:\Program Files\Graphviz\bin\dot.exe`, Graphviz 16.1.3; VPS: apt graphviz).
- **PDF tab title** (user decision, Dec 26): the browser tab shows
  `word (lang_code) [lang_codes]` — target languages comma-separated inside
  the brackets — e.g. `mother (en) [fr, de]`. Browsers take a PDF's tab title
  from its internal `/Title` metadata (the Content-Disposition filename has
  NO effect on it), and graphviz emits no document metadata at all, so
  without injection the tab fell back to the URL path (`graph`).
  `graph.graph_title()` builds the string; `graph.set_pdf_title()` injects it
  via **pypdf** (NEW dependency: `pip install pypdf`, also needed on the VPS;
  re-serializes the document — content verified unchanged via identical text
  extraction, page count and MediaBox; non-ASCII words round-trip as
  UTF-16BE). The route degrades to the untitled PDF with a logged warning if
  injection ever fails. Verified over real HTTP (curl + pypdf readback:
  `mother (en) [fr]`, `mother (en) [fr, de]`) and in the suite
  (`TestGraphTitle`, `TestSetPdfTitle`, `TestRoutes.test_graph_pdf_tab_title`).
- **Full-bleed PDF background** (user decision, Dec 26): root graph gets
  `pad="0"` + `margin="0"`. Graphviz leaves the pad area unpainted AND adds a
  default 36pt page margin in paginated formats (PDF) — both rendered as white
  borders around the `#2b2b2b` canvas; `pad="0"` alone is NOT enough. Verified
  by decompressing the PDF streams (`_verify_pdf_bg.py`, untracked scratch):
  grey bg fill rect == MediaBox exactly (before: rect at offset (36,36) inside
  a larger page).
- **Entry page** shows a self-contained graph permalink built from the loi cookie
  (falls back to the entry's own language).
- **Tests**: `test_graph.py`, 91 tests — run `PYTHONIOENCODING=utf-8 python
  test_graph.py`. Covers escaping, gloss concatenation/numbering
  (`TestConcatGlosses`), gloss truncation/wrapping
  (`TestGlossLines`), infobox HTML label structure incl. etym superscript
  (`TestNodeLabel`), DOT styles, PDF magic, PDF tab title
  (`TestGraphTitle` format, `TestSetPdfTitle` metadata round-trip incl.
  Unicode + content preservation), DB integration
  (connectivity BFS over drawn edges, role invariants, cap boundaries at
  501/552/1072 nodes), detour pruning (`TestDetourPruning` synthetic
  triangles; pinned energie/ro 67/70, viețui/ro 91/95 and viață/ro 88/91
  integration tests), foreign-leaf pruning (`TestForeignLeafPruning`, 8
  synthetic cases incl. fixpoint cascade, trigger exemption, interested-
  language leaf kept, lang_codes inference, stranding connectivity re-prune),
  Flask test_client routes (PDF direct, 413, 400 invalid
  langs, 404 missing line, decisive cookie-fallback via cap boundary, URL param
  wins over cookie, /entry regressions). Verified visually via PNG render:
  mother/fr = 80 nodes (7 ancestors, 49 fr descendants, 23 path, 8
  reconstructions), fully connected.
- **Running server caveat**: a `python app.py` process started before these
  commits serves the OLD code — restart it (check `netstat -ano | grep :5000`
  first, see Webapp section) to get `/graph`.

## Gloss disambiguation prototypes (token containment) — **PARKED** (user decision, Dec 26)

- **`gloss_containment_demo.py`** + eval output `gloss_containment_demo_output.csv`: samples RELEVANT templates (TABLESAMPLE 1%, 5,000 rows),
  re-runs the build_edges resolution logic in miniature (imports EntryLookup/extract_refs/
  fold_diacritics; one TEMP-table hash join for candidates, ~28 s total), collects refs that
  remain AMBIGUOUS, then scores each candidate's glosses against hint glosses (descendant's own
  senses + args t/gloss/gloss1/gloss2/lit + inline id hint) via token containment
  |tokens(H) ∩ tokens(G)| / |tokens(H)| (lowercased alnum tokens, small English stoplist).
- Sample run: 6,943 refs → 4,908 resolved / **769 ambiguous (11%)** / 1,266 unresolved.
  Of the 769: 766 had hint tokens, 228 unique argmax > 0, 118 "confident" (score ≥ 0.5,
  margin ≥ 0.3). Caution: separation ≠ correctness — observed confident WRONG picks
  (e.g. id-hint "verb" matching a boilerplate "transitive verb" gloss).
- Failure modes observed: inflection/"form of" boilerplate glosses never match meaning hints;
  morphological variants (related/relating) miss without stemming; stopword removal can delete
  the very matching word ("not"); zero-overlap semantic pairs need embeddings.
- The ambiguous population is now measured, not extrapolated: **743,784 refs** (sibling
  'Etymology graph edges' session build summary, commit d588988) — the population a
  gloss-based disambiguation step would act on. This session's 11% sample rate is consistent.
- **`gloss_upgrades_rescore.py`** + `gloss_upgrades_rescore_output.csv`: re-scores the
  same 769 cases with a method ladder (M0…M7); IDF from a 54k-entry TABLESAMPLE (REPEATABLE 42).
  M0 reproduction vs baseline CSV: 1983/1983 candidate scores match. Metrics (unique argmax /
  confident / all-zero, over 769): M0 228/118/514 → M1 +stemming 247/132/484 → **M3 (stemming +
  minimal function-word stoplist, unweighted) 257/134/466 — recommended: 228/228 baseline unique
  picks preserved (zero regressions), same score scale, dependency-free**. Rejected: dropping the
  stoplist (M2: function-word noise, uniq inflated to 372 but medTop 0.239 vs 0.500); IDF (M4/M7:
  only ~4 pick changes, rescales scores so fixed thresholds need recalibration, adds corpus
  dependency); boilerplate "form of" candidate-gloss filter even start-anchored (M6/M7: zeroes
  relevant participle/inflection glosses when the hint itself is inflectional, e.g. '-ido' →
  la:-itus picked 'Used to form adjectives' over the correct participle ending). Stemming wins
  observed: pulled/pulling, grinding/grind. Caveat: metrics measure separation/stability, NOT
  correctness — hand-labeling a sample is still needed to measure precision.
- Status: prototypes + eval CSVs committed together with this OVERVIEW update (see git log);
  the web-UI session's 'Dark theme (Dec 26)' bullet (Webapp section above) rode along in the
  same commit per their request. Thread parked by user decision — resume only if revived;
  see Next steps for the two resume options (holdout eval / hand-labeling).

## Form_of edges (Dec 26 — scripts committed d56a459, pipeline RUN Dec 26 evening — see "Full pipeline rebuild" section above)

Session: "Centenarium JSONL lookup" (this session). Coordinates with the
"TEST_CASES.md graph issues" session (their case 3 = centenarium belongs to
THIS session; their cases 1/2/4 are render-time graph.py work). User
decisions (Dec 26): modify scripts first; full DB rebuild only after BOTH
sessions signal done; form_of edges EXCLUDED from closure traversal;
default edge shape approved.

**Changes made (committed as d56a459)**:
- `trim_wiktextract.py`: `trim_senses` keeps `glosses` + `form_of` per sense
  (first 3 senses); a sense with only form_of (no glosses) now survives.
- `build_edges.py`: new pass 3 after the template passes. Pass 3a collects
  unique (lang_code, lemma_word) pairs from entries whose trimmed senses
  match `json->'senses' @> '[{"form_of": []}]'` (prefilter semantics
  verified in psql). Bulk-loads candidates into the SAME EntryLookup (with
  a double-load guard so template-loaded entries aren't duplicated into
  false ambiguity). Pass 3b re-streams, resolves each
  senses[k].form_of[k].word via the existing resolve() (same-language
  assumption; diacritic-fold + reconstruction fallbacks; the inflection
  entry's POS as disambiguation hint), inserts DESCENDING edges
  source=lemma → target=current entry. template_name='form_of' (registered
  RELEVANT in etymology_template_types at build start — FK requirement;
  build_db.py's registry only covers distinct template names),
  relation='form_of', role='', raw_args=form_of object. Ambiguous → no
  edge; self-loops skipped; ≤1 edge per (entry, lemma).
- `build_closure.py`: EXTRACT_SQL excludes `template_name <> 'form_of'`;
  audit prints the form_of row count. graph.py NOT touched (other
  session's file) — its direct-edge query will draw form_of edges when
  both endpoints are in the node set; prepare_render treatment of
  relation='form_of' is their call (flagged in the coordination message).

**Verified before pipeline**: all 3 scripts compile; on the real
centenarium raw line (3273562) trim keeps form_of in both senses,
extract_form_of_pairs yields exactly [('centēnārius', {'word': ...})]
(deduped across the 2 senses), fold_diacritics('centēnārius') =
'centenarius' (la is flagged → diacritic_fold match expected).

**Raw-dump probe results** (`_scan_formof.py`, deleted after use):
5,727,709 lines (52%) contain form_of; 6,523,353 form_of objects;
**0 non-array form_of values; 0 objects without 'word'** — the @>
prefilter and the extractor miss nothing.

**Pipeline when both sessions are done** (each as a background process) — **DONE Dec 26 evening, results in "Full pipeline rebuild" section above**:
`trim_wiktextract.py` (~7-10 min) → `build_db.py` (~3 min, DROP DATABASE —
destroys edges/closure) → `create_edges_table.py` → `build_edges.py`
(~17 min + form_of pass) → `build_closure.py` (~13 min). Then verify:
centenarium (line 3273562) has a form_of edge from the centenarius lemma
(expect match_type=diacritic_fold), closure contains 0 form_of-derived
pairs, edge/closure counts vs the build_closure sanity guard, Flask app
sanity (restart the running server first — see Webapp caveat).

**Note**: entries.status is NOT changed by form_of edges (derived from
etymology_templates only) — inflection entries stay IRRELEVANT, so
RELEVANT-only word search still won't surface them. Out of scope; revive
if wanted.

**Status at session conclusion** (user said "conclude", Dec 26):
- Scripts committed as **d56a459** + this OVERVIEW update. Coordination
  with the TEST_CASES.md session complete on this side: they own
  graph.py/test_graph.py (left uncommitted for them to commit); they
  implemented the prepare_render step-1 exemption for relation='form_of'
  (same-lang cuts) + TestFormOfEdges, 97 tests OK; user decision: **NO
  foreign-leaf exemption** for form_of-only leaves.
- **Pipeline still NOT run** at that point — blocked on their done-signal (they await
  the user's viață/viperin/vitalitate pruning-rule decision). SUPERSEDED: the rebuild
  RAN Dec 26 evening (see "Full pipeline rebuild" section above); whoever re-runs it
  later: use the runbook above ("Pipeline when both sessions are done"), then the
  verification list in the same section. After the
  rebuild, the TEST_CASES session re-verifies DB-integration tests and
  the TEST_CASES.md graphs; the :5000 server needs a restart (user's
  word) before it serves the new graph.py.

## TEST_CASES.md session breadcrumb (Dec 26, later same day)

All four static/TEST_CASES.md items resolved (user decisions in parentheses):

1. viață [ro] viperin — **kept rendered** (user: "keep viperin"; case closed,
   no rule needed — viperin has no same-lang ro parent).
2. viață [ro] vitalitate — **pruned because of vital(ro)** via new
   prepare_render **step 2.6** (`_prune_same_lang_derivatives`): a green node
   whose same-lang parent is also a rendered green node is redundant.
   Uniform per user decision — also prunes supraviețui/multivitamină/
   criobiologie/decanat/materialism/organic/organism/organicitate etc.
   (user saw the full list incl. the organic conflict with the old
   "direct borrowings survive" pin and chose uniform). form_of edges exempt;
   gated on edge_rels like step 2.5; runs after detours; fixpoint chain
   collapse; connectivity re-prune.
3. cântar [ro] centenarium→centenarius — handled by the form_of session
   (commit d56a459: lemma→inflection edges, excluded from closure); this
   session added the **step-1 exemption keeping relation='form_of' edges
   from same-lang cuts** so the link stays visible + TestFormOfEdges.
   User decision (relayed): NO foreign-leaf exemption for form_of-only leaves.
4. cântar [ro] cinquecentist — **pruned** via step 2.5 cross-lang relation
   family **BORROW_RELS={bor,ubor,lbor}** (was literal 'bor'; same-lang step
   stays literal 'af'). Mother/fr collateral (matricule, métropolitain
   chains) accepted by user.

State: graph.py + test_graph.py + build_edges.py + etymology_only_languages.csv
**committed at session conclusion** (Dec 26, see git log; static/TEST_CASES.md
left untracked as the user's file). 101 tests OK; pins updated: viețui/ro 83/87, energie/ro
no-rels 83/86 (unchanged) / with-rels 55/55, viață/ro 76/77; verified via
real PDF renders (viață [ro] 76 nodes: viperin/viperă/vital rendered,
vitalitate pruned; cântar [ro] 67 nodes: cinquecentist pruned, cinquecento
rendered). **After the form_of rebuild these DB pins must be re-measured**
(edges/closure change) and the TEST_CASES graphs re-checked; restart the
:5000 server (user's word) to serve the new graph.py. STATUS Dec 26 evening: rebuild
ran (see "Full pipeline rebuild" above); pins re-measured and updated Dec 26
evening (suite 101/101 OK) and TEST_CASES graphs re-checked — see rebuild
section; the
:5000 server is DOWN (killed by the FORCE drop) — restart is the user's word (user
said they will restart it themselves). The rebuild itself is
independent of these render-time changes — runbook in "Form_of edges" above;
the form_of session has concluded, so whoever runs it uses that runbook.

### Etymology-only language parent mapping (later same session)

User pointed at Wiktionary:List of languages/special#Etymology-only_languages
(Module:etymology_languages/data): etymology-only codes (gkm, grc-koi,
la-med, … — 749 codes) have no entries in the dump; their words live under
the parent full language. Saved as **etymology_only_languages.csv** (repo
root, committable; columns code,name,parent_code,ancestors_code; parsed from
the module wikitext with a brace/comment-aware parser, validated against the
raw module). Wired into **build_edges.py** (committed together with this
session's graph.py changes; sits on top of the form_of session's committed
d56a459): `PARENT_CODE` + `parent_chain()`
loaded from the CSV; `EntryLookup.resolve` now walks [own code] + parent
chain nearest-first (`_resolve_in_code` per code, ambiguity policy
preserved, parent hits labelled `lang_parent:<code>:...` in match_type);
pass-1 pair collection also collects parent-code pairs so the bulk lookup
contains the parent entries. Parked prototypes inherit via
`from build_edges import EntryLookup, ...`. Measured on a 2% TABLESAMPLE:
2.1% of refs use etym-only codes, 0% resolve today, **36.7% of those newly
resolve** via parents (la-lat→la, fa-cls→fa, gkm→grc, grc-koi→grc …;
~60k edges extrapolated). Takes effect at the pending rebuild. NOTE:
carte/hârtie (TEST_CASES) still does NOT resolve — grc has no
χαρτί/χαρτίον entries either; that case remains data-limited (user was
informed; doublet route explicitly dropped by user).

### hârtie/χαρτί re-investigation (later session, Dec 26) — user decision: LEAVE AS-IS
Precise blocker (verified by running extract_refs + EntryLookup.resolve
directly, script kept at input/test_kharti.py):
- The ONLY entry with word=χαρτί is **el:χαρτί, line 354784** (noun, gloss
  "paper"); its own inh refs (gkm:χαρτί, grc-koi:χαρτίον) are unresolvable.
  No grc χαρτί/χαρτίον, no gkm entries at all; grc has χάρτης (966768).
- ro hârtie = line 1284302; its ety tree template `:bor cu:харътиꙗ<…>
  <ety:uder<gkm:χαρτί>>` extracts BOTH refs fine (cu:харътиꙗ rel=bor,
  gkm:χαρτί rel=uder) — extraction is NOT the problem.
- Resolution fails both hops: no cu:харътиꙗ entry; gkm parent chain is
  [grc] only and the χαρτί entry lives under el (not in chain).
  resolve(gkm:χαρτί)=[] vs resolve(el:χαρτί)=[(354784,'exact')].
- hârtie currently has 0 ancestor edges (only descendants hârtiuță etc.).
- Also noted: cog/doublet templates extract 0 refs (bg/mk/sh/rup cognates,
  ro:carte doublet never become edges); live edges table has 0 lang_parent
  matches (parent-chain resolution not yet in effect — pending rebuild).
- Options offered (add el to gkm chain / curated edge / leave as-is):
  **user chose leave as-is.** Do not re-open without new data.

### UPDATE (same day, later): raw-dump grep — NEW DATA, re-opened by user
User saw the live Wiktionary page χαρτί showing BOTH ==Ancient Greek== and
==Greek== sections. Grepped the raw 25 GB dump (input/raw_khart_grep.txt,
parser input/parse_khart_grep.py):
- 596 raw lines contain χαρτ/χάρτ/χάρτ; 129 are entries whose own word
  contains it; **exactly ONE entry with word=χαρτί: raw line 354784,
  lang_code=el**. NO grc χαρτί line exists anywhere in the raw dump.
- **χαρτίον: zero entries** (DB and raw dump). It appears only as a
  reference in 3 raw lines: 354784 (el χαρτί: `inh el grc-koi χαρτίον`),
  966768 (grc χάρτης), 1526900 (hu hártya: `cog grc-koi χαρτίον`).
  grc-koi parent is grc; grc has no χαρτίον → unresolvable, same class as
  gkm:χαρτί.
- Raw-dump line numbers align 1:1 with DB line_no (verified on ~10 entries:
  354784, 966768/9, 1494210, 4075453, 7864447, 10545588-91 …) — nothing was
  lost in trim/build; the grc section is simply absent from this dump.
- Raw dump file mtime **Dec 19 23:58** (26,613,558,507 bytes, 11,121,531
  lines). Live page is newer → grc section likely added after the dump.
- Notable: the el χαρτί raw entry carries maintenance category
  **"Greek entries with incorrect language header"** — the page's language
  headers are/were misnested, which may also explain wiktextract emitting
  only one entry.
- en.wiktionary.org API/history: automated access BLOCKED (connector
  refused; do not retry/mirror). User can check page history in browser.

### RESOLUTION (user, same session): outdated dump — case closed for now
User confirmed: the wiktextract data was extracted from the **enwiktionary
dump dated 2026-10-01**, and per the page history the relevant page was
created on **19 October** — i.e. the live page state is NEWER than our
dump. That fully explains the missing grc χαρτί section and the absent
χαρτίον entries. Conclusion: **outdated dump**, not a pipeline bug.
- The carte/hârtie test case in **static/TEST_CASES.md** is now marked
  **IGNORABLE for now (outdated dump)**, with a re-check note for after
  the next dump refresh. (TEST_CASES.md was previously left untracked as
  the user's file; committed now at user's "conclude" request.)
- Evidence committed: input/test_kharti.py (extract_refs/resolve probe),
  input/parse_khart_grep.py + input/khart_grep_summary.txt (raw-dump grep
  results). input/raw_khart_grep.txt (4.7 MB full-line grep output) left
  untracked — regenerable in ~25 s via grep -n -F over the raw dump.
- Re-open this case only after a fresh dump is pulled.
