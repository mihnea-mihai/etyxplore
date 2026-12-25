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

