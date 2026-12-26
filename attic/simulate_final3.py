# Final rule + same-word guard + identical-chain tie guard, single-class mode.
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(HERE, "graphs.json"), encoding="utf-8"))
FLAGS = {"grc", "la"}


def load(name):
    g = G[name]
    nodes = {n["line_no"]: n for n in g["nodes"]}
    cpairs = {tuple(map(int, k.split(","))): v for k, v in g["cpairs"].items()}
    redges = [(s, t, rels) for s, t, rels in g["edges"]]
    return nodes, cpairs, redges


def is_inh(rels):
    return any(r == "inh" or r.startswith("inh<") for r in rels)


def best_qualifying_path(adj, nodes, X, G_):
    """Shortest qualifying rendered path (non-inh, no form_of, >=1 inter,
    monolingual inters); deterministic tie-break by intermediate line_nos.
    Returns (hops, inter_tuple, class_lang) or None."""
    best = None
    frontier = [(X, [X])]
    while frontier:
        nxt = []
        for u, path in frontier:
            if u == G_:
                inters = path[1:-1]
                if inters:
                    langs = {nodes[i]["lang_code"] for i in inters}
                    if len(langs) == 1:
                        cand = (len(path) - 1, tuple(inters), next(iter(langs)))
                        if best is None or cand[:2] < best[:2]:
                            best = cand
                continue
            for v, rels in sorted(adj.get(u, []), key=lambda vr: vr[0]):
                if v not in path and not is_inh(rels):
                    nxt.append((v, path + [v]))
        frontier = nxt
        if best is not None and all(len(p) - 1 > best[0] for _, p in frontier):
            break
    return best


def simulate(name, verbose=False):
    nodes, cpairs, redges = load(name)
    adj = {}
    for s, t, rels in redges:
        rs = [r for r in rels if r != "form_of"]
        if rs:
            adj.setdefault(s, []).append((t, rs))
    rdesc = {}
    for (s, t) in cpairs:
        rdesc.setdefault(s, set()).add(t)
    greens = {ln for ln, n in nodes.items() if n["role"] == "descendant"}

    pruned = set()
    log = []
    for X in sorted(nodes):
        x = nodes[X]
        if x["lang_code"] not in FLAGS:
            continue
        sl = [t for t in rdesc.get(X, ()) if t != X and nodes[t]["lang_code"] == x["lang_code"]]
        if sl:
            continue
        by_lang = {}
        for (s, t), d in cpairs.items():
            if s == X and t in greens and t != X:
                by_lang.setdefault(nodes[t]["lang_code"], []).append((t, d))
        for lang, members in by_lang.items():
            if len(members) < 2:
                continue
            info = {}
            for G_, d in members:
                bp = best_qualifying_path(adj, nodes, X, G_)
                if bp:
                    info[G_] = (d, bp[1], bp[2])  # depth, inter tuple, class
            by_class = {}
            for G_, (d, inters, L) in info.items():
                by_class.setdefault(L, []).append((G_, d, inters))
            for L, mem in sorted(by_class.items()):
                if len(mem) < 2:
                    continue
                mem.sort(key=lambda gdi: (gdi[1], gdi[0]))
                keeper = mem[0]
                losers = []
                for g, d, inters in mem[1:]:
                    if d == keeper[1]:
                        # tie: guard — same word, or identical intermediate chain
                        if (nodes[g]["word"], nodes[g]["lang_code"]) == \
                           (nodes[keeper[0]]["word"], nodes[keeper[0]]["lang_code"]):
                            continue
                        if inters == keeper[2]:
                            continue
                        losers.append(g)
                    else:
                        losers.append(g)  # strictly deeper: pruned regardless
                for g in losers:
                    pruned.add(g)
                if verbose and losers:
                    log.append(f"FIRE {x['word']}({x['lang_code']})/{lang} class {L}: "
                               f"keep {nodes[keeper[0]]['word']}(d={keeper[1]}) "
                               f"prune {[nodes[g]['word'] + f'(d={d})' for g, d, _ in mem[1:] if g in losers]}")
    return pruned, log, nodes


for gname in ("viata", "cantar", "carte", "life"):
    pruned, log, nodes = simulate(gname, verbose=True)
    words = sorted(f"{nodes[g]['word']}({nodes[g]['lang_code']})" for g in pruned)
    print(f"\n=== {gname}: prunes {len(words)}: {words}")
    for line in log:
        print("   ", line)
