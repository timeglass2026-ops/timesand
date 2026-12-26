"""anim.acts: what characters DO - locomotion with planted feet, keyed actions, and the per-actor timeline.

Locomotion (walk, trudge, brisk, run, stairs) is procedural: the feet are placed in the world and the legs are
solved with IK, so feet never slide, even when the character speeds up, slows down, or walks up a staircase.
One-shot actions (fall, get up, sit down, crouch, place, cheer, puff on a cigar ...) are key poses with easing,
anticipation and overshoot. Every action blends into the next one.

Actor script (JSON-friendly):
    {"id": "young", "kind": "adult", "h": 300, "look": "young_grandpa", "x": 200, "f": 1,
     "props": {"r": "book"},
     "do": [ {"t": 0, "do": "walk", "to": 600, "speed": 170},
             {"do": "sit", "seat": [640, 1210]},
             {"t": 6.0, "do": "stand_up"}, {"do": "run", "to": 1400} ]}
"""
import math
import random

from .core import clamp, lerp, ease, smoothstep, noise, fbm, rand, Track
from . import atelier, rig
from .rig import P, Body, fk, solve_leg, solve_arm, ground_pose, mix, add, dir_down, LOOKS

GAITS = {
    #          stride beta  lift   bob    lean  neck  arm  elbow hip_k
    "walk":   (0.80, 0.60, 0.065, 0.012, 5.0, 4.0, 24.0, 18.0, 0.955),
    "brisk":  (0.92, 0.58, 0.075, 0.015, 8.0, 2.0, 30.0, 22.0, 0.950),
    "trudge": (0.56, 0.66, 0.040, 0.008, 13.0, 24.0, 8.0, 10.0, 0.950),
    "sneak":  (0.62, 0.62, 0.060, 0.006, 18.0, 10.0, 10.0, 60.0, 0.880),
    "run":    (1.50, 0.37, 0.170, 0.030, 15.0, 2.0, 48.0, 88.0, 0.900),
    "old":    (0.52, 0.68, 0.035, 0.006, 10.0, 8.0, 10.0, 18.0, 0.945),
}


class State:
    def __init__(self, x, f=1, posture="stand", y=None, extra=None):
        self.x, self.f, self.posture, self.y = x, f, posture, y
        self.extra = dict(extra or {})

    def copy(self, **kw):
        s = State(self.x, self.f, self.posture, self.y, self.extra)
        s.__dict__.update(kw)
        return s


class Action:
    blend = 0.25
    dur = 0.0
    loops = False          # open ended (idle, type, talk ...)

    def __init__(self, actor, st, spec):
        self.actor, self.st, self.spec = actor, st, spec
        self.body = actor.body
        self.gy = actor.ground
        self.blend = float(spec.get("blend", self.blend))
        self.events = []

    def end_state(self):
        return self.st

    def pose(self, tl):
        raise NotImplementedError


# ------------------------------------------------------------------ locomotion
def _profile(dist, dur, acc):
    """distance travelled at local time t with a trapezoid speed profile"""
    acc = min(acc, dur / 2.0)
    vmax = dist / max(1e-6, dur - acc)

    def d(t):
        t = clamp(t, 0, dur)
        if t < acc:
            return 0.5 * vmax / acc * t * t
        if t > dur - acc:
            r = dur - t
            return dist - 0.5 * vmax / acc * r * r
        return 0.5 * vmax * acc + vmax * (t - acc)
    return d


class Walk(Action):
    """walk / brisk / trudge / sneak / run / old - from the current x to spec["to"] along the ground."""
    blend = 0.22

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        g = spec.get("gait") or spec.get("do", "walk")
        self.gait = g if g in GAITS else "walk"
        S, beta, lift, bob, lean, neck, arm, elbow, hk = GAITS[self.gait]
        h = self.body.h
        self.S, self.beta, self.lift, self.bob = S * h * float(spec.get("stride", 1.0)), beta, lift * h, bob * h
        self.lean_, self.neck_, self.arm, self.elbow, self.hk = lean, neck, arm, elbow, hk
        self.x0 = st.x
        self.x1 = float(spec.get("to", st.x + st.f * 300))
        self.f = 1 if self.x1 >= self.x0 else -1
        self.dist = abs(self.x1 - self.x0)
        base_speed = {"walk": 0.62, "brisk": 0.85, "trudge": 0.34, "sneak": 0.4, "run": 1.9, "old": 0.30}[self.gait] * h
        speed = float(spec.get("speed", base_speed))
        self.dur = float(spec.get("dur", self.dist / max(1.0, speed)))
        # owner 2026-12-21 ("nagyon darabos ... rendesen legyen leanimálva a séta, a futás"): a slow walk is SHORT
        # steps at a lively cadence, not giant strides in slow motion. Real people shorten the stride as they slow
        # down (stride ~ speed^0.7) and lengthen it when they hurry; the swing height and arm swing follow.
        if "stride" not in spec and self.dist > 1:
            r = (self.dist / max(1e-3, self.dur)) / max(1.0, base_speed)
            k = clamp(r ** 0.7, 0.38, 1.3)
            self.S *= k
            self.lift *= k ** 0.5
            self.bob *= k ** 0.6
            self.arm *= clamp(k ** 0.6, 0.55, 1.2)
        self.acc = float(spec.get("acc", 0.30 if self.gait != "run" else 0.22))
        self.d = _profile(self.dist, self.dur, self.acc)
        self.seed = actor.seed
        # footfalls for sound: every time a foot is planted
        for i in range(2):
            n = 0
            while True:
                dd = (n - 0.5 * i) * self.S
                if dd > self.dist + 1e-6:
                    break
                if dd > 0.05 * self.S:
                    self.events.append((self._t_of(dd), "step", {"foot": "lr"[i], "gait": self.gait}))
                n += 1

    def _t_of(self, dd):
        lo, hi = 0.0, self.dur
        for _ in range(40):
            m = (lo + hi) / 2
            if self.d(m) < dd:
                lo = m
            else:
                hi = m
        return hi

    def end_state(self):
        return self.st.copy(x=self.x1, f=self.f, posture="stand")

    def ground_at(self, x):
        """the hips follow a SMOOTH ground: a triangle-weighted average over about one stride, so on stairs the
        body glides up instead of jumping at every step edge (the feet still land on the real steps)"""
        S = self.S
        tot, wsum = 0.0, 0.0
        for k in range(-8, 9):
            w = 9 - abs(k)
            tot += w * self.gy(x + k * S * 0.075)
            wsum += w
        return tot / wsum

    def pose(self, tl):
        b = self.body
        f = self.f
        d = self.d(tl)
        x = self.x0 + f * d
        ph = d / self.S
        # stride amplitude grows in during the first steps (no robotic first frame)
        amp = smoothstep(0.0, 0.18, d / max(1.0, self.S)) if self.dist > 1 else 0.0
        amp = min(amp, smoothstep(0.0, 0.18, (self.dist - d) / max(1.0, self.S)) * 0.5 + 0.5) if self.dist > 1 else 0.0
        hip_h = b.leg * self.hk
        a = self.beta * self.S * 0.5
        bob = -self.bob * math.cos(4 * math.pi * ph) * amp
        if self.gait == "run":
            bob = self.bob * (0.5 - abs(math.cos(2 * math.pi * ph))) * 2 * amp
        y = self.ground_at(x) - b.ankle_h - hip_h + bob
        sway = noise(self.actor.t_global * 0.7, self.seed) * 1.2
        p = P(lean=self.lean_ + 1.6 * math.cos(4 * math.pi * ph) * amp + sway, neck=self.neck_ - 1.2 * math.cos(4 * math.pi * ph))
        p.update(x=x, y=y, f=f)
        for i, s in enumerate(("l", "r")):
            u = (ph + 0.5 * i) % 1.0
            n = math.floor(ph + 0.5 * i)
            plant_d = (n - 0.5 * i) * self.S                      # root distance when this foot was planted
            plant_x = self.x0 + f * (plant_d + a)
            if u < self.beta:
                heel = smoothstep(self.beta * 0.55, self.beta, u) * 32.0 * amp
                gx = plant_x
                gyy = self.gy(gx)
                toe = (gx + f * b.foot, gyy - b.ankle_h * 0.6)
                fa = 90.0 - heel
                dx, dy = dir_down(fa, f)
                ank = (toe[0] - dx * b.foot, toe[1] - dy * b.foot) if heel > 0.5 else (gx, gyy - b.ankle_h)
            else:
                w = (u - self.beta) / (1 - self.beta)
                x_from, x_to = plant_x, plant_x + f * self.S
                gx = lerp(x_from, x_to, ease("sine_inout", w))
                g0, g1 = self.gy(x_from), self.gy(x_to)
                gyy = lerp(g0, g1, smoothstep(0.0, 0.55, w)) if g1 < g0 else lerp(g0, g1, smoothstep(0.45, 1.0, w))
                lift = self.lift * math.sin(math.pi * w) ** 0.9
                if self.gait == "run":
                    lift += self.lift * 0.6 * math.sin(math.pi * clamp(w * 1.6)) * (1 - w)
                ank = (gx, gyy - b.ankle_h - lift * amp)
                fa = lerp(58.0, 100.0, w) if w < 0.85 else lerp(100.0, 90.0, (w - 0.85) / 0.15)
                fa = lerp(90.0, fa, amp)
                # toe-off: the stance ended with the heel up (ankle raised over the toe); start the swing from
                # exactly there and ease into the swing path, so the foot never pops (owner 2026-12-14: smoother)
                heel_end = 32.0 * amp
                if heel_end > 0.5:
                    g0p = self.gy(x_from)
                    toe0 = (x_from + f * b.foot, g0p - b.ankle_h * 0.6)
                    ddx, ddy = dir_down(90.0 - heel_end, f)
                    a0 = (toe0[0] - ddx * b.foot, toe0[1] - ddy * b.foot)
                    k = smoothstep(0.0, 0.35, w)
                    ank = (lerp(a0[0], ank[0], k), lerp(a0[1], ank[1], k))
                    fa = lerp(90.0 - heel_end, fa, smoothstep(0.0, 0.25, w))
            # standing still between strides: feet under the hips
            if amp < 1:
                still = (x + f * (-0.06 if s == "l" else 0.06) * b.h * 0.5, self.gy(x) - b.ankle_h)
                ank = (lerp(still[0], ank[0], amp), lerp(still[1], ank[1], amp))
            solve_leg(b, p, s, ank, fa)
        # arms swing against the legs, a little late (follow-through)
        lag = 0.07
        for i, s in enumerate(("l", "r")):
            u = (ph + 0.5 * i - lag) % 1.0
            sw = -self.arm * math.cos(2 * math.pi * u) * amp
            p[s + "_sh"] = p["lean"] + sw + (6 if self.gait == "run" else 0)
            p[s + "_el"] = self.elbow + (12 * max(0.0, math.sin(2 * math.pi * u)) if self.gait != "run" else 8 * math.sin(2 * math.pi * u))
        return p


class Stairs(Walk):
    """walk along a terrain the scene provides (actor.ground is used anyway); kept as a name for scripts"""


class Climb(Action):
    """climb a vertical wall / rope / ladder at x = spec['wall'] up to y = spec['to'] (pelvis height)."""
    blend = 0.3

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        b = self.body
        self.f = int(spec.get("f", st.f))
        self.wall = float(spec.get("wall", st.x + self.f * b.h * 0.22))
        self.kind = spec.get("on", "wall")
        self.y0 = st.y if st.y is not None else b.stand_y(self.gy(st.x))
        self.y1 = float(spec.get("to", self.y0 - b.h * 2))
        self.step = b.h * float(spec.get("reach", 0.36))
        speed = float(spec.get("speed", b.h * 0.42))
        self.dist = abs(self.y1 - self.y0)
        self.dur = float(spec.get("dur", self.dist / speed))
        self.d = _profile(self.dist, self.dur, 0.25)
        self.x = self.wall - self.f * b.h * (0.20 if self.kind == "wall" else 0.12)
        for i in range(2):
            n = 1
            while (n - 0.5 * i) * self.step < self.dist:
                self.events.append((self._t_of((n - 0.5 * i) * self.step), "grab", {"hand": "lr"[i]}))
                n += 1

    def _t_of(self, dd):
        lo, hi = 0.0, self.dur
        for _ in range(40):
            m = (lo + hi) / 2
            if self.d(m) < dd:
                lo = m
            else:
                hi = m
        return hi

    def end_state(self):
        return self.st.copy(x=self.x, f=self.f, posture="climb", y=self.y1, extra={"wall": self.wall})

    def pose(self, tl):
        b = self.body
        f = self.f
        d = self.d(tl)
        ph = d / self.step
        y = self.y0 - d
        p = P(rot=0, lean=-4 if self.kind == "wall" else 0, neck=-12)
        p.update(x=self.x + 2 * math.sin(math.pi * 2 * ph), y=y, f=f)
        wx = self.wall - f * b.limb_w * 0.55
        for i, s in enumerate(("l", "r")):
            # hands
            u = (ph + 0.5 * i) % 1.0
            n = math.floor(ph + 0.5 * i)
            hold_y = self.y0 - (n - 0.5 * i) * self.step - b.torso * 1.15
            if u < 0.55:
                hy = hold_y
                hx = wx
            else:
                w = (u - 0.55) / 0.45
                hy = lerp(hold_y, hold_y - self.step, ease("sine_inout", w))
                hx = wx - f * b.h * 0.06 * math.sin(math.pi * w)
            solve_arm(b, p, s, (hx, hy))
            # feet: half a cycle behind the hands, lower on the wall
            u2 = (ph + 0.5 * i + 0.5) % 1.0
            n2 = math.floor(ph + 0.5 * i + 0.5)
            fy = self.y0 - (n2 - 0.5 * i - 0.5) * self.step + b.leg * 0.72
            if u2 < 0.55:
                ay = fy
                ax = wx - f * b.foot * 0.9
            else:
                w = (u2 - 0.55) / 0.45
                ay = lerp(fy, fy - self.step, ease("sine_inout", w))
                ax = wx - f * (b.foot * 0.9 + b.h * 0.07 * math.sin(math.pi * w))
            solve_leg(b, p, s, (ax, ay), 80.0)
        return p


