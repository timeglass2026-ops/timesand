"""film3d.dad: "300 NOTES. THE SAME WORD ON EVERY ONE." - shots 21-30, second film

A girl buries a jar with DAD on it. Forty years later he digs it up: three hundred notes, "LATER" on every one.
On the back of each: good for one afternoon with Dad.   python film.py --shot 21 --frame 0 --out x"""
import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector

import cars
import city
import den
import film as F
import look
import props
import town
import yard
from actor import Actor
from base import *
from city import light

FR = {21: 180, 22: 234, 23: 84, 24: 90, 25: 102, 26: 174, 27: 246, 28: 126, 29: 138, 30: 204}
GIRL, MAN = .66, 1.0


def kneel(a, drop=-.42, wide=.10):
    """down on both knees"""
    a.do("hip", (0, (0, .02, drop)))
    for s, g in (("L", 1), ("R", -1)):
        a.do("foot" + s, (0, (g * wide, .40, .035))).do("pitch" + s, (0, 1.25)).do("toe" + s, (0, 0.0)).do("knee" + s, (0, (g * .10, -1, -.55)))
    return a


def hands_on(a, n, at, gap, back=.045, up=0.0, on=lambda t: 1.0):
    """both hands on the sides of a thing whose middle runs along at(i); gap = half its width"""
    for s, g in (("L", 1), ("R", -1)):
        a.raw["w" + s] = [tuple(Vector(at(i)) + Quaternion((0, 0, 1), 0) @ Vector((g * gap, back, up))) for i in range(n)]; a.raw["world" + s] = [on(i / 60) for i in range(n)]


def heads(**kw):
    return {k: [p + Vector((0, 0, .34 * a.k)) for p in a.pos["head"]] for k, a in kw.items()}


# ------------------------------------------------------------------ 21: my daughter buried a jar
def shot21(n):
    yard.sky_summer(1.0); yard.lawn(n, free=((0, .42, .20),)); yard.oak(n); yard.fence(); yard.house(n); yard.far(); lamp = yard.barn_lamp(1.25, 15); lamp.location = (-.50, .02, 0)
    g = Actor("girl", "girl", n, scale=GIRL, hands=("hold", "hold")); g.do("y", (0, .40), (1.05, .40), (1.9, .27), (2.2, .27), (2.8, .36)); kneel(g); K = 1.22; J = Vector((0, -.02, 0))
    z = lambda t: track([[0, .165], [.75, .185], [1.05, .20], [1.95, -.275, "inout"], [9, -.275]], t); jar = lambda t: Vector((.015 * math.sin(t * 2.1), -.02, z(t)))
    r, _ = yard.jar(None, 1.0, True, K); animate(r, [jar(i / 60) for i in range(n)], [Quaternion((0, 0, 1), .10 * math.sin(i / 60 * 1.4)) @ Quaternion((1, 0, 0), .10 * (1 - smooth(.9, 1.3, i / 60))) for i in range(n)])
    hold = lambda t: 1 - smooth(1.98, 2.35, t); hands_on(g, n, lambda i: jar(i / 60) + Vector((0, 0, .165)), .128, .035, .0, hold); g.do("handL", (0, (.20, -.30, .05))).do("handR", (0, (-.20, -.30, .05)))
    g.do("lean", (0, .42), (.8, .40), (1.05, .42), (1.9, 1.12), (2.25, .80), (2.7, .30)).do("head", (0, (.0, .16, .05)), (.55, (.02, .12, -.04)), (.85, (.0, .02, .0)), (1.3, (0, .12, 0)), (1.95, (0, .06, .03)), (2.4, (-.30, -.24, .03)), (3, (-.38, -.30, .04)))
    g.do("sad", (0, .35), (.8, .7), (3, .95)).do("frown", (0, -.35), (.8, -.6), (3, -.75)).do("brow", (0, .15), (3, .35)).do("eye", (0, (0, -.5)), (2.1, (0, -.4)), (2.4, (-.2, .3))); g.bake()
    b = yard.ball(.105); b.location = (.70, -.06, .165 + .06); b.rotation_euler = (.5, .3, .2); s = yard.shovel(); s.scale = (.62,) * 3; s.location = (.66, .34, -.02); s.rotation_euler = (.10, -.22, .5)
    yard.fireflies(n, ((-1.5, -.7, .12), (1.7, 4.0, 1.7)), 40); F.rig((0, .3, .5), 16, 46, rc=(1.0, .55, .28)); F.air(.006, (1.0, .74, .52), ((-14, -7, -.4), (14, 24, 9)))
    F.shoot(F.path([(0, (.16, -1.02, .47)), (.9, (.20, -1.16, .52)), (2.0, (.40, -2.02, .86)), (3.0, (.46, -2.45, 1.02))], n), F.path([(0, (.0, .12, .43)), (.9, (.0, .14, .44)), (2.0, (.05, .5, .62)), (3.0, (.10, .8, .82))], n), [track([[0, 30], [1, 30], [3, 27]], i / 60) for i in range(n)], [Vector((0, -.05, .32)).lerp(Vector((0, .35, .55)), smooth(1.5, 2.2, i / 60)) for i in range(n)], 3.0)
    return heads(GIRL=g)


# ------------------------------------------------------------------ 22: three hundred notes with the same word
def shot22(n):
    yard.sky_autumn(1.0); yard.lawn(n, ((.050, .046, .018), (.075, .062, .022)), (.22, .17, .060), blades=40000, high=.085, wind=1.3, free=((0, .72, .34), (-.62, .10, .16))); yard.oak(n, leaf=((.20, .055, .010), (.46, .17, .022)), dens=8000, wind=1.6); yard.fence(); yard.house(n); yard.far(((.050, .034, .022), (.040, .038, .030), (.060, .032, .020)), (.05, .07, .14), .45); yard.fallen(620)
    lamp = yard.barn_lamp(1.55, 34); lamp.location = (-.62, .06, 0); s = yard.shovel(); s.location = (.74, .30, -.10); s.rotation_euler = (.06, .16, -.4)
    g = Actor("grandpa", "oldgrandpa", n, hands=("hold", "hold")); g.do("y", (0, .66)); kneel(g, -.42, .12); K = 1.28; OPEN = 1.32
    z = lambda t: track([[0, -.22], [.62, .20, "out"], [.95, .17], [1.3, .19], [OPEN + .10, .15], [9, .165]], t); jar = lambda t: Vector((.02 * math.sin(t * 2.3), .10 - .07 * smooth(.1, .7, t), z(t)))
    r, lid = yard.jar(None, 1.0, True, K, True); animate(r, [jar(i / 60) for i in range(n)], [Quaternion((0, 0, 1), .06 * math.sin(i / 60 * 1.7)) @ Quaternion((1, 0, 0), .07) for i in range(n)])
    # the lid turns, jumps and flies
    lo, lq = [], []
    for i in range(n):
        t = i / 60 - OPEN; u = max(0.0, t); h = 1.9 * u - 4.9 * u * u * .55; lo.append((.95 * u, -.30 * u, .219 + h) if u > 0 else (0, 0, .219)); lq.append(Quaternion((0, 0, 1), 2.4 * smooth(.80, 1.26, i / 60)) @ Quaternion((.6, .8, 0), 9.5 * u))
    animate(lid, lo, lq); on = lambda t: 1.0
    for s_, sg in (("L", 1), ("R", -1)):
        w = []
        for i in range(n):
            t = i / 60; J = jar(t); side = J + Vector((sg * .135, .055, .155)); top = J + Vector((.055, .10, .345)); e = smooth(.64, .82, t) * (1 - smooth(OPEN + .02, OPEN + .16, t)) if sg > 0 else 0; p = side.lerp(top, e); up = smooth(OPEN + .03, OPEN + .22, t) if sg > 0 else 0; w.append(tuple(p.lerp(Vector((.40, .30, .78 + .03 * math.sin(t * 5))), up)))
        g.raw["w" + s_] = w; g.raw["world" + s_] = [1.0] * n
    g.do("lean", (0, .74), (.35, .66), (.65, .30), (1.25, .34), (OPEN + .10, -.14), (2.1, -.04), (3.0, -.10), (4, .02)).do("head", (0, (0, .10, 0)), (.6, (0, .20, .03)), (1.2, (.02, .26, .0)), (OPEN + .08, (0, -.22, 0)), (1.8, (.18, -.34, .05)), (2.5, (-.22, -.36, -.05)), (3.3, (.05, -.12, .03)), (4, (.0, .05, .03)))
    g.do("oh", (0, 0), (OPEN, 0), (OPEN + .08, 1.0), (2.6, .75), (3.3, .2)).do("brow", (0, 0), (OPEN, .1), (OPEN + .08, 1.2), (3, .9)).do("twist", (0, 0), (1.9, .10), (2.7, -.10)); g.bake()
    P = F.path([(0, (-.26, -1.30, .56)), (.7, (-.22, -1.42, .62)), (OPEN, (-.16, -1.66, .72)), (2.0, (.02, -2.55, 1.10)), (3.9, (.16, -2.85, 1.24))], n); O = jar(OPEN) + Vector((0, 0, .30)); yard.whirl(n, OPEN + .02, O, 120, P, 3.0, .200, .05, 1.05, [p + Vector((0, -.1, -.02)) for p in g.pos["head"]])
    f = light("POINT", O + Vector((0, -.04, .06)), 0, (1, .68, .32), .06, name="lantern", shadow=False); curve(f.data, "energy", 0, [20 * smooth(OPEN - .02, OPEN + .05, i / 60) * math.exp(-1.5 * max(0, i / 60 - OPEN)) for i in range(n)]); F.rig((0, .5, .8), 34, 80, rc=(.40, .56, 1.0)); F.air(.006, (.70, .80, 1.0), ((-14, -7, -.4), (14, 24, 9)))
    F.shoot(P, F.path([(0, (-.02, .10, .28)), (.7, (0, .15, .42)), (OPEN, (0, .20, .52)), (2.0, (.02, .4, .98)), (3.9, (.02, .4, 1.02))], n), [track([[0, 30], [1.4, 30], [3.9, 28]], i / 60) for i in range(n)], [Vector((0, .0, .35)).lerp(Vector((0, .5, .95)), smooth(OPEN, 1.9, i / 60)) for i in range(n)], 3.4)
    return heads(GRANDPA=g)


