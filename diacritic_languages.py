"""Populate the languages.diacritic_stripping flag.

The flag marks the small, hand-reviewed subset of languages where an NFD
combining-mark fold is a useful *fallback* spelling candidate when an
exact lookup misses (see template_lookup.md section 7). It is opt-in per
language: exact matches always win and folding never replaces them, so
the flag only says "this language may additionally try a folded form".

The caller owns the transaction. The same function is used by build_db.py
and by the one-off live migration so their flag logic cannot drift.
"""

# Languages with verified fold-fallback examples and no linguistic-review
# warning in template_lookup.md section 7. The codes flagged there as
# needing review first (cv, he, sh, syc, yo) are deliberately NOT included;
# add them only after that review happens.
DIACRITIC_STRIPPING_CODES = frozenset({
    "ang", "ar", "be", "bg", "goh", "gmh", "la", "lt", "odt", "ru", "uk",
})

# Used by the one-off live migration; build_db.py creates the column
# directly in its CREATE TABLE languages so the schema stays in one place.
ADD_DIACRITIC_COLUMN_SQL = """
ALTER TABLE languages
    ADD COLUMN diacritic_stripping BOOLEAN NOT NULL DEFAULT FALSE
"""

APPLY_DIACRITIC_FLAGS_SQL = """
UPDATE languages
SET diacritic_stripping = TRUE
WHERE code = ANY(%s)
"""


def apply_diacritic_flags(cur):
    """Set diacritic_stripping=TRUE for the curated codes.

    Requires the column to exist already (build_db.py's CREATE TABLE or
    ADD_DIACRITIC_COLUMN_SQL in the live migration). Returns
    (flagged_count, missing_codes): missing_codes are curated codes with
    no row in languages (i.e. no entries for them in the dump).
    """
    codes = sorted(DIACRITIC_STRIPPING_CODES)
    cur.execute(APPLY_DIACRITIC_FLAGS_SQL, (codes,))
    flagged = cur.rowcount
    cur.execute("SELECT code FROM languages WHERE code = ANY(%s)", (codes,))
    present = {row[0] for row in cur.fetchall()}
    missing = sorted(set(codes) - present)
    return flagged, missing
