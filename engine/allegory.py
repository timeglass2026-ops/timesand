"""TimeGlass ALLEGORY videos: no narrator, ~30 s, music only.

Characters are labelled TRAITS (PHONE, BUSY, SOMEDAY, PLAN) racing on ladders through one deep world towards
something that matters (a family dinner at the bottom of the hourglass, a sunrise summit). One by one they stop
for a distraction; only the glowing hero keeps going and reaches the reward.

Scene types (all take the race defined once at the top level of the script as "race"):
  race   {"p": [from, to], "zoom": [z0, z1], "title": [..], "caption": [{"text", "at"}], "tapes": [{"text", "at"}]}
  define {"word", "phon", "kind", "text", "line"}   dark dictionary interlude
  big    {"words": [..]}                            one huge word at a time
  goal   {"punch": [..], "slogan": [..]}            the hero arrives, the reward lights up
"""
import math, sys
import cairo

W, H = 1080, 1920
MONOF = "JetBrains Mono"
SERIF = "Liberation Serif"
DISPLAY = "Inter Display Black"
L = 6400.0                       # world length in px (scale 1)
S = 1.55                         # figure scale
HERO = (1.0, 0.70, 0.22)         # sand-gold neon
GREY = (0.80, 0.82, 0.86)
INK = (0.03, 0.03, 0.05)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def back_out(x):
    x = clamp(x); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def font(ctx, fam, size, bold=True, italic=False):
    ctx.select_font_face(fam, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def spaced(ctx, text, cx, y, size, col, alpha=1.0, sp=0.16, fam=MONOF, bold=True, glow=False, n=None):
    """letter-spaced text centred at cx; n = how many characters are typed so far (typewriter)."""
    font(ctx, fam, size, bold)
    ws = [ctx.text_extents(ch).x_advance for ch in text]
    tot = sum(ws) + size * sp * (len(text) - 1)
    x = cx - tot / 2
    show = len(text) if n is None else int(n)
    for i, (ch, w) in enumerate(zip(text, ws)):
        if i >= show: break
        if glow:
            for r, a in ((10, 0.10), (5, 0.22)):
                ctx.set_source_rgba(*col, a * alpha); ctx.move_to(x, y); ctx.text_path(ch)
                ctx.set_line_width(r); ctx.stroke()
        ctx.set_source_rgba(0, 0, 0, 0.6 * alpha); ctx.move_to(x + 2, y + 3); ctx.show_text(ch)
        ctx.set_source_rgba(*col, alpha); ctx.move_to(x, y); ctx.show_text(ch)
        x += w + size * sp
    if n is not None and show < len(text) and int(n * 3) % 2 == 0:   # cursor
        ctx.set_source_rgba(*col, alpha); ctx.rectangle(x, y - size * 0.8, size * 0.5, size * 0.95); ctx.fill()
    return tot


def wrap(ctx, text, maxw):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if ctx.text_extents(t).x_advance > maxw and cur:
            out.append(cur); cur = w
        else:
            cur = t
    if cur: out.append(cur)
    return out


# ------------------------------------------------------------------ figures
def _stroke_fig(ctx, segs, head, col, glow, s, alpha=1.0):
    """segs: list of point lists (polylines) in figure units; head: (x, y, r)."""
    hx, hy, hr = head
    passes = [(20 + 34, 0.07), (20 + 18, 0.16), (20 + 7, 0.35)] if glow else [(20 + 22, 0.05), (20 + 10, 0.08)]
    for extra, a in passes + [(20 + 6, -1), (20, 1.0)]:
        if a == -1:                                      # dark outline under the core
            ctx.set_source_rgba(*INK, 0.85 * alpha)
        else:
            ctx.set_source_rgba(*(col if a == 1.0 else col), (a if a != 1.0 else 1.0) * alpha)
        ctx.set_line_width(extra * s); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for seg in segs:
            ctx.move_to(seg[0][0] * s, seg[0][1] * s)
            for px, py in seg[1:]: ctx.line_to(px * s, py * s)
            ctx.stroke()
        ctx.arc(hx * s, hy * s, (hr * 1.25 + (extra - 20) / 2) * s, 0, 2 * math.pi)
        if a == 1.0:
            ctx.fill()
        else:
            ctx.fill()
    if not glow:                                        # small shading on the head
        ctx.set_source_rgba(1, 1, 1, 0.25 * alpha); ctx.arc((hx - 6) * s, (hy - 7) * s, 6 * s, 0, 2 * math.pi); ctx.fill()


def figure(ctx, x, y, pose, ph, col, glow=False, flip=False, alpha=1.0, s=S):
    """origin = hips. Units: figure about 190 tall at s=1."""
    ctx.save(); ctx.translate(x, y)
    if flip: ctx.scale(-1, 1)
    sn, cs = math.sin(ph), math.cos(ph)
    if pose == "climb":                                  # back view on a ladder
        a1, a2 = -128 + 26 * sn, -128 - 26 * sn
        f1, f2 = 74 - 22 * sn, 74 + 22 * sn
        segs = [[(0, -78), (0, 0)],
                [(0, -70), (-30, -88 + 10 * sn), (-40, a1)], [(0, -70), (30, -88 - 10 * sn), (40, a2)],
                [(0, 0), (-30, 34 - 12 * sn), (-36, f1)], [(0, 0), (30, 34 + 12 * sn), (36, f2)]]
        head = (0, -100, 21)
    elif pose == "sit_phone":
        segs = [[(0, 0), (12, -72)], [(10, -64), (34, -32), (50, -44)], [(10, -64), (26, -30), (46, -40)],
                [(0, 0), (52, 2), (54, 52)], [(0, 0), (46, 6), (44, 54)]]
        head = (28, -88, 21)
    elif pose == "sit_desk":
        k = math.sin(ph * 5)
        segs = [[(0, 0), (4, -74)], [(4, -66), (34, -40), (62 + 4 * k, -36)], [(4, -66), (30, -36), (58 - 4 * k, -34)],
                [(0, 0), (50, 0), (50, 52)], [(0, 0), (44, 4), (42, 54)]]
        head = (10, -98, 21)
    elif pose == "sleep":
        b = 2 * math.sin(ph * 0.6)
        segs = [[(-60, -8 + b), (40, 0)], [(-46, -6 + b), (-20, 12), (6, 4)], [(40, 0), (90, -4), (130, 4)],
                [(40, 0), (86, 8), (128, 12)]]
        head = (-84, -12 + b, 21)
    elif pose == "tired":                                # sitting, head in hands
        segs = [[(0, 0), (20, -66)], [(18, -60), (46, -30), (34, -78)], [(18, -60), (40, -24), (30, -74)],
                [(0, 0), (50, -6), (52, 50)], [(0, 0), (44, 0), (44, 52)]]
        head = (32, -84, 21)
    elif pose == "bags":                                 # standing with shopping bags
        segs = [[(0, -78), (0, 0)], [(0, -70), (-22, -36), (-30, -2)], [(0, -70), (22, -36), (30, -2)],
                [(0, 0), (-14, 40), (-18, 84)], [(0, 0), (14, 40), (18, 84)]]
        head = (0, -100, 21)
    elif pose == "cheer":
        u = 8 * sn
        segs = [[(0, -78), (0, 0)], [(0, -70), (-30, -104), (-44, -140 + u)], [(0, -70), (30, -104), (44, -140 - u)],
                [(0, 0), (-16, 40), (-22, 84)], [(0, 0), (16, 40), (22, 84)]]
        head = (0, -100, 21)
    elif pose == "walk":
        segs = [[(0, -78), (2, 0)], [(0, -70), (-20 * sn, -36), (-30 * sn, -4)], [(0, -70), (20 * sn, -36), (30 * sn, -4)],
                [(2, 0), (16 * sn, 42), (30 * sn, 84)], [(2, 0), (-16 * sn, 42), (-30 * sn, 84)]]
        head = (2, -100, 21)
    else:                                                # stand
        segs = [[(0, -78), (0, 0)], [(0, -70), (-16, -36), (-20, -2)], [(0, -70), (16, -36), (20, -2)],
                [(0, 0), (-12, 42), (-14, 84)], [(0, 0), (12, 42), (14, 84)]]
        head = (0, -100, 21)
    _stroke_fig(ctx, segs, head, col, glow, s, alpha)
    ctx.restore()


def prop(ctx, kind, x, y, ph, flip, s=S, alpha=1.0):
    ctx.save(); ctx.translate(x, y)
    if flip: ctx.scale(-1, 1)
    if kind == "phone":
        px, py = 48 * s, -44 * s
        g = cairo.RadialGradient(px, py, 0, px, py, 150 * s)
        g.add_color_stop_rgba(0, 0.45, 0.75, 1.0, 0.55 * alpha); g.add_color_stop_rgba(1, 0.2, 0.4, 1.0, 0)
        ctx.set_source(g); ctx.arc(px, py, 150 * s, 0, 2 * math.pi); ctx.fill()
        ctx.save(); ctx.translate(px, py); ctx.rotate(-0.5)
        ctx.set_source_rgba(0.75, 0.9, 1.0, alpha); ctx.rectangle(-8 * s, -13 * s, 16 * s, 26 * s); ctx.fill()
        ctx.restore()
    elif kind == "desk":
        ctx.set_source_rgba(0.22, 0.2, 0.22, alpha); ctx.rectangle(30 * s, -30 * s, 90 * s, 8 * s); ctx.fill()
        ctx.rectangle(104 * s, -22 * s, 7 * s, 80 * s); ctx.fill()
        ctx.set_source_rgba(0.85, 0.92, 1.0, alpha); ctx.move_to(64 * s, -30 * s); ctx.line_to(78 * s, -70 * s)
        ctx.set_line_width(5 * s); ctx.stroke()
        g = cairo.RadialGradient(76 * s, -56 * s, 0, 76 * s, -56 * s, 120 * s)
        g.add_color_stop_rgba(0, 0.8, 0.9, 1.0, 0.35 * alpha); g.add_color_stop_rgba(1, 0.6, 0.8, 1.0, 0)
        ctx.set_source(g); ctx.arc(76 * s, -56 * s, 120 * s, 0, 2 * math.pi); ctx.fill()
    elif kind == "sleep":
        font(ctx, MONOF, 34 * s)
        for k in range(3):
            q = (ph * 0.25 + k / 3) % 1
            ctx.set_source_rgba(0.85, 0.88, 1.0, alpha * math.sin(q * math.pi))
            ctx.move_to((-90 + 30 * q + 14 * k) * s, (-50 - 90 * q) * s); ctx.show_text("Z")
    elif kind == "bags":
        for bx, c in ((-48, (0.9, 0.35, 0.4)), (34, (0.95, 0.75, 0.3))):
            ctx.set_source_rgba(*c, alpha); rr(ctx, bx * s, -6 * s, 30 * s, 38 * s, 4 * s); ctx.fill()
            ctx.set_source_rgba(*INK, alpha); ctx.set_line_width(3 * s)
            ctx.arc((bx + 15) * s, -6 * s, 9 * s, math.pi, 2 * math.pi); ctx.stroke()
    ctx.restore()


def rr(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


# ------------------------------------------------------------------ world
def lanes(race):
    n = len(race["runners"]); gap = min(200, 560 / max(1, n - 1)) if n > 1 else 0
    return [W / 2 + (i - (n - 1) / 2) * gap for i in range(n)]


def runner_p(r, hp):
    return clamp(hp - r.get("lag", 0.0), 0.0, r.get("stop", 1.0))


def wy(race, p):
    """world y of progress p (down: grows, up: shrinks)."""
    return p * L if race.get("dir", "down") == "down" else -p * L


def background(ctx, race, cam, z, gt):
    down = race.get("dir", "down") == "down"
    depth = clamp(abs(cam) / L)
    if down:
        top = (0.10 - 0.07 * depth, 0.16 - 0.11 * depth, 0.28 - 0.17 * depth)
        bot = (0.04, 0.06 - 0.03 * depth, 0.12 - 0.06 * depth)
    else:
        top = (0.09 + 0.10 * depth, 0.08 + 0.05 * depth, 0.20 + 0.06 * depth)
        bot = (0.05, 0.05, 0.10)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
    ctx.set_source(g); ctx.paint()
    # falling sand / rising embers (screen space, parallax by cam)
    for k in range(70):
        sx = (k * 137.5) % W
        spd = 0.25 + (k % 7) * 0.06
        yy = ((k * 311.0) + (gt * 160 * (1 if down else -0.5)) - cam * spd * (1 if down else 1)) % (H + 40) - 20
        r = 1.5 + (k % 3)
        ctx.set_source_rgba(1.0, 0.8, 0.4, 0.10 + 0.08 * (k % 4)); ctx.arc(sx, yy, r, 0, 2 * math.pi); ctx.fill()
    # the glass walls of a giant hourglass at both edges
    if down:
        for side in (-1, 1):
            ctx.save()
            x0 = W / 2 + side * (W / 2 - 34)
            ctx.move_to(x0, -10); ctx.curve_to(x0 - side * 60, H * 0.3, x0 - side * 60, H * 0.7, x0, H + 10)
            ctx.set_source_rgba(0.75, 0.85, 1.0, 0.16); ctx.set_line_width(6); ctx.stroke()
            ctx.move_to(x0 - side * 16, -10); ctx.curve_to(x0 - side * 76, H * 0.3, x0 - side * 76, H * 0.7, x0 - side * 16, H + 10)
            ctx.set_source_rgba(1, 1, 1, 0.05); ctx.set_line_width(14); ctx.stroke()
            ctx.restore()


def world(ctx, race, cam, z, anchor, gt, lit=0.0):
    """everything that scrolls: start ground, ladders, ledges, the goal."""
    down = race.get("dir", "down") == "down"
    xs = lanes(race)
    ctx.save()
    ctx.translate(W / 2, anchor); ctx.scale(z, z); ctx.translate(-W / 2, -cam)
    vis0, vis1 = cam - anchor / z - 200, cam + (H - anchor) / z + 200
    # start: the surface (city at dusk) at y=0
    if not down and vis0 < 400:
        g = cairo.LinearGradient(0, 0, 0, 500)
        g.add_color_stop_rgba(0, 0.10, 0.08, 0.10, 1); g.add_color_stop_rgba(1, 0.03, 0.03, 0.05, 1)
        ctx.set_source(g); ctx.rectangle(-W, 0, 3 * W, 3000); ctx.fill()
        ctx.set_source_rgba(0.35, 0.3, 0.32, 1); ctx.set_line_width(4); ctx.move_to(-W, 0); ctx.line_to(2 * W, 0); ctx.stroke()
    if down and vis0 < 200 and vis1 > -600:
        g = cairo.LinearGradient(0, -900, 0, 0)
        if down:
            g.add_color_stop_rgba(0, 0.25, 0.18, 0.35, 0); g.add_color_stop_rgba(1, 0.95, 0.55, 0.35, 0.55)
        else:
            g.add_color_stop_rgba(0, 0.2, 0.2, 0.4, 0); g.add_color_stop_rgba(1, 0.3, 0.25, 0.45, 0.4)
        ctx.set_source(g); ctx.rectangle(-W, -900, 3 * W, 900); ctx.fill()
        ctx.set_source_rgba(0.06, 0.05, 0.09, 1)
        for i in range(-6, 22):
            bw = 70 + (i * 37) % 60; bh = 90 + (i * 53) % 220
            ctx.rectangle(i * 70 - 80, -bh, bw, bh + 4)
        ctx.fill()
        ctx.set_source_rgba(1.0, 0.85, 0.5, 0.6)
        for i in range(-6, 22):
            for j in range(4):
                if (i * 7 + j * 3) % 5 == 0: ctx.rectangle(i * 70 - 60 + j * 12, -60 - j * 22, 6, 9)
        ctx.fill()
        ctx.set_source_rgba(0.05, 0.04, 0.07, 1); ctx.rectangle(-W, 0, 3 * W, 26); ctx.fill()
    # ladders
    end = wy(race, 1.0)
    y_a, y_b = (min(0, end), max(0, end))
    for x in xs:
        a, b = max(y_a, vis0), min(y_b, vis1)
        if a >= b: continue
        for dx in (-40 * S, 40 * S):
            ctx.set_source_rgba(0.30, 0.26, 0.24, 1); ctx.set_line_width(9)
            ctx.move_to(x + dx, a); ctx.line_to(x + dx, b); ctx.stroke()
            ctx.set_source_rgba(0.55, 0.48, 0.42, 0.6); ctx.set_line_width(2)
            ctx.move_to(x + dx - 2, a); ctx.line_to(x + dx - 2, b); ctx.stroke()
        ctx.set_source_rgba(0.30, 0.26, 0.24, 1); ctx.set_line_width(7)
        r0 = math.floor(a / 62) * 62
        yy = r0
        while yy < b:
            ctx.move_to(x - 40 * S, yy); ctx.line_to(x + 40 * S, yy); ctx.stroke(); yy += 62
    # ledges where runners stop
    for i, r in enumerate(race["runners"]):
        if r.get("stop", 1.0) >= 1.0 or r.get("hero"): continue
        ly = wy(race, r["stop"]) + 74 * S
        side = -1 if xs[i] < W / 2 else 1
        x0 = xs[i] + side * 40 * S
        ctx.set_source_rgba(0.16, 0.13, 0.13, 1)
        ctx.move_to(x0, ly); ctx.line_to(x0 + side * 200, ly); ctx.line_to(x0 + side * 176, ly + 36); ctx.line_to(x0, ly + 46)
        ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(0.45, 0.38, 0.33, 1); ctx.set_line_width(4)
        ctx.move_to(x0, ly); ctx.line_to(x0 + side * 200, ly); ctx.stroke()
    goal(ctx, race, lit, gt)
    ctx.restore()


def goal(ctx, race, lit, gt):
    """the reward at the end of the world: a warm family table (down) or a sunrise summit (up)."""
    down = race.get("dir", "down") == "down"
    gy = wy(race, 1.0) + 74 * S + (60 if down else 0)
    if down:
        # the room under the hourglass
        ctx.set_source_rgba(0.05, 0.04, 0.06, 1); ctx.rectangle(-W, gy, 3 * W, 1400); ctx.fill()
        ctx.set_source_rgba(0.09 + 0.25 * lit, 0.06 + 0.14 * lit, 0.06 + 0.05 * lit, 1); ctx.rectangle(-W, gy - 1100, 3 * W, 1100); ctx.fill()
        if lit > 0:
            lx, ly = W / 2 + 170, gy - 560
            for k in range(14):                          # rays
                ang = math.pi / 2 + (k - 6.5) * 0.17 + 0.03 * math.sin(gt + k)
                ctx.move_to(lx, ly)
                ctx.line_to(lx + math.cos(ang - 0.04) * 2200, ly + math.sin(ang - 0.04) * 2200)
                ctx.line_to(lx + math.cos(ang + 0.04) * 2200, ly + math.sin(ang + 0.04) * 2200)
                ctx.close_path(); ctx.set_source_rgba(1.0, 0.82, 0.5, 0.06 * lit); ctx.fill()
            g = cairo.RadialGradient(lx, ly + 60, 0, lx, ly + 60, 900)
            g.add_color_stop_rgba(0, 1.0, 0.85, 0.55, 0.75 * lit); g.add_color_stop_rgba(1, 1.0, 0.6, 0.3, 0)
            ctx.set_source(g); ctx.rectangle(-W, gy - 1400, 3 * W, 1400); ctx.fill()
            # lamp
            ctx.set_source_rgba(0.1, 0.08, 0.08, 1); ctx.set_line_width(4); ctx.move_to(lx, gy - 1100); ctx.line_to(lx, ly - 30); ctx.stroke()
            ctx.move_to(lx - 70, ly + 10); ctx.line_to(lx - 30, ly - 34); ctx.line_to(lx + 30, ly - 34); ctx.line_to(lx + 70, ly + 10); ctx.close_path(); ctx.fill()
            ctx.set_source_rgba(1, 0.95, 0.8, lit); ctx.arc(lx, ly + 12, 18, 0, 2 * math.pi); ctx.fill()
        # table and family
        tx = W / 2 + 170
        ctx.set_source_rgba(0.12, 0.08, 0.07, 1); ctx.rectangle(tx - 230, gy - 120, 460, 18); ctx.fill()
        ctx.rectangle(tx - 210, gy - 102, 14, 102); ctx.rectangle(tx + 196, gy - 102, 14, 102); ctx.fill()
        fam = race.get("family", ["MOM", "KID", "GRANDMA"])
        col = (1.0, 0.93, 0.82) if lit > 0.5 else (0.45, 0.42, 0.42)
        for j, nm in enumerate(fam[:3]):
            fx = tx - 150 + j * 150
            sc = 1.1 if nm != "KID" else 0.8
            figure(ctx, fx, gy - 80 * sc - 10, "cheer" if lit > 0.6 and j != 0 else "stand", gt * 6 + j, col, alpha=0.95, s=sc)
            if lit > 0.2:
                spaced(ctx, nm, fx, gy + 46, 26, (1, 0.9, 0.75), alpha=clamp(lit * 2 - 0.4), sp=0.2)
    else:
        ctx.set_source_rgba(0.05, 0.04, 0.07, 1)
        ctx.move_to(-W, gy + 20); ctx.line_to(W * 0.2, gy); ctx.line_to(W * 0.8, gy); ctx.line_to(2 * W, gy + 30)
        ctx.line_to(2 * W, gy + 70); ctx.line_to(-W, gy + 70); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(1.0, 0.75, 0.45, 0.25 + 0.5 * lit); ctx.set_line_width(4)
        ctx.move_to(W * 0.2, gy); ctx.line_to(W * 0.8, gy); ctx.stroke()
        sx, sy = W / 2, gy - 120
        g = cairo.RadialGradient(sx, sy, 0, sx, sy, 1100)
        g.add_color_stop_rgba(0, 1.0, 0.8, 0.45, 0.25 + 0.6 * lit); g.add_color_stop_rgba(1, 1.0, 0.5, 0.3, 0)
        ctx.set_source(g); ctx.rectangle(-W, gy - 2200, 3 * W, 2200); ctx.fill()
        ctx.set_source_rgba(1.0, 0.85, 0.55, 0.4 + 0.6 * lit); ctx.arc(sx, sy + 40, 110 + 30 * lit, math.pi, 2 * math.pi); ctx.fill()
        if lit > 0:
            for k in range(16):
                ang = math.pi + (k + 0.5) * math.pi / 16
                ctx.move_to(sx, sy + 40)
                ctx.line_to(sx + math.cos(ang - 0.035) * 2400, sy + 40 + math.sin(ang - 0.035) * 2400)
                ctx.line_to(sx + math.cos(ang + 0.035) * 2400, sy + 40 + math.sin(ang + 0.035) * 2400)
                ctx.close_path(); ctx.set_source_rgba(1.0, 0.85, 0.55, 0.07 * lit); ctx.fill()
        fam = race.get("family", [])
        for j, nm in enumerate(fam[:3]):
            fx = W / 2 + 40 + j * 160
            figure(ctx, fx, gy - 84 * 1.0, "cheer" if lit > 0.6 else "stand", gt * 6 + j, (0.12, 0.1, 0.12), alpha=1, s=1.0)
            if lit > 0.2: spaced(ctx, nm, fx, gy + 44, 24, (1, 0.9, 0.75), alpha=clamp(lit * 2 - 0.4), sp=0.2)


def runners(ctx, race, hp, cam, z, anchor, gt, arrive=0.0, hero_dim=1.0):
    xs = lanes(race)
    ctx.save()
    ctx.translate(W / 2, anchor); ctx.scale(z, z); ctx.translate(-W / 2, -cam)
    down = race.get("dir", "down") == "down"
    order = sorted(range(len(xs)), key=lambda i: 1 if race["runners"][i].get("hero") else 0)
    for i in order:
        r = race["runners"][i]
        hero = r.get("hero", False)
        p = runner_p(r, hp)
        stopped = (not hero) and p >= r.get("stop", 1.0) - 1e-6 and r.get("stop", 1.0) < 1.0
        y = wy(race, p)
        col = HERO if hero else GREY
        label_col = HERO if hero else (0.72, 0.74, 0.8)
        if stopped:
            side = -1 if xs[i] < W / 2 else 1
            kind = r.get("distraction", "phone")
            pose = {"phone": "sit_phone", "desk": "sit_desk", "sleep": "sleep", "tired": "tired", "bags": "bags"}.get(kind, "sit_phone")
            ly = y + 74 * S
            fx = xs[i] + side * (40 * S + 95)
            fy = ly - (84 * S if pose == "bags" else 0) - (14 if pose == "sleep" else 0)
            figure(ctx, fx, fy, pose, gt * 3 + i, col, flip=(side < 0) != (pose == "sleep"), alpha=0.92)
            prop(ctx, kind, fx, fy, gt * 3 + i, side < 0)
            label(ctx, r["label"], fx, ly + 92, 28, label_col, alpha=0.9)
        elif hero and arrive > 0:
            gy = wy(race, 1.0) + 74 * S + (60 if down else 0)
            if down:
                xx = xs[i] + (W / 2 + 170 - 300 - xs[i]) * ease(arrive)
            else:
                xx = xs[i] + (W / 2 - 220 - xs[i]) * ease(arrive)
            figure(ctx, xx, gy - 84 * S, "walk" if arrive < 1 else "cheer", gt * 7, col, glow=True)
            label(ctx, r["label"], xx, gy + 74, 32, label_col, glow=True)
        else:
            moving = 0 < p < r.get("stop", 1.0) and (hp - r.get("lag", 0)) < r.get("stop", 1.0)
            ph = (p * L / 62) * math.pi if moving else 0.0
            figure(ctx, xs[i], y, "climb", ph, col, glow=hero, alpha=hero_dim if hero else 1.0)
            label(ctx, r["label"], xs[i], y + 150 * S, 32 if hero else 28, label_col, glow=hero)
    ctx.restore()


def label(ctx, text, x, y, size, col, glow=False, alpha=1.0):
    """runner label, split onto two lines when it is long so neighbours never collide."""
    ws = text.split()
    if len(text) > 9 and len(ws) > 1:
        cut = max(range(1, len(ws)), key=lambda k: -abs(len(" ".join(ws[:k])) - len(" ".join(ws[k:]))))
        lines = [" ".join(ws[:cut]), " ".join(ws[cut:])]
    else:
        lines = [text]
    for k, ln in enumerate(lines):
        spaced(ctx, ln, x, y + k * size * 1.25, size, col, alpha=alpha, sp=0.18, glow=glow)


def hero_index(race):
    for i, r in enumerate(race["runners"]):
        if r.get("hero"): return i
    return len(race["runners"]) - 1


def camera(race, hp):
    return wy(race, hp)


def anchor_y(race):
    return H * 0.44 if race.get("dir", "down") == "down" else H * 0.6


# ------------------------------------------------------------------ overlays
def tape(ctx, text, cx, cy, ang, k):
    """a doubt in the hero's head: a strip of white tape slapped on screen."""
    if k <= 0: return
    font(ctx, MONOF, 40)
    tw = ctx.text_extents(text).x_advance
    sc = back_out(k / 0.35) if k < 0.35 else 1.0
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(ang); ctx.scale(sc, sc)
    ctx.set_source_rgba(0, 0, 0, 0.35); ctx.rectangle(-tw / 2 - 22 + 6, -38 + 8, tw + 44, 64); ctx.fill()
    ctx.set_source_rgba(0.93, 0.92, 0.88, 1)
    ctx.move_to(-tw / 2 - 26, -38); ctx.line_to(tw / 2 + 22, -36); ctx.line_to(tw / 2 + 26, 26); ctx.line_to(-tw / 2 - 22, 28)
    ctx.close_path(); ctx.fill()
    ctx.set_source_rgba(0.08, 0.08, 0.1, 1); ctx.move_to(-tw / 2, 8); ctx.show_text(text)
    ctx.restore()


def captions(ctx, items, t, y=None, col=(0.95, 0.95, 0.95)):
    items = sorted(items, key=lambda c: c.get("at", 0.0))
    for j, c in enumerate(items):
        at = c.get("at", 0.0)
        if t < at: continue
        if j + 1 < len(items) and t >= items[j + 1].get("at", 0.0) and items[j + 1].get("y") == c.get("y"): continue
        cc = HERO if c.get("accent") else col
        n = (t - at) * 26
        spaced(ctx, c["text"], W / 2, c.get("y", y or H * 0.2), c.get("size", 40), cc, sp=0.14, n=n, glow=bool(c.get("accent")))


def title(ctx, lines, t):
    y = 300
    for k, ln in enumerate(lines):
        a = ease_out((t - k * 0.25) / 0.3)
        if a <= 0: continue
        acc = ln.startswith("*")
        txt = ln.strip("*")
        font(ctx, DISPLAY, 96)
        tw = ctx.text_extents(txt).x_advance
        size = 96 * min(1.0, 960 / tw)
        font(ctx, DISPLAY, size); tw = ctx.text_extents(txt).x_advance
        yy = y + (1 - a) * 40
        ctx.move_to(W / 2 - tw / 2, yy); ctx.text_path(txt)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(size * 0.14)
        ctx.set_source_rgba(*INK, 0.9 * a); ctx.stroke_preserve()
        ctx.set_source_rgba(*(HERO if acc else (1, 1, 1)), a); ctx.fill()
        y += size * 1.15


def vignette(ctx, strength=0.65):
    g = cairo.RadialGradient(W / 2, H * 0.45, H * 0.25, W / 2, H * 0.45, H * 0.8)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, strength)
    ctx.set_source(g); ctx.paint()


def grain(ctx, gt):
    import random
    rnd = random.Random(int(gt * 30))
    for _ in range(260):
        x, y = rnd.random() * W, rnd.random() * H
        ctx.set_source_rgba(1, 1, 1, 0.035); ctx.rectangle(x, y, 2, 2); ctx.fill()


# ------------------------------------------------------------------ scenes
def draw_race(ctx, scene, t, dur, style, gt):
    race = scene["race"]
    p0, p1 = scene.get("p", [0, 1])
    u = t / dur
    hp = p0 + (p1 - p0) * (u if scene.get("linear") else ease(u) * 0.35 + u * 0.65)
    z0, z1 = scene.get("zoom", [1.0, 1.0])
    z = z0 + (z1 - z0) * ease(u)
    cam = camera(race, hp)
    anc = anchor_y(race)
    if z < 0.999:                                       # zooming out: drift towards the middle of the whole race
        w = clamp((1 - z) / 0.6)
        cam = cam * (1 - w) + wy(race, hp * 0.75) * w
    background(ctx, race, cam, z, gt)
    world(ctx, race, cam, z, anc, gt, lit=0.0)
    runners(ctx, race, hp, cam, z, anc, gt)
    vignette(ctx, 0.55)
    # doubts: tapes around the hero
    for k, tp in enumerate(scene.get("tapes", [])):
        at = tp.get("at", 0.0)
        if t >= at:
            side = -1 if k % 2 == 0 else 1
            tape(ctx, tp["text"], W / 2 + side * 170, anc - 330 + k * 120, side * 0.05 - 0.02, t - at)
    # first scene of the video: the hook title is already there on frame 0 (thumbnail + clean loop)
    if scene.get("title"): title(ctx, scene["title"], t + (0.8 if abs(gt - t) < 1e-6 else 0.0))
    captions(ctx, scene.get("caption", []), t)
    grain(ctx, gt)


def draw_define(ctx, scene, t, dur, style, gt):
    ctx.set_source_rgb(0.035, 0.035, 0.045); ctx.paint()
    g = cairo.RadialGradient(W / 2, H * 0.45, 0, W / 2, H * 0.45, 900)
    g.add_color_stop_rgba(0, 0.6, 0.45, 0.25, 0.10); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g); ctx.paint()
    x0, y = 140, H * 0.36
    a = ease_out(t / 0.4)
    font(ctx, SERIF, 128, bold=False)
    ctx.set_source_rgba(1, 1, 1, a); ctx.move_to(x0, y); ctx.show_text(scene["word"])
    font(ctx, SERIF, 42, bold=False, italic=True)
    ctx.set_source_rgba(0.7, 0.68, 0.64, ease_out((t - 0.3) / 0.4))
    ctx.move_to(x0 + 6, y + 70); ctx.show_text("%s  •  %s" % (scene.get("phon", ""), scene.get("kind", "noun")))
    font(ctx, SERIF, 54, bold=False)
    lines = wrap(ctx, scene["text"], W - 2 * x0)
    n = max(0.0, (t - 0.7) * 34)
    yy = y + 170
    for ln in lines:
        k = int(min(len(ln), n)); n -= len(ln)
        if k <= 0: break
        ctx.set_source_rgba(0.88, 0.86, 0.82, 1); ctx.move_to(x0, yy); ctx.show_text(ln[:k]); yy += 76
    if scene.get("line") and t > dur * 0.55:
        spaced(ctx, scene["line"], W / 2, H * 0.74, 38, HERO, sp=0.12, n=(t - dur * 0.55) * 26, glow=True)
    vignette(ctx, 0.5); grain(ctx, gt)


