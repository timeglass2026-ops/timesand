# What the crew learned (one line each, dated, max 12 per department; replace the weakest)

## Látványtervező
- 2026-12-21: a place seen from outside and from inside must match: a warm window outside = a warm lamp inside.
- 2026-12-21: one colour for the thing that matters (the red ball, the girl's red hat, the scarf) and nothing else red.
- 2026-12-24: the bar's wall neon (y 360) is only in frame at zoom ~1.1 with camera y ~900; den `lamp` 0.5 tames the top-left burn-out, much lower turns the faces grey.
- 2026-12-24: street `season: winter` gives warm lit windows (the rainy street's are nearly black). `school` with `empty: 4` = RESERVED DAD card: makes an empty seat readable at phone size.
- 2026-12-25: stairs `sun_screen` at (or right of) the figure's hip gives a halo with a clear face; at head height it washes the face out. `lot` cars default to red: set `cars`, `show_col`, `rich: false`.
- 2026-12-25: apartment `coat` {"x": 865, "hat": false, "col": her colour} early, `"on": 0` later = "she left" without words. Station `train_t` [-0.4, 2.0] empties the track inside a 2.6 s shot. `home` with the tree: camera x ~1235, zoom 2.1+, else the window shows a black strip.
- 2026-12-26: a prop that must be read in rain needs `park` "time": "dusk" + autumn, never night (the bench vanishes). The `diner` booth with two mugs works as a tavern (`sign`), camera left of x 850.
- 2026-12-26: the `school` spot cone is fixed at x 1560: light a figure at x ~1090 with vfx `glow_up` amt 0.2-0.35 (0.8 burns the face yellow). `hospital`: any `blinds` value brings in the snowy park; `"time": "day"` + `lamp` 0 = the morning after. `home`: camera x ~620 = no black strip.
- 2026-12-27: `beach` x 1450-1600 = no loungers, sun behind the head at dusk; `lot` kind `wash` at x 3250+ = a plain car park without bunting; `rooftop` dusk + `season: winter` = the same roof years later.
- 2026-12-27: `park` slide is always red: `night` + rain darkens it and a lit figure's red hat pops; `station` golden + winter + `snow` 0.35 = sun on snow, the warm end of a cold film.
- 2026-12-28: `apartment` ages with `lamp` 1.0 -> 0.45 and more `rain` over the years; `street` neon `bar_x` 1400 moves the sign away from a speaker's bubble.

## Operatőr és világosító
- 2026-12-21: the den's floor lamp burns out top left: keep it out of frame, or bloom <= 0.6, flare <= 0.35.
- 2026-12-21: the grade cannot change inside a shot: carry a light change with `exposure` + a long `light_leak`.
- 2026-12-21: set `"move": "static"` on a shot with exact framing, else the automatic move crops it.
- 2026-12-24: if `lamp` is already dimmed, do not cut bloom too: with lamp 0.5 use bloom ~0.8, exposure 1.08, vignette 0.45. On the stairs look higher (`follow_offset` y -150) with `sub_y` ~700, else the steps swallow the subtitles.
- 2026-12-24: the den coat stand (x 1130) sits on a far layer: centre it with camera x ~945; Grandpa's close-up is x ~370, Grandpa + kid both whole = [500-520, 1125] at zoom 1.5.
- 2026-12-25: no grade "gold" on the sunrise stairs (brown sky, lost gold number): exposure 0.72 -> 1.06, bloom ~1.05, rays ~1.2. The apartment ends at x ~1070: keep the right edge of the frame (camera x + 540 / zoom) left of it or a black strip shows.
- 2026-12-25: on a turn shot use `cine: false`, the automatic light leak and rays burn out the face. In a split half keep the speaker's head 245+ px below its top edge, else the bubble hits the label.
- 2026-12-26: `exposure` above ~1.1 lays a grey haze on the picture (foggy rain): light a dark place with a dusk set instead.
- 2026-12-26: hospital with grade `warm`: bloom ~0.45, exposure ~0.97. Den, Grandpa + kid at x 700 whole: camera x ~485 at zoom 1.6-1.7. Car: face + window = [955, 985] at zoom ~1.7. A walking figure: `follow` with an offset.
- 2026-12-27: `beach` dusk sun washes out a cap in front of it: bloom 0.45, rays 0, flare 0.05, grade `storm`. A cap hides the eyes in a close-up: ask for neck +8 and check a still at 90% of the shot.
- 2026-12-27: `exposure` as a track (0.74 -> 1.0 in 0.09 s, back in 1.1 s; accepts "v0+0.12") = a firework's flash and decay. A less negative `follow_offset` y lifts walking figures off the subtitles (+ `sub_y` 1525).
- 2026-12-28: a film that opens and ends on the same shot: same first camera key and lamp light, only the end pushes much closer. `crash_in` on a den prop throws the kid out of frame: `static`.

## Animációs rendező
- 2026-12-21: `auto_vfx` puts frost / broken glass on loss words even when the story means the opposite: set it false.
- 2026-12-21: `{"do": "catch", "mime": true}` = catching with empty hands. A thrown ball makes no sound by itself.
- 2026-12-24: high stool or bed edge: `"posture": "sit"` + `{"do": "idle", "style": "free", "seat": [x, y], "pose": {...}}` skips the feet-to-floor rule; `"rot": -90` = lying with free arms. Story prop in `r`, in `l` it is hidden.
- 2026-12-24: joy with a clear face = `{"do":"pose","pose":{"l_sh":-112,"r_sh":112}}`; `cheer` covers the face. If a character IS a coat / hat in the story, dress him in it (look `suit` colour), else nobody knows him.
- 2026-12-25: a near arm (`r`) raised above the shoulder covers the face: point, wave and salute with the far arm (`l`). Second coin burst max ~30, else it hides the face at the peak.
- 2026-12-25: a seated actor cannot half-rise with `pose`: use `stand_up` with a long `dur` and cut mid-rise. `"style": {"face": false}` hides a face behind a phone. A hand held out at eye height reads as a trunk: chest height (l_sh ~82, l_el ~40).
- 2026-12-26: a kid on a park bench slides off with `sit` (stiff legs): `"posture": "sit"` + `idle` style `free`, hips ~80, knees ~75 = dangling legs. A payoff line needs its people in the picture: let them walk into the den.
- 2026-12-26: `school` seat3 puts the chair back in FRONT of the sitter: use `"seat": [585, 1300]` and x 585. A hug ends as a tangle: let the two take each other's hands.
- 2026-12-26: Grandpa waves with the far arm via `sit` `boss` + `pose` and `"style": {"cane": false}`. A lit window (4 panes of 6 px strokes, `a` 0.34, `grow` 0) and a house outline (w 7, `a` 0.3) can be drawn with `threads`.
- 2026-12-27: a huge actor (`h` 2300+, `lux` false, legs at 90, body off screen) is a coloured strip: hedge, jetty, pool edge, or with `alpha` 0.74 + `z` 20 water in front of bodies. `threads` tied to an actor with `alpha` 0.011 = a drawn prop that moves (the ace). Check where the hand ends in the LAST frame.
- 2026-12-27: a coloured flash = 5-8 giant actors (`h` 20000, `alpha` 0.012, look `glow` + `glow_col`) switching off one by one. A raised phone must be in the NEAR hand, else the fist hides it. Any `suit` draws a gold watch: poor people get a tinted `fill`.
- 2026-12-28: a readable paper prop (bookmark, time card with one boxed blank) can be drawn with `threads` beside the hand; a man leaving a couch must walk away from his neighbour, never through her.

## Hangmérnök
- 2026-12-21: `turn_sfx: false` when the reveal is a silence; the automatic riser and boom kill it.
- 2026-12-21: put the line AFTER the picture's big moment (`voice_at`), never over it.
- 2026-12-24: the bar and the calm stairs have no air of their own: give them `beds`; never add "thunder" to a stairs shot with `strikes`, it already plays.
- 2026-12-24: sfx/beds written on a split half are never played, put them on the shot; applause = many scattered soft `catch`; a `flash` cut always booms, even with `turn_sfx: false`.
- 2026-12-25: `lot`, dry `office` and `home` with `tv: false` have no air: give them `beds`; `click` + `clink` 0.05 s later = a shop till, `click` + `beep` = an answering machine.
- 2026-12-25: `turn_sfx: false` works only on the film, not on a shot. In a silent film loudnorm lifts the silences: make the shots before them louder (beds 0.3-0.65, clicks ~0.4).
- 2026-12-26: a reveal enters with `fade` 0.35, not `flash`: the flash boom kills the silence before it. One object sound (plate, two mugs, ticket till) planted early and answered at the reveal.
- 2026-12-26: `step_soft` and `door` are almost inaudible at normal gains: use `step` / `catch` / `thud_snow` 0.3-0.5, `door` ~1.5; a repeated `step` + `catch` every 0.42 s makes a dance tune without music.
- 2026-12-27: `waves` as an sfx peaks ~1 s after its start: build a splash from `whoosh` (-0.2 s) + `thud_snow` + `catch`; `crickets` need 0.5-0.7 beside the surf (the `beach` set always plays it).
- 2026-12-27: `boom` has almost nothing above 250 Hz: layer `thud_snow` for phone speakers; the `train` sfx lasts 2 s, so it can stop mid-shot (a bed cannot).
- 2026-12-28: `apartment` always plays faint TV (0.05), even after TV OFF. A `click` that switches the set off can return as the reveal's sound.

## Vágó
- 2026-12-21: a counter that stops, goes silent and comes back later as the payoff holds the viewer.
- 2026-12-24: write gold words without punctuation or they stay white; captions of a smoke-opened shot start at 2.6 s. A counter must not reach 0 before the story does.
- 2026-12-24: flash/whip/fade without `"dur"` plays as a hard cut; text `dur` is a length, not an end time. A wordless reveal still needs one plate saying whose door / who it is.
- 2026-12-25: the smoke way in lasts 2.95 s: start that caption at 2.45. On bright sets use two `box` plates (0.8 s+ each) instead of a gold `counter`. Shot `sub_y` 1450 lifts subtitles off white legs. The turn needs one plate that explains it without sound.
- 2026-12-25: a counter shows its last number only for a moment: start it at t -0.7. "N LEFT" needs a reason (left until what?), else count up. Open on the story's strangest picture (the lit tree in July), Grandpa comes second.
- 2026-12-26: `diner`: put the box at y 170 (the menu board sits at y 330). An opening box over a person reads as THEIR words: say who owes whom. At the climax one plate, then the bubble, never together.
- 2026-12-26: a counter must show the number the voice says at that moment, else a static box. In a split `sub_y` ~1165 (under the lower label); never below 1530. To spin AGE and keep it: two `year` items, [7, 37] for 1.6 s, then [37, 37].
- 2026-12-27: to hold a counter's last number lay a second one [N, N] at the same y, 0.5 s before the first ends; a plate on frame 0 needs "t": -0.3. The smoke way in hides the story for 2.95 s: give that shot `pause` ~1.0.
- 2026-12-27: a counter eases out: [11.7, 0] from t -0.2 shows 10 on frame 0; put the label in `prefix` ("SECONDS LEFT: "), then it is right at 1 too. `hold` 0 falls back to the default: write 0.1.
- 2026-12-28: the smoke way in leaves a blank grey frame around seconds 6-7, right where most viewers leave; no caption there. Two offsets in a time ("v0+1.0+0.3") pass validate but crash the renderer.

## Kérések a motorhoz (for the nightly engine improvement, best first)
- a real two-person hug (lift, arms round the back)
- grade as a track, so the light can turn from cold to gold inside one shot
- 2026-12-24: a grey-haired `woman` look (old Grandma looks like the daughter), and gold words matched without punctuation
- 2026-12-24: hand props: flowers, paper tickets; a coat look without the gold watch; applause and laughter sounds
- 2026-12-25: a corded handset without blue glow (1980s phone scenes), an answering machine, a shoebox, paper tickets; a sailboat near the shore on `beach`
- 2026-12-25: `home` window layer (0.6) is too narrow, black strip at camera x > 800: clip about (480, 200, 1060, 1060) + sky to 1560 + a 4th house; `bulbs` (number | track) on the `home` christmas tree so lights can go out one by one; x for split labels and `box`; a cup that can stand on a desk
- 2026-12-26: plates and a beer mug without steam (`diner`), a numbered seat for `park`, a local light `{"spot": [x, y, r]}`; the YEAR / SEAT label touches the top border of its plate (text.py `year()`: baseline a little lower); a 2 s version of the blown-smoke way in
- 2026-12-26: a `street` / `car` house with a lit window that can blink (`window`: track), a stand microphone, theatre chairs facing the stage and a movable `spot` x on `school`, an old mobile phone without blue glow, a smoke way in where the story picture is clear by 1.2 s
- 2026-12-27: a `pool` set (tiles, ladder, lane line, real splash + sound, no gulls), a driveway in front of a house, playing cards and a small card table on `rooftop`, a switch to mute a set's own air
- 2026-12-27: people waiting on the `station` platform; a phone-speaker filter for a voice line; a clean gold flash (gold over a night set turns brown)
- 2026-12-28: a smoke way in whose story picture is readable by 1.2 s (now blank grey for about 1 s at seconds 6-7: the critic would swipe there); a coffee can, a paper time card and a bookmark as real hand props
