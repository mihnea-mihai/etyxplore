# Template usage analysis — etygraph.etymology_templates

Total rows: 6,509,434 · distinct template names: 1,113

For the argument-to-entry lookup mappings, normalization rules, and worked references derived from these samples, see [`template_lookup.md`](template_lookup.md). The authoritative graph filter is the `etymology_template_types` registry: `cog` and `doublet` are `IRRELEVANT` lateral relations, and `RARE` is assigned before all semantic checks.

## Most-used templates covering >=90% of all rows (cumulative)

| # | name | rows | cumulative share |
|---|------|------|------------------|
| 1 | `ety` | 1,752,987 | 26.93% |
| 2 | `cog` | 748,057 | 38.42% |
| 3 | `inh` | 578,003 | 47.30% |
| 4 | `der` | 506,689 | 55.09% |
| 5 | `af` | 327,634 | 60.12% |
| 6 | `bor` | 206,545 | 63.29% |
| 7 | `suffix` | 200,928 | 66.38% |
| 8 | `affix` | 172,989 | 69.04% |
| 9 | `yesno` | 163,617 | 71.55% |
| 10 | `bor+` | 161,229 | 74.03% |
| 11 | `glossary` | 155,389 | 76.41% |
| 12 | `compound` | 135,708 | 78.50% |
| 13 | `prefix` | 130,752 | 80.51% |
| 14 | `etymon` | 114,542 | 82.27% |
| 15 | `inh+` | 108,489 | 83.93% |
| 16 | `com` | 61,363 | 84.88% |
| 17 | `root` | 59,330 | 85.79% |
| 18 | `suf` | 38,720 | 86.38% |
| 19 | `surf` | 38,231 | 86.97% |
| 20 | `uder` | 37,754 | 87.55% |
| 21 | `etymid` | 37,446 | 88.12% |
| 22 | `doublet` | 36,215 | 88.68% |
| 23 | `m-g` | 32,906 | 89.19% |
| 24 | `lit` | 30,167 | 89.65% |
| 25 | `lbor` | 27,267 | 90.07% |

These 25 names cover 90.07% of all rows; the remaining 1,088 names share the bottom ~10%.

## All 25 templates above: args schema (inferred from 30 random examples each) + examples

### `ety` — 1,752,987 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "bg"
- `2`: str×17, present in 17/30, e.g. ":inh"
- `3`: str×17, present in 17/30, e.g. "cu:Павьлъ"
- `4`: str×12, present in 12/30, e.g. "metallic"
- `5`: str×1, present in 1/30, e.g. "lubić"
- `6`: str×1, present in 1/30, e.g. "-ek"
- `nl`: str×13, present in 13/30, e.g. "1"
- `text`: str×11, present in 11/30, e.g. ":grc"
- `tree`: str×12, present in 12/30, e.g. "1"

Examples (line_no: word [lang_code]):

```
510069:Павел [bg], 527620:nonmetallic [en], 1937961:somni [ca], 2253378:imigração [pt], 4205322:tarer [fr],
4486728:afazia [eo], 4907686:acetylieren [de], 5241801:شوكة [ary], 5378993:يعتزموا [ar], 5534947:techniciste
[fr], 6979585:ciemnolubek [pl], 7221865:saaf [jam], 8076745:śledczy [pl], 8573998:kilogram-forță [ro],
8656665:zagospodarowywać [pl], 8679660:wymijająco [pl], 8785481:Centrolew [pl], 8855657:Գինոսյան [hy],
10971239:تبكيا [ar], 10985981:أقضيتن [ar], 10997660:يرتعوا [ar], 11000022:استحاضا [ar], 11006088:يرإ [ar],
11019795:برطلتا [ar], 11025510:يتحولان [ar], 11035913:تقارصتا [ar], 11040078:يتناصان [ar], 11056085:تدفقان
[ar], 11080196:علفن [ar], 11096893:يمزق [ar]
```

### `cog` — 748,057 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "gl"
- `2`: str×29, present in 29/30, e.g. "-"
- `t`: str×4, present in 4/30, e.g. "new"
- `tr`: str×1, present in 1/30, e.g. "kuś"

Examples (line_no: word [lang_code]):

```
5178:clock [en], 9227:new [en], 146984:sweat [en], 226652:emo [la], 239453:sheen [en], 280003:सूनु [sa],
329495:Mark [de], 333108:Sonne [de], 500391:inti [aa], 1423229:กบ [th], 1927914:Electra [nl], 1975203:babine
[fr], 3542165:ຟ້າ [lo], 4199039:ჭალაკი [oge], 4308871:जीत [hi], 5426555:Backpfeifengesicht [de], 5594201:inday
[tsg], 6864669:yung [pdc], 7079228:અઘરણી [gu], 7163740:ꠞꠋ [syl], 7441586:оқытушы [kk], 7693349:ᡧᠠᠩᡤᡳᠶᠠᠨ [mnc],
7859806:אויפֿטאָן [yi], 7896074:hèrz [mhn], 8148692:khúšu [phl], 8667811:кавалерія [uk], 8904828:hälleflundra
[sv], 9979767:လျော့ [my], 10139865:løndom [da], 10718936:бөгу [kk]
```

### `inh` — 578,003 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×30, present in 30/30, e.g. "gem-pro"
- `3`: str×30, present in 30/30, e.g. "*sa"
- `4`: str×9, present in 9/30, e.g. "unctāre"
- `5`: str×7, present in 7/30, e.g. "you"
- `g`: str×5, present in 5/30, e.g. ""
- `g2`: str×5, present in 5/30, e.g. ""
- `g3`: str×5, present in 5/30, e.g. ""
- `id`: str×5, present in 5/30, e.g. ""
- `lit`: str×5, present in 5/30, e.g. ""
- `nocat`: str×5, present in 5/30, e.g. ""
- `pos`: str×5, present in 5/30, e.g. ""
- `sc`: str×5, present in 5/30, e.g. ""
- `sort`: str×5, present in 5/30, e.g. ""
- `t`: str×1, present in 1/30, e.g. "east"
- `tr`: str×5, present in 5/30, e.g. ""
- `ts`: str×5, present in 5/30, e.g. ""

Examples (line_no: word [lang_code]):

```
2731:the [en], 183191:shepherd [en], 196211:ira [fj], 358405:etu [yo], 505865:sinc [ang], 759016:untare [it],
773978:korr [kw], 862191:hua [haw], 979769:ther [gmq-mno], 982675:öz [gag], 2057565:ცხოველი [oge],
2443924:bator [sc], 2561977:legioen [nl], 2653195:težek [sl], 2653483:apropia [ro], 4890288:шама [mdf],
6480785:lasterlijk [nl], 6782502:isra [bno], 6800915:நாளை [ta], 6911148:Malkj [pdt], 7224010:koie [frr],
7355194:paccâđ [smn], 7595856:sarsicha [lad], 8578516:бари [xas], 8852671:alder- [en], 9050415:paskõ [vot],
9320908:þurʀijan [gmw-pro], 9754366:бойучы [alt], 10456849:ööst [frr], 10822093:perauk [poz-sml]
```

### `der` — 506,689 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×30, present in 30/30, e.g. "gem-pro"
- `3`: str×30, present in 30/30, e.g. "*rupjaną"
- `4`: str×6, present in 6/30, e.g. ""
- `5`: str×4, present in 4/30, e.g. "Albania"
- `t`: str×5, present in 5/30, e.g. ""

Examples (line_no: word [lang_code]):

```
175175:rip [en], 193024:stain [en], 220044:guy [en], 252001:Albanien [sv], 310503:mani [id], 329349:Mango
[lb], 531534:sıfır [tr], 561959:lanterne [nn], 626895:conformen [enm], 985443:technika [lt], 1335161:cylindre
[fr], 2462107:გია [ka], 3576800:𐀒𐀺 [gmy], 4068019:desloyauté [frm], 4087431:divèrs [nrf], 4635532:kartono
[eo], 5005965:duniawi [id], 5065085:eddik [nn], 5504659:ptisique [frm], 6123191:plécken [lb], 6592140:wilen
[dum], 6937218:Palestína [is], 7477945:McMullan [en], 8560974:Koekange [nl], 8654804:ŝiboleto [eo],
8901845:mańlay [kaa], 8907066:manikam [ms], 9273631:మహిషి [te], 9397153:ꦱꦭ [jv], 10961195:føkkings [nb]
```

### `af` — 327,634 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "la"
- `2`: str×30, present in 30/30, e.g. "dēcumbō"
- `3`: str×27, present in 27/30, e.g. "-tus"
- `4`: str×2, present in 2/30, e.g. "vän"
- `id2`: str×2, present in 2/30, e.g. "action noun"
- `id3`: str×1, present in 1/30, e.g. "friend"
- `nocat`: str×1, present in 1/30, e.g. "y"
- `pos2`: str×1, present in 1/30, e.g. "action noun suffix"
- `sort`: str×1, present in 1/30, e.g. "gleinn"
- `t1`: str×10, present in 10/30, e.g. "to lie down"
- `t2`: str×9, present in 9/30, e.g. "spear"
- `t3`: str×1, present in 1/30, e.g. "friend"

Examples (line_no: word [lang_code]):

```
385049:decubitus [la], 566168:Adalger [goh], 888281:δυναμικός [grc], 3931822:kardoskodások [hu],
3974120:obtend [en], 4198773:crosalt [ga], 4379034:нацеливать [ru], 5701001:варварство [ru], 6413817:hvorop
[da], 6907211:fraværende [nb], 7817174:asgleinn [sga], 8146441:သူစိမ်းတစ်ရံဆံ [my], 8345277:bokning [sv],
8453024:niekaip [lt], 8521707:hiilineutraalius [fi], 8604931:fnisete [nn], 8630983:অকালে [bn],
9035817:barndomsvän [sv], 9908635:'ykaraíba [tpw], 10277697:ἐνακόσιοι [grc], 10329568:Idiswif [odt],
10398865:xenoparity [en], 10516605:Attributsatz [de], 10577746:chipotier [fr], 10619586:anrongang [mak],
10753275:shké' [tcb], 10921806:sungkèi [mak], 10965343:выбегчы [be], 11012858:მაჩვენებელი [ka],
11120479:aʼlari-lariang [mak]
```

