# Grandpa Says: script format for `grandpa_engine.render`

```python
import sys; sys.path.insert(0, "/mnt/project-files/nagypapa-videok/engine")
from grandpa_engine import render, validate, LIMITS

info = render(script: dict, out_mp4: str, scene_audio: list[str | None] | None = None, seed: int = 0, fps: int = 30)
# -> {"path": out_mp4, "duration": seconds, "scene_durations": [...]}
# also writes <out_mp4 without .mp4>.srt with the narration
```

- Requires `pycairo` (`pip install pycairo`), `numpy`, and `ffmpeg` on PATH. Output: 1080x1920, H.264 + AAC, about 0.1 MB per second.
- Render speed is about 1 s per 1 s of video on 2 cores.
- `scene_audio[i]` is any file ffmpeg reads (mp3/wav), or `None`. Scene length = `max(duration, audio_len + 0.65)`. The voice starts 0.25 s into the scene. The music is ducked under the voice.
- `seed` changes the lamp colour, wall tint, room orientation (mirrors the whole room, coordinates included), music key and chord progression.
- `validate(script)` raises `ValueError` listing every problem. Run it before TTS so a bad script costs nothing.


## TIMEGLASS STRUCTURE AND LOOK (user decision 2026-11-29)

1. Hook (scene 1): the punchline / twist first, hourglass on screen, big lines from frame 0.
2. `{"type": "tell", "part": "open", "duration": 3.0, "narration": "Grandpa ... told his grandson ..."}`: the storytelling
   room (`tellroom.py`): all-black grandpa (cap, nose, beard, all black) rocks in a rocking chair by a big sunset window,
   the grandchild sits on the floor and looks up. Thought dots rise from his head, then a thought cloud grows over the
   last 1.15 s and the next scene appears inside it (no fade to black).
3. "What if..." scene, then the story in `cine` scenes.
4. Last: `{"type": "tell", "part": "end", "duration": 3.5, "narration": "His grandson understood: ...", "lines": [...], "lines_y": 400}`:
   the previous scene shrinks back into the cloud over his head, then a warm light appears over the grandchild (he got it).
   The end card is also drawn in the room.
   Extra fields: open tell `"child_phone": true` (the grandchild looks at a glowing phone and looks up when the cloud
   starts); end tell `"phone_down": true` (the phone lies dark on the floor) and `"calc": {"text": [line1, line2],
   "to": N, "from": 0, "suffix": " DAYS", "note": "EVERY YEAR"}` (the one big calculation: two lines, then a red
   hourglass running out and "= N DAYS" counting up, with the note under it).
   Actor `glass_count: [from, to]` (+ `glass_suffix`, `glass_note`) puts a number next to an hourglass; not used in the
   current concept (one calculation per video, at the end).

Look: grandpa in `cine` scenes is the reference silhouette (side view, flat cap, big nose, beard, slight hunch, cane) when
standing or walking, and gets the cap, nose and beard when sitting (`REF_LOOK`). Every `cine` frame gets the purple-to-orange
sunset colour grade (`GRADE`), bright sets become golden hour (`WARM_SETS`), and the end card sits on the dimmed hilltop.

## STANDARD CONCEPT FOR EVERY VIDEO (user decision 2026-11-28 22:13 Budapest)

Every video follows the `examples/hourglass.json` concept: narrated `cine` scenes, a "What if..." hook, a simple big-picture message, the hourglass `glass` visual, a twist, and the slogan end card.
- Light follows emotion. Sad, regret, phone or work beats use the dark or dusk sets: `bedroom_dawn`, `office_night`, `living_evening`, `city_rain`, `city_dusk`, `hospital_night`.
- HAPPY moments (family time, showing up, playing, being together) use the bright DAYTIME sets: `park_day`, `beach_day`, `garden_day` (fence and flowers) and `living_day` (sunny living room). In these sets the silhouettes are drawn in deep blue with a soft vignette.
- `park_sunset` and `beach_sunset` stay for warm, nostalgic endings.

## CURRENT DEFAULT (2026-11-28 22:06): narrated cinematic `cine` scenes

The user's latest choice is a pleasant male narrator voice telling the story in the third person, plus captions. Use `grandpa_voice.narrate(text, out_wav)` (Kokoro `am_michael`, speed 1.15), or an ElevenLabs narrator, and make one file per scene for `scene_audio`.

