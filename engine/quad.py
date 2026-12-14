"""QUAD format (owner 2026-12-09: "study the trending TikToks/Reels with 1M+ views and make them in our style").
Studied: a 1.2M-view 20 s money race - four people with the same salary in a 2x2 grid, each under a coloured spotlight
with a glass jar, huge numbers under the jars, events hit them (burnout, a shopping spree), who reaches the goal
first wins and the camera zooms into the winner while coins burst. Never copied: our own black stage, white line-art
pawns with faces, gold accent, Grandpa in his rocking chair under the grid, our own music.

Scene {"type": "quad", "duration": 3,
  "hook": true, "title": ["SAME SALARY. 4 HABITS.", "*WHO HITS $100K FIRST?*"],   hook scene only (*word* = gold)
  "goal": 100000, "prefix": "$",                       the jar is full at the goal (carried)
  "clock": ["MONTH 1", "MONTH 6", "YEAR 1"],            steps through during the scene; numbers rise over the scene
  "panels": [{panel}, {panel}, {panel}, {panel}],       top-left, top-right, bottom-left, bottom-right
  "winner": 3, "zoom": true,                            camera flies into the winner, coins burst out of the jar
  "say": "...", "say_at": 0.4, "child": "phone"|"sit"|"down", "dim_at": 1.0,
  "punch": ["...", "*...*"], "slogan": [...], "note": "EXAMPLE: 7% A YEAR. NOT PROMISED."}
Panel (label, color, num carry over to the next scene):
  {"label": "SPENDER", "color": "red"|"blue"|"purple"|"green"|"gold", "num": 14000,
   "act": idle cheer slump walk phone point run jump wave work talk dance, "face": happy sad cry angry worried shock
   tired confused proud none, "stamp": "BURNOUT" | "-$5K", "stamp_at": 0.8, "fx": "coins_in"|"coins_out"}
"""
import copy
import math
import cairo
import mono as M
import legend as L

W, H = M.W, M.H
TYPES = ("quad",)
COLORS = {"red": (0.95, 0.36, 0.32), "blue": (0.42, 0.70, 1.0), "purple": (0.72, 0.58, 1.0),
          "green": (0.42, 0.88, 0.55), "gold": M.ACCENT}
PW, PH = 540, 410                    # one panel
TOP = 420                            # top of the grid (title + clock above); grid ends at 1240
GF = 1415                            # Grandpa's floor: his GRANDPA label stays above the Shorts bottom band (1490)
FXS = ("coins_in", "coins_out")
ease, ease_out, clamp, back = M.ease, M.ease_out, M.clamp, M.back


def _mix(a, b, p):
    return a + (b - a) * p


def carry(scenes):
    st = [dict(label="", color="blue", num=0) for _ in range(4)]
    goal, prefix = 100000, "$"
    out = []
    for s in scenes:
        if s.get("type") not in TYPES:
            out.append(s); continue
        s = copy.deepcopy(s)
        goal = s.get("goal", goal); prefix = s.get("prefix", prefix)
        s["_goal"], s["_prefix"] = goal, prefix
        s["_prev"] = [dict(x) for x in st]
        for i, p in enumerate((s.get("panels") or [])[:4]):
            for k in ("label", "color", "num"):
                if k in p:
                    st[i][k] = p[k]
        s["_cur"] = [dict(x) for x in st]
        out.append(s)
    return out


def short(v, prefix):
    v = int(round(v))
    if abs(v) >= 1_000_000:
        return f"{prefix}{v / 1e6:.1f}M".replace(".0M", "M")
    if abs(v) >= 10_000:
        return f"{prefix}{v // 1000}K"
    return f"{prefix}{v:,}"


