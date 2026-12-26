"""Generate human-readable Markdown documentation of the live PostgreSQL database.

For every base table in the `public` schema the report lists:
- the table's role and every column's role (curated comments below, also applied
  to the DB catalog via COMMENT ON so they show up in psql \\d+ / pg_description)
- the exact total row count and total relation size
- CHECK/UNIQUE constraints and indexes (PK/FK membership is in the Key column)
- notable values per column: exact GROUP BY over the whole table (single seq
  scan per column), listed only when a value accounts for MORE THAN 10% of the
  table's rows (NULL included when >10%); when nothing qualifies, the most
  common value is named for context. PK/FK/jsonb/timestamp columns are skipped
  (noted per table).

Usage:
    python document_db.py [--dbname etygraph] [--user postgres]
                          [-o db_documentation.md] [--timeout 900]
                          [--lock-timeout 0] [--no-comments]

Connection defaults to the local etygraph DB (trust auth); standard libpq
environment variables (PGHOST, PGPORT, ...) are honored for anything not
passed explicitly.

--timeout sets statement_timeout (seconds) per query and --lock-timeout sets
lock_timeout (seconds, 0 = wait indefinitely), so a locked or slow table fails
fast instead of hanging the run. Any query failure is recorded in the output
file and the run continues with the remaining tables/columns; the exit code
is 1 if anything failed.

All value statistics are exact (no ANALYZE sampling): the worst column
(entries.word, ~9.2M distinct values) aggregates in ~11 s.
"""

import argparse
import datetime as dt
import os
import re
import sys
import time

import psycopg
from psycopg import sql

SHARE_THRESHOLD = 0.10          # list values accounting for MORE than this share
WORK_MEM = "256MB"              # session-local; helps the hash aggregate on wide columns
MAX_VALUE_LEN = 100

# ---------------------------------------------------------------------------
# Curated role comments (applied via COMMENT ON and rendered in the report).
# Ground truth: .vibe/OVERVIEW.md (Dec 25-26 verified counts and semantics).
# ---------------------------------------------------------------------------

TABLE_COMMENTS = {
    "entries": (
        "One row per wiktextract entry (Wiktionary word entry). line_no is the stable "
        "row identity: the natural key (word, lang_code, pos, etymology_number) is NOT "
        "unique (~110k duplicate groups). Raw trimmed JSON payload in json; status drives "
        "the RELEVANT-only partial index entries_natural_key and UI visibility."
    ),
    "languages": (
        "One row per language observed in entries.lang_code. Drives the UI language "
        "dropdowns (RELEVANT only) and the diacritic-fold fallback used during edge building."
    ),
    "etymology_template_types": (
        "Registry of every distinct etymology template name with its curation status. "
        "Parent of the FKs from etymology_templates.name and edges.template_name; derives "
        "entries.status. RARE has first precedence (tail names together covering at most "
        "1% of all template rows, i.e. bottom 1% by cumulative row coverage), then "
        "lateral = IRRELEVANT, metadata = METADATA, everything else = RELEVANT."
    ),
    "etymology_templates": (
        "One row per object in each entry's json->'etymology_templates' array. "
        "Template order within an entry is not preserved (no ordinal column)."
    ),
    "edges": (
        "Resolved etymology graph edges built from RELEVANT templates (build_edges.py). "
        "Direction: source = ascendant (referenced etymon/component), target = descendant "
        "(the entry carrying the template) - reversed from raw data so graph traversal "
        "walks from descendants up to ascendants. Ambiguous references produce NO edge."
    ),
    "closure": (
        "Transitive closure of the etymology graph over affix-filtered edges "
        "(build_closure.py): every reachable (ascendant, descendant) pair with depth = "
        "minimum hops (1 = direct documented edge). Direction matches edges: source = "
        "ascendant, target = descendant. Affix-POS sources and affix-role edges are "
        "excluded to remove affix hubs; the full edges table is kept untouched."
    ),
}