- Length: 30-45 s. A true or real-life style story may run up to 60 s.
- Pacing: fast. Use 8-11 scenes with short narration (5-14 words each) and `duration` 2.5.
- Numbers: few or none. Tell the idea simply so everyone gets it, and show it visually (actor `glass` hourglass) instead of with numbers.
- Actor `glass`: a level from 0 to 1, or `[from, to]` to animate it, with `glass_color` `gold`, `red` or `green`.
- Example: `examples/hourglass.json` (38 s).

## Earlier (also still supported): silent cinematic `cine` scenes

The user's current choice is no voice at all. Captions carry the story like an outside narrator. Each video has many cinematic silhouette scenes (10-14), and the slogan end card is added automatically. Don't use `narrator` or `scene_audio` for these videos. Example: `examples/hours-left.json` (12 scenes, about 57 s).

Top level: `{"title", "slogan": ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"], "end_card": true, "brand": "", "scenes": [...]}`
- `end_card` defaults to true and adds a 3.6 s end scene with the slogan. `brand` is an optional small watermark, off by default.
- With no audio, the length of a captioned scene is raised to `words x 0.28 + 1.1` s so people can read it. Up to 16 scenes are allowed.

Scene `"type": "cine"`:

| field | notes |
| --- | --- |
| `type` | `cine` (default story scene) or `tell` (hilltop telling scene, only narration + duration) |
| `set` | one of `bedroom_dawn`, `kitchen_morning`, `office_night`, `living_evening`, `city_rain`, `city_dusk`, `park_sunset`, `beach_sunset`, `hospital_night`, `park_day`, `beach_day`, `garden_day`, `living_day` (bright daytime, for happy moments), `space_time` (abstract clock + flying calendar pages, good for numbers), `school_stage`, `campfire_night`, `lake_day`, `mountain_day`, `playground_day`, `cafe_evening`, `street_night`. More places (2026-11-29, each with its own colour mood and furniture): outdoor `winter_snow` (snowfall, cabin, snowman), `fairground_night` (ferris wheel, fireworks), `train_station` (train passes), `harbour_sunset` (boats, lighthouse), `forest_trail` (sun rays, fireflies), `farm_day` (barn, windmill, chickens), `rooftop_night`, `stadium_night` (floodlights, crowd), `roadside_sunset` (old car, road), `market_day` (fruit stalls), `wedding_garden` (flower arch), `orchard_autumn` (apple trees, falling leaves); indoor `birthday_party` (balloons, gifts, confetti), `library_day`, `cinema_night`, `classroom_day`, `workshop_evening`, `dinner_table` (long family table), and own furniture for `kitchen_morning`, `bedroom_dawn`, `hospital_night` |

Activities for actors (stage look, each draws its own objects): `wave`, `clap`, `hug`, `point`, `read` (open book), `fish` (rod + float), `guitar` (notes float up), `kite` (kite on a string), `dig` (spade + seedlings), `cook` (stove, pot, steam), `paint` (easel), `sit_ground`, `blow_candles` (table + cake, candles go out), and travelling `skate`, `bike` (use `from`/`to`/`walk_time` like `run`).
| `cam` | `auto` (default, rotates per scene), `still`, `zoom_in`, `zoom_out`, `pan_left`, `pan_right` |
| `actors` | same `who`/`action` as room scenes, drawn as dark silhouettes with a rim light. `grandpa` gets a white beard and denim bib overalls |
| actor `tag` | short text floating over the head (max 14 chars), e.g. `"312 H"` |
| actor `count` | `[from, to]` animated number over the head, with `tag_suffix` (default `" H"`) |
| actor `tag_color` | `gold` (default), `red` (pulses) or `green` |
| `lines` | optional big caption lines, as in text scenes. Set `lines_y`: about 330 for the top, about 1200 for the bottom. If the lines sit at the bottom, leave out `narration` |
| `label`, `narration`, `bubbles`, `duration` | as in room scenes |

Story guidance: use the "What if..." premise with a twist (inspired by the channel the user likes). Open with a 3 s hook in `lines` at the top. Grandpa is the old self of the protagonist (`dad` is the young him) and appears at the start and/or end. Every number must add up (e.g. 2 visits x 6 h x 26 years = 312 h). End on an emotional turn; the slogan end card follows by itself.

