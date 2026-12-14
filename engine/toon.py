"""Animated cartoon people (owner 2026-12-11: "the people should move like in a real animated fairy tale").

A small rig drawn with cairo: round head with our line-art face, capsule torso, two-part arms and legs with round
caps, feet, hands. Every action is a procedural pose that changes every frame (walk/run cycles, breathing, blinking,
waving, crying shoulders ...). Same look as the rest of TimeGlass: dark silhouettes with a white rim light, YOU in
the ember-gold colour, Grandpa with flat cap, white beard and cane. Our own drawing, no references copied.

draw(ctx, x, floor, s, kind, act, gt, a=1.0, facing=1, face=None, t=0.0, hold=None)
  kind: you | pawn | dad | mom | child | girl | old | teen
  act : idle walk run jump cheer wave point phone work talk slump cry sit sit_phone dance hug carry shrug think
        sleep kneel clap
  facing: 1 looks right, -1 looks left
  hold: None | "phone" | "cup" | "flower" | "ball" | "briefcase" | "balloon"
"""
import math

import cairo

import mono as M

EMBER = (1.0, 0.58, 0.20)
EMBER_HI = (1.0, 0.80, 0.45)
INK = (0.035, 0.03, 0.05)
RIM = (0.97, 0.96, 0.95)
ACTS = ("idle", "walk", "run", "jump", "cheer", "wave", "point", "phone", "work", "talk", "slump", "cry", "sit",
        "sit_phone", "dance", "hug", "carry", "shrug", "think", "sleep", "kneel", "clap")
AUTO_FACE = {"slump": "sad", "cry": "cry", "cheer": "happy", "jump": "happy", "dance": "happy", "phone": "tired",
             "sit_phone": "tired", "hug": "happy", "clap": "happy", "think": "confused", "shrug": "confused",
             "run": "worried", "work": "tired", "sleep": "none"}
D = math.pi / 180


def _limb(x, y, a, l, f):
    """angle from straight down, + = forward (towards facing)."""
    return x + math.sin(a) * l * f, y + math.cos(a) * l


