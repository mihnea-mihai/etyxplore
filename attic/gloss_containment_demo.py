"""Demo: token-containment gloss scoring on real ambiguous etymology refs.

Samples RELEVANT etymology templates, re-runs the build_edges.py resolution
logic against the live DB (reusing EntryLookup._disambiguate so candidate
filtering is identical to the build), collects refs that remain AMBIGUOUS
(these currently get NO edge), then scores each remaining candidate entry's
glosses against hint glosses using token containment:

    containment(H, G) = |tokens(H) ∩ tokens(G)| / |tokens(H)|

i.e. "how much of the hint's content words does this candidate explain".
Candidate score = max containment over all (hint, candidate gloss) pairs.

Hint sources:
  - the descendant entry's own sense glosses
  - gloss-ish template args (t, gloss, gloss1, gloss2, lit)
  - the inline <id:...> hint (already partially used by the build)

Read-only apart from a session-local TEMP table. Writes a CSV of all scored
ambiguous cases next to this script (throwaway artifact, not committed).
"""

import csv
import json
import random
import re
import time

import psycopg

from build_edges import (
    EntryLookup,
    extract_refs,
    fold_diacritics,
    try_reconstruction_variants,
)

DB_NAME = "etygraph"
SAMPLE_TEMPLATES = 5000
TABLESAMPLE_PCT = 1.0
SEED = 42

TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset("""
    a an the of in on at to for from by with without into over under
    or and but if then than that this these those is are was were be been
    being it its as so such not no nor per via etc
    plural singular alternative form type used using use
""".split())

GLOSS_ARG_KEYS = ("t", "gloss", "gloss1", "gloss2", "lit")


def tokens(text):
    return {t for t in TOKEN_RE.findall(text.lower())
            if len(t) > 1 and t not in STOPWORDS}


def containment(hint_toks, cand_toks):
    if not hint_toks or not cand_toks:
        return 0.0
    return len(hint_toks & cand_toks) / len(hint_toks)


def entry_glosses(senses):
    """Same extraction as build_edges.py's bulk load."""
    glosses = []
    if senses and isinstance(senses, list):
        for sense in senses[:3]:
            if isinstance(sense, dict):
                glosses.extend(sense.get("glosses", []))
    return glosses


def load_candidates(cur, lookup, pairs):
    """One seq scan + hash join, mirroring build_edges.py's bulk load
    (no status filter: IRRELEVANT entries can be etymon targets too)."""
    cur.execute("CREATE TEMP TABLE ref_pairs (lang_code TEXT, word TEXT)")
    with cur.copy("COPY ref_pairs (lang_code, word) FROM STDIN") as copy:
        for lang, word in pairs:
            copy.write_row((lang, word))
    cur.execute("""
        SELECT e.lang_code, e.word, e.line_no, e.pos, e.etymology_number,
               e.json->'senses' AS senses
        FROM entries e
        JOIN ref_pairs r ON r.lang_code = e.lang_code AND r.word = e.word
    """)
    n = 0
    for lang, word, line_no, pos, etym, senses in cur:
        lookup.data.setdefault((lang, word), []).append(
            (line_no, pos, etym, entry_glosses(senses)))
        n += 1
    return n


def resolve_ref(lookup, ref, source_pos):
    """Mirror of EntryLookup.resolve(), but returns (status, candidates)
    where status is 'resolved' | 'ambiguous' | 'unresolved' and candidates
    is the final candidate list for ambiguous refs."""
    def try_matches(matches):
        if len(matches) == 1:
            return ("resolved", matches)
        dis = lookup._disambiguate(matches, ref, source_pos)
        final = dis if dis else matches
        if len(final) == 1:
            return ("resolved", final)
        return ("ambiguous", final)

    for variant in try_reconstruction_variants(ref.word):
        matches = lookup.get(ref.lang_code, variant)
        if matches:
            return try_matches(matches)

    if ref.lang_code in lookup.diacritic_codes:
        folded = fold_diacritics(ref.word)
        if folded != ref.word:
            for variant in try_reconstruction_variants(folded):
                matches = lookup.get(ref.lang_code, variant)
                if matches:
                    return try_matches(matches)
    return ("unresolved", [])


