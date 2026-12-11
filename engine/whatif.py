"""WHAT IF format (owner 2026-12-11): second-person "What if you ...?" thought experiments, told by Grandpa.

Studied from the Ifverse channel (60k subs, 9.4M views / 28 days, top video 4.8M): one simple numeric premise
("10x faster", "500 IQ"), told to YOU in present tense, the power first feels great (everyday -> bigger and bigger),
then a hidden cost, a turn that costs a person, a quotable refrain, and a cliffhanger for the next video.
Our own version, in our own look: TimeGlass purple-night / sunset sky, white line-art places, YOU = the ember-gold
pawn (legend.hero), others white pawns with faces, Grandpa in his rocking chair opens, interrupts and closes.
Every premise is about TIME or MONEY (the future TimeGlass app), and ends on one felt calculation + the slogan.

Two shapes from one script:
  python whatif.py script.json out.mp4 --long     1920x1080 (YouTube long video, 4-9 min)
  python whatif.py script.json out.mp4            1080x1920 (Shorts/TikTok/Reels, scenes with "short": false skipped,
                                                   "short_narration" replaces the narration)
  --thumb out.png                                 1280x720 thumbnail from script["thumb"]

Script {"title": "What If You Could See Your Hours Left?", "format": "whatif",
        "thumb": {"text": ["HOURS", "*LEFT.*"], "tag": "412,000"},
        "scenes": [ scene, ... ]}
Scene  {"narration": "...", "short_narration": "...", "short": true, "hl": ["hours"],
        "sky": "night" | "dusk" | "dark" | "warm" | "red",            mood of the sky (warm = happy memory, bright)
        "place": "street" | "kitchen" | "office" | "park" | "living" | "bedroom" | "cafe" | "bank" | "playground" | "beach",
        "figures": [{"who": "you" | "pawn" | "child" | "grandpa_chair" | "kid_floor" | "old",
                     "x": 0.5 (0..1 of the frame width), "act": "idle|walk|run|phone|work|cheer|slump|point|talk|wave|dance|jump",
                     "face": "happy|sad|cry|shock|worried|tired|proud|confused|angry", "s": 1.0,
                     "from": 0.2, "to": 0.6, "move_at": 0, "move_dur": 1.5,
                     "tag": {"from": 412000, "to": 411990, "suffix": "", "col": "gold|red|white", "at": 0, "dur": 2}}],
        "big": {"text": "45 *DAYS*", "sub": "EVERY YEAR", "at": 0.3, "y": 0.3},        huge word(s), *gold*
        "counter": {"from": 0, "to": 345000, "prefix": "$", "label": "AFTER 30 YEARS", "at": 0.3, "dur": 2, "col": "gold"},
        "bars": [["SLEEP", 8], ["WORK", 9], ["PHONE", 3, "red"], ["LIFE", 4, "gold"]],    a day split into hours
        "props": [{"prop": "clock", "x": 0.8, "s": 1, "at": 0.3, "anim": "pop", "accent": false}],   legend.PROPS
        "icons": [{"icon": "phone", "x": 0.7, "y": 0.4, "s": 1.6, "at": 0.3, "col": "red"}],         mono.ICONS
        "stamp": "THE TWIST.",  "slogan": true, "note": "EXAMPLE: 7% A YEAR. NOT PROMISED.", "shake": true,
        "sfx": [[0.4, "boom", 0.4]], "min": 2.0}
"""
import json
import math
import os
import re
import subprocess
import sys
import tempfile

import cairo
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mono as M          # noqa: E402
import legend as L        # noqa: E402
import sfx as SFX         # noqa: E402
import toon as TOON       # noqa: E402

TYPES = ("whatif",)
TOON_KINDS = ("you", "you_old", "pawn", "dad", "mom", "child", "girl", "old", "teen")
INDOOR = ("bedroom", "kitchen", "living", "office", "cafe", "bank")
TOON_ON = True             # owner 2026-12-11: real animated people (engine/toon.py); script "toon": false = old pawns
FPS = 30
GOLD = (1.0, 0.80, 0.38)
GOLD_HI = (1.0, 0.88, 0.55)
RED = (1.0, 0.32, 0.30)
WHITE = (0.97, 0.97, 0.96)
SOFT = (0.70, 0.68, 0.78)
SKIES = {   # top, middle, horizon  (TimeGlass palette: purple night, purple-orange-gold sunset)
    "night": ((0.035, 0.03, 0.10), (0.11, 0.07, 0.24), (0.30, 0.15, 0.36)),
    "dusk": ((0.07, 0.04, 0.17), (0.38, 0.14, 0.36), (0.98, 0.52, 0.26)),
    "warm": ((0.24, 0.12, 0.34), (0.86, 0.44, 0.36), (1.00, 0.78, 0.44)),
    "dark": ((0.012, 0.012, 0.02), (0.035, 0.035, 0.06), (0.09, 0.08, 0.13)),
    "red": ((0.03, 0.01, 0.03), (0.16, 0.03, 0.06), (0.42, 0.08, 0.10)),
}
DISPLAY, LABEL = M.DISPLAY, M.LABEL


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


ease, ease_out, back = M.ease, M.ease_out, M.back


