"""film3d.acts: people who can act. A Role is an Actor plus a list of short orders; the kit turns the orders into movement.

r = Role(n, "A", "grandpa", at=(0, 0), face=0, pose="stand")
r.play([[0, "feel", "calm"], [.8, "look", "B"], [1.2, "feel", "shock"], [1.3, "hands", "mouth"], [2.0, "walk", [[1, 0]], 3.0]])

face: degrees, 0 = towards the camera side (-y), 90 = to the right of the picture (+x), -90 = to the left, 180 = away.
Every order is written in gyartas/GYARTAS.md with an example; the list of names is in FEEL, HANDS, POSES and in the methods called o_*."""
import math

import numpy as np
from mathutils import Quaternion, Vector

from actor import FPS, HIP, SH, TH, ANK, LOOKS, Actor, spring
from base import clamp, lerp, noise, rnd, smooth, track

SIZE = dict(girl=.66, wintergirl=.66, kid=.74, boyone=.74, boytwo=.74, schoolgirl=.70, smallboy=.60, lady=.95, ladyteal=.95, ladygold=.95, ladyold=.93, bride=.95, nurse=.95, waitress=.95, teacher=.95, daughter=.96, oldman=.97)

FACE = ("smile", "grin", "sad", "oh", "brow", "frown", "lid")
FEEL = {  # face, then lean of the body, nod (+ = down) and tilt of the head
    "calm": dict(smile=.18, nod=.03), "happy": dict(smile=.95, brow=.40, lean=-.02, nod=-.03), "joy": dict(grin=1.05, brow=.85, lean=-.06, nod=-.12), "proud": dict(smile=.75, brow=.30, lean=-.07, nod=-.10),
    "tender": dict(smile=.60, brow=.55, lean=.07, nod=.12, tilt=.09), "sad": dict(sad=.90, frown=-.60, brow=.25, lean=.09, nod=.20, tilt=.05), "cry": dict(sad=1.1, frown=-.80, brow=.50, lid=.45, lean=.16, nod=.30, tilt=.06),
    "shock": dict(oh=1.0, brow=1.25, lean=-.11, nod=-.12), "wonder": dict(oh=.45, brow=1.0, lean=.03, nod=-.08), "angry": dict(sad=.55, frown=.95, brow=-.30, lean=.08, nod=.10), "puzzled": dict(sad=.25, frown=.28, brow=.55, nod=.04, tilt=.15),
    "scared": dict(oh=.35, brow=1.10, frown=-.60, lean=-.08, nod=.02), "tired": dict(sad=.25, lid=.42, lean=.12, nod=.20, tilt=.06), "firm": dict(sad=.10, frown=.45, brow=-.12, lean=-.03, nod=.03), "sly": dict(smile=.70, frown=.32, nod=.05, tilt=-.10),
    "moved": dict(smile=.45, frown=-.65, brow=.70, lid=.18, lean=.05, nod=.10, tilt=.08), "hope": dict(smile=.40, brow=.80, lean=.05, nod=-.10), "asleep": dict(lid=1.0, lean=.10, nod=.32, tilt=.16)}
HANDS = {  # left hand, right hand in the space of the chest (x to its left, y to its back, z up); None = stays
    "rest": ((.255, -.045, .02), (-.255, -.045, .02)), "hips": ((.235, -.02, .115), (-.235, -.02, .115)), "crossed": ((-.055, -.215, .215), (.055, -.190, .180)), "chin": (None, (-.035, -.235, .500)), "mouth": ((.055, -.250, .545), (-.055, -.250, .545)),
    "heart": (None, (.025, -.200, .300)), "up": ((.30, -.10, .86), (-.30, -.10, .86)), "open": ((.36, -.24, .25), (-.36, -.24, .25)), "behind": ((.10, .20, .02), (-.10, .20, .02)), "phone": (None, (-.215, -.120, .600)), "salute": (None, (-.165, -.200, .660)),
    "read": ((.115, -.300, .270), (-.115, -.300, .270)), "lap": ((.09, -.25, .02), (-.09, -.25, .02)), "fist": (None, (-.27, -.24, .60)), "hat": (None, (-.20, -.13, .72)), "table": ((.19, -.36, .10), (-.19, -.36, .10)), "pockets": ((.215, -.06, .075), (-.215, -.06, .075)), "head": ((.20, -.06, .66), (-.20, -.06, .66)), "pray": ((.022, -.24, .34), (-.022, -.24, .34)), "arms": ((.40, -.23, .245), (-.40, -.23, .245)), "belly": ((.02, -.25, .20), (-.06, -.25, .26))}
