"""anim.hearth: Grandpa's room as a page of a storybook. One warm light (the fire, right), one cool light (the moon in the
big window behind them), dark quiet shapes everywhere else, so the two figures are the brightest thing in the picture.

Options: "gp" (track, anim/don.py), "kid" (track, anim/alive.py), "gp_waves", "kid_waves", "gp_blinks", "kid_blinks", "len",
  "bare": no glasses, "off": he takes them off at this time,
  "photo": [[t, 0 | 1]]    he holds her photograph: 0 = we see its back, 1 = turned to us (leave it out: no photograph)
  "puffs": [[t, length, dx, dy]]  smoke he breathes out
  "star": [t0, t1]          the smoke he blows at t0 gathers into her star over the child; at t1 it bursts into light
  "star_at": [x, y]
"""
import math

import cairo

from .core import clamp, lerp, ease, smoothstep, noise, rand, Track
from . import fx, lux, oldmoney as om
from .rig import rr
from .sets import Set, SETS, _fill_grad, _rect, soft_shadow, curtain
from .alive import Act, Person, LINE
from .don import Don
from .capo import Capo, Silk
from .gentleman import Smoke
from .parlor import pyjama
from .stage import star_costume, _star

NIGHT, PLUM = (.045, .050, .150), (.115, .060, .105)


def tint(c, stops, op=cairo.OPERATOR_ATOP):
    """painted light on whatever is already in this layer: [(x, y, radius, colour, strength)]"""
    c.save(); c.set_operator(op)
    for x, y, r, col, a in stops:
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        for k in range(6):
            u = k / 5.0; g.add_color_stop_rgba(u, *col, a * (1 - u) ** 1.6)
        c.set_source(g); c.paint()
    c.restore()


def shade(c, x0, y0, x1, y1, col, a):
    """a soft shadow side over the layer, from (x0, y0) = full to (x1, y1) = none"""
    c.save(); c.set_operator(cairo.OPERATOR_ATOP); g = cairo.LinearGradient(x0, y0, x1, y1); g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(.5, *col, a * .35); g.add_color_stop_rgba(1, *col, 0); c.set_source(g); c.paint(); c.restore()


