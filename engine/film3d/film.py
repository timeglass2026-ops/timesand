"""film3d.film: "SAME PAY. SAME STREET." - nine shots, each built from nothing by its number.

python film.py --shot 1 --frame 120 --out x.jpg [--w 540 --h 960 --samples 16] [--plain]      one picture
s1.py ... s9.py only build the scene (for motor/vontat.py on the PC)"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix, Quaternion, Vector

import actor
import cars
import city
import den
import look
import props
import town
from actor import Actor
from base import *
from base import MATS
from city import light

HERE = os.path.dirname(os.path.abspath(__file__))
city.FONT = os.path.join(HERE, "fonts", "Limelight-Regular.ttf")
FR = {1: 111, 10: 144, 2: 183, 3: 252, 4: 210, 5: 252, 6: 210, 7: 162, 8: 258, 9: 204, 11: 180}      # pictures per shot, in the order of the film
PLAIN = DRAFT = False
DX = 2.1                                                                      # the door of number 25
cam = {}


def ease(a, b, n, f=lambda u: u * u * (3 - 2 * u)):
    return [Vector(a).lerp(Vector(b), f(i / max(1, n - 1))) for i in range(n)]


def path(keys, n):
    """[(second, point)] -> a soft curve through the points for every frame"""
    ks = [[t, tuple(p)] for t, p in keys]; v = np.array([track(ks, i / 60) for i in range(n)], float)
    return [Vector(p) for p in actor.spring(actor.spring(v, 1.1, 1.0) if len(keys) > 2 else v, 2.4, 1.0)]


def hand_held(p, k=1.0, s=1.0):
    """a camera on somebody's shoulder, only just"""
    return [q + Vector((.012 * noise(i / 60 * .9, s), .008 * noise(i / 60 * .8, s + 3), .012 * noise(i / 60 * 1.1, s + 5))) * k for i, q in enumerate(p)]


def shoot(p, l, lens, focus=None, stop=2.8, roll=None):
    p, l = hand_held(p), hand_held(l, .8, 4.0); d = None
    if focus is not None and not PLAIN:
        d = ([(Vector(f) - a).length for f, a in zip(focus, p)] if isinstance(focus, list) else [(Vector(focus) - a).length for a in p], stop)
    look.camera(p, l, lens, d, roll=roll); cam.update(p=p, l=l, lens=lens)


def screen(pt, i, w=1080, h=1920):
    """where a point of the world is in the picture"""
    q = (cam["l"][i] - cam["p"][i]).to_track_quat("-Z", "Y"); v = q.inverted() @ (Vector(pt) - cam["p"][i]); L = cam["lens"] if isinstance(cam["lens"], (int, float)) else cam["lens"][i]; k = L / 36 * h / max(1e-3, -v.z)
    return (w / 2 + v.x * k, h / 2 - v.y * k, -v.z)


def lamps(H, on=1.0, k=1.0, nums=None, posts=(-3.2, 8.6)):
    """the warm light of the street: lanterns, lamp posts and the cones under them"""
    for n, h in H.items():
        if nums is None or n in nums:
            x, y, z = h.lamp; light("POINT", (x, y, z), 46 * k * on, (1, .60, .27), .07 if not PLAIN else 0, name="lantern"); light("SPOT", (x, y - .02, z - .12), 210 * k * on, (1, .60, .27), .06 if not PLAIN else 0, look=(x, y - .45, 0), spot=94, blend=.75, name="lanterncone")
    for x in posts:
        y = -city.SIDEWALK + .42; light("POINT", (x, y, 4.3), 210 * k * on, (1, .60, .28), .16 if not PLAIN else 0, name="post"); light("SPOT", (x, y, 4.15), 900 * k * on, (1, .60, .28), .14 if not PLAIN else 0, look=(x, y - .2, 0), spot=104, blend=.7, name="postcone")


def windows(H, fn, n=1, hue=None):
    """fn(number, floor, column, second) -> 0..1"""
    for num, h in H.items():
        for o, f, i, *_ in h.windows:
            v = [fn(num, f, i, t / 60) for t in range(n)]
            if max(v) - min(v) < 1e-6:
                o["lit"] = float(v[0])
            else:
                prop(o, "lit", v)
            if hue is not None:
                o["hue"] = hue


def some(num, f, i, share=.45):
    return 1.0 if rnd(num * 3.7 + f * 7.1 + i * 2.3, 1) < share else 0.0


def dusk(k=1.0):
    """the past: gold light under a violet sky"""
    city.sky((.016, .014, .045), (.10, .050, .115), (.46, .18, .085), 1.0 * k, .55, sun=((-.8, .55, .10), (1.0, .42, .12), 1.1))
    light("SUN", (0, 0, 10), 1.15 * k, (1.0, .50, .20), .06 if not PLAIN else 0, look=(6.4, 4.2, 7.6), name="lastsun"); light("AREA", (-7, -15, 8), 420 * k, (.50, .42, 1.0), 6 if not PLAIN else .1, look=(1, 0, 2), name="skyfill", shadow=True)


def cold(k=1.0):
    """hard times: blue night"""
    city.sky((.004, .008, .026), (.012, .026, .070), (.035, .060, .125), 1.0 * k, .5); light("AREA", (-9, -14, 12), 1050 * k, (.36, .52, 1.0), 5 if not PLAIN else .1, look=(1, -2, 1), name="moon")


def rig(at, key=70, rim=150, kc=(1.0, .70, .40), rc=(.52, .42, 1.0), side=1):
    """the figures' own light: a warm soft key from the front, a violet edge from behind"""
    at = Vector(at); t = .02 if PLAIN else 1.0
    light("AREA", at + Vector((-2.3 * side, -3.4, 1.7)), key, kc, .9 * t, look=at, name="key"); light("AREA", at + Vector((2.6 * side, 1.9, 2.1)), rim, rc, .8 * t, look=at + Vector((0, 0, .1)), name="rim"); light("AREA", at + Vector((-2.7 * side, 1.7, 1.9)), rim * .5, (1.0, .62, .30), .6 * t, look=at, name="rim2")


def air(dens, col=(1.0, .80, .62), box=((-30, -17.5, -.3), (30, 3, 14))):
    if not PLAIN and not DRAFT:
        city.haze(dens, col, box)


def fan(n=6):
    """a fan of bank notes"""
    r = empty("fan")
    for i in range(n):
        b = props.bill(r); a = math.radians((i - (n - 1) / 2) * 15); b.rotation_euler = (math.pi / 2, math.pi / 2 + a, 0); b.location = (math.sin(a) * .075, i * .0022, math.cos(a) * .075)
    return r


class Turn:
    """everything built inside is one stage that is set down somewhere else on the street, turned"""

    def __init__(self):
        self.old = {o.name for o in bpy.data.objects}

    def done(self, at, deg, pivot=(DX, -3.98, 0)):
        new = [o for o in bpy.data.objects if o.name not in self.old and o.parent is None]; r = empty("stage", None, at, (0, 0, math.radians(deg))); p = empty("pivot", r, tuple(-Vector(pivot)))
        for o in new:
            o.parent = p
        return r


def main_air(dens=.0042, col=(1.0, .80, .60)):
    if not PLAIN and not DRAFT:
        city.haze(dens, col, ((-24, -19.3, -.3), (72, 1.2, 13)), .45)


def lit_windows(S, on, n=1, late=()):
    """on: {(house, floor, column): 1 or a list per frame}; all the others stay dark"""
    for k, h in S.items():
        for o, f, i, *_ in h.windows:
            v = on.get((k, f, i), 0.0)
            for q in (o, h.cloth.get((f, i))):
                if q is not None:
                    (prop(q, "lit", v) if isinstance(v, list) else q.__setitem__("lit", float(v)))


def evening(k):
    """windows that are warm anyway"""
    return {(a, f, i): 1.0 for a in k for f in range(2) for i in range(4) if rnd(hash(str(a)) % 97 * 0 + (a if isinstance(a, int) else ord(a[-1])) * 1.7 + f * 5.1 + i * 2.3, 1) < .42}


