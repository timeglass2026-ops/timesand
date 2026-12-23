# engine/anim: the animation + editing toolkit

Owner 2026-12-14: "animate properly, max effort, build yourself a pro editing + animation add-on" (references:
pureobsession "Who's pulling?" and the arc_success conveyor / DISCIPLINE film). This package makes short films
where characters really act, the camera moves like a film camera and the edit is cut on the story beats.

| module | what it does |
|---|---|
| `core.py` | easing (30+ curves), keyframe `Track`, noise, critically damped follow |
| `rig.py` | 2D skeleton (FK + 2-bone IK), body kinds (adult/old/kid/woman), looks (hero, extra, grandpa ...), props |
| `acts.py` | acting: walk/run/stairs with planted feet, climb, fall, drop, get up, sit (boss/write/laugh ...), puff, gestures |
| `camera.py` | keyed moves, smooth follow, parallax depth, handheld drift, shake, zoom punch, cut-in |
| `biz.py` | business places for BIZ: set `lot` (car dealership, car wash, coffee shop) |
| `sets.py` | full-frame lit places: `den`, `apartment` (1976), `stairs` (metaphor world), `office` (night, rain), `street` (rain, neon), `bar` (Grandpa's own bar) |
| `fx.py` | bloom, colour grades, grain, rain, lightning, smoke, cigar puffs, sparks, debris, sun, clouds, money storm |
| `smoke.py` | the smoke transition: Grandpa blows the smoke up, looks up, the story appears in the cloud over his head, cut (and the way back) |
| `atelier.py` | the painted figures: bodies, clothes, hair, hands, lit from a normal map; `WARDROBE` of outfits |
| `rooms.py` | painted materials (wood, leather, velvet, rugs) and the repainted `den` and `home` |
| `text.py` | boxed caps captions, word-by-word subtitles, counters, year tickers, big numbers |
| `audio.py` | synthesized foley + ambience (steps, thud, thunder, rain, fire, cigar draw + exhale, cough, smoke swell, whoosh, coins ...) |
| `film.py` | the editor: shots, transitions, voice, foley, parallel render, `validate()` |
| `qa.py` | motion report vs the references + contact sheet |

Render: `python -c "from anim import film; import json; film.render(json.load(open('anim/examples/name-your-price.json')), 'out.mp4')"`
(needs `KOKORO_DIR` for the voice). Check: `python -m anim.qa out.mp4` (target: mean motion >= 2.5,
>= 80% moving frames, nothing frozen > 1.2 s).

In the pipeline: a script with `"format": "film"` and the film spec in `"script"` goes through
`napi.make_video` -> `anim.film.render`; `minoseg.film_problems` checks it.

## Grandpa (owner 2026-12-14)
Rich, cool, wise boss: gentleman's three-piece pinstripe suit (wine tie, gold tie bar, pocket-watch chain, pocket
square), flat cap, white beard, BLACK-frame sunglasses, big gold watch that glints when he gestures, gold ring,
cigar, and his walking cane always in hand (planted in front of his knees when he sits). Looks: `grandpa` /
`grandpa_cane` (all of it), `grandpa_free` (no cane), `grandpa_bare` (no shades). He sits deep in his wingback in
the den (`"seat": "chair"`) or in the booth of his own bar (`"seat": "booth"`), puffs (`puff`), points with the
cigar (`gesture` point), waves it off, leans in; standing he can `gesture` and `puff` too. Young Grandpa
(`young_grandpa`) is the white hero with the same flat cap, so you know him at any age. His mouth moves with the
voice (lip-sync) in every shot where he is on screen (`"talks": false` to stop it, `"voiceover": true` on the shot).
He also moves with his words (talk beats, automatic): a slow nod, chin-up or lean on the stressed words (gold
subtitle words, numbers, long words, phrase starts; at most one per 0.85 s), the cigar hand marks the beat a moment
earlier, and his head drifts a little while the line runs. Off during puffs and walks; the hand stays out of
explicit gestures. `"beats": false` on a shot turns it off.

