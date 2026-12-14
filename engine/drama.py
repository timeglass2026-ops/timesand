"""DRAMA format (owner 2026-12-01): a silent mini-drama told in speech bubbles, Grandpa's own memory.

The owner sent a reference short (dad + child on a dark stage, speech bubbles, a clock on top, one small money sum,
a black beat, a two-line lesson) and said "this kind of meaningful video is perfect for time management". We keep the
FORMAT (dialogue in bubbles, time stamps that jump, one twist, one sum, a quiet beat, two-line lesson) and draw it in
our own TimeGlass MONO look. What is ours and different:
- The story is ALWAYS Grandpa's own memory: it opens and closes with Grandpa in his rocking chair and the grandchild
  on the floor; in the flashback young Grandpa wears his flat cap ({"who": "young"}) so viewers know it is him.
- Bubbles are our dark glass bubbles with a white rim, the words type in letter by letter (soft key ticks).
- Name tags float over heads with a gold dot; time chips show day/year + big time with a turning clock.
- Reflective floor, warm golden light for the happy turn, gentle camera, soft fades on time jumps.
- Happy / grateful ending: the lesson is learned in time (owner rule), never only tragedy.

Scene {"type": "drama", "duration": 3.4,
  "place": "living",                                   optional mono backdrop (mono.PLACES)
  "time": {"big": "7:40 PM", "small": "TUESDAY - 1986", "at": 0.0},       top time chip (jump = soft fade in)
  "figures": [{"who": "young"|"pawn"|"child"|"grandpa"|"grandpa_chair", "x": 540, "act": "idle"|..|"kneel"|"sit",
               "tag": "GRANDPA, 34", "from": 900, "to": 700, "move_at": 0, "move_dur": 1.4, "scale": 1.25, "at": 0,
               "down_at": 1.2 (sitting child puts the phone down), "warm": true (gold rim)}],
  "bubbles": [{"by": 1, "text": "Dad, my play is Friday!", "at": 0.3}],    by = index in figures
  "things": [{"prop": "desk", "x": 760, "at": 0.0, "accent": false, "glow": false, "anim": "pop"}],
              props: drama.PROPS + legend.PROPS (line art; accent = gold)
  "calc": {"parts": ["18 YEARS", "=", "*936 WEEKENDS*"], "y": 820, "at": 0.3, "step": 0.5},
  "title": ["They don't remember", "*the money.*"], "title_y": 300, "title_at": 0.4,   two-line lesson / hook line
  "dark": 0.0..1.0 (black beat: the stage fades away), "warm": true (golden light: the happy turn),
  "tally": {"text": "LATER", "n": 3, "from": 2, "at": 1.4, "y": 560},   running count of a repeated word (pops + shakes)
  "call_line": [0, 1] (dashed phone line between two figures; figure "call": true = phone at the ear), "zoom": 1.16,
  "slogan": ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"], "slogan_at": 1.2, "note": "...", "hook": true}
No narration: music + sound effects; the bubbles are the dialogue (watch-with-sound-off friendly).
"""
import math
import cairo
import mono as M
import legend as L

TYPES = ("drama",)
W, H, FLOOR = M.W, M.H, M.FLOOR
GOLD = M.ACCENT
WARM = (1.0, 0.72, 0.36)
PROPS = ("bed", "window", "doorway", "table", "chair", "stage", "seats", "ticket", "sofa", "tv", "cake", "jar", "laptop",
         "swing", "ball", "bag", "phone")
WHO = ("young", "pawn", "child", "grandpa", "grandpa_chair", "hero")
ACTS = M.ACTS + ("kneel", "sit")
clamp, ease, ease_out, back = M.clamp, M.ease, M.ease_out, M.back


