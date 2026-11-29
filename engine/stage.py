"""TimeGlass STAGE look (owner 2026-11-29 19:17, 10 reference explainer videos): dark minimal stage, a glossy floor
that mirrors everyone, a few strongly lit objects (lamp cones, a low sun or moon, a lit window), soft glowing
3D-ish stick figures with thick rounded limbs. Colours stay TimeGlass: purple night, orange-gold sunset light
for BACK THEN, cold blue screen light for TODAY.
"""
import math, random
import cairo

W, H = 1080, 1920
GY = 1450

THEN = dict(top=(0.07, 0.035, 0.11), mid=(0.17, 0.07, 0.20), hor=(0.62, 0.25, 0.22), sun=(1.0, 0.72, 0.38),
            lamp=(1.0, 0.78, 0.45), floor=(0.06, 0.03, 0.07), body=(0.99, 0.95, 0.88), glow=(1.0, 0.72, 0.4),
            line=(1.0, 0.82, 0.62))
TODAY = dict(top=(0.015, 0.02, 0.045), mid=(0.035, 0.05, 0.10), hor=(0.10, 0.16, 0.30), sun=(0.78, 0.86, 1.0),
             lamp=(0.62, 0.8, 1.0), floor=(0.012, 0.016, 0.03), body=(0.86, 0.89, 0.95), glow=(0.5, 0.72, 1.0),
             line=(0.62, 0.74, 0.95))
INTERIOR = {"living_day", "kitchen_morning", "living_evening", "bedroom_dawn", "office_night", "hospital_night", "school_stage"}
DARK_SETS = {"living_evening", "office_night", "hospital_night", "city_rain", "city_dusk"}


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, u): return a + (b - a) * u


def mixc(c1, c2, u): return tuple(lerp(a, b, u) for a, b in zip(c1, c2))


def pal(scene):
    era = scene.get("era")
    if era is None:
        era = "today" if scene.get("set") in DARK_SETS else "then"
    return TODAY if era == "today" else THEN