## Old money look (owner 2026-12-21, from our profile picture)
"Ilyen kellene hogy legyen a stílus, minden kiegészítő, minden ilyen old money maffia elegáns." `oldmoney.py` holds
the props: gilt leather `library` (ornaments globe / lion / clock per shelf), `brass_globe`, `gold_lion`,
`mantel_clock`, cut-crystal `decanter` + `tumbler`, crystal `ashtray` with a smoking cigar, brass `table_lamp`,
`chesterfield` diamond tufting + `nailheads`, and the mirror `polished_desk`. Grandpa wears a near-black chalk-stripe
three-piece with a warm bronze edge (`SUIT_EDGE`, reads like lamp rim light), black silk tie, gold cufflinks, black
tweed cap. Den options: `library` (default true), `globe` (floor globe by the window), `desk_fg` (foreground desk
with decanter, glass, ashtray; false = the old blurred sofa). The bar's booth is chesterfield too, with a crystal
tumbler.

### The cigar is heard, Grandpa coughs, the story comes out of the smoke (owner 2026-12-15: "A szivarnak is legyen hangja és köhögjön is néha a papa, hogy még életű legyen, és a cigi füstből menjen az a kép a storyba, az vagány lenne")
- Cigar sound: every `puff` plays two short draws (the lips on the cigar, air pulled through the leaf, the ember
  crackling) and a long relaxed exhale, about 8 dB under the voice (it used to be 18 dB under and nobody heard it).
- Cough: `{"do": "cough"}` (seated or standing; `"variant"` 0-2, else picked) = an old smoker's fit: a quick gasp,
  two or three coughs (variant 2: one cough and a throat clear), the near hand comes up as a fist in front of the
  mouth with the cigar turned away (its ember dims), the body jerks forward on every cough, the face screws up,
  small puffs of smoke come out when he holds a cigar. The sound goes through his voice chain (same mic and room).
  Easiest from the shot: `"cough": "before"` (the fit right before his line, after the shot's transition; the
  line waits for it) or `"cough": "after"` (after the line; the next line waits). With no cough written anywhere,
  about every second film gets one by itself: in the first den shot that comes back from the story (not the
  opener, the hook, the turn or the last shot). `"cough": false` on the film = never. At most one per Short.
- Smoke transition: `trans` `smoke` (into the story) / `unsmoke` (back to Grandpa). A `bubble` / `unbubble` next
  to a shot where Grandpa holds a cigar is played as smoke automatically; `{"type": "bubble", "style": "cloud"}`
  keeps the thought cloud, `"smoke": false` on the film turns it off.

### The way into the story: he blows the smoke up, looks up, the story is in the cloud, cut (owner 2026-12-21: "Úgy legyen az átmenet ahogy kifújja a füstöt, fel néz és ott jelenik meg a füstfelhőben a történet és onnan van vágás a történetre")
`smoke` / `unsmoke` are played this way ("style": "exhale", the default) whenever Grandpa is in the shot on his side
of the cut (office front-on or den side-on):
- Way in (2.15 s): a quick pull on the cigar (the ember flares, one draw is heard), he tips his head back, looks up
  (the face moves up the head, nostrils, brows up, the cap's brim tips) and blows the smoke UP through round lips: a
  thin dense jet rises past his face and billows into a cloud over his head. The story appears inside the cloud
  (from its heart outwards, smoke round its ragged edge; its light catches his sunglasses), the camera rises with
  the smoke and drifts into the cloud, then a hard CUT to the story. The story's line starts at 1.05 s, over the
  cloud (his lips are closed again by then); its subtitles stay full size on top.
- Way back (1.35 s): a cut to Grandpa still looking up at the cloud with the story's last picture fading in it; the
  cloud thins away upwards, his eyes come down to the kid and the camera eases into the shot's framing; his line at
  0.9 s (an automatic cough comes after the look down).
- How: the film puts `blow_up` at the end of Grandpa's shot (way in) or `look_back` at its start (way back) into his
  timeline (`anim/acts.py`; pose keys `_look_up` `_blow` `_draw` `_flare` `_glow`, also read by the office's
  front-on Grandpa in `anim/boss.py`), lays two camera moves over his shot (`Camera.add_override`) and draws the jet,
  the cloud and the story in it in `smoke.exhale_composite` on the same clock (`smoke.blow_phases` /
  `back_phases`). A longer `"dur"` (up to 1.4x) stretches it all; shorter is not allowed. Sounds: `draw`, `blow`, a
  soft `smoke` swell.
- `{"type": "smoke", "style": "fill"}` = the first version (the smoke fills the frame and the story forms in it).

## Faces (owner 2026-12-14: "more lifelike mimics")
Every figure blinks and has eyebrows, lids, cheeks and a mouth. `"face"` on an actor: a name, or a track
`[[0, "cool"], ["v1-0.3", "smirk"]]` (blends over 0.28 s). Names: neutral, smile, grin, laugh, smirk, cool, angry,
shout, sad, cry, worried, surprised, scared, focused, tired, proud, bored, hopeful.

## Film spec
```json
{"format": "film", "title": "...", "seed": 7, "turn": 6, "palette": "teal_orange",
 "shots": [ {"name": "punch", "set": {"name": "bar", "neon": "gold"}, "dur": 2.6,
             "narration": "Put the phone down, kid.", "sub_gold": ["kid."],
             "actors": [...], "camera": {...}, "text": [...], "trans": {...}, "fx": {...}, "sfx": [[t, "boom", 0.5]]} ]}
```
Timing follows ONE continuous voice track ("tight", default): a narrated shot lasts exactly its line plus the
natural pause after it, so the voice never stops for dead air. `dur` counts only for shots without narration, the
turn shot, the last shot (+ `tail`) and shots with `"keep": true` (an action that must finish). `voice_at` is set
automatically (only shot 1 may need it). Times anywhere in a shot may be relative: `"v0"` (the line starts), `"v1"`
(it ends), `"d"` (the shot ends), with offsets (`"v1-0.3"`, `"d-0.5"`) or `"40%"` - use them, the voice length is
only known at render time. Actor times are shot-local seconds (negative = already going when the shot starts).
`turn` = the shot index where the story turns (TikTok drop sync, reported as `turn_time`). Films render at 60 fps.
`palette`: golden, teal_orange, cold, rose, emerald, amber, silver, classic (default: picked from the title).
`"aspect": "16:9"` = a 1920x1080 long video (camera zooms x `wide_zoom` 0.68, text mapped, long limits in
`validate`: 40-90 shots, 600-1100 words). In 16:9 a talking shot of 3.8 s or more gets an editor's punch-in: one
hard cut to a 16% tighter frame on Grandpa's strongest word (not in the first 1.3 s or the last 1.1 s, not on a
follow camera or a shot that already zooms a lot). `"punch_in": false|true` on the film or a shot overrides it.