def pose(act, gt, seed=0.0):
    """joint angles (degrees) for this frame."""
    ph = gt * 2 * math.pi + seed * 6.3
    br = math.sin(gt * 1.9 + seed * 3)                      # breathing
    p = dict(lean=0.0, bob=br * 1.6, tilt=0.0, hipN=2.0, hipF=-2.0, kneeN=3.0, kneeF=3.0,
             shN=10 + br * 2, shF=-8 - br * 2, elN=14.0, elF=10.0, sit=0.0, lie=0.0, hop=0.0)
    if act == "walk":
        w = ph * 1.55
        p.update(hipN=26 * math.sin(w), hipF=-26 * math.sin(w), kneeN=8 + 34 * max(0, math.sin(w - 1.4)),
                 kneeF=8 + 34 * max(0, math.sin(w + math.pi - 1.4)), shN=-24 * math.sin(w), shF=24 * math.sin(w),
                 elN=18, elF=18, bob=abs(math.cos(w)) * 7 - 4, lean=4)
    elif act == "run":
        w = ph * 2.5
        p.update(hipN=48 * math.sin(w), hipF=-48 * math.sin(w), kneeN=20 + 70 * max(0, math.sin(w - 1.2)),
                 kneeF=20 + 70 * max(0, math.sin(w + math.pi - 1.2)), shN=-55 * math.sin(w), shF=55 * math.sin(w),
                 elN=85, elF=85, bob=abs(math.cos(w)) * 14 - 6, lean=14)
    elif act == "jump":
        j = abs(math.sin(ph * 0.9))
        p.update(hop=j * 70, hipN=25 * j, hipF=18 * j, kneeN=45 * j, kneeF=40 * j, shN=150 + 15 * j, shF=140 + 15 * j,
                 elN=10, elF=10)
    elif act == "cheer":
        j = abs(math.sin(ph * 1.1))
        p.update(hop=j * 22, shN=150 + 20 * math.sin(ph * 2.2), shF=145 - 20 * math.sin(ph * 2.2), elN=15, elF=15,
                 kneeN=10 * j, kneeF=10 * j)
    elif act == "wave":
        p.update(shN=150, elN=25 + 30 * math.sin(ph * 2.6), tilt=6 * math.sin(ph))
    elif act == "point":
        p.update(shN=88 + 3 * math.sin(ph * 2), elN=4, lean=3)
    elif act in ("phone", "sit_phone"):
        p.update(shN=22, elN=112, shF=18, elF=100, tilt=24, lean=7, bob=br * 0.8)
    elif act == "work":
        p.update(shN=40, elN=66 + 8 * math.sin(ph * 7), shF=36, elF=70 + 8 * math.sin(ph * 7 + 1.7), tilt=12, lean=6)
    elif act == "talk":
        p.update(shN=34 + 22 * math.sin(ph * 1.3), elN=70 + 20 * math.sin(ph * 2.1), tilt=5 * math.sin(ph * 1.7))
    elif act == "slump":
        p.update(lean=20, tilt=26, shN=6, shF=-3, elN=4, elF=4, bob=br * 0.8 - 8, kneeN=8, kneeF=8)
    elif act == "cry":
        sh = math.sin(ph * 6) * 2.5
        p.update(lean=16, tilt=20, shN=50 + sh, elN=142, shF=46 + sh, elF=146, bob=sh - 6)
    elif act == "dance":
        w = ph * 1.4
        p.update(shN=130 + 35 * math.sin(w), shF=130 - 35 * math.sin(w), elN=30, elF=30, hipN=12 * math.sin(w),
                 hipF=-12 * math.sin(w), kneeN=15 + 15 * math.sin(w), kneeF=15 - 15 * math.sin(w), bob=abs(math.sin(w)) * 10,
                 tilt=8 * math.sin(w))
    elif act == "hug":
        p.update(shN=78, elN=70 + 4 * math.sin(ph), shF=74, elF=74, lean=8, tilt=8)
    elif act == "carry":
        p.update(shN=55, elN=50, shF=50, elF=55, lean=-3)
    elif act == "shrug":
        u = (math.sin(ph * 0.9) * 0.5 + 0.5)
        p.update(shN=40 + 25 * u, elN=110, shF=-40 - 10 * u, elF=60, tilt=10 * math.sin(ph * 0.9))
    elif act == "think":
        p.update(shN=40, elN=150, shF=30, elF=95, tilt=-8 + 3 * math.sin(ph * 0.5))
    elif act == "clap":
        c = abs(math.sin(ph * 3.2))
        p.update(shN=62, elN=60 + 25 * c, shF=58, elF=60 + 25 * c, hop=c * 4)
    elif act == "kneel":
        p.update(hipN=88, kneeN=88, hipF=-5, kneeF=95, sit=62, shN=60, elN=40, lean=6)
    elif act == "sleep":
        p.update(lie=1.0)
    if act in ("sit", "sit_phone"):
        p.update(hipN=88, hipF=84, kneeN=88, kneeF=84, sit=1.0)
    return p


