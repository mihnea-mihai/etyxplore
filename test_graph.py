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
         "etymology_number": None, "role": "ancestor", "gloss": "mother"},
        {"line_no": 2, "word": "māter", "lang_code": "la", "lang_name": "Latin",
         "pos": "noun", "etymology_number": None, "role": "path",
         "gloss": "1. mother; 2. a woman in relation to her child or children, "
                  "and figuratively anything that nurtures, protects or gives "
                  "rise to something else entirely"},
        {"line_no": 3, "word": "mother", "lang_code": "en", "lang_name": "English",
         "pos": "noun", "etymology_number": "1", "role": "trigger",
         "gloss": 'A "female" parent & <caregiver> — one who gives birth.'},
        {"line_no": 4, "word": "mère", "lang_code": "fr", "lang_name": "French",
         "pos": "noun", "etymology_number": None, "role": "descendant",
         "gloss": None},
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


class TestConcatGlosses(unittest.TestCase):
    """Infobox gloss string: first gloss of each of the first 3 senses,
    numbered "1. ...; 2. ..." when several, bare when single (user
    decision, Dec 26)."""

    def test_no_senses(self):
        for s in (None, [], "nonsense", {}):
            self.assertEqual(graph._concat_glosses(s), "")

    def test_senses_without_glosses(self):
        self.assertEqual(graph._concat_glosses([{"glosses": []}, {}]), "")
        self.assertEqual(graph._concat_glosses([{"glosses": ["  "]}]), "")

    def test_single_gloss_bare(self):
        senses = [{"glosses": ["female parent"]}]
        self.assertEqual(graph._concat_glosses(senses), "female parent")

    def test_first_gloss_per_sense_numbered(self):
        senses = [{"glosses": ["a", "a-alt"]}, {"glosses": ["b"]},
                  {"glosses": ["c"]}]
        # only the first gloss of each sense; numbered when several
        self.assertEqual(graph._concat_glosses(senses), "1. a; 2. b; 3. c")

    def test_two_senses_numbered(self):
        senses = [{"glosses": ["a"]}, {"glosses": ["b"]}]
        self.assertEqual(graph._concat_glosses(senses), "1. a; 2. b")

    def test_senses_without_glosses_skipped(self):
        senses = [{"glosses": []}, {"glosses": ["b"]}, {"glosses": ["c"]}]
        self.assertEqual(graph._concat_glosses(senses), "1. b; 2. c")

    def test_only_first_three_senses(self):
        senses = [{"glosses": [str(i)]} for i in range(1, 6)]
        self.assertEqual(graph._concat_glosses(senses), "1. 1; 2. 2; 3. 3")

    def test_non_dict_senses_skipped(self):
        senses = ["junk", {"glosses": ["a"]}, None]
        self.assertEqual(graph._concat_glosses(senses), "a")

    def test_gloss_whitespace_stripped(self):
        senses = [{"glosses": ["  padded  "]}]
        self.assertEqual(graph._concat_glosses(senses), "padded")


class TestGlossLines(unittest.TestCase):
    """Infobox gloss prep: whitespace collapse, hard truncate at 120 via
    ellipsis, forced wrap every 30 chars (user decision, Dec 26)."""

    def test_no_gloss(self):
        for g in (None, "", "   ", "\n\t "):
            self.assertEqual(graph._gloss_lines(g), [])

    def test_short_gloss_single_line(self):
        self.assertEqual(graph._gloss_lines("female parent"), ["female parent"])

    def test_whitespace_collapsed(self):
        self.assertEqual(graph._gloss_lines("a\n b\t c"), ["a b c"])

    def test_hard_wrap_every_30(self):
        text = "x" * 65
        lines = graph._gloss_lines(text)
        self.assertEqual([len(l) for l in lines], [30, 30, 5])
        self.assertEqual("".join(lines), text)

    def test_hard_truncate_at_120_with_ellipsis(self):
        lines = graph._gloss_lines("y" * 200)
        joined = "".join(lines)
        self.assertEqual(len(joined), 120)
        self.assertEqual(joined, "y" * 117 + "...")
        self.assertTrue(all(len(l) <= 30 for l in lines))
        self.assertEqual(len(lines), 4)

    def test_exactly_120_not_truncated(self):
        text = "z" * 120
        joined = "".join(graph._gloss_lines(text))
        self.assertEqual(joined, text)
        self.assertNotIn("...", joined)

    def test_truncation_rstrips_before_ellipsis(self):
        # char 117 is a space -> no trailing space before the ellipsis
        text = "a" * 116 + " " + "b" * 50
        joined = "".join(graph._gloss_lines(text))
        self.assertEqual(joined, "a" * 116 + "...")


class TestNodeLabel(unittest.TestCase):
    """HTML-like infobox label: row 1 language · pos (normal), row 2 lemma
    (large bold), row 3 gloss (small italic)."""

    def node(self, **kw):
        base = {"line_no": 3, "word": "mother", "lang_code": "en",
                "lang_name": "English", "pos": "noun",
                "etymology_number": "1", "role": "trigger",
                "gloss": "female parent"}
        base.update(kw)
        return base

    def test_three_rows_order_and_sizes(self):
        label = graph._node_label(self.node())
        self.assertTrue(label.startswith("<TABLE"))
        self.assertTrue(label.endswith("</TABLE>"))
        i_lang = label.index("English · noun")
        self.assertNotIn("(en)", label)  # no language code in the infobox
        i_word = label.index("<B>mother<SUP>1</SUP></B>")
        i_gloss = label.index("<I>female parent</I>")
        self.assertLess(i_lang, i_word)
        self.assertLess(i_word, i_gloss)
        self.assertIn('POINT-SIZE="11"', label)  # language row: normal
        self.assertIn('POINT-SIZE="16"', label)  # lemma row: large
        self.assertIn('POINT-SIZE="9"', label)   # gloss row: small

    def test_etym_number_superscript_on_lemma(self):
        label = graph._node_label(self.node(etymology_number="2"))
        # directly appended at the end of the lemma, inside the bold run
        self.assertIn("<B>mother<SUP>2</SUP></B>", label)

    def test_no_etym_number_no_superscript(self):
        for etym in (None, ""):
            label = graph._node_label(self.node(etymology_number=etym))
            self.assertIn("<B>mother</B>", label)
            self.assertNotIn("<SUP>", label)

    def test_etym_number_escaped(self):
        label = graph._node_label(self.node(etymology_number="1&2"))
        self.assertIn("<SUP>1&amp;2</SUP>", label)

    def test_path_role_greyed_via_font_color(self):
        self.assertIn('COLOR="#8c8c8c"',
                      graph._node_label(self.node(role="path")))
        self.assertNotIn("COLOR=", graph._node_label(self.node(role="trigger")))

    def test_no_gloss_no_third_row(self):
        self.assertNotIn("<I>", graph._node_label(self.node(gloss=None)))

    def test_html_escaped(self):
        label = graph._node_label(
            self.node(word="a&b <c>", gloss='x <y> & "z"'))
        self.assertIn("a&amp;b &lt;c&gt;", label)
        self.assertIn("x &lt;y&gt; &amp;", label)
        self.assertNotIn("<c>", label)

    def test_gloss_wrapped_with_br(self):
        label = graph._node_label(self.node(gloss="w" * 61))
        self.assertEqual(label.count("<BR/>"), 2)  # 61 chars -> 30+30+1
        self.assertIn("<I>" + "w" * 30 + "<BR/>", label)

    def test_missing_word_falls_back_to_line_no(self):
        self.assertIn("(line 3)", graph._node_label(self.node(word=None)))

    def test_missing_lang_and_pos_omits_first_row(self):
        label = graph._node_label(
            self.node(pos=None, lang_name=None, lang_code=None,
                      etymology_number=None))
        self.assertNotIn('POINT-SIZE="11"', label)
        self.assertIn("<B>mother</B>", label)


