"""Attribute every character in the test PDFs to the font that drew it.

Parses each page's content stream, tracks /Fx .. Tf switches and Tj/TJ text
showing operators, and reports which font rendered which characters.
Run: PYTHONIOENCODING=utf-8 python attic/font_attr.py
"""
import io
import re
from pypdf import PdfReader
from pypdf.generic import ContentStream

FILES = ["Helvetica", "DejaVu_Sans", "Segoе_UI".replace("е", "e"), "Arial", "Amiri"]


def analyze(path):
    reader = PdfReader(path)
    page = reader.pages[0]
    # font resource name -> BaseFont
    res = page["/Resources"]
    fdict = res.get("/Font") or {}
    names = {}
    for key in fdict:
        f = fdict[key].get_object()
        names[str(key)] = str(f.get("/BaseFont", "?"))
    cs = ContentStream(page["/Contents"], reader)
    cur = None
    # font -> set of chars
    attribution = {}
    for operands, op in cs.operations:
        if op == b"Tf":
            cur = str(operands[0])
        elif op in (b"Tj", b"'", b'"'):
            text = operands[-1]
            if isinstance(text, str):
                s = text
            else:
                s = text.decode("latin-1") if isinstance(text, bytes) else str(text)
            attribution.setdefault(cur, []).append(s)
        elif op == b"TJ":
            for item in operands[0]:
                if isinstance(item, str):
                    attribution.setdefault(cur, []).append(item)
                elif isinstance(item, bytes):
                    attribution.setdefault(cur, []).append(item.decode("latin-1"))
    print(f"--- {path}")
    for fname, chunks in attribution.items():
        text = "".join(chunks)
        # show only non-ASCII chars to keep output small
        nonascii = sorted({c for c in text if ord(c) > 126})
        print(f"  {fname} -> {names.get(fname, '?'):35s} nonascii: "
              f"{' '.join(f'U+{ord(c):04X}({c})' for c in nonascii)[:400]}")


for tag in FILES:
    analyze(f"attic/font2_{tag}.pdf")
