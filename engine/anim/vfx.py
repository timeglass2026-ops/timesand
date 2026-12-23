"""anim.vfx: a preset effects kit (owner 2026-12-21: "every Higgsfield-style graphic effect, in our own tool").

Our own 2D versions of the effect presets of AI video apps, made for Grandpa's films. A shot lists them:

  "vfx": [{"name": "light_leak", "t": 0.0, "dur": 1.2}, {"name": "disintegrate", "actor": "frank", "t": 1.5}, ...]

  light_leak    warm film light leaking in from the edge (memories, happy flashes)
  film_burn     the film catches and burns out to white at the end of the effect (a hard memory cut)
  flash         paparazzi / camera-flash pops (fame, money, the big win)
  glitch        RGB split + torn slices (phones, screens, the modern rat race)
  frost         the picture freezes over in blue ice (loneliness, a cold heart)
  disintegrate  an actor turns to golden ash and blows away (someone gone, time lost); needs "actor"
  glow_up       a holy back light + rays bloom behind an actor (the turn, the lesson); needs "actor"
  motes         dust motes drifting in the light (fairy-tale air; on by default indoors at low strength)
  embers        warm sparks rising (pride, fire of youth)
  snow          soft snowfall in front of the scene
  petals        falling rose petals (love, Grandma)
  money_rain    bills fluttering down (spectacular money)
  shatter       an actor cracks and breaks into pieces like porcelain; the shards fly, fall and settle on the
                floor (a life breaking, "too late"); needs "actor"; "from": -1|1 = the side the blow comes from
  glass_break   the whole picture cracks like a pane of glass from a point and falls apart into shards (the
                moment everything changes); "at": [x, y] screen point of the hit (default the centre)

Every entry takes "t" (start, s), "dur" (s) and "amt" (strength, default 1). film.validate rejects unknown names.
"""
import math
import re

import cairo
import numpy as np

from .core import W, H, clamp, ease, noise, rand, smoothstep

NAMES = ("light_leak", "film_burn", "flash", "glitch", "frost", "disintegrate", "glow_up", "motes", "embers",
         "snow", "petals", "money_rain", "words", "shatter", "glass_break")
ACTOR = ("disintegrate", "glow_up", "words", "shatter")
# "words": {"actor": id, "words": ["LATER", "NOT NOW"], "t": 0.5, "every": 0.5, "from": -1|1, "col": "red"|"gold"}
#   hurtful (red) or kind (gold) words fly at a figure and stick in its chest, then fade (silent films)
INDOOR = {"den", "office_boss", "bar", "diner", "home", "apartment", "office", "school", "hospital"}


def problems(spec):
    out = []
    for v in spec.get("vfx") or []:
        nm = v.get("name") if isinstance(v, dict) else v
        if nm not in NAMES:
            out.append("unknown vfx %r (have %s)" % (nm, ", ".join(NAMES)))
        elif nm in ACTOR and not (isinstance(v, dict) and v.get("actor")):
            out.append("vfx %s needs \"actor\"" % nm)
        elif nm in ACTOR and spec.get("actors") is not None and v.get("actor") not in [a.get("id") for a in spec.get("actors", [])]:
            out.append("vfx %s: no actor %r in the shot" % (nm, v.get("actor")))
    return out


def entries(shot):
    """the shot's effects as dicts, plus the defaults (motes indoors)"""
    out = []
    for v in shot.spec.get("vfx") or []:
        d = dict(v) if isinstance(v, dict) else {"name": v}
        if d.get("name") in NAMES:
            if float(d.get("t", 0.0)) < 0:            # "t": -1.0 = one second before the shot ends
                d["_end"] = getattr(shot, "dur", 3.0)
                d["t"] = max(0.0, d["_end"] + float(d["t"]))
            out.append(d)
    if shot.spec.get("motes", True) and shot.set.name in INDOOR and not any(d["name"] == "motes" for d in out):
        out.append({"name": "motes", "amt": 0.75, "auto": True})
    return out


OUTDOOR = {"park", "beach", "station", "cemetery", "rooftop", "street", "stairs"}