def origin(i):
    return (i % 2) * PW, TOP + (i // 2) * PH


def jar(ctx, x, floor, level, col, a, gt, burst=0.0):
    jw, jh = 92, 150
    jx, jy = x - jw / 2, floor - jh
    if level > 0.003:
        top = floor - 6 - (jh - 18) * clamp(level)
        ctx.save(); M.rrect(ctx, jx + 6, top, jw - 12, floor - 4 - top, 8); ctx.clip()
        g = cairo.LinearGradient(0, top, 0, floor)
        g.add_color_stop_rgba(0, 1.0, 0.86, 0.45, a); g.add_color_stop_rgba(1, 0.85, 0.6, 0.18, a)
        ctx.set_source(g); ctx.paint()
        ctx.set_source_rgba(0.55, 0.36, 0.08, 0.55 * a); ctx.set_line_width(1.6)
        r = 0
        for yy in range(int(floor - 10), int(top), -10):
            for xx in range(int(jx) + 14 + (r % 2) * 8, int(jx + jw) - 10, 16):
                ctx.new_sub_path(); ctx.save(); ctx.translate(xx, yy); ctx.scale(1, 0.45); ctx.arc(0, 0, 7, 0, 6.3); ctx.restore()
            r += 1
        ctx.stroke(); ctx.restore()
        gl = cairo.RadialGradient(x, floor - jh / 2, 6, x, floor - jh / 2, 150)
        gl.add_color_stop_rgba(0, 1, 0.85, 0.4, 0.28 * level * a); gl.add_color_stop_rgba(1, 1, 0.8, 0.4, 0)
        ctx.save(); ctx.set_source(gl); ctx.arc(x, floor - jh / 2, 150, 0, 6.3); ctx.fill(); ctx.restore()
    path = lambda c: (c.move_to(jx + 10, jy + 4), c.line_to(jx + 4, jy + 20), c.line_to(jx + 2, floor - 10),
                      c.curve_to(jx + 2, floor, jx + 8, floor, jx + 14, floor), c.line_to(jx + jw - 14, floor),
                      c.curve_to(jx + jw - 8, floor, jx + jw - 2, floor, jx + jw - 2, floor - 10),
                      c.line_to(jx + jw - 4, jy + 20), c.line_to(jx + jw - 10, jy + 4))
    ctx.save(); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.new_path(); path(ctx); ctx.set_source_rgba(1, 1, 1, 0.9 * a); ctx.set_line_width(3.2); ctx.stroke()
    M.rrect(ctx, jx + 6, jy - 12, jw - 12, 14, 4); ctx.set_source_rgba(*(col + (0.95 * a,))); ctx.fill()
    ctx.new_path(); ctx.move_to(jx + 14, jy + 30); ctx.line_to(jx + 12, floor - 26)
    ctx.set_source_rgba(1, 1, 1, 0.22 * a); ctx.set_line_width(5); ctx.stroke()
    ctx.restore()
    if burst > 0:                                   # the winner: coins fly out in every direction
        for i in range(26):
            ang = -math.pi / 2 + ((i * 47) % 100 - 50) / 50 * 1.25
            sp = 260 + (i * 31) % 180
            q = clamp(burst * 1.4 - (i % 5) * 0.05)
            cx = x + math.cos(ang) * sp * q; cy = jy + 10 + math.sin(ang) * sp * q + 420 * q * q
            ctx.save(); ctx.translate(cx, cy); ctx.scale(abs(math.cos(gt * 8 + i)) * 0.8 + 0.2, 1)
            ctx.arc(0, 0, 13, 0, 6.3); ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1] * 0.92, M.ACCENT[2] * 0.5, a * (1 - q * 0.3)); ctx.fill_preserve()
            ctx.set_source_rgba(0.5, 0.32, 0.06, a); ctx.set_line_width(2); ctx.stroke(); ctx.restore()


def coin_flow(ctx, x0, y0, kind, p, a, gt):
    if p <= 0 or p >= 1.4:
        return
    jx, jtop = x0 + 350, y0 + PH - 100 - 150
    for i in range(6):
        q = clamp((p - i * 0.09) / 0.55)
        if q <= 0 or q >= 1:
            continue
        if kind == "coins_in":
            x = _mix(x0 + 240, jx, ease(q)); y = _mix(y0 + 170, jtop + 20, ease(q)) - math.sin(q * math.pi) * 60
        else:
            x = _mix(jx, x0 + 30, ease(q)) + i * 4; y = _mix(jtop + 40, y0 + 120, ease(q)) - math.sin(q * math.pi) * 50
        ctx.save(); ctx.translate(x, y); ctx.scale(abs(math.cos(gt * 9 + i)) * 0.8 + 0.2, 1); ctx.arc(0, 0, 11, 0, 6.3)
        ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1] * 0.92, M.ACCENT[2] * 0.5, a); ctx.fill(); ctx.restore()


