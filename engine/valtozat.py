"""VARIETY (owner 2026-12-10): "the graphics must always be different - always the same place, the same house,
everything in the videos. Animate other things while he tells, animate everything, every video different.
Spectacular, transitions, thought clouds, everything."

Every video gets its own LOOK, picked automatically at render time so that it differs from the last videos
(history: tortenetek/latvany_elozmenyek.json). A look is
  sky      the atmosphere behind the stage: its colour and what moves in it (stars, snow, rain, leaves, aurora ...)
  grandpa  where Grandpa sits in his rocking chair (fireplace, porch, lake dock, campfire, library ...)
  places   which version of each everyday place is used (three living rooms, two offices, two kitchens ...)
  mirror   the places are drawn mirrored (another composition)
  house    the house style in HOUSE videos (gable, cottage, modern, A-frame, townhouse, log cabin)
  trans    the three transitions used between story scenes (iris, clock sweep, push, zoom, blinds, ink, sand, flash)
On top of the look, every video gets
  - thought clouds: Grandpa -> story opens through a thought cloud from his head, story -> Grandpa shrinks back
    into one, and his talking scenes show a small cloud with what he is remembering;
  - auto animation of the narration: concrete words in the sentence (phone, coffee, money, home, clock, love,
    book ...) pop in as glowing line-art icons the moment they are said, so what he says is shown, not only told.
Text type and colours stay exactly the MONO rule (the Studio look since 2026-12-14: Inter, white + Studio orange): only the picture changes.
A script can pin parts of the look with "look": {"sky": "snow", ...}; "look": false gives the classic stage.
"""
import json
import math
import os
import random
import re
import zlib
import cairo
import mono as M

W, H, FLOOR = M.W, M.H, M.FLOOR
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = os.path.join(ROOT, "tortenetek", "latvany_elozmenyek.json")

LOOK = None          # the current video's look (set by grandpa_engine.render); None = classic stage

# sky: (top colour, middle colour, haze colour) - all dark, the white line art and the gold words stay readable
SKIES = {
    "stars":     ((0.045, 0.055, 0.150), (0.025, 0.028, 0.070), (0.55, 0.62, 1.00)),
    "moon":      ((0.120, 0.055, 0.190), (0.045, 0.025, 0.080), (0.80, 0.70, 1.00)),
    "sunset":    ((0.190, 0.065, 0.180), (0.110, 0.040, 0.060), (1.00, 0.55, 0.25)),
    "snow":      ((0.085, 0.105, 0.160), (0.040, 0.048, 0.072), (0.80, 0.88, 1.00)),
    "rain":      ((0.050, 0.080, 0.110), (0.025, 0.038, 0.050), (0.55, 0.75, 0.90)),
    "leaves":    ((0.150, 0.080, 0.030), (0.065, 0.035, 0.018), (1.00, 0.60, 0.25)),
    "fireflies": ((0.030, 0.095, 0.070), (0.016, 0.045, 0.032), (0.85, 1.00, 0.45)),
    "aurora":    ((0.015, 0.085, 0.105), (0.012, 0.036, 0.048), (0.35, 1.00, 0.75)),
    "city":      ((0.105, 0.045, 0.135), (0.045, 0.025, 0.065), (1.00, 0.70, 0.45)),
    "dawn":      ((0.065, 0.095, 0.160), (0.080, 0.055, 0.080), (1.00, 0.70, 0.60)),
    "petals":    ((0.130, 0.045, 0.105), (0.055, 0.022, 0.045), (1.00, 0.65, 0.80)),
    "dust":      ((0.120, 0.088, 0.045), (0.055, 0.040, 0.024), (1.00, 0.82, 0.50)),
}
GRANDPA_SETS = ("fireplace", "porch", "rain_window", "garden", "library", "lake", "snow_window", "balcony",
                "campfire", "attic")
PLACE_ALTS = {"living": ("living", "living_fire", "living_window"), "office": ("office", "office_city"),
              "kitchen": ("kitchen", "kitchen_night"), "street": ("street", "street_rain"),
              "park": ("park", "park_pond")}
NEW_PLACES = ("train", "hospital", "school", "lake", "garden", "garage", "store", "concert", "car", "airport")
HOUSE_STYLES = ("gable", "cottage", "modern", "aframe", "townhouse", "cabin")
TRANSITIONS = ("iris", "clock", "push", "zoom", "blinds", "ink", "sand", "flash")
STORY_TYPES = ("mono", "legend", "drama", "escape")       # scene types that get transitions + auto animation
LINE = M.LINE


# ---------------------------------------------------------------- picking the look
def _recent(n=8):
    try:
        with open(HISTORY) as f:
            return json.load(f)[-n:]
    except Exception:
        return []


def remember(look, key=""):
    """append the look to the history (called by the pipeline after a real render)."""
    if not look:
        return
    hist = _recent(40)
    hist.append(dict(look, key=key))
    os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
    with open(HISTORY, "w") as f:
        json.dump(hist[-40:], f, indent=1, ensure_ascii=False)


def pick(script, recent=None, seed=None):
    """a look for this video that differs from the recent videos in every part."""
    pin = script.get("look")
    if pin is False:
        return None
    pin = pin if isinstance(pin, dict) else {}
    recent = _recent() if recent is None else recent
    s = seed if seed is not None else zlib.crc32(str(script.get("title") or json.dumps(script)[:300]).encode())
    rng = random.Random(s)

    def choose(opts, field, keep):
        if pin.get(field):
            return pin[field]
        used = [r.get(field) for r in recent[-keep:]]
        free = [o for o in opts if o not in used] or list(opts)
        return rng.choice(free)
    look = dict(sky=choose(tuple(SKIES), "sky", 8), grandpa=choose(GRANDPA_SETS, "grandpa", 7),
                house=choose(HOUSE_STYLES, "house", 4))
    places = {}
    for fam, alts in PLACE_ALTS.items():
        used = [(r.get("places") or {}).get(fam) for r in recent[-(len(alts) - 1):]]
        free = [a for a in alts if a not in used] or list(alts)
        places[fam] = (pin.get("places") or {}).get(fam) or rng.choice(free)
    look["places"] = places
    last_tr = {x for r in recent[-2:] for x in (r.get("trans") or [])}
    tfree = [x for x in TRANSITIONS if x not in last_tr]
    rng.shuffle(tfree)
    look["trans"] = pin.get("trans") or (tfree + [x for x in TRANSITIONS if x not in tfree])[:3]
    last_m = recent[-1].get("mirror") if recent else None
    look["mirror"] = pin.get("mirror", (not last_m) if last_m is not None else rng.random() < 0.5)
    return look


def set_look(look):
    global LOOK
    LOOK = look
    M._BG.clear()


