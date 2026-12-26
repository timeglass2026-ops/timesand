"""anim.don: Grandpa as one of the figures of anim/alive.py: round head, big soft beard, mitten hands, the same outline as
everybody else, so he can act with his whole body. His marks stay: flat cap, dark glasses, white beard, pinstripe
three-piece, gold watch, cigar.

  Don(act, h, x, floor, dur, sit=height of the seat, talk=mouth(t), shades=True, off=None)
      off     time he takes the glasses off: from then on they are in his right hand (move the hand to his face first)
  extra channels: drag, blow (0..1 he draws on the cigar / lets the smoke out), low (the glasses slide down)
The cigar is in his left hand (screen left); bring that hand to his lips and it turns to his mouth by itself: LIPS.
"""
import math

import cairo

from .core import clamp, lerp, smoothstep, noise
from . import fx
from .alive import Act, CHANNELS, Drag, Person, LINE
from .gentleman import Gentleman, SUIT, SUIT_D, GOLD

D = math.pi / 180
SKIN = (0.985, 0.905, 0.835)
BODY = dict(r=0.138, torso=0.262, leg=0.40, arm=(0.170, 0.160), w=0.088, aw=0.076, tw=0.165, sh=0.112, hip=0.050)
CH = dict(CHANNELS, drag=(0.0, 2.2, 1.0, 0.0), blow=(0.0, 3.0, 1.0, 0.0), low=(0.0, 2.0, 0.9, 0.0), point=(0.0, 2.4, 0.8, 0.05),
          lx=(-0.235, 1.55, 0.78, 0.09), ly=(0.150, 1.55, 0.78, 0.07), rx=(0.235, 1.55, 0.78, 0.09), ry=(0.150, 1.55, 0.78, 0.07),
          yaw=(0.0, 1.35, 0.88, 0.05), nod=(0.0, 1.45, 0.88, 0.06), lean=(0.0, 1.15, 0.80, 0.0))
LIPS = {"lx": -.112, "ly": -.030}


