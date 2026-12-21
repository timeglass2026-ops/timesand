"""anim.fx: light and weather - bloom, light cones, rain, lightning, smoke, sparks, dust, clouds, sun, grade, grain.

Two drawing buffers per frame:
  ctx   the picture (1080x1920)
  glow  an emissive buffer at half resolution; whatever is drawn there is blurred and screened on top (bloom), so
        only things that really glow (lamps, embers, screens, the gold blocks, the sun) bloom - white figures don't.
"""
import math

import cairo
import numpy as np

from .core import W, H, clamp, lerp, rand, noise, fbm, smoothstep

GW, GH = W // 2, H // 2


# ------------------------------------------------------------------ numpy helpers
def surf_rgb(surf):
    """uint8 HxWx4 (BGRA) view of a cairo ARGB32 surface"""
    surf.flush()
    return np.ndarray((surf.get_height(), surf.get_width(), 4), np.uint8, surf.get_data(), 0, (surf.get_stride(), 4, 1))


def _box_blur(a, r, axis):
    if r < 1:
        return a
    n = a.shape[axis]
    c = np.cumsum(a, axis=axis, dtype=np.float32)
    pad_shape = list(a.shape)
    pad_shape[axis] = 1
    z = np.zeros(pad_shape, np.float32)
    c = np.concatenate([z, c], axis=axis)
    idx_hi = np.clip(np.arange(n) + r + 1, 0, n)
    idx_lo = np.clip(np.arange(n) - r, 0, n)
    hi = np.take(c, idx_hi, axis=axis)
    lo = np.take(c, idx_lo, axis=axis)
    cnt = (idx_hi - idx_lo).astype(np.float32)
    shape = [1] * a.ndim
    shape[axis] = n
    return (hi - lo) / cnt.reshape(shape)


def blur(a, r, passes=2):
    for _ in range(passes):
        a = _box_blur(_box_blur(a, r, 0), r, 1)
    return a


def _down2(a):
    h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
    a = a[:h, :w]
    return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) * 0.25


def _up2(a, shape):
    b = np.repeat(np.repeat(a, 2, 0), 2, 1)
    out = np.zeros(shape, np.float32)
    hh, ww = min(shape[0], b.shape[0]), min(shape[1], b.shape[1])
    out[:hh, :ww] = b[:hh, :ww]
    return out


_BLOOM = {}


def bloom(main, gsurf, strength=1.0, flash=0.0, exposure=1.0):
    """screen the blurred glow buffer onto the main surface (in place).
    cairo shrinks the glow buffer to 1/4 size, numpy blurs it (two radii), cairo scales it back up with a
    bilinear filter and screens it over the picture."""
    if "q" not in _BLOOM:
        _BLOOM["q"] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 4, H // 4)
        _BLOOM["o"] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 4, H // 4)
    q, o = _BLOOM["q"], _BLOOM["o"]
    qc = cairo.Context(q)
    qc.set_operator(cairo.OPERATOR_SOURCE)
    qc.scale(0.5, 0.5)
    pat = cairo.SurfacePattern(gsurf)
    pat.set_filter(cairo.FILTER_GOOD)
    qc.set_source(pat)
    qc.paint()
    a = surf_rgb(q)[:, :, :3].astype(np.float32)
    b1 = blur(a, 2, 2)
    d = _down2(a)
    b2 = blur(d, 5, 2)
    glow = (b1 * 0.85 + _up2(b2, a.shape) * 1.15) * strength
    ob = surf_rgb(o)
    ob[:, :, :3] = np.clip(glow, 0, 255).astype(np.uint8)
    ob[:, :, 3] = 255
    o.mark_dirty()
    ctx = cairo.Context(main)
    if exposure != 1.0:
        if exposure < 1.0:
            ctx.set_source_rgba(0, 0, 0, 1 - exposure); ctx.paint()
        else:
            ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source_rgba(1, 1, 1, min(1.0, exposure - 1.0) * 0.5); ctx.paint()
    ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.scale(4, 4)
    p2 = cairo.SurfacePattern(o)
    p2.set_filter(cairo.FILTER_BILINEAR)
    p2.set_extend(cairo.EXTEND_PAD)
    ctx.set_source(p2)
    ctx.paint()
    if flash > 0:
        ctx.identity_matrix()
        ctx.set_operator(cairo.OPERATOR_SCREEN)
        ctx.set_source_rgba(0.92, 0.95, 1.0, clamp(flash) * 0.85)
        ctx.paint()
    main.flush()