### `bor` — 206,545 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×30, present in 30/30, e.g. "de"
- `3`: str×30, present in 30/30, e.g. ""
- `4`: str×2, present in 2/30, e.g. "Ol-"
- `id`: str×2, present in 2/30, e.g. ""
- `tr`: str×1, present in 1/30, e.g. "'aláv hashalóm"

Examples (line_no: word [lang_code]):

```
131692:ol [en], 154161:Nikoleta [en], 247001:sto [izh], 270413:smuggle [en], 301961:RMB [mul], 521763:barytone
[en], 574781:मंगल [mr], 783567:polypus [la], 884261:vertikal [de], 961929:fasciste [fr], 1483966:tulium [ms],
1543156:nordo [io], 2304240:certificaat [nl], 2701956:flajoleto [io], 3279660:memoriter [en], 3308150:עליו
השלום [yi], 5317084:Kyrylo [en], 6128873:ウッドチャック [ja], 6847354:mukim [ms], 7392564:raunsoun [enm],
7433502:junyper [enm], 7568667:Tetreaultville [en], 7579934:cuttoe [en], 8083128:科沙林 [zh], 8758870:قشمير [ar],
8899301:ahku [urj-fin-pro], 8932308:фэтфобия [ru], 9048221:liittsõ [vot], 9673608:الکحل [ur],
9827466:אינטערוואַל [yi]
```

### `suffix` — 200,928 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×30, present in 30/30, e.g. "stony"
- `3`: str×30, present in 30/30, e.g. "ness"
- `alt1`: str×1, present in 1/30, e.g. "lasso-"
- `alt2`: str×1, present in 1/30, e.g. "yys"
- `id2`: str×4, present in 4/30, e.g. "causative"
- `nocat`: str×1, present in 1/30, e.g. "1"
- `t1`: str×3, present in 3/30, e.g. "deep"

Examples (line_no: word [lang_code]):

```
489244:stoniness [en], 557803:clapping [en], 965594:kansainvälisyys [fi], 1314556:lassota [fi],
1581874:differenziabile [it], 1946089:ruhtinaallisesti [fi], 2459032:ritrosità [it], 2592746:overthinker [en],
2757740:vävnad [sv], 3277258:befrielse [da], 3362212:refinedness [en], 3542188:messoil [gv], 3854829:devilkin
[en], 4007937:KKKer [en], 4058232:diupi [odt], 4108308:thighing [en], 4611583:acclaimeth [en],
5109393:porphyrous [en], 5151201:Kenyanness [en], 5191629:reism [en], 5340716:malavventurosamente [it],
6289559:presisere [nb], 6973150:గాత్రము [te], 7426002:posteriorward [en], 7936307:azzardopatia [it],
8393394:apogālevelevea [tkl], 9771949:କଟକି [or], 10675992:Mesaite [en], 10920884:нигерлік [kk],
10951432:dé'menen [pot]
```

### `affix` — 172,989 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "fi"
- `2`: str×30, present in 30/30, e.g. "savi"
- `3`: str×29, present in 29/30, e.g. "paakku"
- `4`: str×3, present in 3/30, e.g. "rätt"
- `alt1`: str×2, present in 2/30, e.g. "hopean"
- `alt2`: str×1, present in 1/30, e.g. "-ähtää"
- `id2`: str×1, present in 1/30, e.g. "suit"
- `infl1`: str×2, present in 2/30, e.g. "gen"
- `lit`: str×1, present in 1/30, e.g. "descendant of Maculis"
- `nocat`: str×5, present in 5/30, e.g. "y"
- `pos2`: str×2, present in 2/30, e.g. "possessive suffix"
- `t1`: str×3, present in 3/30, e.g. "men"
- `t2`: str×1, present in 1/30, e.g. "area"
- `t3`: str×1, present in 1/30, e.g. "right"

Examples (line_no: word [lang_code]):

```
1585950:savipaakku [fi], 1793200:եղանակ [xcl], 1806292:legmocsarasabb [hu], 2261766:utstrekning [nn],
2368787:allemansrätt [sv], 3631822:penkvilksite [en], 4862767:programja [hu], 5494189:bemutatásával [hu],
7099089:hopeanvalkoinen [fi], 7113913:unsurmountability [en], 7221222:läpsähtää [fi], 7363066:ennätysmäisesti
[fi], 7400332:pistetodennäköisyysfunkt… [fi], 7427499:katvealue [fi], 7472583:tutkimusaineisto [fi],
7556983:jatulinpatsas [fi], 7733525:halról [hu], 7862003:nonconfirmation [en], 7934985:kerrossammal [fi],
7937755:üdítő [hu], 7949794:kulkuneuvoteollisuus [fi], 8014432:lässyttäminen [fi], 8101276:caricaturise [en],
8270769:pihakoira [fi], 8335923:ulosmeno [fi], 9171207:tartarikastike [fi], 10012530:iskuenergia [fi],
10261362:parametrointi [fi], 10267378:tyylipuku [fi], 10951403:Maculevičius [lt]
```

### `yesno` — 163,617 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. ""
- `2`: str×30, present in 30/30, e.g. "p"
- `3`: str×30, present in 30/30, e.g. "P"

Examples (line_no: word [lang_code]):

```
95447:症 [zh], 188601:padre [es], 213687:fresco [it], 246262:logo [roa-opt], 259410:aglio [nap], 338836:huile
[fr], 441924:љубав [sh], 801007:сквозь [ru], 1044916:Tedoxe [ee], 1144542:Οἰδίπους [grc], 1210929:sataa kuin
saavista kaat… [fi], 1322383:𐎛 [uga], 1976338:էժան [hy], 2182962:babbaluci [scn], 2371296:mešati [sh],
3887572:ghjucà [co], 4311058:bljesak [sh], 5004191:evetide [en], 5520661:Alfredo Wagner [pt], 7251732:faire
tout un foin de [fr], 7386529:szczeć [pl], 8951793:ꦱꦼꦩꦪ [jv], 9165703:ތަވާ [dv], 9221788:Sirang Lupa [tl],
9847313:de locos [es], 10077484:kalimataʼ [mak], 10098744:ܚܪܙ [aii], 10500660:alheação [pt], 10676493:ere
fynger [enm], 10682382:𢴑 [vi]
```

### `bor+` — 161,229 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "et"
- `2`: str×30, present in 30/30, e.g. "fr"
- `3`: str×29, present in 29/30, e.g. "masque"
- `4`: str×1, present in 1/30, e.g. ""
- `5`: str×1, present in 1/30, e.g. "rolled sheet of tobacco"
- `nocap`: str×1, present in 1/30, e.g. "1"
- `t`: str×1, present in 1/30, e.g. ""
- `tr`: str×2, present in 2/30, e.g. "bīr"

Examples (line_no: word [lang_code]):

```
49870:mask [et], 222845:sino [es], 244928:diagram [id], 695865:بیر [ur], 865075:foudroyant [de],
1144140:tekstil [tr], 2154565:kiti [ln], 2165416:wilaya [en], 4176372:Kamsa [en], 4335030:టోక్యో [te],
4562163:Quinnat [de], 5152297:prädial [de], 6497506:parik [az], 6519727:विशिष्ट [mr], 7741509:rekayasa [id],
7970955:ظالم [fa], 8260528:adang [id], 8326531:ചാരൻ [ml], 8710246:ജയിൽ [ml], 8719335:strychnina [pl],
8903120:கரம் [ta], 8937312:Villa Mercedes [en], 9000371:tsifteteli [en], 9296767:Urquijo [en], 9841177:g·ilèt
[frp], 10441294:andulyo [tl], 10565267:ยูเรนัส [th], 10752132:Archemachus [en], 10788186:אלל [he],
10925551:अधिपती [mr]
```

### `glossary` — 155,389 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "Inherited"
- `2`: str×1, present in 1/30, e.g. "Derived"

Examples (line_no: word [lang_code]):

```
20225:om [ruo], 159649:main [ms], 185772:appropriate [en], 258205:ora [it], 306357:quesadilla [es],
1243319:-ivano [it], 1479134:kupować [hsb], 1518418:उदात्त [sa], 2334848:wip [jam], 2518031:нежный [ru],
2759050:просо [sh], 4347470:yeşim [tr], 4670764:крајина [sh], 4784317:πλοῖον [grc], 5716728:พื้น [th],
6378103:הטביע [he], 7000178:চাকা [as], 7348389:mbushi [bem], 7430041:սրտանց [hy], 8785894:റൊക്കം [ml],
8931734:قیصراق [ota], 8969606:corredís [ca], 9129373:ಸಾವು [tcy], 10031230:smittkoppsepidemi [sv],
10248216:heteronorm [sv], 10286484:yorugʻ [uz], 10289173:SEAmonkey [en], 10362437:полꙑмѧ [zle-ono],
10503725:vurğusı [slr], 10746033:dazmol [uz]
```

### `compound` — 135,708 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×30, present in 30/30, e.g. "yellow"
- `3`: str×29, present in 29/30, e.g. "knife"
- `4`: str×3, present in 3/30, e.g. "Braten"
- `alt1`: str×2, present in 2/30, e.g. "で"
- `gloss1`: str×3, present in 3/30, e.g. "a colour like that of copper"
- `gloss2`: str×2, present in 2/30, e.g. "a tool prominently made, used, owned, and traded, by the T…
- `lit`: str×1, present in 1/30, e.g. "father in the house"
- `nocat`: str×1, present in 1/30, e.g. "1"
- `pos`: str×2, present in 2/30, e.g. "noun"
- `pos1`: str×1, present in 1/30, e.g. "bound apophonic form"
- `sort`: str×1, present in 1/30, e.g. "たもつ"
- `t1`: str×13, present in 13/30, e.g. "hand"
- `t2`: str×12, present in 12/30, e.g. "to hold"
- `t3`: str×2, present in 2/30, e.g. "shade, shadow"
- `tr1`: str×2, present in 2/30, e.g. "de"
- `tr2`: str×2, present in 2/30, e.g. "suru"

