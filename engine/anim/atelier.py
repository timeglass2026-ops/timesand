"""anim.atelier: characters with a body (owner 2026-12-23: "fejleszd a videókat, fullos grafika, mindenen javíts").

The profile picture is a tailored, lit, solid man; the films had flat white stick figures in the same room. Here every
figure of the "pure" style is drawn again on the same skeleton (rig.fk: all acting, props and timing stay):
tapered limbs, shoulders, a real jacket with lapels, stripes and folds, hands with fingers, shoes with soles, a tweed
cap, a combed beard - and everybody in a story gets clothes and hair (`outfit_for`).

Light: each part is painted twice, once with its colour and once into a normal map (which way its surface faces +
how glossy it is). `shade()` then lights the whole figure from the place's key light (anim/lux.py LIGHTS): a warm lit
side, a cool shadow side, highlights on silk, leather and shoes. Furniture and props use the same two brushes through
`plate()`, painted and lit once, then only copied into each frame.
"""
import math
import zlib

import cairo
import numpy as np

from .core import D2R, clamp, lerp, rand
from . import fx

INK = (0.045, 0.030, 0.030)
SKIN = (0.93, 0.86, 0.75)
TAU = 2 * math.pi

# the normal-map context of the figure being drawn (lux.lit sets it); None = colours only
NCTX = None


def shade_c(c, k):
    return tuple(clamp(v * k) for v in c[:3])


