"""film3d.kit: a shot written as data becomes a scene: place, people, things, camera, light, weather.  The words of the data: GYARTAS.md

shot(k) builds shot k (100 * film + number).  The camera finds its own distance, height and angle: everybody who matters is inside the part of the
picture that phones leave free, no face is hidden behind anything, and it never leaves the room."""
import math

import bpy
from mathutils import Quaternion, Vector

import actor
import adat
import den
import film as F
import places
import props
import things
from acts import HANDS, Role, heading
from base import *
from city import light

REPORT = {}                                                                   # what the checks need to know about the shot
SAFE = dict(x0=.075, x1=.925, y0=.125, y1=.715, feet=.83)                               # the free part of a phone's picture
SEE_THROUGH = ("haze", "air", "dust", "snow", "glass", "smoke", "puff", "leaf", "leaves", "fog", "flake", "glow", "window", "beam", "rain", "drop", "steam", "firefl", "veil", "lens", "bulb", "grass", "blade", "lawn", "wire", "string", "conf", "bill", "spark")
HOLD = dict(low=(0, -.27, .06), show=(0, -.36, .27), read=(0, -.30, .31), up=(0, -.13, .98), ear=(-.215, -.115, .60))


def lerpq(a, b, u):
    return a.slerp(b, u)


SURFACE = ("table", "desk", "counter", "bench", "lap", "bar")


def within(own, gap=None):
    """a place in front of the chest that both hands (gap: half of what is between them) or one hand can really hold"""
    x, y, z = own; side = abs(gap - .168) + abs(x) if gap is not None else abs(abs(x) - .168); room = math.sqrt(max(.01, .55 ** 2 - side * side)); far = math.hypot(y - .01, z - .40); return own if far <= room else (x, .01 + (y - .01) * room / far, .40 + (z - .40) * room / far)


