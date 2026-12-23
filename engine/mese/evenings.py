"""The man who sold his evenings: 13 shots, 8 places. Every shot builds its set and returns (dur) -> f(t): f poses the
whole frame at second t, so any frame can be rendered on its own, on any machine.
say(t) gives the mouth: (open, oo) of the words spoken at that moment."""
import math

import bpy
from mathutils import Vector

from . import ink as I
from . import kit as K
from . import mat as M
from . import props as P
from . import sets2 as S
from .kit import R, light, mix, ss

A = "#ff9a3c"


def head_pt(h, az, el, off=0.0):
    bpy.context.view_layer.update()
    return h.rig.matrix_world @ h.rig.pose.bones["head"].matrix @ h.rig.data.bones["head"].matrix_local.inverted() @ h.P(az, el, off * h.r)


def hand_pt(h, side, along=0.08, palm=0.03):
    """a point in the closed hand"""
    bpy.context.view_layer.update()
    m = h.rig.matrix_world @ h.rig.pose.bones["wrist." + side].matrix
    f = h.rig.matrix_world @ h.rig.pose.bones["finger3-1." + side].matrix
    d = (f.translation - m.translation)
    return m.translation + d * (along / 0.08)


def lamps(face, key=45, rim=70, back=0.9, k=(-0.9, -1.6, 0.75), col="#ffdcb4", glossy=False):
    """the house light: one warm key from the front, two amber edge lights behind"""
    f = Vector(face)
    a = light("AREA", f + Vector(k), key, col, 0.22, to=face); a.visible_glossy = glossy
    for s in (-1, 1):
        light("AREA", f + Vector((s * 1.5, back, 0.6)), rim, "#ff8f2e", 0.35, to=face)
    return a


def idle(h, t, seed=0, **e):
    h.breathe(t, 1.0, seed)
    h.emo(blink=max(e.pop("blink", 0), h.blinks(t, seed)), **e)


# ------------------------------------------------------------------ 1: the shop, from high up, down the aisle
def s01(dur, say):
    I.cel_light((-0.35, -0.75, 0.5), 0.62)
    S.shop()
    y = I.young(); y.place(0.0, -0.55, 0, 180); m = I.merchant(); m.place(0, 1.25, 0, 0)
    lamps((0, 1.0, 1.7), 120, 95); light("AREA", (0, -3.5, 2.8), 110, "#ffcf9a", 0.5, to=(0, -0.5, 1.2))
    j = P.jar((0.0, 0.55, 1.005), 1.25, k=3.2, seed=3); light("POINT", (0, 0.45, 1.25), 7, "#ffae4a", 0.06)
    mo = P.motes(60, (-1.8, -3.0, 0.5), (1.8, 1.5, 3.2), 0.006, 5)
    cam = K.camera((0, 0, 0), (0, 1, 0), 24, f=5)
    for s in "LR":
        m.ik(s); m.fist(s, 0.25)

    def f(t):
        u = ss(-0.45, dur * 0.72, t); q = ss(dur * 0.5, dur + 0.5, t)
        K.cam(cam, mix(mix((0.75, -4.3, 3.3), (0.62, -1.55, 1.75), u), (0.46, -1.05, 1.66), q), mix((0, 0.9, 1.55), (0.0, 1.1, 1.62), u), roll=mix(-5, 0, u), focus=(0, 0.95, 1.6))
        g = ss(0.3, 1.1, t)
        m.hand["L"].location = mix((0.45, 0.72, 1.08), (0.78, 0.78, 1.52), g); m.hand["R"].location = mix((-0.45, 0.72, 1.08), (-0.78, 0.78, 1.52), g)
        m.spine(x=4 + 5 * g); m.head(x=8, z=6 * math.sin(t * 1.3)); idle(m, t, 1, smile=0.8, brow=0.6, look=(0, -0.4))
        y.arm("L", 46, fwd=4); y.arm("R", 46, fwd=4); y.fist("L", 0.4); y.fist("R", 0.4); y.head(x=-6 * g, z=14 * math.sin(t * 0.9)); idle(y, t, 2)
        mo(t)
    return f


