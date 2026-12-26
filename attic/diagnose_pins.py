"""Diagnose all 6 failing DB pins: print ACTUAL values on the current
working-tree code so test_graph.py pins can be recalibrated accurately.

Run:  PYTHONIOENCODING=utf-8 PYTHONPATH=. python attic/diagnose_pins.py
"""
import psycopg
from psycopg.rows import dict_row

import graph

conn = psycopg.connect("dbname=etygraph user=postgres", row_factory=dict_row)
cur = conn.cursor()


def find(word, lang):
    cur.execute("SELECT line_no FROM entries WHERE word=%s AND lang_code=%s "
                "AND status='RELEVANT'", (word, lang))
    r = cur.fetchone()
    return r["line_no"] if r else None


def connectivity_ok(line_no, nodes, edges):
    adj = {}
    for s, t in edges:
        adj.setdefault(s, set()).add(t)
        adj.setdefault(t, set()).add(s)
    seen = {line_no}
    stack = [line_no]
    while stack:
        u = stack.pop()
        for v in adj.get(u, ()):
            if v not in seen:
                seen.add(v)
                stack.append(v)
    return seen == {n["line_no"] for n in nodes}


print("=== 1. mother/en cap boundary (test_cap_refusal_boundary) ===")
mother = find("mother", "en")
try:
    graph.fetch_graph(conn, mother, ["en", "fr", "de", "la"], cap=500)
    print("  NO REFUSAL at cap=500?!")
except graph.GraphTooLarge as e:
    print(f"  cap=500 refusal: node_count={e.node_count} (pin 512), cap={e.cap}, "
          f"lang_counts keys={sorted(e.stats['lang_counts'])}")
nodes, edges, stats = graph.fetch_graph(conn, mother, ["en", "fr", "de", "la"])
print(f"  default cap: stats['nodes']={stats['nodes']} (pin 564), "
      f"anc={stats['ancestors']} desc={stats['descendants']} path={stats['path_nodes']}")

print("\n=== 2. quickly/en default cap (test_default_cap_refusal + route test) ===")
quickly = find("quickly", "en")
print(f"  quickly line_no={quickly} (route test hardcodes 88619)")
try:
    graph.fetch_graph(conn, quickly, ["en", "fr"])
    print("  NO REFUSAL at default cap?!")
except graph.GraphTooLarge as e:
    print(f"  en+fr refusal: node_count={e.node_count} (pin 1079)")
nodes, edges, stats = graph.fetch_graph(conn, quickly, ["fr"])
print(f"  fr-only: stats['nodes']={stats['nodes']} (pin 190)")

print("\n=== 3. energie/ro detours (test_prepare_render_energie_detours) ===")
energie = find("energie", "ro")
nodes, edges, stats = graph.fetch_graph(conn, energie, ["ro"])
print(f"  raw: {len(nodes)} nodes / {len(edges)} edges")
n_old, e_old = graph.prepare_render(nodes, edges, energie)
n_new, e_new = graph.prepare_render(nodes, edges, energie, stats["edge_rels"])
print(f"  no-rels: ({len(n_old)}, {len(e_old)}) (pin (87, 90))")
print(f"  with-rels: ({len(n_new)}, {len(e_new)}) (pin (59, 59))")
w_new = {(n["word"], n["lang_code"]) for n in n_new}
not_in = [("inorganic", "ro"), ("inorganique", "fr"), ("interorganic", "ro"),
          ("interorganique", "fr"), ("alergic", "ro"), ("alergique", "fr"),
          ("antialergic", "ro"), ("antiallergique", "fr"), ("entropic", "ro"),
          ("entropique", "fr"), ("ergonomist", "ro"), ("ergonomiste", "fr"),
          ("orgasmic", "ro"), ("orgasmique", "fr"), ("orgiac", "ro"),
          ("orgiaque", "fr"), ("organic", "ro"), ("organism", "ro"),
          ("organicitate", "ro")]
in_ = [("energie", "ro"), ("bioenergie", "ro"), ("alergen", "ro"),
       ("alergie", "ro"), ("entropie", "ro"), ("orgasm", "ro"),
       ("orgie", "ro"), ("ergonomie", "ro")]
