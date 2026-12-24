"""anim.stage: the school play seen from the audience (the scene of "one seat stayed empty").

  school_play   the curtain opens on a girl dressed as a star, a tree and a moon behind her, hand-made scenery; the
                parents' heads and seats in the foreground, the empty one in the middle with her card on it: DAD.

Options: "act": the girl's acting track (anim/alive.py keys), "waves": [[hand, t0, t1, hz, size]], "blinks": [t, ...],
"curtain": 0..1 track (1 = open), "spot": 0..1 track, "flash": [t] (a proud parent's camera), "focus": 0..1 track
(0 = the stage is sharp, 1 = the empty seat), "crowd": {"mom": track} (-1..1: she turns to the empty seat).
"""
import math

import cairo

from .core import W, H, clamp, lerp, smoothstep, noise, rand, Track
from . import fx, lux
from .rig import rr
from .sets import Set, _fill_grad, _rect
from .alive import Act, Person, LINE, FILL

INK = LINE
GOLD = (0.98, 0.76, 0.26)


def _star(c, x, y, R, rot=0.0, k=0.50, soft=0.16):
    """a five-pointed star with rounded points"""
    pts = [(x + (R if i % 2 == 0 else R * k) * math.sin(rot + i * math.pi / 5),
            y - (R if i % 2 == 0 else R * k) * math.cos(rot + i * math.pi / 5)) for i in range(10)]
    n = len(pts)
    c.new_path()
    for i in range(n):
        a, b, d = pts[i - 1], pts[i], pts[(i + 1) % n]
        s = soft if i % 2 == 0 else soft * 0.7
        p0 = (lerp(b[0], a[0], s), lerp(b[1], a[1], s)); p1 = (lerp(b[0], d[0], s), lerp(b[1], d[1], s))
        (c.move_to if i == 0 else c.line_to)(*p0)
        c.curve_to(lerp(p0[0], b[0], .7), lerp(p0[1], b[1], .7), lerp(p1[0], b[0], .7), lerp(p1[1], b[1], .7), *p1)
    c.close_path()


def star_costume(c, who, J, t, lag):
    """a cardboard star with glued-on glitter, hanging from her shoulders: it swings a moment after she moves"""
    h = who.h
    (px, py), (cx, cy) = J["pelvis"], J["chest"]
    p = J["p"]
    x, y = lerp(cx, px, .56) + lag[0] * .5, lerp(cy, py, .56) + lag[1] * .5
    rot = (p["lean"] * 1.1 + 5.0 * noise(t * .5, 4.4) * .4) * math.pi / 180 + lag[0] / h * 2.6 + .05
    R = .262 * h
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    _star(c, x + h * .010, y + h * .013, R, rot); c.set_source_rgb(.47, .30, .13); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(h * .022); c.stroke()
    _star(c, x, y, R, rot)
    g = cairo.LinearGradient(x - R * .5, y - R, x + R * .4, y + R)
    g.add_color_stop_rgb(0, 1.0, .90, .48); g.add_color_stop_rgb(.55, .98, .75, .24); g.add_color_stop_rgb(1, .84, .52, .13)
    c.set_source(g); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(h * .011); c.stroke()
    _star(c, x, y, R * .80, rot); c.set_source_rgba(1, .97, .75, .55); c.set_line_width(h * .006); c.set_dash([h * .02, h * .014]); c.stroke(); c.set_dash([])
    for i in range(34):                                                       # glitter: each speck flashes in turn
        a, q = rand(i, 1.1) * 6.283, math.sqrt(rand(i, 2.2)) * R * .52
        gx, gy = x + q * math.cos(a + rot), y + q * math.sin(a + rot)
        tw = max(0.0, math.sin(t * (1.6 + rand(i, 3.3)) + i * 2.4 + rot * 26)) ** 10
        s = h * (.0035 + .0085 * tw)
        c.move_to(gx, gy - s * 1.6); c.line_to(gx + s * .5, gy); c.line_to(gx, gy + s * 1.6); c.line_to(gx - s * .5, gy); c.close_path()
        c.move_to(gx - s * 1.6, gy); c.line_to(gx, gy + s * .5); c.line_to(gx + s * 1.6, gy); c.line_to(gx, gy - s * .5); c.close_path()
        c.set_source_rgba(1, 1, .93, .45 + .55 * tw); c.fill()


