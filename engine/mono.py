"""MONO look (owner 2026-11-30, from 6 reference shorts): black stage with a faint dot grid, white glowing line-art,
faceless pawn figures under spotlights, a dashed floor line, small wide-spaced caps labels and big bold numbers.
One fixed type system and colour scheme for every comparison video: Poppins (Black for numbers and titles,
Bold for labels), white, with one warm accent for the key words. Our own drawings, our own Grandpa (cap, beard, cane).

Scene {"type": "mono", "duration": 4,
  "title": ["SAME $200.", "*WHO WON?*"], "title_at": 0.1,              top headline (*word* = accent)
  "figures": [{"who": "pawn"|"grandpa"|"child", "x": 540, "label": "SPENDER", "spot": true,
               "act": "idle"|"cheer"|"slump"|"walk"|"phone", "dim": false, "at": 0.0}],
  "cards": [{"icon": "phone", "x": 300, "y": 900, "badge": "x"|"check"|"", "at": 0.6, "label": "3H"}],
  "counters": [{"label": "HOURS A YEAR", "to": 1095, "from": 0, "x": 540, "y": 520, "prefix": "", "suffix": "",
                "at": 0.3, "dur": 1.4, "size": 120, "accent": false}],
  "grid": {"y": 720, "rows": [{"label": "WEEK 1", "fill": [1,1,1,1,1,0,0], "icon": "briefcase"}], "at": 0.3},
  "chart": {"y": 1250, "h": 520, "lines": [{"label": "STARTED AT 20", "to": 398308, "curve": "compound", "hero": true},
                                          {"label": "STARTED AT 30", "to": 360211, "curve": "late"}],
            "prefix": "$", "at": 0.3, "dur": 2.6, "x_labels": ["20", "30", "65"]},
  "caption": "Same money. *Different start.*", "caption_at": 0.8,      bottom kinetic line
  "note": "EXAMPLE: 7% A YEAR. NOT PROMISED.",                         small print
  "slogan": ["...", "*...*"], "slogan_at": 1.2}                         end lines (last scene)
"""
import math
import cairo

W, H = 1080, 1920
FLOOR = 1380
BG = (0.028, 0.028, 0.032)
WHITE = (0.97, 0.97, 0.96)
SOFT = (0.62, 0.62, 0.64)
ACCENT = (1.0, 0.80, 0.38)           # the one warm accent, same in every video
DISPLAY = "Poppins Black"
LABEL = "Poppins"
TYPES = ("mono",)
ICONS = ("phone", "cup", "shirt", "plant", "house", "calendar", "clock", "coin", "briefcase", "heart", "book", "tv",
         "game", "ball", "cart", "gift", "plane", "chart", "fork", "car", "bed", "music", "gear", "piggy")


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def back(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ---------------------------------------------------------------- stage
_BG = {}


def background():
    if "s" in _BG:
        return _BG["s"]
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.set_source_rgb(*BG); c.paint()
    for y in range(20, H, 40):                       # faint dot grid
        for x in range(20, W, 40):
            c.new_sub_path(); c.arc(x, y, 1.4, 0, 2 * math.pi)
    c.set_source_rgba(1, 1, 1, 0.055); c.fill()
    g = cairo.RadialGradient(W / 2, H * 0.48, 200, W / 2, H * 0.48, 1150)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.75)
    c.set_source(g); c.paint()
    _BG["s"] = s
    return s


def floor_line(ctx, a=1.0):
    ctx.save(); ctx.set_dash([16, 12]); ctx.set_line_width(2.4)
    ctx.set_source_rgba(1, 1, 1, 0.34 * a); ctx.move_to(0, FLOOR); ctx.line_to(W, FLOOR); ctx.stroke(); ctx.restore()


