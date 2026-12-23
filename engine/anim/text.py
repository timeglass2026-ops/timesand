"""anim.text: on-screen words - boxed caps captions (2-4 words, top), word-by-word subtitles for the voice,
rolling counters and year ticks. Everything stays inside the Shorts/TikTok safe zone (no text under the buttons).
Positions are written in portrait units (1080x1920); a 16:9 film maps them (core.map_xy) and uses a title-safe margin.

Style (owner 2026-12-15: "legyen a felirat ilyen régi stílusú mint a grandpa"): "vintage" (default) = old Hollywood /
1920s art deco, like Grandpa's suit and cane - subtitles in Playfair Display Black (cream, the spoken word in gold,
dark ink outline), boxed captions as art deco title cards (Limelight caps on a dark plate, double gold rule,
diamonds), big numbers and counters in gold Playfair. "modern" = the earlier Poppins look. A film picks it with
"captions": "vintage" | "modern" (film.py calls set_style).

Text items in a shot (times are shot-local seconds):
    {"t": 0.4, "dur": 2.4, "box": "ONE HOUR.", "gold": ["HOUR"]}          boxed caption (top third)
    {"t": 1.0, "dur": 3.0, "counter": [1, 365], "prefix": "NIGHT ", "y": 520}
    {"t": 0.0, "dur": 4.0, "year": [1976, 2016]}                           small year tick, top right
    {"t": 0.5, "dur": 3.0, "big": "15 DAYS", "sub": "A YEAR"}               big number card
"""
import glob
import math
import os
import shutil
import subprocess

import cairo

from .core import W, H, WIDE, TS, map_xy, clamp, lerp, ease, smoothstep

if WIDE:      # 16:9 long videos: no phone buttons, just a title-safe margin
    SAFE_TOP, SAFE_BOTTOM, SAFE_L, SAFE_R, COL_X, COL_TOP = 60, 1020, 120, 1800, 1800, 0
else:         # Shorts/TikTok: keep clear of the right-hand button column and the caption area
    SAFE_TOP, SAFE_BOTTOM, SAFE_L, SAFE_R, COL_X, COL_TOP = 190, 1490, 40, 1040, 950, 700
GOLD = (1.0, 0.80, 0.38)
WHITE = (0.97, 0.97, 0.96)
CREAM = (0.97, 0.92, 0.81)
GOLD_LINE = (0.86, 0.68, 0.34)
INK = (0.06, 0.04, 0.03)
FONT = "Poppins"
STYLES = ("vintage", "modern")
STYLE = os.environ.get("ANIM_CAPTIONS", "vintage") if os.environ.get("ANIM_CAPTIONS") in STYLES else "vintage"
V_SUB, V_BOX, V_NUM = "Playfair Display Black", "Limelight", "Playfair Display Black"
NEED_FONTS = ("Poppins", "Playfair Display", "Limelight")
_FONTS_OK = False


def set_style(name):
    """caption look for the whole film: "vintage" (default) or "modern"."""
    global STYLE
    STYLE = name if name in STYLES else "vintage"


def ensure_fonts():
    global _FONTS_OK
    if _FONTS_OK:
        return
    try:
        out = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        out = ""
    if any(f not in out for f in NEED_FONTS):
        fd = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")
        src = glob.glob(os.path.join(fd, "*.otf")) + glob.glob(os.path.join(fd, "*.ttf"))
        for d in ("~/.local/share/fonts", "~/.fonts", "~/Library/Fonts"):
            d = os.path.expanduser(d)
            try:
                os.makedirs(d, exist_ok=True)
                for f in src:
                    shutil.copy(f, d)
            except Exception:
                pass
        try:
            subprocess.run(["fc-cache", "-f"], capture_output=True, timeout=120)
        except Exception:
            pass
    _FONTS_OK = True


def _font(ctx, size, weight="black"):
    ctx.select_font_face(FONT + (" Black" if weight == "black" else ""), cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)


