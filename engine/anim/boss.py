"""anim.boss: Grandpa's OFFICE (owner 2026-12-21) - the place he tells every story from, drawn after the channel's
profile picture: an old-money study at night. Dark wood panelling, leather-bound books, a brass lamp with a
silk shade, a globe, a bronze lion, an oil painting in a gold frame, a tall rainy window on the city, a red
chesterfield wingback, a polished mahogany desk with a crystal decanter, a cut-glass tumbler of whisky and a
heavy ashtray. Grandpa sits FRONT-ON in the chair, like the profile picture: flat cap, black sunglasses, white
beard, pinstripe three-piece suit, black tie, pocket square, gold watch chain, big gold watch, cigar.

The set draws Grandpa itself (the side-view rig is not used here). It reads his timeline from the grandpa actor
of the shot (film.Shot hides that actor): talk (mouth from the voice), talk beats (nods, leans, brows), faces,
puffs, gestures (point / wave_off / open / lean_in / count), coughs. So any den or bar shot with Grandpa in it
becomes an office shot by itself (film.to_office) and the cameras are re-framed for the office (auto_camera).

Set options ("set": {"name": "office_boss", ...}): "money": true (stacks of cash + gold coins on the desk),
"phone": true + "ring" (a black rotary phone on the desk), "lamp_out"/"lamp_off"/"lamp_on", "rain" 0..1 on the
window, "fire" (the fireplace in the wide 16:9 frame), "kid" (the grandchild over the shoulder, automatic when the
shot had the kid), "photo": true (a framed family photo on the desk, turned to him - the sad beats).
"""
import math

import cairo

from .core import W, H, WIDE, clamp, lerp, mixc, noise, fbm, smoothstep, Track
from . import fx
from .rig import rr
from .sets import Set, light_switch, ring_at, rotary_phone, _fill_grad, soft_shadow

# ------------------------------------------------------------------ palette (from the profile picture)
INK = (0.035, 0.022, 0.016)
WOOD_D = (0.075, 0.042, 0.026)
WOOD_M = (0.15, 0.085, 0.048)
MAHOG = (0.26, 0.085, 0.04)
LEATHER = (0.44, 0.055, 0.045)
LEATHER_HI = (0.78, 0.20, 0.14)
BRASS = (0.92, 0.66, 0.30)
GOLD = (1.0, 0.80, 0.40)
SKIN = (0.96, 0.92, 0.86)
SKIN_SH = (0.70, 0.58, 0.50)
LINE = (0.07, 0.05, 0.045)
SUIT = (0.05, 0.045, 0.05)
SUIT_HI = (0.24, 0.21, 0.22)
STRIPE = (0.55, 0.50, 0.50)
BEARD = (0.86, 0.85, 0.83)
BEARD_SH = (0.46, 0.44, 0.43)
CAP = (0.10, 0.09, 0.09)
LAMP = (1.0, 0.72, 0.36)

HEAD = (540.0, 800.0)      # Grandpa's head centre (world)
HEAD_R = 118.0
FLOOR = 1400.0
DESK_Y = 1405.0            # back edge of the desk top


def _poly(c, pts):
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()


def _src(c, col, a=1.0):
    c.set_source_rgba(col[0], col[1], col[2], a)


def _radial(c, x, y, r, col, a, a1=0.0, scale_y=1.0):
    c.save(); c.translate(x, y); c.scale(1.0, scale_y)
    rg = cairo.RadialGradient(0, 0, 0, 0, 0, r)
    rg.add_color_stop_rgba(0, col[0], col[1], col[2], a)
    rg.add_color_stop_rgba(1, col[0], col[1], col[2], a1)
    c.set_source(rg); c.arc(0, 0, r, 0, 2 * math.pi); c.fill(); c.restore()


def _outline(c, w=4.0, col=LINE, a=1.0):
    _src(c, col, a); c.set_line_width(w); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()


# ------------------------------------------------------------------ the room
def book_row(c, x0, x1, y_base, h, seed, light=1.0):
    """leather-bound books with gold bands on a shelf"""
    x = x0
    i = 0
    cols = [(0.32, 0.06, 0.05), (0.10, 0.16, 0.10), (0.08, 0.09, 0.16), (0.24, 0.13, 0.07), (0.16, 0.05, 0.05),
            (0.30, 0.20, 0.10), (0.06, 0.06, 0.06)]
    while x < x1 - 14:
        r = abs(math.sin(seed * 12.9898 + i * 78.233) * 43758.5453) % 1.0
        r2 = abs(math.sin(seed * 3.1 + i * 19.7) * 9152.13) % 1.0
        w = 22 + 26 * r
        hh = h * (0.74 + 0.24 * r2)
        if x + w > x1:
            break
        col = cols[int(r2 * 97) % len(cols)]
        lean = 0
        if r > 0.93 and i % 5 == 0:
            lean = 8
        c.save(); c.translate(x, y_base)
        if lean:
            c.rotate(-lean * math.pi / 180)
        lg = cairo.LinearGradient(0, 0, w, 0)
        lg.add_color_stop_rgb(0, *(v * 0.55 * light for v in col))
        lg.add_color_stop_rgb(0.45, *(min(1, v * 1.25 * light) for v in col))
        lg.add_color_stop_rgb(1, *(v * 0.45 * light for v in col))
        c.rectangle(0, -hh, w - 2, hh); c.set_source(lg); c.fill()
        for k, fy in enumerate((0.12, 0.18, 0.78, 0.84)):
            c.rectangle(1, -hh * (1 - fy), w - 4, 3); _src(c, GOLD, 0.55 * light * (0.6 + 0.4 * r)); c.fill()
        if r2 > 0.4:
            c.rectangle(w * 0.25, -hh * 0.62, w * 0.45, hh * 0.16); _src(c, GOLD, 0.22 * light); c.fill()
        c.restore()
        x += w + (1 if r2 > 0.15 else 6)
        i += 1


def bookcase(c, g, x, y, w, h, seed=1.0, light=1.0, shelves=6):
    """a tall built-in bookcase with carved uprights"""
    _fill_grad(c, x, 0, x + w, 0, [(0, *WOOD_D), (0.5, *(v * 1.25 for v in WOOD_D)), (1, *WOOD_D)])
    c.rectangle(x, y, w, h); c.fill()
    sh = h / shelves
    for k in range(shelves):
        yy = y + k * sh
        _fill_grad(c, 0, yy, 0, yy + sh, [(0, 0.015, 0.01, 0.008), (1, 0.05, 0.03, 0.02)])
        c.rectangle(x + 22, yy + 18, w - 44, sh - 18); c.fill()
        book_row(c, x + 30, x + w - 30, yy + sh - 2, sh * 0.78, seed + k * 1.7, light * (0.55 + 0.45 * (k / shelves)))
        _fill_grad(c, 0, yy + sh - 6, 0, yy + sh + 14, [(0, *(v * 1.8 for v in WOOD_M)), (1, *WOOD_D)])
        c.rectangle(x, yy + sh - 6, w, 20); c.fill()
        c.rectangle(x, yy + sh - 6, w, 2); _src(c, LAMP, 0.18 * light); c.fill()
    for xx in (x, x + w - 22):
        _fill_grad(c, xx, 0, xx + 22, 0, [(0, 0.12, 0.07, 0.04), (0.5, 0.20, 0.12, 0.07), (1, 0.06, 0.035, 0.02)])
        c.rectangle(xx, y - 30, 22, h + 30); c.fill()
    _fill_grad(c, 0, y - 60, 0, y, [(0, 0.20, 0.12, 0.07), (1, 0.07, 0.04, 0.025)])
    c.rectangle(x - 16, y - 60, w + 32, 60); c.fill()
    c.rectangle(x - 16, y - 60, w + 32, 3); _src(c, GOLD, 0.25 * light); c.fill()


def panel_wall(c, x0, x1, y0, y1, light=1.0):
    """dark walnut panelling with raised panels and a dado rail"""
    _fill_grad(c, 0, y0, 0, y1, [(0, 0.045, 0.026, 0.018), (0.6, 0.085, 0.05, 0.032), (1, 0.06, 0.035, 0.024)])
    c.rectangle(x0, y0, x1 - x0, y1 - y0); c.fill()
    pw = 210
    i0 = int(math.floor(x0 / pw)) - 1
    for i in range(i0, int(x1 / pw) + 2):
        px = i * pw + 18
        for (py, ph) in ((-120, 900), (900, 420)):
            rr(c, px, py, pw - 36, ph, 6)
            lg = cairo.LinearGradient(px, py, px + pw - 36, py + ph)
            lg.add_color_stop_rgba(0, 1, 0.75, 0.45, 0.05 * light)
            lg.add_color_stop_rgba(0.5, 0, 0, 0, 0.0)
            lg.add_color_stop_rgba(1, 0, 0, 0, 0.25)
            c.set_source(lg); c.fill_preserve()
            _src(c, (0, 0, 0), 0.35); c.set_line_width(3); c.stroke()
            # wood grain
            for k in range(7):
                gx = px + 14 + k * (pw - 64) / 6 + 6 * math.sin(i * 3.1 + k)
                c.move_to(gx, py + 10)
                c.curve_to(gx + 8, py + ph * 0.3, gx - 8, py + ph * 0.7, gx + 3, py + ph - 10)
                _src(c, (0.35, 0.2, 0.1), 0.06 * light); c.set_line_width(2); c.stroke()
    _fill_grad(c, 0, 830, 0, 880, [(0, 0.22, 0.13, 0.07), (0.5, 0.12, 0.07, 0.04), (1, 0.04, 0.025, 0.015)])
    c.rectangle(x0, 840, x1 - x0, 36); c.fill()


def oil_painting(c, g, x, y, w, h, t, light=1.0):
    """a gold-framed oil painting: a ship in a golden harbour (old money)"""
    fw = 30
    lg = cairo.LinearGradient(x, y, x + w, y + h)
    lg.add_color_stop_rgb(0, 0.55, 0.38, 0.14)
    lg.add_color_stop_rgb(0.35, 0.95, 0.74, 0.36)
    lg.add_color_stop_rgb(0.6, 0.45, 0.30, 0.10)
    lg.add_color_stop_rgb(1, 0.75, 0.55, 0.22)
    rr(c, x, y, w, h, 6); c.set_source(lg); c.fill()
    rr(c, x + 10, y + 10, w - 20, h - 20, 4); _src(c, (0.2, 0.12, 0.04), 0.6); c.set_line_width(3); c.stroke()
    ix, iy, iw, ih = x + fw, y + fw, w - 2 * fw, h - 2 * fw
    c.save(); c.rectangle(ix, iy, iw, ih); c.clip()
    _fill_grad(c, 0, iy, 0, iy + ih, [(0, 0.10, 0.08, 0.09), (0.55, 0.38, 0.22, 0.10), (0.62, 0.20, 0.13, 0.08), (1, 0.06, 0.05, 0.05)])
    c.paint()
    _radial(c, ix + iw * 0.68, iy + ih * 0.52, iw * 0.35, (1.0, 0.75, 0.35), 0.32)
    # sea
    for k in range(6):
        yy = iy + ih * (0.62 + k * 0.06)
        c.move_to(ix, yy)
        for s in range(9):
            c.rel_curve_to(iw / 18, -4, iw / 18, 4, iw / 9, 0)
        _src(c, (1.0, 0.75, 0.4), 0.12 - k * 0.015); c.set_line_width(2); c.stroke()
    # a three-master
    sx, sy = ix + iw * 0.34, iy + ih * 0.62
    _poly(c, [(sx - 70, sy), (sx + 80, sy), (sx + 60, sy + 22), (sx - 55, sy + 22)]); _src(c, (0.05, 0.03, 0.02)); c.fill()
    for m, mh in ((-35, 120), (10, 150), (52, 105)):
        c.rectangle(sx + m, sy - mh, 3, mh); c.fill()
        for k in range(3):
            yy = sy - mh + 14 + k * mh * 0.28
            _poly(c, [(sx + m - 22 + k * 2, yy), (sx + m + 26 - k * 2, yy), (sx + m + 22, yy + mh * 0.22), (sx + m - 18, yy + mh * 0.22)])
            _src(c, (0.85, 0.72, 0.5), 0.55); c.fill()
    c.restore()
    # picture light (brass) over the frame
    c.rectangle(x + w * 0.3, y - 34, w * 0.4, 16); _src(c, BRASS, 0.9 * light); c.fill()
    fx.light_cone(c, g, x + w * 0.5, y - 18, w * 0.4, w * 0.95, h * 0.55, col=LAMP, a=0.05 * light, bloom=0.15)


