"""PULSE look (owner 2026-12-02, from a black-and-white "money edit" reference short): a beat-cut montage.
No narrator: every picture cuts ON THE BEAT of our own "vault" track (engine/music.py: quiet eerie intro, riser,
hard drop with 808s). Black & white like an old film (grain, flicker, vignette), white glowing line art, Inter (Studio look),
one gold accent. Before the drop the shots breathe slowly; from the drop every beat punches the picture.
Grandpa (rocking chair, flat cap, beard, cane) and the grandchild open and close every video.

Script: {"format": "pulse", "music": "vault", "bpm": 108, "scenes": [...]}   bpm 100-116, a new one per video
Scene {"type": "pulse", "beats": 2,                    length in beats (1-8); the engine turns it into seconds
  "shot": "number"|"grandpa"|"icon"|"machine"|"head"|"rain"|"stack"|"chart"|"bill"|"slam",
  "drop": true,                                         the first scene of the drop (exactly one per video)
  "hook": true,                                         scene 1: visible from the first frame
  "text": ["SMALL CAPS LINE", "*BIG LINE*"],            big words slammed in (Inter Display Black, *orange*)
  "tag": "THE PRICE OF ONE COFFEE A DAY",               small caps line
  "counter": {"to": 576790, "from": 0, "prefix": "$", "suffix": "", "dur": 1.2},
  "icon": "cup",  "times": "x 365",                    shot icon: a big icon + the multiplier slammed in
  "bill": {"value": "ONE HOUR"},                        shot bill: close-up of our banknote of time
  "chart": {...mono chart...}, "stack": {"n": 5},       shot chart / stack
  "say": "Small every day beats big someday.",          shot grandpa: his line (caption under him)
  "phone": true, "down": true,                          shot grandpa: the child holds a phone / puts it down
  "slogan": ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"], "note": "EXAMPLE: 7% A YEAR. NOT PROMISED."}
"""
import math
import random
import cairo
import mono as M
import legend as L

W, H = M.W, M.H
FLOOR = M.FLOOR
TYPES = ("pulse",)
SHOTS = ("number", "grandpa", "icon", "machine", "head", "rain", "stack", "chart", "bill", "slam")
GREY = (0.78, 0.78, 0.80)
clamp, ease, ease_out = M.clamp, M.ease, M.ease_out


# ---------------------------------------------------------------- film look
_GRAIN = []


def grain_frames():
    if _GRAIN:
        return _GRAIN
    rnd = random.Random(11)
    for k in range(6):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 3, H // 3)
        c = cairo.Context(s)
        for _ in range(5200):
            x, y = rnd.uniform(0, W / 3), rnd.uniform(0, H / 3)
            v = rnd.random()
            c.set_source_rgba(v, v, v, rnd.uniform(0.05, 0.22))
            c.rectangle(x, y, 1, 1); c.fill()
        for _ in range(3):                                   # a few film scratches
            x = rnd.uniform(0, W / 3)
            c.set_source_rgba(1, 1, 1, rnd.uniform(0.04, 0.09)); c.set_line_width(0.6)
            c.move_to(x, 0); c.line_to(x + rnd.uniform(-6, 6), H / 3); c.stroke()
        _GRAIN.append(s)
    return _GRAIN


def film(ctx, gt):
    # owner 2026-12-09 "nagyon pixeles": hard 3x3 px grain at 24 changes a second became blocks after YouTube's
    # compression. Softer grain (smoothed, fainter, 12 changes a second) keeps the film look without the blocks.
    fr = grain_frames()[int(gt * 12) % 6]
    ctx.save(); ctx.scale(3, 3); ctx.set_source_surface(fr); ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(0.22); ctx.restore()
    fl = 0.035 * math.sin(gt * 41.0) * math.sin(gt * 7.3)    # projector flicker
    if fl > 0:
        ctx.set_source_rgba(1, 1, 1, fl * 0.5); ctx.paint()
    else:
        ctx.set_source_rgba(0, 0, 0, -fl); ctx.paint()
    g = cairo.RadialGradient(W / 2, H / 2, 380, W / 2, H / 2, 1180)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.82)
    ctx.set_source(g); ctx.paint()