def stamp(ctx, txt, x, y, p, col, a):
    if p <= 0 or not txt:
        return
    s = back(clamp(p / 0.35)) if p < 0.35 else 1.0
    ctx.save(); ctx.translate(x, y); ctx.rotate(-0.06); ctx.scale(s, s)
    ctx.select_font_face(M.LABEL, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(30)
    e = ctx.text_extents(txt); w = e.width + 40
    M.rrect(ctx, -w / 2, -26, w, 50, 25); ctx.set_source_rgba(0.98, 0.97, 0.95, 0.96 * a); ctx.fill()
    M.rrect(ctx, -w / 2, -26, w, 50, 25); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.set_line_width(4); ctx.stroke()
    ctx.move_to(-e.width / 2 - e.x_bearing, 11); ctx.set_source_rgba(col[0] * 0.7, col[1] * 0.5, col[2] * 0.5, a); ctx.show_text(txt)
    ctx.restore()


def num_at(scene, i, t, dur):
    pv, cu = scene["_prev"][i]["num"], scene["_cur"][i]["num"]
    at = 0.1 if scene.get("clock") else 0.25
    ramp = dur * 0.82 - at if scene.get("clock") else min(2.2, dur * 0.7)
    if scene.get("hook") and not scene.get("clock"):
        return cu
    return _mix(pv, cu, ease((t - at) / ramp))


def panel(ctx, scene, i, t, dur, gt, lead, a=1.0):
    x0, y0 = origin(i)
    cu = scene["_cur"][i]; p = (scene.get("panels") or [{}] * 4)[i] if i < len(scene.get("panels") or []) else {}
    col = COLORS.get(cu["color"], COLORS["blue"])
    floor = y0 + PH - 100
    # spotlight from a lamp
    lx = x0 + PW / 2
    cone = cairo.LinearGradient(0, y0 + 70, 0, floor + 10)
    cone.add_color_stop_rgba(0, col[0], col[1], col[2], 0.42 * a); cone.add_color_stop_rgba(1, col[0], col[1], col[2], 0.05 * a)
    ctx.save(); ctx.move_to(lx - 34, y0 + 78); ctx.line_to(lx + 34, y0 + 78); ctx.line_to(lx + 200, floor + 8); ctx.line_to(lx - 200, floor + 8)
    ctx.close_path(); ctx.set_source(cone); ctx.fill(); ctx.restore()
    ctx.save(); ctx.translate(lx, floor + 8); ctx.scale(1, 0.16); ctx.arc(0, 0, 200, 0, 6.3); ctx.restore()
    ctx.set_source_rgba(col[0], col[1], col[2], 0.35 * a); ctx.fill()
    ctx.save(); ctx.move_to(lx - 36, y0 + 78); ctx.line_to(lx - 22, y0 + 58); ctx.line_to(lx + 22, y0 + 58); ctx.line_to(lx + 36, y0 + 78)
    ctx.close_path(); ctx.set_source_rgba(0.85, 0.85, 0.88, a); ctx.fill(); ctx.restore()
    # label
    if cu["label"]:
        M.label(ctx, cu["label"], lx, y0 + 34, 28, a, col, track=0.2)
    # pawn + jar
    v = num_at(scene, i, t, dur)
    level = clamp(v / max(1.0, float(scene["_goal"])))
    act = p.get("act", "idle"); fk = p.get("face")
    if act in ("dance", "talk"):
        fk = fk if fk is not None else M.AUTO_FACE.get(act)
    k = 0.72
    px = x0 + 180
    ctx.save(); ctx.translate(px, floor); ctx.scale(k, k); ctx.translate(-px, -M.FLOOR)
    M.pawn(ctx, px, 1.0, a, "pawn", act, gt + i * 0.7, face_kind=fk)
    ctx.restore()
    win = scene.get("winner") == i and scene.get("zoom")
    jar(ctx, x0 + 350, floor, level, col, a, gt, burst=clamp((t - 0.5) / 1.6) if win else 0.0)
    if p.get("fx"):
        coin_flow(ctx, x0, y0, p["fx"], (t - p.get("fx_at", 0.3)) / 1.1, a, gt)
    # the number under the floor
    hero = lead == i
    txt = short(v, scene["_prefix"])
    neg = v < 0
    if neg:
        M.label(ctx, txt, lx, floor + 60, 58, a, COLORS["red"], track=0.02)
    else:
        M.display(ctx, ("*" + txt + "*") if hero else txt, lx, floor + 60, 62, a, maxw=500)
    if p.get("stamp"):
        stamp(ctx, p["stamp"], x0 + 180, y0 + 112, t - p.get("stamp_at", 0.8), COLORS["red"] if p["stamp"].startswith("-") or p.get("bad", True) else col, a)


def draw(ctx, scene, t, dur, style, gt):
    if "_cur" not in scene:
        scene = carry([scene])[0]
    M.paint_bg(ctx, gt)
    nums = [scene["_cur"][i]["num"] for i in range(4)]
    lead = scene.get("winner", max(range(4), key=lambda i: nums[i]) if any(nums) else -1)
    dk = ease((t - scene["dim_at"]) / 0.7) if "dim_at" in scene else 0.0
    # camera: zoom into the winner
    z, cx, cy, ty = 1.0, W / 2, TOP + PH, TOP + PH
    if scene.get("zoom") and scene.get("winner") is not None:
        wx, wy = origin(scene["winner"])
        q = ease(t / 0.9)
        z = _mix(1.0, 1.6, q); cx = _mix(W / 2, wx + PW / 2, q); cy = _mix(TOP + PH, wy + PH / 2, q); ty = _mix(TOP + PH, 720, q)
    ctx.push_group()
    ctx.save(); ctx.translate(W / 2, ty); ctx.scale(z, z); ctx.translate(-cx, -cy)
    for i in range(4):
        fa = 1.0
        if scene.get("zoom") and scene.get("winner") is not None and i != scene["winner"]:
            fa = 1 - ease(t / 0.6)
        panel(ctx, scene, i, t, dur, gt, lead, fa)
    # thin grid lines
    if z < 1.05:
        ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.12); ctx.set_line_width(2)
        ctx.move_to(W / 2, TOP + 20); ctx.line_to(W / 2, TOP + 2 * PH - 20); ctx.move_to(30, TOP + PH); ctx.line_to(W - 30, TOP + PH); ctx.stroke(); ctx.restore()
    ctx.restore()
    sg = ease((t - scene.get("slogan_at", 1.4) + 0.3) / 0.4) if scene.get("slogan") else 0.0   # 2026-12-10: the end lines get a clean stage
    grid = ctx.pop_group(); ctx.set_source(grid); ctx.paint_with_alpha((1 - 0.75 * dk) * (1 - 0.85 * sg))
    # clock pill in the middle of the grid
    if scene.get("clock") and not scene.get("zoom"):
        cl = scene["clock"]; span = dur * 0.82
        i = min(len(cl) - 1, int(clamp(t / span) * len(cl)))
        pop = back(clamp((t - i * span / len(cl)) / 0.18)) if i else 1.0
        ctx.save(); ctx.select_font_face(M.LABEL, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(40 * (0.9 + 0.1 * pop))
        e = ctx.text_extents(cl[i]); w = e.width + 56
        M.rrect(ctx, W / 2 - w / 2, TOP + PH - 34, w, 68, 34); ctx.set_source_rgba(0.04, 0.04, 0.05, 0.95 * (1 - dk)); ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.8 * (1 - dk)); ctx.set_line_width(3); ctx.stroke()
        ctx.move_to(W / 2 - e.width / 2 - e.x_bearing, TOP + PH + 14); ctx.set_source_rgba(1, 1, 1, 1 - dk); ctx.show_text(cl[i]); ctx.restore()
    # headline / goal line
    lines = scene.get("title") or []
    if lines:
        ta = 1.0 if scene.get("hook") else ease((t - scene.get("title_at", 0.1)) / 0.4)
        for i, ln in enumerate(lines):
            M.display(ctx, ln, W / 2, M.title_y({}, 262) + i * 84, 72, ta, maxw=1000)
    elif not scene.get("punch") and not scene.get("zoom"):
        M.label(ctx, "FIRST TO " + short(scene["_goal"], scene["_prefix"]) + " WINS", W / 2, 300, 30, 0.9, M.SOFT)
    if scene.get("punch"):
        pa_ = scene.get("punch_at", 0.3)
        for i, ln in enumerate(scene["punch"]):
            a = ease((t - pa_ - i * 0.7) / 0.45)
            if a > 0:
                M.display(ctx, ln, W / 2, M.title_y({}, 262) + i * 78, 60, a, maxw=1000)
    # Grandpa + grandchild under the grid
    ctx.save(); ctx.translate(0, GF - M.FLOOR)
    talking = bool(scene.get("say")) and t > scene.get("say_at", 0.4)
    L.rocking_grandpa(ctx, 150, 0.6, 1.0, gt, talking)   # small + far left: his cap stays under the SAVER number
    ch = scene.get("child", "sit")
    L.sitting_child(ctx, 390, 0.58, 1.0, gt, phone=ch == "phone", down=ease((t - 0.6) / 0.8) if ch == "down" else 0.0)
    ctx.restore()
    if scene.get("say"):
        # beside the grandchild, tail to Grandpa: above him are the bottom panels' numbers, which must stay readable
        M.say_bubble(ctx, scene["say"], 460, GF - 104, ease((t - scene.get("say_at", 0.4)) / 0.35), tail="left", wrap=360)
    if scene.get("slogan"):
        sa = ease((t - scene.get("slogan_at", 1.4)) / 0.5)
        n = len(scene.get("punch") or [])
        for i, ln in enumerate(scene["slogan"]):
            if sa > 0:
                M.display(ctx, ln, W / 2, M.title_y({}) + n * 80 + 30 + i * 70, 58, sa, maxw=960)
    if scene.get("note"):
        M.note(ctx, scene["note"], 0.8, left=250)   # the GRANDPA label sits on the same row


