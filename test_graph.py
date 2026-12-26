"""Tests for graph.py (DOT/PDF generation + closure queries).

Run:  PYTHONIOENCODING=utf-8 python test_graph.py
DB integration tests need the local etygraph PostgreSQL DB with the
precomputed closure table (build_closure.py). They are skipped when the
DB is unreachable.
"""

import unittest

import graph


def synthetic_graph():
    nodes = [
        {"line_no": 1, "word": "*méh₂tēr", "lang_code": "ine-pro",
         "lang_name": "Proto-Indo-European", "pos": "noun",
         "etymology_number": None, "role": "ancestor"},
        {"line_no": 2, "word": "māter", "lang_code": "la", "lang_name": "Latin",
         "pos": "noun", "etymology_number": None, "role": "path"},
        {"line_no": 3, "word": "mother", "lang_code": "en", "lang_name": "English",
         "pos": "noun", "etymology_number": "1", "role": "trigger"},
        {"line_no": 4, "word": "mère", "lang_code": "fr", "lang_name": "French",
         "pos": "noun", "etymology_number": None, "role": "descendant"},
    ]
    edges = [(1, 2), (2, 3), (2, 4)]
    return nodes, edges, nodes[2]


class TestEsc(unittest.TestCase):
    def test_backslash_doubled(self):
        self.assertEqual(graph._esc("a\\b"), "a\\\\b")

    def test_quote_escaped(self):
        self.assertEqual(graph._esc('a"b'), 'a\\"b')

    def test_newline_becomes_literal(self):
        self.assertEqual(graph._esc("a\nb"), "a\\nb")

    def test_backslash_n_stays_literal(self):
        # a literal backslash + n must not collapse into a newline escape
        self.assertEqual(graph._esc("a\\nb"), "a\\\\nb")


class TestDotPdf(unittest.TestCase):
    def test_dot_contains_styles(self):
        nodes, edges, trigger = synthetic_graph()
        dot = graph.build_dot(nodes, edges, trigger, ["en", "fr"], {"nodes": 4})
        self.assertIn('fillcolor="#ffd966"', dot)          # trigger highlight
        self.assertIn('style="filled,rounded,dashed"', dot)  # reconstruction
        self.assertIn('fontcolor="#8c8c8c"', dot)           # greyed path node
        self.assertIn("n1 -> n2;", dot)
        self.assertIn("target languages: en, fr", dot)

    def test_render_pdf(self):
        nodes, edges, trigger = synthetic_graph()
        dot = graph.build_dot(nodes, edges, trigger, ["en", "fr"], {"nodes": 4})
        pdf = graph.render_pdf(dot)
        self.assertTrue(pdf.startswith(b"%PDF"), "dot did not produce a PDF")
        self.assertGreater(len(pdf), 1000)

    def test_find_dot(self):
        self.assertTrue(graph.find_dot().lower().endswith("dot.exe")
                        or graph.find_dot().endswith("dot"))


def db_conn():
    import psycopg
    return psycopg.connect("dbname=etygraph user=postgres")


def reachable(nodes, edges, start):
    """Undirected BFS from start over the drawn edges."""
    adj = {}
    for s, t in edges:
        adj.setdefault(s, set()).add(t)
        adj.setdefault(t, set()).add(s)
    seen = {start}
    frontier = [start]
    while frontier:
        nxt = []
        for u in frontier:
            for v in adj.get(u, ()):
                if v not in seen:
                    seen.add(v)
                    nxt.append(v)
        frontier = nxt
    return seen


class TestDbIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.conn = db_conn()
            with cls.conn.cursor() as cur:
                cur.execute("SELECT 1 FROM closure LIMIT 1")
        except Exception as e:
            raise unittest.SkipTest(f"etygraph DB/closure unavailable: {e}")

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def find_entry(self, word, lang):
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT line_no FROM entries
                   WHERE word = %s AND lang_code = %s AND status = 'RELEVANT'
                   ORDER BY line_no LIMIT 1""",
                (word, lang),
            )
            r = cur.fetchone()
        return r[0] if r else None

    def check_graph(self, line_no, langs, cap=graph.GRAPH_NODE_CAP):
        nodes, edges, stats = graph.fetch_graph(self.conn, line_no, langs, cap=cap)
        ids = {n["line_no"] for n in nodes}
        self.assertIn(line_no, ids)
        # every edge endpoint is a node
        for s, t in edges:
            self.assertIn(s, ids)
            self.assertIn(t, ids)
            self.assertNotEqual(s, t)
        # the drawn graph is connected (path nodes do their job)
        seen = reachable(nodes, edges, line_no)
        self.assertEqual(seen, ids,
                         f"disconnected nodes: {ids - seen}")
        # role invariants
        for n in nodes:
            if n["role"] == "trigger":
                self.assertEqual(n["line_no"], line_no)
            elif n["role"] == "descendant":
                self.assertIn(n["lang_code"], langs)
        # trigger appears exactly once
        self.assertEqual(sum(1 for n in nodes if n["role"] == "trigger"), 1)
        self.assertEqual(stats["nodes"], len(nodes))
        return nodes, edges, stats

    def test_small_word_graph(self):
        # mother with only French interested: small graph, and French
        # descendants connect through Latin path nodes (la not selected)
        line_no = self.find_entry("mother", "en")
        self.assertIsNotNone(line_no, "test word 'mother' not found")
        nodes, edges, stats = self.check_graph(line_no, ["fr"])
        self.assertGreaterEqual(stats["ancestors"], 1)
        self.assertGreater(stats["path_nodes"], 0,
                           "expected greyed path nodes (Latin) for fr descendants")
        print(f"\n  mother/en (fr): {stats}")

    def test_mother_graph(self):
        line_no = self.find_entry("mother", "en")
        self.assertIsNotNone(line_no, "test word 'mother' not found")
        nodes, edges, stats = self.check_graph(line_no, ["en", "fr"])
        print(f"\n  mother/en (en,fr): {stats}")
        # end-to-end: real data -> DOT -> PDF
        trigger = next(n for n in nodes if n["role"] == "trigger")
        dot = graph.build_dot(nodes, edges, trigger, ["en", "fr"], stats)
        pdf = graph.render_pdf(dot)
        self.assertTrue(pdf.startswith(b"%PDF"))

    def test_cap_refusal_boundary(self):
        # explicit cap=500: mother with en+fr+de+la has a 501-node base
        line_no = self.find_entry("mother", "en")
        with self.assertRaises(graph.GraphTooLarge) as ctx:
            graph.fetch_graph(self.conn, line_no, ["en", "fr", "de", "la"], cap=500)
        e = ctx.exception
        self.assertEqual(e.node_count, 501)
        self.assertEqual(e.cap, 500)
        self.assertIn("en", e.stats["lang_counts"])
        # ...but the same graph passes at the default cap (1000): 552 nodes
        nodes, edges, stats = self.check_graph(line_no, ["en", "fr", "de", "la"])
        self.assertEqual(stats["nodes"], 552)
        print(f"\n  cap boundary OK: 501 > cap 500 refused; 552 <= default "
              f"{graph.GRAPH_NODE_CAP} renders")

    def test_default_cap_refusal(self):
        # quickly (line 88619): PIE *gʷeyh₃- hub -> over the default cap
        line_no = self.find_entry("quickly", "en")
        self.assertIsNotNone(line_no)
        with self.assertRaises(graph.GraphTooLarge) as ctx:
            graph.fetch_graph(self.conn, line_no, ["en", "fr"])
        self.assertEqual(ctx.exception.node_count, 1072)
        self.assertGreater(ctx.exception.node_count, ctx.exception.cap)
        # single non-English target language stays under the cap
        nodes, edges, stats = self.check_graph(line_no, ["fr"])
        self.assertEqual(stats["nodes"], 189)

    def test_cap_refusal_tiny_cap(self):
        line_no = self.find_entry("mother", "en")
        with self.assertRaises(graph.GraphTooLarge) as ctx:
            graph.fetch_graph(self.conn, line_no, ["en"], cap=10)
        self.assertGreater(ctx.exception.node_count, 10)

    def test_no_ancestors_single_node(self):
        # an entry with no closure rows as target -> single-node graph
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT e.line_no FROM entries e
                   WHERE e.status = 'RELEVANT'
                     AND NOT EXISTS (SELECT 1 FROM closure c
                                     WHERE c.target_line_no = e.line_no)
                   LIMIT 1"""
            )
            r = cur.fetchone()
        if r is None:
            self.skipTest("no ancestor-less RELEVANT entry found")
        nodes, edges, stats = self.check_graph(r[0], ["en"])
        self.assertEqual(len(nodes), 1)
        self.assertEqual(edges, [])

    def test_prepare_render_vietui(self):
        """User-decided render trimming, pinned on the viețui/ro example
        (measured Dec 26: 240 nodes/291 edges -> 139 nodes/144 edges)."""
        line_no = self.find_entry("viețui", "ro")
        self.assertIsNotNone(line_no)
        nodes, edges, stats = graph.fetch_graph(self.conn, line_no, ["ro"])
        trigger = next(n for n in nodes if n["role"] == "trigger")
        n2, e2 = graph.prepare_render(nodes, edges, trigger["line_no"])
        byid = {n["line_no"]: n for n in nodes}
        ids2 = {n["line_no"] for n in n2}
        e2set = set(e2)

        def line_of(word, lang="ro"):
            return next(n["line_no"] for n in nodes
                        if n["word"] == word and n["lang_code"] == lang)

        self.assertEqual(len(nodes), 240)
        self.assertEqual(len(n2), 139)
        # dual-parentage nodes survive via their French link (grey tissue kept)
        self.assertIn(line_of("biologic"), ids2)
        self.assertIn(line_of("microbiologie"), ids2)
        self.assertIn(line_of("vitalitate"), ids2)
        # only-green-parent nodes are removed (first green per path)
        self.assertNotIn(line_of("agrobiologic"), ids2)
        # upward chain same-lang edges kept
        self.assertIn((line_of("viață"), line_no), e2set)
        self.assertIn((line_of("viu"), line_of("viață")), e2set)
        # trigger's downward same-lang links kept
        self.assertIn((line_no, line_of("supraviețui")), e2set)
        self.assertIn(line_of("supraviețui"), ids2)
        # green-sourced same-lang edge cut (biologie->biologic), node survives via fr
        self.assertNotIn((line_of("biologie"), line_of("biologic")), e2set)
        # ancestor->cloud same-lang edge cut, node pruned
        self.assertNotIn((line_of("viață"), line_of("viețișoară")), e2set)
        self.assertNotIn(line_of("viețișoară"), ids2)
        # everything still connected to the trigger (undirected)
        adj = {}
        for s, t in e2:
            adj.setdefault(s, set()).add(t)
            adj.setdefault(t, set()).add(s)
        seen = {line_no}
        stack = [line_no]
        while stack:
            u = stack.pop()
            for v in adj.get(u, ()):
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        self.assertEqual(seen, ids2)

    def test_reduction_preserves_reachability(self):
        import time
        for line_no, langs in [(17921, ["fr"]), (17921, ["en", "fr"]),
                               (17921, ["en", "fr", "de", "la"]), (88619, ["fr"])]:
            nodes, edges, stats = graph.fetch_graph(self.conn, line_no, langs)
            ids = [n["line_no"] for n in nodes]
            t0 = time.time()
            kept = graph.transitive_reduction(ids, edges)
            dt = time.time() - t0
            self.assertEqual(reach_pairs(ids, edges), reach_pairs(ids, kept),
                             f"reachability changed for line {line_no} langs {langs}")
            self.assertLessEqual(len(kept), len(edges))
            self.assertLess(dt, 10, "reduction too slow")
            print(f"\n  reduction line={line_no} langs={langs}: "
                  f"{len(edges)} -> {len(kept)} edges "
                  f"({len(edges) - len(kept)} dropped) in {dt * 1000:.0f} ms, "
                  f"nodes={len(ids)}")