# ---------------------------------------------------------------- props
def banknote(ctx, cx, cy, w, rot=0.0, a=1.0, value="ONE HOUR", detail=1.0, col=GREY):
    """Our own banknote of TIME: guilloche border, an hourglass in the oval, 'THE BANK OF TIME'."""
    if a <= 0:
        return
    h = w * 0.43
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot)
    ctx.set_source_rgba(0.06, 0.06, 0.065, 0.92 * a); M.rrect(ctx, -w / 2, -h / 2, w, h, w * 0.02); ctx.fill()
    lw = max(1.2, w * 0.006)
    M.glow_stroke(ctx, lambda c: M.rrect(c, -w / 2, -h / 2, w, h, w * 0.02), a, lw * 1.3, col)
    M.glow_stroke(ctx, lambda c: M.rrect(c, -w / 2 + w * 0.04, -h / 2 + w * 0.04, w - w * 0.08, h - w * 0.08, w * 0.01), a * 0.7, lw, col)
    if detail > 0.5:                                          # guilloche waves in the border
        for k in range(3):
            def wave(c, k=k):
                n = 90
                for i in range(n + 1):
                    x = -w / 2 + w * 0.06 + (w * 0.88) * i / n
                    y = -h / 2 + w * 0.025 + math.sin(i * 0.9 + k * 2.1) * w * 0.008
                    (c.move_to if i == 0 else c.line_to)(x, y)
                for i in range(n + 1):
                    x = -w / 2 + w * 0.06 + (w * 0.88) * i / n
                    y = h / 2 - w * 0.025 + math.sin(i * 0.9 + k * 2.1) * w * 0.008
                    (c.move_to if i == 0 else c.line_to)(x, y)
            ctx.save(); wave(ctx); ctx.set_line_width(lw * 0.5); ctx.set_source_rgba(col[0], col[1], col[2], 0.45 * a); ctx.stroke(); ctx.restore()
        for r in range(8):                                    # rosette rings round the oval
            ctx.save(); ctx.scale(1, 1.25); ctx.arc(0, 0, w * (0.13 + r * 0.008), 0, 2 * math.pi); ctx.restore()
            ctx.set_line_width(lw * 0.4); ctx.set_source_rgba(col[0], col[1], col[2], 0.25 * a); ctx.stroke()
    # oval + hourglass emblem
    ctx.save(); ctx.scale(1, 1.25); ctx.new_path(); ctx.arc(0, 0, w * 0.12, 0, 2 * math.pi); ctx.restore()
    ctx.set_line_width(lw * 1.4); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.stroke()
    s = w * 0.065
    M.glow_stroke(ctx, lambda c: (c.move_to(-s, -s * 1.5), c.line_to(s, -s * 1.5), c.line_to(-s * 0.15, 0), c.line_to(s, s * 1.5),
                                  c.line_to(-s, s * 1.5), c.line_to(s * 0.15, 0), c.close_path()), a, lw * 1.2, col)
    ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1], M.ACCENT[2], 0.8 * a)
    ctx.move_to(-s * 0.7, s * 1.45); ctx.line_to(s * 0.7, s * 1.45); ctx.line_to(0, s * 0.6); ctx.close_path(); ctx.fill()
    if detail > 0.3:
        ctx.select_font_face(M.LABEL, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for txt, fy, fs, xx in (("THE BANK OF TIME", -h / 2 + w * 0.1, w * 0.04, 0), (value, h / 2 - w * 0.085, w * 0.045, -w * 0.27),
                                ("1", -h / 2 + w * 0.12, w * 0.07, -w * 0.38), ("1", -h / 2 + w * 0.12, w * 0.07, w * 0.38),
                                ("NO REFUNDS", h / 2 - w * 0.085, w * 0.022, w * 0.3), ("TG 000001", -h / 2 + w * 0.19, w * 0.022, w * 0.3)):
            ctx.set_font_size(fs); e = ctx.text_extents(txt)
            ctx.move_to(xx - e.x_advance / 2, fy); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.show_text(txt)
    ctx.restore()


def coin(ctx, x, y, r, a, spin=0.0, col=M.ACCENT):
    sx = max(0.12, abs(math.cos(spin)))
    ctx.save(); ctx.translate(x, y); ctx.scale(sx, 1)
    ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.set_source_rgba(0.05, 0.05, 0.05, a); ctx.fill_preserve()
    ctx.set_line_width(r * 0.14); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.stroke()
    ctx.arc(0, 0, r * 0.68, 0, 2 * math.pi); ctx.set_line_width(r * 0.06); ctx.stroke()
    ctx.restore()


def mini_clock(ctx, x, y, r, a, gt):
    M.glow_stroke(ctx, lambda c: (c.new_sub_path(), c.arc(x, y, r, 0, 2 * math.pi)), a, max(1.5, r * 0.1))
    for ang, ln in ((gt * 2.0, 0.75), (gt * 0.3, 0.5)):
        M.glow_stroke(ctx, lambda c, ang=ang, ln=ln: (c.move_to(x, y), c.line_to(x + math.sin(ang) * r * ln, y - math.cos(ang) * r * ln)), a, max(1.5, r * 0.1))


def machine(ctx, t, value, gt, prefix="$", suffix=""):
    """line-art money-counting machine: notes flick through, the display races."""
    cx, cy = W / 2, 1040
    bw, bh = 700, 420
    M.glow_stroke(ctx, lambda c: (c.move_to(cx - bw / 2, cy + bh / 2), c.line_to(cx - bw / 2 + 60, cy - bh / 2),
                                  c.line_to(cx + bw / 2 - 60, cy - bh / 2), c.line_to(cx + bw / 2, cy + bh / 2), c.close_path()), 1, 4.2)
    M.glow_stroke(ctx, lambda c: (c.move_to(cx - 230, cy - bh / 2), c.line_to(cx - 260, cy - bh / 2 - 120),
                                  c.move_to(cx + 230, cy - bh / 2), c.line_to(cx + 260, cy - bh / 2 - 120)), 1, 3.6)
    # notes in the hopper, flicking
    for i in range(9):
        jit = math.sin(gt * 60 + i * 1.7) * 3
        y = cy - bh / 2 - 20 - i * 11 + jit
        M.glow_stroke(ctx, lambda c, y=y: (c.move_to(cx - 220, y), c.line_to(cx + 220, y)), 0.8, 2.4, GREY)
    for i in range(5):                                         # notes shooting out of the front
        p = ((gt * 3.2 + i / 5) % 1)
        banknote(ctx, cx + 30 * math.sin(i * 2), cy + bh / 2 + 30 + p * 260, 360, 0.05 * math.sin(i * 3), (1 - p) * 0.9, detail=0.4)
    # display window
    M.rrect(ctx, cx - 250, cy - 70, 500, 140, 14); ctx.set_source_rgba(0.0, 0.0, 0.0, 1); ctx.fill()
    M.glow_stroke(ctx, lambda c: M.rrect(c, cx - 250, cy - 70, 500, 140, 14), 1, 3.0, GREY)
    txt = M.fmt_num(value, prefix, suffix)
    ctx.select_font_face(M.LABEL, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(78)
    e = ctx.text_extents(txt)
    ctx.move_to(cx - e.x_advance / 2, cy + 28); ctx.text_path(txt)
    ctx.set_line_width(10); ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1], M.ACCENT[2], 0.18); ctx.stroke_preserve()
    ctx.set_source_rgba(*M.ACCENT, ); ctx.fill()
    for i, lab in enumerate(("BATCH", "ADD", "COUNT")):
        bx = cx - 200 + i * 200
        M.glow_stroke(ctx, lambda c, bx=bx: M.rrect(c, bx - 60, cy + 110, 120, 50, 10), 0.8, 2.4, GREY)
        M.label(ctx, lab, bx, cy + 145, 20, 0.8)


