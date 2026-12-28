"""film3d.comp: puts the finished film together: grade, captions, plates, bubbles, sound.

python comp.py CLIPS ANCHORS voice.pkl sound.wav OUT.mp4 [--still SHOT:FRAME ...]
CLIPS/s1.mp4 ..., ANCHORS/a1.json ... (film.py --anchors)"""
import json
import math
import os
import pickle
import subprocess
import sys

import cv2
import numpy as np
import skia

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cut                                                                    # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 60
CREAM, GOLD, INK = 0xFFF6E9CE, 0xFFF2B743, 0xFF17100C
TF = {k: skia.Typeface.MakeFromFile(os.path.join(HERE, "fonts", v)) for k, v in dict(serif="PlayfairDisplay-Black.ttf", deco="Limelight-Regular.ttf", sans="Poppins-Bold.ttf").items()}
CAP_Y = 1440
SNOW = 62.0                                                                    # brightness of a summer picture in shot 5
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))


def sm(a, b, x):
    u = clamp((x - a) / (b - a)); return u * u * (3 - 2 * u)


def pop(t, d=.30):
    """0 -> 1 with a small overshoot"""
    return 0.0 if t <= 0 else 1 - math.exp(-t * 15) * math.cos(t * 17)


def P(c, a=1.0, stroke=0, **k):
    p = skia.Paint(AntiAlias=True, Color=c); p.setAlphaf(p.getAlphaf() * clamp(a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeJoin(skia.Paint.kRound_Join)
    if "blur" in k:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, k["blur"]))
    if "shader" in k:
        p.setShader(k["shader"])
    return p


def font(k, s):
    f = skia.Font(TF[k], s); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f


def gold(y0, y1):
    return skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [0xFFFFE9AE, 0xFFF0B440, 0xFFB9761C, 0xFFF3C566], [0, .45, .62, 1])


def line(c, s, x, y, f, col, a=1.0, out=0.0, shader=None, track=0.0):
    """centred text with an ink edge; track = extra space between letters"""
    w = f.measureText(s) + track * max(0, len(s) - 1); x0 = x - w / 2; parts = [(s, x0)] if not track else []
    if track:
        for ch in s:
            parts.append((ch, x0)); x0 += f.measureText(ch) + track
    for q, X in parts:
        if out:
            c.drawString(q, X, y + out * .35, f, P(0xFF000000, .55 * a, out * 1.25, blur=6)); c.drawString(q, X, y, f, P(INK, a, out))
        c.drawString(q, X, y, f, P(col, a, shader=shader) if shader else P(col, a))
    return w


# ------------------------------------------------------------------ captions
def chunks(words, t0):
    """phrases of even length, cut at the punctuation, never a lonely last word"""
    out, cur, ph = [], [], []
    for w, a, b in words:
        cur.append((w, float(a) + t0, float(b) + t0))
        if w[-1] in ".,?!":
            ph.append(cur); cur = []
    for p in ph + ([cur] if cur else []):
        size = lambda q: sum(len(x[0]) + 1 for x in q) - 1; best = {0: (0.0, [])}
        for j in range(1, len(p) + 1):
            best[j] = min(((best[i][0] + (size(p[i:j]) / 20.0) ** 2 * .6 + .8 + (9 if size(p[i:j]) > 21 and j - i > 1 else 0) + (.8 if j - i == 1 and len(p) > 1 else 0), best[i][1] + [p[i:j]]) for i in range(max(0, j - 5), j)), key=lambda z: z[0])
        out += best[len(p)][1]
    return out


def captions(c, CH, t):
    for j, ch in enumerate(CH):
        a, b = ch[0][1] - .05, (ch[-1][2] + .28 if j + 1 == len(CH) else min(ch[-1][2] + .28, CH[j + 1][0][1] - .05))
        if a <= t < b:
            size = 88; f = font("serif", size); sp = 28; ws = [f.measureText(w) for w, *_ in ch]; tot = sum(ws) + sp * (len(ws) - 1)
            if tot > 880:
                size *= 880 / tot; f = font("serif", size); ws = [f.measureText(w) for w, *_ in ch]; tot = sum(ws) + sp * (len(ws) - 1)
            k = .92 + .08 * pop(t - a); c.save(); c.translate(W / 2, CAP_Y); c.scale(k, k); x = -tot / 2
            for (w, s, e), ww in zip(ch, ws):
                on = s - .03 <= t < e + .03; c.save(); c.translate(x + ww / 2, 0); z = 1 + .07 * (sm(s - .03, s + .06, t) * (1 - sm(e - .02, e + .10, t))); c.scale(z, z); line(c, w, 0, 0, f, GOLD if on else CREAM, 1, 15); c.restore(); x += ww + sp
            c.restore()


# ------------------------------------------------------------------ plates, tags, bubbles
def plate(c, x, y, w, h, a=1.0, r=10):
    """dark lacquer with a double gold rule"""
    R = skia.Rect.MakeXYWH(x - w / 2, y - h / 2, w, h); c.drawRoundRect(R.makeOffset(0, 10), r, r, P(0xFF000000, .50 * a, blur=16)); c.drawRoundRect(R, r, r, P(0xFF140D0A, .86 * a)); g = gold(y - h / 2, y + h / 2)
    q = P(0xFFFFFFFF, a, 5, shader=g); c.drawRoundRect(R.makeInset(7, 7), r * .7, r * .7, q); q = P(0xFFFFFFFF, a * .8, 1.8, shader=g); c.drawRoundRect(R.makeInset(15, 15), r * .5, r * .5, q)


def diamond(c, x, y, s, a=1.0):
    p = skia.Path(); p.moveTo(x, y - s); p.lineTo(x + s * .8, y); p.lineTo(x, y + s); p.lineTo(x - s * .8, y); p.close(); c.drawPath(p, P(0xFFFFFFFF, a, shader=gold(y - s, y + s)))


