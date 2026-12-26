# Explore dumped graph structures around the key nodes.
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(HERE, "graphs.json"), encoding="utf-8"))


def show(graph, root_words, depth_limit=6):
    nodes = {n["line_no"]: n for n in graph["nodes"]}
    cpairs = {tuple(map(int, k.split(","))): v for k, v in graph["cpairs"].items()}
    edges = graph["edges"]
    adj = {}
    for s, t, rels in edges:
        adj.setdefault(s, []).append((t, rels))
    byword = {}
    for n in graph["nodes"]:
        byword.setdefault(n["word"], []).append(n["line_no"])
    roots = []
    for w in root_words:
        roots.extend(byword.get(w, []))
    # induced subgraph: roots + all their rendered descendants up to depth_limit
    keep = set(roots)
    frontier = set(roots)
    for _ in range(depth_limit):
        nxt = set()
        for u in frontier:
            for v, _ in adj.get(u, []):
                if v not in keep:
                    keep.add(v)
                    nxt.add(v)
        frontier = nxt
    print(f"--- subgraph from {root_words} ({len(keep)} nodes) ---")
    for ln in sorted(keep):
        n = nodes[ln]
        print(f"  {ln} {n['word']}({n['lang_code']}) role={n['role']}")
    print("  edges:")
    for s, t, rels in edges:
        if s in keep and t in keep:
            print(f"    {nodes[s]['word']}({nodes[s]['lang_code']}) -{rels}-> "
                  f"{nodes[t]['word']}({nodes[t]['lang_code']})")
    print("  closure depths from roots:")
    for r in roots:
        for (s, t), d in sorted(cpairs.items(), key=lambda kv: kv[1]):
            if s == r and t in keep and t != r:
                print(f"    {nodes[r]['word']} -> {nodes[t]['word']}({nodes[t]['lang_code']}) d={d}")


print("========== CANTAR around chintal's ancestors ==========")
show(G["cantar"], ["chintal"], depth_limit=0)
# ancestors of chintal:
nodes = {n["line_no"]: n for n in G["cantar"]["nodes"]}
cpairs = {tuple(map(int, k.split(","))): v for k, v in G["cantar"]["cpairs"].items()}
chintal = [n["line_no"] for n in G["cantar"]["nodes"] if n["word"] == "chintal"][0]
ancs = sorted({s for (s, t) in cpairs if t == chintal}, key=lambda s: cpairs[(s, chintal)])
print("chintal rendered ancestors:")
for a in ancs:
    print(f"  {a} {nodes[a]['word']}({nodes[a]['lang_code']}) role={nodes[a]['role']} d={cpairs[(a, chintal)]}")
show(G["cantar"], [nodes[a]["word"] for a in ancs if nodes[a]["lang_code"] in ("grc", "la", "ar", "fro", "fr")], depth_limit=3)

print("\n========== CARTE around charta / Germania ==========")
show(G["carte"], ["charta"], depth_limit=4)
show(G["carte"], ["Germania"], depth_limit=4)

print("\n========== VIATA around bios/biotikos ==========")
show(G["viata"], ["βίος"], depth_limit=5)
