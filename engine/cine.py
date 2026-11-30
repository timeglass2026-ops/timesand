"""Cinematic silhouette sets for the 'cine' scene type.

Every set paints a rich, backlit background (sky, city, window light...) and a floor at FLOOR.
Figures and furniture are later drawn on top as dark silhouettes with a rim light.
"""
import math, random
import cairo

W, H, FLOOR = 1080, 1920, 1240

SETS = ["bedroom_dawn", "kitchen_morning", "office_night", "living_evening", "city_rain",
        "park_sunset", "beach_sunset", "hospital_night", "city_dusk", "space_time", "school_stage",
        "park_day", "beach_day", "garden_day", "living_day",
        "campfire_night", "lake_day", "mountain_day", "playground_day", "cafe_evening", "street_night",
        # owner 2026-11-29 23:26: every video somewhere else (drawn by places.py in the stage look)
        "story_room",
        "winter_snow", "fairground_night", "train_station", "harbour_sunset", "forest_trail", "farm_day",
        "rooftop_night", "stadium_night", "roadside_sunset", "market_day", "wedding_garden", "orchard_autumn",
        "birthday_party", "library_day", "cinema_night", "classroom_day", "workshop_evening", "dinner_table"]

# rim-light colour and silhouette colour per set
LIGHT = {
    "bedroom_dawn": (1.0, 0.72, 0.5), "kitchen_morning": (1.0, 0.85, 0.6), "office_night": (0.5, 0.7, 1.0),
    "living_evening": (1.0, 0.6, 0.35), "city_rain": (0.55, 0.75, 1.0), "park_sunset": (1.0, 0.55, 0.3),
    "beach_sunset": (1.0, 0.6, 0.35), "hospital_night": (0.6, 0.85, 0.95), "city_dusk": (1.0, 0.5, 0.45),
    "space_time": (0.75, 0.7, 1.0), "school_stage": (1.0, 0.9, 0.7),
    "park_day": (1.0, 0.97, 0.85), "beach_day": (1.0, 0.97, 0.85), "garden_day": (1.0, 0.95, 0.8), "living_day": (1.0, 0.95, 0.82),
}
# happy daytime sets: figures stay readable as soft dark-blue silhouettes
DAY_SETS = {"park_day", "beach_day", "garden_day", "living_day"}
SIL = (0.035, 0.03, 0.035)

def _grad(ctx, y0, y1, stops):
    g = cairo.LinearGradient(0, y0, 0, y1)
    for o, c in stops:
        g.add_color_stop_rgb(o, *c)
    ctx.set_source(g)

