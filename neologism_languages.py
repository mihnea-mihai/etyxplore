"""Curated neologism-prone source languages for render-time crowding
pruning (graph.py prepare_render step 2.7, user decision Dec 26).

Classical languages whose vocabulary spawns international scientific
neologism clouds (Greek, Latin). A rendered node in one of these
languages that has NO rendered same-language descendants is treated as a
neologism source, and its same-target-language green descendants compete
by chain class + distance (see _prune_neologism_crowding in graph.py).
A flagged node WITH rendered same-language descendants is a productive
classical root — all its branches are preserved (e.g. grc βίος keeps its
cloud because βιωτικός/βιογραφία/κοινόβιος are rendered).

Render-time only — no pipeline re-run needed; edit this list and restart
the app. (Unlike diacritic_languages.py, which build_db.py bakes into a
languages-table column because edge building needs it at pipeline time,
this flag is consumed only by graph rendering.)
"""

NEOLOGISM_PRONE_LANGS = frozenset({"grc", "la"})