def title(c, rows, y, t, end, size=92):
    """an art deco title card"""
    if not (t < end):
        return
    a = 1 - sm(end - .18, end, t); f = font("deco", size); w = max(f.measureText(r) for r in rows) + 130; h = size * 1.16 * len(rows) + 74; k = 1 + .015 * t; c.save(); c.translate(W / 2, y); c.scale(k, k); plate(c, 0, 0, w, h, a)
    for i, r in enumerate(rows):
        by = -h / 2 + 37 + size * 1.16 * i + size * .92; line(c, r, 0, by, f, 0xFFFFFFFF, a, 0, gold(by - size * .75, by))
    [diamond(c, s * (w / 2), 0, 17, a) for s in (-1, 1)]; c.restore()


def tag(c, at, rows, t, t0, t1, side=0, col=CREAM):
    if not t0 < t < t1 or at is None:
        return
    k = pop(t - t0); a = clamp((t - t0) / .08) * (1 - sm(t1 - .12, t1, t)); f1, f2 = font("sans", 34), font("deco", 54); w = max(f1.measureText(rows[0]), f2.measureText(rows[1])) + 62; h = 132; x = clamp(at[0] + side, w / 2 + 50, W - w / 2 - 50); y = max(at[1] - 92, 520); c.save(); c.translate(x, y + h / 2); c.scale(k, k); c.translate(0, -h / 2)
    R = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h); p = skia.Path(); p.addRoundRect(R, 12, 12); q = skia.Path(); dx = clamp(at[0] - x, -w / 2 + 40, w / 2 - 40); q.moveTo(dx - 16, h / 2 - 2); q.lineTo(dx, h / 2 + 24); q.lineTo(dx + 16, h / 2 - 2); q.close(); p = skia.Op(p, q, skia.PathOp.kUnion_PathOp)
    c.save(); c.translate(0, 9); c.drawPath(p, P(0xFF000000, .5 * a, blur=12)); c.restore(); c.drawPath(p, P(0xFF140D0A, .90 * a)); c.drawPath(p, P(0xFFFFFFFF, a, 4, shader=gold(-h / 2, h / 2))); line(c, rows[0], 0, -h / 2 + 48, f1, CREAM, a, 0, None, 4); line(c, rows[1], 0, -h / 2 + 106, f2, 0xFFFFFFFF, a, 0, gold(-h / 2 + 62, -h / 2 + 106)); c.restore()


def bubble(c, at, rows, t, t0, t1, dx=0.0, size=66, dy=0.0):
    """speech: cream paper, ink edge, a tail that points to the mouth's side of the head"""
    if not t0 < t < t1 or at is None:
        return
    k = pop(t - t0); a = 1 - sm(t1 - .10, t1, t); f = font("serif", size); w = max(f.measureText(r) for r in rows) + 84; h = size * 1.12 * len(rows) + 56; hx, hy = at[0], at[1]; x = clamp(hx + dx, w / 2 + 48, W - w / 2 - 48); y = max(250 + h / 2, hy - 66 - h / 2 + dy); tx = clamp(hx - x, -w / 2 + 52, w / 2 - 52)
    c.save(); c.translate(x + tx, y + h / 2 + 30); c.scale(k, k); c.rotate((1 - k) * 8); c.translate(-tx, -h / 2 - 30); R = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h); p = skia.Path(); r = min(h / 2, 52); p.addRoundRect(R, r, r); q = skia.Path(); q.moveTo(tx - 24, h / 2 - 6); q.quadTo(tx - 6, h / 2 + 18, tx + clamp(hx - x - tx, -30, 30), h / 2 + 44); q.quadTo(tx + 22, h / 2 + 18, tx + 24, h / 2 - 6); q.close(); p = skia.Op(p, q, skia.PathOp.kUnion_PathOp)
    c.save(); c.translate(0, 10); c.drawPath(p, P(0xFF000000, .45 * a, blur=14)); c.restore(); c.drawPath(p, P(0xFFF9EED6, a)); c.drawPath(p, P(INK, a, 7))
    for i, s in enumerate(rows):
        line(c, s, 0, -h / 2 + 28 + size * 1.12 * i + size * .84, f, INK, a)
    c.restore()


def stamp(c, at, t, t0, size=60, deg=-9):
    if t < t0 or at is None or not (-60 < at[0] < W + 60):
        return
    u = t - t0; k = 1 + 1.6 * math.exp(-u * 26); a = clamp(u / .05) * .96; f = font("deco", size); w = f.measureText("SOLD") + size * .6; h = size * 1.32; c.save(); c.translate(at[0], at[1]); c.rotate(deg); c.scale(k, k); R = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h); c.drawRoundRect(R, 8, 8, P(0xFFF6E9CE, a * .94)); c.drawRoundRect(R, 8, 8, P(0xFFA4161A, a, 7)); c.drawRoundRect(R.makeInset(9, 9), 4, 4, P(0xFFA4161A, a, 2.4)); line(c, "SOLD", 0, size * .36, f, 0xFFA4161A, a); c.restore()


# ------------------------------------------------------------------ what lies over each shot
SWAP = lambda j: .10 + 3.55 * (j / 20) ** .92
BOUGHT = [(25, .55), (27, 1.05), (29, 1.55), (31, 2.05), ("THEATER", 2.45), ("PHARMACY", 2.85), ("FURNITURE", 3.2)]


