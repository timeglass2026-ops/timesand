"""LEGEND format (owner 2026-12-01): Grandpa tells the TRUE story of a remarkable person, fast and punchy.

Inspired by the pacing of a reference short the owner sent (black stage, white line art, one warm-coloured hero,
one or two big words on top that follow the voice, a new picture every 2-3 seconds), drawn entirely in our own
TimeGlass MONO look: Inter (Studio look), white line art, gold/ember accent, our Grandpa (flat cap, beard, cane, rocking chair).
Real people are NEVER drawn with their likeness: the hero is a faceless ember-coloured pawn; no logos, no brands.

Scene {"type": "legend", "duration": 3,
  "narration": "A janitor left eight million dollars.",      spoken + shown as kinetic top captions (2-3 words)
  "hl": ["janitor", "eight", "million"],                      words drawn in the accent colour
  "punch": ["nobody"],                                        max 1 word: slams in alone, huge (refs 2026-12-02)
  "score"/"tick"/"follow": see mono.py                        running scoreboard, time counter, follow tap
  "place": "street",                                          optional mono backdrop (mono.PLACES)
  "figures": [{"who": "hero"|"pawn"|"child"|"grandpa"|"grandpa_chair", "x": 540, "act": "idle", "label": "RONALD",
               "from": 300, "to": 700, "move_at": 0, "move_dur": 1.6, "scale": 1.3, "at": 0}],
  "things": [{"prop": "pump", "x": 760, "y": 1380, "s": 1.0, "at": 0.3, "accent": false, "label": "GAS",
             "anim": "pop"|"draw"|"rise"|"slide"}],                line-art objects standing at (x, y = their base)
  "year": {"to": 1921, "from": 1921, "x": 540, "y": 760, "at": 0.2, "dur": 1.2},   calendar page with a rolling year
  "name": {"text": "RONALD READ", "sub": "1921 - 2014", "y": 820, "at": 0.2},       name plate with turning rings
  "stamp": {"text": "NOBODY KNEW.", "x": 540, "y": 980, "at": 1.0, "rot": -8},    slams in with a shake
  "route": {"points": [[300, 900, "N. AFRICA"], [560, 760, "ITALY"], [820, 940, "PACIFIC"]], "at": 0.3},
  "stack": {"x": 720, "n": 14, "at": 0.4, "label": "5 INCHES"},                    pile of paper certificates
  "counters": [... mono counters ...], "cards": [... mono cards ...], "fx": [... mono fx ...],
  "note": "EXAMPLE: 7% A YEAR. NOT PROMISED.",
  "slogan": ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"], "slogan_at": 1.0,
  "shake": true, "push": 0.05}
Grandpa (rocking chair) opens and closes every legend video; the child sits on the floor (act "phone" -> puts it down).
"""
import math
import re
import cairo
import mono as M

TYPES = ("legend",)
W, H, FLOOR = M.W, M.H, M.FLOOR
EMBER = (1.0, 0.58, 0.20)           # the hero colour (TimeGlass orange-gold)
EMBER_HI = (1.0, 0.78, 0.42)
PROPS = ("pump", "broom", "store", "farmhouse", "car", "jacket", "axe", "safe", "chart", "scroll", "hospital",
         "library", "newspaper", "desk", "factory", "garage", "books", "lamp", "bank", "house", "bike", "plane",
         "clock", "rocket", "pen", "door")
WHO = ("hero", "pawn", "child", "grandpa", "grandpa_chair")
ANIMS = ("pop", "draw", "rise", "slide")


def clamp(x, a=0.0, b=1.0):
    return M.clamp(x, a, b)


ease, ease_out, back = M.ease, M.ease_out, M.back


# ---------------------------------------------------------------- kinetic top caption
def _chunks(text):
    words = text.split()
    out, cur = [], []
    for w in words:
        cur.append(w)
        n = sum(len(x) for x in cur) + len(cur) - 1
        if len(cur) >= 3 or n >= 13 or re.search(r"[.,!?;:]$", w):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def _norm(w):
    return re.sub(r"[^a-z0-9$]", "", w.lower())


def kinetic(ctx, scene, t, dur):
    text = (scene.get("narration") or "").strip()
    if not text:
        return
    hl = {_norm(x) for x in scene.get("hl", [])}
    ch = _chunks(text)
    weights = [sum(len(w) for w in c) + 3 for c in ch]
    t0, t1 = 0.22, max(0.6, dur - 0.45)            # the voice runs from ~0.25 s to the end of the scene
    tot = float(sum(weights)); acc = 0.0; k = len(ch) - 1; ks = t0
    for i, wgt in enumerate(weights):
        st = t0 + (t1 - t0) * acc / tot
        if t < st + (t1 - t0) * wgt / tot:
            k, ks = i, st
            break
        acc += wgt
    else:
        ks = t0 + (t1 - t0) * (tot - weights[-1]) / tot
    punch = {_norm(x) for x in scene.get("punch", [])}
    cx, mw = M.title_cx(scene), M.title_w(scene)      # owner 2026-12-10 "texts overlap": keep clear of the YEAR chip
    p = clamp((t - ks) / 0.14)
    if punch and any(_norm(w) in punch for w in ch[k]):
        # PUNCH word (references 2026-12-02: "TRAP", "NOT.", "DEADLINE."): the one word alone, huge, slammed in
        w = next(w for w in ch[k] if _norm(w) in punch).upper()
        sc = 1.0 + 0.45 * (1 - ease_out(clamp((t - ks) / 0.18)))
        y = scene.get("cap_y", 300) + 20
        ctx.save(); ctx.translate(cx, y); ctx.scale(sc, sc); ctx.translate(-cx, -y)
        M.display(ctx, "*" + w + "*", cx, y, 168, 1.0, maxw=min(960, mw) / sc)
        ctx.restore()
        return
    words = [("*%s*" % w.upper()) if _norm(w) in hl else w.upper() for w in ch[k]]
    line = " ".join(words).replace("* *", " ")
    a = 1.0 if scene.get("hook") and k == 0 else ease(p)
    sc = 1.0 + 0.16 * (1 - ease_out(p))
    y = scene.get("cap_y", 300)
    ctx.save(); ctx.translate(cx, y); ctx.scale(sc, sc); ctx.translate(-cx, -y)
    size = 96 if len(line.replace("*", "")) <= 12 else 80
    M.display(ctx, line, cx, y, size, a, maxw=mw / sc)
    ctx.restore()


