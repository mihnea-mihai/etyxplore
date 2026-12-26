"""End-to-end validation of the live up-BFS against the rebuilt DB.

Run:  PYTHONIOENCODING=utf-8 PYTHONPATH=. python attic/validate_up_bfs_e2e.py

1. sânge (ro): full fetch_graph -> prepare_render -> build_dot; the chain
   sânge <-inh- sanguinem <-form_of- sanguis <-inh- sangwens <-inh- h1esh2r
   must be present with the form_of edge drawn.
2. biomass (en): the biomass->bios chain (affix/tonos hops) must still
   render now that step 5b relabel was removed in favour of the up-BFS.
"""
import psycopg
from psycopg.rows import dict_row

import graph

conn = psycopg.connect("dbname=etygraph user=postgres", row_factory=dict_row)


def show(label, line_no, langs):
    print(f"\n{'='*70}\n{label}  (line {line_no}, langs={langs})\n{'='*70}")
    nodes, edges, stats = graph.fetch_graph(conn, line_no, langs)
    byid = {n["line_no"]: n for n in nodes}
    print(f"fetch_graph: {len(nodes)} nodes, {len(edges)} edges, "
          f"ancestors={stats['ancestors']} descendants={stats['descendants']} "
          f"path={stats['path_nodes']}")
    for n in sorted(nodes, key=lambda n: (n["role"] != "trigger", n["role"], n["line_no"])):
        print(f"  [{n['role']:<10}] {n['line_no']:>8}  {n['word']:<22} "
              f"{n['lang_code']:<8} {n['pos']}")
    rels = stats["edge_rels"]
    print("  edges (source -> target, relations):")
    for s, t in sorted(edges):
        r = "/".join(sorted(rels.get((s, t), ())))
        print(f"    {byid[s]['word']:<20} -> {byid[t]['word']:<20} [{r}]")

    rn, re_ = graph.prepare_render(
        nodes, edges, line_no,
        edge_rels=stats["edge_rels"],
        lang_codes=langs,
        closure_same_lang=stats.get("closure_same_lang"),
        closure_depths=stats.get("closure_depths"),
    )
    print(f"prepare_render: {len(rn)} nodes, {len(re_)} edges survive")
    rbyid = {n["line_no"]: n for n in rn}
    for s, t in sorted(re_):
        r = "/".join(sorted(rels.get((s, t), ())))
        print(f"    {rbyid[s]['word']:<20} -> {rbyid[t]['word']:<20} [{r}]")
    dot = graph.build_dot(rn, re_, next(n for n in rn if n["role"] == "trigger"),
                          langs, stats)
    print(f"build_dot: {len(dot)} chars of DOT")
    return nodes, edges, stats, rn, re_


# --- 1. sânge (ro) ---
cur = conn.cursor()
cur.execute("SELECT line_no FROM entries WHERE word='sânge' AND lang_code='ro'")
sange = cur.fetchone()["line_no"]
nodes, edges, stats, rn, re_ = show("SÂNGE (ro)", sange, ["ro"])

byid = {n["line_no"]: n for n in nodes}
chain = ["sanguinem", "sanguis", "sangwens", "h₁ésh₂r̥"]
print("\n--- assertions: sânge ---")
ok = True
for w in chain:
    present = any(n["word"] == w and n["role"] == "ancestor" for n in nodes)
    print(f"  ancestor {w:<12}: {'OK' if present else 'MISSING'}")
    ok &= present
fo = [e for e in edges if stats["edge_rels"].get(e, frozenset()) >= {"form_of"}]
print(f"  form_of edge drawn: {'OK ' + str([(byid[s]['word'], byid[t]['word']) for s, t in fo]) if fo else 'MISSING'}")
ok &= bool(fo)
fo_r = [e for e in re_ if stats["edge_rels"].get(e, frozenset()) >= {"form_of"}]
rbyid = {n["line_no"]: n for n in rn}
print(f"  form_of edge survives prepare_render: {'OK ' + str([(rbyid[s]['word'], rbyid[t]['word']) for s, t in fo_r]) if fo_r else 'MISSING'}")
ok &= bool(fo_r)
print("  SÂNGE:", "PASS" if ok else "FAIL")

# --- 2. biomass (en) ---
cur.execute("SELECT line_no, pos FROM entries WHERE word='biomass' AND lang_code='en'")
rows = cur.fetchall()
print(f"\nbiomass entries: {[(r['line_no'], r['pos']) for r in rows]}")
bok = True
for r in rows:
    if r["pos"] != "noun":
        continue
    nodes2, edges2, stats2, rn2, re2 = show("BIOMASS (en noun)", r["line_no"], ["en", "ro"])
    words2 = {n["word"] for n in nodes2 if n["role"] == "ancestor"}
    for w in ("bio-", "βιο-", "βίος"):
        present = w in words2
        print(f"  ancestor {w:<8}: {'OK' if present else 'MISSING'}")
        bok &= present
print("  BIOMASS:", "PASS" if bok else "FAIL")