def small_plate(c, rows, y, t, t0, t1, size=66, red=None):
    """a date or a counter on dark lacquer; the word "red" stays crayon red"""
    if not t0 < t < t1:
        return
    a = sm(t0, t0 + .10, t) * (1 - sm(t1 - .14, t1, t)); z = .90 + .10 * pop(t - t0); f = font("deco", size); g = font("sans", size * .42); c.save(); c.translate(W / 2, y); c.scale(z, z); top = rows[0] if len(rows) > 1 else None; s = rows[-1]; parts = s.split(" "); sp = f.measureText(" ") * 1.1; w = sum(f.measureText(p) for p in parts) + sp * (len(parts) - 1); w0 = max(w, (g.measureText(top) + 4 * (len(top) - 1)) if top else 0) + 96; h = size * 1.62 + (size * .56 if top else 0); plate(c, 0, 0, w0, h, a); by = h / 2 - size * .48; x = -w / 2
    if top:
        line(c, top, 0, -h / 2 + size * .80, g, CREAM, a, 0, None, 4)
    for p in parts:
        q = f.measureText(p); line(c, p, x + q / 2, by, f, 0xFFE2382C if p == red else 0xFFFFFFFF, a, 0, None if p == red else gold(by - size * .75, by)); x += q + sp
    c.restore()


def over_dad(c, k, t, at):
    """second film: the years, the three "Later.", the counters, LATER struck out"""
    if k == 21:
        small_plate(c, ["1983"], 250, t, -.5, 1.75, 84)
    if k == 22:
        small_plate(c, ["43 YEARS LATER"], 158, t, .10, 1.42, 78, "LATER")
    if k in (23, 24, 25):
        bubble(c, at("GRANDPA"), ["Later."], t, .24, 2.0, {23: -30, 24: 60, 25: 20}[k], 92)
    if k == 26:
        u = sm(.15, 1.45, t); n = int(round(lerp_(168, 300, u))); small_plate(c, ["HER NOTES", "LATER × %d" % n], 268, t, .10, 9, 88 + (5 * math.exp(-(t - 1.45) * 9) if t > 1.45 else 0), "LATER")
    if k == 29:
        n = 300 if t < 1.02 else 299; small_plate(c, ["AFTERNOONS LEFT", "%d" % n], 268, t, .10, 9, 96 + (9 * math.exp(-(t - 1.02) * 9) if t > 1.02 else 0))
    if k == 30:
        f = font("deco", 150); y = 330; w = f.measureText("LATER"); a = sm(.18, .42, t); q = sm(1.55, 1.75, t); dim = 1 - .45 * q; c.drawString("LATER", W / 2 - w / 2, y + 6, f, P(0xFF000000, .7 * a, 14, blur=9)); c.drawString("LATER", W / 2 - w / 2, y, f, P(0xFFF6E9CE, a * dim)); s = sm(1.02, 1.26, t)
        if s > 0:                                                               # her red crayon through the word
            p = skia.Path(); m = 34
            for j in range(m + 1):
                u = j / m * s; x_ = W / 2 - w / 2 - 34 + (w + 68) * u; y_ = y - 50 + 15 * math.sin(u * 7) - 16 * u
                p.moveTo(x_, y_) if j == 0 else p.lineTo(x_, y_)
            z = P(0xFFD8281E, 1, 21); z.setStrokeCap(skia.Paint.kRound_Cap); c.drawPath(p, P(0xFF000000, .5, 25, blur=7)); c.drawPath(p, z)
        if t > 1.60:
            z = pop(t - 1.60); f = font("deco", 196); w = f.measureText("TODAY"); c.save(); c.translate(W / 2, y + 196); c.scale(z, z); c.drawString("TODAY", -w / 2, 7, f, P(0xFF000000, .8, 18, blur=11)); c.drawString("TODAY", -w / 2, 0, f, P(0xFFFFFFFF, 1, shader=gold(-146, 0))); c.restore(); line(c, "GRANDPA KNOWS", W / 2, y + 268, font("sans", 38), CREAM, sm(2.0, 2.4, t), 7, None, 10)


def flakes(c, t, count=110, seed=1, wind=70, k=1.0):
    """light snow drawn over the picture: three depths, small and soft, each at its own pace"""
    r = np.random.default_rng(seed); X, Y, Z, Q = r.uniform(0, 1, (4, count))
    for x, y, z, q in zip(X, Y, Z, Q):
        v = 210 + 330 * z; yy = (y * 2100 + v * t) % 2100 - 90; xx = (x * 1300 + wind * (.5 + z) * t + 16 * math.sin(t * 1.4 + q * 6.3)) % 1300 - 110; R = (1.8 + 4.2 * z * z) * k; d = v / 60 * .5
        p = P(0xFFE9F0FF, .38 + .42 * z, 2 * R, blur=.6 + R * .30); p.setStrokeCap(skia.Paint.kRound_Cap); c.drawLine(xx, yy, xx - wind / 60 * .5, yy - d, p)


