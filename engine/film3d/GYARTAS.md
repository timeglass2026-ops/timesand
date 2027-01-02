# 3D filmek gyártása

Egy film = egy adatfájl: `engine/film3d/films/NEV.json`. A házakat, embereket, tárgyakat, fényeket és a kamerát a készlet építi fel belőle.
Ezt a leírást kövesd lépésről lépésre. Így lassabb gondolkodási fokozaton is ugyanaz a minőség jön ki.

## 0. Az út egy oldalon

Minden parancs az `engine/film3d` mappából indul. Előtte egyszer: `sh gep/telepit.sh` (Blender, rajzoló, ffmpeg), és ha hang is kell: `sh gep/telepit.sh hang`.

| # | Parancs | Mit csinál | Mikor jó |
|---|---|---|---|
| 1 | `python3 gyart.py NEV vazlat TORTENET` | a történetből (`forgatokonyvek/3d/`) kész vázlatot ír | létrejött a `films/NEV.json` |
| 2 | kézzel: **rendezés** (3. fejezet) | jelenetenként eldöntöd, ki mit csinál | nincs benne `???` |
| 3 | `python3 gyart.py NEV ellenor` | szöveg és adatok | `0 hiba`, a jegyzeteket olvasd el |
| 4 | `python3 gyart.py NEV rajz` | cetlik, levelek, jegyek, kitűzők képe | `rajzolt lapok` |
| 5 | felvétel (lásd lent), majd `python3 gyart.py NEV hang` | Nagypapa felmondja, a jelenetek a szavak hosszát kapják | a film legfeljebb 24,0 mp |
| 6 | `python3 gyart.py NEV terv` | felépít minden jelenetet rajzolás nélkül: arcok, kezek, takarás | `0 hiba` |
| 7 | `python3 gyart.py NEV kep`, majd `kep nez` | egy-egy kis állókép minden jelenetből + összesítő lap | **meg is nézed a képet** (4. fejezet) |
| 8 | `python3 gyart.py NEV csomag` | megmondja, mi kell a rajzoló gépnek | feltöltés után `csomag kint` |
| 9 | a gép kirajzolja (5. fejezet) | 60 kép minden másodpercre | előnézet, aztán teljes |
| 10 | `python3 gyart.py NEV fogad` | összerakja a visszajött darabokat, és megnézi, nem villog-e | `0 hiányzik` |
| 11 | `python3 gyart.py NEV vag` | hangok, színek, feliratok, kész film, ellenőrzés, összesítő lap | **megnézed a lapot** |
| 12 | `python3 gyart.py NEV kesz` | várólista, pull request, feldolgozó | a stúdióban `approved` lesz |

`python3 gyart.py NEV allapot` bármikor megmondja, mi a következő lépés.

**A hang (Erik választása, 2026-12-29):** ElevenLabs „Grandpa Spuds Oxley”, `voice_id` NOpBlnGInO9m6vDvFkFC, modell `eleven_v4`, egy változat (`generations_count` 1).
1. Az ElevenLabs összekötővel az egész filmet **egy** felvételben mondatod fel: a mondatok szóközzel összefűzve. Kb. fél kredit egy betű, egy film kb. 160 kredit.
2. Felvétel csak akkor készüljön, amikor a szöveg már végleges (3. lépés után). Újat csak hibás felvétel helyett kérj: a havi keret közös a magyar csatornával, és nem fogyhat el.
3. Az mp3-ból: `python3 beszed_el.py raw NEV FELVETEL.mp3 /tmp/film3d/NEV`, utána `python3 gyart.py NEV hang` állítja be a jelenetek hosszát.
4. Már kirajzolt filmhez új hang: `python3 beszed_el.py fit NEV FELVETEL.mp3 KI.pkl [VAROLISTA-KULCS]`, aztán csak a `hang.py` és a `comp.py` fut újra. A stúdióban a várólista-elem `csere` mezője cseréli ki a fájlt, az időpont marad.
5. Ha elfogyott a keret: `REGIHANG=1` a régi, ingyenes hanggal készíti el.

Szabályok, amik mindig igazak:
- Legfeljebb két állókép rajzolódhat egyszerre, és a hang készítése alatt egy sem (a hang 9 GB memóriát kér).
- Ha a mondatokon változtatsz, a történet fájlján is változtass ugyanúgy, és futtasd: `python3 pipeline/film3d.py ellenoriz FÁJL`. Aztán újra `hang`.
- Ha a `hang` után a jeleneteket írod át, futtasd újra a `hang` lépést (gyors, a hang megvan). Az állítja be a hosszakat.
- Egy javítás után csak azt a jelenetet nézd újra: `terv 5`, `kep 5` vagy `kep 805:120` (805-ös jelenet, 120. kép).