class Frame:
    """the output shape: long 16:9 or vertical 9:16. The mono stage (1080 wide, floor 1380) is mapped into it."""
    def __init__(self, long):
        self.long = long
        if long:
            self.W, self.H = 1920, 1080
            self.k = 0.82                      # stage scale
            self.floor = 900                   # where the stage floor lands on screen
        else:
            self.W, self.H = 1080, 1920
            self.k = 1.22
            self.floor = 1330                  # mono.LIFT: clear of the Shorts bottom band
        self.tx = self.W / 2 - 540 * self.k
        self.ty = self.floor - M.FLOOR * self.k

    def lx(self, fx):
        """frame fraction -> stage x"""
        return (fx * self.W - self.tx) / self.k

    def sx(self, fx):
        return fx * self.W


F = Frame(True)


# ---------------------------------------------------------------- text
def text(ctx, line, cx, y, size, a=1.0, col=WHITE, maxw=None, font=DISPLAY, glow=True, acc=GOLD, anchor="c"):
    """Poppins line; *word* drawn in gold. Returns the width."""
    if a <= 0 or not line:
        return 0
    parts = [(seg, i % 2 == 1) for i, seg in enumerate(line.split("*")) if seg]
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); ctx.set_font_size(size)
    tw = sum(ctx.text_extents(s).x_advance for s, _ in parts)
    maxw = maxw or F.W * 0.86
    if tw > maxw:
        size *= maxw / tw; ctx.set_font_size(size); tw = maxw
    x = cx - tw / 2 if anchor == "c" else cx
    for seg, ac in parts:
        c = acc if ac else col
        ctx.move_to(x, y); ctx.text_path(seg)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_source_rgba(0, 0, 0, 0.55 * a); ctx.set_line_width(size * 0.14); ctx.stroke_preserve()
        if glow:
            ctx.set_source_rgba(c[0], c[1], c[2], 0.12 * a); ctx.set_line_width(size * 0.30); ctx.stroke_preserve()
        ctx.set_source_rgba(c[0], c[1], c[2], a); ctx.fill()
        x += ctx.text_extents(seg).x_advance
    return tw


def small(ctx, line, cx, y, size, a=1.0, col=SOFT, track=0.18):
    if a <= 0:
        return
    ctx.select_font_face(LABEL, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    chars = list(line)
    ws = [ctx.text_extents(ch).x_advance for ch in chars]
    tw = sum(ws) + track * size * (len(chars) - 1)
    x = cx - tw / 2
    ctx.set_source_rgba(col[0], col[1], col[2], a)
    for ch, w in zip(chars, ws):
        ctx.move_to(x, y); ctx.show_text(ch); x += w + track * size


def _norm(w):
    return re.sub(r"[^a-z0-9$%]", "", w.lower())


def _chunks(txt, maxn):
    out, cur = [], []
    for w in txt.split():
        cur.append(w)
        n = sum(len(x) for x in cur) + len(cur) - 1
        if len(cur) >= 4 or n >= maxn or re.search(r"[.,!?;:—]$", w):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def captions(ctx, scene, t, dur, voice_dur):
    """word-group captions that follow the voice (2-4 words), keywords gold, the newest word pops."""
    txt = (scene.get("_say") or "").strip()
    if not txt:
        return
    hl = {_norm(x) for x in scene.get("hl", [])}
    ch = _chunks(txt, 22 if F.long else 15)
    wts = [sum(len(w) for w in c) + 3 for c in ch]
    t0, t1 = 0.12, max(0.6, voice_dur + 0.05)
    tot = float(sum(wts)); acc = 0.0; k = 0; ks = t0
    for i, w in enumerate(wts):
        st = t0 + (t1 - t0) * acc / tot
        if t >= st:
            k, ks = i, st
        acc += w
    words = ch[k]
    line = " ".join(("*" + w.upper() + "*") if _norm(w) in hl else w.upper() for w in words)
    a = ease((t - ks) / 0.08) if k > 0 or t > 0.05 else 1.0
    pop = 1.0 + 0.10 * (1 - ease_out((t - ks) / 0.18))
    if F.long:
        cx, y, size = F.W / 2, F.H - 92, 66
    else:
        cx, y, size = 515, 330, 92
    ctx.save(); ctx.translate(cx, y); ctx.scale(pop, pop); ctx.translate(-cx, -y)
    text(ctx, line, cx, y, size, a, maxw=(F.W * 0.80 if F.long else 850))
    ctx.restore()


# ---------------------------------------------------------------- sky + stage
_SKY = {}


def sky_surface(name):
    key = (name, F.W, F.H)
    if key in _SKY:
        return _SKY[key]
    top, mid, hor = SKIES.get(name, SKIES["night"])
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, F.W, F.H)
    c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, F.floor)
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(0.62, *mid); g.add_color_stop_rgb(1, *hor)
    c.set_source(g); c.paint()
    # ground: dark, with a faint warm reflection of the horizon
    g = cairo.LinearGradient(0, F.floor, 0, F.H)
    g.add_color_stop_rgb(0, hor[0] * 0.30, hor[1] * 0.26, hor[2] * 0.30)
    g.add_color_stop_rgb(1, 0.015, 0.012, 0.025)
    c.rectangle(0, F.floor, F.W, F.H - F.floor); c.set_source(g); c.fill()
    rng = np.random.default_rng(7)
    if name in ("night", "dusk", "dark", "red"):
        n = 220 if F.long else 180
        for _ in range(n):
            x, y = rng.uniform(0, F.W), rng.uniform(0, F.floor * 0.75) ** 1.0
            r = rng.uniform(0.6, 2.0)
            c.arc(x, y, r, 0, 2 * math.pi)
            c.set_source_rgba(1, 0.97, 0.92, rng.uniform(0.15, 0.7) * (1 - y / F.floor)); c.fill()
    # far skyline silhouette (our own: simple blocks + windows) sitting on the horizon
    x = -20
    while x < F.W + 40:
        w = rng.uniform(60, 150) * (1.0 if F.long else 0.8)
        h = rng.uniform(60, 230) * F.k
        c.rectangle(x, F.floor - h, w - 6, h)
        c.set_source_rgba(top[0] * 0.6, top[1] * 0.6, top[2] * 0.7, 0.85); c.fill()
        if name != "warm":
            for _ in range(int(h / 30)):
                if rng.uniform() < 0.45:
                    c.rectangle(x + rng.uniform(8, w - 22), F.floor - rng.uniform(14, h - 10), 6, 9)
                    c.set_source_rgba(1, 0.78, 0.42, 0.35); c.fill()
        x += w
    # vignette
    g = cairo.RadialGradient(F.W / 2, F.H * 0.48, min(F.W, F.H) * 0.3, F.W / 2, F.H * 0.48, max(F.W, F.H) * 0.78)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.62)
    c.set_source(g); c.paint()
    _SKY[key] = s
    return s


