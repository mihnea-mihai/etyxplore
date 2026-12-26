"""Build the edges table from etymology_templates.

Direction: source = ascendant (referenced etymon/component), target = descendant
(the entry carrying the template). Reversed from raw data because graph
traversal starts from descendants and walks up to ascendants.

Strategy (two-pass for performance at 6.5M template rows):
  Pass 1: stream all RELEVANT templates, extract refs, collect unique
          (lang_code, word) pairs into a temp table.
  Bulk:   join temp table against entries to load all candidate matches
          into an in-memory dict.
  Pass 2: stream templates again, extract refs, resolve from the dict,
          disambiguate, and COPY edges into the edges table.

Processing rules per template family (from template_lookup.md):

  Source templates (inh, inh+, der, bor, bor+, lbor, uder):
    arg2 = source lang_code, arg3 = source word, arg4 = alternate (secondary)

  Component templates (af, affix, suffix, suf, prefix, compound, com):
    arg1 = default lang, args 2+ = components, langN overrides lang for component N
    posN = POS hint for component N

  root: arg1 = current lang, arg2 = root lang, args 3+ = root words

  surf: arg1 = lang (or +modifier), args 2+ = components (shifted if arg1 starts with + or -)

  Packed templates (ety, etymon):
    arg1 = default lang, args 2+ = :keyword markers and lang:word packed refs
    inline <id:...> = direct sense/POS pointer for disambiguation
    nested <ety:...> = recursive references

Disambiguation policy:
  1. Query (lang_code, word) — keep all matches
  2. If inline <id:...> exists, match against target's POS or sense glosses
  3. If pos hint exists and is canonical, filter by pos
  4. If still multiple, store all candidates (marked ambiguous)
  5. If zero, try fallbacks: leading-* removal, then record as unresolved

Pass 3 (form_of edges): after the template passes, stream entries whose
trimmed senses carry form_of and, for each senses[k].form_of[k].word,
attempt a DESCENDING edge from the referenced lemma entry into the
current entry (source = lemma/ascendant, target = current entry).
The lemma is assumed to be in the SAME language as the current entry;
language-specific settings (diacritic-fold fallback for flagged
languages, leading-* reconstruction variants) apply via the same
EntryLookup.resolve(). Ambiguous refs create NO edge (same policy as
templates), self-loops are skipped, and at most one edge per
(current entry, lemma) pair is emitted. Requires the trimmed dump to
keep senses[k].form_of (trim_wiktextract.py); registers 'form_of' in
etymology_template_types (FK parent of edges.template_name), since
build_db.py's registry only covers distinct etymology_templates names.
"""

import csv
import json
import os
import re
import time
import unicodedata
from dataclasses import dataclass

import psycopg

DB_NAME = "etygraph"
PROGRESS_EVERY = 200_000
COPY_BATCH = 100_000

# ---------------------------------------------------------------------------
# Etymology-only language parent mapping
# ---------------------------------------------------------------------------
# Wiktionary's "etymology-only languages" (Module:etymology_languages/data,
# section "Etymology-only languages" of Wiktionary:List of languages/special)
# are codes like gkm (Medieval Greek) or grc-koi (Koine Greek) that have NO
# entries of their own in the wiktextract dump — the dump catalogs their
# words under the parent full language (grc = Ancient Greek, la = Latin, ...).
# etymology_only_languages.csv (repo root, generated from the module wikitext)
# maps each such code to its parent code; refs pointing at an etymology-only
# code fall back to querying the parent chain (nearest first), so e.g. edges
# pointing to gkm or grc-koi in reality query Ancient Greek (grc) entries.
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_CODE_CSV = os.path.join(_THIS_DIR, "etymology_only_languages.csv")


def _load_parent_codes(path=PARENT_CODE_CSV):
    mapping = {}
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                code = (row.get("code") or "").strip()
                parent = (row.get("parent_code") or "").strip()
                if code and parent:
                    mapping[code] = parent
    except OSError:
        pass  # mapping file absent: no parent fallback (backward compatible)
    return mapping


PARENT_CODE = _load_parent_codes()


def parent_chain(code, limit=12):
    """Nearest-first parent codes for an etymology-only language code."""
    chain, cur, seen = [], code, {code}
    for _ in range(limit):
        nxt = PARENT_CODE.get(cur)
        if not nxt or nxt in seen:
            break
        chain.append(nxt)
        seen.add(nxt)
        cur = nxt
    return chain

# Entries carrying form_of in their trimmed senses. The jsonb containment
# prefilter matches any senses array with at least one element whose
# form_of value is an array (every array contains []). Verified against
# the raw dump: form_of is always an array in this dataset (see
# _scan_formof.py probe results in .vibe/OVERVIEW.md); non-array values
# would be missed by the prefilter and skipped by the extractor anyway.
FORM_OF_SCAN_SQL = """
    SELECT line_no, lang_code, pos, json->'senses' AS senses
    FROM entries
    WHERE lang_code IS NOT NULL
      AND json->'senses' @> '[{"form_of": []}]'::jsonb
"""

# ---------------------------------------------------------------------------
# Reference extraction
# ---------------------------------------------------------------------------

@dataclass
class Ref:
    lang_code: str
    word: str
    relation: str = ""
    role: str = ""
    pos_hint: str = ""
    id_hint: str = ""
    etym_hint: str = ""
    raw: str = ""