def three_piece(c, who, J, t, lag):
    h = who.h
    (px, py), (cx, cy) = J["pelvis"], J["chest"]
    w = who.b["tw"] * h
    u = J["p"]["body"] / 90.0
    br = .006 * J["p"]["breath"]

    def body(k=1.0):
        c.move_to(cx - w * .30, cy - .034 * h)
        c.curve_to(cx - w * .62, cy - .020 * h, cx - w * .84, cy + .004 * h, cx - w * .88 * k, cy + .060 * h)
        c.curve_to(cx - w * (1.00 + br) * k, lerp(cy, py, .5), px - w * .98 * k, py - .02 * h, px - w * .92 * k, py + .030 * h)
        c.curve_to(px - w * .4, py + .050 * h, px + w * .4, py + .050 * h, px + w * .92 * k, py + .030 * h)
        c.curve_to(px + w * .98 * k, py - .02 * h, cx + w * (1.00 + br) * k, lerp(cy, py, .5), cx + w * .88 * k, cy + .060 * h)
        c.curve_to(cx + w * .84, cy + .004 * h, cx + w * .62, cy - .020 * h, cx + w * .30, cy - .034 * h); c.close_path()
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    body(); c.set_source_rgb(*LINE); c.set_line_width(.026 * h); c.stroke()
    body(); lg = cairo.LinearGradient(cx - w, 0, cx + w, 0)
    for o, k in ((0, .85), (.45, 1.35), (.8, 1.55), (1, 1.1)):
        lg.add_color_stop_rgb(o, *[v * k for v in SUIT])
    c.set_source(lg); c.fill()
    c.save(); body(); c.clip()
    for i in range(-7, 8):                                                     # pinstripes follow the belly
        s = i / 7.0
        c.move_to(cx + s * w * .95, cy - .04 * h); c.curve_to(cx + s * w * 1.12, lerp(cy, py, .4), px + s * w * 1.10, lerp(cy, py, .8), px + s * w, py + .09 * h)
    c.set_source_rgba(.95, .82, .74, .22); c.set_line_width(.0036 * h); c.stroke()
    m = cx + u * w * .7                                                         # the front turns with the body
    q = lag[0] * .35
    # waistcoat, shirt
    c.move_to(m - w * .34, cy - .03 * h); c.line_to(m - w * .44, lerp(cy, py, .5)); c.line_to(m - w * .30, py + .09 * h); c.line_to(m + w * .30, py + .09 * h); c.line_to(m + w * .44, lerp(cy, py, .5)); c.line_to(m + w * .34, cy - .03 * h); c.close_path()
    lg = cairo.LinearGradient(m - w * .4, 0, m + w * .4, 0); lg.add_color_stop_rgb(0, .22, .15, .15); lg.add_color_stop_rgb(.6, .36, .25, .23); lg.add_color_stop_rgb(1, .24, .17, .17); c.set_source(lg); c.fill()
    c.move_to(m - w * .30, cy - .04 * h); c.line_to(m, cy + .118 * h); c.line_to(m + w * .30, cy - .04 * h); c.close_path(); c.set_source_rgb(.985, .965, .93); c.fill()
    # tie
    c.move_to(m - .015 * h, cy - .010 * h); c.line_to(m + .015 * h, cy - .010 * h); c.line_to(m + .010 * h, cy + .020 * h); c.line_to(m + .024 * h + q, cy + .098 * h); c.line_to(m + q, cy + .118 * h); c.line_to(m - .024 * h + q, cy + .098 * h); c.line_to(m - .010 * h, cy + .020 * h); c.close_path()
    c.set_source_rgb(.70, .10, .12); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(.006 * h); c.stroke()
    c.move_to(m - .006 * h, cy + .03 * h); c.line_to(m - .010 * h + q, cy + .09 * h); c.set_source_rgba(1, .7, .62, .5); c.set_line_width(.006 * h); c.stroke()
    for s in (-1, 1):                                                          # lapels
        c.move_to(m + s * w * .28, cy - .040 * h); c.line_to(m + s * w * .62, cy + .012 * h); c.line_to(m + s * w * .56, cy + .046 * h); c.line_to(m + s * w * .66, cy + .056 * h)
        c.curve_to(m + s * w * .60, cy + .12 * h, m + s * w * .46, cy + .17 * h, m + s * w * .36, cy + .205 * h); c.curve_to(m + s * w * .34, cy + .12 * h, m + s * w * .30, cy + .05 * h, m + s * w * .28, cy - .040 * h); c.close_path()
        c.set_source_rgb(.26, .215, .245); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(.007 * h); c.stroke()
    for i in range(3):
        c.arc(m, cy + (.145 + .042 * i) * h, .0075 * h, 0, 7); c.set_source_rgb(*GOLD); c.fill()
    a, b = (m, cy + .19 * h), (m + w * .34, cy + .175 * h)
    c.move_to(*a); c.curve_to(a[0] + w * .1 + q, a[1] + .045 * h, b[0] - w * .1 + q, b[1] + .055 * h, *b); c.set_source_rgb(*GOLD); c.set_line_width(.007 * h); c.stroke()
    x, y = m - w * .62, cy + .085 * h                                          # pocket square
    c.move_to(x - .022 * h, y); c.line_to(x - .012 * h, y - .024 * h); c.line_to(x + .002 * h, y - .010 * h); c.line_to(x + .014 * h, y - .026 * h); c.line_to(x + .022 * h, y); c.close_path(); c.set_source_rgb(.80, .13, .15); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(.005 * h); c.stroke()
    c.restore()
    _lap(c, who, J, h)