# ------------------------------------------------------------------ 2: a thousand dollars each: notes and coins rain on the counter
def s02(dur, say):
    I.cel_light((-0.5, -0.75, 0.3), 0.75)
    S.shop()
    m = I.merchant(); m.place(0, 1.22, 0, 0)
    lamps((0, 0.9, 1.75), 55, 80)
    jars = [P.jar((x, 0.52, 1.005), 1.2, k=3.2, col=c, seed=i) for i, (x, c) in enumerate(((-0.36, "#ffb347"), (-0.18, "#ffc46b")))]
    light("POINT", (-0.27, 0.40, 1.22), 5, "#ffae4a", 0.05)
    import random
    rnd = random.Random(4); coins = []
    for i in range(46):
        co = P.coin((0, 0, 0), s=1.7); I.ink(co, 0.0009)
        coins.append((co, rnd.uniform(-0.02, 0.62), rnd.uniform(0.34, 0.66), rnd.uniform(0.15, dur * 0.75), rnd.uniform(2, 5), i))
    bill = M.plain("bill", "#8a9a62", 0.8, 0.15, 14); bills = []
    for i in range(16):
        b = K.box("bill", (0.155, 0.066, 0.0012), (0, 0, 0), bill, bevel=0); I.ink(b, 0.0012)
        K.lathe("bs", [(0, 0), (0.017, 0)], M.plain("bills", "#3e4a2a"), (0, 0, 0.0012), n=18, parent=b)
        bills.append((b, rnd.uniform(0.02, 0.55), rnd.uniform(0.36, 0.64), rnd.uniform(0.0, dur * 0.7), rnd.uniform(0, 360)))
    cam = K.camera((0, 0, 0), (0, 1, 0), 34, f=3.4)
    m.ik("R"); m.fist("R", 0.2); m.ik("L"); m.fist("L", 0.35)

    def f(t):
        u = ss(-0.2, dur + 0.3, t)
        K.cam(cam, mix((0.62, -0.62, 0.98), (0.30, -0.75, 1.16), u), mix((0.0, 0.95, 1.52), (0.02, 1.0, 1.60), u), roll=mix(-5, 2, u), focus=(0, 0.95, 1.75))
        for c, x, y, t0, w, i in coins:
            q = t - t0; fall = 1.9 - 4.9 * q * q if q > 0 else 1.9 + 2
            z = max(1.007 + (i % 5) * 0.004, fall); b = 0
            if q > 0.43:
                b = 0.10 * abs(math.sin((q - 0.43) * 11)) * math.exp(-(q - 0.43) * 6); z += b
            r = min(1, q / 0.75) if q > 0 else 0
            K.move(c, (x, y, z), (0 if r >= 1 else 360 * w * q * (1 - 0.2 * r), 0 if r >= 1 else 200 * q, i * 40))
        for b, x, y, t0, a in bills:
            q = max(0, t - t0); z = max(1.012 + a / 36000, 2.0 - 1.35 * q); air = z > 1.03
            K.move(b, (x + 0.08 * math.sin(q * 5 + a) * air, y, z), (28 * math.sin(q * 6 + a) * air, 22 * math.cos(q * 5) * air, a + 40 * q * air))
        g = ss(0.0, 0.7, t)
        m.hand["R"].location = mix((-0.35, 0.72, 1.08), (-0.52, 0.55, 1.50), g); m.hand["L"].location = (0.70, 0.70, 1.06)
        m.spine(x=9 + 5 * u); m.head(x=6 - 6 * u, z=-8 + 14 * u, y=5 * math.sin(t * 2)); idle(m, t, 3, smile=1.0, brow=-0.5 + 0.6 * u, look=(0.1, -0.2), open=0.25 * ss(0.6, 1.0, t))
    return f


