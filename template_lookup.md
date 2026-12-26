# Template arguments → `entries` lookup guide

## Scope and status

This guide covers the **25 most-used template names** in `etygraph.etymology_templates` (together 90.07% of the 6,509,434 template rows). **Section 9** additionally covers 26 newly-`RELEVANT` templates (the top 25 by row count plus `clipping`) that the bottom-1% RARE rule reclassified out of `RARE`. Both parts are based on the 30 examples per template in [`template_analysis.md`](template_analysis.md), followed by paired `args`/source-entry lookups against the live database.

It is a practical resolver guide, not a complete grammar for every Wiktionary template. The 960 tail template names that together cover ≤1% of all rows are currently `RARE` in `etymology_template_types` and are excluded unless separately reviewed. Arguments and mappings below are inferred from the observed data; unusual rows should be retained as unresolved references for review rather than silently discarded.

**Graph-filter rule:** the registry is authoritative. Only `RELEVANT` template types should generate graph edges. `cog` and `doublet` are `IRRELEVANT` lateral relationships; their lookup notes below are retained to explain the data, not to generate edges. `RARE` (bottom 1% by cumulative row coverage) is assigned before lateral or metadata checks; lateral variants outside that tail (e.g. `ncog`, `noncog`) classify as `IRRELEVANT`. Note `build_edges.py extract_refs` only extracts refs for its 18 known template families and returns none for other `RELEVANT` names, so they add no edges yet.

A template row identifies its **source/current entry** by `etymology_templates.line_no → entries.line_no`. A resolved reference produces a candidate edge:

```text
source line_no  --[template name / derivation keyword / component role]-->  target line_no
```

For example, an `af` row on a derived word normally produces two outgoing component edges: one to the base and one to the affix. It does not, by itself, say that the base is derived from the affix.

## 1. The basic entry lookup

Start with the target language and word, and return **all** matches:

```sql
SELECT line_no, word, lang_code, pos, etymology_number
FROM entries
WHERE lang_code = %(target_lang_code)s
  AND word = %(target_word)s
ORDER BY line_no;
```

`(word, lang_code, pos, etymology_number)` is not unique. Do not pick the first row arbitrarily. Use `line_no` as row identity and retain multiple matches until a target-specific POS, etymology number, or another explicit disambiguator resolves them.

For a query intentionally restricted to relevant entries, add:

```sql
  AND status = 'RELEVANT'
```

`entries_natural_key` is now a **partial** index on `(word, lang_code, pos, etymology_number) WHERE status = 'RELEVANT'`; PostgreSQL can use it only when the query includes that status predicate. This is useful for relevant-source scans. Do not automatically add the filter to target resolution: a valid target can have no outgoing `RELEVANT` template and therefore be `IRRELEVANT`. Target lookups that must preserve recall need a deliberate unfiltered strategy rather than silently losing those entries.

A target POS can be added only when its value is known to use the `entries.pos` vocabulary:

```sql
  AND pos = %(target_pos)s
  AND etymology_number = %(target_etymology_number)s
```

Do not require either condition by default. In particular, the source entry's POS is not necessarily the target's POS: the sampled `shepherd` entry is an English `verb`, while its Old English source `sceaphierde` is a `noun`.

## 2. Reference cleanup and fallback order

Apply these as separate, recorded steps. Keep the original `args` JSON on every unresolved or resolved reference for provenance.

### 2.1 Remove template syntax, not linguistic content

* Positional argument names are strings: `"1"`, `"2"`, `"3"`, etc. The numbers below refer to those keys, not zero-based Python indexes.
* Inline modifiers such as `<t:gloss>`, `<tr:transliteration>`, `<id:sense>`, `<pos:noun>`, and `<alt:display>` are metadata. Parse them separately; do not include them in the word lookup.
* `ety` and `etymon` can contain nested `<ety:...>` expressions. A simple regular expression is not sufficient for those rows; use a small recursive parser and emit both outer and nested references.
* Empty strings and the observed `-` placeholder generally mean “no term supplied” or “suppress the link.” Do not turn them into word edges. A literal hyphen inside a real form is different and must be preserved.
* `altN`, `tN`, `glossN`, `trN`, `tsN`, `idN`, `nocat`, `nocap`, `notext`, `sort`, `sc`, `tree`, `text`, and `nl` are usually display, gloss, categorization, or sense metadata—not automatic word targets. `altN` can be retained as a lower-confidence alternate candidate, but should not replace the canonical positional form silently.

### 2.2 Reconstructions are valid targets

Never skip a reference because it starts with `*` or because its language code ends in `-pro`. Proto-language and reconstruction entries exist in `entries`.

Generate both the raw candidate and a candidate with **one leading** `*` removed. In this dump, reconstruction page titles commonly omit that leading marker:

```text
template args:  ("ine-pro", "*só")
raw lookup:     ("ine-pro", "*só")  -- no row in the checked example
fallback:       ("ine-pro", "só")   -- line_no 1291465, pos "pron"

template args:  ("ine-pro", "*dʰeh₁-")
fallback:       ("ine-pro", "dʰeh₁-") -- line_no 449373, pos "root"
```

Only remove a leading reconstruction marker. Do not remove `*` characters elsewhere, and do not strip trailing or internal hyphens: `dʰeh₁-` is stored with its trailing hyphen. Do not strip `-pro` from language codes; `ine-pro`, `gem-pro`, and `sla-pro` are valid `entries.lang_code` values.

### 2.3 Affix hyphen variants are a separate fallback

Component templates mix forms such as `ness`, `-ness`, `in-`, and `-tus`. Try the exact form first. If it misses, generate explicitly labeled variants with leading/trailing hyphens added or removed, preferably guided by `posN` and the component role.

