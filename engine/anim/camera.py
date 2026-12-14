"""anim.camera: a virtual film camera - keyframed moves, smooth follow, parallax depth, shake, zoom punches.

A shot's camera spec (JSON):
    "camera": {"keys": [[0, [540, 960], 1.0], [3.5, [700, 900], 1.15, "sine_inout"]],   # t, centre, zoom, ease
               "rot": [[0, 0], [3.5, -2]],
               "follow": "young", "follow_offset": [0, -120], "follow_lag": 1.4, "follow_mix": 0.8,
               "shake": [[1.2, 0.8, 18]],          # time, length, strength (px)
               "punch": [[2.0, 0.08]]}             # zoom punch on a beat: time, amount
Centres are world units (the sets are laid out around a 1080x1920 frame centred on 540, 960). In 16:9 the
zooms are multiplied by "wide_zoom" (default 0.68), so a portrait camera spec also frames a landscape shot.
"""
import math

from .core import W, H, WIDE, CX0, CY0, Track, clamp, lerp, noise, smooth_follow, ease, smoothstep


class Camera:
    def __init__(self, spec, dur, fps, actors=None, anchor=None):
        spec = spec or {}
        self.spec = spec
        keys = spec.get("keys") or [[0, spec.get("at", [CX0, CY0]), spec.get("zoom", 1.0)]]
        self.cx = Track([(k[0], float(k[1][0]), k[3] if len(k) > 3 else "sine_inout") for k in keys])
        self.cy = Track([(k[0], float(k[1][1]), k[3] if len(k) > 3 else "sine_inout") for k in keys])
        self.z = Track([(k[0], float(k[2]) if len(k) > 2 else 1.0, k[3] if len(k) > 3 else "sine_inout") for k in keys])
        self.rot = Track.of(spec.get("rot", 0.0))
        self.anchor = anchor or (CX0, CY0)
        # 16:9: the same keys show more of the world (zoom x 0.68 keeps the figures about as tall in the frame);
        # "wide_zoom": 1.0 = the keys are already written for 16:9
        self.zk = float(spec.get("wide_zoom", 0.68)) if WIDE else 1.0
        self.shakes = [tuple(s) for s in spec.get("shake", [])]
        self.punches = [tuple(p) for p in spec.get("punch", [])]
        self.drift = float(spec.get("drift", 1.0))           # handheld breathing, 0 = locked off
        self.fps = fps
        self.dur = dur
        self.follow = None
        if spec.get("follow") and actors:
            a = actors[spec["follow"]]
            off = spec.get("follow_offset", [0, -a.body.h * 0.35])
            n = int(dur * fps) + 2
            xs, ys = [], []
            for i in range(n):
                p = a.pose_at(i / fps)
                xs.append(p["x"])
                ys.append(p["y"])
            lag = float(spec.get("follow_lag", 1.2))
            fx = smooth_follow(xs, 1.0 / fps, freq=lag, zeta=1.0)
            fy = smooth_follow(ys, 1.0 / fps, freq=lag * 0.8, zeta=1.0)
            self.follow = (fx, fy, float(spec.get("follow_mix", 1.0)), off)

    def at(self, t):
        cx, cy, z, r = self.cx(t), self.cy(t), self.z(t) * self.zk, self.rot(t)
        if self.follow:
            fx, fy, m, off = self.follow
            i = clamp(int(t * self.fps), 0, len(fx) - 1)
            cx = lerp(cx, fx[i] + off[0], m)
            cy = lerp(cy, fy[i] + off[1], m)
        if self.drift:
            cx += 4.0 * self.drift * noise(t * 0.35, 1.3)
            cy += 3.0 * self.drift * noise(t * 0.30, 7.1)
            r += 0.15 * self.drift * noise(t * 0.25, 3.7)
        for (t0, ln, amp) in self.shakes:
            if t0 <= t <= t0 + ln:
                k = (1 - (t - t0) / ln) ** 2
                cx += amp * k * noise(t * 28, 11.0)
                cy += amp * k * noise(t * 28, 23.0)
                r += amp * 0.04 * k * noise(t * 22, 5.0)
        for (t0, amt) in self.punches:
            if t0 <= t <= t0 + 0.45:
                u = (t - t0) / 0.45
                z *= 1 + amt * (1 - u) ** 3
        if not all(map(math.isfinite, (cx, cy, z, r))) or z <= 0.01:
            cx, cy, z, r = self.cx(t), self.cy(t), max(0.1, self.z(t) * self.zk), 0.0
        return cx, cy, z, r

    def apply(self, ctx, t, depth=1.0, scale=1.0):
        """set the transform for a layer at `depth` (1 = actors' plane, <1 far away, >1 foreground)"""
        cx, cy, z, r = self.at(t)
        ax, ay = self.anchor
        dcx = ax + (cx - ax) * depth
        dcy = ay + (cy - ay) * depth
        dz = 1 + (z - 1) * depth if depth < 1 else z * (1 + (depth - 1) * 0.15 * (z - 1))
        ctx.scale(scale, scale)
        ctx.translate(W / 2, H / 2)
        if r:
            ctx.rotate(r * math.pi / 180)
        ctx.scale(dz, dz)
        ctx.translate(-dcx, -dcy)

    def to_screen(self, t, x, y, depth=1.0):
        cx, cy, z, r = self.at(t)
        ax, ay = self.anchor
        dcx = ax + (cx - ax) * depth
        dcy = ay + (cy - ay) * depth
        dz = 1 + (z - 1) * depth if depth < 1 else z
        dx, dy = (x - dcx) * dz, (y - dcy) * dz
        if r:
            c, s = math.cos(r * math.pi / 180), math.sin(r * math.pi / 180)
            dx, dy = dx * c - dy * s, dx * s + dy * c
        return W / 2 + dx, H / 2 + dy

    def speed(self, t, dt=1 / 30):
        a, b = self.at(t), self.at(t + dt)
        return math.hypot((b[0] - a[0]) * a[2], (b[1] - a[1]) * a[2]) / dt