# ------------------------------------------------------------------ keyed actions
def _K(*keys):
    """keys: (t_norm, pose, dx, dy, ease)"""
    return [k if len(k) == 5 else k + ("inout",) * (5 - len(k)) for k in keys]


STAND = P()
SIT = P(lean=-3, neck=6, l_hip=86, r_hip=92, l_knee=88, r_knee=90, l_sh=12, r_sh=22, l_el=46, r_el=54)
CROUCH = P(lean=38, neck=-8, l_hip=78, r_hip=64, l_knee=118, r_knee=104, l_ankle=-14, r_ankle=-8, l_sh=50, r_sh=62, l_el=30, r_el=26)
KNEEL = P(lean=6, neck=6, l_hip=-4, l_knee=92, r_hip=86, r_knee=88, l_sh=6, r_sh=14, l_el=20, r_el=24)
PRONE = P(rot=88, lean=0, neck=-30, l_hip=-4, r_hip=2, l_knee=8, r_knee=22, l_ankle=40, r_ankle=40, l_sh=150, r_sh=120, l_el=30, r_el=50)
PUSHUP = P(rot=58, lean=0, neck=-20, l_hip=10, r_hip=40, l_knee=50, r_knee=90, l_ankle=40, r_ankle=30, l_sh=62, r_sh=58, l_el=8, r_el=10)
ONEKNEE = P(rot=8, lean=12, neck=6, l_hip=-8, l_knee=96, r_hip=88, r_knee=96, l_sh=20, r_sh=40, l_el=18, r_el=24, l_ankle=30)
LIE_BACK = P(rot=-90, lean=0, neck=-34, l_hip=30, r_hip=14, l_knee=70, r_knee=24, l_sh=-10, r_sh=10, l_el=40, r_el=30)
CHEER = P(lean=-6, neck=-16, l_sh=160, r_sh=150, l_el=12, r_el=8, l_hip=-4, r_hip=6)
POINT = P(lean=4, neck=0, r_sh=86, r_el=4, l_sh=-4, l_el=18)
LOOKUP = P(lean=-7, neck=-34, l_sh=-12, r_sh=-6, l_el=12, r_el=14)
DESPAIR = P(lean=18, neck=26, l_sh=150, r_sh=140, l_el=150, r_el=150)
SLUMP_STAND = P(lean=16, neck=32, l_sh=-2, r_sh=2, l_el=8, r_el=6)
PHONE = P(lean=4, neck=34, r_sh=30, r_el=112, l_sh=-4, l_el=14)
BOSS = P(rot=-16, lean=2, neck=12, l_hip=86, l_knee=82, r_hip=116, r_knee=126, l_ankle=-10, r_ankle=20,
         l_sh=22, l_el=62, r_sh=30, r_el=122)


class Keyed(Action):
    """a sequence of key poses (t normalised 0..1 over dur) with root offsets; grounded if wanted"""
    KEYS = _K((0, STAND, 0, 0))
    DUR = 1.0
    GROUND = True
    END = "stand"

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        self.dur = float(spec.get("dur", self.DUR))
        self.f = int(spec.get("f", st.f))
        self.x0 = st.x
        self.y0 = st.y
        self.keys = self.build(spec)
        self.events += self.make_events()

    def build(self, spec):
        return self.KEYS

    def make_events(self):
        return []

    def end_state(self):
        k = self.keys[-1]
        b = self.body
        return self.st.copy(x=self.x0 + self.f * k[2] * b.h, f=self.f, posture=self.END,
                            y=(None if self.END == "stand" else self._root_y(k)))

    def _root_y(self, k):
        b = self.body
        base = self.y0 if self.y0 is not None else b.stand_y(self.gy(self.x0))
        return base + k[3] * b.h

    def pose(self, tl):
        u = clamp(tl / max(1e-6, self.dur))
        ks = self.keys
        if u <= ks[0][0]:
            k0 = k1 = ks[0]; w = 0.0
        else:
            k0, k1, w = ks[-1], ks[-1], 1.0
            for a, b2 in zip(ks, ks[1:]):
                if u <= b2[0]:
                    k0, k1 = a, b2
                    w = ease(b2[4], (u - a[0]) / max(1e-6, b2[0] - a[0]))
                    break
        p = mix(k0[1], k1[1], w)
        b = self.body
        dx = lerp(k0[2], k1[2], w) * b.h
        dy = lerp(k0[3], k1[3], w) * b.h
        x = self.x0 + self.f * dx
        base = self.y0 if self.y0 is not None else b.stand_y(self.gy(self.x0))
        p.update(x=x, y=base + dy, f=self.f)
        p = self.adjust(p, tl, u)
        if self.GROUND:
            p = ground_pose(b, p, self.gy(x))
        else:
            low = rig.lowest_point(b, p)
            g = self.gy(x)
            if low > g:
                p["y"] -= (low - g)
        return p

    def adjust(self, p, tl, u):
        return p


class Idle(Keyed):
    """standing still but alive: breathing, weight shift, small head moves"""
    loops = True
    DUR = 1e6

    def pose(self, tl):
        b = self.body
        t = self.actor.t_global
        sd = self.actor.seed
        base = P(**self.spec.get("pose", {})) if self.spec.get("pose") else STAND
        p = dict(base)
        br = math.sin(t * 2 * math.pi * 0.24 + sd)
        p["lean"] += 1.2 * br + 1.5 * fbm(t * 0.3, sd)
        p["neck"] += 3.0 * fbm(t * 0.25, sd + 3)
        p["l_sh"] += 2.0 * br; p["r_sh"] -= 2.0 * br
        p["l_el"] += 3 * fbm(t * 0.4, sd + 5); p["r_el"] += 3 * fbm(t * 0.4, sd + 6)
        shift = 0.012 * b.h * fbm(t * 0.18, sd + 9)
        p.update(x=self.x0 + shift, y=b.stand_y(self.gy(self.x0)), f=self.f)
        return ground_pose(b, p, self.gy(self.x0))

    def end_state(self):
        return self.st.copy(f=self.f)


class Pose(Idle):
    """hold any named pose ("pose": "lookup" | "despair" | "phone" | "point" | "cheer" ...), alive"""
    NAMED = {"lookup": LOOKUP, "despair": DESPAIR, "phone": PHONE, "point": POINT, "cheer": CHEER,
             "slump": SLUMP_STAND, "stand": STAND}

    def pose(self, tl):
        name = self.spec.get("pose", "stand")
        base = self.NAMED.get(name, STAND) if isinstance(name, str) else P(**name)
        b = self.body
        t = self.actor.t_global
        sd = self.actor.seed
        p = dict(base)
        p["lean"] += 1.0 * math.sin(t * 1.5 + sd) + 1.2 * fbm(t * 0.3, sd)
        p["neck"] += 2.0 * fbm(t * 0.3, sd + 3)
        if name == "phone":
            p["r_el"] += 2 * math.sin(t * 9 + sd) * (fbm(t, sd) > 0.1)
        if name == "cheer":
            k = abs(math.sin(t * 6))
            p["l_sh"] += 8 * k; p["r_sh"] += 8 * k
        p.update(x=self.x0, y=b.stand_y(self.gy(self.x0)), f=self.f)
        p = ground_pose(b, p, self.gy(self.x0))
        if name == "cheer":
            p["y"] -= b.h * 0.05 * abs(math.sin(t * 6))
        return p


def _turn_squash(u):
    """horizontal scale of a body turning round (u 0..1): full width, thin at the middle (seen front-on), full"""
    return max(0.22, abs(math.cos(math.pi * clamp(u))))


class Turn(Keyed):
    DUR = 0.35

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        self.f0 = st.f
        self.f = -st.f if "f" not in spec else int(spec["f"])

    def pose(self, tl):
        p = Keyed.pose(self, tl)
        if self.f0 != self.f:
            u = ease("sine_inout", clamp(tl / max(1e-6, self.dur)))
            p["f"] = self.f0 if u < 0.5 else self.f
            p["_sx"] = _turn_squash(u)
        return p

    def build(self, spec):
        return _K((0, STAND, 0, 0), (0.5, P(lean=-2, neck=0, l_sh=-12, r_sh=-12), 0, 0.01), (1, STAND, 0, 0))


class Fall(Keyed):
    """trip and fall flat on the face, forward"""
    DUR = 1.05
    GROUND = False
    END = "prone"

    def build(self, spec):
        trip = P(lean=24, neck=-20, l_hip=-30, r_hip=40, l_knee=40, r_knee=20, l_sh=110, r_sh=140, l_el=30, r_el=20)
        air = P(rot=50, lean=10, neck=-30, l_hip=-20, r_hip=10, l_knee=60, r_knee=30, l_sh=150, r_sh=160, l_el=20, r_el=30)
        hit = P(rot=86, lean=0, neck=-36, l_hip=-6, r_hip=4, l_knee=30, r_knee=40, l_ankle=40, r_ankle=40, l_sh=120, r_sh=100, l_el=70, r_el=80)
        return _K((0, STAND, 0, 0), (0.22, trip, 0.12, 0.0, "out"), (0.55, air, 0.42, 0.22, "quad_in"),
                  (0.72, hit, 0.62, 0.50, "quad_in"), (0.82, dict(hit, neck=-48, l_sh=130), 0.64, 0.47, "out"),
                  (1.0, PRONE, 0.66, 0.50, "inout"))

    def make_events(self):
        return [(self.dur * 0.72, "impact", {}), (self.dur * 0.2, "trip", {})]


class Drop(Keyed):
    """the ground gives way (broken steps, a trapdoor): fall with gravity onto whatever is below, land hard on the
    back, bounce, lie there. Needs a time-aware ground (the set's ground before and after the break)."""
    DUR = 1.4
    GROUND = False
    END = "back"

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        b = self.body
        t0 = float(spec.get("_t0", 0.0))
        gstart = actor.ground_at(st.x, t0 - 0.02)
        self.ystart = st.y if (st.y is not None and st.posture == "stand") else b.stand_y(gstart)
        if spec.get("to") is not None:
            self.drift = (float(spec["to"]) - st.x) * self.f
        else:
            self.drift = float(spec.get("dx", -0.18)) * b.h
        self.xl = st.x + self.f * self.drift
        gl = actor.ground_at(self.xl, t0 + float(spec.get("land_t", 0.6)))
        self.yland = b.stand_y(gl) + 0.47 * b.h
        self.g = float(spec.get("g", 2400.0))
        drop = max(0.0, self.yland - self.ystart)
        self.t_hit = math.sqrt(2 * drop / self.g) if drop > 1 else 0.12
        self.dur = self.t_hit + float(spec.get("lie", 0.7))
        self.events = [(self.t_hit, "impact", {}), (0.0, "trip", {})]

    def make_events(self):
        return []

    def end_state(self):
        return self.st.copy(x=self.xl, f=self.f, posture="back", y=self.yland)

    def _air(self, tl):
        air = P(rot=-35, lean=-10, neck=22, l_hip=60, r_hip=30, l_knee=70, r_knee=40, l_sh=160, r_sh=150, l_el=30,
                r_el=20)
        u = tl / max(1e-6, self.t_hit)
        p = mix(STAND, air, ease("quad_out", clamp(tl / 0.25)))
        p["rot"] = lerp(-10, -80, ease("quad_in", u))
        # flail
        p["l_sh"] += 18 * math.sin(tl * 21)
        p["r_sh"] += 18 * math.sin(tl * 19 + 1)
        return p

    def pose(self, tl):
        b = self.body
        if tl < self.t_hit:
            u = tl / max(1e-6, self.t_hit)
            p = self._air(tl)
            y = self.ystart + 0.5 * self.g * tl * tl
            x = self.x0 + self.f * self.drift * ease("sine_out", u)
        else:
            k = tl - self.t_hit
            lie = mix(dict(LIE_BACK, neck=-6, l_sh=40, r_sh=30), LIE_BACK, ease("quad_out", clamp(k / 0.35)))
            # the limbs slam down over 0.16 s instead of teleporting (owner 2026-12-14: smoother)
            p = mix(self._air(self.t_hit), lie, ease("quad_out", clamp(k / 0.16)))
            bounce = b.h * 0.05 * math.exp(-k * 9) * abs(math.sin(k * 16))
            y = self.yland - bounce
            x = self.xl
        p.update(x=x, y=y, f=self.f)
        return p


class Slip(Keyed):
    """slip and fall on the back (backwards)"""
    DUR = 1.0
    GROUND = False
    END = "back"

    def build(self, spec):
        up = P(lean=-20, neck=10, l_hip=50, r_hip=70, l_knee=10, r_knee=30, l_sh=120, r_sh=150, l_el=20, r_el=30)
        air = P(rot=-60, lean=0, neck=30, l_hip=70, r_hip=90, l_knee=40, r_knee=60, l_sh=150, r_sh=170, l_el=30, r_el=30)
        return _K((0, STAND, 0, 0), (0.25, up, -0.05, -0.03, "out"), (0.6, air, -0.25, 0.22, "quad_in"),
                  (0.75, LIE_BACK, -0.35, 0.47, "quad_in"), (0.85, dict(LIE_BACK, neck=-10), -0.36, 0.45, "out"),
                  (1.0, LIE_BACK, -0.36, 0.47))

    def make_events(self):
        return [(self.dur * 0.75, "impact", {})]