## 1. A történet

A történetmotor írja (`tortenetek/`, `forgatokonyvek/3d/`). Amit a filmnek tudnia kell:
- 6-8 mondat, egyenként legfeljebb 10 szó, együtt legfeljebb 24 mp. Az első mondat furcsa tény, nem kérdés és nem köszönés.
- Minden mondat új kérdést nyit. A fordulat az utolsó előtti mondatban van. Az utolsó visszautal az elsőre.
- A 4-6. másodperc között mindig jöjjön új kép: itt megy el a legtöbb néző.
- Kitalált történet: a `caption` tartalmazza, hogy *invented story*. Pénzes filmben a számokat program számolja, és a képen legyen ott a feltétel (`7% a year. An example, not a promise.`).
- Túl hosszú? Rövidebb mondat kell, ne gyorsabb beszéd. Három szó kb. egy másodperc. A 7 mondat együtt 58-65 szó legyen (a hosszú szavak számítanak): afölött nem fér bele.
- `theme`: szulok, testverek, hazassag, gyerek, nagyszulo, barat, munka, penz, befektetes, idegen (ugyanaz, mint a történet `tema3d` mezője).

## 2. Az adatfájl

```json
{"no": 14, "title": "legfeljebb 60 betű", "caption": "... This is an invented story.", "hashtags": ["..."], "question": "...?", "theme": "gyerek",
 "cast": {"GRANDPA": "grandpa", "GIRL": "schoolgirl"},
 "lines": [{"say": "My daughter was the smartest kid.", "shot": 1, "opens": "Why does she smile at an F?"}],
 "shots": [{"sec": 3.4, "place": "osztaly", "opts": {"ido": "morning"}, "name": "she is proud of an F",
   "cast": [{"who": "GIRL", "at": [0, -0.75, 0], "face": 0, "do": [[0, "look", "camera"], [0, "feel", "joy"], [1.5, "look", "EXAM"]]}],
   "things": [{"id": "EXAM", "kind": "exam", "text": ["F", "7 x 8 =|54|56"], "path": [[0, "show", "GIRL"]]}],
   "camera": {"size": "medium", "on": ["GIRL"], "move": "push"},
   "over": [["plate", 0.9, 3.4, ["SMARTEST KID", "GRADE: F"]]]}]}
```

Minden név és választék benne van a `keszlet.json` fájlban (újraírás: `python3 adat.py keszlet`). Az `ellenor` lépés megmondja, ha egy név rossz.

**Koordináták:** méterben. x jobbra nő, y a kamerától elfelé, z felfelé. A 0 pont ott van, ahol az emberek állnak. `face` fokban: 0 = a kamera felé, 90 = jobbra, -90 = balra, 180 = háttal.
Két ember egymás felé: a bal oldali `face` 30..60, a jobb oldali -30..-60. Aki átad valamit, kb. 0,7 m-re álljon a másiktól.

### Emberek (`cast` a jelenetben)
`who`, `at` [x, y, z] vagy a hely pontjának neve, vagy `seat` (az ülés neve), `face`, `pose` (stand, sit, kneel, crouch, bed, edge, floor, boss), `look` (másik kinézet), `cigar` "R"/"L", `laces` true (világos fűző a cipőn, `"open"` = kibomolva), `profile` true (ne forduljon a kamera felé).

`do` = mit csinál: `[másodperc, utasítás, ...]`

| Utasítás | Példa | |
|---|---|---|
| feel | `[0, "feel", "sad"]` | arc és testtartás; kb. 0,25 mp alatt vált |
| look | `[1.2, "look", "GIRL"]` | ember, tárgy, pont, `camera`, `up`, `down`, `front`, `left`, `right`, vagy [x, y, z] |
| hands | `[1, "hands", "hips"]` | rest hips crossed chin mouth heart up open behind phone salute fist hat table pockets head pray arms belly |
| walk | `[0.3, "walk", [[0.7, 0.9]], 2.3]` | hova, és **mikorra ér oda** (nem az időtartam) |
| touch, hug, hold_hands | `[0.8, "hold_hands", "GRANDPA"]` | kézfogásnál a másik keze magától odajön |
| reach | `[0.4, "reach", "FUSE", "L"]` | tárgy vagy pont, melyik kézzel |
| tie | `[0, "tie", "GRANDSON", "R"]` | térdelve beköti a másik cipőjét, a két kéz tényleg a fűzőn van; a másiknak kell hozzá a `foot` |
| foot | `[0, "foot", "R", 0.34]` | egyik lábát előreteszi; ülve kinyújtja (0.64) |
| write | `[0.6, "write", "desk"]` | |
| say | `[0.4, "say", 1.2]` | mozog a szája (a hang mindig Nagypapáé) |
| nod shake sigh shrug wave clap laugh sob gasp wipe jump rise sit down | `[0.9, "nod"]` | |
| lean, turn, step | `[1.7, "lean", 0.15]` | |

