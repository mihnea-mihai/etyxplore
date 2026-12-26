"""Build the transitive-closure table for the etymology graph.

Design (decided Dec 26 with the user, recorded in .vibe/OVERVIEW.md):

- Traversal graph = `edges` filtered to remove affix hubs (the "-er" problem).
  An edge is EXCLUDED when its source entry has an affix POS
  (suffix/prefix/interfix/circumfix/infix/combining_form) OR its role is an
  affix role (suffix/prefix/infix/circumfix/interfix or +suf/+pre/+suffix/
  +prefix/+infix/+affix/+af/...).  Measured: this removes ~1M edge rows (~23%)
  and catches all top-15 branching hubs (ly, un, -re, -s-, non, -mente, ...).
  Neither filter alone suffices: ly/un/non/ness have POS=noun (caught only by
  role), -re/-s- have affix POS but af/NULL-component roles (caught only by
  POS).  The full `edges` table is kept untouched for display/provenance.
  relation='af' is deliberately NOT filtered (its NULL-role edges include
  compounds we want to keep).

- form_of edges (lemma -> inflection entry, added by build_edges.py
  pass 3) are EXCLUDED from the traversal graph by template_name
  (user decision: inflections must not become traversable
  descendants/ancestors — with ~5.7M form_of entries they would explode
  the closure). They remain in `edges` for display/provenance; graph.py
  may still draw them when both endpoints are in the node set.

- `closure(source_line_no, target_line_no, depth, source_lang, target_lang)`
  holds every (ascendant, descendant) pair reachable in the filtered graph,
  with depth = MINIMUM hops (depth 1 = direct documented edge = "rank 0" in
  the original proposal).  Direction matches edges: source = ascendant,
  target = descendant.

- Built with per-source BFS over the filtered adjacency: BFS guarantees min
  depth, the local seen-set makes it cycle-safe (184 mutual pairs / ~6.2k
  nodes in cyclic regions exist, from af/bor/bf/der — NOT from l/m templates,
  which are absent from this dataset), and self-pairs are never emitted.

- Indexes: UNIQUE(source_line_no, target_line_no) (also serves source-prefix
  scans), (target_line_no) for up-walks, (source_line_no, target_lang) for
  the known-languages relatives query.

Runtime query sketches (see OVERVIEW.md):
  ancestors of X : SELECT ... FROM closure WHERE target_line_no = X
  descendants of Y: SELECT ... FROM closure WHERE source_line_no = Y
  relatives of X in known langs: ancestors via target=X, then
      closure WHERE source = ANY(ancestors) AND target_lang = ANY(known)

Run:  PYTHONIOENCODING=utf-8 python build_closure.py
Drops and recreates the `closure` table.  Prints audit counts, a sanity
guard on the filtered pair count, progress, and self-verification results.
"""

import sys
import time
from collections import defaultdict

import psycopg

AFFIX_POS = ("suffix", "prefix", "interfix", "circumfix", "infix", "combining_form")
AFFIX_ROLES = ("suffix", "prefix", "infix", "circumfix", "interfix")
AFFIX_ROLE_RE = r"^\+(suf|pre|suffix|prefix|infix|affix|af|circumfix|interfix)$"

# Expected ranges from the Dec 26 measurements (unfiltered: 4,509,636 edge
# rows / 3,228,687 distinct pairs; affix filters remove ~1M rows / ~23%).
# form_of edges (pass 3 of build_edges.py) are excluded below, so the
# filtered pair count stays comparable to the pre-form_of build even
# though the unfiltered totals grow.
MIN_FILTERED_PAIRS = 1_000_000
MAX_FILTERED_PAIRS = 3_228_687

AUDIT_SQL = """
SELECT count(*) AS total,
       count(*) FILTER (WHERE es.pos IS NOT NULL AND es.pos = ANY(%s)) AS pos_affix,
       count(*) FILTER (WHERE ed.role IS NOT NULL
                         AND (ed.role = ANY(%s) OR ed.role ~ %s)) AS role_affix,
       count(*) FILTER (WHERE (es.pos IS NOT NULL AND es.pos = ANY(%s))
                         AND (ed.role IS NOT NULL
                              AND (ed.role = ANY(%s) OR ed.role ~ %s))) AS both,
       count(*) FILTER (WHERE ed.template_name = 'form_of') AS form_of_rows
FROM edges ed
JOIN entries es ON es.line_no = ed.source_line_no
"""

