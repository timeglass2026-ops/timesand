"""anim.smoke: the story comes out of Grandpa's cigar smoke (owner 2026-12-15: "a cigi füstből menjen az a kép a
storyba, az vagány lenne").

smoke   - the smoke from the cigar tip curls up, swells and fills the frame while the camera drifts into it; the
          story's picture forms inside the smoke (from its heart outwards, through ragged smoky edges), then the
          smoke thins away and leaves the story.
unsmoke - the way back: the story dissolves into smoke, the smoke is drawn back into the cigar, the den returns
          (the same field run backwards), the ember glows as the smoke gets home.

The smoke is a density field on a quarter-resolution grid: domain-warped value noise flowing upwards, shaped into a
plume that grows from the tip. cairo upscales it (bilinear), so a frame costs well under 0.1 s.
"""
import math

import cairo
import numpy as np

from .core import W, H, clamp, smoothstep, ease

Q = 4                       # the field is computed on a W/Q x H/Q grid
_GRID = {}


def _hash(ix, iy, s):
    h = (ix.astype(np.uint32) * np.uint32(374761393) + iy.astype(np.uint32) * np.uint32(668265263)
         + np.uint32(int(s) * 2654435761 % 4294967296))
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    h = h ^ (h >> np.uint32(16))
    return (h & np.uint32(0xFFFF)).astype(np.float32) * np.float32(1.0 / 65535.0)


def vnoise(x, y, s):
    """smooth value noise 0..1 (vectorised)"""
    xf, yf = np.floor(x), np.floor(y)
    fx, fy = (x - xf).astype(np.float32), (y - yf).astype(np.float32)
    ix, iy = xf.astype(np.int64) + 8192, yf.astype(np.int64) + 8192
    a, b = _hash(ix, iy, s), _hash(ix + 1, iy, s)
    c, d = _hash(ix, iy + 1, s), _hash(ix + 1, iy + 1, s)
    u, v = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm(x, y, s, octaves=4):
    tot, amp, norm = 0.0, 0.5, 0.0
    for o in range(octaves):
        tot = tot + amp * vnoise(x, y, s + o * 101)
        norm += amp
        x, y = x * 2.03 + 17.1, y * 2.03 - 9.7
        amp *= 0.5
    return tot / norm