# ------------------------------------------------------------------ 3: so I sold him one: the jar changes hands
def s03(dur, say):
    S.shop()
    y = I.young(); y.place(-0.50, -0.05, 0, 100); m = I.merchant(); m.place(0.62, 0.02, 0, -100)
    lamps((0, 0.0, 1.55), 34, 80, k=(0.1, -1.9, 0.6))
    j = P.jar((0, 0, 0), 1.75, k=3.2, seed=2); I.ink(bpy.data.objects[[c.name for c in j.children if c.name.startswith("jar_g")][0]], 0.002)
    lj = light("POINT", (0, 0, 0), 9, "#ffae4a", 0.05); mo = P.motes(50, (-1, -0.8, 0.8), (1, 1.5, 2.4), 0.004, 5)
    for h in (y, m):
        for s in "LR":
            h.ik(s); h.fist(s, 0.45)
    I.cel_light((0.0, -0.75, 0.1), 0.75)
    y.elbow["L"].location = (0.6, 0.6, 0.6); y.elbow["R"].location = (-0.6, 0.6, 0.6)
    cam = K.camera((0, 0, 0), (0, 1, 0), 40, f=3)

    def f(t):
        u = ss(0.15, dur * 0.72, t); w = ss(-0.3, dur + 0.4, t)
        p = Vector(mix((-0.12, -0.14, 1.30), (0.18, -0.14, 1.36), u))
        j.location = p - Vector((0, 0, 0.13)); j.rotation_euler.z = 1.5 * u; lj.location = p + Vector((0, -0.14, 0.02))
        back = ss(dur * 0.75, dur, t)
        y.hand["L"].location = p + Vector((-0.13 - 0.10 * back, 0.05, -0.04)); y.hand["R"].location = p + Vector((-0.14 - 0.16 * back, -0.03, -0.10))
        g = 1 - ss(0.0, 0.5, t)
        m.hand["L"].location = p + Vector((0.14 + 0.20 * g, -0.03, -0.09)); m.hand["R"].location = p + Vector((0.13 + 0.24 * g, 0.06, -0.02))
        y.spine(x=5); y.head(x=8 - 10 * back, y=0); idle(y, t, 2, sad=0.7 * back, smile=0.25 - 0.6 * back, look=(0.2, -0.5))
        m.spine(x=8); m.head(x=12); idle(m, t, 5, smile=0.9, brow=-0.4, look=(0, -0.5))
        K.cam(cam, mix((-0.55, -3.0, 1.35), (0.50, -2.6, 1.50), w), mix((0.04, 0, 1.36), (0.08, 0, 1.42), w), focus=p)
        mo(t)
    return f


