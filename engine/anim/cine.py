"""anim.cine: a film director's camera and lens pass (owner 2026-12-21: "work like Higgsfield").

Higgsfield-style named camera moves, laid OVER a shot's own camera keys (so every old script gets them too),
plus the lens look of a real film camera:

  shot "move": one name or a list of names / dicts, e.g. "dolly_in", ["crane_up", "handheld"],
               {"name": "crash_in", "t": 2.1, "amt": 0.35}
      dolly_in / dolly_out     slow push in / pull back (zoom x 1 + amt over the shot)
      crash_in / crash_out     a fast snap zoom at t (default: the shot's turn_at), zoom-blurred
      crane_up / crane_down    the camera rises / sinks while it pushes in a little
      arc_left / arc_right     the camera slides round the subject: lateral move + roll, the parallax layers
                               turn the room
      vertigo                  dolly zoom: the subject keeps its size, the room behind stretches away
      handheld                 a nervous operator (stronger breathing + micro shake)
      static                   no move (locks the auto choice off)
  film/shot "cine": false      no auto moves, no lens pass
  Without "move" the film picks one per shot (varied, from the shot's role: Grandpa talking, story, turn, sad
  "keep" shot, kicker), never on a follow camera.

  Lens pass (in the post, after the bloom): anamorphic streaks from every light (horizontal flares from the glow
  buffer), light rays (god rays from the brightest light), a zoom blur while the camera snaps. Shot keys:
  "flare": 0..1.5 (default 1), "rays": 0..1.5 (default by set), "rack": [[t, dof_px], ...] rack focus.
"""
import math

import cairo
import numpy as np

from .core import W, H, clamp, ease, noise, Track, rand

MOVES = ("dolly_in", "dolly_out", "crash_in", "crash_out", "crane_up", "crane_down", "arc_left", "arc_right",
         "vertigo", "handheld", "static")

# light rays: outdoor golden light and lamp-lit rooms get more of them
RAYS = {"den": 0.85, "office_boss": 0.8, "bar": 0.7, "diner": 0.6, "beach": 1.0, "park": 0.9, "rooftop": 1.0,
        "school": 0.9, "station": 0.7, "cemetery": 0.8, "home": 0.5, "hospital": 0.35, "apartment": 0.6,
        "office": 0.55, "street": 0.6, "stairs": 0.4, "car": 0.5}


def parse(spec):
    m = spec if isinstance(spec, list) else [spec]
    out = []
    for x in m:
        if not x:
            continue
        d = dict(x) if isinstance(x, dict) else {"name": str(x)}
        if d.get("name") in MOVES:
            out.append(d)
    return out


def problems(spec):
    """what film.validate reports for a shot's "move" """
    if "move" not in spec:
        return []
    m = spec["move"]
    names = [x.get("name") if isinstance(x, dict) else x for x in (m if isinstance(m, list) else [m])]
    return [f"unknown camera move {n!r} (moves: {', '.join(MOVES)})" for n in names if n not in MOVES]


def auto(shot_spec, idx, n, seed, prev=None):
    """the director's choice for a shot with no "move": varied, from the shot's role"""
    s = shot_spec
    cam = s.get("camera") or {}
    if cam.get("follow") or s.get("cine") is False:
        return []
    r = rand(idx * 7 + 3, seed * 0.37 + 1.1)
    grandpa = any(str(a.get("look", "")).startswith("grandpa") for a in s.get("actors", []))
    if s.get("turn"):
        if not s.get("vfx"):                 # the turn of the story glows: a warm light leak over the snap zoom
            s["vfx"] = [{"name": "light_leak", "t": float(s.get("turn_at", 0.2)), "dur": 1.3, "auto": True}]
        return [{"name": "crash_in", "t": float(s.get("turn_at", 0.2)) + 0.05, "amt": 0.22}]
    if s.get("keep"):
        return [{"name": "vertigo" if r < 0.55 else "dolly_out"}]
    if idx == n - 1:
        return [{"name": "dolly_in", "amt": 0.12}]
    if grandpa:
        pool = ["dolly_in", "arc_left", "arc_right", "dolly_in", "crane_down"]
    else:
        pool = ["crane_up", "arc_right", "dolly_in", "arc_left", "crane_down", "dolly_out", "vertigo"]
    pick = pool[int(r * len(pool)) % len(pool)]
    if prev and pick == prev:
        pick = pool[(pool.index(pick) + 1) % len(pool)]
    return [{"name": pick}]


