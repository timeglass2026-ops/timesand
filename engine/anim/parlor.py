"""anim.parlor: Grandpa's room, seen close: he in his chesterfield, the child on the leather stool by the fire.

Options: "gp": his acting track (anim/gentleman.py), "kid": the child's (anim/alive.py), "puffs": [[t, length, dx, dy]]
smoke he breathes out, "bare": true = without the dark glasses, "gp_blinks", "kid_blinks", "len" (s), "rain".
"""
import math

import cairo

from .core import clamp, lerp, noise, rand
from . import fx, lux, oldmoney as om
from .rig import rr
from .sets import Set, SETS, _fill_grad, _rect, soft_shadow, wingback, curtain, city_window
from .alive import Act, Person, LINE, limb, FILL
from .gentleman import Gentleman, Smoke
from .stage import star_costume, _star


def pyjama(c, who, J, t, lag):
    h = who.h
    (px, py), (cx, cy) = J["pelvis"], J["chest"]
    w = who.b["tw"] * h * 1.16

    def shape():
        c.move_to(cx - w * .46, cy + .018 * h); c.curve_to(cx - w * .72, lerp(cy, py, .5), px - w * .70, py - .01 * h, px - w * .66, py + .035 * h)
        c.curve_to(px - w * .2, py + .055 * h, px + w * .2, py + .055 * h, px + w * .66, py + .035 * h)
        c.curve_to(px + w * .70, py - .01 * h, cx + w * .72, lerp(cy, py, .5), cx + w * .46, cy + .018 * h); c.curve_to(cx + w * .2, cy - .01 * h, cx - w * .2, cy - .01 * h, cx - w * .46, cy + .018 * h); c.close_path()
    shape(); c.set_source_rgb(.24, .38, .62); c.fill()
    c.save(); shape(); c.clip()
    for i in range(1, 6):
        y = lerp(cy, py + .04 * h, i / 5.6)
        c.move_to(px - w, y); c.curve_to(px - w * .3, y + .014 * h, px + w * .3, y + .014 * h, px + w, y); c.set_source_rgb(.90, .87, .78); c.set_line_width(.016 * h); c.stroke()
    c.restore()
    shape(); c.set_source_rgb(*LINE); c.set_line_width(.012 * h); c.stroke()


pyjama.arms_front = True