# ------------------------------------------------------------------ 4: then a birthday: the candles' light is drawn into the jar
def s04(dur, say):
    I.cel_light((0.0, -0.75, -0.2), 0.8)
    S.party()
    c, fl = P.cake((0, 0.05, 0.765)); g = I.girl(); g.place(0.0, 0.92, 0.18, 0); S.chair((0.92, 0.35, 0), -105); S.chair((0, 1.02, 0.0), 0)
    hat = K.lathe("phat", [(0.52 * g.r, 0), (0, 1.25 * g.r)], M.plain("fl1", "#d99a33", 0.6), g.c + Vector((0, 0.03 * g.r, 1.10 * g.r)), n=32); g.on(hat, "hat")
    for k in range(5):
        a = k * 1.3; q = K.ball("dot", 0.03 * g.r / 0.14 * 0.14, g.c + Vector((0.40 * g.r * math.cos(a) * (1 - k * 0.12), -0.40 * g.r * abs(math.sin(a)) * (1 - k * 0.1) + 0.03 * g.r, (1.25 + 0.14 * k) * g.r)), M.plain("fl0", "#b3261c", 0.7)); g.head_attach(q)
    j = P.jar((-0.30, -0.62, 0.765), 1.5, k=1.0, col="#ffae3f", seed=6); core = bpy.data.objects[j["core"]]
    gm = [M.glow("suck%d" % i, "#ffb347", 1) for i in range(1)][0]; core.data.materials[0] = gm
    em = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
    lc = light("POINT", (0, 0.05, 1.08), 26, "#ffa040", 0.05); lj = light("POINT", (-0.30, -0.70, 0.95), 1, "#ffae4a", 0.05)
    lamps((0, 0.85, 1.15), 10, 34)
    src = [Vector((0.058 * math.cos(2 * math.pi * i / 7), 0.05 + 0.058 * math.sin(2 * math.pi * i / 7), 1.01)) for i in range(7)]; end = Vector((-0.30, -0.62, 0.99))

    def path(u, a, b):
        p = src[int(a * 7) % 7].lerp(end, u ** 1.3); w = math.sin(math.pi * u)
        return p + Vector((0.16 * w * math.cos(u * 9 + b * 6.3), 0.05 * w, 0.24 * w + 0.07 * w * math.sin(u * 9 + b * 6.3)))
    d = P.Dust(210, path, 0.0052, k=7, life=0.9, spread=max(0.6, dur * 0.62)); cam = K.camera((0, 0, 0), (0, 1, 0), 34, f=3)
    g.sit(8, 88, 86); g.arm("L", 34, fwd=48, elbow=42); g.arm("R", 34, fwd=48, elbow=42); g.fist("L", 0.3); g.fist("R", 0.3)

    def f(t):
        u = ss(0.25, dur * 0.85, t); w = ss(-0.3, dur + 0.4, t)
        d(t - 0.2)
        for i, o in enumerate(fl):
            off = ss(dur * (0.30 + 0.07 * i), dur * (0.42 + 0.07 * i), t); o.scale = (1 - off + 1e-3, 1 - off + 1e-3, (1 - off) * (1 + 0.2 * math.sin(t * 23 + i)) + 1e-3)
        em.default_value = 0.8 + 3.4 * u; lc.data.energy = 26 * (1 - 0.94 * u); lj.data.energy = 0.5 + 9 * u
        g.spine(x=8 - 6 * u); g.head(x=4 - 2 * u, z=-10 + 42 * ss(dur * 0.55, dur * 0.9, t)); idle(g, t, 4, smile=1.0 - 1.9 * u, open=0.55 * (1 - ss(0.2, dur * 0.5, t)), sad=u, brow=0.7 * (1 - u), look=(0.5 * u, -0.2))
        K.cam(cam, mix((0.42, -1.10, 1.36), (-0.12, -1.38, 1.12), w), mix((0, 0.5, 1.12), (-0.04, 0.4, 1.08), w), focus=mix((0, 0.75, 1.1), (-0.05, 0.5, 1.0), u))
    return f


