---
name: film3d
description: Új 3D Nagypapa-film készítése történetből kész videóig (Grandpa Knows, engine/film3d). Akkor használd, ha új filmet kell gyártani, rendezni, javítani vagy a stúdióba tenni.
---
# 3D film készítése

1. Olvasd el végig: `engine/film3d/GYARTAS.md`. Ez a teljes leírás: lépések, adatformátum, rendezés, mit kell nézni a képeken, gyakori hibák. Utána `engine/film3d/PROMPTOK.md`: a 15 prompt, a táblázata megmondja, melyik lépésnél melyik kell.
2. Nézd meg, melyik történetből nincs még film: `forgatokonyvek/3d/*.json`, és a kész filmek: `engine/film3d/films/*.json`. A sorrendet az `elemzes/IRO-MOTOR.md` adja (friss terv: `python3 pipeline/iromotor.py terv`).
3. Nyiss meg egy jól sikerült filmet mintának: `engine/film3d/films/seat14.json` (érzelmes), `films/plates.json` (befektetős, látványos), `films/laces.json` (két kor egymás mellett).
4. Menj végig a `gyart.py` lépésein sorban: vazlat, rendezés kézzel, ellenor, rajz, hang, terv, kep, csomag, rajzolás a gépen, fogad, vag, kesz.

Amit soha ne hagyj ki, akkor sem, ha gyors a munka:
- A `kep nez` összesítő lapját **meg kell nézni**, jelenetenként, a leírás 4. fejezete szerint. Ami nem tetszik, azt javítsd, mielőtt a gép rajzolna.
- A kész film összesítő lapját is meg kell nézni (`vag` után).
- `0 hiba` nélkül nincs következő lépés. A legrosszabb két jelenetet akkor is írd át jobbra, ha nincs bennük hiba.
- A rajzoló gépen csak a `gep/LEIRAS.md` szerint, mindig az `orzo.py` alatt.