class GetUp(Keyed):
    """from lying on the face (or back) to standing, with effort"""
    DUR = 2.0
    GROUND = False

    def build(self, spec):
        keys = self._build(spec)
        if self.st.y is not None and self.st.posture in ("back", "prone"):
            # the state holds the real pelvis y while lying: make the first key land exactly there
            self.y0 = self.st.y - keys[0][3] * self.body.h
        return keys

    def _build(self, spec):
        if self.st.posture == "back":
            situp = P(rot=-20, lean=30, neck=10, l_hip=80, r_hip=60, l_knee=90, r_knee=120, l_sh=-30, r_sh=-20, l_el=20, r_el=10)
            return _K((0, LIE_BACK, 0, 0.47), (0.35, situp, 0.02, 0.30), (0.7, ONEKNEE, 0.08, 0.14),
                      (0.88, P(lean=14, neck=10, l_hip=-4, r_hip=30, r_knee=40), 0.1, 0.02), (1.0, STAND, 0.1, 0))
        return _K((0, PRONE, 0, 0.50), (0.16, dict(PRONE, neck=-10, l_sh=80, r_sh=70, l_el=100, r_el=110), 0, 0.49),
                  (0.40, PUSHUP, -0.02, 0.36, "out"), (0.62, dict(ONEKNEE, lean=30, neck=20), -0.04, 0.16, "inout"),
                  (0.80, ONEKNEE, -0.04, 0.14), (0.93, P(lean=10, neck=8, l_sh=10, r_sh=20), -0.02, -0.01, "out"),
                  (1.0, STAND, -0.02, 0))

    def pose(self, tl):
        p = super().pose(tl)
        u = clamp(tl / self.dur)
        b = self.body
        # something always touches the ground while getting up (back, knee, hands, feet)
        low = rig.lowest_point(b, p)
        p["y"] += self.gy(p["x"]) - low
        if u > 0.9:
            q = ground_pose(b, dict(p), self.gy(p["x"]))
            w = smoothstep(0.9, 1.0, u)
            p["y"] = lerp(p["y"], q["y"], w)
        return p


class SitDown(Keyed):
    """sit down on a seat: spec["seat"] = [x, y] (pelvis position on the seat)"""
    DUR = 0.9
    GROUND = False
    END = "sit"

    def build(self, spec):
        b = self.body
        sx, sy = spec.get("seat", [self.st.x, self.gy(self.st.x) - b.leg * 0.55])
        self.seat = (float(sx), float(sy))
        dx = (self.seat[0] - self.x0) * self.f / b.h
        base = b.stand_y(self.gy(self.x0))
        dy = (self.seat[1] - base) / b.h
        target = P(**spec["pose"]) if spec.get("pose") else SIT
        mid = P(lean=30, neck=0, l_hip=60, r_hip=66, l_knee=70, r_knee=74, l_sh=40, r_sh=44, l_el=20, r_el=24)
        return _K((0, STAND, 0, 0), (0.45, mid, dx * 0.6, dy * 0.55, "inout"), (0.82, dict(target, lean=target["lean"] + 6), dx, dy + 0.004, "out"),
                  (1.0, target, dx, dy))

    def end_state(self):
        return self.st.copy(x=self.seat[0], f=self.f, posture="sit", y=self.seat[1])


class StandUp(Keyed):
    DUR = 0.9
    GROUND = False

    def build(self, spec):
        b = self.body
        base = b.stand_y(self.gy(self.x0))
        y0 = self.st.y if self.st.y is not None else base
        dy = (y0 - base) / b.h
        self.y0 = base
        mid = P(lean=34, neck=4, l_hip=64, r_hip=70, l_knee=74, r_knee=80, l_sh=40, r_sh=44, l_el=20, r_el=24)
        dx = float(spec.get("dx", 0.06))
        return _K((0, SIT, 0, dy), (0.45, mid, dx * 0.5, dy * 0.6, "inout"), (1.0, STAND, dx, 0, "out"))

    def pose(self, tl):
        p = super().pose(tl)
        u = clamp(tl / self.dur)
        if u > 0.5:
            q = ground_pose(self.body, dict(p), self.gy(p["x"]))
            p["y"] = lerp(p["y"], q["y"], smoothstep(0.5, 1.0, u))
        return p


def car_motion(t, speed=1.0):
    """the ride inside a moving car (owner 2026-12-21: "amikor vezetnek, rendesen"): the body bounce on the road
    (px, + = down), the occasional bump, and the steering wheel angle (degrees, the driver corrects all the time).
    The car set and the people sitting in it read the same numbers, so the car, the wheel and the hands agree."""
    sp = max(0.2, float(speed))
    bump = 2.2 * math.sin(t * 8.3 * sp) + 1.6 * math.sin(t * 13.1 * sp + 1.3) + 1.2 * fbm(t * 3.0 * sp, 11.0)
    pot = max(0.0, math.sin(t * 0.83 * sp + 0.6)) ** 40                 # now and then a bump in the road
    bump += 9.0 * pot * math.sin(t * 22.0)
    steer = 14.0 * fbm(t * 0.32, 5.0) + 4.0 * math.sin(t * 1.1) + 2.0 * fbm(t * 1.7, 9.0)
    return bump, steer


WHEEL = (960.0, 1110.0, 130.0)                  # the car set's steering wheel: centre x, y, radius


def wheel_point(a_deg, steer):
    """a point on the steering-wheel rim seen from the side: a = 0 top, the wheel turned by `steer`"""
    cx, cy, R = WHEEL
    a = (a_deg + steer) * math.pi / 180
    return cx + 0.35 * R * math.sin(a), cy - R * math.cos(a)


class Sit(Keyed):
    """sitting, alive (breathing, small moves). "seat": [x, y]. Variants by "style": idle | write | type | slump |
    phone | boss (Grandpa: deep in the armchair, legs crossed, cigar hand up)"""
    loops = True
    DUR = 1e6
    GROUND = False
    END = "sit"

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        b = self.body
        seat = spec.get("seat") or ([st.x, st.y] if st.posture == "sit" and st.y is not None else None)
        if seat is None:
            seat = [st.x, self.gy(st.x) - b.shin - b.ankle_h]
        self.seat = (float(seat[0]), float(seat[1]))
        self.style = spec.get("style", "idle")
        self.desk = spec.get("desk")            # [x, y] of the desk top edge / keyboard
        if "rest" not in self.spec and st.extra.get("rest") and st.posture == "sit":
            self.spec = dict(self.spec, rest=st.extra["rest"])

    def end_state(self):
        ex = dict(self.st.extra)
        if self.spec.get("rest"):
            ex["rest"] = self.spec["rest"]
        ex["sit_style"] = self.style
        for k in ("desk", "feet", "cross", "pose"):
            if self.spec.get(k) is not None:
                ex["sit_" + k] = self.spec[k]
        return self.st.copy(x=self.seat[0], y=self.seat[1], f=self.f, posture="sit", extra=ex)

    def pose(self, tl):
        b = self.body
        t = self.actor.t_global
        sd = self.actor.seed
        st = self.style
        base = BOSS if st == "boss" else SIT
        if self.spec.get("pose"):
            base = P(**dict(base, **self.spec["pose"]))
        p = dict(base)
        br = math.sin(t * 2 * math.pi * 0.22 + sd)
        p["lean"] += 1.0 * br
        p["neck"] += 2.5 * fbm(t * 0.22, sd)
        p.update(x=self.seat[0], y=self.seat[1], f=self.f)
        car = bool(self.spec.get("car"))
        if car:                                   # riding: the body moves with the car, a touch late
            bump0, _ = car_motion(t - 0.04)
            p["y"] += bump0 * 0.9
            p["neck"] += 0.25 * bump0
        if st in ("write", "type", "slump") and self.desk:
            dx, dy = float(self.desk[0]), float(self.desk[1])
            if st == "slump":
                p["lean"] = 52 + 1.5 * br
                p["neck"] = 40
                solve_arm(b, p, "l", (dx - self.f * b.h * 0.02, dy - b.limb_w * 0.5))
                solve_arm(b, p, "r", (dx - self.f * b.h * 0.06, dy - b.limb_w * 0.4))
            else:
                p["lean"] = 14 + 2 * fbm(t * 0.5, sd)
                p["neck"] = 18 if st == "write" else 8
                j1 = math.sin(t * (17 if st == "type" else 5) + sd) * (b.h * 0.006)
                j2 = math.sin(t * (13 if st == "type" else 3.3) + sd + 1.7) * (b.h * 0.006)
                wob = b.h * 0.03 * fbm(t * (0.8 if st == "write" else 0.3), sd + 2)
                solve_arm(b, p, "l", (dx - self.f * b.h * 0.06, dy - b.limb_w * 0.6 + j1))
                solve_arm(b, p, "r", (dx + self.f * (b.h * 0.02 + wob), dy - b.limb_w * 0.6 + j2))
        elif st == "drive":
            # both hands on the wheel at ten and two, following it as he steers; eyes on the road
            bump, steer = car_motion(t)
            if not car:
                bump = 0.0
            p["lean"] = 6 + 1.5 * fbm(t * 0.4, sd) - 0.08 * steer
            p["neck"] = -4 + 2.5 * fbm(t * 0.5, sd + 1)
            for s_, a0 in (("r", 68.0), ("l", -68.0)):
                hx, hy = wheel_point(a0, steer)
                solve_arm(b, p, s_, (hx - self.f * b.limb_w * 0.3, hy + bump + b.limb_w * 0.2), pole=-40.0)
        elif st == "phone":
            p["neck"] = 30
            p["lean"] = 10
            p["r_sh"], p["r_el"] = 36, 112
        elif st == "boss":
            # Grandpa's cool: cigar hand on the armrest (or up), slow nod, foot bob on the crossed leg
            rest = self.spec.get("rest")
            if rest:
                rx = float(rest[0]) + self.f * b.h * 0.012 * fbm(t * 0.3, sd + 1)
                ry = float(rest[1]) - b.limb_w * 0.55 + b.h * 0.006 * fbm(t * 0.35, sd + 2)
                solve_arm(b, p, "r", (rx, ry), pole=-60.0)
                p["_cig_angle"] = 8.0
            else:
                p["r_sh"] += 6 * fbm(t * 0.35, sd + 1)
                p["r_el"] += 8 * fbm(t * 0.3, sd + 2)
            p["neck"] += 3 * math.sin(t * 0.9 + sd)
        elif st == "laugh":
            k = max(0.0, math.sin(t * 2 * math.pi / 3.1 + sd)) ** 4
            p["lean"] = -4 - 14 * k + 6 * abs(math.sin(t * 18)) * k
            p["neck"] = -10 - 25 * k
            p["r_sh"], p["r_el"] = 40 + 10 * k, 100 - 20 * k
            p["l_sh"], p["l_el"] = 20 + 30 * k, 60 + 40 * k
        elif st in ("floor", "floor_phone"):
            # owner 2026-12-21 ("rendesen üljön"): a child sitting properly on the rug - back upright, knees up,
            # feet flat near the hips; listening he looks up at Grandpa, with the phone his head goes down to it
            p["rot"] = 0
            p["lean"] = (-3 if st == "floor" else 10) + 1.2 * br
            p["neck"] = (-10 + 3 * fbm(t * 0.3, sd + 4)) if st == "floor" else 30
        if st in ("idle", "write", "type", "slump", "phone", "boss", "floor", "floor_phone", "laugh", "drive"):
            self._legs(p, st, t, sd)

        if st == "floor":                       # arms round the knees, hands clasped on the shins
            J = fk(b, p)
            for s_ in ("l", "r"):
                kx, ky = J[s_ + "_knee"]
                solve_arm(b, p, s_, (kx + self.f * b.limb_w * 0.15, ky + b.h * (0.07 if s_ == "l" else 0.09)))
        elif st == "floor_phone":               # forearms on the knees, the phone held up in both hands
            J = fk(b, p)
            kx, ky = J["r_knee"]
            bob = b.h * 0.004 * math.sin(t * 1.3)
            solve_arm(b, p, "r", (kx + self.f * b.h * 0.035, ky - b.h * 0.015 + bob))
            solve_arm(b, p, "l", (kx + self.f * b.h * 0.005, ky + b.h * 0.005 + bob))
        return p

    def _legs(self, p, st, t, sd):
        """feet on the floor with IK (any chair height); Grandpa crosses his near leg over the far knee"""
        b = self.body
        g = self.gy(self.seat[0])
        f = self.f
        if st in ("floor", "floor_phone"):     # knees up, feet flat on the rug close to him
            up = (f * 0.55, -0.85)
            solve_leg(b, p, "l", (self.seat[0] + f * b.h * 0.17, g - b.ankle_h), 90.0, pole=up)
            solve_leg(b, p, "r", (self.seat[0] + f * b.h * 0.20, g - b.ankle_h), 90.0, pole=up)
            return
        reach = float(self.spec.get("feet", 0.24 if st != "boss" else 0.27))
        solve_leg(b, p, "l", (self.seat[0] + f * b.h * reach, g - b.ankle_h), 90.0)
        if st == "boss" and self.spec.get("cross", True):
            J = fk(b, p)
            kx, ky = J["l_knee"]
            bob = b.h * 0.012 * math.sin(t * 1.4 + sd)
            solve_leg(b, p, "r", (kx + f * b.h * 0.13, ky + b.h * 0.10 + bob), 100.0)
        else:
            solve_leg(b, p, "r", (self.seat[0] + f * b.h * (reach + 0.04), g - b.ankle_h), 90.0)