Examples (line_no: word [lang_code]):

```
26270:Yellowknife [en], 44672:です [ja], 476374:保つ [ja], 887948:fleabag [en], 1202069:openbloeien [nl],
1343889:hóvirág [hu], 1432766:걸음걸이 [ko], 2016967:cipzár [hu], 3511234:Dienvidamerika [lv],
3683232:muisaanwijzer [nl], 4141699:చీకటివెలుగులు [te], 4162922:catecholborane [en], 4245442:mꜣ-ḥḏ [egy],
4298026:anjing sabun [ms], 4903362:gunrack [en], 5333372:methylpurine [en], 5620358:Ostpolitik [de],
6772361:ribodeoxyvirus [en], 6957327:gasbeving [nl], 7020552:nosepin [en], 7042539:kuningataräiti [fi],
7324517:umkhwenyana [zu], 7624260:dofi [cy], 7903691:speedbooster [en], 8259258:ནང་བཞིན [bo],
9031066:Schweinsbraten [de], 9213565:Aladegbuji [yo], 9374329:schildzaad [nl], 10544275:kinungpu [njo-jgl],
10577761:Treuepflicht [de]
```

### `prefix` — 130,752 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "it"
- `2`: str×30, present in 30/30, e.g. "sopra"
- `3`: str×30, present in 30/30, e.g. "aggiunta"
- `t2`: str×1, present in 1/30, e.g. "Proterozoic"

Examples (line_no: word [lang_code]):

```
1055138:sopraggiunta [it], 2021138:superhappo [fi], 2248430:apoaequorin [en], 2249644:nonphilosophical [en],
2395746:завидјети [sh], 2732356:midpiece [en], 3595091:micropaleontologist [en], 4023959:incomposed [en],
4090796:prosocialist [en], 4103463:unspurred [en], 4311272:intraduct [en], 4398311:pseudorationalism [en],
5016161:epicoprostanol [en], 6066516:intervertex [en], 6106157:Mesoproterozoikum [de], 6447151:unperpetual
[en], 6457912:werehorse [en], 7014063:dehydroecdysone [en], 7367447:radiodetector [en], 7438545:postocclusion
[en], 7579917:socioevaluative [en], 7690351:deoxyheptose [en], 8114214:вънимати [cu], 8219711:subnitrophilous
[en], 8407094:unisexed [en], 8418866:berbisban [id], 8966202:reconfound [en], 9042670:perhati [id],
9892646:pre-position [en], 10202625:microprofile [en]
```

### `etymon` — 114,542 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "sv"
- `2`: str×30, present in 30/30, e.g. ":bor"
- `3`: str×29, present in 29/30, e.g. "en:drink<id:noun>"
- `4`: str×10, present in 10/30, e.g. "convolution"
- `5`: str×2, present in 2/30, e.g. "de:Krem"
- `6`: str×1, present in 1/30, e.g. "it:crema"
- `7`: str×1, present in 1/30, e.g. "pl:krem"
- `8`: str×1, present in 1/30, e.g. "ru:крем"
- `id`: str×12, present in 12/30, e.g. "so"
- `pos`: str×2, present in 2/30, e.g. "root"
- `text`: str×16, present in 16/30, e.g. "+"
- `tree`: str×17, present in 17/30, e.g. "+"

Examples (line_no: word [lang_code]):

```
12148:drink [sv], 27955:tak [csb], 38513:doctor [ast], 150920:slave [en], 279862:-ment [en], 425042:broþor
[ang], 452340:laut [hrx], 786782:deconvolution [en], 853155:kremo [eo], 1054398:funga [sw],
1979691:nondimensional [en], 2249716:nonphotographic [en], 3541572:drem [enm], 4666179:olni [sla-pro],
4963019:antispirituality [en], 5090010:urucum [pt], 5271863:جوز [ar], 5626582:gliek [stq], 6419518:mértis
[ine-pro], 6839614:চৰ্বত [as], 7239321:pseudofluorescent [en], 8505200:ksãżëc [zlw-slv], 8907800:extrarhythmic
[en], 9710284:ænige [ang], 10037252:𑀚𑀁𑀕𑀫 [pra], 10129452:प्रतीक्ष् [sa], 10467168:mneh₂- [ine-pro],
10628752:شیردار [ota], 10665686:bałaguła [pl], 10701028:𒆠𒅖𒉡𒊻𒍣 [hit]
```

### `inh+` — 108,489 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "ovd"
- `2`: str×30, present in 30/30, e.g. "non"
- `3`: str×29, present in 29/30, e.g. "þar"
- `4`: str×5, present in 5/30, e.g. "apputāre"
- `5`: str×2, present in 2/30, e.g. "to prepare"
- `sc`: str×1, present in 1/30, e.g. "Phlv"
- `t`: str×5, present in 5/30, e.g. "to judge"
- `tr`: str×2, present in 2/30, e.g. "šylyn'"
- `ts`: str×1, present in 1/30, e.g. "šīrēn"

Examples (line_no: word [lang_code]):

```
13229:dar [ovd], 20078:lemon [en], 180969:ane [gmh], 211940:tot [ca], 434109:knie [gmh], 587585:apodar [es],
779811:ais [fr], 864828:súla [is], 886448:شیرین [fa], 2629523:kolebati [sh], 3528731:zemrzeć [pl],
4245379:baesteiro [roa-opt], 4340692:раме [sh], 5218185:tvrz [zlw-ocs], 6831844:বাছা [bn], 6836048:কাহিনী
[as], 6861113:harnero [es], 7012225:সাজ [as], 7098015:আপী [as], 7136320:শৰালি [as], 7413515:ज्येष्ठ [sa],
7637410:bowek [kyj], 7706986:മരുന്ന് [ml], 7836557:сұғу [kk], 8092056:berak [id], 8300007:sattama [pi],
8411209:аьтта [inh], 9081227:ибозӣ [tg], 9836167:iyut [tsg], 10490619:nkumu [bni]
```

### `com` — 61,363 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "ko"
- `2`: str×30, present in 30/30, e.g. "검은"
- `3`: str×30, present in 30/30, e.g. "머리"
- `4`: str×2, present in 2/30, e.g. "흰죽지"
- `5`: str×1, present in 1/30, e.g. "を"
- `6`: str×1, present in 1/30, e.g. "当てる"
- `nocat`: str×3, present in 3/30, e.g. "1"
- `t1`: str×13, present in 13/30, e.g. "black"
- `t2`: str×12, present in 12/30, e.g. "head"
- `t3`: str×1, present in 1/30, e.g. "pochard"

Examples (line_no: word [lang_code]):

```
814823:검은머리흰죽지 [ko], 1062202:Schlächter [de], 2464533:ແຜ່ນດິນໄຫວ [lo], 4082262:psicopompo [es], 4167775:surdeg
[sv], 4317514:Ges-duuri [fi], 4934497:white-haired [en], 6739989:กินแกลบ [th], 7101754:ཧར་པོ [bo],
7314748:ไหวพริบ [th], 7791761:คู่พิพาท [th], 7864212:mittelschmerz [en], 8012955:胸に手を当てる [ja],
8049316:viisitoistavuotias [fi], 8430318:ត្រឹមតែ [km], 8440108:ទឹកជំនន់ [km], 8705290:viðskiptabann [is],
8771892:Luxuszug [de], 8814864:sông Cái [vi], 9680257:પિયર [gu], 9787836:കളിയാട്ടം [ml], 9825915:passive-
dependent [en], 9891913:tidymbwlatend [ang], 9966988:sotacopa [ca], 9975809:ท่าที [th], 9994547:sinar bumi
[id], 9998854:Töökmuun [frr], 10223701:malerforretning [da], 10585219:Schlopmeddel [pdt], 10740271:토스트기 [ko]
```

### `root` — 59,330 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "ang"
- `2`: str×30, present in 30/30, e.g. "ine-pro"
- `3`: str×30, present in 30/30, e.g. "*dʰeh₁-"
- `4`: str×2, present in 2/30, e.g. "*skend-"
- `5`: str×1, present in 1/30, e.g. "*h₂el-"
- `id`: str×3, present in 3/30, e.g. "dress"
- `id3`: str×1, present in 1/30, e.g. "grow"

Examples (line_no: word [lang_code]):

```
171222:dom [ang], 194068:ready [en], 293849:vestment [en], 304362:transcendental [en], 324102:Budda [it],
374644:lesa [non], 409776:truffle [en], 479915:kil [nl], 534447:Taufe [de], 536806:Stille [de], 1252541:удача
[uk], 1351939:пожар [ru], 2572108:schene [enm], 2759344:ceveo [la], 3401656:nundinae [la], 4070461:Antidot
[de], 5089671:qibli [en], 5531160:sivъ [sla-pro], 7787635:haimanē [gem-pro], 8013172:әзір [kk],
8671934:क्रोष्टृ [sa], 8759155:பாதி [ta], 9132858:ihtimam [tr], 9786089:naqliyat [crh], 9838721:dowam [tk],
9847942:şahsy [tk], 9924483:ਸੂਹਾ [pa], 10259276:متحصل [ota], 10744825:заммә [tt], 10941060:bledningstynning
[nb]
```

### `suf` — 38,720 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "fi"
- `2`: str×30, present in 30/30, e.g. "mennä pois"
- `3`: str×30, present in 30/30, e.g. "o"
- `alt1`: str×2, present in 2/30, e.g. "hat(e)"
- `alt2`: str×1, present in 1/30, e.g. "yk"
- `id2`: str×2, present in 2/30, e.g. ""
- `nocat`: str×1, present in 1/30, e.g. ""
- `pos1`: str×1, present in 1/30, e.g. ""
- `pos2`: str×2, present in 2/30, e.g. "enclitic reflexive pronoun"
- `t1`: str×5, present in 5/30, e.g. "to train"
- `t2`: str×1, present in 1/30, e.g. ""
- `tr2`: str×1, present in 1/30, e.g. ""

