"""anim.biz: business places for the BIZ format (owner 2026-12-21: "Grandpa shows his kid businesses: what if you
opened a car dealership, or any company"). One set, `lot`, with a `kind`:

- `cars`  a car dealership: glass showroom with a show car on a lit turntable and a sales desk inside (seats
          `desk` = the salesman, `client` = the buyer), the lot outside with shiny cars wearing price tags, bunting
          and a waving air dancer. Showroom x 0-1250, cars at x 1950 / 3050 / 4150 (1000 px long), dancer x 1400.
          People h 400-440 fit the cars.
- `wash`  a car wash: tunnel x 200-2000 with spinning brushes, water jets and foam, a car rolling through
          (`car_x` track), the queue of cars waiting outside (x 2700 / 3750), a price board.
- `coffee` a corner coffee shop: brick front x 150-1750, striped awning, warm window, espresso machine with
          steam, chalkboard menu, string lights; counter seat `stool1`-`stool3` inside the window line.

Floor y 1400 everywhere. Options (all kinds): `sign` (the business name on the roof / over the door, neon),
`neon` (its colour), `time` golden | day | night (night: searchlights over the dealership), `cars` (cars/wash: list
of {"x", "col", "price", "f"} or a count), `sold` (cars: [[t, car index], ...] - a red SOLD banner slams onto that
car with a boom), `price` (wash/coffee: the board text, e.g. "WASH $15"), `dancer` (x or false), `awning` (coffee:
colour name), `rich` (gold trim, a red carpet at the door), `car_x` (wash: the rolling car's x, a track).
"""
import math

import cairo

from .core import W, H, clamp, lerp, mixc, rand, noise, smoothstep, Track
from . import fx
from .rig import rr, GOLD
from .sets import Set, SETS, _fill_grad, _rect, _line, soft_shadow, neon_text, neon_color, CAR_COLS

KINDS = ("cars", "wash", "coffee")
CAR_S = 1.5          # cars next to h 400-480 people
TIMES = ("golden", "day", "night")
CAR_COLS_X = dict(CAR_COLS, silver=(0.62, 0.64, 0.68), green=(0.06, 0.30, 0.18), orange=(0.85, 0.36, 0.06),
                  yellow=(0.88, 0.70, 0.10))
OPTIONS = ("name", "kind", "sign", "neon", "time", "cars", "sold", "price", "dancer", "awning", "rich", "car_x")


def _font(c, size, bold=True, family="Poppins"):
    c.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)


def _text_c(c, s, x, y, size, col, a=1.0, family="Poppins"):
    _font(c, size, family=family)
    e = c.text_extents(s)
    c.move_to(x - e.x_advance / 2, y)
    c.set_source_rgba(col[0], col[1], col[2], a)
    c.show_text(s)
    return e.x_advance


def _car_body(c, s=1.0):
    """side view of a long sedan, nose to the right, wheels on y 0 (path only)"""
    c.move_to(-340 * s, -18 * s)
    c.curve_to(-345 * s, -80 * s, -320 * s, -112 * s, -250 * s, -120 * s)
    c.line_to(-175 * s, -126 * s)
    c.curve_to(-130 * s, -196 * s, -90 * s, -206 * s, 10 * s, -206 * s)
    c.curve_to(90 * s, -206 * s, 120 * s, -190 * s, 175 * s, -132 * s)
    c.curve_to(270 * s, -126 * s, 340 * s, -110 * s, 352 * s, -66 * s)
    c.curve_to(358 * s, -40 * s, 350 * s, -18 * s, 336 * s, -18 * s)
    c.close_path()