# ---------------------------------------------------------------- background + atmosphere
def background_surface(base_rgb):
    """the stage background in the look's colours (cached by mono.background)."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    top, mid, haze = SKIES.get((LOOK or {}).get("sky"), (base_rgb, base_rgb, (1, 1, 1)))
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(0.55, *mid); g.add_color_stop_rgb(1, *base_rgb)
    c.set_source(g); c.paint()
    sky = (LOOK or {}).get("sky")
    if sky in ("sunset", "dawn", "city"):            # a low warm glow band behind the stage
        r = cairo.RadialGradient(W / 2, FLOOR - M.LIFT - 60, 40, W / 2, FLOOR - M.LIFT - 60, 900)
        r.add_color_stop_rgba(0, haze[0], haze[1], haze[2], 0.20); r.add_color_stop_rgba(1, haze[0], haze[1], haze[2], 0)
        c.set_source(r); c.paint()
    for y in range(20, H, 40):                       # faint dot grid (the MONO signature)
        for x in range(20, W, 40):
            c.new_sub_path(); c.arc(x, y, 1.4, 0, 2 * math.pi)
    c.set_source_rgba(1, 1, 1, 0.045); c.fill()
    g = cairo.RadialGradient(W / 2, H * 0.48, 200, W / 2, H * 0.48, 1150)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.7)
    c.set_source(g); c.paint()
    return s


def _h(i, k=1.0):
    """stable pseudo-random 0..1 for particle i."""
    return (math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1.0


def _dot(ctx, x, y, r, col, a):
    ctx.new_sub_path(); ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.fill()


def _glow_dot(ctx, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r * 4)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], a); g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    ctx.set_source(g); ctx.arc(x, y, r * 4, 0, 2 * math.pi); ctx.fill()
    _dot(ctx, x, y, r, col, min(1, a * 1.4))


def _leaf(ctx, x, y, s, rot, col, a):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s * 0.55)
    ctx.new_sub_path(); ctx.arc(0, 0, 10, 0, 2 * math.pi)
    ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.fill(); ctx.restore()


def atmosphere(ctx, gt):
    """what moves in the sky of this video (screen space, behind everything)."""
    if not LOOK:
        return
    sky = LOOK.get("sky"); haze = SKIES.get(sky, (0, 0, (1, 1, 1)))[2]
    ctx.save()
    if sky in ("stars", "moon", "aurora", "city", "fireflies"):
        n = 70 if sky == "stars" else 40
        for i in range(n):
            x, y = _h(i) * W, 60 + _h(i, 2) * 980
            tw = 0.35 + 0.65 * abs(math.sin(gt * (0.8 + _h(i, 3) * 2.2) + i))
            _dot(ctx, x, y, 1.2 + 1.6 * _h(i, 4), (1, 1, 1), 0.22 * tw)
    if sky == "stars":                                 # a shooting star every ~7 s
        p = (gt % 7.0) / 1.1
        if p < 1:
            x0, y0 = 980 - 300 * _h(int(gt / 7)), 160 + 200 * _h(int(gt / 7), 5)
            x, y = x0 - 520 * p, y0 + 220 * p
            g = cairo.LinearGradient(x, y, x + 160, y - 68)
            g.add_color_stop_rgba(0, 1, 1, 1, 0.55 * (1 - p)); g.add_color_stop_rgba(1, 1, 1, 1, 0)
            ctx.set_source(g); ctx.set_line_width(3); ctx.move_to(x, y); ctx.line_to(x + 160, y - 68); ctx.stroke()
    elif sky == "moon":
        mx, my = 860 + math.sin(gt * 0.05) * 10, 330
        g = cairo.RadialGradient(mx, my, 20, mx, my, 330)
        g.add_color_stop_rgba(0, 0.95, 0.9, 1, 0.16); g.add_color_stop_rgba(1, 0.95, 0.9, 1, 0)
        ctx.set_source(g); ctx.arc(mx, my, 330, 0, 2 * math.pi); ctx.fill()
        _dot(ctx, mx, my, 62, (0.96, 0.94, 1.0), 0.22)
        _dot(ctx, mx + 22, my - 12, 54, SKIES["moon"][0], 0.9)       # crescent
        for i in range(3):                                            # slow clouds over the moon
            cx = (i * 430 + gt * (14 + i * 5)) % 1500 - 260
            for j, (dx, r) in enumerate(((0, 46), (54, 60), (116, 42))):
                _dot(ctx, cx + dx, 420 + i * 90 - (r - 42) * 0.4, r, (0.6, 0.5, 0.8), 0.045)
    elif sky == "sunset":
        sx, sy = 540, FLOOR - M.LIFT - 90 + math.sin(gt * 0.1) * 6
        g = cairo.RadialGradient(sx, sy, 30, sx, sy, 420)
        g.add_color_stop_rgba(0, 1, 0.62, 0.28, 0.22); g.add_color_stop_rgba(1, 1, 0.5, 0.2, 0)
        ctx.set_source(g); ctx.arc(sx, sy, 420, 0, 2 * math.pi); ctx.fill()
        for i in range(5):                                            # thin glowing cloud streaks
            y = 640 + i * 70; x = (i * 260 + gt * (8 + i * 3)) % 1400 - 300
            g = cairo.LinearGradient(x, 0, x + 420, 0)
            for st, al in ((0, 0), (0.5, 0.10), (1, 0)):
                g.add_color_stop_rgba(st, 1, 0.6 + i * 0.05, 0.4, al)
            ctx.set_source(g); ctx.rectangle(x, y, 420, 7); ctx.fill()
        for i in range(4):                                            # birds crossing the sun
            bx = (gt * 70 + i * 90) % 1500 - 200; by = 700 + i * 24 + math.sin(gt * 2 + i) * 8
            fl = math.sin(gt * 10 + i) * 9
            ctx.set_source_rgba(0, 0, 0, 0.5); ctx.set_line_width(2.4)
            ctx.move_to(bx - 14, by - fl); ctx.line_to(bx, by); ctx.line_to(bx + 14, by - fl); ctx.stroke()
    elif sky == "snow":
        for layer, (n, sp, r, al) in enumerate(((70, 40, 2.0, 0.30), (45, 70, 3.0, 0.40), (20, 110, 4.6, 0.45))):
            for i in range(n):
                x = (_h(i, layer + 7) * W + math.sin(gt * 0.9 + i) * 24) % W
                y = (_h(i, layer + 9) * H + gt * sp) % (H + 40) - 20
                _dot(ctx, x, y, r, (1, 1, 1), al)
    elif sky == "rain":
        ctx.set_line_width(1.6)
        for i in range(90):
            x = (_h(i, 3) * (W + 300) - gt * 120) % (W + 300) - 150
            y = (_h(i, 6) * H + gt * 1500) % (H + 200) - 100
            ctx.set_source_rgba(0.75, 0.85, 1.0, 0.13 + 0.10 * _h(i, 8))
            ctx.move_to(x, y); ctx.line_to(x - 9, y + 46); ctx.stroke()
        fl = max(0.0, math.sin(gt * 0.7) - 0.985) * 40                 # rare far lightning
        if fl > 0:
            ctx.set_source_rgba(0.8, 0.9, 1.0, 0.18 * fl); ctx.paint()
    elif sky == "leaves":
        for i in range(26):
            x = (_h(i) * W + math.sin(gt * 1.1 + i) * 60 + gt * 25) % (W + 60) - 30
            y = (_h(i, 4) * H + gt * (60 + 50 * _h(i, 5))) % (H + 60) - 30
            col = (1.0, 0.45 + 0.3 * _h(i, 6), 0.15)
            _leaf(ctx, x, y, 0.9 + 0.8 * _h(i, 7), gt * (1 + _h(i, 8) * 2) + i, col, 0.30)
    elif sky == "fireflies":
        for i in range(24):
            x = (_h(i) * W + math.sin(gt * 0.6 + i * 2) * 70) % W
            y = 420 + _h(i, 3) * 1000 + math.cos(gt * 0.5 + i) * 50
            blink = max(0.0, math.sin(gt * (1.2 + _h(i, 5)) + i * 1.7))
            _glow_dot(ctx, x, y, 3.0, haze, 0.55 * blink)
    elif sky == "aurora":
        for band in range(3):
            pts = [(x, 260 + band * 90 + math.sin(x / 160 + gt * 0.6 + band) * 60 + math.sin(x / 47 + gt) * 12)
                   for x in range(-40, W + 60, 30)]
            for wdt, al in ((70, 0.035), (34, 0.05), (10, 0.08)):
                ctx.set_source_rgba(0.3 + band * 0.15, 1.0, 0.7 - band * 0.1, al)
                ctx.set_line_width(wdt); ctx.move_to(*pts[0])
                for p in pts[1:]:
                    ctx.line_to(*p)
                ctx.stroke()
    elif sky == "city":
        base = FLOOR - M.LIFT - 40
        rng = random.Random(7)
        x = -10
        while x < W:
            bw = rng.randint(60, 130); bh = rng.randint(140, 420)
            ctx.rectangle(x, base - bh, bw - 6, bh); ctx.set_source_rgba(0.10, 0.06, 0.14, 0.8); ctx.fill()
            for r in range(bh // 36):
                for cc in range((bw - 16) // 22):
                    if rng.random() < 0.45:
                        on = math.sin(gt * 0.4 + r * 3 + cc * 5 + x) > -0.6
                        ctx.rectangle(x + 8 + cc * 22, base - bh + 12 + r * 36, 10, 16)
                        ctx.set_source_rgba(1, 0.8, 0.5, 0.18 if on else 0.04); ctx.fill()
            x += bw
        for i in range(14):                                           # bokeh lights
            bx = (_h(i) * W + gt * 6 * (1 if i % 2 else -1)) % W; by = base - 520 - _h(i, 2) * 300
            _glow_dot(ctx, bx, by, 6 + 8 * _h(i, 3), haze, 0.10)
    elif sky == "dawn":
        for i in range(6):
            bx = (gt * 60 + i * 110) % 1500 - 200; by = 520 + (i % 3) * 40 + math.sin(gt * 1.5 + i) * 10
            fl = math.sin(gt * 9 + i) * 10
            ctx.set_source_rgba(1, 1, 1, 0.28); ctx.set_line_width(2.4)
            ctx.move_to(bx - 15, by - fl); ctx.line_to(bx, by); ctx.line_to(bx + 15, by - fl); ctx.stroke()
        g = cairo.LinearGradient(0, FLOOR - M.LIFT - 300, 0, FLOOR - M.LIFT)
        g.add_color_stop_rgba(0, 1, 0.7, 0.6, 0); g.add_color_stop_rgba(1, 1, 0.7, 0.6, 0.12)
        ctx.set_source(g); ctx.rectangle(0, FLOOR - M.LIFT - 300, W, 300); ctx.fill()
    elif sky == "petals":
        for i in range(30):
            x = (_h(i) * W + math.sin(gt * 1.3 + i) * 50 + gt * 40) % (W + 60) - 30
            y = (_h(i, 4) * H + gt * (50 + 40 * _h(i, 5))) % (H + 60) - 30
            _leaf(ctx, x, y, 0.6 + 0.5 * _h(i, 7), gt * 2 + i, (1.0, 0.72, 0.84), 0.30)
    elif sky == "dust":
        for i in range(3):                                            # god rays from the top left
            x0 = 80 + i * 210
            g = cairo.LinearGradient(x0, 0, x0 + 420, 1300)
            g.add_color_stop_rgba(0, 1, 0.85, 0.55, 0.06 + 0.02 * math.sin(gt * 0.7 + i)); g.add_color_stop_rgba(1, 1, 0.85, 0.55, 0)
            ctx.set_source(g); ctx.move_to(x0, 0); ctx.line_to(x0 + 90, 0); ctx.line_to(x0 + 640, 1300)
            ctx.line_to(x0 + 380, 1300); ctx.close_path(); ctx.fill()
        for i in range(50):
            x = (_h(i) * W + math.sin(gt * 0.3 + i) * 40) % W
            y = (_h(i, 3) * 1400 - gt * 12 * _h(i, 4)) % 1400
            _dot(ctx, x, y, 1.4 + 1.6 * _h(i, 5), haze, 0.25 * abs(math.sin(gt * 0.8 + i)))
    ctx.restore()


# ---------------------------------------------------------------- line-art helpers (stage space)
def _ln(ctx, pts, a, lw=3.0, col=LINE, close=False):
    M._ln(ctx, pts, a, lw, col, close)


def _box(ctx, x, y, w, h, a, lw=3.0, r=6):
    M._box(ctx, x, y, w, h, a, lw, r)


def _circ(ctx, x, y, r, a, lw=3.0, col=LINE):
    M._circ(ctx, x, y, r, a, lw, col)


def _flame(ctx, x, y, s, a, gt, n=3):
    """a little fire: gold tongues that flicker."""
    for i in range(n):
        ph = gt * (7 + i * 2.3) + i * 1.7
        hgt = s * (70 + 22 * math.sin(ph)) * (1 - i * 0.22)
        w = s * (26 - i * 6)
        xx = x + (i - 1) * s * 16 + math.sin(ph * 0.7) * 4
        ctx.save(); ctx.move_to(xx - w, y)
        ctx.curve_to(xx - w, y - hgt * 0.5, xx - w * 0.2, y - hgt * 0.7, xx + math.sin(ph) * 6, y - hgt)
        ctx.curve_to(xx + w * 0.2, y - hgt * 0.7, xx + w, y - hgt * 0.5, xx + w, y); ctx.close_path()
        ctx.set_source_rgba(1.0, 0.55 + 0.2 * i, 0.18 + 0.1 * i, (0.55 - i * 0.1) * a * 2.2); ctx.fill(); ctx.restore()
    g = cairo.RadialGradient(x, y - 40 * s, 10, x, y - 40 * s, 300 * s)
    g.add_color_stop_rgba(0, 1, 0.6, 0.25, 0.16 * a * 2 * (0.85 + 0.15 * math.sin(gt * 11)))
    g.add_color_stop_rgba(1, 1, 0.6, 0.25, 0)
    ctx.set_source(g); ctx.arc(x, y - 40 * s, 300 * s, 0, 2 * math.pi); ctx.fill()


def _sparks(ctx, x, y, a, gt, n=10):
    for i in range(n):
        p = (gt * 0.6 + _h(i)) % 1.0
        sx = x + math.sin(i * 2.1 + p * 6) * 30 * p + (_h(i, 2) - 0.5) * 40
        _dot(ctx, sx, y - p * 260, 2.2 * (1 - p) + 0.6, (1, 0.75, 0.35), a * 2 * (1 - p))


def _books(ctx, x, y, w, a, seed=1):
    rng = random.Random(seed); xx = x
    while xx < x + w - 10:
        bw = rng.randint(12, 22); bh = rng.randint(54, 82)
        if rng.random() < 0.15:
            _ln(ctx, [(xx, y), (xx + bh * 0.5, y - bh * 0.85)], a, 2.4); xx += bh * 0.5 + 4; continue
        _box(ctx, xx, y - bh, bw, bh, a, 2.2, 2); xx += bw + 3


def _window_with(ctx, x, y, w, h, a, gt, inside):
    _box(ctx, x, y, w, h, a, 3.2, 6)
    ctx.save(); ctx.rectangle(x + 4, y + 4, w - 8, h - 8); ctx.clip()
    inside(ctx)
    ctx.restore()
    _ln(ctx, [(x + w / 2, y), (x + w / 2, y + h)], a, 2.6); _ln(ctx, [(x, y + h / 2), (x + w, y + h / 2)], a, 2.6)


def _curtain(ctx, x, y, h, a, gt, side=1):
    sw = math.sin(gt * 0.9) * 6
    _ln(ctx, [(x, y), (x + side * (30 + sw), y + h * 0.5), (x + side * 18, y + h)], a, 3)
    _ln(ctx, [(x + side * 10, y), (x + side * (52 + sw), y + h * 0.55), (x + side * 40, y + h)], a * 0.7, 2.4)


def _pine(ctx, x, base, s, a, gt):
    sw = math.sin(gt * 0.8 + x) * 3
    for i in range(3):
        yy = base - 70 * s - i * 70 * s; ww = (90 - i * 22) * s
        _ln(ctx, [(x - ww, yy + 30 * s), (x + sw, yy - 70 * s), (x + ww, yy + 30 * s)], a, 3, close=True)
    _ln(ctx, [(x, base), (x, base - 70 * s)], a, 3)


# ---------------------------------------------------------------- Grandpa's corners (where he tells the story)
def grandpa_set(ctx, name, a, gt):
    """the place around the rocking chair; elements kept right/high so Grandpa and the child stay clear."""
    F = FLOOR
    if name == "fireplace":
        x0 = 720
        _ln(ctx, [(x0, F), (x0, F - 300), (x0 + 300, F - 300), (x0 + 300, F)], a, 3.4)
        _ln(ctx, [(x0 - 24, F - 300), (x0 + 324, F - 300)], a, 4)
        _ln(ctx, [(x0 + 60, F), (x0 + 60, F - 190), (x0 + 240, F - 190), (x0 + 240, F)], a, 3)
        _flame(ctx, x0 + 150, F - 10, 1.2, a, gt)
        _sparks(ctx, x0 + 150, F - 70, a * 0.6, gt, 6)
        M._clock(ctx, x0 + 80, F - 350, 34, a, gt, 0.4)
        for i, (fx, fh) in enumerate(((x0 + 160, 70), (x0 + 230, 54))):
            _box(ctx, fx, F - 300 - fh - 4, 50, fh, a, 2.4, 3)
        _ln(ctx, [(x0 + 150, F - 300), (x0 + 150, 0)], a * 0.6, 2.4)      # chimney breast
    elif name == "porch":
        _ln(ctx, [(0, 600), (W, 560)], a, 4)                                   # porch roof edge
        for px in (60, 560, 1040):
            _ln(ctx, [(px, 600 - px * 0.04), (px, F)], a, 3.4)
        _ln(ctx, [(600, F - 150), (W, F - 150)], a, 3.2)                       # railing
        for i in range(9):
            _ln(ctx, [(620 + i * 52, F - 150), (620 + i * 52, F)], a * 0.8, 2.2)
        sw = math.sin(gt * 1.4) * 0.25                                         # lantern swinging in the breeze
        lx, ly = 820 + math.sin(sw) * 70, 570 + math.cos(sw) * 70
        _ln(ctx, [(820, 570), (lx, ly)], a, 2)
        _box(ctx, lx - 20, ly, 40, 56, a, 2.6, 6)
        M._lamp(ctx, lx, ly - 40, a * 0.4, gt)
        _circ(ctx, 820, 900, 110, a, 3, M.ACCENT)                              # the setting sun over the fields
        for i in range(3):
            _ln(ctx, [(600, 1010 + i * 34), (W, 1000 + i * 34)], a * (0.7 - i * 0.15), 2.2)
    elif name == "rain_window":
        def inside(c):
            for i in range(22):
                x = 660 + (_h(i) * 330); y = (620 + _h(i, 2) * 330 + gt * 380) % 340 + 620
                c.set_source_rgba(0.75, 0.85, 1, 0.5 * a); c.set_line_width(2); c.move_to(x, y); c.line_to(x - 4, y + 22); c.stroke()
            for i in range(8):                                                  # drops running down the glass
                x = 670 + _h(i, 5) * 300; y = 640 + ((gt * 40 * (0.5 + _h(i, 6)) + _h(i, 7) * 300) % 300)
                _dot(c, x, y, 4, (0.8, 0.9, 1), a * 0.9)
        _window_with(ctx, 650, 620, 350, 340, a, gt, inside)
        _curtain(ctx, 640, 600, 400, a, gt, -1); _curtain(ctx, 1010, 600, 400, a, gt, 1)
        _ln(ctx, [(630, 980), (1020, 980)], a, 4)                               # sill
        _box(ctx, 700, 930, 46, 50, a, 2.4, 4); M._steam(ctx, 723, 920, a * 2, gt)
        M._lamp(ctx, 840, 520, a, gt)
    elif name == "garden":
        tx = 880; sw = math.sin(gt * 1.1) * 8
        _ln(ctx, [(tx - 24, F), (tx - 14, F - 330), (tx + 14, F - 330), (tx + 24, F)], a, 3.4)
        for dx, dy, r in ((0, -470, 150), (-130, -390, 100), (120, -390, 100)):
            _circ(ctx, tx + dx + sw, F + dy, r, a)
        for i in range(6):                                                      # apples / leaves letting go
            p = (gt * 0.25 + _h(i)) % 1.0
            _leaf(ctx, tx - 160 + _h(i, 2) * 320 + math.sin(p * 9) * 30, F - 470 + p * 470, 1.1, p * 8,
                  (1, 0.7, 0.3), a * 1.2 * (1 - p))
        _ln(ctx, [(560, F - 110), (W, F - 110)], a, 2.6)                       # fence
        for i in range(10):
            _ln(ctx, [(580 + i * 50, F), (580 + i * 50, F - 140), (595 + i * 50, F - 155), (610 + i * 50, F - 140), (610 + i * 50, F)], a * 0.8, 2.2)
        for i in range(5):                                                      # flowers that sway
            fx_ = 40 + i * 44; s2 = math.sin(gt * 2 + i) * 6
            _ln(ctx, [(fx_, F), (fx_ + s2, F - 70)], a, 2.2); _circ(ctx, fx_ + s2, F - 78, 9, a, 2.4, M.ACCENT)
        _circ(ctx, 220, 640, 60, a, 3, M.ACCENT)
    elif name == "library":
        for sx in (640, 850):
            _ln(ctx, [(sx, F), (sx, 560), (sx + 190, 560), (sx + 190, F)], a, 3.2)
            for r in range(5):
                y = 700 + r * 140
                _ln(ctx, [(sx, y), (sx + 190, y)], a, 2.6)
                _books(ctx, sx + 8, y, 176, a, seed=sx + r)
        _ln(ctx, [(600, F), (690, 600)], a * 0.8, 2.6); _ln(ctx, [(640, F), (730, 600)], a * 0.8, 2.6)   # ladder
        for i in range(6):
            yy = F - 60 - i * 120
            _ln(ctx, [(600 + (F - yy) * 0.117, yy), (640 + (F - yy) * 0.117, yy)], a * 0.8, 2.2)
        M._lamp(ctx, 120, 560, a, gt)
        for i in range(4):                                                      # dust in the lamp light
            p = (gt * 0.15 + _h(i)) % 1
            _dot(ctx, 90 + _h(i, 2) * 80, 640 + p * 300, 2, (1, 0.9, 0.6), a * (1 - p))
    elif name == "lake":
        _ln(ctx, [(560, F - 60), (W, F - 60)], a, 3.4)                         # dock
        for i in range(8):
            _ln(ctx, [(580 + i * 62, F - 60), (580 + i * 62, F)], a * 0.8, 2.4)
        _ln(ctx, [(0, 1040), (W, 1040)], a * 0.9, 2.6)                          # far shore
        for i, hx in enumerate((0, 260, 640)):
            _ln(ctx, [(hx, 1040), (hx + 180, 900 + i * 30), (hx + 400, 1040)], a * 0.7, 2.6)
        mx = 820; _circ(ctx, mx, 700, 56, a, 3, M.ACCENT)                       # moon + its shimmer on the water
        for r in range(6):
            yy = 1080 + r * 36; ww = 90 - r * 10 + math.sin(gt * 2 + r) * 14
            _ln(ctx, [(mx - ww, yy), (mx + ww, yy)], a * (1 - r * 0.12), 2.6, M.ACCENT)
        for r in range(4):
            yy = 1120 + r * 50
            _ln(ctx, [(x, yy + math.sin(x / 60 + gt * 1.4 + r) * 5) for x in range(0, 560, 28)], a * 0.6, 2)
        for i in range(5):                                                      # reeds
            rx = 40 + i * 30; s2 = math.sin(gt * 1.6 + i) * 8
            _ln(ctx, [(rx, F), (rx + s2, F - 180 - i * 12)], a, 2.4)
        _ln(ctx, [(1000, F - 60), (760, 760)], a, 2.4)                          # fishing rod + line
        _ln(ctx, [(760, 760), (740 + math.sin(gt) * 6, 1100)], a * 0.6, 1.4)
    elif name == "snow_window":
        def inside(c):
            for i in range(30):
                x = 660 + (_h(i) * 330 + math.sin(gt + i) * 10); y = (620 + _h(i, 2) * 330 + gt * 70) % 340 + 620
                _dot(c, x, y, 3, (1, 1, 1), a * 1.2)
            _ln(c, [(650, 930), (760, 900), (880, 915), (1000, 895)], a, 2.6)
            _pine(c, 760, 925, 0.7, a, gt)
        _window_with(ctx, 650, 620, 350, 340, a, gt, inside)
        _ln(ctx, [(630, 980), (1020, 980)], a, 4)
        cols = [(1, 0.4, 0.35), (1, 0.8, 0.3), (0.5, 0.8, 1), (0.6, 1, 0.5)]
        for i in range(12):                                                     # string lights that twinkle
            x = 640 + i * 33; y = 590 + math.sin(i / 11 * math.pi) * 34
            on = 0.4 + 0.6 * abs(math.sin(gt * 2.2 + i * 1.3))
            _glow_dot(ctx, x, y, 3.4, cols[i % 4], a * 1.3 * on)
        sx = 860                                                               # stove with a kettle
        _box(ctx, sx, F - 180, 150, 180, a, 3, 6); _flame(ctx, sx + 75, F - 30, 0.55, a, gt)
        _circ(ctx, sx + 75, F - 210, 30, a); M._steam(ctx, sx + 100, F - 240, a * 2, gt)
    elif name == "balcony":
        base = 1080; rng = random.Random(3); x = 560
        while x < W:
            bw = rng.randint(70, 130); bh = rng.randint(220, 480)
            _box(ctx, x, base - bh, bw - 10, bh, a * 0.8, 2.4, 2)
            for r in range(bh // 60):
                for cc in range((bw - 30) // 30):
                    if rng.random() < 0.5 and math.sin(gt * 0.5 + r * 2 + cc * 3 + x) > -0.5:
                        ctx.rectangle(x + 10 + cc * 30, base - bh + 16 + r * 60, 14, 22)
                        ctx.set_source_rgba(1, 0.85, 0.5, 0.35 * a); ctx.fill()
            x += bw
        _ln(ctx, [(560, F - 170), (W, F - 170)], a, 3.6)                       # railing
        for i in range(11):
            _ln(ctx, [(570 + i * 48, F - 170), (570 + i * 48, F)], a * 0.8, 2.2)
        for i in range(10):                                                     # string lights
            x = 580 + i * 50; y = 560 + math.sin(i / 9 * math.pi) * 40
            _glow_dot(ctx, x, y, 3.2, (1, 0.85, 0.5), a * 1.2 * (0.5 + 0.5 * abs(math.sin(gt * 1.7 + i))))
        _box(ctx, 960, F - 250, 60, 70, a, 2.6, 6)
        for i in range(4):
            s2 = math.sin(gt * 1.3 + i) * 5
            _ln(ctx, [(990, F - 250), (950 + i * 26 + s2, F - 330 - (i % 2) * 30)], a, 2.4)
    elif name == "campfire":
        for px, s in ((620, 1.3), (760, 1.6), (930, 1.2), (1040, 1.5), (60, 1.4)):
            _pine(ctx, px, 1080, s, a * 0.8, gt)
        _ln(ctx, [(640, F), (760, F - 200), (880, F)], a, 3.2)                 # tent
        _ln(ctx, [(760, F - 200), (760, F)], a * 0.7, 2.4)
        fx_ = 930
        _ln(ctx, [(fx_ - 60, F - 4), (fx_ + 60, F - 26)], a, 4); _ln(ctx, [(fx_ - 60, F - 26), (fx_ + 60, F - 4)], a, 4)
        _flame(ctx, fx_, F - 20, 1.0, a, gt)
        _sparks(ctx, fx_, F - 90, a, gt, 12)
    elif name == "attic":
        _ln(ctx, [(0, 760), (540, 480), (W, 760)], a, 3.6)                      # roof beams
        for i in range(1, 4):
            _ln(ctx, [(540 - i * 150, 480 + i * 78), (540 - i * 150, F)], a * 0.35, 2.2)
            _ln(ctx, [(540 + i * 150, 480 + i * 78), (540 + i * 150, F)], a * 0.35, 2.2)
        _circ(ctx, 820, 720, 70, a, 3.4)                                       # round window with the moon
        _ln(ctx, [(750, 720), (890, 720)], a, 2.2); _ln(ctx, [(820, 650), (820, 790)], a, 2.2)
        _dot(ctx, 845, 700, 14, (1, 0.9, 0.6), a * 0.8)
        sw = math.sin(gt * 1.2) * 0.2                                            # swinging bulb
        bx, by = 540 + math.sin(sw) * 160, 480 + math.cos(sw) * 160
        _ln(ctx, [(540, 480), (bx, by)], a, 2)
        _glow_dot(ctx, bx, by + 12, 9, (1, 0.85, 0.5), a * 1.4)
        _box(ctx, 760, F - 150, 220, 150, a, 3, 10)                              # old trunk
        _ln(ctx, [(760, F - 110), (980, F - 110)], a, 2.6); _box(ctx, 855, F - 125, 30, 30, a, 2.4, 4)
        for i in range(3):
            _box(ctx, 990 - i * 10, F - 220 - i * 60, 70, 60, a * 0.7, 2.4, 3)


# ---------------------------------------------------------------- more places (also new names for writers)
def _variant_place(ctx, name, a, gt):
    F = FLOOR
    if name == "living_fire":
        grandpa_set(ctx, "fireplace", a, gt)
        _ln(ctx, [(300, F - 60), (300, F - 190), (340, F - 190), (340, F - 120), (600, F - 120), (600, F - 190), (640, F - 190), (640, F - 60)], a, 3.2)
        _ln(ctx, [(290, F - 60), (650, F - 60)], a, 3.2)
    elif name == "living_window":
        def inside(c):
            for i in range(14):
                x = 360 + _h(i) * 380; y = 640 + _h(i, 2) * 260
                _dot(c, x, y, 2, (1, 1, 1), a * (0.5 + 0.5 * abs(math.sin(gt + i))))
            _circ(c, 650, 700, 40, a, 3, M.ACCENT)
        _window_with(ctx, 340, 620, 420, 330, a, gt, inside)
        _curtain(ctx, 330, 600, 380, a, gt, -1); _curtain(ctx, 770, 600, 380, a, gt, 1)
        _ln(ctx, [(560, F - 60), (560, F - 160), (1000, F - 160), (1000, F - 60)], a, 3.2)   # long sofa
        _ln(ctx, [(550, F - 60), (1010, F - 60)], a, 3.2)
        for i in range(3):
            _box(ctx, 600 + i * 130, F - 150, 100, 70, a * 0.8, 2.4, 14)
        _ln(ctx, [(200, F), (200, F - 300)], a, 3); _ln(ctx, [(150, F - 300), (250, F - 300), (230, F - 370), (170, F - 370)], a, 3, close=True)
    elif name == "office_city":
        for i in range(3):                                                       # floor-to-ceiling windows
            _box(ctx, 320 + i * 240, 560, 220, 560, a * 0.8, 2.6, 2)
        rng = random.Random(11)
        for i in range(9):
            bx = 330 + i * 78; bh = rng.randint(160, 420)
            _box(ctx, bx, 1110 - bh, 60, bh, a * 0.5, 2, 2)
        for i in range(5):                                                       # desks in a row with screens glowing
            dx = 330 + i * 150
            _ln(ctx, [(dx, F - 140), (dx + 120, F - 140)], a, 3)
            _box(ctx, dx + 30, F - 210, 60, 46, a, 2.4, 3)
            fl = 0.5 + 0.5 * math.sin(gt * 3 + i)
            ctx.rectangle(dx + 34, F - 206, 52, 38); ctx.set_source_rgba(0.6, 0.8, 1, 0.12 * a * 2 * fl); ctx.fill()
        M._clock(ctx, 180, 700, 50, a, gt, 4.0)
    elif name == "kitchen_night":
        M._lamp(ctx, 640, 560, a, gt)
        _ln(ctx, [(420, F - 210), (860, F - 210)], a, 3.4)
        _ln(ctx, [(440, F - 210), (450, F)], a); _ln(ctx, [(840, F - 210), (830, F)], a)
        _box(ctx, 880, F - 420, 150, 420, a, 3, 8)                               # fridge humming
        _ln(ctx, [(880, F - 270), (1030, F - 270)], a, 2.4)
        hum = 0.5 + 0.5 * math.sin(gt * 6)
        _dot(ctx, 1010, F - 300, 4, (0.5, 1, 0.6), a * hum)
        _box(ctx, 560, F - 280, 70, 70, a, 2.6, 30); M._steam(ctx, 595, F - 290, a * 2, gt)
        def inside(c):
            _circ(c, 360, 690, 30, a, 3, M.ACCENT)
        _window_with(ctx, 260, 620, 220, 200, a, gt, inside)
    elif name == "street_rain":
        for i, lx in enumerate((320, 700, 1040)):                                # lamp posts with rain in their light
            _ln(ctx, [(lx, F), (lx, 700), (lx - 50, 680)], a, 3)
            g = cairo.RadialGradient(lx - 50, 700, 4, lx - 50, 700, 230)
            g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.22 * a); g.add_color_stop_rgba(1, 1, 0.85, 0.5, 0)
            ctx.set_source(g); ctx.arc(lx - 50, 700, 230, 0, 2 * math.pi); ctx.fill()
            for j in range(10):
                x = lx - 140 + _h(j + i * 10) * 180; y = 700 + (gt * 900 + _h(j, 4) * 600) % 600
                ctx.set_source_rgba(0.8, 0.9, 1, 0.45 * a); ctx.set_line_width(1.6); ctx.move_to(x, y); ctx.line_to(x - 4, y + 22); ctx.stroke()
        for r in range(3):                                                       # puddle ripples
            p = (gt * 0.8 + r / 3) % 1
            ctx.save(); ctx.translate(560, F - 8); ctx.scale(1, 0.22)
            _circ(ctx, 0, 0, 20 + p * 120, a * (1 - p), 2.4); ctx.restore()
        cx = (gt * 200) % 1700 - 300
        _ln(ctx, [(cx, F - 20), (cx, F - 60), (cx + 40, F - 100), (cx + 150, F - 100), (cx + 190, F - 60), (cx + 210, F - 60), (cx + 210, F - 20)], a * 1.1, 3, close=True)
        _glow_dot(ctx, cx + 205, F - 50, 6, (1, 0.9, 0.6), a)
    elif name == "park_pond":
        ctx.save(); ctx.translate(760, F - 40); ctx.scale(1, 0.2); _circ(ctx, 0, 0, 260, a, 3); ctx.restore()
        for r in range(3):
            p = (gt * 0.5 + r / 3) % 1
            ctx.save(); ctx.translate(820, F - 40); ctx.scale(1, 0.2); _circ(ctx, 0, 0, 20 + p * 160, a * (1 - p), 2); ctx.restore()
        dx = 640 + math.sin(gt * 0.4) * 120                                       # a duck gliding
        _ln(ctx, [(dx - 30, F - 46), (dx + 20, F - 46), (dx + 30, F - 66), (dx + 40, F - 76)], a, 2.6)
        _circ(ctx, dx + 40, F - 82, 9, a, 2.4)
        for tx in (360, 1000):
            sw = math.sin(gt * 1.2 + tx) * 6
            _ln(ctx, [(tx, F), (tx, F - 260)], a, 3.2)
            _circ(ctx, tx + sw, F - 330, 90, a, 3)
        for i in range(8):
            p = (gt * 0.2 + _h(i)) % 1.0
            _leaf(ctx, 300 + _h(i, 3) * 760 + math.sin(p * 8) * 30, 700 + p * 600, 1.0, p * 7, (1, 0.6, 0.25), a * 1.4 * (1 - p))
    # ---- new places
    elif name == "train":
        _ln(ctx, [(0, F - 40), (W, F - 40)], a, 2.4)
        off = (gt * 380) % 1600                                                  # train rolling through
        for car in range(3):
            x0 = W - off + car * 360 - 200
            _box(ctx, x0, F - 330, 340, 280, a, 3.2, 18)
            for wi in range(3):
                _box(ctx, x0 + 24 + wi * 104, F - 290, 80, 70, a, 2.4, 6)
                ctx.rectangle(x0 + 26 + wi * 104, F - 288, 76, 66); ctx.set_source_rgba(1, 0.85, 0.5, 0.12 * a * 2); ctx.fill()
            for wx in (60, 280):
                _circ(ctx, x0 + wx, F - 36, 26, a)
        _ln(ctx, [(120, F), (120, 640), (420, 640)], a, 3)                       # station clock
        M._clock(ctx, 420, 700, 52, a, gt, 1.5)
    elif name == "hospital":
        _box(ctx, 620, F - 160, 380, 100, a, 3, 10)                              # bed
        _ln(ctx, [(640, F - 60), (640, F)], a); _ln(ctx, [(980, F - 60), (980, F)], a)
        _box(ctx, 640, F - 200, 110, 46, a, 2.6, 18)
        _box(ctx, 380, 640, 200, 130, a, 3, 8)                                    # heart monitor
        ph = (gt * 1.1) % 1.0
        pts = []
        for i in range(40):
            x = 390 + i * 4.6; q = (i / 40 - ph) % 1.0
            y = 705 - (60 if 0.48 < q < 0.5 else (-30 if 0.5 <= q < 0.52 else 0))
            pts.append((x, y))
        _ln(ctx, pts, a * 1.4, 2.6, (0.5, 1, 0.6))
        _ln(ctx, [(480, 770), (480, F)], a, 2.6)
        _ln(ctx, [(900, F - 160), (900, 620)], a, 2.4); _box(ctx, 870, 620, 60, 90, a, 2.4, 10)   # drip
        p = (gt * 0.9) % 1
        _dot(ctx, 900, 720 + p * 120, 4, (0.8, 0.9, 1), a * (1 - p) * 2)
    elif name == "school":
        _box(ctx, 300, 600, 520, 300, a, 3.4, 6)                                 # blackboard with sums being written
        txt_p = (gt * 0.5) % 1.0
        _ln(ctx, [(340, 680), (340 + 300 * min(1, txt_p * 1.6), 680)], a, 3)
        _ln(ctx, [(340, 760), (340 + 220 * min(1, max(0, txt_p * 1.6 - 0.4)), 760)], a, 3)
        for i in range(3):
            dx = 340 + i * 230
            _ln(ctx, [(dx, F - 150), (dx + 170, F - 150)], a, 3); _ln(ctx, [(dx + 20, F - 150), (dx + 20, F)], a); _ln(ctx, [(dx + 150, F - 150), (dx + 150, F)], a)
        M._clock(ctx, 920, 640, 50, a, gt, 1.0)
        _ln(ctx, [(860, 760), (980, 760)], a, 2.4)
        for i in range(4):
            _box(ctx, 870 + i * 26, 700, 18, 60, a * 0.8, 2, 2)
    elif name == "lake":
        grandpa_set(ctx, "lake", a, gt)
    elif name == "garden":
        grandpa_set(ctx, "garden", a, gt)
    elif name == "garage":
        _ln(ctx, [(300, F), (300, 760), (640, 600), (980, 760), (980, F)], a, 3.4)
        for i in range(6):
            _ln(ctx, [(380, 820 + i * 56), (900, 820 + i * 56)], a * 0.5, 2.2)
        cx = 640
        _ln(ctx, [(cx - 220, F - 30), (cx - 220, F - 100), (cx - 150, F - 170), (cx + 110, F - 170), (cx + 190, F - 100), (cx + 230, F - 90), (cx + 230, F - 30)], a, 3.2, close=True)
        for wx in (-140, 150):
            ctx.save(); ctx.translate(cx + wx, F - 30); ctx.rotate(gt * 0.6)
            _circ(ctx, 0, 0, 34, a); _ln(ctx, [(-34, 0), (34, 0)], a, 2); _ln(ctx, [(0, -34), (0, 34)], a, 2); ctx.restore()
        M._lamp(ctx, 640, 640, a, gt)
        for i in range(5):                                                       # tools on the wall
            _ln(ctx, [(330 + i * 30, 900), (330 + i * 30, 980)], a, 2.4)
    elif name == "store":
        for r in range(3):
            y = 760 + r * 150
            _ln(ctx, [(320, y), (1020, y)], a, 3)
            for i in range(12):
                _box(ctx, 330 + i * 56, y - 60, 44, 56, a * 0.7, 2, 4)
        cx = (gt * 90) % 1400 - 200                                              # a cart rolling past
        _ln(ctx, [(cx, F - 130), (cx + 30, F - 130), (cx + 60, F - 40), (cx + 190, F - 40), (cx + 210, F - 120), (cx + 40, F - 120)], a * 1.2, 3)
        _circ(ctx, cx + 80, F - 16, 14, a * 1.2); _circ(ctx, cx + 180, F - 16, 14, a * 1.2)
    elif name == "concert":
        for i in range(4):                                                       # moving spotlights
            ang = math.sin(gt * 0.9 + i * 1.6) * 0.35
            x0 = 200 + i * 230
            ctx.save(); ctx.translate(x0, 520); ctx.rotate(ang)
            g = cairo.LinearGradient(0, 0, 0, 700)
            g.add_color_stop_rgba(0, 1, 0.85, 0.6, 0.20 * a); g.add_color_stop_rgba(1, 1, 0.85, 0.6, 0)
            ctx.move_to(-14, 0); ctx.line_to(14, 0); ctx.line_to(120, 700); ctx.line_to(-120, 700); ctx.close_path()
            ctx.set_source(g); ctx.fill(); ctx.restore()
        _ln(ctx, [(240, F - 120), (840, F - 120)], a, 3.4)
        for i in range(9):                                                       # crowd hands going up and down
            hx = 160 + i * 100; up = abs(math.sin(gt * 3 + i)) * 40
            _ln(ctx, [(hx, F + 10), (hx, F - 30 - up)], a * 0.8, 3)
        for i in range(5):
            p = (gt * 0.4 + i / 5) % 1
            M.icon(ctx, "music", 300 + i * 120 + math.sin(p * 6) * 20, 900 - p * 300, 0.5, a * 1.6 * (1 - p))
    elif name == "car":
        _ln(ctx, [(330, F - 60), (360, F - 220), (520, F - 300), (840, F - 300), (980, F - 160), (1040, F - 150), (1040, F - 60)], a, 3.4, close=True)
        _ln(ctx, [(540, F - 290), (520, F - 170), (820, F - 170), (840, F - 290)], a, 2.6)
        for wx in (450, 920):
            ctx.save(); ctx.translate(wx, F - 50); ctx.rotate(gt * 4)
            _circ(ctx, 0, 0, 52, a, 3.2); _ln(ctx, [(-52, 0), (52, 0)], a, 2); ctx.restore()
        for i in range(6):                                                       # road lines rushing past
            x = (W - (gt * 700 + i * 220) % 1320)
            _ln(ctx, [(x, F + 30), (x + 90, F + 30)], a, 3)
        for i in range(3):
            tx = (W - (gt * 160 + i * 420) % 1400) + 100
            _pine(ctx, tx, 900, 0.9, a * 0.6, gt)
    elif name == "airport":
        _ln(ctx, [(300, 1000), (W, 1000)], a, 2.6)
        for i in range(4):
            _box(ctx, 320 + i * 180, 640, 160, 340, a * 0.6, 2.2, 2)
        p = (gt * 0.18) % 1.0                                                    # a plane taking off
        px, py = 200 + p * 1100, 1000 - p * p * 520
        ctx.save(); ctx.translate(px, py); ctx.rotate(-0.35 * p)
        _ln(ctx, [(-90, 0), (70, 0), (100, -12), (70, -22), (-70, -22)], a * 1.3, 3, close=True)
        _ln(ctx, [(-10, -10), (-40, 40), (10, 40), (30, -10)], a * 1.3, 2.6)
        _ln(ctx, [(-70, -22), (-90, -60), (-60, -60), (-40, -22)], a * 1.3, 2.6)
        ctx.restore()
        M._clock(ctx, 920, 600, 44, a, gt, 2.0)
    else:
        return False
    return True


def place(ctx, name, a, gt):
    """mono.place goes through here: the look's version of the place, mirrored if the look says so,
    Grandpa's own corner in his scenes, new place names."""
    if not name or a <= 0:
        return False
    look = LOOK or {}
    if name == "_grandpa":
        name = look.get("grandpa")
        if not name:
            return False
        grandpa_set(ctx, name, a * 0.55, gt)
        return True
    fam = (look.get("places") or {}).get(name, name)
    mirror = look.get("mirror", False) and LOOK is not None
    if fam in M.PLACES_BASE and not mirror:
        return False                                         # mono draws its own version as usual
    ctx.save()
    if mirror:
        ctx.translate(W, 0); ctx.scale(-1, 1)
    if fam in M.PLACES_BASE:
        M._place_base(ctx, fam, a, gt)
    else:
        _variant_place(ctx, fam, a * 0.5, gt)
    ctx.restore()
    return True


