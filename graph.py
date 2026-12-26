"""Etymology graph generation: live up-BFS + precomputed closure -> DOT -> Graphviz PDF.

Runtime semantics (decided Dec 26 with the user; see .vibe/SCOPE.md):
- Nodes: the trigger entry (highlighted), ALL its ancestors (any language,
  any depth), every descendant of those ancestors that belongs to one of the
  target (interested) languages, plus the intermediate path nodes needed to
  connect those descendants to the ancestors with real documented edges
  (rendered greyed out, per user decision). Ancestors come from a LIVE
  upward BFS over the full edges table following EVERY edge type (form_of
  and affix-role edges included — user decision Dec 26: "any sort of edge
  should contribute to going up in the initial phase"); the precomputed
  closure table (affix-filtered, form_of-excluded) is used only for the
  descendants/relatives phase and the path nodes.
- Refuse (GraphTooLarge) when the rendered graph would exceed the node cap
  (default 1000, env GRAPH_NODE_CAP; raised from 500 on Dec 26 after measuring
  that productive PIE roots overflow 500 even single-language).
- Transitive reduction (user decision, Dec 26): an edge u->v is not rendered
  when v is still reachable from u through other drawn edges (A->B, B->C,
  A->C renders without A->C). Reachability between all node pairs is
  preserved; see transitive_reduction().
- Direct-beats-detour pruning (user decision, Dec 26): when a word w1 in a
  non-target language reaches a target language directly (w1 -bor-> w2), a
  detour through w1's same-language af-derivative (w1 -af-> w3 in the same
  language, then w3 -bor-> w4 into the same target language) is cut — w4 is
  just the borrowing of a derivative of a word whose own target-language
  borrowing is already shown. Render-time only (prepare_render step 2.5;
  same-lang step literal 'af', cross-lang edges the BORROW_RELS family);
  needs the relation sets in stats["edge_rels"].
- Foreign-leaf pruning (user decision, Dec 26): after all other trimming no
  leaf node (out-degree 0) remains whose language is not one of the
  interested languages — the trigger excepted (prepare_render step 4,
  iterated to a fixpoint plus a connectivity re-prune). E.g. vivacité(fr)
  no longer dangles as a final node in the viață/ro graph.
- Neologism-crowding pruning (user decision, Dec 26): at a rendered node in
  a neologism-prone language (NEOLOGISM_PRONE_LANGS, see
  neologism_languages.py — grc/la) with no rendered same-language
  descendants, same-target-language green descendants compete within chain
  classes (rendered chains with no inh edge, all intermediates in one
  language); the shallowest wins, exact ties keep one survivor across
  different words/chains. Cross-class greens never compete. E.g. in
  viață/ro, grc βιωτικός fires and exactly one of oxibiotic/prebiotic(ro)
  survives (English-class tie at d3), while biotic(ro) (French chain, d2)
  is a different class and stays; grc βίος is skipped (rendered Greek
  children) so aerobic/biologie/etc. stay (prepare_render step 2.7).
- Reconstructions (*-prefixed words / "-pro" proto-languages) get a dashed
  border.
- Clickable nodes (user decision, Dec 26): every node carries a DOT URL
  attribute pointing at its real Wiktionary page
  (https://en.wiktionary.org/wiki/<word>#<Language>; reconstructions under
  Reconstruction:<Language>/<word>), which graphviz embeds as a link
  annotation in the PDF — see wiktionary_url().
- Word infobox nodes (user decision, Dec 26): HTML-like labels, three rows —
  language · pos (normal size), word lemma (large, bold; etymology number
  appended as a <SUP> superscript when present), gloss (small, italic).
  The gloss is the first gloss of each of the first three senses,
  concatenated and numbered "1. ...; 2. ..." when several, bare when
  single (_concat_glosses), then hard-truncated to 120 chars via ellipsis
  and force-wrapped every 30 chars (_gloss_lines). Canvas background is
  dark grey (#2b2b2b) and arrows very light grey (#d3d3d3); the caption
  font is light so it stays readable on the dark canvas.

Path nodes are computed as: ancestors of the target-language descendants
INTERSECT descendants of the trigger's ancestors. Every node on some
ancestor -> descendant path satisfies both, so the induced subgraph on the
final node set is connected through real edges only (no shortcut edges).

The affix-hub filter constants below are copied verbatim from
build_closure.py (not importable: it runs main() at module level). The
closure TABLE is built from the affix-filtered graph and node-set
membership still comes from it, so affix hubs are not pulled into the
graph. However (user decision, biomass->bios session): at render time,
fetch_graph step 5 draws every documented edge whose both endpoints are
already in the node set (no affix filter), and step 5b re-labels the
trigger's upward chain over those unfiltered edges as blue ancestors, so
etymologically-central combining forms (bio-, βιο-) render their real
history even though the closure table never traversed it.
"""

import io
import os
import shutil
import subprocess
from collections import deque
from urllib.parse import quote

from psycopg.rows import dict_row
from pypdf import PdfReader, PdfWriter

from neologism_languages import NEOLOGISM_PRONE_LANGS

# --- copied verbatim from build_closure.py (keep in sync!) ---
AFFIX_POS = ("suffix", "prefix", "interfix", "circumfix", "infix", "combining_form")
AFFIX_ROLES = ("suffix", "prefix", "infix", "circumfix", "interfix")
AFFIX_ROLE_RE = r"^\+(suf|pre|suffix|prefix|infix|affix|af|circumfix|interfix)$"
# --- end copy ---

# Borrowing-relation family accepted on the cross-language edges of the
# direct-beats-detour triangle (user decision, Dec 26: widened from literal
# 'bor' so unadapted/learned borrowings fire too — e.g. the cinquecento(it)
# -ubor-> cinquecento(ro) direct edge vs the cinquecentista(it) -bor->
# cinquecentist(ro) detour). The same-language step stays literal 'af'.
BORROW_RELS = frozenset({"bor", "ubor", "lbor"})

GRAPH_NODE_CAP = int(os.environ.get("GRAPH_NODE_CAP", "1000"))
DOT_TIMEOUT = int(os.environ.get("GRAPHVIZ_TIMEOUT", "120"))

# Font stack for all PDF text (graph caption, node labels, edge labels).
# pango (graphviz's -Tpdf renderer) honors a comma-separated family list:
# the first installed family wins, with per-character fallback for glyphs it
# lacks. The old default "Helvetica" maps to Arial on Windows, which lacks
# PIE subscript digits (U+2080-2089), Arabic and most non-Latin scripts —
# those rendered as hex-box tofu (measured Dec 26 over the 19k non-ASCII
# chars in RELEVANT entries: Helvetica renders ~21%, this stack ~90%; the
# remainder are rare scripts needing script-specific Noto fonts). Segoe UI
# first keeps the current Arial-like look on Windows; Noto Sans/DejaVu Sans
# cover Linux (the VPS deployment); sans-serif is the generic last resort.
# Override with ETYGRAPH_FONT (single family or another comma list).
GRAPHVIZ_FONT = os.environ.get(
    "ETYGRAPH_FONT", "Segoe UI, Noto Sans, DejaVu Sans, sans-serif"
)

ROLE_STYLE = {
    "trigger": {"fillcolor": "#ffd966", "color": "#bf9000", "penwidth": "2.5"},
    "ancestor": {"fillcolor": "#dae8fc", "color": "#6c8ebf"},
    "descendant": {"fillcolor": "#d5e8d4", "color": "#82b366"},
    "path": {"fillcolor": "#f5f5f5", "color": "#d9d9d9", "fontcolor": "#8c8c8c"},
}