def moon(ctx, sky, gt):
    if sky not in ("night", "dusk"):
        return
    x, y = (F.W * 0.84, F.H * 0.17) if F.long else (F.W * 0.82, 560)
    r = 46 if F.long else 54
    g = cairo.RadialGradient(x, y, r * 0.6, x, y, r * 3.2)
    g.add_color_stop_rgba(0, 1, 0.92, 0.75, 0.22); g.add_color_stop_rgba(1, 1, 0.92, 0.75, 0)
    ctx.set_source(g); ctx.arc(x, y, r * 3.2, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(1, 0.95, 0.84, 0.95); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_surface(sky_surface(sky), 0, 0)      # crescent: the sky bites the moon
    ctx.arc(x + r * 0.42, y - r * 0.18, r * 0.9, 0, 2 * math.pi); ctx.fill()


def drift(ctx, sky, gt):
    """slow floating dust / embers: the picture never stands still."""
    n = 26
    for i in range(n):
        ph = (i * 0.618) % 1
        x = (ph * F.W + gt * (10 + 14 * ((i * 0.37) % 1))) % F.W
        y = F.floor - ((gt * (16 + 20 * ((i * 0.73) % 1)) + ph * F.floor) % (F.floor * 0.9))
        a = 0.16 + 0.14 * math.sin(gt * 1.3 + i)
        col = (1, 0.78, 0.45) if sky in ("dusk", "warm") else (0.85, 0.82, 1.0)
        ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.arc(x, y, 2.2, 0, 2 * math.pi); ctx.fill()


# ---------------------------------------------------------------- figures
def fig_x(f, t):
    if "from" in f and "to" in f:
        p = ease((t - f.get("move_at", 0.0)) / f.get("move_dur", 1.5))
        return F.lx(f["from"] + (f["to"] - f["from"]) * p), 0 < p < 1
    return F.lx(f.get("x", 0.5)), False


def tag(ctx, tg, x, t, s, who, head_top=None):
    """the glowing number above a head (stage coordinates)."""
    at = tg.get("at", 0.0)
    a = ease((t - at) / 0.3) if at > 0 else 1.0
    if a <= 0:
        return
    p = ease_out((t - at) / tg.get("dur", 2.0))
    v0 = tg.get("from", tg.get("to", 0)); v = v0 + (tg.get("to", v0) - v0) * p
    txt = tg.get("text") or (tg.get("prefix", "") + f"{int(round(v)):,}" + tg.get("suffix", ""))
    col = {"gold": GOLD, "red": RED, "white": WHITE}.get(tg.get("col", "gold"), GOLD)
    head = head_top if head_top is not None else M.FLOOR - (330 if who != "child" else 250) * s
    y = head - (40 if head_top is not None else 70) * s + math.sin(t * 2.4 + x) * 5
    size = tg.get("size", 52) * max(0.8, s)
    ctx.select_font_face(DISPLAY); ctx.set_font_size(size)
    tw = ctx.text_extents(txt).x_advance
    # pill
    ctx.save()
    M.rrect(ctx, x - tw / 2 - 22, y - size * 0.92, tw + 44, size * 1.22, size * 0.32)
    ctx.set_source_rgba(0.02, 0.02, 0.05, 0.62 * a); ctx.fill_preserve()
    ctx.set_source_rgba(col[0], col[1], col[2], 0.85 * a); ctx.set_line_width(3); ctx.stroke()
    g = cairo.RadialGradient(x, y - size * 0.3, 4, x, y - size * 0.3, tw)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], 0.22 * a); g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    ctx.set_source(g); ctx.arc(x, y - size * 0.3, tw, 0, 2 * math.pi); ctx.fill()
    ctx.move_to(x - tw / 2, y); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.show_text(txt)
    if tg.get("label"):
        ctx.select_font_face(LABEL, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(22 * max(0.8, s))
        lw = ctx.text_extents(tg["label"]).x_advance
        ctx.move_to(x - lw / 2, y - size * 1.12); ctx.set_source_rgba(1, 1, 1, 0.75 * a); ctx.show_text(tg["label"])
    ctx.restore()


def you(ctx, x, s, a, act, gt, face=None):
    """YOU: the ember-gold pawn (legend.hero) with a dark line-art face, so the viewer reads every feeling."""
    ctx.push_group()
    hx, hy = M.pawn(ctx, x, s, 1.0, "pawn", act, gt, face_kind="none")
    pat = ctx.pop_group()
    g = cairo.LinearGradient(0, M.FLOOR - 300 * s, 0, M.FLOOR)
    g.add_color_stop_rgba(0, L.EMBER_HI[0], L.EMBER_HI[1], L.EMBER_HI[2], a)
    g.add_color_stop_rgba(1, L.EMBER[0], L.EMBER[1] * 0.85, L.EMBER[2], a)
    ctx.set_source(g); ctx.mask(pat)
    ctx.save(); ctx.translate(x, M.FLOOR); ctx.scale(1, 0.16)
    r = cairo.RadialGradient(0, 0, 4, 0, 0, 170 * s)
    r.add_color_stop_rgba(0, L.EMBER[0], L.EMBER[1], L.EMBER[2], 0.30 * a); r.add_color_stop_rgba(1, L.EMBER[0], L.EMBER[1], L.EMBER[2], 0)
    ctx.set_source(r); ctx.arc(0, 0, 170 * s, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    fk = face or M.AUTO_FACE.get(act) or "proud"
    slump = 8 * s if act == "slump" else 0
    ctx.push_group()
    M.face(ctx, hx, hy + slump, 40 * s, fk, gt, 1.0, seed=(x * 0.013) % 1.0)
    pat = ctx.pop_group()
    ctx.set_source_rgba(0.16, 0.07, 0.03, 0.92 * a); ctx.mask(pat)


def figure(ctx, f, act, t, gt, i, hook):
    a = 1.0 if hook or f.get("at", 0) <= 0 else ease((t - f.get("at", 0)) / 0.3)
    if f.get("out_at") is not None:
        a *= 1 - ease((t - f["out_at"]) / 0.4)
    if a <= 0:
        return
    x, moving = fig_x(f, t)
    who = f.get("who", "pawn"); s = f.get("s", 1.25)
    for t0, ac in f.get("acts", []):          # act timeline inside one scene: [[0, "walk"], [1.6, "hug"]]
        if t >= t0:
            act = ac
    if moving and act not in ("run", "dance", "jump"):
        act = "walk"
    if who != "grandpa_chair" and who != "kid_floor":
        M.spotlight(ctx, x, a * 0.8)
    if TOON_ON and who in TOON_KINDS:
        if "dir" in f:
            facing = f["dir"]
        elif "from" in f and "to" in f and moving:
            facing = 1 if f["to"] >= f["from"] else -1
        elif "from" in f and "to" in f:
            facing = f.get("end_dir", 1 if f["to"] >= f["from"] else -1)
        else:
            facing = 1 if f.get("x", 0.5) < 0.5 else -1
        kind = {"pawn": "pawn"}.get(who, who)
        head = TOON.draw(ctx, x, M.FLOOR, s * (1.32 if F.long else 1.12), kind, act, gt + i * 0.37, a, facing, f.get("face"), seed=i * 0.31,
                         hold=f.get("hold"), dim=f.get("dim", False))
        if f.get("tag") and head:
            tag(ctx, f["tag"], head[0], t, s, who, head[1] - head[2])
        if f.get("name"):
            small(ctx, f["name"], x, M.FLOOR + 60, 26, a, GOLD if who in ("you", "you_old") else SOFT)
        return
    if who == "you":
        you(ctx, x, s, a, act, gt, f.get("face"))
    elif who == "grandpa_chair":
        L.LABEL_A = 0.0
        M.spotlight(ctx, x + 80, a, 60, 300)
        L.rocking_grandpa(ctx, x, f.get("s", 1.25), a, gt, f.get("talk", True))
    elif who == "kid_floor":
        L.sitting_child(ctx, x, f.get("s", 1.15), a, gt, act == "phone", clamp((t - f.get("down_at", 99)) / 0.6))
    elif who == "old":
        M.pawn(ctx, x, s, a, "grandpa", act, gt)
    else:
        M.pawn(ctx, x, s, a, "child" if who == "child" else "pawn", act, gt, f.get("dim", False), f.get("face"))
    if f.get("tag"):
        tag(ctx, f["tag"], x, t, s, who)
    if f.get("name"):
        small(ctx, f["name"], x, M.FLOOR + 60, 26, a, GOLD if who == "you" else SOFT)


# ---------------------------------------------------------------- overlays (screen coordinates)
def big(ctx, b, t, dur):
    at = b.get("at", 0.2)
    q = (t - at) / 0.35
    if q <= 0:
        return
    a = ease(q)
    k = 1.25 - 0.25 * ease_out(q)
    y = F.H * (b.get("y", 0.30) if F.long else b.get("ys", 0.27))
    cx = F.W / 2
    size = b.get("size", 150 if F.long else 150)
    ctx.save(); ctx.translate(cx, y); ctx.scale(k, k); ctx.translate(-cx, -y)
    text(ctx, b["text"], cx, y, size, a, maxw=F.W * (0.8 if F.long else 0.86))
    ctx.restore()
    if b.get("sub"):
        small(ctx, b["sub"], cx, y + size * 0.42, 34 if F.long else 40, ease((t - at - 0.3) / 0.3), WHITE)


def counter(ctx, c, t):
    at = c.get("at", 0.3); d = c.get("dur", 1.6)
    a = ease((t - at) / 0.3)
    if a <= 0:
        return
    p = ease_out((t - at) / d)
    v = c.get("from", 0) + (c["to"] - c.get("from", 0)) * p
    y = F.H * (c.get("y", 0.30) if F.long else c.get("ys", 0.30))
    if p < 1:
        y += math.sin(t * 61) * 6 * (1 - p)
    size = c.get("size", 150)
    txt = c.get("prefix", "") + f"{int(round(v)):,}" + c.get("suffix", "")
    col = c.get("col", "gold")
    line = ("*" + txt + "*") if col == "gold" else txt
    text(ctx, line, F.W / 2, y, size, a, col=RED if col == "red" else WHITE)
    if c.get("label"):
        small(ctx, c["label"], F.W / 2, y - size * 0.95, 32 if F.long else 36, a, WHITE)


def bars(ctx, b, t):
    """a 24-hour day as one bar, segments sliding in one by one."""
    tot = float(sum(x[1] for x in b))
    bw = F.W * (0.70 if F.long else 0.86); bh = 70 if F.long else 84
    x0 = (F.W - bw) / 2; y0 = F.H * (0.20 if F.long else 0.26)
    small(ctx, "YOUR 24 HOURS", F.W / 2, y0 - 26, 30, ease(t / 0.3), WHITE)
    x = x0
    for i, seg in enumerate(b):
        name, h = seg[0], seg[1]
        col = {"red": RED, "gold": GOLD}.get(seg[2] if len(seg) > 2 else "", (0.55, 0.54, 0.66))
        p = ease_out((t - 0.25 - i * 0.45) / 0.4)
        if p <= 0:
            break
        w = bw * h / tot
        ctx.save()
        M.rrect(ctx, x + 3, y0, (w - 6) * p, bh, 12)
        ctx.set_source_rgba(col[0], col[1], col[2], 0.92); ctx.fill(); ctx.restore()
        small(ctx, f"{h}H", x + w / 2, y0 + bh * 0.66, 30 if F.long else 30, p, (0.05, 0.04, 0.08), 0.05)
        small(ctx, name, x + w / 2, y0 + bh + 40, 24 if F.long else 24, p, col if col != (0.55, 0.54, 0.66) else WHITE, 0.12)
        x += w


def stamp(ctx, st, t):
    at = 0.25
    q = (t - at) / 0.22
    if q <= 0:
        return
    k = 1.6 - 0.6 * ease_out(q); a = ease(q)
    cx, cy = F.W / 2, F.H * (0.34 if F.long else 0.42)
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(-0.07); ctx.scale(k, k)
    ctx.select_font_face(DISPLAY); ctx.set_font_size(120)
    tw = ctx.text_extents(st).x_advance
    M.rrect(ctx, -tw / 2 - 34, -118, tw + 68, 150, 18)
    ctx.set_source_rgba(RED[0], RED[1], RED[2], 0.95 * a); ctx.set_line_width(9); ctx.stroke()
    ctx.move_to(-tw / 2, 0); ctx.set_source_rgba(RED[0], RED[1], RED[2], a); ctx.show_text(st)
    ctx.restore()


def slogan(ctx, t):
    a = ease((t - 0.4) / 0.6)
    y = F.H * (0.34 if F.long else 0.25)
    text(ctx, "YOU ONLY HAVE ONE LIFE.", F.W / 2, y, 100 if F.long else 84, a)
    text(ctx, "*DON'T MISS IT.*", F.W / 2, y + (120 if F.long else 104), 100 if F.long else 84, ease((t - 1.0) / 0.6))


def note(ctx, txt, a):
    small(ctx, txt, F.W / 2, F.H - (36 if F.long else 455), 20, a * 0.8, (0.62, 0.60, 0.68), 0.1)


def brand(ctx, a=0.6):
    if not F.long:
        return
    small(ctx, "GRANDPA KNOWS", 150, 58, 22, a, GOLD, 0.25)


# ---------------------------------------------------------------- one frame
def draw(ctx, sc, t, dur, gt, vdur, hook=False):
    sky = sc.get("sky", "night")
    ctx.set_source_surface(sky_surface(sky), 0, 0); ctx.paint()
    if not any(sc.get(k) for k in ("big", "counter", "stamp", "slogan", "bars")):
        moon(ctx, sky, gt)
    drift(ctx, sky, gt)
    # camera: punch on the cut, slow push, shake on big moments
    z = 1.0 + 0.06 * (1 - ease_out(t / 0.35)) + sc.get("push", 0.06) * ease(t / max(1.0, dur))
    sx = sy = 0.0
    if sc.get("shake") or sc.get("stamp"):
        e = max(0.0, 1 - (t - 0.25) / 0.4) if t >= 0.25 else 0.0
        sx, sy = math.sin(gt * 63) * 16 * e, math.cos(gt * 57) * 11 * e
    ctx.save()
    ctx.translate(F.W / 2 + sx, F.floor - 200 + sy); ctx.scale(z, z); ctx.translate(-F.W / 2, -(F.floor - 200))
    if sc.get("pan"):                    # slow camera travel across the set (fraction of the width over the scene)
        ctx.translate(-sc["pan"] * F.W * ease(t / max(1.0, dur)), 0)
    ctx.translate(F.tx, F.ty); ctx.scale(F.k, F.k)
    if sc.get("place") in INDOOR:          # inside: a dark wall over the sky, the room's own lines brighter
        ctx.save(); ctx.identity_matrix()
        g = cairo.LinearGradient(0, 0, 0, F.floor)
        g.add_color_stop_rgba(0, 0.02, 0.015, 0.035, 0.78); g.add_color_stop_rgba(1, 0.05, 0.035, 0.07, 0.55)
        ctx.rectangle(0, 0, F.W, F.floor); ctx.set_source(g); ctx.fill(); ctx.restore()
    if sc.get("place"):
        M._place_base(ctx, sc["place"], 1.9, gt) if sc["place"] in M.PLACES_BASE else None
    ctx.save(); ctx.set_dash([16, 12]); ctx.set_line_width(2.4)
    ctx.set_source_rgba(1, 1, 1, 0.30); ctx.move_to(F.lx(0) - 50, M.FLOOR); ctx.line_to(F.lx(1) + 50, M.FLOOR); ctx.stroke(); ctx.restore()
    for p in sc.get("props", []):
        p2 = dict(p, x=F.lx(p.get("x", 0.5)), y=M.FLOOR - p.get("lift", 0))
        L.prop(ctx, p2, t, gt)
    for ic in sc.get("icons", []):
        a = ease((t - ic.get("at", 0.2)) / 0.3)
        if a > 0:
            col = {"red": RED, "gold": GOLD}.get(ic.get("col"), WHITE)
            bob = math.sin(gt * 2 + ic.get("x", 0.5) * 9) * 8
            M.icon(ctx, ic["icon"], F.lx(ic.get("x", 0.5)), M.FLOOR - ic.get("h", 420) + bob, ic.get("s", 1.4) * back(clamp((t - ic.get("at", 0.2)) / 0.4)), a, col)
    figs = sc.get("figures", [])
    acts = M.acts_for({"narration": sc.get("_say", ""), "auto_act": sc.get("auto_act", True)},
                      [dict(f, who=("hero" if f.get("who") == "you" else f.get("who"))) for f in figs])
    for i, f in enumerate(figs):
        figure(ctx, f, acts[i], t, gt, i, hook)
    ctx.restore()
    if sc.get("bars"):
        bars(ctx, sc["bars"], t)
    if sc.get("big"):
        big(ctx, sc["big"], t, dur)
    if sc.get("counter"):
        counter(ctx, sc["counter"], t)
    if sc.get("stamp"):
        stamp(ctx, sc["stamp"], t)
    if sc.get("slogan"):
        slogan(ctx, t)
    if sc.get("note"):
        note(ctx, sc["note"], ease((t - 0.3) / 0.4))
    if sc.get("rewind"):            # time runs backwards: VHS lines, streaks, the rewind sign
        rewind(ctx, t, gt)
    if sc.get("memory"):            # Grandpa's memory: warm film edges
        g = cairo.RadialGradient(F.W / 2, F.H / 2, min(F.W, F.H) * 0.35, F.W / 2, F.H / 2, max(F.W, F.H) * 0.7)
        g.add_color_stop_rgba(0, 1, 0.8, 0.5, 0); g.add_color_stop_rgba(1, 0.45, 0.25, 0.08, 0.45)
        ctx.set_source(g); ctx.paint()
    if not sc.get("slogan"):
        captions(ctx, sc, t, dur, vdur)
    brand(ctx)
    if t < 0.06 and not hook:
        ctx.set_source_rgba(1, 0.95, 0.88, 0.14 * (1 - t / 0.06)); ctx.paint()


def rewind(ctx, t, gt):
    a = 1 - ease((t - 1.4) / 0.6)
    if a <= 0:
        return
    for i in range(14):
        y = (i * 97 + gt * 1400) % F.H
        ctx.rectangle(0, y, F.W, 3 + (i % 3) * 2); ctx.set_source_rgba(1, 1, 1, 0.10 * a); ctx.fill()
    for i in range(22):
        y = (i * 53.7) % F.H; x = (F.W - ((gt * 2600 + i * 311) % (F.W + 400)))
        ctx.rectangle(x, y, 260, 2); ctx.set_source_rgba(1, 0.85, 0.6, 0.35 * a); ctx.fill()
    ya = F.H * (0.14 if F.long else 0.22)
    al = a * (0.6 + 0.4 * math.sin(gt * 9))
    w = text(ctx, "*REWIND*", F.W / 2 + 50, ya, 70, al)
    x0 = F.W / 2 + 50 - w / 2 - 30
    for j in range(2):                      # two "rewind" triangles, drawn (no font glyph needed)
        xx = x0 - j * 44
        ctx.move_to(xx, ya - 52); ctx.line_to(xx, ya - 4); ctx.line_to(xx - 40, ya - 28); ctx.close_path()
        ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], al); ctx.fill()


