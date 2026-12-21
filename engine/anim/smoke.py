"""anim.smoke: the story comes out of Grandpa's cigar smoke (owner 2026-12-15: "a cigi füstből menjen az a kép a
storyba, az vagány lenne"; 2026-12-21: he blows it up, looks up, the story is in the cloud, cut).

THE DEFAULT (owner 2026-12-21: "Úgy legyen az átmenet ahogy kifújja a füstöt, fel néz és ott jelenik meg a
füstfelhőben a történet és onnan van vágás a történetre"), "style": "exhale":
smoke   - a quick pull on the cigar, he tips his head back, looks up and blows the smoke UP past his face; it
          billows into a cloud over his head, the story appears inside the cloud (from its heart outwards, smoke
          round its ragged edge), the camera rises with the smoke and DIVES into the cloud (owner 2026-12-21
          19:03): the smoke fills the whole frame, then thins away round the story - no cut, the last frame is
          the story shot. His eyes on the cloud, the story's line starts over it (VOICE_IN).
unsmoke - the way back mirrors it: a cut to Grandpa still looking up at the cloud, the story fades in the smoke,
          the cloud thins away upwards, his eyes come down to the kid and he goes on (VOICE_BACK).
The moves are the actor's (anim.acts.BlowUp / LookBack, drawn front-on in the office by anim.boss); the smoke,
the cloud and the story in it are drawn here (exhale_composite) on the same clock (blow_phases / back_phases).

"style": "fill" = the first version (owner 2026-12-15 "a cigi füstből menjen az a kép a storyba"):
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



# ------------------------------------------------------------------ the way in, the way back ("style": "exhale")
# Times in seconds on the default clock; a longer or shorter transition stretches them all (film: k = dur / default).
BLOW_DUR = 2.95          # the way in: pull, head back, blow, cloud, story in it, the dive into the smoke
BACK_DUR = 1.35          # the way back: Grandpa looking up at the fading cloud, eyes down again
DIVE_AT = 1.5            # the dive into the cloud starts
VOICE_IN = 1.05          # the story's line starts here (lips closed again, eyes on the cloud)
VOICE_BACK = 0.9         # Grandpa's own line after the way back (eyes down on the kid)


def blow_phases(x):
    """the way in, x seconds (default clock) after the cut to the story shot: 0..1 weights"""
    return {
        "draw": smoothstep(0.0, 0.16, x) * (1.0 - smoothstep(0.36, 0.56, x)),     # the cigar at his lips
        "flare": smoothstep(0.12, 0.22, x) * (1.0 - smoothstep(0.34, 0.6, x)),    # the ember glows on the pull
        "look": ease("sine_inout", smoothstep(0.36, 0.8, x)),                     # head tipped back, eyes up
        "blow": smoothstep(0.48, 0.58, x) * (1.0 - smoothstep(0.95, 1.12, x)),    # lips round, the smoke goes up
        "front": ease("sine_out", clamp((x - 0.5) / 0.36)),                       # the stream reaches the cloud
        "tail": ease("sine_in", clamp((x - 1.0) / 0.55)),                         # ...and lets go of his lips
        "cloud": ease("sine_inout", smoothstep(0.62, 1.38, x)),                   # the cloud billows out
        "reveal": ease("sine_inout", smoothstep(0.86, 1.62, x)),                  # the story inside it
        "push": smoothstep(1.3, BLOW_DUR, x),                                     # the camera drifts into it
        # owner 2026-12-21 19:03 ("nagyíts bele a füstbe, smoothabb, teljesen töltse be a teret a füst"): the
        # camera dives into the cloud, the smoke fills the whole frame and thins away round the story (no cut)
        "dive": smoothstep(DIVE_AT, BLOW_DUR, x),
    }


def back_phases(x):
    """the way back, x seconds (default clock) after the cut back to Grandpa"""
    return {
        "draw": 0.0, "flare": 0.0, "blow": 0.0, "front": 1.0, "tail": 1.0, "push": 0.0,
        "look": 1.0 - ease("sine_inout", smoothstep(0.42, 0.95, x)),
        "reveal": 1.0 - ease("sine_inout", smoothstep(0.0, 0.78, x)),
        "cloud": 1.0 - ease("sine_inout", smoothstep(0.15, BACK_DUR, x)),
    }


def _bezier(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        u = i / n
        a, b, c_, d = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
        out.append((a * p0[0] + b * p1[0] + c_ * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c_ * p2[1] + d * p3[1]))
    return out


def _stream(X, Y, pts, w0, w1):
    """distance of every grid point to the stream's centre line (a polyline) as (d / width, s = 0..1 along it)"""
    best = np.full(X.shape, 1e9, np.float32)
    sbest = np.zeros(X.shape, np.float32)
    n = len(pts) - 1
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for j in range(n):
        ax, ay, bx, by = xs[j], ys[j], xs[j + 1], ys[j + 1]
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy + 1e-6
        q = np.clip(((X - ax) * vx + (Y - ay) * vy) / L2, 0.0, 1.0)
        s = (j + q) / n
        w = w0 + (w1 - w0) * s ** 1.4
        d = np.sqrt((X - ax - q * vx) ** 2 + (Y - ay - q * vy) ** 2) / w
        m = d < best
        best = np.where(m, d, best)
        sbest = np.where(m, s, sbest)
    return best, sbest