# ---------------------------------------------------------------- figures
def hero(ctx, x, s, a, act, gt):
    """The story's real person: faceless pawn filled with the ember colour (no likeness, ever)."""
    if a <= 0:
        return
    ctx.push_group()
    M.pawn(ctx, x, s, 1.0, "pawn", act, gt)
    pat = ctx.pop_group()
    g = cairo.LinearGradient(0, FLOOR - 300 * s, 0, FLOOR)
    g.add_color_stop_rgba(0, EMBER_HI[0], EMBER_HI[1], EMBER_HI[2], a)
    g.add_color_stop_rgba(1, EMBER[0], EMBER[1] * 0.85, EMBER[2], a)
    ctx.set_source(g); ctx.mask(pat)
    # soft warm light on the floor under the hero
    ctx.save(); ctx.translate(x, FLOOR); ctx.scale(1, 0.16)
    r = cairo.RadialGradient(0, 0, 4, 0, 0, 170 * s)
    r.add_color_stop_rgba(0, EMBER[0], EMBER[1], EMBER[2], 0.30 * a); r.add_color_stop_rgba(1, EMBER[0], EMBER[1], EMBER[2], 0)
    ctx.set_source(r); ctx.arc(0, 0, 170 * s, 0, 2 * math.pi); ctx.fill(); ctx.restore()


LABEL_A = 1.0       # owner 2026-12-10 "texts overlap": the GRANDPA name fades out when the end lines come in


def rocking_grandpa(ctx, x, k, a, gt, talk=True):
    """Grandpa sitting in his rocking chair, side view facing right: flat cap, nose, glasses, white beard, cane."""
    if a <= 0:
        return
    ang = 0.045 * math.sin(gt * 1.7)
    ctx.save(); ctx.translate(x, FLOOR); ctx.rotate(ang); ctx.translate(-x, -FLOOR)

    def T(px, py):
        return x + px * k, FLOOR + py * k
    # chair (white line art)
    def chair(c):
        c.move_to(*T(-150, -14)); c.curve_to(*T(-90, 8), *T(60, 8), *T(120, -16))          # runner
        c.move_to(*T(-96, -2)); c.line_to(*T(-70, -112))                                     # back leg
        c.move_to(*T(56, -2)); c.line_to(*T(44, -112))                                       # front leg
        c.move_to(*T(-84, -112)); c.line_to(*T(60, -112))                                    # seat
        c.move_to(*T(-78, -112)); c.line_to(*T(-104, -330))                                  # back post
        c.move_to(*T(-104, -330)); c.curve_to(*T(-96, -344), *T(-80, -342), *T(-72, -330))
        c.move_to(*T(-72, -330)); c.line_to(*T(-58, -128))
        for yy in (-180, -240, -290):                                                        # slats
            c.move_to(*T(-98 + (yy + 112) * 0.1, yy)); c.line_to(*T(-64 + (yy + 112) * 0.06, yy))
        c.move_to(*T(-70, -190)); c.line_to(*T(40, -190)); c.line_to(*T(44, -112))           # arm rest
    M.glow_stroke(ctx, chair, a * 0.9, 4.2 * k, (0.86, 0.86, 0.9))
    br = math.sin(gt * 2.0) * 1.6
    def U(px, py):
        return x + px * k, FLOOR + (py - (br if py < -150 else 0)) * k
    def coat(c):
        c.move_to(*U(-14, -290)); c.curve_to(*U(-52, -290), *U(-80, -260), *U(-80, -214))
        c.curve_to(*U(-82, -170), *U(-74, -140), *U(-70, -118)); c.line_to(*U(30, -118))
        c.curve_to(*U(30, -170), *U(26, -240), *U(12, -278)); c.close_path()
    def head(c):
        cx, cy = U(8, -318); c.new_sub_path(); c.arc(cx, cy, 34 * k, 0, 2 * math.pi)
    def nose(c):
        c.move_to(*U(36, -326)); c.curve_to(*U(58, -322), *U(60, -302), *U(38, -300)); c.close_path()
    def cap(c):
        c.move_to(*U(-30, -322)); c.curve_to(*U(-28, -356), *U(28, -362), *U(40, -338))
        c.curve_to(*U(54, -340), *U(70, -336), *U(70, -330)); c.line_to(*U(-30, -320)); c.close_path()
    def thigh(c):
        c.move_to(*U(-60, -132)); c.line_to(*U(52, -136))
    def shin(c):
        c.move_to(*U(52, -136)); c.curve_to(*U(60, -96), *U(58, -50), *U(62, -8))
    def foot(c):
        c.move_to(*U(60, -6)); c.line_to(*U(86, -6))
    gest = math.sin(gt * 3.1) * (8 if talk else 2)
    def arm(c):
        c.move_to(*U(4, -262)); c.curve_to(*U(30, -232), *U(52, -214 + gest), *U(84, -226 + gest))
    def cane(c):
        c.move_to(*U(98, -8)); c.line_to(*U(92, -210)); c.curve_to(*U(92, -236), *U(70, -236), *U(70, -216))
    shapes = [coat, head, nose, cap]
    lines = [(thigh, 30 * k), (shin, 17 * k), (foot, 13 * k), (arm, 14 * k), (cane, 7 * k)]
    for wd, al in ((30, 0.05), (16, 0.10), (7, 0.55), (3.4, 1.0)):
        ctx.save(); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(1, 1, 1, al * a)
        for sh in shapes:
            ctx.new_path(); sh(ctx); ctx.set_line_width(wd); ctx.stroke()
        for ln, lw in lines:
            ctx.new_path(); ln(ctx); ctx.set_line_width(lw + wd); ctx.stroke()
        ctx.restore()
    ctx.save(); ctx.set_source_rgba(0.012, 0.012, 0.016, a); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for sh in shapes:
        ctx.new_path(); sh(ctx); ctx.fill()
    for ln, lw in lines:
        ctx.new_path(); ln(ctx); ctx.set_line_width(lw); ctx.stroke()
    ctx.restore()
    wc = (0.93, 0.93, 0.92)
    def beard(c):
        c.move_to(*U(38, -296)); c.curve_to(*U(50, -288), *U(50, -272), *U(40, -260))
        c.curve_to(*U(32, -244), *U(18, -246), *U(12, -256)); c.curve_to(*U(0, -264), *U(-12, -280), *U(-14, -300))
        c.curve_to(*U(-2, -294), *U(8, -298), *U(16, -304)); c.curve_to(*U(24, -298), *U(32, -298), *U(38, -300)); c.close_path()
    M.glow_fill(ctx, beard, a, wc, blur=(18, 9, 4))
    M.glow_stroke(ctx, lambda c: (c.move_to(*U(18, -326)), c.curve_to(*U(26, -332), *U(36, -332), *U(42, -326))), a, 5 * k, wc)
    gx, gy = U(28, -314)
    M.glow_stroke(ctx, lambda c: (c.new_sub_path(), c.arc(gx, gy, 10 * k, 0, 2 * math.pi), c.move_to(*U(18, -315)), c.line_to(*U(2, -318))), a, 2.6 * k, wc)
    ctx.restore()
    M.label(ctx, "GRANDPA", x - 20 * k, FLOOR + 70, 24, a * LABEL_A, M.ACCENT)


