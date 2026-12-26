"""anim.alive: figures that face the camera and move like people.

The rig (anim/rig.py) draws every figure from the side; this one keeps the same look (white figure, dark outline) but
its head and chest can turn smoothly from side to side, and it is moved by springs instead of eased key poses:

  * an acting track is a short list of clear poses, one per idea of the line: [[t, {channel: value}], ...];
  * every channel chases its pose through a spring, so nothing starts or stops dead;
  * the body leads, the head follows, the elbow and the hand come last (LAG): overlapping action;
  * a big move is prepared by a small one the other way (anticipation);
  * hair, hems and costumes hang on their own soft springs and settle after the body has stopped.

Units are fractions of the figure's height, origin on the floor between the feet; x to the right of the screen.
"""
import math

import cairo

from .core import clamp, lerp, smoothstep, noise
from .rig import EXPRESSIONS, FACE_KEYS

D = math.pi / 180
RATE = 240

# channel: (rest value, spring Hz, damping, lag s)
CHANNELS = {
    "x": (0.0, 1.6, 0.95, 0.0), "px": (0.0, 1.5, 0.80, 0.0), "dip": (0.0, 1.9, 0.80, 0.0), "up": (0.0, 2.4, 0.85, 0.0),
    "lean": (0.0, 1.5, 0.78, 0.0), "slump": (0.0, 1.2, 1.0, 0.03), "body": (0.0, 1.5, 0.85, 0.02),
    "yaw": (0.0, 1.7, 0.88, 0.05), "nod": (0.0, 1.8, 0.88, 0.06), "tilt": (0.0, 1.4, 0.80, 0.09),
    "lx": (-0.105, 1.9, 0.72, 0.10), "ly": (0.265, 1.9, 0.72, 0.08), "rx": (0.105, 1.9, 0.72, 0.10), "ry": (0.265, 1.9, 0.72, 0.08),
    "shrug": (0.0, 1.8, 0.85, 0.02),
    "gx": (0.0, 5.0, 1.0, 0.0), "gy": (0.0, 5.0, 1.0, 0.0),
}
# the expression tables call the slant of the brows "tilt"; here "tilt" is the head's, so the brows get "slant"
FACE_CH = {k: "slant" if k == "tilt" else k for k in FACE_KEYS}
for _k, _c in FACE_CH.items():
    CHANNELS[_c] = (EXPRESSIONS["neutral"][_k], 2.6, 1.0, 0.04)

ANTICIPATE = {"ly": 0.10, "ry": 0.10, "up": 0.0, "yaw": 0.05, "lean": 0.12, "dip": 0.0}


def _spring(target, hz, zeta):
    """a sampled target -> the path of a mass on a spring that chases it"""
    w = 2 * math.pi * hz
    dt = 1.0 / RATE
    x, v, out = target[0], 0.0, []
    for y in target:
        v += (w * w * (y - x) - 2 * zeta * w * v) * dt
        x += v * dt
        out.append(x)
    return out


