"""Front-facing narrator grandpa (chibi cartoon style) with expressions, drawn with cairo.

Look: big head, short body; grey hair swept back with a bald forehead, big pink ears,
large round glasses, heavy grey brows, big pink nose, white handlebar moustache,
white collar + dark red tie, olive cardigan over a vest, brown suspenders,
brown corduroy trousers, brown boots, bold dark outlines.

draw_front_grandpa(ctx, cx, floor_y, t, face, glow=None)
face_state(t, amp, gesture, mood, prev_mood, mood_t, look_panel, seed) -> face dict
"""
import math
import cairo

INK = (0.22, 0.15, 0.13)
SKIN = (0.96, 0.82, 0.70)
SKIN_SH = (0.86, 0.66, 0.55)
PINK = (0.95, 0.62, 0.60)
HAIR = (0.80, 0.80, 0.79)
HAIR_SH = (0.62, 0.62, 0.62)
MOUST = (0.95, 0.94, 0.92)
OLIVE = (0.40, 0.40, 0.25)
OLIVE_HI = (0.50, 0.50, 0.33)
VEST = (0.33, 0.33, 0.21)
BROWN = (0.36, 0.23, 0.17)
TROUSER = (0.52, 0.40, 0.32)
TROUSER_SH = (0.42, 0.31, 0.25)
BOOT = (0.30, 0.17, 0.13)
TIE = (0.45, 0.18, 0.18)
WHITE = (0.97, 0.97, 0.96)
CHAIR = (0.22, 0.24, 0.29)
CHAIR_HI = (0.29, 0.31, 0.37)
WOOD = (0.30, 0.21, 0.14)
GLASS = (0.30, 0.27, 0.27)
LW = 4.5

MOODS = {
    #             smile  brow   lid
    "neutral":   (0.15, 0.0, 0.08),
    "warm":      (0.6, 0.25, 0.08),
    "smile":     (1.0, 0.5, 0.15),
    "nostalgic": (0.3, 0.35, 0.2),
    "sad":       (-0.8, -1.0, 0.42),
    "regret":    (-0.5, -1.0, 0.36),
    "thinking":  (0.0, 0.6, 0.1),
}

def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)

def blink_amount(t, seed=0):
    period = 3.3
    k = math.floor((t + seed * 0.7) / period)
    off = (math.sin(k * 12.9898 + seed) * 43758.5453) % 1.0
    tb = k * period + 0.4 + off * 2.2 - seed * 0.7
    d = abs(t - tb)
    return max(0.0, 1 - d / 0.08) if d < 0.08 else 0.0

def face_state(t, amp, gesture, mood="neutral", prev_mood=None, mood_t=1.0, look_panel=0.0, seed=0):
    s, b, l = MOODS.get(mood, MOODS["neutral"])
    if prev_mood and mood_t < 1:
        ps, pb, pl = MOODS.get(prev_mood, MOODS["neutral"])
        k = ease(mood_t)
        s, b, l = ps + (s - ps) * k, pb + (b - pb) * k, pl + (l - pl) * k
    talk = min(1.0, amp)
    return dict(
        mouth=talk,
        mouth_w=0.85 + 0.25 * math.sin(t * 7.3) * talk,
        smile=s,
        brow=b + 0.25 * talk * math.sin(t * 2.1),
        lid=max(l, blink_amount(t, seed)),
        gx=0.45 * look_panel + 0.12 * math.sin(t * 0.37),
        gy=-0.8 * look_panel + 0.05 * math.sin(t * 0.53),
        tilt=3.0 * math.sin(t * 0.45) + 3.5 * talk * math.sin(t * 1.9) + 5 * look_panel,
        nod=3 * talk * math.sin(t * 5.1),
        gesture=gesture,
        breath=math.sin(t * 1.25),
    )

# ---------------------------------------------------------------- helpers
def _ell(ctx, x, y, rx, ry):
    ctx.new_sub_path()
    ctx.save(); ctx.translate(x, y); ctx.scale(max(rx, 0.01), max(ry, 0.01)); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()

