"""ESCAPE format (owner 2026-12-09: "learn these and make ones like them"). Studied the owner's references: the
conveyor belt of life (SCHOOL -> JOB -> RETIREMENT -> DEATH, one figure steps off and grinds at night while a chart
grows), the hamster wheels with salaries above them (two step out through a door into the rain, climb endless stairs,
a boulder rolls down, they reach a golden city), the minimal glowing UI essays ("SAME LIFE. ON REPEAT." week counter,
a LATER/NOW switch, TOMORROW / NEXT WEEK crossed out, failures collected as X marks until IT WORKS, word-by-word
captions where the spoken words light up). Never copied: our black stage, our pawns with faces, gold accent, Grandpa
in his rocking chair at the bottom of every scene, our own music.

Scene {"type": "escape", "duration": 3.4, "shot": "wheel"|"choice"|"climb"|"chart"|"top",
  "line": "Same job. Same wheel. *Forty years.*",   word-by-word caption at the top: the words light up in time,
                                                    *word* = the big gold key word (underlined)
  "pill": "SAME LIFE. ON REPEAT.",                  small white pill above the picture
  "hook": true, "say": "...", "say_at": 0.4, "child": "phone"|"sit"|"down",
  "punch": ["...", "*...*"], "slogan": [...], "note": "...", "face": "...", "act": "..."   (the hero)

  wheel:  "wheels": ["$3,195", "$2,230", "$3,648"]  salary tickers over 3 hamster wheels, the middle one is YOU
          "week": [355, 1506]  rolling WEEK counter | "out": 1.2  time when YOU jumps out of the wheel (glows)
  choice: "toggle": 1.0 (LATER -> NOW flips at this time) | "cards": ["TOMORROW", "NEXT WEEK", "NEXT MONTH"]
          crossed out one by one, "last_ok": true ticks the last one | "door": "NO GUARANTEES" (a lit door)
  climb:  "progress": [0.1, 0.5] position on the stairs | "boulder": "EXCUSES" rolls down at boulder_at |
          "fails": [3, 7] X marks collected on the way | "rain": true
  chart:  "chart": {"from": 0, "to": 1000000, "prefix": "$", "label": "AT 8% A YEAR", "gap": "$800,000 GAP",
                    "other": 190000} exponential line drawn over the scene, a second flat line for the late starter
  top:    "big": "$1,000,000" gold sunrise at the top of the stairs, YOU cheers
  crowd:  "voices": ["STAY", "TOO RISKY", ...] people around YOU talk at him | "mute": 2.0 the mute icon silences them
  calendar: "days": [1, 365], "cal_label": "DAY", "bars": 6, "bars_label": "6 MONTHS" a calendar page flips, two
          hourglasses run, progress bars fill
Grandpa may talk blunt (owner 2026-12-09 "he can talk rough"): masked words only (sh*t, d*mn, f*ck), never in the
hook scene, the title or the caption (YouTube limits ads on early or strong swearing).
"""
import math
import cairo
import mono as M
import legend as L

W, H = M.W, M.H
TYPES = ("escape",)
SHOTS = ("wheel", "choice", "climb", "chart", "top", "crowd", "calendar")
GF = 1415                            # Grandpa's floor: his GRANDPA label stays above the Shorts bottom band (1490)
BASE = 1130                          # ground line of the picture
GOLD = M.ACCENT
ease, ease_out, clamp, back = M.ease, M.ease_out, M.clamp, M.back


def _mix(a, b, p):
    return a + (b - a) * p


def glow_line(ctx, fn, a=1.0, lw=3.0, col=(1, 1, 1)):
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for wd, al in ((lw + 14, 0.06), (lw + 6, 0.14), (lw, 1.0)):
        ctx.new_path(); fn(ctx); ctx.set_source_rgba(col[0], col[1], col[2], al * a); ctx.set_line_width(wd); ctx.stroke()
    ctx.restore()