### Tárgyak (`things`)
`id`, `kind`, `path`, ha kell: `text` (felirat a lapra), `scale`, `rot`, `show` [mettől, meddig látszik], `do`, `style`.

`path` = hol van és mikor: `[másodperc, állapot, ki vagy hova, {beállítások}]`
- kézben: `in`; olvassa: `read`; mutatja a kamerának: `show`; magasra tartja: `up`; leengedve: `low`; fülénél: `ear`; **a mellkasára tűzve: `pin`** (kitűző, érem; ha szakálla van: `{"z": 0.22}` lejjebb teszi; 1.5-1.7-es `scale` telefonon is olvasható)
- letéve: `on` + pont neve vagy [x, y, z]; leejtve: `drop`; eldobva: `throw`
- beállítások: `d` (meddig tart az út), `side` "R"/"L" (melyik kéz), `one` (egy kézzel), `dx dy dz` (arrébb), `deg` (elforgatva), `stand` (a lap állva), `own` [x, y, z] (saját pont a mellkashoz képest), `arc` (milyen ívben)

Amit a tárgy magától tud (`do`): `[t, "open"]` doboz, széf; `[t, "out"]` gyertya, lámpa; `[t, "pull"]` nagy karos biztosíték; `[t, "tie"]`, `[t, "untie"]` cipőfűző; `[t, "grow", mp]` pénzfa; `[t, "shake"]`, `[t, "spin"]`.

Lapok szövege (`text`): note, letter, card, ticket, bill, list, photo, calendar, sign, badge = sorok. `exam`: `["F", "7 x 8 =|54|56"]` (jegy, feladat, rossz válasz, kiradírozott jó válasz; `"style": "examlight"` = lámpa elé tartva). `log`: `["TIME IN|TIME OUT", "7:49|8:00"]`.

### Kamera
`size`: close (arc), medium (derékig), full (egész ember), wide (az egész hely), thing (tárgy közelről). `on`: kiket kell látni. `move`: hold, push, pull, rise, sink, orbit, side, follow.
Ha kell: `from` fok (honnan nézzük), `height` (-0,1 alulról, 0,34 fentről), `amount` (mennyit mozog), `dir` 1/-1, `shoulder` "GIRL" (a válla fölött), `lens`, `loose`.
A távolságot és a pontos szöget a készlet számolja ki, hogy minden arc szabad legyen, és semmi se kerüljön a telefon gombjai alá.

### Feliratok (`over`)
| | |
|---|---|
| plate | `["plate", 0.1, 2.0, ["1980", "HE STOPPED"], {"size": 80}]` tábla felül |
| count | `["count", 0, 2, "WORTH", 0, 19541, {"fmt": "$%d", "until": 1.8, "keys": [[0, 0], [1.6, 8856]], "ev": [1980, 1991], "round": -1, "plain": true, "step": 5, "y": 470}]` pörgő szám; `y` = magasság (222 az alap), ha cégtáblát takarna; a `plate` is tudja |
| duel | `["duel", 0, 3, ["HIS", [[0, 17000], [2.9, 41221]]], ["MINE", [[0, 0], [2.9, 24935]]], {"ev": [1980, 1993]}]` két szám versenye |
| say, tag, name | `["say", 0.5, 2.1, "MOTHER", "God bless that man."]`, `["tag", 0.1, 1.9, "BOY", "AGE 6"]` |
| big, title, strike, zzz | nagy szó, cím, áthúzott szó, alvás |
| end | `["end", 2.7, ["SIT DOWN", "BESIDE THEM"], "7% a year. An example, not a promise."]` záró kép; a jelenet végéig marad |

A beszéd feliratát a program magától rakja rá.

### Hatások (`fx`), hangok (`sound`), változatok (`beats`)
- `["burst", t, "money"|"confetti"|"paper"|"petals", hol, darab]`, `["snow"]`, `["rain"]`, `["leaves"]`, `["petals"]`, `["dust"]`, `["fireflies"]`, `["steam", tárgy]`, `["breath", ki, t]`, `["flash", t, "photo"|"storm"]`, `["dark", mettől, meddig, mennyi fény marad]`, `["glow", tárgy vagy ember, "warm"|"cold"|"gold", erő]`
- A lépések, tárgyak, sóhajok hangja magától megvan. Külön hang: `"sound": [["knock", 0.75]]`.
- `beats`: ugyanaz a kép többször, más nappal. `[{"sec": 0.9, "opts": {"ido": "snow"}, "looks": {"MOTHER": "ladyteal"}, "over": [...]}, ...]` Ettől látszik, hogy telnek az évek.

