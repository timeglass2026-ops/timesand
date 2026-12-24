"""anim.capo: Grandpa the way the owner's own picture shows him (2026-12-23 / 24): a round cream head with a heavy dark
outline, a short trimmed beard (dark at the edges, silver in the middle), a dark moustache, big black wrap-around
glasses, a black flat cap, a black pinstripe three-piece with a white shirt and black tie, a gold watch, real fingers,
legs crossed, a cigar.

Same acting as anim/don.py (springs, voice, cigar, "off"). More channels:
  palm   0 = the right hand hangs over the arm of the chair, 1 = it opens, palm up
  hold   1 = it holds something flat (a photograph)
The body turns with "body" (0 = to us, 70 = side-on), the head with "yaw" (0 .. 85).
"""
import math

import cairo

from .core import clamp, lerp, smoothstep, noise, rand
from . import fx
from .alive import Act, Drag, LINE, limb, _elbow
from .don import CH as DON_CH, Don
from .gentleman import GOLD

D = math.pi / 180
INK = (.040, .030, .038)
SKIN, SKIN_D, SKIN_L = (.900, .800, .680), (.600, .470, .400), (1.0, .915, .790)
CLOTH, CLOTH_L, CLOTH_D = (.092, .076, .094), (.165, .130, .142), (.046, .036, .050)
AMBER = (1.0, .66, .30)
BODY = dict(r=0.128, torso=0.300, leg=0.40, arm=(0.180, 0.172), w=0.092, aw=0.084, tw=0.200, sh=0.158, hip=0.060)
CH = dict(DON_CH, stroke=(0.0, 2.0, 1.0, 0.0), palm=(0.0, 1.9, 0.85, 0.08), hold=(0.0, 2.6, 1.0, 0.0),
          lx=(-0.225, 1.45, 0.80, 0.09), ly=(0.200, 1.45, 0.80, 0.07), rx=(0.300, 1.45, 0.80, 0.09), ry=(0.235, 1.45, 0.80, 0.07))
LIPS = {"lx": -.150, "ly": .052}

# the hand: for every finger (thumb last) where it starts, the angles of its two bones and their lengths; x = along the
# forearm, y = the side the palm closes to; unit = the hand's size
HANDS = {
    "drape": [((.80, -.40), .62, 1.25, .46, .36), ((.92, -.16), .70, 1.35, .52, .42), ((.92, .10), .78, 1.42, .50, .40), ((.80, .34), .85, 1.5, .42, .32), ((.30, .46), .95, .70, .40, .34)],
    "open": [((.80, -.42), -.36, -.28, .50, .42), ((.94, -.16), -.10, -.04, .56, .46), ((.94, .12), .12, .16, .54, .44), ((.82, .36), .38, .44, .46, .36), ((.26, .48), 1.15, .75, .44, .38)],
    "cigar": [((.82, -.36), .10, .95, .56, .46), ((.92, -.10), .30, 1.25, .54, .44), ((.86, .16), .85, 1.95, .46, .38), ((.72, .38), 1.0, 2.2, .38, .32), ((.34, .44), .55, .10, .46, .40)],
    "hold": [((.80, -.38), -.10, .05, .50, .42), ((.92, -.12), .0, .10, .54, .46), ((.92, .14), .10, .20, .52, .44), ((.80, .36), .24, .34, .44, .36), ((.40, .44), .50, -.35, .50, .46)],
}


def mix_hand(parts):
    tot = sum(w for _, w in parts) or 1.0
    out = []
    for i in range(5):
        v = [0.0] * 6
        for k, w in parts:
            (bx, by), a, b, l0, l1 = HANDS[k][i]
            for j, q in enumerate((bx, by, a, b, l0, l1)):
                v[j] += q * w / tot
        out.append(v)
    return out


def draw_hand(c, x, y, ang, s, flip, pose, wiggle=0.0, light=1.0, only=None):
    """one hand with fingers: the outline first, then the fills, then the creases and the shadow side"""
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s * flip)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    fing = []
    for i, (bx, by, a, b, l0, l1) in enumerate(pose):
        b += wiggle * math.sin(i * 1.3) * .10
        m = (bx + l0 * math.cos(a), by + l0 * math.sin(a)); e = (m[0] + l1 * math.cos(b), m[1] + l1 * math.sin(b))
        fing.append(((bx - .22, by * .9), (bx, by), m, e, (.29, .30, .29, .25, .31)[i]))

    def finger(f, k):
        c.move_to(*f[0]); c.line_to(*f[1]); c.curve_to(lerp(f[1][0], f[2][0], .8), lerp(f[1][1], f[2][1], .8), lerp(f[3][0], f[2][0], .7), lerp(f[3][1], f[2][1], .7), *f[3])
        c.set_line_width(f[4] + k); c.stroke()

    def palm(k):
        c.move_to(-.12, -.36 - k); c.curve_to(.3, -.60 - k, .72 + k, -.60 - k, .92 + k, -.42 - k); c.curve_to(1.02 + k, -.1, 1.02 + k, .2, .90 + k, .44 + k); c.curve_to(.6, .62 + k, .2, .58 + k, -.12, .36 + k); c.close_path(); c.fill()
    ln = .105
    if only is None:
        c.set_source_rgb(*INK); palm(ln)
        for f in fing:
            finger(f, 2 * ln)
    g = cairo.LinearGradient(0, -.6, 0, .75); g.add_color_stop_rgb(0, *[min(1, v * light) for v in SKIN_L]); g.add_color_stop_rgb(.32, *[v * light for v in SKIN]); g.add_color_stop_rgb(1, *[lerp(a, b, .55) for a, b in zip(SKIN, SKIN_D)])
    if only is None:
        c.set_source(g); palm(0)
    for i in ((0, 1, 2, 3, 4) if only is None else (4,)):
        f = fing[i]
        if i < 4 and i > 0:                                                    # a dark crease between neighbours
            c.set_source_rgba(*INK, .85); c.move_to(lerp(f[1][0], fing[i - 1][1][0], .5), lerp(f[1][1], fing[i - 1][1][1], .5)); c.line_to(lerp(f[2][0], fing[i - 1][2][0], .5), lerp(f[2][1], fing[i - 1][2][1], .5)); c.set_line_width(.075); c.stroke()
        c.set_source(g)
        if i == 4:
            c.set_source_rgb(*INK); finger((f[1], f[1], f[2], f[3], f[4]), .13 if only is None else 2 * ln); c.set_source(g)
        finger(f, -.012)
    for i in range(4 if only is None else 0):                                  # knuckles
        q = fing[i][1]; c.arc(q[0] - .06, q[1], .075, -1.2, 1.2); c.set_source_rgba(*SKIN_D, .55); c.set_line_width(.035); c.stroke()
    c.restore()


