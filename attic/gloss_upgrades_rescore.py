"""Paired evaluation of cheap upgrades to token-containment gloss scoring.

Re-scores the EXACT ambiguous cases captured in gloss_containment_demo_output.csv
(no re-sampling, so before/after is perfectly paired) with a ladder of methods:

  M0 baseline : raw tokens + original stoplist, unweighted |H∩G|/|H|
  M1          : + light suffix stemming (dependency-free Porter-lite)
  M2          : stem + NO stoplist + IDF + aggressive boilerplate filter
                (rejected: function-word noise inflates unique argmax)
  M3          : stem + MINIMAL stoplist, unweighted
  M4          : stem + MINIMAL stoplist + IDF
  M5          : stem + MINIMAL stoplist + IDF + aggressive bp filter
                (rejected: aggressive filter flags affix-formation glosses)
  M6          : stem + MINIMAL stoplist + refined (start-anchored) bp filter
  M7          : stem + MINIMAL stoplist + IDF + refined bp filter

MINIMAL stoplist = pure function words only; meaningful words like "not"
stay in (the original stoplist deleted "not", decisive for negative prefixes).
IDF estimated from a TABLESAMPLE of entries' glosses (REPEATABLE).
Weighted containment = sum idf(shared) / sum idf(hint).

Boilerplate filters exclude "form of" candidate glosses from scoring:
  aggressive: any form keyword before the first "of" (false-positives on
              'Forms the ... present tense of verbs')
  refined:    the head before the first "of" must START with a form keyword
              ('plural of X', 'third-person ... of X' flagged;
              'Used to form present participles of verbs' NOT flagged)

Prints paired metrics + examples (candidates paired by line_no across
methods); writes gloss_upgrades_rescore_output.csv.
"""

import csv
import json
import math
import re
import time

import psycopg

from gloss_containment_demo import (
    DB_NAME,
    TOKEN_RE,
    STOPWORDS,
    entry_glosses,
    tokens as baseline_tokens,
    containment as baseline_containment,
)

BASELINE_CSV = "gloss_containment_demo_output.csv"
OUT_CSV = "gloss_upgrades_rescore_output.csv"
IDF_SAMPLE_PCT = 0.5
IDF_REPEATABLE = 42
IDF_MAX_ROWS = 60_000

# Pure function words only — "not"/"no"/"nor" and content-ish words
# (form, use, plural...) deliberately NOT stoplisted; IDF downweights them.
STOPWORDS_MIN = frozenset("""
    a an the of in on at to for from by with without into over under
    or and but if then than that this these those is are was were be been
    being it its as so such per via etc
""".split())

# ---------------------------------------------------------------------------
# Light stemmer (Porter-lite, dependency-free; nltk not installed)
# ---------------------------------------------------------------------------

STEM_RULES = [
    ("ization", "ize"), ("isation", "ise"), ("ational", "ate"),
    ("iveness", "ive"), ("fulness", "ful"), ("ousness", "ous"),
    ("ability", "able"), ("ically", "ic"), ("ally", "al"),
    ("ment", ""), ("ness", ""), ("ity", ""),
    ("ies", "y"), ("ied", "y"),
    ("ing", ""), ("est", ""), ("ed", ""), ("es", ""),
    ("ly", ""), ("er", ""), ("s", ""),
]


def stem(w):
    for suf, rep in STEM_RULES:
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)] + rep
    return w


def m1_tokens(text):
    return {stem(t) for t in TOKEN_RE.findall(text.lower())
            if len(t) > 1 and t not in STOPWORDS}


def full_tokens(text):
    return {stem(t) for t in TOKEN_RE.findall(text.lower()) if len(t) > 1}


def min_tokens(text):
    return {stem(t) for t in TOKEN_RE.findall(text.lower())
            if len(t) > 1 and t not in STOPWORDS_MIN}


# ---------------------------------------------------------------------------
# Boilerplate ("form of") gloss detection — candidate glosses only
# ---------------------------------------------------------------------------

FORM_HEAD_RE = re.compile(
    r"\b(plural|singular|dual|comparative|superlative|abbreviation|acronym|"
    r"clipping|alternative|alternate|obsolete|misspelling|diminutive|"
    r"augmentative|frequentative|inflection|inflected|indicative|subjunctive|"
    r"imperative|participle|gerund|supine|nominative|genitive|dative|"
    r"accusative|vocative|instrumental|locative|first[- ]person|"
    r"second[- ]person|third[- ]person|present|past|future|perfect)\b",
    re.IGNORECASE)


