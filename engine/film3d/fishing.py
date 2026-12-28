"""film3d.fishing: "NO HOOK" - shots 51-59, fifth film

A father goes out on the lake every Sunday for nine years with a line that has no hook. After he is gone his son opens the tackle
box: hundreds of cards, every one begins with "Son". He sat out there practicing how to talk to his boy, in front of a bucket with the boy's
cap on it. Now the son, old himself, sits in the same boat, dad's hat on the bucket, and answers."""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

import city
import film as F
import lake
import props
import yard
from actor import Actor
from base import *
from city import light
from lake import FLOOR, SEAT

FR = {51: 162, 52: 132, 53: 120, 54: 192, 55: 180, 56: 234, 57: 216, 58: 264, 59: 96}
MIST = (1.0, .74, .56)


def heads(**kw):
    return {k: [p + Vector((0, 0, .34 * a.k)) for p in a.pos["head"]] for k, a in kw.items()}


def aboard_heads(place, **kw):
    return {k: [m @ (p + Vector((0, 0, .34 * a.k))) for m, p in zip(place, a.pos["head"])] for k, a in kw.items()}


def bench(a, x=-.98, face=math.pi / 2):
    """on a bench of the boat; face pi/2 = to the bow"""
    a.ground = lambda x_, y_: FLOOR; a.do("x", (0, x)).do("y", (0, 0)).do("yaw", (0, face)).do("hip", (0, (0, .02, -.46))).do("footL", (0, (.13, -.42, 0))).do("footR", (0, (-.13, -.36, 0))).do("kneeL", (0, (.22, -1, .2))).do("kneeR", (0, (-.22, -1, .2))); return a


def fishing(n, a, ship, butt, yaw, pitch, both=True, L=2.1, on=lambda t: 1.0):
    """he holds the rod: butt(t) = the cork in ship space, yaw and pitch of the rod; returns the tip for every frame (ship space)"""
    r, tip = lake.rod(None, L); r.parent = ship; Q = [Quaternion((0, 0, 1), yaw(i / 60)) @ Quaternion((0, 1, 0), -pitch(i / 60)) for i in range(n)]; P = [Vector(butt(i / 60)) for i in range(n)]; animate(r, P, Q)
    a.raw["worldR"] = [on(i / 60) for i in range(n)]; a.raw["wR"] = [tuple(p + q @ Vector((-.10, 0, -.035))) for p, q in zip(P, Q)]
    if both:
        a.raw["worldL"] = [on(i / 60) for i in range(n)]; a.raw["wL"] = [tuple(p + q @ Vector((.20, 0, -.035))) for p, q in zip(P, Q)]
    return [p + q @ tip for p, q in zip(P, Q)]


def mist(k=1.0, col=MIST, high=.75):
    F.air(.0055 * k, col, ((-34, -7, -.2), (34, 60, 12))); F.air(.040 * k, col, ((-34, 3.2, -.1), (34, 40, high))) if not F.PLAIN else None


def around(n, seed=1.0, haze=(.62, .44, .40), brown=False):
    lake.shore(haze, seed=seed); lake.reeds(n, ((-2.9, 2.6, 46), (3.1, 3.3, 40), (-4.4, 4.6, 40)), col=(.20, .13, .040) if brown else (.13, .16, .045))


# ------------------------------------------------------------------ 51, 59: three fish look at a line without a hook
def under(n, warm=0.0, t0=0.0):
    lake.below(n, warm); lake.hull_below(n, .1, 1.7, .42); E = lambda t: Vector((.02 + .022 * math.sin(t * 1.5 + t0), .42 + .014 * math.sin(t * 1.1), -1.18 + .028 * math.sin(t * 2.0 + t0))); e = lake.bare_end(2.3); animate(e, [E(i / 60) for i in range(n)], [Quaternion((0, 1, 0), .10 * math.sin(i / 60 * 1.5 + 1)) for i in range(n)]); lake.line(n, lambda i: (.10, .60, .0), lambda i: E(i / 60) + Vector((0, 0, .12)), None, .0024)
    a, b, c = lake.Fish(n, 1.42), lake.Fish(n, 1.25, (.14, .36, .27), (.70, .74, .52), (.10, .24, .20), "green"), lake.Fish(n, .92, (.42, .16, .30), (.86, .66, .62), (.46, .10, .22), "small")
    glance = lambda t, s, e: smooth(s, s + .12, t) * (1 - smooth(e, e + .14, t)); T = lambda t: t + t0
    a.swim(lambda t: (-.44 + .05 * smooth(.2, .9, T(t)) + .010 * math.sin(T(t) * 1.7), .46, -1.17 + .016 * math.sin(T(t) * 1.6)), lambda t: (.10 - .55 * glance(T(t), 1.15, 2.0), .03 + .05 * math.sin(T(t) * .9)), .9, lambda t: (lerp(.9, .2, glance(T(t), 1.05, 2.0)), .1), lambda t: .25 + .9 * glance(T(t), 1.20, 1.75), 0, .3)
    b.swim(lambda t: (.47 - .04 * smooth(.4, 1.0, T(t)) + .010 * math.sin(T(t) * 1.4 + 2), .50, -1.03 + .018 * math.sin(T(t) * 1.8 + 1)), lambda t: (math.pi - .12 + .50 * glance(T(t), 1.32, 2.3), -.16), 1.0, lambda t: (lerp(.9, .1, glance(T(t), 1.3, 2.3)), lerp(-.7, 0, glance(T(t), 1.3, 2.3))), None, 0, 1.7)
    c.swim(lambda t: (-.30 + .16 * smooth(-.1, 1.5, T(t)), .30, -1.66 + .20 * smooth(-.1, 1.5, T(t)) + .010 * math.sin(T(t) * 2.4)), lambda t: (.55, .72 - .1 * smooth(.4, 1.4, T(t))), 1.5, lambda t: (.8, .9), lambda t: .55 + .35 * math.sin(T(t) * 3.4), 0, 3.0)
    lake.bubbles(n, lambda t: (-.14, .44, -1.12), 9, 5.0); lake.bubbles(n, lambda t: (.24, .48, -1.05), 7, 9.0); lake.bubbles(n, lambda t: (1.0, 2.2, -3.2), 26, 13.0, 1.6, .8); [props.dust(n, ((-1.3, -1.2, -2.2), (1.3, 2.2, -.3)), 90, .0022, (.65, .95, .9) if not warm else (1.0, .80, .50), .55, 8.0, 3) if not F.PLAIN else None]
    F.air(.055, (.10, .62, .66) if not warm else (.95, .58, .24), ((-9, -4, -5), (9, 13, .0)))
    F.shoot(F.path([(0, (.05, -1.86, -1.36)), (n / 60, (-.02, -1.46, -1.30))], n), F.path([(0, (.03, .5, -1.16)), (n / 60, (.02, .5, -1.13))], n), 27, [E(i / 60) for i in range(n)], 5.0)
    return {"END": [E(i / 60) + Vector((0, 0, .02)) for i in range(n)], "A": [Vector((-.40, .46, -.95))] * n, "B": [Vector((.46, .50, -.80))] * n}