class Grade:
    """colour grade as per-channel curves (lift / gamma / gain + tint + contrast); applied with lookup tables"""

    def __init__(self, lift=(0, 0, 0), gamma=(1, 1, 1), gain=(1, 1, 1), contrast=1.0):
        x = np.arange(256, dtype=np.float32) / 255.0
        self.lut = []
        for c in (2, 1, 0):          # BGRA order: tables for B, G, R
            v = x * gain[c] + lift[c] * (1 - x)
            v = np.clip(v, 0, 1) ** (1.0 / gamma[c])
            v = (v - 0.5) * contrast + 0.5
            self.lut.append((np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8))

    def apply(self, surf):
        m = surf_rgb(surf)
        for i in range(3):
            m[:, :, i] = self.lut[i][m[:, :, i]]
        surf.mark_dirty()

    def then(self, other):
        """this grade followed by another one, as one set of tables"""
        if other is None:
            return self
        g = Grade.__new__(Grade)
        g.lut = [other.lut[i][self.lut[i]] for i in range(3)]
        return g


GRADES = {
    "none": None,
    "night": Grade(lift=(0.015, 0.02, 0.05), gamma=(0.98, 1.0, 1.06), gain=(0.96, 0.98, 1.04), contrast=1.05),
    "warm": Grade(lift=(0.03, 0.015, 0.0), gamma=(1.05, 1.0, 0.94), gain=(1.04, 1.0, 0.92), contrast=1.04),
    "storm": Grade(lift=(0.01, 0.02, 0.04), gamma=(0.92, 0.97, 1.05), gain=(0.9, 0.96, 1.05), contrast=1.08),
    "gold": Grade(lift=(0.04, 0.02, 0.0), gamma=(1.08, 1.0, 0.9), gain=(1.06, 0.99, 0.86), contrast=1.05),
    "den": Grade(lift=(0.02, 0.008, 0.0), gamma=(1.03, 0.97, 0.90), gain=(1.04, 0.97, 0.86), contrast=1.10),
    "office": Grade(lift=(0.0, -0.01, -0.02), gamma=(1.0, 0.95, 0.88), gain=(1.02, 0.95, 0.84), contrast=1.16),
    "past": Grade(lift=(0.03, 0.02, 0.0), gamma=(1.04, 1.0, 0.94), gain=(1.02, 0.98, 0.9), contrast=1.03),
}

# per-film palettes on top of each set's own grade (owner 2026-12-14: every film in its own light and colour)
PALETTES = {
    "classic": None,
    "golden": Grade(lift=(0.03, 0.02, 0.0), gamma=(1.04, 1.0, 0.93), gain=(1.05, 1.0, 0.9), contrast=1.03),
    "teal_orange": Grade(lift=(0.0, 0.025, 0.045), gamma=(1.02, 1.0, 0.98), gain=(1.06, 0.98, 0.88), contrast=1.06),
    "cold": Grade(lift=(0.0, 0.01, 0.04), gamma=(0.96, 0.99, 1.06), gain=(0.94, 0.98, 1.06), contrast=1.05),
    "rose": Grade(lift=(0.03, 0.0, 0.03), gamma=(1.03, 0.97, 1.02), gain=(1.04, 0.95, 1.02), contrast=1.04),
    "emerald": Grade(lift=(0.0, 0.03, 0.015), gamma=(0.97, 1.04, 0.98), gain=(0.95, 1.03, 0.95), contrast=1.05),
    "amber": Grade(lift=(0.04, 0.02, 0.0), gamma=(1.06, 0.99, 0.9), gain=(1.03, 0.96, 0.84), contrast=1.07),
    "silver": Grade(lift=(0.02, 0.02, 0.025), gamma=(1.0, 1.0, 1.02), gain=(0.97, 0.98, 1.0), contrast=1.12),
}

