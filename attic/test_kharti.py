import json, psycopg
from build_edges import extract_refs, EntryLookup, PARENT_CODE, parent_chain

conn = psycopg.connect(dbname="etygraph", user="postgres")
row = conn.execute(
    "SELECT json->'etymology_templates' FROM entries WHERE line_no = 1284302"
).fetchone()
templates = row[0]

print("=== ro hârtie templates ===")
for t in templates:
    print(json.dumps(t, ensure_ascii=False))

print("\n=== extract_refs per template ===")
for t in templates:
    refs = extract_refs(t["name"], t["args"])
    print(f"--- {t['name']}: {len(refs)} refs")
    for r in refs:
        print(f"    lang={r.lang_code!r} word={r.word!r} rel={r.relation!r} raw={r.raw!r}")

print("\n=== parent chains ===")
for code in ("gkm", "grc-koi", "cu", "el"):
    print(f"  {code}: {parent_chain(code)}")

print("\n=== resolution test (lookup built from DB) ===")
lookup = EntryLookup()
for line_no, lang, word, pos, etym_num, glosses in conn.execute(
    "SELECT line_no, json->>'lang_code', json->>'word', json->>'pos', "
    "json->>'etymology_number', json->'senses' FROM entries"
):
    g = []
    if isinstance(glosses, list):
        for s in glosses[:3]:
            if isinstance(s, dict) and isinstance(s.get("glosses"), list):
                g.extend(s["glosses"])
    lookup.add(lang, word, line_no, pos or "", etym_num or "", g)

for lang, word in (("gkm", "χαρτί"), ("grc-koi", "χαρτίον"), ("cu", "харътиꙗ"),
                   ("el", "χαρτί"), ("grc", "χάρτης")):
    from build_edges import Ref
    ref = Ref(lang_code=lang, word=word, relation="bor", pos_hint="", id_hint="",
              etym_hint="", raw="")
    resolved = lookup.resolve(ref, "noun")
    print(f"  {lang}:{word} -> {resolved}")