class GraphTooLarge(Exception):
    """The rendered graph would exceed the node cap."""

    def __init__(self, node_count, cap, stats):
        super().__init__(f"graph would have {node_count} nodes (cap {cap})")
        self.node_count = node_count
        self.cap = cap
        self.stats = stats


class GraphvizError(Exception):
    """dot(1) failed, timed out, or was not found."""


def _up_bfs_ancestors(cur, trigger_line_no, cap):
    """Live upward BFS over the FULL edges table, following every edge type.

    User decision (Dec 26, sânge session): "any sort of edge should
    contribute to going up in the initial phase" — form_of and affix-role
    edges included. This replaces the old closure-table ancestor lookup:
    the closure TABLE stays affix-filtered and form_of-excluded (it
    materializes all reachable pairs and would explode), but upward
    membership must not depend on those filters — e.g. sânge(ro) reaches
    sanguinem(la) via inh, then sanguis(la) via form_of, then itc-pro
    *sangwens via inh.

    Up-walks follow INCOMING edges (target = current node = the entry
    carrying the reference), which are few per node; the hub explosion
    only exists downward (hub sources with many outgoing edges), where
    fetch_graph step 2 still uses the filtered closure. edges_target_idx
    serves every hop. Cycle-safe via the seen set; BFS guarantees min
    depth. Returns {line_no: min hops from the trigger}.

    Raises GraphTooLarge when the ancestor set alone exceeds cap (stats
    are provisional: the descendants phase has not run yet).
    """
    ancestors = {}
    seen = {trigger_line_no}
    frontier = [trigger_line_no]
    depth = 0
    while frontier:
        depth += 1
        cur.execute(
            """SELECT DISTINCT source_line_no FROM edges
               WHERE target_line_no = ANY(%s)""",
            (frontier,),
        )
        nxt = []
        for r in cur.fetchall():
            v = r["source_line_no"]
            if v in seen:
                continue
            seen.add(v)
            ancestors[v] = depth
            nxt.append(v)
        if len(seen) > cap:
            raise GraphTooLarge(
                len(seen), cap,
                {"ancestors": len(ancestors), "descendants": 0,
                 "path_nodes": 0, "nodes": len(seen), "lang_counts": {}},
            )
        frontier = nxt
    return ancestors


def fetch_graph(conn, trigger_line_no, lang_codes, cap=GRAPH_NODE_CAP):
    """Collect nodes + edges for the graph around one entry.

    Returns (nodes, edges, stats):
      nodes — list of dicts: line_no, word, lang_code, lang_name, pos,
              etymology_number, gloss (first glosses of the first 3 senses,
              concatenated/numbered via _concat_glosses, "" when none),
              role ("trigger"|"ancestor"|"descendant"|"path")
      edges — list of (source_line_no, target_line_no), ancestor -> descendant
      stats — dict: ancestors, descendants, path_nodes, nodes, lang_counts,
              edge_rels — dict (source, target) -> frozenset of relation
              names for each edge pair (feeds prepare_render's detour
              pruning via build_dot; absent on GraphTooLarge raises)
    Raises GraphTooLarge when the node cap would be exceeded.
    """
    cur = conn.cursor(row_factory=dict_row)

    # 1. All ancestors of the trigger (any language, any depth) — live
    #    upward BFS over the full edges table, every edge type (see helper).
    ancestors = _up_bfs_ancestors(cur, trigger_line_no, cap)

    # 2. Descendants of those ancestors in the target languages.
    descendants = {}  # line_no -> target_lang
    lang_counts = {}
    if ancestors:
        cur.execute(
            """SELECT DISTINCT target_line_no, target_lang FROM closure
               WHERE source_line_no = ANY(%s) AND target_lang = ANY(%s)""",
            (list(ancestors), list(lang_codes)),
        )
        for r in cur.fetchall():
            # A node the live up-BFS already reached (step 1) renders as a
            # blue ancestor (step 4 role precedence), never as a green
            # relative — keep it out of the descendants set so stats and
            # the caption's per-language counts stay coherent.
            if r["target_line_no"] in ancestors:
                continue
            descendants[r["target_line_no"]] = r["target_lang"]
            lang_counts[r["target_lang"]] = lang_counts.get(r["target_lang"], 0) + 1

    base = set(ancestors) | set(descendants) | {trigger_line_no}
    stats = {
        "ancestors": len(ancestors),
        "descendants": len(descendants),
        "path_nodes": 0,
        "nodes": len(base),
        "lang_counts": lang_counts,
    }
    if len(base) > cap:
        cur.close()
        raise GraphTooLarge(len(base), cap, stats)

    # 3. Path nodes: ancestors of the descendants that are themselves
    #    descendants of the trigger's ancestors (nodes on some
    #    ancestor -> descendant path). Keeps the graph connected with real
    #    edges only.
    path = set()
    if descendants:
        cur.execute(
            """SELECT DISTINCT source_line_no AS v FROM closure
               WHERE target_line_no = ANY(%s)""",
            (list(descendants),),
        )
        anc_of_desc = {r["v"] for r in cur.fetchall()}
        if anc_of_desc:
            cur.execute(
                """SELECT DISTINCT target_line_no AS v FROM closure
                   WHERE source_line_no = ANY(%s) AND target_line_no = ANY(%s)""",
                (list(ancestors), list(anc_of_desc)),
            )
            path = (
                {r["v"] for r in cur.fetchall()}
                - set(ancestors)
                - set(descendants)
                - {trigger_line_no}
            )

    node_ids = base | path
    stats["path_nodes"] = len(path)
    stats["nodes"] = len(node_ids)
    if len(node_ids) > cap:
        cur.close()
        raise GraphTooLarge(len(node_ids), cap, stats)

    # 4. Node details. The senses JSONB comes along and the gloss string is
    #    built in Python (_concat_glosses): measured negligible at query
    #    time (~2-5 ms per graph on 552 nodes, Dec 26), so no extra column.
    cur.execute(
        """SELECT e.line_no, e.word, e.lang_code, e.pos, e.etymology_number,
                  l.name AS lang_name,
                  e.json->'senses' AS senses
           FROM entries e LEFT JOIN languages l ON l.code = e.lang_code
           WHERE e.line_no = ANY(%s)""",
        (list(node_ids),),
    )
    nodes = []
    for r in cur.fetchall():
        r["gloss"] = _concat_glosses(r.pop("senses"))
        if r["line_no"] == trigger_line_no:
            role = "trigger"
        elif r["line_no"] in ancestors:
            role = "ancestor"
        elif r["line_no"] in descendants:
            role = "descendant"
        else:
            role = "path"
        r["role"] = role
        nodes.append(r)

    # 5. Direct edges inside the node set, from the FULL edges table (no
    #    affix-hub filter, form_of included). User decision (biomass->bios
    #    session): at render time we draw every documented edge whose BOTH
    #    endpoints are already in the node set, so etymologically-central
    #    combining forms (bio-, βιο-) and lemma<->inflection identity links
    #    (sanguis->sanguinem) show their real links. Node-set membership
    #    comes from the live up-BFS (step 1) plus the filtered closure
    #    (steps 2-3), so hubs are not pulled in — only edges between
    #    already-present nodes are added. The up-BFS labels the upward
    #    chain directly, so prepare_render step 1 keeps these edges.
    #    The relation column feeds stats["edge_rels"] (relation set per edge
    #    pair), consumed by prepare_render's detour pruning via build_dot.
    cur.execute(
        """SELECT DISTINCT ed.source_line_no, ed.target_line_no, ed.relation
           FROM edges ed
           WHERE ed.source_line_no = ANY(%s)
             AND ed.target_line_no = ANY(%s)""",
        (list(node_ids), list(node_ids)),
    )
    edges = []
    seen_pairs = set()
    edge_rels = {}
    for r in cur.fetchall():
        pair = (r["source_line_no"], r["target_line_no"])
        edge_rels.setdefault(pair, set()).add(r["relation"])
        if pair not in seen_pairs:
            seen_pairs.add(pair)
            edges.append(pair)
    stats["edge_rels"] = {p: frozenset(rs) for p, rs in edge_rels.items()}

    # (The old step 5b render-time relabel pass is gone: the live up-BFS in
    # step 1 already reaches and labels every upward node — via form_of and
    # affix-role edges included — so there is nothing left to relabel.)

    # 6. Closure data for prepare_render step 2.7 (neologism-crowding
    #    pruning): (a) same-language closure pairs inside the node set —
    #    the skip check ("a grc/la node WITH rendered same-language
    #    descendants is a productive classical root, all branches
    #    preserved"); (b) closure depths from every node to every green
    #    (descendant-role) node — the "distance" the pruning compares
    #    (user's viață example: biotic d2 vs oxibiotic/prebiotic d3 from
    #    grc βιωτικός). closure excludes form_of edges natively, so
    #    identity links never count as same-language descendants.
    cur.execute(
        """SELECT source_line_no, target_line_no FROM closure
           WHERE source_line_no = ANY(%s) AND target_line_no = ANY(%s)
             AND source_lang = target_lang""",
        (list(node_ids), list(node_ids)),
    )
    stats["closure_same_lang"] = {(r["source_line_no"], r["target_line_no"])
                                  for r in cur.fetchall()}
    green_ids = [n["line_no"] for n in nodes if n["role"] == "descendant"]
    if green_ids:
        cur.execute(
            """SELECT source_line_no, target_line_no, depth FROM closure
               WHERE source_line_no = ANY(%s) AND target_line_no = ANY(%s)""",
            (list(node_ids), green_ids),
        )
        stats["closure_depths"] = {
            (r["source_line_no"], r["target_line_no"]): r["depth"]
            for r in cur.fetchall()
        }
    else:
        stats["closure_depths"] = {}
    cur.close()
    return nodes, edges, stats