class Silk:
    """cigar smoke like silk: a wide thin ribbon that twists as it climbs, so that it folds over itself, with fine bright
    threads in it. Same use as gentleman.Smoke."""

    def __init__(self, tip, mouth=None, puffs=(), seed=0.0):
        self.tip, self.mouth, self.puffs, self.seed = tip, mouth, puffs, seed

    def _path(self, t, h, s, n=64, life=3.6):
        out = []
        for i in range(n):
            age = i * life / n; k = age / life
            x, y = self.tip(t - age); x1, y1 = self.tip(t - age - .05)
            fast = math.hypot(x - x1, y - y1) / .05 / h
            roll = k ** 1.25
            sx = (.105 * math.sin(age * 2.5 - t * 1.25 + self.seed) + .055 * math.sin(age * 4.9 - t * 2.1 + 1.3 + self.seed) + .10 * noise(t * .4 - age * .8, self.seed)) * roll
            w = (.004 + .115 * k ** .85) * math.sin(age * 3.1 - t * 1.05 + .8 * math.sin(age * 1.7 - t * .6) + self.seed)
            tw = s * w + .016 * k * math.sin(s * 5 + age * 6 - t * 2.4)
            out.append((x + (sx + tw) * h, y - (.215 * age - .016 * age * age + .020 * k * math.cos(age * 5.0 - t * 2.1 + s * 1.4)) * h, k, 1 / (1 + (fast * 5) ** 2), abs(w)))
        return out

    def thread(self, c, t, h, a=1.0):
        N = 11
        S = [self._path(t, h, -1 + 2 * j / (N - 1)) for j in range(N)]
        c.push_group(); c.set_operator(cairo.OPERATOR_ADD); c.set_antialias(cairo.ANTIALIAS_NONE)
        for j in range(N - 1):                                                 # the veil: denser where the ribbon stands on its edge
            A, B = S[j], S[j + 1]
            for i in range(len(A) - 1):
                k = A[i][2]; al = .115 * (1 - k) ** 1.1 * min(1, i / 4) * A[i][3] * min(2.6, .035 / (A[i][4] + .010))
                if al < .003:
                    continue
                c.move_to(A[i][0], A[i][1]); c.line_to(A[i + 1][0], A[i + 1][1]); c.line_to(B[i + 1][0], B[i + 1][1]); c.line_to(B[i][0], B[i][1]); c.close_path(); c.set_source_rgba(1, .93, .88, al); c.fill()
        c.set_antialias(cairo.ANTIALIAS_DEFAULT); c.set_line_cap(cairo.LINE_CAP_BUTT); c.set_line_join(cairo.LINE_JOIN_ROUND)
        for j, P in enumerate(S):                                              # the threads
            e = 1.0 if j in (0, N - 1) else .45
            for i in range(0, len(P) - 4, 4):
                k = P[i][2]; al = .15 * e * (1 - k) ** 1.3 * min(1, (i + 1) / 4) * P[i][3]
                if al > .004:
                    c.move_to(P[i][0], P[i][1]); [c.line_to(q[0], q[1]) for q in P[i + 1:i + 5]]; c.set_source_rgba(1, .95, .92, al); c.set_line_width(h * (.0022 + .0022 * k)); c.stroke()
        c.pop_group_to_source(); c.paint_with_alpha(a)

    def cloud(self, c, t, h):
        from .gentleman import Smoke
        Smoke(self.tip, self.mouth, self.puffs, self.seed).cloud(c, t, h)