def pill(ctx, txt, cx, y, a=1.0, size=24, col=(1, 1, 1)):
    if a <= 0 or not txt:
        return
    ctx.save(); ctx.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    e = ctx.text_extents(txt); w = e.width + size * 1.6; h = size * 1.9
    M.rrect(ctx, cx - w / 2, y - h / 2, w, h, h / 2); ctx.set_source_rgba(col[0], col[1], col[2], 0.95 * a); ctx.fill()
    ctx.move_to(cx - e.width / 2 - e.x_bearing, y + size * 0.36); ctx.set_source_rgba(0.04, 0.04, 0.05, a); ctx.show_text(txt)
    ctx.restore()


def spot(ctx, x, a=1.0, w=170, col=(1, 1, 1)):
    g = cairo.LinearGradient(0, 260, 0, BASE)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], 0.0); g.add_color_stop_rgba(1, col[0], col[1], col[2], 0.16 * a)
    ctx.save(); ctx.move_to(x - 30, 260); ctx.line_to(x + 30, 260); ctx.line_to(x + w, BASE); ctx.line_to(x - w, BASE); ctx.close_path()
    ctx.set_source(g); ctx.fill(); ctx.restore()
    ctx.save(); ctx.translate(x, BASE + 4); ctx.scale(1, 0.14); ctx.arc(0, 0, w, 0, 6.3); ctx.restore()
    ctx.set_source_rgba(col[0], col[1], col[2], 0.22 * a); ctx.fill()


def figure(ctx, x, floor, k, a, act, gt, face=None, label=None, glow=0.0):
    if glow > 0:
        g = cairo.RadialGradient(x, floor - 110 * k * 1.6, 5, x, floor - 110 * k * 1.6, 220 * k)
        g.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.35 * glow * a); g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
        ctx.save(); ctx.set_source(g); ctx.arc(x, floor - 110 * k * 1.6, 220 * k, 0, 6.3); ctx.fill(); ctx.restore()
    ctx.save(); ctx.translate(x, floor); ctx.scale(k, k); ctx.translate(-x, -M.FLOOR)
    M.pawn(ctx, x, 1.0, a, "pawn", act, gt, face_kind=face)
    ctx.restore()
    if label:
        pill(ctx, label, x, floor - 300 * k, a, 20)


# ---------------------------------------------------------------- the caption: words light up while they are said
def karaoke(ctx, line, t, dur, a=1.0):
    if not line:
        return
    words = line.split(" ")
    ctx.save(); ctx.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    size = 46; ctx.set_font_size(size)
    maxw = 900; lines = [[]]; wcur = 0
    sp = ctx.text_extents("a a").x_advance - 2 * ctx.text_extents("a").x_advance
    for wd in words:
        key = wd.startswith("*")
        s_ = 66 if key else size; ctx.set_font_size(s_)
        ww = ctx.text_extents(wd.replace("*", "")).x_advance
        if wcur + ww > maxw and lines[-1]:
            lines.append([]); wcur = 0
        lines[-1].append((wd, ww, s_)); wcur += ww + sp
    y = 300
    n = len(words); i = 0
    speed = max(0.6, dur * 0.7)
    for ln in lines:
        tw = sum(w for _, w, _ in ln) + sp * (len(ln) - 1)
        x = W / 2 - tw / 2
        lh = max(s for _, _, s in ln)
        for wd, ww, s_ in ln:
            on = clamp((t - 0.1 - i / n * speed) / 0.15)
            key = wd.startswith("*")
            ctx.set_font_size(s_); ctx.move_to(x, y + lh * 0.8)
            if key:
                ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], a * (0.25 + 0.75 * on))
            else:
                c = 0.42 + 0.58 * on
                ctx.set_source_rgba(c, c, c, a)
            ctx.show_text(wd.replace("*", ""))
            if key and on > 0:
                ctx.rectangle(x, y + lh * 0.95, ww * on, 5); ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], a); ctx.fill()
            x += ww + sp; i += 1
        y += lh * 1.15
    ctx.restore()


