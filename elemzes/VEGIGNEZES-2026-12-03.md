# Végignézés: mitől néznek végig egy Shortot (2026-12-03)

Cél: 10 000 YouTube-megtekintés a héten (most kb. 4 300 / 28 nap). Alap: a saját számaink + 2026-os Shorts-útmutatók.

## A saját számaink
- Nyerő: "10 minutes at bedtime. Who wins?" (25 mp, MONO verseny): 953 megtekintés 13 óra alatt, 54% maradt.
  Az első képen kérdés (WHO WINS?) és két felcímkézett szereplő.
- Bukó: "He said next weekend." (38 mp, kijelentő cím, sima történet): 25% maradt; TikTokon 0:01-nél léptek tovább.
- 100% új néző, legtöbb 13-17 éves fiú: kb. 2 mp alatt döntenek.

## Szabályok (pipeline/vegignezes.py ellenőrzi, CLAUDE_FELADAT 0c)
1. Hossz: mono max 30 mp, house max 36, legend/drama max 42, pulse max 30.
2. Az első képkocka a fordulat vagy a fogadás: pörgő szám, pecsét (FIRED AT 30), vagy két címkés oldal + kérdés.
   Legendánál a csavarral kezdünk, nem a születéssel. A nyitó jelenet max 3,4 mp.
3. Nyitott hurok: a cím vagy a leírás ígér valamit ("Who wins at 60?", "Watch the score flip at 38", "Wait for the last part").
   A választ csak a végén adjuk meg nagy betűkkel, az utolsó kép visszautal az elsőre (újranézés).
4. Újra-horog a közepén (30-75%): punch szó, pecsét, vezetésváltás, "But..." mondat. A versenyben előbb a rossz oldal vezet.
5. 2-4 mp-enként új kép, középen egy jelenet sem hosszabb 4,6 mp-nél.
6. Híres név > általános történet. Legenda-lista: tortenetek/legend-otletek.md (A2 = új ötletek).

## Források
- https://vidiq.com/blog/post/get-more-views-youtube-shorts/ (15-35 mp tesztelése, hurok-befejezés, cím = kíváncsiság)
- https://www.opus.pro/blog/youtube-shorts-hook-formulas (a horog 2-2,5 mp alatt, a válasz a kérdésre a videóban)
- https://virvid.ai/blog/viral-shorts-structures-faceless-2026 (2-3 mp-enként képváltás, a feloldás a végén)
- https://dev.to/bulkdl/hook-engineering-the-science-of-the-first-3-seconds-in-short-form-video-2026-2jp9 (első 3 mp megtartás: 70% fölött erős)
- https://fluxnote.io/guides/youtube-shorts-storytelling-format-2026 (horog, kontextus, konfliktus, feloldás)