def _esc(s):
    """Escape a string for a DOT double-quoted value (newlines -> \\n)."""
    return (
        str(s)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\n")
    )


def _is_reconstruction(node):
    word = node["word"] or ""
    lang = node["lang_code"] or ""
    return word.startswith("*") or lang.endswith("-pro")


WIKTIONARY_BASE = "https://en.wiktionary.org/wiki/"


def _wiki_segment(s):
    """One MediaWiki path/anchor segment: spaces -> underscores (MediaWiki
    convention, verified against live section ids like 'Old_Irish'), then
    percent-encode everything else non-trivial."""
    return quote(str(s).replace(" ", "_"), safe="")


def wiktionary_url(node):
    """Real Wiktionary page URL for a graph node — emitted as the node's
    DOT URL attribute so the rendered PDF carries clickable link annotations
    (user decision, Dec 26): https://en.wiktionary.org/wiki/mass#English.

    Reconstructions (*-prefixed words / "-pro" proto-languages, same test as
    _is_reconstruction) live in the Reconstruction: namespace —
    Reconstruction:Proto-Germanic/dagaz — whose pages carry the same
    language-name <h2> anchor (verified live). The anchor is the language
    NAME (lang_name), spaces -> underscores; deeper anchors (POS /
    Etymology N) are not constructed: MediaWiki de-duplicates repeated
    section ids with global sequence suffixes (Noun, Noun_2, ...), so only
    the language-level anchor is reliable.

    Returns "" when no reliable page can be built: no word, or a
    reconstruction without a language name (the Reconstruction: path needs
    it) — better no link than a wrong link."""
    word = (node.get("word") or "").strip()
    if not word:
        return ""
    lang_name = (node.get("lang_name") or "").strip()
    if _is_reconstruction(node):
        if not lang_name:
            return ""
        title = "Reconstruction:{}/{}".format(
            _wiki_segment(lang_name), _wiki_segment(word.lstrip("*")))
    else:
        title = _wiki_segment(word)
    url = WIKTIONARY_BASE + title
    if lang_name:
        url += "#" + _wiki_segment(lang_name)
    return url


GLOSS_MAX_CHARS = 120  # hard truncation limit for the infobox gloss (incl. ellipsis)
GLOSS_WRAP_CHARS = 30  # forced wrap: newline after each this-many characters


def _esc_html(s):
    """Escape a string for Graphviz HTML-like label text."""
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _concat_glosses(senses):
    """Build the infobox gloss string from an entry's trimmed senses JSON
    (user decision, Dec 26): the first gloss of each of the first three
    senses, numbered "1. ...; 2. ...; 3. ..." when there are several and
    bare when there is only one. Senses without glosses are skipped.
    Truncation and wrapping happen later in _gloss_lines."""
    glosses = []
    if isinstance(senses, list):
        for sense in senses[:3]:
            if not isinstance(sense, dict):
                continue
            g = sense.get("glosses")
            if isinstance(g, list) and g:
                first = str(g[0]).strip()
                if first:
                    glosses.append(first)
    if not glosses:
        return ""
    if len(glosses) == 1:
        return glosses[0]
    return "; ".join(f"{i + 1}. {g}" for i, g in enumerate(glosses))


def _gloss_lines(gloss):
    """Prepare the infobox gloss (user decision, Dec 26): collapse whitespace,
    hard-truncate to GLOSS_MAX_CHARS characters via ellipsis, then force a
    newline after each GLOSS_WRAP_CHARS characters. Returns the list of
    lines ([] when there is no gloss)."""
    if not gloss:
        return []
    text = " ".join(str(gloss).split())
    if not text:
        return []
    if len(text) > GLOSS_MAX_CHARS:
        text = text[: GLOSS_MAX_CHARS - 3].rstrip() + "..."
    return [
        text[i : i + GLOSS_WRAP_CHARS]
        for i in range(0, len(text), GLOSS_WRAP_CHARS)
    ]


def _node_label(node):
    """HTML-like label implementing the word infobox (user decision, Dec 26):

    row 1: language · pos         — normal size
    row 2: word lemma             — large, bold, with the etymology number
                                     as a <SUP> superscript when present
    row 3: gloss                  — small, italic (concatenated by
                                     _concat_glosses, truncated/wrapped by
                                     _gloss_lines)

    The label renders inside the usual shaped/filled node box, so role
    colors, the rounded style and the dashed reconstruction border are
    unchanged. The path role's grey fontcolor is applied via <FONT COLOR>
    because node-level fontcolor does not style HTML-like labels.
    """
    fontcolor = ROLE_STYLE[node["role"]].get("fontcolor")

    def font(size, inner):
        color = f' COLOR="{fontcolor}"' if fontcolor else ""
        return f'<FONT POINT-SIZE="{size}"{color}>{inner}</FONT>'

    rows = []
    # row 1: language · pos (normal size); language name only, no code
    # (user decision, Dec 26) — fall back to the code when no name exists
    lang = node["lang_name"] or node["lang_code"] or ""
    row1 = " · ".join(p for p in (lang, node["pos"]) if p)
    if row1:
        rows.append(
            f'<TR><TD ALIGN="CENTER">{font(11, _esc_html(row1))}</TD></TR>'
        )
    # row 2: word lemma (large, bold) + etymology number as a superscript
    # directly appended when present (user decision, Dec 26)
    word = node["word"] or f'(line {node["line_no"]})'
    lemma = _esc_html(word)
    if node["etymology_number"]:
        lemma += f'<SUP>{_esc_html(node["etymology_number"])}</SUP>'
    rows.append(
        f'<TR><TD ALIGN="CENTER">{font(16, "<B>" + lemma + "</B>")}</TD></TR>'
    )
    # row 3: gloss (small, italic)
    lines = _gloss_lines(node.get("gloss"))
    if lines:
        gloss = "<BR/>".join(_esc_html(l) for l in lines)
        rows.append(
            f'<TR><TD ALIGN="CENTER" BALIGN="CENTER">'
            f'{font(9, "<I>" + gloss + "</I>")}</TD></TR>'
        )
    return (
        '<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="2">'
        + "".join(rows)
        + "</TABLE>"
    )