# ---------------------------------------------------------------- shots
def shot_wheel(ctx, s, t, dur, gt):
    xs = (190, 540, 890); r = 150; cy = BASE - r - 10
    week = s.get("week")
    if week:
        v = _mix(week[0], week[1], ease_out(clamp(t / (dur * 0.8))))
        M.label(ctx, "WEEK", W / 2, 540, 22, 0.9, M.SOFT)
        M.display(ctx, f"{int(v):,}", W / 2, 610, 64, 1.0)
    out_t = s.get("out"); q = clamp((t - out_t) / 1.2) if out_t is not None else 0.0
    for i, x in enumerate(xs):
        hero = i == 1
        a = 1.0 if hero else 0.55
        rot = gt * (2.6 + i * 0.3) * (1 - (q if hero else 0))
        glow_line(ctx, lambda c, x=x: c.arc(x, cy, r, 0, 6.3), a * (0.5 if hero and q else 1.0), 3.2)
        ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.3 * a); ctx.set_line_width(2)
        for k in range(10):
            an = rot + k * math.pi / 5
            ctx.move_to(x + math.cos(an) * 18, cy + math.sin(an) * 18); ctx.line_to(x + math.cos(an) * (r - 4), cy + math.sin(an) * (r - 4))
        ctx.stroke(); ctx.restore()
        glow_line(ctx, lambda c, x=x: (c.move_to(x - 60, BASE), c.line_to(x, cy), c.line_to(x + 60, BASE)), a * 0.7, 3)
        tick = (s.get("wheels") or ["", "", ""])[i]
        if tick:
            ctx.save(); M.rrect(ctx, x - 92, cy - r - 86, 184, 58, 6); ctx.set_source_rgba(0.04, 0.06, 0.05, 0.95); ctx.fill_preserve()
            ctx.set_source_rgba(1, 1, 1, 0.5 * a); ctx.set_line_width(2); ctx.stroke(); ctx.restore()
            M.label(ctx, tick, x, cy - r - 46, 30, a, (0.45, 0.95, 0.6), track=0.02)
            M.label(ctx, "SALARY", x, cy - r - 18, 14, a * 0.7, M.SOFT)
        if hero and q > 0:
            fx = _mix(x, x + 40, ease(q)); fl = BASE - 10 + (1 - ease(q)) * -10 - math.sin(q * math.pi) * 120
            figure(ctx, fx, fl + 10, 0.62, 1.0, "jump" if q < 1 else s.get("act", "wave"), gt, s.get("face", "shock" if q < 1 else "happy"),
                   "YOU", glow=ease(q))
        else:
            figure(ctx, x, cy + r - 6, 0.5, a, "run", gt + i, s.get("face", "tired") if hero else "tired", "YOU" if hero else None)