def spotlight(ctx, x, a=1.0, w0=46, w1=190):
    if a <= 0:
        return
    ctx.save()
    g = cairo.LinearGradient(0, 0, 0, FLOOR)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.16 * a); g.add_color_stop_rgba(1, 1, 1, 1, 0.035 * a)
    ctx.move_to(x - w0, 0); ctx.line_to(x + w0, 0); ctx.line_to(x + w1, FLOOR); ctx.line_to(x - w1, FLOOR); ctx.close_path()
    ctx.set_source(g); ctx.fill()
    ctx.translate(x, FLOOR); ctx.scale(1, 0.18)
    r = cairo.RadialGradient(0, 0, 10, 0, 0, w1 * 1.2)
    r.add_color_stop_rgba(0, 1, 1, 1, 0.22 * a); r.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(r); ctx.arc(0, 0, w1 * 1.2, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def glow_fill(ctx, path, a=1.0, col=WHITE, blur=(26, 14, 6)):
    """path(ctx) builds the shape; soft halo then crisp fill."""
    for i, wdt in enumerate(blur):
        ctx.save(); path(ctx); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(wdt)
        ctx.set_source_rgba(col[0], col[1], col[2], (0.05, 0.08, 0.14)[i] * a); ctx.stroke(); ctx.restore()
    ctx.save(); path(ctx); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.fill(); ctx.restore()


def glow_stroke(ctx, path, a=1.0, lw=4.0, col=WHITE):
    for wdt, al in ((lw * 5, 0.05), (lw * 2.6, 0.12)):
        ctx.save(); path(ctx); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(wdt); ctx.set_source_rgba(col[0], col[1], col[2], al * a); ctx.stroke(); ctx.restore()
    ctx.save(); path(ctx); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(lw); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.stroke(); ctx.restore()


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


# ---------------------------------------------------------------- type
def label(ctx, txt, cx, y, size=30, a=1.0, col=SOFT, track=0.22, anchor="c"):
    ctx.select_font_face(LABEL, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    txt = txt.upper(); sp = size * track
    ws = [ctx.text_extents(ch).x_advance for ch in txt]
    tw = sum(ws) + sp * (len(txt) - 1)
    x = cx - tw / 2 if anchor == "c" else cx
    ctx.set_source_rgba(col[0], col[1], col[2], a)
    for ch, wd in zip(txt, ws):
        ctx.move_to(x, y); ctx.show_text(ch); x += wd + sp
    return tw


def display(ctx, line, cx, y, size, a=1.0, maxw=980, glow=True):
    """Poppins Black, white; *word* in the accent colour."""
    parts = [(seg, i % 2 == 1) for i, seg in enumerate(line.split("*")) if seg]
    ctx.select_font_face(DISPLAY, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); ctx.set_font_size(size)
    tw = sum(ctx.text_extents(s).x_advance for s, _ in parts)
    if tw > maxw:
        size *= maxw / tw; ctx.set_font_size(size); tw = maxw
    x = cx - tw / 2
    for seg, acc in parts:
        col = ACCENT if acc else WHITE
        if glow:
            ctx.move_to(x, y); ctx.text_path(seg); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_line_width(size * 0.16); ctx.set_source_rgba(col[0], col[1], col[2], 0.10 * a); ctx.stroke()
        ctx.move_to(x, y); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.show_text(seg)
        x += ctx.text_extents(seg).x_advance
    return tw


def fmt_num(v, prefix="", suffix=""):
    v = int(round(v))
    return f"{prefix}{v:,}{suffix}"


# ---------------------------------------------------------------- figures
def pawn(ctx, x, s=1.0, a=1.0, who="pawn", act="idle", gt=0.0, dim=False):
    """Faceless glowing pawn standing on the floor line. who: pawn | child | grandpa."""
    if a <= 0:
        return
    k = s * (0.72 if who == "child" else 1.0)
    bob = math.sin(gt * 2.2 + x) * 3 * k
    col = (0.42, 0.42, 0.44) if dim else WHITE
    slump = 1.0 if act == "slump" else 0.0
    cheer = 1.0 if act == "cheer" else 0.0
    hop = abs(math.sin(gt * 5.5)) * 16 * k if act == "cheer" else 0.0
    walk = math.sin(gt * 7) * 5 if act == "walk" else 0.0
    hx = x + walk
    hy = FLOOR - 205 * k - bob - hop + slump * 26 * k
    # dashed ring on the floor
    ctx.new_path(); ctx.save(); ctx.translate(x, FLOOR + 4); ctx.scale(1, 0.2); ctx.arc(0, 0, 78 * k, 0, 2 * math.pi); ctx.restore()
    ctx.save(); ctx.set_dash([7, 6]); ctx.set_line_width(1.8); ctx.set_source_rgba(1, 1, 1, 0.28 * a); ctx.stroke(); ctx.restore()
    hunch = 14 * k if who == "grandpa" else 0.0

    def body(c):
        top = hy + 52 * k
        c.move_to(hx - 30 * k + hunch * 0.3, top)
        c.curve_to(hx - 46 * k, top + 10 * k, hx - 48 * k, top + 60 * k, hx - 62 * k, FLOOR - hop)
        c.line_to(hx + 62 * k, FLOOR - hop)
        c.curve_to(hx + 48 * k, top + 60 * k, hx + 46 * k, top + 10 * k, hx + 30 * k + hunch * 0.3, top)
        c.close_path()

    def head(c):
        c.arc(hx + hunch * 0.5, hy + slump * 8 * k, 40 * k, 0, 2 * math.pi)

    glow_fill(ctx, body, a, col); glow_fill(ctx, head, a, col)
    # arms for cheer / phone
    if cheer:
        for sgn in (-1, 1):
            glow_stroke(ctx, lambda c, sg=sgn: (c.move_to(hx + sg * 34 * k, hy + 78 * k),
                                                 c.line_to(hx + sg * 72 * k, hy - 10 * k - abs(math.sin(gt * 5.5)) * 10 * k)),
                        a, 15 * k, col)
    if act == "phone":
        px, py = hx + 30 * k, hy + 66 * k
        ctx.save(); rrect(ctx, px - 13 * k, py - 22 * k, 26 * k, 40 * k, 5 * k)
        ctx.set_source_rgba(0.05, 0.05, 0.06, a); ctx.fill(); ctx.restore()
        g = cairo.RadialGradient(px, py - 30 * k, 2, px, py - 30 * k, 70 * k)
        g.add_color_stop_rgba(0, 0.6, 0.8, 1, 0.35 * a); g.add_color_stop_rgba(1, 0.6, 0.8, 1, 0)
        ctx.set_source(g); ctx.arc(px, py - 30 * k, 70 * k, 0, 2 * math.pi); ctx.fill()
    if who == "grandpa":
        gx = hx + hunch * 0.5
        # flat cap
        def cap(c):
            c.move_to(gx - 44 * k, hy - 8 * k)
            c.curve_to(gx - 40 * k, hy - 52 * k, gx + 36 * k, hy - 56 * k, gx + 44 * k, hy - 14 * k)
            c.curve_to(gx + 62 * k, hy - 12 * k, gx + 70 * k, hy - 4 * k, gx + 66 * k, hy)
            c.line_to(gx - 44 * k, hy - 2 * k); c.close_path()
        glow_fill(ctx, cap, a, col)
        ctx.save(); ctx.move_to(gx - 44 * k, hy - 4 * k); ctx.line_to(gx + 64 * k, hy - 2 * k)
        ctx.set_line_width(3 * k); ctx.set_source_rgba(*BG, a); ctx.stroke(); ctx.restore()
        # beard: soft grey shape over the lower face, separated by a dark line
        def beard(c):
            c.move_to(gx - 33 * k, hy + 6 * k)
            c.curve_to(gx - 34 * k, hy + 50 * k, gx - 12 * k, hy + 76 * k, gx, hy + 80 * k)
            c.curve_to(gx + 12 * k, hy + 76 * k, gx + 34 * k, hy + 50 * k, gx + 33 * k, hy + 6 * k)
            c.curve_to(gx + 22 * k, hy + 20 * k, gx + 10 * k, hy + 14 * k, gx, hy + 22 * k)
            c.curve_to(gx - 10 * k, hy + 14 * k, gx - 22 * k, hy + 20 * k, gx - 33 * k, hy + 6 * k); c.close_path()
        ctx.save(); beard(ctx); ctx.set_source_rgba(0.86, 0.86, 0.86, a); ctx.fill_preserve()
        ctx.set_source_rgba(*BG, 0.75 * a); ctx.set_line_width(2.6 * k); ctx.stroke(); ctx.restore()
        # nose
        ctx.save(); ctx.arc(gx, hy + 13 * k, 7 * k, 0, 2 * math.pi); ctx.set_source_rgba(0.9, 0.9, 0.9, a); ctx.fill_preserve()
        ctx.set_source_rgba(*BG, 0.6 * a); ctx.set_line_width(2 * k); ctx.stroke(); ctx.restore()
        # cane
        cx0 = x + 92 * k
        glow_stroke(ctx, lambda c: (c.move_to(cx0, FLOOR), c.line_to(cx0 - 4 * k, hy + 96 * k),
                                    c.curve_to(cx0 - 4 * k, hy + 70 * k, cx0 - 34 * k, hy + 70 * k, cx0 - 36 * k, hy + 92 * k)),
                    a, 6 * k, col)
        glow_stroke(ctx, lambda c: (c.move_to(hx + 40 * k, hy + 110 * k), c.line_to(cx0 - 6 * k, hy + 104 * k)), a, 13 * k, col)
    return hx, hy


# ---------------------------------------------------------------- icons (line art, centred, ~unit 1 = 60 px)
def icon(ctx, name, cx, cy, s=1.0, a=1.0, col=WHITE):
    u = 30 * s

    def P(c):
        n = name
        if n == "phone":
            rrect(c, cx - 0.55 * u, cy - u, 1.1 * u, 2 * u, 0.2 * u); c.move_to(cx - 0.15 * u, cy + 0.72 * u); c.line_to(cx + 0.15 * u, cy + 0.72 * u)
        elif n == "cup":
            c.move_to(cx - 0.6 * u, cy - 0.7 * u); c.line_to(cx - 0.42 * u, cy + u); c.line_to(cx + 0.42 * u, cy + u); c.line_to(cx + 0.6 * u, cy - 0.7 * u)
            c.move_to(cx - 0.72 * u, cy - 0.7 * u); c.line_to(cx + 0.72 * u, cy - 0.7 * u); c.move_to(cx - 0.55 * u, cy - 0.15 * u); c.line_to(cx + 0.55 * u, cy - 0.15 * u)
        elif n == "shirt":
            c.move_to(cx - 0.35 * u, cy - 0.85 * u); c.line_to(cx - u, cy - 0.5 * u); c.line_to(cx - 0.72 * u, cy - 0.05 * u); c.line_to(cx - 0.55 * u, cy - 0.15 * u)
            c.line_to(cx - 0.55 * u, cy + 0.9 * u); c.line_to(cx + 0.55 * u, cy + 0.9 * u); c.line_to(cx + 0.55 * u, cy - 0.15 * u); c.line_to(cx + 0.72 * u, cy - 0.05 * u)
            c.line_to(cx + u, cy - 0.5 * u); c.line_to(cx + 0.35 * u, cy - 0.85 * u); c.curve_to(cx + 0.2 * u, cy - 0.55 * u, cx - 0.2 * u, cy - 0.55 * u, cx - 0.35 * u, cy - 0.85 * u)
        elif n == "plant":
            c.move_to(cx - 0.45 * u, cy + 0.2 * u); c.line_to(cx - 0.35 * u, cy + u); c.line_to(cx + 0.35 * u, cy + u); c.line_to(cx + 0.45 * u, cy + 0.2 * u); c.close_path()
            c.move_to(cx, cy + 0.2 * u); c.line_to(cx, cy - 0.6 * u)
            c.move_to(cx, cy - 0.2 * u); c.curve_to(cx - 0.5 * u, cy - 0.3 * u, cx - 0.6 * u, cy - 0.7 * u, cx - 0.5 * u, cy - 0.8 * u); c.curve_to(cx - 0.2 * u, cy - 0.7 * u, cx, cy - 0.5 * u, cx, cy - 0.2 * u)
            c.move_to(cx, cy - 0.4 * u); c.curve_to(cx + 0.5 * u, cy - 0.5 * u, cx + 0.6 * u, cy - 0.9 * u, cx + 0.5 * u, cy - u); c.curve_to(cx + 0.2 * u, cy - 0.9 * u, cx, cy - 0.7 * u, cx, cy - 0.4 * u)
        elif n == "house":
            c.move_to(cx - u, cy - 0.05 * u); c.line_to(cx, cy - u); c.line_to(cx + u, cy - 0.05 * u)
            c.move_to(cx - 0.75 * u, cy - 0.25 * u); c.line_to(cx - 0.75 * u, cy + u); c.line_to(cx + 0.75 * u, cy + u); c.line_to(cx + 0.75 * u, cy - 0.25 * u)
            rrect(c, cx - 0.22 * u, cy + 0.35 * u, 0.44 * u, 0.65 * u, 0.06 * u)
        elif n == "calendar":
            rrect(c, cx - u, cy - 0.8 * u, 2 * u, 1.8 * u, 0.18 * u); c.move_to(cx - u, cy - 0.35 * u); c.line_to(cx + u, cy - 0.35 * u)
            for dx in (-0.5, 0.5):
                c.move_to(cx + dx * u, cy - u); c.line_to(cx + dx * u, cy - 0.6 * u)
            for i in range(3):
                for j in range(2):
                    c.new_sub_path(); c.arc(cx + (i - 1) * 0.55 * u, cy + (0.05 + j * 0.45) * u, 0.07 * u, 0, 2 * math.pi)
        elif n == "clock":
            c.new_sub_path(); c.arc(cx, cy, u, 0, 2 * math.pi); c.move_to(cx, cy); c.line_to(cx, cy - 0.6 * u); c.move_to(cx, cy); c.line_to(cx + 0.45 * u, cy + 0.2 * u)
        elif n == "coin":
            c.new_sub_path(); c.arc(cx, cy, u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx, cy, 0.72 * u, 0, 2 * math.pi)
            c.move_to(cx + 0.25 * u, cy - 0.3 * u); c.curve_to(cx - 0.05 * u, cy - 0.45 * u, cx - 0.35 * u, cy - 0.3 * u, cx - 0.2 * u, cy - 0.05 * u)
            c.curve_to(cx - 0.05 * u, cy + 0.1 * u, cx + 0.35 * u, cy + 0.05 * u, cx + 0.2 * u, cy + 0.3 * u); c.curve_to(cx, cy + 0.45 * u, cx - 0.25 * u, cy + 0.35 * u, cx - 0.3 * u, cy + 0.3 * u)
            c.move_to(cx, cy - 0.55 * u); c.line_to(cx, cy + 0.55 * u)
        elif n == "briefcase":
            rrect(c, cx - u, cy - 0.5 * u, 2 * u, 1.4 * u, 0.15 * u); rrect(c, cx - 0.35 * u, cy - 0.85 * u, 0.7 * u, 0.35 * u, 0.1 * u)
            c.move_to(cx - u, cy + 0.05 * u); c.line_to(cx + u, cy + 0.05 * u)
        elif n == "heart":
            c.move_to(cx, cy + 0.85 * u); c.curve_to(cx - 1.2 * u, cy, cx - 0.7 * u, cy - 1.0 * u, cx, cy - 0.35 * u)
            c.curve_to(cx + 0.7 * u, cy - 1.0 * u, cx + 1.2 * u, cy, cx, cy + 0.85 * u)
        elif n == "book":
            c.move_to(cx, cy - 0.6 * u); c.curve_to(cx - 0.4 * u, cy - 0.85 * u, cx - 0.8 * u, cy - 0.85 * u, cx - u, cy - 0.7 * u); c.line_to(cx - u, cy + 0.8 * u)
            c.curve_to(cx - 0.8 * u, cy + 0.65 * u, cx - 0.4 * u, cy + 0.65 * u, cx, cy + 0.9 * u); c.line_to(cx, cy - 0.6 * u)
            c.curve_to(cx + 0.4 * u, cy - 0.85 * u, cx + 0.8 * u, cy - 0.85 * u, cx + u, cy - 0.7 * u); c.line_to(cx + u, cy + 0.8 * u)
            c.curve_to(cx + 0.8 * u, cy + 0.65 * u, cx + 0.4 * u, cy + 0.65 * u, cx, cy + 0.9 * u)
        elif n == "tv":
            rrect(c, cx - u, cy - 0.65 * u, 2 * u, 1.3 * u, 0.15 * u); c.move_to(cx - 0.4 * u, cy + u); c.line_to(cx + 0.4 * u, cy + u)
            c.move_to(cx - 0.35 * u, cy - 0.95 * u); c.line_to(cx, cy - 0.68 * u); c.line_to(cx + 0.35 * u, cy - 0.95 * u)
        elif n == "game":
            rrect(c, cx - u, cy - 0.5 * u, 2 * u, u, 0.45 * u); c.move_to(cx - 0.62 * u, cy); c.line_to(cx - 0.28 * u, cy)
            c.move_to(cx - 0.45 * u, cy - 0.17 * u); c.line_to(cx - 0.45 * u, cy + 0.17 * u)
            c.new_sub_path(); c.arc(cx + 0.35 * u, cy - 0.08 * u, 0.07 * u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx + 0.55 * u, cy + 0.1 * u, 0.07 * u, 0, 2 * math.pi)
        elif n == "ball":
            c.new_sub_path(); c.arc(cx, cy, u, 0, 2 * math.pi); c.move_to(cx - u, cy); c.curve_to(cx - 0.4 * u, cy + 0.3 * u, cx + 0.4 * u, cy + 0.3 * u, cx + u, cy)
            c.move_to(cx, cy - u); c.curve_to(cx - 0.3 * u, cy - 0.4 * u, cx - 0.3 * u, cy + 0.4 * u, cx, cy + u)
        elif n == "cart":
            c.move_to(cx - u, cy - 0.7 * u); c.line_to(cx - 0.7 * u, cy - 0.7 * u); c.line_to(cx - 0.45 * u, cy + 0.4 * u); c.line_to(cx + 0.75 * u, cy + 0.4 * u)
            c.line_to(cx + 0.95 * u, cy - 0.4 * u); c.line_to(cx - 0.62 * u, cy - 0.4 * u)
            c.new_sub_path(); c.arc(cx - 0.3 * u, cy + 0.75 * u, 0.14 * u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx + 0.6 * u, cy + 0.75 * u, 0.14 * u, 0, 2 * math.pi)
        elif n == "gift":
            rrect(c, cx - 0.85 * u, cy - 0.3 * u, 1.7 * u, 1.2 * u, 0.08 * u); rrect(c, cx - u, cy - 0.65 * u, 2 * u, 0.35 * u, 0.06 * u)
            c.move_to(cx, cy - 0.65 * u); c.line_to(cx, cy + 0.9 * u)
            c.move_to(cx, cy - 0.65 * u); c.curve_to(cx - 0.6 * u, cy - 1.2 * u, cx - 0.7 * u, cy - 0.6 * u, cx, cy - 0.65 * u)
            c.move_to(cx, cy - 0.65 * u); c.curve_to(cx + 0.6 * u, cy - 1.2 * u, cx + 0.7 * u, cy - 0.6 * u, cx, cy - 0.65 * u)
        elif n == "plane":
            c.move_to(cx - u, cy + 0.1 * u); c.line_to(cx + u, cy - 0.5 * u); c.line_to(cx - 0.2 * u, cy + 0.35 * u); c.line_to(cx - 0.05 * u, cy + 0.9 * u)
            c.line_to(cx - 0.3 * u, cy + 0.38 * u); c.close_path()
        elif n == "chart":
            c.move_to(cx - u, cy - u); c.line_to(cx - u, cy + u); c.line_to(cx + u, cy + u)
            c.move_to(cx - 0.7 * u, cy + 0.5 * u); c.line_to(cx - 0.2 * u, cy); c.line_to(cx + 0.15 * u, cy + 0.25 * u); c.line_to(cx + 0.8 * u, cy - 0.6 * u)
        elif n == "fork":
            for dx in (-0.25, 0, 0.25):
                c.move_to(cx - 0.45 * u + dx * u, cy - u); c.line_to(cx - 0.45 * u + dx * u, cy - 0.45 * u)
            c.move_to(cx - 0.7 * u, cy - 0.45 * u); c.curve_to(cx - 0.7 * u, cy - 0.15 * u, cx - 0.2 * u, cy - 0.15 * u, cx - 0.2 * u, cy - 0.45 * u)
            c.move_to(cx - 0.45 * u, cy - 0.2 * u); c.line_to(cx - 0.45 * u, cy + u)
            c.move_to(cx + 0.45 * u, cy + u); c.line_to(cx + 0.45 * u, cy - u); c.curve_to(cx + 0.85 * u, cy - 0.6 * u, cx + 0.8 * u, cy - 0.1 * u, cx + 0.45 * u, cy)
        elif n == "car":
            c.move_to(cx - u, cy + 0.45 * u); c.line_to(cx - u, cy); c.line_to(cx - 0.6 * u, cy - 0.1 * u); c.line_to(cx - 0.35 * u, cy - 0.55 * u)
            c.line_to(cx + 0.4 * u, cy - 0.55 * u); c.line_to(cx + 0.65 * u, cy - 0.1 * u); c.line_to(cx + u, cy); c.line_to(cx + u, cy + 0.45 * u); c.close_path()
            c.new_sub_path(); c.arc(cx - 0.5 * u, cy + 0.5 * u, 0.18 * u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx + 0.5 * u, cy + 0.5 * u, 0.18 * u, 0, 2 * math.pi)
        elif n == "bed":
            c.move_to(cx - u, cy - 0.6 * u); c.line_to(cx - u, cy + 0.7 * u); c.move_to(cx - u, cy + 0.3 * u); c.line_to(cx + u, cy + 0.3 * u); c.line_to(cx + u, cy + 0.7 * u)
            c.move_to(cx - u, cy - 0.05 * u); c.line_to(cx + u, cy - 0.05 * u); c.line_to(cx + u, cy + 0.3 * u)
            rrect(c, cx - 0.85 * u, cy - 0.35 * u, 0.5 * u, 0.28 * u, 0.1 * u)
        elif n == "music":
            c.move_to(cx - 0.3 * u, cy + 0.6 * u); c.line_to(cx - 0.3 * u, cy - 0.8 * u); c.line_to(cx + 0.7 * u, cy - u); c.line_to(cx + 0.7 * u, cy + 0.4 * u)
            c.new_sub_path(); c.arc(cx - 0.5 * u, cy + 0.65 * u, 0.22 * u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx + 0.5 * u, cy + 0.45 * u, 0.22 * u, 0, 2 * math.pi)
        elif n == "gear":
            for i in range(8):
                an = i * math.pi / 4
                c.move_to(cx + math.cos(an) * 0.72 * u, cy + math.sin(an) * 0.72 * u); c.line_to(cx + math.cos(an) * u, cy + math.sin(an) * u)
            c.new_sub_path(); c.arc(cx, cy, 0.72 * u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx, cy, 0.3 * u, 0, 2 * math.pi)
        elif n == "piggy":
            c.new_sub_path(); c.save(); c.translate(cx, cy); c.scale(1, 0.78); c.arc(0, 0, u, 0, 2 * math.pi); c.restore()
            c.move_to(cx - 0.5 * u, cy + 0.7 * u); c.line_to(cx - 0.5 * u, cy + u); c.move_to(cx + 0.45 * u, cy + 0.7 * u); c.line_to(cx + 0.45 * u, cy + u)
            c.move_to(cx - 0.2 * u, cy - 0.55 * u); c.line_to(cx + 0.25 * u, cy - 0.55 * u)
            rrect(c, cx + 0.85 * u, cy - 0.15 * u, 0.3 * u, 0.3 * u, 0.08 * u)
        else:
            c.new_sub_path(); c.arc(cx, cy, 0.8 * u, 0, 2 * math.pi)
    glow_stroke(ctx, P, a, 3.4 * s, col)


def card(ctx, c, t, gt):
    at = c.get("at", 0.3)
    p = (t - at) / 0.45
    if p <= 0:
        return
    a = ease(p); sc = back(p)
    x, y = c.get("x", 540), c.get("y", 900) + math.sin(gt * 1.6 + c.get("x", 0) * 0.01) * 6
    w, h = 170 * sc, 120 * sc
    dim = c.get("dim", False)
    col = (0.5, 0.5, 0.52) if dim else WHITE
    glow_stroke(ctx, lambda cc: rrect(cc, x - w / 2, y - h / 2, w, h, 12 * sc), a, 3.2, col)
    icon(ctx, c.get("icon", "coin"), x, y, 1.05 * sc, a, col)
    b = c.get("badge")
    if b:
        bp = ease((t - at - 0.35) / 0.3)
        if bp > 0:
            bx, by = x + w / 2 - 4, y - h / 2 + 4
            ctx.save(); ctx.arc(bx, by, 24 * bp, 0, 2 * math.pi); ctx.set_source_rgba(*BG, 1); ctx.fill(); ctx.restore()
            bc = ACCENT if b == "check" else WHITE
            glow_stroke(ctx, lambda cc: (cc.new_sub_path(), cc.arc(bx, by, 22 * bp, 0, 2 * math.pi)), a * bp, 3, bc)
            if b == "x":
                glow_stroke(ctx, lambda cc: (cc.move_to(bx - 9 * bp, by - 9 * bp), cc.line_to(bx + 9 * bp, by + 9 * bp),
                                             cc.move_to(bx + 9 * bp, by - 9 * bp), cc.line_to(bx - 9 * bp, by + 9 * bp)), a * bp, 3, bc)
            else:
                glow_stroke(ctx, lambda cc: (cc.move_to(bx - 10 * bp, by), cc.line_to(bx - 3 * bp, by + 8 * bp),
                                             cc.line_to(bx + 11 * bp, by - 9 * bp)), a * bp, 3.4, bc)
    if c.get("label"):
        label(ctx, c["label"], x, y + h / 2 + 44, 26, a, col)


def counter(ctx, c, t):
    at = c.get("at", 0.3); d = c.get("dur", 1.4)
    a = ease((t - at) / 0.3)
    if a <= 0:
        return
    p = ease_out((t - at) / d)
    v = c.get("from", 0) + (c["to"] - c.get("from", 0)) * p
    x, y = c.get("x", 540), c.get("y", 520)
    if c.get("label"):
        label(ctx, c["label"], x, y - c.get("size", 120) * 0.95, 28, a)
    txt = fmt_num(v, c.get("prefix", ""), c.get("suffix", ""))
    display(ctx, ("*" + txt + "*") if c.get("accent") else txt, x, y, c.get("size", 120), a, maxw=c.get("maxw", 900))


def grid(ctx, g, t, gt):
    at = g.get("at", 0.3); y0 = g.get("y", 700)
    days = "MTWTFSS"
    rows = g.get("rows", [])
    bw, gap = 92, 14
    x0 = W / 2 - (7 * bw + 6 * gap) / 2
    for r, row in enumerate(rows):
        ra = ease((t - at - r * 0.35) / 0.4)
        if ra <= 0:
            continue
        y = y0 + r * 230
        if row.get("label"):
            label(ctx, row["label"], W / 2, y - 64, 28, ra)
        for i in range(7):
            x = x0 + i * (bw + gap)
            label(ctx, days[i], x + bw / 2, y - 18, 20, ra * 0.8)
            fa = ease((t - at - r * 0.35 - 0.1 - i * 0.08) / 0.25)
            on = (row.get("fill") or [0] * 7)[i]
            col = WHITE if on else (0.42, 0.42, 0.45)
            glow_stroke(ctx, lambda cc, xx=x: rrect(cc, xx, y, bw, 120, 12), ra, 3, col)
            if fa > 0:
                ic = row.get("icon", "briefcase") if on else row.get("off_icon", "")
                if on == 2:
                    ic = row.get("icon2", "heart")
                if ic:
                    icon(ctx, ic, x + bw / 2, y + 60, 0.78 * back(fa), ra * fa, ACCENT if on == 2 else col)


def _curve(kind, p, n_frac=1.0):
    """normalised value 0..1 of a growth curve at progress p."""
    if kind == "linear":
        return p
    if kind == "late":          # nothing for the first third, then steady saving with interest
        q = clamp((p - 0.22) / 0.78)
        return (math.exp(2.0 * q) - 1) / (math.exp(2.0) - 1) if q > 0 else 0.0
    if kind == "flat":
        return 0.0
    return (math.exp(3.2 * p) - 1) / (math.exp(3.2) - 1)       # compound


def chart(ctx, ch, t, gt):
    at = ch.get("at", 0.3); d = ch.get("dur", 2.6)
    a = ease((t - at) / 0.3)
    if a <= 0:
        return
    p = ease((t - at) / d)
    y1 = ch.get("y", 1250); hh = ch.get("h", 520); x0, x1 = 150, 960
    glow_stroke(ctx, lambda c: (c.move_to(x0, y1 - hh - 20), c.line_to(x0, y1), c.line_to(x1 + 20, y1)), a * 0.8, 2.6, SOFT)
    labs = ch.get("x_labels", [])
    for i, l in enumerate(labs):
        lx = x0 + (x1 - x0) * (i / max(1, len(labs) - 1)) if len(labs) > 1 else x0
        label(ctx, l, lx, y1 + 46, 24, a)
    top = max(ln["to"] for ln in ch["lines"])
    for k, ln in enumerate(ch["lines"]):
        hero = ln.get("hero"); col = ACCENT if hero else WHITE
        pts = []
        n = 80
        for i in range(int(n * p) + 1):
            q = i / n
            pts.append((x0 + (x1 - x0) * q, y1 - hh * (ln["to"] / top) * _curve(ln.get("curve", "compound"), q)))
        if len(pts) > 1:
            glow_stroke(ctx, lambda c: ([c.move_to(*pts[0])] + [c.line_to(*q) for q in pts[1:]]), a, 5 if hero else 3.6, col)
            ex, ey = pts[-1]
            ctx.save(); ctx.arc(ex, ey, 9, 0, 2 * math.pi); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.fill(); ctx.restore()
            v = ln["to"] * _curve(ln.get("curve", "compound"), len(pts) / (n + 1)) if p < 1 else ln["to"]
            lyo = -40 if k == 0 else 50
            txt = fmt_num(v, ch.get("prefix", ""), ch.get("suffix", ""))
            ctx.select_font_face(DISPLAY); ctx.set_font_size(46)
            tw = ctx.text_extents(txt).x_advance
            tx = min(ex - tw / 2, W - 40 - tw)
            ctx.move_to(tx, ey + lyo); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.show_text(txt)
            label(ctx, ln.get("label", ""), tx, ey + lyo + (34 if k else -54), 22, a, col if hero else SOFT, anchor="l")


def draw(ctx, scene, t, dur, style, gt):
    ctx.set_source_surface(background()); ctx.paint()
    fade_in = 1.0 if scene.get("hook") else ease(t / 0.35)
    figs = scene.get("figures", [])
    for f in figs:
        if f.get("spot", True):
            spotlight(ctx, f.get("x", 540), ease((t - f.get("at", 0)) / 0.4) * (0.45 if f.get("dim") else 1.0) * fade_in)
    floor_line(ctx, fade_in)
    g = scene.get("grid")
    if g:
        grid(ctx, g, t, gt)
    ch = scene.get("chart")
    if ch:
        chart(ctx, ch, t, gt)
    for c in scene.get("cards", []):
        card(ctx, c, t, gt)
    for f in figs:
        fa = ease((t - f.get("at", 0)) / 0.4) * fade_in
        pawn(ctx, f.get("x", 540), f.get("scale", 1.3), fa, f.get("who", "pawn"), f.get("act", "idle"), gt, f.get("dim", False))
        if f.get("label"):
            label(ctx, f["label"], f.get("x", 540), FLOOR + 70, 28, fa, ACCENT if f.get("hero") else SOFT)
    for c in scene.get("counters", []):
        counter(ctx, c, t)
    if scene.get("title"):
        ta = 1.0 if scene.get("hook") else ease((t - scene.get("title_at", 0.1)) / 0.4)
        y = scene.get("title_y", 300)
        for i, ln in enumerate(scene["title"]):
            display(ctx, ln, W / 2, y + i * 104 + (1 - ta) * 16, 92, ta)
    if scene.get("caption"):
        ca = ease((t - scene.get("caption_at", 0.8)) / 0.45)
        if ca > 0:
            display(ctx, scene["caption"], W / 2, 1620 + (1 - ca) * 14, 62, ca, maxw=960)
    if scene.get("slogan"):
        sa = ease((t - scene.get("slogan_at", 1.2)) / 0.5)
        if sa > 0:
            for i, ln in enumerate(scene["slogan"]):
                display(ctx, ln, W / 2, 1600 + i * 80, 64, sa, maxw=960)
    if scene.get("note"):
        label(ctx, scene["note"], W / 2, 1830, 20, 0.85 * fade_in, (0.55, 0.55, 0.57), track=0.12)
    if not scene.get("hook"):
        d = max(0.0, (t - (dur - 0.22)) / 0.22)
        if d > 0:
            ctx.set_source_rgba(0, 0, 0, clamp(d) * 0.9); ctx.paint()


def validate(script, errs):
    for k, s in enumerate(script.get("scenes", [])):
        if s.get("type") != "mono":
            continue
        p = "scene %d: " % k
        for f in s.get("figures", []):
            if f.get("who", "pawn") not in ("pawn", "grandpa", "child"): errs.append(p + "mono figure who: pawn, grandpa, child")
            if f.get("act", "idle") not in ("idle", "cheer", "slump", "walk", "phone"): errs.append(p + "mono figure act")
            if len(f.get("label", "")) > 18: errs.append(p + "mono label max 18 chars")
        for c in s.get("cards", []):
            if c.get("icon") not in ICONS: errs.append(p + "mono icon, one of " + ", ".join(ICONS))
        for c in s.get("counters", []):
            if "to" not in c: errs.append(p + "counter needs to")
        if s.get("chart") and not s["chart"].get("lines"): errs.append(p + "chart needs lines")