# ------------------------------------------------------------------ 23, 24, 25: "Later."
def with_ball(n, a, off=(0, -.02, 0), k=.105):
    """the ball sits between both hands"""
    b = yard.ball(k); p = [(x + y) / 2 for x, y in zip(a.pos["handL"], a.pos["handR"])]; animate(b, [q + Quaternion((0, 0, 1), a.yaw[i]) @ Vector(off) for i, q in enumerate(p)], [Quaternion((1, .3, 0), .5 + .3 * math.sin(i / 60 * 2)) for i in range(n)]); return b


def shot23(n):
    M, S = town.street(skip=(0, 1, 3)); town.sky_dusk(1.0); F.lit_windows(S, F.evening([25, 27, 29, 23])); X, Y = 5.35, -6.65; c = cars.pickup(hood_open=True); c.drive([X] * n, y=Y); c.hood.rotation_euler = (0, math.radians(-54), 0); EX = X + 1.42
    g = Actor("grandpa", "grandpa", n, hands=("open", "hold")); g.ground = lambda x, y: -.16; tn = lambda t: math.sin(t * 9.5); g.do("x", (0, EX + .05)).do("y", (0, Y + 1.18)).do("yaw", (0, .05)).do("lean", (0, .52), (.35, .50), (.6, .40), (1.4, .54)); g.do("handR", *[(t / 10, (-.10 + .035 * tn(t / 10), -.36, .02 + .05 * tn(t / 10 + .2)), "lin") for t in range(0, 15)]); g.do("handL", (0, (.17, -.38, .04)), (.22, (.17, -.38, .04)), (.46, (.40, -.24, .50)), (.60, (.46, -.22, .46)), (.74, (.38, -.24, .50)), (.90, (.46, -.22, .46)), (1.3, (.30, -.32, .20))); g.do("head", (0, (.08, .26, .03)), (.4, (.16, .20, -.04)), (1.4, (.02, .28, .02))).do("talk", (0, 0), (.24, .1), (.32, 1), (.42, .3), (.52, .9), (.66, 0)); g.bake(); w = F.wrench(); props.carry(w, g, "R", (0, -.05, 0), lambda i: (.5, .5 * tn(i / 60), 0))
    k = Actor("girl", "girl", n, scale=GIRL, hands=("hold", "hold")); k.ground = lambda x, y: -.16; k.do("x", (0, EX + 1.46)).do("y", (0, Y + .30)).do("yaw", (0, -1.02), (.75, -.98), (1.4, -.60)); up = lambda a, b, d: (("handL", a), ("handR", (-a[0], a[1], a[2])))
    k.do("handL", (0, (.115, -.34, .50)), (.30, (.115, -.35, .56)), (.70, (.115, -.34, .52)), (1.10, (.115, -.24, .16)), (1.4, (.115, -.24, .14))).do("handR", (0, (-.115, -.34, .50)), (.30, (-.115, -.35, .56)), (.70, (-.115, -.34, .52)), (1.10, (-.115, -.24, .16)), (1.4, (-.115, -.24, .14)))
    k.do("hip", (0, (0, 0, .015)), (.15, (0, 0, -.03)), (.30, (0, 0, .02)), (.45, (0, 0, -.02)), (.62, (0, 0, .0)), (1.2, (0, 0, -.02))).do("head", (0, (-.10, -.24, .06)), (.6, (-.10, -.26, -.03)), (1.05, (.12, .16, .05)), (1.4, (.16, .24, .06))).do("grin", (0, 1.0), (.55, .9), (.85, 0)).do("sad", (.7, 0), (1.0, 1.0)).do("brow", (0, .9), (.6, .8), (1.0, .2)).do("frown", (.6, 0), (1.0, -.7)).do("lean", (0, -.04), (1.2, .08)); k.bake(); with_ball(n, k)
    props.dust(n, ((EX - 3, -9, .3), (EX + 3, -4, 4)), 50) if not F.PLAIN else None; F.main_air(.0045); F.rig((EX + .7, Y + .8, 1.0), 85, 200, rc=(.42, .55, 1.0))
    F.shoot(F.ease((EX + 1.75, -11.3, 1.12), (EX + 1.55, -10.7, 1.08), n), F.ease((EX + .72, Y + .8, .92), (EX + .78, Y + .8, .90), n), 41, (EX + .8, Y + .7, 1.0), 3.0); return heads(GRANDPA=g, GIRL=k)