def over_chairs(c, k, t, at):
    """third film: Sundays counted, the bet, "You're late.", forty feet"""
    if k == 31:
        small_plate(c, ["EVERY SUNDAY", "1 MAN. 2 DINNERS."], 215, t, .12, 3.05, 74)
    if k == 32:
        j = min(8, int(t / .355)); d = t - j * .355; small_plate(c, ["SUNDAYS WAITING", "%d" % (52 * (j + 1))], 222, t, -.5, 9, 104 + 12 * math.exp(-d * 15))
    if k == 33:
        small_plate(c, ["SAME BOOTH. ONE SHAKE.", "1958"], 215, t, -.5, 9, 92)
    if k == 34 and t > 1.80:                                                    # the hand is down: four dollars
        u = t - 1.80; z = 1 + 1.5 * math.exp(-u * 24); f = font("deco", 250); w = f.measureText("$4"); c.save(); c.translate(W / 2, 640); c.rotate(-5 + 2 * math.exp(-u * 8)); c.scale(z, z); a = clamp(u / .05); c.drawString("$4", -w / 2, 8, f, P(0xFF000000, .8 * a, 20, blur=12)); c.drawString("$4", -w / 2, 0, f, P(0xFFFFFFFF, a, shader=gold(-186, 0))); c.restore()
    if k == 36:
        bubble(c, at("BROTHER"), ["You're late."], t, 4.30, 9, -90, 88)
    if k == 39:
        flakes(c, t, 120, 4)
    if k == 37:
        bubble(c, at("BROTHER"), ["Best of three?"], t, .62, 9, -60, 82)
    if k == 38:
        f = font("deco", 176); y = 292; t -= 1.80
        for j, r in enumerate(("40 FEET",)):
            w = f.measureText(r); a = sm(0, .22, t); z = .9 + .1 * pop(t); c.save(); c.translate(W / 2, y); c.scale(z, z); c.drawString(r, -w / 2, 7, f, P(0xFF000000, .8 * a, 18, blur=11)); c.drawString(r, -w / 2, 0, f, P(0xFFFFFFFF, a, shader=gold(-132, 0))); c.restore()
        line(c, "HE WAS IN THE WINDOW ALL ALONG", W / 2, y + 78, font("sans", 42), CREAM, sm(.40, .70, t), 8, None, 2); line(c, "GRANDPA KNOWS", W / 2, y + 140, font("sans", 32), 0xFFF2B743, sm(.7, 1.0, t), 7, None, 10)


def zzz(c, at, t, t0, t1):
    """he sleeps (he says)"""
    for j in range(8):
        u = (t - t0 - j * .62) / 1.5
        if 0 < u < 1 and t0 <= t0 + j * .62 < t1 and at is not None:
            f = font("deco", 54 + 60 * u); a = sm(0, .15, u) * (1 - sm(.65, 1, u)); x, y = at[0] + 70 + 90 * u + 16 * math.sin(u * 7), at[1] - 40 - 230 * u; c.save(); c.translate(x, y); c.rotate(-8 + 14 * u); c.drawString("Z", 0, 5, f, P(0xFF000000, .7 * a, 12, blur=8)); c.drawString("Z", 0, 0, f, P(CREAM, a)); c.restore()


def total(c, v, y, t, size=190, a=1.0):
    """the sum, counted up in gold"""
    s = "${:,}".format(int(v)); f = font("deco", size); w = f.measureText(s); z = 1 + .05 * math.sin(t * 40) * (v < 31200); c.save(); c.translate(W / 2, y); c.scale(z, z); c.drawString(s, -w / 2, 8, f, P(0xFF000000, .85 * a, 22, blur=13)); c.drawString(s, -w / 2, 0, f, P(0xFFFFFFFF, a, shader=gold(-size * .75, 0))); c.restore()


FRIDAYS = (1961, 1965, 1968, 1972, 1976, 1980, 1983, 1987, 1991)