def exhale_composite(out, A, B, kind, u, spec):
    """the owner's way into the story. smoke: A = Grandpa (pulls on the cigar, looks up, blows the smoke up),
    B = the story, appearing inside the cloud over his head; then the film cuts to B. unsmoke: A = the story still
    in the cloud, fading; B = Grandpa looking up at it, then down. spec (screen units): "cloud" [cx, cy, rx, ry],
    "mouth" [x, y] (his lips), "head" [x, y, r], "seed", "t" (seconds into the transition, for the billows),
    "focus" (the point of the story frame that sits in the middle of the cloud)."""
    back = kind == "unsmoke"
    x = clamp(u) * (BACK_DUR if back else BLOW_DUR)
    ph = back_phases(x) if back else blow_phases(x)
    base, inner = (B, A) if back else (A, B)
    cx, cy, rx, ry = [float(v) for v in spec["cloud"]]
    hx, hy, hr = [float(v) for v in spec.get("head", (cx, cy + 3.5 * ry / 1.8, ry / 1.8))]
    mx, my = [float(v) for v in spec.get("mouth", (hx, hy + 0.7 * hr))]
    seed = int(spec.get("seed", 0))
    tt = float(spec.get("t", x)) + seed * 0.37
    X, Y = _grid()
    S = float(max(W, H))
    g = ph["cloud"]
    # the cloud: on the way in it grows out of the top of the stream and rises into place; on the way back it
    # thins, spreads a little and drifts up
    if back:
        gx, gy = 1.0 + 0.16 * (1.0 - g), 1.0 + 0.10 * (1.0 - g)
        ccx, ccy = cx, cy - ry * 0.35 * (1.0 - g)
        vis = g
    else:
        gx, gy = 0.24 + 0.76 * g, 0.2 + 0.8 * g
        ccx, ccy = cx, cy + ry * 0.7 * (1.0 - g)
        vis = smoothstep(0.0, 0.3, g)
    nx, ny = X / S * 3.4, Y / S * 3.4
    wx = fbm(nx + 3.1, ny - tt * 0.30, seed + 11, 3) - 0.5
    wy = fbm(nx - 5.3, ny - tt * 0.30, seed + 23, 3) - 0.5
    n = fbm(nx + 1.5 * wx, ny + 1.5 * wy - tt * 0.40, seed, 4)
    n = np.clip((n - 0.5) * 1.9 + 0.5, 0.0, 1.0)
    ex_ = (X - ccx) / max(1.0, rx * gx)
    ey_ = (Y - ccy) / max(1.0, ry * gy)
    d = np.sqrt(ex_ * ex_ + ey_ * ey_)
    ang = np.arctan2(ey_, ex_)
    bump = (0.085 * np.sin(ang * 5.0 + tt * 0.7 + seed) + 0.055 * np.sin(ang * 9.0 - tt * 1.1 + seed * 1.7)
            + 0.05 * np.sin(ang * 3.0 + tt * 0.45))
    body = 1.0 - _ss(0.52, 1.04, d - bump + (n - 0.5) * 0.62)
    D = np.clip(body * (0.5 + 0.75 * n), 0.0, 1.0) * vis
    # the story inside: a ragged window from the cloud's heart outwards, smoke round its edge
    rv = ph["reveal"]
    if rv > 0.002:
        M = _ss(-0.08, 0.08, rv * 0.84 - d + (n - 0.5) * 0.3 + bump * 0.5) * smoothstep(0.0, 0.14, rv)
    else:
        M = np.zeros_like(D)
    # the stream: a thin dense jet out of his rounded lips, straight up past his face (he is looking up), opening
    # out above his cap into the cloud's belly
    St = None
    if not back and ph["front"] > 0.0 and ph["tail"] < 1.0:
        side = -1.0 if ccx <= hx else 1.0
        yb = ccy + ry * gy * 0.4
        p0 = (mx, my)
        p1 = (mx + side * hr * 0.08, my - hr * 1.0)
        p2 = (hx + side * hr * 0.3 + (ccx - hx) * 0.3, hy - hr * 2.0)
        p3 = (ccx, yb)
        pts = _bezier(p0, p1, p2, p3)
        pts = [(x_ + hr * 0.14 * (i / 24.0) * math.sin(i / 24.0 * 9.0 - tt * 6.0 + seed), y_)    # it wavers
               for i, (x_, y_) in enumerate(pts)]
        dd, ss = _stream(X, Y, pts, hr * 0.1, hr * 0.8)
        fr, tl = ph["front"], ph["tail"]
        alive = (1.0 - _ss(fr - 0.1, fr + 0.02, ss)) * _ss(tl - 0.04, tl + 0.12, ss)
        core = 1.15 - 0.5 * np.clip(ss * 1.5, 0.0, 1.0)           # dense at the lips, thinner as it spreads
        St = np.exp(-dd * dd * 1.4) * (0.7 + 0.45 * n) * core * alive * (1.0 - 0.35 * smoothstep(0.75, 1.0, tl))
        if fr < 0.999:                                            # the head of the jet: a little billow
            j = min(len(pts) - 1, int(fr * (len(pts) - 1)))
            bx, by = pts[j]
            br = hr * (0.22 + 0.5 * fr)
            St = np.maximum(St, np.exp(-((X - bx) ** 2 + (Y - by) ** 2) / (2 * br * br)) * (0.55 + 0.5 * n) * 0.8)
    c = cairo.Context(out)
    c.set_operator(cairo.OPERATOR_SOURCE)
    c.set_source_surface(base)
    c.paint()
    c.set_operator(cairo.OPERATOR_OVER)
    story = _mean_rgb(inner) if rv > 0.002 else (0.9, 0.8, 0.6)
    # the light of the story in the cloud falls round it (on his cap and face too)
    gl = rv * vis
    if gl > 0.01:
        c.save()
        c.set_operator(cairo.OPERATOR_ADD)
        R = max(rx * gx, ry * gy) * 1.35
        lc = [min(1.0, 0.35 + 0.8 * v) for v in story]
        rg = cairo.RadialGradient(ccx, ccy, R * 0.1, ccx, ccy, R)
        rg.add_color_stop_rgba(0, lc[0], lc[1], lc[2], 0.16 * gl)
        rg.add_color_stop_rgba(0.55, lc[0], lc[1], lc[2], 0.07 * gl)
        rg.add_color_stop_rgba(1, lc[0], lc[1], lc[2], 0.0)
        c.set_source(rg)
        c.paint()
        c.restore()
    # the story in the cloud: its frame scaled to the cloud, its focus in the cloud's heart
    if rv > 0.002:
        sb = clamp(2.0 * rx * gx * 0.92 / W, 0.25, 2.5)
        fxp, fyp = spec.get("focus") or (W * 0.5, H * (0.55 if W > H else 0.56))
        p = cairo.SurfacePattern(inner)
        p.set_matrix(cairo.Matrix(xx=1.0 / sb, yy=1.0 / sb, x0=fxp - ccx / sb, y0=fyp - ccy / sb))
        p.set_filter(cairo.FILTER_GOOD)
        p.set_extend(cairo.EXTEND_PAD)
        c.set_source(p)
        c.mask(_up(_surf_a8(M)))
    # the smoke: lit grey with the room's colour in it, warm round the story's light, lighter up high
    room = _mean_rgb(base)
    tint = np.array(room) / max(1e-3, max(room))
    col0 = np.array([0.80, 0.78, 0.76]) * (0.78 + 0.22 * tint)
    lit = np.roll(n, 3, axis=0) - np.roll(n, -3, axis=0)            # billows lit from above (the lamp)
    shade = (0.64 + 0.40 * n + 0.9 * lit)[..., None]
    rgb = col0[None, None, :] * shade + (0.05 * (1.0 - Y / H))[..., None]
    if rv > 0.002:
        ring = np.clip(1.0 - np.abs(d - 0.8 * rv) / 0.35, 0.0, 1.0) * rv
        rgb = rgb + ring[..., None] * (np.array(story) * 0.35 + 0.08)[None, None, :]
    alpha = np.clip(D * 1.1, 0.0, 1.0) * (1.0 - 0.9 * M)
    if St is not None:
        rgb = rgb + (np.clip(St, 0.0, 1.0) * 0.12)[..., None]          # the fresh jet is whiter
        alpha = np.maximum(alpha, np.clip(St * 0.95, 0.0, 0.92))
    c.set_source(_up(_surf_argb(np.clip(rgb, 0, 1), alpha)))
    c.paint()
    dv = ph.get("dive", 0.0)
    if dv > 0.0 and rv > 0.002:
        _dive(out, inner, dv, ccx, ccy, sb, fxp, fyp, tt, seed, col0, story)