def shot24(n):
    M = city.mats(); TZ = .76; wd = city.wood("deskwood", (.12, .055, .025), 1.3, .30, 0); dk = city.wood("darkwood", (.055, .026, .014)); q = Mesh(); q.box((0, 0, TZ - .03), (1.7, .80, .06), wd)
    for a in (-.62, .62):
        q.box((a, 0, TZ / 2 - .03), (.42, .74, TZ - .06), dk)
        for i in range(3):
            q.box((a, .375, .16 + i * .22), (.38, .02, .19), wd); q.box((a, -.375, .16 + i * .22), (.38, .02, .19), wd)
    q.box((0, -.34, .40), (.84, .03, .62), dk); q.obj("desk", None, .008, 2); W0 = 1.9; wl = city.stone("officewall", (.075, .095, .115), .7, .08); r = Mesh(); fx, fz, fw, fh = -.35, 1.72, 1.35, 1.35
    for x0, x1, z0, z1 in ((-3, fx - fw / 2, 0, 3.1), (fx + fw / 2, 3, 0, 3.1), (fx - fw / 2, fx + fw / 2, 0, fz - fh / 2), (fx - fw / 2, fx + fw / 2, fz + fh / 2, 3.1)):
        r.box(((x0 + x1) / 2, W0 + .1, (z0 + z1) / 2), (x1 - x0, .2, z1 - z0), wl)
    r.box((-2.4, 0, 1.5), (.2, 5, 3.2), wl); r.box((2.4, 0, 1.5), (.2, 5, 3.2), wl); r.box((0, 0, 3.12), (6, 7, .1), flat("officeceil", (.05, .06, .075), .9)); r.box((0, 0, -.05), (6, 7, .1), city.wood("officefloor", (.075, .042, .024))); r.obj("room"); fr = Mesh(); y = W0 - .02
    for s in (-1, 1):
        fr.box((fx + s * fw / 2, y, fz), (.09, .12, fh + .09), dk); fr.box((fx, y, fz + s * fh / 2), (fw + .09, .12, .09), dk)
    fr.box((fx, y + .03, fz), (.045, .04, fh), dk)
    for i in range(15):                                                       # a blind, half open
        fr.box((fx, y - .05, fz + fh / 2 - .05 - i * .048), (fw - .04, .040, .004), flat("slats", (.38, .40, .42), .5), Matrix.Translation((fx, y - .05, fz + fh / 2 - .05 - i * .048)) @ Matrix.Rotation(.5, 4, "X") @ Matrix.Translation((-fx, -y + .05, -(fz + fh / 2 - .05 - i * .048))))
    fr.obj("frame", None, .006); city.sky((.008, .016, .05), (.035, .060, .15), (.10, .15, .26), 1.8, .5); city.far_city(1.6, 22, 1.0, (.02, .03, .07))
    cb = Mesh(); cb.box((1.45, W0 - .28, .68), (.95, .50, 1.36), flat("cabinet", (.10, .13, .13), .4, .5)); [cb.box((1.45, W0 - .54, .22 + i * .33), (.88, .02, .30), flat("cabinet2", (.13, .16, .16), .38, .5)) for i in range(4)]; [cb.box((1.45, W0 - .56, .26 + i * .33), (.16, .02, .03), M["brass"]) for i in range(4)]; cb.obj("cabinet", None, .008)
    for j, (x, y_, h, a) in enumerate(((.66, -.12, 12, .1), (.36, .16, 26, -.2), (.64, .20, 34, -.08), (1.42, W0 - .3, 14, .15), (-.02, -.24, 3, .25))):                     # paper mountains
        st = Mesh(); [st.box((.012 * (rnd(i, j) - .5) + 0, .012 * (rnd(i, j + 5) - .5), .004 + i * .0088), (.22, .30, .0076), props.paper_mat("stack%d" % (i % 3), (.78 - .06 * (i % 3), .75 - .06 * (i % 3), .68 - .07 * (i % 3)))) for i in range(h)]; o = st.obj("stack"); o.location = (x, y_, TZ if j != 3 else 1.36); o.rotation_euler = (0, 0, a)
    LX, LY = -.60, .06; L = empty("desklamp", None, (LX, LY, TZ), (0, 0, .35)); q = Mesh(); q.lathe([(.001, 0), (.085, 0), (.080, .018), (.012, .03), (.010, .34)], M["brass"], 24); q.obj("foot", L); q = Mesh(); rr = [[(-.16 + .32 * i / 12, .075 * math.cos(a), .34 + .070 * math.sin(a)) for i in (0, 12)] for a in [math.pi * k / 14 for k in range(15)]]; q.loft(rr, flat("lampgreen", (.015, .16, .075), .2, 0, Coat_Weight=1.0, Emission_Color=(.03, .40, .16, 1), Emission_Strength=.5), False, False); o = q.obj("shade", L); k_ = o.modifiers.new("t", "SOLIDIFY"); k_.thickness = .006
    light("AREA", (LX, LY, TZ + .335), 9.0, (1, .80, .52), .22, look=(LX, LY, 0), name="lamp"); light("POINT", (LX, LY, TZ + .30), 3.4, (1, .80, .52), .05, name="lamp"); light("AREA", (-1.0, -.75, 1.25), 9, (1, .80, .54), .35, look=(-.15, .5, 1.25), name="key")
    ph = empty("phone", None, (-.30, -.18, TZ), (0, 0, .2)); blk = flat("bakelite", (.010, .010, .012), .14, 0, Coat_Weight=1.0); q = Mesh(); q.box((0, 0, .045), (.20, .19, .09), blk, None, .62); q.cyl((0, -.072, .058), (0, -.052, .096), .060, blk, 28); q.cyl((0, -.079, .062), (0, -.074, .071), .052, M["brass"], 28); [q.box((s * .045, .01, .105), (.02, .05, .04), blk) for s in (-1, 1)]; q.obj("phone", ph, .010, 3)
    g = Actor("grandpa", "grandpa", n, hands=("hold", "hold")); g.do("x", (0, -.17)).do("y", (0, .62)).do("yaw", (0, .16)).do("hip", (0, (0, .02, -.29))).do("footL", (0, (.13, -.35, 0))).do("footR", (0, (-.13, -.30, 0))).do("lean", (0, .20), (.5, .16), (1.5, .22)); g.do("handR", (0, (-.215, -.12, .60))).do("poleR", (0, (-.75, .3, -.6))); g.do("handL", (0, (.17, -.34, .15)), (.20, (.17, -.34, .15)), (.44, (.34, -.32, .52)), (.60, (.40, -.31, .50)), (.76, (.33, -.32, .53)), (.95, (.39, -.31, .50)), (1.4, (.20, -.34, .18)))
    g.do("head", (0, (-.10, .16, .10)), (.4, (-.02, .16, .10)), (1.5, (-.16, .20, .10))).do("talk", (0, .8), (.10, .1), (.24, .1), (.32, 1), (.42, .3), (.52, .9), (.66, 0), (.9, .9), (1.05, .1), (1.2, .8)).do("frown", (0, .4)); g.bake()
    h = empty("handset"); q = Mesh(); arc = [(0, .030 - .040 * math.sin(math.pi * i / 10), -.085 + .17 * i / 10) for i in range(11)]; q.pipe(arc, .0125, blk, 12); [q.cyl((0, .022, z), (0, .055, z), .029, blk, 20) for z in (-.085, .085)]; q.obj("handset", h); animate(h, [p + Vector((.035, -.01, .0)) for p in g.pos["handR"]], [Quaternion((0, 0, 1), g.yaw[i] + 1.75) @ Quaternion((1, 0, 0), .30) for i in range(n)])
    k = Actor("girl", "girl", n, scale=GIRL, hands=("hold", "hold")); k.do("x", (0, .47)).do("y", (0, -.86)).do("yaw", (0, -2.55), (.50, -2.55), (.96, -.40), (1.5, -.10), f=2.6, z=.85); k.do("handL", (0, (.115, -.30, .44)), (.5, (.115, -.30, .46)), (1.0, (.115, -.24, .17)), (1.5, (.115, -.24, .14))).do("handR", (0, (-.115, -.30, .44)), (.5, (-.115, -.30, .46)), (1.0, (-.115, -.24, .17)), (1.5, (-.115, -.24, .14)))
    k.do("head", (0, (0, -.22, .04)), (.55, (0, -.20, -.04)), (1.05, (.0, .16, .05)), (1.5, (0, .24, .04))).do("sad", (0, .3), (.7, 1.0)).do("frown", (0, 0), (.7, -.75)).do("brow", (0, .3)).do("footL", (0, (.095, -.01, 0)), (.55, (.095, -.01, 0)), (.95, (.095, .01, 0))); k.bake(); with_ball(n, k)
    light("AREA", (-1.6, -2.2, 1.9), 34, (.52, .68, 1.0), 1.0, look=(.2, -.7, .8), name="key"); light("AREA", (fx, W0 - .15, 1.75), 60, (.40, .58, 1.0), 1.1, look=(.2, -1.0, .6), name="moon"); light("AREA", (2.0, -1.4, 1.9), 26, (.60, .70, 1.0), .7, look=(.3, -.9, .7), name="rim"); props.dust(n, ((-1.2, -1.6, .4), (1.2, 1.4, 2.2)), 40, .0011, (.7, .8, 1.0), .5) if not F.PLAIN else None; F.air(.020, (.75, .85, 1.0), ((-2.3, -4, 0), (2.3, 1.85, 3.0)))
    F.shoot(F.ease((.30, -3.00, 1.32), (.34, -2.72, 1.22), n), F.ease((.10, -.1, 1.06), (.16, -.1, 1.02), n), 37, [Vector((-.1, .4, 1.2)).lerp(Vector((.47, -.90, .80)), smooth(.55, .95, i / 60)) for i in range(n)], 3.6); return heads(GRANDPA=g, GIRL=k)


