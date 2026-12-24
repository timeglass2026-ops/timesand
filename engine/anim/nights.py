"""anim.nights: two night scenes that face the camera, for figures of anim/alive.py.

  deal_office   an 1981 office in the rain: he is on the telephone behind his desk, the wall clock runs ahead, and the
                play's invitation lies in front of us
  night_drive   an old sedan coming at us through the rain: he behind the wheel, flowers on the seat beside him

Options: "act": acting track, "waves", "blinks", "len"; deal_office: "clock": track of the time in hours, "focus": 0..1
(1 = the invitation is sharp); night_drive: "speed": track 0..1, "steer": track in degrees, "stop": time he brakes.
"""
import math

import cairo

from .core import clamp, lerp, smoothstep, noise, rand, Track
from . import fx, lux, oldmoney as om
from .rig import rr
from .sets import Set, SETS, _fill_grad, _rect, soft_shadow, city_window
from .alive import Act, Person, LINE, FILL, limb
from .gentleman import Gentleman, GOLD
from .stage import _star

ADULT = dict(r=0.120, torso=0.255, leg=0.40, arm=(0.165, 0.155), w=0.070, aw=0.064, tw=0.135, sh=0.088, hip=0.042)


class _Cap:
    """Grandpa's flat cap on a younger head: the cap is how you know him at every age"""

    def __init__(self, r):
        self.r = r


def flat_cap(c, who, J, t):
    k = _Cap(who.b["r"] * who.h)
    # pushed back a little, so the brows can act under the peak
    Gentleman._cap(k, c, dict(J, p=dict(J["p"], nod=J["p"]["nod"] * .5)), lambda lon, lat, R=1.0: who._on_head_at(J, lon, lat - 15, R))


def moustache(c, who, J, r):
    """a young man's moustache"""
    for s in (-1, 1):
        a, b, m = who._on_head(J, 0, 21), who._on_head(J, s * 13, 19), who._on_head(J, s * 24, 28)
        n = who._on_head(J, s * 12, 28)
        c.move_to(*a[:2]); c.curve_to(*b[:2], *b[:2], *m[:2]); c.curve_to(*n[:2], *n[:2], *who._on_head(J, 0, 27)[:2]); c.close_path()
    c.set_source_rgb(.22, .14, .10); c.fill()


def _jacket(c, who, J, t, lag, shirt_only=False):
    h = who.h
    (px, py), (cx, cy) = J["pelvis"], J["chest"]
    w = who.b["tw"] * h
    u = J["p"]["body"] / 90.0

    def body(k=1.0):
        c.move_to(cx - w * .66 * k, cy + .040 * h); c.curve_to(cx - w * .45, cy - .012 * h, cx - w * .2, cy - .028 * h, cx, cy - .028 * h)
        c.curve_to(cx + w * .2, cy - .028 * h, cx + w * .45, cy - .012 * h, cx + w * .66 * k, cy + .040 * h)
        c.curve_to(cx + w * .82 * k, lerp(cy, py, .5), px + w * .74 * k, py, px + w * .76 * k, py + .07 * h)
        c.line_to(px - w * .76 * k, py + .07 * h); c.curve_to(px - w * .74 * k, py, cx - w * .82 * k, lerp(cy, py, .5), cx - w * .66 * k, cy + .040 * h); c.close_path()
    body(); c.set_source_rgb(*LINE); c.set_line_width(.026 * h); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    col = (.90, .88, .84) if shirt_only else (.20, .20, .27)
    body(); lg = cairo.LinearGradient(cx - w, 0, cx + w, 0); lg.add_color_stop_rgb(0, *[v * .78 for v in col]); lg.add_color_stop_rgb(.4, *col); lg.add_color_stop_rgb(1, *[v * .70 for v in col]); c.set_source(lg); c.fill()
    m = cx + u * w * .5
    if not shirt_only:
        c.move_to(cx - w * .26, cy - .024 * h); c.line_to(m, cy + .150 * h); c.line_to(cx + w * .26, cy - .024 * h); c.close_path(); c.set_source_rgb(.94, .92, .88); c.fill()
    else:                                                                      # braces over the shirt
        for s in (-1, 1):
            c.move_to(cx + s * w * .42, cy - .010 * h); c.curve_to(cx + s * w * .46, lerp(cy, py, .4), px + s * w * .40, lerp(cy, py, .8), px + s * w * .38, py + .06 * h)
            c.set_source_rgb(.36, .10, .10); c.set_line_width(.020 * h); c.stroke()
    q = lag[0] * .5
    c.move_to(m - .013 * h, cy - .008 * h); c.line_to(m + .013 * h, cy - .008 * h); c.line_to(m + .009 * h, cy + .018 * h); c.line_to(m + .022 * h + q, cy + .125 * h); c.line_to(m + q, cy + .150 * h); c.line_to(m - .022 * h + q, cy + .125 * h); c.line_to(m - .009 * h, cy + .018 * h); c.close_path()
    c.set_source_rgb(.60, .09, .10); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(.006 * h); c.stroke()
    if not shirt_only:
        for s in (-1, 1):
            c.move_to(cx + s * w * .26, cy - .026 * h); c.line_to(cx + s * w * .52, cy + .046 * h); c.line_to(cx + s * w * .36, cy + .056 * h); c.line_to(m + s * .004 * h, cy + .158 * h); c.close_path()
            c.set_source_rgb(.27, .27, .36); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(.007 * h); c.stroke()