class Capo(Don):
    skin, dangle = SKIN, 0.0

    def __init__(self, act, h=860.0, x=356.0, floor=1500.0, dur=5.0, sit=236.0, talk=None, blinks=(), shades=True, off=None, reflect=None):
        super().__init__(act, h, x, floor, dur, sit, talk, blinks, shades, off)
        self.b = dict(self.b, **BODY)
        self.r = self.b["r"] * self.h
        self.reflect = reflect                         # reflect(c, w, h, side, t): what the glasses see
        self.swing = Drag(lambda t: self.joints(t)["chest"], dur, 1.7, 0.30)

    @staticmethod
    def acting(keys, dur, waves=(), seed=0.0):
        return Act(keys, dur, waves, seed, channels=CH)

    # ------------------------------------------------------------ joints
    def joints(self, t, p=None):
        J = super().joints(t, p)
        h, b = self.h, J["p"]["body"] / 90.0
        px, py = J["pelvis"]
        bob = .010 * h * math.sin(t * 2.3) + .014 * h * max(0, math.sin(t * 5.1)) ** 4      # the free foot never quite rests
        J["lhip"], J["lkn"], J["lan"] = (px - .055 * h, py + .02 * h), (px + (-.060 + b * .16) * h, py + .060 * h), (px + (-.075 + b * .14) * h, self.floor - .042 * h)
        J["rhip"], J["rkn"], J["ran"] = (px + .060 * h, py + .005 * h), (px + (-.010 + b * .20) * h, py - .052 * h), (px + (.200 + b * .10) * h, py + .108 * h + bob)
        J["bob"] = bob / h
        for n, sd in (("l", 1), ("r", -1)):                                     # sloping shoulders: the sleeve starts below the collar line
            x, y = J[n + "sh"]; root = (x, y + .034 * h)
            up, H_ = _elbow(root, J[n + "ha"], self.b["arm"][0] * h, self.b["arm"][1] * h, -sd)
            down, _ = _elbow(root, J[n + "ha"], self.b["arm"][0] * h, self.b["arm"][1] * h, sd)
            k = smoothstep(.20 * h, .34 * h, H_[1] - root[1])                   # up to there the elbow hangs low and outside
            ex, ey = lerp(up[0], down[0], k), lerp(up[1], down[1], k)
            q = 1 - smoothstep(.10 * h, .27 * h, math.hypot(H_[0] - root[0], H_[1] - root[1]))        # a folded arm: the elbow rests low, outside
            J[n + "sh"], J[n + "el"], J[n + "ha"] = root, (lerp(ex, root[0] - sd * .105 * h, q), lerp(ey, root[1] + .150 * h, q)), H_
        return J

    def _cig(self, J):
        h = self.h
        x, y = J["lha"]
        mx, my, _ = self._on_head(J, -9, 39)
        q = 1 - smoothstep(.170 * h, .32 * h, math.hypot(x - mx, y - my))
        ex, ey = J["lel"]; f = math.atan2(y - ey, x - ex) + lerp(-.55, .10, q)        # between the first two fingers
        fx_, fy = x + .057 * h * (1.45 * math.cos(f) + .10 * math.sin(f)), y + .057 * h * (1.45 * math.sin(f) - .10 * math.cos(f))
        a = lerp(-116 + J["p"]["lean"], -190, q) * D
        gx, gy = lerp(fx_, mx - .062 * h, q), lerp(fy, my + .010 * h, q)
        return gx, gy, a, q

    def tip(self, t):
        x, y, a, _ = self._cig(self.joints(t))
        return x + .100 * self.h * math.cos(a), y + .100 * self.h * math.sin(a)

    # ------------------------------------------------------------ clothes
    def _stripes(self, c, pts, w, n=4):
        (x0, y0), (x1, y1), (x2, y2) = pts
        bend = abs((math.atan2(y2 - y1, x2 - x1) - math.atan2(y1 - y0, x1 - x0) + math.pi) % (2 * math.pi) - math.pi)
        if bend > 1.35:                                                        # folded: the stripes of the two halves do not meet
            for (ax, ay), (bx, by), u0, u1 in ((pts[0], pts[1], 0, .72), (pts[1], pts[2], .30, 1)):
                a = math.atan2(by - ay, bx - ax)
                for i in range(n):
                    o = (i - (n - 1) / 2) / n * w * .95; q = (-math.sin(a) * o, math.cos(a) * o)
                    c.move_to(lerp(ax, bx, u0) + q[0], lerp(ay, by, u0) + q[1]); c.line_to(lerp(ax, bx, u1) + q[0], lerp(ay, by, u1) + q[1])
            c.set_source_rgba(.78, .60, .46, .34); c.set_line_width(.0030 * self.h); c.stroke(); return
        for i in range(n):
            o = (i - (n - 1) / 2) / n * w * .95
            a, b = math.atan2(y1 - y0, x1 - x0), math.atan2(y2 - y1, x2 - x1)
            na, nb = (-math.sin(a) * o, math.cos(a) * o), (-math.sin(b) * o, math.cos(b) * o)
            m = (x1 + (na[0] + nb[0]) / 2, y1 + (na[1] + nb[1]) / 2)
            c.move_to(x0 + na[0], y0 + na[1]); c.line_to(lerp(x0, x1, .6) + na[0], lerp(y0, y1, .6) + na[1])
            c.curve_to(lerp(x0, x1, .85) + na[0], lerp(y0, y1, .85) + na[1], *m, lerp(x1, x2, .35) + nb[0], lerp(y1, y2, .35) + nb[1]); c.line_to(x2 + nb[0], y2 + nb[1])
        c.set_source_rgba(.78, .60, .46, .34); c.set_line_width(.0030 * self.h); c.stroke()

    def _tube(self, c, pts, w, col=CLOTH, folds=True, seam=False):
        if seam:                                                               # no line where the sleeve leaves the shoulder
            c.save(); c.rectangle(-4000, -4000, 9000, 9000); c.arc(*pts[0], w * .5 + .020 * self.h, 0, 7); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.clip(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
        limb(c, pts, w, col, INK, .52, .10)
        if seam:
            c.restore(); (x0, y0), (x1, y1) = pts[0], pts[1]; d = math.hypot(x1 - x0, y1 - y0) or 1; u = (.5 * w + .024 * self.h) / d
            c.set_line_cap(cairo.LINE_CAP_BUTT); c.move_to(x0, y0); c.line_to(lerp(x0, x1, u), lerp(y0, y1, u)); c.set_source_rgb(*[v * .52 for v in col]); c.set_line_width(w); c.stroke()
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.save(); c.translate(-w * .09, -w * .07); c.move_to(x0, y0); c.line_to(lerp(x0, x1, u), lerp(y0, y1, u)); c.set_source_rgb(*col); c.set_line_width(w * .78); c.stroke(); c.restore()
        self._stripes(c, pts, w)
        (x0, y0), (x1, y1), (x2, y2) = pts
        bend = abs((math.atan2(y2 - y1, x2 - x1) - math.atan2(y1 - y0, x1 - x0) + math.pi) % (2 * math.pi) - math.pi)
        if folds and bend < 1.7:                                               # hard amber edges of the folds at the joint
            (x0, y0), (x1, y1), (x2, y2) = pts
            for k, (u, L) in enumerate(((.70, .30), (.86, .50), (1.02, .55), (1.18, .36))):
                q = (lerp(x0, x1, u), lerp(y0, y1, u)) if u <= 1 else (lerp(x1, x2, u - 1), lerp(y1, y2, u - 1))
                a = (math.atan2(y1 - y0, x1 - x0) if u <= 1 else math.atan2(y2 - y1, x2 - x1)) + math.pi / 2 + .35 * (k - 1.5)
                r0 = w * .46
                c.move_to(q[0] - r0 * math.cos(a), q[1] - r0 * math.sin(a)); c.curve_to(q[0] - r0 * .4 * math.cos(a + .4), q[1] - r0 * .4 * math.sin(a + .4), q[0], q[1], q[0] + r0 * (L * 1.6 - 1) * math.cos(a - .3), q[1] + r0 * (L * 1.6 - 1) * math.sin(a - .3))
                c.set_source_rgba(*INK, .62); c.set_line_width(.0060 * self.h); c.stroke()

    def _shoe(self, c, x, y, rot, s=1.0):
        h = self.h * s
        c.save(); c.translate(x, y); c.rotate(rot); c.scale(h, h)
        c.move_to(-.040, -.040); c.curve_to(.02, -.050, .04, -.036, .072, -.018); c.curve_to(.115, -.006, .122, .024, .108, .032); c.line_to(-.044, .032); c.curve_to(-.054, .01, -.050, -.03, -.040, -.040); c.close_path()
        g = cairo.LinearGradient(0, -.05, 0, .03); g.add_color_stop_rgb(0, .22, .12, .09); g.add_color_stop_rgb(1, .05, .03, .035); c.set_source(g); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(.012); c.stroke()
        c.move_to(.030, -.026); c.curve_to(.060, -.016, .084, -.008, .098, .006); c.set_source_rgba(1, .80, .55, .75); c.set_line_width(.007); c.stroke(); c.restore()

    def _suit(self, c, J, t):
        h, p = self.h, J["p"]
        (px, py), (cx, cy) = J["pelvis"], J["chest"]
        ux, uy = (cx - px), (cy - py)
        L = math.hypot(ux, uy); ux, uy = ux / L, uy / L
        nx, ny = -uy, ux
        cb, sb = math.cos(p["body"] * D), math.sin(p["body"] * D)
        w = self.b["tw"] * h * (.60 + .40 * cb)
        br = 1 + .010 * p["breath"]
        sg = .030 * p["shrug"] - .020 * p["slump"]

        def at(u, s):
            """u: 0 hips .. 1 collar; s: -1 .. 1 across"""
            return px + ux * L * u + nx * w * s, py + uy * L * u + ny * w * s

        def front(u, s):
            """the same on the front of the jacket: it turns with the body"""
            return at(u, s * (.34 + .66 * cb) + sb * .62)

        def path():
            c.move_to(*at(1.12, -.20)); c.curve_to(*at(1.08 + sg, -.50), *at(1.03 + sg, -.86 * br), *at(.84 + sg, -.98 * br)); c.curve_to(*at(.60, -1.02 * br), *at(.30, -.86), *at(-.12, -.74))
            c.line_to(*at(-.12, .74)); c.curve_to(*at(.30, .86), *at(.60, 1.02 * br), *at(.84 + sg, .98 * br)); c.curve_to(*at(1.03 + sg, .86 * br), *at(1.08 + sg, .50), *at(1.12, .20)); c.close_path()
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        path(); c.set_source_rgb(*INK); c.set_line_width(.022 * h); c.stroke()
        path(); a, b = at(.5, -1), at(.5, 1); g = cairo.LinearGradient(*a, *b)
        for o, col in ((0, CLOTH_L), (.12, CLOTH), (.55, CLOTH), (1, CLOTH_D)):
            g.add_color_stop_rgb(o, *col)
        c.set_source(g); c.fill()
        c.save(); path(); c.clip()
        for i in range(-9, 10):                                                # pinstripes
            s = i / 9.0
            c.move_to(*at(-.12, s * .95)); c.curve_to(*at(.3, s * .98), *at(.7, s * 1.05), *at(1.1, s * .90))
        c.set_source_rgba(.78, .60, .46, .32); c.set_line_width(.0030 * h); c.stroke()
        sx, sy = self.swing(t); q = clamp((sx - cx) / w, -.2, .2) * .35
        # waistcoat, shirt, tie
        def poly(f, pts, col, edge=.0055):
            c.move_to(*f(*pts[0])); [c.line_to(*f(*z)) for z in pts[1:]]; c.close_path(); c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(edge * h); c.stroke()
        poly(front, ((1.10, -.34), (.55, -.42), (-.12, -.36), (-.12, .36), (.55, .42), (1.10, .34)), (.092, .076, .092))
        for i in range(-3, 4):
            c.move_to(*front(-.1, i * .11)); c.line_to(*front(.62, i * .12))
        c.set_source_rgba(.78, .60, .46, .22); c.set_line_width(.0026 * h); c.stroke()
        poly(front, ((1.24, -.30), (1.14, -.32), (.46, 0), (1.14, .32), (1.24, .30)), (.93, .87, .79))
        poly(front, ((1.14, .02), (.60, .10), (.46, 0), (1.14, .30)), (.70, .62, .58), .001)      # its shadow side
        poly(front, ((.98, -.070), (.90, -.045), (.70, -.105 + q), (.44, q), (.70, .105 + q), (.90, .045), (.98, .070)), (.060, .048, .060))
        c.move_to(*front(.88, -.03)); c.line_to(*front(.70, -.075 + q)); c.line_to(*front(.56, -.045 + q)); c.set_source_rgba(1, .80, .60, .35); c.set_line_width(.005 * h); c.stroke()
        for s in ():
            poly(front, ((1.30, s * .30), (1.13, s * .03), (1.00, s * .055), (.84, s * .24), (1.02, s * .40)), (.97, .92, .84) if s < 0 else (.80, .72, .66))
        for i in range(4):
            x, y = front(.33 - .13 * i, .02); c.arc(x, y, .0072 * h, 0, 7); c.set_source_rgb(.20, .15, .16); c.fill_preserve(); c.set_source_rgba(1, .76, .45, .7); c.set_line_width(.0022 * h); c.stroke()
        a, b = front(.33, .03), front(.22, .50); sw = .008 * h * math.sin(t * 1.4) + q * h * .05      # the watch chain
        c.move_to(*a); c.curve_to(lerp(a[0], b[0], .25) + sw, a[1] + .055 * h, lerp(a[0], b[0], .7) + sw, b[1] + .050 * h, *b); c.set_source_rgb(.42, .26, .08); c.set_line_width(.0095 * h); c.stroke_preserve(); c.set_source_rgb(*GOLD); c.set_line_width(.0062 * h); c.set_dash([.007 * h, .004 * h]); c.stroke(); c.set_dash([])
        for s in (-1, 1):                                                      # peaked lapels
            pts = ((1.16, s * .30), (1.02, s * .58), (.93, s * .55), (.90, s * .74), (.70, s * .56), (.30, s * .30), (.26, s * .33), (.74, s * .22))
            c.move_to(*front(*pts[0])); [c.line_to(*front(*z)) for z in pts[1:]]; c.close_path(); c.set_source_rgb(*(CLOTH_L if s < 0 else CLOTH)); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(.0085 * h); c.stroke()
            c.move_to(*front(1.02, s * .575)); c.line_to(*front(.93, s * .55)); c.line_to(*front(.90, s * .73)); c.line_to(*front(.70, s * .55)); c.set_source_rgba(*AMBER, .50 if s < 0 else .28); c.set_line_width(.0036 * h); c.stroke()
            for k in (.33, .43, .52):
                c.move_to(*front(.98 - .05 * k, s * k)); c.line_to(*front(.45, s * (k * .5 + .13)))
            c.set_source_rgba(.78, .60, .46, .25); c.set_line_width(.0026 * h); c.stroke()
        poly(front, ((.60, .60), (.60, .86), (.575, .86), (.575, .60)), CLOTH_D, .003)            # pocket and white square
        poly(front, ((.60, .62), (.70, .66), (.665, .71), (.745, .755), (.675, .79), (.70, .845), (.60, .84)), (.97, .93, .87), .004)
        c.move_to(*front(.66, .71)); c.line_to(*front(.60, .73)); c.move_to(*front(.67, .79)); c.line_to(*front(.60, .78)); c.set_source_rgba(.4, .3, .3, .6); c.set_line_width(.003 * h); c.stroke()
        c.restore()
        for s in (-1, 1):                                                      # the collar stands up round the neck
            if s * sb > .55:
                continue
            poly(front, ((1.24, s * .46), (1.16, s * .02), (1.02, s * .05), (.86, s * .26), (1.02, s * .50)), (.97, .92, .84) if s < 0 else (.80, .72, .66), .0075)
        c.save(); path(); c.clip(); path(); c.set_source_rgba(*AMBER, .20); c.set_line_width(.012 * h); c.stroke(); c.restore()

    def _arm(self, c, J, n, t):
        h, w = self.h, self.b["aw"] * self.h
        pts = [J[n + "sh"], J[n + "el"], J[n + "ha"]]
        self._tube(c, pts, w * 1.12, seam=True)
        (ex, ey), (hx, hy) = pts[1], pts[2]
        a = math.atan2(hy - ey, hx - ex)
        c.save(); c.translate(hx, hy); c.rotate(a)                             # cuff, link, watch
        c.move_to(-.036 * h, -w * .60); c.curve_to(-.028 * h, -w * .2, -.028 * h, w * .2, -.036 * h, w * .60); c.line_to(.006 * h, w * .52); c.curve_to(.014 * h, w * .2, .014 * h, -w * .2, .006 * h, -w * .52); c.close_path()
        lg = cairo.LinearGradient(0, -w * .6, 0, w * .6); lg.add_color_stop_rgb(0, 1, .95, .86); lg.add_color_stop_rgb(.5, .86, .79, .72); lg.add_color_stop_rgb(1, .55, .46, .46); c.set_source(lg); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(.009 * h); c.stroke()
        c.arc(-.012 * h, w * .30, .0075 * h, 0, 7); c.set_source_rgb(*GOLD); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(.003 * h); c.stroke()
        c.restore()
        return a

    def _watch(self, c, J, a):
        h, w = self.h, self.b["aw"] * self.h
        c.save(); c.translate(*J["lha"]); c.rotate(a); c.translate(.016 * h, 0)
        c.rectangle(-.012 * h, -w * .50, .024 * h, w * 1.0); c.set_source_rgb(.86, .62, .22); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(.008 * h); c.stroke()
        for i in range(-4, 5):
            c.move_to(-.011 * h, i * w * .105); c.line_to(.011 * h, i * w * .105)
        c.set_source_rgba(.32, .17, .04, .8); c.set_line_width(.0035 * h); c.stroke()
        c.arc(0, -w * .05, .031 * h, 0, 7); c.set_source_rgb(*GOLD); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(.008 * h); c.stroke()
        c.arc(0, -w * .05, .022 * h, 0, 7); c.set_source_rgb(.99, .90, .66); c.fill()
        for i in range(12):
            q = i * math.pi / 6; c.move_to(.017 * h * math.cos(q), -w * .05 + .017 * h * math.sin(q)); c.line_to(.021 * h * math.cos(q), -w * .05 + .021 * h * math.sin(q))
        for q, k in ((-1.2, .014), (.5, .010)):
            c.move_to(0, -w * .05); c.line_to(k * h * math.cos(q), -w * .05 + k * h * math.sin(q))
        c.set_source_rgb(.15, .09, .05); c.set_line_width(.0036 * h); c.stroke()
        c.arc(-.010 * h, -w * .05 - .010 * h, .006 * h, 0, 7); c.set_source_rgba(1, 1, 1, .85); c.fill(); c.restore()

    def hand(self, c, J, n, t, only=None):
        p, h = J["p"], self.h
        (ex, ey), (hx, hy) = J[n + "el"], J[n + "ha"]
        a = math.atan2(hy - ey, hx - ex)
        wr = J["p"].get(n + "wr", 0.0) * D
        if n == "l":
            _, _, _, q = self._cig(J)
            pose, rot = mix_hand([("cigar", 1.0)]), lerp(-.55, .10, q)
        else:
            k, o = clamp(p["hold"]), clamp(p["palm"])
            pose, rot = mix_hand([("drape", (1 - k) * (1 - o) + 1e-4), ("open", o * (1 - k)), ("hold", k)]), lerp(.42, .75, o) * (1 - k) - .15 * k
        if n == "r" and k > .5:                                                # the thumb strokes the glass
            s_ = .22 * math.sin(t * 2.6) * p["stroke"]; pose[4][2] += s_; pose[4][3] += 1.6 * s_
        flip = 1.0
        if n == "r":                                                           # the wrist turns over: palm down on the chair, palm up when it opens
            flip = 1 - 2 * max(k, o); flip = math.copysign(max(.22, abs(flip)), flip)
        if n == "r" and k > 0:                                                 # the hand comes up from below the frame, however the arm lies
            rot = lerp(rot * (1 if flip > 0 else -1), ((-78 * D - a + math.pi) % (2 * math.pi) - math.pi), k) * (1 if flip > 0 else -1)
        draw_hand(c, hx + .012 * h * math.cos(a), hy + .012 * h * math.sin(a), a + rot * (1 if flip > 0 else -1) + wr, .057 * h, flip, pose, math.sin(t * 1.1 + (0 if n == "l" else 2)), only=only)
        if n == "l":
            self._watch(c, J, a)

    # ------------------------------------------------------------ the head
    def _head(self, c, J, t):
        p, r = J["p"], self.r
        self.t = t
        hx, hy = J["head"]
        ha, yaw = J["ha"], p["yaw"]
        ny = math.sin(yaw * D)
        on = lambda lon, lat, R=1.0: self._on_head_at(J, lon, lat, R)

        def wrap(lon, lat, R=1.0, dy=0.0):
            lo = clamp(lon + yaw, -88, 88) - yaw
            x, y, _ = on(lo, lat, R)
            return x, y + dy
        lw = r * .105
        talk = clamp(max(self.talk(t) if self.talk else 0.0, .40 * p["blow"], .8 * p["open"]))
        jaw = talk * r * .11
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
        cs, sn = math.cos(ha), math.sin(ha)
        loc = lambda x, y: (hx + x * r * cs - y * r * sn, hy + x * r * sn + y * r * cs)
        # neck in the collar's shadow
        c.move_to(*loc(-.42, .7)); c.line_to(*loc(-.36, 1.16)); c.line_to(*loc(.36, 1.16)); c.line_to(*loc(.42, .7)); c.close_path(); c.set_source_rgb(.34, .24, .22); c.fill()
        for s in (-1, 1):                                                      # ear
            x, y, f = on(s * 92, 4)
            if f > -.55:
                c.save(); c.translate(x, y); c.rotate(ha); c.scale(1 - .25 * abs(f), 1.25); c.arc(0, 0, r * .17, 0, 7); c.restore(); c.set_source_rgb(*[v * .92 for v in SKIN]); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(lw); c.stroke()
                c.save(); c.translate(x, y); c.arc(0, 0, r * .085, -1.8, 1.6); c.restore(); c.set_source_rgba(*SKIN_D, .8); c.set_line_width(r * .035); c.stroke()
        c.arc(hx, hy, r + lw * .7, 0, 7); c.set_source_rgb(*INK); c.fill()
        c.arc(hx, hy, r, 0, 7); c.set_source_rgb(*SKIN); c.fill()
        c.save(); c.arc(hx, hy, r, 0, 7); c.clip()                             # hard cartoon light: a bright rim, a shadow side
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        c.arc(hx, hy, r * 1.02, 0, 7); c.arc(hx - r * .13, hy - r * .02, r * .97, 0, 7); c.set_source_rgb(*[lerp(a, b, .60) for a, b in zip(SKIN, SKIN_D)]); c.fill()
        c.arc(hx, hy, r * 1.02, 0, 7); c.arc(hx + r * .12, hy + r * .03, r * .98, 0, 7); c.set_source_rgb(*SKIN_L); c.fill()
        c.set_fill_rule(cairo.FILL_RULE_WINDING); c.restore()
        for s in (-1, 1):                                                      # turned away, the near ear shows
            x, y, f = on(s * 92, 4)
            if f > .20:
                c.save(); c.translate(x, y); c.rotate(ha); c.scale(.55 + .35 * f, 1.25); c.arc(0, 0, r * .17, 0, 7); c.restore(); c.set_source_rgb(*SKIN); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(r * .06); c.stroke()
                c.arc(x, y, r * .08, -1.8, 1.6); c.set_source_rgba(*SKIN_D, .9); c.set_line_width(r * .035); c.stroke()
        self._beard(c, J, t, wrap, talk, jaw, ny, lw)
        # nose: a small wedge with a lit top and a dark underside
        side = 1 if ny > 0 else -1
        if abs(ny) > .72:                                                      # from the side it is a profile: bridge, tip, nostril
            b0, b1, b2 = loc(side * .93, -.10), loc(side * 1.17, .27), loc(side * .95, .37)
            c.move_to(*b0); c.curve_to(*loc(side * .99, .02), *loc(side * 1.12, .10), *b1); c.curve_to(*loc(side * 1.17, .37), *loc(side * 1.04, .38), *b2); c.line_to(*loc(side * .84, .30)); c.line_to(*loc(side * .84, -.05)); c.close_path(); c.set_source_rgb(*SKIN); c.fill()
            c.move_to(*b0); c.curve_to(*loc(side * .99, .02), *loc(side * 1.12, .10), *b1); c.curve_to(*loc(side * 1.17, .37), *loc(side * 1.04, .38), *b2); c.set_source_rgb(*INK); c.set_line_width(lw * .8); c.stroke()
            c.move_to(*loc(side * .90, .24)); c.curve_to(*loc(side * .86, .33), *loc(side * .92, .38), *loc(side * .97, .35)); c.set_line_width(r * .035); c.stroke()
        else:
            n0, n1, n2, n3 = on(0, -4, 1.0), on(-8.5, 15, 1.02), on(0, 18, 1.12), on(8.5, 15, 1.02)
            x, y = n2[0] + ny * r * .10, n2[1]
            c.move_to(*n0[:2]); c.curve_to(lerp(n0[0], n1[0], .7), lerp(n0[1], n1[1], .6), n1[0] - r * .03, n1[1] - r * .06, *n1[:2]); c.curve_to(n1[0], y + r * .07, x - r * .06, y + r * .06, x, y + r * .04)
            c.curve_to(x + r * .06, y + r * .06, n3[0], y + r * .07, *n3[:2]); c.curve_to(n3[0] + r * .03, n3[1] - r * .06, lerp(n0[0], n3[0], .7), lerp(n0[1], n3[1], .6), *n0[:2]); c.close_path()
            lg = cairo.LinearGradient(n1[0], 0, n3[0], 0); lg.add_color_stop_rgb(0, *SKIN_L); lg.add_color_stop_rgb(.55, *SKIN); lg.add_color_stop_rgb(1, *[lerp(a, b, .7) for a, b in zip(SKIN, SKIN_D)]); c.set_source(lg); c.fill()
            c.move_to(n1[0], n1[1] - r * .08); c.curve_to(n1[0] - r * .04, n1[1] - r * .02, n1[0], y + r * .07, x - r * .05, y + r * .05); c.curve_to(x, y + r * .03, x + r * .02, y + r * .05, x + r * .05, y + r * .05); c.curve_to(n3[0], y + r * .07, n3[0] + r * .04, n3[1] - r * .02, n3[0], n3[1] - r * .08)
            c.set_source_rgb(*INK); c.set_line_width(r * .042); c.stroke()
        self._glasses_or_eyes(c, J, t, on, wrap, loc, ny)
        self._flat_cap(c, J, on, wrap, loc, ny, lw)

    def _beard(self, c, J, t, wrap, talk, jaw, ny, lw):
        p, r = J["p"], self.r
        fx_, fy = self.fluff(t)
        dx = clamp(fx_ - J["head"][0], -r * .12, r * .12)
        chin = wrap(0, 76, 1.10, jaw * 1.3); chin = (chin[0] + dx + ny * r * .16, chin[1])
        sm = p["smile"]
        inner = [(-66, 2), (-61, 20), (-50, 33), (-36, 33), (-29, 28), (-29, 43), (-19, 50), (-7, 49), (0, 46), (7, 49), (19, 50), (29, 43), (29, 28), (36, 33), (50, 33), (61, 20), (66, 2)]
        I = [wrap(a, b, 1.0, jaw * smoothstep(34, 48, b)) for a, b in inner]
        OL = [wrap(-72, 20), wrap(-70, 42, 1.0, jaw * .5), wrap(-52, 64, 1.02, jaw)]
        OR = [wrap(72, 20), wrap(70, 42, 1.0, jaw * .5), wrap(52, 64, 1.02, jaw)]

        def path():
            c.move_to(*I[0])
            for i in range(1, len(I) - 1):
                m = ((I[i][0] + I[i + 1][0]) / 2, (I[i][1] + I[i + 1][1]) / 2); q = c.get_current_point()
                c.curve_to(lerp(q[0], I[i][0], .66), lerp(q[1], I[i][1], .66), lerp(m[0], I[i][0], .66), lerp(m[1], I[i][1], .66), *m)
            c.line_to(*I[-1]); c.curve_to(*OR[0], *OR[1], *OR[2]); c.curve_to(lerp(OR[2][0], chin[0], .5), lerp(OR[2][1], chin[1], .75), chin[0] + r * .12, chin[1] - r * .03, *chin)
            c.curve_to(chin[0] - r * .12, chin[1] - r * .03, lerp(OL[2][0], chin[0], .5), lerp(OL[2][1], chin[1], .75), *OL[2]); c.curve_to(*OL[1], *OL[0], *I[0]); c.close_path()
        path(); c.set_source_rgb(*INK); c.set_line_width(lw * .75); c.stroke()
        path(); y0, y1 = wrap(0, 28)[1], chin[1]
        g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgb(0, .15, .115, .115); g.add_color_stop_rgb(.35, .42, .37, .36); g.add_color_stop_rgb(.70, .76, .70, .67); g.add_color_stop_rgb(1, .56, .50, .50); c.set_source(g); c.fill()
        c.save(); path(); c.clip(); c.set_line_cap(cairo.LINE_CAP_ROUND)
        for k in range(520):                                                   # hair by hair, all combed towards the chin
            lon = -72 + 144 * rand(k, 1); v = rand(k, 2)
            top = 2 + 34 * smoothstep(66, 30, abs(lon)) + (14 if abs(lon) < 29 else 0); lat = lerp(top, 80, v)
            a = wrap(lon, lat, 1.02, jaw * smoothstep(34, 48, lat)); L = r * (.17 + .17 * rand(k, 3))
            tx, ty = chin[0] - a[0], chin[1] + r * .5 - a[1]; d = math.hypot(tx, ty) or 1
            b = (a[0] + tx / d * L * .75 + (rand(k, 4) - .5) * r * .05, a[1] + ty / d * L)
            edge = max(1 - v * 2.6, smoothstep(48, 70, abs(lon)))
            if edge > .50 or rand(k, 5) < .13:
                col, al = (.075, .055, .065), .75
            else:
                q = rand(k, 6); col, al = (lerp(.70, 1.0, q), lerp(.65, .95, q), lerp(.62, .90, q)), .80
            c.move_to(*a); c.curve_to(lerp(a[0], b[0], .3) + dx * .1, lerp(a[1], b[1], .4), lerp(a[0], b[0], .7), lerp(a[1], b[1], .8), *b); c.set_source_rgba(*col, al); c.set_line_width(r * (.009 + .013 * rand(k, 7))); c.stroke()
        c.restore()
        # mouth
        if abs(ny) > .72:                                                      # in profile only a corner and the parted lips
            sd = 1 if ny > 0 else -1; hx, hy = J["head"]; cs, sn = math.cos(J["ha"]), math.sin(J["ha"])
            loc = lambda x, y: (hx + x * r * cs - y * r * sn, hy + x * r * sn + y * r * cs)
            o = talk * .20; a, b, d = loc(sd * .60, .62 - .05 * sm), loc(sd * .92, .55), loc(sd * .86, .58 + o)
            if o > .02:
                c.move_to(*a); c.line_to(*b); c.line_to(*d); c.close_path(); c.set_source_rgb(.24, .06, .07); c.fill()
                c.move_to(*loc(sd * .70, .605)); c.line_to(*loc(sd * .89, .565)); c.set_source_rgb(.95, .90, .82); c.set_line_width(r * .05); c.stroke()
            c.move_to(*b); c.curve_to(*loc(sd * .8, .57), *loc(sd * .7, .60), *a); c.line_to(*d); c.set_source_rgb(*INK); c.set_line_width(r * .040); c.stroke()
            m = [loc(sd * .97, .40), loc(sd * .80, .40), loc(sd * .60, .50), loc(sd * .50, .72 - .08 * sm), loc(sd * .66, .60), loc(sd * .82, .54), loc(sd * .96, .54)]
            c.move_to(*m[0]); c.curve_to(*m[1], *m[2], *m[3]); c.curve_to(*m[4], *m[5], *m[6]); c.close_path(); c.set_source_rgb(.085, .062, .070); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(r * .03); c.stroke()
            for k in range(12):
                u = k / 12.0; c.move_to(*loc(sd * lerp(.93, .62, u), lerp(.43, .52, u))); c.line_to(*loc(sd * lerp(.86, .54, u), lerp(.52, .66, u)))
            c.set_source_rgba(.62, .54, .50, .45); c.set_line_width(r * .014); c.stroke(); return
        up = -4 * sm
        ms = [wrap(lon, 38 + up * (abs(lon) / 17) ** 2 - (1.5 if lon > 0 else -1.5) * p["asym"] * abs(lon) / 17) for lon in (-18, -9, 0, 9, 18)]
        op = r * .30 * talk
        if op > r * .03:
            c.move_to(*ms[0]); [c.line_to(*q) for q in ms[1:]]; c.curve_to(ms[3][0], ms[3][1] + op * 1.3, ms[1][0], ms[1][1] + op * 1.3, *ms[0]); c.close_path(); c.set_source_rgb(.22, .05, .06); c.fill_preserve(); c.save(); c.clip()
            c.move_to(*ms[0]); [c.line_to(*q) for q in ms[1:]]; c.set_source_rgb(.95, .90, .82); c.set_line_width(op * .55); c.stroke()
            z = ms[2]; c.save(); c.translate(z[0], z[1] + op * 1.05); c.scale(r * .13, op * .38); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgb(.72, .28, .27); c.fill(); c.restore()
        c.move_to(*ms[0]); c.curve_to(*ms[1], *ms[3], *ms[4]); c.set_source_rgb(*INK); c.set_line_width(r * .045); c.stroke()
        c.move_to(ms[1][0], ms[1][1] + op + r * .10); c.line_to(ms[3][0], ms[3][1] + op + r * .10); c.set_source_rgba(*SKIN_D, .6); c.set_line_width(r * .035); c.stroke()
        for s in (-1, 1):                                                      # moustache
            a, z = wrap(0, 24), wrap(0, 30.5)
            q = [wrap(s * 10, 21), wrap(s * 24, 25 - 2 * sm), wrap(s * 34, 38 - 5 * sm), wrap(s * 24, 33 - 3 * sm), wrap(s * 12, 31)]
            c.move_to(*a); c.curve_to(*q[0], *q[1], *q[2]); c.curve_to(*q[3], *q[4], *z); c.close_path(); c.set_source_rgb(.085, .062, .070); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(r * .03); c.stroke()
            for k in range(16):
                u = k / 16.0; a_ = wrap(s * lerp(2, 28, u), lerp(24, 29, u * u) - 2 * sm * u); b_ = wrap(s * lerp(8, 34, u), lerp(30, 37, u) - 4 * sm * u)
                c.move_to(*a_); c.line_to(*b_)
            c.set_source_rgba(.62, .54, .50, .42); c.set_line_width(r * .014); c.stroke()

    def _glasses_or_eyes(self, c, J, t, on, wrap, loc, ny):
        p, r, ha = J["p"], self.r, J["ha"]
        if not self.shades or p["low"] > .05:
            bl = self._blink(t)
            for s in (-1, 1):
                x, y, f = on(s * 24 + p["gx"] * .5, -3 + p["gy"] * .5)
                if f < .12:
                    continue
                c.save(); c.translate(x, y); c.rotate(ha); c.scale(clamp(f * 1.05, .2, 1), 1)
                ew, eh = r * .155, r * .105 * clamp(p["eye"], .3, 1.25) * (1 - bl)
                c.save(); c.scale(r * .25, r * .19); c.arc(0, .25, 1, 0, 7); c.restore(); c.set_source_rgba(*SKIN_D, .42); c.fill()      # tired sockets
                if eh > r * .02:
                    def eye():
                        c.move_to(-ew, eh * .1); c.curve_to(-ew * .5, -eh * 1.35, ew * .5, -eh * 1.35, ew, eh * .1); c.curve_to(ew * .5, eh * 1.1, -ew * .5, eh * 1.1, -ew, eh * .1); c.close_path()
                    eye(); c.set_source_rgb(.97, .93, .87); c.fill(); c.save(); eye(); c.clip(); c.arc(p["gx"] * r * .006, -eh * .05, r * .078, 0, 7); c.set_source_rgb(.23, .13, .08); c.fill(); c.arc(p["gx"] * r * .006, -eh * .05, r * .040, 0, 7); c.set_source_rgb(.03, .02, .03); c.fill(); c.restore()
                    c.arc(r * .028, -r * .03, r * .022, 0, 7); c.set_source_rgb(1, 1, 1); c.fill()
                c.move_to(-ew * 1.15, eh * .1); c.curve_to(-ew * .5, -eh * 1.45, ew * .5, -eh * 1.45, ew * 1.15, eh * .1); c.set_source_rgb(*INK); c.set_line_width(r * .05); c.stroke()
                c.move_to(-ew * .9, r * .17); c.curve_to(-ew * .3, r * .22, ew * .3, r * .22, ew * .9, r * .17); c.set_source_rgba(*INK, .45); c.set_line_width(r * .025); c.stroke()
                by = -r * (.235 + .07 * p["brow"]); a, b = (-s * r * .17, by + p["slant"] * r * .085), (s * r * .21, by - p["slant"] * r * .05)
                c.move_to(*a); c.curve_to(lerp(a[0], b[0], .35), a[1] - r * .05, lerp(a[0], b[0], .7), b[1] - r * .06, *b); c.set_source_rgb(.10, .075, .08); c.set_line_width(r * .095); c.stroke_preserve(); c.set_source_rgba(.70, .62, .58, .45); c.set_line_width(r * .02); c.stroke(); c.restore()
        if not self.shades:
            return
        dl = 16 * p["low"]
        for s in (-1, 1):                                                      # temples
            a, b = on(s * 46, -7 + dl), on(s * 92, -6 + dl * .3)
            if a[2] > -.10:
                c.move_to(*a[:2]); c.line_to(*b[:2]); c.set_source_rgb(.03, .025, .03); c.set_line_width(r * .13); c.stroke()
        a, b = wrap(-44, -13 + dl, 1.04), wrap(44, -13 + dl, 1.04); m = wrap(0, -13 + dl, 1.07)
        c.move_to(*a); c.curve_to(lerp(a[0], m[0], .6), m[1], lerp(b[0], m[0], .6), m[1], *b); c.set_source_rgb(.025, .02, .028); c.set_line_width(r * .17); c.stroke()
        for s in (-1, 1):
            q = [wrap(s * lo, la + dl, 1.045) for lo, la in ((5, -15), (22, -17), (54, -15), (57, -2), (48, 13), (30, 16), (12, 14), (5, 0))]
            if abs(q[2][0] - q[0][0]) < r * .05:
                continue

            def lens():
                c.move_to(*q[0]); c.curve_to(*q[1], *q[1], *q[2]); c.curve_to(*q[3], *q[4], *q[5]); c.curve_to(*q[6], *q[7], *q[0]); c.close_path()
            lens(); c.set_source_rgb(.03, .024, .034); c.fill_preserve(); c.set_line_width(r * .05); c.set_source_rgb(.015, .012, .018); c.stroke()
            c.save(); lens(); c.clip()
            x0, x1 = sorted((q[0][0], q[2][0])); y0, y1 = q[1][1], q[5][1]; W_ = x1 - x0; H_ = y1 - y0
            lg = cairo.LinearGradient(0, y0, 0, y1); lg.add_color_stop_rgb(0, .10, .07, .10); lg.add_color_stop_rgb(.55, .025, .02, .03); lg.add_color_stop_rgb(1, .13, .08, .08); c.set_source(lg); c.paint()
            if self.reflect:
                c.save(); c.translate((x0 + x1) / 2, (y0 + y1) / 2); self.reflect(c, W_, H_, s, t); c.restore()
            o = (-p["yaw"] / 50.0) * W_ * .5                                   # hard glints slide as he turns
            for u, wd, col, al in ((.52, .20, (1, .97, .92), .78), (.36, .06, (1, .90, .78), .40)):
                X = x0 + W_ * u + o
                c.move_to(X, y1 - H_ * .12); c.line_to(X + W_ * .32, y0 + H_ * .10); c.line_to(X + W_ * (.32 + wd), y0 + H_ * .10); c.line_to(X + W_ * wd, y1 - H_ * .12); c.close_path(); g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgba(0, *col, al); g.add_color_stop_rgba(.45, *col, al * .35); g.add_color_stop_rgba(1, *col, .04); c.set_source(g); c.fill()
            c.restore()
            c.save(); lens(); c.clip(); c.move_to(*q[4]); c.curve_to(*q[5], *q[5], *q[6]); c.set_source_rgba(1, .72, .42, .55); c.set_line_width(r * .05); c.stroke(); c.restore()

    def _flat_cap(self, c, J, on, wrap, loc, ny, lw):
        p, r = J["p"], self.r
        bare = 0.0 if self._shades and self.off is None else 8.0 if not self._shades else 8 * smoothstep(self.off - .25, self.off + .15, self.t)
        nod = p["nod"] / 90.0
        band = [wrap(lo, -19 - bare - 4 * math.cos(lo * D), 1.05) for lo in range(-88, 89, 8)]
        band = [on(lo - p["yaw"], -21 - bare - 3 * math.cos(lo * D), 1.06)[:2] for lo in range(-92, 93, 8)]
        f = ny
        A, B = band[0], band[-1]

        def dome():
            c.move_to(*A)
            c.curve_to(*loc(-1.36 + .05 * f, -.42 + nod * .2), *loc(-1.26, -.78 + nod * .2), *loc(-.86 + .06 * f, -1.02 + nod * .3)); c.curve_to(*loc(-.56 + .05 * f, -1.22 + nod * .3), *loc(-.30, -1.30 + nod * .35), *loc(.02 - .10 * f, -1.31 + nod * .35))
            c.curve_to(*loc(.40, -1.27 + nod * .4), *loc(.92 + .10 * f, -1.02 + nod * .45), *loc(1.20 + .12 * f, -.70 + nod * .5)); c.curve_to(*loc(1.32 + .12 * f, -.56 + nod * .5), *loc(1.26 + .08 * f, -.36 + nod * .4), *B)
            [c.line_to(*q) for q in reversed(band)]; c.close_path()
        dome(); c.set_source_rgb(*INK); c.set_line_width(lw * 1.5); c.stroke()
        dome(); g = cairo.LinearGradient(*loc(-1.2, -.9), *loc(1.0, -.2)); g.add_color_stop_rgb(0, .29, .22, .215); g.add_color_stop_rgb(.35, .150, .120, .135); g.add_color_stop_rgb(1, .065, .052, .066); c.set_source(g); c.fill()
        c.save(); dome(); c.clip()
        for i in range(-26, 27):                                               # herringbone, very fine
            for j in range(14):
                a = loc(i * .052 + (.026 if j % 2 else 0), -1.34 + j * .075); b = loc(i * .052 + (.052 if j % 2 else -.026), -1.34 + j * .075 + .060); c.move_to(*a); c.line_to(*b)
        c.set_source_rgba(.95, .78, .62, .10); c.set_line_width(r * .014); c.stroke()
        top = loc(.02 - .10 * f, -1.27 + nod * .35)
        for lo in (-66, -24, 24, 66):                                          # panels: a dark seam with a lit edge
            x = math.sin(clamp(lo + p["yaw"], -92, 92) * D)
            for o, col, wd in ((0, (*INK, .85), .035), (-.022, (*AMBER, .22), .016)):
                c.move_to(top[0] + o * r, top[1]); c.curve_to(*loc(x * .62 + o, -1.10 + nod * .3), *loc(x * 1.08 + o, -.80 + nod * .3), *loc(x * 1.05 + o, -.34)); c.set_source_rgba(*col); c.set_line_width(r * wd); c.stroke()
        c.move_to(*A); [c.line_to(*q) for q in band]; c.set_source_rgba(*INK, .8); c.set_line_width(r * .20); c.stroke()
        c.move_to(*loc(-1.17, -.46)); c.curve_to(*loc(-1.20, -.76), *loc(-.85, -1.00), *loc(-.50, -1.14)); c.set_source_rgba(1, .72, .38, .85); c.set_line_width(r * .055); c.stroke()
        c.restore()
        c.save(); c.translate(*top); c.rotate(J["ha"]); c.scale(r * .15, r * .055); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgb(.14, .11, .12); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(r * .035); c.stroke()
        inner, outer = [], []                                                  # a short stiff peak right over the glasses
        for i in range(23):
            lo = -64 + 128 * i / 22.0; k = math.cos(lo * 90 / 64 * D) ** .6; wl = lo + p["yaw"]
            if math.cos(wl * D) < -.05:
                continue
            x, y, _ = on(lo, -20 - bare, 1.05); inner.append((x, y - r * .03)); X, Y, _ = on(lo, -19 - bare, 1.05 + .30 * k); outer.append((X, Y + r * (.05 + .10 * k * max(0, math.cos(wl * D)) + .22 * k * max(0, nod))))
        if len(inner) > 3:
            c.move_to(*inner[0]); [c.line_to(*q) for q in inner[1:]]; [c.line_to(*q) for q in reversed(outer)]; c.close_path(); c.set_source_rgb(.085, .068, .082); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(lw * .7); c.stroke()
            c.move_to(*outer[1]); [c.line_to(*q) for q in outer[2:-1]]; c.set_source_rgba(1, .72, .42, .50); c.set_line_width(r * .028); c.stroke()

    # ------------------------------------------------------------ everything in order
    def _cigar(self, c, g, J, t):
        h = self.h
        x, y, a, q = self._cig(J)
        c.save(); c.translate(x, y); c.rotate(a); w = .031 * h; x0, x1 = -.066 * h, .094 * h
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for grow, col in ((.013 * h, INK), (0, (.34, .165, .085))):
            c.move_to(x0, 0); c.line_to(x1, 0); c.set_source_rgb(*col); c.set_line_width(w + grow); c.stroke()
        c.move_to(x0, -w * .24); c.line_to(x1, -w * .24); c.set_source_rgba(.86, .50, .26, .75); c.set_line_width(w * .20); c.stroke()
        for i in range(5):
            u = lerp(x0, x1, (i + .5) / 5); c.move_to(u - .006 * h, -w * .45); c.line_to(u + .006 * h, w * .45)
        c.set_source_rgba(.13, .05, .02, .55); c.set_line_width(.003 * h); c.stroke()
        c.rectangle(-.030 * h, -w * .5, .020 * h, w); c.set_source_rgb(.60, .10, .10); c.fill()
        for k in (-.032, -.011):
            c.rectangle(k * h, -w * .5, .0042 * h, w); c.set_source_rgb(*GOLD); c.fill()
        e = clamp(.42 + .14 * noise(t * 2.3, 3.0) + .70 * J["p"]["drag"])
        c.save(); c.translate(x1 + .003 * h, 0); c.scale(.0105 * h, w * .52); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgb(.95, .16 + .25 * e, .05); c.fill_preserve(); c.set_source_rgb(.18, .06, .05); c.set_line_width(.003 * h); c.stroke()
        for i in range(5):
            u, v = x1 + .003 * h + .006 * h * (rand(i, 3) - .5), w * .7 * (rand(i, 4) - .5); c.arc(u, v, .0026 * h * (1 + e), 0, 7); c.set_source_rgba(1, .90, .60, clamp(e + .3 * noise(t * 5 + i, 1))); c.fill()
        c.restore()
        fx.glow_dot(g, *self.tip(t), (.040 + .075 * e) * h, (1, .40, .12), .30 + .5 * e)

    def draw_all(self, c, g, t, held=None):
        J = self.joints(t)
        h, w = self.h, self.b["w"] * self.h
        self._shoe(c, J["lan"][0] + .012 * h, J["lan"][1] + .010 * h, 0)
        self._tube(c, [J["lhip"], J["lkn"], J["lan"]], w * 1.10, CLOTH_D)
        self._suit(c, J, t)
        self._shoe(c, J["ran"][0] + .030 * h, J["ran"][1] + .040 * h, .55 + J["bob"] * 6)
        x, y = J["ran"]; limb(c, [(x - .012 * h, y - .012 * h), (x, y), (x + .014 * h, y + .020 * h)], w * .62, (.10, .08, .10), INK, .6, .12)
        self._tube(c, [(J["rhip"][0] - .115 * h, J["rhip"][1] + .02 * h), J["rkn"], J["ran"]], w * 1.18, CLOTH)
        near = math.hypot(J["lha"][0] - J["head"][0], J["lha"][1] - J["head"][1]) < self.r * 1.9
        nearr = math.hypot(J["rha"][0] - J["head"][0], J["rha"][1] - J["head"][1]) < self.r * 1.9
        for n, nr in (("l", near), ("r", nearr)):
            if not nr:
                self._arm(c, J, n, t)
        self._head(c, J, t)
        for n, nr in (("l", near), ("r", nearr)):
            if nr:
                self._arm(c, J, n, t)
        self._cigar(c, g, J, t); self.hand(c, J, "l", t)
        if held and J["p"]["hold"] > .3:
            k = J["p"]["hold"] > .5
            if k:
                self.hand(c, J, "r", t)
            held(c, J); self.hand(c, J, "r", t, "thumb" if k else None)
            return J
        elif self.off is not None and t >= self.off:
            self.glasses(c, J["rha"][0] + .03 * h, J["rha"][1] - .02 * h, .15 + J["ha"], .15 * h)
        self.hand(c, J, "r", t)
        return J