def auto(spec, idx, n):
    """owner 2026-12-21 "everything very spectacular, full of experience": a shot with no "vfx" gets effects that
    fit its role and its place ("vfx": [] = none)"""
    if spec.get("vfx") == [] or spec.get("cine") is False or spec.get("auto_vfx") is False:
        return
    have = {(v.get("name") if isinstance(v, dict) else v) for v in spec.get("vfx") or []}
    st = spec.get("set", "den")
    so = st if isinstance(st, dict) else {"name": st}
    name, time_, season = so.get("name"), so.get("time", "day"), so.get("season", "summer")
    actors = [a for a in spec.get("actors", []) if a.get("id")]
    texts = " ".join(str(x.get("box", "")) + str(x.get("big", "")) + str(x.get("suffix", "")) for x in spec.get("text", []))
    out = []
    if spec.get("turn"):
        ta = float(spec.get("turn_at", 0.2))
        out.append({"name": "light_leak", "t": ta, "dur": 1.1, "amt": 0.42})
        hero = next((a for a in actors if not str(a.get("look", "")).startswith("grandpa")), actors[0] if actors else None)
        if hero:
            out.append({"name": "glow_up", "actor": hero["id"], "t": ta + 0.1, "amt": 0.45})
    elif spec.get("keep"):
        out.append({"name": "frost", "t": 0.6, "dur": 2.2, "amt": 0.45} if time_ in ("night", "dusk") or season == "winter"
                   else {"name": "motes", "amt": 1.1})
    if name in OUTDOOR:
        if season == "winter":
            out.append({"name": "snow", "amt": 0.9})
        elif season == "autumn":
            out.append({"name": "petals", "amt": 0.35})
        elif time_ in ("golden", "day"):
            out.append({"name": "motes", "amt": 1.0})
    tr = spec.get("trans")
    tr = tr.get("type") if isinstance(tr, dict) else tr
    if tr in ("bubble", "smoke") and not spec.get("turn"):      # into a memory: warm light leaks in
        out.append({"name": "light_leak", "t": 0.0, "dur": 1.0, "amt": 0.45})
    if re.search(r"\$\s?\d", texts) or (spec.get("fx") or {}).get("coins"):
        out.append({"name": "flash", "t": 0.25, "dur": 1.1, "amt": 0.55})
    if idx == n - 1 and not spec.get("turn"):
        out.append({"name": "embers", "amt": 0.6})
    # owner 2026-12-21 ("törhet szét valami darabokra"): the loss line breaks the picture like glass into the cut
    nar = str(spec.get("narration", "")).lower()
    if (not spec.get("turn") and 0 < idx < n - 1
            and re.search(r"\b(gone|too late|never came|lost (him|her|it|them|everything)|broke|died|left us)\b", nar)):
        out.append({"name": "glass_break", "t": -1.05, "dur": 1.0, "at": [540, 820]})
    out = [d for d in out if d["name"] not in have]
    if out:
        spec["vfx"] = list(spec.get("vfx") or []) + out


def _u(d, t, dur_default):
    t0 = float(d.get("t", 0.0))
    if t0 < 0 and d.get("_end") is not None:
        t0 = float(d["_end"]) + t0
    dur = float(d.get("dur", dur_default))
    return (t - t0) / max(0.05, dur), t0, dur


# ------------------------------------------------------------------ world layer (with the actors)
def world(F, c, g, shot, t, drawn):
    """effects that live in the scene: an actor's ash, an actor's halo"""
    for d in entries(shot):
        nm = d["name"]
        if nm not in ACTOR:
            continue
        a = shot.actors.get(d.get("actor"))
        if a is None:
            continue
        box = _actor_box(a, t)
        if box is None:
            continue
        if nm == "words":
            _words(c, g, d, t, box)
        elif nm == "disintegrate":
            _ash(c, g, d, t, box)
        elif nm == "glow_up":
            _halo(c, g, d, t, box)
        elif nm == "shatter":
            _shatter(c, g, shot, a, d, t)


def actor_alpha(shot, a, t):
    """an actor who disintegrates fades out while the ash flies"""
    k = 1.0
    for d in entries(shot):
        if d["name"] == "disintegrate" and d.get("actor") == a.id:
            u, _, _ = _u(d, t, 2.0)
            k = min(k, 1.0 - smoothstep(0.05, 0.75, u))
        elif d["name"] == "shatter" and d.get("actor") == a.id and t >= float(d.get("t", 0.0)) + SH_CRACK:
            k = 0.0
    return k