def sitting_child(ctx, x, k, a, gt, phone=False, down=0.0):
    """Grandchild sitting on the floor facing Grandpa (left); phone glows until it is put down."""
    if a <= 0:
        return
    def T(px, py):
        return x + px * k, FLOOR + py * k
    bob = math.sin(gt * 2.3) * 1.5
    def body(c):
        c.move_to(*T(-30, -120 + bob)); c.curve_to(*T(-46, -110), *T(-50, -40), *T(-46, -4))
        c.line_to(*T(46, -4)); c.curve_to(*T(44, -50), *T(40, -110), *T(22, -122 + bob)); c.close_path()
    def head(c):
        cx, cy = T(-4, -156 + bob); c.new_sub_path(); c.arc(cx, cy, 32 * k, 0, 2 * math.pi)
    def legs(c):
        c.move_to(*T(-30, -8)); c.line_to(*T(-96, -10))
    shapes = [body, head]
    for wd, al in ((26, 0.05), (14, 0.10), (6, 0.55), (3.0, 1.0)):
        ctx.save(); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(1, 1, 1, al * a)
        for sh in shapes:
            ctx.new_path(); sh(ctx); ctx.set_line_width(wd); ctx.stroke()
        ctx.new_path(); legs(ctx); ctx.set_line_width(22 * k + wd); ctx.stroke()
        ctx.restore()
    ctx.save(); ctx.set_source_rgba(0.012, 0.012, 0.016, a); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for sh in shapes:
        ctx.new_path(); sh(ctx); ctx.fill()
    ctx.new_path(); legs(ctx); ctx.set_line_width(22 * k); ctx.stroke(); ctx.restore()
    if phone:
        d = ease(down)
        px, py = T(-40 - 50 * d, -84 + 70 * d)
        glow = (1 - d)
        ctx.save(); M.rrect(ctx, px - 11 * k, py - 18 * k, 22 * k, 34 * k, 4 * k)
        ctx.set_source_rgba(0.55 * glow + 0.3 * d, 0.75 * glow + 0.3 * d, 1.0 * glow + 0.3 * d, 0.9 * a); ctx.fill(); ctx.restore()
        if glow > 0.01:
            g = cairo.RadialGradient(px, py - 20 * k, 2, px, py - 20 * k, 90 * k)
            g.add_color_stop_rgba(0, 0.6, 0.8, 1, 0.35 * a * glow); g.add_color_stop_rgba(1, 0.6, 0.8, 1, 0)
            ctx.set_source(g); ctx.arc(px, py - 20 * k, 90 * k, 0, 2 * math.pi); ctx.fill()