_GRAIN = None


def grain(surf, t, amount=0.035):
    """animated film grain: precomputed noise tiles blended with OVERLAY (pixman does the work)"""
    global _GRAIN
    if _GRAIN is None:
        rng = np.random.default_rng(7)
        _GRAIN = []
        for _ in range(6):
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, GW, GH)
            a = surf_rgb(s)
            n = np.clip(128 + rng.normal(0, 1, (GH, GW)) * 128, 0, 255).astype(np.uint8)
            a[:, :, 0] = n; a[:, :, 1] = n; a[:, :, 2] = n; a[:, :, 3] = 255
            s.mark_dirty()
            _GRAIN.append(s)
    k = int(t * 24) % len(_GRAIN)
    ctx = cairo.Context(surf)
    ctx.set_operator(cairo.OPERATOR_OVERLAY)
    ctx.scale(2, 2)
    pat = cairo.SurfacePattern(_GRAIN[k])
    pat.set_filter(cairo.FILTER_NEAREST)
    ctx.set_source(pat)
    ctx.paint_with_alpha(clamp(amount * 3.0))
    surf.flush()


def vignette(ctx, strength=0.6, inner=0.55):
    rr = 1.28 * math.hypot(W / 2, H * 0.54)          # = H * 0.78 for 9:16; same falloff to the corners in 16:9
    g = cairo.RadialGradient(W / 2, H * 0.46, rr * 0.231, W / 2, H * 0.46, rr)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(inner, 0, 0, 0, 0.0)
    g.add_color_stop_rgba(1, 0, 0, 0, strength)
    ctx.save(); ctx.identity_matrix(); ctx.set_source(g); ctx.paint(); ctx.restore()


def letterbox(ctx, k):
    """cinema bars sliding in (k 0..1)"""
    if k <= 0:
        return
    hh = 150 * k * H / 1920.0
    ctx.save(); ctx.identity_matrix(); ctx.set_source_rgb(0, 0, 0)
    ctx.rectangle(0, 0, W, hh); ctx.rectangle(0, H - hh, W, hh); ctx.fill(); ctx.restore()


# ------------------------------------------------------------------ light
def light_cone(ctx, glow, x, y, w_top, w_bot, length, col=(1.0, 0.78, 0.45), a=0.32, angle=0.0, flicker=1.0, bloom=0.9):
    """a soft beam from a lamp at (x, y) pointing down (angle in degrees, + = towards +x); bloom = strength of
    the glow around the bulb (keep it low for lamps that sit right next to a face)"""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(-angle * math.pi / 180)
    lg = cairo.LinearGradient(0, 0, 0, length)
    lg.add_color_stop_rgba(0, col[0], col[1], col[2], a * flicker)
    lg.add_color_stop_rgba(0.55, col[0], col[1], col[2], a * 0.45 * flicker)
    lg.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    ctx.move_to(-w_top / 2, 0); ctx.line_to(w_top / 2, 0); ctx.line_to(w_bot / 2, length); ctx.line_to(-w_bot / 2, length)
    ctx.close_path()
    ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.set_source(lg); ctx.fill()
    # soft edges: two wider, fainter cones
    for k, aa in ((1.25, 0.35), (1.6, 0.18)):
        lg2 = cairo.LinearGradient(0, 0, 0, length)
        lg2.add_color_stop_rgba(0, col[0], col[1], col[2], a * aa * flicker)
        lg2.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        ctx.move_to(-w_top / 2 * k, 0); ctx.line_to(w_top / 2 * k, 0); ctx.line_to(w_bot / 2 * k, length); ctx.line_to(-w_bot / 2 * k, length)
        ctx.close_path(); ctx.set_source(lg2); ctx.fill()
    ctx.restore()
    if glow is not None:
        glow.save(); glow.translate(x, y)
        rg = cairo.RadialGradient(0, 0, 0, 0, 0, w_top * 1.6)
        rg.add_color_stop_rgba(0, col[0], col[1], col[2], bloom * flicker)
        rg.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        glow.set_source(rg); glow.arc(0, 0, w_top * 1.6, 0, 2 * math.pi); glow.fill(); glow.restore()


