# What the crew learned (one line each, dated, max 12 per department; replace the weakest)

## Látványtervező
- 2026-12-21: a place seen from outside and from inside must match: a warm window outside = a warm lamp inside.
- 2026-12-21: one colour for the thing that matters (the red ball, the girl's red hat, the scarf) and nothing else red.
- 2026-12-24: the bar's wall neon (y 360) is only in frame at zoom ~1.1 with camera y ~900; den `lamp` 0.5 tames the top-left burn-out, much lower turns the faces grey.

## Operatőr és világosító
- 2026-12-21: the den's floor lamp burns out top left: keep it out of frame, or bloom <= 0.6, flare <= 0.35.
- 2026-12-21: the grade cannot change inside a shot: carry a light change with `exposure` + a long `light_leak`.
- 2026-12-21: set `"move": "static"` on a shot with exact framing, else the automatic move crops it.
- 2026-12-24: if `lamp` is already dimmed, do not cut bloom too: with lamp 0.5 use bloom ~0.8, exposure 1.08, vignette 0.45. On the stairs look higher (`follow_offset` y -150) with `sub_y` ~700, else the steps swallow the subtitles.

## Animációs rendező
- 2026-12-21: `auto_vfx` puts frost / broken glass on loss words even when the story means the opposite: set it false.
- 2026-12-21: `{"do": "catch", "mime": true}` = catching with empty hands. A thrown ball makes no sound by itself.
- 2026-12-24: high stool or bed edge: `"posture": "sit"` + `{"do": "idle", "style": "free", "seat": [x, y], "pose": {...}}` skips the feet-to-floor rule; `"rot": -90` = lying with free arms. Story prop in `r`, in `l` it is hidden.

## Hangmérnök
- 2026-12-21: `turn_sfx: false` when the reveal is a silence; the automatic riser and boom kill it.
- 2026-12-21: put the line AFTER the picture's big moment (`voice_at`), never over it.
- 2026-12-24: the bar and the calm stairs have no air of their own: give them `beds`; never add "thunder" to a stairs shot with `strikes`, it already plays.

## Vágó
- 2026-12-21: a counter that stops, goes silent and comes back later as the payoff holds the viewer.
- 2026-12-24: write gold words without punctuation or they stay white; captions of a smoke-opened shot start at 2.6 s. A counter must not reach 0 before the story does.

## Kérések a motorhoz (for the nightly engine improvement, best first)
- a real two-person hug (lift, arms round the back)
- grade as a track, so the light can turn from cold to gold inside one shot
- 2026-12-24: a grey-haired `woman` look (old Grandma looks like the daughter), and gold words matched without punctuation