def shot51(n):
    return under(n)


def shot59(n):
    return under(n, 1.0, .9)


# ------------------------------------------------------------------ 52: dad lifts his line: nothing on it, and he is content
def shot52(n):
    lake.dawn(); lake.water(n); around(n); ship, place = lake.boat(n, 1.0, -.72, (-.30, .1)); lake.oars(ship); bk = lake.bucket(ship, 1.0); bk.location = (.02, .10, SEAT); hold = {}
    def crew():
        d = bench(Actor("dad", "fisher", n, hands=("hold", "hold"))); hold["tip"] = fishing(n, d, ship, lambda t: (-.62, -.13, .62 + .03 * smooth(0, .5, t)), lambda t: .50, lambda t: track([[0, .30], [.55, .62], [1.15, .56], [1.45, .30], [2.2, .24]], t)); d.do("lean", (0, .10), (.5, -.04), (1.4, .06)).do("head", (0, (-.05, .12, 0)), (.55, (.05, -.10, .05)), (.95, (.05, .02, .05)), (1.10, (.05, .14, .04)), (1.25, (.03, -.02, .04)), (2, (-.10, .06, 0))).do("smile", (0, .1), (.7, .8), (2, .9)).do("brow", (0, .1), (.6, .7), (2, .3)); d.bake(); return d
    d = lake.aboard(ship, crew); tip = hold["tip"]; ln = lambda t: track([[0, 1.32], [.55, 1.05], [1.15, 1.02], [1.5, 1.45], [2.2, 1.7]], t); sw = lambda t: .16 * math.sin(t * 4.3) * math.exp(-t * .7)
    top = lambda i: place[i] @ tip[i]; end = lambda i: top(i) + Vector((sw(i / 60) * ln(i / 60), -.05 * math.sin(i / 60 * 3.1), -ln(i / 60))); e = lake.bare_end(2.0); animate(e, [end(i) for i in range(n)], [Quaternion((0, 1, 0), sw(i / 60)) for i in range(n)]); lake.line(n, top, lambda i: end(i) + Vector((0, 0, .10)))
    lake.rings(n, (top(0).x, top(0).y, 0), (-.25, .02, .30, .66), .55); F.rig((0, 0, .8), 26, 95, (1.0, .80, .60), (1.0, .60, .34)); mist(); props.dust(n, ((-1.6, -2.5, .1), (1.6, 2, 2.2)), 50, .0016) if not F.PLAIN else None
    F.shoot(F.path([(0, (.42, -3.35, 1.02)), (n / 60, (.30, -3.75, 1.12))], n), F.path([(0, (.06, 0, .96)), (n / 60, (.08, 0, 1.02))], n), 30, [d.pos["head"][i] * 0 + place[i] @ Vector((-.5, 0, .9)) for i in range(n)], 4.5); return dict(aboard_heads(place, DAD=d), END=[end(i) for i in range(n)])


