"""The places of the fairy-tale world. Every function builds one place round the origin (floor z = 0, people face -Y by
default) and returns a dict with what the acting needs (seat heights, lights, moving things)."""
import math
import random

import bmesh
import bpy
from mathutils import Vector

from . import mat as M
from . import props as P
from .kit import R, ball, box, empty, furn, lathe, light, link, obj, surface, tube, world


def _room(w, d, h, floor, wall, y0=0.0, trim="#4a2c1c", tile=1.4, ceiling=True, left=True, right=True):
    """floor, back wall at y = y0 + d, side walls, skirting and cornice"""
    f, a = surface(floor, tile), wall
    t = M.plain("trim" + trim, trim, 0.45, 0.25, 8, coat=0.2)
    box("floor", (w, d + 3, 0.1), (0, y0 + d / 2 - 1.5, -0.05), f)
    box("wb", (w, 0.12, h), (0, y0 + d + 0.06, h / 2), a)
    for s, on in ((-1, left), (1, right)):
        if on:
            box("ws", (0.12, d + 3, h), (s * (w / 2 + 0.06), y0 + d / 2 - 1.5, h / 2), a)
            box("sk", (0.04, d + 3, 0.16), (s * (w / 2 - 0.02), y0 + d / 2 - 1.5, 0.08), t); box("co", (0.10, d + 3, 0.10), (s * (w / 2 - 0.05), y0 + d / 2 - 1.5, h - 0.05), t)
    box("sk", (w, 0.04, 0.16), (0, y0 + d - 0.02, 0.08), t); box("co", (w, 0.10, 0.10), (0, y0 + d - 0.05, h - 0.05), t)
    if ceiling:
        box("ce", (w, d + 3, 0.1), (0, y0 + d / 2 - 1.5, h + 0.05), M.plain("ceil", "#3a2a22", 0.9, 0.1))


def window(x, y, z, w, h, sky="#22335e", k=1.0, moon=False, frost=True, bars=(2, 3), curtain="#7a1f22", arch=False):
    """a tall window in a back wall (the light comes from the pane)"""
    fr = M.plain("wframe", "#3b2418", 0.4, 0.2, 10, coat=0.2)
    box("pane", (w, 0.02, h), (x, y, z), M.glow("sky%s%s" % (sky, k), sky, k), bevel=0)
    for i in range(bars[0] + 1):
        box("b", (0.045, 0.07, h), (x - w / 2 + w * i / bars[0], y - 0.03, z), fr)
    for i in range(bars[1] + 1):
        box("b", (w + 0.05, 0.07, 0.045), (x, y - 0.03, z - h / 2 + h * i / bars[1]), fr)
    box("sill", (w + 0.25, 0.22, 0.05), (x, y - 0.09, z - h / 2 - 0.04), fr)
    if moon:
        ball("moon", 0.16, (x + w * 0.20, y - 0.012, z + h * 0.26), M.glow("moon", "#fff3d6", 5), (1, 0.02, 1))
        rnd = random.Random(2)
        for _ in range(26):
            ball("star", rnd.uniform(0.004, 0.010), (x + rnd.uniform(-0.48, 0.48) * w, y - 0.014, z + rnd.uniform(-0.3, 0.48) * h), M.glow("star", "#fff6e0", 6), seg=6)
    if curtain:
        cm = surface("fabric.velvet", 0.8, curtain, 1.4)
        for s in (-1, 1):
            bm = bmesh.new(); n = 40; rows = []
            for j in range(12):
                v = j / 11; pinch = 1 - 0.45 * math.exp(-((v - 0.62) / 0.18) ** 2)
                rows.append([bm.verts.new((x + s * (w / 2 + 0.30 - 0.0 * v) - s * (0.42 * pinch) * (i / n) , y - 0.16 - 0.035 * math.sin(i / n * 38) * (0.6 + 0.4 * v), z + h / 2 + 0.18 - v * (z + h / 2 + 0.16))) for i in range(n + 1)])
            uv = bm.loops.layers.uv.new("uv")
            for a, b in zip(rows, rows[1:]):
                for i in range(n):
                    f = bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
                    for l in f.loops:
                        l[uv].uv = (l.vert.co.x * 2, l.vert.co.z)
            o = obj("curtain", bm, cm, smooth=True, sub=1); o.modifiers.new("so", "SOLIDIFY").thickness = 0.01
        tube("rod", [(x - w / 2 - 0.45, y - 0.17, z + h / 2 + 0.20), (x + w / 2 + 0.45, y - 0.17, z + h / 2 + 0.20)], 0.018, P.brass())