# ------------------------------------------------------------------ 1: same pay, same street
def shot1(n):
    M, S = town.street(); town.sky_dusk(); st = Turn(); z = lambda x, y: 0.0
    g = Actor("grandpa", "grandpa", n, hands=("hold", "relaxed")); g.ground = z
    g.do("x", (0, DX + .62)).do("y", (0, -3.98)).do("yaw", (0, -.16), (1.5, -.16), (1.9, -.34), (2.7, -.34), (3.1, -.06))
    g.do("handL", (0, (.12, -.27, .20)), (.42, (.05, -.27, .24)), (.60, (.05, -.27, .20)), (.80, (.05, -.27, .25)), (1.0, (.05, -.27, .21)), (1.45, (-.03, -.17, .33)), (1.75, (-.03, -.165, .29)), (2.2, (.20, -.13, .06)), (3.4, (.20, -.13, .06)))
    g.do("handR", (0, (-.10, -.24, .14)), (1.05, (-.10, -.24, .14)), (1.45, (-.13, -.20, .24)), (1.75, (-.13, -.18, .22)), (2.1, (-.24, -.06, .02)), (2.75, (-.24, -.06, .02)), (3.12, (-.185, -.30, .73)), (3.55, (-.185, -.31, .715)), (3.95, (-.24, -.12, .20)), (4.25, (-.25, -.05, .03)))
    g.do("head", (0, (0, .16, 0)), (1.2, (0, .20, 0)), (1.55, (0, .05, 0)), (1.95, (-.62, .04, .03)), (2.7, (-.62, .02, .05)), (3.05, (.05, .02, 0)), (3.3, (.05, .20, .03)), (3.6, (.05, -.02, 0)))
    g.do("smile", (0, .1), (2.8, .1), (3.2, 1.0)).do("brow", (0, 0), (2.1, .5), (2.8, .3), (3.1, .8)).do("lean", (0, .02), (3.1, .02), (3.35, .10), (3.7, .0)).do("side", (0, .02), (1.9, -.03), (3.0, .02))
    f = Actor("flash", "flash", n, hands=("hold", "hold")); f.ground = z
    f.do("x", (0, DX - .62)).do("y", (0, -3.98)).do("yaw", (0, .10), (1.7, .10), (2.1, -.05), (3.0, .22))
    f.do("handL", (0, (.09, -.27, .22)), (.5, (.12, -.27, .17)), (1.6, (.15, -.25, .13)), (2.1, (.26, -.16, .10)), (3.9, (.26, -.14, .06)))
    f.do("handR", (0, (.02, -.29, .28)), (.12, (.02, -.29, .26)), (.42, (-.20, -.31, .52)), (.80, (-.27, -.30, .52)), (1.02, (-.21, -.33, .50)), (1.25, (-.23, -.32, .52)), (1.6, (-.36, -.17, .80)), (1.82, (-.29, -.18, .84)), (2.04, (-.40, -.16, .80)), (2.26, (-.30, -.18, .84)), (2.55, (-.07, -.24, .31)), (2.75, (-.12, -.29, .33)), (2.95, (-.07, -.235, .30)), (3.15, (-.12, -.29, .33)), (3.35, (-.07, -.235, .30)), (4.2, (-.08, -.25, .30)))
    f.do("head", (0, (0, .18, 0)), (.4, (.12, .05, 0)), (.85, (0, .10, -.05)), (1.25, (0, .06, -.05)), (1.6, (0, -.14, .10)), (2.3, (0, -.10, -.08)), (2.6, (.45, .02, .06)), (3.3, (.40, .0, .10)), (3.6, (.05, -.03, .10)))
    f.do("grin", (0, .5), (.35, 1.0), (.82, .3), (.95, 0.0), (1.22, 0.0), (1.45, 1.1)).do("oh", (.80, 0.0), (.95, .55), (1.2, .55), (1.35, 0.0)).do("lid", (.8, 0.0), (.95, 1.0), (1.22, 1.0), (1.36, 0.0)).do("brow", (0, .3), (.4, 1.0), (1.5, .8), (2.4, .4), (2.6, 1.0), (3.6, .5))
    f.do("side", (0, 0.0), (1.5, 0.0), (1.8, .10), (2.2, -.06), (2.6, .0)).do("hip", (0, (0, 0, -.01)), (1.4, (0, 0, -.045)), (1.65, (.02, 0, .012)), (2.05, (-.02, 0, -.02)), (2.4, (0, 0, 0))).do("lean", (0, .04), (1.5, .03), (1.75, -.07), (2.5, -.02))
    g.bake(); f.bake()
    e = props.envelope(cash=False, k=1) if False else props.envelope(); hide = 1.62
    props.carry(e, g, "L", (.0, -.045, .045), lambda i: (.0, .10 * math.sin(i / 60 * 16) * (i < 60), 0), lambda i: 1.0 - smooth(1.36, hide, i / 60))
    e2 = props.envelope(cash=True, name="env2"); props.carry(e2, f, "L", (-.02, -.045, .045), (.0, .06, 0)); b = fan(); props.carry(b, f, "R", (0, -.040, .02), lambda i: (-.05, -.55 * (smooth(.6, .95, i / 60) - smooth(1.25, 1.5, i / 60)) + .16 * math.sin(i / 60 * 15) * (1.5 < i / 60 < 2.4), 0), lambda i: 1.0 if i / 60 > .10 else .001)
    main_air(); (props.dust(n, ((-1, -6.5, .2), (5, -2, 4.5)), 60), props.leaves(n, ((-4, -7, 0), (5, -1.0, 6)), 16, col=(.55, .16, .02), wind=.7)) if not PLAIN else None
    rig(Vector((DX, -4, 1.1)), 60, 110, rc=(.42, .55, 1.0))
    shoot(ease((DX + .10, -9.3, 1.22), (DX + .02, -8.0, 1.40), n, lambda u: 1 - (1 - u) ** 1.7), ease((DX + .10, -4, 1.62), (DX + .04, -4, 1.60), n), 34, (DX, -4.1, 1.3), 3.2); st.done((5.6, -2.55, 0), -81)
    return dict(FLASH=[p + Vector((0, 0, .30)) for p in f.pos["head"]], GRANDPA=[p + Vector((0, 0, .34)) for p in g.pos["head"]])


def seen(o, flags):
    """on and off, frame by frame"""
    curve(o, "hide_render", 0, [0.0 if a else 1.0 for a in flags])


def hops(n, t0, t1, every=.42, high=.20, seed=0.0):
    """jumping for joy: (height, knee bend) for every frame"""
    j, h = [], []
    for i in range(n):
        t = i / 60
        if t < t0 or t > t1:
            j.append(0.0); h.append((0, 0, 0)); continue
        u = ((t - t0) / every) % 1; k = high * (.75 + .35 * rnd(int((t - t0) / every), seed)); a = clamp((u - .26) / .62)
        j.append(k * 4 * a * (1 - a)); h.append((0, 0, -.075 * math.sin(math.pi * clamp(u / .30)) - .05 * math.sin(math.pi * clamp((u - .84) / .16))))
    return j, h


def peeker(h, f, i, n, t0, wave=True, seed=0.0):
    """a neighbour's shadow that pops up in a window"""
    o, _, _, (x, z, w, hh) = next(q for q in h.windows if q[1] == f and q[2] == i); m = flat("shadowman", (.012, .008, .010), .9); r = empty("peek"); q = Mesh()
    q.ball((0, 0, .98), (.17, .15, .18), m); q.loft([[(a * math.cos(t), a * .6 * math.sin(t), zz) for t in [2 * math.pi * k / 18 for k in range(18)]] for zz, a in ((.0, .24), (.55, .23), (.74, .16), (.82, .06))], m); q.obj("body", r); hand = empty("arm", r, (.17, 0, .68)); q = Mesh(); q.cyl((0, 0, 0), (.09, 0, .40), .042, m, 10); q.ball((.09, 0, .43), (.055, .05, .06), m); q.obj("arm", hand)
    loc, qa = [], []
    for k in range(n):
        t = k / 60 - t0; u = 0 if t < 0 else 1 - math.exp(-7 * t) * math.cos(13 * t); loc.append((h.x + x + (.12 if seed % 2 else -.10), .72, z - 1.15 + 1.10 * u + (.05 * abs(math.sin(t * 7)) if t > .5 else 0))); qa.append(Quaternion((0, 1, 0), .35 * math.sin(k / 60 * 13 + seed) if wave else 0))
    animate(r, loc); animate(hand, None, qa)


# ------------------------------------------------------------------ 2: everybody thought it was him
def shot2(n):
    M, S = town.street(skip=(0, 1)); town.sky_dusk(.95); XC, CY, T = 1.0, -6.75, 1.45
    late = {(27, 0, 0): .95, (27, 0, 1): 1.12, (27, 0, 2): 1.30, (27, 0, 3): 1.2, (29, 0, 0): 1.05, (29, 0, 2): 1.35, (29, 1, 1): 1.18, (29, 1, 0): 1.5, (31, 0, 1): 1.4, (25, 0, 3): 1.1, (25, 1, 3): 1.25}; on = evening(["B0", "B1", "B2", "B3", "THEATER", "PHARMACY"]); on.update({k: [smooth(t, t + .08, i / 60) for i in range(n)] for k, t in late.items()}); lit_windows(S, on, n)
    for j, (k, t) in enumerate(list(late.items())[:8]):
        peeker(S[k[0]], k[1], k[2], n, t + .08, True, j)
    c = cars.flash_car("cabrio"); c.shine(1.0, .3, energy=160); xs = [XC + 17.0 * (1 - clamp(i / 60 / T)) ** 2.15 for i in range(n)]; c.drive(xs, y=CY, yaw=math.pi)
    f = Actor("flash", "flash", n, hands=("open", "hold")); f.ground = lambda x, y: .06; up = lambda t: smooth(1.50, 1.86, t)
    f.raw["x"] = [x + .55 - .10 * up(i / 60) for i, x in enumerate(xs)]; f.raw["y"] = [CY - .36 + .16 * up(i / 60) for i in range(n)]
    f.do("yaw", (0, -1.57), (1.45, -1.57), (1.85, -.92), (3.05, -1.12)); f.springs["yaw"] = (3.2, .8)
    f.do("hip", (0, (0, .02, -.24)), (1.42, (0, .02, -.24)), (1.56, (0, -.06, -.28)), (1.86, (0, 0, .46)), (2.02, (0, 0, .36)), (2.25, (0, 0, .425)), (2.5, (.02, 0, .36)), (2.75, (-.02, 0, .425)), (3.05, (0, 0, .39)), f=3.4, z=.7)
    for s, x in (("L", .10), ("R", -.10)):
        f.do("foot" + s, (0, (x, -.50, .02)), (1.50, (x, -.50, .02)), (1.78, (x, .02, .42)))
    f.do("handL", (0, (.12, -.42, .27)), (1.40, (.12, -.42, .27)), (1.72, (.30, -.12, .55)), (1.95, (.34, -.06, .88)), (2.25, (.28, -.06, .92)), (2.5, (.36, -.05, .84)), (2.8, (.29, -.06, .92)))
    f.do("handR", (0, (-.10, -.42, .27)), (.55, (-.10, -.42, .27)), (.85, (-.34, -.10, .74)), (1.05, (-.26, -.12, .80)), (1.25, (-.36, -.10, .76)), (1.5, (-.16, -.40, .30)), (1.90, (-.36, -.06, .90)), (2.2, (-.29, -.06, .94)), (2.5, (-.38, -.05, .84)), (2.8, (-.30, -.06, .93)))
    f.do("head", (0, (-.55, -.02, 0)), (1.3, (-.5, -.05, 0)), (1.7, (0, .10, 0)), (1.95, (0, -.18, .06)), (2.5, (-.25, -.16, -.08)), (3.0, (.2, -.16, .08))).do("grin", (0, 1.0), (3, 1.15)).do("brow", (0, .5), (1.9, 1.1)).do("lean", (0, .02), (1.2, .10), (1.5, -.03), (1.9, -.10)).do("side", (0, 0), (1.9, .06), (2.4, -.07), (2.9, .06))
    f.bake()
    who = [("lady", 1.75, -3.85, 1.0, .10, 0.0), ("worker", 3.05, -3.60, 1.02, .28, 1.0), ("kid", 4.55, -5.55, .70, .0, 2.0), ("driver", 4.35, -3.80, 1.0, .36, 3.0)]
    for j, (lk, x, y, k, d, sd) in enumerate(who):
        a = Actor("n_" + lk, lk, n, scale=k, hands=("open", "open")); a.ground = town.ground_z(); a.do("x", (0, x)).do("y", (0, y)); a.do("yaw", (0, 1.05), (.55, .95), (1.15, -.35), (2.2, -.80)); a.do("head", (0, (.30, 0, 0)), (.6, (.25, 0, 0)), (1.2, (0, .02, 0)), (1.9, (0, -.12, .05 * (-1) ** j)))
        j_, h_ = hops(n, 1.28 + d, 9, .40 + .03 * j, .17, sd); a.raw["jump"], a.raw["hip"] = j_, h_
        s0 = 1.16 + d; a.do("handL", (0, (.25, -.05, .02)), (s0, (.25, -.05, .02)), (s0 + .28, (.33, -.10, .82)), (s0 + .55, (.25, -.10, .92)), (s0 + .82, (.36, -.10, .82)), (s0 + 1.1, (.26, -.10, .92)), (s0 + 1.4, (.35, -.10, .84))); a.do("handR", (0, (-.25, -.05, .02)), (s0 + .05, (-.25, -.05, .02)), (s0 + .33, (-.34, -.10, .80)), (s0 + .6, (-.26, -.10, .93)), (s0 + .87, (-.36, -.10, .82)), (s0 + 1.15, (-.27, -.10, .92)), (s0 + 1.45, (-.35, -.10, .84)))
        a.do("oh", (0, 0), (.6, .8), (1.2, .7), (1.5, 0)).do("grin", (0, 0), (1.25, 0), (1.55, 1.1)).do("brow", (0, .4), (.7, 1.1)); a.bake()
    b = props.burst(n, 1.92, f.pos["handR"][115] + Vector((0, 0, .1)), 34, "money", 4.6, 1.0, 1.0, -.15, 1.5); props.burst(n, 1.90, (2.4, -5.9, 2.0), 90, "confetti", 6.4, 1.05, 5.0, -.15, 1.7)
    props.splash(n, 1.02, (4.6, CY + .85, -.15), 50, dirx=-1.0); main_air(.0036); rig((XC, CY + .2, 1.6), 150, 230, rc=(.42, .55, 1.0), side=1)
    shoot(path([(0, (-7.2, -8.7, .85)), (.75, (-6.2, -8.9, .92)), (1.5, (-4.9, -9.5, 1.40)), (3.05, (-3.9, -9.6, 1.85))], n), path([(0, (9.0, -7.0, 1.45)), (.75, (4.6, -6.8, 1.35)), (1.5, (1.7, -6.5, 1.95)), (3.05, (1.75, -6.35, 2.35))], n), 32, [Vector((x, CY, 1.2)) for x in xs], 4.0)
    return dict(FLASH=[p + Vector((0, 0, .36)) for p in f.pos["head"]])


