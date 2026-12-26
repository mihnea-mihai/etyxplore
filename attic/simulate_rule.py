# Simulate candidate parses of the user's neologism-pruning rule on dumped graphs.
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


def paths_between(adj, src, dst, limit=200):
    """All simple paths src->dst (rendered edges), capped."""
    out = []
    stack = [(src, [src])]
    while stack and len(out) < limit:
        u, path = stack.pop()
        if u == dst:
            out.append(path)
            continue
        for v, rels in adj.get(u, []):
            if v not in path:
                stack.append((v, path + [v]))
    return out


def simulate(name, cfg):
    nodes, cpairs, redges = load(name)
    # adjacency excluding form_of-only edges (identity links are not steps)
    adj = {}
    for s, t, rels in redges:
        rs = [r for r in rels if r != "form_of"]
        if rs:
            adj.setdefault(s, []).append((t, rs))
    # rendered descendants via cpairs (closure among rendered, form_of excluded)
    rdesc = {}
    for (s, t) in cpairs:
        rdesc.setdefault(s, set()).add(t)

    greens = {ln for ln, n in nodes.items() if n["role"] == "descendant"}
    trigger = G[name]["trigger"]

    def is_inh(rels):
        return any(r == "inh" or r.startswith("inh<") for r in rels)

    def clean_paths(X, G_):
        """Rendered paths X->G_; classify each as (inh_free, monolingual, inter_langs)."""
        res = []
        for p in paths_between(adj, X, G_):
            inters = p[1:-1]
            langs = [nodes[i]["lang_code"] for i in inters]
            inh_free = True
            for a, b in zip(p, p[1:]):
                rels = next(r for v, r in adj[a] if v == b)
                if is_inh(rels):
                    inh_free = False
                    break
            mono = len(set(langs)) <= 1
            res.append((inh_free, mono, tuple(langs), len(p) - 1))
        return res

    def participates(X, G_):
        """Does green G_ have a qualifying chain from X?"""
        ps = clean_paths(X, G_)
        if not ps:
            return False, None
        if cfg["all_paths_clean"]:
            ok = [p for p in ps if p[0] and p[1]]
            good = len(ok) == len(ps)
        else:
            ok = [p for p in ps if p[0] and p[1]]
            good = len(ok) > 0
        if not good:
            return False, None
        if cfg["direct_excluded"]:
            ok = [p for p in ok if p[3] >= 2]  # at least one intermediate
            if not ok:
                return False, None
        # representative chain languages (first clean path)
        return True, ok[0][2]

    pruned = {}  # green -> list of (firing node, pruner)
    firing_log = []
    for X in sorted(nodes):
        x = nodes[X]
        if x["lang_code"] not in FLAGS:
            continue
        # skip rule: same-language rendered descendants (cpairs-based)
        sl = [t for t in rdesc.get(X, ()) if t != X and nodes[t]["lang_code"] == x["lang_code"]]
        if sl:
            firing_log.append(f"SKIP {x['word']}({x['lang_code']}) same-lang desc: "
                              f"{[nodes[t]['word'] for t in sl][:5]}")
            continue
        # green descendants per target lang (closure depths)
        by_lang = {}
        for (s, t), d in cpairs.items():
            if s == X and t in greens and t != X:
                by_lang.setdefault(nodes[t]["lang_code"], []).append((t, d))
        for lang, members in by_lang.items():
            if len(members) < 2:
                continue
            info = {}
            for G_, d in members:
                ok, chain_langs = participates(X, G_)
                info[G_] = (d, ok, chain_langs)
            firing_log.append(
                f"FIRE {x['word']}({x['lang_code']}) lang={lang}: "
                + ", ".join(f"{nodes[g]['word']} d={d} ok={ok} chain={cl}"
                             for g, (d, ok, cl) in sorted(info.items(), key=lambda kv: kv[1][0])))
            for G_, (d, ok, cl) in info.items():
                if not ok:
                    continue
                for G2, (d2, ok2, cl2) in info.items():
                    if G2 == G_ or not ok2:
                        continue
                    if cfg["class_based"] and cl != cl2:
                        continue
                    if d2 < d:
                        pruned.setdefault(G_, []).append((X, G2))
                        break
    return pruned, firing_log


CFGS = {
    "A cross-class, exists-clean-path, direct-OK": dict(all_paths_clean=False, direct_excluded=False, class_based=False),
    "B cross-class, exists-clean, direct-excluded": dict(all_paths_clean=False, direct_excluded=True, class_based=False),
    "C cross-class, ALL-paths-clean, direct-OK": dict(all_paths_clean=True, direct_excluded=False, class_based=False),
    "D class-based, exists-clean, direct-OK": dict(all_paths_clean=False, direct_excluded=False, class_based=True),
}

for cfgname, cfg in CFGS.items():
    print(f"\n############ config {cfgname} ############")
    for gname in ("viata", "cantar", "carte", "life"):
        pruned, log = simulate(gname, cfg)
        nodes, _, _ = load(gname)
        words = sorted(nodes[g]["word"] for g in pruned)
        print(f"  {gname}: prunes {len(words)}: {words}")

# detail logs for config A on cantar/carte
print("\n############ detail: config A firing log (cantar) ############")
_, log = simulate("cantar", CFGS["A cross-class, exists-clean-path, direct-OK"])
for line in log:
    print(" ", line)
print("\n############ detail: config A firing log (carte) ############")
_, log = simulate("carte", CFGS["A cross-class, exists-clean-path, direct-OK"])
for line in log:
    print(" ", line)
print("\n############ detail: config A firing log (viata) ############")
_, log = simulate("viata", CFGS["A cross-class, exists-clean-path, direct-OK"])
for line in log:
    print(" ", line)
