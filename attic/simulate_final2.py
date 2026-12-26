# Compare membership modes for the final rule + same-word guard.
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


def qualifying_paths(adj, nodes, X, G_):
    """All qualifying rendered paths X->G_ (non-inh, no form_of, >=1 inter,
    monolingual inters). Returns list of (hops, inter_line_nos, class_lang)."""
    out = []
    frontier = [(X, [X])]
    while frontier and len(out) < 500:
        nxt = []
        for u, path in frontier:
            if u == G_:
                inters = path[1:-1]
                if inters:
                    langs = {nodes[i]["lang_code"] for i in inters}
                    if len(langs) == 1:
                        out.append((len(path) - 1,
                                    tuple(inters),
                                    next(iter(langs))))
                continue
            for v, rels in sorted(adj.get(u, []), key=lambda vr: vr[0]):
                if v not in path and not is_inh(rels):
                    nxt.append((v, path + [v]))
        frontier = nxt
    return out


def simulate(name, mode, same_word_guard=True, verbose=False):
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

    beaten = {}   # (X, G) -> set of classes beaten in
    classes_of = {}  # (X, G) -> set of classes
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
            cls_of = {}
            for G_, d in members:
                qp = qualifying_paths(adj, nodes, X, G_)
                if not qp:
                    continue
                if mode == "multi":
                    classes = {c for _, _, c in qp}
                else:  # single: shortest path, tie-break by inter line_nos
                    qp.sort(key=lambda t: (t[0], t[1]))
                    classes = {qp[0][2]}
                cls_of[G_] = (d, classes)
                classes_of[(X, G_)] = classes
            by_class = {}
            for G_, (d, classes) in cls_of.items():
                for L in classes:
                    by_class.setdefault(L, []).append((G_, d))
            for L, mem in sorted(by_class.items()):
                if len(mem) < 2:
                    continue
                mem.sort(key=lambda gd: (gd[1], gd[0]))
                keeper = mem[0][0]
                kw = (nodes[keeper]["word"], nodes[keeper]["lang_code"])
                for g, d in mem[1:]:
                    if same_word_guard and (nodes[g]["word"], nodes[g]["lang_code"]) == kw:
                        continue  # same word+lang: never prune via tie-break
                    beaten.setdefault((X, g), set()).add(L)
                if verbose:
                    log.append(f"FIRE {x['word']}({x['lang_code']})/{lang} class {L}: "
                               f"keep {nodes[keeper]['word']} "
                               f"losers {[nodes[g]['word'] for g, _ in mem[1:]]}")
    pruned = set()
    for (X, G_), classes in classes_of.items():
        b = beaten.get((X, G_), set())
        if classes and b >= classes:
            pruned.add(G_)
    return pruned, log, nodes


for mode in ("multi", "single"):
    print(f"\n######## mode={mode} (same-word guard ON) ########")
    for gname in ("viata", "cantar", "carte", "life"):
        pruned, log, nodes = simulate(gname, mode, verbose=(gname == "carte"))
        words = sorted(f"{nodes[g]['word']}({nodes[g]['lang_code']})" for g in pruned)
        print(f"  {gname}: prunes {len(words)}: {words}")
        for line in log:
            print("     ", line)