# ------------------------------------------------------------------ 3: under the bonnet
def wrench():
    m = flat("steel", (.62, .62, .66), .25, 1.0); r = empty("wrench"); q = Mesh(); q.box((0, 0, -.10), (.022, .010, .20), m); q.cyl((0, -.007, -.215), (0, .007, -.215), .030, m, 6); q.cyl((0, -.007, .015), (0, .007, .015), .024, m, 14); q.obj("wrench", r, .003); return r


def shot3(n):
    M, S = town.street(skip=(0, 1, 3)); town.sky_dusk(1.0); lit_windows(S, evening([25, 27, 29, 23])); X, Y = 5.35, -6.65
    c = cars.pickup(hood_open=True); c.drive([X] * n, y=Y); c.hood.rotation_euler = (0, math.radians(-54), 0); BANG = 1.62
    sh = [.012 * math.exp(-5 * max(0, i / 60 - BANG)) * math.sin(i * 1.9) if i / 60 > BANG else .0015 * math.sin(i * 1.3) for i in range(n)]; animate(c.body, [(0, 0, a) for a in sh], [Quaternion((0, 1, 0), a * .4) for a in sh])
    g = Actor("grandpa", "grandpa", n, hands=("hold", "hold")); g.ground = lambda x, y: -.16; EX = X + 1.42; turn = lambda t: math.sin(t * 9.5)
    g.do("x", (0, EX + .10)).do("y", (0, Y + 1.18)).do("yaw", (0, 0.0), (2.55, 0.0), (2.9, .45), (3.5, .40), (3.9, .05))
    g.do("lean", (0, .60), (1.5, .64), (BANG + .10, -.16), (2.0, -.10), (2.12, .20), (2.26, .02), (2.40, .24), (2.56, .02), (3.2, -.02), (3.7, .10)); g.springs["lean"] = (3.0, .62)
    g.do("hip", (0, (0, .04, -.05)), (1.5, (0, .04, -.06)), (BANG + .1, (0, .10, .0)), (2.4, (0, .08, -.02)), (3.2, (0, .04, 0)))
    r = [(t / 10, (-.10 + .035 * turn(t / 10), -.36, .02 + .05 * turn(t / 10 + .2)), "lin") for t in range(0, 16)]
    g.do("handR", *r, (BANG + .14, (-.30, -.26, .55)), (2.0, (-.13, -.30, .52)), (2.14, (-.10, -.24, .60)), (2.42, (-.10, -.24, .60)), (2.75, (-.20, -.26, .30)), (3.3, (-.22, -.20, .14)), (3.75, (-.12, -.38, .06)))
    g.do("handL", (0, (.17, -.40, .02)), (1.5, (.17, -.40, .02)), (BANG + .14, (.30, -.28, .60)), (1.95, (.36, -.30, .66)), (2.10, (.20, -.36, .62)), (2.25, (.38, -.32, .66)), (2.40, (.20, -.36, .62)), (2.6, (.30, -.20, .30)), (3.05, (.24, -.12, .08)), (3.6, (.20, -.36, .02)))
    g.do("head", (0, (0, .28, .04)), (.8, (.05, .30, -.05)), (1.5, (0, .30, .03)), (BANG + .10, (0, -.28, 0)), (2.0, (0, .02, 0)), (2.12, (0, .34, 0)), (2.26, (0, .10, 0)), (2.40, (0, .36, 0)), (2.6, (0, .05, 0)), (2.85, (.60, .0, .04)), (3.25, (.75, -.02, .05)), (3.55, (.10, .06, .0)), (4.1, (0, .14, .02)))
    g.do("oh", (0, 0), (BANG, 0), (BANG + .08, 1), (2.6, .6), (2.8, 0)).do("smile", (0, 0), (3.35, 0), (3.7, 1.0)).do("brow", (0, -.2), (BANG, -.2), (BANG + .08, 1.2), (2.4, .2), (3.2, .5)); g.bake()
    w = wrench(); props.carry(w, g, "R", (.0, -.05, .0), lambda i: (.5, .5 * turn(i / 60) if i / 60 < 1.55 else .2, 0))
    d = props.smoke_mat("sootpuff", (.055, .050, .055), 1.0); l = props.smoke_mat("greypuff", (.30, .28, .29), .85); ex = Vector((EX, Y, .95)); it = []
    for i in range(20):
        a = 2 * math.pi * rnd(i, 3); it.append((BANG + .012 * i, ex + Vector((.12 * math.cos(a), .10 * math.sin(a), 0)), (1.0 * math.cos(a) * rnd(i, 5), .55 * math.sin(a) * rnd(i, 6), .75 + .9 * rnd(i, 7)), .06, .30 + .26 * rnd(i, 8), 1.5 + .9 * rnd(i, 9), .95))
    props.puffs(n, it[:13], d); props.puffs(n, it[13:], l, 2.0); props.puffs(n, [(t * .28, ex + Vector((.1 * math.sin(t * 3), 0, .1)), (.10, 0, .55), .03, .16, 1.5, .45) for t in range(0, 14)], l, 3.0)
    fl = light("POINT", ex + Vector((0, -.1, .15)), 0, (1, .50, .15), .1); curve(fl.data, "energy", 0, [90 * math.exp(-16 * (i / 60 - BANG)) if i / 60 >= BANG else 0 for i in range(n)])
    k = cars.flash_car("cabrio"); k.shine(1.0, .35, energy=120); cx = [EX + .7 + 1.9 * (i / 60 - 3.15) + math.copysign(5.6 * abs(i / 60 - 3.15) ** 2.4, i / 60 - 3.15) for i in range(n)]; KY = -9.55; k.drive(cx, y=KY)
    f = Actor("flash", "flash", n, hands=("hold", "open")); f.ground = lambda x, y: .06; f.raw["x"] = [x - .55 for x in cx]; f.raw["y"] = [KY + .36] * n; f.do("yaw", (0, 1.57)).do("hip", (0, (0, .02, -.24))).do("footL", (0, (.1, -.5, .02))).do("footR", (0, (-.1, -.5, .02))).do("handL", (0, (.08, -.42, .27))); f.do("handR", (0, (-.30, -.14, .70)), (2.6, (-.36, -.12, .74)), (2.8, (-.26, -.12, .80)), (3.0, (-.38, -.12, .74)), (3.2, (-.26, -.12, .80))); f.do("head", (0, (.75, 0, 0)), (4, (1.0, 0, 0))).do("grin", (0, 1.1)); f.bake()
    props.splash(n, 2.72, (EX - 1.6, KY + .9, -.15), 40, 9.0); props.dust(n, ((EX - 3, -9, .3), (EX + 3, -4, 4)), 50) if not PLAIN else None
    main_air(.0045); rig((EX, Y + 1.0, 1.1), 85, 210, rc=(.42, .55, 1.0))
    shoot(path([(0, (EX + 1.95, -12.6, 1.42)), (1.5, (EX + 1.45, -12.1, 1.36)), (2.35, (EX + 1.35, -12.6, 1.42)), (2.95, (EX + 1.15, -14.3, 1.62)), (4.2, (EX + .85, -14.0, 1.60))], n), path([(0, (EX - .35, Y + .65, 1.06)), (1.6, (EX - .25, Y + .75, 1.10)), (2.2, (EX - .15, Y + .85, 1.22)), (4.2, (EX - .05, Y + .95, 1.16))], n), [track([[0, 46], [2.3, 46], [3.0, 38], [4.2, 41]], i / 60) for i in range(n)], (EX, Y + .8, 1.2), 3.2)
    return dict(FLASH=[p + Vector((0, 0, .34)) for p in f.pos["head"]], GRANDPA=[p + Vector((0, 0, .34)) for p in g.pos["head"]])


# ------------------------------------------------------------------ 4: one piece of paper
def signature(k=1.0):
    """a flowing G. and a line of waves, points in the paper's own plane"""
    p = []
    for i in range(70):
        u = i / 69; a = 5.6 * u + .6; p.append((.020 * math.cos(a) * (1 - .2 * u) + .004, .026 * math.sin(a) + .012))
    for i in range(130):
        u = i / 129; p.append((.020 + .120 * u, .009 * math.sin(u * 38) * (1 - .55 * u) * (1.6 if .30 < u < .42 else 1) + .006 * math.sin(u * 9)))
    for i in range(50):
        u = i / 49; p.append((.140 - .150 * u, -.016 - .010 * math.sin(math.pi * u)))
    return [(x * k, y * k) for x, y in p]


