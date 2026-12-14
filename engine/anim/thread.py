"""anim.thread: ROPE's glowing gold thread (owner refs 2026-12-14, "who's pulling?"; ours is the brand gold).

Shot key "threads": [{"from": "young:r_hand" | [x, y], "to": "old:l_hand" | [x, y],
                      "t": [t_in, t_out],      grows out from "from" during the first 0.6 s after t_in
                      "sag": 40,               droop in px (taut = 0)
                      "tension": 1.0,          1 = taut and humming, 0 = loose and waving
                      "drop": 2.1,             the holder lets go: the thread falls to the floor and fades
                      "pulses": true, "w": 4.0, "a": 1.0}]
Endpoints "<actor id>:<joint>" follow the actor (joints: r_hand, l_hand, chest, head, pelvis ...)."""
import math

import cairo

from .core import clamp, ease

GOLD = (1.0, 0.80, 0.38)


def _pt(ref, joints):
    if isinstance(ref, (list, tuple)):
        return float(ref[0]), float(ref[1])
    aid, _, j = str(ref).partition(":")
    J = joints.get(aid)
    if not J:
        return None
    return J.get(j or "r_hand") or J.get("chest")


def draw_thread(c, g, p0, p1, t, sag=40.0, tension=1.0, a=1.0, width=4.0, pulses=True, floor=None, fall=0.0):
    if a <= 0.01 or p0 is None or p1 is None:
        return
    n = 56
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    pts = []
    for i in range(n + 1):
        u = i / n
        x = p0[0] + dx * u
        y = p0[1] + dy * u + sag * 4 * u * (1 - u)
        if fall > 0 and floor is not None:            # dropped: the slack part lies down on the floor
            y = y + (floor - y) * fall * (1 - u) ** 0.6
        wv = (math.sin(u * 9 - t * 7) * (1 - tension) * 12 + math.sin(u * 31 - t * 40) * tension * 1.3) * math.sin(u * math.pi)
        pts.append((x + nx * wv, y + ny * wv))

    def path(ctx):
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
    c.save(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for wd, al in ((width * 3.2, 0.20), (width, 1.0)):
        c.new_path(); path(c); c.set_line_width(wd); c.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], al * a); c.stroke()
    c.new_path(); path(c); c.set_line_width(width * 0.4); c.set_source_rgba(1, 0.97, 0.86, 0.9 * a); c.stroke()
    c.restore()
    if g is not None:                                  # the glow buffer is half size: it blooms
        g.save(); g.set_line_cap(cairo.LINE_CAP_ROUND)
        g.new_path(); path(g); g.set_line_width(width * 4); g.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], 0.55 * a); g.stroke()
        g.restore()
    if pulses:                                         # light runs along the thread towards the future
        for j in range(4):
            u = (t * 0.45 + j / 4) % 1.0
            x, y = pts[int(u * n)]
            for ctx_, r, al in ((c, 22, 0.8), (g, 40, 0.6)):
                if ctx_ is None:
                    continue
                rg = cairo.RadialGradient(x, y, 1, x, y, r)
                rg.add_color_stop_rgba(0, 1, 0.95, 0.78, al * a); rg.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
                ctx_.set_source(rg); ctx_.arc(x, y, r, 0, 2 * math.pi); ctx_.fill()


def paint(c, g, shot, t, drawn):
    items = shot.spec.get("threads") or []
    if not items:
        return
    joints = {a.id: J for a, J, p, ex in drawn}
    for it in items:
        t0, t1 = (it.get("t") or [0.0, 1e9]) + [1e9] if len(it.get("t") or []) == 1 else (it.get("t") or [0.0, 1e9])
        if t < t0 or t > t1:
            continue
        p0 = _pt(it.get("from"), joints); p1 = _pt(it.get("to"), joints)
        if p0 is None or p1 is None:
            continue
        grow = ease("cubic_out", clamp((t - t0) / float(it.get("grow", 0.6)))) if it.get("grow", 0.6) else 1.0
        p1 = (p0[0] + (p1[0] - p0[0]) * grow, p0[1] + (p1[1] - p0[1]) * grow)
        a = float(it.get("a", 1.0)) * clamp((t1 - t) / 0.3)
        fall = 0.0; sag = float(it.get("sag", 40)); ten = float(it.get("tension", 1.0))
        if it.get("drop") is not None and t > float(it["drop"]):
            q = clamp((t - float(it["drop"])) / 0.9)
            fall = ease("cubic_out", q); a *= 1 - 0.85 * q; ten *= 1 - q; sag += 220 * q
        floor = shot.set.ground(p0[0], t) if hasattr(shot.set, "ground") else None
        draw_thread(c, g, p0, p1, t, sag, ten, a, float(it.get("w", 4.0)), it.get("pulses", fall == 0), floor, fall)