def over_theft(c, k, t, at):
    """fourth film: Fridays counted, the bank, the lion"""
    if k == 41:
        small_plate(c, ["EVERY FRIDAY NIGHT", "MINUS $20"], 215, t, .30, 3.2, 92); zzz(c, at("GRANDPA"), t, -.9, 1.2); zzz(c, at("GRANDPA"), t, 2.25, 9)
    if k == 42:
        j = min(8, int(t / .345)); d = t - j * .345; small_plate(c, ["%s FRIDAYS" % "{:,}".format(max(1, 52 * (FRIDAYS[j] - 1961))), "%d" % FRIDAYS[j]], 222, t, -.5, 9, 104 + 12 * math.exp(-d * 15))
    if k == 46 and t > 1.97:
        total(c, 31200 * min(1, (t - 1.97) / 2.1) ** .8 // 20 * 20, 330, t, 190, sm(1.97, 2.10, t))
    if k == 47:
        total(c, 31200, 330, t, 190); g = font("sans", 44); line(c, "1,560 FRIDAYS  x  $20", W / 2, 410, g, CREAM, sm(.10, .30, t), 8, None, 4)
    if k == 48:
        f = font("deco", 132); t -= 1.90
        for j, r in enumerate(("SHE WASN'T", "STEALING.")):
            w = f.measureText(r); a = sm(.10 * j, .22 + .10 * j, t); y = 290 + 142 * j; c.drawString(r, W / 2 - w / 2, y + 7, f, P(0xFF000000, .8 * a, 18, blur=11)); c.drawString(r, W / 2 - w / 2, y, f, P(0xFFFFFFFF, a, shader=gold(y - 100, y)))
        line(c, "GRANDPA KNOWS", W / 2, 508, font("sans", 34), 0xFFF2B743, sm(.5, .8, t), 7, None, 10)


lerp_ = lambda a, b, u: a + (b - a) * u


def over_lake(c, k, t, at):
    """fifth film: no hook, 468 Sundays, what he practiced, the answer"""
    if k == 51:
        small_plate(c, ["9 YEARS OF FISHING", "NO HOOK"], 215, t, .30, 9, 100)
    if k in (52, 53):
        u = t + (0 if k == 52 else 2.05); j = min(9, max(0, int((u - .10) / .37))); d = u - .10 - j * .37; small_plate(c, ["%d SUNDAYS" % (52 * j if j else 1), "FISH: 0"], 215, t, .05 if k == 52 else -.5, 9, 96 + 9 * math.exp(-max(0, d) * 15))
    if k == 54:
        bubble(c, at("BOY"), [". . ."], t, 1.36, 2.02, -70, 88); bubble(c, at("DAD"), [". . ."], t, 1.90, 2.52, 30, 88)
    if k == 57:
        bubble(c, at("DAD"), ["Son, how", "was school?"], t, .14, 1.22, 120, 70); bubble(c, at("DAD"), ["Son, I am", "proud of you."], t, 2.18, 9, 130, 74)
    if k == 58:
        bubble(c, at("GRANDPA"), ["School was", "good, Dad."], t, 2.72, 9, 120, 78)
    if k == 59:
        f = font("deco", 132)
        for j, r in enumerate(("HE WASN'T", "FISHING.")):
            w = f.measureText(r); a = sm(.10 * j, .20 + .10 * j, t - .12); y = 290 + 142 * j; c.drawString(r, W / 2 - w / 2, y + 7, f, P(0xFF000000, .8 * a, 18, blur=11)); c.drawString(r, W / 2 - w / 2, y, f, P(0xFFFFFFFF, a, shader=gold(y - 100, y)))
        line(c, "GRANDPA KNOWS", W / 2, 508, font("sans", 34), 0xFFF2B743, sm(.4, .7, t), 7, None, 10)


def slam(c, s, y, t, size=230, a=1.0):
    """a number or a word that lands with a bang"""
    z = 1 + 1.5 * math.exp(-t * 24); f = font("deco", size); w = f.measureText(s); size *= min(1, 900 / w); f = font("deco", size); w = f.measureText(s); a *= clamp(t / .05); c.save(); c.translate(W / 2, y); c.rotate(-4 + 2 * math.exp(-t * 8)); c.scale(z, z); c.drawString(s, -w / 2, 8, f, P(0xFF000000, .8 * a, 20, blur=12)); c.drawString(s, -w / 2, 0, f, P(0xFFFFFFFF, a, shader=gold(-size * .72, 0))); c.restore()


def struck(c, word, new, t, y=330):
    """a word crossed out by hand, the right one lands under it"""
    f = font("deco", 150); w = f.measureText(word); size = 150 * min(1, 820 / w); f = font("deco", size); w = f.measureText(word); a = sm(0, .24, t); dim = 1 - .45 * sm(.95, 1.15, t); c.drawString(word, W / 2 - w / 2, y + 6, f, P(0xFF000000, .7 * a, 14, blur=9)); c.drawString(word, W / 2 - w / 2, y, f, P(CREAM, a * dim)); s = sm(.40, .64, t)
    if s > 0:
        p = skia.Path()
        for j in range(35):
            u = j / 34 * s; x_ = W / 2 - w / 2 - 34 + (w + 68) * u; y_ = y - size * .33 + 15 * math.sin(u * 7) - 16 * u; p.moveTo(x_, y_) if j == 0 else p.lineTo(x_, y_)
        z = P(0xFFD8281E, 1, 21); z.setStrokeCap(skia.Paint.kRound_Cap); c.drawPath(p, P(0xFF000000, .5, 25, blur=7)); c.drawPath(p, z)
    if new and t > 1.0:
        z = pop(t - 1.0); f = font("deco", 190); w = f.measureText(new); f = font("deco", 190 * min(1, 880 / w)); w = f.measureText(new); c.save(); c.translate(W / 2, y + 190); c.scale(z, z); c.drawString(new, -w / 2, 7, f, P(0xFF000000, .8, 18, blur=11)); c.drawString(new, -w / 2, 0, f, P(0xFFFFFFFF, 1, shader=gold(-142, 0))); c.restore()


def ending(c, rows, sub, t):
    """the last words of the film and whose they are"""
    size = min([132] + [132 * 900 / font("deco", 132).measureText(r) for r in rows]); f = font("deco", size); y = 290
    # a soft shade behind the words: signs of the set must not mix with them
    k = sm(0, .30, t); g = skia.GradientShader.MakeLinear([(0, 90), (0, 620)], [0, P(0xFF000000, .78 * k).getColor(), P(0xFF000000, .78 * k).getColor(), 0], [0, .22, .62, 1]); c.drawRect(skia.Rect.MakeLTRB(0, 90, W, 620), skia.Paint(Shader=g))
    for j, r in enumerate(rows):
        w = f.measureText(r); a = sm(.10 * j, .22 + .10 * j, t); y = 290 + (size + 10) * j; c.drawString(r, W / 2 - w / 2, y + 7, f, P(0xFF000000, .8 * a, 18, blur=11)); c.drawString(r, W / 2 - w / 2, y, f, P(0xFFFFFFFF, a, shader=gold(y - size * .76, y)))
    y += 62
    if sub:
        line(c, sub, W / 2, y, font("sans", min(42, 42 * 900 / font("sans", 42).measureText(sub))), CREAM, sm(.30, .60, t), 8, None, 2); y += 58
    line(c, "GRANDPA KNOWS", W / 2, y, font("sans", 34), 0xFFF2B743, sm(.5, .8, t), 7, None, 10)


def along(K, t):
    """the value of [[second, value], ...] at t"""
    if t <= K[0][0]:
        return K[0][1]
    for (a, x), (b, y) in zip(K, K[1:]):
        if t <= b:
            return x + (y - x) * (t - a) / max(1e-6, b - a)
    return K[-1][1]


def duel(c, l, r, t, t0, t1, fmt="$%d", ev=None):
    """two counters side by side; the numbers run along their own keys [[second, value], ...], the bigger one turns gold and grows"""
    if not t0 < t < t1:
        return
    v = [along(l[1], t), along(r[1], t)]; a = sm(t0, t0 + .10, t) * (1 - sm(t1 - .14, t1, t)); z = .90 + .10 * pop(t - t0); lead = clamp((v[1] - v[0]) / max(1, max(v)) * 2.2) - clamp((v[0] - v[1]) / max(1, max(v)) * 2.2)
    for s, (name, _), x, w in ((-1, l, v[0], -lead), (1, r, v[1], lead)):
        big = 1 + .10 * max(0, w); txt = fmt.replace("%d", "{:,}".format(int(round(x)))); last = fmt.replace("%d", "{:,}".format(int(max(q[1] for q in (l if s < 0 else r)[1])))); size = min(96, 96 * 372 / font("deco", 96).measureText(last)); f = font("deco", size); c.save(); c.translate(W / 2 + s * 247, 236); c.scale(z * big, z * big); plate(c, 0, 0, 446, 196, a); line(c, name, 0, -38, font("sans", min(40, 40 * 380 / (font("sans", 40).measureText(name) + 4 * len(name)))), CREAM, a, 0, None, 4); line(c, txt, 0, 62, f, 0xFFFFFFFF, a, 0, gold(62 - size * .75, 62) if w > .02 or lead == 0 else P_SILVER(62 - size * .75, 62)); c.restore()
    if ev:                                                                      # the year between the two
        e = max(q[0] for q in l[1] + r[1]); small_plate(c, [str(int(round(ev[0] + (ev[1] - ev[0]) * clamp((t - t0) / max(.05, e - t0)))))], 400, t, t0, t1, 74)


def P_SILVER(y0, y1):
    return skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [0xFFF4F1EA, 0xFFC4BDB0, 0xFF857C70, 0xFFD6CFC2], [0, .45, .62, 1])