def light_pool(ctx, x, y, rx, ry, col=(1.0, 0.78, 0.45), a=0.35):
    """the bright ellipse a lamp throws on the floor / table"""
    ctx.save()
    ctx.translate(x, y); ctx.scale(1, ry / rx)
    rg = cairo.RadialGradient(0, 0, 0, 0, 0, rx)
    rg.add_color_stop_rgba(0, col[0], col[1], col[2], a)
    rg.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.set_source(rg); ctx.arc(0, 0, rx, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def glow_dot(glow, x, y, r, col, a=1.0):
    if glow is None:
        return
    rg = cairo.RadialGradient(x, y, 0, x, y, r)
    rg.add_color_stop_rgba(0, col[0], col[1], col[2], a)
    rg.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    glow.set_source(rg); glow.arc(x, y, r, 0, 2 * math.pi); glow.fill()


def room_light(ctx, x, y, r, col, a):
    """a big soft wash of coloured light on everything around (x, y) - TV flicker, fire, phone glow"""
    rg = cairo.RadialGradient(x, y, 0, x, y, r)
    rg.add_color_stop_rgba(0, col[0], col[1], col[2], a)
    rg.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg)
    ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill(); ctx.restore()


# ------------------------------------------------------------------ weather
def rain(ctx, t, strength=1.0, wind=-0.18, cam_x=0.0, layers=((0.35, 110, 0.13, 1.5, 1500), (0.7, 70, 0.20, 2.2, 2300), (1.2, 26, 0.30, 3.4, 3200))):
    """screen-space rain in depth layers (depth, count*strength, alpha, width, speed px/s)"""
    if strength <= 0:
        return
    ctx.save(); ctx.identity_matrix()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for li, (d, n, a, lw, sp) in enumerate(layers):
        n = int(n * strength * 2.2)
        ln = 40 + 70 * d
        dx = wind * ln
        span = H + ln * 2
        for i in range(n):
            x0 = rand(i, li * 3.1 + 1.0) * (W + 400) - 200
            ph = rand(i, li * 5.7 + 2.0)
            spd = sp * (0.85 + 0.3 * rand(i, li + 9.0))
            y = (ph * span + spd * t) % span - ln
            x = (x0 - cam_x * d * 0.25 + wind * (y + ln)) % (W + 400) - 200
            ctx.move_to(x, y); ctx.line_to(x + dx, y + ln)
        ctx.set_source_rgba(0.75, 0.80, 0.90, a * min(1.0, strength + 0.2))
        ctx.set_line_width(lw)
        ctx.stroke()
    ctx.restore()