# ------------------------------------------------------------------ 53: the same in the rain
def shot53(n):
    lake.storm(); lake.water(n, (.010, .022, .030), .10, 2.4); around(n, 1.0, (.26, .30, .36), True); ship, place = lake.boat(n, 2.4, -2.45, (.26, .1)); lake.oars(ship); bk = lake.bucket(ship, 1.0); bk.location = (.02, -.10, SEAT); hold = {}
    def crew():
        d = bench(Actor("dad", "fisher", n, hands=("hold", "hold"))); hold["tip"] = fishing(n, d, ship, lambda t: (-.62, -.13, .60), lambda t: -.52, lambda t: .46 + .03 * math.sin(t * 3), True, 1.55); d.do("lean", (0, .20), (.9, .16)).do("head", (0, (-.05, .16, .03)), (.5, (-.05, .14, .02)), (.75, (.10, -.10, .02)), (1.7, (.12, -.06, .02))).do("frown", (0, .2)).do("brow", (0, -.2), (.7, .5)); d.bake(); return d
    d = lake.aboard(ship, crew); tip = hold["tip"]; top = lambda i: place[i] @ tip[i]; lake.line(n, top, lambda i: Vector((top(i).x + .06, top(i).y, -.02))); lake.rain(n); lake.drops(n); lake.leaves_ = props.leaves(n, ((-3, -1, 0), (3, 4, 3.2)), 9, col=(.45, .16, .02), wind=2.6)
    fl = light("SUN", (0, 0, 9), .01, (.75, .85, 1.0), .2, look=Vector((0, 0, 9)) + Vector((-.5, .7, -.9)), name="flash"); curve(fl.data, "energy", 0, [.01 + 5.0 * (max(0, 1 - abs(i / 60 - .62) / .05) + .7 * max(0, 1 - abs(i / 60 - .78) / .09)) for i in range(n)]); F.rig((0, 0, .8), 30, 110, (.80, .86, 1.0), (.62, .76, 1.0), 1); mist(.8, (.60, .68, .80), .6)
    F.shoot(F.hand_held(F.path([(0, (-.46, -3.45, .86)), (n / 60, (-.36, -3.25, .90))], n), .8), F.path([(0, (.0, 0, .86)), (n / 60, (.0, 0, .90))], n), 29, (-.1, 0, .9), 4.5); return aboard_heads(place, DAD=d)


# ------------------------------------------------------------------ 54: father and son on the dock; neither finds a word
def cabin(at=(-1.9, 11.5)):
    r = empty("cabin", None, (*at, .55)); log = [city.wood("log%d" % i, c, 1.4, .8, 0) for i, c in enumerate(((.17, .090, .045), (.145, .078, .040)))]; q = Mesh(); W, D, H = 4.6, 3.2, 2.2
    for j in range(10):
        z = .11 + j * .22; [q.cyl((-W / 2 - .25, y, z), (W / 2 + .25, y, z), .118, log[j % 2], 10) for y in (0, D)]; [q.cyl((x, -.25, z + .11), (x, D + .25, z + .11), .118, log[(j + 1) % 2], 10) for x in (-W / 2, W / 2)]
    roof = city.stone("shingle", (.060, .050, .048), 7.0, .8); q.loft([[(x, -.75, H - .15), (x, D / 2, H + 1.45), (x, D + .75, H - .15)] for x in (-W / 2 - .5, W / 2 + .5)], roof, False, False, False); q.loft([[(x, -.75, H - .24), (x, D / 2, H + 1.35), (x, D + .75, H - .24)][::-1] for x in (-W / 2 - .5, W / 2 + .5)], log[0], False, False, False); [q.add([(x, 0, H), (x, D / 2, H + 1.35), (x, D, H)], [(0, 1, 2)], log[0]) for x in (-W / 2, W / 2)]; q.box((1.5, D - .5, H + 1.3), (.6, .6, 1.8), city.brick("cabinbrick", (.16, .07, .05), (.20, .09, .06)))
    win = glow("cabinwin", (1.0, .60, .22), 5.5); fr = flat("cabinframe", (.42, .36, .27), .6)
    for x in (-1.35, 1.35):
        q.box((x, -.13, 1.25), (.80, .02, .78), win); [q.box((x + a, -.16, 1.25 + b), s, fr) for a, b, s in ((0, .42, (.98, .06, .08)), (0, -.42, (.98, .06, .08)), (-.44, 0, (.08, .06, .92)), (.44, 0, (.08, .06, .92)), (0, 0, (.04, .05, .80)), (0, 0, (.80, .05, .04)))]
    q.box((0, -.14, 1.0), (.90, .05, 1.95), flat("cabindoor", (.30, .040, .026), .5)); q.obj("cabin", r); light("POINT", (at[0], at[1] - 1.0, 2.2), 60, (1, .60, .26), .2, name="porch"); return r