def reach_pairs(node_ids, edges):
    """All (source, target) pairs with target reachable from source."""
    adj = {}
    for s, t in edges:
        adj.setdefault(s, []).append(t)
    pairs = set()
    for s in node_ids:
        seen = {s}
        stack = [s]
        while stack:
            u = stack.pop()
            for v in adj.get(u, ()):
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        pairs.update((s, v) for v in seen if v != s)
    return pairs


class TestTransitiveReduction(unittest.TestCase):
    def test_user_example(self):
        # A > B, B > C, A > C  ->  A > C is not rendered
        kept = graph.transitive_reduction([1, 2, 3], [(1, 2), (2, 3), (1, 3)])
        self.assertEqual(set(kept), {(1, 2), (2, 3)})

    def test_diamond(self):
        kept = graph.transitive_reduction(
            [1, 2, 3, 4], [(1, 2), (1, 3), (2, 4), (3, 4), (1, 4)])
        self.assertEqual(set(kept), {(1, 2), (1, 3), (2, 4), (3, 4)})

    def test_plain_chain_untouched(self):
        kept = graph.transitive_reduction([1, 2, 3], [(1, 2), (2, 3)])
        self.assertEqual(set(kept), {(1, 2), (2, 3)})

    def test_mutual_pair_kept(self):
        kept = graph.transitive_reduction([1, 2], [(1, 2), (2, 1)])
        self.assertEqual(set(kept), {(1, 2), (2, 1)})

    def test_cycle_with_redundant_edge(self):
        # 1<->2 mutual, 2->3, 1->3: 1->3 redundant via 2->3
        kept = graph.transitive_reduction(
            [1, 2, 3], [(1, 2), (2, 1), (2, 3), (1, 3)])
        self.assertEqual(set(kept), {(1, 2), (2, 1), (2, 3)})

    def test_cycle_edge_not_over_removed(self):
        # 1->2->3->1 cycle plus 1->3: only 1->3 is redundant
        kept = graph.transitive_reduction(
            [1, 2, 3], [(1, 2), (2, 3), (3, 1), (1, 3)])
        self.assertEqual(set(kept), {(1, 2), (2, 3), (3, 1)})

    def test_empty_and_single_edge(self):
        self.assertEqual(graph.transitive_reduction([1], []), [])
        self.assertEqual(graph.transitive_reduction([1, 2], [(1, 2)]), [(1, 2)])
        self.assertEqual(graph.transitive_reduction([], []), [])