def shot25(n):
    yard.sky_snow(1.0); yard.lawn(n, deep=0, blades=0); yard.oak(n, dens=0, wind=.6); yard.fence(); yard.house(n, lit=.8); yard.far(((.10, .11, .13), (.13, .14, .16), (.08, .09, .11)), (.45, .50, .60), .45); town.snow_all(.98); yard.snowman((-.86, 1.02, 0), .92)
    k = Actor("girl", "wintergirl", n, scale=GIRL, hands=("hold", "hold")); k.do("x", (0, .42)).do("y", (0, .30)).do("yaw", (0, -.50), (.45, -.30), (1.0, .55), (1.7, .75)); k.do("handL", (0, (.115, -.33, .46)), (.25, (.115, -.34, .52)), (.55, (.115, -.33, .50)), (1.0, (.115, -.24, .16)), (1.6, (.115, -.24, .13))).do("handR", (0, (-.115, -.33, .46)), (.25, (-.115, -.34, .52)), (.55, (-.115, -.33, .50)), (1.0, (-.115, -.24, .16)), (1.6, (-.115, -.24, .13)))
    k.do("head", (0, (-.30, -.20, .04)), (.4, (-.18, -.22, .03)), (.9, (.30, -.10, .02)), (1.3, (-.25, .18, .05)), (1.7, (-.45, .24, .05))).do("grin", (0, 1.0), (.45, .8), (.75, 0)).do("sad", (.6, 0), (.95, 1.0)).do("brow", (0, .8), (.9, .2)).do("frown", (.6, 0), (1.0, -.75)); k.bake(); with_ball(n, k)
    g = Actor("grandpa", "grandpa", n, hands=("open", "hold")); g.walk(-.40, 2.0, [(-1.22, 1.50), (2.45, 1.12)], .46); g.do("handL", (0, (.25, -.06, .03)), (.18, (.25, -.06, .03)), (.42, (.33, -.20, .62)), (.56, (.40, -.18, .62)), (.70, (.32, -.20, .64)), (.86, (.40, -.18, .62)), (1.2, (.27, -.06, .05))); g.do("head", (0, (-.25, .06, 0)), (.35, (-.45, .10, .03)), (.9, (-.10, .10, 0)), (1.6, (0, .12, 0))).do("talk", (0, 0), (.24, .1), (.32, 1), (.42, .3), (.52, .9), (.66, 0)); g.do("lean", (0, .10)); g.bake()
    bx = empty("lunchbox"); q = Mesh(); q.box((0, 0, -.11), (.11, .27, .18), flat("lunch", (.035, .070, .095), .35, .6)); q.pipe([(0, -.05, -.02), (0, -.04, .015), (0, .04, .015), (0, .05, -.02)], .007, flat("lunch2", (.5, .48, .44), .3, 1.0), 8); q.obj("box", bx, .012, 3); animate(bx, [p + Vector((0, 0, -.01)) for p in g.pos["handR"]], [Quaternion((0, 0, 1), g.yaw[i] + .06) for i in range(n)])
    P = F.ease((.50, -2.55, .92), (.62, -2.20, .84), n); props.snow(n, ((-5, -2.4, 0), (5, 9, 5.5)), 420, .013, .35, 1.0, lens=P); F.rig((.0, .6, .7), 40, 90, kc=(1.0, .82, .62), rc=(.60, .75, 1.0)); F.air(.010, (.85, .92, 1.0), ((-14, -7, -.4), (14, 24, 9)))
    F.shoot(P, F.ease((-.08, .7, .82), (.06, .6, .76), n), 30, (.1, .5, .8), 3.4); return heads(GRANDPA=g, GIRL=k)


# ------------------------------------------------------------------ 26: I thought she was counting my failures
def pile(at, count, m, seed=0.0, parent=None, w=.150, top=True, spread=.012):
    """a stack of notes, the top one shows its word"""
    r = empty("pile", parent, at); q = Mesh()
    for i in range(count):
        a = (rnd(i, seed) - .5) * .30; q.box((0, 0, 0), (w, w * .633, .0021), props.paper_mat("notepaper%d" % (i % 3), (.80 - .05 * (i % 3), .74 - .06 * (i % 3), .60 - .06 * (i % 3))), Matrix.Translation(((rnd(i, seed + 1) - .5) * spread, (rnd(i, seed + 2) - .5) * spread, .0015 + i * .0025)) @ Matrix.Rotation(a, 4, "Z"))
    q.obj("stack", r); o = yard.note(w, .004, r, m, seed); o.location = (0, 0, count * .0025 + .0022); o.rotation_euler = (0, 0, (rnd(3, seed) - .5) * .4); return r


def low_table(at, w=1.10, d=.56, h=.44):
    X, Y = at; wd = city.wood("tablew2", (.115, .044, .019), 1.1, .20, 0); q = Mesh(); q.box((X, Y, h - .025), (w, d, .05), wd); [q.lathe([(.028, 0), (.020, .06), (.034, .22), (.022, .30), (.036, h - .05)], wd, 18, Matrix.Translation((X + a * (w / 2 - .06), Y + b * (d / 2 - .06), 0))) for a in (-1, 1) for b in (-1, 1)]; q.obj("lowtable", None, .010, 3); return h