# ------------------------------------------------------------------ 5: then a whole summer: the sun itself goes into the jar
def s05(dur, say):
    I.cel_light((-0.5, -0.8, 0.4), 0.55)
    s = S.beach(); sun, l = s["sun"], s["light"]
    g = I.girl(); g.place(-0.62, 0.42, 0.0, 60); w_ = I.wife(); w_.place(0.92, 0.75, 0, -35)
    j = P.jar((0.30, -1.05, 0.30), 1.55, k=2, seed=8, col="#ffb03a"); gm = M.glow("suck", "#ffb347", 1); bpy.data.objects[j["core"]].data.materials[0] = gm
    em = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
    I.ink(K.box("rock", (0.26, 0.24, 0.30), (0.30, -1.05, 0.15), M.plain("rock", "#2a1a14", 0.8, 0.3, 8, 0.6), bevel=0.05), 0.004)
    lj = light("POINT", (0.30, -1.18, 0.48), 1, "#ffae4a", 0.05)
    light("AREA", (-1.4, -2.2, 1.7), 60, "#ffcf9a", 0.5, to=(0, 0.3, 0.7)).visible_glossy = False
    A0 = Vector((1.35, 8.0, 1.75)); B0 = Vector((0.30, -1.05, 0.50))

    def path(u, a, b):
        p = A0.lerp(B0, u ** 0.8); q = (1 - u) * 0.75 + 0.02; an = a * 6.3 + u * 7
        return p + Vector((q * math.cos(an) * (0.4 + 0.6 * b), 0, q * math.sin(an) * (0.4 + 0.6 * b) + 0.35 * math.sin(math.pi * u)))
    d = P.Dust(240, path, 0.011, k=7, life=0.95, spread=max(0.6, dur * 0.7)); cam = K.camera((0, 0, 0), (0, 1, 0), 30, f=5)
    bg = bpy.context.scene.world.node_tree.nodes["Background"].inputs[1]
    for s_ in "LR":
        w_.arm(s_, 40, fwd=16, elbow=30); w_.fist(s_, 0.2)

    def f(t):
        u = ss(0.2, dur * 0.95, t); w = ss(-0.3, dur + 0.4, t)
        d(t - 0.05); sun.scale = (1 - 0.72 * u,) * 3; l.data.energy = 4.2 * (1 - 0.8 * u); bg.default_value = 0.55 * (1 - 0.72 * u); em.default_value = 0.8 + 3.6 * u; lj.data.energy = 0.5 + 12 * u
        g.leg("L", 52, 96, 10); g.leg("R", 8, 92, 40); g.place(-0.62, 0.42, -0.19, 60); g.spine(x=16); g.arm("L", 30, fwd=50, elbow=26 + 8 * math.sin(t * 7)); g.arm("R", 30, fwd=44, elbow=30 - 8 * math.sin(t * 7)); g.fist("L", 0.3); g.fist("R", 0.3)
        g.head(x=10 - 26 * u, z=-26 * u); idle(g, t, 4, smile=1 - 1.5 * u, open=0.4 * (1 - u), sad=u); w_.head(x=8 - 14 * u, z=30 * u); w_.spine(z=8 * u); idle(w_, t, 7, smile=0.9 - 1.4 * u, sad=u)
        K.cam(cam, mix((-0.45, -2.35, 0.42), (0.18, -2.25, 0.80), w), mix((0.10, 1.0, 0.86), (0.16, 1.0, 0.82), w), focus=mix((-0.2, 0.3, 0.7), (0.30, -0.9, 0.5), 0.5 * u))
    return f


# ------------------------------------------------------------------ 6: I bought a mansion: from the air, in the snow
def s06(dur, say):
    S.mansion(); sn = P.snow(230, (-7, -26, 0), (7, -6, 14), r=0.035, v=1.6); cam = K.camera((0, 0, 0), (0, 1, 0), 26, f=22)

    def f(t):
        w = ss(-0.5, dur + 0.9, t)
        K.cam(cam, mix((-9.5, -24.0, 14.5), (0.4, -17.5, 4.6), w), mix((0, 1, 2.4), (0, 1, 5.0), w), roll=mix(-3, 0, w)); sn(t)
    return f


# ------------------------------------------------------------------ 7: nobody was in it: straight down on one small man
def s07(dur, say):
    I.cel_light((0.1, 0.1, 1.0), 0.7)
    S.hall(); y = I.young(); y.place(0, -2.95, 0, 180)
    light("SPOT", (0, -3.0, 7.0), 900, "#ffc88a", 0.15, to=(0, -2.9, 0), spot=26, blend=0.5); light("AREA", (0, 2, 5), 60, "#ff9a3c", 2.0, to=(0, 2, 0))
    cam = K.camera((0, 0, 0), (0, 1, 0), 30, f=10)

    def f(t):
        w = ss(-0.3, dur + 0.5, t)
        z = mix(4.4, 8.2, w); cam.location = (0.0, -2.0 + 0.9 * w, z); cam.rotation_euler = (R(mix(6, 0, w)), 0, R(mix(-14, 16, w))); cam.data.dof.focus_distance = z - 1
        y.arm("L", 46, fwd=4); y.arm("R", 46, fwd=4); y.fist("L", 0.3); y.fist("R", 0.3); y.head(x=-28 * ss(0.1, dur * 0.8, t), z=26 * math.sin(t * 1.6)); idle(y, t, 3, sad=1, smile=-0.5)
    return f