# ---------------------------------------------------------------- props (white line art, base at (x, y))
def prop(ctx, p, t, gt):
    at = p.get("at", 0.2)
    q = (t - at) / 0.45
    if q <= 0:
        return
    anim = p.get("anim", "pop")
    x, y, s = p.get("x", 540), p.get("y", FLOOR), p.get("s", 1.0)
    col = EMBER if p.get("accent") else (0.92, 0.92, 0.94)
    a = ease(q) if anim != "draw" else 1.0
    ctx.save()
    if anim == "pop":
        k = back(q); ctx.translate(x, y); ctx.scale(k, k); ctx.translate(-x, -y)
    elif anim == "rise":
        ctx.translate(0, (1 - ease_out(q)) * 160)
    elif anim == "slide":
        ctx.translate((1 - ease_out(q)) * (W * 0.7) * (1 if x > W / 2 else -1), 0)
    elif anim == "draw":                      # drawn on: wipe left -> right like a pen
        rv = ease(clamp((t - at) / 0.9))
        ctx.rectangle(x - 400 * s, 0, 800 * s * rv, H); ctx.clip()
    u = 1.0 * s
    def L(*pts):
        def P(c):
            c.move_to(x + pts[0][0] * u, y + pts[0][1] * u)
            for px, py in pts[1:]:
                c.line_to(x + px * u, y + py * u)
        return P
    def R(x0, y0, w, h, r=6):
        return lambda c: M.rrect(c, x + x0 * u, y + y0 * u, w * u, h * u, r * u)
    def C(cx, cy, r):
        return lambda c: (c.new_sub_path(), c.arc(x + cx * u, y + cy * u, r * u, 0, 2 * math.pi))
    paths = []
    name = p.get("prop")
    if name == "pump":                         # old gas pump with hose
        paths += [R(-60, -300, 120, 300, 14), R(-40, -270, 80, 70, 8), C(0, -330, 30), L((-20, -140), (20, -140)),
                  lambda c: (c.move_to(x + 60 * u, y - 200 * u), c.curve_to(x + 120 * u, y - 190 * u, x + 120 * u, y - 60 * u, x + 92 * u, y - 40 * u)),
                  R(80, -60, 26, 44, 6)]
    elif name == "broom":
        paths += [L((-40, -330), (20, -60)), lambda c: (c.move_to(x - 10 * u, y - 66 * u), c.line_to(x + 50 * u, y - 70 * u),
                                                       c.line_to(x + 80 * u, y), c.line_to(x - 30 * u, y), c.close_path())]
        for i in range(6):
            paths.append(L((-20 + i * 18, -40), (-22 + i * 20, -2)))
    elif name == "store":                      # department store front (no name, no logo)
        paths += [R(-260, -380, 520, 380, 4), L((-280, -380), (280, -380)), R(-200, -340, 400, 60, 6),
                  R(-220, -250, 150, 160, 4), R(70, -250, 150, 160, 4), R(-50, -230, 100, 230, 4)]
        for i in range(8):
            paths.append(L((-260 + i * 65, -440), (-228 + i * 65, -380), (-196 + i * 65, -440)))
    elif name == "farmhouse":
        paths += [L((-180, 0), (-180, -200), (0, -330), (180, -200), (180, 0)), R(-40, -130, 80, 130, 4),
                  R(-140, -170, 60, 60, 4), R(80, -170, 60, 60, 4), R(90, -320, 36, 80, 2),
                  L((220, 0), (220, -160), (330, -160), (330, 0)), L((220, -160), (275, -220), (330, -160))]
    elif name == "car":                        # small used hatchback
        paths += [lambda c: (c.move_to(x - 190 * u, y - 40 * u), c.line_to(x - 190 * u, y - 110 * u), c.line_to(x - 110 * u, y - 120 * u),
                             c.line_to(x - 50 * u, y - 200 * u), c.line_to(x + 110 * u, y - 200 * u), c.line_to(x + 180 * u, y - 110 * u),
                             c.line_to(x + 190 * u, y - 40 * u), c.close_path()),
                  L((-40, -190), (-40, -120)), L((40, -190), (40, -120)), L((-100, -120), (170, -120)), C(-110, -36, 40), C(110, -36, 40)]
    elif name == "jacket":                     # worn jacket with a safety pin
        paths += [L((-120, -320), (-170, -280), (-200, -60), (-150, -50), (-130, -180), (-130, 0), (130, 0), (130, -180),
                    (150, -50), (200, -60), (170, -280), (120, -320), (50, -330), (0, -250), (-50, -330), (-120, -320)),
                  L((0, -250), (0, 0)), R(-100, -150, 60, 50, 4)]
        pin = lambda c: (c.move_to(x + 30 * u, y - 200 * u), c.line_to(x + 90 * u, y - 180 * u),
                         c.arc(x + 92 * u, y - 192 * u, 12 * u, math.pi / 2, -math.pi / 2), c.line_to(x + 34 * u, y - 212 * u))
        M.glow_stroke(ctx, pin, a, 3.6, EMBER)
    elif name == "axe":                        # axe in a log + firewood
        paths += [R(-150, -90, 300, 90, 30), C(-150, -45, 45), C(-150, -45, 22),
                  L((20, -90), (80, -300)), lambda c: (c.move_to(x + 50 * u, y - 280 * u), c.line_to(x + 140 * u, y - 270 * u),
                                                        c.curve_to(x + 150 * u, y - 230 * u, x + 130 * u, y - 210 * u, x + 110 * u, y - 205 * u),
                                                        c.line_to(x + 64 * u, y - 236 * u), c.close_path())]
        for i in range(3):
            paths.append(C(190 + i * 0, -30 - i * 56, 26))
    elif name == "safe":                       # bank safe-deposit box, door ajar
        paths += [R(-170, -300, 340, 300, 10), R(-140, -270, 280, 240, 8), C(60, -150, 40), C(60, -150, 8),
                  L((60, -190), (60, -170)), L((60, -130), (60, -110)), L((20, -150), (40, -150)), L((80, -150), (100, -150)),
                  R(-120, -200, 60, 20, 4)]
    elif name == "chart":                      # rising line on a board
        paths += [R(-220, -360, 440, 300, 8), L((-180, -110), (-110, -150), (-50, -140), (20, -210), (90, -200), (180, -320)),
                  L((150, -320), (180, -320), (180, -290)), L((0, -60), (0, 0)), L((-80, 0), (80, 0))]
    elif name == "scroll":                     # a will
        paths += [R(-150, -360, 300, 340, 6), L((-110, -300), (110, -300)), L((-110, -250), (90, -250)), L((-110, -200), (110, -200)),
                  L((-110, -150), (60, -150)), lambda c: (c.move_to(x + 20 * u, y - 80 * u),
                                                          c.curve_to(x + 50 * u, y - 110 * u, x + 70 * u, y - 60 * u, x + 110 * u, y - 90 * u))]
    elif name == "hospital":
        paths += [R(-220, -420, 440, 420, 4), R(-40, -120, 80, 120, 4)]
        for r in range(3):
            for cc in range(4):
                paths.append(R(-190 + cc * 100, -390 + r * 90, 60, 52, 4))
        cross = lambda c: (c.rectangle(x - 18 * u, y - 520 * u, 36 * u, 100 * u), c.rectangle(x - 50 * u, y - 488 * u, 100 * u, 36 * u))
        M.glow_stroke(ctx, cross, a, 4.0, EMBER)
    elif name == "library":                    # columns + books
        paths += [L((-240, -340), (0, -430), (240, -340), (-240, -340)), L((-250, 0), (250, 0)), L((-230, -30), (230, -30))]
        for i in range(5):
            paths.append(R(-200 + i * 90, -320, 44, 290, 6))
    elif name == "bank":
        paths += [L((-240, -340), (0, -430), (240, -340), (-240, -340)), L((-250, 0), (250, 0))]
        for i in range(6):
            paths.append(L((-200 + i * 80, -320), (-200 + i * 80, -20)))
        paths.append(C(0, -380, 20))
    elif name == "newspaper":
        paths += [R(-160, -300, 320, 260, 6), R(-130, -270, 120, 90, 4), L((10, -270), (130, -270)), L((10, -240), (130, -240)),
                  L((10, -210), (100, -210)), L((-130, -150), (130, -150)), L((-130, -120), (130, -120)), L((-130, -90), (80, -90))]
    elif name == "desk":
        paths += [L((-200, -180), (200, -180)), L((-180, -180), (-180, 0)), L((180, -180), (180, 0)), R(-120, -330, 170, 130, 8),
                  L((-35, -200), (-35, -180)), C(130, -205, 22)]
    elif name == "factory":
        paths += [L((-300, 0), (-300, -220), (-200, -300), (-200, -220), (-100, -300), (-100, -220), (0, -300), (0, -220), (300, -220), (300, 0)),
                  R(150, -420, 50, 200, 2), R(-240, -150, 80, 70, 4), R(-80, -150, 80, 70, 4), R(80, -150, 160, 150, 4)]
    elif name == "garage":
        paths += [L((-220, 0), (-220, -260), (0, -340), (220, -260), (220, 0)), R(-170, -230, 340, 230, 4)]
        for i in range(5):
            paths.append(L((-170, -190 + i * 44), (170, -190 + i * 44)))
    elif name == "books":
        for i, (hh, ww) in enumerate(((200, 50), (240, 40), (180, 60), (220, 44))):
            paths.append(R(-110 + i * 58, -hh, ww, hh, 4))
    elif name == "lamp":
        paths += [L((0, 0), (0, -260)), L((-60, 0), (60, 0)), L((-70, -250), (-40, -330), (40, -330), (70, -250), (-70, -250))]
    elif name == "house":
        paths += [L((-180, 0), (-180, -200), (0, -330), (180, -200), (180, 0)), R(-40, -130, 80, 130, 4), R(-140, -170, 60, 60, 4), R(80, -170, 60, 60, 4)]
    elif name == "bike":
        paths += [C(-110, -70, 70), C(110, -70, 70), L((-110, -70), (-30, -190), (80, -190), (110, -70)), L((-30, -190), (0, -70), (-110, -70)),
                  L((0, -70), (80, -190)), L((-50, -220), (-10, -220)), L((80, -190), (70, -240), (110, -240))]
    elif name == "plane":
        M.icon(ctx, "plane", x, y - 120 * u, 3.0 * u, a, col)
    elif name == "clock":
        M.icon(ctx, "clock", x, y - 120 * u, 3.0 * u, a, col)
    elif name == "rocket":
        paths += [lambda c: (c.move_to(x, y - 420 * u), c.curve_to(x + 70 * u, y - 340 * u, x + 70 * u, y - 200 * u, x + 50 * u, y - 120 * u),
                             c.line_to(x - 50 * u, y - 120 * u), c.curve_to(x - 70 * u, y - 200 * u, x - 70 * u, y - 340 * u, x, y - 420 * u)),
                  C(0, -290, 26), L((-50, -180), (-100, -100), (-50, -130)), L((50, -180), (100, -100), (50, -130))]
    elif name == "pen":
        paths += [L((-120, -40), (100, -260), (130, -230), (-90, -10), (-130, 0), (-120, -40))]
    elif name == "door":
        paths += [R(-90, -320, 180, 320, 4), C(50, -160, 10)]
    for P in paths:
        M.glow_stroke(ctx, P, a, p.get("lw", 4.2), col)
    if p.get("label"):
        M.label(ctx, p["label"], x, y + 60 if y < FLOOR - 20 else FLOOR + 70, 26, a, EMBER if p.get("accent") else M.SOFT)
    ctx.restore()


