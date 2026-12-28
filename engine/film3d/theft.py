"""film3d.theft: "TWENTY EVERY FRIDAY" - shots 41-48, fourth film

Every Friday night a wife takes a twenty out of her sleeping husband's wallet. He knows, and says nothing. When the bank takes
all they have, she hands him a hammer and nods at the ugly golden lion on the mantel. (It stands there from the first second.)"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

import city
import den
import film as F
import home
import props
from actor import Actor
from base import *
from city import light
from home import BACK, FIRE, LION, SHELF

FR = {41: 198, 42: 192, 43: 168, 44: 192, 45: 150, 46: 288, 47: 126, 48: 192}
ARM = Vector((-.478, -.30, .742))                                               # where the wallet lies: his right armrest


def heads(**kw):
    return {k: [p + Vector((0, 0, .34 * a.k)) for p in a.pos["head"]] for k, a in kw.items()}


def nap(n, look="grandpa", name="grandpa"):
    """he sits deep in his armchair, one leg over the other, hands on the belly"""
    g = Actor(name, look, n, hands=("hold", "hold")); g.do("y", (0, -.19)).do("hip", (0, (0, .02, -.262))).do("lean", (0, -.08)); g.do("footR", (0, (-.11, -.42, 0))).do("kneeR", (0, (-.10, -1, .3))); g.do("footL", (0, (-.17, -.60, .27))).do("toeL", (0, -.10)).do("kneeL", (0, (.55, -1, .5))).do("handL", (0, (.02, -.25, .20))).do("handR", (0, (-.06, -.25, .26))); return g


def breath(n, a, amp=.022, keys=None):
    """a sleeper: chest and head go up and down"""
    a.raw["lean"] = [-.08 + amp * math.sin(i / 60 * 2.6) + (track(keys, i / 60) if keys else 0) for i in range(n)]


def evening(n, bare=False, warm=1.0):
    light("AREA", (-1.5, -2.6, 1.9), 44 * warm, (1, .66, .36), .9, look=(-.3, 0, 1.0), name="key"); light("AREA", (-1.75, 1.2, 1.7), 22, (.62, .62, 1.0), .6, look=(-.4, -.1, 1.0), name="rim"); light("AREA", (.4, 1.2, 2.35), 34 * warm, (1, .58, .28), .6, look=(0, 0, 1.1), name="rim2")
    props.dust(n, ((-1.8, -1.6, .3), (1.8, 1.6, 2.4)), 45, .0012) if not F.PLAIN else None; F.air(.014, (1, .84, .64), ((-2.2, -3.4, 0), (2.2, 1.85, 2.6)))


def thief(n, look="lady", name="wife"):
    """she stands beside the armchair, on tiptoe, one hand at the wallet"""
    w = Actor(name, look, n, scale=.95, hands=("open", "hold")); w.do("x", (0, -1.06)).do("y", (0, .02)).do("yaw", (0, .80)); w.do("footL", (0, (.09, .02, 0))).do("footR", (0, (-.09, -.10, 0))); return w


# ------------------------------------------------------------------ 41: every Friday, twenty dollars
def shot41(n):
    home.room(n, 0); den.armchair(); home.the_lion(); g = nap(n); SN = 1.35; breath(n, g, .022, [[SN - .1, 0], [SN + .08, .07, "in"], [SN + .5, 0]])
    g.do("head", (0, (.10, .22, .12)), (SN - .08, (.10, .24, .12)), (SN + .10, (.20, -.02, .02)), (SN + .45, (.22, .06, -.03)), (SN + 1.0, (.08, .24, .14)), (3.4, (.08, .24, .14))).do("oh", (0, 0), (SN - .05, 0), (SN + .08, .7), (SN + .35, .1), (SN + .6, 0)); g.bake()
    w = thief(n); GR = .16; top = ARM + Vector((-.02, 0, .150)); w.raw["worldR"] = [1.0] * n; w.do("wR", (0, tuple(top + Vector((-.035, .03, .02)))), (GR, tuple(top + Vector((-.035, .03, .02)))), (SN - .08, tuple(top + Vector((-.10, .02, .21)))), (SN + .75, tuple(top + Vector((-.11, .02, .22)))), (2.45, (-1.02, -.24, 1.02)), (3.4, (-1.10, -.22, 1.02)))
    w.do("handL", (0, (.24, -.12, .40)), (SN, (.24, -.12, .40)), (SN + .15, (.16, -.24, .58)), (SN + .8, (.16, -.24, .56)), (2.6, (.22, -.10, .32))); w.do("lean", (0, .40), (SN - .1, .26), (SN + .1, .10), (SN + .8, .10), (2.5, .02), (3.4, .0)); w.do("head", (0, (-.15, .22, .06)), (.7, (-.10, .18, -.04)), (SN, (-.10, .14, 0)), (SN + .12, (.02, -.12, .0)), (SN + .75, (.02, -.06, .04)), (2.35, (-.62, .06, -.06)), (3.4, (-.70, .02, -.10)))
    w.do("oh", (0, 0), (SN, 0), (SN + .1, .8), (SN + .8, .5), (2.2, 0)).do("brow", (0, .1), (SN, .1), (SN + .1, 1.3), (SN + .9, .9), (2.5, .6)).do("smile", (0, .3), (SN, 0), (2.2, 0), (2.6, 1.1)).do("eye", (0, (.2, -.6)), (SN - .02, (.2, -.5)), (SN + .08, (.5, .1)), (2.2, (.5, 0)), (2.5, (-.1, 0))); w.bake()
    wl = home.wallet(4); wl.location = ARM; b = home.twenty(); loc, qt = [], []; r0 = Quaternion((1, 0, 0), math.pi / 2)
    for i in range(n):
        t = i / 60; h = w.pos["handR"][i] + Vector((.055, -.045, -.030)); s = ARM + Vector((.0, -.004, .100)); u = smooth(GR, GR + .12, t); loc.append(s.lerp(h, u)); qt.append((Quaternion((0, 1, 0), .5 * u * smooth(GR, 1.0, t) + .06 * math.sin(t * 9) * u) @ r0))
    animate(b, loc, qt); b.scale = (1.35,) * 3; wl.scale = (1.35,) * 3; evening(n)
    F.shoot(F.path([(0, (-.52, -2.55, 1.30)), (1.2, (-.46, -2.95, 1.32)), (3.4, (-.36, -3.45, 1.36))], n), F.path([(0, (-.50, .0, 1.02)), (1.2, (-.44, .1, 1.08)), (3.4, (-.32, .2, 1.12))], n), 32, [Vector((-.5, -.25, .9)).lerp(Vector((-.3, -.1, 1.1)), smooth(.8, 1.5, i / 60)) for i in range(n)], 4.0); return heads(GRANDPA=g, WIFE=w)


# ------------------------------------------------------------------ 42: for thirty years
BEAT = .345


def shot42(n):
    k = lambda i: min(8, int(i / 60 / BEAT)); u = lambda i: (i / 60 / BEAT) % 1; era = lambda i: k(i) // 3; home.room(n, era); den.armchair(); home.the_lion(); g = nap(n); breath(n, g, .016)
    HEAD = ((.08, .24, .14), (-.06, .26, -.14), (.14, -.10, .06), (.05, .24, -.10), (.12, .22, .15), (-.10, .10, -.16), (.04, -.12, .10), (.10, .26, -.12), (.08, .24, .14)); stair = lambda v: [q for j in range(9) for q in ((j * BEAT - .03 if j else 0, v[j]), (j * BEAT + BEAT - .10, v[j]))]; g.do("head", *stair(HEAD)).do("oh", *stair((0, 0, .8, 0, 0, 0, .9, 0, 0))); g.bake(); top = ARM + Vector((-.02, 0, .150)); b = home.twenty(); wl = home.wallet(4); wl.location = ARM; b.scale = wl.scale = (1.35,) * 3; W = []
    for e, lk in enumerate(("lady", "ladyteal", "ladygold")):
        w = thief(n, lk, "wife%d" % e); w.raw["worldR"] = [1.0] * n; w.raw["wR"] = [tuple((top + Vector((-.035, .03, .02))).lerp(top + Vector((-.12, .02, .26)), smooth(.10, .85, u(i)))) for i in range(n)]
        w.raw["lean"] = [lerp(.40, .20, smooth(.1, .85, u(i))) for i in range(n)]; w.do("head", *stair([((-.15, .20, .05), (-.55, .02, -.10), (.0, .16, .08))[(j + e) % 3] for j in range(9)])).do("smile", (0, .8)).do("brow", (0, .5)).do("handL", *stair([((.24, -.12, .40), (.12, -.26, .56), (.26, -.06, .34))[(j + e) % 3] for j in range(9)])); w.bake(); W.append(w)
        w.show(lambda i, e=e: era(i) == e)
    loc, qt = [], []; r0 = Quaternion((1, 0, 0), math.pi / 2)
    for i in range(n):
        h = W[era(i)].pos["handR"][i] + Vector((.055, -.045, -.030)); loc.append(h); qt.append(Quaternion((0, 1, 0), .4 * u(i)) @ r0)
    animate(b, loc, qt); evening(n); F.shoot(F.path([(0, (-.36, -3.45, 1.36)), (3.2, (-.38, -3.05, 1.32))], n), F.path([(0, (-.32, .2, 1.12)), (3.2, (-.34, .15, 1.10))], n), 32, (-.3, -.1, 1.1), 4.5); return heads(GRANDPA=g)


# ------------------------------------------------------------------ 43: I let her
def shot43(n):
    home.room(n, 1); den.armchair(); home.the_lion(); g = nap(n); PUT = 1.05; lay = ARM + Vector((.03, .02, .075)); mid = Vector((-.10, -.50, .84)); g.raw["worldR"] = [track([[0, 1], [1.75, 1], [2.1, 0]], i / 60) for i in range(n)]; g.raw["worldL"] = [track([[0, 1], [1.45, 1], [1.85, 0]], i / 60) for i in range(n)]
    g.do("wR", (0, tuple(mid + Vector((-.10, 0, -.05)))), (1.25, tuple(mid + Vector((-.10, 0, -.05)))), (1.70, tuple(lay + Vector((0, 0, .02)))), (2.2, tuple(lay + Vector((0, 0, .02))))); g.do("wL", (0, tuple(mid + Vector((.20, -.02, .16)))), (.55, tuple(mid + Vector((.20, -.02, .16)))), (PUT, tuple(mid + Vector((.06, -.01, .09)))), (1.25, tuple(mid + Vector((.07, -.01, .13)))), (1.9, tuple(mid + Vector((.20, .1, -.1)))))
    g.do("lean", (0, .06), (1.2, .08), (1.8, -.02), (2.3, -.08), (3, -.08)).do("head", (0, (-.50, .02, .0)), (.28, (-.50, .02, 0)), (.55, (.34, .02, .03)), (.80, (.0, .22, .0)), (1.25, (-.06, .24, .02)), (1.70, (-.28, .12, -.04)), (2.05, (-.05, -.10, .02)), (2.40, (.10, .22, .14)), (3, (.10, .24, .14))).do("smile", (0, .1), (1.0, .4), (1.5, 1.1), (3, 1.0)).do("brow", (0, .4), (1.2, .9), (2.3, .2)); g.bake()
    wl = home.wallet(3); wl.scale = (1.35,) * 3; b = home.twenty(); b.scale = (1.35,) * 3; r0 = Quaternion((1, 0, 0), math.pi / 2); wp = lambda i: Vector(g.pos["handR"][i]) + Vector((.085, -.035, -.02)); L0, Q0 = [], []
    for i in range(n):
        t = i / 60; u = smooth(1.62, 1.78, t); L0.append(wp(i).lerp(ARM + Vector((0, 0, -.016)), u)); Q0.append(Quaternion((1, 0, 0), .10 * (1 - u)))
    animate(wl, L0, Q0); loc = []
    for i in range(n):
        t = i / 60; h = Vector(g.pos["handL"][i]) + Vector((-.075, -.045, -.02)); loc.append(h.lerp(L0[i] + Vector((0, -.006, .120)), smooth(PUT - .06, PUT + .06, t)))
    animate(b, loc, [r0] * n); evening(n, warm=1.1)
    F.shoot(F.path([(0, (.42, -2.15, 1.16)), (1.6, (.30, -2.30, 1.18)), (3, (.18, -2.75, 1.24))], n), F.path([(0, (-.02, -.1, 1.06)), (3, (-.04, 0, 1.10))], n), 33, [Vector(p) + Vector((0, -.25, 0)) for p in g.pos["head"]], 3.6); return heads(GRANDPA=g)


def cold(n, k=1.0):
    light("AREA", (-1.2, 1.7, 1.6), 60 * k, (.46, .62, 1.0), .9, look=(.1, -.2, .8), name="window"); light("AREA", (-1.0, -2.8, 2.2), 34 * k, (.55, .68, 1.0), 1.2, look=(0, .4, 1.0), name="key"); light("AREA", (2.0, -.6, 2.3), 18 * k, (.60, .66, .95), 1.0, look=(.2, .6, 1.0), name="fill"); props.dust(n, ((-1.8, -1.6, .3), (1.8, 1.6, 2.4)), 50, .0012, (.7, .8, 1.0)) if not F.PLAIN else None; F.air(.014, (.72, .82, 1.0), ((-2.2, -3.4, 0), (2.2, 1.85, 2.6)))


# ------------------------------------------------------------------ 44: the bank took everything
def shot44(n):
    home.room(n, 2, bare=True, fire=0, rain=1.0); home.the_lion(); g = Actor("grandpa", "midgrandpa", n, hands=("relaxed", "relaxed")); w = Actor("wife", "ladygold", n, scale=.95, hands=("relaxed", "relaxed"))
    g.do("x", (0, -.02)).do("y", (0, .86)).do("yaw", (0, .10)).do("head", (0, (-.30, .06, 0)), (1.2, (.10, .12, .02)), (2.4, (.40, .14, .05)), (3.2, (.42, .20, .06))).do("sad", (0, .9)).do("brow", (0, -.1)).do("lean", (0, .03), (2.6, .07)).do("handL", (0, (.24, -.10, .04))).do("handR", (0, (-.30, -.06, .22))); g.bake()
    w.do("x", (0, -.56)).do("y", (0, .92)).do("yaw", (0, .20)).do("head", (0, (-.20, .10, .10)), (1.3, (.15, .12, .14)), (3.2, (.20, .16, .20))).do("sad", (0, .8)).do("handL", (0, (.12, -.24, .22))).do("handR", (0, (-.08, -.25, .20))).do("side", (0, .0), (2.4, .05)); w.bake()
    X = lambda t: -.55 + 1.30 * t; a = Actor("mover1", "mover", n, hands=("hold", "hold")); b = Actor("mover2", "mover", n, hands=("hold", "hold"))
    for m, off in ((a, .92), (b, -.92)):
        m.walk(-1.0, 4.4, [(X(-1.0) + off, -.42), (X(4.4) + off, -.42)], .48, (.1, .1)); m.do("yaw", (0, math.pi / 2)).do("lean", (0, .10 if off < 0 else -.06)).do("head", (0, (.0, .10, 0)), (1.0, (.0 if off > 0 else .75, -.02, 0)), (2.0, (.0 if off > 0 else .85, -.04, .05)), (2.5, (0, .10, 0))); m.raw["worldL"] = m.raw["worldR"] = [1.0] * n; bob = lambda t: .012 * math.sin(t * 13)
        for s, y in (("L", -.12), ("R", -.70)) if off < 0 else (("L", -.12), ("R", -.70)):
            m.raw["w" + s] = [(X(i / 60) + off * .60, y, .60 + bob(i / 60)) for i in range(n)]
        m.bake()
    c = den.armchair(); animate(c, [(X(i / 60), -.42, .24 + .012 * math.sin(i / 60 * 13)) for i in range(n)], [Quaternion((0, 0, 1), -.12) @ Quaternion((0, 1, 0), .05 + .012 * math.sin(i / 60 * 6.5))] * n if False else [Quaternion((0, 0, 1), -.12) @ Quaternion((0, 1, 0), .05 + .014 * math.sin(i / 60 * 6.5)) for i in range(n)])
    p = Mesh(); p.box((FIRE, BACK - .238, 2.10), (.86, .008, .50), flat("noticepaper", (.80, .77, .68), .8)); p.box((FIRE, BACK - .243, 2.105), (.76, .004, .010), flat("noticered", (.55, .020, .016), .6)); p.obj("notice"); rd = flat("noticered", (.55, .020, .016), .6); text("FIRST BANK", .105, rd, .001, None, (FIRE, BACK - .246, 2.215), font=home_font(), bevel=0); text("FORECLOSED", .125, flat("noticeink", (.03, .03, .04), .6), .001, None, (FIRE, BACK - .246, 1.99), font=home_font(), bevel=0); cold(n)
    F.shoot(F.path([(0, (-.30, -3.45, 1.40)), (3.2, (.22, -3.05, 1.42))], n), F.path([(0, (.05, .5, 1.12)), (3.2, (.34, .8, 1.20))], n), 31, [Vector((.0, .3, 1.0)).lerp(Vector((.6, 1.4, 1.3)), smooth(1.8, 2.8, i / 60)) for i in range(n)], 5.0); return heads(GRANDPA=g, WIFE=w)


def home_font():
    import town
    return town.F("AlfaSlabOne-Regular.ttf")


def candle(n, at, k=1.0):
    """a stump on the bare floor, all the light they have"""
    q = Mesh(); q.lathe([(.001, 0), (.055, 0), (.060, .012), (.024, .014), (.024, .15), (.001, .15)], material("waxcandle", None, Base_Color=(.80, .66, .44, 1), Roughness=.5, Subsurface_Weight=.4, Emission_Color=(1, .5, .16, 1), Emission_Strength=.25), 20); o = q.obj("candle"); o.location = at; f = Mesh(); f.lathe([(.001, 0), (.010, .010), (.012, .022), (.006, .045), (.001, .064)], glow("candleflame", (1.0, .56, .16), 14.0), 14); fl = f.obj("flame"); fl.visible_shadow = False
    j = [1 + .10 * math.sin(i / 60 * 17) + .07 * math.sin(i / 60 * 31 + 1) for i in range(n)]; P = Vector(at) + Vector((0, 0, .158)); animate(fl, [P] * n, [Quaternion((0, 1, 0), .10 * math.sin(i / 60 * 5.2))for i in range(n)], [v for v in j]); l = light("POINT", P + Vector((0, 0, .05)), 30 * k, (1, .56, .22), .03, name="candle"); curve(l.data, "energy", 0, [30 * k * v for v in j])


def pair(n):
    """the two of them in the empty room"""
    g = Actor("grandpa", "midgrandpa", n, hands=("open", "hold")); w = Actor("wife", "ladygold", n, scale=.95, hands=("relaxed", "hold")); return g, w


# ------------------------------------------------------------------ 45: she handed me a hammer
def shot45(n):
    home.room(n, 2, bare=True, fire=0, rain=1.0); home.the_lion(); g, w = pair(n); g.do("x", (0, .20)).do("y", (0, .16)).do("yaw", (0, -.80)); w.do("x", (0, -.62)).do("y", (0, .16)).do("yaw", (0, .80)); UP = .38; hp = lambda t: Vector((-.55, -.24, .72)).lerp(Vector((-.25, -.34, .91)), smooth(.02, UP, t))
    w.raw["worldR"] = [1.0] * n; w.raw["wR"] = [tuple(hp(i / 60)) for i in range(n)]; w.do("head", (0, (.0, .10, 0)), (.35, (-.08, .02, .0)), (1.15, (-.08, .0, .0)), (1.45, (.85, -.12, .06)), (1.75, (.85, -.10, .02)), (2.1, (.05, .0, .04))).do("brow", (0, -.4), (1.2, -.4), (1.5, .8)).do("smile", (0, 0), (1.3, 0), (1.9, .8)).do("lean", (0, .04), (.4, .10)).do("handL", (0, (.24, -.06, .06)))
    g.do("head", (0, (.10, .16, .05)), (.45, (.02, .26, .0)), (.95, (.0, .24, .02)), (1.15, (.10, -.06, -.03)), (1.55, (-.55, -.04, .05)), (2.4, (-.60, -.02, .05))).do("oh", (0, 0), (.9, 0), (1.15, .7), (1.7, .25)).do("brow", (0, 0), (.95, .3), (1.15, 1.3)).do("sad", (0, .8), (.9, .5), (1.2, 0)).do("handL", (0, (.24, -.08, .06))).do("handR", (0, (-.22, -.12, .12)), (.9, (-.22, -.12, .12)), (1.3, (-.22, -.28, .34)), (2.4, (-.22, -.28, .34))); g.bake(); w.bake()
    h = home.hammer(); h.scale = (1.35,) * 3; animate(h, [Vector(w.pos["handR"][i]) + Vector((.0, -.035, .05)) for i in range(n)], [Quaternion((0, 1, 0), lerp(1.2, .10, smooth(.02, UP, i / 60)) + .05 * math.sin(i / 60 * 8) * math.exp(-i / 60 * 2)) for i in range(n)]); candle(n, (-.20, -.62, .0), 1.5); cold(n, .30)
    F.shoot(F.path([(0, (-.24, -2.05, 1.22)), (.6, (-.20, -2.0, 1.20)), (2.4, (-.02, -2.55, 1.28))], n), F.path([(0, (-.21, 0, 1.06)), (2.4, (.08, .1, 1.16))], n), 31, [Vector((-.1, -.32, 1.1)).lerp(Vector((.30, .1, 1.2)), smooth(1.0, 1.3, i / 60)) for i in range(n)], 3.4); return heads(GRANDPA=g, WIFE=w)


HIT = 1.95


def flood(n, start, at, count, seed, speed=2.4, width=.5, floor=0.0, t_spread=2.2, fwd=1.0):
    """twenties pour out of a hole, sail down and settle"""
    for i in range(count):
        o = props.bill(); t0 = start + t_spread * (i / count) ** 1.35; a = (rnd(i, seed) - .5) * 2; v = Vector((a * width * 2.6, -(.5 + 1.1 * rnd(i, seed + 1)) * fwd, .5 + 1.5 * rnd(i, seed + 2))) * (speed / 2.4); p = Vector(at) + Vector(((rnd(i, seed + 3) - .5) * .16, 0, (rnd(i, seed + 4) - .5) * .12)); loc, qt, sc = [], [], []; ax = Vector((rnd(i, 8) - .5, rnd(i, 9) - .5, .25)).normalized(); an = 6 * rnd(i, 10); w = 3 + 7 * rnd(i, 7); lie = floor + .008 + .10 * (i / count) * rnd(i, 12)
        for f in range(n):
            t = f / 60
            if t >= t0 and p.z > lie:
                v += (Vector((0, 0, -9.8)) - v * 2.6) / 60; v += Vector((math.sin(t * 6 + i), math.cos(t * 5 + i * 2), 0)) * .045; p = p + v / 60; an += w / 60; p.z = max(p.z, lie)
                if p.z < SHELF + .01 and p.y > 1.30 and p.z > SHELF - .2:
                    p.y -= .02
            loc.append(tuple(p)); qt.append(Quaternion(ax, an) if p.z > lie + .01 else Quaternion((0, 0, 1), an) @ Quaternion((1, 0, 0), .2 * (rnd(i, 13) - .5))); sc.append(1.45 if t >= t0 else .0001)
        animate(o, loc, qt, sc)


def shards(n, t0, at, count=70, seed=5.0):
    """what is left of the lion"""
    g = den.gold()
    for i in range(count):
        q = Mesh(); s = .022 + .050 * rnd(i, seed) ** 2; pts = [Vector((math.cos(a) * s * (.6 + .6 * rnd(i * 7 + j, 1)), math.sin(a) * s * (.6 + .6 * rnd(i * 7 + j, 2)), (rnd(i * 7 + j, 3) - .5) * s * .4)) for j, a in enumerate((0, 1.3, 2.5, 3.8, 5.1))]; q.add(pts + [p + Vector((0, 0, .008)) for p in pts], [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(j, (j + 1) % 5, 5 + (j + 1) % 5, 5 + j) for j in range(5)], g); o = q.obj("shard"); a = 2 * math.pi * rnd(i, seed + 1); v = Vector((math.cos(a) * 1.7 - .6, -.4 - 1.9 * rnd(i, seed + 2), .6 + 2.5 * rnd(i, seed + 3))) * (.6 + .8 * rnd(i, seed + 4)); p0 = Vector(at) + Vector(((rnd(i, 21) - .5) * .20, (rnd(i, 22) - .5) * .18, (rnd(i, 23) - .4) * .36)); loc, qt, sc = [], [], []; ax = Vector((rnd(i, 24) - .5, rnd(i, 25) - .5, rnd(i, 26) - .5)).normalized(); w = 5 + 14 * rnd(i, 27)
        for f in range(n):
            u = max(0, f / 60 - t0); z = p0.z + v.z * u - 4.9 * u * u; tl = (v.z + math.sqrt(v.z * v.z + 19.6 * max(.01, p0.z - .02))) / 9.8; k = min(u, tl); loc.append((p0.x + v.x * k, min(p0.y + v.y * k, BACK - .33), max(z if u < tl else .02, .02))); qt.append(Quaternion(ax, w * k)); sc.append(1.0 if u > 0 else .0001)
        animate(o, loc, qt, sc)


# ------------------------------------------------------------------ 46: thirty-one thousand, all in twenties
def shot46(n):
    home.room(n, 2, bare=True, fire=0, rain=.0); l = home.the_lion(); g, w = pair(n); C = LION + Vector((0, 0, .24)); g.do("x", (0, 1.52)).do("y", (0, .78)).do("yaw", (0, math.pi + .72), (HIT + .45, math.pi + .72), (HIT + 1.15, math.pi + 1.20)); w.do("x", (0, .10)).do("y", (0, 1.06)).do("yaw", (0, 1.9))
    swing = lambda t: Vector((1.52, .98, 1.42)).lerp(Vector((1.66, .52, 1.66)), smooth(.55, HIT - .35, t)).lerp(Vector((1.18, 1.32, 1.40)), smooth(HIT - .24, HIT, t) ** 2) + Vector((.0, 0, 0)); after = lambda t: smooth(HIT + .15, HIT + .7, t); g.raw["worldR"] = [1.0] * n; g.raw["wR"] = [tuple(swing(i / 60).lerp(Vector((1.52, .62, .90)), after(i / 60))) for i in range(n)]
    g.do("lean", (0, .06), (.5, .04), (HIT - .35, -.14), (HIT, .22), (HIT + .5, .0), (5, -.04)).do("head", (0, (.70, .04, -.04)), (.35, (.70, .04, -.04)), (.70, (.0, .0, 0)), (HIT, (.0, .06, 0)), (HIT + .25, (-.1, -.10, .06)), (HIT + 1.0, (.45, .10, -.04)), (HIT + 1.9, (.55, .16, -.04)), (HIT + 2.35, (.30, -.04, -.06)), (5, (.34, -.06, -.06))).do("oh", (0, 0), (HIT, .2), (HIT + .25, 1.0), (HIT + 1.4, .8), (HIT + 2.1, 0)).do("brow", (0, .5), (.6, .4), (1.2, -.6), (HIT, -.6), (HIT + .2, 1.3)).do("grin", (HIT + 1.6, 0), (HIT + 2.2, 1.0)).do("handL", (0, (.26, -.10, .10)), (HIT + .2, (.26, -.10, .10)), (HIT + .6, (.34, -.20, .50)), (5, (.34, -.20, .52))); g.bake()
    w.do("handL", (0, (.12, -.30, .34)), (.80, (.12, -.30, .34)), (1.25, (.17, -.10, .60)), (HIT + .3, (.17, -.10, .60)), (HIT + .8, (.10, -.26, .34))).do("handR", (0, (-.12, -.30, .34)), (.80, (-.12, -.30, .34)), (1.25, (-.17, -.10, .60)), (HIT + .3, (-.17, -.10, .60)), (HIT + .8, (-.10, -.26, .34))).do("lean", (0, .08), (.8, .08), (1.25, -.10), (HIT + .4, -.10), (HIT + .9, .04)).do("head", (0, (-.30, .10, .0)), (.35, (-.05, .16, 0)), (.70, (-.30, .02, 0)), (1.25, (.0, .16, -.12)), (HIT + .3, (.0, .16, -.12)), (HIT + .7, (.0, .0, .06)), (HIT + 1.4, (-.95, .02, .08)), (5, (-1.0, .02, .10))).do("smile", (0, .5), (1.2, .1), (HIT + .4, .1), (HIT + .8, 1.1)).do("brow", (0, .3), (1.3, .8), (HIT + .8, .9)); w.bake()
    h = home.hammer(); h.scale = (1.35,) * 3; qt = []
    for i in range(n):
        t = i / 60; a = Quaternion((0, 0, 1), -.75) @ Quaternion((0, 1, 0), track([[0, 1.9], [.55, 1.9], [HIT - .40, .95], [HIT - .22, .90], [HIT, -1.35, "in"], [HIT + .12, -1.1], [HIT + .7, 2.3], [9, 2.3]], t)); qt.append(a)
    animate(h, [Vector(p) + Vector((-.02, -.03, .05)) for p in g.pos["handR"]], qt); animate(l, [tuple(LION)] * n, [Quaternion((0, 0, 1), -.22)] * n, [.62 if i / 60 < HIT else .0001 for i in range(n)]); shards(n, HIT, C); flood(n, HIT + .01, C, 60, 3.0, 3.4, .75, 0, .22, 1.3); flood(n, HIT + .15, C + Vector((0, -.06, -.06)), 230, 11.0, 1.9, .34, 0, 2.5, 1.0)
    bs = Mesh(); bs.box((0, 0, 0), (.24, .30, .05), flat("lionbase", (.012, .010, .010), .18, 0, Coat_Weight=.6)); bs.obj("stump", None, .006).location = LION + Vector((0, .01, -.02)); light("AREA", (-.4, -1.9, 2.0), 60, (1, .72, .42), .9, look=(.8, 1.2, 1.1), name="key"); light("AREA", (-1.2, 1.7, 1.6), 40, (.46, .62, 1.0), .9, look=(.6, .6, .9), name="window"); fl = light("POINT", C + Vector((0, -.25, 0)), 1, (1, .66, .24), .12, name="goldflash", shadow=False); curve(fl.data, "energy", 0, [90 * math.exp(-max(0, i / 60 - HIT) * 3.2) * (i / 60 >= HIT) + 12 * smooth(HIT, HIT + .3, i / 60) + .01 for i in range(n)]); props.dust(n, ((-.8, -.6, .4), (1.9, 1.6, 2.2)), 60, .0012) if not F.PLAIN else None; F.air(.013, (1, .84, .62), ((-2.2, -3.4, 0), (2.2, 1.85, 2.6)))
    kick = lambda t: Vector((.010 * math.sin(t * 83), 0, .020 * math.sin(t * 71))) * math.exp(-max(0, t - HIT) * 9) * (t >= HIT); p = F.path([(0, (.50, -1.75, 1.44)), (HIT, (.68, -1.05, 1.46)), (HIT + .5, (.60, -1.45, 1.40)), (4.9, (.50, -2.55, 1.22))], n); L = F.path([(0, (.86, 1.4, 1.34)), (HIT, (.95, 1.5, 1.36)), (4.9, (.80, 1.0, .98))], n); F.shoot([q + kick(i / 60) for i, q in enumerate(p)], [q + kick(i / 60 + .3) * .6 for i, q in enumerate(L)], [track([[0, 27], [HIT, 31], [HIT + .5, 31], [4.9, 29]], i / 60) for i in range(n)], [C] * n, 5.0); return heads(GRANDPA=g, WIFE=w)


def heap(at, r, h, count, seed=2.0):
    """a hill of twenties, one mesh"""
    q = Mesh(); q.ball((at[0], at[1], at[2] - .02), (r, r * .8, h), flat("heapcore", (.10, .24, .11), .8), 30, 10, None, 0.0); o = q.obj("heap"); ms = [flat("billgreen", (.16, .36, .17), .75), flat("billlight", (.52, .66, .44), .75), flat("billdark", (.05, .16, .07), .75)]; m = Mesh()
    for i in range(count):
        a = 2 * math.pi * rnd(i, seed); d = rnd(i, seed + 1) ** .5 * 1.12; x, y = math.cos(a) * d * r, math.sin(a) * d * r * .8; z = h * math.sqrt(max(0, 1 - min(1, d) ** 2)) + .008 + .03 * rnd(i, seed + 2); nrm = Vector((x / r ** 2, y / (.64 * r * r), max(.25, z / h ** 2 * .6))).normalized(); T = Matrix.Translation(Vector(at) + Vector((x, y, z))) @ nrm.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(6.3 * rnd(i, seed + 3), 4, "Z") @ Matrix.Rotation(.5 * (rnd(i, seed + 4) - .5), 4, "X"); W, H = .225, .099
        rows = [[(W * (j / 5 - .5), -H / 2, .012 * math.sin(j * 1.1 + i)), (W * (j / 5 - .5), H / 2, .012 * math.sin(j * 1.1 + i))] for j in range(6)]; m.loft(rows, ms[0], False, False, True, T)
        for s in (1, -1):
            m.lathe([(.030, .013 * s + .002), (.001, .013 * s + .002)], ms[1], 12, T); m.box((0, H * .40, .012 * s), (W * .9, .006, .001), ms[2], T); m.box((0, -H * .40, .012 * s), (W * .9, .006, .001), ms[2], T)
    m.obj("heapbills"); return o


# ------------------------------------------------------------------ 47: in the middle of it
def shot47(n):
    home.room(n, 2, bare=True, fire=0, rain=0.0); g, w = pair(n); heap((.06, .10, 0), 1.45, .40, 520); heap((-.9, -.75, 0), .7, .16, 120, 7.0); heap((1.0, -.7, 0), .7, .18, 120, 9.0)
    for a_, x, yw in ((g, .42, -.32), (w, -.40, .32)):
        a_.do("x", (0, x)).do("y", (0, .06)).do("yaw", (0, yw)).do("hip", (0, (0, .02, -.36))).do("footL", (0, (.14, -.46, .06))).do("footR", (0, (-.14, -.40, .06))); T = .25 if a_ is g else .75; s = 1 if a_ is g else -1
        a_.do("handL", (0, (.22, -.30, .02)), (T, (.22, -.30, .02)), (T + .28, (.34, -.14, .78)), (T + .9, (.40, -.08, .70)), (T + 1.5, (.30, -.26, .30)), (2.8, (.24, -.30, .10))).do("handR", (0, (-.22, -.30, .02)), (T, (-.22, -.30, .02)), (T + .28, (-.34, -.14, .78)), (T + .9, (-.40, -.08, .70)), (T + 1.5, (-.30, -.26, .30)), (2.8, (-.24, -.30, .10)))
        a_.do("lean", (0, .14), (T, .20), (T + .3, -.10), (T + 1.2, -.04), (2.8, .02)).do("head", (0, (0, .14, 0)), (T, (0, .16, 0)), (T + .35, (0, -.30, s * .06)), (T + 1.2, (-s * .45, -.12, -s * .06)), (2.8, (-s * .55, -.04, s * .06))).do("grin", (0, .7), (T + .3, 1.3)).do("smile", (0, .6)).do("brow", (0, .5), (T + .3, 1.1)); a_.bake()
    props.burst(n, .45, (.42, -.20, 1.45), 60, "money", 3.0, 1.0, 1.0, .20, 1.1); props.burst(n, .95, (-.40, -.20, 1.40), 60, "money", 3.0, 1.0, 4.0, .20, 1.1); [props.burst(n, -1.2 + .5 * j, (-1.0 + .7 * (j % 4), .3 - .5 * (j % 3), 2.9), 16, "money", 1.2, -.2, 6.0 + j, .16, 2.0) for j in range(6)]
    light("AREA", (-.9, -2.7, 2.1), 58, (1, .74, .44), 1.0, look=(0, 0, .9), name="key"); light("AREA", (1.6, 1.4, 2.3), 60, (1, .62, .30), .8, look=(0, 0, 1.0), name="rim"); light("AREA", (-1.2, 1.7, 1.6), 30, (.46, .62, 1.0), .9, look=(0, .0, .9), name="window"); props.dust(n, ((-1.5, -1.4, .3), (1.5, 1.4, 2.2)), 50, .0012) if not F.PLAIN else None; F.air(.013, (1, .84, .62), ((-2.2, -3.4, 0), (2.2, 1.85, 2.6)))
    F.shoot(F.path([(0, (-.25, -2.55, .92)), (2.8, (.20, -2.95, 1.30))], n), F.path([(0, (0, 0, .95)), (2.8, (0, .05, .98))], n), 28, (0, 0, 1.0), 4.5); return heads(GRANDPA=g, WIFE=w)


# ------------------------------------------------------------------ 48: my wallet is still open on Fridays
def shot48(n):
    den.room(n); g = F.boss(n, "hold", "hold"); g.do("handL", (0, (.02, -.25, .20))).do("handR", (0, (-.06, -.25, .26))); breath(n, g, .018, [[0, .05]]); g.do("head", (0, (.08, .24, .12)), (1.9, (.08, .24, .12)), (2.4, (.02, .06, .03)), (3.8, (.0, .04, .05))).do("smile", (0, .2), (1.7, .2), (2.3, 1.15)).do("brow", (0, 0), (2.0, 0), (2.4, .9)); g.bake()
    w = Actor("wife", "ladyold", n, scale=.95, hands=("open", "hold")); w.do("x", (0, -1.10), (.8, -1.10), (1.35, -1.17)).do("y", (0, .02)).do("yaw", (0, .80), (1.0, .60), (1.7, -.10)).do("footL", (0, (.09, .02, 0))).do("footR", (0, (-.09, -.10, 0))); top = ARM + Vector((-.02, 0, .150)); SL = Vector((-1.00, -.62, 1.065)); w.raw["worldR"] = [1.0] * n; w.do("wR", (0, tuple(top + Vector((-.035, .03, .02)))), (.18, tuple(top + Vector((-.035, .03, .02)))), (.75, tuple(top + Vector((-.12, .02, .24)))), (1.40, tuple(SL + Vector((.10, .04, .13)))), (1.75, tuple(SL + Vector((.09, .04, .10)))), (2.2, tuple(SL + Vector((.12, .06, .10)))), (3.8, (-1.02, -.26, .94)))
    w.do("lean", (0, .40), (.8, .22), (1.6, .20), (2.4, .06)).do("head", (0, (-.15, .20, .05)), (.7, (-.12, .12, 0)), (1.3, (.0, .30, 0)), (1.8, (.0, .32, 0)), (2.4, (.10, -.02, .06)), (3.0, (.62, .06, .08)), (3.8, (.62, .06, .08))).do("smile", (0, .6), (2.0, 1.1)).do("brow", (0, .3), (2.2, .8)).do("handL", (0, (.24, -.12, .40)), (1.2, (.20, -.10, .10)), (3.8, (.22, -.10, .14))); w.bake()
    l = den.lion(.80); l.location = (SL.x, SL.y, .50); l.rotation_euler = (0, 0, .35); q = Mesh(); q.lathe([(.001, 0), (.20, 0), (.19, .02), (.05, .05), (.045, .40), (.21, .43), (.22, .445), (.001, .445)], city.wood("tablewood", (.062, .022, .011), 1.0, .25), 36, Matrix.Translation((SL.x, SL.y, 0))); q.obj("liontable", None, .004); light("SPOT", (SL.x - .2, SL.y - .8, 2.0), 12, (1, .74, .44), .05, look=(SL.x, SL.y, .8), spot=34, blend=.8, name="lionlight")
    wl = home.wallet(3); wl.location = ARM; b = home.twenty(); b.scale = wl.scale = (1.35,) * 3; r0 = Quaternion((1, 0, 0), math.pi / 2); loc, qt, sc = [], [], []
    for i in range(n):
        t = i / 60; h = Vector(w.pos["handR"][i]) + Vector((lerp(.045, .015, smooth(.9, 1.4, t)), -.045, -.05)); u = smooth(.18, .30, t); p = (ARM + Vector((0, -.004, .10))).lerp(h, u); d = max(0, t - 1.70); p = p if d <= 0 else Vector(loc[int(1.70 * 60)]) + Vector((0, 0, -1.5 * d * d - .22 * d)); loc.append(p); qt.append(Quaternion((0, 1, 0), 1.45 * smooth(.9, 1.4, t)) @ r0); sc.append(1.35 if p.z > SL.z - .10 else .0001)
    animate(b, loc, qt, sc); a = den.cigar(); a.location = (.70, -.12, .625); a.rotation_euler = (math.radians(-8), 0, -.5); den.cane((.60, -.50, .0), (.10, -.10, .3)); props.dust(n, ((-1.8, -1.6, .3), (1.8, 1.8, 2.6)), 45, .0012) if not F.PLAIN else None; F.den_light(1.0); light("AREA", (-2.1, -2.0, 1.9), 18, (1, .68, .40), .7, look=(-1.0, -.1, 1.0), name="key")
    F.shoot(F.path([(0, (-.62, -2.60, 1.30)), (1.6, (-.66, -2.85, 1.30)), (3.8, (-.28, -3.35, 1.34))], n), F.path([(0, (-.52, 0, 1.00)), (1.6, (-.66, 0, 1.02)), (3.8, (-.36, .1, 1.14))], n), 31, [Vector((-.55, -.25, .95)).lerp(Vector((-.3, -.1, 1.1)), smooth(1.8, 2.5, i / 60)) for i in range(n)], 4.0); return heads(GRANDPA=g, WIFE=w)


SHOTS = {k: v for k, v in ((i, globals().get("shot%d" % i)) for i in range(41, 49)) if v}
F.FR.update(FR); F.SHOTS.update(SHOTS)
