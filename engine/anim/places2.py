"""anim.places2: four more story places (owner 2026-12-21: "legyen nagyon sok helyszín").

  school    a school auditorium: the stage with red curtains and a spotlight, the kid on stage, the front row of
            folding seats in the foreground, one seat RESERVED and empty ("empty": seat index, "spot": 0..1 track)
  car       a car at night seen through the passenger door: dashboard glow, the wheel, the city sliding past the
            window, rain on the glass, wipers ("driver", "back" seats; "phone": a glowing phone on the dash)
  cemetery  a quiet cemetery: headstones, an old oak, an iron fence, fog, a fresh grave with flowers ("flowers")
  rooftop   a city rooftop: the skyline, a water tower, string lights, two deck chairs ("chair1", "chair2")

Same shared options as anim.places ("time", "season", "rain") where they make sense. Registered in sets.SETS.
"""
import math

import cairo

from .core import clamp, lerp, mixc, rand, noise, Track
from . import fx
from .rig import rr
from .acts import car_motion, wheel_point, WHEEL
from .sets import Set, SETS, _fill_grad, _rect, _line, soft_shadow
from .places import Outdoor, sky, skyline, tree, lit, lamp_post, ground_fill, norm_time, OPTIONS


# ------------------------------------------------------------------ school auditorium
class School(Set):
    """the school play: stage (x 700..2300, top y 1230) with curtains and a spotlight; the front row of seats in
    the foreground: seats seat1..seat4 at x 140 / 400 / 660 / 920 (sitter pelvis y 1300). "empty": 2 = seat 2 has
    a RESERVED card and nobody in it. "spot": 0..1 (track) = the spotlight on the stage."""
    name = "school"
    grade = "warm"
    floor = 1400.0
    STAGE = (700.0, 2300.0, 1230.0)
    SEATS = (140.0, 400.0, 660.0, 920.0)

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.spot = Track.of(self.opt("spot", 1.0))
        self.empty = self.opt("empty")

    def ground(self, x, t=None):
        x0, x1, y = self.STAGE
        return y if x0 + 30 <= x <= x1 else self.floor

    def seats(self):
        return {"seat%d" % (i + 1): {"seat": [x, 1300], "f": 1} for i, x in enumerate(self.SEATS)}

    def back(self, F):
        t = F.t
        sp = float(self.spot(t))
        x0, x1, sy = self.STAGE
        with F.layer(0.8) as (c, g):
            _fill_grad(c, 0, -600, 0, 1400, [(0, 0.03, 0.025, 0.04), (1, 0.08, 0.05, 0.06)])
            c.rectangle(-2500, -600, 6000, 2100); c.fill()
            # wall lamps
            for wx in (-900, -300, 300):
                c.arc(wx, 700, 26, 0, 2 * math.pi); c.set_source_rgb(1.0, 0.8, 0.5); c.fill()
                fx.glow_dot(g, wx, 700, 120, (1.0, 0.7, 0.4), 0.5)
        with F.layer(0.92) as (c, g):
            # proscenium + curtains
            _rect(c, x0 - 60, -300, x1 - x0 + 120, 260, (0.30, 0.04, 0.05))
            c.rectangle(x0 - 60, -40, x1 - x0 + 120, 14); c.set_source_rgb(0.85, 0.65, 0.3); c.fill()
            # back wall of the stage (a painted backdrop: a starry night the kids made)
            _fill_grad(c, 0, -30, 0, sy, [(0, 0.06, 0.08, 0.20), (1, 0.14, 0.12, 0.26)])
            c.rectangle(x0 + 120, -30, x1 - x0 - 240, sy + 30); c.fill()
            for i in range(30):
                c.arc(x0 + 160 + rand(i, 2) * (x1 - x0 - 320), 40 + rand(i, 3) * 700, 4 + 4 * rand(i, 4), 0, 2 * math.pi)
                c.set_source_rgba(1, 0.95, 0.6, 0.5 + 0.4 * noise(t + i, 1)); c.fill()
            c.arc(x1 - 420, 220, 90, 0, 2 * math.pi); c.set_source_rgb(0.98, 0.92, 0.65); c.fill()
            c.arc(x1 - 385, 200, 80, 0, 2 * math.pi); c.set_source_rgb(0.08, 0.09, 0.22); c.fill()
            # paper house + tree props
            _poly = lambda pts: (c.move_to(*pts[0]), [c.line_to(*p) for p in pts[1:]], c.close_path())
            _poly([(x0 + 260, sy), (x0 + 260, sy - 220), (x0 + 380, sy - 330), (x0 + 500, sy - 220), (x0 + 500, sy)])
            c.set_source_rgb(0.75, 0.55, 0.35); c.fill()
            _rect(c, x0 + 350, sy - 120, 60, 120, (0.3, 0.2, 0.12))
            for side in (-1, 1):
                cx = x0 if side < 0 else x1
                for k in range(7):
                    fold = 40 * math.sin(k * 1.3 + 0.3 * noise(t * 0.3, k))
                    c.move_to(cx - side * (k * 34), -40)
                    c.curve_to(cx - side * (k * 34 + fold), 400, cx - side * (k * 34 - fold), 900, cx - side * (k * 38), sy)
                    c.line_to(cx - side * (k * 38 + 34), sy)
                    c.curve_to(cx - side * (k * 34 + 34 - fold), 900, cx - side * (k * 34 + 34 + fold), 400, cx - side * (k * 34 + 34), -40)
                    c.close_path()
                    shade = 0.32 + 0.12 * (k % 2)
                    c.set_source_rgb(shade, 0.03, 0.05); c.fill()
            # the stage floor
            _fill_grad(c, 0, sy, 0, sy + 170, [(0, 0.36, 0.22, 0.12), (1, 0.16, 0.09, 0.05)])
            c.rectangle(x0 - 60, sy, x1 - x0 + 120, 170); c.fill()
            c.rectangle(x0 - 60, sy, x1 - x0 + 120, 6); c.set_source_rgba(1, 0.8, 0.5, 0.5); c.fill()
            # footlights
            for k in range(12):
                fx_ = x0 + 40 + k * (x1 - x0 - 80) / 11
                c.arc(fx_, sy + 14, 8, 0, 2 * math.pi); c.set_source_rgb(1, 0.85, 0.5); c.fill()
                fx.glow_dot(g, fx_, sy + 8, 40, (1.0, 0.8, 0.45), 0.5)
        with F.layer(1.0) as (c, g):
            _fill_grad(c, 0, 1400, 0, 2200, [(0, 0.10, 0.06, 0.05), (1, 0.02, 0.015, 0.01)])
            c.rectangle(-2500, 1400, 6000, 800); c.fill()
            _rect(c, x0 - 60, sy + 170, x1 - x0 + 120, 1400 - sy - 170, (0.08, 0.04, 0.03))
            if sp > 0.01:
                mx = (x0 + x1) / 2 + 60
                fx.light_cone(c, g, mx, -300, 60, 520, sy + 300, col=(1.0, 0.95, 0.8), a=0.20 * sp, bloom=0.9)
                fx.light_pool(c, mx, sy + 10, 300, 40, col=(1.0, 0.95, 0.8), a=0.5 * sp)

    def front(self, F):
        """the front row of folding seats (backs to us) - the empty one with its RESERVED card"""
        t = F.t
        with F.layer(1.0) as (c, g):
            for i, x in enumerate(self.SEATS):
                # seat back faces the stage (to the right), seen from the side
                rr(c, x - 70, 1300, 150, 30, 6); c.set_source_rgb(0.40, 0.06, 0.06); c.fill()
                rr(c, x + 60, 1150, 28, 180, 8); c.set_source_rgb(0.45, 0.07, 0.07); c.fill()
                _rect(c, x - 10, 1330, 14, 70, (0.12, 0.12, 0.13))
                if self.empty is not None and int(self.empty) == i + 1:
                    c.save(); c.translate(x + 74, 1190); c.rotate(-0.05)
                    rr(c, -46, -28, 92, 56, 4); c.set_source_rgb(0.96, 0.94, 0.88); c.fill()
                    c.set_source_rgb(0.75, 0.1, 0.1)
                    c.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(15)
                    top, low = (list(self.opt("card", ["RESERVED", "DAD"])) + ["", ""])[:2]   # "card": Hungarian films
                    for txt, fs, yy in ((str(top), 15, -4), (str(low), 19, 20)):
                        c.set_font_size(fs)
                        while fs > 9 and c.text_extents(txt).x_advance > 84:
                            fs -= 1; c.set_font_size(fs)
                        c.move_to(-c.text_extents(txt).x_advance / 2, yy); c.show_text(txt)
                    c.restore()

    def light(self, F):
        with F.layer(1.0) as (c, g):
            fx.room_light(c, 1500, 900, 1400, (1.0, 0.85, 0.6), 0.06)
            fx.dust(c, F.t, 1300, 0, 1800, 1200, n=30, a=0.3, seed=3)

    def ambience(self, dur):
        return [("cafe", 0.06)]


