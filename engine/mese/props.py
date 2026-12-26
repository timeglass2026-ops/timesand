"""The story's own things: evening jars, the hourglass, coins, gold dust, cake, castle ..."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import human as H
from . import mat as M
from .kit import R, ball, box, empty, furn, lathe, light, link, obj, surface, tube

GOLD, WARM = "#ffb347", "#ffd48a"


def brass():
    return M.plain("brass", "#c9943d", rough=0.24, metal=1.0, var=0.12, scale=12)


def wood(k="dark"):
    return M.plain("shelfwood", "#3a1d0f", 0.45, 0.4, 7, 0.15, coat=0.2)


_JAR = [(0.0, 0.0), (0.055, 0.0), (0.066, 0.012), (0.068, 0.05), (0.068, 0.115), (0.058, 0.142), (0.040, 0.152), (0.040, 0.166)]


def jar(loc, s=1.0, k=9.0, col=GOLD, parent=None, seed=0, lid=True, core=True):
    """a glass jar with an evening in it: a glowing heart and a few sparks. Returns the empty (e["core"] name of the heart)"""
    e = empty("jar", loc, parent=parent); e.scale = (s,) * 3
    lathe("jar_g", _JAR, M.glass(), n=28, parent=e)
    if lid:
        lathe("jar_l", [(0.0, 0.196), (0.012, 0.194), (0.014, 0.184), (0.026, 0.176), (0.040, 0.174), (0.041, 0.158), (0.0, 0.158)], M.plain("cork", "#9a6b3f", 0.9, 0.2, 40), n=20, parent=e)
        lathe("jar_r", [(0.0415, 0.150), (0.0445, 0.153), (0.0415, 0.156)], brass(), n=20, parent=e)
    if core:
        c = ball("jar_c", 0.028, (0, 0, 0.066), M.glow("glow%s%s" % (col, k), col, k), (1, 1, 1.25), parent=e, seg=16)
        e["core"] = c.name
        rnd = random.Random(seed)
        for _ in range(6):
            a, q = rnd.uniform(0, 6.3), rnd.uniform(0.02, 0.05)
            ball("jar_s", rnd.uniform(0.0018, 0.0035), (q * math.cos(a), q * math.sin(a), rnd.uniform(0.02, 0.135)), M.glow("spark" + col, "#ffe6a8", k * 2.5), parent=e, seg=8)
    return e


def jar_wall(x0, x1, y, z0, z1, dz=0.30, dx=0.21, rot=0.0, parent=None, seed=1, s=1.0, cols=(GOLD, "#ffc46b", "#ff9a4d", "#ffd9a0", "#8fd0ff")):
    """shelves full of evenings; the jars are instances, each colour one collection"""
    par = empty("wall", parent=parent)
    protos = []
    for i, c in enumerate(cols):
        co = bpy.data.collections.new("jar%d_%d" % (seed, i))
        j = jar((0, 0, 0), 1.0, 1.0 + 0.5 * (i % 3), c, seed=i)
        for o in [j] + list(j.children):
            for q in o.users_collection:
                q.objects.unlink(o)
            co.objects.link(o)
        protos.append(co)
    rnd = random.Random(seed)
    w = wood()
    n = int(round((z1 - z0) / dz))
    for r in range(n + 1):
        z = z0 + r * dz
        box("shelf", (x1 - x0, 0.26, 0.028), ((x0 + x1) / 2, y, z), w, parent=par, bevel=0.004)
        if r == n:
            break
        x = x0 + 0.13
        while x < x1 - 0.08:
            if rnd.random() < 0.93:
                o = bpy.data.objects.new("i", None); o.instance_type = "COLLECTION"; o.instance_collection = rnd.choices(protos, (5, 4, 3, 3, 0.7))[0]
                link(o, par); o.location = (x + rnd.uniform(-0.02, 0.02), y + rnd.uniform(-0.03, 0.03), z + 0.014)
                q = s * rnd.uniform(0.92, 1.22); o.scale = (q, q, q * rnd.uniform(0.95, 1.12)); o.rotation_euler.z = rnd.uniform(0, 6)
            x += dx * rnd.uniform(0.85, 1.2)
    for x in (x0, x1) + tuple(x0 + (x1 - x0) * k / 3 for k in (1, 2)) * (x1 - x0 > 2):
        box("post", (0.05, 0.30, z1 - z0 + 0.06), (x, y, (z0 + z1) / 2), w, parent=par)
    box("back", (x1 - x0, 0.03, z1 - z0), ((x0 + x1) / 2, y + 0.15, (z0 + z1) / 2), M.plain("shopback", "#2a1a14", 0.8, 0.2), parent=par)
    return par


def hourglass(loc=(0, 0, 0), s=1.0, parent=None, sand=0.5, k=14.0):
    """s = 1: 20 cm tall, brass and glass, glowing sand. e['top'] / e['bot'] / e['str'] name the sand meshes"""
    e = empty("hourglass", loc, parent=parent); e.scale = (s,) * 3
    b = brass()
    for z, q in ((0.0, 1), (0.2, -1)):
        lathe("hg_p", [(0.0, z), (0.060, z), (0.064, z + 0.006 * q), (0.058, z + 0.014 * q), (0.0, z + 0.014 * q)], b, parent=e)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.4
        x, y = 0.051 * math.cos(a), 0.051 * math.sin(a)
        lathe("hg_c", [(0.0045, 0.01), (0.0045, 0.05), (0.0075, 0.06), (0.0045, 0.07), (0.0045, 0.13), (0.0075, 0.14), (0.0045, 0.15), (0.0045, 0.19)], b, (x, y, 0), n=12, parent=e)
    pr = [(0.010, 0.015), (0.036, 0.020), (0.042, 0.045), (0.034, 0.072), (0.010, 0.094), (0.005, 0.100)]
    lathe("hg_g", pr + [(r, 0.2 - z) for r, z in pr[::-1]], M.glass(), parent=e, sub=1)
    g = M.glow("sandglow%s" % k, GOLD, k)
    lo = lathe("hg_b", [(0.0, 0.018), (0.033, 0.021), (0.037, 0.040), (0.020, 0.052), (0.0, 0.058)], g, parent=e, n=24)
    hi = lathe("hg_t", [(0.0, 0.0), (0.006, 0.006), (0.030, 0.026), (0.034, 0.042), (0.0, 0.040)], g, (0, 0, 0.104), parent=e, n=24)
    st = lathe("hg_s", [(0.0014, 0.05), (0.0014, 0.104)], g, parent=e, n=8)
    e["top"], e["bot"], e["str"] = hi.name, lo.name, st.name
    return e


def coin(loc, rot=(0, 0, 0), s=1.0, parent=None):
    o = lathe("coin", [(0.0, 0.0), (0.0125, 0.0), (0.014, 0.0005), (0.014, 0.0022), (0.0125, 0.0027), (0.0115, 0.0021), (0.0, 0.0021)],
              M.plain("coin", "#f0b13c", 0.2, metal=1.0), loc, n=20, rot=rot, parent=parent)
    o.scale = (s,) * 3
    return o


class Dust:
    """gold dust that flows: every grain is a small glowing ball on its own way. path(u, i, rnd) -> point for u 0..1"""

    def __init__(self, n, path, r=0.006, col="#ffcf70", k=22.0, seed=3, life=1.2, spread=1.0):
        rnd = random.Random(seed)
        self.path, self.life = path, life
        self.g = []
        m = M.glow("dust%s%s" % (col, k), col, k)
        me = None
        for i in range(n):
            o = ball("dust", 1.0, (0, 0, -50), m, seg=8) if me is None else link(bpy.data.objects.new("dust", me))
            me = o.data
            self.g.append((o, rnd.random() * spread, rnd.uniform(0.4, 1.35) * r, rnd.random(), rnd.random()))

    def __call__(self, t, on=1.0):
        from .kit import move
        for i, (o, d, r, a, b) in enumerate(self.g):
            u = (t - d) / self.life
            if 0 <= u <= 1:
                q = math.sin(math.pi * min(1, u * 1.02)) ** 0.5
                move(o, self.path(u, a, b), scale=max(1e-4, r * q * on))
            else:
                move(o, scale=1e-4)


def motes(n, lo, hi, r=0.0035, k=5.0, seed=8, col="#ffd9a0"):
    """dust hanging in the light; returns f(t)"""
    rnd = random.Random(seed); m = M.glow("mote%s%s" % (col, k), col, k); g = []; me = None
    for i in range(n):
        o = ball("mote", 1.0, (0, 0, 0), m, seg=6) if me is None else link(bpy.data.objects.new("mote", me))
        me = o.data; o.scale = (r * rnd.uniform(0.5, 1.3),) * 3
        g.append((o, [rnd.uniform(a, b) for a, b in zip(lo, hi)], [rnd.uniform(0, 6.3) for _ in range(3)], rnd.uniform(0.2, 0.6)))

    def f(t):
        from .kit import move
        for o, p, q, s in g:
            move(o, [p[i] + 0.10 * math.sin(t * s + q[i]) + (0.03 * t * (i == 2)) for i in range(3)])
    return f


def snow(n, lo, hi, seed=4, r=0.012, v=0.9):
    rnd = random.Random(seed); m = M.glow("snowf", "#dfe9ff", 0.8); g = []; me = None
    for i in range(n):
        o = ball("snow", 1.0, (0, 0, 0), m, seg=10) if me is None else link(bpy.data.objects.new("snow", me))
        me = o.data; o.scale = (r * rnd.uniform(0.5, 1.3),) * 3
        g.append((o, [rnd.uniform(a, b) for a, b in zip(lo, hi)], rnd.uniform(0, 6.3), rnd.uniform(0.7, 1.2)))
    h = hi[2] - lo[2]

    def f(t):
        from .kit import move
        for o, p, q, s in g:
            move(o, (p[0] + 0.15 * math.sin(t * 1.1 + q), p[1] + 0.12 * math.sin(t * 0.9 + q * 2), lo[2] + (p[2] - lo[2] - t * v * s) % h))
            c = bpy.context.scene.camera
            o.hide_render = bool(c) and (c.location - o.location).length < 1.6      # a flake on the lens is only a blot
    return f


def cake(loc, parent=None, n=7):
    e = empty("cake", loc, parent=parent)
    lathe("plate", [(0.0, 0.0), (0.10, 0.0), (0.19, 0.012), (0.19, 0.018), (0.0, 0.012)], M.plain("china", "#f6efe2", 0.2, coat=0.6), parent=e)
    cr, ic = M.plain("cream", "#fff0dc", 0.5, 0.05, 20, sss=0.2), M.plain("icing", "#f08a9b", 0.35, 0.08, 20, sss=0.2, coat=0.3)
    lathe("c1", [(0.0, 0.014), (0.145, 0.014), (0.150, 0.03), (0.150, 0.085), (0.142, 0.095), (0.0, 0.095)], cr, parent=e)
    lathe("c2", [(0.0, 0.095), (0.095, 0.095), (0.10, 0.105), (0.10, 0.155), (0.092, 0.165), (0.0, 0.165)], cr, parent=e)
    for r_, z_, q in ((0.147, 0.095, 16), (0.098, 0.165, 11)):
        for i in range(q):
            a = 2 * math.pi * i / q
            ball("ic", 0.021, (r_ * math.cos(a), r_ * math.sin(a), z_), ic, (1, 1, 0.8 + 0.4 * (i % 2)), parent=e, seg=14)
    e["n"] = n
    fl = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = 0.058 * math.cos(a), 0.058 * math.sin(a)
        lathe("cd", [(0.0045, 0.165), (0.0045, 0.225), (0.0, 0.226)], M.plain("candle%d" % (i % 3), ("#7ec8e3", "#ffd166", "#f7a1b5")[i % 3], 0.4, sss=0.3), (x, y, 0), n=12, parent=e)
        fl.append(lathe("fl", [(0.0, 0.0), (0.0055, 0.008), (0.006, 0.014), (0.003, 0.026), (0.0, 0.036)], M.glow("flame", "#ffb648", 40), (x, y, 0.229), n=12, parent=e))
    return e, fl


def tree(loc, h=3.0, kind="pine", snowy=True, seed=0):
    rnd = random.Random(seed); e = empty("tree", loc); e.rotation_euler.z = rnd.uniform(0, 6)
    lathe("tr", [(0.05 * h, 0), (0.03 * h, 0.3 * h), (0.01 * h, 0.9 * h)], M.plain("bark", "#3a281d", 0.95, 0.3, 14, 0.4), parent=e, n=12)
    if kind == "pine":
        for i in range(6):
            z, r_ = h * (0.16 + 0.135 * i), h * (0.27 - 0.040 * i)
            lathe("pn", [(0.0, z + 0.24 * h), (r_ * 0.45, z + 0.10 * h), (r_, z), (r_ * 0.86, z - 0.012 * h), (0, z + 0.03 * h)], M.plain("pine", "#1f3d33", 0.9, 0.4, 16, 0.5), parent=e, n=14)
            if snowy:
                lathe("ps", [(0.0, z + 0.25 * h), (r_ * 0.44, z + 0.115 * h), (r_ * 0.86, z + 0.026 * h), (r_ * 0.70, z + 0.03 * h)], M.plain("snowm", "#e9f0ff", 0.7, 0.04, 6, sss=0.15), parent=e, n=14)
    return e