## Top level (older modes)

```json
{"title": "Later", "narrator": {"who": "grandpa"}, "scenes": [ ...1 to 8 scenes... ]}
```

`narrator` (recommended, the user's chosen look): the video opens with a 1.4 s intro (not a scene, no audio). A front-facing chibi cartoon grandpa pops in with his armchair and waves. He has a big head, round glasses, a big pink nose, a white handlebar moustache, grey hair, an olive cardigan, suspenders and a tie. When a `room` scene begins, thought bubbles rise from his head. A thought cloud grows from them until it fills the whole screen, and the memory plays full-screen. Consecutive room scenes cut with a short fade. When a `text` scene follows, the cloud shrinks back to grandpa, who delivers the lesson facing the viewer with the lines above him. Text-scene `actors` are ignored in this mode. He blinks on his own. His mouth, moustache, eyebrows, head and right hand follow the voice loudness. Each scene can set his expression with `"mood"`: `neutral`, `warm`, `smile`, `nostalgic` (default for room scenes), `sad`, `regret` or `thinking` (`warm` is the default for text scenes). The returned `duration` includes the intro; `intro` and `scene_durations` are also returned. Example: `examples/later-narrated.json`.

## Scene: `"type": "room"` (people in a room)

| field | type | notes |
| --- | --- | --- |
| `duration` | number | 2 to 12 s (min length when audio is given) |
| `label` | string | top caption, ALL CAPS, max 24 chars, e.g. `"AGE 35"` |
| `sublabel` | string | optional, smaller accent-coloured line under the label |
| `narration` | string | max 140 chars; shown as karaoke subtitle + SRT; this is what TTS reads |
| `props` | list | any of `lamp`, `window`, `door`, `door_open`, `ball`, `rug`, `photo`, `clock_wall`, `empty_chair` |
| `ball_x`, `chair_x`, `lamp_x` | number | optional x positions (0-1080) |
| `actors` | list | max 3, see below |
| `bubbles` | list | max 3: `{"actor": index, "text": "MAX 28 CHARS", "at": s, "until": s}` (`until` optional = end of scene) |

Actor: `{"who": ..., "action": ..., "x": 0-1080, "dir": 1 or -1, ...}`

- `who`: `grandpa` (beard, glasses, cane when standing), `dad` (red tie), `mom`, `grandma`, `child` (small), `teen` (headphones).
- `action`:
  - `narrate` (used internally for the narrator; don't use it in scenes)
  - `stand`
  - `stand_cane`
  - `hold_ball`
  - `sit_armchair` (draws the armchair)
  - `sit_phone` (armchair + glowing phone, head down)
  - `look_up` (starts on the phone, looks up at `"at"` seconds)
  - `sit_desk` (office chair + desk + glowing laptop, typing)
  - `walk_in` / `walk_out` (with `"from"`, `"to"`, `"walk_time"`)
- `"hold": "ball"` puts the red ball in the actor's hand (works with walking).
- `dir` is the facing direction: 1 = right, -1 = left.
- If `x` is omitted, actors are spaced automatically.
- Good x ranges are 200-880. The desk takes about 330 px in front of a `sit_desk` actor, so keep that space free.

## Scene: `"type": "text"` (the number / message beat)

| field | type | notes |
| --- | --- | --- |
| `duration` | number | 2 to 12 s |
| `lines` | list | max 4: `{"text": "1 HOUR A DAY", "at": s, "size": 70}`. Max 22 visible chars each. Wrap `*words*` in asterisks for the accent colour |
| `lines_y` | number | optional, y of the first line (default 480, 100 px per line) |
| `actors` | list | optional, same as room. Put a figure at x 780-820 so it doesn't cover the text |
| `cta` | string | appears 2 s before the end, e.g. `"FOLLOW GRANDPA KNOWS FOR MORE"` (keep it under 40 chars) |
| `label`, `narration` | | as in room |

A spinning clock icon is always drawn at the top of a text scene.

## Writing guidance for the script generator

- 3 scenes give about 15 s, and 5-6 scenes give 30-45 s. Use a past beat (`AGE 35`), then a present beat (`AGE 82`), then a text beat with the number and the lesson.
- Keep each bubble to 2-5 words, in caps, with no emoji.
- Check the narration's numbers. For example, 1 h/day = 365 h/yr, about 15 days.
- Example: `examples/later-15s.json`

## Free offline voice (optional)

`grandpa_voice.speak(text, out_wav, seed=0)` makes a deep, slow, slightly raspy old-man voice with Kokoro TTS (`am_onyx`, pitched down, plus tremor and warmth). It needs `pip install kokoro-onnx soundfile` and the two model files (see the file header; set `KOKORO_DIR`). ElevenLabs remains the better-sounding option. Both produce one file per scene for `scene_audio`.


## Grandpa closing shot (2026-11-30)
Every script whose `format` is not a story (summary, compare, allegory, metaphor) automatically ends with a 2.8 s
`host` scene: Grandpa rocking in his chair with the grandchild, a badge (`<host_name>'S MATH`, `: TWO PATHS`,
`'S WALLET` for money) and his line. Top-level keys: `host_line` (2 lines, `*accent*` allowed), `host_name`
(default from `config.json`), `host: false` turns it off. Story tell-open scenes show the `GRANDPA KNOWS` badge (the channel name).


## AGES format (2026-11-30): the same shot across the years
`"format": "ages", "host": false`, scenes `{"type": "ages", ...}` (module `engine/ages.py`). One fixed shot: Grandpa in his
rocking chair, the grandchild on the floor. Each scene is one year: chapter title on top, an ask and an answer in
speech bubbles, a black dip between the years. Repetition with variation builds the feeling; no narration needed.

| field | notes |
| --- | --- |
| `chapter`, `chapter_sub` | big title on top ("AGE 6"), optional small line under it |
| `age` | the grandchild's size grows with it (5-18) |
| `talk` | max 2 bubbles: `{"who": "kid" or "grandpa", "text": max 28 chars, "at": s, "until": s}` |
| `tone` | `warm` (sunset, together), `neutral`, `cool`, `cold` (colour drains, blue, apart) |
| `gap` | 0-120 px: the grandchild sits further away |
| `phone`, `phone_at`, `phone_down` + `down_at` | glowing phone the whole scene / from a time / puts it down |
| `caption` | bottom line, `*accent*`; the silent beat uses only this |
| `tag`, `tag_at` | green calendar tag over the grandchild (the turn) |
| `understand`, `laugh` (+ `_at`) | warm glow over the grandchild; HA HA / HO HO bubbles |
| `hook` | first scene: chapter and first bubble on frame 0, no dip in |
| `dip` | default true: fade from/to black |

Example: `examples/ages-finn.json` (7 years, 35 s).

## SAFE ZONE (owner 2026-12-09: "sok minden nem fér bele a képbe")
Phones cover the top ~190 px, the bottom ~420 px (title, channel, sound) and a right column (x > 950, y 700-1500) with
the platform's buttons. The MONO-family engines (mono, legend, drama, house, pulse) keep everything inside y 190-1490:
the stage is drawn 200 px higher (`mono.LIFT`), the scoreboard, caption, slogan, FOLLOW pill and note have fixed safe
places, and any text line that would run under the button column slides left by itself. Do not set "y" values that push
text below 1450 or above 230 (score/tick/times y are clamped). The render reports `zone_hits` (text still under a
button); it should be an empty list.

## MONO comparison look (owner 2026-11-30)
`"format": "mono"`: every scene `{"type": "mono"}` drawn by engine/mono.py (black dot-grid stage, white line-art,
pawn figures under spotlights, Inter type in white + the Studio orange, dark Studio cards). No automatic host/end card: the last scene shows Grandpa
(`figures: [{"who": "grandpa"}]`) with `title` + `slogan`. Fields are documented in the mono.py docstring; model
script forgatokonyvek/minta/mono-same-2-hours.json. All comparison-type formats use the fixed "mono" type theme.
Race comparisons (owner refs 2026-12-02): `score` (running scoreboard, leader in gold, lead must change once),
`tick` (YEAR / MONTH / AGE counter top right), counter `roll` (spinning hook number on frame 0), last scene `follow`;
model forgatokonyvek/minta/mono-who-wins-saturdays.json.
Auto acting (owner 2026-12-02, all formats): a figure without `act` (mono/legend/drama) or an actor without
`action` (cine/story scenes) acts out the first verb of the scene's narration/caption; `"auto_act": false` disables.


### MONO: places, motion, fx, sound (2026-11-30 22:22)
- `"place"`: kitchen | office | park | living | street | bedroom | cafe | bank | playground | beach (faint animated line-art behind the figures; dimmed when a grid/chart/counter is on screen).
  2026-12-10 (owner "always other places"): also train | hospital | school | lake | garden | garage | store | concert | car | airport.
  Every video gets its own LOOK automatically (engine/valtozat.py): sky + atmosphere, Grandpa's corner, which version of
  each place (and mirrored), house style, 3 transitions; Grandpa <-> story through a thought cloud; the concrete words of
  each sentence pop in as glowing illustrations (crossed out / crumbling / growing by the verbs). Script level
  `"look": {"sky": "snow", "grandpa": "campfire", "house": "cabin", "trans": ["clock"], "mirror": false}` pins parts,
  `"look": false` = classic stage; scene level `"transition": "iris"|false`, `"auto_anim": false`.
- figure motion: `"from": x0, "to": x1, "move_at": s, "move_dur": s` (walks; act "run" runs). New acts: run, jump, wave, work (laptop).
- `"fx"`: list of `{"kind": "rain"|"fly"|"float"|"stack"|"drain"|"burst"|"clock"|"kite", "at": s, ...}`
  rain {icon, n, dur, x0, x1} · fly {icon, from:[x,y], to:[x,y], n, gap, dur, arc} · float {icon, x, y, n} ·
  stack/drain {x, y, n, dur} · burst {x, y} · clock {x, y, r, dur, speed} · kite {x, y, hand:[x,y]}.
- `"push"`: slow camera push per scene (default 0.045).
- Sound effects are added automatically (engine/sfx.py, `scene_sfx` in grandpa_engine.py); extra: `"sfx": [[name, time, gain]]`; whole video off: script `"sfx": false`.


## LEGEND: true stories of remarkable people (owner 2026-12-01)
`"format": "legend"`: every scene `{"type": "legend"}`, drawn by engine/legend.py on the MONO stage (Inter, white
line art) with an ember-coloured faceless hero = the real person (never a likeness, no logos). The narration is spoken
and also shown as big kinetic words on top (2-3 words at a time, `hl` words in the accent colour) instead of bottom
subtitles. Quick punch-in on every cut, light flash, optional `shake`. No automatic host/end card: Grandpa sits in his
rocking chair (`{"who": "grandpa_chair"}`) with the grandchild on the floor (`{"who": "child", "act": "phone",
"down_at": 0.5}`) in scene 2 and in the last scene (with `slogan`). Extra elements: `things` (line-art props,
legend.PROPS), `year` (calendar card with rolling year), `name` (name plate with turning rings), `stamp` (slams in),
`route` (map pins with dashed travel line), `stack` (pile of papers with a height mark) + all mono `counters`,
`cards`, `fx`, `place`. Fields in the legend.py docstring. Model: forgatokonyvek/minta/legend-ronald-read.json.


## DRAMA: silent mini-drama in speech bubbles, Grandpa's own memory (owner 2026-12-01)
`"format": "drama"`: every scene `{"type": "drama"}`, drawn by engine/drama.py on the MONO stage (Inter, white line
art, glossy reflective floor). NO narration: music + sound effects; the dialogue is in dark glass `bubbles` whose words
type in (`{"by": figure index, "text": "...", "at": 0.3, "out": 2.2, "gold": true}`, max 48 chars). Name `tag`s over
heads, `time` chips (`{"small": "TUESDAY · 1986", "big": "7:40 PM"}`, a time jump fades in softly), `calc` (the one
felt sum, parts pop in one by one), `dark` (quiet black beat), `warm` (golden light = the happy turn), `title`
(hook line / 2-line lesson, second line can be *gold*), `slogan`. Figures: `young` (young Grandpa with his flat cap), `hero` (a real famous person: faceless ember pawn),
`pawn`, `child`, `grandpa`, `grandpa_chair` (+ `child` sits on the floor, `act: "phone"`, `down_at`); extra acts
`kneel`, `sit`. Props: drama.PROPS (bed, window, doorway, table, chair, stage, seats, ticket, sofa, tv, cake, jar,
laptop, swing, ball, bag, phone) + legend.PROPS. No automatic host/end card. Model: forgatokonyvek/minta/drama-later.json.

## HOUSE (owner 2026-12-02, from the @moneyinmono study)
`"format": "house"`, every scene `{"type": "house"}` (engine/house.py, full field list in its docstring). ONE set for
the whole video: two houses cut open side by side, a YEAR counter, a running number above each roof, Grandpa in his
rocking chair with the grandchild underneath, commenting in a `say` bubble. Side state (`jar`, `pile`, `tree`, `debt`,
`boxes`, `frames`, `light`, `tv`, `roof`, `kid`, `num`) carries over to the next scene and animates from the old value,
so write only what changes. People act with `act`, walk with `walk_to`; `fx`: payday, spend, storm, hearts. Hard cuts
between house scenes (the set never fades). No end card / host scene: the last scene has `punch` + `slogan`.
Models: `forgatokonyvek/minta/house-ten-phones.json`, `forgatokonyvek/minta/house-three-hours.json`.
2026-12-09 additions (owner: time = very sad, money = very spectacular): side state `heap` 0..1.3 + `heap_kind`
(bag/cup/box/can/bottle: the habit piles up and buries the person, accelerating), `cash` 0..1 (bundles stack up),
`elder` true/false (a loved one by the armchair; false = fades away, empty chair in cold light, `elder_at`),
`gray` 0..1, `rain`; `fx` "cashrain"; scene `clock` (list of labels: DAY 1 ... YEAR 10, the numbers and the heap grow
over the whole scene) and `dim_at` (the houses go dark, only the punch stays). Faces on every pawn (mono, legend,
drama figures `"face"`, house `face`/`kid_face`/`elder_face`): happy sad cry angry worried shock tired confused proud
none; default follows the act (mono.AUTO_FACE). Models:
`forgatokonyvek/minta/house-coffee-heap.json` (money HEAP), `forgatokonyvek/minta/house-sundays-left.json` (time LOSS).
## PULSE: beat-cut montage (owner 2026-12-02)
`"format": "pulse", "music": "vault", "bpm": 108`: every scene `{"type": "pulse", "shot": ..., "beats": n}` is drawn by
engine/pulse.py; its length is `beats * 60 / bpm`, so each cut lands on a beat of our own "vault" track (music.vault:
quiet bell + pad intro, riser, hard drop with 808 glides on the scene marked `"drop": true`, which must start on a
bar = 12 or 16 beats in). Black & white film look (grain, flicker, vignette), gold accent only for *words*. Before the
drop the camera pushes slowly; after it every beat punches the picture and every cut flashes. No host/end card:
Grandpa (`"shot": "grandpa"`, rocking chair + grandchild, `phone`/`down`, `say`, `slogan`) opens and closes the video.
Shots: number, grandpa, icon (+ `times`), machine (money counter, `counter` in its display), head (X-ray head full of
coins and clocks), rain (falling notes of time), stack, chart (mono chart), bill (close-up of our banknote of time), slam.
Models: forgatokonyvek/minta/pulse-five-dollars.json, pulse-eight-years.json.

## Bleeped opener + moody Grandpa voice (owner 2026-12-11)

- Every new-graphics video (mono, legend, drama, house, quad, escape, pulse) starts with an `opener` scene
  (`engine/nyito.py`): Grandpa in his rocking chair snaps a funny line, the swear word is BLEEPED (1 kHz censor tone)
  and shown masked in a red censor box, a `#@$%!` burst pops, the grandchild jumps and drops the phone.
  Script: `"opener": {"pre", "word" (masked), "post", "kind"}` or `"opener": false`. Missing = picked from `nyito.LINES`.
  `render(..., opener_audio=(wav, beep_start, beep_len))` from `grandpa_voice.grandpa_bleeped`; the swear word is never
  synthesised, so it can never be heard. Without a voice the bleep comes from the effects track.
- Voice: `grandpa_voice.grandpa2(text, out, mood=...)` with the preset `VOICE_NAME` (Kokoro voice blends in `VOICES`)
  and per-line moods `MOODS` (hot, gruff, neutral, wry, tender, sad: tempo, loudness and grit change). Scene field
  `"voice_mood"`; missing = `auto_moods` (gruff hook, wry joke, tender/sad on the heavy beat, one soft beat per video).