def over_kit(c, k, t, at):
    """what the film's data ask for; the words are in GYARTAS.md"""
    import adat
    for j, o in enumerate(adat.of(k)[1].get("over", [])):
        kind, t0 = o[0], o[1]; rows = lambda v: [v] if isinstance(v, str) else list(v)
        if kind in ("plate", "name"):
            x = o[4] if len(o) > 4 and isinstance(o[4], dict) else {}; r = rows(o[3]); size = x.get("size", 92); f = font("deco", size); g = font("sans", size * .42); m = max([f.measureText(r[-1])] + [g.measureText(q) + 4 * len(q) for q in r[:-1]]); small_plate(c, r, x.get("y", 215) if kind == "plate" else 1235, t, t0, o[2], size * min(1, 840 / m) * (1 if kind == "plate" else .8), x.get("red"))
        elif kind == "count":                                                    # ["count", t0, t1, words, from, to, {"fmt", "until", "step"}]
            x = o[6] if len(o) > 6 and isinstance(o[6], dict) else {}; a, b = o[4], o[5]; e = x.get("until", o[2] - .25); num = (lambda v: "%d" % v) if x.get("plain") else (lambda v: "{:,}".format(int(v))); head = [str(int(round(x["ev"][0] + (x["ev"][1] - x["ev"][0]) * clamp((t - t0) / max(.05, e - t0)))))] if x.get("ev") else rows(o[3])
            if x.get("keys"):                                                   # the number follows its own way, [[second, value], ...]
                small_plate(c, head + [x.get("fmt", "%d").replace("%d", num(round(along(x["keys"], t), x.get("round", 0))))], x.get("y", 222), t, t0, o[2], 104); continue
            u = clamp((t - t0) / max(.05, e - t0)); st = x.get("step", 1); v = a + round((b - a) * u / st) * st; v = b if u >= 1 else v; n = max(1, abs(b - a) / st); d = (u * n) % 1 / n * (e - t0) if u < 1 else t - e; small_plate(c, head + [x.get("fmt", "%d").replace("%d", num(v))], x.get("y", 222), t, t0, o[2], 104 + (12 * math.exp(-d * 15) if n < 40 else 0))
        elif kind == "duel":                                                     # ["duel", t0, t1, [words, [[sec, value], ...]], [words, [...]], {"fmt"}]
            duel(c, o[3], o[4], t, t0, o[2], (o[5] if len(o) > 5 else {}).get("fmt", "$%d"), (o[5] if len(o) > 5 else {}).get("ev"))
        elif kind == "say":
            h = at(o[3]); x = o[5] if len(o) > 5 and isinstance(o[5], dict) else {}; r = rows(o[4]) if len(o) > 4 else ["..."]; dx = x.get("dx", 0 if h is None else (-70 if h[0] > W * .55 else 70)); bubble(c, h, r, t, t0, o[2], dx, x.get("size", 84 if max(map(len, r)) < 13 else 70))
        elif kind == "tag":
            tag(c, at(o[3]), [o[3], o[4]] if isinstance(o[4], str) else rows(o[4]), t, t0, o[2], 0)
        elif kind == "title" and t >= t0:
            r = rows(o[3]); title(c, r, 330, t - t0, o[2] - t0, min(92, 92 * 820 / max(font("deco", 92).measureText(q) for q in r)))
        elif kind == "big" and t0 <= t < o[2]:
            slam(c, o[3], 400, t - t0, 230, 1 - sm(o[2] - .12, o[2], t))
        elif kind == "strike" and t0 <= t < o[2]:
            struck(c, o[3], o[4] if len(o) > 4 else None, t - t0)
        elif kind == "zzz":
            zzz(c, at(o[3]), t, t0, o[2])
        elif kind == "end" and t >= t0:
            ending(c, rows(o[2]), o[3] if len(o) > 3 else None, t - t0)
        elif kind == "flakes":
            flakes(c, t, int(120 * o[1]), 4 + k % 9)


