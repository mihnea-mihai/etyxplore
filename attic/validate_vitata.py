"""viață (ro) [ro] comparison: live up-BFS (working tree) vs committed bcd5baf.

Run:  PYTHONIOENCODING=utf-8 PYTHONPATH=. python attic/validate_vitata.py
Prints fetch_graph shape + surviving render edges for viață (996576), langs=['ro'].
"""
import sys
import psycopg
from psycopg.rows import dict_row

import graph

LINE = 996576  # viață ro noun
LANGS = ["ro"]

conn = psycopg.connect("dbname=etygraph user=postgres", row_factory=dict_row)

nodes, edges, stats = graph.fetch_graph(conn, LINE, LANGS)
byid = {n["line_no"]: n for n in nodes}
print(f"fetch_graph: {len(nodes)} nodes, {len(edges)} edges | "
      f"anc={stats['ancestors']} desc={stats['descendants']} path={stats['path_nodes']}")
print("ancestors:")
for n in sorted(nodes, key=lambda n: n["line_no"]):
    if n["role"] == "ancestor":
        print(f"  {n['line_no']:>8}  {n['word']:<22} {n['lang_code']:<8} {n['pos']}")
print(f"descendants ({stats['descendants']}):",
      sorted(n["word"] for n in nodes if n["role"] == "descendant"))
print(f"path nodes ({stats['path_nodes']}):",
      sorted(n["word"] for n in nodes if n["role"] == "path"))

rn, re_ = graph.prepare_render(
    nodes, edges, LINE,
    edge_rels=stats["edge_rels"], lang_codes=LANGS,
    closure_same_lang=stats.get("closure_same_lang"),
    closure_depths=stats.get("closure_depths"),
)
rbyid = {n["line_no"]: n for n in rn}
print(f"\nprepare_render: {len(rn)} nodes, {len(re_)} edges survive")
for n in sorted(rn, key=lambda n: (n["role"], n["word"])):
    print(f"  [{n['role']:<10}] {n['word']:<22} {n['lang_code']}")
print("surviving edges:")
for s, t in sorted(re_, key=lambda e: (rbyid[e[0]]["word"], rbyid[e[1]]["word"])):
    rel = "/".join(sorted(stats["edge_rels"].get((s, t), ())))
    print(f"  {rbyid[s]['word']:<20} -> {rbyid[t]['word']:<20} [{rel}]")

trigger = next(n for n in rn if n["role"] == "trigger")
dot = graph.build_dot(rn, re_, trigger, LANGS, stats)
print(f"\nbuild_dot: {len(dot)} chars — OK")
print("MODE:", sys.argv[1] if len(sys.argv) > 1 else "?")