def _hold(ctx, what, x, y, k, gt, f):
    if not what:
        return
    if what == "phone":
        ctx.save(); ctx.translate(x, y); ctx.rotate(-0.25 * f)
        M.rrect(ctx, -9 * k, -16 * k, 18 * k, 30 * k, 3 * k); ctx.set_source_rgb(0.05, 0.05, 0.08); ctx.fill_preserve()
        ctx.set_source_rgba(0.55, 0.8, 1.0, 0.95); ctx.set_line_width(2.2); ctx.stroke()
        g = cairo.RadialGradient(0, 0, 2, 0, 0, 70 * k)
        g.add_color_stop_rgba(0, 0.55, 0.8, 1.0, 0.35); g.add_color_stop_rgba(1, 0.55, 0.8, 1.0, 0)
        ctx.set_source(g); ctx.arc(0, 0, 70 * k, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    elif what == "cup":
        ctx.save(); ctx.translate(x, y)
        M.rrect(ctx, -10 * k, -14 * k, 20 * k, 24 * k, 3 * k); ctx.set_source_rgba(*RIM, 0.95); ctx.fill()
        for i in range(2):
            ctx.move_to(-3 * k + i * 6 * k, -18 * k)
            ctx.curve_to(-8 * k + i * 6 * k, -28 * k - 3 * math.sin(gt * 3 + i), 2 * k + i * 6 * k, -34 * k, -3 * k + i * 6 * k, -44 * k)
        ctx.set_source_rgba(1, 1, 1, 0.45); ctx.set_line_width(2); ctx.stroke(); ctx.restore()
    elif what == "flower":
        ctx.save(); ctx.translate(x, y)
        ctx.move_to(0, 0); ctx.line_to(0, -44 * k); ctx.set_source_rgba(0.5, 0.85, 0.5, 0.9); ctx.set_line_width(3); ctx.stroke()
        for i in range(5):
            a = i * 2 * math.pi / 5 + gt
            ctx.arc(math.cos(a) * 8 * k, -50 * k + math.sin(a) * 8 * k, 6 * k, 0, 2 * math.pi)
            ctx.set_source_rgba(1.0, 0.55, 0.62, 0.95); ctx.fill()
        ctx.restore()
    elif what == "ball":
        ctx.arc(x + 10 * k * f, y, 16 * k, 0, 2 * math.pi); ctx.set_source_rgba(*RIM, 0.95); ctx.fill()
    elif what == "briefcase":
        M.rrect(ctx, x - 22 * k, y, 44 * k, 32 * k, 4 * k); ctx.set_source_rgba(0.42, 0.30, 0.2, 1); ctx.fill()
    elif what == "balloon":
        by = y - 150 * k + math.sin(gt * 1.7) * 6
        ctx.move_to(x, y); ctx.curve_to(x + 10 * f, y - 50 * k, x - 10 * f, y - 100 * k, x, by + 30 * k)
        ctx.set_source_rgba(1, 1, 1, 0.6); ctx.set_line_width(1.5); ctx.stroke()
        ctx.save(); ctx.translate(x, by); ctx.scale(1, 1.2); ctx.arc(0, 0, 26 * k, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgba(1.0, 0.35, 0.38, 0.95); ctx.fill()


def draw(ctx, x, floor, s, kind, act, gt, a=1.0, facing=1, face=None, seed=0.0, hold=None, dim=False):
    if a <= 0:
        return None
    f = 1 if facing >= 0 else -1
    child = kind in ("child", "girl")
    k = s * (0.66 if child else (0.9 if kind == "teen" else 1.0))
    old = kind in ("old", "you_old")
    ember = kind in ("you", "you_old")
    p = pose(act, gt, seed)
    if old:
        p["lean"] += 11; p["kneeN"] += 8; p["kneeF"] += 8
    if p["lie"]:
        return _sleeping(ctx, x, floor, k, kind, gt, a, f)
    TH, SH, TOR, NECK = 74 * k, 72 * k, 104 * k, 10 * k
    R = (44 if not child else 50) * k
    UA, FA = 58 * k, 54 * k
    legs_h = TH + SH
    hx = x
    hy = floor - legs_h - p["bob"] * k - p["hop"] * k
    if p["sit"]:
        hy = floor - (SH + 6 * k) * (1.0 if p["sit"] == 1.0 else 1.0) + (0 if p["sit"] == 1.0 else -p["sit"] * k * 0)
        if p["sit"] == 1.0:
            hy = floor - SH - 8 * k
        else:
            hy = floor - SH * 0.95
    lean = p["lean"] * D
    nx, ny = hx + math.sin(lean) * TOR * f, hy - math.cos(lean) * TOR
    tilt = lean + p["tilt"] * D
    cx, cy = nx + math.sin(tilt) * (NECK + R) * f, ny - math.cos(tilt) * (NECK + R) * 0.92
    sx, sy = nx - math.sin(lean) * 10 * k * f, ny + math.cos(lean) * 10 * k

    def leg(hip, knee):
        a1 = hip * D; a2 = (hip - knee) * D
        kx, ky = _limb(hx, hy, a1, TH, f)
        fx, fy = _limb(kx, ky, a2, SH, f)
        return (kx, ky), (fx, fy)

    def arm(sh, el):
        a1 = sh * D; a2 = (sh + el) * D
        ex, ey = _limb(sx, sy, a1, UA, f)
        wx, wy = _limb(ex, ey, a2, FA, f)
        return (ex, ey), (wx, wy)

    lN, lF = leg(p["hipN"], p["kneeN"]), leg(p["hipF"], p["kneeF"])
    aN, aF = arm(p["shN"], p["elN"]), arm(p["shF"], p["elF"])
    LW, TW = 22 * k, 60 * k

    if ember:
        col = EMBER
        rim = (1.0, 0.86, 0.6)
        far = (0.82, 0.42, 0.13)
    else:
        col = (0.16, 0.16, 0.18) if dim else INK
        rim = (0.55, 0.55, 0.58) if dim else RIM
        far = (0.10, 0.09, 0.12) if not dim else (0.12, 0.12, 0.14)
    ra = a * (0.9 if not dim else 0.5)

    def seg_path(pts, w):
        def P(c):
            c.move_to(*pts[0])
            for q in pts[1:]:
                c.line_to(*q)
        return P, w

    def foot(fx, fy):
        return seg_path([(fx - 4 * k * f, fy), (fx + 18 * k * f, fy)], 18 * k)

    parts_far = [seg_path([(hx, hy), lF[0], lF[1]], LW), foot(*lF[1]), seg_path([(sx, sy), aF[0], aF[1]], LW * 0.9)]
    torso = [seg_path([(hx, hy), (nx, ny)], TW)]
    parts_near = [seg_path([(hx, hy), lN[0], lN[1]], LW), foot(*lN[1])]
    arm_near = [seg_path([(sx, sy), aN[0], aN[1]], LW * 0.9)]

    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    # soft floor shadow
    ctx.save(); ctx.translate(x, floor + 3); ctx.scale(1, 0.18)
    sh_a = 0.35 * a * (1 - min(1.0, p["hop"] / 120))
    g = cairo.RadialGradient(0, 0, 4, 0, 0, 80 * k)
    g.add_color_stop_rgba(0, 0, 0, 0, sh_a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g); ctx.arc(0, 0, 80 * k, 0, 2 * math.pi); ctx.fill(); ctx.restore()

    def stroke_group(group, color, rimc, extra=4.5):
        for P, w in group:
            ctx.new_path(); P(ctx); ctx.set_line_width(w + extra * 2); ctx.set_source_rgba(*rimc, ra); ctx.stroke()
        for P, w in group:
            ctx.new_path(); P(ctx); ctx.set_line_width(w); ctx.set_source_rgba(*color, a); ctx.stroke()

    stroke_group(parts_far, far, rim)
    if kind == "mom" or kind == "girl":          # dress
        ctx.new_path()
        ctx.move_to(hx - 18 * k, hy - 30 * k); ctx.line_to(hx + 18 * k, hy - 30 * k)
        ctx.line_to(hx + 40 * k, hy + 52 * k); ctx.line_to(hx - 40 * k, hy + 52 * k); ctx.close_path()
        ctx.set_source_rgba(*rim, ra); ctx.set_line_width(9); ctx.stroke_preserve(); ctx.set_source_rgba(*col, a); ctx.fill()
    stroke_group(parts_near if kind not in ("mom", "girl") else [], col, rim)
    if kind in ("mom", "girl"):
        stroke_group(parts_near, col, rim)
    stroke_group(torso, col, rim)
    if ember:                                      # warm shading on the torso
        g = cairo.LinearGradient(0, ny, 0, hy)
        g.add_color_stop_rgba(0, *EMBER_HI, 0.55 * a); g.add_color_stop_rgba(1, *EMBER_HI, 0)
        ctx.new_path(); ctx.move_to(hx, hy); ctx.line_to(nx, ny); ctx.set_line_width(TW * 0.5); ctx.set_source(g); ctx.stroke()
    # head
    if kind in ("mom", "girl"):                    # hair: bun / ponytail behind
        bx, by = cx - R * 0.78 * f, cy - R * 0.35
        if kind == "girl":
            bx, by = cx - R * 0.9 * f, cy + R * 0.1 + math.sin(gt * 4) * 2
        ctx.new_path(); ctx.arc(bx, by, R * 0.45, 0, 2 * math.pi)
        ctx.set_source_rgba(*rim, ra); ctx.set_line_width(9); ctx.stroke_preserve(); ctx.set_source_rgba(*col, a); ctx.fill()
    ctx.new_path(); ctx.arc(cx, cy, R, 0, 2 * math.pi)
    ctx.set_source_rgba(*rim, ra); ctx.set_line_width(9); ctx.stroke_preserve()
    if ember:
        g = cairo.RadialGradient(cx - R * 0.3, cy - R * 0.4, R * 0.1, cx, cy, R * 1.1)
        g.add_color_stop_rgba(0, *EMBER_HI, a); g.add_color_stop_rgba(1, *EMBER, a)
        ctx.set_source(g)
    else:
        ctx.set_source_rgba(*col, a)
    ctx.fill()
    if old:                                        # flat cap + white beard + cane
        ctx.new_path()
        ctx.move_to(cx - R * 0.98, cy - R * 0.28)
        ctx.curve_to(cx - R * 0.9, cy - R * 1.25, cx + R * 0.9, cy - R * 1.25, cx + R * 0.98 * 1, cy - R * 0.3)
        ctx.close_path(); ctx.set_source_rgba(0.24, 0.22, 0.26, a); ctx.fill()
        ctx.new_path(); ctx.move_to(cx + R * 0.2 * f, cy - R * 0.36); ctx.line_to(cx + R * 1.45 * f, cy - R * 0.22)
        ctx.set_line_width(7 * k); ctx.set_source_rgba(0.24, 0.22, 0.26, a); ctx.stroke()
        ctx.new_path()
        ctx.move_to(cx - R * 0.70, cy + R * 0.38)
        ctx.curve_to(cx - R * 0.55, cy + R * 1.40, cx + R * 0.55, cy + R * 1.40, cx + R * 0.70, cy + R * 0.38)
        ctx.curve_to(cx + R * 0.3, cy + R * 0.62, cx - R * 0.3, cy + R * 0.62, cx - R * 0.70, cy + R * 0.38)
        ctx.set_source_rgba(0.95, 0.95, 0.93, a); ctx.fill()
        if act not in ("sit", "sit_phone", "hug", "carry", "cheer", "wave", "dance", "jump"):
            tip = (aF[1][0] + 8 * k * f, floor)
            ctx.new_path(); ctx.move_to(aF[1][0], aF[1][1] - 6 * k); ctx.line_to(*tip)
            ctx.set_line_width(6 * k); ctx.set_source_rgba(0.55, 0.38, 0.22, a); ctx.stroke()
    fk = face or AUTO_FACE.get(act) or ("happy" if kind in ("child", "girl") else "none" if not ember else "proud")
    if fk != "none":
        fxc = cx + R * 0.12 * f
        if ember:
            ctx.push_group(); M.face(ctx, fxc, cy, R * 0.95, fk, gt, 1.0, seed=seed); pat = ctx.pop_group()
            ctx.set_source_rgba(0.18, 0.08, 0.03, 0.92 * a); ctx.mask(pat)
        else:
            M.face(ctx, fxc, cy, R * 0.95, fk, gt, a, seed=seed)
    # near arm last (in front of the body), hand + held object
    stroke_group(arm_near, col, rim)
    for (P, w) in arm_near:
        pass
    hand = aN[1]
    if hold or act in ("phone", "sit_phone"):
        _hold(ctx, hold or "phone", hand[0] + 4 * k * f, hand[1] - 6 * k, k, gt, f)
    ctx.restore()
    return (cx, cy, R)


def _sleeping(ctx, x, floor, k, kind, gt, a, f):
    br = math.sin(gt * 1.2) * 2
    col = EMBER if kind in ("you", "you_old") else INK
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    y = floor - 22 * k
    ctx.new_path(); ctx.move_to(x - 120 * k, y); ctx.line_to(x + 60 * k, y - br)
    ctx.set_source_rgba(*RIM, 0.9 * a); ctx.set_line_width(54 * k + 9); ctx.stroke_preserve()
    ctx.set_source_rgba(*col, a); ctx.set_line_width(54 * k); ctx.stroke()
    ctx.new_path(); ctx.arc(x + 112 * k, y - 18 * k, 44 * k, 0, 2 * math.pi)
    ctx.set_source_rgba(*RIM, 0.9 * a); ctx.set_line_width(9); ctx.stroke_preserve(); ctx.set_source_rgba(*col, a); ctx.fill()
    for i in range(3):
        q = (gt * 0.5 + i / 3) % 1
        ctx.select_font_face(M.DISPLAY); ctx.set_font_size((20 + 16 * q) * k)
        ctx.move_to(x + 150 * k + q * 60 * k, y - 80 * k - q * 110 * k); ctx.set_source_rgba(1, 1, 1, (1 - q) * a); ctx.show_text("z")
    ctx.restore()
    return (x + 112 * k, y - 18 * k, 44 * k)
