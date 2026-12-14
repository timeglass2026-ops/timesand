"""anim.sets: full-frame places with depth layers, lights and weather.

A set paints: back(F) behind the actors, front(F) in front of them, light(F) light that falls on everything
(cones, flicker, colour washes). ground(x) tells the actors where the floor is. Every set has a few options in the
shot spec ("set": {"name": "den", "fire": true, "rain": 0.6, ...}) so the same place can look different.

Sets: den (Grandpa's boss room: leather wingback, fireplace, city window, books, whiskey), apartment (1976 cutaway:
kitchen with a bare bulb | wall | TV room with the friends), stairs (the metaphor world: gold blocks from a stormy
night up through the clouds into a sunrise).
"""
import math

import cairo

from .core import W, H, map_xy, clamp, lerp, mixc, rand, noise, fbm, smoothstep, ease, Track
from . import fx
from .rig import rr, gold_block, GOLD


def _fill_grad(ctx, x0, y0, x1, y1, stops):
    lg = cairo.LinearGradient(x0, y0, x1, y1)
    for s in stops:
        lg.add_color_stop_rgba(s[0], *s[1:]) if len(s) == 5 else lg.add_color_stop_rgb(s[0], *s[1:])
    ctx.set_source(lg)


def _rect(ctx, x, y, w, h, col, a=1.0):
    ctx.rectangle(x, y, w, h)
    ctx.set_source_rgba(col[0], col[1], col[2], a)
    ctx.fill()


def _line(ctx, pts, col, w=2.0, a=1.0):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.set_source_rgba(col[0], col[1], col[2], a)
    ctx.set_line_width(w)
    ctx.stroke()


def soft_shadow(ctx, x, y, rx, ry, a=0.45):
    ctx.save(); ctx.translate(x, y); ctx.scale(1, ry / rx)
    rg = cairo.RadialGradient(0, 0, 0, 0, 0, rx)
    rg.add_color_stop_rgba(0, 0, 0, 0, a); rg.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(rg); ctx.arc(0, 0, rx, 0, 2 * math.pi); ctx.fill(); ctx.restore()