def glow(ctx, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(0.35, *col, a * 0.35); g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()


def cone(ctx, x, y, w_top, w_bot, ybot, col, a, flick=1.0):
    """a lamp's light cone falling to the floor + the pool of light it makes"""
    g = cairo.LinearGradient(0, y, 0, ybot)
    g.add_color_stop_rgba(0, *col, a * flick); g.add_color_stop_rgba(1, *col, a * 0.25 * flick)
    ctx.move_to(x - w_top / 2, y); ctx.line_to(x + w_top / 2, y); ctx.line_to(x + w_bot / 2, ybot); ctx.line_to(x - w_bot / 2, ybot)
    ctx.close_path(); ctx.set_source(g); ctx.fill()
    ctx.save(); ctx.translate(x, ybot); ctx.scale(w_bot * 0.62, 34)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
    g.add_color_stop_rgba(0, *col, 0.55 * a * 2.2 * flick); g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def outline(ctx, col, a=0.55, w=3.0):
    ctx.set_source_rgba(*col, a); ctx.set_line_width(w); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()


def lamp_post(ctx, x, c, t, k=1.0):
    top = GY - 560 * k
    ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.rectangle(x - 6, top, 12, GY - top); ctx.fill()
    ctx.move_to(x - 30, top + 6); ctx.line_to(x + 30, top + 6); ctx.line_to(x + 18, top - 22); ctx.line_to(x - 18, top - 22); ctx.close_path(); ctx.fill()
    fl = 0.94 + 0.06 * math.sin(t * 13 + x)
    cone(ctx, x, top + 6, 50, 520 * k, GY, c["lamp"], 0.16, fl)
    glow(ctx, x, top + 4, 90, c["lamp"], 0.9 * fl)
    ctx.set_source_rgb(1, 0.97, 0.9); ctx.arc(x, top + 8, 9, 0, 2 * math.pi); ctx.fill()


def tree(ctx, x, c, t, s=1.0, lit=True):
    ctx.set_source_rgb(0.07, 0.035, 0.07)
    ctx.move_to(x - 16 * s, GY); ctx.curve_to(x - 10 * s, GY - 160 * s, x - 18 * s, GY - 260 * s, x - 4 * s, GY - 340 * s)
    ctx.line_to(x + 8 * s, GY - 340 * s); ctx.curve_to(x + 14 * s, GY - 240 * s, x + 12 * s, GY - 140 * s, x + 18 * s, GY); ctx.close_path(); ctx.fill()
    rng = random.Random(int(x))
    for k in range(9):
        bx = x + rng.uniform(-150, 150) * s; by = GY - (360 + rng.uniform(-60, 140)) * s; r = rng.uniform(70, 120) * s
        ctx.arc(bx, by, r, 0, 2 * math.pi); ctx.fill()
    if lit:
        for k in range(24):
            bx = x + rng.uniform(-200, 200) * s; by = GY - (300 + rng.uniform(0, 300)) * s
            a = 0.4 + 0.5 * abs(math.sin(t * rng.uniform(0.8, 2.0) + k))
            glow(ctx, bx, by, 14 * s, c["sun"], a * 0.8)
            ctx.set_source_rgba(1, 0.92, 0.7, a); ctx.arc(bx, by, 3.2 * s, 0, 2 * math.pi); ctx.fill()


def house(ctx, x, c, t, s=1.0):
    w, h = 300 * s, 210 * s
    ctx.set_source_rgb(0.06, 0.035, 0.07)
    ctx.rectangle(x - w / 2, GY - h, w, h); ctx.fill()
    ctx.move_to(x - w / 2 - 24 * s, GY - h); ctx.line_to(x, GY - h - 150 * s); ctx.line_to(x + w / 2 + 24 * s, GY - h); ctx.close_path(); ctx.fill()
    ctx.move_to(x - w / 2 - 24 * s, GY - h); ctx.line_to(x, GY - h - 150 * s); ctx.line_to(x + w / 2 + 24 * s, GY - h)
    outline(ctx, c["line"], 0.35, 3)
    for wx in (x - 80 * s, x + 80 * s):
        glow(ctx, wx, GY - h * 0.55, 120 * s, c["lamp"], 0.35)
        ctx.set_source_rgb(*mixc(c["lamp"], (1, 1, 1), 0.3)); ctx.rectangle(wx - 34 * s, GY - h * 0.55 - 30 * s, 68 * s, 60 * s); ctx.fill()
        ctx.set_source_rgb(0.06, 0.035, 0.07); ctx.rectangle(wx - 2 * s, GY - h * 0.55 - 30 * s, 4 * s, 60 * s); ctx.fill()
    ctx.set_source_rgba(*c["lamp"], 0.5); ctx.rectangle(x - 22 * s, GY - 110 * s, 44 * s, 110 * s); ctx.stroke()


def goal_post(ctx, x, c):
    ctx.set_source_rgba(1, 1, 1, 0.85); ctx.set_line_width(7)
    ctx.move_to(x, GY); ctx.line_to(x, GY - 230); ctx.line_to(x + 300, GY - 230); ctx.line_to(x + 300, GY); ctx.stroke()
    ctx.set_source_rgba(1, 1, 1, 0.14); ctx.set_line_width(1.5)
    for k in range(1, 12):
        ctx.move_to(x + k * 25, GY - 230); ctx.line_to(x + k * 25 + 20, GY); ctx.stroke()
    for k in range(1, 9):
        ctx.move_to(x, GY - k * 26); ctx.line_to(x + 300, GY - k * 26 + 8); ctx.stroke()


def sky(ctx, c, t, rng, sun=True, stars=True, sun_xy=(540, 1240), sun_r=150):
    g = cairo.LinearGradient(0, 0, 0, GY)
    g.add_color_stop_rgb(0, *c["top"]); g.add_color_stop_rgb(0.55, *c["mid"]); g.add_color_stop_rgb(1, *c["hor"])
    ctx.set_source(g); ctx.paint()
    if stars:
        for i in range(110):
            x, y = rng.uniform(0, W), rng.uniform(0, GY * 0.62)
            a = (0.2 + 0.6 * abs(math.sin(t * rng.uniform(0.4, 1.8) + i))) * (1 - y / (GY * 0.7))
            ctx.set_source_rgba(1, 0.95, 0.9, a); ctx.arc(x, y, rng.uniform(0.8, 2.2), 0, 2 * math.pi); ctx.fill()
    if sun:
        sx, sy = sun_xy
        glow(ctx, sx, sy, 950, c["sun"], 0.45)
        glow(ctx, sx, sy, 380, c["sun"], 0.6)
        ctx.set_source_rgb(*mixc(c["sun"], (1, 1, 1), 0.35)); ctx.arc(sx, sy, sun_r, 0, 2 * math.pi); ctx.fill()


def hills(ctx, c, rng, y0, amp, col, edge_a=0.25):
    ctx.move_to(-200, GY + 10)
    x = -200; pts = []
    while x <= W + 200:
        pts.append((x, y0 - amp * (0.5 + 0.5 * math.sin(x / 210.0 + rng.uniform(0, 0.4)))))
        x += 60
    ctx.move_to(-200, GY + 10)
    for p in pts: ctx.line_to(*p)
    ctx.line_to(W + 200, GY + 10); ctx.close_path(); ctx.set_source_rgb(*col); ctx.fill()
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    outline(ctx, c["line"], edge_a, 2.2)


def floor(ctx, c, reflect=True):
    g = cairo.LinearGradient(0, GY, 0, H)
    g.add_color_stop_rgb(0, *mixc(c["floor"], c["hor"], 0.18)); g.add_color_stop_rgb(0.25, *c["floor"]); g.add_color_stop_rgb(1, 0.0, 0.0, 0.0)
    ctx.set_source(g); ctx.rectangle(-400, GY, W + 800, H - GY + 400); ctx.fill()
    ctx.set_source_rgba(*c["line"], 0.35); ctx.set_line_width(2.5); ctx.move_to(-400, GY); ctx.line_to(W + 400, GY); ctx.stroke()


def outdoor(ctx, name, scene, t, rng, c, football):
    sky(ctx, c, t, rng, sun=True, stars=True, sun_xy=(540 + (rng.uniform(-200, 200)), GY - 60), sun_r=130)
    hills(ctx, c, rng, GY - 210, 90, mixc(c["mid"], c["top"], 0.4), 0.18)
    hills(ctx, c, rng, GY - 110, 60, mixc(c["top"], (0, 0, 0), 0.3), 0.28)
    if name.startswith("beach"):
        ctx.set_source_rgb(*mixc(c["hor"], c["top"], 0.5)); ctx.rectangle(-200, GY - 120, W + 400, 120); ctx.fill()
        for k in range(26):
            y = GY - 115 + k * 4.5
            a = 0.5 * (1 - k / 26)
            ctx.set_source_rgba(*c["sun"], a); ctx.rectangle(540 - 60 - k * 4 + 8 * math.sin(t * 2 + k), y, 120 + k * 8, 2); ctx.fill()
    elif name.startswith("city"):
        for i in range(-2, 16):
            bw = 80 + (i * 37) % 70; bh = 180 + (i * 97) % 420
            x = i * 75
            ctx.set_source_rgb(*mixc(c["top"], (0, 0, 0), 0.25)); ctx.rectangle(x, GY - bh, bw, bh); ctx.fill()
            ctx.rectangle(x, GY - bh, bw, bh); outline(ctx, c["line"], 0.15, 1.5)
            for j in range(int(bh / 40)):
                for q in range(int(bw / 26)):
                    if (i * 13 + j * 7 + q * 3) % 5 == 0:
                        ctx.set_source_rgba(*c["lamp"], 0.75); ctx.rectangle(x + 8 + q * 26, GY - bh + 16 + j * 40, 9, 14); ctx.fill()
    else:
        if name.startswith("garden"):
            house(ctx, 820, c, t, 1.0)
        tree(ctx, 150 if not football else 120, c, t, 1.15)
    if football:
        goal_post(ctx, 700, c)
    lamp_post(ctx, 960 if not name.startswith("garden") else 560, c, t)


def interior(ctx, name, scene, t, rng, c):
    wall_top = mixc(c["top"], (0, 0, 0), 0.1); wall_bot = c["mid"]
    g = cairo.LinearGradient(0, 0, 0, GY)
    g.add_color_stop_rgb(0, *wall_top); g.add_color_stop_rgb(1, *wall_bot)
    ctx.set_source(g); ctx.paint()
    # window with the sky and moon / sun
    wx, wy, ww, wh = (150, 560, 300, 360) if name != "office_night" else (90, 420, 900, 520)
    g = cairo.LinearGradient(0, wy, 0, wy + wh)
    g.add_color_stop_rgb(0, *c["top"]); g.add_color_stop_rgb(1, *c["hor"])
    ctx.set_source(g); ctx.rectangle(wx, wy, ww, wh); ctx.fill()
    if name == "office_night":
        for i in range(12):
            bx = wx + i * 78; bh = 160 + (i * 61) % 260
            ctx.set_source_rgb(*mixc(c["top"], (0, 0, 0), 0.3)); ctx.rectangle(bx, wy + wh - bh, 64, bh); ctx.fill()
            for j in range(int(bh / 36)):
                if (i + j) % 3 == 0:
                    ctx.set_source_rgba(*c["lamp"], 0.7); ctx.rectangle(bx + 14, wy + wh - bh + 12 + j * 36, 10, 12); ctx.fill()
    else:
        mx, my = wx + ww * 0.68, wy + wh * 0.3
        glow(ctx, mx, my, 140, c["sun"], 0.6)
        ctx.set_source_rgb(*mixc(c["sun"], (1, 1, 1), 0.5)); ctx.arc(mx, my, 30, 0, 2 * math.pi); ctx.fill()
        for i in range(14):
            ctx.set_source_rgba(1, 1, 1, 0.5); ctx.arc(wx + rng.uniform(10, ww - 10), wy + rng.uniform(10, wh * 0.6), 1.5, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgb(*mixc(wall_bot, (0, 0, 0), 0.5))
    ctx.set_line_width(14); ctx.rectangle(wx, wy, ww, wh); ctx.stroke()
    ctx.set_line_width(7); ctx.move_to(wx + ww / 2, wy); ctx.line_to(wx + ww / 2, wy + wh); ctx.move_to(wx, wy + wh / 2); ctx.line_to(wx + ww, wy + wh / 2); ctx.stroke()
    # light falling in from the window onto the floor
    ctx.move_to(wx, wy + wh); ctx.line_to(wx + ww, wy + wh); ctx.line_to(wx + ww + 260, GY); ctx.line_to(wx + 120, GY); ctx.close_path()
    ctx.set_source_rgba(*c["sun"], 0.05); ctx.fill()
    if name != "office_night":
        # door with warm light leaking around it
        dx = 760
        ctx.set_source_rgb(*mixc(wall_bot, (0, 0, 0), 0.45)); ctx.rectangle(dx, GY - 540, 210, 540); ctx.fill()
        ctx.rectangle(dx, GY - 540, 210, 540); outline(ctx, c["lamp"], 0.35, 3)
        ctx.set_source_rgba(*c["lamp"], 0.7); ctx.rectangle(dx + 196, GY - 530, 4, 530); ctx.fill()
        ctx.set_source_rgb(*c["lamp"]); ctx.arc(dx + 30, GY - 270, 7, 0, 2 * math.pi); ctx.fill()
        # picture frames
        for fx, fy, fw, fh in ((520, 640, 120, 90), (540, 760, 90, 110)):
            ctx.rectangle(fx, fy, fw, fh); outline(ctx, c["line"], 0.3, 3)
        # floor lamp
        lx = 560 if name in ("living_day", "living_evening", "bedroom_dawn") else 640
        top = GY - 600
        ctx.set_source_rgb(0.03, 0.02, 0.04); ctx.rectangle(lx - 4, top, 8, 600); ctx.fill()
        ctx.move_to(lx - 60, top + 40); ctx.line_to(lx + 60, top + 40); ctx.line_to(lx + 38, top - 30); ctx.line_to(lx - 38, top - 30); ctx.close_path()
        ctx.set_source_rgb(*mixc(c["lamp"], (1, 1, 1), 0.2)); ctx.fill()
        fl = 0.95 + 0.05 * math.sin(t * 9)
        cone(ctx, lx, top + 40, 120, 640, GY, c["lamp"], 0.12, fl)
        glow(ctx, lx, top + 10, 260, c["lamp"], 0.55 * fl)
        if name == "kitchen_morning":
            ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.rectangle(-20, GY - 300, 420, 300); ctx.fill()
            ctx.rectangle(-20, GY - 300, 420, 300); outline(ctx, c["line"], 0.25, 2.5)
        if name == "living_evening":
            glow(ctx, 330, GY - 420, 380, (0.45, 0.65, 1.0), 0.25 + 0.05 * math.sin(t * 7))
    else:
        for k, mxp in enumerate((300, 780)):
            glow(ctx, mxp, GY - 420, 300, (0.4, 0.65, 1.0), 0.35 + 0.05 * math.sin(t * 6 + k))
    # rug
    ctx.save(); ctx.translate(540, GY + 60); ctx.scale(420, 46)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
    g.add_color_stop_rgba(0, *c["lamp"], 0.16); g.add_color_stop_rgba(1, *c["lamp"], 0)
    ctx.set_source(g); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def background(ctx, scene, t, dur, idx, seed, football=False):
    name = scene.get("set", "park_day")
    c = pal(scene)
    rng = random.Random(seed * 131 + sum(map(ord, name)))
    if name in INTERIOR:
        interior(ctx, name, scene, t, rng, c)
    else:
        outdoor(ctx, name, scene, t, rng, c, football)
    floor(ctx, c)
    return c


def motes(ctx, c, t, seed):
    rng = random.Random(seed)
    for k in range(40):
        x = (rng.uniform(0, W) + t * rng.uniform(-12, 12)) % W
        y = (rng.uniform(200, GY) - t * rng.uniform(6, 22)) % GY
        a = 0.15 + 0.35 * abs(math.sin(t * rng.uniform(0.5, 1.5) + k))
        ctx.set_source_rgba(*c["sun"], a); ctx.arc(x, y, rng.uniform(1.2, 3.2), 0, 2 * math.pi); ctx.fill()


def vignette(ctx, a=0.75):
    g = cairo.RadialGradient(W / 2, H * 0.55, H * 0.22, W / 2, H * 0.55, H * 0.78)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, a)
    ctx.set_source(g); ctx.paint()


# ------------------------------------------------------------------ figures
def body_paths(ctx, P, who, d, k):
    """thick rounded limbs: returns list of (kind, points, width)"""
    leg, arm, torso = 37 * k, 30 * k, 56 * k
    return [("back", [P["hip"], P["lknee"], P["lfoot"]], leg), ("back", [P["sh"], P["lelb"], P["lhand"]], arm),
            ("torso", [P["hip"], P["neck"]], torso),
            ("front", [P["hip"], P["rknee"], P["rfoot"]], leg), ("front", [P["sh"], P["relb"], P["rhand"]], arm)]


def _stroke(ctx, pts, w, col, a=1.0):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*col, a); ctx.set_line_width(w)
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    ctx.stroke()