Examples (line_no: word [lang_code]):

```
877044:poismeno [fi], 1310968:allenarsi [it], 3742592:hatable [en], 3950588:phalangerid [en],
4254035:కుక్కుటము [te], 5022156:borstvinnig [nl], 6287624:यति [sa], 6445003:fremføring [da], 7267437:Pornainen
[fi], 7634863:eufonisch [nl], 7668514:macroevolutionist [en], 7765338:Meldrewish [en], 8059993:tocynnau [cy],
8138723:эрешле [cv], 8621651:multilingualness [en], 8935299:авӑк [cv], 9010795:paganishly [en],
9088241:terracework [en], 9287792:Valkeinen [fi], 9690372:pooplike [en], 9810445:işanç [crh],
10183936:беларусча [ky], 10224241:televisualize [en], 10307550:kelmys [kw], 10368001:rousement [en],
10375386:tarmėtyra [lt], 10413858:bryjys [kw], 10490140:euthyk [kw], 10678445:Naupactian [en],
10740494:hængning [da]
```

### `surf` — 38,231 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×30, present in 30/30, e.g. "in-"
- `3`: str×30, present in 30/30, e.g. "famous"
- `4`: str×4, present in 4/30, e.g. "ication"
- `5`: str×1, present in 1/30, e.g. "-ный"
- `alt1`: str×2, present in 2/30, e.g. "deif(y)"
- `alt2`: str×1, present in 1/30, e.g. "cron(o-)"
- `gloss1`: str×1, present in 1/30, e.g. "one"
- `nocap`: str×1, present in 1/30, e.g. "1"
- `nocat`: str×1, present in 1/30, e.g. "1"
- `t1`: str×6, present in 6/30, e.g. "reversal"
- `t2`: str×3, present in 3/30, e.g. "time"
- `t3`: str×2, present in 2/30, e.g. "-ism"
- `tr1`: str×2, present in 2/30, e.g. "sabr"
- `tr2`: str×2, present in 2/30, e.g. "kardan"

Examples (line_no: word [lang_code]):

```
153050:infamous [en], 218187:relation [en], 235785:deification [en], 428601:impossibility [en], 1150653:Judean
[en], 1236857:صبر کردن [fa], 1333363:anacronismo [it], 1510275:reupholstering [en], 2034369:Lusitanian [en],
3167097:aonaran [gd], 4082472:tȧnceryn [wym], 4670788:країна [rsk], 6663134:wesele [pl], 7302785:краеугольный
[ru], 8019007:BookTube [en], 8058111:швидко [rsk], 8885213:Montmartrois [en], 9115531:বিলাতি [bn],
9313231:גאוגרפיה [he], 9342332:хрущял [bg], 9950676:εύπορος [el], 10052520:kovarьnъ [sla-pro],
10099468:εταιρικός [el], 10329877:بیتیلماک [chg], 10499445:sabun tozu [tr], 10541973:kotidlo [sla-pro],
10620009:вроцлавский [ru], 10681048:हितैषिता [hi], 10825694:रद्दी [mr], 10934258:ветрец [bg]
```

### `uder` — 37,754 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×30, present in 30/30, e.g. "la"
- `3`: str×30, present in 30/30, e.g. "vōciferātiō"
- `4`: str×7, present in 7/30, e.g. ""
- `5`: str×5, present in 5/30, e.g. "color"
- `tr`: str×1, present in 1/30, e.g. "Miáolì"

Examples (line_no: word [lang_code]):

```
47374:vociferation [en], 238594:poussette [en], 243707:perigee [en], 260236:dichromatic [en], 279116:canine
[en], 389005:protestation [en], 863649:intuizione [it], 1047655:να [el], 1112315:gri [nrf], 1154381:kobalt
[ms], 1203080:adottivo [it], 1219422:megacosm [en], 1508828:merveille [fr], 2184480:grex name [en],
2744624:vamzer [hu], 3382390:elæon [en], 3615512:decree arbitral [en], 4006476:seah [en], 4088968:حسین [ur],
4089918:կողմանոց [hy], 4130815:శుభవార్త [te], 4233588:théosophe [fr], 4354304:gifl'ye [nrf], 4431419:նկուղ
[xcl], 4645946:ճշմարիտ [hy], 4677143:Miaoli [en], 4825798:Liao [en], 5918200:decarchy [en], 6116013:dinergate
[en], 6392575:దైత్యుడు [te]
```

### `etymid` — 37,446 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "fi"
- `2`: str×30, present in 30/30, e.g. "hat"

Examples (line_no: word [lang_code]):

```
387610:natsi [fi], 874438:뉴 [ko-ear], 1326562:실시 [ko], 1522906:𒅗 [sux], 1859463:đàn [vi], 5535997:덕 [ko],
6084889:hướng ngoại [vi], 6775190:방화 [ko], 6862154:침입 [ko], 7253555:비행기록장치 [ko], 7353186:thượng lưu [vi],
7559527:불상 [ko], 7601159:đa tình [vi], 7933843:대풍 [jje], 7961019:địa lôi [vi], 8351917:극적 [ko], 8473942:보호무역
[ko], 8558535:철학자 [ko], 8968291:초등학생 [ko], 8979100:이변 [ko], 9130893:phi toàn cầu hoá [vi], 9139518:vō [liv],
9155493:지연 [ko], 9805600:성조기 [ko], 9823006:tuyến tính [vi], 9972339:부관 [ko], 10311929:nihëlàchi [unm],
10590234:립춘 [ko], 10651980:소동 [ko], 10925979:khün [yim]
```

### `doublet` — 36,215 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×30, present in 30/30, e.g. "cementum"
- `3`: str×8, present in 8/30, e.g. "ounce#Etymology_2"
- `4`: str×2, present in 2/30, e.g. "charkha"
- `5`: str×2, present in 2/30, e.g. "chukker"
- `6`: str×1, present in 1/30, e.g. "cycle"
- `7`: str×1, present in 1/30, e.g. "cyclus"
- `8`: str×1, present in 1/30, e.g. "wheel"
- `nocap`: str×3, present in 3/30, e.g. "1"
- `notext`: str×3, present in 3/30, e.g. "1"
- `t1`: str×1, present in 1/30, e.g. "to arrive, reach, come to hand"

Examples (line_no: word [lang_code]):

```
35992:cement [en], 37241:lynx [en], 44749:menu [it], 148808:mania [it], 151594:Rome [en], 191690:kike [en],
193380:antique [en], 193721:terra [la], 202069:pile [en], 226722:delight [en], 229630:ere [tl], 230810:keno
[eo], 313152:vago [pt], 401907:litchi [en], 489906:griddle [en], 1542781:-és [es], 2079201:culantro [en],
4710963:fumigar [ca], 4931851:kakla [urj-fin-pro], 5051162:Jeju [en], 5446739:पिपासा [hi], 5873126:Antón [es],
6108670:ходячий [ru], 6462408:Ashoka [en], 7017781:мрачить [ru], 7023265:Labut [pl], 7569157:mostajo [es],
7692392:Povh [en], 9073464:ਦੋਸ਼ੀ [pa], 10932282:ਔੜਨਾ [pa]
```

### `m-g` — 32,906 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "[some] of everything and then some"

Examples (line_no: word [lang_code]):

```
800591:van alles en nog wat [nl], 854055:mal-entendido [pt], 857737:хоть убей [ru], 1470173:hafa bein í nefinu
[is], 2072277:Wielki Post [pl], 2640610:suho meso [sh], 3664689:jak się masz [pl], 4351093:ferhuz [gem-pro],
6070301:Minha Casa, Minha Vida [pt], 7242645:à la louche [fr], 7745872:open rug [nl], 8191919:pause pipi [fr],
8212888:dare il via [it], 9107612:en l'absence de [fr], 9112642:sa lalong madaling panah… [tl], 9114593:en
Belén [es], 9147182:el lobo muere lobo [es], 9223918:Pasong Inchic [tl], 9380436:alte sfere [it],
9703176:andare a sentir cantare … [it], 9752668:coś tam [pl], 9826657:al diavolo [it], 9884308:do jizbë [csb],
9939038:paarse morgenster [nl], 10169765:Dąbrowa Chełmińska [pl], 10200580:stuk voor stuk [nl],
10543972:єлефантова косц [rsk], 10574912:hihi levei vantagem [pt], 10905509:qʼuluqʼeya [tfn],
11114519:ağırayaqlı [az]
```

### `lit` — 30,167 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "without the cat, it’s freedom to the mice"

Examples (line_no: word [lang_code]):

```
467304:без кота мышам раздолье [ru], 1562354:wie geht es Ihnen [de], 3636121:po prostu [pl], 5144465:llevarse
como el perro y… [es], 5316886:dweilen met de kraan open [nl], 5521254:Capão Alto [pt], 6067446:em bom
português [pt], 6954794:Niemiec płakał, jak sprz… [pl], 8288835:quarto crescente [pt], 8561045:makagisig
pitaka [ceb], 8689795:sabreden derviş muradına… [tr], 8805670:tem caroço nesse angu [pt], 8885245:droga wolna
[pl], 8933013:pour bien faire [fr], 8947693:cum îți așterni, așa dor… [ro], 9139228:käydä ohraisesti [fi],
9147184:en el último momento [es], 9209168:nie ma przebacz [pl], 9349074:skoki narciarskie [pl],
9400633:Ustronie Morskie [pl], 9567306:zapuszczać korzenie [pl], 9653903:пойти на попятную [ru], 9841295:haber
llugar a [ast], 9859806:露草 [ja], 9880309:trattare con i guanti [it], 9896197:笄石菖 [ja], 10149320:czarny zwierz
[pl], 10169821:Dąbrowa Wielka [pl], 10479120:σίκυος ἄγριος [grc], 10563120:gwadn aradr [cy]
```

