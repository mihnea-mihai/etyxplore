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
- `TODO` — was empty