INLINE_MOD_RE = re.compile(r"<([a-zA-Z0-9]+):([^<>]*)>")
NESTED_ETY_RE = re.compile(r"<ety:([^<>]*(?:<[^<>]*>[^<>]*)*)>")
FRAGMENT_RE = re.compile(r"#Etymology[ _](\d+)")

CANONICAL_POS = {
    "noun", "verb", "adj", "adv", "pron", "prep", "conj", "intj", "num",
    "art", "det", "part", "prefix", "suffix", "root", "name", "char",
    "character", "romanization", "phrase", "proverb", "symbol", "punct",
    "cont", "abbr", "acronym", "classifier", "counter", "infl",
}


def strip_inline_modifiers(s: str) -> tuple[str, dict[str, str]]:
    mods: dict[str, str] = {}
    def _replace(m):
        mods[m.group(1)] = m.group(2)
        return ""
    cleaned = INLINE_MOD_RE.sub(_replace, s)
    return cleaned.strip(), mods


def extract_fragment(s: str) -> tuple[str, str]:
    m = FRAGMENT_RE.search(s)
    if m:
        return s[:m.start()].strip(), m.group(1)
    return s, ""


def clean_word(w: str) -> str:
    w = w.strip()
    if not w or w == "-":
        return ""
    return w


def try_reconstruction_variants(word: str) -> list[str]:
    variants = [word]
    if word.startswith("*"):
        variants.append(word[1:])
    return variants


def fold_diacritics(word: str) -> str:
    """NFD-normalize and strip combining marks (category Mn).

    Per template_lookup.md §2.4/§7: this is an opt-in fallback candidate,
    tried only when the exact lookup misses and only for languages flagged
    with diacritic_stripping=TRUE. Distinct letters that are not combining
    marks (þ, ø, ł, đ) are NOT removed.
    """
    decomposed = unicodedata.normalize("NFD", word)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


# Languages whose diacritic fallback preserves the tonos (U+0301) instead of
# stripping all combining marks. Ancient Greek (grc) uses many diacritics
# (breve, breath signs, iota subscript) that Wiktionary entries inconsistently
# include, but the tonos is always significant and always present in lemma
# forms. Example: the etymon ref 'βῐ́ος' (iota+breve U+1FD0 + combining tonos)
# must fold to the entry 'βίος' (precomposed iota+tonos U+3AF), which the
# strip-all fold_diacritics cannot do (it would also remove the tonos).
# Modern Greek (el) is NOT included: monotonic orthography uses only the
# tonos, so this fold would be a no-op for it.
TONOS_FOLD_CODES = frozenset({"grc"})

TONOS = "́"  # combining tonos, the one mark preserved by fold_greek_tonos


def fold_greek_tonos(word: str) -> str:
    """NFD-decompose, drop every combining mark except the tonos, recompose.

    'βῐ́ος' (β + ἰ+breve + tonos + ο + ς) -> 'βίος' (β + ί + ο + ς).
    Used as an exact-miss fallback for TONOS_FOLD_CODES, mirroring the
    opt-in pattern of fold_diacritics but keeping the tonos significant.
    """
    decomposed = unicodedata.normalize("NFD", word)
    kept = "".join(
        ch for ch in decomposed
        if unicodedata.category(ch) != "Mn" or ch == TONOS
    )
    return unicodedata.normalize("NFC", kept)


# Component-role refs whose target entry must have a specific POS.
# A {{prefix|en|bio|mass}} template's arg 2 carries role='prefix'; the
# intended target is the prefix entry 'bio-', not the homograph noun 'bio'.
# A {{suffix|en|love|able}} template's arg 3 carries role='suffix'; the
# intended target is the suffix entry '-able', not the homograph adj 'able'.
# Only roles listed here get dash-variant generation and POS filtering.
ROLE_POS = {
    "prefix": "prefix",
    "suffix": "suffix",
}


def dash_variant(word: str, role: str) -> str | None:
    """Dash-affixed alternative form for role-carrying refs, or None.

    Prefix entries are lemma'd with a trailing dash ('bio-') while prefix
    templates usually reference the bare stem ('bio'). Suffix entries use a
    leading dash ('-able'). Reconstruction '*' is preserved in front.
    """
    core = word[1:] if word.startswith("*") else word
    if role == "prefix":
        if core.endswith("-"):
            return None
        return word + "-"
    if role == "suffix":
        if core.startswith("-"):
            return None
        if word.startswith("*"):
            return "*-" + word[1:]
        return "-" + word
    return None


def build_variants(word: str, role: str, base_label: str = "exact") -> list[tuple[str, str]]:
    """(variant_word, match_type_label) pairs for one ref word.

    Expands the base form plus any role-dash form through reconstruction
    ('*'-stripping) variants. base_label is 'exact' for the primary pass and
    'diacritic_fold'/'tonos_fold' for the fold fallbacks.
    """
    bases = [(word, base_label)]
    dash = dash_variant(word, role) if role in ROLE_POS else None
    if dash:
        dash_label = "dash_append" if role == "prefix" else "dash_prepend"
        if base_label != "exact":
            dash_label = base_label + "_" + dash_label
        bases.append((dash, dash_label))
    variants = []
    for base, label in bases:
        for v in try_reconstruction_variants(base):
            variants.append((v, label if v == base else label + "_reconstruction"))
    return variants