def shot4(n):
    M = city.mats(); TZ = .76; wd = city.wood("tablewood", (.17, .070, .028), 1.5, .30, 0); dk = city.wood("darkwood", (.075, .032, .016)); q = Mesh(); q.box((0, 0, TZ - .025), (1.5, .92, .05), wd)
    for a in (-.66, .66):
        for b in (-.38, .38):
            q.box((a, b, TZ / 2 - .03), (.07, .07, TZ - .06), dk)
    q.obj("table", None, .008, 2); wl = city.stone("wallpaper", (.060, .115, .095), .7, .08); r = Mesh(); W0 = 2.15
    for x0, x1, z0, z1 in ((-3, -.30, 0, 3), (.95, 3, 0, 3), (-.30, .95, 0, 1.05), (-.30, .95, 2.35, 3)):
        r.box(((x0 + x1) / 2, W0 + .1, (z0 + z1) / 2), (x1 - x0, .2, z1 - z0), wl)
    r.box((-3, 0, 1.5), (.2, 5, 3), wl); r.box((3, 0, 1.5), (.2, 5, 3), wl); r.box((0, 0, -.05), (6, 6, .1), city.wood("floor", (.12, .055, .025))); r.obj("room"); p = Mesh()
    for i in range(26):
        p.box((-3 + i * .235, W0 - .02, .52), (.225, .03, 1.0), dk)
    p.box((0, W0 - .035, 1.05), (6, .06, .06), dk); p.obj("panel", None, .006)
    fr = Mesh(); fx, fz, fw, fh = .325, 1.70, 1.25, 1.30
    for s in (-1, 1):
        fr.box((fx + s * fw / 2, W0 - .03, fz), (.09, .12, fh + .09), M["curtain"]); fr.box((fx, W0 - .03, fz + s * fh / 2), (fw + .09, .12, .09), M["curtain"])
    fr.box((fx, W0, fz), (fw, .04, .045), M["curtain"]); fr.box((fx, W0, fz), (.035, .04, fh), M["curtain"]); fr.obj("frame", None, .008)
    city.sky((.010, .016, .05), (.035, .045, .13), (.16, .09, .12), 1.6, .5); city.far_city(1.7, 24, 2.0, (.02, .025, .06))
    for i in range(9):
        k = Mesh(); k.box((-1.2 + i * .55, 9, .8 + 1.3 * rnd(i, 1)), (.5, .5, 3.6), flat("nightblock", (.012, .014, .03), .9)); k.obj("block")
    cu = Mesh()
    for s in (-1, 1):
        a, b = fx + s * fw * .56, fx + s * fw * .30; cu.loft([[(lerp(a, b, j / 18), W0 - .13 + .03 * math.sin(j * 1.9), z) for j in range(19)] for z in (2.45, 1.02)], flat("kitchencurtain", (.36, .05, .04), .85), False, False)
    cu.obj("curtains")
    sv = Mesh(); sv.box((-1.35, W0 - .32, .46), (.95, .60, .92), flat("stove", (.62, .60, .55), .3, .1)); sv.box((-1.35, W0 - .32, .93), (.99, .64, .04), flat("stovetop", (.03, .03, .03), .4)); sv.box((-1.35, W0 - .63, .42), (.72, .02, .5), flat("stovetop", (.03, .03, .03), .4)); sv.obj("stove", None, .012); kt = Mesh(); kt.lathe([(.001, 0), (.12, 0), (.135, .05), (.10, .16), (.05, .19), (.001, .20)], flat("kettle", (.45, .03, .025), .2, .3), 28, Matrix.Translation((-1.25, W0 - .35, .95))); kt.cyl((-1.13, W0 - .35, 1.03), (-1.02, W0 - .35, 1.12), .018, flat("kettle", (.45, .03, .025), .2, .3)); kt.obj("kettle")
    L = Mesh(); L.lathe([(.19, 0), (.20, .005), (.07, .15), (.03, .19), (.001, .20)], flat("lampshade", (.040, .13, .085), .3, .2), 36, Matrix.Translation((.03, .10, 1.93))); L.lathe([(.07, .148), (.19, .002)], flat("lampin", (.85, .75, .55), .5), 36, Matrix.Translation((.03, .10, 1.93))); L.cyl((.03, .10, 2.1), (.03, .10, 3.0), .008, M["iron"]); L.obj("lamp"); B = Mesh(); B.ball((.03, .10, 1.98), (.045, .045, .055), glow("lampbulb", (1, .66, .32), 30)); o = B.obj("bulb"); o.visible_shadow = False
    light("SPOT", (.03, .10, 1.96), 62, (1, .66, .34), .05 if not PLAIN else 0, look=(.03, .101, 0), spot=112, blend=.35, name="lampcone"); light("POINT", (.03, .10, 1.90), 5, (1, .62, .30), .05, name="lampglow")
    g = Actor("grandpa", "grandpa", n, hands=("hold", "pen")); g.do("y", (0, .66)).do("hip", (0, (0, .02, -.28)), (2.0, (.02, .02, -.28)), (3.4, (.03, .02, -.28))).do("footL", (0, (.13, -.35, 0))).do("footR", (0, (-.13, -.30, 0)))
    pp = empty("paperrot", None, (-.03, -.035, TZ + .002), (0, 0, math.pi + .10)); pa = props.sheet(.30, .42, props.lines_mat("deed", rows=15, top=.74, gap=.60), .0, "paper", pp); hd = Mesh(); hd.box((0, .165, .0006), (.17, .018, .0008), flat("deedhead", (.05, .04, .06), .7)); hd.box((.0, -.115, .0006), (.20, .0016, .0008), flat("deedhead", (.05, .04, .06), .7)); hd.obj("head", pp)
    se = Mesh(); se.lathe([(.001, .006), (.018, .006), (.026, .003), (.027, .0), ][::-1], flat("seal", (.42, .015, .015), .28, 0, Coat_Weight=.6), 24, Matrix.Translation((-.10, -.165, .001))); se.obj("seal", pp)
    sg = [(-.075 + x, -.103 + y) for x, y in signature()]; cv = bpy.data.curves.new("sign", "CURVE"); cv.dimensions = "3D"; sp = cv.splines.new("POLY"); sp.points.add(len(sg) - 1)
    for a, (x, y) in zip(sp.points, sg):
        a.co = (x, y, .0012, 1)
    cv.bevel_depth = .00125; cv.materials.append(flat("inkblue", (.010, .016, .09), .35)); so = link(bpy.data.objects.new("sign", cv), pp); S0, S1 = .28, 1.92; frac = lambda t: clamp((t - S0) / (S1 - S0)) ** .92; curve(cv, "bevel_factor_end", 0, [frac(i / 60) for i in range(n)])
    Rm = Matrix.Rotation(math.pi + .10, 3, "Z"); ln = [0.0]
    for a, b in zip(sg, sg[1:]):
        ln.append(ln[-1] + math.dist(a, b))

    def tip(t):
        u = frac(t) * ln[-1]; j = min(range(len(ln)), key=lambda k: abs(ln[k] - u)); w = Rm @ Vector((sg[j][0], sg[j][1], 0)); q = Vector((-.03, -.035, TZ + .004)) + w; q.z += .06 * (1 - smooth(.05, S0, t)) + .05 * smooth(S1, S1 + .15, t); q += Vector((-.16, .02, 0)) * smooth(S1 + .1, S1 + .55, t); return q
    dr = Vector((-.42, .40, .80)).normalized(); tips = [tip(i / 60) for i in range(n)]; pen = empty("pen"); q = Mesh(); q.lathe([(.0004, 0), (.0022, .012), (.0045, .022)], M["brass"], 14); q.lathe([(.0045, .022), (.0062, .030), (.0072, .075), (.0072, .205), (.0045, .222), (.0005, .224)], flat("pen", (.010, .010, .014), .12, 0, Coat_Weight=1), 18); q.cyl((0, 0, .074), (0, 0, .080), .0074, M["brass"], 18); q.obj("pen", pen); animate(pen, tips, [dr.to_track_quat("Z", "Y")] * n)
    g.raw["worldR"] = [1.0] * n; g.raw["wR"] = [tuple(p + dr * .118 + Vector((-.028, .056, .028))) for p in tips]
    KX, CX = Vector((.21, .17, TZ + .012)), Vector((.27, -.03, TZ)); hold = lambda p: Vector(p) + Vector((.035, .075, .045)); g.raw["worldL"] = [1.0] * n; g.do("wL", (0, tuple(Vector((.135, .125, TZ + .055)))), (1.80, tuple(Vector((.135, .125, TZ + .055)))), (2.08, tuple(hold(KX + Vector((0, 0, .02))))), (2.20, tuple(hold(KX + Vector((0, 0, .01))))), (2.52, tuple(hold(CX + Vector((0, 0, .335))))), (2.80, tuple(hold(CX + Vector((0, 0, .325))))), (3.15, tuple(Vector((.22, .20, TZ + .10)))), (3.5, tuple(Vector((.17, .16, TZ + .06)))))
    g.do("wristL", (0, (.1, .0, .3)), (1.8, (.1, 0, .3)), (2.2, (0, 0, .0)), (3.5, (0, 0, 0)))
    g.do("lean", (0, .15), (1.9, .16), (2.5, .11), (3.4, .06)).do("head", (0, (-.08, .17, .06)), (1.8, (-.02, .19, .02)), (2.2, (.30, .17, .0)), (2.75, (.32, .15, .03)), (3.1, (.05, -.02, .0)), (3.5, (0, -.05, .02))).do("smile", (0, 0), (2.8, 0), (3.2, 1.0)).do("brow", (0, -.1), (2.9, .5)); g.bake()
    can = props.coffee_can(); can.location = CX; REL = 2.70; wob = [Quaternion((0, 1, 0), .05 * math.exp(-7 * (i / 60 - REL - .17)) * math.sin(38 * (i / 60 - REL - .17)) if i / 60 > REL + .17 else 0) for i in range(n)]; animate(can, None, wob)
    for j, a in enumerate((.4, 2.3, 4.4)):
        k = props.key(can, (21, 29, 23)[j], 1.0); k.location = (.030 * math.cos(a), .030 * math.sin(a), .185); k.rotation_euler = (.45 * math.sin(a), .45 * math.cos(a), a)
    k = props.key(None, 25, 1.15); loc, qk = [], []; sw = 0.0
    for i in range(n):
        t = i / 60; hp = g.pos["handL"][i] + Vector((-.012, -.030, -.030)); lie = Quaternion((1, 0, 0), math.pi / 2); han = Quaternion((0, 1, 0), .30 * math.sin(t * 13) * math.exp(-3.0 * max(0, t - 2.5))); u = smooth(2.20, 2.38, t)
        if t < REL:
            loc.append(tuple(KX.lerp(hp, u))); qk.append(lie.slerp(han, u))
        else:
            d = t - REL; z0 = loc[int(REL * 60) - 1]; loc.append((lerp(z0[0], CX.x, min(1, d * 6)), lerp(z0[1], CX.y, min(1, d * 6)), max(z0[2] - 4.9 * d * d, TZ + .150))); qk.append(han)
    animate(k, loc, qk)
    mg = Mesh(); mg.lathe([(.001, .004), (.036, .004), (.040, .012), (.040, .085), (.036, .085), (.035, .070), (.001, .070)], flat("mug", (.70, .64, .54), .35, 0, Coat_Weight=.4), 30, Matrix.Translation((-.43, .02, TZ))); mg.lathe([(.035, .072), (.001, .072)], flat("coffee", (.030, .012, .005), .1), 24, Matrix.Translation((-.43, .02, TZ))); mg.pipe([(-.47, .02, TZ + .070), (-.500, .02, TZ + .060), (-.500, .02, TZ + .034), (-.47, .02, TZ + .022)], .006, flat("mug", (.70, .64, .54), .35, 0, Coat_Weight=.4), 8); mg.obj("mug")
    st = props.smoke_mat("steam", (.75, .70, .66), .30, .05); props.puffs(n, [(j * .22 - .9, (-.43, .02, TZ + .09), (.03 * math.sin(j), .01, .16), .012, .050, 1.5, .5) for j in range(20)], st)
    props.dust(n, ((-.8, .0, .8), (.8, 1.6, 1.9)), 45, .0009) if not PLAIN else None
    if not PLAIN and not DRAFT:
        city.haze(.045, (1, .84, .62), ((-2.9, -1.1, .0), (2.9, 2.0, 2.9)), .2)
    light("AREA", (-1.4, -1.3, 1.9), 9, (1, .68, .42), .8 if not PLAIN else .02, look=(0, .5, 1.1), name="key"); light("AREA", (1.6, 1.6, 2.0), 26, (.45, .52, 1.0), .7 if not PLAIN else .02, look=(0, .6, 1.2), name="rim")
    shoot(path([(0, (-.36, -1.34, 1.36)), (1.9, (-.08, -1.22, 1.33)), (2.7, (.14, -1.28, 1.30)), (3.5, (.10, -1.36, 1.28))], n), path([(0, (-.02, .16, .97)), (1.9, (.03, .16, .98)), (2.7, (.12, .18, 1.02)), (3.5, (.09, .22, 1.05))], n), 33, [Vector((-.02, .06, .80)).lerp(Vector((.21, .05, .95)), smooth(1.95, 2.45, i / 60)).lerp(Vector((.02, .45, 1.2)), smooth(2.9, 3.3, i / 60)) for i in range(n)], 4.0)
    return dict(GRANDPA=[p + Vector((0, 0, .34)) for p in g.pos["head"]])


