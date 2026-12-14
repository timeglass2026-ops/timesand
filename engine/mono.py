"""MONO look (owner 2026-11-30, from 6 reference shorts): black stage with a faint dot grid, white glowing line-art,
faceless pawn figures under spotlights, a dashed floor line, small wide-spaced caps labels and big bold numbers.
One fixed type system and colour scheme for every comparison video, the Studio's Apple look (2026-12-14): Inter
(Display Black for numbers and titles, Bold for labels), white, the Studio orange for the key words, dark cards. Our own drawings, our own Grandpa (cap, beard, cane).

Scene {"type": "mono", "duration": 4,
  "title": ["SAME $200.", "*WHO WON?*"], "title_at": 0.1,              top headline (*word* = accent)
  "figures": [{"who": "pawn"|"grandpa"|"child", "x": 540, "label": "SPENDER", "spot": true,
               "act": "idle"|"cheer"|"slump"|"walk"|"phone", "dim": false, "at": 0.0}],
  "cards": [{"icon": "phone", "x": 300, "y": 900, "badge": "x"|"check"|"", "at": 0.6, "label": "3H"}],
  "counters": [{"label": "HOURS A YEAR", "to": 1095, "from": 0, "x": 540, "y": 520, "prefix": "", "suffix": "",
                "at": 0.3, "dur": 1.4, "size": 120, "accent": false}],
  "grid": {"y": 720, "rows": [{"label": "WEEK 1", "fill": [1,1,1,1,1,0,0], "icon": "briefcase"}], "at": 0.3},
  "chart": {"y": 1250, "h": 520, "lines": [{"label": "STARTED AT 20", "to": 398308, "curve": "compound", "hero": true},
                                          {"label": "STARTED AT 30", "to": 360211, "curve": "late"}],
            "prefix": "$", "at": 0.3, "dur": 2.6, "x_labels": ["20", "30", "65"]},
  "caption": "Same money. *Different start.*", "caption_at": 0.8,      bottom kinetic line
  "note": "EXAMPLE: 7% A YEAR. NOT PROMISED.",                         small print
  "slogan": ["...", "*...*"], "slogan_at": 1.2,                        end lines (last scene)
  "say": "Watch the evenings, kiddo.", "say_at": 0.3, "guide": true,  Grandpa the guide stands bottom-left in every
                                                                       scene (unless he is in "figures") and says it
  owner refs 2026-12-02 (race shorts):
  "score": {"items": [{"x": 470, "label": "HOURS TOGETHER", "from": 168, "to": 168}, {"x": 830, ...}],
            "prefix": "", "suffix": " H", "at": 0.4, "dur": 1.8, "win": "high"},   running scoreboard, leader glows gold
  "tick": {"label": "KID'S AGE", "from": 5, "to": 7, "pad": 0},       time counter top right (YEAR / MONTH / AGE)
  "follow": true, "follow_at": 2.9,                                    last scene: FOLLOW GRANDPA pill gets tapped
  counters[...]["roll"]: true                                          slot-machine roll (hook number on frame 0)
  "auto_act": false                                                    figures without "act" act out the sentence
}
"""
import math
import re
import cairo

W, H = 1080, 1920
FLOOR = 1380
# owner 2026-12-09 ("sok minden nem fér bele a képbe"): the Shorts / TikTok buttons and texts cover the top ~190 px,
# the bottom ~420 px and a right column (x > 950 between y 700 and 1500). Everything that matters stays inside
# SAFE; the whole stage (floor, figures, props) is drawn LIFT px higher so the scoreboard and captions fit above
# the bottom band. Device coordinates, after the lift.
LIFT = 200
SAFE = dict(top=190, bottom=1490, left=40, right=1040, col_x=950, col_top=700)
CAPTION_Y = 1395          # bottom kinetic line (no scoreboard)
SCORE_Y = 1390            # scoreboard numbers (labels 78 px above)
SLOGAN_Y = 1330           # first slogan line, next lines +80
FOLLOW_Y = 1458           # FOLLOW GRANDPA pill
NOTE_Y = 1492             # small print
TEXT_CX, TEXT_W = 515, 850   # bottom lines: centred left of the like/comment column
ZONE_HITS = []            # text drawn into a covered zone during a render (read by the quality check)
# owner 2026-12-14 ("ahogy a stúdió néz ki, a videóknak is legyen olyan a grafikája"): the videos wear the Studio's
# Apple dark look: pure black, Inter (SF-like), system orange, dark rounded cards (#1c1c1e) instead of glowing outlines
BG = (0.0, 0.0, 0.0)
WHITE = (1.0, 1.0, 1.0)
SOFT = (0.60, 0.60, 0.63)            # iOS secondary label on black
ACCENT = (1.0, 0.624, 0.039)         # #ff9f0a, the Studio's orange: the one accent, same in every video
ACCENT_INK = (0.10, 0.06, 0.0)       # text on an orange fill
CARD = (0.110, 0.110, 0.118)         # #1c1c1e
CARD_2 = (0.173, 0.173, 0.180)       # #2c2c2e
HAIR = (1.0, 1.0, 1.0, 0.14)         # card hairline
GREEN = (0.188, 0.820, 0.345)        # #30d158
RED = (1.0, 0.271, 0.227)            # #ff453a
BLUE = (0.039, 0.518, 1.0)           # #0a84ff
DISPLAY = "Inter Display Black"
LABEL = "Inter"
TYPES = ("mono",)
ACTS = ("idle", "cheer", "slump", "walk", "phone", "point", "run", "jump", "wave", "work", "talk", "dance")

# owner 2026-12-02: "people should move much more and DO what the narrator says". A figure without an explicit "act"
# acts out the scene's sentence: the first verb in the narration / caption picks the action (an explicit "act" wins).
VERBS = (
    (r"\b(run|runs|ran|running|rush\w*|race\w*|rac(e|ing)|chas\w*|hurr\w*|sprint\w*)\b", "run"),
    (r"\b(jump\w*|leap\w*|hop\w*|bounc\w*)\b", "jump"),
    (r"\b(danc\w*|sway\w*|twirl\w*)\b", "dance"),
    (r"\b(work\w*|typ\w*|email\w*|overtime|office|laptop|desk|deadline\w*|meeting\w*|job|shift\w*|built|build\w*|sav(e|ed|es|ing)|invest\w*)\b", "work"),
    (r"\b(phone\w*|scroll\w*|screen\w*|text\w*|feed|swip\w*|notification\w*|online)\b", "phone"),
    (r"\b(cheer\w*|won|win\w*|celebrat\w*|laugh\w*|happy|yes|thank\w*|grateful|hooray|proud)\b", "cheer"),
    (r"\b(wav\w*|hello|hi|bye|goodbye|greet\w*)\b", "wave"),
    (r"\b(tired|sad|alone|lonely|lost|broke|miss\w*|quit|stopp\w*|sank|sigh\w*|gone|empty|regret\w*|never|nothing)\b", "slump"),
    (r"\b(walk\w*|went|go(es)?|came|come\w*|left|leav\w*|visit\w*|home|step\w*|arriv\w*|move[sd]?)\b", "walk"),
    (r"\b(said|say\w*|ask\w*|told|tell\w*|call\w*|talk\w*|explain\w*|answer\w*|repl\w*|shout\w*|whisper\w*)\b", "talk"),
    (r"\b(look\w*|see|saw|watch\w*|show\w*|point\w*|notic\w*)\b", "point"),
)


def infer_act(text):
    """the action the sentence describes (earliest matching verb), or None."""
    text = (text or "").replace("*", "").lower()
    best = None
    for rx, act in VERBS:
        m = re.search(rx, text)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), act)
    return best[1] if best else None


def scene_text(scene):
    return " ".join(str(scene.get(k) or "") for k in ("narration", "caption", "say")) + " " + " ".join(scene.get("title") or [])


def acts_for(scene, figs):
    """per figure: its act. Explicit "act" wins; otherwise the scene's sentence is acted out by the hero (or the first
    lit figure), and every other figure without an act keeps 'talk'/'idle' life (owner 2026-12-02)."""
    auto = None if scene.get("auto_act") is False else infer_act(scene_text(scene))
    out = []
    lead = None
    if auto:
        cand = [i for i, f in enumerate(figs) if "act" not in f and f.get("who") not in ("grandpa", "grandpa_chair")]
        heroes = [i for i in cand if f_hero(figs[i])]
        lit = [i for i in cand if not figs[i].get("dim")]
        lead = (heroes or lit or cand or [None])[0]
    for i, f in enumerate(figs):
        if "act" in f:
            out.append(f["act"])
        elif i == lead:
            out.append(auto)
        else:
            out.append("idle")
    return out


def f_hero(f):
    return f.get("hero") or f.get("who") == "hero"


def entrance(f, t, i, hook):
    """figures without a walk step into the shot (owner 2026-12-02: more movement); "enter": false keeps them still."""
    if hook or "from" in f or f.get("enter") is False or f.get("who") in ("grandpa", "grandpa_chair"):
        return 0.0, False
    at = f.get("at", 0.0)
    p = clamp((t - at) / 0.6)
    side = -1 if f.get("x", 540) < 540 else 1
    return side * 70 * (1 - ease(p)), p < 1.0
ICONS = ("phone", "cup", "shirt", "plant", "house", "calendar", "clock", "coin", "briefcase", "heart", "book", "tv",
         "game", "ball", "cart", "gift", "plane", "chart", "fork", "car", "bed", "music", "gear", "piggy", "kite")


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def back(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ---------------------------------------------------------------- stage
_BG = {}


def background():
    if "s" in _BG:
        return _BG["s"]
    import valtozat as V
    if V.LOOK is not None:                           # owner 2026-12-10: every video its own sky
        _BG["s"] = V.background_surface(BG)
        return _BG["s"]
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.set_source_rgb(*BG); c.paint()
    for y in range(20, H, 40):                       # faint dot grid
        for x in range(20, W, 40):
            c.new_sub_path(); c.arc(x, y, 1.4, 0, 2 * math.pi)
    c.set_source_rgba(1, 1, 1, 0.03); c.fill()
    g = cairo.RadialGradient(W / 2, H * 0.48, 200, W / 2, H * 0.48, 1150)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.75)
    c.set_source(g); c.paint()
    _BG["s"] = s
    return s


def scene_place(scene):
    """the scene's place; Grandpa's rocking-chair scenes sit in the video's own Grandpa corner (valtozat)."""
    import valtozat as V
    if V.LOOK and V.LOOK.get("grandpa") and any(f.get("who") == "grandpa_chair" for f in scene.get("figures", [])):
        return "_grandpa"
    return scene.get("place")


def paint_bg(ctx, gt):
    """the stage background + the video's moving atmosphere (snow, stars, rain ... see valtozat.py)."""
    ctx.set_source_surface(background()); ctx.paint()
    import valtozat as V
    V.atmosphere(ctx, gt)


def floor_line(ctx, a=1.0):
    ctx.save(); ctx.set_dash([16, 12]); ctx.set_line_width(2.4)
    ctx.set_source_rgba(1, 1, 1, 0.34 * a); ctx.move_to(0, FLOOR); ctx.line_to(W, FLOOR); ctx.stroke(); ctx.restore()