### Sets and their coordinates (world px, floor/ground y)
- `den` floor 1400. Wingback at x 300 (`"seat": "chair"` puts the sitter in it, hand on the armrest, armrest drawn
  over the hips). Rug centre 560, side table 550, window 540-940, bookshelf 1060-1530. Kid on the rug: `x 700, f -1,
  sit floor_phone seat [700, 1382]`. Options: `fire`, `chair_x`, `chair_s`, `desk` (x), `rain`, story props below.
- `apartment` floor 1400, 1976 at night, rain. Kitchen x 0-1080: door at the left (`door`: 0..1 or a track), table
  x 490-790 (top y 1200), chair seat `[492, 1262]`, desk point `[610, 1192]`, book on the table (`book_glow` track).
  Wall 1100-1200. TV room x 1200-2300: couch 1400-1870 (seat y 1270), lamp 1335, coffee table with bottles 1930-2080,
  TV 2140. Adults h 480 fit the furniture. Seats `chair` (and `chair2` with `empty_chair`). Story props below.
- `stairs` the metaphor world: block i at `(120 + 120 i, 1500 - 64 i)`, its top = y - 32; ground left of block 0 = 1532.
  `grow` (blocks visible, track), `break` [t, first, count], `strikes` [t ...], `storm` 0..1, `sky` 0 night .. 1
  sunrise (track), `summit` index (a rock plateau above the clouds), `sun_screen` [x, y]. Characters h 320.
- `office` floor 1400, 1976-84 at night: window wall with blinds on the city, 3 desks at x 360 / 1160 / 1960 with
  green lamps and glowing computers. Seats `desk1`-`desk3` (`"seat": "desk1"` + `sit` style `type` / `write` /
  `slump`). Options: `lamps` [1, 0, 0], `rain`, `screens`, `screen` (green / amber).
- `street` floor 1400, rainy night: facades, streetlamps, wet sidewalk x -1500..4500, the bar's neon sign over its
  door at `bar_x` (1520). Options: `sign` (default BAR), `neon` (colour name: pink, gold, teal, red, blue, green,
  purple, white), `car` (x of a parked car in front), `car_col` (red, pink, gold, white, blue, black = a shiny
  show-off car), `steam_x`, `rain`. `"season": "winter"` = snow on the roofs and the sidewalk, snowfall (`snow` 0..1),
  no rain, warm shop windows; `"lights": true` = a string of coloured bulbs over the shops (winter only).
