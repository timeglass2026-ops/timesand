"""HOUSE format (owner 2026-12-02, from the @moneyinmono study): ONE set for the whole video, two houses cut open side
by side, two people with the same pay living through the years. Nothing is explained with words in the picture: the
viewer WATCHES the difference pile up (jar of coins, boxes of new things, a debt balloon, photos on the wall, a money
tree, a golden roof). A year counter keeps ticking, each house has its own running number, the lead flips halfway.
Grandpa sits in his rocking chair under the houses with the grandchild and comments in short bubbles; the last scene
lands a two-line punch (white line + gold line) and the slogan. Our own drawings, our own music, MONO type system.

Scene {"type": "house", "duration": 4,
  "hook": true, "title": ["SAME PAY.", "*ONE NEW PHONE A YEAR.*"],   headline on top (*word* = gold), hook scene only
  "labels": ["UPGRADES", "KEEPS IT"],                                 caps labels in the roof gables (carried forward)
  "lead": "left"|"right"|"",                                          that house's label + number turn gold
  "year": 3, "year_label": "YEAR",                                    counter rolls from the previous scene's value
  "focus": "left"|"right"|"",                                         camera leans into one house (smooth)
  "left":  {side state}, "right": {side state},
  "say": "Watch his jar, kiddo.", "say_at": 0.4,                      Grandpa's bubble (max 60 chars)
  "clock": ["DAY 1", "DAY 2", "WEEK 2", "MONTH 3", "YEAR 1"],         the time label steps through the list during the
                                                                      scene (replaces the year counter; numbers and the
                                                                      heap then grow over the WHOLE scene, accelerating)
  "dim_at": 1.2,                                                      houses fade into the dark, only the punch stays
  "child": "phone"|"sit", "punch": ["...", "*...*"], "slogan": [...], "note": "EXAMPLE: 7% A YEAR. NOT PROMISED."}

Side state (numbers and counts carry over to the next scene and animate from the old value to the new one):
  jar 0..1 coins in the glass jar | pile 0..1 coins spilling on the floor | tree 0..1 money tree growing (gold leaves)
  debt 0..3 red DEBT balloon size | boxes 0..6 boxes of bought things | frames 0..6 photos on the wall
  light 0..1 warm lamp | tv true/false blue screen glow | roof "gold"|"" | kid true/false a child in the house
  num {"to": 7000, "prefix": "$", "label": "IN THE JAR"} running number above the roof
  heap 0..1.3 the wasted thing PILES UP in the room (owner 2026-12-09 "money = very spectacular"): bags/cups/boxes
       drop from the ceiling, the mound grows faster and faster and at 1.0 it buries the person; heap_kind
       "bag"|"cup"|"box"|"can"|"bottle" (carried) | cash 0..1 bundles of banknotes stacking up on the cabinet
  elder true/false a loved one (old mother/father) stands by the armchair; true -> false = they fade out, the chair
       stays empty in a cold light (owner 2026-12-09 "time = very sad") | gray 0..1 the colour/warmth drains from
       the room | rain true/false rain on the window
  face / kid_face / elder_face: happy sad cry angry worried shock tired confused proud none (default: from the act)
  plate true/false a table set for one with a burning candle (a place kept for someone)
  not carried: act (away = nobody but the loved one is home, idle cheer slump walk phone point run jump wave work dance), x 0..1 position, walk_to 0..1,
               kid_act, fx "payday"|"spend"|"storm"|"hearts"
"""
import copy
import math
import cairo
import mono as M
import legend as L

W, H = M.W, M.H
TYPES = ("house",)
HF = 1130                          # house floor
WALL = 330                         # wall height
HW = 450                           # house width
CENTERS = {"left": 285, "right": 795}
GF = 1415                          # Grandpa's floor (owner 2026-12-09: above the Shorts bottom band)
RED = M.RED                        # Studio (iOS) system colours
BLUE = (0.45, 0.72, 1.0)
WARM = (1.0, 0.80, 0.45)
CARRY = ("jar", "pile", "tree", "debt", "boxes", "frames", "light", "tv", "roof", "kid", "num",
         "heap", "heap_kind", "cash", "elder", "gray", "rain", "plate")
DEFAULT = dict(jar=0.0, pile=0.0, tree=0.0, debt=0.0, boxes=0, frames=0, light=0.8, tv=False, roof="", kid=False,
               num=None, heap=0.0, heap_kind="bag", cash=0.0, elder=False, gray=0.0, rain=False, plate=False)
HEAP_KINDS = ("bag", "cup", "box", "can", "bottle")
HEAP_FULL = 96                     # objects in a room-filling mound (heap 1.0)
ACTS = M.ACTS + ("dance", "talk", "away")
FXS = ("payday", "spend", "storm", "hearts", "cashrain")
ease, ease_out, clamp, back = M.ease, M.ease_out, M.clamp, M.back


# ---------------------------------------------------------------- state carried across scenes
def carry(scenes):
    """Fill each house scene with the full state of both houses before (_prev) and after (_cur) it."""
    st = {"left": dict(DEFAULT), "right": dict(DEFAULT)}
    year, labels, focus = None, ["", ""], ""
    out = []
    for s in scenes:
        if s.get("type") not in TYPES:
            out.append(s); continue
        s = copy.deepcopy(s)
        for side in ("left", "right"):
            s["_prev_" + side] = dict(st[side])
            for k, v in (s.get(side) or {}).items():
                if k in CARRY:
                    st[side][k] = v
            s["_cur_" + side] = dict(st[side])
        s["_prev_year"] = year if year is not None else s.get("year")
        if s.get("year") is not None:
            year = s["year"]
        s["_year"] = year
        labels = s.get("labels", labels); s["_labels"] = labels
        s["_prev_focus"] = focus; focus = s.get("focus", focus if s.get("hold_focus") else ""); s["_focus"] = focus
        out.append(s)
    return out


def _mix(a, b, p):
    return a + (b - a) * p


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------- house parts (white line art)
def _ln(ctx, fn, a, lw=3.0, col=(0.86, 0.86, 0.9)):
    M.glow_stroke(ctx, fn, a, lw, col)