EXTRACT_SQL = """
SELECT DISTINCT ed.source_line_no, ed.target_line_no, es.lang_code, et.lang_code
FROM edges ed
JOIN entries es ON es.line_no = ed.source_line_no
JOIN entries et ON et.line_no = ed.target_line_no
WHERE NOT (es.pos IS NOT NULL AND es.pos = ANY(%s))
  AND NOT (ed.role IS NOT NULL AND (ed.role = ANY(%s) OR ed.role ~ %s))
  AND ed.template_name <> 'form_of'
"""

CREATE_SQL = """
CREATE TABLE closure (
    source_line_no INTEGER NOT NULL REFERENCES entries(line_no),
    target_line_no INTEGER NOT NULL REFERENCES entries(line_no),
    depth          SMALLINT NOT NULL,
    source_lang    TEXT,
    target_lang    TEXT,
    CONSTRAINT closure_no_self_loop CHECK (source_line_no <> target_line_no),
    CONSTRAINT closure_unique_pair UNIQUE (source_line_no, target_line_no)
)
"""

COPY_SQL = (
    "COPY closure (source_line_no, target_line_no, depth, source_lang, target_lang) "
    "FROM STDIN"
)

BATCH = 200_000


def main():
    t0 = time.time()
    conn = psycopg.connect(dbname="etygraph", user="postgres", autocommit=True)
    cur = conn.cursor()
    filter_params = (list(AFFIX_POS), list(AFFIX_ROLES), AFFIX_ROLE_RE)

    print("audit: counting affix-filter impact on edge rows...", flush=True)
    cur.execute(
        AUDIT_SQL,
        (list(AFFIX_POS), list(AFFIX_ROLES), AFFIX_ROLE_RE,
         list(AFFIX_POS), list(AFFIX_ROLES), AFFIX_ROLE_RE),
    )
    total, pos_affix, role_affix, both, form_of_rows = cur.fetchone()
    removed = pos_affix + role_affix - both
    print(
        f"audit: total_edges={total} pos_affix={pos_affix} role_affix={role_affix} "
        f"both={both} removed={removed} ({removed / total:.1%}) "
        f"form_of_rows={form_of_rows} (excluded from traversal)",
        flush=True,
    )

    print("extract: streaming filtered distinct pairs + langs...", flush=True)
    cur.execute(EXTRACT_SQL, filter_params)
    children = defaultdict(list)
    lang = {}
    npairs = 0
    for s, t, sl, tl in cur:
        children[s].append(t)
        if s not in lang:
            lang[s] = sl
        if t not in lang:
            lang[t] = tl
        npairs += 1
    print(
        f"extract: filtered_pairs={npairs} sources={len(children)} nodes={len(lang)} "
        f"secs={time.time() - t0:.1f}",
        flush=True,
    )
    if not (MIN_FILTERED_PAIRS <= npairs <= MAX_FILTERED_PAIRS):
        print(
            f"SANITY GUARD FAILED: filtered pair count {npairs} outside "
            f"[{MIN_FILTERED_PAIRS}, {MAX_FILTERED_PAIRS}]; aborting before any DDL",
            flush=True,
        )
        sys.exit(2)

    print("ddl: dropping/recreating closure table...", flush=True)
    cur.execute("DROP TABLE IF EXISTS closure")
    cur.execute(CREATE_SQL)

    print(f"bfs: per-source min-depth BFS over {len(children)} sources...", flush=True)
    total_rows = 0
    depth_hist = defaultdict(int)
    batch = []

    def flush():
        nonlocal total_rows
        if not batch:
            return
        with cur.copy(COPY_SQL) as cp:
            for row in batch:
                cp.write_row(row)
        total_rows += len(batch)
        batch.clear()

    for i, s in enumerate(children):
        seen = {s}
        frontier = [s]
        d = 0
        sl = lang.get(s)
        while frontier:
            d += 1
            nxt = []
            for u in frontier:
                for v in children.get(u, ()):
                    if v not in seen:
                        seen.add(v)
                        nxt.append(v)
                        depth_hist[d] += 1
                        batch.append((s, v, d, sl, lang.get(v)))
            frontier = nxt
        if len(batch) >= BATCH:
            flush()
        if (i + 1) % 100_000 == 0:
            print(
                f"  progress: sources={i + 1}/{len(children)} rows={total_rows + len(batch)} "
                f"secs={time.time() - t0:.1f}",
                flush=True,
            )
    flush()
    print(
        f"bfs: done rows={total_rows} secs={time.time() - t0:.1f}", flush=True
    )
    print(f"bfs: depth histogram={sorted(depth_hist.items())}", flush=True)

    print("indexes: creating...", flush=True)
    cur.execute("CREATE INDEX closure_target_idx ON closure (target_line_no)")
    cur.execute(
        "CREATE INDEX closure_source_lang_idx ON closure (source_line_no, target_lang)"
    )
    cur.execute("ANALYZE closure")
    print(f"indexes: done secs={time.time() - t0:.1f}", flush=True)

    print("verify: running checks...", flush=True)
    ok = True
    cur.execute(
        "SELECT count(*) FILTER (WHERE depth = 1), count(*), max(depth), "
        "count(*) FILTER (WHERE source_lang IS NULL OR target_lang IS NULL) "
        "FROM closure"
    )
    d1, tot, maxd, null_langs = cur.fetchone()
    print(
        f"verify: depth1={d1} (expected {npairs}) total={tot} max_depth={maxd} "
        f"null_langs={null_langs}",
        flush=True,
    )
    if d1 != npairs:
        print("verify: FAIL depth=1 count does not match filtered pair count", flush=True)
        ok = False
    cur.execute("SELECT count(*) FROM closure WHERE source_line_no = target_line_no")
    selfp = cur.fetchone()[0]
    print(f"verify: self_pairs={selfp}", flush=True)
    if selfp != 0:
        ok = False

    # Witness invariant on a 5% sample: every depth>1 row (s,t,d) must have a
    # filtered edge (s,m) and a closure row (m,t,d-1).  Checked in SQL (an
    # independent code path from the Python BFS that produced the rows).
    print("verify: loading filtered edges into temp table for witness check...", flush=True)
    cur.execute("CREATE TEMP TABLE filt_check (source_line_no INT, target_line_no INT)")
    with cur.copy("COPY filt_check (source_line_no, target_line_no) FROM STDIN") as cp:
        for s, ts in children.items():
            for t in ts:
                cp.write_row((s, t))
    cur.execute("CREATE INDEX filt_check_src_idx ON filt_check (source_line_no)")
    cur.execute(
        """
        SELECT count(*) AS sampled,
               count(*) FILTER (WHERE NOT EXISTS (
                   SELECT 1 FROM filt_check f
                   JOIN closure c2 ON c2.source_line_no = f.target_line_no
                                AND c2.target_line_no = c.target_line_no
                                AND c2.depth = c.depth - 1
                   WHERE f.source_line_no = c.source_line_no
               )) AS violations
        FROM (SELECT source_line_no, target_line_no, depth FROM closure
              WHERE depth > 1 AND random() < 0.05 OFFSET 0) c
        """
    )
    sampled, violations = cur.fetchone()
    print(f"verify: witness sampled={sampled} violations={violations}", flush=True)
    if violations:
        ok = False

    cur.execute("SELECT pg_size_pretty(pg_total_relation_size('closure'))")
    print(f"verify: closure total size = {cur.fetchone()[0]}", flush=True)
    print(
        f"RESULT {'OK' if ok else 'FAILED'} total_secs={time.time() - t0:.1f}",
        flush=True,
    )
    cur.close()
    conn.close()
    sys.exit(0 if ok else 1)


main()
