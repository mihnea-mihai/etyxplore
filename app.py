"""etyxplore web UI — minimalistic Flask/Jinja/HTMX/Bootstrap frontend for the etygraph DB.

Run:  python app.py                     (serves http://127.0.0.1:5000)
DSN:  ETYGRAPH_DSN env var, default "dbname=etygraph user=postgres" (local trust auth)

Pages:
  /               search form: global word lookup (RELEVANT entries only), single
                  language picker, languages-of-interest multiselect (cookie "loi")
  /entry          permalink page. Natural-key lookup (?word=..&lang=..&pos=..&etym=..,
                  any subset; RELEVANT only) disambiguates when >1 entry matches;
                  &line=<line_no> fetches one exact row (any status) and wins over
                  the other params. Entry details + link to the graph PDF.
  /graph          graph permalink — serves the etymology Graphviz PDF directly.
                  Same entry params as /entry plus &langs=<csv> target languages
                  (falls back to the loi cookie, then the entry's own language).
                  Nodes: trigger (highlighted) + ALL ancestors + descendants of
                  those ancestors in the target languages + greyed intermediate
                  path nodes (real edges only). Refuses with a 413 page when the
                  graph would exceed GRAPH_NODE_CAP nodes (default 1000).
  /api/words      HTMX fragment: word suggestions (RELEVANT only, global), ordered
                  by edge count DESC (words with more graph links first). Input of
                  at least MIN_WORD_PREFIX chars → prefix matches; fewer chars →
                  only an exact whole-word match, so short valid words ("to", "I")
                  still get a clickable confirmation in the dropdown
  /api/languages  HTMX fragment: language options ordered by entry_count DESC
                  (RELEVANT languages only — languages with no RELEVANT
                  entries are IRRELEVANT and excluded from the dropdowns)

Lookup performance: word prefix search uses a byte-range (word >= p AND word < succ(p))
that the partial index entries_natural_key ... WHERE status='RELEVANT' serves as an
index-only scan (~0.2 ms). succ(p) increments the last non-U+10FFFF code point —
UTF-8 preserves code-point order, so the range exactly captures "starts with p"
under the DB's C collation (same rewrite PostgreSQL does for LIKE 'p%').
Exact whole-word lookups (inputs shorter than MIN_WORD_PREFIX) hit the same
partial index via word = p.
"""

import json
import os
import re

import psycopg
from flask import Flask, Response, g, redirect, render_template, request, url_for
from psycopg.rows import dict_row

import graph as etymgraph

app = Flask(__name__)

DSN = os.environ.get("ETYGRAPH_DSN", "dbname=etygraph user=postgres")
MIN_WORD_PREFIX = 3
WORD_LIMIT = 20
LANG_LIMIT = 20
DISAMBIG_LIMIT = 50
LOI_COOKIE = "loi"


def db():
    if "db" not in g:
        g.db = psycopg.connect(DSN, row_factory=dict_row)
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def prefix_successor(prefix):
    """Upper bound of the byte-range of all strings starting with `prefix`.

    Increments the last code point that is not U+10FFFF, dropping any trailing
    U+10FFFFs; returns None when no upper bound exists (all chars U+10FFFF).
    """
    chars = list(prefix)
    for i in range(len(chars) - 1, -1, -1):
        if ord(chars[i]) < 0x10FFFF:
            chars[i] = chr(ord(chars[i]) + 1)
            return "".join(chars[: i + 1])
    return None


def entry_url(**fields):
    """URL for /entry with only the non-empty fields (None/"" are dropped)."""
    return url_for("entry", **{k: v for k, v in fields.items() if v not in (None, "")})


def parse_lang_codes(raw):
    """Comma-separated language codes -> deduped list, order preserved."""
    codes = []
    for c in (raw or "").split(","):
        c = c.strip()
        if c and c not in codes:
            codes.append(c)
    return codes


def valid_lang_codes(codes):
    """Drop codes that don't exist in the languages table."""
    if not codes:
        return []
    with db().cursor() as cur:
        cur.execute("SELECT code FROM languages WHERE code = ANY(%s)", (codes,))
        valid = {r["code"] for r in cur.fetchall()}
    return [c for c in codes if c in valid]