def _lap(c, who, J, h):
    """he SITS: the thighs come towards us over the hem of the jacket, the knees are the nearest thing"""
    col = three_piece.trousers
    for n, s in (("l", -1), ("r", 1)):
        (hx, hy), (kx, ky) = J[n + "hip"], J[n + "kn"]
        a, R0, R1 = math.atan2(ky - hy, kx - hx), .062 * h, .070 * h
        nx, ny = -math.sin(a), math.cos(a)

        def thigh(k=0.0):
            c.new_sub_path(); c.arc(kx, ky, R1 + k, a - math.pi / 2, a + math.pi / 2); c.arc(hx, hy - .010 * h, R0 + k, a + math.pi / 2, a + 3 * math.pi / 2); c.close_path()
        thigh(.012 * h); c.set_source_rgb(*LINE); c.fill()
        thigh(); g = cairo.RadialGradient(kx - .012 * h, ky - .026 * h, .008 * h, kx, ky, .125 * h)
        g.add_color_stop_rgb(0, *[v * 1.75 for v in col]); g.add_color_stop_rgb(.55, *col); g.add_color_stop_rgb(1, *[v * .62 for v in col]); c.set_source(g); c.fill()
        c.save(); thigh(); c.clip()
        for i in (-.62, -.22, .18, .58):                                       # stripes run over the knee and down
            c.move_to(kx + i * R1 * 1.05 - s * .075 * h, ky - .075 * h); c.curve_to(kx + i * R1 * 1.1 - s * .03 * h, ky - .060 * h, kx + i * R1 * 1.15, ky - .03 * h, kx + i * R1 * 1.1, ky + .08 * h)
        c.set_source_rgba(.95, .82, .74, .20); c.set_line_width(.0036 * h); c.stroke(); c.restore()


def _cuff(c, who, J, n):
    h, w = who.h, who.b["aw"] * who.h
    (ex, ey), (hx, hy) = J[n + "el"], J[n + "ha"]
    a = math.atan2(hy - ey, hx - ex)
    c.save(); c.translate(hx, hy); c.rotate(a)
    c.rectangle(-.030 * h, -w * .60, .030 * h, w * 1.20); c.set_source_rgb(.985, .965, .93); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(.009 * h); c.stroke()
    if n == "l":
        c.rectangle(-.052 * h, -w * .60, .020 * h, w * 1.2); c.set_source_rgb(.82, .58, .20); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(.008 * h); c.stroke()
        c.arc(-.042 * h, 0, .030 * h, 0, 7); c.set_source_rgb(*GOLD); c.fill_preserve(); c.set_source_rgb(*LINE); c.stroke(); c.arc(-.042 * h, 0, .020 * h, 0, 7); c.set_source_rgb(1, .98, .90); c.fill()
        for q in (-1.2, .5):
            c.move_to(-.042 * h, 0); c.line_to(-.042 * h + .014 * h * math.cos(q), .014 * h * math.sin(q))
        c.set_source_rgb(.15, .1, .1); c.set_line_width(.005 * h); c.stroke()
    c.restore()


three_piece.arms_front = True
three_piece.sleeve = tuple(v * 1.45 for v in SUIT)
three_piece.trousers = tuple(v * 1.2 for v in SUIT)
three_piece.cuff = _cuff