def house_shell(ctx, x0, a, roof_gold, light, tv, gt):
    x1 = x0 + HW; top = HF - WALL
    # warm interior wash (lamp) or cold dark
    g = cairo.RadialGradient(x0 + HW / 2, top + 40, 10, x0 + HW / 2, HF, WALL * 1.3)
    g.add_color_stop_rgba(0, WARM[0], WARM[1], WARM[2], 0.20 * light * a)
    g.add_color_stop_rgba(1, WARM[0], WARM[1], WARM[2], 0.03 * light * a)
    ctx.save(); ctx.rectangle(x0, top, HW, WALL); ctx.set_source_rgba(0.07, 0.07, 0.08, 0.92 * a); ctx.fill_preserve()
    ctx.set_source(g); ctx.fill(); ctx.restore()
    if tv > 0.01:                                         # cold screen light flickers over the room
        fl = 0.75 + 0.25 * math.sin(gt * 9.0) * math.sin(gt * 3.3)
        g = cairo.RadialGradient(x0 + 330, top + 120, 5, x0 + 330, top + 120, 260)
        g.add_color_stop_rgba(0, BLUE[0], BLUE[1], BLUE[2], 0.22 * tv * fl * a); g.add_color_stop_rgba(1, BLUE[0], BLUE[1], BLUE[2], 0)
        ctx.save(); ctx.rectangle(x0, top, HW, WALL); ctx.clip(); ctx.set_source(g); ctx.paint(); ctx.restore()
    # wall planks (soft vertical lines)
    ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.035 * a); ctx.set_line_width(1.5)
    for i in range(1, 9):
        ctx.move_to(x0 + i * HW / 9, top + 6); ctx.line_to(x0 + i * HW / 9, HF - 4)
    ctx.stroke(); ctx.restore()
    # roof: its shape is the video's house style (owner 2026-12-10: "not always the same house")
    style = house_style()
    roof_pts = ROOF_SHAPES.get(style, ROOF_SHAPES["gable"])(x0, x1, top)

    def roof(c):
        c.move_to(*roof_pts[0])
        for p_ in roof_pts[1:]:
            c.line_to(*p_)
    if roof_gold > 0.01:
        ctx.save(); roof(ctx); ctx.close_path()
        ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1] * 0.9, M.ACCENT[2] * 0.6, 0.85 * roof_gold * a); ctx.fill(); ctx.restore()
        _ln(ctx, roof, a * roof_gold, 5.0, M.ACCENT)
    _ln(ctx, roof, a * (1 - 0.6 * roof_gold), 4.0)
    house_details(ctx, style, x0, x1, top, a, gt, light)
    _ln(ctx, lambda c: (c.move_to(x0, top), c.line_to(x1, top)), a, 3.0)
    # walls + floor
    _ln(ctx, lambda c: (c.move_to(x0, top), c.line_to(x0, HF), c.move_to(x1, top), c.line_to(x1, HF)), a, 3.4)
    _ln(ctx, lambda c: (c.move_to(x0 - 14, HF), c.line_to(x1 + 14, HF)), a, 4.0)
    # window (moonlight blue at night, warm when the lamp is on)
    wx, wy = x0 + 170, top + 50
    ctx.save(); ctx.rectangle(wx, wy, 96, 78); ctx.set_source_rgba(0.12, 0.14, 0.2, 0.9 * a); ctx.fill(); ctx.restore()
    for sx in (0.3, 0.7):
        ctx.save(); ctx.arc(wx + 96 * sx, wy + 20, 1.6, 0, 6.3); ctx.set_source_rgba(1, 1, 1, 0.5 * a); ctx.fill(); ctx.restore()
    _ln(ctx, lambda c: (c.rectangle(wx, wy, 96, 78), c.move_to(wx + 48, wy), c.line_to(wx + 48, wy + 78),
                        c.move_to(wx, wy + 39), c.line_to(wx + 96, wy + 39)), a, 2.4)
    # hanging lamp
    lx = x0 + HW / 2 + 20
    _ln(ctx, lambda c: (c.move_to(lx, top), c.line_to(lx, top + 34)), a, 2.0)
    _ln(ctx, lambda c: (c.move_to(lx - 20, top + 50), c.line_to(lx, top + 34), c.line_to(lx + 20, top + 50), c.close_path()), a, 2.4)
    if light > 0.01:
        cone = cairo.LinearGradient(0, top + 50, 0, HF)
        cone.add_color_stop_rgba(0, WARM[0], WARM[1], WARM[2], 0.20 * light * a); cone.add_color_stop_rgba(1, WARM[0], WARM[1], WARM[2], 0)
        ctx.save(); ctx.move_to(lx - 20, top + 50); ctx.line_to(lx + 20, top + 50); ctx.line_to(lx + 120, HF); ctx.line_to(lx - 120, HF)
        ctx.close_path(); ctx.set_source(cone); ctx.fill(); ctx.restore()
    # armchair
    ax = x0 + 40

    def chair(c):
        c.move_to(ax, HF); c.line_to(ax, HF - 92); c.curve_to(ax, HF - 108, ax + 14, HF - 110, ax + 18, HF - 96)
        c.line_to(ax + 18, HF - 52); c.line_to(ax + 76, HF - 52); c.line_to(ax + 76, HF)
        c.move_to(ax + 18, HF - 30); c.line_to(ax + 76, HF - 30)
    ctx.save(); ctx.move_to(ax, HF); ctx.line_to(ax, HF - 92); ctx.line_to(ax + 18, HF - 96); ctx.line_to(ax + 18, HF - 52)
    ctx.line_to(ax + 76, HF - 52); ctx.line_to(ax + 76, HF); ctx.close_path(); ctx.set_source_rgba(0.62, 0.22, 0.22, 0.55 * a); ctx.fill(); ctx.restore()
    _ln(ctx, chair, a, 2.6)
    # cabinet for the jar
    cx = x0 + 340
    _ln(ctx, lambda c: (c.rectangle(cx, HF - 96, 84, 96), c.move_to(cx + 42, HF - 96), c.line_to(cx + 42, HF)), a, 2.6)
    if tv > 0.01:                                          # flat screen on the wall above the cabinet
        ctx.save(); M.rrect(ctx, cx - 6, top + 60, 96, 60, 4)
        fl = 0.8 + 0.2 * math.sin(gt * 11)
        ctx.set_source_rgba(BLUE[0] * fl, BLUE[1] * fl, BLUE[2], 0.85 * tv * a); ctx.fill(); ctx.restore()
        _ln(ctx, lambda c: M.rrect(c, cx - 6, top + 60, 96, 60, 4), a * tv, 2.4)


# ---------------------------------------------------------------- house styles (owner 2026-12-10)
ROOF_SHAPES = {
    "gable": lambda x0, x1, top: [(x0 - 22, top + 8), (x0 + HW / 2, top - 118), (x1 + 22, top + 8)],
    "cottage": lambda x0, x1, top: [(x0 - 30, top + 10), (x0 + 40, top - 92), (x1 - 40, top - 92), (x1 + 30, top + 10)],
    "modern": lambda x0, x1, top: [(x0 - 26, top - 4), (x0 - 26, top - 30), (x1 + 26, top - 64), (x1 + 26, top - 4)],
    "aframe": lambda x0, x1, top: [(x0 - 40, top + 60), (x0 + HW / 2, top - 190), (x1 + 40, top + 60)],
    "townhouse": lambda x0, x1, top: [(x0 - 10, top), (x0 - 10, top - 150), (x1 + 10, top - 150), (x1 + 10, top)],
    "cabin": lambda x0, x1, top: [(x0 - 34, top + 14), (x0 + HW / 2, top - 96), (x1 + 34, top + 14)],
}


def house_style():
    import valtozat as V
    return (V.LOOK or {}).get("house") or "gable"


def house_details(ctx, style, x0, x1, top, a, gt, light):
    """what makes each style its own: chimney smoke, round window, upper floor, logs, solar panel ..."""
    if style == "gable" or not style:
        return
    if style == "cottage":
        cx = x1 - 110
        _ln(ctx, lambda c: (c.move_to(cx, top - 60), c.line_to(cx, top - 130), c.line_to(cx + 40, top - 130), c.line_to(cx + 40, top - 82)), a, 3.0)
        for i in range(4):                                              # chimney smoke curling up
            p = (gt * 0.35 + i / 4) % 1.0
            sx = cx + 20 + math.sin(p * 6 + i) * 18 * p; sy = top - 140 - p * 170
            ctx.save(); ctx.arc(sx, sy, 10 + p * 22, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, 0.10 * (1 - p) * a); ctx.fill(); ctx.restore()
        for i in range(3):                                              # flower box under the window
            M._circ(ctx, x0 + 186 + i * 32, top + 140, 7, a, 2.2, M.ACCENT)
    elif style == "modern":
        _ln(ctx, lambda c: (c.move_to(x0 + 30, top - 36), c.line_to(x0 + 150, top - 46)), a, 3.0)
        g = 0.5 + 0.5 * math.sin(gt * 0.8)                              # solar panel glint
        ctx.save(); ctx.move_to(x0 + 200, top - 40); ctx.line_to(x0 + 330, top - 56); ctx.line_to(x0 + 330, top - 70); ctx.line_to(x0 + 200, top - 54)
        ctx.close_path(); ctx.set_source_rgba(0.55, 0.78, 1.0, (0.10 + 0.15 * g) * a); ctx.fill(); ctx.restore()
    elif style == "aframe":
        ctx.save(); ctx.arc(x0 + HW / 2, top - 70, 26, 0, 2 * math.pi); ctx.set_source_rgba(1, 0.85, 0.55, 0.18 * light * a); ctx.fill(); ctx.restore()
        M._circ(ctx, x0 + HW / 2, top - 70, 26, a, 2.6)
    elif style == "townhouse":
        for i in range(3):                                              # upper floor windows, lit one by one
            wx = x0 + 60 + i * 130
            on = 0.5 + 0.5 * math.sin(gt * 0.6 + i * 2.1)
            ctx.save(); ctx.rectangle(wx, top - 120, 70, 80); ctx.set_source_rgba(1, 0.85, 0.5, 0.16 * on * a); ctx.fill(); ctx.restore()
            _ln(ctx, lambda c, wx=wx: c.rectangle(wx, top - 120, 70, 80), a, 2.4)
        _ln(ctx, lambda c: (c.move_to(x0 - 20, top - 150), c.line_to(x1 + 20, top - 150)), a, 4.0)
    elif style == "cabin":
        for i in range(1, 6):                                           # log lines
            ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.05 * a); ctx.set_line_width(2)
            ctx.move_to(x0 + 4, top + i * WALL / 6); ctx.line_to(x1 - 4, top + i * WALL / 6); ctx.stroke(); ctx.restore()
        for i in range(5):                                              # snow resting on the roof
            ctx.save(); ctx.arc(x0 + 40 + i * 92, top - 8 - (2 - abs(i - 2)) * 36, 16, math.pi, 0); ctx.set_source_rgba(1, 1, 1, 0.35 * a); ctx.fill(); ctx.restore()