def prepare_render(nodes, edges, trigger_line_no, edge_rels=None,
                   lang_codes=None, closure_same_lang=None,
                   closure_depths=None):
    """Render-time trimming (user decisions, Dec 26). All trimming happens
    here, before DOT rendering; fetch_graph only adds the provenance data
    the steps need: stats["edge_rels"] (edge-relation sets, steps 2.5/2.6)
    and stats["closure_same_lang"] + stats["closure_depths"] (step 2.7).
    edge_rels (optional) maps an edge pair (source, target) to
    its set of relation names — stats["edge_rels"] from fetch_graph; when
    None/empty the detour step (2.5) is skipped (backward compatible).
    closure_same_lang / closure_depths (optional) are the closure pairs
    fetch_graph collects for step 2.7; when either is None that step is
    skipped (backward compatible).

    1. Same-language edges are cut except (a) edges on the trigger's upward
       chain (both endpoints ancestors/trigger — "you need it to go up"),
       (b) edges starting at the trigger (its downward links), (c) grey
       connective tissue: same-language edges between path-role nodes in
       non-target languages (kept so dual-parentage cognates like
       biologic(ro) survive via their French chains — user choice Dec 26),
       and (d) form_of lemma<->inflection identity links (never cut —
       user decision Dec 26, coordinated with the build_edges pass-3
       session; the case-3 goal is that this link stays visible).
       Ancestor->cloud and green-sourced same-language edges are cut.
    2. First-green-per-path node pruning: a target-language (green,
       role=descendant) node survives only if some path from the trigger's
       chain reaches it through non-green nodes only (so biologic(ro)
       survives via fr biologique, but agrobiologic, whose only parent is
       green, is removed). Everything below the first green node goes, then
       anything disconnected from the trigger (undirected) is pruned.
    2.5 Direct-beats-detour pruning (user decision, Dec 26; needs
       edge_rels): on the living graph, a triangle
           w1(l1) -af-> w3(l1)   same-language step, relation 'af'
           w1(l1) -bor-> w2(l2)  direct edge into target language l2
           w3(l1) -bor-> w4(l2)  detour edge into the same l2
       (w1, w3 ancestor/path — never green, never the trigger; w4 a green
       descendant; w2 a green descendant or the trigger in w4's language,
       w2 != w4; both bor edges cross-language) means w4 is just the
       borrowing of an l1-internal derivative of a word whose own l2
       borrowing is already shown — cut the detour edge w3->w4, and cut
       w1->w3 too when w3 dangles without them (iterated to a fixpoint, so
       chained detours lose their intermediate grey nodes; w3's non-detour
       children keep their route). Then re-run the connectivity prune.
       Relation matching (user decision, Dec 26): the same-lang step stays
       literal 'af' (a same-lang step with another relation, e.g. 'blend',
       as in allergie->allergène, does not fire); the two cross-lang edges
       accept the BORROW_RELS family {bor, ubor, lbor} instead of literal
       'bor' only, so unadapted/learned borrowings fire too (e.g. the
       cinquecento(it) -ubor-> cinquecento(ro) direct edge against the
       cinquecentista(it) -bor-> cinquecentist(ro) detour).
    2.6 Same-language derivative pruning (user decision, Dec 26): a green
       node whose same-language parent is also a rendered green node is
       pruned as redundant — vitalitate(ro) because of vital(ro);
       viperin(ro) has no ro parent and stays. See
       _prune_same_lang_derivatives.
    2.7 Neologism-crowding pruning (user decision, Dec 26; needs
       closure_same_lang + closure_depths): a rendered node in a
       neologism-prone language (NEOLOGISM_PRONE_LANGS — grc, la) that has
       NO rendered same-language descendants is a neologism source; a
       flagged node WITH same-language descendants is a productive
       classical root and all its branches are preserved (grc βίος keeps
       its cloud because βιωτικός/βιογραφία/κοινόβιος are rendered; the
       trigger never fires). At a neologism source, its same-target-
       language green descendants compete within chain classes: a green
       qualifies via a rendered chain from the source with no inh edge,
       >=1 intermediate node, and all intermediates in one language (the
       class, taken from its shortest qualifying chain). Greens without a
       qualifying chain never compete — inh chains (vivo(la)->via(ro)) and
       language-mingled chains (charta(la)->carte(fro)->Karte(de)->
       landcartă(ro)) are natural vocabulary, not neologism crowding.
       Within a class the shallowest green (closure depth) wins; exact
       ties keep one survivor (lowest line_no) — except same-word
       duplicates (POS/etymology-number entries) and greens reaching the
       source through the identical intermediate chain, which all stay.
       Cross-class greens never compete (biotic(ro)'s French chain does
       not prune oxibiotic(ro)'s English chain; within the English class
       oxibiotic/prebiotic tie at d3 and exactly one survives). See
       _prune_neologism_crowding.
    3. Transitive reduction on the final graph.
    4. Foreign-leaf pruning (user decision, Dec 26): no leaf node
       (out-degree 0) remains whose lang_code is not one of the interested
       languages — the trigger excepted. Removal iterates to a fixpoint
       (dropping a leaf can turn its parent into a leaf) and re-runs the
       undirected connectivity prune, since dropping a leaf can strand a
       node whose only link ran through it. lang_codes (optional) is the
       interested-language set; when None it is inferred from the
       descendant-role nodes (fetch_graph only creates those in the
       interested languages), and when that set comes out empty the step
       is skipped (no signal — backward compatible).

    Returns (nodes, edges) ready for build_dot.
    """
    byid = {n["line_no"]: n for n in nodes}
    chain = {n["line_no"] for n in nodes if n["role"] in ("ancestor", "trigger")}
    green = {n["line_no"] for n in nodes if n["role"] == "descendant"}

    # 1. same-language edge cuts
    kept_edges = []
    for s, t in edges:
        # lemma<->inflection identity links (relation 'form_of', from
        # build_edges pass 3, Dec 26): never cut — they are not derivation
        # clutter, they are the case-3 link itself ("centenarium should
        # point to centenarius"). Inert until form_of edges exist in the
        # DB; all later steps (detours, TR, foreign-leaf) still apply.
        if edge_rels and "form_of" in edge_rels.get((s, t), ()):
            kept_edges.append((s, t))
            continue
        if byid[s]["lang_code"] == byid[t]["lang_code"]:
            if (s in chain and t in chain) or s == trigger_line_no:
                pass  # keep: upward chain / trigger's downward links
            elif byid[s]["role"] == "path" and byid[t]["role"] == "path":
                pass  # keep: grey connective tissue (user choice, Dec 26)
            else:
                continue  # cut
        kept_edges.append((s, t))

    # 2. first-green-per-path pruning on the cut graph
    adj = {}
    radj = {}
    for s, t in kept_edges:
        adj.setdefault(s, set()).add(t)
        radj.setdefault(t, set()).add(s)
    reached = set(chain)
    queue = deque(chain)
    while queue:
        u = queue.popleft()
        for v in adj.get(u, ()):
            if v not in green and v not in reached:
                reached.add(v)
                queue.append(v)
    kept_green = {v for v in green if any(u in reached for u in radj.get(v, ()))}
    alive = reached | kept_green
    # connectivity prune (undirected) from the trigger
    und = {}
    for s, t in kept_edges:
        if s in alive and t in alive:
            und.setdefault(s, set()).add(t)
            und.setdefault(t, set()).add(s)
    seen = {trigger_line_no}
    stack = [trigger_line_no]
    while stack:
        u = stack.pop()
        for v in und.get(u, ()):
            if v not in seen:
                seen.add(v)
                stack.append(v)
    alive &= seen
    living = [(s, t) for s, t in kept_edges if s in alive and t in alive]

    # 2.5 direct-beats-detour pruning on the living graph (needs relations)
    if edge_rels:
        alive, living = _prune_detours(
            byid, alive, living, trigger_line_no, edge_rels)

    # 2.6 same-language derivative pruning (user decision, Dec 26): a
    # target-language (green) node whose same-language parent is also a
    # rendered green node is redundant — vitalitate(ro) because of
    # vital(ro); viperin(ro) has no ro parent and stays. Parent links are
    # read from the FETCHED edges (step 1 cuts same-lang green->green
    # edges, so the living graph no longer shows them); form_of identity
    # links are exempt (they are the case-3 link, not derivation). Runs
    # after detour pruning so "rendered parent" means post-detour
    # survival. Fixpoint: a same-lang derivative chain collapses onto its
    # highest rendered ancestor; then connectivity re-prune. Gated on
    # edge_rels like step 2.5 (backward compatible; the form_of exemption
    # needs the relation sets).
    if edge_rels:
        alive, living = _prune_same_lang_derivatives(
            byid, alive, living, trigger_line_no, edge_rels, edges)

    # 2.7 neologism-crowding pruning (user decision, Dec 26) — gated on
    # the closure data fetch_graph collects (backward compatible).
    if closure_same_lang is not None and closure_depths is not None:
        alive, living = _prune_neologism_crowding(
            byid, alive, living, trigger_line_no, edge_rels or {},
            closure_same_lang, closure_depths)

    nodes_out = [n for n in nodes if n["line_no"] in alive]
    edges_out = living

    # 3. transitive reduction on the final graph
    edges_out = transitive_reduction([n["line_no"] for n in nodes_out], edges_out)

    # 4. foreign-leaf pruning (user decision, Dec 26): no leaf nodes outside
    #    the interested languages. lang_codes None -> infer from the
    #    descendant-role nodes (fetch_graph creates those only in the
    #    interested languages); empty -> skip (no signal).
    if lang_codes is None:
        lang_codes = {n["lang_code"] for n in nodes
                      if n["role"] == "descendant" and n["lang_code"]}
    if lang_codes:
        nodes_out, edges_out = _prune_foreign_leaves(
            nodes_out, edges_out, trigger_line_no, lang_codes)
    return nodes_out, edges_out