class Act:
    """a whole performance worked out in advance: act(name, t) reads any channel at any time"""

    def __init__(self, keys, dur, waves=(), seed=0.0, t0=-1.5, channels=None):
        self.t0, self.seed = t0, seed
        n = int((dur + 1.0 - t0) * RATE)
        ks = []
        for k in sorted(keys, key=lambda k: k[0]):
            pose = dict(k[1])
            if "face" in pose:
                face = EXPRESSIONS[pose.pop("face")]
                pose = dict({c: face[k] for k, c in FACE_CH.items()}, **pose)
            ks.append((float(k[0]), pose, float(k[2]) if len(k) > 2 else 0.22))
        self.ch = {}
        for c, (rest, hz, zeta, lag) in (channels or CHANNELS).items():
            segs, cur = [], rest
            for tk, pose, ramp in ks:
                if c in pose and pose[c] != cur:
                    segs.append((tk + lag, cur, float(pose[c]), ramp))
                    cur = float(pose[c])
            tgt, ant = [], ANTICIPATE.get(c, 0.0)
            for i in range(n):
                t = t0 + i / RATE
                v = segs[0][1] if segs else rest
                for ts, a, b, ramp in segs:
                    if t >= ts:
                        v = lerp(a, b, smoothstep(0.0, 1.0, (t - ts) / ramp))
                    elif ant and ts - 0.20 < t:
                        v -= (b - a) * ant * math.sin(math.pi * (t - ts + 0.20) / 0.20) ** 2
                tgt.append(v)
            self.ch[c] = _spring(tgt, hz, zeta) if segs else tgt
        self.waves = [tuple(w) for w in waves]        # (hand "l"|"r", t0, t1, hz, size)
        # nothing alive moves in a straight line: hands swing along an arc, the head dips in the middle of a turn and the
        # eyes go first
        self.arcs, self.turns = [], []
        cur = {c: v[0] for c, v in (channels or CHANNELS).items()}
        for tk, pose, ramp in ks:
            if tk > t0 + .6:
                for h in "lr":
                    dx, dy = pose.get(h + "x", cur[h + "x"]) - cur[h + "x"], pose.get(h + "y", cur[h + "y"]) - cur[h + "y"]
                    d = math.hypot(dx, dy)
                    if d > .05:
                        s = 1 if (dy if h == "l" else -dy) >= 0 else -1       # always the outer side of the body
                        self.arcs.append((h, tk + .04, ramp + .42, -dy * s * .15, dx * s * .15))
                dy_ = pose.get("yaw", cur["yaw"]) - cur["yaw"]
                if abs(dy_) > 11:
                    self.turns.append((tk - .07, ramp + .40, clamp(dy_ / 40, -1, 1)))
            cur.update({c: v for c, v in pose.items() if c in cur})

    def raw(self, c, t):
        a = self.ch[c]
        f = clamp((t - self.t0) * RATE, 0, len(a) - 1.001)
        i = int(f)
        return a[i] + (a[i + 1] - a[i]) * (f - i)

    def pose(self, t):
        p = {c: self.raw(c, t) for c in self.ch}
        s = self.seed
        # never frozen: breath and a slow shift of weight (small, no jitter)
        br = math.sin(2 * math.pi * 0.27 * t + s)
        p["breath"] = br
        p["px"] += 0.006 * noise(t * 0.28, s + 1.0)
        p["lean"] += 0.7 * noise(t * 0.24, s + 2.0)
        p["yaw"] += 2.0 * noise(t * 0.30, s + 3.0)
        p["tilt"] += 1.0 * noise(t * 0.22, s + 4.0)
        for h, a, ln, ox, oy in self.arcs:
            if a < t < a + ln:
                w = math.sin(math.pi * smoothstep(0, 1, (t - a) / ln)); p[h + "x"] += ox * w; p[h + "y"] += oy * w
        for a, ln, k in self.turns:
            if a < t < a + ln:
                u = (t - a) / ln; p["nod"] += 6.5 * abs(k) * math.sin(math.pi * u) ** 2
                p["gx"] += 9 * k * smoothstep(0, .18, u) * (1 - smoothstep(.40, .85, u)); p["tilt"] += 2.5 * k * math.sin(math.pi * u) ** 2
        for h in "lr":                                                         # the wrist is dragged by the arm
            v = (self.raw(h + "x", t) - self.raw(h + "x", t - .06)) / .06, (self.raw(h + "y", t) - self.raw(h + "y", t - .06)) / .06
            p[h + "wr"] = p.get(h + "wr", 0.0) + clamp(-26 * v[0] + (14 if h == "r" else -14) * v[1], -24, 24)
        for h, a, b, hz, size in self.waves:
            w = smoothstep(a, a + 0.35, t) * (1 - smoothstep(b - 0.45, b, t))
            if w > 0:
                ph = 2 * math.pi * hz * (t - a)
                p[h + "x"] += w * size * math.sin(ph)
                p[h + "y"] += w * size * 0.22 * (1 - math.cos(2 * ph))
                p[h + "wr"] = p.get(h + "wr", 0.0) + w * 26 * math.sin(ph - 0.9)      # the wrist drags behind
        return p


