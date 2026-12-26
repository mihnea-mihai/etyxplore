"""Create and populate the etymology template-type registry.

The registry is the one-row-per-name parent for etymology_templates.name.
RARE has absolute precedence: the tail names that together account for at
most 1% of all template rows (bottom 1% by cumulative row coverage) are
RARE and receive no later semantic checks. Ties (equal row_count) are
kept together by a RANGE window, so the cutoff never splits a group of
same-count names. Only the remaining names need lateral/metadata
classification.

The caller owns the transaction. The same classification SELECT
(CLASSIFY_TEMPLATE_TYPES_SQL) is used by build_db.py (INSERT) and by the
one-off live migration (UPDATE) so their classification logic cannot drift.
"""

CREATE_TEMPLATE_TYPES_SQL = """
CREATE TABLE etymology_template_types (
    name TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    CONSTRAINT etymology_template_types_status_check
        CHECK (status IN ('RELEVANT', 'IRRELEVANT', 'METADATA', 'RARE'))
)
"""

CLASSIFY_TEMPLATE_TYPES_SQL = """
WITH counts AS (
    SELECT name, COUNT(*) AS row_count
    FROM etymology_templates
    GROUP BY name
),
ranked AS (
    SELECT name,
           row_count,
           -- Rows of all names with row_count <= this name's (RANGE keeps
           -- ties together), plus the grand total for the 1% threshold.
           SUM(row_count) OVER (
               ORDER BY row_count
               RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
           ) AS cum_from_bottom,
           SUM(row_count) OVER () AS total_rows
    FROM counts
)
SELECT name,
       CASE
           -- Bottom 1% by cumulative row coverage: the tail names that
           -- together account for at most 1% of all template rows.
           -- This branch deliberately comes first; do not reclassify RARE
           -- names as lateral, metadata, or relevant afterwards.
           WHEN cum_from_bottom <= 0.01 * total_rows THEN 'RARE'
           -- Lateral/cognate/doublet relations are not wanted as graph edges.
           WHEN name IN (
               'cog', 'doublet', 'ncog', 'noncog', 'noncognate',
               'cognate', 'false cognate', 'fcog', 'cog-lite',
               'cog/sl-tonal', 'piecewise doublet', 'piecewise_doublet'
           ) THEN 'IRRELEVANT'
           -- Display/label/anchor templates.
           WHEN name IN ('yesno', 'glossary', 'etymid', 'm-g', 'lit')
               THEN 'METADATA'
           -- Everything else: directional etymology or component relations
           -- (ety, inh, der, af, bor, suffix, affix, bor+, compound, prefix,
           -- etymon, inh+, com, root, suf, surf, uder, lbor), plus names
           -- without extraction rules yet (build_edges.py extract_refs
           -- returns no refs for unknown names, so they add no edges).
           ELSE 'RELEVANT'
       END AS status
FROM ranked
"""

POPULATE_TEMPLATE_TYPES_SQL = (
    "INSERT INTO etymology_template_types (name, status)\n"
    + CLASSIFY_TEMPLATE_TYPES_SQL
)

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