class TestWiktionaryUrl(unittest.TestCase):
    """Node URL attribute -> real Wiktionary page (user decision, Dec 26):
    https://en.wiktionary.org/wiki/<word>#<Language>; reconstructions under
    Reconstruction:<Language>/<word>. Anchors verified live: language <h2>
    ids use underscores for spaces ('Old_Irish'); reconstruction pages carry
    the same language-name <h2>."""

    def node(self, **kw):
        base = {"line_no": 3, "word": "mother", "lang_code": "en",
                "lang_name": "English", "pos": "noun",
                "etymology_number": None, "role": "trigger", "gloss": ""}
        base.update(kw)
        return base

    def test_basic_matches_user_example(self):
        self.assertEqual(
            graph.wiktionary_url(self.node(word="mass")),
            "https://en.wiktionary.org/wiki/mass#English")

    def test_spaces_become_underscores(self):
        self.assertEqual(
            graph.wiktionary_url(self.node(word="ice cream",
                                           lang_name="Old Irish")),
            "https://en.wiktionary.org/wiki/ice_cream#Old_Irish")

    def test_non_ascii_percent_encoded(self):
        self.assertEqual(
            graph.wiktionary_url(self.node(word="viață", lang_code="ro",
                                           lang_name="Romanian")),
            "https://en.wiktionary.org/wiki/via%C8%9B%C4%83#Romanian")

    def test_reconstruction_with_asterisk(self):
        self.assertEqual(
            graph.wiktionary_url(self.node(
                word="*méh₂tēr", lang_code="ine-pro",
                lang_name="Proto-Indo-European")),
            "https://en.wiktionary.org/wiki/Reconstruction:"
            "Proto-Indo-European/m%C3%A9h%E2%82%82t%C4%93r"
            "#Proto-Indo-European")

    def test_reconstruction_pro_lang_without_asterisk(self):
        self.assertEqual(
            graph.wiktionary_url(self.node(
                word="dagaz", lang_code="gem-pro",
                lang_name="Proto-Germanic")),
            "https://en.wiktionary.org/wiki/Reconstruction:"
            "Proto-Germanic/dagaz#Proto-Germanic")

    def test_no_word_no_url(self):
        self.assertEqual(graph.wiktionary_url(self.node(word=None)), "")

    def test_reconstruction_without_lang_name_no_url(self):
        # the Reconstruction: path needs the language name — better no
        # link than a wrong link
        self.assertEqual(
            graph.wiktionary_url(self.node(word="*x", lang_code="ine-pro",
                                           lang_name=None)), "")

    def test_plain_word_without_lang_name_links_page_only(self):
        self.assertEqual(
            graph.wiktionary_url(self.node(lang_name=None)),
            "https://en.wiktionary.org/wiki/mother")


class TestDotPdf(unittest.TestCase):
    def test_dot_contains_styles(self):
        nodes, edges, trigger = synthetic_graph()
        dot = graph.build_dot(nodes, edges, trigger, ["en", "fr"], {"nodes": 4})
        self.assertIn('fillcolor="#ffd966"', dot)          # trigger highlight
        self.assertIn('style="filled,rounded,dashed"', dot)  # reconstruction
        self.assertIn('fontcolor="#8c8c8c"', dot)           # greyed path node
        self.assertIn("n1 -> n2;", dot)
        self.assertIn("target languages: en, fr", dot)
        self.assertIn('bgcolor="#2b2b2b"', dot)             # dark grey canvas
        self.assertIn('pad="0"', dot)                       # no white borders
        self.assertIn('margin="0"', dot)                    # no PDF page margin
        self.assertIn('edge [color="#d3d3d3"', dot)         # very light arrows
        self.assertIn("label=<<TABLE", dot)                 # HTML infobox labels
        self.assertIn("<B>mother<SUP>1</SUP></B>", dot)     # lemma + etym sup
        self.assertIn("English · noun", dot)                # row 1: lang · pos
        self.assertNotIn("English (en)", dot)               # no lang code
        # clickable nodes -> real Wiktionary pages (user decision, Dec 26)
        self.assertIn('URL="https://en.wiktionary.org/wiki/mother#English"',
                      dot)
        self.assertIn('URL="https://en.wiktionary.org/wiki/m%C4%81ter#Latin"',
                      dot)
        self.assertIn('URL="https://en.wiktionary.org/wiki/Reconstruction:'
                      'Proto-Indo-European/m%C3%A9h%E2%82%82t%C4%93r'
                      '#Proto-Indo-European"', dot)

    def test_render_pdf(self):
        nodes, edges, trigger = synthetic_graph()
        dot = graph.build_dot(nodes, edges, trigger, ["en", "fr"], {"nodes": 4})
        pdf = graph.render_pdf(dot)
        self.assertTrue(pdf.startswith(b"%PDF"), "dot did not produce a PDF")
        self.assertGreater(len(pdf), 1000)

    def test_pdf_carries_clickable_link_annotations(self):
        """The whole point of the URL attribute: the rendered PDF must
        contain /URI link annotations (one per node with a page)."""
        import io
        from pypdf import PdfReader
        nodes, edges, trigger = synthetic_graph()
        dot = graph.build_dot(nodes, edges, trigger, ["en", "fr"], {"nodes": 4})
        reader = PdfReader(io.BytesIO(graph.render_pdf(dot)))
        uris = set()
        for page in reader.pages:
            for annot in page.get("/Annots", []):
                obj = annot.get_object()
                action = obj.get("/A")
                if action and action.get("/URI"):
                    uris.add(str(action["/URI"]))
        self.assertIn("https://en.wiktionary.org/wiki/mother#English", uris)
        self.assertIn("https://en.wiktionary.org/wiki/m%C4%81ter#Latin", uris)
        self.assertEqual(len(uris), 4)  # one per synthetic node

    def test_find_dot(self):
        self.assertTrue(graph.find_dot().lower().endswith("dot.exe")
                        or graph.find_dot().endswith("dot"))


class TestGraphTitle(unittest.TestCase):
    """'word (lang_code) [lang_codes]' PDF tab title (user decision, Dec 26).
    Browsers show the PDF's /Title metadata as the tab title — not the
    Content-Disposition filename and not the URL path ('graph')."""

    def test_basic(self):
        self.assertEqual(graph.graph_title("mother", "en", ["fr", "de"]),
                         "mother (en) [fr, de]")

    def test_single_target_lang(self):
        self.assertEqual(graph.graph_title("mother", "en", ["fr"]),
                         "mother (en) [fr]")

    def test_no_word(self):
        self.assertEqual(graph.graph_title(None, "en", ["fr"]), "(en) [fr]")

    def test_no_lang_code(self):
        self.assertEqual(graph.graph_title("x", None, ["en"]), "x (?) [en]")

    def test_unicode_word_preserved(self):
        self.assertEqual(graph.graph_title("viață", "ro", ["fr"]),
                         "viață (ro) [fr]")


class TestSetPdfTitle(unittest.TestCase):
    """/Title metadata injection into the graphviz PDF — graphviz emits no
    document metadata, so without this the browser tab title falls back to
    the URL path."""

    def render(self):
        nodes, edges, trigger = synthetic_graph()
        dot = graph.build_dot(nodes, edges, trigger, ["en", "fr"], {"nodes": 4})
        return graph.render_pdf(dot)

    def read_pdf(self, pdf):
        import io
        from pypdf import PdfReader
        return PdfReader(io.BytesIO(pdf))

    def test_title_roundtrip(self):
        pdf = graph.set_pdf_title(self.render(), "mother (en) [fr, de]")
        self.assertTrue(pdf.startswith(b"%PDF"))
        reader = self.read_pdf(pdf)
        self.assertEqual(reader.metadata.title, "mother (en) [fr, de]")
        self.assertEqual(len(reader.pages), 1)

    def test_unicode_title_roundtrip(self):
        for title in ("viață (ro) [fr]", "腦 (yue) [en, ja]"):
            reader = self.read_pdf(graph.set_pdf_title(self.render(), title))
            self.assertEqual(reader.metadata.title, title)

    def test_content_preserved(self):
        orig = self.render()
        titled = graph.set_pdf_title(orig, "mother (en) [fr, de]")
        r0, r1 = self.read_pdf(orig), self.read_pdf(titled)
        self.assertEqual(len(r0.pages), len(r1.pages))
        self.assertEqual(r0.pages[0].mediabox, r1.pages[0].mediabox)

    def test_link_annotations_survive_title_injection(self):
        """app.py serves set_pdf_title(render_pdf(build_dot(...))) — the
        pypdf re-serialization must not drop the node link annotations."""
        titled = graph.set_pdf_title(self.render(), "mother (en) [fr, de]")
        uris = set()
        for page in self.read_pdf(titled).pages:
            for annot in page.get("/Annots", []):
                action = annot.get_object().get("/A")
                if action and action.get("/URI"):
                    uris.add(str(action["/URI"]))
        self.assertIn("https://en.wiktionary.org/wiki/mother#English", uris)
        self.assertEqual(len(uris), 4)