def brass_lamp(c, g, x, y_base, t, on=1.0, s=1.0):
    """a brass column lamp with a pleated silk shade (the warm key light of the room)"""
    fl = on * (0.94 + 0.06 * noise(t * 3.0, 5.0))
    c.save(); c.translate(x, y_base); c.scale(s, s)
    # base + column
    c.save(); c.scale(1, 0.25); c.arc(0, 0, 62, 0, 2 * math.pi); c.restore()
    _src(c, (0.35, 0.22, 0.08)); c.fill()
    lg = cairo.LinearGradient(-16, 0, 16, 0)
    lg.add_color_stop_rgb(0, 0.35, 0.22, 0.08); lg.add_color_stop_rgb(0.4, 1.0, 0.82, 0.45); lg.add_color_stop_rgb(1, 0.30, 0.18, 0.06)
    c.rectangle(-14, -260, 28, 260); c.set_source(lg); c.fill()
    for yy in (-40, -150, -250):
        c.save(); c.translate(0, yy); c.scale(1, 0.4); c.arc(0, 0, 26, 0, 2 * math.pi); c.restore()
        c.set_source(lg); c.fill()
    # shade (lit from inside)
    _poly(c, [(-80, -440), (80, -440), (130, -270), (-130, -270)])
    lg = cairo.LinearGradient(0, -440, 0, -270)
    lg.add_color_stop_rgb(0, 0.95 * fl + 0.05, 0.62 * fl + 0.05, 0.28 * fl + 0.03)
    lg.add_color_stop_rgb(1, 1.0 * fl + 0.06, 0.80 * fl + 0.05, 0.46 * fl + 0.04)
    c.set_source(lg); c.fill()
    for k in range(-6, 7):
        c.move_to(k * 13, -440); c.line_to(k * 21, -270); _src(c, (0.5, 0.25, 0.08), 0.18); c.set_line_width(2); c.stroke()
    c.restore()
    if fl > 0.02:
        fx.glow_dot(g, x, y_base - 350 * s, 260 * s, LAMP, 0.85 * fl)
        fx.glow_dot(g, x, y_base - 270 * s, 120 * s, (1.0, 0.9, 0.7), 0.9 * fl)
        fx.light_pool(c, x, y_base + 4, 190 * s, 30 * s, col=LAMP, a=0.45 * fl)


def globe(c, g, x, y, r, t, light=1.0):
    """an antique globe on a brass meridian, turning slowly"""
    c.save(); c.translate(x, y)
    # stand
    _poly(c, [(-r * 0.15, r * 1.05), (r * 0.15, r * 1.05), (r * 0.45, r * 1.7), (-r * 0.45, r * 1.7)])
    _src(c, (0.25, 0.14, 0.06)); c.fill()
    rg = cairo.RadialGradient(-r * 0.4, -r * 0.4, r * 0.1, 0, 0, r)
    rg.add_color_stop_rgb(0, 0.85 * light, 0.62 * light, 0.32 * light)
    rg.add_color_stop_rgb(0.7, 0.42 * light, 0.27 * light, 0.12 * light)
    rg.add_color_stop_rgb(1, 0.12, 0.07, 0.03)
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source(rg); c.fill()
    c.save(); c.arc(0, 0, r, 0, 2 * math.pi); c.clip()
    rot = t * 0.12
    for k in range(5):     # continents drift past
        ph = (rot + k * 1.3) % (2 * math.pi)
        cx = r * math.sin(ph)
        if math.cos(ph) < -0.1:
            continue
        cy = r * (-0.5 + 0.25 * k) * 0.9
        c.save(); c.translate(cx, cy); c.scale(0.35 + 0.65 * abs(math.cos(ph)), 1)
        c.move_to(-r * 0.25, 0)
        c.curve_to(-r * 0.2, -r * 0.2, r * 0.15, -r * 0.18, r * 0.22, 0)
        c.curve_to(r * 0.12, r * 0.16, -r * 0.1, r * 0.22, -r * 0.25, 0)
        _src(c, (0.25, 0.15, 0.06), 0.7); c.fill(); c.restore()
    for k in range(-2, 3):
        c.save(); c.scale(1, 0.32); c.arc(0, k * r * 0.95, r, 0, 2 * math.pi); c.restore()
        _src(c, (0.2, 0.1, 0.03), 0.25); c.set_line_width(1.5); c.stroke()
    c.restore()
    c.arc(0, 0, r * 1.1, math.pi * 0.62, math.pi * 2.38)
    _src(c, BRASS, 0.85 * light); c.set_line_width(7); c.stroke()
    c.restore()
    fx.glow_dot(g, x - r * 0.45, y - r * 0.45, r * 0.4, LAMP, 0.25 * light)


def lion(c, g, x, y_base, s=1.0, light=1.0):
    """a bronze lion sitting on a plinth (lit from the lamp, rim of gold)"""
    c.save(); c.translate(x, y_base); c.scale(s, s)
    lg = cairo.LinearGradient(-90, -300, 90, 0)
    lg.add_color_stop_rgb(0, 0.9 * light, 0.62 * light, 0.26 * light)
    lg.add_color_stop_rgb(0.45, 0.42 * light, 0.26 * light, 0.09 * light)
    lg.add_color_stop_rgb(1, 0.10, 0.06, 0.02)
    # plinth
    rr(c, -110, -40, 220, 40, 4); _src(c, (0.05, 0.03, 0.02)); c.fill()
    rr(c, -110, -40, 220, 5, 2); _src(c, GOLD, 0.3 * light); c.fill()
    # body (seated, side-on facing left like the picture)
    c.move_to(80, -40)
    c.curve_to(95, -120, 70, -190, 20, -210)          # back up to the mane
    c.curve_to(10, -300, -60, -320, -85, -260)        # mane top
    c.curve_to(-120, -250, -115, -205, -95, -195)     # muzzle
    c.curve_to(-105, -175, -80, -160, -60, -170)      # jaw
    c.curve_to(-65, -120, -70, -80, -75, -40)         # chest + front leg
    c.close_path()
    c.set_source(lg); c.fill()
    # mane locks
    for k in range(9):
        a = -2.6 + k * 0.28
        mx, my = -30 + 55 * math.cos(a), -235 + 60 * math.sin(a)
        c.arc(mx, my, 16, 0, 2 * math.pi); c.set_source(lg); c.fill()
        c.arc(mx - 4, my - 4, 6, 0, 2 * math.pi); _src(c, GOLD, 0.25 * light); c.fill()
    c.move_to(-80, -60); c.line_to(-48, -60); _src(c, (0, 0, 0), 0.45); c.set_line_width(3); c.stroke()
    c.arc(-78, -226, 5, 0, 2 * math.pi); _src(c, (0.05, 0.02, 0.0), 0.8); c.fill()
    c.restore()
    fx.glow_dot(g, x - 70 * s, y_base - 250 * s, 70 * s, LAMP, 0.18 * light)


def rain_window(c, g, x, y, w, h, t, rain=0.7, light=1.0):
    """a tall leaded window: the city at night through rain, drops running down the glass"""
    c.save(); rr(c, x, y, w, h, 4); c.clip()
    _fill_grad(c, 0, y, 0, y + h, [(0, 0.03, 0.04, 0.08), (0.7, 0.08, 0.07, 0.12), (1, 0.16, 0.10, 0.10)])
    c.paint()
    for k in range(16):
        r = abs(math.sin(k * 91.7) * 4375.5) % 1.0
        bx = x + k * w / 15 - 10
        bh = h * (0.25 + 0.4 * r)
        c.rectangle(bx, y + h - bh, w / 16 + 8, bh); _src(c, (0.02, 0.025, 0.045)); c.fill()
        for j in range(int(bh / 26)):
            for i2 in range(3):
                q = abs(math.sin(k * 13.1 + j * 7.7 + i2 * 3.3) * 999.1) % 1.0
                if q > 0.62:
                    tw = 0.7 + 0.3 * noise(t * 0.4 + q * 9, k + j)
                    c.rectangle(bx + 6 + i2 * (w / 16) / 3.2, y + h - bh + 12 + j * 26, 6, 9)
                    _src(c, (1.0, 0.78, 0.45), 0.55 * tw); c.fill()
    _radial(c, x + w * 0.5, y + h, w * 0.9, (1.0, 0.5, 0.25), 0.18, scale_y=0.6)
    # streaks of rain on the glass
    if rain > 0:
        for k in range(int(26 * rain)):
            r = abs(math.sin(k * 17.31) * 7531.1) % 1.0
            sp = 120 + 160 * r
            yy = y + ((t * sp + r * 1700) % (h + 200)) - 100
            xx = x + (k * 37.3) % w
            c.move_to(xx, yy); c.line_to(xx + 2, yy + 46)
            _src(c, (0.8, 0.85, 1.0), 0.22); c.set_line_width(2); c.stroke()
            c.arc(xx + 2, yy + 48, 3.4, 0, 2 * math.pi); _src(c, (0.9, 0.92, 1.0), 0.35); c.fill()
    c.restore()
    # leaded frame + mullions
    rr(c, x, y, w, h, 4); _src(c, (0.05, 0.03, 0.02)); c.set_line_width(22); c.stroke()
    for k in (1, 2):
        c.rectangle(x + k * w / 3 - 4, y, 8, h); _src(c, (0.05, 0.03, 0.02)); c.fill()
    for k in range(1, 5):
        c.rectangle(x, y + k * h / 5 - 3, w, 6); _src(c, (0.05, 0.03, 0.02)); c.fill()
    fx.glow_dot(g, x + w * 0.5, y + h * 0.8, w * 0.5, (0.45, 0.55, 0.95), 0.12 * light)


def fireplace_marble(c, g, x, floor, t, on=True):
    """a black marble fireplace with a gold fender and a living fire"""
    w, h = 520, 520
    _fill_grad(c, x - w / 2, 0, x + w / 2, 0, [(0, 0.05, 0.045, 0.045), (0.5, 0.14, 0.13, 0.13), (1, 0.04, 0.035, 0.035)])
    c.rectangle(x - w / 2, floor - h, w, h); c.fill()
    c.rectangle(x - w / 2 - 30, floor - h - 30, w + 60, 34); _src(c, (0.12, 0.11, 0.11)); c.fill()
    c.rectangle(x - w / 2 - 30, floor - h - 30, w + 60, 3); _src(c, GOLD, 0.4); c.fill()
    c.rectangle(x - 170, floor - 330, 340, 330); _src(c, (0.01, 0.005, 0.0)); c.fill()
    if on:
        fx.fire(c, g, x, floor - 30, 260, 230, t, seed=3.0)
        fx.sparks(c, g, t, x - 110, x + 110, floor - 80, n=14, rise=110, life=2.2, seed=4.0)
    c.rectangle(x - 190, floor - 26, 380, 26); _src(c, BRASS, 0.85); c.fill()


