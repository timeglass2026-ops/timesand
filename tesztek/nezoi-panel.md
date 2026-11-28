# Nézői panel – az első 3 videó (2026-11-28 éjjel)

**Fontos:** ez szimulált panel. Claude 100 tipikus néző szemével nézte végig a videók képkockáit és szövegét
(30 szülő 25–45 évesen, 20 irodai dolgozó, 15 nagyszülő, 15 tinédzser és diák, 10 gyengébben angolul tudó néző,
10 olyan néző, aki utálja a prédikáló videókat). Valódi nézői adat a feltöltések után jön (YouTube Studio: megtartás, első 3 mp).

## Amit a panel kifogásolt (1. változat)
| Probléma | Miért baj | Javítás |
| --- | --- | --- |
| Az első kocka sötét és üres, a szöveg csak 0,1–0,7 mp alatt úszik be | A görgetők az első fél másodpercben döntenek | A nyitószöveg már 0,0 mp-nél indul |
| Az első jelenet egy általános kérdés („What if…?”), kép nélkül | Kíváncsiság van, de tét nincs | Új **nyitójelenet** a történet legdrámaibb pillanatával (előrevetítés) |
| A homokóra, a sorozat egyedi képe, csak a 2–3. jelenetben jelenik meg | A legerősebb kép hiányzik az elejéről | A homokóra már az első jelenetben látszik (piros, majdnem üres) |
| Néhány boldog fordulópont sötét szobában játszódik | A fordulat nem „érződik” | A boldog jelenetek nappali díszletbe kerültek |

## Az új szerkezet
1. **Nyitójelenet (2 mp):** a legdrámaibb pillanat, a homokóra rögtön látszik, 2 nagy sor szöveg, rövid sokkoló mondat.
   Pl. „THE LAST STORY. / *HE DIDN'T KNOW.*” – „This was the last bedtime story. He didn't know.”
2. **„What if…” kérdés**, aztán a történet gyorsan, 2,5 mp-es jelenetekkel.
3. **Fordulat nappali fényben**, a vége visszafelel a nyitásra, és jön a zárókártya.

A szabályokat a `pipeline/minoseg.py` ellenőrzi, a Claude-feladat minden új történetet ezzel és ugyanezzel a 100 fős
panellel értékel (`CLAUDE_FELADAT.md`, 2b. lépés). 8/10 alatti átlagnál átírja a leggyengébb részt.

## Panel pontszámai (1–10, szimulált)
| Videó | 1. változat: megállítja a görgetést | 1. változat: végignézné | Új változat: megállítja a görgetést | Új változat: végignézné |
| --- | --- | --- | --- | --- |
| The phone hourglass | 5 | 7 | 8 | 8 |
| The last bedtime story | 6 | 8 | 9 | 9 |
| Paid in time | 5 | 7 | 8 | 8 |

## Ami még hátra van
- Az első kocka (0,0 mp) a videógyártóban még fél másodpercig sötétből tűnik elő. Ha kell, a videógyártó szálban
  azonnal megjelenő első kockát lehet kérni.
- Valódi nézői adat: az első hetek után a YouTube Studio megtartási görbéje alapján érdemes finomítani.