# ------------------------------------------------------------------ furniture
def city_window(ctx, glow, x, y, w, h, t, seed=1.0, rain=0.0, moon=True, frame=(0.09, 0.06, 0.045)):
    """a tall window onto a night city: skyline, lit windows, haze, moon; rain running down the glass"""
    ctx.save()
    rr(ctx, x, y, w, h, 6); ctx.clip()
    _fill_grad(ctx, 0, y, 0, y + h, [(0, 0.05, 0.06, 0.13), (0.6, 0.10, 0.09, 0.17), (1, 0.20, 0.13, 0.16)])
    ctx.paint()
    if moon:
        fx.sun(ctx, None, x + w * 0.72, y + h * 0.18, w * 0.05, col=(0.75, 0.80, 0.95), a=0.6, rings=False)
        ctx.arc(x + w * 0.72, y + h * 0.18, w * 0.045, 0, 2 * math.pi); ctx.set_source_rgb(0.92, 0.93, 0.98); ctx.fill()
    for layer, (base, col, k) in enumerate(((0.62, (0.07, 0.07, 0.11), 0.55), (0.74, (0.04, 0.04, 0.07), 0.85))):
        bx = x - 10
        i = 0
        while bx < x + w + 10:
            bw = w * (0.08 + 0.10 * rand(i, seed + layer))
            bh = h * (0.18 + 0.32 * rand(i, seed + 3 + layer)) * k
            top = y + h * base + h * 0.25 * (1 - k) - bh
            ctx.rectangle(bx, top, bw, y + h - top); ctx.set_source_rgb(*col); ctx.fill()
            # lit windows
            for wy in range(int((y + h - top) // 14)):
                for wx in range(int(bw // 11)):
                    r = rand(i * 131 + wy * 17 + wx, seed + layer * 9)
                    if r > 0.72:
                        on = 0.6 + 0.4 * math.sin(t * (0.3 + r) + r * 40) if r > 0.97 else 1.0
                        ctx.rectangle(bx + 3 + wx * 11, top + 6 + wy * 14, 5, 7)
                        ctx.set_source_rgba(1.0, 0.82, 0.5, (0.35 + 0.5 * (r - 0.72)) * on * (0.6 + 0.4 * layer)); ctx.fill()
            bx += bw + 2
            i += 1
    # haze over the city
    _fill_grad(ctx, 0, y + h * 0.45, 0, y + h, [(0, 1.0, 0.6, 0.35, 0.0), (1, 1.0, 0.55, 0.3, 0.18)])
    ctx.paint()
    if rain > 0:
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(int(26 * rain)):
            dx = x + w * rand(i, seed + 20)
            sp = 30 + 60 * rand(i, seed + 21)
            dy = y + ((rand(i, seed + 22) * h + t * sp) % (h + 40)) - 20
            ln = 10 + 30 * rand(i, seed + 23)
            ctx.move_to(dx, dy); ctx.line_to(dx + 1, dy + ln)
            ctx.set_source_rgba(0.75, 0.82, 0.95, 0.22); ctx.set_line_width(2); ctx.stroke()
    ctx.restore()
    # frame + mullions
    ctx.set_source_rgb(*frame)
    rr(ctx, x - 14, y - 14, w + 28, h + 28, 10); rr(ctx, x, y, w, h, 6)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); ctx.fill(); ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    _rect(ctx, x + w / 2 - 5, y, 10, h, frame)
    _rect(ctx, x, y + h * 0.42, w, 10, frame)
    _line(ctx, [(x - 14, y + h + 14), (x + w + 14, y + h + 14)], (0.30, 0.20, 0.13), 6)


def curtain(ctx, x, y, w, h, t, col=(0.30, 0.06, 0.07), side=1, seed=0.0):
    """heavy velvet curtain with folds, swaying a little"""
    n = 5
    for i in range(n):
        fx0 = x + w * i / n
        sway = 4 * math.sin(t * 0.6 + i + seed)
        lg = cairo.LinearGradient(fx0, 0, fx0 + w / n, 0)
        k = 0.65 + 0.35 * math.sin(i * 1.7 + seed)
        lg.add_color_stop_rgb(0, col[0] * 0.45 * k, col[1] * 0.45 * k, col[2] * 0.45 * k)
        lg.add_color_stop_rgb(0.5, col[0] * k, col[1] * k, col[2] * k)
        lg.add_color_stop_rgb(1, col[0] * 0.4 * k, col[1] * 0.4 * k, col[2] * 0.4 * k)
        ctx.move_to(fx0, y); ctx.line_to(fx0 + w / n + 1, y)
        ctx.curve_to(fx0 + w / n + sway, y + h * 0.5, fx0 + w / n + sway * 2, y + h * 0.8, fx0 + w / n + 6 * side, y + h)
        ctx.line_to(fx0 + 6 * side, y + h)
        ctx.curve_to(fx0 + sway * 2, y + h * 0.8, fx0 + sway, y + h * 0.5, fx0, y)
        ctx.set_source(lg); ctx.fill()
    _rect(ctx, x - 20, y - 18, w + 40, 16, (0.55, 0.42, 0.22))


def bookshelf(ctx, x, y, w, h, seed=2.0, light=0.0):
    _rect(ctx, x, y, w, h, (0.10, 0.065, 0.045))
    shelves = 6
    sh = h / shelves
    for s in range(shelves):
        sy = y + s * sh
        _rect(ctx, x, sy + sh - 10, w, 10, (0.16, 0.10, 0.065))
        bx = x + 10
        i = 0
        while bx < x + w - 14:
            bw = 10 + 16 * rand(i + s * 40, seed)
            bh = sh * (0.55 + 0.32 * rand(i + s * 40, seed + 1))
            if rand(i + s * 40, seed + 5) > 0.93:
                bx += bw * 1.5; i += 1; continue
            cc = rand(i + s * 40, seed + 2)
            col = [(0.32, 0.08, 0.07), (0.10, 0.16, 0.12), (0.30, 0.22, 0.10), (0.12, 0.12, 0.20), (0.24, 0.17, 0.12)][int(cc * 5)]
            k = 0.7 + 0.3 * rand(i, seed + 3) + light
            ctx.rectangle(bx, sy + sh - 10 - bh, bw - 2, bh)
            ctx.set_source_rgb(col[0] * k, col[1] * k, col[2] * k); ctx.fill()
            if rand(i + s * 40, seed + 4) > 0.5:
                _rect(ctx, bx + 2, sy + sh - 10 - bh * 0.8, bw - 6, 3, (0.75, 0.6, 0.3), 0.55)
            bx += bw
            i += 1
    _rect(ctx, x - 8, y - 14, w + 16, 16, (0.18, 0.11, 0.07))


def wingback(ctx, x, floor, s=1.0, f=1, part="back", col=(0.30, 0.10, 0.07)):
    """a leather wingback armchair seen from the side, facing f. x = seat centre. part: back | front"""
    ctx.save()
    ctx.translate(x, floor)
    ctx.scale(s * f, s)
    dark = tuple(c * 0.55 for c in col)
    hi = tuple(min(1.0, c * 1.7 + 0.05) for c in col)
    if part == "back":
        # tall back with the wing, leaning back a little
        ctx.move_to(-150, -40); ctx.line_to(-176, -500)
        ctx.curve_to(-180, -560, -110, -575, -92, -520)
        ctx.line_to(-62, -150); ctx.line_to(60, -150); ctx.line_to(70, -40); ctx.close_path()
        lg = cairo.LinearGradient(-180, 0, -40, 0)
        lg.add_color_stop_rgb(0, *dark); lg.add_color_stop_rgb(0.6, *col); lg.add_color_stop_rgb(1, *dark)
        ctx.set_source(lg); ctx.fill_preserve()
        ctx.set_source_rgb(0.05, 0.02, 0.015); ctx.set_line_width(3); ctx.stroke()
        # tufting buttons
        for r in range(5):
            for c in range(2):
                bx, by = -150 + c * 28 + r * 5, -470 + r * 70 + c * 35
                ctx.arc(bx, by, 4, 0, 2 * math.pi); ctx.set_source_rgba(0.06, 0.02, 0.01, 0.8); ctx.fill()
        # highlight along the top
        ctx.move_to(-172, -500); ctx.curve_to(-176, -550, -118, -562, -100, -520)
        ctx.set_source_rgba(*hi, 0.55); ctx.set_line_width(5); ctx.stroke()
        # seat cushion
        rr(ctx, -150, -175, 225, 60, 18)
        ctx.set_source_rgb(*col); ctx.fill_preserve(); ctx.set_source_rgb(0.05, 0.02, 0.015); ctx.set_line_width(3); ctx.stroke()
        ctx.move_to(-140, -170); ctx.line_to(60, -170); ctx.set_source_rgba(*hi, 0.4); ctx.set_line_width(4); ctx.stroke()
        # legs
        for lx in (-140, 50):
            ctx.move_to(lx, -40); ctx.line_to(lx - 6, 0); ctx.line_to(lx + 10, 0); ctx.line_to(lx + 14, -40); ctx.close_path()
            ctx.set_source_rgb(0.12, 0.07, 0.04); ctx.fill()
        _rect(ctx, -150, -118, 222, 80, dark)
    else:
        # the near armrest with the rolled front and brass studs (drawn in front of the sitter's hips)
        ctx.move_to(-150, -110); ctx.line_to(-150, -250)
        ctx.curve_to(-150, -285, -120, -292, -60, -290)
        ctx.line_to(70, -290)
        ctx.curve_to(112, -290, 118, -230, 82, -222)
        ctx.line_to(78, -110); ctx.close_path()
        lg = cairo.LinearGradient(0, -295, 0, -110)
        lg.add_color_stop_rgb(0, *hi); lg.add_color_stop_rgb(0.12, *col); lg.add_color_stop_rgb(1, *dark)
        ctx.set_source(lg); ctx.fill_preserve()
        ctx.set_source_rgb(0.05, 0.02, 0.015); ctx.set_line_width(3); ctx.stroke()
        # rolled front scroll
        ctx.arc(80, -258, 30, 0, 2 * math.pi); ctx.set_source_rgb(*col); ctx.fill_preserve()
        ctx.set_source_rgb(0.05, 0.02, 0.015); ctx.stroke()
        ctx.arc(80, -258, 15, 0, 2 * math.pi); ctx.set_source_rgba(*dark, 1); ctx.fill()
        for i in range(9):
            bx = -140 + i * 24
            ctx.arc(bx, -238, 3.2, 0, 2 * math.pi); ctx.set_source_rgb(0.85, 0.65, 0.30); ctx.fill()
    ctx.restore()


def side_table(ctx, glow, x, floor, t, s=1.0, whiskey=True, ashtray=True):
    ctx.save(); ctx.translate(x, floor); ctx.scale(s, s)
    top = -300
    ctx.move_to(-70, top); ctx.line_to(70, top); ctx.line_to(64, top + 18); ctx.line_to(-64, top + 18); ctx.close_path()
    ctx.set_source_rgb(0.20, 0.11, 0.06); ctx.fill()
    _rect(ctx, -70, top - 3, 140, 5, (0.45, 0.28, 0.14))
    ctx.move_to(-8, top + 18); ctx.line_to(-12, -30); ctx.line_to(12, -30); ctx.line_to(8, top + 18); ctx.close_path()
    ctx.set_source_rgb(0.15, 0.08, 0.05); ctx.fill()
    ctx.save(); ctx.translate(0, -20); ctx.scale(1, 0.3); ctx.arc(0, 0, 55, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(0.15, 0.08, 0.05); ctx.fill()
    if whiskey:
        gx, gy = -28, top - 3
        ctx.move_to(gx - 20, gy - 52); ctx.line_to(gx - 16, gy); ctx.line_to(gx + 16, gy); ctx.line_to(gx + 20, gy - 52); ctx.close_path()
        ctx.set_source_rgba(0.85, 0.88, 0.95, 0.18); ctx.fill_preserve()
        ctx.set_source_rgba(0.9, 0.92, 0.98, 0.7); ctx.set_line_width(2.2); ctx.stroke()
        ctx.rectangle(gx - 17, gy - 26, 34, 24); ctx.set_source_rgba(0.95, 0.52, 0.12, 0.85); ctx.fill()
        ctx.rectangle(gx - 10, gy - 36, 14, 12); ctx.set_source_rgba(0.85, 0.92, 1.0, 0.5); ctx.fill()     # ice
        _line(ctx, [(gx + 12, gy - 48), (gx + 14, gy - 8)], (1, 1, 1), 2.5, 0.35)
        fx.glow_dot(glow, gx, gy - 14, 26, (1.0, 0.55, 0.15), 0.25)
    if ashtray:
        ax = 34
        ctx.save(); ctx.translate(ax, top - 6); ctx.scale(1, 0.35); ctx.arc(0, 0, 26, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(0.55, 0.55, 0.6); ctx.fill()
        _rect(ctx, ax - 26, top - 10, 52, 8, (0.42, 0.42, 0.46))
    ctx.restore()


def floor_lamp(ctx, glow, x, floor, t, top=760, on=True, flick=1.0):
    _line(ctx, [(x, floor), (x, top + 40)], (0.55, 0.42, 0.22), 6)
    ctx.save(); ctx.translate(x, floor); ctx.scale(1, 0.25); ctx.arc(0, 0, 40, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(0.45, 0.33, 0.18); ctx.fill()
    # shade
    ctx.move_to(x - 48, top + 70); ctx.line_to(x - 30, top); ctx.line_to(x + 30, top); ctx.line_to(x + 48, top + 70); ctx.close_path()
    lg = cairo.LinearGradient(x - 48, 0, x + 48, 0)
    lg.add_color_stop_rgb(0, 0.55, 0.38, 0.18); lg.add_color_stop_rgb(0.5, 0.98, 0.80, 0.50); lg.add_color_stop_rgb(1, 0.55, 0.38, 0.18)
    ctx.set_source(lg); ctx.fill()
    if on:
        fx.light_cone(ctx, glow, x, top + 70, 96, 520, floor - top - 70, col=(1.0, 0.76, 0.45), a=0.16 * flick)
        fx.glow_dot(glow, x, top + 40, 110, (1.0, 0.75, 0.42), 0.75 * flick)


def fireplace(ctx, glow, x, floor, t, w=420, h=360, on=True):
    """stone surround, black mouth, flames, warm glow"""
    _rect(ctx, x - w / 2 - 40, floor - h - 70, w + 80, 40, (0.30, 0.27, 0.25))             # mantle
    _rect(ctx, x - w / 2 - 30, floor - h - 30, w + 60, h + 30, (0.22, 0.20, 0.19))
    ctx.move_to(x - w / 2 + 30, floor); ctx.line_to(x - w / 2 + 30, floor - h + 70)
    ctx.curve_to(x - w / 2 + 30, floor - h + 20, x + w / 2 - 30, floor - h + 20, x + w / 2 - 30, floor - h + 70)
    ctx.line_to(x + w / 2 - 30, floor); ctx.close_path()
    ctx.set_source_rgb(0.03, 0.02, 0.02); ctx.fill()
    if on:
        fx.fire(ctx, glow, x, floor - 20, w * 0.55, h * 0.55, t, seed=3.0)
        # logs
        _rect(ctx, x - w * 0.28, floor - 30, w * 0.56, 16, (0.18, 0.09, 0.05))
        fx.room_light(ctx, x, floor - h * 0.25, w * 1.6, (1.0, 0.45, 0.12), 0.10 * (0.8 + 0.2 * noise(t * 6, 2.0)))


def couch(ctx, x, floor, w=520, col=(0.22, 0.22, 0.26), seat_h=150):
    """a worn three-seater seen from the front-side; x = left edge"""
    dark = tuple(c * 0.6 for c in col)
    rr(ctx, x, floor - seat_h - 170, w, 190, 28); ctx.set_source_rgb(*dark); ctx.fill()          # back
    rr(ctx, x - 20, floor - seat_h - 40, w + 40, 70, 22); ctx.set_source_rgb(*col); ctx.fill()   # seat
    rr(ctx, x - 40, floor - seat_h - 90, 60, 150, 24); ctx.set_source_rgb(*col); ctx.fill()      # arms
    rr(ctx, x + w - 20, floor - seat_h - 90, 60, 150, 24); ctx.fill()
    _rect(ctx, x - 20, floor - seat_h + 30, w + 40, seat_h - 50, dark)
    for lx in (x, x + w - 10):
        _rect(ctx, lx, floor - 22, 12, 22, (0.08, 0.06, 0.05))


def crt_tv(ctx, glow, x, floor, t, seed=4.0):
    """1970s TV on a stand; returns the screen colour for the room light"""
    _rect(ctx, x - 70, floor - 150, 140, 150, (0.12, 0.08, 0.05))
    rr(ctx, x - 110, floor - 330, 220, 180, 16); ctx.set_source_rgb(0.16, 0.11, 0.07); ctx.fill()
    k = 0.6 + 0.4 * (0.5 + 0.5 * noise(t * 7, seed))
    col = mixc((0.45, 0.62, 1.0), (0.85, 0.9, 1.0), 0.5 + 0.5 * noise(t * 3, seed + 1))
    rr(ctx, x - 92, floor - 314, 150, 146, 24); ctx.set_source_rgb(col[0] * k, col[1] * k, col[2] * k); ctx.fill()
    for i in range(12):
        _rect(ctx, x - 92, floor - 314 + i * 12, 150, 3, (0, 0, 0), 0.12)
    _line(ctx, [(x - 20, floor - 330), (x - 60, floor - 400)], (0.5, 0.5, 0.5), 2)
    _line(ctx, [(x - 10, floor - 330), (x + 30, floor - 410)], (0.5, 0.5, 0.5), 2)
    fx.glow_dot(glow, x - 17, floor - 240, 110, col, 0.35 * k)
    return col, k


def bare_bulb(ctx, glow, x, y_ceiling, y_bulb, t, sway=True, on=1.0):
    dx = 6 * math.sin(t * 0.9) if sway else 0
    _line(ctx, [(x, y_ceiling), (x + dx, y_bulb - 18)], (0.05, 0.05, 0.05), 3)
    _rect(ctx, x + dx - 9, y_bulb - 22, 18, 12, (0.25, 0.22, 0.2))
    ctx.arc(x + dx, y_bulb, 16, 0, 2 * math.pi); ctx.set_source_rgba(1.0, 0.92, 0.7, on); ctx.fill()
    fx.glow_dot(glow, x + dx, y_bulb, 70, (1.0, 0.78, 0.45), 0.8 * on)
    return x + dx


def kitchen_table(ctx, x, floor, w=300, h=190, col=(0.30, 0.20, 0.12)):
    _rect(ctx, x - w / 2, floor - h, w, 18, col)
    _rect(ctx, x - w / 2, floor - h + 14, w, 6, tuple(c * 0.6 for c in col))
    for lx in (x - w / 2 + 16, x + w / 2 - 30):
        _rect(ctx, lx, floor - h + 18, 14, h - 18, tuple(c * 0.75 for c in col))


def chair(ctx, x, floor, f=1, s=1.0, col=(0.26, 0.17, 0.10)):
    ctx.save(); ctx.translate(x, floor); ctx.scale(s * f, s)
    _rect(ctx, -60, -140, 120, 14, col)
    _rect(ctx, -60, -126, 12, 126, tuple(c * 0.8 for c in col))
    _rect(ctx, 48, -126, 12, 126, tuple(c * 0.8 for c in col))
    _rect(ctx, -62, -330, 14, 200, col)
    for k in range(3):
        _rect(ctx, -62, -300 + k * 50, 14, 10, tuple(c * 1.3 for c in col))
    ctx.restore()


def door(ctx, x, floor, h=560, w=230, open_k=0.0, light=(1.0, 0.85, 0.6)):
    _rect(ctx, x - 12, floor - h - 12, w + 24, h + 12, (0.12, 0.09, 0.07))
    if open_k > 0:
        _rect(ctx, x, floor - h, w, h, (light[0] * 0.5, light[1] * 0.45, light[2] * 0.35))
    dw = w * (1 - 0.8 * open_k)
    _rect(ctx, x, floor - h, dw, h, (0.22, 0.15, 0.10))
    for k in range(2):
        rr(ctx, x + dw * 0.12, floor - h + 40 + k * h * 0.48, dw * 0.76, h * 0.38, 6)
        ctx.set_source_rgba(0, 0, 0, 0.25); ctx.set_line_width(3); ctx.stroke()
    ctx.arc(x + dw - 24, floor - h * 0.48, 8, 0, 2 * math.pi); ctx.set_source_rgb(0.75, 0.6, 0.3); ctx.fill()


def wall_calendar(ctx, x, y, label="1976", page=0):
    _rect(ctx, x - 50, y, 100, 130, (0.85, 0.82, 0.74))
    _rect(ctx, x - 50, y, 100, 32, (0.65, 0.18, 0.14))
    ctx.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(20); ctx.set_source_rgb(1, 1, 1)
    e = ctx.text_extents(label); ctx.move_to(x - e.width / 2, y + 24); ctx.show_text(label)
    for r in range(4):
        for c in range(5):
            _rect(ctx, x - 40 + c * 17, y + 44 + r * 20, 11, 11, (0.4, 0.35, 0.3), 0.6)


def wall_clock(ctx, x, y, t, r=38, speed=1.0):
    ctx.arc(x, y, r + 5, 0, 2 * math.pi); ctx.set_source_rgb(0.25, 0.16, 0.08); ctx.fill()
    ctx.arc(x, y, r, 0, 2 * math.pi); ctx.set_source_rgb(0.86, 0.82, 0.72); ctx.fill()
    for k, (ln, w, sp) in enumerate(((r * 0.55, 4, 1 / 720.0), (r * 0.8, 3, 1 / 60.0), (r * 0.85, 1.5, 1.0))):
        a = t * sp * speed * 2 * math.pi + k
        _line(ctx, [(x, y), (x + math.sin(a) * ln, y - math.cos(a) * ln)], (0.1, 0.1, 0.1) if k < 2 else (0.7, 0.1, 0.1), w)


# ------------------------------------------------------------------ sets
class Set:
    name = "set"
    grade = "none"
    floor = 1400.0

    def __init__(self, spec=None, seed=0):
        self.spec = dict(spec or {})
        self.seed = seed

    def ground(self, x, t=None):
        return self.floor

    def back(self, F):
        pass

    def front(self, F):
        pass

    def light(self, F):
        pass

    def opt(self, k, d=None):
        return self.spec.get(k, d)


class Den(Set):
    """Grandpa's room now: wood panels, fireplace, a tall window on the night city, books, his wingback"""
    name = "den"
    grade = "den"
    floor = 1400.0

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.chair_x = float(self.opt("chair_x", 300))
        self.chair_s = float(self.opt("chair_s", 0.78))
        self.fire_on = bool(self.opt("fire", True))

    def seat(self):
        """where a sitter's pelvis goes in the wingback"""
        return self.chair_x - 30 * self.chair_s, self.floor - 168 * self.chair_s

    def seats(self):
        return {"chair": {"seat": list(self.seat()), "rest": list(self.armrest()), "front": self.chair_front}}

    def armrest(self):
        """where the sitter's near hand rests: the top of the rolled armrest front"""
        return self.chair_x + 62 * self.chair_s, self.floor - 296 * self.chair_s

    def chair_front(self, ctx):
        wingback(ctx, self.chair_x, self.floor, self.chair_s, 1, "front")

    def back(self, F):
        t = F.t
        with F.layer(0.55) as (c, g):
            city_window(c, g, 560, 330, 360, 830, t, seed=3.0, rain=float(self.opt("rain", 0.0)))
        with F.layer(0.85) as (c, g):
            # wall: dark wood panels
            _fill_grad(c, 0, -400, 0, 1400, [(0, 0.07, 0.045, 0.035), (1, 0.13, 0.085, 0.06)])
            c.rectangle(-900, -400, 3200, 1800)
            c.rectangle(538, 310, 404, 870)          # window hole
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
            for i in range(-6, 20):
                px = i * 170 - 40
                if 470 < px < 960:
                    continue
                rr(c, px + 14, 980, 140, 360, 6); c.set_source_rgba(0, 0, 0, 0.22); c.set_line_width(4); c.stroke()
                rr(c, px + 14, -200, 140, 1080, 6); c.set_source_rgba(1, 0.8, 0.5, 0.035); c.set_line_width(3); c.stroke()
            _rect(c, -900, 950, 3200, 14, (0.20, 0.13, 0.08))
            curtain(c, 440, 300, 130, 900, t, seed=1.0)
            curtain(c, 912, 300, 130, 900, t, seed=2.5, side=-1)
            bookshelf(c, 1060, 380, 470, 1020)
            if self.fire_on:
                fireplace(c, g, -260, 1400, t)
            # framed painting
            rr(c, 120, 420, 230, 280, 4); c.set_source_rgb(0.55, 0.42, 0.20); c.fill()
            rr(c, 136, 436, 198, 248, 2); _fill_grad(c, 0, 436, 0, 684, [(0, 0.25, 0.16, 0.12), (1, 0.10, 0.08, 0.10)]); c.fill()
            c.arc(235, 545, 50, 0, 2 * math.pi); c.set_source_rgba(0.95, 0.7, 0.35, 0.35); c.fill()
        with F.layer(1.0) as (c, g):
            # floor: dark polished wood + reflection of the window
            _fill_grad(c, 0, 1400, 0, 2000, [(0, 0.12, 0.075, 0.05), (1, 0.03, 0.02, 0.015)])
            c.rectangle(-900, 1400, 3200, 700); c.fill()
            for i in range(-10, 30):
                _line(c, [(i * 110 - 40, 1400), (i * 110 - 400, 2000)], (0, 0, 0), 2, 0.18)
            _fill_grad(c, 0, 1400, 0, 1700, [(0, 0.5, 0.45, 0.6, 0.10), (1, 0.5, 0.45, 0.6, 0)])
            c.rectangle(560, 1400, 360, 300); c.fill()
            # rug
            c.save(); c.translate(560, 1520); c.scale(1, 0.16)
            c.arc(0, 0, 640, 0, 2 * math.pi); c.set_source_rgb(0.30, 0.06, 0.05); c.fill()
            c.arc(0, 0, 600, 0, 2 * math.pi); c.set_source_rgba(0.75, 0.55, 0.25, 0.8); c.set_line_width(10); c.stroke()
            c.arc(0, 0, 420, 0, 2 * math.pi); c.set_source_rgba(0.75, 0.55, 0.25, 0.4); c.set_line_width(6); c.stroke()
            c.restore()
            floor_lamp(c, g, self.chair_x - 210, 1400, t, top=700, flick=0.8)
            soft_shadow(c, self.chair_x, 1405, 260 * self.chair_s, 34, 0.6)
            wingback(c, self.chair_x, 1400, self.chair_s, 1, "back")
            if self.opt("table", True):
                side_table(c, g, self.chair_x + 250, 1400, t)
            if self.opt("desk"):
                dx = float(self.opt("desk"))
                _rect(c, dx - 200, 1400 - 300, 400, 22, (0.24, 0.14, 0.08))
                _rect(c, dx - 190, 1400 - 280, 24, 280, (0.18, 0.10, 0.06)); _rect(c, dx + 166, 1400 - 280, 24, 280, (0.18, 0.10, 0.06))
                # desk lamp
                _line(c, [(dx + 120, 1100), (dx + 150, 1010), (dx + 90, 960)], (0.75, 0.6, 0.3), 6)
                c.move_to(dx + 60, 990); c.line_to(dx + 120, 940); c.line_to(dx + 140, 970); c.line_to(dx + 85, 1010); c.close_path()
                c.set_source_rgb(0.08, 0.3, 0.18); c.fill()
                fx.light_cone(c, g, dx + 95, 995, 50, 260, 105, a=0.25, angle=12)
                fx.light_pool(c, dx + 70, 1102, 150, 18, a=0.5)

    def front(self, F):
        with F.layer(1.3) as (c, g):
            # out-of-focus foreground: the leather back of a sofa past the frame edge, soft like a lens blur (a
            # hard box read as a glitch in 16:9, where the wider frame shows all of it), the fire catching its rim
            c.save(); c.translate(1330, 1860); c.scale(1.0, 300 / 340)
            rg = cairo.RadialGradient(0, 0, 0, 0, 0, 340)
            rg.add_color_stop_rgba(0, 0.022, 0.015, 0.011, 0.97)
            rg.add_color_stop_rgba(0.72, 0.022, 0.015, 0.011, 0.93)
            rg.add_color_stop_rgba(1, 0.022, 0.015, 0.011, 0)
            c.set_source(rg); c.arc(0, 0, 340, 0, 2 * math.pi); c.fill()
            if self.fire_on:
                fl = 0.8 + 0.2 * noise(F.t * 4.0, 9.0)
                rim = cairo.RadialGradient(-150, -190, 0, -150, -190, 230)
                rim.add_color_stop_rgba(0, 1.0, 0.55, 0.22, 0.10 * fl)
                rim.add_color_stop_rgba(1, 1.0, 0.55, 0.22, 0)
                c.set_source(rim); c.arc(0, 0, 330, 0, 2 * math.pi); c.fill()
            c.restore()

    def light(self, F):
        t = F.t
        with F.layer(1.0) as (c, g):
            fl = 0.85 + 0.15 * noise(t * 5, 2.0) if self.fire_on else 0
            if self.fire_on:
                fx.room_light(c, -100, 1250, 900, (1.0, 0.45, 0.15), 0.10 * fl)
            fx.room_light(c, 740, 900, 700, (0.45, 0.55, 0.9), 0.05)
            fx.dust(c, t, self.chair_x - 330, 700, self.chair_x - 120, 1380, n=26, a=0.35, seed=5)


class Apartment(Set):
    """1976, night, rain. Kitchen (x 0..1080) with a bare bulb over the table | wall | TV room (x 1200..2300)"""
    name = "apartment"
    grade = "past"
    floor = 1400.0
    TABLE_X = 640.0
    TV_X = 2140.0

    def back(self, F):
        t = F.t
        rain = float(self.opt("rain", 0.8))
        with F.layer(0.6) as (c, g):
            for wx in (270, 1520):
                c.save(); rr(c, wx, 520, 260, 360, 4); c.clip()
                _fill_grad(c, 0, 520, 0, 880, [(0, 0.04, 0.05, 0.10), (1, 0.08, 0.09, 0.15)]); c.paint()
                for i in range(7):
                    bx = wx + i * 40 - 10
                    bh = 120 + 140 * rand(i, wx)
                    _rect(c, bx, 880 - bh, 36, bh, (0.03, 0.03, 0.05))
                    for k in range(int(bh // 22)):
                        if rand(i * 31 + k, wx + 3) > 0.7:
                            _rect(c, bx + 10, 880 - bh + 8 + k * 22, 8, 10, (1, 0.8, 0.5), 0.35)
                c.restore()
        with F.layer(1.0) as (c, g):
            # kitchen wall: faded wallpaper stripes (night)
            _fill_grad(c, 0, 0, 0, 1400, [(0, 0.09, 0.085, 0.07), (1, 0.15, 0.13, 0.10)])
            c.rectangle(-600, -200, 1780, 1600); c.rectangle(270, 520, 260, 360)
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
            for i in range(-12, 32):
                _rect(c, i * 52, -200, 18, 1600, (1, 0.9, 0.6), 0.025)
            # tv room wall: 70s orange-brown wallpaper with a big flower pattern, lit by the lamp + the TV
            _fill_grad(c, 0, 0, 0, 1400, [(0, 0.10, 0.06, 0.035), (1, 0.19, 0.11, 0.06)])
            c.rectangle(1180, -200, 1500, 1600); c.rectangle(1520, 520, 260, 360)
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
            for i in range(9):
                for k in range(9):
                    px, py = 1230 + i * 130 + (k % 2) * 65, -100 + k * 160
                    if 1500 < px < 1800 and 500 < py < 900:
                        continue
                    c.arc(px, py, 34, 0, 2 * math.pi); c.set_source_rgba(1.0, 0.65, 0.3, 0.05); c.fill()
                    c.arc(px, py, 12, 0, 2 * math.pi); c.set_source_rgba(0.0, 0.0, 0.0, 0.10); c.fill()
            # a framed poster
            rr(c, 1880, 600, 170, 230, 4); c.set_source_rgb(0.30, 0.20, 0.12); c.fill()
            rr(c, 1892, 612, 146, 206, 2); _fill_grad(c, 0, 612, 0, 818, [(0, 0.55, 0.25, 0.10), (1, 0.20, 0.08, 0.05)]); c.fill()
            c.arc(1965, 700, 40, 0, 2 * math.pi); c.set_source_rgba(1.0, 0.8, 0.4, 0.5); c.fill()
            for wx in (270, 1520):
                c.set_source_rgb(0.20, 0.14, 0.09); rr(c, wx - 14, 506, 288, 388, 6); rr(c, wx, 520, 260, 360, 4)
                c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.fill(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
                _rect(c, wx + 125, 520, 10, 360, (0.20, 0.14, 0.09))
                for i in range(int(18 * rain)):
                    dx = wx + 260 * rand(i, wx + 20)
                    sp = 40 + 80 * rand(i, wx + 21)
                    dy = 520 + ((rand(i, wx + 22) * 360 + t * sp) % 380) - 20
                    _line(c, [(dx, dy), (dx + 1, dy + 16 + 20 * rand(i, wx + 23))], (0.7, 0.8, 0.95), 2, 0.3)
            # floor
            _fill_grad(c, 0, 1400, 0, 2000, [(0, 0.10, 0.085, 0.07), (1, 0.02, 0.02, 0.02)])
            c.rectangle(-600, 1400, 3300, 700); c.fill()
            for i in range(-8, 40):
                _line(c, [(i * 90, 1400), (i * 90 - 260, 2000)], (0, 0, 0), 2, 0.2)
            # kitchen things
            door(c, -60, 1400, open_k=float(Track.of(self.opt("door", 0.0))(t)))
            wall_calendar(c, 840, 560, str(self.opt("year", "1976")))
            wall_clock(c, 1000, 470, t + 3600 * 23, speed=60.0)
            # fridge
            rr(c, 140, 900, 160, 500, 26); c.set_source_rgb(0.62, 0.60, 0.52); c.fill()
            _rect(c, 140, 1060, 160, 4, (0.3, 0.3, 0.28)); _rect(c, 270, 960, 8, 70, (0.4, 0.4, 0.38))
            # counter + sink
            _rect(c, 960, 1080, 220, 320, (0.22, 0.18, 0.13)); _rect(c, 950, 1068, 240, 16, (0.48, 0.45, 0.40))
            # wall between the rooms (thick)
            _fill_grad(c, 1100, 0, 1200, 0, [(0, 0.05, 0.045, 0.04), (0.5, 0.09, 0.08, 0.07), (1, 0.04, 0.04, 0.04)])
            c.rectangle(1100, -200, 100, 1640); c.fill()
            # TV room things
            couch(c, 1400, 1400, w=470, col=(0.36, 0.22, 0.13), seat_h=80)
            # side table + lamp at the couch end
            _rect(c, 1290, 1250, 90, 150, (0.20, 0.12, 0.07))
            c.move_to(1300, 1130); c.line_to(1370, 1130); c.line_to(1385, 1060); c.line_to(1285, 1060); c.close_path()
            c.set_source_rgb(0.85, 0.62, 0.30); c.fill()
            _rect(c, 1330, 1130, 10, 120, (0.4, 0.3, 0.2))
            fx.glow_dot(g, 1335, 1095, 150, (1.0, 0.7, 0.35), 0.45)
            crt_tv(c, g, self.TV_X, 1400, t)
            # coffee table + bottles
            _rect(c, 1930, 1280, 150, 14, (0.25, 0.16, 0.09)); _rect(c, 1940, 1294, 10, 106, (0.18, 0.11, 0.06)); _rect(c, 2060, 1294, 10, 106, (0.18, 0.11, 0.06))
            for i, bx in enumerate((1945, 1985, 2030)):
                rr(c, bx, 1210, 18, 70, 6); c.set_source_rgba(0.25, 0.45, 0.2, 0.9); c.fill()
                _rect(c, bx + 5, 1192, 8, 20, (0.25, 0.45, 0.2), 0.9)
            # kitchen table + chair, under the bulb
            chair(c, self.TABLE_X - 150, 1400, f=1, s=0.92)

    def front(self, F):
        t = F.t
        with F.layer(1.0) as (c, g):
            kitchen_table(c, self.TABLE_X, 1400, w=300, h=200)
            if self.opt("book", True):
                c.save(); c.translate(self.TABLE_X - 30, 1196); c.scale(1, 0.32)
                rr(c, -60, -40, 120, 80, 4); c.set_source_rgb(0.92, 0.88, 0.78); c.fill(); c.restore()
                _line(c, [(self.TABLE_X - 30, 1183), (self.TABLE_X - 30, 1209)], (0.6, 0.55, 0.5), 2)
                k = float(Track.of(self.opt("book_glow", 0.0))(t))
                if k > 0:
                    fx.glow_dot(g, self.TABLE_X - 30, 1190, 70 + 50 * k, (1.0, 0.74, 0.32), 0.45 * k)
                    fx.room_light(c, self.TABLE_X - 30, 1190, 260, (1.0, 0.72, 0.32), 0.14 * k)
        with F.layer(1.35) as (c, g):
            _fill_grad(c, 1100, 0, 1230, 0, [(0, 0.01, 0.01, 0.01), (1, 0.02, 0.02, 0.02)])
            c.rectangle(1110, -300, 120, 2400); c.fill()

    def light(self, F):
        t = F.t
        with F.layer(1.0) as (c, g):
            bx = bare_bulb(c, g, self.TABLE_X - 20, -200, 860, t)
            fx.light_cone(c, g, bx, 880, 60, 560, 520, col=(1.0, 0.80, 0.50), a=0.22)
            fx.light_pool(c, self.TABLE_X, 1200, 260, 26, a=0.45)
            fx.dust(c, t, bx - 200, 900, bx + 200, 1380, n=30, seed=8)
            k = 0.6 + 0.4 * (0.5 + 0.5 * noise(t * 7, 4.0))
            fx.room_light(c, self.TV_X - 17, 1160, 820, (0.45, 0.6, 1.0), 0.16 * k)
            fx.room_light(c, 1335, 1100, 620, (1.0, 0.62, 0.30), 0.10)
            fx.light_pool(c, 1335, 1250, 70, 10, a=0.4)
            # cigarette haze in the TV room
            fx.smoke(c, t, (1700, 1150), rate=2.0, life=6.0, rise=40, spread=80, size=40, a=0.05, seed=3.0, wind=10)


class Stairs(Set):
    """the metaphor world: one glowing gold block per night, a staircase from a stormy night to a sunrise
    above the clouds. Blocks are placed over time (spec 'blocks': n visible at t, 'grow': [[t, n], ...]),
    can break ('break': [t, first_index, count]), storm ('storm': 0..1, 'strikes': [t, ...]), sky phase
    ('sky': night | storm | dawn | sunrise, or a [[t, value 0..1]] track: 0 night .. 1 sunrise)."""
    name = "stairs"
    grade = "storm"
    X0, Y0 = 120.0, 1500.0
    STEP_W, STEP_H = 120.0, 64.0

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.n = int(self.opt("n", 60))
        self.grow = Track.of(self.opt("grow", [[0, self.n]]), default_ease="linear")
        br = self.opt("break")
        self.breaks = [tuple(b) for b in (br if br and isinstance(br[0], list) else ([br] if br else []))]
        self.sky = Track.of(self.opt("sky", 0.0), default_ease="sine_inout")
        self.storm = Track.of(self.opt("storm", 0.0))
        self.strikes = list(self.opt("strikes", []))
        self.summit = int(self.opt("summit", 0))
        self.grade = self.opt("grade", "storm")

    def block_xy(self, i):
        return self.X0 + i * self.STEP_W, self.Y0 - i * self.STEP_H

    def broken(self, i, t):
        for (tb, first, cnt) in self.breaks:
            if first <= i < first + cnt and t >= tb:
                return tb
        return None

    def visible(self, t):
        return int(self.grow(t))

    def ground(self, x, t=None):
        """the top of the block under x (staircase); far left = the dark ground"""
        i = int(math.floor((x - self.X0 + self.STEP_W / 2) / self.STEP_W))
        t = self._t if t is None else t
        k = float(self.grow(t))
        n = int(k)
        if i < 0:
            return self.Y0 + self.STEP_H * 0.5
        if self.summit and i >= self.summit:
            return self.block_xy(self.summit)[1] - self.STEP_H * 0.5
        if i >= n and n < self.n:
            # past the last placed block: stand on it, and rise with the block being placed right now, so a
            # runner glides up instead of popping 64 px when the next block appears (owner 2026-12-14: smoother)
            base = self.block_xy(n - 1)[1] - self.STEP_H * 0.5 if n >= 1 else self.Y0 + self.STEP_H * 0.5
            nxt = self.block_xy(n)[1] - self.STEP_H * 0.5
            if self.broken(n - 1, t) is None:
                return lerp(base, nxt, smoothstep(0.0, 1.0, k - n))
        i = min(i, n - 1)
        while i >= 0 and self.broken(i, t) is not None:
            i -= 1
        if i < 0:
            return self.Y0 + self.STEP_H * 0.5
        return self.block_xy(i)[1] - self.STEP_H * 0.5

    _t = 0.0

    def sky_cols(self, k):
        night = ((0.02, 0.025, 0.06), (0.05, 0.06, 0.12), (0.10, 0.10, 0.18))
        storm = ((0.04, 0.045, 0.06), (0.09, 0.10, 0.13), (0.14, 0.15, 0.19))
        dawn = ((0.10, 0.07, 0.22), (0.55, 0.26, 0.32), (0.98, 0.62, 0.32))
        sunrise = ((0.22, 0.20, 0.42), (0.95, 0.55, 0.36), (1.0, 0.82, 0.52))
        stops = [night, storm, dawn, sunrise]
        k = clamp(k) * 3
        i = min(2, int(k))
        u = k - i
        return tuple(mixc(a, b, u) for a, b in zip(stops[i], stops[i + 1]))

    def back(self, F):
        t = F.t
        self._t = t
        k = self.sky(t)
        top, mid, low = self.sky_cols(k)
        with F.screen() as (c, g):
            _fill_grad(c, 0, 0, 0, H, [(0, *top), (0.55, *mid), (1, *low)])
            c.paint()
        with F.layer(0.15) as (c, g):
            if k < 0.6:
                fx.stars(c, g, t, -800, -2600, 2000, 1500, n=140, seed=4.0, a=clamp(1 - k * 1.8))
            if k > 0.55 and not self.opt("sun_screen"):
                sx, sy = float(self.opt("sun_x", 3400)), float(self.opt("sun_y", -300))
                fx.sun(c, g, sx, sy, 110, a=smoothstep(0.55, 0.9, k))
        if k > 0.55 and self.opt("sun_screen"):
            # the sun is at infinity: fixed on screen (it rises a little with the sky phase)
            with F.screen() as (c, g):
                sx, sy = map_xy(*self.opt("sun_screen"))
                fx.sun(c, g, sx, sy + 160 * H / 1920.0 * (1 - smoothstep(0.55, 1.0, k)), 78,
                       a=0.85 * smoothstep(0.55, 0.9, k))
        storm = self.storm(t)
        with F.layer(0.35) as (c, g):
            if storm > 0.02:
                for i in range(7):
                    cx = -600 + i * 420 + 30 * math.sin(t * 0.2 + i)
                    cy = -1200 + 300 * rand(i, 9.0)
                    rg = cairo.RadialGradient(cx, cy, 0, cx, cy, 520)
                    rg.add_color_stop_rgba(0, 0.18, 0.19, 0.24, 0.55 * storm)
                    rg.add_color_stop_rgba(1, 0.18, 0.19, 0.24, 0)
                    c.set_source(rg); c.arc(cx, cy, 520, 0, 2 * math.pi); c.fill()
        with F.layer(0.5) as (c, g):
            # the far-away world we left: a dark city line with the lit TV window
            _fill_grad(c, 0, 1500, 0, 2400, [(0, 0.03, 0.03, 0.05), (1, 0.0, 0.0, 0.0)])
            c.rectangle(-1500, 1500, 5000, 2000); c.fill()
            for i in range(26):
                bx = -1400 + i * 160
                bh = 140 + 220 * rand(i, 2.0)
                _rect(c, bx, 1500 - bh, 150, bh, (0.025, 0.025, 0.04))
                for kk in range(5):
                    if rand(i * 7 + kk, 4.0) > 0.6:
                        _rect(c, bx + 20 + 25 * kk, 1500 - bh + 30 + 18 * (kk % 3), 12, 14, (1, 0.75, 0.45), 0.4)
            _rect(c, 262, 1352, 60, 44, (0.45, 0.6, 1.0), 0.5 + 0.3 * noise(t * 6, 1))
            fx.glow_dot(g, 292, 1374, 60, (0.5, 0.65, 1.0), 0.35 + 0.2 * noise(t * 6, 1))
        # cloud sea high up
        with F.layer(0.7) as (c, g):
            cy = self.block_xy(self.summit or 40)[1] + 260
            lit = smoothstep(0.4, 1.0, k)
            top_c = mixc((0.35, 0.33, 0.42), (1.0, 0.82, 0.62), lit)
            bot_c = mixc((0.10, 0.10, 0.16), (0.60, 0.36, 0.34), lit)
            fx.cloud_band(c, -1400, 4600, cy + 140, 1400, t, seed=1.0, top=mixc(top_c, bot_c, 0.3), bottom=bot_c, a=0.95, drift=8)
        with F.layer(0.9) as (c, g):
            cy = self.block_xy(self.summit or 40)[1] + 330
            fx.cloud_band(c, -1400, 4600, cy + 120, 1600, t, seed=2.0, top=top_c, bottom=bot_c, a=1.0, drift=14, lumps=14)
        with F.layer(1.0) as (c, g):
            # dark ground under the stairs
            _fill_grad(c, 0, self.Y0, 0, self.Y0 + 600, [(0, 0.06, 0.06, 0.07), (1, 0.0, 0.0, 0.0)])
            c.rectangle(-1400, self.Y0 + self.STEP_H * 0.5, 2000, 900); c.fill()
            self.draw_blocks(c, g, t)

    def draw_blocks(self, c, g, t):
        n = self.visible(t)
        grow = self.grow
        last = min(n + 1, self.n)
        if self.summit:
            last = min(last, self.summit)
        for i in range(last):
            x, y = self.block_xy(i)
            tb = self.broken(i, t)
            if tb is not None:
                fx.debris(c, g, t, tb, (x, y), n=10, seed=i * 1.7, size=self.STEP_W * 0.5)
                continue
            # pop-in of the newest block
            frac = grow(t) - i
            if frac <= 0:
                continue
            s = ease("back_out", clamp(frac * 1.0)) if frac < 1 else 1.0
            a = clamp(frac * 2)
            # body of the step = a column down to the ground, the glowing block on top
            _fill_grad(c, 0, y, 0, self.Y0 + 300, [(0, 0.20, 0.14, 0.06, 0.9 * a), (1, 0.0, 0.0, 0.0, 0.0)])
            c.rectangle(x - self.STEP_W / 2, y + self.STEP_H * 0.45, self.STEP_W, self.Y0 + 300 - y); c.fill()
            crack = 0.0
            for (tb2, first, cnt) in self.breaks:
                if first <= i < first + cnt and tb2 - 0.6 < t < tb2:
                    crack = (t - tb2 + 0.6) / 0.6
            c.save(); c.translate(x, y); c.scale(1, self.STEP_H / self.STEP_W); c.translate(-x, -y)
            gold_block(c, None, x, y, self.STEP_W * 0.98 * s, a, crack=crack)
            c.restore()
            fx.glow_dot(g, x, y, self.STEP_W * 0.9, (1.0, 0.72, 0.30), 0.45 * a)
        if self.summit:
            self.draw_summit(c, g, t)

    def draw_summit(self, c, g, t):
        """the peak: a jagged rock plateau rising out of the clouds, rim-lit by the sun behind it"""
        x, y = self.block_xy(self.summit)
        top = y - self.STEP_H * 0.5
        x0 = x - self.STEP_W / 2
        k = self.sky(t)
        # the plateau edge (where the stairs arrive) -> flat top -> a crag on the right -> falls into the clouds
        pts = [(x0 - 10, top + 4), (x0 + 120, top - 6), (x0 + 330, top - 10), (x0 + 470, top - 4), (x0 + 560, top - 58),
               (x0 + 610, top - 150), (x0 + 660, top - 96), (x0 + 720, top - 120), (x0 + 800, top - 20),
               (x0 + 980, top + 120), (x0 + 1180, top + 380), (x0 + 1300, top + 700)]
        left = [(x0 - 120, top + 700), (x0 - 60, top + 300), (x0 - 30, top + 90)]
        c.move_to(*left[0])
        for px, py in left[1:] + pts:
            c.line_to(px, py)
        c.close_path()
        _fill_grad(c, x0, 0, x0 + 1100, 0, [(0, 0.13, 0.09, 0.10), (0.5, 0.08, 0.06, 0.08), (1, 0.05, 0.04, 0.06)])
        c.fill()
        # rock facets
        for i, (ax, ay, bx, by) in enumerate([(80, 60, 220, 300), (300, 30, 260, 420), (520, -20, 640, 260),
                                              (700, -60, 820, 200), (900, 150, 1000, 420)]):
            _line(c, [(x0 + ax, top + ay), (x0 + bx, top + by)], (0, 0, 0), 4, 0.25)
        # rim light from the sunrise along the top
        c.move_to(*pts[0])
        for px, py in pts[1:9]:
            c.line_to(px, py)
        c.set_source_rgba(1.0, 0.80, 0.52, 0.35 + 0.5 * smoothstep(0.5, 1.0, k)); c.set_line_width(4); c.stroke()
        fx.glow_dot(g, x0 + 400, top, 420, (1.0, 0.7, 0.4), 0.12 + 0.12 * smoothstep(0.5, 1.0, k))

    def front(self, F):
        if not self.summit:
            return
        t = F.t
        k = self.sky(t)
        lit = smoothstep(0.4, 1.0, k)
        top_c = mixc((0.35, 0.33, 0.42), (1.0, 0.84, 0.66), lit)
        bot_c = mixc((0.10, 0.10, 0.16), (0.66, 0.40, 0.38), lit)
        with F.layer(1.12) as (c, g):
            sx, cy = self.block_xy(self.summit)
            fx.cloud_band(c, sx - 160, sx + 1900, cy + 300, 1500, t, seed=5.0, top=top_c, bottom=bot_c, a=0.97,
                          drift=20, lumps=9)

    def light(self, F):
        t = F.t
        storm = self.storm(t)
        with F.screen() as (c, g):
            if storm > 0:
                fx.rain(c, t, storm, wind=-0.22, cam_x=F.cam.at(t)[0])
        with F.layer(1.0) as (c, g):
            k = self.sky(t)
            if k > 0.7:
                x, y = self.block_xy(self.summit or 40)
                fx.sparks(c, g, t, x - 200, x + 700, y - 20, n=36, rise=60, life=4.0, seed=3.0)
            for i, ts in enumerate(self.strikes):
                st = ts if not isinstance(ts, (list, tuple)) else ts[0]
                tx = None if not isinstance(ts, (list, tuple)) else ts[1]
                bi = self.breaks[0][1] if self.breaks else 10
                x, y = self.block_xy(bi)
                if tx is not None:
                    x = tx
                F.flash = max(F.flash, fx.lightning(c, g, t, st, x - 300 + 200 * rand(i, 2), y - 1500, x, y - 20, seed=i + 1.0))


# ------------------------------------------------------------------ city sets (2026-12-14, owner: "we are getting there")
NEON = {"pink": (1.0, 0.25, 0.55), "gold": (1.0, 0.78, 0.30), "teal": (0.25, 0.85, 1.0), "red": (1.0, 0.18, 0.15),
        "blue": (0.30, 0.50, 1.0), "green": (0.35, 1.0, 0.55), "purple": (0.75, 0.35, 1.0), "white": (1.0, 0.96, 0.90)}


def neon_color(v):
    """a neon colour by name (pink, gold, teal, red, blue, green, purple, white) or as [r, g, b]"""
    if isinstance(v, str):
        return NEON.get(v.lower(), NEON["pink"])
    return tuple(float(c) for c in v)


def neon_text(ctx, glow, x, y, text, size, col, t, seed=0.0, flicker=True, a=1.0):
    """a neon sign: glass tube letters with a hot core, a coloured glow and the odd flicker"""
    on = 1.0
    if flicker:
        n = noise(t * 3.1, seed)
        on = 0.25 if n > 0.82 else (0.85 + 0.15 * math.sin(t * 40 + seed))
    ctx.save()
    ctx.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    e = ctx.text_extents(text)
    ctx.move_to(x - e.x_advance / 2, y)
    ctx.text_path(text)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(col[0], col[1], col[2], 0.35 * on * a); ctx.set_line_width(size * 0.16); ctx.stroke_preserve()
    ctx.set_source_rgba(min(1, col[0] * 0.5 + 0.6), min(1, col[1] * 0.5 + 0.6), min(1, col[2] * 0.5 + 0.6), on * a)
    ctx.set_line_width(size * 0.05); ctx.stroke()
    ctx.restore()
    if glow is not None:
        glow.save()
        glow.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        glow.set_font_size(size)
        glow.move_to(x - e.x_advance / 2, y); glow.text_path(text)
        lum = 0.3 * col[0] + 0.59 * col[1] + 0.11 * col[2]          # bright colours (gold, white) bloom less
        ga = 0.9 * min(1.0, 0.42 / max(lum, 0.2))
        glow.set_source_rgba(col[0], col[1], col[2], ga * on * a); glow.set_line_width(size * 0.30); glow.stroke()
        glow.restore()
    return on, e.x_advance


def banker_lamp(ctx, glow, x, y, on=1.0):
    """green-shaded desk lamp standing on a desk top at y"""
    _rect(ctx, x - 26, y - 8, 52, 8, (0.55, 0.42, 0.20))
    _line(ctx, [(x, y - 8), (x, y - 70)], (0.62, 0.48, 0.24), 5)
    ctx.move_to(x - 50, y - 64); ctx.curve_to(x - 44, y - 96, x + 44, y - 96, x + 50, y - 64); ctx.close_path()
    ctx.set_source_rgb(0.06, 0.32, 0.18); ctx.fill()
    if on > 0:
        fx.light_cone(ctx, glow, x, y - 66, 90, 190, 66, col=(1.0, 0.85, 0.55), a=0.17 * on, bloom=0.32 * on)
        fx.light_pool(ctx, x, y - 2, 120, 10, a=0.32 * on)


def crt_monitor(ctx, glow, x, y, t, col=(0.35, 1.0, 0.55), on=1.0, seed=0.0):
    """a beige 80s computer on a desk top at y (x = centre); the screen glows and scrolls"""
    rr(ctx, x - 70, y - 130, 140, 118, 10); ctx.set_source_rgb(0.62, 0.58, 0.50); ctx.fill()
    _rect(ctx, x - 90, y - 14, 180, 14, (0.55, 0.52, 0.45))
    rr(ctx, x - 56, y - 118, 112, 86, 8); ctx.set_source_rgb(0.03, 0.05, 0.04); ctx.fill()
    if on > 0:
        for i in range(7):
            ln = 20 + 70 * rand(i + int(t * 2), seed)
            _rect(ctx, x - 48, y - 110 + i * 11, ln, 4, col, 0.75 * on)
        fx.glow_dot(glow, x, y - 76, 90, col, 0.30 * on)


def swivel_chair(ctx, x, floor, f=1, s=1.0):
    ctx.save(); ctx.translate(x, floor); ctx.scale(s * f, s)
    _line(ctx, [(0, 0), (0, -120)], (0.15, 0.15, 0.17), 8)
    for dx in (-40, 40):
        _line(ctx, [(0, -6), (dx, 0)], (0.15, 0.15, 0.17), 6)
    rr(ctx, -62, -142, 124, 26, 10); ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.fill()
    rr(ctx, -74, -330, 26, 200, 10); ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.fill()
    ctx.restore()


class Office(Set):
    """1984 office at night: window wall with blinds on the city, desks with green lamps and glowing computers,
    a fluorescent tube that flickers. Desks at x 360 / 1160 / 1960 (top y 1200), chairs face right."""
    name = "office"
    grade = "night"
    floor = 1400.0
    DESKS = (360.0, 1160.0, 1960.0)

    def seats(self):
        out = {}
        for i, dx in enumerate(self.DESKS):
            out["desk%d" % (i + 1)] = {"seat": [dx - 150, 1262], "desk": [dx - 40, 1192]}
        return out

    def back(self, F):
        t = F.t
        lit = self.opt("lamps", [1, 0, 0])
        with F.layer(0.55) as (c, g):
            for i in range(4):
                wx = -260 + i * 640
                city_window(c, g, wx, 260, 560, 820, t, seed=4.0 + i, rain=float(self.opt("rain", 0.0)), moon=(i == 1),
                            frame=(0.10, 0.11, 0.13))
        with F.layer(0.85) as (c, g):
            # blinds over the windows: half open slats
            for i in range(4):
                wx = -260 + i * 640
                for k in range(26):
                    sy = 270 + k * 31
                    _rect(c, wx, sy, 560, 17, (0.16, 0.16, 0.19), 0.88)
                    _rect(c, wx, sy + 17, 560, 2, (0.35, 0.38, 0.45), 0.5)
                _line(c, [(wx + 80, 262), (wx + 80, 1080)], (0.7, 0.7, 0.75), 1.5, 0.5)
            # wall under the windows, columns
            _fill_grad(c, 0, 1090, 0, 1400, [(0, 0.10, 0.11, 0.13), (1, 0.06, 0.06, 0.08)])
            c.rectangle(-900, 1090, 3600, 320); c.fill()
            for i in range(5):
                _rect(c, -330 + i * 640, 180, 70, 1230, (0.08, 0.085, 0.10))
            _rect(c, -900, 150, 3600, 110, (0.07, 0.075, 0.09))
            # wall clock on a column
            wall_clock(c, 950, 330, t * 50 + 23 * 3600 + 1800, speed=1.0)
        with F.layer(1.0) as (c, g):
            _fill_grad(c, 0, 1400, 0, 2000, [(0, 0.12, 0.13, 0.16), (1, 0.03, 0.03, 0.04)])
            c.rectangle(-900, 1400, 3600, 700); c.fill()
            # filing cabinet + water cooler
            rr(c, 2260, 1000, 170, 400, 6); c.set_source_rgb(0.30, 0.31, 0.33); c.fill()
            for k in range(4):
                _rect(c, 2275, 1015 + k * 96, 140, 84, (0.36, 0.37, 0.40)); _rect(c, 2325, 1050 + k * 96, 40, 8, (0.6, 0.6, 0.62))
            for i, dx in enumerate(self.DESKS):
                on = float(lit[i]) if i < len(lit) else 0.0
                soft_shadow(c, dx, 1405, 230, 26, 0.5)
                swivel_chair(c, dx - 160, 1400, 1, 0.92)
                crt_monitor(c, g, dx + 60, 1200, t, on=on if self.opt("screens", True) else 0.0, seed=i * 3.0,
                            col=(1.0, 0.72, 0.25) if self.opt("screen") == "amber" else (0.35, 1.0, 0.55))
                banker_lamp(c, g, dx - 120, 1200, on=on)

    def front(self, F):
        with F.layer(1.0) as (c, g):
            for i, dx in enumerate(self.DESKS):
                _rect(c, dx - 220, 1196, 440, 22, (0.30, 0.20, 0.12))
                _rect(c, dx - 220, 1218, 440, 8, (0.20, 0.13, 0.08))
                _rect(c, dx + 120, 1226, 100, 174, (0.24, 0.16, 0.10))
                _rect(c, dx - 214, 1226, 16, 174, (0.22, 0.15, 0.09))
                # paper stack
                for k in range(5):
                    _rect(c, dx - 40 + k * 2, 1186 - k * 4, 90, 4, (0.92, 0.90, 0.84))

    def light(self, F):
        t = F.t
        with F.layer(1.0) as (c, g):
            # moonlight through the blinds: slanted stripes on the floor
            c.save(); c.set_operator(cairo.OPERATOR_ADD)
            for k in range(9):
                y0 = 1420 + k * 34
                c.move_to(-200 + k * 60, y0); c.line_to(2400 + k * 60, y0); c.line_to(2440 + k * 60, y0 + 14)
                c.line_to(-160 + k * 60, y0 + 14); c.close_path()
                c.set_source_rgba(0.45, 0.55, 0.85, 0.05); c.fill()
            c.restore()
            # one fluorescent tube that flickers
            fl = 0.15 if noise(t * 4.0, 2.0) > 0.7 else 1.0
            for i, tx in enumerate((500, 1500)):
                k = fl if i == 1 else 1.0
                _rect(c, tx - 160, 160, 320, 14, (0.9, 0.95, 1.0), 0.5 + 0.5 * k)
                fx.light_cone(c, g, tx, 174, 300, 900, 1200, col=(0.75, 0.85, 1.0), a=0.05 * k)
            fx.dust(c, t, 0, 300, 2200, 1350, n=30, a=0.25, seed=12)


class Street(Set):
    """a rainy night street: skyline, brick facades with lit windows, streetlamps, the bar's neon sign, wet sidewalk
    with reflections and puddles, steam from the road. The sidewalk (y 1400) runs from x -1500 to 4500."""
    name = "street"
    grade = "night"
    floor = 1400.0

    def back(self, F):
        t = F.t
        neon = neon_color(self.opt("neon", (1.0, 0.25, 0.55)))
        with F.screen() as (c, g):
            _fill_grad(c, 0, 0, 0, H, [(0, 0.02, 0.025, 0.06), (0.6, 0.07, 0.06, 0.12), (1, 0.16, 0.09, 0.14)])
            c.paint()
        with F.layer(0.3) as (c, g):
            for i in range(30):
                bx = -1600 + i * 170
                bh = 380 + 520 * rand(i, 31.0)
                _rect(c, bx, 1250 - bh, 160, bh + 400, (0.04, 0.045, 0.08))
                for k in range(int(bh // 40)):
                    if rand(i * 13 + k, 32.0) > 0.78:
                        _rect(c, bx + 20 + 40 * (k % 3), 1250 - bh + 20 + k * 36, 14, 18, (1, 0.8, 0.5), 0.35)
        with F.layer(0.65) as (c, g):
            for i in range(16):
                bx = -1400 + i * 400
                bh = 620 + 260 * rand(i, 33.0)
                col = mixc((0.13, 0.07, 0.06), (0.09, 0.08, 0.10), rand(i, 34.0))
                _rect(c, bx, 1400 - bh, 390, bh, col)
                for r in range(int((bh - 120) // 110)):
                    for q in range(3):
                        lit = rand(i * 31 + r * 7 + q, 35.0)
                        wc = (1.0, 0.78, 0.45) if lit > 0.55 else (0.05, 0.05, 0.08)
                        _rect(c, bx + 40 + q * 115, 1400 - bh + 50 + r * 110, 70, 80, wc, 0.65 if lit > 0.55 else 1.0)
                # fire escape
                if rand(i, 36.0) > 0.5:
                    for r in range(3):
                        _line(c, [(bx + 30, 1400 - bh + 170 + r * 220), (bx + 260, 1400 - bh + 170 + r * 220)], (0.02, 0.02, 0.03), 6)
                        _line(c, [(bx + 40, 1400 - bh + 170 + r * 220), (bx + 240, 1400 - bh + 380 + r * 220)], (0.02, 0.02, 0.03), 4)
        with F.layer(1.0) as (c, g):
            # the front row of shops along the sidewalk
            for i in range(9):
                sx = -1500 + i * 700
                _rect(c, sx, 700, 690, 700, (0.16, 0.09, 0.07) if i % 2 else (0.11, 0.10, 0.12))
                _rect(c, sx + 60, 1010, 420, 300, (0.95, 0.70, 0.40), 0.18 + 0.10 * rand(i, 40.0))
                _rect(c, sx + 60, 1010, 420, 300, (0.0, 0.0, 0.0), 0.35)
                _rect(c, sx + 520, 1060, 110, 340, (0.07, 0.05, 0.04))
                _rect(c, sx, 960, 690, 26, (0.05, 0.04, 0.04))
            # the bar: neon sign over its door
            bx = float(self.opt("bar_x", 1520))
            _rect(c, bx - 120, 1050, 240, 350, (0.28, 0.16, 0.08))
            _rect(c, bx - 100, 1070, 200, 330, (1.0, 0.72, 0.38), 0.45)
            on, w = neon_text(c, g, bx, 920, str(self.opt("sign", "BAR")), 120, neon, t, seed=3.0)
            fx.room_light(c, bx, 900, 520, neon, 0.10 * on)
            # sidewalk + wet street
            _fill_grad(c, 0, 1400, 0, 2100, [(0, 0.10, 0.10, 0.13), (0.25, 0.05, 0.05, 0.07), (1, 0.01, 0.01, 0.02)])
            c.rectangle(-1600, 1400, 6400, 700); c.fill()
            _rect(c, -1600, 1468, 6400, 10, (0.20, 0.20, 0.22))
            # reflections of the sign and the shop windows on the wet ground
            c.save(); c.set_operator(cairo.OPERATOR_ADD)
            lg = cairo.LinearGradient(0, 1405, 0, 1800)
            lg.add_color_stop_rgba(0, neon[0], neon[1], neon[2], 0.22 * on); lg.add_color_stop_rgba(1, neon[0], neon[1], neon[2], 0)
            c.set_source(lg); c.rectangle(bx - w / 2, 1405, w, 400); c.fill()
            for i in range(9):
                sx = -1500 + i * 700
                lg = cairo.LinearGradient(0, 1405, 0, 1700)
                lg.add_color_stop_rgba(0, 1.0, 0.7, 0.4, 0.10); lg.add_color_stop_rgba(1, 1.0, 0.7, 0.4, 0)
                c.set_source(lg); c.rectangle(sx + 60, 1405, 420, 300); c.fill()
            c.restore()
            # puddles with ripples
            rain = float(self.opt("rain", 0.9))
            for i in range(10):
                px = -1200 + i * 560 + 120 * rand(i, 41.0)
                c.save(); c.translate(px, 1440 + 30 * rand(i, 42.0)); c.scale(1, 0.12)
                c.arc(0, 0, 120, 0, 2 * math.pi); c.set_source_rgba(0.55, 0.60, 0.75, 0.10); c.fill()
                for k in range(2):
                    ph = (t * 0.9 + rand(i * 3 + k, 43.0)) % 1.0
                    c.arc(0, 0, 20 + 90 * ph, 0, 2 * math.pi)
                    c.set_source_rgba(0.8, 0.85, 1.0, 0.25 * (1 - ph) * rain); c.set_line_width(5); c.stroke()
                c.restore()
            # streetlamps
            for i in range(6):
                lx = -1100 + i * 1100
                _line(c, [(lx, 1400), (lx, 820), (lx + 60, 780), (lx + 110, 790)], (0.06, 0.06, 0.07), 12)
                rr(c, lx + 88, 786, 56, 22, 6); c.set_source_rgb(0.10, 0.10, 0.11); c.fill()
                fx.glow_dot(g, lx + 116, 808, 90, (1.0, 0.78, 0.45), 0.9)

    def front(self, F):
        car = self.opt("car")
        if car is None:
            return
        cc = self.opt("car_col")
        with F.layer(1.15) as (c, g):
            x = float(car)
            c.save(); c.translate(x, 1560)
            c.move_to(-330, 0); c.curve_to(-330, -90, -260, -110, -170, -120)
            c.curve_to(-120, -200, 110, -200, 170, -120); c.curve_to(290, -110, 340, -80, 340, 0); c.close_path()
            if cc:            # a shiny show-off car (the Cadillac): paint, chrome, glass, lights
                body = CAR_COLS.get(cc, (0.55, 0.05, 0.07)) if isinstance(cc, str) else tuple(cc)
                lg = cairo.LinearGradient(0, -200, 0, 0)
                lg.add_color_stop_rgb(0, *[min(1.0, v * 1.6 + 0.08) for v in body])
                lg.add_color_stop_rgb(0.55, *body)
                lg.add_color_stop_rgb(1, *[v * 0.45 for v in body])
                c.set_source(lg); c.fill()
                c.move_to(-150, -122); c.curve_to(-110, -186, 100, -186, 150, -122); c.close_path()
                c.set_source_rgba(0.08, 0.10, 0.14, 0.92); c.fill()
                _line(c, [(-110, -170), (-40, -128)], (1, 1, 1), 5, 0.35)
                _line(c, [(-325, -40), (338, -40)], (0.92, 0.92, 0.95), 5, 0.9)      # chrome trim
                _line(c, [(-300, -118), (-180, -121)], (0.92, 0.92, 0.95), 3, 0.7)
                fx.glow_dot(g, 330, -62, 90, (1.0, 0.92, 0.7), 0.6)
                c.arc(326, -62, 10, 0, 2 * math.pi); c.set_source_rgb(1.0, 0.95, 0.8); c.fill()
                fx.glow_dot(g, -326, -66, 50, (1.0, 0.1, 0.1), 0.5)
            else:
                c.set_source_rgb(0.04, 0.04, 0.05); c.fill()
            for wx in (-200, 200):
                c.arc(wx, 0, 62, 0, 2 * math.pi); c.set_source_rgb(0.01, 0.01, 0.01); c.fill()
                if cc:
                    c.arc(wx, 0, 30, 0, 2 * math.pi); c.set_source_rgb(0.80, 0.80, 0.84); c.fill()
            if not cc:
                _line(c, [(-160, -124), (160, -124)], (0.5, 0.55, 0.7), 3, 0.5)
            c.restore()

    def light(self, F):
        t = F.t
        rain = float(self.opt("rain", 0.9))
        with F.layer(1.0) as (c, g):
            for i in range(6):
                lx = -1100 + i * 1100
                fx.light_cone(c, g, lx + 116, 806, 50, 520, 600, col=(1.0, 0.78, 0.45), a=0.16)
                fx.light_pool(c, lx + 116, 1410, 260, 22, a=0.35)
            fx.smoke(c, t, (float(self.opt("steam_x", 600)), 1500), rate=3.0, life=4.0, rise=160, spread=60, size=50,
                     a=0.06, seed=5.0, wind=14)
            fx.splashes(c, t, -1400, 4400, 1408, strength=rain, seed=6.0, n=120)
        with F.screen() as (c, g):
            if rain > 0:
                fx.rain(c, t, rain, wind=-0.15, cam_x=F.cam.at(t)[0])


class Bar(Set):
    """a bar at night: backlit bottle shelves, mirror, neon on the wall, pendant lamps over the counter, stools,
    and a leather booth (Grandpa's table). Counter front x 120-1300 (top y 1070); stools at 330 / 640 / 950
    (seat y 1188 for h 480); booth seat [1750, 1262] with the table to his right (top y 1190).
    Options: era now|old, sign (wall neon, default WHISKEY / BAR), neon (its colour), booth_sign (neon over the
    booth, default GRANDPA'S when era is now; "" for none), booth_neon (its colour, default pink)."""
    name = "bar"
    grade = "den"
    floor = 1400.0

    def seats(self):
        return {"booth": {"seat": [1750, 1262], "rest": [1880, 1186]},
                "stool1": {"seat": [330, 1188]}, "stool2": {"seat": [640, 1188]}, "stool3": {"seat": [950, 1188]}}

    def back(self, F):
        t = F.t
        neon = neon_color(self.opt("neon", (0.25, 0.85, 1.0)))
        rich = self.opt("era", "now") == "now"
        with F.layer(0.85) as (c, g):
            _fill_grad(c, 0, 0, 0, 1400, [(0, 0.05, 0.03, 0.025), (1, 0.12, 0.07, 0.04)])
            c.rectangle(-900, -300, 3600, 1800); c.fill()
            # mirror + shelves with backlit bottles
            _rect(c, 120, 420, 1180, 560, (0.10, 0.09, 0.10))
            _fill_grad(c, 120, 420, 1300, 980, [(0, 0.18, 0.16, 0.20, 0.5), (0.5, 0.06, 0.06, 0.08, 0.2), (1, 0.16, 0.14, 0.18, 0.5)])
            c.rectangle(120, 420, 1180, 560); c.fill()
            for sh in range(3):
                sy = 560 + sh * 170
                _rect(c, 110, sy, 1200, 12, (0.30, 0.20, 0.10) if not rich else (0.70, 0.52, 0.22))
                for i in range(22):
                    bxx = 140 + i * 52 + 10 * rand(i + sh * 30, 50.0)
                    hh = 80 + 50 * rand(i + sh * 30, 51.0)
                    col = [(0.85, 0.55, 0.15), (0.30, 0.55, 0.25), (0.75, 0.75, 0.80), (0.55, 0.15, 0.10)][int(rand(i + sh, 52.0) * 4)]
                    rr(c, bxx, sy - hh, 30, hh, 6); c.set_source_rgba(col[0], col[1], col[2], 0.75); c.fill()
                    _rect(c, bxx + 9, sy - hh - 22, 12, 24, col, 0.75)
                    _rect(c, bxx + 4, sy - hh + 8, 5, hh - 16, (1, 1, 1), 0.18)
                fx.glow_dot(g, 710, sy - 60, 520, (1.0, 0.70, 0.35), 0.12)
            on, w = neon_text(c, g, 710, 360, str(self.opt("sign", "WHISKEY" if rich else "BAR")), 92, neon, t, seed=7.0)
            fx.room_light(c, 710, 340, 700, neon, 0.07 * on)
            # framed photos by the booth (higher up, so the booth sign sits between them and Grandpa's head)
            for i in range(3):
                rr(c, 1600 + i * 170, 430 + 30 * (i % 2), 130, 160, 4); c.set_source_rgb(0.55, 0.42, 0.20) if rich else c.set_source_rgb(0.25, 0.18, 0.12); c.fill()
                rr(c, 1610 + i * 170, 440 + 30 * (i % 2), 110, 140, 2); c.set_source_rgb(0.12, 0.10, 0.10); c.fill()
            # the booth sign: the name over the boss's table, readable in every close-up of him (x is in this
            # far layer's coordinates: with the 0.85 parallax it lands above the booth when the camera is on him)
            bs = self.opt("booth_sign", "GRANDPA'S" if rich else None)
            if bs:
                bcol = neon_color(self.opt("booth_neon", "pink" if rich else "red"))
                bon, bw = neon_text(c, g, 1610, 880, str(bs), 58, bcol, t, seed=11.0)
                fx.room_light(c, 1610, 860, 420, bcol, 0.06 * bon)
        with F.layer(1.0) as (c, g):
            _fill_grad(c, 0, 1400, 0, 2000, [(0, 0.16, 0.09, 0.05), (1, 0.03, 0.02, 0.015)])
            c.rectangle(-900, 1400, 3600, 700); c.fill()
            for i in range(-10, 40):
                _line(c, [(i * 90, 1400), (i * 90 - 300, 2000)], (0, 0, 0), 2, 0.15)
            # the booth: tall leather back
            col = (0.38, 0.08, 0.06) if rich else (0.20, 0.14, 0.10)
            rr(c, 1600, 940, 120, 460, 30); c.set_source_rgb(*col); c.fill()
            for k in range(4):
                _line(c, [(1615, 990 + k * 90), (1705, 990 + k * 90)], (0, 0, 0), 3, 0.3)
            rr(c, 1640, 1268, 260, 50, 16); c.set_source_rgb(*col); c.fill()
            _rect(c, 1650, 1318, 240, 82, tuple(x * 0.6 for x in col))
            # the counter, front face to us (customers sit in front of it in profile)
            _fill_grad(c, 0, 1070, 0, 1400, [(0, 0.30, 0.17, 0.09), (0.08, 0.22, 0.12, 0.065), (1, 0.09, 0.05, 0.03)])
            c.rectangle(120, 1070, 1180, 330); c.fill()
            _rect(c, 100, 1052, 1220, 22, (0.42, 0.25, 0.12) if not rich else (0.36, 0.20, 0.10))
            _line(c, [(100, 1052), (1320, 1052)], GOLD if rich else (0.6, 0.45, 0.3), 3, 0.8)
            for k in range(6):
                _rect(c, 150 + k * 195, 1110, 150, 230, (0, 0, 0), 0.12)
            _line(c, [(120, 1340), (1300, 1340)], (0.70, 0.55, 0.30) if rich else (0.35, 0.35, 0.37), 8)
            # stools in front of it
            for sx in (330, 640, 950):
                _line(c, [(sx, 1210), (sx, 1400)], (0.65, 0.55, 0.35) if rich else (0.25, 0.25, 0.27), 8)
                _line(c, [(sx - 40, 1330), (sx + 40, 1330)], (0.65, 0.55, 0.35) if rich else (0.25, 0.25, 0.27), 5)
                rr(c, sx - 50, 1196, 100, 22, 10); c.set_source_rgb(*col); c.fill()

    def front(self, F):
        rich = self.opt("era", "now") == "now"
        with F.layer(1.0) as (c, g):
            # booth table with candle, whiskey and an ashtray
            _rect(c, 1840, 1186, 220, 16, (0.30, 0.18, 0.10))
            _rect(c, 1940, 1202, 20, 198, (0.20, 0.12, 0.07))
            rr(c, 1880, 1150, 30, 36, 4); c.set_source_rgba(0.9, 0.85, 0.8, 0.5); c.fill()
            _rect(c, 1883, 1166, 24, 18, (0.85, 0.50, 0.15), 0.85)
            c.save(); c.translate(1990, 1182); c.scale(1, 0.4); c.arc(0, 0, 30, 0, 2 * math.pi); c.set_source_rgb(0.35, 0.35, 0.38); c.fill(); c.restore()
            fl = 0.8 + 0.2 * noise(F.t * 6, 3.0)
            _line(c, [(2030, 1186), (2030, 1150)], (0.95, 0.90, 0.80), 10)
            fx.glow_dot(g, 2030, 1138, 44, (1.0, 0.7, 0.35), 0.5 * fl)
            c.arc(2030, 1140, 6, 0, 2 * math.pi); c.set_source_rgb(1.0, 0.85, 0.5); c.fill()
            fx.light_pool(c, 2000, 1190, 110, 12, a=0.26 * fl)
            if rich:
                _line(c, [(1840, 1186), (2060, 1186)], GOLD, 2, 0.8)

    def light(self, F):
        t = F.t
        with F.layer(1.0) as (c, g):
            for lx in (300, 700, 1100):
                _line(c, [(lx, -200), (lx, 820)], (0.05, 0.05, 0.05), 3)
                c.move_to(lx - 50, 860); c.line_to(lx - 22, 820); c.line_to(lx + 22, 820); c.line_to(lx + 50, 860); c.close_path()
                c.set_source_rgb(0.65, 0.48, 0.20); c.fill()
                fx.light_cone(c, g, lx, 860, 90, 380, 260, col=(1.0, 0.78, 0.45), a=0.22)
            fx.light_pool(c, 700, 1074, 640, 20, a=0.25)
            fx.smoke(c, t, (900, 900), rate=2.0, life=7.0, rise=30, spread=200, size=70, a=0.035, seed=9.0, wind=8)


CAR_COLS = {"red": (0.55, 0.05, 0.07), "pink": (0.80, 0.38, 0.55), "gold": (0.70, 0.52, 0.20),
            "white": (0.82, 0.82, 0.85), "blue": (0.10, 0.20, 0.45), "black": (0.05, 0.05, 0.06)}

SETS = {"den": Den, "apartment": Apartment, "stairs": Stairs, "office": Office, "street": Street, "bar": Bar}


def make(spec, seed=0):
    if isinstance(spec, str):
        spec = {"name": spec}
    cls = SETS.get(spec.get("name", "den"), Den)
    return cls(spec, seed)