# ------------------------------------------------------------------ 5: twenty years on one street
SPOTS = ((-12.6, -town.WALK + .75, 2.0, 6.0), (12.2, -town.WALK + .75, 3.0, 6.4), (25.5, -town.WALK + .75, 4.0, 6.0), (-6.5, town.FARY + town.WALK - .8, 5.0, 6.2), (9.0, town.FARY + town.WALK - .8, 6.0, 6.6), (27.0, town.FARY + town.WALK - .8, 7.0, 6.2))
SWAPS = [("cabrio", (.85, .42, .05)), ("sedan", (.09, .22, .42)), ("coupe", (.52, .03, .03)), ("cabrio", (.05, .32, .30)), ("sedan", (.62, .56, .44)), ("coupe", (.80, .52, .04)), ("cabrio", (.55, .04, .16)), ("sedan", (.04, .16, .09)), ("coupe", (.10, .30, .62)), ("cabrio", (.62, .62, .64)), ("sedan", (.45, .10, .04)), ("coupe", (.03, .03, .035)), ("cabrio", (.75, .20, .03)), ("sedan", (.35, .08, .30)), ("coupe", (.12, .42, .20)), ("cabrio", (.80, .66, .10)), ("sedan", (.55, .55, .58)), ("cabrio", (.04, .10, .32)), ("sedan", (.72, .34, .20)), ("coupe", (.62, .015, .015))]
BOUGHT = [(25, .55), (27, 1.05), (29, 1.55), (31, 2.05), ("THEATER", 2.45), ("PHARMACY", 2.85), ("FURNITURE", 3.2)]


def swap_time(j):
    return .10 + 3.55 * (j / len(SWAPS)) ** .92


def shot5(n):
    M, S = town.street(trees=False, skip=(0, 1, 3), lamps=.55); year = lambda i: 4 * i / (n - 1) * 1.02 + .30; ph = lambda i: year(i) % 1
    town.seasons(n, lambda i: "green" if .02 <= ph(i) < .36 else "red" if .36 <= ph(i) < .62 else None, SPOTS)
    on = {}
    for k, t in BOUGHT:
        for f in range(2):
            for j in range(4):
                on[(k, f, j)] = [smooth(t + .05 * j + .08 * f, t + .05 * j + .08 * f + .07, i / 60) for i in range(n)]
    lit_windows(S, on, n); town.sky_dusk(.9); town.snow_all([smooth(.62, .70, ph(i)) * (1 - smooth(.93, 1.0, ph(i))) for i in range(n)], n)
    s = light("SUN", (0, 0, 9), 1.0, (1.0, .74, .46), .03, look=(-1, .5, 8), name="yearsun"); q = []; e = []
    for i in range(n):
        a = 2 * math.pi * year(i) * 2; d = Vector((-.55 * math.cos(a), .75, -.42 - .30 * abs(math.sin(a)))); q.append(d.to_track_quat("-Z", "Y")); e.append(1.1 + 1.5 * abs(math.sin(a)))
    animate(s, None, q); curve(s.data, "energy", 0, e)
    CX, CY = -2.4, -5.75; made = {}
    for st in ("cabrio", "sedan", "coupe"):
        c = cars.flash_car(st, SWAPS[0][1], changing=True); c.shine(.7, .3, beams=False); made[st] = c; idx = [max([j for j in range(len(SWAPS)) if swap_time(j) <= i / 60], default=0) for i in range(n)]; vis = [SWAPS[j][0] == st for j in idx]; last = []; cur = next((k for k, (a, b) in enumerate(SWAPS) if a == st), 0)
        for j in idx:
            cur = j if SWAPS[j][0] == st else cur; last.append(cur)
        for o in c.painted:
            [prop(o, nm, [SWAPS[j][1][a] for j in last]) for a, nm in enumerate(("pr", "pg", "pb"))]
        sc = []
        for i in range(n):
            t = i / 60 - swap_time(idx[i]); b = 1 + .16 * math.exp(-9 * max(t, 0)) * math.cos(24 * max(t, 0)); sc.append((b, 2 - b, 2 - b) if vis[i] else (1.0,) * 3)
        animate(c.root, [(CX, CY, -.16)] * n, [Quaternion((0, 0, 1), math.pi)] * n, sc)
        for o in c.root.children_recursive:
            if o.type == "MESH" and o.name.split(".")[0] != "cutter":
                seen(o, vis)
    g = Actor("grandpa", "grandpa", n, hands=("hold", "relaxed")); g.ground = town.ground_z(); p = cars.pickup(); p.root.location = (4.6, CY, -.16); p.root.rotation_euler = (0, 0, math.pi)
    g.do("x", (0, 2.05)).do("y", (0, -5.35)).do("yaw", (0, -1.05)).do("side", (0, -.10)).do("handL", (0, (.02, -.21, .30))).do("handR", (0, (-.06, -.19, .26))).do("head", (0, (0, .02, 0)), (1.4, (.1, .04, 0)), (1.8, (-.35, .02, .03)), (2.4, (-.3, .0, .0)), (3.2, (0, -.03, 0)), (3.6, (.0, .12, 0)), (4, (0, 0, 0))).do("smile", (0, .2), (4, 1.0)); g.bake()
    f = Actor("flash", "flash", n, hands=("open", "open")); f.ground = town.ground_z(); f.do("x", (0, -3.3)).do("y", (0, -4.15)).do("yaw", (0, -.95)); hp = [0.0] * n
    for j in range(len(SWAPS)):
        for i in range(n):
            u = (i / 60 - swap_time(j)) / .20; hp[i] = max(hp[i], .13 * 4 * u * (1 - u) if 0 < u < 1 else 0)
    f.raw["jump"] = hp; f.do("handL", *[(swap_time(j), ((.30, -.10, .86) if j % 2 else (.36, -.16, .60))) for j in range(len(SWAPS))]).do("handR", *[(swap_time(j), ((-.36, -.16, .60) if j % 2 else (-.30, -.10, .86))) for j in range(len(SWAPS))]).do("grin", (0, 1.1)).do("head", (0, (0, -.1, 0)), (4, (0, -.1, 0))); f.bake()
    main_air(.0045)
    shoot(path([(0, (-9.2, -9.1, 1.75)), (.9, (-10.0, -9.6, 2.5)), (2.4, (-12.6, -10.6, 5.6)), (4.2, (-14.6, -11.4, 8.2))], n), path([(0, (.0, -5.0, 2.0)), (.9, (.6, -5.0, 2.2)), (2.4, (3.0, -4.8, 1.3)), (4.2, (5.0, -4.9, .7))], n), 31, None)
    out = {"H%s" % k: [Vector((S[k].x + (3.0 if k == 25 else 0), -.3, S[k].G + .9))] * n for k, _ in BOUGHT}; out.update(FLASH=[Vector((CX, CY, 1.9))] * n, GRANDPA=[Vector((4.4, CY, 2.2))] * n); return out


