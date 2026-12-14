# engine/anim: the animation + editing toolkit

Owner 2026-12-14: "animate properly, max effort, build yourself a pro editing + animation add-on" (references:
pureobsession "Who's pulling?" and the arc_success conveyor / DISCIPLINE film). This package makes short films
where characters really act, the camera moves like a film camera and the edit is cut on the story beats.

| module | what it does |
|---|---|
| `core.py` | easing (30+ curves), keyframe `Track`, noise, critically damped follow |
| `rig.py` | 2D skeleton (FK + 2-bone IK), body kinds (adult/old/kid/woman), looks (hero, extra, grandpa ...), props |
| `acts.py` | acting: walk/run/stairs with planted feet, climb, fall, drop, get up, sit (boss/write/laugh ...), puff, gestures |
| `camera.py` | keyed moves, smooth follow, parallax depth, handheld drift, shake, zoom punch |
| `sets.py` | full-frame lit places: `den` (Grandpa now), `apartment` (1976 kitchen + TV room), `stairs` (metaphor world) |
| `fx.py` | bloom, colour grades, grain, rain, lightning, smoke, cigar puffs, sparks, debris, sun, clouds, money storm |
| `text.py` | boxed caps captions, word-by-word subtitles, counters, year tickers, big numbers |
| `audio.py` | synthesized foley + ambience (steps, thud, thunder, rain, fire, puff, whoosh, coins ...) |
| `film.py` | the editor: shots, transitions, voice, foley, parallel render, `validate()` |
| `qa.py` | motion report vs the references + contact sheet |

Render: `python -c "from anim import film; import json; film.render(json.load(open('anim/examples/one-hour-a-night.json')), 'out.mp4')"`
(needs `KOKORO_DIR` for the voice). Check: `python -m anim.qa out.mp4` (target: mean motion >= 2.5,
>= 80% moving frames, nothing frozen > 1.2 s).

In the pipeline: a script with `"format": "film"` and the film spec in `"script"` goes through
`napi.make_video` -> `anim.film.render`; `minoseg.film_problems` checks it.

## Grandpa (owner 2026-12-14)
Rich, cool, wise boss: dark suit, flat cap, white beard, gold tie, gold watch and ring, cigar. He sits deep in his
leather wingback in the den (`"seat": "chair"`), puffs (`puff`), points with the cigar (`gesture` point), waves it
off, leans in. Young Grandpa (`young_grandpa`) is the white hero with the same flat cap, so you know him at any age.

## Film spec
```json
{"format": "film", "title": "...", "fps": 30, "seed": 7, "turn": 6,
 "shots": [ {"name": "punch", "set": {"name": "den"}, "dur": 2.6,
             "narration": "Put the phone down, kid.", "voice_at": 0.35, "sub_gold": ["kid."],
             "actors": [...], "camera": {...}, "text": [...], "trans": {...}, "fx": {...}, "sfx": [[t, "boom", 0.5]]} ]}
```
A shot lasts `max(dur, voice_at + voice + tail)`. Actor times are shot-local seconds (negative = already going
when the shot starts). `turn` = the shot index where the story turns (TikTok drop sync, reported as `turn_time`).

### Sets and their coordinates (world px, floor/ground y)
- `den` floor 1400. Wingback at x 300 (`"seat": "chair"` puts the sitter in it, hand on the armrest, armrest drawn
  over the hips). Rug centre 560, side table 550, window 540-940, bookshelf 1060-1530. Kid on the rug: `x 700, f -1,
  sit floor_phone seat [700, 1382]`. Options: `fire`, `chair_x`, `chair_s`, `desk` (x), `rain`.
- `apartment` floor 1400, 1976 at night, rain. Kitchen x 0-1080: door at the left (`door`: 0..1 or a track), table
  x 490-790 (top y 1200), chair seat `[492, 1262]`, desk point `[610, 1192]`, book on the table (`book_glow` track).
  Wall 1100-1200. TV room x 1200-2300: couch 1400-1870 (seat y 1270), lamp 1335, coffee table with bottles 1930-2080,
  TV 2140. Adults h 480 fit the furniture.
- `stairs` the metaphor world: block i at `(120 + 120 i, 1500 - 64 i)`, its top = y - 32; ground left of block 0 = 1532.
  `grow` (blocks visible, track), `break` [t, first, count], `strikes` [t ...], `storm` 0..1, `sky` 0 night .. 1
  sunrise (track), `summit` index (a rock plateau above the clouds), `sun_screen` [x, y]. Characters h 320.

### Actors
`{"id", "kind": adult|old|kid|woman, "h", "look", "x", "f": 1 right | -1 left, "props": {"r": "cigar"}, "z",
"alpha": track, "neck_add"/"lean_add": acting tracks, "do": [...]}`

Looks: `grandpa`, `grandpa_cane`, `young_grandpa`, `hero`, `extra` (grey people), `dim`, `kid`, `woman`, `line`,
`silhouette`. Props: cigar, cigar_mouth, phone, glass, bottle, book, block, briefcase.

Actions (`"do"`): `walk|brisk|trudge|sneak|run|old` (`to`, `speed` px/s; follows stairs), `stairs`, `climb`,
`idle`, `pose`, `turn`, `fall`, `slip`, `drop` (`to`: the ground gives way, gravity fall), `getup`, `sit_down` (`seat`),
`sit` (`style`: idle, write, type, slump, phone, boss, floor, floor_phone, laugh; `seat`, `desk`), `stand_up`, `lie`,
`crouch` / `place` (`at`), `cheer`, `point`, `reach`, `climb_up`, `puff` (cigar), `gesture` (`kind`: point (`at`),
wave_off, lean_in, open, count). A `"props"` key on an action switches props from that moment.

### Camera
`{"keys": [[t, [x, y], zoom, ease]], "rot": track, "follow": "id", "follow_offset": [dx, dy], "follow_lag": 2-6,
"shake": [[t, len, px]], "punch": [[t, amount]], "drift": 1}`

### Edit
`trans`: cut, fade, flash, whip (`dir`), iris (`at`), zoom (`at`), bubble / unbubble (`at` cloud, `head`: Grandpa's
head on screen). `speed`: time remap track (slow motion, ramps). `letterbox`, `grade` (den, past, storm, warm,
gold, night), `bloom`, `vignette`, `grain`.

### Text and effects
`text`: `{"t", "dur", "box": "CAPS LINE", "gold": [...]}`, `{"counter": [a, b], "prefix", "suffix"}`,
`{"year": [1987, 2026], "x", "y", "size"}`, `{"big": "1976", "sub": "AGE 25"}`. Subtitles come from the narration
(`sub_gold` words in gold). `fx`: `{"coins": [{"t": 2.2, "n": 34, "dur": 1.4}]}` money storm, `"sparks"`,
`"smoke": false`. Foley comes from what the actors do; set ambience is automatic; `sfx` adds more.

### Threads (ROPE, owner 2026-12-14)
`"threads": [{"from": "young:r_hand" | [x, y], "to": "gm:l_hand" | [x, y], "t": [t0, t1], "sag": 40, "tension": 1.0,
"drop": t, "grow": 0.6, "a": 1.0, "w": 4.0}]` - the glowing gold thread of the ROPE stories (anim/thread.py), drawn
after the actors; endpoints follow actor joints; `drop` = the holder lets go and it falls. Example:
`examples/rope-nobody-bet-on-us.json` (Grandpa + Grandma climb together, turn = the summit).