COLUMN_COMMENTS = {
    ("entries", "line_no"):
        "Primary key. Original line number in the source wiktextract.jsonl dump; the "
        "stable row identity (the natural key is not unique).",
    ("entries", "word"):
        "The entry's word/lemma as written (UTF-8, C collation byte order). NULL for the "
        "50,133 hard-redirect stubs.",
    ("entries", "lang_code"):
        "Wiktionary language code; references languages.code. NULL for hard-redirect stubs.",
    ("entries", "pos"):
        "Part of speech (42 distinct values: noun, verb, adj, name, ...). "
        "'hard-redirect'/'soft-redirect' mark redirect stubs.",
    ("entries", "etymology_number"):
        "Etymology section number within the word (e.g. '1', '2', '1.1'); NULL when the "
        "word has a single etymology (~96% of rows). Part of the natural key.",
    ("entries", "json"):
        "Trimmed wiktextract JSON for the entry: word, lang_code, lang, pos, "
        "etymology_number, first 3 sense glosses, etymology_templates (without expansion).",
    ("entries", "status"):
        "RELEVANT iff at least one linked etymology_templates row joins to "
        "etymology_template_types.status = 'RELEVANT'; otherwise IRRELEVANT (binary CHECK). "
        "Queries must include this predicate to use the partial index entries_natural_key.",
    ("languages", "name"):
        "Human-readable language name (from the wiktextract 'lang' field).",
    ("languages", "code"):
        "Primary key. Wiktionary language code, matches entries.lang_code.",
    ("languages", "entry_count"):
        "Number of entries rows with this lang_code (NULL-lang_code stub rows excluded, "
        "so SUM(entry_count) < total entries rows).",
    ("languages", "diacritic_stripping"):
        "TRUE only for the hand-reviewed fold-fallback subset curated in "
        "diacritic_languages.py (ang, ar, be, bg, goh, gmh, la, lt, odt, ru, uk). Exact "
        "matches always win; the flag only permits an additional NFD combining-mark folded "
        "candidate on a miss.",
    ("languages", "status"):
        "RELEVANT iff the language has >=1 RELEVANT entry (derived from entries.status; "
        "binary CHECK). IRRELEVANT languages are excluded from UI dropdowns.",
    ("etymology_template_types", "name"):
        "Primary key. Template name as it appears in wiktextract etymology_templates "
        "(e.g. 'ety', 'inh', 'cog').",
    ("etymology_template_types", "status"):
        "Curation status: RELEVANT (142 names - the 18 directional/component families "
        "plus names without edge-extraction rules yet), IRRELEVANT (lateral cog/doublet "
        "family), METADATA (yesno/glossary/etymid/m-g/lit), RARE (960 tail names that "
        "together cover <=1% of all template rows - no later semantic checks). "
        "CHECK constraint allows exactly these four values.",
    ("etymology_templates", "line_no"):
        "FK -> entries(line_no). The entry carrying this template.",
    ("etymology_templates", "name"):
        "Template name; FK -> etymology_template_types(name).",
    ("etymology_templates", "args"):
        "Template arguments as JSONB: positional keys '1'..'n' plus optional named keys "
        "(t/tr/ts, id, tree, text, nocat/nocap, pos, sort, sc, alt1/2, gloss1/2, infl1, "
        "lit, g/g2/g3). All values are strings. Per-template schemas with examples: "
        "template_analysis.md; resolver guide: template_lookup.md.",
    ("etymology_templates", "entry_count"):
        "Denormalized total of rows sharing the same template name, repeated on every row "
        "(computed at build via COUNT(*) OVER (PARTITION BY name) - no UPDATE, no MVCC bloat).",
    ("edges", "id"):
        "Primary key (bigserial).",
    ("edges", "source_line_no"):
        "FK -> entries(line_no). The ascendant entry: the referenced etymon or component.",
    ("edges", "target_line_no"):
        "FK -> entries(line_no). The descendant entry: the one carrying the template.",
    ("edges", "template_name"):
        "FK -> etymology_template_types(name). The template that produced this edge.",
    ("edges", "relation"):
        "Relation keyword: the template name or a ':keyword' from packed refs "
        "(e.g. 'inh', 'bor', 'afeq').",
    ("edges", "role"):
        "Component role: base, suffix, prefix, component, root, alternate; empty string '' "
        "when the template carries no role semantics (build_edges.py default; 0 NULLs).",
    ("edges", "match_type"):
        "Resolution rule that matched the target: 'exact', 'reconstruction' (leading-* "
        "removed), 'diacritic_fold' (NFD combining-mark strip, flagged languages only), "
        "'diacritic_fold_reconstruction'. Ambiguous refs create no edge.",
    ("edges", "raw_args"):
        "Original template args JSONB, preserved for audit/provenance.",
    ("edges", "raw_target_lang"):
        "Target language code as written in the template args, before resolution.",
    ("edges", "raw_target_word"):
        "Target word as written in the template args, before resolution (may keep a "
        "leading '*' or root hyphens).",
    ("edges", "created_at"):
        "Row insertion timestamp (default now()).",
    ("closure", "source_line_no"):
        "FK -> entries(line_no). The ascendant entry. Part of UNIQUE (source_line_no, "
        "target_line_no); the unique index also serves source-prefix scans.",
    ("closure", "target_line_no"):
        "FK -> entries(line_no). The descendant entry reachable from source. Indexed "
        "(closure_target_idx) for up-walks (ancestors of X).",
    ("closure", "depth"):
        "Minimum number of hops from source to target in the filtered graph (BFS "
        "guarantees min depth; 1 = direct documented edge).",
    ("closure", "source_lang"):
        "Denormalized lang_code of the source entry, for known-languages relatives queries.",
    ("closure", "target_lang"):
        "Denormalized lang_code of the target entry. Indexed together with source_line_no "
        "(closure_source_lang_idx) for the relatives query.",
}