def shot54(n):
    lake.golden(.85); lake.water(n, (.012, .030, .036), .05, .9); lake.shore((.70, .42, .28), y=13); cabin(); Z = .36; lake.dock(.15, -.55, 12.5, 1.5, Z); lake.reeds(n, ((-2.1, 1.7, 40), (2.6, 3.4, 46), (-2.9, 4.4, 40))); ship, place = lake.boat(n, .7, 1.40, (1.75, 1.7)); G = lambda x, y: Z
    b = Actor("boy", "boyone", n, scale=.74); b.ground = G; b.do("x", (0, -.24)).do("y", (0, -.30)).do("yaw", (0, -.10)).do("hip", (0, (0, .02, -.70))).do("footL", (0, (.09, -.34, -.42))).do("footR", (0, (-.09, -.32, -.42))).do("kneeL", (0, (.12, -1, .4))).do("kneeR", (0, (-.12, -1, .4))).do("handL", (0, (.24, -.05, -.02))).do("handR", (0, (-.24, -.05, -.02)))
    b.do("lean", (0, .18), (1.2, .02), (2.3, .06), (2.8, .22)).do("head", (0, (.0, .16, 0)), (.85, (.05, .12, 0)), (1.25, (.62, -.24, .05)), (2.05, (.60, -.22, .05)), (2.45, (.10, .20, -.02)), (3.4, (-.05, .28, 0))).do("oh", (0, 0), (1.42, 0), (1.55, .75), (1.80, .55), (1.95, 0)).do("brow", (0, .1), (1.25, .9), (2.0, .7), (2.5, .2)).do("sad", (0, .3), (1.3, .1), (2.3, .7), (3.4, .9)).do("frown", (0, -.2), (2.4, -.7))
    d = Actor("dad", "fisher", n, hands=("hold", "hold")); d.ground = G; d.walk(-.6, 1.12, [(.42, 2.35), (.46, .12)], step=.42).do("yaw", (0, 0), (1.05, 0), (1.45, -.34), (3.4, -.30)); d.do("handL", (0, (.27, -.05, .06))).do("handR", (0, (-.20, -.16, .33)), (1.2, (-.20, -.16, .33)))
    d.do("head", (0, (0, .06, 0)), (1.0, (-.10, .10, 0)), (1.4, (-.50, .24, -.04)), (2.2, (-.50, .24, -.04)), (2.55, (.32, -.02, .04)), (3.4, (.36, .10, .04))).do("oh", (0, 0), (1.85, 0), (2.0, .8), (2.2, .6), (2.36, 0)).do("brow", (0, 0), (1.5, .5), (2.1, .9), (2.6, .1)).do("sad", (0, .1), (2.2, .2), (2.6, .8), (3.4, .9)).do("lean", (0, .04), (1.4, .10), (2.1, .14), (2.6, .0)); b.bake(); d.bake()
    k = lake.bucket(None, 1.0); animate(k, [tuple(p + Vector((0, 0, -.225))) for p in d.pos["handL"]], [Quaternion((0, 1, 0), .12 * math.sin(i / 60 * 7) * (1 - smooth(1.0, 1.7, i / 60))) @ Quaternion((1, 0, 0), .55 * smooth(1.55, 1.95, i / 60) * (1 - smooth(2.3, 2.7, i / 60))) for i in range(n)]); r, tip = lake.rod(None, 1.9); animate(r, [tuple(p + Vector((0, 0, .02))) for p in d.pos["handR"]], [Quaternion((0, 0, 1), math.pi / 2 + .50) @ Quaternion((0, 1, 0), -.95 + .02 * math.sin(i / 60 * 7)) for i in range(n)])
    lake.rings(n, (-.26, -.66, 0), (.1, .25, 1.3, 1.45, 2.4, 2.55), .36); F.rig((.1, 0, 1.0), 40, 130, (1.0, .78, .52), (1.0, .58, .26), -1); mist(.8, (1.0, .66, .40)); props.dust(n, ((-1.6, -2.4, .3), (1.6, 3, 2.4)), 60, .0018) if not F.PLAIN else None; yard.fireflies(n, ((-2.4, .6, .3), (2.2, 5, 1.6)), 16, 4.0, 2)
    F.shoot(F.path([(0, (-.10, -3.35, 1.02)), (1.4, (-.06, -3.10, 1.12)), (n / 60, (-.02, -2.85, 1.18))], n), F.path([(0, (.08, 1.2, 1.06)), (1.4, (.08, .4, 1.10)), (n / 60, (.08, .1, 1.10))], n), 30, (0, -.2, 1.0), 4.0); return heads(BOY=b, DAD=d)