def score_case(case):
    hints = []  # (label, token-set, raw text)
    for g in case["desc_glosses"]:
        tk = tokens(g)
        if tk:
            hints.append(("desc-gloss", tk, g))
    for k in GLOSS_ARG_KEYS:
        v = case["args"].get(k)
        if isinstance(v, str) and v.strip():
            tk = tokens(v)
            if tk:
                hints.append((f"arg:{k}", tk, v))
    if case["ref"].id_hint:
        tk = tokens(case["ref"].id_hint)
        if tk:
            hints.append(("id-hint", tk, case["ref"].id_hint))

    cand_scores = []
    for (line_no, pos, etym, glosses) in case["candidates"]:
        best, best_pair = 0.0, ""
        for label, htk, hraw in hints:
            for g in glosses:
                c = containment(htk, tokens(g))
                if c > best:
                    best = c
                    best_pair = f"{label} {hraw!r} ~ gloss {g!r}"
        cand_scores.append({
            "line_no": line_no, "pos": pos, "etym": etym,
            "glosses": glosses, "score": best, "best_pair": best_pair,
        })
    cand_scores.sort(key=lambda c: -c["score"])
    margin = (cand_scores[0]["score"] - cand_scores[1]["score"]
              if len(cand_scores) > 1 else 1.0)
    return {**case, "hints": hints, "cand_scores": cand_scores,
            "margin": margin}