def is_boilerplate_aggressive(gloss):
    """Any form keyword anywhere before the first 'of'. False-positives on
    affix-formation glosses ('Forms the ... present tense of verbs')."""
    g = gloss.lower()
    m = re.search(r"\bof\b", g)
    if not m:
        return False
    return bool(FORM_HEAD_RE.search(g[:m.start()]))


FORM_START_WORDS = frozenset("""
    plural singular dual comparative superlative masculine feminine neuter
    abbreviation acronym clipping alternative alternate obsolete misspelling
    diminutive augmentative frequentative inflection inflected indicative
    subjunctive imperative participle gerund supine nominative genitive dative
    accusative vocative instrumental locative present past future perfect
    first second third verbal ellipsis
""".split())


def is_boilerplate(gloss):
    """Refined, start-anchored: the head before the first 'of' must BEGIN
    with a form keyword (leading articles stripped). 'plural of X' and
    'third-person singular present indicative of X' are flagged;
    'Used to form present participles of verbs' is NOT."""
    g = gloss.lower()
    m = re.search(r"\bof\b", g)
    if not m:
        return False
    head_tokens = TOKEN_RE.findall(g[:m.start()])
    while head_tokens and head_tokens[0] in ("the", "a", "an"):
        head_tokens.pop(0)
    return bool(head_tokens) and head_tokens[0] in FORM_START_WORDS


# ---------------------------------------------------------------------------
# IDF corpus
# ---------------------------------------------------------------------------

def build_idf(cur):
    cur.execute(f"""
        SELECT json->'senses' AS senses FROM entries
        TABLESAMPLE SYSTEM ({IDF_SAMPLE_PCT}) REPEATABLE ({IDF_REPEATABLE})
    """)
    df = {}
    n_glosses = 0
    n_rows = 0
    done = False
    while not done:
        rows = cur.fetchmany(10_000)
        if not rows:
            break
        for (senses,) in rows:
            n_rows += 1
            if n_rows > IDF_MAX_ROWS:
                done = True
                break
            for g in entry_glosses(senses):
                n_glosses += 1
                for t in full_tokens(g):
                    df[t] = df.get(t, 0) + 1
    max_idf = math.log(n_glosses + 1) + 1
    idf = {t: math.log((n_glosses + 1) / (c + 1)) + 1 for t, c in df.items()}
    return idf, max_idf, n_glosses, n_rows


def weighted_containment(h, c, idf, max_idf):
    if not h or not c:
        return 0.0
    denom = sum(idf.get(t, max_idf) for t in h)
    if denom <= 0:
        return 0.0
    return sum(idf.get(t, max_idf) for t in h & c) / denom


# ---------------------------------------------------------------------------
# Case loading + scoring
# ---------------------------------------------------------------------------