def _face(ctx, family, size):
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def _inked(ctx, s, x, y, col, a, lw, shadow=0.5, sh=(3, 4)):
    """text with a dark ink outline and a soft drop shadow (vintage print look)"""
    ctx.move_to(x + sh[0], y + sh[1]); ctx.text_path(s); ctx.set_source_rgba(0, 0, 0, shadow * a); ctx.fill()
    ctx.move_to(x, y); ctx.text_path(s)
    ctx.set_source_rgba(INK[0], INK[1], INK[2], 0.78 * a); ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.fill()


def _diamond(ctx, x, y, r):
    ctx.move_to(x, y - r); ctx.line_to(x + r, y); ctx.line_to(x, y + r); ctx.line_to(x - r, y); ctx.close_path()


def _tracked_width(ctx, s, track):
    w = 0.0
    for ch in s:
        w += ctx.text_extents(ch).x_advance + track
    return w - track if s else 0.0


def _show_tracked(ctx, s, x, y, track, colours=None):
    for i, ch in enumerate(s):
        if colours:
            ctx.set_source_rgba(*colours[i])
        ctx.move_to(x, y)
        ctx.show_text(ch)
        x += ctx.text_extents(ch).x_advance + track
    return x


def box(ctx, text, t, dur, y=330, gold=(), size=44, style="box"):
    """boxed caption like a film title card: dark box, thin light frame, white caps, key words in gold.
    pops in (scale + fade), holds, fades out."""
    if t < 0 or t > dur:
        return
    ensure_fonts()
    if STYLE == "vintage":
        return _box_vintage(ctx, text, t, dur, y, gold, size)
    a_in = smoothstep(0.0, 0.16, t)
    a_out = 1 - smoothstep(dur - 0.28, dur, t)
    a = a_in * a_out
    if a <= 0:
        return
    s = lerp(0.88, 1.0, ease("back_out", clamp(t / 0.28)))
    text = text.upper()
    _font(ctx, size)
    track = size * 0.10
    words = text.split(" ")
    golds = {g.upper() for g in gold}
    cols = []
    for wi, w_ in enumerate(words):
        g = w_.strip(".,!?:;") in golds
        c = GOLD if g else WHITE
        cols += [(c[0], c[1], c[2], a)] * len(w_)
        if wi < len(words) - 1:
            cols.append((1, 1, 1, a))
    tw = _tracked_width(ctx, text, track)
    fe = ctx.font_extents()
    padx, pady = size * 0.55, size * 0.36
    bw, bh = tw + padx * 2, fe[0] * 0.78 + pady * 2
    maxw = (COL_X - SAFE_L - 20) if y > COL_TOP else (SAFE_R - SAFE_L)
    cx = W / 2 if bw < maxw - 40 else (SAFE_L + maxw / 2)
    ctx.save()
    ctx.translate(cx, y)
    ctx.scale(s, s)
    if bw > maxw:
        k = maxw / bw
        ctx.scale(k, k)
    x0, y0 = -bw / 2, -bh / 2
    _rr(ctx, x0 + 6, y0 + 8, bw, bh, 6); ctx.set_source_rgba(0, 0, 0, 0.35 * a); ctx.fill()
    _rr(ctx, x0, y0, bw, bh, 6)
    ctx.set_source_rgba(0.035, 0.035, 0.04, 0.90 * a); ctx.fill_preserve()
    ctx.set_source_rgba(0.95, 0.93, 0.88, 0.85 * a); ctx.set_line_width(3.0); ctx.stroke()
    _show_tracked(ctx, text, x0 + padx, y0 + pady + fe[0] * 0.76, track, cols)
    ctx.restore()