class TestRoutes(unittest.TestCase):
    """Flask test_client tests for the /graph permalink and /entry integration."""

    @classmethod
    def setUpClass(cls):
        try:
            import app as app_module
            cls.app_module = app_module
            cls.client = app_module.app.test_client()
            cls.client.get("/")  # fail fast if the DB is unreachable
        except Exception as e:
            raise unittest.SkipTest(f"app/DB unavailable: {e}")

    def test_graph_pdf_direct(self):
        r = self.client.get("/graph?line=17921&langs=fr")  # mother, French targets
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, "application/pdf")
        self.assertTrue(r.data.startswith(b"%PDF"))
        self.assertIn("etyxplore-mother.pdf", r.headers.get("Content-Disposition", ""))

    def test_graph_too_large(self):
        # quickly (line 88619) with en+fr -> 1072 nodes > default cap 1000
        r = self.client.get("/graph?line=88619&langs=en,fr")
        self.assertEqual(r.status_code, 413)
        self.assertIn(b"Graph too large", r.data)
        self.assertIn(b"1072", r.data)
        self.assertIn(b"1000", r.data)

    def test_graph_word_lookup(self):
        # natural-key lookup: PDF when unique, disambiguation page otherwise
        r = self.client.get("/graph?word=mother&lang=en&langs=fr")
        self.assertEqual(r.status_code, 200)
        if r.mimetype == "application/pdf":
            self.assertTrue(r.data.startswith(b"%PDF"))
        else:
            self.assertIn(b"/graph?line=", r.data)
            self.assertIn(b"langs=fr", r.data)

    def test_graph_invalid_langs(self):
        r = self.client.get("/graph?line=17921&langs=xx,yy")
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"None of the requested language codes exist", r.data)

    def test_graph_missing_line(self):
        r = self.client.get("/graph?line=99999999&langs=en")
        self.assertEqual(r.status_code, 404)

    def test_graph_cookie_fallback(self):
        client = self.app_module.app.test_client()
        # quickly (line 88619): cookie loi=fr -> 189-node PDF; the entry-language
        # fallback (en) would be 1058 nodes -> 413, so 200 proves the cookie
        # was read
        client.set_cookie("loi", "fr")
        r = client.get("/graph?line=88619")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, "application/pdf")
        # URL param wins over the cookie: en,fr -> 1072 nodes -> 413
        r = client.get("/graph?line=88619&langs=en,fr")
        self.assertEqual(r.status_code, 413)

    def test_entry_page_has_graph_permalink(self):
        client = self.app_module.app.test_client()
        r = client.get("/entry?line=17921")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Open graph PDF", r.data)
        # no cookie -> target languages default to the entry's own language
        self.assertIn(b"langs=en", r.data)
        client.set_cookie("loi", "fr,de")
        r = client.get("/entry?line=17921")
        self.assertTrue(b"langs=fr%2Cde" in r.data or b"langs=fr,de" in r.data)

    def test_entry_regression(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/entry?word=mother&lang=en").status_code, 200)
        self.assertEqual(self.client.get("/api/words?word=moth").status_code, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