# ------------------------------------------------------------------ car at night
class Car(Set):
    """a car at night, the camera outside the passenger door: the city slides past the windows, rain, wipers,
    the dashboard glow. Seats "driver" (x 760, facing right, hands to the wheel at [920, 1130]) and "back"
    (x 380). Options: "rain" 0..1, "speed" (how fast the city goes by, 1), "phone": true (a phone lit up on the
    dash, buzzing with "ring"), "time": night | dusk."""
    name = "car"
    grade = "night"
    floor = 1400.0

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.mode = norm_time(self.opt("time"), "night")
        self.rain = float(self.opt("rain", 0.6))
        self.speed = float(self.opt("speed", 1.0))
        self._props_opts()

    def seats(self):
        return {"driver": {"seat": [760, 1262], "f": 1, "desk": [930, 1120], "style": "drive", "car": True},
                "back": {"seat": [380, 1262], "f": 1, "car": True}}

    def back(self, F):
        t = F.t
        m = self.mode
        with F.layer(0.3) as (c, g):
            sky(c, g, t, m, -2000, 3500, -800, 1300, seed=2.0, clouds=False)
        with F.layer(0.5) as (c, g):
            off = -(t * 900 * self.speed) % 2400
            c.save(); c.translate(off, 0)
            for rep in (-2400, 0, 2400):
                skyline(c, g, t, m, -1200 + rep, 1200 + rep, 1200, seed=7.0, hmax=650)
            c.restore()
        with F.layer(0.8) as (c, g):
            # streetlights rushing past
            sp = 2600 * self.speed
            for k in range(6):
                x = 2600 - ((t * sp + k * 700) % 4200)
                _rect(c, x, 300, 12, 1000, (0.08, 0.08, 0.1))
                c.arc(x - 40, 300, 22, 0, 2 * math.pi); c.set_source_rgb(1, 0.8, 0.45); c.fill()
                fx.glow_dot(g, x - 40, 300, 200, (1.0, 0.72, 0.35), 0.7)
        bump, _ = car_motion(t)
        with F.layer(1.0) as (c, g):
            # the car body around the windows (dark), with the light of the last streetlamp sweeping over it
            # (owner 2026-12-21: the car rides on the road: the whole body bounces, see acts.car_motion)
            c.translate(0, bump); g.translate(0, bump)
            c.rectangle(-2500, -800, 6000, 3000)
            rr(c, 150, 620, 560, 420, 40)          # back window
            rr(c, 760, 620, 560, 420, 40)          # front window
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            _fill_grad(c, 0, 400, 0, 1700, [(0, 0.10, 0.11, 0.14), (0.4, 0.05, 0.05, 0.07), (1, 0.02, 0.02, 0.03)])
            c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
            sweep = (t * 1.2 * self.speed) % 1.0
            c.save(); rr(c, -400, 400, 2200, 1300, 60); c.clip()
            fx.room_light(c, 1400 - sweep * 2400, 700, 700, (1.0, 0.75, 0.4), 0.12)
            c.restore()
            # interior: seats, dashboard, wheel
            rr(c, 260, 1020, 280, 300, 40); c.set_source_rgb(0.12, 0.10, 0.10); c.fill()
            rr(c, 650, 1000, 120, 320, 40); c.set_source_rgb(0.14, 0.12, 0.12); c.fill()
            rr(c, 990, 1060, 420, 140, 30); c.set_source_rgb(0.06, 0.06, 0.07); c.fill()
            for k in range(3):
                c.arc(1080 + k * 70, 1110, 22, 0, 2 * math.pi); c.set_source_rgba(0.3, 0.8, 1.0, 0.6); c.fill()
                fx.glow_dot(g, 1080 + k * 70, 1110, 50, (0.3, 0.7, 1.0), 0.4)
            if self.phone:
                from .sets import ring_at, mobile_phone
                mobile_phone(c, g, 1300, 1050, t, ring_at(self.rings, t, "mobile"))

    def front(self, F):
        t = F.t
        bump, steer = car_motion(t)
        with F.layer(1.0) as (c, g):
            c.translate(0, bump); g.translate(0, bump)
            # steering column, then the wheel (in front of the driver's hands), turning as he steers: three spokes
            # and the leather grip seam go round with it
            cx, cy, R = WHEEL
            c.move_to(cx, cy); c.line_to(cx + 120, cy + 40); c.set_source_rgb(0.04, 0.04, 0.05)
            c.set_line_width(26); c.stroke()
            for a in (90.0, 180.0, 270.0):
                x1, y1 = wheel_point(a, steer)
                c.move_to(cx, cy); c.line_to(lerp(cx, x1, 0.92), lerp(cy, y1, 0.92))
                c.set_source_rgb(0.09, 0.09, 0.10); c.set_line_width(14); c.stroke()
            c.arc(cx, cy, 20, 0, 2 * math.pi); c.set_source_rgb(0.12, 0.12, 0.13); c.fill()
            c.save(); c.translate(cx, cy); c.scale(0.35, 1)
            c.arc(0, 0, R, 0, 2 * math.pi); c.set_source_rgb(0.05, 0.05, 0.05); c.set_line_width(40); c.stroke()
            c.restore()
            sx, sy = wheel_point(0.0, steer)          # the seam at the top shows the turn
            c.arc(sx, sy, 9, 0, 2 * math.pi); c.set_source_rgb(0.55, 0.42, 0.25); c.fill()
            c.save(); c.translate(cx, cy); c.scale(0.35, 1)       # dashboard light catching the rim
            c.arc(0, 0, R + 14, -2.2, -1.2); c.set_source_rgba(0.4, 0.7, 1.0, 0.25); c.set_line_width(5); c.stroke()
            c.restore()
            # the door below the windows
            _fill_grad(c, 0, 1250, 0, 1700, [(0, 0.12, 0.13, 0.16), (1, 0.03, 0.03, 0.04)])
            rr(c, -400, 1280, 2200, 500, 30); c.fill()
            c.rectangle(-400, 1290, 2200, 4); c.set_source_rgba(0.8, 0.85, 1.0, 0.25); c.fill()
        with F.screen() as (c, g):
            if self.rain > 0:
                fx.rain(c, t, self.rain * 0.7)

    def light(self, F):
        with F.layer(1.0) as (c, g):
            fx.room_light(c, 1100, 1100, 600, (0.3, 0.6, 1.0), 0.06)

    def ambience(self, dur):
        out = [("hum", 0.25)]
        if self.rain > 0:
            out.append(("rain", 0.25 * self.rain))
        return out

    sounds = Set.sounds


