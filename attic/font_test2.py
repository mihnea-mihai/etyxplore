"""Test v2: render to PDF (the app's actual format) with various fontnames,
list embedded fonts via pypdf, and render large PNGs for visual inspection.

Key questions:
1. Does -Tpdf use pango (fallback + shaping) or the old GD renderer?
2. Which fontname makes subscript digits (U+2080-2089) render?
3. Does Arabic shape/fall back correctly?

Run: PYTHONIOENCODING=utf-8 python attic/font_test2.py
"""
import subprocess
import io
from pypdf import PdfReader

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


def embedded_fonts(pdf_bytes):
    reader = PdfReader(io.BytesIO(pdf_bytes))
    fonts = set()
    for page in reader.pages:
        res = page.get("/Resources") or {}
        fdict = res.get("/Font") or {}
        for key in fdict:
            f = fdict[key].get_object()
            base = f.get("/BaseFont", "?")
            fonts.add(str(base))
    return sorted(fonts)


for font in ["Helvetica", "DejaVu Sans", "Segoe UI", "Arial", "Amiri"]:
    src = TEMPLATE.format(font=font, label=LABEL)
    tag = font.replace(" ", "_")
    # PDF (what the app serves)
    proc = subprocess.run([DOT, "-Tpdf"], input=src.encode("utf-8"),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode == 0:
        with open(f"attic/font2_{tag}.pdf", "wb") as f:
            f.write(proc.stdout)
        print(f"== {font}: PDF ok, embedded fonts: {embedded_fonts(proc.stdout)}")
    else:
        print(f"== {font}: PDF FAILED rc={proc.returncode}",
              proc.stderr.decode("utf-8", "replace")[:200])
    # PNG for visual check
    proc = subprocess.run([DOT, "-Tpng", "-o", f"attic/font2_{tag}.png"],
                          input=src.encode("utf-8"),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        print(f"   PNG failed:", proc.stderr.decode("utf-8", "replace")[:200])