def house_yard(ctx, a, gt):
    """between the two houses: a tree, a lamp post or a mailbox, so the street changes with the style."""
    style = house_style(); x = W / 2
    if style in ("gable", "cottage", "cabin"):
        sw = math.sin(gt * 1.1) * 5
        _ln(ctx, lambda c: (c.move_to(x, HF), c.line_to(x, HF - 190)), a, 3.0)
        _ln(ctx, lambda c: (c.new_sub_path(), c.arc(x + sw, HF - 250, 60, 0, 2 * math.pi)), a, 3.0)
    elif style in ("modern", "townhouse"):
        _ln(ctx, lambda c: (c.move_to(x, HF), c.line_to(x, HF - 260), c.line_to(x - 26, HF - 270)), a, 3.0)
        g = cairo.RadialGradient(x - 26, HF - 262, 3, x - 26, HF - 262, 120)
        g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.25 * a); g.add_color_stop_rgba(1, 1, 0.85, 0.5, 0)
        ctx.save(); ctx.set_source(g); ctx.arc(x - 26, HF - 262, 120, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    else:
        _ln(ctx, lambda c: (c.move_to(x, HF), c.line_to(x, HF - 90), c.rectangle(x - 22, HF - 128, 44, 38)), a, 3.0)


def frames(ctx, x0, n, newest_p, a):
    """photos / postcards on the wall: warm little pictures, the newest one pops in."""
    slots = [(x0 + 30, HF - WALL + 44), (x0 + 92, HF - WALL + 52), (x0 + 30, HF - WALL + 112), (x0 + 92, HF - WALL + 120),
             (x0 + 290, HF - WALL + 150), (x0 + 350, HF - WALL + 150)]
    pal = [(1.0, 0.72, 0.45), (0.55, 0.78, 1.0), (1.0, 0.86, 0.5), (0.6, 0.9, 0.7), (1.0, 0.6, 0.6), (0.8, 0.7, 1.0)]
    for i in range(min(int(math.ceil(n)), len(slots))):
        s = 1.0 if i < int(n) else back(newest_p)
        if s <= 0:
            continue
        x, y = slots[i]; w, h = 50 * s, 40 * s
        ctx.save(); ctx.translate(x + 25, y + 20); ctx.rotate((-0.06, 0.05, 0.04, -0.05, 0.03, -0.04)[i])
        ctx.rectangle(-w / 2, -h / 2, w, h); ctx.set_source_rgba(*pal[i], 0.85 * a); ctx.fill()
        ctx.move_to(-w / 2 + 6 * s, h / 2 - 6 * s); ctx.line_to(-w / 8, -h / 8); ctx.line_to(w / 8, h / 6); ctx.line_to(w / 2 - 6 * s, -h / 3)
        ctx.set_source_rgba(0.1, 0.1, 0.12, 0.6 * a); ctx.set_line_width(2); ctx.stroke()
        ctx.rectangle(-w / 2, -h / 2, w, h); ctx.set_source_rgba(1, 1, 1, 0.9 * a); ctx.set_line_width(2.4); ctx.stroke()
        ctx.restore()


def jar(ctx, x0, level, a, gt):
    jx, jy, jw, jh = x0 + 352, HF - 96, 60, 92        # glass jar on the cabinet
    if level > 0.005:
        top = jy - jh * clamp(level) + 6
        ctx.save(); M.rrect(ctx, jx + 4, top, jw - 8, jy - top - 2, 6); ctx.clip()
        ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1] * 0.92, M.ACCENT[2] * 0.55, 0.95 * a); ctx.paint()
        ctx.set_source_rgba(0.55, 0.38, 0.1, 0.7 * a); ctx.set_line_width(1.6)
        r = 0
        for yy in range(int(jy - 4), int(top), -9):
            for xx in range(int(jx) + 8 + (r % 2) * 7, int(jx + jw) - 6, 14):
                ctx.new_sub_path(); ctx.arc(xx, yy, 5.2, 0, 6.3)
            r += 1
        ctx.stroke(); ctx.restore()
        g = cairo.RadialGradient(jx + jw / 2, jy - jh / 2, 4, jx + jw / 2, jy - jh / 2, 90)
        g.add_color_stop_rgba(0, M.ACCENT[0], M.ACCENT[1], M.ACCENT[2], 0.25 * level * a); g.add_color_stop_rgba(1, 1, 0.8, 0.4, 0)
        ctx.save(); ctx.set_source(g); ctx.arc(jx + jw / 2, jy - jh / 2, 90, 0, 6.3); ctx.fill(); ctx.restore()
    _ln(ctx, lambda c: (c.move_to(jx + 8, jy - jh), c.line_to(jx + 4, jy - jh + 10), c.line_to(jx + 2, jy - 6),
                        c.curve_to(jx + 2, jy, jx + 6, jy, jx + 10, jy), c.line_to(jx + jw - 10, jy),
                        c.curve_to(jx + jw - 6, jy, jx + jw - 2, jy, jx + jw - 2, jy - 6), c.line_to(jx + jw - 4, jy - jh + 10),
                        c.line_to(jx + jw - 8, jy - jh)), a, 2.6)
    _ln(ctx, lambda c: (c.move_to(jx + 6, jy - jh - 8), c.line_to(jx + jw - 6, jy - jh - 8)), a, 4.0, M.ACCENT if level > 0.95 else (0.86, 0.86, 0.9))


def pile(ctx, x0, amount, a):
    if amount <= 0.01:
        return
    cx = x0 + 300; n = int(4 + amount * 40)
    ctx.save()
    for i in range(n):
        row = int((math.sqrt(8 * i + 1) - 1) / 2); k = i - row * (row + 1) // 2
        width = max(1, 9 - row)
        if k >= width:
            continue
        xx = cx - width * 7 + k * 14 + (row % 2) * 7; yy = HF - 6 - row * 8
        ctx.save(); ctx.translate(xx, yy); ctx.scale(1, 0.45); ctx.arc(0, 0, 9, 0, 6.3); ctx.restore()
        ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1] * 0.92, M.ACCENT[2] * 0.5, 0.95 * a); ctx.fill_preserve()
        ctx.set_source_rgba(0.45, 0.3, 0.08, 0.8 * a); ctx.set_line_width(1.4); ctx.stroke()
    ctx.restore()