def _rad(ctx, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()

def _rect(ctx, x, y, w, h, col, a=1.0):
    ctx.set_source_rgba(*col, a); ctx.rectangle(x, y, w, h); ctx.fill()

def sky(ctx, kind, y1=FLOOR):
    stops = {
        "dawn": [(0, (0.16, 0.18, 0.35)), (0.55, (0.85, 0.5, 0.45)), (1, (1.0, 0.78, 0.55))],
        "morning": [(0, (0.45, 0.65, 0.9)), (1, (0.98, 0.9, 0.75))],
        "sunset": [(0, (0.18, 0.1, 0.3)), (0.45, (0.75, 0.25, 0.3)), (0.8, (1.0, 0.55, 0.25)), (1, (1.0, 0.8, 0.45))],
        "dusk": [(0, (0.06, 0.06, 0.18)), (0.6, (0.45, 0.2, 0.35)), (1, (0.95, 0.45, 0.35))],
        "night": [(0, (0.02, 0.03, 0.08)), (1, (0.08, 0.12, 0.25))],
        "rain": [(0, (0.04, 0.05, 0.1)), (1, (0.12, 0.16, 0.25))],
        "day": [(0, (0.38, 0.65, 0.95)), (0.7, (0.7, 0.86, 1.0)), (1, (0.95, 0.97, 1.0))],
    }[kind]
    _grad(ctx, 0, y1, stops); ctx.rectangle(0, 0, W, y1); ctx.fill()

def stars(ctx, t, rng, n=80, y1=900):
    for _ in range(n):
        x, y = rng.uniform(0, W), rng.uniform(0, y1)
        a = 0.3 + 0.5 * abs(math.sin(t * rng.uniform(0.5, 2) + rng.uniform(0, 6)))
        ctx.set_source_rgba(1, 1, 1, a); ctx.arc(x, y, rng.uniform(0.8, 2.2), 0, 2 * math.pi); ctx.fill()

def skyline(ctx, rng, base, hmin, hmax, col, lights=0.0, t=0, shift=0.0):
    x = -60 + (shift % 80)
    while x < W + 80:
        w = rng.uniform(50, 130); h = rng.uniform(hmin, hmax)
        _rect(ctx, x, base - h, w, h + 2, col)
        if rng.random() < 0.2:
            _rect(ctx, x + w * 0.4, base - h - 40, 6, 40, col)
        if lights > 0:
            for wy in range(int(base - h + 14), int(base - 10), 26):
                for wx in range(int(x + 10), int(x + w - 12), 22):
                    if rng.random() < lights:
                        a = 0.55 + 0.4 * math.sin(t * 0.3 + wx * 0.1 + wy)
                        ctx.set_source_rgba(1, 0.82, 0.5, max(0.2, a)); ctx.rectangle(wx, wy, 9, 12); ctx.fill()
        x += w + rng.uniform(4, 14)

def hills(ctx, base, amp, freq, phase, col):
    ctx.set_source_rgb(*col); ctx.move_to(0, H)
    for x in range(0, W + 21, 20):
        ctx.line_to(x, base - amp * (0.5 + 0.5 * math.sin(x * freq + phase)))
    ctx.line_to(W, H); ctx.close_path(); ctx.fill()

def tree(ctx, x, base, s, col):
    _rect(ctx, x - 7 * s, base - 140 * s, 14 * s, 140 * s, col)
    ctx.set_source_rgb(*col)
    for dx, dy, r in ((0, -170, 70), (-50, -140, 52), (50, -140, 52), (-25, -210, 50), (28, -205, 48)):
        ctx.arc(x + dx * s, base + dy * s, r * s, 0, 2 * math.pi); ctx.fill()

def birds(ctx, t, rng, col=(0.1, 0.07, 0.08)):
    ctx.set_source_rgb(*col); ctx.set_line_width(3); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(6):
        x = (rng.uniform(0, W) + t * rng.uniform(25, 45)) % (W + 200) - 100
        y = rng.uniform(250, 600) + 10 * math.sin(t * 2 + i)
        f = 8 + 5 * math.sin(t * 8 + i * 1.7)
        ctx.move_to(x - 14, y - f * 0.6); ctx.line_to(x, y); ctx.line_to(x + 14, y - f * 0.6); ctx.stroke()

def clouds(ctx, t, rng):
    for i in range(5):
        x = (rng.uniform(0, W) + t * rng.uniform(6, 14)) % (W + 400) - 200
        y = rng.uniform(150, 650); s = rng.uniform(0.7, 1.3)
        ctx.set_source_rgba(1, 1, 1, 0.85)
        for dx, dy, r in ((0, 0, 50), (55, -20, 60), (115, 0, 48), (55, 15, 55)):
            ctx.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi); ctx.fill()

def window_frame(ctx, x, y, w, h, col=SIL, bars=True):
    ctx.set_source_rgb(*col)
    ctx.rectangle(0, 0, W, y); ctx.rectangle(0, y, x, h); ctx.rectangle(x + w, y, W - x - w, h); ctx.rectangle(0, y + h, W, FLOOR - y - h)
    ctx.fill()
    if bars:
        _rect(ctx, x + w / 2 - 7, y, 14, h, col); _rect(ctx, x, y + h * 0.45, w, 12, col)
    _rect(ctx, x - 20, y + h, w + 40, 18, col)

