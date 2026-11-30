"""TimeGlass STAGE look (owner 2026-11-29 19:17, 10 reference explainer videos): dark minimal stage, a glossy floor
that mirrors everyone, a few strongly lit objects (lamp cones, a low sun or moon, a lit window), soft glowing
3D-ish stick figures with thick rounded limbs. Colours stay TimeGlass: purple night, orange-gold sunset light
for BACK THEN, cold blue screen light for TODAY.
"""
import math, random
import cairo

W, H = 1080, 1920
GY = 1450

THEN = dict(top=(0.16, 0.07, 0.20), mid=(0.36, 0.14, 0.30), hor=(0.95, 0.48, 0.30), sun=(1.0, 0.80, 0.48),
            lamp=(1.0, 0.80, 0.50), floor=(0.13, 0.06, 0.10), body=(0.99, 0.95, 0.88), glow=(1.0, 0.74, 0.42),
            line=(1.0, 0.85, 0.65), warm=1.0)
TODAY = dict(top=(0.05, 0.04, 0.10), mid=(0.10, 0.09, 0.19), hor=(0.30, 0.22, 0.36), sun=(0.95, 0.85, 0.80),
             lamp=(1.0, 0.74, 0.46), floor=(0.04, 0.03, 0.06), body=(0.86, 0.89, 0.95), glow=(0.95, 0.70, 0.50),
             line=(0.85, 0.75, 0.80), warm=0.45)
INTERIOR = {"living_day", "kitchen_morning", "living_evening", "bedroom_dawn", "office_night", "hospital_night", "school_stage"}
DARK_SETS = {"living_evening", "office_night", "hospital_night", "city_rain", "city_dusk", "street_night",
             "fairground_night", "rooftop_night", "stadium_night", "cinema_night"}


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
    if name in NEW_SETS:
        extra_outdoor(ctx, name, t, rng, c)
        if name in ("campfire_night", "street_night", "lake_day", "mountain_day"):
            return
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
    import places as PL
    if name in PL.SETS:
        ct = PL.tinted(name, c)
        PL.draw(ctx, name, t, rng, ct)
        floor(ctx, ct)
        PL.after_floor(ctx, name, t, ct)
        warmth(ctx, ct)
        PL.front(ctx, name, t)
        return c
    if name == "cafe_evening":
        cafe(ctx, t, rng, c)
    elif name in INTERIOR:
        interior(ctx, name, scene, t, rng, c)
    else:
        outdoor(ctx, name, scene, t, rng, c, football)
    decor(ctx, name, t, random.Random(seed * 7 + 3), c)
    floor(ctx, c)
    warmth(ctx, c)
    return c


