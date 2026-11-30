"""More places for the stage look (owner 2026-11-29 23:26: "every video somewhere else, with something else happening").

Every place is drawn in background space (floor line at stage.GY) with the same TimeGlass light: dark silhouettes with a
light edge, strong glowing light sources, warm then / cold today palettes from stage.pal().
Interiors that used to share one generic room (kitchen, bedroom, hospital) get their own furniture here too.
"""
import math, random
import cairo
import stage as S

W, H, GY = S.W, S.H, S.GY
INK = (0.045, 0.03, 0.05)

OUTDOOR = ["winter_snow", "fairground_night", "train_station", "harbour_sunset", "forest_trail", "farm_day",
           "rooftop_night", "stadium_night", "roadside_sunset", "market_day", "wedding_garden", "orchard_autumn"]
INDOOR = ["birthday_party", "library_day", "cinema_night", "classroom_day", "workshop_evening", "dinner_table",
          "kitchen_morning", "bedroom_dawn", "hospital_night", "story_room", "space_time"]
SETS = OUTDOOR + INDOOR
NEW = [s for s in SETS if s not in ("kitchen_morning", "bedroom_dawn", "hospital_night", "story_room", "space_time")]
DARK = {"fairground_night", "rooftop_night", "stadium_night", "cinema_night"}
LIGHT = {"winter_snow": (0.85, 0.92, 1.0), "fairground_night": (1.0, 0.6, 0.5), "train_station": (1.0, 0.8, 0.55),
         "harbour_sunset": (1.0, 0.6, 0.35), "forest_trail": (1.0, 0.9, 0.6), "farm_day": (1.0, 0.92, 0.7),
         "rooftop_night": (0.8, 0.7, 1.0), "stadium_night": (0.9, 0.95, 1.0), "roadside_sunset": (1.0, 0.55, 0.3),
         "market_day": (1.0, 0.9, 0.7), "wedding_garden": (1.0, 0.85, 0.7), "orchard_autumn": (1.0, 0.7, 0.4),
         "birthday_party": (1.0, 0.8, 0.6), "library_day": (1.0, 0.88, 0.65), "cinema_night": (0.7, 0.8, 1.0),
         "classroom_day": (1.0, 0.92, 0.75), "workshop_evening": (1.0, 0.7, 0.4), "dinner_table": (1.0, 0.78, 0.5), "story_room": (1.0, 0.7, 0.45)}


def sil(ctx, c, a=0.45, w=2.2):
    ctx.set_source_rgb(*INK); ctx.fill_preserve(); S.outline(ctx, c["line"], a, w)


def rect(ctx, x, y, w, h, c, a=0.4, col=INK):
    ctx.rectangle(x, y, w, h); ctx.set_source_rgb(*col); ctx.fill_preserve(); S.outline(ctx, c["line"], a, 2.2)


def wall(ctx, c, k=0.1):
    g = cairo.LinearGradient(0, 0, 0, GY)
    g.add_color_stop_rgb(0, *S.mixc(c["top"], (0, 0, 0), k)); g.add_color_stop_rgb(1, *c["mid"])
    ctx.set_source(g); ctx.paint()