class Parlor(Set):
    name = "parlor"
    grade = "warm"
    floor = 1500.0
    bloom = 0.62
    CX, S = 372.0, 1.22
    lux = dict(dir=(-0.45, -0.89), rim=(1.0, 0.78, 0.48), rim_a=0.85, shadow_a=0.42, air=0.04, dof=7.0)

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        dur = float(self.opt("len", 5.0))
        self.talk = lambda t: 0.0
        px, py = self.CX - 30 * self.S, self.floor - 168 * self.S - 40
        self.gp = Gentleman(Gentleman.acting(self.opt("gp") or [], dur, seed=1.3), 850, (px, py), lambda t: self.talk(t),
                            self.opt("gp_blinks") or (1.1, 3.4), self.floor, not self.opt("bare"))
        self.kid = Person(Act(self.opt("kid") or [], dur, seed=3.1), 560, 838, 1530, dur, "boy", pyjama, sit=196,
                          blinks=self.opt("kid_blinks") or (.9, 2.7), shoes=(.55, .33, .20))
        self.smoke = Smoke(lambda t: self.gp.joints(t)["tip"], lambda t: self.gp.joints(t)["mouth"], self.opt("puffs") or (), seed=2.0)
        # the little star of 1981, in a gold frame on the mantelpiece
        self.star = Person(Act([[-1, {"face": "grin", "eye": 1, "lx": -.21, "ly": .17, "rx": .225, "ry": -.20, "tilt": -5}]], .1), 148, 0, 0, .1, "pigtails", star_costume)
        self._still = None

    def _room(self, c, g, t):
        _fill_grad(c, 0, -400, 0, 1500, [(0, .085, .045, .035), (.5, .19, .10, .07), (1, .15, .075, .05)])
        c.rectangle(-900, -500, 3000, 2010); c.fill()
        # window on the wet night, between the books and the fire
        om.library(c, g, -330, 60, 760, 1440, t, seed=7.0, rows=8, ornaments={1: [("clock", 0.40)], 2: [("globe", 0.72)], 3: [("lion", 0.40)]})

    def _fireside(self, c, g, t):
        x0, x1 = 610, 1090
        fl = .82 + .18 * noise(t * 5, 2)
        # panelled chimney breast with the portrait over it
        _fill_grad(c, x0, 0, x1, 0, [(0, .13, .07, .05), (.2, .25, .135, .09), (1, .17, .09, .06)]); c.rectangle(x0 - 30, -500, 900, 2010); c.fill()
        for yy, hh in ((60, 330), (430, 330)):
            rr(c, x0 + 20, yy, 440, hh, 6); c.set_source_rgba(0, 0, 0, .30); c.set_line_width(6); c.stroke(); rr(c, x0 + 26, yy + 6, 428, hh - 12, 5); c.set_source_rgba(1, .75, .45, .13); c.set_line_width(3); c.stroke()
        # city window, tall and narrow, in place of a picture
        city_window(c, g, x0 + 110, 330, 262, 430, t, seed=3.0, rain=float(self.opt("rain", .6)), moon=True, frame=(.20, .12, .07))
        curtain(c, x0 + 62, 300, 74, 500, t, col=(.42, .06, .07), seed=1.0); curtain(c, x0 + 346, 300, 74, 500, t, col=(.42, .06, .07), seed=2.0, side=-1)
        _rect(c, x0 + 40, 292, 400, 12, (.78, .56, .26))
        # mantel in dark marble
        _rect(c, x0 - 44, 852, 560, 30, (.36, .27, .23)); _rect(c, x0 - 44, 850, 560, 6, (.72, .55, .42)); _rect(c, x0 - 30, 882, 530, 640, (.17, .125, .115))
        for q in (x0 + 2, x1 - 72):
            rr(c, q, 910, 60, 600, 8); _fill_grad(c, q, 0, q + 60, 0, [(0, .30, .22, .19), (.5, .22, .16, .14), (1, .13, .09, .085)]); c.fill()
        c.new_path(); c.move_to(x0 + 80, 1510); c.line_to(x0 + 80, 1040); c.curve_to(x0 + 80, 960, x1 - 90, 960, x1 - 90, 1040); c.line_to(x1 - 90, 1510); c.close_path()
        c.set_source_rgb(.035, .015, .015); c.fill_preserve(); c.set_source_rgb(.62, .44, .22); c.set_line_width(7); c.stroke()
        fx.fire(c, None, (x0 + x1) / 2 - 4, 1476, 250, 250, t, seed=3.0); fx.glow_dot(g, (x0 + x1) / 2, 1400, 210, (1, .5, .16), .22 * fl)
        for k, (a, b, r_) in enumerate(((700, 1470, .10), (760, 1450, -.14), (730, 1486, .02))):
            c.save(); c.translate(a + 80, b + 8); c.rotate(r_); rr(c, -120, -14, 240, 30, 14); c.set_source_rgb(.15, .07, .045); c.fill(); c.restore()
        fx.room_light(c, (x0 + x1) / 2, 1330, 560, (1, .42, .12), .13 * fl)
        # mantel: her photo, a carriage clock, a candle
        self._photo(c, 712, 850)
        om.mantel_clock(c, g, 935, 850, t, .62)
        for cx in (640, 1040):
            _rect(c, cx - 8, 790, 16, 60, (.93, .88, .76)); c.save(); c.translate(cx, 850); c.scale(1, .35); c.arc(0, 0, 24, 0, 7); c.restore(); c.set_source_rgb(.80, .58, .26); c.fill()
            f = 1 + .12 * noise(t * 6, cx); c.move_to(cx, 756 - 8 * f); c.curve_to(cx + 11, 776, cx + 8, 790, cx, 790); c.curve_to(cx - 8, 790, cx - 11, 776, cx, 756 - 8 * f); c.set_source_rgb(1, .86, .50); c.fill()
            fx.glow_dot(g, cx, 774, 70, (1, .72, .36), .55 * f)

    def _photo(self, c, x, y):
        c.save(); c.translate(x, y); c.rotate(-.04)
        c.rectangle(-58, -150, 116, 150); c.set_source_rgb(.80, .58, .25); c.fill(); c.rectangle(-58, -150, 116, 150); c.set_source_rgb(.30, .18, .07); c.set_line_width(4); c.stroke()
        c.rectangle(-46, -138, 92, 126); c.clip(); c.set_source_rgb(.20, .14, .34); c.paint()
        _rect(c, -46, -30, 92, 30, (.46, .28, .16)); _rect(c, -46, -138, 14, 126, (.6, .06, .08)); _rect(c, 32, -138, 14, 126, (.6, .06, .08))
        c.translate(0, -18); c.scale(.76, .76); self.star.draw(c, 0.0); c.restore()

    def back(self, F):
        t = F.t
        with F.layer(.80) as (c, g):
            self._room(c, g, t)
        with F.layer(.90) as (c, g):
            self._fireside(c, g, t)
            curtain(c, 470, -60, 150, 1560, t, col=(.40, .05, .06), seed=4.0)
        with F.layer(1.0) as (c, g):
            fl = .85 + .15 * noise(t * 5, 2)
            _fill_grad(c, 0, 1498, 0, 2100, [(0, .27, .14, .085), (1, .07, .035, .025)]); c.rectangle(-900, 1498, 3000, 900); c.fill()
            for i in range(-14, 22):
                c.move_to(540 + i * 80, 1498); c.line_to(540 + i * 160, 2100); c.set_source_rgba(0, 0, 0, .25); c.set_line_width(3); c.stroke()
            c.save(); c.translate(560, 1600); c.scale(1, .17)
            for R, col in ((820, (.30, .04, .05)), (780, (.74, .53, .25)), (764, (.40, .05, .06)), (640, (.74, .53, .25)), (628, (.22, .05, .09)), (430, (.70, .48, .22)), (420, (.42, .06, .07))):
                c.arc(0, 0, R, 0, 7); c.set_source_rgb(*col); c.fill()
            for i in range(36):
                a = i * math.pi / 18; c.save(); c.translate(702 * math.cos(a), 702 * math.sin(a)); c.rotate(a); c.scale(1, 1); c.move_to(0, -34); c.line_to(26, 0); c.line_to(0, 34); c.line_to(-26, 0); c.close_path(); c.restore(); c.set_source_rgba(.85, .62, .32, .75); c.fill()
            c.restore()
            fx.light_pool(c, 850, 1530, 420, 60, (1, .45, .15), .34 * fl)
            # the reading lamp behind his shoulder
            lx = 92
            _rect(c, lx - 5, 720, 10, 790, (.62, .45, .22)); c.save(); c.translate(lx, 1504); c.scale(1, .22); c.arc(0, 0, 66, 0, 7); c.restore(); c.set_source_rgb(.45, .31, .15); c.fill()
            fx.light_cone(c, None, lx, 716, 190, 760, 860, (1, .74, .42), .13)
            c.move_to(lx - 104, 724); c.line_to(lx - 58, 566); c.line_to(lx + 58, 566); c.line_to(lx + 104, 724); c.close_path()
            lg = cairo.LinearGradient(lx - 104, 0, lx + 104, 0); lg.add_color_stop_rgb(0, .72, .44, .20); lg.add_color_stop_rgb(.45, 1, .86, .58); lg.add_color_stop_rgb(1, .74, .45, .20); c.set_source(lg); c.fill()
            for q in range(-4, 5):
                c.move_to(lx + q * 13, 566); c.line_to(lx + q * 23, 724)
            c.set_source_rgba(.55, .30, .12, .35); c.set_line_width(3); c.stroke()
            _rect(c, lx - 104, 720, 208, 7, (.55, .36, .16)); _rect(c, lx - 58, 562, 116, 6, (.55, .36, .16))
            fx.glow_dot(g, lx, 670, 250, (1, .72, .40), .50)
            self._chair_and_he(F, c, g, t)
            self._child(F, c, g, t)

    def _chair_and_he(self, F, c, g, t):
        J = self.gp.joints(t)
        soft_shadow(c, self.CX + 30, 1506, 330, 44, .65)
        col = (.46, .135, .085)

        def back(cc):
            c2 = cc
            c2.save(); c2.translate(78, -30); wingback(c2, self.CX, self.floor, self.S * .97, 1, "front", col=tuple(v * .55 for v in col)); c2.restore()
            wingback(c2, self.CX - 14, self.floor, self.S * 1.06, 1, "back", col=col)
        s = F.lux
        run = (lambda d, **k: lux.lit(F, c, g, d, s, **k)) if s else (lambda d, **k: d(c))
        run(back, rim_scale=.7)

        def he(cc):
            self.gp.draw_body(cc, g, t, J)
            self.gp.draw_cane(cc, g, t, J)
            self.gp.draw_far(cc, g, t, J)
            self.gp._head(cc, J, t)
        run(he, shadow_scale=.7)
        run(lambda cc: wingback(cc, self.CX, self.floor, self.S, 1, "front", col=col), rim_scale=.6, shadow_scale=.5)
        run(lambda cc: self.gp.draw_near(cc, g, t, J), shadow_scale=.5)

    def _child(self, F, c, g, t):
        x = 838
        soft_shadow(c, x, 1536, 190, 30, .6)
        # leather stool with brass nails
        rr(c, x - 128, 1346, 256, 172, 34); lg = cairo.LinearGradient(0, 1346, 0, 1518); lg.add_color_stop_rgb(0, .50, .20, .11); lg.add_color_stop_rgb(1, .17, .06, .04); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(7); c.stroke()
        for i in range(15):
            c.arc(x - 112 + i * 16, 1396, 4, 0, 7); c.set_source_rgb(.92, .70, .32); c.fill()
        s = dict(F.lux, dir=(.35, -.94), rim=(1, .62, .30)) if F.lux else None
        lux.lit(F, c, g, lambda cc: self.kid.draw(cc, t), s) if s else self.kid.draw(c, t)

    def front(self, F):
        t = F.t
        sheet = lux._buf("smoke2"); lux._clear(sheet)
        sc = cairo.Context(sheet); F.cam.apply(sc, t, 1.0)
        self.smoke.thread(sc, t, 850); self.smoke.cloud(sc, t, 850); sheet.flush()
        small, k = lux.blurred(sheet, 5, scale=2, name="smoke2b"); lux._paint_scaled(F.ctx, small, k)
        # whisky on the low table right in front of us, out of focus
        fg = lux._buf("glass2"); lux._clear(fg)
        c = cairo.Context(fg); F.cam.apply(c, t, 1.35)
        c.save(); c.translate(230, 1850); c.scale(1, .22); c.arc(0, 0, 420, 0, 7); c.restore(); c.set_source_rgb(.14, .065, .045); c.fill()
        c.save(); c.translate(230, 1840); c.scale(1, .21); c.arc(0, 0, 410, 0, 7); c.restore(); c.set_source_rgb(.30, .15, .09); c.fill()
        g = F.glow; g.save(); g.identity_matrix(); F.cam.apply(g, t, 1.35, scale=.5)
        om.decanter(c, g, 60, 1834, 1.15, fill=.55); om.tumbler(c, g, 250, 1858, 1.35, fill=.45); g.restore(); fg.flush()
        small, k = lux.blurred(fg, 5, scale=2, name="glass2b"); lux._paint_scaled(F.ctx, small, k)

    def light(self, F):
        t = F.t
        with F.layer(1.0) as (c, g):
            fl = .85 + .15 * noise(t * 5, 2)
            fx.room_light(c, 900, 1330, 800, (1, .45, .15), .05 * fl); fx.room_light(c, 92, 680, 900, (1, .72, .40), .12)
            fx.dust(c, t, 0, 500, 620, 1400, n=34, a=.35, seed=5)

    def tip_world(self, t):
        """the glowing end of his cigar: the smoke that turns into the story rises from here"""
        return self.gp.joints(t)["tip"][:2]

    def ambience(self, dur):
        return [("fire", 0.10), ("rain", 0.08)]


SETS["parlor"] = Parlor