def tree(ctx, x0, grow, a, gt):
    """money tree in a pot: grows from a sprout; its leaves are gold coins."""
    if grow <= 0.01:
        return
    px = x0 + 292
    _ln(ctx, lambda c: (c.move_to(px - 20, HF), c.line_to(px - 26, HF - 34), c.line_to(px + 26, HF - 34), c.line_to(px + 20, HF), c.close_path()), a, 2.6)
    h = 30 + 190 * grow
    sway = math.sin(gt * 1.3) * 3 * grow
    _ln(ctx, lambda c: (c.move_to(px, HF - 34), c.curve_to(px - 4, HF - 34 - h * 0.4, px + 6 + sway, HF - 34 - h * 0.7, px + sway, HF - 34 - h)), a, 3.4)
    leaves = int(4 + grow * 38)
    for i in range(leaves):
        ang = i * 2.4; rr = (8 + (i * 37 % 100) / 100 * 62) * (0.4 + 0.6 * grow)
        lx = px + sway + math.cos(ang) * rr; ly = HF - 34 - h + 18 + math.sin(ang) * rr * 0.75
        wob = 1 + 0.08 * math.sin(gt * 3 + i)
        ctx.save(); ctx.translate(lx, ly); ctx.scale(wob, 0.8 * wob); ctx.arc(0, 0, 9.5, 0, 6.3); ctx.restore()
        ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1] * 0.92, M.ACCENT[2] * 0.5, 0.95 * a); ctx.fill()
    g = cairo.RadialGradient(px, HF - 34 - h + 18, 4, px, HF - 34 - h + 18, 110)
    g.add_color_stop_rgba(0, 1, 0.85, 0.4, 0.22 * grow * a); g.add_color_stop_rgba(1, 1, 0.8, 0.4, 0)
    ctx.save(); ctx.set_source(g); ctx.arc(px, HF - 34 - h + 18, 110, 0, 6.3); ctx.fill(); ctx.restore()


def boxes(ctx, x0, n, newest_p, a):
    """boxes of new things stacked by the door (each one a phone/gadget box: line art with a tiny screen)."""
    pos = [(x0 + 140, 0), (x0 + 196, 0), (x0 + 168, 1), (x0 + 252, 0), (x0 + 224, 1), (x0 + 196, 2)]
    for i in range(min(int(math.ceil(n)), len(pos))):
        s = 1.0 if i < int(n) else back(newest_p)
        if s <= 0:
            continue
        x, lvl = pos[i]; w, h = 54 * s, 34 * s; y = HF - lvl * 34 - h
        ctx.save(); ctx.rectangle(x - w / 2, y, w, h); ctx.set_source_rgba(0.55, 0.42, 0.28, 0.9 * a); ctx.fill(); ctx.restore()
        _ln(ctx, lambda c: (c.rectangle(x - w / 2, y, w, h), c.move_to(x - 8 * s, y + 8 * s), c.line_to(x + 8 * s, y + 8 * s),
                            c.line_to(x + 8 * s, y + h - 8 * s), c.line_to(x - 8 * s, y + h - 8 * s), c.close_path()), a, 2.0)


def debt_balloon(ctx, x0, size, a, gt):
    if size <= 0.02:
        return
    r = 18 + 14 * size
    bx = x0 + 86 + math.sin(gt * 1.1) * 6; by = HF - WALL + 92 + math.sin(gt * 1.7) * 5 - size * 8
    ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.5 * a); ctx.set_line_width(1.4)
    ctx.move_to(bx, by + r); ctx.curve_to(bx + 10, by + r + 40, bx - 10, by + r + 60, bx + 4, by + r + 90); ctx.stroke(); ctx.restore()
    g = cairo.RadialGradient(bx - r * 0.3, by - r * 0.3, 2, bx, by, r)
    g.add_color_stop_rgba(0, 1, 0.55, 0.5, a); g.add_color_stop_rgba(1, RED[0] * 0.8, RED[1] * 0.7, RED[2] * 0.7, a)
    ctx.save(); ctx.arc(bx, by, r, 0, 6.3); ctx.set_source(g); ctx.fill(); ctx.restore()
    halo = cairo.RadialGradient(bx, by, r, bx, by, r * 2.2)
    halo.add_color_stop_rgba(0, RED[0], RED[1], RED[2], 0.25 * a); halo.add_color_stop_rgba(1, RED[0], RED[1], RED[2], 0)
    ctx.save(); ctx.set_source(halo); ctx.arc(bx, by, r * 2.2, 0, 6.3); ctx.fill(); ctx.restore()
    M.label(ctx, "DEBT", bx + 1, by + 6, max(12, r * 0.42), a, (1, 1, 1), track=0.1)


def person(ctx, x, a, who, act, gt, k=0.64, face=None):
    ctx.save(); ctx.translate(x, HF); ctx.scale(k, k); ctx.translate(-x, -M.FLOOR)
    if act in ("dance", "talk"):
        face = face if face is not None else M.AUTO_FACE.get(act)
        act = {"dance": "cheer", "talk": "point"}[act]
    M.pawn(ctx, x, 1.0, a, who, act, gt, face_kind=face)
    ctx.restore()


def coin_flight(ctx, x0, kind, p, a, gt):
    """payday: coins drop into the house from the sky into the jar | spend: coins fly out the door."""
    if p <= 0 or p >= 1.3:
        return
    for i in range(7):
        q = clamp((p - i * 0.07) / 0.6)
        if q <= 0 or q >= 1:
            continue
        if kind == "payday":
            x = x0 + HW / 2 + (i - 3) * 14; y = HF - WALL - 220 + q * 260
            x = _mix(x, x0 + 382, ease(q)); y = _mix(HF - WALL - 240, HF - 140, ease(q))
        else:
            x = _mix(x0 + 380, x0 - 60, ease(q)) + i * 6; y = HF - 120 - math.sin(q * math.pi) * 120
        ctx.save(); ctx.translate(x, y); ctx.scale(math.cos(gt * 9 + i) * 0.8 + 0.2 if kind == "spend" else 1, 1)
        ctx.arc(0, 0, 10, 0, 6.3); ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1] * 0.92, M.ACCENT[2] * 0.5, a * (1 - q * 0.2)); ctx.fill()
        ctx.restore()


def storm(ctx, x0, p, a, gt):
    if p <= 0:
        return
    k = ease(clamp(p / 0.3)) * (1 - ease(clamp((p - 0.85) / 0.15)))
    cx = x0 + HW / 2 - 40; cy = HF - WALL + 70
    ctx.save()
    for dx, dy, r in ((-70, 10, 44), (-20, -14, 56), (40, 0, 48), (88, 16, 36)):
        ctx.new_sub_path(); ctx.arc(cx + dx, cy + dy, r, 0, 6.3)
    ctx.set_source_rgba(0.24, 0.24, 0.28, 0.95 * k * a); ctx.fill(); ctx.restore()
    if math.sin(gt * 13) > 0.85:
        ctx.save(); ctx.move_to(cx + 10, cy + 40); ctx.line_to(cx - 8, cy + 90); ctx.line_to(cx + 12, cy + 90); ctx.line_to(cx - 6, cy + 150)
        ctx.set_source_rgba(1, 0.95, 0.7, k * a); ctx.set_line_width(4); ctx.stroke(); ctx.restore()
    ctx.save(); ctx.set_source_rgba(0.7, 0.8, 1.0, 0.5 * k * a); ctx.set_line_width(2)
    for i in range(18):
        x = cx - 110 + (i * 53) % 220; y = cy + 40 + ((gt * 420 + i * 37) % 150)
        ctx.move_to(x, y); ctx.line_to(x - 4, y + 16)
    ctx.stroke(); ctx.restore()


def hearts(ctx, x0, p, a, gt):
    if p <= 0 or p >= 1.4:
        return
    for i in range(5):
        q = clamp((p - i * 0.12) / 0.8)
        if q <= 0 or q >= 1:
            continue
        x = x0 + 210 + (i - 2) * 26 + math.sin(gt * 3 + i) * 8; y = HF - 170 - q * 150
        s = 9 * (0.6 + 0.4 * back(min(1, q * 3)))
        ctx.save(); ctx.translate(x, y)
        ctx.move_to(0, s * 0.9); ctx.curve_to(-s * 2, -s * 0.4, -s * 0.6, -s * 1.6, 0, -s * 0.5)
        ctx.curve_to(s * 0.6, -s * 1.6, s * 2, -s * 0.4, 0, s * 0.9)
        ctx.set_source_rgba(1, 0.45, 0.45, a * (1 - q)); ctx.fill(); ctx.restore()


# ---------------------------------------------------------------- 2026-12-09: the heap, the cash, the empty chair
_SLOTS = {}