def subtitle(ctx, words, t, dur, y=1385, size=40, max_w=820, hi=GOLD, lead=0.25, gold=(), times=None):
    """the narration, a few words at a time (two lines max), the spoken word lit in gold.
    times = [(word, t0, t1), ...] from the voice (seconds from the line's start): the gold follows the real voice;
    without it the words are spread evenly over the line."""
    if t < 0 or t > dur + 0.25 or not words:
        return
    ensure_fonts()
    n = len(words)
    speak = max(0.4, dur - lead - 0.15)
    if times:
        cur = 0
        for j, w_ in enumerate(times):
            if t - lead >= float(w_[1]) - 0.04:
                cur = j
        starts = [float(w_[1]) for w_ in times]
    else:
        k = clamp((t - lead) / speak) * n
        cur = min(n - 1, int(k))
        starts = [wi * speak / n for wi in range(n)]
    # chunk the words into small groups (3-5 words) - show the group that holds the current word
    groups, g = [], []
    for w_ in words:
        g.append(w_)
        if len(g) >= 4 or w_.endswith((".", ",", "?", "!")) and len(g) >= 2:
            groups.append(g); g = []
    if g:
        groups.append(g)
    idx, acc = 0, 0
    for gi, gg in enumerate(groups):
        if cur < acc + len(gg):
            idx = gi
            break
        acc += len(gg)
    grp = groups[idx]
    a = smoothstep(0, 0.12, t) * (1 - smoothstep(dur, dur + 0.25, t))
    vint = STYLE == "vintage"
    if vint:      # old Hollywood serif, cream with an ink outline (owner 2026-12-15)
        _face(ctx, V_SUB, size * 1.18)
    else:
        _font(ctx, size, "bold")
    base_col, dim = (CREAM, 0.5) if vint else (WHITE, 0.45)
    ink, ink_a, lw = (INK, 0.78, 6.0 * size / 40.0) if vint else ((0, 0, 0), 0.6, 5.0)
    # word gap = a space + a little air: the outline and the spoken word's pop never close it up
    gap = ctx.text_extents(" ").x_advance + size * 0.14
    wws = [ctx.text_extents(w_).x_advance for w_ in grp]
    total = sum(wws) + gap * (len(grp) - 1)
    sc = min(1.0, max_w / max(1.0, total))
    ctx.save()
    ctx.translate(min(W / 2, (SAFE_L + COL_X) / 2 + 20), y)
    ctx.scale(sc, sc)
    x = -total / 2
    golds = {gw.upper() for gw in gold}
    for j, w_ in enumerate(grp):
        wi = acc + j
        ww = wws[j]
        spoken = wi <= cur
        col = hi if (wi == cur or w_.upper().strip(".,!?") in golds) else base_col
        al = a * (1.0 if spoken else dim)
        pop = 1.0 + 0.07 * (1 - clamp((t - lead - starts[wi]) / 0.15)) if wi == cur else 1.0
        # the spoken word pops around its middle
        ctx.save(); ctx.translate(x + ww / 2, 0); ctx.scale(pop, pop); ctx.translate(-ww / 2, 0)
        ctx.move_to(3, 4); ctx.text_path(w_); ctx.set_source_rgba(0, 0, 0, 0.55 * al); ctx.fill()
        ctx.move_to(0, 0); ctx.text_path(w_)
        ctx.set_source_rgba(ink[0], ink[1], ink[2], ink_a * al); ctx.set_line_width(lw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
        ctx.set_source_rgba(col[0], col[1], col[2], al); ctx.fill()
        ctx.restore()
        x += ww + gap
    ctx.restore()


def _box_vintage(ctx, text, t, dur, y, gold, size):
    """art deco title card: dark plate, double gold rule, diamonds on the sides, Limelight caps in cream, key words
    in gold. Fades in while it settles from 94%, fades out."""
    a = smoothstep(0.0, 0.2, t) * (1 - smoothstep(dur - 0.3, dur, t))
    if a <= 0:
        return
    sc = lerp(0.94, 1.0, ease("back_out", clamp(t / 0.32)))
    text = text.upper()
    size *= 1.12                                  # Limelight caps sit smaller than Poppins Black
    _face(ctx, V_BOX, size)
    tr = size * 0.10
    sp = ctx.text_extents(" ").x_advance * 1.7    # its own space is narrow: words would run together
    words = text.split(" ")
    wws = [_tracked_width(ctx, w_, tr) for w_ in words]
    tw = sum(wws) + (sp + tr) * (len(words) - 1)
    cap = -ctx.text_extents("H").y_bearing
    padx, pady = size * 0.85, size * 0.44
    bw, bh = tw + padx * 2, cap + pady * 2
    maxw = (COL_X - SAFE_L - 20) if y > COL_TOP else (SAFE_R - SAFE_L)
    cx = W / 2 if bw < maxw - 40 else (SAFE_L + maxw / 2)
    ctx.save()
    ctx.translate(cx, y)
    ctx.scale(sc, sc)
    if bw > maxw:
        k = maxw / bw
        ctx.scale(k, k)
    x0, y0 = -bw / 2, -bh / 2
    k = size / 44.0
    ctx.rectangle(x0 + 5 * k, y0 + 7 * k, bw, bh); ctx.set_source_rgba(0, 0, 0, 0.35 * a); ctx.fill()
    ctx.rectangle(x0, y0, bw, bh); ctx.set_source_rgba(0.045, 0.032, 0.024, 0.90 * a); ctx.fill()
    ctx.rectangle(x0, y0, bw, bh); ctx.set_source_rgba(*GOLD_LINE, 0.95 * a); ctx.set_line_width(2.6 * k); ctx.stroke()
    ins = 6.5 * k
    ctx.rectangle(x0 + ins, y0 + ins, bw - 2 * ins, bh - 2 * ins)
    ctx.set_source_rgba(*GOLD_LINE, 0.7 * a); ctx.set_line_width(1.1 * k); ctx.stroke()
    for xx in (x0, x0 + bw):
        _diamond(ctx, xx, 0, 8 * k); ctx.set_source_rgba(*GOLD_LINE, a); ctx.fill()
        _diamond(ctx, xx, 0, 3.2 * k); ctx.set_source_rgba(0.045, 0.032, 0.024, a); ctx.fill()
    golds = {g.upper() for g in gold}
    x, base = -tw / 2, cap / 2
    for w_, ww in zip(words, wws):
        col = GOLD if w_.strip(".,!?:;") in golds else CREAM
        xx = x
        for ch in w_:
            ctx.move_to(xx + 2 * k, base + 3 * k); ctx.set_source_rgba(0, 0, 0, 0.45 * a); ctx.show_text(ch)
            ctx.move_to(xx, base); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.show_text(ch)
            xx += ctx.text_extents(ch).x_advance + tr
        x += ww + sp + tr
    ctx.restore()


def counter(ctx, t, dur, v0, v1, y=560, prefix="", suffix="", size=64, col=GOLD, ease_name="quad_out", x=None):
    if t < 0 or t > dur:
        return
    ensure_fonts()
    a = smoothstep(0, 0.2, t) * (1 - smoothstep(dur - 0.3, dur, t))
    v = v0 + (v1 - v0) * ease(ease_name, clamp(t / max(0.1, dur - 0.4)))
    s = prefix + "{:,}".format(int(round(v))) + suffix
    if STYLE == "vintage":
        _face(ctx, V_NUM, size * 1.05)
        e = ctx.text_extents(s)
        xx = (x if x is not None else W / 2) - e.x_advance / 2
        _inked(ctx, s, xx, y, col, a, 7 * size / 64.0, sh=(3, 5))
        return
    _font(ctx, size)
    e = ctx.text_extents(s)
    xx = (x if x is not None else W / 2) - e.x_advance / 2
    ctx.move_to(xx + 3, y + 5); ctx.set_source_rgba(0, 0, 0, 0.5 * a); ctx.show_text(s)
    ctx.move_to(xx, y); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.show_text(s)


def year(ctx, t, dur, y0, y1, x=880, y=300, size=34, label="YEAR"):
    if t < 0 or t > dur:
        return
    ensure_fonts()
    a = smoothstep(0, 0.2, t) * (1 - smoothstep(dur - 0.3, dur, t))
    v = int(round(lerp(y0, y1, ease("sine_inout", clamp(t / max(0.1, dur - 0.3))))))
    if STYLE == "vintage":
        if size >= 60:                     # a big counter (silent films): dark art deco plate behind it
            _face(ctx, V_NUM, size * 1.1)
            ew = max(ctx.text_extents(str(max(abs(y0), abs(y1)))).x_advance, size * 1.2)
            pw, ph = ew + size * 0.9, size * 1.75
            _rr(ctx, x - pw / 2, y - size * 1.32, pw, ph, 10)
            ctx.set_source_rgba(0.03, 0.03, 0.035, 0.82 * a); ctx.fill_preserve()
            ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], 0.85 * a); ctx.set_line_width(3); ctx.stroke()
        _face(ctx, V_BOX, max(18, size * 0.40))
        tr = size * 0.05
        lw = _tracked_width(ctx, label, tr)
        ctx.set_source_rgba(CREAM[0], CREAM[1], CREAM[2], 0.8 * a)
        _show_tracked(ctx, label, x - lw / 2, y - size * 1.0, tr)
        _face(ctx, V_NUM, size * 1.1)
        s = str(v)
        e = ctx.text_extents(s)
        _inked(ctx, s, x - e.x_advance / 2, y, CREAM, a, 4.5 * size / 34.0, sh=(2, 3))
        return
    _font(ctx, max(18, size * 0.36), "bold")
    ctx.set_source_rgba(0.75, 0.75, 0.75, a)
    lab = label
    e = ctx.text_extents(lab); ctx.move_to(x - e.x_advance / 2, y - size * 0.95); ctx.show_text(lab)
    _font(ctx, size)
    s = str(v)
    e = ctx.text_extents(s)
    ctx.move_to(x - e.x_advance / 2, y); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(s)