def sfx_events(sc, dur, first):
    ev = [] if first else [(0.0, "whoosh", 0.14)]
    for p in sc.get("props", []):
        ev.append((p.get("at", 0.2) + 0.03, "pop", 0.22))
    for ic in sc.get("icons", []):
        ev.append((ic.get("at", 0.2) + 0.03, "pop", 0.2))
    if sc.get("big"):
        ev.append((sc["big"].get("at", 0.2), "boom", 0.30))
    if sc.get("stamp"):
        ev.append((0.25, "boom", 0.42))
    c = sc.get("counter")
    if c:
        at, d = c.get("at", 0.3), c.get("dur", 1.6)
        for i in range(int(d / 0.09)):
            ev.append((at + i * 0.09, "tick", 0.10))
        ev.append((at + d, "coin" if c.get("prefix") == "$" else "ding", 0.3))
    for f in sc.get("figures", []):
        tg = f.get("tag")
        if tg and tg.get("from") is not None and tg.get("from") != tg.get("to"):
            for i in range(int(tg.get("dur", 2) / 0.12)):
                ev.append((tg.get("at", 0) + i * 0.12, "tick", 0.06))
        if f.get("act") == "phone" or f.get("buzz"):
            ev.append((0.5, "phone", 0.12))
    if sc.get("bars"):
        for i in range(len(sc["bars"])):
            ev.append((0.25 + i * 0.45, "swish", 0.2))
    if sc.get("slogan"):
        ev.append((0.4, "chime", 0.3))
    if sc.get("rewind"):
        ev.append((0.0, "rise", 0.3)); ev.append((0.05, "clock", 0.25))
    for f in sc.get("figures", []):
        if "from" in f and "to" in f and f.get("who") in TOON_KINDS:
            st, d = f.get("move_at", 0.0), f.get("move_dur", 1.5)
            run = f.get("act") == "run"
            k = st
            while k < st + d:
                ev.append((k, "step", 0.10 if not run else 0.13)); k += 0.36 if not run else 0.2
        for t0, ac in f.get("acts", []):
            if ac in ("cheer", "clap"):
                ev.append((t0 + 0.1, "sparkle", 0.18))
            if ac == "hug":
                ev.append((t0 + 0.1, "heart", 0.25))
    for e in sc.get("sfx", []):
        ev.append(tuple(e))
    return ev