def draw_big(ctx, scene, t, dur, style, gt):
    ctx.set_source_rgb(0.02, 0.02, 0.03); ctx.paint()
    words = scene["words"]
    wd = dur / len(words); i = min(len(words) - 1, int(t / wd)); lt = t - i * wd
    w = words[i]; acc = w.startswith("*"); w = w.strip("*")
    font(ctx, SERIF, 240)
    tw = ctx.text_extents(w).x_advance
    size = 240 * min(1.0, 940 / tw)
    sc = 1.25 - 0.25 * ease_out(lt / 0.22)
    ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(sc, sc)
    font(ctx, SERIF, size); tw = ctx.text_extents(w).x_advance
    col = HERO if acc else (1, 1, 1)
    for r, a in ((26, 0.06), (12, 0.12)):
        ctx.move_to(-tw / 2, size * 0.33); ctx.text_path(w); ctx.set_source_rgba(*col, a); ctx.set_line_width(r); ctx.stroke()
    ctx.move_to(-tw / 2, size * 0.33); ctx.text_path(w); ctx.set_source_rgba(*col, 1); ctx.fill()
    ctx.restore()
    grain(ctx, gt)


def draw_goal(ctx, scene, t, dur, style, gt):
    race = scene["race"]
    arrive = clamp(t / (dur * 0.35))
    lit = ease((t - dur * 0.22) / 0.9)
    down = race.get("dir", "down") == "down"
    cam0 = camera(race, 0.97)
    cam1 = wy(race, 1.0) + (-260 if down else 160)
    cam = cam0 + (cam1 - cam0) * ease(t / (dur * 0.4))
    anc = anchor_y(race)
    background(ctx, race, cam, 1.0, gt)
    world(ctx, race, cam, 1.0, anc, gt, lit=lit)
    runners(ctx, race, 1.0, cam, 1.0, anc, gt, arrive=arrive)
    if lit > 0:                                          # flash when the light comes on
        f = clamp(1 - (t - dur * 0.22) / 0.5)
        ctx.set_source_rgba(1, 0.92, 0.75, 0.55 * f * (lit > 0)); ctx.paint()
    vignette(ctx, 0.5)
    y = H * 0.16
    for k, ln in enumerate(scene.get("punch", [])):
        at = dur * 0.4 + k * 0.9
        if t >= at:
            acc = ln.startswith("*")
            spaced(ctx, ln.strip("*"), W / 2, y + k * 70, 46, HERO if acc else (1, 1, 1), sp=0.12, n=(t - at) * 28, glow=acc)
    sl = scene.get("slogan", [])
    if sl and t > dur * 0.72:
        a = ease_out((t - dur * 0.72) / 0.5)
        for k, ln in enumerate(sl):
            spaced(ctx, ln.strip("*"), W / 2, H * 0.86 + k * 62, 40, HERO if ln.startswith("*") else (1, 1, 1),
                   alpha=a, sp=0.1, fam=DISPLAY)
    grain(ctx, gt)


TYPES = {"race": draw_race, "define": draw_define, "big": draw_big, "goal": draw_goal}


def draw(ctx, scene, t, dur, style, gt):
    TYPES[scene["type"]](ctx, scene, t, dur, style, gt)


def validate(script, errs):
    race = script.get("race")
    if not race or not race.get("runners"):
        errs.append("allegory needs a top-level race with runners"); return
    if sum(1 for r in race["runners"] if r.get("hero")) != 1:
        errs.append("race needs exactly one hero runner")
    for r in race["runners"]:
        if len(r.get("label", "")) > 16: errs.append("runner label max 16 characters: " + r.get("label", ""))
        if not r.get("hero") and r.get("stop", 1.0) >= 1.0: errs.append("every non-hero runner needs a stop < 1")
    for i, s in enumerate(script["scenes"]):
        if s.get("type") == "define" and not (s.get("word") and s.get("text")): errs.append("scene %d: define needs word and text" % i)
        if s.get("type") == "big" and not s.get("words"): errs.append("scene %d: big needs words" % i)