class TestEdgeLabels(unittest.TestCase):
    """Arrow labels show the edge's relation name(s) (user decision,
    Dec 26): raw names from stats["edge_rels"], joined with '+' (sorted)
    when a pair carries several; edges without relation info stay bare."""

    def build(self, edge_rels):
        nodes, edges, trigger = synthetic_graph()
        stats = {"nodes": 4}
        if edge_rels is not None:
            stats["edge_rels"] = edge_rels
        return graph.build_dot(nodes, edges, trigger, ["en", "fr"], stats)

    def test_single_relation_label(self):
        dot = self.build({(1, 2): frozenset({"inh"})})
        self.assertIn('n1 -> n2 [label="inh"];', dot)

    def test_multiple_relations_joined_sorted(self):
        dot = self.build({(1, 2): frozenset({"inh", "bor"})})
        self.assertIn('n1 -> n2 [label="bor+inh"];', dot)

    def test_edges_without_relations_stay_bare(self):
        dot = self.build({(1, 2): frozenset({"inh"})})
        self.assertIn("n2 -> n3;", dot)
        self.assertIn("n2 -> n4;", dot)

    def test_no_edge_rels_no_labels(self):
        dot = self.build(None)
        self.assertIn("n1 -> n2;", dot)
        self.assertNotIn('[label="', dot)

    def test_empty_relation_names_skipped(self):
        dot = self.build({(1, 2): frozenset({"", "inh"})})
        self.assertIn('n1 -> n2 [label="inh"];', dot)

    def test_label_escaped_for_dot(self):
        dot = self.build({(1, 2): frozenset({'a"b\\c'})})
        self.assertIn('n1 -> n2 [label="a\\"b\\\\c"];', dot)

    def test_edge_label_style_visible_on_dark_canvas(self):
        dot = self.build({(1, 2): frozenset({"inh"})})
        self.assertIn('fontcolor="#bfbfbf"', dot)
        self.assertIn("fontsize=9", dot)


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
        show = {k: v for k, v in stats.items() if k != "edge_rels"}
        print(f"\n  mother/en (fr): {show}")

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
        # explicit cap=500: mother with en+fr+de+la has a 514-node base
        # (history: 501 pre-form_of -> 512 after the Dec 26 evening rebuild
        # -> 514 with the live up-BFS, Dec 26 late: +2 affix/form_of
        # ancestors, anc 7 -> 9)
        line_no = self.find_entry("mother", "en")
        with self.assertRaises(graph.GraphTooLarge) as ctx:
            graph.fetch_graph(self.conn, line_no, ["en", "fr", "de", "la"], cap=500)
        e = ctx.exception
        self.assertEqual(e.node_count, 514)
        self.assertEqual(e.cap, 500)
        self.assertIn("en", e.stats["lang_counts"])
        # ...but the same graph passes at the default cap (1000): 566 nodes
        nodes, edges, stats = self.check_graph(line_no, ["en", "fr", "de", "la"])
        self.assertEqual(stats["nodes"], 566)
        print(f"\n  cap boundary OK: 514 > cap 500 refused; 566 <= default "
              f"{graph.GRAPH_NODE_CAP} renders")

    def test_default_cap_refusal(self):
        # quickly (line 88619): PIE *gʷeyh₃- hub -> over the default cap
        # (history: 1072 -> 1079 after the Dec 26 evening rebuild -> 1137
        # after the late rebuild's role-POS/dash/tonos edge fixes -> 1273
        # with the live up-BFS, Dec 26 late: more ancestors, each bringing
        # its own en/fr descendant cloud)
        line_no = self.find_entry("quickly", "en")
        self.assertIsNotNone(line_no)
        with self.assertRaises(graph.GraphTooLarge) as ctx:
            graph.fetch_graph(self.conn, line_no, ["en", "fr"])
        self.assertEqual(ctx.exception.node_count, 1273)
        self.assertGreater(ctx.exception.node_count, ctx.exception.cap)
        # single non-English target language stays under the cap
        nodes, edges, stats = self.check_graph(line_no, ["fr"])
        self.assertEqual(stats["nodes"], 201)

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
        """User-decided render trimming incl. direct-beats-detour pruning,
        pinned on the viețui/ro example (measured Dec 26: 240 raw nodes/291
        edges -> 139/144 without the detour rule -> 93/98 with it -> 91/95
        with foreign-leaf pruning, step 4 -> 83/87 with same-language
        derivative pruning, step 2.6; re-measured after the Dec 26 evening
        rebuild — form_of + parent-chain edges: 250 raw nodes -> 90/95;
        re-measured Dec 26 late: 259 raw -> 91/96 after the late rebuild's
        edge fixes, -> 264 raw -> 96/101 with the live up-BFS (+5 affix/
        form_of ancestors; every word-level pin below unchanged). The detour rule supersedes the
        earlier pin that biologic(ro)/microbiologie(ro) survive via their
        French chains — user decision, this session: 'biologic to go away is
        fine — we have biologie (fr) > biologie (ro) anyway, one step closer
        to the original French'. Step 2.6 likewise supersedes the pin that
        vitalitate(ro) survives via its French link — user decision:
        'prune vitalitate because of vital (ro)'."""
        line_no = self.find_entry("viețui", "ro")
        self.assertIsNotNone(line_no)
        nodes, edges, stats = graph.fetch_graph(self.conn, line_no, ["ro"])
        trigger = next(n for n in nodes if n["role"] == "trigger")
        n2, e2 = graph.prepare_render(nodes, edges, trigger["line_no"],
                                      stats["edge_rels"])
        byid = {n["line_no"]: n for n in nodes}
        ids2 = {n["line_no"] for n in n2}
        e2set = set(e2)

        def line_of(word, lang="ro"):
            return next(n["line_no"] for n in nodes
                        if n["word"] == word and n["lang_code"] == lang)

        self.assertEqual(len(nodes), 264)
        self.assertEqual(len(n2), 96)
        self.assertEqual(len(e2), 101)
        # detour-rule removals (superseded pin): the direct biologie(fr) ->
        # biologie(ro) edge carries the family's insight
        self.assertNotIn(line_of("biologic"), ids2)
        self.assertNotIn(line_of("microbiologie"), ids2)
        self.assertNotIn(line_of("antibiotic"), ids2)  # biotic(ro) shown directly
        # step 2.6 (user decision Dec 26): vitalitate(ro) is pruned as a
        # same-lang derivative of the rendered vital(ro), despite its
        # vitalité(fr) borrowing link
        self.assertNotIn(line_of("vitalitate"), ids2)
        self.assertIn(line_of("biologie"), ids2)
        self.assertIn(line_of("biotic"), ids2)
        # only-green-parent nodes are removed (first green per path)
        self.assertNotIn(line_of("agrobiologic"), ids2)
        # upward chain same-lang edges kept
        self.assertIn((line_of("viață"), line_no), e2set)
        self.assertIn((line_of("viu"), line_of("viață")), e2set)
        # trigger's downward same-lang links kept
        self.assertIn((line_no, line_of("supraviețui")), e2set)
        self.assertIn(line_of("supraviețui"), ids2)
        # green-sourced same-lang edge cut (biologie->biologic); biologic(ro)
        # itself is removed by the detour rule (see above)
        self.assertNotIn((line_of("biologie"), line_of("biologic")), e2set)
        # viețișoară(ro): pre-rebuild this same-lang edge was cut and the
        # node pruned. Post-rebuild the DB has a form_of edge
        # viață -> viețișoară (lemma -> diminutive) alongside the old ety/af
        # edges, and step 1(d) exempts form_of identity links from same-lang
        # cuts (user decision, Dec 26) — so the link now survives by design
        # and viețișoară (role=descendant, ro interested) stays rendered.
        self.assertIn((line_of("viață"), line_of("viețișoară")), e2set)
        self.assertIn(line_of("viețișoară"), ids2)
        # foreign-leaf pruning (step 4): vivacité(fr) dangled as a final
        # node although only ro is interested; removing it cascaded to
        # vivacitas(la), which was left leafless by the same cut
        self.assertNotIn(line_of("vivacité", "fr"), ids2)
        self.assertNotIn(line_of("vivacitas", "la"), ids2)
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

    def test_prepare_render_energie_detours(self):
        """Direct-beats-detour pruning (user decision, Dec 26), pinned on
        energie/ro: measured 227 raw nodes -> 83/86 with the pre-existing
        trimming -> 67 nodes/70 edges with the detour rule -> 55/55 with
        same-language derivative pruning (step 2.6); re-measured after the
        Dec 26 evening rebuild (parent-chain edges): 232 raw -> 87/90
        no-rels -> 59/59 with-rels; re-measured Dec 26 late with the live
        up-BFS: 257 raw -> 91/94 no-rels -> 63/63 with-rels (+4 affix/
        form_of ancestors; every word-level pin below unchanged). Literal af/bor
        variant: alergen(ro) survives because its same-lang step
        (allergie -> allergène) is a 'blend', not an 'af'. Step 2.6
        (user decision Dec 26, uniform): organic(ro)/organism(ro)/
        organicitate(ro) are pruned as same-lang derivatives of the
        rendered organ(ro)/organic(ro) despite their fr/en borrowing
        links — supersedes the earlier 'direct borrowings survive' pin."""
        line_no = self.find_entry("energie", "ro")
        self.assertIsNotNone(line_no)
        nodes, edges, stats = graph.fetch_graph(self.conn, line_no, ["ro"])
        n_old, e_old = graph.prepare_render(nodes, edges, line_no)
        n_new, e_new = graph.prepare_render(nodes, edges, line_no,
                                            stats["edge_rels"])
        self.assertEqual((len(n_old), len(e_old)), (91, 94))
        self.assertEqual((len(n_new), len(e_new)), (63, 63))
        w_new = {(n["word"], n["lang_code"]) for n in n_new}
        # detour targets and their grey parents are gone
        for w in [("inorganic", "ro"), ("inorganique", "fr"),
                  ("interorganic", "ro"), ("interorganique", "fr"),
                  ("alergic", "ro"), ("allergique", "fr"),
                  ("antialergic", "ro"), ("antiallergique", "fr"),
                  ("entropic", "ro"), ("entropique", "fr"),
                  ("ergonomist", "ro"), ("ergonomiste", "fr"),
                  ("orgasmic", "ro"), ("orgasmique", "fr"),
                  ("orgiac", "ro"), ("orgiaque", "fr")]:
            self.assertNotIn(w, w_new)
        # step 2.6 same-lang derivatives of rendered words are gone too
        # (user decision Dec 26, uniform — supersedes the old
        # 'direct borrowings survive' pin for these)
        for w in [("organic", "ro"), ("organism", "ro"), ("organicitate", "ro")]:
            self.assertNotIn(w, w_new)
        # direct borrowings and non-firing detours survive
        for w in [("energie", "ro"),
                  ("bioenergie", "ro"), ("alergen", "ro"),
                  ("alergie", "ro"), ("entropie", "ro"), ("orgasm", "ro"),
                  ("orgie", "ro"), ("ergonomie", "ro")]:
            self.assertIn(w, w_new)
        # everything still connected to the trigger (undirected)
        adj = {}
        for s, t in e_new:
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
        self.assertEqual(seen, {n["line_no"] for n in n_new})

    def test_prepare_render_vitza_no_foreign_leaves(self):
        """User-reported bug (Dec 26): vivacité(fr) showed up as a final
        node in the viață/ro graph although only ro is interested. Step 4
        (foreign-leaf pruning) must leave no leaf outside the interested
        languages. Measured: 90/94 before -> 88/91 after (vivacité(fr) and,
        cascading, vivacitas(la) removed) -> 76/77 with same-language
        derivative pruning (step 2.6, user decision Dec 26); re-measured
        after the Dec 26 evening rebuild (form_of + parent-chain edges):
        82/84; re-measured Dec 26 late: 83/85 after the late rebuild's edge
        fixes, -> 88/90 with the live up-BFS (+5 affix/form_of ancestors;
        foreign-leaf and vivacité/vivacitas pins below unchanged)."""
        line_no = self.find_entry("viață", "ro")
        self.assertIsNotNone(line_no)
        nodes, edges, stats = graph.fetch_graph(self.conn, line_no, ["ro"])
        trigger = next(n for n in nodes if n["role"] == "trigger")
        n2, e2 = graph.prepare_render(nodes, edges, trigger["line_no"],
                                      stats["edge_rels"], lang_codes=["ro"])
        self.assertEqual((len(n2), len(e2)), (88, 90))
        out = {}
        for s, t in e2:
            out.setdefault(s, set()).add(t)
        for n in n2:
            if n["line_no"] == line_no or out.get(n["line_no"]):
                continue
            self.assertIn(n["lang_code"], ["ro"],
                          f"foreign leaf survived: {n['word']} ({n['lang_code']})")
        words = {(n["word"], n["lang_code"]) for n in n2}
        self.assertNotIn(("vivacité", "fr"), words)
        self.assertNotIn(("vivacitas", "la"), words)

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