def _prune_detours(byid, alive, edges, trigger_line_no, edge_rels):
    """Direct-beats-detour pruning (user decision, Dec 26) — see
    prepare_render's docstring step 2.5. Same-language step stays literal
    'af'; the two cross-language edges accept the BORROW_RELS family
    (widened from literal 'bor' on Dec 26). Operates on the living graph
    (post same-lang cuts, post first-green + connectivity).
    Returns (alive, edges) after cutting the detour edges and re-running
    the undirected connectivity prune from the trigger."""
    out = {}
    for s, t in edges:
        out.setdefault(s, set()).add(t)

    def rels(s, t):
        return edge_rels.get((s, t), frozenset())

    detours = []  # (w1, w3, w4) triangles that fire
    for w1, w3 in edges:
        n1, n3 = byid[w1], byid[w3]
        if n1["lang_code"] != n3["lang_code"]:
            continue  # same-language step only
        if "af" not in rels(w1, w3):
            continue  # literal variant: the same-lang step must be 'af'
        if n1["role"] not in ("ancestor", "path"):
            continue  # w1 never green, never the trigger
        if n3["role"] not in ("ancestor", "path"):
            continue  # w3 never green, never the trigger
        for w4 in out.get(w3, ()):
            n4 = byid[w4]
            if n4["role"] != "descendant":
                continue  # w4 must be a green target-language node
            if n4["lang_code"] == n3["lang_code"]:
                continue  # w3->w4 cross-language
            if not (rels(w3, w4) & BORROW_RELS):
                continue  # w3->w4 must be a borrowing-family edge
            for w2 in out.get(w1, ()):
                if w2 == w4:
                    continue
                n2 = byid[w2]
                if n2["lang_code"] != n4["lang_code"]:
                    continue  # w2 in the same target language as w4
                if n2["role"] not in ("descendant", "trigger"):
                    continue
                if n1["lang_code"] == n2["lang_code"]:
                    continue  # w1->w2 cross-language
                if not (rels(w1, w2) & BORROW_RELS):
                    continue  # w1->w2 must be a borrowing-family edge
                detours.append((w1, w3, w4))
                break

    if not detours:
        return alive, edges

    # Cut the detour edges w3->w4, and w1->w3 whenever w3 dangles without
    # them — iterated to a fixpoint so chained detours (allergie->allergique
    # ->antiallergique->antialergic) lose their intermediate grey nodes too,
    # matching the user's "prune w1->w3 and w3->w4". w3's non-detour
    # children keep their route: they keep deg(w3) >= 2, so w1->w3 survives.
    cuts = set()
    changed = True
    while changed:
        changed = False
        remaining = [e for e in edges if e not in cuts]
        deg = {}
        for s, t in remaining:
            deg[s] = deg.get(s, 0) + 1
            deg[t] = deg.get(t, 0) + 1
        for w1, w3, w4 in detours:
            if (w3, w4) not in cuts:
                cuts.add((w3, w4))
                changed = True
            if deg.get(w3, 0) <= 1 and (w1, w3) not in cuts:
                cuts.add((w1, w3))
                changed = True
    edges = [e for e in edges if e not in cuts]

    # re-run the undirected connectivity prune from the trigger
    und = {}
    for s, t in edges:
        und.setdefault(s, set()).add(t)
        und.setdefault(t, set()).add(s)
    seen = {trigger_line_no}
    stack = [trigger_line_no]
    while stack:
        u = stack.pop()
        for v in und.get(u, ()):
            if v not in seen:
                seen.add(v)
                stack.append(v)
    alive &= seen
    edges = [(s, t) for s, t in edges if s in alive and t in alive]
    return alive, edges