def sfx_events(scene, dur, first=False):
    if "_cur" not in scene:
        scene = carry([scene])[0]
    ev = [(0.02, "boom", 0.5)] if scene.get("hook") else []
    if scene.get("clock"):
        cl = scene["clock"]
        for i in range(1, len(cl)):
            ev.append((i * dur * 0.82 / len(cl), "tick", 0.24))
    for i, p in enumerate((scene.get("panels") or [])[:4]):
        if scene["_cur"][i]["num"] > scene["_prev"][i]["num"]:
            ev.append((0.4 + i * 0.13, "coin", 0.14))
        if p.get("stamp"):
            ev.append((p.get("stamp_at", 0.8), "buzz" if p.get("bad", True) else "ding", 0.3))
        if p.get("fx") == "coins_in":
            ev.append((p.get("fx_at", 0.3) + 0.4, "coin", 0.2))
        elif p.get("fx") == "coins_out":
            ev.append((p.get("fx_at", 0.3) + 0.1, "whoosh", 0.2))
        if p.get("act") == "phone":
            ev.append((0.3 + i * 0.1, "phone", 0.12))
    if scene.get("zoom"):
        ev += [(0.1, "whoosh", 0.3), (0.6, "cash", 0.4), (0.9, "sparkle", 0.3)]
    if "dim_at" in scene:
        ev.append((scene["dim_at"], "whoosh", 0.18))
    if scene.get("say"):
        ev.append((scene.get("say_at", 0.4), "pop", 0.12))
    if scene.get("punch"):
        ev.append((scene.get("punch_at", 0.3) + 0.7, "ding", 0.3))
    if scene.get("slogan"):
        ev.append((scene.get("slogan_at", 1.4), "chime", 0.4))
    return [(t, n, g) for t, n, g in ev if t < dur]