def _actor_box(a, t):
    from . import rig
    try:
        J = rig.fk(a.body, a.pose_at(t))
    except Exception:
        return None
    pts = [p for p in J.values() if isinstance(p, (tuple, list)) and len(p) >= 2]
    if not pts:
        return None
    xs = [float(p[0]) for p in pts]
    ys = [float(p[1]) for p in pts]
    hr = a.body.head_r
    return min(xs) - hr * 0.5, min(ys) - hr * 1.2, max(xs) + hr * 0.5, max(ys) + 4


def _ash(c, g, d, t, box):
    u, t0, dur = _u(d, t, 2.0)
    if u < 0 or u > 1.6:
        return
    x0, y0, x1, y1 = box
    n = int(260 * float(d.get("amt", 1.0)))
    wind = float(d.get("wind", 1.0))
    for i in range(n):
        px = x0 + (x1 - x0) * rand(i, 3.1)
        py = y0 + (y1 - y0) * rand(i, 5.7)
        # the ash goes from the top down, like the figure is blown away by the wind
        start = 0.75 * (py - y0) / max(1.0, y1 - y0) * 0.6 + 0.12 * rand(i, 9.3)
        k = (u - start) / 0.9
        if k <= 0 or k > 1:
            continue
        e = ease("quad_out", k)
        dx = wind * (180 + 260 * rand(i, 1.9)) * e + 30 * noise(t * 2 + i, 4.0)
        dy = -(90 + 160 * rand(i, 7.7)) * e + 20 * noise(t * 2.3 + i, 8.0)
        r = (2.2 + 3.5 * rand(i, 2.2)) * (1 - 0.6 * k)
        al = (1 - k) * 0.9
        hot = rand(i, 6.6) < 0.35
        col = (1.0, 0.78, 0.40) if hot else (0.85, 0.80, 0.74)
        c.set_source_rgba(*col, al)
        c.arc(px + dx, py + dy, r, 0, 2 * math.pi)
        c.fill()
        if hot:
            g.set_source_rgba(1.0, 0.65, 0.25, al * 0.8)
            g.arc(px + dx, py + dy, r * 2.4, 0, 2 * math.pi)
            g.fill()