# ---------------------------------------------------------------- render
def scenes_for(script, long):
    out = []
    for sc in script["scenes"]:
        if long and sc.get("only") == "short":
            continue
        if not long and (sc.get("short") is False or sc.get("only") == "long"):
            continue
        say = sc.get("narration", "") if long else sc.get("short_narration", sc.get("narration", ""))
        out.append(dict(sc, _say=say))
    return out


def voice_files(scenes, folder, voice=True):
    if not voice:
        return [None] * len(scenes)
    import grandpa_voice
    files = []
    for i, sc in enumerate(scenes):
        say = (sc.get("_say") or "").strip()
        if not say:
            files.append(None); continue
        p = os.path.join(folder, f"v{i:03d}-{abs(hash(say)) % 10**8}.wav")
        if not os.path.exists(p):
            grandpa_voice.grandpa(say, p, seed=i)
        files.append(p)
    return files


def render(script, out_mp4, long=True, fps=FPS, cache=None, voice=True):
    global F, TOON_ON
    F = Frame(long)
    TOON_ON = script.get("toon", True)
    _SKY.clear()
    import soundfile as sf
    scenes = scenes_for(script, long)
    folder = cache or tempfile.mkdtemp(prefix="whatif-")
    os.makedirs(folder, exist_ok=True)
    vf = voice_files(scenes, folder, voice)
    voices, durs, vdurs = [], [], []
    for sc, p in zip(scenes, vf):
        if p:
            a, sr = sf.read(p, dtype="float32")
            if a.ndim > 1:
                a = a.mean(1)
            if sr != SFX.SR:
                a = np.interp(np.arange(0, len(a), sr / SFX.SR), np.arange(len(a)), a).astype(np.float32)
        else:
            a = np.zeros(0, np.float32)
        vd = len(a) / SFX.SR if p else len((sc.get("_say") or "").split()) / 2.3   # silent test: ~2.3 words/s
        d = max(sc.get("min", 1.8), vd + sc.get("pad", 0.30))
        voices.append(a); durs.append(d); vdurs.append(vd)
    total = sum(durs)
    n = int(total * SFX.SR) + SFX.SR
    track = np.zeros(n, np.float32)
    t0 = 0.0
    for i, (sc, a, d) in enumerate(zip(scenes, voices, durs)):
        i0 = int((t0 + 0.08) * SFX.SR)
        track[i0:i0 + len(a)] += a[: max(0, n - i0)]
        for (et, name, g) in sfx_events(sc, d, i == 0):
            if et < d:
                SFX.play(track, t0 + et, name, g)
        t0 += d
    track = np.clip(track, -1, 1)
    out = track
    if long and script.get("music"):
        # long YouTube videos can't get a sound added in the app later -> our own soft bed (zene2, no Content ID),
        # ducked under Grandpa's voice. Shorts stay without music (owner 2026-12-11: trending sounds added in-app).
        try:
            import zene2
            mus, _st = zene2.compose(total + 1.0, abs(hash(script.get("title", ""))) % 1000, style=script["music"])
            mus = mus[:n] if len(mus) >= n else np.pad(mus, ((0, n - len(mus)), (0, 0)))
            env = np.convolve(np.abs(track), np.ones(4410) / 4410, "same")
            duck = 1.0 - 0.55 * np.clip(env / 0.04, 0, 1)
            out = np.clip(track[:, None] + mus * 0.32 * duck[:, None], -1, 1)
        except Exception as e:          # no SoundFont on this machine: voice + effects only
            print("music skipped:", e)
    wav = os.path.join(folder, "mix.wav")
    sf.write(wav, out, SFX.SR)
    nwav = os.path.join(folder, "mixn.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-ar", "48000", nwav], check=True)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, F.W, F.H)
    ctx = cairo.Context(surf)
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{F.W}x{F.H}",
                             "-r", str(fps), "-i", "-", "-i", nwav, "-map", "0:v", "-map", "1:a",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4],
                            stdin=subprocess.PIPE)
    gt = 0.0
    timeline = []
    t0 = 0.0
    for i, (sc, d, vd) in enumerate(zip(scenes, durs, vdurs)):
        nf = int(round(d * fps))
        timeline.append({"i": i, "start": round(t0, 2), "dur": round(d, 2), "say": sc.get("_say", "")[:60]})
        for k in range(nf):
            t = k / fps
            ctx.save()
            draw(ctx, sc, t, d, gt, vd, hook=(i == 0))
            ctx.restore()
            proc.stdin.write(surf.get_data())
            gt += 1.0 / fps
        t0 += d
    proc.stdin.close(); proc.wait()
    return {"duration": round(total, 1), "scenes": len(scenes), "timeline": timeline}


