"""film3d.chairs: "FORTY FEET" - shots 31-38, third film

Nine years long a man buys dinner for his brother's empty chair, in a diner on Main Street. One night snow closes it and he
crosses the road. In the other diner sits the brother, across from an empty chair. (He is in the window from the first second.)"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

import city
import diner
import film as F
import props
import town
from actor import Actor
from base import *
from city import light
from diner import GAP, RED, TABLE, TEAL

FR = {31: 210, 32: 192, 33: 126, 34: 174, 35: 186, 36: 306, 37: 120, 38: 198, 39: 84}


def heads(**kw):
    return {k: [p + Vector((0, 0, .34 * a.k)) for p in a.pos["head"]] for k, a in kw.items()}


def sit(a, side, y=-.62, turn=.30, at=0.0, drop=-.24):
    """in the booth; side -1 = left bench, 1 = right bench; turn = a little towards the camera; at = which diner (y of its glass)"""
    k = 1 if at == 0 else -1; yy = at + y * k; a.do("x", (0, side * .78)).do("y", (0, yy)).do("yaw", (0, -side * (math.pi / 2 - turn * k))); a.do("hip", (0, (0, .02, drop)))
    a.do("footL", (0, (.10, -.36, 0))).do("footR", (0, (-.10, -.30, 0))); return a


def both(n, snow=1.0, mine=1.0, other=1.0, sign="OPEN", sky=.5, near=True, mroom=True):
    """the two diners, the road, the houses beside them, winter over all of it"""
    town.sky_winter(sky); a = diner.ext(RED, (0, 0, 0), 0, mine, sign); b = diner.ext(TEAL, (0, GAP, 0), math.pi, other, "OPEN", 0, ((0, 2),)); diner.road(); diner.neighbours() if near else None; M = city.mats()
    for x, y in ((-4.6, 1.9), (4.9, GAP - 1.9)):
        town.globe_lamp(M, x, y, .8, True, .55)
    town.snow_all(snow) if snow else None
    if mroom:
        diner.inside(RED, a, mine, True)
    diner.inside(TEAL, b, other, not mroom); return a, b


def steam(n, at, k=1.0, seed=2.0, t1=99):
    """what rises from a hot plate"""
    m = props.smoke_mat("steam", (.92, .86, .76), .42 * k, .10, 9.0); it = []
    for j in range(int(n / 60 * 3) + 5):
        t = -1.4 + j / 3
        if t < t1:
            it.append((t, Vector(at) + Vector(((rnd(j, seed) - .5) * .07, (rnd(j, seed + 1) - .5) * .05, .03)), Vector((.012 * math.sin(j), .0, .15)), .020, .085, 1.6, .30 * k))
    props.puffs(n, it, m, seed)


def brother_there(n):
    """the man in the window over the road: he waits too"""
    b = Actor("brother", "brother", n, hands=("hold", "hold")); sit(b, 1, at=GAP, turn=.25); b.do("handL", (0, (.16, -.34, .16))).do("handR", (0, (-.16, -.34, .16))).do("head", (0, (.0, .10, 0)), (n / 120, (.10, .05, .02)), (n / 60, (.0, .14, 0))).do("sad", (0, .3)); b.bake(); d = diner.dish(0); d.location = (.24, GAP + .62, TABLE); e = diner.dish(1); e.location = (-.26, GAP + .62, TABLE); return b


# ------------------------------------------------------------------ 31: dinner for an empty chair
def shot31(n):
    both(n); brother_there(n); Y = -.70; g = Actor("grandpa", "grandpa", n, hands=("open", "hold")); sit(g, 1, turn=.42)
    px = lambda t: track([[0, .20], [.12, .20], [.95, -.27, "inout"], [9, -.27]], t); d = diner.dish(0); animate(d, [(px(i / 60), Y, TABLE + .002) for i in range(n)], [Quaternion((0, 0, 1), .5 * smooth(.1, .95, i / 60)) for i in range(n)]); c = diner.cup(); c2 = diner.cup(); c2.location = (-.18, -.44, TABLE); c.scale = c2.scale = (1.4,) * 3; d.scale = (1.15,) * 3
    g.raw["worldL"] = [1.0] * n; g.raw["wL"] = [tuple(Vector((px(i / 60) + .15, Y + .01, TABLE + .055)).lerp(Vector((.36, Y - .10, TABLE + .05)), smooth(1.05, 1.55, i / 60))) for i in range(n)]
    g.raw["worldR"] = [1.0] * n; cupw = lambda t: Vector((.34, -.36, TABLE + .07)).lerp(Vector((.30, -.52, TABLE + .40)), smooth(1.25, 1.75, t)) + Vector((-.06 * smooth(1.8, 2.0, t) * (1 - smooth(2.05, 2.4, t)), 0, .0)); g.raw["wR"] = [tuple(cupw(i / 60)) for i in range(n)]
    animate(c, [cupw(i / 60) + Vector((-.125, -.03, -.055)) for i in range(n)], [Quaternion((0, 1, 0), -.22 * smooth(1.8, 2.0, i / 60) * (1 - smooth(2.05, 2.4, i / 60))) @ Quaternion((0, 0, 1), .3) for i in range(n)])
    g.do("lean", (0, .10), (.9, .34), (1.5, .10), (2.0, .16), (3.4, .04)).do("head", (0, (.10, .10, 0)), (.9, (.05, .16, .04)), (1.5, (.0, .0, .0)), (2.0, (.0, .16, .05)), (2.7, (-.26, .02, -.04)), (3.4, (-.30, .06, -.05))).do("smile", (0, .2), (1.6, .75), (2.6, .25), (3.4, .0)).do("sad", (0, 0), (2.5, 0), (3.3, .5)).do("brow", (0, .1), (1.9, .6), (3.2, .2)); g.bake()
    steam(n, (-.27, Y, TABLE + .05), 1.0) if not F.PLAIN else None; props.snow(n, ((-6, .6, 0), (6, 11, 6)), 420, .013, .25, .8, 3.0, 2) if not F.PLAIN else None
    F.rig((0, -.6, 1.0), 40, 34, rc=(.55, .70, 1.0)); F.shoot(F.path([(0, (-.16, -3.16, 1.20)), (1.2, (-.10, -3.05, 1.20)), (3.5, (.06, -2.92, 1.18))], n), F.path([(0, (-.0, -.50, 1.10)), (1.2, (.0, -.50, 1.10)), (3.5, (.03, -.40, 1.12))], n), [track([[0, 25], [3.5, 27]], i / 60) for i in range(n)], [Vector((0, -.65, 1)).lerp(Vector((-.4, -.6, 1)), smooth(1.5, 2.5, i / 60)) for i in range(n)], 6.0); return heads(GRANDPA=g)


# ------------------------------------------------------------------ 32: every Sunday, two plates, one went cold
STEP = .355                                                                     # so long lasts one year


def shot32(n):
    k = lambda i: min(8, int(i / 60 / STEP)); u = lambda i: (i / 60 / STEP) % 1; which = lambda i: ("winter", "green", "red", "green", "winter", "red", "green", "red", "winter")[k(i)]
    town.seasons(n, lambda i: {"green": "green", "red": "red"}.get(which(i)), [(-2.6, GAP - 2.0, 3.1, 5.2), (3.4, GAP - 1.9, 5.7, 5.6)]); town.sky_winter(.5); a = diner.ext(RED); b = diner.ext(TEAL, (0, GAP, 0), math.pi, 1.0, "OPEN", 0, ((0, 2),)); diner.road(); diner.neighbours(); town.globe_lamp(city.mats(), -4.6, 1.9, .8, True, .55)
    town.snow_all([1.0 if which(i) == "winter" else 0.0 for i in range(n)], n); diner.inside(RED, a); diner.inside(TEAL, b, 1.0, False); brother_there(n); w = bpy.context.scene.world; bg = next(q for q in w.node_tree.nodes if q.type == "BACKGROUND"); curve(w.node_tree, 'nodes["%s"].inputs[1].default_value' % bg.name, 0, [.35 + 2.6 * max(0, math.sin(math.pi * u(i))) ** 2 for i in range(n)])
    sun = light("AREA", (-7, GAP / 2, 9), 100, (1.0, .78, .52), 5, look=(1, GAP, 1), name="day"); curve(sun.data, "energy", 0, [1500 * max(0, math.sin(math.pi * u(i))) ** 2 + 1 for i in range(n)])
    Y = -.70; plates = [diner.dish((0, 2, 1, 4, 3, 0, 2, 4, 1)[j]) for j in range(9)]; mine = [diner.dish((0, 2, 1, 4, 3, 0, 2, 4, 1)[j]) for j in range(9)]
    for j in range(9):
        for o, x in ((plates[j], -.26), (mine[j], .24)):
            o.scale = (1.15,) * 3; drop = lambda t: .10 * max(0, 1 - (t - j * STEP) / .10) ** 2 if j else 0; animate(o, [(x, Y, TABLE + .002 + (drop(i / 60) if i / 60 >= j * STEP else 0)) for i in range(n)], [Quaternion((0, 0, 1), j * 1.1 + .25 * smooth(j * STEP, j * STEP + .2, i / 60)) for i in range(n)]); curve(o, "hide_render", 0, [0.0 if k(i) == j else 1.0 for i in range(n)])
    c = diner.cup(); c.location = (.40, -.40, TABLE); c2 = diner.cup(); c2.location = (-.18, -.44, TABLE); c.scale = c2.scale = (1.4,) * 3; g = Actor("grandpa", "grandpa", n, hands=("hold", "hold")); sit(g, 1, turn=.42)
    HEAD = ((-.26, .05, -.05), (-.12, .08, .04), (-.55, -.06, .06), (-.10, .04, -.10), (-.34, -.04, .08), (-.16, .10, .04), (-.48, -.02, -.06), (-.24, .03, .08), (-.34, .12, -.05)); HL = ((.30, -.80, .10), (.26, -.84, .08), (.32, -.78, .10), (.40, -.80, .36), (.30, -.80, .08), (.24, -.84, .12), (.30, -.82, .08), (.40, -.78, .38), (.30, -.80, .08)); HR_ = ((.40, -.44, .12), (.28, -.52, .12), (.42, -.42, .30), (.36, -.44, .10), (.26, -.50, .12), (.36, -.44, .10), (.42, -.46, .32), (.34, -.44, .12), (.30, -.50, .10)); LEAN = (.05, .12, .0, .08, .03, .14, .02, .10, .10)
    stair = lambda v: [q for j in range(9) for q in ((j * STEP - .03 if j else 0, v[j]), (j * STEP + STEP - .11, v[j]))]; up = lambda v: [(a, b, TABLE + z - .03) for a, b, z in v]; g.do("head", *stair(HEAD)).do("lean", *stair(LEAN)).do("wL", *stair(up(HL))).do("wR", *stair(up(HR_))); g.raw["worldL"] = g.raw["worldR"] = [1.0] * n; g.do("sad", (0, .3), (3.2, .9)).do("brow", (0, .3), (3.2, .1)); g.bake()
    sn = props.snow(n, ((-6, .6, 0), (6, 11, 6)), 420, .013, .25, 1.6, 3.0, 2) if not F.PLAIN else []; lv = props.leaves(n, ((-5, 1.2, 0), (5, 9, 5)), 70, 2.0, (.50, .15, .02), 1.8)
    for os_, w_ in ((sn or [], "winter"), (lv, "red")):
        [curve(o, "hide_render", 0, [0.0 if which(i) == w_ else 1.0 for i in range(n)]) for o in os_]
    F.rig((0, -.6, 1.0), 40, 34, rc=(.55, .70, 1.0)); F.shoot(F.path([(0, (.06, -2.92, 1.18)), (3.2, (.06, -2.66, 1.16))], n), F.path([(0, (.03, -.40, 1.12)), (3.2, (.05, -.40, 1.08))], n), 27, (-.1, -.65, 1), 6.0); return heads(GRANDPA=g)


# ------------------------------------------------------------------ 33: the chair was for my brother
def shot33(n):
    town.sky_morning(.8); a = diner.ext(RED, (0, 0, 0), 0, .6); b = diner.ext(TEAL, (0, GAP, 0), math.pi, .6); diner.road(); diner.neighbours(); [town.maple(x, y, h, sd, (.060, .130, .024), 2200) for x, y, sd, h in ((-2.6, GAP - 2.0, 3.1, 5.2), (3.4, GAP - 1.9, 5.7, 5.6))]; diner.inside(RED, a, .8); diner.inside(TEAL, b, .6, False); K = .66; H = .30; out = []
    s = diner.shake(); s.scale = (1.4,) * 3; s.location = (0, -.76, TABLE)
    for nm, lk, sd in (("one", "boyone", 1), ("two", "boytwo", -1)):
        g = Actor(nm, lk, n, scale=K, hands=("open", "open")); g.ground = lambda x, y: H; g.do("x", (0, sd * .49)).do("y", (0, -.66)).do("yaw", (0, -sd * (math.pi / 2 - .30))).do("hip", (0, (0, .02, -.10))).do("footL", (0, (.10, .22, .0))).do("footR", (0, (-.10, .22, .0))).do("kneeL", (0, (.10, -1, -.5))).do("kneeR", (0, (-.10, -1, -.5))); q = .5 if sd > 0 else 0
        g.raw["worldL"] = g.raw["worldR"] = [1.0] * n; g.raw["wL"] = [(sd * .27, -.66 + sd * -.16, TABLE + .05)] * n; g.raw["wR"] = [(sd * .27, -.66 + sd * .16, TABLE + .05)] * n
        g.do("lean", (0, .34), (.35, .60), (1.2, .62), (1.55, .10), (2.1, .14)).do("head", (0, (sd * .05, .02, 0)), (.4, (0, -.04, sd * .05)), (.9, (0, -.02, -sd * .06)), (1.55, (sd * .20, -.16, sd * .10)), (2.1, (sd * .15, -.10, -sd * .06))).do("oh", (0, .4), (.3, .9), (1.2, .9), (1.4, 0)).do("grin", (1.3, 0), (1.55, 1.2), (2.1, 1.0)).do("brow", (0, .3), (.8, .8), (1.5, .9)).do("frown", (0, 0), (.6, -.4), (1.3, 0)); g.bake(); out.append(g)
    F.rig((0, -.6, 1.0), 46, 60, kc=(1.0, .76, .48), rc=(1.0, .72, .40)); light("AREA", (1.6, 2.6, 2.6), 240, (1.0, .70, .36), .7, look=(-.2, -.8, .7), name="sunbeam"); F.air(.012, (1.0, .82, .58), ((-3.1, -4.6, .02), (3.1, 0, 2.98))); props.dust(n, ((-1.2, -1.6, .6), (1.2, -.1, 2.0)), 50, .0014) if not F.PLAIN else None
    F.shoot(F.path([(0, (.10, -2.86, 1.12)), (2.1, (-.06, -2.46, 1.12))], n), F.path([(0, (0, -.5, 1.06)), (2.1, (0, -.5, 1.07))], n), 30, (0, -.66, 1), 5.0); return heads(ONE=out[0], TWO=out[1])


# ------------------------------------------------------------------ 34: a four dollar bet
def shot34(n):
    both(n, 0.0, 1.0, 0.0, "OPEN", .35); SL = 1.66; C = Vector((0, -.66, TABLE + .27)); an = lambda t: track([[0, 0], [.25, .10], [.55, -.16], [.85, .12], [1.15, -.12], [SL, .14], [SL + .12, 1.42, "in"], [SL + .22, 1.30], [9, 1.36]], t) + (.018 * math.sin(t * 61) + .02 * math.sin(t * 37) if t < SL else 0); E = Vector((0, -.97, TABLE + .02)); hand = lambda t: E + Vector((-.21 * math.sin(an(t)), 0, .21 * math.cos(an(t)))) + Vector((0, 0, .035))
    g = Actor("grandpa", "grandpa", n, hands=("hold", "hold")); b = Actor("brother", "brother", n, hands=("hold", "hold")); sit(g, 1, -.66, .22); sit(b, -1, -.66, .22); g.do("x", (0, .56)); b.do("x", (0, -.56))
    for a_, sd in ((g, 1), (b, -1)):
        near = "R" if sd > 0 else "L"; far = "L" if sd > 0 else "R"; a_.raw["world" + far] = [1.0] * n; a_.raw["w" + far] = [tuple(hand(i / 60) + Vector((sd * .030, sd * .022, 0))) for i in range(n)]; a_.raw["world" + near] = [1.0] * n; a_.raw["w" + near] = [(sd * .36, -.44, TABLE + .04)] * n; shake = lambda t, s: .03 * math.sin(t * 47 + s) * (t < SL)
        a_.raw["side"] = [shake(i / 60, sd) for i in range(n)]; a_.do("pole" + far, (0, (sd * .1, .15, -1.0))); a_.do("lean", (0, .46), (.5, .56), (SL, .58), (SL + .14, .74 if sd > 0 else .46), (2.5, .16 if sd > 0 else -.06)).do("head", (0, (-sd * .44, .02, 0)), (.6, (-sd * .36, .06, sd * .08)), (SL, (-sd * .44, .08, 0)), (SL + .2, (0, -.10 if sd > 0 else .10, 0)), (2.5, (sd * -.0, -.04, 0) if sd > 0 else (.55, .0, 0)))
        a_.do("grin", (0, .5), (1.2, .9), (SL + .2, 1.0 if sd > 0 else 0)).do("frown", (0, -.5), (1.2, -.9), (SL + .3, -.2 if sd > 0 else -1.0)).do("sad", (SL, 0), (SL + .2, 0 if sd > 0 else .9)).do("brow", (0, .0), (SL + .2, .9 if sd > 0 else -.2)); a_.bake()
    for j in range(4):
        o = diner.dollar(); x, y = ((-.12, -.80), (.05, -.84), (-.03, -.72), (.14, -.78))[j]; v = 1.5 + .5 * rnd(j, 2); loc, qt = [], []
        for i in range(n):
            t = max(0, i / 60 - SL - .12); z = max(0, v * t - 4.2 * t * t); loc.append((x + (.10 * (j - 1.5)) * smooth(0, .6, t), y - .12 * smooth(0, .6, t), TABLE + .004 + .002 * j + z)); qt.append(Quaternion((0, 0, 1), .4 * (j - 1.4) + 1.2 * smooth(0, .7, t)) @ Quaternion((1, .3, 0), 3.0 * z))
        animate(o, loc, qt); o.scale = (1.5,) * 3
    F.rig((0, -.6, 1.0), 46, 50, rc=(1.0, .50, .24)); light("AREA", (0, -2.7, 1.9), 26, (1.0, .70, .44), 1.2, look=(0, -.7, 1.05), name="fill", shadow=False); props.dust(n, ((-1.2, -1.6, .6), (1.2, -.1, 2.0)), 40, .0014) if not F.PLAIN else None
    kick = lambda t: Vector((0, 0, .018 * math.exp(-max(0, t - SL - .12) * 12) * math.sin(max(0, t - SL - .12) * 60))); p = F.path([(0, (.16, -2.95, 1.24)), (1.3, (.06, -2.62, 1.18)), (2.5, (-.05, -2.85, 1.20))], n); F.shoot([q + kick(i / 60) for i, q in enumerate(p)], F.path([(0, (0, -.6, 1.08)), (2.5, (0, -.6, 1.08))], n), 28, (0, -.7, 1), 5.0); return heads(GRANDPA=g, BROTHER=b)


# ------------------------------------------------------------------ 35: snow closed my diner, so I crossed the road
def shot35(n):
    both(n, 1.0, 0.0, 1.0, "CLOSED", .55, True, False); g = Actor("grandpa", "grandpa", n, hands=("relaxed", "relaxed")); z = lambda x, y: -.12 * smooth(2.8, 3.1, y); g.ground = z; g.do("x", (0, 1.86)).do("y", (0, 1.05)).do("yaw", (0, math.pi - .55), (.45, math.pi - .55), (.95, math.pi - .1)); g.walk(.80, 3.4, [(1.86, 1.05), (1.68, 3.0), (1.18, 5.9)], .46, (.25, .05))
    g.do("head", (0, (-.95, -.04, 0)), (.40, (-.95, .04, .0)), (.70, (-.35, .22, .05)), (1.05, (.05, -.06, 0)), (1.6, (0, .08, 0)), (3, (0, .16, 0))).do("lean", (0, .03), (1.2, .16), (3, .20)).do("sad", (0, .6)).do("handR", (0, (-.20, -.36, .36)), (.5, (-.20, -.34, .30)), (1.1, (-.10, -.24, .34)), (3, (-.10, -.24, .34))).do("handL", (0, (.25, -.05, .02)), (1.1, (.10, -.24, .30)), (3, (.10, -.24, .30))); g.bake()
    m = props.smoke_mat("coldbreath", (.85, .86, .92), .45, .08, 11.0); it = []
    for tt in (1.3, 2.0, 2.7):
        for j in range(4):
            i = int(min(n - 1, (tt + .03 * j) * 60)); h = g.pos["head"][i]; y = g.yaw[i]; d = Vector((math.sin(y), -math.cos(y), 0)); it.append((tt + .03 * j, h + d * .34 + Vector((0, 0, -.12)), d * .5 + Vector((.5, 0, .10)), .015, .09 + .02 * j, .8, .30))
    props.puffs(n, it, m, 3.0) if not F.PLAIN else None; cam_ = F.path([(0, (1.05, 6.7, 1.30)), (1.1, (.90, 7.9, 1.22)), (3.0, (.45, 9.9, 1.20))], n); light("AREA", (.4, 8.4, 3.0), 300, (.40, .85, 1.0), 2.2, look=(1.7, 3.5, .9), name="tealwash"); light("AREA", (4.4, 1.6, 2.9), 190, (1.0, .72, .42), 1.0, look=(2.2, 2.0, 1.0), name="lampwash"); F.air(.010, (.70, .80, 1.0), ((-9, -.5, -.3), (9, 13, 7)))
    F.shoot(cam_, F.path([(0, (2.15, 1.0, 1.42)), (1.1, (1.95, 1.9, 1.32)), (3.0, (1.15, 5.2, 1.12))], n), [track([[0, 38], [3, 36]], i / 60) for i in range(n)], [Vector(p) for p in g.pos["head"]], 4.0); props.snow(n, ((-6, .8, -.1), (7, 9.6, 6)), 700, .017, 1.9, 1.7, 3.0, 3, F.cam["p"]) if not F.PLAIN else None; return heads(GRANDPA=g)


# ------------------------------------------------------------------ 36: there he sat
def shot36(n, outside=False):
    both(n, 1.0, 0.0, 1.0, "CLOSED", .5, True, False); G = GAP; bpy.context.view_layer.update(); light("SPOT", (0, G + .62, 2.0), 60, (1, .66, .34), .10, look=(0, G + .62, 0), spot=128, blend=.7, name="pend"); light("AREA", (0, G + 4.0, 2.75), 26, (1, .66, .38), 1.6, look=(0, G + 4.4, 1.2), name="counter", shadow=False)
    b = Actor("brother", "brother", n, hands=("hold", "hold")); sit(b, 1, -.66, -.22 if outside else .30, GAP); SEE = 3.50; fork = lambda t: Vector((.44, G + .86, TABLE + .10)).lerp(Vector((.42, G + .84, TABLE + .34)), max(smooth(.1, .6, t) * (1 - smooth(1.0, 1.5, t)), smooth(2.8, 3.3, t) * (1 - smooth(SEE + .15, SEE + .5, t)))); b.raw["worldL"] = b.raw["worldR"] = [1.0] * n; b.raw["wR"] = [tuple(fork(i / 60)) for i in range(n)]; b.raw["wL"] = [(.40, G + .46, TABLE + .05)] * n
    b.do("lean", (0, .20), (.8, .22), (1.6, .10), (2.9, .20), (SEE + .3, -.04), (5.0, .06)).do("head", (0, (.05, .20, 0)), (1.0, (.05, .18, .02)), (1.6, (-.04, -.02, -.05)), (2.5, (-.04, .02, -.07)), (3.0, (.05, .20, .03)), (SEE, (.05, .16, .03)), (SEE + .18, (.36, -.08, -.04)), (4.4, (.32, .02, .05)), (5.0, (.30, .06, .09))).do("oh", (SEE, 0), (SEE + .2, 1.0), (4.1, .5), (4.4, 0)).do("brow", (0, -.1), (1.6, .4), (2.9, -.1), (SEE + .15, 1.3), (4.4, .5), (5.0, .9)).do("sad", (0, .8), (SEE, .8), (SEE + .2, 0)).do("smile", (4.2, 0), (4.8, .9)).do("eye", (0, (0, -.5)), (1.3, (0, -.4)), (1.6, (0, .1)), (2.6, (0, .0)), (3.0, (0, -.5)), (SEE, (0, -.3)), (SEE + .12, (.3, .1))); b.bake()
    for x, kd in ((.24, 0), (-.28, 0)):
        d = diner.dish(kd); d.location = (x, G + .68, TABLE + .002); d.scale = (1.15,) * 3
    for x in (.16, -.18):
        c = diner.cup(); c.location = (x, G + .42, TABLE); c.scale = (1.4,) * 3
    f = Mesh(); st = diner.CH(); f.cyl((0, 0, 0), (0, 0, .13), .005, st, 8); f.box((0, 0, .150), (.026, .004, .05), st); [f.cyl(((j - 1) * .010, 0, .17), ((j - 1) * .010, 0, .215), .0028, st, 6) for j in range(3)]; o = f.obj("fork"); o.scale = (1.3,) * 3; DR = SEE + .22; loc, qt = [], []
    for i in range(n):
        t = i / 60; p = fork(min(t, DR)) + Vector((-.05, .0, -.06)); u = max(0, t - DR); z = p.z - 4.9 * u * u; loc.append((p.x - .1 * min(u, .28), p.y, max(z, TABLE + .012))); qt.append(Quaternion((0, 1, 0), -.7 - (.87 + .4 * math.exp(-u * 9) * math.sin(u * 50)) * smooth(0, .22, u)))
    animate(o, loc, qt); steam(n, (.24, G + .68, TABLE + .05)) if not F.PLAIN else None; flakes = lambda *lens: props.snow(n, ((-6, 1, 0), (6, 11.6, 6)), 420, .013, .8, 1.1, 3.0, 2, *lens) if not F.PLAIN else None
    F.rig((.2, G + .7, 1.0), 44, 40, rc=(.40, .85, 1.0)); light("AREA", (-2.2, G + 3.2, 2.2), 40, (1.0, .74, .48), .9, look=(.6, G + .7, 1.1), name="key")
    if outside:
        light("AREA", (-.7, G + .12, 2.15), 26, (1.0, .72, .42), .6, look=(.55, G + .66, 1.1), name="facelight").data.specular_factor = 0
        F.shoot(F.path([(0, (-.95, G - 3.5, 1.82)), (1.4, (-.42, G - 2.45, 1.74))], n), F.path([(0, (-.02, G + .5, 1.24)), (1.4, (.0, G + .5, 1.12))], n), 32, (.4, G + .7, 1.1), 5.0); flakes(F.cam["p"], 2.4); return heads(BROTHER=b)
    F.shoot(F.path([(1.1, (-1.85, G + 3.15, 1.56)), (3.0, (-1.35, G + 2.70, 1.40)), (5.0, (-.70, G + 2.00, 1.26))], n), F.path([(1.1, (-.02, G + .62, 1.00)), (3.0, (.02, G + .62, 1.02)), (5.0, (.38, G + .66, 1.12))], n), [track([[1.1, 25], [3.0, 27], [5.0, 32]], i / 60) for i in range(n)], [Vector((.5, G + .7, 1.1))] * n, 5.0); flakes(); return heads(BROTHER=b)


# ------------------------------------------------------------------ 39: the same table, seen from the road, with snow on the glass
def shot39(n):
    return shot36(n, True)


def together(n, turn=.34):
    """both of them in the window with the blue sign"""
    G = GAP; b = Actor("brother", "brother", n, hands=("hold", "open")); sit(b, 1, -.66, turn, GAP); g = Actor("grandpa", "grandpa", n, hands=("open", "hold")); sit(g, -1, -.66, turn, GAP); [a_.do("x", (0, sd * .67)) for a_, sd in ((b, 1), (g, -1))]; return b, g


# ------------------------------------------------------------------ 37: four dollars back
def shot37(n):
    both(n, 1.0, 0.0, 1.0, "CLOSED", .5, True, False); G = GAP; light("SPOT", (0, G + .62, 2.0), 60, (1, .66, .34), .10, look=(0, G + .62, 0), spot=128, blend=.7, name="pend"); b, g = together(n); px = lambda t: track([[0, .20], [.10, .20], [.75, -.03, "inout"], [9, -.03]], t)
    b.raw["worldR"] = b.raw["worldL"] = g.raw["worldL"] = g.raw["worldR"] = [1.0] * n; b.raw["wR"] = [tuple(Vector((px(i / 60) + .10, G + .82, TABLE + .05)).lerp(Vector((.36, G + .84, TABLE + .05)), smooth(.8, 1.2, i / 60))) for i in range(n)]; b.raw["wL"] = [(.40, G + .46, TABLE + .05)] * n; g.raw["wR"] = [(-.40, G + .46, TABLE + .05)] * n; g.raw["wL"] = [tuple(Vector((-.40, G + .86, TABLE + .05)).lerp(Vector((-.24, G + .84, TABLE + .05)), smooth(.75, 1.15, i / 60))) for i in range(n)]
    ha = lambda t0, s: [(t0 + j * .16, s * (.10 if j % 2 else -.06)) for j in range(9)]
    for a_, sd in ((b, 1), (g, -1)):
        a_.do("lean", (0, .20), (.8, .22), *ha(1.0, 1)).do("head", (0, (0, .14, 0)), (.8, (0, .10, 0)), (1.15, (sd * .12, -.20, sd * .10)), (1.6, (sd * .05, -.06, -sd * .08)), (2.2, (sd * .10, -.16, sd * .06))).do("smile", (0, .5), (.9, 1.0)).do("grin", (.8, 0), (1.05, 1.2)).do("brow", (0, .4), (1.0, 1.0)); a_.bake()
    for j in range(4):
        o = diner.dollar(); o.scale = (1.5,) * 3; animate(o, [(px(i / 60) - .02 + .012 * j, G + .80 + .02 * (j % 2), TABLE + .004 + .002 * j) for i in range(n)], [Quaternion((0, 0, 1), .16 * (j - 1.5))] * n)
    for x in (.22, -.26):
        d = diner.dish(5 if x > 0 else 0); d.location = (x, G + .52, TABLE + .002); d.scale = (1.1,) * 3
    cap = Mesh(); props.snow(n, ((-6, 1, 0), (6, 11.6, 6)), 420, .013, .25, .8, 3.0, 2) if not F.PLAIN else None
    F.rig((0, G + .7, 1.0), 44, 40, rc=(.40, .85, 1.0)); light("AREA", (.9, G + 3.2, 2.2), 44, (1.0, .74, .48), .9, look=(0, G + .7, 1.1), name="key"); F.shoot(F.path([(0, (.20, G + 3.05, 1.46)), (2.2, (.05, G + 2.80, 1.40))], n), F.path([(0, (0, G + .55, 1.04)), (2.2, (0, G + .55, 1.06))], n), 25.5, (0, G + .66, 1.05), 5.0); return heads(BROTHER=b, GRANDPA=g)


# ------------------------------------------------------------------ 38: forty feet apart (ends where the film began)
def shot38(n):
    a, _ = both(n, 1.0, 0.0, 1.0, "CLOSED", .5, True, True); b, g = together(n, -.24); [setattr(light("AREA", (x, GAP + .10, 2.15), 22, (1.0, .72, .42), .6, look=(-x * .4, GAP + .66, 1.1), name="facelight%d" % (x > 0)).data, "specular_factor", 0) for x in (-.75, .75)]
    for a_, sd in ((b, 1), (g, -1)):
        a_.do("lean", (0, .10), (.4, -.06), (.8, .12), (1.3, .0), (1.9, .12), (2.6, .02), (3.2, .10)).do("head", (0, (0, .0, 0)), (.5, (0, -.16, sd * .1)), (1.0, (0, .06, 0)), (1.6, (0, -.12, -sd * .08)), (2.4, (0, .04, 0)), (3.2, (0, -.08, 0))).do("grin", (0, 1.0)); a_.do("handL", (0, (.16, -.34, .16)), (.7, (.24, -.34, .34)), (1.4, (.16, -.34, .16))).do("handR", (0, (-.16, -.34, .16)), (1.5, (-.16, -.34, .16)), (2.0, (-.24, -.34, .34)), (2.7, (-.16, -.34, .16))); a_.bake()
    for x in (.24, -.26):
        d = diner.dish(0); d.location = (x, GAP + .66, TABLE); d.scale = (1.15,) * 3
    w = Mesh(); w.box((0, -.62, TABLE + .001), (.01, .01, .001), flat("tick", (.1, .1, .1))); light("AREA", (-1.2, -2.6, 2.4), 14, (.45, .62, 1.0), 1.4, look=(0, -.6, .8), name="moonroom"); light("AREA", (0, 1.6, 2.2), 30, (.40, .80, 1.0), 1.6, look=(0, -.7, .7), name="tealin")
    F.shoot(F.path([(0, (.0, 8.7, 1.42)), (.35, (.0, 8.6, 1.42)), (2.2, (-.10, -2.6, 1.22)), (3.2, (-.16, -3.12, 1.20))], n), F.path([(0, (0, GAP + .6, 1.18)), (.35, (0, GAP + .6, 1.18)), (2.2, (0, 2.0, 1.14)), (3.2, (0, -.5, 1.12))], n), [track([[0, 34], [2.2, 27], [3.2, 25]], i / 60) for i in range(n)], [Vector((0, GAP + .6, 1.1)).lerp(Vector((0, 3.0, 1.1)), smooth(1.4, 2.6, i / 60)) for i in range(n)], 6.0); props.snow(n, ((-6, .6, 0), (6, 11, 6)), 520, .013, .25, .8, 3.0, 2, F.cam["p"], .8) if not F.PLAIN else None; return heads(BROTHER=b, GRANDPA=g)


SHOTS = {k: v for k, v in ((i, globals().get("shot%d" % i)) for i in range(31, 40)) if v}
F.FR.update(FR); F.SHOTS.update(SHOTS)