def collect_pair_words(word: str, role: str, code: str,
                       diacritic_codes: frozenset[str],
                       tonos_codes: frozenset[str] = TONOS_FOLD_CODES) -> set[str]:
    """All word forms to preload into the lookup for one ref word.

    Mirrors the variant generation in EntryLookup._resolve_in_code (exact +
    reconstruction + role-dash, then fold fallbacks) so every form the
    resolver may query is present in the bulk-loaded lookup.
    """
    words = set()
    for v, _label in build_variants(word, role):
        words.add(v)
    fold_fns = []
    if code in diacritic_codes:
        fold_fns.append(fold_diacritics)
    if code in tonos_codes:
        fold_fns.append(fold_greek_tonos)
    for fold_fn in fold_fns:
        folded = fold_fn(word)
        if folded != word:
            for v, _label in build_variants(folded, role):
                words.add(v)
    return words


# ---------------------------------------------------------------------------
# Template-specific extractors
# ---------------------------------------------------------------------------

def extract_source_template(name: str, args: dict) -> list[Ref]:
    refs = []
    lang = args.get("2", "")
    word = args.get("3", "")
    pos_hint = args.get("pos", "")
    relation = name.rstrip("+")

    word_clean, mods = strip_inline_modifiers(word)
    word_clean, frag = extract_fragment(word_clean)
    word_clean = clean_word(word_clean)
    if not word_clean or not lang:
        return refs

    refs.append(Ref(
        lang_code=lang, word=word_clean, relation=relation,
        pos_hint=pos_hint or mods.get("pos", ""),
        id_hint=mods.get("id", ""), etym_hint=frag, raw=word,
    ))

    alt = args.get("4", "")
    if alt:
        alt_clean, alt_mods = strip_inline_modifiers(alt)
        alt_clean = clean_word(alt_clean)
        if alt_clean and alt_clean != word_clean:
            refs.append(Ref(
                lang_code=lang, word=alt_clean, relation=relation,
                role="alternate",
                pos_hint=pos_hint or alt_mods.get("pos", ""),
                id_hint=alt_mods.get("id", ""), raw=alt,
            ))
    return refs


def extract_component_template(name: str, args: dict) -> list[Ref]:
    refs = []
    default_lang = args.get("1", "")
    relation = name

    if name in ("suffix", "suf"):
        roles = {2: "base", 3: "suffix"}
    elif name == "prefix":
        roles = {2: "prefix", 3: "base"}
    else:
        roles = {}

    numeric_keys = sorted(int(k) for k in args if k.isdigit() and int(k) >= 2)
    for n in numeric_keys:
        raw_val = args.get(str(n), "")
        if not raw_val:
            continue
        word_clean, mods = strip_inline_modifiers(raw_val)
        word_clean, frag = extract_fragment(word_clean)
        word_clean = clean_word(word_clean)
        if not word_clean:
            continue

        comp_ordinal = n - 1
        lang = args.get(f"lang{comp_ordinal}", default_lang)
        pos_hint = args.get(f"pos{comp_ordinal}", "") or mods.get("pos", "")

        if ":" in word_clean and not word_clean.startswith(":"):
            parts = word_clean.split(":", 1)
            if parts[0] and parts[1]:
                lang = parts[0]
                word_clean = parts[1]

        refs.append(Ref(
            lang_code=lang, word=word_clean, relation=relation,
            role=roles.get(n, "component"), pos_hint=pos_hint,
            id_hint=mods.get("id", ""), etym_hint=frag, raw=raw_val,
        ))
    return refs


def extract_root_template(name: str, args: dict) -> list[Ref]:
    refs = []
    root_lang = args.get("2", "")
    if not root_lang:
        return refs

    numeric_keys = sorted(int(k) for k in args if k.isdigit() and int(k) >= 3)
    for n in numeric_keys:
        raw_val = args.get(str(n), "")
        if not raw_val:
            continue
        word_clean, mods = strip_inline_modifiers(raw_val)
        word_clean = clean_word(word_clean)
        if not word_clean:
            continue
        refs.append(Ref(
            lang_code=root_lang, word=word_clean, relation="root",
            role="root", id_hint=mods.get("id", ""), raw=raw_val,
        ))
    return refs


def extract_surf_template(name: str, args: dict) -> list[Ref]:
    refs = []
    arg1 = args.get("1", "")
    relation = "surf"
    role_modifier = ""

    if arg1.startswith(("+", "-")):
        role_modifier = arg1
        default_lang = args.get("2", "")
        start = 3
    else:
        default_lang = arg1
        start = 2

    numeric_keys = sorted(int(k) for k in args if k.isdigit() and int(k) >= start)
    for n in numeric_keys:
        raw_val = args.get(str(n), "")
        if not raw_val:
            continue
        word_clean, mods = strip_inline_modifiers(raw_val)
        word_clean = clean_word(word_clean)
        if not word_clean:
            continue

        comp_ordinal = n - start + 1
        lang = args.get(f"lang{comp_ordinal}", default_lang)
        pos_hint = args.get(f"pos{comp_ordinal}", "") or mods.get("pos", "")

        refs.append(Ref(
            lang_code=lang, word=word_clean, relation=relation,
            role=role_modifier or "component", pos_hint=pos_hint,
            id_hint=mods.get("id", ""), raw=raw_val,
        ))
    return refs


