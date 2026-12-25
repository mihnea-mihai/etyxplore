"""Create the edges table for the etymology graph.

Edge direction: source = ascendant (referenced etymon), target = descendant
(the entry that carries the template). This is reversed from the raw data
because graph traversal starts from descendants and walks up to ascendants.

The caller owns the transaction.
"""

CREATE_EDGES_TABLE_SQL = """
CREATE TABLE edges (
    id              BIGSERIAL PRIMARY KEY,
    source_line_no  INTEGER NOT NULL REFERENCES entries(line_no),
    target_line_no  INTEGER NOT NULL REFERENCES entries(line_no),
    template_name   TEXT NOT NULL REFERENCES etymology_template_types(name),
    relation        TEXT,
    role            TEXT,
    match_type      TEXT NOT NULL DEFAULT 'exact',
    raw_args        JSONB,
    raw_target_lang TEXT,
    raw_target_word TEXT,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT edges_no_self_loop CHECK (source_line_no <> target_line_no)
)
"""

CREATE_EDGES_INDEXES_SQL = """
CREATE INDEX edges_source_idx ON edges (source_line_no);
CREATE INDEX edges_target_idx ON edges (target_line_no);
CREATE INDEX edges_template_idx ON edges (template_name);
CREATE INDEX edges_source_target_idx ON edges (source_line_no, target_line_no);
"""


def create_edges_table(cur):
    """Create the edges table and its indexes in the current transaction."""
    cur.execute(CREATE_EDGES_TABLE_SQL)
    cur.execute(CREATE_EDGES_INDEXES_SQL)


if __name__ == "__main__":
    import psycopg

    conn = psycopg.connect(dbname="etygraph", user="postgres", autocommit=False)
    cur = conn.cursor()
    create_edges_table(cur)
    conn.commit()
    cur.close()
    conn.close()
    print("edges table created.")