def over(c, k, i, A):
    t = i / FPS; at = lambda n: (A[n][min(i, len(A[n]) - 1)] if A and n in A else None)
    if k >= 100:
        return over_kit(c, k, t, at)
    if k > 50:
        return over_lake(c, k, t, at)
    if k > 40:
        return over_theft(c, k, t, at)
    if k > 30:
        return over_chairs(c, k, t, at)
    if k > 20:
        return over_dad(c, k, t, at)
    if k == 1:
        title(c, ["SAME PAY.", "SAME STREET."], 372, t, 1.95); tag(c, at("FLASH"), ["MY NEIGHBOR", "$600 A WEEK"], t, .10, 1.95, -30); tag(c, at("GRANDPA"), ["ME", "$600 A WEEK"], t, .28, 1.95, 30)
    if k == 2:
        bubble(c, at("FLASH"), ["NEW CAR!!"], t, 2.02, 3.04, -40, 78)
    if k == 3:
        bubble(c, at("FLASH"), ["Poor guy."], t, 2.74, 3.72, 0, 70)
    if k == 5:
        y = 1 + sum(SWAP(j) <= t for j in range(1, 20)); d = min([t - SWAP(j) for j in range(20) if SWAP(j) <= t], default=9); z = 1 + .10 * math.exp(-d * 16)
        c.save(); c.translate(W / 2, 250); c.scale(z, z); f = font("deco", 118); w = f.measureText("YEAR 20") + 120; plate(c, 0, 0, w, 178); line(c, "YEAR %d" % y, 0, 42, f, 0xFFFFFFFF, 1, 0, gold(-50, 42)); c.restore()
        [stamp(c, at("H%s" % n), t, s, clamp(900 / max(6, at("H%s" % n)[2]), 13, 74) if at("H%s" % n) else 50, -9 + 5 * (j % 3)) for j, (n, s) in enumerate(BOUGHT)]
        c.save(); c.translate(W / 2, 408); plate(c, 0, 0, 884, 104, .95); f1, f2 = font("sans", 28), font("deco", 46); c.drawRect(skia.Rect.MakeXYWH(-1.5, -30, 3, 60), P(0xFFFFFFFF, .9, shader=gold(-30, 30)))
        for x, nm, v, zz in ((-221, "HIM", "%d CAR%s" % (y, "" if y == 1 else "S"), z), (217, "ME", "1 TRUCK", 1.0)):
            w1, w2 = f1.measureText(nm) + 3 * (len(nm) - 1), f2.measureText(v); x0 = x - (w1 + 20 + w2) / 2; line(c, nm, x0 + w1 / 2, 11, f1, CREAM, 1, 0, None, 3); c.save(); c.translate(x0 + w1 + 20 + w2 / 2, 0); c.scale(zz, zz); line(c, v, 0, 18, f2, 0xFFFFFFFF, 1, 0, gold(-20, 18)); c.restore()
        c.restore()
    if k == 9:
        bubble(c, at("FLASH"), ["Now THAT's", "a rich man!"], t, 1.42, 3.30, 60, 72)
    if k == 12:
        t *= 1.7
        rows = ["REAL MONEY", "IS QUIET."]; f = font("deco", 122); n = 0; y0 = 352
        for r_, s in enumerate(rows):
            w = f.measureText(s) + 4 * (len(s) - 1); x = W / 2 - w / 2
            for ch in s:
                a = sm(.18 + n * .035, .40 + n * .035, t); y = y0 + r_ * 140 + 16 * (1 - a); c.drawString(ch, x, y + 5, f, P(0xFF000000, .75 * a, 14, blur=9)); c.drawString(ch, x, y, f, P(0xFFFFFFFF, a, shader=gold(y - 92, y))); x += f.measureText(ch) + 4; n += 1
        u = sm(.75, 1.2, t); [c.drawRect(skia.Rect.MakeXYWH(W / 2 + s * 24 - (330 * u if s < 0 else 0), y0 + 206, 330 * u, 4), P(0xFFFFFFFF, u, shader=gold(y0 + 200, y0 + 212))) for s in (-1, 1)]; diamond(c, W / 2, y0 + 208, 15 * u, u); line(c, "GRANDPA KNOWS", W / 2, y0 + 268, font("sans", 38), CREAM, sm(.95, 1.3, t), 7, None, 10)


# ------------------------------------------------------------------ colour
def curve3(r, g, b, con=.10, lift=(0, 0, 0)):
    x = np.arange(256) / 255.0; s = x + con * (x - .5) * 4 * x * (1 - x); return [np.clip((l + (1 - l) * s * m) * 255, 0, 255).astype(np.uint8) for m, l in zip((r, g, b), lift)]


GRADE = {1: curve3(1.05, 1.0, .93, .12, (.004, .002, .008)), 6: curve3(.94, 1.0, 1.10, .12, (0, .004, .016)), 8: curve3(1.04, .99, .92, .16, (.006, .002, .004)), 9: curve3(1.03, 1.0, .97, .08), 24: curve3(.93, 1.0, 1.12, .12, (0, .003, .014)), 25: curve3(.97, 1.0, 1.05, .16), 32: curve3(1.05, 1.02, .98, .03, (.014, .012, .018)), 35: curve3(1.0, 1.05, 1.12, .05, (.008, .013, .024)), 30: curve3(1.07, 1.0, .88, .14, (.006, .002, 0)), 12: curve3(1.02, 1.0, .99, .12, (0, .002, .008))}
LOOK = {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 6, 7: 6, 8: 8, 10: 8, 11: 8, 9: 9, 12: 12, 21: 1, 22: 6, 23: 1, 24: 24, 25: 25, 26: 8, 27: 8, 28: 1, 29: 8, 30: 30, 31: 32, 32: 32, 33: 30, 34: 32, 35: 35, 36: 32, 37: 32, 38: 32, 39: 35, 41: 32, 42: 32, 43: 32, 44: 35, 45: 32, 46: 9, 47: 9, 48: 8, 51: 9, 52: 9, 53: 24, 54: 1, 55: 1, 56: 1, 57: 9, 58: 30, 59: 1}
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = ((xx - W / 2) / (W * .78)) ** 2 + ((yy - H * .47) / (H * .66)) ** 2; VIG = cv2.merge([(255 * np.clip(1.0 - .46 * np.clip(d - .18, 0, 1), 0, 1)).astype(np.uint8)] * 3); del yy, xx, d
GR = [cv2.merge([np.clip(cv2.GaussianBlur(np.random.default_rng(s).normal(0, 1, (H, W)).astype(np.float32), (0, 0), .7) * 5.2 + 128, 0, 255).astype(np.uint8)] * 3) for s in range(5)]