### Pénz és idő nagyban (a befektetős filmekhez)
`penzhegy` (arany, bankjegy vagy tányér hegy nő az ember alatt, elmarad a város, a felhők, jönnek a csillagok; `tol`, `ig` 0..1 = hányad része a teljes összegnek), `ket_halom` (két ember két halma; `bal`, `jobb` = [[mp, dollár], ...], `csucs` minden jelenetben **ugyanaz** a szám), `homokora`, `telek` (ház nő ki a földből), `orlap` (állnak az órán, rohannak a mutatók), és a tárgyak közül `safe`, `bag`, `coins`, `tree`.
A magasság mindig arányos a dollárral, így a kép nem hazudik. Egyszerre csak egy dolog nőjön a képen.

## 3. Rendezés: ettől lesz jó

Előtte a `PROMPTOK.md` képes része: G1 képterv és G5 képleírás minden filmnél, G2 a fényhez, G4 és G6 új helynél. A `kep nez` után G3 és G7.

Jelenetenként ezt a hét kérdést válaszold meg, mielőtt beírod:
1. **Mi az egy dolog, amit a néző lát?** Egy jelenet = egy ötlet. Ha hang nélkül nézed, értened kell.
2. **Mi történik elöl?** Az első képkockán már álljon a furcsa dolog (F-es dolgozat egy boldog kézben, húzott biztosíték). Ne kelljen várni rá.
3. **Mi változik közben?** Minden jelenetben legyen egy fordulópont: valaki odanéz, megérti, leteszi. Először a szem mozdul, 0,1-0,2 mp múlva az arc, aztán a kéz.
4. **Mit csinál, aki nem beszél?** Mindenkinek legyen legalább két utasítása. A mellékalak reakciója adja az érzelmet.
5. **Hol a tárgy?** Egy olvasható, nagy tárgy jelenetenként. Amit olvasni kell (levél, lista), annak adj külön közelit: `asztal` hely, `thing` kamera.
6. **Más-e, mint az előző?** Váltogasd a méretet (közeli, egész, tárgy) és a helyet. Legalább 4 különböző hely, a pénzes filmben 3.
7. **Mi marad a végére?** Az utolsó jelenet az első képet ismétli, de most már értjük. Itt van a záró két sor (`end`): felszólítás, legfeljebb 2x3 szó.

Bevált fogások: ugyanaz a kompozíció két korban (a nagyfiú helyén egy pillanatra négyéves gyerek); három gyors `beats` az évekre; számláló, ami visszafelé megy; a fordulat tárgya már az első jelenetben ott van, csak nem vesszük észre.

Kerülendő:
- Két ember 0,55 m-nél közelebb (összeérnek), vagy átadás 0,9 m-nél messzebbről (nem ér el).
- Háttal álló főszereplő. Ha az ajtót nézi, `face` 130-150 és `profile` true.
- Felemelt egyetlen ujj, káromkodás, márkanév, valódi ember neve, háttérzene.
- Nagypapa felnőttként mindig napszemüvegben van. A múltban fiatal, a jelenben ősz.

## 4. Mit nézz a képeken (7. és 11. lépés)

A `kep nez` minden hibát kiír, amit mérni lehet. A többit szemmel kell:
- Minden arc látszik, és tudod, ki a főszereplő. Az arc világosabb, mint a háttér.
- A kéz ott van, ahol a tárgy. Nem lóg át testen, asztalon, fejen.
- A tárgy felismerhető telefonon, bélyegnagyságban is.
- A felirat nem takar arcot. Egyszerre legfeljebb egy tábla.
- A múlt meleg arany, a telefonos vagy nehéz jelen hideg kék.
- A lap első képe megállítana görgetés közben? Ha nem, az első jelenetet írd át.

**Képkritikus (2026-12-29).** A `kep nez` lapját úgy bíráld, mintha más készítette volna. Jelenetenként öt pont, 1-5 között:
1. Mit látok először? Ez a jelenet egy fontos dolga?
2. Bélyegnagyságban felismerhető a tárgy és az arc érzelme?
3. Van mélység: előtér, középtér, háttér?
4. A kéz, a láb és a tárgy tényleg összeér, semmi nem lebeg?
5. Van oka és iránya a fénynek, és nyugodt a háttér a fej mögött?