Do not globally strip hyphens. For example, `root` entries often retain the trailing `-`, while an affix entry may be stored as `-ness` and a unrelated noun as `ness`. A variant that finds a row is a candidate, not proof that it is the intended sense.

### 2.4 Diacritic folding is opt-in and language-specific

A later normalization pass can try Unicode NFD followed by removal of combining marks (`unicodedata.category(ch) == "Mn"`), after the structural cleanup above. This is not transliteration and does not handle every distinct letter (for example, `þ`, `ø`, `ł`, and `đ` need separate decisions).

Always try the exact/structural form first and retain both results. Folding can find a different word or create ambiguity; it must not replace a successful exact match. See section 7 for the languages in which the collected samples actually demonstrated a useful fallback.

### 2.5 Language-code resolution is another separate issue

Do not confuse a spelling fallback with a language-code fallback. Observed arguments include codes such as `la-lat`, `la-vul`, `nds-de`, and `fa-cls`, which may not exactly match an `entries.lang_code`; they need an explicit alias decision. Some `cog` arguments contain lists, for example `bg,mk`, `cs,sk`, and `da,nb,nn,sv` (lines 373493, 1315350, and 3 respectively). Treat a list as multiple possible language candidates or as unresolved; never query the comma-containing string as though it were one language.

A miss therefore means **unresolved**, not “not a valid etymological reference.” Possible causes include a missing dump entry, a spelling variant, a language alias, an affix variant, or unsupported packed syntax.

## 3. Quick mapping table

`langN` and `posN` below refer to the component's ordinal number, not necessarily the numeric positional key. In an unshifted component template, component 1 is usually arg `2`, component 2 is arg `3`, and so on.

| Template | Target language | Target word argument(s) | Optional target disambiguation | Meaning / graph treatment |
|---|---|---|---|---|
| `ety` | Packed `lang:` prefix, otherwise arg `1` | Packed references in numeric args `2+`; skip `:keyword` values | Inline `<pos:...>`; explicit fragments | Relation keyword plus referenced etymon/component |
| `cog` | arg `1` | arg `2` | named `pos` as a soft filter | `IRRELEVANT` lateral relation; reference only—no graph edge |
| `inh` | arg `2` | arg `3`; inspect arg `4` only as a secondary/alternate form | named `pos` as a soft filter | Inherited from source |
| `der` | arg `2` | arg `3`; arg `4` is usually alternate/display, not a second primary source | named `pos`/`t` carefully | Derived from source |
| `af` | arg `1`, overridden by `langN` | every component in args `2+`; commonly arg `2` base and arg `3` affix | `posN` | Derived word → each base/affix/component |
| `bor` | arg `2` | arg `3`; arg `4` can be an alternate/inflected form | named `pos` as a soft filter | Borrowed from source |
| `suffix` | arg `1`, overridden by `langN` | arg `2` base, arg `3` suffix, args `4+` further components | `posN` | Derived word → base/suffix/components |
| `affix` | arg `1`, overridden by `langN` | every component in args `2+` | `posN` | Derived word → each affix/component |
| `yesno` | none | none | none | Display/logic metadata; no edge |
| `bor+` | arg `2` | arg `3`; arg `4` can be alternate/inflected form | named `pos` as a soft filter | Borrowed from source (display variant of `bor`) |
| `glossary` | none | none | none | Etymology label/metadata; no edge |
| `compound` | arg `1`, overridden by `langN` | every component in args `2+` | `posN` | Compound → each component |
| `prefix` | arg `1`, overridden by `langN` | arg `2` prefix, arg `3` base, args `4+` further components | `posN` | Derived word → prefix/base/components |
| `etymon` | Packed `lang:` prefix, otherwise arg `1` | Packed references in numeric args `2+`; skip `:keyword` values | Inline `<pos:...>`; explicit fragments | Relation keyword plus referenced etymon/component |
| `inh+` | arg `2` | arg `3`; arg `4` can be alternate/inflected form | named `pos` as a soft filter | Inherited from source (display variant of `inh`) |
| `com` | arg `1`, overridden by `langN` | every component in args `2+` | `posN` | Compound → each component; arg `1` can differ from current entry language |
| `root` | arg `2` | **every** numeric arg `3+` | `idN` is usually sense/gloss metadata, not POS | Entry → each referenced root |
| `suf` | arg `1`, overridden by `langN` | arg `2` base, arg `3` suffix/clitic, args `4+` further components | `posN` | Derived word → base/suffix/components |
| `surf` | Normally arg `1`; if arg `1` starts `+` or `-`, arg `2` | Normally args `2+`; shifted form uses args `3+` | `posN` | Surface analysis → each component; retain leading modifier as edge subtype |
| `uder` | arg `2` | arg `3`; arg `4` can be an alternate/inflected form or stem | named `pos` as a soft filter | Undefined/uncertain derivation from source |
| `etymid` | none for a target word | none; arg `2` is an etymology-section ID/anchor | May help identify the current section | No target edge by itself |
| `doublet` | arg `1` | every numeric arg `2+` | `posN`; `#Etymology_2`/`#Etymology 2` fragment | `IRRELEVANT` lateral relation; reference only—no graph edge |
| `m-g` | none | none; arg `1` is meaning/gloss text | none | Metadata; no edge |
| `lit` | none | none; arg `1` is literal translation/gloss text | none | Metadata; no edge |
| `lbor` | arg `2` | arg `3`; arg `4` can be an alternate/inflected form | named `pos` as a soft filter | Learned borrowing from source |

## 4. Template-specific notes and worked references

### 4.1 `inh`, `inh+`, `der`, `bor`, `bor+`, `lbor`, and `uder`

These share the useful primary mapping:

```text
arg 1 = current/default language       (usually the source entry's lang_code)
arg 2 = referenced source lang_code
arg 3 = referenced source word
arg 4 = alternate/display/inflected form in many rows; secondary candidate only
arg 5 = gloss in many rows; not a word target
```

The `+` names are display variants; they do not change the primary lookup positions. `uder` marks an undefined or uncertain derivation, so preserve that lower-confidence relation type.

Examples verified against `entries`:

* `inh` on line 2731 (`the`, `en`): `{"1":"en", "2":"ine-pro", "3":"*só"}` → try `("ine-pro", "*só")` and `("ine-pro", "só")`; the latter finds line 1291465.
* `inh` on line 183191 (`shepherd`, `en`): `arg2="ang"`, `arg3="sċēaphierde"` → exact spelling misses, while the documented Old English diacritic fallback finds `("ang", "sceaphierde")`, line 7175228.
* `inh+` on line 20078 (`lemon`, `en`): `arg2="enm"`, `arg3="lymon"` → line 4142328.
* `lbor` on line 236170 (`emancipate`, `en`): `arg2="la"`, `arg3="ēmancipātus"` → Latin fallback `("la", "emancipatus")`, line 3442110. `t="liberated, emancipated"` is a gloss, not another target.
* `uder` on line 47374 (`vociferation`, `en`): `arg2="la"`, `arg3="vōciferātiō"` → Latin fallback `("la", "vociferatio")`, line 3212400.

Do not automatically promote arg `4` or arg `5` to a primary edge. Rows exist with an empty arg `3` and a value in arg `4`, but other rows use arg `4` for display text or an inflected form. Those cases need template-specific review or a lower-confidence secondary edge.

### 4.2 `cog` — IRRELEVANT lateral reference

**Registry status: `IRRELEVANT`.** Do not emit graph edges from `cog`. The mapping below documents the raw data for reference and possible later review only.

```text
arg 1 = cognate's lang_code
arg 2 = cognate's word
arg 3/4 = often empty or gloss/display text, not additional canonical targets
named t/tr/pos = gloss/transliteration/optional target POS metadata
```

For example, line 5178 (`clock`, `en`) has a row `{"1":"pt", "2":"choca", "3":"", "4":"cowbell"}`. The target is `("pt", "choca")`, not `cowbell`. The same source entry has many `cog` rows, so `(line_no, name)` is not a unique template-row key.

Reconstructions in `cog` are handled exactly as elsewhere: line 5178 also has `{"1":"gem-pro", "2":"*hlahjaną"}`, whose leading-`*`-removed lookup finds `("gem-pro", "hlahjaną")`, line 3183692.

### 4.3 `af`, `affix`, `suffix`, `suf`, `prefix`, `compound`, and `com`

These are component templates. Emit one candidate per component, not just one target per template row.

* `af` / `affix`: arg `1` is the default component language; args `2+` are base/affix/other components.
* `suffix` / `suf`: normally arg `2` is the base and arg `3` the suffix or clitic; args `4+` are additional components.
* `prefix`: normally arg `2` is the prefix and arg `3` the base; args `4+` are additional components.
* `compound` / `com`: args `2+` are all components. For `com`, arg `1` is particularly important: line 4082262 (`psicopompo`, `es`) has `arg1="grc"`, `arg2="ψυχή"`, `arg3="πομπός"`; the targets are Greek, not Spanish.
* `langN` overrides the default language for component N. Observed examples include `affix` line 19087 with `lang1="grc"` and `suffix` line 29550 with `lang1="de"`.
* `posN` belongs to component N and can help choose among homographs. Bare `pos` may describe the whole derived term instead; do not apply it to every component without checking.
* `tN`/`glossN`, `trN`, `altN`, `idN`, `inflN`, `nocat`, and `sort` are not canonical word arguments. Strip inline modifiers such as `<t:two>` before lookup.

Verified `af` example on line 385049 (`decubitus`, `la`):

```json
{"1":"la", "2":"dēcumbō", "3":"-tus", "t1":"to lie down", "id2":"action noun", "pos2":"action noun suffix"}
```

This yields two targets in Latin:

1. Base: `("la", "dēcumbō")`; the observed Latin diacritic fallback finds `("la", "decumbo")`, line 3151764 (`verb`).
2. Affix: `("la", "-tus")`; exact lookup finds lines 5099120–5099123, all `pos="suffix"` with different `etymology_number` values. `pos2="action noun suffix"` is descriptive and is not an exact `entries.pos` value.

Other useful checks:

* `suffix` line 489244 (`stoniness`, `en`): args `2="stony"`, `3="ness"` → `("en", "stony")` line 389834 and `("en", "ness")` line 351158. Also try the affix variant `("en", "-ness")` line 284504 when the intended target is the suffix; do not confuse it with the noun `ness`.
* `com` line 4082262 above → `("grc", "ψυχή")` line 439535 and `("grc", "πομπός")` line 1308265.
* `compound` line 26270 (`Yellowknife`, `en`): args `2="yellow"`, `3="knife"` → two English component candidates; `gloss1` and `gloss2` are not targets.

### 4.4 `root`

```text
arg 1 = current/default language
arg 2 = root language
arg 3, arg 4, arg 5, ... = one or more root words
```

Unlike the source templates above, later numeric arguments here are additional roots, not glosses. For line 304362 (`transcendental`, `en`):

```json
{"1":"en", "2":"ine-pro", "3":"*terh₂-", "4":"*skend-", "5":"*h₂el-", "id3":"grow"}
```

Generate three targets after the reconstruction fallback:

* `("ine-pro", "terh₂-")` → line 5009375;
* `("ine-pro", "skend-")` → line 10447600;
* `("ine-pro", "h₂el-")` → lines 5012944–5012946 (multiple etymology numbers).

`id3="grow"` is sense/gloss metadata, not a fourth word and not a POS filter.