def lang_info(codes, counts):
    """[{code, name, count}] for the too-large page (count defaults to 0)."""
    if not codes:
        return []
    with db().cursor() as cur:
        cur.execute("SELECT code, name FROM languages WHERE code = ANY(%s)", (codes,))
        names = {r["code"]: r["name"] for r in cur.fetchall()}
    return [{"code": c, "name": names.get(c, c), "count": counts.get(c, 0)}
            for c in codes]


def lookup_entries(word, lang, pos, etym):
    """Natural-key search (RELEVANT only). Returns (rows, total, lang_name).

    where/params are assembled only from constant fragments; user input
    travels exclusively via params (no SQL injection surface).
    """
    conditions = ["e.status = 'RELEVANT'", "e.word = %s"]
    params = [word]
    if lang:
        conditions.append("e.lang_code = %s")
        params.append(lang)
    if pos:
        conditions.append("e.pos = %s")
        params.append(pos)
    if etym:
        conditions.append("e.etymology_number = %s")
        params.append(etym)
    where = " AND ".join(conditions)

    with db().cursor() as cur:
        lang_name = None
        if lang:
            cur.execute("SELECT name FROM languages WHERE code = %s", (lang,))
            r = cur.fetchone()
            lang_name = r["name"] if r else None
        cur.execute(
            f"""SELECT e.line_no, e.word, e.lang_code, e.pos, e.etymology_number,
                       l.name AS lang_name,
                       e.json -> 'senses' -> 0 -> 'glosses' -> 0 AS first_gloss
                FROM entries e LEFT JOIN languages l ON l.code = e.lang_code
                WHERE {where}
                ORDER BY l.entry_count DESC NULLS LAST, e.pos,
                         e.etymology_number NULLS LAST, e.line_no
                LIMIT {DISAMBIG_LIMIT + 1}""",
            params,
        )
        rows = cur.fetchall()
        total = 0
        if len(rows) > 1:
            cur.execute(f"SELECT COUNT(*) AS n FROM entries e WHERE {where}", params)
            total = cur.fetchone()["n"]
    return rows, total, lang_name


@app.get("/")
def index():
    codes = [c for c in request.cookies.get(LOI_COOKIE, "").split(",") if c]
    loi_langs = []
    if codes:
        with db().cursor() as cur:
            # IRRELEVANT languages (no RELEVANT entries) are excluded from the
            # dropdowns, so stale cookie codes for them render no chip either.
            cur.execute(
                "SELECT code, name FROM languages "
                "WHERE code = ANY(%s) AND status = 'RELEVANT'",
                (codes,),
            )
            by_code = {row["code"]: row for row in cur.fetchall()}
        loi_langs = [by_code[c] for c in codes if c in by_code]  # keep cookie order
    return render_template("index.html", loi_langs=loi_langs, min_prefix=MIN_WORD_PREFIX)


@app.get("/api/words")
def api_words():
    prefix = request.args.get("word", "").strip()
    if not prefix:
        return ""
    if len(prefix) < MIN_WORD_PREFIX:
        # Below the prefix threshold: suggest only an exact whole-word match,
        # so short valid words (e.g. "to", "I") still get dropdown confirmation.
        match_sql = "word = %s"
        params = [prefix]
    else:
        hi = prefix_successor(prefix)
        match_sql = "word >= %s"
        params = [prefix]
        if hi is not None:
            match_sql += " AND word < %s"
            params.append(hi)
    # Count edges per word: each edge is counted once per word it touches,
    # whether the word's entry is the source (ascendant) or target (descendant).
    # UNION (not ALL) dedupes edges that connect two entries sharing the same word.
    # match_sql is assembled only from the constant fragments above; user input
    # travels exclusively via params (no SQL injection surface).
    sql = f"""
        WITH matching_entries AS MATERIALIZED (
            SELECT line_no, word FROM entries
            WHERE status = 'RELEVANT' AND {match_sql}
        ),
        all_edges AS (
            SELECT e.id, me.word FROM matching_entries me
            JOIN edges e ON e.target_line_no = me.line_no
            UNION
            SELECT e.id, me.word FROM matching_entries me
            JOIN edges e ON e.source_line_no = me.line_no
        ),
        edge_counts AS (
            SELECT word, COUNT(*) AS edge_count FROM all_edges GROUP BY word
        ),
        word_counts AS (
            SELECT word, COUNT(*) AS entry_count FROM matching_entries GROUP BY word
        )
        SELECT wc.word, wc.entry_count, COALESCE(ec.edge_count, 0) AS edge_count
        FROM word_counts wc
        LEFT JOIN edge_counts ec ON ec.word = wc.word
        ORDER BY edge_count DESC, wc.word
        LIMIT %s
    """
    params.append(WORD_LIMIT)
    with db().cursor() as cur:
        cur.execute(sql, params)
        words = cur.fetchall()
    if not words:
        return ""
    return render_template("_word_options.html", words=words)