# ---------------------------------------------------------------------------
# SQL
# ---------------------------------------------------------------------------

COLUMNS_SQL = """
SELECT a.attname,
       format_type(a.atttypid, a.atttypmod) AS data_type,
       NOT a.attnotnull AS is_nullable,
       pg_get_expr(d.adbin, d.adrelid) AS column_default
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
JOIN pg_attribute a ON a.attrelid = c.oid
LEFT JOIN pg_attrdef d ON d.adrelid = c.oid AND d.adnum = a.attnum
WHERE n.nspname = 'public' AND c.relname = %s AND c.relkind IN ('r', 'p')
  AND a.attnum > 0 AND NOT a.attisdropped
ORDER BY a.attnum
"""

PK_SQL = """
SELECT a.attname
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
JOIN pg_index i ON i.indrelid = c.oid AND i.indisprimary
JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = ANY (i.indkey)
WHERE n.nspname = 'public' AND c.relname = %s
"""

FK_SQL = """
SELECT kcu.column_name, ccu.table_name AS foreign_table, ccu.column_name AS foreign_column
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage ccu
  ON tc.constraint_name = ccu.constraint_name AND tc.table_schema = ccu.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND tc.table_schema = 'public' AND tc.table_name = %s
"""

CONSTRAINTS_SQL = """
SELECT conname, contype, pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE conrelid = %s::regclass AND contype IN ('c', 'u')
ORDER BY contype, conname
"""

INDEXES_SQL = """
SELECT indexname, indexdef FROM pg_indexes
WHERE schemaname = 'public' AND tablename = %s
ORDER BY indexname
"""

# One seq scan per column: all groups aggregated once (MATERIALIZED); the
# summary carries distinct-non-NULL / NULL count / total / most common
# non-NULL value; the LEFT JOIN emits only groups above the threshold
# (passed as a literal computed from the exact row count). When no group
# qualifies, a single row with NULL a.* plus the summary is returned.
EXACT_VALUES_SQL = """
WITH agg AS MATERIALIZED (
    SELECT {col} AS val, COUNT(*) AS cnt
    FROM {tbl}
    GROUP BY {col}
),
summ AS (
    SELECT COUNT(*) FILTER (WHERE val IS NOT NULL) AS n_distinct,
           COALESCE(SUM(cnt) FILTER (WHERE val IS NULL), 0)::bigint AS null_cnt,
           SUM(cnt)::bigint AS total,
           (SELECT val FROM agg WHERE val IS NOT NULL
             ORDER BY cnt DESC, val LIMIT 1) AS top_val,
           (SELECT cnt FROM agg WHERE val IS NOT NULL
             ORDER BY cnt DESC, val LIMIT 1) AS top_cnt
    FROM agg
)
SELECT a.val, a.cnt, s.n_distinct, s.null_cnt, s.total, s.top_val, s.top_cnt
FROM summ s
LEFT JOIN agg a ON a.cnt > {threshold}
ORDER BY a.cnt DESC NULLS LAST
"""