# ---------------------------------------------------------------- thought clouds
def cloud_path(ctx, cx, cy, r, wob=0.0):
    """a puffy thought-cloud outline around (cx, cy) with radius r."""
    ctx.new_sub_path(); ctx.arc(cx, cy, r * 0.66, 0, 2 * math.pi)
    for i in range(9):
        an = i / 9 * 2 * math.pi + 0.3
        rr = r * (0.36 + 0.06 * math.sin(i * 2.7 + wob))
        ctx.new_sub_path(); ctx.arc(cx + math.cos(an) * r * 0.62, cy + math.sin(an) * r * 0.48, rr, 0, 2 * math.pi)


def cloud_glow(ctx, cx, cy, r, a, wob=0.0):
    """white rim of a cloud: only its OUTER outline (soft halo + line), drawn on top of the content inside it."""
    if a <= 0.003:
        return
    ctx.push_group()
    for lw, al in ((r * 0.06 + 16, 0.10), (r * 0.02 + 6, 0.22), (3.4, 1.0)):
        ctx.save(); cloud_path(ctx, cx, cy, r, wob); ctx.set_line_width(lw * 2)
        ctx.set_source_rgba(1, 1, 1, al); ctx.stroke(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_CLEAR); cloud_path(ctx, cx, cy, r, wob); ctx.fill(); ctx.restore()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(a)