def shot_choice(ctx, s, t, dur, gt):
    if s.get("door"):
        dx = 760
        g = cairo.LinearGradient(0, BASE - 330, 0, BASE)
        g.add_color_stop_rgba(0, 1, 0.92, 0.7, 0.9); g.add_color_stop_rgba(1, 1, 0.85, 0.55, 0.7)
        ctx.save(); ctx.rectangle(dx - 80, BASE - 330, 160, 330); ctx.set_source(g); ctx.fill(); ctx.restore()
        gl = cairo.RadialGradient(dx, BASE - 160, 20, dx, BASE - 160, 420)
        gl.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.22); gl.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
        ctx.save(); ctx.set_source(gl); ctx.paint(); ctx.restore()
        pill(ctx, s["door"], dx, BASE - 380, 1.0, 22, (0.95, 0.4, 0.36))
        figure(ctx, _mix(300, 640, ease(clamp((t - 0.6) / (dur * 0.7)))), BASE, 0.62, 1.0, "walk", gt, s.get("face", "worried"), "YOU")
    if s.get("toggle") is not None:
        on = ease(clamp((t - s["toggle"]) / 0.35)); cx, cy = W / 2, 760
        ctx.save(); M.rrect(ctx, cx - 130, cy - 60, 260, 120, 60)
        ctx.set_source_rgba(_mix(0.2, GOLD[0], on), _mix(0.2, GOLD[1], on), _mix(0.22, GOLD[2] * 0.6, on), 1); ctx.fill(); ctx.restore()
        ctx.save(); ctx.arc(_mix(cx - 70, cx + 70, on), cy, 50, 0, 6.3); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill(); ctx.restore()
        M.label(ctx, "LATER", cx - 230, cy + 8, 26, 1 - 0.6 * on, M.SOFT)
        M.label(ctx, "NOW", cx + 220, cy + 8, 30, 0.4 + 0.6 * on, GOLD)
        if not s.get("door"):
            figure(ctx, W / 2, BASE, 0.62, 1.0, s.get("act", "point" if on > 0.5 else "idle"), gt, s.get("face", "proud" if on > 0.5 else "worried"), "YOU")
    if s.get("cards"):
        cards = s["cards"]; n = len(cards)
        for i, c in enumerate(cards):
            y = 600 + i * 112; a = ease(clamp((t - 0.15 - i * 0.55) / 0.3))
            if a <= 0:
                continue
            ctx.save(); M.rrect(ctx, 250, y - 44, 580, 88, 12); ctx.set_source_rgba(0.05, 0.05, 0.06, 0.95 * a); ctx.fill_preserve()
            ctx.set_source_rgba(1, 1, 1, 0.75 * a); ctx.set_line_width(2.4); ctx.stroke(); ctx.restore()
            M.label(ctx, "I'LL START", 290, y - 14, 15, a * 0.7, M.SOFT, anchor="l")
            M.label(ctx, c, 290, y + 20, 32, a, (1, 1, 1), track=0.08, anchor="l")
            last_ok = s.get("last_ok") and i == n - 1
            k = ease(clamp((t - 0.55 - i * 0.55) / 0.25))
            ctx.save(); ctx.arc(780, y, 22, 0, 6.3); ctx.set_source_rgba(1, 1, 1, 0.8 * a); ctx.set_line_width(2.4); ctx.stroke(); ctx.restore()
            if k > 0 and not last_ok:
                ctx.save(); ctx.set_source_rgba(0.95, 0.4, 0.36, a); ctx.set_line_width(4)
                ctx.move_to(290, y + 8); ctx.line_to(_mix(290, 560, k), y + 8); ctx.stroke()
                ctx.move_to(770, y - 10); ctx.line_to(790, y + 10); ctx.move_to(790, y - 10); ctx.line_to(770, y + 10); ctx.stroke(); ctx.restore()
            elif k > 0:
                ctx.save(); ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], a); ctx.set_line_width(4)
                ctx.move_to(768, y); ctx.line_to(778, y + 10); ctx.line_to(794, y - 10); ctx.stroke(); ctx.restore()


def stairs_path(p):
    """point on the staircase (bottom-left to top-right) at progress p."""
    return _mix(120, 900, p), _mix(BASE, 560, p)


def shot_climb(ctx, s, t, dur, gt):
    steps = 16
    for i in range(steps):
        x0, y0 = stairs_path(i / steps); x1, y1 = stairs_path((i + 1) / steps)
        glow_line(ctx, lambda c, x0=x0, y0=y0, x1=x1, y1=y1: (c.move_to(x0, y0), c.line_to(x0, y1), c.line_to(x1, y1)), 0.85, 3)
    xe, ye = stairs_path(1.0)
    g = cairo.RadialGradient(xe + 40, ye - 60, 10, xe + 40, ye - 60, 360)
    g.add_color_stop_rgba(0, 1, 0.85, 0.45, 0.35); g.add_color_stop_rgba(1, 1, 0.85, 0.45, 0)
    ctx.save(); ctx.set_source(g); ctx.paint(); ctx.restore()
    if s.get("rain"):
        ctx.save(); ctx.set_source_rgba(0.75, 0.82, 1, 0.35); ctx.set_line_width(2)
        for i in range(60):
            x = (i * 97) % W; y = 380 + ((gt * 700 + i * 131) % 820)
            ctx.move_to(x, y); ctx.line_to(x - 8, y + 26)
        ctx.stroke(); ctx.restore()
    pr = s.get("progress", [0.1, 0.4])
    p = _mix(pr[0], pr[1], ease(clamp(t / (dur * 0.85))))
    fails = s.get("fails")
    if fails:
        nf = int(round(_mix(fails[0], fails[1], clamp(t / (dur * 0.8)))))
        for i in range(nf):
            fp = p * (i + 1) / (nf + 1)
            fx, fy = stairs_path(fp)
            ctx.save(); ctx.set_source_rgba(0.95, 0.4, 0.36, 0.9); ctx.set_line_width(4)
            ctx.move_to(fx - 10, fy - 40); ctx.line_to(fx + 10, fy - 20); ctx.move_to(fx + 10, fy - 40); ctx.line_to(fx - 10, fy - 20); ctx.stroke(); ctx.restore()
        M.label(ctx, f"FAILS: {nf}", 230, 640, 26, 0.9, (0.95, 0.5, 0.45), anchor="l")
    x, y = stairs_path(p)
    bo = s.get("boulder")
    hit = 0.0
    if bo:
        q = clamp((t - s.get("boulder_at", 0.6)) / 1.4)
        if q > 0:
            bp = _mix(1.0, p + 0.08, ease_out(min(1, q * 1.2)))
            bx, by = stairs_path(bp); r = 70
            ctx.save(); ctx.translate(bx, by - r); ctx.rotate(-q * 8)
            ctx.arc(0, 0, r, 0, 6.3); ctx.set_source_rgba(0.12, 0.12, 0.14, 1); ctx.fill_preserve()
            ctx.set_source_rgba(1, 1, 1, 0.85); ctx.set_line_width(3); ctx.stroke(); ctx.restore()
            M.label(ctx, bo, bx, by - r + 8, 22, 1.0, (1, 1, 1), track=0.1)
            hit = 1.0 if q > 0.8 else 0.0
    act = s.get("act", "slump" if hit else "walk")
    figure(ctx, x, y, 0.5, 1.0, act, gt, s.get("face", "worried" if hit else "angry"), "YOU")


