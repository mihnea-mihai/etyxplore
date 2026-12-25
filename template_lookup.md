# Template arguments → `entries` lookup guide

## Scope and status

This guide covers the **25 most-used template names** in `etygraph.etymology_templates` (together 90.07% of the 6,509,434 template rows). It is based on the 30 examples per template in [`template_analysis.md`](template_analysis.md), followed by paired `args`/source-entry lookups against the live database.

It is a practical resolver guide, not a complete grammar for every Wiktionary template. The remaining 1,088 template names are currently `RARE` in `etymology_template_types` and are excluded unless separately reviewed. Arguments and mappings below are inferred from the observed data; unusual rows should be retained as unresolved references for review rather than silently discarded.

**Graph-filter rule:** the registry is authoritative. Only `RELEVANT` template types should generate graph edges. `cog` and `doublet` are `IRRELEVANT` lateral relationships; their lookup notes below are retained to explain the data, not to generate edges. `RARE` is assigned before lateral or metadata checks, so lateral variants outside the top 25 remain `RARE`.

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

### 4.8 `METADATA` templates in this top-25 set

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