def puffs(ctx, x0, y0, x1, y1, p, a):
    """the three little circles that lead from a head to a thought cloud."""
    for i in range(3):
        q = (i + 1) / 4
        s = M.clamp((p - i * 0.18) / 0.25)
        if s <= 0:
            continue
        x, y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
        r = (8 + i * 7) * M.back(s)
        ctx.save(); ctx.new_sub_path(); ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 0.12 * a * s); ctx.fill_preserve()
        ctx.set_line_width(3); ctx.set_source_rgba(1, 1, 1, 0.85 * a * s); ctx.stroke(); ctx.restore()


def thought(ctx, x, y, r, icon_name, a, gt, head=None, p=1.0):
    """a small thought cloud with an icon inside (Grandpa remembering, a figure dreaming)."""
    if a <= 0:
        return
    wob = gt * 0.8
    if head:
        puffs(ctx, head[0], head[1], x, y + r * 0.45, p * 1.6, a)
    s = M.back(M.clamp((p - 0.35) / 0.65)) if head else M.back(M.clamp(p))
    if s <= 0:
        return
    bob = math.sin(gt * 1.6) * 6
    rr = r * s
    ctx.save(); cloud_path(ctx, x, y + bob, rr, wob); ctx.set_source_rgba(0.06, 0.06, 0.08, 0.82 * a); ctx.fill(); ctx.restore()
    cloud_glow(ctx, x, y + bob, rr, a, wob)
    if icon_name:
        M.icon(ctx, icon_name, x, y + bob, 1.15 * s, a, M.ACCENT if icon_name in ("coin", "heart", "piggy") else M.WHITE)


