# Final rule simulation: same-chain-language classes, monolingual non-inh
# qualifying paths, min-depth-wins per class with single-survivor tie-break,
# multi-class membership (survives if unbeaten in >=1 class).
import json
import os
from collections import deque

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


def qualifying_classes(adj, nodes, X, G_):
    """Set of class languages L for which a qualifying rendered path X->G_
    exists: non-inh edges only, >=1 intermediate, all intermediates lang L.
    Deterministic BFS by (hops, line_no)."""
    classes = set()
    # BFS over paths, ordered deterministically
    frontier = [(X, [X])]
    seen_paths = 0
    while frontier and seen_paths < 500:
        nxt = []
        for u, path in frontier:
            if u == G_:
                inters = path[1:-1]
                if inters:
                    langs = {nodes[i]["lang_code"] for i in inters}
                    if len(langs) == 1:
                        # check non-inh along path
                        ok = True
                        for a, b in zip(path, path[1:]):
                            rels = next(r for v, r in adj[a] if v == b)
                            if is_inh(rels):
                                ok = False
                                break
                        if ok:
                            classes.add(next(iter(langs)))
                seen_paths += 1
                continue
            for v, rels in sorted(adj.get(u, []), key=lambda vr: vr[0]):
                if v not in path and not is_inh(rels):
                    nxt.append((v, path + [v]))
        frontier = nxt
    return classes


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

    beaten = {}  # green -> set of classes in which beaten
    membership = {}  # green -> set of classes (per firing node; keyed (X,G))
    log = []
    for X in sorted(nodes):
        x = nodes[X]
        if x["lang_code"] not in FLAGS:
            continue
        sl = [t for t in rdesc.get(X, ()) if t != X and nodes[t]["lang_code"] == x["lang_code"]]
        if sl:
            log.append(f"SKIP {x['word']}({x['lang_code']})")
            continue
        by_lang = {}
        for (s, t), d in cpairs.items():
            if s == X and t in greens and t != X:
                by_lang.setdefault(nodes[t]["lang_code"], []).append((t, d))
        for lang, members in by_lang.items():
            if len(members) < 2:
                continue
            # class membership per green
            cls_of = {}
            for G_, d in members:
                classes = qualifying_classes(adj, nodes, X, G_)
                if classes:
                    cls_of[G_] = (d, classes)
            if not cls_of:
                continue
            # group by class
            by_class = {}
            for G_, (d, classes) in cls_of.items():
                for L in classes:
                    by_class.setdefault(L, []).append((G_, d))
            fire_msg = []
            for L, mem in sorted(by_class.items()):
                if len(mem) < 2:
                    fire_msg.append(f"class {L}: solo {[nodes[g]['word'] for g, _ in mem]}")
                    continue
                mem.sort(key=lambda gd: (gd[1], gd[0]))
                keeper = mem[0][0]
                losers = [g for g, _ in mem[1:]]
                for g in losers:
                    beaten.setdefault((X, g), set()).add(L)
                fire_msg.append(
                    f"class {L}: keep {nodes[keeper]['word']}(d={mem[0][1]}) "
                    f"prune-in-class {[nodes[g]['word'] + f'(d={d})' for g, d in mem[1:]]}")
                membership[(X, keeper)] = membership.get((X, keeper), set()) | {L}
            for G_, (d, classes) in cls_of.items():
                membership[(X, G_)] = membership.get((X, G_), set()) | classes
            log.append(f"FIRE {x['word']}({x['lang_code']}) lang={lang}: " + "; ".join(fire_msg))

    # a green is pruned at X iff beaten in every class it belongs to at X
    pruned = set()
    for (X, G_), classes in membership.items():
        b = beaten.get((X, G_), set())
        if classes and b >= classes:
            pruned.add(G_)
    return pruned, log, nodes


for gname in ("viata", "cantar", "carte", "life"):
    pruned, log, nodes = simulate(gname)
    words = sorted(nodes[g]["word"] for g in pruned)
    print(f"\n=== {gname}: prunes {len(words)}: {words}")
    if gname in ("viata", "carte", "cantar"):
        for line in log:
            print("   ", line)