class Drag:
    """something soft hanging from a moving point: fn(t) -> (x, y) is where it would hang at rest"""

    def __init__(self, fn, dur, hz=2.0, zeta=0.28, t0=-1.5):
        n = int((dur + 1.0 - t0) * RATE)
        pts = [fn(t0 + i * 4 / RATE) for i in range(n // 4 + 2)]
        full = [[], []]
        for i in range(n):
            j, u = i // 4, (i % 4) / 4.0
            for k in (0, 1):
                full[k].append(lerp(pts[j][k], pts[j + 1][k], u))
        self.t0, self.xy = t0, (_spring(full[0], hz, zeta), _spring(full[1], hz, zeta))

    def __call__(self, t):
        f = clamp((t - self.t0) * RATE, 0, len(self.xy[0]) - 1.001)
        i = int(f)
        return tuple(a[i] + (a[i + 1] - a[i]) * (f - i) for a in self.xy)


# ------------------------------------------------------------------ the figure
FILL, LINE = (0.965, 0.955, 0.93), (0.10, 0.085, 0.10)
HAIR = (0.36, 0.22, 0.15)


def _elbow(root, hand, a, b, side):
    """the middle joint of an arm or leg: always on the same side, so it can never flip over"""
    dx, dy = hand[0] - root[0], hand[1] - root[1]
    d = clamp(math.hypot(dx, dy), abs(a - b) + 1e-3, (a + b) * 0.998)
    n = max(1e-6, math.hypot(dx, dy))
    ux, uy = dx / n, dy / n
    k = (a * a + d * d - b * b) / (2 * d)
    h = math.sqrt(max(0.0, a * a - k * k))
    return (root[0] + ux * k - uy * h * side, root[1] + uy * k + ux * h * side), (root[0] + ux * d, root[1] + uy * d)


def limb(c, pts, w, fill=FILL, line=LINE, shade=0.80, edge=0.17):
    """two bones as one soft tube: dark outline, shadow side, lit side"""
    (x0, y0), (x1, y1), (x2, y2) = pts
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    lw = max(1.2, w * edge)

    def path():
        k = 0.42                                   # a soft joint, not a hinge
        c.move_to(x0, y0)
        c.line_to(lerp(x1, x0, k), lerp(y1, y0, k))
        c.curve_to(lerp(x1, x0, k * .35), lerp(y1, y0, k * .35), lerp(x1, x2, k * .35), lerp(y1, y2, k * .35), lerp(x1, x2, k), lerp(y1, y2, k))
        c.line_to(x2, y2)
    path(); c.set_source_rgb(*line); c.set_line_width(w + 2 * lw); c.stroke()
    path(); c.set_source_rgb(*[v * shade for v in fill]); c.set_line_width(w); c.stroke()
    c.save(); c.translate(-w * 0.09, -w * 0.07)
    path(); c.set_source_rgb(*fill); c.set_line_width(w * 0.78); c.stroke()
    c.restore()


class Person:
    """one figure seen from the front. body: head radius, torso, leg, arm lengths and widths in heights"""

    skin, dangle = FILL, 1.0       # colour of the hands; how much the feet of a seated figure swing
    hat = lip = None               # painters: hat(c, who, J, t), lip(c, who, J, r) = a moustache
    KID = dict(r=0.140, torso=0.225, leg=0.355, arm=(0.145, 0.140), w=0.070, aw=0.060, tw=0.115, sh=0.075, hip=0.036)

    def __init__(self, act, h=430.0, x=540.0, floor=1130.0, dur=5.0, hair="pigtails", costume=None, body=None, blinks=(), sit=None, shoes=(0.62, 0.10, 0.12)):
        self.act, self.h, self.x, self.floor = act, float(h), float(x), float(floor)
        self.b = dict(self.KID, **(body or {}))
        self.hair, self.costume, self.blinks, self.sit, self.shoes = hair, costume, blinks, sit, shoes     # sit: seat height
        self.tails = [Drag(lambda t, s=s: self._tail_rest(t, s), dur, 1.9, 0.26) for s in (-1, 1)] if hair == "pigtails" else []
        self.swing = Drag(lambda t: (self.joints(t)["chest"][0], self.joints(t)["chest"][1]), dur, 1.7, 0.30)

    # -------------------------------------------------------------- joints
    def joints(self, t, p=None):
        p = p or self.act.pose(t)
        b, h = self.b, self.h
        ank = b["w"] * 0.45
        x0 = self.x + p["x"] * h
        px, py = x0 + p["px"] * h, self.floor - (ank + b["leg"] - p["dip"] + p["up"]) * h
        if self.sit is not None:
            py = self.floor - self.sit + p["dip"] * h
        a = p["lean"] * D
        tl = b["torso"] * (1 - 0.13 * p["slump"] + 0.012 * p["breath"]) * h
        cx, cy = px + math.sin(a) * tl, py - math.cos(a) * tl
        J = {"pelvis": (px, py), "chest": (cx, cy), "p": p}
        ha = (p["lean"] * 0.6 + p["tilt"]) * D
        r = b["r"] * h
        J["head"] = (cx + math.sin(ha) * r * 0.92 + math.sin(p["yaw"] * D) * r * 0.10,
                     cy - math.cos(ha) * r * 0.92 + p["slump"] * r * 0.20 + max(0.0, p["nod"]) / 90 * r * 0.35)
        J["ha"] = ha
        wide = b["sh"] * h * (0.35 + 0.65 * math.cos(p["body"] * D))
        for s, n in ((-1, "l"), (1, "r")):
            sx = cx + s * wide * math.cos(a)
            sy = cy + s * wide * math.sin(a) + (0.052 + 0.040 * p["slump"] - 0.035 * p["shrug"]) * h
            hx, hy = cx + p[n + "x"] * h, cy + p[n + "y"] * h
            # the elbow points outwards whether the hand is up or down; in between it swings through towards us
            up, H_ = _elbow((sx, sy), (hx, hy), b["arm"][0] * h, b["arm"][1] * h, s)
            down, _ = _elbow((sx, sy), (hx, hy), b["arm"][0] * h, b["arm"][1] * h, -s)
            k = smoothstep(0.015 * h, 0.150 * h, hy - sy)
            ex, ey = lerp(up[0], down[0], k), lerp(up[1], down[1], k)
            J[n + "sh"], J[n + "el"], J[n + "ha"] = (sx, sy), (ex, ey), H_
            qx = px + s * b["hip"] * h
            fx_, fy = x0 + s * (b["hip"] + 0.022) * h, self.floor - ank * h - max(0.0, p["up"]) * h
            if self.sit is not None:                   # knees towards us, the feet dangle and swing a little
                sw = 0.030 * self.dangle * math.sin(2 * math.pi * 0.55 * t + (0 if s < 0 else 2.2)) * h
                kx, ky = px + s * 0.075 * h + p["body"] / 90 * 0.12 * h, py + 0.055 * h
                J[n + "hip"], J[n + "kn"], J[n + "an"] = (qx, py), (kx, ky), (kx + sw * .6 + p["body"] / 90 * .03 * h, ky + 0.185 * h - abs(sw) * .4)
                continue
            K, A = _elbow((qx, py), (fx_, fy), b["leg"] * 0.5 * h, b["leg"] * 0.505 * h, -s)
            J[n + "hip"], J[n + "kn"], J[n + "an"] = (qx, py), K, A
        return J

    def _on_head(self, J, lon, lat):
        """a point on the round head: lon to the side, lat down (degrees) -> (x, y, how much it faces us)"""
        p, r = J["p"], self.b["r"] * self.h
        lo, la = (lon + p["yaw"]) * D, (lat + p["nod"] * 0.8) * D
        x, y = r * math.sin(lo) * math.cos(la), r * math.sin(la)
        c, s = math.cos(J["ha"]), math.sin(J["ha"])
        return J["head"][0] + x * c - y * s, J["head"][1] + x * s + y * c, math.cos(lo) * math.cos(la)

    def _on_head_at(self, J, lon, lat, R=1.0):
        """the same point R times off the head's centre"""
        x, y, f = self._on_head(J, lon, lat)
        return lerp(J["head"][0], x, R), lerp(J["head"][1], y, R), f

    def _tail_rest(self, t, s):
        J = self.joints(t)
        x, y, _ = self._on_head(J, s * 100, 8)
        r = self.b["r"] * self.h
        return x + s * r * 0.62 * math.cos(J["p"]["yaw"] * D), y + r * 0.92

    # -------------------------------------------------------------- drawing
    def _limb(self, c, pts, w, fill=FILL):
        limb(c, pts, w, fill)

    def _hand(self, c, J, n, s):
        w = self.b["aw"] * self.h * 1.06
        (ex, ey), (hx, hy) = J[n + "el"], J[n + "ha"]
        a = math.atan2(hy - ey, hx - ex) + J["p"].get(n + "wr", 0.0) * D
        c.save(); c.translate(hx, hy); c.rotate(a)
        lw = w * 0.17
        for grow, col in ((lw, LINE), (0, self.skin)):
            c.save(); c.translate(w * 0.05, -s * w * 0.42); c.rotate(-s * 0.7)      # thumb
            c.scale(w * 0.34 + grow, w * 0.19 + grow); c.arc(0, 0, 1, 0, 7); c.restore()
            c.set_source_rgb(*col); c.fill()
        for grow, col in ((lw, LINE), (0, self.skin)):
            c.save(); c.translate(w * 0.22, 0); c.scale(w * 0.62 + grow, w * 0.53 + grow); c.arc(0, 0, 1, 0, 7); c.restore()
            c.set_source_rgb(*col); c.fill()
        c.restore()

    def _tails(self, c, J, t):
        r = self.b["r"] * self.h
        for s, tail in zip((-1, 1), self.tails):
            ax, ay, _ = self._on_head(J, s * 100, 4)
            tx, ty = tail(t)
            dx, dy = tx - ax, ty - ay
            nx, ny = -dy, dx
            L = max(1.0, math.hypot(dx, dy)); nx, ny = nx / L, ny / L
            for grow, col in ((r * 0.055, LINE), (0, HAIR)):
                w = r * 0.27 + grow
                c.move_to(ax + nx * w * .4, ay + ny * w * .4)
                c.curve_to(ax + dx * .35 + nx * w * 1.5 + s * r * .12, ay + dy * .35 + ny * w * 1.5, ax + dx * .8 + nx * w * 1.2, ay + dy * .8 + ny * w * 1.2, tx, ty + grow)
                c.curve_to(ax + dx * .8 - nx * w * 1.2, ay + dy * .8 - ny * w * 1.2, ax + dx * .35 - nx * w * 1.3 + s * r * .12, ay + dy * .35 - ny * w * 1.3, ax - nx * w * .4, ay - ny * w * .4)
                c.close_path(); c.set_source_rgb(*col); c.fill()
            c.arc(ax + dx * .10, ay + dy * .10, r * 0.15, 0, 7); c.set_source_rgb(0.80, 0.13, 0.13); c.fill_preserve()
            c.set_source_rgb(*LINE); c.set_line_width(r * 0.05); c.stroke()

    def _blink(self, t):
        for tb in self.blinks:
            tb, d = tb if isinstance(tb, (tuple, list)) else (tb, 0.17)
            if tb <= t < tb + d:
                return 1.0 - abs(2 * (t - tb) / d - 1) ** 2.2
        return 0.0

    def _head(self, c, J, t):
        p = J["p"]
        r = self.b["r"] * self.h
        hx, hy = J["head"]
        lw = r * 0.085
        c.arc(hx, hy, r + lw, 0, 7); c.set_source_rgb(*LINE); c.fill()
        g = cairo.RadialGradient(hx - r * .25, hy - r * .45, r * .2, hx, hy, r * 1.05)
        g.add_color_stop_rgb(0, 1.0, 0.99, 0.965); g.add_color_stop_rgb(0.72, *FILL); g.add_color_stop_rgb(1, 0.83, 0.79, 0.78)
        c.arc(hx, hy, r, 0, 7); c.set_source(g); c.fill()
        ha = J["ha"]
        # face
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        blink = self._blink(t)
        for s in (-1, 1):
            x, y, f = self._on_head(J, s * 40, 20)
            if f > 0.1:
                c.save(); c.translate(x, y); c.rotate(ha); c.scale(max(.15, f), 1)
                rg = cairo.RadialGradient(0, 0, 0, 0, 0, r * .25)
                rg.add_color_stop_rgba(0, 0.95, 0.45, 0.40, 0.34 + 0.12 * max(0, p["smile"])); rg.add_color_stop_rgba(1, 0.95, 0.45, 0.40, 0)
                c.set_source(rg); c.arc(0, 0, r * .25, 0, 7); c.fill(); c.restore()
            x, y, f = self._on_head(J, s * 23 + p["gx"] * 0.5, 1 + p["gy"] * 0.5)
            if f > 0.12:
                ew = r * 0.108
                eh = r * 0.165 * max(0.0, p["eye"]) * (1 - blink)
                c.save(); c.translate(x, y); c.rotate(ha); c.scale(clamp(f * 1.06, .2, 1), 1)
                if eh > r * 0.03:
                    c.save(); c.scale(ew, eh); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgb(0.09, 0.07, 0.09); c.fill()
                    c.arc(ew * (.32 + p["gx"] * .02), -eh * .38, r * .036, 0, 7); c.set_source_rgba(1, 1, 1, .95); c.fill()
                    if p["eye"] < 0.72:
                        c.move_to(-s * ew * 1.25, -eh * .92 + p["slant"] * r * .045); c.line_to(s * ew * 1.25, -eh * .92 - p["slant"] * r * .045)     # the lid follows the brow
                        c.set_source_rgb(*LINE); c.set_line_width(r * .045); c.stroke()
                else:
                    up = 1 if p["smile"] > 0.3 else -1
                    c.move_to(-ew * 1.2, up * r * .02); c.curve_to(-ew * .5, -up * r * .055, ew * .5, -up * r * .055, ew * 1.2, up * r * .02)
                    c.set_source_rgb(*LINE); c.set_line_width(r * .055); c.stroke()
                # brow
                by = -r * (0.33 + 0.11 * p["brow"])
                c.move_to(-s * r * .13, by + p["slant"] * r * .10)
                c.line_to(s * r * .15, by - p["slant"] * r * .07)
                c.set_source_rgb(*HAIR); c.set_line_width(r * .065); c.stroke()
                c.restore()
        # nose
        x, y, f = self._on_head(J, 0, 13)
        c.save(); c.translate(x, y); c.rotate(ha)
        c.arc(0, 0, r * .05, .15 * math.pi, .85 * math.pi); c.set_source_rgba(*LINE, .6); c.set_line_width(r * .045); c.stroke(); c.restore()
        # mouth
        sm, op = p["smile"], p["open"]
        pts = []
        for i in range(9):
            u = i / 4.0 - 1
            pts.append(self._on_head(J, u * (13 + 4 * abs(sm)), 32 - sm * 7 * (u * u - .35)))
        c.move_to(*pts[0][:2])
        for q in pts[1:]:
            c.line_to(*q[:2])
        if op > 0.05:
            for i in range(8, -1, -1):
                u = i / 4.0 - 1
                q = self._on_head(J, u * (13 + 4 * abs(sm)), 32 - sm * 7 * (u * u - .35) + op * 20 * (1 - u * u))
                c.line_to(*q[:2])
            c.close_path(); c.set_source_rgb(.33, .07, .09); c.fill_preserve()
        c.set_source_rgb(*LINE); c.set_line_width(r * .055); c.stroke()
        if self.lip:
            self.lip(c, self, J, r)
        if self.hat:
            self.hat(c, self, J, t)
        if self.hair:
            self._fringe(c, J, r)

    def _fringe(self, c, J, r):
        hx, hy = J["head"]
        ha = J["ha"]
        c.save()
        c.arc(hx, hy, r * 1.005, 0, 7); c.clip()
        edge = []
        for i in range(25):
            lon = -98 + 196 * i / 24.0
            lat = -33 - 7 * math.cos(math.radians(lon * 1.0)) + 5 * abs(math.sin(math.radians(lon * 3.2 + 20)))
            if abs(lon) > 62:
                lat += (abs(lon) - 62) * 0.9
            x, y, f = self._on_head(J, lon, lat)
            if f > -0.12:
                edge.append((x, y))
        if len(edge) > 3:
            ux, uy = math.sin(ha), -math.cos(ha)
            c.move_to(*edge[0])
            for q in edge[1:]:
                c.line_to(*q)
            c.line_to(edge[-1][0] + ux * r * 2.4, edge[-1][1] + uy * r * 2.4)
            c.line_to(edge[0][0] + ux * r * 2.4, edge[0][1] + uy * r * 2.4)
            c.close_path()
            g = cairo.LinearGradient(hx, hy - r, hx, hy)
            g.add_color_stop_rgb(0, .50, .32, .21); g.add_color_stop_rgb(1, *HAIR)
            c.set_source(g); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(r * .05); c.stroke()
        c.restore()
        if self.hair == "boy":                         # a cowlick that never lies flat
            ux, uy, f = self._on_head(J, 8, -80)
            c.save(); c.translate(ux, uy + r * .06); c.rotate(ha)
            for a, L in ((-.55, .30), (.05, .40), (.62, .28)):
                q = a + .10 * math.sin(J["p"]["breath"] * 1.5 + a) - J["p"]["yaw"] / 400
                c.move_to(-r * .13, 0); c.curve_to(-r * .10 + math.sin(q) * r * L * .5, -r * L * .7, math.sin(q) * r * L * 1.2, -r * L * .9, math.sin(q) * r * L * 1.7, -r * L)
                c.curve_to(math.sin(q) * r * L * 1.1 + r * .06, -r * L * .5, r * .13, -r * .1, r * .13, 0); c.close_path()
                c.set_source_rgb(.50, .32, .21); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(r * .05); c.stroke()
            c.restore()

    def draw(self, c, t):
        J = self.joints(t)
        b, h = self.b, self.h
        w = b["w"] * h
        if self.hair == "pigtails":
            self._tails(c, J, t)
        for n, s in (("l", -1), ("r", 1)):
            self._limb(c, [J[n + "hip"], J[n + "kn"], J[n + "an"]], w, getattr(self.costume, "trousers", FILL))
            ax, ay = J[n + "an"]
            c.save(); c.translate(ax + s * w * .22, ay + w * .08)
            for grow, col in ((w * .17, LINE), (0, self.shoes)):
                c.save(); c.scale(w * .66 + grow, w * .40 + grow); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgb(*col); c.fill()
            c.restore()
        (px, py), (cx, cy) = J["pelvis"], J["chest"]
        self._limb(c, [(px, py), ((px + cx) / 2, (py + cy) / 2), (cx, cy + b["tw"] * h * .3)], b["tw"] * h, getattr(self.costume, "trousers", FILL))
        def arms(near=None):
            for n, s in (("l", -1), ("r", 1)):
                if near and math.hypot(J[n + "ha"][0] - J["head"][0], J[n + "ha"][1] - J["head"][1]) > near:
                    continue
                self._limb(c, [J[n + "sh"], J[n + "el"], J[n + "ha"]], b["aw"] * h, getattr(self.costume, "sleeve", FILL))
                if hasattr(self.costume, "cuff"):
                    self.costume.cuff(c, self, J, n)
                self._hand(c, J, n, s)
        front = getattr(self.costume, "arms_front", False)
        if not front:
            arms()                                     # out of the costume's arm holes
        if self.costume:
            sx, sy = self.swing(t)
            self.costume(c, self, J, t, (sx - cx, sy - cy))
        if front:
            arms()
        self._head(c, J, t)
        # a hand that comes up to the face passes in front of it
        c.save(); c.arc(J["head"][0], J["head"][1], b["r"] * h * 1.085, 0, 7); c.clip(); arms(b["r"] * h * 1.55); c.restore()
        return J