### 4.5 `surf`

`surf` has two observed layouts:

```text
normal:          arg1 = language; args 2+ = components
modified:        arg1 = +suf / +pre / +clipping / ...; arg2 = language; args 3+ = components
```

The leading modifier is a relation/subtype label, not a word. For line 235785 (`deification`, `en`):

```json
{"1":"+suf", "2":"en", "3":"deify", "4":"ication", "alt1":"deif(y)", "nocat":"1"}
```

The component candidates are `("en", "deify")` (line 347534) and `("en", "ication")`; preserve `+suf` as the edge subtype. `alt1` is an alternate display form, not the canonical first component. Apply `langN` using the component ordinal after accounting for this shift.

### 4.6 `ety` and `etymon`: packed references

These templates need a parser rather than a fixed `arg2`/`arg3` mapping.

```text
arg 1 = current/default language
numeric args 2+ = derivation keywords and/or packed references
:keyword       = relation marker, e.g. :inh, :bor, :lbor, :af, :from
lang:word      = referenced entry in language lang
word           = referenced entry in the default language (arg 1)
<...>          = inline modifiers; <ety:...> can nest another derivation
```

For each packed reference, extract the language and word, parse inline `<pos:...>` as target-specific metadata, and recursively process nested `<ety:...>` expressions. The relation keyword preceding a reference should be stored as the edge type. Named `id`, `pos`, `text`, and `tree` on `etymon` can describe the current entry or display; do not blindly apply them to every packed target.

Verified examples:

* `etymon` line 27955 (`tak`, `csb`): `{"1":"csb", "2":":inh", "3":"sla-pro:*tako"}` → relation `inh`, target `("sla-pro", "*tako")` and fallback `("sla-pro", "tako")` line 4332584.
* `etymon` line 12148 (`drink`, `sv`): `{"1":"sv", "2":":bor", "3":"en:drink<id:noun>"}` → target `("en", "drink")`, with lines 12133 (`verb`, etymology 1) and 12134 (`noun`, etymology 2). `<id:noun>` is an inline identifier; it is not safe to treat it as an exact POS or etymology-number filter without a separate mapping.
* `ety` line 527620 (`nonmetallic`, `en`): `{"1":"en", "2":":af", "3":"non-<id:not>", "4":"metallic"}` → two same-language component candidates, `non-` and `metallic`; the derivation keyword is `:af`.

Nested example requiring recursive handling: line 360837 (`pelto`, `eo`) contains `en:pelt<ety:uder<la:pellis<t:skin>>>`. The outer reference is `("en", "pelt")`; the nested expression additionally references `("la", "pellis")` with relation `uder`. Do not flatten this into the literal string `pelt<ety:...>` or discard the nested edge.

### 4.7 `doublet` — IRRELEVANT lateral reference

**Registry status: `IRRELEVANT`.** Do not emit graph edges from `doublet`. The fragment and argument mapping below are reference documentation only.

```text
arg 1 = language of the doublet(s)
args 2+ = doublet words in that language
```

For line 37241 (`lynx`, `en`):

```json
{"1":"en", "2":"onza#Etymology_2", "3":"ounce#Etymology_2"}
```

Split the fragment from the word. The word candidates are `("en", "onza")` and `("en", "ounce")`; the explicit `#Etymology_2` fragment can be mapped to `etymology_number="2"`, selecting lines 1819819 and 255105 respectively. Also observe the space variant `#Etymology 2` in other rows. Without the fragment, both etymology 1 and 2 rows are returned and must remain ambiguous.

### 4.8 `METADATA` templates

These five templates have registry status `METADATA` and do not generate edges.

* `yesno`: observed args are display/logic values such as `{"1":"", "2":"i", "3":"I"}` or `{"1":"", "2":"p", "3":"P"}`. No word target.
* `glossary`: arg `1` is a label such as `Inherited`, `Derived`, `participle`, or `portmanteau`; no word target.
* `m-g`: arg `1` is meaning/gloss text such as `badly understood`; no word target.
* `lit`: arg `1` is a literal translation such as `holy water`; no word target.
* `etymid`: arg `1` is a language/section code and arg `2` is an etymology ID/anchor. For example, line 387610 (`natsi`, `fi`) has `{"1":"fi", "2":"hat"}`; `hat` is not a referenced English word. Use this row to help identify the current etymology section, not to create a target edge by itself.

These templates often occur alongside a real relation template (`inh`, `etymon`, etc.); use the companion row for the edge.

## 5. POS, IDs, and fragments: recommended disambiguation policy

1. Query `(lang_code, word)` and preserve every resulting `line_no`.
2. If an explicit fragment such as `#Etymology_2` exists, use it as an `etymology_number` candidate after verifying the fragment format.
3. If a target-specific `posN` or inline `<pos:...>` exists, compare it with `entries.pos` only when the value is canonical (`noun`, `verb`, `adj`, `root`, `suffix`, etc.). Values such as `action noun suffix`, `demonstrative pronoun`, and `bound apophonic form` need a separate label-to-POS mapping; use them as soft evidence meanwhile.
4. Do not automatically map `id`, `idN`, or `<id:...>` to `etymology_number`. They often identify a sense or etymology label, and the values do not consistently match the column.
5. If multiple rows remain, store all candidates or mark the reference ambiguous. Never silently choose the first row.

## 6. Resolution report to retain during graph construction

For every template reference, retain at least:

```text
source line_no, template name, raw args, relation/role,
raw target language, raw target word,
cleanup/fallback steps attempted,
matched target line_no(s), match count, ambiguity status,
unresolved reason (if any)
```

This makes later improvements—language aliases, diacritic rules, affix variants, and packed-parser fixes—auditable without re-reading the original dump.

## 7. Observed diacritic-folding candidates (separate follow-up)