def big(ctx, t, dur, text, sub="", y=760, size=120, col=GOLD):
    if t < 0 or t > dur:
        return
    ensure_fonts()
    a = smoothstep(0, 0.15, t) * (1 - smoothstep(dur - 0.3, dur, t))
    s = lerp(1.25, 1.0, ease("expo_out", clamp(t / 0.35)))
    if STYLE == "vintage":
        return _big_vintage(ctx, text, sub, y, size, col, a, s)
    _font(ctx, size)
    e = ctx.text_extents(text)
    k = min(1.0, (SAFE_R - SAFE_L - 40) / max(1, e.x_advance))
    ctx.save(); ctx.translate(W / 2, y); ctx.scale(s * k, s * k)
    ctx.move_to(-e.x_advance / 2 + 4, 6); ctx.set_source_rgba(0, 0, 0, 0.55 * a); ctx.show_text(text)
    ctx.move_to(-e.x_advance / 2, 0); ctx.set_source_rgba(col[0], col[1], col[2], a); ctx.show_text(text)
    ctx.restore()
    if sub:
        _font(ctx, size * 0.32, "bold")
        e = ctx.text_extents(sub)
        ctx.move_to(W / 2 - e.x_advance / 2, y + size * 0.55); ctx.set_source_rgba(1, 1, 1, a * 0.9); ctx.show_text(sub)