def heap_slots(x0):
    """deterministic mound: every new object lands in the lowest spot near the middle, so the pile grows like a hill
    and then fills the room up to the ceiling (and a bit into the roof when it overflows)."""
    if x0 in _SLOTS:
        return _SLOTS[x0]
    cols, cw, rh = 11, 38.0, 36.0
    hgt = [0] * cols; out = []
    mid = (cols - 1) * 0.42
    for i in range(int(HEAP_FULL * 1.35)):
        best = min(range(cols), key=lambda c: hgt[c] + abs(c - mid) * 0.55 + ((c * 7 + i * 3) % 5) * 0.04)
        r = hgt[best]; hgt[best] += 1
        jx = ((i * 37) % 11 - 5) * 1.4
        x = x0 + 22 + cw * best + cw / 2 + (r % 2) * cw * 0.25 + jx
        y = HF - 4 - r * rh
        rot = (((i * 53) % 17) - 8) * 0.03
        out.append((x, y, rot))
    _SLOTS[x0] = out
    return out


def heap_obj(ctx, kind, x, y, rot, s, a):
    """one object standing on (x, y): our own flat line drawings."""
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s)
    if kind == "bag":          # paper delivery bag with handle
        ctx.rectangle(-17, -34, 34, 34); ctx.set_source_rgba(0.72, 0.53, 0.32, a); ctx.fill_preserve()
        ctx.set_source_rgba(0.25, 0.17, 0.08, a); ctx.set_line_width(2); ctx.stroke()
        ctx.move_to(-17, -28); ctx.line_to(17, -28); ctx.set_source_rgba(0.5, 0.36, 0.2, a); ctx.set_line_width(2); ctx.stroke()
        ctx.arc(0, -34, 8, math.pi, 0); ctx.set_source_rgba(0.95, 0.9, 0.85, 0.9 * a); ctx.set_line_width(2.2); ctx.stroke()
    elif kind == "cup":        # take-away coffee cup: lid, sleeve
        ctx.move_to(-13, -36); ctx.line_to(13, -36); ctx.line_to(10, 0); ctx.line_to(-10, 0); ctx.close_path()
        ctx.set_source_rgba(0.94, 0.93, 0.9, a); ctx.fill()
        ctx.move_to(-12, -26); ctx.line_to(12, -26); ctx.line_to(11, -12); ctx.line_to(-11, -12); ctx.close_path()
        ctx.set_source_rgba(0.6, 0.4, 0.22, a); ctx.fill()
        M.rrect(ctx, -15, -42, 30, 7, 3); ctx.set_source_rgba(0.2, 0.2, 0.22, a); ctx.fill()
    elif kind == "box":        # parcel with tape
        ctx.rectangle(-18, -30, 36, 30); ctx.set_source_rgba(0.66, 0.5, 0.33, a); ctx.fill_preserve()
        ctx.set_source_rgba(0.25, 0.17, 0.08, a); ctx.set_line_width(2); ctx.stroke()
        ctx.rectangle(-4, -30, 8, 30); ctx.set_source_rgba(0.9, 0.82, 0.6, a); ctx.fill()
    elif kind == "can":        # energy-drink can
        M.rrect(ctx, -10, -34, 20, 34, 4); ctx.set_source_rgba(0.35, 0.62, 0.95, a); ctx.fill()
        ctx.rectangle(-10, -24, 20, 8); ctx.set_source_rgba(0.95, 0.95, 0.98, a); ctx.fill()
        ctx.rectangle(-8, -36, 16, 3); ctx.set_source_rgba(0.8, 0.8, 0.84, a); ctx.fill()
    else:                      # bottle
        ctx.move_to(-9, 0); ctx.line_to(-9, -24); ctx.line_to(-4, -32); ctx.line_to(-4, -42); ctx.line_to(4, -42)
        ctx.line_to(4, -32); ctx.line_to(9, -24); ctx.line_to(9, 0); ctx.close_path()
        ctx.set_source_rgba(0.45, 0.75, 0.55, 0.9 * a); ctx.fill()
    ctx.restore()


def heap(ctx, x0, amount, kind, a, gt):
    """the mound; the newest objects are still falling from the ceiling and bounce when they land."""
    if amount <= 0.004:
        return
    n = amount * HEAP_FULL
    slots = heap_slots(x0)
    top = HF - WALL - 40
    for i in range(min(int(math.ceil(n)), len(slots))):
        x, y, rot = slots[i]
        p = clamp((n - i) / 5.0)                # the last five are in the air
        if p <= 0:
            continue
        q = back(p) if p < 1 else 1.0
        yy = _mix(top, y, min(1.0, ease_out(p) * 1.0)) + (1 - q) * -10
        heap_obj(ctx, kind, x, yy, rot * (0.4 + 0.6 * p) + (1 - p) * 0.8, 1.0, a)


def cash(ctx, x0, amount, a, gt):
    """bundles of banknotes stacking on and around the cabinet, a soft gold glow grows with them."""
    if amount <= 0.01:
        return
    cx = x0 + 382; n = amount * 60
    pos = []
    for row in range(12):
        for k in range(3 if row < 6 else 2):
            pos.append((cx - 26 + k * 26 + (row % 2) * 8, HF - 96 - row * 13))
    for row in range(7):                   # then on the floor next to it, stacks growing towards the middle
        for k in range(4):
            pos.append((cx - 80 - k * 36, HF - row * 13))
    g = cairo.RadialGradient(cx, HF - 120, 6, cx, HF - 120, 170)
    g.add_color_stop_rgba(0, 1, 0.9, 0.5, 0.28 * amount * a); g.add_color_stop_rgba(1, 1, 0.8, 0.4, 0)
    ctx.save(); ctx.set_source(g); ctx.arc(cx, HF - 120, 170, 0, 6.3); ctx.fill(); ctx.restore()
    for i in range(min(int(math.ceil(n)), len(pos))):
        p = clamp(n - i)
        x, y = pos[i]; y -= (1 - ease_out(p)) * 60
        ctx.save(); ctx.translate(x, y)
        ctx.rectangle(-16, -11, 32, 11); ctx.set_source_rgba(0.42, 0.78, 0.48, a * p); ctx.fill_preserve()
        ctx.set_source_rgba(0.12, 0.3, 0.15, a * p); ctx.set_line_width(1.4); ctx.stroke()
        ctx.rectangle(-4, -11, 8, 11); ctx.set_source_rgba(M.ACCENT[0], M.ACCENT[1], M.ACCENT[2] * 0.6, a * p); ctx.fill()
        ctx.restore()
    if amount > 0.3:                       # sparkles
        for i in range(5):
            ph = (gt * 0.8 + i * 0.37) % 1.0
            sx = cx - 60 + (i * 41) % 110; sy = HF - 110 - (i * 29) % 90
            r = 6 * math.sin(ph * math.pi)
            ctx.save(); ctx.set_source_rgba(1, 0.95, 0.7, 0.9 * a * math.sin(ph * math.pi)); ctx.set_line_width(2)
            ctx.move_to(sx - r, sy); ctx.line_to(sx + r, sy); ctx.move_to(sx, sy - r); ctx.line_to(sx, sy + r); ctx.stroke(); ctx.restore()


def cash_rain(ctx, x0, p, a, gt):
    if p <= 0 or p >= 1.6:
        return
    for i in range(16):
        q = clamp((p - i * 0.05) / 0.9)
        if q <= 0 or q >= 1:
            continue
        x = x0 + 40 + (i * 61) % (HW - 80) + math.sin(gt * 4 + i) * 16
        y = HF - WALL - 30 + q * (WALL - 10)
        ctx.save(); ctx.translate(x, y); ctx.rotate(math.sin(gt * 5 + i * 1.7) * 0.6); ctx.scale(1, 0.55 + 0.45 * abs(math.cos(gt * 6 + i)))
        ctx.rectangle(-14, -7, 28, 14); ctx.set_source_rgba(0.42, 0.78, 0.48, a * (1 - q * 0.3)); ctx.fill()
        ctx.restore()