# ------------------------------------------------------------------ 6: the winter it all went
def shot6(n):
    M, S = town.street(trees=False, leaves=None, lamps=1.15, skip=(1, 3, 4)); [town.maple(x, y, h, sd, (.1, .1, .1), 0) for x, y, sd, h in SPOTS]; town.sky_winter(); lit_windows(S, evening([23, 25, 27, 29, 31, "THEATER", "B1", "B2", "B3"])); town.snow_all(1.0)
    ty = -12.1; t0 = 7.4; xs = [t0 + 1.25 * (i / 60) + .80 * (i / 60) ** 2 for i in range(n)]; t = cars.tow_truck(); t.shine(1.0, 1.0, energy=200); t.drive(xs, y=ty, bump=1.2)
    c = cars.flash_car("coupe", (.62, .015, .015)); c.shine(0, .0, beams=False); tilt = math.radians(-9); animate(c.root, [(x - 5.15, ty, .10 + .015 * math.sin(x * 3)) for x in xs], [Quaternion((0, 1, 0), tilt) @ Quaternion((0, 0, 1), .018 * math.sin(x * 1.1)) for x in xs])
    for o, i in c.wheels:
        animate(o, None, [Quaternion((0, 1, 0), x / c.wr) for x in xs])
    ch = Mesh(); [ch.cyl((-2.84, s * .02, 2.05), (-2.95, s * .55, .78), .014, M["iron"], 6) for s in (-1, 1)]; ch.obj("chain", t.body); b = light("POINT", (0, 0, 0), 0, (1, .36, .04), .1, name="beacon"); b.parent = t.body; b.location = (-.1, 0, 2.35); curve(b.data, "energy", 0, [170 * max(0, math.sin(i / 60 * 9.0)) ** 3 + 6 for i in range(n)])
    for s in (-1, 1):
        q = light("SPOT", (0, 0, 0), 0, (1, .05, .03), .05, spot=120, name="taillight"); q.parent = t.body; q.location = (-2.4, s * .7, .8); q.rotation_euler = (0, math.radians(90), 0); q.data.energy = 25
    f = Actor("flash", "oldflash", n, hands=("open", "open")); f.ground = lambda x, y: town.ground_z()(x, y) - .022; f.walk(.0, 1.55, [(1.05, -9.05), (1.9, -9.35), (2.75, -9.65)], .50, (.05, .30), .10, .85)
    f.do("handR", (0, (-.20, -.22, .20)), (1.0, (-.22, -.20, .20)), (1.35, (-.22, -.40, .62)), (1.95, (-.24, -.38, .60)), (2.5, (-.25, -.05, .03)), (3.5, (-.24, -.03, .0))); f.do("handL", (0, (.22, -.18, .22)), (1.3, (.24, -.14, .16)), (2.4, (.25, -.04, .02)), (3.5, (.24, -.03, .0)))
    f.do("lean", (0, .16), (1.3, .10), (1.8, .10), (2.6, .13), (3.5, .20)).do("head", (0, (.55, -.02, 0)), (1.3, (.75, .0, 0)), (2.2, (.62, .0, 0)), (2.8, (.25, .30, .04)), (3.5, (.05, .42, .06))).do("oh", (0, .6), (2.1, .5), (2.6, 0)).do("smile", (0, 0), (2.4, 0), (2.9, -1.0)).do("brow", (0, 1.0), (2.2, .8), (2.9, -.6)); f.bake()
    m = props.smoke_mat("coldbreath", (.75, .80, .92), .55, .10, 11.0); it = []
    for k, tt in enumerate((.35, .85, 1.45, 2.05, 2.75)):
        for j in range(5):
            i = int(min(n - 1, (tt + .03 * j) * 60)); h = f.pos["head"][i]; a = f.yaw[i] + (.6 if tt < 2.4 else .2); d = Vector((math.sin(a), -math.cos(a), 0)); it.append((tt + .03 * j, h + d * .30 + Vector((0, 0, -.10)), d * .28 + Vector((.05 * j - .1, 0, .14)), .02, .13 + .02 * j, .95, .26))
    props.puffs(n, it, m, 3.0)
    main_air(.010, (.62, .75, 1.0)); at = Vector((2.4, -9.4, 1.2)); light("AREA", at + Vector((-3.0, -1.6, 1.9)), 55, (.62, .74, 1.0), 1.0, look=at, name="key"); light("AREA", at + Vector((2.6, 1.6, 1.8)), 170, (1.0, .55, .24), .8, look=at, name="rim")
    shoot(path([(0, (-4.4, -11.4, 1.55)), (1.5, (-3.6, -11.2, 1.50)), (3.5, (-1.35, -10.75, 1.52))], n), path([(0, (4.2, -9.6, 1.55)), (1.5, (4.6, -9.9, 1.50)), (3.5, (4.4, -9.75, 1.55))], n), 34, [p.copy() for p in f.pos["chest"]], 3.6); props.snow(n, ((-8, -16, 0), (12, -2, 9)), 820, .0085, .5, 1.25, 3.0, 4, cam["p"], 2.2) if not PLAIN else None
    return dict(FLASH=[p + Vector((0, 0, .34)) for p in f.pos["head"]])


# ------------------------------------------------------------------ 7: a letter to the landlord
def shot7(n):
    M, S = town.street(trees=False, leaves=None, lamps=1.1, skip=(1,), tubs=((-2.9, -.65), (10.6, -.7), (17.6, -.7), (-13, -.7))); [town.maple(x, y, h, sd, (.1, .1, .1), 0) for x, y, sd, h in SPOTS]; town.sky_winter(1.05); lit_windows(S, evening([23, 25, 27, 29, 31, "THEATER", "B1", "B2", "B3"])); town.snow_all(1.0)
    BX, BY, BZ = S[25].flat_x - .86, -.235, 1.38; r = props.letter_box(); r.location = (BX, BY, BZ); FX_, FY = BX + .34, -.96
    f = Actor("flash", "oldflash", n, hands=("open", "hold")); f.ground = lambda x, y: town.ground_z(S[25].flat_x)(x, y) - .012; f.do("x", (0, FX_)).do("y", (0, FY)).do("yaw", (0, math.pi + .50), (1.62, math.pi + .50), (2.0, math.pi + .78)).do("footL", (0, (.09, .02, 0))).do("footR", (0, (-.09, -.03, 0)))
    slot = Vector((BX, BY - .135, BZ + .12)); hold = lambda p: tuple(Vector(p)); f.raw["worldR"] = [smooth(.45, .85, i / 60) * (1 - smooth(1.55, 1.85, i / 60)) for i in range(n)]
    f.do("wR", (0, hold(slot + Vector((.02, -.20, .05)))), (.85, hold(slot + Vector((.02, -.19, .03)))), (1.10, hold(slot + Vector((.02, -.19, .035)))), (1.36, hold(slot + Vector((.02, -.10, .015)))), (1.6, hold(slot + Vector((.02, -.15, .03)))))
    f.do("handR", (0, (-.04, -.30, .28)), (.5, (-.04, -.30, .28)), (1.6, (-.10, -.36, .40)), (2.1, (-.22, -.12, .06)), (2.7, (-.23, -.08, .04))).do("handL", (0, (.06, -.28, .25)), (.7, (.18, -.14, .10)), (1.7, (.18, -.14, .10)), (2.15, (.17, -.26, .27)), (2.7, (.17, -.255, .28)))
    f.do("head", (0, (.12, .26, .02)), (.55, (.05, .18, 0)), (1.3, (.05, .10, 0)), (1.65, (.10, .12, 0)), (2.05, (.18, -.30, .04)), (2.7, (.20, -.36, .04))).do("lean", (0, .10), (1.2, .12), (2.0, -.02), (2.7, -.05)).do("smile", (0, -1.0), (2.7, -.9)).do("brow", (0, -.5), (1.6, -.4), (2.1, .9)); f.bake()
    e = props.envelope(cash=False); P = f.pos["handR"]; loc, q = [], []
    for i in range(n):
        t = i / 60; u = smooth(.45, .85, t); a = Quaternion((0, 0, 1), math.pi) @ Quaternion((1, 0, 0), math.radians(12)); b = Quaternion((0, 0, 1), math.pi) @ Quaternion((1, 0, 0), math.radians(-78)); p = P[i] + Vector((0, .055, .035)); s = slot + Vector((0, .02 + .12 * smooth(1.30, 1.50, t), -.02 * smooth(1.30, 1.5, t))); loc.append(p.lerp(s + Vector((0, -.12, 0)) * (1 - smooth(1.05, 1.36, t)), smooth(.80, 1.05, t))); q.append(a.slerp(b, u))
    animate(e, loc, q, [1.0 if i / 60 < 1.50 else .0001 for i in range(n)])
    m = props.smoke_mat("coldbreath", (.75, .80, .92), .55, .10, 11.0); it = []
    for tt in (.2, 1.0, 1.95):
        for j in range(5):
            i = int((tt + .03 * j) * 60); h = f.pos["head"][i]; it.append((tt + .03 * j, h + Vector((-.17, .27, -.10)), Vector((-.16 - .03 * j, .18, .16)), .02, .11 + .02 * j, .95, .20))
    props.puffs(n, it, m, 3.0)
    main_air(.010, (.70, .80, 1.0)); at = Vector((FX_, FY, 1.35)); light("AREA", at + Vector((-1.5, -1.5, 1.2)), 20, (.60, .72, 1.0), .8, look=at, name="key"); light("AREA", at + Vector((1.9, -.5, 1.5)), 60, (1.0, .58, .26), .6, look=at, name="rim"); light("SPOT", (BX + .35, -1.35, 3.0), 60, (1, .62, .30), .10, look=(BX, -.2, 1.4), spot=50, blend=.8, name="boxlight")
    shoot(path([(0, (BX - 1.72, -1.20, 1.46)), (1.4, (BX - 1.50, -1.14, 1.50)), (2.7, (BX - 1.62, -1.28, 1.30))], n), path([(0, (BX + .22, -.66, 1.36)), (1.4, (BX + .22, -.64, 1.44)), (2.7, (BX + .24, -.74, 1.62))], n), 29, [p.copy() for p in f.pos["head"]], 3.2); props.snow(n, ((-2, -7, 0), (12, -.6, 6)), 520, .0085, .35, 1.1, 5.0, 4, cam["p"], 2.0) if not PLAIN else None
    return dict(FLASH=[p + Vector((0, 0, .34)) for p in f.pos["head"]], BOX=[Vector((BX, BY - .1, BZ))] * n)