# ---------------------------------------------------------------- animate what is said
WORD_ICONS = (
    (r"\b(phone\w*|screen\w*|scroll\w*|swip\w*|text(s|ed|ing)?|instagram|tiktok|notification\w*|app)\b", "phone"),
    (r"\b(coffee|latte|tea|cup\w*|mug)\b", "cup"),
    (r"\b(money|dollar\w*|cash|salary|pay|paid|paycheck|rich|wealth\w*|million\w*|fortune|\$[\d,]+)\b", "coin"),
    (r"\b(sav(e|ed|es|ing|ings)|piggy|invest\w*|interest)\b", "piggy"),
    (r"\b(stock\w*|grow\w*|compound\w*|market\w*|chart\w*|grew)\b", "chart"),
    (r"\b(home|house|houses|apartment|rent)\b", "house"),
    (r"\b(sunday\w*|monday\w*|weekend\w*|calendar\w*|week\w*|month\w*|year\w*|birthday\w*)\b", "calendar"),
    (r"\b(hour\w*|minute\w*|time|clock\w*|late|later|seconds|tomorrow|someday)\b", "clock"),
    (r"\b(work\w*|job\w*|office|boss|meeting\w*|overtime|career|email\w*|business|laptop\w*)\b", "briefcase"),
    (r"\b(love\w*|heart\w*|hug\w*|kiss\w*|mother|mom|mum|wife|husband|daughter|son|family|grandma)\b", "heart"),
    (r"\b(book\w*|read\w*|stor(y|ies)|letter\w*|wrote|write\w*|novel\w*|page\w*|school|student\w*|lecture\w*|class\w*)\b", "book"),
    (r"\b(tv|television|netflix|show\w*|series|movie\w*)\b", "tv"),
    (r"\b(game\w*|play(ed|ing)? (video )?games?|console)\b", "game"),
    (r"\b(ball|soccer|football|basketball|baseball|catch)\b", "ball"),
    (r"\b(shop\w*|buy\w*|bought|store|spend\w*|spent|purchase\w*)\b", "cart"),
    (r"\b(gift\w*|present\w*)\b", "gift"),
    (r"\b(plane\w*|fly|flew|flight\w*|trip\w*|travel\w*|abroad)\b", "plane"),
    (r"\b(dinner\w*|lunch\w*|breakfast\w*|eat\w*|ate|food|meal\w*|cook\w*)\b", "fork"),
    (r"\b(car|cars|drive\w*|drove|engine\w*|truck\w*)\b", "car"),
    (r"\b(sleep\w*|slept|bed|night\w*|tired)\b", "bed"),
    (r"\b(music|song\w*|sing\w*|sang|guitar\w*|piano|danc\w*)\b", "music"),
    (r"\b(machine\w*|factory|factories|built|build\w*|invent\w*|fix\w*|repair\w*)\b", "gear"),
    (r"\b(kite\w*|wind)\b", "kite"),
    (r"\b(garden\w*|plant\w*|tree\w*|flower\w*|seed\w*|tomato\w*)\b", "plant"),
)
THINK = re.compile(r"\b(remember\w*|dream\w*|wish\w*|imagin\w*|miss(ed|es|ing)?|memor\w*|think\w*|thought|used to|back then|once)\b")
BUSY_KEYS = ("counters", "cards", "grid", "chart", "score", "stamp", "year", "name", "route", "stack", "calc", "tally")


