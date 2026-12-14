"""anim.core: the maths every animator needs - easing curves, keyframe tracks, smooth noise, springs.

Everything is a pure function of time, so any frame can be rendered alone (parallel rendering, motion blur
sub-frames, previews) and the same script always gives the same picture.
"""
import math
import os

# 9:16 Shorts by default; ANIM_ASPECT=16:9 (set before anim is imported) renders long landscape films.
# film.render() starts a subprocess with it when a spec says "aspect": "16:9".
ASPECT = "16:9" if os.environ.get("ANIM_ASPECT", "").strip().lower() in ("16:9", "wide", "landscape") else "9:16"
W, H = (1920, 1080) if ASPECT == "16:9" else (1080, 1920)
WIDE = W > H
CX0, CY0 = 540.0, 960.0      # the world is laid out around a portrait frame: camera home + parallax anchor
TS = 0.85 if WIDE else 1.0   # on-screen text scale (16:9 text is a little smaller relative to the short side)


def map_xy(x, y):
    """a screen point written in portrait units (1080x1920) -> this frame (identity for 9:16)"""
    if not WIDE:
        return float(x), float(y)
    return W / 2 + (float(x) - 540.0) * (W / 1080.0), float(y) * (H / 1920.0)
D2R = math.pi / 180.0


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, u):
    return a + (b - a) * u


def inv_lerp(a, b, x):
    return 0.0 if b == a else (x - a) / (b - a)


def remap(x, a0, a1, b0, b1, clip=True):
    u = inv_lerp(a0, a1, x)
    if clip:
        u = clamp(u)
    return b0 + (b1 - b0) * u


def smoothstep(e0, e1, x):
    u = clamp(inv_lerp(e0, e1, x))
    return u * u * (3 - 2 * u)


def mixc(c1, c2, u):
    return tuple(a + (b - a) * u for a, b in zip(c1, c2))


def angle_lerp(a, b, u):
    """degrees, along the short way round"""
    d = (b - a + 180.0) % 360.0 - 180.0
    return a + d * u


# ------------------------------------------------------------------ easing
def _out(f):
    return lambda u: 1 - f(1 - u)


def _inout(f):
    return lambda u: f(2 * u) / 2 if u < 0.5 else 1 - f(2 - 2 * u) / 2


def _back(u, s=1.70158):
    return u * u * ((s + 1) * u - s)


def _elastic_out(u):
    if u <= 0 or u >= 1:
        return clamp(u)
    return 2 ** (-10 * u) * math.sin((u * 10 - 0.75) * (2 * math.pi) / 3) + 1


def _bounce_out(u):
    n, d = 7.5625, 2.75
    if u < 1 / d:
        return n * u * u
    if u < 2 / d:
        u -= 1.5 / d; return n * u * u + 0.75
    if u < 2.5 / d:
        u -= 2.25 / d; return n * u * u + 0.9375
    u -= 2.625 / d; return n * u * u + 0.984375


def spring(u, k=6.5, w=11.0):
    """0 -> 1 with a natural overshoot and settle (u in 0..1 of the move's time)"""
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    v = 1 - math.exp(-k * u) * math.cos(w * u)
    return v + (1 - v) * smoothstep(0.85, 1.0, u)       # lands exactly on 1


_BASE = {
    "sine": lambda u: 1 - math.cos(u * math.pi / 2),
    "quad": lambda u: u * u,
    "cubic": lambda u: u * u * u,
    "quart": lambda u: u ** 4,
    "quint": lambda u: u ** 5,
    "expo": lambda u: 0.0 if u <= 0 else 2 ** (10 * u - 10),
    "circ": lambda u: 1 - math.sqrt(max(0.0, 1 - u * u)),
    "back": _back,
}
EASE = {"linear": lambda u: u, "hold": lambda u: 0.0, "step": lambda u: 1.0 if u >= 1 else 0.0,
        "elastic": _elastic_out, "bounce": _bounce_out, "spring": spring,
        "smooth": lambda u: u * u * u * (u * (6 * u - 15) + 10)}