def chesterfield(c, g, x, floor, s=1.0, part="back", light=1.0):
    """front-on red chesterfield wingback: deep-buttoned back, wings, rolled arms with nailheads"""
    c.save(); c.translate(x, floor); c.scale(s, s)
    if part == "back":
        # outer wings + back
        c.move_to(-430, -260)
        c.curve_to(-445, -520, -420, -650, -330, -700)
        c.curve_to(-200, -760, 200, -760, 330, -700)
        c.curve_to(420, -650, 445, -520, 430, -260)
        c.close_path()
        lg = cairo.LinearGradient(-430, -700, 430, -260)
        lg.add_color_stop_rgb(0, *(v * 1.25 * light for v in LEATHER))
        lg.add_color_stop_rgb(0.55, *(v * 0.85 for v in LEATHER))
        lg.add_color_stop_rgb(1, *(v * 0.5 for v in LEATHER))
        c.set_source(lg); c.fill_preserve(); _outline(c, 5, (0.08, 0.01, 0.01))
        # inner back panel with diamond tufting
        c.save()
        c.move_to(-300, -260); c.curve_to(-310, -520, -290, -620, -230, -655)
        c.curve_to(-120, -700, 120, -700, 230, -655); c.curve_to(290, -620, 310, -520, 300, -260); c.close_path()
        lg = cairo.RadialGradient(-120, -560, 20, 0, -450, 420)
        lg.add_color_stop_rgb(0, *(min(1, v * 1.5 * light) for v in LEATHER))
        lg.add_color_stop_rgb(1, *(v * 0.55 for v in LEATHER))
        c.set_source(lg); c.fill_preserve(); c.clip()
        sx, sy = 70, 64
        for j in range(-11, 2):
            for i in range(-5, 6):
                bx = i * sx + (sx / 2 if j % 2 else 0)
                by = -300 + j * sy * 0.5 * 2 / 2 * 1.0
                by = -300 + j * sy * 0.5
                if (j % 2) and False:
                    pass
                # diamond crease lines
                c.move_to(bx, by); c.line_to(bx + sx / 2, by - sy * 0.5)
                _src(c, (0.07, 0.0, 0.0), 0.55); c.set_line_width(3); c.stroke()
                c.move_to(bx, by); c.line_to(bx - sx / 2, by - sy * 0.5)
                _src(c, (0.07, 0.0, 0.0), 0.55); c.stroke()
                # puffed highlight
                _radial(c, bx, by - sy * 0.25, sx * 0.42, LEATHER_HI, 0.20 * light, scale_y=0.7)
                c.arc(bx, by, 5, 0, 2 * math.pi); _src(c, (0.12, 0.01, 0.01)); c.fill()
                c.arc(bx - 1.5, by - 1.5, 2, 0, 2 * math.pi); _src(c, LEATHER_HI, 0.6 * light); c.fill()
        c.restore()
        # seat cushion
        rr(c, -330, -330, 660, 120, 40)
        lg = cairo.LinearGradient(0, -330, 0, -210)
        lg.add_color_stop_rgb(0, *(min(1, v * 1.4 * light) for v in LEATHER)); lg.add_color_stop_rgb(1, *(v * 0.5 for v in LEATHER))
        c.set_source(lg); c.fill()
    else:
        # rolled arms in front of the sitter's hips, nailhead trim
        for side in (-1, 1):
            c.save(); c.scale(side, 1)
            c.move_to(300, -40)
            c.line_to(300, -330)
            c.curve_to(300, -420, 470, -430, 470, -340)
            c.line_to(460, -40)
            c.close_path()
            lg = cairo.LinearGradient(300, 0, 470, 0)
            lg.add_color_stop_rgb(0, *(v * 0.55 for v in LEATHER))
            lg.add_color_stop_rgb(0.45, *(min(1, v * (1.45 if side < 0 else 1.0) * light) for v in LEATHER))
            lg.add_color_stop_rgb(1, *(v * 0.45 for v in LEATHER))
            c.set_source(lg); c.fill_preserve(); _outline(c, 5, (0.08, 0.01, 0.01))
            # the roll's spiral face
            c.save(); c.translate(385, -350); c.scale(1, 0.7)
            c.arc(0, 0, 70, 0, 2 * math.pi)
            rg = cairo.RadialGradient(-20, -20, 4, 0, 0, 74)
            rg.add_color_stop_rgb(0, *(min(1, v * 1.6 * light) for v in LEATHER)); rg.add_color_stop_rgb(1, *(v * 0.5 for v in LEATHER))
            c.set_source(rg); c.fill_preserve(); _outline(c, 3, (0.1, 0.01, 0.01), 0.8)
            c.arc(0, 0, 38, 0.4, 5.6); _src(c, (0.1, 0.0, 0.0), 0.5); c.set_line_width(3); c.stroke()
            c.restore()
            for k in range(14):
                ny = -270 + k * 17
                c.arc(310, ny, 4.2, 0, 2 * math.pi); _src(c, (0.55, 0.40, 0.18)); c.fill()
                c.arc(309, ny - 1.2, 1.6, 0, 2 * math.pi); _src(c, (1, 0.9, 0.6), 0.8 * light); c.fill()
            c.restore()
    c.restore()


# ------------------------------------------------------------------ the desk and what's on it
def decanter(c, g, x, base, t, light=1.0, level=0.55):
    """cut-crystal decanter with whisky, stopper, a lamp glint"""
    c.save(); c.translate(x, base)
    body = [(-70, 0), (70, 0), (78, -150), (40, -205), (22, -230), (22, -270), (-22, -270), (-22, -230), (-40, -205), (-78, -150)]
    # whisky inside
    c.save(); _poly(c, body); c.clip()
    lvl = -150 * level
    lg = cairo.LinearGradient(-70, 0, 70, 0)
    lg.add_color_stop_rgba(0, 0.45, 0.14, 0.02, 0.95); lg.add_color_stop_rgba(0.4, 1.0, 0.55, 0.12, 0.95); lg.add_color_stop_rgba(1, 0.30, 0.08, 0.01, 0.95)
    c.rectangle(-90, lvl, 180, -lvl + 2); c.set_source(lg); c.fill()
    c.rectangle(-90, lvl, 180, 3); _src(c, (1, 0.8, 0.4), 0.7); c.fill()
    c.restore()
    _poly(c, body); _src(c, (0.9, 0.85, 0.75), 0.10); c.fill_preserve(); _src(c, (1, 0.9, 0.75), 0.55 * light); c.set_line_width(3); c.stroke()
    for k in range(-3, 4):      # cut facets
        c.move_to(k * 20, -6); c.line_to(k * 22, -140); _src(c, (1, 0.95, 0.85), 0.12); c.set_line_width(2); c.stroke()
    c.move_to(-50, -12); c.line_to(-56, -140); _src(c, (1, 1, 1), 0.55 * light); c.set_line_width(5); c.stroke()
    # stopper
    c.save(); c.translate(0, -292); c.scale(1, 1.15); c.arc(0, 0, 28, 0, 2 * math.pi); c.restore()
    _src(c, (0.95, 0.9, 0.85), 0.25); c.fill_preserve(); _src(c, (1, 0.95, 0.85), 0.6); c.set_line_width(2.5); c.stroke()
    c.restore()
    fx.glow_dot(g, x - 52, base - 90, 26, (1, 0.85, 0.6), 0.55 * light)
    fx.glow_dot(g, x, base - 40, 60, (1.0, 0.5, 0.1), 0.35 * light)


def tumbler(c, g, x, base, t, light=1.0, level=0.45, ice=True):
    """cut-glass old fashioned with two fingers of whisky and ice"""
    c.save(); c.translate(x, base)
    w, h = 84, 120
    c.save(); rr(c, -w, -h, 2 * w, h, 10); c.clip()
    lg = cairo.LinearGradient(-w, 0, w, 0)
    lg.add_color_stop_rgba(0, 0.4, 0.12, 0.02, 0.92); lg.add_color_stop_rgba(0.45, 1.0, 0.58, 0.14, 0.92); lg.add_color_stop_rgba(1, 0.32, 0.09, 0.01, 0.92)
    c.rectangle(-w, -h * level, 2 * w, h * level); c.set_source(lg); c.fill()
    if ice:
        for (ix, iy, r) in ((-24, -h * level - 4, 26), (22, -h * level + 6, 22)):
            rr(c, ix - r, iy - r, 2 * r, 2 * r, 6); _src(c, (1, 0.95, 0.85), 0.35); c.fill()
    c.rectangle(-w, -h * level, 2 * w, 3); _src(c, (1, 0.85, 0.5), 0.8); c.fill()
    c.restore()
    rr(c, -w, -h, 2 * w, h, 10); _src(c, (0.95, 0.9, 0.85), 0.08); c.fill_preserve()
    _src(c, (1, 0.92, 0.8), 0.6 * light); c.set_line_width(3); c.stroke()
    # diamond cut pattern
    c.save(); rr(c, -w, -h * 0.62, 2 * w, h * 0.62, 10); c.clip()
    for k in range(-8, 9):
        c.move_to(k * 22, 0); c.line_to(k * 22 + 50, -h * 0.62)
        c.move_to(k * 22, 0); c.line_to(k * 22 - 50, -h * 0.62)
    _src(c, (1, 0.95, 0.85), 0.22); c.set_line_width(2); c.stroke()
    c.restore()
    c.move_to(-w + 14, -h + 10); c.line_to(-w + 18, -14); _src(c, (1, 1, 1), 0.6 * light); c.set_line_width(5); c.stroke()
    c.restore()
    fx.glow_dot(g, x, base - 30, 80, (1.0, 0.55, 0.12), 0.38 * light)
    fx.glow_dot(g, x - w + 16, base - 70, 18, (1, 0.9, 0.7), 0.6 * light)


def ashtray(c, g, x, base, light=1.0):
    c.save(); c.translate(x, base)
    c.save(); c.scale(1, 0.32); c.arc(0, -40, 150, 0, 2 * math.pi); c.restore()
    _src(c, (0.05, 0.05, 0.06)); c.fill()
    rr(c, -150, -44, 300, 44, 8)
    lg = cairo.LinearGradient(-150, 0, 150, 0)
    lg.add_color_stop_rgb(0, 0.04, 0.04, 0.05); lg.add_color_stop_rgb(0.3, 0.55 * light, 0.5 * light, 0.5 * light); lg.add_color_stop_rgb(0.5, 0.08, 0.08, 0.09); lg.add_color_stop_rgb(1, 0.03, 0.03, 0.03)
    c.set_source(lg); c.fill()
    c.save(); c.scale(1, 0.3); c.arc(0, -145, 120, 0, 2 * math.pi); c.restore()
    _src(c, (0.02, 0.02, 0.02)); c.fill()
    for sx in (-1, 1):
        rr(c, sx * 140 - 12, -52, 24, 14, 4); _src(c, (0.02, 0.02, 0.02)); c.fill()
    c.save(); c.scale(1, 0.32); c.arc(0, -137, 150, math.pi * 1.1, math.pi * 1.6); c.restore()
    _src(c, (1, 0.9, 0.75), 0.45 * light); c.set_line_width(3); c.stroke()
    c.restore()