SKIP_TYPES = {"jsonb", "timestamp without time zone", "timestamp with time zone"}


def md_cell(value):
    """Render a value as a Markdown table cell."""
    if value is None:
        return "*NULL*"
    if value == "":
        return "''"
    s = str(value).replace("\r", "").replace("\n", "␤").replace("|", "\\|")
    if len(s) > MAX_VALUE_LEN:
        s = s[: MAX_VALUE_LEN - 1] + "…"
    return s


def base_type(format_type):
    return format_type.split("(", 1)[0].strip().lower()


def pct(cnt, total):
    return f"{100.0 * cnt / total:.2f}%" if total else ""


def short_index_def(indexdef):
    """'CREATE UNIQUE INDEX x ON public.t USING btree (a) WHERE ...' -> ('UNIQUE ', '(a) WHERE ...')."""
    m = re.match(r"CREATE (UNIQUE )?INDEX \S+ ON (?:\w+\.)?\S+ USING \w+ (.*)", indexdef, re.S)
    if not m:
        return "", indexdef
    return (m.group(1) or ""), m.group(2)


def first_sentence(text, limit=110):
    s = text.split(". ")[0]
    s = s if s.endswith(".") else s + "."
    return s if len(s) <= limit else s[: limit - 1] + "…"


def main():
    parser = argparse.ArgumentParser(
        description="Document the live DB (roles, row counts, >10% notable values) as Markdown."
    )
    parser.add_argument("--dbname", default=os.environ.get("PGDATABASE", "etygraph"))
    parser.add_argument("--user", default=os.environ.get("PGUSER", "postgres"))
    parser.add_argument("-o", "--output", default="db_documentation.md")
    parser.add_argument("--timeout", type=int, default=900,
                        help="statement_timeout per query in seconds (default 900)")
    parser.add_argument("--lock-timeout", type=int, default=0,
                        help="lock_timeout in seconds; 0 = wait indefinitely (default)")
    parser.add_argument("--no-comments", action="store_true",
                        help="do not apply COMMENT ON statements to the DB catalog")
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass  # older Python / unusual console; progress prints may degrade

    t0 = time.perf_counter()

    def log(msg):
        print(f"[{time.perf_counter() - t0:7.1f}s] {msg}", flush=True)

    conn = psycopg.connect(dbname=args.dbname, user=args.user, autocommit=True)
    conn.execute(f"SET work_mem = '{WORK_MEM}'")
    conn.execute(f"SET statement_timeout = {args.timeout * 1000}")
    if args.lock_timeout:
        conn.execute(f"SET lock_timeout = {args.lock_timeout * 1000}")

    server_version = conn.execute("SHOW server_version").fetchone()[0]
    db_size = conn.execute(
        "SELECT pg_size_pretty(pg_database_size(current_database()))").fetchone()[0]
    tables = [r[0] for r in conn.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY table_name")]
    views = [r[0] for r in conn.execute(
        "SELECT table_name FROM information_schema.views "
        "WHERE table_schema = 'public' ORDER BY table_name")]

    failures = []

    # Apply curated comments to the DB catalog.
    if not args.no_comments:
        log("applying COMMENT ON statements ...")
        for table in tables:
            if table in TABLE_COMMENTS:
                try:
                    conn.execute(
                        sql.SQL("COMMENT ON TABLE {} IS {}").format(
                            sql.Identifier(table), sql.Literal(TABLE_COMMENTS[table])))
                except psycopg.Error as e:
                    failures.append(f"COMMENT ON TABLE {table}: {e.diag.message_primary}")
        for (table, column), comment in COLUMN_COMMENTS.items():
            if table not in tables:
                failures.append(f"COMMENT ON COLUMN {table}.{column}: table not in DB")
                continue
            try:
                conn.execute(
                    sql.SQL("COMMENT ON COLUMN {}.{} IS {}").format(
                        sql.Identifier(table), sql.Identifier(column), sql.Literal(comment)))
            except psycopg.Error as e:
                failures.append(f"COMMENT ON COLUMN {table}.{column}: {e.diag.message_primary}")

    header = []
    header.append(f"# Database documentation — `{args.dbname}`")
    header.append("")
    header.append(f"Generated by `document_db.py` on "
                 f"{dt.datetime.now().astimezone():%Y-%m-%d %H:%M:%S %Z} from the live database.")
    header.append("")
    header.append(f"- Server: PostgreSQL {server_version}")
    header.append(f"- Database size: {db_size}")
    header.append(f"- Schema: `public` — {len(tables)} base tables"
                 + (f", views: {', '.join('`' + v + '`' for v in views)}" if views else ", no views"))
    header.append("- Row counts are exact `COUNT(*)`. Notable values are exact `GROUP BY` "
                 "over the whole table (one seq scan per column), listed only when a value "
                 "accounts for **more than "
                 f"{int(SHARE_THRESHOLD * 100)}% of the table's rows** (NULL included when "
                 "above the threshold); when nothing qualifies, the most common value is "
                 "named for context.")
    if not args.no_comments:
        header.append("- Table/column role comments are curated in `document_db.py` and were "
                      "applied to the database catalog with `COMMENT ON` (visible in psql via "
                      "`\\d+` and `pg_description`).")
    header.append("")

    overview = []
    sections = []

    for table in tables:
        log(f"{table} ...")
        lines = [f"## `{table}`", ""]

        if table in TABLE_COMMENTS:
            lines.append(TABLE_COMMENTS[table])
            lines.append("")

        columns = conn.execute(COLUMNS_SQL, (table,)).fetchall()
        pk_cols = {r[0] for r in conn.execute(PK_SQL, (table,))}
        fk_map = {r[0]: (r[1], r[2]) for r in conn.execute(FK_SQL, (table,))}
        constraints = conn.execute(CONSTRAINTS_SQL, (table,)).fetchall()
        unique_cols = set()
        for conname, contype, definition in constraints:
            if contype == "u":
                m = re.match(r"UNIQUE \((.+)\)", definition)
                if m:
                    unique_cols.update(c.strip().strip('"') for c in m.group(1).split(","))
        indexes = conn.execute(INDEXES_SQL, (table,)).fetchall()

        # Exact row count + size.
        total = None
        size = None
        try:
            total = conn.execute(
                sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table))
            ).fetchone()[0]
            size = conn.execute(
                "SELECT pg_size_pretty(pg_total_relation_size(%s))", (table,)
            ).fetchone()[0]
            lines.append(f"**Total rows:** {total:,} · **Total size:** {size}")
        except psycopg.Error as e:
            failures.append(f"{table}: row count failed: {e.diag.message_primary}")
            lines.append(f"**Total rows:** unavailable ({e.diag.message_primary})")
        lines.append("")

        # Columns.
        lines.append("### Columns")
        lines.append("")
        lines.append("| # | Column | Type | Nullable | Default | Key | Role |")
        lines.append("|---:|---|---|---|---|---|---|")
        for i, (name, dtype, nullable, default) in enumerate(columns, 1):
            key = []
            if name in pk_cols:
                key.append("PK")
            if name in fk_map:
                ft, fc = fk_map[name]
                key.append(f"FK → `{ft}`(`{fc}`)")
            if name in unique_cols:
                key.append("UNIQUE")
            role = COLUMN_COMMENTS.get((table, name), "")
            lines.append(f"| {i} | `{md_cell(name)}` | {md_cell(dtype)} | "
                         f"{'YES' if nullable else 'NO'} | {md_cell(default) if default else ''} | "
                         f"{'; '.join(key)} | {role} |")
        lines.append("")
        overview.append((table, total, size, len(columns), TABLE_COMMENTS.get(table, "")))

        # Constraints (CHECK + UNIQUE; PK/FK/NOT NULL are in the Key/Nullable columns).
        if constraints:
            lines.append("### Constraints")
            lines.append("")
            for conname, contype, definition in constraints:
                lines.append(f"- `{conname}`: {definition}")
            lines.append("")

        # Indexes.
        if indexes:
            lines.append("### Indexes")
            lines.append("")
            for indexname, indexdef in indexes:
                unique, rest = short_index_def(indexdef)
                lines.append(f"- `{indexname}`{' UNIQUE' if unique else ''} ON {rest}")
            lines.append("")

        # Notable values per column (exact GROUP BY; skip key/jsonb/timestamp columns).
        skipped = []
        for name, dtype, nullable, default in columns:
            btype = base_type(dtype)
            if name in pk_cols or name in fk_map:
                skipped.append(f"`{name}` (key column)")
                continue
            if btype in SKIP_TYPES:
                skipped.append(f"`{name}` ({btype})")
                continue
            if total is None:
                skipped.append(f"`{name}` (row count unavailable)")
                continue

            lines.append(f"### Notable values — `{name}` ({dtype})")
            lines.append("")
            try:
                rows = conn.execute(
                    sql.SQL(EXACT_VALUES_SQL).format(
                        col=sql.Identifier(name),
                        tbl=sql.Identifier(table),
                        threshold=sql.Literal(total * SHARE_THRESHOLD),
                    )
                ).fetchall()
                if not rows:
                    lines.append("_(no rows)_")
                    lines.append("")
                    continue
                # Summary fields are repeated on every row; take from the first.
                _, _, n_distinct, null_cnt, summ_total, top_val, top_cnt = rows[0]
                lines.append(f"NULLs: {null_cnt:,} ({pct(null_cnt, total)} of rows); "
                             f"distinct non-NULL values: {n_distinct:,}")
                lines.append("")
                qualifying = [r for r in rows if r[1] is not None]
                if qualifying:
                    lines.append("| Value | Count | % of rows |")
                    lines.append("|---|---:|---:|")
                    for val, cnt, *_ in qualifying:
                        lines.append(f"| {md_cell(val)} | {cnt:,} | {pct(cnt, total)} |")
                elif top_cnt:
                    lines.append(f"No value exceeds {int(SHARE_THRESHOLD * 100)}% of rows "
                                 f"(most common: {md_cell(top_val)} — {top_cnt:,} "
                                 f"{'row' if top_cnt == 1 else 'rows'}, "
                                 f"{pct(top_cnt, total)}).")
                else:
                    lines.append(f"No value exceeds {int(SHARE_THRESHOLD * 100)}% of rows.")
            except psycopg.Error as e:
                failures.append(f"{table}.{name}: values failed: {e.diag.message_primary}")
                lines.append(f"_(query failed: {e.diag.message_primary})_")
            lines.append("")

        if skipped:
            lines.append(f"*Value analysis skipped for: {', '.join(skipped)}.*")
            lines.append("")

        sections.extend(lines)

    # Assemble: header, overview, per-table sections, warnings.
    out = list(header)
    out.append("## Tables overview")
    out.append("")
    out.append("| Table | Rows | Size | Columns | Role |")
    out.append("|---|---:|---:|---:|---|")
    for table, total, size, ncols, comment in overview:
        row = f"| `{table}` | {total:,} | {size} | {ncols} | {first_sentence(comment)} |" \
            if total is not None else \
            f"| `{table}` | unavailable | {size} | {ncols} | {first_sentence(comment)} |"
        out.append(row)
    out.append("")
    out.extend(sections)

    if failures:
        out.append("## Warnings")
        out.append("")
        for f in failures:
            out.append(f"- {f}")
        out.append("")

    with open(args.output, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")

    log(f"wrote {args.output} ({len(tables)} tables, {len(failures)} failures)")
    conn.close()
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