def warmth(ctx, c):
    """friendly warm light rising from the bottom of every set"""
    g = cairo.LinearGradient(0, GY - 700, 0, GY + 200)
    g.add_color_stop_rgba(0, 1.0, 0.62, 0.35, 0); g.add_color_stop_rgba(0.75, 1.0, 0.62, 0.35, 0.16 * c.get("warm", 1.0))
    g.add_color_stop_rgba(1, 1.0, 0.62, 0.35, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(g); ctx.paint(); ctx.restore()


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


def _rimfill(ctx, body, rim):
    ctx.set_source_rgb(*body); ctx.fill_preserve()
    ctx.set_source_rgba(*rim, 0.55); ctx.set_line_width(2.4); ctx.stroke()


def glow_figure(ctx, P, f, c, dark=True):
    """owner 2026-11-29 20:05: every figure SOLID BLACK like grandpa, in the same nice style: thick rounded limbs,
    a bright rim light on the lit edge, a softer one on the other, a glossy edge line, a halo and a floor shadow."""
    d = f["dir"]; who = f["who"]; s = f["s"]
    k = s * (1.12 if who == "child" else 1.0)
    R = P["B"]["R"] * 1.42
    hx, hy = P["head"]
    parts = body_paths(ctx, P, who, d, k)
    body = (0.035, 0.025, 0.045)
    back = (0.11, 0.08, 0.12)
    gl = c["glow"]; ls = c.get("ls", -1)             # side the main light comes from
    rim = mixc(gl, (1, 1, 1), 0.35)
    # floor shadow: contact + a long soft one away from the light
    FLOOR = 1240
    fx = (P["lfoot"][0] + P["rfoot"][0]) / 2
    lift = max(0.0, FLOOR - max(P["lfoot"][1], P["rfoot"][1]) - 12 * k)
    sh_a = max(0.15, 0.6 - lift / 300)
    ctx.save(); ctx.translate(fx, FLOOR + 2); ctx.scale(80 * k * (1 + lift / 400), 11 * k)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1); g.add_color_stop_rgba(0, 0, 0, 0, sh_a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.save(); ctx.translate(fx - ls * 150 * k, FLOOR + 6); ctx.scale(190 * k, 12 * k)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1); g.add_color_stop_rgba(0, 0, 0, 0, sh_a * 0.45); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    # halo
    for extra, a in ((40, 0.045), (22, 0.07), (10, 0.11)):
        for kind, pts, w in parts:
            _stroke(ctx, pts, w + extra * k, gl, a)
        ctx.set_source_rgba(*gl, a); ctx.arc(hx, hy, R + extra * 0.5 * k, 0, 2 * math.pi); ctx.fill()
    # rim lights: strong on the lit side, soft on the other
    for ox, oy, a, grow in ((ls * 3.2, -3.0, 0.95, 5.5), (-ls * 2.2, -1.0, 0.45, 3.5)):
        for kind, pts, w in parts:
            _stroke(ctx, [(x + ox * k, y + oy * k) for x, y in pts], w + grow * k, rim, a * (0.7 if kind == "back" else 1.0))
        ctx.set_source_rgba(*rim, a); ctx.arc(hx + ox * k, hy + oy * k, R + grow * 0.5 * k, 0, 2 * math.pi); ctx.fill()
    for kind, pts, w in parts:
        _stroke(ctx, pts, w, back if kind == "back" else body)
        # glossy edge: a thin light line just inside the lit edge
        _stroke(ctx, [(x + ls * w * 0.3, y - w * 0.22) for x, y in pts], max(1.5, w * 0.08), rim, 0.35 if kind != "back" else 0.15)
    if who in ("mom", "grandma"):                         # dress
        hx0, hy0 = P["hip"]; nx, ny = P["neck"]
        wx, wy = lerp(hx0, nx, 0.35), lerp(hy0, ny, 0.35)
        ky = max(P["lknee"][1], P["rknee"][1])
        ctx.move_to(wx - 22 * k, wy); ctx.line_to(wx + 22 * k, wy)
        ctx.line_to(hx0 + 50 * k, ky + 6 * k); ctx.line_to(hx0 - 50 * k, ky + 6 * k); ctx.close_path()
        _rimfill(ctx, body, rim)
    # head: sphere shading
    g = cairo.RadialGradient(hx + ls * R * 0.45, hy - R * 0.45, R * 0.05, hx, hy, R * 1.05)
    g.add_color_stop_rgb(0, 0.2, 0.15, 0.2); g.add_color_stop_rgb(0.5, 0.06, 0.045, 0.07); g.add_color_stop_rgb(1, *body)
    ctx.set_source(g); ctx.arc(hx, hy, R, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(*rim, 0.5); ctx.set_line_width(2.2)
    ctx.arc(hx, hy, R - 3, math.pi * (1.0 if ls < 0 else 1.5) - 0.3, math.pi * (1.5 if ls < 0 else 2.0) + 0.3); ctx.stroke()
    hair = body
    ctx.set_source_rgb(*hair)
    if who == "mom":
        ctx.arc(hx - d * R * 0.85, hy - R * 0.2, R * 0.5, 0, 2 * math.pi); _rimfill(ctx, body, rim)
    elif who == "grandma":
        ctx.arc(hx - d * R * 0.5, hy - R * 0.85, R * 0.45, 0, 2 * math.pi); _rimfill(ctx, body, rim)
    elif who == "child":
        ctx.move_to(hx - d * R * 0.2, hy - R * 0.9); ctx.curve_to(hx + d * R * 0.1, hy - R * 1.6, hx + d * R * 0.6, hy - R * 1.4, hx + d * R * 0.4, hy - R * 0.85)
        ctx.close_path(); _rimfill(ctx, body, rim)
    elif who == "grandpa":
        # flat cap + beard
        ctx.set_source_rgb(*body)
        ctx.move_to(hx - R * 1.05 * d, hy - R * 0.25); ctx.curve_to(hx - R * 0.9 * d, hy - R * 1.35, hx + R * 0.9 * d, hy - R * 1.35, hx + R * 1.0 * d, hy - R * 0.45)
        ctx.line_to(hx + R * 1.55 * d, hy - R * 0.3); ctx.line_to(hx + R * 0.9 * d, hy - R * 0.15); ctx.close_path(); _rimfill(ctx, body, rim)
        # full, rounded grandpa beard (owner 2026-11-30: "legyen szakálla"): from the cheek down well below the chin,
        # pushed forward, with a moustache and a proper nose, so it reads clearly in silhouette
        X = lambda u: hx + R * u * d
        ctx.move_to(X(0.08), hy + R * 0.22)
        ctx.curve_to(X(-0.08), hy + R * 0.95, X(0.12), hy + R * 1.62, X(0.55), hy + R * 1.70)
        ctx.curve_to(X(0.98), hy + R * 1.72, X(1.30), hy + R * 1.22, X(1.22), hy + R * 0.62)
        ctx.curve_to(X(1.18), hy + R * 0.38, X(1.08), hy + R * 0.24, X(0.95), hy + R * 0.20)
        ctx.curve_to(X(0.65), hy + R * 0.34, X(0.30), hy + R * 0.34, X(0.08), hy + R * 0.22)
        ctx.close_path(); _rimfill(ctx, body, rim)
        ctx.move_to(X(0.62), hy + R * 0.22)                                   # moustache
        ctx.curve_to(X(0.85), hy + R * 0.05, X(1.25), hy + R * 0.12, X(1.34), hy + R * 0.42)
        ctx.curve_to(X(1.10), hy + R * 0.40, X(0.85), hy + R * 0.42, X(0.62), hy + R * 0.22)
        ctx.close_path(); _rimfill(ctx, body, rim)
        ctx.move_to(X(0.92), hy - R * 0.22); ctx.curve_to(X(1.30), hy - R * 0.05, X(1.38), hy + R * 0.12, X(1.10), hy + R * 0.16)
        ctx.line_to(X(0.95), hy + R * 0.10); ctx.close_path(); _rimfill(ctx, body, rim)   # nose
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_width(max(1.2, R * 0.045))
        for u0, u1, v0, v1 in ((0.45, 0.50, 0.80, 1.45), (0.78, 0.76, 0.75, 1.40)):    # soft strands
            ctx.move_to(X(u0), hy + R * v0); ctx.curve_to(X(u0 + 0.05), hy + R * (v0 + v1) / 2, X(u1 - 0.05), hy + R * (v0 + v1) / 2, X(u1), hy + R * v1)
            ctx.set_source_rgba(*rim, 0.12); ctx.stroke()
    P = dict(P); P["B"] = dict(P["B"]); P["B"]["R"] = R
    return P


def activity_props(ctx, st, P, c):
    """objects that belong to an activity: book, rod, guitar, kite, shovel, pot, easel, skates, bicycle, cake"""
    pr = st.get("prop"); d = st["dir"]; k = st["s"]; t = st.get("t", 0.0)
    if not pr:
        return
    rx, ry = P["rhand"]; lx, ly = P["lhand"]
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if pr == "read":
        mx, my = (rx + lx) / 2, (ry + ly) / 2 - 6 * k
        for sgn in (-1, 1):
            ctx.move_to(mx, my + 4 * k); ctx.line_to(mx + sgn * 46 * k, my - 6 * k); ctx.line_to(mx + sgn * 46 * k, my - 64 * k); ctx.line_to(mx, my - 56 * k); ctx.close_path()
            ctx.set_source_rgb(*mixc(c["lamp"], (1, 1, 1), 0.55)); ctx.fill_preserve(); outline(ctx, (0.1, 0.05, 0.08), 0.8, 3)
        glow(ctx, mx, my - 30 * k, 120 * k, c["lamp"], 0.35)
    elif pr == "fish":
        tip = (rx + d * 330 * k, ry - 300 * k)
        ctx.move_to(rx - d * 30 * k, ry + 30 * k); ctx.line_to(*tip); ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.set_line_width(7 * k); ctx.stroke()
        bob = 1240 - 6 + 6 * math.sin(t * 3)
        ctx.move_to(*tip); ctx.curve_to(tip[0] + d * 60 * k, tip[1] + 120 * k, tip[0] + d * 90 * k, bob - 60, tip[0] + d * 100 * k, bob)
        ctx.set_source_rgba(*c["line"], 0.75); ctx.set_line_width(2); ctx.stroke()
        ctx.set_source_rgb(1, 0.4, 0.3); ctx.arc(tip[0] + d * 100 * k, bob, 7 * k, 0, 2 * math.pi); ctx.fill()
    elif pr == "guitar":
        hx, hy = P["hip"]; bx, by = hx + d * 30 * k, hy - 40 * k
        ctx.save(); ctx.translate(bx, by); ctx.rotate(-d * 0.5)
        ctx.set_source_rgb(0.08, 0.04, 0.05)
        ctx.arc(0, 18 * k, 48 * k, 0, 2 * math.pi); ctx.fill(); ctx.arc(0, -36 * k, 36 * k, 0, 2 * math.pi); ctx.fill()
        ctx.rectangle(-7 * k, -200 * k, 14 * k, 170 * k); ctx.fill()
        ctx.arc(0, 0, 14 * k, 0, 2 * math.pi); ctx.set_source_rgba(*c["glow"], 0.7); ctx.fill()
        ctx.arc(0, 18 * k, 48 * k, 0, 2 * math.pi); outline(ctx, c["glow"], 0.6, 2.5)
        ctx.restore()
        for j in range(3):                                   # little notes floating up
            u = (t * 0.45 + j / 3) % 1
            nx, ny = bx + d * (60 + 80 * u) * k, by - (120 + 300 * u) * k
            ctx.set_source_rgba(*c["glow"], 1 - u); ctx.arc(nx, ny, 9 * k, 0, 2 * math.pi); ctx.fill()
            ctx.set_line_width(3); ctx.move_to(nx + 8 * k, ny); ctx.line_to(nx + 8 * k, ny - 34 * k); ctx.stroke()
    elif pr == "kite":
        kx, ky = rx + d * (260 + 30 * math.sin(t * 1.3)) * k, ry - 560 * k + 30 * math.sin(t * 1.9)
        ctx.move_to(rx, ry); ctx.curve_to(rx + d * 90 * k, ry - 160 * k, kx - d * 80 * k, ky + 220 * k, kx, ky + 50 * k)
        ctx.set_source_rgba(*c["line"], 0.7); ctx.set_line_width(2); ctx.stroke()
        ctx.save(); ctx.translate(kx, ky); ctx.rotate(0.15 * math.sin(t * 2))
        ctx.move_to(0, -70 * k); ctx.line_to(48 * k, 0); ctx.line_to(0, 70 * k); ctx.line_to(-48 * k, 0); ctx.close_path()
        ctx.set_source_rgb(1.0, 0.42, 0.35); ctx.fill_preserve(); outline(ctx, (1, 0.9, 0.8), 0.7, 2.5)
        ctx.move_to(0, 70 * k)
        for j in range(1, 6):
            ctx.line_to(14 * k * math.sin(t * 4 + j), 70 * k + j * 28 * k)
        ctx.set_source_rgba(1, 0.8, 0.5, 0.8); ctx.set_line_width(3); ctx.stroke(); ctx.restore()
    elif pr == "dig":
        ctx.move_to(rx, ry - 40 * k); ctx.line_to(rx + d * 40 * k, 1240 - 30 * k)
        ctx.set_source_rgb(0.06, 0.03, 0.05); ctx.set_line_width(8 * k); ctx.stroke()
        ctx.save(); ctx.translate(rx + d * 40 * k, 1240 - 20 * k)
        ctx.move_to(-18 * k, -12 * k); ctx.line_to(18 * k, -12 * k); ctx.line_to(12 * k, 22 * k); ctx.line_to(-12 * k, 22 * k); ctx.close_path()
        ctx.set_source_rgb(*mixc(c["glow"], (0.4, 0.4, 0.4), 0.5)); ctx.fill(); ctx.restore()
        for j in range(4):                                   # a row of little plants
            px = st["hip"][0] + d * (120 + j * 70) * k
            ctx.set_source_rgb(0.35, 0.75, 0.4); ctx.move_to(px, 1240); ctx.curve_to(px - 20 * k, 1210, px - 30 * k, 1196, px - 34 * k, 1190); ctx.curve_to(px - 10 * k, 1196, px, 1215, px, 1240); ctx.fill()
            ctx.move_to(px, 1240); ctx.curve_to(px + 20 * k, 1206, px + 30 * k, 1192, px + 34 * k, 1186); ctx.curve_to(px + 10 * k, 1194, px, 1214, px, 1240); ctx.fill()
    elif pr == "cook":
        px, py = st["hip"][0] + d * 150 * k, P["hip"][1] - 10 * k
        ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.rectangle(px - 120 * k, py, 240 * k, 1240 - py); ctx.fill_preserve(); outline(ctx, c["line"], 0.4, 2.5)
        ctx.rectangle(px - 70 * k, py - 70 * k, 140 * k, 70 * k); ctx.set_source_rgb(0.12, 0.06, 0.07); ctx.fill_preserve(); outline(ctx, c["glow"], 0.6, 3)
        ctx.move_to(rx, ry); ctx.line_to(px - d * 10 * k, py - 60 * k); ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.set_line_width(6 * k); ctx.stroke()
        glow(ctx, px, py + 4, 90 * k, (1, 0.5, 0.2), 0.6)
        for j in range(4):
            u = (t * 0.4 + j / 4) % 1
            ctx.set_source_rgba(1, 1, 1, 0.4 * (1 - u)); ctx.set_line_width(5 * k)
            ctx.move_to(px - 40 * k + j * 26 * k + 12 * math.sin(u * 7 + j), py - 80 * k - u * 260 * k)
            ctx.line_to(px - 40 * k + j * 26 * k + 12 * math.sin(u * 7 + j + 1), py - 110 * k - u * 260 * k); ctx.stroke()
    elif pr == "paint":
        ex = st["hip"][0] + d * 190 * k; top = 1240 - 520 * k
        ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.set_line_width(8 * k)
        ctx.move_to(ex - 70 * k, 1240); ctx.line_to(ex, top); ctx.line_to(ex + 70 * k, 1240); ctx.stroke()
        ctx.rectangle(ex - 110 * k, top + 60 * k, 220 * k, 200 * k); ctx.set_source_rgb(*mixc(c["lamp"], (1, 1, 1), 0.6)); ctx.fill()
        rr = random.Random(5)
        for j in range(6):
            ctx.set_source_rgba(*rr.choice(((1, 0.5, 0.3), (0.4, 0.7, 1), (1, 0.85, 0.3), (0.5, 0.85, 0.5))), 0.9)
            ctx.arc(ex + rr.uniform(-80, 80) * k, top + rr.uniform(90, 230) * k, rr.uniform(12, 30) * k * min(1, t / 3 + j * 0.1), 0, 2 * math.pi); ctx.fill()
        ctx.move_to(rx, ry); ctx.line_to(rx + d * 30 * k, ry - 30 * k); ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.set_line_width(5 * k); ctx.stroke()
    elif pr == "blow_candles":
        tx = st["hip"][0] + d * 170 * k; ty = 1240 - 300 * k
        ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.rectangle(tx - 150 * k, ty, 300 * k, 14 * k); ctx.fill()
        ctx.rectangle(tx - 130 * k, ty + 14 * k, 12 * k, 1240 - ty); ctx.fill(); ctx.rectangle(tx + 118 * k, ty + 14 * k, 12 * k, 1240 - ty); ctx.fill()
        ctx.rectangle(tx - 70 * k, ty - 80 * k, 140 * k, 80 * k); ctx.set_source_rgb(1.0, 0.85, 0.85); ctx.fill_preserve(); outline(ctx, (0.6, 0.3, 0.4), 0.8, 3)
        ctx.rectangle(tx - 70 * k, ty - 52 * k, 140 * k, 12 * k); ctx.set_source_rgb(1, 0.5, 0.55); ctx.fill()
        per = 2.6; u = ((t + st.get("seed", 0)) % per) / per; out = 0.45 < u < 0.9
        for j in range(4):
            cxj = tx - 45 * k + j * 30 * k
            ctx.set_source_rgb(0.9, 0.9, 1); ctx.rectangle(cxj - 3 * k, ty - 112 * k, 6 * k, 32 * k); ctx.fill()
            if not out:
                glow(ctx, cxj, ty - 124 * k, 40 * k, (1, 0.75, 0.3), 0.7); ctx.set_source_rgb(1, 0.9, 0.5); ctx.arc(cxj, ty - 122 * k, 6 * k, 0, 2 * math.pi); ctx.fill()
            else:
                ctx.set_source_rgba(1, 1, 1, 0.4 * (0.9 - u) * 2); ctx.set_line_width(3); ctx.move_to(cxj, ty - 116 * k); ctx.curve_to(cxj - 10, ty - 150 * k, cxj + 10, ty - 170 * k, cxj, ty - 200 * k); ctx.stroke()
    elif pr == "skate":
        for f in ("lfoot", "rfoot"):
            fx, fy = P[f]
            ctx.set_source_rgb(0.75, 0.85, 1.0); ctx.set_line_width(4)
            ctx.move_to(fx - 28 * k, fy + 12 * k); ctx.line_to(fx + 30 * k, fy + 12 * k); ctx.stroke()
    elif pr == "bike":
        hx, hy = P["hip"]; r = 72 * k; wy = 1240 - r
        w1, w2 = hx - d * 100 * k, hx + d * 120 * k
        ctx.set_source_rgba(0.05, 0.03, 0.06, 1); ctx.set_line_width(7 * k)
        for wx in (w1, w2):
            ctx.arc(wx, wy, r, 0, 2 * math.pi); ctx.stroke()
            for j in range(4):
                a = st.get("ph", 0) / r + j * math.pi / 4
                ctx.move_to(wx - math.cos(a) * r, wy - math.sin(a) * r); ctx.line_to(wx + math.cos(a) * r, wy + math.sin(a) * r)
            ctx.set_line_width(2); ctx.stroke(); ctx.set_line_width(7 * k)
            ctx.arc(wx, wy, r + 3, 0, 2 * math.pi); outline(ctx, c["line"], 0.45, 2)
        ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.set_line_width(8 * k)
        ctx.move_to(w1, wy); ctx.line_to(hx, hy + 20 * k); ctx.line_to(hx + d * 90 * k, hy - 30 * k); ctx.line_to(w2, wy)
        ctx.move_to(hx, hy + 20 * k); ctx.line_to(hx + d * 10 * k, wy); ctx.line_to(w2, wy); ctx.stroke()
        ctx.move_to(hx + d * 90 * k, hy - 30 * k); ctx.line_to(hx + d * 100 * k, hy - 70 * k); ctx.stroke()
    ctx.restore()


def props_in_hand(ctx, st, P, c):
    activity_props(ctx, st, P, c)
    if st.get("phone"):
        x, y = P["rhand"]; rr = 170 * st["s"]
        glow(ctx, x, y - 10, rr, (0.55, 0.78, 1.0), 0.75)
        ctx.set_source_rgb(0.85, 0.95, 1); ctx.rectangle(x - 9, y - 25, 18, 30); ctx.fill()
    if st.get("ball_hand"):
        x, y = P["rhand"]; r = 22 * st["s"]
        ctx.set_source_rgb(1, 1, 1); ctx.arc(x + st["dir"] * 14 * st["s"], y - 10 * st["s"], r, 0, 2 * math.pi); ctx.fill()


def hourglass(ctx, x, base_y, s=1.0, fill_k=0.5):
    """small glowing golden hourglass (the TimeGlass sign) standing on base_y"""
    ctx.save(); ctx.translate(x, base_y - 66 * s); ctx.scale(s, s)
    glow(ctx, 0, 0, 120, (1.0, 0.78, 0.42), 0.35)
    gold = (1.0, 0.80, 0.45)
    ctx.set_source_rgb(*gold); ctx.rectangle(-34, -66, 68, 10); ctx.fill(); ctx.rectangle(-34, 56, 68, 10); ctx.fill()
    ctx.set_line_width(4)
    for sx in (-1, 1):
        ctx.move_to(sx * 26, -56); ctx.curve_to(sx * 26, -16, sx * 4, -8, sx * 4, 0)
        ctx.curve_to(sx * 4, 8, sx * 26, 16, sx * 26, 56); ctx.stroke()
    ctx.set_source_rgba(1, 0.86, 0.55, 0.95)
    ctx.move_to(-22 * (1 - fill_k) - 4, -40 + 30 * fill_k); ctx.line_to(22 * (1 - fill_k) + 4, -40 + 30 * fill_k); ctx.line_to(0, -4); ctx.close_path(); ctx.fill()
    ctx.move_to(-22, 54); ctx.line_to(22, 54); ctx.line_to(0, 54 - 40 * (1 - fill_k)); ctx.close_path(); ctx.fill()
    ctx.set_line_width(2); ctx.move_to(0, -2); ctx.line_to(0, 50); ctx.stroke()
    ctx.restore()


def furniture(ctx, st, c, t):
    """dark furniture with a light edge (stage look)"""
    hx, hy = st["hip"]; d = st["dir"]
    FLOOR = 1240
    col = (0.05, 0.03, 0.06); edge = c["line"]
    if st["furniture"] == "rocking":
        # rocking chair: curved rockers, slanted ladder back, armrest; tilts with the rock
        ang = math.radians(2.4 * st.get("rock", 0.0))
        ctx.save(); ctx.translate(hx, FLOOR); ctx.rotate(ang * d); ctx.translate(-hx, -FLOOR)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        seat = hy + 14
        bk = hx - d * 70
        def st_(pts, w, a=1.0):
            ctx.new_path(); ctx.move_to(*pts[0])
            for q in pts[1:]: ctx.line_to(*q)
            ctx.set_source_rgba(*edge, 0.45 * a); ctx.set_line_width(w + 5); ctx.stroke_preserve()
            ctx.set_source_rgb(*col); ctx.set_line_width(w); ctx.stroke()
        # rockers
        ctx.new_path(); ctx.move_to(hx - d * 190, FLOOR - 34); ctx.curve_to(hx - d * 90, FLOOR + 6, hx + d * 90, FLOOR + 6, hx + d * 190, FLOOR - 28)
        ctx.set_source_rgba(*edge, 0.5); ctx.set_line_width(19); ctx.stroke_preserve(); ctx.set_source_rgb(*col); ctx.set_line_width(14); ctx.stroke()
        st_([(bk, seat), (bk + d * 4, FLOOR - 10)], 11)
        st_([(hx + d * 100, seat), (hx + d * 104, FLOOR - 10)], 11)
        st_([(bk - d * 8, seat), (hx + d * 118, seat)], 20)                           # seat
        st_([(bk, seat), (bk - d * 52, seat - 420)], 15)                             # back post
        for u in (0.35, 0.58, 0.81):                                                  # ladder slats
            x0 = bk - d * 52 * u; y0 = seat - 420 * u
            st_([(x0 - d * 2, y0), (x0 + d * 30, y0 + 3)], 9, 0.8)
        st_([(bk - d * 30, seat - 150), (hx + d * 96, seat - 140), (hx + d * 100, seat)], 11)   # armrest
        ctx.restore()
        if st.get("who") == "grandpa":
            # his walking cane leaning against the front of the chair (like the profile picture)
            cx0, cx1 = hx + d * 150, hx + d * 118
            st_([(cx0, FLOOR - 4), (cx1, seat - 150)], 9)
            ctx.new_path(); ctx.move_to(cx1, seat - 150)
            ctx.curve_to(cx1 - d * 2, seat - 190, cx1 - d * 44, seat - 194, cx1 - d * 46, seat - 160)
            ctx.set_source_rgba(*edge, 0.45); ctx.set_line_width(15); ctx.stroke_preserve()
            ctx.set_source_rgb(*col); ctx.set_line_width(10); ctx.stroke()
    elif st["furniture"] == "armchair":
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


# ------------------------------------------------------------------ camera: many shots, fast cuts
SHOTS = ["wide", "close", "medium_push", "dutch", "whip", "crane", "track", "close_low"]


class Cam:
    def __init__(self, dx=0.0, zoom=1.0, dy=0.0, rot=0.0):
        self.dx, self.zoom, self.dy, self.rot = dx, zoom, dy, rot

    def layer(self, ctx, z):
        ctx.save()
        k = 1 + (self.zoom - 1) * (0.25 + 0.75 * z)
        ctx.translate(W / 2 + self.dx * (0.1 + 0.9 * z), GY + self.dy * z)
        if self.rot: ctx.rotate(self.rot * (0.4 + 0.6 * z))
        ctx.scale(k, k)
        ctx.translate(-W / 2, -GY)


def shot_list(scene, dur, idx):
    """auto camera: scenes of 2.2 s or more get two shots with a hard cut in the middle"""
    cam = scene.get("cam", "auto")
    if cam not in ("auto",) and cam not in SHOTS:
        legacy = {"zoom_in": "medium_push", "zoom_out": "wide", "pan_left": "track", "pan_right": "track", "still": "wide"}
        return [legacy.get(cam, "wide")]
    if cam in SHOTS:
        return [cam]
    a = SHOTS[(idx * 3) % len(SHOTS)]
    b = SHOTS[(idx * 3 + 5) % len(SHOTS)]
    if b == a: b = "close"
    return [a, b] if dur >= 2.2 else [a]


def camera(scene, t, dur, idx, focus_x=540.0, focus_y=None):
    shots = shot_list(scene, dur, idx)
    n = len(shots); sd = dur / n
    si = min(n - 1, int(t / sd)); st = t - si * sd
    shot = shots[si]
    p = st / max(sd, 0.1)
    e = p * p * (3 - 2 * p)
    fy = GY - 400 if focus_y is None else focus_y           # upper chest of a standing figure
    def frame(k, fx_k=1.0):
        # zoom k around (focus_x, fy): keeps the subject in the frame
        dx = -(focus_x - W / 2) * (k - 1) * fx_k
        dy = (GY - fy) * (k - 1) / 0.82
        return dx, dy
    rot = 0.0
    if shot == "wide":
        k = 0.94 + 0.05 * e; dx, dy = frame(k, 0.5)
    elif shot == "close":
        k = 1.36 + 0.06 * e; dx, dy = frame(k)
    elif shot == "close_low":
        k = 1.28 + 0.05 * e; dx, dy = frame(k); dy -= 90
    elif shot == "medium_push":
        k = 1.12 + 0.2 * e; dx, dy = frame(k)
    elif shot == "dutch":
        k = 1.22 + 0.06 * e; dx, dy = frame(k); rot = math.radians(4.5 if idx % 2 else -4.5)
    elif shot == "whip":
        k = 1.18; dx, dy = frame(k)
        w = 1 - min(1.0, st / 0.28); w = w * w
        dx += (900 if idx % 2 else -900) * w
    elif shot == "crane":
        k = 1.08 + 0.1 * e; dx, dy = frame(k); dy += 260 * (1 - e)
    else:                                                   # track: glide sideways with the action
        k = 1.25; dx, dy = frame(k); dx += (120 - 240 * e) * (1 if idx % 2 else -1)
    k += 0.07 * max(0.0, 1 - st / 0.3) ** 2                  # punch-in on every cut
    dy += 3 * math.sin(t * 2.3 + idx); dx += 5 * math.sin(t * 1.7 + idx)   # hand-held breath
    return Cam(dx, k, dy, rot), si


# ------------------------------------------------------------------ more places (owner: many locations)
NEW_SETS = ["campfire_night", "lake_day", "mountain_day", "playground_day", "cafe_evening", "street_night"]


def flame(ctx, x, y, s, t, k):
    for j, (col, sc) in enumerate((((1.0, 0.45, 0.15), 1.0), ((1.0, 0.72, 0.25), 0.68), ((1.0, 0.95, 0.7), 0.36))):
        h = 150 * s * sc * (1 + 0.12 * math.sin(t * 11 + k + j))
        w = 46 * s * sc
        sw = 10 * s * math.sin(t * 7 + k * 2 + j)
        ctx.move_to(x - w, y); ctx.curve_to(x - w, y - h * 0.5, x + sw, y - h * 0.7, x + sw * 1.5, y - h)
        ctx.curve_to(x + w * 0.4, y - h * 0.6, x + w, y - h * 0.4, x + w, y); ctx.close_path()
        ctx.set_source_rgba(*col, 0.92); ctx.fill()


def extra_outdoor(ctx, name, t, rng, c):
    if name == "campfire_night":
        for i in range(9):
            px = i * 140 - 40 + rng.uniform(-30, 30); h = rng.uniform(300, 520)
            ctx.move_to(px, GY - 40); ctx.line_to(px + 60, GY - 40 - h); ctx.line_to(px + 120, GY - 40); ctx.close_path()
            ctx.set_source_rgb(0.03, 0.02, 0.05); ctx.fill()
        fx = 540
        glow(ctx, fx, GY - 60, 900, (1.0, 0.55, 0.25), 0.35 + 0.05 * math.sin(t * 9))
        ctx.set_source_rgb(0.12, 0.06, 0.04)
        for a in (-0.25, 0.25):
            ctx.save(); ctx.translate(fx, GY - 12); ctx.rotate(a); ctx.rectangle(-90, -10, 180, 20); ctx.restore(); ctx.fill()
        for k in range(3): flame(ctx, fx - 30 + k * 30, GY - 16, 0.9 + 0.2 * (k == 1), t, k)
        for k in range(16):
            u = (t * 0.6 + k / 16) % 1
            ctx.set_source_rgba(1, 0.7, 0.3, 1 - u); ctx.arc(fx + 60 * math.sin(k * 3 + u * 5), GY - 120 - u * 700, 3, 0, 2 * math.pi); ctx.fill()
    elif name == "lake_day":
        ctx.set_source_rgb(*mixc(c["hor"], c["top"], 0.55)); ctx.rectangle(-200, GY - 150, W + 400, 150); ctx.fill()
        for k in range(30):
            y = GY - 146 + k * 5
            ctx.set_source_rgba(*c["sun"], 0.55 * (1 - k / 30)); ctx.rectangle(470 - k * 5 + 10 * math.sin(t * 2.2 + k), y, 140 + k * 10, 2.2); ctx.fill()
        ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.rectangle(760, GY - 60, 400, 18); ctx.fill()
        for px in range(780, 1100, 70): ctx.rectangle(px, GY - 60, 10, 60); ctx.fill()
        bx = 260 + 20 * math.sin(t * 0.6); by = GY - 110 + 4 * math.sin(t * 1.8)
        ctx.move_to(bx - 70, by); ctx.line_to(bx + 70, by); ctx.line_to(bx + 50, by + 22); ctx.line_to(bx - 50, by + 22); ctx.close_path(); ctx.fill()
        for k in range(14):
            rx = 40 + k * 11; ctx.set_line_width(3); ctx.move_to(rx, GY); ctx.line_to(rx + 6 * math.sin(t + k), GY - 70 - (k % 4) * 18); ctx.stroke()
    elif name == "mountain_day":
        for j, (base, amp, col) in enumerate(((GY - 260, 520, mixc(c["mid"], c["top"], 0.5)), (GY - 120, 380, mixc(c["top"], (0, 0, 0), 0.35)))):
            pk = [(-100, base), (180 + j * 90, base - amp), (420, base - amp * 0.55), (700 - j * 60, base - amp * 0.95), (1000, base - amp * 0.4), (1200, base)]
            ctx.move_to(-100, GY + 10)
            for p in pk: ctx.line_to(*p)
            ctx.line_to(1200, GY + 10); ctx.close_path(); ctx.set_source_rgb(*col); ctx.fill()
            ctx.move_to(*pk[0])
            for p in pk[1:]: ctx.line_to(*p)
            outline(ctx, c["line"], 0.45 - j * 0.15, 2.5)
        ctx.set_source_rgb(0.9, 0.3, 0.3); ctx.move_to(700, GY - 120 - 380 * 0.95); ctx.line_to(740, GY - 120 - 380 * 0.95 - 20 + 4 * math.sin(t * 6)); ctx.line_to(700, GY - 120 - 380 * 0.95 - 36); ctx.close_path(); ctx.fill()
    elif name == "playground_day":
        tree(ctx, 120, c, t, 1.0)
        sx = 760
        ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.set_line_width(12)
        ctx.move_to(sx - 170, GY); ctx.line_to(sx - 120, GY - 430); ctx.line_to(sx + 120, GY - 430); ctx.line_to(sx + 170, GY); ctx.stroke()
        ctx.move_to(sx - 120, GY - 430); ctx.line_to(sx + 120, GY - 430); outline(ctx, c["line"], 0.4, 3)
        for k, ph in ((-1, 0.0), (1, 1.4)):
            a = 0.5 * math.sin(t * 2.4 + ph)
            ax, ay = sx + k * 60, GY - 430
            ex, ey = ax + math.sin(a) * 320, ay + math.cos(a) * 320
            ctx.set_source_rgba(*c["line"], 0.6); ctx.set_line_width(3); ctx.move_to(ax - 22, ay); ctx.line_to(ex - 22, ey); ctx.move_to(ax + 22, ay); ctx.line_to(ex + 22, ey); ctx.stroke()
            ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.rectangle(ex - 34, ey, 68, 12); ctx.fill()
        ctx.move_to(300, GY - 300); ctx.line_to(520, GY); ctx.set_line_width(16); ctx.set_source_rgb(0.05, 0.03, 0.06); ctx.stroke()
        ctx.move_to(300, GY - 300); ctx.line_to(520, GY); outline(ctx, c["line"], 0.35, 2.5)
    elif name == "street_night":
        for k in range(4): lamp_post(ctx, 80 + k * 300, c, t, 0.9)
        cx = (t * 520) % (W + 900) - 450
        ctx.set_source_rgb(0.04, 0.03, 0.05)
        ctx.move_to(cx - 170, GY - 20); ctx.line_to(cx - 160, GY - 80); ctx.line_to(cx - 70, GY - 135); ctx.line_to(cx + 80, GY - 135)
        ctx.line_to(cx + 150, GY - 80); ctx.line_to(cx + 175, GY - 20); ctx.close_path(); ctx.fill()
        ctx.move_to(cx - 170, GY - 20); ctx.line_to(cx - 160, GY - 80); ctx.line_to(cx - 70, GY - 135); ctx.line_to(cx + 80, GY - 135); ctx.line_to(cx + 150, GY - 80); ctx.line_to(cx + 175, GY - 20)
        outline(ctx, c["line"], 0.5, 2.5)
        for wx in (cx - 115, cx + 115):
            ctx.set_source_rgb(0.03, 0.02, 0.04); ctx.arc(wx, GY - 18, 30, 0, 2 * math.pi); ctx.fill()
        cone(ctx, cx + 210, GY - 70, 30, 260, GY - 60, (1, 0.95, 0.8), 0.0)
        ctx.move_to(cx + 175, GY - 70); ctx.line_to(cx + 620, GY - 150); ctx.line_to(cx + 620, GY + 10); ctx.close_path()
        g = cairo.LinearGradient(cx + 175, 0, cx + 620, 0); g.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.45); g.add_color_stop_rgba(1, 1, 0.95, 0.8, 0)
        ctx.set_source(g); ctx.fill()
        ctx.set_source_rgba(1, 0.4, 0.3, 0.9); ctx.arc(cx - 168, GY - 60, 7, 0, 2 * math.pi); ctx.fill()