# ------------------------------------------------------------------ 8: so I ran back: tracking beside him through the snow
def s08(dur, say):
    I.cel_light((0.5, 0.75, 0.35), 0.62)
    S.street(); y = I.young(); sn = P.snow(170, (-2.4, -3, 0), (2.4, 22, 5), r=0.016, v=1.2)
    v = 4.6; k = light("AREA", (0, 0, 0), 120, "#ffd0a0", 0.5); k.visible_glossy = False; rm = light("AREA", (0, 0, 0), 150, "#ff8f2e", 0.6); cam = K.camera((0, 0, 0), (0, 1, 0), 28, f=4)

    def f(t):
        x = 1.0 + v * t; drop = y.walk(t * 1.55, 1.0, 1.0); y.place(0, x, -0.02 + drop * 0.4 + 0.05 * abs(math.sin(2 * math.pi * t * 1.55)), 180); y.fist("L", 0.8); y.fist("R", 0.8)
        y.head(x=-8, z=6 * math.sin(t * 5)); y.emo(open=0.45 + 0.25 * math.sin(t * 9), sad=0.9, brow=0.2, wide=1)
        w = ss(-0.2, dur + 0.2, t); hd = Vector((0, x, 1.35))
        K.cam(cam, hd + Vector(mix((1.35, 1.9, -0.75), (-0.75, 2.6, -0.15), w)), hd + Vector((0, 0.0, -0.18)), roll=mix(-7, 4, w), focus=hd)
        k.location = hd + Vector((0.8, 2.4, 0.9)); K.aim(k, hd); rm.location = hd + Vector((0.9, -1.8, 0.8)); K.aim(rm, hd); sn(t)
    return f


# ------------------------------------------------------------------ 9: he bursts in: I'll pay anything... for one evening!
def s09(dur, say):
    I.cel_light((0.45, 0.80, 0.35), 0.75)
    S.shop(); y = I.young(); lamps((0, -0.1, 1.55), 0, 60, back=0.9)
    k = light("AREA", (0.7, 1.7, 2.0), 58, "#ffdcb4", 0.22, to=(0, -0.2, 1.5)); k.visible_glossy = False; light("AREA", (0, -5.5, 2.0), 130, "#6d8fe0", 1.6, to=(0, 0, 1.2))
    sn = P.snow(60, (-1.2, -3.4, 0.2), (1.2, -0.8, 2.8), r=0.010, v=0.7); cam = K.camera((0, 0, 0), (0, 1, 0), 34, f=2.8); mo = P.motes(40, (-1.5, -2, 0.8), (1.5, 0.4, 2.4), 0.004, 5)
    for s in "LR":
        y.ik(s)
    coins = [P.coin((-0.30 + 0.07 * i, 0.42 + 0.03 * (i % 3), 1.006), s=1.7) for i in range(9)]

    def f(t):
        r = ss(0.0, 0.55, t); yy = mix(-2.6, -0.02, r); st = 1 - r
        y.walk(t * 1.9, st, 0.8 * st); y.place(0, yy, 0, 180)
        lean = ss(0.35, 0.8, t); y.spine(x=6 + 16 * lean)
        slam = ss(0.45, 0.62, t); pl = ss(dur * 0.45, dur * 0.62, t)
        y.hand["L"].location = (-0.34, yy + mix(0.35, 0.42, slam), mix(1.35, 1.06, slam)); y.hand["R"].location = (mix(0.34, 0.24, pl), yy + mix(0.35, 0.44, slam), mix(mix(1.35, 1.06, slam), 1.22, pl))
        y.fist("L", 0.15); y.fist("R", mix(0.15, 0.65, pl)); y.elbow["L"].location = (0.8, 0.2, 0.8); y.elbow["R"].location = (-0.8, 0.2, 0.8)
        o, oo = say(t); y.head(x=-16 + 5 * math.sin(t * 6) * o, z=7 * math.sin(t * 2.6)); y.emo(open=o, oo=oo, sad=0.7 + 0.3 * pl, brow=0.3, wide=1 - pl * 0.6, smile=-0.5, blink=y.blinks(t, 0.4))
        w = ss(-0.1, 0.8, t); q = ss(0.8, dur + 0.3, t)
        sh = 0.012 * math.exp(-max(0, t - 0.6) * 7) * (t > 0.6) * math.sin(t * 70)
        K.cam(cam, Vector(mix(mix((0.55, 1.75, 1.22), (0.34, 1.52, 1.26), w), (0.05, 1.12, 1.42), q)) + Vector((sh, 0, sh)), mix((0, yy, 1.45), (0, 0.16, 1.50), q), roll=mix(5, 0, q), focus=(0, yy + 0.15, 1.5)); sn(t); mo(t)
    return f