def car(c, g, x, floor, t, col="red", f=1, s=1.0, shine=True, seed=0.0, lights=True):
    """a shiny show car: deep paint with a sweeping highlight, chrome, tinted glass, rims, head + tail lights"""
    body = CAR_COLS_X.get(col, CAR_COLS_X["red"]) if isinstance(col, str) else tuple(col)
    c.save(); c.translate(x, floor - 8 * s); c.scale(f, 1)
    soft_shadow(c, 0, 10 * s, 360 * s, 22 * s, 0.6)
    _car_body(c, s)
    lg = cairo.LinearGradient(0, -210 * s, 0, 0)
    lg.add_color_stop_rgb(0, *[min(1.0, v * 1.7 + 0.12) for v in body])
    lg.add_color_stop_rgb(0.42, *body)
    lg.add_color_stop_rgb(0.62, *[min(1.0, v * 1.25 + 0.05) for v in body])
    lg.add_color_stop_rgb(1, *[v * 0.35 for v in body])
    c.set_source(lg); c.fill_preserve()
    if shine:                                     # a gleam that sweeps over the paint every few seconds
        c.save(); c.clip()
        ph = ((t + 3.7 * rand(int(seed * 7) + 3, 61.0)) % 3.4) / 3.4
        hx = lerp(-520, 520, ph) * s
        c.move_to(hx - 40 * s, -230 * s); c.line_to(hx + 30 * s, -230 * s); c.line_to(hx - 60 * s, 10 * s)
        c.line_to(hx - 130 * s, 10 * s); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.33); c.fill()
        c.restore()
    else:
        c.new_path()
    # glass
    c.move_to(-160 * s, -128 * s); c.curve_to(-120 * s, -190 * s, -86 * s, -196 * s, 8 * s, -196 * s)
    c.curve_to(84 * s, -196 * s, 112 * s, -182 * s, 160 * s, -132 * s); c.close_path()
    lg = cairo.LinearGradient(-160 * s, -196 * s, 160 * s, -128 * s)
    lg.add_color_stop_rgba(0, 0.30, 0.38, 0.50, 0.95); lg.add_color_stop_rgba(0.5, 0.06, 0.08, 0.12, 0.95)
    lg.add_color_stop_rgba(1, 0.22, 0.28, 0.38, 0.95)
    c.set_source(lg); c.fill()
    _line(c, [(-4 * s, -196 * s), (-4 * s, -128 * s)], body, 7 * s)                  # B pillar
    _line(c, [(-118 * s, -176 * s), (-60 * s, -136 * s)], (1, 1, 1), 5 * s, 0.35)    # glass glint
    # chrome: belt line, door seam, handle, bumpers
    _line(c, [(-330 * s, -64 * s), (346 * s, -64 * s)], (0.94, 0.94, 0.97), 4 * s, 0.9)
    _line(c, [(-2 * s, -124 * s), (-2 * s, -26 * s)], (0, 0, 0), 2 * s, 0.35)
    _line(c, [(40 * s, -104 * s), (74 * s, -104 * s)], (0.94, 0.94, 0.97), 5 * s, 0.9)
    _line(c, [(-120 * s, -104 * s), (-86 * s, -104 * s)], (0.94, 0.94, 0.97), 5 * s, 0.9)
    rr(c, 300 * s, -34 * s, 62 * s, 18 * s, 6 * s); c.set_source_rgb(0.85, 0.85, 0.9); c.fill()
    rr(c, -352 * s, -34 * s, 60 * s, 18 * s, 6 * s); c.set_source_rgb(0.85, 0.85, 0.9); c.fill()
    # wheels: tyre, rim with spokes that turn a little (the light plays on them)
    for wx in (-212 * s, 212 * s):
        c.arc(wx, -12 * s, 66 * s, math.pi, 2 * math.pi); c.set_source_rgb(0.02, 0.02, 0.02); c.fill()   # arch
        c.arc(wx, 0, 58 * s, 0, 2 * math.pi); c.set_source_rgb(0.03, 0.03, 0.035); c.fill()
        rg = cairo.RadialGradient(wx - 8 * s, -8 * s, 4 * s, wx, 0, 34 * s)
        rg.add_color_stop_rgb(0, 0.98, 0.98, 1.0); rg.add_color_stop_rgb(1, 0.55, 0.56, 0.60)
        c.arc(wx, 0, 34 * s, 0, 2 * math.pi); c.set_source(rg); c.fill()
        for k in range(5):
            a = k * 2 * math.pi / 5 + 0.2 * seed
            _line(c, [(wx, 0), (wx + 30 * s * math.cos(a), 30 * s * math.sin(a))], (0.35, 0.36, 0.40), 5 * s)
        c.arc(wx, 0, 8 * s, 0, 2 * math.pi); c.set_source_rgb(0.85, 0.85, 0.9); c.fill()
    c.restore()
    if lights and g is not None:
        hx = x + f * 340 * s
        fx.glow_dot(g, hx, floor - 70 * s, 70 * s, (1.0, 0.95, 0.8), 0.55)
        fx.glow_dot(g, x - f * 336 * s, floor - 72 * s, 40 * s, (1.0, 0.1, 0.08), 0.45)
    c.save()
    c.arc(x + f * 338 * s, floor - 74 * s, 9 * s, 0, 2 * math.pi); c.set_source_rgb(1.0, 0.96, 0.85); c.fill()
    c.arc(x - f * 336 * s, floor - 76 * s, 8 * s, 0, 2 * math.pi); c.set_source_rgb(0.9, 0.1, 0.08); c.fill()
    c.restore()