# ------------------------------------------------------------------ 9: he still says I should meet the guy
def shot9(n):
    M, S = town.street(trees=False, leaves=None, lamps=.25, skip=(1,)); [town.maple(x, y, h, sd, (.1, .1, .1), 0) for x, y, sd, h in SPOTS]; town.sky_morning(); lit_windows(S, evening([23, 25, 27, 29, 31, "THEATER"])); town.snow_all(1.0); st = Turn(); z = lambda x, y: .0
    f = Actor("flash", "oldflash", n, hands=("open", "open")); f.ground = z; f.do("x", (0, DX - .56)).do("y", (0, -3.98)).do("yaw", (0, .62), (.9, .60), (1.35, .30), (2.4, .45), (3.4, .40))
    pat = [(.45 + .22 * j, (.50, -.10, .50 if j % 2 else .40)) for j in range(4)]
    f.do("handL", (0, (.30, -.24, .34)), (.28, (.46, -.14, .50)), *pat, (1.45, (.46, -.12, .42)), (2.6, (.46, -.12, .42)), (3.0, (.24, -.12, .10))); f.do("handR", (0, (-.24, -.14, .10)), (.7, (-.20, -.36, .34)), (1.1, (-.24, -.38, .40)), (1.45, (-.34, -.22, .74)), (1.75, (-.42, -.14, .88)), (2.05, (-.36, -.16, .82)), (2.35, (-.40, -.14, .86)), (2.8, (-.22, -.32, .30)), (3.4, (-.24, -.16, .12)))
    f.do("head", (0, (.40, .02, 0)), (.6, (.42, .10, .04)), (.85, (.42, -.02, .04)), (1.1, (.40, .08, .04)), (1.5, (-.10, -.10, .06)), (2.2, (.10, -.12, -.05)), (2.7, (.45, .0, .04)), (3.4, (.45, .04, .05))).do("grin", (0, .7), (1.5, 1.15), (3.4, .9)).do("brow", (0, .5), (1.4, 1.1), (2.6, .6)).do("lean", (0, .06), (1.4, -.05), (2.6, .04)).do("side", (0, .03), (1.6, -.05), (2.6, .04)); f.bake()
    g = Actor("grandpa", "oldgrandpa", n, hands=("hold", "relaxed")); g.ground = z; g.do("x", (0, DX + .56)).do("y", (0, -3.98)).do("yaw", (0, -.34), (1.3, -.30), (2.3, -.05), (3.4, .0))
    g.do("handL", (0, (.20, -.30, .13))).do("handR", (0, (-.24, -.06, .03)), (2.3, (-.24, -.06, .03)), (2.65, (-.185, -.30, .72)), (2.95, (-.185, -.31, .705)), (3.3, (-.22, -.16, .30))).do("side", (0, 0), (.45, -.03), (.55, -.05), (.7, -.02), (.98, -.045), (1.2, -.01), (3.4, 0))
    g.do("head", (0, (-.40, .02, 0)), (.9, (-.42, .06, 0)), (1.5, (-.38, .0, .0)), (2.2, (-.10, .04, .0)), (2.6, (.02, .02, 0)), (2.85, (.02, .20, .03)), (3.2, (.02, -.03, .03))).do("smile", (0, .2), (2.1, .3), (2.6, 1.05)).do("brow", (0, .1), (1.6, .5), (2.7, 1.0)); g.bake()
    P = g.pos["handL"][30]; den.cane((P.x + .01, P.y - .03, 0), (0, 0, 0)); m = props.smoke_mat("coldbreath", (.85, .86, .92), .45, .08, 11.0); it = []
    for a, ts in ((f, (.3, .9, 1.55, 2.0)), (g, (2.5, 3.0))):
        for tt in ts:
            for j in range(4):
                i = int(min(n - 1, (tt + .03 * j) * 60)); h = a.pos["head"][i]; y = a.yaw[i] + (.42 if a is f else .0); d = Vector((math.sin(y), -math.cos(y), 0)); it.append((tt + .03 * j, h + d * .36 + Vector((0, 0, -.12)), d * .40 + Vector((0, 0, .10)), .015, .08 + .02 * j, .8, .26))
    props.puffs(n, it, m, 3.0); rig(Vector((DX, -4, 1.1)), 70, 60, kc=(1.0, .80, .58), rc=(1.0, .72, .42))
    shoot(ease((DX - .10, -8.9, 1.34), (DX + .10, -8.0, 1.44), n), ease((DX, -4, 1.62), (DX + .04, -4, 1.62), n), 34, (DX, -4.1, 1.3), 3.2); props.snow(n, ((-3, -10, 0), (8, 6, 7)), 110, .010, .2, .5, 5.0, 2, cam["p"]) if not PLAIN else None; st.done((5.6, -2.55, 0), -81); main_air(.0045, (1.0, .88, .74))
    return dict(FLASH=[p + Vector((0, 0, .30)) for p in f.pos["head"]], GRANDPA=[p + Vector((0, 0, .34)) for p in g.pos["head"]])


# ------------------------------------------------------------------ 10, 8, 11: today, the house by the sea
def boss(n, right="hold", left="hold"):
    """old Grandpa in his red armchair, one leg over the other"""
    g = Actor("grandpa", "oldgrandpa", n, hands=(left, right)); g.do("y", (0, -.19)).do("hip", (0, (0, .02, -.262))).do("lean", (0, -.05)); g.do("footR", (0, (-.11, -.42, 0))).do("kneeR", (0, (-.10, -1, .3))); g.do("footL", (0, (-.17, -.60, .27))).do("toeL", (0, -.10)).do("kneeL", (0, (.55, -1, .5))).do("pitchL", (0, -.25), (.8, -.10), (1.7, -.30), (2.6, -.08), (3.6, -.28), (4.6, -.12)); return g


def den_light(k=1.0):
    light("AREA", (-1.6, -2.4, 2.1), 22 * k, (1, .66, .38), .9 if not PLAIN else .02, look=(0, 0, 1.05), name="key"); light("AREA", (1.5, 1.5, 2.3), 46 * k, (1.0, .56, .28), .7 if not PLAIN else .02, look=(0, 0, 1.2), name="rim"); light("AREA", (1.9, -2.0, 1.5), 12 * k, (.45, .45, 1.0), 1.2 if not PLAIN else .02, look=(0, 0, 1.0), name="fill")
    if not PLAIN and not DRAFT:
        city.haze(.020, (1, .82, .62), ((-3.9, -3.9, .0), (3.9, 2.3, 3.0)), .3)


def cigar_smoke(n, g, s, off, start=0.0, end=9.0, k=.5):
    """a thin thread that rises from the ember and curls"""
    m = props.smoke_mat("cigarsmoke", (.62, .60, .60), .55, .06, 15.0); it = []; t = start
    while t < min(end, n / 60):
        i = int(clamp(t * 60, 0, n - 1)); it.append((t, off(i), (.05 * math.sin(t * 2.3), .02 * math.cos(t * 1.7), .24), .008, .040 + .016 * math.sin(t * 5), 1.9, k * .62)); t += .040
    props.puffs(n, it, m, 5.0)


def exhale(n, g, t0, d=(-.25, -.75, .10), count=34, k=.44):
    m = props.smoke_mat("breath", (.66, .63, .61), .60, .07, 6.0); it = []
    for j in range(count):
        t = t0 + j * .022; i = int(clamp(t * 60, 0, n - 1)); p = g.pos["head"][i] + Vector((0, -.27, -.115)); v = Vector(d) * (.75 + .5 * rnd(j, 1)) + Vector(((rnd(j, 2) - .5) * .22, (rnd(j, 3) - .5) * .15, .05 + .16 * rnd(j, 4))); it.append((t, p, v * .62, .014, .10 + .09 * rnd(j, 5), 1.7 + .7 * rnd(j, 6), k))
    props.puffs(n, it, m, 7.0)


def hold_cigar(n, g, s, aim):
    """the cigar between the fingers; aim(i) = direction of the ember"""
    c = den.cigar(); loc, q = [], []
    for i in range(n):
        d = Vector(aim(i)).normalized(); p = g.pos["hand" + s][i] + Vector((0, -.020, .038)) - d * .030; loc.append(p); q.append(d.to_track_quat("-Y", "Z"))
    animate(c, loc, q, [1.35] * n); return [l + Vector(a) * 0 + (Vector(aim(i)).normalized() * .173) for i, (l, a) in enumerate(zip(loc, loc))]


def shot10(n):
    den.room(n); g = boss(n); g.do("yaw", (0, .10), (2.4, .04)); drag = lambda t: 1 - smooth(.25, .62, t)
    g.do("handR", (0, (-.045, -.335, .555)), (.25, (-.045, -.335, .555)), (.62, (-.26, -.34, .44)), (1.05, (-.38, -.22, .31)), (2.4, (-.385, -.23, .30))); g.do("handL", (0, (.40, -.23, .245)), (2.4, (.40, -.23, .245)))
    g.do("head", (0, (-.10, .10, .03)), (.45, (-.06, -.10, .02)), (1.05, (.0, .0, 0)), (1.55, (.04, .10, .03)), (2.1, (.02, .02, .06))).do("lean", (0, -.02), (.6, -.10), (1.2, .02), (2.2, .07)).do("smile", (0, 0), (1.2, .1), (1.8, 1.0)).do("brow", (0, 0), (1.2, .2), (1.6, 1.0), (2.3, .7)); g.bake()
    tips = hold_cigar(n, g, "R", lambda i: Vector((-.10, -1, -.06)).lerp(Vector((-.55, -.60, .55)), smooth(.25, .75, i / 60))); cigar_smoke(n, g, "R", lambda i: tips[i], .0, 9, .55); exhale(n, g, .46)
    e = light("POINT", tips[0], 1.2, (1, .3, .06), .02, name="ember"); animate(e, tips); den.cane((.60, -.50, .0), (.10, -.10, .3)); t = den.tumbler(); t.location = (-.70, -.24, .59)
    props.dust(n, ((-1.8, -1.6, .3), (1.8, 1.8, 2.6)), 45, .0012) if not PLAIN else None; den_light()
    shoot(ease((.62, -3.55, 1.34), (.30, -2.72, 1.22), n, lambda u: 1 - (1 - u) ** 1.6), ease((-.02, .1, 1.18), (.02, .1, 1.12), n), 33, (0, -.12, 1.15), 2.6)
    return dict(GRANDPA=[p + Vector((0, 0, .34)) for p in g.pos["head"]])


def card(words, w=.25, h=.155):
    """a small card with a hand-written line, front to -y"""
    r = empty("card"); p = props.paper_mat("cardpaper", (.86, .81, .70)); q = Mesh(); q.box((0, 0, 0), (w, .003, h), p); q.obj("card", r, .002, 2, ink=.0025); ft = os.path.join(HERE, "fonts", "CaveatBrush-Regular.ttf")
    for i, l in enumerate(words):
        text(l, .062, flat("handink", (.012, .016, .085), .5), .0004, r, (0, -.0022, (len(words) - 1) * .031 - i * .060), font=ft, bevel=0)
    return r


def ring_of_keys():
    r = empty("ring"); m = flat("ringsteel", (.75, .72, .68), .2, 1.0); q = Mesh(); p = [(.052 * math.cos(a), 0, .052 * math.sin(a) - .052) for a in [2 * math.pi * i / 26 for i in range(27)]]
    for a, b in zip(p, p[1:]):
        q.cyl(a, b, .0030, m, 8, cap=False)
    q.obj("ring", r); ks = []
    for i, num in enumerate(city.NUMS):
        a = math.radians(-90 + (i - 2) * 24); k = props.key(r, num, 1.2, (1.0, .62, .20) if i % 2 == 0 else (.74, .72, .68)); k.location = (.052 * math.cos(a), -.008 * (i % 2) - .003 * abs(i - 2), .052 * math.sin(a) - .052); ks.append((k, (i - 2) * .54))
    return r, ks


def swing_keys(ks, n, push):
    """every key swings by itself; push(i) = sideways acceleration of the ring"""
    for j, (k, rest) in enumerate(ks):
        a = rest; v = 0.0; q = []
        for i in range(n):
            v += (-(a - rest) * (95 + 12 * j) - v * 3.2 - push(i) * (9 + j)) / 60; a += v / 60; q.append(Quaternion((0, 1, 0), a) @ Quaternion((0, 0, 1), .25 * math.sin(j * 2 + i / 60 * 3)))
        animate(k, None, q)