def shot_chart(ctx, s, t, dur, gt):
    c = s.get("chart") or {}
    x0, x1, y0, y1 = 140, 940, BASE - 40, 760
    glow_line(ctx, lambda k: (k.move_to(x0, y1 - 20), k.line_to(x0, y0), k.line_to(x1 + 20, y0)), 0.6, 2.4)
    q = ease(clamp(t / (dur * 0.75)))
    top = float(c.get("to", 1)); other = float(c.get("other", 0))
    def curve(k, frac, height):
        n = 60
        for i in range(n + 1):
            u = i / n * frac
            yy = y0 - (y0 - y1) * height * (math.exp(4 * u) - 1) / (math.e ** 4 - 1)
            (k.move_to if i == 0 else k.line_to)(_mix(x0, x1, u), yy)
    if other:
        glow_line(ctx, lambda k: curve(k, q, other / top), 0.6, 3, M.SOFT)
    glow_line(ctx, lambda k: curve(k, q, 1.0), 1.0, 4, GOLD)
    v = _mix(float(c.get("from", 0)), top, ((math.exp(4 * q) - 1) / (math.e ** 4 - 1)))
    M.display(ctx, "*" + M.fmt_num(v, c.get("prefix", "")) + "*", W / 2, 610, 84, 1.0)
    if c.get("label"):
        M.label(ctx, c["label"], W / 2, 680, 22, 0.9, M.SOFT)
    if other and q > 0.95:
        M.label(ctx, M.fmt_num(other, c.get("prefix", "")), x1 - 30, y0 - (y0 - y1) * other / top - 30, 28, 1.0, M.SOFT)
    if c.get("gap") and q > 0.9:
        pill(ctx, c["gap"], x1 - 160, (y1 + y0 - (y0 - y1) * other / top) / 2, ease(clamp((t - dur * 0.7) / 0.4)), 22, GOLD)
    # YOU stops at 60% of the axis: further right it stood on the end of the grey line and hid the `other` number
    figure(ctx, _mix(x0 + 20, x1 - 40, q * 0.6), y0, 0.42, 1.0, s.get("act", "walk" if q < 0.95 else "cheer"), gt, s.get("face"), "YOU")


