# Round 2: test localized rule semantics that might reproduce the user's
# example exactly (render biotic, prune oxibiotic+prebiotic) without nuking
# the cognate cloud. Writes attic/reach_report2.txt.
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
    (38373, "life(en)", ["ro", "fr"]),
]

FLAG_LANGS = {"grc", "la"}


def is_inh(rels):
    return any(r == "inh" or r.startswith("inh<") for r in rels)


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


def analyze(trig, label, langs, report):
    try:
        nodes, edges, stats = fetch_graph(CONN, trig, langs)
    except Exception as e:
        report.write(f"\n=== {label}: FETCH FAILED {e}\n")
        return
    nodes_r, edges_r = prepare_render(nodes, edges, trig, stats.get("edge_rels"), langs)
    byid = {n["line_no"]: n for n in nodes}
    byid_r = {n["line_no"]: n for n in nodes_r}
    ids = set(byid_r)
    greens = {n["line_no"] for n in nodes_r if n["role"] == "descendant"}
    report.write(f"\n=== {label} {langs}: rendered={len(nodes_r)} greens={len(greens)}\n")

    edge_rels = {p: set(rs) - {"form_of"} for p, rs in stats["edge_rels"].items()}
    edge_rels = {p: rs for p, rs in edge_rels.items() if rs}
    adj, radj = {}, {}
    for (s, t) in edge_rels:
        if s in byid and t in byid:
            adj.setdefault(s, set()).add(t)
            radj.setdefault(t, set()).add(s)

    CUR.execute(
        """SELECT source_line_no, target_line_no, depth FROM closure
           WHERE source_line_no = ANY(%s) AND target_line_no = ANY(%s)""",
        (list(ids), list(ids)),
    )
    cpairs = {}
    for s, t, d in CUR.fetchall():
        cpairs[(s, t)] = d
    CONN.rollback()

    # shortest-path relation sets between rendered nodes (cache)
    rel_cache = {}

    def path_rels(a, b):
        if (a, b) in rel_cache:
            return rel_cache[(a, b)]
        if a == b:
            rel_cache[(a, b)] = (set(), 0)
            return rel_cache[(a, b)]
        d1 = bfs_dist(adj, a)
        if b not in d1:
            rel_cache[(a, b)] = (None, None)
            return rel_cache[(a, b)]
        d2 = bfs_dist(radj, b)
        total = d1[b]
        rels = set()
        for (s, t), rs in edge_rels.items():
            if s in d1 and t in d1 and s in d2 and t in d2:
                if d1[s] + 1 == d1[t] and d1[s] + 1 + d2[t] == total:
                    rels |= rs
        rel_cache[(a, b)] = (rels, total)
        return rel_cache[(a, b)]

    # green descendants per rendered node per lang (via closure within rendered)
    # desc[X][lang] = {G green}
    desc = {}
    for (s, t), d in cpairs.items():
        if t in greens and s != t:
            lang = byid_r[t]["lang_code"]
            desc.setdefault(s, {}).setdefault(lang, set()).add(t)

    def firing(X, lang, use_flag, use_ninh):
        """Is X a firing ancestor for lang? (multi-green group + conditions)"""
        group = desc.get(X, {}).get(lang, set())
        if len(group) < 2:
            return False
        if use_flag and byid_r[X]["lang_code"] not in FLAG_LANGS:
            return False
        if use_ninh:
            for G in group:
                rels, _ = path_rels(X, G)
                if rels is None or is_inh(rels):
                    return False
        return True

    def lowest_firing(G, use_flag, use_ninh):
        """Lowest firing ancestor of green G (nearest to G)."""
        cands = [X for X in ids if X != G and (X, G) in cpairs
                 and firing(X, byid_r[G]["lang_code"], use_flag, use_ninh)]
        best = []
        for X in cands:
            if not any((X, Y) in cpairs for Y in cands if Y != X):
                best.append(X)
        return best  # usually 1; could be several incomparable

    def variant_partition(name, use_flag, use_ninh):
        """V5: partition greens by their lowest firing ancestor; within each
        cell + lang, min-depth-wins (ties kept)."""
        cells = {}
        for G in greens:
            lows = lowest_firing(G, use_flag, use_ninh)
            key = tuple(sorted(lows)) if lows else None
            cells.setdefault(key, set()).add(G)
        doomed = set()
        for key, cell in cells.items():
            if key is None:
                continue
            by_lang = {}
            for G in cell:
                by_lang.setdefault(byid_r[G]["lang_code"], set()).add(G)
            for lang, members in by_lang.items():
                if len(members) < 2:
                    continue
                X = key[0]
                depths = {G: cpairs.get((X, G)) for G in members}
                depths = {G: d for G, d in depths.items() if d is not None}
                if not depths:
                    continue
                mn = min(depths.values())
                for G, d in depths.items():
                    if d > mn:
                        doomed.add(G)
        report.write(f"  V5 partition flag={use_flag} ninh={use_ninh}: "
                     f"prunes {len(doomed)}: {sorted(byid_r[g]['word'] for g in doomed)[:40]}\n")
        return doomed

    def variant_unbeaten(name, use_flag, use_ninh):
        """V2: green pruned iff it participates in >=1 fired pair and is the
        deeper one in ALL fired pairs it participates in."""
        beaten = {}
        participates = set()
        gl = sorted(greens)
        for i, g1 in enumerate(gl):
            for g2 in gl[i + 1:]:
                if byid_r[g1]["lang_code"] != byid_r[g2]["lang_code"]:
                    continue
                common = [X for X in ids if (X, g1) in cpairs and (X, g2) in cpairs
                          and X != g1 and X != g2]
                for X in common:
                    if use_flag and byid_r[X]["lang_code"] not in FLAG_LANGS:
                        continue
                    d1, d2 = cpairs[(X, g1)], cpairs[(X, g2)]
                    if d1 == d2:
                        continue
                    if use_ninh:
                        r1, _ = path_rels(X, g1)
                        r2, _ = path_rels(X, g2)
                        if r1 is None or r2 is None or is_inh(r1) or is_inh(r2):
                            continue
                    deep, shallow = (g1, g2) if d1 > d2 else (g2, g1)
                    participates.add(deep)
                    participates.add(shallow)
                    beaten.setdefault(deep, set()).add(shallow)
        # a green survives if some fired pair has it NOT deeper (i.e. it beat
        # someone or tied); pruned iff beaten in every fired pair it's in
        wins = set()
        gl2 = sorted(greens)
        for i, g1 in enumerate(gl2):
            for g2 in gl2[i + 1:]:
                if byid_r[g1]["lang_code"] != byid_r[g2]["lang_code"]:
                    continue
                common = [X for X in ids if (X, g1) in cpairs and (X, g2) in cpairs
                          and X != g1 and X != g2]
                for X in common:
                    if use_flag and byid_r[X]["lang_code"] not in FLAG_LANGS:
                        continue
                    d1, d2 = cpairs[(X, g1)], cpairs[(X, g2)]
                    if d1 == d2:
                        wins.add(g1)
                        wins.add(g2)
                        continue
                    if use_ninh:
                        r1, _ = path_rels(X, g1)
                        r2, _ = path_rels(X, g2)
                        if r1 is None or r2 is None or is_inh(r1) or is_inh(r2):
                            continue
                    shallow = g1 if d1 < d2 else g2
                    wins.add(shallow)
        doomed = participates - wins
        report.write(f"  V2 unbeaten flag={use_flag} ninh={use_ninh}: "
                     f"prunes {len(doomed)}: {sorted(byid_r[g]['word'] for g in doomed)[:40]}\n")
        return doomed

    variant_partition("V5", True, True)
    variant_partition("V5", False, True)
    variant_partition("V5", True, False)
    variant_unbeaten("V2", True, True)
    variant_unbeaten("V2", False, True)

    # detail: lowest firing ancestors for the biotic trio in viață
    if label.startswith("viață"):
        report.write("  -- lowest firing ancestors (flag+ninh) --\n")
        for G in sorted(greens):
            lows = lowest_firing(G, True, True)
            if lows:
                report.write(f"    {byid_r[G]['word']}: "
                             f"{[(byid_r[x]['word'], byid_r[x]['lang_code']) for x in lows]}\n")


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reach_report2.txt")
    with open(out, "w", encoding="utf-8") as report:
        for trig, label, langs in TRIGGERS:
            analyze(trig, label, langs, report)
    print("done; see attic/reach_report2.txt")


main()