### `lbor` — 27,267 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "de"
- `2`: str×30, present in 30/30, e.g. "grc"
- `3`: str×30, present in 30/30, e.g. "Πύθων"
- `4`: str×8, present in 8/30, e.g. ""
- `5`: str×3, present in 3/30, e.g. "crab"
- `nocap`: str×2, present in 2/30, e.g. "1"
- `notext`: str×1, present in 1/30, e.g. "1"
- `t`: str×1, present in 1/30, e.g. "liberated, emancipated"
- `tr`: str×3, present in 3/30, e.g. "ʿezzaqtā"

Examples (line_no: word [lang_code]):

```
157569:Python [de], 236170:emancipate [en], 324335:Cancer [en], 529575:décoller [fr], 1305178:dement [ca],
1352017:rupestre [ca], 1851303:króm [is], 1988897:fabliau [en], 2133291:խուռն [hy], 2765977:জন্য [bn],
3883487:ܥܙܩܬܐ [aii], 5018694:metonímia [pt], 5624181:जनता [hi], 5694953:उपाय [ne], 6827037:gizi [id],
7163660:ニオベー [ja], 7515656:ανάρρωση [el], 7823989:ⴽ [zgh], 8317073:varicós [ca], 8779034:প্রিয় [bn],
8820655:মহাপুরুষ [bn], 9374474:তথাগত [bn], 9784944:প্রভাব [bn], 9844057:υποφέρω [el], 9849424:ଉର୍ବୀ [or],
9930070:સામયિક [gu], 10152100:ܙܩܘܪܬܐ [aii], 10222450:divertikulum [id], 10485810:խորխորատ [hy],
10665956:Serangium [mul]
```


## Newly RELEVANT templates (bottom-1% RARE rule): args schema (inferred from 30 random examples each) + examples

The bottom-1% cumulative-coverage RARE rule (`template_types.py`, applied live by `migrate_template_types.py`) reclassified 128 template names out of `RARE` (124 → `RELEVANT`, 4 lateral variants → `IRRELEVANT`); the 26 below are the top 25 newly-`RELEVANT` names by row count plus `clipping`. Sampling here is deterministic (md5-ordered) so re-runs reproduce the same examples. For the argument-to-entry lookup mappings inferred from these samples, see [section 9 of `template_lookup.md`](template_lookup.md).

| # | name | rows |
|---|------|------|
| 1 | `nonlemma` | 26,286 |
| 2 | `categorize` | 23,365 |
| 3 | `com+` | 21,952 |
| 4 | `dercat` | 18,792 |
| 5 | `ja-r` | 16,912 |
| 6 | `m+` | 15,247 |
| 7 | `ko-etym-sino` | 14,470 |
| 8 | `confix` | 14,292 |
| 9 | `vi-etym-sino` | 14,103 |
| 10 | `zh-l` | 12,564 |
| 11 | `blend` | 12,273 |
| 12 | `calque` | 12,071 |
| 13 | `unk` | 11,867 |
| 14 | `pre` | 11,122 |
| 15 | `internationalism` | 10,522 |
| 16 | `liushu` | 10,087 |
| 17 | `lang` | 9,905 |
| 18 | `etydate` | 9,790 |
| 19 | `Han compound` | 9,174 |
| 20 | `nv-prefix` | 8,890 |
| 21 | `unc` | 8,717 |
| 22 | `och-l` | 7,744 |
| 23 | `ltc-l` | 7,598 |
| 24 | `der+` | 7,301 |
| 25 | `wp` | 6,976 |
| 26 | `clipping` | 6,218 |

### `nonlemma` — 26,286 rows

Args schema inferred from 30 random examples:

_All 30 sampled rows have empty args (`{}`) — verified against the full table: 26,286/26,286 `nonlemma` rows carry no arguments. The template takes no parameters; it marks the entry as a non-lemma (inflected) form._

Examples (line_no: word [lang_code]):

```
39800:mana [nn], 216368:gad [gd], 227184:lave [fr], 239293:scan [nl], 435033:zorg [nl], 544387:gås [da],
544555:steun [nl], 699362:palpito [it], 885247:انتها [fa], 935448:alleni [it], 1686926:neven [nl],
2451385:spitst [nl], 3869249:guoddá [se], 5500138:nemme [da], 6847448:handballen [nl], 7196980:Thiers [en],
8799863:vingla [nb], 9275232:polití [cs], 10158142:жуйні [uk], 10407778:-иста [uk], 10516997:அன்றைக்கு [ta],
10574258:шорын [udm], 10710880:heuvelen [nl], 10746919:meljevninger [nb], 10752706:U-en [nb],
10822216:grautinga [nb], 10920897:smelzende [gmh], 10960380:fokkene [nb], 10960955:forsvinningspunktet [nb],
10962015:g-mollen [nb]
```

### `categorize` — 23,365 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "zh"
- `2`: str×30, present in 30/30, e.g. "Han phono-semantic compounds"

Examples (line_no: word [lang_code]):

```
51349:倱 [za], 53679:刑 [zh], 55986:叔 [zh], 64949:嬄 [zh], 65867:宾 [zh], 75117:掠 [zh], 96662:目 [zh], 97167:睛
[zh], 112764:藟 [zh], 129583:鍬 [zh], 134350:霍 [zh], 2418096:nữ [vi], 2695325:cốt [vi], 4588053:㧦 [zh],
5301620:Nghiêm [vi], 6821568:lân cận [vi], 6927667:điếm [vi], 6930185:miễn trừ [vi], 6937313:Mãn [vi],
6956811:phì đại [vi], 6966096:an khang thịnh vượng [vi], 6991525:Duy Ngô Nhĩ [vi], 7254420:soạn thảo [vi],
7966454:hợp pháp hoá [vi], 8774886:Hải Châu [vi], 9227213:cảm tính [vi], 10088438:𩈪 [vi], 10164840:anh vũ
[vi], 10357676:𧠅 [vi], 10629309:hàn lâm viện [vi]
```

### `com+` — 21,952 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "te"
- `2`: str×30, present in 30/30, e.g. "మడ్డు"
- `3`: str×30, present in 30/30, e.g. "కత్తి"
- `4`: str×2, present in 2/30, e.g. "sendiri"
- `alt2`: str×1, present in 1/30, e.g. "भागा"
- `t1`: str×15, present in 15/30, e.g. "hill, mountain"
- `t2`: str×14, present in 14/30, e.g. "snake"
- `tr1`: str×2, present in 2/30, e.g. "egóz"
- `tr2`: str×2, present in 2/30, e.g. "mélekh"

Examples (line_no: word [lang_code]):

```
1878686:మడ్డుకత్తి [te], 4103451:కొండచిలువ [te], 6545796:jari tengah [ms], 7191457:jødehad [da],
8382591:นิติบัญญัติ [th], 8700408:pakal [dra-pro], 8836227:వాతెర [te], 9228329:rörelsefrihet [sv],
9294141:אגוז מלך [he], 9715287:mordlysten [sv], 9754230:bonusspår [sv], 9794941:militärregim [sv],
9854488:चन्द्रभागा [sa], 9867946:kompetensområde [sv], 9888473:terroroffer [sv], 9986188:smörklimp [sv],
10015496:guldmakrill [sv], 10057300:beemdkroon [nl], 10114951:kampanye negatif [id], 10122203:dinding pemikul
[id], 10189260:tankeform [da], 10317655:merah pelangi [id], 10343372:Acquapendente [it], 10425348:tepung naik
sendiri [ms], 10449888:vänsterjabb [sv], 10701256:ล่วงละเมิด [th], 10742642:పెట్టినపేరు [te], 10759085:bahasa
holofrastis [id], 10787807:Hilfsangebot [de], 10953730:statsministerkandidat [sv]
```

### `dercat` — 18,792 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "dsb"
- `2`: str×30, present in 30/30, e.g. "ine-bsl-pro"
- `3`: str×15, present in 15/30, e.g. "ine-pro"
- `4`: str×5, present in 5/30, e.g. "ine-pro"
- `5`: str×1, present in 1/30, e.g. "ar"
- `inh`: str×12, present in 12/30, e.g. "2"

Examples (line_no: word [lang_code]):

```
25468:góra [dsb], 49247:mayonnaise [en], 146316:thank [sco], 178063:ovi [krl], 195796:veg [nb], 209239:dock
[sv], 231765:mort [ca], 388168:cild [ang], 485718:schießen [de], 530224:Gesetz [gsw], 532157:sunna [odt],
542619:3D [nb], 851832:cà phê [vi], 945019:marchi [nrf], 1200919:alfajor [es], 1517458:dvanajst [sl],
2502326:brumme [gmw-ecg], 3320683:brucus [la], 3702549:fresc [pro], 4044758:gewagen [dum], 4173867:klimban
[osx], 4407858:Lapislazuli [de], 5499636:элеватор [sah], 5588555:derisible [en], 7313596:કૃષ્ણ [gu],
8033446:ಇಶಾರೆ [kn], 8046815:æmyrge [ang], 8778618:блъгаринъ [cu], 10266574:adlacrimo [la], 10940698:embetsgård
[nb]
```

### `ja-r` — 16,912 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "回"
- `2`: str×27, present in 27/30, e.g. "かい"
- `3`: str×12, present in 12/30, e.g. "child"
- `gloss`: str×1, present in 1/30, e.g. "silica"
- `lit`: str×1, present in 1/30, e.g. "urgent, emergency + life saving + room"
- `pos`: str×5, present in 5/30, e.g. "ateji"
- `rom`: str×9, present in 9/30, e.g. "-"
- `t`: str×2, present in 2/30, e.g. "end"

Examples (line_no: word [lang_code]):