class Hearth(Set):
    name = "hearth"
    grade = "warm"
    floor = 1500.0
    bloom = 0.80
    GX, KX = 356.0, 812.0
    WX, WY, WR = 604.0, 560.0, 208.0          # the arched window: centre of the arch, half width
    lux = dict(dir=(-0.10, -0.99), rim=(0.62, 0.74, 1.0), rim_a=0.75, shadow_a=0.30, air=0.02, dof=4.0)

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        dur = float(self.opt("len", 5.0))
        self.talk = lambda t: 0.0
        def gp(o):
            return Capo(Capo.acting(o.get("gp") or [], dur, o.get("gp_waves") or (), 1.3), 880, self.GX, self.floor, dur, 236, lambda t: self.talk(t),
                        o.get("gp_blinks") or (1.1, 3.4), not self.opt("bare"), self.opt("off"), o.get("reflect"))

        def kid(o):
            return Person(Act(o.get("kid") or [], dur, o.get("kid_waves") or (), 3.1), 600, self.KX, 1530, dur, "boy", pyjama, sit=196,
                          blinks=o.get("kid_blinks") or (.9, 2.7), shoes=(.86, .34, .24))
        base = {k: self.opt(k) for k in ("gp", "gp_waves", "gp_blinks", "kid", "kid_waves", "kid_blinks", "ots")}
        self.takes = []                                                        # camera angles inside one line: (from, gp, kid, over the shoulder)
        for cut in [dict(base, t=-9)] + [dict(base, ots=None, **{}) | c for c in (self.opt("cuts") or [])]:
            g_ = gp(cut)
            self.takes.append((float(cut["t"]), g_, kid(cut), bool(cut.get("ots")), Silk(g_.tip, g_.mouth, self.opt("puffs") or (), seed=2.0)))
        ph = self.opt("photo")
        self.photo = None if ph is None else Track.of(ph, default_ease="sine_inout")
        self.star = self.opt("star")
        self.star_at = self.opt("star_at") or [668.0, 800.0]
        self.girl = Person(Act([[-1, {"face": "grin", "eye": 1, "lx": -.21, "ly": .17, "rx": .225, "ry": -.20, "tilt": -5}]], .1), 200, 0, 0, .1, "pigtails", star_costume)

        self.take(0.0)

    def take(self, t):
        """the figures as this camera angle sees them"""
        for q in self.takes:
            if t >= q[0] - 1e-6:
                _, self.gp, self.kid, self.ots, self.smoke = q

    def _shoulder(self, c, t):
        """over the child's shoulder: the back of the head, big, soft and dark in front of us"""
        J = self.kid.joints(t); p = J["p"]
        x, y, r = 778 + p["yaw"] * .5 + p["lean"] * 2.2, 1168 + p["nod"] * 1.6, 158
        c.save(); c.translate(x, y); c.rotate((p["tilt"] + p["lean"] * .5) * math.pi / 180)
        c.set_line_join(cairo.LINE_JOIN_ROUND)

        def body():
            c.move_to(-46, 110); c.curve_to(-60, 160, -190, 170, -232, 260); c.curve_to(-262, 340, -262, 460, -250, 700); c.line_to(330, 700); c.curve_to(320, 420, 300, 300, 232, 246); c.curve_to(150, 180, 64, 160, 46, 110); c.close_path()
        body(); c.set_source_rgb(.20, .24, .46); c.fill_preserve(); c.save(); c.clip()
        for i in range(7):
            c.move_to(-280, 230 + i * 74); c.curve_to(-120, 190 + i * 74, 120, 190 + i * 74, 340, 230 + i * 74)
        c.set_source_rgb(.62, .55, .60); c.set_line_width(24); c.stroke(); c.restore()
        body(); c.set_source_rgb(*LINE); c.set_line_width(11); c.stroke()
        for s in (-1, 1):
            c.save(); c.translate(s * (r + 3), 22); c.scale(.7, 1); c.arc(0, 0, 32, 0, 7); c.restore(); c.set_source_rgb(.70, .60, .66); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(9); c.stroke()
        c.arc(0, 0, r, 0, 7); c.set_source_rgb(.74, .66, .72); c.fill()
        c.save(); c.arc(0, 0, r, 0, 7); c.clip()                               # his hair from behind, combed down to the neck
        c.move_to(-r - 10, 24); c.curve_to(-r + 24, 74, -80, 96, -54, 104); c.curve_to(-30, 92, -20, 116, 0, 108); c.curve_to(20, 118, 34, 92, 56, 104); c.curve_to(90, 94, r - 24, 70, r + 10, 20); c.line_to(r + 10, -r - 10); c.line_to(-r - 10, -r - 10); c.close_path(); c.set_source_rgb(.27, .135, .10); c.fill()
        for i in range(-9, 10):
            c.move_to(i * 5, -120); c.curve_to(i * 15, -80, i * 17, 0, i * 13, 92)
        c.set_source_rgba(.55, .30, .18, .35); c.set_line_width(5); c.stroke(); c.restore()
        c.arc(0, 0, r, 0, 7); c.set_source_rgb(*LINE); c.set_line_width(11); c.stroke()
        for a, b in ((-24, -44), (4, -58), (28, -40)):
            c.move_to(-12 + a * .3, -r + 6); c.curve_to(a * .8, -r - 14, a, -r + b * .6, a * 1.3, -r + b); c.curve_to(a + 12, -r - 12, 16 + a * .3, -r, 16 + a * .3, -r + 8)
        c.set_source_rgb(.27, .135, .10); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(6); c.stroke(); c.restore()
        shade(c, x - 40, 1250, x + 210, 1150, (.07, .03, .14), .58)
        fl = .85 + .15 * noise(t * 5, 2); tint(c, [(x + 330, 1180, 330, (1, .56, .24), .85 * fl), (x - 60, y - 250, 190, (.62, .76, 1), .34)])

    # ------------------------------------------------------------ the night outside
    def _night(self, F, c, g, t):
        x, y, R = self.WX, self.WY, self.WR
        _fill_grad(c, 0, y - 320, 0, y + 560, [(0, .035, .045, .16), (.45, .085, .11, .33), (1, .30, .28, .52)]); c.rectangle(x - 420, y - 420, 840, 1100); c.fill()
        for i in range(46):
            a = .35 + .5 * (.5 + .5 * math.sin(t * (1 + 2 * rand(i, 3)) + i)); q = 1.2 + 2.0 * rand(i, 4)
            c.arc(x - 330 + 660 * rand(i, 1), y - 330 + 420 * rand(i, 2), q, 0, 7); c.set_source_rgba(.9, .93, 1, a); c.fill()
        mx, my = x + 46, y - 26                                                # a big storybook moon
        for r_, a in ((250, .16), (170, .20), (112, .28)):
            rg = cairo.RadialGradient(mx, my, 0, mx, my, r_); rg.add_color_stop_rgba(0, .80, .86, 1, a); rg.add_color_stop_rgba(1, .7, .78, 1, 0); c.set_source(rg); c.arc(mx, my, r_, 0, 7); c.fill()
        c.arc(mx, my, 74, 0, 7); rg = cairo.RadialGradient(mx - 20, my - 24, 8, mx, my, 78); rg.add_color_stop_rgb(0, 1, .995, .95); rg.add_color_stop_rgb(1, .93, .90, .80); c.set_source(rg); c.fill()
        for a, b, r_ in ((-22, 12, 14), (20, -18, 10), (26, 26, 17), (-10, -34, 8)):
            c.arc(mx + a, my + b, r_, 0, 7); c.set_source_rgba(.80, .77, .72, .45); c.fill()
        fx.glow_dot(g, mx, my, 150, (.75, .82, 1), .20)
        for k, (base, col, n) in enumerate(((300, (.20, .20, .42), 7), (370, (.115, .115, .28), 6), (440, (.055, .055, .155), 5))):  # snowy roofs, three depths
            wd = 760.0 / n
            for i in range(-1, n + 1):
                bx = x - 380 + i * wd + 30 * rand(i, k); hh = 60 + 90 * rand(i, k + 5); top = y + base - hh
                _rect(c, bx, top, wd * .94, 800, col)
                c.move_to(bx - 10, top + 4); c.line_to(bx + wd * .47, top - wd * .42); c.line_to(bx + wd * .94 + 10, top + 4); c.close_path(); c.set_source_rgb(*[lerp(v, q, .30 + .16 * k) for v, q in zip(col, (.66, .76, 1))]); c.fill()
                c.move_to(bx - 12, top + 6); c.line_to(bx + wd * .47, top - wd * .44); c.line_to(bx + wd * .94 + 12, top + 6); c.set_source_rgba(.86, .91, 1, .35 + .25 * k); c.set_line_width(7 + 2 * k); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
                for j in range(2):
                    if rand(i * 5 + j, k + 9) > .35:
                        wx, wy = bx + wd * (.20 + .36 * j), top + 26; rr(c, wx, wy, wd * .19, wd * .25, 3); c.set_source_rgba(1, .78, .40, .55 + .15 * k); c.fill()
        for i in range(90):                                                    # snow, near flakes bigger and faster
            z = rand(i, 21); per = 9 - 5 * z; u = (rand(i, 22) + t / per) % 1.0
            c.arc(x - 260 + 520 * rand(i, 23) + 22 * math.sin(t * .8 + i), y - 260 + 860 * u, 1.6 + 4.2 * z, 0, 7); c.set_source_rgba(.95, .97, 1, .45 + .45 * z); c.fill()

    def _arch(self, c, k=0.0, bottom=470):
        x, y, R = self.WX, self.WY, self.WR + k
        c.new_sub_path(); c.move_to(x - R, y + bottom + k); c.line_to(x - R, y); c.arc(x, y, R, math.pi, 2 * math.pi); c.line_to(x + R, y + bottom + k); c.close_path()

    def _wall(self, c, g, t):
        x, y, R = self.WX, self.WY, self.WR
        c.save(); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.rectangle(-900, -600, 3000, 2110); self._arch(c); c.clip(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
        _fill_grad(c, 0, -300, 0, 1500, [(0, .085, .045, .095), (.5, .165, .080, .120), (1, .20, .085, .095)]); c.paint()
        for i in range(-10, 26):                                               # damask, barely there
            for j in range(-3, 14):
                a, b = i * 62 + (31 if j % 2 else 0), j * 108
                c.move_to(a, b - 26); c.curve_to(a + 20, b - 6, a + 14, b + 14, a, b + 26); c.curve_to(a - 14, b + 14, a - 20, b - 6, a, b - 26)
        c.set_source_rgba(1, .70, .55, .040); c.fill()
        om.library(c, g, -340, 60, 640, 1440, t, seed=7.0, rows=8, ornaments={2: [("globe", 0.72)]})
        _fill_grad(c, -340, 0, 330, 0, [(0, .05, .02, .07), (1, .05, .02, .07)]); c.save(); c.set_source_rgba(.07, .03, .10, .52); c.rectangle(-340, 40, 650, 1470); c.fill(); c.restore()   # the shelves fall back into violet dusk
        c.restore()
        # window frame, glazing bars, sill with snow
        for k, w, col in ((14, 34, (.13, .065, .06)), (16, 22, (.40, .23, .14)), (22, 5, (.80, .55, .30))):
            self._arch(c, k); c.set_source_rgb(*col); c.set_line_width(w); c.stroke()
        c.set_source_rgb(.30, .17, .12)
        for a, b, w, h in ((x - 6, y - R, 12, R + 470), (x - R, y - 6, 2 * R, 12), (x - R, y + 230, 2 * R, 10)):
            c.rectangle(a, b, w, h)
        c.fill()
        for s in (-1, 1):
            c.move_to(x, y); c.line_to(x + s * R * .72, y - R * .70)
        c.set_line_width(9); c.stroke()
        for s in (-1, 1):                                                      # snow in the corners of the panes
            for yy in (y - 6, y + 230, y + 466):
                c.move_to(x + s * R, yy); c.curve_to(x + s * R * .80, yy - 4, x + s * R * .86, yy - 30, x + s * R, yy - 40); c.close_path()
        c.set_source_rgba(.88, .93, 1, .85); c.fill()
        _rect(c, x - R - 50, y + 470, 2 * R + 100, 26, (.44, .25, .16)); _rect(c, x - R - 50, y + 470, 2 * R + 100, 6, (.80, .62, .50))

    def _fire_side(self, c, g, t):
        fl = .84 + .16 * noise(t * 5, 2) + .06 * noise(t * 13, 5)
        x0 = 912
        _fill_grad(c, x0, 0, x0 + 260, 0, [(0, .16, .075, .10), (1, .24, .11, .11)]); c.rectangle(x0 + 24, -600, 900, 2110); c.fill()
        rr(c, x0 + 60, 380, 360, 430, 8); c.set_source_rgb(.62, .42, .20); c.fill(); rr(c, x0 + 80, 400, 320, 390, 5); c.set_source_rgb(.13, .09, .16); c.fill()
        _rect(c, x0 - 26, 900, 800, 34, (.42, .27, .25)); _rect(c, x0 - 26, 898, 800, 7, (.93, .68, .48)); _rect(c, x0, 934, 800, 580, (.215, .130, .140))
        rr(c, x0 + 14, 966, 58, 540, 8); _fill_grad(c, x0 + 14, 0, x0 + 72, 0, [(0, .22, .13, .15), (.8, .42, .24, .20), (1, .5, .29, .2)]); c.fill()
        c.new_path(); c.move_to(x0 + 96, 1512); c.line_to(x0 + 96, 1130); c.curve_to(x0 + 96, 1020, x0 + 420, 1020, x0 + 420, 1130); c.line_to(x0 + 420, 1512); c.close_path(); c.set_source_rgb(.10, .03, .03); c.fill_preserve(); c.set_source_rgb(.86, .58, .28); c.set_line_width(8); c.stroke()
        rg = cairo.RadialGradient(x0 + 250, 1430, 0, x0 + 250, 1430, 330); rg.add_color_stop_rgba(0, 1, .52, .16, .75 * fl); rg.add_color_stop_rgba(1, .8, .2, .06, 0); c.set_source(rg); c.rectangle(x0 + 98, 1040, 320, 470); c.fill()
        fx.fire(c, None, x0 + 235, 1478, 270, 330, t, seed=3.0); fx.glow_dot(g, x0 + 220, 1380, 280, (1, .5, .18), .40 * fl)
        for a, b, q in ((x0 + 190, 1486, .12), (x0 + 300, 1482, -.16)):
            c.save(); c.translate(a, b); c.rotate(q); rr(c, -120, -16, 240, 34, 16); c.set_source_rgb(.20, .085, .06); c.fill_preserve(); c.set_source_rgba(1, .5, .2, .5); c.set_line_width(4); c.stroke(); c.restore()
        for cx, hh in ((x0 + 6, 74), (x0 + 48, 50), (x0 + 92, 92)):              # candles of different heights
            y = 898; f = 1 + .14 * noise(t * 6, cx)
            c.save(); c.translate(cx, y); c.scale(1, .32); c.arc(0, 0, 21, 0, 7); c.restore(); c.set_source_rgb(.86, .62, .28); c.fill()
            rr(c, cx - 9, y - hh, 18, hh, 4); lg = cairo.LinearGradient(0, y - hh, 0, y); lg.add_color_stop_rgb(0, 1, .90, .66); lg.add_color_stop_rgb(1, .80, .66, .55); c.set_source(lg); c.fill()
            yy = y - hh; c.move_to(cx, yy - 36 * f); c.curve_to(cx + 13, yy - 14, cx + 9, yy, cx, yy); c.curve_to(cx - 9, yy, cx - 13, yy - 14, cx, yy - 36 * f); c.set_source_rgb(1, .88, .52); c.fill(); fx.glow_dot(g, cx, yy - 14, 84, (1, .70, .34), .60 * f)

    def _drapes(self, c, t):
        for s in (-1, 1):
            x = self.WX + s * (self.WR + 46)
            xs = [x + s * d for d in (64, 60, 30, 52)]
            top, tie, bot = 260, 900, 1502
            sway = 5 * math.sin(t * .6 + s)

            def cloth(k=1.0):
                c.move_to(x + s * 74, top); c.line_to(x - s * 86 * k, top)
                c.curve_to(x - s * 70 * k, 560, x + s * 10, 700, x + s * 26, tie); c.curve_to(x + s * 6 + sway, 1080, x - s * 18 + sway, 1300, x - s * 14 + sway, bot); c.line_to(x + s * 84, bot); c.line_to(x + s * 74, tie); c.close_path()
            cloth(); lg = cairo.LinearGradient(x - s * 80, 0, x + s * 80, 0); lg.add_color_stop_rgb(0, .62, .13, .17); lg.add_color_stop_rgb(.5, .37, .06, .11); lg.add_color_stop_rgb(1, .20, .03, .08); c.set_source(lg); c.fill()
            c.save(); cloth(); c.clip()
            for i in range(6):
                q = -80 + i * 30
                c.move_to(x + s * q, top); c.curve_to(x + s * (q * .8), 560, x + s * (30 + i * 6), 720, x + s * (34 + i * 7), tie); c.curve_to(x + s * (10 + i * 12) + sway, 1080, x + s * (-6 + i * 16) + sway, 1300, x + s * (-6 + i * 17) + sway, bot)
            c.set_source_rgba(.10, .0, .04, .45); c.set_line_width(9); c.stroke()
            cloth(); c.set_source_rgba(.70, .80, 1, .40); c.set_line_width(5); c.stroke(); c.restore()      # moon on the edge
            rr(c, x + s * 48 - 34, tie - 13, 68, 26, 13); c.set_source_rgb(.92, .68, .32); c.fill()
        y = 246
        rr(c, self.WX - 356, y - 10, 712, 22, 11); c.set_source_rgb(.74, .50, .24); c.fill()
        for s in (-1, 1):
            c.arc(self.WX + s * 362, y, 20, 0, 7); c.set_source_rgb(.90, .66, .32); c.fill()

    def _floor(self, c, g, t):
        fl = .86 + .14 * noise(t * 5, 2)
        _fill_grad(c, 0, 1498, 0, 2100, [(0, .25, .12, .13), (.4, .15, .07, .10), (1, .06, .03, .06)]); c.rectangle(-900, 1498, 3000, 900); c.fill()
        for i in range(-14, 22):
            c.move_to(560 + i * 80, 1498); c.line_to(560 + i * 165, 2100)
        c.set_source_rgba(.03, .0, .04, .35); c.set_line_width(3); c.stroke()
        c.save(); c.translate(570, 1606); c.scale(1, .19)
        for R, col in ((760, (.20, .05, .10)), (744, (.84, .60, .30)), (724, (.38, .07, .12)), (610, (.84, .60, .30)), (596, (.13, .10, .27)), (420, (.84, .60, .30)), (408, (.44, .08, .12))):
            c.arc(0, 0, R, 0, 7); c.set_source_rgb(*col); c.fill()
        for i in range(28):
            a = i * math.pi / 14; c.save(); c.translate(668 * math.cos(a), 668 * math.sin(a)); c.rotate(a); _star(c, 0, 0, 34, 0); c.restore(); c.set_source_rgba(.93, .72, .40, .8); c.fill()
        c.restore()
        c.save(); c.transform(cairo.Matrix(1, 0, -.26, .42, 640, 1512))         # the window lies on the floor in moonlight
        for a in (-1, 1):
            for b in (0, 1, 2):
                _rect(c, a * 78 - 70, 20 + b * 170, 140, 150, (.62, .74, 1), .12)
        c.restore()
        fx.light_pool(c, 1010, 1540, 520, 90, (1, .48, .18), .42 * fl)

    # ------------------------------------------------------------ the chair
    def _chair(self, c, t):
        """a low, wide leather chesterfield, like in the owner's picture: dark oxblood with hard bright glints"""
        x, f = self.GX, self.floor
        R1, R2, R3 = (.44, .075, .070), (.265, .040, .050), (.105, .016, .034)
        k_ = .5 + .5 * math.cos(math.radians(float(self.opt("side") or 0)))
        c.save(); c.translate(x, 0); c.scale(.55 + .45 * k_, 1); c.translate(-x, 0)
        for s in (-1, 1):                                                      # turned feet
            c.move_to(x + s * 236 - 20, 1452); c.line_to(x + s * 240 - 10, f + 6); c.line_to(x + s * 240 + 12, f + 6); c.line_to(x + s * 236 + 22, 1452); c.close_path(); c.set_source_rgb(.20, .10, .07); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(7); c.stroke()

        def back():
            c.move_to(x - 262, 1330); c.curve_to(x - 300, 1130, x - 312, 1000, x - 296, 912); c.curve_to(x - 282, 846, x - 214, 836, x - 160, 838); c.curve_to(x - 80, 812, x + 80, 812, x + 160, 838)
            c.curve_to(x + 214, 836, x + 282, 846, x + 296, 912); c.curve_to(x + 312, 1000, x + 300, 1130, x + 262, 1330); c.close_path()
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        back(); lg = cairo.LinearGradient(x - 300, 0, x + 300, 0); lg.add_color_stop_rgb(0, *R3); lg.add_color_stop_rgb(.45, *R2); lg.add_color_stop_rgb(.92, *R1); lg.add_color_stop_rgb(1, .36, .06, .06); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(11); c.stroke()
        c.save(); back(); c.clip()                                             # deep buttoning: soft pillows
        for j in range(-1, 7):
            for i in range(-4, 6):
                a, b = x + (i + (.5 if j % 2 else 0)) * 82, 872 + j * 64
                rg = cairo.RadialGradient(a + 12, b - 16, 2, a, b, 54); k = clamp((a - x + 300) / 600)
                rg.add_color_stop_rgba(0, lerp(.42, .95, k), lerp(.10, .30, k), lerp(.12, .20, k), .40); rg.add_color_stop_rgba(1, .4, .06, .06, 0); c.set_source(rg); c.arc(a, b, 54, 0, 7); c.fill()
                q = (a + 41, b)
                for sx in (-1, 1):
                    c.move_to(*q); c.curve_to(q[0] + sx * 10, q[1] + 22, q[0] + sx * 30, q[1] + 42, q[0] + sx * 41, q[1] + 64)
                c.set_source_rgba(.06, .005, .02, .70); c.set_line_width(5); c.stroke()
                c.arc(*q, 7, 0, 7); c.set_source_rgb(.10, .012, .03); c.fill(); c.arc(q[0] - 2, q[1] - 2, 2.6, 0, 7); c.set_source_rgba(1, .7, .6, .7); c.fill()
        c.restore()
        c.save(); back(); c.clip()                                             # the padded roll on top, with glints like wet leather
        c.move_to(x - 292, 930); c.curve_to(x - 280, 866, x - 214, 860, x - 160, 862); c.curve_to(x - 80, 838, x + 80, 838, x + 160, 862); c.curve_to(x + 214, 860, x + 280, 866, x + 292, 930)
        c.set_source_rgb(*R2); c.set_line_width(54); c.stroke_preserve(); c.set_source_rgba(1, .42, .30, .30); c.set_line_width(12); c.stroke()
        c.move_to(x - 300, 990); c.curve_to(x - 270, 890, x - 214, 892, x - 160, 892); c.curve_to(x - 80, 868, x + 80, 868, x + 160, 892); c.curve_to(x + 214, 892, x + 270, 890, x + 300, 990); c.set_source_rgba(.05, .004, .02, .8); c.set_line_width(6); c.stroke()
        for a, b, w in ((-232, 854, 44), (-60, 836, 60), (120, 842, 50), (226, 850, 40)):
            c.move_to(x + a - w, b + 6); c.curve_to(x + a - w * .4, b, x + a + w * .4, b, x + a + w, b + 6); c.set_source_rgba(1, .80, .70, .60); c.set_line_width(5); c.stroke()
        c.restore()
        rr(c, x - 236, 1262, 472, 190, 40); lg = cairo.LinearGradient(0, 1262, 0, 1452); lg.add_color_stop_rgb(0, .42, .075, .07); lg.add_color_stop_rgb(.35, *R2); lg.add_color_stop_rgb(1, *R3); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(9); c.stroke()
        for s in (-1, 1):                                                      # rolled arms
            ax = x + s * 268
            rr(c, ax - 54, 1150, 108, 312, 24); lg = cairo.LinearGradient(ax - 54, 0, ax + 54, 0); lg.add_color_stop_rgb(0, *(R3 if s < 0 else R2)); lg.add_color_stop_rgb(.6, *(R2 if s < 0 else R1)); lg.add_color_stop_rgb(1, *(R2 if s < 0 else (.56, .13, .09))); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(9); c.stroke()
            c.arc(ax, 1160, 72, 0, 7); rg = cairo.RadialGradient(ax + 20, 1138, 4, ax, 1160, 76); rg.add_color_stop_rgb(0, .66, .17, .12); rg.add_color_stop_rgb(.55, *(R1 if s > 0 else R2)); rg.add_color_stop_rgb(1, *R3); c.set_source(rg); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(9); c.stroke()
            c.arc(ax, 1160, 34, 0, 7); c.set_source_rgba(.05, .004, .02, .55); c.set_line_width(5); c.stroke()
            c.arc(ax, 1160, 62, -2.3, -1.2); c.set_source_rgba(1, .80, .68, .60); c.set_line_width(5); c.stroke()
            for i in range(18):
                a = i * math.pi / 9; c.arc(ax + 53 * math.cos(a), 1160 + 53 * math.sin(a), 4.4, 0, 7); c.set_source_rgb(.97, .74, .36); c.fill()
        c.restore()

    # ------------------------------------------------------------ the photograph
    def _picture(self, c, k):
        """her photograph, 150 x 186; k = -1..1: turned away .. turned to us"""
        c.save(); c.scale(max(.06, abs(k)), 1)
        rr(c, -84, -104, 168, 208, 10); c.set_source_rgb(*LINE); c.fill()
        rr(c, -78, -98, 156, 196, 8); lg = cairo.LinearGradient(-78, -98, 78, 98); lg.add_color_stop_rgb(0, 1, .86, .50); lg.add_color_stop_rgb(.5, .80, .54, .22); lg.add_color_stop_rgb(1, .98, .78, .40); c.set_source(lg); c.fill()
        if k < 0:
            rr(c, -64, -84, 128, 168, 4); c.set_source_rgb(.30, .17, .13); c.fill(); c.move_to(-20, 40); c.line_to(0, -40); c.line_to(20, 40); c.close_path(); c.set_source_rgb(.42, .26, .19); c.fill(); c.restore(); return
        c.rectangle(-62, -82, 124, 164); c.save(); c.clip(); _fill_grad(c, 0, -82, 0, 82, [(0, .10, .08, .28), (1, .34, .20, .46)]); c.paint()
        for i in range(12):
            c.arc(-56 + 112 * rand(i, 3), -76 + 90 * rand(i, 4), 2, 0, 7); c.set_source_rgba(1, .95, .7, .9); c.fill()
        c.move_to(-14, -90); c.line_to(14, -90); c.line_to(52, 70); c.line_to(-52, 70); c.close_path(); c.set_source_rgba(1, .92, .70, .28); c.fill()
        _rect(c, -62, 54, 124, 40, (.52, .30, .20))
        for s in (-1, 1):
            c.move_to(s * 62, -84); c.line_to(s * 34, -84); c.curve_to(s * 38, -20, s * 56, 20, s * 50, 84); c.line_to(s * 62, 84); c.close_path()
        c.set_source_rgb(.70, .10, .13); c.fill()
        c.translate(0, 72); c.scale(.70, .70); self.girl.draw(c, 0.0); c.restore()
        c.move_to(-62, 30); c.line_to(-20, -82); c.line_to(6, -82); c.line_to(-62, 82); c.close_path(); c.set_source_rgba(1, 1, 1, .14); c.fill(); c.restore()

    def _gp(self, F, c, g, t):
        fl = .85 + .15 * noise(t * 5, 2) + .05 * noise(t * 12, 7)

        def held(cc, J):
            x, y = J["rha"]
            k = math.sin((float(self.photo(t)) - .5) * math.pi)
            cc.save(); cc.translate(x - 34, y - 126); cc.rotate(.06 + J["ha"] * .5 + .03 * math.sin(t * 1.4)); self._picture(cc, k); cc.restore()

        def he(cc):
            self.gp.draw_all(cc, g, t, held if self.photo else None)
            shade(cc, self.GX - 230, 900, self.GX + 120, 980, (.10, .05, .26), .50)               # the side away from the fire
            shade(cc, self.GX, 1560, self.GX, 1180, (.10, .03, .12), .55)
            tint(cc, [(self.GX + 420, 1120, 560, (1, .56, .24), .42 * fl), (self.GX + 40, 640, 330, (.62, .76, 1), .20)])
        soft_shadow(c, self.GX, 1506, 330, 46, .75)
        s = F.lux

        def chair(cc):
            self._chair(cc, t); tint(cc, [(self.GX + 470, 1200, 620, (1, .52, .20), .30 * fl)]); shade(cc, self.GX, 1540, self.GX, 1250, (.07, .02, .12), .6)
        lux.lit(F, c, g, chair, s, rim_scale=.8) if s else chair(c)
        lux.lit(F, c, g, he, s, shadow_scale=.8) if s else he(c)

    def _boy(self, F, c, g, t):
        x = self.KX
        fl = .85 + .15 * noise(t * 5, 2) + .05 * noise(t * 12, 7)
        soft_shadow(c, x - 14, 1536, 190, 32, .75)

        def pouf(cc):
            rr(cc, x - 136, 1352, 272, 172, 62); lg = cairo.LinearGradient(x - 136, 0, x + 136, 0); lg.add_color_stop_rgb(0, .12, .11, .30); lg.add_color_stop_rgb(.7, .27, .22, .50); lg.add_color_stop_rgb(1, .60, .34, .42); cc.set_source(lg); cc.fill_preserve(); cc.set_source_rgb(*LINE); cc.set_line_width(8); cc.stroke()
            for i in range(-3, 4):
                cc.move_to(x + i * 22, 1356); cc.curve_to(x + i * 46, 1400, x + i * 46, 1480, x + i * 26, 1522)
            cc.set_source_rgba(.04, .02, .12, .45); cc.set_line_width(5); cc.stroke()
            for i in range(17):
                a = x - 116 + i * 14.5; cc.move_to(a, 1500); cc.line_to(a, 1532)
            cc.set_source_rgb(.93, .70, .36); cc.set_line_width(6); cc.stroke(); _rect(cc, x - 124, 1494, 248, 9, (.96, .76, .42))

        def boy(cc):
            self.kid.draw(cc, t)
            shade(cc, x - 150, 1200, x + 60, 1230, (.14, .10, .36), .42)
            tint(cc, [(x + 250, 1260, 420, (1, .54, .22), .55 * fl), (x - 60, 1000, 240, (.62, .76, 1), .18)])
            if self.star:
                q = self._glow(t); tint(cc, [(self.star_at[0], self.star_at[1], 620, (1, .82, .42), .55 * q)])
        s = F.lux
        for d in (pouf, boy):
            lux.lit(F, c, g, d, dict(s, rim=(1, .72, .42), dir=(.45, -.89))) if s else d(c)

    # ------------------------------------------------------------ smoke that becomes her star
    def _glow(self, t):
        t0, t1 = map(float, self.star)
        return smoothstep(t0 + .55, t0 + 1.0, t) * (1 - smoothstep(t1 + .1, t1 + .55, t)) * (1 + .8 * math.exp(-((t - t1 - .05) / .09) ** 2))

    def _star_smoke(self, c, g, t):
        t0, t1 = map(float, self.star)
        if t < t0:
            return
        X, Y = self.star_at
        gl = self._glow(t)
        bob = 7 * math.sin((t - t0) * 2.2); rot = -.10 + .12 * math.sin((t - t0) * 1.3)
        S = 104 * (1 + .05 * math.sin((t - t0) * 5))
        blast = clamp((t - t1) / .9) if t > t1 else 0.0
        if gl > .01:                                                           # the light inside
            for R, a in ((330, .20), (170, .26)):
                rg = cairo.RadialGradient(X, Y + bob, 0, X, Y + bob, R); rg.add_color_stop_rgba(0, 1, .80, .40, a * min(1, gl)); rg.add_color_stop_rgba(1, 1, .6, .25, 0); c.set_source(rg); c.arc(X, Y + bob, R, 0, 7); c.fill()
            fx.glow_dot(g, X, Y + bob, 230, (1, .66, .24), .30 * min(1.6, gl))
            if not blast:
                _star(c, X, Y + bob, S * lerp(.6, 1, gl), rot); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgba(1, .76, .26, .62 * min(1, gl)); c.fill_preserve(); c.set_source_rgba(1, .93, .62, .95 * min(1, gl)); c.set_line_width(9); c.stroke()
        n = 150
        for i in range(n):
            te = t0 + .40 * rand(i, 1); age = t - te
            if age <= 0:
                continue
            q = ease("sine_inout", clamp(age / (.55 + .30 * rand(i, 2))))
            mx, my = self.gp.mouth(te)
            a = 2 * math.pi * i / n - math.pi / 2                              # his breath finds the outline of a star
            k = abs(((a + math.pi / 2) % (2 * math.pi / 5)) / (2 * math.pi / 5) - .5) * 2
            R = S * lerp(.50, 1.06, k) * (1 if i % 3 else .55)
            tx, ty = X + R * math.cos(a + rot), Y + bob + R * math.sin(a + rot)
            sw = math.sin(math.pi * q)
            x = lerp(mx, tx, q) + sw * 60 * noise(i * .7, 2) ; y = lerp(my, ty, q) - sw * (70 + 70 * rand(i, 5)) + sw * 26 * math.sin(age * 5 + i)
            al = lerp(.34, .16, gl if gl < 1 else 1) * min(1, age * 7)
            if blast:
                e = 1 - (1 - blast) ** 3; an = a + .5 * (rand(i, 7) - .5); d = (120 + 420 * rand(i, 8)) * e
                x, y = x + d * math.cos(an), y + d * math.sin(an) + 60 * blast ** 2; al *= (1 - blast) ** 1.5
            rad = lerp(16, 30, q) * (1 + .5 * blast)
            rg = cairo.RadialGradient(x, y, 0, x, y, rad); w = gl if not blast else 1
            col = (lerp(.92, 1, w), lerp(.90, .74, w), lerp(.93, .30, w)); rg.add_color_stop_rgba(0, *col, al); rg.add_color_stop_rgba(1, *col, 0); c.set_source(rg); c.arc(x, y, rad, 0, 7); c.fill()
        for i in range(46 if t > t0 + .7 else 0):                              # sparks
            per = .8 + .7 * rand(i, 11); u = ((t + rand(i, 12) * per) % per) / per; an = 6.283 * rand(i, 13)
            d = S * (.9 + .9 * u) if not blast else S + 560 * (1 - (1 - blast) ** 2) * (.3 + .7 * rand(i, 14))
            x, y = X + d * math.cos(an), Y + bob + d * math.sin(an) - 40 * u; r_ = (3 + 6 * rand(i, 15)) * (math.sin(math.pi * u) if not blast else (1 - blast)) * min(1, gl + blast)
            c.move_to(x, y - r_ * 2); c.curve_to(x, y, x, y, x + r_ * 2, y); c.curve_to(x, y, x, y, x, y + r_ * 2); c.curve_to(x, y, x, y, x - r_ * 2, y); c.curve_to(x, y, x, y, x, y - r_ * 2); c.set_source_rgba(1, .95, .74, .95); c.fill()
            fx.glow_dot(g, x, y, r_ * 4 + 1, (1, .8, .4), .4)

    # ------------------------------------------------------------ order
    def back(self, F):
        t = F.t
        self.take(t)
        with F.layer(.50) as (c, g):
            c.save(); c.rectangle(-900, -600, 3000, 2110); c.clip(); self._night(F, c, g, t); c.restore()
        with F.layer(.80) as (c, g):
            self._wall(c, g, t)
        with F.layer(.86) as (c, g):
            self._drapes(c, t)
        with F.layer(.92) as (c, g):
            self._fire_side(c, g, t)
        with F.layer(1.0) as (c, g):
            self._floor(c, g, t)
            c.save(); c.set_operator(cairo.OPERATOR_ADD)                       # moonlight falls through the panes
            for a in (-1, 1):
                x0 = self.WX + a * 100
                c.move_to(x0 - 86, 420); c.line_to(x0 + 86, 420); c.line_to(x0 - 60, 1560); c.line_to(x0 - 300, 1560); c.close_path()
                lg = cairo.LinearGradient(0, 420, 0, 1560); lg.add_color_stop_rgba(0, .50, .64, 1, 0); lg.add_color_stop_rgba(.22, .50, .64, 1, .085); lg.add_color_stop_rgba(1, .45, .55, 1, 0); c.set_source(lg); c.fill()
            c.restore()
            self._gp(F, c, g, t)
            if not self.ots:
                self._boy(F, c, g, t)

    def front(self, F):
        t = F.t
        sheet = lux._buf("smoke2"); lux._clear(sheet)
        sc = cairo.Context(sheet); F.cam.apply(sc, t, 1.0)
        self.smoke.thread(sc, t, 980); self.smoke.cloud(sc, t, 980)
        sheet.flush(); small, k = lux.blurred(sheet, 3, scale=1, name="smoke2b"); lux._paint_scaled(F.ctx, small, k)
        if self.ots:
            fg = lux._buf("shoulder"); lux._clear(fg); fc = cairo.Context(fg); F.cam.apply(fc, t, 1.0); self._shoulder(fc, t)
            fg.flush(); small, k = lux.blurred(fg, 7, scale=2, name="shoulder2"); lux._paint_scaled(F.ctx, small, k)
        with F.layer(1.0) as (c, g):
            if self.star:
                self._star_smoke(c, g, t)
            for i in range(40):                                                # motes: blue in the moonlight, gold by the fire
                x, y = 40 + 1000 * rand(i, 31) + 30 * noise(t * .2 + i, 1), 500 + ((900 * rand(i, 32) - t * (8 + 10 * rand(i, 33))) % 900)
                w = clamp((x - 450) / 500); a = .55 * (.5 + .5 * math.sin(t * 1.5 + i * 2))
                c.arc(x, y, 1.4 + 1.8 * rand(i, 34), 0, 7); c.set_source_rgba(lerp(.7, 1, w), lerp(.8, .78, w), lerp(1, .45, w), a); c.fill()
            for i in range(16):                                                # embers from the hearth
                per = 2.2 + 2 * rand(i, 41); u = ((t + per * rand(i, 42)) % per) / per
                x, y = 1060 - 240 * u * rand(i, 43) + 18 * math.sin(t * 3 + i), 1440 - 620 * u; c.arc(x, y, 2.6 * (1 - u) + .8, 0, 7); c.set_source_rgba(1, .62, .24, .9 * (1 - u)); c.fill(); fx.glow_dot(g, x, y, 12, (1, .5, .16), .5 * (1 - u))

    def light(self, F):
        fl = .85 + .15 * noise(F.t * 5, 2)
        with F.layer(1.0) as (c, g):
            fx.room_light(c, 1060, 1330, 820, (1, .46, .16), .10 * fl)

    def tip_world(self, t):
        """where the story grows from: her star if there is one, else the end of the cigar"""
        return tuple(self.star_at) if self.star else self.gp.tip(t)

    def ambience(self, dur):
        return [("fire", 0.12), ("wind", 0.04)]


SETS["hearth"] = Hearth