def cash_stacks(c, g, x, base, t, light=1.0, n=4):
    """banded stacks of hundred dollar bills and a few gold coins"""
    for k in range(n):
        sx = x + (k % 2) * 150 - 70
        sy = base - (k // 2) * 46
        c.save(); c.translate(sx, sy)
        for j in range(5):
            rr(c, -80, -12 - j * 9, 160, 12, 2)
            _src(c, (0.48 + 0.04 * (j % 2), 0.60, 0.42), 1.0 if j < 4 else 1.0); c.fill()
        rr(c, -80, -57, 160, 12, 2); _src(c, (0.62, 0.74, 0.55)); c.fill()
        c.rectangle(-18, -60, 36, 50); _src(c, (0.85, 0.65, 0.25)); c.fill()
        c.restore()
    for k in range(6):
        cx = x + 210 + 34 * math.sin(k * 2.1)
        cy = base - 6 - k * 7
        c.save(); c.translate(cx, cy); c.scale(1, 0.38)
        c.arc(0, 0, 30, 0, 2 * math.pi); _src(c, (0.9, 0.66, 0.22)); c.fill()
        c.arc(-6, -6, 18, 0, 2 * math.pi); _src(c, (1, 0.9, 0.55), 0.5); c.fill()
        c.restore()
    fx.glow_dot(g, x + 210, base - 30, 60, GOLD, 0.35 * light)


def photo_frame(c, g, x, base, light=1.0):
    """a silver frame with a family photo (two grown-ups and a child), standing on the desk"""
    c.save(); c.translate(x, base); c.rotate(-0.06)
    rr(c, -70, -190, 140, 190, 6); _src(c, (0.72, 0.70, 0.68)); c.fill()
    rr(c, -56, -176, 112, 162, 3); _fill_grad(c, 0, -176, 0, -14, [(0, 0.35, 0.30, 0.26), (1, 0.18, 0.14, 0.12)]); c.fill()
    for (px, py, r) in ((-26, -112, 16), (18, -118, 17), (-2, -80, 11)):
        c.arc(px, py, r, 0, 2 * math.pi); _src(c, (0.92, 0.86, 0.76), 0.85); c.fill()
        rr(c, px - r * 1.2, py + r, r * 2.4, 60, 10); _src(c, (0.92, 0.86, 0.76), 0.6); c.fill()
    rr(c, -70, -190, 140, 190, 6); _src(c, (1, 1, 1), 0.3 * light); c.set_line_width(2); c.stroke()
    c.restore()


def desk(c, g, t, x0=-1500, x1=2600, light=1.0, reflections=()):
    """a polished mahogany partners' desk: the top (with the room mirrored in its varnish) + the carved front"""
    top0, top1 = DESK_Y, DESK_Y + 150
    lg = cairo.LinearGradient(0, top0, 0, top1)
    lg.add_color_stop_rgb(0, 0.10, 0.035, 0.018)
    lg.add_color_stop_rgb(0.5, 0.22, 0.075, 0.035)
    lg.add_color_stop_rgb(1, 0.30, 0.10, 0.045)
    c.rectangle(x0, top0, x1 - x0, top1 - top0); c.set_source(lg); c.fill()
    # wood grain on the top
    for k in range(18):
        yy = top0 + 8 + k * 8
        c.move_to(x0, yy)
        for s in range(14):
            c.rel_curve_to(120, 3 * math.sin(k + s), 180, -3 * math.cos(k * 1.3 + s), 300, 0)
        _src(c, (0.05, 0.01, 0.0), 0.18); c.set_line_width(1.6); c.stroke()
    # reflections of the lit things standing on it (soft, stretched)
    for (rx, rw, col, a) in reflections:
        _radial(c, rx, top0 + 70, rw, col, a * light, scale_y=0.22)
    # front edge: a bright varnish line then the carved front
    c.rectangle(x0, top1, x1 - x0, 10); _src(c, (1.0, 0.62, 0.32), 0.55 * light); c.fill()
    c.rectangle(x0, top1 + 10, x1 - x0, 26); _src(c, (0.14, 0.045, 0.02)); c.fill()
    lg = cairo.LinearGradient(0, top1 + 36, 0, top1 + 700)
    lg.add_color_stop_rgb(0, 0.16, 0.055, 0.025); lg.add_color_stop_rgb(1, 0.035, 0.012, 0.006)
    c.rectangle(x0, top1 + 36, x1 - x0, 700); c.set_source(lg); c.fill()
    pw = 420
    for i in range(int(x0 / pw) - 1, int(x1 / pw) + 1):
        px = i * pw + 60
        rr(c, px, top1 + 80, pw - 120, 300, 8)
        _src(c, (0, 0, 0), 0.35); c.set_line_width(5); c.stroke()
        rr(c, px + 4, top1 + 84, pw - 128, 300, 8)
        _src(c, (1, 0.6, 0.3), 0.06 * light); c.set_line_width(2); c.stroke()
        c.save(); c.translate(px + (pw - 120) / 2, top1 + 150); c.scale(1, 0.55)
        c.arc(0, 0, 26, math.pi, 2 * math.pi); _src(c, BRASS, 0.75 * light); c.set_line_width(6); c.stroke(); c.restore()
        c.arc(px + (pw - 120) / 2, top1 + 150, 6, 0, 2 * math.pi); _src(c, BRASS, 0.9 * light); c.fill()


# ------------------------------------------------------------------ Grandpa, front-on
class GP:
    """the state of front Grandpa in one frame (what the shot's grandpa actor is doing)"""

    def __init__(self):
        self.nod = 0.0          # deg-ish, + = chin down
        self.lean = 0.0         # + = toward the camera
        self.roll = 0.0         # head tilt (deg)
        self.yaw = 0.0          # -1..1 looks to screen left / right
        self.breath = 0.0
        self.talk = 0.0
        self.face = None
        self.brow = 0.0
        self.puff = 0.0         # 0 hand down .. 1 cigar in the mouth
        self.ember = 0.0
        self.point = 0.0        # cigar hand toward the camera
        self.wave = 0.0
        self.wave_u = 0.0
        self.open = 0.0
        self.cough = 0.0
        self.cough_k = 0.0
        self.laugh = 0.0
        self.has_cigar = True
        self.exhale = []        # [(t0)] exhale starts (shot time)
        self.lift = 0.0         # the free hand (armrest) lifts on beats
        self.look_up = 0.0      # head tipped back, eyes on the smoke cloud over him (the way into the story)
        self.blow = 0.0         # lips round, blowing the smoke up
        self.glow = 0.0         # the story's light in the cloud (it shows in his sunglasses)


def gp_state(actor, shot, t):
    s = GP()
    s.breath = math.sin(t * 2 * math.pi / 4.3 + 0.7)
    s.roll = 1.4 * noise(t * 0.32, 3.3)
    s.yaw = 0.10 * noise(t * 0.22, 8.1)
    if actor is None:
        s.face = {"brow": -0.25, "tilt": 0.15, "smile": 0.25, "open": 0.0, "eye": 0.62, "teeth": 0.0, "asym": 0.6}
        return s
    face = actor.face_at(t)
    s.face = dict(face)
    p = actor.pose_at(t)
    if actor.beats or actor.speak:
        d = actor.beat_add(t)
        if d:
            s.nod += d["neck"] * 1.0
            s.lean += d["lean"] * 1.0
            s.brow += d["brow"]
            s.lift = clamp((d["r_el"]) / 11.0, 0, 1.4)
    s.talk = shot.talk_at(t) if shot.speaker() == actor.id else 0.0
    cw = float(p.get("_cough_w", 0.0))
    if cw > 0:
        s.cough = cw
        s.cough_k = float(p.get("_cough", 0.0))
        s.talk = max(s.talk * (1 - cw), s.cough_k)
    lu = float(p.get("_look_up", 0.0))           # anim.acts.BlowUp / LookBack (the way into / out of the story)
    if lu > 0.0 or p.get("_blow", 0.0) > 0.0 or p.get("_draw", 0.0) > 0.0:
        s.look_up = lu
        s.blow = float(p.get("_blow", 0.0))
        s.glow = float(p.get("_glow", 0.0))
        s.puff = max(s.puff, float(p.get("_draw", 0.0)))
        s.ember = max(s.ember, float(p.get("_flare", 0.0)))
        s.brow += 0.55 * lu
        s.talk *= 1.0 - max(lu, s.blow)
    pr = actor.props_at(t)
    s.has_cigar = any(v in ("cigar", "cigar_mouth") for v in pr.values())
    for (item, t0, a) in actor.segs:
        if item is None:
            continue
        nm = type(a).__name__
        dur = getattr(a, "dur", 1.0)
        if dur > 1e5:
            continue
        u = (t - t0) / max(0.05, dur)
        if u < -0.05 or u > 1.05:
            continue
        u = clamp(u)
        env = smoothstep(0.0, 0.22, u) * (1 - smoothstep(0.72, 1.0, u))
        if nm == "Puff":
            w = smoothstep(0.05, 0.28, u) * (1 - smoothstep(0.48, 0.66, u))
            s.puff = max(s.puff, w)
            s.ember = max(s.ember, smoothstep(0.2, 0.32, u) * (1 - smoothstep(0.42, 0.6, u)))
        elif nm in ("Gesture", "StandGesture"):
            kind = item.get("kind", "point")
            if kind == "point":
                s.point = max(s.point, env)
            elif kind == "wave_off":
                s.wave = max(s.wave, env)
                s.wave_u = u
            elif kind == "lean_in":
                s.lean += 7.0 * env
                s.point = max(s.point, 0.35 * env)
            elif kind in ("open", "count"):
                s.open = max(s.open, env)
    for (te, name, data) in actor.events:
        if name == "exhale" and te - 0.1 <= t <= te + 3.5:
            s.exhale.append(te)
    if face.get("open", 0) > 0.5 and face.get("smile", 0) > 0.8:
        s.laugh = 1.0
    s.yaw += 0.05 * s.point - 0.12 * s.wave - 0.16 * s.look_up      # looking up: toward the cloud (screen left)
    return s


class FrontGrandpa:
    """paints Grandpa front-on in the chesterfield. All positions are world units of the office."""

    def __init__(self, seed=0.0):
        self.seed = seed

    # -------------------------------------------------- geometry
    def head_xy(self, s, t=0.0):
        x, y = HEAD
        y += s.nod * 2.4 + s.breath * 3.0 - s.lean * 1.2
        x += s.roll * 1.5
        if s.cough:
            y += 18 * s.cough_k * s.cough
        if s.laugh:
            y += 6 * math.sin(t * 22)
        y -= 12 * s.look_up
        return x, y

    def face_shift(self, s):
        """(fy, y0, sy): tipping the head back moves the face up the head and foreshortens it; a point y of the
        face (nose, moustache, mouth; head units) is drawn at fy + y0 + (y - y0) * sy. The beard moves less (its
        lower edge has to keep covering the jaw): beard_shift."""
        pu = s.look_up
        return -HEAD_R * 0.2 * pu, -0.05 * HEAD_R, 1.0 - 0.08 * pu

    def beard_shift(self, s):
        pu = s.look_up
        return -HEAD_R * 0.06 * pu, -0.05 * HEAD_R, 1.0 - 0.04 * pu

    def mouth_xy(self, s, t=0.0):
        """his lips (world), where the blown smoke comes out (the corner toward the cloud when blowing)"""
        hx, hy = self.head_xy(s, t)
        fy, y0, sy = self.face_shift(s)
        yo = s.yaw * HEAD_R * 0.22
        x = hx + yo * 0.8 - 12.0 * s.blow
        y = hy + fy + y0 + (HEAD_R * 0.70 - y0) * sy
        k = self.body_k(s)
        return 540 + (x - 540) * k, 1400 + (y - 1400) * k

    def body_k(self, s):
        return 1.0 + s.lean * 0.006

    def cigar_hand(self, s, t):
        """(x, y, scale, cigar angle deg) of the cigar hand (his left, screen right)"""
        hx, hy = self.head_xy(s, t)
        rest = (700.0, 1090.0, 1.0, -38.0)
        mouth = (hx + 58.0, hy + 98.0, 1.0, -8.0)
        pt = (612.0, 1000.0, 1.42, 4.0)
        x, y, k, ang = rest
        if s.puff > 0:
            u = s.puff
            x, y, k, ang = lerp(x, mouth[0], u), lerp(y, mouth[1], u), lerp(k, mouth[2], u), lerp(ang, mouth[3], u)
        if s.point > 0:
            u = s.point
            x, y, k, ang = lerp(x, pt[0], u), lerp(y, pt[1], u), lerp(k, pt[2], u), lerp(ang, pt[3], u)
        if s.wave > 0:
            sw = math.sin(s.wave_u * math.pi * 2.2) * 70
            x, y, ang = x + s.wave * (60 + sw), y - s.wave * 130, ang + s.wave * 30
        if s.open > 0:
            x, y, ang = lerp(x, 760.0, s.open), lerp(y, 980.0, s.open), lerp(ang, -70.0, s.open)
        if s.cough > 0:
            x, y = lerp(x, hx + 20, s.cough), lerp(y, hy + 120 + 10 * s.cough_k, s.cough)
            ang = lerp(ang, -80, s.cough)
        y += s.breath * 4 - s.lift * 10
        return x, y, k * self.body_k(s), ang

    def cigar_tip(self, s, t):
        x, y, k, ang = self.cigar_hand(s, t)
        if s.puff > 0.6:
            hx, hy = self.head_xy(s, t)
            return hx + 40 + 120 * math.cos(ang * math.pi / 180) * 0.9, hy + 92 - 0
        a = math.radians(ang)
        L = 150 * k
        if s.point > 0.5:
            return x + 10 * k, y - 30 * k
        return x + 18 * k + L * math.cos(a), y - 26 * k + L * math.sin(a)

    # -------------------------------------------------- drawing
    def draw(self, c, g, s, t, light=1.0):
        k = self.body_k(s)
        hx, hy = self.head_xy(s, t)
        c.save()
        c.translate(540, 1400); c.scale(k, k); c.translate(-540, -1400)
        self._torso(c, g, s, t, hx, hy, light)
        self._head(c, g, s, t, hx, hy, light)
        c.restore()

    def draw_arms(self, c, g, s, t, light=1.0):
        k = self.body_k(s)
        c.save()
        c.translate(540, 1400); c.scale(k, k); c.translate(-540, -1400)
        self._free_arm(c, g, s, t, light)
        self._cigar_arm(c, g, s, t, light)
        c.restore()

    def _torso(self, c, g, s, t, hx, hy, light):
        b = s.breath
        sy = 975 + b * 3 + s.nod * 0.6
        L, R = 262 - b * 2, 818 + b * 2
        path = [(L + 10, sy + 70), (L + 40, sy + 8), (hx - 70, sy - 22), (hx + 70, sy - 22), (R - 40, sy + 8), (R - 10, sy + 70),
                (R + 6, 1430), (L - 6, 1430)]

        def suit_shape():
            c.move_to(L - 6, 1430)
            c.line_to(L + 6, sy + 90)
            c.curve_to(L + 10, sy + 20, L + 50, sy - 4, hx - 80, sy - 22)
            c.line_to(hx + 80, sy - 22)
            c.curve_to(R - 50, sy - 4, R - 10, sy + 20, R - 6, sy + 90)
            c.line_to(R + 6, 1430)
            c.close_path()

        suit_shape()
        lg = cairo.LinearGradient(L, 0, R, 0)
        lg.add_color_stop_rgb(0, *(v * 0.95 * light for v in SUIT_HI))
        lg.add_color_stop_rgb(0.3, *SUIT)
        lg.add_color_stop_rgb(0.8, *(v * 0.6 for v in SUIT))
        lg.add_color_stop_rgb(1, *(v * 0.8 for v in SUIT_HI))
        c.set_source(lg); c.fill_preserve()
        c.save(); c.clip()
        for i in range(-20, 21):       # chalk pinstripes, following the chest
            xx = 540 + i * 19
            c.move_to(xx + (xx - 540) * 0.06, sy - 30)
            c.curve_to(xx + (xx - 540) * 0.04, sy + 200, xx - (xx - 540) * 0.02, sy + 300, xx - (xx - 540) * 0.05, 1440)
        _src(c, STRIPE, 0.16 * light); c.set_line_width(1.6); c.stroke()
        c.restore()
        suit_shape(); _outline(c, 5)
        # shirt + tie V
        _poly(c, [(hx - 58, sy - 26), (hx + 58, sy - 26), (540, sy + 205)])
        _fill_grad(c, 0, sy - 30, 0, sy + 200, [(0, 0.96, 0.95, 0.93), (1, 0.70, 0.68, 0.66)]); c.fill()
        # collar points
        for sd in (-1, 1):
            _poly(c, [(hx + sd * 8, sy - 6), (hx + sd * 62, sy - 30), (hx + sd * 40, sy + 40)])
            _src(c, (0.98, 0.97, 0.95)); c.fill_preserve(); _outline(c, 2.5, LINE, 0.8)
        # tie: knot + blade
        _poly(c, [(hx - 20, sy - 10), (hx + 20, sy - 10), (hx + 13, sy + 22), (hx - 13, sy + 22)])
        _src(c, (0.03, 0.03, 0.035)); c.fill()
        _poly(c, [(hx - 13, sy + 20), (hx + 13, sy + 20), (544 + 24, sy + 190), (540, sy + 215), (536 - 24, sy + 190)])
        lg = cairo.LinearGradient(hx - 20, 0, hx + 20, 0)
        lg.add_color_stop_rgb(0, 0.02, 0.02, 0.025); lg.add_color_stop_rgb(0.5, 0.12, 0.12, 0.14); lg.add_color_stop_rgb(1, 0.02, 0.02, 0.02)
        c.set_source(lg); c.fill()
        # waistcoat
        _poly(c, [(hx - 95, sy + 20), (540, sy + 235), (hx + 95, sy + 20), (hx + 130, 1440), (hx - 130, 1440)])
        lg = cairo.LinearGradient(400, 0, 680, 0)
        lg.add_color_stop_rgb(0, 0.06, 0.055, 0.06); lg.add_color_stop_rgb(0.4, 0.13, 0.12, 0.13); lg.add_color_stop_rgb(1, 0.04, 0.04, 0.045)
        c.set_source(lg); c.fill()
        c.save()
        _poly(c, [(hx - 95, sy + 20), (540, sy + 235), (hx + 95, sy + 20), (hx + 130, 1440), (hx - 130, 1440)]); c.clip()
        for i in range(-8, 9):
            c.move_to(540 + i * 16, sy); c.line_to(540 + i * 16, 1440)
        _src(c, STRIPE, 0.12 * light); c.set_line_width(1.3); c.stroke()
        c.restore()
        for kb in range(4):
            by = sy + 255 + kb * 48
            c.arc(540, by, 6.5, 0, 2 * math.pi); _src(c, (0.02, 0.02, 0.02)); c.fill()
            c.arc(538.5, by - 1.5, 2.2, 0, 2 * math.pi); _src(c, (0.8, 0.8, 0.8), 0.35); c.fill()
        # gold watch chain from a button to the pocket
        c.move_to(540, sy + 303)
        c.curve_to(570, sy + 360, 630, sy + 360, 655, sy + 318)
        _src(c, (0.55, 0.38, 0.12)); c.set_line_width(5); c.set_dash([6, 3]); c.stroke(); c.set_dash([])
        c.move_to(540, sy + 303)
        c.curve_to(570, sy + 360, 630, sy + 360, 655, sy + 318)
        _src(c, GOLD, 0.85 * light); c.set_line_width(2.4); c.set_dash([4, 5]); c.stroke(); c.set_dash([])
        fx.glow_dot(g, 600, sy + 345, 30, GOLD, 0.25 * light)
        # lapels (peak lapels) over the waistcoat
        for sd in (-1, 1):
            lap = [(hx + sd * 62, sy - 28), (hx + sd * 112, sy + 10), (hx + sd * 150, sy + 60), (hx + sd * 108, sy + 90),
                   (hx + sd * 122, sy + 118), (540 + sd * 22, sy + 300), (hx + sd * 40, sy + 40)]
            _poly(c, lap)
            lg = cairo.LinearGradient(hx, sy, hx + sd * 150, sy + 200)
            lg.add_color_stop_rgb(0, 0.05, 0.045, 0.05)
            lg.add_color_stop_rgb(1, *(v * (1.4 if sd < 0 else 0.9) * light for v in SUIT_HI))
            c.set_source(lg); c.fill_preserve(); _outline(c, 3.2)
            c.move_to(hx + sd * 115, sy + 62); c.line_to(hx + sd * 132, sy + 50)
            _outline(c, 2.4, LINE, 0.8)
        # pocket square (his left = screen right) + boutonniere hole
        _poly(c, [(668, sy + 150), (722, sy + 140), (712, sy + 120), (700, sy + 132), (686, sy + 116), (676, sy + 136)])
        _src(c, (0.97, 0.96, 0.94)); c.fill_preserve(); _outline(c, 2.2)
        c.move_to(660, sy + 156); c.line_to(735, sy + 146); _outline(c, 3, LINE, 0.7)
        # shoulder seams + rim light on his right shoulder (the window side)
        c.move_to(R - 50, sy - 2); c.curve_to(R - 20, sy + 10, R - 8, sy + 40, R - 6, sy + 110)
        _src(c, (0.55, 0.62, 0.95), 0.35 * light); c.set_line_width(5); c.stroke()
        c.move_to(L + 50, sy - 2); c.curve_to(L + 20, sy + 10, L + 8, sy + 40, L + 6, sy + 110)
        _src(c, LAMP, 0.55 * light); c.set_line_width(6); c.stroke()

    def _hand(self, c, x, y, k, ang, light, fist=False, open_=False, ring=False):
        c.save(); c.translate(x, y); c.rotate(math.radians(ang)); c.scale(k, k)
        if open_:
            rr(c, -30, -46, 60, 66, 22)
            for i in range(4):
                rr(c, -28 + i * 15, -88, 14, 52, 7)
            c.save(); c.rotate(-0.7); rr(c, -52, -20, 16, 44, 8); c.restore()
        else:
            rr(c, -34, -30, 72, 62, 24)                 # the fist/knuckles
            if not fist:
                c.save(); c.translate(-30, -6); c.rotate(-0.4); rr(c, -16, -12, 34, 22, 11); c.restore()   # thumb
        lg = cairo.LinearGradient(-30, -40, 40, 40)
        lg.add_color_stop_rgb(0, *(min(1, v * 1.04) for v in SKIN)); lg.add_color_stop_rgb(1, *SKIN_SH)
        c.set_source(lg); c.fill_preserve(); _outline(c, 4)
        if not open_:
            for i in range(3):
                c.move_to(-4 + i * 13, -28); c.line_to(-4 + i * 13, -12); _outline(c, 2.2, LINE, 0.6)
        if ring:
            rr(c, -8, -4, 14, 22, 4); _src(c, GOLD); c.fill()
        c.restore()

    def _sleeve(self, c, pts, w0, w1, light, rim=None):
        """a suit sleeve along shoulder -> elbow -> wrist, tapering, with pinstripes and a shirt cuff"""
        (x0, y0), (x1, y1), (x2, y2) = pts
        c.save()
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.move_to(x0, y0); c.line_to(x1, y1); c.line_to(x2, y2)
        _src(c, LINE); c.set_line_width(w0 + 10); c.stroke()
        c.move_to(x0, y0); c.line_to(x1, y1)
        _src(c, (0.11, 0.10, 0.105)); c.set_line_width(w0); c.stroke()
        c.move_to(x1, y1); c.line_to(x2, y2)
        _src(c, (0.13, 0.12, 0.125)); c.set_line_width(w1); c.stroke()
        # highlight along the upper edge
        c.move_to(x0, y0 - w0 * 0.28); c.line_to(x1, y1 - w0 * 0.3); c.line_to(x2, y2 - w1 * 0.3)
        _src(c, rim or LAMP, 0.16 * light); c.set_line_width(5); c.stroke()
        for off in (-0.25, 0.0, 0.25):
            c.move_to(x0, y0 + w0 * off); c.line_to(x1, y1 + w0 * off); c.line_to(x2, y2 + w1 * off)
            _src(c, STRIPE, 0.10 * light); c.set_line_width(1.4); c.stroke()
        c.restore()

    def _free_arm(self, c, g, s, t, light):
        """his right arm along the armrest, the hand over the roll (gold ring), lifts a little on beats"""
        lift = s.lift * 0.5 + 0.15 * s.point
        sh = (318, 1005 + s.breath * 3)
        el = (282, 1225)
        wr = (395 + 6 * lift, 1318 - 26 * lift)      # the hand rests on his knee (like the profile picture)
        if s.open > 0:          # both hands open: "that's how it is"
            wr = (lerp(wr[0], 300, s.open), lerp(wr[1], 1040, s.open))
            el = (lerp(el[0], 250, s.open), lerp(el[1], 1180, s.open))
        self._sleeve(c, (sh, el, wr), 100, 90, light)
        fa = math.atan2(wr[1] - el[1], wr[0] - el[0])
        c.save(); c.translate(*wr); c.rotate(fa)
        c.save(); c.scale(0.42, 1); c.arc(0, 0, 42, 0, 2 * math.pi); c.restore()
        _src(c, (0.95, 0.94, 0.92)); c.fill_preserve(); _outline(c, 3)
        c.arc(0, 26, 5, 0, 2 * math.pi); _src(c, GOLD); c.fill()
        c.restore()
        if s.open > 0.3:
            self._hand(c, wr[0], wr[1] - 40, 1.0, 0, light, open_=True, ring=True)
        else:
            self._hand(c, wr[0] + 34 * math.cos(fa), wr[1] + 34 * math.sin(fa), 1.0, math.degrees(fa) + 90, light, ring=True)

    def _cigar_arm(self, c, g, s, t, light):
        x, y, k, ang = self.cigar_hand(s, t)
        sh = (790, 1010 + s.breath * 3)
        el = (860 - 60 * s.point, 1230 - 120 * s.point)
        wr = (x + 30 * k, y + 52 * k)
        self._sleeve(c, (sh, el, wr), 96, 82 * (0.9 + 0.2 * s.point), light, rim=(0.55, 0.62, 0.95))
        # shirt cuff + THE gold watch, across the forearm at the wrist
        dx, dy = wr[0] - el[0], wr[1] - el[1]
        fa = math.atan2(dy, dx)
        c.save(); c.translate(wr[0] - 6 * math.cos(fa), wr[1] - 6 * math.sin(fa)); c.rotate(fa); c.scale(k, k)
        c.save(); c.scale(0.42, 1); c.arc(0, 0, 40, 0, 2 * math.pi); c.restore()
        _src(c, (0.95, 0.94, 0.92)); c.fill_preserve(); _outline(c, 3)
        rr(c, -34, -40, 22, 80, 6)
        lg = cairo.LinearGradient(0, -40, 0, 40)
        lg.add_color_stop_rgb(0, 1.0, 0.88, 0.5); lg.add_color_stop_rgb(0.5, 0.72, 0.5, 0.15); lg.add_color_stop_rgb(1, 1.0, 0.82, 0.4)
        c.set_source(lg); c.fill_preserve(); _outline(c, 2.5)
        c.arc(-23, -6, 17, 0, 2 * math.pi); _src(c, (0.98, 0.9, 0.7)); c.fill_preserve(); _src(c, (0.65, 0.45, 0.12)); c.set_line_width(4); c.stroke()
        tt = t * 0.6
        c.move_to(-23, -6); c.line_to(-23 + 10 * math.cos(tt), -6 + 10 * math.sin(tt)); _src(c, (0.1, 0.1, 0.1)); c.set_line_width(1.8); c.stroke()
        c.restore()
        gl = 0.45 + 0.55 * max(0.0, noise(t * 1.3, 2.2))
        fx.glow_dot(g, wr[0] - 20 * k, wr[1] - 24 * k, 38 * k, GOLD, (0.55 * gl + 0.4 * s.point) * light)
        # hand + cigar
        if s.has_cigar and s.cough < 0.5:
            self._cigar(c, g, s, t, x, y, k, ang, light)
        self._hand(c, x, y, k, -8 + (0 if s.cough < 0.5 else 30), light, fist=s.cough > 0.5)

    def _cigar(self, c, g, s, t, x, y, k, ang, light):
        c.save(); c.translate(x + 18 * k, y - 26 * k); c.scale(k, k)
        if s.point > 0.5:          # pointing at the camera: the cigar comes straight at us, ember as a disc
            c.arc(0, 0, 17, 0, 2 * math.pi); _src(c, (0.30, 0.16, 0.07)); c.fill()
            c.arc(0, 0, 13, 0, 2 * math.pi); _src(c, (1.0, 0.42, 0.10)); c.fill()
            c.arc(-3, -3, 6, 0, 2 * math.pi); _src(c, (1.0, 0.9, 0.6)); c.fill()
            c.restore()
            fx.glow_dot(g, x + 18 * k, y - 26 * k, 40 * k, (1.0, 0.45, 0.15), 0.9)
            return
        c.rotate(math.radians(ang))
        L = 150
        rr(c, -18, -11, L + 18, 22, 10)
        lg = cairo.LinearGradient(0, -11, 0, 11)
        lg.add_color_stop_rgb(0, 0.55, 0.32, 0.16); lg.add_color_stop_rgb(0.5, 0.36, 0.20, 0.09); lg.add_color_stop_rgb(1, 0.18, 0.09, 0.04)
        c.set_source(lg); c.fill_preserve(); _outline(c, 2.5)
        rr(c, 18, -12, 26, 24, 3); _src(c, (0.55, 0.08, 0.06)); c.fill()
        c.rectangle(20, -12, 22, 4); _src(c, GOLD, 0.9); c.fill()
        # ash + ember
        e = 0.55 + 0.45 * s.ember + 0.1 * noise(t * 6, 4.0)
        rr(c, L - 14, -11, 16, 22, 5); _src(c, (0.55, 0.52, 0.50)); c.fill()
        c.arc(L + 2, 0, 10, -math.pi / 2, math.pi / 2); _src(c, (1.0, 0.30 + 0.35 * e, 0.06)); c.fill()
        c.restore()
        a = math.radians(ang)
        tx, ty = x + 18 * k + (L + 2) * k * math.cos(a), y - 26 * k + (L + 2) * k * math.sin(a)
        fx.glow_dot(g, tx, ty, (26 + 30 * s.ember) * k, (1.0, 0.42, 0.12), 0.75 * e)

    def _head(self, c, g, s, t, hx, hy, light):
        f = s.face or {}
        r = HEAD_R
        c.save()
        c.translate(hx, hy); c.rotate(math.radians((s.roll + 0.4 * s.face.get("tilt", 0) if s.face else s.roll) - 3.5 * s.look_up))
        yo = s.yaw * r * 0.22
        # neck shadow
        _radial(c, 0, r * 1.15, r * 0.9, (0, 0, 0), 0.55, scale_y=0.35)
        # ears
        for sd in (-1, 1):
            c.save(); c.translate(sd * (r * 0.98) - yo * 0.4, r * 0.12); c.scale(0.55, 1)
            c.arc(0, 0, 26, 0, 2 * math.pi); c.restore()
            _src(c, mixc(SKIN, SKIN_SH, 0.35)); c.fill_preserve(); _outline(c, 3.5)
        # head
        c.save(); c.scale(1.0, 1.04)
        c.arc(0, 0, r, 0, 2 * math.pi); c.restore()
        rg = cairo.RadialGradient(-r * 0.45 + yo, -r * 0.3, r * 0.15, 0, 0, r * 1.15)
        rg.add_color_stop_rgb(0, *(min(1, v * 1.04 * (0.85 + 0.15 * light)) for v in SKIN))
        rg.add_color_stop_rgb(0.7, *mixc(SKIN, SKIN_SH, 0.25))
        rg.add_color_stop_rgb(1, *SKIN_SH)
        c.set_source(rg); c.fill_preserve(); _outline(c, 5)
        # tipped back (looking up at the smoke cloud): the face moves up the head, the jaw foreshortens
        fy, y0, sy = self.face_shift(s)

        def ly(y):
            return fy + y0 + (y - y0) * sy
        # beard: a full white beard from the sideburns round the jaw
        fyb, _, syb = self.beard_shift(s)
        c.save()
        c.translate(yo * 0.6, fyb + y0); c.scale(1.0, syb); c.translate(0, -y0)
        c.move_to(-r * 0.98, -r * 0.05)
        c.curve_to(-r * 1.02, r * 0.55, -r * 0.75, r * 1.12, 0, r * 1.24)
        c.curve_to(r * 0.75, r * 1.12, r * 1.02, r * 0.55, r * 0.98, -r * 0.05)
        c.curve_to(r * 0.9, r * 0.25, r * 0.6, r * 0.42, r * 0.38, r * 0.40)
        c.curve_to(r * 0.2, r * 0.30, -r * 0.2, r * 0.30, -r * 0.38, r * 0.40)
        c.curve_to(-r * 0.6, r * 0.42, -r * 0.9, r * 0.25, -r * 0.98, -r * 0.05)
        c.close_path()
        lg = cairo.LinearGradient(-r * 0.6, 0, r * 0.8, r * 1.2)
        lg.add_color_stop_rgb(0, *(min(1, v * 1.08 * (0.9 + 0.1 * light)) for v in BEARD)); lg.add_color_stop_rgb(1, *mixc(BEARD, BEARD_SH, 0.7))
        c.set_source(lg); c.fill_preserve(); _outline(c, 3.5, LINE, 0.85)
        # fluffy curls along the jaw line
        for i in range(15):
            a = math.pi * (0.06 + 0.88 * i / 14.0)
            bx, by = math.cos(a) * r * 0.93, math.sin(a) * r * 1.08 + r * 0.1
            c.arc(bx, by, 17 + 4 * math.sin(i * 2.3), 0, 2 * math.pi)
            _src(c, mixc(BEARD, BEARD_SH, 0.25 + 0.45 * (bx + r) / (2 * r))); c.fill()
            c.arc(bx - 4, by - 5, 7, 0, 2 * math.pi); _src(c, (1, 1, 1), 0.16 * light); c.fill()
        # beard strands
        for i in range(34):
            q = abs(math.sin(i * 12.9898 + 4.1) * 43758.5453) % 1.0
            ax = -r * 0.85 + (i / 33.0) * r * 1.7
            ay = r * (0.45 + 0.5 * (1 - abs(ax) / r) * q)
            c.move_to(ax, ay); c.rel_curve_to(3, 12, -2, 20, 2 * math.copysign(1, -ax) * 2, 30 + 10 * q)
            _src(c, BEARD_SH, 0.45); c.set_line_width(1.6); c.stroke()
            c.move_to(ax + 4, ay - 6); c.rel_curve_to(2, 10, 0, 16, 1, 22)
            _src(c, (1, 1, 1), 0.35 * light); c.set_line_width(1.3); c.stroke()
        c.restore()
        # mouth (under the moustache, opens with the voice)
        sm = f.get("smile", 0.0) if f else 0.0
        op = clamp(s.talk * 0.9 + (f.get("open", 0.0) if f else 0.0) * 0.6, 0, 1.1)
        mw = 34 + 8 * abs(sm) + 6 * op
        my = r * 0.70 + op * 6
        bl = s.blow
        c.save(); c.translate(yo * 0.8 - 12.0 * bl, ly(my))
        if bl > 0.05:                   # blowing the smoke up: lips pushed into a small round "o"
            ow, oh = 15.0 + 5.0 * bl, 7.0 + 11.0 * bl
            c.save(); c.scale(1.0, oh / ow); c.arc(0, 0, ow * 0.5, 0, 2 * math.pi); c.restore()
            _src(c, (0.16, 0.035, 0.03)); c.fill_preserve()
            _src(c, mixc(SKIN_SH, (0.55, 0.25, 0.22), 0.5)); c.set_line_width(4.5); c.stroke()
        elif op > 0.04:
            c.save(); c.scale(1.0, max(0.16, op * 1.05)); c.arc(0, 0, mw * 0.5, 0, 2 * math.pi); c.restore()
            _src(c, (0.18, 0.04, 0.03)); c.fill()
            if (f or {}).get("teeth", 0) > 0.3 or op > 0.5:
                c.rectangle(-mw * 0.34, -op * mw * 0.42, mw * 0.68, op * 9); _src(c, (0.96, 0.95, 0.9)); c.fill()
        else:
            c.move_to(-mw * 0.5, -sm * 6); c.curve_to(-mw * 0.2, sm * 8, mw * 0.2, sm * 8, mw * 0.5, -sm * 6 - (f or {}).get("asym", 0) * 6)
            _outline(c, 3.2)
        c.restore()
        # moustache (thick, swept, over the mouth)
        c.save(); c.translate(yo * 0.85, ly(r * 0.50 + op * 2))
        c.move_to(0, -10)
        c.curve_to(-30, -22, -70, -10, -84, 16 - sm * 6)
        c.curve_to(-64, 22, -30, 20, 0, 8)
        c.curve_to(30, 20, 64, 22, 84, 16 - sm * 6)
        c.curve_to(70, -10, 30, -22, 0, -10)
        c.close_path()
        lg = cairo.LinearGradient(0, -20, 0, 22)
        lg.add_color_stop_rgb(0, 0.95, 0.94, 0.92); lg.add_color_stop_rgb(1, 0.58, 0.56, 0.55)
        c.set_source(lg); c.fill_preserve(); _outline(c, 3.2)
        for i in range(10):
            sx = -70 + i * 15
            c.move_to(sx, -4); c.line_to(sx + (6 if sx < 0 else -6), 12)
            _src(c, BEARD_SH, 0.5); c.set_line_width(1.4); c.stroke()
        c.restore()
        # nose
        c.save(); c.translate(yo, ly(r * 0.30))
        c.move_to(-14, -30); c.curve_to(-26, 6, -22, 22, 0, 24); c.curve_to(22, 22, 26, 6, 14, -30)
        lg = cairo.LinearGradient(-22, 0, 22, 0)
        lg.add_color_stop_rgb(0, *SKIN); lg.add_color_stop_rgb(1, *SKIN_SH)
        c.set_source(lg); c.fill_preserve(); _outline(c, 3.2)
        if s.look_up > 0.2:             # chin up: the nostrils show
            for sd in (-1, 1):
                c.save(); c.translate(sd * 8, 17); c.scale(1.0, 0.55); c.arc(0, 0, 5.5, 0, 2 * math.pi); c.restore()
                _src(c, (0.22, 0.10, 0.08), 0.75 * smoothstep(0.2, 0.7, s.look_up)); c.fill()
        c.restore()
        # eyebrows (above the glasses: the only part of his eyes you get)
        br = (f.get("brow", 0.0) if f else 0.0) + s.brow
        tl = f.get("tilt", 0.0) if f else 0.0
        for sd in (-1, 1):
            c.save(); c.translate(sd * 46 + yo * 0.9, fy - r * 0.30 - br * 13)
            c.rotate(sd * (tl * 0.22))
            c.move_to(-sd * 4 - 36, 6); c.curve_to(-20, -10, 20, -12, 38, 2)
            c.curve_to(20, -2, -20, 0, -sd * 4 - 36, 6)
            _src(c, (0.80, 0.79, 0.77)); c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke_preserve()
            _src(c, LINE, 0.6); c.set_line_width(2); c.stroke()
            c.restore()
        # sunglasses
        c.save(); c.translate(yo, fy - r * 0.06)
        for sd in (-1, 1):
            c.save(); c.translate(sd * 50, 0)
            c.move_to(-46, -28); c.curve_to(-10, -34, 20, -34, 46, -28)
            c.curve_to(50, 0, 40, 30, 10, 34); c.curve_to(-20, 36, -44, 22, -46, -28)
            c.close_path()
            lg = cairo.LinearGradient(-40, -30, 40, 34)
            lg.add_color_stop_rgb(0, 0.10, 0.09, 0.10); lg.add_color_stop_rgb(0.5, 0.015, 0.012, 0.015); lg.add_color_stop_rgb(1, 0.06, 0.05, 0.06)
            c.set_source(lg); c.fill_preserve()
            _src(c, (0.01, 0.01, 0.01)); c.set_line_width(9); c.stroke()
            # reflections: the lamp (a warm spot) + a sweep of the window
            c.save()
            c.move_to(-46, -28); c.curve_to(-10, -34, 20, -34, 46, -28); c.curve_to(50, 0, 40, 30, 10, 34); c.curve_to(-20, 36, -44, 22, -46, -28)
            c.clip()
            gx = -20 + sd * 6 - s.yaw * 30
            c.move_to(gx - 24, -12); c.line_to(gx - 10, -26); c.line_to(gx - 2, -26); c.line_to(gx - 16, -12); c.close_path()
            _src(c, (1.0, 0.88, 0.7), 0.45 * light); c.fill()
            c.move_to(-30 - s.yaw * 30, 30); c.line_to(-6 - s.yaw * 30, -30); c.line_to(6 - s.yaw * 30, -30); c.line_to(-18 - s.yaw * 30, 30)
            _src(c, (1, 1, 1), 0.10); c.fill()
            if s.glow > 0.01:           # the story glowing in the smoke cloud above him, caught in the lenses
                gx2 = -14 - 6 * sd
                rg = cairo.RadialGradient(gx2, -22, 2, gx2, -22, 44)
                rg.add_color_stop_rgba(0, 1.0, 0.94, 0.82, 0.75 * s.glow)
                rg.add_color_stop_rgba(0.45, 1.0, 0.82, 0.55, 0.32 * s.glow)
                rg.add_color_stop_rgba(1, 1.0, 0.75, 0.45, 0.0)
                c.set_source(rg); c.paint()
            c.restore()
            c.restore()
        c.move_to(-8, -22); c.curve_to(-4, -28, 4, -28, 8, -22); _src(c, (0.01, 0.01, 0.01)); c.set_line_width(8); c.stroke()
        for sd in (-1, 1):
            c.move_to(sd * 96, -24); c.line_to(sd * 116, -20); _src(c, (0.01, 0.01, 0.01)); c.set_line_width(7); c.stroke()
        c.restore()
        g_x = hx - 20 + yo
        fx.glow_dot(g, g_x - 58, hy + fy - r * 0.2, 7, LAMP, 0.35 * light)
        if s.glow > 0.01:
            for sd in (-1, 1):
                fx.glow_dot(g, hx + yo + sd * 50 - 14 - 6 * sd, hy + fy - r * 0.06 - 22, 16, (1.0, 0.85, 0.6), 0.35 * s.glow)
        # flat cap (newsboy, dark tweed); tipped back with the head
        c.save(); c.translate(yo * 0.3, fy * 0.55)
        c.move_to(-r * 1.07, -r * 0.30)
        c.curve_to(-r * 1.22, -r * 0.95, -r * 0.55, -r * 1.32, r * 0.05, -r * 1.26)
        c.curve_to(r * 0.75, -r * 1.22, r * 1.25, -r * 0.95, r * 1.08, -r * 0.30)
        c.curve_to(r * 0.6, -r * 0.48, -r * 0.6, -r * 0.48, -r * 1.07, -r * 0.30)
        c.close_path()
        rg = cairo.RadialGradient(-r * 0.4, -r * 1.0, r * 0.1, 0, -r * 0.8, r * 1.3)
        rg.add_color_stop_rgb(0, 0.24 * light + 0.04, 0.22 * light + 0.04, 0.21 * light + 0.04)
        rg.add_color_stop_rgb(1, *CAP)
        c.set_source(rg); c.fill_preserve()
        c.save(); c.clip()
        for i in range(-30, 31):       # tweed herringbone
            x0 = i * 9
            c.move_to(x0, -r * 1.4); c.line_to(x0 + 40, -r * 0.2)
        _src(c, (0.5, 0.45, 0.42), 0.07); c.set_line_width(1.3); c.stroke()
        for i in range(140):
            q1 = abs(math.sin(i * 7.31) * 1234.5) % 1.0
            q2 = abs(math.sin(i * 3.17) * 4321.1) % 1.0
            c.rectangle(-r * 1.1 + q1 * r * 2.2, -r * 1.35 + q2 * r * 1.0, 2.2, 2.2)
        _src(c, (0.7, 0.65, 0.6), 0.12); c.fill()
        # the panel seam
        c.move_to(0, -r * 1.26); c.curve_to(-r * 0.1, -r * 0.9, -r * 0.05, -r * 0.6, 0, -r * 0.42)
        _src(c, (0, 0, 0), 0.5); c.set_line_width(3); c.stroke()
        c.restore()
        c.move_to(-r * 1.07, -r * 0.30)
        c.curve_to(-r * 1.22, -r * 0.95, -r * 0.55, -r * 1.32, r * 0.05, -r * 1.26)
        c.curve_to(r * 0.75, -r * 1.22, r * 1.25, -r * 0.95, r * 1.08, -r * 0.30)
        c.curve_to(r * 0.6, -r * 0.48, -r * 0.6, -r * 0.48, -r * 1.07, -r * 0.30)
        c.close_path(); _outline(c, 5)
        # brim (comes forward, shades the forehead)
        bu = r * 0.09 * s.look_up          # tipped back: more of the brim's underside shows
        c.move_to(-r * 0.86, -r * 0.40)
        c.curve_to(-r * 0.5, -r * 0.62, r * 0.5, -r * 0.62, r * 0.86, -r * 0.40)
        c.curve_to(r * 0.6, -r * 0.20 + bu, -r * 0.6, -r * 0.20 + bu, -r * 0.86, -r * 0.40)
        c.close_path()
        _fill_grad(c, 0, -r * 0.62, 0, -r * 0.2, [(0, 0.16, 0.15, 0.15), (1, 0.03, 0.03, 0.03)]); c.fill_preserve(); _outline(c, 4)
        c.arc(0, -r * 1.24, 9, 0, 2 * math.pi); _src(c, (0.06, 0.06, 0.06)); c.fill()
        # rim light on the cap's top-left from the lamp
        c.move_to(-r * 1.1, -r * 0.6); c.curve_to(-r * 1.0, -r * 1.05, -r * 0.6, -r * 1.25, -r * 0.1, -r * 1.27)
        _src(c, LAMP, 0.35 * light); c.set_line_width(4); c.stroke()
        c.restore()
        # rim on the head's right (cool window light)
        c.save(); c.scale(1.0, 1.04)
        c.arc(0, 0, r - 3, -0.9, 0.5); _src(c, (0.6, 0.68, 1.0), 0.35 * light); c.set_line_width(5); c.stroke()
        c.restore()
        c.restore()


# ------------------------------------------------------------------ the set
class OfficeBoss(Set):
    """Grandpa's office (owner 2026-12-21: "olyan irodában legyen ... ne egy bár")"""
    name = "office_boss"
    grade = "office"
    bloom = 0.62
    floor = FLOOR
    hosts = True            # the set paints Grandpa itself (film.Shot hides the grandpa actor)

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.lamp = light_switch(self.opt("lamp", 1.0), self.opt("lamp_out"), self.opt("lamp_on"), self.opt("lamp_off"))
        self._switches = (self.lamp,)
        p = self.opt("phone")
        self.phone = None if not p else ("rotary" if p is True or p == "mobile" else str(p))
        from .sets import ring_spans
        self.rings = ring_spans(self.opt("ring")) if self.phone else []
        self.coat = None
        self.gp = FrontGrandpa(seed)
        self.host = None          # the grandpa Actor (set by the shot)
        self.shot = None
        self.kid = None           # the grandchild Actor, drawn over the shoulder
        self._st_cache = (None, None)

    def seats(self):
        sp = {"seat": [540, 1230], "f": 1}
        return {"chair": sp, "booth": sp, "desk": sp}

    def ambience(self, dur):
        out = [("fire", 0.10)] if self.opt("fire", True) else []
        if float(self.opt("rain", 0.6)) > 0:
            out.append(("rain", 0.05))
        out.append(("clock", 0.08))
        return out

    def state(self, t):
        if self._st_cache[0] == t:
            return self._st_cache[1]
        s = gp_state(self.host, self.shot, t)
        self._st_cache = (t, s)
        return s

    def head_world(self, t):
        s = self.state(t)
        return self.gp.head_xy(s, t)

    head_r = HEAD_R

    def mouth_world(self, t):
        s = self.state(t)
        return self.gp.mouth_xy(s, t)

    def cigar_world(self, t):
        s = self.state(t)
        if not s.has_cigar:
            return None
        return self.gp.cigar_tip(s, t)

    def back(self, F):
        t = F.t
        L = self.lamp(t)
        light = 0.35 + 0.65 * L
        with F.layer(0.62) as (c, g):
            rain_window(c, g, 1180, 120, 420, 1080, t, rain=float(self.opt("rain", 0.6)), light=light)
            rain_window(c, g, -980, 120, 380, 1080, t + 3.7, rain=float(self.opt("rain", 0.6)), light=light)
        with F.layer(0.78) as (c, g):
            c.save()
            c.rectangle(-3000, -1200, 7000, 3600)
            rr(c, 1180, 120, 420, 1080, 4)
            rr(c, -980, 120, 380, 1080, 4)
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.clip()
            panel_wall(c, -3000, 4000, -1200, 1500, light)
            c.restore()
            bookcase(c, g, -560, 60, 520, 1360, seed=1.3, light=light)
            bookcase(c, g, 1700, 60, 520, 1360, seed=4.4, light=light * 0.8)
            oil_painting(c, g, 300, 160, 480, 400, t, light=light)
            if self.opt("fire", True) and WIDE:
                fireplace_marble(c, g, -1500 + 260, 1400, t)
        with F.layer(0.86) as (c, g):
            # sideboards left and right with the lamp, the globe and the lion
            SB = 1000
            for (x0, x1) in ((-300, 250), (830, 1400)):
                rr(c, x0, SB, x1 - x0, 1410 - SB, 6)
                _fill_grad(c, 0, SB, 0, 1410, [(0, 0.13, 0.06, 0.03), (1, 0.035, 0.02, 0.012)]); c.fill()
                c.rectangle(x0 - 10, SB - 10, x1 - x0 + 20, 16); _src(c, (0.22, 0.10, 0.05)); c.fill()
                c.rectangle(x0 - 10, SB - 10, x1 - x0 + 20, 3); _src(c, LAMP, 0.4 * light); c.fill()
                for kx in range(2):
                    rr(c, x0 + 30 + kx * (x1 - x0) / 2, SB + 60, (x1 - x0) / 2 - 60, 300, 6)
                    _src(c, (0, 0, 0), 0.3); c.set_line_width(3); c.stroke()
            globe(c, g, 175, SB - 175, 82, t, light=light)
            brass_lamp(c, g, -60, SB - 10, t, on=L, s=0.95)
            lion(c, g, 980, SB - 10, s=0.95, light=light)
            # a mantel clock on the right sideboard
            rr(c, 1170, SB - 120, 100, 110, 12); _src(c, (0.12, 0.07, 0.03)); c.fill()
            c.arc(1220, SB - 72, 32, 0, 2 * math.pi); _src(c, (0.95, 0.88, 0.7), 0.9); c.fill()
            tt = t * 0.2
            c.move_to(1220, SB - 72); c.line_to(1220 + 22 * math.cos(tt), SB - 72 + 22 * math.sin(tt)); _src(c, (0.1, 0.1, 0.1)); c.set_line_width(2); c.stroke()
        with F.layer(1.0) as (c, g):
            # haze: cigar smoke hanging in the lamp light
            for k in range(4):
                hx = 540 + 600 * noise(t * 0.03 + k * 3.1, 2.0 + k)
                hy = 700 + 260 * k + 60 * noise(t * 0.05, 5.0 + k)
                _radial(c, hx, hy, 520, (0.9, 0.75, 0.6), 0.018 * light, scale_y=0.45)
            soft_shadow(c, 540, 1400, 520, 60, 0.7)
            chesterfield(c, g, 540, 1420, 1.0, "back", light)
            s = self.state(t)
            self.gp.draw(c, g, s, t, light)
            chesterfield(c, g, 540, 1420, 1.0, "front", light)
            self.gp.draw_arms(c, g, s, t, light)
            self._smoke(c, g, s, t)

    def _smoke(self, c, g, s, t):
        """curling ribbons of cigar smoke (like the profile picture) + the exhale clouds"""
        if s.has_cigar and self.spec.get("smoke", True):
            def src(tb):
                return self.gp.cigar_tip(self.state_at(tb), tb)
            fx.smoke(c, t, None, t_from=-3.0, rate=7.0, life=3.6, rise=70, spread=26, size=12, a=0.11,
                     seed=1.3, src_fn=src, wind=-4.0)
            self._ribbons(c, t, src)
        for te in s.exhale:
            hx, hy = self.gp.head_xy(self.state_at(te), te)
            fx.puff(c, t, te, (hx + 10, hy + 85), direction=1, n=20, a=0.2, seed=te, size=18)

    def state_at(self, tb):
        return gp_state(self.host, self.shot, tb)

    def _ribbons(self, c, t, src):
        """3 thin wisps that rise from the ember and curl, drawn as soft strokes"""
        sx, sy = src(t)
        for k in range(3):
            c.save()
            pts = []
            for i in range(26):
                u = i / 25.0
                yy = sy - u * 520
                xx = sx + 70 * u * fbm(t * 0.35 + u * 2.2 + k * 1.7, 3.0 + k) + 34 * math.sin(u * 7 + t * 0.9 + k * 2.1) * u
                pts.append((xx, yy))
            for w, a in ((14, 0.03), (6, 0.06), (2.2, 0.12)):
                c.move_to(*pts[0])
                for i in range(1, len(pts) - 2, 2):
                    c.curve_to(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], pts[i + 2][0], pts[i + 2][1])
                lg = cairo.LinearGradient(0, sy, 0, sy - 520)
                lg.add_color_stop_rgba(0, 0.95, 0.92, 0.9, a * 1.4)
                lg.add_color_stop_rgba(0.6, 0.95, 0.92, 0.9, a)
                lg.add_color_stop_rgba(1, 0.95, 0.92, 0.9, 0)
                c.set_source(lg); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
            c.restore()

    def front(self, F):
        t = F.t
        L = self.lamp(t)
        light = 0.35 + 0.65 * L
        with F.layer(1.12) as (c, g):
            refl = [(70, 90, (1.0, 0.55, 0.15), 0.35), (330, 110, (1.0, 0.55, 0.15), 0.4), (30, 160, LAMP, 0.18),
                    (760, 180, (0.8, 0.8, 0.85), 0.10)]
            desk(c, g, t, light=light, reflections=refl)
            decanter(c, g, 70, DESK_Y + 95, t, light=light)
            tumbler(c, g, 330, DESK_Y + 118, t, light=light)
            if self.opt("money"):
                cash_stacks(c, g, 840, DESK_Y + 120, t, light=light)
            elif self.phone:
                rotary_phone(c, g, 850, DESK_Y + 70, t, ring_at(self.rings, t, self.phone), s=1.25)
            else:
                ashtray(c, g, 790, DESK_Y + 112, light=light)
            if self.opt("photo"):
                photo_frame(c, g, 960, DESK_Y + 110, light=light)
            # a fountain pen and a leather blotter
            rr(c, 450, DESK_Y + 58, 260, 70, 6); _src(c, (0.05, 0.12, 0.08), 0.85); c.fill()
            c.save(); c.translate(560, DESK_Y + 92); c.rotate(-0.18)
            rr(c, -80, -6, 160, 12, 6); _src(c, (0.02, 0.02, 0.02)); c.fill()
            c.rectangle(20, -6, 12, 12); _src(c, GOLD); c.fill(); c.restore()
        if self.kid is not None:
            self._ots_kid(F)

    def _ots_kid(self, F):
        """the grandchild in the foreground, back to us, listening (over-the-shoulder, out of focus, rim-lit)"""
        t = F.t
        a = self.kid
        try:
            nk = float(a.pose_at(t).get("neck", 0.0))
        except Exception:
            nk = 0.0
        cx, cy, z, r = F.cam.at(t)
        ka = 1.0 - smoothstep(1.62, 1.85, z / (F.cam.zk or 1.0))     # close-ups are Grandpa's alone (a camera
        if ka <= 0.0:                                                 # move in or out fades the kid, no pop)
            return
        with F.screen() as (c, g):
            c.push_group()
            sc = H / 1920.0 * (0.9 if not WIDE else 1.15)
            x = W * (0.13 if not WIDE else 0.16) - (cx - 540) * 0.35 + 5 * noise(t * 0.4, 9.0)
            y = H * 0.93 + nk * 1.4 * sc
            c.save(); c.translate(x, y); c.scale(sc, sc); c.rotate(math.radians(-4 - nk * 0.25))
            # shoulders (a dark red hoodie), soft = out of focus
            c.move_to(-270, 420); c.curve_to(-260, 170, -170, 105, -60, 95)
            c.line_to(60, 95); c.curve_to(170, 105, 260, 170, 270, 420); c.close_path()
            _fill_grad(c, -260, 0, 260, 0, [(0, 0.10, 0.025, 0.025), (0.7, 0.26, 0.06, 0.05), (1, 0.40, 0.12, 0.08)]); c.fill()
            c.move_to(-90, 98); c.curve_to(-60, 150, 60, 150, 90, 98); _src(c, (0.05, 0.01, 0.01), 0.6); c.set_line_width(8); c.stroke()
            # the back of his head (the channel's white figures), an ear, lamp light on the rim
            c.save(); c.translate(138, -10); c.scale(0.5, 1); c.arc(0, 0, 32, 0, 2 * math.pi); c.restore()
            _src(c, (0.62, 0.56, 0.52)); c.fill()
            c.arc(0, -20, 140, 0, 2 * math.pi)
            rg = cairo.RadialGradient(80, -100, 10, 0, -20, 150)
            rg.add_color_stop_rgb(0, 0.78, 0.72, 0.66); rg.add_color_stop_rgb(0.6, 0.42, 0.37, 0.34); rg.add_color_stop_rgb(1, 0.16, 0.13, 0.12)
            c.set_source(rg); c.fill()
            c.arc(0, -20, 138, -2.5, -0.9); _src(c, (1.0, 0.85, 0.6), 0.55); c.set_line_width(6); c.stroke()
            c.restore()
            c.pop_group_to_source()
            c.paint_with_alpha(ka)

    def light(self, F):
        t = F.t
        k = self.lamp(t)
        with F.layer(1.0) as (c, g):
            fx.room_light(c, 30, 800, 1100, LAMP, 0.05 * k)
            fx.room_light(c, 1300, 700, 900, (0.45, 0.55, 0.95), 0.05)
            if k < 0.999:
                d = 1.0 - k
                rg = cairo.RadialGradient(540, 900, 0, 540, 900, 1500)
                rg.add_color_stop_rgba(0, 0.0, 0.0, 0.02, 0.55 * d)
                rg.add_color_stop_rgba(1, 0.0, 0.0, 0.02, 0.75 * d)
                c.save(); c.set_source(rg); c.rectangle(-4000, -3000, 9000, 7000); c.fill(); c.restore()
            fx.dust(c, t, -100, 500, 500, 1300, n=30, a=0.30 * (0.2 + 0.8 * k), seed=7)