def detour_graph(**kw):
    """Synthetic direct-beats-detour graph for prepare_render tests:
    1 ancestor(ine-pro) -> 2 trigger(ro); 1 -> 3 w1(fr, path);
    3 -bor-> 4 w2(ro, green) [the direct edge]; 3 -af-> 5 w3(fr, path);
    5 -bor-> 6 w4(ro, green) [the detour]. Options: direct=False drops the
    direct edge; af_rel/detour_rel override the relation names."""
    direct = kw.get("direct", True)
    af_rel = kw.get("af_rel", "af")
    detour_rel = kw.get("detour_rel", "bor")
    direct_rel = kw.get("direct_rel", "bor")
    nodes = [
        {"line_no": 1, "word": "*wrǵ-", "lang_code": "ine-pro", "role": "ancestor"},
        {"line_no": 2, "word": "energie", "lang_code": "ro", "role": "trigger"},
        {"line_no": 3, "word": "organique", "lang_code": "fr", "role": "path"},
        {"line_no": 4, "word": "organic", "lang_code": "ro", "role": "descendant"},
        {"line_no": 5, "word": "inorganique", "lang_code": "fr", "role": "path"},
        {"line_no": 6, "word": "inorganic", "lang_code": "ro", "role": "descendant"},
    ]
    edges = [(1, 2), (1, 3), (3, 5), (5, 6)]
    rels = {(1, 2): {"inh"}, (1, 3): {"der"}, (3, 5): {af_rel},
            (5, 6): {detour_rel}}
    if direct:
        edges.append((3, 4))
        rels[(3, 4)] = {direct_rel}
    return nodes, edges, {k: frozenset(v) for k, v in rels.items()}


