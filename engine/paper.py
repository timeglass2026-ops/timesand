"""TimeGlass "paper diorama" look for story scenes.

Every place is built from 5-7 cut-paper layers (sky, far, mid, near, ground, foreground) that move with
parallax when the camera moves, each layer with a soft drop shadow and a light paper edge. Characters are
big, smooth silhouettes with a rim light, standing between the ground and the foreground layer.

Colour script: BACK THEN = warm golden-hour paper (coral, peach, gold, rose), TODAY = cold night paper
(indigo, teal, cyan screen light). A big light source always sits behind the characters, so they pop.
"""
import math, random
import cairo

W, H = 1080, 1920
GY = 1450            # where the characters' feet stand on screen
Z = 1.38             # character scale vs. the classic 2D sets
FLOOR0 = 1240        # classic engine floor (figures are drawn there, then transformed)

def ease(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def lerp(a, b, u): return a + (b - a) * u
def mix(c1, c2, u): return tuple(lerp(a, b, u) for a, b in zip(c1, c2))
def hexc(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

# ---------------------------------------------------------------- palettes
P = {
    # sky top, sky horizon, sun, far, mid, near, ground, foreground, silhouette, rim
    "park_day":      ["#ff9a76", "#ffe0a3", "#fff4d6", "#f6a38a", "#e0707a", "#a8456a", "#6e2a52", "#2c0f2a", "#1c0a1f", "#ffd08a"],
    "park_sunset":   ["#5b2a86", "#ff8a5c", "#ffe3a8", "#c8578a", "#93366f", "#5e2257", "#3a1540", "#1a0820", "#12061a", "#ffb070"],
    "garden_day":    ["#7fd3c8", "#fff0c2", "#fffbe8", "#9bd8b0", "#5fb58f", "#3c8a72", "#2b6a5a", "#123a32", "#0f2626", "#fff0b0"],
    "beach_day":     ["#3fb6c9", "#ffe7b0", "#fff8e0", "#7fd0d6", "#2d9fb3", "#1d7a95", "#f2c48d", "#5a3a2a", "#162433", "#fff1c4"],
    "beach_sunset":  ["#3d2a7a", "#ff9e6b", "#ffe2a0", "#d86a86", "#a3487a", "#6b2d6e", "#e8a07a", "#3a1838", "#160a20", "#ffc080"],
    "city_dusk":     ["#2a1b5e", "#ff7a6b", "#ffd0a0", "#7a3d7e", "#4a2563", "#2e1848", "#1d1030", "#0c0614", "#08040e", "#ff9e80"],
    "city_rain":     ["#07101f", "#1d3b5a", "#9ad8ff", "#163049", "#0f2338", "#0a1a2b", "#0b1522", "#04080e", "#03060b", "#7fd0ff"],
    "living_day":    ["#ffd9a6", "#fff1d0", "#fff8e8", "#f2b680", "#d9895c", "#a85a3c", "#7a3b2a", "#2e1410", "#1e0c0a", "#ffd9a0"],
    "kitchen_morning": ["#ffe2b0", "#fff6dc", "#fffbee", "#f7c58a", "#e39a5e", "#b86a3e", "#874a2e", "#331a10", "#20100a", "#ffe0a8"],
    "living_evening": ["#0b1226", "#1b2c4d", "#7fd8ff", "#142340", "#0e1a31", "#0a1426", "#0c1424", "#04070e", "#020409", "#6fd0ff"],
    "bedroom_dawn":  ["#1a2148", "#ff9f8a", "#ffd8c0", "#2a2f5e", "#1f2450", "#171b3e", "#12152e", "#070815", "#05060f", "#ffb8a0"],
    "office_night":  ["#060c1a", "#13284a", "#8fe0ff", "#0f1f38", "#0b182c", "#081222", "#0a1220", "#03060c", "#020408", "#7fd8ff"],
    "hospital_night": ["#071420", "#163848", "#a0ffe8", "#10303e", "#0c2532", "#081a24", "#0a1820", "#03080c", "#020508", "#8fffe0"],
    "school_stage":  ["#3a0d1c", "#ff8f5a", "#ffe6b0", "#8a1f36", "#6b1428", "#4a0d1c", "#5a2a18", "#1a0608", "#120406", "#ffc070"],
}
INTERIOR = {"living_day", "kitchen_morning", "living_evening", "bedroom_dawn", "office_night", "hospital_night", "school_stage"}
TODAY = {"city_rain", "living_evening", "office_night", "hospital_night", "bedroom_dawn", "city_dusk"}

def pal(name):
    return [hexc(c) for c in P.get(name, P["park_day"])]

def supported(name):
    return name in P

# ---------------------------------------------------------------- paper helpers
def _grain_surface():
    if not hasattr(_grain_surface, "s"):
        rng = random.Random(5)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 256, 256)
        c = cairo.Context(s)
        for _ in range(5200):
            v = rng.random()
            c.set_source_rgba(v, v, v, 0.06); c.rectangle(rng.uniform(0, 256), rng.uniform(0, 256), rng.uniform(1, 3), rng.uniform(1, 3)); c.fill()
        for _ in range(60):      # paper fibres
            v = rng.random()
            c.set_source_rgba(v, v, v, 0.05); c.set_line_width(1)
            x, y = rng.uniform(0, 256), rng.uniform(0, 256)
            c.move_to(x, y); c.curve_to(x + rng.uniform(-20, 20), y + rng.uniform(-20, 20), x + rng.uniform(-30, 30), y + rng.uniform(-30, 30), x + rng.uniform(-40, 40), y + rng.uniform(-40, 40)); c.stroke()
        _grain_surface.s = s
    return _grain_surface.s

def paper(ctx, path_fn, col, shadow=0.38, edge=True, grain=True, light=None):
    """cut-paper layer: soft drop shadow, flat colour with a gentle vertical tone, light top edge, paper grain"""
    for off, a in ((18, 0.10), (11, 0.12), (5, 0.16)):
        ctx.save(); ctx.translate(0, off); path_fn(ctx); ctx.set_source_rgba(0, 0, 0, a * shadow / 0.38); ctx.fill(); ctx.restore()
    path_fn(ctx)
    x0, y0, x1, y1 = ctx.fill_extents()
    g = cairo.LinearGradient(0, y0, 0, max(y0 + 1, y1))
    hi = mix(col, (1, 1, 1), 0.10) if light is None else mix(col, light, 0.22)
    g.add_color_stop_rgb(0, *hi); g.add_color_stop_rgb(1, *mix(col, (0, 0, 0), 0.12))
    ctx.set_source(g); ctx.fill_preserve()
    if grain:
        ctx.save(); ctx.clip_preserve()
        pat = cairo.SurfacePattern(_grain_surface()); pat.set_extend(cairo.EXTEND_REPEAT)
        ctx.set_source(pat); ctx.paint(); ctx.restore()
    if edge:
        ctx.set_source_rgba(*(light or (1, 1, 1)), 0.22); ctx.set_line_width(2.5); ctx.stroke_preserve()
    ctx.new_path()

def wavy(base, amp, freq, phase, x0=-300, x1=W + 300, step=24, bottom=H + 300, bumps=None):
    def fn(ctx):
        ctx.move_to(x0, bottom)
        x = x0
        while x <= x1:
            y = base - amp * (0.5 + 0.5 * math.sin(x * freq + phase)) - amp * 0.35 * math.sin(x * freq * 2.3 + phase * 1.7)
            if bumps:
                for bx, bw, bh in bumps:
                    if abs(x - bx) < bw:
                        y -= bh * math.cos((x - bx) / bw * math.pi / 2) ** 2
            ctx.line_to(x, y); x += step
        ctx.line_to(x1, bottom); ctx.close_path()
    return fn

def blob_tree(x, base, s, rng):
    pts = [(rng.uniform(-60, 60), rng.uniform(-260, -170), rng.uniform(70, 95)) for _ in range(5)]
    def fn(ctx):
        ctx.rectangle(x - 9 * s, base - 170 * s, 18 * s, 175 * s)
        for dx, dy, r in pts:
            ctx.new_sub_path(); ctx.arc(x + dx * s, base + dy * s, r * s, 0, 2 * math.pi)
    return fn

def pine(x, base, s):
    def fn(ctx):
        ctx.rectangle(x - 7 * s, base - 60 * s, 14 * s, 64 * s)
        for i in range(4):
            w = (110 - i * 22) * s; y = base - (50 + i * 70) * s
            ctx.move_to(x - w, y); ctx.line_to(x, y - 120 * s); ctx.line_to(x + w, y); ctx.close_path()
    return fn

def glow(ctx, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(0.35, *col, a * 0.45); g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()

def rays(ctx, x, y, col, t, a=0.10, n=14):
    for i in range(n):
        ang = math.pi * (0.05 + 0.9 * i / (n - 1)) + 0.03 * math.sin(t * 0.4 + i)
        w = 0.035 + 0.02 * math.sin(i * 1.7)
        ctx.move_to(x, y)
        ctx.line_to(x + math.cos(ang - w) * 2400, y + math.sin(ang - w) * 2400 - 1200 * 0)
        ctx.line_to(x + math.cos(ang + w) * 2400, y + math.sin(ang + w) * 2400)
        ctx.close_path()
        ctx.set_source_rgba(*col, a * (0.6 + 0.4 * math.sin(t * 0.7 + i * 2.1))); ctx.fill()

def cloud(x, y, s):
    def fn(ctx):
        for dx, dy, r in ((0, 0, 46), (52, -22, 58), (112, -4, 48), (160, 10, 34), (60, 14, 44), (-38, 12, 32)):
            ctx.new_sub_path(); ctx.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi)
    return fn

# ---------------------------------------------------------------- camera
class Cam:
    def __init__(self, dx=0.0, zoom=1.0, dy=0.0):
        self.dx, self.zoom, self.dy = dx, zoom, dy
    def layer(self, ctx, z):
        """enter the coordinate system of a layer at depth z (0 = sky, 1 = foreground)"""
        ctx.save()
        k = 1 + (self.zoom - 1) * (0.25 + 0.75 * z)
        ctx.translate(W / 2 + self.dx * (0.1 + 0.9 * z), GY + self.dy * z)
        ctx.scale(k, k)
        ctx.translate(-W / 2, -GY)

def camera(scene, t, dur, idx):
    cam = scene.get("cam", "auto")
    if cam == "auto":
        cam = ["zoom_in", "pan_left", "zoom_out", "pan_right"][idx % 4]
    p = ease(t / max(dur, 0.1))
    dx, zoom = 0.0, 1.0
    if cam == "zoom_in": zoom = 1.0 + 0.12 * p
    elif cam == "zoom_out": zoom = 1.12 - 0.12 * p
    elif cam == "pan_left": zoom, dx = 1.06, 90 - 180 * p
    elif cam == "pan_right": zoom, dx = 1.06, -90 + 180 * p
    zoom += 0.06 * (1 - ease(t / 0.4))                    # punch-in on the cut
    dy = 3 * math.sin(t * 2.1 + idx)
    dx += 4 * math.sin(t * 1.3 + idx)
    return Cam(dx, zoom, dy)

# ---------------------------------------------------------------- places
def sky(ctx, c, t, rng, sun_xy=(540, 1000), sun_r=150, stars=False, clouds=True):
    g = cairo.LinearGradient(0, 0, 0, GY)
    g.add_color_stop_rgb(0, *c[0]); g.add_color_stop_rgb(0.62, *mix(c[0], c[1], 0.65)); g.add_color_stop_rgb(1, *c[1])
    ctx.set_source(g); ctx.paint()
    if stars:
        for i in range(90):
            x, y = rng.uniform(0, W), rng.uniform(0, 900)
            ctx.set_source_rgba(1, 1, 1, 0.25 + 0.45 * abs(math.sin(t * rng.uniform(0.5, 2) + i)))
            ctx.arc(x, y, rng.uniform(0.8, 2.4), 0, 2 * math.pi); ctx.fill()
    sx, sy = sun_xy
    glow(ctx, sx, sy, 900, c[2], 0.55)
    rays(ctx, sx, sy, c[2], t, 0.07)
    ctx.set_source_rgb(*c[2]); ctx.arc(sx, sy, sun_r, 0, 2 * math.pi); ctx.fill()
    if clouds:
        for i in range(4):
            x = (rng.uniform(-200, W) + t * rng.uniform(6, 14)) % (W + 400) - 250
            y = rng.uniform(260, 780); s = rng.uniform(0.8, 1.4)
            paper(ctx, cloud(x, y, s), mix(c[1], (1, 1, 1), 0.55), shadow=0.18, light=c[2])

def outdoor(ctx, name, scene, t, cam, rng, c, football=False):
    today = name in TODAY
    sun_y = {"park_sunset": 1150, "beach_sunset": 1180, "city_dusk": 1180}.get(name, 980)
    cam.layer(ctx, 0.0)
    sky(ctx, c, t, rng, sun_xy=(560, sun_y), sun_r=170 if "sunset" in name or name == "city_dusk" else 130,
        stars=name in ("city_rain",), clouds=name not in ("city_rain",))
    ctx.restore()
    if name.startswith("park") or name == "garden_day":
        cam.layer(ctx, 0.15); paper(ctx, wavy(GY - 330, 120, 0.004, rng.uniform(0, 6)), c[3], light=c[2]); ctx.restore()
        cam.layer(ctx, 0.32)
        paper(ctx, wavy(GY - 210, 90, 0.006, rng.uniform(0, 6)), c[4], light=c[2])
        for i in range(7):
            x = -120 + i * 210 + rng.uniform(-40, 40)
            paper(ctx, (pine if i % 3 == 0 else (lambda x_, b_, s_: blob_tree(x_, b_, s_, rng)))(x, GY - 190 + rng.uniform(-20, 20), 0.55), c[4], shadow=0.25, light=c[2])
        ctx.restore()
        if name == "garden_day":
            cam.layer(ctx, 0.5)
            # cosy cottage with a glowing window, picket fence, washing line
            def house(cx_):
                hx, hb = 150, GY - 120
                return lambda ctx: (ctx.rectangle(hx - 170, hb - 330, 340, 330), ctx.move_to(hx - 210, hb - 320), ctx.line_to(hx, hb - 520), ctx.line_to(hx + 210, hb - 320), ctx.close_path())
            paper(ctx, house(0), c[5], light=c[2])
            for wx in (90, 210):
                ctx.set_source_rgb(*mix(c[2], (1, 0.8, 0.4), 0.4)); ctx.rectangle(wx - 34, GY - 380, 68, 80); ctx.fill()
                ctx.set_source_rgb(*c[5]); ctx.rectangle(wx - 3, GY - 380, 6, 80); ctx.rectangle(wx - 34, GY - 343, 68, 6); ctx.fill()
            def fence(ctx):
                for i in range(40):
                    x = 300 + i * 34
                    ctx.move_to(x, GY - 60); ctx.line_to(x, GY - 175); ctx.line_to(x + 11, GY - 192); ctx.line_to(x + 22, GY - 175); ctx.line_to(x + 22, GY - 60); ctx.close_path()
                ctx.rectangle(290, GY - 150, 1400, 14); ctx.rectangle(290, GY - 100, 1400, 14)
            paper(ctx, fence, mix(c[1], (1, 1, 1), 0.6), shadow=0.3, light=c[2])
            ctx.set_source_rgba(*c[7], 0.6); ctx.set_line_width(3)
            ctx.move_to(420, GY - 330); ctx.curve_to(600, GY - 290, 800, GY - 290, 1000, GY - 330); ctx.stroke()
            for i, col in enumerate(("#ff6b6b", "#ffd166", "#6ecbff", "#ffffff")):
                x = 520 + i * 120; sw = 6 * math.sin(t * 3 + i)
                yy = GY - 300 + 6 * math.sin((x - 420) / 580 * math.pi) * 0
                def shirt(ctx, x=x, sw=sw):
                    ctx.move_to(x - 34, GY - 303); ctx.line_to(x + 34, GY - 303); ctx.line_to(x + 30 + sw, GY - 230); ctx.line_to(x - 30 + sw, GY - 230); ctx.close_path()
                paper(ctx, shirt, hexc(col), shadow=0.2)
            ctx.restore()
        else:
            cam.layer(ctx, 0.5)
            for x, s in ((60, 1.05), (1010, 1.15)):
                paper(ctx, blob_tree(x, GY - 70, s, rng), c[5], light=c[2])
            # bench + lamp post
            def bench(ctx):
                ctx.rectangle(160, GY - 170, 230, 18); ctx.rectangle(160, GY - 220, 230, 14)
                ctx.rectangle(175, GY - 170, 14, 100); ctx.rectangle(360, GY - 170, 14, 100)
            paper(ctx, bench, c[5], light=c[2], shadow=0.25)
            if football:
                def goal(ctx):
                    for r_ in ((850, GY - 360, 14, 300), (1060, GY - 360, 14, 300), (850, GY - 360, 224, 14)):
                        ctx.rectangle(*r_)
                paper(ctx, goal, mix(c[1], (1, 1, 1), 0.75), shadow=0.3)
                ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(1.5)
                for i in range(12):
                    ctx.move_to(864 + i * 17, GY - 346); ctx.line_to(864 + i * 17, GY - 60)
                for j in range(14):
                    ctx.move_to(864, GY - 346 + j * 21); ctx.line_to(1060, GY - 346 + j * 21)
                ctx.stroke()
            ctx.restore()
        cam.layer(ctx, 0.75)
        paper(ctx, wavy(GY - 40, 26, 0.008, rng.uniform(0, 6)), c[6], light=c[2])
        ctx.restore()
    elif name.startswith("beach"):
        cam.layer(ctx, 0.12)
        paper(ctx, wavy(GY - 300, 70, 0.005, 1.0, bumps=[(180, 260, 90), (860, 200, 60)]), c[3], light=c[2], shadow=0.2)
        ctx.restore()
        for k, (z, base, col) in enumerate(((0.3, GY - 250, c[4]), (0.45, GY - 170, mix(c[4], c[5], 0.5)), (0.6, GY - 95, c[5]))):
            cam.layer(ctx, z)
            ph = t * (0.6 + 0.3 * k) + k
            paper(ctx, wavy(base, 14, 0.02, ph * 3), col, light=c[2], shadow=0.22)
            ctx.set_source_rgba(1, 1, 1, 0.5); ctx.set_line_width(3)
            for i in range(9):
                x = (i * 150 + t * 40 * (k + 1)) % (W + 300) - 150
                ctx.move_to(x, base - 6); ctx.line_to(x + 50, base - 6)
            ctx.stroke()
            ctx.restore()
        cam.layer(ctx, 0.55)
        def palm(ctx):
            x0, y0 = 980, GY - 60
            ctx.move_to(x0 - 14, y0)
            ctx.curve_to(x0 - 30, y0 - 200, x0 - 80, y0 - 380, x0 - 130, y0 - 560)
            ctx.line_to(x0 - 108, y0 - 560); ctx.curve_to(x0 - 56, y0 - 380, x0 - 6, y0 - 200, x0 + 14, y0); ctx.close_path()
            for a in range(7):
                ang = -math.pi * (0.1 + a * 0.13)
                cx, cy = x0 - 120, y0 - 560
                ctx.move_to(cx, cy)
                ctx.curve_to(cx + math.cos(ang) * 120, cy + math.sin(ang) * 120 - 40, cx + math.cos(ang) * 220, cy + math.sin(ang) * 220,
                             cx + math.cos(ang) * 260, cy + math.sin(ang) * 260 + 80)
                ctx.curve_to(cx + math.cos(ang) * 200, cy + math.sin(ang) * 200 + 20, cx + math.cos(ang) * 110, cy + math.sin(ang) * 110, cx, cy + 14)
                ctx.close_path()
        paper(ctx, palm, c[7], light=c[2])
        ctx.restore()
        cam.layer(ctx, 0.75)
        paper(ctx, wavy(GY - 30, 18, 0.006, 2.0), c[6], light=c[2])
        ctx.restore()
    else:   # city
        rain = name == "city_rain"
        for k, (z, hmin, hmax, col, lit) in enumerate(((0.12, 380, 760, c[3], 0.25), (0.3, 260, 560, c[4], 0.35), (0.5, 180, 420, c[5], 0.45))):
            cam.layer(ctx, z)
            rr = random.Random(31 + k)
            blds = []
            x = -260
            while x < W + 260:
                w = rr.uniform(90, 180); h = rr.uniform(hmin, hmax); blds.append((x, w, h)); x += w + rr.uniform(6, 20)
            base = GY - 40 - k * 20
            def city(ctx, blds=blds, base=base):
                for x, w, h in blds:
                    ctx.rectangle(x, base - h, w, h + 400)
            paper(ctx, city, col, light=c[9], shadow=0.3)
            for x, w, h in blds:
                for wy in range(int(base - h + 18), int(base - 20), 34):
                    for wx in range(int(x + 14), int(x + w - 20), 28):
                        if rr.random() < lit:
                            a = 0.55 + 0.35 * math.sin(t * 0.5 + wx * 0.07 + wy)
                            ctx.set_source_rgba(*(mix(c[2], (1, 0.85, 0.5), 0.5) if rr.random() < 0.5 else c[2]), max(0.25, a))
                            ctx.rectangle(wx, wy, 12, 16); ctx.fill()
            ctx.restore()
        cam.layer(ctx, 0.6)
        for x in (140, 940):
            def post(ctx, x=x):
                ctx.rectangle(x - 7, GY - 520, 14, 500); ctx.rectangle(x - 7, GY - 520, 70 if x < 540 else -70, 12)
            paper(ctx, post, c[7], shadow=0.2)
            lx = x + (60 if x < 540 else -60)
            glow(ctx, lx, GY - 500, 260, c[9], 0.45)
            ctx.set_source_rgb(*mix(c[9], (1, 1, 1), 0.6)); ctx.arc(lx, GY - 502, 12, 0, 2 * math.pi); ctx.fill()
        ctx.restore()
        cam.layer(ctx, 0.75)
        def street(ctx): ctx.rectangle(-300, GY - 30, W + 600, 800)
        paper(ctx, street, c[6], light=c[9], shadow=0.3)
        # wet reflections of the lamps
        for x in (200, 880):
            g = cairo.LinearGradient(0, GY, 0, GY + 420)
            g.add_color_stop_rgba(0, *c[9], 0.28); g.add_color_stop_rgba(1, *c[9], 0)
            ctx.set_source(g); ctx.rectangle(x - 30, GY - 30, 60, 450); ctx.fill()
        ctx.restore()

def interior(ctx, name, scene, t, cam, rng, c):
    today = name in TODAY
    # outside seen through the window: sky + far hills/skyline
    cam.layer(ctx, 0.0)
    sky(ctx, c, t, rng, sun_xy=(640, 760 if not today else 900), sun_r=95, stars=today and name != "bedroom_dawn", clouds=not today)
    if today:
        rr = random.Random(9)
        x = -100
        while x < W + 100:
            w = rr.uniform(60, 130); h = rr.uniform(150, 420)
            ctx.set_source_rgb(*c[3]); ctx.rectangle(x, 1000 - h, w, h + 300); ctx.fill()
            for wy in range(int(1000 - h + 12), 990, 24):
                for wx in range(int(x + 10), int(x + w - 14), 20):
                    if rr.random() < 0.3:
                        ctx.set_source_rgba(1, 0.8, 0.45, 0.7); ctx.rectangle(wx, wy, 8, 11); ctx.fill()
            x += w + 8
    else:
        paper(ctx, wavy(1020, 70, 0.006, 1.2), c[3], light=c[2], shadow=0.2)
    ctx.restore()
    cam.layer(ctx, 0.4)
    # back wall with a big window cut-out
    wx, wy, ww, wh = 470, 380, 520, 600
    def wall(ctx):
        ctx.rectangle(-300, -200, W + 600, GY + 600)
        ctx.new_sub_path(); ctx.rectangle(wx, wy, ww, wh)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    paper(ctx, wall, c[4], light=c[9], shadow=0.0)
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    def frame(ctx):
        ctx.rectangle(wx - 16, wy - 16, ww + 32, 16); ctx.rectangle(wx - 16, wy + wh, ww + 32, 22)
        ctx.rectangle(wx - 16, wy, 16, wh); ctx.rectangle(wx + ww, wy, 16, wh)
        ctx.rectangle(wx + ww / 2 - 7, wy, 14, wh); ctx.rectangle(wx, wy + wh * 0.45, ww, 12)
    paper(ctx, frame, mix(c[5], (1, 1, 1), 0.2 if not today else 0.0), light=c[9], shadow=0.3)
    # light from the window falling into the room
    g = cairo.LinearGradient(0, wy, 0, GY + 200)
    g.add_color_stop_rgba(0, *c[9], 0.20 if not today else 0.08); g.add_color_stop_rgba(1, *c[9], 0)
    ctx.set_source(g); ctx.move_to(wx, wy); ctx.line_to(wx + ww, wy); ctx.line_to(wx + ww - 120, GY + 200); ctx.line_to(wx - 300, GY + 200); ctx.close_path(); ctx.fill()
    # curtains
    for sx in (wx - 70, wx + ww + 10):
        def curtain(ctx, sx=sx):
            sw = 6 * math.sin(t * 1.2 + sx)
            ctx.move_to(sx, wy - 50); ctx.line_to(sx + 60, wy - 50)
            ctx.curve_to(sx + 70 + sw, wy + 250, sx + 50 - sw, wy + 500, sx + 70 + sw, wy + wh + 40)
            ctx.line_to(sx - 10 + sw, wy + wh + 40); ctx.curve_to(sx + sw, wy + 400, sx - 10, wy + 200, sx, wy - 50); ctx.close_path()
        paper(ctx, curtain, c[5] if today else mix(c[5], (0.9, 0.3, 0.25), 0.35), light=c[9], shadow=0.3)
    # pictures + shelf + lamp on the left wall
    for i, (px, py, pw, ph) in enumerate(((70, 470, 140, 110), (240, 430, 100, 140), (90, 640, 110, 90))):
        def pic(ctx, px=px, py=py, pw=pw, ph=ph): ctx.rectangle(px, py, pw, ph)
        paper(ctx, pic, mix(c[6], (1, 1, 1), 0.1), light=c[9], shadow=0.3)
        ctx.set_source_rgba(*mix(c[2], c[1], 0.5), 0.55 if not today else 0.18); ctx.rectangle(px + 10, py + 10, pw - 20, ph - 20); ctx.fill()
    if not today or name == "living_evening":
        # warm string lights along the wall top
        for i in range(22):
            x = -20 + i * 52; y = 300 + 40 * math.sin(i / 21 * math.pi)
            a = 0.75 + 0.25 * math.sin(t * 3 + i * 1.3)
            glow(ctx, x, y, 34, (1, 0.8, 0.45), 0.5 * a)
            ctx.set_source_rgba(1, 0.92, 0.7, a); ctx.arc(x, y, 6, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    cam.layer(ctx, 0.7)
    def floor(ctx): ctx.rectangle(-300, GY - 60, W + 600, 900)
    paper(ctx, floor, c[6], light=c[9], shadow=0.35)
    def rug(ctx):
        ctx.save(); ctx.translate(540, GY + 40); ctx.scale(430, 60); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    paper(ctx, rug, mix(c[5], (0.9, 0.35, 0.3), 0.25 if not today else 0.0), light=c[9], shadow=0.2)
    if name in ("living_evening",):
        # TV glow on the right
        glow(ctx, 1040, GY - 250, 520, c[9], 0.35 + 0.05 * math.sin(t * 9))
    if name in ("office_night",):
        for x in (-40, 1120):
            def desk_(ctx, x=x): ctx.rectangle(x - 160, GY - 230, 320, 20); ctx.rectangle(x - 150, GY - 210, 16, 160)
            paper(ctx, desk_, c[7], shadow=0.2)
            glow(ctx, x, GY - 330, 260, c[9], 0.35)
            ctx.set_source_rgb(*c[9]); ctx.rectangle(x - 70, GY - 380, 140, 90); ctx.fill()
    if name == "kitchen_morning":
        def counter(ctx): ctx.rectangle(-300, GY - 330, 520, 280); ctx.rectangle(-300, GY - 350, 540, 24)
        paper(ctx, counter, mix(c[5], (0.3, 0.6, 0.55), 0.35), light=c[9], shadow=0.3)
        for i, col in enumerate(("#ff6b6b", "#ffffff", "#ffd166")):
            def cup(ctx, i=i): ctx.rectangle(40 + i * 60, GY - 395, 38, 46)
            paper(ctx, cup, hexc(col), shadow=0.2)
        # pendant lamp
        ctx.set_source_rgb(*c[7]); ctx.set_line_width(4); ctx.move_to(700, 0); ctx.line_to(700, 250); ctx.stroke()
        glow(ctx, 700, 300, 380, (1, 0.8, 0.5), 0.45)
        def shade(ctx): ctx.move_to(640, 300); ctx.line_to(760, 300); ctx.line_to(730, 250); ctx.line_to(670, 250); ctx.close_path()
        paper(ctx, shade, c[7], shadow=0.2)
    ctx.restore()

# ---------------------------------------------------------------- foreground
def foreground(ctx, name, t, cam, rng, c):
    cam.layer(ctx, 1.0)
    col = c[7]
    if name in INTERIOR:
        # out-of-focus sofa back / table edge corners framing the shot
        def corner(ctx):
            ctx.move_to(-300, H + 300); ctx.line_to(-300, H - 260); ctx.curve_to(-100, H - 300, 120, H - 250, 230, H - 140)
            ctx.line_to(300, H + 300); ctx.close_path()
            ctx.move_to(W + 300, H + 300); ctx.line_to(W + 300, H - 230); ctx.curve_to(W + 80, H - 260, W - 120, H - 220, W - 240, H - 120)
            ctx.line_to(W - 300, H + 300); ctx.close_path()
        paper(ctx, corner, col, shadow=0.4)
    else:
        def grass(ctx):
            rr = random.Random(77)
            ctx.move_to(-300, H + 300)
            x = -300
            while x < W + 300:
                h = rr.uniform(90, 260) * (1.0 if (x < 260 or x > 820) else 0.45)
                sw = 10 * math.sin(t * 1.6 + x * 0.02)
                ctx.line_to(x, H - 120); ctx.line_to(x + 14 + sw, H - 120 - h); ctx.line_to(x + 28, H - 120)
                x += rr.uniform(18, 34)
            ctx.line_to(W + 300, H + 300); ctx.close_path()
        paper(ctx, grass, col, shadow=0.45)
        if name not in TODAY:
            rr = random.Random(5)
            for i in range(16):
                x = rr.choice([rr.uniform(-20, 260), rr.uniform(820, 1100)]); y = H - rr.uniform(140, 330)
                fc = hexc(rr.choice(["#ff7a8a", "#ffd166", "#ffffff", "#c79bff"]))
                for k in range(5):
                    a = k / 5 * 2 * math.pi + t * 0.3
                    ctx.set_source_rgb(*fc); ctx.arc(x + math.cos(a) * 9, y + math.sin(a) * 9, 7, 0, 2 * math.pi); ctx.fill()
                ctx.set_source_rgb(1, 0.85, 0.3); ctx.arc(x, y, 5, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    if name == "city_rain":
        rr = random.Random(int(t * 24))
        ctx.set_source_rgba(0.7, 0.88, 1, 0.28); ctx.set_line_width(2.2)
        for _ in range(170):
            x = rr.uniform(-100, W); y = rr.uniform(0, H)
            ctx.move_to(x, y); ctx.line_to(x + 12, y + 62)
        ctx.stroke()

def background(ctx, name, scene, t, dur, idx, seed, football=False):
    """paints sky..ground (everything behind the characters); returns the camera for the figure/foreground layers"""
    rng = random.Random(seed * 131 + sum(map(ord, name)))
    c = pal(name)
    cam = camera(scene, t, dur, idx)
    if name in INTERIOR:
        interior(ctx, name, scene, t, cam, rng, c)
    else:
        outdoor(ctx, name, scene, t, cam, rng, c, football)
    return cam, c

def figure_transform(ctx, cam):
    """characters stand at GY, Z times bigger than in the classic sets, on the 0.8 depth layer"""
    cam.layer(ctx, 0.82)
    ctx.translate(W / 2, GY); ctx.scale(Z, Z); ctx.translate(-W / 2, -FLOOR0)

def to_screen(cam, x, y):
    """classic figure coordinates -> screen (for overlays)"""
    k = 1 + (cam.zoom - 1) * (0.25 + 0.75 * 0.82)
    sx = (x - W / 2) * Z + W / 2; sy = (y - FLOOR0) * Z + GY
    return (W / 2 + cam.dx * (0.1 + 0.9 * 0.82) + (sx - W / 2) * k, GY + cam.dy * 0.82 + (sy - GY) * k), Z * k