# ------------------------------------------------------------------ framing
FRAMES = {
    "wide":   ((540.0, 1020.0), 1.0),
    "medium": ((548.0, 1030.0), 1.32),
    "close":  ((560.0, 950.0), 1.95),
    "xclose": ((548.0, 905.0), 2.75),
    "desk":   ((420.0, 1250.0), 1.55),
    "hands":  ((690.0, 1060.0), 2.2),
}
ORDER = ["medium", "close", "wide", "xclose", "medium", "close", "desk", "close", "wide", "xclose"]


def auto_camera(i, dur, kind=None, seed=0, punch_at=None, extra=None):
    """an office camera for shot i: a framing + a slow move (push, pull, truck, crane, arc). punch_at = time of
    a hard punch-in (the opener's bleep)."""
    if kind not in FRAMES:
        kind = ORDER[(i + seed) % len(ORDER)]
    (cx, cy), z = FRAMES[kind]
    mv = (i * 7 + seed * 3) % 5
    d = max(1.0, float(dur))
    if mv == 0:      # slow push in
        keys = [[0, [cx, cy], z], [d, [cx, cy - 10], z * 1.12, "sine_inout"]]
        rot = None
    elif mv == 1:    # pull out
        keys = [[0, [cx, cy - 10], z * 1.1], [d, [cx, cy], z, "sine_inout"]]
        rot = None
    elif mv == 2:    # truck left -> right (parallax)
        keys = [[0, [cx - 45 / z, cy], z * 1.04], [d, [cx + 45 / z, cy], z * 1.06, "sine_inout"]]
        rot = None
    elif mv == 3:    # crane down onto him
        keys = [[0, [cx, cy - 60 / z], z], [d, [cx, cy + 10 / z], z * 1.06, "sine_inout"]]
        rot = None
    else:            # slow arc (a little roll)
        keys = [[0, [cx + 30 / z, cy], z * 1.05], [d, [cx - 30 / z, cy], z * 1.08, "sine_inout"]]
        rot = [[0, -0.8], [d, 0.8]]
    cam = {"keys": keys, "drift": 0.7}
    if rot:
        cam["rot"] = rot
    if punch_at is not None:
        (px, py), pz = FRAMES["xclose"]
        cam["keys"] = [[0, [cx, cy], z], [punch_at, [cx, cy], z * 1.03], [punch_at + 0.18, [px, py], pz, "expo_out"],
                       ["d", [px, py - 4], pz * 1.03]]
        cam.pop("rot", None)
    for k in ("shake", "punch", "cut_in"):
        if extra and extra.get(k):
            cam[k] = extra[k]
    return cam


