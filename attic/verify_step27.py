# Live verification of prepare_render step 2.7 on real trigger graphs:
# compares green sets with vs without the closure data (isolating 2.7).
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import psycopg
from graph import fetch_graph, prepare_render

CONN = psycopg.connect("dbname=etygraph user=postgres")

TRIGGERS = [
    (996576, "viață(ro)", ["ro"]),
    (4254913, "cântar(ro)", ["ro"]),
    (175888, "carte(ro)", ["ro"]),
    (38373, "life(en)", ["ro", "fr"]),
]

for trig, label, langs in TRIGGERS:
    nodes, edges, stats = fetch_graph(CONN, trig, langs)
    byid = {n["line_no"]: n for n in nodes}
    # baseline: without closure data (step 2.7 skipped)
    n_old, e_old = prepare_render(nodes, edges, trig, stats.get("edge_rels"), langs)
    # with closure data (step 2.7 active)
    n_new, e_new = prepare_render(nodes, edges, trig, stats.get("edge_rels"), langs,
                                  stats.get("closure_same_lang"),
                                  stats.get("closure_depths"))
    old_ids = {n["line_no"] for n in n_old}
    new_ids = {n["line_no"] for n in n_new}
    removed = sorted(old_ids - new_ids)
    added = sorted(new_ids - old_ids)
    print(f"\n=== {label} {langs}: baseline={len(n_old)} nodes, with2.7={len(n_new)} nodes")
    print(f"  removed by 2.7: {[(byid[i]['word'], byid[i]['lang_code'], byid[i]['role']) for i in removed]}")
    if added:
        print(f"  ADDED (unexpected): {[(byid[i]['word'], byid[i]['lang_code']) for i in added]}")
    # key words check
    for w in ("biotic", "oxibiotic", "prebiotic", "chintal", "decenal", "dinar",
              "groș", "cartografie", "hartă", "cartelă", "cartel", "carton",
              "landcartă", "pangermanist", "germanist", "cărturar", "cartă",
              "aerobic", "biografie", "cenobit"):
        hits = [i for i in new_ids if byid[i]["word"] == w]
        if hits:
            print(f"  rendered: {w} ({byid[hits[0]]['lang_code']})")
CONN.close()