# ------------------------------------------------------------------ 55: the boat house; he opens the box
def shot55(n):
    city.sky((.05, .06, .09), (.10, .09, .10), (.16, .12, .09), .55, .3); wd = [city.wood("shed%d" % i, c, 1.5, .85, 2) for i, c in enumerate(((.150, .092, .050), (.125, .078, .044), (.175, .108, .058)))]; q = Mesh(); BY = 1.55; WX, WZ, WW, WH = -.92, 1.72, .74, .78
    for i in range(26):
        x = -2.6 + i * .205; d_ = .0 + .012 * rnd(i, 3)
        if abs(x - WX) < WW / 2 + .06:
            q.box((x, BY + d_, (WZ - WH / 2) / 2), (.198, .03, WZ - WH / 2), wd[i % 3]); q.box((x, BY + d_, (WZ + WH / 2 + 3.2) / 2), (.198, .03, 3.2 - WZ - WH / 2), wd[i % 3])
        else:
            q.box((x, BY + d_, 1.6), (.198, .03, 3.2), wd[i % 3])
    for i in range(20):
        [q.box((s * 2.35, BY - .1 - i * .205, 1.6), (.03, .198, 3.2), wd[(i + 1) % 3]) for s in (-1, 1)]; q.box((0, BY - i * .205, -.02), (4.7, .198, .04), wd[(i + 2) % 3]); q.box((0, BY - i * .205, 3.0 + .01 * rnd(i, 1)), (4.7, .198, .03), wd[i % 3])
    [q.box((x, .2, 2.88), (.12, 3.6, .16), wd[1]) for x in (-1.3, 0, 1.3)]; fr = flat("shedframe", (.34, .30, .24), .7); [q.box((WX + a, BY - .03, WZ + b), s, fr) for a, b, s in ((0, WH / 2, (WW + .12, .07, .07)), (0, -WH / 2, (WW + .16, .12, .06)), (-WW / 2, 0, (.07, .07, WH)), (WW / 2, 0, (.07, .07, WH)), (0, 0, (.035, .05, WH)), (0, 0, (WW, .05, .035)))]; q.obj("shed", None, .003)
    g = Mesh(); g.box((WX, BY + .5, WZ), (WW * 1.6, .02, WH * 1.6), glow("daywin", (1.0, .80, .52), 7.0)); o = g.obj("day"); o.visible_shadow = False; TZ, TY = .80, -.10; q = Mesh(); q.box((0, TY, TZ - .035), (1.9, .62, .07), wd[2]); [q.box((x, TY + y, (TZ - .07) / 2), (.09, .09, TZ - .07), wd[0]) for x in (-.85, .85) for y in (-.24, .24)]; q.obj("workbench", None, .008)
    hat = lake.straw_hat(None, .95); hat.location = (.62, BY - .10, 1.98); hat.rotation_euler = (math.pi / 2 - .12, .15, 0); nail = Mesh(); nail.cyl((.62, BY, 2.02), (.62, BY - .10, 2.05), .010, flat("nail", (.2, .2, .2), .4, 1.0), 8); [nail.cyl((x, BY, 1.36), (x, BY - .10, 1.38), .012, flat("nail", (.2, .2, .2), .4, 1.0), 8) for x in (.02, 1.3)]; nail.obj("nails"); rd, _ = lake.rod(None, 1.9); rd.location = (-.10, BY - .08, 1.41); ring = lake.oars(None); [setattr(x, "hide_render", True) for x in []]
    for i, x in enumerate([x for x in bpy.data.objects if x.name.startswith("oar")]):
        x.location = (1.55 + .22 * i, BY - .14, 1.35); x.rotation_euler = (0, -math.pi / 2 + .06, .4)
    op = lambda t: .62 * track([[0, 0], [1.02, 0], [1.18, .10], [1.75, 1, "out"], [9, 1]], t); bx, lid, tr = lake.tackle(n, None, op, 0, 1.25); BC = Vector((.27, TY - .02, TZ)); lake.fill(bx, tr, .5); bx.location = BC; bx.rotation_euler = (0, 0, -1.10); fd = Vector((-math.sin(1.10), -math.cos(1.10), 0)); sd = Vector((math.cos(1.10), -math.sin(1.10), 0))
    a = Actor("grandpa", "grandpa", n, hands=("hold", "hold")); a.do("y", (0, TY + .50)).do("x", (0, -.27)).do("yaw", (0, .42)); HZ = TZ + .245; wipe = lambda t: BC + Vector((0, 0, .245)) + sd * (.15 * math.sin(clamp((t - .05) / .75) * math.pi * 2.0)) + Vector((-.03, .05, 0)); a.raw["worldR"] = [1.0] * n; a.raw["worldL"] = [1.0] * n
    RZ = Matrix.Rotation(-1.10, 3, "Z"); LID = lambda t: 1.75 * smooth(0, .75, clamp(op(min(t, 1.62))))
    edge = lambda t: BC + RZ @ (1.25 * Vector((0, .105 - (.210 + .052) * math.cos(LID(t)), .155 + .012 + (.210 + .052) * math.sin(LID(t))))); restL, restR = BC + fd * .22 + sd * -.18 + Vector((0, 0, .06)), Vector((-.52, TY + .08, TZ + .055)); a.raw["wL"] = [tuple(wipe(i / 60).lerp(edge(i / 60) + sd * -.10, smooth(.80, 1.02, i / 60)).lerp(restL, smooth(1.62, 2.05, i / 60))) for i in range(n)]; a.raw["wR"] = [tuple(restR.lerp(edge(i / 60) + sd * .10, smooth(.78, 1.02, i / 60)).lerp(restR, smooth(1.55, 1.95, i / 60))) for i in range(n)]
    a.do("lean", (0, .20), (.8, .16), (1.2, .08), (1.9, .18), (2.8, .22)).do("head", (0, (.18, .22, .0)), (.35, (.24, .22, .03)), (.8, (.12, .22, -.03)), (1.2, (.16, .14, 0)), (1.95, (.20, .16, .06)), (2.8, (.22, .15, .08))).do("brow", (0, -.1), (1.2, -.2), (1.85, 1.0), (2.8, .9)).do("oh", (0, 0), (1.70, 0), (1.92, .6), (2.8, .35)).do("sad", (0, .4), (1.7, .1)); a.bake()
    it = [(.10 + j * .035, wipe(.05 + j * .035) + Vector((0, -.04, 0)), ((rnd(j, 1) - .5) * .30, -.22 - .15 * rnd(j, 2), .10 + .10 * rnd(j, 3)), .012, .10 + .07 * rnd(j, 4), 1.5, .20) for j in range(20)]; props.puffs(n, it, props.smoke_mat("olddust", (.62, .50, .34), .5, .10, 7.0), 3.0) if not F.PLAIN else None
    light("SPOT", (WX - 1.0, BY + 1.9, WZ + 1.75), 2400, (1.0, .76, .46), .06, look=(.10, -.1, .95), spot=26, blend=.25, name="lastsun"); light("AREA", (.3, -2.1, 1.75), 46, (1.0, .80, .56), 1.0, look=(-.1, .3, 1.15), name="key"); light("AREA", (1.5, 1.1, 2.4), 60, (1.0, .66, .36), .7, look=(0, .4, 1.3), name="rim"); light("AREA", (-1.7, -.6, 2.0), 14, (.55, .66, 1.0), 1.0, look=(0, .3, 1.2), name="skyfill"); gl = light("AREA", tuple(BC + Vector((-.02, .02, .14))), .01, (1.0, .84, .56), .20, look=(-.25, TY + .45, TZ + .75), name="key"); curve(gl.data, "energy", 0, [.01 + 5.0 * smooth(1.15, 1.8, i / 60) for i in range(n)])
    F.air(.030, (1.0, .82, .60), ((-2.3, -3.2, 0), (2.3, 1.5, 3.0))); props.dust(n, ((-1.5, -1.5, .6), (1.2, 1.3, 2.4)), 130, .0016) if not F.PLAIN else None
    F.shoot(F.path([(0, (.12, -2.35, 1.26)), (1.0, (.10, -2.18, 1.26)), (n / 60, (.04, -1.80, 1.28))], n), F.path([(0, (.0, .3, 1.20)), (n / 60, (-.02, .3, 1.24))], n), 28, (-.2, .2, 1.2), 3.6); return heads(GRANDPA=a)