def head(ctx, t, gt, a=1.0):
    """X-ray side head, the skull full of spinning coins and clocks (he thought in years, not days)."""
    cx, cy, k = 540, 1000, 1.75
    def P(x, y):
        return cx + x * k, cy + y * k
    def outline(c):
        c.move_to(*P(-150, 40)); c.curve_to(*P(-200, -60), *P(-170, -240), *P(-20, -270))
        c.curve_to(*P(110, -280), *P(190, -200), *P(180, -90))           # crown -> forehead
        c.curve_to(*P(180, -60), *P(200, -40), *P(220, 0))                # brow -> nose
        c.line_to(*P(190, 20)); c.curve_to(*P(196, 40), *P(186, 50), *P(190, 66))   # lips
        c.curve_to(*P(194, 96), *P(170, 120), *P(120, 122))              # chin
        c.curve_to(*P(70, 124), *P(40, 110), *P(20, 150))                # jaw
        c.line_to(*P(20, 300)); c.move_to(*P(-150, 40)); c.curve_to(*P(-130, 120), *P(-110, 180), *P(-100, 300))
    M.glow_stroke(ctx, outline, a, 5.0)
    for i in range(6):                                                    # spine
        y = 160 + i * 26
        M.glow_stroke(ctx, lambda c, y=y: M.rrect(c, *P(-60, y), 50 * k, 18 * k, 6), a * 0.55, 2.4, GREY)
    # skull clip, coins + clocks swirl inside
    ctx.save()
    ctx.new_path(); ctx.save(); ctx.translate(*P(0, -110)); ctx.scale(1.0, 0.82); ctx.arc(0, 0, 165 * k, 0, 2 * math.pi); ctx.restore(); ctx.clip()
    rnd = random.Random(4)
    fill = ease(t / 0.5)
    n = int(60 * fill)
    for i in range(n):
        ang = rnd.uniform(0, 2 * math.pi) + gt * rnd.uniform(0.3, 0.9)
        rr = rnd.uniform(0, 150) * k
        x, y = P(0, -110)
        x += math.cos(ang) * rr; y += math.sin(ang) * rr * 0.8 + (1 - ease(clamp((t - i * 0.008) / 0.3))) * -300
        if i % 5 == 0:
            mini_clock(ctx, x, y, rnd.uniform(20, 34), 0.85 * a, gt + i)
        else:
            coin(ctx, x, y, rnd.uniform(22, 36), 0.95 * a, gt * 3 + i)
    ctx.restore()
    g = cairo.RadialGradient(*P(0, -110), 20, *P(0, -110), 300 * k)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.08 * a); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(g); ctx.paint()