def _blob(c, x, y, R, n, amp, seed=0.0, rot=0.0):
    c.new_path()
    for i in range(n):
        a0, a1 = rot + 2 * math.pi * i / n, rot + 2 * math.pi * (i + 1) / n
        x0, y0, x1, y1 = x + R * math.cos(a0), y + R * math.sin(a0), x + R * math.cos(a1), y + R * math.sin(a1)
        am = (a0 + a1) / 2; q = R * (1 + amp * (.8 + .5 * rand(i, seed)))
        if i == 0:
            c.move_to(x0, y0)
        c.curve_to(lerp(x0, x + q * math.cos(am), .75) , lerp(y0, y + q * math.sin(am), .75) , lerp(x1, x + q * math.cos(am), .75), lerp(y1, y + q * math.sin(am), .75), x1, y1)
    c.close_path()


def tree_costume(c, who, J, t, lag):
    h = who.h
    (px, py), (cx, cy), (hx, hy) = J["pelvis"], J["chest"], J["head"]
    c.move_to(cx - .09 * h, cy); c.curve_to(cx - .10 * h, py - .05 * h, px - .12 * h, py, px - .15 * h, py + .20 * h)
    c.line_to(px + .15 * h, py + .20 * h); c.curve_to(px + .12 * h, py, cx + .10 * h, py - .05 * h, cx + .09 * h, cy); c.close_path()
    c.set_source_rgb(.47, .29, .16); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(.011 * h); c.stroke()
    for k in (-.05, .0, .06):
        c.move_to(px + k * h, py - .08 * h); c.curve_to(px + k * h * 1.5, py, px + k * h * .6, py + .08 * h, px + k * h * 1.4, py + .17 * h)
        c.set_source_rgba(.22, .12, .07, .7); c.set_line_width(.007 * h); c.stroke()
    ox, oy = hx + lag[0] * .5, hy - .03 * h
    _blob(c, ox, oy, .215 * h, 9, .34, 2.0, J["ha"]); c.set_source_rgb(.20, .42, .20); c.fill_preserve()
    c.set_source_rgb(*INK); c.set_line_width(.012 * h); c.stroke()
    _blob(c, ox - .02 * h, oy - .03 * h, .165 * h, 8, .30, 5.0, J["ha"]); c.set_source_rgb(.31, .55, .25); c.fill()
    for i in range(5):
        a = 2.4 + i * 1.02 + J["ha"]
        c.arc(ox + .20 * h * math.cos(a), oy + .20 * h * math.sin(a), .024 * h, 0, 7)
        c.set_source_rgb(.83, .15, .12); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(.006 * h); c.stroke()


def moon_costume(c, who, J, t, lag):
    h = who.h
    (px, py), (cx, cy), (hx, hy) = J["pelvis"], J["chest"], J["head"]
    c.move_to(cx - .07 * h, cy); c.curve_to(cx - .09 * h, py - .1 * h, px - .14 * h, py - .02 * h, px - .17 * h, py + .13 * h)
    c.curve_to(px - .05 * h, py + .16 * h, px + .05 * h, py + .16 * h, px + .17 * h, py + .13 * h)
    c.curve_to(px + .14 * h, py - .02 * h, cx + .09 * h, py - .1 * h, cx + .07 * h, cy); c.close_path()
    c.set_source_rgb(.25, .30, .55); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(.011 * h); c.stroke()
    c.save(); c.translate(hx + lag[0] * .45, hy - .01 * h); c.rotate(J["ha"] + .12)
    c.arc(0, 0, .235 * h, 0, 7); c.set_source_rgb(.93, .91, .80); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(.012 * h); c.stroke()
    for a, q, s in ((2.6, .19, .026), (3.5, .195, .018), (5.6, .195, .024), (.6, .20, .020), (4.6, .19, .015)):
        c.arc(q * h * math.cos(a), q * h * math.sin(a), s * h, 0, 7); c.set_source_rgb(.80, .77, .66); c.fill()
    c.restore()