# ---------------------------------------------------------------- props
def prop(ctx, p, t, gt):
    name = p.get("prop")
    if name in L.PROPS:
        return L.prop(ctx, p, t, gt)
    at = p.get("at", -1.0)                    # no "at": already there when the scene starts (no pop on every cut)
    q = (t - at) / 0.45
    if q <= 0:
        return
    x, y, s = p.get("x", 540), p.get("y", FLOOR), p.get("s", 1.0)
    col = GOLD if p.get("accent") else (0.90, 0.90, 0.93)
    a = ease(q) * p.get("alpha", 1.0)
    ctx.save()
    if p.get("anim", "pop") == "pop":
        k = back(q); ctx.translate(x, y); ctx.scale(k, k); ctx.translate(-x, -y)
    u = s
    paths = []

    def Ln(*pts):
        def P(c):
            c.move_to(x + pts[0][0] * u, y + pts[0][1] * u)
            for px, py in pts[1:]:
                c.line_to(x + px * u, y + py * u)
        return P

    def R(x0, y0, w, h, r=6):
        return lambda c: M.rrect(c, x + x0 * u, y + y0 * u, w * u, h * u, r * u)

    def C(cx, cy, r):
        return lambda c: (c.new_sub_path(), c.arc(x + cx * u, y + cy * u, r * u, 0, 2 * math.pi))

    if name == "bed":
        paths += [Ln((-200, 0), (-200, -170)), Ln((200, 0), (200, -110)), Ln((-200, -70), (200, -70)),
                  R(-200, -110, 400, 40, 10), R(-180, -150, 90, 40, 16)]
    elif name == "window":                    # night window with a moon (or sun with "day": true)
        paths += [R(-90, -110, 180, 220, 8), Ln((0, -110), (0, 110)), Ln((-90, 0), (90, 0))]
        g = cairo.RadialGradient(x + 30 * u, y - 50 * u, 2, x + 30 * u, y - 50 * u, 110 * u)
        c0 = (1.0, 0.86, 0.5) if p.get("day") else (0.75, 0.82, 1.0)
        g.add_color_stop_rgba(0, c0[0], c0[1], c0[2], 0.30 * a); g.add_color_stop_rgba(1, c0[0], c0[1], c0[2], 0)
        ctx.set_source(g); ctx.arc(x + 30 * u, y - 50 * u, 110 * u, 0, 2 * math.pi); ctx.fill()
        if p.get("day"):
            M.glow_fill(ctx, C(30, -50, 26), a, (1.0, 0.86, 0.5), blur=(20, 10, 4))
        else:
            moon = lambda c: (c.new_sub_path(), c.arc(x + 30 * u, y - 50 * u, 26 * u, 0.9, 0.9 + 1.25 * math.pi),
                              c.arc_negative(x + 42 * u, y - 60 * u, 22 * u, 0.9 + 1.25 * math.pi, 0.9))
            M.glow_fill(ctx, moon, a, (0.92, 0.94, 1.0), blur=(18, 9, 4))
    elif name == "doorway":                   # warm light pouring out of an open door
        g = cairo.LinearGradient(x - 70 * u, 0, x + 70 * u, 0)
        g.add_color_stop_rgba(0, 1.0, 0.80, 0.48, 0.85 * a); g.add_color_stop_rgba(1, 1.0, 0.92, 0.70, 0.95 * a)
        ctx.save(); ctx.rectangle(x - 70 * u, y - 330 * u, 140 * u, 330 * u); ctx.set_source(g); ctx.fill(); ctx.restore()
        ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.14)
        r = cairo.RadialGradient(0, 0, 4, 0, 0, 380 * u)
        r.add_color_stop_rgba(0, 1.0, 0.78, 0.45, 0.45 * a); r.add_color_stop_rgba(1, 1.0, 0.78, 0.45, 0)
        ctx.set_source(r); ctx.arc(0, 0, 380 * u, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        halo = cairo.RadialGradient(x, y - 160 * u, 10, x, y - 160 * u, 300 * u)
        halo.add_color_stop_rgba(0, 1.0, 0.8, 0.5, 0.18 * a); halo.add_color_stop_rgba(1, 1.0, 0.8, 0.5, 0)
        ctx.set_source(halo); ctx.arc(x, y - 160 * u, 300 * u, 0, 2 * math.pi); ctx.fill()
    elif name == "table":
        paths += [Ln((-170, -150), (170, -150)), Ln((-150, -150), (-150, 0)), Ln((150, -150), (150, 0))]
    elif name == "chair":
        f = -1 if p.get("flip") else 1
        paths += [Ln((-50 * f, -110), (50 * f, -110)), Ln((-44 * f, -110), (-44 * f, 0)), Ln((44 * f, -110), (44 * f, 0)),
                  Ln((-50 * f, -110), (-56 * f, -260))]
    elif name == "stage":                     # school stage: platform + curtains
        paths += [R(-260, -60, 520, 60, 4), Ln((-300, -560), (300, -560))]
        for sg in (-1, 1):
            paths.append(lambda c, sg=sg: (c.move_to(x + sg * 300 * u, y - 560 * u),
                                            c.curve_to(x + sg * 250 * u, y - 400 * u, x + sg * 290 * u, y - 200 * u, x + sg * 250 * u, y - 60 * u)))
            paths.append(lambda c, sg=sg: (c.move_to(x + sg * 230 * u, y - 560 * u),
                                            c.curve_to(x + sg * 200 * u, y - 480 * u, x + sg * 250 * u, y - 420 * u, x + sg * 300 * u, y - 400 * u)))
    elif name == "seats":                     # a row of audience chairs; "empty": index of the one empty glowing seat
        n = p.get("n", 5); e = p.get("empty", -1)
        for i in range(n):
            cx = (i - (n - 1) / 2) * 96
            P = lambda c, cx=cx: (c.move_to(x + (cx - 34) * u, y - 80 * u), c.line_to(x + (cx + 34) * u, y - 80 * u),
                                  c.move_to(x + (cx - 30) * u, y - 80 * u), c.line_to(x + (cx - 30) * u, y),
                                  c.move_to(x + (cx + 30) * u, y - 80 * u), c.line_to(x + (cx + 30) * u, y),
                                  c.move_to(x + (cx - 34) * u, y - 80 * u), c.line_to(x + (cx - 34) * u, y - 170 * u),
                                  c.line_to(x + (cx + 34) * u, y - 170 * u), c.line_to(x + (cx + 34) * u, y - 80 * u))
            M.glow_stroke(ctx, P, a * (1.0 if i == e else 0.55), 3.6 if i == e else 3.0, GOLD if i == e else col)
            if i != e:                        # a seated audience head
                M.glow_fill(ctx, lambda c, cx=cx: (c.new_sub_path(), c.arc(x + cx * u, y - 205 * u, 26 * u, 0, 2 * math.pi)),
                            a * 0.35, (0.75, 0.75, 0.78), blur=(10, 5, 2))
        if 0 <= e < n and p.get("sign"):
            M.label(ctx, p["sign"], x + (e - (n - 1) / 2) * 96 * u, y - 120 * u, 18, a, GOLD, track=0.1)
    elif name == "ticket":                    # glowing paper ticket, floats a little
        fy = math.sin(gt * 2.2) * 6
        tk = lambda c: (M.rrect(c, x - 70 * u, y - 44 * u + fy, 140 * u, 88 * u, 10 * u))
        M.glow_stroke(ctx, tk, a, 3.6, GOLD)
        M.glow_stroke(ctx, lambda c: (c.move_to(x + 30 * u, y - 44 * u + fy), c.line_to(x + 30 * u, y + 44 * u + fy)), a * 0.7, 2.0, GOLD)
        M.label(ctx, p.get("text", "ADMIT 1"), x - 18 * u, y + 8 * u + fy, 16, a, GOLD, track=0.08)
    elif name == "sofa":
        paths += [R(-200, -120, 400, 70, 18), R(-220, -170, 40, 150, 14), R(180, -170, 40, 150, 14), R(-180, -220, 360, 100, 20),
                  Ln((-190, -20), (-190, 0)), Ln((190, -20), (190, 0))]
    elif name == "tv":
        paths += [R(-130, -330, 260, 170, 10), Ln((-40, -160), (-60, -120)), Ln((40, -160), (60, -120)), R(-150, -120, 300, 120, 6)]
        g = cairo.RadialGradient(x, y - 245 * u, 2, x, y - 245 * u, 200 * u)
        g.add_color_stop_rgba(0, 0.6, 0.8, 1, 0.22 * a * (0.8 + 0.2 * math.sin(gt * 11))); g.add_color_stop_rgba(1, 0.6, 0.8, 1, 0)
        ctx.set_source(g); ctx.arc(x, y - 245 * u, 200 * u, 0, 2 * math.pi); ctx.fill()
    elif name == "cake":
        paths += [R(-90, -90, 180, 90, 10), R(-60, -150, 120, 60, 8)]
        for i in range(3):
            cx = -30 + i * 30
            paths.append(Ln((cx, -150), (cx, -180)))
            fl = 1 + 0.15 * math.sin(gt * 14 + i)
            M.glow_fill(ctx, lambda c, cx=cx, fl=fl: (c.new_sub_path(), c.arc(x + cx * u, y - 192 * u, 8 * u * fl, 0, 2 * math.pi)),
                        a, WARM, blur=(16, 8, 3))
    elif name == "jar":
        paths += [R(-60, -170, 120, 170, 22), R(-48, -196, 96, 26, 6)]
        n = p.get("n", 6)
        for i in range(n):
            cx, cy = -30 + (i % 3) * 30, -24 - (i // 3) * 26
            M.glow_stroke(ctx, lambda c, cx=cx, cy=cy: (c.new_sub_path(), c.arc(x + cx * u, y + cy * u, 11 * u, 0, 2 * math.pi)), a, 2.6, GOLD)
    elif name == "laptop":
        paths += [Ln((-90, 0), (90, 0), (110, -10)), Ln((-70, 0), (-90, -120), (70, -120), (90, 0))]
        g = cairo.RadialGradient(x, y - 70 * u, 2, x, y - 70 * u, 150 * u)
        g.add_color_stop_rgba(0, 0.6, 0.8, 1, 0.28 * a); g.add_color_stop_rgba(1, 0.6, 0.8, 1, 0)
        ctx.set_source(g); ctx.arc(x, y - 70 * u, 150 * u, 0, 2 * math.pi); ctx.fill()
    elif name == "swing":
        sw = math.sin(gt * 2.0) * 0.25 * p.get("swing", 1.0)
        paths += [Ln((-160, 0), (-120, -420), (120, -420), (160, 0))]
        px, py = x + math.sin(sw) * 300 * u, y - 420 * u + math.cos(sw) * 300 * u
        paths.append(lambda c: (c.move_to(x - 40 * u, y - 420 * u), c.line_to(px - 40 * u, py), c.move_to(x + 40 * u, y - 420 * u),
                                c.line_to(px + 40 * u, py), c.move_to(px - 50 * u, py), c.line_to(px + 50 * u, py)))
    elif name == "ball":
        bo = abs(math.sin(gt * 4)) * 40 * p.get("bounce", 1.0)
        paths += [lambda c: (c.new_sub_path(), c.arc(x, y - 34 * u - bo, 34 * u, 0, 2 * math.pi)),
                  lambda c: (c.move_to(x - 34 * u, y - 34 * u - bo), c.curve_to(x - 10 * u, y - 10 * u - bo, x + 10 * u, y - 10 * u - bo, x + 34 * u, y - 34 * u - bo))]
    elif name == "bag":                       # work briefcase
        paths += [R(-60, -90, 120, 90, 8), Ln((-24, -90), (-24, -110), (24, -110), (24, -90))]
    elif name == "phone":                     # a phone lying on the floor / table, glowing or dark
        on = p.get("on", True)
        ctx.save(); M.rrect(ctx, x - 30 * u, y - 12 * u, 60 * u, 12 * u, 3 * u)
        ctx.set_source_rgba(0.55, 0.75, 1.0, (0.9 if on else 0.35) * a); ctx.fill(); ctx.restore()
    for P in paths:
        M.glow_stroke(ctx, P, a, p.get("lw", 4.0), col)
    if p.get("label"):
        M.label(ctx, p["label"], x, FLOOR + 70, 24, a, GOLD if p.get("accent") else M.SOFT)
    ctx.restore()


# ---------------------------------------------------------------- figures
def young(ctx, x, s, a, act, gt, dim=False):
    """Young Grandpa: a pawn with Grandpa's flat cap (no beard yet), so viewers know the memory is his."""
    r = M.pawn(ctx, x, s, a, "pawn", act, gt, dim)
    if not r:
        return
    hx, hy = r; k = s

    def cap(c):
        c.move_to(hx - 44 * k, hy - 8 * k)
        c.curve_to(hx - 40 * k, hy - 52 * k, hx + 36 * k, hy - 56 * k, hx + 44 * k, hy - 14 * k)
        c.curve_to(hx + 62 * k, hy - 12 * k, hx + 70 * k, hy - 4 * k, hx + 66 * k, hy)
        c.line_to(hx - 44 * k, hy - 2 * k); c.close_path()
    ctx.save()
    for wd, al in ((16, 0.10), (6, 0.5), (3.0, 1.0)):
        ctx.new_path(); cap(ctx); ctx.set_source_rgba(1, 1, 1, al * a * (0.45 if dim else 1)); ctx.set_line_width(wd); ctx.stroke()
    ctx.new_path(); cap(ctx); ctx.set_source_rgba(0.012, 0.012, 0.016, a); ctx.fill()
    ctx.set_source_rgba(0.75, 0.75, 0.78, 0.5 * a); ctx.set_line_width(2.2 * k)
    ctx.move_to(hx - 40 * k, hy - 3 * k); ctx.line_to(hx + 62 * k, hy - 1 * k); ctx.stroke()
    ctx.restore()


def head_xy(f, x, t):
    """where a figure's head is (for its tag and bubble)."""
    who, act = f.get("who", "pawn"), f.get("act", "idle")
    s = f.get("scale", 1.25)
    if who == "grandpa_chair":
        k = f.get("scale", 1.25)
        return x + 8 * k, FLOOR - 360 * k
    if who == "child" and f.get("_sitting"):
        k = f.get("scale", 1.15)
        return x - 4 * k, FLOOR - 196 * k
    k = s * (0.72 if who == "child" else 1.0)
    top = 255 * k
    if act == "kneel":
        top *= 0.72
    elif act == "sit":
        top *= 0.80
    return x, FLOOR - top


def figure(ctx, f, x, s, a, act, gt, figs, t):
    who = f.get("who", "pawn")
    if who == "grandpa_chair":
        return L.rocking_grandpa(ctx, x, f.get("scale", 1.25), a, gt, f.get("talk", True))
    if who == "child" and f.get("_sitting"):
        return L.sitting_child(ctx, x, f.get("scale", 1.15), a, gt, act == "phone", clamp((t - f.get("down_at", 99)) / 0.6))
    sq = {"kneel": 0.72, "sit": 0.80}.get(act)
    if sq:
        ctx.save(); ctx.translate(x, FLOOR); ctx.scale(1, sq); ctx.translate(-x, -FLOOR)
        act = "idle"
    if who == "young":
        young(ctx, x, s, a, act, gt, f.get("dim", False))
    elif who == "hero":                       # a real, famous person: faceless ember figure, never a likeness
        L.hero(ctx, x, s, a, act, gt)
    else:
        M.pawn(ctx, x, s, a, who, act, gt, f.get("dim", False), f.get("face"))
    if sq:
        ctx.restore()


def tag(ctx, txt, x, y, a, gold=False):
    """name tag over a head: small spaced caps + a gold dot."""
    if a <= 0 or not txt:
        return
    col = GOLD if gold else (0.92, 0.92, 0.94)
    M.label(ctx, txt, x, y - 26, 30, a, col, track=0.16)
    M.glow_fill(ctx, lambda c: (c.new_sub_path(), c.arc(x, y - 2, 6, 0, 2 * math.pi)), a, GOLD, blur=(12, 6, 2))


# ---------------------------------------------------------------- bubbles
def _wrap(ctx, txt, maxw):
    lines_, cur = [], ""
    for w_ in txt.split():
        if ctx.text_extents((cur + " " + w_).strip()).x_advance > maxw and cur:
            lines_.append(cur); cur = w_
        else:
            cur = (cur + " " + w_).strip()
    lines_.append(cur)
    return lines_


def bubble(ctx, b, hx, hy, t):
    """Studio card bubble (dark, hairline; the key line gets an orange rim); the words type in."""
    at = b.get("at", 0.3)
    q = (t - at) / 0.32
    if q <= 0:
        return
    txt = b["text"]
    ctx.select_font_face(M.LABEL, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(46)
    lines_ = _wrap(ctx, txt, 600)
    tw = max(ctx.text_extents(l).x_advance for l in lines_)
    bw, bh = tw + 70, 60 * len(lines_) + 40
    tail_y = hy - 70
    bx = clamp(hx - bw / 2 + b.get("dx", 0), 40, W - 40 - bw)
    by = tail_y - 30 - bh
    tx = clamp(hx, bx + 40, bx + bw - 40)
    sc = back(clamp(q))
    a = ease(clamp(q))
    out = b.get("out")
    if out is not None and t > out:
        a *= 1 - ease((t - out) / 0.3)
    if a <= 0:
        return
    ctx.save(); ctx.translate(tx, tail_y); ctx.scale(sc, sc); ctx.translate(-tx, -tail_y)

    def P(c):
        M.rrect(c, bx, by, bw, bh, 28)
        c.move_to(tx - 18, by + bh); c.line_to(tx, tail_y); c.line_to(tx + 18, by + bh)
    M.ios_card(ctx, P, a, hair=not b.get("gold"))      # 2026-12-14: the Studio card (dark #1c1c1e, hairline)
    if b.get("gold"):                                  # the key line: a thin Studio-orange rim
        ctx.save(); P(ctx); ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], 0.9 * a); ctx.set_line_width(2.4); ctx.stroke(); ctx.restore()
    # typewriter: ~26 characters a second, starting with the pop
    n = int(max(0.0, t - at - 0.05) * 26) + 1
    left = n
    col = GOLD if b.get("gold") else M.WHITE
    for i, l in enumerate(lines_):
        shown = l[:max(0, left)]; left -= len(l) + 1
        if shown:
            ctx.move_to(bx + 35, by + 68 + i * 60); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.show_text(shown)
    ctx.restore()


def bubble_chars(b):
    return len(b.get("text", ""))


# ---------------------------------------------------------------- overlays
def time_chip(ctx, tm, t, gt, hook=False):
    a = 1.0 if hook else ease((t - tm.get("at", 0.0)) / 0.45)
    if a <= 0:
        return
    y = max(tm.get("y", 300), 300)      # owner 2026-12-09: the small line stays below the platform's top bar
    dy = (1 - a) * 18
    if tm.get("small"):
        M.label(ctx, tm["small"], W / 2, y - 70 + dy, 26, a * 0.85, M.SOFT, track=0.26)
    if tm.get("big"):
        tw = M.display(ctx, tm["big"], W / 2 + 34, y + 30 + dy, 88, a)
        cx, cy = W / 2 + 34 - tw / 2 - 52, y + dy
        M.glow_stroke(ctx, lambda c: (c.new_sub_path(), c.arc(cx, cy, 26, 0, 2 * math.pi)), a, 3.0)
        an = gt * 2.6
        M.glow_stroke(ctx, lambda c: (c.move_to(cx, cy), c.line_to(cx + math.sin(an) * 18, cy - math.cos(an) * 18),
                                      c.move_to(cx, cy), c.line_to(cx + math.sin(an / 12) * 11, cy - math.cos(an / 12) * 11)), a, 3.0, GOLD)


def calc(ctx, cc, t):
    parts = cc.get("parts", [])
    at, step = cc.get("at", 0.3), cc.get("step", 0.5)
    y = cc.get("y", 820)
    ctx.select_font_face(M.DISPLAY, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    size = cc.get("size", 76)
    ctx.set_font_size(size)
    gap = 26
    ws = [ctx.text_extents(p_.replace("*", "")).x_advance for p_ in parts]
    tot = sum(ws) + gap * (len(parts) - 1)
    if tot > 980:
        size *= 980 / tot; ws = [w_ * 980 / tot for w_ in ws]; gap *= 980 / tot; tot = 980
    x = W / 2 - tot / 2
    for i, (p_, w_) in enumerate(zip(parts, ws)):
        q = (t - at - i * step) / 0.35
        if q > 0:
            a = ease(clamp(q)); k = 1 + 0.25 * (1 - ease_out(clamp(q)))
            cx = x + w_ / 2
            ctx.save(); ctx.translate(cx, y); ctx.scale(k, k); ctx.translate(-cx, -y)
            M.display(ctx, p_, cx, y, size, a, maxw=2000)
            ctx.restore()
        x += w_ + gap


def tally(ctx, tl, t, gt):
    """running count of a repeated word, top right: \u201cLATER\u201d x 4 (pops, shakes, red)."""
    at = tl.get("at", 0.4)
    a = ease((t + 0.3) / 0.3) if tl.get("hook") else 1.0
    n_from, n = tl.get("from", tl.get("n", 1) - 1), tl.get("n", 1)
    q = clamp((t - at) / 0.25)
    v = n if t >= at else n_from
    x, y = tl.get("x", 540), tl.get("y", 560)
    col = (1.0, 0.36, 0.30) if tl.get("color", "red") == "red" else GOLD
    M.label(ctx, tl.get("text", "LATER"), x, y - tl.get("size", 110) - 16, 30, a * 0.9, col, track=0.3)   # 2026-12-10: gap
    k = 1.0 + 0.45 * (1 - ease_out(q)) if t >= at else 1.0
    txt = tl.get("fmt", "\u00d7 {n}").format(n=format(int(v), ","))
    ctx.save(); ctx.translate(x, y - 30); ctx.scale(k, k); ctx.translate(-x, -(y - 30))
    old = M.ACCENT; M.ACCENT = col
    M.display(ctx, "*" + txt + "*", x, y, tl.get("size", 110), a)
    M.ACCENT = old
    ctx.restore()


def phone_glow(ctx, hx, hy, gt, a):
    px, py = hx - 34, hy + 30
    ctx.save(); M.rrect(ctx, px - 10, py - 20, 20, 38, 5); ctx.set_source_rgba(0.55, 0.75, 1.0, 0.9 * a); ctx.fill(); ctx.restore()
    g = cairo.RadialGradient(px, py, 2, px, py, 90)
    g.add_color_stop_rgba(0, 0.6, 0.8, 1, 0.30 * a * (0.8 + 0.2 * math.sin(gt * 9))); g.add_color_stop_rgba(1, 0.6, 0.8, 1, 0)
    ctx.set_source(g); ctx.arc(px, py, 90, 0, 2 * math.pi); ctx.fill()


def call_line(ctx, h1, h2, t, gt, a):
    """dashed arc between two people on a phone call, with a dot running along it."""
    (x1, y1), (x2, y2) = h1, h2
    mx, my = (x1 + x2) / 2, min(y1, y2) - 220
    r = ease(clamp(t / 0.5))
    ctx.save(); ctx.set_dash([10, 10], -gt * 40); ctx.set_line_width(3.0); ctx.set_source_rgba(0.6, 0.8, 1.0, 0.7 * a * r)
    ctx.move_to(x1 + 50, y1); ctx.curve_to(x1 + 60, my, x2 - 60, my, x2 - 50, y2); ctx.stroke(); ctx.restore()


def warm_light(ctx, a, x=540):
    if a <= 0:
        return
    g = cairo.RadialGradient(x, FLOOR - 220, 20, x, FLOOR - 220, 620)
    g.add_color_stop_rgba(0, 1.0, 0.70, 0.32, 0.34 * a); g.add_color_stop_rgba(0.5, 1.0, 0.62, 0.25, 0.12 * a)
    g.add_color_stop_rgba(1, 1.0, 0.6, 0.2, 0)
    ctx.set_source(g); ctx.paint()


# ---------------------------------------------------------------- draw
def draw(ctx, scene, t, dur, style, gt):
    L.LABEL_A = 1 - ease((t - scene.get("slogan_at", 1.2) + 0.35) / 0.3) if scene.get("slogan") else 1.0
    M.paint_bg(ctx, gt)
    hook = scene.get("hook")
    jump = scene.get("time") and not hook
    fade_in = 1.0 if hook else 0.6 + 0.4 * ease(t / (0.3 if jump else 0.16))
    dark = clamp(scene.get("dark", 0.0) * ease((t - scene.get("dark_at", 0.0)) / 0.6)) if scene.get("dark") else 0.0
    stage_a = fade_in * (1 - dark)
    figs = [dict(f) for f in scene.get("figures", [])]
    has_chair = any(f.get("who") == "grandpa_chair" for f in figs)
    for f in figs:
        if f.get("who") == "child" and has_chair and f.get("sit", True):
            f["_sitting"] = True
    z = scene.get("zoom", 1.16) + scene.get("push", 0.05) * ease(t / max(1.0, dur))
    z += 0.07 * (1 - ease_out(t / 0.35)) if not hook else 0.0           # punch-in on every cut
    for b in scene.get("bubbles", []):
        bt = t - b.get("at", 0.3)
        if 0 <= bt < 0.4:
            z += 0.03 * (1 - ease_out(bt / 0.4))
    sx = sy = 0.0
    for st_ in [scene.get("tally")] if scene.get("tally") else []:
        e = max(0.0, 1 - (t - st_.get("at", 0.4)) / 0.3) if t >= st_.get("at", 0.4) else 0.0
        sx, sy = math.sin(gt * 63) * 12 * e, math.cos(gt * 57) * 9 * e
    cy0 = FLOOR - 340
    T = lambda px, py: (W / 2 + sx + (px - W / 2) * z, cy0 + sy + (py - cy0) * z)
    ctx.save(); ctx.translate(0, -M.LIFT); ctx.translate(W / 2 + sx, cy0 + sy); ctx.scale(z, z); ctx.translate(-W / 2, -cy0)
    if scene.get("warm"):
        wx = scene.get("warm_x", 540)
        warm_light(ctx, stage_a * ease((t - scene.get("warm_at", 0.2)) / 0.8), wx)
    M.place(ctx, M.scene_place(scene), stage_a * 0.5, gt)
    for f in figs:
        if f.get("spot", True) and f.get("who") != "grandpa_chair":
            M.spotlight(ctx, M.fig_x(f, t)[0], (1.0 if not f.get("at") else ease((t - f.get("at", 0)) / 0.35)) * stage_a * (0.5 if f.get("dim") else 1.0))
    if has_chair:
        gx = next(f for f in figs if f.get("who") == "grandpa_chair").get("x", 360)
        M.spotlight(ctx, gx + 80, stage_a, 60, 300)
    M.floor_line(ctx, stage_a)
    # everything that stands on the floor goes into one layer so it can be reflected
    ctx.push_group()
    for p in scene.get("things", []):
        if p.get("y", FLOOR) >= FLOOR - 2 and p.get("prop") not in ("window",):
            prop(ctx, p, t, gt)
    pos = []
    # owner 2026-12-02: figures act out the moment; a figure that is speaking in a bubble talks with its hands
    speaking = {b.get("by") for b in scene.get("bubbles", []) if b.get("at", 0) <= t <= b.get("at", 0) + 0.4 + len(b.get("text", "")) / 26}
    acts = M.acts_for(dict(scene, narration=" ".join(b.get("text", "") for b in scene.get("bubbles", []))), figs)
    for i, f in enumerate(figs):
        fa = 1.0 if not f.get("at") else ease((t - f.get("at", 0)) / 0.35)   # no blink on cuts
        x, moving = M.fig_x(f, t)
        act = acts[i]
        if "act" not in f and i in speaking and act == "idle":
            act = "talk"
        if moving and act != "run":
            act = "walk"
        figure(ctx, f, x, f.get("scale", 1.25), fa, act, gt, figs, t)
        pos.append((x, fa))
    layer = ctx.pop_group()
    ctx.save(); ctx.rectangle(0, 0, W, FLOOR + 14); ctx.clip(); ctx.set_source(layer); ctx.paint_with_alpha(stage_a); ctx.restore()
    # reflection on the glossy floor
    ctx.save(); ctx.rectangle(0, FLOOR + 14, W, 260); ctx.clip()
    ctx.translate(0, 2 * FLOOR + 6); ctx.scale(1, -1); ctx.set_source(layer)
    m = cairo.LinearGradient(0, FLOOR, 0, FLOOR - 260)
    m.add_color_stop_rgba(0, 0, 0, 0, 0.20 * stage_a); m.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.mask(m); ctx.restore()
    for p in scene.get("things", []):
        if p.get("y", FLOOR) < FLOOR - 2 or p.get("prop") == "window":
            prop(ctx, p, t, gt)
    for e in scene.get("fx", []):
        M.fx(ctx, e, t, gt)
    heads = []
    bubble_on = max([ease((t - b.get("at", 0.3) + 0.15) / 0.25) for b in scene.get("bubbles", [])] or [0.0])
    for f, (x, fa) in zip(figs, pos):
        hx, hy = head_xy(f, x, t)
        heads.append((hx, hy))
        if f.get("tag"):          # owner 2026-12-10 "texts overlap": a name tag gives way while a bubble talks
            tag(ctx, f["tag"], hx, hy - 18, fa * stage_a * (1 - bubble_on), f.get("tag_gold", f.get("who") in ("young", "grandpa", "grandpa_chair")))
            if bubble_on > 0 and f.get("who") != "grandpa_chair":     # ... and moves under the feet
                gold_ = f.get("tag_gold", f.get("who") in ("young", "grandpa"))
                M.label(ctx, f["tag"], x, FLOOR + 70, 26, fa * stage_a * bubble_on * L.LABEL_A, GOLD if gold_ else M.SOFT)
        elif f.get("label"):
            M.label(ctx, f["label"], x, FLOOR + 70, 26, fa * stage_a, M.SOFT)
    for f, (hx, hy) in zip(figs, heads):
        if f.get("call"):
            phone_glow(ctx, hx, hy, gt, stage_a)
    if scene.get("call_line") and len(heads) >= 2:
        i, j = scene["call_line"]
        call_line(ctx, heads[i], heads[j], t, gt, stage_a)
    ctx.restore()
    for b in scene.get("bubbles", []):
        i = b.get("by", 0)
        if 0 <= i < len(heads):
            hx, hy = T(*heads[i])
            lift = (60 if figs[i].get("tag") else 0) * z
            ctx.save(); ctx.push_group()
            bubble(ctx, b, hx, hy - lift, t)
            ctx.pop_group_to_source(); ctx.paint_with_alpha(1 - dark); ctx.restore()
    if scene.get("tally"):
        tally(ctx, scene["tally"], t, gt)
    if scene.get("time"):
        time_chip(ctx, scene["time"], t, gt, hook)
    if scene.get("calc"):
        calc(ctx, scene["calc"], t)
    for c in scene.get("counters", []):
        M.counter(ctx, c, t)
    if scene.get("title"):
        ta = 1.0 if hook else ease((t - scene.get("title_at", 0.3)) / 0.5)
        y = scene.get("title_y", 300)
        if scene.get("time"):              # owner 2026-12-10 "texts overlap": the title goes under the time chip
            y = max(y, max(scene["time"].get("y", 300), 300) + (150 if scene["time"].get("big") else 60))
        for i, ln in enumerate(scene["title"]):
            la = ta if i == 0 else (1.0 if hook else ease((t - scene.get("title_at", 0.3) - 0.7 * i) / 0.5))
            M.display(ctx, ln, W / 2, y + i * 104 + (1 - la) * 16, scene.get("title_size", 84), la)
    if scene.get("slogan"):
        sa = ease((t - scene.get("slogan_at", 1.2)) / 0.5)
        if sa > 0:
            for i, ln in enumerate(scene["slogan"]):
                M.display(ctx, ln, M.TEXT_CX, M.slogan_y(scene) + i * 70, 60, sa, maxw=M.TEXT_W)
    if scene.get("note"):
        M.note(ctx, scene["note"], 0.85 * fade_in)
    if not hook and t < 0.06:                 # tiny light flash on the cut (no dark dips)
        ctx.set_source_rgba(1, 0.95, 0.88, 0.10 * (1 - t / 0.06)); ctx.paint()


def sfx_events(scene, dur, first=False):
    ev = []
    if scene.get("hook"):
        ev.append((0.02, "boom", 0.4))
    elif scene.get("time"):
        ev.append((0.05, "clock", 0.22))
    elif not first:
        ev.append((0.0, "swish", 0.16))
    if scene.get("place") in ("park", "playground"):
        ev.append((0.3, "birds", 0.12))
    for p in scene.get("things", []):
        if p.get("prop") == "doorway":
            ev.append((p.get("at", 0.0) + 0.05, "door", 0.25))
        elif p.get("accent"):
            ev.append((p.get("at", 0.0) + 0.05, "sparkle", 0.26))
    for b in scene.get("bubbles", []):
        at = b.get("at", 0.3)
        ev.append((at, "pop", 0.22))
        n = bubble_chars(b)
        for i in range(0, n, 3):                       # soft key ticks while the words type in
            ev.append((at + 0.05 + i / 26.0, "tick", 0.045))
    if scene.get("calc"):
        cc = scene["calc"]
        for i, _ in enumerate(cc.get("parts", [])):
            ev.append((cc.get("at", 0.3) + i * cc.get("step", 0.5), "pop" if i < len(cc["parts"]) - 1 else "ding", 0.3))
    if scene.get("warm"):
        ev.append((scene.get("warm_at", 0.2), "rise", 0.22))
    if scene.get("tally"):
        ev.append((scene["tally"].get("at", 0.4), "buzz", 0.32))
    if scene.get("call_line"):
        ev.append((0.1, "phone", 0.22))
    if scene.get("dark"):
        ev.append((scene.get("dark_at", 0.0), "heart", 0.3))
    if scene.get("title") and not scene.get("hook"):
        ev.append((scene.get("title_at", 0.3), "chime", 0.28))
    if scene.get("slogan"):
        ev.append((scene.get("slogan_at", 1.2), "chime", 0.36))
    for f in scene.get("figures", []):
        if f.get("down_at") is not None:
            ev.append((f["down_at"], "pop", 0.22))
        if "from" in f and "to" in f:
            mt = f.get("move_at", f.get("at", 0.0))
            for i in range(int(f.get("move_dur", 1.6) / 0.38)):
                ev.append((mt + i * 0.38, "step", 0.10))
    for s in scene.get("sfx", []):
        ev.append((float(s[1]) if len(s) > 1 else 0.2, s[0], float(s[2]) if len(s) > 2 else 0.3))
    return [(t, n, g) for t, n, g in ev if t < dur]


def validate(script, errs):
    for k, s in enumerate(script.get("scenes", [])):
        if s.get("type") != "drama":
            continue
        p = "scene %d: " % k
        figs = s.get("figures", [])
        for f in figs:
            if f.get("who", "pawn") not in WHO: errs.append(p + "drama figure who: " + ", ".join(WHO))
            if f.get("act", "idle") not in ACTS: errs.append(p + "drama figure act: " + ", ".join(ACTS))
            if len(f.get("tag", "")) > 16: errs.append(p + "drama tag max 16 chars")
        for b in s.get("bubbles", []):
            if not b.get("text"): errs.append(p + "bubble needs text")
            if len(b.get("text", "")) > 48: errs.append(p + "bubble max 48 chars: " + b.get("text", ""))
            if not 0 <= b.get("by", 0) < len(figs): errs.append(p + "bubble by = index of a figure in this scene")
        for x in s.get("things", []):
            if x.get("prop") not in PROPS + L.PROPS: errs.append(p + "drama prop, one of " + ", ".join(PROPS + L.PROPS))
        if s.get("place") and s["place"] not in M.PLACES: errs.append(p + "drama place, one of " + ", ".join(M.PLACES))
        for e in s.get("fx", []):
            if e.get("kind") not in M.FX: errs.append(p + "drama fx kind, one of " + ", ".join(M.FX))
        if s.get("calc") and len(s["calc"].get("parts", [])) < 2: errs.append(p + "calc needs 2+ parts")
        if s.get("narration"): errs.append(p + "drama has no narration: the bubbles are the dialogue")
