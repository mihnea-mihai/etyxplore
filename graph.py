"""Etymology graph generation: precomputed closure -> DOT -> Graphviz PDF.

Runtime semantics (decided Dec 26 with the user; see .vibe/SCOPE.md):
- Nodes: the trigger entry (highlighted), ALL its ancestors (any language,
  any depth), every descendant of those ancestors that belongs to one of the
  target (interested) languages, plus the intermediate path nodes needed to
  connect those descendants to the ancestors with real documented edges
  (rendered greyed out, per user decision).
- Refuse (GraphTooLarge) when the rendered graph would exceed the node cap
  (default 1000, env GRAPH_NODE_CAP; raised from 500 on Dec 26 after measuring
  that productive PIE roots overflow 500 even single-language).
- Reconstructions (*-prefixed words / "-pro" proto-languages) get a dashed
  border.

Path nodes are computed as: ancestors of the target-language descendants
INTERSECT descendants of the trigger's ancestors. Every node on some
ancestor -> descendant path satisfies both, so the induced subgraph on the
final node set is connected through real edges only (no shortcut edges).

The affix-hub filter constants below are copied verbatim from
build_closure.py (not importable: it runs main() at module level). Drawn
edges must come from exactly the filtered graph the closure table was built
from, otherwise the PDF would show edges the closure does not know about.
"""

import os
import shutil
import subprocess

from psycopg.rows import dict_row

# --- copied verbatim from build_closure.py (keep in sync!) ---
AFFIX_POS = ("suffix", "prefix", "interfix", "circumfix", "infix", "combining_form")
AFFIX_ROLES = ("suffix", "prefix", "infix", "circumfix", "interfix")
AFFIX_ROLE_RE = r"^\+(suf|pre|suffix|prefix|infix|affix|af|circumfix|interfix)$"
# --- end copy ---

GRAPH_NODE_CAP = int(os.environ.get("GRAPH_NODE_CAP", "1000"))
DOT_TIMEOUT = int(os.environ.get("GRAPHVIZ_TIMEOUT", "120"))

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


def fetch_graph(conn, trigger_line_no, lang_codes, cap=GRAPH_NODE_CAP):
    """Collect nodes + edges for the graph around one entry.

    Returns (nodes, edges, stats):
      nodes — list of dicts: line_no, word, lang_code, lang_name, pos,
              etymology_number, role ("trigger"|"ancestor"|"descendant"|"path")
      edges — list of (source_line_no, target_line_no), ancestor -> descendant
      stats — dict: ancestors, descendants, path_nodes, nodes, lang_counts
    Raises GraphTooLarge when the node cap would be exceeded.
    """
    cur = conn.cursor(row_factory=dict_row)

    # 1. All ancestors of the trigger (any language, any depth).
    cur.execute(
        "SELECT source_line_no, depth FROM closure WHERE target_line_no = %s",
        (trigger_line_no,),
    )
    ancestors = {r["source_line_no"]: r["depth"] for r in cur.fetchall()}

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

    # 4. Node details.
    cur.execute(
        """SELECT e.line_no, e.word, e.lang_code, e.pos, e.etymology_number,
                  l.name AS lang_name
           FROM entries e LEFT JOIN languages l ON l.code = e.lang_code
           WHERE e.line_no = ANY(%s)""",
        (list(node_ids),),
    )
    nodes = []
    for r in cur.fetchall():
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

    # 5. Direct edges inside the node set, from the same filtered graph the
    #    closure was built from (affix-hub filter, see module docstring).
    cur.execute(
        """SELECT DISTINCT ed.source_line_no, ed.target_line_no
           FROM edges ed
           JOIN entries es ON es.line_no = ed.source_line_no
           WHERE ed.source_line_no = ANY(%s)
             AND ed.target_line_no = ANY(%s)
             AND NOT (es.pos IS NOT NULL AND es.pos = ANY(%s))
             AND NOT (ed.role IS NOT NULL
                      AND (ed.role = ANY(%s) OR ed.role ~ %s))""",
        (
            list(node_ids),
            list(node_ids),
            list(AFFIX_POS),
            list(AFFIX_ROLES),
            AFFIX_ROLE_RE,
        ),
    )
    edges = [(r["source_line_no"], r["target_line_no"]) for r in cur.fetchall()]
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


def _node_label(node):
    parts = [node["word"] or f'(line {node["line_no"]})']
    if node["lang_name"] and node["lang_code"]:
        parts.append(f'{node["lang_name"]} ({node["lang_code"]})')
    else:
        parts.append(node["lang_name"] or node["lang_code"] or "")
    meta = [m for m in (
        node["pos"],
        f'etym {node["etymology_number"]}' if node["etymology_number"] else None,
    ) if m]
    if meta:
        parts.append(" · ".join(meta))
    return _esc("\n".join(p for p in parts if p))


def build_dot(nodes, edges, trigger, lang_codes, stats):
    """Render the collected graph as DOT source (str, UTF-8)."""
    caption = (
        f'Etymology graph for "{trigger["word"]}" '
        f'({trigger["lang_name"] or trigger["lang_code"]}) — '
        f'target languages: {", ".join(lang_codes)}\n'
        "gold = queried word · blue = ancestors · green = descendants in "
        "target languages · grey = intermediate steps · "
        "dashed border = reconstructed form"
    )
    lines = [
        "digraph etymology {",
        "    rankdir=TB;",
        '    bgcolor="white";',
        '    pad="0.3";',
        '    nodesep="0.22";',
        '    ranksep="0.45";',
        '    node [shape=box, style="filled,rounded", fontname="Helvetica", '
        'fontsize=11, margin="0.14,0.09"];',
        '    edge [color="#7f7f7f", arrowsize=0.6];',
        "    labelloc=\"b\";",
        "    fontsize=10;",
        '    fontcolor="#595959";',
        f'    label="{_esc(caption)}";',
    ]
    for n in sorted(nodes, key=lambda n: n["line_no"]):
        attrs = [f'label="{_node_label(n)}"']
        style = "filled,rounded" + (",dashed" if _is_reconstruction(n) else "")
        attrs.append(f'style="{style}"')
        for k, v in ROLE_STYLE[n["role"]].items():
            attrs.append(f'{k}="{v}"')
        lines.append(f'    n{n["line_no"]} [{" ".join(attrs)}];')
    for s, t in sorted(edges):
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