def shot_top(ctx, s, t, dur, gt):
    g = cairo.RadialGradient(W / 2, BASE - 200, 30, W / 2, BASE - 200, 760)
    g.add_color_stop_rgba(0, 1, 0.85, 0.45, 0.55 * ease(clamp(t / 1.0))); g.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
    ctx.save(); ctx.set_source(g); ctx.paint(); ctx.restore()
    sun = ease(clamp(t / 1.4))
    ctx.save(); ctx.arc(W / 2, BASE - 60 - 220 * sun, 90, 0, 6.3); ctx.set_source_rgba(1, 0.86, 0.5, 0.9 * sun); ctx.fill(); ctx.restore()
    ctx.save(); ctx.rectangle(0, BASE - 60, W, H - BASE + 60); ctx.set_source_rgba(0, 0, 0, 1); ctx.fill(); ctx.restore()
    glow_line(ctx, lambda c: (c.move_to(80, BASE - 60), c.line_to(W - 80, BASE - 60)), 1.0, 3)
    if s.get("big"):
        M.display(ctx, "*" + s["big"] + "*", W / 2, 640, 110, ease(clamp((t - 0.4) / 0.5)))
    figure(ctx, W / 2, BASE - 60, 0.66, 1.0, s.get("act", "cheer"), gt, s.get("face", "proud"), "YOU", glow=1.0)


def bubble(ctx, txt, x, y, a):
    if a <= 0:
        return
    ctx.save(); ctx.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(18)
    e = ctx.text_extents(txt); w = e.width + 28
    M.rrect(ctx, x - w / 2, y - 22, w, 40, 14); ctx.set_source_rgba(0.06, 0.06, 0.07, 0.95 * a); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.8 * a); ctx.set_line_width(2); ctx.stroke()
    ctx.move_to(x - 6, y + 18); ctx.line_to(x, y + 30); ctx.line_to(x + 6, y + 18); ctx.set_source_rgba(1, 1, 1, 0.8 * a); ctx.stroke()
    ctx.move_to(x - e.width / 2 - e.x_bearing, y + 5); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(txt); ctx.restore()


def shot_crowd(ctx, s, t, dur, gt):
    """YOU alone in the spotlight, everybody around talks at you; the mute icon silences them."""
    spot(ctx, W / 2, 1.0, 150)
    mute = s.get("mute"); mq = ease(clamp((t - mute) / 0.4)) if mute is not None else 0.0
    pos = [(150, 0.9), (300, 0.78), (780, 0.78), (930, 0.9)]
    says = s.get("voices") or []
    for i, (x, k) in enumerate(pos):
        figure(ctx, x, BASE - 30, 0.38 * k, 0.55 * (1 - 0.5 * mq), "talk", gt + i, "angry" if i % 2 else "confused")
        if i < len(says):
            bubble(ctx, says[i], x, BASE - 260 - (i % 2) * 40, ease(clamp((t - 0.2 - i * 0.35) / 0.3)) * (1 - mq))
    figure(ctx, W / 2, BASE, 0.6, 1.0, s.get("act", "idle"), gt, s.get("face", "worried" if mq < 0.5 else "proud"), "YOU", glow=mq)
    if mq > 0:
        cx, cy = W / 2, 640
        ctx.save(); ctx.set_source_rgba(1, 1, 1, mq); ctx.move_to(cx - 60, cy - 20); ctx.line_to(cx - 30, cy - 20); ctx.line_to(cx, cy - 50)
        ctx.line_to(cx, cy + 50); ctx.line_to(cx - 30, cy + 20); ctx.line_to(cx - 60, cy + 20); ctx.close_path(); ctx.fill()
        ctx.set_line_width(7); ctx.move_to(cx + 25, cy - 25); ctx.line_to(cx + 75, cy + 25); ctx.move_to(cx + 75, cy - 25); ctx.line_to(cx + 25, cy + 25); ctx.stroke(); ctx.restore()


