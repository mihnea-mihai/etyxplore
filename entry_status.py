"""Add the entry-level relevance flag and its partial lookup index.

An entry is RELEVANT when at least one of its etymology_templates rows has
etymology_template_types.status = 'RELEVANT'. All other entries are
IRRELEVANT. The caller owns the transaction and must run this after the
template registry has been created and populated.

The natural-key index is partial rather than status-prefixed: it contains only
RELEVANT rows, so queries must include status = 'RELEVANT' for PostgreSQL to
use it. entries_pkey(line_no) is deliberately left unchanged for row identity
and foreign keys.
"""

ADD_ENTRY_STATUS_COLUMN_SQL = """
ALTER TABLE entries
    ADD COLUMN status TEXT NOT NULL DEFAULT 'IRRELEVANT'
"""

ADD_ENTRY_STATUS_CHECK_SQL = """
ALTER TABLE entries
    ADD CONSTRAINT entries_status_check
    CHECK (status IN ('RELEVANT', 'IRRELEVANT'))
"""

POPULATE_ENTRY_STATUS_SQL = """
WITH relevant_entries AS (
    SELECT DISTINCT t.line_no
    FROM etymology_templates AS t
    JOIN etymology_template_types AS tt ON tt.name = t.name
    WHERE tt.status = 'RELEVANT'
)
UPDATE entries AS e
SET status = 'RELEVANT'
FROM relevant_entries AS r
WHERE e.line_no = r.line_no
"""

DROP_ENTRY_NATURAL_INDEX_SQL = """
DROP INDEX IF EXISTS entries_natural_key
"""

CREATE_ENTRY_NATURAL_INDEX_SQL = """
CREATE INDEX entries_natural_key
    ON entries (word, lang_code, pos, etymology_number)
    WHERE status = 'RELEVANT'
"""


def create_entry_status(cur):
    """Add, populate, constrain, and index entries.status in one transaction."""
    cur.execute(ADD_ENTRY_STATUS_COLUMN_SQL)
    cur.execute(ADD_ENTRY_STATUS_CHECK_SQL)
    cur.execute(POPULATE_ENTRY_STATUS_SQL)
    cur.execute(DROP_ENTRY_NATURAL_INDEX_SQL)
    cur.execute(CREATE_ENTRY_NATURAL_INDEX_SQL)
