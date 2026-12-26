"""Reproduce pass 3 (form_of) resolution for sanguinem la (2923173).

Read-only: queries the live DB, rebuilds the mini-lookup exactly like
build_edges.py pass 3a/3b would for this one entry, and prints every step.
"""
import unicodedata
import psycopg
from psycopg.rows import dict_row

import build_edges as be

conn = psycopg.connect("dbname=etygraph user=postgres", row_factory=dict_row)
cur = conn.cursor()

LINE = 2923173  # sanguinem la noun

# --- the entry's senses, as pass 3b sees them (FORM_OF_SCAN_SQL) ---
cur.execute(
    "SELECT line_no, lang_code, pos, json->'senses' AS senses FROM entries WHERE line_no = %s",
    (LINE,),
)
row = cur.fetchone()
print("entry:", {k: v for k, v in row.items() if k != "senses"})
print("senses:", row["senses"])

pairs = be.extract_form_of_pairs(row["senses"])
print("\nextract_form_of_pairs ->", pairs)

# --- diacritic codes, as build_edges preloads them ---
cur.execute("SELECT code FROM languages WHERE diacritic_stripping = TRUE")
diacritic_codes = frozenset(r["code"] for r in cur.fetchall())
print("\ndiatic codes include 'la':", "la" in diacritic_codes)

lang_code = row["lang_code"]
pos = row["pos"] or ""

# --- pass 3a: which (lang, word) pairs would be collected for this entry? ---
all_pairs = set()
for w, _raw in pairs:
    variants = be.collect_pair_words(w, "", lang_code, diacritic_codes)
    print(f"\nref word {w!r} (codepoints: {[hex(ord(c)) for c in w]})")
    print("  fold_diacritics ->", repr(be.fold_diacritics(w)))
    print("  collected variants:", sorted(variants))
    for wf in variants:
        all_pairs.add((lang_code, wf))

# --- load candidate entries for those pairs, like pass 3a bulk load ---
lookup = be.EntryLookup(diacritic_codes=diacritic_codes,
                        tonos_codes=be.TONOS_FOLD_CODES)
cur.execute(
    """SELECT e.lang_code, e.word, e.line_no, e.pos, e.etymology_number,
              e.json->'senses' AS senses, e.status
       FROM entries e
       WHERE (e.lang_code, e.word) IN (SELECT * FROM (VALUES %s) AS v(lang_code, word))"""
    % ",".join(["(%s,%s)"] * len(all_pairs)),
    [x for pair in all_pairs for x in pair],
)
loaded = cur.fetchall()
print(f"\ncandidate entries loaded: {len(loaded)}")
for e in loaded:
    glosses = []
    if e["senses"]:
        for s in e["senses"][:3]:
            glosses.extend(s.get("glosses", []))
    lookup.add(e["lang_code"], e["word"], e["line_no"], e["pos"],
               e["etymology_number"], glosses)
    print("  ", e["line_no"], repr(e["word"]), e["pos"], e["status"])

# --- pass 3b: resolve each ref ---
print()
for w, raw_obj in pairs:
    ref = be.Ref(lang_code=lang_code, word=w, relation="form_of", role="", raw=w)
    resolved = lookup.resolve(ref, pos)
    print(f"resolve({w!r}, source_pos={pos!r}) -> {resolved}")
    print(f"  ambiguous_count now: {lookup.ambiguous_count}")

# --- what does the DB actually have for edges around this entry? ---
cur.execute(
    """SELECT id, source_line_no, target_line_no, template_name, match_type,
              raw_target_word, raw_args
       FROM edges WHERE target_line_no = %s OR source_line_no = %s""",
    (LINE, LINE),
)
print("\nedges touching", LINE, ":", cur.fetchall())

# --- is there any entry whose word is exactly the ref word? ---
for w, _ in pairs:
    cur.execute("SELECT line_no, word, pos, status FROM entries WHERE lang_code=%s AND word=%s",
                (lang_code, w))
    print(f"\nexact entries for {w!r}:", cur.fetchall())
    cur.execute("SELECT line_no, word, pos, status FROM entries WHERE lang_code=%s AND word=%s",
                (lang_code, be.fold_diacritics(w)))
    print(f"exact entries for folded {be.fold_diacritics(w)!r}:", cur.fetchall())