def validate(script, errs):
    for k, s in enumerate(script.get("scenes", [])):
        if s.get("type") not in TYPES:
            continue
        p = "scene %d: " % k
        if len(s.get("say", "")) > 60: errs.append(p + "quad say max 60 chars")
        pans = s.get("panels")
        if pans is not None and (not isinstance(pans, list) or len(pans) > 4): errs.append(p + "quad panels: list of up to 4")
        for q in pans or []:
            for kk in q:
                if kk not in ("label", "color", "num", "act", "face", "stamp", "stamp_at", "bad", "fx", "fx_at"):
                    errs.append(p + "quad panel: unknown key " + kk)
            if q.get("color", "blue") not in COLORS: errs.append(p + "quad color, one of " + ", ".join(COLORS))
            if q.get("act", "idle") not in M.ACTS: errs.append(p + "quad act, one of " + ", ".join(M.ACTS))
            if q.get("face") and q["face"] not in M.FACES: errs.append(p + "quad face, one of " + ", ".join(M.FACES))
            if q.get("fx") and q["fx"] not in FXS: errs.append(p + "quad fx, one of " + ", ".join(FXS))
            if len(q.get("label", "")) > 12: errs.append(p + "quad label max 12 chars")
            if len(q.get("stamp", "")) > 12: errs.append(p + "quad stamp max 12 chars")
        if s.get("winner") is not None and s["winner"] not in (0, 1, 2, 3): errs.append(p + "quad winner 0..3")
        cl = s.get("clock")
        if cl is not None and (not isinstance(cl, list) or not 1 <= len(cl) <= 12 or any(len(str(c)) > 12 for c in cl)):
            errs.append(p + "quad clock: list of 1..12 labels, max 12 chars each")