NEG = re.compile(r"\b(no|never|not|didn'?t|don'?t|won'?t|without|stopp?ed|quit|fail\w*|refus\w*|said no|closed|broke|bankrupt\w*|fired|rejected)\b")
DISSOLVE = re.compile(r"\b(gone|vanish\w*|disappear\w*|wasted|spent|burn\w*|lost|melt\w*|slipp?ed away)\b")
GROW = re.compile(r"\b(grew|grow\w*|doubl\w*|compound\w*|ris(e|ing)|rose|bigger|more and more|multipl\w*)\b")
CONTRAST = re.compile(r"\b(instead|but|vs|versus|or|than)\b")


def said_icons(scene, limit=2):
    """[(icon, position 0..1 in the sentence, the word)] for the concrete words of the scene's sentence."""
    txt = str(scene.get("narration") or "")
    if not txt:
        txt = " ".join(str(b.get("text", "")) for b in scene.get("bubbles", []))
    txt = txt.replace("*", "").lower()
    if not txt.strip():
        return []
    found = []
    for rx, ic in WORD_ICONS:
        m = re.search(rx, txt)
        if m and ic not in [f[0] for f in found]:
            found.append((ic, m.start() / max(1, len(txt)), m.group(0)))
    found.sort(key=lambda x: x[1])
    have = {c.get("icon") for c in scene.get("cards", []) if isinstance(c, dict)} | \
        {e.get("icon") for e in scene.get("fx", []) if isinstance(e, dict)}
    return [f for f in found if f[0] not in have][:limit]


