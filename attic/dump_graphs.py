# Dump rendered graph structures (post-prepare_render) for offline rule simulation.
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import psycopg
from graph import fetch_graph, prepare_render

CONN = psycopg.connect("dbname=etygraph user=postgres")
CUR = CONN.cursor()

TRIGGERS = [
    (996576, "viata", ["ro"]),
    (4254913, "cantar", ["ro"]),
    (175888, "carte", ["ro"]),
    (38373, "life", ["ro", "fr"]),
]

out = {}
for trig, name, langs in TRIGGERS:
    try:
        nodes, edges, stats = fetch_graph(CONN, trig, langs)
    except Exception as e:
        out[name] = {"error": str(e)}
        continue
    nodes_r, edges_r = prepare_render(nodes, edges, trig, stats.get("edge_rels"), langs)
    ids = {n["line_no"] for n in nodes_r}
    CUR.execute(
        """SELECT source_line_no, target_line_no, depth FROM closure
           WHERE source_line_no = ANY(%s) AND target_line_no = ANY(%s)""",
        (list(ids), list(ids)),
    )
    cpairs = {(s, t): d for s, t, d in CUR.fetchall()}
    CONN.rollback()
    out[name] = {
        "trigger": trig,
        "langs": langs,
        "nodes": [{k: n[k] for k in ("line_no", "word", "lang_code", "pos", "role")}
                  for n in nodes_r],
        "edges": [[s, t, sorted(stats["edge_rels"].get((s, t), ()))] for s, t in edges_r],
        "fetched_edges": [[s, t, sorted(stats["edge_rels"].get((s, t), ()))]
                          for s, t in edges],
        "cpairs": {f"{s},{t}": d for (s, t), d in cpairs.items()},
    }
    print(name, "nodes", len(nodes_r), "edges", len(edges_r))

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "graphs.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False)
print("written", path)
