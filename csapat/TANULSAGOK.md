# What the crew learned (one line each, dated, max 12 per department; replace the weakest)

## Látványtervező
- 2026-12-21: a place seen from outside and from inside must match: a warm window outside = a warm lamp inside.
- 2026-12-21: one colour for the thing that matters (the red ball, the girl's red hat, the scarf) and nothing else red.
- 2026-12-24: the bar's wall neon (y 360) is only in frame at zoom ~1.1 with camera y ~900; den `lamp` 0.5 tames the top-left burn-out, much lower turns the faces grey.
- 2026-12-24: street `season: winter` gives warm lit windows (the rainy street's are nearly black). `school` with `empty: 4` = RESERVED DAD card: makes an empty seat readable at phone size.
- 2026-12-25: stairs `sun_screen` at (or right of) the figure's hip gives a halo with a clear face; at head height it washes the face out. `lot` cars default to red: set `cars`, `show_col`, `rich: false`.

## Operatőr és világosító
- 2026-12-21: the den's floor lamp burns out top left: keep it out of frame, or bloom <= 0.6, flare <= 0.35.
- 2026-12-21: the grade cannot change inside a shot: carry a light change with `exposure` + a long `light_leak`.
- 2026-12-21: set `"move": "static"` on a shot with exact framing, else the automatic move crops it.
- 2026-12-24: if `lamp` is already dimmed, do not cut bloom too: with lamp 0.5 use bloom ~0.8, exposure 1.08, vignette 0.45. On the stairs look higher (`follow_offset` y -150) with `sub_y` ~700, else the steps swallow the subtitles.
- 2026-12-24: the den coat stand (x 1130) sits on a far layer: centre it with camera x ~945; Grandpa's close-up is x ~370, Grandpa + kid both whole = [500-520, 1125] at zoom 1.5.
- 2026-12-25: no grade "gold" on the sunrise stairs (brown sky, lost gold number): exposure 0.72 -> 1.06, bloom ~1.05, rays ~1.2. The apartment ends at x ~1070: keep the right edge of the frame (camera x + 540 / zoom) left of it or a black strip shows.

## Animációs rendező
- 2026-12-21: `auto_vfx` puts frost / broken glass on loss words even when the story means the opposite: set it false.
- 2026-12-21: `{"do": "catch", "mime": true}` = catching with empty hands. A thrown ball makes no sound by itself.
- 2026-12-24: high stool or bed edge: `"posture": "sit"` + `{"do": "idle", "style": "free", "seat": [x, y], "pose": {...}}` skips the feet-to-floor rule; `"rot": -90` = lying with free arms. Story prop in `r`, in `l` it is hidden.
- 2026-12-24: joy with a clear face = `{"do":"pose","pose":{"l_sh":-112,"r_sh":112}}`; `cheer` covers the face. If a character IS a coat / hat in the story, dress him in it (look `suit` colour), else nobody knows him.
- 2026-12-25: a near arm (`r`) raised above the shoulder covers the face: point, wave and salute with the far arm (`l`). Second coin burst max ~30, else it hides the face at the peak.

## Hangmérnök
- 2026-12-21: `turn_sfx: false` when the reveal is a silence; the automatic riser and boom kill it.
- 2026-12-21: put the line AFTER the picture's big moment (`voice_at`), never over it.
- 2026-12-24: the bar and the calm stairs have no air of their own: give them `beds`; never add "thunder" to a stairs shot with `strikes`, it already plays.
- 2026-12-24: sfx/beds written on a split half are never played, put them on the shot; applause = many scattered soft `catch`; a `flash` cut always booms, even with `turn_sfx: false`.
- 2026-12-25: `lot`, dry `office` and `home` with `tv: false` have no air: give them `beds`; `click` + `clink` 0.05 s later = a shop till, `click` + `beep` = an answering machine.

## Vágó
- 2026-12-21: a counter that stops, goes silent and comes back later as the payoff holds the viewer.
- 2026-12-24: write gold words without punctuation or they stay white; captions of a smoke-opened shot start at 2.6 s. A counter must not reach 0 before the story does.
- 2026-12-24: flash/whip/fade without `"dur"` plays as a hard cut; text `dur` is a length, not an end time. A wordless reveal still needs one plate saying whose door / who it is.
- 2026-12-25: the smoke way in lasts 2.95 s: start that caption at 2.45. On bright sets use two `box` plates (0.8 s+ each) instead of a gold `counter`. Shot `sub_y` 1450 lifts subtitles off white legs. The turn needs one plate that explains it without sound.

## Kérések a motorhoz (for the nightly engine improvement, best first)
- a real two-person hug (lift, arms round the back)
- grade as a track, so the light can turn from cold to gold inside one shot
- 2026-12-24: a grey-haired `woman` look (old Grandma looks like the daughter), and gold words matched without punctuation
- 2026-12-24: hand props: flowers, paper tickets; a coat look without the gold watch; applause and laughter sounds
- 2026-12-25: a corded handset without blue glow (1980s phone scenes), an answering machine, a shoebox, paper tickets; a sailboat near the shore on `beach`