- `bar` floor 1400: backlit bottles, mirror, counter x 120-1300 with stools `stool1`-`stool3` (330 / 640 / 950),
  Grandpa's leather booth `"seat": "booth"` ([1750, 1262], table to his right) under the pink "GRANDPA'S" neon.
  Options: `era` now (rich) | old, `sign` (wall neon, default WHISKEY / BAR), `neon`, `booth_sign`, `booth_neon`.

### Business places: set `lot` (engine/anim/biz.py, BIZ format, owner 2026-12-21)
Floor 1400; people h 400-440 next to the cars (cars are 1000 px long). `kind`:
- `cars` car dealership: glass showroom x 0-1250 (show car on a lit turntable, "0% DOWN" poster, sales desk with seats
  `desk` (salesman, `sit` style write) and `client`), lot cars at x 1950 / 3050 / 4150 with yellow price stickers,
  bunting on poles, a waving air dancer (`dancer` x | false). `cars`: [{"x", "col", "price", "f"}] or a count.
  `sold`: [[t, car index]] = a red SOLD banner slams onto that car (boom + sparkle by itself).
- `wash` car wash: tunnel x 300-1900 with water jets, foam and two spinning brushes, a car rolling through (`car_x`
  track, default 800 -> 1400 over 8 s, `wash_col`), queue cars at x 2700 / 3750, price board (`price`).
- `coffee` coffee shop: brick front x 100-1800, warm window, espresso steam, chalkboard (`price`), counter with
  steaming cups, stools `stool1`-`stool3` (x 520 / 780 / 1040), striped `awning` (colour name), string lights.
All kinds: `sign` (the name in neon; on a dark plate in daylight), `neon`, `time` golden | day | night (dealership
at night: searchlights), `rich` (gold trim + red carpet). Camera zoom ~0.85-1.1 shows a car and a person.

### Story props: the sad beats (2026-12-15, for the storyteller: time stories very sad)
Set options on `den` and `apartment` (times are shot time, `"v1-0.3"` style works):
- `"empty_chair": true` - den: Grandma's plum velvet wingback across the rug (x 860, facing Grandpa), her knitted
  shawl over the back, her reading glasses on the armrest (`{"x", "shawl", "glasses", "col"}`); apartment: a second
  chair across the kitchen table, her place still laid (`{"plate": false}` to clear it). Seat `"chair2"`: sit
  somebody in it and fade them out with the actor's `"alpha"` track (`[[0, 1], [0.8, 1], [2.2, 0]]`) = she is gone,
  the chair stays (its arm is drawn solid over a fading sitter). When the den lamp is off, moonlight finds the chair.
- `"coat": true` - a bentwood coat stand with his overcoat and fedora (den x 1130, apartment x 372). `{"on": track,
  "x", "hat", "scarf": true (a red scarf), "col"}`: fade `on` to 0 = the coat is gone, the stand stays empty.
- `"lamp_out": t` (den floor lamp, apartment TV-room lamp) / `"bulb_out": t` (apartment kitchen bulb): the bulb
  flickers for 0.5 s and dies at t, the room sinks into the dark (crackle sound by itself). `"lamp_off": t` = somebody
  switches it off (click), `"lamp_on": t` = dark until t, then switched on. `"lamp": 0..1 | track` = direct.
- `"phone": true | "rotary" | "wall" | "mobile"` + `"ring": t | [t0, t1] | [[t0, t1], ...]` - den: a black rotary
  telephone on the side table (or a smartphone that lights up and buzzes); apartment: the mustard wall telephone by
  the calendar (or a smartphone on the table). While it rings the handset jumps, shake marks show and the bell
  (brr-brr every 2.2 s) or the buzz (every 1.1 s) plays by itself. Nobody picks up = the saddest beat.
- Sounds for `"sfx"` (`[[t, name, gain]]`): `audio.NAMES` (also `phone_ring`, `phone_buzz`, `click`, `fizz`,
  `heart`, `tick`); loop beds for `"beds"` (`[[name, gain]]`): `audio.BEDS` (`clock` = a slow tick-tock, time
  running out; rain, fire, tv, wind, write). `validate` rejects unknown names.