def cafe(ctx, t, rng, c):
    g = cairo.LinearGradient(0, 0, 0, GY)
    g.add_color_stop_rgb(0, *mixc(c["top"], (0, 0, 0), 0.1)); g.add_color_stop_rgb(1, *c["mid"])
    ctx.set_source(g); ctx.paint()
    ctx.set_source_rgb(*c["hor"]); ctx.rectangle(60, 420, 960, 560); ctx.fill()
    for i in range(14):
        glow(ctx, 90 + i * 70, 900 - (i % 3) * 30, 50, c["lamp"], 0.5)
    ctx.set_source_rgb(*mixc(c["mid"], (0, 0, 0), 0.5)); ctx.set_line_width(14); ctx.rectangle(60, 420, 960, 560); ctx.stroke()
    for lx in (270, 810):
        ctx.set_source_rgb(0.03, 0.02, 0.04); ctx.set_line_width(3); ctx.move_to(lx, 0); ctx.line_to(lx, GY - 760); ctx.stroke()
        ctx.move_to(lx - 60, GY - 700); ctx.line_to(lx + 60, GY - 700); ctx.line_to(lx + 30, GY - 760); ctx.line_to(lx - 30, GY - 760); ctx.close_path(); ctx.fill()
        cone(ctx, lx, GY - 700, 110, 520, GY, c["lamp"], 0.14, 0.97 + 0.03 * math.sin(t * 8 + lx))
        glow(ctx, lx, GY - 700, 200, c["lamp"], 0.6)
        ctx.set_source_rgb(0.04, 0.03, 0.05); ctx.rectangle(lx - 110, GY - 250, 220, 14); ctx.fill(); ctx.rectangle(lx - 7, GY - 236, 14, 236); ctx.fill()
        ctx.rectangle(lx - 110, GY - 250, 220, 14); outline(ctx, c["line"], 0.4, 2)
        ctx.set_source_rgb(1, 0.97, 0.92); ctx.rectangle(lx - 20, GY - 286, 34, 36); ctx.fill()
        for k in range(3):
            u = (t * 0.5 + k / 3) % 1
            ctx.set_source_rgba(1, 1, 1, 0.35 * (1 - u)); ctx.set_line_width(3)
            ctx.move_to(lx - 4 + 8 * math.sin(u * 8 + k), GY - 292 - u * 90); ctx.line_to(lx - 4 + 8 * math.sin(u * 8 + k + 1), GY - 300 - u * 90); ctx.stroke()