def elder(ctx, x0, presence, a, gt, face="happy"):
    """a loved one standing by the armchair. When they go, they dissolve upwards into soft motes of light and the
    armchair is left in a cold little spotlight."""
    ax = x0 + 78
    if presence < 0.999:                   # cold spotlight on the empty chair
        k = 1 - presence
        g = cairo.LinearGradient(0, HF - WALL, 0, HF)
        g.add_color_stop_rgba(0, 0.75, 0.82, 1.0, 0.0); g.add_color_stop_rgba(1, 0.75, 0.82, 1.0, 0.20 * k * a)
        ctx.save(); ctx.move_to(ax - 10, HF - WALL); ctx.line_to(ax + 10, HF - WALL); ctx.line_to(ax + 70, HF); ctx.line_to(ax - 70, HF)
        ctx.close_path(); ctx.set_source(g); ctx.fill(); ctx.restore()
    if presence <= 0.01:
        return
    if presence < 0.99:                    # motes of light rising from the fading figure
        for i in range(14):
            ph = ((1 - presence) * 1.4 + i * 0.071) % 1.0
            mx = ax + 20 + ((i * 23) % 40) - 20 + math.sin(gt * 2 + i) * 6
            my = HF - 40 - ph * 260
            ctx.save(); ctx.arc(mx, my, 2.6, 0, 6.3)
            ctx.set_source_rgba(1, 0.9, 0.7, 0.8 * a * math.sin(ph * math.pi) * min(1, (1 - presence) * 3)); ctx.fill(); ctx.restore()
    ctx.push_group()
    person(ctx, ax + 22, 1.0, "pawn", "idle", gt * 0.5, k=0.6, face=face)
    # a shawl / bun silhouette so she/he reads as old, not as the main pawn
    ctx.save(); ctx.arc(ax + 22, HF - 150, 9, 0, 6.3); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.fill(); ctx.restore()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(presence * a)


def plate(ctx, x0, a, k, gt):
    """a small table set for one: plate, cup and a candle that keeps burning (the place kept for someone)."""
    if a <= 0.01:
        return
    tx = x0 + 250
    _ln(ctx, lambda c: (c.move_to(tx - 70, HF - 62), c.line_to(tx + 70, HF - 62), c.move_to(tx - 56, HF - 62), c.line_to(tx - 56, HF),
                        c.move_to(tx + 56, HF - 62), c.line_to(tx + 56, HF)), a * k, 3.0)
    ctx.save(); ctx.translate(tx - 14, HF - 66); ctx.scale(1, 0.32); ctx.arc(0, 0, 26, 0, 6.3); ctx.restore()
    ctx.set_source_rgba(0.95, 0.95, 0.97, 0.95 * a * k); ctx.fill()
    ctx.save(); ctx.translate(tx - 14, HF - 66); ctx.scale(1, 0.32); ctx.arc(0, 0, 15, 0, 6.3); ctx.restore()
    ctx.set_source_rgba(0.75, 0.75, 0.8, 0.9 * a * k); ctx.set_line_width(1.6); ctx.stroke()
    ctx.rectangle(tx + 26, HF - 92, 8, 26); ctx.set_source_rgba(0.95, 0.92, 0.85, a * k); ctx.fill()
    fl = 1 + 0.15 * math.sin(gt * 11) + 0.08 * math.sin(gt * 23)
    g = cairo.RadialGradient(tx + 30, HF - 100, 1, tx + 30, HF - 100, 46 * fl)
    g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.55 * a * k); g.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
    ctx.save(); ctx.set_source(g); ctx.arc(tx + 30, HF - 100, 46 * fl, 0, 6.3); ctx.fill(); ctx.restore()
    ctx.save(); ctx.translate(tx + 30, HF - 100); ctx.scale(1, 1.8 * fl); ctx.arc(0, 0, 4, 0, 6.3); ctx.restore()
    ctx.set_source_rgba(1, 0.9, 0.55, a * k); ctx.fill()


def gray_room(ctx, x0, k, rain, a, gt):
    if k > 0.01:
        ctx.save(); ctx.rectangle(x0, HF - WALL, HW, WALL); ctx.set_source_rgba(0.03, 0.05, 0.10, 0.55 * k * a); ctx.fill(); ctx.restore()
    if rain > 0.01:
        wx, wy = x0 + 170, HF - WALL + 50
        ctx.save(); ctx.rectangle(wx, wy, 96, 78); ctx.clip(); ctx.set_source_rgba(0.7, 0.8, 1.0, 0.55 * rain * a); ctx.set_line_width(1.6)
        for i in range(14):
            x = wx + (i * 29) % 100; y = wy + ((gt * 260 + i * 41) % 100) - 10
            ctx.move_to(x, y); ctx.line_to(x - 3, y + 12)
        ctx.stroke(); ctx.restore()


# ---------------------------------------------------------------- one frame
def side_state(scene, side, t, dur):
    pv, cu, sd = scene["_prev_" + side], scene["_cur_" + side], scene.get(side) or {}
    clock = bool(scene.get("clock"))
    at = sd.get("at", 0.1 if clock else 0.25)
    ramp = sd.get("ramp", dur * 0.82 - at if clock else min(2.4, dur * 0.7))
    p = ease((t - at) / ramp)
    s = {}
    for k in ("jar", "pile", "tree", "debt", "light", "cash", "gray"):
        s[k] = _mix(_num(pv[k]), _num(cu[k]), p)
    q = clamp((t - at) / ramp)                     # the heap grows faster and faster: it gets out of hand
    s["heap"] = _mix(_num(pv["heap"]), _num(cu["heap"]), q ** 1.7 if clock else ease(q))
    s["heap_kind"] = cu["heap_kind"]
    s["elder"] = (1.0 if cu["elder"] else 0.0) if scene.get("hook") else \
        _mix(1.0 if pv["elder"] else 0.0, 1.0 if cu["elder"] else 0.0, ease((t - sd.get("elder_at", at)) / 1.8))
    s["plate"] = _mix(1.0 if pv["plate"] else 0.0, 1.0 if cu["plate"] else 0.0, ease((t - at) / 0.6))
    s["rain"] = _mix(1.0 if pv["rain"] else 0.0, 1.0 if cu["rain"] else 0.0, p)
    for k in ("boxes", "frames"):
        a0, a1 = _num(pv[k]), _num(cu[k])
        s[k] = a1 if a1 < a0 else _mix(a0, a1, clamp((t - at) / ramp))
    s["tv"] = _mix(1.0 if pv["tv"] else 0.0, 1.0 if cu["tv"] else 0.0, p)
    s["roof"] = _mix(1.0 if pv["roof"] == "gold" else 0.0, 1.0 if cu["roof"] == "gold" else 0.0, p)
    s["kid"] = _mix(1.0 if pv["kid"] else 0.0, 1.0 if cu["kid"] else 0.0, ease((t - at) / 0.6))
    s["num"] = cu["num"]; s["num_from"] = (pv["num"] or {}).get("to", 0) if pv["num"] else 0
    s["num_p"] = (1.0 if scene.get("hook") and not clock else
                  clamp((t - at) / ramp) ** 1.4 if clock else ease_out((t - at) / max(0.6, ramp)))   # hook number is on frame 0
    return s