def suit(c, who, J, t, lag):
    _jacket(c, who, J, t, lag)


def shirt(c, who, J, t, lag):
    _jacket(c, who, J, t, lag, True)


suit.arms_front = shirt.arms_front = True
suit.sleeve, shirt.sleeve = (.20, .20, .27), (.90, .88, .84)


def young(act, h, x, floor, dur, coat=suit, sit=None, blinks=()):
    p = Person(act, h, x, floor, dur, None, coat, ADULT, blinks, sit)
    p.hat, p.lip = flat_cap, moustache
    return p


# ------------------------------------------------------------------ the office
class DealOffice(Set):
    name = "deal_office"
    grade = "night"
    floor = 1700.0
    bloom = 0.6
    lux = dict(dir=(-0.55, -0.83), rim=(1.0, 0.80, 0.50), rim_a=0.75, shadow_a=0.40, air=0.03, dof=6.0)

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        dur = float(self.opt("len", 5.0))
        self.clock, self.focus = Track.of(self.opt("clock", 7.0)), Track.of(self.opt("focus", 0.0))
        self.man = young(Act(self.opt("act") or [], dur, self.opt("waves") or (), seed=1.9), 900, 500, 1640, dur, shirt, 420, self.opt("blinks") or (1.4, 3.0))

    def ambience(self, dur):
        return [("rain", 0.12), ("clock", 0.10)]

    def _clock(self, c, g, x, y, R, hours, t):
        c.arc(x + 10, y + 16, R * 1.06, 0, 7); c.set_source_rgba(0, 0, 0, .35); c.fill()
        c.arc(x, y, R * 1.06, 0, 7); c.set_source_rgb(.52, .33, .16); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(5); c.stroke()
        c.arc(x, y, R * .90, 0, 7); c.set_source_rgb(.97, .93, .82); c.fill_preserve(); c.set_source_rgb(.25, .15, .08); c.set_line_width(4); c.stroke()
        for i in range(60):
            a = i * math.pi / 30; b = i % 5 == 0
            c.move_to(x + R * .84 * math.sin(a), y - R * .84 * math.cos(a)); c.line_to(x + R * (.70 if b else .79) * math.sin(a), y - R * (.70 if b else .79) * math.cos(a)); c.set_source_rgb(.18, .12, .10); c.set_line_width(R * (.045 if b else .015)); c.stroke()
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for a, L, w, col in ((hours * math.pi / 6, .48, .075, (.12, .09, .09)), (hours * 2 * math.pi, .72, .050, (.12, .09, .09)), (math.floor(t * 1.0) * math.pi / 30 + hours * 9, .76, .016, (.80, .12, .10))):
            c.move_to(x - R * .12 * math.sin(a), y + R * .12 * math.cos(a)); c.line_to(x + R * L * math.sin(a), y - R * L * math.cos(a)); c.set_source_rgb(*col); c.set_line_width(R * w); c.stroke()
        c.arc(x, y, R * .06, 0, 7); c.set_source_rgb(.80, .12, .10); c.fill()

    def back(self, F):
        t = F.t
        with F.layer(.55) as (c, g):
            city_window(c, g, 40, 200, 640, 860, t, seed=8.0, rain=1.0, moon=False, frame=(.10, .08, .08))
            for i in range(26):                                               # far traffic, soft
                x = 60 + 600 * ((rand(i, 1) + t * .02 * (1 if i % 2 else -1)) % 1); fx.glow_dot(g, x, 1000 + 40 * rand(i, 2), 26, (1, .7, .4) if i % 2 else (1, .25, .2), .5)
        with F.layer(.82) as (c, g):
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            _fill_grad(c, 0, -300, 0, 1500, [(0, .055, .060, .105), (1, .115, .10, .135)]); c.rectangle(-900, -600, 3000, 2400); c.rectangle(110, 260, 470, 770); c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
            for i in range(-4, 22):                                           # striped wallpaper
                if not 1 < i < 7:
                    _rect(c, i * 84, -600, 34, 2400, (.55, .55, .75), .035)
            for k in range(13):                                               # blinds, half drawn up
                _rect(c, 100, 262 + k * 21, 490, 11, (.38, .32, .27)); _rect(c, 100, 262 + k * 21, 490, 3, (.66, .56, .44))
            for x, y, w, h in ((100, 246, 490, 16), (100, 1028, 490, 22), (96, 246, 16, 800), (576, 246, 16, 800), (338, 540, 12, 490)):
                _rect(c, x, y, w, h, (.23, .16, .13))
            # filing cabinets, certificate, clock
            for x in (690, 850):
                _rect(c, x, 960, 150, 700, (.20, .24, .25)); c.rectangle(x, 960, 150, 700); c.set_source_rgb(.07, .08, .09); c.set_line_width(5); c.stroke()
                for k in range(3):
                    rr(c, x + 14, 985 + k * 190, 122, 165, 5); c.set_source_rgb(.26, .31, .32); c.fill(); _rect(c, x + 50, 1040 + k * 190, 50, 12, (.72, .66, .52))
            for i, col in enumerate(((.60, .42, .22), (.35, .15, .12), (.55, .52, .42))):
                _rect(c, 706 + i * 6, 934 - i * 24, 118, 24, col)
            om.brass_globe(c, g, 925, 960, 50, t)
            self._clock(c, g, 800, 580, 128, float(self.clock(t)), t)
        with F.layer(1.0) as (c, g):
            # high-backed chair, he, the desk
            rr(c, 352, 800, 300, 620, 70); lg = cairo.LinearGradient(352, 0, 652, 0); lg.add_color_stop_rgb(0, .20, .075, .06); lg.add_color_stop_rgb(.5, .40, .13, .09); lg.add_color_stop_rgb(1, .16, .06, .05); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(8); c.stroke()
            for i in range(3):
                for j in range(4):
                    c.arc(422 + i * 80, 880 + j * 90, 7, 0, 7); c.set_source_rgb(.10, .03, .03); c.fill()
            J = self.man.joints(t)

            def he(cc):
                self.man.draw(cc, t); self._receiver(cc, J)
            lux.lit(F, c, g, he, F.lux, shadow_scale=.7) if F.lux else he(c)
            self._cord(c, J, t)
            self._desk(c, g, t)

    def _receiver(self, c, J):
        h = self.man.h
        x, y = J["rha"]
        a = -math.pi / 2 + J["ha"] + .10
        c.save(); c.translate(x - .012 * h, y); c.rotate(a)
        for grow, col in ((.012 * h, LINE), (0, (.13, .11, .12))):
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.move_to(-.085 * h, -.030 * h); c.curve_to(-.05 * h, .022 * h, .05 * h, .022 * h, .085 * h, -.030 * h); c.set_source_rgb(*col); c.set_line_width(.030 * h + grow); c.stroke()
            for s in (-1, 1):
                c.save(); c.translate(s * .085 * h, -.036 * h); c.scale(.034 * h + grow / 2, .024 * h + grow / 2); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill()
        c.move_to(-.05 * h, .004 * h); c.curve_to(-.02 * h, .014 * h, .02 * h, .014 * h, .05 * h, .004 * h); c.set_source_rgba(1, .9, .8, .35); c.set_line_width(.005 * h); c.stroke()
        c.restore()
        self.man._hand(c, J, "r", 1)

    def _cord(self, c, J, t):
        x0, y0 = J["rha"][0] + 6, J["rha"][1] + 84
        x1, y1 = 838, 1196
        n = 90
        for i in range(n + 1):
            u = i / n
            x = lerp(x0, x1, u) + 60 * math.sin(math.pi * u) + 11 * math.cos(u * 90)
            y = lerp(y0, y1, u) + 150 * math.sin(math.pi * u) + 9 * math.sin(u * 90)
            (c.move_to if i == 0 else c.line_to)(x, y)
        c.set_source_rgb(.10, .08, .09); c.set_line_width(5); c.stroke()

    def _desk(self, c, g, t):
        top = 1236
        c.move_to(-200, top); c.line_to(1280, top); c.line_to(1500, 1420); c.line_to(-420, 1420); c.close_path()
        lg = cairo.LinearGradient(0, top, 0, 1420); lg.add_color_stop_rgb(0, .25, .125, .08); lg.add_color_stop_rgb(1, .47, .255, .15); c.set_source(lg); c.fill()
        _rect(c, -420, 1420, 1920, 26, (.62, .36, .20)); _fill_grad(c, 0, 1446, 0, 2100, [(0, .30, .155, .095), (1, .08, .04, .03)]); c.rectangle(-420, 1446, 1920, 800); c.fill()
        for x in (-60, 330, 720):
            rr(c, x, 1490, 340, 330, 8); c.set_source_rgba(0, 0, 0, .30); c.set_line_width(6); c.stroke(); rr(c, x + 130, 1530, 80, 16, 8); c.set_source_rgb(.80, .60, .30); c.fill()
        fx.light_pool(c, 236, 1312, 330, 74, (1, .82, .52), .62)
        # contract and pen
        c.save(); c.translate(330, 1318); c.transform(cairo.Matrix(1, 0, -.35, .52, 0, 0)); c.rotate(-.06)
        _rect(c, -120, -130, 250, 260, (.10, .05, .03), .5); _rect(c, -128, -138, 250, 260, (.96, .93, .85))
        for i in range(8):
            _rect(c, -104, -112 + i * 22, 200 - 50 * (i % 3 == 2), 5, (.45, .42, .42), .8)
        c.move_to(-60, 92); c.curve_to(-40, 50, -20, 120, 0, 84); c.curve_to(14, 64, 20, 110, 60, 86); c.set_source_rgb(.12, .18, .50); c.set_line_width(6); c.stroke(); c.restore()
        # telephone body
        c.move_to(766, 1300); c.curve_to(772, 1236, 790, 1212, 838, 1210); c.curve_to(886, 1212, 904, 1236, 912, 1300); c.close_path(); c.set_source_rgb(.13, .11, .12); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(6); c.stroke()
        c.save(); c.translate(838, 1262); c.scale(1, .72); c.arc(0, 0, 38, 0, 7); c.set_source_rgb(.88, .82, .70); c.fill()
        for i in range(10):
            a = i * .56 + .4; c.arc(27 * math.cos(a), 27 * math.sin(a), 5.6, 0, 7); c.set_source_rgb(.15, .12, .12); c.fill()
        c.restore()
        # banker's lamp
        _rect(c, 92, 1010, 10, 270, (.78, .58, .27)); c.save(); c.translate(97, 1284); c.scale(1, .26); c.arc(0, 0, 66, 0, 7); c.restore(); c.set_source_rgb(.68, .48, .21); c.fill()
        c.move_to(-16, 1040); c.curve_to(-10, 960, 40, 944, 110, 944); c.curve_to(182, 944, 228, 960, 236, 1040); c.close_path()
        lg = cairo.LinearGradient(0, 944, 0, 1040); lg.add_color_stop_rgb(0, .07, .33, .20); lg.add_color_stop_rgb(1, .26, .66, .38); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(6); c.stroke()
        _rect(c, -16, 1036, 252, 9, (1, .93, .70)); fx.glow_dot(g, 110, 1052, 150, (1, .82, .50), .55); fx.light_cone(c, None, 110, 1044, 230, 560, 300, (1, .82, .52), .22)
        # coffee gone cold
        rr(c, 640, 1250, 66, 66, 10); c.set_source_rgb(.92, .89, .82); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(5); c.stroke(); c.arc(712, 1282, 17, -1.4, 1.4); c.stroke(); c.save(); c.translate(673, 1253); c.scale(1, .3); c.arc(0, 0, 30, 0, 7); c.restore(); c.set_source_rgb(.20, .11, .07); c.fill()

    def front(self, F):
        t = F.t
        fo = float(self.focus(t))
        s = lux._buf("card"); lux._clear(s)
        c = cairo.Context(s); F.cam.apply(c, t, 1.12)
        c.save(); c.translate(716, 1640); c.rotate(.10)
        c.rectangle(-196, -128, 400, 262); c.set_source_rgba(0, 0, 0, .45); c.fill()
        c.rectangle(-204, -138, 400, 262); c.set_source_rgb(.99, .955, .85); c.fill_preserve(); c.set_source_rgb(.30, .18, .12); c.set_line_width(4); c.stroke()
        c.select_font_face("Limelight"); c.set_source_rgb(.62, .09, .11); c.set_font_size(47)
        for s_, y, sz, col in (("SCHOOL PLAY", -72, 47, (.62, .09, .11)), ("TONIGHT 7 PM", -18, 38, (.20, .16, .30))):
            c.set_font_size(sz); e = c.text_extents(s_); c.move_to(-4 - e.width / 2, y); c.set_source_rgb(*col); c.show_text(s_)
        _star(c, -132, 62, 44, -.15); c.set_source_rgb(.98, .77, .24); c.fill_preserve(); c.set_source_rgb(.45, .28, .10); c.set_line_width(5); c.stroke()
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgb(.20, .30, .72); c.set_line_width(9)

        def ln(*p):
            c.move_to(*p[0]); [c.line_to(*q) for q in p[1:]]; c.stroke()
        for w, x in (("D", -60), ("A", 0), ("D", 62)):                         # crayon: DAD!
            if w == "D":
                ln((x, 30), (x + 1, 92)); c.move_to(x - 2, 30); c.curve_to(x + 50, 26, x + 50, 96, x + 1, 92); c.stroke()
            else:
                ln((x, 92), (x + 22, 28), (x + 42, 92)); ln((x + 9, 70), (x + 34, 69))
        ln((128, 28), (126, 70)); c.arc(126, 90, 5, 0, 7); c.fill()
        c.restore(); s.flush()
        b = lerp(9, 0, fo)
        o = F.ctx
        if fo > .05:
            sm, k = lux.blurred(F.surf, 1 + 7 * fo, scale=4, name="ofb"); lux._paint_scaled(o, sm, k, alpha=smoothstep(.05, .5, fo)); F.surf.flush()
        if b > 1.4:
            sm, k = lux.blurred(s, b, scale=2, name="cardb"); lux._paint_scaled(o, sm, k)
        else:
            o.save(); o.identity_matrix(); o.set_source_surface(s, 0, 0); o.paint(); o.restore()


