# What the crew learned (one line each, dated, max 12 per department; replace the weakest)

## Látványtervező
- 2026-12-21: a place seen from outside and from inside must match: a warm window outside = a warm lamp inside.
- 2026-12-21: one colour for the thing that matters (the red ball, the girl's red hat, the scarf) and nothing else red.

## Operatőr és világosító
- 2026-12-21: the den's floor lamp burns out top left: keep it out of frame, or bloom <= 0.6, flare <= 0.35.
- 2026-12-21: the grade cannot change inside a shot: carry a light change with `exposure` + a long `light_leak`.
- 2026-12-21: set `"move": "static"` on a shot with exact framing, else the automatic move crops it.

## Animációs rendező
- 2026-12-21: `auto_vfx` puts frost / broken glass on loss words even when the story means the opposite: set it false.
- 2026-12-21: `{"do": "catch", "mime": true}` = catching with empty hands. A thrown ball makes no sound by itself.

## Hangmérnök
- 2026-12-21: `turn_sfx: false` when the reveal is a silence; the automatic riser and boom kill it.
- 2026-12-21: put the line AFTER the picture's big moment (`voice_at`), never over it.

## Vágó
- 2026-12-21: a counter that stops, goes silent and comes back later as the payoff holds the viewer.

## Kérések a motorhoz (for the nightly engine improvement, best first)
- a real two-person hug (lift, arms round the back)
- grade as a track, so the light can turn from cold to gold inside one shot