def slam(ctx, lines, t, y=900, size=108, at=0.0, a=1.0):
    for i, ln in enumerate(lines):
        p = clamp((t - at - i * 0.12) / 0.16)
        if p <= 0:
            continue
        s = 1.35 - 0.35 * ease_out(p)
        sz = size if i == len(lines) - 1 or len(lines) == 1 else size * 0.62
        yy = y + i * size * 1.02 - (len(lines) - 1) * size * 0.5
        mid = yy > M.SAFE["col_top"]          # beside the like/comment column: narrower, a bit to the left
        cx, mw = (M.TEXT_CX, M.TEXT_W) if mid else (W / 2, 980)
        ctx.save(); ctx.translate(cx, yy); ctx.scale(s, s); ctx.translate(-cx, -yy)
        M.display(ctx, ln, cx, yy, sz, a * ease(p), maxw=mw / (s if mid else 1.0))
        ctx.restore()


# ---------------------------------------------------------------- scene
def beat_info(style, gt):
    bpm = float(getattr(style, "bpm", 0) or 108)
    beat = 60.0 / bpm
    drop = getattr(style, "drop_t", None)
    post = drop is not None and gt >= drop
    return beat, drop, post


def draw(ctx, scene, t, dur, style, gt):
    beat, drop, post = beat_info(style, gt)
    bp = (gt % beat) / beat
    shot = scene.get("shot", "slam")
    hook = scene.get("hook")
    a = 1.0
    ctx.set_source_surface(M.background()); ctx.paint()
    # camera: slow push before the drop; a punch on every beat (and a shake on the drop) after it
    if post:
        z = 1.0 + 0.045 * math.exp(-bp * 7) + 0.02 * ease(t / max(dur, 0.5))
        sh = 14 * math.exp(-(gt - drop) * 5) if drop is not None else 0
        ox, oy = math.sin(gt * 90) * sh, math.cos(gt * 77) * sh
    else:
        z = 1.0 + 0.06 * ease(t / max(dur, 0.5)); ox = oy = 0
    ctx.save(); ctx.translate(0, -M.LIFT); ctx.translate(W / 2 + ox, H / 2 + oy); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2)
    if shot == "grandpa":
        M.spotlight(ctx, 400, a, 40, 170); M.spotlight(ctx, 720, 0.6 * a, 30, 130)
        M.floor_line(ctx, a)
        L.rocking_grandpa(ctx, 400, scene.get("scale", 1.3), a, gt, True)
        dn = clamp((t - 0.25) / 0.6) if scene.get("down") else 0.0
        L.sitting_child(ctx, 720, 1.25, a, gt, scene.get("phone", True) or scene.get("down"), dn)
        if scene.get("down") and dn > 0.6:
            g = cairo.RadialGradient(560, FLOOR - 200, 20, 560, FLOOR - 200, 520)
            g.add_color_stop_rgba(0, M.ACCENT[0], M.ACCENT[1], M.ACCENT[2], 0.12 * ease((dn - 0.6) / 0.4))
            g.add_color_stop_rgba(1, M.ACCENT[0], M.ACCENT[1], M.ACCENT[2], 0)
            ctx.set_source(g); ctx.paint()
    elif shot == "icon":
        M.spotlight(ctx, W / 2, a, 60, 260); M.floor_line(ctx, 0.6)
        p = ease_out(clamp(t / 0.35))
        M.icon(ctx, scene.get("icon", "coin"), W / 2, 980 - (1 - p) * 40, 3.2 * (0.85 + 0.15 * p), p,
               M.ACCENT if scene.get("gold") else M.WHITE)
    elif shot == "machine":
        c = scene.get("counter", {})
        p = ease_out(clamp((t - c.get("at", 0.0)) / c.get("dur", dur)))
        machine(ctx, t, c.get("from", 0) + (c.get("to", 0) - c.get("from", 0)) * p, gt, c.get("prefix", "$"), c.get("suffix", ""))
    elif shot == "head":
        head(ctx, t, gt)
    elif shot == "rain":
        rnd = random.Random(scene.get("seed", 3))
        for i in range(26):
            depth = rnd.uniform(0.35, 1.0)
            x = rnd.uniform(-40, W + 40); sp = 700 + 900 * depth
            y = -300 + ((t + rnd.uniform(0, 3)) * sp) % (H + 600)
            banknote(ctx, x, y, 300 * depth + 60, math.sin(gt * 2 + i) * 0.5, 0.35 + 0.6 * depth, detail=depth, col=GREY)
    elif shot == "stack":
        sk = scene.get("stack", {})
        n = sk.get("n", 5)
        for j in range(n):
            x = 540 + (j - (n - 1) / 2) * 190
            hgt = int(6 + 22 * ((j + 1) / n) ** 2)
            for i in range(hgt):
                q = (t - 0.05 * j - i * 0.025) / 0.18
                if q <= 0:
                    break
                yy = FLOOR - i * 16 - (1 - ease_out(clamp(q))) * 60
                M.glow_stroke(ctx, lambda c, yy=yy, x=x: M.rrect(c, x - 80, yy - 14, 160, 14, 3), ease(clamp(q)), 2.2,
                              M.ACCENT if (j == n - 1 and i == hgt - 1) else GREY)
        M.floor_line(ctx, a)
    elif shot == "chart":
        M.chart(ctx, scene["chart"], t, gt)
    elif shot == "bill":
        p = ease(t / max(dur, 0.5))
        w = 1700 + 500 * p
        banknote(ctx, W / 2 + 260 - 520 * p, 940, w, -0.08 + 0.05 * p, 1.0, scene.get("bill", {}).get("value", "ONE HOUR"))
    elif shot == "number":
        g = cairo.RadialGradient(W / 2, 880, 30, W / 2, 880, 520)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.06); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(g); ctx.paint()
    ctx.restore()
    # ---- words on top (not zoomed: they stay sharp and readable)
    c = scene.get("counter")
    if c and shot != "machine":
        at = c.get("at", 0.0)
        p = ease_out(clamp((t - at) / c.get("dur", 1.2))) if not (hook and c.get("instant")) else 1.0
        v = c.get("from", 0) + (c["to"] - c.get("from", 0)) * p
        size = c.get("size", 170 if shot == "number" else 120)
        y = c.get("y", 920 if shot == "number" else 560)
        punch = 1.0 + (0.05 * math.exp(-bp * 7) if post else 0)
        ctx.save(); ctx.translate(W / 2, y); ctx.scale(punch, punch); ctx.translate(-W / 2, -y)
        txt = M.fmt_num(v, c.get("prefix", ""), c.get("suffix", ""))
        M.display(ctx, ("*" + txt + "*") if (c.get("accent") or p >= 1 and post) else txt, W / 2, y, size, 1.0 if hook else ease(t / 0.15), maxw=1000)
        ctx.restore()
    if scene.get("tag"):
        ly = scene.get("label_y", 700 if shot == "number" else 330)
        M.label(ctx, scene["tag"], W / 2, ly, 34, 1.0 if hook else ease((t - 0.05) / 0.25), GREY)
    if scene.get("times"):
        slam(ctx, [scene["times"]], t, min(scene.get("times_y", 1420), 1420), 130, 0.18)
    if scene.get("text"):
        ty = scene.get("text_y", {"grandpa": 420, "head": 360, "machine": 450, "rain": 900, "slam": 920,
                                  "bill": 1400, "chart": 420, "stack": 470, "icon": 420, "number": 1100}.get(shot, 900))
        slam(ctx, scene["text"], t, max(M.title_y({}, 262), min(ty, 1420)), scene.get("size", 104), scene.get("text_at", 0.05))
    if scene.get("say"):
        sa = ease((t - scene.get("say_at", 0.2)) / 0.3)
        if sa > 0:
            M.display(ctx, scene["say"], M.TEXT_CX, M.CAPTION_Y + (1 - sa) * 14, 60, sa, maxw=M.TEXT_W)
    if scene.get("slogan"):
        sa = ease((t - scene.get("slogan_at", 0.4)) / 0.4)
        for i, ln in enumerate(scene["slogan"]):
            M.display(ctx, ln, M.TEXT_CX, M.slogan_y(scene) + i * 70, 62, sa, maxw=M.TEXT_W)
    if scene.get("note"):
        M.note(ctx, scene["note"], 0.85)
    film(ctx, gt)
    # cut accents: a white flash on every cut after the drop, a big one on the drop; a black dip before it
    if t < 0.14 and not hook:
        if scene.get("drop"):
            ctx.set_source_rgba(1, 1, 1, 0.9 * (1 - t / 0.14)); ctx.paint()
        elif post:
            ctx.set_source_rgba(1, 1, 1, 0.28 * (1 - t / 0.14)); ctx.paint()
        else:
            ctx.set_source_rgba(0, 0, 0, 0.6 * (1 - t / 0.14)); ctx.paint()
    if scene.get("drop") and t < 0.45:                           # the drop: a ring of light bursts out
        r = 120 + 1400 * ease_out(t / 0.45)
        ctx.arc(W / 2, H / 2, r, 0, 2 * math.pi); ctx.set_line_width(30 * (1 - t / 0.45))
        ctx.set_source_rgba(1, 1, 1, 0.5 * (1 - t / 0.45)); ctx.stroke()