def books(x0, x1, y, z0, rows, dz=0.36, seed=1, depth=0.28, light_=True):
    """a library wall: painted leather spines with gold bands"""
    rnd = random.Random(seed); w = P.wood()
    cols = ("#5b1d1c", "#2c3f34", "#23344f", "#6b4a23", "#40201a", "#7a5a30", "#2d2a3d", "#8a3a24")
    gold = P.brass()
    ms = [M.plain("book%d" % i, c, 0.5, 0.25, 30, coat=0.15) for i, c in enumerate(cols)]
    bms = [bmesh.new() for _ in cols]; bg = bmesh.new()

    def add(bm, sx, sy, sz, c):
        r = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        for v in r:
            v.co = Vector((v.co.x * sx + c[0], v.co.y * sy + c[1], v.co.z * sz + c[2]))
    for r in range(rows + 1):
        z = z0 + r * dz
        box("sh", (x1 - x0, depth, 0.03), ((x0 + x1) / 2, y - depth / 2, z), w, bevel=0.004)
        if r == rows:
            break
        x = x0 + 0.03
        while x < x1 - 0.05:
            if rnd.random() < 0.05:
                x += rnd.uniform(0.05, 0.16); continue
            q, h = rnd.uniform(0.024, 0.055), rnd.uniform(0.21, 0.31)
            i = rnd.randrange(len(cols)); yy = y - depth + 0.10 + rnd.uniform(-0.012, 0.012)
            add(bms[i], q * 0.94, 0.17, h, (x + q / 2, yy, z + 0.015 + h / 2))
            for u in (0.14, 0.8):
                add(bg, q * 0.95, 0.172, 0.006, (x + q / 2, yy, z + 0.015 + h * u))
            x += q
    for bm, m in zip(bms, ms):
        obj("books", bm, m, bevel=0.004)
    obj("bands", bg, gold)
    n = max(1, int(round((x1 - x0) / 0.95)))
    for i in range(n + 1):
        box("po", (0.06, depth + 0.03, rows * dz + 0.10), (x0 + (x1 - x0) * i / n, y - depth / 2, z0 + rows * dz / 2), w)
    box("bk", (x1 - x0, 0.02, rows * dz), ((x0 + x1) / 2, y - 0.01, z0 + rows * dz / 2), M.plain("shopback", "#2a1a14", 0.8, 0.2))


def rug(x, y, w, l, a="#7c1f1f", b="#d8a657", c="#1f2d45"):
    """an oval-medallion rug from flat rings, a finger thick"""
    for i, (k, col) in enumerate(((1.0, b), (0.975, a), (0.86, b), (0.845, c), (0.74, b), (0.725, a))):
        box("rug", (w * k, l - w * (1 - k), 0.012), (x, y, 0.004 + i * 0.0016), surface("floor.carpet-wool", 0.35, col, 2.2), bevel=0.003)
    for i, (k, col) in enumerate(((0.30, b), (0.285, c), (0.20, b), (0.185, a), (0.08, b))):
        lathe("med", [(0, 0), (w * k, 0), (w * k, 0.002), (0, 0.002)], surface("floor.carpet-wool", 0.35, col, 2.2), (x, y, 0.0195 + i * 0.0016), n=8).scale = (1, l / w * 0.8, 1)


def floor_lamp(x, y, h=1.62, k=85, col="#ffc27a"):
    b = P.brass()
    lathe("lp", [(0, 0), (0.15, 0), (0.15, 0.02), (0.04, 0.05), (0.014, 0.08), (0.014, h - 0.25), (0.03, h - 0.24), (0.012, h - 0.20), (0.012, h)], b, (x, y, 0), n=24)
    m = M.plain("shade", "#ffdca6", 0.8, sss=0.0); bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Emission Color"].default_value = (*M.srgb("#ffb765"), 1); bs.inputs["Emission Strength"].default_value = 2.4
    lathe("ls", [(0.24, h - 0.16), (0.15, h + 0.17)], m, (x, y, 0), n=36)
    for r_, z_ in ((0.241, h - 0.16), (0.151, h + 0.17)):
        tube("lr", [(x + r_ * math.cos(a / 20 * math.pi), y + r_ * math.sin(a / 20 * math.pi), z_) for a in range(40)], 0.006, b, cyclic=True)
    up = light("POINT", (x, y, h + 0.05), k, col, 0.07)
    return up


def den():
    """Grandpa's room: the library, the oxblood armchair, the brass lamp, the moon in the window"""
    world("#141a2c", 0.25)
    _room(5.2, 2.9, 3.1, "floor.oak-herringbone", M.plain("denwall", "#3c1f1c", 0.7, 0.15, 5))
    books(-2.6, 0.55, 2.88, 0.02, 8)
    window(1.55, 2.86, 1.72, 1.25, 2.0, "#1c2b57", 1.2, moon=True)
    rug(0.1, 0.55, 2.5, 3.2)
    ch = furn("chair.arm-classic", (-0.35, 0.95, 0), 204, 1.0, tint=surface("fabric.leather", 0.5, "#a83428", 1.5))
    floor_lamp(-1.35, 1.35)
    furn("table.side-tall", (0.62, 1.35, 0), 0, 1.0)
    light("AREA", (1.4, 2.3, 2.3), 110, "#7ea2ff", 1.0, to=(0, 0.6, 0.8))
    light("AREA", (-2.1, -1.2, 2.4), 130, "#ffca94", 1.4, to=(-0.2, 0.9, 1.0))
    fire = light("AREA", (2.3, -0.6, 0.5), 60, "#ff8a45", 0.8, to=(0, 0.8, 0.8))
    return dict(chair=ch, seat=(-0.35, 0.95, 0.52), fire=fire)