def mix_c(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


# ------------------------------------------------------------------ the two brushes
class Pen:
    """paints a shape on the colour canvas and its surface direction on the normal canvas"""

    def __init__(self, c, n=None, lw=2.0, line=INK):
        self.c, self.n, self.lw, self.line = c, n, lw, line
        if n is not None:
            n.set_matrix(c.get_matrix())

    def save(self):
        self.c.save()
        if self.n is not None:
            self.n.save()

    def restore(self):
        self.c.restore()
        if self.n is not None:
            self.n.restore()

    def local(self, x, y, ang=0.0, sx=1.0, sy=1.0):
        for k in (self.c, self.n):
            if k is not None:
                k.translate(x, y); k.rotate(ang); k.scale(sx, sy)

    def _normals(self, path, frame, gloss):
        """frame = (cx, cy, ax, ay, ra, rb): a pillow round (cx, cy), radius ra along (ax, ay), rb across it.
        None = flat, facing us. The normal is linear in the position, so two linear gradients paint it exactly."""
        n = self.n
        n.new_path(); path(n)
        n.set_operator(cairo.OPERATOR_OVER)
        if frame is None:
            n.set_source_rgb(0.5, 0.5, gloss); n.fill()
            return
        n.set_source_rgb(0, 0, gloss); n.fill_preserve()
        cx, cy, ax, ay, ra, rb = frame
        L = math.hypot(ax, ay) or 1.0
        ax, ay = ax / L, ay / L
        bx, by = -ay, ax
        ud, vd = n.user_to_device_distance(ax, ay), n.user_to_device_distance(bx, by)
        ul, vl = math.hypot(*ud) or 1.0, math.hypot(*vd) or 1.0
        n.set_operator(cairo.OPERATOR_ADD)
        for ch in (0, 1):
            gx = ud[ch] / ul * ax / ra + vd[ch] / vl * bx / rb
            gy = ud[ch] / ul * ay / ra + vd[ch] / vl * by / rb
            m = gx * gx + gy * gy
            hi = (1, 0, 0) if ch == 0 else (0, 1, 0)
            if m < 1e-12:
                n.set_source_rgb(*[v * 0.5 for v in hi])
            else:
                dx, dy = gx / m, gy / m
                g = cairo.LinearGradient(cx - dx, cy - dy, cx + dx, cy + dy)
                g.add_color_stop_rgb(0, 0, 0, 0); g.add_color_stop_rgb(1, *hi)
                n.set_source(g)
            n.fill_preserve()
        n.new_path()
        n.set_operator(cairo.OPERATOR_OVER)

    def part(self, path, col, frame=None, gloss=0.0, outline=True, lw=None):
        c = self.c
        if outline:
            c.new_path(); path(c)
            c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_source_rgb(*self.line); c.set_line_width(2 * (self.lw if lw is None else lw)); c.stroke()
            if self.n is not None:
                n = self.n
                n.new_path(); path(n)
                n.set_source_rgb(0.5, 0.5, 0); n.set_line_width(2 * (self.lw if lw is None else lw)); n.stroke()
        c.new_path(); path(c)
        if isinstance(col, cairo.Pattern):
            c.set_source(col)
        elif len(col) == 4:
            c.set_source_rgba(*col)
        else:
            c.set_source_rgb(*col)
        c.fill()
        if self.n is not None:
            self._normals(path, frame, gloss)

    def line_(self, path, col, w, a=1.0):
        """a drawn line (seam, fold, stripe): colour only, the light below stays"""
        c = self.c
        c.new_path(); path(c)
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_source_rgba(col[0], col[1], col[2], a); c.set_line_width(w); c.stroke()

    def clip(self, path):
        for k in (self.c, self.n):
            if k is not None:
                k.new_path(); path(k); k.clip()

    def occlude(self, path, dx, dy, w, a=0.30):
        """a part throws a soft shadow on the parts already painted under it (only inside the figure)"""
        c = self.c
        c.save()
        c.set_operator(cairo.OPERATOR_ATOP)
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.translate(dx, dy)
        for k in (1.0, 0.66, 0.33):
            c.new_path(); path(c)
            c.set_source_rgba(0.02, 0.0, 0.03, a * 0.42); c.set_line_width(w * k); c.stroke()
        c.new_path(); path(c); c.set_source_rgba(0.02, 0.0, 0.03, a); c.fill()
        c.restore()


def smooth_path(pts, closed=True, k=0.5):
    """Catmull-Rom through the points"""
    n = len(pts)

    def p(c):
        c.move_to(*pts[0])
        for i in range(n if closed else n - 1):
            p0 = pts[(i - 1) % n] if closed or i > 0 else pts[0]
            p1, p2 = pts[i % n], pts[(i + 1) % n]
            p3 = pts[(i + 2) % n] if closed or i + 2 < n else pts[-1]
            c.curve_to(p1[0] + (p2[0] - p0[0]) * k / 3, p1[1] + (p2[1] - p0[1]) * k / 3,
                       p2[0] - (p3[0] - p1[0]) * k / 3, p2[1] - (p3[1] - p1[1]) * k / 3, p2[0], p2[1])
        if closed:
            c.close_path()
    return p


def poly_path(pts, closed=True):
    def p(c):
        c.move_to(*pts[0])
        for q in pts[1:]:
            c.line_to(*q)
        if closed:
            c.close_path()
    return p


def ell_path(x, y, rx, ry, ang=0.0):
    def p(c):
        c.save(); c.translate(x, y); c.rotate(ang); c.scale(rx, ry)
        c.new_sub_path(); c.arc(0, 0, 1, 0, TAU); c.restore(); c.close_path()
    return p


def rr_path(x, y, w, h, r):
    r = min(r, w / 2, h / 2)

    def p(c):
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        c.close_path()
    return p


def taper_path(a, b, wa, wb):
    """a rounded limb from a to b, wa and wb wide"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    ra, rb = wa / 2, wb / 2
    if d <= abs(ra - rb) + 1e-3:
        q, r = (a, ra) if ra > rb else (b, rb)
        return ell_path(q[0], q[1], r, r)
    th = math.atan2(dy, dx)
    al = math.acos(clamp((ra - rb) / d, -1, 1))

    def p(c):
        c.new_sub_path()
        c.arc(a[0], a[1], ra, th + al, th - al + TAU)
        c.arc(b[0], b[1], rb, th - al, th + al)
        c.close_path()
    return p


def limb(pen, pts, ws, col, gloss=0.0, outline=True, joint=True):
    segs = [taper_path(pts[i], pts[i + 1], ws[i], ws[i + 1]) for i in range(len(pts) - 1)]

    def union(c):
        for s in segs:
            s(c)
    if outline:
        pen.part(union, col, None, gloss)
    for i, s in enumerate(segs):
        a, b = pts[i], pts[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        w = (ws[i] + ws[i + 1]) / 2
        L = math.hypot(dx, dy) or 1.0
        pen.part(s, col, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, dx, dy, max(L * 3.2, w), w * 0.54), gloss, outline=False)
    if joint and pen.n is not None:             # round the knee / elbow so the light rolls over it
        for i in range(1, len(pts) - 1):
            x, y = pts[i]
            r = ws[i] * 0.42
            pen._normals(ell_path(x, y, r, r), (x, y, 1, 0, r * 1.35, r * 1.35), gloss)
    return union


# ------------------------------------------------------------------ light
def shade(fig, nrm, s, zoom=1.0):
    """light the figure (premultiplied BGRA surface) with its normal map. s = anim.lux settings"""
    fig.flush(); nrm.flush()
    w, h = fig.get_width(), fig.get_height()
    F = np.ndarray((h, w, 4), np.uint8, fig.get_data(), strides=(fig.get_stride(), 4, 1))
    N = np.ndarray((h, w, 4), np.uint8, nrm.get_data(), strides=(nrm.get_stride(), 4, 1))
    cov = N[::4, ::4, 3] > 0
    ys, xs = np.flatnonzero(cov.any(1)), np.flatnonzero(cov.any(0))
    if len(ys) == 0:
        return
    y0, y1 = max(0, ys[0] * 4 - 4), min(h, ys[-1] * 4 + 8)
    x0, x1 = max(0, xs[0] * 4 - 4), min(w, xs[-1] * 4 + 8)
    f, n = F[y0:y1, x0:x1], N[y0:y1, x0:x1]
    inside = (n[:, :, 3] > 250)
    k = np.float32(1 / 127.5)
    nx = (n[:, :, 2].astype(np.float32) * k - 1.0) * inside
    ny = (n[:, :, 1].astype(np.float32) * k - 1.0) * inside
    gl = n[:, :, 0].astype(np.float32) * np.float32(1 / 255.0) * inside
    q = nx * nx + ny * ny
    over = np.maximum(q, 0.98) / 0.98
    nx /= np.sqrt(over); ny /= np.sqrt(over)
    nz = np.sqrt(np.maximum(0.02, 1.0 - np.minimum(q, 0.98)))
    dx, dy = s["dir"]
    lx, ly, lz = dx * 0.80, dy * 0.80, 0.60
    ndl = nx * lx + ny * ly + nz * lz
    u = np.clip((ndl + 0.30) / 1.22, 0, 1)
    u = u * u * (3 - 2 * u)
    side = nx * dx + ny * dy
    edge = (1.0 - nz) ** 2
    hx, hy, hz = lx, ly, lz + 1.0
    hl = math.sqrt(hx * hx + hy * hy + hz * hz)
    ndh = np.clip((nx * hx + ny * hy + nz * hz) / hl, 0, 1)
    sp = ndh ** 4
    sp = sp * sp; sp = sp * sp                       # ^16
    spec = gl * (sp * 0.55 + 0.45 * sp * sp * sp)
    rim = np.clip(side, 0, 1) * edge * 0.55
    back = np.clip(-side, 0, 1) * edge * 0.30        # a cool kiss of light on the shadow edge
    key = s.get("key", s["rim"])
    amb = s.get("amb", (0.40, 0.38, 0.46))
    ks = float(s.get("key_a", 0.86))
    al = f[:, :, 3].astype(np.float32)
    for ch, i in ((2, 0), (1, 1), (0, 2)):           # r g b
        kc = 0.45 + 0.55 * key[i]
        cool = (0.40, 0.52, 0.85)[i]
        lit = amb[i] + ks * kc * u
        v = f[:, :, ch].astype(np.float32) * lit + al * (spec * kc * 0.8 + (rim * key[i] + back * cool) * 0.35)
        f[:, :, ch] = np.minimum(v, al).astype(np.uint8)
    fig.mark_dirty()


# ------------------------------------------------------------------ plates: things painted and lit once
_PLATES = {}


class Plate:
    def __init__(self, surf, x, y, k):
        self.surf, self.x, self.y, self.k = surf, x, y, k

    def paint(self, c, dx=0.0, dy=0.0, alpha=1.0):
        c.save()
        c.translate(self.x + dx, self.y + dy); c.scale(1 / self.k, 1 / self.k)
        c.set_source_surface(self.surf, 0, 0)
        c.get_source().set_filter(cairo.FILTER_BILINEAR)
        if alpha >= 0.999:
            c.paint()
        else:
            c.paint_with_alpha(alpha)
        c.restore()


def plate(key, x, y, w, h, k, draw, light, post=None, lw=2.0):
    """draw(pen) in world units inside the box x, y, w, h (k pixels per unit), lit once, kept for the whole film"""
    pl = _PLATES.get(key)
    if pl is None:
        W_, H_ = int(w * k), int(h * k)
        a, b = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_), cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_)
        ca, cb = cairo.Context(a), cairo.Context(b)
        for c in (ca, cb):
            c.scale(k, k); c.translate(-x, -y)
        draw(Pen(ca, cb, lw=lw))
        if light is not None:
            shade(a, b, light)
        if post is not None:
            a.flush()
            post(np.ndarray((H_, W_, 4), np.uint8, a.get_data(), strides=(a.get_stride(), 4, 1)), x, y, k)
            a.mark_dirty()
        pl = _PLATES[key] = Plate(a, x, y, k)
    return pl


# ------------------------------------------------------------------ wardrobe
class Outfit:
    def __init__(self, top="shirt", col=(0.9, 0.9, 0.88), legs=(0.16, 0.18, 0.25), shoes=(0.12, 0.08, 0.06), hair=None,
                 hair_col=(0.22, 0.14, 0.09), tie=None, stripes=None, skirt=False, vest=None, coat=False, cuffs=None,
                 collar=None, braces=None, gloss=0.03, ribbon=None):
        self.__dict__.update(locals()); del self.__dict__["self"]

    def but(self, **kw):
        d = dict(self.__dict__)
        d.update({k: tuple(v) if isinstance(v, list) else v for k, v in kw.items()})
        return Outfit(**d)


WARDROBE = {
    "boss": Outfit("jacket", (0.085, 0.072, 0.076), (0.078, 0.066, 0.070), (0.05, 0.035, 0.03), tie=(0.035, 0.03, 0.035),
                   stripes=(0.80, 0.66, 0.52), vest=(0.13, 0.11, 0.115), gloss=0.10),
    "young_boss": Outfit("shirt", (0.90, 0.87, 0.80), (0.20, 0.17, 0.16), (0.16, 0.09, 0.05), vest=(0.26, 0.19, 0.15),
                         hair="short", hair_col=(0.16, 0.10, 0.07)),
    "office": Outfit("shirt", (0.80, 0.86, 0.93), (0.15, 0.17, 0.23), (0.08, 0.06, 0.05), tie=(0.52, 0.10, 0.12), hair="parted",
                     hair_col=(0.17, 0.11, 0.08), braces=(0.10, 0.11, 0.16)),
    "suit": Outfit("jacket", (0.25, 0.28, 0.35), (0.22, 0.25, 0.32), (0.08, 0.05, 0.04), tie=(0.55, 0.13, 0.13), hair="parted",
                   hair_col=(0.20, 0.13, 0.09), gloss=0.05),
    "cardigan": Outfit("jacket", (0.50, 0.34, 0.18), (0.27, 0.22, 0.19), (0.20, 0.11, 0.06), hair="short",
                       hair_col=(0.36, 0.22, 0.12)),
    "worker": Outfit("shirt", (0.24, 0.36, 0.50), (0.19, 0.21, 0.29), (0.24, 0.14, 0.07), hair="short",
                     hair_col=(0.14, 0.09, 0.07), braces=(0.34, 0.20, 0.10)),
    "flannel": Outfit("shirt", (0.56, 0.17, 0.13), (0.19, 0.23, 0.34), (0.25, 0.15, 0.08), hair="curly",
                      hair_col=(0.30, 0.17, 0.09), stripes=(0.10, 0.06, 0.08)),
    "coat": Outfit("jacket", (0.34, 0.25, 0.17), (0.17, 0.16, 0.18), (0.08, 0.06, 0.05), hair="parted", coat=True,
                   hair_col=(0.24, 0.15, 0.09)),
    "dress": Outfit("shirt", (0.55, 0.13, 0.20), (0.86, 0.74, 0.62), (0.30, 0.06, 0.08), hair="long",
                    hair_col=(0.30, 0.15, 0.08), skirt=True),
    "blouse": Outfit("shirt", (0.46, 0.60, 0.70), (0.80, 0.68, 0.57), (0.20, 0.10, 0.08), hair="bun", skirt=(0.16, 0.30, 0.33),
                     hair_col=(0.22, 0.13, 0.08)),
    "tee": Outfit("shirt", (0.93, 0.80, 0.42), (0.22, 0.32, 0.52), (0.85, 0.84, 0.80), stripes=(0.70, 0.18, 0.14), hair="tuft",
                  hair_col=(0.34, 0.20, 0.10)),
    "hoodie": Outfit("shirt", (0.22, 0.46, 0.50), (0.22, 0.25, 0.36), (0.88, 0.86, 0.82), hair="curly",
                     hair_col=(0.18, 0.11, 0.07), collar=(0.18, 0.38, 0.42)),
    "red_dress": Outfit("shirt", (0.72, 0.15, 0.14), (0.88, 0.84, 0.78), (0.34, 0.08, 0.07), hair="pony", skirt=True,
                        hair_col=(0.40, 0.21, 0.10), collar=(0.95, 0.92, 0.85), ribbon=(0.98, 0.82, 0.40)),
    "blue_dress": Outfit("shirt", (0.25, 0.40, 0.68), (0.90, 0.87, 0.82), (0.16, 0.12, 0.14), hair="pony", skirt=True,
                         hair_col=(0.20, 0.12, 0.08), collar=(0.95, 0.93, 0.88), ribbon=(0.86, 0.22, 0.20)),
    "yellow": Outfit("shirt", (0.93, 0.70, 0.24), (0.90, 0.86, 0.78), (0.45, 0.16, 0.10), hair="bob", skirt=(0.30, 0.42, 0.36),
                     hair_col=(0.55, 0.30, 0.12), collar=(0.96, 0.93, 0.86)),
    "old_man": Outfit("jacket", (0.36, 0.33, 0.27), (0.24, 0.22, 0.21), (0.16, 0.10, 0.06), hair="old",
                      hair_col=(0.80, 0.79, 0.77)),
    "old_woman": Outfit("shirt", (0.50, 0.40, 0.56), (0.84, 0.74, 0.66), (0.20, 0.12, 0.12), hair="bun", skirt=(0.32, 0.27, 0.40),
                        hair_col=(0.84, 0.83, 0.82), collar=(0.94, 0.91, 0.86)),
}
MEN, WOMEN = ("office", "cardigan", "worker", "flannel", "suit", "coat"), ("dress", "blouse")
BOYS, GIRLS = ("tee", "hoodie"), ("red_dress", "blue_dress", "yellow")
HER = ("girl", "daughter", "mom", "mother", "wife", "woman", "grandma", "sister", "ruby", "emma", "her", "lady", "nurse", "she")


def outfit_for(actor_id, kind, look_name, spec=None, seed=0):
    """what this person wears: "outfit" in the script, else picked from who they are; the same id in a film always
    gets the same clothes"""
    if spec in WARDROBE:
        return WARDROBE[spec]
    if look_name.startswith("grandpa"):
        return WARDROBE["boss"]
    if look_name == "girl":                                   # rig.LOOKS["girl"]: pigtails under a red knitted hat
        return WARDROBE["red_dress"].but(hair="pony")
    if look_name == "young_grandpa":
        return WARDROBE["young_boss"]
    nm = str(actor_id).lower()
    her = kind == "woman" or look_name == "woman" or any(nm.startswith(k) or k in nm.split("_") for k in HER)
    if kind == "old":
        return WARDROBE["old_woman" if her else "old_man"]
    pool = (GIRLS if her else BOYS) if kind == "kid" else (WOMEN if her else MEN)
    return WARDROBE[pool[(zlib.crc32(nm.encode()) + int(seed)) % len(pool)]]


# ------------------------------------------------------------------ the figure
def draw(ctx, body, p, J, look, glow, props, extra, rig):
    h = body.h
    f = p.get("f", 1)
    o = look.outfit
    kid = body.kind == "kid"
    k = body.limb_w / (0.076 * h)
    slim = 0.90 if kid else 1.0
    pen = Pen(ctx, NCTX, lw=max(1.0, h * 0.0052), line=INK)
    U = h * k
    skin, skin_far = SKIN, shade_c(SKIN, 0.78)
    top, top_far = o.col, shade_c(o.col, 0.70)
    legs, legs_far = o.legs, shade_c(o.legs, 0.70)
    jacket = o.top == "jacket"
    boss = o is WARDROBE["boss"]
    P_, C_ = J["pelvis"], J["chest"]
    T = math.hypot(C_[0] - P_[0], C_[1] - P_[1]) or 1.0
    ux, uy = (C_[0] - P_[0]) / T, (C_[1] - P_[1]) / T
    nx, ny = f * -uy, f * ux                                  # towards the face side
    seated = (max(J["l_ankle"][1], J["r_ankle"][1]) - P_[1]) < h * 0.36
    ldx, ldy = LIGHT_DIR

    def at(u, s):
        return P_[0] + ux * T * u + nx * U * s, P_[1] + uy * T * u + ny * U * s

    def lg(a, b):
        L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        return (b[0] - a[0]) / L, (b[1] - a[1]) / L, L

    def stripes(path, a, b, w, col, alpha, n=3, along=True):
        """chalk stripes (or a jumper's hoops) on a limb"""
        dx, dy, L = lg(a, b)
        pen.save(); pen.clip(path)
        if along:
            for i in range(n):
                q = (i + 0.5) / n * 2 - 1
                ox, oy = -dy * q * w * 0.46, dx * q * w * 0.46
                pen.line_(poly_path([(a[0] + ox - dx * w, a[1] + oy - dy * w), (b[0] + ox + dx * w, b[1] + oy + dy * w)], False),
                          col, max(0.7, h * 0.0021), alpha)
        else:
            step = h * 0.034
            m = int(L / step) + 3
            for i in range(-1, m):
                q = i * step
                x, y = a[0] + dx * q, a[1] + dy * q
                pen.line_(poly_path([(x + dy * w, y - dx * w), (x - dy * w, y + dx * w)], False), col, h * 0.013, alpha)
        pen.restore()

    def fold(q, a, b, w, flex, col):
        """creases on the inside of a bent knee / elbow"""
        if abs(flex) < 28:
            return
        k_ = clamp((abs(flex) - 28) / 60.0)
        d1, d2 = lg(q, a), lg(q, b)
        ix, iy = d1[0] + d2[0], d1[1] + d2[1]
        L = math.hypot(ix, iy) or 1.0
        ix, iy = ix / L, iy / L
        for j, (r, ln) in enumerate(((0.50, 0.55), (0.42, 0.40), (0.30, 0.28))):
            tx, ty = (d1 if j % 2 else d2)[:2]
            s0 = (q[0] + ix * w * r + tx * w * 0.12 * j, q[1] + iy * w * r + ty * w * 0.12 * j)
            e0 = (s0[0] - ix * w * ln + tx * w * 0.35, s0[1] - iy * w * ln + ty * w * 0.35)
            pen.line_(poly_path([s0, e0], False), (0, 0, 0), max(0.8, h * 0.0032), 0.42 * k_)
            pen.line_(poly_path([(s0[0] + h * 0.004, s0[1] + h * 0.003), (e0[0] + h * 0.004, e0[1] + h * 0.003)], False),
                      shade_c(col, 1.9), max(0.7, h * 0.0020), 0.35 * k_)

    # ---- legs
    def leg(s, col, far):
        K, A, B = J[s + "_knee"], J[s + "_ankle"], J[s + "_toe"]
        bare = bool(o.skirt)
        ws = (0.088 * U * slim, 0.066 * U * slim, 0.050 * U) if not bare else (0.064 * U, 0.050 * U, 0.036 * U)
        shoe(s, A, B, far)
        dx, dy, L = lg(K, A)
        e = (A[0] + dx * h * 0.006, A[1] + dy * h * 0.006)
        path = limb(pen, [P_, K, e], ws, col, o.gloss)
        if boss:
            stripes(taper_path(P_, K, ws[0], ws[1]), P_, K, ws[0], o.stripes, 0.20 if not far else 0.10)
            stripes(taper_path(K, e, ws[1], ws[2]), K, e, ws[1], o.stripes, 0.20 if not far else 0.10)
        if not bare:
            fold(K, P_, A, ws[1], p[s + "_knee"], col)
            # trouser hem
            pen.line_(poly_path([(e[0] - dy * ws[2] * 0.5, e[1] + dx * ws[2] * 0.5), (e[0] + dy * ws[2] * 0.5, e[1] - dx * ws[2] * 0.5)], False),
                      (0, 0, 0), h * 0.004, 0.5)
        return path

    def shoe(s, A, B, far):
        dx, dy, L = lg(A, B)
        m = body.foot * (1.0 if kid else 1.18)
        # sole side = away from the knee
        K = J[s + "_knee"]
        px, py = -dy, dx
        if (K[0] - A[0]) * px + (K[1] - A[1]) * py > 0:
            px, py = -px, -py
        a = body.ankle_h * (1.0 if kid else 1.12)

        def q(x, y):
            return A[0] + dx * m * x + px * a * y, A[1] + dy * m * x + py * a * y
        col = shade_c(o.shoes, 0.75) if far else o.shoes
        up = smooth_path([q(-0.42, 0.75), q(-0.50, 0.0), q(-0.36, -0.75), q(0.22, -0.80), q(0.70, -0.10), q(1.30, 0.12), q(1.55, 0.62),
                          q(1.45, 0.80)], k=0.55)
        pen.part(up, col, (*q(0.45, 0.35), dx, dy, m * 1.15, a * 1.25), 0.75 if not kid else 0.25)
        pen.part(poly_path([q(-0.46, 0.72), q(1.56, 0.72), q(1.52, 1.0), q(0.35, 1.0), q(0.25, 0.92), q(-0.08, 0.92), q(-0.10, 1.0), q(-0.46, 1.0)]),
                 (0.05, 0.035, 0.03) if not kid else (0.92, 0.90, 0.86), None, 0.0, lw=pen.lw * 0.5)

    # ---- skirt / jacket tails: from the waist down along the thighs
    def tails(col, reach, wide, far=False):
        th = []
        for s in ("l", "r"):
            K = J[s + "_knee"]
            th.append((P_[0] + (K[0] - P_[0]) * reach, P_[1] + (K[1] - P_[1]) * reach))
        th.sort(key=lambda q: (q[0] - P_[0]) * nx + (q[1] - P_[1]) * ny)
        b, fr = th[0], th[1]

        def out(q, sgn):
            dx, dy, L = lg(P_, q)
            ox, oy = -dy, dx
            if ox * nx + oy * ny < 0 or (abs(ox * nx + oy * ny) < 0.2 and oy > 0):
                ox, oy = -ox, -oy
            return q[0] + ox * U * wide * sgn, q[1] + oy * U * wide * sgn
        pts = [at(0.30, 0.074), out(fr, 1.0), ((fr[0] + b[0]) / 2 + (fr[0] - P_[0] + b[0] - P_[0]) * 0.03,
                                               (fr[1] + b[1]) / 2 + (fr[1] - P_[1] + b[1] - P_[1]) * 0.03), out(b, -1.0), at(0.02, -0.074), at(0.30, -0.068)]
        path = smooth_path(pts, k=0.55)
        dx, dy, L = lg(P_, ((fr[0] + b[0]) / 2, (fr[1] + b[1]) / 2))
        c0 = ((P_[0] * 0.5 + (fr[0] + b[0]) / 4), (P_[1] * 0.5 + (fr[1] + b[1]) / 4))
        pen.part(path, col, (c0[0], c0[1], dx, dy, max(L * 2, 1), U * wide * 1.35), o.gloss)
        return path, pts

    # ---- arms
    def arm(s, col, sk, far):
        S, E, Hn = J["shoulder"], J[s + "_elbow"], J[s + "_hand"]
        dx, dy, L = lg(E, Hn)
        hs = 0.034 * U * (1.12 if kid else 1.0)
        rolled = o.top == "shirt" and not kid and not o.skirt
        end = 1.0 - (hs * (1.05 if not boss else 1.9)) / L
        if rolled:
            end = 0.30
        W_ = (E[0] + (Hn[0] - E[0]) * end, E[1] + (Hn[1] - E[1]) * end)
        ws = (0.074 * U * slim, 0.060 * U * slim, 0.052 * U * slim)
        path0 = taper_path(S, E, ws[0], ws[1])
        if not far:
            pen.occlude(lambda c: (path0(c), taper_path(E, W_, ws[1], ws[2])(c)), -ldx * h * 0.022, -ldy * h * 0.022, h * 0.03, 0.34)
        # bare wrist / forearm
        w0 = (E[0] + dx * L * max(0.0, end - 0.12), E[1] + dy * L * max(0.0, end - 0.12))
        limb(pen, [w0, Hn], (0.044 * U, 0.032 * U), sk, 0.05)
        kind = (props or {}).get(s)
        if kind and s == "l":
            rig._prop(ctx, glow, body, J, f, kind, s, True, extra)
            kind = None
            hand(Hn, (dx, dy), hs, sk, "hold")
        else:
            style = "cane" if (look.cane and s == "l") else "hold" if kind else "relaxed"
            if kind in ("cigar",):
                style = "cigar"
            hand(Hn, (dx, dy), hs, sk, style, under=True)
            if kind:
                rig._prop(ctx, glow, body, J, f, kind, s, False, extra)
            hand(Hn, (dx, dy), hs, sk, style, under=False)
        if not rolled:                                         # shirt cuff
            c0 = (W_[0] - dx * hs * 0.2, W_[1] - dy * hs * 0.2)
            c1 = (W_[0] + dx * hs * 0.42, W_[1] + dy * hs * 0.42)
            if jacket:
                q = [(c0[0] - dy * ws[2] * 0.47, c0[1] + dx * ws[2] * 0.47), (c1[0] - dy * ws[2] * 0.47, c1[1] + dx * ws[2] * 0.47),
                     (c1[0] + dy * ws[2] * 0.47, c1[1] - dx * ws[2] * 0.47), (c0[0] + dy * ws[2] * 0.47, c0[1] - dx * ws[2] * 0.47)]
                pen.part(poly_path(q), shade_c((0.95, 0.93, 0.88), 0.75 if far else 1.0),
                         (c0[0], c0[1], dx, dy, L * 3, ws[2] * 0.55), 0.05, lw=pen.lw * 0.7)
        path = limb(pen, [S, E, W_], ws, col, o.gloss)
        if boss or (o.stripes and not kid):
            for (a, b, w) in ((S, E, ws[0]), (E, W_, ws[1])):
                stripes(taper_path(a, b, w, w * 0.85), a, b, w, o.stripes, (0.20 if boss else 0.5) * (0.5 if far else 1))
        elif o.stripes and kid:
            for (a, b, w) in ((S, E, ws[0]), (E, W_, ws[1])):
                stripes(taper_path(a, b, w, w * 0.85), a, b, w, o.stripes, 0.75 * (0.7 if far else 1), along=False)
        fold(E, S, Hn, ws[1], p[s + "_el"], col)
        if jacket and not far:                                 # sleeve buttons + shoulder seam
            for j in range(3):
                bx, by = W_[0] - dx * h * (0.010 + 0.011 * j) - dy * -ws[2] * 0.30, W_[1] - dy * h * (0.010 + 0.011 * j) + dx * -ws[2] * 0.30
                ctx.arc(bx, by, h * 0.0034, 0, TAU); ctx.set_source_rgb(*shade_c(col, 2.4)); ctx.fill()
        if rolled:
            pen.line_(taper_path((W_[0] - dx * h * 0.010, W_[1] - dy * h * 0.010), W_, ws[2] * 1.05, ws[2] * 1.05), (0, 0, 0), h * 0.003, 0.35)
        return path

    def hand(c0, d, s, col, style, under=None):
        """a hand with fingers. under=True paints the part behind what it holds, False the fingers in front"""
        dx, dy = d
        ex, ey = f * dy, -f * dx                               # thumb side: up / front

        def q(a, b):
            return c0[0] + (dx * a + ex * b) * s, c0[1] + (dy * a + ey * b) * s

        def finger(a, b, m, w, g=0.05):
            limb(pen, [q(*a), q(*m), q(*b)], (w * s, w * s * 0.95, w * s * 0.82), col, g)
        lw0, pen.lw = pen.lw, pen.lw * 0.75
        palm = smooth_path([q(-0.75, 0.52), q(0.1, 0.72), q(0.62, 0.55), q(0.70, -0.45), q(0.15, -0.72), q(-0.75, -0.50)], k=0.6)
        fr = (*q(0, 0), dx, dy, s * 1.3, s * 0.95)
        if style in ("hold", "cane"):
            if under is not False:
                pen.part(palm, col, fr, 0.05)
                finger((-0.2, 0.55), (0.62, 0.82), (0.25, 0.92), 0.46)
            if under is not True:
                for i in range(4):
                    b = 0.50 - i * 0.36
                    finger((0.55, b), (0.12, b - 0.10), (0.86, b - 0.06), 0.40)
        elif style == "cigar":
            if under is not False:
                pen.part(palm, col, fr, 0.05)
                finger((0.35, -0.40), (0.35, -0.95), (0.80, -0.78), 0.40)
                finger((0.40, -0.10), (0.62, -0.62), (0.98, -0.42), 0.40)
            if under is not True:
                finger((0.45, 0.34), (1.45, 0.62), (1.05, 0.40), 0.42)
                finger((0.45, 0.02), (1.40, 0.18), (1.05, 0.02), 0.42)
                finger((-0.25, 0.42), (0.75, 0.98), (0.25, 0.86), 0.44)
        else:                                                  # relaxed: fingers softly curled
            if under is not True:
                for i in range(4):
                    b = -0.42 + i * 0.29
                    ln = (1.25, 1.45, 1.52, 1.38)[i]
                    finger((0.45, b), (ln, b * 0.75 - 0.42 + 0.06 * i), (0.98, b * 0.92), 0.37)
                pen.part(palm, col, fr, 0.05, outline=False)
                finger((-0.20, 0.45), (0.95, 0.72), (0.40, 0.88), 0.40)
        pen.lw = lw0

    # ---- torso
    def torso():
        wide = 1.0 if not kid else 0.92
        if o.skirt:
            wide *= 0.92
        jw = 1.10 if jacket else 1.0
        pts = [at(-0.10, 0.070 * wide), at(0.14, 0.080 * wide * jw), at(0.42, 0.080 * wide * jw), at(0.70, 0.086 * wide * jw),
               at(0.90, 0.066 * wide), at(1.03, 0.022), at(1.03, -0.026), at(0.94, -0.060 * wide), at(0.68, -0.078 * wide * jw),
               at(0.38, -0.066 * wide * jw), at(0.12, -0.066 * wide), at(-0.10, -0.068 * wide)]
        path = smooth_path(pts, k=0.62)
        fr = (*at(0.5, 0.002), ux, uy, T * 1.25, U * 0.098)
        pen.part(path, top, fr, o.gloss)
        pen.save(); pen.clip(path)
        lite, dark = shade_c(top, 1.9), shade_c(top, 0.45)
        if o.stripes and not kid:
            for i in range(7):
                s0 = -0.075 + i * 0.024
                pen.line_(smooth_path([at(-0.1, s0 * 0.92), at(0.4, s0), at(0.75, s0 * 1.1), at(1.05, s0 * 0.7)], False), o.stripes,
                          max(0.7, h * (0.0021 if boss else 0.006)), 0.20 if boss else 0.55)
            if not boss:                                       # flannel check
                for i in range(8):
                    u = 0.02 + i * 0.13
                    pen.line_(poly_path([at(u, -0.12), at(u, 0.12)], False), o.stripes, h * 0.006, 0.45)
        elif o.stripes:
            for i in range(9):
                u = -0.05 + i * 0.13
                pen.line_(smooth_path([at(u + 0.02, -0.12), at(u - 0.015, 0), at(u + 0.02, 0.12)], False), o.stripes, h * 0.013, 0.80)
        if o.vest and not boss:                                # waistcoat over the shirt
            v = smooth_path([at(-0.12, 0.10), at(0.35, 0.10), at(0.62, 0.088), at(0.99, 0.012), at(0.99, -0.03), at(0.72, -0.10), at(-0.12, -0.10)], k=0.4)
            pen.part(v, o.vest, fr, 0.06, lw=pen.lw * 0.7)
            for i in range(4):
                b = at(0.06 + i * 0.13, 0.066)
                ctx.arc(b[0], b[1], h * 0.0042, 0, TAU); ctx.set_source_rgb(0.75, 0.55, 0.25); ctx.fill()
        if jacket:
            # the open front: waistcoat, shirt, tie
            op = 0.022
            pen.part(poly_path([at(0.16, 0.12), at(0.20, op + 0.022), at(0.55, op + 0.004), at(1.02, op - 0.022), at(1.05, 0.12)]),
                     o.vest or shade_c(o.col, 0.7), fr, 0.05, lw=pen.lw * 0.5)
            pen.part(poly_path([at(0.50, 0.074), at(1.03, -0.004), at(1.06, 0.10), at(0.72, 0.12)]), (0.95, 0.93, 0.89), fr, 0.04, lw=pen.lw * 0.4)
            if o.tie:
                pen.part(poly_path([at(0.97, 0.040), at(0.90, 0.062), at(0.50, 0.090), at(0.50, 0.066), at(0.90, 0.036), at(0.98, 0.022)]),
                         o.tie, fr, 0.65, lw=pen.lw * 0.4)
                pen.part(poly_path([at(1.00, 0.020), at(1.00, 0.046), at(0.92, 0.058), at(0.90, 0.030)]), shade_c(o.tie, 1.3), fr, 0.7, lw=pen.lw * 0.5)
            if boss:
                for u in (0.24, 0.34, 0.44):
                    b = at(u, 0.070)
                    ctx.arc(b[0], b[1], h * 0.0045, 0, TAU); ctx.set_source_rgb(0.20, 0.16, 0.15); ctx.fill()
                a0, a1 = at(0.36, 0.070), at(0.30, 0.026)
                mx, my = (a0[0] + a1[0]) / 2 - ux * h * 0.022, (a0[1] + a1[1]) / 2 - uy * h * 0.022
                for (w, col, al) in ((0.0068, (0.30, 0.18, 0.05), 1), (0.0042, (1.0, 0.80, 0.38), 1)):
                    ctx.move_to(*a0); ctx.curve_to(mx, my, mx, my, *a1)
                    ctx.set_dash([h * 0.006, h * 0.0035] if w < 0.005 else [])
                    ctx.set_line_width(h * w); ctx.set_source_rgba(*col, al); ctx.stroke()
                ctx.set_dash([])
            # lapel: long, peaked, satin edge
            lap = poly_path([at(1.03, -0.028), at(0.93, -0.004), at(0.80, -0.030), at(0.775, -0.006), at(0.36, 0.048), at(0.40, 0.062),
                             at(0.80, 0.036), at(1.04, 0.004)])
            pen.part(lap, shade_c(top, 1.35), (*at(0.72, 0.01), ux, uy, T, U * 0.055), 0.22, lw=pen.lw * 0.6)
            pen.line_(poly_path([at(0.80, -0.030), at(0.775, -0.006), at(0.36, 0.048)], False), lite, max(0.8, h * 0.0026), 0.75)
            # breast pocket + white square, hip pocket flap
            pen.line_(poly_path([at(0.66, -0.052), at(0.645, -0.022)], False), dark, h * 0.005, 0.9)
            if boss or o.tie:
                sq = poly_path([at(0.655, -0.050), at(0.715, -0.046), at(0.69, -0.038), at(0.73, -0.032), at(0.645, -0.024)])
                pen.part(sq, (0.96, 0.95, 0.92), None, 0.0, lw=pen.lw * 0.4)
            pen.line_(poly_path([at(0.20, -0.060), at(0.185, -0.012)], False), dark, h * 0.007, 0.8)
            pen.line_(poly_path([at(0.215, -0.060), at(0.200, -0.012)], False), lite, h * 0.002, 0.6)
        elif not kid and not o.skirt:
            for i in range(5):                                 # shirt placket
                b = at(0.10 + i * 0.18, 0.064)
                ctx.arc(b[0], b[1], h * 0.0032, 0, TAU); ctx.set_source_rgba(0, 0, 0, 0.4); ctx.fill()
            if o.tie:
                pen.part(poly_path([at(0.95, 0.030), at(0.86, 0.060), at(0.22, 0.092), at(0.16, 0.074), at(0.24, 0.060), at(0.86, 0.034)]),
                         o.tie, fr, 0.45, lw=pen.lw * 0.5)
            if o.braces:
                pen.line_(smooth_path([at(-0.1, 0.030), at(0.5, 0.030), at(0.98, 0.0)], False), o.braces, h * 0.014, 1.0)
        # cloth folds at the waist
        for i, (u, a0) in enumerate(((0.10, 0.30), (0.22, 0.24), (0.52, 0.12))):
            pen.line_(smooth_path([at(u + 0.05, -0.064), at(u, -0.030), at(u + 0.015, 0.006)], False), (0, 0, 0), h * 0.0036, a0)
        pen.restore()
        if o.top == "shirt" and not kid and not o.skirt:       # belt
            pen.part(poly_path([at(-0.02, 0.072), at(0.045, 0.074), at(0.045, -0.068), at(-0.02, -0.070)]), (0.13, 0.08, 0.05), fr, 0.4, lw=pen.lw * 0.6)
            b = at(0.012, 0.062)
            ctx.rectangle(b[0] - h * 0.006, b[1] - h * 0.007, h * 0.012, h * 0.014); ctx.set_source_rgb(0.85, 0.66, 0.32); ctx.fill()
        return path

    def collar():
        N, Hd = J["neck"], J["head"]
        m = (N[0] * 0.45 + Hd[0] * 0.55, N[1] * 0.45 + Hd[1] * 0.55)
        limb(pen, [(C_[0] - ux * h * 0.012, C_[1] - uy * h * 0.012), m], (0.056 * U, 0.052 * U), shade_c(SKIN, 0.82), 0.03)
        cc = o.collar or ((0.96, 0.95, 0.92) if jacket else shade_c(o.col, 1.12))
        if kid and o.collar is None:
            pen.part(taper_path(at(1.02, 0.026), at(1.02, -0.026), 0.022 * U, 0.022 * U), shade_c(o.stripes or o.col, 1.0), None, 0.02, lw=pen.lw * 0.6)
            return
        pen.part(poly_path([at(1.14, 0.022), at(1.05, 0.050), at(0.90, 0.052), at(0.98, 0.012), at(1.05, -0.034), at(1.15, -0.030)]), cc,
                 (*at(1.03, 0.0), ux, uy, T * 0.5, U * 0.06), 0.04, lw=pen.lw * 0.6)
        if jacket:
            pen.part(smooth_path([at(1.10, -0.036), at(1.06, -0.004), at(0.98, 0.006), at(0.96, -0.030), at(1.02, -0.050)], k=0.5), shade_c(top, 1.25),
                     (*at(1.0, -0.02), ux, uy, T, U * 0.05), 0.12, lw=pen.lw * 0.7)

    # ================================================================ paint order: far side, body, head, near side
    arm("l", top_far, skin_far, True)
    leg("l", legs_far, True)
    if look.cane and not seated:
        rig._cane(ctx, glow, body, J, f, extra)
    if o.skirt:
        leg("r", legs, False)
        tails(top if o.skirt is True else o.skirt, 0.86, 0.058)
    elif jacket and o.coat:
        tails(shade_c(top, 0.92), 0.95, 0.056)
    torso()
    if jacket and not o.coat and not seated:
        tails(top, 0.36, 0.050)
    collar()
    head(pen, body, J, f, look, extra, glow, rig, o)
    if not o.skirt:
        leg("r", legs, False)
    if look.cane and seated:
        rig._cane(ctx, glow, body, J, f, dict(extra, cane_front=True))
        dx, dy, L = lg(J["l_elbow"], J["l_hand"])
        hand(J["l_hand"], (dx, dy), 0.034 * U, skin_far, "cane", under=False)
    hook = extra.get("before_near_arm")
    if hook:
        ctx.push_group()                                       # the chair's arm: keeps its own light
        hook(ctx)
        grp = ctx.pop_group()
        ctx.set_source(grp); ctx.paint()
        if NCTX is not None:
            NCTX.save(); NCTX.set_matrix(ctx.get_matrix())
            NCTX.set_source_rgb(0.5, 0.5, 0.0); NCTX.mask(grp); NCTX.restore()
    arm("r", top, skin, False)
    if boss:
        rig._bling(ctx, glow, body, J, body.limb_w * 0.80)


LIGHT_DIR = (-0.62, -0.78)


# ------------------------------------------------------------------ head
def head(pen, body, J, f, look, extra, glow, rig, o):
    ctx = pen.c
    hx, hy = J["head"]
    r = body.head_r
    kid = body.kind == "kid"
    a = J["head_a"] * D2R
    ldx, ldy = LIGHT_DIR
    pen.occlude(ell_path(hx, hy, r * 0.96, r * 0.96), -ldx * r * 0.20, r * 0.30, r * 0.16, 0.30)
    pen.save()
    pen.local(hx, hy, a * f, f, 1.0)
    lw0, pen.lw = pen.lw, max(1.0, r * 0.050)

    if o.hair in ("pony", "long", "bun"):                      # what hangs behind the head
        hair_back(pen, r, o)
    # skull, brow, nose, lips, chin in one line
    hp = [(0.02, -1.0), (0.62, -0.79), (0.94, -0.34), (0.955, -0.10), (1.13, 0.13), (1.07, 0.22), (0.97, 0.26), (0.985, 0.40), (0.95, 0.55),
          (0.80, 0.84), (0.42, 0.99), (-0.10, 0.985), (-0.62, 0.78), (-0.95, 0.32), (-0.99, -0.20), (-0.72, -0.70)]
    if kid:
        hp[4:7] = [(1.08, 0.12), (1.03, 0.20), (0.96, 0.24)]
    skull = smooth_path([(x * r, y * r) for x, y in hp], k=0.92)
    pen.part(skull, SKIN, (0, 0, 1, 0, r * 1.06, r * 1.06), 0.06)
    # warm cheek
    c = pen.c
    g = cairo.RadialGradient(r * 0.52, r * 0.30, 0, r * 0.52, r * 0.30, r * 0.34)
    b = 0.42 if kid or o.skirt else 0.18
    g.add_color_stop_rgba(0, 0.92, 0.42, 0.32, b); g.add_color_stop_rgba(1, 0.92, 0.42, 0.32, 0)
    c.save(); c.set_operator(cairo.OPERATOR_ATOP); c.set_source(g); c.arc(r * 0.52, r * 0.30, r * 0.34, 0, TAU); c.fill(); c.restore()
    # ear
    pen.part(smooth_path([(-0.22 * r, -0.12 * r), (-0.02 * r, -0.10 * r), (0.02 * r, 0.10 * r), (-0.08 * r, 0.32 * r), (-0.20 * r, 0.26 * r), (-0.28 * r, 0.06 * r)], k=0.7),
             shade_c(SKIN, 0.97), (-0.12 * r, 0.08 * r, 1, 0, r * 0.18, r * 0.26), 0.05, lw=pen.lw * 0.65)
    pen.line_(smooth_path([(-0.16 * r, -0.02 * r), (-0.06 * r, 0.02 * r), (-0.10 * r, 0.18 * r)], False), (0.45, 0.24, 0.17), r * 0.035, 0.7)
    pen.restore()
    if look.beard:
        pen.save(); pen.local(hx, hy, a * f, f, 1.0)
        beard(pen, r, max(extra.get("face", {}).get("open", 0) if isinstance(extra.get("face"), dict) else 0, float(extra.get("talk", 0.0))))
        pen.restore()
    rig._face2(ctx, body, J, f, look, dict(extra, eye_k=1.45 if kid else 1.25), pen.lw)
    pen.save(); pen.local(hx, hy, a * f, f, 1.0)
    if look.cap:
        if not look.beard:
            hair_front(pen, r, "sides", o.hair_col)
        cap(pen, r)
    elif look.hat:
        pass
    elif o.hair:
        hair_front(pen, r, o.hair, o.hair_col, o)
    if look.shades:
        shades(pen, r, glow, J, f, a)
    pen.restore()
    if look.hat:
        rig._hat(ctx, body, J, f, look.hat, pen.lw)
    pen.lw = lw0


def strands(pen, lines, col, w, a):
    for q in lines:
        pen.line_(smooth_path(q, False), col, w, a)


def hair_back(pen, r, o):
    col = o.hair_col
    if o.hair == "pony":
        pts = [(-0.82, -0.50), (-1.30, -0.48), (-1.62, 0.02), (-1.52, 0.72), (-1.36, 0.98), (-1.24, 0.52), (-1.10, 0.10), (-0.80, -0.12)]
        pen.part(smooth_path([(x * r, y * r) for x, y in pts], k=0.85), col, (-1.3 * r, 0.2 * r, 0, 1, r * 1.2, r * 0.36), 0.45)
        strands(pen, [[(-1.05 * r, -0.35 * r), (-1.42 * r, 0.05 * r), (-1.40 * r, 0.80 * r)], [(-1.0 * r, -0.2 * r), (-1.26 * r, 0.1 * r), (-1.30 * r, 0.6 * r)]],
                shade_c(col, 0.5), r * 0.035, 0.7)
        if o.ribbon:
            for s in (-1, 1):
                pen.part(smooth_path([(-0.90 * r, -0.38 * r), (-1.02 * r + s * 0.05 * r, -0.38 * r + s * 0.34 * r), (-1.22 * r, -0.38 * r + s * 0.22 * r)], k=0.7), o.ribbon,
                         (-1.05 * r, -0.38 * r + s * 0.15 * r, 1, 0, r * 0.3, r * 0.3), 0.3, lw=pen.lw * 0.7)
    elif o.hair == "long":
        pts = [(-0.55, -0.72), (-1.06, -0.40), (-1.24, 0.30), (-1.30, 1.10), (-1.05, 1.62), (-0.60, 1.55), (-0.30, 1.10), (-0.10, 0.40)]
        pen.part(smooth_path([(x * r, y * r) for x, y in pts], k=0.85), col, (-0.8 * r, 0.5 * r, 0, 1, r * 1.8, r * 0.62), 0.45)
        strands(pen, [[(-0.9 * r, -0.2 * r), (-1.02 * r, 0.6 * r), (-0.92 * r, 1.4 * r)], [(-0.7 * r, 0.1 * r), (-0.76 * r, 0.8 * r), (-0.66 * r, 1.4 * r)]],
                shade_c(col, 0.5), r * 0.04, 0.6)
    elif o.hair == "bun":
        pen.part(ell_path(-0.98 * r, -0.52 * r, 0.40 * r, 0.40 * r), col, (-0.98 * r, -0.52 * r, 1, 0, 0.42 * r, 0.42 * r), 0.45)
        strands(pen, [[(-1.25 * r, -0.62 * r), (-0.98 * r, -0.36 * r), (-0.74 * r, -0.62 * r)]], shade_c(col, 0.5), r * 0.04, 0.6)


def hair_front(pen, r, style, col, o=None):
    top = [(0.86, -0.46), (0.80, -0.86), (0.36, -1.17), (-0.25, -1.17), (-0.80, -0.88), (-1.09, -0.30), (-1.03, 0.30)]
    low = {"short": [(-0.80, 0.56), (-0.44, 0.46), (-0.32, 0.02), (-0.10, -0.24), (0.04, 0.02), (0.14, -0.34), (0.48, -0.54)],
           "parted": [(-0.80, 0.54), (-0.44, 0.44), (-0.32, 0.02), (-0.10, -0.20), (0.03, 0.10), (0.12, -0.40), (0.55, -0.50)],
           "tuft": [(-0.74, 0.50), (-0.40, 0.34), (-0.30, 0.0), (-0.08, -0.24), (0.10, -0.22), (0.30, -0.40), (0.50, -0.30), (0.66, -0.50)],
           "curly": [(-0.74, 0.52), (-0.40, 0.36), (-0.30, 0.0), (-0.08, -0.22), (0.14, -0.26), (0.40, -0.42), (0.66, -0.40)],
           "pony": [(-0.70, 0.36), (-0.40, 0.10), (-0.24, -0.20), (0.10, -0.26), (0.46, -0.26), (0.74, -0.22)],
           "long": [(-0.72, 0.80), (-0.36, 0.60), (-0.26, -0.02), (0.05, -0.36), (0.40, -0.46), (0.72, -0.34)],
           "bun": [(-0.72, 0.40), (-0.42, 0.12), (-0.26, -0.18), (0.08, -0.42), (0.50, -0.50), (0.74, -0.46)],
           "bob": [(-1.02, 0.80), (-0.60, 0.92), (-0.14, 0.74), (-0.10, 0.20), (0.06, -0.20), (0.44, -0.24), (0.78, -0.20)],
           "old": [(-0.80, 0.56), (-0.46, 0.46), (-0.32, 0.02), (-0.24, -0.30)],
           "sides": [(-0.80, 0.56), (-0.46, 0.48), (-0.32, 0.02), (-0.10, -0.10), (0.02, 0.20), (0.10, -0.20)]}
    if style == "old":                                          # bald on top, white at the sides
        top = [(-0.40, -0.52), (-0.86, -0.62), (-1.08, -0.20), (-1.04, 0.30)]
    elif style == "sides":
        top = [(0.10, -0.40), (-0.70, -0.40), (-1.05, -0.20), (-1.04, 0.30)]
    elif style == "tuft":
        top = [(0.86, -0.46), (0.98, -0.92), (0.74, -1.04), (0.58, -1.34), (0.26, -1.14), (-0.02, -1.30), (-0.34, -1.12), (-0.80, -0.90), (-1.08, -0.30), (-1.0, 0.28)]
    elif style == "parted":
        top = [(0.90, -0.44), (1.02, -0.84), (0.62, -1.22), (0.02, -1.20), (-0.36, -1.12), (-0.84, -0.86), (-1.08, -0.30), (-1.03, 0.30)]
    elif style == "bob":
        top = [(0.90, -0.40), (0.80, -0.90), (0.34, -1.18), (-0.28, -1.17), (-0.86, -0.90), (-1.18, -0.20), (-1.20, 0.45)]
    pts = [(x * r, y * r) for x, y in top + low.get(style, low["short"])]
    path = smooth_path(pts, k=0.85)
    pen.part(path, col, (-0.08 * r, -0.10 * r, 1, 0, r * 1.14, r * 1.14), 0.45, lw=pen.lw * 0.9)
    if style == "curly":
        for i in range(11):
            an = math.pi * (0.92 + 1.02 * i / 10.0)
            x, y = math.cos(an) * r * 0.98 - 0.05 * r, math.sin(an) * r * 1.0 - 0.02 * r
            q = r * (0.22 + 0.05 * (i % 3))
            pen.part(ell_path(x, y, q, q), col, (x, y, 1, 0, q, q), 0.4, lw=pen.lw * 0.6)
        return
    pen.save(); pen.clip(path)
    dk, hi = shade_c(col, 0.50), shade_c(col, 1.9)
    x0 = 0.55 if style != "parted" else 0.15
    for i in range(7):
        u = i / 6.0
        q = [((x0 - 0.2 * u) * r, (-1.10 + 0.05 * u) * r), ((-0.30 - 0.42 * u) * r, (-0.98 + 0.62 * u) * r), ((-0.62 - 0.30 * u) * r, (0.50 - 0.1 * u) * r)]
        pen.line_(smooth_path(q, False), dk if i % 2 == 0 else hi, r * (0.035 if i % 2 == 0 else 0.022), 0.55 if i % 2 == 0 else 0.40)
    if style in ("parted", "bob", "long", "bun", "pony"):
        for i in range(4):
            u = i / 3.0
            pen.line_(smooth_path([(0.10 * r, (-1.16 + 0.06 * u) * r), ((0.52 + 0.1 * u) * r, (-0.98 + 0.22 * u) * r), ((0.86) * r, (-0.55 + 0.12 * u) * r)], False),
                      dk if i % 2 else hi, r * 0.028, 0.5)
    pen.restore()


def beard(pen, r, op=0.0):
    """a groomed salt-and-pepper beard: dark at the lips, silver at the chin, hair by hair"""
    dn = r * 0.10 * clamp(op)
    out = [(-0.20, -0.06), (-0.06, 0.16), (0.20, 0.34), (0.50, 0.30), (0.72, 0.24), (0.98, 0.26), (1.06, 0.44), (1.04, 0.74), (0.92, 1.04), (0.60, 1.26),
           (0.24, 1.18), (-0.10, 0.90), (-0.24, 0.46)]
    pts = [(x * r, y * r + (dn if y > 0.6 else 0)) for x, y in out]
    path = smooth_path(pts, k=0.8)
    g = cairo.LinearGradient(0, r * 0.15, 0, r * 1.22 + dn)
    g.add_color_stop_rgb(0, 0.30, 0.27, 0.26); g.add_color_stop_rgb(0.30, 0.52, 0.49, 0.47); g.add_color_stop_rgb(0.70, 0.86, 0.84, 0.81)
    g.add_color_stop_rgb(1, 0.95, 0.94, 0.92)
    pen.part(path, g, (0.36 * r, 0.62 * r, 1, 0, r * 0.95, r * 0.72), 0.10, lw=pen.lw * 0.55)
    pen.save(); pen.clip(path)
    for i in range(34):
        u = rand(i, 3.0)
        x0 = (-0.22 + 1.26 * i / 33.0) * r
        y0 = (0.10 + 0.28 * min(1, i / 9.0) + 0.10 * u) * r
        ln = (0.45 + 0.40 * rand(i, 5.0)) * r
        bend = (0.16 - 0.10 * i / 33.0) * r
        dark = i % 3 == 0
        pen.line_(smooth_path([(x0, y0), (x0 + bend * 0.5, y0 + ln * 0.5 + dn * 0.5), (x0 + bend * 0.9, y0 + ln + dn)], False),
                  (0.16, 0.14, 0.14) if dark else (1, 0.99, 0.96), r * (0.020 if dark else 0.024), 0.50 if dark else 0.55)
    pen.restore()
    # moustache
    ms = [(0.44, 0.40), (0.60, 0.24), (0.84, 0.19), (1.06, 0.27), (1.10, 0.40), (0.92, 0.37), (0.72, 0.41), (0.54, 0.52)]
    pen.part(smooth_path([(x * r, y * r) for x, y in ms], k=0.8), (0.34, 0.31, 0.30), (0.78 * r, 0.34 * r, 1, 0, r * 0.42, r * 0.17), 0.12, lw=pen.lw * 0.5)
    for i in range(7):
        x0 = (1.0 - 0.07 * i) * r
        pen.line_(smooth_path([(x0, (0.24 + 0.004 * i) * r), (x0 - 0.10 * r, 0.32 * r), (x0 - 0.16 * r, 0.42 * r)], False), (0.86, 0.84, 0.82), r * 0.018, 0.55)


def cap(pen, r):
    """black tweed flat cap: a full crown that folds over the brim, panel seams, a stitched button and peak"""
    brim = smooth_path([(0.52 * r, -0.44 * r), (1.05 * r, -0.50 * r), (1.46 * r, -0.30 * r), (1.55 * r, -0.17 * r), (1.30 * r, -0.13 * r), (0.90 * r, -0.17 * r), (0.50 * r, -0.20 * r)], k=0.8)
    pen.part(brim, (0.10, 0.088, 0.090), (1.0 * r, -0.10 * r, 1, 0, r * 0.95, r * 0.42), 0.18)
    crown = smooth_path([(-1.06 * r, -0.10 * r), (-1.20 * r, -0.52 * r), (-0.92 * r, -1.02 * r), (-0.30 * r, -1.30 * r), (0.40 * r, -1.25 * r), (0.98 * r, -0.92 * r),
                         (1.26 * r, -0.50 * r), (1.16 * r, -0.34 * r), (0.60 * r, -0.30 * r), (-0.20 * r, -0.16 * r), (-0.70 * r, -0.05 * r)], k=0.85)
    pen.part(crown, (0.125, 0.108, 0.108), (0.02 * r, -0.50 * r, 1, 0, r * 1.22, r * 0.84), 0.12)
    pen.save(); pen.clip(crown)
    step = r * 0.115                                            # herringbone
    for i in range(-11, 13):
        x = i * step
        z = [(x + (step * 0.5 if j % 2 else 0) - 0.10 * r * math.sin(j * 0.33), -1.36 * r + j * r * 0.075) for j in range(18)]
        pen.line_(poly_path(z, False), (0.80, 0.66, 0.54), max(0.6, r * 0.016), 0.17)
    for q in ([(0.02, -1.29), (-0.42, -0.90), (-0.62, -0.10)], [(0.02, -1.29), (0.40, -0.86), (0.52, -0.28)], [(0.02, -1.29), (0.80, -1.0), (1.20, -0.48)]):
        pen.line_(smooth_path([(x * r, y * r) for x, y in q], False), (0, 0, 0), r * 0.040, 0.65)
        pen.line_(smooth_path([(x * r + r * 0.025, y * r) for x, y in q], False), (0.75, 0.60, 0.48), r * 0.014, 0.40)
    pen.restore()
    pen.line_(smooth_path([(1.44 * r, -0.265 * r), (1.0 * r, -0.44 * r), (0.62 * r, -0.36 * r)], False), (0.80, 0.62, 0.46), r * 0.018, 0.5)
    pen.part(ell_path(0.02 * r, -1.29 * r, 0.12 * r, 0.055 * r), (0.15, 0.13, 0.13), (0.02 * r, -1.28 * r, 1, 0, 0.12 * r, 0.06 * r), 0.2, lw=pen.lw * 0.6)


def shades(pen, r, glow, J, f, a):
    c = pen.c
    fr = (0.022, 0.020, 0.024)
    pen.line_(poly_path([(0.44 * r, -0.12 * r), (-0.10 * r, -0.10 * r)], False), fr, r * 0.105, 1.0)
    lens = smooth_path([(0.38 * r, -0.21 * r), (0.72 * r, -0.235 * r), (1.02 * r, -0.21 * r), (1.09 * r, -0.10 * r), (1.02 * r, 0.09 * r), (0.80 * r, 0.20 * r), (0.54 * r, 0.16 * r), (0.40 * r, 0.0)], k=0.85)
    g = cairo.LinearGradient(0.4 * r, -0.2 * r, 0.95 * r, 0.22 * r)
    g.add_color_stop_rgb(0, 0.015, 0.012, 0.016); g.add_color_stop_rgb(0.65, 0.05, 0.035, 0.04); g.add_color_stop_rgb(1, 0.26, 0.14, 0.09)
    pen.part(lens, g, (0.72 * r, -0.02 * r, 1, 0, r * 0.9, r * 0.6), 0.5, lw=r * 0.045)
    pen.line_(smooth_path([(0.34 * r, -0.20 * r), (0.72 * r, -0.250 * r), (1.08 * r, -0.21 * r)], False), fr, r * 0.10, 1.0)
    # the lamp and the window in the glass
    c.save(); c.new_path(); lens(c); c.clip()
    for (x, w, al) in ((0.60, 0.10, 0.80), (0.75, 0.045, 0.55)):
        c.move_to((x + 0.12) * r, -0.26 * r); c.line_to((x + 0.12 + w) * r, -0.26 * r); c.line_to((x - 0.08 + w) * r, 0.24 * r); c.line_to((x - 0.08) * r, 0.24 * r)
        c.close_path()
        lg = cairo.LinearGradient(0, -0.24 * r, 0, 0.22 * r)
        lg.add_color_stop_rgba(0, 1.0, 0.90, 0.76, al); lg.add_color_stop_rgba(1, 1.0, 0.62, 0.32, al * 0.12)
        c.set_source(lg); c.fill()
    c.restore()