class Piece:
    """a thing with its way through the shot"""

    def __init__(self, spec, S):
        o = {k: v for k, v in spec.items() if k not in ("id", "kind", "path", "do", "text", "scale", "show", "rot")}
        if spec.get("text"):
            o["pic"] = "../films/pics/" + S.f["name"] + "_" + spec["id"] + ".jpg"
        if spec.get("scale"):
            o["k"] = spec["scale"]
        self.id, self.spec, self.S = spec["id"], spec, S; before = set(bpy.data.objects); self.t = things.make(spec["kind"], **o); self.objects = set(bpy.data.objects) - before; self.path = [[q[0], q[1], q[2] if len(q) > 2 else None, dict(q[3]) if len(q) > 3 else {}] for q in spec["path"]]; [q.__setitem__(slice(1, 4), ["in" if isinstance(q[2], str) and q[2] in S.roles else "on", q[2], {"throw": True, "d": .60, **q[3]}]) for q in self.path if q[1] == "throw"]; self.C, self.O, self.Q = [], [], []

    def centre(self, i):
        return self.O[i] + Vector((0, 0, 0 if self.t.flat or self.t.extra.get("centre") else self.t.size[2] / 2))

    def side(self, st):
        return st[3].get("side", "R")

    def state(self, i, st):
        """where it is in picture i in this state: the middle between the hands, its turn"""
        _, how, arg, o = st; t = self.t
        if how in ("on", "drop"):
            p = self.S.pt(arg, i) + Vector((o.get("dx", 0), o.get("dy", 0), o.get("dz", 0))); q = Quaternion((0, 0, 1), math.radians(o.get("deg", self.spec.get("rot", 0))))
            if t.flat and not o.get("stand"):
                q = q @ Quaternion((1, 0, 0), math.radians(-90)); p = p + Vector((0, 0, .006))
            elif t.flat:
                p = p + Vector((0, 0, t.size[2]))
            elif t.extra.get("centre"):
                p = p + Vector((0, 0, t.size[2]))
            return p - q @ t.off + Vector((*o.get("near", (0, 0)), 0)), q
        r = self.S.roles[arg]; own = o.get("own")
        if how == "pin":                                                         # on the chest of somebody: badge, medal, photograph
            sg = -1 if self.side(st) == "R" else 1; x = sg * o.get("x", .070); z = o.get("z", .285); a, b = actor.torso_r(z); own = actor.front(x, z, .030 + t.size[1]); return r.chest(i, own), r.a.out["chest"][1][i] @ Quaternion((0, 0, 1), .95 * x / a) @ Quaternion((0, 1, 0), o.get("tilt", -.06))
        if own is None:
            if how == "in":
                own = (0, -.26 - t.size[1], .17 + (.10 if t.flat else 0)) if t.two else (-.20 if self.side(st) == "R" else .20, -.27, .27)
                if self.spec["kind"] in ("suitcase", "lunchbox", "lantern", "bat", "umbrella", "cane"):
                    own = (-.30 if self.side(st) == "R" else .30, -.06, .03) if self.spec["kind"] != "umbrella" else (-.18, -.20, .30)
                if self.spec["kind"] in ("bear", "baby"):
                    own = (0, -.24, .30)
            else:
                own = HOLD[how]
                if how == "ear" and self.side(st) == "L":
                    own = (-own[0], own[1], own[2])
        own = within(own, t.gap / r.k if t.two and not o.get("one") else None); q = r.yawq(i)
        if how == "read":
            q = q @ Quaternion((1, 0, 0), .50) @ Quaternion((0, 0, 1), math.pi)
        elif how == "show":
            q = q @ Quaternion((1, 0, 0), -.10)
        elif how == "in" and t.flat:
            q = q @ Quaternion((1, 0, 0), -.28)
        elif how == "ear":
            q = q @ Quaternion((0, 0, 1), -1.3 if self.side(st) == "R" else 1.3)
        return r.chest(i, own), q @ Quaternion((0, 0, 1), math.radians(self.spec.get("rot", 0)))

    def near(self):
        """people put things down and take them where their arm gets to, not in the middle of a wide table"""
        P = self.path; held = lambda m: 0 <= m < len(P) and P[m][1] not in ("on", "drop", "pin") and not P[m][3].get("throw")
        for j, (t0, how, arg, o) in enumerate(P):
            if how != "on" or not isinstance(arg, str) or arg.split("_")[0] not in SURFACE or o.get("throw"):
                continue
            o["near"] = (0, 0); w = [(P[m][2], t) for m, t in ((j - 1, t0 + o.get("d", .40)), (j + 1, P[j + 1][0] if j + 1 < len(P) else 0)) if held(m)]
            if len({a for a, _ in w}) != 1:
                continue
            r = self.S.roles[w[0][0]]; i = int(clamp(w[0][1] * 60, 0, self.S.n - 1)); v = self.state(i, P[j])[0] - r.chest(i, (0, .01, .40)); L = .53 * r.k; far = math.hypot(v.x, v.y); can = math.sqrt(max(.04, L * L - v.z * v.z))
            if far > can:
                m = min(far - can, .42) / far; o["near"] = (-v.x * m, -v.y * m)

    def ways(self):
        self.C, self.O, self.Q = [], [], []; P = self.path; self.near()
        for i in range(self.S.n):
            t = i / 60; j = max([m for m, q in enumerate(P) if q[0] <= t + 1e-6] or [0]); c, q = self.state(i, P[j]); t0, how, _, o = P[j]; d = self.takes(j)
            if j and t < t0 + d:
                c0, q0 = self.state(i, P[j - 1]); u = clamp((t - t0) / d)
                if self.given(j):                                                 # from hand to hand: they meet half-way, then it is his
                    m = c0.lerp(c, .5); v = (lambda x: x * x * (3 - 2 * x))(clamp(u * 2) if u < .5 else clamp(u * 2 - 1)); c = c0.lerp(m, v) if u < .5 else m.lerp(c, v); q = q0.slerp(q, u * u * (3 - 2 * u))
                elif how == "drop":
                    v = u * u; c = Vector((lerp(c0.x, c.x, u), lerp(c0.y, c.y, u), lerp(c0.z, c.z, v))); q = q0.slerp(q, min(1, u * 1.2))
                else:
                    v = u if o.get("throw") else u * u * (3 - 2 * u); c = c0.lerp(c, v) + Vector((0, 0, 4 * u * (1 - u) * o.get("arc", .55 if o.get("throw") else .05))); q = q0.slerp(q, v)
            for x in self.spec.get("do", []):
                if x[1] == "shake" and x[0] <= t <= x[0] + (x[2] if len(x) > 2 else .6):
                    q = q @ Quaternion((0, 1, 0), .16 * math.sin((t - x[0]) * 38)); c = c + Vector((0, 0, .012 * math.sin((t - x[0]) * 51)))
                elif x[1] == "spin" and t >= x[0]:
                    q = q @ Quaternion((0, 0, 1), (t - x[0]) * (x[2] if len(x) > 2 else 2.0))
            self.C.append(c); self.Q.append(q); self.O.append(c + q @ self.t.off)

    def given(self, j):
        """goes straight from one person to another"""
        P = self.path; free = ("on", "drop", "pin"); return 0 < j < len(P) and P[j][1] not in free and P[j - 1][1] not in free and P[j][2] != P[j - 1][2] and not P[j][3].get("throw")

    def takes(self, j):
        """seconds of the way into this state"""
        return self.path[j][3].get("d", .60 if self.given(j) else .40)

    def hands(self):
        """tell the people when to reach for it, hold it and let it go"""
        P = self.path; two = self.t.two; gap = self.t.gap
        for j, (t0, how, who, o) in enumerate(P):
            if how in ("on", "drop", "pin"):
                continue
            r = self.S.roles[who]; d = self.takes(j); first = j == 0 or t0 <= 0; same = j and P[j - 1][2] == who and P[j - 1][1] not in ("on", "drop", "pin"); a = -1 if first else (t0 + d - .24 if o.get("throw") else t0 + d * .5 - .40 if self.given(j) else t0 - .34); nx = P[j + 1] if j + 1 < len(P) else None
            for s in ("LR" if two and not o.get("one") else self.side(P[j])):
                sg = 1 if s == "L" else -1

                def f(i, r=r, sg=sg):
                    return self.C[i] + (r.yawq(i) @ Vector((sg * gap, 0, 0)) if two and not o.get("one") else Vector((0, 0, 0)))
                if not same:
                    r.tasks[s].append((a, .32, f))
                if nx is not None and not (nx[2] == who and nx[1] not in ("on", "drop", "pin")):
                    dn = self.takes(j + 1); e = nx[0] + (dn * .54 if self.given(j + 1) else 0.0 if nx[3].get("throw") or nx[1] == "drop" or (two and nx[3].get("one") and s != self.side(nx)) else dn * (1.0 if nx[1] in ("on", "pin") else .8)); r.tasks[s].append((e, .34, None))

    def show(self):
        n = self.S.n; k = self.spec.get("show"); animate(self.t.o, self.O, self.Q, None if k is None else [1.0 if k[0] <= i / 60 <= k[1] else .0001 for i in range(n)]); X = self.t.extra
        for x in self.spec.get("do", []):
            t0 = x[0]
            if x[1] == "open" and X.get("lid"):
                l = X["lid"]; p = Vector(l.location); u = [smooth(t0, t0 + .55, i / 60) for i in range(n)]; animate(l, [p + Vector((.17 * v, .02 * v, .11 * math.sin(math.pi * min(1, v * .75)))) for v in u], [Quaternion((0, 1, 0), 1.0 * v) for v in u])
            elif x[1] == "open" and X.get("door"):
                animate(X["door"], None, [Quaternion((0, 0, 1), -1.95 * smooth(t0 + .25, t0 + .95, i / 60)) for i in range(n)]); animate(X["wheel"], None, [Quaternion((0, 1, 0), 3.4 * smooth(t0, t0 + .35, i / 60)) for i in range(n)])
            elif x[1] == "pull" and X.get("lever"):
                u = [smooth(t0, t0 + .16, i / 60) for i in range(n)]; animate(X["lever"], None, [Quaternion((1, 0, 0), 1.25 * v + .05 * math.sin((i / 60 - t0) * 40) * math.exp(-max(0, i / 60 - t0) * 9) * (v >= 1)) for i, v in enumerate(u)]); curve(X["spark"].data, "energy", 0, [.01 + 70 * (t0 + .04 <= i / 60 < t0 + .34) * abs(math.sin(i * 2.7)) * math.exp(-max(0, i / 60 - t0) * 7) for i in range(n)])
            elif x[1] in ("tie", "untie") and X.get("bow"):
                on = [smooth(t0, t0 + .45, i / 60) if x[1] == "tie" else 1 - smooth(t0, t0 + .28, i / 60) for i in range(n)]; animate(X["bow"], None, [Quaternion((0, 0, 1), .9 * (1 - v)) for v in on], [(max(.0001, v), max(.0001, v), max(.0001, v)) for v in on]); animate(X["ends"], None, None, [(1.0 + .25 * (1 - v), 1.0 + .3 * (1 - v), 1.0) for v in on])
            elif x[1] == "grow" and X.get("grow"):                              # its parts come one after the other
                T = x[2] if len(x) > 2 else 2.0
                for o, a in X["grow"]:
                    u = [clamp((i / 60 - t0 - a * T) / .45) for i in range(n)]; animate(o, None, None, [max(.0001, 1 - math.exp(-6 * v) * math.cos(8 * v) if 0 < v < 1 else v) * X.get("k", 1.0) for v in u])
            elif x[1] == "out":
                for f in X.get("flames", []):
                    if f.type == "LIGHT":
                        e = f.data.energy; curve(f.data, "energy", 0, [e * (1 - smooth(t0, t0 + .15, i / 60)) + .001 for i in range(n)])
                    else:
                        animate(f, None, None, [max(.0001, 1 - smooth(t0, t0 + .15, i / 60)) * (1 + .10 * math.sin(i * .9)) for i in range(n)])
        for m, h in enumerate(X.get("hands", [])):
            sp = self.spec.get("speed", 1.0); animate(h, None, [Quaternion((0, 1, 0), .8 + m * 2.1 + (i / 60) * sp * (.10 if m == 0 else 1.2)) for i in range(n)])
        for h in X.get("reels", []):
            animate(h, None, [Quaternion((0, 0, 1), -i / 60 * 2.4) for i in range(n)])


