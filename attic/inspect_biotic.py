# Inspect the current viață (ro) [ro] graph around the biotic family.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import psycopg
from graph import fetch_graph, prepare_render

conn = psycopg.connect("dbname=etygraph user=postgres")
TRIG = 996576  # viață ro noun
FAM = {228158: "biotic(ro)", 8484418: "oxibiotic(ro)", 528191: "prebiotic(ro)",
       9235356: "biotikos(grc)", 2671778: "biotique(fr)", 228156: "biotic(en)",
       528189: "prebiotic(en)", 7168691: "oxybiotic(en)", 4145474: "prébiotique(fr)"}

nodes, edges, stats = fetch_graph(conn, TRIG, ["ro"])
byid = {n["line_no"]: n for n in nodes}
print(f"FETCHED: {len(nodes)} nodes, {len(edges)} edges")
print("fetched family members:")
for ln, label in FAM.items():
    if ln in byid:
        n = byid[ln]
        print(f"  {ln} {label:20s} role={n['role']}")

green_fetched = [n for n in nodes if n["role"] == "descendant"]
print(f"fetched green (ro descendants): {len(green_fetched)}")

nodes2, edges2 = prepare_render(nodes, edges, TRIG, stats.get("edge_rels"), ["ro"])
byid2 = {n["line_no"]: n for n in nodes2}
print(f"\nRENDERED: {len(nodes2)} nodes, {len(edges2)} edges")
print("rendered family members:")
for ln, label in FAM.items():
    mark = "RENDERED" if ln in byid2 else "pruned"
    role = byid2[ln]["role"] if ln in byid2 else "-"
    print(f"  {ln} {label:20s} {mark} role={role}")

green_rendered = sorted((n["word"], n["line_no"]) for n in nodes2 if n["role"] == "descendant")
print(f"\nrendered green (ro descendants): {len(green_rendered)}")
for w, ln in green_rendered:
    print(f"  {ln} {w}")

print("\nrendered edges touching family members:")
fam_ids = set(FAM)
for s, t in sorted(edges2):
    if s in fam_ids or t in fam_ids:
        sw = byid2[s]["word"] if s in byid2 else s
        tw = byid2[t]["word"] if t in byid2 else t
        sl = byid2[s]["lang_code"] if s in byid2 else "?"
        tl = byid2[t]["lang_code"] if t in byid2 else "?"
        rels = stats["edge_rels"].get((s, t), ())
        print(f"  {sw}({sl}) -> {tw}({tl})  rels={sorted(rels)}")

# closure depths from each fetched ancestor to the three ro family greens
cur = conn.cursor()
anc = [n["line_no"] for n in nodes if n["role"] in ("ancestor", "path")]
cur.execute(
    """SELECT source_line_no, target_line_no, depth FROM closure
       WHERE source_line_no = ANY(%s) AND target_line_no = ANY(%s)""",
    (anc, [228158, 8484418, 528191]),
)
print("\nclosure depths from rendered ancestors/path nodes to the 3 greens:")
rows = cur.fetchall()
depths = {}
for s, t, d in rows:
    depths.setdefault(t, []).append((s, d))
for t in (228158, 8484418, 528191):
    print(f"  -> {FAM[t]}:")
    for s, d in sorted(depths.get(t, []), key=lambda x: x[1]):
        nm = byid[s]["word"] if s in byid else s
        print(f"     from {s} {nm}({byid[s]['lang_code'] if s in byid else '?'}) depth={d}")
conn.close()