def shot26(n):
    den.room(n); g = F.boss(n, "hold", "hold"); TY = -.86; h = low_table((0, TY)); m = yard.note_mat("later.jpg", "later.jpg"); g.do("hip", (0, (0, -.10, -.262))).do("footR", (0, (-.15, -.36, 0))).do("kneeR", (0, (-.25, -1, .3))).do("footL", (0, (.17, -.30, 0))).do("toeL", (0, .1)).do("kneeL", (0, (.25, -1, .3))).do("pitchL", (0, 0)); g.do("yaw", (0, .0))
    for i, (x, y, c) in enumerate(((-.40, -.04, 30), (-.215, -.10, 40), (-.02, -.12, 24), (.175, -.09, 44), (.36, -.03, 32), (-.32, .15, 26), (.30, .15, 36))):
        pile((x, TY + y, h), c, m, i * 3.1)
    j, lid = yard.jar(None, .12, True, 1.18, True); j.location = (-.10, TY + .16, h); lid.location = (.17, .02, .012); r = 5.0
    for i in range(46):                                                       # the rest lies about on the rug
        a, d = 6.283 * rnd(i, r), .62 + .85 * rnd(i, r + 1); x, y = d * math.cos(a), -.95 + d * .75 * math.sin(a)
        if abs(x) < .60 and -1.18 < y < -.50 or y > -.45 and abs(x) < .6:
            continue
        o = yard.note(.150, .012, None, m, i); o.location = (x, y, .022 + .002 * i % .01); o.rotation_euler = (.04 * math.sin(i), .05 * math.cos(i), (rnd(i, r + 2) - .5) * 2.4)
    put = 1.35; g.do("handR", (0, (-.10, -.36, .36)), (.5, (-.10, -.36, .37)), (put, (-.03, -.56, .04)), (put + .25, (-.03, -.56, .05)), (2.2, (-.13, -.38, .30)), (3, (-.13, -.36, .33))).do("handL", (0, (.17, -.38, .27)), (1.3, (.17, -.38, .27)), (2.1, (.10, -.36, .52)), (3, (.095, -.355, .54))).do("poleL", (0, (.75, .4, -.6)))
    g.do("lean", (0, .30), (.6, .32), (put, .50), (2.1, .34), (3, .38)).do("head", (0, (-.04, .06, 0)), (.35, (.14, .08, 0)), (.65, (-.16, .08, .02)), (.95, (.12, .08, 0)), (put, (.02, .16, .02)), (2.1, (.0, .14, .07)), (3, (.0, .20, .06))).do("sad", (0, .8), (3, 1.0)).do("frown", (0, -.5)).do("brow", (0, .2), (2, .5)); g.bake()
    o = yard.note(.165, .010, None, m, 2.0); c = lambda i: g.pos["handR"][i] + Vector((.0, -.055, .010)); animate(o, [c(i) if i / 60 < put + .10 else c(int((put + .10) * 60)) for i in range(n)], [Quaternion((0, 0, 1), .10) @ Quaternion((1, 0, 0), lerp(.85, .06, smooth(.8, put, i / 60))) for i in range(n)])
    den.cane((.62, -.42, .0), (.10, -.10, .3)); a = den.cigar(); a.location = (-.83, -.19, .625); a.rotation_euler = (math.radians(-8), 0, .5); F.cigar_smoke(n, g, "R", lambda i: Vector((-.775, -.30, .645)), -1.8, 9, .5); props.dust(n, ((-1.8, -1.6, .3), (1.8, 1.8, 2.6)), 45, .0012) if not F.PLAIN else None; F.den_light(.95); light("AREA", (.4, -1.9, 1.9), 13, (1, .74, .46), .6, look=(0, TY, h), name="key")
    F.shoot(F.path([(0, (.62, -2.85, 1.26)), (1.4, (.40, -2.68, 1.20)), (2.9, (.16, -2.52, 1.16))], n), F.path([(0, (.02, -.60, .72)), (1.4, (.0, -.50, .80)), (2.9, (.0, -.42, .88))], n), 31, [Vector((0, -.70, .62)).lerp(Vector((0, -.35, 1.05)), smooth(1.6, 2.2, i / 60)) for i in range(n)], 3.2); return heads(GRANDPA=g)


# ------------------------------------------------------------------ 27: then I turned one over
def shot27(n):
    TZ = .60; m = yard.note_mat(); wd = city.wood("tablew3", (.105, .040, .018), 1.0, .22, 0); q = Mesh(); q.box((0, .20, TZ - .03), (2.4, 1.5, .06), wd); q.obj("table", None, .010); f = Mesh(); f.box((0, 0, -.02), (8, 8, .04), city.wood("parquet", (.13, .055, .024), .7, .26)); f.obj("floor"); city.sky((.010, .008, .010), (.030, .018, .014), (.06, .03, .02), 1.0, .2)
    for i, (x, y, c) in enumerate(((-.33, .22, 34), (-.12, .30, 26), (.33, .18, 40), (.12, .32, 30), (-.40, -.02, 12), (.42, -.06, 16), (0, .03, 9))):
        pile((x, y, TZ), c, yard.note_mat("later.jpg", "later.jpg"), i * 3.1, None, .185)
    for i in range(12):
        o = yard.note(.170, .012, None, yard.note_mat("later.jpg", "later.jpg"), i); o.location = ((rnd(i, 1) - .5) * 1.0, -.05 + .62 * rnd(i, 2), TZ + .004 + .0025 * i); o.rotation_euler = (.03 * math.sin(i * 2), .05 * math.cos(i), (rnd(i, 3) - .5) * 1.6)
    j, lid = yard.jar(None, .10, False, 1.1, True); j.location = (.47, .44, TZ); j.rotation_euler = (0, 0, -.35); t = den.tumbler(); t.location = (-.50, .40, TZ)
    g = Actor("grandpa", "oldgrandpa", n, hands=("pinch", "pinch")); g.do("yaw", (0, math.pi)).do("y", (0, -.74)).do("hip", (0, (0, 0, -.27))).do("lean", (0, .22)).do("footL", (0, (.13, -.35, 0))).do("footR", (0, (-.13, -.30, 0)))
    W = .275; H2 = W * .633 / 2; T1, T2 = 1.28, 1.86; rest, up = Vector((0, .03, TZ + .030)), Vector((.0, -.030, TZ + .185)); turn = lambda t: math.pi * track([[0, 0], [T1, 0], [T2, 1, "inout"], [9, 1]], t)
    tilt = lambda t: .52 * smooth(.62, 1.12, t); mid = lambda t: rest.lerp(up, smooth(.62, 1.15, t)) + Vector((0, 0, .030 * math.sin(math.pi * clamp((t - T1) / (T2 - T1))) + .0012 * math.sin(t * 7))); rot = lambda t: Quaternion((1, 0, 0), tilt(t)) @ Quaternion((0, 1, 0), -turn(t)) @ Quaternion((0, 0, 1), .03 * math.sin(t * 1.4) + .16 * (1 - smooth(.6, 1.1, t)))
    o = yard.note(W, .010, None, m, 1.0); animate(o, [mid(i / 60) for i in range(n)], [rot(i / 60) for i in range(n)]); g.raw["worldL"], g.raw["worldR"], g.raw["wL"], g.raw["wR"] = [1.0] * n, [1.0] * n, [], []
    for i in range(n):
        t = i / 60; a = turn(t); c = mid(t); low = rot(t) @ Vector((0, -H2, 0)); low = Vector((0, low.y, low.z)); out = lerp(W / 2, .050, math.sin(a)) + .012            # the fingers keep the lower corners
        right = c + low + Vector((out + .020, -.050, .030 * math.sin(a) - .012)); right = Vector((.30, -.24, TZ + .10)).lerp(right, smooth(.05, .52, t)); left = c + low + Vector((-W / 2 - .032, -.050, -.012)); left = Vector((-.30, -.26, TZ + .075)).lerp(left, smooth(T2 - .30, T2 + .10, t)); g.raw["wR"].append(tuple(right)); g.raw["wL"].append(tuple(left))
    g.bake()
    for q_ in [x for x in bpy.data.objects if x.parent is not None and (x.parent == g.head or (x.parent.parent is not None and x.parent.parent == g.head))]:
        q_.hide_render = True
    light("AREA", (-.75, .75, TZ + 1.0), 13, (1, .72, .42), .45, look=(0, 0, TZ + .1), name="key"); light("AREA", (.1, -.70, TZ + 1.15), 9, (1, .84, .64), .6, look=(0, 0, TZ + .1), name="key"); fl = light("POINT", (1.1, .9, TZ + .35), 12, (1, .42, .12), .2, name="fire"); curve(fl.data, "energy", 0, [12 + 2.2 * math.sin(i / 60 * 8.3) + 1.6 * math.sin(i / 60 * 13.7 + 1) for i in range(n)]); props.dust(n, ((-.5, -.3, TZ + .05), (.5, .6, TZ + .6)), 40, .0006) if not F.PLAIN else None
    F.shoot(F.path([(0, (.03, -.52, TZ + .78)), (1.1, (.02, -.46, TZ + .74)), (2.0, (.0, -.40, TZ + .68)), (4.1, (.0, -.355, TZ + .620))], n), F.path([(0, (.0, .03, TZ + .03)), (1.1, (.0, -.01, TZ + .10)), (2.0, (.0, -.035, TZ + .17)), (4.1, (.0, -.040, TZ + .18))], n), 40, [mid(i / 60) for i in range(n)], 5.0); return {}