# ------------------------------------------------------------------ 56: no hooks. hundreds of cards
def shot56(n):
    TZ = .80; wd = city.wood("shed2", (.150, .092, .050), 1.6, .7, 0); q = Mesh(); [q.box((0, -.70 + i * .165, TZ - .03), (2.6, .160, .06), wd) for i in range(12)]; q.obj("bench", None, .004); f = Mesh(); f.box((0, 1.4, .6), (6, .04, 3), wd); f.obj("wall"); city.sky((.02, .018, .02), (.05, .035, .025), (.10, .06, .035), 1.0, .2); op = lambda t: .30 + .70 * track([[0, 0], [.10, 0], [1.05, 1, "inout"], [9, 1]], t); K = 1.35; B = Vector((0, .27, TZ)); bx, lid, tr = lake.tackle(n, None, op, 0, K); bx.location = B
    lake.fill(bx, tr)
    a = Actor("grandpa", "grandpa", n, hands=("pinch", "pinch")); a.do("yaw", (0, math.pi)).do("y", (0, -.74)).do("hip", (0, (0, 0, -.17))).do("lean", (0, .22)).do("poleL", (0, (.75, .30, -.75))).do("poleR", (0, (-.75, .30, -.75))); PICK = [(1.15, "son1.jpg", (-.127, -.02)), (2.02, "son3.jpg", (.127, .0)), (2.80, "son4.jpg", (0, .02))]; show = Vector((.0, -.055, TZ + .40)); rest = [Vector((-.36, -.06, TZ + .012)), Vector((.38, -.05, TZ + .014)), None]; hands = [Vector((.33, -.16, TZ + .06))] * n; left = [Vector((-.34, -.14, TZ + .06))] * n; S = Vector((0, -.02, 0))
    def spot(j, i):
        c = PICK[j][2]; t = tr[1]; return B + Vector((c[0] * K, (t.matrix_basis.translation.y if False else -.100 + c[1]) * K, .30 * K))
    for j, (t0, fl, _) in enumerate(PICK):
        o = lake.card(fl, .245, None, .008); t1 = t0 + .34; te = PICK[j + 1][0] + .02 if j < 2 else 99; lo, qt, sc = [], [], []
        for i in range(n):
            t = i / 60; u = smooth(t0, t1, t); p = spot(j, i).lerp(show, u) + Vector((0, -.03 * math.sin(math.pi * u), .05 * math.sin(math.pi * u))); tilt = lerp(1.35, .80, u); z = 0.0; s = lerp(.48, 1.0, u)
            if t > te - .26:
                v = smooth(te - .26, te + .08, t); p = show.lerp(rest[j], v) + Vector((0, 0, .04 * math.sin(math.pi * v))); tilt = lerp(.80, .03, v); z = (.22 if j == 0 else -.20) * v
            p = p + Vector((0, 0, .0016 * math.sin(t * 6))); lo.append(tuple(p)); qt.append(Quaternion((0, 0, 1), z) @ Quaternion((1, 0, 0), tilt)); sc.append(s if t >= t0 - .02 else .0001)
            side = -1 if j == 0 else 1
            if j == 0 and t0 - .30 <= t:
                w_ = smooth(t0 - .30, t0, t) * (1 - smooth(te + .06, te + .32, t)); left[i] = Vector((-.34, -.14, TZ + .06)).lerp(p + Vector((-.125 * s - .012, -.045, -.035 * s)), w_)
            if j and t0 - .30 <= t:
                w_ = smooth(t0 - .30, t0, t) * (1 - (smooth(te + .02, te + .10, t) if j < 2 else 0)); hands[i] = hands[i].lerp(p + Vector((.125 * s + .012, -.045, -.035 * s)), w_)
        animate(o, lo, qt, sc)
    a.raw["worldL"] = a.raw["worldR"] = [1.0] * n; a.raw["wL"] = [tuple(p) for p in hands]; a.raw["wR"] = [tuple(p) for p in left]; a.bake()
    for x in [x for x in bpy.data.objects if x.parent is not None and (x.parent == a.head or (x.parent.parent is not None and x.parent.parent == a.head))]:
        x.hide_render = True
    light("AREA", (-.9, .9, TZ + 1.3), 26, (1.0, .74, .44), .5, look=(0, .2, TZ + .2), name="key"); light("AREA", (.2, -.55, TZ + 1.35), 13, (1.0, .88, .70), .7, look=(0, .1, TZ + .2), name="key"); light("AREA", (1.2, .8, TZ + .9), 16, (.60, .70, 1.0), .7, look=(0, .2, TZ + .2), name="rim"); props.dust(n, ((-.5, -.3, TZ + .05), (.5, .7, TZ + .8)), 60, .0007) if not F.PLAIN else None
    F.shoot(F.path([(0, (.02, -.60, TZ + .72)), (1.0, (.02, -.56, TZ + .86)), (n / 60, (.0, -.50, TZ + .86))], n), F.path([(0, (.0, .24, TZ + .16)), (1.0, (.0, .20, TZ + .22)), (1.5, (.0, .06, TZ + .32)), (n / 60, (.0, .02, TZ + .35))], n), 33, [Vector((0, .20, TZ + .30)).lerp(show, smooth(1.1, 1.45, i / 60)) for i in range(n)], 5.6); return {}