class Moves:
    """the moves of one shot, as a modifier of the camera (cx, cy, z, r) and of the far layers' scale"""

    def __init__(self, moves, dur):
        self.moves = moves
        self.dur = max(0.5, float(dur))

    def _u(self, m, t):
        t0 = float(m.get("t0", 0.0))
        t1 = float(m.get("t1", self.dur))
        return clamp((t - t0) / max(0.2, t1 - t0))

    def apply(self, t, cx, cy, z, r):
        for m in self.moves:
            nm = m["name"]
            if nm == "static":
                continue
            u = ease(m.get("ease", "sine_inout"), self._u(m, t))
            amt = float(m.get("amt", {"dolly_in": 0.10, "dolly_out": 0.10, "crane_up": 90, "crane_down": 90,
                                      "arc_left": 70, "arc_right": 70, "vertigo": 0.0, "handheld": 1.0,
                                      "crash_in": 0.26, "crash_out": 0.22}.get(nm, 0.1)))
            if nm == "dolly_in":
                z *= 1.0 + amt * u
            elif nm == "dolly_out":
                z *= 1.0 + amt * (1.0 - u)
            elif nm in ("crane_up", "crane_down"):
                d = 1.0 if nm == "crane_down" else -1.0
                cy += d * amt * (u - 0.5) / max(z, 0.5)
                z *= 1.0 + 0.05 * u
            elif nm in ("arc_left", "arc_right"):
                d = -1.0 if nm == "arc_left" else 1.0
                cx += d * amt * (u - 0.5) / max(z, 0.5)
                r += d * 0.9 * (u - 0.5)
                z *= 1.0 + 0.04 * math.sin(u * math.pi)
            elif nm == "handheld":
                cx += amt * 6.0 * noise(t * 1.7, 41.0) / max(z, 0.5)
                cy += amt * 5.0 * noise(t * 1.5, 43.0) / max(z, 0.5)
                r += amt * 0.35 * noise(t * 1.1, 47.0)
            elif nm in ("crash_in", "crash_out"):
                tc = float(m.get("t", self.dur * 0.4))
                k = ease("expo_out", clamp((t - tc) / 0.28))
                z *= (1.0 + amt * k) if nm == "crash_in" else (1.0 + amt * (1.0 - k))
        return cx, cy, z, r

    def bg_scale(self, t):
        """vertigo: how much the far layers grow (1 = none)"""
        k = 1.0
        for m in self.moves:
            if m["name"] == "vertigo":
                k *= 1.0 + float(m.get("amt", 0.16)) * ease("sine_inout", self._u(m, t))
        return k

    def snap(self, t):
        """0..1: how hard the camera is snapping right now (zoom blur strength)"""
        s = 0.0
        for m in self.moves:
            if m["name"] in ("crash_in", "crash_out"):
                tc = float(m.get("t", self.dur * 0.4))
                if tc - 0.02 <= t <= tc + 0.32:
                    u = (t - tc) / 0.3
                    s = max(s, clamp(1.0 - abs(u - 0.25) / 0.75) * float(m.get("blur", 1.0)))
        return s


# ------------------------------------------------------------------ lens pass
_BUF = {}


def _rgb(surf):
    """uint8 HxWx4 view (cairo ARGB32 = BGRA in memory)"""
    surf.flush()
    return np.ndarray((surf.get_height(), surf.get_width(), 4), np.uint8, surf.get_data(), 0, (surf.get_stride(), 4, 1))


def _quarter(gsurf):
    """the glow buffer (half size) at a quarter of the frame, as float rgb"""
    if "q" not in _BUF:
        _BUF["q"] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 4, H // 4)
        _BUF["o"] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 4, H // 4)
    q = _BUF["q"]
    c = cairo.Context(q)
    c.set_operator(cairo.OPERATOR_SOURCE)
    c.scale(0.5, 0.5)
    p = cairo.SurfacePattern(gsurf)
    p.set_filter(cairo.FILTER_GOOD)
    c.set_source(p)
    c.paint()
    return _rgb(q)[:, :, :3].astype(np.float32)


