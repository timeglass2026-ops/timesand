"""TimeGlass METAPHOR videos: no narrator, ~25-35 s, music only (owner 2026-11-29 21:56: "not only ladders, many
metaphors, spectacular, the numbers and the DIFFERENCE clearly visible").

One visual metaphor per video, defined once at the top level of the script as "metaphor":
  {"kind": "jars" | "snowball" | "towers" | "buckets" | "calendar" | "lanterns" | "marbles",
   "items": [{"label": "INVESTED IT", "to": 243994, "curve": "compound", "color": "gold", "hero": true}, ...],
   "prefix": "$", "suffix": "", "rate": 0.07, "months": 360,          # compound curve (monthly saving)
   "clock": {"label": "AGE", "from": 25, "to": 55},                    # ticker at the top while it grows
   "note": "EXAMPLE: 7% A YEAR, NOT PROMISED"}                         # small print on every scene
item curves: linear (from -> to), compound (monthly saving with interest, ends exactly at "to"),
             zero (stays at "from", usually 0: the money leaks away; "spent" = how much went through),
             drain (from -> to, falling: marbles left, sand left)

Scene types (the metaphor is copied into each):
  m_world {"p": [a, b], "title": [..], "caption": [{"text", "at", "accent"}]}   the metaphor grows from a to b
  m_diff  {"a": 2, "b": 1, "diff_label": "THE DIFFERENCE"}                         bars + the difference, huge
  m_end   {"punch": [..], "slogan": [..]}                                       final state, lit, slogan
(plus "big" and "define" from allegory.py)
"""
import math, random
import cairo

W, H = 1080, 1920
F = dict(display="Anton", label="Bebas Neue", serif="DM Serif Display", body="Poppins")   # set per video (typo.py)
GOLD = (1.0, 0.74, 0.25)
COLS = {"gold": GOLD, "red": (0.96, 0.34, 0.32), "blue": (0.50, 0.78, 1.0), "grey": (0.78, 0.78, 0.84),
        "green": (0.42, 0.92, 0.55), "white": (0.96, 0.95, 0.92)}
INK = (0.03, 0.02, 0.05)
KINDS = ("jars", "snowball", "towers", "buckets", "calendar", "lanterns", "marbles")


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(x):
    x = clamp(x); return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3


