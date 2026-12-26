# attic/

One-time migrations, parked prototypes, and investigation scripts.
Kept for reference — not part of the active pipeline.

## One-time migrations (already run, do not re-run)

- `migrate_diacritic_flags.py` — added `languages.diacritic_stripping` column
- `migrate_entry_status.py` — added `entries.status` column + partial index
- `migrate_language_status.py` — added `languages.status` column
- `migrate_template_types.py` — bottom-1% RARE rule reclassification

All four are guarded (refuse to run if the target column/rule already exists)
and have been executed. The shared logic now lives in the modules they imported
(`entry_status.py`, `language_status.py`, `template_types.py`,
`diacritic_languages.py`), which are called directly by `build_db.py`.

## Parked prototypes (gloss-based disambiguation)

- `gloss_containment_demo.py` + `gloss_containment_demo_output.csv` —
  token-containment gloss scoring on ambiguous refs
- `gloss_upgrades_rescore.py` + `gloss_upgrades_rescore_output.csv` —
  method ladder evaluation (M0–M7) on the same cases

Parked by user decision. The problem: ~744K template refs are ambiguous
(multiple candidate entries, disambiguation fails) and produce no edge.
These prototypes score candidate glosses against hint glosses to pick the
right one. Resume options if revived: (a) holdout eval — mask known answers
and check recovery rate; (b) hand-label a ~150-case sample for a precision
estimate.

## Investigation scripts (one-off)

- `parse_khart_grep.py` + `khart_grep_summary.txt` — raw-dump grep for
  χαρτ/χάρτ entries (ro hârtie investigation)
- `test_kharti.py` — tested whether ro hârtie's gkm:χαρτί ref could resolve
  (it cannot: the only χαρτί entry is el, not in gkm's parent chain)
- `verify_node_links.py` — end-to-end check that a live-DB graph PDF carries
  clickable Wiktionary link annotations resolving HTTP 200 (run:
  `python attic/verify_node_links.py mass en`)

### Neologism-crowding pruning (step 2.7) investigation, Dec 26

Rule design for `graph.py` prepare_render step 2.7 (see `.vibe/OVERVIEW.md`
and `static/TEST_CASES.md`). Read in order:

- `inspect_biotic.py` — dumped the live viață/ro graph around the
  biotic/oxibiotic/prebiotic family (chains, roles, closure depths)
- `measure_reach.py` + `reach_report.txt` — first reach measurement:
  literal "min depth to any common ancestor wins" prunes 21–25 of ~29
  greens per graph and even removes biotic itself (at grc βίος,
  biologie/microb sit at d2 vs biotic's d3)
- `measure_reach2.py` + `reach_report2.txt` — localized variants
  (nearest-firing-ancestor cells); showed the grc/la flag is load-bearing
- `inspect_chains.py` + `chains_report.txt` — rendered chains from flagged
  (grc/la) ancestors to specific greens; confirmed βίος has rendered Greek
  children, cartel-family chains contain the inh edge charta(la)→carta(it)
- `dump_graphs.py` + `graphs.json` — rendered graph structures (post
  prepare_render) for viață/cântar/carte/life, used by the simulators
- `explore_graphs.py` + `explore_out.txt` — induced subgraphs around key
  nodes (chintal's Arabic root, charta, Germania, βίος)
- `simulate_rule.py` + `sim_out.txt` — candidate rule parses vs the user's
  statements; exposed the cross-class vs same-class tension
- `simulate_final.py` / `simulate_final2.py` / `simulate_final3.py` —
  final semantics iterations (same-chain-language classes, tie-break,
  same-word guard, identical-chain guard); `simulate_final3.py` is the
  reference implementation the shipped `_prune_neologism_crowding` matches
- `verify_step27.py` — live verification: runs fetch_graph + prepare_render
  with vs without the closure data on viață/cântar/carte/life and prints
  exactly what step 2.7 removes (expected: viață {oxibiotic(ro)},
  cântar {}, carte {pangermanist(ro)}, life {})
- `q_biotic.sql` — scratch SQL queries (entry/edge/closure lookups)
- `TODO` — was empty

### Biomass→bios link investigation, Dec 26

Root-cause + fix validation for the English biomass ↛ Greek βίος link
(three causes: wrong-POS prefix resolution, Greek breve+tonos vs tonos
Unicode mismatch, affix-hub filter). Edge fixes shipped in `build_edges.py`
(commit `bcd5baf`); render-time solved by the sânge session's live up-BFS
(commit `be2bc15`). Full write-up in `.vibe/OVERVIEW.md`.

- `validate_fixes.py` — validated the prefix/suffix role-POS filter + dash
  variants (`bio`→`bio-`, `able`→`-able`) and the Greek tonos-preserving
  fold (`βῐ́ος`→`βίος`) against the live DB, mimicking pass-1 pair
  collection → bulk-load → `EntryLookup.resolve()` for specific refs
- `validate_relabel.py` — synthetic check of the step-5b
  `_relabel_render_ancestors` helper (biomass-shaped graph); SUPERSEDED —
  that helper was removed in `be2bc15` (up-BFS labels the chain directly)
- `test_biomass_graph.py` — end-to-end check on the rebuilt DB + `be2bc15`:
  `fetch_graph` + `prepare_render` for biomass, confirming
  `*gʷeyh₃- → βίος → βιο- → bio- → biomass` renders (blue ancestors, chain
  edges survive). Run: `PYTHONIOENCODING=utf-8 python attic/test_biomass_graph.py`
