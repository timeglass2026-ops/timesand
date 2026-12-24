"""anim.sets: full-frame places with depth layers, lights and weather.

A set paints: back(F) behind the actors, front(F) in front of them, light(F) light that falls on everything
(cones, flicker, colour washes). ground(x) tells the actors where the floor is. Every set has a few options in the
shot spec ("set": {"name": "den", "fire": true, "rain": 0.6, ...}) so the same place can look different.

Sets: den (Grandpa's boss room: leather wingback, fireplace, city window, books, whiskey), apartment (1976 cutaway:
kitchen with a bare bulb | wall | TV room with the friends), stairs (the metaphor world: gold blocks from a stormy
night up through the clouds into a sunrise), office, street, bar.

Story props for the sad beats (den + apartment): "empty_chair" (seat "chair2"), "coat" (a stand with his coat and
hat; fade "on" to 0 = gone), "lamp_out" / "lamp_off" / "lamp_on" (+ "bulb_*" in the apartment kitchen), "phone"
(rotary | wall | mobile) + "ring" times. The set plays their sounds itself (Set.sounds).
"""
import math

import cairo

from .core import W, H, map_xy, clamp, lerp, mixc, rand, noise, fbm, smoothstep, ease, Track
from . import fx
from . import oldmoney as om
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
    """a library wall of leather-bound gilt volumes (owner 2026-12-21: old money everywhere)"""
    om.library(ctx, None, x, y, w, h, 0.0, seed=seed, rows=6, light=light)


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
        back = ctx.copy_path()
        ctx.set_source(lg); ctx.fill_preserve()
        ctx.set_source_rgb(0.05, 0.02, 0.015); ctx.set_line_width(3); ctx.stroke()
        # chesterfield: deep diamond buttons + brass nailheads round the wing (owner 2026-12-21, old money)
        om.chesterfield(ctx, back, -185, -560, 70, -150, col=col, step=36.0)
        # brass nailheads along the outer edge of the back
        nail = [(-153 - 21 * (k / 13.0), -58 - 428 * (k / 13.0)) for k in range(14)]
        om.nailheads(ctx, nail, r=3.0)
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
        # a row of buttons on the arm panel + a double line of brass nailheads (chesterfield, old money)
        ctx.move_to(-148, -228); ctx.line_to(76, -228); ctx.line_to(76, -114); ctx.line_to(-148, -114); ctx.close_path()
        om.chesterfield(ctx, ctx.copy_path(), -150, -228, 78, -112, col=col, step=40.0, button=3.6)
        ctx.new_path()
        om.nailheads(ctx, [(-140 + i * 22, -240) for i in range(10)], r=3.4)
        om.nailheads(ctx, [(-140 + i * 22, -116) for i in range(10)], r=3.0)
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
    ctx.restore()
    # old money (owner 2026-12-21): cut-crystal decanter + tumbler, heavy glass ashtray with a resting cigar
    tt = floor + top * s
    if whiskey:
        if ashtray:
            om.decanter(ctx, glow, x - 42 * s, tt, 0.62 * s, fill=0.6)
            om.tumbler(ctx, glow, x + 6 * s, tt, 0.78 * s, fill=0.5)
        else:
            om.tumbler(ctx, glow, x - 28 * s, tt, 0.85 * s, fill=0.5)
    if ashtray:
        om.ashtray(ctx, glow, x + 44 * s, tt, t, 0.48 * s)


