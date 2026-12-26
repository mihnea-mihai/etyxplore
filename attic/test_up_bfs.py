"""Synthetic unit tests for graph._up_bfs_ancestors (live upward BFS).

Run:  PYTHONIOENCODING=utf-8 PYTHONPATH=. python attic/test_up_bfs.py

Fake cursor serves canned "incoming edges" (target -> [sources]) exactly
like the real query "SELECT DISTINCT source_line_no FROM edges WHERE
target_line_no = ANY(frontier)" would. attic/ is gitignored (project
convention: scripts stay local reference).
"""
import unittest

import graph


class FakeCur:
    """Minimal dict-row cursor over an adjacency map target -> [sources]."""

    def __init__(self, adj):
        self.adj = adj
        self.queries = []  # frontiers actually queried (for assertions)

    def execute(self, sql, params):
        assert "FROM edges" in sql and "target_line_no = ANY" in sql, sql
        frontier = list(params[0])
        self.queries.append(frontier)
        seen = set()
        rows = []
        for t in frontier:
            for s in self.adj.get(t, []):
                if s not in seen:
                    seen.add(s)
                    rows.append({"source_line_no": s})
        self._rows = rows

    def fetchall(self):
        return self._rows

    def close(self):
        pass


class TestUpBfs(unittest.TestCase):
    def test_sange_chain_inh_formof_inh(self):
        """sânge(ro) <-inh- sanguinem(la) <-form_of- sanguis(la) <-inh- root.

        The exact chain that motivated the live up-BFS: the form_of hop
        must contribute to going up (old closure lookup stopped at
        sanguinem because closure excludes form_of).
        """
        SANGE, SANGUINEM, SANGUIS, ROOT = 510955, 2923173, 193047, 999001
        adj = {
            SANGE: [SANGUINEM],        # inh edge sanguinem -> sânge
            SANGUINEM: [SANGUIS],      # form_of edge sanguis -> sanguinem
            SANGUIS: [ROOT],           # inh edge *sangwens -> sanguis
        }
        cur = FakeCur(adj)
        anc = graph._up_bfs_ancestors(cur, SANGE, cap=1000)
        self.assertEqual(anc, {SANGUINEM: 1, SANGUIS: 2, ROOT: 3})
        # one query per depth level, frontier grows along the chain
        self.assertEqual(cur.queries, [[SANGE], [SANGUINEM], [SANGUIS], [ROOT]])

    def test_biomass_affix_chain(self):
        """biomass <-affix- bio- <-der- βιο- <-etymon- βίος: affix-role and
        combining-form hops contribute to going up (old closure filtered
        them out of membership)."""
        BIOMASS, BIO, GRC_BIO, BIOS = 1, 2, 3, 4
        adj = {BIOMASS: [BIO], BIO: [GRC_BIO], GRC_BIO: [BIOS]}
        anc = graph._up_bfs_ancestors(FakeCur(adj), BIOMASS, cap=1000)
        self.assertEqual(anc, {BIO: 1, GRC_BIO: 2, BIOS: 3})

    def test_branching_and_min_depth(self):
        """Diamond: trigger reaches X directly (d1) and via Y (d2) — min
        depth wins; both branches fully explored."""
        T, X, Y, Z = 10, 11, 12, 13
        adj = {T: [X, Y], Y: [X, Z], X: [Z]}
        anc = graph._up_bfs_ancestors(FakeCur(adj), T, cap=1000)
        self.assertEqual(anc, {X: 1, Y: 1, Z: 2})

    def test_cycle_safe(self):
        """Mutual pair (184 exist in the real data) must not loop forever."""
        T, A, B = 20, 21, 22
        adj = {T: [A], A: [B, T], B: [A]}  # A<->B cycle, A->T back-edge
        anc = graph._up_bfs_ancestors(FakeCur(adj), T, cap=1000)
        self.assertEqual(anc, {A: 1, B: 2})
        self.assertNotIn(T, anc)  # trigger never becomes its own ancestor

    def test_self_loop_ignored(self):
        T, A = 30, 31
        adj = {T: [T, A], A: [A]}
        anc = graph._up_bfs_ancestors(FakeCur(adj), T, cap=1000)
        self.assertEqual(anc, {A: 1})

    def test_no_incoming_edges(self):
        anc = graph._up_bfs_ancestors(FakeCur({}), 40, cap=1000)
        self.assertEqual(anc, {})

    def test_cap_raises_with_provisional_stats(self):
        """Chain of 5 ancestors with cap 3 -> GraphTooLarge; the provisional
        stats dict must carry the keys graph_too_large.html reads."""
        adj = {1: [2], 2: [3], 3: [4], 4: [5], 5: [6]}
        with self.assertRaises(graph.GraphTooLarge) as cm:
            graph._up_bfs_ancestors(FakeCur(adj), 1, cap=3)
        e = cm.exception
        self.assertEqual(e.cap, 3)
        self.assertGreater(e.node_count, 3)
        for key in ("ancestors", "descendants", "path_nodes", "lang_counts"):
            self.assertIn(key, e.stats)

    def test_cap_exact_boundary_ok(self):
        adj = {1: [2], 2: [3]}
        anc = graph._up_bfs_ancestors(FakeCur(adj), 1, cap=3)  # trigger+2 = 3
        self.assertEqual(anc, {2: 1, 3: 2})


if __name__ == "__main__":
    unittest.main(verbosity=2)