```
76864:改 [zh], 101314:箏 [ja], 113482:蚕 [ja], 124317:轡 [ja], 221470:yen [en], 386781:二十 [ja], 430822:にわか [ja],
823557:土竜 [ja], 1548960:Rikscha [de], 2298639:金融 [zh], 3529177:遠江 [ja], 3908090:跨がる [ja], 3986766:つけ [ja],
4247844:於ける [ja], 4267953:済まない [ja], 4283714:生い立ち [ja], 5374980:八岐大蛇 [zh], 5616042:メイク [ja], 6917383:มังงะ
[th], 7129473:逸早 [ja], 7523397:太政 [ja], 7570560:民雄 [zh], 7876433:もはら [ja], 7905542:シリカゲル [ja], 8046139:注意書き
[ja], 8061790:やりかえす [ja], 8066377:詰め [ja], 8251098:おとこなき [ja], 8275949:unit gawat darurat [id], 8440427:キレ芸
[ja]
```

### `m+` — 15,247 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "grc"
- `2`: str×29, present in 29/30, e.g. "κυριακόν"
- `3`: str×6, present in 6/30, e.g. "*zeel"
- `4`: str×3, present in 3/30, e.g. "uncle"
- `t`: str×3, present in 3/30, e.g. "lāmaḏ"
- `tr`: str×3, present in 3/30, e.g. "l"
- `w`: str×2, present in 2/30, e.g. "1"

Examples (line_no: word [lang_code]):

```
13465:church [en], 160614:Birne [de], 187301:wie [hrx], 320760:Kaffee [de], 423659:slowworm [en], 435026:ziel
[nl], 553161:ف [ar], 553284:ل [ar], 845884:morue [fr], 2045427:тюрьма [ru], 2175701:avunculaire [fr],
2238104:flauw [nl], 3403353:at- [lv], 4403983:smikraz [gem-pro], 4468508:бампер [ru], 5009481:jahat [ms],
7898556:stahlī [gmw-pro], 7937655:бүттүүн [sah], 8501547:haşlamak [tr], 8533738:-এর [bn], 9061283:nuija [urj-
fin-pro], 9231010:плячка [bg], 9248123:шикалка [bg], 9805287:kruktutere [srn], 9861520:campaniolus [la],
10050989:climette [fr], 10285680:𑀤𑀩𑁆𑀩𑀇 [pra], 10466198:iaró [ga], 10641928:bayramlıq [az], 10674189:œre [gmh]
```

### `ko-etym-sino` — 14,470 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "三月"
- `2`: str×10, present in 10/30, e.g. "front, façade"
- `3`: str×6, present in 6/30, e.g. "도체(導體)"
- `4`: str×6, present in 6/30, e.g. "conductor"
- `5`: str×1, present in 1/30, e.g. "字"
- `6`: str×1, present in 1/30, e.g. "character"
- `genitive`: str×1, present in 1/30, e.g. "y"
- `nocat`: str×1, present in 1/30, e.g. "y"

Examples (line_no: word [lang_code]):

```
243286:삼월 [jje], 832646:평화 [ko], 5051084:정면 [ko], 5053864:미용사 [ko], 5181062:감람 [ko], 5259412:반도체 [ko],
5884619:나한 [ko], 6098192:원시 [ko], 6918403:탄환열차 [ko], 7212798:쾌락 [ko], 7523496:룡 [ko], 7543042:중매 [ko],
7835805:야차 [ko], 8003210:무능력 [ko], 8159823:촉매 [ko], 8201839:소외 [ko], 8207670:령서 [ko], 8715228:협착 [ko],
8757481:군항 [ko], 8868091:망각 [ko], 8979471:태권 [ko], 9070976:일방 [ko], 9303686:동체 [ko], 9821060:보병궁 [ko],
9840538:음가자 [ko], 10066382:맹수 [ko], 10401108:지치 [ko], 10440984:빙실 [ko], 10466751:차체 [ko], 10788261:조건법 [ko]
```

### `confix` — 14,292 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×30, present in 30/30, e.g. "necro"
- `3`: str×30, present in 30/30, e.g. "opsy"
- `4`: str×12, present in 12/30, e.g. "ly"
- `gloss2`: str×1, present in 1/30, e.g. "rank; row"
- `t1`: str×1, present in 1/30, e.g. "world, universe"
- `t2`: str×1, present in 1/30, e.g. "ruler"

Examples (line_no: word [lang_code]):

```
221535:necropsy [en], 282352:gravitropism [en], 312959:mikroskop [da], 315481:cosmocrat [en],
567085:endomorphism [en], 792961:semiyearly [en], 1255129:tendovaginitis [en], 1480929:unerlässlich [de],
1502874:hyperlipidaemia [en], 1857980:syringomyelia [en], 2174763:coprologia [it], 2192753:icnologia [it],
2284329:epatografia [it], 2328887:monospermia [it], 2509356:ectothermy [en], 2756470:monomorphous [en],
2775019:ethogram [en], 3128916:multivocality [en], 3374396:gangliectomy [en], 3891161:spherograph [en],
3976662:acrokinesis [en], 4059062:pygal [en], 4100984:desrengier [fro], 4562083:endeutar [ca],
5141328:hypercalcemic [en], 5614818:deglycosylase [en], 6113797:dehaemoglobinise [en], 6684741:rücklaufend
[de], 7199282:pantoscope [en], 7907314:meteoroscopia [it]
```

### `vi-etym-sino` — 14,103 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "裙"
- `2`: str×19, present in 19/30, e.g. ""
- `3`: str×16, present in 16/30, e.g. "quần"
- `4`: str×9, present in 9/30, e.g. "long"
- `5`: str×1, present in 1/30, e.g. "琴"
- `hv`: str×3, present in 3/30, e.g. "n"

Examples (line_no: word [lang_code]):

```
797178:cùn [vi], 1243769:hoà bình [vi], 2691874:họ [vi], 2696385:bồi [vi], 5295014:Tiên [vi], 5421422:điện trở
[vi], 6591492:ỷ [vi], 6871162:Hà Nam [vi], 6905921:sở trường [vi], 6911974:tập thể [vi], 6936924:dẫn đầu [vi],
7044761:đáp [vi], 7063963:biếc [vi], 7087971:ngoại thất [vi], 7239013:tồn [vi], 7792062:côn đồ [vi],
8337367:tiếp điểm [vi], 8362734:phát điên [vi], 8362844:cận điểm [vi], 8440946:lưu học sinh [vi], 8481346:bất
hợp tác [vi], 8760808:tiểu tử [vi], 8839464:châu Úc [vi], 8999159:cường đạo [vi], 9051498:đạo hàm [vi],
9245307:độc huyền cầm [vi], 9297249:An Dương [vi], 9410301:giả kim [vi], 10507429:thiên ba [vi], 10605426:thái
dương quyển [vi]
```

### `zh-l` — 12,564 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "說文"
- `2`: str×12, present in 12/30, e.g. "moon"
- `3`: str×2, present in 2/30, e.g. "elder brother"
- `t`: str×1, present in 1/30, e.g. "super-"
- `tr`: str×6, present in 6/30, e.g. "a"

Examples (line_no: word [lang_code]):

```
32925:十 [zh], 57578:哘 [zh], 62777:夙 [zh], 69368:庸 [zh], 69368:庸 [zh], 74354:拾 [ko], 79134:替 [zh], 79456:朿
[zh], 96598:盟 [zh], 99388:禪 [zh], 125417:遣 [zh], 436390:Liz [za], 448220:阿山 [zh], 850736:zang [wuh],
2517407:BB機 [zh], 3698679:㚒 [zh], 5127141:Wusun [en], 6329387:Taywan [tl], 6814144:Yeoh [en], 6848507:之無 [zh],
6880212:Songco [tl], 7906484:囡仔穿大人衫——大軀 [zh], 7920967:黃雨 [zh], 8023716:Loz [za], 8280314:Boao [en],
8328192:光子學 [zh], 9090592:和尚划船——無法度 [zh], 10139652:tập trung quan liêu [vi], 10196221:tokong [ms],
10810203:鈔能力 [zh]
```

### `blend` — 12,273 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×30, present in 30/30, e.g. "Gerry"
- `3`: str×30, present in 30/30, e.g. "salamander"
- `4`: str×1, present in 1/30, e.g. "-ol"
- `alt1`: str×1, present in 1/30, e.g. "acet(amido)"
- `alt2`: str×2, present in 2/30, e.g. "ars(onic)"
- `nocap`: str×1, present in 1/30, e.g. "1"
- `t1`: str×3, present in 3/30, e.g. "tool"
- `t2`: str×4, present in 4/30, e.g. "sophisticated"
- `tr1`: str×1, present in 1/30, e.g. "Heijō-kyō"
- `tr2`: str×1, present in 1/30, e.g. "Chōan"

Examples (line_no: word [lang_code]):

```
287374:gerrymander [en], 785136:humidex [en], 814175:planeteer [en], 1554719:Rosanne [en],
2003507:grasscycling [en], 3633720:passionista [en], 3904897:surfel [en], 3928624:acetarsol [en],
4100525:sitcomedian [en], 4857280:ishay [tl], 4894178:chork [en], 6231569:typembryo [en], 7060963:outroduction
[en], 7197972:soundome [en], 7302965:brotox [en], 7699331:acang [id], 7975920:平安京 [ja], 8395078:mangorita
[en], 8404181:jadul [id], 8617278:Africoonia [en], 9169337:ilaru [erk], 9747622:Minglish [en],
10157884:thrillogy [en], 10227590:jomok [id], 10339494:triclops [en], 10421233:climatastrophe [en],
10575752:Hernandarias [es], 10628953:mayochup [en], 10755899:swoodles [en], 10800457:loctal [en]
```

### `calque` — 12,071 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "pt"
- `2`: str×30, present in 30/30, e.g. "en"
- `3`: str×30, present in 30/30, e.g. "feminazi"
- `4`: str×1, present in 1/30, e.g. ""
- `5`: str×1, present in 1/30, e.g. "pancake"
- `lit`: str×2, present in 2/30, e.g. "rock oil"
- `nocap`: str×11, present in 11/30, e.g. "1"
- `notext`: str×2, present in 2/30, e.g. "1"
- `tr`: str×1, present in 1/30, e.g. "ẩm thuỷ tư nguyên"