bad = [w for w in not_in if w in w_new]
missing = [w for w in in_ if w not in w_new]
print(f"  should-be-pruned but present: {bad}")
print(f"  should-survive but missing: {missing}")
print(f"  connectivity: {connectivity_ok(energie, n_new, e_new)}")

print("\n=== 4. viețui/ro (test_prepare_render_vietui) ===")
vietui = find("viețui", "ro")
nodes, edges, stats = graph.fetch_graph(conn, vietui, ["ro"])
trigger = next(n for n in nodes if n["role"] == "trigger")
n2, e2 = graph.prepare_render(nodes, edges, trigger["line_no"], stats["edge_rels"])
print(f"  raw: {len(nodes)} nodes (pin 250) / {len(edges)} edges")
print(f"  rendered: ({len(n2)}, {len(e2)}) (pin (90, 95))")
byid = {n["line_no"]: n for n in nodes}
ids2 = {n["line_no"] for n in n2}
e2set = set(e2)


def line_of(word, lang="ro"):
    return next((n["line_no"] for n in nodes
                 if n["word"] == word and n["lang_code"] == lang), None)


checks_not_in = ["biologic", "microbiologie", "antibiotic", "vitalitate",
                 "agrobiologic"]
checks_in = ["biologie", "biotic", "supraviețui", "viețișoară"]
for w in checks_not_in:
    ln = line_of(w)
    print(f"  not-in {w:<15}: {'OK (absent)' if ln not in ids2 else 'PRESENT?!'}"
          + ("" if ln else "  [word not in fetch set]"))
for w in checks_in:
    ln = line_of(w)
    print(f"  in     {w:<15}: {'OK (present)' if ln in ids2 else 'MISSING?!'}"
          + ("" if ln else "  [word not in fetch set]"))
edge_checks = [
    ("viață->viețui", (line_of("viață"), vietui), True),
    ("viu->viață", (line_of("viu"), line_of("viață")), True),
    ("viețui->supraviețui", (vietui, line_of("supraviețui")), True),
    ("biologie->biologic cut", (line_of("biologie"), line_of("biologic")), False),
    ("viață->viețișoară form_of", (line_of("viață"), line_of("viețișoară")), True),
]
for label, pair, expected in edge_checks:
    if None in pair:
        print(f"  edge {label}: [endpoint missing from fetch set]")
        continue
    present = pair in e2set
    print(f"  edge {label:<28}: {'OK' if present == expected else 'WRONG'} "
          f"(present={present}, expected={expected})")
for w, lang in [("vivacité", "fr"), ("vivacitas", "la")]:
    ln = line_of(w, lang)
    print(f"  not-in {w}({lang}): {'OK (absent)' if ln not in ids2 else 'PRESENT?!'}")
print(f"  connectivity: {connectivity_ok(vietui, n2, e2)}")

print("\n=== 5. viață/ro foreign leaves (test_prepare_render_vitza_no_foreign_leaves) ===")
vitata = find("viață", "ro")
nodes, edges, stats = graph.fetch_graph(conn, vitata, ["ro"])
trigger = next(n for n in nodes if n["role"] == "trigger")
n2, e2 = graph.prepare_render(nodes, edges, trigger["line_no"],
                              stats["edge_rels"], lang_codes=["ro"])
print(f"  rendered: ({len(n2)}, {len(e2)}) (pin (82, 84))")
out = {}
for s, t in e2:
    out.setdefault(s, set()).add(t)
foreign_leaves = [f"{n['word']}({n['lang_code']})" for n in n2
                  if n["line_no"] != vitata and not out.get(n["line_no"])
                  and n["lang_code"] not in ["ro"]]
print(f"  foreign leaves: {foreign_leaves}")
words = {(n["word"], n["lang_code"]) for n in n2}
print(f"  vivacité(fr) present: {('vivacité', 'fr') in words} (pin: absent)")
print(f"  vivacitas(la) present: {('vivacitas', 'la') in words} (pin: absent)")