class TestDetourPruning(unittest.TestCase):
    """Direct-beats-detour pruning (prepare_render step 2.5; same-lang step
    literal 'af', cross-lang edges the BORROW_RELS family {bor, ubor, lbor},
    user decisions Dec 26) on synthetic graphs."""

    def run_pr(self, nodes, edges, rels, trigger=2):
        n2, e2 = graph.prepare_render(nodes, edges, trigger, rels)
        return {n["line_no"] for n in n2}, set(e2)

    def test_triangle_fires(self):
        nodes, edges, rels = detour_graph()
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertEqual(ids, {1, 2, 3, 4})          # w3(5) and w4(6) gone
        self.assertIn((3, 4), e2)                     # direct edge kept
        self.assertNotIn((3, 5), e2)                  # w1->w3 cut (w3 dangled)
        self.assertNotIn((5, 6), e2)                  # detour edge cut

    def test_no_direct_edge_no_fire(self):
        nodes, edges, rels = detour_graph(direct=False)
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertIn(6, ids)                         # detour survives
        self.assertIn((5, 6), e2)
        self.assertIn((3, 5), e2)

    def test_blend_step_spared(self):
        # literal variant: only relation 'af' fires (allergie->allergène is
        # a 'blend' and keeps alergen(ro) in the real energie/ro graph)
        nodes, edges, rels = detour_graph(af_rel="blend")
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertIn(6, ids)
        self.assertIn((5, 6), e2)

    def test_detour_edge_not_bor_no_fire(self):
        nodes, edges, rels = detour_graph(detour_rel="der")
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertIn(6, ids)

    def test_ubor_direct_edge_fires(self):
        # borrowing family (user decision Dec 26): an unadapted-borrowing
        # direct edge fires the triangle, like literal 'bor'
        # (the cinquecento(it) -ubor-> cinquecento(ro) case)
        nodes, edges, rels = detour_graph(direct_rel="ubor")
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertNotIn(6, ids)
        self.assertNotIn((5, 6), e2)

    def test_lbor_detour_edge_fires(self):
        # learned-borrowing detour edge also fires
        nodes, edges, rels = detour_graph(detour_rel="lbor")
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertNotIn(6, ids)

    def test_der_direct_edge_no_fire(self):
        # 'der' is not in the borrowing family: no fire
        nodes, edges, rels = detour_graph(direct_rel="der")
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertIn(6, ids)
        self.assertIn((5, 6), e2)

    def test_w3_other_child_keeps_w1_w3(self):
        # w3 has a second child in another language whose triangle does not
        # fire (no direct w1->tr edge): w1->w3 must survive for that child
        nodes, edges, rels = detour_graph()
        nodes.append({"line_no": 7, "word": "organik", "lang_code": "tr",
                      "role": "descendant"})
        edges.append((5, 7))
        rels[(5, 7)] = frozenset({"bor"})
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertNotIn(6, ids)                      # ro detour still pruned
        self.assertIn(7, ids)                         # tr child survives
        self.assertIn((5, 7), e2)
        self.assertIn((3, 5), e2)                     # w1->w3 kept (deg(w3)=2)

    def test_chained_detours_fixpoint(self):
        # 3 -af-> 5 -af-> 8 -bor-> 9: both triangles fire; the fixpoint must
        # remove the intermediate grey nodes 5 and 8 as well
        nodes, edges, rels = detour_graph()
        nodes += [{"line_no": 8, "word": "antiorganique", "lang_code": "fr",
                   "role": "path"},
                  {"line_no": 9, "word": "antiorganic", "lang_code": "ro",
                   "role": "descendant"}]
        edges += [(5, 8), (8, 9)]
        rels[(5, 8)] = frozenset({"af"})
        rels[(8, 9)] = frozenset({"bor"})
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertEqual(ids, {1, 2, 3, 4})
        self.assertNotIn((5, 8), e2)
        self.assertNotIn((8, 9), e2)

    def test_trigger_as_direct_word(self):
        # the direct w1->w2 edge may point at the trigger itself
        nodes, edges, rels = detour_graph(direct=False)
        edges.append((3, 2))
        rels[(3, 2)] = frozenset({"bor"})
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertIn(2, ids)                         # trigger never pruned
        self.assertNotIn(6, ids)                      # detour pruned via trigger

    def test_w2_must_share_w4_language(self):
        # direct edge into a different language than w4's: no fire
        nodes, edges, rels = detour_graph()
        nodes[5]["lang_code"] = "de"                  # w4 now German
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertIn(6, ids)
        self.assertIn((5, 6), e2)

    def test_no_rels_backward_compatible(self):
        # without edge_rels the detour step is skipped (old behavior)
        nodes, edges, _rels = detour_graph()
        n2, e2 = graph.prepare_render(nodes, edges, 2)
        ids = {n["line_no"] for n in n2}
        self.assertIn(6, ids)
        self.assertIn((5, 6), set(e2))


def form_of_graph(link_rel="form_of"):
    """Synthetic lemma<->inflection graph mirroring the cântar/ro case-3
    shape: 3 centenarius(la, ancestor) -> 2 cântar(ro, trigger) direct;
    3 -link-> 4 centenarium(la, path) [the lemma<->inflection link];
    4 -der-> 5 καντάρι(el, path) -> 2. The 3->4 edge is same-language with
    mixed roles (ancestor->path), so step 1 cuts it unless it is a
    form_of identity link."""
    nodes = [
        {"line_no": 2, "word": "cântar", "lang_code": "ro", "role": "trigger"},
        {"line_no": 3, "word": "centenarius", "lang_code": "la", "role": "ancestor"},
        {"line_no": 4, "word": "centenarium", "lang_code": "la", "role": "path"},
        {"line_no": 5, "word": "καντάρι", "lang_code": "el", "role": "path"},
    ]
    edges = [(3, 2), (3, 4), (4, 5), (5, 2)]
    rels = {(3, 2): frozenset({"der"}), (3, 4): frozenset({link_rel}),
            (4, 5): frozenset({"der"}), (5, 2): frozenset({"der"})}
    return nodes, edges, rels


class TestFormOfEdges(unittest.TestCase):
    """form_of lemma<->inflection identity links (build_edges pass 3,
    Dec 26) are exempt from the step-1 same-language cuts so the link
    stays visible (case 3: centenarium should point to centenarius)."""

    def run_pr(self, nodes, edges, rels):
        n2, e2 = graph.prepare_render(nodes, edges, 2, rels)
        return {n["line_no"] for n in n2}, set(e2)

    def test_form_of_link_kept_despite_same_lang_mixed_roles(self):
        nodes, edges, rels = form_of_graph()
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertEqual(ids, {2, 3, 4, 5})
        self.assertIn((3, 4), e2)          # the identity link survives

    def test_same_edge_with_der_relation_is_cut(self):
        # control: the same same-lang ancestor->path edge with a derivation
        # relation is cut by step 1 (proves the exemption is form_of-specific)
        nodes, edges, rels = form_of_graph(link_rel="der")
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertNotIn((3, 4), e2)

    def test_no_edge_rels_still_cuts(self):
        # backward compatible: without edge_rels there is no form_of signal
        nodes, edges, _rels = form_of_graph()
        n2, e2 = graph.prepare_render(nodes, edges, 2)
        self.assertNotIn((3, 4), set(e2))