def parse_packed_ref(s: str, default_lang: str, relation: str) -> list[Ref]:
    refs = []

    nested = NESTED_ETY_RE.findall(s)
    outer = NESTED_ETY_RE.sub("", s)

    word_clean, mods = strip_inline_modifiers(outer)
    word_clean, frag = extract_fragment(word_clean)
    word_clean = clean_word(word_clean)

    if word_clean:
        lang = default_lang
        if ":" in word_clean and not word_clean.startswith(":"):
            parts = word_clean.split(":", 1)
            if parts[0] and parts[1]:
                lang = parts[0]
                word_clean = parts[1]

        refs.append(Ref(
            lang_code=lang, word=word_clean, relation=relation,
            pos_hint=mods.get("pos", ""), id_hint=mods.get("id", ""),
            etym_hint=frag, raw=s,
        ))

    for n in nested:
        nested_relation = relation
        m = re.match(r"^([a-z]+)<(.*)>$", n, re.DOTALL)
        if m:
            nested_relation = m.group(1)
            inner = m.group(2)
        else:
            inner = n
        for part in re.split(r">(?=<)", inner):
            part = part.strip("<>")
            if part:
                refs.extend(parse_packed_ref(part, default_lang, nested_relation))

    return refs


def extract_packed_template(name: str, args: dict) -> list[Ref]:
    refs = []
    default_lang = args.get("1", "")
    current_relation = name

    numeric_keys = sorted(int(k) for k in args if k.isdigit() and int(k) >= 2)
    for n in numeric_keys:
        val = args.get(str(n), "")
        if not val:
            continue
        if val.startswith(":"):
            current_relation = val[1:]
            continue
        refs.extend(parse_packed_ref(val, default_lang, current_relation))

    return refs


SOURCE_TEMPLATES = {"inh", "inh+", "der", "bor", "bor+", "lbor", "uder"}
COMPONENT_TEMPLATES = {"af", "affix", "suffix", "suf", "prefix", "compound", "com"}
PACKED_TEMPLATES = {"ety", "etymon"}


def extract_refs(name: str, args: dict) -> list[Ref]:
    if name in SOURCE_TEMPLATES:
        return extract_source_template(name, args)
    elif name in COMPONENT_TEMPLATES:
        return extract_component_template(name, args)
    elif name == "root":
        return extract_root_template(name, args)
    elif name == "surf":
        return extract_surf_template(name, args)
    elif name in PACKED_TEMPLATES:
        return extract_packed_template(name, args)
    return []


def extract_form_of_pairs(senses) -> list[tuple[str, dict]]:
    """Extract (lemma_word, raw_form_of_object) pairs from trimmed senses.

    Reads senses[k].form_of[k].word — the trimmed dump keeps the first 3
    senses with their glosses + form_of nodes (trim_wiktextract.py).
    Words are cleaned and deduplicated within the entry (first occurrence
    wins), so an entry emits at most one ref per distinct lemma word.
    """
    pairs = []
    seen = set()
    if not isinstance(senses, list):
        return pairs
    for sense in senses:
        if not isinstance(sense, dict):
            continue
        form_of = sense.get("form_of")
        if not isinstance(form_of, list):
            continue
        for obj in form_of:
            if not isinstance(obj, dict):
                continue
            w = obj.get("word")
            if not isinstance(w, str):
                continue
            w = clean_word(w)
            if not w or w in seen:
                continue
            seen.add(w)
            pairs.append((w, obj))
    return pairs


# ---------------------------------------------------------------------------
# Entry lookup table (pre-loaded into memory)
# ---------------------------------------------------------------------------