# ------------------------------------------------------------------ 10: Sir... I only buy.
def s10(dur, say):
    I.cel_light((-0.45, -0.8, 0.4), 0.75)
    S.shop(); m = I.merchant(); m.place(0, 1.18, 0, 0); lamps((0, 1.0, 1.75), 48, 85); cam = K.camera((0, 0, 0), (0, 1, 0), 46, f=2.4)
    j = P.jar((0, 0, 0), 1.25, k=3.2, seed=5); lj = light("POINT", (0, 0, 0), 5, "#ffae4a", 0.05); m.ik("L"); m.ik("R"); m.fist("L", 0.5); m.fist("R", 0.5); mo = P.motes(40, (-1.2, -0.2, 1.0), (1.2, 1.6, 2.6), 0.0035, 5)

    def f(t):
        w = ss(-0.3, dur + 0.4, t); c = ss(dur * 0.35, dur * 0.7, t)
        p = Vector(mix((0.20, 0.70, 1.40), (0.13, 0.86, 1.43), c)); j.location = p - Vector((0, 0, 0.08)); lj.location = p + Vector((0.02, -0.13, 0.03)); m.hand["L"].location = p + Vector((0.095, 0.05, 0.0)); m.hand["R"].location = (-0.46, 0.72, 1.08)
        o, oo = say(t); m.spine(x=8); m.head(x=9 - 4 * c + 3 * o, z=-9 + 14 * w, y=-6 + 10 * c); m.emo(open=0.7 * o, oo=oo, smile=0.5 + 0.5 * c, brow=mix(0.7, -0.9, c), blink=max(m.blinks(t, 0.2), ss(dur * 0.30, dur * 0.36, t) - ss(dur * 0.40, dur * 0.46, t)), look=(0, -0.2))
        a = R(mix(-28, 14, w)); K.cam(cam, (1.35 * math.sin(a), 1.0 - 1.45 * math.cos(a), mix(1.34, 1.52, w)), (0, 1.0, mix(1.60, 1.68, w)), focus=(0, 0.9, 1.72)); mo(t)
    return f


# ------------------------------------------------------------------ the den: Grandpa himself is the owner's drawing (living.py);
# these are the pieces that are laid over it, on a transparent ground
def o11(dur, say):
    """the hidden evening rises into the light: a turning hourglass"""
    K.world("#3a2010", 0.5); bpy.context.scene.render.film_transparent = True
    hg = P.hourglass((0, 0, 0), 1.0, k=3.4); light("AREA", (-0.5, -0.7, 0.6), 7, "#ffcf9a", 0.2, to=(0, 0, 0.1)); light("AREA", (0.5, 0.4, 0.5), 14, "#ff8f2e", 0.2, to=(0, 0, 0.1)); light("POINT", (0, -0.12, 0.10), 0.7, "#ffae4a", 0.03)
    cam = K.camera((0, -1.15, 0.17), (0, 0, 0.10), 60, f=60)

    def f(t):
        hg.rotation_euler.z = 1.1 * t
    return f


