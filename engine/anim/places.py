"""anim.places: more story locations (owner 2026-12-15: "where Grandpa tells it can stay the same place, but in the
stories and the comparison videos the place must always be different, always varied").

Grandpa tells his stories from the den (sets.py). The memories and the comparisons happen out here, and every place
has a time of day and a season, so the same place never looks the same twice:

  park      trees, a swing that can still be moving with nobody on it, a bench, a slide, lamp posts, the skyline
  home      a family living room today: sofa, big window, TV, family photos, toys, a Christmas tree on request
  diner     a 1960s diner: booth by the window, counter and stools, neon sign, jukebox, pie case
  hospital  a hospital room: bed (blanket over whoever lies in it), heart monitor that beeps (or goes flat), IV stand
  beach     the sea at sunset: waves, the sun's path on the water, palm, pier, loungers, a yacht on request
  station   a train platform: the train arrives / leaves / passes, the big station clock, benches, lamps

Shared options: "time": day | golden | dusk | night (each place has its own default), "season": summer | autumn |
winter (snow; outdoor places and the windows), "rain": 0..1 (outdoor). Every place registers itself in sets.SETS.
"""
import math

import cairo

from .core import clamp, lerp, mixc, rand, noise, Track
from . import fx
from .rig import rr
from .sets import Set, SETS, Street, _fill_grad, _rect, _line, soft_shadow, wall_clock

TIMES = ("day", "golden", "dusk", "night")
SEASONS = ("summer", "autumn", "winter")

# sky gradients, top -> horizon
_SKY = {
    "day": [(0.0, (0.30, 0.55, 0.90)), (0.6, (0.56, 0.76, 0.96)), (1.0, (0.84, 0.91, 0.98))],
    "golden": [(0.0, (0.26, 0.36, 0.64)), (0.5, (0.86, 0.58, 0.46)), (0.85, (1.0, 0.74, 0.46)), (1.0, (1.0, 0.86, 0.60))],
    "dusk": [(0.0, (0.07, 0.07, 0.22)), (0.45, (0.36, 0.18, 0.38)), (0.8, (0.88, 0.42, 0.32)), (1.0, (1.0, 0.64, 0.42))],
    "night": [(0.0, (0.015, 0.02, 0.06)), (0.65, (0.05, 0.07, 0.16)), (1.0, (0.11, 0.12, 0.23))],
}
# how the light of each time tints and darkens things on the ground
_AMB = {"day": ((1.0, 1.0, 1.0), 1.0), "golden": ((1.0, 0.85, 0.68), 0.92), "dusk": ((0.82, 0.66, 0.82), 0.62),
        "night": ((0.52, 0.58, 0.80), 0.40)}


def norm_time(v, default="golden"):
    v = str(v or default).lower()
    return {"evening": "dusk", "sunset": "golden", "morning": "day", "noon": "day"}.get(v, v if v in TIMES else default)


def lit(col, mode, k=1.0):
    """a colour under the light of that time of day (k = how much the outside light reaches it)"""
    tint, b = _AMB.get(mode, _AMB["day"])
    f = lerp(1.0, b, k)
    return tuple(clamp(c * lerp(1.0, tc, k) * f) for c, tc in zip(col, tint))


def sky(c, g, t, mode, x0, x1, y0, y1, seed=0.0, sun_x=None, clouds=True, sun_y=None):
    """the sky of that time of day over [x0, x1] x [y0, y1]: sun / moon, clouds, stars (sun_y: the golden sun's
    height, e.g. just over the sea)"""
    lg = cairo.LinearGradient(0, y0, 0, y1)
    for u, col in _SKY.get(mode, _SKY["day"]):
        lg.add_color_stop_rgb(u, *col)
    c.set_source(lg); c.rectangle(x0, y0, x1 - x0, y1 - y0); c.fill()
    w, h = x1 - x0, y1 - y0
    sx = x0 + w * 0.68 if sun_x is None else sun_x
    if mode == "night":
        fx.stars(c, g, t, x0, y0, x1, y0 + h * 0.75, n=int(w / 14), seed=seed + 1)
        fx.sun(c, g, sx, y0 + h * 0.20, 22, col=(0.78, 0.82, 0.98), a=0.55, rings=False)
        c.arc(sx, y0 + h * 0.20, 20, 0, 2 * math.pi); c.set_source_rgb(0.93, 0.94, 0.98); c.fill()
    elif mode == "dusk":
        fx.stars(c, g, t, x0, y0, x1, y0 + h * 0.35, n=int(w / 40), seed=seed + 1, a=0.5)
        fx.sun(c, g, sx, y1 + 10, 60, col=(1.0, 0.55, 0.35), a=0.8)
    elif mode == "golden":
        fx.sun(c, g, sx, y0 + h * 0.80 if sun_y is None else sun_y, 46, col=(1.0, 0.74, 0.40), a=1.0)
    else:
        fx.sun(c, g, sx, y0 + h * 0.16, 30, col=(1.0, 0.95, 0.80), a=0.9, rings=False)
    if clouds:
        top, bot, a = {"day": ((1, 1, 1), (0.80, 0.86, 0.94), 0.55), "golden": ((1.0, 0.88, 0.70), (0.80, 0.52, 0.48), 0.6),
                       "dusk": ((0.95, 0.60, 0.50), (0.34, 0.20, 0.36), 0.55), "night": ((0.22, 0.24, 0.36), (0.08, 0.09, 0.16), 0.6)}[mode]
        for k in range(2):
            fx.cloud_band(c, x0 - 200, x1 + 200, y0 + h * (0.30 + 0.16 * k), 70 + 40 * k, t, seed=seed + 7 + k,
                          top=top, bottom=bot, a=a * (0.55 + 0.3 * k), drift=4 + 3 * k, lumps=7 + 3 * k)