# ------------------------------------------------------------------ 28: she'd written on each
def shot28(n):
    M = city.mats(); TZ = .50; W0 = 1.55; wl = city.stone("girlwall", (.36, .23, .17), .7, .05); r = Mesh(); fx, fz, fw, fh = .58, 1.36, .86, 1.05; wh = flat("nursery", (.70, .66, .58), .5)
    for x0, x1, z0, z1 in ((-2.4, fx - fw / 2, 0, 2.7), (fx + fw / 2, 2.4, 0, 2.7), (fx - fw / 2, fx + fw / 2, 0, fz - fh / 2), (fx - fw / 2, fx + fw / 2, fz + fh / 2, 2.7)):
        r.box(((x0 + x1) / 2, W0 + .1, (z0 + z1) / 2), (x1 - x0, .2, z1 - z0), wl)
    r.box((-2.4, 0, 1.4), (.2, 5, 2.8), wl); r.box((2.4, 0, 1.4), (.2, 5, 2.8), wl); r.box((0, 0, -.05), (6, 6, .1), city.wood("nurseryfloor", (.17, .085, .040))); r.obj("room"); fr = Mesh(); fr.box((0, W0 - .012, .10), (4.8, .03, .20), wh)
    for s in (-1, 1):
        fr.box((fx + s * fw / 2, W0 - .02, fz), (.08, .10, fh + .08), wh); fr.box((fx, W0 - .02, fz + s * fh / 2), (fw + .08, .10, .08), wh)
    fr.box((fx, W0 + .02, fz), (.03, .03, fh), wh); fr.box((fx, W0 + .02, fz), (fw, .03, .03), wh); fr.box((fx, W0 - .06, fz - fh / 2 - .02), (fw + .22, .16, .035), wh); fr.obj("frame", None, .006); cu = Mesh()
    for s in (-1, 1):
        a, b = fx + s * fw * .66, fx + s * fw * .34; cu.loft([[(lerp(a, b, i / 18), W0 - .12 + .028 * math.sin(i * 1.9), z) for i in range(19)] for z in (2.05, .72)], flat("girlcurtain", (.62, .40, .13), .85), False, False)
    cu.obj("curtains"); city.sky((.006, .012, .040), (.020, .036, .095), (.07, .09, .17), 1.7, .4); mo = Mesh(); mo.ball((4.6, 19, 7.0), (.95, .95, .95), glow("moondisc", (.95, .95, .82), 5.0), 28, 18); mo.obj("moon"); tr = Mesh(); [tr.pipe([Vector(p) for p in b], w, flat("nightbough", (.006, .007, .012), .9), 6) for b, w in (([(3.6, 7, .4), (3.2, 7, 2.6), (2.4, 7, 3.6), (1.4, 7, 4.2)], .11), ([(3.2, 7, 2.6), (3.6, 7, 3.9), (3.4, 7, 5.0)], .08), ([(2.4, 7, 3.6), (1.9, 7, 3.4), (1.2, 7, 3.3)], .05))]; tr.obj("bough")
    bd = Mesh(); q_ = flat("quilt", (.30, .055, .050), .9); bd.box((-1.35, W0 - .60, .30), (1.0, 1.1, .20), q_); bd.box((-1.35, W0 - .60, .15), (1.06, 1.16, .16), wh); bd.box((-1.35, W0 - .05, .60), (1.10, .06, .75), wh); bd.box((-1.35, W0 - .22, .46), (.62, .30, .14), flat("pillow", (.78, .74, .66), .9)); bd.obj("bed", None, .05, 4)
    for i, (x, z, a, f, w) in enumerate(((-.50, 1.62, .06, "kupon.jpg", .42), (-.98, 1.42, -.07, "kupon.jpg", .30), (-.56, 1.24, -.04, "later.jpg", .26))):                 # her drawings on the wall
        o = yard.grid("drawing", lambda u, v: ((u - .5) * w, -.004 * math.sin(u * 4), (v - .5) * w * .633), 6, 4, yard.pic_mat(f), None); o.location = (x, W0 - .012, z); o.rotation_euler = (0, a, 0)
    bn = Mesh(); cs = [(.60, .10, .07), (.70, .46, .08), (.16, .30, .34), (.72, .66, .52)]
    for i in range(13):
        x = -1.9 + i * .30; z = 2.20 - .16 * math.sin(math.pi * ((i * .30) % 1.8) / 1.8); bn.add([(x - .09, W0 - .03, z), (x + .09, W0 - .03, z), (x, W0 - .035, z - .19)], [(0, 2, 1), (0, 1, 2)], flat("bunt%d" % (i % 4), cs[i % 4], .85))
    bn.obj("bunting"); q = Mesh(); dw = city.wood("deskpine", (.30, .165, .075), 1.4, .36, 0); q.box((0, -.10, TZ - .02), (1.05, .52, .04), dw); [q.box((a * .48, -.10 + b * .21, TZ / 2 - .02), (.05, .05, TZ - .04), dw) for a in (-1, 1) for b in (-1, 1)]; q.obj("desk", None, .008, 2)
    L = empty("lamp", None, (.40, .02, TZ)); q = Mesh(); q.lathe([(.001, 0), (.060, 0), (.055, .015), (.014, .03), (.020, .08), (.012, .20)], flat("lampfoot", (.62, .16, .10), .3, 0, Coat_Weight=.6), 24); q.obj("foot", L); q = Mesh(); q.lathe([(.115, .185), (.062, .315)], material("nshade", None, Base_Color=(.55, .36, .14, 1), Emission_Color=(1, .56, .20, 1), Emission_Strength=1.6, Roughness=.9), 32); o = q.obj("shade", L); o.visible_shadow = False
    light("POINT", (.40, .02, TZ + .24), 7.5, (1, .62, .30), .06, name="lamp"); light("SPOT", (.40, .02, TZ + .24), 16, (1, .62, .30), .06, look=(.36, -.02, 0), spot=110, blend=.7, name="lampcone")
    g = Actor("girl", "girl", n, scale=GIRL, hands=("hold", "hold")); DROP = 1.10; g.do("y", (0, .32)).do("hip", (0, (0, .0, -.30))).do("footL", (0, (.10, -.30, .0))).do("footR", (0, (-.10, -.26, .0))).do("yaw", (0, .10)); JX = Vector((-.27, -.14, TZ)); pp = Vector((.05, -.05, TZ))
    top = JX + Vector((0, 0, .335)); wr = lambda t: math.sin(t * 27) * (1 - smooth(.42, .55, t)); g.raw["worldL"] = [1.0] * n; g.raw["worldR"] = [1.0] * n; g.raw["wL"] = [tuple((pp + Vector((.050 + .012 * wr(i / 60), .060, .042 + .004 * abs(wr(i / 60)))))) for i in range(n)]
    g.do("wR", (0, tuple(pp + Vector((-.085, .055, .030)))), (.50, tuple(pp + Vector((-.085, .055, .030)))), (.86, tuple(top + Vector((.045, .070, .085)))), (DROP, tuple(top + Vector((.035, .065, .055)))), (DROP + .22, tuple(top + Vector((.050, .080, .10)))), (2.1, tuple(top + Vector((.090, .09, -.06)))))
    g.do("lean", (0, .30), (.45, .30), (.9, .12), (1.3, .16), (2.1, .10)).do("head", (0, (.05, .30, .10)), (.45, (.02, .28, .06)), (.85, (-.30, .16, -.03)), (DROP + .1, (-.28, .18, -.05)), (1.6, (-.05, -.04, .06)), (2.1, (.0, -.06, .06))).do("smile", (0, .3), (.8, .6), (1.4, 1.1)).do("brow", (0, .1), (1.2, .7)).do("eye", (0, (.1, -.5)), (.6, (-.3, -.3)), (1.5, (0, 0))); g.bake()
    cy = empty("crayon"); q = Mesh(); q.cyl((0, 0, 0), (0, 0, .016), .0008, flat("wax1", (.55, .02, .02), .5), 10, .0062); q.cyl((0, 0, .016), (0, 0, .085), .0065, flat("wax1", (.55, .02, .02), .5), 12); q.obj("crayon", cy); animate(cy, [p + Vector((-.012, -.040, -.030)) for p in g.pos["handL"]], [Vector((.35, .50, .80)).to_track_quat("Z", "Y")] * n); ch = Mesh(); cw = flat("chairblue", (.10, .20, .24), .5, 0, Coat_Weight=.3); ch.box((0, .36, .265), (.34, .32, .03), cw); [ch.cyl((x, .36 + y, 0), (x, .36 + y, .26 if y < 0 else .62), .016, cw, 10) for x in (-.14, .14) for y in (-.13, .14)]; [ch.box((0, .50, z), (.30, .02, .055), cw) for z in (.46, .57)]; ch.obj("chair", None, .005); a, _ = yard.jar(None, .82, False, 1.16); a.location = JX; a.rotation_euler = (0, 0, .10)
    o = yard.note(.135, .008, None, yard.note_mat("kupon.jpg", "later.jpg"), 1.0); loc, qt = [], []
    for i in range(n):
        t = i / 60; h = g.pos["handR"][i] + Vector((-.012, -.040, -.020)); flat_ = pp + Vector((0, 0, .004)); u = smooth(.48, .66, t); p = flat_.lerp(h + Vector((0, 0, -.03)), u); q0 = Quaternion((0, 0, 1), math.pi + .1).slerp(Quaternion((0, 0, 1), .15) @ Quaternion((1, 0, 0), 1.35), u)
        if t > DROP:
            v = t - DROP; p = Vector(loc[int(DROP * 60)]) + Vector((0, 0, -1.9 * v * v - .10 * v)); p.z = max(p.z, JX.z + .19); q0 = q0 @ Quaternion((0, 1, 0), .5 * math.sin(v * 9))
        loc.append(p); qt.append(q0)
    animate(o, loc, qt); [setattr(q, "location", (x, y, TZ + .004 + .002 * i)) or setattr(q, "rotation_euler", (0, 0, z)) for i, (q, x, y, z) in enumerate((yard.note(.135, .006, None, yard.note_mat("kupon.jpg", "later.jpg"), 2.0), *v) for v in ((.24, -.20, 2.7), (-.05, -.24, 3.5), (.16, -.27, 3.0)))]
    for i, (x, y, c) in enumerate(((.30, -.10, (.05, .12, .45)), (.33, -.14, (.80, .50, .04)), (.20, -.06, (.08, .32, .08)))):
        q = Mesh(); q.cyl((-.04, 0, .0065), (.035, 0, .0065), .0065, flat("wx%d" % i, c, .5), 12); q.cyl((.035, 0, .0065), (.050, 0, .0065), .0065, flat("wx%d" % i, c, .5), 12, .001); o = q.obj("wax"); o.location = (x, y, TZ); o.rotation_euler = (0, 0, i * 1.3)
    b = yard.ball(.12); b.location = (-.78, .42, .12); light("AREA", (-1.3, -1.9, 1.7), 15, (1, .70, .44), .8, look=(0, .2, .7), name="key"); light("AREA", (fx, W0 - .12, 1.5), 24, (.42, .56, 1.0), .8, look=(0, .2, .6), name="moon"); light("AREA", (-1.0, 1.2, 1.7), 18, (1, .52, .24), .5, look=(0, .3, .8), name="rim"); props.dust(n, ((-.8, -.8, .5), (.8, 1.2, 1.8)), 40, .0009) if not F.PLAIN else None; F.air(.018, (1, .86, .70), ((-2.3, -3.2, 0), (2.3, 1.5, 2.6)))
    F.shoot(F.path([(0, (-.40, -1.50, 1.02)), (1.0, (-.36, -1.36, .98)), (2.1, (-.28, -1.28, .95))], n), F.path([(0, (-.03, .05, .68)), (1.0, (-.06, .05, .69)), (2.1, (-.04, .10, .71))], n), 30, [Vector((0, .20, .80)).lerp(Vector((-.20, -.05, .78)), smooth(.6, .9, i / 60) - .6 * smooth(1.4, 1.8, i / 60)) for i in range(n)], 3.2); return heads(GIRL=g)