def spotlight(ctx, x, a=1.0, w0=46, w1=190):
    if a <= 0:
        return
    ctx.save()
    g = cairo.LinearGradient(0, 0, 0, FLOOR)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.16 * a); g.add_color_stop_rgba(1, 1, 1, 1, 0.035 * a)
    ctx.move_to(x - w0, 0); ctx.line_to(x + w0, 0); ctx.line_to(x + w1, FLOOR); ctx.line_to(x - w1, FLOOR); ctx.close_path()
    ctx.set_source(g); ctx.fill()
    ctx.translate(x, FLOOR); ctx.scale(1, 0.18)
    r = cairo.RadialGradient(0, 0, 10, 0, 0, w1 * 1.2)
    r.add_color_stop_rgba(0, 1, 1, 1, 0.22 * a); r.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(r); ctx.arc(0, 0, w1 * 1.2, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def glow_fill(ctx, path, a=1.0, col=WHITE, blur=(26, 14, 6)):
    """path(ctx) builds the shape; soft halo then crisp fill."""
    for i, wdt in enumerate(blur):
        ctx.save(); path(ctx); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(wdt)
        ctx.set_source_rgba(col[0], col[1], col[2], (0.05, 0.08, 0.14)[i] * a); ctx.stroke(); ctx.restore()
    ctx.save(); path(ctx); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.fill(); ctx.restore()


def glow_stroke(ctx, path, a=1.0, lw=4.0, col=WHITE):
    for wdt, al in ((lw * 5, 0.05), (lw * 2.6, 0.12)):
        ctx.save(); path(ctx); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(wdt); ctx.set_source_rgba(col[0], col[1], col[2], al * a); ctx.stroke(); ctx.restore()
    ctx.save(); path(ctx); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(lw); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.stroke(); ctx.restore()


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


# ---------------------------------------------------------------- type
def ios_card(ctx, path, a=1.0, fill=CARD, hair=True):
    """the Studio card: flat dark fill + a 1.5 px hairline (no glow), like the Studio's rounded panels."""
    if a <= 0:
        return
    ctx.save(); ctx.new_path(); path(ctx); ctx.set_source_rgba(fill[0], fill[1], fill[2], 0.97 * a); ctx.fill_preserve()
    if hair:
        ctx.set_source_rgba(HAIR[0], HAIR[1], HAIR[2], HAIR[3] * a); ctx.set_line_width(1.5); ctx.stroke()
    ctx.new_path(); ctx.restore()


def label(ctx, txt, cx, y, size=30, a=1.0, col=SOFT, track=0.22, anchor="c", maxw=None):
    ctx.select_font_face(LABEL, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    txt = txt.upper(); sp = size * track
    ws = [ctx.text_extents(ch).x_advance for ch in txt]
    tw = sum(ws) + sp * (len(txt) - 1)
    if maxw and tw > maxw:
        size *= maxw / tw; ctx.set_font_size(size); sp = size * track
        ws = [ctx.text_extents(ch).x_advance for ch in txt]; tw = sum(ws) + sp * (len(txt) - 1)
    x = cx - tw / 2 if anchor == "c" else cx
    x += nudge(ctx, x, y - size * 0.75, x + tw, y)
    zone_check(ctx, x, y - size * 0.75, x + tw, y, txt, a)
    ctx.set_source_rgba(col[0], col[1], col[2], a)
    for ch, wd in zip(txt, ws):
        ctx.move_to(x, y); ctx.show_text(ch); x += wd + sp
    return tw


def display(ctx, line, cx, y, size, a=1.0, maxw=980, glow=True):
    """Inter Display Black, white; *word* in the accent colour."""
    parts = [(seg, i % 2 == 1) for i, seg in enumerate(line.split("*")) if seg]
    ctx.select_font_face(DISPLAY, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); ctx.set_font_size(size)
    tw = sum(ctx.text_extents(s).x_advance for s, _ in parts)
    if tw > maxw:
        size *= maxw / tw; ctx.set_font_size(size); tw = maxw
    x = cx - tw / 2
    x += nudge(ctx, x, y - size * 0.75, x + tw, y + size * 0.1)
    zone_check(ctx, x, y - size * 0.75, x + tw, y + size * 0.1, line, a)
    for seg, acc in parts:
        col = ACCENT if acc else WHITE
        if glow:
            ctx.move_to(x, y); ctx.text_path(seg); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_line_width(size * 0.16); ctx.set_source_rgba(col[0], col[1], col[2], 0.10 * a); ctx.stroke()
        ctx.move_to(x, y); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.show_text(seg)
        x += ctx.text_extents(seg).x_advance
    return tw


def nudge(ctx, x0, y0, x1, y1):
    """user-space dx that slides a text line left/right so it clears the like/comment column and the edges."""
    (dx0, dy0), (dx1, dy1) = ctx.user_to_device(x0, y0), ctx.user_to_device(x1, y1)
    k = (dx1 - dx0) / max(1e-6, x1 - x0)
    right = SAFE["col_x"] if (dy1 > SAFE["col_top"] and dy0 < SAFE["bottom"]) else SAFE["right"]
    if dx1 > right and dx0 - (dx1 - right) >= SAFE["left"]:
        return -(dx1 - right) / k
    if dx0 < SAFE["left"]:
        return (SAFE["left"] - dx0) / k
    return 0.0


def note(ctx, txt, a=0.85, left=None):
    """small print (example numbers, "not advice"): one line, shrunk to fit beside the like/comment column.
    left: start the line right of this x (a name label such as GRANDPA sits on the same row in house scenes)."""
    if left is None:
        label(ctx, txt, TEXT_CX, NOTE_Y, 18, a, (0.55, 0.55, 0.57), track=0.1, maxw=TEXT_W - 20)
        return
    right = SAFE["col_x"] - 10
    label(ctx, txt, (left + right) / 2, NOTE_Y, 18, a, (0.55, 0.55, 0.57), track=0.1, maxw=right - left)


def zone_check(ctx, x0, y0, x1, y1, txt, a=1.0):
    """remember text that lands under the platform buttons (device space, so stage transforms count)."""
    if a < 0.35:
        return
    pts = [ctx.user_to_device(x, y) for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]
    dx0, dx1 = min(p[0] for p in pts), max(p[0] for p in pts)
    dy0, dy1 = min(p[1] for p in pts), max(p[1] for p in pts)
    bad = dy1 > SAFE["bottom"] + 12 or dy0 < SAFE["top"] - 12 or dx0 < SAFE["left"] - 12 or dx1 > SAFE["right"] + 12 or \
        (dx1 > SAFE["col_x"] + 12 and dy1 > SAFE["col_top"] and dy0 < SAFE["bottom"])
    if bad and len(ZONE_HITS) < 200:
        ZONE_HITS.append((str(txt)[:40], int(dx0), int(dy0), int(dx1), int(dy1)))


def fmt_num(v, prefix="", suffix=""):
    v = int(round(v))
    return f"{prefix}{v:,}{suffix}"


# ---------------------------------------------------------------- figures
FACES = ("none", "happy", "sad", "cry", "angry", "worried", "shock", "tired", "confused", "proud")
AUTO_FACE = {"slump": "sad", "cheer": "happy", "jump": "happy", "dance": "happy", "phone": "tired"}


def face(ctx, cx, cy, r, kind, gt, a=1.0, seed=0.0):
    """Simple line-art face on the black head (owner 2026-12-09, from the @mindmotion02 study: round heads with a
    few white strokes - eyes, brows, mouth - plus a tear, a sweat drop, ??? or z). Our own drawing."""
    if not kind or kind == "none" or a <= 0:
        return
    W_ = (1, 1, 1, 0.95 * a)
    lw = max(1.4, r * 0.085)
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(lw)
    ex, ey = r * 0.34, cy - r * 0.08
    blink = ((gt * 0.33 + seed) % 1.0) < 0.045
    def eye_dot(sx, h=1.0):
        ctx.new_path(); ctx.save(); ctx.translate(cx + sx * ex, ey); ctx.scale(1, 0.05 if blink else h)
        ctx.arc(0, 0, r * 0.115, 0, 6.3); ctx.restore(); ctx.set_source_rgba(*W_); ctx.fill()
    def brow(sx, inner_dy, outer_dy):
        ctx.new_path(); ctx.move_to(cx + sx * ex * 0.45, ey - r * 0.26 + inner_dy * r)
        ctx.line_to(cx + sx * ex * 1.45, ey - r * 0.26 + outer_dy * r); ctx.set_source_rgba(*W_); ctx.stroke()
    def mouth(curve, w=0.34, dy=0.36):
        my = cy + r * dy
        ctx.new_path(); ctx.move_to(cx - r * w, my); ctx.curve_to(cx - r * w * 0.4, my + curve * r, cx + r * w * 0.4, my + curve * r, cx + r * w, my)
        ctx.set_source_rgba(*W_); ctx.stroke()
    def drop(x, y, col, ph):
        ctx.new_path(); ctx.save(); ctx.translate(x, y + ph * r * 0.7)
        ctx.move_to(0, -r * 0.14); ctx.curve_to(r * 0.1, 0, r * 0.1, r * 0.1, 0, r * 0.11); ctx.curve_to(-r * 0.1, r * 0.1, -r * 0.1, 0, 0, -r * 0.14)
        ctx.restore(); ctx.set_source_rgba(col[0], col[1], col[2], a * (1 - ph * 0.6)); ctx.fill()
    if kind in ("happy", "proud"):
        for sx in (-1, 1):                                  # ^ ^ smiling eyes
            ctx.new_path(); ctx.arc(cx + sx * ex, ey + r * 0.05, r * 0.12, math.pi * 1.1, math.pi * 1.9); ctx.set_source_rgba(*W_); ctx.stroke()
        mouth(0.34 if kind == "happy" else 0.2, 0.36 if kind == "happy" else 0.26)
        if kind == "proud":
            brow(-1, -0.04, 0.0); brow(1, -0.04, 0.0)
    elif kind in ("sad", "cry"):
        eye_dot(-1, 0.8); eye_dot(1, 0.8)
        brow(-1, -0.12, 0.06); brow(1, -0.12, 0.06)       # inner ends up: sad
        mouth(-0.2, 0.26, 0.42)
        for i, sx in enumerate((-1, 1) if kind == "cry" else (1,)):
            ph = ((gt * 0.6 + i * 0.5 + seed) % 1.0)
            drop(cx + sx * ex, ey + r * 0.2, (0.55, 0.78, 1.0), ph)
    elif kind == "angry":
        eye_dot(-1, 0.75); eye_dot(1, 0.75)
        brow(-1, 0.08, -0.1); brow(1, 0.08, -0.1)         # inner ends down: angry
        ctx.new_path(); my = cy + r * 0.4
        ctx.move_to(cx - r * 0.24, my)
        for i in range(1, 5):
            ctx.line_to(cx - r * 0.24 + i * r * 0.12, my + (r * 0.05 if i % 2 else -r * 0.05))
        ctx.set_source_rgba(*W_); ctx.stroke()
    elif kind == "worried":
        eye_dot(-1); eye_dot(1)
        brow(-1, -0.14, -0.02); brow(1, -0.14, -0.02)
        ctx.new_path(); my = cy + r * 0.4; ctx.move_to(cx - r * 0.22, my)
        ctx.curve_to(cx - r * 0.08, my - r * 0.08, cx + r * 0.08, my + r * 0.08, cx + r * 0.22, my); ctx.set_source_rgba(*W_); ctx.stroke()
        drop(cx + r * 0.86, cy - r * 0.42, (0.6, 0.85, 1.0), (gt * 0.5 + seed) % 1.0 * 0.4)
    elif kind == "shock":
        for sx in (-1, 1):
            ctx.new_path(); ctx.arc(cx + sx * ex, ey, r * 0.16, 0, 6.3); ctx.set_source_rgba(*W_); ctx.stroke()
            ctx.new_path(); ctx.arc(cx + sx * ex, ey, r * 0.06, 0, 6.3); ctx.fill()
        brow(-1, -0.2, -0.16); brow(1, -0.2, -0.16)
        ctx.new_path(); ctx.save(); ctx.translate(cx, cy + r * 0.42); ctx.scale(1, 1.3); ctx.arc(0, 0, r * 0.12, 0, 6.3); ctx.restore()
        ctx.set_source_rgba(*W_); ctx.stroke()
    elif kind == "tired":
        for sx in (-1, 1):                                  # half-closed lids
            ctx.new_path(); ctx.move_to(cx + sx * ex - r * 0.13, ey); ctx.line_to(cx + sx * ex + r * 0.13, ey); ctx.set_source_rgba(*W_); ctx.stroke()
            ctx.new_path(); ctx.arc(cx + sx * ex, ey, r * 0.1, 0, math.pi); ctx.fill()
        mouth(0.0, 0.18, 0.4)
        ph = (gt * 0.4 + seed) % 1.0
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(r * (0.4 + 0.3 * ph))
        ctx.move_to(cx + r * (0.9 + ph * 0.4), cy - r * (0.9 + ph * 0.8)); ctx.set_source_rgba(1, 1, 1, a * 0.8 * math.sin(ph * math.pi)); ctx.show_text("z")
    elif kind == "confused":
        eye_dot(-1); eye_dot(1, 0.8)
        brow(-1, -0.16, -0.22); brow(1, 0.02, 0.06)
        ctx.new_path(); my = cy + r * 0.42; ctx.move_to(cx - r * 0.18, my + r * 0.04); ctx.line_to(cx + r * 0.2, my - r * 0.04); ctx.set_source_rgba(*W_); ctx.stroke()
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(r * 0.62)
        bob = math.sin(gt * 3 + seed) * r * 0.06
        ext = ctx.text_extents("???"); ctx.move_to(cx - ext.width / 2, cy - r * 1.3 + bob); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text("???")
    ctx.restore()


def pawn(ctx, x, s=1.0, a=1.0, who="pawn", act="idle", gt=0.0, dim=False, face_kind=None):
    """Glowing pawn standing on the floor line. who: pawn | child | grandpa. face_kind: one of FACES; None = automatic
    from the act (slump sad, cheer/jump/dance happy, phone tired), otherwise faceless."""
    if a <= 0:
        return
    k = s * (0.72 if who == "child" else 1.0)
    if who == "grandpa":
        ctx.new_path(); ctx.save(); ctx.translate(x + 10 * k, FLOOR + 4); ctx.scale(1, 0.2); ctx.arc(0, 0, 80 * k, 0, 2 * math.pi); ctx.restore()
        ctx.save(); ctx.set_dash([7, 6]); ctx.set_line_width(1.8); ctx.set_source_rgba(1, 1, 1, 0.28 * a); ctx.stroke(); ctx.restore()
        return grandpa_profile(ctx, x, k, a, act, gt, dim)
    bob = math.sin(gt * 2.2 + x) * 3 * k
    col = (0.42, 0.42, 0.44) if dim else WHITE
    slump = 1.0 if act == "slump" else 0.0
    cheer = 1.0 if act in ("cheer", "jump") else 0.0
    hop = abs(math.sin(gt * 5.5)) * 16 * k if act == "cheer" else 0.0
    walk = math.sin(gt * 7) * 5 if act == "walk" else 0.0
    if act == "jump":
        hop = abs(math.sin(gt * 4.2)) * 46 * k
    if act == "run":
        walk = math.sin(gt * 15) * 7; hop = abs(math.sin(gt * 15)) * 12 * k
    if act == "dance":
        walk = math.sin(gt * 6.5) * 16 * k; hop = abs(math.sin(gt * 6.5)) * 14 * k
    if act == "talk":
        bob += math.sin(gt * 7.5) * 3 * k               # little nods while talking
    hx = x + walk
    hy = FLOOR - 205 * k - bob - hop + slump * 26 * k
    # dashed ring on the floor
    ctx.new_path(); ctx.save(); ctx.translate(x, FLOOR + 4); ctx.scale(1, 0.2); ctx.arc(0, 0, 78 * k, 0, 2 * math.pi); ctx.restore()
    ctx.save(); ctx.set_dash([7, 6]); ctx.set_line_width(1.8); ctx.set_source_rgba(1, 1, 1, 0.28 * a); ctx.stroke(); ctx.restore()
    hunch = 14 * k if who == "grandpa" else 0.0

    def body(c):
        top = hy + 52 * k
        c.move_to(hx - 30 * k + hunch * 0.3, top)
        c.curve_to(hx - 46 * k, top + 10 * k, hx - 48 * k, top + 60 * k, hx - 62 * k, FLOOR - hop)
        c.line_to(hx + 62 * k, FLOOR - hop)
        c.curve_to(hx + 48 * k, top + 60 * k, hx + 46 * k, top + 10 * k, hx + 30 * k + hunch * 0.3, top)
        c.close_path()

    def head(c):
        c.arc(hx + hunch * 0.5, hy + slump * 8 * k, 40 * k, 0, 2 * math.pi)

    # owner 2026-11-30 21:27: our people are BLACK like in every other video -> black silhouettes with a white rim light
    shapes, lines = [body, head], []
    if cheer:
        for sgn in (-1, 1):
            lines.append((lambda c, sg=sgn: (c.move_to(hx + sg * 34 * k, hy + 78 * k),
                                             c.line_to(hx + sg * 72 * k, hy - 10 * k - abs(math.sin(gt * 5.5)) * 10 * k)), 15 * k))
    if act == "wave":                        # one arm up, waving
        ang = math.sin(gt * 9) * 0.45
        lines.append((lambda c: (c.move_to(hx + 32 * k, hy + 80 * k),
                                 c.line_to(hx + 70 * k + math.sin(ang) * 40 * k, hy - 20 * k - math.cos(ang) * 30 * k)), 14 * k))
    if act == "dance":                       # arms up in turn
        for sgn, ph in ((-1, 0.0), (1, math.pi)):
            up = (math.sin(gt * 6.5 + ph) + 1) / 2
            lines.append((lambda c, sg=sgn, u=up: (c.move_to(hx + sg * 32 * k, hy + 80 * k),
                                                   c.line_to(hx + sg * 74 * k, hy + 70 * k - u * 90 * k)), 14 * k))
    if act == "talk" or (act == "idle" and who != "grandpa" and ((gt * 0.37 + x * 0.0013) % 1.0) < 0.22):
        # talking hands; an idle figure also gestures now and then, so nobody stands frozen (owner 2026-12-02)
        g_ = math.sin(gt * (6.0 if act == "talk" else 9.0) + x) * 0.5 + 0.5
        sg = 1 if x < 540 else -1
        lines.append((lambda c: (c.move_to(hx + sg * 30 * k, hy + 84 * k),
                                 c.line_to(hx + sg * (62 + 10 * g_) * k, hy + (70 - 34 * g_) * k)), 13 * k))
    if act == "work":                        # arms forward to a glowing laptop, typing
        ty = math.sin(gt * 22) * 3 * k
        lines.append((lambda c: (c.move_to(hx + 26 * k, hy + 82 * k), c.line_to(hx + 74 * k, hy + 118 * k + ty)), 13 * k))
        lines.append((lambda c: (c.move_to(hx - 10 * k, hy + 86 * k), c.line_to(hx + 62 * k, hy + 124 * k - ty)), 13 * k))
    if act == "point":                       # Grandpa explains: arm out towards the scene
        sw = math.sin(gt * 2.4) * 6 * k
        lines.append((lambda c: (c.move_to(hx + 30 * k, hy + 80 * k), c.line_to(hx + 70 * k, hy + 60 * k + sw),
                                 c.line_to(hx + 96 * k, hy + 34 * k + sw)), 14 * k))
    gx = hx + hunch * 0.5
    if who == "grandpa":
        def cap(c):
            c.move_to(gx - 44 * k, hy - 8 * k)
            c.curve_to(gx - 40 * k, hy - 52 * k, gx + 36 * k, hy - 56 * k, gx + 44 * k, hy - 14 * k)
            c.curve_to(gx + 62 * k, hy - 12 * k, gx + 70 * k, hy - 4 * k, gx + 66 * k, hy)
            c.line_to(gx - 44 * k, hy - 2 * k); c.close_path()

        def beard(c):
            c.move_to(gx - 36 * k, hy + 4 * k)
            c.curve_to(gx - 40 * k, hy + 56 * k, gx - 14 * k, hy + 92 * k, gx, hy + 98 * k)
            c.curve_to(gx + 14 * k, hy + 92 * k, gx + 40 * k, hy + 56 * k, gx + 36 * k, hy + 4 * k); c.close_path()
        shapes += [cap, beard]
        cx0 = x + (-96 if act == "point" else 92) * k
        lines.append((lambda c: (c.move_to(cx0, FLOOR), c.line_to(cx0 - 4 * k, hy + 120 * k),
                                 c.curve_to(cx0 - 4 * k, hy + 94 * k, cx0 + (34 if act == "point" else -34) * k, hy + 94 * k, cx0 + (36 if act == "point" else -36) * k, hy + 116 * k)), 7 * k))
        if act != "point":
            lines.append((lambda c: (c.move_to(hx + 40 * k, hy + 130 * k), c.line_to(cx0 - 6 * k, hy + 126 * k)), 13 * k))
        else:                                # other hand rests on the cane on his left
            lines.append((lambda c: (c.move_to(hx - 40 * k, hy + 130 * k), c.line_to(cx0 + 30 * k, hy + 120 * k)), 13 * k))
    rim = 0.45 if dim else 1.0
    for wd, al in ((30, 0.05), (16, 0.10), (7, 0.55), (3.4, 1.0)):     # rim light: soft halo + crisp edge
        ctx.save(); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(1, 1, 1, al * a * rim)
        for sh in shapes:
            ctx.new_path(); sh(ctx); ctx.set_line_width(wd); ctx.stroke()
        for ln, lw in lines:
            ctx.new_path(); ln(ctx); ctx.set_line_width(lw + wd); ctx.stroke()
        ctx.restore()
    ctx.save(); ctx.set_source_rgba(0.012, 0.012, 0.016, a)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for sh in shapes:
        ctx.new_path(); sh(ctx); ctx.fill()
    for ln, lw in lines:
        ctx.new_path(); ln(ctx); ctx.set_line_width(lw); ctx.stroke()
    ctx.restore()
    fk = face_kind if face_kind is not None else AUTO_FACE.get(act)
    if who != "grandpa" and fk:
        face(ctx, hx, hy + slump * 8 * k, 40 * k, fk, gt, a * rim, seed=(x * 0.013) % 1.0)
    if who == "grandpa":                     # inner details in soft grey lines: cap brim, moustache, beard edge
        ctx.save(); ctx.set_source_rgba(0.75, 0.75, 0.78, 0.55 * a * rim); ctx.set_line_width(2.2 * k); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.new_path(); ctx.move_to(gx - 40 * k, hy - 3 * k); ctx.line_to(gx + 62 * k, hy - 1 * k); ctx.stroke()
        ctx.restore()
    if act == "work":
        lx, ly = hx + 70 * k, hy + 128 * k
        glow_stroke(ctx, lambda c: (c.move_to(lx - 40 * k, ly), c.line_to(lx + 60 * k, ly), c.line_to(lx + 74 * k, ly - 62 * k)), a * 0.9, 3.2 * k)
        g = cairo.RadialGradient(lx + 50 * k, ly - 40 * k, 2, lx + 50 * k, ly - 40 * k, 110 * k)
        fl = 0.8 + 0.2 * math.sin(gt * 13)
        g.add_color_stop_rgba(0, 0.7, 0.85, 1, 0.30 * a * fl); g.add_color_stop_rgba(1, 0.7, 0.85, 1, 0)
        ctx.set_source(g); ctx.arc(lx + 50 * k, ly - 40 * k, 110 * k, 0, 2 * math.pi); ctx.fill()
    if act == "phone":
        px, py = hx + 30 * k, hy + 66 * k
        ctx.save(); rrect(ctx, px - 13 * k, py - 22 * k, 26 * k, 40 * k, 5 * k)
        ctx.set_source_rgba(0.55, 0.75, 1.0, 0.9 * a); ctx.fill(); ctx.restore()
        g = cairo.RadialGradient(px, py - 30 * k, 2, px, py - 30 * k, 80 * k)
        g.add_color_stop_rgba(0, 0.6, 0.8, 1, 0.35 * a); g.add_color_stop_rgba(1, 0.6, 0.8, 1, 0)
        ctx.set_source(g); ctx.arc(px, py - 30 * k, 80 * k, 0, 2 * math.pi); ctx.fill()
    return hx, hy


def grandpa_profile(ctx, x, k, a, act, gt, dim=False):
    """Grandpa, recognisable at a glance (owner 2026-11-30 21:39): side view facing the scene, hunched back,
    flat cap, big nose, round glasses, a WHITE beard and eyebrows, cane in hand. Black silhouette + white rim light."""
    br = math.sin(gt * 2.0) * 2.0
    def T(px, py):
        return x + px * k, FLOOR + (py - (br if py < -60 else 0)) * k
    def coat(c):
        c.move_to(*T(8, -196)); c.curve_to(*T(-30, -200), *T(-62, -172), *T(-64, -132))
        c.curve_to(*T(-66, -100), *T(-60, -76), *T(-54, -62)); c.line_to(*T(42, -62))
        c.curve_to(*T(48, -100), *T(46, -150), *T(34, -184)); c.close_path()
    def head(c):
        cx, cy = T(30, -224); c.new_sub_path(); c.arc(cx, cy, 34 * k, 0, 2 * math.pi)
    def nose(c):
        c.move_to(*T(58, -232)); c.curve_to(*T(80, -228), *T(82, -208), *T(60, -206)); c.close_path()
    def cap(c):
        c.move_to(*T(-8, -228)); c.curve_to(*T(-6, -262), *T(50, -268), *T(62, -244))
        c.curve_to(*T(76, -246), *T(92, -242), *T(92, -236)); c.line_to(*T(-8, -226)); c.close_path()
    shapes = [coat, head, nose, cap]
    sw = math.sin(gt * 2.4) * 5
    lines = [(lambda c: (c.move_to(*T(-18, -66)), c.curve_to(*T(-16, -40), *T(-26, -20), *T(-22, 0))), 15 * k),
             (lambda c: (c.move_to(*T(18, -66)), c.curve_to(*T(22, -40), *T(14, -20), *T(20, 0))), 15 * k),
             (lambda c: (c.move_to(*T(-22, 0)), c.line_to(*T(-4, 0))), 12 * k),
             (lambda c: (c.move_to(*T(20, 0)), c.line_to(*T(38, 0))), 12 * k),
             (lambda c: (c.move_to(*T(26, -176)), c.curve_to(*T(44, -150), *T(56, -132), *T(76, -124))), 14 * k),
             (lambda c: (c.move_to(*T(84, 0)), c.line_to(*T(80, -124)), c.curve_to(*T(80, -150), *T(56, -150), *T(56, -130))), 7 * k)]
    if act == "point":
        lines.append((lambda c: (c.move_to(*T(20, -172)), c.curve_to(*T(50, -186), *T(70, -200 + sw), *T(100, -214 + sw))), 13 * k))
    rim = 0.45 if dim else 1.0
    for wd, al in ((30, 0.05), (16, 0.10), (7, 0.55), (3.4, 1.0)):
        ctx.save(); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(1, 1, 1, al * a * rim)
        for sh in shapes:
            ctx.new_path(); sh(ctx); ctx.set_line_width(wd); ctx.stroke()
        for ln, lw in lines:
            ctx.new_path(); ln(ctx); ctx.set_line_width(lw + wd); ctx.stroke()
        ctx.restore()
    ctx.save(); ctx.set_source_rgba(0.012, 0.012, 0.016, a); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for sh in shapes:
        ctx.new_path(); sh(ctx); ctx.fill()
    for ln, lw in lines:
        ctx.new_path(); ln(ctx); ctx.set_line_width(lw); ctx.stroke()
    ctx.restore()
    wc = (0.93, 0.93, 0.92)
    def beard(c):
        c.move_to(*T(60, -202)); c.curve_to(*T(72, -194), *T(72, -178), *T(62, -166))
        c.curve_to(*T(54, -150), *T(40, -152), *T(34, -162)); c.curve_to(*T(22, -170), *T(10, -186), *T(8, -206))
        c.curve_to(*T(20, -200), *T(30, -204), *T(38, -210)); c.curve_to(*T(46, -204), *T(54, -204), *T(60, -206)); c.close_path()
    glow_fill(ctx, beard, a * rim, wc, blur=(18, 9, 4))
    ctx.save(); ctx.set_source_rgba(0.55, 0.55, 0.58, 0.8 * a); ctx.set_line_width(1.6 * k); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for (x0, y0, x1, y1) in ((44, -192, 50, -172), (32, -186, 38, -168), (56, -190, 58, -176)):       # beard strands
        ctx.new_path(); ctx.move_to(*T(x0, y0)); ctx.line_to(*T(x1, y1)); ctx.stroke()
    ctx.restore()
    # bushy white eyebrow + round glasses
    glow_stroke(ctx, lambda c: (c.move_to(*T(40, -232)), c.curve_to(*T(48, -238), *T(58, -238), *T(64, -232))), a * rim, 5 * k, wc)
    gxx, gyy = T(50, -220)
    glow_stroke(ctx, lambda c: (c.new_sub_path(), c.arc(gxx, gyy, 10 * k, 0, 2 * math.pi), c.move_to(*T(40, -221)), c.line_to(*T(24, -224))), a * rim, 2.6 * k, wc)
    return T(30, -224)


# ---------------------------------------------------------------- icons (line art, centred, ~unit 1 = 60 px)
def icon(ctx, name, cx, cy, s=1.0, a=1.0, col=WHITE):
    u = 30 * s

    def P(c):
        n = name
        if n == "phone":
            rrect(c, cx - 0.55 * u, cy - u, 1.1 * u, 2 * u, 0.2 * u); c.move_to(cx - 0.15 * u, cy + 0.72 * u); c.line_to(cx + 0.15 * u, cy + 0.72 * u)
        elif n == "cup":
            c.move_to(cx - 0.6 * u, cy - 0.7 * u); c.line_to(cx - 0.42 * u, cy + u); c.line_to(cx + 0.42 * u, cy + u); c.line_to(cx + 0.6 * u, cy - 0.7 * u)
            c.move_to(cx - 0.72 * u, cy - 0.7 * u); c.line_to(cx + 0.72 * u, cy - 0.7 * u); c.move_to(cx - 0.55 * u, cy - 0.15 * u); c.line_to(cx + 0.55 * u, cy - 0.15 * u)
        elif n == "shirt":
            c.move_to(cx - 0.35 * u, cy - 0.85 * u); c.line_to(cx - u, cy - 0.5 * u); c.line_to(cx - 0.72 * u, cy - 0.05 * u); c.line_to(cx - 0.55 * u, cy - 0.15 * u)
            c.line_to(cx - 0.55 * u, cy + 0.9 * u); c.line_to(cx + 0.55 * u, cy + 0.9 * u); c.line_to(cx + 0.55 * u, cy - 0.15 * u); c.line_to(cx + 0.72 * u, cy - 0.05 * u)
            c.line_to(cx + u, cy - 0.5 * u); c.line_to(cx + 0.35 * u, cy - 0.85 * u); c.curve_to(cx + 0.2 * u, cy - 0.55 * u, cx - 0.2 * u, cy - 0.55 * u, cx - 0.35 * u, cy - 0.85 * u)
        elif n == "plant":
            c.move_to(cx - 0.45 * u, cy + 0.2 * u); c.line_to(cx - 0.35 * u, cy + u); c.line_to(cx + 0.35 * u, cy + u); c.line_to(cx + 0.45 * u, cy + 0.2 * u); c.close_path()
            c.move_to(cx, cy + 0.2 * u); c.line_to(cx, cy - 0.6 * u)
            c.move_to(cx, cy - 0.2 * u); c.curve_to(cx - 0.5 * u, cy - 0.3 * u, cx - 0.6 * u, cy - 0.7 * u, cx - 0.5 * u, cy - 0.8 * u); c.curve_to(cx - 0.2 * u, cy - 0.7 * u, cx, cy - 0.5 * u, cx, cy - 0.2 * u)
            c.move_to(cx, cy - 0.4 * u); c.curve_to(cx + 0.5 * u, cy - 0.5 * u, cx + 0.6 * u, cy - 0.9 * u, cx + 0.5 * u, cy - u); c.curve_to(cx + 0.2 * u, cy - 0.9 * u, cx, cy - 0.7 * u, cx, cy - 0.4 * u)
        elif n == "house":
            c.move_to(cx - u, cy - 0.05 * u); c.line_to(cx, cy - u); c.line_to(cx + u, cy - 0.05 * u)
            c.move_to(cx - 0.75 * u, cy - 0.25 * u); c.line_to(cx - 0.75 * u, cy + u); c.line_to(cx + 0.75 * u, cy + u); c.line_to(cx + 0.75 * u, cy - 0.25 * u)
            rrect(c, cx - 0.22 * u, cy + 0.35 * u, 0.44 * u, 0.65 * u, 0.06 * u)
        elif n == "calendar":
            rrect(c, cx - u, cy - 0.8 * u, 2 * u, 1.8 * u, 0.18 * u); c.move_to(cx - u, cy - 0.35 * u); c.line_to(cx + u, cy - 0.35 * u)
            for dx in (-0.5, 0.5):
                c.move_to(cx + dx * u, cy - u); c.line_to(cx + dx * u, cy - 0.6 * u)
            for i in range(3):
                for j in range(2):
                    c.new_sub_path(); c.arc(cx + (i - 1) * 0.55 * u, cy + (0.05 + j * 0.45) * u, 0.07 * u, 0, 2 * math.pi)
        elif n == "clock":
            c.new_sub_path(); c.arc(cx, cy, u, 0, 2 * math.pi); c.move_to(cx, cy); c.line_to(cx, cy - 0.6 * u); c.move_to(cx, cy); c.line_to(cx + 0.45 * u, cy + 0.2 * u)
        elif n == "coin":
            c.new_sub_path(); c.arc(cx, cy, u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx, cy, 0.72 * u, 0, 2 * math.pi)
            c.move_to(cx + 0.25 * u, cy - 0.3 * u); c.curve_to(cx - 0.05 * u, cy - 0.45 * u, cx - 0.35 * u, cy - 0.3 * u, cx - 0.2 * u, cy - 0.05 * u)
            c.curve_to(cx - 0.05 * u, cy + 0.1 * u, cx + 0.35 * u, cy + 0.05 * u, cx + 0.2 * u, cy + 0.3 * u); c.curve_to(cx, cy + 0.45 * u, cx - 0.25 * u, cy + 0.35 * u, cx - 0.3 * u, cy + 0.3 * u)
            c.move_to(cx, cy - 0.55 * u); c.line_to(cx, cy + 0.55 * u)
        elif n == "briefcase":
            rrect(c, cx - u, cy - 0.5 * u, 2 * u, 1.4 * u, 0.15 * u); rrect(c, cx - 0.35 * u, cy - 0.85 * u, 0.7 * u, 0.35 * u, 0.1 * u)
            c.move_to(cx - u, cy + 0.05 * u); c.line_to(cx + u, cy + 0.05 * u)
        elif n == "heart":
            c.move_to(cx, cy + 0.85 * u); c.curve_to(cx - 1.2 * u, cy, cx - 0.7 * u, cy - 1.0 * u, cx, cy - 0.35 * u)
            c.curve_to(cx + 0.7 * u, cy - 1.0 * u, cx + 1.2 * u, cy, cx, cy + 0.85 * u)
        elif n == "book":
            c.move_to(cx, cy - 0.6 * u); c.curve_to(cx - 0.4 * u, cy - 0.85 * u, cx - 0.8 * u, cy - 0.85 * u, cx - u, cy - 0.7 * u); c.line_to(cx - u, cy + 0.8 * u)
            c.curve_to(cx - 0.8 * u, cy + 0.65 * u, cx - 0.4 * u, cy + 0.65 * u, cx, cy + 0.9 * u); c.line_to(cx, cy - 0.6 * u)
            c.curve_to(cx + 0.4 * u, cy - 0.85 * u, cx + 0.8 * u, cy - 0.85 * u, cx + u, cy - 0.7 * u); c.line_to(cx + u, cy + 0.8 * u)
            c.curve_to(cx + 0.8 * u, cy + 0.65 * u, cx + 0.4 * u, cy + 0.65 * u, cx, cy + 0.9 * u)
        elif n == "tv":
            rrect(c, cx - u, cy - 0.65 * u, 2 * u, 1.3 * u, 0.15 * u); c.move_to(cx - 0.4 * u, cy + u); c.line_to(cx + 0.4 * u, cy + u)
            c.move_to(cx - 0.35 * u, cy - 0.95 * u); c.line_to(cx, cy - 0.68 * u); c.line_to(cx + 0.35 * u, cy - 0.95 * u)
        elif n == "game":
            rrect(c, cx - u, cy - 0.5 * u, 2 * u, u, 0.45 * u); c.move_to(cx - 0.62 * u, cy); c.line_to(cx - 0.28 * u, cy)
            c.move_to(cx - 0.45 * u, cy - 0.17 * u); c.line_to(cx - 0.45 * u, cy + 0.17 * u)
            c.new_sub_path(); c.arc(cx + 0.35 * u, cy - 0.08 * u, 0.07 * u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx + 0.55 * u, cy + 0.1 * u, 0.07 * u, 0, 2 * math.pi)
        elif n == "ball":
            c.new_sub_path(); c.arc(cx, cy, u, 0, 2 * math.pi); c.move_to(cx - u, cy); c.curve_to(cx - 0.4 * u, cy + 0.3 * u, cx + 0.4 * u, cy + 0.3 * u, cx + u, cy)
            c.move_to(cx, cy - u); c.curve_to(cx - 0.3 * u, cy - 0.4 * u, cx - 0.3 * u, cy + 0.4 * u, cx, cy + u)
        elif n == "cart":
            c.move_to(cx - u, cy - 0.7 * u); c.line_to(cx - 0.7 * u, cy - 0.7 * u); c.line_to(cx - 0.45 * u, cy + 0.4 * u); c.line_to(cx + 0.75 * u, cy + 0.4 * u)
            c.line_to(cx + 0.95 * u, cy - 0.4 * u); c.line_to(cx - 0.62 * u, cy - 0.4 * u)
            c.new_sub_path(); c.arc(cx - 0.3 * u, cy + 0.75 * u, 0.14 * u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx + 0.6 * u, cy + 0.75 * u, 0.14 * u, 0, 2 * math.pi)
        elif n == "gift":
            rrect(c, cx - 0.85 * u, cy - 0.3 * u, 1.7 * u, 1.2 * u, 0.08 * u); rrect(c, cx - u, cy - 0.65 * u, 2 * u, 0.35 * u, 0.06 * u)
            c.move_to(cx, cy - 0.65 * u); c.line_to(cx, cy + 0.9 * u)
            c.move_to(cx, cy - 0.65 * u); c.curve_to(cx - 0.6 * u, cy - 1.2 * u, cx - 0.7 * u, cy - 0.6 * u, cx, cy - 0.65 * u)
            c.move_to(cx, cy - 0.65 * u); c.curve_to(cx + 0.6 * u, cy - 1.2 * u, cx + 0.7 * u, cy - 0.6 * u, cx, cy - 0.65 * u)
        elif n == "plane":
            c.move_to(cx - u, cy + 0.1 * u); c.line_to(cx + u, cy - 0.5 * u); c.line_to(cx - 0.2 * u, cy + 0.35 * u); c.line_to(cx - 0.05 * u, cy + 0.9 * u)
            c.line_to(cx - 0.3 * u, cy + 0.38 * u); c.close_path()
        elif n == "chart":
            c.move_to(cx - u, cy - u); c.line_to(cx - u, cy + u); c.line_to(cx + u, cy + u)
            c.move_to(cx - 0.7 * u, cy + 0.5 * u); c.line_to(cx - 0.2 * u, cy); c.line_to(cx + 0.15 * u, cy + 0.25 * u); c.line_to(cx + 0.8 * u, cy - 0.6 * u)
        elif n == "fork":
            for dx in (-0.25, 0, 0.25):
                c.move_to(cx - 0.45 * u + dx * u, cy - u); c.line_to(cx - 0.45 * u + dx * u, cy - 0.45 * u)
            c.move_to(cx - 0.7 * u, cy - 0.45 * u); c.curve_to(cx - 0.7 * u, cy - 0.15 * u, cx - 0.2 * u, cy - 0.15 * u, cx - 0.2 * u, cy - 0.45 * u)
            c.move_to(cx - 0.45 * u, cy - 0.2 * u); c.line_to(cx - 0.45 * u, cy + u)
            c.move_to(cx + 0.45 * u, cy + u); c.line_to(cx + 0.45 * u, cy - u); c.curve_to(cx + 0.85 * u, cy - 0.6 * u, cx + 0.8 * u, cy - 0.1 * u, cx + 0.45 * u, cy)
        elif n == "car":
            c.move_to(cx - u, cy + 0.45 * u); c.line_to(cx - u, cy); c.line_to(cx - 0.6 * u, cy - 0.1 * u); c.line_to(cx - 0.35 * u, cy - 0.55 * u)
            c.line_to(cx + 0.4 * u, cy - 0.55 * u); c.line_to(cx + 0.65 * u, cy - 0.1 * u); c.line_to(cx + u, cy); c.line_to(cx + u, cy + 0.45 * u); c.close_path()
            c.new_sub_path(); c.arc(cx - 0.5 * u, cy + 0.5 * u, 0.18 * u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx + 0.5 * u, cy + 0.5 * u, 0.18 * u, 0, 2 * math.pi)
        elif n == "bed":
            c.move_to(cx - u, cy - 0.6 * u); c.line_to(cx - u, cy + 0.7 * u); c.move_to(cx - u, cy + 0.3 * u); c.line_to(cx + u, cy + 0.3 * u); c.line_to(cx + u, cy + 0.7 * u)
            c.move_to(cx - u, cy - 0.05 * u); c.line_to(cx + u, cy - 0.05 * u); c.line_to(cx + u, cy + 0.3 * u)
            rrect(c, cx - 0.85 * u, cy - 0.35 * u, 0.5 * u, 0.28 * u, 0.1 * u)
        elif n == "music":
            c.move_to(cx - 0.3 * u, cy + 0.6 * u); c.line_to(cx - 0.3 * u, cy - 0.8 * u); c.line_to(cx + 0.7 * u, cy - u); c.line_to(cx + 0.7 * u, cy + 0.4 * u)
            c.new_sub_path(); c.arc(cx - 0.5 * u, cy + 0.65 * u, 0.22 * u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx + 0.5 * u, cy + 0.45 * u, 0.22 * u, 0, 2 * math.pi)
        elif n == "gear":
            for i in range(8):
                an = i * math.pi / 4
                c.move_to(cx + math.cos(an) * 0.72 * u, cy + math.sin(an) * 0.72 * u); c.line_to(cx + math.cos(an) * u, cy + math.sin(an) * u)
            c.new_sub_path(); c.arc(cx, cy, 0.72 * u, 0, 2 * math.pi); c.new_sub_path(); c.arc(cx, cy, 0.3 * u, 0, 2 * math.pi)
        elif n == "piggy":
            c.new_sub_path(); c.save(); c.translate(cx, cy); c.scale(1, 0.78); c.arc(0, 0, u, 0, 2 * math.pi); c.restore()
            c.move_to(cx - 0.5 * u, cy + 0.7 * u); c.line_to(cx - 0.5 * u, cy + u); c.move_to(cx + 0.45 * u, cy + 0.7 * u); c.line_to(cx + 0.45 * u, cy + u)
            c.move_to(cx - 0.2 * u, cy - 0.55 * u); c.line_to(cx + 0.25 * u, cy - 0.55 * u)
            rrect(c, cx + 0.85 * u, cy - 0.15 * u, 0.3 * u, 0.3 * u, 0.08 * u)
        elif n == "kite":
            c.move_to(cx, cy - u); c.line_to(cx + 0.7 * u, cy - 0.15 * u); c.line_to(cx, cy + 0.6 * u); c.line_to(cx - 0.7 * u, cy - 0.15 * u); c.close_path()
            c.move_to(cx, cy - u); c.line_to(cx, cy + 0.6 * u); c.move_to(cx - 0.7 * u, cy - 0.15 * u); c.line_to(cx + 0.7 * u, cy - 0.15 * u)
            c.move_to(cx, cy + 0.6 * u); c.curve_to(cx + 0.3 * u, cy + 0.8 * u, cx - 0.3 * u, cy + 0.9 * u, cx + 0.1 * u, cy + 1.1 * u)
        else:
            c.new_sub_path(); c.arc(cx, cy, 0.8 * u, 0, 2 * math.pi)
    glow_stroke(ctx, P, a, 3.4 * s, col)


def card(ctx, c, t, gt):
    at = c.get("at", 0.3)
    p = (t - at) / 0.45
    if p <= 0:
        return
    a = ease(p); sc = back(p)
    x, y = c.get("x", 540), c.get("y", 900) + math.sin(gt * 1.6 + c.get("x", 0) * 0.01) * 6
    w, h = 170 * sc, 120 * sc
    dim = c.get("dim", False)
    col = (0.5, 0.5, 0.52) if dim else WHITE
    ios_card(ctx, lambda cc: rrect(cc, x - w / 2, y - h / 2, w, h, 22 * sc), a)
    icon(ctx, c.get("icon", "coin"), x, y, 1.05 * sc, a, col)
    b = c.get("badge")
    if b:
        bp = ease((t - at - 0.35) / 0.3)
        if bp > 0:
            bx, by = x + w / 2 - 4, y - h / 2 + 4
            fc = GREEN if b == "check" else RED                 # iOS system green / red badge
            ctx.save(); ctx.arc(bx, by, 24 * bp, 0, 2 * math.pi); ctx.set_source_rgba(fc[0], fc[1], fc[2], a); ctx.fill(); ctx.restore()
            bc = WHITE
            if b == "x":
                glow_stroke(ctx, lambda cc: (cc.move_to(bx - 9 * bp, by - 9 * bp), cc.line_to(bx + 9 * bp, by + 9 * bp),
                                             cc.move_to(bx + 9 * bp, by - 9 * bp), cc.line_to(bx - 9 * bp, by + 9 * bp)), a * bp, 3, bc)
            else:
                glow_stroke(ctx, lambda cc: (cc.move_to(bx - 10 * bp, by), cc.line_to(bx - 3 * bp, by + 8 * bp),
                                             cc.line_to(bx + 11 * bp, by - 9 * bp)), a * bp, 3.4, bc)
    if c.get("label"):
        label(ctx, c["label"], x, y + h / 2 + 44, 26, a, col)


def counter(ctx, c, t):
    at = c.get("at", 0.3); d = c.get("dur", 1.4)
    a = 1.0 if c.get("_hook") and at <= 0.1 else ease((t - at) / 0.3)   # hook numbers are visible on frame 0
    if a <= 0:
        return
    p = ease_out((t - at) / d)
    v = c.get("from", 0) + (c["to"] - c.get("from", 0)) * p
    x, y = c.get("x", 540), c.get("y", 520)
    if c.get("roll") and p < 1.0:            # slot-machine roll (reference 2026-12-02: the hook number spins on frame 0)
        y += math.sin(t * 61) * 7 * (1 - p)
    if c.get("label"):
        label(ctx, c["label"], x, y - c.get("size", 120) * 1.06, 28, a)   # 2026-12-10: a clear gap over the number
    txt = fmt_num(v, c.get("prefix", ""), c.get("suffix", ""))
    display(ctx, ("*" + txt + "*") if c.get("accent") else txt, x, y, c.get("size", 120), a, maxw=c.get("maxw", 900))


def grid(ctx, g, t, gt):
    at = g.get("at", 0.3); y0 = g.get("y", 700)
    days = "MTWTFSS"
    rows = g.get("rows", [])
    bw, gap = 92, 14
    x0 = W / 2 - (7 * bw + 6 * gap) / 2
    for r, row in enumerate(rows):
        ra = ease((t - at - r * 0.35) / 0.4)
        if ra <= 0:
            continue
        y = y0 + r * 230
        if row.get("label"):
            label(ctx, row["label"], W / 2, y - 64, 28, ra)
        for i in range(7):
            x = x0 + i * (bw + gap)
            label(ctx, days[i], x + bw / 2, y - 18, 20, ra * 0.8)
            fa = ease((t - at - r * 0.35 - 0.1 - i * 0.08) / 0.25)
            on = (row.get("fill") or [0] * 7)[i]
            col = WHITE if on else (0.42, 0.42, 0.45)
            glow_stroke(ctx, lambda cc, xx=x: rrect(cc, xx, y, bw, 120, 12), ra, 3, col)
            if fa > 0:
                ic = row.get("icon", "briefcase") if on else row.get("off_icon", "")
                if on == 2:
                    ic = row.get("icon2", "heart")
                if ic:
                    icon(ctx, ic, x + bw / 2, y + 60, 0.78 * back(fa), ra * fa, ACCENT if on == 2 else col)


def _curve(kind, p, n_frac=1.0):
    """normalised value 0..1 of a growth curve at progress p."""
    if kind == "linear":
        return p
    if kind == "late":          # nothing for the first third, then steady saving with interest
        q = clamp((p - 0.22) / 0.78)
        return (math.exp(2.0 * q) - 1) / (math.exp(2.0) - 1) if q > 0 else 0.0
    if kind == "flat":
        return 0.0
    return (math.exp(3.2 * p) - 1) / (math.exp(3.2) - 1)       # compound


def chart(ctx, ch, t, gt):
    at = ch.get("at", 0.3); d = ch.get("dur", 2.6)
    a = ease((t - at) / 0.3)
    if a <= 0:
        return
    p = ease((t - at) / d)
    y1 = ch.get("y", 1250); hh = ch.get("h", 520); x0, x1 = ch.get("x0", 150), 960
    glow_stroke(ctx, lambda c: (c.move_to(x0, y1 - hh - 20), c.line_to(x0, y1), c.line_to(x1 + 20, y1)), a * 0.8, 2.6, SOFT)
    labs = ch.get("x_labels", [])
    for i, l in enumerate(labs):
        lx = x0 + (x1 - x0) * (i / max(1, len(labs) - 1)) if len(labs) > 1 else x0
        label(ctx, l, lx, y1 + 46, 24, a)
    top = max(ln["to"] for ln in ch["lines"])
    for k, ln in enumerate(ch["lines"]):
        hero = ln.get("hero"); col = ACCENT if hero else WHITE
        pts = []
        n = 80
        for i in range(int(n * p) + 1):
            q = i / n
            pts.append((x0 + (x1 - x0) * q, y1 - hh * (ln["to"] / top) * _curve(ln.get("curve", "compound"), q)))
        if len(pts) > 1:
            glow_stroke(ctx, lambda c: ([c.move_to(*pts[0])] + [c.line_to(*q) for q in pts[1:]]), a, 5 if hero else 3.6, col)
            ex, ey = pts[-1]
            ctx.save(); ctx.arc(ex, ey, 9, 0, 2 * math.pi); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.fill(); ctx.restore()
            v = ln["to"] * _curve(ln.get("curve", "compound"), len(pts) / (n + 1)) if p < 1 else ln["to"]
            lyo = -40 if k == 0 else 50
            txt = fmt_num(v, ch.get("prefix", ""), ch.get("suffix", ""))
            ctx.select_font_face(DISPLAY); ctx.set_font_size(46)
            tw = ctx.text_extents(txt).x_advance
            tx = min(ex - tw / 2, W - 40 - tw)
            if ln.get("curve") == "flat":          # flat line sits on the axis: label it above, left of the end
                tx, lyo = ex - tw - 30, -26
            ctx.move_to(tx, ey + lyo); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.show_text(txt)
            label(ctx, ln.get("label", ""), tx, ey + lyo + (-54 if (k == 0 or ln.get("curve") == "flat") else 34), 22, a, col if hero else SOFT, anchor="l")


def say_bubble(ctx, txt, x, y, a, tail="down", wrap=460, maxw=None):
    """Grandpa's line: a Studio card bubble (dark #1c1c1e, hairline, round), tail down to him.
    tail="left": (x, y) is the bubble's left edge and vertical middle, the tail points left at Grandpa (used where the
    space above him holds numbers, e.g. the QUAD grid)."""
    if a <= 0 or not txt:
        return
    wrap = maxw or wrap                                   # maxw: the line width main's callers pass
    ctx.select_font_face(LABEL, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(34)
    words = txt.upper().split(); lines_, cur = [], ""
    for w_ in words:
        if ctx.text_extents((cur + " " + w_).strip()).x_advance > wrap and cur:
            lines_.append(cur); cur = w_
        else:
            cur = (cur + " " + w_).strip()
    lines_.append(cur)
    tw = max(ctx.text_extents(l).x_advance for l in lines_)
    bw, bh = tw + 56, 46 * len(lines_) + 34
    if tail == "left":
        bx, by = x, y - bh / 2
        ox, oy = bx, y                   # scale-in origin: the tail tip side
    else:
        bx, by = x, y - bh
        ox, oy = bx, y
    sc = back(a)
    ctx.save(); ctx.translate(ox, oy); ctx.scale(sc, sc); ctx.translate(-ox, -oy)

    def tail_(c):
        if tail == "left":
            c.move_to(bx + 2, y - 14); c.line_to(bx - 24, y + 6); c.line_to(bx + 2, y + 16); c.close_path()
        else:
            c.move_to(bx + 38, y - 2); c.line_to(bx + 50, y + 24); c.line_to(bx + 76, y - 2); c.close_path()
    ios_card(ctx, tail_, a)
    ios_card(ctx, lambda c: rrect(c, bx, by, bw, bh, 26), a)
    ios_card(ctx, lambda c: c.rectangle(bx + 36, y - 6, 44, 5) if tail != "left" else c.rectangle(bx - 1, y - 12, 5, 26),
             a, hair=False)                                  # hide the hairline where the tail joins
    ctx.set_source_rgba(*WHITE, a)
    for i, l in enumerate(lines_):
        ctx.move_to(bx + 28, by + 52 + i * 46); ctx.show_text(l)
    ctx.restore()


# ---------------------------------------------------------------- places (owner 2026-11-30 22:22: many locations)
PLACES_BASE = ("kitchen", "office", "park", "living", "street", "bedroom", "cafe", "bank", "playground", "beach")
# owner 2026-12-10 "always other places": new place names drawn by valtozat.py
PLACES = PLACES_BASE + ("train", "hospital", "school", "lake", "garden", "garage", "store", "concert", "car", "airport")
LINE = (0.80, 0.80, 0.84)


def _ln(ctx, pts, a, lw=3.0, col=LINE, close=False):
    def P(c):
        c.move_to(*pts[0])
        for q in pts[1:]:
            c.line_to(*q)
        if close:
            c.close_path()
    glow_stroke(ctx, P, a, lw, col)


def _box(ctx, x, y, w, h, a, lw=3.0, r=6):
    glow_stroke(ctx, lambda c: rrect(c, x, y, w, h, r), a, lw, LINE)


def _circ(ctx, x, y, r, a, lw=3.0, col=LINE):
    glow_stroke(ctx, lambda c: (c.new_sub_path(), c.arc(x, y, r, 0, 2 * math.pi)), a, lw, col)


def _clock(ctx, x, y, r, a, gt, speed=1.0):
    _circ(ctx, x, y, r, a)
    for i in range(12):
        an = i * math.pi / 6
        _ln(ctx, [(x + math.cos(an) * r * 0.8, y + math.sin(an) * r * 0.8), (x + math.cos(an) * r * 0.9, y + math.sin(an) * r * 0.9)], a * 0.7, 2)
    m = gt * speed * 2 * math.pi / 6; h = m / 12
    _ln(ctx, [(x, y), (x + math.sin(m) * r * 0.75, y - math.cos(m) * r * 0.75)], a, 3)
    _ln(ctx, [(x, y), (x + math.sin(h) * r * 0.5, y - math.cos(h) * r * 0.5)], a, 4)


def _window(ctx, x, y, w, h, a):
    _box(ctx, x, y, w, h, a); _ln(ctx, [(x + w / 2, y), (x + w / 2, y + h)], a, 2.4); _ln(ctx, [(x, y + h / 2), (x + w, y + h / 2)], a, 2.4)


def _steam(ctx, x, y, a, gt):
    for i in range(3):
        ph = (gt * 0.7 + i / 3) % 1
        yy = y - ph * 90; aa = a * math.sin(ph * math.pi) * 0.8
        _ln(ctx, [(x - 14 + i * 14 + math.sin(gt * 3 + i) * 6, yy), (x - 8 + i * 14 + math.sin(gt * 3 + i + 1) * 8, yy - 26)], aa, 2.4)


def _lamp(ctx, x, y, a, gt):          # hanging lamp with a warm glow cone
    _ln(ctx, [(x, 0), (x, y)], a * 0.8, 2)
    _ln(ctx, [(x - 60, y + 50), (x - 26, y), (x + 26, y), (x + 60, y + 50)], a, 3, close=True)
    g = cairo.RadialGradient(x, y + 60, 4, x, y + 60, 260)
    g.add_color_stop_rgba(0, 1, 0.86, 0.55, 0.16 * a); g.add_color_stop_rgba(1, 1, 0.86, 0.55, 0)
    ctx.set_source(g); ctx.arc(x, y + 60, 260, 0, 2 * math.pi); ctx.fill()


def place(ctx, name, a, gt):
    """faint line-art location behind the figures: the stage turns into a real place. Goes through the video's
    look (valtozat.py, owner 2026-12-10): another version of the place in every video, Grandpa's own corner."""
    if not name or a <= 0:
        return
    import valtozat as V
    if V.LOOK is not None:
        if V.place(ctx, name, a, gt):
            return
    if name not in PLACES_BASE:
        return
    _place_base(ctx, name, a, gt)


def _place_base(ctx, name, a, gt):
    a *= 0.42
    F = FLOOR
    if name == "kitchen":
        _window(ctx, 640, 690, 260, 230, a)
        _lamp(ctx, 540, 600, a, gt)
        _ln(ctx, [(380, F - 200), (800, F - 200)], a, 3.4)                 # table
        _ln(ctx, [(410, F - 200), (420, F)], a); _ln(ctx, [(770, F - 200), (760, F)], a)
        _box(ctx, 690, F - 250, 44, 50, a, 2.6, 4); _steam(ctx, 712, F - 262, a * 2, gt)
        _clock(ctx, 300, 760, 54, a, gt, 0.6)
        for i in range(3):                                                  # shelf with jars
            _box(ctx, 840 + i * 52, 1000, 38, 56, a * 0.8, 2.4, 6)
        _ln(ctx, [(820, 1058), (1010, 1058)], a, 3)
    elif name == "office":
        for i in range(3):                                                  # ceiling lights
            _ln(ctx, [(220 + i * 300, 610), (380 + i * 300, 610)], a * (0.8 + 0.2 * math.sin(gt * 9 + i)), 5)
        _box(ctx, 690, F - 330, 230, 150, a, 3, 8)                          # monitor
        fl = 0.5 + 0.5 * math.sin(gt * 2.3)
        for j in range(4):
            _ln(ctx, [(715, F - 300 + j * 28), (715 + 60 + 110 * ((j * 37 + int(gt * 3)) % 5) / 5, F - 300 + j * 28)], a * (0.6 + 0.3 * fl), 2.2)
        _ln(ctx, [(805, F - 180), (805, F - 150)], a, 3)
        _ln(ctx, [(640, F - 150), (1000, F - 150)], a, 3.4)                 # desk
        _ln(ctx, [(660, F - 150), (660, F)], a); _ln(ctx, [(980, F - 150), (980, F)], a)
        _clock(ctx, 420, 760, 56, a, gt, 3.0)
        for i in range(6):                                                  # stacked papers
            _ln(ctx, [(880, F - 158 - i * 9), (960, F - 158 - i * 9)], a * 0.8, 2)
    elif name == "park":
        _circ(ctx, 860, 700, 70, a, 3, ACCENT)                              # sun
        for i in range(2):                                                  # drifting clouds
            cx = (300 + i * 420 + gt * 18) % 1300 - 110; cy = 720 + i * 70
            glow_stroke(ctx, lambda c, cx=cx, cy=cy: (c.new_sub_path(), c.arc(cx, cy, 34, math.pi, 0), c.arc(cx + 50, cy - 14, 44, math.pi, 0),
                                                      c.arc(cx + 104, cy, 32, math.pi, 0), c.close_path()), a * 0.8, 2.6, LINE)
        tx = 890; sw = math.sin(gt * 1.3) * 6                              # tree
        _ln(ctx, [(tx - 18, F), (tx - 12, F - 260), (tx + 12, F - 260), (tx + 18, F)], a, 3)
        glow_stroke(ctx, lambda c: (c.new_sub_path(), c.arc(tx + sw, F - 340, 100, 0, 2 * math.pi), c.new_sub_path(),
                                    c.arc(tx - 80 + sw, F - 290, 66, 0, 2 * math.pi), c.new_sub_path(), c.arc(tx + 80 + sw, F - 290, 66, 0, 2 * math.pi)), a, 3, LINE)
        _ln(ctx, [(420, F - 110), (660, F - 110)], a, 3.4); _ln(ctx, [(420, F - 170), (660, F - 170)], a, 3)   # bench
        _ln(ctx, [(440, F - 110), (440, F)], a); _ln(ctx, [(640, F - 110), (640, F)], a)
        for i in range(3):                                                  # birds
            bx = (gt * 90 + i * 140) % 1300 - 100; by = 860 + i * 30 + math.sin(gt * 3 + i) * 10; fl = math.sin(gt * 12 + i) * 10
            _ln(ctx, [(bx - 16, by - fl), (bx, by), (bx + 16, by - fl)], a, 2.4)
    elif name == "living":
        _ln(ctx, [(380, F - 60), (380, F - 200), (420, F - 200), (420, F - 130), (740, F - 130), (740, F - 200), (780, F - 200), (780, F - 60)], a, 3.4)
        _ln(ctx, [(370, F - 60), (790, F - 60)], a, 3.4); _ln(ctx, [(400, F - 60), (400, F)], a); _ln(ctx, [(760, F - 60), (760, F)], a)
        _ln(ctx, [(420, F - 200), (440, F - 290), (720, F - 290), (740, F - 200)], a, 3)
        _box(ctx, 610, 720, 320, 200, a, 3, 10)                             # tv
        fl = 0.55 + 0.45 * math.sin(gt * 7) * math.sin(gt * 3.1)
        ctx.save(); rrect(ctx, 620, 730, 300, 180, 8); ctx.set_source_rgba(0.6, 0.78, 1, 0.07 * a * 2 * fl); ctx.fill(); ctx.restore()
        _ln(ctx, [(900, F), (900, F - 330)], a, 3); _ln(ctx, [(850, F - 330), (950, F - 330), (930, F - 400), (870, F - 400)], a, 3, close=True)
        _box(ctx, 300, 740, 120, 150, a * 0.8, 2.6, 4); _box(ctx, 318, 758, 84, 114, a * 0.5, 2, 4)
    elif name == "street":
        xs = [(300, 330, 460), (480, 250, 600), (650, 380, 400), (840, 200, 520)]
        for bx, bw, bh in xs:
            _box(ctx, bx, F - bh, bw - 20, bh, a, 3, 4)
            for r in range(int(bh / 90)):
                for cc in range(int((bw - 40) / 60)):
                    on = ((r * 7 + cc * 3 + bx) % 5) != 0 and math.sin(gt * 0.8 + r + cc + bx) > -0.7
                    if on:
                        ctx.save(); ctx.rectangle(bx + 18 + cc * 60, F - bh + 24 + r * 90, 28, 38)
                        ctx.set_source_rgba(1, 0.86, 0.55, 0.22 * a); ctx.fill(); ctx.restore()
        cx = (gt * 260) % 1700 - 300                                         # car passing behind
        _ln(ctx, [(cx, F - 20), (cx, F - 60), (cx + 40, F - 100), (cx + 150, F - 100), (cx + 190, F - 60), (cx + 210, F - 60), (cx + 210, F - 20)], a * 1.2, 3, close=True)
        _circ(ctx, cx + 45, F - 18, 18, a * 1.2); _circ(ctx, cx + 170, F - 18, 18, a * 1.2)
    elif name == "bedroom":
        _window(ctx, 380, 690, 240, 260, a)
        _circ(ctx, 560, 750, 30, a, 3, ACCENT)
        for i in range(5):
            tw_ = 0.4 + 0.6 * abs(math.sin(gt * 2 + i * 1.7))
            _circ(ctx, 410 + i * 40, 800 + (i % 2) * 70, 3, a * tw_, 2)
        _ln(ctx, [(560, F - 90), (1000, F - 90), (1000, F - 250)], a, 3.4); _ln(ctx, [(560, F - 90), (560, F - 180)], a, 3.4)
        _box(ctx, 590, F - 150, 140, 60, a, 3, 20)                          # pillow
        _ln(ctx, [(580, F - 90), (580, F)], a); _ln(ctx, [(990, F - 90), (990, F)], a)
    elif name == "cafe":
        for i in range(3):
            _lamp(ctx, 380 + i * 250, 640 + (i % 2) * 40, a * 0.9, gt)
        _ln(ctx, [(330, F - 200), (1000, F - 200)], a, 3.4); _ln(ctx, [(330, F - 200), (330, F)], a, 3)
        for i in range(4):
            _box(ctx, 370 + i * 150, F - 250, 44, 50, a, 2.6, 4)
        _steam(ctx, 392, F - 262, a * 2, gt); _steam(ctx, 692, F - 262, a * 2, gt + 0.5)
    elif name == "bank":
        _ln(ctx, [(330, 860), (680, 680), (1030, 860), (330, 860)], a, 3.4)
        _ln(ctx, [(330, 890), (1030, 890)], a, 3)
        for i in range(5):
            x0 = 380 + i * 150
            _ln(ctx, [(x0, 900), (x0, F - 40)], a, 3); _ln(ctx, [(x0 + 50, 900), (x0 + 50, F - 40)], a, 3)
        _ln(ctx, [(330, F - 30), (1030, F - 30)], a, 3.4)
        _circ(ctx, 680, 790, 34, a, 3, ACCENT)
    elif name == "playground":
        sw = math.sin(gt * 2.2) * 0.45                                       # a swing that swings
        _ln(ctx, [(600, F), (650, 820), (900, 820), (950, F)], a, 3.4)
        for d in (-22, 22):
            _ln(ctx, [(775 + d, 820), (775 + d + math.sin(sw) * 330, 820 + math.cos(sw) * 330)], a, 2.4)
        sx, sy = 775 + math.sin(sw) * 330, 820 + math.cos(sw) * 330
        _ln(ctx, [(sx - 40, sy), (sx + 40, sy)], a, 4)
        _ln(ctx, [(330, F), (330, F - 300), (390, F - 300), (560, F)], a, 3)   # slide
        _ln(ctx, [(330, F - 300), (330, F - 340)], a, 3)
    elif name == "beach":
        _ln(ctx, [(0, 1080), (W, 1080)], a, 2.6)
        _circ(ctx, 700, 1040, 90, a, 3, ACCENT)
        ctx.save(); ctx.rectangle(0, 1081, W, 300); ctx.set_source_rgba(*BG, 1); ctx.fill(); ctx.restore()
        _ln(ctx, [(0, 1080), (W, 1080)], a, 2.6)
        for r in range(4):
            yy = 1130 + r * 55; ph = gt * (1.2 + r * 0.3)
            pts = [(x, yy + math.sin(x / 70 + ph) * 6) for x in range(330, W + 20, 30)]
            _ln(ctx, pts, a * (0.9 - r * 0.15), 2.4)
        _ln(ctx, [(940, F), (930, F - 200), (910, F - 380)], a, 3.4)        # palm
        for an in (-2.6, -2.0, -1.2, -0.5):
            sw = math.sin(gt * 1.5) * 0.08
            _ln(ctx, [(910, F - 380), (910 + math.cos(an + sw) * 130, F - 380 + math.sin(an + sw) * 60 + 50)], a, 3)


# ---------------------------------------------------------------- fx: things that move and happen
FX = ("rain", "fly", "float", "stack", "burst", "clock", "drain", "kite")


def fx(ctx, e, t, gt):
    k = e.get("kind"); at = e.get("at", 0.4); ic = e.get("icon", "coin")
    col = ACCENT if (ic == "coin" or e.get("gold")) else WHITE
    if k == "rain":                       # icons fall across the stage
        n = e.get("n", 14); d = e.get("dur", 1.8); x0, x1 = e.get("x0", 340), e.get("x1", 1010)
        for i in range(n):
            st = at + d * i / n; p = (t - st) / 0.9
            if p <= 0:
                continue
            x = x0 + (x1 - x0) * ((i * 0.618) % 1)
            y = 560 + min(1.0, p) ** 2 * (FLOOR - 600)
            land = clamp((p - 1) / 0.5)
            icon(ctx, ic, x, y - 30, 0.7, (1 - land * 0.7) * min(1, p * 4), col)
    elif k == "fly":                      # a stream of icons from one point to another
        n = e.get("n", 6); gap = e.get("gap", 0.14); d = e.get("dur", 0.7)
        (fx0, fy0), (tx, ty) = e.get("from", (300, 900)), e.get("to", (800, 900))
        for i in range(n):
            p = (t - at - i * gap) / d
            if p <= 0 or p >= 1.15:
                continue
            q = ease(min(1, p))
            x = fx0 + (tx - fx0) * q; y = fy0 + (ty - fy0) * q - math.sin(q * math.pi) * e.get("arc", 160)
            icon(ctx, ic, x, y, 0.62, min(1, p * 5) * (1 - clamp((p - 1) / 0.15)), col)
    elif k == "float":                    # hearts (or anything) rising and fading
        n = e.get("n", 5); x, y = e.get("x", 700), e.get("y", 1100)
        for i in range(n):
            p = (t - at - i * 0.28) / 1.6
            if 0 < p < 1:
                icon(ctx, ic, x + math.sin(p * 6 + i) * 40 + (i - n / 2) * 26, y - p * 360, 0.6 + 0.3 * p, math.sin(p * math.pi), ACCENT if ic == "heart" else col)
    elif k == "stack":                    # coins pile up into a growing column
        n = e.get("n", 10); d = e.get("dur", 1.6); x = e.get("x", 760); y = e.get("y", FLOOR - 10)
        for i in range(n):
            p = (t - at - d * i / n) / 0.25
            if p <= 0:
                continue
            yy = y - i * 22 - (1 - ease(min(1, p))) * 120
            glow_stroke(ctx, lambda c, yy=yy: (c.new_sub_path(), c.save(), c.translate(x, yy), c.scale(1, 0.32), c.arc(0, 0, 48, 0, 2 * math.pi), c.restore()),
                        min(1, p * 2), 3, ACCENT)
    elif k == "drain":                    # the opposite: a pile shrinks away
        n = e.get("n", 10); d = e.get("dur", 1.6); x = e.get("x", 760); y = e.get("y", FLOOR - 10)
        for i in range(n):
            p = (t - at - d * (n - 1 - i) / n) / 0.3
            a_ = 1 - clamp(p)
            if a_ <= 0:
                continue
            yy = y - i * 22 - clamp(p) * 60
            glow_stroke(ctx, lambda c, yy=yy: (c.new_sub_path(), c.save(), c.translate(x, yy), c.scale(1, 0.32), c.arc(0, 0, 48, 0, 2 * math.pi), c.restore()),
                        a_, 3, (0.55, 0.55, 0.58))
    elif k == "burst":                    # a sparkle when something good happens
        p = (t - at) / 0.7
        if 0 < p < 1:
            x, y = e.get("x", 540), e.get("y", 900)
            for i in range(12):
                an = i * math.pi / 6
                r0, r1 = 40 + p * 90, 70 + p * 150
                _ln(ctx, [(x + math.cos(an) * r0, y + math.sin(an) * r0), (x + math.cos(an) * r1, y + math.sin(an) * r1)], 1 - p, 3, ACCENT)
    elif k == "kite":                     # a kite dancing on the wind, string down to a hand
        a_ = ease((t - at) / 0.5)
        if a_ > 0:
            hx, hy = e.get("hand", (720, FLOOR - 170))
            rise = ease((t - at) / 1.4)
            kx = e.get("x", 820) + math.sin(gt * 1.7) * 40; ky = hy - rise * (hy - e.get("y", 640)) + math.sin(gt * 2.3) * 26
            tl = math.sin(gt * 2.0) * 0.25
            ctx.save(); ctx.translate(kx, ky); ctx.rotate(tl)
            glow_stroke(ctx, lambda c: (c.move_to(0, -70), c.line_to(48, 0), c.line_to(0, 90), c.line_to(-48, 0), c.close_path(),
                                        c.move_to(0, -70), c.line_to(0, 90), c.move_to(-48, 0), c.line_to(48, 0)), a_, 3.4, ACCENT)
            for i in range(4):
                bx = math.sin(gt * 4 + i) * 16; by = 90 + 34 * (i + 1)
                glow_stroke(ctx, lambda c, bx=bx, by=by: (c.move_to(bx - 10, by - 6), c.line_to(bx + 10, by + 6), c.move_to(bx + 10, by - 6), c.line_to(bx - 10, by + 6)), a_, 2.4, ACCENT)
            ctx.restore()
            glow_stroke(ctx, lambda c: (c.move_to(hx, hy), c.curve_to(hx + 60, hy - 200, kx - 40, ky + 260, kx, ky + 40)), a_ * 0.7, 1.6, WHITE)
    elif k == "clock":                    # time flying by: hands spin
        a_ = ease((t - at) / 0.3)
        if a_ > 0:
            _clock(ctx, e.get("x", 540), e.get("y", 900), e.get("r", 90), a_ * 2.2, (t - at) * e.get("speed", 6.0), 1.0)


# ---------------------------------------------------------------- sound effects (engine/sfx.py)
# ---------------------------------------------------------------- overlays (owner refs 2026-12-02)
def score(ctx, sc, t, gt):
    """A running scoreboard under two (or three) figures: values roll from the previous number, the leader glows gold,
    the others dim. Lead changes are the retention engine of the reference comparison shorts.
    "score": {"items": [{"x": 420, "label": "HOME EQUITY", "from": 99000, "to": 141000}, {...}], "prefix": "$",
              "suffix": "", "at": 0.2, "dur": 1.6, "win": "high"|"low", "y": 1560}"""
    items = sc.get("items", [])
    if not items:
        return
    at = sc.get("at", 0.2); d = sc.get("dur", 1.6)
    p = ease_out((t - at) / d)
    vals = [it.get("from", it["to"]) + (it["to"] - it.get("from", it["to"])) * p for it in items]
    best = (min if sc.get("win") == "low" else max)(vals)
    lead = [abs(v - best) < 1e-6 and sum(1 for w in vals if abs(w - best) < 1e-6) == 1 for v in vals]
    y = min(sc.get("y", SCORE_Y), SCORE_Y)
    for it, v, ld in zip(items, vals, lead):
        x = min(it.get("x", 540), SAFE["col_x"] - 120)
        col = ACCENT if ld else SOFT
        label(ctx, it.get("label", ""), x, y - 80, 27, 1.0, col, track=0.14)
        txt = fmt_num(v, sc.get("prefix", ""), sc.get("suffix", ""))
        if ld:
            g = cairo.RadialGradient(x, y - 26, 4, x, y - 26, 200)
            g.add_color_stop_rgba(0, ACCENT[0], ACCENT[1], ACCENT[2], 0.20 + 0.05 * math.sin(gt * 4))
            g.add_color_stop_rgba(1, ACCENT[0], ACCENT[1], ACCENT[2], 0)
            ctx.set_source(g); ctx.arc(x, y - 26, 200, 0, 2 * math.pi); ctx.fill()
            display(ctx, "*" + txt + "*", x, y, 84, 1.0, maxw=400)
        else:
            display(ctx, txt, x, y, 76, 0.6, maxw=400, glow=False)


def lead_flip(sc):
    """True if the leader at the start of the scene is not the leader at the end."""
    items = sc.get("items", [])
    if len(items) < 2:
        return False
    pick = (min if sc.get("win") == "low" else max)
    a = [it.get("from", it["to"]) for it in items]; b = [it["to"] for it in items]
    return a.index(pick(a)) != b.index(pick(b)) and len(set(a)) > 1


def tick(ctx, tk, t):
    """time-progress chip top right: YEAR 3 -> 5, MONTH 07, DAY 685 (references: a running clock keeps people
    watching to the end). "tick": {"label": "YEAR", "from": 3, "to": 5, "at": 0.1, "dur": 0.8, "pad": 0}"""
    at = tk.get("at", 0.1); d = tk.get("dur", 0.8)
    p = ease_out((t - at) / d)
    v = tk.get("from", tk["to"]) + (tk["to"] - tk.get("from", tk["to"])) * p
    n = str(int(round(v))).zfill(tk.get("pad", 0))
    x, y = min(tk.get("x", 905), 905), max(tk.get("y", 236), 236)
    label(ctx, tk.get("label", "YEAR"), x, y, 24, 0.9, SOFT)
    display(ctx, n, x, y + 66, 64, 1.0, maxw=220)


def follow(ctx, at, t, gt):
    """our own end tap: a FOLLOW pill gets tapped and turns gold (references end on a follow/subscribe beat)."""
    p = ease((t - at) / 0.35)
    if p <= 0:
        return
    tap = clamp((t - at - 0.55) / 0.25)
    x, y, w, h = TEXT_CX, FOLLOW_Y, 470, 84
    col = ACCENT_INK if tap >= 1 else WHITE               # the Studio's orange button once tapped
    sc = 1.0 - 0.06 * math.sin(math.pi * tap)
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc); ctx.translate(-x, -y)
    ios_card(ctx, lambda c: rrect(c, x - w / 2, y - h / 2, w, h, 24), p, ACCENT if tap >= 1 else CARD_2, hair=tap < 1)
    label(ctx, ("FOLLOWING" if tap >= 1 else "FOLLOW") + " GRANDPA", x, y + 11, 30, p, col, track=0.16)
    ctx.restore()
    if 0 < tap < 1 or (t - at - 0.8) < 0.3:     # the finger: a small glowing tap ring
        r = 18 + 40 * tap
        ctx.save(); ctx.new_sub_path(); ctx.arc(x + 150, y + 10, r, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 0.5 * p * (1 - tap * 0.8)); ctx.set_line_width(3); ctx.stroke(); ctx.restore()


def overlays(ctx, scene, t, dur, gt):
    if scene.get("score"):
        score(ctx, scene["score"], t, gt)
    if scene.get("tick"):
        tick(ctx, scene["tick"], t)
    if scene.get("follow"):
        follow(ctx, scene.get("follow_at", max(0.3, dur - 1.6)), t, gt)


def overlay_sfx(scene, dur):
    ev = []
    sc = scene.get("score")
    if sc:
        at = sc.get("at", 0.2); d = sc.get("dur", 1.6)
        for i in range(int(d * 0.7 / 0.11)):
            ev.append((at + i * 0.11, "tick", 0.08))
        if lead_flip(sc):
            ev.append((at + d * 0.6, "swish", 0.30)); ev.append((at + d * 0.75, "ding", 0.36))
    if scene.get("tick"):
        ev.append((scene["tick"].get("at", 0.1), "tick", 0.22))
    if scene.get("follow"):
        ev.append((scene.get("follow_at", max(0.3, dur - 1.6)) + 0.6, "pop", 0.30))
    return ev


def sfx_events(scene, dur, first=False):
    """(time, name, gain) for one mono scene: every visible event gets its sound."""
    ev = []
    if scene.get("hook"):
        ev.append((0.02, "boom", 0.55))
    elif not first:
        ev.append((0.0, "swish", 0.22))
    if scene.get("place") in ("park", "beach", "playground"):
        ev.append((0.25, "birds", 0.13))
    if scene.get("place") == "street":
        ev.append((0.4, "whoosh", 0.12))
    for c in scene.get("cards", []):
        at = c.get("at", 0.3)
        ev.append((at + 0.05, "pop", 0.30))
        if c.get("badge") == "check":
            ev.append((at + 0.40, "ding", 0.34))
        elif c.get("badge") == "x":
            ev.append((at + 0.40, "buzz", 0.30))
    for c in scene.get("counters", []):
        at = c.get("at", 0.3); d = c.get("dur", 1.4); n = int(d * 0.8 / 0.09)
        for i in range(n):
            ev.append((at + i * 0.09, "tick", 0.10 * (1 - i / max(1, n)) + 0.04))
        money = c.get("prefix") == "$" or "$" in str(c.get("suffix", ""))
        ev.append((at + d * 0.85, "cash" if money else ("ding" if c.get("accent") else "pop"), 0.42 if money else 0.28))
    if scene.get("chart"):
        ch = scene["chart"]; ev.append((ch.get("at", 0.3), "rise", 0.2))
        if ch.get("prefix") == "$":
            ev.append((ch.get("at", 0.3) + ch.get("dur", 2.6), "cash", 0.38))
    g = scene.get("grid")
    if g:
        for r, row in enumerate(g.get("rows", [])):
            for i in range(7):
                if (row.get("fill") or [0] * 7)[i]:
                    ev.append((g.get("at", 0.3) + r * 0.35 + 0.1 + i * 0.08, "tick", 0.16))
    for e in scene.get("fx", []):
        k = e.get("kind"); at = e.get("at", 0.4); coin = e.get("icon", "coin") == "coin"
        if k == "rain":
            n = e.get("n", 14); d = e.get("dur", 1.8)
            for i in range(0, n, 2):
                ev.append((at + d * i / n + 0.9, "coin" if coin else "pop", 0.16))
        elif k == "fly":
            for i in range(e.get("n", 6)):
                ev.append((at + i * e.get("gap", 0.14) + e.get("dur", 0.7), "coin" if coin else "pop", 0.18))
        elif k == "float":
            ev.append((at, "heart" if e.get("icon") == "heart" else "sparkle", 0.35))
        elif k == "stack":
            n = e.get("n", 10)
            for i in range(n):
                ev.append((at + e.get("dur", 1.6) * i / n + 0.2, "coin", 0.14))
        elif k == "drain":
            ev.append((at, "whoosh", 0.22))
        elif k == "kite":
            ev.append((at, "whoosh", 0.20))
        elif k == "burst":
            ev.append((at, "sparkle", 0.36))
        elif k == "clock":
            for i in range(int(e.get("dur", 2.0) / 0.5)):
                ev.append((at + i * 0.5, "tick", 0.16))
    for f, act in zip(scene.get("figures", []), acts_for(scene, scene.get("figures", []))):
        at = f.get("at", 0.0)
        if act == "phone":
            ev.append((at + 0.3, "phone", 0.26))
        elif act == "work":
            ev.append((at + 0.2, "typing", 0.22))
        elif act in ("cheer", "jump", "dance"):
            ev.append((at + 0.3, "sparkle", 0.24))
        elif act == "run":
            ev.append((at + 0.1, "whoosh", 0.18))
        if "to" in f and "from" in f:
            ev.append((f.get("move_at", at), "step", 0.22))
    if scene.get("say"):
        ev.append((scene.get("say_at", 0.3), "pop", 0.14))
    ev += overlay_sfx(scene, dur)
    if scene.get("slogan"):
        ev.append((scene.get("slogan_at", 1.2), "chime", 0.40))
    for s in scene.get("sfx", []):
        ev.append((float(s[1]) if len(s) > 1 else 0.2, s[0], float(s[2]) if len(s) > 2 else 0.35))
    return [(t, n, g_) for t, n, g_ in ev if t < dur]



def fig_x(f, t):
    """a figure can walk/run across the stage: from -> to."""
    if "from" in f and "to" in f:
        mt = f.get("move_at", f.get("at", 0.0)); md = f.get("move_dur", 1.6)
        return f["from"] + (f["to"] - f["from"]) * ease((t - mt) / md), (mt <= t <= mt + md)
    return f.get("x", 540), False


def title_y(scene, default=262):
    """top headline baseline: never under the platform's top bar; below the YEAR chip column when it is there."""
    return max(SAFE["top"] + 72, min(scene.get("title_y", default), 330))


def title_w(scene):
    return 720 if scene.get("tick") else 980


def title_cx(scene):
    return 455 if scene.get("tick") else W / 2


def slogan_a(scene, t):
    return ease((t - scene.get("slogan_at", 1.2)) / 0.5) if scene.get("slogan") else 0.0


def slogan_y(scene):
    n = len(scene.get("slogan") or [])
    last = (FOLLOW_Y - 74) if scene.get("follow") else CAPTION_Y + 40
    return last - (n - 1) * 70


def draw(ctx, scene, t, dur, style, gt):
    paint_bg(ctx, gt)
    # owner 2026-12-01 (viewer data: people leave at the scene changes): no near-black frame between scenes, the
    # stage stays lit and the new scene is readable within 0.2 s
    fade_in = 1.0 if scene.get("hook") else 0.55 + 0.45 * ease(t / 0.2)
    figs = scene.get("figures", [])
    # slow camera push on every scene: the picture never stands still (owner 22:22: "sok cselekvés")
    z = 1.0 + scene.get("push", 0.045) * ease(t / max(1.0, dur))
    ctx.save(); ctx.translate(0, -LIFT); ctx.translate(W / 2, FLOOR - 300); ctx.scale(z, z); ctx.translate(-W / 2, -(FLOOR - 300))
    busy = scene.get("grid") or scene.get("chart") or scene.get("counters")
    place(ctx, scene_place(scene), fade_in * (0.5 if busy else 1.0), gt)
    for f in figs:
        if f.get("spot", True):
            spotlight(ctx, fig_x(f, t)[0], (1.0 if scene.get("hook") and f.get("at", 0) <= 0.1 else ease((t - f.get("at", 0)) / 0.4)) * (0.45 if f.get("dim") else 1.0) * fade_in)
    floor_line(ctx, fade_in)
    g = scene.get("grid")
    if g:
        grid(ctx, g, t, gt)
    ch = scene.get("chart")
    if ch:
        chart(ctx, ch, t, gt)
    for c in scene.get("cards", []):
        card(ctx, c, t, gt)
    for e in scene.get("fx", []):
        if e.get("kind") != "float":
            fx(ctx, e, t, gt)
    acts = acts_for(scene, figs)
    for i, f in enumerate(figs):
        fa = 1.0 if scene.get("hook") and f.get("at", 0) <= 0.1 else ease((t - f.get("at", 0)) / 0.4) * fade_in
        x, moving = fig_x(f, t)
        dx, stepping = entrance(f, t, i, scene.get("hook"))
        x += dx
        act = acts[i]
        if (moving or stepping) and act not in ("run", "dance", "jump"):
            act = "walk"
        pawn(ctx, x, f.get("scale", 1.3), fa, f.get("who", "pawn"), act, gt, f.get("dim", False), f.get("face"))
        if f.get("label"):        # the end lines take the space under the floor: labels make room
            label(ctx, f["label"], x, FLOOR + 72, 33, fa * (1 - slogan_a(scene, t)), ACCENT if f.get("hero") else SOFT)
    for e in scene.get("fx", []):
        if e.get("kind") == "float":
            fx(ctx, e, t, gt)
    # owner 2026-11-30 21:27: Grandpa is the wise guide in EVERY scene: he stands in the corner and explains
    if scene.get("guide", True) and not any(f.get("who") == "grandpa" for f in figs):
        ga = 1.0 if scene.get("hook") else 0.55 + 0.45 * ease(t / 0.2)
        spotlight(ctx, 140, 0.7 * ga, 30, 130)
        pawn(ctx, 140, 1.1, ga, "grandpa", "point", gt)
        label(ctx, "GRANDPA", 140, FLOOR + 72, 30, ga * (1 - slogan_a(scene, t)), ACCENT)
        if scene.get("say"):
            say_bubble(ctx, scene["say"], 40, FLOOR - 345, ease((t - scene.get("say_at", 0.3)) / 0.35) * ga)
    ctx.restore()
    for c in scene.get("counters", []):
        if scene.get("hook"):
            c = dict(c, _hook=True)
        counter(ctx, c, t)
    overlays(ctx, scene, t, dur, gt)
    low = 66 if scene.get("score") else 0      # the scoreboard sits where the caption was: caption one line lower
    if scene.get("title"):
        ta = 1.0 if scene.get("hook") else ease((t - scene.get("title_at", 0.0)) / 0.25)
        y = title_y(scene)
        for i, ln in enumerate(scene["title"]):
            display(ctx, ln, title_cx(scene), y + i * 100 + (1 - ta) * 16, 92, ta, maxw=title_w(scene))
    if scene.get("caption"):
        ca = ease((t - scene.get("caption_at", 0.8)) / 0.45)
        if ca > 0:
            display(ctx, scene["caption"], TEXT_CX, CAPTION_Y + low + (1 - ca) * 14, 62, ca, maxw=TEXT_W)
    if scene.get("slogan"):
        sa = ease((t - scene.get("slogan_at", 1.2)) / 0.5)
        if sa > 0:
            for i, ln in enumerate(scene["slogan"]):
                display(ctx, ln, TEXT_CX, slogan_y(scene) + i * 70, 60, sa, maxw=TEXT_W)
    if scene.get("note"):
        note(ctx, scene["note"], 0.85 * fade_in)
    if not scene.get("hook"):
        d = max(0.0, (t - (dur - 0.22)) / 0.22)
        if d > 0:
            ctx.set_source_rgba(0, 0, 0, clamp(d) * 0.3); ctx.paint()


def validate(script, errs):
    for k, s in enumerate(script.get("scenes", [])):
        if s.get("type") != "mono":
            continue
        p = "scene %d: " % k
        for f in s.get("figures", []):
            if f.get("who", "pawn") not in ("pawn", "grandpa", "child"): errs.append(p + "mono figure who: pawn, grandpa, child")
            if f.get("act", "idle") not in ACTS: errs.append(p + "mono figure act")
            if len(f.get("label", "")) > 18: errs.append(p + "mono label max 18 chars")
            if s.get("guide", True) and f.get("who") != "grandpa" and f.get("x", 540) < 330: errs.append(p + "mono figures x >= 300 (Grandpa the guide stands bottom-left)")
        if len(s.get("say", "")) > 60: errs.append(p + "say max 60 chars")
        if s.get("place") and s["place"] not in PLACES: errs.append(p + "mono place, one of " + ", ".join(PLACES))
        for e in s.get("fx", []):
            if e.get("kind") not in FX: errs.append(p + "mono fx kind, one of " + ", ".join(FX))
            if e.get("icon", "coin") not in ICONS: errs.append(p + "mono fx icon, one of " + ", ".join(ICONS))
        for f in s.get("figures", []):
            if s.get("guide", True) and f.get("who") != "grandpa" and min(f.get("from", 540), f.get("to", 540)) < 330: errs.append(p + "mono walking figure must stay at x >= 330")
        for x in s.get("sfx", []):
            import sfx as _S
            if x[0] not in _S.NAMES: errs.append(p + "sfx name, one of " + ", ".join(_S.NAMES))
        for c in s.get("cards", []):
            if c.get("icon") not in ICONS: errs.append(p + "mono icon, one of " + ", ".join(ICONS))
        for c in s.get("counters", []):
            if "to" not in c: errs.append(p + "counter needs to")
        if s.get("chart") and not s["chart"].get("lines"): errs.append(p + "chart needs lines")
    validate_overlays(script, errs, "mono")


def validate_overlays(script, errs, typ):
    for k, s in enumerate(script.get("scenes", [])):
        if s.get("type") != typ:
            continue
        p = "scene %d: " % k
        sc = s.get("score")
        if sc is not None:
            if not 2 <= len(sc.get("items", [])) <= 3: errs.append(p + "score needs 2-3 items")
            for it in sc.get("items", []):
                if "to" not in it: errs.append(p + "score item needs to")
                if len(it.get("label", "")) > 16: errs.append(p + "score label max 16 chars")
            if s.get("caption") and s.get("slogan"): errs.append(p + "score + caption + slogan do not fit together")
        if s.get("tick") is not None and "to" not in s["tick"]: errs.append(p + "tick needs to")