def _words(c, g, d, t, box):
    from .text import V_BOX
    ws = d.get("words") or ["LATER"]
    t0, ev = float(d.get("t", 0.3)), float(d.get("every", 0.55))
    side = -1.0 if float(d.get("from", 1)) < 0 else 1.0
    col = (0.93, 0.16, 0.12) if d.get("col", "red") == "red" else (1.0, 0.80, 0.38)
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, y0 + (y1 - y0) * 0.38
    hold = float(d.get("hold", 2.4))
    for i, w_ in enumerate(ws):
        ti = t0 + i * ev
        u = t - ti
        if u < 0 or u > 0.35 + hold:
            continue
        k = ease("expo_out", clamp(u / 0.35))
        sx = cx + side * (620 + 80 * rand(i, 3.0))
        sy = cy - 260 + 200 * rand(i, 4.0)
        tx = cx + side * (20 + 50 * (i % 2))          # they pile up on him, one above the other
        ty = cy - 150 + i * 72
        x, y = sx + (tx - sx) * k, sy + (ty - sy) * k
        a = 1.0 - smoothstep(0.35 + hold - 0.5, 0.35 + hold, u)
        size = 40 + 8 * rand(i, 7.0)
        c.save()
        c.translate(x, y)
        c.rotate(side * (0.18 - 0.36 * rand(i, 8.0)))
        c.select_font_face(V_BOX, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(size)
        ext = c.text_extents(w_)
        ox = -ext[4] if side > 0 else 0.0
        c.move_to(ox + 3, 4); c.text_path(w_); c.set_source_rgba(0, 0, 0, 0.55 * a); c.fill()
        c.move_to(ox, 0); c.text_path(w_); c.set_source_rgba(*col, a); c.fill_preserve()
        c.set_source_rgba(0.15, 0.02, 0.02, a); c.set_line_width(2.0); c.stroke()
        c.restore()
        g.set_source_rgba(*col, 0.35 * a)
        g.arc(x, y - size * 0.3, size * 1.2, 0, 2 * math.pi)
        g.fill()


def _halo(c, g, d, t, box):
    u, t0, dur = _u(d, t, 2.5)
    if u < 0:
        return
    k = ease("sine_out", clamp(u / 0.4)) * float(d.get("amt", 1.0))
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, y0 + (y1 - y0) * 0.3
    r = max(x1 - x0, y1 - y0) * 0.9
    rg = cairo.RadialGradient(cx, cy, 0, cx, cy, r * 1.6)
    rg.add_color_stop_rgba(0, 1.0, 0.86, 0.55, 0.55 * k)
    rg.add_color_stop_rgba(0.5, 1.0, 0.70, 0.35, 0.18 * k)
    rg.add_color_stop_rgba(1, 1.0, 0.6, 0.3, 0)
    g.set_source(rg)
    g.arc(cx, cy, r * 1.6, 0, 2 * math.pi)
    g.fill()
    for i in range(14):           # slow turning rays
        ang = i / 14 * 2 * math.pi + t * 0.12
        w = 0.06 + 0.04 * rand(i, 2.0)
        g.move_to(cx, cy)
        g.arc(cx, cy, r * (1.8 + 0.6 * rand(i, 4.0)), ang - w, ang + w)
        g.close_path()
        g.set_source_rgba(1.0, 0.80, 0.45, 0.10 * k)
        g.fill()


# ------------------------------------------------------------------ screen layer (over the picture, before the post)
def screen(F, shot, t):
    """particles in front of the scene (screen space, a little parallax with the camera)"""
    cx, cy, z, r = F.cam.at(t)
    with F.screen() as (c, g):
        for d in entries(shot):
            nm = d["name"]
            amt = float(d.get("amt", 1.0))
            u, t0, dur = _u(d, t, 99.0)
            if u < 0 or (u > 1 and "dur" in d):
                continue
            fade = smoothstep(0, 0.4, t - t0) * (1 - smoothstep(dur - 0.4, dur, t - t0) if "dur" in d else 1.0)
            if nm == "motes":
                _motes(c, g, t, amt * fade, cx, cy)
            elif nm == "embers":
                _fall(c, g, t, amt * fade, cx, cy, n=60, up=True, col=(1.0, 0.62, 0.22), glow=True, size=2.6, seed=3)
            elif nm == "snow":
                _fall(c, g, t, amt * fade, cx, cy, n=110, up=False, col=(0.95, 0.96, 1.0), glow=False, size=4.0, seed=5)
            elif nm == "petals":
                _petals(c, t, amt * fade, cx, cy)
            elif nm == "money_rain":
                _bills(c, t, amt * fade, cx, cy, t0)


def _motes(c, g, t, a, cx, cy):
    if a <= 0.01:
        return
    for i in range(70):
        sp = 0.4 + rand(i, 1.0)
        x = (rand(i, 2.0) * W * 1.3 - cx * 0.15 * sp + 25 * math.sin(t * 0.3 * sp + i)) % (W * 1.3) - W * 0.15
        y = (rand(i, 3.0) * H * 1.2 - t * 12 * sp - cy * 0.1 * sp) % (H * 1.2) - H * 0.1
        tw = 0.5 + 0.5 * math.sin(t * (1.2 + rand(i, 4.0)) + i * 1.7)
        rr = 1.4 + 2.6 * rand(i, 5.0) * sp
        c.set_source_rgba(1.0, 0.88, 0.62, 0.55 * a * tw)
        c.arc(x, y, rr, 0, 2 * math.pi); c.fill()
        g.set_source_rgba(1.0, 0.80, 0.50, 0.5 * a * tw)
        g.arc(x / 2, y / 2, rr * 1.8, 0, 2 * math.pi); g.fill()


def _fall(c, g, t, a, cx, cy, n, up, col, glow, size, seed):
    if a <= 0.01:
        return
    for i in range(n):
        sp = 0.5 + rand(i, seed + 1.0)
        vy = (90 + 70 * sp) * (-1 if up else 1)
        x = (rand(i, seed + 2.0) * W * 1.2 + 40 * math.sin(t * 0.8 * sp + i) - cx * 0.2 * sp) % (W * 1.2) - W * 0.1
        y = (rand(i, seed + 3.0) * H * 1.2 + vy * t) % (H * 1.2) - H * 0.1
        rr = size * (0.5 + sp * 0.7)
        al = a * (0.5 + 0.5 * rand(i, seed + 4.0))
        if up:
            al *= 0.5 + 0.5 * math.sin(t * 5 + i)
        c.set_source_rgba(*col, al)
        c.arc(x, y, rr, 0, 2 * math.pi); c.fill()
        if glow:
            g.set_source_rgba(*col, al * 0.9)
            g.arc(x / 2, y / 2, rr * 2.2, 0, 2 * math.pi); g.fill()


def _petals(c, t, a, cx, cy):
    if a <= 0.01:
        return
    for i in range(40):
        sp = 0.5 + rand(i, 11.0)
        x = (rand(i, 12.0) * W * 1.2 + 120 * math.sin(t * 0.7 * sp + i) + 40 * t - cx * 0.2) % (W * 1.2) - W * 0.1
        y = (rand(i, 13.0) * H * 1.2 + 120 * sp * t) % (H * 1.2) - H * 0.1
        c.save(); c.translate(x, y); c.rotate(t * 1.5 * sp + i); c.scale(1.0, 0.45 + 0.4 * math.sin(t * 3 * sp + i))
        c.arc(0, 0, 9 + 6 * sp, 0, 2 * math.pi)
        c.set_source_rgba(0.82 + 0.1 * rand(i, 14.0), 0.18, 0.26, 0.85 * a); c.fill()
        c.restore()


def _bills(c, t, a, cx, cy, t0):
    if a <= 0.01:
        return
    for i in range(46):
        sp = 0.6 + rand(i, 21.0)
        x = (rand(i, 22.0) * W * 1.2 + 90 * math.sin((t - t0) * 1.3 * sp + i) - cx * 0.15) % (W * 1.2) - W * 0.1
        y = -120 + (rand(i, 23.0) * 400 + 260 * sp * (t - t0)) % (H + 300)
        c.save(); c.translate(x, y); c.rotate(math.sin((t - t0) * 2 * sp + i) * 0.9)
        c.scale(1.0, 0.35 + 0.65 * abs(math.sin((t - t0) * 3 * sp + i)))
        c.rectangle(-34, -15, 68, 30); c.set_source_rgba(0.42, 0.62, 0.40, a); c.fill()
        c.rectangle(-28, -10, 56, 20); c.set_source_rgba(0.26, 0.42, 0.26, a); c.set_line_width(2); c.stroke()
        c.arc(0, 0, 7, 0, 2 * math.pi); c.set_source_rgba(0.75, 0.85, 0.65, a * 0.9); c.fill()
        c.restore()


# ------------------------------------------------------------------ post (on the finished picture, after the grade)
_BUF = {}


def _rgb(surf):
    surf.flush()
    return np.ndarray((surf.get_height(), surf.get_width(), 4), np.uint8, surf.get_data(), 0, (surf.get_stride(), 4, 1))


def post(surf, shot, t):
    for d in entries(shot):
        nm = d["name"]
        u, t0, dur = _u(d, t, {"light_leak": 1.4, "film_burn": 0.9, "flash": 1.2, "glitch": 0.6, "frost": 2.0, "glass_break": 1.6}.get(nm, 1.0))
        if u < 0 or u > 1:
            if nm == "frost" and u > 1 and d.get("hold", True):
                u = 1.0
            else:
                continue
        amt = float(d.get("amt", 1.0))
        if nm == "light_leak":
            _leak(surf, u, amt, seed=float(d.get("seed", 1.0)))
        elif nm == "film_burn":
            _burn(surf, u, amt)
        elif nm == "flash":
            _flash(surf, t - t0, dur, amt)
        elif nm == "glitch":
            _glitch(surf, t, u, amt)
        elif nm == "frost":
            _frost(surf, u, amt)
        elif nm == "glass_break":
            _glass(surf, d, t)


def _leak(surf, u, amt, seed=1.0):
    c = cairo.Context(surf)
    c.set_operator(cairo.OPERATOR_ADD)
    k = math.sin(math.pi * clamp(u)) * amt
    side = -1 if rand(int(seed), 2.0) < 0.5 else 1
    x = W * (0.5 + side * (0.75 - 0.9 * u))
    for (dx, dy, rr, col, a) in ((0, -0.2, 0.75, (1.0, 0.45, 0.12), 0.55), (0.18, 0.25, 0.55, (1.0, 0.75, 0.35), 0.45),
                                 (-0.2, 0.05, 0.45, (1.0, 0.25, 0.35), 0.30)):
        px, py = x + dx * W, H * (0.5 + dy)
        rg = cairo.RadialGradient(px, py, 0, px, py, rr * H)
        rg.add_color_stop_rgba(0, *col, a * k)
        rg.add_color_stop_rgba(1, *col, 0)
        c.set_source(rg)
        c.paint()


def _burn(surf, u, amt):
    c = cairo.Context(surf)
    k = ease("quad_in", u) * amt
    c.set_operator(cairo.OPERATOR_ADD)
    rg = cairo.RadialGradient(W * 0.8, H * 0.15, 0, W * 0.8, H * 0.15, H * (0.2 + 1.0 * k))
    rg.add_color_stop_rgba(0, 1.0, 0.95, 0.85, min(1.0, 1.6 * k))
    rg.add_color_stop_rgba(0.5, 1.0, 0.55, 0.15, 0.8 * k)
    rg.add_color_stop_rgba(1, 0.6, 0.1, 0.0, 0)
    c.set_source(rg)
    c.paint()
    if u > 0.75:
        c.set_operator(cairo.OPERATOR_OVER)
        c.set_source_rgba(1.0, 0.97, 0.9, (u - 0.75) / 0.25 * amt)
        c.paint()


def _flash(surf, dt, dur, amt):
    c = cairo.Context(surf)
    c.set_operator(cairo.OPERATOR_ADD)
    for i in range(6):
        tp = dur * (0.08 + 0.16 * i + 0.05 * rand(i, 3.0))
        k = math.exp(-max(0.0, dt - tp) * 22) if dt >= tp else 0.0
        if k < 0.02:
            continue
        px, py = W * (0.15 + 0.7 * rand(i, 5.0)), H * (0.25 + 0.5 * rand(i, 6.0))
        rg = cairo.RadialGradient(px, py, 0, px, py, H * 0.6)
        rg.add_color_stop_rgba(0, 1.0, 1.0, 1.0, 0.9 * k * amt)
        rg.add_color_stop_rgba(0.25, 0.9, 0.95, 1.0, 0.35 * k * amt)
        rg.add_color_stop_rgba(1, 0.8, 0.9, 1.0, 0)
        c.set_source(rg)
        c.paint()


def _glitch(surf, t, u, amt):
    a = _rgb(surf)
    k = math.sin(math.pi * clamp(u)) * amt
    if k < 0.05:
        return
    f = int(t * 24)
    sh = int(14 * k)
    b = a.copy()
    a[:, :, 2] = np.roll(b[:, :, 2], sh, axis=1)          # red right
    a[:, :, 0] = np.roll(b[:, :, 0], -sh, axis=1)         # blue left
    for i in range(int(7 * k) + 1):
        y0 = int(rand(f * 13 + i, 2.0) * (H - 80))
        hh = int(12 + 70 * rand(f * 7 + i, 3.0))
        dx = int((rand(f * 5 + i, 4.0) - 0.5) * 160 * k)
        a[y0:y0 + hh] = np.roll(a[y0:y0 + hh], dx, axis=1)
    surf.mark_dirty()


def _frost(surf, u, amt):
    k = ease("sine_out", clamp(u)) * amt
    c = cairo.Context(surf)
    c.set_operator(cairo.OPERATOR_OVER)
    c.set_source_rgba(0.55, 0.70, 0.95, 0.16 * k)
    c.paint()
    for edge in range(4):                    # ice grows in from the edges
        if edge < 2:
            x = 0 if edge == 0 else W
            lg = cairo.LinearGradient(x, 0, W / 2, 0)
        else:
            y = 0 if edge == 2 else H
            lg = cairo.LinearGradient(0, y, 0, H / 2)
        lg.add_color_stop_rgba(0, 0.88, 0.95, 1.0, 0.65 * k)
        lg.add_color_stop_rgba(0.35 * k + 0.05, 0.80, 0.90, 1.0, 0.0)
        c.set_source(lg)
        c.paint()
    c.set_line_width(1.6)
    for i in range(int(60 * k)):             # frost crystals
        x = W * (rand(i, 1.0) ** 2 if rand(i, 9.0) < 0.5 else 1 - rand(i, 1.0) ** 2)
        y = H * rand(i, 2.0)
        r = 10 + 30 * rand(i, 3.0)
        c.set_source_rgba(0.92, 0.97, 1.0, 0.45 * k)
        for j in range(6):
            ang = j * math.pi / 3 + rand(i, 4.0)
            c.move_to(x, y)
            c.line_to(x + math.cos(ang) * r, y + math.sin(ang) * r)
        c.stroke()


# ------------------------------------------------------------------ shatter (owner 2026-12-21: "nyugodtan törhet szét
# valami darabokra"): the figure as it was at the blow, cut into shards; first the cracks run over it, then the
# pieces fly apart, spin, fall with gravity, bounce once and lie on the floor, fading at the end.
SH_CRACK = 0.28


def _shards(box, n_x, n_y, seed):
    """a jittered grid of quads over the box, each cut in two triangles = irregular shards"""
    x0, y0, x1, y1 = box
    w, h = (x1 - x0) / n_x, (y1 - y0) / n_y
    P = {}
    for i in range(n_x + 1):
        for j in range(n_y + 1):
            jx = 0 if i in (0, n_x) else (rand(i * 31 + j, seed) - 0.5) * 0.7 * w
            jy = 0 if j in (0, n_y) else (rand(i * 17 + j, seed + 3) - 0.5) * 0.7 * h
            P[i, j] = (x0 + i * w + jx, y0 + j * h + jy)
    out = []
    for i in range(n_x):
        for j in range(n_y):
            a, b, c, d = P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]
            if rand(i * 7 + j, seed + 5) < 0.5:
                out += [(a, b, c), (a, c, d)]
            else:
                out += [(a, b, d), (b, c, d)]
    return out