class TestSameLangDerivativePruning(unittest.TestCase):
    """Step 2.6 (user decision Dec 26): a green node whose same-language
    parent is also a rendered green node is pruned as redundant —
    vitalitate(ro) because of vital(ro); viperin(ro) has no ro parent and
    stays. form_of identity links are exempt."""

    def vital_graph(self, link_rel="af<surf>", chain=False):
        """1 ancestor(ine-pro) -> 2 trigger(ro); 1 -> 3 vitalis(la, path);
        3 -> 4 vital(fr, path) -> 5 vital(ro, green) [bor];
        3 -af-> 6 vitalitas(la, path) -lbor-> 7 vitalité(fr, path)
        -bor-> 8 vitalitate(ro, green); 5 -link-> 8 [same-lang ro].
        chain=True adds 9 vitalitatete(ro, green): 8 -af-> 9, 7 -bor-> 9."""
        nodes = [
            {"line_no": 1, "word": "*gʷeyh₃-", "lang_code": "ine-pro", "role": "ancestor"},
            {"line_no": 2, "word": "viață", "lang_code": "ro", "role": "trigger"},
            {"line_no": 3, "word": "vitalis", "lang_code": "la", "role": "path"},
            {"line_no": 4, "word": "vital", "lang_code": "fr", "role": "path"},
            {"line_no": 5, "word": "vital", "lang_code": "ro", "role": "descendant"},
            {"line_no": 6, "word": "vitalitas", "lang_code": "la", "role": "path"},
            {"line_no": 7, "word": "vitalité", "lang_code": "fr", "role": "path"},
            {"line_no": 8, "word": "vitalitate", "lang_code": "ro", "role": "descendant"},
        ]
        edges = [(1, 2), (1, 3), (3, 4), (4, 5), (3, 6), (6, 7), (7, 8), (5, 8)]
        rels = {(1, 2): frozenset({"root"}), (1, 3): frozenset({"der"}),
                (3, 4): frozenset({"der"}), (4, 5): frozenset({"bor"}),
                (3, 6): frozenset({"af"}), (6, 7): frozenset({"lbor"}),
                (7, 8): frozenset({"bor"}), (5, 8): frozenset({link_rel})}
        if chain:
            nodes.append({"line_no": 9, "word": "vitalitatete", "lang_code": "ro",
                          "role": "descendant"})
            edges += [(8, 9), (7, 9)]
            rels[(8, 9)] = frozenset({"af"})
            rels[(7, 9)] = frozenset({"bor"})
        return nodes, edges, rels

    def run_pr(self, nodes, edges, rels, trigger=2):
        n2, e2 = graph.prepare_render(nodes, edges, trigger, rels)
        return {n["line_no"] for n in n2}, set(e2)

    def test_same_lang_derivative_pruned_parent_stays(self):
        nodes, edges, rels = self.vital_graph()
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertNotIn(8, ids)                  # vitalitate pruned
        self.assertIn(5, ids)                     # vital stays rendered
        self.assertEqual(ids, {1, 2, 3, 4, 5})     # vitalitas/vitalité dangle out

    def test_form_of_link_exempt(self):
        nodes, edges, rels = self.vital_graph(link_rel="form_of")
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertIn(8, ids)                     # identity link, not derivation
        self.assertIn((5, 8), e2)

    def test_chain_collapses_onto_highest_rendered_ancestor(self):
        nodes, edges, rels = self.vital_graph(chain=True)
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertNotIn(8, ids)
        self.assertNotIn(9, ids)                  # chain below vital also gone
        self.assertIn(5, ids)

    def test_no_same_lang_parent_stays(self):
        # viperin shape: green node with only cross-lang parents
        nodes = [
            {"line_no": 1, "word": "*gʷeyh₃-", "lang_code": "ine-pro", "role": "ancestor"},
            {"line_no": 2, "word": "viață", "lang_code": "ro", "role": "trigger"},
            {"line_no": 3, "word": "vipera", "lang_code": "la", "role": "path"},
            {"line_no": 4, "word": "viperă", "lang_code": "ro", "role": "descendant"},
            {"line_no": 5, "word": "viperinus", "lang_code": "la", "role": "path"},
            {"line_no": 6, "word": "viperin", "lang_code": "ro", "role": "descendant"},
        ]
        edges = [(1, 2), (1, 3), (3, 4), (3, 5), (5, 6)]
        rels = {(1, 2): frozenset({"root"}), (1, 3): frozenset({"root"}),
                (3, 4): frozenset({"inh"}), (3, 5): frozenset({"af"}),
                (5, 6): frozenset({"uder"})}
        ids, e2 = self.run_pr(nodes, edges, rels)
        self.assertEqual(ids, {1, 2, 3, 4, 5, 6})  # viperin stays
        self.assertIn((5, 6), e2)