class Lie(Keyed):
    """lying on the back (on a couch / the floor). "at": [x, y] pelvis; style "phone" holds a phone over the face"""
    loops = True
    DUR = 1e6
    GROUND = False
    END = "back"

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        b = self.body
        at = spec.get("at") or [st.x, (st.y if st.y is not None else self.gy(st.x) - b.torso_w * 0.5)]
        self.at = (float(at[0]), float(at[1]))

    def end_state(self):
        return self.st.copy(x=self.at[0], y=self.at[1], f=self.f, posture="back")

    def pose(self, tl):
        b = self.body
        t = self.actor.t_global
        sd = self.actor.seed
        p = dict(LIE_BACK)
        p.update(x=self.at[0], y=self.at[1], f=self.f)
        p["neck"] = -30 + 2 * fbm(t * 0.3, sd)
        if self.spec.get("style", "phone") == "phone":
            J = fk(b, p)
            hx, hy = J["head"]
            tgt = (hx + self.f * b.h * 0.10, hy - b.h * 0.24 + b.h * 0.006 * math.sin(t * 1.1 + sd))
            solve_arm(b, p, "r", tgt)
            p["r_el"] += 2 * math.sin(t * 8 + sd) * (noise(t * 0.7, sd) > 0)
        return p


class Crouch(Keyed):
    """bend down to put something on the ground / pick it up at spec['at'] = [x, y], then stand"""
    DUR = 1.1

    def build(self, spec):
        return _K((0, STAND, 0, 0), (0.45, CROUCH, 0.03, 0, "inout"), (0.62, CROUCH, 0.03, 0), (1.0, STAND, 0.02, 0, "inout"))

    def adjust(self, p, tl, u):
        at = self.spec.get("at")
        if at and 0.25 < u < 0.85:
            w = smoothstep(0.25, 0.45, u) * (1 - smoothstep(0.62, 0.85, u))
            b = self.body
            q = dict(p)
            q = ground_pose(b, q, self.gy(p["x"]))
            for s, off in (("l", -0.02), ("r", 0.02)):
                qq = dict(q)
                solve_arm(b, qq, s, (float(at[0]) + self.f * off * b.h, float(at[1])))
                p[s + "_sh"] = lerp(p[s + "_sh"], qq[s + "_sh"], w)
                p[s + "_el"] = lerp(p[s + "_el"], qq[s + "_el"], w)
        return p

    def make_events(self):
        return [(self.dur * 0.5, "place", {})]


class Cheer(Keyed):
    DUR = 1.2

    def build(self, spec):
        return _K((0, STAND, 0, 0), (0.2, P(lean=10, neck=10, l_hip=20, r_hip=30, l_knee=40, r_knee=50, l_sh=-20, r_sh=-20), 0, 0, "out"),
                  (0.45, CHEER, 0, -0.10, "back_out"), (0.75, CHEER, 0, 0), (1.0, dict(CHEER, l_sh=150, r_sh=140), 0, 0))


class Dance(Idle):
    """a happy little dance on the spot: knees and hips on the beat, arms swinging up in turn, a twirl every 4 beats.
    "beat" s (0.42), "twirl": false = no turning round"""

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        self.beat = max(0.2, float(spec.get("beat", 0.42)))

    def pose(self, tl):
        b, k = self.body, tl / self.beat
        s = math.sin(math.pi * k)
        hop = abs(s)
        up, w = 0.5 + 0.5 * s, smoothstep(0.0, 0.3, tl)
        p = mix(STAND, P(lean=5 * s, neck=-10 - 6 * s, l_hip=-10 + 24 * up, r_hip=14 - 24 * up, l_knee=8 + 44 * up,
                         r_knee=8 + 44 * (1 - up), l_sh=lerp(60, 165, up), r_sh=lerp(165, 60, up), l_el=34, r_el=34), w)
        f = self.f
        if self.spec.get("twirl", True):
            q = k % 4.0
            if q > 3.0:                               # the 4th beat: once round, arms up
                u = q - 3.0
                a = u * 2.0
                p["_sx"] = _turn_squash(a % 1.0)
                f = -self.f if 0.5 <= a < 1.5 else self.f
                p = dict(mix(p, dict(p, l_sh=165.0, r_sh=165.0), math.sin(math.pi * u)), _sx=p["_sx"])
        p.update(x=self.x0, y=b.stand_y(self.gy(self.x0)), f=f)
        p = ground_pose(b, p, self.gy(self.x0))
        p["y"] -= b.h * 0.045 * hop * w
        return p


class Point(Keyed):
    """point at spec['at'] (world point) with the near arm, a small jab, then hold"""
    DUR = 1.2

    def build(self, spec):
        return _K((0, STAND, 0, 0), (0.25, dict(POINT, r_sh=60, r_el=40), 0, 0, "out"), (0.4, POINT, 0, 0, "back_out"), (1.0, POINT, 0, 0))

    def adjust(self, p, tl, u):
        at = self.spec.get("at")
        if at and u > 0.25:
            q = dict(p)
            solve_arm(self.body, q, "r", (float(at[0]), float(at[1])))
            w = smoothstep(0.25, 0.4, u)
            p["r_sh"] = lerp(p["r_sh"], q["r_sh"], w); p["r_el"] = lerp(p["r_el"], q["r_el"], w)
        return p


class Reach(Keyed):
    """lean down and offer a hand to spec['at'] (help someone up); holds"""
    DUR = 1.0
    loops = True

    def build(self, spec):
        bend = P(lean=42, neck=24, l_hip=28, r_hip=40, l_knee=38, r_knee=46, l_sh=30, r_sh=80, l_el=30, r_el=10)
        return _K((0, STAND, 0, 0), (1.0, bend, 0.02, 0, "inout"))

    def pose(self, tl):
        p = Keyed.pose(self, min(tl, self.dur))
        at = self.spec.get("at")
        if at:
            q = dict(p)
            ax, ay = float(at[0]), float(at[1])
            pull = smoothstep(self.dur, self.dur + float(self.spec.get("pull_after", 0.6)) + 0.9, tl)
            ay -= pull * float(self.spec.get("pull", 0.0)) * self.body.h
            solve_arm(self.body, q, "r", (ax, ay))
            w = smoothstep(0.2, 0.9, tl / self.dur)
            p["r_sh"] = lerp(p["r_sh"], q["r_sh"], w); p["r_el"] = lerp(p["r_el"], q["r_el"], w)
            if pull > 0:
                p["lean"] -= 26 * pull; p["neck"] -= 10 * pull
                p = ground_pose(self.body, p, self.gy(p["x"]))
                q = dict(p); solve_arm(self.body, q, "r", (ax, ay))
                p["r_sh"], p["r_el"] = q["r_sh"], q["r_el"]
        return p


class Climb_up(Keyed):
    """pulled up over a ledge: from hanging (hands on the ledge at spec['ledge']) to standing on top"""
    DUR = 1.4
    GROUND = False

    def build(self, spec):
        hang = P(lean=-4, neck=-20, l_sh=170, r_sh=165, l_el=10, r_el=20, l_hip=10, r_hip=30, l_knee=20, r_knee=50)
        knee = P(rot=30, lean=20, neck=0, l_sh=70, r_sh=60, l_el=20, r_el=30, l_hip=110, r_hip=10, l_knee=130, r_knee=40)
        return _K((0, hang, 0, 0), (0.5, knee, 0.12, -0.42, "inout"), (1.0, STAND, 0.22, -0.50, "out"))


# Grandpa the boss -------------------------------------------------------------------------------
class Puff(Sit):
    """Grandpa takes a slow pull on the cigar: hand to mouth, ember flares, hand down, smoke out"""
    loops = False

    def __init__(self, actor, st, spec):
        spec = dict(spec, style="boss")
        super().__init__(actor, st, spec)
        self.dur = float(spec.get("dur", 2.4))
        self.events.append((self.dur * 0.62, "exhale", {}))
        self.events.append((self.dur * 0.25, "puff", {}))

    def pose(self, tl):
        p = Sit.pose(self, tl)
        b = self.body
        u = clamp(tl / self.dur)
        w = smoothstep(0.05, 0.28, u) * (1 - smoothstep(0.48, 0.66, u))
        if w > 0:
            J = fk(b, p)
            mx, my = rig.mouth(b, J, self.f)
            q = dict(p)
            solve_arm(b, q, "r", (mx - self.f * b.h * 0.045, my + b.h * 0.02), pole=20.0)
            p["r_sh"] = lerp(p["r_sh"], q["r_sh"], ease("sine_inout", w))
            p["r_el"] = lerp(p["r_el"], q["r_el"], ease("sine_inout", w))
            p["neck"] += -6 * w
        p["_ember"] = 0.55 + 0.45 * smoothstep(0.22, 0.32, u) * (1 - smoothstep(0.45, 0.75, u))
        p["_cig_angle"] = lerp(p.get("_cig_angle", -25), -8, w)
        return p


class Gesture(Sit):
    """boss gestures while talking: kind = point (at the viewer/kid), wave_off (forget about it), lean_in
    (listen to me), count (taps the armrest), open (palm up, "that's life")"""
    loops = False

    def __init__(self, actor, st, spec):
        spec = dict(spec, style="boss")
        super().__init__(actor, st, spec)
        self.kind = spec.get("kind", "point")
        self.dur = float(spec.get("dur", 1.6))

    def pose(self, tl):
        p = Sit.pose(self, tl)
        b = self.body
        u = clamp(tl / self.dur)
        k = self.kind
        inn = ease("back_out", smoothstep(0.0, 0.3, u))
        out = 1 - smoothstep(0.78, 1.0, u)
        w = inn * out
        if k == "point":
            at = self.spec.get("at")
            q = dict(p)
            if at:
                solve_arm(b, q, "r", (float(at[0]), float(at[1])))
            else:
                q["r_sh"], q["r_el"] = 78, 16
            jab = 0.06 * math.sin(clamp((u - 0.35) / 0.3) * math.pi) if 0.35 < u < 0.65 else 0
            p["r_sh"] = lerp(p["r_sh"], q["r_sh"] + jab * 60, w)
            p["r_el"] = lerp(p["r_el"], q["r_el"], w)
            p["rot"] += 8 * w
            p["neck"] += 4 * w
        elif k == "wave_off":
            sw = math.sin(clamp((u - 0.2) / 0.5) * math.pi)
            p["r_sh"] = lerp(p["r_sh"], 60 + 30 * sw, w)
            p["r_el"] = lerp(p["r_el"], 40 - 30 * sw, w)
            p["neck"] -= 8 * w * sw
        elif k == "lean_in":
            p["rot"] = lerp(p["rot"], 8, w)
            p["lean"] = lerp(p["lean"], 12, w)
            p["r_sh"] = lerp(p["r_sh"], 52, w)
            p["r_el"] = lerp(p["r_el"], 70, w)
            p["neck"] = lerp(p["neck"], 0, w)
        elif k == "open":
            p["r_sh"] = lerp(p["r_sh"], 48, w)
            p["r_el"] = lerp(p["r_el"], 60, w)
            p["l_sh"] = lerp(p["l_sh"], 40, w)
            p["l_el"] = lerp(p["l_el"], 50, w)
            p["neck"] = lerp(p["neck"], -4, w)
        elif k == "count":
            tap = abs(math.sin(clamp(u) * math.pi * 4))
            p["l_el"] += -12 * tap * w
        return p


class StandGesture(Idle):
    """the same boss gestures standing up (street, bar, office): point, wave_off, lean_in, open, count.
    The cane hand stays down on the cane; the near hand (cigar) talks."""
    loops = False

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        self.kind = spec.get("kind", "point")
        self.dur = float(spec.get("dur", 1.6))

    def pose(self, tl):
        p = Idle.pose(self, tl)
        b = self.body
        u = clamp(tl / self.dur)
        k = self.kind
        inn = ease("back_out", smoothstep(0.0, 0.3, u))
        out = 1 - smoothstep(0.78, 1.0, u)
        w = inn * out
        if k == "point":
            at = self.spec.get("at")
            q = dict(p)
            if at:
                solve_arm(b, q, "r", (float(at[0]), float(at[1])), pole=90)
            else:
                q["r_sh"], q["r_el"] = 82, 10
            jab = 0.06 * math.sin(clamp((u - 0.35) / 0.3) * math.pi) if 0.35 < u < 0.65 else 0
            p["r_sh"] = lerp(p["r_sh"], q["r_sh"] + jab * 60, w)
            p["r_el"] = lerp(p["r_el"], q["r_el"], w)
            p["lean"] += 3 * w
            p["neck"] += 4 * w
        elif k == "wave_off":
            sw = math.sin(clamp((u - 0.2) / 0.5) * math.pi)
            p["r_sh"] = lerp(p["r_sh"], 55 + 35 * sw, w)
            p["r_el"] = lerp(p["r_el"], 70 - 40 * sw, w)
            p["neck"] -= 8 * w * sw
        elif k == "lean_in":
            p["lean"] = lerp(p["lean"], 10, w)
            p["r_sh"] = lerp(p["r_sh"], 40, w)
            p["r_el"] = lerp(p["r_el"], 80, w)
        elif k == "open":
            p["r_sh"] = lerp(p["r_sh"], 45, w)
            p["r_el"] = lerp(p["r_el"], 70, w)
            p["neck"] = lerp(p["neck"], -5, w)
        elif k == "count":
            tap = abs(math.sin(clamp(u) * math.pi * 4))
            p["r_sh"] = lerp(p["r_sh"], 35, w)
            p["r_el"] = lerp(p["r_el"], 75 + 10 * tap, w)
        return ground_pose(b, p, self.gy(self.x0))


