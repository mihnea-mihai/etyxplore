"""Validate the prefix-role and Greek-tonos fixes against the live DB.

Mimics the build_edges pipeline for specific refs: collect_pair_words ->
bulk-load matching entries into EntryLookup -> resolve(). No edges are
written; this is read-only.
"""
import os
import sys
import unicodedata
import psycopg

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from build_edges import (
    Ref, EntryLookup, collect_pair_words, fold_greek_tonos,
    TONOS_FOLD_CODES, ROLE_POS, parent_chain,
)

conn = psycopg.connect("dbname=etygraph user=postgres")
cur = conn.cursor()
cur.execute("SELECT code FROM languages WHERE diacritic_stripping = TRUE")
diacritic_codes = frozenset(r[0] for r in cur.fetchall())


def load_lookup(refs):
    """Bulk-load entries for the given refs exactly as pass 1 + bulk load do."""
    pairs = set()
    for ref in refs:
        for code in [ref.lang_code] + parent_chain(ref.lang_code):
            for w in collect_pair_words(ref.word, ref.role, code, diacritic_codes):
                pairs.add((code, w))
    lookup = EntryLookup(diacritic_codes=diacritic_codes,
                         tonos_codes=TONOS_FOLD_CODES)
    for code, w in pairs:
        cur.execute(
            "SELECT line_no, pos, etymology_number, json->'senses' FROM entries "
            "WHERE lang_code = %s AND word = %s", (code, w))
        for line_no, pos, etym_num, senses in cur.fetchall():
            glosses = []
            if senses and isinstance(senses, list):
                for s in senses[:3]:
                    if isinstance(s, dict):
                        glosses.extend(s.get("glosses", []))
            lookup.add(code, w, line_no, pos, etym_num, glosses)
    return lookup


def show(word):
    return f"{word!r} [{', '.join(hex(ord(c)) for c in word)}]"


print("=== fold_greek_tonos sanity ===")
samples = ["βῐ́ος", "βίος", "βιο-", "ἄνθρωπος", "λόγος"]
for s in samples:
    print(f"  {show(s)}")
    print(f"    -> {show(fold_greek_tonos(s))}")

print()
print("=== ROLE_POS ===", ROLE_POS)
print("=== TONOS_FOLD_CODES ===", TONOS_FOLD_CODES)

# ---------------------------------------------------------------------
# Test 1: biomass's {{prefix|en|bio|mass}} ref -> should hit en 'bio-' prefix
# ---------------------------------------------------------------------
print()
print("=== Test 1: prefix ref 'bio' (role=prefix) on biomass ===")
ref1 = Ref(lang_code="en", word="bio", relation="prefix", role="prefix",
           pos_hint="prefix denoting organic life", raw="bio")
lookup1 = load_lookup([ref1])
print("  Lookup keys:", sorted(k for k in lookup1.data if k[0] == "en"))
for k, v in sorted(lookup1.data.items()):
    print(f"    {k}: {[(m[0], m[1]) for m in v]}")
resolved1 = lookup1.resolve(ref1, source_pos="noun")
print(f"  resolve() -> {resolved1}")
cur.execute("SELECT line_no, word, pos FROM entries WHERE line_no = ANY(%s)",
            ([r[0] for r in resolved1],) if resolved1 else ([0],))
for row in cur.fetchall():
    print(f"    target entry: {row}")
ok1 = any(r[0] == 183828 for r in resolved1)
print(f"  {'PASS' if ok1 else 'FAIL'}: expected line 183828 (en 'bio-' prefix)")

# ---------------------------------------------------------------------
# Test 2: grc βιο-'s {{etymon|grc|βῐ́ος}} ref -> should hit grc 'βίος' via tonos_fold
# ---------------------------------------------------------------------
print()
print("=== Test 2: etymon ref 'βῐ́ος' (breve+tonos) on grc βιο- ===")
ref2_word = "βῐ́ος"  # β + U+1FD0 (iota+breve) + U+0301 (tonos) + ο + ς
ref2 = Ref(lang_code="grc", word=ref2_word, relation="etymon", role="", raw=ref2_word)
lookup2 = load_lookup([ref2])
print("  Lookup keys:", sorted(k for k in lookup2.data if k[0] == "grc"))
for k, v in sorted(lookup2.data.items()):
    print(f"    {k}: {[(m[0], m[1]) for m in v]}")
resolved2 = lookup2.resolve(ref2, source_pos="combining_form")
print(f"  resolve() -> {resolved2}")
ok2 = any(r[0] == 440096 for r in resolved2)
match_types = [r[1] for r in resolved2]
print(f"  {'PASS' if ok2 else 'FAIL'}: expected line 440096 (grc 'βίος'), match_type={match_types}")

# ---------------------------------------------------------------------
# Test 3: reverse — ref 'βίος' (tonos only) should still exact-match entry 'βίος'
# ---------------------------------------------------------------------
print()
print("=== Test 3: etymon ref 'βίος' (tonos only) — exact match preserved ===")
ref3 = Ref(lang_code="grc", word="βίος", relation="etymon", role="", raw="βίος")
lookup3 = load_lookup([ref3])
resolved3 = lookup3.resolve(ref3, source_pos="noun")
print(f"  resolve() -> {resolved3}")
ok3 = any(r[0] == 440096 and r[1] == "exact" for r in resolved3)
print(f"  {'PASS' if ok3 else 'FAIL'}: expected exact match on line 440096")

# ---------------------------------------------------------------------
# Test 4: prefix ref where NO prefix entry exists -> strict: no edge
# ---------------------------------------------------------------------
print()
print("=== Test 4: prefix ref with no prefix entry anywhere (strict drop) ===")
# 'zyzzyva' is a noun; there is no 'zyzzyva-' prefix entry.
ref4 = Ref(lang_code="en", word="zyzzyva", relation="prefix", role="prefix", raw="zyzzyva")
lookup4 = load_lookup([ref4])
resolved4 = lookup4.resolve(ref4, source_pos="noun")
print(f"  resolve() -> {resolved4}")
ok4 = len(resolved4) == 0
print(f"  {'PASS' if ok4 else 'FAIL'}: expected no edge (strict role-POS filter)")

# ---------------------------------------------------------------------
# Test 5: non-role ref unaffected — 'bio' as plain etymon still hits noun
# ---------------------------------------------------------------------
print()
print("=== Test 5: plain ref 'bio' (no role) — old behavior preserved ===")
ref5 = Ref(lang_code="en", word="bio", relation="etymon", role="", raw="bio")
lookup5 = load_lookup([ref5])
resolved5 = lookup5.resolve(ref5, source_pos="noun")
print(f"  resolve() -> {resolved5}")
ok5 = any(r[0] == 11222 for r in resolved5)
print(f"  {'PASS' if ok5 else 'FAIL'}: expected noun 'bio' line 11222 still reachable without role")

print()
print("=== Summary ===")
for name, ok in [("T1 prefix dash+POS", ok1), ("T2 tonos fold", ok2),
                 ("T3 exact preserved", ok3), ("T4 strict drop", ok4),
                 ("T5 no-role unchanged", ok5)]:
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")

conn.close()