def skyline(c, g, t, mode, x0, x1, base, seed=0.0, hmax=420, col=None):
    """a far city: building silhouettes, lit windows when it gets dark"""
    col = col or lit((0.36, 0.40, 0.50), mode)
    bx, i = x0, 0
    lights = {"day": 0.0, "golden": 0.25, "dusk": 0.7, "night": 1.0}[mode]
    while bx < x1:
        bw = 50 + 90 * rand(i, seed)
        bh = hmax * (0.25 + 0.75 * rand(i, seed + 1))
        c.rectangle(bx, base - bh, bw, bh); c.set_source_rgb(*col); c.fill()
        if lights > 0:
            for wy in range(int(bh // 22)):
                for wx in range(int(bw // 16)):
                    r = rand(i * 97 + wy * 13 + wx, seed + 5)
                    if r > 0.7:
                        c.rectangle(bx + 5 + wx * 16, base - bh + 8 + wy * 22, 6, 9)
                        c.set_source_rgba(1.0, 0.84, 0.52, 0.55 * lights); c.fill()
        bx += bw + 6
        i += 1


def hospital_block(c, g, t, mode, x, base, window=1.0, kid=0.0, arms=0.0, sign=0.0, door=0.0, winter=False):
    """a hospital across the park (crew film "31 nights", 2026-12-21): a plain dark block, every window black but ONE on
    the top floor. window / kid / arms / sign: 0..1 = the light in that window, a small child standing in it, her arms
    going up, the red cross on the roof; door 0..1 = the lit entrance (x, on the ground): somebody came out. The window's centre is (x, base - 560): point the camera there."""
    wall, edge = lit((0.42, 0.44, 0.52), mode), lit((0.56, 0.59, 0.68), mode)
    top, hw = base - 660, 300
    _rect(c, x - hw, top, 2 * hw, 660, wall)
    _rect(c, x + hw - 46, top, 46, 660, tuple(v * 0.72 for v in wall))
    _rect(c, x - hw - 10, top - 14, 2 * hw + 20, 18, (0.86, 0.89, 0.97) if winter else edge)
    for fl in range(5):
        fy = base - 560 + fl * 124
        _rect(c, x - hw, fy + 68, 2 * hw, 5, edge)
        for k in range(-2, 3):
            if fl == 0 and k == 0:
                continue
            _rect(c, x + k * 112 - 34, fy - 48, 68, 96, tuple(v * 0.42 for v in wall))
            _rect(c, x + k * 112 - 34, fy - 48, 68, 3, edge)
            c.move_to(x + k * 112 - 34, fy + 20); c.line_to(x + k * 112 + 8, fy - 48); c.line_to(x + k * 112 + 24, fy - 48)
            c.line_to(x + k * 112 - 34, fy + 46); c.close_path(); c.set_source_rgba(0.6, 0.7, 0.95, 0.08); c.fill()
    wx, wy = x, base - 560
    fl_ = 1.0 - 0.04 * abs(math.sin(t * 2.3))
    a = clamp(window) * fl_
    off = tuple(v * 0.42 for v in wall)
    warm = (1.0, 0.80, 0.46)
    _rect(c, wx - 46, wy - 58, 92, 116, edge)
    c.save(); c.rectangle(wx - 39, wy - 51, 78, 102); c.clip()
    _fill_grad(c, 0, wy - 51, 0, wy + 51, [(0, *mixc(off, (0.96, 0.74, 0.40), a), 1.0), (1, *mixc(off, (0.88, 0.50, 0.20), a), 1.0)])
    c.rectangle(wx - 39, wy - 51, 78, 102); c.fill()
    k = clamp(kid)
    if k > 0:
        up, bob = clamp(arms), 1.6 * math.sin(t * 5.0) * clamp(arms)
        ky = wy + 4 - 3 * up + bob
        ink = mixc(warm, (0.10, 0.06, 0.07), 0.96)
        c.push_group()
        c.set_source_rgb(*ink); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.arc(wx, ky - 4, 13.5, 0, 2 * math.pi); c.fill()                       # head, two pigtails, the gown
        for sd in (-1, 1):                                                       # two short pigtails
            c.set_line_width(4.6); c.move_to(wx + sd * 12, ky); c.line_to(wx + sd * 18.5, ky + 9); c.stroke()
        c.move_to(wx - 7, ky + 10); c.line_to(wx + 7, ky + 10); c.line_to(wx + 16, wy + 60); c.line_to(wx - 16, wy + 60)
        c.close_path(); c.fill()
        c.set_line_width(6.0)
        for sd in (-1, 1):                                                       # both hands up: the catch
            sx, sy = wx + sd * 6, ky + 15
            ex, ey = lerp(sx + sd * 12, sx + sd * 21, up), lerp(sy + 14, sy - 4, up)
            hx, hy = lerp(ex - sd * 2, ex - sd * 6, up), lerp(ey + 14, ey - 27, up)
            c.move_to(sx, sy); c.line_to(ex, ey); c.line_to(hx, hy); c.stroke()
        # her red knitted hat, the one colour in the window: the viewer knows her again in the next shots
        c.arc(wx, ky - 7, 14.8, math.pi, 2 * math.pi); c.close_path(); c.set_source_rgb(0.62, 0.07, 0.07); c.fill()
        rr(c, wx - 16.5, ky - 10.5, 33, 6.5, 3); c.set_source_rgb(0.93, 0.86, 0.76); c.fill()
        c.arc(wx, ky - 24, 5.0, 0, 2 * math.pi); c.fill()
        c.pop_group_to_source(); c.paint_with_alpha(k)
    c.restore()
    _rect(c, wx - 54, wy + 51, 108, 9, (0.90, 0.93, 1.0) if winter else edge)
    if a > 0:
        for tgt, rad, al in ((c, 230, 0.22), (g, 105, 0.16)):
            pat = cairo.RadialGradient(wx, wy, 10, wx, wy, rad)
            pat.add_color_stop_rgba(0, *warm, al * a); pat.add_color_stop_rgba(1, *warm, 0)
            tgt.set_source(pat); tgt.arc(wx, wy, rad, 0, 2 * math.pi); tgt.fill()
    d = clamp(door)
    if d > 0:                                                                    # the lit entrance, its light on the snow
        _rect(c, x - 76, base - 196, 152, 196, edge, d)
        _rect(c, x - 64, base - 184, 128, 184, mixc(off, (0.98, 0.76, 0.42), d), d)
        _rect(c, x - 3, base - 184, 6, 184, edge, d)
        _rect(c, x - 96, base - 210, 192, 16, (0.90, 0.93, 1.0) if winter else edge, d)
        pat = cairo.RadialGradient(x, base - 90, 20, x, base - 90, 300)
        pat.add_color_stop_rgba(0, *warm, 0.30 * d); pat.add_color_stop_rgba(1, *warm, 0)
        c.set_source(pat); c.arc(x, base - 90, 300, 0, 2 * math.pi); c.fill()
    s = clamp(sign)
    cy = top - 62
    for w_, h_ in ((84, 28), (28, 84)):
        _rect(c, x - w_ / 2, cy - h_ / 2, w_, h_, mixc(tuple(v * 0.8 for v in wall), (1.0, 0.20, 0.18), s))
        if s > 0:
            g.set_source_rgba(1.0, 0.16, 0.14, 0.55 * s); g.rectangle(x - w_ / 2, cy - h_ / 2, w_, h_); g.fill()


def tree(c, x, ground, h, season, mode, seed=0.0, t=0.0):
    """a park tree: trunk + lumpy crown in the colours of the season (winter: bare branches with snow)"""
    trunk = lit((0.26, 0.18, 0.12), mode)
    sway = 3 * math.sin(t * 0.8 + seed)
    c.move_to(x - 16, ground); c.line_to(x - 9, ground - h * 0.55); c.line_to(x + 9, ground - h * 0.55); c.line_to(x + 16, ground)
    c.close_path(); c.set_source_rgb(*trunk); c.fill()
    top = ground - h
    if season == "winter":
        def branch(px, py, ang, ln, d):
            if d == 0 or ln < 12:
                return
            ex, ey = px + math.cos(ang) * ln, py - math.sin(ang) * ln
            _line(c, [(px, py), (ex + sway * 0.3, ey)], trunk, max(1.5, d * 2.2))
            if d <= 2:
                _line(c, [(ex - 4, ey - 2), (ex + 6, ey - 2)], (0.93, 0.95, 1.0), 3, 0.9)
            for k in (-1, 1):
                branch(ex, ey, ang + k * (0.45 + 0.25 * rand(int(ln) + d * 7 + k, seed)), ln * 0.7, d - 1)
        branch(x, ground - h * 0.55, math.pi / 2, h * 0.32, 5)
        return
    pal = {"summer": [(0.20, 0.42, 0.20), (0.28, 0.54, 0.24), (0.36, 0.62, 0.28)],
           "autumn": [(0.70, 0.26, 0.10), (0.88, 0.48, 0.14), (0.96, 0.70, 0.24)]}[season if season in ("summer", "autumn") else "summer"]
    for k in range(9):
        ang = k / 9.0 * 2 * math.pi
        rx = h * 0.20 * math.cos(ang) * (0.8 + 0.4 * rand(k, seed))
        ry = h * 0.15 * math.sin(ang) * (0.8 + 0.4 * rand(k, seed + 1))
        r = h * (0.16 + 0.08 * rand(k, seed + 2))
        col = lit(pal[k % 3], mode)
        c.arc(x + rx + sway, top + h * 0.22 + ry, r, 0, 2 * math.pi); c.set_source_rgb(*col); c.fill()
    hi = lit(pal[2], mode)
    c.arc(x - h * 0.06 + sway, top + h * 0.14, h * 0.11, 0, 2 * math.pi); c.set_source_rgba(*hi, 0.8); c.fill()


def lamp_post(c, g, x, ground, mode, h=560, seed=0.0, t=0.0):
    """an old iron street lamp; it is on from dusk"""
    iron = lit((0.12, 0.12, 0.14), mode, 0.5)
    _rect(c, x - 6, ground - h, 12, h, iron)
    c.move_to(x - 22, ground); c.line_to(x - 12, ground - 40); c.line_to(x + 12, ground - 40); c.line_to(x + 22, ground)
    c.close_path(); c.set_source_rgb(*iron); c.fill()
    c.move_to(x - 26, ground - h); c.line_to(x - 16, ground - h - 52); c.line_to(x + 16, ground - h - 52); c.line_to(x + 26, ground - h)
    c.close_path()
    on = mode in ("dusk", "night")
    c.set_source_rgb(*((1.0, 0.86, 0.55) if on else lit((0.75, 0.78, 0.80), mode))); c.fill()
    _rect(c, x - 30, ground - h - 58, 60, 8, iron)
    if on:
        fl = 0.92 + 0.08 * noise(t * 3, seed)
        fx.glow_dot(g, x, ground - h - 26, 120, (1.0, 0.80, 0.48), 0.8 * fl)
        fx.light_cone(c, g, x, ground - h, 50, 520, h, col=(1.0, 0.82, 0.52), a=0.10 * fl, bloom=0.3)
        fx.light_pool(c, x, ground + 6, 230, 22, col=(1.0, 0.82, 0.52), a=0.28 * fl)


def bench(c, x, ground, mode, f=1, w=300):
    """a park bench seen from the side-front: slats, iron legs; x = centre"""
    wood, iron = lit((0.46, 0.30, 0.16), mode), lit((0.10, 0.10, 0.11), mode, 0.5)
    for k in range(3):
        _rect(c, x - w / 2, ground - 128 - k * 12, w, 9, wood)
    for k in range(3):
        _rect(c, x - w / 2, ground - 230 - k * 26, w, 16, wood)
    for lx in (x - w / 2 + 16, x + w / 2 - 28):
        _rect(c, lx, ground - 240, 12, 240, iron)
    _rect(c, x - w / 2 + 10, ground - 128, w - 20, 6, iron)


def snowfall(c, t, k=1.0, seed=0.0, n=140, cam_x=0.0):
    """screen-space snow: big soft flakes near, small ones far, drifting"""
    if k <= 0:
        return
    from .core import W, H
    for i in range(int(n * k)):
        d = 0.4 + 0.6 * rand(i, seed)
        sp = 40 + 90 * d
        x = (rand(i, seed + 1) * (W + 200) + 30 * math.sin(t * 0.7 + i) - cam_x * d * 0.2) % (W + 200) - 100
        y = (rand(i, seed + 2) * (H + 100) + t * sp) % (H + 100) - 50
        r = 1.5 + 4.5 * d ** 2
        c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.35 + 0.5 * d); c.fill()


def falling_leaves(c, t, x0, x1, y0, ground, n=26, seed=0.0, mode="golden"):
    cols = [(0.86, 0.40, 0.12), (0.95, 0.66, 0.18), (0.70, 0.22, 0.10)]
    for i in range(n):
        per = 5.0 + 4.0 * rand(i, seed)
        u = ((t + per * rand(i, seed + 1)) % per) / per
        x = x0 + (x1 - x0) * rand(i, seed + 2) + 60 * math.sin(u * 7 + i) - 120 * u
        y = lerp(y0, ground, u)
        ang = u * 9 + i
        c.save(); c.translate(x, y); c.rotate(ang); c.scale(1, 0.5)
        c.arc(0, 0, 7, 0, 2 * math.pi); c.set_source_rgb(*lit(cols[i % 3], mode)); c.fill(); c.restore()


def ground_fill(c, mode, season, y, x0=-3000, x1=6000, kind="grass"):
    if kind == "grass":
        top, bot = ((0.88, 0.92, 0.98), (0.70, 0.76, 0.86)) if season == "winter" else \
                   (((0.56, 0.50, 0.20), (0.30, 0.28, 0.12)) if season == "autumn" else ((0.34, 0.56, 0.24), (0.16, 0.32, 0.12)))
    elif kind == "sand":
        top, bot = (0.94, 0.82, 0.62), (0.78, 0.62, 0.42)
    else:                                            # concrete
        top, bot = (0.58, 0.58, 0.60), (0.36, 0.36, 0.38)
    lg = cairo.LinearGradient(0, y, 0, y + 600)
    lg.add_color_stop_rgb(0, *lit(top, mode)); lg.add_color_stop_rgb(1, *lit(bot, mode))
    c.set_source(lg); c.rectangle(x0, y, x1 - x0, 1600); c.fill()


class Outdoor(Set):
    grade = "none"
    floor = 1400.0
    DEF_TIME = "golden"
    DEF_SEASON = "summer"

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.mode = norm_time(self.opt("time"), self.DEF_TIME)
        s = str(self.opt("season", self.DEF_SEASON)).lower()
        self.season = {"snow": "winter", "fall": "autumn", "spring": "summer"}.get(s, s if s in SEASONS else self.DEF_SEASON)
        self.rain = float(self.opt("rain", 0.0))

    def weather(self, F):
        t = F.t
        with F.screen() as (c, g):
            if self.season == "winter":
                snowfall(c, t, float(self.opt("snow", 1.0)), seed=self.seed + 3, cam_x=F.cam.at(t)[0] if hasattr(F.cam, "at") else 0)
            if self.rain > 0:
                fx.rain(c, t, self.rain)

    def ambience(self, dur):
        out = []
        if self.rain > 0:
            out.append(("rain", 0.30 * min(1.0, self.rain)))
        if self.season == "winter" or self.mode == "night":
            out.append(("wind", 0.08))
        return out


# ------------------------------------------------------------------ park
class Park(Outdoor):
    """a city park: trees, a swing set (the swing can keep moving with nobody on it: "swing": 0..1 or a track),
    a bench (seats "bench", "bench2"), a slide, lamp posts and the skyline far away. Default time golden, autumn."""
    name = "park"
    DEF_TIME = "golden"
    DEF_SEASON = "autumn"
    BENCH_X = 380.0
    SWING_X = 1060.0

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.swing = Track.of(self.opt("swing", 0.0))
        ho = self.opt("hospital")
        self.hosp = None if not ho else {k: Track.of(v) for k, v in dict(HOSPITAL, **(ho if isinstance(ho, dict) else {})).items()}

    def seats(self):
        return {"bench": {"seat": [self.BENCH_X - 60, 1278], "f": 1}, "bench2": {"seat": [self.BENCH_X + 70, 1278], "f": 1},
                "swing": {"seat": [self.SWING_X + 28, 1262], "f": 1}}

    def swing_angle(self, t):
        return math.radians(26) * float(self.swing(t)) * math.sin(2 * math.pi * t / 2.7)

    def back(self, F):
        t, m, s = F.t, self.mode, self.season
        with F.layer(0.25) as (c, g):
            sky(c, g, t, m, -2600, 4200, -900, 1200, seed=self.seed + 1)
        with F.layer(0.45) as (c, g):
            skyline(c, g, t, m, -1600, 3600, 1200, seed=4.0, hmax=520, col=lit((0.52, 0.56, 0.66), m) if m == "day" else None)
            _fill_grad(c, 0, 900, 0, 1220, [(0, *lit((1.0, 0.9, 0.8), m), 0.0), (1, *lit((1.0, 0.9, 0.8), m), 0.25)])
            c.rectangle(-1600, 900, 5200, 320); c.fill()
        with F.layer(0.7) as (c, g):
            # far tree line + hills
            c.move_to(-2000, 1400)
            for i in range(-20, 42):
                c.line_to(i * 90, 1190 - 60 * math.sin(i * 0.5) - 40 * rand(i, 5))
            c.line_to(4000, 1400); c.close_path(); c.set_source_rgb(*lit((0.18, 0.30, 0.16) if s != "winter" else (0.80, 0.84, 0.92), m)); c.fill()
            for i, tx in enumerate((-700, -150, 560, 1650, 2250, 2900)):
                tree(c, tx, 1300, 520 + 120 * rand(i, 3), s, m, seed=i + 10, t=t)
        with F.layer(1.0) as (c, g):
            if self.hosp:
                h = {k: float(v(t)) for k, v in self.hosp.items()}
                hospital_block(c, g, t, m, h.pop("x"), 1400, winter=s == "winter", **h)
            ground_fill(c, m, s, 1400)
            # the path
            c.move_to(-3000, 1460); c.line_to(6000, 1460); c.line_to(6000, 1560); c.line_to(-3000, 1560); c.close_path()
            c.set_source_rgb(*lit((0.70, 0.64, 0.56) if s != "winter" else (0.86, 0.88, 0.94), m)); c.fill()
            lamp_post(c, g, 80, 1400, m, seed=1, t=t)
            lamp_post(c, g, 1420, 1400, m, seed=2, t=t)
            # slide
            sx = 1760
            steel, red = lit((0.62, 0.64, 0.68), m), lit((0.80, 0.20, 0.16), m)
            _rect(c, sx - 150, 1400 - 330, 10, 330, steel); _rect(c, sx - 100, 1400 - 330, 10, 330, steel)
            for k in range(6):
                _rect(c, sx - 150, 1400 - 50 - k * 50, 60, 6, steel)
            _rect(c, sx - 160, 1400 - 340, 80, 14, red)
            c.move_to(sx - 80, 1400 - 336); c.curve_to(sx + 20, 1400 - 300, sx + 80, 1400 - 60, sx + 190, 1400 - 20)
            c.line_to(sx + 190, 1400 - 4); c.curve_to(sx + 70, 1400 - 40, sx + 10, 1400 - 284, sx - 80, 1400 - 318); c.close_path()
            c.set_source_rgb(*red); c.fill()
            # swing set seen from the side: the far A-frame (darker, up and right), the top beam going into the
            # picture, the swing on two chains (one behind the other), then the near A-frame in front of it
            x, top = self.SWING_X, 1400 - 480
            frame = lit((0.22, 0.32, 0.50), m)
            far = tuple(v * 0.68 for v in frame)
            ox, oy = 56, -34
            for dx in (-240, 240):
                _line(c, [(x + dx + ox, 1400 + oy), (x + ox, top + oy)], far, 10)
            _line(c, [(x + ox - 150, 1400 + oy - 150), (x + ox + 150, 1400 + oy - 150)], far, 7)
            c.move_to(x - 16, top - 10); c.line_to(x + ox - 12, top + oy - 10); c.line_to(x + ox + 12, top + oy + 10)
            c.line_to(x + 16, top + 12); c.close_path(); c.set_source_rgb(*mixc(frame, (1, 1, 1), 0.12)); c.fill()
            a = self.swing_angle(t)
            L = 340
            chain = lit((0.62, 0.63, 0.66), m)
            for k, (px, py) in enumerate(((x + ox * 0.70, top + oy * 0.70), (x + ox * 0.30, top + oy * 0.30))):
                ex, ey = px + math.sin(a) * L, py + math.cos(a) * L
                _line(c, [(px, py), (ex, ey)], chain if k else tuple(v * 0.75 for v in chain), 3)
            sx_, sy_ = x + ox * 0.5 + math.sin(a) * (L + 4), top + oy * 0.5 + math.cos(a) * (L + 4)
            c.save(); c.translate(sx_, sy_); c.rotate(-a)
            rr(c, -46, -6, 92, 16, 5); c.set_source_rgb(*lit((0.32, 0.20, 0.12), m)); c.fill()
            rr(c, -46, -6, 92, 5, 3); c.set_source_rgba(1, 1, 1, 0.12); c.fill(); c.restore()
            soft_shadow(c, sx_, 1404, 70, 9, 0.28)
            for dx in (-240, 240):
                _line(c, [(x + dx, 1400), (x, top)], frame, 13)
            _line(c, [(x - 150, 1400 - 150), (x + 150, 1400 - 150)], frame, 8)
            c.arc(x, top, 12, 0, 2 * math.pi); c.set_source_rgb(*mixc(frame, (1, 1, 1), 0.2)); c.fill()
            bench(c, self.BENCH_X, 1400, m)
            if s == "autumn":
                for i in range(14):                                     # leaves on the grass
                    lx = -400 + 200 * i + 80 * rand(i, 2)
                    c.save(); c.translate(lx, 1410 + 40 * rand(i, 3)); c.scale(1, 0.4)
                    c.arc(0, 0, 9, 0, 2 * math.pi); c.set_source_rgb(*lit((0.86, 0.45, 0.14), m)); c.fill(); c.restore()

    def light(self, F):
        t, m = F.t, self.mode
        with F.layer(1.0) as (c, g):
            if self.season == "autumn":
                falling_leaves(c, t, -200, 2200, 600, 1400, n=22, seed=self.seed + 4, mode=m)
            if m == "golden":
                fx.room_light(c, 1500, 900, 1400, (1.0, 0.70, 0.40), 0.10)
            elif m == "night":
                fx.room_light(c, 700, 1300, 1600, (0.30, 0.40, 0.80), 0.06)
        self.weather(F)

    def ambience(self, dur):
        out = super().ambience(dur)
        if self.mode in ("day", "golden") and self.season != "winter" and self.rain <= 0:
            out.append(("birds", 0.30))
        elif self.mode in ("dusk", "night") and self.season == "summer":
            out.append(("crickets", 0.30))
        return out


# ------------------------------------------------------------------ home
class Home(Set):
    """a family living room today: big window (time of day + season outside), sofa facing the TV (seats "sofa",
    "sofa2"), family photos, a floor lamp, toys on the rug (kid spot on the floor [980, 1382]). Options: "time" day |
    golden | dusk | night (default dusk = evening), "season", "christmas": true (tree, lights, gifts), "tv": true,
    "toys": true."""
    name = "home"
    grade = "warm"
    floor = 1400.0
    TV_X = 1640.0

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.mode = norm_time(self.opt("time"), "dusk")
        s = str(self.opt("season", "winter" if self.opt("christmas") else "summer")).lower()
        self.season = {"snow": "winter", "fall": "autumn"}.get(s, s if s in SEASONS else "summer")

    def seats(self):
        return {"sofa": {"seat": [400, 1262], "f": 1}, "sofa2": {"seat": [600, 1262], "f": 1}}

    def ambience(self, dur):
        return [("tv", 0.06)] if self.opt("tv", True) else []

    def back(self, F):
        t, m = F.t, self.mode
        day = m in ("day", "golden")
        with F.layer(0.6) as (c, g):
            c.save(); rr(c, 700, 470, 560, 680, 8); c.clip()
            g.save(); rr(g, 700, 470, 560, 680, 8); g.clip()          # the sun's glow stays in the window
            sky(c, g, t, m, 600, 1400, 300, 1150, seed=self.seed + 2, sun_x=1100)
            # the street outside: houses + a tree
            for i, hx in enumerate((640, 900, 1160)):
                hc = lit((0.70, 0.62, 0.55) if i % 2 else (0.60, 0.66, 0.72), m)
                _rect(c, hx, 960, 200, 190, hc)
                c.move_to(hx - 14, 964); c.line_to(hx + 100, 890); c.line_to(hx + 214, 964); c.close_path()
                c.set_source_rgb(*lit((0.40, 0.24, 0.20), m)); c.fill()
                if self.season == "winter":
                    c.move_to(hx - 14, 962); c.line_to(hx + 100, 888); c.line_to(hx + 214, 962); c.line_to(hx + 200, 966)
                    c.line_to(hx + 100, 900); c.line_to(hx, 966); c.close_path(); c.set_source_rgb(0.95, 0.96, 1.0); c.fill()
                for wx in (hx + 30, hx + 130):
                    on = not day
                    _rect(c, wx, 1010, 40, 46, (1.0, 0.82, 0.50) if on else lit((0.55, 0.70, 0.85), m))
            tree(c, 1180, 1150, 330, self.season, m, seed=4, t=t)
            if self.season == "winter":
                _rect(c, 600, 1130, 800, 30, (0.92, 0.94, 1.0))
                snowfall(c, t, 0.6, seed=9, n=40)
            c.restore(); g.restore()
        with F.layer(0.9) as (c, g):
            # a cool modern grey-blue room (the den is warm wood: the two must never look alike)
            wall = {"day": (0.80, 0.82, 0.83), "golden": (0.84, 0.76, 0.68), "dusk": (0.42, 0.45, 0.52),
                    "night": (0.15, 0.17, 0.23)}[m]
            _fill_grad(c, 0, -200, 0, 1400, [(0, *[v * 0.82 for v in wall]), (1, *wall)])
            c.rectangle(-1800, -700, 5600, 2120); rr(c, 700, 470, 560, 680, 8)
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
            for i in range(-30, 70):                                   # fine wallpaper stripes
                if not 690 < i * 46 < 1270:
                    _rect(c, i * 46, -700, 2, 1700, (1, 1, 1), 0.05)
            panel = mixc(wall, (1, 1, 1), 0.10)                        # wainscot, chair rail, baseboard
            _rect(c, -1800, 1170, 5600, 230, panel)
            for i in range(-12, 26):
                rr(c, i * 180 + 20, 1196, 140, 170, 4); c.set_source_rgba(0, 0, 0, 0.08); c.set_line_width(3); c.stroke()
            _rect(c, -1800, 1160, 5600, 14, mixc(wall, (1, 1, 1), 0.3))
            _rect(c, -1800, 1376, 5600, 24, mixc(wall, (1, 1, 1), 0.35))
            _rect(c, -1800, 110, 5600, 30, mixc(wall, (1, 1, 1), 0.25))
            # window frame + curtains
            frame = (0.92, 0.90, 0.86) if day else (0.45, 0.42, 0.40)
            c.set_source_rgb(*frame); rr(c, 686, 456, 588, 708, 10); rr(c, 700, 470, 560, 680, 8)
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
            _rect(c, 975, 470, 10, 680, frame); _rect(c, 700, 800, 560, 10, frame)
            for cx_, sd in ((640, 1), (1320, -1)):
                c.move_to(cx_ - 50, 430); c.line_to(cx_ + 50, 430)
                c.curve_to(cx_ + 40 + 20 * sd, 800, cx_ + 60, 1100, cx_ + 54, 1300); c.line_to(cx_ - 54, 1300)
                c.curve_to(cx_ - 60, 1100, cx_ - 40, 800, cx_ - 50, 430); c.close_path()
                c.set_source_rgb(*mixc(wall, (0.55, 0.30, 0.25), 0.55)); c.fill()
            # family photos
            for i, (px, py, pw, ph) in enumerate(((140, 640, 150, 190), (320, 600, 120, 150), (330, 780, 120, 100), (470, 660, 110, 140))):
                _rect(c, px - 8, py - 8, pw + 16, ph + 16, (0.25, 0.18, 0.12))
                _rect(c, px, py, pw, ph, mixc((0.85, 0.78, 0.62), wall, 0.3))
                hx = px + pw * 0.5
                for k in range(1 + i % 3):                    # little people in the photos
                    ox = hx + (k - (i % 3) / 2.0) * pw * 0.28
                    c.arc(ox, py + ph * 0.42, pw * 0.08, 0, 2 * math.pi); c.set_source_rgba(0.35, 0.28, 0.22, 0.8); c.fill()
                    _rect(c, ox - pw * 0.09, py + ph * 0.52, pw * 0.18, ph * 0.40, (0.35, 0.28, 0.22), 0.8)
            # shelf with plants and books
            _rect(c, 1360, 760, 220, 14, (0.40, 0.28, 0.18))
            for i in range(6):
                _rect(c, 1370 + i * 22, 680 + 20 * rand(i, 1), 18, 80 - 20 * rand(i, 1), mixc((0.6, 0.2, 0.2), (0.2, 0.3, 0.6), rand(i, 2)))
            c.arc(1540, 730, 26, 0, 2 * math.pi); c.set_source_rgb(0.30, 0.50, 0.26); c.fill()
            _rect(c, 1522, 740, 36, 22, (0.70, 0.40, 0.26))
            wall_clock(c, 1460, 420, t * 30 + 18 * 3600, r=34)
        with F.layer(1.0) as (c, g):
            floor = {"day": (0.76, 0.62, 0.44), "golden": (0.70, 0.52, 0.34), "dusk": (0.44, 0.36, 0.28),
                     "night": (0.19, 0.16, 0.15)}[m]
            _fill_grad(c, 0, 1400, 0, 2000, [(0, *floor), (1, *[v * 0.45 for v in floor])])
            c.rectangle(-1800, 1400, 5600, 1400); c.fill()
            for i in range(-16, 34):
                _line(c, [(i * 120, 1400), (i * 120 - 500, 2400)], (0, 0, 0), 2, 0.12)
            # rug
            c.save(); c.translate(1000, 1470); c.scale(1, 0.15)
            c.arc(0, 0, 520, 0, 2 * math.pi); c.set_source_rgb(*mixc(floor, (0.25, 0.35, 0.50), 0.6)); c.fill()
            c.arc(0, 0, 470, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.15); c.set_line_width(8); c.stroke(); c.restore()
            # floor lamp
            lamp_on = m in ("dusk", "night") or bool(self.opt("lamp", False))
            _line(c, [(110, 1400), (110, 800)], (0.20, 0.20, 0.22), 6)
            c.move_to(60, 860); c.line_to(80, 790); c.line_to(140, 790); c.line_to(160, 860); c.close_path()
            c.set_source_rgb(*((1.0, 0.90, 0.70) if lamp_on else (0.85, 0.82, 0.76))); c.fill()
            if lamp_on:
                fx.glow_dot(g, 110, 830, 130, (1.0, 0.78, 0.45), 0.7)
                fx.light_cone(c, g, 110, 860, 100, 600, 540, col=(1.0, 0.80, 0.50), a=0.12, bloom=0.4)
            # sofa (faces right, towards the TV): back on the left
            sc = (0.70, 0.36, 0.24) if not self.opt("sofa_col") else tuple(self.opt("sofa_col"))
            sc = lit(sc, m, 0.4) if m != "night" else tuple(v * 0.6 for v in sc)
            dark = tuple(v * 0.7 for v in sc)
            soft_shadow(c, 500, 1405, 340, 26, 0.5)
            rr(c, 200, 1000, 90, 340, 30); c.set_source_rgb(*dark); c.fill()             # back
            rr(c, 240, 1210, 560, 90, 26); c.set_source_rgb(*sc); c.fill()                # seat
            rr(c, 220, 1290, 600, 80, 20); c.set_source_rgb(*dark); c.fill()              # base
            rr(c, 760, 1150, 80, 210, 30); c.set_source_rgb(*sc); c.fill()                # arm
            for lx in (250, 790):
                _rect(c, lx, 1366, 14, 34, (0.10, 0.08, 0.06))
            # TV on a low console
            tv = self.opt("tv", True)
            _rect(c, self.TV_X - 170, 1250, 340, 150, (0.30, 0.22, 0.16))
            _rect(c, self.TV_X - 12, 1210, 24, 40, (0.08, 0.08, 0.09))
            rr(c, self.TV_X - 200, 980, 400, 236, 8); c.set_source_rgb(0.04, 0.04, 0.05); c.fill()
            if tv:
                k = 0.7 + 0.3 * (0.5 + 0.5 * noise(t * 5, 3.0))
                col = mixc((0.45, 0.65, 1.0), (0.95, 0.85, 0.75), 0.5 + 0.5 * noise(t * 1.5, 4.0))
                x0, y0 = self.TV_X - 188, 992
                c.save(); rr(c, x0, y0, 376, 212, 4); c.clip()
                sc_i = int(t / 1.6)                                        # the show cuts every 1.6 s
                bg = ((0.30, 0.50, 0.85), (0.85, 0.55, 0.30), (0.25, 0.60, 0.45), (0.70, 0.30, 0.45))[sc_i % 4]
                _fill_grad(c, 0, y0, 0, y0 + 212, [(0, *[v * k for v in bg]), (1, *[v * k * 0.5 for v in bg])])
                c.rectangle(x0, y0, 376, 212); c.fill()
                for j in range(2):                                         # two people talking on the show
                    hx = x0 + 120 + j * 140 + 10 * math.sin(t * 0.8 + j + sc_i)
                    c.arc(hx, y0 + 100, 24, 0, 2 * math.pi); c.set_source_rgba(0.05, 0.05, 0.08, 0.75); c.fill()
                    rr(c, hx - 40, y0 + 130, 80, 90, 30); c.set_source_rgba(0.05, 0.05, 0.08, 0.75); c.fill()
                _fill_grad(c, x0, 0, x0 + 376, 0, [(0, 1, 1, 1, 0.0), (0.5, 1, 1, 1, 0.10), (1, 1, 1, 1, 0.0)])
                c.rectangle(x0, y0, 376, 212); c.fill()
                c.restore()
                fx.glow_dot(g, self.TV_X, 1100, 220, bg, 0.35 * k)
            # toys on the rug
            if self.opt("toys", True):
                for i, (bx, col) in enumerate(((930, (0.85, 0.25, 0.20)), (962, (0.25, 0.45, 0.85)), (946, (0.95, 0.78, 0.20)))):
                    _rect(c, bx, 1440 - (i == 2) * 32, 30, 30, col)
                c.arc(1130, 1452, 24, 0, 2 * math.pi); c.set_source_rgb(0.90, 0.30, 0.25); c.fill()
                _line(c, [(1112, 1442), (1148, 1462)], (1, 1, 1), 4, 0.8)
            if self.opt("christmas"):
                self._tree(c, g, t, 1330, 1400)

    def _tree(self, c, g, t, x, floor):
        """the Christmas tree: layered branches, twinkling lights, a gold star, gifts"""
        _rect(c, x - 14, floor - 70, 28, 70, (0.30, 0.18, 0.10))
        for k in range(5):
            w, y = 220 - k * 38, floor - 60 - k * 95
            c.move_to(x - w, y); c.line_to(x, y - 150); c.line_to(x + w, y); c.close_path()
            c.set_source_rgb(0.08 + 0.02 * k, 0.30 + 0.03 * k, 0.16); c.fill()
        for i in range(34):
            u = rand(i, 3)
            y = floor - 80 - u * 480
            w = (220 - (floor - 60 - y) / 95 * 38) * 0.85
            lx = x + (rand(i, 4) * 2 - 1) * max(10, w * (1 - ((floor - 60 - y) % 95) / 150))
            tw = 0.5 + 0.5 * math.sin(t * (2 + 3 * rand(i, 5)) + i)
            col = ((1.0, 0.85, 0.4), (1.0, 0.3, 0.25), (0.4, 0.7, 1.0), (0.5, 1.0, 0.5))[i % 4]
            c.arc(lx, y, 5, 0, 2 * math.pi); c.set_source_rgba(*col, 0.5 + 0.5 * tw); c.fill()
            fx.glow_dot(g, lx, y, 22, col, 0.6 * tw)
        sx, sy = x, floor - 60 - 4 * 95 - 150
        c.save(); c.translate(sx, sy)
        c.move_to(0, -30)
        for k in range(1, 10):
            r = 30 if k % 2 == 0 else 12
            a = -math.pi / 2 + k * math.pi / 5
            c.line_to(r * math.cos(a), r * math.sin(a))
        c.close_path(); c.set_source_rgb(1.0, 0.82, 0.30); c.fill(); c.restore()
        fx.glow_dot(g, sx, sy, 60, (1.0, 0.85, 0.4), 0.8)
        for i, (gx, gw, gh, col) in enumerate(((x - 170, 90, 70, (0.80, 0.16, 0.16)), (x - 60, 70, 90, (0.20, 0.40, 0.80)),
                                               (x + 70, 100, 60, (0.90, 0.75, 0.25)))):
            _rect(c, gx, floor - gh, gw, gh, col)
            _rect(c, gx + gw / 2 - 6, floor - gh, 12, gh, (1, 1, 1), 0.8)
            _rect(c, gx, floor - gh * 0.55, gw, 10, (1, 1, 1), 0.8)

    def light(self, F):
        t, m = F.t, self.mode
        with F.layer(1.0) as (c, g):
            if m in ("day", "golden"):                       # daylight through the window
                c.save(); c.set_operator(cairo.OPERATOR_ADD)
                lg = cairo.LinearGradient(980, 600, 1300, 1500)
                col = (1.0, 0.92, 0.75) if m == "day" else (1.0, 0.72, 0.45)
                lg.add_color_stop_rgba(0, *col, 0.10); lg.add_color_stop_rgba(1, *col, 0.0)
                c.move_to(700, 470); c.line_to(1260, 470); c.line_to(1700, 1500); c.line_to(1000, 1500); c.close_path()
                c.set_source(lg); c.fill(); c.restore()
            else:
                fx.room_light(c, 110, 900, 900, (1.0, 0.70, 0.40), 0.10)
            if self.opt("tv", True):
                k = 0.6 + 0.4 * (0.5 + 0.5 * noise(t * 5, 3.0))
                fx.room_light(c, self.TV_X, 1100, 900 if m != "night" else 1200, (0.45, 0.60, 1.0), (0.06 if m in ("day", "golden") else 0.14) * k)
            if self.opt("christmas"):
                fx.room_light(c, 1330, 1150, 700, (1.0, 0.70, 0.40), 0.08)
            fx.dust(c, t, 700, 500, 1300, 1380, n=24, a=0.3 if m in ("day", "golden") else 0.15, seed=21)


# ------------------------------------------------------------------ diner
def neon_word(c, g, x, y, word, size, col, t, seed=0.0):
    from .sets import neon_text
    neon_text(c, g, x, y, word, size, col, t, seed=seed)


class Diner(Set):
    """a 1960s diner: booth by the window (seats "booth" facing right, "booth2" facing left, table between), the
    counter with chrome stools ("stool1".."stool4"), pie case, coffee machine, neon sign, jukebox, checkered floor.
    Options: "time" day | golden | dusk | night (default night), "sign" (default DINER), "neon" colour, "rain"."""
    name = "diner"
    grade = "warm"
    floor = 1400.0
    STOOLS = (980.0, 1210.0, 1440.0, 1670.0)

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.mode = norm_time(self.opt("time"), "night")
        self.rain = float(self.opt("rain", 0.0))

    def seats(self):
        out = {"booth": {"seat": [170, 1262], "f": 1}, "booth2": {"seat": [560, 1262], "f": -1}}
        for i, sx in enumerate(self.STOOLS):
            out["stool%d" % (i + 1)] = {"seat": [sx, 1228], "f": -1}
        return out

    def ambience(self, dur):
        out = [("cafe", 0.16 if not self.opt("empty") else 0.0)]
        if self.rain > 0:
            out.append(("rain", 0.18 * min(1.0, self.rain)))
        return [o for o in out if o[1] > 0]

    def back(self, F):
        t, m = F.t, self.mode
        with F.layer(0.6) as (c, g):
            c.save(); c.rectangle(-60, 560, 840, 520); c.clip()
            g.save(); g.rectangle(-60, 560, 840, 520); g.clip()          # the sun's glow stays in the window
            sky(c, g, t, m, -200, 900, 200, 1080, seed=self.seed + 5, sun_x=520)
            skyline(c, g, t, m, -200, 900, 1080, seed=8.0, hmax=380)
            if self.rain > 0:
                for i in range(int(40 * min(1.0, self.rain)) + 6):
                    dx = -60 + 840 * rand(i, 31)
                    dy = 560 + ((rand(i, 32) * 520 + t * (60 + 80 * rand(i, 33))) % 540) - 20
                    _line(c, [(dx, dy), (dx + 1, dy + 18 + 24 * rand(i, 34))], (0.75, 0.82, 0.95), 2, 0.25)
            c.restore(); g.restore()
        with F.layer(0.9) as (c, g):
            wall = (0.78, 0.34, 0.30) if m in ("day", "golden") else (0.42, 0.14, 0.14)
            c.rectangle(-1800, -700, 5600, 2120); c.rectangle(-60, 560, 840, 520)
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            _fill_grad(c, 0, -300, 0, 1400, [(0, *[v * 0.7 for v in wall]), (1, *wall)])
            c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
            # chrome band + window frame
            _rect(c, -1800, 1080, 5600, 24, (0.82, 0.84, 0.88))
            _rect(c, -1800, 536, 5600, 24, (0.82, 0.84, 0.88))
            for wx in (-60, 220, 500, 780):
                _rect(c, wx - 8, 560, 16, 520, (0.82, 0.84, 0.88))
            # back counter shelves, coffee machine, menu board
            _rect(c, 860, 700, 1000, 16, (0.75, 0.76, 0.80))
            for i in range(12):
                cx_ = 890 + i * 80
                rr(c, cx_, 650, 40, 50, 6); c.set_source_rgb(0.95, 0.95, 0.92); c.fill()
            rr(c, 1700, 760, 140, 300, 10); c.set_source_rgb(0.70, 0.72, 0.76); c.fill()
            rr(c, 1720, 800, 100, 60, 6); c.set_source_rgb(0.15, 0.15, 0.17); c.fill()
            fx.smoke(c, t, (1770, 760), rate=1.5, life=3.0, rise=60, spread=20, size=14, a=0.12, seed=4.0)
            rr(c, 900, 360, 520, 250, 6); c.set_source_rgb(0.12, 0.11, 0.10); c.fill()
            c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            c.set_font_size(30); c.set_source_rgb(0.95, 0.92, 0.85)
            for i, line in enumerate(("COFFEE ........ 10c", "PIE ............ 25c", "BURGER ...... 45c", "SHAKE ........ 30c")):
                c.move_to(930, 410 + i * 52); c.show_text(line)
            col = str(self.opt("neon", "teal"))
            from .sets import neon_color
            neon_word(c, g, 360, 470, str(self.opt("sign", "DINER")).upper()[:10], 96, neon_color(col), t, seed=3.0)
            _line(c, [(560, 560), (590, 640)], (0.1, 0.1, 0.1), 2); _line(c, [(720, 560), (690, 640)], (0.1, 0.1, 0.1), 2)
            rr(c, 560, 636, 160, 64, 10); c.set_source_rgba(0.05, 0.03, 0.04, 0.8); c.fill()
            neon_word(c, g, 640, 684, "OPEN", 44, neon_color("red"), t, seed=6.0)
        with F.layer(1.0) as (c, g):
            # checkered floor
            for row in range(17):
                for col_ in range(-26, 64):
                    y0 = 1400 + row * 60
                    x0 = col_ * 80 - row * 40
                    if (row + col_) % 2 == 0:
                        c.move_to(x0, y0); c.line_to(x0 + 80, y0); c.line_to(x0 + 40, y0 + 60); c.line_to(x0 - 40, y0 + 60)
                        c.close_path(); c.set_source_rgb(0.92, 0.90, 0.86); c.fill()
                    else:
                        c.move_to(x0, y0); c.line_to(x0 + 80, y0); c.line_to(x0 + 40, y0 + 60); c.line_to(x0 - 40, y0 + 60)
                        c.close_path(); c.set_source_rgb(0.08, 0.08, 0.09); c.fill()
            _fill_grad(c, 0, 1400, 0, 2000, [(0, 0, 0, 0, 0.0), (1, 0, 0, 0, 0.55)])
            c.rectangle(-1800, 1400, 5600, 1400); c.fill()
            # booth: two red vinyl benches facing each other, the table between them by the window
            red = (0.78, 0.12, 0.12)
            for bx, f in ((110, 1), (620, -1)):
                rr(c, bx - 40 * f - 30, 1000, 60, 300, 20); c.set_source_rgb(red[0] * 0.75, red[1], red[2]); c.fill()
                rr(c, bx - 60, 1220, 120, 70, 18); c.set_source_rgb(*red); c.fill()
                _rect(c, bx - 60, 1290, 120, 110, (0.55, 0.08, 0.08))
                for k in range(4):
                    _line(c, [(bx - 40 * f - 22, 1030 + k * 60), (bx - 40 * f + 22, 1030 + k * 60)], (1, 1, 1), 2, 0.25)
            # the counter (chrome top, cream panel with red stripes), the pie case, the stools in front of it
            _rect(c, 860, 1130, 1040, 24, (0.85, 0.87, 0.90))
            _rect(c, 880, 1154, 1000, 246, (0.86, 0.80, 0.70))
            for k in range(3):
                _rect(c, 880, 1200 + k * 60, 1000, 8, (0.80, 0.24, 0.20))
            # pie case on the counter
            rr(c, 1280, 1020, 200, 110, 14); c.set_source_rgba(0.85, 0.92, 1.0, 0.35); c.fill()
            for k in range(2):
                c.save(); c.translate(1340 + k * 80, 1104); c.scale(1, 0.35)
                c.arc(0, 0, 32, math.pi, 2 * math.pi); c.set_source_rgb(0.86, 0.62, 0.30); c.fill(); c.restore()
            for sx in self.STOOLS:
                _rect(c, sx - 8, 1250, 16, 150, (0.75, 0.77, 0.80))
                c.save(); c.translate(sx, 1400); c.scale(1, 0.25); c.arc(0, 0, 40, 0, 2 * math.pi); c.restore()
                c.set_source_rgb(0.65, 0.67, 0.70); c.fill()
                rr(c, sx - 46, 1226, 92, 28, 12); c.set_source_rgb(0.78, 0.12, 0.12); c.fill()
            # jukebox
            jx = 2050
            rr(c, jx - 110, 1000, 220, 400, 100); c.set_source_rgb(0.55, 0.22, 0.10); c.fill()
            rr(c, jx - 80, 1040, 160, 180, 80); c.set_source_rgb(0.98, 0.80, 0.40); c.fill()
            for k in range(5):
                hue = ((1.0, 0.3, 0.3), (1.0, 0.8, 0.3), (0.3, 0.9, 0.5), (0.3, 0.6, 1.0), (0.9, 0.4, 1.0))[(k + int(t * 2)) % 5]
                _rect(c, jx - 90 + k * 36, 1250, 30, 120, hue, 0.85)
                fx.glow_dot(g, jx - 75 + k * 36, 1310, 40, hue, 0.4)

    def front(self, F):
        t, m = F.t, self.mode
        with F.layer(1.0) as (c, g):
            # booth table with mugs
            _rect(c, 240, 1176, 260, 16, (0.85, 0.86, 0.88))
            _rect(c, 360, 1192, 20, 208, (0.70, 0.72, 0.76))
            for mx in (300, 430):
                rr(c, mx - 18, 1140, 36, 36, 6); c.set_source_rgb(0.96, 0.95, 0.92); c.fill()
                fx.smoke(c, t, (mx, 1138), rate=1.2, life=2.5, rise=40, spread=10, size=8, a=0.08, seed=mx)

    def light(self, F):
        t, m = F.t, self.mode
        with F.layer(1.0) as (c, g):
            for i, lx in enumerate((980, 1300, 1620)):                 # pendant lamps over the counter
                _line(c, [(lx, -200), (lx, 860)], (0.1, 0.1, 0.1), 2)
                c.move_to(lx - 40, 900); c.line_to(lx - 24, 860); c.line_to(lx + 24, 860); c.line_to(lx + 40, 900); c.close_path()
                c.set_source_rgb(0.85, 0.20, 0.18); c.fill()
                fx.light_cone(c, g, lx, 900, 70, 360, 230, col=(1.0, 0.85, 0.55), a=0.16, bloom=0.4)
            fx.room_light(c, 640, 760, 600, (1.0, 0.25, 0.30), 0.07)          # the OPEN neon on the booth
            if m in ("dusk", "night"):
                fx.room_light(c, 360, 500, 900, (0.3, 0.9, 0.9), 0.05)            # the sign over the window


# ------------------------------------------------------------------ hospital
class Hospital(Set):
    """a hospital room: bed with a blanket over whoever lies in it (lie at [900, 1196], head to the left, "f": -1),
    heart monitor that beeps ("monitor": true; "flatline": t = the line goes flat and the long tone sounds), IV
    stand, visitor chair (seat "chair"), window with blinds, flowers. Options: "time" (default night), "flowers", and (crew film "31 nights", 2026-12-21)
    "blinds" 1..0 | track (0 = pulled up: the snowy park at night, a lamp post), "sill" y (1080; 1240 = a low window a
    child sees out of), "lamp" 0..1 | track (a warm lamp on the wall by the window; the room loses its blue grade), "dad" 0..1 | track (a tiny man with a red ball
    under the lamp post), "dad_throw" t | [t ...] (he throws the ball up towards the window)."""
    name = "hospital"
    grade = "night"
    floor = 1400.0
    BED_X = 960.0
    MON = (820.0, 560.0)

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.mode = norm_time(self.opt("time"), "night")
        fl = self.opt("flatline")
        self.flat = None if fl is None else float(fl)
        self.monitor = bool(self.opt("monitor", True))
        self.blinds, self.lamp = Track.of(self.opt("blinds", 1.0)), Track.of(self.opt("lamp", 0.0))
        self.dad = Track.of(self.opt("dad", 0.0))
        dt = self.opt("dad_throw")
        self.throws = [] if dt is None else [float(v) for v in (dt if isinstance(dt, (list, tuple)) else [dt])]
        if self.opt("lamp") is not None:
            self.grade = "none"
        self.sill = float(self.opt("sill", 1080))
        self.park = self.opt("blinds") is not None or self.opt("dad") is not None      # the snowy park is outside

    def seats(self):
        return {"chair": {"seat": [470, 1262], "f": 1}, "bed": {"seat": [self.BED_X - 60, 1196], "f": -1}}

    def ambience(self, dur):
        return [("hum", 0.14)]

    def sounds(self, dur):
        out = super().sounds(dur)
        if self.monitor:
            t = 0.3
            while t < dur:
                if self.flat is not None and t >= self.flat:
                    break
                out.append((t, "beep", 0.16))
                t += 0.92
            if self.flat is not None and self.flat < dur:
                out.append((self.flat, "flatline", 0.22))
        return out

    def _door_light(self, F, c, g):
        """the corridor light under the door at night: a thin bright slit where the floor meets the door and a
        spill on the floor along the floor's slant. The door hangs on the 0.9 wall layer, so its edges are found
        on screen and brought into this floor layer (no round blob, and it stays under the door when the camera moves)"""
        xs = []
        for wx in (1916, 2184):
            sx, sy = F.cam.to_screen(F.t, wx, 1400, 0.9)
            xs.append(c.device_to_user(sx, sy)[0])
        x0, x1 = min(xs), max(xs)
        col = (1.0, 0.88, 0.62)
        c.save(); c.set_operator(cairo.OPERATOR_ADD)
        lg = cairo.LinearGradient(0, 1400, 0, 1630)
        lg.add_color_stop_rgba(0, *col, 0.17); lg.add_color_stop_rgba(1, *col, 0)
        c.move_to(x0, 1400); c.line_to(x1, 1400); c.line_to(x1 - 115 + 70, 1630); c.line_to(x0 - 115 - 70, 1630)
        c.close_path(); c.set_source(lg); c.fill()
        c.rectangle(x0, 1400, x1 - x0, 7); c.set_source_rgba(*col, 0.55); c.fill()
        c.restore()
        cx = (x0 + x1) / 2
        g.save(); g.translate(cx, 1402); g.scale(1, 0.12)
        rg = cairo.RadialGradient(0, 0, 0, 0, 0, (x1 - x0) * 0.8)
        rg.add_color_stop_rgba(0, *col, 0.4); rg.add_color_stop_rgba(1, *col, 0)
        g.set_source(rg); g.arc(0, 0, (x1 - x0) * 0.8, 0, 2 * math.pi); g.fill(); g.restore()

    def _park_view(self, c, g, t, m):
        """what she sees from the top floor: the snowy park, one lamp post, a tiny man with a red ball (the 0.6 layer)"""
        gy = self.sill - 190                                                   # where he stands
        sky(c, g, t, m, -500, 1100, 300, gy, seed=self.seed + 3, sun_x=470)
        skyline(c, g, t, m, -500, 1100, gy - 60, seed=12.0, hmax=230)
        snow = lit((0.86, 0.90, 0.98), m, 0.75)
        c.move_to(-500, gy - 56)
        for i in range(17):
            c.line_to(-500 + i * 100, gy - 62 - 14 * math.sin(i * 0.9))
        c.line_to(1100, gy + 500); c.line_to(-500, gy + 500); c.close_path(); c.set_source_rgb(*snow); c.fill()
        for i, tx in enumerate((60, 185, 470, 600)):
            tree(c, tx, gy - 40, 150 + 40 * rand(i, 3), "winter", m, seed=i + 10, t=t)
        lx = 215.0
        rg = cairo.RadialGradient(0, 0, 0, 0, 0, 150)
        rg.add_color_stop_rgba(0, 1.0, 0.82, 0.50, 0.75); rg.add_color_stop_rgba(1, 1.0, 0.82, 0.50, 0)
        c.save(); c.translate(lx + 20, gy + 4); c.scale(1, 0.28); c.set_source(rg); c.arc(0, 0, 150, 0, 2 * math.pi); c.fill(); c.restore()
        _rect(c, lx - 3, gy - 190, 6, 190, (0.05, 0.05, 0.07))
        rr(c, lx - 10, gy - 212, 20, 26, 4); c.set_source_rgb(1.0, 0.88, 0.58); c.fill()
        _rect(c, lx - 13, gy - 216, 26, 6, (0.90, 0.93, 1.0))
        fx.glow_dot(g, lx, gy - 199, 60, (1.0, 0.80, 0.48), 0.8)
        k = clamp(float(self.dad(t)))
        if k > 0:
            x, ink = lx + 42.0, (0.04, 0.04, 0.07)
            u = min((t - v for v in self.throws if t >= v - 0.25), default=9.0)      # seconds since his last throw
            up = clamp((u + 0.25) / 0.25) * clamp(1.6 - u)
            c.push_group(); c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.translate(x, gy); c.scale(1.35, 1.35); c.translate(-x, -gy)
            _line(c, [(x, gy - 52), (x - 8, gy)], ink, 9); _line(c, [(x, gy - 52), (x + 10, gy)], ink, 9)
            _line(c, [(x, gy - 84), (x, gy - 50)], ink, 17)
            hx, hy = lerp(x + 24, x + 27, up), lerp(gy - 60, gy - 122, up)
            _line(c, [(x, gy - 88), (hx, hy)], ink, 7); _line(c, [(x, gy - 88), (x - 14, gy - 58)], ink, 7)
            c.arc(x + 1, gy - 108, 14, 0, 2 * math.pi); c.set_source_rgb(0.95, 0.95, 0.98); c.fill()
            c.arc(x + 1, gy - 111, 14.5, math.pi, 2 * math.pi); c.set_source_rgb(*ink); c.fill()       # his cap
            _line(c, [(x + 2, gy - 111), (x + 22, gy - 111)], ink, 4)
            q = clamp(u / 1.1)
            bx, by, br = hx, hy - 6, 9.0
            if 0 <= u < 1.1:                                                   # up towards her, and back into the snow
                bx, by, br = hx + 80 * q, hy - 6 - 240 * 4 * q * (1 - q) * 0.62 + 118 * q * q, 9.0 + 7 * math.sin(math.pi * q)
            elif u < 9.0:
                bx, by = hx + 80, gy - 4
            c.arc(bx, by, br, 0, 2 * math.pi); c.set_source_rgb(0.95, 0.12, 0.10); c.fill()
            _line(c, [(bx - br * 0.8, by), (bx + br * 0.8, by)], (1, 1, 1), 3)
            c.pop_group_to_source(); c.paint_with_alpha(k)
        for i in range(46):                                                    # snow outside
            sy = 420 + (rand(i, 7.0) * 900 + t * (45 + 40 * rand(i, 8.0))) % 900
            c.arc(-60 + 760 * rand(i, 6.0) + 14 * math.sin(t + i), sy, 1.6 + 2.2 * rand(i, 9.0), 0, 2 * math.pi)
            c.set_source_rgba(1, 1, 1, 0.75); c.fill()

    def _wall_lamp(self, c, g, k):
        """a small lamp on the wall beside the window, k = how much it is on"""
        x, y = 600.0, 800.0
        _rect(c, x - 9, y - 4, 18, 74, (0.42, 0.30, 0.18))
        _rect(c, x - 3, y - 30, 6, 40, (0.50, 0.36, 0.20))
        c.move_to(x - 40, y); c.line_to(x - 23, y - 58); c.line_to(x + 23, y - 58); c.line_to(x + 40, y)
        c.close_path(); c.set_source_rgb(*mixc((0.34, 0.32, 0.30), (1.0, 0.84, 0.52), k)); c.fill()
        fx.glow_dot(g, x, y - 26, 80, (1.0, 0.74, 0.40), 0.4 * k)

    def back(self, F):
        t, m = F.t, self.mode
        day = m in ("day", "golden")
        sill, wh = self.sill, self.sill - 520
        lamp, shut = clamp(float(self.lamp(t))), clamp(float(self.blinds(t)))
        with F.layer(0.6) as (c, g):
            if self.park:
                c.save(); g.save()
                for q in (c, g):                                               # wide: the wall's own hole frames it
                    q.rectangle(-300, 300, 1300, sill + 200 - 300); q.clip()
                self._park_view(c, g, t, m)
                c.restore(); g.restore()
            else:
                c.save(); rr(c, 120, 520, 420, wh, 6); c.clip()
                g.save(); rr(g, 120, 520, 420, wh, 6); g.clip()          # the sun's glow stays in the window
                sky(c, g, t, m, 0, 700, 300, sill, seed=self.seed + 3, sun_x=420)
                skyline(c, g, t, m, 0, 700, sill, seed=12.0, hmax=300)
                c.restore(); g.restore()
        with F.layer(0.9) as (c, g):
            wall = (0.70, 0.80, 0.78) if day else (0.20, 0.27, 0.28)
            if lamp > 0:
                wall = mixc(wall, (0.52, 0.38, 0.26), 0.7 * lamp)
            c.rectangle(-1800, -700, 5600, 2120); rr(c, 120, 520, 420, wh, 6)
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            _fill_grad(c, 0, -300, 0, 1400, [(0, *[v * 0.85 for v in wall]), (1, *wall)])
            c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
            wx0, wx1 = (-1800, 3800) if sill <= 1080 else (120, 540)            # a low window cuts the wainscot
            for px, pw in ((-1800, wx1 + 1800),) if sill <= 1080 else ((-1800, wx0 + 1800), (wx1, 3800 - wx1)):
                _rect(c, px, 1100, pw, 300, mixc(wall, (0.5, 0.6, 0.6), 0.3))
                _rect(c, px, 1096, pw, 8, (0.85, 0.88, 0.88) if day else (0.35, 0.40, 0.40))
            if sill > 1080:
                _rect(c, wx0, sill, wx1 - wx0, 1400 - sill, mixc(wall, (0.5, 0.6, 0.6), 0.3))
                for px in (wx0 - 8, 326, wx1 - 6):                             # frame and the middle bar
                    _rect(c, px, 520, 12, wh, (0.70, 0.72, 0.74))
            # blinds
            n = int(wh / 33.0) + 1
            for k in range(n):                                                 # pulled up = the slats pack at the top
                _rect(c, 120, 524 + k * lerp(4.5, 33, shut), 420, lerp(5, 14, shut), (0.88, 0.90, 0.90) if day else (0.45, 0.50, 0.52), 0.9)
            _rect(c, 106, 506, 448, 16, (0.85, 0.87, 0.88))
            _rect(c, 100, sill, 460, 20, (0.85, 0.87, 0.88))
            if self.opt("lamp") is not None:
                self._wall_lamp(c, g, lamp)
            # flowers on the sill
            if self.opt("flowers", True):
                c.save(); c.translate(0, sill - 1080)
                rr(c, 430, 1010, 50, 70, 10); c.set_source_rgba(0.80, 0.90, 1.0, 0.5); c.fill()
                for k in range(5):
                    fx_, fy = 440 + k * 8 - 10, 960 - 30 * rand(k, 3)
                    _line(c, [(455, 1015), (fx_, fy)], (0.25, 0.5, 0.25), 3)
                    c.arc(fx_, fy, 11, 0, 2 * math.pi)
                    c.set_source_rgb(*((0.95, 0.85, 0.30), (0.95, 0.45, 0.55), (0.98, 0.98, 0.95))[k % 3]); c.fill()
                c.restore()
            # wall panel behind the bed: gas outlets, light
            _rect(c, 680, 820, 620, 90, (0.80, 0.84, 0.84) if day else (0.30, 0.34, 0.35))
            for k in range(4):
                c.arc(740 + k * 60, 865, 12, 0, 2 * math.pi); c.set_source_rgb(*((0.2, 0.6, 0.3), (0.3, 0.4, 0.8), (0.9, 0.9, 0.9), (0.9, 0.6, 0.2))[k]); c.fill()
            if not day:
                fx.light_cone(c, g, 990, 910, 300, 700, 300, col=(0.85, 0.95, 1.0), a=0.07, bloom=0.2)
            # the door to the corridor (light under it at night) and the privacy curtain on its ceiling rail
            door = (0.62, 0.70, 0.72) if day else (0.16, 0.20, 0.21)
            _rect(c, 1900, 560, 300, 840, mixc(door, (0, 0, 0), 0.25))
            _rect(c, 1916, 576, 268, 824, door)
            _rect(c, 1990, 640, 120, 170, (0.75, 0.85, 0.90) if day else (0.55, 0.62, 0.48))
            _rect(c, 2140, 980, 26, 10, (0.80, 0.82, 0.84))
            _rect(c, 1380, 300, 900, 10, (0.75, 0.77, 0.80))
            cur = (0.62, 0.78, 0.80) if day else (0.24, 0.34, 0.36)
            for k in range(9):
                x0 = 1420 + k * 52
                lg = cairo.LinearGradient(x0, 0, x0 + 52, 0)
                lg.add_color_stop_rgb(0, *cur); lg.add_color_stop_rgb(0.5, *[v * 0.78 for v in cur]); lg.add_color_stop_rgb(1, *cur)
                c.move_to(x0, 310); c.line_to(x0 + 52, 310); c.line_to(x0 + 58 + 6 * math.sin(k), 1330); c.line_to(x0 + 4, 1330)
                c.close_path(); c.set_source(lg); c.fill()
                c.arc(x0 + 26, 306, 7, 0, 2 * math.pi); c.set_source_rgb(0.80, 0.82, 0.84); c.fill()
        with F.layer(1.0) as (c, g):
            _fill_grad(c, 0, 1400, 0, 2000, [(0, *((0.70, 0.74, 0.72) if day else (0.22, 0.26, 0.27))), (1, 0.06, 0.07, 0.08)])
            c.rectangle(-1800, 1400, 5600, 1400); c.fill()
            for i in range(-14, 30):
                _line(c, [(i * 140, 1400), (i * 140 - 500, 2400)], (0, 0, 0), 2, 0.1)
            if not day:
                self._door_light(F, c, g)
            # visitor chair (faces the bed)
            cc = (0.30, 0.42, 0.48)
            rr(c, 390, 1060, 40, 220, 12); c.set_source_rgb(*cc); c.fill()
            rr(c, 400, 1230, 170, 40, 12); c.set_source_rgb(*cc); c.fill()
            for lx in (410, 550):
                _rect(c, lx, 1270, 10, 130, (0.6, 0.62, 0.65))
            # IV stand
            ix = 1280
            _rect(c, ix - 4, 760, 8, 640, (0.78, 0.80, 0.84))
            _line(c, [(ix - 40, 1400), (ix + 40, 1400)], (0.6, 0.62, 0.65), 6)
            _line(c, [(ix - 40, 770), (ix + 40, 770)], (0.78, 0.80, 0.84), 4)
            rr(c, ix + 14, 780, 44, 80, 10); c.set_source_rgba(0.85, 0.92, 1.0, 0.65); c.fill()
            _line(c, [(ix + 36, 860), (ix + 30, 940), (ix - 120, 1120), (self.BED_X - 140, 1170)], (0.85, 0.92, 1.0), 2, 0.6)
            # the bed frame + mattress + pillow (head to the left)
            bx = self.BED_X
            _rect(c, bx - 330, 1060, 20, 340, (0.75, 0.77, 0.80))      # head board
            _rect(c, bx + 300, 1120, 20, 280, (0.75, 0.77, 0.80))
            _rect(c, bx - 320, 1230, 640, 30, (0.70, 0.72, 0.76))
            for lx in (bx - 300, bx + 280):
                _rect(c, lx, 1260, 14, 110, (0.6, 0.62, 0.65))
                c.arc(lx + 7, 1384, 14, 0, 2 * math.pi); c.set_source_rgb(0.15, 0.15, 0.16); c.fill()
            rr(c, bx - 316, 1170, 620, 64, 16); c.set_source_rgb(0.94, 0.95, 0.96); c.fill()
            rr(c, bx - 310, 1130, 130, 54, 22); c.set_source_rgb(0.98, 0.98, 1.0); c.fill()
            # heart monitor on a wall arm over the head of the bed
            mx, my = self.MON
            _line(c, [(mx - 150, my - 40), (mx - 60, my + 10), (mx - 10, my + 10)], (0.62, 0.64, 0.68), 12)
            _rect(c, mx - 166, my - 70, 20, 60, (0.55, 0.57, 0.60))
            rr(c, mx - 120, my - 10, 240, 150, 12); c.set_source_rgb(0.12, 0.13, 0.14); c.fill()
            rr(c, mx - 106, my + 4, 212, 122, 6); c.set_source_rgb(0.02, 0.05, 0.04); c.fill()
            if self.monitor:
                self._trace(c, g, t, mx - 100, my + 64, 200)

    def _trace(self, c, g, t, x0, y, w):
        """the ECG line sweeping across the screen; flat after "flatline\""""
        flat = self.flat is not None and t >= self.flat
        pts = []
        for i in range(81):
            u = i / 80.0
            tt = t - (1 - u) * 1.8
            ph = (tt % 0.92) / 0.92
            v = 0.0
            if not (self.flat is not None and tt >= self.flat):
                if 0.10 < ph < 0.14:
                    v = -(ph - 0.10) / 0.04 * 0.25
                elif 0.14 <= ph < 0.18:
                    v = -0.25 + (ph - 0.14) / 0.04 * 1.4
                elif 0.18 <= ph < 0.22:
                    v = 1.15 - (ph - 0.18) / 0.04 * 1.5
                elif 0.22 <= ph < 0.26:
                    v = -0.35 + (ph - 0.22) / 0.04 * 0.35
                elif 0.40 < ph < 0.55:
                    v = 0.18 * math.sin((ph - 0.40) / 0.15 * math.pi)
            pts.append((x0 + u * w, y - v * 40))
        col = (1.0, 0.25, 0.25) if flat else (0.35, 1.0, 0.55)
        _line(c, pts, col, 3)
        fx.glow_dot(g, pts[-1][0], pts[-1][1], 30, col, 0.6)
        c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(30); c.set_source_rgb(*col)
        c.move_to(x0 + w - 50, y - 30); c.show_text("0" if flat else str(68 + int(4 * noise(t * 0.5, 2.0))))

    def front(self, F):
        with F.layer(1.0) as (c, g):
            # the blanket over the lying patient (from the chest down)
            bx = self.BED_X
            c.move_to(bx - 150, 1172); c.curve_to(bx - 40, 1150, bx + 200, 1150, bx + 300, 1168)
            c.line_to(bx + 312, 1270); c.line_to(bx - 160, 1270); c.close_path()
            lg = cairo.LinearGradient(0, 1150, 0, 1270)
            lg.add_color_stop_rgb(0, 0.62, 0.76, 0.86); lg.add_color_stop_rgb(1, 0.40, 0.54, 0.66)
            c.set_source(lg); c.fill()
            _line(c, [(bx - 150, 1180), (bx - 120, 1172)], (1, 1, 1), 6, 0.7)

    def light(self, F):
        t, m = F.t, self.mode
        with F.layer(1.0) as (c, g):
            if m in ("day", "golden"):
                fx.room_light(c, 330, 800, 1100, (1.0, 0.95, 0.85), 0.08)
            else:
                fx.room_light(c, 330, 800, 900, (0.45, 0.55, 0.9), 0.06)
                lamp = clamp(float(self.lamp(t)))
                if lamp > 0:
                    fx.room_light(c, 580, 860, 1000, (1.0, 0.68, 0.36), 0.30 * lamp)
                    fx.light_pool(c, 420, 1412, 420, 34, col=(1.0, 0.74, 0.42), a=0.30 * lamp)
                mx, my = self.MON
                fx.room_light(c, mx, my + 80, 600, (0.3, 1.0, 0.5) if not (self.flat is not None and t >= self.flat) else (1.0, 0.3, 0.3), 0.06)


# ------------------------------------------------------------------ beach
class Beach(Outdoor):
    """the sea at sunset: animated waves, the sun's glitter path on the water, a palm, a wooden pier, loungers
    (seats "lounger", "lounger2"), seagulls, a yacht on request ("yacht": true). Default time golden."""
    name = "beach"
    DEF_TIME = "golden"
    DEF_SEASON = "summer"
    HORIZON = 860.0

    def seats(self):
        return {"lounger": {"seat": [660, 1300], "f": 1}, "lounger2": {"seat": [930, 1300], "f": 1}}

    def ambience(self, dur):
        return super().ambience(dur) + [("waves", 0.34)]

    def sounds(self, dur):
        out = super().sounds(dur)
        if self.mode in ("day", "golden"):
            k = 0.8 + 1.5 * rand(1, self.seed)
            while k < dur - 0.5:
                out.append((k, "gulls", 0.10))
                k += 4.5 + 3 * rand(int(k * 10), self.seed)
        return out

    def back(self, F):
        t, m = F.t, self.mode
        hz = self.HORIZON
        with F.layer(0.25) as (c, g):
            sky(c, g, t, m, -2600, 4200, -900, hz + 30, seed=self.seed + 6, sun_x=900, sun_y=hz - 90)
        with F.layer(0.4) as (c, g):
            # the sea: bands of colour, moving wave lines, the sun's path
            top = {"day": (0.42, 0.68, 0.86), "golden": (0.86, 0.58, 0.50), "dusk": (0.56, 0.30, 0.40), "night": (0.10, 0.12, 0.22)}[m]
            mid = {"day": (0.14, 0.50, 0.70), "golden": (0.40, 0.36, 0.50), "dusk": (0.20, 0.16, 0.32), "night": (0.04, 0.06, 0.14)}[m]
            bot = {"day": (0.08, 0.58, 0.66), "golden": (0.14, 0.30, 0.42), "dusk": (0.08, 0.10, 0.22), "night": (0.02, 0.04, 0.09)}[m]
            _fill_grad(c, 0, hz, 0, 1500, [(0, *top), (0.25, *mid), (1, *bot)])
            c.rectangle(-2600, hz, 6800, 1400); c.fill()
            path_col = {"day": (1.0, 1.0, 0.95), "golden": (1.0, 0.80, 0.45), "dusk": (1.0, 0.55, 0.40), "night": (0.85, 0.88, 1.0)}[m]
            for i in range(60):
                y = hz + 6 + (i ** 1.6) * 1.1
                if y > 1500:
                    break
                w = 40 + i * 9
                k = 0.5 + 0.5 * math.sin(t * 3 + i * 1.7)
                _rect(c, 900 - w / 2 + 30 * math.sin(i * 2.3 + t), y, w * (0.3 + 0.7 * k), 3 + i * 0.12, path_col, 0.35 * k)
            for i in range(14):
                y = hz + 20 + i * i * 2.6
                ph = t * (0.6 + 0.05 * i) + i
                pts = [(x, y + 3 * math.sin(x / 60.0 + ph)) for x in range(-2600, 4300, 60)]
                _line(c, pts, (1, 1, 1), 1.5, 0.10 + 0.01 * i)
            if self.opt("yacht"):
                yx = 1180 - t * 8
                c.move_to(yx - 90, hz - 4); c.line_to(yx + 110, hz - 4); c.line_to(yx + 80, hz + 14); c.line_to(yx - 70, hz + 14)
                c.close_path(); c.set_source_rgb(*lit((0.95, 0.95, 0.96), m, 0.6)); c.fill()
                _rect(c, yx - 50, hz - 26, 90, 22, lit((0.92, 0.92, 0.94), m, 0.6))
                _rect(c, yx - 30, hz - 22, 60, 8, lit((0.25, 0.30, 0.40), m, 0.6))
                if m in ("dusk", "night"):
                    for k in range(4):
                        fx.glow_dot(g, yx - 40 + k * 22, hz - 18, 10, (1.0, 0.85, 0.5), 0.8)
            for i in range(5):                                       # seagulls
                gx = (300 + i * 380 + t * (40 + 8 * i)) % 3000 - 600
                gy = 300 + 120 * rand(i, 8) + 20 * math.sin(t * 2 + i)
                fl = 10 * math.sin(t * 6 + i)
                _line(c, [(gx - 18, gy - fl), (gx, gy), (gx + 18, gy - fl)], lit((0.15, 0.15, 0.18), m, 0.4), 3)
        with F.layer(0.8) as (c, g):
            # the pier going out to sea
            wood = lit((0.36, 0.25, 0.16), m)
            _rect(c, 1500, 1190, 3000, 22, wood)
            for k in range(14):
                _rect(c, 1520 + k * 200, 1212, 14, 140, lit((0.25, 0.17, 0.11), m))
            for k in range(14):
                _rect(c, 1520 + k * 200, 1120, 8, 70, wood)
            _rect(c, 1500, 1120, 3000, 6, wood)
        with F.layer(1.0) as (c, g):
            # the shore: wet sand, a foam line that runs up and pulls back, dry sand
            ground_fill(c, m, "summer", 1290, kind="sand")
            _fill_grad(c, 0, 1290, 0, 1340, [(0, *lit((0.62, 0.50, 0.38), m), 0.9), (1, *lit((0.62, 0.50, 0.38), m), 0.0)])
            c.rectangle(-3000, 1290, 9000, 50); c.fill()
            sw = 14 * math.sin(t * 0.9)
            c.move_to(-3000, 1286)
            for x in range(-3000, 6100, 100):
                c.line_to(x, 1300 + sw + 6 * math.sin(x / 120.0 + t))
            c.line_to(6000, 1286); c.close_path()
            c.set_source_rgba(*lit((0.55, 0.62, 0.66), m), 0.55); c.fill()
            pts = [(x, 1300 + sw + 6 * math.sin(x / 120.0 + t)) for x in range(-3000, 6100, 100)]
            _line(c, pts, (1, 1, 1), 5, 0.6)
            for i in range(22):                                        # shells and pebbles
                sx_, sy_ = -900 + 180 * i + 90 * rand(i, 41), 1380 + 140 * rand(i, 42)
                c.save(); c.translate(sx_, sy_); c.scale(1, 0.55)
                c.arc(0, 0, 5 + 5 * rand(i, 43), 0, 2 * math.pi); c.restore()
                c.set_source_rgba(*lit((0.98, 0.92, 0.85) if i % 3 else (0.55, 0.48, 0.42), m), 0.8); c.fill()
            if self.opt("footprints"):                                   # two people walked here once
                for i in range(18):
                    for k, (ox, oy) in enumerate(((0, 0), (14, 60))):
                        fx_ = -300 + i * 95 + (22 if i % 2 else 0) + ox
                        fy = 1420 + 30 * math.sin(i * 0.4) + (16 if i % 2 else 0) + oy
                        c.save(); c.translate(fx_, fy); c.rotate(0.15); c.scale(1, 0.45)
                        c.arc(0, 0, 13 if k == 0 else 11, 0, 2 * math.pi); c.restore()
                        c.set_source_rgba(*lit((0.62, 0.46, 0.30), m), 0.55); c.fill()
            if self.opt("castle"):                                       # a kid's sandcastle, bucket and spade
                kx = float(self.opt("castle_x", 1220))
                sand = lit((0.90, 0.74, 0.50), m)
                dark = lit((0.74, 0.58, 0.38), m)
                c.save(); c.translate(kx, 1452); c.scale(1, 0.25); c.arc(0, 0, 150, 0, 2 * math.pi); c.restore()
                c.set_source_rgba(0, 0, 0, 0.18); c.fill()
                _rect(c, kx - 110, 1350, 220, 100, sand)
                for k, (tx, tw, th) in enumerate(((-110, 60, 170), (50, 60, 170), (-34, 68, 230))):
                    _rect(c, kx + tx, 1450 - th, tw, th, sand if k < 2 else dark)
                    for j in range(3):
                        _rect(c, kx + tx + j * tw / 3 + 2, 1450 - th - 16, tw / 3 - 6, 16, sand if k < 2 else dark)
                rr(c, kx - 12, 1390, 24, 60, 12); c.set_source_rgb(*lit((0.45, 0.32, 0.20), m)); c.fill()
                _line(c, [(kx, 1220), (kx, 1180)], lit((0.3, 0.3, 0.3), m), 3)
                c.move_to(kx, 1180); c.line_to(kx + 40, 1192); c.line_to(kx, 1204); c.close_path()
                c.set_source_rgb(*lit((0.90, 0.25, 0.25), m)); c.fill()
                c.move_to(kx + 170, 1452); c.line_to(kx + 160, 1380); c.line_to(kx + 240, 1380); c.line_to(kx + 230, 1452); c.close_path()
                c.set_source_rgb(*lit((0.20, 0.55, 0.90), m)); c.fill()
                _line(c, [(kx + 160, 1380), (kx + 200, 1340), (kx + 240, 1380)], lit((0.15, 0.15, 0.18), m), 3)
                _line(c, [(kx - 200, 1452), (kx - 150, 1370)], lit((0.95, 0.75, 0.20), m), 6)
                rr(c, kx - 166, 1350, 34, 30, 6); c.set_source_rgb(*lit((0.95, 0.75, 0.20), m)); c.fill()
            # palm
            px = 160
            c.move_to(px - 20, 1400); c.curve_to(px - 10, 1100, px + 40, 900, px + 90, 760)
            c.line_to(px + 106, 766); c.curve_to(px + 56, 900, px + 10, 1100, px + 16, 1400); c.close_path()
            c.set_source_rgb(*lit((0.36, 0.26, 0.16), m)); c.fill()
            for k in range(7):
                a = -math.pi * 0.95 + k * math.pi * 0.32 + 0.05 * math.sin(t + k)
                ex, ey = px + 98 + math.cos(a) * 260, 762 + math.sin(a) * 120 + 70
                c.move_to(px + 98, 762); c.curve_to(px + 98 + math.cos(a) * 120, 740 + math.sin(a) * 120, ex, ey - 40, ex, ey)
                c.curve_to(ex - 20, ey - 50, px + 98 + math.cos(a) * 110, 770 + math.sin(a) * 100, px + 98, 772)
                c.close_path(); c.set_source_rgb(*lit((0.16, 0.36, 0.18), m)); c.fill()
            # two loungers
            for lx in (640, 910):
                wood = lit((0.85, 0.80, 0.70), m)
                _line(c, [(lx - 120, 1330), (lx + 90, 1330)], wood, 10)
                _line(c, [(lx - 120, 1330), (lx - 160, 1210)], wood, 10)
                _line(c, [(lx - 100, 1335), (lx - 110, 1400)], wood, 6)
                _line(c, [(lx + 80, 1335), (lx + 90, 1400)], wood, 6)
                rr(c, lx - 120, 1312, 210, 18, 8); c.set_source_rgb(*lit((0.20, 0.45, 0.75), m)); c.fill()
            if self.opt("umbrella", True):
                ux = 790
                _line(c, [(ux, 1400), (ux - 30, 1000)], lit((0.9, 0.9, 0.9), m), 6)
                c.move_to(ux - 260, 1050); c.curve_to(ux - 150, 920, ux + 90, 900, ux + 200, 990); c.close_path()
                c.set_source_rgb(*lit((0.92, 0.30, 0.25), m)); c.fill()

    def light(self, F):
        t, m = F.t, self.mode
        with F.layer(1.0) as (c, g):
            if m == "golden":
                fx.room_light(c, 900, 1000, 1600, (1.0, 0.62, 0.32), 0.12)
            elif m == "dusk":
                fx.room_light(c, 900, 1000, 1600, (0.9, 0.40, 0.45), 0.08)
        self.weather(F)


# ------------------------------------------------------------------ station
class Station(Outdoor):
    """a train platform: the train behind the platform edge ("train": "arrive" | "leave" | "pass" | "stand" with
    "train_t": [t0, t1]), the big station clock, benches (seats "bench", "bench2"), lamps, the far side wall with
    posters. Default time dusk; "season" winter = snow."""
    name = "station"
    DEF_TIME = "dusk"
    DEF_SEASON = "summer"

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.train = self.opt("train")
        tt = self.opt("train_t", [0.3, 3.0])
        self.train_t = (float(tt[0]), float(tt[1]))

    def seats(self):
        return {"bench": {"seat": [420, 1278], "f": 1}, "bench2": {"seat": [1500, 1278], "f": -1}}

    def ambience(self, dur):
        return super().ambience(dur) + [("cafe", 0.06)]

    def train_x(self, t):
        if not self.train:
            return None
        t0, t1 = self.train_t
        u = clamp((t - t0) / max(0.1, t1 - t0))
        mode = str(self.train)
        if mode == "arrive":
            return 3600 * (1 - u) ** 2 - 400 if t >= t0 else 3200
        if mode == "leave":
            return -400 - 4200 * u ** 2
        if mode == "pass":
            return lerp(3200, -5200, u) if t >= t0 else 3200
        return -400

    def sounds(self, dur):
        out = super().sounds(dur)
        if self.train:
            t0, t1 = self.train_t
            if str(self.train) == "leave":
                out.append((max(0.0, t0 - 0.6), "whistle", 0.35))
            k = t0
            while k < min(t1 + 0.5, dur):
                out.append((k, "train", 0.30))
                k += 2.0
        return out

    def back(self, F):
        t, m = F.t, self.mode
        with F.layer(0.25) as (c, g):
            sky(c, g, t, m, -2600, 4200, -900, 1000, seed=self.seed + 8, sun_x=1200)
        with F.layer(0.45) as (c, g):
            skyline(c, g, t, m, -1600, 3600, 1000, seed=14.0, hmax=420)
        with F.layer(0.75) as (c, g):
            # far platform wall with posters + a canopy
            wall = lit((0.48, 0.40, 0.34), m)
            _rect(c, -2000, 820, 6000, 300, wall)
            for i in range(10):
                px = -1200 + i * 520
                _rect(c, px, 880, 160, 200, lit(((0.85, 0.30, 0.25), (0.25, 0.45, 0.80), (0.95, 0.80, 0.35))[i % 3], m))
                _rect(c, px + 12, 900, 136, 40, lit((0.95, 0.95, 0.92), m))
            _rect(c, -2000, 760, 6000, 30, lit((0.20, 0.22, 0.25), m))
            for i in range(12):
                _rect(c, -1600 + i * 480, 790, 14, 330, lit((0.20, 0.22, 0.25), m))
        with F.layer(0.88) as (c, g):
            # the tracks
            _rect(c, -3000, 1220, 9000, 40, lit((0.22, 0.20, 0.19), m))
            _line(c, [(-3000, 1226), (6000, 1226)], lit((0.70, 0.70, 0.72), m), 4)
            _line(c, [(-3000, 1250), (6000, 1250)], lit((0.70, 0.70, 0.72), m), 4)
            x = self.train_x(t)
            if x is not None:
                self._train(c, g, t, x, m)
        self._platform(F)

    def _train(self, c, g, t, x0, m):
        body = lit((0.18, 0.32, 0.42), m, 0.7)
        for k in range(4):
            cx = x0 + k * 1040
            rr(c, cx, 860, 1020, 360, 30); c.set_source_rgb(*body); c.fill()
            _rect(c, cx, 1150, 1020, 26, lit((0.85, 0.75, 0.25), m, 0.6))
            for w in range(6):
                wx = cx + 60 + w * 160
                rr(c, wx, 920, 120, 120, 10)
                c.set_source_rgb(*((1.0, 0.88, 0.62) if m in ("dusk", "night") else lit((0.70, 0.80, 0.90), m))); c.fill()
                if rand(w + k * 7, 4) > 0.5:                        # passengers in the windows
                    c.arc(wx + 60, 975, 20, 0, 2 * math.pi); c.set_source_rgba(0.1, 0.1, 0.12, 0.7); c.fill()
                    _rect(c, wx + 36, 995, 48, 45, (0.1, 0.1, 0.12), 0.7)
            if k == 0:
                rr(c, cx - 140, 900, 180, 320, 60); c.set_source_rgb(*body); c.fill()
                fx.glow_dot(g, cx - 120, 1120, 60, (1.0, 0.9, 0.7), 0.9)

    def _platform(self, F):
        t, m = F.t, self.mode
        with F.layer(1.0) as (c, g):
            # our platform: edge with the yellow line, slabs
            ground_fill(c, m, "summer", 1300, kind="concrete")
            if self.season == "winter":
                _fill_grad(c, 0, 1300, 0, 1500, [(0, 0.92, 0.94, 1.0, 0.85), (1, 0.85, 0.88, 0.95, 0.6)])
                c.rectangle(-3000, 1300, 9000, 1500); c.fill()
            _rect(c, -3000, 1296, 9000, 14, lit((0.95, 0.80, 0.20), m))
            _rect(c, -3000, 1282, 9000, 14, lit((0.30, 0.30, 0.32), m))
            for i in range(-20, 40):
                _line(c, [(i * 220, 1310), (i * 220 - 360, 2400)], (0, 0, 0), 2, 0.12)
            bench(c, 470, 1400, m)
            bench(c, 1450, 1400, m)
            lamp_post(c, g, -60, 1400, m, h=620, seed=3, t=t)
            lamp_post(c, g, 2000, 1400, m, h=620, seed=4, t=t)
            # the station clock on its post
            cx = 960
            _rect(c, cx - 8, 620, 16, 780, lit((0.15, 0.16, 0.18), m, 0.5))
            c.arc(cx, 560, 92, 0, 2 * math.pi); c.set_source_rgb(*lit((0.15, 0.16, 0.18), m, 0.5)); c.fill()
            c.arc(cx, 560, 80, 0, 2 * math.pi); c.set_source_rgb(0.96, 0.95, 0.90); c.fill()
            for k in range(12):
                a = k * math.pi / 6
                _line(c, [(cx + 64 * math.sin(a), 560 - 64 * math.cos(a)), (cx + 74 * math.sin(a), 560 - 74 * math.cos(a))], (0.1, 0.1, 0.1), 4)
            secs = t * 1.0
            for ln, w, ang in ((44, 7, (17 + secs / 3600) / 12 * 2 * math.pi), (64, 5, (54 + secs / 60) / 60 * 2 * math.pi),
                               (70, 2, secs / 60 * 2 * math.pi * 60 / 60)):
                _line(c, [(cx, 560), (cx + math.sin(ang) * ln, 560 - math.cos(ang) * ln)], (0.1, 0.1, 0.1) if w > 2 else (0.8, 0.1, 0.1), w)
            if m in ("dusk", "night"):
                fx.glow_dot(g, cx, 560, 120, (1.0, 0.95, 0.85), 0.4)

    def light(self, F):
        t, m = F.t, self.mode
        with F.layer(1.0) as (c, g):
            x = self.train_x(t)
            if x is not None and m in ("dusk", "night"):
                fx.room_light(c, x + 2000, 1000, 1800, (1.0, 0.86, 0.6), 0.05)
            fx.smoke(c, t, (1200, 1240), rate=1.0, life=6.0, rise=60, spread=200, size=60, a=0.04, seed=5.0, wind=20)
        self.weather(F)


# ------------------------------------------------------------------ street in winter
class SeasonStreet(Street):
    """sets.Street with a season: "season": "winter" = snow on the roofs, the ledges and the sidewalk, dry air, warm
    shop windows, "lights": true = a string of coloured bulbs over the shops. Any other season = the plain street."""

    def __init__(self, spec=None, seed=0):
        spec = dict(spec) if isinstance(spec, dict) else {"name": "street"}
        self.winter = str(spec.get("season", "")).lower() in ("winter", "snow")
        if self.winter:
            spec.setdefault("rain", 0)
        super().__init__(spec, seed)

    def back(self, F):
        super().back(F)
        if not self.winter:
            return
        t, white = F.t, (0.66, 0.72, 0.90)
        with F.layer(1.0) as (c, g):
            for i in range(9):
                sx = -1500 + i * 700
                for y, h, w in ((700, 20, 690), (960, 15, 690)):               # roof edge, awning ledge
                    c.move_to(sx - 4, y + 8)
                    for k in range(24):
                        c.line_to(sx - 4 + k * (w + 8) / 23.0, y - h * (0.6 + 0.4 * rand(i * 40 + k, y)))
                    c.line_to(sx + w + 4, y + 8); c.close_path(); c.set_source_rgb(*white); c.fill()
                wx = sx + 60                                                   # warm shop window
                lg = cairo.LinearGradient(0, 1010, 0, 1310)
                k = 0.45 + 0.30 * rand(i, 44.0)
                lg.add_color_stop_rgba(0, 1.0, 0.76, 0.44, k); lg.add_color_stop_rgba(1, 0.86, 0.46, 0.20, k)
                c.set_source(lg); c.rectangle(wx, 1010, 420, 300); c.fill()
                for q in (0, 1, 2, 3):
                    _rect(c, wx + q * 138, 1010, 6, 300, (0.05, 0.04, 0.04))
                _rect(c, wx - 6, 1302, 432, 12, white)
            if self.opt("lights"):
                cols = ((1.0, 0.30, 0.22), (1.0, 0.80, 0.35), (0.35, 0.80, 0.45), (0.40, 0.62, 1.0))
                for i in range(-6, 19):
                    x0, pts = i * 250, []
                    for k in range(9):
                        pts.append((x0 + k * 31.25, 880 + 46 * math.sin(k / 8.0 * math.pi)))
                    _line(c, pts, (0.03, 0.03, 0.04), 3)
                    for k, (px, py) in enumerate(pts[:-1]):
                        on = 0.65 + 0.35 * math.sin(t * 2.2 + i * 3 + k * 2.1)
                        c.arc(px, py + 7, 6, 0, 2 * math.pi); c.set_source_rgba(*cols[k % 4], 0.45 + 0.55 * on); c.fill()
                        fx.glow_dot(g, px, py + 7, 26, cols[k % 4], 0.5 * on)
            _fill_grad(c, 0, 1400, 0, 1900, [(0, 0.52, 0.57, 0.74), (0.3, 0.36, 0.41, 0.58), (1, 0.14, 0.17, 0.28)])
            c.rectangle(-3000, 1396, 9000, 1000); c.fill()                     # snowed-in sidewalk, kerb, the road
            _rect(c, -3000, 1500, 9000, 12, (0.26, 0.30, 0.44))
            c.save(); c.set_operator(cairo.OPERATOR_ADD)
            for i in range(9):                                                 # the windows' light on the snow
                sx = -1440 + i * 700
                lg = cairo.LinearGradient(0, 1398, 0, 1500)
                lg.add_color_stop_rgba(0, 1.0, 0.62, 0.28, 0.26); lg.add_color_stop_rgba(1, 1.0, 0.62, 0.28, 0)
                c.move_to(sx, 1398); c.line_to(sx + 420, 1398); c.line_to(sx + 470, 1500); c.line_to(sx - 50, 1500)
                c.close_path(); c.set_source(lg); c.fill()
            c.restore()
            for i in range(6):                                                 # caps on the streetlamps
                rr(c, -1100 + i * 1100 + 86, 777, 60, 11, 5); c.set_source_rgb(*white); c.fill()

    def light(self, F):
        super().light(F)
        if self.winter:
            with F.screen() as (c, g):
                snowfall(c, F.t, float(self.opt("snow", 1.0)), seed=self.seed + 3, cam_x=F.cam.at(F.t)[0])

    def ambience(self, dur):
        return [("wind", 0.10)] if self.winter else super().ambience(dur)


for _cls in (Park, Home, Diner, Hospital, Beach, Station, SeasonStreet):
    SETS[_cls.name] = _cls

# every option each place understands (film.validate checks the names and the values)
_OUT = ("time", "season", "rain", "snow")
HOSPITAL = {"x": 2560.0, "window": 1.0, "kid": 0.0, "arms": 0.0, "sign": 0.0, "door": 0.0}      # park option "hospital"
OPTIONS = {
    "park": _OUT + ("swing", "hospital"),
    "home": ("time", "season", "christmas", "tv", "toys", "lamp", "sofa_col", "bare", "table_fg"),
    "diner": ("time", "sign", "neon", "rain", "empty"),
    "hospital": ("time", "flatline", "monitor", "flowers", "blinds", "sill", "lamp", "dad", "dad_throw"),
    "street": ("sign", "neon", "bar_x", "rain", "car", "car_col", "steam_x", "season", "snow", "lights"),
    "beach": _OUT + ("yacht", "umbrella", "castle", "castle_x", "footprints"),
    "station": _OUT + ("train", "train_t"),
}
TIME_WORDS = TIMES + ("evening", "sunset", "morning", "noon")
SEASON_WORDS = SEASONS + ("snow", "fall", "spring")
TRAINS = ("arrive", "leave", "pass", "stand")


def problems(name, opts):
    """mistakes in a place's options (unknown option, time / season / train word): [] = fine"""
    if name not in OPTIONS:
        return []
    out = []
    for k in opts:
        if k != "name" and k not in OPTIONS[name]:
            out.append("set %s has no option %r (options: %s)" % (name, k, ", ".join(OPTIONS[name])))
    if "time" in opts and str(opts["time"]).lower() not in TIME_WORDS:
        out.append("set %s: time %r (want %s)" % (name, opts["time"], " | ".join(TIMES)))
    if "season" in opts and str(opts["season"]).lower() not in SEASON_WORDS:
        out.append("set %s: season %r (want %s)" % (name, opts["season"], " | ".join(SEASONS)))
    if name == "station" and opts.get("train") and str(opts["train"]) not in TRAINS:
        out.append("set station: train %r (want %s)" % (opts["train"], " | ".join(TRAINS)))
    tt = opts.get("train_t")
    if tt is not None and not (isinstance(tt, (list, tuple)) and len(tt) == 2 and all(isinstance(v, (int, float)) for v in tt)):
        out.append("set station: train_t wants [t0, t1] in seconds (shot time)")
    ho = opts.get("hospital")
    if name == "park" and isinstance(ho, dict):
        out += ["set park: hospital has no %r (%s)" % (k, ", ".join(HOSPITAL)) for k in ho if k not in HOSPITAL]
    if name == "hospital" and opts.get("flatline") is not None and not isinstance(opts["flatline"], (int, float)):
        out.append("set hospital: flatline must be a time in seconds (shot time)")
    return out