# ------------------------------------------------------------------ 57, 58: he talks to a bucket with a cap on it; years later his son answers
def talk(n, who, look, golden=False):
    """one composition for both: the match cut of the film"""
    ship, place = lake.boat(n, .9, -.80, (-.02, .15), seed=2.0 if golden else 1.0); lake.oars(ship); bk = lake.bucket(ship, 1.45, True); bk.location = (.84, 0, SEAT); bk.rotation_euler = (0, 0, -.14)
    if golden:
        h = lake.straw_hat(ship, .74); h.location = (.835, 0, SEAT + .345); h.rotation_euler = (.10, -.06, -.14)
    else:
        h = lake.flat_cap(ship, .74); h.location = (.845, 0, SEAT + .285); h.rotation_euler = (0, .0, -.14)
    return ship, place


def shot57(n):
    lake.dawn(.95); lake.water(n); around(n); ship, place = talk(n, "dad", "fisher"); hold = {}
    def crew():
        d = bench(Actor("dad", "fisher", n, hands=("hold", "pinch"))); c = lake.card("son1.jpg", .15, None, .006); T1 = 1.30; T2 = 2.65
        d.do("handR", (0, (-.12, -.30, .28)), (1.25, (-.12, -.30, .28)), (1.45, (-.24, -.30, .19)), (3.26, (-.25, -.29, .17))).do("handL", (0, (.24, -.22, .06)), (.25, (.20, -.36, .26)), (.55, (.30, -.36, .16)), (.9, (.22, -.38, .24)), (1.20, (.25, -.40, .18)), (1.36, (.22, -.44, .46)), (1.52, (.12, -.37, .64)), (1.70, (.15, -.37, .655)), (1.86, (.11, -.37, .63)), (2.00, (.22, -.44, .42)), (2.18, (.24, -.34, .14)), (2.41, (.10, -.52, .30)), (3.26, (.10, -.53, .29)))
        d.do("lean", (0, .10), (.3, .16), (1.1, .12), (1.45, -.04), (1.96, -.02), (2.41, .30), (3.26, .32)).do("head", (0, (.0, .16, 0)), (.22, (-.04, -.04, .04)), (.9, (.03, .02, -.03)), (1.25, (0, .10, 0)), (1.50, (.10, .26, .10)), (1.62, (-.14, .26, .06)), (1.75, (.12, .24, .08)), (1.90, (0, .10, .04)), (2.30, (0, .02, .06)), (3.26, (.02, .04, .09)))
        d.do("talk", (0, 0), (.15, .8), (1.05, .8), (1.15, 0), (2.18, 0), (2.27, .8), (2.81, .8), (2.92, 0)).do("smile", (0, .5), (1.1, .4), (1.42, 0), (2.10, .2), (2.44, .9), (3.26, .9)).do("sad", (0, 0), (1.35, .1), (1.56, .8), (2.03, .3), (2.37, 0)).do("brow", (0, .8), (1.0, .5), (1.49, -.2), (2.10, .4), (2.44, .9)); d.bake()
        animate(c, [tuple(p + Vector((.045, .0, .055))) for p in d.pos["handR"]], [Quaternion((0, 0, 1), math.pi / 2 - .3) @ Quaternion((1, 0, 0), 1.05 - .9 * smooth(1.28, 1.50, i / 60)) for i in range(n)]); return d
    d = lake.aboard(ship, crew); rd, tip = lake.rod(ship, 1.7); rd.location = (-.55, .47, .40); rd.rotation_euler = (0, -.42, .42); M = Matrix.Translation(rd.location) @ rd.rotation_euler.to_matrix().to_4x4(); top = lambda i: place[i] @ M @ tip; lake.line(n, top, lambda i: Vector((top(i).x, top(i).y, -.02))); lake.rings(n, lambda t: (top(0).x, top(0).y, 0), (.3, 1.7, 3.0), .5)
    F.rig((0, 0, .8), 30, 105, (1.0, .82, .62), (1.0, .60, .34)); mist(1.1); props.dust(n, ((-1.6, -2.5, .1), (1.6, 2, 2.2)), 50, .0016) if not F.PLAIN else None
    F.shoot(F.path([(0, (1.42, -2.45, .86)), (1.3, (1.10, -2.72, .92)), (n / 60, (.72, -3.05, 1.02))], n), F.path([(0, (.14, 0, .72)), (1.3, (.06, 0, .78)), (n / 60, (.02, 0, .84))], n), 30, [place[i] @ Vector((-.3, 0, .8)) for i in range(n)], 4.5); return dict(aboard_heads(place, DAD=d), CAP=[place[i] @ Vector((.84, 0, SEAT + .62)) for i in range(n)])