# ---------------------------------------------------------------- cards
def year_card(ctx, yc, t):
    at = yc.get("at", 0.2); q = (t - at) / 0.4
    if q <= 0:
        return
    x, y = yc.get("x", 540), yc.get("y", 760)
    k = back(q); a = ease(q)
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k)
    M.glow_stroke(ctx, lambda c: M.rrect(c, -160, -150, 320, 300, 18), a, 4.0)
    M.glow_stroke(ctx, lambda c: (c.move_to(-160, -70), c.line_to(160, -70)), a, 3.0)
    for rx in (-90, 90):
        M.glow_stroke(ctx, lambda c, rx=rx: (c.move_to(rx, -175), c.line_to(rx, -125)), a, 6.0)
    M.label(ctx, yc.get("label", "YEAR"), 0, -98, 30, a, M.SOFT)
    p = ease(clamp((t - at - 0.2) / yc.get("dur", 1.2)))
    v = int(round(yc.get("from", yc["to"]) + (yc["to"] - yc.get("from", yc["to"])) * p))
    ctx.select_font_face(M.DISPLAY, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); ctx.set_font_size(112)
    s = str(v); e = ctx.text_extents(s)
    ctx.set_source_rgba(EMBER[0], EMBER[1], EMBER[2], a); ctx.move_to(-e.x_advance / 2, 90); ctx.show_text(s)
    ctx.restore()


