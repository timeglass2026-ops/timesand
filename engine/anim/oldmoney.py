"""anim.oldmoney: the "old money mafia" props of Grandpa's world (owner 2026-12-21, from our profile picture:
"ilyen kellene hogy legyen a stílus, minden kiegészítő, minden ilyen old money maffia elegáns").

The profile picture is the look book: a dark library with leather-bound gilt books, a brass table lamp with a warm
silk shade, a brass globe, a gold lion, an oxblood chesterfield wingback with deep buttons and brass nailheads, a cut
crystal decanter and tumbler of whisky, a heavy glass ashtray, a polished desk in the foreground that mirrors the
lamp light, cigar smoke hanging in amber light, deep blacks.

Every painter here works in world pixels of the set (floor 1400) and takes the glow context for the bloom pass.
"""
import math

import cairo

from .core import rand, noise, clamp
from . import fx

INK = (0.035, 0.022, 0.016)
BRASS = (0.86, 0.64, 0.30)
BRASS_DK = (0.42, 0.27, 0.10)
BRASS_HI = (1.0, 0.90, 0.62)
LEATHER = (0.36, 0.06, 0.05)          # oxblood
MAHOGANY = (0.13, 0.065, 0.04)

# leather spines: oxblood, bottle green, navy, tan, black, burgundy
SPINES = [(0.44, 0.09, 0.07), (0.09, 0.24, 0.15), (0.12, 0.14, 0.30), (0.46, 0.29, 0.14), (0.16, 0.12, 0.10),
          (0.34, 0.07, 0.13)]