def _ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _grid():
    key = (W, H)
    if key not in _GRID:
        xs = (np.arange(W // Q, dtype=np.float32) + 0.5) * Q
        ys = (np.arange(H // Q, dtype=np.float32) + 0.5) * Q
        _GRID[key] = np.meshgrid(xs, ys)
    return _GRID[key]


def field(k, src, seed=0):
    """at progress k (0..1) of the smoke coming out: density of the plume D (0..1), of the first ribbon from
    the tip `rib` (0..1), the story's reveal mask M (0..1) and the noise n (for shading), on the quarter grid.
    src = the cigar tip on screen."""
    X, Y = _grid()
    S = float(max(W, H))
    sx, sy = float(src[0]), float(src[1])
    tt = k * 1.8
    nx, ny = X / S * 3.2, Y / S * 3.2
    wx = fbm(nx + 3.1, ny + tt * 0.9, seed + 11, 3) - 0.5
    wy = fbm(nx - 5.3, ny + tt * 0.9, seed + 23, 3) - 0.5
    n = fbm(nx + 1.6 * wx, ny + 1.6 * wy + tt * 1.1, seed, 4)
    n = np.clip((n - 0.5) * 1.9 + 0.5, 0.0, 1.0)
    # the body of the smoke: grows out of the tip (slowly at first: a rising curl, then it billows), rises and
    # drifts towards the middle of the frame
    x = clamp(k / 0.62)
    g = clamp(x ** 2.4 * (3.0 - 2.0 * x))
    R = S * (0.035 + 1.2 * g)
    cx = sx + (W * 0.5 - sx) * 0.7 * g
    cy = sy - S * 0.26 * g
    d = np.sqrt((X - cx) ** 2 + ((Y - cy) / 1.3) ** 2) / R
    body = 1.0 - _ss(0.42, 1.0, d + (n - 0.5) * 0.85)
    # a curling ribbon straight up from the tip, before the plume swallows it
    up = np.clip(sy - Y, 0.0, None)
    reach = S * (0.08 + 1.4 * k)
    sway = up * 0.16 * np.sin(up / S * 9.0 - tt * 2.6 + seed) + up * 0.05 * (n - 0.5) * 4.0
    wd = 5.0 + up * 0.14
    rib = np.exp(-((X - sx - sway) / wd) ** 2) * (Y < sy + 6) * np.exp(-up / (S * 0.45)) * (up < reach)
    rib = np.clip(rib * (0.6 + 0.6 * n), 0.0, 1.0)
    D = np.clip(body * (0.42 + 0.95 * n), 0.0, 1.0)
    # the story forms inside the smoke: a ragged window that opens from the smoke's heart outwards
    rv = ease("sine_inout", clamp((k - 0.36) / 0.56))
    dd = np.sqrt((X - cx) ** 2 + ((Y - cy) / 1.2) ** 2) / S
    M = _ss(-0.1, 0.1, rv * 1.45 - dd - (n - 0.5) * 0.55) * smoothstep(0.0, 0.12, rv)
    if k > 0.86:
        M = np.maximum(M, smoothstep(0.86, 1.0, k))
    return D, rib, M, n


def _surf_a8(a):
    h, w = a.shape
    s = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
    st = s.get_stride()
    buf = np.ndarray((h, st), np.uint8, s.get_data())
    buf[:, :w] = np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8)
    s.mark_dirty()
    return s


def _surf_argb(rgb, a):
    """premultiplied BGRA surface from rgb (h, w, 3) 0..1 and alpha (h, w) 0..1"""
    h, w = a.shape
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    st = s.get_stride()
    buf = np.ndarray((h, st // 4, 4), np.uint8, s.get_data())
    pa = np.clip(a, 0.0, 1.0)
    buf[:, :w, 0] = np.clip(rgb[..., 2] * pa * 255.0 + 0.5, 0, 255).astype(np.uint8)
    buf[:, :w, 1] = np.clip(rgb[..., 1] * pa * 255.0 + 0.5, 0, 255).astype(np.uint8)
    buf[:, :w, 2] = np.clip(rgb[..., 0] * pa * 255.0 + 0.5, 0, 255).astype(np.uint8)
    buf[:, :w, 3] = np.clip(pa * 255.0 + 0.5, 0, 255).astype(np.uint8)
    s.mark_dirty()
    return s


def _scaled(surf, z, cx, cy, filt=cairo.FILTER_GOOD):
    """a pattern of `surf` zoomed by z around (cx, cy)"""
    p = cairo.SurfacePattern(surf)
    p.set_matrix(cairo.Matrix(xx=1.0 / z, yy=1.0 / z, x0=cx - cx / z, y0=cy - cy / z))
    p.set_filter(filt)
    p.set_extend(cairo.EXTEND_PAD)
    return p


def _up(surf):
    p = cairo.SurfacePattern(surf)
    p.set_matrix(cairo.Matrix(xx=1.0 / Q, yy=1.0 / Q))
    p.set_filter(cairo.FILTER_BILINEAR)
    p.set_extend(cairo.EXTEND_PAD)
    return p


def _mean_rgb(surf):
    surf.flush()
    a = np.ndarray((surf.get_height(), surf.get_stride() // 4, 4), np.uint8, surf.get_data())[::16, ::16, :3]
    m = a.reshape(-1, 3).mean(axis=0) / 255.0
    return float(m[2]), float(m[1]), float(m[0])


def composite(out, A, B, kind, u, spec):
    """smoke: A = the den (keeps playing), B = the story; unsmoke: A = the story, B = the den"""
    src = spec.get("src") or [W * 0.42, H * 0.55]
    seed = int(spec.get("seed", 0))
    if kind == "smoke":
        base, inner, k = A, B, u
    else:
        base, inner, k = B, A, 1.0 - u
    D, rib, M, n = field(k, src, seed)
    X, Y = _grid()
    S = float(max(W, H))
    c = cairo.Context(out)
    c.set_operator(cairo.OPERATOR_SOURCE)
    # the den: the camera drifts into the smoke (zoom about the cigar)
    z = 1.0 + 0.16 * ease("sine_in", clamp(k / 0.7))
    c.set_source(_scaled(base, z, src[0], src[1]))
    c.paint()
    # the story forms inside the smoke and settles (1.08 -> 1)
    zb = 1.0 + 0.08 * (1.0 - ease("sine_out", clamp((k - 0.3) / 0.7)))
    c.set_operator(cairo.OPERATOR_OVER)
    c.set_source(_scaled(inner, zb, W * 0.5, H * 0.5))
    c.mask(_up(_surf_a8(M)))
    # the smoke itself: lit grey with the room's colour in it, warm by the ember, a little lighter up high
    room = _mean_rgb(base)
    tint = np.array(room) / max(1e-3, max(room))
    col0 = np.array([0.80, 0.79, 0.78]) * (0.78 + 0.22 * tint)
    shade = (0.70 + 0.40 * n)[..., None]
    rgb = col0[None, None, :] * shade + (0.06 * (1.0 - Y / H))[..., None]
    warm = np.exp(-((X - src[0]) ** 2 + (Y - src[1]) ** 2) / (2 * (S * 0.10) ** 2)) * (1.0 - smoothstep(0.0, 0.5, k))
    rgb = rgb + warm[..., None] * np.array([0.30, 0.12, -0.04])[None, None, :]
    # every part of the smoke fades in from nothing and out to nothing: no pop at either end of the transition
    vis = smoothstep(0.02, 0.2, k) * (1.0 - smoothstep(0.62, 1.0, k))
    alpha = np.clip(D * 1.15, 0.0, 1.0) * (1.0 - 0.6 * M) * max(vis, 0.0)
    rv_ = smoothstep(0.0, 0.07, k) * (1.0 - smoothstep(0.3, 0.5, k))      # the first curl from the tip
    if rv_ > 0:
        alpha = np.maximum(alpha, rib * 0.7 * rv_)
    c.set_source(_up(_surf_argb(np.clip(rgb, 0, 1), alpha)))
    c.paint()
    # the ember flares as the smoke starts (and as it gets back home), from nothing and back to nothing
    e = smoothstep(0.0, 0.08, k) * (1.0 - smoothstep(0.14, 0.42, k))
    if e > 0.01:
        c.save()
        c.set_operator(cairo.OPERATOR_ADD)
        r = S * 0.05
        rg = cairo.RadialGradient(src[0], src[1], 0, src[0], src[1], r)
        rg.add_color_stop_rgba(0, 1.0, 0.62, 0.25, 0.55 * e)
        rg.add_color_stop_rgba(0.25, 1.0, 0.45, 0.15, 0.25 * e)
        rg.add_color_stop_rgba(1, 1.0, 0.40, 0.10, 0.0)
        c.set_source(rg)
        c.arc(src[0], src[1], r, 0, 2 * math.pi)
        c.fill()
        c.restore()