def _prune_same_lang_derivatives(byid, alive, living, trigger_line_no,
                                 edge_rels, fetched_edges):
    """Same-language derivative pruning (prepare_render step 2.6, user
    decision Dec 26). A target-language (green, role=descendant) node
    whose same-language parent is also a rendered green node is redundant
    — vitalitate(ro) because of vital(ro); viperin(ro) has no ro parent
    and stays. Parent links are read from the FETCHED edges (step 1 cuts
    same-lang green->green edges, so the living graph no longer shows
    them); form_of identity links are exempt (case-3 link, not
    derivation). Runs after detour pruning so "rendered parent" means
    post-detour survival. Fixpoint: a same-lang derivative chain
    collapses onto its highest rendered ancestor. Then the undirected
    connectivity prune from the trigger re-runs. Returns (alive, edges).
    """
    sl_parents = {}
    for s, t in fetched_edges:
        if s not in byid or t not in byid:
            continue
        if byid[s]["lang_code"] != byid[t]["lang_code"]:
            continue
        if edge_rels and "form_of" in edge_rels.get((s, t), ()):
            continue  # identity link, not derivation
        sl_parents.setdefault(t, set()).add(s)

    def green(nid):
        return byid[nid]["role"] == "descendant"

    kept = set(alive)
    while True:
        doomed = {v for v in kept if green(v)
                  and any(green(u) and u in kept
                          for u in sl_parents.get(v, ()))}
        if not doomed:
            break
        kept -= doomed
    if kept == alive:
        return alive, living
    edges = [(s, t) for s, t in living if s in kept and t in kept]
    # connectivity re-prune (undirected) from the trigger
    und = {}
    for s, t in edges:
        und.setdefault(s, set()).add(t)
        und.setdefault(t, set()).add(s)
    seen = {trigger_line_no}
    stack = [trigger_line_no]
    while stack:
        u = stack.pop()
        for v in und.get(u, ()):
            if v not in seen:
                seen.add(v)
                stack.append(v)
    kept &= seen
    edges = [(s, t) for s, t in edges if s in kept and t in kept]
    return kept, edges


def _prune_neologism_crowding(byid, alive, living, trigger_line_no,
                              edge_rels, closure_same_lang, closure_depths):
    """Neologism-crowding pruning (prepare_render step 2.7, user decision
    Dec 26). Semantics agreed with the user on the live viață/cântar/
    carte/life graphs (investigation scripts in attic/, simulate_final3.py
    being the reference):

    - Firing node: an alive node (never the trigger) whose lang_code is in
      NEOLOGISM_PRONE_LANGS and which has NO alive same-language
      descendant in closure_same_lang. A flagged node WITH same-language
      descendants is a productive classical root — skip it, preserve all
      branches (grc βίος skipped because βιωτικός/βιογραφία/κοινόβιος are
      rendered, so aerobic/biografie/cenobit stay).
    - Members: the source's alive green (role=descendant) descendants per
      target language, with their closure depth from the source. Groups
      smaller than 2 never prune.
    - Qualifying chain: a path in the LIVING graph from the source to the
      green using no inh edge and no form_of-only pair, with >=1
      intermediate node whose lang_codes are all one language — that
      language is the green's chain class (taken from its shortest
      qualifying chain; hop ties break by the intermediate line_no tuple,
      deterministic). Greens without a qualifying chain do not compete:
      inh chains (vivo(la)->via(ro)) and language-mingled chains
      (charta(la)->carte(fro)->Karte(de)->landcartă(ro)) are preserved.
      Path search is capped (MAX_CHAIN_PATHS); on cap the green simply
      does not participate (conservative — keeps words).
    - Competition is per (source, target language, class): the shallowest
      member (closure depth, then lowest line_no) is the keeper. Strictly
      deeper members are pruned. Exact ties are pruned only across
      different words reaching the source through different intermediate
      chains — same-word duplicates (POS/etymology-number entries, e.g.
      fr éclipse noun/verb) and identical-chain ties (ro cartă/cărturar
      both hanging directly off la charta) all stay. Cross-class greens
      never compete (biotic's French chain does not prune oxibiotic's
      English chain; inside the English class oxibiotic/prebiotic tie at
      d3 from grc βιωτικός and exactly one survives).
    - Pruning is the union over firing sources; afterwards the undirected
      connectivity prune from the trigger re-runs (dropping a green can
      strand its grey chain).

    Returns (alive, edges)."""
    MAX_CHAIN_PATHS = 2000

    # living adjacency for chain analysis; form_of-only pairs excluded
    # (identity links are not etymology steps); pair relation sets feed
    # the inh check.
    adj = {}
    for s, t in living:
        if s not in alive or t not in alive:
            continue
        rels = set(edge_rels.get((s, t), ())) - {"form_of"}
        if not rels:
            continue
        adj.setdefault(s, []).append((t, rels))
    for s in adj:
        adj[s].sort(key=lambda vr: vr[0])

    def is_inh(rels):
        return any(r == "inh" or r.startswith("inh<") for r in rels)

    def best_chain(X, G):
        """Shortest qualifying chain X->G as (hops, inter_tuple, class),
        or None. BFS level by level over non-inh edges; among min-hop
        qualifying chains the smallest intermediate line_no tuple wins."""
        best = None
        explored = 0
        frontier = [(X, (X,))]
        while frontier:
            hops = len(frontier[0][1]) - 1
            if best is not None and hops > best[0]:
                break
            nxt = []
            for u, path in frontier:
                if u == G:
                    inters = path[1:-1]
                    if inters:
                        langs = {byid[i]["lang_code"] or "" for i in inters}
                        if len(langs) == 1:
                            cand = (hops, inters, next(iter(langs)))
                            if best is None or cand[1] < best[1]:
                                best = cand
                    explored += 1
                    continue
                for v, rels in adj.get(u, ()):
                    if v in path or is_inh(rels):
                        continue
                    nxt.append((v, path + (v,)))
                    explored += 1
                    if explored >= MAX_CHAIN_PATHS:
                        return best
            frontier = nxt
        return best

    # same-language descendants per node (skip check), and closure depths
    # per source (member depths)
    sl_desc = {}
    for s, t in closure_same_lang:
        sl_desc.setdefault(s, set()).add(t)
    depth_by_src = {}
    for (s, t), d in closure_depths.items():
        depth_by_src.setdefault(s, {})[t] = d

    green = {n for n in alive if byid[n]["role"] == "descendant"}
    doomed = set()
    for X in sorted(alive):
        if X == trigger_line_no:
            continue  # the trigger never fires (foreign-leaf precedent)
        x = byid[X]
        if x["lang_code"] not in NEOLOGISM_PRONE_LANGS:
            continue
        if any(t != X and t in alive
               and byid[t]["lang_code"] == x["lang_code"]
               for t in sl_desc.get(X, ())):
            continue  # productive classical root — preserve all branches
        by_lang = {}
        for G, d in depth_by_src.get(X, {}).items():
            if G in green and G != X and G in alive:
                by_lang.setdefault(byid[G]["lang_code"], []).append((G, d))
        for lang, members in by_lang.items():
            if len(members) < 2:
                continue
            info = {}
            for G, d in members:
                chain = best_chain(X, G)
                if chain is not None:
                    info[G] = (d, chain[1], chain[2])  # depth, inters, class
            by_class = {}
            for G, (d, inters, L) in info.items():
                by_class.setdefault(L, []).append((G, d, inters))
            for L, mem in by_class.items():
                if len(mem) < 2:
                    continue
                mem.sort(key=lambda gdi: (gdi[1], gdi[0]))
                keeper = mem[0]
                kw = (byid[keeper[0]]["word"], byid[keeper[0]]["lang_code"])
                for g, d, inters in mem[1:]:
                    if d > keeper[1]:
                        doomed.add(g)  # strictly deeper in the same class
                        continue
                    # exact tie: prune only across different words reaching
                    # the source through different intermediate chains
                    if (byid[g]["word"], byid[g]["lang_code"]) == kw:
                        continue  # same word+lang (POS/etym-no duplicates)
                    if inters == keeper[2]:
                        continue  # identical intermediate chain
                    doomed.add(g)

    if not doomed:
        return alive, living
    alive = alive - doomed
    living = [(s, t) for s, t in living if s in alive and t in alive]
    # connectivity re-prune (undirected) from the trigger
    und = {}
    for s, t in living:
        und.setdefault(s, set()).add(t)
        und.setdefault(t, set()).add(s)
    seen = {trigger_line_no}
    stack = [trigger_line_no]
    while stack:
        u = stack.pop()
        for v in und.get(u, ()):
            if v not in seen:
                seen.add(v)
                stack.append(v)
    alive &= seen
    living = [(s, t) for s, t in living if s in alive and t in alive]
    return alive, living