@app.get("/api/languages")
def api_languages():
    q = request.args.get("q", "").strip()
    mode = request.args.get("mode", "single")
    action = "pickLang" if mode == "single" else "addLoi"
    with db().cursor() as cur:
        cur.execute(
            """SELECT code, name, entry_count FROM languages
               WHERE status = 'RELEVANT'
                 AND (%s = '' OR strpos(lower(name), lower(%s)) > 0
                              OR strpos(lower(code), lower(%s)) > 0)
               ORDER BY entry_count DESC, code
               LIMIT %s""",
            (q, q, q, LANG_LIMIT),
        )
        langs = cur.fetchall()
    if not langs:
        return ""
    return render_template("_language_options.html", langs=langs, action=action)


def render_entry(row):
    data = row["json"] or {}
    permalink = url_for(
        "entry", _external=True,
        **{k: v for k, v in {
            "word": row["word"], "lang": row["lang_code"], "pos": row["pos"],
            "etym": row["etymology_number"], "line": row["line_no"],
        }.items() if v not in (None, "")},
    )
    # Graph permalink: self-contained (carries the target languages), built
    # from the loi cookie, falling back to the entry's own language.
    loi_codes = valid_lang_codes(parse_lang_codes(request.cookies.get(LOI_COOKIE, "")))
    graph_langs = loi_codes or ([row["lang_code"]] if row["lang_code"] else [])
    graph_permalink = None
    if graph_langs:
        graph_permalink = url_for("graph_view", _external=True, line=row["line_no"],
                                  langs=",".join(graph_langs))
    # Filter out IRRELEVANT templates from the preview (registry lookup).
    all_templates = data.get("etymology_templates", [])
    with db().cursor() as cur:
        cur.execute(
            "SELECT name FROM etymology_template_types WHERE status = 'IRRELEVANT'"
        )
        irrelevant_names = {r["name"] for r in cur.fetchall()}
    templates = [t for t in all_templates if t.get("name") not in irrelevant_names]
    hidden_count = len(all_templates) - len(templates)
    return render_template(
        "entry.html",
        e=row,
        senses=data.get("senses", []),
        templates=templates,
        hidden_template_count=hidden_count,
        permalink=permalink,
        graph_permalink=graph_permalink,
        graph_langs=graph_langs,
        raw_json=json.dumps(data, ensure_ascii=False, indent=2),
    )


def fetch_entry_by_line(line_no):
    with db().cursor() as cur:
        cur.execute(
            """SELECT e.line_no, e.word, e.lang_code, e.pos, e.etymology_number,
                      e.status, e.json, l.name AS lang_name
               FROM entries e LEFT JOIN languages l ON l.code = e.lang_code
               WHERE e.line_no = %s""",
            (line_no,),
        )
        return cur.fetchone()


@app.get("/entry")
def entry():
    line = request.args.get("line", "").strip()
    word = request.args.get("word", "").strip()
    lang = request.args.get("lang", "").strip()
    pos = request.args.get("pos", "").strip()
    etym = request.args.get("etym", "").strip()

    # Exact row identity wins over the natural-key params.
    if line:
        row = fetch_entry_by_line(int(line)) if line.isdigit() else None
        if row is None:
            return render_template("lookup.html", word=word or f"line {line}",
                                   lang_name=None, rows=[], total=0, not_found=True)
        return render_entry(row)

    if not word:
        return redirect(url_for("index"))

    rows, total, lang_name = lookup_entries(word, lang, pos, etym)

    if not rows:
        return render_template("lookup.html", word=word, lang_name=lang_name,
                               rows=[], total=0, not_found=True)
    if len(rows) == 1:
        return render_entry(fetch_entry_by_line(rows[0]["line_no"]))

    shown = rows[:DISAMBIG_LIMIT]
    for r in shown:
        r["url"] = entry_url(word=r["word"], lang=r["lang_code"], pos=r["pos"],
                             etym=r["etymology_number"], line=r["line_no"])
    return render_template("lookup.html", word=word, lang_name=lang_name,
                           rows=shown, total=total, not_found=False)


