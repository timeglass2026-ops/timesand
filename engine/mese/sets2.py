"""Places in the house style: near-black rooms, polished wood, oxblood leather, brass that catches the lamp."""
import math
import random

import bmesh
import bpy
from mathutils import Vector

from . import mat as M
from . import props as P
from .ink import ink
from .kit import R, ball, box, empty, lathe, light, obj, tube, world

DARK = "#1c0f09"


def leather(col="#6d0e10"):
    return M.plain("leather" + col, col, 0.30, 0.25, 22, 0.12, coat=0.25)


def mahogany():
    m = M.plain("mahogany", "#2a1009", 0.16, 0.45, 5, coat=0.6)
    return m


def _sheet(name, f, mat, nu, nv, w=0.004, parent=None):
    bm = bmesh.new()
    g = [[bm.verts.new(f(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for a, b in zip(g, g[1:]):
        for i in range(nu):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    o = obj(name, bm, mat, smooth=True, parent=parent)
    return ink(o, w) if w else o


def chesterfield(loc=(0, 0, 0), rot=0.0, w=1.16, d=0.92, seat=0.46, back=1.12, col="#6d0e10"):
    """a buttoned oxblood wing chair; the sitter faces -Y"""
    e = empty("chair", loc, (0, 0, rot)); m = leather(col); br = P.brass(); hw = w / 2

    def tuft(u, v, nu, nv, depth):
        x, y = u * nu, v * nv
        a, b = (x + y) % 1, (x - y) % 1
        return -depth * (math.exp(-(min(a, 1 - a) / 0.16) ** 2) + math.exp(-(min(b, 1 - b) / 0.16) ** 2)) * 0.6 + depth * abs(math.sin(math.pi * (x + y)) * math.sin(math.pi * (x - y)))
    # the inner wall runs left arm - back - right arm
    il, yb, yf = hw - 0.17, d / 2 - 0.16, -d / 2 + 0.06
    L = [(-il, yf), (-il, yb - 0.16), (-il + 0.05, yb - 0.05), (-il + 0.16, yb), (il - 0.16, yb), (il - 0.05, yb - 0.05), (il, yb - 0.16), (il, yf)]
    seg = [math.dist(a, b) for a, b in zip(L, L[1:])]; tot = sum(seg)

    def path(u):
        s = min(0.99999, max(0, u)) * tot
        for (a, b), q in zip(zip(L, L[1:]), seg):
            if s <= q:
                k = s / q; n = Vector((b[1] - a[1], -(b[0] - a[0]), 0)).normalized()
                return Vector((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, 0)), n
            s -= q

    def height(u):
        c = abs(u - 0.5) * tot
        k = min(1, max(0, (c - 0.42) / 0.38)); k = k * k * (3 - 2 * k)
        wing = 0.03 * math.exp(-((c - 0.42) / 0.12) ** 2)
        return back + wing + (seat + 0.20 - back) * k

    def wall(u, v):
        p, n = path(u); h = height(u); t = tuft(u, v * (h - seat) / tot, 11, 11, 0.030)
        roll = max(0, (v - 0.80) / 0.20)
        out = 0.17 * math.sin(roll * math.pi) if roll else 0
        back_ = 0.20 * (1 - math.cos(roll * math.pi)) * 0.5
        nrm = -n
        q = p + nrm * (0.16 * v * 0.5 - t * (1 - roll) - 0.0 + back_ * 0.8)
        q.z = seat - 0.04 + (h - seat - 0.02) * min(v, 0.80) / 0.80 + 0.075 * math.sin(roll * math.pi)
        return q
    o = _sheet("wall", wall, m, 190, 44, 0.005, e)
    so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = 0.03; so.offset = -1; o.modifiers.move(1, 0)
    # buttons
    for i in range(1, 22):
        for j in range(1, 8):
            u, v = i / 22, j / 22 * tot / 1.0
            if (i + j) % 2:
                continue
            h = height(u); vv = j / 22 * tot / (h - seat)
            if vv < 0.78:
                q = wall(u, vv); p, n = path(u)
                ball("btn", 0.009, q + n * 0.004, m, parent=e, seg=10)
    for s in (-1, 1):                                          # scrolled arm fronts with brass nails
        x = s * (il + 0.10)
        pts = [(0.075 * math.cos(a), 0.075 * math.sin(a)) for a in [R(q) for q in range(-60, 241, 12)]]
        bm = bmesh.new(); z0 = seat + 0.145
        ring = [bm.verts.new((x + a, yf - 0.012, z0 + b)) for a, b in pts] + [bm.verts.new((x - 0.055, yf - 0.012, 0.14)), bm.verts.new((x + 0.055, yf - 0.012, 0.14))]
        bm.faces.new(ring)
        f = obj("front", bm, m, parent=e); sd = f.modifiers.new("t", "SOLIDIFY"); sd.thickness = 0.06; sd.offset = 0; bv = f.modifiers.new("b", "BEVEL"); bv.width = 0.012; bv.segments = 3; ink(f, 0.005)
        for a, b in [(q * 0.84, r_ * 0.84) for q, r_ in pts] + [(k * 0.040, -0.10 - 0.030 * j) for k in (-1, 1) for j in range(12)]:
            ball("nail", 0.0065, (x + a, yf - 0.044, z0 + b), br, (1, 0.6, 1), parent=e, seg=10)
        box("side", (0.13, d - 0.10, seat + 0.10 - 0.12), (x, 0.03, (seat + 0.10 + 0.12) / 2), m, parent=e, bevel=0.02)
    c = box("cushion", (2 * il - 0.03, d - 0.26, 0.17), (0, -0.06, seat - 0.085), m, parent=e, bevel=0.05); c.modifiers["b"].segments = 5; ink(c, 0.005)
    b = box("rail", (2 * il + 0.05, d - 0.16, 0.20), (0, -0.0, 0.24), m, parent=e, bevel=0.02); ink(b, 0.005)
    for i in range(26):
        ball("nail", 0.0065, (-il + 2 * il * i / 25, -d / 2 + 0.078, 0.17), br, (1, 0.6, 1), parent=e, seg=10)
    for x in (-1, 1):
        for y in (-1, 1):
            lathe("leg", [(0.022, 0), (0.030, 0.05), (0.040, 0.14)], mahogany(), (x * (hw - 0.12), y * (d / 2 - 0.14), 0), n=16, parent=e)
    return e


def lamp(loc, s=1.0, k=22, h=0.52):
    """a brass table lamp with a pleated amber shade"""
    e = empty("lamp", loc); e.scale = (s,) * 3; b = P.brass()
    ink(lathe("lb", [(0, 0), (0.085, 0), (0.085, 0.05), (0.075, 0.055), (0.03, 0.065), (0.022, 0.09), (0.045, 0.12), (0.052, 0.15), (0.030, 0.185), (0.014, 0.20), (0.022, 0.225), (0.014, 0.25), (0.010, h - 0.18), (0.010, h - 0.1)], b, parent=e), 0.003)
    m = M.plain("pleat", "#ffb45a", 0.9); n = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    n.inputs["Emission Color"].default_value = (*M.srgb("#ff8a24"), 1); n.inputs["Emission Strength"].default_value = 0.75
    bm = bmesh.new(); N = 144; g = []
    for j in range(7):
        v = j / 6; r = 0.175 - 0.085 * v ** 0.85
        g.append([bm.verts.new(((r + 0.004 * (i % 2)) * math.cos(2 * math.pi * i / N), (r + 0.004 * (i % 2)) * math.sin(2 * math.pi * i / N), h - 0.13 + 0.23 * v)) for i in range(N)])
    for a, c in zip(g, g[1:]):
        for i in range(N):
            bm.faces.new((a[i], a[(i + 1) % N], c[(i + 1) % N], c[i]))
    sh = obj("ls", bm, m, parent=e); sh.visible_shadow = False
    for r, z in ((0.178, h - 0.13), (0.092, h + 0.10)):
        tube("lr", [(r * math.cos(a / 24 * math.pi), r * math.sin(a / 24 * math.pi), z) for a in range(48)], 0.004, b, e, True)
    ball("bulb", 0.022, (0, 0, h - 0.07), M.glow("bulb", "#ffd08a", 30), parent=e, seg=12)
    e["light"] = light("POINT", (loc[0], loc[1], loc[2] + (h - 0.03) * s), k, "#ff9a3c", 0.06).name
    return e


def globe(loc, r=0.12):
    e = empty("globe", loc); b = P.brass()
    m = M.plain("globe", "#6e3f12", 0.2, 0.6, 3.2, metal=0.7, coat=0.5)
    ink(ball("gl", r, (0, 0, r + 0.09), m, parent=e), 0.003)
    for tilt, q in ((0, 1.12), (90, 1.12)):
        t = tube("rg", [(q * r * math.cos(a / 30 * math.pi), 0, q * r * math.sin(a / 30 * math.pi)) for a in range(60)], 0.005, b, e, True); t.location = (0, 0, r + 0.09); t.rotation_euler = (R(tilt), R(20), 0)
    ink(lathe("gs", [(0, 0), (0.07, 0), (0.06, 0.015), (0.015, 0.03), (0.012, 0.085)], b, parent=e), 0.002)
    return e


def lion(loc, s=1.0, rot=0.0):
    """a seated bronze lion, modelled from rounded masses and a mane of locks"""
    e = empty("lion", loc, (0, 0, rot)); e.scale = (s,) * 3
    m = M.plain("bronze", "#b0702c", 0.30, 0.4, 14, 0.3, metal=0.9); rnd = random.Random(4)
    B = lambda r, p, sc=(1, 1, 1), q=(0, 0, 0): (lambda o: (setattr(o, "rotation_euler", [R(v) for v in q]), ink(o, 0.0022))[1])(ball("li", r, p, m, sc, e, 20))
    ink(box("pl", (0.30, 0.44, 0.05), (0, 0, 0.025), m, parent=e, bevel=0.008), 0.003)
    B(0.12, (0, 0.08, 0.17), (0.85, 1.05, 1.0)); B(0.10, (0, -0.03, 0.27), (0.85, 0.85, 1.45), (-14, 0, 0))
    for x in (-1, 1):
        B(0.036, (x * 0.055, -0.115, 0.17), (1, 1, 3.3), (4, 0, 0)); B(0.040, (x * 0.055, -0.145, 0.065), (1, 1.4, 0.7))
        B(0.075, (x * 0.085, 0.06, 0.13), (0.7, 1.25, 1.0)); B(0.034, (x * 0.10, -0.06, 0.065), (0.9, 1.9, 0.7))
    for i in range(110):                                       # the mane
        a, b = rnd.uniform(0, 2 * math.pi), rnd.uniform(-1.0, 1.0)
        r = 0.095 * math.sqrt(max(0.1, 1 - 0.55 * max(0, b) ** 2))
        p = Vector((r * math.cos(a), -0.055 + 0.062 * (b < 0) * -b * 0.2 + 0.07 * math.sin(a) * 1.0 + 0.02, 0.43 + 0.11 * b))
        if math.sin(a) < -0.45 and b > -0.35:
            continue
        o = ball("mn", 0.022, p, m, (0.62, 0.62, 1.9), e, 10); o.rotation_euler = (rnd.uniform(-0.5, 0.5), 0.45 * math.cos(a) * -1 + rnd.uniform(-0.3, 0.3), a)
    B(0.075, (0, -0.095, 0.46), (0.92, 0.95, 1.0)); B(0.040, (0, -0.165, 0.435), (1.0, 1.15, 0.8)); B(0.016, (0, -0.205, 0.452), (1.3, 0.8, 0.8)); B(0.028, (0, -0.15, 0.405), (0.95, 1.0, 0.7))
    for x in (-1, 1):
        B(0.020, (x * 0.062, -0.075, 0.535), (1, 0.6, 1)); B(0.016, (x * 0.032, -0.158, 0.482), (1.5, 0.6, 0.6)); ball("eye", 0.007, (x * 0.032, -0.170, 0.473), M.plain("inkb", "#120a06"), parent=e, seg=8)
    return e


def decanter(loc, s=1.0):
    e = empty("decanter", loc); e.scale = (s,) * 3; g = M.glass()
    lathe("dg", [(0, 0), (0.070, 0), (0.078, 0.008), (0.078, 0.150), (0.070, 0.180), (0.030, 0.215), (0.021, 0.235), (0.021, 0.285), (0.034, 0.292)], g, parent=e)
    w = lathe("dw", [(0, 0.012), (0.070, 0.012), (0.070, 0.135), (0, 0.135)], whisky(), parent=e)
    ink(lathe("dn", [(0.0225, 0.245), (0.028, 0.250), (0.028, 0.258), (0.0225, 0.262)], g, parent=e), 0.001)
    lathe("ds", [(0, 0.292), (0.022, 0.292), (0.036, 0.310), (0.036, 0.340), (0.022, 0.352), (0, 0.352)], g, parent=e, n=8)
    return e


def whisky():
    if "whisky" in bpy.data.materials:
        return bpy.data.materials["whisky"]
    m = M.plain("whisky", "#5a1a02", 0.05, 0.6, 14, coat=1.0); b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Color"].default_value = (*M.srgb("#d06a10"), 1); b.inputs["Emission Strength"].default_value = 0.16
    return m


def tumbler(loc, s=1.0, fill=0.5):
    e = empty("tumbler", loc); e.scale = (s,) * 3; g = M.glass(); r = 0.044
    lathe("tg", [(0, 0), (r * 0.92, 0), (r * 0.95, 0.004), (r, 0.095), (r * 0.94, 0.095), (r * 0.90, 0.014), (0, 0.012)], g, parent=e)
    lathe("tw", [(0, 0.014), (r * 0.89, 0.014), (r * 0.91, 0.014 + 0.08 * fill), (0, 0.014 + 0.08 * fill)], whisky(), parent=e)
    c = M.glow("cut", "#ffb768", 0.9); n = 12
    for i in range(n):                                         # the cut diamonds catch the lamp
        for d in (-1, 1):
            pts = []
            for k in range(9):
                v = k / 8; a = 2 * math.pi * (i + d * v * 1.5) / n; q = r * (0.96 + 0.035 * v) + 0.0006
                pts.append((q * math.cos(a), q * math.sin(a), 0.006 + 0.056 * v))
            tube("ct", pts, 0.00055, c, e)
    tube("rim", [(r * 0.97 * math.cos(a / 20 * math.pi), r * 0.97 * math.sin(a / 20 * math.pi), 0.095) for a in range(40)], 0.0009, c, e, True)
    return e


def ashtray(loc, s=1.0):
    e = empty("ash", loc); e.scale = (s,) * 3
    ink(lathe("at", [(0, 0), (0.082, 0), (0.085, 0.004), (0.085, 0.034), (0.082, 0.038), (0.068, 0.038), (0.064, 0.012), (0, 0.010)], M.plain("blackglass", "#0a0808", 0.05, coat=1.0), parent=e, n=64), 0.002)
    return e


def library(x0, x1, y, z0, rows, dz=0.40, seed=1, depth=0.26):
    """dark leather volumes with gilt bands, seen in lamplight"""
    rnd = random.Random(seed); w = mahogany(); gold = M.plain("gilt", "#c98a34", 0.3, metal=0.9)
    cols = ("#1d100c", "#2b1510", "#15110f", "#34190f", "#1a1714", "#3d1210")
    bms = [bmesh.new() for _ in cols]; bg = bmesh.new()

    def spine(bm, x, q, y_, z, h, bulge):
        g = []
        for zz in (z, z + h):
            g.append([bm.verts.new((x + q * math.sin(a) / 2, y_ - bulge * math.cos(a), zz)) for a in [(-1 + k / 4) * math.pi / 2 for k in range(9)]])
        for i in range(8):
            bm.faces.new((g[0][i], g[0][i + 1], g[1][i + 1], g[1][i]))
        bm.faces.new(g[1][::-1])
    for r in range(rows + 1):
        z = z0 + r * dz
        box("sh", (x1 - x0, depth, 0.035), ((x0 + x1) / 2, y - depth / 2, z), w, bevel=0.006)
        if r == rows:
            break
        x = x0 + 0.05
        while x < x1 - 0.06:
            if rnd.random() < 0.06:
                x += rnd.uniform(0.05, 0.14); continue
            q, h = rnd.uniform(0.040, 0.066), rnd.uniform(0.25, 0.335); i = rnd.randrange(len(cols)); yy = y - depth + 0.09
            spine(bms[i], x + q / 2, q * 0.96, yy, z + 0.018, h, 0.026)
            for u in (0.10, 0.13, 0.30, 0.70, 0.87, 0.90):
                spine(bg, x + q / 2, q * 0.98, yy, z + 0.018 + h * u, 0.004, 0.0285)
            x += q + 0.001
    for bm, c in zip(bms, cols):
        obj("books", bm, M.plain("bk" + c, c, 0.4, 0.3, 20, coat=0.2), smooth=True)
    obj("bands", bg, gold)
    n = max(1, int(round((x1 - x0) / 1.05)))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        box("po", (0.10, depth + 0.05, rows * dz + 0.12), (x, y - depth / 2, z0 + rows * dz / 2), w, bevel=0.01); box("pf", (0.045, 0.02, rows * dz), (x, y - depth - 0.03, z0 + rows * dz / 2), w, bevel=0.008)
    box("bk", (x1 - x0, 0.02, rows * dz), ((x0 + x1) / 2, y - 0.01, z0 + rows * dz / 2), M.plain("backd", "#0c0706", 0.9))


def den(table=True):
    """Grandpa's library after the owner's picture"""
    world("#1a0d07", 0.10)
    wall = M.plain("panel", "#1d100b", 0.35, 0.35, 4, coat=0.3)
    box("floor", (7, 7, 0.1), (0, 0, -0.05), mahogany()); box("back", (7, 0.1, 3.4), (0, 2.0, 1.7), wall)
    for x in (0.0, 0.72):
        box("pil", (0.10, 0.08, 3.4), (x - 0.42, 1.93, 1.7), mahogany(), bevel=0.02)
    library(-3.0, -0.46, 1.95, 0.05, 8)
    library(1.25, 3.4, 1.95, 0.05, 2)
    box("ledge", (1.95, 0.42, 0.06), (2.45, 1.75, 0.93), mahogany(), bevel=0.012); box("ledge2", (2.4, 0.42, 0.05), (-1.75, 1.72, 0.90), mahogany(), bevel=0.012)
    chair = chesterfield((0, 0.55, 0), w=1.04, back=1.16)
    lamp((-1.12, 1.50, 0.92), 1.15, 9); globe((-0.68, 1.62, 0.92), 0.115); lion((1.08, 1.52, 0.96), 1.15, -42)
    if not table:
        return dict(chair=chair)
    tb = box("table", (2.6, 0.62, 0.05), (0, -0.62, 0.50), mahogany(), bevel=0.012)
    decanter((-0.44, -0.50, 0.525), 1.0); tumbler((-0.20, -0.62, 0.525), 1.0); ashtray((0.30, -0.60, 0.525), 0.9)
    return dict(chair=chair, table=0.525)


# ------------------------------------------------------------------ the shop of evenings
def shop():
    """walls of glowing jars, a counter with a brass scale, hanging lamps; the merchant stands behind the counter"""
    world("#1a0d07", 0.12)
    m = mahogany(); b = P.brass()
    box("floor", (7, 12, 0.1), (0, 0, -0.05), m); box("ceil", (7, 12, 0.1), (0, 0, 4.0), M.plain("backd", "#0c0706", 0.9))
    box("bk", (7, 0.1, 4), (0, 2.7, 2), M.plain("backd", "#0c0706", 0.9))
    P.jar_wall(-2.2, 2.2, 2.45, 0.15, 3.9, dz=0.34, dx=0.24, s=1.15)
    for s in (-1, 1):
        w = P.jar_wall(-3.2, 2.3, 0, 0.15, 3.9, dz=0.34, dx=0.24, seed=3 + s, s=1.15); w.rotation_euler.z = R(-90 * s); w.location = (s * 2.35, -0.6, 0)
    ink(box("counter", (2.7, 0.62, 0.07), (0, 0.55, 0.97), m, bevel=0.015), 0.005); ink(box("cb", (2.5, 0.48, 0.94), (0, 0.57, 0.47), M.plain("panel", "#1d100b", 0.35, 0.35, 4, coat=0.3)), 0.005)
    for i in range(5):
        ink(box("cp", (0.40, 0.03, 0.66), (-1.0 + 0.5 * i, 0.32, 0.48), m, bevel=0.02), 0.003)
        box("cg", (0.30, 0.012, 0.012), (-1.0 + 0.5 * i, 0.30, 0.74), b)
    e = empty("scale", (0.80, 0.62, 1.005))
    ink(lathe("sb", [(0, 0), (0.09, 0), (0.085, 0.02), (0.02, 0.035), (0.012, 0.06), (0.012, 0.40), (0.02, 0.41), (0, 0.43)], b, parent=e), 0.002)
    tube("beam", [(-0.18, 0, 0.36), (0, 0, 0.39), (0.18, 0, 0.36)], 0.006, b, e)
    for x in (-0.18, 0.18):
        ink(lathe("pan", [(0, 0), (0.05, 0.006), (0.075, 0.022), (0.072, 0.024), (0, 0.004)], b, (x, 0, 0.12), parent=e), 0.0015)
        for a in range(3):
            tube("ch", [(x, 0, 0.36), (x + 0.072 * math.cos(a * 2.1), 0.072 * math.sin(a * 2.1), 0.143)], 0.0012, b, e)
    for x, y, z in ((-0.95, 0.1, 2.35), (0.95, 0.1, 2.35), (0, -2.4, 2.6)):
        tube("cord", [(x, y, 4), (x, y, z)], 0.006, M.plain("cord", "#0a0706", 0.8))
        o = lathe("pend", [(0.02, 0.16), (0.05, 0.14), (0.17, 0.03), (0.18, 0.0), (0.165, 0.02), (0.04, 0.13)], b, (x, y, z)); o.visible_shadow = False; ink(o, 0.003)
        ball("bulb", 0.035, (x, y, z + 0.02), M.glow("bulb", "#ffd08a", 30), seg=12)
        light("SPOT", (x, y, z), 75, "#ffb060", 0.05, to=(x * 0.7, y + 0.2, 0), spot=110, blend=0.9)
    light("AREA", (0, 2.2, 2.2), 45, "#ff9a3a", 2.0, to=(0, 0, 1.2))
    for s in (-1, 1):
        light("AREA", (s * 2.0, -0.6, 1.7), 22, "#ff9a3a", 1.8, to=(0, -0.4, 1.2))


def night_sky(n=160, seed=5, moon=(-3, 30, 14), r=1.3):
    rnd = random.Random(seed); bm = bmesh.new()
    for _ in range(n):
        a, e = rnd.uniform(-1.2, 1.2), rnd.uniform(0.06, 1.1); d = 60
        p = Vector((d * math.sin(a) * math.cos(e), d * math.cos(a) * math.cos(e), d * math.sin(e))); q = rnd.uniform(0.04, 0.11)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=q, matrix=__import__("mathutils").Matrix.Translation(p))
    obj("stars", bm, M.glow("star", "#ffe9c0", 4))
    if moon:
        ball("moon", r, moon, M.glow("moon", "#ffd793", 2.6))


def party():
    """a birthday table in a dark room: garlands, presents, one chair that stays empty"""
    world("#1a0d07", 0.10); m = mahogany()
    box("floor", (7, 7, 0.1), (0, 0, -0.05), m); box("wall", (7, 0.1, 3.2), (0, 2.0, 1.6), M.plain("panelr", "#2c0f0c", 0.6, 0.25, 4))
    for x in range(-3, 4):
        box("mould", (0.05, 0.05, 3.2), (x * 0.95 + 0.4, 1.94, 1.6), m)
    ink(lathe("cloth", [(0, 0.76), (0.80, 0.76), (0.83, 0.74), (0.86, 0.45)], M.plain("linen", "#7d2018", 0.75, 0.10, 9), n=72), 0.005)
    ink(lathe("foot", [(0.32, 0), (0.10, 0.08), (0.06, 0.4), (0.10, 0.74)], m), 0.004)
    cols = ("#b3261c", "#d99a33", "#e8d2a6", "#7a1518")
    for j, (y, z) in enumerate(((1.7, 2.45), (1.2, 2.75))):
        pts = [(-2.6 + 5.2 * k / 40, y, z - 0.32 * math.sin(math.pi * ((k / 40 * 2.5) % 1))) for k in range(41)]; tube("str", pts, 0.004, M.plain("cord", "#0a0706"))
        for k in range(1, 40, 2):
            x, yy, zz = pts[k]; bm = bmesh.new(); bm.faces.new([bm.verts.new(q) for q in ((x - 0.075, yy, zz), (x + 0.075, yy, zz), (x, yy - 0.01, zz - 0.17))]); obj("flag", bm, M.plain("fl%d" % (k // 2 % 4), cols[k // 2 % 4], 0.7))
    rnd = random.Random(3)
    for i, (x, y, s) in enumerate(((-1.25, 1.2, 0.42), (-0.95, 1.5, 0.30), (1.45, 1.35, 0.36), (-1.2, 1.2, 0.22))):
        z = 0.42 if i == 3 else 0; c = cols[i % 4]; e = empty("gift", (x, y, z), (0, 0, rnd.uniform(-30, 30)))
        ink(box("g", (s, s, s * 0.9 if i != 3 else 0.2), (0, 0, s * 0.45 if i != 3 else 0.1), M.plain("fl%d" % (i % 4), c, 0.7), parent=e), 0.004)
        for q in ((s * 1.01, 0.045, 1), (0.045, s * 1.01, 1)):
            box("rb", (q[0], q[1], (s * 0.9 if i != 3 else 0.2) * 1.01), (0, 0, s * 0.45 if i != 3 else 0.1), M.plain("ribbon", "#e9b45a", 0.4), parent=e)
    for x, c in ((-1.7, 0), (-1.45, 1), (1.75, 2), (1.5, 0)):
        z = 1.75 + 0.2 * c; ink(ball("bal", 0.17, (x, 1.45, z), M.plain("bl%d" % c, cols[c], 0.15, coat=0.8), (1, 1, 1.2)), 0.004); tube("bs", [(x, 1.45, z - 0.2), (x + 0.03, 1.45, z - 0.8), (x, 1.45, 0.4)], 0.0025, M.plain("cord", "#0a0706"))


def chair(loc, rot=0.0, s=1.0):
    e = empty("ch", loc, (0, 0, rot)); e.scale = (s,) * 3; m = mahogany(); q = leather()
    for x in (-0.19, 0.19):
        ink(box("l", (0.04, 0.04, 0.45), (x, -0.18, 0.225), m, parent=e), 0.003); ink(box("l", (0.04, 0.04, 1.10), (x, 0.20, 0.55), m, parent=e), 0.003)
    ink(box("s", (0.46, 0.44, 0.07), (0, 0, 0.47), q, parent=e, bevel=0.02), 0.003); ink(box("b", (0.34, 0.035, 0.40), (0, 0.20, 0.82), q, parent=e, bevel=0.015), 0.003); ink(box("t", (0.46, 0.05, 0.07), (0, 0.20, 1.09), m, parent=e, bevel=0.02), 0.003)
    return e


def beach():
    """a summer evening: a huge low sun, amber sea, a sandcastle"""
    world("#ff8a2c", 0.55, top=[(0.53, "#e0501a"), (0.62, "#7a1c14"), (0.80, "#1d0a10")])
    sand = M.plain("sand", "#b9803f", 0.9, 0.22, 16, 0.6)
    bm = bmesh.new(); n = 90; g = []
    from mathutils import noise
    for j in range(n + 1):
        g.append([bm.verts.new((-6 + 12 * i / n, -5 + 10 * j / n, 0.05 * noise.noise((i * 0.13, j * 0.13, 0)) + 0.015 * noise.noise((i * 0.6, j * 0.6, 2)) - 0.10 * max(0, (j / n - 0.62) * 5))) for i in range(n + 1)])
    for a, b in zip(g, g[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    obj("sand", bm, sand, smooth=True)
    sea = M.plain("sea", "#2a0d0c", 0.10, bump=0.55, scale=1.3); o = box("sea", (120, 120, 0.02), (0, 61.6, -0.05), sea, bevel=0)
    sun = ball("sun", 5.2, (3.2, 58, 5.0), M.glow("sun", "#ffc05a", 5)); sun.visible_shadow = False
    l = light("SUN", (3, 40, 6), 4.2, "#ff9a45", 3); l.rotation_euler = (Vector((0, 0, 0.4)) - Vector((3.2, 58, 9.0))).to_track_quat("-Z", "Y").to_euler()
    e = empty("castle", (0.05, 0.10, 0.0)); c = M.plain("wetsand", "#9a6630", 0.85, 0.2, 30, 0.7)
    ink(box("cb", (0.62, 0.50, 0.16), (0, 0, 0.08), c, parent=e, bevel=0.02), 0.004)
    for x, y, h, r in ((-0.27, -0.2, 0.34, 0.075), (0.27, -0.2, 0.34, 0.075), (-0.27, 0.2, 0.36, 0.075), (0.27, 0.2, 0.36, 0.075), (0, 0.02, 0.56, 0.11)):
        ink(lathe("tw", [(r * 1.08, 0), (r, h), (r * 1.2, h + 0.015), (r * 1.2, h + 0.05), (0, h + 0.05)], c, (x, y, 0), n=24, parent=e), 0.004)
        for k in range(6):
            a = k * math.pi / 3; box("cr", (0.03, 0.03, 0.035), (x + r * math.cos(a), y + r * math.sin(a), h + 0.065), c, (0, 0, math.degrees(a)), 0.004, e)
    tube("pole", [(0, 0.02, 0.6), (0, 0.02, 0.86)], 0.005, M.plain("cord", "#0a0706"), e)
    bm = bmesh.new(); bm.faces.new([bm.verts.new(q) for q in ((0, 0.02, 0.85), (0.17, 0.02, 0.79), (0, 0.02, 0.72))]); obj("fl", bm, M.plain("fl0", "#b3261c", 0.7), parent=e)
    ink(lathe("bucket", [(0, 0), (0.06, 0), (0.085, 0.15), (0.09, 0.155)], M.plain("fl0", "#b3261c", 0.7), (0.62, -0.25, 0.02), rot=(0, 78, 30)), 0.003)
    return dict(sun=sun, light=l)


def mansion():
    """a great house alone in the snow at night, only its lamps are on"""
    world("#0a1222", 0.55, top=[(0.62, "#070b18"), (0.9, "#030409")]); night_sky(moon=(-15, 55, 24), r=2.6)
    snow = M.plain("snow", "#8b9dbb", 0.75, 0.08, 1.2, 0.3); st = M.plain("stone", "#43352c", 0.8, 0.25, 6, 0.2); rf = M.plain("roof", "#141318", 0.6, 0.2, 20)
    bm = bmesh.new(); n = 80; g = []
    from mathutils import noise
    for j in range(n + 1):
        g.append([bm.verts.new((-40 + 80 * i / n, -30 + 80 * j / n, 1.6 * noise.noise((i * 0.06, j * 0.06, 4)) * min(1, abs(-40 + 80 * i / n) / 12 + max(0, j / n - 0.6) * 4) - 0.02)) for i in range(n + 1)])
    for a, b in zip(g, g[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    obj("snow", bm, snow, smooth=True)
    win = M.glow("win", "#ff9d3a", 1.5)

    def wing(x, y, w, d, h, roof=2.2, nx=4, nz=2):
        ink(box("w", (w, d, h), (x, y, h / 2), st, bevel=0.02), 0.03)
        bm = bmesh.new(); a, b = w / 2 + 0.25, d / 2 + 0.25
        v = [bm.verts.new((x + p * a, y + q * b, h)) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [bm.verts.new((x + p * a * 0.55, y, h + roof)) for p in (-1, 1)]
        for f in ((0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)):
            bm.faces.new([v[i] for i in f])
        ink(obj("r", bm, rf), 0.03)
        bm = bmesh.new(); a *= 0.98; b *= 0.7
        v = [bm.verts.new((x + p * a * 0.86, y + q * b, h + roof * 0.34)) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [bm.verts.new((x + p * a * 0.565, y, h + roof + 0.05)) for p in (-1, 1)]
        for f in ((0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)):
            bm.faces.new([v[i] for i in f])
        obj("rs", bm, snow)
        for i in range(nx):
            for j in range(nz):
                xx, zz = x - w / 2 + w * (i + 0.5) / nx, h * (j + 0.52) / nz; yy = y - d / 2 - 0.02
                box("wn", (w / nx * 0.44, 0.04, h / nz * 0.56), (xx, yy, zz), win, bevel=0)
                for q in (0, 1):
                    box("wb", (0.05, 0.06, h / nz * 0.58) if q else (w / nx * 0.46, 0.06, 0.05), (xx, yy - 0.02, zz), rf, bevel=0)
                box("si", (w / nx * 0.56, 0.18, 0.09), (xx, yy - 0.05, zz - h / nz * 0.31), snow, bevel=0.02)
    wing(0, 2, 7, 5, 6.2, 3.0, 5, 2); wing(-6.6, 2.6, 6.4, 4, 4.8, 2.4, 4, 2); wing(6.6, 2.6, 6.4, 4, 4.8, 2.4, 4, 2)
    for s in (-1, 1):
        x = s * 10.6; ink(lathe("tow", [(1.5, 0), (1.5, 6.6), (1.75, 6.7)], st, (x, 2.2, 0), n=24), 0.03); ink(lathe("tr", [(1.95, 6.6), (0.0, 10.4)], rf, (x, 2.2, 0), n=24), 0.03)
        for z in (2, 4.8):
            box("wn", (0.7, 0.05, 1.2), (x, 0.70, z), win, bevel=0)
        ink(box("chm", (0.7, 0.7, 2.6), (s * 2.2, 2.6, 8.8), st), 0.03)
    for i in range(6):
        ink(lathe("col", [(0.26, 0), (0.20, 0.2), (0.18, 3.6), (0.26, 3.8)], M.plain("stone2", "#6d5a4a", 0.7), (-2.0 + 0.8 * i, -1.5, 0.3), n=16), 0.02)
    ink(box("pt", (4.9, 1.6, 0.35), (0, -1.2, 4.25), st), 0.03); box("pts", (5.0, 1.7, 0.10), (0, -1.2, 4.47), snow, bevel=0.03)
    box("step", (4.9, 2.0, 0.3), (0, -1.4, 0.15), st); box("door", (1.1, 0.05, 2.3), (0, -0.54, 1.45), win, bevel=0)
    rnd = random.Random(7)
    for i in range(46):
        a = rnd.uniform(-1, 1); x = math.copysign(rnd.uniform(5.5, 24), a); y = rnd.uniform(-16, 16) if abs(x) > 13.5 else rnd.uniform(-17, -5.5)
        P.tree((x, y, -0.1), rnd.uniform(2.6, 5.2), seed=i)
    for i in range(5):                                         # lamps along the drive
        for s in (-1, 1):
            y = -4.2 - 3.0 * i; lathe("lp", [(0.07, 0), (0.04, 0.1), (0.035, 1.7), (0.10, 1.75)], rf, (s * 1.6, y, 0), n=10); ball("lb", 0.15, (s * 1.6, y, 1.9), M.glow("lampb", "#ffb35a", 5), seg=12)
            light("POINT", (s * 1.6, y, 1.9), 38, "#ff9a3c", 0.15)
    light("AREA", (0, -5.5, 3.2), 1100, "#ff8f33", 5, to=(0, 2, 2.6)); l = light("SUN", (0, 0, 9), 1.5, "#7f9ad6", 2); l.rotation_euler = (R(52), R(-28), 0)


def hall():
    """the empty hall: chequered marble, columns, a table for twelve laid for no one"""
    world("#12100f", 0.15); a, b = M.plain("mar1", "#b79d7c", 0.12, 0.12, 3, coat=0.6), M.plain("mar2", "#0d0908", 0.10, 0.2, 3, coat=0.6)
    for i in range(-5, 6):
        for j in range(-8, 9):
            box("t", (0.99, 0.99, 0.05), (i, j, -0.025), a if (i + j) % 2 else b, bevel=0.004)
    m = mahogany(); ink(box("tab", (1.5, 6.2, 0.08), (0, 1.0, 0.78), m, bevel=0.02), 0.006)
    for y in (-1.6, 1.0, 3.6):
        ink(box("ped", (0.5, 0.35, 0.75), (0, y, 0.38), m), 0.005)
    box("run", (0.45, 6.1, 0.006), (0, 1.0, 0.824), M.plain("runner", "#6d0e10", 0.8))
    for i in range(6):
        for s in (-1, 1):
            chair((s * 1.02, -1.5 + i * 1.0, 0), -90 * s, 1.05)
            lathe("pl", [(0, 0), (0.07, 0), (0.13, 0.012), (0.13, 0.016), (0, 0.006)], M.plain("china", "#cdbfa8", 0.2, coat=0.6), (s * 0.48, -1.5 + i * 1.0, 0.822))
    for y in (-0.4, 1.0, 2.4):
        lathe("cs", [(0, 0), (0.07, 0), (0.02, 0.03), (0.015, 0.25), (0.035, 0.27)], P.brass(), (0, y, 0.822)); ball("fl", 0.014, (0, y, 1.145), M.glow("flame", "#ffb648", 40), (1, 1, 2)); light("POINT", (0, y, 1.2), 16, "#ff9a3c", 0.03)
    for s in (-1, 1):
        for j in range(5):
            ink(lathe("col", [(0.34, 0), (0.34, 0.18), (0.25, 0.26), (0.22, 4.6), (0.34, 4.8)], M.plain("stone2", "#6d5a4a", 0.7), (s * 3.3, -4.0 + j * 2.4, 0), n=24), 0.008)
        box("w", (0.1, 18, 5), (s * 5.4, 0, 2.5), M.plain("panel", "#1d100b", 0.35, 0.35, 4, coat=0.3))


def street():
    """a narrow old street at night: lit windows, lamps, snow on everything"""
    world("#0b1224", 0.45, top=[(0.7, "#050812")]); night_sky(moon=(4, 60, 26), r=2.4)
    snow = M.plain("snow", "#8b9dbb", 0.75, 0.08, 1.2, 0.3); rf = M.plain("roof", "#141318", 0.6, 0.2, 20); rnd = random.Random(9)
    box("road", (4.4, 60, 0.1), (0, 14, -0.05), M.plain("cobble", "#2b2a30", 0.25, 0.5, 5, 0.8, coat=0.3))
    for s in (-1, 1):
        box("pav", (1.8, 60, 0.22), (s * 3.0, 14, 0.0), snow, bevel=0.05); y = -10.0
        while y < 40:
            w, h = rnd.uniform(2.8, 4.4), rnd.uniform(4.6, 7.2); c = rnd.choice(("#3a1a14", "#2f241e", "#42261a", "#28201f")); x = s * 5.4
            ink(box("h", (3.0, w - 0.05, h), (x, y + w / 2, h / 2), M.plain("hs" + c, c, 0.85, 0.25, 7, 0.2), bevel=0.02), 0.02)
            bm = bmesh.new(); v = [bm.verts.new(q) for q in ((x - 1.7, y, h), (x + 1.7, y, h), (x + 1.7, y + w, h), (x - 1.7, y + w, h), (x, y, h + 1.6), (x, y + w, h + 1.6))]
            for f in ((0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)):
                bm.faces.new([v[i] for i in f])
            ink(obj("rf", bm, snow), 0.02)
            for i in range(2):
                for j in range(int(h // 1.7)):
                    lit = rnd.random() < 0.5; yy, zz = y + w * (0.27 + 0.46 * i), 1.35 + j * 1.6; xx = x - s * 1.52
                    box("wn", (0.05, 0.75, 1.0), (xx, yy, zz), M.glow("win", "#ff9d3a", 1.5) if lit else M.plain("winoff", "#0b1322", 0.1, coat=1), bevel=0)
                    for q in ((0.07, 0.04, 1.0), (0.07, 0.75, 0.04)):
                        box("wb", q, (xx - s * 0.02, yy, zz), rf, bevel=0)
                    box("si", (0.2, 0.95, 0.08), (xx - s * 0.06, yy, zz - 0.55), snow, bevel=0.02)
            y += w
        for k in range(8):
            yy = -6 + 5.6 * k + (2.8 if s > 0 else 0); lathe("lp", [(0.10, 0), (0.05, 0.25), (0.035, 2.7), (0.09, 2.75)], rf, (s * 2.35, yy, 0.1), n=12); ink(lathe("lh", [(0.10, 2.85), (0.16, 3.2), (0.20, 3.22), (0.02, 3.42)], rf, (s * 2.35, yy, 0.1), n=6), 0.01)
            ball("lb", 0.11, (s * 2.35, yy, 3.12), M.glow("lampb", "#ffb35a", 5), (1, 1, 1.3), seg=12); light("POINT", (s * 2.30, yy, 3.0), 150, "#ff9a3c", 0.12)