# ------------------------------------------------------------------ 29: we share that jar now
def shot29(n):
    den.room(n); g = F.boss(n, "hold", "hold"); g.do("x", (0, -.0)).do("yaw", (0, .34)); m = yard.note_mat("kupon.jpg", "later.jpg")
    d = Actor("daughter", "daughter", n, hands=("hold", "hold")); DX, DY = .86, -.62; d.do("x", (0, DX)).do("y", (0, DY)).do("yaw", (0, -.92), (1.2, -.86), (2.3, -.70)).do("hip", (0, (0, .02, -.33))).do("footL", (0, (.10, -.34, 0))).do("footR", (0, (-.12, -.26, 0))).do("lean", (0, .10), (.8, .20), (1.5, .06), (2.3, .02)); q = Mesh(); q.lathe([(.001, .02), (.25, .02), (.28, .06), (.285, .30), (.25, .355), (.001, .37)], den.leather(), 40, Matrix.Translation((DX + .03, DY + .05, 0))); q.obj("pouf", None, .01)
    J = Vector((.40, -.72, .0)); tb = low_table((J.x - .02, J.y - .02), .44, .40, .46); j, _ = yard.jar(None, .90, False, 1.22, True); j.location = (J.x, J.y, tb); j.rotation_euler = (0, 0, .12)
    TAKE = .95; hand = Vector((.18, -.54, .90)); g.do("handR", (0, (-.30, -.30, .24)), (2.3, (-.26, -.32, .26))); g.raw["worldL"] = [smooth(.30, .75, i / 60) for i in range(n)]; g.do("handL", (0, (.34, -.30, .20))); g.do("wL", (0, tuple(hand + Vector((-.09, .05, -.02)))), (TAKE + .1, tuple(hand + Vector((-.09, .05, -.02)))), (1.6, (.02, -.52, .86)), (2.3, (.02, -.52, .87)))
    d.raw["worldR"] = [1.0] * n; d.do("wR", (0, tuple(J + Vector((.10, .06, tb + .36)))), (.12, tuple(J + Vector((.10, .06, tb + .36)))), (.70, tuple(hand + Vector((.13, .03, -.02)))), (TAKE + .12, tuple(hand + Vector((.13, .03, -.02)))), (1.6, (.62, -.72, .84)), (2.3, (.62, -.72, .82))); d.do("handL", (0, (.14, -.32, .10)))
    g.do("head", (0, (.22, .14, 0)), (.7, (.24, .10, .03)), (1.3, (.0, .20, .03)), (1.75, (.02, .16, .05)), (2.1, (.34, -.02, .06))).do("smile", (0, .5), (1.4, .9), (2.0, 1.15)).do("brow", (0, .3), (1.6, .9)).do("lean", (0, .02), (.8, .10), (1.6, .02)); d.do("head", (0, (.0, .22, 0)), (.6, (-.10, .02, .03)), (1.4, (-.10, .04, .05)), (2.1, (-.12, -.06, .09))).do("smile", (0, .7), (1.2, 1.1)).do("grin", (1.4, 0), (1.9, .9)).do("brow", (0, .2), (1.4, .8)); g.bake(); d.bake()
    o = yard.note(.215, .010, None, m, 1.0); loc, qt = [], []
    for i in range(n):
        t = i / 60; a = d.pos["handR"][i] + Vector((-.080, -.03, .06)); b = g.pos["handL"][i] + Vector((.080, -.035, .06)); u = smooth(TAKE - .08, TAKE + .10, t); loc.append(a.lerp(b, u)); qt.append(Quaternion((0, 0, 1), lerp(-.1, .1, u)) @ Quaternion((1, 0, 0), 1.18 + .08 * math.sin(t * 3)))
    animate(o, loc, qt); t = den.tumbler(); t.location = (-.70, -.24, .59); a = den.cigar(); a.location = (-.83, -.12, .625); a.rotation_euler = (math.radians(-8), 0, .5); F.cigar_smoke(n, g, "R", lambda i: Vector((-.775, -.23, .645)), -1.8, 9, .45); den.cane((-.55, -.55, .0), (.08, .12, .3)); props.dust(n, ((-1.8, -1.6, .3), (1.8, 1.8, 2.6)), 45, .0012) if not F.PLAIN else None; F.den_light(1.0); light("AREA", (1.9, -1.9, 1.9), 20, (1, .68, .40), .7, look=(.7, -.6, 1.0), name="key"); light("AREA", (1.9, .7, 1.9), 26, (1, .56, .28), .5, look=(.8, -.6, 1.0), name="rim")
    F.shoot(F.path([(0, (.32, -3.25, 1.34)), (2.3, (.42, -2.92, 1.26))], n), F.path([(0, (.38, -.45, .98)), (2.3, (.42, -.42, 1.02))], n), 33, (.4, -.55, 1.05), 3.6); return heads(GRANDPA=g, DAUGHTER=d)