Examples (line_no: word [lang_code]):

```
343614:feminazi [pt], 839383:rock oil [en], 848970:pannukakku [fi], 2337302:entinen Jugoslavian tasavalta
Makedonia [fi], 2389221:Ísiltír [ga], 2765118:coralroot [en], 3612461:intiaanipokeri [fi], 3852305:ܢܫܪܐ [syc],
4140914:aranyér [hu], 6937100:cuperos [ro], 6942324:uống nước nhớ nguồn [vi], 6973117:United Mexican States
[en], 7042859:самоход [ru], 7051858:شىنجاڭ ئۇيغۇر ئاپتونوم رايونى [ug], 7128114:Republic of Northern Macedonia
[en], 7768371:artimas [lt], 7791050:性別酷兒 [zh], 7793683:vliegschaamte [nl], 8138953:չկա չարիք առանց բարիք [hy],
8269510:turtle ship [en], 9400455:föra bakom ljuset [sv], 9754195:三篋 [zh], 9816684:Strastnoi Päätetsä [izh],
9994415:yellow-green brushfinch [en], 10038285:z-as [nl], 10079592:hiclys pumdant [cy], 10129856:Petite-
Bretagne [fr], 10179034:εκλογικός [el], 10594682:Mongolische Volksrepublik [de], 10810958:ܡܛܘܟܣܬܐ [aii]
```

### `unk` — 11,867 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `nocap`: str×3, present in 3/30, e.g. "1"
- `notext`: str×1, present in 1/30, e.g. "1"
- `title`: str×4, present in 4/30, e.g. "unknown"

Examples (line_no: word [lang_code]):

```
238754:rag [en], 338175:ingle [en], 391955:патка [sh], 407356:mas [la], 473447:sor [kaw], 1918117:farlocco
[it], 4141706:faludaz [gem-pro], 6082205:վհատ [xcl], 6232511:brīw [gmw-pro], 6678718:nông [vi],
7710195:azorrego [gl], 8064104:κίξιος [grc], 8127773:मुद्ग [sa], 8132532:bagano [it], 8287127:tucca [la],
8501272:Raam [nl], 8507853:Munsel [nl], 8557601:prașilă [ro], 8983746:tălaniță [ro], 9010933:dândăun [ro],
9605656:bāṅ [kaw], 9831404:やまびく [xug], 10068174:ꦲꦁꦏꦼꦂ [jv], 10120159:wårə [syd-pro], 10144087:təmå [syd-pro],
10290496:borbolină [ro], 10292402:sultoi [ro], 10699302:arkela [eu], 10800488:meeru [tpw], 10931222:ambalan
[id]
```

### `pre` — 11,122 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×30, present in 30/30, e.g. "non-"
- `3`: str×29, present in 29/30, e.g. "existent"
- `gloss1`: str×1, present in 1/30, e.g. "well"
- `lang2`: str×1, present in 1/30, e.g. "inc-pro"
- `t1`: str×2, present in 2/30, e.g. "on, at"
- `t2`: str×2, present in 2/30, e.g. "grounded"

Examples (line_no: word [lang_code]):

```
280657:nonexistent [en], 432529:bedight [en], 808066:asquint [en], 1234336:nonresident [en], 4396825:indirekte
[da], 4670504:deaspirate [en], 7001702:ⲙⲉⲧⲣⲉϥⲉⲣϩⲱⲃ [cop], 7788041:unsubsiding [en], 7980025:εὐγενής [grc],
8020791:presymptomatisch [nl], 8121990:supergroep [nl], 8286573:पर्युष्ट [sa], 8424629:telepost [en],
8615225:unsmiled [en], 8615271:untoadying [en], 8700781:unalteration [en], 8974276:superuniverse [en],
9253341:ultrarisky [en], 9284952:ojordad [sv], 9325133:aforegranted [en], 9698565:overroll [en],
9851029:terpengaruh [id], 9915645:petunjuk [id], 9957274:electrofinish [en], 10001987:Nichtchrist [de],
10169637:pronegotiation [en], 10219285:afrive [da], 10280271:disaffinity [en], 10429516:transpatriarchy [en],
10689607:småregne [da]
```

### `internationalism` — 10,522 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "nl"

Examples (line_no: word [lang_code]):

```
18690:habitat [nl], 713307:panteon [id], 839701:idiomi [fi], 841348:arsenaali [fi], 1110383:audienssi [fi],
1148422:kandidaatti [fi], 1187625:estetiikka [fi], 1273295:generoida [fi], 1298892:proteesi [fi],
1317074:bentseeni [fi], 1426617:mannitoli [fi], 1471773:retoriikka [fi], 1481215:molybdeniitti [fi],
1574274:vegetarianismi [fi], 1578960:botaaninen [fi], 1583852:homonymia [fi], 1858664:tensio [fi],
1885556:musikologia [fi], 2013568:atropiini [fi], 2462570:syklamaatti [fi], 4530652:berberiini [fi],
6866866:šamanisti [fi], 7856884:viromi [fi], 8605035:akvaristi [fi], 8891108:demografis [id],
9127225:perkolator [id], 9743067:koronaariangiografia [fi], 10330779:kervil [id], 10514881:mikrofosil [id],
10759130:inflektif [id]
```

### `liushu` — 10,087 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "psc"
- `adj`: str×27, present in 27/30, e.g. ""
- `nocap`: str×29, present in 29/30, e.g. ""
- `pron`: str×27, present in 27/30, e.g. ""

Examples (line_no: word [lang_code]):

```
48140:㔀 [zh], 50348:佰 [zh], 50427:使 [zh], 55614:厄 [zh], 56669:吹 [zh], 58309:啤 [zh], 61071:垂 [zh], 61681:堖
[zh], 63183:奠 [zh], 66332:導 [zh], 69189:庖 [zh], 71993:惰 [zh], 85360:沙 [zh], 93224:玩 [zh], 93694:琲 [zh],
93995:璃 [zh], 96202:發 [zh], 97892:砝 [zh], 100509:竈 [zh], 101471:箴 [zh], 107301:脂 [zh], 113260:虛 [zh], 116116:衩
[zh], 129526:鍛 [zh], 130033:鏟 [zh], 133611:陶 [zh], 135529:須 [zh], 136875:饈 [zh], 138749:騰 [zh], 10614826:𦓊
[vi]
```

### `lang` — 9,905 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "zh"
- `2`: str×30, present in 30/30, e.g. "又音"

Examples (line_no: word [lang_code]):

```
2163:車 [ko], 80230:柚 [ja], 139411:髮 [ko], 142615:鸝 [zh], 259022:Kalashnikov [en], 341244:新聞 [ja], 786814:Gore-
Tex [en], 1436450:מפה [he], 5104888:ក [km], 5133897:寡人 [zh], 5618047:ถถถ [th], 6062754:Sachertorte [de],
6285927:福爾摩斯 [zh], 6341716:ပှၤ [ksw], 7200896:㍟ [zh], 7279105:穀饒 [zh], 7623111:涅而不緇 [zh], 7637238:落後就要挨打 [zh],
7750881:Gaosyong [en], 7762756:ανευφήμηση [el], 7879402:Jovellar [tl], 8293874:ἀρά [grc],
8367702:Kustantiniyah [ms], 8906328:Iwano-Frankowsk [pl], 9318460:Kuantien [en],
9327549:llanfairpwllgwyngyllgogerychwyrndrobwllllantysiliogogogochensis [mul], 10033550:σπουδαστήριο [el],
10089568:Νικαεύς [grc], 10645555:Fermat-Apollonius circle [en], 10742787:혜자 [ko]
```

### `etydate` — 9,790 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "1397"
- `2`: str×4, present in 4/30, e.g. "1372"
- `nocap`: str×2, present in 2/30, e.g. "1"

Examples (line_no: word [lang_code]):

```
168029:nos [zlw-opl], 186930:ulica [zlw-opl], 273613:depopulate [en], 518802:sír [hu], 823309:pyykki [fi],
907606:causate [en], 1143200:akvarel [cs], 1214961:novac [sh], 1300421:tvoj [sl], 2042571:terjeszt [hu],
2765526:daungerous [enm], 3213680:Halmstad [sv], 4206345:niellera [sv], 5026405:krmača [sh], 5299492:bolig
[da], 5805560:хаме [zle-ono], 6658559:klave [sv], 7660276:Afërditë [sq], 7838320:remugar [ca],
7971572:hagyatkozik [hu], 8359733:寧可玉碎，不能瓦全 [zh], 8527951:aglutynacja [pl], 8768331:missionär [sv],
9067508:aczkolwiekciem [pl], 9211709:svartlista [sv], 9213709:elektronskal [sv], 9657389:denatalizzazione
[it], 9657399:farrotto [it], 10084541:aumleg [nn], 10753676:strapál [hu]
```

### `Han compound` — 9,174 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "匸"
- `2`: str×30, present in 30/30, e.g. "若"
- `3`: str×1, present in 1/30, e.g. "木"
- `alt1`: str×8, present in 8/30, e.g. "扌"
- `c1`: str×26, present in 26/30, e.g. "s"
- `c2`: str×26, present in 26/30, e.g. "p"
- `lang`: str×5, present in 5/30, e.g. "ja"
- `ls`: str×29, present in 29/30, e.g. "psc"
- `nocap`: str×1, present in 1/30, e.g. "y"
- `t1`: str×18, present in 18/30, e.g. "to conceal"
- `t2`: str×9, present in 9/30, e.g. ""
- `t3`: str×1, present in 1/30, e.g. "tree"
- `tr`: str×4, present in 4/30, e.g. "e"
- `tr1`: str×2, present in 2/30, e.g. "y"
- `tr2`: str×2, present in 2/30, e.g. "nữ"

Examples (line_no: word [lang_code]):