def name_plate(ctx, nm, t, gt):
    at = nm.get("at", 0.2); q = (t - at) / 0.5
    if q <= 0:
        return
    y = nm.get("y", 820); a = ease(q)
    for r, sp, dash in ((330, 0.25, [4, 14]), (290, -0.4, [26, 10]), (250, 0.15, [2, 8])):
        ctx.save(); ctx.translate(W / 2, y); ctx.rotate(gt * sp)
        ctx.set_dash(dash); ctx.set_line_width(2.4); ctx.set_source_rgba(1, 1, 1, 0.45 * a)
        ctx.arc(0, 0, r * (0.7 + 0.3 * ease_out(q)), 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    k = back(q)
    ctx.save(); ctx.translate(W / 2, y); ctx.scale(k, k)
    ctx.select_font_face(M.DISPLAY, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); ctx.set_font_size(nm.get("size", 92))
    e = ctx.text_extents(nm["text"]); bw = min(980, e.x_advance + 80)
    M.rrect(ctx, -bw / 2, -80, bw, 120, 14); ctx.set_source_rgba(EMBER[0], EMBER[1], EMBER[2], 0.18 * a); ctx.fill()
    M.glow_stroke(ctx, lambda c: M.rrect(c, -bw / 2, -80, bw, 120, 14), a, 3.6, EMBER)
    ctx.set_source_rgba(EMBER_HI[0], EMBER_HI[1], EMBER_HI[2], a); ctx.move_to(-e.x_advance / 2, 12); ctx.show_text(nm["text"])
    ctx.restore()
    if nm.get("sub"):
        M.label(ctx, nm["sub"], W / 2, y + 120, 34, ease((t - at - 0.4) / 0.4), M.WHITE)


def stamp(ctx, st, t):
    at = st.get("at", 1.0); q = (t - at) / 0.22
    if q <= 0:
        return
    k = 1.0 + 0.9 * (1 - ease_out(q)); a = ease(q)
    ctx.save(); ctx.translate(st.get("x", 540), st.get("y", 980)); ctx.rotate(math.radians(st.get("rot", -7))); ctx.scale(k, k)
    ctx.select_font_face(M.DISPLAY, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); ctx.set_font_size(st.get("size", 84))
    e = ctx.text_extents(st["text"]); bw = e.x_advance + 70
    M.glow_stroke(ctx, lambda c: M.rrect(c, -bw / 2, -76, bw, 112, 10), a, 6.0, EMBER)
    ctx.set_source_rgba(EMBER[0], EMBER[1], EMBER[2], a); ctx.move_to(-e.x_advance / 2, 10); ctx.show_text(st["text"])
    ctx.restore()


def route(ctx, rt, t):
    pts = rt.get("points", []); at = rt.get("at", 0.3)
    for i, pnt in enumerate(pts):
        px, py = pnt[0], pnt[1]
        ta = at + i * 0.55
        if i > 0:
            qx, qy = pts[i - 1][0], pts[i - 1][1]
            p = ease(clamp((t - ta + 0.45) / 0.45))
            if p > 0:
                ctx.save(); ctx.set_dash([10, 10]); ctx.set_line_width(3.0); ctx.set_source_rgba(EMBER[0], EMBER[1], EMBER[2], 0.9)
                mx, my = (qx + px) / 2, min(qy, py) - 120
                ctx.move_to(qx, qy)
                n = 24
                for j in range(1, int(n * p) + 1):
                    s = j / n
                    bx = (1 - s) ** 2 * qx + 2 * (1 - s) * s * mx + s * s * px
                    by = (1 - s) ** 2 * qy + 2 * (1 - s) * s * my + s * s * py
                    ctx.line_to(bx, by)
                ctx.stroke(); ctx.restore()
        q = (t - ta) / 0.3
        if q > 0:
            k = back(q); a = ease(q)
            M.glow_stroke(ctx, lambda c: (c.new_sub_path(), c.arc(px, py - 30 * k, 22 * k, math.pi * 0.85, math.pi * 2.15),
                                          c.line_to(px, py), c.close_path()), a, 3.6, EMBER)
            if len(pnt) > 2:
                M.label(ctx, pnt[2], px, py + 52, 28, a, M.WHITE)


def stack(ctx, sk, t, gt):
    x = sk.get("x", 720); n = sk.get("n", 14); at = sk.get("at", 0.4)
    top = FLOOR
    for i in range(n):
        q = (t - at - i * 0.07) / 0.25
        if q <= 0:
            break
        a = ease(q); yy = FLOOR - i * 18 - (1 - ease_out(q)) * 80
        off = math.sin(i * 2.7) * 10
        M.glow_stroke(ctx, lambda c, yy=yy, off=off: M.rrect(c, x - 150 + off, yy - 16, 300, 16, 3), a, 2.6,
                      EMBER if i == n - 1 else (0.92, 0.92, 0.94))
        top = yy - 16
    if sk.get("label") and t > at + n * 0.07:
        la = ease((t - at - n * 0.07) / 0.3)
        M.glow_stroke(ctx, lambda c: (c.move_to(x + 190, FLOOR), c.line_to(x + 190, top), c.move_to(x + 175, FLOOR), c.line_to(x + 205, FLOOR),
                                      c.move_to(x + 175, top), c.line_to(x + 205, top)), la, 3.0, EMBER)
        M.label(ctx, sk["label"], x, top - 40, 34, la, EMBER)


# ---------------------------------------------------------------- scene
def _frame0(scene):
    """hook scene (owner 2026-12-03, watch-to-the-end rules): frame 0 is the thumbnail and the swipe decision, so
    everything that starts at 0 is already fully visible there (the stamp still settles a little)."""
    import copy
    sc = copy.deepcopy(scene)
    for f in sc.get("figures", []):
        if f.get("at", 0) <= 0.2:
            f["at"] = -0.3
    for p in sc.get("things", []):
        if p.get("at", 0.2) <= 0.2:
            p["at"] = -0.45
    if sc.get("stamp") and sc["stamp"].get("at", 1.0) <= 0.2:
        sc["stamp"]["at"] = -0.16
    return sc


def draw(ctx, scene, t, dur, style, gt):
    global LABEL_A
    LABEL_A = 1 - ease((t - scene.get("slogan_at", 1.0) + 0.35) / 0.3) if scene.get("slogan") else 1.0
    if scene.get("hook"):
        scene = _frame0(scene)
    M.paint_bg(ctx, gt)
    fade_in = 1.0 if scene.get("hook") else 0.55 + 0.45 * ease(t / 0.18)   # hard cut: the stage never goes blank
    # punchy camera: a small zoom-out "punch" on every cut, then a slow push; optional shake on big moments
    z = 1.0 + 0.07 * (1 - ease_out(t / 0.35)) + scene.get("push", 0.05) * ease(t / max(1.0, dur))
    sx = sy = 0.0
    st = scene.get("stamp")
    if scene.get("shake") or st:
        t0 = st.get("at", 1.0) if st else 0.0
        e = max(0.0, 1 - (t - t0) / 0.35) if t >= t0 else 0.0
        sx, sy = math.sin(gt * 63) * 14 * e, math.cos(gt * 57) * 10 * e
    ctx.save(); ctx.translate(0, -M.LIFT); ctx.translate(W / 2 + sx, FLOOR - 340 + sy); ctx.scale(z, z); ctx.translate(-W / 2, -(FLOOR - 340))
    M.place(ctx, M.scene_place(scene), fade_in * 0.55, gt)
    figs = scene.get("figures", [])
    for f in figs:
        if f.get("spot", True) and f.get("who") not in ("grandpa_chair",):
            M.spotlight(ctx, M.fig_x(f, t)[0], ease((t - f.get("at", 0)) / 0.3) * fade_in)
    if any(f.get("who") == "grandpa_chair" for f in figs):
        gx = next(f for f in figs if f.get("who") == "grandpa_chair").get("x", 380)
        M.spotlight(ctx, gx + 80, fade_in, 60, 300)
    M.floor_line(ctx, fade_in)
    for p in scene.get("things", []):
        prop(ctx, p, t, gt)
    if scene.get("route"):
        route(ctx, scene["route"], t)
    if scene.get("stack"):
        stack(ctx, scene["stack"], t, gt)
    for c in scene.get("cards", []):
        M.card(ctx, c, t, gt)
    for e in scene.get("fx", []):
        if e.get("kind") != "float":
            M.fx(ctx, e, t, gt)
    acts = M.acts_for(scene, figs)              # owner 2026-12-02: figures act out the spoken sentence
    for i, f in enumerate(figs):
        fa = ease((t - f.get("at", 0)) / 0.3) * fade_in
        x, moving = M.fig_x(f, t)
        dx, stepping = M.entrance(f, t, i, scene.get("hook"))
        if f.get("who") != "child" or not any(g.get("who") == "grandpa_chair" for g in figs):
            x += dx
        else:
            stepping = False
        act = acts[i]
        if (moving or stepping) and act not in ("run", "dance", "jump"):
            act = "walk"
        who = f.get("who", "pawn"); s = f.get("scale", 1.3)
        if who == "hero":
            hero(ctx, x, s, fa, act, gt)
        elif who == "grandpa_chair":
            rocking_grandpa(ctx, x, f.get("scale", 1.25), fa, gt, f.get("talk", True))
        elif who == "child" and f.get("sit", True) and any(g.get("who") == "grandpa_chair" for g in figs):
            sitting_child(ctx, x, f.get("scale", 1.15), fa, gt, act == "phone", clamp((t - f.get("down_at", 99)) / 0.6))
        else:
            M.pawn(ctx, x, s, fa, who, act, gt, f.get("dim", False), f.get("face"))
        if f.get("label"):
            M.label(ctx, f["label"], x, FLOOR + 72, 33, fa, EMBER if who == "hero" else M.SOFT)
    for e in scene.get("fx", []):
        if e.get("kind") == "float":
            M.fx(ctx, e, t, gt)
    ctx.restore()
    if scene.get("year"):          # outside the lifted stage: it must stay clear of the top words
        year_card(ctx, scene["year"], t)
    if scene.get("name"):
        name_plate(ctx, scene["name"], t, gt)
    if st:
        stamp(ctx, st, t)
    for c in scene.get("counters", []):
        M.counter(ctx, dict(c, _hook=True) if scene.get("hook") else c, t)
    M.overlays(ctx, scene, t, dur, gt)
    old = M.ACCENT
    M.ACCENT = EMBER_HI                       # keywords in the hero colour, like the reference pacing
    kinetic(ctx, scene, t, dur)
    if scene.get("slogan"):
        sa = ease((t - scene.get("slogan_at", 1.0)) / 0.5)
        if sa > 0:
            for i, ln in enumerate(scene["slogan"]):
                M.display(ctx, ln, M.TEXT_CX, M.slogan_y(scene) + i * 70, 60, sa, maxw=M.TEXT_W)
    M.ACCENT = old
    if scene.get("note"):
        M.note(ctx, scene["note"], 0.85 * fade_in)
    if t < 0.05 and not scene.get("hook"):    # tiny light flash on the cut
        ctx.set_source_rgba(1, 0.95, 0.88, 0.10 * (1 - t / 0.05)); ctx.paint()


def sfx_events(scene, dur, first=False):
    ev = [e for e in M.sfx_events(dict(scene, type="mono", say=None, slogan=None), dur, first)]
    ev.append((0.0, "whoosh", 0.16)) if not first else None
    for p in scene.get("things", []):
        ev.append((p.get("at", 0.2) + 0.03, "pop" if p.get("anim", "pop") == "pop" else "swish", 0.24))
    if scene.get("year"):
        y = scene["year"]
        for i in range(int(y.get("dur", 1.2) / 0.08)):
            ev.append((y.get("at", 0.2) + 0.2 + i * 0.08, "tick", 0.12))
        ev.append((y.get("at", 0.2) + 0.2 + y.get("dur", 1.2), "ding", 0.26))
    if scene.get("name"):
        ev.append((scene["name"].get("at", 0.2), "sparkle", 0.34))
    if scene.get("stamp"):
        ev.append((scene["stamp"].get("at", 1.0), "boom", 0.5))
    if scene.get("route"):
        for i, _ in enumerate(scene["route"].get("points", [])):
            ev.append((scene["route"].get("at", 0.3) + i * 0.55, "pop", 0.22))
    if scene.get("stack"):
        sk = scene["stack"]
        for i in range(sk.get("n", 14)):
            ev.append((sk.get("at", 0.4) + i * 0.07, "tick", 0.14))
    if scene.get("slogan"):
        ev.append((scene.get("slogan_at", 1.0), "chime", 0.40))
    for f in scene.get("figures", []):
        if f.get("who") == "child" and f.get("down_at") is not None:
            ev.append((f["down_at"], "pop", 0.24))
    return [(t, n, g) for t, n, g in ev if t < dur]


def validate(script, errs):
    for k, s in enumerate(script.get("scenes", [])):
        if s.get("type") != "legend":
            continue
        p = "scene %d: " % k
        for f in s.get("figures", []):
            if f.get("who", "pawn") not in WHO: errs.append(p + "legend figure who: " + ", ".join(WHO))
            if f.get("act", "idle") not in M.ACTS: errs.append(p + "legend figure act")
        for x in s.get("things", []):
            if x.get("prop") not in PROPS: errs.append(p + "legend prop, one of " + ", ".join(PROPS))
            if x.get("anim", "pop") not in ANIMS: errs.append(p + "legend prop anim, one of " + ", ".join(ANIMS))
        if s.get("place") and s["place"] not in M.PLACES: errs.append(p + "legend place, one of " + ", ".join(M.PLACES))
        for c in s.get("cards", []):
            if c.get("icon") not in M.ICONS: errs.append(p + "legend card icon, one of " + ", ".join(M.ICONS))
        for e in s.get("fx", []):
            if e.get("kind") not in M.FX: errs.append(p + "legend fx kind, one of " + ", ".join(M.FX))
        if s.get("year") and "to" not in s["year"]: errs.append(p + "year needs to")
        if s.get("name") and not s["name"].get("text"): errs.append(p + "name needs text")
        if s.get("stamp") and not s["stamp"].get("text"): errs.append(p + "stamp needs text")
        if len((s.get("narration") or "").split()) > 22: errs.append(p + "legend narration max 22 words (fast cuts)")
        if len(s.get("punch", [])) > 1: errs.append(p + "punch: at most 1 word per scene")
    M.validate_overlays(script, errs, "legend")
