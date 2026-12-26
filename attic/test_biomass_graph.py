"""End-to-end biomass->bios graph test on the rebuilt DB + be2bc15 up-BFS.

biomass/en is over the default 1000-node cap (refusal accepted per user), so
this probes with the default cap first, then a raised cap to inspect the chain.
Read-only. Run: PYTHONIOENCODING=utf-8 python attic/test_biomass_graph.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg
from psycopg.rows import dict_row
import graph

BIOMASS = 374762
BIO = 183828       # en bio- (prefix)
BIOS = 440096      # grc βίος (noun)
BIOGRC = 10172550  # grc βιο- (combining_form)
GWEYH3 = 4338521   # ine-pro *gʷeyh₃-

conn = psycopg.connect("dbname=etygraph user=postgres", row_factory=dict_row)


def attempt(cap, langs):
    try:
        nodes, edges, stats = graph.fetch_graph(conn, BIOMASS, langs, cap=cap)
        return nodes, edges, stats, None
    except graph.GraphTooLarge as e:
        return None, None, e.stats, e


for cap in (1000, 5000):
    nodes, edges, stats, err = attempt(cap, ["en", "grc"])
    print(f"\n=== cap={cap} langs=en,grc ===")
    if err:
        print(f"  GraphTooLarge: {err}")
        print(f"  provisional stats: {stats}")
        continue
    print(f"  nodes={len(nodes)} edges={len(edges)}")
    print(f"  stats: ancestors={stats.get('ancestors')} descendants={stats.get('descendants')} "
          f"path={stats.get('path_nodes')} lang_counts={stats.get('lang_counts')}")
    byid = {n["line_no"]: n for n in nodes}
    for ln, label in [(BIO, "en bio-"), (BIOS, "grc βίος"), (BIOGRC, "grc βιο-"), (GWEYH3, "gʷeyh₃-")]:
        n = byid.get(ln)
        print(f"    {label:12} present={n is not None} role={n['role'] if n else '-'}")
    # chain edges present in raw fetch?
    eset = set(edges)
    for s, t, label in [(BIO, BIOMASS, "bio-→biomass"), (BIOGRC, BIO, "βιο-→bio-"),
                        (BIOS, BIOGRC, "βίος→βιο-"), (GWEYH3, BIOS, "gʷeyh₃-→βίος")]:
        print(f"    edge {label:16} in fetch_graph edges: {(s, t) in eset}")

    # now prepare_render + check chain survival
    trigger = byid[BIOMASS]
    n2, e2 = graph.prepare_render(nodes, edges, BIOMASS,
                                  stats.get("edge_rels"),
                                  ["en", "grc"],
                                  stats.get("closure_same_lang"),
                                  stats.get("closure_depths"))
    e2set = set(e2)
    ids2 = {n["line_no"] for n in n2}
    print(f"  after prepare_render: nodes={len(n2)} edges={len(e2)}")
    for s, t, label in [(BIO, BIOMASS, "bio-→biomass"), (BIOGRC, BIO, "βιο-→bio-"),
                        (BIOS, BIOGRC, "βίος→βιο-")]:
        print(f"    edge {label:16} survives render: {(s, t) in e2set} "
              f"(endpoints present: {s in ids2 and t in ids2})")
    break  # only need the first cap that succeeds

conn.close()
