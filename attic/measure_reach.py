# Reach measurement for a proposed "shortest-distance-wins among same-lang
# green descendants sharing a common ancestor" pruning rule.
# Evaluates candidate variants on real trigger graphs; writes full report to
# attic/reach_report.txt and prints a compact summary.
import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import psycopg
from graph import fetch_graph, prepare_render

CONN = psycopg.connect("dbname=etygraph user=postgres")
CUR = CONN.cursor()

TRIGGERS = [
    (996576, "viață(ro)", ["ro"]),
    (4254913, "cântar(ro)", ["ro"]),
    (175888, "carte(ro)", ["ro"]),
    (17923, "mother(en)", ["fr", "de", "ro"]),
    (38373, "life(en)", ["ro", "fr"]),
]

FLAG_LANGS = {"grc", "la"}


def is_inh(rels):
    return any(r == "inh" or r.startswith("inh<") for r in rels)


def ancestors_of(ids):
    """closure ancestors of each id, restricted to `ids`."""
    out = {i: set() for i in ids}
    if not ids:
        return out
    CUR.execute(
        """SELECT source_line_no, target_line_no, depth FROM closure
           WHERE target_line_no = ANY(%s) AND source_line_no = ANY(%s)""",
        (list(ids), list(ids)),
    )
    for s, t, d in CUR.fetchall():
        out[t].add(s)
    return out


def closure_pairs(ids):
    """(source, target, depth) for all closure pairs inside `ids`."""
    out = {}
    if not ids:
        return out
    CUR.execute(
        """SELECT source_line_no, target_line_no, depth FROM closure
           WHERE source_line_no = ANY(%s) AND target_line_no = ANY(%s)""",
        (list(ids), list(ids)),
    )
    for s, t, d in CUR.fetchall():
        out[(s, t)] = d
    return out


def bfs_dist(adj, src):
    dist = {src: 0}
    q = deque([src])
    while q:
        u = q.popleft()
        for v in adj.get(u, ()):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def shortest_path_rels(adj, radj, edge_rels, src, dst):
    """Relations on edges lying on any shortest src->dst path (fetched graph)."""
    if src == dst:
        return set(), 0
    d1 = bfs_dist(adj, src)
    if dst not in d1:
        return None, None
    d2 = bfs_dist(radj, dst)
    total = d1[dst]
    rels = set()
    for (s, t), rs in edge_rels.items():
        if s in d1 and t in d1 and t in d2 and s in d2:
            if d1[s] + 1 == d1[t] and d1[t] + d2[t] == total and d1[s] + 1 + d2[t] == total:
                rels |= (set(rs) - {"form_of"})
    return rels, total


def analyze(trig, label, langs, report):
    try:
        nodes, edges, stats = fetch_graph(CONN, trig, langs)
    except Exception as e:
        report.write(f"\n=== {label} {langs}: FETCH FAILED {e}\n")
        return
    nodes_r, edges_r = prepare_render(nodes, edges, trig, stats.get("edge_rels"), langs)
    byid = {n["line_no"]: n for n in nodes}
    byid_r = {n["line_no"]: n for n in nodes_r}
    greens = [n["line_no"] for n in nodes_r if n["role"] == "descendant"]
    ids = set(byid_r)
    report.write(f"\n=== {label} {langs}: fetched={len(nodes)} rendered={len(nodes_r)} greens={len(greens)}\n")

    # fetched-graph adjacency (excluding pure form_of pairs) for path analysis
    edge_rels = {p: set(rs) - {"form_of"} for p, rs in stats["edge_rels"].items()}
    edge_rels = {p: rs for p, rs in edge_rels.items() if rs}
    adj, radj = {}, {}
    for (s, t) in edge_rels:
        if s in byid and t in byid:
            adj.setdefault(s, set()).add(t)
            radj.setdefault(t, set()).add(s)

    anc = ancestors_of(ids)
    cpairs = closure_pairs(ids)

    # pair table over same-lang green pairs
    pairs = []
    for i, g1 in enumerate(greens):
        for g2 in greens[i + 1:]:
            if byid_r[g1]["lang_code"] != byid_r[g2]["lang_code"]:
                continue
            common = (anc.get(g1, set()) & anc.get(g2, set())) & ids
            common.discard(g1)
            common.discard(g2)
            if not common:
                continue
            # lowest common ancestors: no other common node below them
            below = set()
            for (s, t) in cpairs:
                if s in common and t in common and s != t:
                    below.add(s)
            lcas = common - below
            for a in lcas:
                d1 = cpairs.get((a, g1))
                d2 = cpairs.get((a, g2))
                if d1 is None or d2 is None:
                    continue
                r1, t1 = shortest_path_rels(adj, radj, edge_rels, a, g1)
                r2, t2 = shortest_path_rels(adj, radj, edge_rels, a, g2)
                pairs.append({
                    "g1": g1, "g2": g2, "a": a, "d1": d1, "d2": d2,
                    "r1": r1, "r2": r2,
                    "a_lang": byid_r[a]["lang_code"],
                    "a_word": byid_r[a]["word"],
                    "common": sorted(common),
                })

    # variant evaluation: a green is pruned if some pair fires against it
    def evaluate(name, fire):
        doomed = set()
        why = {}
        for p in pairs:
            if p["d1"] == p["d2"]:
                continue
            deep, shallow = (p["g1"], p["g2"]) if p["d1"] > p["d2"] else (p["g2"], p["g1"])
            if fire(p):
                doomed.add(deep)
                why.setdefault(deep, []).append(
                    f"{byid_r[shallow]['word']} closer via {p['a_word']}({p['a_lang']}) "
                    f"d={min(p['d1'],p['d2'])} vs {max(p['d1'],p['d2'])}")
        report.write(f"  variant {name}: prunes {len(doomed)} greens: "
                     f"{sorted(byid_r[g]['word'] for g in doomed)[:40]}\n")
        return doomed, why

    def fire_any(p):
        return True

    def fire_lca(p):
        return True  # pairs are already LCA-only

    def fire_lca_ninh(p):
        return (p["r1"] is not None and p["r2"] is not None
                and not is_inh(p["r1"]) and not is_inh(p["r2"]))

    def fire_lca_flag(p):
        return p["a_lang"] in FLAG_LANGS

    def fire_lca_ninh_and_flag(p):
        return fire_lca_ninh(p) and fire_lca_flag(p)

    report.write(f"  same-lang green pairs with common rendered ancestor: {len(pairs)}\n")
    evaluate("any-common-ancestor (very aggressive)", fire_any)
    evaluate("lca", fire_lca)
    evaluate("lca+all-noninh-paths", fire_lca_ninh)
    evaluate("lca+flag(grc,la)", fire_lca_flag)
    evaluate("lca+noninh+flag", fire_lca_ninh_and_flag)

    # detail rows for eyeballing (first trigger only gets full detail)
    if label.startswith("viață"):
        report.write("\n  -- pair detail (viață) --\n")
        for p in sorted(pairs, key=lambda p: (p["a"], p["g1"], p["g2"]))[:60]:
            g1w = byid_r[p["g1"]]["word"]
            g2w = byid_r[p["g2"]]["word"]
            report.write(
                f"  LCA={p['a_word']}({p['a_lang']}) {g1w} d={p['d1']} rels={sorted(p['r1'] or [])}"
                f" | {g2w} d={p['d2']} rels={sorted(p['r2'] or [])}\n")
    CONN.rollback()


def main():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "reach_report.txt"), "w", encoding="utf-8") as report:
        for trig, label, langs in TRIGGERS:
            analyze(trig, label, langs, report)
    print("done; see attic/reach_report.txt")


main()