def supported(name):
    import places as PL
    return name in PL.SETS or name in INTERIOR or name in NEW_SETS or name in ("park_day", "park_sunset", "garden_day", "beach_day", "beach_sunset", "city_dusk", "city_rain")


# ------------------------------------------------------------------ decor (owner 2026-11-29 20:18: much richer, warmer)
INK = (0.045, 0.03, 0.05)


def quad(ctx, cx, cy, x, y):
    x0, y0 = ctx.get_current_point()
    ctx.curve_to(x0 + 2 / 3 * (cx - x0), y0 + 2 / 3 * (cy - y0), x + 2 / 3 * (cx - x), y + 2 / 3 * (cy - y), x, y)


def sil(ctx, c, a=0.45, w=2.2, col=INK):
    ctx.set_source_rgb(*col); ctx.fill_preserve(); outline(ctx, c["line"], a, w)


def string_lights(ctx, x0, y0, x1, y1, sag, c, t, n=14):
    ctx.move_to(x0, y0)
    pts = []
    for k in range(n + 1):
        u = k / n
        x = lerp(x0, x1, u); y = lerp(y0, y1, u) + sag * 4 * u * (1 - u)
        pts.append((x, y)); ctx.line_to(x, y)
    ctx.set_source_rgba(0.05, 0.03, 0.05, 1); ctx.set_line_width(2); ctx.stroke()
    cols = [(1.0, 0.78, 0.4), (1.0, 0.55, 0.45), (1.0, 0.9, 0.6), (0.95, 0.6, 0.75)]
    for k, (x, y) in enumerate(pts[1:-1]):
        col = cols[k % 4]; a = 0.75 + 0.25 * math.sin(t * 2.2 + k * 1.7)
        glow(ctx, x, y + 8, 30, col, 0.45 * a)
        ctx.set_source_rgba(*col, a); ctx.arc(x, y + 8, 5.5, 0, 2 * math.pi); ctx.fill()