def price_tag(c, x, y, text, s=1.0, rot=-0.06, a=1.0):
    """a bright yellow window price sticker"""
    if not text:
        return
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    _font(c, 34)
    w = c.text_extents(text).x_advance + 34
    rr(c, -w / 2, -30, w, 54, 8); c.set_source_rgba(1.0, 0.86, 0.12, a); c.fill()
    rr(c, -w / 2 + 4, -26, w - 8, 46, 6); c.set_source_rgba(0.1, 0.08, 0.02, 0.6 * a); c.set_line_width(2); c.stroke()
    _text_c(c, text, 0, 10, 34, (0.08, 0.06, 0.02), a)
    c.restore()


def sold_banner(c, g, x, y, k, s=1.0):
    """the red SOLD banner slapped across a car: k = 0..1 since the slam (overshoot pop, then settles)"""
    if k <= 0:
        return
    pop = 1.0 + 0.6 * math.exp(-k * 9.0) * math.cos(k * 18.0) if k < 1 else 1.0
    sc = s * (2.2 - 1.2 * smoothstep(0, 0.12, k)) * pop
    c.save(); c.translate(x, y); c.rotate(-0.18); c.scale(sc, sc)
    rr(c, -170, -50, 340, 100, 10); c.set_source_rgb(0.80, 0.05, 0.06); c.fill()
    rr(c, -160, -40, 320, 80, 7); c.set_source_rgb(1, 1, 1); c.set_line_width(5); c.stroke()
    _text_c(c, "SOLD", 0, 26, 74, (1, 1, 1), family="Anton")
    c.restore()
    if g is not None:
        fx.glow_dot(g, x, y, 220 * s, (1.0, 0.2, 0.15), 0.5 * max(0.0, 1.0 - k))


def air_dancer(c, t, x, floor, h=520, col=(0.95, 0.18, 0.12), seed=0.0):
    """the inflatable tube man: a fan at the bottom, a body that bends and whips, arms flailing"""
    rr(c, x - 50, floor - 60, 100, 60, 8); c.set_source_rgb(0.18, 0.18, 0.2); c.fill()
    segs = 14
    pts = []
    ang = -math.pi / 2
    px, py = x, floor - 60
    for i in range(segs + 1):
        u = i / segs
        bend = 0.55 * math.sin(t * 3.1 + u * 4.0 + seed) + 0.35 * (noise(t * 1.7 + u * 2.0, seed + 5) - 0.5) * 2
        fold = 1.4 * max(0.0, math.sin(t * 0.9 + seed) - 0.75) * u        # now and then he folds over
        a = ang + (bend + fold) * u * 0.9
        pts.append((px, py))
        px += math.cos(a) * h / segs
        py += math.sin(a) * h / segs
    for wdt, cc in ((64, tuple(v * 0.75 for v in col)), (50, col)):
        c.new_path(); c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.set_line_width(wdt); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_source_rgb(*cc); c.stroke()
    # arms from the shoulders
    sx, sy = pts[int(segs * 0.72)]
    for side in (-1, 1):
        c.new_path(); c.move_to(sx, sy)
        for k in range(1, 7):
            ph = t * 6.0 + k * 0.7 + side * 1.3 + seed
            c.line_to(sx + side * k * 30 + 26 * math.sin(ph), sy - k * 10 + 40 * math.sin(ph * 0.8 + side))
        c.set_line_width(24); c.set_source_rgb(*col); c.stroke()
    # a grinning face on the head
    hx, hy = pts[-1]
    c.arc(hx - 10, hy + 22, 6, 0, 2 * math.pi); c.arc(hx + 12, hy + 22, 6, 0, 2 * math.pi)
    c.set_source_rgb(0, 0, 0); c.fill()
    c.arc(hx, hy + 34, 16, 0.15 * math.pi, 0.85 * math.pi); c.set_line_width(4); c.stroke()
    c.set_line_cap(cairo.LINE_CAP_BUTT)


def bunting(c, t, x0, x1, y, sag=70, n=None, seed=0.0, cols=None):
    """a string of triangle pennants that flutter"""
    cols = cols or [(0.9, 0.12, 0.12), (1.0, 0.85, 0.2), (0.15, 0.35, 0.85), (1, 1, 1)]
    n = n or max(4, int((x1 - x0) / 46))
    _line(c, [(x0 + (x1 - x0) * u / 20, y + sag * 4 * (u / 20) * (1 - u / 20)) for u in range(21)], (0.15, 0.15, 0.15), 2.5)
    for i in range(n):
        u = (i + 0.5) / n
        px = lerp(x0, x1, u)
        py = y + sag * 4 * u * (1 - u)
        fl = 10 * math.sin(t * 7.0 + i * 1.3 + seed)
        c.move_to(px - 16, py); c.line_to(px + 16, py); c.line_to(px + fl * 0.6, py + 42 + abs(fl) * 0.3); c.close_path()
        cc = cols[i % len(cols)]
        c.set_source_rgb(*cc); c.fill()