class TestNeologismCrowding(unittest.TestCase):
    """Step 2.7 (user decision Dec 26): neologism-crowding pruning at
    rendered grc/la nodes with NO rendered same-language descendants.
    Same-target-language greens compete within chain classes (shortest
    qualifying rendered chain: no inh edge, >=1 intermediate, all
    intermediates one language); the shallowest (closure depth) wins;
    exact ties keep one survivor across different words/chains; greens
    with inh or language-mingled chains never compete; cross-class greens
    never compete. Reference: attic/simulate_final3.py + live verification
    on viață/cântar/carte/life (attic/verify_step27.py)."""

    def run_pr(self, nodes, edges, rels, sl, depths, trigger=2, langs=None):
        n2, e2 = graph.prepare_render(nodes, edges, trigger, rels, langs,
                                      sl, depths)
        return {n["line_no"] for n in n2}, set(e2)

    def trio_graph(self):
        """The viață/ro shape. 1 root(ine-pro) -> 2 trigger(ro);
        1 -> 3 βίος(grc,path) -af-> 4 βιωτικός(grc,path) [same-lang grey
        tissue]; 4 -bor-> 5 biotique(fr,path) -bor-> 6 biotic(ro,green)
        [d2, class fr]; 4 -der-> 7 biotic(en,path) -prefix-> 8
        oxybiotic(en,path) -bor-> 9 oxibiotic(ro,green) [d3, class en];
        7 -af-> 10 prebiotic(en,path) -bor-> 11 prebiotic(ro,green)
        [d3, class en]. Node 3 is skipped (rendered grc child 4); node 4
        fires: class fr solo (6 stays), class en ties at d3 -> exactly one
        of 9/11 survives (lowest line_no keeper), cross-class never
        competes (6 is not pruned by the en class)."""
        nodes = [
            {"line_no": 1, "word": "*gʷeyh₃-", "lang_code": "ine-pro", "role": "ancestor"},
            {"line_no": 2, "word": "viață", "lang_code": "ro", "role": "trigger"},
            {"line_no": 3, "word": "βίος", "lang_code": "grc", "role": "path"},
            {"line_no": 4, "word": "βιωτικός", "lang_code": "grc", "role": "path"},
            {"line_no": 5, "word": "biotique", "lang_code": "fr", "role": "path"},
            {"line_no": 6, "word": "biotic", "lang_code": "ro", "role": "descendant"},
            {"line_no": 7, "word": "biotic", "lang_code": "en", "role": "path"},
            {"line_no": 8, "word": "oxybiotic", "lang_code": "en", "role": "path"},
            {"line_no": 9, "word": "oxibiotic", "lang_code": "ro", "role": "descendant"},
            {"line_no": 10, "word": "prebiotic", "lang_code": "en", "role": "path"},
            {"line_no": 11, "word": "prebiotic", "lang_code": "ro", "role": "descendant"},
        ]
        edges = [(1, 2), (1, 3), (3, 4), (4, 5), (5, 6), (4, 7), (7, 8),
                 (8, 9), (7, 10), (10, 11)]
        rels = {(1, 2): frozenset({"root"}), (1, 3): frozenset({"der"}),
                (3, 4): frozenset({"af"}), (4, 5): frozenset({"bor", "der"}),
                (5, 6): frozenset({"bor"}), (4, 7): frozenset({"der"}),
                (7, 8): frozenset({"prefix"}), (8, 9): frozenset({"bor"}),
                (7, 10): frozenset({"af"}), (10, 11): frozenset({"bor"})}
        sl = {(3, 4)}  # βίος has a rendered grc descendant -> skipped
        depths = {(4, 6): 2, (4, 9): 3, (4, 11): 3,
                  (3, 6): 3, (3, 9): 4, (3, 11): 4}
        return nodes, edges, rels, sl, depths

    def test_tie_keeps_exactly_one_and_cross_class_never_competes(self):
        nodes, edges, rels, sl, depths = self.trio_graph()
        ids, e2 = self.run_pr(nodes, edges, rels, sl, depths)
        self.assertIn(6, ids)           # biotic(ro): French class, untouched
        self.assertIn(9, ids)           # oxibiotic(ro): wins the en tie (ln 9)
        self.assertNotIn(11, ids)        # prebiotic(ro): loses the en tie
        self.assertIn(3, ids)           # skipped βίος still rendered
        self.assertIn(4, ids)           # firing βιωτικός still rendered
        self.assertNotIn(10, ids)       # prebiotic(en) dangles out (foreign leaf)

    def test_step_skipped_without_closure_data(self):
        nodes, edges, rels, sl, depths = self.trio_graph()
        n2, e2 = graph.prepare_render(nodes, edges, 2, rels)  # no closure data
        ids = {n["line_no"] for n in n2}
        self.assertIn(6, ids)
        self.assertIn(9, ids)
        self.assertIn(11, ids)          # no pruning without the closure data

    def test_strictly_deeper_same_class_pruned(self):
        """The carte/pangermanist shape. 1 root -> 2 trigger(ro);
        1 -> 3 Germania(la,path) -uder-> 4 germaniste(fr,path) -bor-> 5
        germanist(ro,green) [d2, class fr]; 4 -uder-> 6 pangermaniste(fr,
        path) -bor-> 7 pangermanist(ro,green) [d3, class fr]. (4->6 is uder,
        not af, so step 2.5's detour triangle cannot fire and 2.7 does the
        pruning.) 3 fires (no rendered la descendants)."""
        nodes = [
            {"line_no": 1, "word": "*gʷeyh₃-", "lang_code": "ine-pro", "role": "ancestor"},
            {"line_no": 2, "word": "carte", "lang_code": "ro", "role": "trigger"},
            {"line_no": 3, "word": "Germania", "lang_code": "la", "role": "path"},
            {"line_no": 4, "word": "germaniste", "lang_code": "fr", "role": "path"},
            {"line_no": 5, "word": "germanist", "lang_code": "ro", "role": "descendant"},
            {"line_no": 6, "word": "pangermaniste", "lang_code": "fr", "role": "path"},
            {"line_no": 7, "word": "pangermanist", "lang_code": "ro", "role": "descendant"},
        ]
        edges = [(1, 2), (1, 3), (3, 4), (4, 5), (4, 6), (6, 7)]
        rels = {(1, 2): frozenset({"root"}), (1, 3): frozenset({"der"}),
                (3, 4): frozenset({"uder"}), (4, 5): frozenset({"bor"}),
                (4, 6): frozenset({"uder"}), (6, 7): frozenset({"bor"})}
        sl = set()
        depths = {(3, 5): 2, (3, 7): 3}
        ids, e2 = self.run_pr(nodes, edges, rels, sl, depths)
        self.assertIn(5, ids)           # germanist stays (shallower)
        self.assertNotIn(7, ids)        # pangermanist pruned (d3 > d2, same class)
        self.assertNotIn(6, ids)        # pangermaniste dangles out

    def test_inh_chain_and_direct_edge_never_compete(self):
        """The cântar/chintal shape. 1 root -> 2 trigger(ro);
        1 -> 3 centum(la,path) -af-> 4 centenarius(la,path) [same-lang
        tissue; 3 skipped]; 4 -lbor-> 5 centenar(ro,green) [d1 DIRECT — no
        intermediates, never competes]; 4 -bor-> 6 κεντηνάριον(grc,path)
        -der-> 7 قنطار(ar,path) -der-> 8 quintal(fro,path) -inh-> 9
        quintal(fr,path) -bor-> 10 chintal(ro,green) [chain contains an inh
        edge -> never competes]. 4 fires; nothing is pruned."""
        nodes = [
            {"line_no": 1, "word": "*ḱm̥tóm", "lang_code": "ine-pro", "role": "ancestor"},
            {"line_no": 2, "word": "cântar", "lang_code": "ro", "role": "trigger"},
            {"line_no": 3, "word": "centum", "lang_code": "la", "role": "path"},
            {"line_no": 4, "word": "centenarius", "lang_code": "la", "role": "path"},
            {"line_no": 5, "word": "centenar", "lang_code": "ro", "role": "descendant"},
            {"line_no": 6, "word": "κεντηνάριον", "lang_code": "grc", "role": "path"},
            {"line_no": 7, "word": "قنطار", "lang_code": "ar", "role": "path"},
            {"line_no": 8, "word": "quintal", "lang_code": "fro", "role": "path"},
            {"line_no": 9, "word": "quintal", "lang_code": "fr", "role": "path"},
            {"line_no": 10, "word": "chintal", "lang_code": "ro", "role": "descendant"},
        ]
        edges = [(1, 2), (1, 3), (3, 4), (4, 5), (4, 6), (6, 7), (7, 8),
                 (8, 9), (9, 10)]
        rels = {(1, 2): frozenset({"root"}), (1, 3): frozenset({"der"}),
                (3, 4): frozenset({"af"}), (4, 5): frozenset({"lbor"}),
                (4, 6): frozenset({"bor"}), (6, 7): frozenset({"der"}),
                (7, 8): frozenset({"der"}), (8, 9): frozenset({"inh"}),
                (9, 10): frozenset({"bor"})}
        sl = {(3, 4)}  # centum has a rendered la descendant -> skipped
        depths = {(4, 5): 1, (4, 10): 5, (6, 10): 4}
        ids, e2 = self.run_pr(nodes, edges, rels, sl, depths)
        self.assertEqual(ids, {1, 2, 3, 4, 5, 6, 7, 8, 9, 10})  # all stay

    def test_same_word_and_identical_chain_ties_stay(self):
        """Guards. 1 root -> 2 trigger(ro); 1 -> 3 χάρτης(grc,path) [fires];
        3 -bor-> 4 charta(la,path) -der-> 5 cartă(ro,green) and -der-> 6
        cărturar(ro,green) [both d2 via the IDENTICAL intermediate chain
        (4,) — identical-chain guard]; 3 -bor-> 7 elleipsis(la,path) -bor->
        8 éclipse(fr,green) and 3 -bor-> 9 eclipsis(la,path) -bor-> 10
        éclipse(fr,green) [both d2, class la, different chains but the SAME
        word+lang — same-word guard]. Node 4 (la) also fires but its greens
        are direct (no intermediates) so nothing competes there."""
        nodes = [
            {"line_no": 1, "word": "*gʷeyh₃-", "lang_code": "ine-pro", "role": "ancestor"},
            {"line_no": 2, "word": "carte", "lang_code": "ro", "role": "trigger"},
            {"line_no": 3, "word": "χάρτης", "lang_code": "grc", "role": "path"},
            {"line_no": 4, "word": "charta", "lang_code": "la", "role": "path"},
            {"line_no": 5, "word": "cartă", "lang_code": "ro", "role": "descendant"},
            {"line_no": 6, "word": "cărturar", "lang_code": "ro", "role": "descendant"},
            {"line_no": 7, "word": "elleipsis", "lang_code": "la", "role": "path"},
            {"line_no": 8, "word": "éclipse", "lang_code": "fr", "role": "descendant"},
            {"line_no": 9, "word": "eclipsis", "lang_code": "la", "role": "path"},
            {"line_no": 10, "word": "éclipse", "lang_code": "fr", "role": "descendant"},
        ]
        edges = [(1, 2), (1, 3), (3, 4), (4, 5), (4, 6), (3, 7), (7, 8),
                 (3, 9), (9, 10)]
        rels = {(1, 2): frozenset({"root"}), (1, 3): frozenset({"der"}),
                (3, 4): frozenset({"bor"}), (4, 5): frozenset({"der"}),
                (4, 6): frozenset({"der"}), (3, 7): frozenset({"bor"}),
                (7, 8): frozenset({"bor"}), (3, 9): frozenset({"bor"}),
                (9, 10): frozenset({"bor"})}
        sl = set()
        depths = {(3, 5): 2, (3, 6): 2, (3, 8): 2, (3, 10): 2,
                  (4, 5): 1, (4, 6): 1, (7, 8): 1, (9, 10): 1}
        ids, e2 = self.run_pr(nodes, edges, rels, sl, depths)
        self.assertEqual(ids, {1, 2, 3, 4, 5, 6, 7, 8, 9, 10})  # all stay

    def test_trigger_never_fires(self):
        """1 root(ine-pro) -> 2 trigger(LA) -der-> 3 vita(fr,path) -bor-> 4
        via(ro,green) [d2 class fr]; 2 -der-> 5 vivace(fr,path) -bor-> 6
        vivace(ro,green) [d2 class fr]. The trigger is la with no la
        descendants — it would fire and tie-break 4/6 — but never fires."""
        nodes = [
            {"line_no": 1, "word": "*gʷeyh₃-", "lang_code": "ine-pro", "role": "ancestor"},
            {"line_no": 2, "word": "vita", "lang_code": "la", "role": "trigger"},
            {"line_no": 3, "word": "vita", "lang_code": "fr", "role": "path"},
            {"line_no": 4, "word": "via", "lang_code": "ro", "role": "descendant"},
            {"line_no": 5, "word": "vivace", "lang_code": "fr", "role": "path"},
            {"line_no": 6, "word": "vivace", "lang_code": "ro", "role": "descendant"},
        ]
        edges = [(1, 2), (2, 3), (3, 4), (2, 5), (5, 6)]
        rels = {(1, 2): frozenset({"root"}), (2, 3): frozenset({"der"}),
                (3, 4): frozenset({"bor"}), (2, 5): frozenset({"der"}),
                (5, 6): frozenset({"bor"})}
        sl = set()
        depths = {(2, 4): 2, (2, 6): 2}
        ids, e2 = self.run_pr(nodes, edges, rels, sl, depths)
        self.assertIn(4, ids)
        self.assertIn(6, ids)           # both stay: the trigger never fires