# ------------------------------------------------------------------ den/bar shots with Grandpa -> office shots
DEN_ONLY = ("empty_chair", "coat")
KEEP_OPTS = ("phone", "ring", "lamp_out", "lamp_off", "lamp_on", "lamp", "rain", "money", "photo", "fire", "smoke")


def _set_name(s):
    st = s.get("set", "den")
    return st if isinstance(st, str) else (st or {}).get("name", "den")


def is_grandpa(a):
    lk = a.get("look")
    return isinstance(lk, str) and lk.startswith("grandpa") and lk != "grandpa_young"


def convert_shot(s, i, seed=0):
    """a den/bar shot with old Grandpa in it -> the office (or None if it should stay)"""
    name = _set_name(s)
    if name not in ("den", "bar", "office_boss"):
        return None
    gi = next((k for k, a in enumerate(s.get("actors") or []) if is_grandpa(a)), None)
    if gi is None:
        return None
    st = s.get("set")
    st = {} if isinstance(st, str) or st is None else dict(st)
    if any(st.get(k) for k in DEN_ONLY):
        return None             # the sad story props of the den (Grandma's empty chair, his coat): keep the den
    if any(k != gi and a.get("look") != "kid" for k, a in enumerate(s.get("actors") or [])):
        return None             # Grandpa with somebody else (a friend on a bar stool): a story scene, the set stays
    ns = {"name": "office_boss"}
    for k in KEEP_OPTS + ("kid",):
        if k in st:
            ns[k] = st[k]
    if name == "bar":
        ns.setdefault("money", True)
    s2 = dict(s, set=ns)
    cam = dict(s.get("camera") or {})
    if not cam.get("office"):
        keys = cam.get("keys") or []
        punch = None
        for a, b in zip(keys, keys[1:]):
            try:
                if float(b[2]) / max(0.01, float(a[2])) > 1.22 and not isinstance(b[0], str):
                    punch = float(a[0])
                    break
            except (TypeError, ValueError, IndexError):
                pass
        dur = s.get("dur", 3.0)
        fr = s.get("frame") or ("medium" if s.get("name") == "opener" else None)
        s2["camera"] = auto_camera(i, dur if isinstance(dur, (int, float)) else 3.0, fr, seed, punch, cam)
        s2["_auto_cam"] = True
    return s2


def to_office(raw, spec):
    """film.Film: every den/bar shot with Grandpa becomes an office shot (owner 2026-12-21). "office": false on
    the film keeps the old den."""
    if spec.get("office") is not True:      # owner 2026-12-21 10:18: Grandpa from the side again, the kid facing him
        return raw                          # (the den is restyled old-money instead); "office": true = front-on office
    out = []
    seed = int(spec.get("seed", 1))
    for i, s in enumerate(raw):
        s2 = convert_shot(s, i, seed)
        out.append(s2 if s2 is not None else s)
    return out


def fix_auto_camera(shot, i, seed):
    """the auto camera was made before the shot length was known: stretch its last key to the real length"""
    cam = shot.spec.get("camera") or {}
    if not shot.spec.get("_auto_cam"):
        return
    keys = cam.get("keys") or []
    if len(keys) == 2 and not isinstance(keys[1][0], str):
        keys[1][0] = float(shot.dur)
        if cam.get("rot"):
            cam["rot"][1][0] = float(shot.dur)


def register():
    from . import sets, places
    sets.SETS["office_boss"] = OfficeBoss
    places.OPTIONS["office_boss"] = KEEP_OPTS + ("kid",)
