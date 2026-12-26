"""anim.rooms: the painted rooms (owner 2026-12-23: "fejleszd a videókat, fullos grafika, mindenen javíts").

Grandpa's den and the family living room, painted again as matte paintings: real wood grain, turned lamps, buttoned
leather and velvet folds that catch the light (the same colour + normal brushes as the figures, anim/atelier.py), a
parquet floor and a Persian rug laid out in true perspective, contact shadows, and the mirror of the lamp in the
varnish. Everything that stands still is painted and lit once per film (`atelier.plate`) and only copied after that, so
the richer picture costs no render time. Fire, rain, twinkling lights and the sky still move.

Same names, seats and options as before (sets.Den, places.Home): every script written so far gets the new look.
"""
import math

import cairo
import numpy as np

from .core import clamp, noise, rand, mixc, W, H
from . import atelier as at
from . import fx, sets, places
from . import oldmoney as om
from .atelier import plate, smooth_path, poly_path, ell_path, rr_path, taper_path, shade_c, mix_c, TAU

GOLD = (0.86, 0.62, 0.26)
_TEX = {}


# ------------------------------------------------------------------ textures (numpy, once)
def _noise2(h, w, cy, cx, seed):
    """smooth noise with cells cy x cx px, tileable"""
    rng = np.random.default_rng(seed)
    gy, gx = max(1, int(round(h / cy))), max(1, int(round(w / cx)))
    g = rng.random((gy, gx)).astype(np.float32)
    y = np.arange(h, dtype=np.float32) * gy / h
    x = np.arange(w, dtype=np.float32) * gx / w
    y0, x0 = y.astype(int), x.astype(int)
    v, u = (y - y0), (x - x0)
    v, u = (v * v * (3 - 2 * v))[:, None], (u * u * (3 - 2 * u))[None, :]
    y0 %= gy; x0 %= gx
    y1, x1 = (y0 + 1) % gy, (x0 + 1) % gx
    return (g[y0][:, x0] * (1 - u) + g[y0][:, x1] * u) * (1 - v) + (g[y1][:, x0] * (1 - u) + g[y1][:, x1] * u) * v


def wood_tex(n=768):
    """wood grain running along y, 0..1 around 0.5"""
    k = "wood"
    if k not in _TEX:
        warp = _noise2(n, n, 260, 120, 3) * 2.6 + _noise2(n, n, 90, 60, 4) * 0.5
        x = np.arange(n, dtype=np.float32)[None, :] / n
        ring = 0.5 + 0.5 * np.sin(TAU * (x * 9 + warp))
        fib = _noise2(n, n, 150, 3, 5) * 0.6 + _noise2(n, n, 60, 2, 6) * 0.4
        _TEX[k] = np.clip(0.5 + (ring - 0.5) * 0.36 + (fib - 0.5) * 0.75, 0, 1)
    return _TEX[k]


def mottle_tex(n=768):
    k = "mottle"
    if k not in _TEX:
        a = _noise2(n, n, 190, 190, 11) * 0.5 + _noise2(n, n, 64, 64, 12) * 0.28 + _noise2(n, n, 14, 14, 13) * 0.14 + _noise2(n, n, 3, 3, 14) * 0.10
        _TEX[k] = np.clip((a - a.mean()) * 1.5 + 0.5, 0, 1)
    return _TEX[k]