def shot_calendar(ctx, s, t, dur, gt):
    """an hourglass, a calendar page flipping day after day, and progress bars filling month by month."""
    d0, d1 = s.get("days", [1, 365])
    q = clamp(t / (dur * 0.85)); day = int(_mix(d0, d1, q))
    cx, cy = W / 2, 720
    ctx.save(); M.rrect(ctx, cx - 110, cy - 120, 220, 230, 18); ctx.set_source_rgba(0.97, 0.97, 0.98, 1); ctx.fill(); ctx.restore()
    ctx.save(); M.rrect(ctx, cx - 110, cy - 120, 220, 60, 18); ctx.set_source_rgba(0.12, 0.12, 0.14, 1); ctx.fill(); ctx.restore()
    M.label(ctx, s.get("cal_label", "DAY"), cx, cy - 80, 22, 1.0, (1, 1, 1))
    ctx.save(); ctx.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(100)
    tx = str(day); e = ctx.text_extents(tx); ctx.move_to(cx - e.width / 2 - e.x_bearing, cy + 70); ctx.set_source_rgba(0.06, 0.06, 0.08, 1); ctx.show_text(tx); ctx.restore()
    for sx in (-1, 1):                        # hourglasses on both sides, sand running
        hx = cx + sx * 250; hy = cy
        glow_line(ctx, lambda c, hx=hx: (c.move_to(hx - 50, hy - 90), c.line_to(hx + 50, hy - 90), c.line_to(hx, hy), c.line_to(hx + 50, hy + 90),
                                         c.line_to(hx - 50, hy + 90), c.line_to(hx, hy), c.close_path()), 0.9, 3)
        top = 1 - ((t * 0.4 + (0 if sx < 0 else 0.5)) % 1.0)
        ctx.save(); ctx.move_to(hx - 46 * top, hy - 84 * top); ctx.line_to(hx + 46 * top, hy - 84 * top); ctx.line_to(hx, hy); ctx.close_path()
        ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], 0.9); ctx.fill(); ctx.restore()
        b = 1 - top
        ctx.save(); ctx.move_to(hx - 50 * b, hy + 90); ctx.line_to(hx + 50 * b, hy + 90); ctx.line_to(hx, hy + 90 - 80 * b); ctx.close_path()
        ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], 0.9); ctx.fill(); ctx.restore()
    n = s.get("bars", 6)
    for i in range(n):
        x = 150 + i * (780 / n); w = 780 / n - 16
        f = clamp(q * n - i)
        ctx.save(); M.rrect(ctx, x, BASE - 30, w, 26, 8); ctx.set_source_rgba(1, 1, 1, 0.75); ctx.set_line_width(2); ctx.stroke(); ctx.restore()
        if f > 0:
            ctx.save(); M.rrect(ctx, x + 3, BASE - 27, (w - 6) * f, 20, 6); ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], 1); ctx.fill(); ctx.restore()
    if s.get("bars_label"):
        M.label(ctx, s["bars_label"], W / 2, BASE + 30, 22, 0.9, M.SOFT)
    figure(ctx, _mix(160, 900, q), BASE - 40, 0.4, 1.0, s.get("act", "walk"), gt, s.get("face", "proud"), None)


DRAW = {"wheel": shot_wheel, "choice": shot_choice, "climb": shot_climb, "chart": shot_chart, "top": shot_top,
        "crowd": shot_crowd, "calendar": shot_calendar}


def draw(ctx, scene, t, dur, style, gt):
    ctx.set_source_surface(M.background()); ctx.paint()
    dk = ease((t - scene["dim_at"]) / 0.7) if "dim_at" in scene else 0.0
    ctx.push_group()
    DRAW.get(scene.get("shot", "wheel"), shot_wheel)(ctx, scene, t, dur, gt)
    pic = ctx.pop_group(); ctx.set_source(pic); ctx.paint_with_alpha(1 - 0.75 * dk)
    if scene.get("pill"):
        pill(ctx, scene["pill"], W / 2, 250 if not scene.get("line") else 470, ease(clamp(t / 0.3)), 22)
    if scene.get("title"):
        for i, ln in enumerate(scene["title"]):
            M.display(ctx, ln, W / 2, M.title_y({}, 262) + i * 84, 72, 1.0 if scene.get("hook") else ease(t / 0.4), maxw=1000)
    elif scene.get("line") and not scene.get("punch"):
        karaoke(ctx, scene["line"], t, dur, 1 - dk)
    if scene.get("punch"):
        for i, ln in enumerate(scene["punch"]):
            a = ease((t - scene.get("punch_at", 0.3) - i * 0.7) / 0.45)
            if a > 0:
                M.display(ctx, ln, W / 2, M.title_y({}, 262) + i * 78, 60, a, maxw=1000)
    ctx.save(); ctx.translate(0, GF - M.FLOOR)
    L.rocking_grandpa(ctx, 190, 0.7, 1.0, gt, bool(scene.get("say")) and t > scene.get("say_at", 0.4))
    ch = scene.get("child", "sit")
    L.sitting_child(ctx, 450, 0.66, 1.0, gt, phone=ch == "phone", down=ease((t - 0.6) / 0.8) if ch == "down" else 0.0)
    ctx.restore()
    if scene.get("say"):
        M.say_bubble(ctx, scene["say"], 290, GF - 176, ease((t - scene.get("say_at", 0.4)) / 0.35))
    if scene.get("slogan"):
        sa = ease((t - scene.get("slogan_at", 1.4)) / 0.5); n = len(scene.get("punch") or [])
        for i, ln in enumerate(scene["slogan"]):
            if sa > 0:
                M.display(ctx, ln, W / 2, M.title_y({}) + n * 80 + 30 + i * 70, 58, sa, maxw=960)
    if scene.get("note"):
        M.note(ctx, scene["note"], 0.8, left=290)   # the GRANDPA label sits on the same row