def draw_house(ctx, scene, side, t, dur, gt, lead):
    x0 = CENTERS[side] - HW / 2
    sd = scene.get(side) or {}
    s = side_state(scene, side, t, dur)
    house_shell(ctx, x0, 1.0, s["roof"], s["light"], s["tv"], gt)
    frames(ctx, x0, s["frames"], (s["frames"] % 1) or (1.0 if s["frames"] >= 1 else 0), 1.0)
    debt_balloon(ctx, x0, s["debt"], 1.0, gt)
    boxes(ctx, x0, s["boxes"], (s["boxes"] % 1) or 1.0, 1.0)
    tree(ctx, x0, s["tree"], 1.0, gt)
    pile(ctx, x0, s["pile"], 1.0)
    jar(ctx, x0, s["jar"], 1.0, gt)
    cash(ctx, x0, s["cash"], 1.0, gt)
    plate(ctx, x0, s["plate"], 1.0, gt)
    elder(ctx, x0, s["elder"], 1.0, gt, sd.get("elder_face", "happy"))
    # people: they act out what Grandpa says
    act = sd.get("act", "idle")
    xr = sd.get("x", 0.5)
    if "walk_to" in sd:
        q = (t - sd.get("walk_at", 0.3)) / sd.get("walk_dur", 1.4)
        if 0 < q < 1 and act in ("idle", "phone"):
            act = "walk"
        xr = _mix(xr, sd["walk_to"], ease(q))
    if s["kid"] > 0.01:
        kx = x0 + HW * sd.get("kid_x", 0.7)
        person(ctx, kx, s["kid"], "child", sd.get("kid_act", "idle"), gt + 1.3, face=sd.get("kid_face"))
    if s["heap"] > 0.85 and act in ("idle", "phone"):
        act = "slump"                                  # buried under it
    if act != "away":                                  # "away": nobody home but the loved one
        person(ctx, x0 + HW * xr, 1.0, "pawn", act, gt, face=sd.get("face"))
    heap(ctx, x0, s["heap"], s["heap_kind"], 1.0, gt)
    gray_room(ctx, x0, s["gray"], s["rain"], 1.0, gt)
    fxk = sd.get("fx"); fa = sd.get("fx_at", 0.2)
    if fxk == "payday" or fxk == "spend":
        coin_flight(ctx, x0, fxk, (t - fa) / 1.2, 1.0, gt)
    elif fxk == "storm":
        storm(ctx, x0, (t - fa) / max(1.0, dur - fa), 1.0, gt)
    elif fxk == "hearts":
        hearts(ctx, x0, (t - fa) / 1.6, 1.0, gt)
    elif fxk == "cashrain":
        cash_rain(ctx, x0, (t - fa) / 1.6, 1.0, gt)


def draw_tags(ctx, scene, side, t, dur, lead):
    """running number above the roof: drawn outside the camera so it never collides with the year counter."""
    s = side_state(scene, side, t, dur)
    hero = lead == side
    if s["num"]:
        n = s["num"]; v = _mix(_num(s["num_from"]), _num(n.get("to", 0)), s["num_p"])
        txt = M.fmt_num(v, n.get("prefix", ""), n.get("suffix", ""))
        M.display(ctx, ("*" + txt + "*") if hero else txt, CENTERS[side], HF - WALL - 150, 58, 1.0, maxw=420)
        if n.get("label"):
            M.label(ctx, n["label"], CENTERS[side], HF - WALL - 214, 20, 0.9, M.ACCENT if hero else M.SOFT, track=0.18)


