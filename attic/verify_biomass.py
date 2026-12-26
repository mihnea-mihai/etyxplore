"""End-to-end verification of the GRAPHVIZ_FONT fix on the real 'biomass'
graph, replicating app.py's exact pipeline: fetch_graph -> build_dot ->
render_pdf -> set_pdf_title.

Renders the SAME dot source twice: once with the new font stack (after) and
once with the stack string replaced by the old "Helvetica" (before), then
reports Type3 (hex-box tofu) chars in each and rasterizes both to PNG.

Run: PYTHONIOENCODING=utf-8 python attic/verify_biomass.py
"""
import io
import os
import sys
import psycopg
import pymupdf
from psycopg.rows import dict_row

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import graph as etymgraph

DSN = os.environ.get("ETYGRAPH_DSN", "dbname=etygraph user=postgres")
LANGS = ["ro"]

conn = psycopg.connect(DSN, row_factory=dict_row)
with conn.cursor() as cur:
    cur.execute(
        "SELECT line_no, pos, etymology_number FROM entries "
        "WHERE word = 'biomass' AND lang_code = 'en' AND status = 'RELEVANT' "
        "ORDER BY line_no"
    )
    rows = cur.fetchall()
print("biomass candidates:", rows)
row = next((r for r in rows if r["pos"] == "noun"), rows[0])
line_no = row["line_no"]
print(f"using line_no={line_no} pos={row['pos']}")

nodes, edges, stats = etymgraph.fetch_graph(conn, line_no, LANGS)
trigger = next(n for n in nodes if n["role"] == "trigger")
print(f"graph: {len(nodes)} nodes, {len(edges)} edges")
dot_src = etymgraph.build_dot(nodes, edges, trigger, LANGS, stats)

new_stack = etymgraph.GRAPHVIZ_FONT
assert new_stack in dot_src, "new font stack not found in dot source!"
old_dot = dot_src.replace(new_stack, "Helvetica")
assert "Helvetica" in old_dot


def tofu_chars(pdf_bytes):
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    tofu = set()
    for page in doc:
        for block in page.get_text("rawdict")["blocks"]:
            for ln in block.get("lines", []):
                for span in ln["spans"]:
                    if span["font"].startswith("Type3"):
                        for c in span["chars"]:
                            tofu.add(c["c"])
    return tofu, doc


for tag, src in [("before", old_dot), ("after", dot_src)]:
    pdf = etymgraph.render_pdf(src)
    title = etymgraph.graph_title(trigger["word"], trigger["lang_code"], LANGS)
    pdf = etymgraph.set_pdf_title(pdf, title)
    with open(f"attic/biomass_{tag}.pdf", "wb") as f:
        f.write(pdf)
    tofu, doc = tofu_chars(pdf)
    print(f"{tag}: {len(pdf)} bytes, tofu chars ({len(tofu)}): "
          f"{' '.join(sorted(tofu, key=ord))}")
    for i, page in enumerate(doc):
        page.get_pixmap(dpi=110).save(f"attic/biomass_{tag}_p{i}.png")
    print(f"  rasterized {len(doc)} page(s)")

# show the PIE reconstruction node labels for a spot check
print("\nreconstruction nodes in graph:")
for n in nodes:
    if etymgraph._is_reconstruction(n):
        print(f"  {n['word']!r} ({n['lang_code']}) role={n['role']}")