POSES = ("stand", "sit", "kneel", "crouch", "bed", "edge", "floor", "boss")


def heading(d):
    return math.atan2(d.x, -d.y)


def turn(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Role:
    def __init__(self, n, name, look, at=(0, 0), face=0.0, pose="stand", seat=.46, scale=None, grip=("hold", "hold"), ground=None, legs=0.0):
        self.n, self.name, self.look_ = n, name, look; self.k = scale or SIZE.get(look, 1.0); short = {"coat": .30} if LOOKS[look].get("coat") and pose not in ("stand", "crouch") else None     # a long coat must not hang through the chair
        self.a = Actor(name, look, n, scale=self.k, hands=grip, change=short); self.at, self.face0, self.pose, self.seat, self.legs = at, math.radians(face), pose, seat, legs
        if ground:
            self.a.ground = ground
        self.K, self.O, self.tasks, self.looks, self.says, self.steps, self.lastfeel, self.moved = {}, [], {"L": [], "R": []}, [], [], [], "calm", False; self.camera = 0.0
        self._pose(pose, seat); self.o_feel(-1, "calm")

    def home(self):
        """where the hands lie when they do nothing"""
        return {"stand": "rest", "kneel": "rest", "crouch": "table", "boss": "arms"}.get(self.pose, "lap")

    # ---- keys that can be added one after the other
    def base(self, ch, v):
        self.K[ch] = [[-9, v]]

    def now(self, ch, t):
        return track(self.K[ch], t) if ch in self.K else self.a.REST.get(ch, 0.0)

    def to(self, ch, t, v, d=.30, ease="inout"):
        c = self.now(ch, t); k = [q for q in self.K.get(ch, [[-9, c]]) if q[0] < t - 1e-6] or [[-9, c]]; self.K[ch] = k + [[t, c], [t + max(d, .02), v, ease]]; return self

    def osc(self, ch, t0, t1, amp, f, ph=0.0, axis=None):
        self.O.append((ch, t0, t1, amp, f, ph, axis)); return self

    def _pose(self, pose, h):
        a, K = self.a, self.k; self.base("x", self.at[0]); self.base("y", self.at[1]); self.base("yaw", self.face0); w = self.legs; s = rnd(sum(map(ord, self.name)), 4) - .5
        if pose == "stand":
            self.base("hip", (.022 * (1 if s > 0 else -1), 0, -.004)); self.base("footL", (.105, -.02 - .05 * (s > 0), 0)); self.base("footR", (-.105, .02 - .05 * (s <= 0), 0)); self.base("lean0", .03)
        elif pose == "sit":
            z = (h + .100) / K - HIP; hang = max(0.0, (h + .08) / K - .425 - .13); self.base("hip", (0, .02, z)); self.base("footL", (.125, -.40, hang)); self.base("footR", (-.125, -.35, hang)); self.base("kneeL", (.20 + w, -1, .25)); self.base("kneeR", (-.20 - w, -1, .25)); self.base("lean0", .06)
        elif pose == "edge":                                                      # on an edge, legs hang down
            z = (h + .09) / K - HIP; self.base("hip", (0, .02, z)); self.base("footL", (.09, -.34, h / K - .42)); self.base("footR", (-.09, -.32, h / K - .42)); self.base("kneeL", (.12, -1, .4)); self.base("kneeR", (-.12, -1, .4)); self.base("lean0", .06)
        elif pose == "kneel":
            self.base("hip", (0, .02, -.42)); self.base("lean0", .10)
            for q, g in (("L", 1), ("R", -1)):
                self.base("foot" + q, (g * .11, .40, .035)); self.base("pitch" + q, 1.25); self.base("toe" + q, 0.0); self.base("knee" + q, (g * .10, -1, -.55))
        elif pose == "crouch":
            self.base("hip", (0, .10, -.33)); self.base("footL", (.13, -.10, 0)); self.base("footR", (-.13, .06, 0)); self.base("kneeL", (.35, -1, .1)); self.base("kneeR", (-.35, -1, .1)); self.base("lean0", .42)
        elif pose == "bed":                                                      # half sitting, the legs lie in front of it under a blanket
            z = (h + .11) / K - HIP; self.base("hip", (0, .0, z)); self.base("footL", (.09, -.70, (h - .14) / K)); self.base("footR", (-.09, -.70, (h - .14) / K)); self.base("kneeL", (.03, -1, .05)); self.base("kneeR", (-.03, -1, .05)); self.base("lean0", -.42)
        elif pose == "floor":                                                    # on a blanket or a rug, knees up, arms around them
            self.base("hip", (0, .10, (h + .10) / K - HIP)); self.base("footL", (.12, -.50, 0)); self.base("footR", (-.12, -.44, 0)); self.base("kneeL", (.14, -.55, 1)); self.base("kneeR", (-.14, -.55, 1)); self.base("lean0", .16)
        elif pose == "boss":                                                     # deep in the red armchair, one leg over the other
            self.base("hip", (0, .02, -.262)); self.base("lean0", -.03); self.base("footR", (-.11, -.42, 0)); self.base("kneeR", (-.10, -1, .3)); self.base("footL", (-.17, -.60, .27)); self.base("toeL", -.10); self.base("kneeL", (.55, -1, .5)); self.K["pitchL"] = [[-9, -.25], [0, -.25], [.8, -.10], [1.7, -.30], [2.6, -.08], [3.6, -.28], [4.6, -.12]]
        else:
            raise ValueError("pose %r: use one of %s" % (pose, ", ".join(POSES)))
        L, R = HANDS[self.home()]; self.base("handL", L); self.base("handR", R)
        for ch in FACE:
            self.base(ch, 0.0)
        for ch in ("leanf", "leang", "nod", "tilt", "talk", "side", "twist", "neck", "jump"):
            self.base(ch, 0.0)
        self.base("gest", (0.0, 0.0, 0.0)); self.base("poleL", a.REST["poleL"]); self.base("poleR", a.REST["poleR"])

    def play(self, orders):
        for o in sorted(orders, key=lambda q: q[0]):
            f = getattr(self, "o_" + str(o[1]), None)
            if f is None:
                raise ValueError("%s: nobody knows the order %r; there are: %s" % (self.name, o[1], ", ".join(sorted(k[2:] for k in dir(self) if k.startswith("o_")))))
            f(o[0], *o[2:])
        return self

    # ---- the orders ------------------------------------------------------------------
    def o_feel(self, t, what, d=.26):
        if what not in FEEL:
            raise ValueError("feel %r: use one of %s" % (what, ", ".join(FEEL)))
        f = FEEL[what]; quick = .14 if what in ("shock", "scared") else d
        [self.to(c, t, f.get(c, 0.0), quick) for c in FACE]; self.to("leanf", t, f.get("lean", 0.0), quick * 1.5); self.to("nod", t, f.get("nod", 0.0), quick * 1.4); self.to("tilt", t, f.get("tilt", 0.0) * (1 if rnd(len(self.name) + t * 3, 2) > .4 else -1), d * 2)
        if t > .15 and what != "asleep":                                         # people blink when the mood turns
            self.O.append(("lid", t - .04, t + .16, 1.0, None, 0, None))
        self.lastfeel = what

    def o_look(self, t, at, d=.35):
        self.looks.append((t, at, d))

    def o_hands(self, t, what, d=.34, side=None):
        if what not in HANDS:
            raise ValueError("hands %r: use one of %s" % (what, ", ".join(HANDS)))
        for s, p in zip("LR", HANDS[what]):
            if side and s != side:
                continue
            if p is None and side is None:
                continue
            p = p or tuple(v * (-1 if i == 0 else 1) for i, v in enumerate(HANDS[what][1])); self.tasks[s].append((t, d, None)); self.to("hand" + s, t, p, d); up = p[2] > .45; self.to("pole" + s, t, ((.75 if s == "L" else -.75), .30, -.60) if up else self.a.REST["pole" + s], d)

    def o_walk(self, t, pts, t1, run=0.0, step=None):
        x, y = self.now("x", t), self.now("y", t); q = [(x, y)] + [tuple(p) for p in pts]; self.a.walk(t, t1, q, step=(step or (.44 + .22 * run)) * self.k, run=run); self.steps.append((t, t1, .50 * self.k * (1 + .5 * run), q)); self.moved = True; d = Vector((q[-1][0] - q[-2][0], q[-1][1] - q[-2][1], 0)); self.K["x"] = [[-9, q[0][0]], [t, q[0][0]], [t1, q[-1][0]]]; self.K["y"] = [[-9, q[0][1]], [t, q[0][1]], [t1, q[-1][1]]]; self.K["yaw"] = [k for k in self.K["yaw"] if k[0] < t] + [[t, self.now("yaw", t)], [t1, heading(d)], [t1 + .02, heading(d)]]

    def o_turn(self, t, deg, d=.55):
        self.to("yaw", t, math.radians(deg), d); [self.to("foot" + s, t + .05 * i, tuple(Vector(self.now("foot" + s, t)) + Vector((0, 0, .05))), d * .4) for i, s in enumerate("LR")] if self.pose == "stand" and not self.moved else None
        if self.pose == "stand" and not self.moved:
            [self.to("foot" + s, t + d * .45 + .05 * i, tuple(Vector(p)), d * .5) for i, (s, p) in enumerate((("L", (.105, -.02, 0)), ("R", (-.105, .02, 0))))]

    def o_nod(self, t, times=2, k=1.0):
        d = .34 * times; self.osc("gestp", t, t + d, .13 * k, times / d)

    def o_shake(self, t, times=2, k=1.0):
        d = .42 * times; self.osc("gesty", t, t + d, .24 * k, times / d)

    def o_sigh(self, t):
        self.to("leang", t, -.06, .40).to("leang", t + .42, .06, .45); self.to("gest", t, (0, -.10, 0), .40).to("gest", t + .42, (0, .10, 0), .45); self.to("jump", t, .012, .38).to("jump", t + .40, -.012, .45)

    def o_shrug(self, t, d=.8):
        self.o_hands(t, "open", .22); self.to("gest", t, (0, 0, .16), .22).to("gest", t + d, (0, 0, 0), .30); self.o_hands(t + d, self.home(), .35)

    def o_wave(self, t, d=1.2, side="R"):
        self.o_hands(t, "hat", .26, side); g = -1 if side == "R" else 1; self.to("hand" + side, t, (g * .36, -.18, .64), .26); self.osc("hand" + side, t + .22, t + d, .075, 2.6, 0, 0); self.o_hands(t + d, "rest", .35, side)

    def o_clap(self, t, d=1.4):
        self.to("handL", t, (.055, -.30, .36), .2).to("handR", t, (-.055, -.30, .36), .2); self.osc("handL", t + .18, t + d, .045, 3.6, 0, 0); self.osc("handR", t + .18, t + d, -.045, 3.6, 0, 0); [self.tasks[s].append((t, .2, None)) for s in "LR"]

    def o_laugh(self, t, d=1.2):
        self.o_feel(t, "joy"); self.osc("leang", t + .1, t + d, .035, 4.4); self.osc("jump", t + .1, t + d, .010, 4.4); self.osc("talk", t + .05, t + d, .55, 4.4); self.to("gest", t, (0, -.12, .05), .25).to("gest", t + d, (0, 0, 0), .3)

    def o_sob(self, t, d=1.4):
        self.o_feel(t, "cry"); self.osc("jump", t + .1, t + d, .011, 2.7); self.osc("leang", t + .1, t + d, .028, 2.7)

    def o_gasp(self, t):
        self.o_feel(t, "shock"); self.to("jump", t, .020, .12).to("jump", t + .14, 0.0, .25); self.to("leang", t, -.07, .12).to("leang", t + .3, 0.0, .6)

    def o_wipe(self, t, d=.8):
        self.to("handR", t, (-.075, -.255, .600), .28); self.osc("handR", t + .25, t + d, .030, 2.2, 0, 0); self.tasks["R"].append((t, .28, None)); self.to("poleR", t, (-.75, .3, -.6), .28); self.o_hands(t + d, self.home(), .4, "R")

    def o_jump(self, t, h=.22):
        self.to("hip", t - .16, tuple(Vector(self.now("hip", t)) + Vector((0, 0, -.12))), .16).to("hip", t, tuple(Vector(self.now("hip", t - .17)) * 1.0), .12); self.to("jump", t, h * self.k, .17, "out").to("jump", t + .17, 0.0, .17, "in"); self.o_hands(t - .02, "up", .18); self.o_hands(t + .5, "rest", .3)

    def o_say(self, t, d=.9):
        self.says.append((t, t + d))

    def o_rise(self, t, d=.85):
        """from the seat to the feet"""
        self.to("leang", t, .42, d * .42).to("leang", t + d * .45, 0.0, d * .60); self.to("hip", t + d * .18, (0, 0, -.004), d * .80); [self.to(c, t, v, d * .35) for c, v in (("footL", (.105, -.10, 0)), ("footR", (-.105, -.02, 0)), ("kneeL", (.18, -1, 0)), ("kneeR", (-.18, -1, 0)))]; self.to("y", t + d * .2, self.now("y", t) - math.cos(self.face0) * .22 * self.k, d * .7); self.to("x", t + d * .2, self.now("x", t) + math.sin(self.face0) * .22 * self.k, d * .7); self.pose = "stand"; self.o_hands(t + d * .4, "rest", .5)

    def o_sit(self, t, h=.46, d=.95):
        z = (h + .100) / self.k - HIP; self.to("leang", t, .36, d * .5).to("leang", t + d * .55, 0.0, d * .5); self.to("hip", t, (0, .02, z), d * .85); self.to("footL", t, (.125, -.40, 0), d * .6); self.to("footR", t + .06, (-.125, -.35, 0), d * .6); self.pose = "sit"; self.o_hands(t + d * .4, "lap", .5)

    def o_down(self, t, d=.8):
        """down on both knees"""
        self.to("hip", t, (0, .02, -.42), d, "in"); self.to("leang", t, .20, d); self.pose = "kneel"
        for s, g in (("L", 1), ("R", -1)):
            self.to("foot" + s, t, (g * .11, .40, .035), d); self.to("pitch" + s, t, 1.25, d); self.to("knee" + s, t, (g * .10, -1, -.55), d)

    def o_step(self, t, dx, dy, d=.6):
        self.to("x", t, self.now("x", t) + dx, d).to("y", t, self.now("y", t) + dy, d)

    def o_lean(self, t, k, d=.5):
        self.to("leang", t, k, d)

    def o_touch(self, t, who, part="shoulder", side=None, d=.40):
        self._pend("touch", t, who, part, side, d)

    def o_hug(self, t, who, d=.55):
        self._pend("hug", t, who, None, None, d); self.to("leang", t, .12, d); self.to("tilt", t, .16, d)

    def o_hold_hands(self, t, who, d=.45):
        self._pend("hold", t, who, None, None, d)

    def o_reach(self, t, point, side="R", d=.40):
        self._pend("reach", t, tuple(point), None, side, d)

    def o_foot(self, t, side="R", fwd=.30, d=.40):
        """one foot a little forward: for whoever gets a shoe tied, or stands at ease"""
        if self.pose in ("sit", "edge"):                                         # on a chair: the leg is held out towards whoever kneels there
            x, y, z = self.now("foot" + side, t); self.to("foot" + side, t, (x, -max(fwd, -y), z + .5 * max(0.0, fwd + y)), d); return
        self.to("foot" + side, t, ((.105 if side == "L" else -.105), -fwd, 0), d); self.to("hip", t, (.045 if side == "R" else -.045, .02, -.006 - .16 * fwd * fwd), d)

    def o_tie(self, t, who, side="R", d=.40):
        """both hands on the laces of the other one's shoe (kneel or crouch in front of it)"""
        self._pend("tie", t, who, side, None, d)

    def o_write(self, t, point, d=2.0):
        """the right hand writes at a point of the table"""
        P = Vector(point); self.tasks["R"].append((t, .3, lambda i: P + Vector((.045 * ((i / 60 - t) * .7 % 1.0) - .02 + .004 * math.sin(i * 1.3), .006 * math.sin(i * 1.05), .045 + .004 * abs(math.sin(i * .9)))))); self.o_hands(t + d, "table", .4, "R")

    def o_free(self, t, side=None, d=.4):
        for s in side or "LR":
            self.o_hands(t, self.home(), d, s)

    def _pend(self, kind, t, who, part, side, d):
        self.pend = getattr(self, "pend", []) + [(kind, t, who, part, side, d)]

    # ---- turning the orders into channels ------------------------------------------------------------------
    def series(self, ch):
        n = self.n; v = np.array([track(self.K[ch], i / FPS) for i in range(n)], float)
        for c, t0, t1, amp, f, ph, ax in self.O:
            if c == ch:
                for i in range(max(0, int(t0 * 60)), min(n, int(t1 * 60) + 1)):
                    t = i / 60; e = smooth(t0, t0 + .10, t) * (1 - smooth(t1 - .12, t1, t)); w = amp * e * math.sin(2 * math.pi * f * (t - t0) + ph) if f else amp * math.sin(math.pi * clamp((t - t0) / (t1 - t0)))
                    if ax is None:
                        v[i] += w
                    else:
                        v[i][ax] += w
        return v

    def body(self):
        """everything but hands and eyes, then a dry run: afterwards chest(i) and head(i) are known"""
        a = self.a; R = a.raw
        for ch in ("x", "y", "yaw", "hip", "footL", "footR", "kneeL", "kneeR", "pitchL", "pitchR", "toeL", "toeR", "side", "twist", "neck", "jump", *FACE):
            if ch in self.K and not (self.moved and ch in ("footL", "footR")):
                v = self.series(ch); R[ch] = spring(v, *a.SPRING[ch]) if ch in a.SPRING and ch != "jump" else v
        if getattr(self, "low", None) is not None:
            R["hip"] = np.array(R["hip"], float); R["hip"][:, 2] -= spring(self.low, 2.0, .8)
        R["lean"] = spring(self.series("lean0") + self.series("leanf") + self.series("leang") + getattr(self, "ext", 0.0), 2.3, .72)
        talk = self.series("talk")
        for t0, t1 in self.says:
            for i in range(max(0, int(t0 * 60)), min(self.n, int(t1 * 60))):
                t = i / 60; talk[i] = max(talk[i], (.25 + .75 * abs(math.sin(t * 11.3 + .7 * math.sin(t * 5)))) * min(1, (t1 - t) / .08))
        R["talk"] = np.clip(talk, 0, 1); R["lid"] = np.clip(R["lid"], 0, 1); a.bake(dry=True); self.H0 = [p.copy() for p in a.out["head"][0]]; return self

    def chest(self, i, own=None):
        o, q = self.a.out["chest"][0][i], self.a.out["chest"][1][i]; return o if own is None else o + q @ (Vector(own) * self.k)

    def yawq(self, i):
        return Quaternion((0, 0, 1), float(self.a.yaw[i]))

    def gaze(self, find):
        """find(name, i) -> a point; sets the head"""
        n = self.n; look = np.zeros((n, 2)); keys = sorted(self.looks, key=lambda q: q[0]); prev = np.zeros((n, 2)); cur = np.zeros((n, 2)); nod = self.series("nod"); tilt = self.series("tilt"); g = self.series("gest"); K = dict(gestp=np.zeros(n), gesty=np.zeros(n))
        self.K.setdefault("gestp", [[-9, 0.0]]); self.K.setdefault("gesty", [[-9, 0.0]]); gp, gy = self.series("gestp"), self.series("gesty")

        def aim(what):
            out = np.zeros((n, 2))
            if what in ("front", None):
                return out
            soft = what not in ("down", "up", "left", "right", "away") and self.camera is not None
            for i in range(n):
                if what in ("down", "up", "left", "right"):
                    out[i] = dict(down=(0, .42), up=(0, -.42), left=(-.7, .02), right=(.7, .02))[what]; continue
                if what == "away":
                    out[i] = (.85, .16); continue
                h = self.H0[i]; d = Vector(find(what, i)) - h; w = turn(heading(d) - float(self.a.yaw[i]))
                if soft:                                                     # actors never show a bare profile: the face stays half turned to the lens
                    y = float(self.a.yaw[i]); q = turn(heading(d) - self.camera); w = turn(self.camera + (1.0 if q > 0 else -1.0) * min(abs(q), 1.0 + .10 * max(0.0, abs(q) - 1.0)) - y) if 1.0 < abs(q) < 2.2 else w
                out[i] = (w, math.atan2(-d.z, max(.05, math.hypot(d.x, d.y))))
            return out
        for j, (t, what, d) in enumerate(keys):
            new = aim(what); u = np.array([smooth(t, t + d, i / 60) if t > -.5 else 1.0 for i in range(n)])[:, None]; cur = cur * (1 - u) + new * u
        yaw = np.clip(cur[:, 0], -1.9, 1.9); pit = np.clip(cur[:, 1], -.75, .75); tw = np.clip(yaw, -1.5, 1.5) * np.clip((np.abs(yaw) - .45) / .8, 0, 1) * .42
        self.a.raw["twist"] = spring(self.series("twist") + tw, 2.0, .8); hy = np.clip(yaw - tw, -1.10, 1.10); hp = pit * .72 + nod * (1 - .5 * np.clip(np.abs(pit) / .5, 0, 1)); H = np.stack([hy * .92 + g[:, 0] + gy, np.clip(hp + g[:, 1] + gp, -.62, .62), tilt + g[:, 2]], 1); self.a.raw["head"] = spring(H, 2.8, .72); self.a.raw["eye"] = np.stack([np.clip((yaw - tw) * .55, -.8, .8), np.clip(-pit * .7, -.6, .6)], 1)

    def wants(self, roles):
        """which points of the world the hands go to, and when"""
        a, n = self.a, self.n
        for kind, t, who, part, side, d in getattr(self, "pend", []):
            o = roles.get(who) if isinstance(who, str) else None; me = self.chest(int(clamp(t * 60, 0, n - 1)))
            if kind == "reach":
                self.tasks[side].append((t, d, lambda i, p=Vector(who): p)); continue
            if o is None:
                raise ValueError("%s wants %s, but %r is not in the shot" % (self.name, kind, who))
            i0 = int(clamp((t + d) * 60, 0, n - 1)); loc = Quaternion((0, 0, 1), -float(a.yaw[i0])) @ (o.chest(i0) - self.chest(i0)); near = "L" if loc.x > 0 else "R"
            if kind == "touch":
                s = side or near; g = lambda i, o=o: 1 if (Quaternion((0, 0, 1), -float(o.a.yaw[i])) @ (self.chest(i) - o.chest(i))).x > 0 else -1; P = dict(shoulder=(.150, -.02, .455), back=(.06, .16, .30), arm=(.225, -.02, .24), head=(.05, -.02, .86), cheek=(.14, -.14, .62))[part]; self.tasks[s].append((t, d, lambda i, o=o, P=P, g=g: o.chest(i, (g(i) * P[0], P[1], P[2]))))
            elif kind == "tie":
                pt, q = o.a.out["F" + part]; av = Quaternion((0, 0, 1), float(a.yaw[i0])) @ Vector((1, 0, 0))
                for s, g in (("L", 1), ("R", -1)):                               # a loop, a pull: the hands part and meet again above the knot
                    self.tasks[s].append((t, d, lambda i, g=g: pt[i] + q[i] @ (Vector((0, -.045, .045)) * o.k) + av * g * (.050 + .024 * math.sin(max(0, i / 60 - t) * 7.5) ** 2) * self.k + Vector((0, 0, (.038 + .016 * math.sin(max(0, i / 60 - t) * 7.5 + g)) * self.k))))
            elif kind == "hold":
                s = near; self.tasks[s].append((t, d, lambda i, o=o: (self.chest(i, (0, -.05, .02)) + o.chest(i, (0, -.05, .02))) / 2))
                if not any(q[0] == "hold" for q in getattr(o, "pend", [])):       # the other one's hand comes too
                    v = Quaternion((0, 0, 1), -float(o.a.yaw[i0])) @ (self.chest(i0) - o.chest(i0)); o.tasks["L" if v.x > 0 else "R"].append((t + .25, d, lambda i, o=o: (self.chest(i, (0, -.05, .02)) + o.chest(i, (0, -.05, .02))) / 2))
            elif kind == "hug":
                for s, sg in (("L", 1), ("R", -1)):                              # round the other one, a little apart
                    def f(i, o=o, sg=sg):
                        u = (o.chest(i) - self.chest(i)); u.z = 0; u.normalize(); sd = Vector((-u.y, u.x, 0)) * -1 if False else Vector((u.y, -u.x, 0)) * -1; z = min(self.chest(i, (0, 0, .30)).z, o.chest(i, (0, 0, .40)).z) + (.05 if sg > 0 else -.07); c = o.chest(i); return Vector((c.x, c.y, z)) + u * .115 * o.k + sd * sg * .085
                    self.tasks[s].append((t + .05 * (sg < 0), d, f))
        self.pend = []

    def stretch(self):
        """nobody has rubber arms: who wants something far away bends towards it -> True if the body has to be made again"""
        n, k = self.n, self.k; E = np.zeros(n); G = np.zeros(n); low = dict(kneel=.22, crouch=.14, stand=.28).get(self.pose, 0) * k; top = dict(boss=.55, bed=.75, crouch=.5, kneel=.85).get(self.pose, .70)
        for s, g in (("L", 1), ("R", -1)):
            ts = sorted(self.tasks[s], key=lambda q: q[0])
            for j, (t0, d, f) in enumerate(ts):
                if f is None:
                    continue
                a = int(clamp((max(t0, 0) + (d if t0 > -.5 else 0)) * 60, 0, n - 1)); b = int(clamp((ts[j + 1][0] if j + 1 < len(ts) else n / 60) * 60, a, n - 1)); first = True
                for i in range(a, b + 1, 6):
                    o = self.chest(i); S = self.chest(i, (g * .168, .01, .40)) - o; ax = self.yawq(i) @ Vector((1, 0, 0)); T = Vector(f(i)) - o; D = [(T - Quaternion(ax, .05 * m) @ S).length for m in range(int(top / .05) + 1)]
                    m = next((m for m, x in enumerate(D) if x <= .53 * k), None); m = min(range(len(D)), key=lambda m: D[m]) if m is None else m
                    w = slice(int(max(t0, 0) * 60) if first else max(0, i - 6), i + 7); first = False
                    if m and D[0] - D[m] > .02:
                        E[w] = np.maximum(E[w], .05 * m)
                    if D[m] > .53 * k and T.z < -.10 * k:                       # still too deep: the knees bend too
                        v = T - Quaternion(ax, .05 * m) @ S; G[w] = np.maximum(G[w], min(low, -v.z - math.sqrt(max(.0, (.53 * k) ** 2 - v.x ** 2 - v.y ** 2))))
        if E.max() < .03 and G.max() < .02:
            return False
        soft = lambda v: np.convolve(np.pad(v, 8, mode="edge"), np.ones(17) / 17, "valid"); self.ext, self.low = soft(E), soft(G) / k; return True

    def arms(self):
        """the hands: their own marks, or a point of the world (a thing, a shoulder)"""
        a, n = self.a, self.n
        for s in "LR":
            own = self.series("hand" + s); a.raw["hand" + s] = spring(own, 3.2, .70); pole = self.series("pole" + s); a.raw["pole" + s] = pole; W, P = np.zeros(n), np.zeros((n, 3)); cur, last = None, None; ts = sorted(self.tasks[s], key=lambda q: q[0])
            for i in range(n):
                t = i / 60; w, p = 0.0, None
                for t0, d, f in ts:
                    u = smooth(t0, t0 + d, t) if t0 > -.5 else 1.0
                    if u <= 0:
                        break
                    if f is None:
                        w = w * (1 - u)
                    else:
                        q = Vector(f(i)); p = q if p is None or w < .001 else Vector(p).lerp(q, u); w = max(w, u) if w > .001 else u
                W[i] = w; P[i] = tuple(p) if p is not None else (0, 0, 0)
            if W.max() > 0:
                a.raw["world" + s] = W; a.raw["w" + s] = P

    def finish(self):
        self.a.bake(); return self