def window(ctx, x, y, w, h, c, t, rng, moon=True):
    g = cairo.LinearGradient(0, y, 0, y + h); g.add_color_stop_rgb(0, *c["top"]); g.add_color_stop_rgb(1, *c["hor"])
    ctx.set_source(g); ctx.rectangle(x, y, w, h); ctx.fill()
    if moon:
        S.glow(ctx, x + w * 0.65, y + h * 0.3, 120, c["sun"], 0.55)
        ctx.set_source_rgb(*S.mixc(c["sun"], (1, 1, 1), 0.5)); ctx.arc(x + w * 0.65, y + h * 0.3, 24, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgb(*S.mixc(c["mid"], (0, 0, 0), 0.5)); ctx.set_line_width(12); ctx.rectangle(x, y, w, h); ctx.stroke()
    ctx.set_line_width(6); ctx.move_to(x + w / 2, y); ctx.line_to(x + w / 2, y + h); ctx.stroke()
    ctx.move_to(x, y + h); ctx.line_to(x + w, y + h); ctx.line_to(x + w + 220, GY); ctx.line_to(x + 100, GY); ctx.close_path()
    ctx.set_source_rgba(*c["sun"], 0.06); ctx.fill()


def pine(ctx, x, c, s=1.0, snow=False):
    for j in range(4):
        y = GY - 60 * s - j * 95 * s; w = (150 - j * 30) * s
        ctx.move_to(x - w, y); ctx.line_to(x, y - 150 * s); ctx.line_to(x + w, y); ctx.close_path(); sil(ctx, c, 0.3)
        if snow:
            ctx.move_to(x - w * 0.55, y - 60 * s); ctx.line_to(x, y - 150 * s); ctx.line_to(x + w * 0.55, y - 60 * s)
            ctx.curve_to(x + w * 0.2, y - 50 * s, x - w * 0.2, y - 70 * s, x - w * 0.55, y - 60 * s)
            ctx.set_source_rgba(0.92, 0.95, 1.0, 0.85); ctx.fill()
    ctx.rectangle(x - 12 * s, GY - 70 * s, 24 * s, 70 * s); ctx.set_source_rgb(*INK); ctx.fill()


def bulbs(ctx, x0, y0, x1, y1, sag, c, t, n=16, cols=None):
    ctx.move_to(x0, y0); ctx.curve_to(x0 + (x1 - x0) * 0.3, y0 + sag, x0 + (x1 - x0) * 0.7, y1 + sag, x1, y1)
    S.outline(ctx, INK, 0.9, 2)
    for i in range(n):
        u = (i + 0.5) / n
        x = (1 - u) ** 3 * x0 + 3 * (1 - u) ** 2 * u * (x0 + (x1 - x0) * 0.3) + 3 * (1 - u) * u ** 2 * (x0 + (x1 - x0) * 0.7) + u ** 3 * x1
        y = (1 - u) ** 3 * y0 + 3 * (1 - u) ** 2 * u * (y0 + sag) + 3 * (1 - u) * u ** 2 * (y1 + sag) + u ** 3 * y1
        col = (cols[i % len(cols)] if cols else c["lamp"])
        f = 0.75 + 0.25 * math.sin(t * 3 + i * 1.7)
        S.glow(ctx, x, y + 8, 34, col, 0.55 * f)
        ctx.set_source_rgb(*col); ctx.arc(x, y + 8, 6, 0, 2 * math.pi); ctx.fill()


PARTY = [(1.0, 0.45, 0.4), (1.0, 0.8, 0.3), (0.45, 0.75, 1.0), (0.6, 0.9, 0.5), (0.95, 0.55, 0.9)]


# ------------------------------------------------------------------ outdoor places
def winter_snow(ctx, t, rng, c):
    S.sky(ctx, c, t, rng, sun=True, stars=True, sun_xy=(780, GY - 520), sun_r=90)
    S.hills(ctx, c, rng, GY - 200, 80, S.mixc((0.85, 0.88, 0.98), c["mid"], 0.55), 0.3)
    S.hills(ctx, c, rng, GY - 100, 50, S.mixc((0.92, 0.94, 1.0), c["mid"], 0.35), 0.3)
    for x, s in ((90, 1.1), (250, 0.8), (960, 1.0)):
        pine(ctx, x, c, s, snow=True)
    hx = 640                                                    # cabin with a warm window
    ctx.move_to(hx - 130, GY - 40); ctx.line_to(hx - 130, GY - 230); ctx.line_to(hx, GY - 330); ctx.line_to(hx + 130, GY - 230); ctx.line_to(hx + 130, GY - 40); ctx.close_path(); sil(ctx, c)
    ctx.move_to(hx - 150, GY - 225); ctx.line_to(hx, GY - 345); ctx.line_to(hx + 150, GY - 225); ctx.set_source_rgba(0.95, 0.97, 1, 0.9); ctx.set_line_width(14); ctx.stroke()
    ctx.set_source_rgb(*c["lamp"]); ctx.rectangle(hx - 40, GY - 200, 80, 70); ctx.fill(); S.glow(ctx, hx, GY - 165, 200, c["lamp"], 0.5)
    for j in range(5):                                          # chimney smoke
        u = (t * 0.25 + j / 5) % 1
        ctx.set_source_rgba(0.9, 0.9, 1, 0.25 * (1 - u)); ctx.arc(hx + 80 + 40 * u + 10 * math.sin(u * 6), GY - 330 - u * 300, 18 + 30 * u, 0, 2 * math.pi); ctx.fill()
    sx = 380                                                    # snowman
    for r, y in ((62, GY - 62), (44, GY - 160), (30, GY - 230)):
        ctx.set_source_rgb(0.93, 0.95, 1.0); ctx.arc(sx, y, r, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgb(1, 0.5, 0.2); ctx.move_to(sx + 6, GY - 232); ctx.line_to(sx + 40, GY - 226); ctx.line_to(sx + 6, GY - 222); ctx.fill()
    ctx.set_source_rgb(0.85, 0.2, 0.25); ctx.rectangle(sx - 40, GY - 200, 80, 14); ctx.fill()


def winter_after(ctx, t, c):
    ctx.set_source_rgba(0.9, 0.93, 1.0, 0.55); ctx.rectangle(-400, GY, W + 800, 90); ctx.fill()
    g = cairo.LinearGradient(0, GY + 60, 0, GY + 300); g.add_color_stop_rgba(0, 0.9, 0.93, 1, 0.3); g.add_color_stop_rgba(1, 0.9, 0.93, 1, 0)
    ctx.set_source(g); ctx.rectangle(-400, GY + 60, W + 800, 240); ctx.fill()


def snowfall(ctx, t, seed=1):
    rr = random.Random(seed)
    for i in range(90):
        x0 = rr.uniform(0, W); sp = rr.uniform(60, 160); r = rr.uniform(2, 6)
        y = (rr.uniform(0, H) + t * sp) % H; x = x0 + 30 * math.sin(t * 0.8 + i)
        ctx.set_source_rgba(1, 1, 1, 0.75 if r > 4 else 0.5); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()


def fairground_night(ctx, t, rng, c):
    S.sky(ctx, c, t, rng, sun=False, stars=True)
    S.hills(ctx, c, rng, GY - 120, 40, S.mixc(c["top"], (0, 0, 0), 0.3), 0.2)
    cx, cy, R = 700, GY - 520, 360                              # ferris wheel
    ctx.set_source_rgb(*INK); ctx.set_line_width(12)
    ctx.move_to(cx - 200, GY); ctx.line_to(cx, cy); ctx.line_to(cx + 200, GY); ctx.stroke()
    rot = t * 0.25
    ctx.set_line_width(5); ctx.arc(cx, cy, R, 0, 2 * math.pi); S.outline(ctx, c["line"], 0.5, 5)
    for i in range(12):
        a = rot + i * math.pi / 6
        ex, ey = cx + R * math.cos(a), cy + R * math.sin(a)
        ctx.move_to(cx, cy); ctx.line_to(ex, ey); S.outline(ctx, c["line"], 0.25, 2)
        col = PARTY[i % len(PARTY)]
        S.glow(ctx, ex, ey, 40, col, 0.6); ctx.set_source_rgb(*col); ctx.arc(ex, ey, 7, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(*INK); ctx.rectangle(ex - 26, ey + 8, 52, 40); ctx.fill()
        ctx.set_source_rgba(*c["lamp"], 0.8); ctx.rectangle(ex - 18, ey + 14, 36, 14); ctx.fill()
    tx = 220                                                    # striped carousel tent
    ctx.move_to(tx - 190, GY - 200); ctx.line_to(tx, GY - 420); ctx.line_to(tx + 190, GY - 200); ctx.close_path(); ctx.set_source_rgb(0.75, 0.2, 0.3); ctx.fill()
    for j in range(5):
        ctx.move_to(tx, GY - 420); ctx.line_to(tx - 190 + j * 95, GY - 200); ctx.line_to(tx - 150 + j * 95, GY - 200); ctx.close_path()
        ctx.set_source_rgba(1, 0.92, 0.85, 0.9); ctx.fill()
    ctx.rectangle(tx - 180, GY - 200, 360, 200); sil(ctx, c, 0.4)
    S.glow(ctx, tx, GY - 100, 260, c["lamp"], 0.45)
    for j in range(3):
        hx = tx - 110 + j * 110; hy = GY - 110 + 20 * math.sin(t * 2.5 + j * 2)
        ctx.set_source_rgb(*S.mixc(c["lamp"], (1, 1, 1), 0.3)); ctx.rectangle(hx - 26, hy - 18, 52, 30); ctx.fill()
        ctx.rectangle(hx - 2, GY - 200, 4, 200); ctx.fill()
    bulbs(ctx, -20, 700, 1100, 720, 110, c, t, 18, PARTY)
    k = int(t / 1.6) % 3; u = (t % 1.6) / 1.6                    # a firework now and then
    if u < 0.75:
        fx, fy = (300, 380, 820)[k], (420, 300, 380)[k]
        col = PARTY[(k * 2) % len(PARTY)]
        for i in range(18):
            a = i / 18 * 2 * math.pi; r = 170 * math.sqrt(u)
            ctx.set_source_rgba(*col, 1 - u / 0.75); ctx.arc(fx + r * math.cos(a), fy + r * math.sin(a) + 40 * u * u, 5, 0, 2 * math.pi); ctx.fill()


def train_station(ctx, t, rng, c):
    wall(ctx, c, 0.05)
    for x in range(-40, W + 80, 240):                           # arched roof windows
        ctx.arc(x + 110, 520, 100, math.pi, 2 * math.pi); ctx.line_to(x + 210, 640); ctx.line_to(x + 10, 640); ctx.close_path()
        ctx.set_source_rgba(*c["hor"], 0.6); ctx.fill()
    for x in range(-40, W + 80, 240):
        rect(ctx, x, 380, 22, GY - 380, c, 0.3)
    S.glow(ctx, 540, 470, 120, c["lamp"], 0.5)                  # station clock
    ctx.set_source_rgb(0.95, 0.92, 0.85); ctx.arc(540, 470, 62, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.arc(540, 470, 62, 0, 2 * math.pi); ctx.stroke()
    for a, L in ((t * 0.2, 40), (t * 2.0, 54)):
        ctx.move_to(540, 470); ctx.line_to(540 + L * math.sin(a), 470 - L * math.cos(a)); ctx.stroke()
    tx = 260 - ((t * 260) % 2600)                               # the train slides through
    for j in range(5):
        x = tx + j * 520
        ctx.rectangle(x, GY - 330, 500, 260); ctx.set_source_rgb(0.08, 0.05, 0.08); ctx.fill_preserve(); S.outline(ctx, c["line"], 0.45, 3)
        for q in range(4):
            ctx.set_source_rgba(*c["lamp"], 0.85); ctx.rectangle(x + 30 + q * 118, GY - 300, 88, 80); ctx.fill()
        ctx.set_source_rgb(*INK)
        for wx in (x + 80, x + 420):
            ctx.arc(wx, GY - 66, 34, 0, 2 * math.pi); ctx.fill()
    rect(ctx, -20, GY - 60, W + 40, 60, c, 0.5, (0.1, 0.06, 0.09))
    ctx.set_source_rgba(1, 0.85, 0.3, 0.8); ctx.rectangle(-20, GY - 64, W + 40, 6); ctx.fill()
    for lx in (200, 880):
        ctx.set_source_rgb(*INK); ctx.rectangle(lx - 3, 640, 6, 140); ctx.fill()
        S.cone(ctx, lx, 780, 60, 380, GY, c["lamp"], 0.12)
        S.glow(ctx, lx, 790, 120, c["lamp"], 0.6)


def harbour_sunset(ctx, t, rng, c):
    S.sky(ctx, c, t, rng, sun=True, stars=False, sun_xy=(420, GY - 230), sun_r=140)
    ctx.set_source_rgb(*S.mixc(c["hor"], c["top"], 0.55)); ctx.rectangle(-200, GY - 220, W + 400, 220); ctx.fill()
    for k in range(40):
        y = GY - 216 + k * 5.4
        ctx.set_source_rgba(*c["sun"], 0.55 * (1 - k / 40)); ctx.rectangle(340 - k * 4 + 9 * math.sin(t * 2 + k), y, 160 + k * 8, 2.4); ctx.fill()
    lx = 930                                                    # lighthouse with a turning beam
    ctx.move_to(lx - 50, GY - 200); ctx.line_to(lx - 30, GY - 620); ctx.line_to(lx + 30, GY - 620); ctx.line_to(lx + 50, GY - 200); ctx.close_path(); sil(ctx, c)
    for y in (GY - 300, GY - 440):
        ctx.set_source_rgba(0.85, 0.25, 0.25, 0.9); ctx.rectangle(lx - 44, y, 88, 40); ctx.fill()
    a = math.sin(t * 0.9)
    ctx.move_to(lx, GY - 660); ctx.line_to(lx - 900, GY - 760 + a * 220); ctx.line_to(lx - 900, GY - 560 + a * 220); ctx.close_path()
    g = cairo.LinearGradient(lx, 0, lx - 900, 0); g.add_color_stop_rgba(0, 1, 0.95, 0.75, 0.45); g.add_color_stop_rgba(1, 1, 0.95, 0.75, 0)
    ctx.set_source(g); ctx.fill()
    S.glow(ctx, lx, GY - 660, 120, (1, 0.95, 0.75), 0.9)
    for j, (bx, sz) in enumerate(((180, 1.0), (640, 0.7))):     # sailing boats bobbing
        by = GY - 200 + 6 * math.sin(t * 1.6 + j * 2); bx += 20 * math.sin(t * 0.3 + j)
        ctx.move_to(bx - 110 * sz, by); ctx.line_to(bx + 110 * sz, by); ctx.line_to(bx + 80 * sz, by + 40 * sz); ctx.line_to(bx - 80 * sz, by + 40 * sz); ctx.close_path(); sil(ctx, c)
        ctx.move_to(bx, by); ctx.line_to(bx, by - 260 * sz); ctx.line_to(bx + 100 * sz, by - 20 * sz); ctx.close_path()
        ctx.set_source_rgba(*S.mixc(c["sun"], (1, 1, 1), 0.4), 0.9); ctx.fill()
    rect(ctx, -20, GY - 70, 640, 22, c, 0.5)                    # wooden pier
    for px in range(0, 620, 90):
        rect(ctx, px, GY - 70, 16, 70, c, 0.3)
    S.birds(ctx, t, c, 6, 380)


def forest_trail(ctx, t, rng, c):
    S.sky(ctx, c, t, rng, sun=True, stars=False, sun_xy=(560, GY - 500), sun_r=110)
    for layer, (n, col, wid) in enumerate(((9, S.mixc(c["mid"], c["top"], 0.4), 40), (6, S.mixc(c["top"], (0, 0, 0), 0.2), 70))):
        for i in range(n):
            x = i * (W / (n - 1)) + rng.uniform(-40, 40)
            if 380 < x < 700 and layer == 1:
                continue
            ctx.rectangle(x - wid / 2, 0, wid, GY); ctx.set_source_rgb(*col); ctx.fill()
            if layer == 1:
                ctx.rectangle(x - wid / 2, 0, wid, GY); S.outline(ctx, c["line"], 0.18, 2)
    for i in range(5):                                          # god rays
        ctx.move_to(480 + i * 40, 0); ctx.line_to(560 + i * 50, 0); ctx.line_to(260 + i * 140, GY); ctx.line_to(160 + i * 140, GY); ctx.close_path()
        ctx.set_source_rgba(*c["sun"], 0.05 + 0.02 * math.sin(t * 0.7 + i)); ctx.fill()
    ctx.move_to(420, GY); ctx.curve_to(500, GY - 120, 560, GY - 200, 545, GY - 260); ctx.line_to(560, GY - 260)
    ctx.curve_to(600, GY - 200, 640, GY - 120, 760, GY); ctx.close_path(); ctx.set_source_rgba(*c["hor"], 0.35); ctx.fill()
    for i in range(22):                                         # fireflies
        x = (i * 137 + 40 * math.sin(t * 0.7 + i)) % W; y = GY - 80 - (i * 71) % 600 + 20 * math.sin(t * 1.1 + i * 2)
        f = 0.5 + 0.5 * math.sin(t * 3 + i * 1.3)
        S.glow(ctx, x, y, 24, (1, 0.95, 0.5), 0.7 * f)
    for mx in (150, 880):
        ctx.set_source_rgb(0.95, 0.4, 0.35); ctx.arc(mx, GY - 30, 26, math.pi, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(0.95, 0.9, 0.85); ctx.rectangle(mx - 7, GY - 30, 14, 30); ctx.fill()


def farm_day(ctx, t, rng, c):
    S.sky(ctx, c, t, rng, sun=True, stars=False, sun_xy=(260, GY - 420), sun_r=120)
    S.hills(ctx, c, rng, GY - 180, 90, S.mixc(c["mid"], (0.4, 0.6, 0.3), 0.25), 0.2)
    bx = 760                                                    # red barn
    ctx.move_to(bx - 190, GY); ctx.line_to(bx - 190, GY - 300); ctx.line_to(bx - 120, GY - 420); ctx.line_to(bx + 120, GY - 420); ctx.line_to(bx + 190, GY - 300); ctx.line_to(bx + 190, GY); ctx.close_path()
    ctx.set_source_rgb(0.55, 0.14, 0.16); ctx.fill_preserve(); S.outline(ctx, c["line"], 0.5, 3)
    ctx.rectangle(bx - 80, GY - 230, 160, 230); ctx.set_source_rgb(0.3, 0.07, 0.09); ctx.fill_preserve(); S.outline(ctx, (1, 0.95, 0.9), 0.7, 5)
    ctx.move_to(bx - 80, GY - 230); ctx.line_to(bx + 80, GY); ctx.move_to(bx + 80, GY - 230); ctx.line_to(bx - 80, GY); S.outline(ctx, (1, 0.95, 0.9), 0.7, 5)
    wx = 300                                                    # windmill
    ctx.move_to(wx - 40, GY); ctx.line_to(wx - 14, GY - 480); ctx.line_to(wx + 14, GY - 480); ctx.line_to(wx + 40, GY); ctx.close_path(); sil(ctx, c)
    for i in range(4):
        a = t * 0.9 + i * math.pi / 2
        ctx.save(); ctx.translate(wx, GY - 480); ctx.rotate(a); ctx.rectangle(-12, 0, 24, 200); ctx.restore(); sil(ctx, c, 0.4)
    S.fence(ctx, -20, 560, c, 110)
    for hx in (520, 1010):
        ctx.save(); ctx.translate(hx, GY - 50); ctx.scale(70, 50); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(0.85, 0.65, 0.3); ctx.fill()
    for i in range(3):                                          # chickens pecking
        x = 140 + i * 90; p = max(0.0, math.sin(t * 3 + i * 2)) ** 4
        ctx.set_source_rgb(0.97, 0.95, 0.9); ctx.save(); ctx.translate(x, GY - 26); ctx.scale(26, 20); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
        ctx.arc(x + 22, GY - 46 + 24 * p, 12, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(0.9, 0.2, 0.2); ctx.arc(x + 22, GY - 58 + 24 * p, 5, 0, 2 * math.pi); ctx.fill()


def rooftop_night(ctx, t, rng, c):
    S.sky(ctx, c, t, rng, sun=True, stars=True, sun_xy=(820, 420), sun_r=70)
    for i in range(-2, 18):                                     # far skyline
        bw = 70 + (i * 37) % 60; bh = 260 + (i * 131) % 520; x = i * 66
        ctx.set_source_rgb(*S.mixc(c["top"], (0, 0, 0), 0.2)); ctx.rectangle(x, GY - 140 - bh, bw, bh); ctx.fill()
        for j in range(int(bh / 46)):
            for q in range(int(bw / 24)):
                if (i * 7 + j * 11 + q * 5) % 6 == 0:
                    ctx.set_source_rgba(*c["lamp"], 0.6); ctx.rectangle(x + 6 + q * 24, GY - 140 - bh + 14 + j * 46, 8, 12); ctx.fill()
    tx = 860                                                    # water tower
    for lx in (tx - 70, tx + 70):
        ctx.move_to(lx, GY - 140); ctx.line_to(tx + (lx - tx) * 0.6, GY - 420); S.outline(ctx, INK, 1, 10)
    rect(ctx, tx - 90, GY - 600, 180, 190, c, 0.45)
    ctx.move_to(tx - 100, GY - 600); ctx.line_to(tx, GY - 680); ctx.line_to(tx + 100, GY - 600); ctx.close_path(); sil(ctx, c)
    rect(ctx, -20, GY - 140, W + 40, 140, c, 0.5, (0.09, 0.05, 0.09))
    bulbs(ctx, -20, 760, 700, 820, 120, c, t, 14)
    for px in (120, 300):
        S.plant(ctx, px, c, t, 0.8)


def stadium_night(ctx, t, rng, c):
    S.sky(ctx, c, t, rng, sun=False, stars=True)
    ctx.move_to(-40, GY - 160); ctx.line_to(-40, GY - 640); ctx.line_to(W + 40, GY - 560); ctx.line_to(W + 40, GY - 160); ctx.close_path()
    ctx.set_source_rgb(*S.mixc(c["top"], (0, 0, 0), 0.3)); ctx.fill()
    rr = random.Random(4)
    for i in range(420):                                        # crowd + camera flashes
        x = rr.uniform(-20, W + 20); y = rr.uniform(GY - 600 + x * 0.07, GY - 180)
        col = PARTY[i % len(PARTY)]
        ctx.set_source_rgba(*S.mixc(col, c["top"], 0.55), 0.9); ctx.arc(x, y, 6, 0, 2 * math.pi); ctx.fill()
        if (i * 7 + int(t * 6)) % 97 == 0:
            S.glow(ctx, x, y, 40, (1, 1, 1), 0.9)
    for fx in (120, 960):                                       # floodlights
        rect(ctx, fx - 8, GY - 980, 16, 820, c, 0.3)
        rect(ctx, fx - 80, GY - 1040, 160, 70, c, 0.3, (0.9, 0.95, 1.0))
        S.glow(ctx, fx, GY - 1005, 260, (0.9, 0.95, 1.0), 0.7)
        ctx.move_to(fx - 70, GY - 970); ctx.line_to(fx + 70, GY - 970); ctx.line_to(540 + (fx - 540) * 0.2 + 300, GY); ctx.line_to(540 + (fx - 540) * 0.2 - 300, GY); ctx.close_path()
        ctx.set_source_rgba(0.9, 0.95, 1.0, 0.07); ctx.fill()
    rect(ctx, 380, 300, 320, 130, c, 0.5)                       # scoreboard
    ctx.select_font_face("sans-serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(80)
    ctx.set_source_rgb(1, 0.75, 0.3); ctx.move_to(440, 395); ctx.show_text("2 : %d" % (1 + int(t / 4) % 2))
    rect(ctx, -20, GY - 170, W + 40, 14, c, 0.5, (0.12, 0.25, 0.14))


def stadium_after(ctx, t, c):
    ctx.set_source_rgba(0.25, 0.6, 0.3, 0.35); ctx.rectangle(-400, GY, W + 800, H - GY); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(5)
    ctx.move_to(-400, GY + 140); ctx.line_to(W + 400, GY + 140); ctx.stroke()
    ctx.save(); ctx.translate(540, GY + 140); ctx.scale(260, 60); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.stroke()


def roadside_sunset(ctx, t, rng, c):
    S.sky(ctx, c, t, rng, sun=True, stars=False, sun_xy=(540, GY - 180), sun_r=170)
    for (x0, w, h) in ((-40, 360, 300), (700, 420, 380)):        # mesas
        ctx.move_to(x0, GY); ctx.line_to(x0 + 40, GY - h); ctx.line_to(x0 + w - 40, GY - h); ctx.line_to(x0 + w, GY); ctx.close_path()
        ctx.set_source_rgb(*S.mixc(c["mid"], c["top"], 0.4)); ctx.fill_preserve(); S.outline(ctx, c["line"], 0.25, 2)
    for i in range(6):                                          # telegraph poles + wire
        x = 60 + i * 200
        rect(ctx, x, GY - 420, 10, 420, c, 0.25); rect(ctx, x - 40, GY - 400, 90, 8, c, 0.25)
        if i < 5:
            ctx.move_to(x + 5, GY - 396); ctx.curve_to(x + 70, GY - 360, x + 140, GY - 360, x + 205, GY - 396); S.outline(ctx, INK, 0.9, 2)
    cx = 760                                                    # old car parked by the road
    ctx.move_to(cx - 210, GY - 30); ctx.line_to(cx - 200, GY - 110); ctx.line_to(cx - 110, GY - 120); ctx.line_to(cx - 60, GY - 190); ctx.line_to(cx + 90, GY - 190)
    ctx.line_to(cx + 150, GY - 120); ctx.line_to(cx + 220, GY - 105); ctx.line_to(cx + 225, GY - 30); ctx.close_path(); sil(ctx, c, 0.55, 3)
    ctx.set_source_rgba(*c["sun"], 0.6); ctx.move_to(cx - 45, GY - 178); ctx.line_to(cx + 80, GY - 178); ctx.line_to(cx + 128, GY - 122); ctx.line_to(cx - 90, GY - 122); ctx.close_path(); ctx.fill()
    for wx in (cx - 120, cx + 140):
        ctx.set_source_rgb(*INK); ctx.arc(wx, GY - 30, 42, 0, 2 * math.pi); ctx.fill()
        ctx.arc(wx, GY - 30, 16, 0, 2 * math.pi); ctx.set_source_rgba(*c["line"], 0.6); ctx.fill()


def road_after(ctx, t, c):
    ctx.set_source_rgba(0.06, 0.04, 0.07, 0.6); ctx.rectangle(-400, GY + 30, W + 800, 140); ctx.fill()
    for i in range(-2, 9):
        x = (i * 200 - (t * 220) % 200)
        ctx.set_source_rgba(1, 0.85, 0.4, 0.8); ctx.rectangle(x, GY + 96, 100, 8); ctx.fill()


def market_day(ctx, t, rng, c):
    S.sky(ctx, c, t, rng, sun=True, stars=False, sun_xy=(860, GY - 600), sun_r=100)
    for i in range(-1, 10):
        x = i * 120; h = 360 + (i * 53) % 200
        ctx.rectangle(x, GY - h, 120, h); ctx.set_source_rgb(*S.mixc(c["mid"], c["top"], 0.35 + 0.1 * (i % 2))); ctx.fill_preserve(); S.outline(ctx, c["line"], 0.15, 2)
        ctx.set_source_rgba(*c["lamp"], 0.55); ctx.rectangle(x + 34, GY - h + 50, 50, 60); ctx.fill()
    for j, sx in enumerate((200, 560, 920)):                    # stalls with striped awnings and fruit
        col = PARTY[j * 2 % len(PARTY)]
        for q in range(6):
            ctx.move_to(sx - 160 + q * 54, GY - 300); ctx.line_to(sx - 106 + q * 54, GY - 300); ctx.line_to(sx - 106 + q * 54, GY - 250)
            ctx.curve_to(sx - 120 + q * 54, GY - 230, sx - 146 + q * 54, GY - 230, sx - 160 + q * 54, GY - 250); ctx.close_path()
            ctx.set_source_rgb(*(col if q % 2 == 0 else (1, 0.95, 0.88))); ctx.fill()
        rect(ctx, sx - 150, GY - 140, 300, 140, c, 0.4)
        rect(ctx, sx - 150, GY - 300, 10, 160, c, 0.3); rect(ctx, sx + 140, GY - 300, 10, 160, c, 0.3)
        for q in range(9):
            fc = ((1, 0.55, 0.2), (0.95, 0.25, 0.25), (0.6, 0.85, 0.3))[(q + j) % 3]
            ctx.set_source_rgb(*fc); ctx.arc(sx - 120 + q * 30, GY - 152 - (q % 2) * 18, 15, 0, 2 * math.pi); ctx.fill()
    bulbs(ctx, -20, 640, 1100, 640, 80, c, t, 16, PARTY)


def wedding_garden(ctx, t, rng, c):
    S.sky(ctx, c, t, rng, sun=True, stars=False, sun_xy=(540, GY - 300), sun_r=150)
    S.hills(ctx, c, rng, GY - 150, 60, S.mixc(c["mid"], c["top"], 0.4), 0.2)
    ax = 540                                                    # flower arch
    ctx.set_line_width(16); ctx.arc(ax, GY - 520, 230, math.pi, 2 * math.pi); S.outline(ctx, INK, 1, 16)
    ctx.move_to(ax - 230, GY - 520); ctx.line_to(ax - 230, GY); ctx.move_to(ax + 230, GY - 520); ctx.line_to(ax + 230, GY); S.outline(ctx, INK, 1, 16)
    for i in range(26):
        a = math.pi + i / 25 * math.pi
        fx, fy = ax + 230 * math.cos(a), GY - 520 + 230 * math.sin(a)
        ctx.set_source_rgb(*((1, 0.85, 0.88), (1, 0.6, 0.7), (1, 0.95, 0.9))[i % 3]); ctx.arc(fx, fy, 20, 0, 2 * math.pi); ctx.fill()
    for side in (-1, 1):                                        # rows of chairs
        for r in range(2):
            for q in range(3):
                x = ax + side * (330 + q * 80) ; y = GY - 20 + r * 40
                rect(ctx, x - 22, y - 90, 44, 12, c, 0.3); rect(ctx, x - 22, y - 160, 8, 150, c, 0.3)
    bulbs(ctx, -20, 520, 1100, 520, 140, c, t, 18)
    for i in range(18):                                         # petals drifting
        x = (i * 97 + t * 40) % W; y = (i * 151 + t * 70) % (GY - 100)
        ctx.set_source_rgba(1, 0.75, 0.82, 0.8); ctx.save(); ctx.translate(x, y); ctx.rotate(t + i); ctx.scale(8, 4); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()


def orchard_autumn(ctx, t, rng, c):
    S.sky(ctx, c, t, rng, sun=True, stars=False, sun_xy=(300, GY - 380), sun_r=130)
    S.hills(ctx, c, rng, GY - 160, 70, S.mixc(c["mid"], (0.6, 0.3, 0.1), 0.25), 0.2)
    for x, s in ((130, 1.0), (500, 0.8), (900, 1.1)):
        ctx.move_to(x - 16 * s, GY); ctx.line_to(x - 10 * s, GY - 300 * s); ctx.line_to(x + 10 * s, GY - 300 * s); ctx.line_to(x + 16 * s, GY); ctx.close_path(); sil(ctx, c)
        for j in range(7):
            ctx.set_source_rgb(*((0.85, 0.35, 0.15), (0.95, 0.6, 0.2), (0.7, 0.25, 0.15))[j % 3])
            ctx.arc(x + math.cos(j * 0.9) * 110 * s, GY - 360 * s + math.sin(j * 1.3) * 70 * s, 90 * s, 0, 2 * math.pi); ctx.fill()
        for j in range(5):
            ctx.set_source_rgb(0.95, 0.2, 0.2); ctx.arc(x + (j - 2) * 50 * s, GY - 330 * s + (j % 2) * 40 * s, 13 * s, 0, 2 * math.pi); ctx.fill()
    rect(ctx, 640, GY - 90, 120, 90, c, 0.4, (0.35, 0.2, 0.1))   # apple basket
    for j in range(5):
        ctx.set_source_rgb(0.95, 0.2, 0.2); ctx.arc(660 + j * 20, GY - 96, 14, 0, 2 * math.pi); ctx.fill()
    for i in range(16):                                         # falling leaves
        x = (i * 131 + 40 * math.sin(t + i)) % W; y = (i * 97 + t * 90) % GY
        ctx.set_source_rgba(*((0.95, 0.55, 0.2), (0.85, 0.3, 0.15))[i % 2], 0.85)
        ctx.save(); ctx.translate(x, y); ctx.rotate(t * 2 + i); ctx.scale(12, 6); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()


# ------------------------------------------------------------------ indoor places
def birthday_party(ctx, t, rng, c):
    wall(ctx, c)
    window(ctx, 120, 500, 260, 320, c, t, rng)
    for row, y0 in enumerate((380, 460)):                       # bunting
        for i in range(12):
            x = -20 + i * 95
            ctx.move_to(x, y0 + 30 * math.sin(i * 0.5)); ctx.line_to(x + 80, y0 + 30 * math.sin((i + 1) * 0.5)); ctx.line_to(x + 40, y0 + 80)
            ctx.close_path(); ctx.set_source_rgb(*PARTY[(i + row) % len(PARTY)]); ctx.fill()
    for i, (bx, by) in enumerate(((760, 620), (860, 560), (950, 660), (700, 720))):   # balloons
        by += 16 * math.sin(t * 1.3 + i)
        col = PARTY[i % len(PARTY)]
        ctx.move_to(bx, by + 70); ctx.curve_to(bx - 20, by + 200, bx + 20, by + 300, bx, GY - 380); S.outline(ctx, c["line"], 0.5, 2)
        ctx.save(); ctx.translate(bx, by); ctx.scale(56, 70); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(*col); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.5); ctx.arc(bx - 18, by - 26, 10, 0, 2 * math.pi); ctx.fill()
    rect(ctx, 600, GY - 380, 420, 380, c, 0.3)                  # gift pile
    for i, (gx, gw, gh) in enumerate(((640, 120, 100), (780, 90, 140), (890, 110, 80))):
        ctx.rectangle(gx, GY - 380 - gh, gw, gh); ctx.set_source_rgb(*PARTY[(i + 2) % len(PARTY)]); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); ctx.rectangle(gx + gw / 2 - 6, GY - 380 - gh, 12, gh); ctx.fill()
    for i in range(40):                                         # confetti
        x = (i * 83 + t * 30) % W; y = (i * 151 + t * 110) % GY
        ctx.set_source_rgb(*PARTY[i % len(PARTY)]); ctx.save(); ctx.translate(x, y); ctx.rotate(t * 3 + i); ctx.rectangle(-6, -3, 12, 6); ctx.restore(); ctx.fill()


def library_day(ctx, t, rng, c):
    wall(ctx, c, 0.2)
    ctx.arc(540, 560, 170, math.pi, 2 * math.pi); ctx.line_to(710, 920); ctx.line_to(370, 920); ctx.close_path()
    g = cairo.LinearGradient(0, 390, 0, 920); g.add_color_stop_rgb(0, *c["top"]); g.add_color_stop_rgb(1, *c["hor"]); ctx.set_source(g); ctx.fill()
    ctx.move_to(370, 920); ctx.line_to(710, 920); ctx.line_to(860, GY); ctx.line_to(260, GY); ctx.close_path(); ctx.set_source_rgba(*c["sun"], 0.08); ctx.fill()
    for x0 in (-20, 760):                                       # tall shelves full of books
        rect(ctx, x0, 260, 340, GY - 260, c, 0.35)
        for r in range(8):
            y = 300 + r * 140
            x = x0 + 16
            while x < x0 + 320:
                bw = rng.uniform(16, 30); bh = rng.uniform(80, 118)
                col = S.mixc(rng.choice(PARTY), c["mid"], 0.45)
                ctx.set_source_rgb(*col); ctx.rectangle(x, y + 120 - bh, bw - 3, bh); ctx.fill(); x += bw
            ctx.set_source_rgba(*c["line"], 0.3); ctx.rectangle(x0, y + 120, 340, 6); ctx.fill()
    rect(ctx, 300, 260, 12, GY - 260, c, 0.3)                    # rolling ladder
    for r in range(10):
        rect(ctx, 300, 300 + r * 110, 60, 8, c, 0.3)
    S.glow(ctx, 640, GY - 330, 200, c["lamp"], 0.6)             # green reading lamp
    ctx.set_source_rgb(0.2, 0.55, 0.35); ctx.move_to(590, GY - 330); ctx.line_to(690, GY - 330); ctx.line_to(670, GY - 370); ctx.line_to(610, GY - 370); ctx.close_path(); ctx.fill()
    for i in range(14):                                         # dust in the light
        x = 420 + (i * 37) % 260 + 10 * math.sin(t * 0.5 + i); y = 700 + (i * 89) % 600 + 14 * math.sin(t * 0.3 + i)
        ctx.set_source_rgba(1, 0.95, 0.8, 0.4); ctx.arc(x, y, 2.5, 0, 2 * math.pi); ctx.fill()


def cinema_night(ctx, t, rng, c):
    ctx.set_source_rgb(0.03, 0.02, 0.05); ctx.paint()
    f = 0.85 + 0.15 * math.sin(t * 13) * math.sin(t * 3.1)      # flickering screen
    scol = (0.7 + 0.3 * math.sin(t * 0.7), 0.75, 0.95)
    ctx.rectangle(120, 260, 840, 460); ctx.set_source_rgba(*scol, 0.95 * f); ctx.fill()
    S.glow(ctx, 540, 490, 700, scol, 0.25 * f)
    ctx.move_to(1000, 140); ctx.line_to(120, 260); ctx.line_to(120, 720); ctx.close_path(); ctx.set_source_rgba(*scol, 0.05); ctx.fill()
    for side in (-1, 1):                                        # red curtains
        x = 0 if side < 0 else W - 120
        ctx.rectangle(x, 200, 120, GY - 200); ctx.set_source_rgb(0.45, 0.06, 0.1); ctx.fill()
        for q in range(4):
            ctx.set_source_rgba(0, 0, 0, 0.25); ctx.rectangle(x + 15 + q * 28, 200, 8, GY - 200); ctx.fill()
    for r in range(3):                                          # rows of seats with heads
        y = GY - 300 + r * 110
        for q in range(9):
            x = 80 + q * 115 + (r % 2) * 50
            ctx.set_source_rgb(0.18, 0.04, 0.08); ctx.rectangle(x - 46, y, 92, 120); ctx.fill()
            if (q * 3 + r) % 4 != 0:
                ctx.set_source_rgb(*INK); ctx.arc(x, y - 30, 34, 0, 2 * math.pi); ctx.fill()
                ctx.arc(x, y - 30, 34, math.pi * 1.1, math.pi * 1.9); S.outline(ctx, scol, 0.4 * f, 3)


def classroom_day(ctx, t, rng, c):
    wall(ctx, c)
    rect(ctx, 200, 420, 680, 360, c, 0.4, (0.12, 0.25, 0.18))   # blackboard with a drawing
    ctx.set_source_rgba(1, 1, 1, 0.75); ctx.set_line_width(5)
    ctx.move_to(260, 700); ctx.line_to(380, 520); ctx.line_to(500, 700); ctx.close_path(); ctx.stroke()
    ctx.arc(640, 560, 50, 0, 2 * math.pi); ctx.stroke()
    ctx.select_font_face("sans-serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(64)
    ctx.move_to(560, 720); ctx.show_text("1 + 1 = 2")
    window(ctx, 920, 460, 150, 300, c, t, rng, moon=False)
    S.wall_clock(ctx, 540, 330, c, t)
    for r in range(2):                                          # little desks
        for q in range(3):
            x = 180 + q * 360; y = GY - 170 + r * 90
            rect(ctx, x - 90, y, 180, 14, c, 0.4); rect(ctx, x - 80, y + 14, 10, 160, c, 0.2); rect(ctx, x + 70, y + 14, 10, 160, c, 0.2)
    S.glow(ctx, 540, 600, 500, c["sun"], 0.12)


def workshop_evening(ctx, t, rng, c):
    wall(ctx, c, 0.25)
    rect(ctx, 80, 380, 920, 380, c, 0.3, (0.12, 0.08, 0.08))    # pegboard with tools
    for i in range(9):
        x = 130 + i * 100
        ctx.set_source_rgb(*S.mixc(c["line"], (0.5, 0.5, 0.5), 0.4))
        if i % 3 == 0:
            ctx.rectangle(x - 6, 430, 12, 180); ctx.fill(); ctx.rectangle(x - 30, 430, 60, 34); ctx.fill()
        elif i % 3 == 1:
            ctx.arc(x, 520, 40, 0, 2 * math.pi); ctx.set_line_width(10); ctx.stroke()
        else:
            ctx.move_to(x, 430); ctx.line_to(x + 16, 640); ctx.line_to(x - 16, 640); ctx.close_path(); ctx.fill()
    rect(ctx, 60, GY - 330, 960, 40, c, 0.5, (0.3, 0.18, 0.1))  # workbench with a half-built birdhouse
    for lx in (90, 960):
        rect(ctx, lx, GY - 290, 24, 290, c, 0.3)
    bx = 640
    ctx.move_to(bx - 70, GY - 330); ctx.line_to(bx - 70, GY - 460); ctx.line_to(bx, GY - 520); ctx.line_to(bx + 70, GY - 460); ctx.line_to(bx + 70, GY - 330); ctx.close_path()
    ctx.set_source_rgb(0.75, 0.5, 0.28); ctx.fill_preserve(); S.outline(ctx, c["line"], 0.5, 2.5)
    ctx.set_source_rgb(*INK); ctx.arc(bx, GY - 420, 22, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgb(*INK); ctx.rectangle(538, 0, 4, 250); ctx.fill()     # hanging bulb
    S.glow(ctx, 540, 270, 340, c["lamp"], 0.7)
    S.cone(ctx, 540, 280, 80, 900, GY, c["lamp"], 0.1)
    ctx.set_source_rgb(1, 0.92, 0.7); ctx.arc(540, 270, 22, 0, 2 * math.pi); ctx.fill()
    for i in range(10):                                         # sawdust in the light
        x = 360 + (i * 53) % 360 + 8 * math.sin(t + i); y = 500 + (i * 97) % 700 - (t * 20 + i * 30) % 300
        ctx.set_source_rgba(1, 0.85, 0.6, 0.5); ctx.arc(x, y, 3, 0, 2 * math.pi); ctx.fill()


def dinner_table(ctx, t, rng, c):
    wall(ctx, c)
    window(ctx, 380, 420, 320, 340, c, t, rng)
    ctx.set_source_rgb(*INK); ctx.rectangle(538, 0, 4, 300); ctx.fill()     # chandelier
    ctx.move_to(440, 300); ctx.line_to(640, 300); ctx.line_to(600, 250); ctx.line_to(480, 250); ctx.close_path(); sil(ctx, c, 0.5)
    S.glow(ctx, 540, 320, 420, c["lamp"], 0.6)
    S.cone(ctx, 540, 300, 200, 1000, GY, c["lamp"], 0.09)
    for i, fx in enumerate((130, 920)):                         # family photos
        rect(ctx, fx - 70, 520, 140, 110, c, 0.5, (0.15, 0.08, 0.1))
        ctx.set_source_rgba(*c["lamp"], 0.5); ctx.arc(fx - 20, 580, 18, 0, 2 * math.pi); ctx.fill(); ctx.arc(fx + 25, 590, 14, 0, 2 * math.pi); ctx.fill()
    rect(ctx, 80, GY - 300, 920, 26, c, 0.5, (0.95, 0.92, 0.86))   # long table, white cloth
    ctx.move_to(80, GY - 274); ctx.line_to(1000, GY - 274); ctx.line_to(1000, GY - 200); ctx.curve_to(700, GY - 180, 380, GY - 180, 80, GY - 200); ctx.close_path()
    ctx.set_source_rgba(0.95, 0.92, 0.86, 0.9); ctx.fill()
    ctx.set_source_rgb(0.45, 0.25, 0.15); ctx.save(); ctx.translate(540, GY - 330); ctx.scale(110, 40); ctx.arc(0, 0, 1, math.pi, 2 * math.pi); ctx.restore(); ctx.fill()
    for j in range(4):                                          # steam from the roast
        u = (t * 0.4 + j / 4) % 1
        ctx.set_source_rgba(1, 1, 1, 0.35 * (1 - u)); ctx.set_line_width(5)
        ctx.move_to(500 + j * 26 + 10 * math.sin(u * 6 + j), GY - 370 - u * 200); ctx.line_to(500 + j * 26 + 10 * math.sin(u * 6 + j + 1), GY - 400 - u * 200); ctx.stroke()
    for px in (220, 360, 720, 860):
        ctx.set_source_rgb(0.97, 0.97, 1); ctx.save(); ctx.translate(px, GY - 304); ctx.scale(46, 10); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    for k, x in enumerate((300, 780)):
        ctx.set_source_rgb(0.95, 0.93, 0.9); ctx.rectangle(x - 6, GY - 380, 12, 76); ctx.fill()
        S.glow(ctx, x, GY - 392, 60, (1, 0.8, 0.4), 0.7); ctx.set_source_rgb(1, 0.9, 0.5); ctx.arc(x, GY - 390, 7, 0, 2 * math.pi); ctx.fill()


def kitchen_morning(ctx, t, rng, c):
    wall(ctx, c)
    window(ctx, 380, 430, 320, 300, c, t, rng, moon=False)
    S.glow(ctx, 600, 520, 200, c["sun"], 0.5)
    for x in range(-20, W, 180):                                # upper cupboards
        if 360 < x < 720: continue
        rect(ctx, x, 360, 170, 220, c, 0.3, S.mixc(c["mid"], (0, 0, 0), 0.4))
        ctx.set_source_rgba(*c["line"], 0.5); ctx.arc(x + 150, 470, 5, 0, 2 * math.pi); ctx.fill()
    rect(ctx, -20, GY - 330, W + 40, 30, c, 0.5, (0.85, 0.8, 0.72))    # counter
    rect(ctx, -20, GY - 300, W + 40, 300, c, 0.25, S.mixc(c["mid"], (0, 0, 0), 0.55))
    for i, (px, ph) in enumerate(((160, 120), (240, 90), (320, 140))):   # hanging pots
        ctx.set_source_rgb(*INK); ctx.rectangle(px - 2, 600, 4, 60); ctx.fill()
        ctx.arc(px, 660 + ph / 2, ph / 2, 0, 2 * math.pi); S.outline(ctx, c["line"], 0.5, 2); ctx.arc(px, 660 + ph / 2, ph / 2, 0, 2 * math.pi); ctx.set_source_rgb(*INK); ctx.fill()
    sx = 860                                                    # stove with a steaming kettle
    ctx.set_source_rgb(*INK); ctx.save(); ctx.translate(sx, GY - 380); ctx.scale(70, 50); ctx.arc(0, 0, 1, math.pi, 2 * math.pi); ctx.restore(); ctx.fill()
    S.glow(ctx, sx, GY - 330, 100, (1, 0.45, 0.2), 0.5)
    for j in range(4):
        u = (t * 0.5 + j / 4) % 1
        ctx.set_source_rgba(1, 1, 1, 0.4 * (1 - u)); ctx.arc(sx + 60 + 30 * u + 8 * math.sin(u * 7), GY - 420 - u * 260, 10 + 24 * u, 0, 2 * math.pi); ctx.fill()
    for x in (560, 640, 720):                                   # jars on the counter
        rect(ctx, x - 22, GY - 400, 44, 70, c, 0.5, S.mixc(c["lamp"], (0, 0, 0), 0.4))


def bedroom_dawn(ctx, t, rng, c):
    wall(ctx, c)
    window(ctx, 600, 420, 300, 380, c, t, rng, moon=False)
    for side in (-1, 1):                                        # curtains moving a little
        x = 600 if side < 0 else 900
        ctx.move_to(x, 400); ctx.curve_to(x + side * 60, 600 + 20 * math.sin(t), x + side * 30, 760, x + side * 90, 820)
        ctx.line_to(x + side * 140, 820); ctx.line_to(x + side * 140, 400); ctx.close_path(); ctx.set_source_rgba(*S.mixc(c["hor"], (1, 1, 1), 0.3), 0.8); ctx.fill()
    S.glow(ctx, 750, 600, 300, c["sun"], 0.4)
    rect(ctx, 40, GY - 260, 520, 120, c, 0.4)                   # bed
    rect(ctx, 40, GY - 460, 40, 460, c, 0.4)
    ctx.move_to(80, GY - 260); ctx.curve_to(220, GY - 330, 420, GY - 300, 560, GY - 260); ctx.line_to(560, GY - 180); ctx.line_to(80, GY - 180); ctx.close_path()
    ctx.set_source_rgb(*S.mixc(c["lamp"], (0.3, 0.3, 0.6), 0.5)); ctx.fill()
    ctx.set_source_rgb(0.95, 0.93, 0.9); ctx.save(); ctx.translate(150, GY - 290); ctx.scale(60, 26); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    rect(ctx, 600, GY - 220, 120, 220, c, 0.4)                  # nightstand + lamp + alarm clock
    ctx.move_to(620, GY - 320); ctx.line_to(700, GY - 320); ctx.line_to(685, GY - 370); ctx.line_to(635, GY - 370); ctx.close_path(); ctx.set_source_rgb(*c["lamp"]); ctx.fill()
    S.glow(ctx, 660, GY - 330, 160, c["lamp"], 0.5); ctx.set_source_rgb(*INK); ctx.rectangle(657, GY - 320, 6, 100); ctx.fill()


def hospital_night(ctx, t, rng, c):
    wall(ctx, c, 0.2)
    window(ctx, 120, 420, 280, 360, c, t, rng)
    rect(ctx, 460, GY - 300, 520, 60, c, 0.5, (0.85, 0.88, 0.92))   # bed
    rect(ctx, 460, GY - 460, 24, 460, c, 0.3); rect(ctx, 956, GY - 360, 24, 360, c, 0.3)
    rect(ctx, 820, 520, 200, 140, c, 0.5)                       # monitor with a heartbeat
    ctx.set_source_rgba(0.4, 1, 0.6, 0.9); ctx.set_line_width(4)
    off = (t * 120) % 200
    for i in range(40):
        x = 830 + i * 4.5; u = ((i * 4.5 + off) % 200) / 200
        y = 590 - (40 if 0.45 < u < 0.5 else -20 if 0.5 < u < 0.55 else 0)
        (ctx.move_to if i == 0 else ctx.line_to)(x, y)
    ctx.stroke(); S.glow(ctx, 920, 590, 160, (0.4, 1, 0.6), 0.25)
    for k, x in enumerate((640, 720, 800)):                     # flowers from the family
        ctx.set_source_rgb(*PARTY[k]); ctx.arc(x, GY - 360, 18, 0, 2 * math.pi); ctx.fill()


def story_room(ctx, t, rng, c):
    """Grandpa's storytelling room (the face of the channel): big window onto the purple-orange sunset valley,
    a warm fireplace, family photos, a rug. Clean, cosy, few objects (owner 2026-11-30)."""
    wall(ctx, c, 0.18)
    # soft wainscot line
    ctx.set_source_rgba(*c["line"], 0.12); ctx.rectangle(0, GY - 300, W, 4); ctx.fill()
    # big window (centre-left) with the brand sunset valley
    x, y, w, h = 90, 300, 560, 700
    ctx.save(); ctx.rectangle(x, y, w, h); ctx.clip()
    g = cairo.LinearGradient(0, y, 0, y + h)
    g.add_color_stop_rgb(0, 0.20, 0.10, 0.32); g.add_color_stop_rgb(0.55, 0.85, 0.42, 0.38); g.add_color_stop_rgb(1, 1.0, 0.72, 0.42)
    ctx.set_source(g); ctx.paint()
    for i in range(30):
        sx, sy = x + rng.uniform(0, w), y + rng.uniform(0, h * 0.35)
        ctx.set_source_rgba(1, 0.95, 0.9, 0.3 + 0.4 * abs(math.sin(t * 0.8 + i))); ctx.arc(sx, sy, 1.6, 0, 2 * math.pi); ctx.fill()
    S.glow(ctx, x + w * 0.62, y + h * 0.72, 380, (1, 0.75, 0.45), 0.55)
    ctx.set_source_rgb(1, 0.88, 0.62); ctx.arc(x + w * 0.62, y + h * 0.74, 78, 0, 2 * math.pi); ctx.fill()
    for k, (yy, amp, col) in enumerate(((y + h * 0.74, 60, (0.62, 0.30, 0.42)), (y + h * 0.84, 50, (0.42, 0.18, 0.32)), (y + h * 0.93, 40, (0.22, 0.09, 0.18)))):
        ctx.move_to(x - 20, y + h + 20)
        xx = x - 20
        while xx <= x + w + 40:
            ctx.line_to(xx, yy - amp * (0.5 + 0.5 * math.sin(xx / (120 + 40 * k) + k * 1.7))); xx += 20
        ctx.line_to(x + w + 40, y + h + 20); ctx.close_path(); ctx.set_source_rgb(*col); ctx.fill()
    ctx.restore()
    frame = S.mixc(c["mid"], (0, 0, 0), 0.6)
    ctx.set_source_rgb(*frame); ctx.set_line_width(18); ctx.rectangle(x, y, w, h); ctx.stroke()
    ctx.set_line_width(9); ctx.move_to(x + w / 2, y); ctx.line_to(x + w / 2, y + h); ctx.stroke()
    ctx.move_to(x, y + h * 0.45); ctx.line_to(x + w, y + h * 0.45); ctx.stroke()
    rect(ctx, x - 30, y + h, w + 60, 22, c, 0.4)                    # sill
    # light from the window onto the floor
    ctx.move_to(x, y + h); ctx.line_to(x + w, y + h); ctx.line_to(x + w + 260, GY); ctx.line_to(x + 120, GY); ctx.close_path()
    ctx.set_source_rgba(1, 0.7, 0.45, 0.07); ctx.fill()
    # curtains
    for cx0, sgn in ((x - 70, 1), (x + w + 10, -1)):
        ctx.move_to(cx0, y - 60); ctx.curve_to(cx0 + 30, y + 300, cx0 - 10 * sgn, y + 600, cx0 + 20, y + h + 60)
        ctx.line_to(cx0 + 70, y + h + 60); ctx.curve_to(cx0 + 60, y + 500, cx0 + 80, y + 200, cx0 + 60, y - 60); ctx.close_path()
        ctx.set_source_rgb(*S.mixc(c["mid"], (0.25, 0.05, 0.1), 0.5)); ctx.fill_preserve(); S.outline(ctx, c["line"], 0.25, 2)
    rect(ctx, x - 100, y - 74, w + 200, 14, c, 0.4)                 # rod
    S.hourglass(ctx, x + w - 64, y + h, 0.7, 0.55)                     # the TimeGlass sign on the sill
    # fireplace on the right, fire flickers
    fx = 900
    rect(ctx, fx - 150, GY - 420, 300, 420, c, 0.35, (0.14, 0.08, 0.09))
    rect(ctx, fx - 180, GY - 440, 360, 30, c, 0.5, (0.22, 0.12, 0.12))
    ctx.set_source_rgb(0.02, 0.01, 0.02); ctx.move_to(fx - 95, GY); ctx.line_to(fx - 95, GY - 200); ctx.curve_to(fx - 95, GY - 290, fx + 95, GY - 290, fx + 95, GY - 200); ctx.line_to(fx + 95, GY); ctx.close_path(); ctx.fill()
    fl = 0.85 + 0.15 * math.sin(t * 9) * math.sin(t * 5.3)
    S.glow(ctx, fx, GY - 80, 520, (1, 0.55, 0.2), 0.42 * fl)
    S.glow(ctx, fx, GY - 70, 140, (1, 0.8, 0.4), 0.8 * fl)
    for i, (dx, hh) in enumerate(((-40, 110), (0, 150), (40, 100), (-15, 80), (20, 90))):
        h2 = hh * (0.8 + 0.25 * math.sin(t * (6 + i) + i * 2))
        ctx.move_to(fx + dx - 22, GY - 30); ctx.curve_to(fx + dx - 26, GY - 30 - h2 * 0.5, fx + dx + 4 * math.sin(t * 7 + i), GY - 30 - h2 * 0.8, fx + dx, GY - 30 - h2)
        ctx.curve_to(fx + dx + 8, GY - 30 - h2 * 0.6, fx + dx + 26, GY - 30 - h2 * 0.4, fx + dx + 22, GY - 30); ctx.close_path()
        ctx.set_source_rgba(1, 0.55 + 0.1 * (i % 2), 0.18, 0.85); ctx.fill()
    ctx.set_source_rgb(*INK); ctx.rectangle(fx - 70, GY - 34, 140, 22); ctx.fill()          # logs
    # photos on the mantel + clock
    for i, (px, pw, ph) in enumerate(((fx - 120, 60, 76), (fx - 40, 70, 56), (fx + 60, 56, 70))):
        rect(ctx, px, GY - 440 - ph, pw, ph, c, 0.6, (0.2, 0.12, 0.12))
        ctx.set_source_rgba(1, 0.8, 0.6, 0.18); ctx.rectangle(px + 6, GY - 434 - ph, pw - 12, ph - 12); ctx.fill()
    # rug in front of the fire
    ctx.save(); ctx.translate(640, GY + 40); ctx.scale(420, 46)
    ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(0.55, 0.18, 0.22, 0.55); ctx.fill()


def space_time(ctx, t, rng, c):
    """the 'time flies' shot (owner 2026-11-30: clean, very beautiful): a huge golden clock glowing in a deep
    starry sky, hands racing with soft motion trails, calendar pages drifting up past it in parallax."""
    g = cairo.LinearGradient(0, 0, 0, GY)
    g.add_color_stop_rgb(0, 0.04, 0.03, 0.12); g.add_color_stop_rgb(0.6, 0.12, 0.06, 0.24); g.add_color_stop_rgb(1, 0.42, 0.16, 0.30)
    ctx.set_source(g); ctx.paint()
    for i in range(170):
        x, y = rng.uniform(0, W), rng.uniform(0, GY * 0.9)
        a = 0.15 + 0.6 * abs(math.sin(t * rng.uniform(0.5, 2.0) + i))
        ctx.set_source_rgba(1, 0.95, 0.88, a * (1 - y / GY * 0.6)); ctx.arc(x, y, rng.uniform(0.7, 2.0), 0, 2 * math.pi); ctx.fill()
    cx, cy, r = 540, 820, 330
    gold = (1.0, 0.78, 0.42)
    S.glow(ctx, cx, cy, r * 2.2, (0.9, 0.5, 0.6), 0.22)
    S.glow(ctx, cx, cy, r * 1.35, gold, 0.35)
    # slow-turning outer ring of light
    for k in range(3):
        ctx.set_source_rgba(*gold, 0.10 + 0.05 * k); ctx.set_line_width(2)
        ctx.arc(cx, cy, r * (1.12 + 0.07 * k), t * (0.2 + 0.1 * k), t * (0.2 + 0.1 * k) + math.pi * (1.2 - 0.25 * k)); ctx.stroke()
    # glossy face
    fg = cairo.RadialGradient(cx - r * 0.3, cy - r * 0.35, r * 0.1, cx, cy, r)
    fg.add_color_stop_rgb(0, 0.26, 0.16, 0.30); fg.add_color_stop_rgb(0.7, 0.10, 0.06, 0.16); fg.add_color_stop_rgb(1, 0.05, 0.03, 0.09)
    ctx.set_source(fg); ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(*gold, 0.95); ctx.set_line_width(14); ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.stroke()
    ctx.set_source_rgba(1, 0.92, 0.7, 0.5); ctx.set_line_width(3); ctx.arc(cx, cy, r - 22, 0, 2 * math.pi); ctx.stroke()
    for i in range(60):
        a = i / 60 * 2 * math.pi; big = i % 5 == 0
        r0, r1 = r * (0.80 if big else 0.88), r * 0.93
        ctx.set_source_rgba(1, 0.9, 0.7, 0.95 if big else 0.45); ctx.set_line_width(9 if big else 3)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(cx + r0 * math.sin(a), cy - r0 * math.cos(a)); ctx.line_to(cx + r1 * math.sin(a), cy - r1 * math.cos(a)); ctx.stroke()
    ctx.select_font_face("Inter Display Black", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(54)
    for n, a in (("12", 0), ("3", 0.25), ("6", 0.5), ("9", 0.75)):
        e = ctx.text_extents(n); rr = r * 0.66
        ctx.move_to(cx + rr * math.sin(a * 2 * math.pi) - e.x_advance / 2, cy - rr * math.cos(a * 2 * math.pi) + e.height / 2)
        ctx.set_source_rgba(1, 0.9, 0.72, 0.9); ctx.show_text(n)
    # racing hands with motion trails
    for speed, L, wd in ((1 / 3.0, r * 0.52, 16), (1 / 0.35, r * 0.78, 8)):
        for j in range(7, -1, -1):
            a = (t - j * 0.012 / speed * 3) * speed * 2 * math.pi
            ctx.set_source_rgba(1, 0.86, 0.55, 1.0 if j == 0 else 0.10 * (1 - j / 8)); ctx.set_line_width(wd)
            ctx.move_to(cx - 0.12 * L * math.sin(a), cy + 0.12 * L * math.cos(a)); ctx.line_to(cx + L * math.sin(a), cy - L * math.cos(a)); ctx.stroke()
    ctx.set_source_rgb(1, 0.9, 0.7); ctx.arc(cx, cy, 20, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgb(0.3, 0.15, 0.2); ctx.arc(cx, cy, 8, 0, 2 * math.pi); ctx.fill()
    # gold dust spiralling into the clock
    for i in range(40):
        p = (t * 0.25 + i / 40) % 1
        a = i * 2.4 + p * 5
        rr = r * (1.6 - 1.1 * p)
        ctx.set_source_rgba(1, 0.85, 0.5, 0.6 * math.sin(p * math.pi)); ctx.arc(cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.9, 2.5, 0, 2 * math.pi); ctx.fill()
    # calendar pages drifting up (behind the figures, in front of the clock)
    for i in range(9):
        p = (t * 0.22 + i / 9) % 1
        x = 540 + math.sin(i * 2.3) * (300 + 160 * (i % 3)) + 40 * math.sin(t + i)
        y = GY - 80 - p * (GY - 40)
        sc = 0.7 + 0.25 * (i % 3)
        ctx.save(); ctx.translate(x, y); ctx.rotate(math.sin(t * 1.3 + i) * 0.5 + i); ctx.scale(sc, sc)
        al = math.sin(p * math.pi)
        S.glow(ctx, 0, 0, 70, gold, 0.18 * al)
        ctx.set_source_rgba(0.98, 0.95, 0.9, 0.9 * al); S_round(ctx, -34, -42, 68, 84, 6); ctx.fill()
        ctx.set_source_rgba(0.85, 0.3, 0.32, 0.9 * al); ctx.rectangle(-34, -42, 68, 18); ctx.fill()
        ctx.set_source_rgba(0.3, 0.2, 0.25, 0.8 * al); ctx.set_font_size(30)
        d = str((i * 7) % 28 + 1); e = ctx.text_extents(d); ctx.move_to(-e.x_advance / 2, 26); ctx.show_text(d)
        ctx.restore()


def S_round(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); ctx.close_path()


FUNCS = {n: globals()[n] for n in SETS}
AFTER = {"winter_snow": winter_after, "stadium_night": stadium_after, "roadside_sunset": road_after}
FRONT = {"winter_snow": snowfall}


# each place gets its own colour mood (mixed into the then/today palette), so no two places look alike
TINT = {"winter_snow": ((0.10, 0.16, 0.32), (0.30, 0.40, 0.62), (0.85, 0.75, 0.80), 0.55),
        "forest_trail": ((0.04, 0.12, 0.10), (0.12, 0.30, 0.22), (0.85, 0.75, 0.40), 0.5),
        "farm_day": ((0.20, 0.35, 0.60), (0.45, 0.60, 0.75), (1.0, 0.80, 0.50), 0.5),
        "harbour_sunset": ((0.12, 0.10, 0.30), (0.55, 0.25, 0.30), (1.0, 0.55, 0.25), 0.4),
        "market_day": ((0.25, 0.30, 0.55), (0.55, 0.45, 0.55), (1.0, 0.80, 0.55), 0.45),
        "orchard_autumn": ((0.25, 0.10, 0.08), (0.55, 0.25, 0.12), (1.0, 0.62, 0.25), 0.5),
        "wedding_garden": ((0.30, 0.15, 0.30), (0.75, 0.45, 0.50), (1.0, 0.80, 0.65), 0.45),
        "roadside_sunset": ((0.20, 0.06, 0.12), (0.65, 0.25, 0.20), (1.0, 0.55, 0.20), 0.45),
        "stadium_night": ((0.02, 0.05, 0.12), (0.06, 0.12, 0.22), (0.20, 0.30, 0.40), 0.5),
        "fairground_night": ((0.06, 0.02, 0.12), (0.18, 0.06, 0.25), (0.45, 0.15, 0.40), 0.4),
        "train_station": ((0.12, 0.08, 0.06), (0.35, 0.22, 0.14), (0.85, 0.55, 0.30), 0.5),
        "kitchen_morning": ((0.30, 0.22, 0.12), (0.55, 0.42, 0.25), (1.0, 0.85, 0.55), 0.55),
        "library_day": ((0.10, 0.12, 0.08), (0.26, 0.24, 0.14), (0.95, 0.80, 0.50), 0.55),
        "classroom_day": ((0.12, 0.22, 0.24), (0.30, 0.45, 0.42), (0.95, 0.85, 0.65), 0.55),
        "workshop_evening": ((0.12, 0.06, 0.03), (0.30, 0.17, 0.09), (0.90, 0.55, 0.25), 0.55),
        "hospital_night": ((0.06, 0.10, 0.16), (0.18, 0.26, 0.34), (0.50, 0.65, 0.80), 0.55),
        "bedroom_dawn": ((0.10, 0.10, 0.25), (0.30, 0.28, 0.50), (1.0, 0.70, 0.55), 0.5),
        "dinner_table": ((0.18, 0.04, 0.06), (0.42, 0.12, 0.14), (1.0, 0.65, 0.35), 0.5),
        "birthday_party": ((0.25, 0.10, 0.25), (0.60, 0.30, 0.45), (1.0, 0.75, 0.60), 0.45),
        "story_room": ((0.10, 0.05, 0.12), (0.30, 0.14, 0.20), (1.0, 0.65, 0.40), 0.6)}


def tinted(name, c):
    if name not in TINT:
        return c
    top, mid, hor, k = TINT[name]
    k *= 0.75 if c.get("warm", 1) < 0.8 else 1.0           # 'today' keeps more of its cold, dark look
    c2 = dict(c)
    c2["top"] = S.mixc(c["top"], top, k); c2["mid"] = S.mixc(c["mid"], mid, k); c2["hor"] = S.mixc(c["hor"], hor, k)
    c2["floor"] = S.mixc(c["floor"], S.mixc(mid, (0, 0, 0), 0.6), k * 0.6)
    return c2


def draw(ctx, name, t, rng, c):
    FUNCS[name](ctx, t, rng, c)


def after_floor(ctx, name, t, c):
    if name in AFTER:
        AFTER[name](ctx, t, c)


def front(ctx, name, t):
    if name in FRONT:
        FRONT[name](ctx, t)