### Story places: where the stories happen (2026-12-15, owner: "Grandpa may always tell it from the same place, but in the stories and the comparison videos the place must always be different, always varied")
Grandpa narrates from the `den` (always the same room: the brand). The story shots go somewhere else every video
(`pipeline/helyszin.py` checks it). Six places in `anim/places.py` on top of apartment / office / street / bar /
stairs. Every one takes `"time"`: `day` | `golden` | `dusk` | `night` (evening, sunset, morning work too) and the
outdoor ones `"season"`: `summer` | `autumn` | `winter` (snow falls) and `"rain"`: 0..1, so the same place never
looks the same twice. Each one has its own sound bed (birds or crickets, the surf, a diner's murmur, the room hum).
Floor y 1400 everywhere; seats by name like the den's chair (`"seat": "bench"`):
- `park` (default golden autumn): trees in the season's colours (bare + snow in winter), skyline, lamp posts that
  light up at dusk, a bench at x 380 (`bench` [320, 1278], `bench2` [450, 1278]), a swing set at x 1060 (`swing`
  [1088, 1262]) and a slide at 1760. `"swing": 0..1 | track` swings the EMPTY swing (somebody used to sit there).
  `"hospital": {"x": 2560, "window": 1, "kid": 0, "arms": 0, "sign": 0, "door": 0}` (each a number or a track) = a dark hospital
  block across the park with ONE lit window on the top floor, centre at world (x, 840): a child fades in behind it
  (`kid`), her hands go up to catch (`arms`), the red cross on the roof lights up (`sign`), the entrance at (x, ground) lights up (`door`).
- `home` (default dusk): today's family living room, cool grey-blue walls (never like the warm den): big window on
  the street (the season outside), terracotta sofa facing the TV (`sofa` [400, 1262], `sofa2` [600, 1262]), family
  photos, floor lamp, rug with toys (a kid on the floor at about x 980). `"christmas": true` (tree with twinkling
  lights, star, gifts; season winter), `"tv"`: true (default, a show plays and lights the room), `"toys"`,
  `"lamp"`: true, `"sofa_col"`.
- `diner` (default night): 1960s diner: the window booth (`booth` [170, 1262] facing right, `booth2` [560, 1262]
  facing left, table with steaming mugs between), the counter with chrome stools (`stool1`..`stool4` at x 980 /
  1210 / 1440 / 1670), pie case, coffee machine, menu board, jukebox, checkered floor, the neon over the window
  (`"sign"`: default DINER, `"neon"`: colour), OPEN sign, `"rain"` on the window, `"empty": true` (no murmur).
- `hospital` (default night): bed at x 960, head to the left: `{"do": "lie", "style": "none", "at": "bed"}` lies
  somebody in it under the blanket; visitor chair (`chair` [470, 1262]); heart monitor over the bed beeps by itself
  (`"monitor": false` = off) and `"flatline": t` = the line goes flat, the long tone sounds; IV stand, blinds,
  flowers (`"flowers": false`), privacy curtain, the door with light under it. The room by her window (all default
  off, numbers or tracks): `"blinds": 1..0` (0 = pulled up, the snowy park at night outside), `"sill": 1240` (a low
  window, so a kid standing at x 330 is in front of the view; default 1080), `"lamp": 0..1` (warm wall lamp, no blue
  grade), `"dad": 0..1` (a tiny man with a red ball under the lamp post) + `"dad_throw": t | [t ...]` (he throws it up).
- `beach` (default golden): the sun on the sea, its glitter path, waves, palm, pier, two loungers (`lounger`
  [660, 1300], `lounger2` [930, 1300]) under a red umbrella (`"umbrella": false`), seagulls (their cries play by
  day), `"yacht": true`, `"castle": true` (a kid's sandcastle, bucket and spade at x 1220, `"castle_x"`),
  `"footprints": true` (two people walked here once).
- `station` (default dusk): platform with benches (`bench` [420, 1278], `bench2` [1500, 1278] facing left), the
  big station clock at x 960, lamp posts, posters and canopy across the tracks. `"train": "arrive" | "leave" |
  "pass" | "stand"` with `"train_t": [t0, t1]` (shot time): lit windows with passengers, wheels on the rails, the
  whistle before it leaves. Winter: snow on the platform.

### Actors
`{"id", "kind": adult|old|kid|woman, "h", "look", "x", "f": 1 right | -1 left, "props": {"r": "cigar"}, "z",
"alpha": track, "neck_add"/"lean_add": acting tracks, "do": [...]}`

Looks: `grandpa`, `grandpa_cane`, `grandpa_free`, `grandpa_bare`, `young_grandpa`, `hero`, `extra` (grey people),
`dim`, `kid`, `girl` (red knitted hat, pigtails: the same child in every shot), `woman`, `line`, `silhouette`. Props: cigar, cigar_mouth, phone, glass, bottle, book, block,
briefcase, ball, cup (take-away coffee).

Actions (`"do"`): `walk|brisk|trudge|sneak|run|old` (`to`, `speed` px/s; follows stairs), `stairs`, `climb`,
`idle`, `pose`, `turn`, `fall`, `slip`, `drop` (`to`: the ground gives way, gravity fall), `getup`, `sit_down` (`seat`),
`sit` (`style`: idle, write, type, slump, phone, boss, floor, floor_phone, laugh; `seat`, `desk`), `stand_up`, `lie`,
`crouch` / `place` (`at`), `cheer`, `point`, `reach`, `climb_up`, `puff` (cigar), `cough` (`variant`), `gesture`
(`kind`: point (`at`), wave_off, lean_in, open, count). A `"props"` key on an action switches props from that moment.

### Camera
`{"keys": [[t, [x, y], zoom, ease]], "rot": track, "follow": "id", "follow_offset": [dx, dy], "follow_lag": 2-6,
"shake": [[t, len, px]], "punch": [[t, amount]], "cut_in": [[t, 0.16, [x, y]]], "drift": 1}` (`cut_in` = a hard
punch-in that stays, zooming about the world point [x, y])

### Edit
`trans`: cut, fade, flash, whip (`dir`), iris (`at`), zoom (`at`), bubble / unbubble (the thought cloud grows out of
Grandpa's real head on screen; `at` / `head` only to override), smoke / unsmoke (the story comes out of the cigar
smoke and goes back into it; a bubble next to Grandpa with a cigar becomes smoke by itself). `speed`: time remap track (slow motion, ramps). `letterbox`, `grade` (den, past, storm, warm,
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


## Grandpa's office (owner 2026-12-21) - `boss.py`
The set `office_boss` is the place Grandpa tells from, drawn after the channel's profile picture (old-money study at
night). It paints Grandpa FRONT-ON itself: `film.Shot` hides the grandpa actor of an office shot and the set reads
his timeline (talk envelope -> mouth under the moustache, talk beats -> nods/leans/brows, `face`, `puff` -> cigar to
the mouth + ember + exhale, `gesture` point (cigar comes at the lens) / wave_off / open / count / lean_in, `cough`
-> fist to the mouth). Smoke = soft puffs + curling ribbons from the ember. A `kid` actor = the grandchild from behind
in the foreground (not in close-ups). `film.Film` converts every den/bar shot with old Grandpa into an office shot
(`boss.to_office`; `"office": false` on the film keeps the den; den shots with `empty_chair`/`coat` stay) and gives
it an office camera (`boss.auto_camera`: shot `"frame"` wide/medium/close/xclose/desk/hands + a slow move; a
zoom jump in the old camera becomes a punch-in to xclose). Set options: money, phone + ring, photo, lamp*, rain,
fire (16:9 fireplace), smoke, kid. Grade `office` (deeper blacks), bloom 0.62.

## More places (2026-12-21) - `places2.py`
`school` (stage x 700..2300 top 1230, curtains, spotlight `spot`, front-row seats seat1..4, `empty`: n = RESERVED
DAD card), `car` (night, city + street lamps sliding past, `speed`, `rain`, seats driver/back, `phone` + `ring`),
`cemetery` (dusk autumn default, fog, oak, fence, fresh grave with `flowers`), `rooftop` (skyline, water tower,
string lights, deck chairs chair1/chair2).

## Director's camera + lens (owner 2026-12-21: "work like Higgsfield") - `cine.py`
Named camera moves laid over a shot's own camera keys: `"move": "dolly_in" | "dolly_out" | "crash_in" |
"crash_out" | "crane_up" | "crane_down" | "arc_left" | "arc_right" | "vertigo" | "handheld" | "static"`, a list of
them, or dicts (`{"name": "crash_in", "t": 2.1, "amt": 0.3}`). Without "move" the film picks one per shot from the
shot's role (turn = crash zoom with zoom blur, "keep" = vertigo/dolly out, last shot = dolly in, Grandpa = dolly/arc,
story = crane/arc/vertigo...), never twice in a row, never on a follow camera. Lens pass after the bloom: anamorphic
streaks on hot lights, light rays from the biggest light ("flare", "rays" 0..1.5), "rack": [[t, dof_px]...] rack focus.
`"cine": false` on a film or a shot turns it all off.

## Effects kit (owner 2026-12-21: "every Higgsfield graphic effect, in our own tool") - `vfx.py`
Shot `"vfx": [{"name": ..., "t": s, "dur": s, "amt": 1}]`: light_leak, film_burn, flash (paparazzi), glitch, frost,
disintegrate (+ "actor": the figure turns to golden ash), glow_up (+ "actor": holy back light), motes (on by default
indoors, `"motes": false` off), embers, snow, petals, money_rain. The turn shot gets a light leak automatically.

## Silent films (owner 2026-12-21: wordless comparisons) - `"silent": true`
No opener, no narration; every shot has "dur". `SplitShot` (film.py): shot `"split": [top, bottom]` paints two
shots and lays their middle bands one above the other with a gold rule; `"labels"`. Text items `{"say": ..., "at":
actor}` = speech bubble over the head (text.bubble). vfx `"words"` = words fly at a figure and pile up. `year` with
size >= 60 gets a dark art deco plate.


## Motion + breaking (owner 2026-12-21: "rendesen legyen leanimálva minden ... csinálják is ... törhet szét")
- Walk / run: the stride scales with the asked "speed" (slow = short quick steps, not slow-motion giant strides).
- "turn" and any facing change: the body narrows through side-on instead of flipping.
- Ball play (acts.Ball): "dribble", "toss" (open ended), "kick" ("to": x; the ball flies, bounces, rolls, stays),
  "throw" ("to": x or [x, y], "caught": true), "catch" (the ball arrives at the start, pulled to the chest).
  The ball has gravity, squash on the floor, spin, a contact shadow; bounces are heard.
- Car: seat "driver" = hands on the wheel, the wheel turns (acts.car_motion), the whole car and both seats
  ride the road (bounce + bumps).
- vfx "shatter" (+actor): the figure cracks and breaks into shards that fall and settle; "glass_break": the whole
  picture breaks like glass ("t" negative = from the shot's end). Auto: a loss line ("gone", "too late",
  "broke", "died"...) breaks the picture into the cut.
- Sounds (owner picked 2026-12-21): cough = K3 (real CC0 recording, sfx/cough-cc0.ogg, 0.84x deeper),
  cigar = S3 (one long calm pull + slow exhale).
- Body language (acts.Actor feel): actor "feel" = sad | tired | sweat | happy | excited | nervous | angry | proud
  (or [[t, name], ...]); defaults from the face; out of breath after a run of 1 s+ (hands on knees, panting breath,
  sweat). "auto_feel": false = off. Sweat beads + flying drops, tears on a crying face (Actor.feel_fx).

## Painted figures and rooms (owner 2026-12-23: "fullos grafika, mindenen javíts") - `atelier.py`, `rooms.py`
Every "pure" figure is painted: a jacket with lapels and folds, a skirt, shoes, hair, hands with fingers. Each part
writes colour and a normal map, and `atelier.shade()` lights it from the set's light (`lux.LIGHTS`). The skeleton,
the acting and the faces stay the same, so old scripts work unchanged.
- Clothes: picked from the actor's id and kind, the same id always wears the same thing. `"outfit": "office"` picks
  one of `atelier.WARDROBE`; `"wear": {"hair_col": [r, g, b], "hair": "bun"}` changes parts of it (ageing: go lighter
  shot by shot); `"outfit": false` = the old white stick figure.
- Set `home` options: `"bare": true` (no pictures or cushions, somebody moved out), `"table_fg"` (the blurred table).
- `{"do": "dance"}` (`"beat"` s, `"twirl": false`), prop `suitcase`, and `"neck_add"`, `"lean_add"`, `"r_sh_add"`,
  `"r_el_add"`, `"l_sh_add"`, `"l_el_add"` tracks that bend whatever the actor is doing.
- Static plates (walls, floors, chairs) are painted once per process: the first frame of a set takes 4-9 s, the next
  ones about 1 s at 1080x1920.
- `rooms.GROUND` lays a see-through relief (planks, tiles, pavers, carpet, grass, sand, asphalt) under the other places;
  a new place gets one by adding its name there.
- Example: `examples/watch-the-room.json` (one framing, the room ages 18 years around him).