# ------------------------------------------------------------------ the drive
def flowers(c, x, y, s, rot=0.0, t=0.0):
    """a bunch of flowers in paper"""
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    c.move_to(-46, -20); c.line_to(0, 118); c.line_to(46, -20); c.close_path(); c.set_source_rgb(.93, .86, .72); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(5); c.stroke()
    c.move_to(-14, 62); c.line_to(16, 58); c.set_source_rgb(.80, .14, .16); c.set_line_width(12); c.stroke()
    for i, (fx_, fy, r, col) in enumerate(((-36, -36, 21, (.95, .42, .50)), (34, -40, 21, (.98, .74, .30)), (0, -64, 24, (.96, .92, .88)), (-18, -26, 20, (.88, .18, .24)), (20, -20, 20, (.95, .48, .56)), (-4, -40, 17, (.98, .80, .34)))):
        w = 1.5 * math.sin(t * 2 + i)
        for k in range(6):
            a = k * math.pi / 3 + i
            c.arc(fx_ + w + r * .55 * math.cos(a), fy + r * .55 * math.sin(a), r * .46, 0, 7); c.set_source_rgb(*col); c.fill()
        c.arc(fx_ + w, fy, r * .34, 0, 7); c.set_source_rgb(.60, .34, .12); c.fill()
    c.restore()