def _rounded(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()

def _fs(ctx, col, lw=LW, src=None):
    """fill the current path (colour or pattern), outline it in ink, clear the path"""
    if src is not None:
        ctx.set_source(src)
    else:
        ctx.set_source_rgb(*col)
    ctx.fill_preserve()
    ctx.set_source_rgb(*INK); ctx.set_line_width(lw); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()

def _fill(ctx, col, a=1.0):
    ctx.set_source_rgba(*col, a); ctx.fill()

def _vgrad(y0, y1, c0, c1):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *c0); g.add_color_stop_rgb(1, *c1)
    return g

def _line(ctx, p0, p1, w, col=INK, a=1.0):
    ctx.new_path()
    ctx.set_source_rgba(*col, a); ctx.set_line_width(w); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(*p0); ctx.line_to(*p1); ctx.stroke()

def _arm(ctx, p0, p1, w, col):
    ctx.new_path(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgb(*INK); ctx.set_line_width(w + LW * 2)
    ctx.move_to(*p0); ctx.line_to(*p1); ctx.stroke()
    ctx.set_source_rgb(*col); ctx.set_line_width(w)
    ctx.move_to(*p0); ctx.line_to(*p1); ctx.stroke()

def _hand(ctx, x, y, up=False):
    d = -1 if up else 1
    # fingers first (outlined), palm over them
    for k in range(4):
        fx = x - 18 + k * 12
        ctx.new_path()
        _rounded(ctx, fx - 6, y + (4 if d > 0 else -36), 12, 32, 6); _fs(ctx, SKIN, 3)
    ctx.new_path(); _ell(ctx, x, y, 30, 25); _fs(ctx, SKIN)
    ctx.new_path(); _rounded(ctx, x - 30, y - 38 if d > 0 else y + 18, 60, 18, 8); _fs(ctx, PINK, 3)   # cuff

# ---------------------------------------------------------------- armchair
def armchair_front(ctx, cx, seat_y, floor_y):
    ctx.new_path(); _rounded(ctx, cx - 210, seat_y - 360, 420, 400, 70)
    _fs(ctx, None, LW, _vgrad(seat_y - 360, seat_y, CHAIR_HI, CHAIR))
    for i in range(3):
        for j in range(2):
            ctx.new_path(); _ell(ctx, cx - 100 + i * 100, seat_y - 280 + j * 100, 6, 6); _fill(ctx, (0, 0, 0), 0.25)
    for lx in (cx - 190, cx + 176):
        ctx.new_path(); ctx.rectangle(lx, seat_y + 60, 14, floor_y - seat_y - 60); _fs(ctx, WOOD, 3)
    ctx.new_path(); _rounded(ctx, cx - 205, seat_y - 14, 410, 84, 28)
    _fs(ctx, None, LW, _vgrad(seat_y - 14, seat_y + 70, CHAIR_HI, CHAIR))

def armrests(ctx, cx, seat_y):
    for sx in (-1, 1):
        x = cx + sx * 228
        ctx.new_path(); _rounded(ctx, x - 46, seat_y - 130, 92, 205, 36)
        _fs(ctx, None, LW, _vgrad(seat_y - 130, seat_y + 70, CHAIR_HI, CHAIR))

# ---------------------------------------------------------------- body
def draw_front_grandpa(ctx, cx, floor_y, t, face, glow=None):
    br = face["breath"]
    seat_y = floor_y - 125
    hip_y = seat_y - 4
    sh_y = hip_y - 150 + br * 2
    head_y = sh_y - 105 + face["nod"]
    armchair_front(ctx, cx, seat_y, floor_y)
    if glow:
        lr, lg, lb = glow
        for w_, a in ((70, 0.035), (40, 0.05)):
            ctx.new_path(); _ell(ctx, cx, head_y, 150 + w_ * 0.5, 150 + w_ * 0.5); _fill(ctx, (lr, lg, lb), a)
    # legs: knees toward us, short shins, boots
    for sx in (-1, 1):
        kx = cx + sx * 58
        ctx.new_path(); ctx.move_to(kx - 48, hip_y); ctx.line_to(kx + 48, hip_y)
        ctx.line_to(kx + 44, floor_y - 36); ctx.line_to(kx - 44, floor_y - 36); ctx.close_path()
        _fs(ctx, TROUSER)
        for k in range(-3, 4):   # corduroy ribs
            _line(ctx, (kx + k * 11, hip_y + 40), (kx + k * 10.5, floor_y - 42), 2, TROUSER_SH)
        ctx.new_path(); _ell(ctx, kx, hip_y + 12, 54, 40); _fs(ctx, TROUSER)
        ctx.new_path(); _rounded(ctx, kx - 44, floor_y - 46, 88, 18, 6); _fs(ctx, BOOT, 3)
        ctx.new_path(); ctx.move_to(kx - 46, floor_y - 30)
        ctx.curve_to(kx - 52, floor_y + 2, kx + 40, floor_y + 6, kx + 54, floor_y - 6)
        ctx.line_to(kx + 46, floor_y - 30); ctx.close_path(); _fs(ctx, BOOT)
        _line(ctx, (kx - 8, floor_y - 26), (kx + 8, floor_y - 18), 2, WHITE, 0.6)
        _line(ctx, (kx + 8, floor_y - 26), (kx - 8, floor_y - 18), 2, WHITE, 0.6)
    # torso: cardigan with round belly
    ctx.new_path()
    ctx.move_to(cx - 100, sh_y + 6)
    ctx.curve_to(cx - 128, sh_y + 60, cx - 132, hip_y - 30, cx - 104, hip_y + 18)
    ctx.line_to(cx + 104, hip_y + 18)
    ctx.curve_to(cx + 132, hip_y - 30, cx + 128, sh_y + 60, cx + 100, sh_y + 6)
    ctx.curve_to(cx + 60, sh_y - 20, cx - 60, sh_y - 20, cx - 100, sh_y + 6)
    ctx.close_path(); _fs(ctx, None, LW, _vgrad(sh_y - 20, hip_y + 18, OLIVE_HI, OLIVE))
    # vest
    ctx.new_path()
    ctx.move_to(cx - 48, sh_y - 4); ctx.line_to(cx, sh_y + 60); ctx.line_to(cx + 48, sh_y - 4)
    ctx.line_to(cx + 52, hip_y + 4); ctx.line_to(cx - 52, hip_y + 4); ctx.close_path(); _fs(ctx, VEST, 3)
    for i in range(3):
        ctx.new_path(); _ell(ctx, cx, sh_y + 80 + i * 28, 5, 5); _fs(ctx, BROWN, 2)
    # shirt + tie + collar
    ctx.new_path(); ctx.move_to(cx - 36, sh_y - 10); ctx.line_to(cx, sh_y + 50); ctx.line_to(cx + 36, sh_y - 10); ctx.close_path(); _fs(ctx, WHITE, 3)
    ctx.new_path(); ctx.move_to(cx - 10, sh_y + 4); ctx.line_to(cx + 10, sh_y + 4); ctx.line_to(cx + 14, sh_y + 48)
    ctx.line_to(cx, sh_y + 60); ctx.line_to(cx - 14, sh_y + 48); ctx.close_path(); _fs(ctx, TIE, 3)
    for k in range(3):
        _line(ctx, (cx - 9, sh_y + 16 + k * 13), (cx + 9, sh_y + 24 + k * 13), 2, (0.78, 0.55, 0.5))
    for sx in (-1, 1):
        ctx.new_path(); ctx.move_to(cx, sh_y + 4); ctx.line_to(cx + sx * 40, sh_y - 14); ctx.line_to(cx + sx * 30, sh_y + 18); ctx.close_path(); _fs(ctx, WHITE, 3)
    # suspenders + buckle
    for sx in (-1, 1):
        ctx.new_path(); ctx.rectangle(cx + sx * 64 - 8, sh_y + 8, 16, hip_y - sh_y + 6); _fs(ctx, BROWN, 3)
    ctx.new_path(); _ell(ctx, cx, hip_y + 2, 20, 14); _fs(ctx, (0.85, 0.65, 0.3), 3)
    ctx.new_path(); _ell(ctx, cx, hip_y + 2, 8, 5); _fs(ctx, (0.65, 0.45, 0.2), 2)
    # arms + hands on the armrests (right one lifts to gesture)
    g = face["gesture"]
    lsh, lel, lha = (cx - 104, sh_y + 30), (cx - 150, sh_y + 105), (cx - 200, hip_y - 108)
    rsh = (cx + 104, sh_y + 30)
    rel = (cx + 150 + 10 * g, sh_y + 105 - 20 * g)
    rha = (cx + 200 - 30 * g + 6 * math.sin(t * 3.1) * g, hip_y - 108 - 185 * g)
    armrests(ctx, cx, seat_y)
    for sh, el, ha in ((lsh, lel, lha), (rsh, rel, rha)):
        _arm(ctx, sh, el, 54, OLIVE); _arm(ctx, el, ha, 50, OLIVE)
        ctx.new_path(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_source_rgb(*OLIVE); ctx.set_line_width(54)
        ctx.move_to(*sh); ctx.line_to(*el); ctx.stroke()
    _hand(ctx, lha[0], lha[1] + 34)
    _hand(ctx, rha[0], rha[1] + (34 if g < 0.5 else -30), up=g >= 0.5)
    draw_head(ctx, cx, head_y, t, face)

# ---------------------------------------------------------------- head
def draw_head(ctx, cx, cy, t, f):
    RX, RY = 128, 138
    ctx.save()
    piv = cy + RY * 0.8
    ctx.translate(cx, piv); ctx.rotate(math.radians(f["tilt"])); ctx.translate(-cx, -piv)
    # back hair (horseshoe behind the head)
    ctx.new_path()
    ctx.move_to(cx - RX * 0.98, cy + RY * 0.1)
    ctx.curve_to(cx - RX * 1.14, cy - RY * 0.55, cx - RX * 0.75, cy - RY * 1.14, cx, cy - RY * 1.12)
    ctx.curve_to(cx + RX * 0.75, cy - RY * 1.14, cx + RX * 1.14, cy - RY * 0.55, cx + RX * 0.98, cy + RY * 0.1)
    ctx.close_path(); _fs(ctx, HAIR)
    # ears
    for sx in (-1, 1):
        ctx.new_path(); _ell(ctx, cx + sx * RX * 0.98, cy + RY * 0.12, RX * 0.24, RY * 0.27); _fs(ctx, PINK)
        ctx.new_path()
        if sx < 0:
            ctx.arc(cx - RX * 0.99, cy + RY * 0.14, RX * 0.12, math.pi * 0.6, math.pi * 1.5)
        else:
            ctx.arc(cx + RX * 0.99, cy + RY * 0.14, RX * 0.12, -math.pi * 0.5, math.pi * 0.4)
        ctx.set_source_rgb(*INK); ctx.set_line_width(3); ctx.stroke()
    # face shape
    ctx.new_path()
    ctx.move_to(cx, cy - RY * 0.92)
    ctx.curve_to(cx + RX * 0.78, cy - RY * 0.92, cx + RX * 0.96, cy - RY * 0.4, cx + RX * 0.95, cy + RY * 0.25)
    ctx.curve_to(cx + RX * 0.93, cy + RY * 0.75, cx + RX * 0.5, cy + RY * 0.95, cx, cy + RY * 0.95)
    ctx.curve_to(cx - RX * 0.5, cy + RY * 0.95, cx - RX * 0.93, cy + RY * 0.75, cx - RX * 0.95, cy + RY * 0.25)
    ctx.curve_to(cx - RX * 0.96, cy - RY * 0.4, cx - RX * 0.78, cy - RY * 0.92, cx, cy - RY * 0.92)
    ctx.close_path()
    g = cairo.RadialGradient(cx - RX * 0.2, cy - RY * 0.35, RX * 0.1, cx, cy, RX * 1.1)
    g.add_color_stop_rgb(0, 1.0, 0.88, 0.78); g.add_color_stop_rgb(0.75, *SKIN); g.add_color_stop_rgb(1, *SKIN_SH)
    _fs(ctx, None, LW, g)
    # side hair swept back, bald forehead between
    for sx in (-1, 1):
        ctx.new_path()
        ctx.move_to(cx + sx * RX * 0.93, cy - RY * 0.02)
        ctx.curve_to(cx + sx * RX * 0.99, cy - RY * 0.6, cx + sx * RX * 0.6, cy - RY * 1.04, cx + sx * RX * 0.05, cy - RY * 1.1)
        ctx.curve_to(cx + sx * RX * 0.4, cy - RY * 0.9, cx + sx * RX * 0.72, cy - RY * 0.55, cx + sx * RX * 0.78, cy - RY * 0.02)
        ctx.close_path(); _fs(ctx, HAIR, 3.5)
        for k in range(3):
            ctx.new_path()
            ctx.move_to(cx + sx * RX * (0.88 - k * 0.03), cy - RY * (0.15 + k * 0.12))
            ctx.curve_to(cx + sx * RX * 0.86, cy - RY * 0.6, cx + sx * RX * 0.55, cy - RY * 0.92, cx + sx * RX * 0.2, cy - RY * 1.02)
            ctx.set_source_rgb(*HAIR_SH); ctx.set_line_width(2); ctx.stroke()
    # forehead wrinkles
    wk = 1 + max(0, -f["brow"]) * 0.6
    for k in range(4):
        y = cy - RY * (0.62 - k * 0.07) - f["brow"] * 5
        w = RX * (0.42 - k * 0.04)
        ctx.new_path(); ctx.move_to(cx - w, y); ctx.curve_to(cx - w * 0.3, y - 5 * wk, cx + w * 0.3, y - 5 * wk, cx + w, y)
        ctx.set_source_rgba(*INK, 0.45); ctx.set_line_width(2.4); ctx.stroke()
    # cheeks
    for sx in (-1, 1):
        ctx.new_path(); _ell(ctx, cx + sx * RX * 0.62, cy + RY * 0.38 - max(0, f["smile"]) * 6, RX * 0.17, RY * 0.11)
        _fill(ctx, PINK, 0.55 + 0.2 * max(0, f["smile"]))
    # eyes
    ey = cy - RY * 0.04
    for sx in (-1, 1):
        ex = cx + sx * RX * 0.36
        ctx.new_path(); _ell(ctx, ex, ey, RX * 0.13, RY * 0.13); _fill(ctx, (1, 1, 1))
        px, py = ex + f["gx"] * RX * 0.05, ey + f["gy"] * RY * 0.045
        ctx.new_path(); _ell(ctx, px, py, RX * 0.085, RY * 0.095); _fill(ctx, (0.24, 0.15, 0.13))
        ctx.new_path(); _ell(ctx, px - RX * 0.03, py - RY * 0.035, RX * 0.025, RX * 0.025); _fill(ctx, (1, 1, 1))
        # heavy upper lid (sad: droops toward the nose)
        lid = f["lid"]
        top = ey - RY * 0.14
        h = RY * 0.27 * lid
        di = max(0, -f["smile"]) * 0.35
        hl = h * (1 + (di if sx > 0 else 0)); hr = h * (1 + (di if sx < 0 else 0))
        ctx.new_path()
        ctx.move_to(ex - RX * 0.15, top); ctx.line_to(ex + RX * 0.15, top)
        ctx.line_to(ex + RX * 0.15, top + hr); ctx.line_to(ex - RX * 0.15, top + hl); ctx.close_path()
        _fill(ctx, SKIN)
        _line(ctx, (ex - RX * 0.14, top + hl + 1), (ex + RX * 0.14, top + hr + 1), 4)
        cr = max(0, f["smile"]) * 6
        ctx.new_path()
        ctx.move_to(ex - RX * 0.13, ey + RY * 0.16 - cr); ctx.curve_to(ex - RX * 0.04, ey + RY * 0.21, ex + RX * 0.04, ey + RY * 0.21, ex + RX * 0.13, ey + RY * 0.16 - cr)
        ctx.set_source_rgba(*INK, 0.5); ctx.set_line_width(2.2); ctx.stroke()
    # big round glasses
    for sx in (-1, 1):
        gx = cx + sx * RX * 0.38
        ctx.new_path(); ctx.arc(gx, ey + 2, RX * 0.27, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 0.1); ctx.fill_preserve()
        ctx.set_source_rgb(*GLASS); ctx.set_line_width(7); ctx.stroke()
        ctx.new_path(); ctx.arc(gx, ey + 2, RX * 0.21, math.pi * 1.15, math.pi * 1.45)
        ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(3); ctx.stroke()
        _line(ctx, (cx + sx * RX * 0.65, ey - 4), (cx + sx * RX * 0.93, ey - 10), 6, GLASS)
    ctx.new_path(); ctx.move_to(cx - RX * 0.11, ey - 2); ctx.curve_to(cx - RX * 0.04, ey - 10, cx + RX * 0.04, ey - 10, cx + RX * 0.11, ey - 2)
    ctx.set_source_rgb(*GLASS); ctx.set_line_width(6); ctx.stroke()
    # heavy grey brows
    b = f["brow"]
    for sx in (-1, 1):
        inner_lift = max(0, -b) * RY * 0.13
        outer_drop = max(0, -b) * RY * 0.04
        raise_ = max(0, b) * RY * 0.07
        ix, ox = cx + sx * RX * 0.12, cx + sx * RX * 0.6
        iy = ey - RY * 0.36 - inner_lift - raise_ * 0.6
        oy = ey - RY * 0.32 + outer_drop - raise_
        mx, my = (ix + ox) / 2, min(iy, oy) - RY * 0.05 - raise_ * 0.5
        ctx.new_path()
        ctx.move_to(ix, iy + 9); ctx.curve_to(mx, my + 4, mx, my + 4, ox, oy + 7)
        ctx.curve_to(ox + sx * 5, oy - 12, mx, my - 20, ix, iy - 10)
        ctx.close_path(); _fs(ctx, HAIR, 3.5)
    # big round pink nose
    ng = cairo.RadialGradient(cx - RX * 0.06, cy + RY * 0.14, 2, cx, cy + RY * 0.2, RX * 0.2)
    ng.add_color_stop_rgb(0, 1, 0.78, 0.76); ng.add_color_stop_rgb(1, 0.92, 0.55, 0.55)
    ctx.new_path(); _ell(ctx, cx, cy + RY * 0.2, RX * 0.19, RY * 0.15); _fs(ctx, None, LW, ng)
    ctx.new_path(); _ell(ctx, cx - RX * 0.06, cy + RY * 0.15, RX * 0.05, RY * 0.03); _fill(ctx, (1, 1, 1), 0.6)
    # mouth under the moustache
    my = cy + RY * 0.55
    mo = f["mouth"]
    mw = RX * 0.2 * f["mouth_w"] * (1 + 0.2 * f["smile"])
    if mo > 0.06:
        mh = RY * (0.05 + 0.2 * mo)
        ctx.new_path(); _ell(ctx, cx, my + mh * 0.5, mw, mh); _fs(ctx, (0.35, 0.13, 0.12), 3.5)
        ctx.new_path(); _ell(ctx, cx, my + mh * 1.05, mw * 0.6, mh * 0.35); _fill(ctx, (0.85, 0.42, 0.42))
    else:
        c = f["smile"] * RY * 0.1
        ctx.new_path(); ctx.move_to(cx - mw, my - c * 0.4); ctx.curve_to(cx - mw * 0.4, my + c, cx + mw * 0.4, my + c, cx + mw, my - c * 0.4)
        ctx.set_source_rgb(*INK); ctx.set_line_width(4); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    # white handlebar moustache (lifts with smile/talk, droops when sad)
    lift = f["smile"] * 6 + mo * 6
    for sx in (-1, 1):
        ctx.new_path()
        ctx.move_to(cx, cy + RY * 0.33)
        ctx.curve_to(cx + sx * RX * 0.2, cy + RY * 0.28, cx + sx * RX * 0.42, cy + RY * 0.36 - lift, cx + sx * RX * 0.56, cy + RY * 0.3 - lift * 1.6)
        ctx.curve_to(cx + sx * RX * 0.62, cy + RY * 0.44 - lift, cx + sx * RX * 0.45, cy + RY * 0.56 - lift * 0.5, cx + sx * RX * 0.28, cy + RY * 0.51 - lift * 0.4)
        ctx.curve_to(cx + sx * RX * 0.14, cy + RY * 0.49, cx + sx * RX * 0.05, cy + RY * 0.47, cx, cy + RY * 0.45)
        ctx.close_path(); _fs(ctx, MOUST, 3.5)
        for k in range(3):
            _line(ctx, (cx + sx * RX * (0.08 + k * 0.11), cy + RY * 0.38), (cx + sx * RX * (0.14 + k * 0.11), cy + RY * 0.46 - lift * 0.3), 1.8, HAIR_SH, 0.8)
    ctx.restore()