```
55217:匿 [zh], 55581:卽 [zh], 63679:始 [zh], 70354:彷 [zh], 76006:摷 [zh], 77716:旭 [zh], 78289:晝 [zh], 79939:枠
[ja], 80188:染 [zh], 83541:櫫 [zh], 87887:溝 [zh], 88918:潢 [zh], 88986:潰 [zh], 93642:琥 [zh], 95491:痔 [zh],
97418:瞠 [zh], 100503:竇 [zh], 102532:精 [zh], 106936:肪 [zh], 108329:臽 [zh], 114620:蜷 [zh], 116968:褒 [zh],
121929:跋 [zh], 126397:郤 [zh], 133786:隘 [zh], 4561040:㥋 [vi], 4609875:䭔 [zh], 10356398:𢌌 [vi], 10601886:𢖵 [vi],
10750260:𢲢 [vi]
```

### `nv-prefix` — 8,890 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "si-3s-z"
- `2`: str×10, present in 10/30, e.g. "a"

Examples (line_no: word [lang_code]):

```
2449779:názbąs [nv], 3993754:nahałtin [nv], 4015882:yiyiighas [nv], 4140456:naʼídíłkid [nv], 4747185:diniltso
[nv], 5028476:yiłchí [nv], 5052211:yighaał [nv], 5315097:neiłté [nv], 5628232:naasbá [nv], 6234184:yóbé [nv],
6477986:yímáás [nv], 6482207:diltaał [nv], 6580912:yiyiiłchįh [nv], 6982782:algai [nv], 10132870:naalkid [nv],
10401743:hayoołkááł [nv], 10417695:dahozdeeltas [nv], 10431703:adiileeh [nv], 10432012:neiłdon [nv],
10446521:bináchʼííh [nv], 10450397:awééʼ hayiidzį́sí [nv], 10471965:haazʼá [nv], 10657895:yiltsʼił [nv],
10746847:néidiiyeeh [nv], 10781528:dínéezmąʼii [nv], 10801850:shóhoníłtsxo [nv], 10815182:ańdílkos [nv],
10823679:diideeł [nv], 10826304:nisihwiinideeł [nv], 10907538:chʼíiníłʼá [nv]
```

### `unc` — 8,717 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "en"
- `2`: str×5, present in 5/30, e.g. "uncertain"
- `nocap`: str×4, present in 4/30, e.g. "1"

Examples (line_no: word [lang_code]):

```
157511:flag [en], 230055:gam [en], 366914:puta [pt], 370404:mota [es], 534592:ouate [fr], 1519244:arrembare
[it], 1519930:baril [fro], 1546577:nyír [hu], 2131791:kupak [hu], 2631018:ducket [en], 3217002:dǫbъ [sla-pro],
3987917:mozu [ast], 4077287:tôma [frp], 4852223:στερέω [grc], 5230426:वदति [sa], 5304280:nibaa [oj],
5515385:Caxambu [pt], 5609315:stranj [rup], 6790355:लवण [sa], 6960688:skidoo [en], 7362128:κερκίς [grc],
7873449:डिम्ब [sa], 8173963:appalugarsi [it], 8208105:لجين [ar], 8330205:Beesd [nl], 8551013:алатырь [ru],
9268730:Panttila [fi], 9388354:गर्त [sa], 9752182:jick [en], 10668208:𐌐𐌖𐌔𐌕𐌄 [xum]
```

### `och-l` — 7,744 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "南"
- `2`: str×16, present in 16/30, e.g. "snowflake"
- `gloss`: str×2, present in 2/30, e.g. "south"
- `id`: str×1, present in 1/30, e.g. "2"
- `tr`: str×3, present in 3/30, e.g. "*ʔah"

Examples (line_no: word [lang_code]):

```
44646:北 [zh], 53176:冰 [zh], 55953:反 [zh], 56205:右 [zh], 56398:向 [zh], 67094:岩 [zh], 69253:度 [zh], 70800:忐
[zh], 71937:惡 [zh], 74629:挺 [zh], 85196:決 [zh], 94634:生 [zh], 96616:監 [zh], 99174:祭 [zh], 106565:聝 [zh],
106844:肘 [zh], 119480:譽 [zh], 124540:辰 [zh], 132413:閖 [ja], 137242:si [sit-jap], 2291089:မ [my], 2500278:လား
[my], 4523970:ဆင် [my], 5875321:หมอก [th], 5928029:ပေါ် [my], 6090611:เข็ม [th], 6661266:飛廉 [zh],
7318484:kulong [tl], 10047278:စေ [my], 10296507:သင့် [my]
```

### `ltc-l` — 7,598 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "實"
- `2`: str×7, present in 7/30, e.g. "roof tile"
- `id`: str×8, present in 8/30, e.g. "2"

Examples (line_no: word [lang_code]):

```
66082:實 [ko], 67569:崖 [ko], 70136:彊 [ko], 79392:朱 [ko], 85397:没 [ja], 92923:獨 [ko], 94378:瓦 [ryu], 95810:瘡
[ko], 99665:秫 [ko], 108204:臣 [ja], 112538:薩 [zh], 123703:軒 [ko], 129254:錠 [ja], 139781:鬱 [ja], 253940:医学 [ja],
446853:Shinto [id], 479166:xa [vi], 1372302:จริง [th], 1616933:สิบ [th], 1852848:부처 [ko], 1879629:使者 [ja],
6486873:ꪼꪀ꪿ [blt], 6507230:แอ่น [th], 6507446:เล้า [th], 6507459:อ่าว [th], 6508383:𑜁𑜣 [aho], 7594014:ngux
nyied co'ngux [za], 8530295:xân [mtq], 8879568:mu̱ng [tyz], 10918647:당두 [ko]
```

### `der+` — 7,301 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "hwc"
- `2`: str×30, present in 30/30, e.g. "en"
- `3`: str×29, present in 29/30, e.g. "twenty"
- `4`: str×2, present in 2/30, e.g. ""
- `5`: str×2, present in 2/30, e.g. "self"
- `g`: str×1, present in 1/30, e.g. "m"
- `lit`: str×1, present in 1/30, e.g. "white emperor"
- `nocap`: str×8, present in 8/30, e.g. "1"
- `nocat`: str×1, present in 1/30, e.g. "1"
- `t`: str×4, present in 4/30, e.g. "zeta"
- `tr`: str×3, present in 3/30, e.g. "šahrāzād"

Examples (line_no: word [lang_code]):

```
14730:twenty [hwc], 372388:ey [non], 559601:kaal [jam], 572125:агрессив [tt], 615767:आनंद [hi], 1413234:chiro-
[pl], 4065616:tujoh [poz-sml], 4643052:Шехерезада [mk], 4920967:camarabando [pt], 5410652:anarco- [pt],
7867220:vərəm [tly], 8408390:Juozapas [lt], 8635838:অক্লিষ্ট [bn], 8744353:অগৌর [bn], 9050384:малюнок [rsk],
9055442:𐰔 [otk], 9070327:Tatarzyn [pl], 9604800:falopa [es], 9745286:ഗുളം [ml], 10159937:करिता [mr],
10214855:-ianer [nb], 10239737:muari [eo], 10370286:driggle [yol], 10425021:察罕汗 [zh], 10509745:Balkevičius
[lt], 10542621:ꡫ [mul], 10576655:Sawatzki [de], 10599592:автодинамичен [bg], 10708350:Cochituate [en],
10785045:сархад [yai]
```

### `wp` — 6,976 rows

Args schema inferred from 30 random examples:

- `1`: str×27, present in 27/30, e.g. "+ language (Mozambique)"

Examples (line_no: word [lang_code]):

```
10631:Tonga [en], 40362:東京 [ja], 113094:蘭 [ja], 128586:銅 [ja], 134422:霜 [ja], 139298:pot [en], 235306:cape
[en], 324173:C [en], 455239:whippet [en], 527258:comber [en], 569927:.th [mul], 796024:fjær [nb], 1252851:fufu
[en], 1266391:cellulosa [it], 2027139:Huizhou [en], 2583067:lekte [nb], 3588495:篠原 [ja], 3588496:篠原 [ja],
4364913:escarapela [es], 4496380:기생 [ko], 6550785:南浦 [ja], 6805540:エフェクター [ja], 6890539:टिकाव [mr], 6921998:閔行
[zh], 7633801:مدرة [ar], 8250802:piké [sv], 8699764:いあい [ja], 9662813:باجة [ar], 9805558:3·1 운동 [ko],
9984110:돌격대 [ko]
```

### `clipping` — 6,218 rows

Args schema inferred from 30 random examples:

- `1`: str×30, present in 30/30, e.g. "da"
- `2`: str×29, present in 29/30, e.g. "hundredkroneseddel"
- `3`: str×2, present in 2/30, e.g. ""
- `4`: str×2, present in 2/30, e.g. "folding knife"
- `nocap`: str×5, present in 5/30, e.g. "1"
- `sort`: str×1, present in 1/30, e.g. "きゃっぷ"
- `t`: str×3, present in 3/30, e.g. "hundred-kroner note"
- `tr`: str×1, present in 1/30, e.g. "kyaputen"

Examples (line_no: word [lang_code]):

```
6067:hund [da], 15191:ass [nb], 76088:撈 [zh], 143086:la [ms], 164273:berg [en], 305781:kan [ms], 402839:hikari
[fi], 410359:Lisa [ceb], 519843:vax [en], 524777:loc [en], 546164:firs [da], 557110:musu [fi], 1755135:geo
[li], 1887717:Rasta [en], 2096505:Simps [en], 2507874:linkkari [fi], 3306179:spritt [sv], 3630646:キャップ [ja],
4254474:ceratopogonid [en], 4706244:Buller [en], 5078166:ciacho [pl], 5539894:achigan [fr], 7102205:Schland
[de], 7688382:Murtuz [az], 8425029:1ミリ [ja], 8564869:amiska [fi], 8644885:plugari [fi], 8789763:درون [fa],
8964140:Guță [ro], 10442665:oppo taco [en]
```