def _prune_foreign_leaves(nodes, edges, trigger_line_no, lang_codes):
    """Foreign-leaf pruning (user decision, Dec 26) — prepare_render step 4.
    Drop every leaf node (out-degree 0 in the directed graph) whose lang_code
    is not in lang_codes — the trigger excepted — together with its incoming
    edges, iterated to a fixpoint (dropping a leaf can turn its parent into
    a leaf). Then re-run the undirected connectivity prune from the trigger:
    dropping a leaf can strand a node whose only link ran through it (that
    node may keep its interested language, so the leaf rule alone would
    leave it floating). Returns (nodes, edges)."""
    byid = {n["line_no"]: n for n in nodes}
    targets = set(lang_codes)
    alive = set(byid)
    out = {nid: set() for nid in byid}
    radj = {nid: set() for nid in byid}
    for s, t in edges:
        out[s].add(t)
        radj[t].add(s)

    def foreign(nid):
        return (byid[nid]["lang_code"] or "") not in targets

    queue = deque(nid for nid in alive
                  if nid != trigger_line_no and not out[nid] and foreign(nid))
    while queue:
        nid = queue.popleft()
        if nid not in alive:
            continue
        alive.discard(nid)
        for p in radj[nid]:
            out[p].discard(nid)
            if p != trigger_line_no and not out[p] and foreign(p):
                queue.append(p)

    # connectivity re-prune (undirected from the trigger)
    und = {}
    for s, t in edges:
        if s in alive and t in alive:
            und.setdefault(s, set()).add(t)
            und.setdefault(t, set()).add(s)
    seen = {trigger_line_no}
    stack = [trigger_line_no]
    while stack:
        u = stack.pop()
        for v in und.get(u, ()):
            if v not in seen:
                seen.add(v)
                stack.append(v)
    alive &= seen

    nodes_out = [n for n in nodes if n["line_no"] in alive]
    edges_out = [(s, t) for s, t in edges if s in alive and t in alive]
    return nodes_out, edges_out


def build_dot(nodes, edges, trigger, lang_codes, stats):
    """Render the collected graph as DOT source (str, UTF-8).

    Trimming (same-language cuts, first-green pruning, detour pruning,
    transitive reduction, foreign-leaf pruning) happens here via
    prepare_render — the route stays untouched. stats["edge_rels"]
    (relation sets per edge pair, from fetch_graph) feeds the detour step;
    lang_codes feeds the foreign-leaf step. edge_rels also labels each
    drawn arrow with its relation name(s) (user decision, Dec 26), joined
    with '+' when a pair carries several; pairs without relation info
    stay bare.
    """
    nodes, edges = prepare_render(nodes, edges, trigger["line_no"],
                                  stats.get("edge_rels"), lang_codes,
                                  stats.get("closure_same_lang"),
                                  stats.get("closure_depths"))
    caption = (
        f'Etymology graph for "{trigger["word"]}" '
        f'({trigger["lang_name"] or trigger["lang_code"]}) — '
        f'target languages: {", ".join(lang_codes)}\n'
        "gold = queried word · blue = ancestors · green = descendants in "
        "target languages · grey = intermediate steps · "
        "dashed border = reconstructed form · shortcut edges omitted · "
        "same-lang derivation links trimmed · redundant derivative "
        "detours trimmed · non-target leaves trimmed · neologism "
        "crowding trimmed · "
        "click a node to open its Wiktionary page"
    )
    lines = [
        "digraph etymology {",
        "    rankdir=TB;",
        '    bgcolor="#2b2b2b";',
        # pad="0" + margin="0" (user decision, Dec 26): Graphviz leaves the
        # pad area unpainted AND adds a default 36pt page margin in paginated
        # formats (PDF), both showing as white borders around the grey canvas
        # — zeroing both lets bgcolor span the full page (verified by
        # decompressing the PDF: bg fill rect == MediaBox)
        '    pad="0";',
        '    margin="0";',
        '    nodesep="0.22";',
        '    ranksep="0.45";',
        f'    node [shape=box, style="filled,rounded", fontname="{_esc(GRAPHVIZ_FONT)}", '
        'fontsize=11, margin="0.14,0.09"];',
        # edge labels (relation names) need explicit styling: the default
        # black 14pt label text would be invisible on the dark canvas
        f'    edge [color="#d3d3d3", arrowsize=0.6, fontname="{_esc(GRAPHVIZ_FONT)}", '
        'fontsize=9, fontcolor="#bfbfbf"];',
        "    labelloc=\"b\";",
        "    fontsize=10;",
        f'    fontname="{_esc(GRAPHVIZ_FONT)}";',
        '    fontcolor="#bfbfbf";',
        f'    label="{_esc(caption)}";',
    ]
    for n in sorted(nodes, key=lambda n: n["line_no"]):
        attrs = [f"label=<{_node_label(n)}>"]
        # clickable node -> real Wiktionary page (user decision, Dec 26);
        # graphviz embeds the URL as a link annotation in the PDF
        url = wiktionary_url(n)
        if url:
            attrs.append(f'URL="{_esc(url)}"')
        style = "filled,rounded" + (",dashed" if _is_reconstruction(n) else "")
        attrs.append(f'style="{style}"')
        for k, v in ROLE_STYLE[n["role"]].items():
            attrs.append(f'{k}="{v}"')
        lines.append(f'    n{n["line_no"]} [{" ".join(attrs)}];')
    edge_rels = stats.get("edge_rels") or {}
    for s, t in sorted(edges):
        # arrow label = the edge's relation name(s), joined with '+' when
        # the pair carries several; no relation info -> bare edge (callers
        # without stats["edge_rels"] keep the old output)
        rels = sorted(r for r in edge_rels.get((s, t), ()) if r)
        if rels:
            label = "+".join(rels)
            lines.append(f'    n{s} -> n{t} [label="{_esc(label)}"];')
        else:
            lines.append(f"    n{s} -> n{t};")
    lines.append("}")
    return "\n".join(lines) + "\n"