def _shatter(c, g, shot, a, d, t):
    t0 = float(d.get("t", 0.0))
    dt = t - t0
    if dt < 0 or dt > float(d.get("dur", 3.2)):
        return
    box = _actor_box(a, t0)
    if box is None:
        return
    x0, y0, x1, y1 = box
    side = -1.0 if float(d.get("from", -a.spec.get("f", 1))) < 0 else 1.0
    hit = (x0 + (x1 - x0) * (0.5 - 0.3 * side), y0 + (y1 - y0) * 0.35)
    ex = shot._extra(a, t0) if hasattr(shot, "_extra") else {}

    def body(cc):
        a.draw(cc, t0, glow=None, alpha=1.0, extra=dict(ex))

    if dt < SH_CRACK:                                   # the cracks run out from the blow
        k = dt / SH_CRACK
        body(c)
        c.set_line_width(2.4)
        for i in range(9):
            ang = 2 * math.pi * i / 9 + rand(i, 2.2)
            L = (x1 - x0 + y1 - y0) * 0.45 * ease("quad_out", k) * (0.6 + 0.6 * rand(i, 4.4))
            px, py = hit
            c.move_to(px, py)
            for s_ in range(4):
                ang += (rand(i * 5 + s_, 7.7) - 0.5) * 0.9
                px += math.cos(ang) * L / 4
                py += math.sin(ang) * L / 4
                c.line_to(px, py)
            c.set_source_rgba(0.12, 0.08, 0.06, 0.85); c.stroke()
        g.arc(hit[0], hit[1], 60 + 80 * k, 0, 2 * math.pi); g.set_source_rgba(1, 0.9, 0.7, 0.5 * (1 - k)); g.fill()
        return
    T = dt - SH_CRACK
    floor = y1
    fade = 1.0 - smoothstep(float(d.get("dur", 3.2)) - SH_CRACK - 0.8, float(d.get("dur", 3.2)) - SH_CRACK, T)
    amt = float(d.get("amt", 1.0))
    for i, tri in enumerate(_shards(box, 4, 7, 3.3)):
        cx = sum(p[0] for p in tri) / 3
        cy = sum(p[1] for p in tri) / 3
        dx, dy = cx - hit[0], cy - hit[1]
        dist = math.hypot(dx, dy) + 1.0
        sp = (380 + 520 * rand(i, 1.1)) * amt * (0.6 + 0.4 * (1 - min(1.0, dist / 300)))
        vx = dx / dist * sp - side * 140 * rand(i, 2.7)
        vy = dy / dist * sp * 0.7 - (260 + 280 * rand(i, 3.9)) * amt
        G = 2300.0
        x = vx * T
        y = vy * T + 0.5 * G * T * T
        rot = (rand(i, 5.5) - 0.5) * 9 * T
        # the floor: a piece lands, bounces once low, slides to a stop
        low = floor - cy - 6 - 6 * rand(i, 8.8)
        if y > low:
            # time of landing
            disc = vy * vy + 2 * G * low
            tl = (-vy + math.sqrt(max(0.0, disc))) / G
            vland = vy + G * tl
            tb = T - tl
            vb = -0.28 * vland
            yb = vb * tb + 0.5 * G * tb * tb
            if yb > 0 or tb > 2 * abs(vb) / G:
                yb = 0.0
            slide = vx * tl + vx * 0.35 * (1 - math.exp(-tb * 3)) / 3
            x = slide
            y = low + yb
            rot = (rand(i, 5.5) - 0.5) * 9 * tl + (rand(i, 6.6) - 0.5) * 2 * (1 - math.exp(-tb * 3))
        c.save()
        c.translate(cx + x, cy + y); c.rotate(rot); c.translate(-cx, -cy)
        c.move_to(*tri[0]); c.line_to(*tri[1]); c.line_to(*tri[2]); c.close_path()
        c.clip_preserve()
        c.push_group()
        body(c)
        c.pop_group_to_source(); c.paint_with_alpha(fade)
        c.set_source_rgba(1.0, 0.95, 0.85, 0.5 * fade); c.set_line_width(1.6); c.stroke()     # a lit edge
        c.restore()