def thought_xy(head):
    """where Grandpa's thought cloud floats (up and to the right of his head)."""
    return min(W - 190, head[0] + 330), head[1] - 260


def _gp_head(scene):
    for f in scene.get("figures", []):
        if f.get("who") == "grandpa_chair":
            k = f.get("scale", 1.25)
            return f.get("x", 380) + 10 * k, FLOOR - M.LIFT - 330 * k
    return None


def _ring(ctx, x, y, r, a, lw=2.6, col=(1, 1, 1), dash=None):
    ctx.save(); ctx.new_sub_path(); ctx.arc(x, y, r, 0, 2 * math.pi)
    if dash:
        ctx.set_dash(dash)
    for wdt, al in ((lw * 5, 0.06), (lw * 2.4, 0.14), (lw, 0.9)):
        ctx.set_line_width(wdt); ctx.set_source_rgba(col[0], col[1], col[2], al * a); ctx.stroke_preserve()
    ctx.new_path(); ctx.restore()


def badge(ctx, ic, word, x, y, p, a, gt, fx=None, fx_p=0.0, seed=0, k=1.0):
    """reference-style illustration (owner 2026-12-10 sample): a big glowing line-art object in a thin ring with
    its word in small caps; it can get crossed out, crumble into dust, or grow an arrow."""
    if a <= 0 or p <= 0:
        return
    s = M.back(p) * k
    col = M.ACCENT if ic in ("coin", "heart", "piggy") else M.WHITE
    halo = cairo.RadialGradient(x, y, 10, x, y, 150 * s)
    halo.add_color_stop_rgba(0, 1, 1, 1, 0.10 * a); halo.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.save(); ctx.set_source(halo); ctx.arc(x, y, 150 * s, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    _ring(ctx, x, y, 84 * s, a * 0.9)
    _ring(ctx, x, y, 104 * s, a * 0.35, 1.6, dash=[6, 10])
    if fx == "dust" and fx_p > 0:                           # the thing crumbles into glowing dust and drifts away
        k = M.ease(fx_p)
        ctx.save(); M.icon(ctx, ic, x, y, 1.7 * s, a * (1 - k), col); ctx.restore()
        for i in range(36):
            ang = _h(i + seed, 31) * 2 * math.pi; d = 20 + 160 * k * (0.4 + _h(i + seed, 32))
            px, py = x + math.cos(ang) * d * 0.7, y + math.sin(ang) * d * 0.5 - 140 * k * _h(i + seed, 33)
            _dot(ctx, px, py, 2.4 * (1 - k) + 0.8, col, a * (1 - k) * 0.9)
    else:
        M.icon(ctx, ic, x, y, 1.7 * s, a, col)
    if word:
        M.label(ctx, word.upper()[:12], x, y + 140 * s, 24, a * M.clamp((p - 0.5) / 0.5), M.SOFT)
    if fx == "cross" and fx_p > 0:                          # crossed out, line by line
        r = 70 * k
        for j, (x0, y0, x1, y1) in enumerate(((x - r, y - r, x + r, y + r), (x + r, y - r, x - r, y + r))):
            q = M.ease(M.clamp((fx_p - j * 0.35) / 0.4))
            if q > 0:
                ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                for wdt, al in ((16, 0.12), (6, 1.0)):
                    ctx.set_line_width(wdt); ctx.set_source_rgba(1, 0.36, 0.3, al * a)
                    ctx.move_to(x0, y0); ctx.line_to(x0 + (x1 - x0) * q, y0 + (y1 - y0) * q); ctx.stroke()
                ctx.restore()
    elif fx == "grow" and fx_p > 0:                         # a curve shoots up next to it
        q = M.ease(fx_p)
        pts = [(x + 70 + i * 12, y + 60 - (i / 10) ** 2 * 150 * q) for i in range(int(1 + 10 * q))]
        if len(pts) > 1:
            _ln(ctx, pts, a, 3.4, M.ACCENT)
            _glow_dot(ctx, pts[-1][0], pts[-1][1], 4, M.ACCENT, a)


def animate_said(ctx, scene, t, dur, gt):
    """owner 2026-12-10 "animate everything he tells" + "when Grandpa tells, illustrations like this" (sample
    video: glowing line-art objects that appear, connect, get crossed out, crumble, grow). The concrete words of
    the sentence appear the moment they are said; in Grandpa's own scenes inside a thought cloud over his head."""
    if not LOOK or scene.get("type") not in STORY_TYPES or scene.get("auto_anim") is False or scene.get("slogan"):
        return
    ics = said_icons(scene)
    if not ics:
        return
    head = _gp_head(scene)
    speak = dur * 0.82
    if head:
        if scene.get("title") or any(scene.get(k) for k in BUSY_KEYS):   # the cloud would sit on the words
            return
        ic, pos, _w = ics[0]
        t0 = 0.15 + pos * speak * 0.6
        p = M.clamp((t - t0) / 0.8)
        out = 1 - M.clamp((t - (dur - 0.35)) / 0.3)
        tx, ty = thought_xy(head)
        thought(ctx, tx, ty, 125, ic, p * out, gt, head=(head[0] + 40, head[1] - 50), p=p)
        return
    if scene.get("bubbles"):          # drama: the speech bubbles own that space
        return
    busy = any(scene.get(k) for k in BUSY_KEYS) or len(scene.get("title") or []) > 1
    if busy and any(scene.get(k) for k in ("caption", "score", "note", "calc")):
        return
    txt = str(scene.get("narration") or " ".join(b.get("text", "") for b in scene.get("bubbles", []))).replace("*", "").lower()
    figs = scene.get("figures", [])
    hx = M.fig_x(figs[0], t)[0] if figs else 540
    out = 1 - M.clamp((t - (dur - 0.3)) / 0.25)
    think = THINK.search(txt)
    if think and figs and not busy:
        ic, pos, _w = ics[0]
        p = M.clamp((t - 0.1 - pos * speak) / 0.6)
        x = min(W - 170, max(170, hx + 230 * (1 if hx < 600 else -1)))
        thought(ctx, x, 640, 110, ic, p * out, gt, head=(hx + 20, FLOOR - M.LIFT - 360), p=p)
        return
    fx = "dust" if DISSOLVE.search(txt) else ("cross" if NEG.search(txt) else ("grow" if GROW.search(txt) else None))
    if busy:          # the middle is taken (numbers, cards): the illustrations sit small under the floor line
        xs, y, kk = ([540] if len(ics) == 1 else [380, 700]), FLOOR - M.LIFT + 190, 0.62
    elif len(ics) == 1:
        xs, y, kk = [540 + (300 if hx < 540 else -300)], 640, 1.0
    else:
        xs, y, kk = [270, 810], 640, 1.0
    starts = []
    for i, (ic, pos, word) in enumerate(ics):
        t0 = 0.1 + pos * speak
        starts.append(t0)
        p = M.clamp((t - t0) / 0.45)
        if p <= 0:
            continue
        x = xs[i]; yy = y + math.sin(gt * 1.6 + i * 2) * 10
        if p < 1:                                          # a ring bursts out when it pops
            _ring(ctx, x, yy, (90 + p * 110) * kk, (1 - p) * out * 0.8, 3, M.ACCENT)
        this_fx = fx if i == len(ics) - 1 or fx == "dust" else None
        fx_p = M.clamp((t - t0 - 0.55) / 0.7) if this_fx else 0.0
        badge(ctx, ic, "" if busy else word, x, yy, p, out, gt, this_fx, fx_p, seed=i * 50, k=kk)
    if len(ics) == 2 and t > starts[1]:                    # the two things get connected (or set against each other)
        q = M.ease(M.clamp((t - starts[1]) / 0.5))
        x0, x1 = xs[0] + 110 * kk, xs[1] - 110 * kk
        cxm = (xs[0] + xs[1]) / 2
        ctx.save(); ctx.set_dash([10, 10]); ctx.set_line_width(2.4); ctx.set_source_rgba(1, 1, 1, 0.55 * out)
        ctx.move_to(x0, y); ctx.line_to(x0 + (x1 - x0) * q, y); ctx.stroke(); ctx.restore()
        if q > 0.5:
            mq = M.back(M.clamp((q - 0.5) / 0.5))
            _ring(ctx, cxm, y, 34 * mq * kk, out)
            if CONTRAST.search(txt):
                for dy in (-7, 7):
                    _ln(ctx, [(cxm - 14, y + dy), (cxm + 14, y + dy)], out, 3, (1, 1, 1))
                _ln(ctx, [(cxm + 8, y - 16), (cxm - 8, y + 16)], out, 3, (1, 1, 1))
            else:
                _glow_dot(ctx, cxm, y, 6, M.ACCENT, out)


# ---------------------------------------------------------------- transitions between scenes
def is_grandpa(scene):
    return any(f.get("who") == "grandpa_chair" for f in scene.get("figures", []))


def plan(scenes, look):
    """per scene index: None (hard cut) or dict(kind, dur, origin)."""
    out = [None] * len(scenes)
    if not look:
        return out
    trs = look.get("trans") or ["iris"]
    j = 0
    for k in range(1, len(scenes)):
        a, b = scenes[k - 1], scenes[k]
        if a.get("type") not in STORY_TYPES or b.get("type") not in STORY_TYPES or b.get("transition") is False:
            continue
        if b.get("transition"):
            out[k] = dict(kind=b["transition"], dur=0.5, origin=(540, 900)); continue
        if is_grandpa(a) and not is_grandpa(b):
            h = _gp_head(a)
            out[k] = dict(kind="cloud", dur=1.0, origin=thought_xy(h), head=(h[0] + 40, h[1] - 50))
        elif is_grandpa(b) and not is_grandpa(a):
            h = _gp_head(b)
            out[k] = dict(kind="cloud_back", dur=0.9, origin=thought_xy(h), head=(h[0] + 40, h[1] - 50))
        elif b.get("type") == "drama" and b.get("time"):
            out[k] = dict(kind=trs[j % len(trs)], dur=0.5, origin=(540, 800)); j += 1
        elif k % 2 == 0:                                   # every second cut: a designed transition, the rest stay hard and fast
            out[k] = dict(kind=trs[j % len(trs)], dur=0.42, origin=(540, 860)); j += 1
    return out


_MASK = {}


def _mask():
    if "m" not in _MASK:
        _MASK["m"] = cairo.ImageSurface(cairo.FORMAT_A8, W, H)
    m = _MASK["m"]
    c = cairo.Context(m); c.set_operator(cairo.OPERATOR_CLEAR); c.paint()
    return m, cairo.Context(m)


def _paint_masked(ctx, src, mask):
    ctx.save(); ctx.set_source_surface(src, 0, 0); ctx.mask_surface(mask, 0, 0); ctx.restore()


def apply(ctx, cur, held, tr, t, gt, copy):
    """draw the transition: `cur` holds the new scene's frame (already drawn on ctx), `held` the old scene's
    last frame. Called while t < tr['dur']."""
    kind, d = tr["kind"], tr["dur"]
    p = M.clamp(t / d); e = M.ease(p)
    ox, oy = tr.get("origin", (540, 900))
    R = math.hypot(W, H)
    if kind in ("cloud", "cloud_back"):
        # owner 2026-12-10 "thought clouds": the story opens inside Grandpa's thought cloud (a small picture of
        # the next scene in the cloud above his head) and the cloud grows until it is the whole screen; going
        # back, the story shrinks into the cloud over his head and pops.
        q = e if kind == "cloud" else 1 - e
        inner, outer = (copy, held) if kind == "cloud" else (held, copy)
        r = 120 + (R * 1.3) * (q ** 1.8)
        z = min(1.0, max(0.16 + 0.84 * (q ** 1.8), 2.7 * r / W))      # the picture always fills the cloud
        fy = 820 + (H / 2 - 820) * q
        cx, cy = ox + (W / 2 - ox) * q, oy + (H / 2 - oy) * q
        fade = 1.0 if kind == "cloud" else 1 - M.clamp((p - 0.82) / 0.18)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_SOURCE); ctx.set_source_surface(outer, 0, 0); ctx.paint(); ctx.restore()
        if kind == "cloud_back" and p > 0.82:
            return
        ctx.save(); cloud_path(ctx, cx, cy, r, gt); ctx.clip()
        ctx.set_source_rgba(0.08, 0.07, 0.10, fade); ctx.paint()
        ctx.translate(cx, cy); ctx.scale(z, z); ctx.translate(-W / 2, -fy)
        ctx.set_source_surface(inner, 0, 0); ctx.get_source().set_extend(cairo.EXTEND_PAD); ctx.paint_with_alpha(fade)
        ctx.restore()
        cloud_glow(ctx, cx, cy, r, fade * (1 - 0.7 * q), gt)
        if q < 0.5:
            gx, gy = tr.get("head", (ox - 260, oy + 220))
            puffs(ctx, gx, gy, cx - r * 0.35, cy + r * 0.45, 1.0, fade * (1 - q / 0.5))
    elif kind == "iris":
        m, mc = _mask(); mc.set_source_rgba(0, 0, 0, 1); mc.paint()
        mc.set_operator(cairo.OPERATOR_CLEAR); mc.arc(ox, oy, e * R, 0, 2 * math.pi); mc.fill()
        _paint_masked(ctx, held, m)
        ctx.save(); ctx.arc(ox, oy, e * R, 0, 2 * math.pi); ctx.set_line_width(6)
        ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1], M.ACCENT[2], 0.8 * (1 - e)); ctx.stroke(); ctx.restore()
    elif kind == "clock":                  # a clock hand sweeps the new scene in
        a0 = -math.pi / 2; a1 = a0 + e * 2 * math.pi
        m, mc = _mask(); mc.move_to(W / 2, H / 2); mc.arc(W / 2, H / 2, R, a1, a0 + 2 * math.pi); mc.close_path()
        mc.set_source_rgba(0, 0, 0, 1); mc.fill()
        _paint_masked(ctx, held, m)
        ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for lw, al in ((22, 0.12), (6, 0.9)):
            ctx.set_line_width(lw); ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1], M.ACCENT[2], al * (1 - p * 0.6))
            ctx.move_to(W / 2, H / 2); ctx.line_to(W / 2 + math.cos(a1) * R, H / 2 + math.sin(a1) * R); ctx.stroke()
        ctx.arc(W / 2, H / 2, 16, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, 0.9 * (1 - p)); ctx.fill(); ctx.restore()
    elif kind == "push":                   # whip pan: old slides out left, new comes from the right
        ctx.save(); ctx.set_operator(cairo.OPERATOR_SOURCE); ctx.set_source_rgb(0, 0, 0); ctx.paint(); ctx.restore()
        ctx.save(); ctx.set_source_surface(held, -W * e, 0); ctx.paint(); ctx.restore()
        ctx.save(); ctx.set_source_surface(copy, W * (1 - e), 0); ctx.paint(); ctx.restore()
        for i in range(6):                                 # speed streaks
            y = 300 + i * 230 + (i * 37) % 90
            ctx.set_source_rgba(1, 1, 1, 0.10 * math.sin(p * math.pi)); ctx.rectangle(0, y, W, 3); ctx.fill()
    elif kind == "zoom":                   # punch through the old scene into the new one
        ctx.save(); ctx.set_operator(cairo.OPERATOR_SOURCE); ctx.set_source_rgb(0, 0, 0); ctx.paint(); ctx.restore()
        z = 1.25 - 0.25 * e
        ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2)
        ctx.set_source_surface(copy, 0, 0); ctx.paint(); ctx.restore()
        z2 = 1 + 1.4 * e
        ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z2, z2); ctx.translate(-W / 2, -H / 2)
        ctx.set_source_surface(held, 0, 0); ctx.paint_with_alpha(1 - e); ctx.restore()
    elif kind == "blinds":
        n = 10; bh = H / n
        m, mc = _mask(); mc.set_source_rgba(0, 0, 0, 1)
        for i in range(n):
            q = M.ease(M.clamp((p - i * 0.04) / 0.6))
            mc.rectangle(0, i * bh + bh * q, W, bh * (1 - q))
        mc.fill()
        _paint_masked(ctx, held, m)
    elif kind == "ink":                    # gold-edged blots spread and join
        m, mc = _mask(); mc.set_source_rgba(0, 0, 0, 1); mc.paint(); mc.set_operator(cairo.OPERATOR_CLEAR)
        pts = [(_h(i, 11) * W, _h(i, 12) * H) for i in range(7)]
        for i, (x, y) in enumerate(pts):
            r = M.ease(M.clamp((p - i * 0.05) / 0.7)) * 900
            mc.new_sub_path(); mc.arc(x, y, r, 0, 2 * math.pi)
        mc.fill()
        _paint_masked(ctx, held, m)
        ctx.save()
        for i, (x, y) in enumerate(pts):
            r = M.ease(M.clamp((p - i * 0.05) / 0.7)) * 900
            if 0 < r < 900:
                ctx.new_sub_path(); ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.set_line_width(4); ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1], M.ACCENT[2], 0.6 * (1 - p)); ctx.stroke(); ctx.restore()
    elif kind == "sand":                   # the new scene pours down like hourglass sand
        yb = e * (H + 160) - 80
        m, mc = _mask(); mc.set_source_rgba(0, 0, 0, 1)
        mc.move_to(0, H); mc.line_to(0, yb)
        for x in range(0, W + 40, 40):
            mc.line_to(x, yb + math.sin(x / 70 + p * 9) * 40 + _h(x) * 30)
        mc.line_to(W, H); mc.close_path(); mc.fill()
        _paint_masked(ctx, held, m)
        for i in range(60):
            x = _h(i, 21) * W; y = yb + math.sin(x / 70 + p * 9) * 40 + (_h(i, 22) - 0.5) * 70
            _dot(ctx, x, y, 2 + 2 * _h(i, 23), M.ACCENT, 0.8 * (1 - p))
    elif kind == "flash":                  # light flash: old burns out to warm white, new fades in from it
        if p < 0.45:
            ctx.save(); ctx.set_source_surface(held, 0, 0); ctx.paint(); ctx.restore()
            ctx.set_source_rgba(1, 0.95, 0.85, 0.9 * (p / 0.45)); ctx.paint()
        else:
            ctx.set_source_rgba(1, 0.95, 0.85, 0.9 * (1 - (p - 0.45) / 0.55)); ctx.paint()