The following target `lang_code` values had at least one collected-sample reference where the structural/exact candidate missed and an NFD combining-mark fold found an entry. This is an **observed candidate list, not an exhaustive language study and not a rule already applied to the database**. Counts from a small sample should not be treated as language-wide error rates.

| Target code | Observed raw argument → folded query | Verified example |
|---|---|---|
| `ang` | `sċēaphierde` → `sceaphierde` | `inh`, source line 183191 → target line 7175228. Also `þē` → `þe` on line 2731, with four target rows (219297–219300), so POS/etymology disambiguation is still needed. |
| `ar` | `حَسِين` → `حسين` | `uder`, source line 4088968 → target line 5257164. Arabic vowel marks are removed by the fold; retain exact matches first. |
| `be` | `но́вы` → `новы` | `cog`, source line 9227 → target line 468088. Also `бе́гчы` → `бегчы` on line 10965343 → line 7963401. |
| `bg` | `хру́скам` → `хрускам` | `surf`, source line 9342332 → target line 9071143. Also `вя́тър` → `вятър` on line 10934258 → line 549303. |
| `cv` | `ӑк` → `ак` | `suf`, source line 8935299 → target lines 571103/571104. **Review needed:** `ӑ` can be a distinct Chuvash letter, not merely a stress mark; folding may conflate words. |
| `goh` | `āno` → `ano` | `inh+`, source line 180969 → target lines 42699/42700. Also `gēr` → `ger` on line 566168 → lines 409436/409437. |
| `gmh` | `lūt` → `lut` | `etymon`, source line 452340 → target line 537654. |
| `he` | `עָלָיו הַשָּׁלוֹם` → `עליו השלום` | `bor`, source line 3308150 → target line 3308149. Hebrew vowel points are combining marks; review linguistic ambiguity before enabling. |
| `la` | `vōciferātiō` → `vociferatio` | `uder`, source line 47374 → target line 3212400. Also `dēcumbō` → `decumbo` on line 385049 → line 3151764, and `ēmancipātus` → `emancipatus` on line 236170 → line 3442110. |
| `lt` | `naũjas` → `naujas` | `cog`, source line 9227 → target line 1317808. Also `im̃ti` → `imti` on line 226652 → line 4709442. |
| `odt` | `wīf` → `wif` | `af`, source line 10329568 → target line 224655. |
| `ru` | `кавале́рия` → `кавалерия` | `cog`, source line 8667811 → target line 2274883. Also `моро́чить` → `морочить` on line 7017781 → line 6064443 and `у́гол` → `угол` on line 7302785 → line 1112339. |
| `sh` | `но̏в` → `нов` | `cog`, source line 9227 → target line 371291. Review the particular combining mark and possible homographs. |
| `syc` | `ܥܸܙܲܩܬܵܐ` → `ܥܙܩܬܐ` | `lbor`, source line 3883487 → target line 3883488. Syriac vowel points are removed; exact pointed forms should remain preferred. |
| `uk` | `Кири́ло` → `Кирило` | `bor`, source line 5317084 → target line 8998414. Also `інтерва́л` → `інтервал` on line 9827466 → line 8523963. |
| `yo` | `aládé` → `alade` | `compound`, source line 9213565 → target lines 6770269–6770272. Also `ùjì` → `uji` → line 2166643. Tone-mark folding can create substantial ambiguity. |

The sample did **not** show a verified intended-reference fold fallback for `ine-pro`, `gem-pro`, `sla-pro`, `grc`, or `sa`; their exact diacritics often occur in the stored entry titles. This is not evidence that those languages never need folding, but it is a reason not to enable a blanket rule.

A concrete warning against replacing exact matches with folded ones: on line 2731, the raw `cog` row referencing `grc` `ὁ` has exact article/pronoun matches, while folding it to `ο` finds a different character entry (line 198821). That `cog` row is itself `IRRELEVANT` and produces no edge; it is used here only to illustrate why exact and folded results must remain distinct and why the rule producing each candidate must be recorded.

## 8. Recommended implementation order

1. Join `etymology_templates` to `etymology_template_types` and process only `RELEVANT` names. Exclude `RARE`, `IRRELEVANT` (including `cog` and `doublet`), and `METADATA` rows from graph-edge generation. When scanning source entries, `entries.status = 'RELEVANT'` is the equivalent entry-level prefilter and enables the partial natural-key index.
2. Implement the fixed positional mappings for the source and component templates.
3. Add leading-`*` candidate generation and explicit fragment handling; test the reconstruction examples above.
4. Add `langN` overrides and the `surf` shifted layout.
5. Add a recursive packed-reference parser for `ety`/`etymon`.
6. Resolve exact matches and report ambiguity before adding any spelling fallback.
7. Add the language-specific diacritic rules from section 7 as a separately reviewed configuration, followed by affix variants and language-code aliases.
8. Only then deduplicate graph edges. The same relation can appear through multiple template rows (`ety`/`etymon`, `inh`/`inh+`, or repeated rows on one entry), so template-row count is not edge count.

## 9. Newly RELEVANT templates: mappings and worked references

The bottom-1% cumulative-coverage RARE rule (`template_types.py`, applied live by `migrate_template_types.py`) moved 128 names out of `RARE`. The 26 templates below are the top 25 by row count plus `clipping`; all are now `RELEVANT` in `etymology_template_types`. `build_edges.py extract_refs` still returns no refs for every one of them — the mappings in this section are the specification for adding that support, not code that already runs. Args schemas and 30-example samples per template: the "Newly RELEVANT templates" section of [`template_analysis.md`](template_analysis.md). All worked examples below were verified against the live `entries` table.

### 9.1 Mapping table