@app.get("/graph")
def graph_view():
    """Graph permalink — serves the etymology Graphviz PDF directly.

    Entry params mirror /entry (line wins; else natural-key lookup with a
    disambiguation page whose options link to self-contained graph
    permalinks). &langs=<csv> carries the target languages so the permalink
    is self-contained; without it the loi cookie applies, then the entry's
    own language.
    """
    line = request.args.get("line", "").strip()
    word = request.args.get("word", "").strip()
    lang = request.args.get("lang", "").strip()
    pos = request.args.get("pos", "").strip()
    etym = request.args.get("etym", "").strip()
    langs_raw = request.args.get("langs", "").strip()

    if langs_raw:
        lang_codes = valid_lang_codes(parse_lang_codes(langs_raw))
        if not lang_codes:
            return render_template(
                "graph_error.html",
                message=f"None of the requested language codes exist: {langs_raw}",
            ), 400
    else:
        lang_codes = valid_lang_codes(
            parse_lang_codes(request.cookies.get(LOI_COOKIE, "")))

    if line:
        row = fetch_entry_by_line(int(line)) if line.isdigit() else None
        if row is None:
            return render_template("lookup.html", word=word or f"line {line}",
                                   lang_name=None, rows=[], total=0,
                                   not_found=True, graph_mode=True), 404
    else:
        if not word:
            return redirect(url_for("index"))
        rows, total, lang_name = lookup_entries(word, lang, pos, etym)
        if not rows:
            return render_template("lookup.html", word=word, lang_name=lang_name,
                                   rows=[], total=0, not_found=True,
                                   graph_mode=True), 404
        if len(rows) > 1:
            shown = rows[:DISAMBIG_LIMIT]
            for r in shown:
                codes = lang_codes or ([r["lang_code"]] if r["lang_code"] else [])
                r["url"] = url_for("graph_view", line=r["line_no"],
                                   langs=",".join(codes))
            return render_template("lookup.html", word=word, lang_name=lang_name,
                                   rows=shown, total=total, not_found=False,
                                   graph_mode=True)
        row = fetch_entry_by_line(rows[0]["line_no"])

    if not lang_codes:
        lang_codes = [row["lang_code"]] if row["lang_code"] else []
    if not lang_codes:
        return render_template(
            "graph_error.html",
            message="No target languages: pass ?langs=en,fr or set languages of "
                    "interest on the search page.",
        ), 400

    with db().cursor() as cur:
        cur.execute("SET statement_timeout = '30s'")
    try:
        nodes, edges, stats = etymgraph.fetch_graph(db(), row["line_no"], lang_codes)
    except etymgraph.GraphTooLarge as e:
        return render_template(
            "graph_too_large.html", e=row,
            langs=lang_info(lang_codes, e.stats["lang_counts"]),
            node_count=e.node_count, cap=e.cap, stats=e.stats,
        ), 413
    except psycopg.Error as e:
        return render_template("graph_error.html",
                               message=f"Database error: {e}"), 500

    trigger = next(n for n in nodes if n["role"] == "trigger")
    dot_src = etymgraph.build_dot(nodes, edges, trigger, lang_codes, stats)
    try:
        pdf = etymgraph.render_pdf(dot_src)
    except etymgraph.GraphvizError as e:
        return render_template("graph_error.html", message=str(e)), 500

    # Browser tab title comes from the PDF's /Title metadata (graphviz emits
    # none, so without this the tab shows the URL path 'graph'); the
    # Content-Disposition filename has no effect on the tab title.
    title = etymgraph.graph_title(row["word"], row["lang_code"], lang_codes)
    try:
        pdf = etymgraph.set_pdf_title(pdf, title)
    except Exception as e:
        app.logger.warning("PDF title injection failed, serving untitled: %s", e)

    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", row["word"] or "")[:40] or "graph"
    return Response(
        pdf,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'inline; filename="etyxplore-{safe}.pdf"'},
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)),
            debug=os.environ.get("FLASK_DEBUG") == "1")
