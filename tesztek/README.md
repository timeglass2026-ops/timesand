# Tesztek (100 szimulált felhasználó)

- `python3 tesztek/sim100.py . 100` — 100 különböző beállítású és szokású producer 7–10 napja hamis órával,
  hamis GitHub/YouTube/Meta szerverrel, véletlen hálózati hibákkal és gyártási hibákkal. Ellenőrzi: nincs dupla időpont,
  nincs posztolás jóváhagyás nélkül, elutasított nem megy ki, nincs dupla feltöltés, nem vész el történet, az
  esedékes videók kikerülnek, az összesítő egyezik. (Kell hozzá: `pip install requests numpy pycairo pillow`.)
- `node tesztek/dash100.js docs 100` — 100 felhasználó kattintgat a pulton telefonon, tableten és gépen, lassú,
  ütköző és hibás GitHub-kapcsolattal. Ellenőrzi: nincs JS-hiba, nincs vízszintes görgetés, nincs XSS, csak
  szabályos állapotváltások mennek ki, frissítés után nem ugrik vissza a kártya. (Kell hozzá: Playwright.)
- `python3 tesztek/kivancsisag_teszt.py` és `python3 tesztek/ytcsapat_teszt.py` — a YouTube-csapat ellenőrzései: nyitott kérdések,
  cím, szókeret, hol mennek el a nézők, fejezetek.
- `python3 tesztek/meta_teszt.py` — rossz Facebook-kulcsnál a videó az első körben lezárul (nem vár még két futást),
  átmeneti hibánál viszont marad a 3 próbálkozás.
- `python3 tesztek/szinkron_teszt.py` — a feldolgozó a legfrissebb állapotból indul-e akkor is, ha a kulcsteszt
  közben kicserélte a TikTok-tokent (az új token megmarad, más helyi változás leállítja a szinkront).
- `python3 tesztek/ujragyartas_teszt.py` — az újragyártás megáll, ha hamarosan közzététel jön (nem késnek a posztok),
  és a legkorábban kikerülő videóval kezd.
- `python3 tesztek/lejatszo_teszt.py` — a telefonos videómásolatnál csak a különbség megy fel a GitHubra, és az időtúllépést
  újrapróbálja (különben a kész videóhoz néha nem lett lejátszható másolat).