def thumbnail(script, out_png):
    """1280x720: two huge words left (white + gold), YOU with the glowing number right, purple night."""
    global F, TOON_ON
    F = Frame(True)
    TOON_ON = script.get("toon", True)
    _SKY.clear()
    th = script.get("thumb", {})
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, F.W, F.H)
    c = cairo.Context(s)
    sc = {"sky": th.get("sky", "night"), "figures": [{"who": th.get("kind", "you"), "x": 0.78, "s": 2.0, "act": th.get("act", "idle"), "face": th.get("face", "shock"),
                                                    "tag": {"to": 0, "text": th.get("tag", ""), "col": th.get("tag_col", "gold"), "size": 44}}]}
    c.set_source_surface(sky_surface(sc["sky"]), 0, 0); c.paint()
    moon(c, sc["sky"], 0)
    c.save(); c.translate(F.tx, F.ty + 120); c.scale(F.k, F.k)
    figure(c, sc["figures"][0], sc["figures"][0]["act"], 1.0, 1.0, 0, True)
    c.restore()
    for i, ln in enumerate(th.get("text", [])):
        txt_y = 330 + i * 230
        text(c, ln, 90, txt_y, 230, 1.0, maxw=880, anchor="l")
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1280, 720)
    o = cairo.Context(out); o.scale(1280 / F.W, 720 / F.H); o.set_source_surface(s, 0, 0); o.paint()
    out.write_to_png(out_png)


def validate(script, errs):
    sc = script.get("scenes", [])
    if not sc:
        errs.append("whatif: no scenes")
    if not str(script.get("title", "")).lower().startswith("what if"):
        errs.append("whatif: title must start with 'What If'")
    if not any(s.get("slogan") for s in sc):
        errs.append("whatif: the last scene must carry the slogan")
    if not any(f.get("who") == "grandpa_chair" for s in sc for f in s.get("figures", [])):
        errs.append("whatif: Grandpa (grandpa_chair) must appear")
    return errs


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("out")
    ap.add_argument("--long", action="store_true"); ap.add_argument("--thumb")
    ap.add_argument("--fps", type=int, default=FPS); ap.add_argument("--cache")
    ap.add_argument("--only", type=int, nargs="*", help="render only these scene indexes (preview)")
    a = ap.parse_args()
    s = json.load(open(a.script))
    s = s.get("script", s)
    e = validate(s, [])
    if e:
        print("WARN", e)
    if a.only:
        s = dict(s, scenes=[s["scenes"][i] for i in a.only])
    if a.thumb:
        thumbnail(s, a.thumb)
    if a.out != "-":
        print(json.dumps(render(s, a.out, a.long, a.fps, a.cache)))