def _big_vintage(ctx, text, sub, y, size, col, a, s):
    """big gold Playfair number with an ink outline; the line under it in Limelight between two gold rules"""
    _face(ctx, V_NUM, size * 1.05)
    e = ctx.text_extents(text)
    k = min(1.0, (SAFE_R - SAFE_L - 40) / max(1, e.x_advance))
    ctx.save(); ctx.translate(W / 2, y); ctx.scale(s * k, s * k)
    _inked(ctx, text, -e.x_advance / 2, 0, col, a, 9 * size / 120.0, shadow=0.55, sh=(4, 7))
    ctx.restore()
    if sub:
        sz = size * 0.30
        _face(ctx, V_BOX, sz)
        tr = sz * 0.12
        sw = _tracked_width(ctx, sub, tr)
        yy = y + size * 0.62
        # a dark ribbon behind it: the line stays readable over a bright wall or window
        half = sw / 2 + sz * 2.9
        rb = cairo.LinearGradient(W / 2 - half, 0, W / 2 + half, 0)
        for u, k_ in ((0, 0.0), (0.16, 0.72), (0.84, 0.72), (1, 0.0)):
            rb.add_color_stop_rgba(u, 0.05, 0.03, 0.02, k_ * a)
        ctx.rectangle(W / 2 - half, yy - sz * 1.12, half * 2, sz * 1.52); ctx.set_source(rb); ctx.fill()
        ctx.set_source_rgba(CREAM[0], CREAM[1], CREAM[2], a)
        _show_tracked(ctx, sub, W / 2 - sw / 2, yy, tr)
        mid = yy - sz * 0.36
        for sgn in (-1, 1):
            x0 = W / 2 + sgn * (sw / 2 + sz * 0.6)
            ctx.move_to(x0, mid); ctx.line_to(x0 + sgn * sz * 1.6, mid)
            ctx.set_source_rgba(*GOLD_LINE, 0.9 * a); ctx.set_line_width(max(1.5, sz * 0.07)); ctx.stroke()
            _diamond(ctx, x0 + sgn * sz * 1.75, mid, sz * 0.13); ctx.fill()