def sfx_events(scene, dur, first=False):
    shot = scene.get("shot", "slam")
    ev = []
    if not first:
        ev.append((0.0, "whoosh", 0.10))
    if scene.get("counter"):
        for i in range(10):
            ev.append((0.05 + i * 0.08, "tick", 0.07))
        ev.append((min(dur - 0.1, scene["counter"].get("dur", 1.2)), "cash", 0.25))
    if shot == "rain":
        ev.append((0.1, "coin", 0.18))
    if scene.get("times") or scene.get("text"):
        ev.append((0.18, "pop", 0.14))
    if scene.get("down"):
        ev.append((0.4, "pop", 0.2))
    return [(t, n, g) for t, n, g in ev if t < dur]


def validate(script, errs):
    sc = [s for s in script.get("scenes", []) if s.get("type") == "pulse"]
    if not sc:
        return
    bpm = script.get("bpm", 108)
    if not 90 <= float(bpm) <= 130: errs.append("pulse: bpm 90-130")
    if sum(1 for s in sc if s.get("drop")) != 1: errs.append("pulse: exactly one scene has \"drop\": true")
    before = 0.0
    for s in script.get("scenes", []):
        if s.get("drop"):
            if before % 4: errs.append("pulse: the drop must start on a bar (beats before it = 8, 12 or 16)")
            break
        before += float(s.get("beats", 2)) if s.get("type") == "pulse" else 0
    for k, s in enumerate(script.get("scenes", [])):
        if s.get("type") != "pulse":
            continue
        p = "scene %d: " % k
        if s.get("shot", "slam") not in SHOTS: errs.append(p + "pulse shot, one of " + ", ".join(SHOTS))
        if not 1 <= float(s.get("beats", 2)) <= 8: errs.append(p + "pulse beats 1-8")
        if s.get("shot") == "icon" and s.get("icon", "coin") not in M.ICONS: errs.append(p + "pulse icon, one of " + ", ".join(M.ICONS))
        if s.get("shot") == "chart" and not (s.get("chart") or {}).get("lines"): errs.append(p + "pulse chart needs lines")
        if s.get("counter") and "to" not in s["counter"]: errs.append(p + "pulse counter needs to")
        if len(s.get("say", "")) > 60: errs.append(p + "pulse say max 60 chars")