# ------------------------------------------------------------------ cemetery
class Cemetery(Outdoor):
    """a quiet cemetery at dusk: rows of headstones, an old oak, an iron fence, fog low on the grass, a fresh grave
    with flowers at x 900 ("flowers": false = none). Default dusk, autumn."""
    name = "cemetery"
    DEF_TIME = "dusk"
    DEF_SEASON = "autumn"

    def back(self, F):
        t, m, s = F.t, self.mode, self.season
        with F.layer(0.25) as (c, g):
            sky(c, g, t, m, -2600, 4200, -900, 1250, seed=self.seed + 5)
        with F.layer(0.5) as (c, g):
            c.move_to(-2000, 1300)
            for i in range(-20, 44):
                c.line_to(i * 90, 1150 - 70 * math.sin(i * 0.35) - 30 * rand(i, 9))
            c.line_to(4000, 1300); c.close_path(); c.set_source_rgb(*lit((0.10, 0.14, 0.12), m)); c.fill()
            for i in range(26):                         # far stones
                x = -1500 + i * 190 + 60 * rand(i, 1)
                rr(c, x, 1150 - 70, 50, 80, 20); c.set_source_rgb(*lit((0.30, 0.31, 0.34), m, 0.8)); c.fill()
        with F.layer(0.75) as (c, g):
            tree(c, 1650, 1320, 900, s if s != "summer" else "autumn", m, seed=4, t=t)
            for i in range(18):                         # the fence
                x = -1200 + i * 120
                _rect(c, x, 1060, 10, 240, lit((0.05, 0.05, 0.06), m))
                c.move_to(x - 6, 1062); c.line_to(x + 5, 1040); c.line_to(x + 16, 1062); c.close_path()
                c.set_source_rgb(*lit((0.05, 0.05, 0.06), m)); c.fill()
            _rect(c, -1200, 1110, 2200, 8, lit((0.05, 0.05, 0.06), m))
        with F.layer(1.0) as (c, g):
            ground_fill(c, m, s, 1400)
            for i, x in enumerate((-500, 160, 1350, 2000, 2600)):
                h = 230 + 60 * rand(i, 3)
                c.move_to(x - 70, 1400); c.line_to(x - 70, 1400 - h + 70)
                c.arc(x, 1400 - h + 70, 70, math.pi, 0); c.line_to(x + 70, 1400); c.close_path()
                c.set_source_rgb(*lit((0.48, 0.48, 0.50), m)); c.fill()
                c.move_to(x - 20, 1400 - h + 60); c.line_to(x + 20, 1400 - h + 60)
                c.move_to(x, 1400 - h + 40); c.line_to(x, 1400 - h + 100)
                c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(5); c.stroke()
            # the fresh grave
            x = 900
            c.save(); c.translate(x, 1420); c.scale(1, 0.18); c.arc(0, 0, 260, 0, 2 * math.pi); c.restore()
            c.set_source_rgb(*lit((0.22, 0.14, 0.09), m)); c.fill()
            rr(c, x - 90, 1400 - 300, 180, 300, 50); c.set_source_rgb(*lit((0.70, 0.70, 0.72), m)); c.fill()
            rr(c, x - 70, 1400 - 280, 140, 150, 30); c.set_source_rgba(0, 0, 0, 0.12); c.fill()
            if self.opt("flowers", True):
                for k in range(9):
                    fx_ = x - 120 + k * 30
                    _line(c, [(fx_, 1415), (fx_ + 6 * math.sin(k), 1360)], lit((0.2, 0.45, 0.2), m), 3)
                    c.arc(fx_ + 6 * math.sin(k), 1358, 11, 0, 2 * math.pi)
                    c.set_source_rgb(*lit(((0.9, 0.15, 0.2) if k % 2 else (1.0, 0.95, 0.9)), m, 0.6)); c.fill()

    def light(self, F):
        t = F.t
        with F.layer(1.0) as (c, g):
            if self.opt("fog", True):
                for k in range(7):
                    fxx = -600 + k * 520 + 120 * noise(t * 0.08, k)
                    c.save(); c.translate(fxx, 1380); c.scale(1, 0.25)
                    rg = cairo.RadialGradient(0, 0, 0, 0, 0, 520)
                    rg.add_color_stop_rgba(0, 0.75, 0.78, 0.86, 0.22); rg.add_color_stop_rgba(1, 0.75, 0.78, 0.86, 0)
                    c.set_source(rg); c.arc(0, 0, 520, 0, 2 * math.pi); c.fill(); c.restore()
            if self.season == "autumn":
                from .places import falling_leaves
                falling_leaves(c, t, -200, 2200, 500, 1400, n=16, seed=8, mode=self.mode)
        self.weather(F)

    def ambience(self, dur):
        return super().ambience(dur) + [("wind", 0.10)]