def glow_figure(ctx, P, f, c, dark=False):
    """soft, glowing, slightly 3D stick person (or the dark grandpa with a gold rim)"""
    d = f["dir"]; who = f["who"]; s = f["s"]
    k = s * (1.12 if who == "child" else 1.0)
    R = P["B"]["R"] * 1.42
    hx, hy = P["head"]
    parts = body_paths(ctx, P, who, d, k)
    body = (0.09, 0.06, 0.1) if dark else c["body"]
    back = (0.06, 0.04, 0.07) if dark else mixc(c["body"], c["mid"], 0.28)
    gl = c["glow"]
    # glow halo (vector, cheap)
    for extra, a in ((44, 0.05), (26, 0.08), (12, 0.13)):
        for kind, pts, w in parts:
            _stroke(ctx, pts, w + extra * k, gl, a * (1.4 if dark else 1.0))
        ctx.set_source_rgba(*gl, a * (1.4 if dark else 1.0)); ctx.arc(hx, hy, R + extra * 0.5 * k, 0, 2 * math.pi); ctx.fill()
    if dark:                                              # gold rim on the dark grandpa
        for kind, pts, w in parts:
            _stroke(ctx, [(x - d * 2.5, y - 3) for x, y in pts], w + 5 * k, gl, 0.85)
        ctx.set_source_rgba(*gl, 0.9); ctx.arc(hx - d * 2.5, hy - 3, R + 2.5 * k, 0, 2 * math.pi); ctx.fill()
    for kind, pts, w in parts:
        _stroke(ctx, pts, w, back if kind == "back" else body)
        if not dark:                                      # soft highlight along the lit side
            _stroke(ctx, [(x - d * w * 0.16, y - w * 0.12) for x, y in pts], w * 0.36, (1, 1, 1), 0.45 if kind != "back" else 0.18)
    if who in ("mom", "grandma") and not dark:            # dress
        hx0, hy0 = P["hip"]; nx, ny = P["neck"]
        wx, wy = lerp(hx0, nx, 0.35), lerp(hy0, ny, 0.35)
        ky = max(P["lknee"][1], P["rknee"][1])
        ctx.move_to(wx - 22 * k, wy); ctx.line_to(wx + 22 * k, wy)
        ctx.line_to(hx0 + 50 * k, ky + 6 * k); ctx.line_to(hx0 - 50 * k, ky + 6 * k); ctx.close_path()
        ctx.set_source_rgb(*body); ctx.fill()
    # head: sphere shading
    g = cairo.RadialGradient(hx - d * R * 0.35, hy - R * 0.4, R * 0.1, hx, hy, R * 1.05)
    if dark:
        g.add_color_stop_rgb(0, 0.16, 0.12, 0.16); g.add_color_stop_rgb(1, 0.06, 0.04, 0.07)
    else:
        g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(1, *mixc(c["body"], c["mid"], 0.25))
    ctx.set_source(g); ctx.arc(hx, hy, R, 0, 2 * math.pi); ctx.fill()
    hair = body
    ctx.set_source_rgb(*hair)
    if who == "mom":
        ctx.arc(hx - d * R * 0.85, hy - R * 0.2, R * 0.5, 0, 2 * math.pi); ctx.fill()
    elif who == "grandma":
        ctx.arc(hx - d * R * 0.5, hy - R * 0.85, R * 0.45, 0, 2 * math.pi); ctx.fill()
    elif who == "child":
        ctx.move_to(hx - d * R * 0.2, hy - R * 0.9); ctx.curve_to(hx + d * R * 0.1, hy - R * 1.6, hx + d * R * 0.6, hy - R * 1.4, hx + d * R * 0.4, hy - R * 0.85)
        ctx.close_path(); ctx.fill()
    elif who == "grandpa":
        # flat cap + beard
        ctx.set_source_rgb(*body)
        ctx.move_to(hx - R * 1.05 * d, hy - R * 0.25); ctx.curve_to(hx - R * 0.9 * d, hy - R * 1.35, hx + R * 0.9 * d, hy - R * 1.35, hx + R * 1.0 * d, hy - R * 0.45)
        ctx.line_to(hx + R * 1.55 * d, hy - R * 0.3); ctx.line_to(hx + R * 0.9 * d, hy - R * 0.15); ctx.close_path(); ctx.fill()
        ctx.move_to(hx + R * 0.95 * d, hy + R * 0.05); ctx.curve_to(hx + R * 1.1 * d, hy + R * 0.9, hx + R * 0.3 * d, hy + R * 1.45, hx - R * 0.1 * d, hy + R * 0.85)
        ctx.close_path(); ctx.fill()
    P = dict(P); P["B"] = dict(P["B"]); P["B"]["R"] = R
    return P


