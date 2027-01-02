# A 15 prompt, amivel minden 3D film készül

Erik kérése (2026-12-29): mind legyen benne a motorban. Itt az áll, melyik lépésnél melyiket kell végigcsinálni.
Ha valami ütközik a `CLAUDE_FELADAT.md` 0s részével vagy a `GYARTAS.md`-vel (24 mp, 58-65 szó, 3D kinézet), azok az erősebbek.
Segédügynök és külön beszélgetés nem kell hozzá: ugyanabban a menetben, röviden. A közbenső listákat nem kell elmenteni.

| Mikor | Prompt |
|---|---|
| ötlet | F7 minta szerkezete |
| fordulat | F4 kitalálhatatlan fordulat, pénzes filmnél F8 is |
| váz | F2 de / ezért, F3 kiérdemelt érzelem |
| szöveg | F1 nyitómondat-verseny |
| kész szöveg | F5 kegyetlen néző |
| rendezés (`vazlat` után) | G1 képterv, G5 képleírás |
| új helyszín | G4 lakott tér, G6 kötött színek |
| fény | G2 filmes fény az arcon |
| `kep nez` | G3 képkritikus, G7 első képkocka és borító |
| 48 órás számok után | F6 lemorzsolódás |

## Forgatókönyv

**F1. Nyitómondat-verseny.** Írj 10 nyitómondatot, mind más típus: eredmény, ellentmondás, szám, titok, tárgy, lehetetlen helyzet,
státuszváltás, rejtett kilét, visszaszámlálás, vallomás. Legfeljebb 10 szó, konkrét furcsa tény, nem kérdés. Mindegyikhez: milyen kérdés
marad nyitva? Dobd ki, amelyikre a film nem ad választ. A legjobb három megy a `first_lines` mezőbe, az első helyezett indoka a `strongest`-be.
A megrendelésben kért `nyitas` típus legyen köztük, és ha egyenlő, az nyer.

**F2. De / ezért.** 6-8 esemény, köztük csak DE vagy EZÉRT állhat. Ahol csak „és aztán” illik, az az esemény kiesik vagy átíródik.
Legalább 3 DE, az utolsó a fordulat.

**F3. Kiérdemelt érzelem.** Négy kép szöveg nélkül: HIÁNY (látszik, kinek mi hiányzik), VÁLASZTÁS (egy kézzel végzett apró tett),
REAKCIÓ (a másik arca vagy keze), VÁLTOZÁS (az első kép helye vagy tárgya, de már mást jelent). Ugyanaz az egy tárgy (`targy`) van az
elsőn és az utolsón. Az érzelmet a narráció nem nevezi meg (sad, love, regret, miss).

**F4. Kitalálhatatlan fordulat.** Írd le az 5 befejezést, amire egy átlagos néző tippelne: mind tiltott, a három legvalószínűbb megy a
`tippek` mezőbe. Írj 5 másikat, ami a már látott tényekből következik, új szereplő és véletlen nélkül. Kerüld, ami már sokszor volt: haldokló
ember, pénz, ami időt vesz, „most már az enyém a hely”. Az nyer, amelyiktől az 1. mondat utólag mást jelent. Legyen kép, ami előre elárulja.

**F5. Kegyetlen néző.** Csak a `say` sorok alapján, mintha más írta volna. Soronként: mit várok, és 1-10 között mennyire görgetnék tovább.
5 fölött a sort át kell írni. A végén: betartotta-e a film az 1. mondat ígéretét? A pontok a `notes_hu` mezőbe kerülnek.

**F6. Lemorzsolódás.** Csak mért filmre (YouTube, 48 óra után). Hol esik a görbe, mit mondott és mit mutatott ott a film? Három ok
valószínűség szerint, a konkrét szavakra és képre mutatva, mindegyikhez egy átírt sor. Írd oda, melyiket nem lehet egy filmből bizonyítani.
Szabály csak abból lesz, ami legalább 3 filmnél ugyanúgy látszik.

**F7. Minta szerkezete.** A felkapott videóból (`elemzes/IRO-MOTOR.md`, pattern) csak a szerkezet jöhet át: mi a feszültség, hol fordul, mi
marad nyitva. Más szereplő, hely, tárgy, mondat. Ha az eredeti felismerhető belőle, kiesik.

**F8. A szám mögötti ember.** Befektetős film: két ember, azonos kezdet, egyetlen apró különbség. Az összeget mindig a program számolja
(`iromotor.py szamol`). A pénz 2-4 soron át egy helyen nő. A fordulat megmutatja, mi volt valójában a szám: évek, vacsorák, egy ember. Az utolsó
mondat nem tanács.

## Kép

**G1. Képterv.** Rendezés előtt minden jelenet egy sor: [mettől-meddig] kameramozgás és kivágás | ki | egy mozdulat | hol, mikor | fény,
hangulat | hang. 8-11 jelenet, két egymás utáni nem lehet azonos méretű és szögű. A 4-6. mp-ben új hely vagy új tárgy. Hang nélkül is érthető.
Ez a sor lesz a jelenet `name`, `camera`, `do`, `opts` és `sound` mezője.

**G2. Filmes fény az arcon.** Minden fénynek látható oka van (ablak, lámpa, kandalló, telefon). A főfény elöl-oldalról jön, soha nem a
kamera felől. A derítés gyengébb és ellentétes színű, hátulról peremfény választ le a háttérről. Az arc a kép legkontrasztosabb pontja, a fej
mögött nyugodt a háttér. Az árnyékhatár nem az arc közepén fut: ha igen, apró, nagyon gyenge fény az áll mellé. A sarkokat előtérbe tett tárgy
sötétíti. Fényerőt előbb felezz vagy duplázz, aztán finomíts. Eszközök: `opts.ido`, `fx` `glow`, a hely saját fényei (`rig`).

**G3. Képkritikus.** A `GYARTAS.md` 4. fejezete: öt pont, 1-5, legfeljebb 3 kör.

**G4. Lakott tér.** Új helynél előbb felülnézeti alaprajz (kamera, emberek, fény iránya), aztán egyszerű tömegek a kamerából nézve, és csak jó
kompozíció után részletek. 6-10 hétköznapi tárgy, ami elárulja, ki él itt, kettő kopott. Fa, üveg, bőr, fém külön érdességgel. Az előző
változat marad meg, amíg az új nem jobb.

**G5. Képleírás.** A legfontosabb két jelenetről (az első és a fordulat) írj 30-80 szavas leírást, a fontossal elöl: ki, mit csinál a kezével,
milyen stílus, hol, fény, objektív, mélység, hangulat. A Blender-jelenetet ehhez mérd. AI-képet nem teszünk a filmbe, a kép 3D marad.

**G6. Kötött színek.** Jelenetenként 3 szín, mindegyik egy konkrét dologhoz kötve (napfény, árnyék, a fontos ruha vagy tárgy). A fontos tárgy
színe sehol máshol nem szerepel a képen. A múlt meleg arany, a nehéz jelen hideg kék.

**G7. Első képkocka és borító.** Három terv: egy arc, egy tárgy, legfeljebb 3 elem, 2-4 szavas felirat, ami nem a címet ismétli, hanem kérdést
nyit. Nem árulja el a fordulatot, és nem ígér olyat, ami nincs a filmben. Bélyegnagyságban 3 mp alatt érthető. A legjobb lesz az első jelenet.

Források: https://claude.ai/artifact/1TaGumHeNnaYmkBV7AuyGY
