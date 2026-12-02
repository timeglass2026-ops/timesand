# 6 referencia short elemzése (tulaj, 2026-12-02)

A tulaj 6 virális TikTokot küldött: „elemezd és tanulmányozd minden részét és alkalmazd”. Mindegyik 28-94 mp,
fekete színpad, fehér vonalrajz, arctalan figurák, EGY kiemelő szín. A formát tanuljuk, a figuráikat, történeteiket,
szövegeiket és grafikájukat soha nem másoljuk.

| # | Téma | Hossz | Hook (0. képkocka) | Szerkezet | Vége |
|---|------|-------|--------------------|-----------|------|
| 1 | „Amit tudsz, pénzt ér” (földgömb, fej-polc ikonokkal) | 71 s | $0 → $97 pörgő szám egy figurán a földgömb tetején | probléma → átkeretezés („WRONG”) → tanulás napjai számláló (685) → érték mérő → 5 milliárd ember | nagy arany szám ($935,497) + tanulság sor |
| 2 | Otthon lakni ingyen 22 évesen = csapda | 68 s | ház, RENT $840 → $0 pörög, szavanként jövő felirat | „comfortable TRAP” → két barát, 22 → 26 éves kor számláló | ugyanaz a ház, mint az elején (loop) + „Spend it like it's a DEADLINE.” |
| 3 | Miért kér $1 fizetést a milliárdos | 66 s | CEO SALARY $569,359 → $1 pörgés, hulló érmék | szavanként karaoke felirat, kulcsszó arany, hírnév → adó → részvény → hitel | „FOLLOWING” gomb megnyomása |
| 4 | WHO WINS? Ugyanaz a munka, ugyanaz a fizetés (vevő vs bérlő) | 70 s | kérdés + két figura spotlámpa alatt, SAVED $0 → $42,000 pörög | EGY állandó jelenet 60 mp-ig, YEAR 1 → 10 számláló, két futó érték, mérleg, VEZETÉS-VÁLTÁS többször | „THE HABIT DID.” arany, győztes aranyban izzik |
| 5 | Same salary. Different choices. (költő vs építő) | 28 s | címsor + két szoba, MONTH 01 | MONTH 01 → 12 számláló, „THEN THE SALARY STOPPED.” piros | két sor: piros rossz, arany jó |
| 6 | Igaz történet: a takarító, akiből autógyáros lett | 94 s | „X ONCE HIRED A MAN TO SWEEP...” + seprű tárgy | elutasítások („NO.”), ugyanaz a tárgy visszatér, gyors képváltás | a tárgy visszatér, csend, logó |

## Közös minták (amit alkalmazunk)
1. **Szám a 0. képkockán, és mozog** (pörgő számláló az első 0,5-1 mp-ben). → `counters[].roll`, minoseg ellenőrzi.
2. **Verseny, nem leleplezés**: futó eredményjelző két figura alatt, a vezetés legalább egyszer megfordul. Saját
   adatunk szerint az összehasonlítóknál a nagy szám ELŐTT mennek el az emberek (15-19 mp) → a szám végig mozog. → `score`.
3. **Idő-számláló** (YEAR / MONTH / DAY / életkor) a sarokban: a néző kivárja a végét. → `tick`.
4. **Szavanként jövő felirat**, kulcsszó kiemelő színben, néha EGY ütős szó egyedül, óriási méretben. → legend `punch`.
5. **Fény = ki nyer**: a győztes aranyban izzik, a vesztes szürkül; piros csak veszteségre.
6. **Egy állandó világ**: ugyanaz a két figura ugyanott, csak a világ és a számok változnak (nincs „diavetítés”).
7. **Hook-formulák**: fogadás („WHO WINS?”), kényelmes csapda, „miért teszi a híres X…”, Same X. Different Y.,
   alulról jött igaz történet.
8. **Vége**: egyetlen arany válasz-sor a hookra, az utolsó kép visszautal az elsőre (loop), követés-gomb koppintás.
9. **Hang**: a narráció a 0. másodpercben indul, végig zene-ágy alatta, a számváltásokhoz ketyegés/hang.
   (A hangot itt nem tudtuk leiratozni, a feliratok égetve voltak a képen, azokból olvastuk ki a szöveget.)
10. **Figurák folyamatosan mozognak**: gépelnek, futnak, ünnepelnek, összeroskadnak, mindig azt, amit a szöveg mond.
    → tulaj kérése 2026-12-02: minden formátumban automatikus „eljátszás” (mono/legend/drama `act`, story `action`).

## Mit NEM veszünk át
Hosszúság: náluk 60-94 mp; nálunk a nézői adat (47% maradt) miatt maradnak a mostani határok (mono 16-36 s, legend 30-60 s).
Logók, márkák, valós személyek arca, az ő figuráik és jeleneteik: soha.