def splashes(ctx, t, x0, x1, y, strength=1.0, seed=0.0, n=40):
    """little crowns where drops hit a ground line (world space)"""
    if strength <= 0:
        return
    ctx.save()
    for i in range(int(n * strength)):
        per = 0.35 + 0.4 * rand(i, seed + 3)
        ph = (t / per + rand(i, seed + 1)) % 1.0
        if ph > 0.35:
            continue
        k = ph / 0.35
        x = x0 + (x1 - x0) * rand(i * 7 + int(t / per), seed)
        r = 3 + 10 * k
        ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.35)
        ctx.arc(0, 0, r, math.pi, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(0.8, 0.85, 0.95, 0.35 * (1 - k)); ctx.set_line_width(1.6); ctx.stroke()
    ctx.restore()


def bolt_path(x0, y0, x1, y1, seed, depth=6, spread=0.22):
    pts = [(x0, y0), (x1, y1)]
    for d in range(depth):
        out = [pts[0]]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            off = (rand(i + d * 97, seed) - 0.5) * L * spread * 2
            nx, ny = -(b[1] - a[1]) / (L or 1), (b[0] - a[0]) / (L or 1)
            out += [(mx + nx * off, my + ny * off), b]
        pts = out
    return pts


def lightning(ctx, glow, t, t0, x0, y0, x1, y1, seed=1.0):
    """a strike at t0: returns the flash amount (0..1) for the frame"""
    dt = t - t0
    if dt < 0 or dt > 0.55:
        return 0.0
    vis = 1.0 if dt < 0.07 else (0.0 if dt < 0.11 else (0.8 if dt < 0.2 else max(0.0, 0.8 - (dt - 0.2) * 3)))
    if vis > 0:
        pts = bolt_path(x0, y0, x1, y1, seed)
        branches = []
        for k in range(3):
            i = int(len(pts) * (0.25 + 0.2 * k))
            bx, by = pts[i]
            ang = (rand(k, seed + 4) - 0.5) * 1.6
            L = 140 + 160 * rand(k, seed + 7)
            branches.append(bolt_path(bx, by, bx + math.sin(ang) * L, by + math.cos(ang) * L * 0.8 + L * 0.4, seed + k + 1, 4))
        for path, w in [(pts, 4.0)] + [(b, 2.0) for b in branches]:
            ctx.move_to(*path[0])
            for q in path[1:]:
                ctx.line_to(*q)
            ctx.set_source_rgba(0.95, 0.97, 1.0, vis); ctx.set_line_width(w); ctx.stroke()
            if glow is not None:
                glow.move_to(*path[0])
                for q in path[1:]:
                    glow.line_to(*q)
                glow.set_source_rgba(0.7, 0.8, 1.0, vis); glow.set_line_width(w * 5); glow.stroke()
    flash = 1.0 if dt < 0.06 else (0.25 if dt < 0.11 else max(0.0, 0.7 - (dt - 0.11) * 1.8))
    return clamp(flash)


# ------------------------------------------------------------------ particles
def smoke(ctx, t, src, t_from=0.0, rate=6.0, life=3.2, rise=70.0, spread=26.0, size=10.0, a=0.16, seed=0.0,
          col=(0.86, 0.86, 0.88), wind=8.0, src_fn=None):
    """continuous curling smoke from a point (e.g. the cigar tip). src_fn(t) gives the source at birth time."""
    n_back = int(life * rate) + 1
    k0 = int(math.floor(t * rate))
    for k in range(k0, k0 - n_back, -1):
        tb = k / rate
        if tb < t_from:
            break
        age = t - tb
        if age < 0 or age > life:
            continue
        u = age / life
        sx, sy = src_fn(tb) if src_fn else src
        x = sx + wind * age + spread * fbm(age * 0.7 + k * 0.37, seed) * (0.3 + u)
        y = sy - rise * age * (1 - 0.25 * u)
        r = size * (1 + 3.2 * u)
        al = a * (smoothstep(0, 0.12, u) * (1 - u) ** 1.3)
        rg = cairo.RadialGradient(x, y, 0, x, y, r)
        rg.add_color_stop_rgba(0, col[0], col[1], col[2], al)
        rg.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        ctx.set_source(rg); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()


def puff(ctx, t, t0, src, direction=1, n=16, a=0.22, seed=0.0, size=14.0):
    """an exhale: a burst of smoke from the mouth that slows down, spreads and rises"""
    age = t - t0
    if age < 0 or age > 3.2:
        return
    for i in range(n):
        dl = 0.03 * i
        ag = age - dl
        if ag < 0:
            continue
        u = ag / 3.0
        if u >= 1.0:            # a late puff particle is gone (and (1 - u) ** 1.5 would be nan)
            continue
        v = 140 * (0.6 + 0.6 * rand(i, seed))
        dist = v * (1 - math.exp(-ag * 2.2)) / 2.2
        ang = (rand(i, seed + 3) - 0.5) * 0.7 - 0.25
        x = src[0] + direction * math.cos(ang) * dist + 14 * fbm(ag + i, seed)
        y = src[1] + math.sin(ang) * dist - 30 * ag ** 1.3
        r = size * (0.8 + 2.8 * u + 0.6 * rand(i, seed + 5))
        al = a * (1 - u) ** 1.5 * smoothstep(0, 0.06, ag)
        rg = cairo.RadialGradient(x, y, 0, x, y, r)
        rg.add_color_stop_rgba(0, 0.88, 0.88, 0.90, al)
        rg.add_color_stop_rgba(1, 0.88, 0.88, 0.90, 0)
        ctx.set_source(rg); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()


def sparks(ctx, glow, t, x0, x1, y0, n=40, rise=90.0, life=3.0, col=(1.0, 0.80, 0.45), size=2.4, seed=0.0, t_from=-99):
    """embers / sparkles drifting up from a band [x0, x1] at height y0 (world)"""
    for i in range(n):
        per = life * (0.7 + 0.6 * rand(i, seed + 2))
        ph = ((t - t_from) / per + rand(i, seed)) % 1.0 if t >= t_from else -1
        if ph < 0:
            continue
        x = x0 + (x1 - x0) * rand(i, seed + 1) + 18 * math.sin(t * 1.3 + i)
        y = y0 - rise * per * ph
        fl = 0.55 + 0.45 * math.sin(t * 13 + i * 2.1)
        al = math.sin(math.pi * ph) * fl
        ctx.arc(x, y, size, 0, 2 * math.pi)
        ctx.set_source_rgba(col[0], col[1], col[2], al); ctx.fill()
        if glow is not None:
            glow.arc(x, y, size * 4, 0, 2 * math.pi)
            glow.set_source_rgba(col[0], col[1], col[2], al * 0.8); glow.fill()


def dust(ctx, t, x0, y0, x1, y1, n=30, a=0.35, seed=0.0, size=1.8):
    """slow floating dust motes (show them inside light beams)"""
    for i in range(n):
        x = x0 + (x1 - x0) * ((rand(i, seed) + 0.012 * t * (0.5 + rand(i, seed + 1))) % 1.0)
        y = y0 + (y1 - y0) * ((rand(i, seed + 2) + 0.008 * t * (rand(i, seed + 3) - 0.5)) % 1.0)
        tw = 0.5 + 0.5 * math.sin(t * (0.7 + rand(i, seed + 4)) + i)
        ctx.arc(x, y, size * (0.6 + 0.8 * rand(i, seed + 5)), 0, 2 * math.pi)
        ctx.set_source_rgba(1, 0.92, 0.75, a * tw); ctx.fill()


def debris(ctx, glow, t, t0, origin, n=14, seed=0.0, ground=None, size=26.0, col=(1.0, 0.72, 0.30)):
    """chunks of a broken gold block falling with gravity and tumbling"""
    age = t - t0
    if age < 0:
        return
    for i in range(n):
        vx = (rand(i, seed) - 0.5) * 420
        vy = -120 - 260 * rand(i, seed + 1)
        x = origin[0] + vx * age
        y = origin[1] + vy * age + 0.5 * 1500 * age * age
        if ground is not None and y > ground:
            y = ground
        s = size * (0.25 + 0.5 * rand(i, seed + 2))
        ang = (rand(i, seed + 3) - 0.5) * 12 * age
        al = clamp(1.4 - age * 0.6)
        if al <= 0:
            continue
        ctx.save(); ctx.translate(x, y); ctx.rotate(ang)
        ctx.rectangle(-s / 2, -s / 2, s, s)
        ctx.set_source_rgba(col[0] * 0.95, col[1] * 0.85, col[2] * 0.7, al); ctx.fill()
        ctx.restore()
        if glow is not None:
            glow.arc(x, y, s, 0, 2 * math.pi); glow.set_source_rgba(col[0], col[1], col[2], 0.35 * al); glow.fill()


def coins(ctx, glow, t, t0, n=40, dur=2.6, seed=0.0, x0=-40, x1=None, y_top=-80, y_bot=None, size=42.0, spin=1.0):
    """money storm (screen space): gold coins tumbling down with flips, glints and a soft glow. t0 = start."""
    age = t - t0
    if age < 0 or age > dur + 1.6:
        return
    x1 = W + 40 if x1 is None else x1
    y_bot = H + 80 if y_bot is None else y_bot
    vk = H / 1920.0                                   # fall speed relative to the frame height
    for i in range(n):
        delay = dur * 0.55 * rand(i, seed + 5)
        a = age - delay
        if a < 0:
            continue
        vy = (700 + 600 * rand(i, seed + 1)) * vk
        x = x0 + (x1 - x0) * rand(i, seed) + 40 * math.sin(a * (1.5 + rand(i, seed + 2)) + i)
        y = y_top + vy * a + 0.5 * 600 * vk * a * a
        if y > y_bot + 60:
            continue
        s = size * (0.6 + 0.7 * rand(i, seed + 3))
        flip = math.cos(a * spin * (5 + 6 * rand(i, seed + 4)) + i)
        ang = (rand(i, seed + 6) - 0.5) * 1.2 + a * (rand(i, seed + 7) - 0.5) * 3
        fade = clamp((dur + 1.6 - age) / 0.6)
        ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(1.0, max(0.08, abs(flip)))
        ctx.arc(0, 0, s, 0, 2 * math.pi)
        ctx.set_source_rgba(0.62, 0.42, 0.10, fade); ctx.fill()
        ctx.arc(0, 0, s * 0.86, 0, 2 * math.pi)
        lit = 0.75 + 0.25 * flip
        ctx.set_source_rgba(1.0 * lit, 0.80 * lit, 0.32 * lit, fade); ctx.fill()
        ctx.arc(0, 0, s * 0.62, 0, 2 * math.pi)
        ctx.set_source_rgba(0.80, 0.55, 0.15, 0.8 * fade); ctx.set_line_width(s * 0.07); ctx.stroke()
        if flip > 0.35:                 # the $ on the face
            ctx.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(s * 1.05)
            e = ctx.text_extents("$")
            ctx.move_to(-e.x_bearing - e.width / 2, -e.y_bearing - e.height / 2)
            ctx.set_source_rgba(0.62, 0.40, 0.08, fade); ctx.show_text("$")
        ctx.restore()
        if flip > 0.93:              # glint when the face turns to the light
            ctx.save(); ctx.translate(x - s * 0.3, y - s * 0.3)
            for k in range(4):
                ctx.rotate(math.pi / 4)
                ctx.move_to(-s * 0.7, 0); ctx.line_to(s * 0.7, 0)
            ctx.set_source_rgba(1, 1, 0.9, 0.9 * fade); ctx.set_line_width(2.5); ctx.stroke(); ctx.restore()
        if glow is not None:
            glow.arc(x, y, s * 1.2, 0, 2 * math.pi); glow.set_source_rgba(1.0, 0.75, 0.3, 0.08 * fade); glow.fill()


# ------------------------------------------------------------------ sky things
def sun(ctx, glow, x, y, r, col=(1.0, 0.78, 0.45), a=1.0, rings=True):
    """a big sun / bokeh light: hot core, halo, faint rings, a flare line towards the frame centre"""
    rg = cairo.RadialGradient(x, y, 0, x, y, r * 3.2)
    rg.add_color_stop_rgba(0, 1.0, 0.97, 0.88, a)
    rg.add_color_stop_rgba(0.18, col[0], col[1], col[2], 0.85 * a)
    rg.add_color_stop_rgba(0.45, col[0], col[1] * 0.85, col[2] * 0.7, 0.25 * a)
    rg.add_color_stop_rgba(1, col[0], col[1] * 0.7, col[2] * 0.5, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.arc(x, y, r * 3.2, 0, 2 * math.pi); ctx.fill()
    if rings:
        for k, rr_ in ((1.0, 1.9), (0.6, 2.6)):
            ctx.arc(x, y, r * rr_, 0, 2 * math.pi)
            ctx.set_source_rgba(col[0], col[1], col[2], 0.05 * k * a); ctx.set_line_width(r * 0.18); ctx.stroke()
    ctx.restore()
    glow_dot(glow, x, y, r * 2.0, col, 0.9 * a)


def flare(ctx, x, y, a=1.0, col=(1.0, 0.8, 0.5)):
    """lens flare circles along the line from the light to the frame centre (screen space)"""
    ctx.save(); ctx.identity_matrix(); ctx.set_operator(cairo.OPERATOR_ADD)
    cx, cy = W / 2, H / 2
    for k, (u, r, al) in enumerate(((0.35, 60, 0.05), (0.6, 26, 0.08), (0.9, 110, 0.035), (1.25, 40, 0.06), (1.6, 150, 0.03))):
        px, py = lerp(x, cx, u * 1.2), lerp(y, cy, u * 1.2)
        ctx.arc(px, py, r, 0, 2 * math.pi)
        ctx.set_source_rgba(col[0], col[1] * (0.9 - 0.1 * k), col[2] * (0.8 + 0.05 * k), al * a); ctx.fill()
    ctx.restore()


def cloud_band(ctx, x0, x1, y, h, t, seed=0.0, top=(1.0, 0.86, 0.66), bottom=(0.55, 0.36, 0.30), a=1.0, drift=6.0, lumps=11):
    """a sea of cloud: scalloped top edge, lit from above"""
    ctx.save()
    ctx.new_path()
    w = x1 - x0
    step = w / lumps
    off = (t * drift) % step
    ctx.move_to(x0 - step, y + h)
    for i in range(-1, lumps + 2):
        cx = x0 + i * step + off
        r = step * (0.55 + 0.35 * rand(i + int((t * drift) // step) * 0, seed))
        ry = r * (0.55 + 0.25 * rand(i, seed + 3))
        ctx.save(); ctx.translate(cx, y); ctx.scale(1, ry / r); ctx.arc(0, 0, r, math.pi, 2 * math.pi); ctx.restore()
    ctx.line_to(x1 + step, y + h)
    ctx.close_path()
    lg = cairo.LinearGradient(0, y - h * 0.25, 0, y + h)
    lg.add_color_stop_rgba(0, top[0], top[1], top[2], a)
    lg.add_color_stop_rgba(0.45, lerp(top[0], bottom[0], 0.6), lerp(top[1], bottom[1], 0.6), lerp(top[2], bottom[2], 0.6), a)
    lg.add_color_stop_rgba(1, bottom[0], bottom[1], bottom[2], a)
    ctx.set_source(lg); ctx.fill()
    ctx.restore()


def stars(ctx, glow, t, x0, y0, x1, y1, n=90, seed=0.0, a=1.0):
    for i in range(n):
        x = x0 + (x1 - x0) * rand(i, seed)
        y = y0 + (y1 - y0) * rand(i, seed + 1) ** 1.4
        tw = 0.55 + 0.45 * math.sin(t * (1 + 2 * rand(i, seed + 2)) + i)
        r = 0.8 + 1.6 * rand(i, seed + 3) ** 3
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 0.96, 0.9, a * tw * (0.4 + 0.6 * rand(i, seed + 4))); ctx.fill()
        if glow is not None and r > 1.8:
            glow.arc(x, y, r * 3, 0, 2 * math.pi); glow.set_source_rgba(1, 0.95, 0.85, 0.3 * a * tw); glow.fill()


def fire(ctx, glow, x, y, w, h, t, seed=0.0, a=1.0):
    """fireplace flames: layered tongues that lick upward"""
    cols = [((0.95, 0.30, 0.06), 1.0), ((1.0, 0.55, 0.12), 0.78), ((1.0, 0.85, 0.45), 0.5)]
    for li, (col, k) in enumerate(cols):
        n = 5
        for i in range(n):
            fx = x - w / 2 + w * (i + 0.5) / n + 6 * noise(t * 3 + i, seed + li)
            fh = h * k * (0.65 + 0.35 * (0.5 + 0.5 * noise(t * 4.5 + i * 1.7, seed + 3 + li)))
            fw = w / n * 1.25 * k
            sway = 10 * noise(t * 5 + i, seed + 9 + li)
            ctx.move_to(fx - fw / 2, y)
            ctx.curve_to(fx - fw / 2, y - fh * 0.5, fx + sway - fw * 0.1, y - fh * 0.7, fx + sway, y - fh)
            ctx.curve_to(fx + sway + fw * 0.1, y - fh * 0.7, fx + fw / 2, y - fh * 0.5, fx + fw / 2, y)
            ctx.close_path()
            ctx.set_source_rgba(col[0], col[1], col[2], 0.85 * a); ctx.fill()
    glow_dot(glow, x, y - h * 0.35, w * 0.9, (1.0, 0.55, 0.18), 0.9 * a)