class EntryLookup:
    """In-memory lookup: (lang_code, word) -> list of entry records."""

    def __init__(self, diacritic_codes: frozenset[str] = frozenset(),
                 tonos_codes: frozenset[str] = frozenset()):
        self.data: dict[tuple[str, str], list[tuple]] = {}
        self.diacritic_codes = diacritic_codes
        self.tonos_codes = tonos_codes
        self.ambiguous_count = 0  # refs that matched multiple entries and could not be disambiguated

    def add(self, lang_code: str, word: str, line_no: int, pos: str,
            etym_num: str, glosses: list):
        key = (lang_code, word)
        if key not in self.data:
            self.data[key] = []
        self.data[key].append((line_no, pos, etym_num, glosses))

    def get(self, lang_code: str, word: str) -> list[tuple]:
        return self.data.get((lang_code, word), [])

    def _match_variants(self, code: str, ref: Ref, source_pos: str,
                        match_prefix: str,
                        variants: list[tuple[str, str]],
                        role_pos: str) -> tuple:
        """Iterate (word, label) variants for one code.

        When role_pos is set (prefix/suffix component roles), matches are
        filtered to that POS; a variant whose matches are all the wrong POS
        is skipped in favour of the next variant (e.g. the dash form) rather
        than settling for a homograph — better to miss an edge than draw a
        wrong one. Returns (resolved, decided) like _resolve_in_code, or
        (None, False) when no variant produced any acceptable match.
        """
        for variant, label in variants:
            matches = self.get(code, variant)
            if not matches:
                continue

            if role_pos:
                filtered = [m for m in matches if m[1] == role_pos]
                if not filtered:
                    continue
                matches = filtered

            match_type = match_prefix + label

            if len(matches) == 1:
                return [(matches[0][0], match_type)], True

            disambiguated = self._disambiguate(matches, ref, source_pos)
            if disambiguated and len(disambiguated) == 1:
                return [(disambiguated[0][0], match_type)], True

            # Still ambiguous: no edges created
            self.ambiguous_count += 1
            return [], True
        return None, False

    def _resolve_in_code(self, code: str, ref: Ref, source_pos: str,
                         match_prefix: str = ""):
        """Try one language code: exact + reconstruction + role-dash variants,
        then the diacritic-fold and tonos-fold fallbacks when flagged.
        Returns (resolved, decided): decided=True when this code produced
        matches (resolved, or ambiguous -> no edges per policy); decided=False
        when nothing matched here, so the caller may try the next (parent)
        code. match_prefix labels parent-code hits (e.g. 'lang_parent:grc:').
        """
        role_pos = ROLE_POS.get(ref.role, "")

        # Phase 1: exact + reconstruction + role-dash variants.
        resolved, decided = self._match_variants(
            code, ref, source_pos, match_prefix,
            build_variants(ref.word, ref.role), role_pos,
        )
        if decided:
            return resolved, decided

        # Phase 2: fold fallbacks for flagged languages. Each fold is tried
        # only when it changes the word; role-dash variants of the folded
        # form are included so e.g. a prefix ref also finds 'bio-' after
        # folding. Fold order: strip-all diacritics, then tonos-preserving.
        fold_specs = []
        if code in self.diacritic_codes:
            fold_specs.append(("diacritic_fold", fold_diacritics))
        if code in self.tonos_codes:
            fold_specs.append(("tonos_fold", fold_greek_tonos))

        for fold_label, fold_fn in fold_specs:
            folded = fold_fn(ref.word)
            if folded == ref.word:
                continue
            resolved, decided = self._match_variants(
                code, ref, source_pos, match_prefix,
                build_variants(folded, ref.role, base_label=fold_label),
                role_pos,
            )
            if decided:
                return resolved, decided

        return None, False

    def resolve(self, ref: Ref, source_pos: str = "") -> list[tuple[int, str]]:
        """Resolve a reference to entry line_nos.

        Tries the ref's own lang_code first (exact + reconstruction variants,
        then diacritic fold when flagged), then walks the etymology-only
        parent chain (PARENT_CODE) nearest-first — refs pointing at codes
        with no entries of their own (gkm, grc-koi, ...) query the parent
        full language instead. Parent-code hits are labelled
        'lang_parent:<code>:...' in match_type.

        Returns a list of (line_no, match_type) tuples. When the reference
        is ambiguous (multiple candidates remain after all disambiguation
        attempts), returns an empty list and increments ambiguous_count —
        NO edges are created for ambiguous references.
        """
        codes = [ref.lang_code] + parent_chain(ref.lang_code)
        for i, code in enumerate(codes):
            prefix = "" if i == 0 else f"lang_parent:{code}:"
            resolved, decided = self._resolve_in_code(code, ref, source_pos, prefix)
            if decided:
                return resolved if resolved is not None else []
        return []

    def _disambiguate(self, matches: list[tuple], ref: Ref,
                      source_pos: str) -> list[tuple]:
        candidates = matches

        # 1. Inline <id:...> hint: match against POS or sense glosses
        if ref.id_hint:
            id_filtered = []
            hint_lower = ref.id_hint.lower()
            for m in candidates:
                line_no, pos, etym_num, glosses = m
                if ref.id_hint == pos:
                    id_filtered.append(m)
                    continue
                if glosses:
                    for g in glosses:
                        if hint_lower in g.lower():
                            id_filtered.append(m)
                            break
            if id_filtered:
                candidates = id_filtered

        # 2. Explicit POS hint from template args (only if canonical)
        if ref.pos_hint and ref.pos_hint in CANONICAL_POS:
            pos_filtered = [m for m in candidates if m[1] == ref.pos_hint]
            if pos_filtered:
                candidates = pos_filtered

        # 3. Etymology number fragment
        if ref.etym_hint:
            etym_filtered = [m for m in candidates if m[2] == ref.etym_hint]
            if etym_filtered:
                candidates = etym_filtered

        # 4. LAST RESORT: assume source POS = target POS.
        #    source_pos comes from the entries table so it's always a valid POS;
        #    no CANONICAL_POS guard needed here.
        if len(candidates) > 1 and source_pos:
            src_filtered = [m for m in candidates if m[1] == source_pos]
            if src_filtered:
                candidates = src_filtered

        # 5. ABSOLUTE LAST RESORT: fall back to pos = 'noun'.
        #    Nouns are the most common POS (~37% of entries). When all other
        #    disambiguation has failed, prefer the noun reading.
        if len(candidates) > 1:
            noun_filtered = [m for m in candidates if m[1] == "noun"]
            if noun_filtered:
                candidates = noun_filtered

        if len(candidates) < len(matches):
            return candidates
        return []


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------