for _n, _f in _BASE.items():
    EASE[_n + "_in"] = _f
    EASE[_n + "_out"] = _out(_f)
    EASE[_n + "_inout"] = _inout(_f)
EASE["in"], EASE["out"], EASE["inout"] = EASE["cubic_in"], EASE["cubic_out"], EASE["cubic_inout"]
EASE["back"] = EASE["back_out"]


def ease(name, u):
    u = clamp(u)
    if callable(name):
        return name(u)
    return EASE.get(name or "inout", EASE["inout"])(u)


# ------------------------------------------------------------------ keyframes
class Track:
    """Keyframed value (number, tuple or colour).

    keys: [(t, value), (t, value, "ease"), ...] - the ease belongs to the move that ARRIVES at that key.
    Before the first key and after the last the value holds.
    """

    def __init__(self, keys, default_ease="inout"):
        ks = []
        for k in keys:
            t, v = float(k[0]), k[1]
            e = k[2] if len(k) > 2 else default_ease
            ks.append((t, v, e))
        ks.sort(key=lambda k: k[0])
        self.keys = ks

    @classmethod
    def of(cls, spec, default=0.0, default_ease="inout"):
        """spec: a number (constant), a [[t, v, ease?], ...] list, or a {"t":..,"v":..} dict list."""
        if isinstance(spec, Track):
            return spec
        if spec is None:
            return cls([(0, default)])
        if isinstance(spec, (int, float)):
            return cls([(0, float(spec))])
        out = []
        for k in spec:
            if isinstance(k, dict):
                out.append((k.get("t", 0), k.get("v"), k.get("ease", default_ease)))
            else:
                out.append(tuple(k))
        return cls(out, default_ease)

    def __call__(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        for (t0, v0, _), (t1, v1, e1) in zip(ks, ks[1:]):
            if t <= t1:
                u = ease(e1, (t - t0) / max(1e-9, t1 - t0))
                if isinstance(v0, (tuple, list)):
                    return tuple(a + (b - a) * u for a, b in zip(v0, v1))
                return v0 + (v1 - v0) * u
        return ks[-1][1]

    @property
    def end(self):
        return self.keys[-1][0]


# ------------------------------------------------------------------ noise
def _hash(i, seed):
    h = (int(i) * 374761393 + int(seed * 1000003) * 668265263) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 32767.5 - 1.0


def noise(t, seed=0.0):
    """smooth 1D gradient noise in about [-1, 1], never repeats"""
    i = math.floor(t)
    f = t - i
    g0, g1 = _hash(i, seed), _hash(i + 1, seed)
    v0, v1 = g0 * f, g1 * (f - 1)
    u = f * f * f * (f * (f * 6 - 15) + 10)
    return (v0 + (v1 - v0) * u) * 2.0


def fbm(t, seed=0.0, octaves=3):
    v, a, f, n = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        v += a * noise(t * f, seed + o * 17.13)
        n += a
        a *= 0.5
        f *= 2.03
    return v / n


def rand(i, seed=0.0):
    """deterministic random number in [0, 1) for integer i"""
    return (_hash(i, seed) + 1.0) * 0.5


def smooth_follow(xs, dt, freq=1.6, zeta=1.0):
    """critically damped spring that follows a sampled signal (camera follow). xs: list of floats -> list."""
    if not xs:
        return []
    w = 2 * math.pi * freq
    x, v = xs[0], 0.0
    out = []
    if abs(zeta - 1.0) < 1e-6:
        # exact step of a critically damped spring towards a target held for dt: stable for any freq / dt
        e = math.exp(-w * dt)
        for target in xs:
            c1 = x - target
            c2 = v + w * c1
            x = target + (c1 + c2 * dt) * e
            v = (c2 - w * (c1 + c2 * dt)) * e
            out.append(x)
        return out
    n = max(1, int(math.ceil(w * dt / 0.2)))      # semi-implicit Euler with small substeps
    h = dt / n
    for target in xs:
        for _ in range(n):
            a = w * w * (target - x) - 2 * zeta * w * v
            v += a * h
            x += v * h
        out.append(x)
    return out


def pingpong(u):
    u = u % 2.0
    return u if u <= 1 else 2 - u