class Don(Person):
    skin, dangle = SKIN, 0.12

    def __init__(self, act, h=980.0, x=350.0, floor=1500.0, dur=5.0, sit=250.0, talk=None, blinks=(), shades=True, off=None):
        self._shades, self.off, self.talk, self.t = shades, off, talk, 0.0
        super().__init__(act, h, x, floor, dur, None, three_piece, BODY, blinks, sit, (.40, .20, .13))
        self.r = self.b["r"] * self.h
        self.fluff = Drag(lambda t: self.joints(t)["head"], dur, 1.6, 0.30)

    @staticmethod
    def acting(keys, dur, waves=(), seed=0.0):
        return Act(keys, dur, waves, seed, channels=CH)

    @property
    def shades(self):
        return self._shades and not (self.off is not None and self.t >= self.off)

    def joints(self, t, p=None):
        J = super().joints(t, p)
        h, b = self.h, J["p"]["body"] / 90.0
        px, py = J["pelvis"]
        for n, s in (("l", -1), ("r", 1)):
            tap = max(0.0, math.sin(t * 2 * math.pi * .9)) ** 6 * .010 * h if s > 0 else 0.0     # one foot taps now and then
            J[n + "hip"] = (px + s * .046 * h, py + .018 * h)
            J[n + "kn"] = (px + (s * .112 + b * .10) * h, py + .046 * h - tap)
            J[n + "an"] = (px + (s * .122 + b * .06) * h, self.floor - .040 * h - tap)
        return J

    def mouth(self, t):
        return self._on_head(self.joints(t), 0, 36)[:2]

    def _cig(self, J):
        """(x, y, angle, length) of the cigar in his hand; near the lips it turns so that its end is in his mouth"""
        h = self.h
        x, y = J["lha"]
        mx, my, _ = self._on_head(J, -6, 37)
        q = 1 - smoothstep(.075 * h, .24 * h, math.hypot(x - mx, y - my))
        a = lerp(-112 + J["p"]["lean"], -190, q) * D
        gx, gy = x + .010 * h * math.cos(a), y - .020 * h * (1 - q)
        return gx, gy, a, q

    def tip(self, t):
        x, y, a, _ = self._cig(self.joints(t))
        return x + .112 * self.h * math.cos(a), y + .112 * self.h * math.sin(a)

    # ------------------------------------------------------------ drawing
    def _head(self, c, J, t):
        p, r = J["p"], self.r
        self.t = t
        hx, hy = J["head"]
        ha = J["ha"]
        on = lambda lon, lat, R=1.0: self._on_head_at(J, lon, lat, R)
        lw = r * .085
        talk = max(self.talk(t) if self.talk else 0.0, .40 * p["blow"], .8 * p["open"])
        jaw = talk * r * .12
        ny = math.sin(p["yaw"] * D)
        for s in (-1, 1):                                                      # ears
            x, y, f = on(s * 94, 4)
            if f > -.6:
                c.arc(x, y, r * .17, 0, 7); c.set_source_rgb(*[v * .95 for v in SKIN]); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(lw); c.stroke()
        c.arc(hx, hy, r + lw, 0, 7); c.set_source_rgb(*LINE); c.fill()
        g = cairo.RadialGradient(hx - r * .2, hy - r * .35, r * .2, hx, hy, r * 1.05)
        g.add_color_stop_rgb(0, 1, .955, .90); g.add_color_stop_rgb(.7, *SKIN); g.add_color_stop_rgb(1, .87, .73, .68)
        c.arc(hx, hy, r, 0, 7); c.set_source(g); c.fill()
        # the beard: a big soft cloud that hangs on and swings after the head
        fx_, fy = self.fluff(t)
        dx, dy = clamp(fx_ - hx, -r * .3, r * .3), clamp(fy - hy, -r * .2, r * .2)
        cs, sn = math.cos(ha), math.sin(ha)

        def around(th, R):
            k = max(0.0, math.sin(th))
            x = r * R * math.cos(th) + ny * r * .20 * k
            y = r * R * math.sin(th) + (jaw + max(0, p["nod"]) / 90 * r * .25) * k
            return hx + x * cs - y * sn + dx * k ** 1.5, hy + x * sn + y * cs + dy * k ** 1.5
        n = 9
        rim = []
        for i in range(n + 1):
            th = math.pi - (math.pi + .12) * i / n + .06
            rim.append((th, 1.05 + .33 * max(0.0, math.sin(th)) ** 1.3))

        def wrap(lon, lat):
            lo = clamp(lon + p["yaw"], -90, 90) - p["yaw"]
            return on(lo, lat)[:2]
        top = [wrap(lon, lat) for lon, lat in ((90, -8), (74, 8), (54, 17), (32, 19), (14, 17), (0, 20), (-14, 17), (-32, 19), (-54, 17), (-74, 8), (-90, -8))]

        def edge():
            for i in range(n):                                                 # one round lock after another
                (t0, R0), (t1, R1) = rim[i], rim[i + 1]
                a0, a1 = lerp(t0, t1, .12), lerp(t0, t1, .88)
                c.curve_to(*around(a0, R0 * 1.13), *around(a1, R1 * 1.13), *around(t1, R1))

        def beard():
            c.move_to(*around(*rim[0])); edge()
            for i in range(len(top)):
                if i in (0, len(top) - 1):
                    c.line_to(*top[i]); continue
                q, z = top[i], top[i + 1]
                m = ((q[0] + z[0]) / 2, (q[1] + z[1]) / 2); pr = c.get_current_point()
                c.curve_to(lerp(pr[0], q[0], .66), lerp(pr[1], q[1], .66), lerp(m[0], q[0], .66), lerp(m[1], q[1], .66), *m)
            c.close_path()
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
        beard(); bg = cairo.RadialGradient(hx - r * .1 + ny * r * .3, hy + r * .45, r * .1, hx, hy + r * .4, r * 1.25)
        bg.add_color_stop_rgb(0, 1, 1, 1); bg.add_color_stop_rgb(.55, .975, .965, .965); bg.add_color_stop_rgb(1, .80, .76, .83); c.set_source(bg); c.fill()
        c.move_to(*around(*rim[0])); edge(); c.set_source_rgb(*LINE); c.set_line_width(lw * 1.05); c.stroke()
        c.save(); beard(); c.clip()                                            # locks inside, light violet
        for k, R in ((0, .98), (1, .74)):
            for i in range(1, n):
                th = rim[i][0] + (.17 if k else 0)
                a, b = around(th, R * (1 + .12 * (i % 2))), around(th - .30, R + .03)
                m = around(th - .14, R + .20)
                c.move_to(*a); c.curve_to(*m, *m, *b)
        c.set_source_rgba(.52, .47, .60, .42); c.set_line_width(r * .036); c.stroke(); c.restore()
        # mouth, then the moustache over it
        ms = [on(lon, 33 - max(-.1, p["smile"]) * 6 * (abs(lon) / 15) ** 2)[:2] for lon in (-16, -8, 0, 8, 16)]
        op = r * (.03 + .32 * talk)
        c.move_to(*ms[0]); [c.line_to(*q) for q in ms[1:]]; c.curve_to(ms[3][0], ms[3][1] + op * 1.25, ms[1][0], ms[1][1] + op * 1.25, *ms[0]); c.close_path()
        c.set_source_rgb(.36, .07, .09); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(r * .05); c.stroke()
        if talk > .35:
            x, y = on(0, 38)[:2]; c.save(); c.translate(x, y + op * .45); c.scale(r * .11, op * .3); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgb(.85, .36, .36); c.fill()
        for s in (-1, 1):
            up = p["smile"] * 7
            a, z = on(0, 18)[:2], on(0, 31)[:2]
            c.move_to(*a); c.curve_to(*on(s * 14, 10)[:2], *on(s * 34, 16 - up)[:2], *on(s * 41, 27 - up)[:2])
            c.curve_to(*on(s * 34, 36 - up)[:2], *on(s * 16, 37 - up * .5)[:2], *z); c.close_path()
            c.set_source_rgb(1, .995, .99); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(r * .058); c.stroke()
            c.move_to(*on(s * 9, 21)[:2]); c.curve_to(*on(s * 20, 19)[:2], *on(s * 28, 22 - up)[:2], *on(s * 34, 27 - up)[:2]); c.set_source_rgba(.52, .47, .60, .45); c.set_line_width(r * .034); c.stroke()
        for s in (-1, 1):                                                      # rosy cheeks
            x, y, f = on(s * 47, 11)
            if f > .1:
                rg = cairo.RadialGradient(x, y, 0, x, y, r * .27); rg.add_color_stop_rgba(0, 1, .40, .36, .42 * f); rg.add_color_stop_rgba(1, 1, .4, .36, 0); c.set_source(rg); c.arc(x, y, r * .27, 0, 7); c.fill()
        x, y, _ = on(0, 9, 1.06)                                               # a round nose
        c.save(); c.translate(x, y); c.rotate(ha); c.save(); c.scale(r * .185, r * .155); c.arc(0, 0, 1, 0, 7); c.restore()
        c.set_source_rgb(.99, .74, .66); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(r * .058); c.stroke(); c.arc(-r * .055, -r * .055, r * .04, 0, 7); c.set_source_rgba(1, 1, 1, .75); c.fill(); c.restore()
        Gentleman._eyes(self, c, J, t, lambda lon, lat, R=1.0: on(lon, lat + 1, R))
        up = 0.0 if self._shades and self.off is None else 8.0 if not self._shades else 8 * smoothstep(self.off - .25, self.off + .15, t)   # bare eyes need their brows
        Gentleman._cap(self, c, dict(J, p=dict(p, nod=p["nod"] * .6)), lambda lon, lat, R=1.0: on(lon, lat - 9 - up, R))

    def glasses(self, c, x, y, a, s):
        c.save(); c.translate(x, y); c.rotate(a); c.scale(s, s)
        for q in (-1, 1):
            c.save(); c.translate(q * .36, 0); c.scale(.30, .23); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgb(.13, .09, .12); c.fill_preserve(); c.set_source_rgb(.04, .03, .04); c.set_line_width(.07); c.stroke()
            c.move_to(q * .36 - .12, .10); c.line_to(q * .36 + .02, -.13); c.set_source_rgba(1, .86, .68, .6); c.set_line_width(.06); c.stroke()
            c.move_to(q * .66, -.03); c.curve_to(q * .74, .30, q * .62, .46, q * .52, .56); c.set_source_rgb(.04, .03, .04); c.set_line_width(.06); c.stroke()
        c.move_to(-.08, -.06); c.curve_to(-.03, -.12, .03, -.12, .08, -.06); c.stroke(); c.restore()

    def draw_all(self, c, g, t, held=None):
        """the whole man; held(c, J) paints what he has in his right hand (under the fingers)"""
        J = self.draw(c, t)
        h = self.h
        x, y, a, q = self._cig(J)
        c.save(); c.translate(x, y); c.rotate(a)
        w = .027 * h; x0, x1 = -.052 * h, .104 * h
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for grow, col in ((.014 * h, LINE), (0, (.50, .29, .16))):
            c.move_to(x0, 0); c.line_to(x1, 0); c.set_source_rgb(*col); c.set_line_width(w + grow); c.stroke()
        c.move_to(x0, -w * .2); c.line_to(x1, -w * .2); c.set_source_rgba(.92, .64, .42, .7); c.set_line_width(w * .22); c.stroke()
        c.rectangle(.040 * h, -w * .5, .018 * h, w); c.set_source_rgb(.78, .11, .11); c.fill()
        for k in (.038, .057):
            c.rectangle(k * h, -w * .5, .004 * h, w); c.set_source_rgb(*GOLD); c.fill()
        e = clamp(.36 + .12 * noise(t * 2.1, 3.0) + .75 * J["p"]["drag"])
        c.rectangle(x1 - .002 * h, -w * .5, .014 * h, w); c.set_source_rgb(.66, .63, .62); c.fill(); c.rectangle(x1 - .009 * h, -w * .5, .010 * h, w); c.set_source_rgb(1, .32 + .45 * e, .10 + .25 * e); c.fill(); c.restore()
        fx.glow_dot(g, *self.tip(t), (.035 + .060 * e) * h, (1, .45, .14), .35 + .5 * e)
        self._hand(c, J, "l", -1)
        k = clamp(J["p"]["point"], 0, 1.1)
        if k > .02:                                                            # one finger goes up: listen
            (ex, ey), (x, y) = J["rel"], J["rha"]
            b = math.atan2(y - ey, x - ex)
            q = (x + .096 * h * k * math.cos(b), y + .096 * h * k * math.sin(b))
            for wd, col in ((.048, LINE), (.032, SKIN)):
                c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(x + .02 * h * math.cos(b), y + .02 * h * math.sin(b)); c.line_to(*q); c.set_source_rgb(*col); c.set_line_width(wd * h); c.stroke()
        if held:
            held(c, J); self._hand(c, J, "r", 1)
        elif self.off is not None and t >= self.off:
            self.glasses(c, J["rha"][0] + .02 * h, J["rha"][1] - .035 * h, .15 + J["ha"], .15 * h); self._hand(c, J, "r", 1)
        return J