class StandPuff(Idle):
    """a slow pull on the cigar standing up (street, bar): hand to mouth, ember flares, smoke out"""
    loops = False

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        self.dur = float(spec.get("dur", 2.4))
        self.events.append((self.dur * 0.62, "exhale", {}))
        self.events.append((self.dur * 0.25, "puff", {}))

    def pose(self, tl):
        p = Idle.pose(self, tl)
        b = self.body
        u = clamp(tl / self.dur)
        w = smoothstep(0.05, 0.28, u) * (1 - smoothstep(0.48, 0.66, u))
        if w > 0:
            J = fk(b, p)
            mx, my = rig.mouth(b, J, self.f)
            q = dict(p)
            solve_arm(b, q, "r", (mx - self.f * b.h * 0.045, my + b.h * 0.02), pole=20.0)
            p["r_sh"] = lerp(p["r_sh"], q["r_sh"], ease("sine_inout", w))
            p["r_el"] = lerp(p["r_el"], q["r_el"], ease("sine_inout", w))
            p["neck"] += -6 * w
        p["_ember"] = 0.55 + 0.45 * smoothstep(0.22, 0.32, u) * (1 - smoothstep(0.45, 0.75, u))
        p["_cig_angle"] = lerp(p.get("_cig_angle", -25), -8, w)
        return p


# Grandpa's cough (owner 2026-12-15: "köhögjön is néha a papa, hogy még életű legyen") -----------------------
def _jerk(x):
    """one cough through the body: a fast pull forward (0.04 s), a slower settle"""
    if x <= 0.0 or x >= 0.7:
        return 0.0
    return smoothstep(0.0, 0.04, x) * math.exp(-max(0.0, x - 0.04) / 0.15)


class _CoughMix:
    """shared by the seated and the standing cough: the sound's pattern (anim.audio.COUGHS) drives the body.
    A quick breath in (chin up), each cough pulls the body forward and the head down, the near hand (the cigar
    hand) comes up as a fist in front of the mouth with the cigar turned away, the face screws up, the mouth
    opens on every cough; small puffs of smoke come out when he holds a cigar (film.Shot._smoke)."""

    def _cough_init(self, spec):
        from . import audio
        v = spec.get("variant")
        if v is None:
            v = int(self.actor.seed * 5.3) % len(audio.COUGHS)
        self.variant = int(v) % len(audio.COUGHS)
        self.pat = audio.cough_pattern(self.variant)
        self.dur = float(self.pat["len"]) + 0.35
        self.events.append((0.0, "cough", {"variant": self.variant}))
        for (tb, a) in self.pat["bursts"]:
            self.events.append((tb, "cough_burst", {"amp": a}))

    def _cough_pose(self, p, tl, k_lean=10.0, k_neck=16.0):
        b = self.body
        pat = self.pat
        last = pat["bursts"][-1][0]
        t_end = (pat["clear"] + 0.35) if pat.get("clear") is not None else last + 0.45
        w = smoothstep(0.02, 0.24, tl) * (1.0 - smoothstep(t_end, t_end + 0.32, tl))
        g0 = pat["bursts"][0][0] - pat["gasp"]
        gasp = smoothstep(g0, g0 + pat["gasp"], tl) * (1.0 - smoothstep(pat["bursts"][0][0], pat["bursts"][0][0] + 0.06, tl))
        j = 0.0
        for (tb, a) in pat["bursts"]:
            j += a * _jerk(tl - tb)
        if pat.get("clear") is not None:
            j += 0.35 * _jerk(tl - pat["clear"]) + 0.3 * _jerk(tl - pat["clear"] - 0.19)
        p["neck"] = p.get("neck", 0.0) - 7.0 * gasp + k_neck * j + 5.0 * w
        p["lean"] = p.get("lean", 0.0) - 3.0 * gasp + k_lean * j + 3.0 * w
        if w > 0.0:
            J = fk(b, p)
            mx, my = rig.mouth(b, J, self.f)
            q = dict(p)
            solve_arm(b, q, "r", (mx + self.f * b.h * 0.004, my + b.h * 0.03), pole=20.0)
            e = ease("sine_inout", w)
            p["r_sh"] = lerp(p["r_sh"], q["r_sh"], e)
            p["r_el"] = lerp(p["r_el"], q["r_el"], e)
            p["_cig_angle"] = lerp(p.get("_cig_angle", -25.0), 38.0, e)
            p["_ember"] = lerp(p.get("_ember", 0.6), 0.3, e)   # the cigar held away: its ember dims
        p["_cough"] = clamp(0.25 * w + 0.85 * j)          # mouth open on every cough
        p["_cough_w"] = w                                  # the face screws up
        return p


class Cough(_CoughMix, Sit):
    """a seated cough (Grandpa in his chair)"""
    loops = False

    def __init__(self, actor, st, spec):
        spec = dict(spec, style=spec.get("style") or st.extra.get("sit_style", "boss"))
        super().__init__(actor, st, spec)
        self._cough_init(spec)

    def pose(self, tl):
        return self._cough_pose(Sit.pose(self, tl), tl)


class StandCough(_CoughMix, Idle):
    """a standing cough (street, bar, office): the cane hand stays on the cane"""
    loops = False

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        self._cough_init(spec)

    def pose(self, tl):
        p = self._cough_pose(Idle.pose(self, tl), tl, k_lean=7.0, k_neck=13.0)
        return ground_pose(self.body, p, self.gy(self.x0))


def _cough(actor, st, spec):
    if st.posture == "sit":
        return Cough(actor, st, spec)
    return StandCough(actor, st, spec)


# the way into the story (owner 2026-12-21 09:24 Budapest: "ahogy kifújja a füstöt fel néz és ott jelenik meg a
# füstfelhőben a történet és onnan van vágás a történetre") --------------------------------------------------------
class _BlowMix:
    """a quick pull on the cigar, the head tips back, the eyes go up and he blows the smoke UP (blow_up), or the
    way back: still looking up at the cloud, the eyes come down to the kid (look_back). The film puts the act at
    the cut (anim.film) and anim.smoke draws the stream, the cloud and the story in it on the same clock
    (smoke.blow_phases / back_phases; "k" stretches it to the transition's length). The pose keys _look_up,
    _blow, _draw, _flare, _glow also drive the front-on Grandpa of the office (anim.boss)."""
    BACK = False

    def _blow_init(self, spec):
        from . import smoke
        self.k = max(0.3, float(spec.get("k", 1.0)))
        self.draw = bool(spec.get("draw", True))
        base = smoke.BACK_DUR * 0.75 if self.BACK else smoke.BLOW_DUR + 0.45
        self.dur = float(spec.get("dur", base * self.k))

    def _blow_pose(self, p, tl, k_neck=22.0, k_lean=4.0):
        from . import smoke
        x = tl / self.k
        ph = smoke.back_phases(x) if self.BACK else smoke.blow_phases(x)
        b = self.body
        w = ph["draw"] if self.draw else 0.0
        if w > 0.0:
            J = fk(b, p)
            mx, my = rig.mouth(b, J, self.f)
            q = dict(p)
            solve_arm(b, q, "r", (mx - self.f * b.h * 0.045, my + b.h * 0.02), pole=20.0)
            e = ease("sine_inout", w)
            p["r_sh"] = lerp(p["r_sh"], q["r_sh"], e)
            p["r_el"] = lerp(p["r_el"], q["r_el"], e)
            p["_cig_angle"] = lerp(p.get("_cig_angle", -25.0), -8.0, w)
        lk = ph["look"]
        p["neck"] = p.get("neck", 0.0) - k_neck * lk - 4.0 * w
        p["lean"] = p.get("lean", 0.0) - k_lean * lk
        p["_look_up"] = lk
        p["_blow"] = ph["blow"]
        p["_draw"] = w
        p["_flare"] = ph["flare"] if self.draw else 0.0
        p["_glow"] = ph["reveal"] * (1.0 if self.BACK else smoothstep(0.0, 0.3, ph["cloud"]))
        p["_ember"] = 0.55 + 0.45 * p["_flare"]
        return p


class BlowUp(_BlowMix, Sit):
    """seated (Grandpa in his chair): the way into the story"""
    loops = False

    def __init__(self, actor, st, spec):
        spec = dict(spec, style=spec.get("style") or st.extra.get("sit_style", "boss"))
        super().__init__(actor, st, spec)
        self._blow_init(spec)

    def pose(self, tl):
        return self._blow_pose(Sit.pose(self, tl), tl)


class LookBack(BlowUp):
    """seated: the way back from the story"""
    BACK = True


class StandBlowUp(_BlowMix, Idle):
    """standing (street, bar): the way into the story"""
    loops = False

    def __init__(self, actor, st, spec):
        super().__init__(actor, st, spec)
        self._blow_init(spec)

    def pose(self, tl):
        p = self._blow_pose(Idle.pose(self, tl), tl, k_neck=18.0, k_lean=2.0)
        return ground_pose(self.body, p, self.gy(self.x0))


class StandLookBack(StandBlowUp):
    BACK = True


def _blow_up(actor, st, spec):
    if st.posture == "sit":
        return BlowUp(actor, st, spec)
    return StandBlowUp(actor, st, spec)


def _look_back(actor, st, spec):
    if st.posture == "sit":
        return LookBack(actor, st, spec)
    return StandLookBack(actor, st, spec)


def _puff(actor, st, spec):
    if st.posture == "sit":
        return Puff(actor, st, spec)
    return StandPuff(actor, st, spec)


def _gesture(actor, st, spec):
    """boss gestures: seated in the chair, or standing"""
    if st.posture == "sit":
        return Gesture(actor, st, spec)
    return StandGesture(actor, st, spec)


# ------------------------------------------------------------------ ball play (owner 2026-12-21: "a labdázás,
# minden rendesen legyen leanimálva"). The ball is a real object: it falls with gravity, squashes when it hits the
# floor, bounces lower each time, rolls to a stop and spins with its speed. The actor draws it (anim.acts.draw_ball).
def _ball_r(b):
    return 17.0 * b.h / 320.0


