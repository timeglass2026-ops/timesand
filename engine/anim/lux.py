"""anim.lux: the light pass - shadows, rim light, depth of field, smoky air (owner 2026-12-21: "legyenek árnyékok,
szebb a grafika, legyenek fények ... olyan szép legyen, mint a profilkép").

The profile picture looks expensive because of light, not lines: a warm key light from one side, a bright rim on
every edge that faces it, deep soft shadows the figure throws on the chair and the wall, a background that melts
out of focus behind a sharp subject, and smoke hanging in the beam. This module gives every film the same:

- `lit(F, c, g, draw, ...)`: paints a figure into its own buffer, then composites it with a soft cast shadow
  (offset away from the key light, blurred), a contact shadow under it, and a rim light along the edges that face
  the key light (also fed to the bloom buffer, so the rim glows).
- depth of field: `Frame.layer` blurs everything painted behind the subject plane (layers with depth < 0.95) the
  first time a subject-plane layer opens; the closer the camera, the softer the background.
- `air(F)`: drifting smoke / haze in screen space, brightest near the key light.

Per-place light (where the key comes from on screen, its colour, how strong the shadows and the haze are) lives in
LIGHTS; a set can also carry a `lux` dict. A shot or the film can override with "lux": {...} or turn it all off with
"lux": false. Keys: dir (unit vector on screen pointing TO the light), rim (rgb), rim_a, shadow_a, shadow_off,
dof (max blur px at full res), air (haze alpha), air_col.
"""
import math

import cairo
import numpy as np

from .core import W, H, clamp, noise
from . import atelier, fx

WARM = (1.0, 0.80, 0.52)
COLD = (0.62, 0.74, 1.0)
DEFAULT = dict(dir=(-0.62, -0.78), rim=WARM, rim_a=0.85, shadow_a=0.42, shadow_off=40.0, dof=9.0, air=0.05,
               air_col=(1.0, 0.82, 0.62), contact=0.5)
LIGHTS = {
    "office_boss": dict(dir=(-0.86, -0.50), rim=(1.0, 0.76, 0.45), rim_a=0.95, shadow_a=0.50, dof=11.0, air=0.07),
    "den": dict(dir=(-0.80, -0.60), rim=(1.0, 0.76, 0.45), rim_a=0.9, shadow_a=0.48, air=0.07),
    "bar": dict(dir=(-0.30, -0.95), rim=(1.0, 0.70, 0.55), shadow_a=0.45, air=0.08, air_col=(1.0, 0.75, 0.65)),
    "apartment": dict(dir=(-0.20, -0.98), rim=(1.0, 0.86, 0.62), shadow_a=0.45, air=0.05),
    "office": dict(dir=(0.0, -1.0), rim=(0.80, 1.0, 0.78), rim_a=0.7, shadow_a=0.45, air=0.05, air_col=(0.7, 0.9, 0.75)),
    "street": dict(dir=(0.55, -0.83), rim=(1.0, 0.55, 0.75), rim_a=0.8, shadow_a=0.35, air=0.06, air_col=(0.75, 0.7, 0.95)),
    "stairs": dict(dir=(0.70, -0.71), rim=(1.0, 0.82, 0.55), shadow_a=0.30, air=0.03, dof=6.0),
    "hospital": dict(dir=(-0.40, -0.92), rim=COLD, rim_a=0.75, shadow_a=0.35, air=0.03, air_col=(0.8, 0.88, 1.0)),
    "cemetery": dict(dir=(0.75, -0.66), rim=(1.0, 0.72, 0.55), shadow_a=0.40, air=0.06, air_col=(0.9, 0.75, 0.8)),
    "car": dict(dir=(0.30, -0.95), rim=COLD, rim_a=0.7, shadow_a=0.30, air=0.03),
    "rooftop": dict(dir=(0.70, -0.71), rim=(1.0, 0.75, 0.55), shadow_a=0.35, air=0.05),
    "school": dict(dir=(0.0, -1.0), rim=(1.0, 0.90, 0.70), shadow_a=0.40, air=0.05),
    "park": dict(dir=(0.65, -0.76), rim=(1.0, 0.86, 0.60), shadow_a=0.38, air=0.04),
    "beach": dict(dir=(0.70, -0.71), rim=(1.0, 0.80, 0.55), shadow_a=0.35, air=0.04),
    "home": dict(dir=(-0.60, -0.80), rim=WARM, shadow_a=0.42, air=0.05),
    "diner": dict(dir=(0.0, -1.0), rim=(1.0, 0.80, 0.70), shadow_a=0.42, air=0.05),
    "station": dict(dir=(0.40, -0.92), rim=(1.0, 0.85, 0.65), shadow_a=0.38, air=0.06),
}

_BUF = {}