def bench(ctx, x, c):
    ctx.rectangle(x - 110, GY - 92, 220, 14); ctx.rectangle(x - 110, GY - 150, 220, 12)
    ctx.rectangle(x - 96, GY - 150, 10, 150); ctx.rectangle(x + 86, GY - 150, 10, 150); sil(ctx, c, 0.35)


def fence(ctx, x0, x1, c, h=150):
    x = x0
    while x < x1:
        ctx.move_to(x, GY); ctx.line_to(x, GY - h); ctx.line_to(x + 12, GY - h - 16); ctx.line_to(x + 24, GY - h); ctx.line_to(x + 24, GY); ctx.close_path()
        x += 44
    ctx.rectangle(x0 - 6, GY - h * 0.75, x1 - x0 + 12, 10); ctx.rectangle(x0 - 6, GY - h * 0.3, x1 - x0 + 12, 10)
    sil(ctx, c, 0.3, 1.6)


def flower_pot(ctx, x, c, t, s=1.0, k=0):
    ctx.move_to(x - 30 * s, GY - 60 * s); ctx.line_to(x + 30 * s, GY - 60 * s); ctx.line_to(x + 22 * s, GY); ctx.line_to(x - 22 * s, GY); ctx.close_path()
    sil(ctx, c, 0.4)
    cols = [(1.0, 0.45, 0.5), (1.0, 0.78, 0.35), (0.95, 0.55, 0.85), (1.0, 0.62, 0.3)]
    for j in range(5):
        a = -0.9 + j * 0.45; sw = 0.06 * math.sin(t * 1.6 + j + k)
        ex, ey = x + math.sin(a + sw) * 70 * s, GY - 60 * s - math.cos(a + sw) * 80 * s
        ctx.move_to(x, GY - 60 * s); ctx.curve_to(x, GY - 90 * s, ex, ey + 30 * s, ex, ey)
        ctx.set_source_rgb(*INK); ctx.set_line_width(4 * s); ctx.stroke()
        col = cols[(j + k) % 4]
        glow(ctx, ex, ey, 26 * s, col, 0.35)
        for q in range(5):
            qa = q * 2 * math.pi / 5 + t * 0.2
            ctx.set_source_rgb(*col); ctx.arc(ex + math.cos(qa) * 8 * s, ey + math.sin(qa) * 8 * s, 6 * s, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(1, 0.95, 0.7); ctx.arc(ex, ey, 4.5 * s, 0, 2 * math.pi); ctx.fill()


def bush(ctx, x, c, t, s=1.0):
    for k, (dx, dy, r) in enumerate(((-60, -50, 60), (0, -80, 75), (60, -50, 60), (-25, -40, 50), (30, -35, 50))):
        ctx.arc(x + dx * s, GY + dy * s, r * s, 0, 2 * math.pi)
    sil(ctx, c, 0.28)
    rng = random.Random(int(x))
    for k in range(7):
        bx = x + rng.uniform(-90, 90) * s; by = GY - rng.uniform(30, 140) * s
        ctx.set_source_rgba(1.0, 0.6, 0.6, 0.85); ctx.arc(bx, by, 5 * s, 0, 2 * math.pi); ctx.fill()


def mailbox(ctx, x, c):
    ctx.rectangle(x - 6, GY - 170, 12, 170); ctx.move_to(x - 40, GY - 170); ctx.line_to(x + 40, GY - 170); ctx.line_to(x + 40, GY - 220)
    ctx.curve_to(x + 40, GY - 245, x - 40, GY - 245, x - 40, GY - 220); ctx.close_path(); sil(ctx, c, 0.4)
    ctx.set_source_rgb(1.0, 0.4, 0.35); ctx.rectangle(x + 34, GY - 240, 6, 34); ctx.fill(); ctx.rectangle(x + 34, GY - 240, 20, 10); ctx.fill()


def bicycle(ctx, x, c):
    ctx.set_line_width(6)
    for wx in (x - 70, x + 70):
        ctx.new_sub_path(); ctx.arc(wx, GY - 52, 50, 0, 2 * math.pi)
    ctx.move_to(x - 70, GY - 52); ctx.line_to(x - 10, GY - 52); ctx.line_to(x + 30, GY - 130); ctx.line_to(x - 30, GY - 130); ctx.line_to(x - 10, GY - 52)
    ctx.move_to(x + 30, GY - 130); ctx.line_to(x + 70, GY - 52); ctx.move_to(x + 30, GY - 130); ctx.line_to(x + 40, GY - 160); ctx.line_to(x + 62, GY - 160)
    ctx.move_to(x - 30, GY - 130); ctx.line_to(x - 36, GY - 150)
    ctx.set_source_rgb(*INK); ctx.stroke_preserve(); outline(ctx, c["line"], 0.5, 1.8)
    ctx.set_source_rgba(*c["lamp"], 0.9); ctx.arc(x + 66, GY - 152, 5, 0, 2 * math.pi); ctx.fill()


def cat(ctx, x, y, c, t, d=1):
    ctx.save(); ctx.translate(x, y); ctx.scale(d, 1)
    ctx.move_to(-30, 0); ctx.curve_to(-40, -40, -10, -60, 10, -50); ctx.curve_to(30, -45, 34, -20, 30, 0); ctx.close_path()
    ctx.new_sub_path(); ctx.arc(22, -62, 17, 0, 2 * math.pi)
    ctx.move_to(10, -72); ctx.line_to(13, -92); ctx.line_to(22, -76); ctx.move_to(26, -76); ctx.line_to(34, -92); ctx.line_to(37, -70)
    sil(ctx, c, 0.55, 2)
    sw = math.sin(t * 2.1) * 18
    ctx.move_to(-28, -6); ctx.curve_to(-60, -6, -70 + sw, -30, -56 + sw, -56)
    ctx.set_source_rgb(*INK); ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    blink = 1 if (t % 3.1) > 0.15 else 0.15
    ctx.set_source_rgba(1.0, 0.85, 0.35, 0.95)
    ctx.save(); ctx.translate(18, -64); ctx.scale(1, blink); ctx.arc(0, 0, 3, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    ctx.save(); ctx.translate(29, -64); ctx.scale(1, blink); ctx.arc(0, 0, 3, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    ctx.restore()


def birds(ctx, t, c, n=5, y0=380):
    for k in range(n):
        x = (k * 230 + t * (60 + k * 9)) % (W + 300) - 150
        y = y0 + 40 * math.sin(k * 2.3) + 10 * math.sin(t * 1.3 + k)
        f = math.sin(t * 9 + k * 1.3) * 10
        ctx.move_to(x - 18, y - f); quad(ctx, x - 8, y - 6, x, y); quad(ctx, x + 8, y - 6, x + 18, y - f)
        ctx.set_source_rgba(*INK, 0.9); ctx.set_line_width(3.5); ctx.stroke()


def kite(ctx, x, y, t, c):
    x += 30 * math.sin(t * 0.8); y += 20 * math.sin(t * 1.1)
    ctx.move_to(x, y - 60); ctx.line_to(x + 40, y); ctx.line_to(x, y + 60); ctx.line_to(x - 40, y); ctx.close_path()
    ctx.set_source_rgb(1.0, 0.45, 0.4); ctx.fill_preserve(); outline(ctx, (1, 0.9, 0.8), 0.6, 2)
    ctx.move_to(x, y + 60)
    for k in range(6): ctx.line_to(x - 20 + 18 * math.sin(t * 3 + k), y + 60 + k * 40)
    ctx.set_source_rgba(1, 0.9, 0.8, 0.6); ctx.set_line_width(2); ctx.stroke()


def picnic(ctx, x, c, t):
    ctx.save(); ctx.translate(x, GY + 4); ctx.scale(1, 0.22)
    ctx.rectangle(-150, -150, 300, 300); ctx.set_source_rgb(0.85, 0.35, 0.35); ctx.fill()
    ctx.set_source_rgba(1, 0.92, 0.85, 0.7)
    for k in range(-150, 150, 50): ctx.rectangle(k, -150, 22, 300); ctx.rectangle(-150, k, 300, 22)
    ctx.fill(); ctx.restore()
    ctx.move_to(x - 50, GY - 10); ctx.line_to(x + 50, GY - 10); ctx.line_to(x + 40, GY - 70); ctx.line_to(x - 40, GY - 70); ctx.close_path(); sil(ctx, c, 0.45)
    ctx.arc(x, GY - 70, 36, math.pi, 2 * math.pi); outline(ctx, c["line"], 0.5, 5)


def lanterns(ctx, x0, x1, y, c, t):
    string_lights(ctx, x0, y, x1, y + 10, 90, c, t, 9)


def bookshelf(ctx, x, c, t):
    ctx.rectangle(x - 110, GY - 620, 220, 620); sil(ctx, c, 0.35)
    rng = random.Random(7)
    cols = [(0.72, 0.32, 0.3), (0.85, 0.6, 0.3), (0.45, 0.35, 0.55), (0.8, 0.5, 0.45), (0.55, 0.42, 0.3)]
    for row in range(4):
        y = GY - 590 + row * 150
        ctx.set_source_rgb(0.12, 0.08, 0.1); ctx.rectangle(x - 100, y + 120, 200, 8); ctx.fill()
        bx = x - 96
        while bx < x + 90:
            bw = rng.uniform(14, 26); bh = rng.uniform(70, 115)
            ctx.set_source_rgb(*mixc(cols[rng.randrange(5)], (0, 0, 0), 0.35)); ctx.rectangle(bx, y + 120 - bh, bw, bh); ctx.fill()
            bx += bw + 2
    glow(ctx, x - 30, GY - 360, 160, c["lamp"], 0.15)


def candle(ctx, x, y, c, t, k=0):
    ctx.rectangle(x - 9, y - 40, 18, 40); ctx.set_source_rgb(0.95, 0.9, 0.82); ctx.fill()
    fl = 1 + 0.15 * math.sin(t * 17 + k * 3)
    glow(ctx, x, y - 52, 60 * fl, (1.0, 0.7, 0.35), 0.55)
    ctx.move_to(x, y - 44); ctx.curve_to(x - 7, y - 52, x - 2, y - 62 * fl, x, y - 68 * fl); ctx.curve_to(x + 2, y - 62 * fl, x + 7, y - 52, x, y - 44)
    ctx.set_source_rgb(1, 0.85, 0.45); ctx.fill()


def plant(ctx, x, c, t, s=1.0):
    ctx.move_to(x - 34 * s, GY - 80 * s); ctx.line_to(x + 34 * s, GY - 80 * s); ctx.line_to(x + 26 * s, GY); ctx.line_to(x - 26 * s, GY); ctx.close_path()
    sil(ctx, c, 0.4)
    for j in range(7):
        a = -1.2 + j * 0.4 + 0.05 * math.sin(t * 1.2 + j)
        L = (150 + 40 * math.sin(j * 2)) * s
        ex, ey = x + math.sin(a) * L, GY - 80 * s - math.cos(a) * L
        ctx.move_to(x, GY - 80 * s); quad(ctx, x + math.sin(a) * L * 0.3, GY - 80 * s - L * 0.6, ex, ey)
        quad(ctx, ex - 30 * s * math.cos(a), ey + 40 * s, x, GY - 80 * s)
        sil(ctx, c, 0.3, 1.5)


def sofa(ctx, x, c):
    ctx.move_to(x - 200, GY - 40); ctx.line_to(x - 200, GY - 230); ctx.curve_to(x - 200, GY - 260, x + 200, GY - 260, x + 200, GY - 230)
    ctx.line_to(x + 200, GY - 40); ctx.close_path(); sil(ctx, c, 0.35)
    ctx.rectangle(x - 230, GY - 160, 50, 160); ctx.rectangle(x + 180, GY - 160, 50, 160); sil(ctx, c, 0.4)
    for k, col in enumerate(((0.85, 0.45, 0.4), (0.9, 0.7, 0.4))):
        ctx.save(); ctx.translate(x - 110 + k * 200, GY - 175); ctx.rotate(0.15 * (1 - 2 * k)); rr = 46
        ctx.rectangle(-rr, -rr * 0.8, rr * 2, rr * 1.6); ctx.set_source_rgb(*mixc(col, (0, 0, 0), 0.45)); ctx.fill(); ctx.restore()


def side_table(ctx, x, c, t):
    ctx.rectangle(x - 60, GY - 190, 120, 12); ctx.rectangle(x - 6, GY - 178, 12, 178); ctx.rectangle(x - 40, GY - 8, 80, 8); sil(ctx, c, 0.4)
    ctx.rectangle(x - 14, GY - 230, 28, 40); ctx.set_source_rgb(0.95, 0.9, 0.85); ctx.fill()
    for k in range(3):
        u = (t * 0.45 + k / 3) % 1
        ctx.set_source_rgba(1, 1, 1, 0.3 * (1 - u)); ctx.set_line_width(3)
        ctx.move_to(x + 6 * math.sin(u * 9 + k), GY - 236 - u * 80); ctx.line_to(x + 6 * math.sin(u * 9 + k + 1), GY - 244 - u * 80); ctx.stroke()


def wall_clock(ctx, x, y, c, t):
    ctx.arc(x, y, 46, 0, 2 * math.pi); sil(ctx, c, 0.5, 3)
    ctx.set_source_rgba(*c["line"], 0.8); ctx.set_line_width(4)
    for a, L in ((t * 0.5, 30), (t * 0.05, 20)):
        ctx.move_to(x, y); ctx.line_to(x + math.sin(a) * L, y - math.cos(a) * L); ctx.stroke()


def decor(ctx, name, t, rng, c):
    """lots of small, lovingly lit things in every place"""
    if name in ("park_day", "park_sunset"):
        string_lights(ctx, -20, 760, 1100, 780, 120, c, t)
        bench(ctx, 820, c); bush(ctx, 380, c, t, 0.8); flower_pot(ctx, 640, c, t, 0.9, 1)
        kite(ctx, 780, 420, t, c); birds(ctx, t, c); picnic(ctx, 520, c, t); cat(ctx, 760, GY - 92, c, t, -1)
    elif name == "garden_day":
        fence(ctx, -20, 420, c); string_lights(ctx, 330, 860, 1100, 820, 90, c, t)
        for k, x in enumerate((360, 440, 660)): flower_pot(ctx, x, c, t, 0.8 + 0.1 * k, k)
        mailbox(ctx, 980, c); bicycle(ctx, 560, c); birds(ctx, t, c, 4, 330); cat(ctx, 120, GY - 150, c, t)
    elif name in ("beach_day", "beach_sunset"):
        picnic(ctx, 300, c, t); birds(ctx, t, c, 6, 300); lanterns(ctx, 520, 1100, 820, c, t)
        ctx.move_to(860, GY); ctx.line_to(860, GY - 360); sil(ctx, c, 0.4, 6)
        ctx.move_to(700, GY - 360); ctx.curve_to(760, GY - 470, 960, GY - 470, 1020, GY - 360); ctx.close_path()
        ctx.set_source_rgb(0.95, 0.45, 0.4); ctx.fill_preserve(); outline(ctx, (1, 0.9, 0.8), 0.5, 2)
    elif name == "playground_day":
        string_lights(ctx, -20, 700, 600, 760, 80, c, t, 10); bench(ctx, 220, c); flower_pot(ctx, 980, c, t, 0.9, 2); birds(ctx, t, c, 4)
    elif name == "lake_day":
        birds(ctx, t, c, 6, 340); picnic(ctx, 520, c, t); lanterns(ctx, 760, 1100, 880, c, t); bush(ctx, 60, c, t, 0.7)
    elif name == "mountain_day":
        birds(ctx, t, c, 5, 300); bench(ctx, 200, c); bush(ctx, 980, c, t, 0.8)
        ctx.move_to(420, GY); ctx.line_to(470, GY - 150); ctx.line_to(520, GY); ctx.close_path(); sil(ctx, c, 0.4)
        ctx.move_to(470, GY - 150); ctx.line_to(470, GY - 200); outline(ctx, c["line"], 0.6, 3)
    elif name == "campfire_night":
        string_lights(ctx, -20, 820, 1100, 860, 110, c, t)
        for x in (300, 790):
            ctx.save(); ctx.translate(x, GY - 26); ctx.scale(70, 26); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); sil(ctx, c, 0.4)
        ctx.move_to(900, GY); ctx.line_to(1000, GY - 260); ctx.line_to(1100, GY); ctx.close_path(); sil(ctx, c, 0.45)
        glow(ctx, 1000, GY - 120, 140, (1.0, 0.7, 0.4), 0.3)
    elif name in ("city_dusk", "city_rain", "street_night"):
        string_lights(ctx, -20, 900, 1100, 930, 70, c, t, 12); bench(ctx, 300, c); bicycle(ctx, 700, c); cat(ctx, 300, GY - 92, c, t)
        for x in (120, 960): flower_pot(ctx, x, c, t, 0.8, x)
    elif name in ("living_day", "living_evening", "bedroom_dawn", "kitchen_morning"):
        string_lights(ctx, -20, 470, 1100, 470, 60, c, t, 16)
        if name in ("living_day", "living_evening"):
            sofa(ctx, 300, c); side_table(ctx, 560, c, t); cat(ctx, 220, GY - 255, c, t)
        bookshelf(ctx, 1000, c, t) if name != "kitchen_morning" else None
        plant(ctx, 690, c, t, 0.9); wall_clock(ctx, 650, 420, c, t)
        for k, x in enumerate((470, 520, 570)): candle(ctx, x, 980, c, t, k)
        ctx.rectangle(440, 980, 160, 10); sil(ctx, c, 0.4)
    elif name in ("office_night", "hospital_night", "school_stage"):
        plant(ctx, 980, c, t, 0.9); wall_clock(ctx, 540, 330, c, t); string_lights(ctx, -20, 260, 1100, 260, 50, c, t, 14)
    elif name == "cafe_evening":
        plant(ctx, 60, c, t, 1.0); plant(ctx, 1020, c, t, 0.9); cat(ctx, 540, GY - 2, c, t)
        string_lights(ctx, -20, 380, 1100, 380, 70, c, t, 16)
        for x in (470, 540, 610): candle(ctx, x, GY - 250, c, t, x)