def tex_surface(kind):
    """the texture as a tile for soft-light painting"""
    k = kind + "_s"
    if k not in _TEX:
        a = (wood_tex() if kind == "wood" else mottle_tex()) * 255
        n = a.shape[0]
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
        b = np.ndarray((n, n, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        b[:, :, :3] = a.astype(np.uint8)[:, :, None]; b[:, :, 3] = 255
        s.mark_dirty()
        _TEX[k] = s
    return _TEX[k]


def grain(pen, path, kind="wood", a=0.6, scale=0.6, ang=0.0, ox=0.0, oy=0.0):
    c = pen.c
    c.save(); c.new_path(); path(c); c.clip()
    p = cairo.SurfacePattern(tex_surface(kind)); p.set_extend(cairo.EXTEND_REPEAT); p.set_filter(cairo.FILTER_BILINEAR)
    m = cairo.Matrix(); m.scale(1 / scale, 1 / scale); m.rotate(ang); m.translate(ox, oy); p.set_matrix(m)
    c.set_operator(cairo.OPERATOR_OVERLAY); c.set_source(p); c.paint_with_alpha(a)
    c.restore()


def lg(x0, y0, x1, y1, *stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for s in stops:
        g.add_color_stop_rgba(s[0], *s[1:]) if len(s) == 5 else g.add_color_stop_rgb(s[0], *s[1:])
    return g


def rg(x, y, r, *stops):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    for s in stops:
        g.add_color_stop_rgba(s[0], *s[1:])
    return g


def wash(c, x, y, r, col, a, op=cairo.OPERATOR_ADD, sy=1.0):
    c.save(); c.translate(x, y); c.scale(1, sy); c.set_operator(op)
    c.set_source(rg(0, 0, r, (0, *col, a), (0.45, *col, a * 0.38), (1, *col, 0))); c.arc(0, 0, r, 0, TAU); c.fill(); c.restore()


def bevel(pen, x, y, w, h, col, d=12, tex=None):
    """a raised wood panel: four mitred slopes round a flat field"""
    X, Y = x + w, y + h
    for q, nrm in (([(x, y), (X, y), (X - d, y + d), (x + d, y + d)], (0, -1)), ([(x, Y), (X, Y), (X - d, Y - d), (x + d, Y - d)], (0, 1)),
                   ([(x, y), (x + d, y + d), (x + d, Y - d), (x, Y)], (-1, 0)), ([(X, y), (X - d, y + d), (X - d, Y - d), (X, Y)], (1, 0))):
        # a slope = a pillow whose centre is far to the other side
        k = 0.72
        cx = sum(p[0] for p in q) / 4 - nrm[0] * 100 * k
        cy = sum(p[1] for p in q) / 4 - nrm[1] * 100 * k
        pen.part(poly_path(q), col, (cx, cy, 1, 0, 100, 100) if nrm[1] == 0 else (cx, cy, 1, 0, 1e5, 100), 0.25, outline=False)
        if nrm[1] == 0 and pen.n is not None:
            pen._normals(poly_path(q), (cx, cy, 1, 0, 100, 1e5), 0.25)
    pen.part(rr_path(x + d, y + d, w - 2 * d, h - 2 * d, 1), shade_c(col, 1.04), None, 0.12, outline=False)
    if tex:
        grain(pen, rr_path(x, y, w, h, 1), "wood", tex, 0.55, 0, x * 1.7, y)


def moulding(pen, x0, x1, y, h, col, gloss=0.3, tex=0.5):
    """a horizontal rail with a rounded face"""
    pen.part(rr_path(x0, y, x1 - x0, h, 1), col, ((x0 + x1) / 2, y + h * 0.5, 1, 0, 1e5, h * 0.62), gloss, outline=False)
    grain(pen, rr_path(x0, y, x1 - x0, h, 1), "wood", tex, 0.5, math.pi / 2)
    pen.line_(poly_path([(x0, y + h), (x1, y + h)], False), (0, 0, 0), 3, 0.55)


# ------------------------------------------------------------------ perspective floors
def floor_plate(key, col, x0=-1000.0, x1=2500.0, y0=1400.0, y1=2150.0, k=0.9, cx=560.0, cam=(2.6, 0.0), rug=None, plank="herring", lights=(),
                gloss=0.25, dark=0.55):
    """a varnished wood floor + rug in perspective. rug = dict(x, z, w, l, style, cols). lights = [(x, y, r, col, a)]"""
    pl = at._PLATES.get(key)
    if pl is not None:
        return pl
    w, h = int((x1 - x0) * k), int((y1 - y0) * k)
    ys = np.linspace(y0, y1, h, dtype=np.float32)
    xs = np.linspace(x0, x1, w, dtype=np.float32)
    yh = y0 - 520.0                                    # the eye line: the floor opens towards us
    d = 520.0 / (ys - yh)                              # 1 at the wall, smaller = nearer
    X = (xs[None, :] - cx) * d[:, None]                # world x on the floor (wall scale)
    Z = ((1.0 - d) * 1500.0)[:, None] * np.ones((1, w), np.float32)
    wt, mt = wood_tex(), mottle_tex()
    n = wt.shape[0]
    pw, pl_ = 46.0, 230.0
    if plank == "herring":
        a, b = (X + Z) * 0.7071, (X - Z) * 0.7071
        i, j = np.floor(a / pw), np.floor(b / pw)
        m = 5
        sel = np.mod(i - j, 2 * m) < m
        u = np.where(sel, a, b); v = np.where(sel, b, a)
        pid = np.where(sel, np.floor(b / pw) * 31 + np.floor((a - np.mod(np.floor(b / pw), 2 * m) * pw) / (m * pw)) * 7,
                       np.floor(a / pw) * 17 + np.floor((b - (np.mod(np.floor(a / pw), 2 * m) - m + 1) * pw) / (m * pw)) * 13 + 5)
        along, across = u, v
    else:
        i = np.floor(X / pw)
        off = np.mod(i * 97.0, pl_)
        pid = i * 31 + np.floor((Z + off) / pl_) * 7
        along, across = Z, X
        endc = np.abs(np.mod(Z + off, pl_) - 1.5)
    edge = np.minimum(np.mod(across, pw), pw - np.mod(across, pw))
    pr = np.mod(np.sin(pid * 12.9898) * 43758.547, 1.0).astype(np.float32)
    tx = np.mod(across * 3.0 + pid * 53, n).astype(np.int32)
    ty = np.mod(along * 1.6 + pid * 131, n).astype(np.int32)
    g = wt[ty, tx]
    lum = (0.72 + 0.42 * pr) * (0.62 + 0.76 * g)
    seam = np.clip(edge / 2.2, 0, 1) if plank == "herring" else np.clip(np.minimum(edge, endc) / 2.0, 0, 1)
    lum *= 0.42 + 0.58 * seam
    img = np.stack([np.float32(col[c]) * lum * (1 + (pr - 0.5) * (0.10, 0.0, -0.10)[c]) for c in range(3)], 2)
    shin = np.full((h, w), np.float32(gloss))
    if rug:
        ru, rv = (X - (rug["x"] - cx)) / (rug["w"] / 2), (Z - rug["z"]) / (rug["l"] / 2)
        R = _persian(ru, rv, rug["w"] / rug["l"], rug["cols"], rug.get("style", "medallion"))
        weave = 0.80 + 0.40 * mt[np.mod(Z * 5, n).astype(np.int32), np.mod(X * 5, n).astype(np.int32)]
        ins = (np.abs(ru) < 1) & (np.abs(rv) < 1)
        fr = (np.abs(ru) >= 1) & (np.abs(ru) < 1.035) & (np.abs(rv) < 0.985) & (np.mod(Z, 9.0) < 5.0)
        sh = np.clip(1 - np.maximum(np.abs(ru) - 1.0, np.abs(rv) - 1.0) / 0.05, 0, 1) * ~ins
        img *= (1 - 0.55 * sh)[:, :, None]
        img[ins] = (R * weave[:, :, None])[ins]
        img[fr] = np.array(rug["cols"][3], np.float32) * 0.8
        shin[ins | fr] *= 0.12
    out = img * dark
    XX, YY = np.meshgrid(xs, ys)
    for (lx, ly, lr, lc, la) in lights:
        q = np.sqrt((XX - lx) ** 2 + ((YY - ly) * 2.6) ** 2) / lr
        e = np.exp(-q * q * 1.6) * la
        out += img * (e[:, :, None] * np.array(lc, np.float32))
        st = np.exp(-((XX - lx) / (lr * 0.16)) ** 2) * np.exp(-(YY - y0) / 260.0) * la       # the mirror streak
        out += (shin * st * (0.6 + 0.5 * g))[:, :, None] * np.array(lc, np.float32) * 0.55
    fall = 1.0 - 0.62 * np.clip((ys - (y0 + 180)) / 520.0, 0, 1) ** 1.2
    out *= fall[:, None, None]
    out *= (0.45 + 0.55 * np.clip((ys - y0) / 46.0, 0, 1))[:, None, None]            # occlusion where it meets the wall
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    b = np.ndarray((h, w, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    b[:, :, :3] = np.clip(out[:, :, ::-1] * 255, 0, 255).astype(np.uint8); b[:, :, 3] = 255
    s.mark_dirty()
    pl = at._PLATES[key] = at.Plate(s, x0, y0, k)
    return pl


def _persian(u, v, asp, cols, style):
    """a Persian rug: guard stripes, a border of rosettes, a field of vines, a lobed medallion"""
    base, field, dark, cream, gold = [np.array(c, np.float32) for c in cols]
    au, av = np.abs(u), np.abs(v)
    e = np.minimum((1 - au) * asp, (1 - av))             # distance from the edge (v units)
    img = np.zeros(u.shape + (3,), np.float32) + base

    def put(m, c, a=1.0):
        m = np.clip(m, 0, 1)[:, :, None] * a
        img[:] = img * (1 - m) + c * m

    def band(a, b, s=0.006):
        return np.clip((e - a) / s, 0, 1) * np.clip((b - e) / s, 0, 1)
    U, V = u * asp, v
    # field: a lattice of small flowers on curling stems
    put(np.clip((e - 0.30) / 0.006, 0, 1), field)
    q = 0.21
    fx_, fy_ = np.mod(U + q / 2, q) - q / 2, np.mod(V + q / 2, q) - q / 2
    r, th = np.hypot(fx_, fy_), np.arctan2(fy_, fx_)
    inner = np.clip((e - 0.31) / 0.006, 0, 1)
    put(inner * np.clip((0.050 + 0.016 * np.cos(6 * th) - r) / 0.008, 0, 1), gold, 0.75)
    put(inner * np.clip((0.022 - r) / 0.006, 0, 1), dark)
    vine = np.abs(np.sin(U * TAU / q * 0.5 + 0.9 * np.sin(V * TAU / q * 0.5)))
    put(inner * np.clip((0.10 - vine) / 0.08, 0, 1), dark, 0.45)
    # medallion
    R, T = np.hypot(U * 0.80, V), np.arctan2(V, U * 0.80)
    lob = 0.46 + 0.045 * np.abs(np.cos(8 * T))
    put(np.clip((lob - R) / 0.008, 0, 1), dark)
    put(np.clip((lob - 0.030 - R) / 0.008, 0, 1), gold)
    put(np.clip((lob - 0.050 - R) / 0.008, 0, 1), base)
    put(np.clip((0.30 + 0.05 * np.cos(12 * T) - R) / 0.008, 0, 1), cream, 0.85)
    put(np.clip((0.25 + 0.05 * np.cos(12 * T) - R) / 0.008, 0, 1), field)
    put(np.clip((0.13 + 0.03 * np.cos(8 * T) - R) / 0.008, 0, 1), gold)
    put(np.clip((0.07 - R) / 0.008, 0, 1), dark)
    # border: rosettes between guard stripes
    put(band(0.0, 0.30), dark)
    put(band(0.012, 0.034), gold); put(band(0.268, 0.290), gold); put(band(0.040, 0.066), base); put(band(0.234, 0.260), base)
    along = np.where((1 - au) * asp < (1 - av), V, U)
    p = 0.19
    ba, be = np.mod(along + p / 2, p) - p / 2, e - 0.150
    r, th = np.hypot(ba, be), np.arctan2(be, ba)
    bm = band(0.070, 0.230)
    put(bm * np.clip((0.062 + 0.012 * np.cos(8 * th) - r) / 0.007, 0, 1), base)
    put(bm * np.clip((0.042 + 0.010 * np.cos(8 * th) - r) / 0.007, 0, 1), cream, 0.9)
    put(bm * np.clip((0.018 - r) / 0.006, 0, 1), gold)
    return img


# ------------------------------------------------------------------ furniture
def leather_chair(pen, part, col, tuft=True):
    """the chesterfield wingback in its own units (seat centre 0, floor 0, facing right; sets.wingback's outline)"""
    dk, hi = shade_c(col, 0.6), shade_c(col, 1.35)

    def buttons(path, x0, y0, x1, y1, st):
        pen.save(); pen.clip(path)
        row, y = 0, y0
        while y < y1 + st:                                 # every diamond is its own small cushion
            x = x0 - st + (row % 2) * st / 2
            while x < x1 + st:
                q = [(x, y - st * 0.52), (x + st * 0.52, y), (x, y + st * 0.52), (x - st * 0.52, y)]
                pen.part(poly_path(q), col, (x, y, 1, 0, st * 0.80, st * 0.80), 0.55, outline=False)
                x += st
            y += st / 2; row += 1
        row, y = 0, y0
        while y < y1 + st:
            x = x0 - st + (row % 2) * st / 2
            while x < x1 + st:
                q = [(x, y - st * 0.5), (x + st * 0.5, y), (x, y + st * 0.5), (x - st * 0.5, y)]
                pen.line_(poly_path(q), (0.03, 0.0, 0.0), 2.0, 0.42)
                b = ell_path(x, y - st * 0.5, st * 0.11, st * 0.11)
                pen.part(b, dk, (x, y - st * 0.5, 1, 0, st * 0.13, st * 0.13), 0.7, lw=1.6)
                x += st
            y += st / 2; row += 1
        grain(pen, path, "mottle", 0.35, 0.35)
        pen.restore()

    def nails(pts, r=4.0):
        for x, y in pts:
            pen.part(ell_path(x, y, r, r), GOLD, (x, y, 1, 0, r * 1.05, r * 1.05), 1.0, lw=1.4)
    if part == "back":
        for lx in (-140, 46):                                 # turned legs with brass casters
            pen.part(smooth_path([(lx - 6, -46), (lx + 22, -46), (lx + 17, -26), (lx + 13, -8), (lx + 2, -8), (lx, -26)], k=0.7), (0.16, 0.07, 0.04), (lx + 8, -26, 1, 0, 15, 90), 0.6)
            pen.part(ell_path(lx + 7, -6, 8, 6), GOLD, (lx + 7, -6, 1, 0, 9, 7), 0.9, lw=1.5)
        back = smooth_path([(-150, -44), (-168, -300), (-190, -470), (-196, -540), (-164, -588), (-116, -580), (-92, -530), (-86, -440), (-66, -180), (-50, -44)], k=0.8)
        pen.part(back, col, (-122, -330, 0.09, -1, 420, 74), 0.5)
        buttons(back, -190, -560, -50, -80, 44)
        # the wing curls forward
        wing = smooth_path([(-100, -560), (-66, -566), (-30, -520), (-26, -440), (-44, -360), (-60, -290), (-84, -290), (-92, -420)], k=0.85)
        pen.part(wing, col, (-62, -430, 0.05, -1, 190, 46), 0.6)
        grain(pen, wing, "mottle", 0.35, 0.35)
        pen.line_(smooth_path([(-90, -552), (-62, -556), (-38, -514), (-35, -440), (-52, -362), (-66, -300)], False), hi, 2.4, 0.5)
        nails([(-157 - 30 * (i / 15.0), -70 - 440 * (i / 15.0)) for i in range(16)])
        # seat: a fat cushion with piping
        pen.part(rr_path(-150, -124, 226, 86, 8), dk, (-37, -84, 1, 0, 900, 60), 0.4)
        nails([(-138 + i * 23, -52) for i in range(10)], 3.4)
        cu = smooth_path([(-150, -128), (-150, -166), (-120, -184), (20, -184), (76, -174), (90, -148), (74, -124), (0, -120)], k=0.7)
        pen.part(cu, col, (-30, -146, 1, 0, 170, 44), 0.6)
        grain(pen, cu, "mottle", 0.35, 0.35)
        pen.line_(smooth_path([(-146, -138), (0, -132), (84, -142)], False), (0, 0, 0), 2.5, 0.5)
    else:
        panel = smooth_path([(-150, -50), (-154, -200), (-140, -262), (-60, -272), (60, -268), (88, -240), (80, -120), (78, -50)], k=0.5)
        pen.part(panel, col, (-36, -140, 1, 0, 330, 190), 0.45)
        buttons(rr_path(-144, -236, 214, 180, 14), -144, -236, 72, -60, 46)
        roll = smooth_path([(-152, -240), (-154, -276), (-126, -300), (-20, -304), (70, -300), (98, -286), (104, -258), (84, -238), (-20, -236)], k=0.7)
        pen.part(roll, col, (-24, -262, 1, 0, 800, 42), 0.75)
        grain(pen, roll, "mottle", 0.35, 0.35)
        for i in range(6):                                     # gathers of the leather over the roll
            x = -120 + i * 34
            pen.line_(smooth_path([(x, -300), (x + 6, -272), (x + 2, -242)], False), (0.02, 0, 0), 2.0, 0.28)
        pen.part(ell_path(80, -262, 35, 37), col, (80, -262, 1, 0, 40, 42), 0.8)        # the scroll
        pen.part(ell_path(80, -262, 21, 23), dk, (80, -262, 1, 0, 40, 42), 0.6, lw=1.6)
        pen.part(ell_path(80, -262, 6, 6), GOLD, (80, -262, 1, 0, 7, 7), 1.0, lw=1.6)
        nails([(80 + 28 * math.cos(a), -262 + 30 * math.sin(a)) for a in [i * TAU / 16 for i in range(16)]], 2.7)
        nails([(76, -218 + i * 22) for i in range(8)], 3.4)
        nails([(-140 + i * 22, -58) for i in range(10)], 3.4)


def velvet(pen, x0, x1, y0, y1, col, n=6, tie=None, seed=0.0):
    """a heavy curtain: each fold is a column that catches the light on one side"""
    w = (x1 - x0) / n
    pen.part(rr_path(x0 - 3, y0, x1 - x0 + 6, y1 - y0, 2), shade_c(col, 0.4), None, 0.0)
    for i in range(n):
        a, b = x0 + i * w, x0 + (i + 1.12) * w
        s = 9 * math.sin(i * 1.9 + seed)
        p = smooth_path([(a, y0), (b, y0), (b + s * 0.4, y0 + (y1 - y0) * 0.35), (b + s, y0 + (y1 - y0) * 0.7), (b + s * 0.5, y1), (a + s * 0.5, y1), (a + s, y0 + (y1 - y0) * 0.7), (a + s * 0.4, y0 + (y1 - y0) * 0.35)], k=0.6)
        pen.part(p, shade_c(col, 0.86 + 0.22 * rand(i, seed + 2)), ((a + b) / 2 + s * 0.4, (y0 + y1) / 2, 0, 1, 1e5, w * 0.62), 0.22, outline=False)
    grain(pen, rr_path(x0, y0, x1 - x0, y1 - y0, 2), "mottle", 0.30, 0.5)


def shade_lamp(pen, x, y, w, h, on, col=(1.0, 0.72, 0.36), n=13):
    """a pleated silk lampshade: x centre, y bottom edge"""
    a = [(x - w * 0.5, y), (x - w * 0.33, y - h), (x + w * 0.33, y - h), (x + w * 0.5, y)]
    pa = poly_path(a)
    if on:
        g = lg(0, y - h, 0, y, (0, *shade_c(col, 0.62)), (0.45, *shade_c(col, 0.98)), (0.8, min(1, col[0] * 1.06), col[1] * 1.14, col[2] * 1.25), (1, *shade_c(col, 0.9)))
    else:
        g = lg(0, y - h, 0, y, (0, 0.40, 0.33, 0.25), (1, 0.52, 0.44, 0.34))
    c = pen.c
    pen.part(pa, g, None, 0.0)
    pen.save(); pen.clip(pa)
    if on:
        c.set_source(lg(x - w * 0.5, 0, x + w * 0.5, 0, (0, 0.25, 0.08, 0.0, 0.55), (0.35, 0.25, 0.08, 0, 0.0), (0.65, 0.25, 0.08, 0, 0.0), (1, 0.25, 0.08, 0.0, 0.55))); c.paint()
    for i in range(n + 1):
        u = i / n * 2 - 1
        pen.line_(poly_path([(x + u * w * 0.33, y - h), (x + u * w * 0.5, y)], False), (0.35, 0.14, 0.03), 1.6, 0.34)
    pen.restore()
    for yy, ww in ((y - 4, w), (y - h, w * 0.66)):
        pen.part(rr_path(x - ww / 2 - 2, yy - 1, ww + 4, 6, 3), (0.72, 0.48, 0.20), (x, yy + 2, 1, 0, 1e4, 4), 0.6, lw=1.0)


def turned(pen, x, prof, col, gloss=0.9):
    """a lathe-turned column (brass, wood): prof = [(y, radius), ...]"""
    L = [(x - r, y) for y, r in prof] + [(x + r, y) for y, r in reversed(prof)]
    pen.part(smooth_path(L, k=0.75), col, (x, 0, 0, 1, 1e5, max(r for _, r in prof) * 0.95), gloss, lw=1.6)
    for (y, r) in prof[1:-1]:
        pen.line_(poly_path([(x - r * 0.9, y), (x + r * 0.9, y)], False), (0.16, 0.07, 0.01), 1.4, 0.45)


def crystal(pen, x, y, s, kind="decanter"):
    """cut crystal with whisky: dark amber body, bright facet edges, a hot core where the lamp shines through"""
    c = pen.c
    c.save(); c.translate(x, y); c.scale(s, s)
    if kind == "decanter":
        body = smooth_path([(-42, 0), (-45, -30), (-45, -86), (-38, -112), (-16, -124), (16, -124), (38, -112), (45, -86), (45, -30), (42, 0)], k=0.6)
        lvl, hw, top = -80, 45, -124
    else:
        body = poly_path([(-29, 0), (-34, -70), (34, -70), (29, 0)])
        lvl, hw, top = -40, 34, -70
    if kind == "decanter":
        neck = poly_path([(-13, -122), (-11, -156), (11, -156), (13, -122)])
        c.new_path(); neck(c); c.set_source(lg(-13, 0, 13, 0, (0, 0.9, 0.8, 0.7, 0.55), (0.3, 0.12, 0.07, 0.05, 0.6), (0.7, 0.3, 0.2, 0.15, 0.5), (1, 1, 0.9, 0.8, 0.6))); c.fill()
        c.rectangle(-19, -166, 38, 11); c.set_source(lg(-19, 0, 19, 0, (0, 1, 0.92, 0.8, 0.8), (0.4, 0.3, 0.2, 0.15, 0.7), (1, 1, 0.92, 0.8, 0.7))); c.fill()
        c.arc(0, -188, 23, 0, TAU); c.set_source(rg(-7, -196, 34, (0, 1, 0.95, 0.85, 0.75), (0.5, 0.45, 0.28, 0.18, 0.55), (1, 0.95, 0.75, 0.5, 0.7))); c.fill()
        for k in range(6):
            a = k * TAU / 6 + 0.3
            c.move_to(0, -188); c.line_to(23 * math.cos(a), -188 + 23 * math.sin(a))
        c.set_source_rgba(1, 0.96, 0.88, 0.5); c.set_line_width(1.6); c.stroke()
    c.save(); c.new_path(); body(c); c.clip()
    c.set_source_rgba(0.10, 0.06, 0.05, 0.62); c.paint()
    c.rectangle(-60, lvl, 120, -lvl)
    c.set_source(lg(-hw, 0, hw, 0, (0, 0.22, 0.05, 0.01), (0.22, 0.62, 0.20, 0.03), (0.42, 0.98, 0.50, 0.12), (0.60, 0.80, 0.32, 0.06), (0.85, 0.36, 0.10, 0.02), (1, 0.55, 0.20, 0.05))); c.fill()
    c.set_source(rg(-4, -14, 46, (0, 1.0, 0.78, 0.36, 0.85), (1, 1.0, 0.5, 0.1, 0))); c.rectangle(-60, lvl, 120, -lvl); c.fill()
    c.save(); c.translate(0, lvl); c.scale(1, 0.10); c.arc(0, 0, hw * 1.02, 0, TAU); c.restore(); c.set_source_rgba(1, 0.74, 0.36, 0.85); c.fill()
    st = 15.0                                                 # diamond cuts: lit edges up, dark edges down
    for i in range(-8, 9):
        for dx, col, a in ((0, (1, 0.90, 0.70), 0.50), (1.6, (0.10, 0.02, 0.0), 0.45)):
            c.move_to(i * st + dx, 0); c.line_to(i * st + 34 + dx, -52)
            c.set_source_rgba(*col, a); c.set_line_width(1.5); c.stroke()
            c.move_to(i * st + dx, 0); c.line_to(i * st - 34 + dx, -52)
            c.set_source_rgba(*col, a * 0.8); c.set_line_width(1.5); c.stroke()
    c.rectangle(-60, -10, 120, 10); c.set_source(lg(-hw, 0, hw, 0, (0, 1, 0.9, 0.75, 0.5), (0.5, 0.5, 0.22, 0.06, 0.5), (1, 1, 0.9, 0.75, 0.6))); c.fill()
    for (x0, w, a) in ((-hw + 5, 7, 0.75), (-hw + 16, 2.5, 0.45), (hw - 11, 4, 0.50)):
        c.rectangle(x0, top + 8, w, -top - 16); c.set_source(lg(0, top, 0, 0, (0, 1, 0.97, 0.92, a), (0.6, 1, 0.85, 0.6, a * 0.4), (1, 1, 0.85, 0.6, 0.0))); c.fill()
    if kind != "decanter":                                    # ice
        for (ix, iy, an) in ((-9, lvl - 3, 0.3), (11, lvl + 1, -0.25)):
            c.save(); c.translate(ix, iy); c.rotate(an); c.rectangle(-10, -10, 20, 19); c.restore()
            c.set_source(lg(ix - 10, iy - 10, ix + 10, iy + 10, (0, 1, 1, 1, 0.75), (1, 1, 0.8, 0.5, 0.25))); c.fill()
    c.restore()
    c.new_path(); body(c); c.set_source_rgba(1, 0.93, 0.80, 0.62); c.set_line_width(1.8); c.stroke()
    if kind != "decanter":
        c.save(); c.translate(0, top); c.scale(1, 0.14); c.arc(0, 0, 34, 0, TAU); c.restore(); c.set_source_rgba(1, 0.96, 0.88, 0.8); c.set_line_width(1.8); c.stroke()
    c.restore()


class _NoGlow:
    """swallows glow drawing while a plate is painted"""
    def __getattr__(self, k):
        return lambda *a, **kw: None


def books(pen, x, y, w, h, seed, cols):
    """leather volumes on a shelf (y = shelf top): rounded spines, raised gilt bands"""
    bx, i = x, 0
    while bx < x + w - 12:
        n = 2 + int(rand(i, seed) * 5)
        col = cols[int(rand(i, seed + 1) * len(cols))]
        bw, bh = 17 + 12 * rand(i, seed + 2), h * (0.68 + 0.28 * rand(i, seed + 3))
        for k in range(n):
            if bx + bw > x + w:
                break
            lean = 0
            c = shade_c(col, 0.80 + 0.35 * rand(i * 9 + k, seed + 4))
            p = rr_path(bx, y - bh, bw - 1.5, bh, 4)
            pen.part(p, c, (bx + bw / 2, y - bh / 2, 0, 1, 1e5, bw * 0.55), 0.45, lw=1.2)
            for fy in (0.10, 0.22, 0.74, 0.86):
                pen.part(rr_path(bx + 0.6, y - bh * (1 - fy), bw - 2.8, 4.2, 2), shade_c(c, 1.25), (bx + bw / 2, y - bh * (1 - fy) + 2, 1, 0, bw * 0.55, 3), 0.5, outline=False)
                pen.line_(poly_path([(bx + 2, y - bh * (1 - fy) + 6), (bx + bw - 3.5, y - bh * (1 - fy) + 6)], False), (0.95, 0.68, 0.30), 1.4, 0.75)
            if bw > 20:
                pen.line_(poly_path([(bx + bw * 0.28, y - bh * 0.58), (bx + bw * 0.68, y - bh * 0.58)], False), (0.95, 0.70, 0.34), 2.0, 0.7)
                pen.line_(poly_path([(bx + bw * 0.34, y - bh * 0.52), (bx + bw * 0.62, y - bh * 0.52)], False), (0.95, 0.70, 0.34), 1.4, 0.5)
            bx += bw
        bx += 5 * rand(i, seed + 6)
        i += 1


# ------------------------------------------------------------------ Grandpa's den
WOOD = (0.215, 0.105, 0.058)
OXBLOOD = (0.335, 0.042, 0.038)
LEATHERS = [(0.34, 0.09, 0.07), (0.24, 0.13, 0.07), (0.11, 0.17, 0.12), (0.13, 0.09, 0.08), (0.42, 0.24, 0.11), (0.27, 0.06, 0.08), (0.10, 0.12, 0.19)]
DEN_L = dict(dir=(-0.80, -0.60), rim=(1.0, 0.72, 0.40), key=(1.0, 0.76, 0.48), key_a=0.95, amb=(0.30, 0.25, 0.27))


class Den(sets.Den):
    """the painted den (same seats, options and story props as sets.Den)"""

    def _wall(self):
        def draw(pen):
            x0, x1 = -1000, 2400
            whole = rr_path(x0, -420, x1 - x0, 1830, 0)

            def holed(c):
                whole(c)
            pen.part(holed, WOOD, None, 0.10, outline=False)
            grain(pen, holed, "wood", 0.75, 0.9)
            for i in range(-6, 15):                              # raised panels, two tiers
                px = -20 + i * 190
                if 470 < px + 95 < 1030:
                    continue
                bevel(pen, px + 14, -300, 162, 1230, WOOD, 13, 0.55)
                bevel(pen, px + 14, 1010, 162, 330, WOOD, 13, 0.55)
            for px in (505, 975):                                # the window bay: slim side panels
                pass
            moulding(pen, x0, x1, 950, 34, shade_c(WOOD, 1.35))
            moulding(pen, x0, x1, 1356, 48, shade_c(WOOD, 1.15))
            # the library behind his chair
            X, Y, W_, H_ = -230, -330, 690, 1730
            pen.part(rr_path(X, Y, W_, H_, 2), (0.035, 0.016, 0.012), None, 0.0)
            rows = [-60, 170, 395, 615, 835, 1060, 1290]
            for r, sy in enumerate(rows):
                hh = 205
                gaps = {1: (250, 420), 2: (-40, 110), 3: (240, 420)}.get(r)
                if gaps:
                    books(pen, X + 26, sy, gaps[0] - X - 30, hh, 7 + r * 13, LEATHERS)
                    books(pen, gaps[1], sy, X + W_ - 24 - gaps[1], hh, 9 + r * 17, LEATHERS)
                else:
                    books(pen, X + 26, sy, W_ - 52, hh, 7 + r * 13, LEATHERS)
                c = pen.c                                        # deep shade under every shelf
                c.rectangle(X, sy - hh - 24, W_, 120); c.set_source(lg(0, sy - hh - 24, 0, sy - hh + 96, (0, 0, 0, 0, 0.85), (1, 0, 0, 0, 0.0))); c.fill()
                moulding(pen, X + 12, X + W_ - 12, sy, 24, shade_c(WOOD, 1.5), 0.4)
            gc = _NoGlow()
            pen.c.save(); om.gold_lion(pen.c, None, 335, 615, 0.86) if False else None; pen.c.restore()
            for sx in (X - 10, X + W_ - 24):                     # fluted pilasters
                for j in range(3):
                    pen.part(rr_path(sx + j * 11, Y, 12, H_, 1), shade_c(WOOD, 1.4), (sx + j * 11 + 6, 0, 0, 1, 1e5, 7), 0.4, outline=False)
                grain(pen, rr_path(sx, Y, 34, H_, 1), "wood", 0.5, 0.5)
            moulding(pen, X - 26, X + W_ + 26, Y - 40, 46, shade_c(WOOD, 1.5), 0.4)
            # window: deep casing
            for (a, b, w, h) in ((520, 292, 30, 900), (912, 292, 30, 900)):
                pen.part(rr_path(a, b, w, h, 2), shade_c(WOOD, 1.5), (a + w / 2, 0, 0, 1, 1e5, w * 0.6), 0.4)
                grain(pen, rr_path(a, b, w, h, 2), "wood", 0.5, 0.5)
            moulding(pen, 500, 962, 262, 42, shade_c(WOOD, 1.6), 0.4)
            moulding(pen, 492, 970, 1176, 34, shade_c(WOOD, 1.7), 0.5)
            # a gilt-framed portrait right of the window + a sconce
            bevel(pen, 1130, 330, 330, 430, GOLD, 34)
            pen.part(rr_path(1164, 364, 262, 362, 2), lg(0, 364, 0, 726, (0, 0.10, 0.07, 0.05), (1, 0.18, 0.10, 0.06)), None, 0.0, lw=3)
            pen.save(); pen.clip(rr_path(1164, 364, 262, 362, 2))      # the founder: cap, beard, oil paint
            pen.part(ell_path(1295, 520, 52, 58), (0.80, 0.68, 0.52), (1295, 520, 1, 0, 56, 62), 0.1)
            pen.part(smooth_path([(1240, 545), (1295, 562), (1350, 545), (1338, 620), (1295, 642), (1252, 620)]), (0.72, 0.68, 0.62), (1295, 590, 1, 0, 60, 60), 0.0)
            pen.part(smooth_path([(1228, 498), (1240, 452), (1300, 438), (1358, 456), (1368, 500), (1298, 488)]), (0.10, 0.08, 0.08), (1298, 480, 1, 0, 80, 50), 0.1)
            pen.part(smooth_path([(1170, 740), (1200, 660), (1262, 630), (1328, 630), (1390, 660), (1420, 740)]), (0.09, 0.07, 0.08), (1295, 700, 1, 0, 140, 90), 0.1)
            grain(pen, rr_path(1164, 364, 262, 362, 2), "mottle", 0.5, 0.4)
            pen.restore()
            books_case = (1530, 330, 520)
            pen.part(rr_path(books_case[0], 330, 520, 1070, 2), (0.035, 0.016, 0.012), None, 0.0)
            for r, sy in enumerate((520, 740, 960, 1180, 1390)):
                books(pen, 1550, sy, 480, 195, 61 + r * 7, LEATHERS)
                moulding(pen, 1536, 2044, sy, 22, shade_c(WOOD, 1.5), 0.4)

        def post(a, x, y, k):
            """the lamp lights the wall: a warm pool that dies into the corners"""
            h, w = a.shape[:2]
            step = 8
            ys, xs = np.mgrid[0:h:step, 0:w:step].astype(np.float32)
            X, Y = xs / k + x, ys / k + y
            d1 = np.hypot(X - 90, (Y - 760) * 0.92) / 560.0
            d2 = np.hypot(X - 1295, (Y - 420)) / 420.0
            L = 0.30 + 1.45 * np.exp(-d1 * d1 * 1.3) + 0.55 * np.exp(-d2 * d2 * 1.6)
            L = np.kron(L, np.ones((step, step), np.float32))[:h, :w]
            wr = (0.86, 0.95, 1.04)                               # b g r: warmer where it is brighter
            f = a[:, :, :3].astype(np.float32)
            for ch in range(3):
                f[:, :, ch] *= L * (0.80 + 0.20 * wr[ch] * np.minimum(L, 1.4)) if ch < 2 else L * 1.04
            a[:, :, :3] = np.clip(f, 0, 255).astype(np.uint8)
        pl = at._PLATES.get("den_wall")
        if pl is None:
            pl = plate("den_wall", -1000, -420, 3400, 1826, 0.92, draw, DEN_L, post)
            c = cairo.Context(pl.surf)                            # ornaments + the hole for the window
            c.scale(pl.k, pl.k); c.translate(-pl.x, -pl.y)
            gl = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))
            om.gold_lion(c, gl, 330, 615, 0.92)
            om.brass_globe(c, gl, 335, 170, 68, 1.3, stand="table")
            om.mantel_clock(c, gl, 35, 395, 9.0, s=0.92)
            c.set_operator(cairo.OPERATOR_CLEAR); rr_path(550, 304, 362, 872, 4)(c); c.fill()
            c.set_operator(cairo.OPERATOR_OVER)
            c.set_source_rgb(0.14, 0.07, 0.04)                    # mullions
            for q in ((726, 304, 10, 872), (550, 560, 362, 9), (550, 860, 362, 9)):
                c.rectangle(*q); c.fill()
            pl.surf.flush()
        return pl

    def _curtains(self):
        def draw(pen):
            velvet(pen, 452, 572, 262, 1392, (0.27, 0.030, 0.038), 5, seed=1.0)
            velvet(pen, 890, 1010, 262, 1392, (0.27, 0.030, 0.038), 5, seed=2.4)
            pel = smooth_path([(438, 236), (1024, 236), (1026, 330), (940, 372), (840, 336), (731, 392), (622, 336), (522, 372), (436, 330)], k=0.7)
            pen.part(pel, (0.29, 0.034, 0.042), (731, 250, 1, 0, 1e4, 190), 0.25)
            grain(pen, pel, "mottle", 0.3, 0.5)
            for i in range(15):
                x = 446 + i * 40.6
                yy = 340 + 34 * abs(math.sin((x - 438) / 98.0 * math.pi / 2 + 0.3))
                pen.part(taper_path((x, yy - 8), (x, yy + 14), 7, 10), GOLD, (x, yy, 0, 1, 1e4, 6), 0.6, lw=1.2)
            for x in (512, 950):                                  # tie-backs
                pen.part(rr_path(x - 58, 980, 116, 22, 11), GOLD, (x, 993, 1, 0, 1e4, 15), 0.6)

        def post(a, x, y, k):
            h, w = a.shape[:2]
            X = np.arange(w, dtype=np.float32) / k + x
            L = 0.42 + 0.70 * np.exp(-((X - 420) / 330.0) ** 2)
            v = 1.0 - 0.25 * np.linspace(0, 1, h, dtype=np.float32)
            a[:, :, :3] = np.clip(a[:, :, :3] * (L[None, :] * v[:, None])[:, :, None], 0, 255).astype(np.uint8)
        return plate("den_curt", 420, 220, 620, 1190, 0.95, draw, DEN_L, post)

    def _chair(self, part, col=OXBLOOD, key="ox"):
        return plate(("wing", part, key), -215, -610, 340, 625, 1.7, lambda pen: leather_chair(pen, part, col), DEN_L, lw=2.6)

    def _paint_chair(self, c, part, x, s, f=1, **kw):
        c.save(); c.translate(x, self.floor); c.scale(s * f, s); self._chair(part, **kw).paint(c); c.restore()

    def chair_front(self, ctx):
        self._paint_chair(ctx, "front", self.chair_x, self.chair_s)

    def _lamp(self):
        def draw(pen):
            turned(pen, 0, [(0, 46), (-10, 44), (-16, 22), (-26, 12), (-40, 9), (-300, 6), (-316, 12), (-332, 7), (-560, 5), (-574, 10), (-590, 5)], GOLD, 1.0)
            shade_lamp(pen, 0, -566, 178, 138, True)
        return plate("den_lamp", -100, -720, 200, 730, 1.8, draw, DEN_L, lw=1.8)

    def _table(self):
        def draw(pen):
            turned(pen, 0, [(-268, 12), (-250, 20), (-230, 9), (-180, 14), (-120, 11), (-70, 22), (-52, 14)], shade_c(WOOD, 1.7), 0.6)
            for k in (-1, 1):
                pen.part(smooth_path([(0, -70), (k * 34, -50), (k * 60, -10), (k * 66, 0), (k * 50, 0), (k * 26, -26), (0, -44)], k=0.7), shade_c(WOOD, 1.6), (k * 30, -40, 1, 0.5, 60, 26), 0.6)
            pen.part(rr_path(-88, -300, 176, 20, 9), shade_c(WOOD, 1.9), (0, -290, 1, 0, 1e4, 13), 0.7)
            grain(pen, rr_path(-88, -300, 176, 20, 9), "wood", 0.6, 0.4, math.pi / 2)
            pen.part(rr_path(-74, -280, 148, 16, 2), shade_c(WOOD, 1.3), None, 0.2)
            pen.line_(poly_path([(-84, -299), (84, -299)], False), (1.0, 0.72, 0.38), 2.0, 0.7)
        return plate("den_table", -100, -310, 200, 315, 1.7, draw, DEN_L, lw=2.0)

    def back(self, F):
        t = F.t
        rainy = float(self.opt("rain", 0.0))
        with F.layer(0.55) as (c, g):
            sets.city_window(c, g, 430, 230, 620, 1040, t, seed=3.0, rain=rainy)
        with F.layer(0.85) as (c, g):
            self._wall().paint(c)
            c.save(); rr_path(550, 304, 362, 872, 4)(c); c.clip()        # a cold reflection on the glass
            c.set_source(lg(560, 304, 900, 1176, (0, 0.6, 0.7, 1.0, 0.10), (0.4, 0.6, 0.7, 1, 0.0), (1, 1, 0.6, 0.3, 0.06))); c.paint(); c.restore()
            self._curtains().paint(c)
            if self.fire_on:
                sets.fireplace(c, g, -560, 1400, t)
        k = self.lamp(t)
        lx = self.chair_x - 210
        with F.layer(1.0) as (c, g):
            floor_plate(("den_floor", int(self.chair_x)), (0.62, 0.34, 0.18), dark=0.20, gloss=1.0,
                        rug=dict(x=580, z=560, w=1240, l=760, cols=((0.38, 0.045, 0.045), (0.27, 0.028, 0.034), (0.055, 0.05, 0.10), (0.86, 0.74, 0.54), (0.78, 0.50, 0.20))),
                        lights=[(lx, 1470, 620, (1.0, 0.72, 0.42), 1.15), (740, 1430, 380, (0.55, 0.60, 0.95), 0.28)]).paint(c)
            sets.soft_shadow(c, lx, 1403, 70, 10, 0.5)
            c.save(); c.translate(lx, 1400); self._lamp().paint(c); c.restore()
            if k > 0.01:
                fl = 0.97 + 0.03 * noise(t * 3.0, 4.0)
                fx.glow_dot(g, lx, 1400 - 640, 118, (1.0, 0.62, 0.28), 0.34 * k * fl)
                wash(c, lx, 1400 - 636, 330, (1.0, 0.58, 0.25), 0.26 * k * fl)
                fx.light_cone(c, g, lx, 836, 150, 640, 560, col=(1.0, 0.70, 0.38), a=0.10 * k, bloom=0.25)
            self._coat(c, t, 1130)
            if self.chair2:
                self._chair2(c)
            sets.soft_shadow(c, self.chair_x - 20, 1408, 250 * self.chair_s, 34, 0.8)
            self._paint_chair(c, "back", self.chair_x, self.chair_s)
            if "chair" not in self.occupied:
                self._paint_chair(c, "front", self.chair_x, self.chair_s)
            if self.opt("table", True):
                tx = self.chair_x + 262
                sets.soft_shadow(c, tx, 1404, 90, 12, 0.6)
                c.save(); c.translate(tx, 1400); self._table().paint(c); c.restore()
                if self.phone:
                    rk = sets.ring_at(self.rings, t, self.phone)
                    (sets.mobile_phone if self.phone == "mobile" else sets.rotary_phone)(c, g, tx + 30, 1097, t, rk, **({} if self.phone == "mobile" else {"s": 0.95}))
                    self._glass(c, g, tx - 44, 1101, 0.62)
                else:
                    self._glass(c, g, tx - 42, 1101, 0.66, "decanter")
                    self._glass(c, g, tx + 22, 1101, 0.66)

    def _glass(self, c, g, x, y, s, kind="tumbler"):
        pl = plate(("crystal", kind), -62, -222, 124, 230, 2.6, lambda pen: crystal(pen, 0, 0, 1.0, kind), None)
        c.save(); c.translate(x, y); c.scale(s, s); pl.paint(c)
        # the light through the whisky lies on the wood
        c.translate(14, 3); c.scale(1, 0.13); c.set_source(rg(0, 0, 80, (0, 1, 0.55, 0.15, 0.45), (1, 1, 0.4, 0.1, 0))); c.arc(0, 0, 80, 0, TAU); c.fill()
        c.restore()
        fx.glow_dot(g, x, y - 26 * s, 44 * s, (1.0, 0.50, 0.14), 0.10)

    def front(self, F):
        if not self.opt("desk_fg", True):
            return super().front(F)
        with F.layer(1.22) as (c, g):
            wide = W > H
            xs = ((self.chair_x - 640, self.chair_x - 480, self.chair_x + 1120) if wide else
                  (self.chair_x - 105, self.chair_x + 60, self.chair_x + 395))
            y = 1700.0
            self._desk().paint(c)
            for kind, x, s in (("decanter", xs[0], 1.18), ("tumbler", xs[1], 1.22)):       # mirrored in the polish
                pl = plate(("crystal", kind), -62, -222, 124, 230, 2.6, lambda pen: crystal(pen, 0, 0, 1.0, kind), None)
                c.save(); c.translate(x, y + 46); c.scale(s, -s * 0.9); c.push_group(); pl.paint(c); grp = c.pop_group()
                c.set_source(grp); c.mask(lg(0, 0, 0, -120, (0, 0, 0, 0, 0.42), (1, 0, 0, 0, 0))); c.restore()
                self._glass(c, g, x, y + 44, s, kind)
            om.ashtray(c, g, xs[2], y + 44, F.t, 1.25)

    def _desk(self):
        def draw(pen):
            top = rr_path(-1400, 1700, 4300, 620, 0)
            pen.part(top, (0.23, 0.105, 0.055), None, 0.0, outline=False)
            grain(pen, top, "wood", 0.85, 1.1, math.pi / 2)
            pen.part(rr_path(-1400, 1694, 4300, 15, 6), (0.42, 0.22, 0.12), (0, 1702, 1, 0, 1e6, 10), 0.8, outline=False)
            c = pen.c
            c.rectangle(-1400, 1709, 4300, 611); c.set_source(lg(0, 1709, 0, 2050, (0, 0.02, 0.0, 0.0, 0.10), (0.35, 0.02, 0, 0, 0.55), (1, 0.01, 0, 0, 0.93))); c.fill()
            lx = self.chair_x - 210
            for (dx, w, a) in ((0, 60, 0.50), (0, 190, 0.26)):       # the lamp lies in the varnish as a long soft streak
                c.save(); c.translate(lx + dx, 1712); c.scale(w / 100.0, 2.6); c.set_operator(cairo.OPERATOR_ADD)
                c.set_source(rg(0, 0, 100, (0, 1.0, 0.62, 0.28, a), (1, 1.0, 0.5, 0.2, 0))); c.rectangle(-100, 0, 200, 100); c.fill(); c.restore()
        return plate(("den_desk", int(self.chair_x)), -1400, 1690, 4300, 460, 0.62, draw, None)

    def light(self, F):
        t = F.t
        k = self.lamp(t)
        super().light(F)
        if self.fire_on:
            fl = 0.85 + 0.15 * noise(t * 5, 2.0)
            with F.layer(1.0) as (c, g):
                wash(c, -260, 1330, 900, (1.0, 0.34, 0.08), 0.10 * fl)


# ------------------------------------------------------------------ the family living room
HOME_L = {"day": dict(dir=(0.72, -0.62), rim=(1.0, 0.95, 0.84), key=(1.0, 0.97, 0.90), key_a=0.86, amb=(0.44, 0.45, 0.50)),
          "golden": dict(dir=(0.78, -0.56), rim=(1.0, 0.78, 0.48), key=(1.0, 0.80, 0.52), key_a=0.92, amb=(0.42, 0.36, 0.38)),
          "dusk": dict(dir=(-0.66, -0.72), rim=(1.0, 0.72, 0.42), key=(1.0, 0.78, 0.52), key_a=0.80, amb=(0.34, 0.31, 0.42)),
          "night": dict(dir=(-0.66, -0.72), rim=(1.0, 0.68, 0.38), key=(1.0, 0.74, 0.46), key_a=0.72, amb=(0.24, 0.25, 0.38))}
ROOM = {"day": ((0.62, 0.66, 0.60), 1.00), "golden": ((0.66, 0.60, 0.50), 1.00), "dusk": ((0.50, 0.50, 0.52), 0.80), "night": ((0.42, 0.46, 0.54), 0.56)}


class Home(places.Home):
    """the painted living room: wallpaper, panelling, a deep window with sheer light, a sagging leather-free family
    sofa with loose cushions, framed family pictures, a lamp, a plant, a rug. Options as before + "clear": 0..1 (how
    much of the family's life is gone from the room: pictures, cushions, plant), "bare": true = 1"""

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.lux = HOME_L[self.mode]
        self.bare = bool(self.opt("bare", False))
        self.lamp_on = (self.mode in ("dusk", "night") or bool(self.opt("lamp", False))) and self.opt("lamp", True) is not False

    def _wall(self):
        m = self.mode
        col, lv = ROOM[m]
        bare = self.bare

        def draw(pen):
            x0, x1 = -900, 2500
            wall = rr_path(x0, -500, x1 - x0, 1700, 0)
            pen.part(wall, col, None, 0.0, outline=False)
            c = pen.c
            for i in range(-12, 34):                              # damask wallpaper: stripes + a small motif
                x = i * 76
                c.rectangle(x, -500, 36, 1700); c.set_source_rgba(1, 1, 1, 0.055); c.fill()
                for j in range(-6, 16):
                    y = j * 104 + (i % 2) * 52
                    pa = smooth_path([(x + 18, y - 26), (x + 29, y - 6), (x + 22, y + 8), (x + 18, y + 24), (x + 14, y + 8), (x + 7, y - 6)], k=0.9)
                    c.new_path(); pa(c); c.set_source_rgba(0.98, 0.93, 0.80, 0.14); c.fill()
                    c.arc(x + 18, y - 34, 4, 0, TAU); c.set_source_rgba(0.98, 0.93, 0.80, 0.16); c.fill()
            grain(pen, wall, "mottle", 0.30, 1.3)
            pan = (0.80, 0.77, 0.70)
            pen.part(rr_path(x0, 1130, x1 - x0, 280, 0), pan, None, 0.0, outline=False)
            for i in range(-5, 14):
                bevel(pen, i * 190 + 24, 1178, 150, 170, pan, 10)
            grain(pen, rr_path(x0, 1130, x1 - x0, 280, 0), "mottle", 0.22, 0.8)
            for y, h in ((1116, 26), (1362, 40)):
                pen.part(rr_path(x0, y, x1 - x0, h, 0), pan, (0, y + h / 2, 1, 0, 1e6, h * 0.6), 0.15, outline=False)
                pen.line_(poly_path([(x0, y + h), (x1, y + h)], False), (0, 0, 0), 3, 0.35)
            # window casing + sill
            for q in ((672, 440, 30, 720), (1258, 440, 30, 720)):
                pen.part(rr_path(*q, 2), (0.88, 0.85, 0.79), (q[0] + 15, 0, 0, 1, 1e6, 18), 0.15)
            pen.part(rr_path(650, 408, 660, 42, 3), (0.88, 0.85, 0.79), (980, 429, 1, 0, 1e6, 25), 0.15)
            pen.part(rr_path(640, 1140, 680, 30, 4), (0.90, 0.87, 0.81), (980, 1155, 1, 0, 1e6, 18), 0.15)
            # curtains
            cu = (0.58, 0.24, 0.19)
            velvet(pen, 566, 690, 384, 1372, cu, 5, seed=0.6)
            velvet(pen, 1270, 1394, 384, 1372, cu, 5, seed=2.0)
            pen.part(rr_path(540, 368, 880, 16, 8), (0.55, 0.36, 0.17), (980, 376, 1, 0, 1e6, 10), 0.6)
            for x in (538, 1422):
                pen.part(ell_path(x, 376, 17, 17), (0.60, 0.40, 0.18), (x, 376, 1, 0, 18, 18), 0.7)
            # the family on the wall (or the pale squares they left)
            frames = ((150, 560, 150, 186), (322, 520, 190, 140), (330, 690, 120, 150), (150, 776, 150, 112), (474, 690, 72, 96))
            for i, (px, py, pw, ph) in enumerate(frames):
                if bare:
                    c.rectangle(px - 10, py - 10, pw + 20, ph + 20); c.set_source_rgba(1, 0.97, 0.88, 0.16); c.fill()
                    pen.part(ell_path(px + pw / 2, py - 4, 3, 3), (0.3, 0.3, 0.3), None, 0, lw=1)
                    continue
                c.save(); c.translate(7, 11); rr_path(px - 14, py - 14, pw + 28, ph + 28, 3)(c); c.set_source_rgba(0, 0, 0, 0.30); c.fill(); c.restore()
                fc = ((0.36, 0.20, 0.10), (0.62, 0.44, 0.20), (0.16, 0.11, 0.09))[i % 3]
                bevel(pen, px - 14, py - 14, pw + 28, ph + 28, fc, 11)
                pen.part(rr_path(px, py, pw, ph, 0), lg(0, py, 0, py + ph, (0, 0.86, 0.80, 0.66), (0.62, 0.72, 0.62, 0.46), (1, 0.46, 0.46, 0.30)), None, 0.0, lw=1.5)
                pen.save(); pen.clip(rr_path(px, py, pw, ph, 0))
                n = (2, 4, 1, 3, 1)[i]
                for q in range(n):                                # portraits: hair, face, clothes
                    u = (q + 0.5) / n
                    r = min(pw * 0.36 / n + 6, ph * 0.17) * (0.72 if (q == n - 1 and n > 1) else 1.0)
                    ox, oy = px + pw * u, py + ph * (0.46 if r > 14 else 0.56)
                    pen.part(smooth_path([(ox - r * 1.6, py + ph + 9), (ox - r * 1.3, oy + r * 1.4), (ox, oy + r * 1.0), (ox + r * 1.3, oy + r * 1.4), (ox + r * 1.6, py + ph + 9)]),
                             ((0.50, 0.16, 0.15), (0.22, 0.32, 0.46), (0.76, 0.56, 0.24), (0.26, 0.40, 0.30))[(i + q) % 4], (ox, oy + r * 2.4, 1, 0, r * 1.7, r * 2), 0.0, lw=1.2)
                    pen.part(ell_path(ox, oy - r * 0.16, r * 1.12, r * 1.14), (0.25, 0.15, 0.09) if (i + q) % 3 else (0.42, 0.25, 0.12), (ox, oy, 1, 0, r * 1.2, r * 1.2), 0.2, lw=1.2)
                    pen.part(ell_path(ox, oy + r * 0.16, r * 0.88, r * 0.88), at.SKIN, (ox, oy, 1, 0, r, r), 0.05, lw=0.8)
                    for e in (-0.32, 0.32):
                        c.arc(ox + e * r, oy + r * 0.10, max(1.0, r * 0.09), 0, TAU); c.set_source_rgb(0.1, 0.07, 0.06); c.fill()
                    c.arc(ox, oy + r * 0.30, r * 0.34, 0.25 * math.pi, 0.75 * math.pi); c.set_source_rgb(0.35, 0.12, 0.10); c.set_line_width(max(1, r * 0.08)); c.stroke()
                pen.restore()
                c.save(); rr_path(px, py, pw, ph, 0)(c); c.clip()        # glass
                c.move_to(px, py); c.line_to(px + pw * 0.45, py); c.line_to(px + pw * 0.10, py + ph); c.line_to(px, py + ph); c.close_path(); c.set_source_rgba(1, 1, 1, 0.10); c.fill(); c.restore()
            # right of the window: a bookcase
            pen.part(rr_path(1470, 560, 420, 840, 3), (0.20, 0.115, 0.07), None, 0.0)
            for r, sy in enumerate((740, 930, 1120, 1320)):
                pen.part(rr_path(1484, sy - 164, 392, 164, 0), (0.085, 0.05, 0.035), None, 0, outline=False)
                if not bare or r % 2:
                    books(pen, 1492, sy, 230 + 60 * (r % 2), 150, 31 + r, [(0.58, 0.22, 0.16), (0.24, 0.36, 0.48), (0.74, 0.60, 0.34), (0.30, 0.40, 0.28), (0.48, 0.32, 0.42)])
                moulding(pen, 1476, 1884, sy, 18, (0.36, 0.21, 0.12), 0.2)

        def post(a, x, y, k):
            h, w = a.shape[:2]
            st = 8
            ys, xs = np.mgrid[0:h:st, 0:w:st].astype(np.float32)
            X, Y = xs / k + x, ys / k + y
            if m in ("day", "golden"):
                d = np.hypot((X - 980) * 0.8, Y - 860) / 760.0
                L = 0.56 + 0.62 * np.exp(-d * d * 1.2)
                # the sun lays the window on the wall
                sk = X + (Y - 800) * 0.55
                sun = ((sk > 60) & (sk < 520) & (Y > 480) & (Y < 1130) & (np.abs(np.mod(sk - 60, 236) - 230) > 9) & (np.abs(Y - 800) > 7)).astype(np.float32)
                sun = fx.blur(sun, 1, 2)
                L = L + sun * (0.42 if m == "golden" else 0.30)
                tint = np.array((0.66, 0.90, 1.14) if m == "golden" else (0.98, 1.0, 1.02), np.float32)
            else:
                d = np.hypot(X - 110, (Y - 790)) / (560.0 if m == "dusk" else 500.0)
                L = (0.50 if m == "dusk" else 0.36) + (1.05 if self.lamp_on else 0.0) * np.exp(-d * d * 1.5)
                tint = None
            L = np.kron(L, np.ones((st, st), np.float32))[:h, :w] * lv
            f = a[:, :, :3].astype(np.float32)
            if tint is None:                                      # lamp-warm where lit, blue where not
                u = np.clip((L / lv - 0.45) / 0.8, 0, 1)
                for ch, (cool, warm) in enumerate(((1.30, 0.62), (0.98, 0.92), (0.78, 1.18))):
                    f[:, :, ch] *= L * (cool + (warm - cool) * u)
            else:
                f *= L[:, :, None] * tint
            a[:, :, :3] = np.clip(f, 0, 255).astype(np.uint8)
        key = ("home_wall", m, bare, self.lamp_on)
        pl = at._PLATES.get(key)
        if pl is None:
            pl = plate(key, -900, -500, 3400, 1906, 0.92, draw, HOME_L[m], post)
            c = cairo.Context(pl.surf); c.scale(pl.k, pl.k); c.translate(-pl.x, -pl.y)
            c.set_operator(cairo.OPERATOR_CLEAR); c.rectangle(702, 450, 556, 690); c.fill()
            c.set_operator(cairo.OPERATOR_OVER)
            fr = {"day": 0.86, "golden": 0.74, "dusk": 0.36, "night": 0.20}[m]
            for q in ((974, 450, 12, 690), (702, 676, 556, 10), (702, 908, 556, 10)):
                c.rectangle(*q); c.set_source_rgb(fr, fr * 0.95, fr * 0.88); c.fill()
                c.rectangle(q[0], q[1], q[2] if q[2] > 20 else 3, q[3] if q[3] > 20 else 3); c.set_source_rgba(0, 0, 0, 0.35); c.fill()
            pl.surf.flush()
        return pl

    def _sofa(self):
        sc = tuple(self.opt("sofa_col") or (0.27, 0.40, 0.42))
        bare = self.bare

        def draw(pen):
            dk = shade_c(sc, 0.72)
            for lx in (244, 772):
                pen.part(poly_path([(lx, 1362), (lx + 24, 1362), (lx + 18, 1400), (lx + 6, 1400)]), (0.24, 0.13, 0.07), (lx + 12, 1380, 0, 1, 1e4, 13), 0.4)
            bk = smooth_path([(196, 1330), (190, 1120), (206, 1020), (300, 988), (520, 980), (740, 988), (818, 1016), (828, 1120), (820, 1330)], k=0.55)
            pen.part(bk, dk, (510, 1140, 1, 0, 480, 190), 0.05)
            for i in range(3):                                    # back cushions
                x = 228 + i * 190
                p = smooth_path([(x + 6, 1220), (x, 1060), (x + 18, 1014), (x + 92, 1002), (x + 168, 1014), (x + 184, 1060), (x + 180, 1220)], k=0.62)
                pen.part(p, sc, (x + 92, 1110, 1, 0, 118, 128), 0.06)
                pen.line_(smooth_path([(x + 30, 1030), (x + 80, 1060), (x + 70, 1110)], False), (0, 0, 0), 2.4, 0.18)
                pen.line_(smooth_path([(x + 160, 1034), (x + 120, 1070), (x + 128, 1130)], False), (0, 0, 0), 2.4, 0.15)
            pen.part(rr_path(212, 1286, 600, 84, 14), dk, (510, 1320, 1, 0, 1200, 62), 0.05)
            for i in range(2):                                    # seat cushions
                x = 232 + i * 282
                p = smooth_path([(x, 1290), (x - 4, 1240), (x + 24, 1212), (x + 140, 1206), (x + 258, 1212), (x + 284, 1240), (x + 280, 1290), (x + 140, 1298)], k=0.6)
                pen.part(p, shade_c(sc, 1.08), (x + 140, 1262, 1, 0, 210, 58), 0.06)
                pen.line_(smooth_path([(x + 6, 1280), (x + 140, 1288), (x + 274, 1280)], False), shade_c(sc, 1.6), 1.8, 0.4)
            if not bare:                                          # a patchwork throw + loose cushions
                p = smooth_path([(700, 990), (806, 1000), (822, 1130), (802, 1246), (716, 1240), (706, 1120)], k=0.5)
                pen.part(p, (0.76, 0.56, 0.30), (760, 1110, 0, 1, 260, 76), 0.03)
                pen.save(); pen.clip(p)
                for i in range(7):
                    pen.line_(poly_path([(690, 1000 + i * 38), (830, 1010 + i * 38)], False), (0.66, 0.22, 0.16) if i % 2 else (0.95, 0.88, 0.72), 9, 0.85)
                pen.restore()
                p = smooth_path([(262, 1206), (250, 1120), (290, 1098), (356, 1112), (366, 1190), (330, 1214)], k=0.7)
                pen.part(p, (0.80, 0.44, 0.22), (308, 1156, 1, 0, 76, 70), 0.05)
                pen.part(ell_path(308, 1156, 7, 6), (0.5, 0.22, 0.1), None, 0.0, lw=1.5)
            arm = smooth_path([(772, 1368), (770, 1200), (764, 1168), (786, 1140), (826, 1138), (850, 1164), (846, 1200), (846, 1368)], k=0.6)
            pen.part(arm, sc, (808, 1250, 0, 1, 260, 50), 0.07)
            pen.part(ell_path(806, 1172, 38, 34), shade_c(sc, 1.05), (806, 1172, 1, 0, 42, 38), 0.08, lw=1.6)
            for i in range(9):
                pen.line_(poly_path([(806, 1172), (806 + 34 * math.cos(i * TAU / 9), 1172 + 30 * math.sin(i * TAU / 9))], False), (0, 0, 0), 1.6, 0.14)
            grain(pen, rr_path(180, 970, 690, 410, 0), "mottle", 0.0, 0.3)
        return plate(("home_sofa", self.mode, sc, bare), 170, 960, 700, 450, 1.7, draw, self._fl(), lw=2.4)

    def _fl(self):
        """furniture light: the room's key, brought down to the room's level"""
        l = dict(HOME_L[self.mode])
        lv = {"day": 0.96, "golden": 0.96, "dusk": 0.86, "night": 0.66}[self.mode]
        l["amb"] = tuple(v * lv for v in l["amb"]); l["key_a"] = l["key_a"] * lv
        return l

    def _lampstand(self):
        on = self.lamp_on

        def draw(pen):
            turned(pen, 0, [(0, 44), (-9, 42), (-15, 18), (-28, 9), (-270, 6), (-284, 11), (-298, 6), (-520, 5)], (0.42, 0.27, 0.14), 0.6)
            shade_lamp(pen, 0, -506, 172, 130, on, (1.0, 0.76, 0.44))
        return plate(("home_lamp", on, self.mode), -100, -650, 200, 660, 1.7, draw, self._fl(), lw=1.8)

    def _plant(self):
        def draw(pen):
            g0 = (0.20, 0.38, 0.20)
            for i in range(15):
                a = -math.pi / 2 + (i - 7) * 0.19
                ln = 190 + 90 * rand(i, 3)
                ex, ey = math.cos(a) * ln, -150 + math.sin(a) * ln * 0.95 + abs(i - 7) * 9
                mx, my = math.cos(a) * ln * 0.45, -150 + math.sin(a) * ln * 0.62
                dx, dy = ex - mx, ey - my
                L = math.hypot(dx, dy)
                px, py = -dy / L * 21, dx / L * 21
                p = smooth_path([(0, -146), (mx + px * 0.6, my + py * 0.6), (mx + dx * 0.5 + px, my + dy * 0.5 + py), (ex, ey), (mx + dx * 0.5 - px, my + dy * 0.5 - py), (mx - px * 0.6, my - py * 0.6)], k=0.7)
                pen.part(p, shade_c(g0, 0.8 + 0.6 * rand(i, 5)), (mx + dx * 0.4, my + dy * 0.4, dx, dy, L * 1.6, 24), 0.35)
                pen.line_(smooth_path([(0, -146), (mx, my), (ex, ey)], False), (0.55, 0.70, 0.40), 1.6, 0.5)
            pen.part(smooth_path([(-62, -156), (62, -156), (54, -40), (40, 0), (-40, 0), (-54, -40)], k=0.45), (0.70, 0.36, 0.22), (0, -80, 0, 1, 400, 66), 0.15)
            pen.part(rr_path(-68, -168, 136, 26, 8), (0.76, 0.41, 0.26), (0, -155, 0, 1, 40, 74), 0.15)
        return plate(("home_plant", self.mode), -330, -480, 660, 490, 1.0, draw, self._fl(), lw=1.8)

    def back(self, F):
        t, m = F.t, self.mode
        dark = m in ("dusk", "night")
        with F.layer(0.6) as (c, g):
            c.save(); c.rectangle(560, 330, 900, 900); c.clip()
            g.save(); g.rectangle(560, 330, 900, 900); g.clip()
            places.sky(c, g, t, m, 200, 1800, 250, 1180, seed=self.seed + 2, sun_x=1130, clouds=True)
            win = self.season == "winter"
            for i, hx in enumerate((560, 790, 1010, 1240, 1460)):       # the street
                y0 = 960 - 26 * (i % 2)
                hc = places.lit(((0.74, 0.52, 0.42), (0.62, 0.68, 0.70), (0.80, 0.70, 0.52))[i % 3], m)
                c.rectangle(hx, y0, 176, 320); c.set_source(lg(hx, 0, hx + 176, 0, (0, *shade_c(hc, 0.72)), (1, *shade_c(hc, 1.08)))); c.fill()
                c.move_to(hx - 16, y0 + 4); c.line_to(hx + 88, y0 - 92); c.line_to(hx + 192, y0 + 4); c.close_path()
                c.set_source_rgb(*((0.90, 0.93, 1.0) if win else places.lit((0.36, 0.22, 0.18), m))); c.fill()
                for wx in (hx + 26, hx + 106):
                    c.rectangle(wx - 4, y0 + 36, 50, 62); c.set_source_rgb(*places.lit((0.92, 0.90, 0.84), m)); c.fill()
                    c.rectangle(wx, y0 + 40, 42, 54)
                    c.set_source_rgb(*((1.0, 0.76, 0.40) if dark else places.lit((0.50, 0.66, 0.82), m))); c.fill()
                    c.rectangle(wx + 19, y0 + 40, 4, 54); c.set_source_rgb(*places.lit((0.92, 0.90, 0.84), m)); c.fill()
                    if dark:
                        fx.glow_dot(g, wx + 21, y0 + 66, 44, (1.0, 0.68, 0.32), 0.22)
            places.tree(c, 1130, 1200, 470, self.season, m, seed=4, t=t)
            if win:
                c.rectangle(500, 1140, 1100, 100); c.set_source_rgb(*places.lit((0.92, 0.95, 1.0), m)); c.fill()
                places.snowfall(c, t, 0.9, seed=9, n=90)
            elif self.season == "autumn":
                places.falling_leaves(c, t, 640, 1360, 480, 1200, n=30, seed=3, mode=m)
            c.restore(); g.restore()
        with F.layer(0.9) as (c, g):
            self._wall().paint(c)
            c.save(); c.rectangle(702, 450, 556, 690); c.clip()          # glass: a soft diagonal sheen
            c.move_to(702, 1140); c.line_to(900, 450); c.line_to(1010, 450); c.line_to(812, 1140); c.close_path(); c.set_source_rgba(1, 1, 1, 0.06); c.fill(); c.restore()
            if m in ("day", "golden"):
                g.rectangle(702, 450, 556, 560); g.set_source_rgba(1.0, 0.84, 0.60, 0.16 if m == "golden" else 0.10); g.fill()
            places.wall_clock(c, 1600, 440, t * 30 + 18 * 3600, r=44)
        fcol, dk = (0.66, 0.44, 0.27), {"day": 0.82, "golden": 0.76, "dusk": 0.40, "night": 0.22}[m]
        li = [(1040, 1480, 560, (1.0, 0.86, 0.62), 0.62)] if not dark else [(110, 1480, 620, (1.0, 0.72, 0.44), 1.0 if self.lamp_on else 0.0), (960, 1430, 420, (0.5, 0.6, 1.0), 0.16)]
        with F.layer(1.0) as (c, g):
            floor_plate(("home_floor", m, self.lamp_on), fcol, dark=dk, gloss=0.55, plank="plank", lights=li,
                        rug=dict(x=880, z=470, w=1060, l=600, cols=((0.70, 0.30, 0.20), (0.82, 0.72, 0.54), (0.16, 0.24, 0.32), (0.92, 0.86, 0.72), (0.86, 0.60, 0.26)))).paint(c)
            sets.soft_shadow(c, 110, 1404, 70, 10, 0.4)
            c.save(); c.translate(110, 1400); self._lampstand().paint(c); c.restore()
            if self.lamp_on and dark:
                fx.glow_dot(g, 110, 832, 120, (1.0, 0.66, 0.34), 0.30)
                wash(c, 110, 836, 330, (1.0, 0.60, 0.28), 0.24)
                fx.light_cone(c, g, 110, 896, 150, 640, 500, col=(1.0, 0.74, 0.44), a=0.10, bloom=0.25)
            if not self.bare:
                sets.soft_shadow(c, 1330, 1406, 90, 14, 0.45)
                c.save(); c.translate(1330, 1404); self._plant().paint(c); c.restore()
            sets.soft_shadow(c, 510, 1408, 380, 30, 0.75)
            self._sofa().paint(c)
            if self.opt("tv", True):
                self._tv(c, g, t)
            if self.opt("toys", True) and not self.bare:
                for i, (bx, by, col) in enumerate(((930, 1452, (0.82, 0.20, 0.16)), (966, 1456, (0.20, 0.42, 0.78)), (948, 1418, (0.95, 0.74, 0.18)))):
                    pl = plate(("block", i, m), -20, -36, 40, 40, 2.0, lambda pen: (pen.part(rr_path(-16, -32, 32, 32, 4), col, (0, -16, 1, 0, 34, 34), 0.3),
                                                                                       pen.line_(rr_path(-10, -26, 20, 20, 2), (1, 1, 1), 1.6, 0.5)), self._fl())
                    sets.soft_shadow(c, bx, by + 1, 24, 5, 0.4)
                    pl.paint(c, bx, by)
            if self.opt("christmas"):
                self._xmas(c, g, t, 1190, 1404)

    def _tv(self, c, g, t):
        X = self.TV_X
        c.rectangle(X - 170, 1250, 340, 150); c.set_source_rgb(0.30, 0.19, 0.12); c.fill()
        rr_path(X - 200, 980, 400, 236, 8)(c); c.set_source_rgb(0.03, 0.03, 0.04); c.fill()
        k = 0.7 + 0.3 * (0.5 + 0.5 * noise(t * 5, 3.0))
        bg = ((0.30, 0.50, 0.85), (0.85, 0.55, 0.30), (0.25, 0.60, 0.45), (0.70, 0.30, 0.45))[int(t / 1.6) % 4]
        rr_path(X - 188, 992, 376, 212, 4)(c); c.set_source(lg(0, 992, 0, 1204, (0, *shade_c(bg, k)), (1, *shade_c(bg, k * 0.4)))); c.fill()
        fx.glow_dot(g, X, 1100, 220, bg, 0.30 * k)

    def _xmas(self, c, g, t, x, floor):
        def draw(pen):
            pen.part(rr_path(-16, -90, 32, 90, 4), (0.30, 0.17, 0.09), (0, -40, 0, 1, 1e4, 18), 0.1)
            for k in range(7):                                    # boughs: rows of hanging branches, back to front
                w, y = 232 - k * 31, -58 - k * 82
                n = 15 - k
                for j in range(n):
                    u = (j + 0.5) / n * 2 - 1
                    ex, ey = u * w, y + 26 * (1 - u * u) + 10 * rand(j, k)
                    q = smooth_path([(u * w * 0.22, y - 118), (ex + 15, ey - 26), (ex + 3, ey + 6), (ex - 15, ey - 24)], k=0.6)
                    pen.part(q, shade_c((0.10, 0.31, 0.17), 0.75 + 0.6 * rand(j + 20 * k, 2)), (ex * 0.7, ey - 40, ex * 0.8 + 0.01, 90, 120, 30), 0.12, lw=1.5)
            for i in range(26):
                u = rand(i, 3)
                y = -76 - u * 500
                w = (232 - (-58 - y) / 82 * 31) * 0.86
                ox = (rand(i, 4) * 2 - 1) * w
                col = ((0.80, 0.12, 0.10), (0.92, 0.66, 0.22), (0.72, 0.76, 0.82))[i % 3]
                pen.part(ell_path(ox, y, 13, 13), col, (ox, y, 1, 0, 14, 14), 1.0, lw=1.4)
            st = [((34 if i % 2 == 0 else 14) * math.sin(i * math.pi / 5), -668 - (34 if i % 2 == 0 else 14) * math.cos(i * math.pi / 5)) for i in range(10)]
            pen.part(poly_path(st), (1.0, 0.80, 0.30), (0, -668, 1, 0, 40, 40), 0.9)
            for (gx, gw, gh, col, rb) in ((-190, 104, 84, (0.72, 0.12, 0.13), (0.95, 0.80, 0.42)), (-70, 82, 112, (0.16, 0.34, 0.30), (0.92, 0.88, 0.80)), (60, 122, 70, (0.88, 0.70, 0.32), (0.70, 0.12, 0.12))):
                pen.part(rr_path(gx, -gh, gw, gh, 3), col, (gx + gw / 2, -gh / 2, 1, 0, gw * 0.9, gh * 0.9), 0.35)
                pen.part(rr_path(gx + gw / 2 - 8, -gh, 16, gh, 0), rb, (gx + gw / 2, 0, 0, 1, 1e4, 12), 0.6, lw=1.0)
                for s in (-1, 1):
                    pen.part(smooth_path([(gx + gw / 2, -gh), (gx + gw / 2 + s * 34, -gh - 26), (gx + gw / 2 + s * 30, -gh - 2)], k=0.8), rb, (gx + gw / 2 + s * 18, -gh - 10, 1, 0, 22, 18), 0.6, lw=1.2)
        sets.soft_shadow(c, x, floor + 2, 240, 18, 0.55)
        plate(("xmas", self.mode), -270, -720, 540, 726, 1.3, draw, self._fl(), lw=2.0).paint(c, x, floor)
        for i in range(46):
            u = rand(i, 13)
            y = floor - 80 - u * 520
            w = (232 - (floor - 58 - y) / 82 * 31) * 0.86
            lx = x + (rand(i, 14) * 2 - 1) * max(8, w)
            tw = 0.55 + 0.45 * math.sin(t * (2 + 3 * rand(i, 5)) + i)
            col = ((1.0, 0.78, 0.36), (1.0, 0.32, 0.22), (0.45, 0.70, 1.0), (1.0, 0.86, 0.55))[i % 4]
            c.arc(lx, y, 4.6, 0, TAU); c.set_source_rgba(*mix_c(col, (1, 1, 1), 0.4 * tw), 0.5 + 0.5 * tw); c.fill()
            fx.glow_dot(g, lx, y, 24, col, 0.42 * tw)
        fx.glow_dot(g, x, floor - 668, 70, (1.0, 0.80, 0.40), 0.45)

    def front(self, F):
        """a low table near the lens, out of focus: the frame gets a foreground"""
        if self.opt("table_fg", True) is False:
            return
        m, bare = self.mode, self.bare

        def draw(pen):
            lv = {"day": 1.0, "golden": 0.95, "dusk": 0.62, "night": 0.42}[m]
            top = poly_path([(-1200, 1748), (2700, 1748), (2900, 1852), (-1400, 1852)])
            pen.part(top, shade_c((0.44, 0.25, 0.14), lv), None, 0, outline=False)
            grain(pen, top, "wood", 0.7, 0.8, math.pi / 2)
            pen.part(rr_path(-1400, 1850, 4300, 34, 4), shade_c((0.30, 0.16, 0.09), lv), None, 0, outline=False)
            c = pen.c
            c.rectangle(-1400, 1884, 4300, 500); c.set_source(lg(0, 1884, 0, 2100, (0, 0.05, 0.03, 0.03, 0.75), (1, 0.03, 0.02, 0.02, 0.97))); c.fill()
            # mug
            pen.part(smooth_path([(866, 1700), (916, 1690), (926, 1738), (880, 1758)], k=0.8), shade_c((0.80, 0.30, 0.22), lv), None, 0.2)
            pen.part(rr_path(770, 1668, 104, 122, 14), shade_c((0.80, 0.30, 0.22), lv), (822, 1730, 0, 1, 1e4, 56), 0.4)
            pen.part(ell_path(822, 1670, 52, 13), shade_c((0.20, 0.10, 0.06), lv), None, 0.3, lw=3)
            if not bare:                                          # crayons + a child's drawing
                pen.part(poly_path([(250, 1768), (470, 1762), (500, 1832), (236, 1840)]), shade_c((0.96, 0.94, 0.88), lv), None, 0)
                pen.line_(smooth_path([(300, 1822), (320, 1786), (340, 1822)], False), (0.85, 0.2, 0.2), 6, lv)
                pen.line_(ell_path(400, 1796, 20, 12), (0.95, 0.7, 0.1), 6, lv)
                for i, cc in enumerate(((0.85, 0.2, 0.2), (0.2, 0.5, 0.85), (0.3, 0.7, 0.3))):
                    a = (560 + i * 34, 1812 - i * 14)
                    pen.part(taper_path(a, (a[0] + 58, a[1] - 14 + i * 9), 13, 11), shade_c(cc, lv), (a[0], a[1], 58, -14, 200, 8), 0.3, lw=1.6)

        def post(a, x, y, k):
            a[:] = np.clip(fx.blur(a.astype(np.float32), 2, passes=2) + 0.5, 0, 255).astype(np.uint8)
        pl = plate(("home_fg", m, bare), -1400, 1640, 4300, 560, 0.6, draw, self._fl(), post)
        with F.layer(1.22) as (c, g):
            pl.paint(c)

    def light(self, F):
        t, m = F.t, self.mode
        with F.layer(1.0) as (c, g):
            if m in ("day", "golden"):                            # shafts of sun through the panes
                col = (1.0, 0.92, 0.74) if m == "day" else (1.0, 0.72, 0.42)
                c.save(); c.set_operator(cairo.OPERATOR_ADD)
                for i, (a0, a1) in enumerate(((712, 830), (846, 968), (992, 1110), (1126, 1250))):
                    k = 0.085 * (0.85 + 0.15 * noise(t * 0.5 + i, 3.0)) * (1.4 if m == "golden" else 0.9)
                    c.move_to(a0, 470); c.line_to(a1, 470); c.line_to(a1 - 620, 1560); c.line_to(a0 - 700, 1560); c.close_path()
                    c.set_source(lg(980, 470, 420, 1560, (0, *col, k), (0.7, *col, k * 0.55), (1, *col, 0))); c.fill()
                c.restore()
            elif self.lamp_on:
                wash(c, 110, 900, 1000, (1.0, 0.58, 0.28), 0.07)
            if self.opt("tv", True):
                fx.room_light(c, self.TV_X, 1100, 1000, (0.45, 0.60, 1.0), 0.05 if m in ("day", "golden") else 0.12)
            if self.opt("christmas"):
                wash(c, 1190, 1150, 640, (1.0, 0.62, 0.30), 0.10)
            fx.dust(c, t, 300, 500, 1200, 1380, n=34, a=0.40 if m in ("day", "golden") else 0.15, seed=21)


sets.SETS["den"] = Den
sets.SETS["home"] = Home


# ------------------------------------------------------------------ ground materials for every other place
GROUND = {"apartment": "plank", "bar": "plank", "school": "plank", "office": "carpet", "hospital": "tile", "station": "paver",
          "street": "paver", "rooftop": "paver", "park": "grass", "cemetery": "grass", "beach": "sand", "lot": "asphalt"}


def ground_tex(kind, x0=-1500.0, x1=3600.0, y0=1400.0, y1=2150.0, k=0.6, cx=560.0):
    """a see-through relief in perspective (planks, tiles, pavers, carpet, grass, sand, asphalt): black where the ground
    dips or a seam runs, white where it catches light, so the place keeps its own colours and its time of day"""
    pl = at._PLATES.get(("ground", kind))
    if pl is not None:
        return pl
    w, h = int((x1 - x0) * k), int((y1 - y0) * k)
    ys, xs = np.linspace(y0, y1, h, dtype=np.float32), np.linspace(x0, x1, w, dtype=np.float32)
    d = 520.0 / (ys - y0 + 520.0)
    X, Z = (xs[None, :] - cx) * d[:, None], ((1.0 - d) * 1500.0)[:, None] * np.ones((1, w), np.float32)
    wt, mt = wood_tex(), mottle_tex()
    n = wt.shape[0]

    def tex(t, u, v):
        return t[np.mod(v, n).astype(np.int32), np.mod(u, n).astype(np.int32)] - 0.5

    def cells(cw, cl, shift=0.5):
        r = np.floor(Z / cl)
        u = X + np.mod(r, 2) * cw * shift
        i = np.floor(u / cw)
        e = np.minimum(np.minimum(np.mod(u, cw), cw - np.mod(u, cw)), np.minimum(np.mod(Z, cl), cl - np.mod(Z, cl)))
        return e, np.mod(np.sin((i * 31 + r * 17) * 12.9898) * 43758.547, 1.0).astype(np.float32)
    blot = tex(mt, X * 0.9, Z * 1.3)
    if kind == "plank":
        pw, pl_ = 58.0, 330.0
        i = np.floor(X / pw)
        z = Z + np.mod(i * 97.0, pl_)
        pid = i * 31 + np.floor(z / pl_) * 7
        pr = np.mod(np.sin(pid * 12.9898) * 43758.547, 1.0).astype(np.float32)
        e = np.minimum(np.minimum(np.mod(X, pw), pw - np.mod(X, pw)), np.mod(z, pl_))
        v = (pr - 0.5) * 0.34 + tex(wt, X * 3 + pid * 53, Z * 1.6 + pid * 131) * 0.55 - 0.60 * np.clip(1 - e / 2.4, 0, 1)
    elif kind in ("tile", "paver"):
        e, pr = cells(150.0, 150.0, 0.0) if kind == "tile" else cells(190.0, 120.0)
        v = (pr - 0.5) * (0.10 if kind == "tile" else 0.22) + blot * 0.28 - 0.42 * np.clip(1 - e / 2.6, 0, 1)
        v += 0.16 * np.clip(1 - np.abs(e - 4.5) / 2.0, 0, 1)                     # the lit bevel by the joint
        if kind == "paver":
            v += tex(mt, X * 7, Z * 9) * 0.30
    elif kind == "grass":
        v = blot * 0.60 + tex(mt, X * 14, Z * 5) * 0.42
    elif kind == "sand":
        rip = np.sin(Z * 0.16 + blot * 9 + tex(mt, X * 0.35, Z * 0.5) * 14)
        v = blot * 0.34 + rip * 0.10 + tex(mt, X * 8, Z * 9) * 0.26
    else:                                                                        # carpet, asphalt
        v = blot * 0.40 + tex(mt, X * 9, Z * 11) * (0.42 if kind == "asphalt" else 0.28)
    # further away the fine relief melts together; at the wall and under our feet it sinks into the shade
    v = v * np.clip((ys - y0) / 90.0, 0.25, 1.0)[:, None]
    v = v - 0.34 * np.clip(1 - (ys - y0) / 40.0, 0, 1)[:, None] * (kind not in ("grass", "sand")) - 0.30 * np.clip((ys - y0 - 230) / 500.0, 0, 1)[:, None]
    a = np.clip(np.abs(v) * np.where(v < 0, 0.95, 0.42), 0, 0.8)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    b = np.ndarray((h, w, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    A = (a * 255).astype(np.uint8)
    b[:, :, 3] = A
    b[:, :, 2] = np.where(v > 0, A, 0)                                           # premultiplied warm white / black
    b[:, :, 1] = np.where(v > 0, A * 0.94, 0).astype(np.uint8)
    b[:, :, 0] = np.where(v > 0, A * 0.82, 0).astype(np.uint8)
    s.mark_dirty()
    pl = at._PLATES[("ground", kind)] = at.Plate(s, x0, y0, k)
    return pl


def _grounded(cls, kind):
    """the same place with a real ground under it"""
    class Grounded(cls):
        def back(self, F):
            super().back(F)
            with F.layer(1.0) as (c, g):
                ground_tex(kind).paint(c)
    Grounded.__name__, Grounded.__qualname__, Grounded.__doc__ = cls.__name__, cls.__qualname__, cls.__doc__
    return Grounded


for _n, _k in GROUND.items():
    if _n in sets.SETS:
        sets.SETS[_n] = _grounded(sets.SETS[_n], _k)