Ami 4 alatt van, ahhoz írj egy konkrét, számszerű javítást (mit, mennyivel), és csak azt a jelenetet rajzold újra. Legfeljebb 3 kör,
utána a képek inkább romlanak, mint javulnak. Ha minden pont legalább 4, kész. Ha a 3. kör után is marad gyenge pont, a legjobb
változat megy tovább, és a hibát írd bele a pull requestbe.

Gyakori hibák és a javításuk:

| Üzenet vagy látvány | Javítás |
|---|---|
| `X keze nem éri el` | vidd közelebb az embert, `side` a másik kéz, vagy `own` pont |
| `X arcát eltakarja` | `from` 15-30 fok, vagy tedd arrébb a tárgyat |
| `a kamera nem fér el` | kisebb `size`, vagy kevesebb név az `on` listában |
| sötét arc | `["glow", "KI", "warm", 1.5]`, vagy világosabb `ido` |
| pici ember egy nagy helyen | `full` helyett `medium`, `on` csak a főszereplő |
| két nagy fej egymásba ér (gyerek és térdelő felnőtt) | a gyerek üljön székre, vagy adja kézbe a tárgyat (`show` egyiknél, aztán a másiknál), ne ő tűzze fel |
| csak a sapka teteje látszik | `height` 0.1, és egyszer nézzen fel (`camera`) |
| kopogás, mutatás hátulról | álljon oldalt az ajtóhoz (`face` 96), és a túlsó keze nyúljon: így látszik |
| ide-oda rángó fej munka közben | a szeme egy ponton maradjon, ne a mozgó tárgyat kövesse |
| túl hosszú film | rövidebb mondat; `sec` nem segít, a szavak döntenek |

## 5. A rajzoló gép

A nehéz munka Erik otthoni gépén megy (`E:\Claude App\motor`, lásd `gep/LEIRAS.md`). Szabályok: csak ebben a mappában, minden nehéz program az `orzo.py` alatt (80 foknál szünet, 86-nál leáll), és ha bármi baj van, leáll a munka.
1. `csomag` kiírja a feltöltendő fájlokat és a jelenetek képszámait. A fájlok a privát *film3d scripts* lapra mennek (`film3d/...`), utána `csomag kint`.
2. A gép minden filmnek külön mappát csinál (`film3d_NEV`), és a `gep/sor.ps1` sorban kirajzolja: előbb gyors előnézet (minden 4. kép), aztán a teljes, 1080x1920, 60 kép/mp. Egy film kb. egy óra.
3. A darabok (4 MB alatt) és a hozzájuk tartozó `sNNN.json` a privát jelenetes lapra kerülnek. Onnan `read_file` hozza le, és a `fogad` lépés rakja össze.
4. Az előnézetet nézd meg, mielőtt a teljes rajz elkészül. Hibás jelenet: javítás, `csomag`, és csak azt az egyet újra.

## 6. Átadás és utána

- `kesz` előtt: `COMMIT_TRAILER` és `PR_TRAILER` beállítva, `python3 tesztek/film3d_teszt.py` zöld.
- A várólista-elemben benne van a film minden mondata. A történetmotor erről ismeri fel, melyik történetből lett film, és milyen számokat hozott. A történet fájlját ne töröld.
- 48 óra után nézd meg, hányan maradtak 3 mp után. Öt film után a legjobban menő témából készüljön több.

## 7. Új hely vagy tárgy

- Hely: egy függvény a `places.py` (vagy pénzes: `penz.py`) fájlban, és egy sor a `helyek.py` táblában (pontok, ülések, hang, szín). Próba: `films/_helyek.json`.
- Tárgy: egy függvény a `things.py` fájlban, a neve a `KINDS` listába itt és az `adat.py`-ban, a hangja a `SOUND` táblába.
- Szereplő: egy sor a `LOOKS` táblában (`actor.py`), magyar neve az `adat.py` `HU` listájában.
- Fény mozgó tárgyban: mindig `shadow=False`, különben villog a talaj.
- Utána: `python3 adat.py keszlet`, hogy a történetíró is tudjon róla.
- Erik saját képe, fotói és az azokból készült képek nem kerülhetnek a nyilvános tárba.


Hirtelen fényugrás egy jeleneten belül (a gép jelzi): nem kell újrarajzolni, `python3 gep/feny.py KLIP.mp4 KEP 40` elsimítja (ha a jelenet első képeinél van: `KEP 0`).
Címke (`tag`) két saját sorral: `["tag", 1.5, 2.9, "SAL", ["MY FRIEND", "SAL"]]`; ha az arc a kép tetején van, `plate` kell helyette, mert eltakarja.