def s12(dur, say):
    """the kid sees it: eyes wide, gold on the face"""
    S.den(table=False); k = I.boy(); k.place(0.0, -0.45, 0.10, -8)
    for o in bpy.data.objects:
        if o.name.startswith("chair") and o.parent is None:
            o.location.x = 9
    hg = P.hourglass((0, 0, 0), 0.95, k=3.4); lh = light("POINT", (0, -0.8, 1.0), 6, "#ffae4a", 0.05); k.ik("L"); k.ik("R")
    light("AREA", (-1.6, 0.8, 1.7), 60, "#ff8f2e", 0.4, to=(0, -0.4, 1.0)); mo = P.motes(50, (-0.8, -0.9, 0.5), (0.8, 0.8, 1.8), 0.0028, 4); cam = K.camera((0, 0, 0), (0, 1, 0), 45, f=4)

    def f(t):
        w = ss(-0.3, dur + 0.4, t); u = ss(0.0, dur * 0.6, t); p = Vector((0.0, -0.80, mix(0.70, 0.76, u))); hg.location = p; hg.rotation_euler.z = 1.1 * t; lh.location = p + Vector((0, -0.05, 0.16)); lh.data.energy = 2 + 5 * u
        k.hand["L"].location = p + Vector((0.095, 0.05, 0.02)); k.hand["R"].location = p + Vector((-0.095, 0.05, 0.02)); k.fist("L", 0.4); k.fist("R", 0.4); k.spine(x=5); k.head(x=10 - 8 * w, z=5 - 8 * w, y=4 * w)
        I.cel_light((-0.1, -0.8, -0.25), 0.72 + 0.5 * u, 1.0, "#ffdca8")
        idle(k, t, 6, wide=1, brow=0.9, open=0.45 * u, smile=0.5 + 0.4 * u, look=(0.0, -0.45 + 0.6 * ss(dur * 0.5, dur * 0.85, t)))
        K.cam(cam, mix((0.34, -1.95, 0.90), (-0.10, -1.50, 0.98), w), mix((0, -0.5, 1.03), (0, -0.5, 1.05), w), focus=(0, -0.6, 1.0)); mo(t)
    return f


def o13(dur, say):
    """over the kid's shoulder: a dark head with a golden edge, then it leans in"""
    K.world("#1a0d07", 0.3); bpy.context.scene.render.film_transparent = True; k = I.boy(); k.place(0, 0, 0, 188); cam = K.camera((0, -1.6, 1.0), (0, 0, 0.88), 50, f=60)

    def f(t):
        u = ss(0.2, dur * 0.8, t); k.arm("L", 46); k.arm("R", 46); k.head(x=-10 - 8 * u, y=9 * u + 2 * math.sin(t * 1.4), z=-6 * u); k.breathe(t); k.spine(y=3 * u); I.cel_light((0.1, 0.9, 0.4), 0.16, 1.0 + 0.5 * u)
    return f


SHOTS = [("01", s01), ("02", s02), ("03", s03), ("04", s04), ("05", s05), ("06", s06), ("07", s07), ("08", s08), ("09", s09), ("10", s10), ("12", s12), ("o11", o11), ("o13", o13)]
DUR = dict(zip([n for n, _ in SHOTS], (2.8, 1.9, 2.0, 2.2, 1.9, 2.2, 1.6, 1.6, 2.8, 3.0, 1.8, 2.2, 4.8)))
ALIAS = {"o11": "11", "o13": "13"}
LIVING = ("11", "13")                                          # Grandpa's own shots: puppet.py


def mouth_at(m, fps):
    """the mouth curve at any second, eased between its samples"""
    if not m:
        return lambda t: (0.0, 0.0)

    def f(t):
        x = min(len(m) - 1.001, max(0.0, t * fps)); i = int(x); u = x - i
        return tuple(m[i][k] * (1 - u) + m[i + 1][k] * u for k in (0, 1))
    return f