def _glass(surf, d, t):
    """the picture breaks like a pane of glass: cracks from the hit, then the shards drop and spin away"""
    u_t = t - float(d.get("t", 0.0))
    dur = float(d.get("dur", 1.6))
    if u_t < 0 or u_t > dur:
        return
    at = d.get("at") or [W / 2, H * 0.45]
    hx, hy = float(at[0]), float(at[1])
    src = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cs = cairo.Context(src); cs.set_source_surface(surf, 0, 0); cs.paint()
    c = cairo.Context(surf)
    crack = 0.22
    # shards: rings around the hit, cut by radial cracks
    rings = [0, 90, 220, 400, 650, 1000, 1500, 2300]
    nang = 11
    angs = [2 * math.pi * k / nang + 0.35 * (rand(k, 9.1) - 0.5) for k in range(nang)]
    if u_t < crack:
        k = u_t / crack
        c.set_line_width(3.0)
        for a_ in angs:
            c.move_to(hx, hy)
            L = 2300 * ease("quad_out", k)
            c.line_to(hx + math.cos(a_) * L, hy + math.sin(a_) * L)
        for r_ in rings[1:4]:
            if r_ < 2300 * k:
                c.new_sub_path()
                c.arc(hx, hy, r_, 0, 2 * math.pi)
        c.set_source_rgba(1, 1, 1, 0.75); c.stroke()
        rg = cairo.RadialGradient(hx, hy, 0, hx, hy, 260)
        rg.add_color_stop_rgba(0, 1, 1, 1, 0.8 * (1 - k)); rg.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.set_source(rg); c.paint()
        return
    T = u_t - crack
    c.set_source_rgb(0, 0, 0); c.paint()
    idx = 0
    for ri in range(len(rings) - 1):
        for k in range(nang):
            a0, a1 = angs[k], angs[(k + 1) % nang] + (2 * math.pi if k == nang - 1 else 0)
            r0, r1 = rings[ri], rings[ri + 1]
            idx += 1
            mid_a, mid_r = (a0 + a1) / 2, (r0 + r1) / 2
            cx, cy = hx + math.cos(mid_a) * mid_r, hy + math.sin(mid_a) * mid_r
            delay = 0.05 * ri + 0.1 * rand(idx, 3.3)
            tt = max(0.0, T - delay)
            vx = math.cos(mid_a) * (120 + 220 * rand(idx, 1.4))
            vy = -80 * rand(idx, 2.4)
            dx, dy = vx * tt, vy * tt + 0.5 * 3200 * tt * tt
            rot = (rand(idx, 5.1) - 0.5) * 3.0 * tt
            c.save()
            c.translate(cx + dx, cy + dy); c.rotate(rot); c.translate(-cx, -cy)
            c.move_to(hx + math.cos(a0) * r0, hy + math.sin(a0) * r0)
            c.arc(hx, hy, r1, a0, a1)
            c.arc_negative(hx, hy, max(0.5, r0), a1, a0)
            c.close_path()
            c.clip_preserve()
            c.set_source_surface(src, 0, 0); c.paint()
            c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(2.5); c.stroke()
            c.restore()