EASE = {38: (84, 121, .855)}                                                    # shot: from picture, to picture, brightness after it


def look_of(k):
    """the colours of a shot: from the table, or those of its place"""
    if k < 100:
        return LOOK[k]
    if k not in LOOK:
        import adat
        from helyek import PLACES
        q = adat.of(k)[1]; LOOK[k] = q.get("grade") or {"night": 6, "snow": 35, "cold": 24, "storm": 24}.get(q.get("opts", {}).get("ido") if PLACES[q["place"]]["grade"] not in (8, 32) else None) or PLACES[q["place"]]["grade"]
    return LOOK[k]


def grade(f, k, i):
    """f: rgb uint8; glow of the lights, colour of the time, dark corners, a breath of grain"""
    q = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA); hi = cv2.subtract(q, (150, 150, 150, 0)); hi = cv2.GaussianBlur(hi, (0, 0), 14); f = cv2.scaleAdd(cv2.resize(hi, (W, H), interpolation=cv2.INTER_LINEAR), .55, f) if False else cv2.addWeighted(f, 1.0, cv2.resize(hi, (W, H), interpolation=cv2.INTER_LINEAR), .60, 0)
    if k in EASE and EASE[k][0] < i <= EASE[k][1]:                             # a step of the light becomes a slow change before it
        f = cv2.convertScaleAbs(f, alpha=1 + (EASE[k][2] - 1) * sm(EASE[k][0], EASE[k][1], i))
    if k == 5:                                                                # twenty winters in two seconds: the snow must not flash
        m = float(q.mean()); f = cv2.convertScaleAbs(f, alpha=(SNOW / m) ** .62) if m > SNOW else f
    L = GRADE[look_of(k)]; f = cv2.merge([cv2.LUT(ch, l) for ch, l in zip(cv2.split(f), L)]); f = cv2.multiply(f, VIG, scale=1 / 255.0); g = GR[(i * 3) % 5]; return cv2.addWeighted(f, 1.0, g, .55, -128 * .55)


def paint(f, k, i, A, CH, T, plain=False):
    f = f if plain else grade(f, k, i); rgba = np.dstack([f, np.full((H, W), 255, np.uint8)]); s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), rgba, W * 4); c = s.getCanvas(); over(c, k, i, A); captions(c, CH, T); s.flushAndSubmit(); return np.ascontiguousarray(rgba[..., :3])


def frames(path, a=0, n=None):
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", "%.4f" % (a / FPS), "-i", path] + (["-frames:v", str(n)] if n else []) + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    p.stdout.close(); p.wait()


def words(voice):
    v = pickle.load(open(voice, "rb")); return [ch for ws, s in zip(v["words"], cut.STARTS) for ch in chunks(ws, s)]


def clip(clips, k):
    """(file, number of its first picture inside the shot, step)"""
    p = os.path.join(clips, "s%d.json" % k); q = json.load(open(p)) if os.path.exists(p) else {}; return os.path.join(clips, "s%d.mp4" % k), int(q.get("first", 0)), int(q.get("step", 1))


def anchors_of(folder, k):
    p = os.path.join(folder, "a%d.json" % k); return json.load(open(p)) if os.path.exists(p) else {}


def one(job):
    """one shot -> a finished piece"""
    (k, a, n, v, at), clips, anchors, voice, out = job; CH = words(voice); A = anchors_of(anchors, k); cv2.setNumThreads(1); path, first, step = clip(clips, k); assert v % step == 0 and (a - first) % step == 0, (k, a, first, step, v)
    e = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", "-threads", "2", out + ".tmp.mp4"], stdin=subprocess.PIPE); i = 0
    for j, f in enumerate(frames(path, (a - first) // step, n * (v // step))):
        if j % (v // step) == 0:
            e.stdin.write(paint(f, k, a + i * v, A, CH, (at + i) / FPS).tobytes()); i += 1
    e.stdin.close(); e.wait()
    if i < n:
        raise SystemExit("shot %d is too short: %d of %d pictures" % (k, i, n))
    os.replace(out + ".tmp.mp4", out); return k


if __name__ == "__main__":
    clips, anchors, voice, sound, out = sys.argv[1:6]
    if "--still" in sys.argv:
        CH = words(voice)
        for q in sys.argv[sys.argv.index("--still") + 1:]:
            k, i = map(int, q.split(":")); A = anchors_of(anchors, k); path, first, step = clip(clips, k); T = cut.when(k, i / FPS)
            if os.path.exists(path):
                f = next(frames(path, (i - first) // step, 1))
            else:
                f = cv2.cvtColor(cv2.resize(cv2.imread(os.path.join(clips, "s%d_%03d.jpg" % (k, i))), (W, H), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB)
            cv2.imwrite("%s_%d_%03d.jpg" % (out, k, i), cv2.cvtColor(paint(f, k, i, A, CH, -1 if T is None else T), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    else:
        from multiprocessing import get_context
        tmp = out + ".parts"; os.makedirs(tmp, exist_ok=True); jobs = [(q, clips, anchors, voice, os.path.join(tmp, "p%02d.mp4" % j)) for j, q in enumerate(cut.FRAMES)]
        only = os.environ.get("ONLY"); todo = [j for j in jobs if not only or str(j[0][0]) in only.split(",")]
        with get_context("spawn").Pool(4) as pool:
            [print("done", k, flush=True) for k in pool.imap_unordered(one, todo)]
        if not all(os.path.exists(j[-1]) for j in jobs):
            sys.exit("pieces still missing: " + " ".join(str(j[0][0]) for j in jobs if not os.path.exists(j[-1])))
        open(os.path.join(tmp, "l.txt"), "w").write("".join("file 'p%02d.mp4'\n" % j for j in range(len(jobs)))); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-i", os.path.join(tmp, "l.txt"), "-i", sound, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
