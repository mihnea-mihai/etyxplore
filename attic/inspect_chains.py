# Inspect rendered chains from flagged (grc/la) ancestors to specific greens,
# to pin down the user's proposed rule semantics. Output: attic/chains_report.txt
import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import psycopg
from graph import fetch_graph, prepare_render

CONN = psycopg.connect("dbname=etygraph user=postgres")
CUR = CONN.cursor()
FLAG = {"grc", "la"}

TRIGGERS = [
    (996576, "viață(ro)", ["ro"],
     ["biotic", "oxibiotic", "prebiotic", "aerobic", "biografie", "cenobit",
      "biologie", "microb", "abiogeneză"]),
    (4254913, "cântar(ro)", ["ro"],
     ["chintal", "decenal", "cinquecento", "cinquecentist", "procent", "duzină"]),
    (175888, "carte(ro)", ["ro"],
     ["cartel", "cartelă", "carton", "cartografie", "landcartă", "pangermanist",
      "cartă", "hartă", "coregrafie", "ortolan", "germanist", "germaniu"]),
]


def bfs_paths(adj, rels_of, src, dst, max_paths=4):
    """All shortest paths src->dst as lists of nodes; plus rels per hop."""
    dist = {src: 0}
    q = deque([src])
    while q:
        u = q.popleft()
        for v in adj.get(u, ()):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    if dst not in dist:
        return []
    total = dist[dst]
    paths = []

    def walk(u, path):
        if len(paths) >= max_paths:
            return
        if u == dst:
            paths.append(list(path))
            return
        for v in adj.get(u, ()):
            if dist.get(v) == dist[u] + 1 and dist[v] <= total:
                # ensure v can still reach dst in remaining steps
                walk(v, path + [v])

    walk(src, [src])
    return paths


def analyze(trig, label, langs, words, report):
    try:
        nodes, edges, stats = fetch_graph(CONN, trig, langs)
    except Exception as e:
        report.write(f"\n=== {label}: FETCH FAILED {e}\n")
        return
    nodes_r, edges_r = prepare_render(nodes, edges, trig, stats.get("edge_rels"), langs)
    byid = {n["line_no"]: n for n in nodes}
    byid_r = {n["line_no"]: n for n in nodes_r}
    ids = set(byid_r)
    report.write(f"\n===== {label} {langs}: rendered={len(nodes_r)} =====\n")

    edge_rels = {p: set(rs) - {"form_of"} for p, rs in stats["edge_rels"].items()}
    edge_rels = {p: rs for p, rs in edge_rels.items() if rs}
    adj = {}
    for (s, t) in edge_rels:
        if s in byid and t in byid:
            adj.setdefault(s, set()).add(t)

    CUR.execute(
        """SELECT source_line_no, target_line_no, depth FROM closure
           WHERE source_line_no = ANY(%s) AND target_line_no = ANY(%s)""",
        (list(ids), list(ids)),
    )
    cpairs = {}
    for s, t, d in CUR.fetchall():
        cpairs[(s, t)] = d
    CONN.rollback()

    # rendered descendants per node (for same-lang check)
    rdesc = {}
    for (s, t) in cpairs:
        rdesc.setdefault(s, set()).add(t)

    greens = {n["line_no"]: n["word"] for n in nodes_r if n["role"] == "descendant"}
    for w in words:
        matches = [ln for ln, ww in greens.items() if ww == w]
        if not matches:
            # maybe not green; check any rendered node
            matches = [ln for ln, n in byid_r.items() if n["word"] == w]
            if not matches:
                report.write(f"  -- {w}: NOT RENDERED\n")
                continue
        for G in matches:
            g = byid_r[G]
            report.write(f"  -- {w} ({g['lang_code']}, line {G}, role={g['role']}):\n")
            flagged_anc = sorted(
                {s for (s, t) in cpairs if t == G and s != G and byid_r[s]["lang_code"] in FLAG},
                key=lambda s: cpairs[(s, G)])
            for X in flagged_anc:
                x = byid_r[X]
                d = cpairs[(X, G)]
                # same-language descendants: rendered + DB-wide
                sl_rendered = sorted(
                    byid_r[t]["word"] for t in rdesc.get(X, ())
                    if t != X and byid_r[t]["lang_code"] == x["lang_code"])
                CUR.execute(
                    "SELECT count(*) FROM closure WHERE source_line_no=%s AND target_lang=%s",
                    (X, x["lang_code"]))
                sl_db = CUR.fetchone()[0]
                CONN.rollback()
                report.write(f"     flagged anc {x['word']}({x['lang_code']}, line {X}) depth={d}"
                             f" same-lang-desc rendered={sl_rendered[:6]} db_count={sl_db}\n")
                for p in bfs_paths(adj, edge_rels, X, G):
                    hops = []
                    for a, b in zip(p, p[1:]):
                        hops.append(f"{byid[a]['word']}({byid[a]['lang_code']})"
                                    f" -{sorted(edge_rels.get((a, b), []))}-> ")
                    seq = "".join(hops) + f"{byid[p[-1]]['word']}({byid[p[-1]]['lang_code']})"
                    report.write(f"       path: {seq}\n")


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chains_report.txt")
    with open(out, "w", encoding="utf-8") as report:
        for trig, label, langs, words in TRIGGERS:
            analyze(trig, label, langs, words, report)
    print("done; see attic/chains_report.txt")


main()
