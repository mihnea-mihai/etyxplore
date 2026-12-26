"""True render-coverage test: render the full non-ASCII char inventory
(attic/char_inventory.txt) through candidate graphviz font stacks, then use
pymupdf rawdict to find chars drawn under Type3 fonts (= pango hex-box tofu;
cairo emits Type3 charprocs for glyphs no real font provided).

Run: PYTHONIOENCODING=utf-8 python attic/char_coverage.py
"""
import subprocess
import unicodedata
from collections import Counter
import pymupdf

DOT = r'C:\Program Files\Graphviz\bin\dot.exe'

chars = []
with open("attic/char_inventory.txt", encoding="utf-8") as f:
    for line in f:
        if line.startswith("U+"):
            chars.append(chr(int(line[2:6], 16)))
chars = [c for c in chars if c.isprintable()]
print(f"testing {len(chars)} non-ASCII printable chars")

STACKS = {
    "A_segoe_dejavu": "Segoe UI, DejaVu Sans, sans-serif",
    "B_dejavu_segoe": "DejaVu Sans, Segoe UI, sans-serif",
    "C_segoe_noto_dejavu": "Segoe UI, Noto Sans, DejaVu Sans, sans-serif",
    "D_helvetica_baseline": "Helvetica",
}

CHUNK = 60


def render(fontname, tag):
    nodes = []
    for i in range(0, len(chars), CHUNK):
        label = " ".join(chars[i:i + CHUNK])
        nodes.append(f'  n{i} [label="{label}"];')
    src = (
        "digraph t {\n"
        '  bgcolor="#2b2b2b";\n'
        f'  node [shape=box, fontname="{fontname}", fontsize=11, '
        'fontcolor="#ffffff"];\n'
        + "\n".join(nodes) + "\n}"
    )
    proc = subprocess.run([DOT, "-Tpdf"], input=src.encode("utf-8"),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        print(tag, "RENDER FAILED", proc.stderr.decode("utf-8", "replace")[:300])
        return None
    path = f"attic/cov_{tag}.pdf"
    with open(path, "wb") as f:
        f.write(proc.stdout)
    return path


def tofu_chars(path):
    """Chars drawn under a Type3 font = hex-box tofu."""
    doc = pymupdf.open(path)
    tofu = set()
    for page in doc:
        for block in page.get_text("rawdict")["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    if span["font"].startswith("Type3"):
                        for c in span["chars"]:
                            tofu.add(c["c"])
    return tofu


results = {}
for tag, stack in STACKS.items():
    path = render(stack, tag)
    if path is None:
        continue
    tofu = tofu_chars(path)
    results[tag] = tofu
    print(f"{tag:24s} tofu {len(tofu):5d}/{len(chars)}  "
          f"({100 * (len(chars) - len(tofu)) / len(chars):.2f}% render ok)")

best = min(results, key=lambda t: len(results[t]))
tofu = results[best]
print(f"\nbest stack: {best} = {STACKS[best]!r}")


def script_of(c):
    name = unicodedata.name(c, "?")
    return name.split(" ")[0] if name != "?" else "?"


blocks = Counter(script_of(c) for c in tofu)
print("tofu chars by script (top 25):")
for b, n in blocks.most_common(25):
    print(f"  {b:20s} {n}")
with open("attic/cov_missing.txt", "w", encoding="utf-8") as f:
    for c in sorted(tofu, key=ord):
        f.write(f"U+{ord(c):04X} {c} {unicodedata.name(c, '?')}\n")
print(f"full tofu list -> attic/cov_missing.txt ({len(tofu)} chars)")