def build_edges():
    t0 = time.perf_counter()
    conn = psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=False)
    cur = conn.cursor()

    # Truncate edges for a fresh build
    cur.execute("TRUNCATE edges")
    conn.commit()
    print("Edges table truncated.", flush=True)

    # Preload diacritic-stripping flagged language codes
    cur.execute("SELECT code FROM languages WHERE diacritic_stripping = TRUE")
    diacritic_codes = frozenset(r[0] for r in cur.fetchall())
    conn.commit()
    print(f"Diacritic-stripping languages: {sorted(diacritic_codes)}", flush=True)
    print(f"Tonos-preserving fold languages: {sorted(TONOS_FOLD_CODES)}", flush=True)
    print(f"Role-POS filtered roles: {sorted(ROLE_POS)}", flush=True)

    # ------------------------------------------------------------------
    # Pass 1: collect unique (lang_code, word) pairs and source line_nos
    # ------------------------------------------------------------------
    t1 = time.perf_counter()
    print("Pass 1: collecting unique references...", flush=True)

    cur.execute("""
        CREATE TEMP TABLE ref_pairs (
            lang_code TEXT,
            word TEXT,
            PRIMARY KEY (lang_code, word)
        )
    """)

    unique_pairs: set[tuple[str, str]] = set()
    source_line_nos: set[int] = set()
    processed = 0

    with conn.cursor(name="pass1_scan") as scan:
        scan.itersize = 100_000
        scan.execute("""
            SELECT t.line_no, t.name, t.args
            FROM etymology_templates t
            JOIN etymology_template_types tt ON tt.name = t.name
            WHERE tt.status = 'RELEVANT'
        """)
        for line_no, name, args in scan:
            processed += 1
            source_line_nos.add(line_no)
            if not args or not isinstance(args, dict):
                continue
            for ref in extract_refs(name, args):
                if ref.lang_code and ref.word:
                    # Collect the ref's own code plus etymology-only parent
                    # codes, so the bulk lookup can resolve parent fallbacks
                    # (refs pointing at gkm/grc-koi/... query grc/la/... entries).
                    # collect_pair_words covers exact + reconstruction +
                    # role-dash + fold variants for each code.
                    for code in [ref.lang_code] + parent_chain(ref.lang_code):
                        for w in collect_pair_words(ref.word, ref.role, code,
                                                    diacritic_codes):
                            unique_pairs.add((code, w))
            if processed % PROGRESS_EVERY == 0:
                print(f"  {processed:,} templates, {len(unique_pairs):,} unique pairs "
                      f"[{time.perf_counter()-t1:.1f}s]", flush=True)

    print(f"Pass 1 done: {processed:,} templates, {len(unique_pairs):,} unique pairs, "
          f"{len(source_line_nos):,} source entries "
          f"[{time.perf_counter()-t1:.1f}s]", flush=True)

    # Load pairs into temp table via COPY
    with cur.copy("COPY ref_pairs (lang_code, word) FROM STDIN") as copy:
        for lang, word in unique_pairs:
            copy.write_row((lang, word))
    conn.commit()

    # ------------------------------------------------------------------
    # Bulk: load all matching entries into memory
    # ------------------------------------------------------------------
    t2 = time.perf_counter()
    print("Loading matching entries into memory...", flush=True)

    lookup = EntryLookup(diacritic_codes=diacritic_codes,
                         tonos_codes=TONOS_FOLD_CODES)
    cur.execute("""
        SELECT e.lang_code, e.word, e.line_no, e.pos, e.etymology_number,
               e.json->'senses' AS senses
        FROM entries e
        JOIN ref_pairs r ON r.lang_code = e.lang_code AND r.word = e.word
    """)
    loaded = 0
    for lang, word, line_no, pos, etym_num, senses in cur:
        glosses = []
        if senses and isinstance(senses, list):
            for sense in senses[:3]:
                if isinstance(sense, dict):
                    glosses.extend(sense.get("glosses", []))
        lookup.add(lang, word, line_no, pos, etym_num, glosses)
        loaded += 1

    conn.commit()
    print(f"Loaded {loaded:,} candidate entries into memory "
          f"[{time.perf_counter()-t2:.1f}s]", flush=True)
    print(f"Lookup keys: {len(lookup.data):,}", flush=True)

    # Clean up temp table
    cur.execute("DROP TABLE IF EXISTS ref_pairs")
    conn.commit()

    # ------------------------------------------------------------------
    # Bulk: load source entry POS values into memory
    # ------------------------------------------------------------------
    t2b = time.perf_counter()
    print("Loading source entry POS values...", flush=True)

    source_pos_map: dict[int, str] = {}
    # Use a temp table for the line_nos to avoid a huge IN clause
    cur.execute("""
        CREATE TEMP TABLE source_lines (
            line_no INTEGER PRIMARY KEY
        )
    """)
    with cur.copy("COPY source_lines (line_no) FROM STDIN") as copy:
        for ln in source_line_nos:
            copy.write_row((ln,))
    conn.commit()

    cur.execute("""
        SELECT e.line_no, e.pos
        FROM entries e
        JOIN source_lines s ON s.line_no = e.line_no
    """)
    for line_no, pos in cur:
        source_pos_map[line_no] = pos or ""
    conn.commit()
    cur.execute("DROP TABLE IF EXISTS source_lines")
    conn.commit()
    print(f"Loaded {len(source_pos_map):,} source POS values "
          f"[{time.perf_counter()-t2b:.1f}s]", flush=True)

    # ------------------------------------------------------------------
    # Pass 2: stream templates, resolve, batch insert
    # Use TWO connections: one for the server-side cursor (read, no commits)
    # and one for INSERT writes (periodic commits). Committing on the read
    # connection would close the server-side cursor.
    # ------------------------------------------------------------------
    t3 = time.perf_counter()
    print("Pass 2: resolving and inserting edges...", flush=True)

    edges_inserted = 0
    unresolved = 0
    processed = 0

    write_conn = psycopg.connect(dbname=DB_NAME, user="postgres", autocommit=False)
    write_cur = write_conn.cursor()
    insert_sql = """
        INSERT INTO edges (source_line_no, target_line_no, template_name,
                           relation, role, match_type, raw_args,
                           raw_target_lang, raw_target_word)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    with conn.cursor(name="pass2_scan") as scan:
        scan.itersize = 50_000
        scan.execute("""
            SELECT t.line_no, t.name, t.args
            FROM etymology_templates t
            JOIN etymology_template_types tt ON tt.name = t.name
            WHERE tt.status = 'RELEVANT'
        """)

        batch: list[tuple] = []
        for line_no, name, args in scan:
            processed += 1
            if not args or not isinstance(args, dict):
                continue

            source_pos = source_pos_map.get(line_no, "")

            for ref in extract_refs(name, args):
                if not ref.lang_code or not ref.word:
                    continue

                resolved = lookup.resolve(ref, source_pos)
                if not resolved:
                    # Either unresolved (no match) or ambiguous (multiple matches,
                    # disambiguation failed). Ambiguous refs are counted inside
                    # lookup.resolve() via lookup.ambiguous_count.
                    # We can't distinguish here without extra return values,
                    # so unresolved count includes both. See final summary.
                    unresolved += 1
                    continue

                for target_line_no, match_type in resolved:
                    if target_line_no == line_no:
                        continue
                    batch.append((
                        target_line_no,   # source = ascendant
                        line_no,          # target = descendant
                        name,
                        ref.relation,
                        ref.role,
                        match_type,
                        json.dumps(args),
                        ref.lang_code,
                        ref.word,
                    ))

            # Flush batch periodically on the write connection
            if len(batch) >= 50_000:
                write_cur.executemany(insert_sql, batch)
                edges_inserted += len(batch)
                batch = []
                write_conn.commit()

            if processed % PROGRESS_EVERY == 0:
                elapsed = time.perf_counter() - t3
                print(f"  {processed:,} templates, {edges_inserted:,} edges, "
                      f"{unresolved:,} unresolved/ambiguous, "
                      f"{lookup.ambiguous_count:,} ambiguous "
                      f"[{elapsed:.1f}s]", flush=True)

        # Final flush
        if batch:
            write_cur.executemany(insert_sql, batch)
            edges_inserted += len(batch)
            write_conn.commit()

    # ------------------------------------------------------------------
    # Pass 3: form_of edges (lemma -> inflection entry)
    # ------------------------------------------------------------------
    # 'form_of' is not a wiktextract template, so build_db.py's registry
    # (built from distinct etymology_templates names) does not contain it.
    # edges.template_name has a FK to the registry: register it here.
    cur.execute("""
        INSERT INTO etymology_template_types (name, status)
        VALUES ('form_of', 'RELEVANT')
        ON CONFLICT (name) DO NOTHING
    """)
    conn.commit()

    # Pass 3a: collect unique (lang_code, lemma_word) pairs. Same-language
    # assumption: the pair lang is the current entry's own lang_code.
    t4 = time.perf_counter()
    print("Pass 3a: collecting unique form_of lemma pairs...", flush=True)

    form_of_pairs: set[tuple[str, str]] = set()
    fo_entries = 0

    with conn.cursor(name="pass3a_scan") as scan:
        scan.itersize = 100_000
        scan.execute(FORM_OF_SCAN_SQL)
        for line_no, lang_code, pos, senses in scan:
            pairs = extract_form_of_pairs(senses)
            if not pairs:
                continue
            fo_entries += 1
            for w, _raw_obj in pairs:
                # form_of refs carry no component role; collect exact +
                # reconstruction + fold variants (same rule as pass 1).
                for wf in collect_pair_words(w, "", lang_code, diacritic_codes):
                    form_of_pairs.add((lang_code, wf))
            if fo_entries % PROGRESS_EVERY == 0:
                print(f"  {fo_entries:,} form_of entries, {len(form_of_pairs):,} unique pairs "
                      f"[{time.perf_counter()-t4:.1f}s]", flush=True)

    print(f"Pass 3a done: {fo_entries:,} form_of entries, "
          f"{len(form_of_pairs):,} unique pairs [{time.perf_counter()-t4:.1f}s]", flush=True)

    # Bulk: load form_of candidate entries into the SAME lookup (lemmas
    # overlap heavily with template ref targets). Guard against
    # double-loading entries already loaded during the template bulk
    # load — duplicates would look like false ambiguity to resolve().
    t5 = time.perf_counter()
    print("Loading form_of candidate entries into memory...", flush=True)

    cur.execute("""
        CREATE TEMP TABLE form_of_pairs (
            lang_code TEXT,
            word TEXT,
            PRIMARY KEY (lang_code, word)
        )
    """)
    with cur.copy("COPY form_of_pairs (lang_code, word) FROM STDIN") as copy:
        for lang, word in form_of_pairs:
            copy.write_row((lang, word))
    conn.commit()
    # The set is no longer needed; free it before the lookup grows.
    del form_of_pairs

    cur.execute("""
        SELECT e.lang_code, e.word, e.line_no, e.pos, e.etymology_number,
               e.json->'senses' AS senses
        FROM entries e
        JOIN form_of_pairs r ON r.lang_code = e.lang_code AND r.word = e.word
    """)
    fo_loaded = 0
    fo_already = 0
    for lang, word, line_no, pos, etym_num, senses in cur:
        existing = lookup.data.get((lang, word))
        if existing and any(m[0] == line_no for m in existing):
            fo_already += 1
            continue
        glosses = []
        if senses and isinstance(senses, list):
            for sense in senses[:3]:
                if isinstance(sense, dict):
                    glosses.extend(sense.get("glosses", []))
        lookup.add(lang, word, line_no, pos, etym_num, glosses)
        fo_loaded += 1
    conn.commit()
    cur.execute("DROP TABLE IF EXISTS form_of_pairs")
    conn.commit()
    print(f"Loaded {fo_loaded:,} new form_of candidate entries "
          f"({fo_already:,} already loaded) [{time.perf_counter()-t5:.1f}s]", flush=True)
    print(f"Lookup keys now: {len(lookup.data):,}", flush=True)

    # Pass 3b: re-stream the form_of entries, resolve each lemma ref, and
    # insert DESCENDING edges: source = lemma (ascendant), target = the
    # current entry (descendant). Reuses pass 2's write connection.
    t6 = time.perf_counter()
    print("Pass 3b: resolving form_of refs and inserting edges...", flush=True)

    ambig_before = lookup.ambiguous_count
    fo_refs = 0
    fo_edges = 0
    fo_unresolved = 0
    fo_selfloops = 0
    fo_dupes = 0
    fo_processed = 0

    with conn.cursor(name="pass3b_scan") as scan:
        scan.itersize = 50_000
        scan.execute(FORM_OF_SCAN_SQL)

        batch: list[tuple] = []
        for line_no, lang_code, pos, senses in scan:
            fo_processed += 1
            pairs = extract_form_of_pairs(senses)
            if not pairs:
                continue

            # Disambiguation hint: assume lemma POS = inflection entry POS
            # (same last-resort rule as template refs).
            source_pos = pos or ""
            emitted: set[int] = set()  # lemma line_nos already emitted here

            for w, raw_obj in pairs:
                fo_refs += 1
                ref = Ref(lang_code=lang_code, word=w,
                          relation="form_of", role="", raw=w)
                resolved = lookup.resolve(ref, source_pos)
                if not resolved:
                    # Unresolved or ambiguous (counted inside resolve()).
                    fo_unresolved += 1
                    continue

                for lemma_line_no, match_type in resolved:
                    if lemma_line_no == line_no:
                        fo_selfloops += 1
                        continue
                    if lemma_line_no in emitted:
                        fo_dupes += 1
                        continue
                    emitted.add(lemma_line_no)
                    batch.append((
                        lemma_line_no,   # source = ascendant (lemma)
                        line_no,         # target = descendant (this entry)
                        "form_of",
                        "form_of",
                        "",
                        match_type,
                        json.dumps(raw_obj, ensure_ascii=False),
                        lang_code,
                        w,
                    ))

            if len(batch) >= 50_000:
                write_cur.executemany(insert_sql, batch)
                fo_edges += len(batch)
                batch = []
                write_conn.commit()

            if fo_processed % PROGRESS_EVERY == 0:
                elapsed = time.perf_counter() - t6
                print(f"  {fo_processed:,} entries, {fo_edges:,} form_of edges, "
                      f"{fo_unresolved:,} unresolved/ambiguous "
                      f"[{elapsed:.1f}s]", flush=True)

        # Final flush
        if batch:
            write_cur.executemany(insert_sql, batch)
            fo_edges += len(batch)
            write_conn.commit()

    fo_ambiguous = lookup.ambiguous_count - ambig_before
    print(f"Pass 3 done: {fo_processed:,} entries scanned, {fo_refs:,} refs, "
          f"{fo_edges:,} edges [{time.perf_counter()-t6:.1f}s]", flush=True)

    write_cur.close()
    write_conn.close()
    cur.close()
    conn.close()

    elapsed = time.perf_counter() - t0
    print(f"\n=== Done ===", flush=True)
    print(f"  Templates processed: {processed:,}", flush=True)
    print(f"  Template edges inserted: {edges_inserted:,}", flush=True)
    print(f"  Unresolved refs (no match at all): {unresolved - ambig_before:,}", flush=True)
    print(f"  Ambiguous refs (multiple matches, no edges created): {ambig_before:,}", flush=True)
    print(f"  Form_of entries scanned: {fo_processed:,}", flush=True)
    print(f"  Form_of refs: {fo_refs:,}", flush=True)
    print(f"  Form_of edges inserted: {fo_edges:,}", flush=True)
    print(f"  Form_of unresolved refs (no match at all): {fo_unresolved - fo_ambiguous:,}", flush=True)
    print(f"  Form_of ambiguous refs (no edge created): {fo_ambiguous:,}", flush=True)
    print(f"  Form_of self-loops skipped: {fo_selfloops:,}", flush=True)
    print(f"  Form_of duplicate (entry, lemma) pairs skipped: {fo_dupes:,}", flush=True)
    print(f"  Total edges inserted: {edges_inserted + fo_edges:,}", flush=True)
    print(f"  Total time: {elapsed:.1f}s", flush=True)


if __name__ == "__main__":
    build_edges()
