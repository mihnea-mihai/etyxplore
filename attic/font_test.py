"""Diagnose/verify PDF font coverage for PIE characters (subscript digits etc.).

Renders the same DOT source with fontname="Helvetica" (current default in
graph.py build_dot) and fontname="DejaVu Sans" to PNG for visual comparison.
Run: PYTHONIOENCODING=utf-8 python attic/font_test.py
"""
import subprocess
import os

DOT = r'C:\Program Files\Graphviz\bin\dot.exe'

# Representative characters from the biomass graph + common PIE notation:
# subscript laryngeals h1-h4, superscript w, schwa, palatal k, Greek polytonic,
# Romanian diacritics, Arabic (seen in other graphs).
LABEL = (
    '<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0">'
    '<TR><TD ALIGN="CENTER"><FONT POINT-SIZE="11">Proto-Indo-European · root</FONT></TD></TR>'
    '<TR><TD ALIGN="CENTER"><FONT POINT-SIZE="16"><B>gʷeyh₂₀₈₃ h₁ h₂ h₃ h₄</B></FONT></TD></TR>'
    '<TR><TD ALIGN="CENTER"><FONT POINT-SIZE="16"><B>gʷih₃wós *ḱwṓ *h₂éws- ə ʰ ʷ</B></FONT></TD></TR>'
    '<TR><TD ALIGN="CENTER"><FONT POINT-SIZE="9"><I>ζῷον βίος viață Qanṭar قنطار</I></FONT></TD></TR>'
    '</TABLE>'
)

TEMPLATE = """digraph t {{
    bgcolor="#2b2b2b";
    node [shape=box, style="filled,rounded", fontname="{font}", fontsize=11,
          fontcolor="#ffffff", fillcolor="#3a3a3a", color="#666666"];
    n [label=<{label}>];
}}"""

for font, out in [("Helvetica", "attic/font_helvetica.png"),
                  ("DejaVu Sans", "attic/font_dejavu.png")]:
    src = TEMPLATE.format(font=font, label=LABEL)
    proc = subprocess.run([DOT, "-Tpng", "-o", out],
                          input=src.encode("utf-8"),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    print(font, "->", out, "rc=", proc.returncode,
          proc.stderr.decode("utf-8", "replace")[:300])
