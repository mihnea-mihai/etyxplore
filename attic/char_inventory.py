"""Inventory of distinct characters in RELEVANT entries' words (the lemmas
that can appear as node labels in generated graphs), then check which
candidate fonts cover them.

Streams the word column with a server-side cursor (never loads the dump into
memory/context). Writes the full inventory to attic/char_inventory.txt.

Run: PYTHONIOENCODING=utf-8 python attic/char_inventory.py
"""
import os
import psycopg
import pymupdf

DSN = os.environ.get("ETYGRAPH_DSN", "dbname=etygraph user=postgres")

chars = set()
n = 0
with psycopg.connect(DSN) as conn:
    with conn.cursor(name="word_scan") as cur:
        cur.itersize = 50000
        cur.execute(
            "SELECT word FROM entries "
            "WHERE status = 'RELEVANT' AND word IS NOT NULL"
        )
        for (word,) in cur:
            n += 1
            chars.update(word)

print(f"scanned {n} RELEVANT words, {len(chars)} distinct chars")
nonascii = sorted(c for c in chars if ord(c) > 126)
print(f"non-ASCII distinct: {len(nonascii)}")

with open("attic/char_inventory.txt", "w", encoding="utf-8") as f:
    f.write(f"RELEVANT words scanned: {n}\n")
    f.write(f"distinct chars total: {len(chars)}\n")
    f.write("non-ASCII chars (codepoint, char):\n")
    for c in nonascii:
        f.write(f"U+{ord(c):04X} {c}\n")

# Coverage check with pymupdf against candidate fonts
FONT_DIR = r"C:\Windows\Fonts"
CANDIDATES = {
    "Segoe UI": "segoeui.ttf",
    "Segoe UI Bold": "segoeuib.ttf",
    "Tahoma": "tahoma.ttf",
    "DejaVu Sans": "DejaVuSans.ttf",
    "DejaVu Sans Bold": "DejaVuSans-Bold.ttf",
    "Arial": "arial.ttf",
    "Noto Sans": "NotoSans-Regular.ttf",
    "Noto Sans Arabic": "NotoSansArabic-Regular.ttf",
    "Amiri": "Amiri-Regular.ttf",
}
print("\ncoverage of non-ASCII inventory chars:")
for name, fname in CANDIDATES.items():
    path = os.path.join(FONT_DIR, fname)
    if not os.path.exists(path):
        print(f"  {name:20s} MISSING FILE {fname}")
        continue
    font = pymupdf.Font(fontfile=path)
    missing = [c for c in nonascii if font.has_glyph(ord(c)) == 0]
    print(f"  {name:20s} covers {len(nonascii) - len(missing)}/{len(nonascii)}"
          f"  missing: {' '.join(f'U+{ord(c):04X}' for c in missing[:40])}"
          f"{' ...' if len(missing) > 40 else ''}")