def props_in_hand(ctx, st, P, c):
    if st.get("phone"):
        x, y = P["rhand"]; rr = 170 * st["s"]
        glow(ctx, x, y - 10, rr, (0.55, 0.78, 1.0), 0.75)
        ctx.set_source_rgb(0.85, 0.95, 1); ctx.rectangle(x - 9, y - 25, 18, 30); ctx.fill()
    if st.get("ball_hand"):
        x, y = P["rhand"]; r = 22 * st["s"]
        ctx.set_source_rgb(1, 1, 1); ctx.arc(x + st["dir"] * 14 * st["s"], y - 10 * st["s"], r, 0, 2 * math.pi); ctx.fill()


def furniture(ctx, st, c, t):
    """dark furniture with a light edge (stage look)"""
    hx, hy = st["hip"]; d = st["dir"]
    FLOOR = 1240
    col = (0.05, 0.03, 0.06); edge = c["line"]
    if st["furniture"] == "armchair":
        bx = hx - d * 60
        ctx.set_source_rgb(*col)
        ctx.rectangle(min(bx, hx + d * 110) - 10, hy + 8, 190, 50)
        ctx.rectangle(min(bx - d * 18, bx + d * 18) - 14, hy - 230, 56, 290)
        ctx.fill_preserve(); outline(ctx, edge, 0.4, 3)
        ctx.set_line_width(12); ctx.set_source_rgb(*col)
        for lx in (bx, hx + d * 92):
            ctx.move_to(lx, hy + 50); ctx.line_to(lx, FLOOR); ctx.stroke()
    elif st["furniture"] == "desk":
        top = hy - 62; x0 = hx + d * 70; x1 = hx + d * 330
        xa, xb = min(x0, x1), max(x0, x1)
        ctx.set_source_rgb(*col); ctx.rectangle(xa, top, xb - xa, 14); ctx.fill_preserve(); outline(ctx, edge, 0.4, 2.5)
        for lx in (xa + 14, xb - 26):
            ctx.rectangle(lx, top + 14, 10, FLOOR - top - 14); ctx.fill()
        mx = hx + d * 236
        ctx.rectangle(mx - 70, top - 120, 140, 96); ctx.set_source_rgb(*col); ctx.fill_preserve(); outline(ctx, (0.6, 0.8, 1), 0.6, 3)
        ctx.set_source_rgba(0.6, 0.82, 1, 0.75 + 0.1 * math.sin(t * 9)); ctx.rectangle(mx - 62, top - 112, 124, 80); ctx.fill()
        glow(ctx, mx, top - 70, 300, (0.5, 0.75, 1.0), 0.45)
        ctx.set_source_rgb(*col); ctx.rectangle(hx - 50, hy + 14, 100, 14); ctx.fill()
        ctx.rectangle(hx - d * 52 - 5, hy - 160, 10, 180); ctx.fill()