def _dive(out, inner, dv, ccx, ccy, sb, fxp, fyp, tt, seed, col0, story):
    """the camera flies into the cloud: the picture (Grandpa, the cloud, the story in it) zooms about the cloud's
    heart until the story fills the frame at its own size; on the way the smoke rushes past and fills the whole
    picture, then thins away and leaves the story - the last frame IS the story shot, so there is no cut"""
    e = ease("sine_inout", clamp(dv / 0.5))         # the dive itself leads, the smoke clears after it
    tmp = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ct = cairo.Context(tmp); ct.set_source_surface(out); ct.paint()
    Z = (1.0 / sb) ** e
    tx, ty = ccx + (fxp - ccx) * e, ccy + (fyp - ccy) * e
    c = cairo.Context(out)
    c.set_operator(cairo.OPERATOR_SOURCE)
    p = cairo.SurfacePattern(tmp)
    p.set_matrix(cairo.Matrix(xx=1.0 / Z, yy=1.0 / Z, x0=ccx - tx / Z, y0=ccy - ty / Z))
    p.set_filter(cairo.FILTER_GOOD)
    p.set_extend(cairo.EXTEND_PAD)
    c.set_source(p)
    c.paint()
    # the sharp story takes over under the thickest smoke
    c.set_operator(cairo.OPERATOR_OVER)
    c.set_source_surface(inner)
    c.paint_with_alpha(smoothstep(0.45, 0.75, dv))
    # the smoke rushing past: billows that grow as we fly through them, filling the frame at the middle
    X, Y = _grid()
    S = float(max(W, H))
    cover = smoothstep(0.0, 0.4, dv) * (1.0 - smoothstep(0.62, 1.0, dv))
    if cover < 0.003:
        return
    sz = 1.0 + 2.2 * dv + 2.5 * e                     # billows swell past the lens as we fly through
    nx = (X - W * 0.5) / (S * sz) * 7.0
    ny = (Y - H * 0.5) / (S * sz) * 7.0
    wx = fbm(nx + 7.1, ny - tt * 0.35, seed + 31, 3) - 0.5
    wy = fbm(nx - 2.3, ny - tt * 0.35, seed + 37, 3) - 0.5
    n = fbm(nx + 1.4 * wx, ny + 1.4 * wy - tt * 0.5, seed + 5, 4)
    n = np.clip((n - 0.5) * 2.0 + 0.5, 0.0, 1.0)
    # in the middle of the dive the frame is all smoke (a few soft thin places), at both ends only wisps
    # thin places open first as it clears (the threshold rises), so the story shows through holes in the smoke
    alpha = np.clip(2.0 * cover - 0.3 + 1.1 * (n - 0.5), 0.0, 1.0)
    lit = np.roll(n, 3, axis=0) - np.roll(n, -3, axis=0)
    shade = (0.42 + 0.75 * n + 1.6 * lit)[..., None]                 # deep billows: dark folds, lit crowns
    rgb = col0[None, None, :] * shade + (np.array(story) * 0.25)[None, None, :] * (1.0 - n[..., None])
    rgb = rgb + (0.10 * np.exp(-((X - W * 0.5) ** 2 + (Y - H * 0.42) ** 2) / (2 * (S * 0.22) ** 2)))[..., None]
    c.set_source(_up(_surf_argb(np.clip(rgb, 0, 1), np.clip(alpha, 0.0, 0.97))))
    c.paint()