def sign(c, g, x, y, text, size, col, t, tm, seed=0.0):
    """the business name: neon tubes, on a dark lit plate in daylight (bare neon is invisible in the sun)"""
    if tm == "day":
        _font(c, size)
        w = c.text_extents(text).x_advance
        rr(c, x - w / 2 - 40, y - size * 0.95, w + 80, size * 1.3, 14); c.set_source_rgb(0.07, 0.07, 0.09); c.fill()
        _text_c(c, text, x, y, size, col)
    return neon_text(c, g, x, y, text, size, col, t, seed=seed, flicker=False)


def _sky(F, tm, seed=0.0):
    t = F.t
    with F.screen() as (c, g):
        if tm == "night":
            _fill_grad(c, 0, 0, 0, H, [(0, 0.02, 0.02, 0.06), (0.6, 0.06, 0.05, 0.13), (1, 0.16, 0.09, 0.16)])
        elif tm == "day":
            _fill_grad(c, 0, 0, 0, H, [(0, 0.22, 0.50, 0.86), (0.6, 0.55, 0.76, 0.95), (1, 0.92, 0.90, 0.86)])
        else:
            _fill_grad(c, 0, 0, 0, H, [(0, 0.20, 0.16, 0.38), (0.45, 0.86, 0.42, 0.30), (0.75, 1.0, 0.68, 0.36),
                                       (1, 1.0, 0.86, 0.58)])
        c.paint()
    with F.layer(0.12) as (c, g):
        if tm == "night":
            fx.stars(c, g, t, -1500, -600, 3500, 700, n=110, seed=3.0)
        elif tm == "golden":
            fx.sun(c, g, 1500, 860, 90, col=(1.0, 0.62, 0.28))
        else:
            fx.sun(c, g, 2300, 200, 70, col=(1.0, 0.95, 0.80), rings=False)
    with F.layer(0.25) as (c, g):
        top = (1.0, 0.80, 0.62) if tm == "golden" else ((0.95, 0.96, 1.0) if tm == "day" else (0.25, 0.22, 0.35))
        bot = (0.70, 0.40, 0.42) if tm == "golden" else ((0.70, 0.76, 0.86) if tm == "day" else (0.10, 0.08, 0.15))
        fx.cloud_band(c, -1500, 3800, 520, 130, t, seed=seed + 2, top=top, bottom=bot, a=0.55, drift=8, lumps=9)
    with F.layer(0.4) as (c, g):
        sil = {"night": (0.05, 0.05, 0.10), "day": (0.52, 0.60, 0.72), "golden": (0.36, 0.22, 0.30)}[tm]
        for i in range(26):
            bx = -1400 + i * 210
            bh = 260 + 420 * rand(i, 70.0 + seed)
            _rect(c, bx, 1300 - bh, 190, bh + 300, sil)
            if tm == "night":
                for k in range(int(bh // 46)):
                    if rand(i * 17 + k, 71.0) > 0.7:
                        _rect(c, bx + 24 + 52 * (k % 3), 1300 - bh + 22 + k * 40, 16, 20, (1, 0.8, 0.5), 0.4)
            elif tm == "golden":
                _rect(c, bx + 150, 1300 - bh, 40, bh, (1.0, 0.6, 0.35), 0.18)          # sun-lit edges


def _ground(c, tm, kind):
    if kind == "coffee":
        _fill_grad(c, 0, 1400, 0, 2100, [(0, 0.42, 0.38, 0.36), (0.1, 0.30, 0.27, 0.26), (1, 0.08, 0.07, 0.07)])
        c.rectangle(-1600, 1400, 6400, 700); c.fill()
        for i in range(-20, 60):
            _line(c, [(i * 140, 1400), (i * 140 - 60, 1520)], (0, 0, 0), 2, 0.2)
        _rect(c, -1600, 1520, 6400, 14, (0.55, 0.52, 0.48))
    else:
        base = {"night": (0.10, 0.10, 0.12), "day": (0.36, 0.36, 0.38), "golden": (0.30, 0.25, 0.26)}[tm]
        _fill_grad(c, 0, 1400, 0, 2100, [(0, *[min(1, v * 1.25) for v in base]), (0.3, *base), (1, *[v * 0.3 for v in base])])
        c.rectangle(-1600, 1400, 6400, 700); c.fill()
        for i in range(-8, 30):                           # parking bays
            _line(c, [(i * 380 + 1380, 1410), (i * 380 + 1300, 1560)], (0.95, 0.95, 0.9), 6, 0.55)
    if tm == "golden":
        c.save(); c.set_operator(cairo.OPERATOR_ADD)
        lg = cairo.LinearGradient(0, 1400, 0, 1700)
        lg.add_color_stop_rgba(0, 1.0, 0.55, 0.25, 0.18); lg.add_color_stop_rgba(1, 1.0, 0.55, 0.25, 0)
        c.set_source(lg); c.rectangle(-1600, 1400, 6400, 300); c.fill(); c.restore()


class Lot(Set):
    """a business: car dealership (cars), car wash (wash) or coffee shop (coffee) - see the module text"""
    name = "lot"
    floor = 1400.0

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.kind = self.opt("kind", "cars")
        if self.kind not in KINDS:
            raise ValueError("kind %r (have %s)" % (self.kind, ", ".join(KINDS)))
        self.tm = self.opt("time", "golden")
        if self.tm not in TIMES:
            raise ValueError("time %r (have %s)" % (self.tm, ", ".join(TIMES)))
        self.grade = {"night": "night", "day": "warm", "golden": "warm"}[self.tm]
        self.neon = neon_color(self.opt("neon", "gold" if self.kind == "cars" else ("teal" if self.kind == "wash" else "pink")))
        cars = self.opt("cars")
        if self.kind == "cars":
            dflt = [{"x": 1950, "col": "red", "price": "$18,900"}, {"x": 3050, "col": "white", "price": "$24,500"},
                    {"x": 4150, "col": "blue", "price": "$12,990"}]
        elif self.kind == "wash":
            dflt = [{"x": 2700, "col": "silver", "f": -1}, {"x": 3750, "col": "black", "f": -1}]
        else:
            dflt = []
        if isinstance(cars, (int, float)) and not isinstance(cars, bool):
            dflt = dflt[:int(cars)]
        elif isinstance(cars, list):
            dflt = cars
        self.cars = dflt
        self.sold = [(float(a), int(b)) for a, b in (self.opt("sold") or [])]
        for _, i in self.sold:
            if not 0 <= i < len(self.cars):
                raise ValueError("sold car %d (there are %d cars)" % (i, len(self.cars)))
        self.car_x = Track.of(self.opt("car_x", [[0, 800], [8, 1400]]))

    # ------------------------------------------------------------ seats
    def seats(self):
        if self.kind == "cars":
            return {"desk": {"seat": [850, 1262], "desk": [960, 1192]}, "client": {"seat": [1180, 1262]}}
        if self.kind == "coffee":
            return {"stool%d" % (i + 1): {"seat": [520 + 260 * i, 1188]} for i in range(3)}
        return {}

    def sounds(self, dur):
        out = super().sounds(dur)
        for t, _ in self.sold:
            if 0 <= t <= dur:
                out += [(t, "boom", 0.32), (t + 0.05, "sparkle", 0.3)]
        return out

    # ------------------------------------------------------------ painting
    def back(self, F):
        t = F.t
        _sky(F, self.tm, seed=self.seed % 7)
        with F.layer(1.0) as (c, g):
            _ground(c, self.tm, self.kind)
            getattr(self, "_back_" + self.kind)(c, g, t)
            if self.kind == "cars":
                for i, cd in enumerate(self.cars):
                    self._lot_car(c, g, t, i, cd)
            elif self.kind == "wash":
                for i, cd in enumerate(self.cars):
                    car(c, g, float(cd.get("x", 2450)), 1400, t, cd.get("col", "silver"), int(cd.get("f", -1)), CAR_S, seed=i)

    def front(self, F):
        t = F.t
        with F.layer(1.0) as (c, g):
            if self.kind == "cars":
                # the sales desk (glass top, chrome legs, a contract and a set of keys)
                _rect(c, 820, 1196, 380, 14, (0.85, 0.92, 0.98), 0.75)
                _line(c, [(840, 1210), (840, 1400)], (0.8, 0.8, 0.85), 6)
                _line(c, [(1180, 1210), (1180, 1400)], (0.8, 0.8, 0.85), 6)
                _rect(c, 960, 1186, 90, 10, (0.97, 0.96, 0.92))
                c.arc(1080, 1190, 8, 0, 2 * math.pi); c.set_source_rgb(*GOLD); c.fill()
            elif self.kind == "wash":
                self._wash_front(c, g, t)
            else:
                self._coffee_front(c, g, t)

    def light(self, F):
        t = F.t
        with F.layer(1.0) as (c, g):
            if self.tm == "night" and self.kind == "cars":
                for i, bx in enumerate((300, 3000)):          # searchlights sweeping the sky
                    ang = 0.45 * math.sin(t * 0.7 + i * 2.1)
                    fx.light_cone(c, g, bx, 1380, 30, 420, 1500, col=(0.85, 0.9, 1.0), a=0.22, angle=ang + math.pi)
            if self.kind == "wash":
                fx.dust(c, t, 300, 800, 1900, 1380, n=40, a=0.3, seed=21)
            if self.tm == "golden":
                fx.dust(c, t, -200, 600, 3600, 1380, n=26, a=0.22, seed=22)

    # ------------------------------------------------------------ car dealership
    def _back_cars(self, c, g, t):
        rich = bool(self.opt("rich", True))
        # showroom box: roof fascia with the name, floor-to-ceiling glass
        _rect(c, -60, 560, 1360, 120, (0.10, 0.10, 0.12))
        _line(c, [(-60, 680), (1300, 680)], GOLD if rich else (0.7, 0.7, 0.75), 5, 0.9)
        on, w = sign(c, g, 620, 650, str(self.opt("sign", "MOTORS")), 82, self.neon, t, self.tm, seed=5.0)
        fx.room_light(c, 620, 640, 560, self.neon, 0.08 * on)
        # inside: warm showroom light, glossy floor, the show car on a turntable under spots
        _fill_grad(c, 0, 690, 0, 1400, [(0, 0.95, 0.86, 0.70), (0.6, 0.80, 0.66, 0.50), (1, 0.55, 0.42, 0.30)])
        c.rectangle(-40, 690, 1320, 710); c.fill()
        _fill_grad(c, 0, 1300, 0, 1400, [(0, 0.85, 0.80, 0.74), (1, 0.62, 0.55, 0.48)])
        c.rectangle(-40, 1300, 1320, 100); c.fill()
        for k in range(3):                                    # spots from the ceiling
            sx = 160 + k * 230
            fx.light_cone(c, g, sx, 700, 30, 260, 640, col=(1.0, 0.92, 0.75), a=0.16, angle=(k - 1) * 0.18)
        c.save(); c.translate(400, 1372); c.scale(1, 0.16)
        c.arc(0, 0, 400, 0, 2 * math.pi); c.set_source_rgb(0.25, 0.22, 0.24); c.fill()
        c.arc(0, 0, 380, 0, 2 * math.pi); c.set_source_rgba(1, 0.85, 0.5, 0.3); c.set_line_width(14); c.stroke()
        c.restore()
        car(c, g, 380, 1368, t, self.opt("show_col", "gold"), 1, 1.2, seed=9)
        # the glass: mullions + diagonal reflections
        for k in range(7):
            _rect(c, -40 + k * 215, 690, 14, 710, (0.16, 0.16, 0.18))
        c.save(); c.rectangle(-40, 690, 1320, 710); c.clip()
        for k in range(5):
            x0 = -200 + k * 330 + 40 * math.sin(t * 0.3)
            c.move_to(x0, 690); c.line_to(x0 + 90, 690); c.line_to(x0 - 280, 1400); c.line_to(x0 - 370, 1400); c.close_path()
            c.set_source_rgba(1, 1, 1, 0.06); c.fill()
        c.restore()
        # the deal poster hung inside the glass
        rr(c, 900, 760, 300, 180, 6); c.set_source_rgb(0.12, 0.12, 0.14); c.fill()
        _text_c(c, "0% DOWN", 1050, 845, 46, (1.0, 0.85, 0.2), family="Anton")
        _text_c(c, "DRIVE TODAY", 1050, 905, 34, (1, 1, 1), family="Anton")
        _rect(c, -60, 1392, 1360, 10, (0.18, 0.18, 0.2))
        if rich:                                              # red carpet to the door
            _rect(c, 1080, 1400, 200, 30, (0.6, 0.04, 0.06))
        # bunting over the lot + poles
        for px in (1350, 2500, 3600, 4700):
            _line(c, [(px, 1400), (px, 700)], (0.75, 0.76, 0.80), 10)
            c.arc(px, 696, 12, 0, 2 * math.pi); c.set_source_rgb(*GOLD); c.fill()
        for a, b in ((1350, 2500), (2500, 3600), (3600, 4700)):
            bunting(c, t, a, b, 712, seed=a * 0.01)
        dx = self.opt("dancer", 1400)
        if dx is not False and dx is not None:
            air_dancer(c, t, float(dx), 1400, seed=1.0)

    def _lot_car(self, c, g, t, i, cd):
        x = float(cd.get("x", 1950 + 1100 * i))
        f = int(cd.get("f", -1))
        car(c, g, x, 1400, t, cd.get("col", "red"), f, CAR_S, seed=i, lights=self.tm != "day")
        price_tag(c, x - f * 10, 1400 - 8 - 125 * CAR_S, str(cd.get("price", "")), 1.2)
        for st, idx in self.sold:
            if idx == i and t >= st:
                sold_banner(c, g, x, 1400 - 150 * CAR_S, clamp((t - st) / 1.0, 0.0, 1.0) if t - st < 1.0 else 1.0)

    # ------------------------------------------------------------ car wash
    def _back_wash(self, c, g, t):
        # the tunnel building
        _rect(c, 150, 600, 1900, 800, (0.82, 0.84, 0.88) if self.tm != "night" else (0.20, 0.22, 0.26))
        _rect(c, 150, 600, 1900, 90, (0.10, 0.36, 0.72))
        for k in range(10):
            _rect(c, 150 + k * 190, 600, 95, 90, (1, 1, 1), 0.85)            # striped fascia
        on, w = sign(c, g, 1100, 560, str(self.opt("sign", "CAR WASH")), 96, self.neon, t, self.tm, seed=6.0)
        fx.room_light(c, 1100, 540, 600, self.neon, 0.08 * on)
        # the open tunnel: dark inside, blue light
        _fill_grad(c, 0, 720, 0, 1400, [(0, 0.05, 0.12, 0.22), (1, 0.10, 0.22, 0.36)])
        c.rectangle(300, 720, 1600, 680); c.fill()
        # the car rolling through
        cx = float(self.car_x(t))
        car(c, g, cx, 1400, t, self.opt("wash_col", "red"), 1, 1.3, seed=4, shine=True)
        # foam on the car
        for k in range(30):
            fxp = cx - 300 + 600 * rand(k, 80.0)
            fyp = 1240 + 120 * rand(k, 81.0) - 60 * math.sin(fxp * 0.01)
            r = 14 + 16 * rand(k, 82.0)
            c.arc(fxp, fyp, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.7); c.fill()
        # water jets from the top bar
        _rect(c, 300, 740, 1600, 26, (0.55, 0.58, 0.62))
        for k in range(14):
            jx = 360 + k * 110
            for d in range(8):
                ph = (t * 2.6 + d / 8 + rand(k, 83.0)) % 1.0
                _line(c, [(jx + 6 * math.sin(d), 770 + ph * 520), (jx + 6 * math.sin(d), 800 + ph * 520)],
                      (0.75, 0.9, 1.0), 3, 0.5 * (1 - ph))

    def _wash_front(self, c, g, t):
        # spinning brushes in the tunnel mouth (vertical, coloured stripes that roll)
        for bi, bx in enumerate((820, 1420)):
            c.save(); rr(c, bx - 70, 820, 140, 560, 40); c.clip()
            for k in range(-2, 16):
                y = 820 + ((k * 46 + t * 380 * (1 if bi else -1)) % 828) - 46
                col = (0.15, 0.45, 0.95) if k % 2 else (0.95, 0.2, 0.25)
                _rect(c, bx - 70, y, 140, 30, col, 0.85)
            c.restore()
            _line(c, [(bx, 790), (bx, 820)], (0.5, 0.5, 0.55), 10)
        # the price board by the entrance
        _rect(c, 2120, 900, 300, 220, (0.08, 0.08, 0.1))
        _line(c, [(2270, 1120), (2270, 1400)], (0.3, 0.3, 0.32), 12)
        _text_c(c, str(self.opt("price", "WASH $15")), 2270, 1010, 52, (1.0, 0.85, 0.2), family="Anton")
        _text_c(c, "OPEN 7 DAYS", 2270, 1080, 30, (1, 1, 1), family="Anton")
        # spray mist in the mouth
        for k in range(26):
            ph = (t * 0.8 + rand(k, 85.0)) % 1.0
            c.arc(300 + 1600 * rand(k, 86.0), 1380 - 500 * ph, 4 + 8 * ph, 0, 2 * math.pi)
            c.set_source_rgba(0.85, 0.95, 1.0, 0.25 * (1 - ph)); c.fill()

    # ------------------------------------------------------------ coffee shop
    def _back_coffee(self, c, g, t):
        # brick front
        _rect(c, 100, 420, 1700, 980, (0.42, 0.18, 0.12))
        for r in range(26):
            for k in range(30):
                bx = 100 + k * 60 + (30 if r % 2 else 0)
                _rect(c, bx, 420 + r * 38, 56, 34, (0.50, 0.22, 0.15) if rand(r * 40 + k, 90.0) > 0.5 else (0.46, 0.20, 0.13))
        # the big window with the warm room inside
        _fill_grad(c, 0, 760, 0, 1400, [(0, 1.0, 0.82, 0.55), (1, 0.70, 0.45, 0.25)])
        c.rectangle(240, 760, 1420, 640); c.fill()
        # back shelf with jars + the espresso machine and its steam
        _rect(c, 260, 900, 1380, 14, (0.35, 0.22, 0.12))
        for k in range(18):
            rr(c, 290 + k * 75, 846, 46, 54, 6); c.set_source_rgba(0.35, 0.20, 0.10, 0.85); c.fill()
        rr(c, 1260, 1000, 260, 180, 14); c.set_source_rgb(0.72, 0.74, 0.78); c.fill()
        _rect(c, 1280, 1020, 220, 40, (0.2, 0.2, 0.22))
        fx.smoke(c, t, (1330, 1000), rate=4.0, life=2.2, rise=180, spread=18, size=22, a=0.25, seed=3.0, wind=6)
        fx.smoke(c, t, (1460, 1000), rate=3.0, life=2.0, rise=160, spread=16, size=20, a=0.2, seed=4.0, wind=5)
        # chalkboard menu
        rr(c, 300, 960, 300, 200, 6); c.set_source_rgb(0.10, 0.12, 0.11); c.fill()
        _text_c(c, "MENU", 450, 1010, 36, (1, 1, 1), 0.9, family="Anton")
        _text_c(c, str(self.opt("price", "LATTE $5")), 450, 1080, 40, (1.0, 0.85, 0.3), family="Anton")
        _text_c(c, "CROISSANT $3", 450, 1130, 28, (1, 1, 1), 0.8, family="Anton")
        # pendant lamps inside
        for k in range(4):
            lx = 420 + k * 330
            _line(c, [(lx, 760), (lx, 830)], (0.1, 0.1, 0.1), 3)
            c.arc(lx, 840, 26, math.pi, 2 * math.pi); c.set_source_rgb(0.15, 0.12, 0.1); c.fill()
            fx.glow_dot(g, lx, 850, 120, (1.0, 0.75, 0.4), 0.6)
        # window frame
        for k in range(4):
            _rect(c, 240 + k * 473, 760, 14, 640, (0.12, 0.08, 0.06))
        _rect(c, 230, 750, 1440, 16, (0.12, 0.08, 0.06))
        _rect(c, 300, 1196, 1300, 18, (0.40, 0.26, 0.14))
        _rect(c, 320, 1214, 1260, 186, (0.26, 0.16, 0.09))
        for k in range(3):
            cx = 560 + 260 * k
            rr(c, cx, 1150, 34, 46, 6); c.set_source_rgb(0.97, 0.95, 0.9); c.fill()
            fx.smoke(c, t, (cx + 17, 1146), rate=2.0, life=1.6, rise=60, spread=6, size=8, a=0.18, seed=k + 6.0)
        # bar stools in front of the counter (chrome post, red seat)
        for sx in (520, 780, 1040):
            _line(c, [(sx, 1210), (sx, 1400)], (0.78, 0.78, 0.82), 8)
            _line(c, [(sx - 40, 1330), (sx + 40, 1330)], (0.78, 0.78, 0.82), 5)
            c.save(); c.translate(sx, 1398); c.scale(1, 0.25); c.arc(0, 0, 46, 0, 2 * math.pi); c.set_source_rgb(0.6, 0.6, 0.64); c.fill(); c.restore()
            rr(c, sx - 52, 1194, 104, 24, 11); c.set_source_rgb(0.72, 0.10, 0.10); c.fill()
        # the sign over the awning
        on, w = sign(c, g, 950, 520, str(self.opt("sign", "MILO'S COFFEE")), 84, self.neon, t, self.tm, seed=8.0)
        fx.room_light(c, 950, 500, 520, self.neon, 0.07 * on)
        # string lights across the front
        for k in range(26):
            u = k / 25
            lx, ly = lerp(80, 1820, u), 590 + 60 * 4 * u * (1 - u)
            tw = 0.7 + 0.3 * math.sin(t * 3 + k)
            c.arc(lx, ly, 7, 0, 2 * math.pi); c.set_source_rgba(1.0, 0.85, 0.5, tw); c.fill()
            fx.glow_dot(g, lx, ly, 30, (1.0, 0.8, 0.45), 0.5 * tw)

    def _coffee_front(self, c, g, t):
        # striped awning over the window
        aw = neon_color(self.opt("awning", "red"))
        for k in range(18):
            x0 = 150 + k * 92
            c.move_to(x0, 690); c.line_to(x0 + 92, 690); c.line_to(x0 + 104, 760); c.line_to(x0 - 4, 760); c.close_path()
            c.set_source_rgb(*(aw if k % 2 else (0.97, 0.95, 0.9))); c.fill()
        for k in range(18):
            c.arc(150 + k * 92 + 50, 760, 46, 0, math.pi)
            c.set_source_rgb(*(aw if k % 2 else (0.97, 0.95, 0.9))); c.fill()


SETS["lot"] = Lot