def nameplate(ctx, scene, side, t, dur, lead):
    """the caps label sits in the roof gable (owner 2026-12-10: under the house it hid behind Grandpa's bubble).
    Drawn inside the camera so it stays on its house when the view leans in."""
    lab = scene["_labels"][0 if side == "left" else 1]
    if not lab:
        return
    gold = side_state(scene, side, t, dur)["roof"] > 0.5          # dark ink on the golden roof
    col = M.ACCENT_INK if gold else (M.ACCENT if lead == side else M.SOFT)
    y = HF - WALL - 16
    ctx.save(); ctx.select_font_face(M.LABEL, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(24)
    tw = min(HW * 0.62, sum(ctx.text_extents(ch).x_advance for ch in lab.upper()) + 24 * 0.18 * (len(lab) - 1))
    ctx.restore()
    cx = CENTERS[side]
    cx += M.nudge(ctx, cx - tw / 2, y - 18, cx + tw / 2, y)   # camera lean: plate and text slide together
    if not gold:                                       # dark plate: a heap that fills the house reaches the gable
        ctx.save(); M.rrect(ctx, cx - tw / 2 - 14, y - 30, tw + 28, 40, 20)
        ctx.set_source_rgba(*M.CARD, 0.92); ctx.fill(); ctx.restore()
    M.label(ctx, lab, cx, y, 24, 1.0, col, track=0.18, maxw=HW * 0.62)


def draw(ctx, scene, t, dur, style, gt):
    if "_cur_left" not in scene:                       # rendered without carry(): treat as a single scene
        scene = carry([scene])[0]
    M.paint_bg(ctx, gt)
    # one spotlight over the two houses
    g = cairo.RadialGradient(W / 2, HF - 420, 40, W / 2, HF - 200, 760)
    g.add_color_stop_rgba(0, 1, 0.95, 0.85, 0.09); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(g); ctx.paint()
    lead = scene.get("lead", "")
    # camera: lean into one house, carried smoothly from the previous scene
    def cam(f):
        return {"left": (CENTERS["left"] + 150, 1.06), "right": (CENTERS["right"] - 150, 1.06)}.get(f, (W / 2, 1.0))
    (x_a, z_a), (x_b, z_b) = cam(scene.get("_prev_focus", "")), cam(scene.get("_focus", ""))
    q = ease(t / 0.9); cx = _mix(x_a, x_b, q); z = _mix(z_a, z_b, q) * (1 + 0.012 * math.sin(gt * 0.35))
    ctx.push_group()
    ctx.save(); ctx.translate(W / 2, HF - 200); ctx.scale(z, z); ctx.translate(-cx, -(HF - 200))
    house_yard(ctx, 1.0, gt)
    for side in ("left", "right"):
        draw_house(ctx, scene, side, t, dur, gt, lead)
    for side in ("left", "right"):
        nameplate(ctx, scene, side, t, dur, lead)
    ctx.restore()
    for side in ("left", "right"):
        draw_tags(ctx, scene, side, t, dur, lead)
    houses = ctx.pop_group()
    ctx.set_source(houses)
    dk = ease((t - scene["dim_at"]) / 0.7) if "dim_at" in scene else 0.0
    ctx.paint_with_alpha(1 - 0.72 * dk)
    # glossy floor reflection of the houses
    ctx.save(); ctx.rectangle(0, HF + 4, W, 260); ctx.clip()
    ctx.translate(0, 2 * HF + 8); ctx.scale(1, -1); ctx.set_source(houses)
    m = cairo.LinearGradient(0, HF, 0, HF - 260)
    m.add_color_stop_rgba(0, 0, 0, 0, 0.16); m.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.mask(m); ctx.restore()
    ctx.save(); ctx.set_dash([16, 12]); ctx.set_line_width(2.2); ctx.set_source_rgba(1, 1, 1, 0.25)
    ctx.move_to(0, HF + 4); ctx.line_to(W, HF + 4); ctx.stroke(); ctx.restore()
    # year counter
    if scene.get("clock") and not (scene.get("slogan") and t > scene.get("slogan_at", 1.4)):
        cl = scene["clock"]; span = dur * 0.82
        i = min(len(cl) - 1, int(clamp(t / span) * len(cl)))
        pop = back(clamp((t - i * span / len(cl)) / 0.18)) if i else 1.0
        M.display(ctx, cl[i], W / 2, 560, int(84 * (0.9 + 0.1 * pop)), 1 - 0.6 * dk)
    elif scene.get("_year") is not None and not (scene.get("slogan") and t > scene.get("slogan_at", 1.4)):
        y0, y1 = _num(scene.get("_prev_year")), _num(scene["_year"])
        v = round(_mix(y0, y1, ease_out((t - 0.15) / max(0.5, min(1.6, dur * 0.5)))))
        M.label(ctx, scene.get("year_label", "YEAR"), W / 2, 470, 24, 0.9, M.SOFT)
        M.display(ctx, "%02d" % v if v < 100 else str(v), W / 2, 560, 96, 1.0)
    # headline (hook) / punch (end)
    lines = scene.get("title") or []
    if lines:
        ta = 1.0 if scene.get("hook") else ease((t - scene.get("title_at", 0.1)) / 0.4)
        for i, ln in enumerate(lines):
            M.display(ctx, ln, W / 2, M.title_y({}, 262) + i * 92 + (1 - ta) * 14, 80, ta, maxw=980)
    if scene.get("punch"):
        pa_ = scene.get("punch_at", 0.3)
        for i, ln in enumerate(scene["punch"]):
            a = ease((t - pa_ - i * 0.7) / 0.45)
            if a > 0:
                M.display(ctx, ln, W / 2, M.title_y({}, 262) + i * 78, 58, a, maxw=980)
    # Grandpa in his rocking chair with the grandchild, under the houses
    ctx.save(); ctx.translate(0, GF - M.FLOOR)
    talking = bool(scene.get("say")) and t > scene.get("say_at", 0.4)
    L.rocking_grandpa(ctx, 190, 0.78, 1.0, gt, talking)
    ch = scene.get("child", "sit")
    L.sitting_child(ctx, 470, 0.74, 1.0, gt, phone=ch == "phone", down=ease((t - 0.6) / 0.8) if ch == "down" else 0.0)
    ctx.restore()
    if scene.get("say"):
        M.say_bubble(ctx, scene["say"], 290, GF - 196, ease((t - scene.get("say_at", 0.4)) / 0.35))
    if scene.get("slogan"):
        sa = ease((t - scene.get("slogan_at", 1.4)) / 0.5)
        for i, ln in enumerate(scene["slogan"]):
            if sa > 0:
                M.display(ctx, ln, W / 2, slogan_top(scene) + i * 70, 58, sa, maxw=960)
    if scene.get("note"):
        M.note(ctx, scene["note"], 0.8, left=290)   # the GRANDPA label sits on the same row (x ~95-255)


def slogan_top(scene):
    """the end lines sit at the top (under the punch lines): the bottom band belongs to the platform buttons."""
    n = len(scene.get("punch") or scene.get("title") or [])
    return M.title_y({}) + n * 80 + (30 if n else 0)


# ---------------------------------------------------------------- sound: every visible change has its sound
def sfx_events(scene, dur, first=False):
    if "_cur_left" not in scene:
        scene = carry([scene])[0]
    ev = [(0.02, "boom", 0.5)] if scene.get("hook") else []
    y0, y1 = scene.get("_prev_year"), scene.get("_year")
    if y0 is not None and y1 is not None and y1 != y0:
        n = int(abs(_num(y1) - _num(y0)))
        for i in range(min(n, 12)):
            ev.append((0.2 + i * 0.12, "tick", 0.2))
    if scene.get("clock"):
        cl = scene["clock"]
        for i in range(1, len(cl)):
            ev.append((i * dur * 0.82 / len(cl), "tick", 0.24))
    if "dim_at" in scene:
        ev.append((scene["dim_at"], "whoosh", 0.18))
    for side in ("left", "right"):
        pv, cu, sd = scene["_prev_" + side], scene["_cur_" + side], scene.get(side) or {}
        at = sd.get("at", 0.25)
        dh = _num(cu["heap"]) - _num(pv["heap"])
        if dh > 0.01:                                  # thud ... thud .. thud.thud: faster as the heap grows
            n = min(14, int(4 + dh * 12)); span = (dur * 0.82 if scene.get("clock") else 2.4)
            for i in range(n):
                ev.append((at + span * (i / n) ** 0.6, "pop", 0.16 + 0.1 * i / n))
        if _num(cu["cash"]) > _num(pv["cash"]) + 0.01:
            for i in range(6):
                ev.append((at + 0.3 + i * 0.3, "coin", 0.18))
        if pv["elder"] and not cu["elder"]:
            ev.append((sd.get("elder_at", at) + 0.2, "chime", 0.22))
        if sd.get("fx") == "cashrain":
            ev.append((sd.get("fx_at", 0.2) + 0.1, "cash", 0.34))
        if _num(cu["jar"]) > _num(pv["jar"]) + 0.01 or _num(cu["pile"]) > _num(pv["pile"]) + 0.01:
            for i in range(5):
                ev.append((at + 0.2 + i * 0.25, "coin", 0.16))
        if _num(cu["tree"]) > _num(pv["tree"]) + 0.01:
            ev.append((at + 0.4, "sparkle", 0.26))
        if _num(cu["debt"]) > _num(pv["debt"]) + 0.01:
            ev.append((at + 0.5, "buzz", 0.26))
        for i in range(int(_num(cu["frames"]) - _num(pv["frames"]))):
            ev.append((at + 0.3 + i * 0.35, "pop", 0.24))
        for i in range(int(_num(cu["boxes"]) - _num(pv["boxes"]))):
            ev.append((at + 0.3 + i * 0.35, "door" if i == 0 else "pop", 0.22))
        if cu["roof"] == "gold" and pv["roof"] != "gold":
            ev.append((at + 0.6, "chime", 0.34))
        if cu["kid"] and not pv["kid"]:
            ev.append((at + 0.2, "door", 0.2))
        if cu["num"] and (not pv["num"] or cu["num"].get("to") != pv["num"].get("to")):
            ev.append((at + min(2.2, dur * 0.7), "cash" if cu["num"].get("prefix") == "$" else "ding", 0.3))
        fxk = sd.get("fx"); fa = sd.get("fx_at", 0.2)
        if fxk == "payday":
            for i in range(4):
                ev.append((fa + 0.5 + i * 0.12, "coin", 0.2))
        elif fxk == "spend":
            ev.append((fa + 0.1, "whoosh", 0.22))
        elif fxk == "storm":
            ev.append((fa + 0.1, "boom", 0.3))
        elif fxk == "hearts":
            ev.append((fa + 0.1, "heart", 0.3))
        act = sd.get("act")
        if act == "phone":
            ev.append((at + 0.2, "phone", 0.2))
        elif act in ("cheer", "jump", "dance"):
            ev.append((at + 0.3, "sparkle", 0.2))
        elif act == "work":
            ev.append((at + 0.2, "typing", 0.2))
        if "walk_to" in sd:
            ev.append((sd.get("walk_at", 0.3), "step", 0.2))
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
        if len(s.get("say", "")) > 60: errs.append(p + "house say max 60 chars")
        if s.get("lead", "") not in ("", "left", "right"): errs.append(p + "house lead: left, right or empty")
        if s.get("focus", "") not in ("", "left", "right"): errs.append(p + "house focus: left, right or empty")
        if s.get("child", "sit") not in ("sit", "phone", "down"): errs.append(p + "house child: sit, phone, down")
        for lab in s.get("labels", []):
            if len(lab) > 14: errs.append(p + "house label max 14 chars")
        for side in ("left", "right"):
            sd = s.get(side) or {}
            for kk in sd:
                if kk not in CARRY + ("act", "x", "walk_to", "walk_at", "walk_dur", "kid_act", "kid_x", "fx", "fx_at", "at", "ramp",
                              "elder_at", "face", "kid_face", "elder_face"):
                    errs.append(p + "house %s: unknown key %s" % (side, kk))
            if sd.get("act", "idle") not in ACTS or sd.get("kid_act", "idle") not in ACTS:
                errs.append(p + "house act, one of " + ", ".join(ACTS))
            for kk in ("face", "kid_face", "elder_face"):
                if sd.get(kk) and sd[kk] not in M.FACES: errs.append(p + "house %s, one of %s" % (kk, ", ".join(M.FACES)))
            if sd.get("fx") and sd["fx"] not in FXS: errs.append(p + "house fx, one of " + ", ".join(FXS))
            for kk in ("jar", "pile", "tree", "light"):
                if kk in sd and not 0 <= _num(sd[kk]) <= 1: errs.append(p + "house %s 0..1" % kk)
            if "boxes" in sd and not 0 <= _num(sd["boxes"]) <= 6: errs.append(p + "house boxes 0..6")
            if "frames" in sd and not 0 <= _num(sd["frames"]) <= 6: errs.append(p + "house frames 0..6")
            if "debt" in sd and not 0 <= _num(sd["debt"]) <= 3: errs.append(p + "house debt 0..3")
            if "heap" in sd and not 0 <= _num(sd["heap"]) <= 1.3: errs.append(p + "house heap 0..1.3")
            if sd.get("heap_kind", "bag") not in HEAP_KINDS: errs.append(p + "house heap_kind, one of " + ", ".join(HEAP_KINDS))
            for kk in ("cash", "gray"):
                if kk in sd and not 0 <= _num(sd[kk]) <= 1: errs.append(p + "house %s 0..1" % kk)
        cl = s.get("clock")
        if cl is not None and (not isinstance(cl, list) or not 2 <= len(cl) <= 12 or any(len(str(c)) > 12 for c in cl)):
            errs.append(p + "house clock: list of 2..12 labels, max 12 chars each")