def leaf_graph():
    """Synthetic graph for foreign-leaf pruning tests (mirrors the reported
    viață/ro bug): 1 ancestor(ine-pro) -> 2 trigger(ro); 1 -> 3 path(fr);
    3 -> 4 descendant(ro); 3 -> 5 path(fr) [vivacité — the foreign leaf]."""
    nodes = [
        {"line_no": 1, "word": "*gʷeyh₃-", "lang_code": "ine-pro", "role": "ancestor"},
        {"line_no": 2, "word": "viață", "lang_code": "ro", "role": "trigger"},
        {"line_no": 3, "word": "vivace", "lang_code": "fr", "role": "path"},
        {"line_no": 4, "word": "vivace", "lang_code": "ro", "role": "descendant"},
        {"line_no": 5, "word": "vivacité", "lang_code": "fr", "role": "path"},
    ]
    edges = [(1, 2), (1, 3), (3, 4), (3, 5)]
    return nodes, edges


class TestForeignLeafPruning(unittest.TestCase):
    """Foreign-leaf pruning (prepare_render step 4, user decision Dec 26):
    after all trimming, no leaf node (out-degree 0) outside the interested
    languages remains — the trigger excepted."""

    def test_foreign_leaf_pruned(self):
        nodes, edges = leaf_graph()
        n2, e2 = graph.prepare_render(nodes, edges, 2, lang_codes=["ro"])
        ids = {n["line_no"] for n in n2}
        self.assertEqual(ids, {1, 2, 3, 4})            # vivacité(5) gone
        self.assertEqual(set(e2), {(1, 2), (1, 3), (3, 4)})

    def test_cascade_fixpoint(self):
        # a dangling foreign branch 3 -> 5 -> 6 with no target-language end:
        # removing leaf 6 turns 5 into a leaf, then 3 — all must go
        nodes, edges = leaf_graph()
        nodes.append({"line_no": 6, "word": "vivacités", "lang_code": "fr",
                      "role": "path"})
        edges = [(1, 2), (1, 3), (3, 5), (5, 6)]
        n2, e2 = graph.prepare_render(nodes, edges, 2, lang_codes=["ro"])
        ids = {n["line_no"] for n in n2}
        self.assertEqual(ids, {1, 2})
        self.assertEqual(set(e2), {(1, 2)})

    def test_trigger_exempt_in_foreign_language(self):
        # the trigger stays even when its language is not interested and it
        # is a leaf (it is the graph's subject)
        nodes = [
            {"line_no": 1, "word": "vivacitas", "lang_code": "la", "role": "ancestor"},
            {"line_no": 2, "word": "vivacité", "lang_code": "fr", "role": "trigger"},
        ]
        n2, e2 = graph.prepare_render(nodes, [(1, 2)], 2, lang_codes=["ro"])
        self.assertEqual({n["line_no"] for n in n2}, {1, 2})
        self.assertEqual(set(e2), {(1, 2)})

    def test_foreign_ancestor_leaf_pruned(self):
        # ancestor 3's only out-edge (3->4) is a same-lang cut (chain->path),
        # leaving 3 a foreign leaf with only the incoming edge 1->3
        nodes = [
            {"line_no": 1, "word": "*gʷeyh₃-", "lang_code": "ine-pro", "role": "ancestor"},
            {"line_no": 2, "word": "viață", "lang_code": "ro", "role": "trigger"},
            {"line_no": 3, "word": "vivace", "lang_code": "fr", "role": "ancestor"},
            {"line_no": 4, "word": "vivacité", "lang_code": "fr", "role": "path"},
        ]
        n2, e2 = graph.prepare_render(nodes, [(1, 2), (1, 3), (3, 4)], 2,
                                      lang_codes=["ro"])
        self.assertEqual({n["line_no"] for n in n2}, {1, 2})
        self.assertEqual(set(e2), {(1, 2)})

    def test_interested_language_leaf_kept(self):
        # the rule is about language, not role: a path-role leaf in an
        # interested language survives
        nodes, edges = leaf_graph()
        nodes[4]["lang_code"] = "ro"
        nodes[4]["word"] = "vivacitate"
        n2, e2 = graph.prepare_render(nodes, edges, 2, lang_codes=["ro"])
        ids = {n["line_no"] for n in n2}
        self.assertIn(5, ids)
        self.assertIn((3, 5), set(e2))

    def test_lang_codes_inferred_when_absent(self):
        # no lang_codes passed -> inferred from descendant roles (all ro
        # here), so the fr leaf is still pruned
        nodes, edges = leaf_graph()
        n2, e2 = graph.prepare_render(nodes, edges, 2)
        ids = {n["line_no"] for n in n2}
        self.assertNotIn(5, ids)
        self.assertIn(4, ids)

    def test_no_descendants_no_signal_skips(self):
        # no descendant-role nodes and no lang_codes -> no interested-
        # language signal, step skipped (backward compatible)
        nodes = [
            {"line_no": 1, "word": "vivacitas", "lang_code": "la", "role": "ancestor"},
            {"line_no": 2, "word": "vivacité", "lang_code": "fr", "role": "trigger"},
            {"line_no": 3, "word": "vivace", "lang_code": "fr", "role": "path"},
        ]
        n2, e2 = graph.prepare_render(nodes, [(1, 2), (1, 3)], 2)
        self.assertIn(3, {n["line_no"] for n in n2})   # foreign leaf kept

    def test_stranded_node_connectivity_reprune(self):
        # dropping foreign leaf 5 strands 4 (ro), whose only link ran
        # through 5: the leaf rule alone would leave 4 floating, so the
        # connectivity re-prune must remove it (helper called directly on
        # a post-trimming graph state)
        nodes = [
            {"line_no": 1, "word": "vivacitas", "lang_code": "la", "role": "path"},
            {"line_no": 2, "word": "viață", "lang_code": "ro", "role": "trigger"},
            {"line_no": 4, "word": "vivace", "lang_code": "ro", "role": "descendant"},
            {"line_no": 5, "word": "vivacité", "lang_code": "fr", "role": "path"},
        ]
        n2, e2 = graph._prune_foreign_leaves(
            nodes, [(1, 2), (1, 5), (4, 5)], 2, ["ro"])
        self.assertEqual({n["line_no"] for n in n2}, {1, 2})
        self.assertEqual(set(e2), {(1, 2)})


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

    def test_graph_pdf_tab_title(self):
        # the browser tab title comes from the PDF /Title metadata:
        # "word (lang_code) [lang_codes]" (user decision, Dec 26)
        import io
        from pypdf import PdfReader
        r = self.client.get("/graph?line=17921&langs=fr")  # mother (en), fr targets
        self.assertEqual(r.status_code, 200)
        reader = PdfReader(io.BytesIO(r.data))
        self.assertEqual(reader.metadata.title, "mother (en) [fr]")

    def test_graph_too_large(self):
        # quickly (line 88619) with en+fr -> 1273 nodes > default cap 1000
        # (history: 1072 -> 1079 -> 1137 after the late rebuild -> 1273 with
        # the live up-BFS, Dec 26 late)
        r = self.client.get("/graph?line=88619&langs=en,fr")
        self.assertEqual(r.status_code, 413)
        self.assertIn(b"Graph too large", r.data)
        self.assertIn(b"1273", r.data)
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
        # quickly (line 88619): cookie loi=fr -> 190-node PDF; the entry-language
        # fallback (en) would be 1074 nodes -> 413, so 200 proves the cookie
        # was read (post-rebuild Dec 26 evening; was 189 / 1058)
        client.set_cookie("loi", "fr")
        r = client.get("/graph?line=88619")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, "application/pdf")
        # URL param wins over the cookie: en,fr -> 1079 nodes -> 413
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