def load_cases():
    cases = []
    with open(BASELINE_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cases.append({
                "desc_line_no": row["desc_line_no"],
                "desc_word": row["desc_word"],
                "desc_lang": row["desc_lang"],
                "desc_pos": row["desc_pos"],
                "template": row["template"],
                "ref_lang": row["ref_lang"],
                "ref_word": row["ref_word"],
                "hints": json.loads(row["hints_json"]),       # [[label, raw]]
                "candidates": json.loads(row["candidates_json"]),
            })
    return cases


def score_case(case, tok_fn, score_fn, filter_fn, bp_stats):
    hint_sets = []
    for label, raw in case["hints"]:
        tk = tok_fn(raw)
        if tk:
            hint_sets.append((label, raw, tk))
    out = []
    for c in case["candidates"]:
        best = 0.0
        had_glosses = bool(c["glosses"])
        all_skipped = had_glosses
        for g in c["glosses"]:
            if filter_fn and filter_fn(g):
                bp_stats["glosses_skipped"] += 1
                continue
            ct = tok_fn(g)
            if not ct:
                continue
            all_skipped = False
            for label, raw, ht in hint_sets:
                s = score_fn(ht, ct)
                if s > best:
                    best = s
        if filter_fn and all_skipped:
            bp_stats["candidates_fully_skipped"] += 1
        out.append({**c, "score": best})
    out.sort(key=lambda c: -c["score"])  # stable: ties keep CSV order
    margin = (out[0]["score"] - out[1]["score"]) if len(out) > 1 else 1.0
    return out, margin


def trunc(s, n=95):
    s = str(s)
    return s if len(s) <= n else s[: n - 1] + "…"


def main():
    t0 = time.perf_counter()
    cases = load_cases()
    print(f"Loaded {len(cases)} ambiguous cases from {BASELINE_CSV}")

    conn = psycopg.connect(dbname=DB_NAME, user="postgres")
    cur = conn.cursor()
    print("Building IDF corpus (entries TABLESAMPLE)...", flush=True)
    idf, max_idf, n_glosses, n_rows = build_idf(cur)
    cur.close()
    conn.close()
    print(f"  {n_rows:,} entries, {n_glosses:,} glosses, vocab {len(idf):,} "
          f"[{time.perf_counter()-t0:.1f}s]", flush=True)

    weighted = lambda h, c: weighted_containment(h, c, idf, max_idf)
    unweighted = lambda h, c: baseline_containment(h, c)
    methods = {
        "M0": (baseline_tokens, unweighted, None),
        "M1": (m1_tokens, unweighted, None),
        "M2": (full_tokens, weighted, is_boilerplate_aggressive),
        "M3": (min_tokens, unweighted, None),
        "M4": (min_tokens, weighted, None),
        "M5": (min_tokens, weighted, is_boilerplate_aggressive),
        "M6": (min_tokens, unweighted, is_boilerplate),
        "M7": (min_tokens, weighted, is_boilerplate),
    }
    LABELS = {
        "M0": "M0 baseline (raw+stoplist)",
        "M1": "M1 +stemming",
        "M2": "M2 stem+IDF+NOstoplist+bpAgg",
        "M3": "M3 stem+MINstoplist",
        "M4": "M4 stem+MINstoplist+IDF",
        "M5": "M5 stem+MINstoplist+IDF+bpAgg",
        "M6": "M6 stem+MINstoplist+bpRefined",
        "M7": "M7 stem+MINstoplist+IDF+bpRefined",
    }

    bp_stats = {m: {"glosses_skipped": 0, "candidates_fully_skipped": 0}
                for m in methods}
    results = {}
    for name, (tok_fn, score_fn, filter_fn) in methods.items():
        results[name] = [score_case(case, tok_fn, score_fn, filter_fn,
                                    bp_stats[name]) for case in cases]

    # --- sanity: M0 must reproduce the scores stored in the baseline CSV ---
    repro_ok = repro_total = 0
    for case, (cs, _) in zip(cases, results["M0"]):
        for orig, new in zip(case["candidates"], cs):
            repro_total += 1
            if abs(orig["score"] - new["score"]) <= 0.002:
                repro_ok += 1
    print(f"\nM0 reproduction vs baseline CSV: {repro_ok}/{repro_total} "
          f"candidate scores match (±0.002)")

    # --- paired metrics ---
    def is_unique(cs):
        return (cs[0]["score"] > 0
                and (len(cs) == 1 or cs[0]["score"] > cs[1]["score"]))

    print(f"\n=== Paired metrics over {len(cases)} identical cases ===")
    print(f"{'method':<36}{'uniq':>6}{'conf':>6}{'zero':>6}{'medTop':>8}")
    for name in methods:
        rs = results[name]
        uniq_scores = sorted(cs[0]["score"] for cs, _ in rs if is_unique(cs))
        unique = len(uniq_scores)
        confident = sum(1 for cs, m in rs
                        if cs[0]["score"] >= 0.5 and m >= 0.3)
        allzero = sum(1 for cs, _ in rs if cs[0]["score"] == 0)
        med = uniq_scores[unique // 2] if unique else 0.0
        print(f"{LABELS[name]:<36}{unique:>6}{confident:>6}{allzero:>6}"
              f"{med:>8.3f}")
    for name in ("M2", "M5", "M6", "M7"):
        st = bp_stats[name]
        print(f"{name} bp filter: {st['glosses_skipped']} glosses skipped, "
              f"{st['candidates_fully_skipped']} candidates fully skipped")

    # --- pick changes (score-separated vs tie-break) ---
    def top(cs):
        return cs[0]["line_no"]

    print()
    for a, b in (("M0", "M1"), ("M0", "M3"), ("M0", "M6"), ("M0", "M7"),
                 ("M3", "M6"), ("M6", "M7")):
        genuine = tiebreak = 0
        for (ca, _), (cb, mb) in zip(results[a], results[b]):
            if top(ca) != top(cb):
                if mb > 0:
                    genuine += 1
                else:
                    tiebreak += 1
        print(f"pick changes {a}->{b}: {genuine + tiebreak}/{len(cases)} "
              f"(score-separated: {genuine}, tie-breaks: {tiebreak})")

    for b in ("M3", "M6", "M7"):
        kept = total = 0
        for (ca, _), (cb, _) in zip(results["M0"], results[b]):
            if is_unique(ca):
                total += 1
                if top(ca) == top(cb):
                    kept += 1
        print(f"M0 unique picks kept by {b}: {kept}/{total}")

    # --- examples (candidates paired by line_no across methods) ---
    def show(i, b_name, tag):
        case = cases[i]
        ca = results["M0"][i][0]
        cb = results[b_name][i][0]
        map_b = {c["line_no"]: c for c in cb}
        print(f"\n--- {tag}: '{case['desc_word']}' ({case['desc_lang']}/"
              f"{case['desc_pos']}) via '{case['template']}' -> "
              f"{case['ref_lang']}:{case['ref_word']}")
        for label, raw in case["hints"][:3]:
            print(f"    hint {label}: {trunc(raw)}")
        for a in ca:
            b = map_b[a["line_no"]]
            print(f"    line {a['line_no']} {a['pos']} etym={a['etym']}: "
                  f"M0={a['score']:.3f} {b_name}={b['score']:.3f}  gloss: "
                  f"{trunc(a['glosses'][0]) if a['glosses'] else '(none)'}")

    print("\n=== Examples: pick changed M0 -> M6 (score-separated) ===")
    shown = 0
    for i, ((ca, _), (cb, mb)) in enumerate(zip(results["M0"],
                                                results["M6"])):
        if top(ca) != top(cb) and mb > 0 and shown < 4:
            show(i, "M6", f"pick {top(ca)} -> {top(cb)}")
            shown += 1

    print("\n=== Examples: M0 unique pick CHANGED by M6 (regression check) ===")
    shown = 0
    for i, ((ca, _), (cb, _)) in enumerate(zip(results["M0"],
                                               results["M6"])):
        if is_unique(ca) and top(ca) != top(cb) and shown < 3:
            show(i, "M6", f"REGRESSION? {top(ca)} -> {top(cb)}")
            shown += 1

    print("\n=== Examples: not unique under M0 -> unique under M6 ===")
    shown = 0
    for i, ((ca, _), (cb, _)) in enumerate(zip(results["M0"],
                                               results["M6"])):
        if not is_unique(ca) and is_unique(cb) and shown < 3:
            show(i, "M6", "newly resolved")
            shown += 1

    print("\n=== Examples: still all-zero under M6 ===")
    shown = 0
    for i, (cb, _) in enumerate(results["M6"]):
        if cb[0]["score"] == 0 and shown < 2:
            show(i, "M6", "unresolved by glosses")
            shown += 1

    # --- CSV ---
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["desc_line_no", "desc_word", "desc_lang", "desc_pos",
                    "template", "ref_lang", "ref_word",
                    "m0_top", "m0_score", "m0_margin",
                    "m6_top", "m6_score", "m6_margin",
                    "m7_top", "m7_score", "m7_margin",
                    "pick_changed_m0_m6", "candidates_json"])
        for i, case in enumerate(cases):
            c0, m0 = results["M0"][i]
            c6, m6 = results["M6"][i]
            c7, m7 = results["M7"][i]
            score_maps = {m: {c["line_no"]: c["score"]
                              for c in results[m][i][0]}
                          for m in methods}
            w.writerow([
                case["desc_line_no"], case["desc_word"], case["desc_lang"],
                case["desc_pos"], case["template"], case["ref_lang"],
                case["ref_word"],
                top(c0), f"{c0[0]['score']:.3f}", f"{m0:.3f}",
                top(c6), f"{c6[0]['score']:.3f}", f"{m6:.3f}",
                top(c7), f"{c7[0]['score']:.3f}", f"{m7:.3f}",
                top(c0) != top(c6),
                json.dumps([{
                    "line_no": cand["line_no"], "pos": cand["pos"],
                    "etym": cand["etym"],
                    **{m.lower(): round(score_maps[m][cand["line_no"]], 3)
                       for m in methods},
                    "glosses": cand["glosses"],
                } for cand in case["candidates"]], ensure_ascii=False),
            ])
    print(f"\nWrote {OUT_CSV}")
    print(f"Total time: {time.perf_counter()-t0:.1f}s")


if __name__ == "__main__":
    main()