def draw_ball(ctx, glow, b, p):
    bl = p.get("_ball")
    if not bl:
        return
    x, y, r, spin, sq = bl
    g = p.get("_ball_g")
    if g is not None:                              # contact shadow, smaller and fainter as the ball rises
        hgt = max(0.0, g - (y + r))
        k = 1.0 / (1.0 + hgt / (4 * r))
        ctx.save(); ctx.translate(x, g); ctx.scale(1.0, 0.28)
        ctx.arc(0, 0, r * (0.6 + 0.6 * k), 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgba(0, 0, 0, 0.35 * k); ctx.fill()
    ctx.save(); ctx.translate(x, y + r * (1 - sq)); ctx.scale(1.0 / max(0.6, sq) ** 0.5, sq)
    ctx.arc(0, 0, r + 2, 0, 2 * math.pi); ctx.set_source_rgb(0.10, 0.06, 0.05); ctx.fill()
    ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.set_source_rgb(0.86, 0.18, 0.14); ctx.fill()
    ctx.save(); ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.clip(); ctx.rotate(spin)
    ctx.rectangle(-r * 1.2, -r * 0.24, 2.4 * r, r * 0.48); ctx.set_source_rgb(0.97, 0.94, 0.88); ctx.fill()
    ctx.restore()
    ctx.arc(-r * 0.35, -r * 0.4, r * 0.22, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, 0.55); ctx.fill()
    ctx.restore()


def _bounces(x0, x1, g, r, h0, t):
    """a ball leaving (x0, ground) with a first hop of height h0 towards x1: hops getting lower (0.45 of the height
    each time), then rolling the rest of the way. Returns (x, y_top, squash, spin, contacts so far)."""
    G = 2600.0                                         # px/s^2 (a kid-sized world)
    hops, tt, hh = [], 0.0, h0
    while hh > r * 0.4 and len(hops) < 6:
        T = 2 * math.sqrt(2 * hh / G)
        hops.append((tt, T, hh)); tt += T; hh *= 0.45
    roll = 0.45
    total = tt + roll
    dist = x1 - x0
    # horizontal: steady during the hops, slowing to a stop while rolling
    xs_h = dist * 0.85
    if t >= total:
        return x1, g - 2 * r, 1.0, dist / r, len(hops)
    if t < tt:
        x = x0 + xs_h * t / max(1e-6, tt)
        y = g
        n = 0
        for (a, T, hh) in hops:
            if a <= t < a + T:
                u = (t - a) / T
                y = g - 4 * hh * u * (1 - u)
                break
            n += 1
        dy = g - y
        sq = 1.0 - 0.22 * max(0.0, 1 - dy / (0.35 * r)) if dy < 0.35 * r else 1.0
        return x, y - 2 * r, sq, (x - x0) / r, n
    u = (t - tt) / roll
    x = x0 + xs_h + (dist - xs_h) * (1 - (1 - u) ** 2)
    return x, g - 2 * r, 1.0, (x - x0) / r, len(hops)


class Ball(Idle):
    """ball play: "style" dribble (bounce it on the floor, open ended) | toss (throw it up and catch, open ended) |
    kick (a run-up step and a kick: the ball flies to "to" x, bounces, rolls, stays there) | throw (overhand to
    "to": x or [x, y]; with "caught": true it vanishes there, else it bounces and rolls) | catch (arms out, the ball
    arrives in the hands at the start of the action, pulled in to the chest, held)."""
    loops = True
    DUR = 1e6

    def __init__(self, actor, st, spec):
        spec = dict(spec)
        self.style = spec.get("style") or {"kick": "kick", "throw": "throw", "catch": "catch",
                                            "dribble": "dribble", "toss": "toss"}.get(spec.get("do"), "dribble")
        super().__init__(actor, st, spec)
        b = self.body
        self.r = _ball_r(b)
        self.move = float(spec.get("move", {"kick": 0.9, "throw": 0.85, "catch": 0.9 if spec.get("mime") else 0.5}.get(self.style, 0.0)))
        to = spec.get("to")
        if isinstance(to, (list, tuple)):
            self.tx, self.ty = float(to[0]), float(to[1])
        else:
            self.tx = float(to) if to is not None else self.x0 + self.f * b.h * (2.2 if self.style == "kick" else 1.6)
            self.ty = None
        if self.style in ("kick", "throw") and "f" not in spec:
            self.f = 1 if self.tx >= self.x0 else -1
        self.period = float(spec.get("period", 0.56 if self.style == "dribble" else 1.15))
        if self.style == "dribble":
            k = 0
            while k * self.period < 60:
                self.events.append((k * self.period + self.period * 0.5, "bounce", {}))
                k += 1
        elif self.style == "kick":
            self.events.append((self.move * 0.5, "impact", {}))
        elif self.style == "throw":
            self.events.append((self.move * 0.52, "whoosh_s", {}))

    def end_state(self):
        return self.st.copy(f=self.f)

    def _hand_ball(self, p, side="r"):
        J = fk(self.body, p)
        hx, hy = J[side + "_hand"]
        return hx + self.f * self.r * 0.5, hy - self.r * 0.9

    def pose(self, tl):
        b = self.body
        st = self.style
        p = Idle.pose(self, tl)
        g = self.gy(self.x0)
        r = self.r
        f = self.f
        t = self.actor.t_global
        if st == "dribble":
            ph = (tl / self.period) % 1.0
            bx = self.x0 + f * b.h * 0.2
            top = g - b.leg * 0.95                         # where the hand meets the ball (hip height)
            if ph < 0.5:                                   # pushed down: speeding up
                w = ph / 0.5
                yb = top + (g - 2 * r - top) * (w ** 1.6)
            else:                                          # back up: slowing down into the palm
                w = (ph - 0.5) / 0.5
                yb = (g - 2 * r) - ((g - 2 * r) - top) * (1 - (1 - w) ** 1.6)
            sq = 1.0 - 0.25 * max(0.0, 1 - abs(ph - 0.5) / 0.05)
            # the body works with it: knees soft, a dip on the push, the hand follows the ball near the top
            dip = math.sin(2 * math.pi * ph) * 0.5 + 0.5
            p["lean"] += 12
            p["neck"] += 8
            p["y"] += b.h * 0.025 * (1 - dip) + b.h * 0.02
            p = ground_pose(b, p, g)
            near = 1.0 - smoothstep(0.12, 0.3, min(ph, 1 - ph))
            hy = lerp(top - r * 0.2 + b.h * 0.05 * math.sin(math.pi * ph), yb - r * 0.1, near)
            solve_arm(b, p, "r", (bx - f * r * 0.3, hy))
            p["l_sh"], p["l_el"] = 24 + 4 * math.sin(t * 2), 40
            p["_ball"] = (bx, yb, r, f * ph * 6.0, sq)
            p["_ball_g"] = g
            return p
        if st == "toss":
            ph = (tl / self.period) % 1.0
            J = fk(b, p)
            cx, cy = J["shoulder"][0] + f * b.h * 0.12, J["shoulder"][1] + b.h * 0.12
            H = b.h * 0.55
            if ph < 0.18:                                  # a little dip and the push up
                w = ph / 0.18
                hy = cy + b.h * 0.05 * math.sin(math.pi * w)
                yb = hy - r
            elif ph < 0.9:
                w = (ph - 0.18) / 0.72
                yb = cy - r - 4 * H * w * (1 - w)
                hy = cy + (b.h * 0.04 if w > 0.75 else -b.h * 0.03 * math.sin(math.pi * w))
                if w > 0.8:
                    hy = yb + r
            else:
                w = (ph - 0.9) / 0.1
                hy = cy + b.h * 0.05 * math.sin(math.pi * (1 - w))
                yb = hy - r
            p["neck"] += -30 * smoothstep(0.2, 0.5, ph) * (1 - smoothstep(0.75, 0.95, ph))
            solve_arm(b, p, "r", (cx, hy))
            solve_arm(b, p, "l", (cx - f * r * 1.4, hy + 4))
            p["_ball"] = (cx, yb, r, ph * 4, 1.0)
            p["_ball_g"] = g
            return p
        M = self.move
        u = clamp(tl / M)
        if st == "kick":
            # wind-up (kicking leg swings back), the plant, the strike, the follow-through, back to standing
            w1 = smoothstep(0.0, 0.42, u) * (1 - smoothstep(0.42, 0.52, u))
            w2 = smoothstep(0.42, 0.55, u) * (1 - smoothstep(0.7, 1.0, u))
            p["r_hip"] = -32 * w1 + 78 * w2
            p["r_knee"] = 80 * w1 + 8 * w2 + 20 * (1 - w1 - w2) * 0
            p["l_knee"] = 14 * (w1 + w2)
            p["lean"] += 8 * w1 - 14 * w2
            p["l_sh"] = 40 * w2 - 30 * w1 + 10
            p["r_sh"] = -35 * w2 + 30 * w1 + 10
            p["l_el"], p["r_el"] = 30, 30
            p["x"] += f * b.h * 0.12 * smoothstep(0.0, 0.45, u)
            p = ground_pose(b, p, g, feet=("l",))
            bx0 = self.x0 + f * b.h * 0.32
            ts = M * 0.5
            if tl < ts:
                bx, yb, sq, spin = bx0, g - 2 * r, 1.0, 0.0
            else:
                bx, yb, sq, spin, _ = _bounces(bx0, self.tx, g, r, b.h * 0.45, tl - ts)
            p["_ball"] = (bx, yb, r, spin, sq)
            p["_ball_g"] = self.gy(bx)
            if tl >= ts:
                p["neck"] -= 10 * (1 - smoothstep(0.0, 1.5, tl - ts))
            return p
        if st == "throw":
            # ball at the chest, the arm cocks back over the shoulder, the whip forward, release, follow-through
            k1 = smoothstep(0.0, 0.4, u)
            k2 = smoothstep(0.4, 0.55, u)
            k3 = smoothstep(0.55, 1.0, u)
            p["r_sh"] = lerp(lerp(lerp(40, 205, k1), 120, k2), 25, k3)
            p["r_el"] = lerp(lerp(lerp(90, 100, k1), 15, k2), 20, k3)
            p["l_sh"] = lerp(lerp(lerp(20, 95, k1), 60, k2), 15, k3)
            p["lean"] += -8 * k1 * (1 - k2) + 14 * k2 * (1 - k3 * 0.7)
            p["r_hip"] = lerp(0, -16, k1) * (1 - k2) + 10 * k2 * (1 - k3)
            p["x"] += f * b.h * 0.06 * k2
            p = ground_pose(b, p, g)
            rel = M * 0.52
            if tl < rel:
                bx, yb = self._hand_ball(p)
                p["_ball"] = (bx, yb, r, 0.0, 1.0)
                p["_ball_g"] = self.gy(bx)
                return p
            q = dict(p)
            q["r_sh"], q["r_el"] = 150, 30
            x0b, y0b = self._hand_ball(q)
            ty = self.ty if self.ty is not None else g - b.h * 0.55
            dist = abs(self.tx - x0b)
            T = float(self.spec.get("flight", clamp(dist / 1100.0, 0.45, 1.1)))
            tf = tl - rel
            if tf <= T:
                w = tf / T
                arc = max(80.0, dist * 0.22)
                bx = lerp(x0b, self.tx, w)
                yb = lerp(y0b, ty - r, w) - 4 * arc * w * (1 - w)
                p["_ball"] = (bx, yb, r, f * tf * 9, 1.0)
                p["_ball_g"] = self.gy(bx)
            elif not self.spec.get("caught"):
                gx = self.gy(self.tx)
                h0 = max(r, (gx - ty) * 0.35)
                bx, yb, sq, spin, _ = _bounces(self.tx, self.tx + f * b.h * 0.8, gx, r, h0, tf - T)
                # the drop from the target height to the floor first
                drop = math.sqrt(2 * max(1.0, gx - ty) / 2600.0)
                if tf - T < drop:
                    w = (tf - T) / drop
                    bx, yb, sq = self.tx + f * 40 * w, (ty - r) + (gx - ty) * w * w - r * w, 1.0
                else:
                    bx, yb, sq, spin, _ = _bounces(self.tx, self.tx + f * b.h * 0.8, gx, r, h0, tf - T - drop)
                p["_ball"] = (bx, yb, r, spin, sq)
                p["_ball_g"] = gx
            return p
        if st == "catch" and self.spec.get("mime"):
            # an empty-handed catch: both hands go up to meet a ball that is not there, close on it at 45% of "move",
            # give with it and hug it to the chest; no ball is drawn
            k1 = smoothstep(0.0, 0.40, u)
            k2 = smoothstep(0.45, 0.80, u)
            hit = smoothstep(0.42, 0.52, u) * (1 - smoothstep(0.55, 0.95, u))
            p["neck"] += -20 * k1 * (1 - k2)
            p["lean"] += -7 * k1 * (1 - k2) - 5 * hit
            for s_ in ("l", "r"):
                p[s_ + "_hip"] += 14 * hit
                p[s_ + "_knee"] += 26 * hit
            p = ground_pose(b, p, g)
            sx, sy = fk(b, p)["shoulder"]
            hx = sx + f * b.h * lerp(lerp(0.12, 0.34, k1), 0.17, k2)
            hy = sy + b.h * lerp(lerp(0.20, -0.09, k1), 0.15, k2)
            gap = r * lerp(1.5, 0.75, smoothstep(0.38, 0.46, u))      # the hands close round the thing
            q = dict(p)
            solve_arm(b, q, "r", (hx, hy + gap))
            solve_arm(b, q, "l", (hx + f * r * 0.3, hy - gap))
            w = smoothstep(0.0, 0.2, u)
            for ch in ("r_sh", "r_el", "l_sh", "l_el"):
                p[ch] = lerp(p[ch], q[ch], w)
            return p
        if st == "catch":
            # the ball arrives at u = 0 in the outstretched hands, the arms give with it and pull it to the chest
            k = smoothstep(0.0, 1.0, u)
            p["lean"] += -6 * math.sin(math.pi * min(1.0, u * 1.5))
            p["y"] += b.h * 0.02 * math.sin(math.pi * min(1.0, u * 1.5))
            p = ground_pose(b, p, g)
            J = fk(b, p)
            sx, sy = J["shoulder"]
            hx = sx + f * lerp(b.h * 0.33, b.h * 0.16, k)
            hy = sy + lerp(b.h * 0.02, b.h * 0.14, k)
            solve_arm(b, p, "r", (hx + f * r * 0.6, hy + r * 0.2))
            solve_arm(b, p, "l", (hx - f * r * 0.6, hy + r * 0.3))
            p["_ball"] = (hx, hy - r * 0.6, r, 0.0, 1.0)
            p["_ball_g"] = g
            return p
        return p


ACTIONS = {
    "ball": Ball, "dribble": Ball, "kick": Ball, "throw": Ball, "catch": Ball, "toss": Ball,
    "walk": Walk, "brisk": Walk, "trudge": Walk, "sneak": Walk, "run": Walk, "old": Walk, "stairs": Stairs,
    "climb": Climb, "idle": Idle, "pose": Pose, "turn": Turn, "fall": Fall, "slip": Slip, "getup": GetUp,
    "sit_down": SitDown, "sit": Sit, "stand_up": StandUp, "lie": Lie, "crouch": Crouch, "place": Crouch,
    "cheer": Cheer, "dance": Dance, "point": Point, "reach": Reach, "climb_up": Climb_up, "puff": _puff, "gesture": _gesture,
    "drop": Drop, "cough": _cough, "blow_up": _blow_up, "look_back": _look_back,
}


COUGH_FACE = dict(brow=-0.7, tilt=0.6, smile=-0.55, open=0.0, eye=0.12, teeth=0.0, asym=0.0)


class Actor:
    """one character with its whole timeline in a shot"""

    def __init__(self, spec, ground, seed=0):
        self.spec = spec
        self.id = spec.get("id", "a")
        self.body = Body(float(spec.get("h", 300)), spec.get("kind", "adult"))
        lk = spec.get("look", "hero")
        self.look = LOOKS[lk].copy() if isinstance(lk, str) else rig.Look(**lk)
        for k, v in (spec.get("style") or {}).items():
            setattr(self.look, k, tuple(v) if isinstance(v, list) else v)
        # the ground can change over time (steps appear, break): every action asks it at the actor's own clock,
        # so precomputed paths (camera follow) and painting agree
        self._ground_fn = ground
        self.ground = self._ground_now
        self.seed = (seed * 0.37 + sum(map(ord, self.id)) * 0.071) % 7.0
        # a body, clothes, hair and light for everybody (anim/atelier.py); "outfit": false = the old stick figure
        if self.look.style == "pure" and spec.get("outfit") is not False:
            self.look.outfit = atelier.outfit_for(spec.get("id", ""), spec.get("kind", "adult"),
                                                  lk if isinstance(lk, str) else "custom", spec.get("outfit"))
            if spec.get("wear"):                     # "wear": {"hair_col": [..], "hair": "old"} = changes on the outfit (ageing)
                self.look.outfit = self.look.outfit.but(**spec["wear"])
        # acting layers on top of any action: head nods / looks ("neck"), leaning ("lean") as keyed tracks
        self.add_tracks = {ch: Track.of(spec[ch + "_add"]) for ch in ("neck", "lean", "rot", "r_sh", "r_el", "l_sh", "l_el") if spec.get(ch + "_add")}
        self.props = dict(spec.get("props") or {})
        self.t_global = 0.0
        st = State(float(spec.get("x", 540)), int(spec.get("f", 1)), spec.get("posture", "stand"),
                   spec.get("y"))
        self.segs = []
        t = float(spec.get("t0", 0.0))
        items = spec.get("do") or [{"do": "idle"}]
        for i, item in enumerate(items):
            t = float(item.get("t", t))
            if self.segs and t > self.segs[-1][1] + self.segs[-1][2].dur + 1e-6 and not self.segs[-1][2].loops:
                # fill the gap with a living hold of the posture we ended in
                gap_t = self.segs[-1][1] + self.segs[-1][2].dur
                hold = self._hold(st)
                self.segs.append((None, gap_t, hold))
            cls = ACTIONS.get(item.get("do", "idle"), Idle)
            if cls in (Idle, Pose) and st.posture == "sit":
                cls = Sit
            a = cls(self, st, dict(item, _t0=t))
            self.segs.append((item, t, a))
            st = a.end_state()
            if not a.loops:
                t = t + a.dur
        if not self.segs[-1][2].loops:
            self.segs.append((None, self.segs[-1][1] + self.segs[-1][2].dur, self._hold(st)))
        self.events = []
        for item, t0, a in self.segs:
            for (te, name, data) in a.events:
                self.events.append((t0 + te, name, dict(data, actor=self.id)))
        self.prop_keys = sorted([(float(item.get("t", t0)), item["props"]) for item, t0, a in self.segs
                                 if item and item.get("props") is not None], key=lambda k: k[0])
        self.feel_keys = self._feel_keys()

    def _hold(self, st):
        if st.posture == "sit":
            sp = {"do": "sit", "style": st.extra.get("sit_style", "idle")}
            for k in ("desk", "feet", "cross", "pose"):
                if st.extra.get("sit_" + k) is not None:
                    sp[k] = st.extra["sit_" + k]
            return Sit(self, st, sp)
        if st.posture in ("back",):
            return Lie(self, st, {"do": "lie", "style": "none"})
        if st.posture == "prone":
            k = Keyed(self, st, {})
            k.KEYS = _K((0, PRONE, 0, 0.5))
            k.keys = k.KEYS
            k.GROUND = False
            k.loops = True
            k.dur = 1e6
            k.y0 = st.y - 0.5 * self.body.h if st.y is not None else None
            return k
        if st.posture == "climb":
            c = Climb(self, st, {"to": st.y, "wall": st.extra.get("wall"), "dur": 0.01})
            c.loops = True
            c.dur = 1e6
            return c
        return Idle(self, st, {"do": "idle"})

    def active(self, t):
        idx = 0
        for i, (item, t0, a) in enumerate(self.segs):
            if t >= t0 - 1e-9:
                idx = i
        return idx

    def ground_at(self, x, t):
        try:
            return self._ground_fn(x, t)
        except TypeError:
            return self._ground_fn(x)

    def _ground_now(self, x, t=None):
        return self.ground_at(x, self.t_global if t is None else t)

    def pose_at(self, t):
        p = self._pose_at(t)
        if self.feel_keys:
            p = self._feel_pose(p, t)
        for ch, tr in self.add_tracks.items():
            p[ch] = p.get(ch, 0.0) + float(tr(t))
        if self.beats or self.speak:
            d = self.beat_add(t)
            if d:
                for ch in ("neck", "lean", "r_sh", "r_el"):
                    if d[ch]:
                        p[ch] = p.get(ch, 0.0) + d[ch]
        return p

    # ------------------------------------------------------------------ talk beats (owner 2026-12-14: lifelike)
    # A speaker moves with his words: a small nod, chin-up or lean on the stressed words, the near hand (the cigar)
    # marks the beat a moment before the head, brows lift on the big ones, and the head never stands quite still
    # while the line runs. The film sets the beats from the voice's word times (film.talk_beats). Not during a puff,
    # a walk or any other big action; the hand keeps out of explicit gestures. All of it fades in and out smoothly.
    beats = ()
    speak = None
    HEAD_OK = ("Sit", "Idle", "Pose", "Gesture", "StandGesture")
    HAND_OK = ("Sit", "Idle", "Pose")

    def set_beats(self, beats, speak=None):
        """beats = [(t, strength 0.5..1.2, kind nod|up|lean)] in shot time; speak = (t0, t1) of the line"""
        self.beats = sorted(beats)
        self.speak = speak
        self._no_head, self._no_hand = [], []
        for i, (item, t0, a) in enumerate(self.segs):
            t1 = self.segs[i + 1][1] if i + 1 < len(self.segs) else 1e9
            nm = type(a).__name__
            if nm not in self.HEAD_OK:
                self._no_head.append((t0, t1))
            if nm not in self.HAND_OK:
                self._no_hand.append((t0, t1))
        self._bd = (None, None)

    @staticmethod
    def _gate(t, spans, edge=0.25):
        w = 1.0
        for (t0, t1) in spans:
            if t0 - edge < t < t1 + edge:
                w = min(w, 1.0 - smoothstep(t0 - edge, t0, t) * (1.0 - smoothstep(t1, t1 + edge, t)))
        return w

    @staticmethod
    def _env(x, a):
        """beat shape: 0 before the onset, smooth rise to 1 at x = a, gentle settle (gone by 6a)"""
        if x <= 0.0 or x >= 6.0 * a:
            return 0.0
        u = x / a
        return u * u * math.exp(2.0 * (1.0 - u))

    def beat_add(self, t):
        """additive neck / lean / near arm (degrees) and brow at time t"""
        if self._bd[0] == t:
            return self._bd[1]
        d = None
        wh = self._gate(t, self._no_head)
        if wh > 0.0:
            d = {"neck": 0.0, "lean": 0.0, "r_sh": 0.0, "r_el": 0.0, "brow": 0.0}
            sd = self.seed
            if self.speak:
                s0, s1 = self.speak
                g = smoothstep(s0 - 0.2, s0 + 0.3, t) * (1.0 - smoothstep(s1 - 0.1, s1 + 0.5, t))
                if g > 0.0:
                    d["neck"] += 1.8 * g * noise(t * 0.85, sd + 11.0)
                    d["lean"] += 0.9 * g * noise(t * 0.55, sd + 13.0)
            for (tb, s, kind) in self.beats:
                if tb > t + 0.3:
                    break
                if t - tb > 1.0:
                    continue
                eh = self._env(t - tb + 0.10, 0.15) * s        # the head lands on the stressed syllable
                ea = self._env(t - tb + 0.20, 0.13) * s        # the hand leads it a little
                if kind == "up":
                    d["neck"] -= 4.0 * eh
                    d["brow"] += 0.6 * eh
                elif kind == "lean":
                    d["lean"] += 3.0 * eh
                    d["neck"] += 2.0 * eh
                    d["brow"] += 0.25 * eh
                else:
                    d["neck"] += 5.0 * eh
                    d["lean"] += 1.0 * eh
                if kind != "up":
                    d["r_el"] += 11.0 * ea
                    d["r_sh"] += 3.5 * ea
            wa = self._gate(t, self._no_hand) * wh
            for k in ("neck", "lean", "brow"):
                d[k] *= wh
            for k in ("r_sh", "r_el"):
                d[k] *= wa
        self._bd = (t, d)
        return d

    def _pose_at(self, t):
        self.t_global = t
        i = self.active(t)
        item, t0, a = self.segs[i]
        tl = t - t0
        p = a.pose(min(tl, a.dur) if not a.loops else tl)
        if i > 0 and tl < a.blend:
            _, tp0, ap = self.segs[i - 1]
            # the outgoing action sees the world as it was when the new one began: a step breaking under his
            # feet at that moment must not pop the pose we blend from (owner 2026-12-14: smoother)
            self.t_global = t0 - 1e-3
            q = ap.pose(min(t - tp0, ap.dur) if not ap.loops else t - tp0)
            self.t_global = t
            u = ease("sine_inout", tl / max(1e-6, a.blend))
            own = {k: p.get(k) for k in ("_ball", "_ball_g")}
            p = mix(q, p, u)
            for k, v in own.items():      # the ball belongs to the new action at once: it never blinks out of the hands
                if v is None:
                    p.pop(k, None)
                else:
                    p[k] = v
            if q.get("f") != p.get("f"):
                p["f"] = q["f"] if u < 0.5 else p["f"]
                p["_sx"] = _turn_squash(u)        # turning round: the body narrows through side-on, no flip pop
        return p

    # ------------------------------------------------------------------ body language (owner 2026-12-21: "legyen
    # minden izzadás, elfáradás, szomorú, vidám, izgatott, mindent másolj le egy emberi viselkedésről"). An actor's
    # "feel" (a name or [[t, name], ...]) bends whatever he is doing: sad = slumped, head down, slow sighs; tired =
    # bent over panting, hands to the knees, wiping the brow, sweat; happy = chin up, a spring in the step; excited
    # = bouncing on the toes, fist pumps; nervous = fidgeting, glancing round, shifting weight; angry = leaning in,
    # fists, hard breathing; proud = chest out, chin up. Without "feel" it follows the face (sad/cry, tired, laugh/
    # grin, angry/shout, worried/scared, proud) and a run of a second or more leaves him out of breath for a while.
    FEEL_OF_FACE = {"sad": "sad", "cry": "sad", "tired": "tired", "laugh": "happy", "grin": "happy",
                    "angry": "angry", "shout": "angry", "worried": "nervous", "scared": "nervous",
                    "proud": "proud", "surprised": "excited", "hopeful": "happy"}
    FEELS = ("sad", "tired", "happy", "excited", "nervous", "angry", "proud", "sweat", "none")

    def _feel_keys(self):
        f = self.spec.get("feel")
        keys = []
        if isinstance(f, str):
            keys = [(-1e9, f, 1e9)]
        elif isinstance(f, list):
            ks = sorted((float(k[0]), str(k[1])) for k in f)
            for n_, (tk, nm) in enumerate(ks):
                keys.append((tk, nm, ks[n_ + 1][0] if n_ + 1 < len(ks) else 1e9))
        elif self.spec.get("auto_feel", True) and not str(self.spec.get("look", "")).startswith("grandpa"):
            fc = self.spec.get("face")
            fl = [(-1e9, fc)] if isinstance(fc, str) else ([(float(k[0]), k[1]) for k in fc] if isinstance(fc, list) else [])
            fl = [(tk, self.FEEL_OF_FACE.get(nm) if isinstance(nm, str) else None) for tk, nm in fl]
            for n_, (tk, nm) in enumerate(fl):
                if nm:
                    keys.append((tk, nm, fl[n_ + 1][0] if n_ + 1 < len(fl) else 1e9))
        if self.spec.get("auto_feel", True):
            for item, t0, a in self.segs:             # out of breath after a run
                if isinstance(a, Walk) and a.gait == "run" and a.dur >= 1.0:
                    te = t0 + a.dur
                    keys.append((te, "tired_run", te + 3.2))
        return sorted(keys)

    def feel_at(self, t):
        """[(name, weight)] at t: each fades in over 0.45 s and out over 0.6 s"""
        out = []
        for tk, nm, te in self.feel_keys:
            if t < tk - 0.01 or t > te + 0.6:
                continue
            w = smoothstep(0.0, 1.0, (t - tk) / 0.45) if tk > -1e8 else 1.0
            if nm == "tired_run":                     # strongest right after the run, easing off
                w *= 1.0 - 0.55 * smoothstep(0.0, 1.0, (t - tk) / max(0.1, te - tk))
            w *= 1.0 - smoothstep(0.0, 1.0, (t - te) / 0.6)
            if w > 0.001:
                out.append((nm, w, t - tk))
        return out

    def _feel_pose(self, p, t):
        fs = self.feel_at(t)
        if not fs:
            return p
        if any(n == "tired_run" and w > 0.3 for n, w, _ in fs):      # out of breath wins over a tired face
            fs = [x for x in fs if x[0] != "tired"]
        b = self.body
        sd = self.seed
        a = self.segs[self.active(t)][2]
        moving = isinstance(a, (Walk, Climb, Ball)) and not (isinstance(a, Ball) and a.style == "catch")
        sitting = isinstance(a, Sit)
        still = not moving and not sitting and isinstance(a, Idle)
        p = dict(p)
        for nm, w, dt in fs:
            if nm == "sad":
                sigh = max(0.0, math.sin(2 * math.pi * (t / 5.3) + sd)) ** 6
                p["lean"] += w * (8 + 2.0 * math.sin(2 * math.pi * 0.22 * t) - 4 * sigh)
                p["neck"] += w * (22 - 8 * sigh)
                p["l_sh"] -= w * 6; p["r_sh"] -= w * 6
                p["l_el"] = p.get("l_el", 0) * (1 - 0.5 * w) + 6 * w
                p["r_el"] = p.get("r_el", 0) * (1 - 0.5 * w) + 6 * w
            elif nm in ("tired", "tired_run", "sweat"):
                if nm == "sweat":
                    continue
                pant = math.sin(2 * math.pi * (1.7 if nm == "tired_run" else 0.9) * t)
                p["lean"] += w * (16 + 4 * pant)
                p["neck"] += w * (6 - 5 * pant)
                if still:
                    for s_ in ("l", "r"):
                        p[s_ + "_knee"] = p.get(s_ + "_knee", 0) + w * 14
                        p[s_ + "_hip"] = p.get(s_ + "_hip", 0) + w * 10
                    p = ground_pose(b, p, self.ground(p["x"]))
                    J = fk(b, p)
                    if nm == "tired_run" and dt < 2.4:        # bent over, hands on the knees
                        q = dict(p, lean=p["lean"] + 22 * w)
                        Jq = fk(b, q)
                        for s_ in ("l", "r"):
                            kx, ky = Jq[s_ + "_knee"]
                            q2 = dict(q)
                            solve_arm(b, q2, s_, (kx + self.f_of(p) * b.h * 0.02, ky - b.h * 0.03))
                            q[s_ + "_sh"], q[s_ + "_el"] = q2[s_ + "_sh"], q2[s_ + "_el"]
                        k = w * (1 - smoothstep(1.8, 2.4, dt))
                        p = mix(p, q, k)
                    else:                                    # wipes the sweat off his brow now and then
                        ph = ((t + sd) % 3.6) / 3.6
                        k = smoothstep(0.0, 0.12, ph) * (1 - smoothstep(0.28, 0.4, ph)) * w
                        if k > 0.01:
                            hx, hy = J["head"]
                            f_ = self.f_of(p)
                            q = dict(p)
                            sweep = math.sin(math.pi * smoothstep(0.08, 0.3, ph))
                            solve_arm(b, q, "r", (hx + f_ * b.head_r * (0.9 - 0.9 * sweep), hy - b.head_r * 0.45), pole=10.0)
                            p["r_sh"] = lerp(p["r_sh"], q["r_sh"], k)
                            p["r_el"] = lerp(p["r_el"], q["r_el"], k)
                            p["neck"] -= 8 * k
                else:
                    p["l_sh"] -= w * 4; p["r_sh"] -= w * 4
            elif nm == "happy":
                p["neck"] -= w * 7
                p["lean"] -= w * 3
                if still:
                    p["y"] -= w * b.h * 0.012 * abs(math.sin(2 * math.pi * 0.9 * t + sd))
                    p["l_sh"] += w * 6 * math.sin(2 * math.pi * 0.9 * t); p["r_sh"] -= w * 6 * math.sin(2 * math.pi * 0.9 * t)
                elif moving:
                    p["y"] -= w * b.h * 0.008
            elif nm == "excited":
                p["neck"] -= w * 10
                if still:
                    hop = abs(math.sin(2 * math.pi * 1.6 * t + sd))
                    p["y"] -= w * b.h * 0.06 * hop
                    pump = max(0.0, math.sin(2 * math.pi * 0.8 * t + sd)) ** 2
                    # the "YES!" fist pull: fists up in front, yanked down to the chest on each beat
                    p["r_sh"] = lerp(p["r_sh"], lerp(55, 15, pump), w)
                    p["r_el"] = lerp(p["r_el"], lerp(115, 135, pump), w)
                    p["l_sh"] = lerp(p["l_sh"], lerp(45, 10, pump), w * 0.8)
                    p["l_el"] = lerp(p["l_el"], lerp(120, 135, pump), w * 0.8)
            elif nm == "nervous":
                p["neck"] += w * (14 * fbm(t * 0.9, sd + 21) + 4)
                p["lean"] += w * (4 + 2 * fbm(t * 1.3, sd + 22))
                if still:
                    p["x"] += w * b.h * 0.02 * fbm(t * 0.6, sd + 23)
                    p["l_el"] += w * (40 + 25 * fbm(t * 3.0, sd + 24))
                    p["r_el"] += w * (40 + 25 * fbm(t * 3.1, sd + 25))
                    p["l_sh"] += w * 12; p["r_sh"] += w * 12
            elif nm == "angry":
                br = math.sin(2 * math.pi * 1.2 * t)
                p["lean"] += w * (9 + 2 * br)
                p["neck"] -= w * 6
                if not moving:
                    p["l_sh"] = lerp(p["l_sh"], 18, w); p["r_sh"] = lerp(p["r_sh"], 18, w)
                    p["l_el"] = lerp(p["l_el"], 75, w); p["r_el"] = lerp(p["r_el"], 75, w)
            elif nm == "proud":
                p["lean"] -= w * 6
                p["neck"] -= w * 12
                if still:
                    p["l_sh"] -= w * 8; p["r_sh"] -= w * 8
        return p

    def f_of(self, p):
        return p.get("f", 1)

    def feel_fx(self, ctx, glow, J, p, t):
        """the little things: sweat beads running and flying off a tired head, a shine on the brow; tears on a sad
        (crying) face; a breath of air in front of a panting mouth"""
        fs = {nm: (w, dt) for nm, w, dt in self.feel_at(t)}
        if not fs or "head" not in J:
            return
        b = self.body
        hx, hy = J["head"]
        r = b.head_r
        f = p.get("f", 1)
        sw = max([fs[k][0] for k in ("tired", "tired_run", "sweat") if k in fs] + [0.0])
        if sw > 0.02:
            for i in range(5):                         # beads running down the temple
                per = 0.9 + 0.5 * rand(i, 3.3)
                ph = ((t + i * 0.37 + self.seed) % per) / per
                ang = (-0.2 - 0.9 * rand(i, 4.4)) * math.pi
                bx = hx - f * r * (0.15 + 0.45 * rand(i, 5.5)) + 0 * ang
                by = hy - r * (0.55 - 1.1 * ph)
                rr_ = r * (0.07 + 0.03 * rand(i, 6.6))
                al = sw * math.sin(math.pi * ph)
                ctx.save(); ctx.translate(bx, by); ctx.scale(0.75, 1.0)
                ctx.move_to(0, -rr_ * 1.9); ctx.curve_to(rr_ * 1.1, -rr_ * 0.2, rr_, rr_, 0, rr_)
                ctx.curve_to(-rr_, rr_, -rr_ * 1.1, -rr_ * 0.2, 0, -rr_ * 1.9)
                ctx.set_source_rgba(0.55, 0.85, 1.0, 0.9 * al); ctx.fill_preserve()
                ctx.set_source_rgba(0.1, 0.25, 0.4, 0.6 * al); ctx.set_line_width(1.2); ctx.stroke()
                ctx.restore()
            for i in range(4):                         # drops flicked off as he pants / wipes
                per = 1.3 + 0.4 * rand(i, 7.1)
                u = ((t + i * 0.53 + self.seed * 1.7) % per) / per
                if u > 0.55:
                    continue
                k = u / 0.55
                dx = (-f * 0.4 - 0.6 * rand(i, 8.1) + 0.3) * r * 2.2 * k
                dy = -r * 0.9 * k + r * 3.0 * k * k
                ctx.arc(hx + dx, hy - r * 0.6 + dy, r * 0.06, 0, 2 * math.pi)
                ctx.set_source_rgba(0.6, 0.88, 1.0, 0.85 * sw * (1 - k)); ctx.fill()
            if glow is not None:
                glow.arc(hx + f * r * 0.15, hy - r * 0.45, r * 0.35, 0, 2 * math.pi)
                glow.set_source_rgba(1, 1, 1, 0.25 * sw); glow.fill()
            if "tired_run" in fs:                      # the breath out of the panting mouth
                pant = max(0.0, math.sin(2 * math.pi * 1.7 * t))
                mx, my = hx + f * r * 1.05, hy + r * 0.35
                for j in range(3):
                    ctx.arc(mx + f * r * (0.25 + 0.3 * j) * pant, my - r * 0.05 * j, r * (0.12 + 0.06 * j), 0, 2 * math.pi)
                    ctx.set_source_rgba(1, 1, 1, 0.14 * pant * sw * (1 - j / 3)); ctx.fill()
        if "sad" in fs:
            w = fs["sad"][0]
            face = self.face_at(t)
            if face.get("eye", 1.0) < 0.6 or face.get("open", 0) > 0.1 or self.spec.get("tears"):
                ha = J.get("head_a", 0.0) * math.pi / 180
                ctx.save(); ctx.translate(hx, hy); ctx.rotate(ha * f); ctx.scale(f, 1)
                for i in range(2):                     # in the head's own frame, from under the eye down the cheek
                    per = 2.2 + 0.7 * i
                    u = ((t + i * 1.1 + self.seed) % per) / per
                    ex_, ey_ = r * (0.52 - 0.06 * i), r * 0.06
                    ty = ey_ + r * 0.75 * ease("quad_in", u)
                    tx = ex_ - r * 0.06 * u
                    al = w * min(1.0, u * 6) * (1 - smoothstep(0.8, 1.0, u))
                    ctx.move_to(ex_, ey_); ctx.line_to(tx, ty)
                    ctx.set_source_rgba(0.25, 0.55, 0.85, 0.7 * al); ctx.set_line_width(r * 0.06); ctx.stroke()
                    ctx.arc(tx, ty, r * 0.085, 0, 2 * math.pi)
                    ctx.set_source_rgba(0.45, 0.75, 1.0, 0.95 * al); ctx.fill_preserve()
                    ctx.set_source_rgba(0.1, 0.25, 0.45, 0.8 * al); ctx.set_line_width(1.2); ctx.stroke()
                ctx.restore()

    def props_at(self, t):
        pr = dict(self.props)
        for tt, d in self.prop_keys:
            if t >= tt:
                pr = dict(d)
        return pr

    # ------------------------------------------------------------------ face (owner 2026-12-14: lifelike mimics)
    def _face_keys(self):
        if getattr(self, "_fk", None) is None:
            f = self.spec.get("face")
            keys = []
            if isinstance(f, (str, dict)):
                keys = [(-1e9, rig.expression(f))]
            elif isinstance(f, list):
                for k in f:
                    keys.append((float(k[0]), rig.expression(k[1])))
            if not keys:
                keys = [(-1e9, rig.expression(self.spec.get("mood_face", "neutral")))]
            keys.sort(key=lambda k: k[0])
            self._fk = keys
            rng = random.Random(int(self.seed * 7919 + 17))
            bl, tb = [], -1.0 + rng.uniform(0, 1.5)
            while tb < 120:
                bl.append(tb)
                tb += rng.uniform(2.0, 4.6)
            self._blinks = bl
        return self._fk

    def face_at(self, t):
        """expression at time t: each key fades in over 0.28 s from the one before"""
        keys = self._face_keys()
        cur = keys[0][1]
        for i in range(1, len(keys)):
            tk, e = keys[i]
            if t < tk:
                break
            u = smoothstep(0.0, 1.0, (t - tk) / 0.28)
            cur = {k: lerp(cur[k], e[k], u) for k in rig.FACE_KEYS}
        return cur

    def blink_at(self, t):
        self._face_keys()
        for tb in self._blinks:
            if tb <= t < tb + 0.16:
                u = (t - tb) / 0.16
                return 1.0 - abs(2 * u - 1) ** 1.6
            if tb > t:
                break
        return 0.0

    def draw(self, ctx, t, glow=None, alpha=1.0, extra=None):
        p = self.pose_at(t)
        ex = dict(extra or {})
        face = self.face_at(t)
        if self.beats or self.speak:
            d = self.beat_add(t)
            if d and d["brow"]:
                face = dict(face, brow=face["brow"] + d["brow"])
        ex.setdefault("face", face)
        ex.setdefault("blink", self.blink_at(t))
        ex.setdefault("ground", self.ground(p["x"]))
        if p.get("_cough_w", 0.0) > 0.0:             # a cough screws the face up, the mouth opens on each one
            w = p["_cough_w"]
            face = ex["face"]
            ex["face"] = {k: lerp(face[k], COUGH_FACE[k], w) for k in rig.FACE_KEYS}
            ex["talk"] = max(float(ex.get("talk", 0.0)) * (1.0 - w), p.get("_cough", 0.0))
        lu, bl = p.get("_look_up", 0.0), p.get("_blow", 0.0)
        if lu > 0.0 or bl > 0.0:                     # looking up at the cloud: brows up; blowing: lips round
            w = max(lu, bl)
            face = ex["face"]
            tgt = dict(face, brow=max(face["brow"], 0.55), smile=-0.2 if bl > 0.0 else face["smile"], teeth=0.0)
            ex["face"] = {k: lerp(face[k], tgt[k], w) for k in rig.FACE_KEYS}
            ex["talk"] = max(float(ex.get("talk", 0.0)) * (1.0 - w), 0.32 * bl)
        if "_ember" in p:
            ex["ember"] = p["_ember"]
        if "_cig_angle" in p:
            ex["cigar_angle"] = p["_cig_angle"]
        sx = p.get("_sx", 1.0)
        if sx < 0.999:
            for c_ in (ctx, glow):
                if c_ is not None:
                    c_.save(); c_.translate(p["x"], 0); c_.scale(sx, 1); c_.translate(-p["x"], 0)
        J = rig.draw(ctx, self.body, p, self.look, glow=glow, alpha=alpha, props=self.props_at(t), extra=ex)
        if sx < 0.999:
            for c_ in (ctx, glow):
                if c_ is not None:
                    c_.restore()
        draw_ball(ctx, glow, self.body, p)
        if self.feel_keys:
            self.feel_fx(ctx, glow, J, p, t)
        return J, p, ex