class NightDrive(Set):
    name = "night_drive"
    grade = "night"
    floor = 1700.0
    bloom = 0.7
    lux = dict(dir=(0.1, -1.0), rim=(0.75, 0.85, 1.0), rim_a=0.55, shadow_a=0.3, air=0.05, dof=5.0)

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        dur = float(self.opt("len", 5.0))
        self.speed, self.steer = Track.of(self.opt("speed", 1.0)), Track.of(self.opt("steer", 0.0), default_ease="sine_inout")
        self.stop = self.opt("stop")
        # distance driven, worked out once so that braking slows everything together
        self.dist, s = [0.0], 0.0
        for i in range(int((dur + 2) * 120)):
            s += float(self.speed(i / 120.0)) / 120.0; self.dist.append(s)
        self.man = young(Act(self.opt("act") or [], dur, seed=2.7), 620, 668, 1128, dur, suit, 200, self.opt("blinks") or (1.9,))

    def d(self, t):
        f = clamp(t * 120, 0, len(self.dist) - 1.01); i = int(f)
        return self.dist[i] + (self.dist[i + 1] - self.dist[i]) * (f - i)

    def bounce(self, t):
        v = float(self.speed(max(0, t)))
        y = 5.0 * noise(self.d(max(0, t)) * 4.0, 3.0) * min(1, v)
        dip = 0.0
        if self.stop is not None and t > self.stop:                            # the nose dives, comes up and settles
            q = t - float(self.stop); dip = 26 * math.exp(-q * 3.2) * math.sin(q * 9.5) * min(1, q * 9)
        return y, dip

    def back(self, F):
        t = F.t
        d = self.d(max(0, t))
        with F.layer(.45) as (c, g):
            _fill_grad(c, 0, -200, 0, 1100, [(0, .02, .025, .065), (.7, .075, .07, .17), (1, .22, .13, .22)]); c.rectangle(-900, -900, 3000, 2600); c.fill()
        with F.layer(.85) as (c, g):
            vx, vy = 540, 640
            # street fronts and lamps running away from us
            for s in (-1, 1):
                for i in range(13, -1, -1):
                    z = (i - (d * 2.2) % 1.0) + 1.0                            # nearest = 1; the car runs forward, so they recede
                    z = i + (d * 2.2) % 1.0 + .55
                    k = 1.0 / z
                    idx = i - math.floor(d * 2.2)
                    x0, x1 = vx + s * 900 * k, vx + s * 900 / (z + .92)
                    hh = (900 + 700 * rand(idx, 3 + s)) * k
                    hh1 = (900 + 700 * rand(idx, 3 + s)) / (z + .92)
                    b0, b1 = vy + 560 * k, vy + 560 / (z + .92)
                    f = clamp(1 - z / 14)
                    c.move_to(x0, b0); c.line_to(x0, b0 - hh); c.line_to(x1, b1 - hh1); c.line_to(x1, b1); c.close_path()
                    c.set_source_rgb(.05 + .03 * f + .10 * (1 - f), .045 + .02 * f + .06 * (1 - f), .10 + .03 * f + .10 * (1 - f)); c.fill()
                    for a in range(3):
                        for b_ in range(6):
                            if rand(a * 7 + b_ * 13 + idx * 31, 5 + s) > .52:
                                u0, u1 = .14 + a * .29, .14 + a * .29 + .16
                                v0, v1 = .12 + b_ * .15, .12 + b_ * .15 + .09
                                P = lambda u, v: (lerp(x0, x1, u), lerp(lerp(b0, b1, u), lerp(b0 - hh, b1 - hh1, u), v))
                                c.move_to(*P(u0, v0)); c.line_to(*P(u1, v0)); c.line_to(*P(u1, v1)); c.line_to(*P(u0, v1)); c.close_path()
                                c.set_source_rgba(1, .76 + .12 * rand(a + b_, idx), .42, .30 + .45 * f); c.fill()
            _fill_grad(c, 0, vy, 0, 1500, [(0, .13, .10, .17), (.3, .06, .055, .10), (1, .035, .035, .07)]); c.move_to(vx, vy); c.line_to(vx - 1900, 1800); c.line_to(vx + 1900, 1800); c.close_path(); c.fill()
            for i in range(12, -1, -1):
                z = i + (d * 1.1) % 1.0 + .5; k = 1 / z
                for s in (-1, 1):
                    x, y = vx + s * 560 * k, vy + 560 * k
                    top = y - 760 * k
                    c.move_to(x, y); c.line_to(x, top); c.curve_to(x, top - 60 * k, x - s * 40 * k, top - 80 * k, x - s * 110 * k, top - 76 * k); c.set_source_rgb(.10, .09, .13); c.set_line_width(max(1, 13 * k)); c.stroke()
                    lx, ly = x - s * 120 * k, top - 70 * k
                    c.save(); c.translate(lx, ly); c.scale(1, .5); c.arc(0, 0, 26 * k, 0, 7); c.restore(); c.set_source_rgb(1, .88, .62); c.fill()
                    fx.glow_dot(g, lx, ly, 130 * k + 6, (1, .70, .38), .75)
                    c.save(); c.translate(lx, vy + 560 * k); c.scale(1, 2.2); rg = cairo.RadialGradient(0, 0, 0, 0, 0, 90 * k); rg.add_color_stop_rgba(0, 1, .66, .34, .36); rg.add_color_stop_rgba(1, 1, .6, .3, 0); c.set_source(rg); c.arc(0, 0, 90 * k, 0, 7); c.fill(); c.restore()
                w = 16 * k; y0, y1 = vy + 560 * k, vy + 560 / (z + .42)        # lane marks
                c.move_to(vx - w, y0); c.line_to(vx + w, y0); c.line_to(vx + 16 / (z + .42), y1); c.line_to(vx - 16 / (z + .42), y1); c.close_path(); c.set_source_rgba(.95, .85, .62, .6); c.fill()
        with F.layer(1.0) as (c, g):
            self._car(F, c, g, t)

    def _car(self, F, c, g, t):
        by, dip = self.bounce(t)
        st = float(self.steer(t))
        c.save(); c.translate(540 - st * .9, 1200 + by); c.rotate(st * .0011 + .002 * noise(t * 2.1, 8)); c.translate(-540, -1200)
        g.save(); g.translate(540 - st * .9, 1200 + by); g.translate(-540, -1200)
        soft_shadow(c, 540, 1476, 560, 60, .8)
        for x in (92, 852):
            rr(c, x, 1310, 136, 190, 30); c.set_source_rgb(.03, .03, .035); c.fill()
        c.translate(0, dip); g.translate(0, dip)
        P1, P2 = (.30, .055, .075), (.60, .115, .13)
        # cabin
        c.move_to(196, 760); c.curve_to(230, 610, 250, 560, 330, 544); c.curve_to(450, 528, 630, 528, 750, 544); c.curve_to(830, 560, 850, 610, 884, 760); c.line_to(948, 1010); c.line_to(132, 1010); c.close_path()
        lg = cairo.LinearGradient(0, 530, 0, 800); lg.add_color_stop_rgb(0, *P2); lg.add_color_stop_rgb(1, *P1); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(9); c.stroke()

        def glass():
            c.move_to(206, 960); c.curve_to(224, 800, 258, 640, 300, 606); c.curve_to(420, 586, 660, 586, 780, 606); c.curve_to(822, 640, 856, 800, 874, 960); c.curve_to(660, 982, 420, 982, 206, 960); c.close_path()
        glass(); c.set_source_rgb(.035, .035, .065); c.fill()
        c.save(); glass(); c.clip()
        # back window: the street we leave behind
        rr(c, 330, 640, 420, 150, 30); c.set_source_rgb(.12, .10, .20); c.fill()
        c.save(); rr(c, 330, 640, 420, 150, 30); c.clip()
        for i in range(9):
            k = ((rand(i, 5) + t * .10 * float(self.speed(t))) % 1); x = 540 + (rand(i, 6) - .5) * 460 * (1 - k * .8)
            rg = cairo.RadialGradient(x, 700 - 20 * k, 0, x, 700 - 20 * k, 26); rg.add_color_stop_rgba(0, 1, .74, .42, .55); rg.add_color_stop_rgba(1, 1, .6, .3, 0); c.set_source(rg); c.arc(x, 700 - 20 * k, 26, 0, 7); c.fill()
        c.restore()
        for x in (412, 668):                                                   # seats
            rr(c, x - 96, 720, 192, 330, 46); c.set_source_rgb(.23, .115, .09); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(6); c.stroke(); rr(c, x - 50, 672, 100, 70, 24); c.set_source_rgb(.27, .135, .10); c.fill_preserve(); c.stroke()
        flowers(c, 402, 880 + by * .6, 1.25, .16 + .02 * math.sin(t * 3) + st * .004, t)
        J = self.man.joints(t)
        self.man.draw(c, t)
        # the lamps of the street slide over his face
        q = (self.d(max(0, t)) * 1.1) % 1.0
        a = math.sin(math.pi * q) ** 3
        c.save(); c.set_operator(cairo.OPERATOR_ADD); rg = cairo.RadialGradient(700, 600 + 420 * q, 0, 700, 600 + 420 * q, 330); rg.add_color_stop_rgba(0, 1, .68, .36, .20 * a); rg.add_color_stop_rgba(1, 1, .6, .3, 0); c.set_source(rg); c.paint(); c.restore()
        if self.stop is not None:
            r_ = smoothstep(float(self.stop) - .1, float(self.stop) + .25, t)
            c.save(); c.set_operator(cairo.OPERATOR_ADD); c.set_source_rgba(.75, .05, .06, .07 * r_); c.paint(); c.restore()
        # wheel, his hands on it
        wx, wy = 668, 932
        for grow, col in ((9, LINE), (0, (.16, .12, .12))):
            c.save(); c.translate(wx, wy); c.scale(1, .82); c.arc(0, 0, 100, 0, 7); c.restore(); c.set_source_rgb(*col); c.set_line_width(17 + grow); c.stroke()
        for k in (0, 2.3, -2.3):
            a_ = -math.pi / 2 + k + math.pi + st * D2; c.move_to(wx, wy); c.line_to(wx + 96 * math.cos(a_), wy + 79 * math.sin(a_)); c.set_source_rgb(.16, .12, .12); c.set_line_width(13); c.stroke()
        c.arc(wx, wy, 25, 0, 7); c.set_source_rgb(.62, .46, .22); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(5); c.stroke()
        for n, s in (("l", -1), ("r", 1)):
            self.man._hand(c, J, n, s)
        # rain on the glass, swept off by the wipers
        ang = [self._wiper(t), self._wiper(t - .02)]
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(90):
            x, per = 215 + 650 * rand(i, 11), 1.1 + rand(i, 12)
            u = ((t + 9 + rand(i, 13) * per) % per) / per
            y = 600 + 370 * rand(i, 14) - 20 * u * (1 + 2 * rand(i, 15))
            sw = any(abs(self._sector(x, y, px_) - ang[0]) < .16 for px_ in (330, 650))
            if sw:
                continue
            r_ = 2 + 4.0 * rand(i, 16); al = .55 * math.sin(math.pi * u)
            c.arc(x, y, r_, 0, 7); c.set_source_rgba(.80, .86, 1, al * .55); c.fill(); c.arc(x - r_ * .3, y - r_ * .3, r_ * .35, 0, 7); c.set_source_rgba(1, 1, 1, al); c.fill()
        c.restore()
        c.save(); glass(); c.clip(); c.set_operator(cairo.OPERATOR_ADD)        # sheen that travels up the glass
        for o in (0, .5):
            q2 = (self.d(max(0, t)) * 1.1 + o) % 1.0; yy = 980 - 420 * q2
            c.move_to(180, yy + 60); c.curve_to(420, yy, 660, yy, 900, yy + 60); c.set_source_rgba(1, .74, .46, .10 * math.sin(math.pi * q2)); c.set_line_width(46); c.stroke()
        c.restore()
        glass(); c.set_source_rgb(.72, .70, .72); c.set_line_width(9); c.stroke(); glass(); c.set_source_rgb(*LINE); c.set_line_width(3); c.stroke()
        for px_ in (330, 650):
            a = ang[0]; L = 262
            x1, y1 = px_ + L * math.sin(a), 974 - L * math.cos(a) * .98
            c.move_to(px_, 974); c.line_to(x1, y1); c.set_source_rgb(.03, .03, .04); c.set_line_width(9); c.stroke(); c.move_to(px_ + 60 * math.sin(a) + 5, 974 - 60 * math.cos(a)); c.line_to(x1 + 5, y1); c.set_source_rgb(.45, .45, .50); c.set_line_width(3); c.stroke()
        # bonnet
        c.move_to(132, 1010); c.curve_to(300, 966, 780, 966, 948, 1010); c.curve_to(1000, 1060, 1010, 1120, 1012, 1180); c.line_to(68, 1180); c.curve_to(70, 1120, 80, 1060, 132, 1010); c.close_path()
        lg = cairo.LinearGradient(0, 980, 0, 1190); lg.add_color_stop_rgb(0, .72, .17, .18); lg.add_color_stop_rgb(.4, .47, .085, .105); lg.add_color_stop_rgb(1, .25, .045, .06); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(9); c.stroke()
        for s in (-1, 1):
            c.move_to(540 + s * 120, 985); c.curve_to(540 + s * 150, 1050, 540 + s * 165, 1110, 540 + s * 170, 1178); c.set_source_rgba(.10, .01, .02, .55); c.set_line_width(5); c.stroke(); c.move_to(540 + s * 128, 990); c.curve_to(540 + s * 158, 1050, 540 + s * 173, 1110, 540 + s * 178, 1178); c.set_source_rgba(1, .60, .55, .30); c.set_line_width(4); c.stroke()
        c.move_to(530, 1000); c.line_to(550, 1000); c.line_to(546, 1160); c.line_to(534, 1160); c.close_path(); c.set_source_rgb(.85, .82, .80); c.fill()
        # nose: grille, lamps, bumper, plate
        rr(c, 62, 1176, 956, 176, 34); lg = cairo.LinearGradient(0, 1176, 0, 1352); lg.add_color_stop_rgb(0, .45, .08, .10); lg.add_color_stop_rgb(1, .18, .03, .045); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(9); c.stroke()
        rr(c, 330, 1200, 420, 118, 14); c.set_source_rgb(.05, .045, .055); c.fill_preserve(); c.set_source_rgb(.80, .78, .78); c.set_line_width(8); c.stroke()
        for i in range(1, 20):
            _rect(c, 330 + i * 21, 1208, 6, 102, (.62, .61, .64))
        for x in (134, 258, 822, 946):
            c.arc(x, 1260, 54, 0, 7); c.set_source_rgb(.80, .78, .78); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(5); c.stroke(); c.arc(x, 1260, 43, 0, 7); c.set_source_rgb(1, .97, .84); c.fill()
            fx.glow_dot(g, x, 1260, 190, (1, .86, .58), .50)
        rr(c, 30, 1350, 1020, 62, 26); lg = cairo.LinearGradient(0, 1350, 0, 1412); lg.add_color_stop_rgb(0, .95, .94, .95); lg.add_color_stop_rgb(.45, .55, .55, .62); lg.add_color_stop_rgb(1, .20, .20, .25); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(8); c.stroke()
        rr(c, 436, 1364, 208, 74, 8); c.set_source_rgb(.95, .88, .62); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(6); c.stroke()
        c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(44); e = c.text_extents("TG 1981"); c.move_to(540 - e.width / 2 - e.x_bearing, 1418); c.set_source_rgb(.16, .14, .34); c.show_text("TG 1981")
        c.restore(); g.restore()

    def ambience(self, dur):
        return [("rain", 0.30), ("hum", 0.10)]

    @staticmethod
    def _sector(x, y, px_):
        return math.atan2(x - px_, 974 - y)

    def _wiper(self, t):
        return 1.42 - 1.86 * (.5 - .5 * math.cos(2 * math.pi * 1.25 * t))

    def front(self, F):
        t = F.t
        d = self.d(max(0, t))
        with F.layer(1.0) as (c, g):                                           # wet road under the lamps, spray
            for x in (134, 258, 822, 946):
                c.save(); c.translate(x, 1520); c.scale(1, 3.4); rg = cairo.RadialGradient(0, 0, 0, 0, 0, 74); rg.add_color_stop_rgba(0, 1, .88, .62, .34); rg.add_color_stop_rgba(1, 1, .8, .5, 0); c.set_source(rg); c.arc(0, 0, 74, 0, 7); c.fill(); c.restore()
            for i in range(44):
                per = .55 + .35 * rand(i, 3); u = ((t + rand(i, 4)) % per) / per; s = -1 if i % 2 else 1
                v = float(self.speed(max(0, t)))
                x = 540 + s * (400 + 300 * u * v + 30 * rand(i, 5)); y = 1490 - 130 * v * math.sin(math.pi * u) * rand(i, 6)
                c.arc(x, y, 3 + 5 * rand(i, 7), 0, 7); c.set_source_rgba(.75, .82, 1, .38 * (1 - u) * min(1, v)); c.fill()
        with F.screen() as (c, g):
            fx.rain(c, t, 1.0, wind=-.06)


D2 = math.pi / 180
SETS["deal_office"] = DealOffice
SETS["night_drive"] = NightDrive