def floor_lamp(ctx, glow, x, floor, t, top=760, on=True, flick=1.0):
    _line(ctx, [(x, floor), (x, top + 40)], (0.55, 0.42, 0.22), 6)
    ctx.save(); ctx.translate(x, floor); ctx.scale(1, 0.25); ctx.arc(0, 0, 40, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(0.45, 0.33, 0.18); ctx.fill()
    # shade
    ctx.move_to(x - 48, top + 70); ctx.line_to(x - 30, top); ctx.line_to(x + 30, top); ctx.line_to(x + 48, top + 70); ctx.close_path()
    on = clamp(float(on), 0.0, 1.0)                 # 0..1: a lamp can dim or die (sets' "lamp" / "lamp_out")
    edge, mid = mixc((0.26, 0.19, 0.11), (0.55, 0.38, 0.18), on), mixc((0.36, 0.28, 0.18), (0.98, 0.80, 0.50), on)
    lg = cairo.LinearGradient(x - 48, 0, x + 48, 0)
    lg.add_color_stop_rgb(0, *edge); lg.add_color_stop_rgb(0.5, *mid); lg.add_color_stop_rgb(1, *edge)
    ctx.set_source(lg); ctx.fill()
    if on > 0.01:
        fx.light_cone(ctx, glow, x, top + 70, 96, 520, floor - top - 70, col=(1.0, 0.76, 0.45), a=0.16 * flick * on)
        fx.glow_dot(glow, x, top + 40, 110, (1.0, 0.75, 0.42), 0.75 * flick * on)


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
    ctx.arc(x + dx, y_bulb, 16, 0, 2 * math.pi); ctx.set_source_rgba(0.42, 0.40, 0.37, 0.9); ctx.fill()   # dead glass
    if on > 0.01:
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


# ------------------------------------------------------------------ story props (sad beats: the empty chair, the
# coat nobody takes, the lamp that goes out, the phone that rings)
_DIE = (0.35, 1.0, 0.12, 0.9, 0.0, 0.7, 0.05, 0.45, 0.0, 0.2, 0.0, 0.0)     # a bulb dying: 12 steps over 0.5 s
_WAKE = (0.0, 0.6, 0.0, 1.0, 0.45, 1.0)                                   # a lamp switched on: 6 steps over 0.25 s


def light_switch(spec=1.0, out=None, on=None, off=None):
    """brightness 0..1 of a lamp over shot time: spec = 1 / 0 or a [[t, v], ...] track; out = the bulb flickers
    and dies, dark from that time; off = somebody switches it off at that time; on = dark until then, then it is
    switched on and flickers up. Returns k(t) (k.out / k.on / k.off for the sounds)."""
    tr = Track.of(1.0 if spec is None else (float(spec) if isinstance(spec, bool) else spec))
    o, n, f = (None if v is None else float(v) for v in (out, on, off))

    def k(t):
        v = float(tr(t))
        if n is not None:
            if t < n:
                v = 0.0
            elif t < n + 0.25:
                v *= _WAKE[min(len(_WAKE) - 1, int((t - n) / 0.25 * len(_WAKE)))]
        if f is not None and t >= f and (n is None or f > n):
            v = 0.0
        if o is not None and (n is None or o > n):
            if t >= o:
                v = 0.0
            elif t > o - 0.5:
                v *= _DIE[min(len(_DIE) - 1, int((t - (o - 0.5)) / 0.5 * len(_DIE)))]
        return clamp(v, 0.0, 1.0)
    k.out, k.on, k.off = o, n, f
    return k


RING_CYCLE = {"rotary": 2.2, "wall": 2.2, "mobile": 1.1}      # brr-brr + pause | buzz + pause


def ring_spans(spec):
    """"ring": 1.2 (one call from 1.2 s, rings 4.4 s) | [1.2, 5] | [[1.2, 5], [8, 9.5]] -> [(t0, t1), ...]"""
    if spec is None or spec is False:
        return []
    if isinstance(spec, (int, float)):
        return [(float(spec), float(spec) + 4.4)]
    if len(spec) == 2 and not any(isinstance(v, (list, tuple)) for v in spec):
        return [(float(spec[0]), float(spec[1]))]
    return [(float(a), float(b)) for a, b in spec]


def ring_at(spans, t, kind="rotary"):
    """how hard the phone shakes at t: 1 while the bell (or the buzzer) sounds, 0 in the pauses"""
    cyc = RING_CYCLE.get(kind, 2.2)
    for t0, t1 in spans:
        if t0 <= t < t1:
            u = (t - t0) % cyc
            if kind == "mobile":
                return 1.0 if u < 0.45 else 0.0
            return 1.0 if (u < 0.4 or 0.6 <= u < 1.0) else 0.0
    return 0.0


def _ring_marks(ctx, x, y, t, k, r0=34, col=(1.0, 0.93, 0.75)):
    """the little curved shake lines on both sides of a ringing phone"""
    if k <= 0:
        return
    for side in (-1, 1):
        for i in range(2):
            r = r0 + i * 16 + 3 * math.sin(t * 40 + i)
            a0 = math.pi * (0.78 if side < 0 else -0.22)
            ctx.new_sub_path()
            ctx.arc(x, y, r, a0, a0 + math.pi * 0.44)
            ctx.set_source_rgba(col[0], col[1], col[2], 0.85 * k * (1 - 0.35 * i)); ctx.set_line_width(3.2 - i)
            ctx.stroke()


def rotary_phone(ctx, glow, x, y, t, ring=0.0, s=1.0, col=(0.06, 0.055, 0.05)):
    """a heavy black desk telephone standing on a table top at y; ring 0..1 = the handset jumps on its cradle"""
    jx = 1.6 * math.sin(t * 2 * math.pi * 17) * ring
    jy = -abs(math.sin(t * 2 * math.pi * 21)) * 5 * ring
    ctx.save(); ctx.translate(x + jx, y); ctx.scale(s, s)
    # body: a rounded trapezoid with the dial on its face
    ctx.move_to(-46, 0); ctx.line_to(-36, -44); ctx.curve_to(-30, -52, 30, -52, 36, -44); ctx.line_to(46, 0); ctx.close_path()
    lg = cairo.LinearGradient(0, -52, 0, 0)
    lg.add_color_stop_rgb(0, col[0] + 0.16, col[1] + 0.15, col[2] + 0.14); lg.add_color_stop_rgb(0.35, *col); lg.add_color_stop_rgb(1, *col)
    ctx.set_source(lg); ctx.fill()
    ctx.arc(0, -22, 15, 0, 2 * math.pi); ctx.set_source_rgb(0.82, 0.78, 0.68); ctx.fill()
    for i in range(10):
        a = math.pi * (0.75 + 1.5 * i / 9.0)
        ctx.arc(10.5 * math.cos(a), -22 + 10.5 * math.sin(a), 2.4, 0, 2 * math.pi); ctx.set_source_rgb(0.12, 0.11, 0.1); ctx.fill()
    ctx.arc(0, -22, 4, 0, 2 * math.pi); ctx.set_source_rgb(0.75, 0.6, 0.3); ctx.fill()
    # handset on the cradle: two cups and the grip
    ctx.translate(0, jy)
    for cx in (-34, 34):
        ctx.save(); ctx.translate(cx, -58); ctx.scale(1, 0.55); ctx.arc(0, 0, 15, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(*col); ctx.fill()
    ctx.move_to(-38, -66); ctx.curve_to(-20, -80, 20, -80, 38, -66); ctx.line_to(30, -58); ctx.curve_to(14, -68, -14, -68, -30, -58)
    ctx.close_path(); ctx.set_source_rgb(col[0] + 0.05, col[1] + 0.05, col[2] + 0.05); ctx.fill()
    _line(ctx, [(-30, -73), (30, -73)], (1, 1, 1), 2, 0.18)
    ctx.restore()
    _ring_marks(ctx, x, y - 60 * s, t, ring, r0=58 * s)


def wall_phone(ctx, glow, x, y, t, ring=0.0, col=(0.62, 0.52, 0.30)):
    """a 1970s kitchen wall telephone (mustard plastic, rotary dial, curly cord); (x, y) = top centre"""
    jy = -abs(math.sin(t * 2 * math.pi * 21)) * 4 * ring
    dark = tuple(c * 0.62 for c in col)
    rr(ctx, x - 38, y, 76, 120, 12); ctx.set_source_rgb(*col); ctx.fill()
    rr(ctx, x - 38, y, 76, 120, 12); ctx.set_source_rgba(0, 0, 0, 0.35); ctx.set_line_width(2.5); ctx.stroke()
    ctx.arc(x + 4, y + 70, 22, 0, 2 * math.pi); ctx.set_source_rgb(0.92, 0.88, 0.76); ctx.fill()
    for i in range(10):
        a = math.pi * (0.75 + 1.5 * i / 9.0)
        ctx.arc(x + 4 + 15 * math.cos(a), y + 70 + 15 * math.sin(a), 3.1, 0, 2 * math.pi); ctx.set_source_rgb(*dark); ctx.fill()
    # handset hanging on the left side, the cord curling down under it
    hx = x - 52
    ctx.save(); ctx.translate(0, jy)
    rr(ctx, hx - 11, y - 6, 22, 140, 10); ctx.set_source_rgb(*col); ctx.fill()
    for cy in (y + 2, y + 122):
        ctx.save(); ctx.translate(hx, cy); ctx.scale(0.75, 1); ctx.arc(0, 0, 15, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(*dark); ctx.fill()
    ctx.restore()
    pts = [(hx + 2 + 9 * math.sin(i * 1.1), y + 135 + i * 7.5 + 3 * math.sin(t * 2 + i * 0.4) * (1 + 2 * ring)) for i in range(18)]
    _line(ctx, pts, dark, 3.4)
    _ring_marks(ctx, x, y + 30, t, ring, r0=62)


def mobile_phone(ctx, glow, x, y, t, ring=0.0):
    """a smartphone lying face up on a table top at y: the screen lights the room and it buzzes when it rings"""
    jx = 2.2 * math.sin(t * 2 * math.pi * 31) * ring
    ctx.save(); ctx.translate(x + jx, y)
    ctx.move_to(-38, -4); ctx.line_to(30, -4); ctx.line_to(40, -13); ctx.line_to(-28, -13); ctx.close_path()
    ctx.set_source_rgb(0.05, 0.05, 0.06); ctx.fill()
    _rect(ctx, -38, -4, 68, 4, (0.12, 0.12, 0.14))
    if ring > 0:
        ctx.move_to(-33, -6); ctx.line_to(27, -6); ctx.line_to(35, -12); ctx.line_to(-25, -12); ctx.close_path()
        ctx.set_source_rgba(0.80, 0.90, 1.0, 0.95 * ring); ctx.fill()
    ctx.restore()
    if ring > 0:
        fx.glow_dot(glow, x, y - 14, 70, (0.7, 0.85, 1.0), 0.6 * ring)
        fx.room_light(ctx, x, y - 40, 260, (0.55, 0.7, 1.0), 0.12 * ring)
        for i in range(3):                                   # buzz lines
            yy = y - 8 - i * 7
            _line(ctx, [(x - 54 - i * 3, yy), (x - 46 - i * 3, yy)], (0.85, 0.92, 1.0), 2, 0.7 * ring)
            _line(ctx, [(x + 50 + i * 3, yy), (x + 58 + i * 3, yy)], (0.85, 0.92, 1.0), 2, 0.7 * ring)


def coat_stand(ctx, x, floor, coat=1.0, hat=True, scarf=False, s=1.0, col=(0.30, 0.27, 0.26), t=0.0):
    """a bentwood coat stand; coat 0..1 = the overcoat (and the hat) still hanging on it - fade it to 0 and the
    stand is empty: somebody left and is not coming back"""
    wood, hi = (0.20, 0.12, 0.07), (0.42, 0.28, 0.15)
    ctx.save(); ctx.translate(x, floor); ctx.scale(s, s)
    for fx_ in (-1, 1):                                       # three curved feet
        ctx.move_to(0, -70); ctx.curve_to(fx_ * 20, -30, fx_ * 50, -6, fx_ * 78, 0)
        ctx.set_source_rgb(*wood); ctx.set_line_width(9); ctx.stroke()
    ctx.move_to(0, -70); ctx.line_to(4, 0); ctx.set_line_width(8); ctx.stroke()
    _rect(ctx, -6, -600, 12, 540, wood)
    _rect(ctx, -2, -600, 3, 540, hi, 0.6)
    for side in (-1, 1):                                      # hooks at the top
        ctx.move_to(0, -575); ctx.curve_to(side * 30, -580, side * 52, -560, side * 50, -536)
        ctx.curve_to(side * 49, -526, side * 40, -526, side * 40, -534)
        ctx.set_source_rgb(*wood); ctx.set_line_width(7); ctx.stroke()
    ctx.arc(0, -608, 11, 0, 2 * math.pi); ctx.set_source_rgb(*wood); ctx.fill()
    if scarf:                                                 # a red knitted scarf on the right hook
        ctx.move_to(40, -536); ctx.curve_to(56, -470, 30, -420, 52, -330); ctx.line_to(70, -334)
        ctx.curve_to(52, -420, 76, -470, 52, -540); ctx.close_path()
        ctx.set_source_rgb(0.62, 0.10, 0.10); ctx.fill()
        for i in range(6):
            _line(ctx, [(54 + i * 3, -336), (54 + i * 3, -318)], (0.62, 0.10, 0.10), 2.2)
    coat = clamp(float(coat), 0.0, 1.0)
    if coat > 0.01:
        ctx.push_group()
        ctx.save()
        sway = 0.8 * math.sin(t * 0.9)
        ctx.translate(-40, -534); ctx.rotate(math.radians(sway))
        dark, light = tuple(c * 0.6 for c in col), tuple(min(1, c * 1.45 + 0.03) for c in col)
        # the overcoat: shoulders off the hook, long body, a sleeve hanging in front
        ctx.move_to(-4, 0); ctx.curve_to(-40, 6, -58, 22, -60, 52); ctx.line_to(-70, 380); ctx.line_to(66, 380)
        ctx.line_to(58, 52); ctx.curve_to(56, 22, 38, 6, 4, 0); ctx.close_path()
        lg = cairo.LinearGradient(-70, 0, 66, 0)
        lg.add_color_stop_rgb(0, *dark); lg.add_color_stop_rgb(0.45, *col); lg.add_color_stop_rgb(1, *dark)
        ctx.set_source(lg); ctx.fill()
        ctx.move_to(58, 52); ctx.line_to(66, 380)                                         # rim light on the wool
        ctx.set_source_rgba(1.0, 0.85, 0.6, 0.30); ctx.set_line_width(3); ctx.stroke()
        ctx.move_to(-14, 4); ctx.line_to(-2, 150); ctx.line_to(12, 4)                     # lapels
        ctx.set_source_rgb(*light); ctx.set_line_width(3); ctx.stroke()
        _line(ctx, [(-2, 150), (-4, 378)], dark, 2.5)
        for by in (180, 240, 300):
            ctx.arc(8, by, 4.5, 0, 2 * math.pi); ctx.set_source_rgb(*dark); ctx.fill()
        ctx.move_to(40, 50); ctx.curve_to(58, 120, 52, 230, 50, 300); ctx.line_to(28, 302)    # sleeve
        ctx.curve_to(30, 230, 34, 130, 20, 60); ctx.close_path(); ctx.set_source_rgb(*dark); ctx.fill()
        ctx.restore()
        if hat:                                               # a fedora on the top knob
            hc = (0.30, 0.25, 0.21)
            ctx.save(); ctx.translate(0, -614); ctx.scale(1, 0.22); ctx.arc(0, 0, 56, 0, 2 * math.pi); ctx.restore()
            ctx.set_source_rgb(*hc); ctx.fill()
            ctx.move_to(-33, -616); ctx.curve_to(-33, -654, -20, -660, 0, -651); ctx.curve_to(20, -660, 33, -654, 33, -616)
            ctx.close_path()
            hg = cairo.LinearGradient(0, -660, 0, -616)
            hg.add_color_stop_rgb(0, 0.46, 0.39, 0.32); hg.add_color_stop_rgb(1, *hc)
            ctx.set_source(hg); ctx.fill()
            _rect(ctx, -33, -630, 66, 10, (0.12, 0.08, 0.07))
        ctx.pop_group_to_source(); ctx.paint_with_alpha(coat)
    ctx.restore()


def knit_shawl(ctx):
    """a cream knitted shawl draped over the top corner of a wingback's back (in the chair's own coordinates)"""
    ctx.move_to(-186, -446)
    ctx.curve_to(-190, -500, -178, -548, -146, -556)          # up the outer side to the top
    ctx.curve_to(-118, -562, -98, -540, -92, -512)            # over the top
    ctx.line_to(-76, -396)                                    # down the seat side
    ctx.curve_to(-112, -400, -150, -416, -186, -446)          # the folded lower edge
    ctx.close_path()
    lg = cairo.LinearGradient(-190, -560, -76, -400)
    lg.add_color_stop_rgb(0, 0.70, 0.64, 0.52); lg.add_color_stop_rgb(0.45, 0.90, 0.84, 0.70); lg.add_color_stop_rgb(1, 0.66, 0.60, 0.48)
    ctx.set_source(lg); ctx.fill()
    for r in range(4):                                        # knit rows
        y = -530 + r * 26
        for c in range(3 - (r == 0)):
            px = -170 + c * 24 + r * 9
            ctx.move_to(px, y); ctx.line_to(px + 6, y + 8); ctx.line_to(px + 12, y)
            ctx.set_source_rgba(0.45, 0.40, 0.32, 0.55); ctx.set_line_width(1.8); ctx.stroke()
    for i in range(11):                                       # fringe hanging from the lower edge
        u = i / 10.0
        px = -78 + (-184 + 78) * u
        py = -397 + (-445 + 397) * u - 10 * math.sin(math.pi * u)
        _line(ctx, [(px, py), (px + 1, py + 20)], (0.80, 0.74, 0.60), 2.2)


def reading_glasses(ctx, x, y, s=1.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    for cx in (-14, 14):
        ctx.save(); ctx.translate(cx, 0); ctx.scale(1, 0.45); ctx.arc(0, 0, 11, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgba(0.85, 0.9, 1.0, 0.25); ctx.fill_preserve()
        ctx.set_source_rgb(0.75, 0.6, 0.3); ctx.set_line_width(2); ctx.stroke()
    _line(ctx, [(-4, -1), (4, -1)], (0.75, 0.6, 0.3), 2)
    ctx.restore()


# ------------------------------------------------------------------ sets
class Set:
    name = "set"
    grade = "none"
    floor = 1400.0

    def __init__(self, spec=None, seed=0):
        self.spec = dict(spec or {})
        self.seed = seed
        self.occupied = set()          # seats an actor sits in (the film fills it): their fronts come with the sitter

    def ground(self, x, t=None):
        return self.floor

    def ambience(self, dur):
        """[(bed, gain)] the place sounds like by itself all shot long (birds in the park, the surf at the beach)"""
        return []

    def sounds(self, dur):
        """[(t, sound, gain)] the set makes by itself in a shot of this length (lamp clicks, a ringing phone)"""
        out = []
        for k in getattr(self, "_switches", ()):
            if k.out is not None and 0 <= k.out <= dur + 0.5:
                out.append((max(0.0, k.out - 0.5), "fizz", 0.3))         # the dying bulb crackles
            for tt in (k.on, k.off):
                if tt is not None and 0 <= tt <= dur:
                    out.append((tt, "click", 0.4))
        kind = getattr(self, "phone", None)
        for t0, t1 in getattr(self, "rings", ()):
            cyc = RING_CYCLE.get(kind or "rotary", 2.2)
            tt = t0
            while tt < min(t1, dur) - 0.05:
                out.append((tt, "phone_buzz" if kind == "mobile" else "phone_ring", 0.3 if kind == "mobile" else 0.34))
                tt += cyc
        return out

    def _props_opts(self):
        """the shared story-prop options: coat (stand), phone + ring"""
        c = self.opt("coat")
        self.coat = None
        if c is not None and c is not False:
            d = c if isinstance(c, dict) else {"on": c}
            on = d.get("on", 1.0)
            self.coat = dict(x=d.get("x"), on=Track.of(1.0 if on is True else on), hat=d.get("hat", True),
                             scarf=d.get("scarf", False), col=tuple(d.get("col", (0.30, 0.27, 0.26))))
        p = self.opt("phone")
        self.phone = None if not p else ("rotary" if p is True else str(p))
        self.rings = ring_spans(self.opt("ring")) if self.phone else []

    def _coat(self, c, t, x_default):
        if self.coat:
            coat_stand(c, float(self.coat["x"] if self.coat["x"] is not None else x_default), self.floor,
                       coat=float(self.coat["on"](t)), hat=self.coat["hat"], scarf=self.coat["scarf"],
                       col=self.coat["col"], t=t)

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
        self.lamp = light_switch(self.opt("lamp", 1.0), self.opt("lamp_out"), self.opt("lamp_on"), self.opt("lamp_off"))
        self._switches = (self.lamp,)
        self._props_opts()
        ec = self.opt("empty_chair")
        self.chair2 = None
        if ec is not None and ec is not False:            # Grandma's chair across the rug (true | x | {..})
            d = ec if isinstance(ec, dict) else ({} if ec is True else {"x": ec})
            self.chair2 = dict(x=float(d.get("x", 860)), s=float(d.get("s", 0.74)), f=-1 if float(d.get("f", -1)) < 0 else 1,
                               col=tuple(d.get("col", (0.25, 0.13, 0.23))), shawl=d.get("shawl", True),
                               glasses=d.get("glasses", True))

    def seat(self):
        """where a sitter's pelvis goes in the wingback"""
        return self.chair_x - 30 * self.chair_s, self.floor - 168 * self.chair_s

    def seats(self):
        out = {"chair": {"seat": list(self.seat()), "rest": list(self.armrest()), "front": self.chair_front, "f": 1}}
        c2 = self.chair2
        if c2:
            out["chair2"] = {"seat": [c2["x"] - 30 * c2["s"] * c2["f"], self.floor - 168 * c2["s"]],
                             "rest": [c2["x"] + 62 * c2["s"] * c2["f"], self.floor - 296 * c2["s"]],
                             "front": self.chair2_front, "f": c2["f"]}
        return out

    def armrest(self):
        """where the sitter's near hand rests: the top of the rolled armrest front"""
        return self.chair_x + 62 * self.chair_s, self.floor - 296 * self.chair_s

    def chair_front(self, ctx):
        wingback(ctx, self.chair_x, self.floor, self.chair_s, 1, "front")

    def chair2_front(self, ctx):
        c2 = self.chair2
        wingback(ctx, c2["x"], self.floor, c2["s"], c2["f"], "front", col=c2["col"])

    def _chair2(self, c):
        """the empty chair: her velvet wingback with the knitted shawl still on it, her glasses on the armrest"""
        c2 = self.chair2
        x, s, f = c2["x"], c2["s"], c2["f"]
        soft_shadow(c, x, self.floor + 5, 230 * s, 30, 0.55)
        wingback(c, x, self.floor, s, f, "back", col=c2["col"])
        if c2["shawl"]:
            c.save(); c.translate(x, self.floor); c.scale(s * f, s); knit_shawl(c); c.restore()
        if "chair2" not in self.occupied:
            wingback(c, x, self.floor, s, f, "front", col=c2["col"])
            if c2["glasses"]:
                reading_glasses(c, x + 8 * s * f, self.floor - 299 * s, s * 1.1)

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
            # old money (owner 2026-12-21, from the profile picture): a mahogany library behind his chair with
            # gilt leather volumes, a gold lion and a brass globe on the shelves; a floor globe by the window
            if self.opt("library", True):
                om.library(c, g, -40, 330, 470, 1070, t, seed=7.0, rows=6,
                           ornaments={0: [("clock", 0.55)], 1: [("globe", 0.62)], 2: [("lion", 0.80)]})
            else:
                rr(c, 120, 420, 230, 280, 4); c.set_source_rgb(0.55, 0.42, 0.20); c.fill()
                rr(c, 136, 436, 198, 248, 2); _fill_grad(c, 0, 436, 0, 684, [(0, 0.25, 0.16, 0.12), (1, 0.10, 0.08, 0.10)]); c.fill()
            if self.opt("globe", True):
                om.brass_globe(c, g, 1000, 1400, 44, t, stand="floor")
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
            floor_lamp(c, g, self.chair_x - 210, 1400, t, top=700, flick=0.8, on=self.lamp(t))
            self._coat(c, t, 1130)
            if self.chair2:
                self._chair2(c)
            soft_shadow(c, self.chair_x, 1405, 260 * self.chair_s, 34, 0.6)
            wingback(c, self.chair_x, 1400, self.chair_s, 1, "back")
            if "chair" not in self.occupied:     # nobody in his chair: its arm comes with the set, not a sitter
                wingback(c, self.chair_x, 1400, self.chair_s, 1, "front")
            if self.opt("table", True):
                tx = self.chair_x + 250
                side_table(c, g, tx, 1400, t, ashtray=not self.phone)
                if self.phone:
                    rk = ring_at(self.rings, t, self.phone)
                    if self.phone == "mobile":
                        mobile_phone(c, g, tx + 30, 1097, t, rk)
                    else:
                        rotary_phone(c, g, tx + 30, 1097, t, rk, s=0.95)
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
        if self.opt("desk_fg", True):
            # the profile picture's foreground: his polished desk with the decanter, a tumbler and the ashtray,
            # mirroring the lamp; it sits low, under the captions, in front of the rug
            with F.layer(1.22) as (c, g):
                wide = W > H                 # 16:9: the glasses go to the corners, clear of the subtitles
                items = ((self.chair_x - 640, self.chair_x - 480, self.chair_x + 1120) if wide else
                         (self.chair_x - 150, self.chair_x + 40, self.chair_x + 520))
                om.polished_desk(c, g, -1400, 2900, 1700, F.t, depth=600, lamp_x=self.chair_x - 210, items=items)
            return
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
        k = self.lamp(t)
        with F.layer(1.0) as (c, g):
            if k < 0.999:                    # the lamp is out: the room sinks into the dark and the moon takes over
                d = 1.0 - k
                lx = self.chair_x - 210
                rg = cairo.RadialGradient(lx, 1000, 0, lx, 1000, 1600)
                rg.add_color_stop_rgba(0, 0.0, 0.0, 0.02, 0.66 * d)
                rg.add_color_stop_rgba(0.55, 0.0, 0.0, 0.02, 0.50 * d)
                rg.add_color_stop_rgba(1, 0.0, 0.0, 0.02, 0.34 * d)
                c.save(); c.set_source(rg); c.rectangle(-4000, -3000, 9000, 7000); c.fill(); c.restore()
            fl = 0.85 + 0.15 * noise(t * 5, 2.0) if self.fire_on else 0
            if self.fire_on:
                fx.room_light(c, -100, 1250, 900, (1.0, 0.45, 0.15), 0.10 * fl)
            fx.room_light(c, 740, 900, 700, (0.45, 0.55, 0.9), 0.05 + 0.06 * (1 - k))
            if self.chair2 and k < 0.999:    # moonlight finds the empty chair
                x2 = self.chair2["x"]
                fx.room_light(c, x2, 1150, 380, (0.55, 0.65, 1.0), 0.09 * (1 - k))
                fx.light_pool(c, x2, 1405, 250, 26, col=(0.6, 0.7, 1.0), a=0.22 * (1 - k))
            fx.dust(c, t, self.chair_x - 330, 700, self.chair_x - 120, 1380, n=26, a=0.35 * (0.2 + 0.8 * k), seed=5)


class Apartment(Set):
    """1976, night, rain. Kitchen (x 0..1080) with a bare bulb over the table | wall | TV room (x 1200..2300)"""
    name = "apartment"
    grade = "past"
    floor = 1400.0
    TABLE_X = 640.0
    TV_X = 2140.0

    def __init__(self, spec=None, seed=0):
        super().__init__(spec, seed)
        self.bulb = light_switch(self.opt("bulb", 1.0), self.opt("bulb_out"), self.opt("bulb_on"), self.opt("bulb_off"))
        self.lamp = light_switch(self.opt("lamp", 1.0), self.opt("lamp_out"), self.opt("lamp_on"), self.opt("lamp_off"))
        self._switches = (self.bulb, self.lamp)
        self._props_opts()
        if self.phone == "rotary":
            self.phone = "wall"                       # the kitchen has a wall telephone
        ec = self.opt("empty_chair")
        self.chair2 = None
        if ec is not None and ec is not False:       # a second chair across the kitchen table, nobody in it
            d = ec if isinstance(ec, dict) else {}
            self.chair2 = dict(x=float(d.get("x", self.TABLE_X + 150)), plate=d.get("plate", True))

    def seats(self):
        out = {"chair": {"seat": [self.TABLE_X - 148, 1262], "f": 1}}
        if self.chair2:
            out["chair2"] = {"seat": [self.chair2["x"] - 2, 1262], "f": -1}
        return out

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
            if self.phone == "wall":
                wall_phone(c, g, 930, 800, t, ring_at(self.rings, t, "wall"))
            # fridge
            rr(c, 140, 900, 160, 500, 26); c.set_source_rgb(0.62, 0.60, 0.52); c.fill()
            _rect(c, 140, 1060, 160, 4, (0.3, 0.3, 0.28)); _rect(c, 270, 960, 8, 70, (0.4, 0.4, 0.38))
            self._coat(c, t, 372)
            # counter + sink
            _rect(c, 960, 1080, 220, 320, (0.22, 0.18, 0.13)); _rect(c, 950, 1068, 240, 16, (0.48, 0.45, 0.40))
            # wall between the rooms (thick)
            _fill_grad(c, 1100, 0, 1200, 0, [(0, 0.05, 0.045, 0.04), (0.5, 0.09, 0.08, 0.07), (1, 0.04, 0.04, 0.04)])
            c.rectangle(1100, -200, 100, 1640); c.fill()
            # TV room things
            couch(c, 1400, 1400, w=470, col=(0.36, 0.22, 0.13), seat_h=80)
            # side table + lamp at the couch end
            _rect(c, 1290, 1250, 90, 150, (0.20, 0.12, 0.07))
            kl = self.lamp(t)
            c.move_to(1300, 1130); c.line_to(1370, 1130); c.line_to(1385, 1060); c.line_to(1285, 1060); c.close_path()
            c.set_source_rgb(*mixc((0.34, 0.26, 0.15), (0.85, 0.62, 0.30), kl)); c.fill()
            _rect(c, 1330, 1130, 10, 120, (0.4, 0.3, 0.2))
            fx.glow_dot(g, 1335, 1095, 150, (1.0, 0.7, 0.35), 0.45 * kl)
            crt_tv(c, g, self.TV_X, 1400, t)
            # coffee table + bottles
            _rect(c, 1930, 1280, 150, 14, (0.25, 0.16, 0.09)); _rect(c, 1940, 1294, 10, 106, (0.18, 0.11, 0.06)); _rect(c, 2060, 1294, 10, 106, (0.18, 0.11, 0.06))
            for i, bx in enumerate((1945, 1985, 2030)):
                rr(c, bx, 1210, 18, 70, 6); c.set_source_rgba(0.25, 0.45, 0.2, 0.9); c.fill()
                _rect(c, bx + 5, 1192, 8, 20, (0.25, 0.45, 0.2), 0.9)
            # kitchen table + chair, under the bulb (and the second chair nobody sits in any more)
            chair(c, self.TABLE_X - 150, 1400, f=1, s=0.92)
            if self.chair2:
                chair(c, self.chair2["x"], 1400, f=-1, s=0.92)

    def front(self, F):
        t = F.t
        with F.layer(1.0) as (c, g):
            kitchen_table(c, self.TABLE_X, 1400, w=300, h=200)
            if self.chair2 and self.chair2["plate"]:        # her place is still laid
                px = self.chair2["x"] - 62
                c.save(); c.translate(px, 1197); c.scale(1, 0.24)
                c.arc(0, 0, 36, 0, 2 * math.pi); c.set_source_rgb(0.90, 0.88, 0.82); c.fill()
                c.arc(0, 0, 24, 0, 2 * math.pi); c.set_source_rgba(0.55, 0.52, 0.48, 0.5); c.set_line_width(3); c.stroke()
                c.restore()
                _line(c, [(px - 48, 1196), (px - 48, 1170)], (0.75, 0.75, 0.78), 3)       # fork
                c.move_to(px + 40, 1196); c.line_to(px + 36, 1162); c.line_to(px + 56, 1162); c.line_to(px + 52, 1196)
                c.close_path(); c.set_source_rgba(0.85, 0.9, 1.0, 0.35); c.fill()             # empty glass
            if self.phone == "mobile":
                mobile_phone(c, g, self.TABLE_X + 40, 1192, t, ring_at(self.rings, t, "mobile"))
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
        kb, kl = self.bulb(t), self.lamp(t)
        with F.layer(1.0) as (c, g):
            for k, (lx, ly, r, a) in ((kb, (self.TABLE_X, 1000, 1100, 0.64)), (kl, (1335, 1100, 900, 0.48))):
                if k < 0.999:               # a light is out: its side of the flat goes dark, the rainy night comes in
                    rg = cairo.RadialGradient(lx, ly, 0, lx, ly, r)
                    rg.add_color_stop_rgba(0, 0.0, 0.0, 0.02, a * (1 - k))
                    rg.add_color_stop_rgba(0.6, 0.0, 0.0, 0.02, a * 0.8 * (1 - k))
                    rg.add_color_stop_rgba(1, 0.0, 0.0, 0.02, 0)
                    c.save(); c.set_source(rg); c.arc(lx, ly, r, 0, 2 * math.pi); c.fill(); c.restore()
            bx = bare_bulb(c, g, self.TABLE_X - 20, -200, 860, t, on=kb)
            if kb > 0.01:
                fx.light_cone(c, g, bx, 880, 60, 560, 520, col=(1.0, 0.80, 0.50), a=0.22 * kb)
                fx.light_pool(c, self.TABLE_X, 1200, 260, 26, a=0.45 * kb)
            else:
                fx.room_light(c, 400, 700, 520, (0.45, 0.55, 0.9), 0.06)       # only the window's grey light
            fx.dust(c, t, bx - 200, 900, bx + 200, 1380, n=30, a=0.35 * (0.15 + 0.85 * kb), seed=8)
            k = 0.6 + 0.4 * (0.5 + 0.5 * noise(t * 7, 4.0))
            fx.room_light(c, self.TV_X - 17, 1160, 820, (0.45, 0.6, 1.0), 0.16 * k)
            if kl > 0.01:
                fx.room_light(c, 1335, 1100, 620, (1.0, 0.62, 0.30), 0.10 * kl)
                fx.light_pool(c, 1335, 1250, 70, 10, a=0.4 * kl)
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
            rr(c, 1600, 940, 120, 460, 30)
            if rich:                     # old money (owner 2026-12-21): oxblood chesterfield + brass nailheads
                bp = c.copy_path(); c.set_source_rgb(*col); c.fill()
                om.chesterfield(c, bp, 1600, 950, 1720, 1270, col=col, step=34.0)
                om.nailheads(c, [(1606, 970 + k * 26) for k in range(12)], r=3.0)
            else:
                c.set_source_rgb(*col); c.fill()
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
            if rich:                     # a cut-crystal tumbler of whisky (old money)
                om.tumbler(c, g, 1965, 1186, 0.62, fill=0.5)
            else:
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


# more story places (park, home, diner, hospital, beach, station) register themselves in SETS
from . import places  # noqa: E402,F401
from . import places2  # noqa: E402,F401  (school, car, cemetery, rooftop - 2026-12-21)
from . import stage  # noqa: E402,F401  (the school play from the audience - 2026-12-24)
from . import nights  # noqa: E402,F401  (the deal, the drive - 2026-12-24)
from . import parlor  # noqa: E402,F401  (Grandpa and the child, close - 2026-12-24)
from . import hearth  # noqa: E402,F401  (his room as a storybook page)
# business places for the BIZ format (car dealership, car wash, coffee shop) register themselves in SETS
from . import biz  # noqa: E402,F401
# the painted den + living room take over their names (2026-12-23)
from . import rooms  # noqa: E402,F401
from . import plate  # noqa: E402,F401  (ready-made frames: Grandpa in the owner's own drawing)