class Scene:
    def __init__(self, k):
        self.k = k; self.f, self.s = adat.of(k); self.n = n = adat.frames(self.s); s = self.s; REPORT.clear(); REPORT.update(shot=k, notes=[], faces={}, hands=[]); self.P = places.make(s["place"], n, **s.get("opts", {}), **({"agyban": True} if any(c.get("seat") in ("bed", "bed_left", "bed_right") for c in s.get("cast", [])) else {})); self.info = places.PLACES[s["place"]]; self.zero = self.P.ground or (lambda x, y, z=self.P.o.z: z); self.roles, self.things = {}, {}
        for c in s.get("cast", []):
            self.person(c)
        for h in s.get("things", []):
            self.things[h["id"]] = Piece(h, self)
        for r in self.roles.values():
            r.body()
        [t.ways() for t in self.things.values()]
        for r in self.roles.values():
            r.gaze(self.find); r.a.bake(dry=True)
        [t.ways() for t in self.things.values()]; [t.hands() for t in self.things.values()]
        for r in self.roles.values():
            r.wants(self.roles)
        if any([r.stretch() for r in self.roles.values()]):                       # somebody bends: the bodies once more, then the things they hold
            for r in self.roles.values():
                r.body()
            for r in self.roles.values():
                r.gaze(self.find); r.a.bake(dry=True)
            [t.ways() for t in self.things.values()]
        for r in self.roles.values():
            r.arms()
        for r in self.roles.values():
            r.finish()
        [t.show() for t in self.things.values()]; [self.extra(c) for c in s.get("cast", [])]; self.eye(); self.light(); [self.effect(x) for x in s.get("fx", [])]; self.reach()

    # ---- where things are
    def pt(self, v, i=None):
        if isinstance(v, str):
            if v in self.P.move:                                               # a point that moves by itself: the top of a heap that grows
                return self.P.at(self.P.move[v](int(clamp(self.n - 1 if i is None else i, 0, self.n - 1))))
            m = self.info["marks"].get(v); return self.P.at(m if m is not None else self.info["seats"][v][:3])
        v = list(v) + [0] * (3 - len(v)); return self.P.at(v)

    def find(self, who, i):
        """a point to look at"""
        if who in self.roles:
            r = self.roles[who]; return r.H0[i] + Vector((0, 0, .02 * r.k))
        if who in self.things:
            return self.things[who].centre(i)
        if who == "camera":
            return self.P.o + Vector((0, -3.6, 1.35))
        return self.pt(who)

    def person(self, c):
        q = adat.look_of(self.f, self.s, c); n = self.n; seat = self.info["seats"].get(c.get("seat")); face = c.get("face"); pose = c.get("pose"); held = any(p[1] not in ("on", "drop", "pin") and len(p) > 2 and p[2] == c["who"] for h in self.s.get("things", []) for p in h.get("path", []))
        if seat:
            p = self.P.at(seat[:3]); h, face = seat[2] + c.get("up", 0), seat[3] if face is None else face; nm = c["seat"]; pose = pose or ("boss" if self.s["place"] == "dolgozo" else "edge" if nm.startswith("edge_") else "floor" if nm.startswith("blanket") else "bed" if nm in ("bed", "bed_left", "bed_right") else "sit")
        else:
            p = self.pt(c["at"]); h, pose = c.get("height", .46), pose or "stand"
        grip = c.get("grip") or ("hold" if held or any(o[1] in ("touch", "hug", "hold_hands", "reach", "write", "tie") for o in c.get("do", [])) else "relaxed"); grip = (grip, grip) if isinstance(grip, str) else tuple(grip)
        r = Role(n, c["who"], q["look"], at=(p.x, p.y), face=face or 0.0, pose=pose, seat=h, scale=c.get("scale") or q.get("scale"), grip=grip, ground=self.zero, legs=c.get("legs", 0.0)); r.spec = c; r.camera = None if c.get("profile") else math.radians(self.s.get("camera", {}).get("from", 0)); self.roles[c["who"]] = r; do = []
        for o in c.get("do", []):
            o = list(o)
            if o[1] == "walk":
                w = o[2] if isinstance(o[2], list) and o[2] and isinstance(o[2][0], (list, str)) else [o[2]]; o[2] = [tuple(self.pt(v))[:2] for v in w]
            elif o[1] == "look" and isinstance(o[2], (list, tuple)):
                o[2] = tuple(o[2])
            elif o[1] in ("reach", "write"):
                if isinstance(o[2], list) or o[2] in self.info["marks"]:
                    o[2] = tuple(self.pt(o[2]))
                else:
                    r.later = getattr(r, "later", []) + [o]; continue
            do.append(o)
        r.play(do)
        for o in getattr(r, "later", []):                                      # reach for a thing: the hand follows it
            r.tasks[o[3] if len(o) > 3 else "R"].append((o[0], .35, lambda i, x=o[2]: self.things[x].centre(i)))

    def extra(self, c):
        """cigar, cane and other small company of a person"""
        r = self.roles[c["who"]]; n = self.n
        if c.get("cigar"):
            s = c["cigar"] if c["cigar"] in ("L", "R") else "R"; g = -1 if s == "R" else 1; tips = F.hold_cigar(n, r.a, s, lambda i: r.yawq(i) @ Vector((g * .55, -.60, .55))); F.cigar_smoke(n, r.a, s, lambda i: tips[i], .0, 9, .55); e = light("POINT", tips[0], 1.2, (1, .3, .06), .02, name="ember"); animate(e, tips)
        if c.get("laces"):                                                     # true: a bow on both shoes, "open": loose ends
            r.a.laces(c["laces"] != "open")
        if self.s["place"] == "dolgozo" and c.get("seat") == "armchair":
            den.cane((.60, -.50, .0), (.10, -.10, .3))
            if not any(h["kind"] == "whisky" for h in self.s.get("things", [])):
                t = den.tumbler(); t.location = (-.70, -.24, .59)

    # ---- camera ------------------------------------------------------------------
    def points(self, i, on, size, right):
        """what has to be in the picture: a list of world points"""
        out = []
        for w in on:
            if w in self.roles:
                r = self.roles[w]; k = r.k; h = r.a.pos["head"][i]; hat = .36 if not any(r.a.look.get(x) for x in ("cap", "peak", "straw", "hat", "bun", "beanie", "nurse")) else .42; out += [h + Vector((0, 0, hat * k)), h + right * .30 * k, h - right * .30 * k]
                c = r.chest(i); g = self.zero(c.x, c.y); out.append(h + Vector((0, 0, -.34 * k)) if size in ("close", "thing") else Vector((h.x, h.y, max(g, c.z - .02))) if size == "medium" else Vector((h.x, h.y, g)))
                if size in ("full", "wide"):
                    out += [r.a.pos["foot" + s][i] for s in "LR" if "foot" + s in r.a.pos]
                for s in "LR":
                    if float(r.a.raw.get("world" + s, [0] * self.n)[i]) > .5 and size != "close":
                        out += [r.a.pos["hand" + s][i] + right * .06, r.a.pos["hand" + s][i] - right * .06]
            elif w in self.things:
                t = self.things[w]; a, b, h = t.t.size; c = t.centre(i); a = max(a, b); hh = h if t.t.flat or t.t.extra.get("centre") else h / 2; out += [c + right * a, c - right * a, c + Vector((0, 0, hh)), c - Vector((0, 0, hh))]
            else:
                p = self.pt(w); out += [p + right * .25, p - right * .25, p + Vector((0, 0, .25)), p]
        return out + ([self.P.o + v for v in self.P.view] if size == "wide" else [])

    def fit(self, get, az, el, lens, room, tight=1.0, fixed=None, floor=.0):
        """distance and aim for which all points are inside "room"; with a fixed place of the camera: the lens instead"""
        d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); right = Vector((math.cos(az), math.sin(az), 0)); pts = get(right); aim = sum(pts, Vector()) / len(pts); D = 2.0; x0, x1, y0, y1 = room
        for _ in range(40):
            if fixed is not None:
                D = (fixed - aim).length; d = (fixed - aim) / D; right = Vector((0, 0, 1)).cross(d).normalized()
            up = d.cross(right).normalized(); hw, hv = 10.125 / lens, 18.0 / lens; q = [(p - aim) for p in pts]; z = [max(.15, D - v.dot(d)) for v in q]; X = [v.dot(right) / w / hw for v, w in zip(q, z)]; Y = [v.dot(up) / w / hv for v, w in zip(q, z)]
            s = max((max(X) - min(X)) / (x1 - x0), (max(Y) - min(Y)) / (y1 - y0), floor / (2 * hv * D) if fixed is None else 0, .05) * tight
            if fixed is None:
                D *= s ** .8
            else:
                lens /= s ** .8
            aim = aim + right * ((max(X) + min(X)) / 2 - (x0 + x1) / 2) * hw * D * .8 + up * (min(Y) - (y0 + .28 * max(0.0, (y1 - y0) - (max(Y) - min(Y))))) * hv * D * .8
        return aim, D, d, lens

    def eye(self):
        c = dict(self.s.get("camera", {})); n = self.n; size = c.get("size", "medium"); on = c.get("on") or list(self.roles) or list(self.things); move = c.get("move", "push"); o = [x[0] for x in self.s.get("over", [])]; top = .245 if {"plate", "count", "title", "end", "big", "strike", "duel"} & set(o) else .195 if "say" in o else SAFE["y0"]
        base = c.get("lens", dict(close=50, medium=38, full=32, wide=28, thing=50)[size]); room = (2 * SAFE["x0"] - 1, 2 * SAFE["x1"] - 1, 1 - 2 * (SAFE["y1"] if size not in ("full", "wide") else SAFE["feet"]), 1 - 2 * top); el = {"low": -.10, "eye": .04, "high": .34, "top": 1.02}.get(c.get("height", "eye"), c.get("height") if isinstance(c.get("height"), (int, float)) else .04)
        if c.get("height") is None and any(self.roles[w].spec.get("seat") in ("bed", "bed_left", "bed_right") for w in on if w in self.roles):
            el = .24
        if self.s["place"] == "asztal":
            el = 1.0 if c.get("height") is None else el
        tight = c.get("loose", dict(close=1.06, medium=1.04, full=1.03, wide=1.03 if self.P.view else 1.45, thing=1.12)[size]); floor = dict(close=1.05, medium=1.35, full=1.7, wide=2.6, thing=.34)[size]; T = [0, n // 4, n // 2, 3 * n // 4, n - 1]; b = self.P.cam; lo, hi = self.P.o + Vector((b[0], b[2], b[4])), self.P.o + Vector((b[1], b[3], b[5])); box = lambda p: Vector(tuple(clamp(p[j], lo[j], hi[j]) for j in range(3)))
        get = lambda t: (lambda right: [p for i in {max(0, t - 12), t, min(n - 1, t + 12)} for p in self.points(i, on, size, right)])
        if c.get("shoulder"):                                                    # over somebody's shoulder
            r = self.roles[c["shoulder"]]; sg = 1 if c.get("from", 1) >= 0 else -1; P_, L_ = [], []
            for i in range(n):
                h = r.a.pos["head"][i]; t = sum((self.find2(w, i) for w in on), Vector()) / len(on); d = (t - h); d.z = 0; d.normalize(); s = Vector((d.y, -d.x, 0)) * sg; P_.append(h - d * (.62 + .10 * c.get("far", 0)) * r.k + s * .34 * r.k + Vector((0, 0, .20 * r.k)) - d * .10 * (1 - i / n)); L_.append(t.lerp(h, .10))
            lens = c.get("lens", 34); foc = [self.find2(on[0], i) for i in range(n)]; F.shoot(F.path([(i / 60, P_[i]) for i in range(0, n, max(1, n // 6))] + [((n - 1) / 60, P_[-1])], n), F.path([(i / 60, L_[i]) for i in range(0, n, max(1, n // 6))] + [((n - 1) / 60, L_[-1])], n), lens, foc, c.get("stop", 3.2)); REPORT.update(lens=lens, size=size, on=on, move="shoulder"); self.watch(on, T); return
        a0 = math.radians(c.get("from", 0)); best = None; fixed = "from" in c and c.get("free") is False; dep = None; tries = [0] if fixed or self.s["place"] == "asztal" else [0, 9, -9, 18, -18, 27, -27, 38, -38]; plans = []
        for da in tries:
            a = a0 + math.radians(da); K = []
            for t in T:
                aim, D, d, _ = self.fit(get(t), a, el, base, room, tight, None, floor); K.append((aim, D, d))
            D = max(k[1] for k in K); plans.append((da, a, [(aim, box(aim + d * D)) for aim, _, d in K], D))
        bad = {j: 0.0 for j in range(len(plans))}; vis = [w for w in on if w in self.roles]
        for t in (T[1], T[3]):                                                   # who hides behind what?
            bpy.context.scene.frame_set(t); dep = bpy.context.evaluated_depsgraph_get()
            for j, (da, a, K, D) in enumerate(plans):
                p = K[T.index(t)][1]
                for w in on:
                    b_ = self.covered(dep, p, w, t)[0]; bad[j] += (5.0 if w in self.roles else 3.0) * b_ + (1.2 if b_ > 0 else 0)
                for w in vis:
                    v = self.faces(w, p, t); bad[j] += 0 if v > .25 else 1.6 if v > -.1 else 3.0
        for j, (da, a, K, D) in enumerate(plans):
            q = K[2]; miss = max(0.0, 1 - (q[1] - q[0]).length / D); bad[j] += abs(da) / 24 + 5 * max(0, miss - .25)
        j = min(bad, key=lambda q: bad[q]); da, a, K, D = plans[j]; keys = []; lens = 999.0
        for t, (aim, p) in zip(T, K):                                           # the walls may have pushed the camera nearer: a wider lens then
            aim, _, _, l = self.fit(get(t), a, el, base, room, tight, p, floor); lens = min(lens, l); keys.append([t, aim, p])
        lens = min(lens, base * 1.25)
        if lens < 21.5:
            REPORT["notes"].append("a kamera nem fer el eleg tavol (lencse %.0f): kisebb meret (close/medium) vagy kevesebb szereplo kell" % lens); lens = 21.5
        amp = c.get("amount", 1.0); still = [q[2].copy() for q in keys]; side = Vector((math.cos(a), math.sin(a), 0))
        for m, q in enumerate(keys):
            u = m / 4 - .5; v = (q[2] - q[1]); far = v.length
            if move in ("push", "pull"):
                w = (.5 - u) if move == "push" else (.5 + u); q[2] = box(q[2] + v.normalized() * far * .15 * w * amp)
            elif move in ("rise", "sink"):
                w = (.5 - u) if move == "rise" else (.5 + u); q[2] = box(q[2] + Vector((0, 0, -.42 * w * amp * min(1, far / 2.5))) + v.normalized() * far * .05 * w)
            elif move in ("orbit", "side"):
                w = u * amp * (1 if c.get("dir", 1) > 0 else -1); q[2] = box(q[2] + side * w * far * (.36 if move == "orbit" else .20)); q[1] = q[1] + (side * w * far * .10 if move == "side" else Vector((0, 0, 0)))
            elif move == "hold":
                q[2] = box(q[2] + v.normalized() * far * .03 * (.5 - u))
        zoom = [min(1.0, ((q[2] - q[1]).length / max(.2, (s - q[1]).length))) for q, s in zip(keys, still)]; lens = max(21.5, lens * min(zoom) if min(zoom) < .985 else lens)
        S = 1.8 if move == "follow" else 1.0; pos = F.path([(t / 60, p) for t, _, p in keys], n); look = F.path([(t / 60, l) for t, l, _ in keys], n); face = [min((self.find2(w, i) for w in on), key=lambda p: (p - pos[i]).length) for i in range(n)]; stop = c.get("stop", dict(close=3.2, medium=4.0, full=5.6, wide=8.0, thing=4.0)[size])
        F.shoot(pos, look, lens, face, stop); REPORT.update(lens=round(lens, 1), size=size, on=on, move=move, turned=da, angle=round(math.degrees(a)), distance=round((keys[2][2] - keys[2][1]).length, 2)); self.watch(on, T)

    def find2(self, w, i):
        """like find, with the finished movement"""
        return self.roles[w].a.pos["head"][i] + Vector((0, 0, .08 * self.roles[w].k)) if w in self.roles else self.find(w, i)

    def owner(self, o):
        while o is not None:
            for w, r in self.roles.items():
                if o.name.startswith(w + "_") or o in (r.a.arm, r.a.head, r.a.chest, *r.a.hand.values(), *r.a.foot.values()):
                    return w
            for w, t in self.things.items():
                if o in t.objects:
                    return w
            o = o.parent
        return None

    def blocked(self, dep, p, w, i):
        k, who = self.covered(dep, p, w, i); return who if k > .34 else None

    def covered(self, dep, p, w, i):
        """(how much of a person or a thing is hidden from the camera, 0..1, by what); the face counts double"""
        s = bpy.context.scene; c = self.find2(w, i)
        if w in self.roles:
            r_ = self.roles[w]; k = r_.k; r = Vector((-(c - p).y, (c - p).x, 0)).normalized(); b = r_.chest(i, (0, 0, .30)); aims = [(c, 2), (c + r * .14 * k, 2), (c - r * .14 * k, 2), (c - Vector((0, 0, .13 * k)), 2), (b, 1), (b + r * .12 * k, 1), (b - r * .12 * k, 1), (r_.chest(i, (0, 0, .05)), 1)]
        else:
            t = self.things[w].t if w in self.things else None; r = Vector((-(c - p).y, (c - p).x, 0)).normalized(); g = .6 * max(t.size[0], t.size[1]) if t else .1; aims = [(c, 2), (c + r * g, 1), (c - r * g, 1)]
        hid, who = 0.0, None
        for a, m in aims:
            d = a - p; left = d.length - (.24 * self.roles[w].k if w in self.roles else .05); d.normalize(); q = p.copy()
            for _ in range(12):
                hit, loc, _, _, o, _ = s.ray_cast(dep, q, d, distance=max(.001, left))
                if not hit:
                    break
                nm = o.name.lower(); own = self.owner(o.original if hasattr(o, "original") else o)
                if own == w or any(x in nm for x in SEE_THROUGH) or (w in self.things and own is not None and own in [x[2] for x in self.things[w].path if len(x) > 2 and isinstance(x[2], str)]) or (own in self.things and any(x[2] == w for x in self.things[own].path)):
                    left -= (loc - q).length + .004; q = loc + d * .004; continue
                hid += m; who = own or o.name; break
        return hid / sum(m for _, m in aims), who

    def faces(self, w, p, i):
        """1 = looks into the lens, 0 = from the side, below 0 = from behind"""
        r = self.roles[w]; h = r.a.out["head"][1][i] @ Vector((0, -1, 0)); d = p - r.a.pos["head"][i]; d.z = h.z = 0; return h.normalized().dot(d.normalized())

    def mask(self, dep, p, w, i):
        """how much of a face is covered by the own hands or by what they hold, 0..1"""
        r = self.roles[w]; c = r.a.pos["head"][i]; k = r.k; s = bpy.context.scene; x = Vector((-(c - p).y, (c - p).x, 0)).normalized(); n = 0; A = (c, c + x * .10 * k, c - x * .10 * k, c + Vector((0, 0, .09 * k)), c - Vector((0, 0, .09 * k)))
        for a in A:
            d = a - p; left = d.length - .02; d.normalize(); q = p.copy()
            for _ in range(8):
                hit, loc, _, _, o, _ = s.ray_cast(dep, q, d, distance=max(.001, left))
                if not hit:
                    break
                o = o.original if hasattr(o, "original") else o
                if any(x in o.name.lower() for x in SEE_THROUGH):
                    left -= (loc - q).length + .004; q = loc + d * .004; continue
                hand = False; m = o
                while m is not None:
                    hand = hand or m in r.a.hand.values(); m = m.parent
                n += hand or self.owner(o) in self.things; break
        return n / len(A)

    def watch(self, on, T):
        """what the finished camera sees: for the checks"""
        for i in T:
            bpy.context.scene.frame_set(i); dep = bpy.context.evaluated_depsgraph_get(); p = F.cam["p"][i]
            for w in on:
                if w in self.things:
                    t = self.things[w]; c = t.centre(i); q = [F.screen(c + v, i) for v in (Vector((0, 0, 0)), (F.cam["l"][i] - p).cross(Vector((0, 0, 1))).normalized() * max(t.t.size[0], t.t.size[1]) / 2)]; REPORT.setdefault("things", {}).setdefault(w, []).append(dict(i=i, x=round(q[0][0]), y=round(q[0][1]), half=round(abs(q[1][0] - q[0][0])), behind=self.blocked(dep, p, w, i)))
            for w in list(self.roles):
                r = self.roles[w]; h = r.a.pos["head"][i]; q = [F.screen(h + v, i) for v in (Vector((0, 0, .36 * r.k)), Vector((0, 0, -.22 * r.k)), Vector((0, 0, 0)))]; wide = abs(F.screen(h + (F.cam["l"][i] - p).cross(Vector((0, 0, 1))).normalized() * .24 * r.k, i)[0] - q[2][0])
                REPORT["faces"].setdefault(w, []).append(dict(i=i, x=round(q[2][0]), top=round(q[0][1]), bottom=round(q[1][1]), half=round(wide), behind=self.blocked(dep, p, w, i) if w in on else None, front=round(self.faces(w, p, i), 2), mask=round(self.mask(dep, p, w, i), 2) if w in on else 0, main=w in on, dist=round(q[2][2], 2)))

    # ---- light, weather, small events ------------------------------------------------------------------
    def light(self):
        on = [w for w in (self.s.get("camera", {}).get("on") or list(self.roles)) if w in self.roles] or list(self.roles); m = self.n // 2
        p = sum((self.roles[w].a.pos["head"][m] for w in on), Vector()) / len(on) - Vector((0, 0, .12)) if on else sum((t.centre(m) for t in self.things.values()), Vector()) / max(1, len(self.things)) if self.things else self.P.at((0, 0, 1.0)); self.mid = p
        if self.P.rig:
            self.P.rig(p)
        c = bpy.data.collections.new("people"); O = [self.owner(o) and o for o in bpy.data.objects if o.type == "MESH"]; [c.objects.link(o) for o in O if o]     # the light on an edge of a figure must not draw patches on walls and floors
        for l in [l for l in bpy.data.objects if l.type == "LIGHT" and l.name.split(".")[0] in ("rim", "rim2", "fill")] if c.objects else []:
            l.light_linking.receiver_collection = c

    def effect(self, x):
        n = self.n; kind, a = x[0], list(x[1:]); O = self.P.o; big = not F.PLAIN
        if kind == "burst":                                                      # ["burst", second, "confetti" | "money" | "paper" | "petals", where, count]
            what = a[1] if len(a) > 1 else "confetti"; at = self.find2(a[2], int(clamp(a[0] * 60, 0, n - 1))) if len(a) > 2 and isinstance(a[2], str) and (a[2] in self.roles or a[2] in self.things) else self.pt(a[2]) if len(a) > 2 else self.mid; props.burst(n, a[0], at + Vector((0, 0, .1)), int(a[3]) if len(a) > 3 else (46 if what == "money" else 90), "money" if what == "money" else "confetti", 5.0 if what != "money" else 5.6, 1.0, 1.0 + self.k % 7, self.zero(at.x, at.y))
            l = light("POINT", at + Vector((0, -.4, .3)), 1, (1.0, .76, .40), .1, name="glowlight", shadow=False); curve(l.data, "energy", 0, [70 * math.exp(-max(0, i / 60 - a[0]) * 3.2) * (i / 60 >= a[0]) + .001 for i in range(n)])
        elif kind == "snow" and big:
            c = self.P.cam; props.snow(n, (tuple(O + Vector((c[0] - 1.2, c[2] - .5, 0))), tuple(O + Vector((c[1] + 1.2, 3.5, 5.0)))), int(420 * (a[0] if a else 1)), .013, .35, .95, 3.0, 2, F.cam["p"], 1.7)
        elif kind == "rain" and big:
            __import__("lake").rain(n, ((O.x - 3.2, O.y - 2.2), (O.x + 3.2, O.y + 6)))
        elif kind in ("leaves", "petals") and big:
            c = self.P.cam; props.leaves(n, (tuple(O + Vector((-3, -1.8, 0))), tuple(O + Vector((3, 3, 3.6)))), int(40 * (a[0] if a else 1)), 2.0, (.45, .16, .02) if kind == "leaves" else (.80, .42, .46), .8)
        elif kind == "dust" and big:
            props.dust(n, (tuple(O + Vector((-1.8, -1.8, .3))), tuple(O + Vector((1.8, 1.6, 2.4)))), 70, .0013)
        elif kind == "fireflies" and big:
            __import__("yard").fireflies(n, (tuple(O + Vector((-2.2, -1.2, .3))), tuple(O + Vector((2.2, 2.5, 2.0)))), 30)
        elif kind == "steam" and big:                                            # ["steam", thing or mark]
            m = props.smoke_mat("steamwhite", (.80, .80, .82), .42, .06, 7.0); it = []
            for j in range(int(n / 60 * 9) + 14):
                t = -1.4 + j / 9; p = self.find2(a[0], int(clamp(t * 60, 0, n - 1))) if a[0] in self.things else self.pt(a[0]); it.append((t, p + Vector((.02 * math.sin(j * 2.1), .02 * math.cos(j * 1.7), .05)), (.03 * math.sin(j), 0, .20), .022, .085, 1.4, .42))
            props.puffs(n, it, m, 3.0)
        elif kind == "breath" and big:                                           # ["breath", who, second]: seen in the cold
            r = self.roles[a[0]]; m = props.smoke_mat("coldbreath", (.80, .84, .90), .42, .05, 6.0); i = int(clamp(a[1] * 60, 0, n - 1)); h = r.a.pos["head"][i]; d = r.a.out["head"][1][i] @ Vector((0, -1, 0)); props.puffs(n, [(a[1] + .030 * j, h + d * .27 * r.k + Vector((0, 0, -.10 * r.k)), d * (.40 + .2 * rnd(j, 1)) + Vector((.08 * (rnd(j, 2) - .5), 0, .10)), .016, .10, 1.1, .40) for j in range(16)], m, 4.0)
        elif kind == "flash":                                                    # ["flash", second, "photo" | "storm"]
            storm = len(a) > 1 and a[1] == "storm"; p = self.P.at((-2.0, 1.5, 3.0)) if storm else Vector(F.cam["p"][0]) + Vector((.3, 0, .3)); l = light("POINT", p, 1, (.72, .82, 1.0), .2, name="glowlight", shadow=False); curve(l.data, "energy", 0, [(420 if storm else 260) * (math.exp(-max(0, i / 60 - a[0]) * (7 if storm else 9)) * (i / 60 >= a[0]) + (.6 * math.exp(-max(0, i / 60 - a[0] - .16) * 8) * (i / 60 >= a[0] + .16) if storm else 0)) + .001 for i in range(n)])
        elif kind == "glow":                                                     # ["glow", thing or person, colour, strength]: light that comes from it
            col = dict(warm=(1.0, .66, .34), cold=(.45, .66, 1.0), gold=(1.0, .72, .24))[a[1] if len(a) > 1 else "warm"]; q = [self.find2(a[0], i) + Vector((0, -.16, .05)) for i in range(n)]; l = light("POINT", q[0], 9 * (a[2] if len(a) > 2 else 1), col, .08, name="glowlight", shadow=False); animate(l, q)
        elif kind == "dark":                                                     # ["dark", from, to, how much is left]: the light goes away
            t0, t1, left = a[0], a[1], a[2] if len(a) > 2 else .25
            for o in list(bpy.data.objects):
                if o.type == "LIGHT" and not (o.data.animation_data and o.data.animation_data.action):
                    e = o.data.energy; curve(o.data, "energy", 0, [e * lerp(1, left, smooth(t0, t1, i / 60)) for i in range(n)])

    def reach(self):
        """does a hand really get to what it should hold?"""
        for w, r in self.roles.items():
            far = 1.42 if any(o[1] == "tie" for o in r.spec.get("do", [])) else 1.18     # bent over a shoe the longer arm does not show
            for s, g in (("L", 1), ("R", -1)):
                W = r.a.raw.get("world" + s)
                if W is None:
                    continue
                for i in range(0, self.n, 10):
                    if W[i] > .95:
                        d = (Vector(r.a.raw["w" + s][i]) - r.chest(i, (g * .168, .01, .40))).length / (.505 * r.k)
                        if d > far:
                            REPORT["hands"].append([w, s, round(i / 60, 2), round(d, 2)])

    def anchors(self):
        out = {w: [p + Vector((0, 0, .36 * r.k)) for p in r.a.pos["head"]] for w, r in self.roles.items()}; out.update({w: [t.centre(i) + Vector((0, 0, t.t.size[2] * (.5 if not t.t.flat else 1))) for i in range(self.n)] for w, t in self.things.items()}); return out


def shot(k):
    return Scene(k).anchors()