def sfx_events(scene, dur, first=False):
    ev = [(0.02, "boom", 0.5)] if scene.get("hook") else []
    sh = scene.get("shot", "wheel")
    if sh == "wheel":
        ev += [(0.1 + i * 0.5, "step", 0.12) for i in range(int(dur / 0.5))]
        if scene.get("out") is not None:
            ev += [(scene["out"], "whoosh", 0.3), (scene["out"] + 1.1, "sparkle", 0.3)]
    if scene.get("toggle") is not None:
        ev.append((scene["toggle"], "pop", 0.4))
    for i, _ in enumerate(scene.get("cards") or []):
        ev.append((0.55 + i * 0.55, "buzz" if not (scene.get("last_ok") and i == len(scene["cards"]) - 1) else "ding", 0.24))
    if scene.get("door"):
        ev.append((0.6, "door", 0.3))
    if scene.get("boulder"):
        ev += [(scene.get("boulder_at", 0.6), "rise", 0.25), (scene.get("boulder_at", 0.6) + 1.2, "boom", 0.35)]
    if sh == "climb":
        ev += [(0.2 + i * 0.4, "step", 0.14) for i in range(int(dur / 0.4))]
    if sh == "chart":
        ev += [(0.2, "rise", 0.3), (dur * 0.75, "cash", 0.35)]
    if sh == "crowd":
        ev += [(0.2 + i * 0.35, "pop", 0.16) for i in range(len(scene.get("voices") or []))]
        if scene.get("mute") is not None:
            ev.append((scene["mute"], "boom", 0.3))
    if sh == "calendar":
        ev += [(0.1 + i * 0.25, "tick", 0.16) for i in range(int(dur / 0.25))]
    if sh == "top":
        ev += [(0.4, "chime", 0.4), (0.5, "sparkle", 0.3)]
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
        if s.get("shot", "wheel") not in SHOTS: errs.append(p + "escape shot, one of " + ", ".join(SHOTS))
        if len(s.get("say", "")) > 60: errs.append(p + "escape say max 60 chars")
        if len(s.get("line", "")) > 90: errs.append(p + "escape line max 90 chars")
        if s.get("face") and s["face"] not in M.FACES: errs.append(p + "escape face, one of " + ", ".join(M.FACES))
        if s.get("act") and s["act"] not in M.ACTS: errs.append(p + "escape act, one of " + ", ".join(M.ACTS))
        if s.get("hook"):
            import re as _re
            txt = " ".join([s.get("say", ""), s.get("line", "")] + list(s.get("title") or []))
            if _re.search(r"\*\*|[a-z]\*[a-z]", txt, _re.I): errs.append(p + "escape: no (masked) swearing in the hook scene")
        for kk in ("say", "line"):
            if _bad(s.get(kk, "")): errs.append(p + "escape %s: swear words must be masked (sh*t, d*mn, f*ck)" % kk)


def _bad(txt):
    import re as _re
    return bool(_re.search(r"\b(shit|damn|fuck\w*|bitch|ass)\b", txt or "", _re.I))