def light_beam(ctx, x0, w0, x1, w1, col, a=0.18):
    g = cairo.LinearGradient(0, 300, 0, FLOOR + 200)
    g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g)
    ctx.move_to(x0, 330); ctx.line_to(x0 + w0, 330); ctx.line_to(x1 + w1, FLOOR + 180); ctx.line_to(x1, FLOOR + 180); ctx.close_path(); ctx.fill()

def floor(ctx, col_top, col_bot):
    _grad(ctx, FLOOR, H, [(0, col_top), (1, col_bot)]); ctx.rectangle(0, FLOOR, W, H - FLOOR); ctx.fill()

def dust(ctx, t, rng, col, n=40, region=(200, 900, 300, 1200)):
    x0, x1, y0, y1 = region
    for i in range(n):
        x = x0 + (rng.uniform(0, x1 - x0) + t * rng.uniform(-6, 6)) % (x1 - x0)
        y = y0 + (rng.uniform(0, y1 - y0) - t * rng.uniform(4, 12)) % (y1 - y0)
        ctx.set_source_rgba(*col, 0.25 + 0.25 * math.sin(t * 2 + i)); ctx.arc(x, y, rng.uniform(1, 2.5), 0, 2 * math.pi); ctx.fill()

# ---------------------------------------------------------------- sets
def draw_back(ctx, name, t, seed):
    rng = random.Random(seed * 7919 + SETS.index(name) if name in SETS else seed)
    L = LIGHT.get(name, (1, 0.8, 0.6))
    if name == "bedroom_dawn":
        sky(ctx, "dawn"); _rad(ctx, 640, 760, 260, (1, 0.85, 0.6), 0.8)
        skyline(ctx, random.Random(seed), 900, 60, 180, (0.3, 0.2, 0.3))
        window_frame(ctx, 380, 380, 520, 560)
        light_beam(ctx, 380, 520, 200, 760, L, 0.16)
        floor(ctx, (0.12, 0.08, 0.08), (0.02, 0.02, 0.02))
        # bed
        _rect(ctx, 600, FLOOR - 150, 460, 120, SIL); _rect(ctx, 1010, FLOOR - 260, 40, 260, SIL)
        dust(ctx, t, rng, L)
    elif name == "kitchen_morning":
        sky(ctx, "morning"); _rad(ctx, 300, 600, 400, (1, 0.95, 0.8), 0.9)
        tree(ctx, 820, 950, 1.1, (0.35, 0.45, 0.4))
        window_frame(ctx, 140, 400, 800, 520)
        light_beam(ctx, 140, 800, 40, 1000, L, 0.14)
        floor(ctx, (0.18, 0.13, 0.1), (0.03, 0.02, 0.02))
        # hanging lamp + table
        _rect(ctx, 535, 0, 6, 330, SIL); ctx.set_source_rgb(*SIL); ctx.arc(538, 360, 60, math.pi, 2 * math.pi); ctx.fill()
        _rect(ctx, 290, FLOOR - 230, 500, 22, SIL); _rect(ctx, 320, FLOOR - 210, 18, 210, SIL); _rect(ctx, 742, FLOOR - 210, 18, 210, SIL)
        ctx.set_source_rgb(*SIL)
        for cx in (430, 520, 640):  # cups / plates
            ctx.rectangle(cx, FLOOR - 262, 34, 32); ctx.fill()
        dust(ctx, t, rng, L)
    elif name == "office_night":
        sky(ctx, "night"); stars(ctx, t, random.Random(seed), 40, 500)
        skyline(ctx, random.Random(seed + 1), 1000, 250, 560, (0.06, 0.08, 0.14), 0.35, t)
        skyline(ctx, random.Random(seed + 2), 1050, 120, 300, (0.03, 0.04, 0.07), 0.25, t)
        window_frame(ctx, 60, 300, 960, 720, SIL, bars=False)
        for xb in (380, 700):
            _rect(ctx, xb, 300, 12, 720, SIL)
        floor(ctx, (0.05, 0.06, 0.09), (0.01, 0.01, 0.02))
        # wall clock
        ctx.set_source_rgb(0.12, 0.13, 0.17); ctx.arc(540, 200, 56, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(0.7, 0.75, 0.85); ctx.set_line_width(4)
        for fr, L_ in ((t / 6, 34), (t / 0.6, 46)):
            a = fr * 2 * math.pi; ctx.move_to(540, 200); ctx.line_to(540 + L_ * math.sin(a), 200 - L_ * math.cos(a)); ctx.stroke()
    elif name == "living_evening":
        sky(ctx, "sunset"); _rad(ctx, 760, 820, 170, (1, 0.8, 0.45), 1.0)
        hills(ctx, 900, 60, 0.006, 1, (0.4, 0.15, 0.2))
        window_frame(ctx, 520, 360, 460, 600)
        light_beam(ctx, 520, 460, 260, 700, L, 0.18)
        floor(ctx, (0.15, 0.08, 0.06), (0.02, 0.01, 0.01))
        # picture frames + floor lamp
        for fx, fy in ((120, 520), (300, 470)):
            ctx.set_source_rgba(1, 0.75, 0.5, 0.25); ctx.rectangle(fx - 6, fy - 6, 132, 162); ctx.fill()
            _rect(ctx, fx, fy, 120, 150, SIL)
        _rect(ctx, 150, FLOOR - 520, 8, 520, SIL)
        ctx.set_source_rgb(1, 0.75, 0.45); ctx.move_to(110, FLOOR - 520); ctx.line_to(200, FLOOR - 520); ctx.line_to(220, FLOOR - 450); ctx.line_to(90, FLOOR - 450); ctx.fill()
        _rad(ctx, 155, FLOOR - 470, 420, (1, 0.65, 0.35), 0.35)
        dust(ctx, t, rng, L)
    elif name in ("city_rain", "city_dusk"):
        sky(ctx, "rain" if name == "city_rain" else "dusk")
        if name == "city_dusk":
            _rad(ctx, 540, 1000, 300, (1, 0.6, 0.4), 0.7)
        skyline(ctx, random.Random(seed + 3), FLOOR - 60, 300, 700, (0.08, 0.09, 0.14) if name == "city_rain" else (0.25, 0.1, 0.2), 0.3, t, t * 4)
        skyline(ctx, random.Random(seed + 4), FLOOR, 160, 420, (0.03, 0.035, 0.05) if name == "city_rain" else (0.1, 0.04, 0.08), 0.2, t, t * 10)
        floor(ctx, (0.1, 0.12, 0.18) if name == "city_rain" else (0.2, 0.08, 0.1), (0.01, 0.01, 0.02))
        # street lamp with cone
        lx = 820
        _rect(ctx, lx - 6, FLOOR - 620, 12, 620, SIL); _rect(ctx, lx - 70, FLOOR - 620, 76, 10, SIL)
        ctx.set_source_rgb(1, 0.9, 0.7); ctx.arc(lx - 66, FLOOR - 605, 14, 0, math.pi); ctx.fill()
        g = cairo.LinearGradient(0, FLOOR - 600, 0, FLOOR)
        g.add_color_stop_rgba(0, 1, 0.85, 0.6, 0.35); g.add_color_stop_rgba(1, 1, 0.85, 0.6, 0.05)
        ctx.set_source(g); ctx.move_to(lx - 80, FLOOR - 600); ctx.line_to(lx - 52, FLOOR - 600); ctx.line_to(lx + 120, FLOOR); ctx.line_to(lx - 250, FLOOR); ctx.fill()
        _rad(ctx, lx - 66, FLOOR + 40, 260, (1, 0.8, 0.5), 0.25)
    elif name == "park_sunset":
        sky(ctx, "sunset"); _rad(ctx, 540, 930, 420, (1, 0.75, 0.4), 0.9)
        ctx.set_source_rgb(1, 0.88, 0.6); ctx.arc(540, 930, 95, 0, 2 * math.pi); ctx.fill()
        hills(ctx, 1000, 120, 0.004, 0.5, (0.55, 0.2, 0.25))
        hills(ctx, 1120, 90, 0.007, 2.0, (0.25, 0.08, 0.14))
        floor(ctx, (0.08, 0.03, 0.06), (0.02, 0.01, 0.02))
        tree(ctx, 140, FLOOR, 1.6, SIL); tree(ctx, 960, FLOOR, 1.3, SIL)
        birds(ctx, t, random.Random(seed))
        # bench
        _rect(ctx, 610, FLOOR - 110, 300, 18, SIL); _rect(ctx, 620, FLOOR - 92, 14, 92, SIL); _rect(ctx, 886, FLOOR - 92, 14, 92, SIL)
        _rect(ctx, 610, FLOOR - 190, 300, 14, SIL)
    elif name == "beach_sunset":
        sky(ctx, "sunset", 1000); _rad(ctx, 540, 960, 450, (1, 0.7, 0.4), 0.9)
        ctx.set_source_rgb(1, 0.9, 0.65); ctx.arc(540, 980, 110, math.pi, 2 * math.pi); ctx.fill()
        _grad(ctx, 1000, FLOOR, [(0, (0.55, 0.25, 0.3)), (1, (0.2, 0.08, 0.15))]); ctx.rectangle(0, 1000, W, FLOOR - 1000); ctx.fill()
        for i in range(14):  # sun glitter
            y = 1010 + i * 16; w = 160 - i * 6 + 30 * math.sin(t * 2 + i)
            ctx.set_source_rgba(1, 0.85, 0.6, 0.5 - i * 0.03); ctx.rectangle(540 - w / 2, y, w, 4); ctx.fill()
        floor(ctx, (0.12, 0.05, 0.08), (0.02, 0.01, 0.02))
        birds(ctx, t, random.Random(seed + 5))
    elif name == "hospital_night":
        sky(ctx, "night"); stars(ctx, t, random.Random(seed), 30, 900)
        ctx.set_source_rgb(0.9, 0.92, 1); ctx.arc(760, 520, 40, 0, 2 * math.pi); ctx.fill()
        window_frame(ctx, 540, 380, 400, 520)
        light_beam(ctx, 540, 400, 380, 600, L, 0.12)
        floor(ctx, (0.06, 0.08, 0.1), (0.01, 0.01, 0.02))
        # bed + monitor
        _rect(ctx, 280, FLOOR - 170, 560, 120, SIL); _rect(ctx, 280, FLOOR - 300, 30, 300, SIL); _rect(ctx, 820, FLOOR - 220, 30, 220, SIL)
        _rect(ctx, 120, FLOOR - 560, 170, 120, (0.05, 0.08, 0.1)); _rect(ctx, 200, FLOOR - 440, 10, 440, SIL)
        ctx.set_source_rgb(0.4, 1, 0.6); ctx.set_line_width(3); ctx.move_to(130, FLOOR - 500)
        for i in range(30):
            x = 130 + i * 5; ph = (i * 0.3 - t * 3) % 6
            y = FLOOR - 500 - (40 if 2.9 < ph < 3.2 else (-15 if 3.2 < ph < 3.4 else 0))
            ctx.line_to(x, y)
        ctx.stroke()
        _rad(ctx, 205, FLOOR - 500, 220, (0.4, 1, 0.6), 0.12)
    elif name == "space_time":
        sky(ctx, "night", H); stars(ctx, t, random.Random(seed), 160, H)
        cx, cy, r = 540, 760, 330
        _rad(ctx, cx, cy, r * 1.6, (0.5, 0.45, 1), 0.25)
        ctx.set_source_rgba(0.85, 0.85, 1, 0.9); ctx.set_line_width(6); ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.stroke()
        for i in range(60):
            a = i / 60 * 2 * math.pi; r1 = r * (0.86 if i % 5 == 0 else 0.93)
            ctx.set_line_width(5 if i % 5 == 0 else 2)
            ctx.move_to(cx + r1 * math.sin(a), cy - r1 * math.cos(a)); ctx.line_to(cx + r * 0.98 * math.sin(a), cy - r * 0.98 * math.cos(a)); ctx.stroke()
        for fr, L_, wd in ((t / 3, r * 0.5, 12), (t / 0.25, r * 0.8, 6)):
            a = fr * 2 * math.pi; ctx.set_line_width(wd); ctx.move_to(cx, cy); ctx.line_to(cx + L_ * math.sin(a), cy - L_ * math.cos(a)); ctx.stroke()
        # flying calendar pages
        for i in range(8):
            p = (t * 0.4 + i / 8) % 1
            x = 540 + math.sin(i * 2.1) * 420 * p; y = 1200 - p * 1100
            ctx.save(); ctx.translate(x, y); ctx.rotate(p * 4 + i)
            ctx.set_source_rgba(0.95, 0.93, 0.88, 1 - p); ctx.rectangle(-30, -38, 60, 76); ctx.fill()
            ctx.set_source_rgba(0.8, 0.25, 0.25, 1 - p); ctx.rectangle(-30, -38, 60, 16); ctx.fill()
            ctx.restore()
        floor(ctx, (0.05, 0.05, 0.12), (0, 0, 0))
    elif name == "school_stage":
        _rect(ctx, 0, 0, W, FLOOR, (0.05, 0.03, 0.04))
        for i in range(9):  # curtains
            x = i * 130 - 40
            _grad(ctx, 0, FLOOR, [(0, (0.35, 0.05, 0.08)), (1, (0.15, 0.02, 0.04))]); ctx.rectangle(x, 0, 70, FLOOR); ctx.fill()
        _rad(ctx, 540, FLOOR - 200, 420, (1, 0.95, 0.75), 0.6)
        light_beam(ctx, 470, 140, 250, 580, (1, 0.95, 0.8), 0.25)
        floor(ctx, (0.3, 0.2, 0.12), (0.03, 0.02, 0.01))
        # audience chair row (one empty highlighted)
        for i in range(7):
            x = 70 + i * 150; y = FLOOR + 250
            _rect(ctx, x, y - 120, 110, 120, SIL)
    elif name in ("park_day", "garden_day"):
        sky(ctx, "day"); _rad(ctx, 820, 330, 300, (1, 1, 0.9), 0.9)
        ctx.set_source_rgb(1, 1, 0.92); ctx.arc(820, 330, 70, 0, 2 * math.pi); ctx.fill()
        clouds(ctx, t, rng)
        hills(ctx, 1020, 130, 0.004, 0.5, (0.55, 0.78, 0.5))
        hills(ctx, 1130, 80, 0.007, 2.0, (0.42, 0.68, 0.38))
        floor(ctx, (0.36, 0.6, 0.3), (0.16, 0.3, 0.14))
        if name == "park_day":
            tree(ctx, 150, FLOOR, 1.6, (0.22, 0.42, 0.22)); tree(ctx, 960, FLOOR, 1.3, (0.26, 0.48, 0.26))
            _rect(ctx, 610, FLOOR - 110, 300, 18, (0.45, 0.3, 0.2)); _rect(ctx, 620, FLOOR - 92, 14, 92, (0.35, 0.22, 0.15)); _rect(ctx, 886, FLOOR - 92, 14, 92, (0.35, 0.22, 0.15))
        else:
            for i in range(14):   # picket fence + flowers
                _rect(ctx, 20 + i * 76, FLOOR - 150, 30, 150, (0.97, 0.96, 0.92))
            _rect(ctx, 0, FLOOR - 120, W, 14, (0.97, 0.96, 0.92))
            for i in range(30):
                x = (i * 37) % W; y = FLOOR - 10 - (i * 13) % 40
                ctx.set_source_rgb(*[(1, 0.5, 0.55), (1, 0.85, 0.3), (0.95, 0.95, 1)][i % 3]); ctx.arc(x, y, 9, 0, 2 * math.pi); ctx.fill()
        birds(ctx, t, random.Random(seed + 7), (0.25, 0.3, 0.4))
    elif name == "beach_day":
        sky(ctx, "day", 1000); _rad(ctx, 300, 300, 300, (1, 1, 0.9), 0.9)
        ctx.set_source_rgb(1, 1, 0.92); ctx.arc(300, 300, 70, 0, 2 * math.pi); ctx.fill()
        clouds(ctx, t, rng)
        _grad(ctx, 1000, FLOOR, [(0, (0.2, 0.55, 0.8)), (1, (0.35, 0.75, 0.85))]); ctx.rectangle(0, 1000, W, FLOOR - 1000); ctx.fill()
        for i in range(10):
            y = 1010 + i * 22; ctx.set_source_rgba(1, 1, 1, 0.35)
            x0 = (t * 30 + i * 140) % (W + 200) - 200
            ctx.rectangle(x0, y, 120, 3); ctx.fill()
        floor(ctx, (0.95, 0.86, 0.65), (0.78, 0.66, 0.45))
        birds(ctx, t, random.Random(seed + 5), (0.25, 0.3, 0.4))
    elif name == "living_day":
        sky(ctx, "day"); clouds(ctx, t, rng)
        tree(ctx, 760, 980, 1.1, (0.35, 0.6, 0.35))
        window_frame(ctx, 480, 360, 500, 600, (0.93, 0.88, 0.8))
        _rect(ctx, 0, 0, 480, FLOOR, (0.93, 0.88, 0.8))
        light_beam(ctx, 480, 500, 220, 760, (1, 0.97, 0.85), 0.25)
        floor(ctx, (0.75, 0.6, 0.45), (0.5, 0.38, 0.28))
        for fx, fy in ((100, 520), (280, 470)):
            _rect(ctx, fx - 6, fy - 6, 132, 162, (0.55, 0.4, 0.3)); _rect(ctx, fx, fy, 120, 150, (0.85, 0.92, 0.95))
        dust(ctx, t, rng, (1, 1, 0.9))
    else:
        sky(ctx, "night")
        floor(ctx, (0.1, 0.1, 0.1), (0, 0, 0))

def draw_front(ctx, name, t, seed):
    """foreground atmosphere drawn over the silhouettes"""
    rng = random.Random(seed + 99)
    if name == "city_rain":
        ctx.set_line_width(2)
        for i in range(160):
            x = (rng.uniform(0, W + 200) - t * 160) % (W + 200) - 100
            y = (rng.uniform(0, H) + t * rng.uniform(1300, 1700)) % H
            ctx.set_source_rgba(0.75, 0.85, 1, 0.25)
            ctx.move_to(x, y); ctx.line_to(x - 8, y + 34); ctx.stroke()
        for i in range(12):  # splashes
            x = rng.uniform(0, W); ph = (t * 3 + rng.random()) % 1
            ctx.set_source_rgba(0.75, 0.85, 1, 0.4 * (1 - ph)); ctx.set_line_width(2)
            ctx.save(); ctx.translate(x, FLOOR + 20 + rng.uniform(0, 300)); ctx.scale(1, 0.3); ctx.arc(0, 0, 4 + ph * 18, 0, 2 * math.pi); ctx.restore(); ctx.stroke()
    # letterbox-style vignette (soft in daytime sets)
    g = cairo.RadialGradient(W / 2, H * 0.48, H * 0.25, W / 2, H * 0.48, H * 0.7)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.3 if name in DAY_SETS else 0.7)
    ctx.set_source(g); ctx.paint()
