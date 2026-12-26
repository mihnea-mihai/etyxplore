"""Test v3: does graphviz/pango honor comma-separated font family lists in
fontname? Render the problem label with several fontname values to PDF,
rasterize with pymupdf for visual inspection.

Run: PYTHONIOENCODING=utf-8 python attic/font_test3.py
"""
import subprocess
import pymupdf

DOT = r'C:\Program Files\Graphviz\bin\dot.exe'

LABEL = (
    '<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0">'
    '<TR><TD ALIGN="CENTER"><FONT POINT-SIZE="20">PIE root</FONT></TD></TR>'
    '<TR><TD ALIGN="CENTER"><FONT POINT-SIZE="28"><B>gʷeyh₃ gʷih₃wós h₁ h₂ h₄</B></FONT></TD></TR>'
    '<TR><TD ALIGN="CENTER"><FONT POINT-SIZE="28"><B>*ḱwṓ *h₂éws- ə ʰ</B></FONT></TD></TR>'
    '<TR><TD ALIGN="CENTER"><FONT POINT-SIZE="20"><I>ζῷον βίος viață Qanṭar قنطار</I></FONT></TD></TR>'
    '</TABLE>'
)

TEMPLATE = """digraph t {{
    bgcolor="#2b2b2b";
    node [shape=box, style="filled,rounded", fontname="{font}", fontsize=11,
          fontcolor="#ffffff", fillcolor="#3a3a3a", color="#666666"];
    n [label=<{label}>];
}}"""

CASES = {
    "list_segoe_first": "Segoe UI, DejaVu Sans, sans-serif",
    "list_dejavu_first": "DejaVu Sans, Segoe UI, sans-serif",
    "list_missing_first": "NoSuchFont XYZ, DejaVu Sans, sans-serif",
}

for tag, font in CASES.items():
    src = TEMPLATE.format(font=font, label=LABEL)
    proc = subprocess.run([DOT, "-Tpdf"], input=src.encode("utf-8"),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        print(tag, "FAILED", proc.stderr.decode("utf-8", "replace")[:200])
        continue
    path = f"attic/font3_{tag}.pdf"
    with open(path, "wb") as f:
        f.write(proc.stdout)
    doc = pymupdf.open(path)
    doc[0].get_pixmap(dpi=150).save(f"attic/font3_{tag}.png")
    fonts = sorted({str(f[3]) for f in doc[0].get_fonts()})
    print(tag, "ok; fonts:", fonts)