def shot8(n):
    den.room(n); g = boss(n); g.do("yaw", (0, -.22), (1.5, -.24), (4.3, -.20))
    g.do("handL", (0, (.115, -.30, .30)), (1.15, (.115, -.30, .29)), (1.55, (.26, -.26, .18)), (2.95, (.28, -.26, .17)), (3.35, (.10, -.37, .43)), (3.60, (.06, -.375, .47)), (3.75, (.09, -.375, .45)), (3.92, (.05, -.375, .47)), (4.3, (.07, -.375, .455)))
    g.do("handR", (0, (-.085, -.30, .30)), (1.15, (-.085, -.30, .29)), (1.45, (-.16, -.28, .17)), (1.62, (-.16, -.28, .17)), (2.00, (-.20, -.40, .40)), (2.95, (-.20, -.40, .395)), (3.40, (-.33, -.30, .24)), (4.3, (-.34, -.30, .23)))
    g.do("head", (0, (.02, .24, 0)), (.35, (-.07, .24, .0)), (.70, (.07, .25, 0)), (1.0, (-.03, .27, .02)), (1.45, (0, .06, .0)), (1.75, (0, .12, 0)), (2.1, (-.12, .02, .05)), (2.9, (-.10, .03, .05)), (3.3, (.05, .14, 0)), (3.8, (0, -.02, -.05)), (4.3, (0, .0, -.06)))
    g.do("lean", (0, .06), (1.1, .05), (1.5, -.06), (2.1, .05), (3.4, .02), (4.2, .05)).do("smile", (0, 0), (1.8, .1), (2.4, .7), (3.3, .6), (3.75, 1.1)).do("brow", (0, .1), (.7, .7), (1.3, .2), (3.5, .3), (3.8, 1.1)); g.bake()
    l = props.sheet(.17, .23, props.lines_mat("letter", (.80, .78, .74), rows=11, top=.86, gap=.86), .006, "letter"); mid = [(a + b) / 2 for a, b in zip(g.pos["handL"], g.pos["handR"])]; loc, q = [], []
    for i in range(n):
        t = i / 60; u = smooth(1.15, 1.5, t); p = mid[i] + Vector((0, -.012, .070)); w = g.pos["handL"][i] + Vector((.05, -.02, .03)); loc.append(p.lerp(w, u) + Vector((0, 0, -.30)) * smooth(2.7, 3.1, t)); q.append((Quaternion((0, 0, 1), g.yaw[i]) @ Quaternion((1, 0, 0), math.radians(118 + 3 * math.sin(t * 2.1)))).slerp(Quaternion((0, 0, 1), .4) @ Quaternion((1, 0, 0), math.radians(20)), u))
    animate(l, loc, q, [1.0 if i / 60 < 3.0 else .0001 for i in range(n)])
    c = card(["Take", "your time."]); props.carry(c, g, "R", (.03, -.030, .118), lambda i: (-.10, .06, -.42), lambda i: smooth(1.62, 1.72, i / 60) * (1 - smooth(3.20, 3.34, i / 60)), 1.18)
    r, ks = ring_of_keys(); P = g.pos["handL"]; loc = []
    for i in range(n):
        loc.append(P[i] + Vector((-.012, -.045, -.018)))
    animate(r, loc, [Quaternion((0, 0, 1), -.30 + .10 * math.sin(i / 60 * 5)) for i in range(n)], [smooth(3.02, 3.14, i / 60) * 1.25 + .0001 for i in range(n)]); acc = lambda i: 0 if i < 2 or i > n - 3 else (loc[i + 1].x - 2 * loc[i].x + loc[i - 1].x) * 3600 * .35 + (5 * math.sin(i / 60 * 26) if 3.4 < i / 60 < 3.95 else 0); swing_keys(ks, n, acc)
    a = den.cigar(); a.location = (-.83, -.19, .625); a.rotation_euler = (math.radians(-8), 0, .5); cigar_smoke(n, g, "R", lambda i: Vector((-.775, -.30, .645)), -1.8, 9, .5); t = den.tumbler(); t.location = (-.70, -.02, .59); den.cane((.62, -.42, .0), (.10, -.10, .3))
    props.dust(n, ((-1.8, -1.2, .3), (1.8, 1.8, 2.6)), 45, .0012) if not PLAIN else None; den_light(.95)
    shoot(path([(0, (-1.22, -2.10, 1.36)), (1.4, (-1.02, -2.04, 1.33)), (2.9, (-.74, -1.98, 1.30)), (4.3, (-.44, -1.80, 1.26))], n), path([(0, (.10, .0, 1.09)), (1.4, (.08, .0, 1.09)), (2.9, (.02, .0, 1.10)), (4.3, (.04, -.05, 1.10))], n), 34, [Vector((0, -.25, 1.12)).lerp(Vector((.05, -.42, 1.10)), smooth(3.1, 3.5, i / 60)) for i in range(n)], 3.2)
    return dict(GRANDPA=[p + Vector((0, 0, .34)) for p in g.pos["head"]])


def shot11(n):
    den.room(n); g = boss(n, "hold", "hold"); g.do("yaw", (0, -.04), (1.2, .03), (4.5, .0)); laugh = [(1.55 + .13 * j, (.02 if j % 2 else -.035)) for j in range(9)]
    g.do("handR", (0, (-.30, -.30, .26)), (1.9, (-.30, -.30, .27)), (2.45, (-.16, -.44, .55)), (3.0, (-.17, -.45, .54)), (3.45, (-.05, -.33, .50)), (3.95, (-.05, -.33, .515)), (4.5, (-.22, -.34, .33))); g.do("handL", (0, (.37, -.38, .17)), (4.5, (.37, -.38, .17)))
    g.do("head", (0, (.0, .02, .0)), (.6, (.10, .06, .05)), (1.2, (-.04, .02, -.03)), (1.6, (0, -.14, .06)), (2.3, (0, .02, .02)), (2.7, (0, .10, .03)), (3.4, (0, .0, 0)), (3.9, (0, -.12, 0)), (4.5, (0, .02, .02))).do("lean", (0, .02), *laugh, (2.8, .06), (3.6, -.04), (4.5, .0)); g.springs["lean"] = (4.0, .5)
    g.do("smile", (0, .3), (1.3, 1.1), (4.5, 1.0)).do("brow", (0, .1), (.7, .9), (1.6, .9), (2.6, .4), (2.9, 1.0)); g.bake()
    t = den.tumbler(); props.carry(t, g, "R", (.004, -.062, -.050), lambda i: (.55 * smooth(3.35, 3.7, i / 60) * (1 - smooth(4.0, 4.3, i / 60)), 0, 0), None, 1.55, .15)
    P = g.pos["handL"][0]; den.cane((P.x + .015, P.y - .035, .0), (0, 0, .0)); a = den.cigar(); a.location = (-.83, -.19, .625); a.rotation_euler = (math.radians(-8), 0, .5); cigar_smoke(n, g, "R", lambda i: Vector((-.775, -.30, .645)), -1.8, 9, .5); r, ks = ring_of_keys(); r.location = (-.66, -.12, .600); r.rotation_euler = (math.radians(86), 0, .6); [setattr(k, "rotation_euler", (0, s * 1.5, 0)) for k, s in ks]
    props.dust(n, ((-2.4, -1.6, .3), (2.4, 1.8, 2.8)), 60, .0014) if not PLAIN else None; den_light()
    shoot(path([(0, (-.30, -2.35, 1.25)), (1.5, (-.22, -2.45, 1.26)), (2.6, (-.05, -3.0, 1.35)), (4.5, (.05, -3.85, 1.50))], n), path([(0, (.0, .0, 1.16)), (1.5, (.0, .0, 1.16)), (2.6, (.0, .2, 1.18)), (4.5, (.0, .5, 1.24))], n), [track([[0, 36], [1.6, 36], [4.5, 27]], i / 60) for i in range(n)], (0, -.15, 1.1), 3.4)
    return dict(GRANDPA=[p + Vector((0, 0, .34)) for p in g.pos["head"]])



SHOTS = {k: v for k, v in ((i, globals().get("shot%d" % i)) for i in range(1, 12)) if v}


def build(k, w=1080, h=1920, samples=16, plain=False, percent=100):
    global PLAIN
    if k >= 100:                                                              # films written as data: films/*.json
        import adat
        import kit
        FR[k] = adat.frames(adat.of(k)[1]); SHOTS[k] = lambda n: kit.shot(k)
    if k not in SHOTS:                                                        # the other films keep their shots in their own file
        __import__("dad" if k < 31 else "chairs" if k < 41 else "theft" if k < 51 else "fishing")
    PLAIN = plain; city.AO = not plain; MATS.clear(); clear(); s = bpy.context.scene; n = FR[k]; s.render.fps = 60; s.frame_start, s.frame_end = 0, n - 1
    a = SHOTS[k](n) or {}
    look.render(w, h, samples, blur=0 if plain else .5); s.render.resolution_percentage = percent
    if plain:
        s.eevee.use_fast_gi = False; s.eevee.use_raytracing = False
    out = {key: [[round(v, 1) for v in screen(p, i)] for i, p in enumerate(ps)] for key, ps in a.items()}
    if k >= 100:
        out["_"] = kit.REPORT
    return out


if __name__ == "__main__":
    sys.modules["film"] = sys.modules["__main__"]
    q = argparse.ArgumentParser(); q.add_argument("--shot", type=int); q.add_argument("--frame", type=str, default="0"); q.add_argument("--out", default="/tmp/k/f"); q.add_argument("--w", type=int, default=540); q.add_argument("--h", type=int, default=960); q.add_argument("--samples", type=int, default=12); q.add_argument("--plain", action="store_true"); q.add_argument("--anchors"); q.add_argument("--fast", action="store_true"); q.add_argument("--draft", action="store_true")
    a = q.parse_args(); DRAFT = a.draft; A = build(a.shot, a.w, a.h, a.samples, a.plain); s = bpy.context.scene
    if a.anchors:
        json.dump(A, open(a.anchors, "w"))
    if a.draft:                                                              # quick look: no air, few shadows
        s.eevee.use_fast_gi = False; s.eevee.shadow_ray_count = 1; s.eevee.shadow_step_count = 2; s.eevee.use_raytracing = False
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.name.split(".")[0] in ("lantern", "lanterncone", "post", "beam", "rim2", "candle"):
                o.data.use_shadow = False
    if a.fast:
        s.eevee.use_fast_gi = False; s.eevee.volumetric_tile_size = "8"; s.eevee.volumetric_samples = 32
    for f in a.frame.split(",") if a.frame else []:
        s.frame_set(int(f)); s.render.filepath = "%s_%d_%03d%s.jpg" % (a.out, a.shot, int(f), "p" if a.plain else ""); bpy.ops.render.render(write_still=True)
