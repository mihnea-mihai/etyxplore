"""Create and populate the etymology template-type registry.

The registry is the one-row-per-name parent for etymology_templates.name.
RARE has absolute precedence: names outside the established top 25 by
cumulative row coverage are RARE and receive no later semantic checks.
Only the remaining top-25 names need lateral/metadata classification.

The caller owns the transaction. The same function is used by build_db.py and
by the one-off live migration so their classification logic cannot drift.
"""

CREATE_TEMPLATE_TYPES_SQL = """
CREATE TABLE etymology_template_types (
    name TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    CONSTRAINT etymology_template_types_status_check
        CHECK (status IN ('RELEVANT', 'IRRELEVANT', 'METADATA', 'RARE'))
)
"""

POPULATE_TEMPLATE_TYPES_SQL = """
WITH counts AS (
    SELECT name, COUNT(*) AS row_count
    FROM etymology_templates
    GROUP BY name
),
ranked AS (
    SELECT name,
           row_count,
           ROW_NUMBER() OVER (ORDER BY row_count DESC, name) AS rank
    FROM counts
)
INSERT INTO etymology_template_types (name, status)
SELECT name,
       CASE
           -- Bottom ~10% by cumulative row coverage: outside the top 25.
           -- This branch deliberately comes first; do not reclassify RARE
           -- names as lateral, metadata, or relevant afterwards.
           WHEN rank > 25 THEN 'RARE'
           -- Lateral/cognate/doublet relations are not wanted as graph edges.
           -- Observed variants are listed for completeness, although all
           -- variants outside the top 25 have already become RARE above.
           WHEN name IN (
               'cog', 'doublet', 'ncog', 'noncog', 'noncognate',
               'cognate', 'false cognate', 'fcog', 'cog-lite',
               'cog/sl-tonal', 'piecewise doublet', 'piecewise_doublet'
           ) THEN 'IRRELEVANT'
           -- Display/label/anchor templates in the remaining top 25.
           WHEN name IN ('yesno', 'glossary', 'etymid', 'm-g', 'lit')
               THEN 'METADATA'
           -- The other current top-25 names are directional etymology or
           -- component relations (ety, inh, der, af, bor, suffix, affix,
           -- bor+, compound, prefix, etymon, inh+, com, root, suf, surf,
           -- uder, lbor).
           ELSE 'RELEVANT'
       END AS status
FROM ranked
"""

CREATE_TEMPLATE_NAME_INDEX_SQL = """
CREATE INDEX etymology_templates_name_idx
    ON etymology_templates (name)
"""

ADD_TEMPLATE_NAME_FK_SQL = """
ALTER TABLE etymology_templates
    ADD CONSTRAINT etymology_templates_name_fk
    FOREIGN KEY (name) REFERENCES etymology_template_types (name)
"""


def create_template_types(cur):
    """Create, populate, index, and link the registry in the current transaction."""
    cur.execute(CREATE_TEMPLATE_TYPES_SQL)
    cur.execute(POPULATE_TEMPLATE_TYPES_SQL)
    # The child index supports both FK checks and future status/name joins.
    cur.execute(CREATE_TEMPLATE_NAME_INDEX_SQL)
    cur.execute(ADD_TEMPLATE_NAME_FK_SQL)