def back_out(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ------------------------------------------------------------------ numbers
def val(m, it, p):
    fr, to, c = float(it.get("from", 0)), float(it.get("to", 0)), it.get("curve", "linear")
    if c == "zero":
        return fr
    if c == "compound":
        n = float(m.get("months", 360)); r = float(m.get("rate", 0.07)) / 12
        return to * ((1 + r) ** (p * n) - 1) / ((1 + r) ** n - 1)
    return fr + (to - fr) * p


def vmax(m):
    return max([max(float(i.get("to", 0)), float(i.get("from", 0))) for i in m["items"]] + [1.0])


def fmt(m, v, it=None):
    it = it or {}
    pre = it.get("prefix", m.get("prefix", "")); suf = it.get("suffix", m.get("suffix", ""))
    d = it.get("decimals", m.get("decimals", 0))
    s = ("{:,.%df}" % d).format(v) if d else "{:,}".format(int(round(v)))
    return pre + s + suf


def col(it):
    return COLS.get(it.get("color", "gold" if it.get("hero") else "grey"), GOLD)


# ------------------------------------------------------------------ type
def font(ctx, fam, size, bold=False):
    ctx.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text(ctx, s, cx, y, size, c, alpha=1.0, fam=None, maxw=980, outline=True, glow=False, anchor="c"):
    fam = fam or F["display"]
    font(ctx, fam, size); tw = ctx.text_extents(s).x_advance
    if tw > maxw:
        size *= maxw / tw; font(ctx, fam, size); tw = ctx.text_extents(s).x_advance
    x = cx - tw / 2 if anchor == "c" else cx if anchor == "l" else cx - tw
    if glow:
        for r, a in ((size * 0.5, 0.06), (size * 0.25, 0.12)):
            ctx.move_to(x, y); ctx.text_path(s); ctx.set_source_rgba(*c, a * alpha); ctx.set_line_width(r)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    if outline:
        ctx.move_to(x, y + size * 0.06); ctx.text_path(s); ctx.set_source_rgba(0, 0, 0, 0.45 * alpha); ctx.fill()
        ctx.move_to(x, y); ctx.text_path(s); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(size * 0.12); ctx.set_source_rgba(*INK, 0.9 * alpha); ctx.stroke()
    ctx.move_to(x, y); ctx.text_path(s); ctx.set_source_rgba(*c, alpha); ctx.fill()
    return tw, size


def pill(ctx, s, cx, cy, size, bg, fg=INK, alpha=1.0):
    font(ctx, F["label"], size); e = ctx.text_extents(s)
    w, h = e.x_advance + size * 0.9, size * 1.35
    rr(ctx, cx - w / 2, cy - h / 2, w, h, h / 2); ctx.set_source_rgba(*bg, 0.95 * alpha); ctx.fill()
    ctx.move_to(cx - e.x_advance / 2, cy + size * 0.36); ctx.set_source_rgba(*fg, alpha); ctx.show_text(s)


def rr(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def glow(ctx, x, y, r, c, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *c, a); g.add_color_stop_rgba(1, *c, 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()


def coin(ctx, x, y, r, c=GOLD, a=1.0, tilt=0.42):
    ctx.save(); ctx.translate(x, y); ctx.scale(1, tilt)
    ctx.arc(0, 4 / tilt * 0.4, r, 0, 2 * math.pi); ctx.set_source_rgba(c[0] * 0.55, c[1] * 0.45, c[2] * 0.2, a); ctx.fill()
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    g = cairo.LinearGradient(-r, -r, r, r)
    g.add_color_stop_rgba(0, min(1, c[0] * 1.1), min(1, c[1] * 1.15), min(1, c[2] * 1.4 + 0.2), a)
    g.add_color_stop_rgba(1, c[0] * 0.75, c[1] * 0.6, c[2] * 0.3, a)
    ctx.set_source(g); ctx.fill()
    ctx.arc(0, 0, r * 0.7, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 0.85, 0.35 * a); ctx.set_line_width(2 / tilt * 0.5); ctx.stroke()
    ctx.restore()


# ------------------------------------------------------------------ backdrop
def backdrop(ctx, gt, kind, lit=0.0):
    top, bot = (0.07, 0.04, 0.13), (0.36, 0.13, 0.24)
    if kind == "snowball": top, bot = (0.05, 0.06, 0.16), (0.24, 0.20, 0.38)
    if kind == "lanterns": top, bot = (0.04, 0.03, 0.10), (0.20, 0.08, 0.20)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot); ctx.set_source(g); ctx.paint()
    rnd = random.Random(7)
    for _ in range(140):                                     # stars that twinkle
        x, y, s = rnd.random() * W, rnd.random() * H * 0.6, rnd.random()
        a = 0.25 + 0.55 * (0.5 + 0.5 * math.sin(gt * (1 + s * 2) + s * 40))
        ctx.set_source_rgba(1, 0.95, 0.85, a * (0.35 + 0.65 * s)); ctx.arc(x, y, 1 + 1.6 * s, 0, 2 * math.pi); ctx.fill()
    glow(ctx, W / 2, H * 0.78, 900, (1.0, 0.55, 0.30), 0.22 + 0.25 * lit)


def floor(ctx, y=1380, c=(0.10, 0.05, 0.10)):
    g = cairo.LinearGradient(0, y, 0, H)
    g.add_color_stop_rgba(0, *c, 0.96); g.add_color_stop_rgba(1, 0.02, 0.01, 0.03, 1)
    ctx.set_source(g); ctx.rectangle(0, y, W, H - y); ctx.fill()
    ctx.set_source_rgba(1, 0.75, 0.45, 0.35); ctx.set_line_width(3); ctx.move_to(0, y); ctx.line_to(W, y); ctx.stroke()


def xs(n):
    return {1: [W / 2], 2: [290, 790], 3: [190, 540, 890]}.get(n) or [W * (i + 1) / (n + 1) for i in range(n)]


def counter(ctx, m, it, v, x, y, size=78, alpha=1.0):
    c = col(it)
    pill(ctx, it["label"], x, y - size * 0.95, 34, c, alpha=alpha)
    text(ctx, fmt(m, v, it), x, y + size * 0.55, size, (1, 1, 1) if not it.get("hero") else (1.0, 0.88, 0.45),
         alpha, maxw=W / (len(m["items"]) + 0.4), glow=bool(it.get("hero")))


# ------------------------------------------------------------------ kinds
def k_jars(ctx, m, p, t, gt, lit):
    """glass jars: coins rain in; the spender's jar has a hole and they fall straight through; the hero overflows"""
    floor(ctx, 1380)
    its = m["items"]; X = xs(len(its)); mx = vmax(m)
    jw, jh, by = 290, 600, 1360
    for it, x in zip(its, X):
        v = val(m, it, p); lvl = clamp(v / mx)
        c = col(it)
        if it.get("hero"): glow(ctx, x, by - jh * lvl * 0.5, 420, c, 0.18 + 0.3 * lit + 0.12 * lvl)
        # contents: stacked coins, packed bottom-up
        rows = int(lvl * 32)
        ctx.save(); rr(ctx, x - jw / 2 + 12, by - jh + 30, jw - 24, jh - 42, 40); ctx.clip()
        for r in range(rows):
            y = by - 26 - r * 17.5
            for k in range(6):
                cx = x - jw / 2 + 40 + k * 43 + (12 if r % 2 else 0) + 3 * math.sin(r * 3.1 + k)
                coin(ctx, cx, y, 26, c if it.get("hero") else (0.95, 0.78, 0.35))
        if rows and lvl > 0:                                 # sparkling surface
            sy = by - 26 - rows * 17.5
            for k in range(6):
                a = 0.5 + 0.5 * math.sin(gt * 7 + k * 2.3 + x)
                glow(ctx, x - 90 + k * 36, sy + 6, 14, (1, 1, 0.8), 0.5 * a)
        ctx.restore()
        # falling coins: into every jar while it grows; through the spender's jar
        flow = it.get("curve") == "zero" or (0 < p < 1)
        if flow and t > 0:
            for k in range(5):
                ph = (gt * 1.1 + k / 5 + x * 0.001) % 1.0
                yy = 120 + ph * (by - jh + 40 - 120)
                coin(ctx, x - 40 + 20 * k, yy, 20, (0.98, 0.82, 0.38), 0.9)
            if it.get("curve") == "zero":
                for k in range(4):
                    ph = (gt * 1.3 + k / 4) % 1.0
                    coin(ctx, x - 20 + 14 * k, by + 10 + ph * 420, 18, (0.98, 0.6, 0.3), 1 - ph)
        # glass
        rr(ctx, x - jw / 2, by - jh, jw, jh, 46)
        ctx.set_source_rgba(0.85, 0.92, 1.0, 0.08); ctx.fill_preserve()
        ctx.set_source_rgba(0.9, 0.95, 1.0, 0.65); ctx.set_line_width(7); ctx.stroke()
        ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(10); ctx.move_to(x - jw / 2 + 28, by - jh + 70); ctx.line_to(x - jw / 2 + 28, by - 90); ctx.stroke()
        rr(ctx, x - jw / 2 - 12, by - jh - 34, jw + 24, 40, 12); ctx.set_source_rgba(*c, 0.95); ctx.fill()
        if it.get("curve") == "zero":                         # the hole
            ctx.set_source_rgba(0, 0, 0, 1); ctx.arc(x, by - 4, 30, 0, 2 * math.pi); ctx.fill()
        counter(ctx, m, it, val(m, it, p), x, 1560)
        if it.get("spent"):
            text(ctx, "SPENT " + fmt(m, float(it["spent"]) * p, it), x, 1700, 34, COLS["red"], fam=F["label"], outline=False)


def k_snowball(ctx, m, p, t, gt, lit):
    """three slopes: the hero's snowball rolls and grows faster and faster; the saver's grows steadily; the
    spender's melts into a puddle"""
    its = m["items"]; mx = vmax(m); n = len(its)
    for k in range(120):                                      # snowfall
        x = (k * 97.3 + gt * (20 + k % 7 * 6)) % W; y = (k * 211.7 + gt * (60 + k % 5 * 20)) % H
        ctx.set_source_rgba(1, 1, 1, 0.5); ctx.arc(x, y, 1.5 + k % 3, 0, 2 * math.pi); ctx.fill()
    lane_h = 1250 / n
    for i, it in enumerate(its):
        y0 = 520 + i * lane_h + lane_h * 0.62
        sl = 0.16
        ctx.move_to(0, y0 - 60); ctx.line_to(W, y0 - 60 + W * sl); ctx.line_to(W, y0 + 200); ctx.line_to(0, y0 + 200); ctx.close_path()
        g = cairo.LinearGradient(0, y0 - 60, 0, y0 + 200)
        g.add_color_stop_rgb(0, 0.86, 0.90, 1.0); g.add_color_stop_rgb(1, 0.45, 0.50, 0.75)
        ctx.set_source(g); ctx.fill()
        v = val(m, it, p); f = clamp(v / mx)
        x = 140 + 760 * ease(p) if it.get("curve") != "zero" else 140 + 300 * ease(p)
        gy = y0 - 60 + x * sl
        r = 26 + 150 * math.sqrt(f) if it.get("curve") != "zero" else 60 * (1 - ease(p)) + 4
        c = col(it)
        if it.get("hero"): glow(ctx, x, gy - r, r * 2.6, c, 0.25 + 0.3 * lit)
        if it.get("curve") == "zero":                        # melting: puddle grows as the ball shrinks
            ctx.save(); ctx.translate(x, gy + 6); ctx.scale(1, 0.22)
            ctx.arc(0, 0, 40 + 120 * ease(p), 0, 2 * math.pi); ctx.set_source_rgba(0.6, 0.75, 1.0, 0.55); ctx.fill(); ctx.restore()
        ang = (x - 140) / max(r, 10)
        ctx.save(); ctx.translate(x, gy - r * 0.92)
        g = cairo.RadialGradient(-r * 0.35, -r * 0.4, r * 0.1, 0, 0, r)
        g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(0.7, 0.85, 0.9, 1.0); g.add_color_stop_rgb(1, 0.55, 0.62, 0.9)
        ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.set_source(g); ctx.fill()
        if it.get("hero"):
            ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.set_source_rgba(*c, 0.9); ctx.set_line_width(6); ctx.stroke()
        for k in range(5):                                    # rolling marks
            a = ang + k * 1.256
            ctx.arc(math.cos(a) * r * 0.6, math.sin(a) * r * 0.6, max(2, r * 0.07), 0, 2 * math.pi)
            ctx.set_source_rgba(0.55, 0.62, 0.9, 0.55); ctx.fill()
        ctx.restore()
        # label + live number on the left of the lane
        pill(ctx, it["label"], 220, y0 - 215, 40, c)
        text(ctx, fmt(m, v, it), 210 + 520, y0 - 190, 88, (1.0, 0.88, 0.45) if it.get("hero") else (1, 1, 1), maxw=560, glow=bool(it.get("hero")))


def k_towers(ctx, m, p, t, gt, lit):
    """coin towers growing side by side like a skyline; the hero's tower shoots up at the end"""
    floor(ctx, 1460)
    its = m["items"]; X = xs(len(its)); mx = vmax(m)
    maxh = 800
    for it, x in zip(its, X):
        v = val(m, it, p); hgt = maxh * clamp(v / mx); c = col(it)
        if it.get("hero"): glow(ctx, x, 1460 - hgt, 360, c, 0.2 + 0.35 * lit)
        nco = int(hgt / 16)
        for k in range(nco):
            wob = 3 * math.sin(k * 1.7 + x)
            coin(ctx, x + wob, 1450 - k * 16, 100, c if it.get("hero") else (0.92, 0.76, 0.36), tilt=0.28)
        if it.get("curve") == "zero" and t > 0:               # coins appear and fly off
            for k in range(6):
                ph = (gt * 0.9 + k / 6) % 1.0
                coin(ctx, x + 40 * math.sin(k * 2 + ph * 3), 1430 - ph * 700, 34, (0.98, 0.55, 0.3), (1 - ph) * 0.9)
        counter(ctx, m, it, v, x, max(560, 1460 - hgt - 130), size=80)


def k_buckets(ctx, m, p, t, gt, lit):
    """two buckets: one leaks the hours through a phone-shaped hole, the other fills with golden moments"""
    floor(ctx, 1400)
    its = m["items"]; X = xs(len(its)); mx = vmax(m)
    for it, x in zip(its, X):
        v = val(m, it, p); c = col(it); leak = it.get("leak") or not it.get("hero")
        bw, bh, by = 380, 540, 1390
        lvl = 0.12 + 0.04 * math.sin(gt * 3) if leak else clamp(v / mx)
        if not leak: glow(ctx, x, by - bh * lvl, 380, c, 0.2 + 0.3 * lit)
        ctx.save()
        ctx.move_to(x - bw / 2, by - bh); ctx.line_to(x + bw / 2, by - bh); ctx.line_to(x + bw / 2 - 50, by); ctx.line_to(x - bw / 2 + 50, by); ctx.close_path()
        ctx.clip_preserve(); ctx.set_source_rgba(0.12, 0.10, 0.16, 0.9); ctx.fill()
        ly = by - bh * lvl * 0.95
        if leak:
            ctx.set_source_rgba(0.45, 0.65, 1.0, 0.7)
            ctx.move_to(x - bw, ly)
            for k in range(21): ctx.line_to(x - bw / 2 + k * bw / 20, ly + 6 * math.sin(gt * 4 + k))
            ctx.line_to(x + bw, by); ctx.line_to(x - bw, by); ctx.close_path(); ctx.fill()
        else:                                                 # golden moments: stars and hearts piled up
            rnd = random.Random(3)
            nstars = int(lvl * 70)
            for k in range(nstars):
                row = k // 7; cx = x - 120 + (k % 7) * 40 + (20 if row % 2 else 0); cy = by - 24 - row * 36
                star(ctx, cx, cy, 20, c, 0.85 + 0.15 * math.sin(gt * 5 + k))
        ctx.restore()
        ctx.move_to(x - bw / 2, by - bh); ctx.line_to(x - bw / 2 + 50, by); ctx.line_to(x + bw / 2 - 50, by); ctx.line_to(x + bw / 2, by - bh)
        ctx.set_source_rgba(0.85, 0.8, 0.9, 0.9); ctx.set_line_width(8); ctx.stroke()
        ctx.arc(x, by - bh - 10, bw / 2, math.pi * 1.05, math.pi * 1.95); ctx.set_line_width(5); ctx.stroke()
        if leak:                                              # phone-shaped hole and the dripping hours
            rr(ctx, x - 26, by - 70, 52, 90, 10); ctx.set_source_rgba(0.02, 0.02, 0.03, 1); ctx.fill()
            rr(ctx, x - 20, by - 62, 40, 70, 6); ctx.set_source_rgba(0.35, 0.55, 1.0, 0.8); ctx.fill()
            for k in range(6):
                ph = (gt * 1.4 + k / 6) % 1.0
                ctx.set_source_rgba(0.45, 0.65, 1.0, 1 - ph); ctx.arc(x + 8 * math.sin(k), by + 20 + ph * 380, 9, 0, 2 * math.pi); ctx.fill()
        if not leak and 0 < p < 1:                            # moments flying in
            for k in range(4):
                ph = (gt * 0.8 + k / 4) % 1.0
                star(ctx, x - 60 + k * 40, 300 + ph * (by - bh - 300), 18, c, 0.9)
        counter(ctx, m, it, v, x, 1580, size=96)


def star(ctx, x, y, r, c, a):
    ctx.move_to(x, y - r)
    for k in range(1, 10):
        ang = -math.pi / 2 + k * math.pi / 5; rr_ = r if k % 2 == 0 else r * 0.45
        ctx.line_to(x + math.cos(ang) * rr_, y + math.sin(ang) * rr_)
    ctx.close_path(); ctx.set_source_rgba(*c, a); ctx.fill()


def k_calendar(ctx, m, p, t, gt, lit):
    """wall calendars flipping their pages: the big number on the page is what the habit adds up to"""
    its = m["items"]; X = xs(len(its))
    cw, ch = 440 if len(its) > 1 else 640, 600 if len(its) > 1 else 760
    cy = 820
    for it, x in zip(its, X):
        v = val(m, it, p); c = col(it)
        if it.get("hero"): glow(ctx, x, cy + ch / 2, 520, c, 0.2 + 0.35 * lit)
        flips = 0 if p >= 1 or p <= 0 else (gt * 5) % 1.0
        for k in range(3, 0, -1):                             # page stack
            rr(ctx, x - cw / 2 + k * 6, cy + k * 8, cw, ch, 26); ctx.set_source_rgba(0.85, 0.82, 0.78, 0.6); ctx.fill()
        rr(ctx, x - cw / 2, cy, cw, ch, 26); ctx.set_source_rgba(0.98, 0.96, 0.92, 1); ctx.fill()
        rr(ctx, x - cw / 2, cy, cw, ch * 0.24, 26); ctx.set_source_rgba(*c, 1); ctx.fill()
        ctx.rectangle(x - cw / 2, cy + ch * 0.12, cw, ch * 0.12); ctx.fill()
        for k in (-1, 1):
            ctx.arc(x + k * cw * 0.28, cy + 8, 16, 0, 2 * math.pi); ctx.set_source_rgba(0.2, 0.18, 0.22, 1); ctx.fill()
        font(ctx, F["label"], ch * 0.11); s = it["label"]; e = ctx.text_extents(s)
        sz = ch * 0.11 * min(1, (cw - 40) / max(1, e.x_advance)); font(ctx, F["label"], sz); e = ctx.text_extents(s)
        ctx.move_to(x - e.x_advance / 2, cy + ch * 0.16); ctx.set_source_rgba(*INK, 1); ctx.show_text(s)
        text(ctx, fmt(m, v, it), x, cy + ch * 0.68, ch * 0.3, INK if not it.get("hero") else (0.75, 0.45, 0.05),
             maxw=cw - 50, outline=False)
        if it.get("unit_line"):
            text(ctx, it["unit_line"], x, cy + ch * 0.88, ch * 0.075, (0.35, 0.3, 0.32), fam=F["label"], outline=False, maxw=cw - 40)
        if flips:                                             # a page flying away
            ctx.save(); ctx.translate(x - cw / 2, cy + ch * 0.24); ctx.rotate(-flips * 0.5); ctx.translate(flips * 120, -flips * 160)
            rr(ctx, 0, 0, cw, ch * 0.76, 20); ctx.set_source_rgba(0.98, 0.96, 0.92, 0.85 * (1 - flips)); ctx.fill(); ctx.restore()


def k_lanterns(ctx, m, p, t, gt, lit):
    """top: one candle burns down alone (the scrolled evenings). bottom: a street where every planned moment
    lights one more lantern"""
    its = m["items"]
    lone = next((i for i in its if not i.get("hero")), its[0]); hero = next((i for i in its if i.get("hero")), its[-1])
    # the lone candle
    hc = 260 * (1 - 0.9 * ease(p)); cx, by = W / 2, 800
    ctx.rectangle(cx - 34, by - hc, 68, hc); ctx.set_source_rgba(0.85, 0.82, 0.78, 1); ctx.fill()
    fl = 1 + 0.12 * math.sin(gt * 13)
    glow(ctx, cx, by - hc - 30, 200, (1.0, 0.6, 0.25), 0.35 * (1 - p * 0.6))
    ctx.save(); ctx.translate(cx, by - hc - 30); ctx.scale(1, fl)
    ctx.move_to(0, -44); ctx.curve_to(26, -8, 20, 24, 0, 26); ctx.curve_to(-20, 24, -26, -8, 0, -44)
    ctx.set_source_rgba(1.0, 0.75, 0.3, 0.95); ctx.fill(); ctx.restore()
    counter(ctx, m, lone, val(m, lone, p), W / 2, 960, size=76)
    # the street of lanterns in perspective
    n = int(round(val(m, hero, p)))
    N = int(hero.get("to", 52))
    floor(ctx, 1090, (0.08, 0.04, 0.09))
    per = 13; rows = (N + per - 1) // per                    # garlands of lanterns across the street
    for r in range(rows):
        y0 = 1160 + r * 95
        pts = [(70 + c * (W - 140) / (per - 1), y0 + 34 * math.sin(math.pi * c / (per - 1))) for c in range(per)]
        ctx.set_source_rgba(0.35, 0.25, 0.3, 0.9); ctx.set_line_width(3)
        ctx.move_to(0, y0 - 20)
        for x, y in pts: ctx.line_to(x, y)
        ctx.line_to(W, y0 - 20); ctx.stroke()
        for c, (x, y) in enumerate(pts):
            k = r * per + c
            if k >= N: break
            on = k < n
            sw = 4 * math.sin(gt * 2 + k)
            if on: glow(ctx, x + sw, y + 30, 70, (1.0, 0.68, 0.3), 0.55)
            ctx.set_source_rgba(0.2, 0.14, 0.18, 1); ctx.set_line_width(2); ctx.move_to(x, y); ctx.line_to(x + sw, y + 12); ctx.stroke()
            rr(ctx, x + sw - 17, y + 12, 34, 42, 10)
            ctx.set_source_rgba(*((1.0, 0.84, 0.48) if on else (0.26, 0.2, 0.26)), 1); ctx.fill()
    counter(ctx, m, hero, val(m, hero, p), W / 2, 1640, size=86)


def k_marbles(ctx, m, p, t, gt, lit):
    """one big jar of marbles: 1 marble = 1 Saturday. They drop out one by one; the number left is huge"""
    it = m["items"][0]
    N = int(it.get("from", 936)); v = val(m, it, p); n = int(round(v))
    jw, jh, by, x0 = 760, 740, 1380, W / 2
    floor(ctx, 1390)
    glow(ctx, x0, by - jh / 2, 620, col(it), 0.16 + 0.3 * lit)
    rnd = random.Random(11)
    cols = [(1.0, 0.72, 0.3), (0.96, 0.42, 0.38), (0.5, 0.78, 1.0), (0.55, 0.9, 0.55), (0.95, 0.9, 0.85)]
    r = 13.5; per_row = int((jw - 60) / (2 * r))
    ctx.save(); rr(ctx, x0 - jw / 2 + 10, by - jh + 30, jw - 20, jh - 40, 60); ctx.clip()
    for k in range(n):
        row, cpos = divmod(k, per_row)
        x = x0 - jw / 2 + 30 + r + cpos * 2 * r + (r if row % 2 else 0)
        y = by - 22 - row * r * 1.75
        c = cols[(k * 7 + row) % 5]
        g = cairo.RadialGradient(x - 4, y - 4, 1, x, y, r)
        g.add_color_stop_rgb(0, min(1, c[0] + 0.3), min(1, c[1] + 0.3), min(1, c[2] + 0.3)); g.add_color_stop_rgb(1, c[0] * 0.6, c[1] * 0.6, c[2] * 0.6)
        ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    if 0 < p < 1:                                             # marbles dropping out of the bottom
        for k in range(5):
            ph = (gt * 1.6 + k / 5) % 1.0
            ctx.set_source_rgba(*cols[k], 1 - ph); ctx.arc(x0 - 60 + k * 30, by + 10 + ph * 300, r, 0, 2 * math.pi); ctx.fill()
    rr(ctx, x0 - jw / 2, by - jh, jw, jh, 70)
    ctx.set_source_rgba(0.85, 0.92, 1.0, 0.07); ctx.fill_preserve(); ctx.set_source_rgba(0.9, 0.95, 1.0, 0.6); ctx.set_line_width(8); ctx.stroke()
    ctx.set_source_rgba(1, 1, 1, 0.3); ctx.set_line_width(14); ctx.move_to(x0 - jw / 2 + 40, by - jh + 120); ctx.line_to(x0 - jw / 2 + 40, by - 140); ctx.stroke()
    pill(ctx, it["label"], x0, 1500, 40, col(it))
    text(ctx, fmt(m, v, it), x0, 1680, 190, (1, 1, 1), glow=True)
    if it.get("unit_line"):
        text(ctx, it["unit_line"], x0, 1770, 44, (0.9, 0.85, 0.8), fam=F["label"], outline=False)


DRAW = {"jars": k_jars, "snowball": k_snowball, "towers": k_towers, "buckets": k_buckets,
        "calendar": k_calendar, "lanterns": k_lanterns, "marbles": k_marbles}


# ------------------------------------------------------------------ overlays
def clock(ctx, m, p):
    c = m.get("clock")
    if not c: return
    v = c["from"] + (c["to"] - c["from"]) * p
    pill(ctx, "%s %d" % (c.get("label", "YEAR"), int(v)), W / 2, 150, 44, (0.98, 0.96, 0.92))


def note(ctx, m):
    if m.get("note"):
        text(ctx, m["note"], W / 2, H - 60, 28, (0.85, 0.82, 0.8), fam=F["label"], outline=False, alpha=0.85)


def captions(ctx, items, t):
    shown = [c for c in items if t >= c.get("at", 0)]
    if not shown: return
    c = shown[-1]; a = ease_out((t - c.get("at", 0)) / 0.25)
    sc = 0.85 + 0.15 * back_out((t - c.get("at", 0)) / 0.35)
    ctx.save(); ctx.translate(W / 2, c.get("y", 330)); ctx.scale(sc, sc); ctx.translate(-W / 2, -c.get("y", 330))
    text(ctx, c["text"], W / 2, c.get("y", 330), c.get("size", 70), GOLD if c.get("accent") else (1, 1, 1), a, glow=bool(c.get("accent")))
    ctx.restore()


def title(ctx, lines, t, y=300):
    for k, ln in enumerate(lines):
        a = ease_out((t - k * 0.2) / 0.3)
        if a <= 0: continue
        acc = ln.startswith("*")
        sc = 1.25 - 0.25 * back_out((t - k * 0.2) / 0.4)
        ctx.save(); ctx.translate(W / 2, y); ctx.scale(sc, sc); ctx.translate(-W / 2, -y)
        _, size = text(ctx, ln.strip("*"), W / 2, y, 118, GOLD if acc else (1, 1, 1), a, glow=acc)
        ctx.restore()
        y += size * 1.1


def vignette(ctx):
    g = cairo.RadialGradient(W / 2, H * 0.48, H * 0.3, W / 2, H * 0.48, H * 0.85)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.6)
    ctx.set_source(g); ctx.paint()


def world(ctx, m, p, t, gt, lit=0.0):
    backdrop(ctx, gt, m["kind"], lit)
    DRAW[m["kind"]](ctx, m, p, t, gt, lit)
    vignette(ctx)


# ------------------------------------------------------------------ scenes
def draw_world(ctx, scene, t, dur, style, gt):
    m = scene["metaphor"]; p0, p1 = scene.get("p", [0, 1])
    u = t / dur; p = p0 + (p1 - p0) * (ease(u) * 0.3 + u * 0.7)
    world(ctx, m, p, t, gt)
    if p1 - p0 > 0.01: clock(ctx, m, p)
    # first scene of the video: the hook title is already there on frame 0 (thumbnail + clean loop)
    if scene.get("title"): title(ctx, scene["title"], t + (0.8 if abs(gt - t) < 1e-6 else 0.0), y=scene.get("title_y", 360))
    captions(ctx, scene.get("caption", []), t)
    note(ctx, m)


def draw_diff(ctx, scene, t, dur, style, gt):
    """the difference, huge: bars race to their final size, then the gap between two of them pops"""
    m = scene["metaphor"]; its = m["items"]; mx = vmax(m)
    world(ctx, m, 1.0, t, gt, lit=0.3)
    ctx.set_source_rgba(0.03, 0.02, 0.05, 0.97 * ease(t / 0.25)); ctx.paint()
    text(ctx, scene.get("title", "AFTER %d YEARS" % round(m.get("months", 360) / 12)), W / 2, 300, 80, (1, 1, 1), ease(t / 0.3))
    y = 470; bw = 820
    for k, it in enumerate(its):
        a = ease_out((t - 0.2 - k * 0.25) / 0.3)
        if a <= 0: continue
        u = ease_out((t - 0.2 - k * 0.25) / 1.0)
        v = val(m, it, 1.0); f = clamp(v / mx)
        c = col(it)
        font(ctx, F["label"], 38); lw = ctx.text_extents(it["label"]).x_advance
        pill(ctx, it["label"], 130 + lw / 2 + 17, y, 38, c, alpha=a)
        rr(ctx, 130, y + 34, max(16, bw * f * u), 92, 20); ctx.set_source_rgba(*c, a); ctx.fill()
        text(ctx, fmt(m, v * u, it), 130 + max(16, bw * f * u) + 20 if f < 0.55 else 150, y + 108, 64,
             (1, 1, 1) if f < 0.55 else INK, a, anchor="l", outline=f < 0.55, maxw=600)
        y += 240
    a, b = scene.get("a"), scene.get("b")
    if a is not None and b is not None:
        d = val(m, its[a], 1.0) - val(m, its[b], 1.0)
        k = ease_out((t - 1.5) / 0.4)
        if k > 0:
            sc = 0.6 + 0.4 * back_out((t - 1.5) / 0.5)
            yy = max(y + 120, 1300)
            ctx.save(); ctx.translate(W / 2, yy); ctx.scale(sc, sc)
            rr(ctx, -470, -150, 940, 300, 40); ctx.set_source_rgba(*GOLD, k); ctx.fill()
            text(ctx, ("+" if d >= 0 else "") + fmt(m, abs(d), its[a]), 0, 40, 170, INK, k, outline=False, maxw=880)
            text(ctx, scene.get("diff_label", "THE DIFFERENCE"), 0, 118, 46, INK, k, fam=F["label"], outline=False)
            ctx.restore()
    note(ctx, m)


def draw_end(ctx, scene, t, dur, style, gt):
    m = scene["metaphor"]
    lit = ease(t / 0.8)
    world(ctx, m, 1.0, t, gt, lit=lit)
    f = clamp(1 - t / 0.5)
    ctx.set_source_rgba(1, 0.92, 0.75, 0.45 * f); ctx.paint()
    ctx.set_source_rgba(0.03, 0.02, 0.05, 0.72 * ease((t - 0.4) / 0.5)); ctx.paint()
    y = 620
    for k, ln in enumerate(scene.get("punch", [])):
        at = 0.4 + k * 0.7
        if t < at: continue
        a = ease_out((t - at) / 0.3); sc = 1.2 - 0.2 * back_out((t - at) / 0.4)
        ctx.save(); ctx.translate(W / 2, y); ctx.scale(sc, sc); ctx.translate(-W / 2, -y)
        _, size = text(ctx, ln.strip("*"), W / 2, y, 104, GOLD if ln.startswith("*") else (1, 1, 1), a, glow=ln.startswith("*"))
        ctx.restore(); y += size * 1.15
    sl = scene.get("slogan", ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"])
    for k, ln in enumerate(sl):
        at = dur * 0.55 + k * 0.4
        if t >= at:
            text(ctx, ln.strip("*"), W / 2, max(y + 140, 1000) + k * 110, 64 if k else 56, GOLD if ln.startswith("*") else (1, 1, 1),
                 ease_out((t - at) / 0.4), glow=ln.startswith("*"))
    note(ctx, m)


TYPES = {"m_world": draw_world, "m_diff": draw_diff, "m_end": draw_end}


def draw(ctx, scene, t, dur, style, gt):
    TYPES[scene["type"]](ctx, scene, t, dur, style, gt)


def validate(script, errs):
    m = script.get("metaphor")
    if not m or m.get("kind") not in KINDS:
        errs.append("metaphor needs a top-level metaphor with kind one of " + ", ".join(KINDS)); return
    its = m.get("items", [])
    if not 1 <= len(its) <= 3: errs.append("metaphor: 1-3 items")
    if m["kind"] in ("lanterns", "buckets") and len(its) != 2: errs.append("metaphor %s: exactly 2 items" % m["kind"])
    if m["kind"] == "marbles" and len(its) != 1: errs.append("metaphor marbles: exactly 1 item")
    for it in its:
        if len(it.get("label", "")) > 16: errs.append("metaphor label max 16 characters: " + it.get("label", ""))
        if it.get("curve", "linear") not in ("linear", "compound", "zero", "drain"): errs.append("metaphor: bad curve")
    for i, s in enumerate(script["scenes"]):
        if s.get("type") == "m_diff":
            for k in ("a", "b"):
                if s.get(k) is not None and not 0 <= s[k] < len(its): errs.append("scene %d: m_diff %s out of range" % (i, k))