| Template | Target language | Target word argument(s) | Optional target disambiguation | Meaning / graph treatment |
|---|---|---|---|---|
| `blend` | arg `1`, overridden by `langN` | every component in args `2+` | `posN`; strip inline `<...>` | Blend → each source word |
| `com+` | arg `1`, overridden by `langN` | every component in args `2+`; strip inline `<t:...>`/`<pos:...>` | `posN` | Compound → each component (annotated display variant of `com`) |
| `confix` | arg `1` | arg `2` (prefix-like bound form), arg `3` (suffix-like), args `4+` further | `pos1`/`pos2` are meaning descriptions, not canonical POS | Word → each confix component; affix variants usually needed |
| `pre` | arg `1`, overridden by `langN` | arg `2` prefix, arg `3` base | `posN` | Derived word → prefix/base; arg `2` often carries a trailing hyphen |
| `calque` | arg `2` (source lang) | arg `3` (source word); args `4+` alternate/gloss | named `pos` as a soft filter | Calqued from source — same shape as `bor` |
| `der+` | arg `2` | arg `3`; arg `4` can be an alternate form | named `pos` as a soft filter | Derived from source (display variant of `der`) |
| `clipping` | arg `1` (source lang; can differ from the entry lang) | arg `2` (full form); absent in some rows | `t`/`tr` are gloss/transliteration | Clipped from the full form |
| `m+` | arg `1` | arg `2`; arg `3` can be an alternate form | `t`/`tr` metadata | Mention-style reference; relation type not encoded — review before enabling edges |
| `Han compound` | named `lang`, else the entry lang (observed zh) | component characters in args `1+` | `cN`/`ls` structural codes, `tN` glosses, `trN` readings — not targets | Character compound → each component character |
| `ko-etym-sino` | observed zh and ko both hit | hanja string in arg `1`, or characters in odd args | even args are glosses; strip `^`, `-`, `(hanja)` markers | Sino-Korean word → hanja source form(s) |
| `vi-etym-sino` | observed zh and vi both hit | han character string in arg `1` | arg `2` gloss, arg `3` reading, `hv` flag — metadata | Sino-Vietnamese word → han source form |
| `zh-l` | observed zh | arg `1` when it is a single character/form | arg `2` gloss/reading; dictionary names (說文) are not targets | Cited character/form — heterogeneous, needs review |
| `ja-r` | observed ja; rows appear on zh/ja/en/de/th/id entries | kanji form in arg `1`; strip `%` | arg `2` kana reading, arg `3` gloss — metadata | Japanese reading reference; lang assignment needs review |
| `och-l` | observed zh | arg `1` cited character; leading-`*` fallback applies | arg `2`/`gloss` glosses, `tr` reconstruction — metadata | Old Chinese character reference |
| `ltc-l` | observed zh | arg `1` han character (often the traditional form of the entry word) | `id` section/sense id — metadata | Middle Chinese character reference; watch self-references |
| `dercat` | none — args `2+` are ancestor **language codes**, not words | none | named `inh` (values "1"/"2"); semantics need review | Language-family chain metadata; no entry target |
| `nonlemma` | none | none — args always `{}` | none | Non-lemma form marker; no edge |
| `categorize` | none | none; arg `2` is a category name | none | Categorization metadata; no edge |
| `unk` | none | none; arg `1` is a lang code | `title` display flag | Unknown-etymology marker; no edge |
| `unc` | none | none; arg `1` is a lang code | arg `2` occasional display title | Uncertainty marker; no edge |
| `etydate` | none | none; arg `1` is a date/period string | `ref`/`refn` citations | Dating metadata; no edge |
| `internationalism` | none | none; arg `1` is a lang code | none | Internationalism marker — relation with no specific source word |
| `liushu` | none | none; arg `1` is a character-class code | `pron` Old Chinese pronunciation | Character-classification metadata; no edge |
| `lang` | arg `1` (low confidence) | arg `2` name/term — frequently not an entry word (verified miss) | none | Mentioned name/term; treat as unresolved by default |
| `wp` | none — external Wikipedia targets | none; arg `1` is an interwiki spec | none | Interwiki link metadata; no edge |
| `nv-prefix` | none | none; arg `1` is Navajo prefix position notation | none | Verb prefix-complex annotation; no edge |

### 9.2 Component-style: `blend`, `com+`, `confix`, `pre`

```text
blend:   arg1 = default lang; args 2+ = source words; langN overrides; tN/trN/glossN/altN/posN metadata
com+:    arg1 = default lang; args 2+ = components, possibly with inline <t:...>/<pos:...> annotations
confix:  arg1 = default lang; arg2 = prefix-like bound form; arg3 = suffix-like bound form; args 4+ further
pre:     arg1 = default lang; arg2 = prefix; arg3 = base (occasionally empty); langN overrides
```

These follow the component-template rules of section 4.3: one candidate per component, `langN` overrides by component ordinal, inline `<...>` modifiers stripped before lookup (section 2.1), affix hyphen variants as a separate fallback (section 2.3).

Verified examples:

* `blend` line 287374 (`gerrymander`, `en`): `{"1":"en", "2":"Gerry", "3":"salamander"}` → `("en","Gerry")` line 1352716 (`name`) and `("en","salamander")` lines 315463 (`noun`) / 315464 (`verb`) — keep all matches; POS disambiguation still needed.
* `com+` line 1878686 (`మడ్డుకత్తి`, `te`): `{"1":"te", "2":"మడ్డు", "3":"కత్తి"}` → `("te","కత్తి")` line 1320678 hits; `("te","మడ్డు")` misses — retain as unresolved (section 2.5), not "invalid".
* `com+` inline annotations: line 2325 (`millennium`, `la`): `{"1":"la", "2":"mīlle<t:thousand>", "3":"annīs<t:by years><pos:ablative plural of ...>"}` — the lookup forms are `mīlle` and `annīs`; the `<t:...>`/`<pos:...>` (which can themselves contain HTML) are metadata. Also line 150353 (`fruitcake`, `nl`) and line 201574 (`Hubschrauber`, `de`, with a fourth component `-er`).
* `pre` line 280657 (`nonexistent`, `en`): `{"1":"en", "2":"non-", "3":"existent"}` → `("en","non-")` lines 67491/67492 (`prefix`, etymology 1/2) and `("en","existent")` lines 223385/223386. Note `("en","non")` lines 18118/18119 is a different word (`adv`/`noun`) — the trailing hyphen in arg `2` matters (section 2.3).
* `confix` line 221535 (`necropsy`, `en`): `{"1":"en", "2":"necro", "3":"opsy"}` → `("en","necro")` lines 4167034/4167035 hit (as `verb`/`noun` — homograph caution: the intended target is the bound combining form); `("en","opsy")` and `("en","-necro-")` miss. Bound morphemes frequently miss; retain as unresolved rather than forcing variants.

### 9.3 Source-style: `calque`, `der+`, `clipping`, `m+`

```text
calque:   arg1 = current/target lang; arg2 = source lang; arg3 = source word; args 4+ = alternate/gloss; lit = literal gloss
der+:     arg1 = current lang; arg2 = source lang; arg3 = source word; arg4 = alternate form   (same shape as der, section 4.1)
clipping: arg1 = source lang (usually the entry lang, but not always); arg2 = full form; arg2 absent in some rows
m+:       arg1 = lang; arg2 = word; arg3 = alternate form (may carry a leading *); args 4+ = gloss
```

Verified examples:

* `calque` line 839383 (`rock oil`, `en`): `{"1":"en", "2":"la", "3":"petroleum", "lit":"rock oil"}` → `("la","petroleum")` line 128075. `lit` is the literal gloss, not another target. Also line 343614 (`feminazi`, `pt`): `{"1":"pt", "2":"en", "3":"feminazi"}` → `("en","feminazi")` lines 343610/343611.
* `der+` line 14730 (`twenty`, `hwc`): `{"1":"hwc", "2":"en", "3":"twenty"}` → `("en","twenty")` lines 14728 (`num`) / 14729 (`noun`). Line 372388 (`ey`, `non`): `{"1":"non", "2":"gem-pro", "3":"*aiwaz", "g":"m"}` → raw `("gem-pro","*aiwaz")` misses; the section 2.2 leading-`*` fallback `("gem-pro","aiwaz")` hits line 4373120. The reconstruction fallback applies unchanged.
* `clipping` line 164273 (`berg`, `en`): `{"1":"en", "2":"iceberg"}` → `("en","iceberg")` line 18376. Arg `1` can differ from the entry lang: line 76088 (`撈`, `zh`) has `{"1":"yue", "2":"撈鬆"}`. Some rows omit arg `2` entirely (e.g. `{"1":"en", "nocap":"1"}`) — no target then. Unresolved examples to retain: line 6067 (`hund`, `da`) `{"1":"da", "2":"hundredkroneseddel"}` → `("da","hundredkroneseddel")` misses; line 76088 → `("yue","撈鬆")` misses.
* `m+` line 13465 (`church`, `en`): `{"1":"grc", "2":"κυριακόν"}` → `("grc","κυριακόν")` lines 6076730 (`noun`) / 6076731 (`adj`). **Relation caveat:** `m+` is a mention-style template — the referenced form is mentioned in the etymology without an encoded relation keyword. Review whether its edges should be typed as derivation or as a weaker/lateral relation before enabling them in `build_edges.py`.

### 9.4 CJK character references: `Han compound`, `ko-etym-sino`, `vi-etym-sino`, `zh-l`, `ja-r`, `och-l`, `ltc-l`

Common rules for this family:

* Targets are single characters or character strings that frequently exist as entries under **several** lang codes (`zh`, `ko`, `ja`, `vi`, ...) — verified hits under multiple codes for the same string below. Retain all lang candidates, or apply a reviewed per-template lang rule; do not silently pick one.
* Many character entries are `IRRELEVANT`-status. Do not filter target lookups on `entries.status` (section 1) — a valid character target can be `IRRELEVANT`.
* Named args `cN`, `ls`, `tN`, `trN`, `tr`, `id`, `hv`, `rom`, `pos`, `gloss` are structural codes, glosses, or readings — metadata, not word targets.
* Same-string self-references occur (the entry word equals the referenced character); the `edges_no_self_loop` CHECK rejects source = target `line_no`, so such rows simply produce no edge.

Verified examples:

* `Han compound` line 55217 (`匿`, `zh`): `{"1":"匸", "2":"若", "c1":"s", "c2":"p", "ls":"psc"}` → `("zh","匸")` line 55167 (`character`, `IRRELEVANT`) and `("zh","若")` lines 109362–109365 (`character`, mixed status and etymology numbers). `c1`/`c2` are component classes (`s` = semantic, `p` = phonetic); `ls` is the layout-structure code; named `lang` overrides the language (observed `ja`); `alt1` is a variant character, `tN` component glosses, `trN` readings.
* `ko-etym-sino` has two observed layouts: (a) arg `1` = the whole hanja string; (b) alternating form+gloss pairs — odd args are hanja/hangul forms with markers (`^` independent word, `-` bound form, `(hanja)` annotation), even args are glosses. Line 832646 (`평화`, `ko`): `{"1":"平和"}` → `("zh","平和")` lines 476128–476130 **and** `("ko","平和")` line 476135 — both lang codes hit; retain both candidates. Pair layout example: `{"1":"女", "2":"female", "3":"性", "4":"sex"}` (entry `여성`), and `{"1":"^한국(韓國)", "2":"Korea", "3":"-어(語)", "4":"language", "suffix":"어 (語)"}` (entry `한국어`) — strip the `^`/`-`/`(...)` markers to get the referenced forms.
* `vi-etym-sino` line 797178 (`cùn`, `vi`): `{"1":"裙", "2":"", "3":"quần", "hv":"n"}` → `("zh","裙")` line 116703 (`RELEVANT`) and `("vi","裙")` line 116707 (`IRRELEVANT`). Arg `1` is the han source form; arg `2` its gloss; arg `3` the Sino-Vietnamese reading (metadata, not a separate target); `hv` the Hán-Việt flag.
* `zh-l` line 62777 (`夙`, `zh`): `{"1":"*月", "2":"moon"}` → raw `("zh","*月")` misses; the leading-`*` fallback `("zh","月")` hits line 17705. **Heterogeneous template:** arg `1` is observed as a single character (`行`, `用`, `囯`), a reconstruction (`*月`, `王*`), or a dictionary name (`說文`); arg `2` a gloss or reading (`moon`, `móa`, `king`). Only single-character/form arg `1` values are candidate targets; dictionary names are not. Needs review before enabling.
* `ja-r` line 221470 (`yen`, `en`): `{"1":"円", "2":"えん"}` → `("ja","円")` lines 44581–44584 (mixed POS/status) and `("zh","円")` line 44580. Arg `1` = kanji spelling, arg `2` = kana reading, arg `3` = optional gloss; `%` marks euphonic-change points in both (`参%入る` / `まい%.いる`) — strip before lookup. Rows appear on entries of several languages (zh, ja, en, de, th, id); the referenced form is Japanese in observed samples, but the target lang assignment needs review.
* `och-l` line 53176 (`冰`, `zh`): `{"1":"霙", "2":"snowflake"}` → `("zh","霙")` line 134409 (`character`, `RELEVANT`). Arg `1` = cited Old Chinese character/form (leading `*` possible, e.g. `*又`); arg `2`/`gloss` = gloss; `tr` = reconstruction (e.g. `*ʔah`); `id` = section id. Rows also appear on `my`, `th`, `ja`, `tl` entries — lang assignment needs review.
* `ltc-l` line 66082 (`實`, `ko`): `{"1":"實"}` → `("zh","實")` line 66079 (`character`, `RELEVANT`). Arg `1` is the referenced han character, often the traditional form of the entry word (`没` → `沒`); `id` is a section/sense id (`"2"`, `"1+2"`). Rows appear on `ko`, `ja`, `zh`, `th`, `vi`, `za` entries.

### 9.5 Language-chain metadata: `dercat`

Args `2+` are ancestor **language codes** forming a chain, not words — no `(lang, word)` target exists and chain values must never be queried as words. Arg `1` = current lang. The named `inh` arg (values `"1"`/`"2"`, present in ~40% of sampled rows) marks a position in the chain; its exact semantics need review.

Example: line 25468 (`góra`, `dsb`): `{"1":"dsb", "2":"ine-bsl-pro", "3":"ine-pro", "inh":"2"}` — chain dsb ← ine-bsl-pro ← ine-pro. Also line 195796 (`veg`, `nb`): `{"1":"nb", "2":"non", "3":"gem-pro", "4":"ine-pro"}` (no `inh`).

### 9.6 No-target templates (metadata)

These newly-`RELEVANT` names carry no word target; document them like the `METADATA` templates of section 4.8 and emit no edges. (Whether any should be re-classified `METADATA` in the registry is a separate curation decision.)

* `nonlemma`: args always `{}` (verified 26,286/26,286 rows) — marks inflected/non-lemma forms. No parameters, no target.
* `categorize`: arg `1` = lang code, arg `2` = category name. Line 53679 (`刑`, `zh`): `{"1":"zh", "2":"Han phono-semantic compounds"}`. Categorization metadata.
* `unk`: arg `1` = lang code only, plus `nocap`/`notext`/`title` display flags. Line 238754 (`rag`, `en`): `{"1":"en"}`. Unknown-etymology marker.
* `unc`: arg `1` = lang code; arg `2` occasionally the display title `"uncertain"`. Line 1519244 (`arrembare`, `it`): `{"1":"it", "2":"uncertain"}`. Uncertainty marker.
* `etydate`: arg `1` = date/period string (`"1397"`, `"14th century"`), arg `2` = optional second date, `ref`/`refn` = citation HTML. Line 168029 (`nos`, `zlw-opl`): `{"1":"1397"}`. Dating metadata.
* `internationalism`: arg `1` = lang code only. Line 18690 (`habitat`, `nl`): `{"1":"nl"}`. Marks words with no single source language — a relation with no specific target word.
* `liushu`: arg `1` = character-class code (`psc` = phono-semantic compound, `ic` = ideographic compound, `"2"`), `pron` = Old Chinese pronunciation (`"OC *mbraːɡ"`), `adj`/`nocap` flags. Line 50348 (`佰`, `zh`). Character-classification metadata.
* `lang`: arg `1` = lang code, arg `2` = mentioned name/term. Observed arg `2` values include person names (`"Mikhail Kalashnikov"` — verified miss as an `en` entry), reading labels (`"又音"`), and commentator names (`"李善"`). Treat arg `2` as unresolved by default; do not query it as a word without review.
* `wp`: arg `1` = interwiki spec — observed `"ja:ラン科"`, `"ja:"`, `"+ language (Mozambique)"`, `"Frost"`, `"+entiometer"`. External Wikipedia targets, not `entries` rows.
* `nv-prefix`: arg `1` = Navajo prefix position notation (`"si-3s-z"`, `"3s"`, `"3o"`, `"na-across"`), arg `2` occasional (`"a"`). Verb prefix-complex annotation, not word targets.