# ------------------------------------------------------------------ rooftop
class Rooftop(Outdoor):
    """a city rooftop: the skyline all round, a water tower, string lights over two deck chairs ("chair1" x 520,
    "chair2" x 820, facing right), the parapet in front. Default golden, summer."""
    name = "rooftop"
    DEF_TIME = "golden"
    DEF_SEASON = "summer"

    def seats(self):
        return {"chair1": {"seat": [500, 1270], "f": 1}, "chair2": {"seat": [820, 1270], "f": -1}}

    def back(self, F):
        t, m = F.t, self.mode
        with F.layer(0.2) as (c, g):
            sky(c, g, t, m, -2600, 4200, -900, 1300, seed=self.seed + 7, sun_x=1500, sun_y=1000)
        with F.layer(0.4) as (c, g):
            skyline(c, g, t, m, -2200, 3800, 1250, seed=11.0, hmax=820)
        with F.layer(0.65) as (c, g):
            # water tower on the next roof
            x = -250
            col = lit((0.24, 0.16, 0.12), m)
            for dx in (-80, 80):
                _line(c, [(x + dx, 1250), (x + dx * 0.7, 900)], col, 10)
            rr(c, x - 120, 640, 240, 260, 20); c.set_source_rgb(*col); c.fill()
            c.move_to(x - 130, 640); c.line_to(x, 540); c.line_to(x + 130, 640); c.close_path(); c.fill()
            for k in range(6):
                _rect(c, x - 120, 660 + k * 42, 240, 4, mixc(col, (0, 0, 0), 0.4))
        with F.layer(1.0) as (c, g):
            _fill_grad(c, 0, 1300, 0, 2200, [(0, *lit((0.30, 0.28, 0.27), m)), (1, *lit((0.12, 0.11, 0.11), m))])
            c.rectangle(-2500, 1300, 6000, 900); c.fill()
            # string lights
            for k in range(14):
                u = k / 13.0
                x = -200 + u * 1600
                y = 760 + 120 * math.sin(u * math.pi)
                c.arc(x, y, 9, 0, 2 * math.pi); c.set_source_rgb(1.0, 0.85, 0.5); c.fill()
                fx.glow_dot(g, x, y, 50, (1.0, 0.8, 0.45), 0.6 if m in ("dusk", "night") else 0.25)
            c.move_to(-200, 760); c.curve_to(400, 960, 800, 960, 1400, 760)
            c.set_source_rgba(0.05, 0.05, 0.05, 0.8); c.set_line_width(2); c.stroke()
            for x, f in ((500, 1), (820, -1)):         # deck chairs
                col = lit((0.55, 0.36, 0.20), m)
                _line(c, [(x - 60 * f, 1400), (x + 40 * f, 1270)], col, 9)
                _line(c, [(x + 60 * f, 1400), (x - 30 * f, 1270), (x - 90 * f, 1140)], col, 9)
                _line(c, [(x - 50 * f, 1272), (x + 70 * f, 1272)], lit((0.85, 0.3, 0.25), m), 14)

    def front(self, F):
        m = self.mode
        with F.layer(1.15) as (c, g):
            _fill_grad(c, 0, 1500, 0, 1800, [(0, *lit((0.36, 0.20, 0.15), m)), (1, *lit((0.18, 0.10, 0.08), m))])
            c.rectangle(-2500, 1560, 6000, 400); c.fill()
            c.rectangle(-2500, 1550, 6000, 14); c.set_source_rgb(*lit((0.55, 0.52, 0.50), m)); c.fill()

    def light(self, F):
        with F.layer(1.0) as (c, g):
            if self.mode == "golden":
                fx.room_light(c, 1500, 950, 1500, (1.0, 0.68, 0.38), 0.12)
        self.weather(F)

    def ambience(self, dur):
        return super().ambience(dur) + [("hum", 0.06)]


for _cls in (School, Car, Cemetery, Rooftop):
    SETS[_cls.name] = _cls

OPTIONS.update({
    "school": ("spot", "empty"),
    "car": ("time", "rain", "speed", "phone", "ring"),
    "cemetery": ("time", "season", "rain", "snow", "flowers", "fog"),
    "rooftop": ("time", "season", "rain", "snow"),
})