class SchoolPlay(Set):
    name = "school_play"
    grade = "warm"
    floor = 1130.0
    bloom = 0.8
    lux = dict(dir=(0.0, -1.0), rim=(1.0, 0.90, 0.70), shadow_a=0.30, air=0.035, dof=5.0)

    KIDS = {  # tree and moon: small parts of their own
        "tree": [[-1, {"face": "neutral", "lx": -.31, "ly": .03, "rx": .31, "ry": .03}],
                 [1.5, {"yaw": 24, "face": "smile"}], [2.4, {"lx": -.27, "ly": -.13, "tilt": -7}], [3.5, {"lx": -.31, "ly": .03, "tilt": 0, "yaw": 34}]],
        "moon": [[-1, {"face": "bored"}], [1.35, {"yaw": -22, "eye": 1.1}], [2.0, {"face": "smile", "nod": -4}], [3.2, {"yaw": -6, "tilt": 6, "nod": 0}]],
    }

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.open, self.spot, self.focus = Track.of(self.opt("curtain", 1.0)), Track.of(self.opt("spot", 1.0)), Track.of(self.opt("focus", 0.0))
        crowd = self.opt("crowd") or {}
        self.mom = Track.of(crowd.get("mom", 0.0), default_ease="sine_inout")
        kids = dict(self.KIDS, **(self.opt("kids") or {}))
        dur = float(self.opt("len", 5.0))
        self.girl = Person(Act(self.opt("act") or [], dur, self.opt("waves") or (), seed=.7), 430, 540, 1130, dur, "pigtails", star_costume,
                           blinks=self.opt("blinks") or (2.9,))
        self.tree = Person(Act(kids["tree"], dur, [["l", 2.4, 3.6, 2.0, .035]] if not self.opt("kids") else (), seed=2.1), 400, 205, 1085, dur, None, tree_costume, blinks=(.9, 3.0))
        self.moon = Person(Act(kids["moon"], dur, seed=4.2), 372, 868, 1085, dur, None, moon_costume, blinks=(1.8, 3.9))

    # ---------------------------------------------------------- the stage
    def _scenery(self, c, g, t):
        _fill_grad(c, 0, 100, 0, 1090, [(0, .055, .07, .20), (.6, .13, .13, .33), (1, .30, .20, .36)])
        c.rectangle(-500, -300, 2080, 1400); c.fill()
        for i in range(46):                                                   # painted stars, a little uneven
            x, y = -80 + 1240 * rand(i, 6), 60 + 640 * rand(i, 7)
            s = 2.5 + 4 * rand(i, 8)
            _star(c, x, y, s * 2, rand(i, 9) * 6, .42); c.set_source_rgba(1, .93, .68, .35 + .3 * rand(i, 10)); c.fill()
        for col, y0, a, k, s in (((.12, .17, .27), 900, 46, .006, 1), ((.10, .22, .21), 975, 34, .0085, 3)):
            c.move_to(-500, 1120)
            for x in range(-500, 1600, 24):
                c.line_to(x, y0 - a * math.sin(x * k + s) - a * .5 * math.sin(x * k * 2.3 + s))
            c.line_to(1600, 1120); c.close_path(); c.set_source_rgb(*col); c.fill()
        # the cardboard house, its windows lit from behind
        c.save(); c.translate(352, 1078); c.rotate(-.025)
        for d, col in ((7, (.38, .24, .13)), (0, (.80, .50, .28))):
            c.rectangle(-88 + d, -168, 176, 172); c.set_source_rgb(*col); c.fill()
        for i in range(5):
            c.move_to(-84, -140 + i * 34); c.line_to(84, -138 + i * 34); c.set_source_rgba(.45, .24, .12, .28); c.set_line_width(3); c.stroke()
        c.move_to(-116, -160); c.line_to(0, -268); c.line_to(116, -160); c.close_path(); c.set_source_rgb(.55, .15, .14); c.fill_preserve()
        c.set_source_rgb(.24, .07, .08); c.set_line_width(5); c.stroke()
        for wx in (-52, 20):
            rr(c, wx, -122, 36, 42, 4); c.set_source_rgb(1, .86, .50); c.fill()
            _rect(c, wx + 16, -122, 4, 42, (.45, .22, .10)); _rect(c, wx, -103, 36, 4, (.45, .22, .10))
            fx.glow_dot(g, wx + 18, -101, 46, (1, .75, .35), .30)
        rr(c, -20, -64, 38, 68, 5); c.set_source_rgb(.36, .17, .09); c.fill()
        c.restore()
        # hanging moon and stars on strings
        sw = .035 * math.sin(t * .9)
        c.save(); c.translate(770, -40); c.rotate(sw); c.move_to(0, 0); c.line_to(0, 470); c.set_source_rgba(.8, .8, .9, .35); c.set_line_width(2); c.stroke()
        c.translate(0, 545); c.arc(0, 0, 78, 0, 7); c.set_source_rgb(.99, .92, .66); c.fill(); c.arc(34, -14, 64, 0, 7); c.set_source_rgb(.105, .115, .295); c.fill(); c.restore()
        fx.glow_dot(g, 740, 505, 150, (1, .85, .5), .30)
        for i, (x, y, R) in enumerate(((150, 520, 30), (330, 430, 22), (520, 545, 26), (930, 640, 28), (640, 400, 18), (60, 690, 20))):
            c.save(); c.translate(x, -40); c.rotate(.05 * math.sin(t * (1.0 + .13 * i) + i * 1.7))
            c.move_to(0, 0); c.line_to(0, y + 40 - R); c.set_source_rgba(.8, .8, .9, .28); c.set_line_width(1.6); c.stroke()
            q = math.cos(t * .8 + i * 2)
            c.translate(0, y + 40); c.scale(.55 + .45 * abs(q), 1); _star(c, 0, 0, R, 0); c.set_source_rgb(*(GOLD if q > 0 else (.80, .60, .22))); c.fill(); c.restore()

    def _boards(self, c, g, t, sp):
        _fill_grad(c, 0, 1060, 0, 1215, [(0, .27, .16, .10), (1, .50, .31, .17)])
        c.rectangle(-500, 1062, 2080, 153); c.fill()
        for i in range(-14, 15):
            c.move_to(540 + i * 62, 1062); c.line_to(540 + i * 88, 1215); c.set_source_rgba(.13, .07, .04, .55); c.set_line_width(2.2); c.stroke()
        if sp > .01:
            fx.light_pool(c, 540, 1134, 250, 46, (1, .92, .72), .80 * sp)
        _fill_grad(c, 0, 1213, 0, 1420, [(0, .33, .18, .10), (.12, .21, .11, .07), (1, .06, .03, .03)])
        c.rectangle(-500, 1213, 2080, 400); c.fill()
        _rect(c, -500, 1211, 2080, 7, (.93, .70, .36))
        for i in range(-5, 18):
            _rect(c, i * 92 - 20, 1226, 3, 220, (.10, .05, .03), .7)
        for i in range(9):                                                    # footlights in tin shells
            x = 540 + (i - 4) * 128
            fl = .92 + .08 * noise(t * 3, i)
            c.arc(x, 1212, 19, math.pi, 0); c.close_path(); c.set_source_rgb(.62, .45, .24); c.fill()
            c.arc(x, 1204, 7.5, 0, 7); c.set_source_rgb(1, .90, .62); c.fill()
            fx.glow_dot(g, x, 1196, 46, (1, .78, .42), .55 * fl)

    def _drape(self, c, x0, x1, y0, y1, t, n, seed, sway=1.0):
        """heavy red velvet: every fold has a lit side and a deep side, and it moves like cloth"""
        w = (x1 - x0) / n
        for i in range(n):
            xs = [x0 + w * j for j in (i, i + 1)]
            q = [(12 + 7 * math.sin(i * 2.1 + seed)) * math.sin(t * .8 + i * .9 + seed) * sway * .55 for _ in xs]
            a, b = xs[0], xs[1] + 1.2
            lg = cairo.LinearGradient(a, 0, b, 0)
            k = .84 + .16 * math.sin(i * 1.9 + seed)
            for u, v in ((0, .18), (.30, .66), (.46, .80), (.70, .44), (1, .13)):
                lg.add_color_stop_rgb(u, v * k, v * k * .075, v * k * .105)
            c.move_to(a, y0); c.line_to(b, y0)
            c.curve_to(b, lerp(y0, y1, .4), b + q[0], lerp(y0, y1, .75), b + q[0] * 1.2, y1 + 7 * math.sin(i * 1.3))
            c.line_to(a + q[0] * 1.2, y1 + 7 * math.sin(i * 1.3 - 1.3))
            c.curve_to(a + q[0], lerp(y0, y1, .75), a, lerp(y0, y1, .4), a, y0); c.close_path(); c.set_source(lg); c.fill()

    def _curtains(self, c, g, t):
        o = float(self.open(t)); v = (float(self.open(t + .06)) - float(self.open(t - .06))) / .12
        for s in (-1, 1):
            edge = lerp(8, 398, o)                                            # the inner edge, from the middle
            out = 760
            xa, xb = (540 - out, 540 - edge) if s < 0 else (540 + edge, 540 + out)
            self._drape(c, xa, xb, 120, 1206, t + s, 11, 1.7 * s, 1.0 + 2.0 * abs(v))
            x = xb if s < 0 else xa
            c.move_to(x, 120); c.line_to(x + 6 * math.sin(t * .8), 1206); c.set_source_rgb(.92, .68, .30); c.set_line_width(5); c.stroke()
        # valance with a gold fringe
        n = 7
        for i in range(n):
            a, b = -330 + i * 250, -330 + (i + 1) * 250
            dy = 5 * math.sin(t * .7 + i)
            c.move_to(a, 60); c.line_to(b, 60); c.line_to(b, 236); c.curve_to(b - 40, 330 + dy, a + 40, 330 + dy, a, 236); c.close_path()
            rg = cairo.RadialGradient((a + b) / 2, 150, 20, (a + b) / 2, 190, 170)
            rg.add_color_stop_rgb(0, .66, .06, .08); rg.add_color_stop_rgb(1, .20, .015, .03); c.set_source(rg); c.fill()
            for k in range(4):
                c.move_to(a + 30 + k * 63, 60); c.curve_to(a + 40 + k * 55, 170, a + 60 + k * 44, 250, (a + b) / 2, 300 + dy - abs(k - 1.5) * 9)
                c.set_source_rgba(.10, 0, .01, .34); c.set_line_width(5); c.stroke()
            c.move_to(a, 236); c.curve_to(a + 40, 330 + dy, b - 40, 330 + dy, b, 236); c.set_source_rgb(.94, .71, .32); c.set_line_width(9); c.stroke()
            for k in range(1, 24):
                u = k / 24; x = a + (b - a) * u; y = 236 + (94 + dy) * 3 * u * (1 - u) * .98
                c.move_to(x, y); c.line_to(x + 1.5 * math.sin(t * 1.3 + k * .4), y + 17)
            c.set_source_rgb(.80, .56, .22); c.set_line_width(4); c.stroke()
            c.arc(b, 246, 13, 0, 7); c.set_source_rgb(.96, .75, .36); c.fill(); c.move_to(b, 250); c.line_to(b + 3 * math.sin(t + i), 298); c.set_line_width(13); c.stroke()
        _fill_grad(c, 0, -800, 0, 62, [(0, .02, .01, .02), (1, .10, .05, .06)]); c.rectangle(-600, -800, 2280, 864); c.fill()
        _rect(c, -600, 52, 2280, 12, (.86, .63, .30))

    def back(self, F):
        t = F.t
        sp = float(self.spot(t))
        o = float(self.open(t))
        half = lerp(8, 398, o)                          # nothing glows through a closed curtain
        with F.layer(.86) as (c, g):
            g.save(); g.rectangle(540 - half * .97, -300, half * 1.94, 1700); g.clip()
            self._scenery(c, g, t)
            g.restore()
        with F.layer(1.0) as (c, g):
            self._boards(c, g, t, sp)
            g.save(); g.rectangle(540 - half, -300, half * 2, 1506); g.clip()
            after = self.opt("after")                  # the play is over: nobody, only her star on the boards
            for who in () if after else (self.tree, self.moon):
                J = who.joints(t)
                lux.lit(F, c, g, lambda cc, who=who: who.draw(cc, t), dict(F.lux, rim_a=.45), contact=(J["pelvis"][0], who.floor, 90)) if F.lux else who.draw(c, t)
            # the stage light goes down round the star, the beam finds her
            c.save(); c.set_operator(cairo.OPERATOR_MULTIPLY)
            rg = cairo.RadialGradient(540, 960, 170, 540, 960, 620)
            d = lerp(.40, .62, sp)
            rg.add_color_stop_rgb(0, *([lerp(.42, 1.0, sp)] * 3)); rg.add_color_stop_rgb(1, d, d * .94, d * 1.08)
            c.set_source(rg); c.rectangle(-600, -300, 2280, 1512); c.fill(); c.restore()
            J = self.girl.joints(t)
            draw = lambda cc: self.girl.draw(cc, t)
            if after:
                self._left_star(c)
            elif F.lux:
                lux.lit(F, c, g, draw, F.lux, contact=(J["pelvis"][0], 1130, 120))
            else:
                draw(c)
            if sp < 1:                                                        # before the light: she is a shape
                c.save(); c.set_operator(cairo.OPERATOR_MULTIPLY); q = lerp(.42, 1, sp)
                c.rectangle(-600, -300, 2280, 1512); c.set_source_rgb(q, q * .96, min(1, q * 1.12)); c.fill(); c.restore()
            if sp > .01:
                fx.light_cone(c, g, 540, -160, 90, 560, 1420, (1, .93, .76), .21 * sp, bloom=.5)
                c.save(); c.set_operator(cairo.OPERATOR_ADD)
                for i in range(46):                                           # dust turning in the beam
                    y = -100 + ((rand(i, 21) * 1250 + t * (7 + 9 * rand(i, 22))) % 1250)
                    x = 540 + (rand(i, 23) - .5) * lerp(90, 480, (y + 160) / 1420) + 14 * math.sin(t * .5 + i)
                    c.arc(x, y, 1.2 + 1.8 * rand(i, 24), 0, 7); c.set_source_rgba(1, .93, .75, (.12 + .30 * rand(i, 25)) * sp); c.fill()
                c.restore()
            g.restore()
            self._curtains(c, g, t)

    # ---------------------------------------------------------- the audience
    def _seat(self, c, x, y, w, h, card=False, t=0.0, lit=1.0):
        rr(c, x - w / 2 - 9, y - 9, w + 18, h + 40, 46); c.set_source_rgb(.075, .03, .03); c.fill()
        rr(c, x - w / 2, y, w, h + 40, 40)
        g = cairo.LinearGradient(0, y, 0, y + h)
        for u, v in ((0, .60), (.10, .40), (.55, .25), (1, .13)):
            g.add_color_stop_rgb(u, v * lit, v * .10 * lit, v * .12 * lit)
        c.set_source(g); c.fill()
        c.save(); rr(c, x - w / 2, y, w, h + 40, 40); c.clip()
        for i in range(1, 6):
            q = x - w / 2 + w * i / 6
            c.move_to(q, y + 14); c.line_to(q, y + h); c.set_source_rgba(.05, 0, .01, .30); c.set_line_width(6); c.stroke()
            c.move_to(q + 6, y + 16); c.line_to(q + 6, y + h); c.set_source_rgba(1, .45, .40, .07); c.set_line_width(4); c.stroke()
        c.restore()
        c.new_sub_path(); c.arc(x - w / 2 + 42, y + 42, 40, math.pi, 1.5 * math.pi); c.arc(x + w / 2 - 42, y + 42, 40, 1.5 * math.pi, 2 * math.pi)
        c.set_source_rgba(1, .72, .50, .75 * lit); c.set_line_width(4); c.stroke()
        if card:
            c.save(); c.translate(x, y + 92); c.rotate(-.045 + .006 * math.sin(t * 1.1))
            c.rectangle(-98 + 5, -58 + 8, 196, 116); c.set_source_rgba(0, 0, 0, .40); c.fill()
            c.rectangle(-98, -58, 196, 116); c.set_source_rgb(.98, .95, .86); c.fill()
            for s in (-1, 1):
                c.save(); c.translate(s * 88, -54); c.rotate(s * .75); _rect(c, -24, -8, 48, 16, (.93, .85, .60), .85); c.restore()
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.set_font_size(24); c.set_source_rgb(.22, .28, .62); c.set_line_width(4)

            def ln(*p):                                                       # a child's crayon
                c.move_to(*p[0]); [c.line_to(*q) for q in p[1:]]; c.stroke()
            c.set_line_width(10); c.set_source_rgb(.82, .13, .15)
            ln((-74, -30), (-73, 24)); c.move_to(-75, -30); c.curve_to(-28, -34, -28, 28, -73, 24); c.stroke()
            ln((-20, 26), (3, -31), (24, 25)); ln((-11, 7), (15, 6))
            ln((42, -31), (43, 24)); c.move_to(41, -31); c.curve_to(88, -34, 87, 27, 43, 24); c.stroke()
            c.set_line_width(4); c.set_source_rgb(.22, .30, .68)
            c.move_to(-64, 42); c.curve_to(-30, 36, 20, 48, 40, 41); c.stroke()
            _star(c, 62, 42, 11, .2); c.set_source_rgb(.95, .70, .16); c.fill()
            c.restore()

    def _viewer(self, c, x, y, r, t, kind, seed, turn=0.0):
        """somebody watching, seen from behind: the stage light runs round the edge of the head"""
        x += r * .10 * noise(t * .33, seed) + turn * r * .22
        y += r * .05 * math.sin(t * 1.5 + seed)
        tilt = .06 * noise(t * .27, seed + 5) + turn * .05
        body = {"mom": (.24, .13, .19), "man": (.13, .13, .18), "gran": (.20, .17, .24), "dad": (.16, .11, .10)}[kind]
        c.move_to(x - r * 1.75, y + r * 3.4); c.curve_to(x - r * 1.9, y + r * 1.35, x - r * .8, y + r * 1.15, x, y + r * 1.1)
        c.curve_to(x + r * .8, y + r * 1.15, x + r * 1.9, y + r * 1.35, x + r * 1.75, y + r * 3.4); c.close_path()
        c.set_source_rgb(*body); c.fill_preserve(); c.set_source_rgba(1, .72, .48, .55); c.set_line_width(4); c.stroke()
        c.save(); c.translate(x, y); c.rotate(tilt)
        skin = (.62, .53, .50)
        _rect(c, -r * .26, r * .6, r * .52, r * .75, tuple(v * .72 for v in skin))
        hair = {"mom": (.24, .14, .10), "man": (.12, .09, .09), "gran": (.56, .54, .57), "dad": (.20, .13, .09)}[kind]
        for s in (-1, 1):
            c.save(); c.translate(s * r * .98 - turn * r * .3, r * .15); c.scale(r * .15, r * .24); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgb(*skin); c.fill()
        if kind == "mom":
            c.arc(-turn * r * .55, -r * .82, r * .46, 0, 7); c.set_source_rgb(*hair); c.fill_preserve(); c.set_source_rgba(1, .74, .5, .6); c.set_line_width(4); c.stroke()
        c.arc(-turn * r * .10, 0, r, 0, 7)
        g = cairo.LinearGradient(0, -r, 0, r)
        g.add_color_stop_rgb(0, *[min(1, v * 1.55) for v in hair]); g.add_color_stop_rgb(.7, *hair)
        if kind in ("man", "dad"):
            g.add_color_stop_rgb(.86, *hair); g.add_color_stop_rgb(.90, *skin)
        g.add_color_stop_rgb(1, *(skin if kind in ("man", "dad") else hair)); c.set_source(g); c.fill()
        c.arc(-turn * r * .10, 0, r - 2, 1.12 * math.pi, 1.88 * math.pi); c.set_source_rgba(1, .80, .55, .85); c.set_line_width(5); c.stroke()
        if kind == "gran":
            for i in range(7):
                a = math.pi * (1.05 + .15 * i); c.arc(.82 * r * math.cos(a), .82 * r * math.sin(a), r * .30, 0, 7); c.set_source_rgb(*[v * (.85 + .04 * i) for v in hair]); c.fill()
        c.restore()

    def _left_star(self, c):
        """her costume, left on the boards"""
        c.save(); c.translate(560, 1128); c.transform(cairo.Matrix(1, 0, -.30, .42, 0, 0))
        _star(c, 10, 16, 112, .35); c.set_source_rgba(0, 0, 0, .5); c.fill()
        _star(c, 0, 0, 112, .35); c.set_source_rgb(.86, .62, .20); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(7); c.stroke()
        _star(c, 0, 0, 90, .35); c.set_source_rgba(1, .97, .75, .5); c.set_line_width(4); c.set_dash([12, 8]); c.stroke(); c.set_dash([]); c.restore()

    def _late(self, c, t, y):
        """he comes in wet, with flowers, and stops beside the empty seat; seen from behind"""
        from .nights import flowers
        p = Track.of(self.opt("late", [[0, 0], [1.2, 1, "out"]]))(t)            # 0 = still outside, 1 = at the seat
        bow = Track.of(self.opt("bow", 0.0), default_ease="sine_inout")(t)
        step = math.sin(p * math.pi * 3) * (1 - p) * 14
        x = lerp(1230, 850, p); r = 82; yy = y - 210 + abs(step) + bow * 20
        c.move_to(x - 178, y + 560); c.curve_to(x - 196, y + 140, x - 176, yy + 150 + bow * 16, x - 66, yy + 104); c.line_to(x + 66, yy + 104)
        c.curve_to(x + 176, yy + 150 + bow * 16, x + 196, y + 140, x + 178, y + 560); c.close_path()
        lg = cairo.LinearGradient(x - 190, 0, x + 190, 0); lg.add_color_stop_rgb(0, .30, .28, .38); lg.add_color_stop_rgb(.35, .16, .15, .22); lg.add_color_stop_rgb(1, .09, .08, .13); c.set_source(lg); c.fill_preserve(); c.set_source_rgba(.62, .70, 1, .75); c.set_line_width(5); c.stroke()
        c.move_to(x, yy + 130); c.line_to(x + 4, y + 560); c.set_source_rgba(0, 0, 0, .4); c.set_line_width(5); c.stroke()
        c.move_to(x - 74, yy + 112); c.curve_to(x - 40, yy + 150, x + 40, yy + 150, x + 74, yy + 112); c.line_to(x + 58, yy + 78); c.line_to(x - 58, yy + 78); c.close_path(); c.set_source_rgb(.20, .19, .27); c.fill_preserve(); c.set_source_rgba(.05, .04, .08, .9); c.set_line_width(4); c.stroke()
        c.save(); c.translate(x - 8 * bow, yy + bow * 34); c.rotate(-.05 - .10 * bow)
        for s in (-1, 1):
            c.save(); c.translate(s * r * .97, 12); c.scale(13, 20); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgb(.72, .66, .68); c.fill()
        c.arc(0, 0, r, 0, 7); c.set_source_rgb(.82, .77, .78); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
        c.move_to(-r * .96, 30); c.curve_to(-r * .72, 92, r * .72, 92, r * .96, 30); c.line_to(r, -20); c.line_to(-r, -20); c.close_path(); c.set_source_rgb(.20, .14, .13); c.fill()
        c.move_to(-r * 1.12, -4); c.curve_to(-r * 1.32, -r * 1.05, -r * .6, -r * 1.25, 0, -r * 1.24); c.curve_to(r * .6, -r * 1.25, r * 1.32, -r * 1.05, r * 1.12, -4); c.curve_to(r * .5, 16, -r * .5, 16, -r * 1.12, -4); c.close_path()
        lg = cairo.LinearGradient(-r, -r, r, 0); lg.add_color_stop_rgb(0, .40, .36, .42); lg.add_color_stop_rgb(1, .15, .12, .16); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
        c.move_to(-r * 1.05, -30); c.curve_to(-r * 1.15, -r * .95, -r * .55, -r * 1.15, 0, -r * 1.14); c.set_source_rgba(.70, .78, 1, .75); c.set_line_width(5); c.stroke()
        c.restore()
        for i in range(8):                                                     # rain still running off him
            per = .9 + rand(i, 2); u = ((t + rand(i, 3) * per) % per) / per
            c.arc(x - 150 + 300 * rand(i, 5), yy + 150 + 260 * u * u, 4, 0, 7); c.set_source_rgba(.75, .84, 1, .7 * (1 - u)); c.fill()
        flowers(c, x - 176, y + 60 + 70 * bow, 1.0, 2.75 + .2 * bow, t)
        c.arc(x - 158, y + 22 + 70 * bow, 27, 0, 7); c.set_source_rgb(.82, .77, .78); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()

    def _photo(self, c, g, t, x, y):
        """a proud father two seats on lifts his camera"""
        for t0 in self.opt("flash") or ():
            up = smoothstep(t0 - .75, t0 - .25, t) * (1 - smoothstep(t0 + .7, t0 + 1.3, t))
            if up <= 0:
                continue
            yy = y + 260 * (1 - up)
            for s in (-1, 1):
                c.move_to(x + s * 120, y + 330); c.line_to(x + s * 118, yy + 95); c.line_to(x + s * 58, yy + 22)
                c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgb(.16, .11, .10); c.set_line_width(50); c.stroke()
                c.arc(x + s * 56, yy + 20, 24, 0, 7); c.set_source_rgb(.64, .55, .51); c.fill()
            rr(c, x - 60, yy - 26, 120, 74, 10); c.set_source_rgb(.10, .09, .10); c.fill()
            rr(c, x - 26, yy - 58, 52, 34, 5); c.set_source_rgb(.18, .17, .18); c.fill()
            _rect(c, x - 60, yy - 4, 120, 5, (.55, .50, .46))
            dt = t - t0
            if 0 <= dt < .5:
                fx.glow_dot(g, x, yy - 42, 190, (.9, .95, 1), .8 * math.exp(-dt * 11))

    def front(self, F):
        t = F.t
        fo = float(self.focus(t))
        # their own sheet, so that the lens can be soft on them while the stage is sharp, and the other way round
        sheet = lux._buf("crowd"); lux._clear(sheet)
        c = cairo.Context(sheet); F.cam.apply(c, t, 1.22)
        g = F.glow; g.save(); g.identity_matrix(); F.cam.apply(g, t, 1.22, scale=.5)
        y = 1318
        for x, kind, sd in () if self.opt("after") else ((205, "mom", 1.0), (875, "man", 2.4), (1210, "gran", 6.1), (-130, "dad", 3.3)):
            self._viewer(c, x, y - 66, 74 if kind != "man" else 80, t, kind, sd, float(self.mom(t)) if kind == "mom" else 0.0)
            if kind == "man":
                self._photo(c, g, t, x, y - 120)
        for x in (-130, 205, 540, 875, 1210):
            self._seat(c, x, y, 306, 420, card=x == 540, t=t, lit=1.12 if x == 540 else .82)
        if self.opt("after"):
            self._late(c, t, y)
        g.restore(); sheet.flush()
        b = lerp(7.0, 0.0, fo)
        if fo > .05:
            small, k = lux.blurred(F.surf, 0.8 + 1.4 * smoothstep(.05, 1, fo), scale=2, name="stageblur")
            lux._paint_scaled(F.ctx, small, k, alpha=smoothstep(.05, .5, fo)); F.surf.flush()
        o = F.ctx; o.save(); o.identity_matrix()
        if b > 1.4:
            small, k = lux.blurred(sheet, b, scale=2, name="crowdblur"); lux._paint_scaled(o, small, k)
        else:
            o.set_source_surface(sheet, 0, 0); o.paint()
        o.restore()

    def light(self, F):
        t = F.t
        for t0 in self.opt("flash") or ():
            dt = t - t0
            if 0 <= dt < .45:
                with F.screen() as (c, g):
                    c.set_operator(cairo.OPERATOR_ADD); c.set_source_rgba(.85, .92, 1, .16 * math.exp(-dt * 11)); c.paint()

    def ambience(self, dur):
        return [("cafe", 0.06)]


from .sets import SETS  # noqa: E402

SETS["school_play"] = SchoolPlay