def _rr(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def _my(y):
    return map_xy(540, y)[1]


def draw_items(ctx, items, t):
    """text items of a shot; x / y are written in portrait units (1080x1920) and mapped for 16:9"""
    for it in items:
        t0 = float(it.get("t", 0.0))
        d = float(it.get("dur", 2.5))
        tl = t - t0
        if "box" in it:
            box(ctx, it["box"], tl, d, y=_my(it.get("y", 330)), gold=it.get("gold", ()), size=float(it.get("size", 44)) * TS)
        elif "counter" in it:
            v0, v1 = it["counter"]
            x = it.get("x")
            counter(ctx, tl, d, v0, v1, y=_my(it.get("y", 560)), prefix=it.get("prefix", ""), suffix=it.get("suffix", ""),
                    size=float(it.get("size", 64)) * TS, x=None if x is None else map_xy(x, 0)[0])
        elif "year" in it:
            y0, y1 = it["year"]
            x, y = map_xy(it.get("x", 880), it.get("y", 300))
            year(ctx, tl, d, y0, y1, x=x, y=y, size=float(it.get("size", 34)) * TS, label=it.get("label", "YEAR"))
        elif "big" in it:
            big(ctx, tl, d, it["big"], it.get("sub", ""), y=_my(it.get("y", 760)), size=float(it.get("size", 120)) * TS)


def bubble(ctx, text, t, dur, x, y, size=34, side=1):
    """a speech bubble (silent films, owner refs 2026-12-21): white rounded card with a dark serif line and a tail
    pointing down to (x, y) = the speaker's head. Pops in, holds, fades."""
    if t < 0 or t > dur:
        return
    ensure_fonts()
    a = smoothstep(0.0, 0.15, t) * (1 - smoothstep(dur - 0.25, dur, t))
    if a <= 0:
        return
    s = lerp(0.85, 1.0, ease("back_out", clamp(t / 0.25)))
    lines = []
    words, cur = str(text).split(), ""
    _face(ctx, V_SUB, size)
    for w_ in words:
        test = (cur + " " + w_).strip()
        if ctx.text_extents(test)[4] > 520 and cur:
            lines.append(cur); cur = w_
        else:
            cur = test
    lines.append(cur)
    lw = max(ctx.text_extents(l)[4] for l in lines)
    lh = size * 1.25
    bw, bh = lw + size * 1.2, lh * len(lines) + size * 0.7
    bx = clamp(x - bw / 2 + side * bw * 0.18, 40, W - 40 - bw)
    by = y - 60 - bh
    ctx.save()
    ctx.translate(x, y - 40); ctx.scale(s, s); ctx.translate(-x, -(y - 40))
    _rr(ctx, bx + 5, by + 7, bw, bh, 22); ctx.set_source_rgba(0, 0, 0, 0.35 * a); ctx.fill()
    _rr(ctx, bx, by, bw, bh, 22)
    ctx.set_source_rgba(0.98, 0.96, 0.91, 0.97 * a); ctx.fill()
    tx = clamp(x, bx + 30, bx + bw - 30)
    ctx.move_to(tx - 16, by + bh - 1); ctx.line_to(x, y - 44); ctx.line_to(tx + 16, by + bh - 1); ctx.close_path(); ctx.fill()
    ctx.set_source_rgba(0.08, 0.06, 0.05, a)
    for i, l in enumerate(lines):
        ew = ctx.text_extents(l)[4]
        ctx.move_to(bx + (bw - ew) / 2, by + size * 0.35 + lh * (i + 0.78))
        ctx.show_text(l)
    ctx.restore()
