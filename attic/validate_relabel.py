"""Synthetic validation of graph._relabel_render_ancestors (biomass->bios shape).

Mimics the post-rebuild node set + unfiltered edges for a biomass trigger
with en+grc known, and checks the upward BFS relabels bio-/βιο-/βίος to
ancestor while NOT following form_of edges (life must stay non-ancestor).
Read-only; no DB.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from graph import _relabel_render_ancestors

# line_nos (real, for clarity)
BIOMASS = 374762
GWEYH3 = 4338521
BIO_PREFIX = 183828
BIOS = 440096
BIO_GRC = 10172550
LIFE = 38373

# role as closure would assign them (bio-/βίος/βιο- are green descendants
# of gweyh3-, NOT closure-ancestors of biomass)
nodes = [
    {"line_no": BIOMASS, "word": "biomass", "lang_code": "en", "role": "trigger"},
    {"line_no": GWEYH3, "word": "gʷeyh₃-", "lang_code": "ine-pro", "role": "ancestor"},
    {"line_no": BIO_PREFIX, "word": "bio-", "lang_code": "en", "role": "descendant"},
    {"line_no": BIOS, "word": "βίος", "lang_code": "grc", "role": "descendant"},
    {"line_no": BIO_GRC, "word": "βιο-", "lang_code": "grc", "role": "descendant"},
    {"line_no": LIFE, "word": "life", "lang_code": "en", "role": "descendant"},
]
node_ids = {n["line_no"] for n in nodes}

# unfiltered edges (pair -> relation set), as step 5 would fetch post-rebuild
edge_rels = {
    (GWEYH3, BIOMASS): {"root"},
    (GWEYH3, BIO_PREFIX): {"root"},
    (GWEYH3, BIOS): {"root", "der"},
    (BIO_PREFIX, BIOMASS): {"prefix"},      # NEW after prefix fix
    (BIO_GRC, BIO_PREFIX): {"der"},
    (BIOS, BIO_GRC): {"etymon"},            # NEW after tonos fix
    (LIFE, BIO_PREFIX): {"form_of"},        # must NOT be followed
}

stats = {"ancestors": 1, "descendants": 4, "path_nodes": 0, "nodes": 6}
lang_counts = {"en": 2, "grc": 2}  # bio-+life (en), βίος+βιο- (grc)

relabelled = _relabel_render_ancestors(
    nodes, edge_rels, BIOMASS, node_ids, stats, lang_counts)

print("relabelled:", sorted(relabelled))
for n in nodes:
    print(f"  {n['word']:>10} ({n['lang_code']}): role={n['role']}")
print("stats:", stats)
print("lang_counts:", lang_counts)

# --- assertions ---
role = {n["line_no"]: n["role"] for n in nodes}
checks = [
    ("bio- relabelled to ancestor", role[BIO_PREFIX] == "ancestor"),
    ("βιο- relabelled to ancestor", role[BIO_GRC] == "ancestor"),
    ("βίος relabelled to ancestor", role[BIOS] == "ancestor"),
    ("gʷeyh₃- stays ancestor", role[GWEYH3] == "ancestor"),
    ("biomass stays trigger", role[BIOMASS] == "trigger"),
    ("life NOT relabelled (form_of excluded)", role[LIFE] != "ancestor"),
    ("life not in relabelled set", LIFE not in relabelled),
    ("relabelled count == 3", len(relabelled) == 3),
]
print()
allok = True
for name, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    allok = allok and ok
print()
print("ALL PASS" if allok else "SOME FAILED")