# ------------------------------------------------------------------ 30: two hundred ninety-nine to go
def shot30(n):
    yard.sky_gold(1.0); BX, BY, BZ = -.17, -1.36, .47; yard.lawn(n, ((.050, .090, .018), (.090, .135, .026)), (.34, .38, .060), deep=0, high=.10, wind=1.2, near=(-3.2, 3.2, -3.4, 7.5), free=((BX, BY, .26),)); yard.oak(n, wind=1.2); yard.fence(); yard.house(n, lit=.35); yard.far(mix=.36, haze=(.52, .36, .24)); q = Mesh(); q.lathe([(.001, -.02), (.27, -.02), (.235, .06), (.215, BZ - .02), (.205, BZ), (.001, BZ)], city.stone("stumpbark", (.10, .070, .045), 6.0, .9), 36, Matrix.Translation((BX, BY, 0))); q.lathe([(.001, BZ + .002), (.198, BZ + .002)][::-1], city.wood("stumptop", (.42, .27, .14), 3.0, .6), 36, Matrix.Translation((BX, BY, 0))); q.obj("stump")
    j, lid = yard.jar(None, .95, True, 1.20, True); j.location = (BX - .02, BY + .02, BZ); j.rotation_euler = (0, 0, .28); o = yard.note(.150, .010, None, yard.note_mat("kupon.jpg", "later.jpg"), 1.0); o.location = (BX + .125, BY - .07, BZ + .050); o.rotation_euler = (1.10, 0, .22)
    G0, D0 = Vector((-.30, 1.55, 0)), Vector((1.02, 1.05, 0)); T = [(-.35, .45, "g"), (.80, 1.55, "d"), (1.95, 2.72, "g"), (3.05, 3.8, "d")]           # throws: start, catch, who throws
    g = Actor("grandpa", "oldgrandpa", n, hands=("open", "open")); g.do("x", (0, G0.x)).do("y", (0, G0.y)).do("yaw", (0, .80)); d = Actor("daughter", "daughter", n, hands=("open", "open")); d.do("x", (0, D0.x)).do("y", (0, D0.y)).do("yaw", (0, -.95)); hold = lambda s: (s * .125, -.33, .27); high = lambda s: (s * .16, -.44, .33); low = lambda s: (s * .125, -.26, .12)
    def act(a, throws, catches, rest):
        for s, sg in (("L", 1), ("R", -1)):
            k = [(-1.0, hold(sg))]
            for t in sorted([(x, "t") for x in throws] + [(x, "c") for x in catches]):
                k += [(t[0] - .26, low(sg)), (t[0], hold(sg)), (t[0] + .13, high(sg)), (t[0] + .45, rest(sg))] if t[1] == "t" else [(t[0] - .28, high(sg)), (t[0], hold(sg)), (t[0] + .14, low(sg))]
            k = [q for i, q in enumerate(k) if i == 0 or q[0] > k[i - 1][0] + .01]; a.do("hand" + s, *k, f=4.2, z=.72)
    act(g, [-.35, 1.95], [1.55, 3.8], lambda s: (s * .47, -.06, .50)); act(d, [.80, 3.05], [.45, 2.72], lambda s: (s * .46, -.08, .46))
    g.do("grin", (0, 1.0)).do("smile", (0, .6)).do("brow", (0, .7)).do("hip", (0, (0, 0, 0)), (1.35, (0, 0, .02)), (1.62, (0, 0, -.06)), (1.90, (0, 0, -.05)), (2.05, (0, 0, .025)), (2.5, (0, 0, 0))).do("head", (0, (.05, -.10, 0)), (.6, (.08, .0, .03)), (1.2, (.0, -.20, 0)), (1.6, (0, .12, 0)), (2.1, (0, -.16, .03)), (2.7, (.10, -.02, .05)), (3.4, (0, -.10, 0))).do("lean", (0, .0), (1.6, .10), (2.05, -.08), (2.6, .0))
    d.do("grin", (0, 1.0)).do("brow", (0, .8)).do("hip", (0, (0, 0, 0)), (.32, (0, 0, .02)), (.55, (0, 0, -.012)), (.78, (0, 0, -.008)), (.92, (0, 0, .03)), (1.4, (0, 0, 0)), (2.6, (0, 0, .015)), (2.8, (0, 0, -.012))).do("head", (0, (.0, -.16, 0)), (.5, (0, .10, 0)), (.95, (0, -.16, .0)), (1.6, (-.05, .0, -.05)), (2.4, (0, -.18, 0)), (2.75, (0, .10, 0)), (3.3, (0, -.12, 0))).do("lean", (0, 0), (.5, .10), (.92, -.08), (1.5, 0)); d.do("side", (0, 0), (1.5, .04), (2.2, -.03)); g.bake(); d.bake()
    b = yard.ball(.12); loc = []; who = {"g": g, "d": d}; between = lambda a, i: (a.pos["handL"][i] + a.pos["handR"][i]) / 2 + Quaternion((0, 0, 1), a.yaw[i]) @ Vector((0, -.045, 0)); at = lambda a, t: between(a, int(clamp(t * 60, 0, n - 1)))
    for i in range(n):
        t = i / 60; p = None
        for a, c, w in T:
            if a + .06 <= t <= c:
                u = (t - a - .06) / (c - a - .06); s, e = at(who[w], a + .06), at(who["d" if w == "g" else "g"], c); p = s.lerp(e, u) + Vector((0, 0, 4 * .62 * u * (1 - u)))
        if p is None:
            last = [q for q in T if q[1] <= t]; p = between(who["d" if last[-1][2] == "g" else "g"], i) if last else between(g, i)
        loc.append(p)
    animate(b, loc, [Quaternion((.8, .5, .2), i / 60 * 5.5) for i in range(n)]); props.leaves(n, ((-3, -1, 0), (3.5, 5, 4)), 10, col=(.30, .34, .05), wind=.5); props.dust(n, ((-2, -2, .2), (2.5, 3, 2.4)), 60, .0022) if not F.PLAIN else None; F.rig((.3, 1.2, 1.1), 55, 230, kc=(1.0, .76, .50), rc=(1.0, .62, .26)); light("AREA", (.5, -2.9, 1.2), 5, (1, .84, .62), .5, look=(BX, BY, BZ + .1), name="key"); F.air(.0085, (1.0, .74, .46), ((-14, -7, -.4), (14, 24, 9)))
    F.shoot(F.path([(0, (.12, -2.62, .82)), (1.7, (.14, -2.80, .90)), (3.4, (.18, -3.05, 1.06))], n), F.path([(0, (.18, .9, .86)), (1.7, (.20, .9, .96)), (3.4, (.24, .9, 1.16))], n), 30, [Vector((BX, BY, .6)).lerp(Vector((.3, 1.2, 1.1)), smooth(.25, .9, i / 60)) for i in range(n)], 3.6); return heads(GRANDPA=g, DAUGHTER=d)


F.FR.update(FR); F.SHOTS.update({k: globals()["shot%d" % k] for k in FR})