def settings(shot):
    """the light settings for a shot (None = the pass is off)"""
    film_l = getattr(shot, "film_lux", None)
    sl = shot.spec.get("lux", film_l if film_l is not None else True)
    if sl is False:
        return None
    s = dict(DEFAULT)
    s.update(LIGHTS.get(getattr(shot.set, "name", ""), {}))
    s.update(getattr(shot.set, "lux", None) or {})
    if isinstance(film_l, dict):
        s.update(film_l)
    if isinstance(sl, dict):
        s.update(sl)
    d = s["dir"]
    n = math.hypot(d[0], d[1]) or 1.0
    s["dir"] = (d[0] / n, d[1] / n)
    return s


def _buf(name, w=W, h=H):
    key = (name, w, h)
    b = _BUF.get(key)
    if b is None:
        b = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        _BUF[key] = b
    return b


def _clear(s):
    c = cairo.Context(s)
    c.set_operator(cairo.OPERATOR_CLEAR)
    c.paint()
    s.flush()


def blurred(src, radius, scale=4, name="blur"):
    """a soft copy of a surface: down-scaled by `scale`, box-blurred (radius in full-res px), returned as a small
    surface + the factor to paint it back with"""
    sw, sh = max(1, src.get_width() // scale), max(1, src.get_height() // scale)
    small = _buf(name, sw, sh)
    _clear(small)
    c = cairo.Context(small)
    c.scale(1.0 / scale, 1.0 / scale)
    p = cairo.SurfacePattern(src)
    p.set_filter(cairo.FILTER_GOOD)
    c.set_source(p)
    c.paint()
    small.flush()
    r = max(1, int(round(radius / scale)))
    a = fx.surf_rgb(small)
    a[:] = np.clip(fx.blur(a.astype(np.float32), r, passes=2) + 0.5, 0, 255).astype(np.uint8)
    small.mark_dirty()
    return small, scale


def _paint_scaled(c, small, scale, alpha=1.0, dx=0.0, dy=0.0, op=None, mask_rgb=None):
    c.save()
    c.identity_matrix()
    if op is not None:
        c.set_operator(op)
    c.translate(dx, dy)
    c.scale(scale, scale)
    p = cairo.SurfacePattern(small)
    p.set_filter(cairo.FILTER_BILINEAR)
    if mask_rgb is not None:
        c.set_source_rgba(mask_rgb[0], mask_rgb[1], mask_rgb[2], alpha)
        c.mask(p)
    else:
        c.set_source(p)
        c.paint_with_alpha(alpha)
    c.restore()


def zoom_of(F):
    try:
        cx, cy, z, r = F.cam.at(F.t)
        return z / (F.cam.zk or 1.0)
    except Exception:
        return 1.0


def lit(F, c, g, draw, s=None, shadow=True, rim=True, contact=None, rim_scale=1.0, shadow_scale=1.0):
    """paint draw(ctx) (a figure) with a cast shadow, a contact shadow and a rim light. c = the context it would
    have drawn on (its matrix is kept). contact: (x, y, rx) in c's user space, or None. Returns draw's result."""
    if s is None:
        return draw(c)
    zr = zoom_of(F)
    sc = H / 1920.0
    fig = _buf("fig")
    _clear(fig)
    fc = cairo.Context(fig)
    fc.set_matrix(c.get_matrix())
    # the figure is painted in colour and, by anim/atelier.py, as a normal map; then the key light falls on it
    nrm = _buf("nrm")
    _clear(nrm)
    atelier.NCTX, atelier.LIGHT_DIR = cairo.Context(nrm), s["dir"]
    try:
        res = draw(fc)
    finally:
        atelier.NCTX = None
    fig.flush()
    atelier.shade(fig, nrm, s)
    dx, dy = s["dir"]
    # contact shadow: a dark soft pool right under the figure
    if contact is not None and s.get("contact", 0) > 0:
        x, y, rx = contact
        c.save()
        c.translate(x, y); c.scale(1.0, 0.16)
        rg = cairo.RadialGradient(0, 0, 0, 0, 0, rx)
        rg.add_color_stop_rgba(0, 0, 0, 0, s["contact"])
        rg.add_color_stop_rgba(0.6, 0, 0, 0, s["contact"] * 0.45)
        rg.add_color_stop_rgba(1, 0, 0, 0, 0)
        c.set_source(rg); c.arc(0, 0, rx, 0, 2 * math.pi); c.fill()
        c.restore()
    # cast shadow: the figure's silhouette, away from the light, soft
    if shadow and s["shadow_a"] > 0:
        off = s["shadow_off"] * shadow_scale * sc * max(0.8, zr)
        small, k = blurred(fig, 30 * sc * max(0.8, zr), name="sh")
        _paint_scaled(c, small, k, alpha=s["shadow_a"], dx=-dx * off, dy=-dy * off * 0.6, mask_rgb=(0.0, 0.0, 0.0))
    # the figure itself
    c.save(); c.identity_matrix(); c.set_source_surface(fig, 0, 0); c.paint(); c.restore()
    # rim light: the figure's edges that face the light
    if rim and s["rim_a"] > 0:
        w = max(2.0, 4.5 * sc * max(1.0, zr ** 0.7)) * rim_scale
        rimb = _buf("rim")
        _clear(rimb)
        rc = cairo.Context(rimb)
        rc.set_source_surface(fig, 0, 0); rc.paint()
        rc.set_operator(cairo.OPERATOR_DEST_OUT)
        rc.set_source_surface(fig, -dx * w, -dy * w); rc.get_source().set_extend(cairo.EXTEND_PAD); rc.paint()     # no false rim along the frame's edge
        rimb.flush()
        col = s["rim"]
        c.save(); c.identity_matrix()
        c.set_operator(cairo.OPERATOR_ADD)
        c.set_source_rgba(col[0], col[1], col[2], s["rim_a"])
        c.mask_surface(rimb, 0, 0)
        c.restore()
        if g is not None:                             # the rim glows a little (bloom)
            g.save(); g.identity_matrix(); g.scale(0.5, 0.5)
            g.set_source_rgba(col[0], col[1], col[2], 0.55 * s["rim_a"])
            g.mask_surface(rimb, 0, 0)
            g.restore()
    return res


def dof(F, radius):
    """blur what is on the frame so far (the far layers): the subject plane stays sharp"""
    if radius < 1.5:
        return
    surf = F.surf
    small, k = blurred(surf, radius, scale=4, name="dof")
    c = cairo.Context(surf)
    _paint_scaled(c, small, k, alpha=1.0, op=cairo.OPERATOR_SOURCE)
    surf.flush()


def dof_radius(F, s):
    if s is None:
        return 0.0
    zr = zoom_of(F)
    sc = H / 1920.0
    return float(s["dof"]) * sc * (0.35 + 0.65 * clamp((zr - 0.9) / 1.3))


# ------------------------------------------------------------------ smoky air
_AIR = None


def _air_tile():
    global _AIR
    if _AIR is None:
        rng = np.random.default_rng(5)
        n = 256
        acc = np.zeros((n, n), np.float32)
        for oc, amp in ((8, 1.0), (16, 0.55), (32, 0.3), (64, 0.15)):
            g = rng.random((oc, oc)).astype(np.float32)
            g = np.kron(g, np.ones((n // oc, n // oc), np.float32))
            g = fx.blur(g, max(1, n // oc // 2), passes=2)
            acc += amp * g
        acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)
        acc = np.clip((acc - 0.35) / 0.65, 0, 1) ** 1.6
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
        a = fx.surf_rgb(s)
        v = (acc * 255).astype(np.uint8)
        a[:, :, 0] = v; a[:, :, 1] = v; a[:, :, 2] = v; a[:, :, 3] = v
        s.mark_dirty()
        _AIR = s
    return _AIR


def air(F, s):
    """drifting smoke/haze over the frame, strongest on the key-light side"""
    if s is None or s.get("air", 0) <= 0:
        return
    tile = _air_tile()
    c = F.ctx
    col = s["air_col"]
    dx, dy = s["dir"]
    c.save(); c.identity_matrix()
    # a mask that is bright towards the light
    lx, ly = W * (0.5 + dx * 0.55), H * (0.5 + dy * 0.45)
    for layer, (sp, k, a) in enumerate(((7.0, 3.2, 1.0), (-4.0, 2.2, 0.7))):
        c.save()
        c.push_group()
        c.scale(W / 256.0 * k / 2.0, W / 256.0 * k / 2.0)
        p = cairo.SurfacePattern(tile)
        p.set_extend(cairo.EXTEND_REPEAT)
        p.set_filter(cairo.FILTER_BILINEAR)
        m = cairo.Matrix()
        m.translate(F.t * sp + layer * 61.0, F.t * 2.5 + layer * 17.0)
        p.set_matrix(m)
        c.set_source_rgb(*col)
        c.mask(p)
        grp = c.pop_group()
        c.restore()
        rg = cairo.RadialGradient(lx, ly, 0, lx, ly, max(W, H) * 1.0)
        rg.add_color_stop_rgba(0, 0, 0, 0, 1.0)
        rg.add_color_stop_rgba(1, 0, 0, 0, 0.25)
        c.set_operator(cairo.OPERATOR_SCREEN)
        c.set_source(grp)
        c.save()
        c.push_group()
        c.set_source(grp); c.paint()
        c.set_operator(cairo.OPERATOR_DEST_IN); c.set_source(rg); c.paint()
        g2 = c.pop_group()
        c.restore()
        c.set_source(g2)
        c.paint_with_alpha(s["air"] * a)
        c.set_operator(cairo.OPERATOR_OVER)
    c.restore()