def find_dot():
    """Locate the graphviz dot binary (env override, PATH, common paths)."""
    candidates = [
        os.environ.get("ETYGRAPH_DOT"),
        shutil.which("dot"),
        shutil.which("dot.exe"),
        r"C:\Program Files\Graphviz\bin\dot.exe",
        r"C:\Program Files (x86)\Graphviz\bin\dot.exe",
        "/usr/bin/dot",
        "/usr/local/bin/dot",
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    raise GraphvizError(
        "graphviz 'dot' not found; set ETYGRAPH_DOT to the dot binary path"
    )


def render_pdf(dot_src, timeout=DOT_TIMEOUT):
    """Run dot -Tpdf on DOT source, return PDF bytes. Raises GraphvizError."""
    exe = find_dot()
    try:
        proc = subprocess.run(
            [exe, "-Tpdf"],
            input=dot_src.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        raise GraphvizError(f"dot timed out after {timeout}s")
    if proc.returncode != 0:
        msg = proc.stderr.decode("utf-8", "replace").strip()
        raise GraphvizError(msg or f"dot exited with code {proc.returncode}")
    return proc.stdout


def graph_title(word, lang_code, lang_codes):
    """Tab title for the graph PDF: "word (lang_code) [lang_codes]" (user
    decision, Dec 26) — e.g. 'mother (en) [fr, de]', target languages
    comma-separated inside the brackets.

    Browsers show the PDF's internal /Title metadata as the tab title (the
    Content-Disposition filename has no effect on it), and graphviz emits no
    document metadata at all — so without set_pdf_title() the tab title falls
    back to the URL path ('graph').
    """
    word_part = f"{word} " if word else ""
    return f"{word_part}({lang_code or '?'}) [{', '.join(lang_codes)}]"


def set_pdf_title(pdf, title):
    """Return `pdf` bytes with the document /Title metadata set to `title`.

    This is what puts the word (lang) [langs] string in the browser tab.
    pypdf re-serializes the document (content streams are copied through
    unchanged) and handles the PDF string encoding, so non-ASCII words
    (UTF-16BE) round-trip correctly. Raises on unparseable input — the
    route degrades to the untitled PDF rather than failing the request.
    """
    reader = PdfReader(io.BytesIO(pdf))
    writer = PdfWriter()
    writer.clone_document_from_reader(reader)
    writer.add_metadata({"/Title": title})
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def transitive_reduction(node_ids, edges):
    """Drop transitively redundant edges from the drawn graph.

    An edge u->v is omitted when v is still reachable from u through other
    drawn edges (user's example, Dec 26: A->B, B->C, A->C renders without
    A->C). Reachability between every node pair is preserved. DAGs take a
    fast bitset path; graphs with cycles go through SCC condensation plus a
    per-candidate sound re-check (cycles keep their edges unless a genuine
    alternate path exists). Returns kept edges as (source, target) id pairs.
    """
    nodes = list(dict.fromkeys(node_ids))
    index = {nid: i for i, nid in enumerate(nodes)}
    n = len(nodes)
    children = [set() for _ in range(n)]
    for s, t in edges:
        if s == t or s not in index or t not in index:
            continue
        children[index[s]].add(index[t])
    if not any(children):
        return []
    children = [sorted(c) for c in children]

    # Kahn: a topological order exists iff the graph is a DAG.
    indeg = [0] * n
    for u in range(n):
        for v in children[u]:
            indeg[v] += 1
    queue = deque(u for u in range(n) if indeg[u] == 0)
    topo = []
    work = list(indeg)
    while queue:
        u = queue.popleft()
        topo.append(u)
        for v in children[u]:
            work[v] -= 1
            if work[v] == 0:
                queue.append(v)
    if len(topo) == n:
        return _reduce_dag(nodes, children, topo)
    return _reduce_cyclic(nodes, children)


def _reduce_dag(nodes, children, topo):
    """Bitset transitive reduction for a DAG, in reverse topological order.

    reach[v] is final when u is processed (children come earlier in reverse
    topo). Children are tried biggest-reach first so shortcuts get dropped.
    """
    n = len(nodes)
    reach = [0] * n
    kept = []
    for u in reversed(topo):
        covered = 0
        r = 0
        for v in sorted(children[u], key=lambda v: -reach[v].bit_count()):
            bit = 1 << v
            if covered & bit:
                continue  # v reachable from u via an already-kept child
            kept.append((nodes[u], nodes[v]))
            covered |= bit | reach[v]
            r |= bit | reach[v]
        reach[u] = r
    return kept


def _reduce_cyclic(nodes, children):
    """Sound reduction for graphs with cycles.

    SCC condensation provides reach bitsets for a sharp candidate filter
    (u->v can only be redundant if another child of u reaches v); each
    candidate is then re-checked with a BFS on the current graph that never
    traverses the edge itself, so reachability is never broken.
    """
    n = len(nodes)
    comp, comps = _tarjan_scc(children)
    ncomp = len(comps)
    cadj = [set() for _ in range(ncomp)]
    for u in range(n):
        for v in children[u]:
            if comp[u] != comp[v]:
                cadj[comp[u]].add(comp[v])
    cadj = [sorted(c) for c in cadj]
    cindeg = [0] * ncomp
    for c in range(ncomp):
        for d in cadj[c]:
            cindeg[d] += 1
    queue = deque(c for c in range(ncomp) if cindeg[c] == 0)
    ctopo = []
    cwork = list(cindeg)
    while queue:
        c = queue.popleft()
        ctopo.append(c)
        for d in cadj[c]:
            cwork[d] -= 1
            if cwork[d] == 0:
                queue.append(d)
    comp_reach = [0] * ncomp  # node bitsets reachable from each component
    for c in reversed(ctopo):
        r = 0
        for m in comps[c]:
            r |= 1 << m
        for d in cadj[c]:
            r |= comp_reach[d]
        comp_reach[c] = r
    reach = [comp_reach[comp[u]] & ~(1 << u) for u in range(n)]

    candidates = []
    for u in range(n):
        ch = children[u]
        if len(ch) < 2:
            continue
        for v in ch:
            if any(w != v and (reach[w] >> v) & 1 for w in ch):
                candidates.append((u, v))

    cur = [set(c) for c in children]
    for u, v in candidates:
        if v not in cur[u]:
            continue
        if _reachable_avoiding(cur, u, v):
            cur[u].discard(v)
    return [(nodes[u], nodes[v]) for u in range(n) for v in sorted(cur[u])]


def _reachable_avoiding(cur, u, v):
    """BFS from u to v in cur, never traversing the direct edge u->v.

    u starts visited, so the edge is never re-taken via a cycle back to u.
    """
    visited = 1 << u
    frontier = [u]
    while frontier:
        nxt = []
        for x in frontier:
            for y in cur[x]:
                if x == u and y == v:
                    continue
                if (visited >> y) & 1:
                    continue
                if y == v:
                    return True
                visited |= 1 << y
                nxt.append(y)
        frontier = nxt
    return False


def _tarjan_scc(children):
    """Iterative Tarjan SCC. Returns (comp, comps): comp[u] = component id,
    comps = list of member index lists."""
    n = len(children)
    idx = [-1] * n
    low = [0] * n
    on_stk = [False] * n
    stk = []
    comp = [-1] * n
    comps = []
    counter = 0
    for start in range(n):
        if idx[start] != -1:
            continue
        idx[start] = low[start] = counter
        counter += 1
        stk.append(start)
        on_stk[start] = True
        call = [(start, iter(children[start]))]
        while call:
            u, it = call[-1]
            descended = False
            for v in it:
                if idx[v] == -1:
                    idx[v] = low[v] = counter
                    counter += 1
                    stk.append(v)
                    on_stk[v] = True
                    call.append((v, iter(children[v])))
                    descended = True
                    break
                if on_stk[v] and idx[v] < low[u]:
                    low[u] = idx[v]
            if descended:
                continue
            call.pop()
            if call and low[u] < low[call[-1][0]]:
                low[call[-1][0]] = low[u]
            if low[u] == idx[u]:
                members = []
                while True:
                    w = stk.pop()
                    on_stk[w] = False
                    comp[w] = len(comps)
                    members.append(w)
                    if w == u:
                        break
                comps.append(members)
    return comp, comps
