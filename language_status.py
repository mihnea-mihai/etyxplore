"""Add the language-level relevance flag.

A language is RELEVANT when at least one of its entries is RELEVANT
(entries.status = 'RELEVANT'); every other language is IRRELEVANT.
IRRELEVANT languages stay in the table (name/entry_count remain valid)
but are excluded from the web UI language dropdowns (app.py filters on
languages.status = 'RELEVANT').

The caller owns the transaction and must run this after entries.status
has been populated (see entry_status.py); language relevance derives
from entry status.
"""

ADD_LANGUAGE_STATUS_COLUMN_SQL = """
ALTER TABLE languages
    ADD COLUMN status TEXT NOT NULL DEFAULT 'IRRELEVANT'
"""

ADD_LANGUAGE_STATUS_CHECK_SQL = """
ALTER TABLE languages
    ADD CONSTRAINT languages_status_check
    CHECK (status IN ('RELEVANT', 'IRRELEVANT'))
"""

# One scan of the RELEVANT entries (the entries_natural_key partial index
# covers status = 'RELEVANT' rows) collects the distinct relevant lang_codes;
# the UPDATE then touches only those languages rows. NULL lang_code entries
# belong to no language and are ignored (COUNT/DISTINCT skip NULLs too).
POPULATE_LANGUAGE_STATUS_SQL = """
UPDATE languages AS l
SET status = 'RELEVANT'
FROM (
    SELECT DISTINCT lang_code
    FROM entries
    WHERE status = 'RELEVANT'
) AS r
WHERE l.code = r.lang_code
"""


def create_language_status(cur):
    """Add, populate, and constrain languages.status in one transaction."""
    cur.execute(ADD_LANGUAGE_STATUS_COLUMN_SQL)
    cur.execute(ADD_LANGUAGE_STATUS_CHECK_SQL)
    cur.execute(POPULATE_LANGUAGE_STATUS_SQL)