def main():
    t0 = time.perf_counter()
    random.seed(SEED)
    conn = psycopg.connect(dbname=DB_NAME, user="postgres")
    cur = conn.cursor()

    cur.execute("SELECT code FROM languages WHERE diacritic_stripping = TRUE")
    lookup = EntryLookup(
        diacritic_codes=frozenset(r[0] for r in cur.fetchall()))

    print(f"Sampling RELEVANT templates (TABLESAMPLE {TABLESAMPLE_PCT}%)...",
          flush=True)
    cur.execute(f"""
        SELECT t.line_no, t.name, t.args
        FROM etymology_templates AS t TABLESAMPLE SYSTEM ({TABLESAMPLE_PCT})
        JOIN etymology_template_types tt ON tt.name = t.name
        WHERE tt.status = 'RELEVANT'
    """)
    rows = cur.fetchall()
    random.shuffle(rows)
    rows = rows[:SAMPLE_TEMPLATES]
    print(f"  {len(rows)} templates [{time.perf_counter()-t0:.1f}s]",
          flush=True)

    templates = []
    pairs = set()
    desc_line_nos = set()
    for line_no, name, args in rows:
        if not args or not isinstance(args, dict):
            continue
        refs = [r for r in extract_refs(name, args)
                if r.lang_code and r.word]
        if not refs:
            continue
        templates.append((line_no, name, args, refs))
        desc_line_nos.add(line_no)
        for ref in refs:
            for v in try_reconstruction_variants(ref.word):
                pairs.add((ref.lang_code, v))
            if ref.lang_code in lookup.diacritic_codes:
                f = fold_diacritics(ref.word)
                if f != ref.word:
                    for v in try_reconstruction_variants(f):
                        pairs.add((ref.lang_code, v))
    print(f"  {len(templates)} templates with refs, "
          f"{len(pairs)} unique (lang, word) variants", flush=True)

    print("Loading candidate entries (one seq scan + hash join)...",
          flush=True)
    t1 = time.perf_counter()
    n = load_candidates(cur, lookup, pairs)
    print(f"  loaded {n} candidate entries "
          f"[{time.perf_counter()-t1:.1f}s]", flush=True)

    cur.execute("""
        SELECT line_no, word, lang_code, pos, json->'senses' AS senses
        FROM entries WHERE line_no = ANY(%s)
    """, (list(desc_line_nos),))
    desc = {line_no: (word, lang, pos, entry_glosses(senses))
            for line_no, word, lang, pos, senses in cur}

    stats = {"resolved": 0, "ambiguous": 0, "unresolved": 0}
    cases = []
    for line_no, name, args, refs in templates:
        d = desc.get(line_no)
        source_pos = d[2] if d else ""
        for ref in refs:
            status, cands = resolve_ref(lookup, ref, source_pos or "")
            stats[status] += 1
            if status == "ambiguous":
                cases.append({
                    "desc_line_no": line_no,
                    "desc_word": d[0] if d else "",
                    "desc_lang": d[1] if d else "",
                    "desc_pos": d[2] if d else "",
                    "desc_glosses": d[3] if d else [],
                    "template": name,
                    "args": args,
                    "ref": ref,
                    "candidates": cands,
                })
    print(f"Ref resolution: {stats} "
          f"[{time.perf_counter()-t0:.1f}s total]", flush=True)

    scored = [score_case(c) for c in cases]

    n_hints = sum(1 for s in scored if s["hints"])
    n_unique = sum(
        1 for s in scored
        if s["cand_scores"][0]["score"] > 0
        and (len(s["cand_scores"]) == 1
             or s["cand_scores"][0]["score"] > s["cand_scores"][1]["score"]))
    n_confident = sum(1 for s in scored
                      if s["margin"] >= 0.3 and s["cand_scores"][0]["score"] >= 0.5)
    print(f"\n=== Token containment on {len(scored)} ambiguous cases ===")
    print(f"  with any hint tokens:        {n_hints}")
    print(f"  unique argmax (score > 0):   {n_unique}")
    print(f"  confident (score>=0.5, margin>=0.3): {n_confident}")

    # Show best and worst examples
    with_hints = [s for s in scored if s["hints"]]
    by_margin = sorted(with_hints, key=lambda s: -s["margin"])
    examples = by_margin[:6] + by_margin[-3:]
    for i, s in enumerate(examples, 1):
        ref = s["ref"]
        print(f"\n--- Case {i}: '{s['desc_word']}' ({s['desc_lang']}/"
              f"{s['desc_pos']}) via '{s['template']}' "
              f"-> {ref.lang_code}:{ref.word}  [margin {s['margin']:.2f}]")
        for label, _, raw in s["hints"]:
            print(f"    hint {label}: {raw}")
        for c in s["cand_scores"]:
            print(f"    [{c['score']:.2f}] line {c['line_no']} "
                  f"{c['pos']} etym={c['etym']}")
            for g in c["glosses"][:2]:
                print(f"           gloss: {g}")
            if c["best_pair"]:
                print(f"           best: {c['best_pair']}")

    # CSV of all scored cases
    csv_path = "gloss_containment_demo_output.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["desc_line_no", "desc_word", "desc_lang", "desc_pos",
                    "template", "ref_lang", "ref_word", "n_hints",
                    "n_candidates", "top_line_no", "top_score",
                    "second_score", "margin", "candidates_json",
                    "hints_json"])
        for s in scored:
            cs = s["cand_scores"]
            w.writerow([
                s["desc_line_no"], s["desc_word"], s["desc_lang"],
                s["desc_pos"], s["template"], s["ref"].lang_code,
                s["ref"].word, len(s["hints"]), len(cs),
                cs[0]["line_no"], f"{cs[0]['score']:.3f}",
                f"{cs[1]['score']:.3f}" if len(cs) > 1 else "",
                f"{s['margin']:.3f}",
                json.dumps([{ "line_no": c["line_no"], "pos": c["pos"],
                              "etym": c["etym"], "score": round(c["score"], 3),
                              "glosses": c["glosses"]}
                             for c in cs], ensure_ascii=False),
                json.dumps([[label, raw] for label, _, raw in s["hints"]],
                           ensure_ascii=False),
            ])
    print(f"\nWrote {csv_path} ({len(scored)} rows)")
    print(f"Total time: {time.perf_counter()-t0:.1f}s")

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