def _lg(x0, y0, x1, y1, stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for s in stops:
        g.add_color_stop_rgba(s[0], *s[1:]) if len(s) == 5 else g.add_color_stop_rgb(s[0], *s[1:])
    return g


def _rr(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def gold_fill(x0, y0, x1, y1):
    """polished gold: dark base, bright band, warm edge"""
    return _lg(x0, y0, x1, y1, [(0, 0.40, 0.25, 0.08), (0.35, 0.95, 0.74, 0.36), (0.5, 1.0, 0.92, 0.64),
                                (0.7, 0.80, 0.56, 0.22), (1, 0.32, 0.19, 0.06)])


# ------------------------------------------------------------------ books
def gilt_books(ctx, x, y_base, w, h, seed=0.0, light=0.0, gap=0.94):
    """one shelf of leather-bound volumes: matched heights in sets, gold bands + a title label on the spine, now
    and then a few lying flat. y_base = the shelf top."""
    bx = x
    i = 0
    while bx < x + w - 10:
        r = rand(i, seed)
        if r > gap:                                   # a stack lying flat
            sw = min(70.0, x + w - bx - 4)
            if sw < 30:
                break
            for k in range(3):
                col = SPINES[int(rand(i * 7 + k, seed + 3) * len(SPINES))]
                hh = 14 + 4 * rand(k, seed + i)
                yy = y_base - (k + 1) * 18
                ctx.rectangle(bx + k * 3, yy, sw - k * 6, hh); ctx.set_source_rgb(*col); ctx.fill()
                ctx.rectangle(bx + k * 3 + 6, yy + 5, sw - k * 6 - 12, 2); ctx.set_source_rgba(*BRASS, 0.7); ctx.fill()
            bx += sw + 6
            i += 1
            continue
        set_n = 3 + int(rand(i, seed + 1) * 5)        # a matched set of volumes
        col = SPINES[int(rand(i, seed + 2) * len(SPINES))]
        bh = h * (0.70 + 0.24 * rand(i, seed + 4))
        bw = 15 + 9 * rand(i, seed + 5)
        for k in range(set_n):
            if bx + bw > x + w - 6:
                break
            kk = 0.78 + 0.22 * rand(i * 11 + k, seed + 6) + light
            c = (col[0] * kk, col[1] * kk, col[2] * kk)
            top = y_base - bh
            ctx.set_source(_lg(bx, 0, bx + bw - 2, 0, [(0, c[0] * 0.55, c[1] * 0.55, c[2] * 0.55),
                                                       (0.45, c[0] * 1.15, c[1] * 1.15, c[2] * 1.15),
                                                       (1, c[0] * 0.5, c[1] * 0.5, c[2] * 0.5)]))
            _rr(ctx, bx, top, bw - 2, bh, 2.5); ctx.fill()
            # gilt bands (raised spine) + label
            for fy in (0.07, 0.13, 0.84, 0.90):
                ctx.rectangle(bx + 1.5, top + bh * fy, bw - 5, 2.2)
                ctx.set_source_rgba(BRASS[0], BRASS[1], BRASS[2], 0.85); ctx.fill()
            ctx.rectangle(bx + 3, top + bh * 0.24, bw - 8, bh * 0.12)
            ctx.set_source_rgba(0.06, 0.03, 0.02, 0.55); ctx.fill()
            ctx.rectangle(bx + 4.5, top + bh * 0.28, bw - 11, 1.6)
            ctx.set_source_rgba(1.0, 0.86, 0.5, 0.7); ctx.fill()
            bx += bw
        bx += 2 + 5 * rand(i, seed + 8)
        i += 1


def library(ctx, glow, x, y, w, h, t, seed=1.0, rows=6, ornaments=None, light=0.0):
    """a built-in mahogany library case: carved cornice, brass rail, shelves of gilt leather books.
    ornaments: {row: [(kind, x_frac), ...]} kinds globe | lion | bust | clock - the books leave room for them"""
    ornaments = ornaments or {}
    # carcass
    ctx.set_source(_lg(x, 0, x + w, 0, [(0, 0.06, 0.03, 0.02), (0.5, 0.11, 0.055, 0.035), (1, 0.06, 0.03, 0.02)]))
    ctx.rectangle(x, y, w, h); ctx.fill()
    sh = h / rows
    for r in range(rows):
        sy = y + (r + 1) * sh
        # back of the shelf (darker) + the shelf board with a lit front edge
        ctx.rectangle(x + 16, sy - sh + 12, w - 32, sh - 24); ctx.set_source_rgb(0.035, 0.018, 0.012); ctx.fill()
        orn = ornaments.get(r, [])
        holes = [(x + w * fx_ - 70, x + w * fx_ + 70) for _, fx_ in orn]
        bx0 = x + 20
        for (a, b) in sorted(holes) + [(x + w - 20, x + w - 20)]:
            if a - bx0 > 30:
                gilt_books(ctx, bx0, sy - 12, a - bx0, sh - 34, seed=seed + r * 13 + a * 0.01, light=light)
            bx0 = b
        for kind, fx_ in orn:
            ox = x + w * fx_
            if kind == "globe":
                brass_globe(ctx, glow, ox, sy - 12, min(56.0, sh * 0.34), t, stand="table")
            elif kind == "lion":
                gold_lion(ctx, glow, ox, sy - 12, min(0.62, sh / 300.0))
            elif kind == "clock":
                mantel_clock(ctx, glow, ox, sy - 12, t, s=min(0.8, sh / 230.0))
        ctx.rectangle(x + 8, sy - 14, w - 16, 14); ctx.set_source_rgb(*MAHOGANY); ctx.fill()
        ctx.rectangle(x + 8, sy - 14, w - 16, 2.5); ctx.set_source_rgba(1.0, 0.72, 0.40, 0.22); ctx.fill()
    # stiles + brass library rail
    for sx in (x, x + w - 16):
        ctx.set_source(_lg(sx, 0, sx + 16, 0, [(0, 0.08, 0.04, 0.025), (0.5, 0.20, 0.11, 0.06), (1, 0.07, 0.035, 0.02)]))
        ctx.rectangle(sx, y, 16, h); ctx.fill()
    ctx.rectangle(x - 18, y - 46, w + 36, 46)
    ctx.set_source(_lg(0, y - 46, 0, y, [(0, 0.20, 0.10, 0.06), (0.3, 0.10, 0.05, 0.03), (1, 0.05, 0.025, 0.015)])); ctx.fill()
    ctx.rectangle(x - 18, y - 30, w + 36, 3); ctx.set_source_rgba(*BRASS, 0.55); ctx.fill()


# ------------------------------------------------------------------ ornaments
def brass_globe(ctx, glow, x, y, r, t, stand="table"):
    """an antique globe in a brass meridian ring, turning slowly. y = what it stands on"""
    cy = y - r * (1.55 if stand == "table" else 2.9)
    # stand
    if stand == "table":
        ctx.move_to(x - r * 0.55, y); ctx.line_to(x - r * 0.18, y - r * 0.32); ctx.line_to(x + r * 0.18, y - r * 0.32)
        ctx.line_to(x + r * 0.55, y); ctx.close_path()
        ctx.set_source(gold_fill(x - r * 0.55, 0, x + r * 0.55, 0)); ctx.fill()
        ctx.rectangle(x - r * 0.08, cy + r * 0.9, r * 0.16, y - r * 0.3 - cy - r * 0.9)
        ctx.set_source(gold_fill(x - r * 0.08, 0, x + r * 0.08, 0)); ctx.fill()
    else:                                              # floor standing on three curved legs
        for k in (-1, 0, 1):
            ctx.move_to(x, cy + r * 1.05)
            ctx.curve_to(x + k * r * 0.2, cy + r * 1.6, x + k * r * 0.9, y - r * 0.6, x + k * r * 0.95, y)
            ctx.set_source_rgb(*MAHOGANY); ctx.set_line_width(r * 0.10); ctx.stroke()
    # sphere: parchment ocean, sepia land that drifts with the turn
    ctx.save()
    ctx.arc(x, cy, r, 0, 2 * math.pi); ctx.clip()
    g = cairo.RadialGradient(x - r * 0.35, cy - r * 0.4, r * 0.1, x, cy, r * 1.05)
    g.add_color_stop_rgb(0, 0.86, 0.72, 0.46); g.add_color_stop_rgb(0.7, 0.55, 0.38, 0.18)
    g.add_color_stop_rgb(1, 0.20, 0.11, 0.04)
    ctx.set_source(g); ctx.paint()
    spin = t * 0.25
    for k in range(7):
        lon = (k * 0.9 + spin) % (2 * math.pi)
        sx = math.sin(lon)
        if math.cos(lon) < -0.1:
            continue
        lx = x + sx * r * 0.85
        ly = cy + (rand(k, 4.0) - 0.5) * r * 1.2
        s = r * (0.16 + 0.18 * rand(k, 5.0)) * (0.4 + 0.6 * math.cos(lon))
        ctx.save(); ctx.translate(lx, ly); ctx.scale(max(0.2, math.cos(lon)), 1.0)
        ctx.arc(0, 0, s, 0, 2 * math.pi); ctx.arc(s * 0.7, s * 0.6, s * 0.7, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(0.30, 0.18, 0.07, 0.55); ctx.fill()
    for k in range(-2, 3):                             # parallels
        ctx.save(); ctx.translate(x, cy + k * r * 0.33); ctx.scale(1, 0.22)
        ctx.arc(0, 0, r * math.sqrt(max(0.0, 1 - (k * 0.33) ** 2)), 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgba(0.25, 0.14, 0.05, 0.35); ctx.set_line_width(1.0); ctx.stroke()
    ctx.restore()
    ctx.arc(x - r * 0.38, cy - r * 0.42, r * 0.22, 0, 2 * math.pi); ctx.set_source_rgba(1, 0.95, 0.8, 0.22); ctx.fill()
    # meridian ring (tilted)
    ctx.save(); ctx.translate(x, cy); ctx.rotate(0.40)
    ctx.scale(0.28, 1.0); ctx.arc(0, 0, r * 1.12, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgb(*BRASS_DK); ctx.set_line_width(r * 0.13); ctx.stroke_preserve()
    ctx.set_source_rgba(*BRASS, 0.95); ctx.set_line_width(r * 0.07); ctx.stroke()
    fx.glow_dot(glow, x - r * 0.3, cy - r * 0.3, r * 0.9, (1.0, 0.78, 0.42), 0.10)


def gold_lion(ctx, glow, x, y, s=1.0, f=1):
    """a seated gold lion on a black marble plinth (the boss's statue). y = what it stands on"""
    ctx.save(); ctx.translate(x, y); ctx.scale(s * f, s)
    # plinth
    ctx.set_source(_lg(-78, 0, 78, 0, [(0, 0.03, 0.03, 0.035), (0.5, 0.13, 0.12, 0.13), (1, 0.02, 0.02, 0.025)]))
    ctx.rectangle(-78, -40, 156, 40); ctx.fill()
    ctx.rectangle(-84, -48, 168, 10); ctx.set_source(gold_fill(-84, 0, 84, 0)); ctx.fill()
    ctx.translate(0, -48)
    # body: one solid gold shape (haunch, back, chest, front legs + paws)
    ctx.new_path()
    ctx.move_to(-74, 0)
    ctx.curve_to(-86, -46, -76, -98, -40, -116)          # haunch round
    ctx.curve_to(-16, -128, 0, -140, 14, -152)           # back up to the neck
    ctx.line_to(58, -142)                                 # under the mane
    ctx.curve_to(62, -104, 58, -60, 56, -14)              # chest + front leg
    ctx.curve_to(66, -12, 80, -8, 82, 0)                  # front paw
    ctx.close_path()
    body = ctx.copy_path()
    ctx.set_source(gold_fill(-80, -150, 70, 0)); ctx.fill_preserve()
    ctx.set_source_rgb(0.25, 0.14, 0.04); ctx.set_line_width(2.4); ctx.stroke()
    # contour lines: the haunch, the hind paw, the front leg
    ctx.move_to(-20, -6); ctx.curve_to(-10, -40, -30, -84, -56, -92)
    ctx.move_to(-20, -6); ctx.curve_to(-6, -8, 8, -6, 14, 0)
    ctx.move_to(34, -4); ctx.curve_to(34, -40, 36, -80, 40, -120)
    ctx.set_source_rgba(0.30, 0.17, 0.05, 0.75); ctx.set_line_width(2.2); ctx.stroke()
    # tail curling on the plinth
    ctx.move_to(-72, -4); ctx.curve_to(-98, -2, -106, -22, -94, -36)
    ctx.set_source_rgb(*BRASS_DK); ctx.set_line_width(7); ctx.stroke()
    ctx.move_to(-72, -4); ctx.curve_to(-98, -2, -106, -22, -94, -36)
    ctx.set_source_rgb(*BRASS); ctx.set_line_width(4); ctx.stroke()
    ctx.arc(-94, -38, 6, 0, 2 * math.pi); ctx.set_source_rgb(*BRASS_DK); ctx.fill()
    # mane: a big lumpy ruff round the head, darker gold, with locks
    hx, hy = 36, -168
    ctx.new_path()
    for k in range(16):
        a = k * 2 * math.pi / 16
        rr_ = 46 + 6 * (k % 2)
        ctx.arc(hx + math.cos(a) * rr_ * 0.8, hy + math.sin(a) * rr_ * 0.82, 16, 0, 2 * math.pi)
        ctx.close_path()
    ctx.arc(hx, hy, 46, 0, 2 * math.pi)
    ctx.set_source(_lg(hx - 50, hy - 50, hx + 40, hy + 50, [(0, 0.35, 0.21, 0.06), (0.4, 0.80, 0.56, 0.20),
                                                            (0.6, 0.92, 0.70, 0.30), (1, 0.30, 0.17, 0.05)]))
    ctx.fill()
    for k in range(12):                                   # mane locks
        a = k * 2 * math.pi / 12 + 0.2
        ctx.move_to(hx + math.cos(a) * 22, hy + math.sin(a) * 22)
        ctx.line_to(hx + math.cos(a) * 46, hy + math.sin(a) * 46)
    ctx.set_source_rgba(0.30, 0.17, 0.05, 0.7); ctx.set_line_width(2.4); ctx.stroke()
    # face: a bright muzzle forward, heavy brow, eye, nose
    ctx.move_to(hx + 2, hy - 24)
    ctx.curve_to(hx + 26, hy - 28, hx + 44, hy - 10, hx + 48, hy + 6)
    ctx.curve_to(hx + 50, hy + 18, hx + 40, hy + 28, hx + 24, hy + 28)
    ctx.curve_to(hx + 8, hy + 28, hx - 4, hy + 12, hx - 2, hy - 6)
    ctx.close_path()
    ctx.set_source(gold_fill(hx, hy - 24, hx + 48, hy + 28)); ctx.fill_preserve()
    ctx.set_source_rgb(0.30, 0.17, 0.05); ctx.set_line_width(1.8); ctx.stroke()
    ctx.move_to(hx + 14, hy - 8); ctx.line_to(hx + 28, hy - 10)
    ctx.set_source_rgb(0.22, 0.12, 0.03); ctx.set_line_width(3.0); ctx.stroke()
    ctx.arc(hx + 46, hy + 6, 4.5, 0, 2 * math.pi); ctx.set_source_rgb(0.25, 0.14, 0.04); ctx.fill()
    ctx.move_to(hx + 44, hy + 16); ctx.curve_to(hx + 38, hy + 22, hx + 28, hy + 22, hx + 24, hy + 20)
    ctx.set_source_rgb(0.25, 0.14, 0.04); ctx.set_line_width(1.8); ctx.stroke()
    ctx.arc(hx - 18, hy - 20, 10, 0, 2 * math.pi); ctx.set_source_rgb(*BRASS_DK); ctx.fill()     # ear
    # specular streaks
    ctx.append_path(body)
    ctx.save(); ctx.clip()
    ctx.move_to(-62, -60); ctx.curve_to(-58, -96, -30, -116, 10, -140)
    ctx.set_source_rgba(1, 0.97, 0.82, 0.55); ctx.set_line_width(5); ctx.stroke()
    ctx.restore()
    ctx.restore()
    fx.glow_dot(glow, x + 10 * s * f, y - 150 * s, 120 * s, (1.0, 0.75, 0.35), 0.16)


def mantel_clock(ctx, glow, x, y, t, s=1.0):
    """a gilt bracket clock with a white enamel dial"""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.move_to(-50, 0); ctx.line_to(-44, -110); ctx.curve_to(-40, -150, 40, -150, 44, -110); ctx.line_to(50, 0)
    ctx.close_path(); ctx.set_source_rgb(0.10, 0.05, 0.03); ctx.fill()
    ctx.rectangle(-56, -10, 112, 10); ctx.set_source(gold_fill(-56, 0, 56, 0)); ctx.fill()
    ctx.arc(0, -84, 30, 0, 2 * math.pi); ctx.set_source(gold_fill(-30, -114, 30, -54)); ctx.fill()
    ctx.arc(0, -84, 24, 0, 2 * math.pi); ctx.set_source_rgb(0.96, 0.93, 0.85); ctx.fill()
    a = t * 0.1
    ctx.move_to(0, -84); ctx.line_to(math.sin(a) * 18, -84 - math.cos(a) * 18)
    ctx.move_to(0, -84); ctx.line_to(math.sin(a / 12) * 12, -84 - math.cos(a / 12) * 12)
    ctx.set_source_rgb(0.1, 0.08, 0.06); ctx.set_line_width(2.2); ctx.stroke()
    ctx.restore()


# ------------------------------------------------------------------ the bar on his table
def decanter(ctx, glow, x, y, s=1.0, fill=0.62):
    """a cut-crystal whisky decanter with a faceted stopper. y = the table top"""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    # body (square shouldered)
    ctx.new_path()
    ctx.move_to(-34, 0); ctx.line_to(-36, -92); ctx.curve_to(-36, -112, -18, -118, -12, -124)
    ctx.line_to(-12, -150); ctx.line_to(12, -150); ctx.line_to(12, -124)
    ctx.curve_to(18, -118, 36, -112, 36, -92); ctx.line_to(34, 0); ctx.close_path()
    glass = ctx.copy_path()
    ctx.set_source_rgba(0.80, 0.84, 0.92, 0.10); ctx.fill()
    # whisky inside
    lvl = -100 * clamp(fill)
    ctx.save(); ctx.append_path(glass); ctx.clip()
    ctx.rectangle(-40, lvl, 80, -lvl)
    ctx.set_source(_lg(-36, 0, 36, 0, [(0, 0.45, 0.14, 0.02, 0.92), (0.4, 0.95, 0.52, 0.12, 0.92),
                                         (0.6, 1.0, 0.70, 0.28, 0.92), (1, 0.42, 0.13, 0.02, 0.92)])); ctx.fill()
    ctx.rectangle(-40, lvl, 80, 3); ctx.set_source_rgba(1, 0.85, 0.5, 0.7); ctx.fill()
    # diamond cuts
    for k in range(-4, 5):
        ctx.move_to(-40 + k * 18, 0); ctx.line_to(-40 + k * 18 + 60, -60)
        ctx.move_to(40 - k * 18, 0); ctx.line_to(40 - k * 18 - 60, -60)
    ctx.set_source_rgba(1, 1, 1, 0.16); ctx.set_line_width(1.3); ctx.stroke()
    ctx.restore()
    ctx.append_path(glass); ctx.set_source_rgba(0.92, 0.95, 1.0, 0.75); ctx.set_line_width(2.2); ctx.stroke()
    ctx.move_to(-28, -8); ctx.line_to(-30, -96); ctx.set_source_rgba(1, 1, 1, 0.55); ctx.set_line_width(3); ctx.stroke()
    ctx.move_to(24, -20); ctx.line_to(26, -80); ctx.set_source_rgba(1, 1, 1, 0.25); ctx.set_line_width(2); ctx.stroke()
    # stopper
    ctx.rectangle(-15, -156, 30, 8); ctx.set_source_rgba(0.9, 0.93, 1.0, 0.55); ctx.fill()
    ctx.arc(0, -176, 20, 0, 2 * math.pi)
    ctx.set_source_rgba(0.85, 0.90, 1.0, 0.30); ctx.fill_preserve()
    ctx.set_source_rgba(0.95, 0.97, 1.0, 0.8); ctx.set_line_width(1.8); ctx.stroke()
    for a in (-0.6, 0.0, 0.6):
        ctx.move_to(-20 * math.cos(a), -176 - 20 * math.sin(a)); ctx.line_to(20 * math.cos(a), -176 + 20 * math.sin(a))
    ctx.set_source_rgba(1, 1, 1, 0.25); ctx.set_line_width(1.0); ctx.stroke()
    ctx.arc(-7, -183, 5, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, 0.6); ctx.fill()
    ctx.restore()
    fx.glow_dot(glow, x, y - 50 * s, 60 * s, (1.0, 0.55, 0.15), 0.22)


def tumbler(ctx, glow, x, y, s=1.0, fill=0.45, ice=True):
    """a heavy cut-crystal old fashioned glass with whisky. y = the table top"""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    w0, w1, h = 26, 30, 62
    ctx.new_path(); ctx.move_to(-w0, 0); ctx.line_to(-w1, -h); ctx.line_to(w1, -h); ctx.line_to(w0, 0); ctx.close_path()
    glass = ctx.copy_path()
    ctx.set_source_rgba(0.82, 0.86, 0.95, 0.12); ctx.fill()
    ctx.save(); ctx.append_path(glass); ctx.clip()
    lvl = -12 - (h - 16) * clamp(fill)
    ctx.rectangle(-40, lvl, 80, -lvl)
    ctx.set_source(_lg(-30, 0, 30, 0, [(0, 0.50, 0.16, 0.02, 0.9), (0.5, 1.0, 0.62, 0.20, 0.9), (1, 0.48, 0.15, 0.02, 0.9)]))
    ctx.fill()
    if ice:
        ctx.save(); ctx.translate(-6, lvl - 2); ctx.rotate(0.25)
        ctx.rectangle(-11, -11, 22, 20); ctx.restore()
        ctx.set_source_rgba(0.92, 0.96, 1.0, 0.45); ctx.fill()
    # diamond cut lattice on the lower half
    for k in range(-3, 4):
        ctx.move_to(k * 16 - 20, 0); ctx.line_to(k * 16 + 12, -34)
        ctx.move_to(k * 16 + 20, 0); ctx.line_to(k * 16 - 12, -34)
    ctx.set_source_rgba(1, 1, 1, 0.30); ctx.set_line_width(1.4); ctx.stroke()
    ctx.rectangle(-40, -8, 80, 8); ctx.set_source_rgba(0.9, 0.93, 1.0, 0.30); ctx.fill()     # thick base
    ctx.restore()
    ctx.append_path(glass); ctx.set_source_rgba(0.93, 0.96, 1.0, 0.8); ctx.set_line_width(2.0); ctx.stroke()
    ctx.move_to(-w1 + 7, -h + 6); ctx.line_to(-w0 + 6, -10); ctx.set_source_rgba(1, 1, 1, 0.5); ctx.set_line_width(2.6); ctx.stroke()
    ctx.restore()
    fx.glow_dot(glow, x, y - 22 * s, 36 * s, (1.0, 0.55, 0.15), 0.25)


def ashtray(ctx, glow, x, y, t, s=1.0, cigar=True):
    """a heavy crystal ashtray with a resting cigar whose ember breathes and smokes. y = the table top"""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.save(); ctx.scale(1, 0.28); ctx.arc(0, -20, 46, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(0.75, 0.80, 0.88, 0.35); ctx.fill()
    ctx.rectangle(-46, -14, 92, 14); ctx.set_source_rgba(0.70, 0.75, 0.84, 0.55); ctx.fill()
    ctx.rectangle(-46, -14, 92, 2.5); ctx.set_source_rgba(1, 1, 1, 0.7); ctx.fill()
    for k in (-30, -10, 10, 30):
        ctx.rectangle(k - 1, -13, 2, 12); ctx.set_source_rgba(1, 1, 1, 0.22); ctx.fill()
    ctx.save(); ctx.scale(1, 0.28); ctx.arc(0, -50, 30, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(0.05, 0.05, 0.06, 0.8); ctx.fill()
    for k in (-1, 1):                                 # rests
        ctx.rectangle(k * 46 - 5, -17, 10, 5); ctx.set_source_rgba(0.1, 0.1, 0.12, 0.9); ctx.fill()
    ctx.restore()
    if cigar:
        x0, y0 = x - 12 * s, y - 20 * s
        x1, y1 = x + 64 * s, y - 24 * s
        ctx.move_to(x0, y0); ctx.line_to(x1, y1)
        ctx.set_source_rgb(0.30, 0.16, 0.07); ctx.set_line_width(11 * s); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        ctx.move_to(x0 + 46 * s, y0 - 0.5 * s); ctx.line_to(x0 + 54 * s, y0 - 1.2 * s)
        ctx.set_source(gold_fill(0, y0 - 6 * s, 0, y0 + 6 * s)); ctx.set_line_width(11.5 * s)
        ctx.set_line_cap(cairo.LINE_CAP_BUTT); ctx.stroke(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        br = 0.7 + 0.3 * math.sin(t * 1.3)
        ctx.arc(x0, y0, 5.5 * s, 0, 2 * math.pi); ctx.set_source_rgba(1.0, 0.42 + 0.2 * br, 0.10, 0.95); ctx.fill()
        fx.glow_dot(glow, x0, y0, 22 * s, (1.0, 0.45, 0.12), 0.55 * br)
        fx.smoke(ctx, t, (x0 - 2 * s, y0 - 4 * s), rate=3.0, life=4.0, rise=60.0 * s, spread=16 * s, size=7 * s,
                 a=0.10, seed=11.0)


def table_lamp(ctx, glow, x, y, t, s=1.0, on=1.0):
    """a brass table lamp with a pleated silk shade. y = the table top"""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.save(); ctx.scale(1, 0.3); ctx.arc(0, -20, 34, 0, 2 * math.pi); ctx.restore()
    ctx.set_source(gold_fill(-34, 0, 34, 0)); ctx.fill()
    ctx.move_to(-6, -10); ctx.line_to(-4, -120); ctx.line_to(4, -120); ctx.line_to(6, -10); ctx.close_path()
    ctx.set_source(gold_fill(-6, 0, 6, 0)); ctx.fill()
    ctx.arc(0, -70, 14, 0, 2 * math.pi); ctx.set_source(gold_fill(-14, 0, 14, 0)); ctx.fill()
    on = clamp(float(on))
    ctx.move_to(-62, -120); ctx.line_to(-40, -200); ctx.line_to(40, -200); ctx.line_to(62, -120); ctx.close_path()
    ctx.set_source(_lg(-62, 0, 62, 0, [(0, 0.45 + 0.35 * on, 0.28 + 0.25 * on, 0.12 + 0.1 * on),
                                        (0.5, 0.55 + 0.45 * on, 0.40 + 0.45 * on, 0.22 + 0.42 * on),
                                        (1, 0.45 + 0.35 * on, 0.28 + 0.25 * on, 0.12 + 0.1 * on)])); ctx.fill()
    for k in range(-5, 6):                            # pleats
        ctx.move_to(k * 11.0, -120); ctx.line_to(k * 7.2, -200)
    ctx.set_source_rgba(0.45, 0.25, 0.08, 0.25); ctx.set_line_width(1.2); ctx.stroke()
    for yy in (-122, -198):
        ctx.move_to(-62 if yy == -122 else -40, yy); ctx.line_to(62 if yy == -122 else 40, yy)
        ctx.set_source_rgb(*BRASS); ctx.set_line_width(3); ctx.stroke()
    ctx.restore()
    if on > 0.01:
        fx.glow_dot(glow, x, y - 160 * s, 160 * s, (1.0, 0.75, 0.40), 0.8 * on)
        fx.light_pool(ctx, x, y + 2, 160 * s, 22 * s, a=0.35 * on)


# ------------------------------------------------------------------ chesterfield leather
def chesterfield(ctx, path, x0, y0, x1, y1, col=LEATHER, step=34.0, button=4.2):
    """deep-button diamond tufting inside a path: creases between the buttons, a soft puff in each diamond"""
    ctx.save()
    ctx.append_path(path); ctx.clip()
    hi = tuple(min(1.0, c * 1.9 + 0.06) for c in col)
    row = 0
    y = y0
    while y < y1 + step:
        off = (row % 2) * step / 2
        x = x0 - step + off
        while x < x1 + step:
            g = cairo.RadialGradient(x - step * 0.1, y - step * 0.25, 1, x, y, step * 0.62)
            g.add_color_stop_rgba(0, hi[0], hi[1], hi[2], 0.30)
            g.add_color_stop_rgba(1, hi[0], hi[1], hi[2], 0.0)
            ctx.set_source(g); ctx.arc(x, y, step * 0.62, 0, 2 * math.pi); ctx.fill()
            x += step
        y += step / 2
        row += 1
    # creases: diagonal lines through the button grid
    ctx.set_line_width(1.6)
    ctx.set_source_rgba(0.03, 0.01, 0.01, 0.55)
    span = (y1 - y0) + (x1 - x0) + 2 * step
    k = -span
    while k < span:
        ctx.move_to(x0 + k, y0); ctx.line_to(x0 + k + (y1 - y0), y1)
        ctx.move_to(x0 + k, y1); ctx.line_to(x0 + k + (y1 - y0), y0)
        k += step
    ctx.stroke()
    row = 0
    y = y0 + step / 4
    while y < y1 + step:
        off = (row % 2) * step / 2
        x = x0 + off
        while x < x1 + step:
            ctx.arc(x, y, button, 0, 2 * math.pi); ctx.set_source_rgba(0.04, 0.01, 0.01, 0.9); ctx.fill()
            ctx.arc(x - button * 0.3, y - button * 0.35, button * 0.35, 0, 2 * math.pi)
            ctx.set_source_rgba(*hi, 0.5); ctx.fill()
            x += step
        y += step / 2
        row += 1
    ctx.restore()


def nailheads(ctx, pts, r=3.4):
    for (x, y) in pts:
        ctx.arc(x, y, r + 0.8, 0, 2 * math.pi); ctx.set_source_rgb(0.18, 0.10, 0.03); ctx.fill()
        ctx.arc(x, y, r, 0, 2 * math.pi); ctx.set_source(gold_fill(x - r, y - r, x + r, y + r)); ctx.fill()


def polished_desk(ctx, glow, x0, x1, y, t, depth=420, lamp_x=None, items=True):
    """the foreground desk of the profile picture: a mirror-polished dark wood top that reflects the lamp, with the
    decanter, a tumbler and the ashtray standing on it. y = the top edge"""
    ctx.set_source(_lg(0, y, 0, y + depth, [(0, 0.16, 0.08, 0.04), (0.08, 0.09, 0.045, 0.025), (1, 0.02, 0.01, 0.008)]))
    ctx.rectangle(x0, y, x1 - x0, depth); ctx.fill()
    for k in range(9):                                # grain
        yy = y + 18 + k * 34 + 8 * math.sin(k * 1.7)
        ctx.move_to(x0, yy); ctx.curve_to(x0 + (x1 - x0) * 0.3, yy - 6, x0 + (x1 - x0) * 0.6, yy + 8, x1, yy - 2)
        ctx.set_source_rgba(0.0, 0.0, 0.0, 0.18); ctx.set_line_width(2.0); ctx.stroke()
    ctx.rectangle(x0, y - 4, x1 - x0, 5); ctx.set_source_rgba(1.0, 0.70, 0.38, 0.40); ctx.fill()      # lit edge
    if lamp_x is not None:                            # reflection streak of the lamp
        g = cairo.RadialGradient(lamp_x, y + 30, 0, lamp_x, y + 30, 260)
        g.add_color_stop_rgba(0, 1.0, 0.72, 0.38, 0.40); g.add_color_stop_rgba(1, 1.0, 0.72, 0.38, 0)
        ctx.save(); ctx.translate(lamp_x, y + 30); ctx.scale(1, 0.18); ctx.translate(-lamp_x, -(y + 30))
        ctx.set_source(g); ctx.arc(lamp_x, y + 30, 260, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    if items:
        xs = items if isinstance(items, (list, tuple)) else (x0 + (x1 - x0) * 0.08, x0 + (x1 - x0) * 0.30,
                                                             x0 + (x1 - x0) * 0.78)
        dx, tx, ax = xs
        if dx is not None:
            decanter(ctx, glow, dx, y + 30, 0.95, fill=0.55)
            _reflect(ctx, dx, y + 32, 50, 46, (1.0, 0.55, 0.15))
        if tx is not None:
            tumbler(ctx, glow, tx, y + 44, 1.1, fill=0.5)
            _reflect(ctx, tx, y + 46, 52, 34, (1.0, 0.6, 0.2))
        if ax is not None:
            ashtray(ctx, glow, ax, y + 40, t, 1.15)


def _reflect(ctx, x, y, w, h, col):
    g = _lg(0, y, 0, y + h, [(0, col[0], col[1], col[2], 0.16), (1, col[0], col[1], col[2], 0.0)])
    ctx.set_source(g); ctx.rectangle(x - w / 2, y, w, h); ctx.fill()