def shot58(n):
    lake.golden(); lake.water(n, (.012, .028, .034), .045, .9); around(n, 1.0, (.74, .42, .26)); ship, place = talk(n, "grandpa", "oldgrandpa", True); hold = {}
    def crew():
        g = bench(Actor("grandpa", "oldgrandpa", n, hands=("hold", "pinch"))); c = lake.card("son1.jpg", .15, None, .006); g.do("handR", (0, (-.12, -.32, .30)), (2.35, (-.12, -.32, .30)), (2.75, (-.13, -.40, .20)), (3.2, (-.12, -.44, .24)), (4.4, (-.15, -.34, .12)))
        g.do("lean", (0, .08), (1.5, .08), (2.0, -.02), (2.4, .02), (2.8, .22), (4.4, .20)).do("head", (0, (.0, .20, .0)), (.60, (.02, .22, .03)), (.95, (0, .06, .05)), (1.45, (.0, .10, .03)), (1.75, (.10, -.12, .04)), (2.25, (.10, -.08, .05)), (2.42, (.08, .06, .03)), (2.60, (.0, .04, .05)), (3.4, (.02, .0, .09)), (4.4, (.0, .02, .08))).do("talk", (0, 0), (2.68, 0), (2.78, .8), (3.55, .8), (3.7, 0)).do("smile", (0, .3), (1.9, .7), (2.8, 1.0), (4.4, 1.0)).do("brow", (0, .3), (1.8, .8), (2.4, .4), (2.8, .9), (4.4, .7))
        P = lambda t: track([[0, .34], [1.50, .34], [2.05, 1.02], [9, 1.00]], t); Y = lambda t: track([[0, .02], [1.50, .02], [2.05, -.34], [9, -.34]], t); hold["tip"] = fishing(n, g, ship, lambda t: (-.70, .17, .55), Y, P, False, 2.0, lambda t: 0.0); g.raw["worldL"] = [1.0] * n; q = lambda t: Quaternion((0, 0, 1), Y(t)) @ Quaternion((0, 1, 0), -P(t)); g.raw["wL"] = [tuple(Vector((-.70, .17, .55)) + q(i / 60) @ Vector((.02, 0, -.035))) for i in range(n)]; g.raw.pop("worldR"); g.raw.pop("wR"); g.bake()
        animate(c, [tuple(p + Vector((.045, .0, .055))) for p in g.pos["handR"]], [Quaternion((0, 0, 1), math.pi / 2 - .3) @ Quaternion((1, 0, 0), 1.05 - .5 * smooth(2.4, 2.8, i / 60)) for i in range(n)]); return g
    g = lake.aboard(ship, crew); tip = hold["tip"]; top = lambda i: place[i] @ tip[i]; e = lake.bare_end(2.8, dark=True); L = lambda t: track([[0, 1.45], [1.50, 1.45], [2.10, 1.28], [9, 1.26]], t); sw = lambda t: .13 * math.sin((t - 1.65) * 4.2) * smooth(1.55, 1.95, t) * math.exp(-max(0, t - 1.9) * .35); end = lambda i: top(i) + Vector((sw(i / 60) * L(i / 60), 0, -L(i / 60))); animate(e, [end(i) for i in range(n)], [Quaternion((0, 1, 0), sw(i / 60)) for i in range(n)]); lake.line(n, top, lambda i: end(i) + Vector((0, 0, .14)), flat("darkline", (.035, .028, .026), .6), .0024); lake.rings(n, lambda t: (top(int(clamp(t * 60, 0, n - 1))).x, top(int(clamp(t * 60, 0, n - 1))).y, 0), (.1, 1.0, 1.66, 1.90), .55)
    F.rig((0, 0, .8), 34, 130, (1.0, .80, .56), (1.0, .58, .24), -1); mist(.8, (1.0, .66, .40)); props.dust(n, ((-1.6, -2.5, .1), (1.6, 2, 2.2)), 60, .0018) if not F.PLAIN else None
    F.shoot(F.path([(0, (.72, -3.05, 1.02)), (1.5, (.64, -3.35, 1.10)), (n / 60, (.52, -3.75, 1.20))], n), F.path([(0, (.02, 0, .84)), (1.5, (.08, 0, .96)), (n / 60, (.08, 0, 1.02))], n), 30, [place[i] @ Vector((-.3, 0, .8)) for i in range(n)], 4.5); return dict(aboard_heads(place, GRANDPA=g), END=[end(i) for i in range(n)])


SHOTS = {k: v for k, v in ((i, globals().get("shot%d" % i)) for i in range(51, 60)) if v}
F.FR.update(FR); F.SHOTS.update(SHOTS)
