"""One-off verification (Dec 26): real graph PDF from the live DB must carry
clickable Wiktionary link annotations that resolve (HTTP 200) on live
Wiktionary. Parked in attic/ after use."""
import io
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg
from psycopg.rows import dict_row

import graph as etymgraph

DSN = "dbname=etygraph user=postgres"


def uris_of(pdf):
    from pypdf import PdfReader
    uris = []
    for page in PdfReader(io.BytesIO(pdf)).pages:
        for annot in page.get("/Annots", []):
            action = annot.get_object().get("/A")
            if action and action.get("/URI"):
                uris.append(str(action["/URI"]))
    return uris


def check(url):
    req = urllib.request.Request(url, method="HEAD",
                                 headers={"User-Agent": "etyxplore-link-check/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return f"ERR {e}"


def main():
    word = sys.argv[1] if len(sys.argv) > 1 else "mass"
    lang = sys.argv[2] if len(sys.argv) > 2 else "en"
    conn = psycopg.connect(DSN, row_factory=dict_row)
    with conn.cursor() as cur:
        cur.execute(
            "SELECT line_no FROM entries WHERE word = %s AND lang_code = %s "
            "AND status = 'RELEVANT' ORDER BY line_no LIMIT 1",
            (word, lang))
        row = cur.fetchone()
    if not row:
        print(f"no RELEVANT entry for {word}/{lang}")
        return 1
    line_no = row["line_no"]
    nodes, edges, stats = etymgraph.fetch_graph(conn, line_no, [lang, "fr", "de", "la"])
    trigger = next(n for n in nodes if n["role"] == "trigger")
    dot = etymgraph.build_dot(nodes, edges, trigger, [lang, "fr", "de", "la"], stats)
    pdf = etymgraph.render_pdf(dot)
    pdf = etymgraph.set_pdf_title(pdf, etymgraph.graph_title(word, lang, [lang]))
    uris = uris_of(pdf)
    print(f"{word}/{lang} line={line_no}: nodes={stats['nodes']} "
          f"pdf_bytes={len(pdf)} link_annotations={len(uris)} "
          f"unique={len(set(uris))}")
    # every rendered node with a word should have exactly one link
    import re
    node_lines = [l for l in dot.splitlines() if l.strip().startswith("n") and "URL=" in l]
    print(f"dot nodes with URL: {len(node_lines)}")
    # spot-check: trigger, a reconstruction, a non-ASCII word, + 5 random
    sample = []
    for n in nodes:
        u = etymgraph.wiktionary_url(n)
        if not u:
            continue
        if n["role"] == "trigger" or etymgraph._is_reconstruction(n) or any(
                ord(c) > 127 for c in (n["word"] or "")):
            sample.append((n["word"], n["lang_code"], u))
    seen = set()
    for w, lc, u in sample:
        if u in seen:
            continue
        seen.add(u)
        if len(seen) > 8:
            break
        print(f"  [{check(u)}] {w} ({lc}) -> {u}")
    for u in list(set(uris))[:5]:
        if u not in seen:
            print(f"  [{check(u)}] (graph) -> {u}")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