def _hblur(a, r):
    """box blur along x (twice = a soft triangle), radius r px"""
    for _ in range(2):
        cs = np.cumsum(np.pad(a, ((0, 0), (r + 1, r), (0, 0)), mode="edge"), axis=1)
        a = (cs[:, 2 * r + 1:] - cs[:, :-2 * r - 1]) / (2 * r + 1)
    return a


def _add(main, arr):
    o = _BUF["o"]
    ob = _rgb(o)
    ob[:, :, :3] = np.clip(arr, 0, 255).astype(np.uint8)
    ob[:, :, 3] = 255
    o.mark_dirty()
    c = cairo.Context(main)
    c.set_operator(cairo.OPERATOR_ADD)
    c.scale(4, 4)
    p = cairo.SurfacePattern(o)
    p.set_filter(cairo.FILTER_BILINEAR)
    c.set_source(p)
    c.paint()


def lens(main, gsurf, flare=1.0, rays=0.8, tint=(1.0, 0.72, 0.55)):          # tint in BGR (cool blue)
    """anamorphic streaks + light rays, both from the glow buffer (so every lamp, fire, window and neon gets them)"""
    if flare <= 0.01 and rays <= 0.01:
        return
    a = _quarter(gsurf)
    lum = a.max(axis=2)
    out = np.zeros_like(a)
    if flare > 0.01:
        core = np.clip((lum - 150.0) / 90.0, 0.0, 1.0) ** 2
        st = _hblur(core[:, :, None] * a, 60)
        # an anamorphic lens draws a thin cool-blue line through every hot light
        cool = st.mean(axis=2, keepdims=True) * np.array(tint, np.float32)[None, None, :]
        out += (cool * 0.8 + st * 0.25) * (2.2 * flare)
    hot = np.clip((lum - 90.0) / 140.0, 0.0, 1.0)[:, :, None] * a
    if rays > 0.01 and hot.max() > 8:
        h, w = lum.shape
        # the rays come from the biggest light (a lamp, a window, the sun), not from a small ember
        sm = _hblur(hot.mean(axis=2)[:, :, None], 12)[:, :, 0]
        sm = _hblur(sm.T[:, :, None], 12)[:, :, 0].T
        iy, ix = np.unravel_index(np.argmax(sm), sm.shape)
        acc = np.zeros_like(hot)
        n = 18
        wsum = 0.0
        for i in range(1, n + 1):
            s = 1.0 + 0.03 * i
            ys = np.clip(np.rint((np.arange(h) - iy) / s + iy).astype(np.int32), 0, h - 1)
            xs = np.clip(np.rint((np.arange(w) - ix) / s + ix).astype(np.int32), 0, w - 1)
            wt = (1.0 - i / (n + 1)) ** 1.5
            acc += hot[ys][:, xs] * wt
            wsum += wt
        acc = acc / wsum - hot * 0.6            # only the beams, not the light itself again
        out += np.clip(acc, 0, None) * (1.1 * rays)
    _add(main, out)


def zoom_blur(main, amount, centre=(W / 2, H / 2)):
    """a snap zoom smears the picture outwards from the centre"""
    if amount <= 0.02:
        return
    if "z" not in _BUF:
        _BUF["z"] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    tmp = _BUF["z"]
    tc = cairo.Context(tmp)
    tc.set_operator(cairo.OPERATOR_SOURCE)
    tc.set_source_surface(main)
    tc.paint()
    c = cairo.Context(main)
    n = 5
    for i in range(1, n + 1):
        s = 1.0 + 0.022 * amount * i
        c.save()
        c.translate(*centre)
        c.scale(s, s)
        c.translate(-centre[0], -centre[1])
        c.set_source_surface(tmp)
        c.paint_with_alpha(0.42 * amount / (1 + 0.35 * i))
        c.restore()


def rack(spec, t, default):
    """rack focus: "rack": [[t, dof_px], ...] on a shot"""
    if spec.get("rack"):
        return float(Track.of(spec["rack"])(t))
    return default
