"""Grandpa Says - faceless white-figure story video renderer.

Usage as a library:
    from grandpa_engine import render
    render(script_dict, "out.mp4", scene_audio=["s1.mp3", None, ...], seed=3)

Command line:
    python3 grandpa_engine.py script.json out.mp4 [--seed N] [--audio a.mp3,,c.mp3]

Script format: see SCRIPT_FORMAT.md next to this file.
Dependencies: pycairo, numpy, ffmpeg on PATH.
"""
import json, math, os, re, shutil, subprocess, sys, tempfile, time, wave, random
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front_grandpa as FG
import cine as CINE
import hill as HILL
import tellroom as ROOM
import paper as PAPER
import allegory as ALLEG
import ages as AGES
import mono as MONOLOOK
import legend as LEGEND
import nyito as NYITO
import drama as DRAMA
import house as HOUSE
import valtozat as VARI
import quad as QUAD
import escape as ESCAPE
import pulse as PULSE
import sfx as SFX
import music as MUSIC
import zene2 as ZENE2
import zlib
import stage as STAGE
import metaphor as META
import typo as TYPO
import motion as MO
PAPER_LOOK = True
STAGE_LOOK = os.environ.get("TG_LOOK", "stage") == "stage"   # owner 2026-11-29 19:17: glowing figures on a dark stage

W, H, FPS = 1080, 1920, 30
FLOOR = 1240
def _ensure_fonts():
    """TimeGlass type: Inter Display (OFL, bundled in engine/fonts). Installs it for this user if missing."""
    import glob, shutil
    try:
        out = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        out = ""
    if all(f in out for f in ("Inter Display", "JetBrains Mono", "Liberation Serif", "Anton", "Bebas Neue", "Luckiest Guy", "DM Serif Display")):
        return
    fd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
    src = glob.glob(os.path.join(fd, "*.otf")) + glob.glob(os.path.join(fd, "*.ttf"))
    for d in ("~/.local/share/fonts", "~/.fonts", "~/Library/Fonts"):
        d = os.path.expanduser(d)
        try:
            os.makedirs(d, exist_ok=True)
            for f in src: shutil.copy(f, d)
        except Exception:
            pass
    try: subprocess.run(["fc-cache", "-f"], capture_output=True, timeout=120)
    except Exception: pass
_ensure_fonts()
MONO = "Inter Display ExtraBold"
SANS = "Inter Display"
CAPTION = "Inter Display Black"
SR = 44100

ACTIONS = {"narrate", "stand", "stand_cane", "sit_armchair", "sit_phone", "sit_desk", "walk_in", "walk_out", "look_up", "hold_ball",
           "run", "jump", "dance", "laugh", "cheer", "throw", "catch",
           "wave", "clap", "hug", "point", "read", "fish", "guitar", "kite", "dig", "cook", "paint", "sit_ground", "rock",
           "blow_candles", "skate", "bike"}
WHO = {"grandpa", "dad", "mom", "child", "grandma", "teen"}
PROPS = {"lamp", "window", "door", "door_open", "ball", "rug", "photo", "clock_wall", "empty_chair"}
LIMITS = dict(max_scenes=16, max_actors=3, max_bubbles=3, max_bubble_chars=28, max_label_chars=24,
              max_line_chars=22, max_lines=4, max_narration_chars=140, min_duration=2.0, max_duration=12.0)

# ---------------------------------------------------------------- helpers
def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return a + (b - a) * t

def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

class Style:
    def __init__(self, seed):
        r = random.Random(seed)
        lamps = ["#ffb35c", "#ffc27a", "#ffa94d", "#ffd08f", "#ff9f6b"]
        walls = [("#201a16", "#0b0908"), ("#1a1a1f", "#09090b"), ("#1e1812", "#0a0806"), ("#16191c", "#08090a")]
        self.lamp = hexrgb(r.choice(lamps))
        self.wall_top, self.wall_bot = map(hexrgb, r.choice(walls))
        self.accent = hexrgb(r.choice(["#f2aa4c", "#ffc46b", "#ff9e5e"]))
        self.jitter = r.uniform(-40, 40)
        self.window_side = r.choice([-1, 1])
        self.key = r.choice([0, 2, -3, 5, -2])
        self.prog = r.choice([[0, -4, 3, -2], [0, 5, -4, -2], [0, -2, -4, -5]])
        self.rng = r

# ---------------------------------------------------------------- figure
BASE = dict(T=150, N=18, R=34, Th=105, Sh=105, U=85, F=80, w=26)

def vec(a, L, d):
    r = math.radians(a)
    return (d * math.sin(r) * L, math.cos(r) * L)

def walk_pose(ph):
    s = math.sin(ph)
    return dict(torso=178, head=0,
                lth=24 * s, rth=-24 * s,
                lsh=24 * s - 22 * max(0, -math.cos(ph)), rsh=-24 * s - 22 * max(0, math.cos(ph)),
                lua=-18 * s, rua=18 * s, lfa=-18 * s + 18, rfa=18 * s + 18)

POSES = {
    "stand": dict(torso=180, head=0, lth=3, rth=-3, lsh=3, rsh=-3, lua=6, rua=-4, lfa=12, rfa=4),
    "stand_cane": dict(torso=172, head=-6, lth=6, rth=-4, lsh=4, rsh=-4, lua=-4, rua=28, lfa=6, rfa=40),
    "sit": dict(torso=176, head=-4, lth=90, rth=86, lsh=2, rsh=-4, lua=22, rua=16, lfa=82, rfa=76),
    "sit_hunch": dict(torso=170, head=-14, lth=90, rth=86, lsh=2, rsh=-4, lua=24, rua=18, lfa=84, rfa=78),
    "sit_phone": dict(torso=172, head=-22, lth=90, rth=86, lsh=2, rsh=-4, lua=22, rua=18, lfa=140, rfa=132),
    "sit_up": dict(torso=180, head=6, lth=90, rth=86, lsh=2, rsh=-4, lua=20, rua=14, lfa=80, rfa=74),
    "sit_desk": dict(torso=166, head=-10, lth=90, rth=86, lsh=2, rsh=-4, lua=36, rua=32, lfa=96, rfa=92),
    "hold_ball": dict(torso=180, head=-4, lth=3, rth=-3, lsh=3, rsh=-3, lua=8, rua=24, lfa=12, rfa=70),
}

def mix_pose(a, b, t):
    return {k: lerp(a[k], b[k], t) for k in a}

def look(who):
    if who == "child":
        return dict(s=0.6, head_k=1.25)
    if who == "teen":
        return dict(s=0.85, head_k=1.05)
    return dict(s=1.0, head_k=1.0)

def figure_points(pose, hip, d, s, head_k):
    B = {k: v * s for k, v in BASE.items()}
    B["R"] *= head_k
    hx, hy = hip
    def add(p, v):
        return (p[0] + v[0], p[1] + v[1])
    neck = add(hip, vec(pose["torso"], B["T"], d))
    head = add(neck, vec(pose["torso"] + pose["head"], B["N"] + B["R"], d))
    sh = add(hip, vec(pose["torso"], B["T"] * 0.9, d))
    P = dict(hip=hip, neck=neck, head=head, sh=sh, B=B)
    for side in "lr":
        k = add(hip, vec(pose[side + "th"], B["Th"], d))
        P[side + "knee"] = k
        P[side + "foot"] = add(k, vec(pose[side + "sh"], B["Sh"], d))
        e = add(sh, vec(pose[side + "ua"], B["U"], d))
        P[side + "elb"] = e
        P[side + "hand"] = add(e, vec(pose[side + "fa"], B["F"], d))
    return P

def limb(ctx, pts, w, col, hi=None, d=1):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*col)
    ctx.set_line_width(w)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.stroke()
    if hi:
        ctx.set_source_rgba(*hi)
        ctx.set_line_width(w * 0.38)
        off = -w * 0.18
        ctx.move_to(pts[0][0] + off, pts[0][1] + off * 0.3)
        for p in pts[1:]:
            ctx.line_to(p[0] + off, p[1] + off * 0.3)
        ctx.stroke()

def ref_grandpa(ctx, x, base, h, d, t=0.0, walk_ph=None):
    """TimeGlass grandpa (the reference look): side-view silhouette, flat cap, big nose, beard,
    slightly hunched, walking cane. Drawn in the current source colour. Returns head point + radius."""
    k = h / 565.0
    ctx.save(); ctx.translate(x, base); ctx.scale(k * d, k)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    sw = math.sin(walk_ph) if walk_ph is not None else 0.0
    # legs (two, so he can walk) + shoes
    for side, sgn in ((0, 1), (1, -1)):
        a = math.radians(4 * sgn + 16 * sw * sgn)
        hx, hy = -6 + 14 * sgn, -255
        fx, fy = hx + math.sin(a) * 250, hy + math.cos(a) * 250
        ctx.set_line_width(34); ctx.move_to(hx, hy); ctx.line_to(fx, fy - 6); ctx.stroke()
        ctx.rectangle(fx - 20, fy - 14, 52, 14); ctx.fill()
    # torso slightly hunched
    ctx.move_to(-40, -250); ctx.curve_to(-55, -340, -50, -420, -20, -455); ctx.line_to(30, -460)
    ctx.curve_to(55, -420, 50, -330, 38, -250); ctx.close_path(); ctx.fill()
    nod = 2 * math.sin(t * 1.3)
    ctx.save(); ctx.translate(15, -465); ctx.rotate(math.radians(nod)); ctx.translate(-15, 465)
    ctx.arc(18, -500, 44, 0, 2 * math.pi); ctx.fill()
    ctx.rectangle(0, -470, 30, 25); ctx.fill()
    ctx.move_to(58, -505); ctx.line_to(72, -485); ctx.line_to(56, -480); ctx.close_path(); ctx.fill()
    ctx.move_to(20, -490); ctx.curve_to(70, -480, 72, -440, 50, -410); ctx.curve_to(30, -395, 10, -420, 0, -455); ctx.close_path(); ctx.fill()
    ctx.move_to(-28, -520); ctx.curve_to(-20, -560, 50, -565, 62, -530); ctx.line_to(82, -524); ctx.line_to(60, -515); ctx.line_to(-28, -512); ctx.close_path(); ctx.fill()
    ctx.restore()
    # arm to the cane
    cb = 6 * sw
    ctx.set_line_width(30); ctx.move_to(20, -430); ctx.line_to(60, -330); ctx.line_to(95 + cb, -290); ctx.stroke()
    ctx.set_line_width(12); ctx.move_to(100 + cb, -295); ctx.line_to(112 + cb * 2, 0); ctx.stroke()
    ctx.move_to(85 + cb, -300); ctx.curve_to(90 + cb, -325, 115 + cb, -325, 108 + cb, -292); ctx.stroke()
    ctx.restore()
    return (x + d * 18 * k, base - 500 * k), 44 * k, (x + d * 100 * k, base - 295 * k)

def ref_head_details(ctx, P, d):
    """flat cap, nose and beard on the articulated (sitting) grandpa, so he matches the reference look."""
    hx, hy = P["head"]; R = P["B"]["R"]; k = R / 44.0
    ctx.save(); ctx.translate(hx - d * 18 * k, hy + 500 * k); ctx.scale(k * d, k)
    ctx.move_to(58, -505); ctx.line_to(72, -485); ctx.line_to(56, -480); ctx.close_path(); ctx.fill()
    ctx.move_to(20, -490); ctx.curve_to(70, -480, 72, -440, 50, -410); ctx.curve_to(30, -395, 10, -420, 0, -455); ctx.close_path(); ctx.fill()
    ctx.move_to(-28, -520); ctx.curve_to(-20, -560, 50, -565, 62, -530); ctx.line_to(82, -524); ctx.line_to(60, -515); ctx.line_to(-28, -512); ctx.close_path(); ctx.fill()
    ctx.restore()

# ---------------------------------------------------------------- cinematic silhouette body (cine scenes)
def _seg(ctx, a, b, r0, r1):
    """tapered rounded limb segment from a (radius r0) to b (radius r1), added to the current path"""
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1e-6
    nx, ny = -dy / L, dx / L
    ang = math.atan2(dy, dx)
    ctx.new_sub_path()
    ctx.arc(b[0], b[1], r1, ang - math.pi / 2, ang + math.pi / 2)
    ctx.arc(a[0], a[1], r0, ang + math.pi / 2, ang + 3 * math.pi / 2)
    ctx.close_path()

def _smooth_closed(ctx, pts):
    """closed Catmull-Rom curve through pts"""
    n = len(pts)
    ctx.move_to(*pts[0])
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        ctx.curve_to(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    ctx.close_path()

BODY = {   # (front, back) half-widths along the torso, hip -> neck, in BASE units
    "m": [(0.0, 21, 23), (0.32, 19, 20), (0.66, 25, 21), (0.88, 21, 23), (1.0, 9, 10)],
    "f": [(0.0, 21, 26), (0.34, 16, 17), (0.64, 24, 18), (0.88, 18, 20), (1.0, 8, 9)],
    "c": [(0.0, 19, 20), (0.35, 19, 18), (0.68, 21, 19), (0.9, 18, 19), (1.0, 9, 9)],
}

def sil_figure(ctx, f, P, style):
    """smooth, well-proportioned silhouette person (tapered limbs, shaped torso, hair per role).
    Only the shape matters: draw_cine turns everything into a backlit silhouette."""
    d = f["dir"]; s = f["s"]; who = f["who"]; B = P["B"]; R = B["R"] * 1.1
    k = s * (1.18 if who == "child" else 1.0)
    fem = who in ("mom", "grandma")
    ctx.set_source_rgba(0.9, 0.88, 0.85, 1)
    ctx.new_path()
    # legs: thigh, shin, shoe
    for sd in "lr":
        hip = P["hip"]; kn = P[sd + "knee"]; ft = P[sd + "foot"]
        _seg(ctx, hip, kn, 21 * k, 15 * k); _seg(ctx, kn, ft, 14.5 * k, 9 * k)
        ctx.new_sub_path(); ctx.save(); ctx.translate(ft[0] + d * 10 * k, ft[1] + 1 * k); ctx.scale(22 * k, 9 * k)
        ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    ctx.fill()
    # torso
    hx, hy = P["hip"]; nx_, ny_ = P["neck"]
    ux, uy = nx_ - hx, ny_ - hy; L = math.hypot(ux, uy) or 1; ux, uy = ux / L, uy / L
    fx, fy = d * -uy, d * ux                    # towards the front
    prof = BODY["f" if fem else ("c" if who == "child" else "m")]
    front = []; back = []
    for p_, fr, bk in prof:
        cx, cy = hx + (nx_ - hx) * p_, hy + (ny_ - hy) * p_
        front.append((cx + fx * fr * k, cy + fy * fr * k)); back.append((cx - fx * bk * k, cy - fy * bk * k))
    _smooth_closed(ctx, front + back[::-1]); ctx.fill()
    if fem:   # A-line skirt / dress down to the knees
        wy = lambda p_: (hx + (nx_ - hx) * p_, hy + (ny_ - hy) * p_)
        w0 = wy(0.3)
        kx = [P["lknee"][0], P["rknee"][0]]; ky = max(P["lknee"][1], P["rknee"][1])
        ctx.move_to(w0[0] + fx * 15 * k, w0[1] + fy * 15 * k)
        ctx.curve_to(max(kx) + d * 0 + 30 * k * (1 if d > 0 else 0), ky - 40 * k, max(kx) + 26 * k, ky - 10 * k, max(kx) + 26 * k, ky + 14 * k)
        ctx.line_to(min(kx) - 26 * k, ky + 14 * k)
        ctx.curve_to(min(kx) - 26 * k, ky - 10 * k, min(kx) - 20 * k, ky - 40 * k, w0[0] - fx * 16 * k, w0[1] - fy * 16 * k)
        ctx.close_path(); ctx.fill()
    # neck + head
    hdx, hdy = P["head"]
    _seg(ctx, (nx_, ny_), (lerp(nx_, hdx, 0.55), lerp(ny_, hdy, 0.55)), 8.5 * k, 8 * k); ctx.fill()
    ctx.arc(hdx, hdy, R, 0, 2 * math.pi); ctx.fill()
    # face profile: nose and chin towards the front
    ctx.move_to(hdx + d * R * 0.82, hdy - R * 0.25); ctx.line_to(hdx + d * R * 1.2, hdy + R * 0.1)
    ctx.line_to(hdx + d * R * 0.86, hdy + R * 0.28); ctx.close_path(); ctx.fill()
    ctx.save(); ctx.translate(hdx + d * R * 0.35, hdy + R * 0.62); ctx.scale(R * 0.55, R * 0.42); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    # hair
    if who == "mom":
        ctx.save(); ctx.translate(hdx - d * R * 1.05, hdy + R * 0.15); ctx.rotate(d * 0.35); ctx.scale(R * 0.38, R * 0.85)
        ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
        ctx.arc(hdx - d * R * 0.1, hdy - R * 0.12, R * 1.08, math.pi, 2 * math.pi); ctx.fill()
    elif who == "grandma":
        ctx.arc(hdx - d * R * 0.55, hdy - R * 0.78, R * 0.48, 0, 2 * math.pi); ctx.fill()
    elif who == "teen":
        ctx.arc(hdx - d * R * 0.05, hdy - R * 0.1, R * 1.12, math.pi * 0.95, math.pi * 2.05); ctx.fill()
        ctx.move_to(hdx + d * R * 0.6, hdy - R * 0.9); ctx.line_to(hdx + d * R * 1.15, hdy - R * 0.35); ctx.line_to(hdx + d * R * 0.5, hdy - R * 0.45); ctx.close_path(); ctx.fill()
    elif who == "child":
        ctx.move_to(hdx - d * R * 0.2, hdy - R * 0.9); ctx.curve_to(hdx + d * R * 0.1, hdy - R * 1.6, hdx + d * R * 0.6, hdy - R * 1.4, hdx + d * R * 0.4, hdy - R * 0.85)
        ctx.close_path(); ctx.fill()
    elif who == "dad":
        ctx.arc(hdx - d * R * 0.08, hdy - R * 0.05, R * 1.06, math.pi * 1.0, math.pi * 1.9); ctx.fill()
    elif who == "grandpa":
        ref_head_details(ctx, P, d)
    # arms: upper arm, forearm, hand
    sh = P["sh"]
    for sd in "lr":
        e = P[sd + "elb"]; hn = P[sd + "hand"]
        _seg(ctx, sh, e, 14 * k, 11 * k); _seg(ctx, e, hn, 11 * k, 8.5 * k)
        ctx.new_sub_path(); ctx.arc(hn[0], hn[1], 10 * k, 0, 2 * math.pi)
    ctx.fill()
    P = dict(P); P["B"] = dict(B); P["B"]["R"] = R
    return P

def draw_figure(ctx, f, mode, style):
    """mode: 'glow' | 'main'"""
    P = figure_points(f["pose"], f["hip"], f["dir"], f["s"], f["head_k"])
    if getattr(style, "stage_look", False):
        if mode == "glow":
            return
        c = style.stage_c
        P2 = STAGE.glow_figure(ctx, P, f, c, dark=f["who"] == "grandpa")
        if f.get("cane"):
            x, y = P2["rhand"]
            ctx.set_source_rgba(*c["glow"], 0.9); ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(x, y); ctx.line_to(x + f["dir"] * 18, FLOOR - 4); ctx.stroke()
        STAGE.props_in_hand(ctx, f, P2, c)
        return P2
    B = P["B"]; w = B["w"]; d = f["dir"]
    who = f["who"]
    ref = getattr(style, "ref_look", False) and who == "grandpa"
    if ref and f.get("cane"):
        if mode == "glow":
            return
        s_ = f["s"]; h = 460 * s_
        base = f["hip"][1] + (BASE["Th"] + BASE["Sh"]) * s_ + BASE["w"] * s_ * 0.5
        ctx.set_source_rgba(0.86, 0.84, 0.81, 1)
        head, R, hand = ref_grandpa(ctx, f["hip"][0], base, h, d, getattr(style, "frame_t", 0.0), f.get("walk_ph"))
        P = dict(P); P["head"] = head; P["B"] = dict(B); P["B"]["R"] = R; P["rhand"] = hand; P["ref"] = True
        return P
    if getattr(style, "ref_look", False):
        if mode == "glow":
            return
        P2 = sil_figure(ctx, f, P, style)
        if f.get("phone"):
            x, y = P2["rhand"]; ctx.set_source_rgba(0.9, 0.88, 0.85, 1); ctx.rectangle(x - 10, y - 26, 20, 34); ctx.fill()
        if f.get("ball_hand"):
            x, y = P2["rhand"]; ctx.arc(x + d * 14 * f["s"], y - 10 * f["s"], 22 * f["s"], 0, 2 * math.pi); ctx.fill()
        return P2
    if mode == "glow":
        lr, lg, lb = style.lamp
        for extra, a in ((34, 0.035), (20, 0.05), (10, 0.07)):
            for chain in (("hip", "neck"), ("lhand", "lelb", "sh", "relb", "rhand"),
                          ("lfoot", "lknee", "hip", "rknee", "rfoot")):
                limb(ctx, [P[c] for c in chain], w + extra * f["s"], (lr, lg, lb, a))
            ctx.set_source_rgba(lr, lg, lb, a)
            ctx.arc(*P["head"], B["R"] + extra * 0.5 * f["s"], 0, 2 * math.pi); ctx.fill()
        return
    back = (0.66, 0.64, 0.61, 1); backhi = (0.76, 0.74, 0.71, 1)
    main = (0.86, 0.84, 0.81, 1); mainhi = (1, 0.99, 0.97, 1)
    # back limbs (left side is far side)
    limb(ctx, [P["lhip"] if "lhip" in P else P["hip"], P["lknee"], P["lfoot"]], w, back, backhi)
    limb(ctx, [P["sh"], P["lelb"], P["lhand"]], w * 0.92, back, backhi)
    # torso
    limb(ctx, [P["hip"], P["neck"]], w * 1.5, main, mainhi)
    if who in ("dad",):
        ctx.set_source_rgba(0.78, 0.16, 0.14, 1); ctx.set_line_width(7 * f["s"])
        nx, ny = P["neck"]; hx, hy = P["hip"]
        fx = d * w * 0.45
        ctx.move_to(nx + fx, ny + 12 * f["s"]); ctx.line_to(lerp(nx, hx, 0.55) + fx, lerp(ny, hy, 0.55)); ctx.stroke()
    if who in ("mom", "grandma"):
        # simple skirt silhouette
        hx, hy = P["hip"]
        ctx.set_source_rgba(*main)
        ctx.move_to(hx - 30 * f["s"], hy - 30 * f["s"]); ctx.line_to(hx + 30 * f["s"], hy - 30 * f["s"])
        ctx.line_to(hx + 48 * f["s"], hy + 40 * f["s"]); ctx.line_to(hx - 48 * f["s"], hy + 40 * f["s"]); ctx.close_path(); ctx.fill()
    limb(ctx, [P["hip"], P["rknee"], P["rfoot"]], w, main, mainhi)
    # head (sphere shading)
    hx, hy = P["head"]; R = B["R"]
    g = cairo.RadialGradient(hx - R * 0.35 * -d, hy - R * 0.4, R * 0.1, hx, hy, R * 1.05)
    g.add_color_stop_rgb(0, 1, 0.99, 0.97); g.add_color_stop_rgb(1, 0.72, 0.70, 0.67)
    ctx.set_source(g); ctx.arc(hx, hy, R, 0, 2 * math.pi); ctx.fill()
    if ref:
        ctx.set_source_rgba(0.86, 0.84, 0.81, 1); ref_head_details(ctx, P, d)
    elif who in ("grandpa",):
        # fluffy full beard: overlapping puffs on the lower front of the face, hanging below the chin
        puffs = [(0.55, 0.45, 0.42), (0.25, 0.7, 0.45), (-0.1, 0.62, 0.4), (0.45, 0.85, 0.4),
                 (0.12, 1.02, 0.42), (0.35, 1.25, 0.32), (0.75, 0.62, 0.3)]
        for pass_, col, grow in ((0, (0.52, 0.49, 0.45, 0.9), 3.5), (1, None, 0)):
            for px, py, pr in puffs:
                cx, cy, rr = hx + d * R * px, hy + R * py, R * pr + grow
                if col:
                    ctx.set_source_rgba(*col)
                else:
                    bg = cairo.RadialGradient(cx - d * rr * 0.3, cy - rr * 0.4, rr * 0.1, cx, cy, rr)
                    bg.add_color_stop_rgb(0, 0.99, 0.98, 0.95); bg.add_color_stop_rgb(1, 0.84, 0.82, 0.78)
                    ctx.set_source(bg)
                ctx.arc(cx, cy, rr, 0, 2 * math.pi); ctx.fill()
        if f.get("talk", 0) > 0.03:
            mo = f["talk"]
            ctx.save(); ctx.translate(hx + d * R * 0.7, hy + R * 0.52); ctx.scale(R * 0.2, R * (0.05 + 0.16 * mo))
            ctx.set_source_rgba(0.18, 0.12, 0.1, 0.9); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        # moustache
        ctx.set_source_rgba(0.6, 0.57, 0.53, 1); ctx.set_line_width(3)
        ctx.move_to(hx + d * R * 0.4, hy + R * 0.3); ctx.curve_to(hx + d * R * 0.65, hy + R * 0.22, hx + d * R * 0.85, hy + R * 0.3, hx + d * R * 0.98, hy + R * 0.42)
        ctx.stroke()
        # glasses
        ctx.set_source_rgba(0.25, 0.22, 0.2, 1); ctx.set_line_width(3)
        ctx.arc(hx + d * R * 0.62, hy - R * 0.08, R * 0.2, 0, 2 * math.pi); ctx.stroke()
        ctx.move_to(hx + d * R * 0.42, hy - R * 0.1); ctx.line_to(hx - d * R * 0.2, hy - R * 0.16); ctx.stroke()
    if who in ("grandma", "mom"):
        ctx.set_source_rgba(0.9, 0.88, 0.85, 1)
        ctx.arc(hx - d * R * 0.55, hy - R * 0.55, R * 0.42, 0, 2 * math.pi); ctx.fill()
    if who == "teen":
        # headphones
        ctx.set_source_rgba(0.2, 0.2, 0.22, 1); ctx.set_line_width(5)
        ctx.arc(hx, hy, R * 1.08, math.pi * 1.05, math.pi * 1.95); ctx.stroke()
    # front arm
    limb(ctx, [P["sh"], P["relb"], P["rhand"]], w * 0.92, main, mainhi)
    # items in hand
    if f.get("cane"):
        x, y = P["rhand"]
        ctx.set_source_rgba(0.45, 0.3, 0.18, 1); ctx.set_line_width(9)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(x, y); ctx.line_to(x + d * 18, FLOOR - 4); ctx.stroke()
        ctx.arc(x - d * 10, y, 12, math.pi, 2 * math.pi if d > 0 else math.pi); ctx.stroke()
    if f.get("phone"):
        x, y = P["rhand"]
        ctx.set_source_rgba(0.1, 0.1, 0.12, 1)
        ctx.rectangle(x - 10, y - 26, 20, 34); ctx.fill()
        g = cairo.RadialGradient(x, y - 10, 2, x, y - 10, 160 * f["s"])
        g.add_color_stop_rgba(0, 0.55, 0.75, 1, 0.55); g.add_color_stop_rgba(1, 0.55, 0.75, 1, 0)
        ctx.set_source(g); ctx.arc(x, y - 10, 160 * f["s"], 0, 2 * math.pi); ctx.fill()
    if f.get("ball_hand"):
        x, y = P["rhand"]
        ball(ctx, x + d * 14 * f["s"], y - 10 * f["s"], 22 * f["s"])
    return P

# ---------------------------------------------------------------- props
def ball(ctx, x, y, r=22):
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r)
    g.add_color_stop_rgb(0, 1, 0.45, 0.4); g.add_color_stop_rgb(1, 0.6, 0.06, 0.06)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(1, 0.9, 0.85, 0.6); ctx.set_line_width(2)
    ctx.arc(x, y, r * 0.75, -0.3, 1.2); ctx.stroke()

def rounded(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()

WOOD = (0.24, 0.17, 0.12, 1); WOOD_HI = (0.33, 0.24, 0.17, 1)
FABRIC = (0.2, 0.22, 0.26, 1)

def armchair(ctx, hipx, hipy, d):
    bx = hipx - d * 58
    # legs
    ctx.set_source_rgba(*WOOD)
    for lx in (bx, hipx + d * 92):
        ctx.rectangle(lx - 6, hipy + 40, 12, FLOOR - hipy - 40); ctx.fill()
    # back
    ctx.set_source_rgba(*FABRIC)
    rounded(ctx, min(bx - d * 18, bx + d * 18) - 14, hipy - 240, 56, 290, 18); ctx.fill()
    # seat
    rounded(ctx, min(bx, hipx + d * 110) - 10, hipy + 8, 168 + 20, 46, 12); ctx.fill()
    # arm rest frame
    ctx.set_source_rgba(*WOOD_HI)
    ctx.set_line_width(14); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(bx, hipy - 58); ctx.line_to(hipx + d * 88, hipy - 58); ctx.stroke()
    ctx.move_to(hipx + d * 88, hipy - 58); ctx.line_to(hipx + d * 92, hipy + 40); ctx.stroke()

def office_chair(ctx, hipx, hipy, d):
    ctx.set_source_rgba(*WOOD)
    ctx.rectangle(hipx - 50, hipy + 14, 100, 16); ctx.fill()
    for lx in (hipx - 44, hipx + 38):
        ctx.rectangle(lx, hipy + 28, 9, FLOOR - hipy - 28); ctx.fill()
    ctx.rectangle(hipx - d * 52 - 5, hipy - 170, 11, 190); ctx.fill()

def desk(ctx, hipx, hipy, d, t, style):
    top = hipy - 62
    x0 = hipx + d * 70; x1 = hipx + d * 330
    xa, xb = min(x0, x1), max(x0, x1)
    ctx.set_source_rgba(*WOOD_HI); ctx.rectangle(xa, top, xb - xa, 16); ctx.fill()
    ctx.set_source_rgba(*WOOD)
    for lx in (xa + 14, xb - 26):
        ctx.rectangle(lx, top + 16, 12, FLOOR - top - 16); ctx.fill()
    # laptop
    lx = hipx + d * 150
    ctx.set_source_rgba(0.55, 0.56, 0.6, 1); ctx.rectangle(min(lx, lx + d * 110), top - 7, 110, 7); ctx.fill()
    ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    sx, sy = lx + d * 110, top - 7
    ex, ey = sx - d * 26, top - 100
    ctx.move_to(sx, sy); ctx.line_to(ex, ey); ctx.stroke()
    flick = 0.5 + 0.08 * math.sin(t * 9) + 0.05 * math.sin(t * 23)
    g = cairo.RadialGradient(ex, ey + 40, 5, ex, ey + 40, 260)
    g.add_color_stop_rgba(0, 0.45, 0.65, 1, flick); g.add_color_stop_rgba(1, 0.45, 0.65, 1, 0)
    ctx.set_source(g); ctx.arc(ex, ey + 40, 260, 0, 2 * math.pi); ctx.fill()
    # papers
    ctx.set_source_rgba(0.85, 0.83, 0.78, 1)
    ctx.rectangle(hipx + d * 280 - 25, top - 4, 50, 4); ctx.fill()

def lamp(ctx, x, style, t, on=True, h=560):
    top = FLOOR - h
    ctx.set_source_rgba(0.2, 0.18, 0.16, 1)
    ctx.rectangle(x - 4, top, 8, FLOOR - top); ctx.fill()
    ctx.rectangle(x - 40, FLOOR - 10, 80, 10); ctx.fill()
    lr, lg, lb = style.lamp
    ctx.move_to(x - 48, top); ctx.line_to(x + 48, top); ctx.line_to(x + 70, top + 80); ctx.line_to(x - 70, top + 80); ctx.close_path()
    if on:
        ctx.set_source_rgba(min(1, lr + 0.1), min(1, lg + 0.15), min(1, lb + 0.25), 1); ctx.fill()
    else:
        ctx.set_source_rgba(0.3, 0.27, 0.24, 1); ctx.fill()

def lamp_light(ctx, x, style, t, strength=1.0, h=560):
    top = FLOOR - h
    lr, lg, lb = style.lamp
    fl = strength * (0.95 + 0.04 * math.sin(t * 2.3) + 0.02 * math.sin(t * 7.1))
    g = cairo.RadialGradient(x, top + 60, 20, x, top + 300, 900)
    g.add_color_stop_rgba(0, lr, lg, lb, 0.42 * fl); g.add_color_stop_rgba(0.5, lr, lg, lb, 0.12 * fl); g.add_color_stop_rgba(1, lr, lg, lb, 0)
    ctx.set_source(g); ctx.rectangle(0, 0, W, H); ctx.fill()
    # light cone downward
    ctx.move_to(x - 70, top + 80); ctx.line_to(x + 70, top + 80); ctx.line_to(x + 330, FLOOR); ctx.line_to(x - 330, FLOOR); ctx.close_path()
    g2 = cairo.LinearGradient(0, top + 80, 0, FLOOR)
    g2.add_color_stop_rgba(0, lr, lg, lb, 0.16 * fl); g2.add_color_stop_rgba(1, lr, lg, lb, 0.03 * fl)
    ctx.set_source(g2); ctx.fill()

def window(ctx, x, y, t):
    w, h = 220, 250
    ctx.set_source_rgba(0.04, 0.06, 0.12, 1); ctx.rectangle(x, y, w, h); ctx.fill()
    rng = random.Random(4)
    for _ in range(18):
        sx, sy = x + rng.uniform(8, w - 8), y + rng.uniform(8, h - 8)
        a = 0.4 + 0.4 * math.sin(t * rng.uniform(1, 3) + rng.uniform(0, 6))
        ctx.set_source_rgba(1, 1, 1, a); ctx.arc(sx, sy, rng.uniform(1, 2.2), 0, 2 * math.pi); ctx.fill()
    mx, my = x + w * 0.68, y + h * 0.3
    ctx.set_source_rgba(1, 0.97, 0.85, 1); ctx.arc(mx, my, 20, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(0.04, 0.06, 0.12, 1); ctx.arc(mx + 9, my - 6, 18, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(0.22, 0.18, 0.15, 1); ctx.set_line_width(10)
    ctx.rectangle(x, y, w, h); ctx.stroke()
    ctx.set_line_width(6)
    ctx.move_to(x + w / 2, y); ctx.line_to(x + w / 2, y + h); ctx.move_to(x, y + h / 2); ctx.line_to(x + w, y + h / 2); ctx.stroke()

def door(ctx, x, style, open_=False):
    w, h = 180, 430
    y = FLOOR - h
    ctx.set_source_rgba(0.16, 0.13, 0.11, 1); ctx.rectangle(x - 10, y - 10, w + 20, h + 10); ctx.fill()
    if open_:
        lr, lg, lb = style.lamp
        dg = cairo.LinearGradient(x, 0, x + w, 0); dg.add_color_stop_rgba(0, lr * 0.8, lg * 0.7, lb * 0.55, 0.75); dg.add_color_stop_rgba(1, lr * 0.5, lg * 0.42, lb * 0.32, 0.6)
        ctx.set_source(dg); ctx.rectangle(x, y, w, h); ctx.fill()
        ctx.set_source_rgba(0.2, 0.17, 0.14, 1)
        ctx.move_to(x, y); ctx.line_to(x + 60, y + 30); ctx.line_to(x + 60, FLOOR - 10); ctx.line_to(x, FLOOR); ctx.close_path(); ctx.fill()
    else:
        ctx.set_source_rgba(0.24, 0.2, 0.17, 1); ctx.rectangle(x, y, w, h); ctx.fill()
        ctx.set_source_rgba(0.3, 0.26, 0.22, 1); ctx.set_line_width(3)
        ctx.rectangle(x + 20, y + 24, w - 40, h * 0.4); ctx.stroke()
        ctx.rectangle(x + 20, y + h * 0.5, w - 40, h * 0.42); ctx.stroke()
        ctx.set_source_rgba(0.7, 0.6, 0.4, 1); ctx.arc(x + w - 24, y + h * 0.52, 6, 0, 2 * math.pi); ctx.fill()

def rug(ctx, x):
    ctx.set_source_rgba(0.18, 0.12, 0.1, 0.9)
    ctx.save(); ctx.translate(x, FLOOR + 14); ctx.scale(320, 26); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()

def photo(ctx, x, y):
    ctx.set_source_rgba(0.3, 0.24, 0.18, 1); ctx.rectangle(x, y, 110, 130); ctx.fill()
    ctx.set_source_rgba(0.75, 0.7, 0.6, 1); ctx.rectangle(x + 10, y + 10, 90, 110); ctx.fill()
    ctx.set_source_rgba(0.5, 0.45, 0.4, 1)
    for cx, r in ((x + 38, 13), (x + 70, 10)):
        ctx.arc(cx, y + 50, r, 0, 2 * math.pi); ctx.fill()
        ctx.rectangle(cx - r * 0.8, y + 50 + r, r * 1.6, 45); ctx.fill()

def wall_clock(ctx, x, y, t, speed=1.0):
    r = 60
    ctx.set_source_rgba(0.85, 0.8, 0.7, 1); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(0.25, 0.2, 0.16, 1); ctx.set_line_width(6); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.stroke()
    for frac, L, wd in (((t * speed) / 720, r * 0.5, 6), ((t * speed) / 60, r * 0.78, 4)):
        a = frac * 2 * math.pi
        ctx.set_line_width(wd); ctx.move_to(x, y); ctx.line_to(x + L * math.sin(a), y - L * math.cos(a)); ctx.stroke()

def empty_chair(ctx, x, style, t):
    ctx.set_source_rgba(*WOOD_HI)
    ctx.rectangle(x - 45, FLOOR - 150, 90, 14); ctx.fill()
    ctx.rectangle(x - 45, FLOOR - 136, 10, 136); ctx.fill(); ctx.rectangle(x + 35, FLOOR - 136, 10, 136); ctx.fill()
    ctx.rectangle(x - 45, FLOOR - 320, 10, 180); ctx.fill()
    ctx.rectangle(x - 45, FLOOR - 320, 70, 12); ctx.fill()

# ---------------------------------------------------------------- text
def spaced_text(ctx, text, cx, y, size, color, bold=True, spacing=0.18, font=MONO, alpha=1.0):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    sp = size * spacing
    widths = [ctx.text_extents(ch).x_advance for ch in text]
    total = sum(widths) + sp * (len(text) - 1)
    x = cx - total / 2
    for ch, wd in zip(text, widths):
        ctx.set_source_rgba(0, 0, 0, 0.55 * alpha); ctx.move_to(x + 2, y + 3); ctx.show_text(ch)
        ctx.set_source_rgba(*color, alpha); ctx.move_to(x, y); ctx.show_text(ch)
        x += wd + sp
    return total

def rich_line(ctx, line, cx, y, size, base, accent, alpha, spacing=0.12):
    """*word* parts in accent colour."""
    parts = []
    hl = False
    for i, seg in enumerate(line.split("*")):
        if seg:
            parts.append((seg, i % 2 == 1))
    if KINETIC:   # big punchy headline: Inter Black, dark outline, accent words in gold
        ctx.select_font_face(CAPTION, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        size = size * 1.55
        ctx.set_font_size(size)
        tw = sum(ctx.text_extents(seg).x_advance for seg, _ in parts)
        if tw > 1000:
            size *= 1000 / tw; ctx.set_font_size(size); tw = 1000
        x = cx - tw / 2
        for seg, h in parts:
            ctx.move_to(x, y + 7); ctx.text_path(seg); ctx.set_source_rgba(0, 0, 0, 0.35 * alpha); ctx.fill()
            ctx.move_to(x, y); ctx.text_path(seg)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(size * 0.15)
            ctx.set_source_rgba(0.04, 0.02, 0.05, 0.9 * alpha); ctx.stroke_preserve()
            ctx.set_source_rgba(*((1.0, 0.8, 0.25) if h else (1, 1, 1)), alpha); ctx.fill()
            x += ctx.text_extents(seg).x_advance
        return tw
    ctx.select_font_face(MONO, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    sp = size * spacing
    chars = [(ch, h) for seg, h in parts for ch in seg]
    widths = [ctx.text_extents(ch).x_advance for ch, _ in chars]
    total = sum(widths) + sp * (len(chars) - 1)
    x = cx - total / 2
    for (ch, h), wd in zip(chars, widths):
        ctx.set_source_rgba(0, 0, 0, 0.6 * alpha); ctx.move_to(x + 2, y + 3); ctx.show_text(ch)
        ctx.set_source_rgba(*(accent if h else base), alpha); ctx.move_to(x, y); ctx.show_text(ch)
        x += wd + sp
    return total

def wrap(ctx, text, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if ctx.text_extents(t).x_advance > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines

KEYWORDS = {"today", "never", "now", "gone", "every", "always", "alone", "together", "plan", "planned", "time", "life",
            "grandpa", "grandma", "mom", "dad", "phone", "phones", "work", "money", "free", "first", "laughed", "laughing"}

STOP = {"a", "an", "the", "to", "with", "his", "her", "of", "on", "in", "and", "at", "for", "by", "their", "my", "your", "each", "so", "he", "she", "they", "it", "was", "were", "is", "into", "from", "than", "every"}

def _chunks(text):
    words = text.split(); out = []; cur = []
    for w in words:
        cur.append(w)
        weak = w.lower().strip(".,!?:;") in STOP
        if not weak and (len(cur) >= 3 or w[-1:] in ".,!?:;" or (len(cur) == 2 and len(" ".join(cur)) > 16)) or len(cur) >= 4:
            out.append(cur); cur = []
    if cur: out.append(cur)
    if len(out) > 1 and len(out[-1]) == 1 and len(out[-2]) <= 3:
        last = out.pop(); out[-1] = out[-1] + last
    return out

def kinetic_caption(ctx, text, alpha, t, dur, y0=1600):
    """big, bold, 1-3 words at a time, popping in; keywords and numbers in gold (the Shorts style that holds attention)"""
    if not text or alpha <= 0:
        return
    ch = _chunks(text)
    lens = [max(4, len(" ".join(c))) for c in ch]
    t0, t1 = 0.12, max(0.6, dur - 0.15)
    tot = sum(lens); acc = 0; k = len(ch) - 1; st = t0
    for i, L in enumerate(lens):
        a0 = t0 + (t1 - t0) * acc / tot; a1 = t0 + (t1 - t0) * (acc + L) / tot
        if t < a1 or i == len(ch) - 1:
            k = i; st = a0; break
        acc += L
    words = [w.upper() for w in ch[k]]
    ctx.select_font_face(CAPTION, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    size = 92
    ctx.set_font_size(size)
    sp = ctx.text_extents(" ").x_advance
    widths = [ctx.text_extents(w).x_advance for w in words]
    total = sum(widths) + sp * (len(words) - 1)
    if total > 1000:
        size = size * 1000 / total; ctx.set_font_size(size)
        sp = ctx.text_extents(" ").x_advance; widths = [ctx.text_extents(w).x_advance for w in words]; total = sum(widths) + sp * (len(words) - 1)
    u = max(0.0, min(1.0, (t - st) / 0.18))
    pop = 1 + 0.12 * math.sin(u * math.pi) if u < 1 else 1.0
    sc = (0.78 + 0.22 * ease(u)) * pop
    ctx.save(); ctx.translate(W / 2, y0); ctx.scale(sc, sc); ctx.translate(-W / 2, -y0)
    x = W / 2 - total / 2
    for w, wd in zip(words, widths):
        key = any(c.isdigit() for c in w) or w.strip(".,!?:;'\"").lower() in KEYWORDS
        ctx.move_to(x, y0 + 8); ctx.text_path(w)
        ctx.set_source_rgba(0, 0, 0, 0.35 * alpha); ctx.fill()
        ctx.move_to(x, y0); ctx.text_path(w)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(size * 0.16)
        ctx.set_source_rgba(0.04, 0.02, 0.05, 0.92 * alpha); ctx.stroke_preserve()
        ctx.set_source_rgba(*(HILITE if key else (1, 1, 1)), alpha); ctx.fill()
        x += wd + sp
    ctx.restore()

KINETIC = True
HILITE = (1.0, 0.8, 0.25)    # keyword colour, set per scene: amber back then, ice blue today, red in the hook

def subtitle(ctx, text, alpha, t_in_scene, dur, y0=1530):
    if not text:
        return
    if KINETIC:
        return kinetic_caption(ctx, text, alpha, t_in_scene, dur, y0=y0 + 70)
    ctx.select_font_face(SANS, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(44)
    lines = wrap(ctx, text, 900)
    words_total = len(text.split())
    # karaoke-style: words light up across the first 85% of the scene
    lit = int(words_total * min(1, (t_in_scene / max(0.1, dur * 0.85)))) + 1
    y = y0
    k = 0
    for ln in lines:
        ws = ln.split()
        widths = [ctx.text_extents(w + " ").x_advance for w in ws]
        x = W / 2 - sum(widths) / 2
        for w, wd in zip(ws, widths):
            on = k < lit
            ctx.set_source_rgba(0, 0, 0, 0.7 * alpha); ctx.move_to(x + 2, y + 3); ctx.show_text(w)
            ctx.set_source_rgba(1, 1, 1, (1.0 if on else 0.38) * alpha); ctx.move_to(x, y); ctx.show_text(w)
            x += wd; k += 1
        y += 58

def bubble(ctx, text, hx, hy, alpha, pop):
    ctx.select_font_face(CAPTION, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    size = 46
    ctx.set_font_size(size)
    tw = ctx.text_extents(text).x_advance + len(text) * 2
    bw, bh = tw + 56, 88
    bx = max(30, min(W - 30 - bw, hx - bw / 2))
    by = hy - 175
    ctx.save()
    cx, cy = bx + bw / 2, by + bh / 2
    sc = 0.6 + 0.4 * pop
    ctx.translate(cx, cy); ctx.scale(sc, sc); ctx.translate(-cx, -cy)
    ctx.set_source_rgba(0.98, 0.97, 0.94, alpha)
    rounded(ctx, bx, by, bw, bh, 22); ctx.fill()
    tx = max(bx + 30, min(bx + bw - 30, hx))
    ctx.move_to(tx - 14, by + bh - 2); ctx.line_to(tx + 14, by + bh - 2); ctx.line_to(tx + 4, by + bh + 26); ctx.close_path(); ctx.fill()
    x = bx + 28
    for ch in text:
        ctx.set_source_rgba(0.08, 0.07, 0.07, alpha); ctx.move_to(x, by + 61); ctx.show_text(ch)
        x += ctx.text_extents(ch).x_advance + 2
    ctx.restore()

# ---------------------------------------------------------------- scene logic
def default_x(i, n):
    return {1: [560], 2: [380, 720], 3: [260, 560, 840]}[n][i]

def actor_state(a, i, n, t, dur, style):
    if getattr(style, "stage_look", False):
        r = actor_state_stage(a, i, n, t, dur, style)
        if r is not None:
            return r
    return actor_state_classic(a, i, n, t, dur, style)

def actor_state_stage(a, i, n, t, dur, style):
    """pose-to-pose motion (motion.py) for the stage look; None = use the classic code"""
    who = a.get("who", "grandpa")
    act = a.get("action", "stand")
    d = a.get("dir", 1 if i == 0 and n > 1 else -1)
    lk = look(who); s = lk["s"]
    x = a.get("x", default_x(i, n) + style.jitter * 0.5)
    stand_y = FLOOR - (BASE["Th"] + BASE["Sh"]) * s - BASE["w"] * s * 0.5
    sit_y = FLOOR - BASE["Sh"] * s - BASE["w"] * s * 0.5 - 4
    seed = MO.person_seed(i, who)
    spd = a.get("speed", 1.0) * (0.93 + 0.14 * seed)
    st = dict(who=who, dir=d, s=s, head_k=lk["head_k"], furniture=None)
    tt = t + seed * 3.7
    if act in ("walk_in", "walk_out"):
        frm = a.get("from", -150 if d > 0 else W + 150); to = a.get("to", x)
        if act == "walk_out":
            frm, to = a.get("from", x), a.get("to", W + 150 if d > 0 else -150)
        wt = a.get("walk_time", min(2.2, dur * 0.6))
        u = (t / wt) if act == "walk_in" else ((t - (dur - wt)) / wt)
        p = MO.smooth(u) if act == "walk_in" else MO.ease_in(u) * 0.4 + MO.smooth(u) * 0.6
        cx = lerp(frm, to, p)
        moving = 0 < u < 1
        ph = abs(cx - frm) / (62 * s)
        if moving:
            pose, bob = MO.walk(ph, s, heavy=0.5 if who == "grandpa" else 0.0)
            amt = min(1.0, min(u, 1 - u) * 6)              # start/stop the stride smoothly
            pose = MO.mix(MO.STAND, pose, MO.smooth(amt)); bob *= amt
        else:
            pose, bob, _ = MO.idle(tt, s, seed)
            if act == "walk_in" and u >= 1:              # arrive: a little settle
                pose = MO.mix(MO.P(torso=172, head=6, lth=10, rth=-12, lsh=0, rsh=-14), pose, MO.clamp(MO.spring((u - 1) * wt * 2.2)))
        if a.get("hold") == "ball":
            pose["rua"], pose["rfa"] = 24, 70
        st.update(hip=(cx, stand_y + bob), pose=pose)
        st["ball_hand"] = a.get("hold") == "ball"
        if who == "grandpa": st["cane"] = True
        return st
    if act == "run":
        frm = a.get("from", -150 if d > 0 else W + 150); to = a.get("to", W + 150 if d > 0 else -150)
        wt = a.get("walk_time", dur * 0.9)
        u = (t - a.get("at", 0.0)) / wt
        p = MO.clamp(u)
        cx = lerp(frm, to, p * 0.85 + MO.smooth(p) * 0.15)
        ph = abs(cx - frm) / (48 * s)
        pose, bob = MO.run(ph, s)
        if u >= 1:
            pose, bob, _ = MO.idle(tt, s, seed, MO.P(torso=170, head=8, lua=20, rua=-10, lfa=60, rfa=30))
        st.update(hip=(cx, stand_y + bob), pose=pose)
        st["ball_hand"] = a.get("hold") == "ball"
        return st
    if act in ("skate", "bike"):                          # travelling activities, like run
        frm = a.get("from", -200 if d > 0 else W + 200); to = a.get("to", W + 200 if d > 0 else -200)
        wt = a.get("walk_time", dur * 0.95)
        u = MO.clamp((t - a.get("at", 0.0)) / wt)
        cx = lerp(frm, to, u)
        if act == "skate":
            pose, bob = MO.skate(abs(cx - frm) / (120 * s), s); hy = stand_y + bob
        else:
            pose, bob = MO.bike(abs(cx - frm) / (70 * s), s); hy = stand_y - 40 * s
        st.update(hip=(cx, hy), pose=pose, prop=act, ph=abs(cx - frm))
        return st
    MORE = {"wave": MO.wave, "clap": MO.clap, "hug": MO.hug, "point": MO.point, "read": MO.read, "fish": MO.fish,
            "guitar": MO.guitar, "kite": MO.kite_fly, "dig": MO.dig, "cook": MO.cook, "paint": MO.paint,
            "sit_ground": MO.sit_ground, "blow_candles": MO.blow}
    if act in MORE:
        pose, y = MORE[act](tt if act not in ("wave", "hug", "point") else t, s, seed, spd)
        if act in ("wave", "hug", "point"):
            pose = MO.mix(pose, MO.idle(tt, s, seed, pose)[0], 0.5)
        hy = stand_y + y
        if act == "sit_ground":
            hy = FLOOR - 47 * s - BASE["w"] * s * 0.5
            ph = float(a.get("phone", 0.0))
            if ph > 0.5:                                  # on the phone: head down, hands up in front
                pose = dict(pose); pose["head"] = pose.get("head", 0) + 22; st["phone"] = True
            lookk = float(a.get("look", 0.0))             # looking up at Grandpa
            if lookk > 0 and ph <= 0.5:
                pose = dict(pose); pose["head"] = pose.get("head", 0) - 14 * lookk
        st.update(hip=(x, hy), pose=pose, prop=act, t=t)
        return st
    fbinfo = getattr(style, "football", None)
    if act in ("throw", "catch") and fbinfo and fbinfo[1] and fbinfo[0] and i in fbinfo[0]:
        return None                                      # football kicks keep their keyed code
    dx = 0.0
    if act == "jump":
        pose, y = MO.jump(tt, s, seed, spd)
    elif act == "cheer":
        pose, y = MO.cheer(t, s, seed, spd)
    elif act == "dance":
        pose, y, dx = MO.dance(t, s, seed, spd)
    elif act == "laugh":
        pose, y = MO.laugh(tt, s, seed)
    elif act in ("throw", "catch"):
        pose = MO.throw(t, s, seed, act == "catch", spd); y = 0.0
    elif act in ("stand", "stand_cane", "hold_ball"):
        base = MO.P(torso=172, head=-6, lth=6, rth=-4, lsh=4, rsh=-4, lua=-4, rua=28, lfa=6, rfa=40) if who == "grandpa" else \
            (MO.P(lua=8, rua=24, lfa=12, rfa=70) if act == "hold_ball" else MO.STAND)
        pose, y, dx = MO.idle(tt, s, seed, base)
        if who == "grandpa": st["cane"] = True
        st["ball_hand"] = act == "hold_ball" or a.get("hold") == "ball"
    elif act == "rock":
        # Grandpa telling in his rocking chair (owner 2026-11-30: same look as every other scene)
        talk = float(a.get("talk", 0.0))
        base = dict(POSES["sit_hunch"]) if who == "grandpa" else dict(POSES["sit"])
        rk = math.sin(t * 1.5)
        base["torso"] += 3.0 * rk + 1.0 * MO.noise(tt * 0.4, seed)
        base["head"] += 2.0 * math.sin(t * 1.2) + 5.0 * talk * math.sin(t * 7.0) * math.sin(t * 2.3)
        base["rua"] += -25 * talk * (0.6 + 0.4 * math.sin(t * 2.1)); base["rfa"] += -40 * talk * (0.5 + 0.5 * math.sin(t * 3.3))
        st.update(hip=(x + 7 * rk * d, sit_y), pose=base, furniture="rocking", rock=rk)
        return st
    elif act in ("sit_armchair", "sit_phone", "look_up"):
        if act == "sit_phone":
            base = dict(POSES["sit_phone"]); st["phone"] = True
            base["rfa"] += 4 * max(0.0, math.sin(tt * 5.0)) ** 8      # thumb flicks, not a robot wobble
            base["head"] += 2 * MO.noise(tt * 0.5, seed)
        elif act == "look_up":
            k = MO.clamp(MO.spring((t - a.get("at", dur * 0.5)) / 0.9, 6, 8))
            base = MO.mix(POSES["sit_phone"], POSES["sit_up"], k); st["phone"] = k < 0.5
        else:
            base = dict(POSES["sit_hunch" if who == "grandpa" else "sit"])
        base["torso"] += 1.4 * math.sin(tt * 1.6) + 1.0 * MO.noise(tt * 0.4, seed)
        st.update(hip=(x, sit_y), pose=base, furniture="armchair")
        return st
    else:
        return None
    st.update(hip=(x + dx, stand_y + y), pose=pose)
    return st

def actor_state_classic(a, i, n, t, dur, style):
    who = a.get("who", "grandpa")
    act = a.get("action", "stand")
    d = a.get("dir", 1 if i == 0 and n > 1 else -1)
    lk = look(who)
    s = lk["s"]
    x = a.get("x", default_x(i, n) + style.jitter * 0.5)
    stand_y = FLOOR - (BASE["Th"] + BASE["Sh"]) * s - BASE["w"] * s * 0.5
    sit_y = FLOOR - BASE["Sh"] * s - BASE["w"] * s * 0.5 - 4
    st = dict(who=who, dir=d, s=s, head_k=lk["head_k"], furniture=None)
    if who == "grandpa" and act in ("stand", "stand_cane", "walk_in", "walk_out"):
        st["cane"] = True
    if act in ("walk_in", "walk_out"):
        frm = a.get("from", -150 if d > 0 else W + 150)
        to = a.get("to", x)
        if act == "walk_out":
            frm, to = a.get("from", x), a.get("to", W + 150 if d > 0 else -150)
        wt = a.get("walk_time", min(2.2, dur * 0.6))
        p = ease(t / wt) if act == "walk_in" else ease((t - (dur - wt)) / wt)
        cx = lerp(frm, to, p)
        moving = 0 < p < 1
        ph = (cx / (70 * s))
        pose = walk_pose(ph) if moving else dict(POSES["stand"])
        if not moving and a.get("hold") == "ball":
            pose = dict(POSES["hold_ball"])
        if moving and a.get("hold") == "ball":
            pose["rua"], pose["rfa"] = 24, 70
        bob = -5 * abs(math.cos(ph)) * s if moving else 0
        if who == "grandpa":
            pose["torso"] = 172
            if moving:
                st["walk_ph"] = ph
        st.update(hip=(cx, stand_y + bob), pose=pose)
        st["ball_hand"] = a.get("hold") == "ball"
        return st
    if act == "run":
        # runs across the screen (from -> to), fast strides, leaning forward
        frm = a.get("from", -150 if d > 0 else W + 150); to = a.get("to", W + 150 if d > 0 else -150)
        wt = a.get("walk_time", dur * 0.9)
        p = min(1.0, max(0.0, (t - a.get("at", 0.0)) / wt))
        cx = lerp(frm, to, p)
        ph = cx / (55 * s) * d
        sn = math.sin(ph)
        pose = dict(torso=166, head=6, lth=40 * sn, rth=-40 * sn,
                    lsh=40 * sn - 50 * max(0, -math.cos(ph)), rsh=-40 * sn - 50 * max(0, math.cos(ph)),
                    lua=-45 * sn, rua=45 * sn, lfa=-45 * sn + 70, rfa=45 * sn + 70)
        bob = -10 * abs(math.cos(ph)) * s
        st.update(hip=(cx, stand_y + bob), pose=pose)
        st["ball_hand"] = a.get("hold") == "ball"
        return st
    fbinfo = getattr(style, "football", None)
    if act in ("throw", "catch") and fbinfo and fbinfo[1] and fbinfo[0] and i in fbinfo[0]:
        toss = fbinfo[0]; per = 1.05
        u = (t % per) / per; fwd = int(t // per) % 2 == 0
        kicker = toss[0] if fwd else toss[1]
        y = stand_y
        if i == kicker:
            sw = min(1.0, u / 0.2); back = math.sin(sw * math.pi)
            rec = ease((u - 0.25) / 0.35)
            rth = lerp(lerp(-38, 78, ease(sw)), 4, rec)
            pose = dict(torso=lerp(172, 186, ease(sw)) * (1 - rec) + 178 * rec, head=-6,
                        lth=6, rth=rth, lsh=4, rsh=rth - 70 * back - 10 * (1 - rec),
                        lua=lerp(10, 55, back), rua=lerp(-10, -45, back), lfa=lerp(20, 90, back), rfa=lerp(-10, -60, back))
            y -= 4 * s * back
        else:
            ph = t * 10 + i
            sn = math.sin(ph)
            trap = ease((u - 0.7) / 0.25) * (1 - ease((u - 0.96) / 0.04))
            pose = dict(torso=172, head=-4, lth=16 * sn, rth=lerp(-16 * sn, 35, trap), lsh=16 * sn - 30 * max(0, -math.cos(ph)),
                        rsh=lerp(-16 * sn - 30 * max(0, math.cos(ph)), 20, trap),
                        lua=-25 * sn, rua=25 * sn, lfa=-25 * sn + 70, rfa=25 * sn + 70)
            y -= 7 * s * abs(math.cos(ph))
        st.update(hip=(x, y), pose=pose)
        return st
    if act in ("jump", "cheer", "dance", "laugh", "throw", "catch"):
        ph = t * a.get("speed", 1.0) + i * 0.7
        pose = dict(POSES["stand"]); y = stand_y
        if act == "jump":
            # happy hops, arms up in the air
            hop = abs(math.sin(ph * 4.2))
            y -= 80 * s * hop
            k = hop
            pose.update(torso=180 - 6 * k, lth=lerp(3, 25, k), rth=lerp(-3, 10, k), lsh=lerp(3, -25, k), rsh=lerp(-3, -40, k),
                        lua=lerp(40, 150, k), rua=lerp(-40, -150, k), lfa=lerp(60, 165, k), rfa=lerp(-60, -165, k))
        elif act == "cheer":
            k = 0.5 + 0.5 * math.sin(ph * 6)
            pose.update(lua=lerp(130, 170, k), rua=lerp(-130, -170, k), lfa=lerp(150, 180, k), rfa=lerp(-150, -180, k))
            y -= 12 * s * k
        elif act == "dance":
            sw = math.sin(ph * 4)
            pose.update(torso=180 + 8 * sw, head=8 * sw, lth=10 + 14 * sw, rth=-10 + 14 * sw, lsh=10, rsh=-10,
                        lua=60 + 70 * sw, rua=-60 + 70 * sw, lfa=120 + 50 * sw, rfa=-120 + 50 * sw)
            y -= 14 * s * abs(math.sin(ph * 8))
        elif act == "laugh":
            k = abs(math.sin(ph * 9))
            pose.update(torso=172 - 5 * k, head=-18 - 10 * k, lua=14, rua=10, lfa=70, rfa=62)
            y -= 6 * s * k
        elif act in ("throw", "catch"):
            # arm swings for the ball toss (scene "toss": [i, j] draws the flying ball)
            k = 0.5 + 0.5 * math.sin(ph * 3.2 + (math.pi if act == "catch" else 0))
            pose.update(torso=176 + 6 * k, rua=lerp(-10, 150, k), rfa=lerp(30, 170, k), lua=lerp(20, 60, k), lfa=lerp(40, 100, k),
                        lth=8, rth=-12)
        st.update(hip=(x, y), pose=pose)
        return st
    if act in ("stand", "stand_cane", "hold_ball"):
        pose = dict(POSES["stand_cane" if (who == "grandpa" or act == "stand_cane") else ("hold_ball" if act == "hold_ball" else "stand")])
        pose["torso"] += 1.2 * math.sin(t * 1.3 + i)
        st.update(hip=(x, stand_y + 1.5 * math.sin(t * 1.3 + i)), pose=pose)
        st["ball_hand"] = act == "hold_ball" or a.get("hold") == "ball"
        return st
    if act in ("sit_armchair", "sit_phone", "look_up"):
        if act == "sit_phone":
            pose = dict(POSES["sit_phone"]); st["phone"] = True
        elif act == "look_up":
            k = ease((t - a.get("at", dur * 0.5)) / 0.8)
            pose = mix_pose(POSES["sit_phone"], POSES["sit_up"], k)
            st["phone"] = k < 0.5
        else:
            pose = dict(POSES["sit_hunch" if who == "grandpa" else "sit"])
        pose["torso"] += 1.5 * math.sin(t * 1.1 + i)  # breathing / rocking
        st.update(hip=(x, sit_y), pose=pose, furniture="armchair")
        return st
    if act == "narrate":
        amp = getattr(style, "amp", 0.0)
        gest = getattr(style, "gesture", 0.0)
        pose = dict(POSES["sit_up"])
        pose["torso"] = 176 + 1.5 * math.sin(t * 1.1) + 2 * gest
        pose["head"] = 4 + 4 * amp + 2 * math.sin(t * 0.7)
        pose["rua"] = lerp(16, 40, gest); pose["rfa"] = lerp(74, 120 + 10 * math.sin(t * 3), gest)
        st.update(hip=(x, sit_y), pose=pose, furniture="armchair", talk=amp)
        return st
    if act == "sit_desk":
        pose = dict(POSES["sit_desk"])
        typing = math.sin(t * 18) * 6
        pose["rfa"] += typing; pose["lfa"] -= typing
        st.update(hip=(x, sit_y), pose=pose, furniture="desk")
        return st
    raise ValueError("unknown action " + act)

def validate(script):
    if script.get("format") == "whatif":   # WHAT IF has its own scene keys (engine/whatif.py)
        import whatif
        errs = whatif.validate(script, [])
        if errs:
            raise ValueError("; ".join(errs))
        return
    errs = []
    sc = script.get("scenes", [])
    if not 1 <= len(sc) <= LIMITS["max_scenes"]:
        errs.append("scene count must be 1-%d" % LIMITS["max_scenes"])
    for k, s in enumerate(sc):
        p = "scene %d: " % k
        if "toss" in s and (len(s["toss"]) != 2 or max(s["toss"]) >= len(s.get("actors", []))):
            errs.append(p + "toss needs two actor indexes")
        if s.get("era", "then") not in ("then", "today"):
            errs.append(p + "era must be then or today")
        if s.get("type") == "tell" and s.get("part", "open") not in ("open", "end"):
            errs.append(p + "tell part must be open or end")
        if s.get("type", "room") not in ("room", "text", "cine", "tell", "split", "result", "ages") + tuple(ALLEG.TYPES) + tuple(META.TYPES) + tuple(MONOLOOK.TYPES) + tuple(LEGEND.TYPES) + tuple(DRAMA.TYPES) + tuple(HOUSE.TYPES) + tuple(QUAD.TYPES) + tuple(ESCAPE.TYPES) + tuple(PULSE.TYPES):
            errs.append(p + "type must be room, text, cine, tell, split, result, race, define, big or goal")
        if s.get("type") == "split":
            for half in ("top", "bottom"):
                h = s.get(half) or {}
                if not h.get("moments"): errs.append(p + half + " needs moments (cine scenes)")
                if len(h.get("label", "")) > 16: errs.append(p + half + " label max 16 chars")
                for m in h.get("moments", []):
                    if m.get("set") not in CINE.SETS: errs.append(p + half + " moment needs a set")
                    for a in m.get("actors", []):
                        if a.get("who", "grandpa") not in WHO: errs.append(p + "bad who " + str(a.get("who")))
                        if a.get("action", "stand") not in ACTIONS: errs.append(p + "bad action " + str(a.get("action")))
        if s.get("type") == "result" and not s.get("rows"):
            errs.append(p + "result needs rows")
        if s.get("type") == "cine" and s.get("set") not in CINE.SETS:
            errs.append(p + "cine scene needs set, one of " + ", ".join(CINE.SETS))
        if s.get("cam", "auto") not in ("auto", "still", "zoom_in", "zoom_out", "pan_left", "pan_right"):
            errs.append(p + "bad cam")
        for a in s.get("actors", []):
            if len(str(a.get("tag", ""))) > 14: errs.append(p + "tag too long")
        for a in s.get("actors", []):
            if a.get("who", "grandpa") not in WHO: errs.append(p + "bad who " + str(a.get("who")))
            if a.get("action", "stand") not in ACTIONS: errs.append(p + "bad action " + str(a.get("action")))
        if len(s.get("actors", [])) > LIMITS["max_actors"]: errs.append(p + "too many actors")
        for pr in s.get("props", []):
            if pr not in PROPS: errs.append(p + "bad prop " + pr)
        for b in s.get("bubbles", []):
            if s.get("type") not in DRAMA.TYPES and len(b.get("text", "")) > LIMITS["max_bubble_chars"]: errs.append(p + "bubble too long")
        if "mood" in s and s["mood"] not in FG.MOODS: errs.append(p + "bad mood " + str(s["mood"]))
        if len(s.get("label", "")) > LIMITS["max_label_chars"]: errs.append(p + "label too long")
        if len(s.get("narration", "")) > LIMITS["max_narration_chars"]: errs.append(p + "narration too long")
        lines = s.get("lines", [])
        if len(lines) > LIMITS["max_lines"]: errs.append(p + "too many lines")
        for ln in lines:
            if len(ln.get("text", "").replace("*", "")) > LIMITS["max_line_chars"]: errs.append(p + "line too long: " + ln.get("text", ""))
        dur = s.get("duration", 4)
        if not LIMITS["min_duration"] <= dur <= LIMITS["max_duration"]: errs.append(p + "duration out of range")
    if script.get("format") == "allegory":
        ALLEG.validate(script, errs)
    if script.get("format") == "metaphor":
        META.validate(script, errs)
    MONOLOOK.validate(script, errs)
    LEGEND.validate(script, errs)
    DRAMA.validate(script, errs)
    HOUSE.validate(script, errs)
    QUAD.validate(script, errs)
    ESCAPE.validate(script, errs)
    PULSE.validate(script, errs)
    if errs:
        raise ValueError("; ".join(errs))

# ---------------------------------------------------------------- background
def make_background(style, scene):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, 0, FLOOR)
    g.add_color_stop_rgb(0, *[c * 0.6 for c in style.wall_bot]); g.add_color_stop_rgb(0.55, *style.wall_top); g.add_color_stop_rgb(1, *style.wall_top)
    ctx.set_source(g); ctx.rectangle(0, 0, W, FLOOR); ctx.fill()
    g = cairo.LinearGradient(0, FLOOR, 0, H)
    g.add_color_stop_rgb(0, *[c * 0.8 for c in style.wall_top]); g.add_color_stop_rgb(0.4, *style.wall_bot); g.add_color_stop_rgb(1, 0, 0, 0)
    ctx.set_source(g); ctx.rectangle(0, FLOOR, W, H - FLOOR); ctx.fill()
    if scene.get("type", "room") == "room":
        # baseboard + floor line
        ctx.set_source_rgba(0.5, 0.45, 0.4, 0.25); ctx.set_line_width(2)
        ctx.move_to(0, FLOOR); ctx.line_to(W, FLOOR); ctx.stroke()
    else:
        lr, lg, lb = style.lamp
        ctx.set_source_rgba(lr, lg, lb, 0.35); ctx.set_line_width(2)
        ctx.move_to(90, FLOOR); ctx.line_to(W - 90, FLOOR); ctx.stroke()
    return surf

def shifted_bg(bg):
    """Room background with the floor line moved down to the narrator's floor."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_source_surface(bg, 0, NARR_SHIFT); ctx.paint()
    ctx.set_source_surface(bg, 0, 0); ctx.rectangle(0, 0, W, NARR_SHIFT + 10); ctx.fill()
    return surf

def vignette():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    g = cairo.RadialGradient(W / 2, H * 0.5, H * 0.25, W / 2, H * 0.5, H * 0.75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.75)
    ctx.set_source(g); ctx.paint()
    return surf

# ---------------------------------------------------------------- frame
def draw_scene_content(ctx, scene, t, dur, style, mirror=False):
    """Everything that stands on the floor (also drawn mirrored for the reflection)."""
    props = scene.get("props", [])
    actors = scene.get("actors", [])
    n = max(1, len(actors))
    states = [actor_state(a, i, n, t, dur, style) for i, a in enumerate(actors)]
    lamp_x = scene.get("lamp_x", None)
    if "lamp" in props:
        lamp_x = lamp_x or (900 if style.window_side > 0 else 170)
        lamp(ctx, lamp_x, style, t, h=scene.get("lamp_h", 560))
    if "door" in props or "door_open" in props:
        door(ctx, 70 if style.window_side > 0 else W - 250, style, "door_open" in props)
    if "empty_chair" in props:
        empty_chair(ctx, scene.get("chair_x", 820 if style.window_side < 0 else 260), style, t)
    for st in states:
        if getattr(style, "stage_look", False):
            if st["furniture"]: STAGE.furniture(ctx, st, style.stage_c, t)
            continue
        if st["furniture"] == "armchair":
            armchair(ctx, st["hip"][0], st["hip"][1], st["dir"])
        if st["furniture"] == "desk":
            office_chair(ctx, st["hip"][0], st["hip"][1], st["dir"])
    for st in states:
        draw_figure(ctx, st, "glow", style)
    pts = []
    for st in states:
        pts.append(draw_figure(ctx, st, "main", style))
    for st in states:
        if st["furniture"] == "desk" and not getattr(style, "stage_look", False):
            desk(ctx, st["hip"][0], st["hip"][1], st["dir"], t, style)
    if "ball" in props:
        bx = scene.get("ball_x", 440)
        ball(ctx, bx, FLOOR - 20, 20)
    return states, pts

NARR_SHIFT = 230          # narrator's floor sits this much lower than FLOOR
PANEL = (70, 280, 940, 600)   # memory panel x, y, w, h
PANEL_SRC_Y = 600        # top of the room area shown inside the panel

def draw_room(ctx, bg, scene, t, dur, style, gt, room_bg=True):
    """Room scene at full size in its own coordinates; returns figure points."""
    if room_bg:
        ctx.set_source_surface(bg); ctx.paint()
    props = scene.get("props", [])
    if scene.get("type", "room") == "room":
        if "window" in props:
            window(ctx, 640 if style.window_side > 0 else 230, 560, t)
        if "photo" in props:
            photo(ctx, 300 if style.window_side > 0 else 650, 640)
        if "clock_wall" in props:
            wall_clock(ctx, 540, 520, gt, scene.get("clock_speed", 60))
        if "rug" in props:
            rug(ctx, 560)
        if "lamp" in props:
            lx = scene.get("lamp_x") or (900 if style.window_side > 0 else 170)
            lamp_light(ctx, lx, style, t, h=scene.get("lamp_h", 560))
    ctx.save()
    ctx.rectangle(0, FLOOR, W, H - FLOOR); ctx.clip()
    ctx.push_group()
    ctx.translate(0, 2 * FLOOR); ctx.scale(1, -1)
    draw_scene_content(ctx, scene, t, dur, style)
    ctx.pop_group_to_source()
    m = cairo.LinearGradient(0, FLOOR, 0, FLOOR + 380)
    m.add_color_stop_rgba(0, 0, 0, 0, 0.22); m.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.mask(m)
    ctx.restore()
    states, pts = draw_scene_content(ctx, scene, t, dur, style)
    for bb in scene.get("bubbles", []):
        at, until = bb.get("at", 0.5), bb.get("until", dur)
        if at <= t <= until and bb.get("actor", 0) < len(pts):
            P = pts[bb.get("actor", 0)]
            pop = ease((t - at) / 0.25)
            al = min(pop, ease((until - t) / 0.2)) if until < dur else pop
            bubble(ctx, bb["text"], P["head"][0], P["head"][1] - P["B"]["R"], al, pop)
    return pts

def narrator_scene(script, style):
    n = script.get("narrator")
    if not n:
        return None
    who = n.get("who", "grandpa") if isinstance(n, dict) else "grandpa"
    return {"type": "room", "props": ["lamp", "rug"], "lamp_x": 920 if style.window_side > 0 else 160, "lamp_h": 420,
            "actors": [], "front": who}

CLOUD_C = (540, 575)
CLOUD_R = (440, 270)
INTRO = 1.4   # seconds of "grandpa pops in" before the first scene (narrator mode)

def cloud_path(ctx, grow=0.0, sc=1.0):
    """Thought cloud = central ellipse + bumps around the rim (union by nonzero winding)."""
    cx, cy = CLOUD_C
    rx, ry = CLOUD_R[0] * sc, CLOUD_R[1] * sc
    ctx.new_path()
    ctx.save(); ctx.translate(cx, cy); ctx.scale(rx * 0.92 + grow, ry * 0.88 + grow); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    n = 16
    for i in range(n):
        a = i / n * 2 * math.pi
        r = (70 + 22 * math.sin(i * 2.3)) * sc + grow
        ctx.new_sub_path()
        ctx.arc(cx + math.cos(a) * rx * 0.9, cy + math.sin(a) * ry * 0.88, r, 0, 2 * math.pi)

def thought_dots(ctx, k, style):
    # little bubbles rising from grandpa's head to the cloud (k: 0..1 how many are visible)
    dots = [(690, 905, 13), (745, 858, 20), (800, 805, 28)]
    for i, (x, y, r) in enumerate(dots):
        a = ease((k * 3) - i)
        if a <= 0:
            continue
        rr = r * (0.4 + 0.6 * a) * (1 + 0.15 * math.sin((1 - a) * 9))
        ctx.set_source_rgba(0.95, 0.92, 0.86, a); ctx.arc(x, y, rr + 5, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(0.12, 0.1, 0.09, a); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()

def elastic(x):
    if x <= 0:
        return 0.0
    return 1 - math.exp(-6.5 * x) * math.cos(11 * x)

def draw_narrator(ctx, base_bg, narr, scene, t, style, gt, look=0.0):
    stype = scene.get("type", "room")
    ctx.set_source_surface(base_bg); ctx.paint()
    ctx.save(); ctx.translate(0, NARR_SHIFT)
    draw_room(ctx, None, narr, gt, 999, style, gt, room_bg=False)
    mood = scene.get("mood", {"room": "nostalgic", "intro": "smile"}.get(stype, "warm"))
    gest = getattr(style, "gesture", 0.0)
    if stype == "intro":
        gest = ease((t - 0.45) / 0.3) * (1 - ease((t - 1.1) / 0.3))   # a little wave hello
    face = FG.face_state(gt, getattr(style, "amp", 0.0), gest, mood,
                         getattr(style, "prev_mood", None), t / 0.7, look_panel=look)
    pop = elastic((gt - 0.1) / 1.0) if gt < 1.6 else 1.0
    ctx.save()
    ctx.translate(W / 2, FLOOR); ctx.scale(max(0.001, pop), max(0.001, pop)); ctx.translate(-W / 2, -FLOOR)
    ctx.save(); ctx.rectangle(0, FLOOR, W, H); ctx.clip(); ctx.push_group()
    ctx.translate(0, 2 * FLOOR); ctx.scale(1, -1)
    FG.draw_front_grandpa(ctx, W / 2, FLOOR, gt, face)
    ctx.pop_group_to_source()
    m = cairo.LinearGradient(0, FLOOR, 0, FLOOR + 300)
    m.add_color_stop_rgba(0, 0, 0, 0, 0.2); m.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.mask(m); ctx.restore()
    FG.draw_front_grandpa(ctx, W / 2, FLOOR, gt, face, glow=style.lamp)
    ctx.restore()
    if 0.05 < gt < 0.9:   # sparkles when he pops in
        lr, lg, lb = style.lamp
        u = (gt - 0.05) / 0.85
        for i in range(10):
            a = i / 10 * 2 * math.pi
            rr = 140 + 260 * ease(u)
            x, y = W / 2 + math.cos(a) * rr, FLOOR - 230 + math.sin(a) * rr * 0.8
            ctx.set_source_rgba(min(1, lr + .2), min(1, lg + .2), min(1, lb + .3), (1 - u) * 0.9)
            ctx.arc(x, y, 7 * (1 - u) + 2, 0, 2 * math.pi); ctx.fill()
    ctx.restore()

DENIM = (0.17, 0.24, 0.38)
REF_LOOK = True   # TimeGlass look (user 2026-11-29): black side-view grandpa with cap, beard and cane

def fmt_num(n):
    return "{:,}".format(int(round(n)))

def cam_transform(ctx, scene, t, dur, idx):
    cam = scene.get("cam", "auto")
    if cam == "auto":
        cam = ["zoom_in", "pan_left", "zoom_out", "pan_right"][idx % 4]
    p = ease(t / max(dur, 0.1))
    z, dx = 1.0, 0.0
    if cam == "zoom_in": z = 1.0 + 0.16 * p
    elif cam == "zoom_out": z = 1.16 - 0.16 * p
    elif cam == "pan_left": z, dx = 1.12, 70 - 140 * p
    elif cam == "pan_right": z, dx = 1.12, -70 + 140 * p
    z += 0.07 * (1 - ease(t / 0.35))          # punch-in on every cut
    dy = 4 * math.sin(t * 2.3 + idx) + 2 * math.sin(t * 5.1)   # light handheld feel
    ctx.translate(W / 2 + dx + 3 * math.sin(t * 1.7 + idx), H * 0.55 + dy); ctx.scale(z, z); ctx.translate(-W / 2, -H * 0.55)

def is_football(scene):
    n = (scene.get("narration", "") or "").lower()
    return bool(scene.get("toss")) and (scene.get("set") in ("park_day", "park_sunset", "garden_day") or "football" in n or "soccer" in n)

def draw_cine_paper(ctx, scene, t, dur, style, gt, idx):
    """TimeGlass paper-diorama story scene: layered paper set, big smooth silhouettes with motion blur, rim light"""
    name = scene["set"]; seed = getattr(style, "seed", 0)
    fb = is_football(scene)
    cam, c = PAPER.background(ctx, name, scene, t, dur, idx, seed, football=fb)
    content = {"actors": scene.get("actors", []), "props": [p for p in scene.get("props", []) if p in ("ball", "empty_chair")]}
    for k in ("ball_x", "chair_x"):
        if k in scene: content[k] = scene[k]
    style.football = (scene.get("toss"), fb)
    subs = (-1 / 90, -1 / 180, 0.0, 1 / 180, 1 / 90)
    ctx.push_group()
    states = pts = None
    for dt in subs:
        ctx.push_group()
        PAPER.figure_transform(ctx, cam)
        style.ref_look = True; style.frame_t = t + dt
        try:
            st_, pt_ = draw_scene_content(ctx, content, max(0.0, t + dt), dur, style)
        finally:
            style.ref_look = False
        ctx.restore()
        if dt == 0.0:
            states, pts = st_, pt_
        ctx.pop_group_to_source(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.paint_with_alpha(1 / len(subs)); ctx.set_operator(cairo.OPERATOR_OVER)
    pat = ctx.pop_group()
    style.football = None
    sil, rim = c[8], c[9]
    ctx.save(); ctx.translate(0, -5); ctx.set_source_rgba(*rim, 0.95); ctx.mask(pat); ctx.restore()
    ctx.save(); ctx.translate(3, -2); ctx.set_source_rgba(*rim, 0.5); ctx.mask(pat); ctx.restore()
    ctx.set_source_rgb(*sil); ctx.mask(pat)
    # the ball (bright paper ball) and screen glows
    PAPER.figure_transform(ctx, cam)
    tossinfo = scene.get("toss")
    if tossinfo and len(pts) > max(tossinfo):
        bx, by, r = ball_pos(scene, states, pts, t, fb)
        ctx.set_source_rgba(0, 0, 0, 0.25); ctx.save(); ctx.translate(bx, FLOOR - 2); ctx.scale(r * 1.1, r * 0.3); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
        g = cairo.RadialGradient(bx - r * 0.35, by - r * 0.4, r * 0.1, bx, by, r)
        g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(1, *((0.8, 0.8, 0.82) if fb else (1.0, 0.45, 0.3)))
        ctx.set_source(g); ctx.arc(bx, by, r, 0, 2 * math.pi); ctx.fill()
        if fb:
            ang = t * 9
            ctx.set_source_rgb(0.08, 0.08, 0.1)
            for kk in range(3):
                a = ang + kk * 2.1
                ctx.arc(bx + math.cos(a) * r * 0.5, by + math.sin(a) * r * 0.5, r * 0.28, 0, 2 * math.pi); ctx.fill()
    for st, P in zip(states, pts):
        if st.get("phone"):
            x, y = P["rhand"]; rr = 190 * st["s"]
            g = cairo.RadialGradient(x, y - 10, 2, x, y - 10, rr)
            g.add_color_stop_rgba(0, 0.6, 0.85, 1, 0.8); g.add_color_stop_rgba(1, 0.6, 0.85, 1, 0)
            ctx.set_source(g); ctx.arc(x, y - 10, rr, 0, 2 * math.pi); ctx.fill()
            ctx.set_source_rgb(0.8, 0.93, 1); ctx.rectangle(x - 9, y - 25, 18, 30); ctx.fill()
        if st.get("furniture") == "desk":
            hx, hy = st["hip"]; ex = hx + st["dir"] * 236; ey = hy - 62 - 100
            g = cairo.RadialGradient(ex, ey + 40, 4, ex, ey + 40, 320)
            g.add_color_stop_rgba(0, 0.5, 0.75, 1, 0.6 + 0.06 * math.sin(t * 9)); g.add_color_stop_rgba(1, 0.5, 0.75, 1, 0)
            ctx.set_source(g); ctx.arc(ex, ey + 40, 320, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    PAPER.foreground(ctx, name, t, cam, random.Random(seed), c)
    # overlays at screen positions
    spts = []
    for P in pts:
        (hx, hy), k = PAPER.to_screen(cam, *P["head"])
        spts.append({"head": (hx, hy), "B": {"R": P["B"]["R"] * k}, "rhand": PAPER.to_screen(cam, *P["rhand"])[0]})
    style.last_heads = spts
    cine_overlays(ctx, scene, t, dur, spts)
    style.last_paper = True

def draw_cine_stage(ctx, scene, t, dur, style, gt, idx):
    """TimeGlass stage look: dark minimal set, glossy mirror floor, glowing pose-animated figures"""
    seed = getattr(style, "seed", 0)
    fb = is_football(scene)
    PAPER.Z = scene.get("figz", 1.16)   # stage look: a bit smaller, so the whole action reads like the references
    acts = scene.get("actors", [])
    xs = [a.get("x", default_x(i, len(acts))) for i, a in enumerate(acts)] or [W / 2]
    fx = (sum(xs) / len(xs) - W / 2) * PAPER.Z + W / 2
    sits = any(a.get("action", "") in ("sit_armchair", "sit_phone", "look_up", "sit_desk", "narrate") for a in acts)
    cam, shot_i = STAGE.camera(scene, t, dur, idx, fx, PAPER.GY - (300 if sits else 400))
    c = dict(STAGE.pal(scene))
    c["ls"] = -1 if (idx + shot_i) % 3 else 1
    style.stage_c = c
    cam.layer(ctx, 0.5)
    STAGE.background(ctx, scene, t, dur, idx, seed, football=fb)
    ctx.restore()
    content = {"actors": scene.get("actors", []), "props": [p for p in scene.get("props", []) if p in ("ball", "empty_chair")]}
    for k in ("ball_x", "chair_x"):
        if k in scene: content[k] = scene[k]
    style.football = (scene.get("toss"), fb)
    subs = (-1 / 120, 0.0, 1 / 120)
    ctx.push_group()
    states = pts = None
    for dt in subs:
        ctx.push_group()
        PAPER.figure_transform(ctx, cam)
        style.stage_look = True; style.frame_t = t + dt
        try:
            st_, pt_ = draw_scene_content(ctx, content, max(0.0, t + dt), dur, style)
        finally:
            style.stage_look = False
        ctx.restore()
        if dt == 0.0:
            states, pts = st_, pt_
        ctx.pop_group_to_source(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.paint_with_alpha(1 / len(subs)); ctx.set_operator(cairo.OPERATOR_OVER)
    pat = ctx.pop_group()
    # mirror on the glossy floor (screen space, about the stage floor line)
    gy = PAPER.GY + cam.dy * 0.82
    ctx.save()
    ctx.rectangle(0, gy, W, H - gy); ctx.clip()
    ctx.translate(0, 2 * gy); ctx.scale(1, -1)
    g = cairo.LinearGradient(0, gy, 0, gy - 460)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.30); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(pat); ctx.mask(g)
    ctx.restore()
    ctx.set_source(pat); ctx.paint()
    tossinfo = scene.get("toss")
    if tossinfo and pts and len(pts) > max(tossinfo):
        bx, by, r = ball_pos(scene, states, pts, t, fb)
        PAPER.figure_transform(ctx, cam)
        ctx.save(); ctx.translate(bx, FLOOR - 2); ctx.scale(r * 1.2, r * 0.3)
        ctx.set_source_rgba(0, 0, 0, 0.35); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        STAGE.glow(ctx, bx, by, r * 3, c["glow"], 0.4)
        g = cairo.RadialGradient(bx - r * 0.35, by - r * 0.4, r * 0.1, bx, by, r)
        g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(1, 0.78, 0.76, 0.8)
        ctx.set_source(g); ctx.arc(bx, by, r, 0, 2 * math.pi); ctx.fill()
        if fb:
            ang = t * 9; ctx.set_source_rgb(0.1, 0.08, 0.12)
            for kk in range(3):
                a_ = ang + kk * 2.1
                ctx.arc(bx + math.cos(a_) * r * 0.5, by + math.sin(a_) * r * 0.5, r * 0.26, 0, 2 * math.pi); ctx.fill()
        ctx.restore()
    style.football = None
    STAGE.motes(ctx, c, t, seed + idx)
    STAGE.vignette(ctx, 0.7)
    spts = []
    for P in pts:
        (hx, hy), k = PAPER.to_screen(cam, *P["head"])
        spts.append({"head": (hx, hy), "B": {"R": P["B"]["R"] * k}, "rhand": PAPER.to_screen(cam, *P["rhand"])[0]})
    cine_overlays(ctx, scene, t, dur, spts)
    style.last_paper = True

def ball_pos(scene, states, pts, t, fb):
    i0, i1 = scene["toss"]
    per = 1.05 if fb else 1.3
    u = (t % per) / per; fwd = int(t // per) % 2 == 0
    a_, b_ = (i0, i1) if fwd else (i1, i0)
    if fb:
        fa = pts[a_]["rfoot"] if states[a_]["dir"] * (pts[b_]["hip"][0] - pts[a_]["hip"][0]) > 0 else pts[a_]["lfoot"]
        fa = (pts[a_]["hip"][0] + states[a_]["dir"] * 40, FLOOR)
        fb_ = (pts[b_]["hip"][0] + states[b_]["dir"] * 40, FLOOR)
        uu = ease(max(0.0, min(1.0, (u - 0.12) / 0.8)))
        loft = 160 if int(t // per) % 3 == 1 else 0
        r = 20
        x = lerp(fa[0], fb_[0], uu); y = FLOOR - r - loft * 4 * uu * (1 - uu) - abs(math.sin(uu * math.pi * 3)) * 18 * (1 - uu) * (loft == 0)
        return x, y, r
    A, B = pts[a_]["rhand"], pts[b_]["rhand"]
    uu = ease(max(0.0, min(1.0, (u - 0.15) / 0.75)))
    return lerp(A[0], B[0], uu), lerp(A[1], B[1], uu) - 280 * 4 * uu * (1 - uu), 22

def draw_cine(ctx, scene, t, dur, style, gt, idx=0):
    f3 = getattr(style, "frames3d", {}).get(idx)
    if f3:
        return draw_cine3d(ctx, scene, t, dur, style, gt, idx, f3)
    if STAGE_LOOK and STAGE.supported(scene.get("set", "")):
        return draw_cine_stage(ctx, scene, t, dur, style, gt, idx)
    if PAPER_LOOK and PAPER.supported(scene.get("set", "")):
        return draw_cine_paper(ctx, scene, t, dur, style, gt, idx)
    style.last_paper = False
    name = scene["set"]
    seed = getattr(style, "seed", 0)
    rim = CINE.LIGHT.get(name, (1, 0.8, 0.6))
    ctx.save()
    cam_transform(ctx, scene, t, dur, idx)
    CINE.draw_back(ctx, name, t, seed)
    content = {"actors": scene.get("actors", []), "props": [p for p in scene.get("props", []) if p in ("ball", "empty_chair")]}
    for k in ("ball_x", "chair_x"):
        if k in scene: content[k] = scene[k]
    def group():
        ctx.push_group()
        style.ref_look = True; style.frame_t = t
        try:
            st, pts = draw_scene_content(ctx, content, t, dur, style)
        finally:
            style.ref_look = False
        return ctx.pop_group(), st, pts
    pat, states, pts = group()
    # reflection on the floor
    ctx.save(); ctx.rectangle(-200, FLOOR, W + 400, H); ctx.clip()
    ctx.translate(0, 2 * FLOOR); ctx.scale(1, -1)
    ctx.set_source_rgba(*((0.1, 0.12, 0.18) if name in CINE.DAY_SETS else rim), 0.18 if name in CINE.DAY_SETS else 0.10); ctx.mask(pat)
    ctx.restore()
    # rim light (offset copy) + silhouette
    side = -1 if name in ("living_evening", "hospital_night", "office_night") else 1
    ctx.save(); ctx.translate(side * -3.5, -2); ctx.set_source_rgba(*rim, 0.9); ctx.mask(pat); ctx.restore()
    ctx.set_source_rgb(*((0.13, 0.15, 0.22) if name in CINE.DAY_SETS else CINE.SIL)); ctx.mask(pat)
    # glows that belong on top of silhouettes (phones, laptops) + grandpa details
    for st, P in zip(states, pts):
        if st.get("phone"):
            x, y = P["rhand"]; rr = 170 * st["s"]
            g = cairo.RadialGradient(x, y - 10, 2, x, y - 10, rr)
            g.add_color_stop_rgba(0, 0.6, 0.8, 1, 0.75); g.add_color_stop_rgba(1, 0.6, 0.8, 1, 0)
            ctx.set_source(g); ctx.arc(x, y - 10, rr, 0, 2 * math.pi); ctx.fill()
            ctx.set_source_rgb(0.75, 0.88, 1); ctx.rectangle(x - 9, y - 25, 18, 30); ctx.fill()
        if st.get("furniture") == "desk":
            hx, hy = st["hip"]; ex = hx + st["dir"] * 236; ey = hy - 62 - 100
            g = cairo.RadialGradient(ex, ey + 40, 4, ex, ey + 40, 300)
            g.add_color_stop_rgba(0, 0.5, 0.7, 1, 0.55 + 0.06 * math.sin(t * 9)); g.add_color_stop_rgba(1, 0.5, 0.7, 1, 0)
            ctx.set_source(g); ctx.arc(ex, ey + 40, 300, 0, 2 * math.pi); ctx.fill()
        if st["who"] == "grandpa" and not REF_LOOK:
            B = P["B"]; w = B["w"]
            # bib overalls: denim legs + bib + straps
            limb(ctx, [P["hip"], P["lknee"], P["lfoot"]], w * 0.92, DENIM + (1,))
            limb(ctx, [P["hip"], P["rknee"], P["rfoot"]], w * 0.92, DENIM + (1,))
            nx, ny = P["neck"]; hx, hy = P["hip"]
            bx, by = lerp(hx, nx, 0.62), lerp(hy, ny, 0.62)
            limb(ctx, [(hx, hy), (bx, by)], w * 1.38, DENIM + (1,))
            ctx.set_source_rgba(*DENIM, 1); ctx.set_line_width(6)
            ctx.move_to(bx, by); ctx.line_to(*P["sh"]); ctx.stroke()
            ctx.set_source_rgb(0.85, 0.7, 0.35); ctx.arc(bx, by + 4, 4.5, 0, 2 * math.pi); ctx.fill()
            # white beard
            hx2, hy2 = P["head"]; R = B["R"]; d = st["dir"]
            for px, py, pr in ((0.55, 0.45, 0.42), (0.25, 0.7, 0.45), (-0.1, 0.62, 0.4), (0.45, 0.85, 0.4), (0.12, 1.02, 0.42), (0.35, 1.25, 0.32)):
                cx_, cy_ = hx2 + d * R * px, hy2 + R * py
                g = cairo.RadialGradient(cx_ - d * 3, cy_ - 4, 1, cx_, cy_, R * pr)
                g.add_color_stop_rgb(0, 0.97, 0.96, 0.93); g.add_color_stop_rgb(1, 0.72, 0.7, 0.68)
                ctx.set_source(g); ctx.arc(cx_, cy_, R * pr, 0, 2 * math.pi); ctx.fill()
    if "toss" in scene and len(pts) > max(scene["toss"]):
        i0, i1 = scene["toss"]
        per = 1.3
        u = (t % per) / per; fwd = int(t // per) % 2 == 0
        a_, b_ = (pts[i0]["rhand"], pts[i1]["rhand"]) if fwd else (pts[i1]["rhand"], pts[i0]["rhand"])
        bx = lerp(a_[0], b_[0], u); by = lerp(a_[1], b_[1], u) - 260 * 4 * u * (1 - u)
        for k in range(4):          # motion trail
            uu = max(0.0, u - k * 0.04)
            tx = lerp(a_[0], b_[0], uu); ty = lerp(a_[1], b_[1], uu) - 260 * 4 * uu * (1 - uu)
            ctx.set_source_rgba(*rim, 0.25 * (1 - k / 4)); ctx.arc(tx, ty, 18 - k * 2, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(*rim, 0.95); ctx.arc(bx - 2, by - 2, 19, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(*((0.13, 0.15, 0.22) if name in CINE.DAY_SETS else CINE.SIL)); ctx.arc(bx, by, 18, 0, 2 * math.pi); ctx.fill()
    cine_overlays(ctx, scene, t, dur, pts)
    CINE.draw_front(ctx, name, t, seed)
    ctx.restore()

def cine_overlays(ctx, scene, t, dur, pts):
    """hourglasses, tags and speech bubbles above the actors (pts: per actor {"head": (x, y), "B": {"R": r}})"""
    # hourglasses / number tags floating above heads
    for a, P in zip(scene.get("actors", []), pts):
        if "glass" in a:
            gv = a["glass"]
            lvl = lerp(gv[0], gv[1], ease((t - 0.3) / max(0.5, dur * 0.7))) if isinstance(gv, list) else float(gv)
            col = {"red": (1, 0.4, 0.32), "green": (0.5, 1, 0.62), "gold": (1, 0.8, 0.4)}.get(a.get("glass_color", "gold"))
            hx, hy = P["head"]; R = P["B"]["R"]
            gy = hy - R - 75 + 4 * math.sin(t * 2)
            hourglass(ctx, hx, gy, max(0.0, min(1.0, lvl)), col, t, ease((t - 0.15) / 0.4),
                      pulse=a.get("glass_color") == "red")
            if "glass_count" in a:
                glass_number(ctx, a, hx, gy, t, dur, col)
        txt = None
        if "count" in a:
            c0, c1 = a["count"]
            txt = fmt_num(lerp(c0, c1, ease((t - 0.3) / max(0.5, dur * 0.6)))) + a.get("tag_suffix", " H")
        elif "tag" in a:
            txt = str(a["tag"])
        if txt:
            hx, hy = P["head"]; R = P["B"]["R"]
            col = {"red": (1, 0.35, 0.3), "green": (0.45, 1, 0.6), "gold": (1, 0.8, 0.35)}.get(a.get("tag_color", "gold"))
            pulse = 1 + (0.06 * math.sin(t * 6) if a.get("tag_color") == "red" else 0)
            al = ease((t - 0.2) / 0.4)
            lift = 120 if "glass" in a else 0     # tag sits above the hourglass, not on it
            ctx.save(); ctx.translate(hx, hy - R - 70 - lift + 4 * math.sin(t * 2)); ctx.scale(pulse, pulse)
            ctx.select_font_face(CAPTION, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(50)
            tw = ctx.text_extents(txt).x_advance
            CINE._rad(ctx, 0, -14, tw * 0.8, col, 0.3 * al)
            ctx.set_source_rgba(0.04, 0.06, 0.05, 0.86 * al); rounded(ctx, -tw / 2 - 26, -58, tw + 52, 76, 38); ctx.fill_preserve()
            ctx.set_source_rgba(*col, al); ctx.set_line_width(4); ctx.stroke()
            ctx.move_to(-tw / 2, -2); ctx.set_source_rgba(*col, al); ctx.show_text(txt)
            ctx.restore()
    for bb in scene.get("bubbles", []):
        at, until = bb.get("at", 0.5), bb.get("until", dur)
        if at <= t <= until and bb.get("actor", 0) < len(pts):
            P = pts[bb.get("actor", 0)]
            pop = ease((t - at) / 0.25)
            al = min(pop, ease((until - t) / 0.2)) if until < dur else pop
            bubble(ctx, bb["text"], P["head"][0], P["head"][1] - P["B"]["R"] - (60 if any("tag" in x or "count" in x or "glass" in x for x in scene.get("actors", [])) else 0), al, pop)

def glass_number(ctx, a, x, y, t, dur, col):
    """number next to the hourglass, counting from glass_count[0] to [1] (e.g. hours won a year: "+365 H"),
    with an optional small note under it ("A YEAR")"""
    c0, c1 = a["glass_count"]
    k = ease((t - 0.4) / max(0.6, dur * 0.6))
    n = lerp(c0, c1, k)
    sign = "+" if a.get("glass_sign", "+" if c1 > c0 else "") == "+" else ""
    txt = sign + fmt_num(n) + a.get("glass_suffix", " H")
    al = ease((t - 0.25) / 0.4)
    side = -1 if x > W - 300 else 1
    ctx.save()
    ctx.select_font_face(MONO, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(46)
    e = ctx.text_extents(txt)
    tx = x + 44 if side > 0 else x - 44 - e.x_advance
    CINE._rad(ctx, tx + e.x_advance / 2, y - 6, 120, col, 0.18 * al)
    ctx.set_source_rgba(0, 0, 0, 0.55 * al); ctx.move_to(tx + 2, y + 10); ctx.show_text(txt)
    ctx.set_source_rgba(*col, al); ctx.move_to(tx, y + 8); ctx.show_text(txt)
    note = a.get("glass_note")
    if note:
        ctx.set_font_size(22); en = ctx.text_extents(note)
        nx = tx if side > 0 else tx + e.x_advance - en.x_advance
        ctx.set_source_rgba(0.95, 0.92, 0.86, 0.85 * al); ctx.move_to(nx, y + 40); ctx.show_text(note)
    ctx.restore()

def hourglass(ctx, x, y, level, col, t, alpha, pulse=False):
    """level 1 = top bulb full (lots of time left), 0 = empty"""
    sc = 1 + (0.05 * math.sin(t * 6) if pulse else 0)
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    CINE._rad(ctx, 0, 0, 90, col, 0.22 * alpha)
    w, h = 26, 40
    def bulb(top):
        s_ = -1 if top else 1
        ctx.move_to(-w, s_ * h); ctx.curve_to(-w, s_ * h * 0.35, -4, s_ * 6, 0, 0)
        ctx.curve_to(4, s_ * 6, w, s_ * h * 0.35, w, s_ * h); ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, 0.12 * alpha); bulb(True); bulb(False); ctx.fill()
    # sand: top bulb holds `level`, bottom holds the rest
    ctx.save(); bulb(True); ctx.clip()
    ctx.set_source_rgba(*col, alpha); ctx.rectangle(-w, -h * level, 2 * w, h * level); ctx.fill(); ctx.restore()
    ctx.save(); bulb(False); ctx.clip()
    lo = 1 - level
    ctx.set_source_rgba(*col, alpha)
    ctx.move_to(-w, h); ctx.line_to(w, h); ctx.line_to(w, h - h * lo * 0.8); ctx.line_to(0, h - h * lo * 1.1); ctx.line_to(-w, h - h * lo * 0.8); ctx.close_path(); ctx.fill()
    ctx.restore()
    if 0.01 < level < 0.99:   # falling stream
        ctx.set_source_rgba(*col, alpha * (0.6 + 0.4 * math.sin(t * 20))); ctx.rectangle(-1.5, 0, 3, h * 0.9); ctx.fill()
    ctx.set_source_rgba(0.92, 0.88, 0.8, alpha); ctx.set_line_width(3)
    bulb(True); bulb(False); ctx.stroke()
    ctx.set_line_width(6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(-w - 6, -h - 3); ctx.line_to(w + 6, -h - 3); ctx.move_to(-w - 6, h + 3); ctx.line_to(w + 6, h + 3); ctx.stroke()
    ctx.restore()

# ---------------------------------------------------------------- comparison format (no narrator, 10-15 s)
def _pill(ctx, x, y, text, col, size=40, alpha=1.0, align="left"):
    ctx.select_font_face(CAPTION, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    tw = ctx.text_extents(text).x_advance; ph = size * 1.55
    bx = x if align == "left" else (x - tw - size if align == "right" else x - (tw + size) / 2)
    ctx.set_source_rgba(*col, 0.95 * alpha); rounded(ctx, bx, y - ph / 2, tw + size, ph, ph / 2); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, alpha); ctx.move_to(bx + size / 2, y + size * 0.36); ctx.show_text(text)
    return tw + size

def _big_text(ctx, text, cx, y, size, col, alpha=1.0, maxw=1000):
    ctx.select_font_face(CAPTION, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    tw = ctx.text_extents(text).x_advance
    if tw > maxw: size *= maxw / tw; ctx.set_font_size(size); tw = maxw
    ctx.move_to(cx - tw / 2, y + size * 0.06); ctx.text_path(text); ctx.set_source_rgba(0, 0, 0, 0.35 * alpha); ctx.fill()
    ctx.move_to(cx - tw / 2, y); ctx.text_path(text)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(size * 0.14)
    ctx.set_source_rgba(0.04, 0.02, 0.05, 0.92 * alpha); ctx.stroke_preserve()
    ctx.set_source_rgba(*col, alpha); ctx.fill()

SPLIT_COL = {"red": (0.92, 0.25, 0.28), "green": (0.2, 0.72, 0.45), "gold": (0.95, 0.62, 0.15), "blue": (0.2, 0.55, 0.95)}

def draw_split(ctx, scene, t, dur, style, gt):
    """two lives side by side (top / bottom): the same day with the phone and without it. Each half plays its
    moments (short cine scenes) and counts the hours spent together."""
    HH = H / 2
    for hi, half in enumerate(("top", "bottom")):
        h = scene[half]; ms = h["moments"]
        md = dur / len(ms); mi = min(len(ms) - 1, int(t / md)); mt = t - mi * md
        m = dict(ms[mi]); m.setdefault("type", "cine"); m.setdefault("cam", ["zoom_in", "pan_left", "pan_right"][mi % 3])
        ctx.save()
        ctx.rectangle(0, hi * HH, W, HH); ctx.clip()
        ctx.translate(W / 2, hi * HH + HH * 0.86); ctx.scale(0.82, 0.82); ctx.translate(-W / 2, -(PAPER.GY + 60))
        draw_cine(ctx, m, mt, md, style, gt, 40 + hi * 10 + mi)
        if GRADE: atmosphere(ctx, m, gt)
        ctx.restore()
        col = SPLIT_COL.get(h.get("color", "red" if hi == 0 else "green"))
        top = hi * HH
        # label pill + clock of the day
        a = ease(t / 0.3)
        _pill(ctx, 40, top + 70, h.get("label", ""), col, 42, a)
        if h.get("clock"):
            _pill(ctx, W - 40, top + 70, ms[mi].get("clock", ""), (0.08, 0.08, 0.1), 36, a, align="right")
        # hours together counter
        if "count" in h:
            c0, c1 = h["count"]
            v = lerp(c0, c1, ease(t / max(0.5, dur * 0.95)))
            txt = (fmt_num(v) if c1 >= 10 else "%.1f" % v) + h.get("unit", " H")
            _big_text(ctx, txt, W - 190, top + HH - 70, 92, (1, 1, 1) if hi == 0 else (1.0, 0.85, 0.35), a, maxw=330)
            spaced_text(ctx, h.get("count_label", "TOGETHER"), W - 190, top + HH - 175, 26, (1, 1, 1), alpha=0.9 * a, spacing=0.12)
    # divider with an hourglass
    ctx.set_source_rgba(1, 1, 1, 0.95); ctx.rectangle(0, HH - 5, W, 10); ctx.fill()
    ctx.set_source_rgba(0.07, 0.06, 0.08, 1); ctx.arc(W / 2, HH, 52, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 1); ctx.set_line_width(6); ctx.arc(W / 2, HH, 52, 0, 2 * math.pi); ctx.stroke()
    hourglass(ctx, W / 2, HH, (t * 0.35) % 1.0, (1, 0.8, 0.4), t, 1.0)
    if scene.get("vs", True):
        pass

def scribble_circle(ctx, cx, cy, rx, ry, prog, col=(1.0, 0.3, 0.25), alpha=1.0, width=13, seed=3):
    """hand-drawn marker circle that draws itself around the key number (the viral 'red circle' emphasis)"""
    if prog <= 0 or alpha <= 0:
        return
    rx = min(rx, W / 2 - 30)
    rr = random.Random(seed)
    j = [rr.uniform(-1, 1) for _ in range(6)]
    turns = 1.12; n = 90; end = max(2, int(n * min(1.0, prog)))
    a0 = -2.2 + j[0] * 0.2
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for pas, (lw, ca) in enumerate(((width * 1.9, 0.35), (width, 1.0))):
        ctx.new_path()
        for i in range(end):
            u = i / (n - 1); ang = a0 + u * turns * 2 * math.pi
            wob = 1 + 0.035 * math.sin(ang * 2 + j[1] * 3) + 0.05 * u * j[2]
            x = cx + rx * wob * math.cos(ang); y = cy + ry * wob * math.sin(ang) + 6 * u * j[3]
            (ctx.move_to if i == 0 else ctx.line_to)(x, y)
        ctx.set_line_width(lw)
        ctx.set_source_rgba(*(col if pas else (0.05, 0.02, 0.03)), alpha * ca); ctx.stroke()
    ctx.restore()

def _host_default():
    """owner 2026-11-30: grandpa is the face of every video; his name lives in config.json ("host_name")"""
    try:
        cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.json")))
        if cfg.get("host_name"):
            return cfg["host_name"]
    except Exception:
        pass
    return os.environ.get("TG_HOST", "GRANDPA")

HOST_NAME = _host_default()
SEGMENT = {"story": " KNOWS", "summary": "'S MATH", "compare": ": TWO PATHS", "allegory": ": TWO PATHS",
           "metaphor": ": TWO PATHS", "money": "'S WALLET"}
HOST_LINE = {"summary": ["SMALL HOURS ADD UP,", "*KIDDO.*"], "money": ["START SMALL.", "*START TODAY, KIDDO.*"],
             "time": ["PLAN THE TIME", "*THAT MATTERS, KIDDO.*"]}

def host_label(style):
    seg = SEGMENT.get(getattr(style, "fmt", "story"), " KNOWS")
    if getattr(style, "money", False) and style.fmt != "story":
        seg = SEGMENT["money"]
    return style.host + seg

def host_pill(ctx, style, a, y=210):
    """'GRANDPA KNOWS' (channel name) badge with a small hourglass"""
    if a <= 0:
        return
    txt = host_label(style)
    ctx.select_font_face(MONO, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(34)
    tw = ctx.text_extents(txt).x_advance; w = tw + 110; x0 = W / 2 - w / 2
    ctx.save(); ctx.translate(0, (1 - a) * -20)
    rr = 32
    ctx.new_path(); ctx.arc(x0 + rr, y, rr, math.pi / 2, 3 * math.pi / 2); ctx.arc(x0 + w - rr, y, rr, -math.pi / 2, math.pi / 2); ctx.close_path()
    ctx.set_source_rgba(0.07, 0.04, 0.09, 0.82 * a); ctx.fill_preserve()
    ctx.set_source_rgba(1.0, 0.78, 0.4, 0.9 * a); ctx.set_line_width(3); ctx.stroke()
    hx = x0 + 42
    ctx.set_source_rgba(1.0, 0.78, 0.4, a)
    ctx.move_to(hx - 12, y - 18); ctx.line_to(hx + 12, y - 18); ctx.line_to(hx - 12, y + 18); ctx.line_to(hx + 12, y + 18); ctx.close_path(); ctx.fill()
    ctx.move_to(x0 + 72, y + 12); ctx.set_source_rgba(1, 0.95, 0.88, a); ctx.show_text(txt)
    ctx.restore()

def draw_host(ctx, scene, t, dur, style, gt):
    """Grandpa (the face of the channel) in his rocking chair closes every short / comparison video with one warm line"""
    if getattr(style, "room_bg", None) is None:
        style.room_bg = ROOM.background()
    talk = 0.55 + 0.45 * math.sin(gt * 13) * math.sin(gt * 3.7) if 0.3 < t < dur - 0.6 else 0.0
    if TELL_STAGE:
        _, chead = tell_stage(ctx, t, dur, style, gt, max(0.0, talk), 1.0, 0.0, "zoom_out", idx=getattr(style, "scene_idx", 0))
        understand_glow(ctx, chead, gt, ease((t - 0.6) / 0.8))
    else:
        z = 1.04 - 0.04 * ease(t / max(dur, 0.1))
        ctx.save(); ctx.translate(W / 2, 1150); ctx.scale(z, z); ctx.translate(-W / 2, -1150)
        ROOM.draw(ctx, style.room_bg, gt, max(0.0, talk), ease((t - 0.6) / 0.8))
        ctx.restore()
    g = cairo.LinearGradient(0, 0, 0, 900)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.75); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g); ctx.paint()
    host_pill(ctx, style, ease(t / 0.35))
    y = 420
    for i, ln in enumerate(scene.get("line", [])[:2]):
        a = ease((t - 0.25 - i * 0.35) / 0.35)
        if a > 0:
            rich_line(ctx, ln, W / 2, y + (1 - a) * 16, 78 if i else 66, (0.97, 0.94, 0.88), style.accent, a, spacing=0.06)
        y += 120
    sl = scene.get("slogan", ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"])
    if getattr(style, "prev_type", "") in tuple(ALLEG.TYPES) + tuple(META.TYPES):
        sl = []                     # their closing card already said it
    yy = 1600
    for i, ln in enumerate(sl):
        a = ease((t - 1.0 - i * 0.3) / 0.4)
        if a > 0:
            rich_line(ctx, ln, W / 2, yy, 46 if i == 0 else 58, (1, 1, 1), style.accent, a)
        yy += 90

def draw_result(ctx, scene, t, dur, style, gt):
    """the payoff card: the two yearly numbers next to each other, then the slogan"""
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.12, 0.06, 0.18); g.add_color_stop_rgb(0.6, 0.45, 0.16, 0.22); g.add_color_stop_rgb(1, 0.95, 0.5, 0.25)
    ctx.set_source(g); ctx.paint()
    if scene.get("bg_set") and scene["bg_set"] in CINE.SETS:      # a living scene behind the number, dimmed
        bg = dict(type="cine", set=scene["bg_set"], era=scene.get("bg_era", "then"), cam="still",
                  actors=scene.get("bg_actors", []), toss=scene.get("bg_toss")) if scene.get("bg_toss") else \
             dict(type="cine", set=scene["bg_set"], era=scene.get("bg_era", "then"), cam="still", actors=scene.get("bg_actors", []))
        draw_cine(ctx, bg, t, dur, style, gt, 0)
        d = cairo.LinearGradient(0, 0, 0, H)
        d.add_color_stop_rgba(0, 0.06, 0.03, 0.08, 0.78); d.add_color_stop_rgba(0.5, 0.08, 0.03, 0.08, 0.55); d.add_color_stop_rgba(1, 0.05, 0.02, 0.05, 0.85)
        ctx.set_source(d); ctx.paint()
    PAPER.glow(ctx, W / 2, 1500, 900, (1, 0.75, 0.4), 0.45)
    a0 = ease(t / 0.3)
    one = len(scene["rows"]) == 1
    if scene.get("title"):
        _big_text(ctx, scene["title"], W / 2, 330, 74, (1, 1, 1), a0)
    y = 620
    for i, row in enumerate(scene["rows"][:3]):
        label, value, colname = (list(row) + ["gold"])[:3]
        a = ease((t - 0.25 - i * 0.45) / 0.3)
        if a <= 0:
            y += 330; continue
        col = SPLIT_COL.get(colname, (1, 0.8, 0.3))
        if one: y = 640
        _pill(ctx, W / 2, y - 60, label, col, 52 if one else 44, a, align="center")
        pop = 1 + 0.15 * math.sin(min(1.0, (t - 0.25 - i * 0.45) / 0.3) * math.pi)
        vy = y + (230 if one else 90)
        ctx.save(); ctx.translate(W / 2, vy); ctx.scale(pop, pop); ctx.translate(-W / 2, -vy)
        fs = 170
        if one: fs = 340 if len(str(value)) <= 4 else 260 if len(str(value)) <= 7 else 200
        _big_text(ctx, value, W / 2, vy + (fs * 0.35 if one else 50), fs, (1, 1, 1) if colname == "red" else (1.0, 0.85, 0.35), a)
        ctx.restore()
        if (one or i == len(scene["rows"][:3]) - 1) and scene.get("circle", True):
            ctx.select_font_face(CAPTION, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(fs)
            tw = min(1000, ctx.text_extents(str(value)).x_advance * pop)
            cyv = vy + (fs * 0.35 if one else 50) - fs * 0.36
            scribble_circle(ctx, W / 2, cyv, tw / 2 + 60, fs * 0.62 + 10, ease((t - 0.85 - i * 0.45) / 0.55), alpha=a, seed=i + 7)
        y += 330
    if one: y = 1220
    if scene.get("note"):
        _pill(ctx, W / 2, y - 40, scene["note"], (0.10, 0.06, 0.12), 42, ease((t - 1.3) / 0.4) * 0.92, align="center")
    sl = scene.get("slogan", ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"])
    if getattr(style, "next_type", "") == "host":
        sl = []                     # grandpa says it right after
    yy = 1560
    for i, ln in enumerate(sl):
        a = ease((t - 1.8 - i * 0.4) / 0.4)
        if a > 0:
            rich_line(ctx, ln, W / 2, yy, 52 if i == 0 else 64, (1, 1, 1), style.accent, a)
        yy += 120

def draw_end(ctx, scene, t, dur, style, gt):
    if getattr(style, "room_bg", None) is None:
        style.room_bg = ROOM.background()
    if TELL_STAGE:
        _, chead = tell_stage(ctx, t, dur, style, gt, 0.0, 1.0, 0.0, "zoom_out", idx=getattr(style, "scene_idx", 0))
        understand_glow(ctx, chead, gt, 1.0)
    else:
        z = 1.05 - 0.05 * ease(t / max(dur, 0.1))
        ctx.save(); ctx.translate(W / 2, 1150); ctx.scale(z, z); ctx.translate(-W / 2, -1150)
        ROOM.draw(ctx, style.room_bg, gt, 0.0, 1.0)
        ctx.restore()
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.2); g.add_color_stop_rgba(0.55, 0, 0, 0, 0.35); g.add_color_stop_rgba(0.72, 0, 0, 0, 0.8); g.add_color_stop_rgba(1, 0, 0, 0, 0.9)
    ctx.set_source(g); ctx.paint()
    lines = scene.get("slogan", ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"])
    y = 1380
    for i, ln in enumerate(lines):
        a = ease((t - 0.2 - i * 0.7) / 0.5)
        if a > 0:
            rich_line(ctx, ln, W / 2, y + (1 - a) * 16, 60 if i == 0 else 76, (0.97, 0.94, 0.88), style.accent, a, spacing=0.1)
        y += 110

def draw_calc(ctx, c, t, dur, style):
    """the one big, easy calculation at the end, e.g. 3 HOURS A DAY / ON THE PHONE / = 45 DAYS / EVERY YEAR"""
    t0 = 1.0
    g = cairo.LinearGradient(0, 160, 0, 900)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.0); g.add_color_stop_rgba(0.2, 0, 0, 0, 0.55); g.add_color_stop_rgba(0.85, 0, 0, 0, 0.55); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g); ctx.paint_with_alpha(ease((t - t0 + 0.3) / 0.4))
    y = 300
    for i, ln in enumerate(c.get("text", [])[:2]):
        a = ease((t - t0 - i * 0.35) / 0.35)
        if a > 0:
            rich_line(ctx, ln, W / 2, y + (1 - a) * 14, 62, (0.97, 0.94, 0.88), style.accent, a, spacing=0.08)
        y += 86
    t1 = t0 + 0.9
    a = ease((t - t1) / 0.3)
    if a > 0:
        k = ease((t - t1) / max(0.8, (dur - t1) * 0.6))
        n = lerp(c.get("from", 0), c["to"], k)
        txt = "= " + c.get("prefix", "") + fmt_num(n) + c.get("suffix", " DAYS")
        hourglass(ctx, W / 2, y + 90, max(0.0, 1 - k), (1, 0.4, 0.32), t, a, pulse=True)
        CINE._rad(ctx, W / 2, y + 250, 300, (1, 0.55, 0.3), 0.25 * a)
        if KINETIC:
            pop = 1 + 0.18 * math.sin(min(1.0, (t - t1) / 0.3) * math.pi)
            ctx.save(); ctx.translate(W / 2, y + 300); ctx.scale(pop, pop); ctx.translate(-W / 2, -(y + 300))
            ctx.select_font_face(CAPTION, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); size = 170
            ctx.set_font_size(size); tw = ctx.text_extents(txt).x_advance
            if tw > 1010: size *= 1010 / tw; ctx.set_font_size(size); tw = 1010
            CINE._rad(ctx, W / 2, y + 250, 520, (1, 0.5, 0.25), 0.4 * a)
            ctx.move_to(W / 2 - tw / 2, y + 330); ctx.text_path(txt)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(size * 0.13)
            ctx.set_source_rgba(0.06, 0.02, 0.02, 0.9 * a); ctx.stroke_preserve()
            ctx.set_source_rgba(1, 0.66, 0.25, a); ctx.fill()
            ctx.restore()
            scribble_circle(ctx, W / 2, y + 330 - size * 0.36, tw / 2 + 55, size * 0.62 + 10, ease((t - t1 - max(0.8, (dur - t1) * 0.6)) / 0.5), alpha=a)
        else:
            spaced_text(ctx, txt, W / 2, y + 290, 104, (1, 0.62, 0.32), alpha=a, spacing=0.04)
        if c.get("note"):
            spaced_text(ctx, c["note"], W / 2, y + (430 if KINETIC else 380), 46 if KINETIC else 40, (0.97, 0.94, 0.88), alpha=ease((t - t1 - 0.6) / 0.4), spacing=0.12)

def tell_stage(ctx, t, dur, style, gt, talk=0.0, look=1.0, phone=0.0, cam="zoom_in", child_who="child", child_x=700, idx=0):
    """owner 2026-11-30: Grandpa's rocking-chair scenes in the SAME stage look as every other scene: glowing black
    figures, mirror floor, light rays, his own cosy story room (window onto the sunset valley, fireplace).
    Returns the screen positions of Grandpa's and the grandchild's heads."""
    sc = {"type": "cine", "set": "story_room", "era": "then", "cam": cam, "figz": 1.32,
          "actors": [{"who": "grandpa", "action": "rock", "x": 400, "dir": 1, "talk": talk},
                     {"who": child_who, "action": "sit_ground", "x": child_x, "dir": -1, "look": look, "phone": phone}]}
    style.last_heads = []
    draw_cine_stage(ctx, sc, t, dur, style, gt, idx)
    hs = getattr(style, "last_heads", []) or [{"head": (470, 1000)}, {"head": (700, 1200)}]
    return hs[0]["head"], (hs[1]["head"] if len(hs) > 1 else (700, 1200))


def understand_glow(ctx, head, t, up):
    if up <= 0.01:
        return
    x, y = head
    ROOM._glow(ctx, x, y - 120, 150, (1, 0.85, 0.5), 0.55 * up)
    ctx.set_source_rgba(1, 0.92, 0.7, up)
    for i in range(6):
        a = i / 6 * 2 * math.pi + t * 0.8
        r = 70 + 6 * math.sin(t * 5 + i)
        ctx.arc(x + math.cos(a) * r, y - 120 + math.sin(a) * r * 0.5, 4, 0, 2 * math.pi); ctx.fill()


TELL_STAGE = os.environ.get("TG_TELL", "stage") == "stage"

def draw_tell(ctx, scene, t, dur, style, gt):
    """TimeGlass storytelling room: all-black grandpa rocks in his chair and tells, the grandchild listens.
    Opening ("part": "open", default): near the end a thought cloud rises from his head and grows until the next
    (story) scene fills the screen. Closing ("part": "end"): the story shrinks back into the cloud, and the
    grandchild understands the lesson (warm light over him)."""
    if getattr(style, "room_bg", None) is None:
        style.room_bg = ROOM.background()
    end = scene.get("part") == "end"
    talk = min(1.0, getattr(style, "amp", 0.0)) if not end else 0.25 * (1 - ease((t - 1.0) / 0.5))
    understand = ease((t - 1.1) / 0.9) if end else 0.0
    phone = 0.0
    if not end and scene.get("child_phone"):
        phone = 1.0 - ease((t - max(0.0, dur - 1.9)) / 0.5)      # he looks up from the phone when grandpa starts
    if TELL_STAGE:
        (hx, hy), chead = tell_stage(ctx, t, dur, style, gt, talk, 1.0 - phone, phone, "zoom_in" if not end else "zoom_out",
                                     idx=getattr(style, "scene_idx", 0))
        hy -= 30
        understand_glow(ctx, chead, gt, understand)
    else:
        z = 1.0 + 0.05 * ease(t / max(dur, 0.1))
        ctx.save(); ctx.translate(W / 2, 1150); ctx.scale(z, z); ctx.translate(-W / 2, -1150)
        hx, hy = ROOM.draw(ctx, style.room_bg, gt, talk, understand, phone, end and scene.get("phone_down", False))
        ctx.restore()
        hx = W / 2 + (hx - W / 2) * z; hy = 1150 + (hy - 1150) * z
    if end and scene.get("calc"):
        draw_calc(ctx, scene["calc"], t, dur, style)
    if end:
        prv = getattr(style, "prev_scene", None)
        k = 1 - ease(t / 1.0)              # cloud shrinking back into his head
        if prv and prv.get("type") == "cine" and k > 0:
            _cloud_with(ctx, prv, float(prv.get("duration", 4)), k, hx, hy, style, gt, getattr(style, "scene_idx", 1) - 1)
        if k > 0.02 or t < 1.3:
            _dots(ctx, hx, hy, 1 - ease((t - 0.9) / 0.4))
        return
    nxt = getattr(style, "next_scene", None)
    if not nxt or nxt.get("type") == "end":
        return
    d0 = max(0.0, dur - 2.0)
    _dots(ctx, hx, hy, ease((t - d0) / 0.8))
    k = ease((t - (dur - 1.15)) / 1.15)
    if k > 0:
        _cloud_with(ctx, nxt, 0.0, k, hx, hy, style, gt, getattr(style, "scene_idx", 0) + 1)

def _dots(ctx, hx, hy, k):
    for i, (dx, dy, r) in enumerate(((70, -95, 12), (125, -175, 19), (190, -265, 27))):
        a = ease(k * 3 - i)
        if a <= 0:
            continue
        ctx.set_source_rgba(1, 0.95, 0.86, a); ctx.arc(hx + dx, hy + dy, r * (0.4 + 0.6 * a), 0, 2 * math.pi); ctx.fill()

def _cloud_with(ctx, sc, st, k, hx, hy, style, gt, idx):
    """thought cloud at size k (0 = tiny over his head, 1 = fills the screen) showing scene sc at time st"""
    cx = lerp(hx + 300, W / 2, k); cy = lerp(hy - 470, H / 2, k)
    scl = lerp(0.12, 5.6, k ** 1.7)
    ctx.save()
    ctx.translate(cx, cy); ctx.scale(scl, scl); ctx.translate(-CLOUD_C[0], -CLOUD_C[1])
    ctx.set_source_rgba(1, 0.95, 0.86, 1); cloud_path(ctx, grow=12); ctx.fill()
    cloud_path(ctx, grow=0)
    ctx.restore()
    ctx.save(); ctx.clip()
    if sc.get("type") == "cine":
        draw_cine(ctx, sc, st, float(sc.get("duration", 4)), style, gt, idx)
        if GRADE and not getattr(style, "last_paper", False): grade_scene(ctx, sc)
    else:
        ctx.set_source_rgb(0.95, 0.92, 0.86); ctx.paint()
    ctx.restore()

WARM_SETS = {"park_day", "beach_day", "garden_day", "living_day", "kitchen_morning", "school_stage"}
GRADE = True   # TimeGlass colour concept (user 2026-11-29): purple night sky -> orange sunset glow

def warm_day(ctx):
    """bright sets become golden hour in the TimeGlass palette (lavender sky, peach light)"""
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.78, 0.62, 0.86); g.add_color_stop_rgb(0.5, 1.0, 0.78, 0.66); g.add_color_stop_rgb(1, 0.92, 0.62, 0.55)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY); ctx.set_source(g); ctx.paint_with_alpha(0.75); ctx.restore()

def grade(ctx, strength=0.6):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.16, 0.08, 0.26); g.add_color_stop_rgb(0.45, 0.42, 0.16, 0.34)
    g.add_color_stop_rgb(0.75, 0.95, 0.45, 0.25); g.add_color_stop_rgb(1, 0.55, 0.22, 0.20)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT); ctx.set_source(g); ctx.paint_with_alpha(strength); ctx.restore()

def era_of(sc):
    e = sc.get("era")
    if e in ("then", "today"):
        return e
    return "then" if sc.get("set") in WARM_SETS else None

_GRAIN = []
def _grain_tiles():
    if not _GRAIN:
        rng = np.random.default_rng(7)
        for _ in range(4):
            a = (rng.random((H // 4, W // 4)) * 255).astype(np.uint8)
            img = np.dstack([a, a, a, np.full_like(a, 255)]).copy()
            surf = cairo.ImageSurface.create_for_data(memoryview(img), cairo.FORMAT_ARGB32, W // 4, H // 4)
            _GRAIN.append((surf, img))
    return _GRAIN

def atmosphere(ctx, sc, gt):
    """life in the frame: sun rays and golden motes back then, dust and a cold flicker today, film grain always"""
    e = era_of(sc)
    if e == "then":
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ox, oy = W * 0.85, -120
        for i in range(6):
            a = math.radians(105 + i * 9 + 3 * math.sin(gt * 0.4 + i))
            w_ = math.radians(2.2 + 1.2 * math.sin(gt * 0.7 + i * 2))
            g = cairo.RadialGradient(ox, oy, 0, ox, oy, H * 1.1)
            g.add_color_stop_rgba(0, 1, 0.9, 0.65, 0.10); g.add_color_stop_rgba(1, 1, 0.9, 0.65, 0)
            ctx.set_source(g); ctx.move_to(ox, oy)
            ctx.line_to(ox + math.cos(a - w_) * 3000, oy + math.sin(a - w_) * 3000)
            ctx.line_to(ox + math.cos(a + w_) * 3000, oy + math.sin(a + w_) * 3000); ctx.close_path(); ctx.fill()
        rr = random.Random(11)
        for i in range(34):
            x0, y0, sp, sz = rr.uniform(0, W), rr.uniform(0, H), rr.uniform(20, 60), rr.uniform(2, 5)
            x = (x0 + 25 * math.sin(gt * 0.8 + i)) % W; y = (y0 - gt * sp) % H
            al = 0.35 + 0.35 * math.sin(gt * 3 + i)
            ctx.set_source_rgba(1, 0.85, 0.5, al); ctx.arc(x, y, sz, 0, 2 * math.pi); ctx.fill()
        ctx.restore()
    elif e == "today":
        rr = random.Random(5)
        for i in range(22):
            x0, y0, sp = rr.uniform(0, W), rr.uniform(0, H), rr.uniform(6, 18)
            x = (x0 + 10 * math.sin(gt * 0.5 + i)) % W; y = (y0 + gt * sp) % H
            ctx.set_source_rgba(0.8, 0.85, 1, 0.12); ctx.arc(x, y, 2, 0, 2 * math.pi); ctx.fill()
        fl = 0.04 * (0.5 + 0.5 * math.sin(gt * 13) * math.sin(gt * 7.3))
        ctx.set_source_rgba(0.5, 0.65, 1, fl); ctx.paint()
    tiles = _grain_tiles()
    surf, _ = tiles[int(gt * 24) % 4]
    ctx.save(); ctx.scale(4, 4); ctx.set_operator(cairo.OPERATOR_OVERLAY)
    ctx.set_source_surface(surf, 0, 0); ctx.get_source().set_filter(cairo.FILTER_NEAREST); ctx.paint_with_alpha(0.07)
    ctx.restore()

def grade_scene(ctx, sc):
    """TimeGlass look per scene. BACK THEN (era "then", or a bright set): vivid, warm, happy colours.
    TODAY (era "today"): darker, colder, washed out (phones and work). Everything gets the sunset grade on top."""
    e = era_of(sc)
    if e == "then":
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, 0.95, 0.85, 1.0); g.add_color_stop_rgb(1, 1.0, 0.88, 0.72)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY); ctx.set_source(g); ctx.paint_with_alpha(0.35)
        ctx.set_operator(cairo.OPERATOR_HSL_SATURATION); ctx.set_source_rgb(1.0, 0.45, 0.0); ctx.paint_with_alpha(0.22)
        ctx.restore()
        grade(ctx, 0.35)
    elif e == "today":
        ctx.save(); ctx.set_operator(cairo.OPERATOR_HSL_SATURATION); ctx.set_source_rgb(0.5, 0.5, 0.5); ctx.paint_with_alpha(0.5)
        ctx.set_operator(cairo.OPERATOR_MULTIPLY); ctx.set_source_rgb(0.62, 0.64, 0.78); ctx.paint_with_alpha(0.7)
        ctx.restore()
        grade(ctx, 0.35)
    else:
        grade(ctx)

def draw_frame(ctx, bg, vig, scene, t, dur, style, gt, total, fade, narr=None, base_bg=None):
    global HILITE
    stype = scene.get("type", "room")
    e_ = era_of(scene) if stype == "cine" else None
    HILITE = (1.0, 0.36, 0.3) if scene.get("hook") else ((0.55, 0.86, 1.0) if e_ == "today" else (1.0, 0.78, 0.25))
    if stype == "cine" and narr is None:
        draw_cine(ctx, scene, t, dur, style, gt, getattr(style, "scene_idx", 0))
        if GRADE and not getattr(style, "last_paper", False):
            grade_scene(ctx, scene)
        if GRADE:
            atmosphere(ctx, scene, gt)
        if getattr(style, "prev_type", "") == "cine" and t < 0.16:     # quick light flash on the cut
            ctx.set_source_rgba(1, 0.9, 0.75, 0.32 * (1 - t / 0.16)); ctx.paint()
    elif stype in ALLEG.TYPES:
        ALLEG.draw(ctx, scene, t, dur, style, gt)
    elif stype in META.TYPES:
        META.draw(ctx, scene, t, dur, style, gt)
    elif stype in MONOLOOK.TYPES:
        MONOLOOK.draw(ctx, scene, t, dur, style, gt)
    elif stype in LEGEND.TYPES:
        LEGEND.draw(ctx, scene, t, dur, style, gt)
    elif stype in NYITO.TYPES:
        NYITO.draw(ctx, scene, t, dur, style, gt)
    elif stype in DRAMA.TYPES:
        DRAMA.draw(ctx, scene, t, dur, style, gt)
    elif stype in HOUSE.TYPES:
        HOUSE.draw(ctx, scene, t, dur, style, gt)
    elif stype in QUAD.TYPES:
        QUAD.draw(ctx, scene, t, dur, style, gt)
    elif stype in ESCAPE.TYPES:
        ESCAPE.draw(ctx, scene, t, dur, style, gt)
    elif stype in PULSE.TYPES:
        PULSE.draw(ctx, scene, t, dur, style, gt)
    elif stype == "split":
        draw_split(ctx, scene, t, dur, style, gt)
    elif stype == "result":
        draw_result(ctx, scene, t, dur, style, gt)
    elif stype == "end":
        draw_end(ctx, scene, t, dur, style, gt)
        if GRADE: grade(ctx)
    elif stype == "tell":
        draw_tell(ctx, scene, t, dur, style, gt)
        if scene.get("part", "open") == "open" and getattr(style, "host", ""):
            host_pill(ctx, style, ease((t - 0.2) / 0.4) * (1 - ease((t - (dur - 1.3)) / 0.4)))
    elif stype == "ages":
        hp = dict(ease=ease, bubble=bubble, rich_line=rich_line, rounded=rounded)
        if TELL_STAGE:
            hp.update(stage=lambda c_, t_, d_, s_, g_, talk, look, ph, cam, who, cxx: tell_stage(
                c_, t_, d_, s_, g_, talk, look, ph, cam, who, cxx, idx=getattr(s_, "scene_idx", 0)), understand=understand_glow)
        AGES.draw(ctx, scene, t, dur, style, gt, hp)
        if GRADE: grade(ctx, 0.35)
    elif stype == "host":
        draw_host(ctx, scene, t, dur, style, gt)
        if GRADE: grade(ctx, 0.35)
    elif narr is None:
        draw_room(ctx, bg, scene, t, dur, style, gt)
    else:
        prev_room = getattr(style, "prev_type", "") == "room"
        next_room = getattr(style, "next_type", "") == "room"
        if stype == "room":
            op = 1.0 if prev_room else ease((t - 0.45) / 0.85)
            cl = 1.0 if next_room else ease((dur - t) / 0.7)
            c = min(op, cl)
            if c >= 1:
                draw_room(ctx, bg, scene, t, dur, style, gt)
            else:
                draw_narrator(ctx, base_bg, narr, scene, t, style, gt, look=1.0 if t < dur / 2 else 0.4)
                if not prev_room and t < dur / 2:
                    thought_dots(ctx, min(1.0, t / 0.4), style)
                if c > 0.002:
                    k = c if t < dur / 2 else c
                    cx = lerp(800, 540, k); cy = lerp(805, 960, k)
                    sc = lerp(0.04, 4.6, k ** 1.6)
                    ctx.save()
                    ctx.translate(cx, cy); ctx.scale(sc, sc); ctx.translate(-CLOUD_C[0], -CLOUD_C[1])
                    ctx.set_source_rgba(0.95, 0.92, 0.86, 1); cloud_path(ctx, grow=12); ctx.fill()
                    cloud_path(ctx, grow=0)
                    ctx.restore()
                    ctx.save(); ctx.clip()
                    draw_room(ctx, bg, scene, t, dur, style, gt)
                    ctx.restore()
            narr_view = False
        else:
            draw_narrator(ctx, base_bg, narr, scene, t, style, gt, look=0.0)
            if prev_room and t < 0.6:   # last wisps of the cloud leaving
                thought_dots(ctx, 1 - t / 0.6, style)
            narr_view = True
    if stype == "text" and narr is None and scene.get("bg"):
        pass
    if stype == "text" or (stype in ("cine", "tell") and scene.get("lines")):
        if stype == "text":
            clock_icon(ctx, W / 2, 330 if narr is None else 300, gt, style)
        y = scene.get("lines_y", 480 if narr is None else 430)
        for ln in scene.get("lines", []):
            at = ln.get("at", 0)
            a = 1.0 if (scene.get("hook") and at <= 0) else ease((t - at) / 0.4)   # hook text readable on frame 0 (= feed thumbnail, clean loop)
            if a <= 0:
                y += 100; continue
            if narr is not None:
                a *= fade
            rich_line(ctx, ln["text"], W / 2, y + (1 - a) * 18, ln.get("size", 70), (0.97, 0.94, 0.88), style.accent, a)
            y += 100 if not KINETIC else 128
    if scene.get("label"):
        a = ease(t / 0.4)
        ly = 300 if stype == "room" else (200 if narr is None else 190)
        spaced_text(ctx, scene["label"], W / 2, ly, 54, (0.96, 0.93, 0.87), alpha=a * (fade if narr is not None and stype != "room" else 1))
    if scene.get("sublabel"):
        a = ease((t - 0.3) / 0.4)
        spaced_text(ctx, scene["sublabel"], W / 2, 370, 34, style.accent, alpha=a)
    if scene.get("cta"):
        ca = ease((t - (dur - 2.0)) / 0.4)
        if ca > 0:
            spaced_text(ctx, scene["cta"], W / 2, 1420 if narr is None else 830, 32, style.accent, alpha=ca, spacing=0.1)
    ctx.set_source_surface(vig); ctx.paint()
    if stype not in LEGEND.TYPES + ESCAPE.TYPES + NYITO.TYPES:      # legend + escape scenes show the narration as words at the top themselves
      subtitle(ctx, scene.get("narration", ""), ease((t + 0.06) / 0.12), t, dur, y0=1530 if (narr is None or stype == "room") else 1665)
    if getattr(style, "brand", ""):
        spaced_text(ctx, style.brand, W / 2, 1830 if (narr is None or stype == "room") else 1870, 22, (0.6, 0.55, 0.5), bold=False, alpha=0.7)
    if KINETIC:
        # sand-coloured progress line on top: viewers stay when they see it is short
        ctx.set_source_rgba(0, 0, 0, 0.35); ctx.rectangle(0, 0, W, 9); ctx.fill()
        g = cairo.LinearGradient(0, 0, W, 0); g.add_color_stop_rgb(0, 1.0, 0.72, 0.35); g.add_color_stop_rgb(1, 1.0, 0.86, 0.55)
        ctx.set_source(g); ctx.rectangle(0, 0, W * min(1.0, gt / max(total, 0.1)), 9); ctx.fill()
    room_cut = stype == "room" and (getattr(style, "prev_type", "") == "room" and t < dur / 2 or getattr(style, "next_type", "") == "room" and t >= dur / 2)
    if fade < 1 and (narr is None or (getattr(style, "is_last", False) and t > dur / 2) or room_cut):
        ctx.set_source_rgba(0, 0, 0, 1 - fade); ctx.paint()

def clock_icon(ctx, cx, cy, t, style):
    r = 56
    ctx.set_source_rgba(0.85, 0.78, 0.66, 0.9); ctx.set_line_width(4); ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.stroke()
    for i in range(12):
        a = i / 12 * 2 * math.pi
        ctx.move_to(cx + r * 0.8 * math.sin(a), cy - r * 0.8 * math.cos(a)); ctx.line_to(cx + r * 0.92 * math.sin(a), cy - r * 0.92 * math.cos(a))
    ctx.stroke()
    for frac, L, wd, col in ((t / 40, r * 0.5, 6, (0.85, 0.78, 0.66)), (t / 4, r * 0.75, 4, (0.85, 0.78, 0.66)), (math.floor(t) / 60, r * 0.85, 2, style.accent)):
        a = frac * 2 * math.pi
        ctx.set_source_rgba(*col, 1); ctx.set_line_width(wd)
        ctx.move_to(cx, cy); ctx.line_to(cx + L * math.sin(a), cy - L * math.cos(a)); ctx.stroke()

# ---------------------------------------------------------------- audio
def decode_audio(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def make_music(total, style, rng):
    t = np.arange(int(total * SR)) / SR
    out = np.zeros_like(t)
    A3 = 220.0 * 2 ** (style.key / 12)
    hz = lambda s: A3 * 2 ** (s / 12)
    triads = {0: [0, 3, 7], -4: [-4, 0, 3], 3: [3, 7, 10], -2: [-2, 2, 5], 5: [5, 8, 12], -5: [-5, -1, 2]}
    cl = 3.0
    for k in range(int(total / cl) + 2):
        root = style.prog[k % 4]
        st = k * cl - 0.5
        env = np.clip((t - st) / 1.0, 0, 1) * np.clip((st + cl + 1.0 - t) / 1.0, 0, 1)
        env = np.sin(env * math.pi / 2) ** 2
        for s in triads[root] + [triads[root][0] + 12]:
            f0 = hz(s)
            for det in (-0.5, 0.5):
                out += env * (np.sin(2 * math.pi * (f0 + det) * t) + 0.2 * np.sin(4 * math.pi * (f0 + det) * t)) * 0.045
        out += env * np.sin(2 * math.pi * hz(root - 12) * t) * 0.08
        for j, off in enumerate((0.3, 1.1, 1.9)):
            pt = st + 0.5 + off
            m = (t >= pt) & (t < pt + 2.5)
            note = hz(triads[root][(j * 2) % 3] + 12 + (12 if j == 2 else 0))
            out[m] += np.sin(2 * math.pi * note * (t[m] - pt)) * np.exp(-(t[m] - pt) * 2.6) * 0.1
    if getattr(style, "pulse", False):                      # allegory: a heartbeat that speeds up, then a swell
        bt = 0.0; bpm = 64.0
        while bt < total - 2.0:
            for off, amp_ in ((0.0, 0.5), (0.2, 0.3)):
                pt = bt + off; m = (t >= pt) & (t < pt + 0.35)
                tt = t[m] - pt
                out[m] += np.sin(2 * math.pi * (52 + 40 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 11) * amp_
            bpm = min(118.0, bpm * 1.018); bt += 60.0 / bpm
        sw = np.clip((t - (total - 6.0)) / 3.0, 0, 1) * np.clip((total - t) / 1.5, 0, 1)
        out += sw * 0.12 * (np.sin(2 * math.pi * hz(12) * t) + np.sin(2 * math.pi * hz(19) * t) + 0.6 * np.sin(2 * math.pi * hz(24) * t))
    fade = np.clip(t / 1.0, 0, 1) * np.clip((total - t) / 1.5, 0, 1)
    out *= fade
    return out / (np.abs(out).max() + 1e-9) * 0.3

def write_wav(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2 if pcm.ndim == 2 else 1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())

def srt_time(s):
    ms = int(round(s * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)

def mirror_scene(sc):
    """Seed variation: flip the room left/right, keeping explicit coordinates consistent."""
    sc = json.loads(json.dumps(sc))
    for k in ("ball_x", "chair_x", "lamp_x"):
        if k in sc: sc[k] = W - sc[k]
    for a in sc.get("actors", []):
        for k in ("x", "from", "to"):
            if k in a: a[k] = W - a[k]
        if "dir" in a: a["dir"] = -a["dir"]
    return sc

# ---------------------------------------------------------------- main API
# ---------------------------------------------------------------- 3D story scenes (Blender, engine/stage3d.py)
NO3D = {"space_time"}
_F3_CACHE = {}

def _f3_surface(path):
    """frame + its soft storybook glow (blurred highlights), cached"""
    if path in _F3_CACHE:
        return _F3_CACHE[path]
    if len(_F3_CACHE) > 6:
        _F3_CACHE.clear()
    s = cairo.ImageSurface.create_from_png(path)
    glow = None
    try:
        import io
        from PIL import Image, ImageFilter, ImageEnhance
        im = Image.open(path).convert("RGB")
        sm_ = im.resize((max(1, im.width // 6), max(1, im.height // 6)))
        sm_ = ImageEnhance.Brightness(sm_.point(lambda v: max(0, v - 90) * 2)).enhance(1.0).filter(ImageFilter.GaussianBlur(5))
        buf = io.BytesIO(); sm_.save(buf, "PNG"); buf.seek(0)
        glow = cairo.ImageSurface.create_from_png(buf)
    except Exception:
        glow = None
    _F3_CACHE[path] = (s, glow)
    return _F3_CACHE[path]

def draw_cine3d(ctx, scene, t, dur, style, gt, idx, f3):
    """paints the Blender frame for time t, then the 2D overlays (tags, hourglasses, bubbles) at the projected heads"""
    d, meta = f3
    n = meta["frames"]; fi = max(0, min(n - 1, int(round(t * meta["fps"]))))
    img, glow = _f3_surface(os.path.join(d, "f_%04d.png" % (fi + 1)))
    ctx.save()
    z = 1.0 + 0.05 * (1 - ease(t / 0.35))            # small punch-in on the cut
    ctx.translate(W / 2, H * 0.55); ctx.scale(z, z); ctx.translate(-W / 2, -H * 0.55)
    ctx.save()
    ctx.scale(W / img.get_width(), H / img.get_height())
    ctx.set_source_surface(img, 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint()
    ctx.restore()
    if glow is not None:                               # soft dreamy glow, stronger in the happy past
        ctx.save(); ctx.scale(W / glow.get_width(), H / glow.get_height())
        ctx.set_source_surface(glow, 0, 0); ctx.get_source().set_filter(cairo.FILTER_BILINEAR)
        ctx.set_operator(cairo.OPERATOR_SCREEN); ctx.paint_with_alpha(0.55 if era_of(scene) == "then" else 0.35)
        ctx.restore()
    ctx.restore()
    if scene.get("set") == "city_rain":                 # rain streaks
        rr = random.Random(int(t * 30))
        ctx.set_source_rgba(0.75, 0.85, 1, 0.22); ctx.set_line_width(2)
        for _ in range(140):
            x = rr.uniform(-100, W); y = rr.uniform(0, H)
            ctx.move_to(x, y); ctx.line_to(x + 14, y + 58)
        ctx.stroke()
    pts = []
    for A in meta["actors"]:
        hx, hy = A["head"][fi]; R = max(14.0, A["R"][fi])
        pts.append({"head": (hx, hy + R), "B": {"R": R}, "rhand": tuple(A["rhand"][fi])})
    cine_overlays(ctx, scene, t, dur, pts)

def _stage_cmd(job_path):
    stage = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage3d.py")
    if os.environ.get("TG_BLENDER"):
        return [os.environ["TG_BLENDER"], "-b", "--factory-startup", "--python", stage, "--", job_path]
    py = os.environ.get("TG_BPY_PYTHON", sys.executable)
    try:
        ok = subprocess.run([py, "-c", "import bpy"], capture_output=True, timeout=120).returncode == 0
    except Exception:
        ok = False
    return [py, stage, job_path] if ok else None

def prepare_3d(scenes, durs, seed, fps=FPS):
    """renders every cine story scene in Blender (cached); returns {scene index: (frame dir, meta)}.
    TG_3D=0 turns it off; without Blender/bpy the classic 2D drawing is used."""
    if os.environ.get("TG_3D", "0") != "1":   # 3D is off (user 2026-11-29: stay 2D)
        return {}
    import hashlib
    cache = os.environ.get("TG_3D_CACHE", os.path.expanduser("~/.cache/timeglass3d"))
    os.makedirs(cache, exist_ok=True)
    stage = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage3d.py")
    ver = hashlib.sha1(open(stage, "rb").read()).hexdigest()[:10]
    res = float(os.environ.get("TG_3D_RES", "0.5")); samples = int(os.environ.get("TG_3D_SAMPLES", "8"))
    out = {}
    cmd0 = None
    for k, (s, d) in enumerate(zip(scenes, durs)):
        if s.get("type") != "cine" or s.get("set") in NO3D:
            continue
        job = {"scene": s, "dur": round(float(d), 3), "fps": fps, "res": res, "samples": samples, "seed": seed % 1000,
               "idx": k, "device": os.environ.get("TG_DEVICE", "CPU"), "engine": os.environ.get("TG_3D_ENGINE", "CYCLES"), "v": ver}
        h = hashlib.sha1(json.dumps(job, sort_keys=True).encode()).hexdigest()[:16]
        dd = os.path.join(cache, h); mp = os.path.join(dd, "meta.json")
        if not os.path.exists(mp):
            if cmd0 is None:
                cmd0 = _stage_cmd("x") or False
            if not cmd0:
                print("3D: no Blender/bpy, using 2D scenes"); return {}
            job["out"] = dd
            jp = os.path.join(cache, h + ".json"); json.dump(job, open(jp, "w"))
            t0 = time.time()
            r = subprocess.run(_stage_cmd(jp), capture_output=True, text=True)
            if r.returncode != 0 or not os.path.exists(mp):
                print("3D scene %d failed, 2D fallback:" % k, (r.stdout + r.stderr)[-800:]); continue
            print("3D scene %d (%s) rendered in %.0fs" % (k, s.get("set"), time.time() - t0), flush=True)
        out[k] = (dd, json.load(open(mp)))
    return out

def scene_sfx(sc, d, first, money):
    """sound effects for every scene (owner 2026-11-30 22:22: money sounds, effects, a rich experience)."""
    if sc.get("type") in MONOLOOK.TYPES:
        return MONOLOOK.sfx_events(sc, d, first)
    if sc.get("type") in LEGEND.TYPES:
        return LEGEND.sfx_events(sc, d, first)
    if sc.get("type") in NYITO.TYPES:
        return NYITO.sfx_events(sc, d, first, voiced=sc.get("_voiced", False))
    if sc.get("type") in DRAMA.TYPES:
        return DRAMA.sfx_events(sc, d, first)
    if sc.get("type") in HOUSE.TYPES:
        return HOUSE.sfx_events(sc, d, first)
    if sc.get("type") in QUAD.TYPES:
        return QUAD.sfx_events(sc, d, first)
    if sc.get("type") in ESCAPE.TYPES:
        return ESCAPE.sfx_events(sc, d, first)
    if sc.get("type") in PULSE.TYPES:
        return PULSE.sfx_events(sc, d, first)
    j = json.dumps(sc)
    ev = [(0.02, "boom", 0.5)] if sc.get("hook") else ([] if first else [(0.0, "swish", 0.18)])
    if sc.get("type") == "end" or sc.get("slogan"):
        ev.append((0.6, "chime", 0.36))
    if sc.get("turn") or sc.get("tag"):
        ev.append((float(sc.get("tag_at", 1.0)), "ding", 0.32))
    if sc.get("phone") or sc.get("phone_at") is not None or '"phone"' in j:
        ev.append((float(sc.get("phone_at", 0.6) or 0.6), "phone", 0.18))
    if sc.get("phone_down"):
        ev.append((float(sc.get("down_at", 0.5)), "pop", 0.22))
    if sc.get("laugh"):
        ev.append((float(sc.get("laugh_at", 1.0)), "sparkle", 0.22))
    if sc.get("calc") or sc.get("glass_count") or '"to":' in j:
        for i in range(14):
            ev.append((0.5 + i * 0.09, "tick", 0.09))
        ev.append((1.8, "cash" if ('"prefix": "$"' in j or money and "$" in j) else "ding", 0.36))
    if sc.get("caption"):
        ev.append((float(sc.get("caption_at", 0.8)), "pop", 0.12))
    if any(w in j for w in ('"run"', '"jump"', '"dance"', '"walk"')):
        ev.append((0.4, "step", 0.14))
    return [(t, n, g) for t, n, g in ev if t < d]


def finish_frame(ctx, surf, snap, style, gt, t, k, scenes, cut_types):
    """owner 2026-12-02 12:50 "every video should have this much graphics" (after the PULSE samples): the PULSE
    finish on every format, gentler: the picture punches on the music's beat, a light flash on hard cuts,
    fine film grain. Turn off with script "finish": false."""
    bpm = getattr(style, "bpm", None)
    if bpm and gt >= style.beat_from:
        beat = 60.0 / bpm
        bp = ((gt - style.beat_from) % beat) / beat
        z = 1.0 + 0.014 * math.exp(-bp * 8)
        if z > 1.0008:
            c2 = cairo.Context(snap); c2.set_operator(cairo.OPERATOR_SOURCE); c2.set_source_surface(surf); c2.paint()
            ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2)
            ctx.set_operator(cairo.OPERATOR_SOURCE); ctx.set_source_surface(snap); ctx.paint(); ctx.restore()
    own_dip = tuple(MONOLOOK.TYPES) + tuple(LEGEND.TYPES) + tuple(DRAMA.TYPES)   # these fade through black themselves
    if k > 0 and t < 0.1 and scenes[k].get("type") in cut_types and scenes[k - 1].get("type") in cut_types \
            and scenes[k].get("type") not in own_dip:
        ctx.set_source_rgba(1, 1, 1, 0.16 * (1 - t / 0.1)); ctx.paint()
    # owner 2026-12-09 "nagyon pixeles": the flickering 3x3 px grain made YouTube's encoder spend its bits on noise
    # and turned the dark stage into blocks. Off by default; "grain": true brings back a soft, faint version.
    if getattr(style, "grain", False):
        fr = PULSE.grain_frames()[int(gt * 12) % 6]
        ctx.save(); ctx.scale(3, 3); ctx.set_source_surface(fr); ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint_with_alpha(0.05); ctx.restore()


# owner 2026-12-02: "people should move much more, and DO what the narrator says". An actor without an "action" acts
# out the scene's sentence (first matching verb); an explicit "action" always wins; "auto_act": false turns it off.
CINE_VERBS = (
    (r"\b(run|runs|ran|running|rac(e|ed|ing)|chas\w*|rush\w*|hurr\w*)\b", "run"),
    (r"\b(jump\w*|leap\w*|hop\w*)\b", "jump"),
    (r"\b(danc\w*|twirl\w*)\b", "dance"),
    (r"\b(laugh\w*|giggl\w*|joke\w*)\b", "laugh"),
    (r"\b(cheer\w*|won|win\w*|celebrat\w*|hooray|yes)\b", "cheer"),
    (r"\b(clap\w*|applau\w*)\b", "clap"),
    (r"\b(hug\w*|embrac\w*|held|hold\w*)\b", "hug"),
    (r"\b(wav\w*|hello|goodbye|bye)\b", "wave"),
    (r"\b(read\w*|book\w*|stor(y|ies)|letter\w*)\b", "read"),
    (r"\b(fish\w*)\b", "fish"), (r"\b(guitar\w*|sang|sing\w*|song\w*)\b", "guitar"),
    (r"\b(kite\w*)\b", "kite"), (r"\b(dig\w*|dug|garden\w*|plant\w*)\b", "dig"),
    (r"\b(cook\w*|bak\w*|soup|bread|pancake\w*|kitchen)\b", "cook"), (r"\b(paint\w*|draw\w*|drew)\b", "paint"),
    (r"\b(skat\w*)\b", "skate"), (r"\b(bike\w*|bicycl\w*|rode|cycl\w*)\b", "bike"),
    (r"\b(candle\w*|birthday)\b", "blow_candles"),
    (r"\b(threw|throw\w*|toss\w*|ball|catch\w*|caught)\b", "throw"),
    (r"\b(phone\w*|scroll\w*|screen\w*|text\w*|swip\w*)\b", "sit_phone"),
    (r"\b(work\w*|desk|office|email\w*|laptop|overtime|deadline\w*)\b", "sit_desk"),
    (r"\b(point\w*|show\w*|look\w*)\b", "point"),
)
_CINE_SEATED = ("sit_phone", "sit_desk")


def auto_actions(sc):
    if sc.get("auto_act") is False or not sc.get("actors") or not sc.get("narration"):
        return sc
    text = sc["narration"].replace("*", "").lower()
    found = []
    for rx, act in CINE_VERBS:
        m = re.search(rx, text)
        if m:
            found.append((m.start(), act))
    if not found:
        return sc
    found.sort()
    acts = [a for _, a in found]
    today = sc.get("era") == "today"
    out = []
    k = 0
    for a in sc["actors"]:
        if "action" in a or a.get("who") == "grandpa" and sc.get("type") == "tell":
            out.append(a); continue
        act = acts[min(k, len(acts) - 1)]
        if act == "throw" and not sc.get("toss"):
            act = "hold_ball"
        if act in _CINE_SEATED and not today:
            act = "point" if act == "sit_desk" else act
        out.append(dict(a, action=act)); k += 1
    return dict(sc, actors=out)


def render(script, out_mp4, scene_audio=None, seed=0, fps=FPS, look=None, opener_audio=None):
    """opener_audio = (wav, beep_start_s, beep_len_s) from grandpa_voice.grandpa_bleeped, or None (silent opener)."""
    validate(script)
    # owner 2026-12-10: every video its own sky, Grandpa corner, places, house and transitions (engine/valtozat.py)
    if look is None:
        look = VARI.pick(script) if script.get("format") in ("mono", "legend", "drama", "house", "quad", "escape") else None
    VARI.set_look(look or None)
    if script.get("race"):
        script = dict(script, scenes=[dict(s, race=script["race"]) if s.get("type") in ("race", "goal") else s
                                      for s in script["scenes"]])
    if script.get("metaphor"):
        script = dict(script, scenes=[dict(s, metaphor=script["metaphor"]) if s.get("type") in META.TYPES else s
                                      for s in script["scenes"]])
    style = Style(seed)
    style.font_theme = TYPO.pick(script)
    TYPO.apply(style.font_theme, sys.modules[__name__], ALLEG, META)
    style.pulse = script.get("format") in ("allegory", "metaphor")
    scenes = [mirror_scene(sc) if style.window_side < 0 else sc for sc in script["scenes"]]
    scenes = [auto_actions(sc) for sc in scenes]
    scenes = QUAD.carry(HOUSE.carry(scenes))               # HOUSE: one set for the whole video, the state grows scene by scene
    voices = []
    for i, s in enumerate(scenes):
        p = scene_audio[i] if scene_audio and i < len(scene_audio) else None
        voices.append(decode_audio(p) if p else None)
    style.seed = seed
    style.brand = script.get("brand", "")
    if script.get("narrator"):
        scenes = [{"type": "intro", "duration": INTRO}] + scenes
        voices = [None] + voices
    # owner 2026-12-11: every video opens with Grandpa snapping a funny line, the swear word BLEEPED + masked (engine/nyito.py)
    op = script.get("opener") if NYITO.ENABLED else None   # owner 2026-12-23: no swear opener any more
    if op is None and NYITO.ENABLED and script.get("format") in NYITO.FORMATS:
        op = NYITO.pick(script, name=str(script.get("title", "")))
    if op:
        ov = decode_audio(opener_audio[0]) if opener_audio else None
        osc = NYITO.scene_from(op, voice_len=len(ov) / SR if ov is not None else None,
                               beep_at=0.25 + opener_audio[1] if opener_audio else None,
                               beep_len=opener_audio[2] if opener_audio else 0.42)
        osc["_voiced"] = ov is not None
        scenes = [osc] + scenes
        voices = [ov] + voices
    fmt = script.get("format") or ("compare" if any(x.get("type") == "split" for x in scenes) else "story")
    style.fmt = fmt
    style.money = '"prefix": "$"' in json.dumps(script) or "invest" in json.dumps(script).lower()
    style.grain = bool(script.get("grain", False))
    style.host = str(script.get("host_name", HOST_NAME)).upper()
    if script.get("host", True) and fmt not in ("story", "mono", "legend", "drama", "house", "quad", "escape", "pulse") and not any(x.get("type") == "host" for x in scenes):
        line = script.get("host_line") or HOST_LINE["summary" if fmt == "summary" else ("money" if style.money else "time")]
        scenes = scenes + [{"type": "host", "duration": 2.8, "line": line,
                            "slogan": script.get("slogan", ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"])}]
        voices = voices + [None]
    has_end = bool(script.get("end_card", fmt not in ("mono", "legend", "drama", "house", "quad", "escape", "pulse")))
    if has_end:      # mono/legend videos close on their own Grandpa scene
        scenes = scenes + [{"type": "end", "duration": 3.6, "slogan": script.get("slogan", ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"])}]
        voices = voices + [None]
    durs = []
    bpm = float(script.get("bpm") or 108)
    for s, v in zip(scenes, voices):
        d = float(s.get("duration", 4))
        if s.get("type") in PULSE.TYPES:       # PULSE: lengths in beats, so every cut lands on the music's beat
            d = float(s.get("beats", 2)) * 60.0 / bpm
        if s.get("narration") and v is None:   # silent captions: leave time to read
            d = max(d, len(s["narration"].split()) * 0.28 + 1.1)
        if v is not None:
            d = max(d, len(v) / SR + 0.2 + 0.25)
        durs.append(d)
    starts = np.cumsum([0] + durs[:-1])
    total = float(sum(durs))
    style.frames3d = prepare_3d(scenes, durs, seed, fps)
    style.bpm = bpm
    style.drop_t = next((float(st) for st, sc in zip(starts, scenes) if sc.get("drop")), None)
    # audio
    # owner 2026-12-01: the music changes from video to video (own compositions, engine/music.py)
    mtheme = script.get("music")
    # owner 2026-12-02 12:50: trendy, copyright-free music -> the mood is picked per format from engine/music.py
    mfmt = "money" if style.money and fmt not in ("legend", "drama") else \
        {"compare": "compare", "mono": "compare", "allegory": "compare", "metaphor": "compare", "summary": "compare", "house": "compare", "quad": "compare", "escape": "story",
         "legend": "legend", "drama": "drama"}.get(fmt, "story")
    if mtheme == "classic":
        music = make_music(total, style, style.rng)
    else:
        mseed = zlib.crc32(str(script.get("title") or json.dumps(script)[:400]).encode()) + seed
        # owner 2026-12-10: "the music is bad" -> v2: own compositions played by real sampled instruments (engine/zene2.py).
        # PULSE keeps its beat-locked "vault" track; old music.py is the fallback where FluidSynth is missing.
        # owner 2026-12-10: old music.py themes named in a script (drift, nightfall, epic...) also get the v2 sound.
        if fmt != "pulse" and ZENE2.available():
            try:
                st2, style.music_theme = ZENE2.compose(total, mseed, mtheme if mtheme in ZENE2.FUN else None, SR, fmt=mfmt)
                music = st2 * (0.3 / (np.abs(st2).max() + 1e-9))
                style.music_theme = "v2-" + style.music_theme
                if ZENE2.LAST.get("bpm"):
                    style.bpm, style.beat_from = ZENE2.LAST["bpm"], ZENE2.LAST["beat_from"]
            except Exception as e:
                print("zene2 hiba, régi zene:", e)
                music = None
        else:
            music = None
        if music is None:
            music, style.music_theme = MUSIC.compose(total, mseed, mtheme, SR, bpm=bpm if script.get("bpm") else None,
                                                     drop=style.drop_t, fmt=mfmt)
            if fmt != "pulse" and MUSIC.LAST.get("bpm"):
                style.bpm, style.beat_from = MUSIC.LAST["bpm"], MUSIC.LAST["beat_from"]
        print("zene:", style.music_theme)
    if music.ndim == 1:
        music = np.repeat(music[:, None], 2, 1)
    nS = len(music)
    voice_track = None
    dry = np.zeros(nS)                 # voice + sound effects only (owner 2026-12-10: TikTok copy has NO music)
    duck = np.ones(nS)
    if any(v is not None for v in voices):
        voice_track = np.zeros(nS)
        for st, v in zip(starts, voices):
            if v is None: continue
            i0 = int((st + 0.25) * SR)
            n = min(len(v), len(voice_track) - i0)
            voice_track[i0:i0 + n] += v[:n]
        env = np.convolve(np.abs(voice_track) > 0.01, np.ones(SR // 4) / (SR // 4), "same")
        duck = (1 - 0.65 * np.clip(env * 3, 0, 1)) * 0.8
        dry = dry + voice_track * 0.95
    if script.get("sfx", True):
        fx_track = np.zeros(nS)
        for k_, (st, d, sc) in enumerate(zip(starts, durs, scenes)):
            for t_, name, g in scene_sfx(sc, d, k_ == 0, style.money):
                SFX.play(fx_track, st + t_, name, g)
        dry = dry + fx_track * (0.55 if voice_track is not None else 0.8)
    mix = music * duck[:, None] + dry[:, None]
    tmpd = tempfile.mkdtemp()
    wav = os.path.join(tmpd, "a.wav")
    wav_dry = os.path.join(tmpd, "d.wav")
    write_wav(wav, mix)
    write_wav(wav_dry, dry if np.abs(dry).max() > 1e-4 else dry + 1e-5)
    for w_ in (wav, wav_dry):
        try:   # platforms play at about -14 LUFS: match it so the voice is neither quiet nor turned down
            nw = os.path.join(tmpd, "n.wav")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", w_, "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-ar", "48000", nw],
                           check=True, timeout=300)
            os.replace(nw, w_)
        except Exception as e:
            print("loudnorm kihagyva:", e)
    # subtitles file
    with open(os.path.splitext(out_mp4)[0] + ".srt", "w") as f:
        k = 1
        for st, d, s in zip(starts, durs, scenes):
            line = s.get("narration") or s.get("narration_srt")     # opener: the swear word is masked here too
            if line:
                f.write("%d\n%s --> %s\n%s\n\n" % (k, srt_time(st + 0.2), srt_time(st + d - 0.2), line)); k += 1
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "%dx%d" % (W, H),
                             "-r", str(fps), "-i", "-", "-i", wav, "-i", wav_dry,
                             # audio 1 = full mix (default), audio 2 = voice + effects without music (TikTok copy, pipeline/posztolo.py)
                             "-map", "0:v", "-map", "1:a", "-map", "2:a", "-disposition:a:0", "default", "-disposition:a:1", "0",
                             "-metadata:s:a:0", "title=mix", "-metadata:s:a:1", "title=zene nelkul", "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-tune", "animation",
                             "-x264-params", "aq-mode=3",  # 2026-12-09: cleaner dark gradients (less banding/blocks)
                             "-profile:v", "high", "-g", str(fps * 2), "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out_mp4],
                            stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    snap = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    MONOLOOK.ZONE_HITS.clear()     # text under the Shorts/TikTok buttons, collected while drawing (mono.zone_check)
    if not hasattr(style, "beat_from"):
        style.beat_from = 1e9
    vig = vignette()
    trans = VARI.plan(scenes, VARI.LOOK)
    held = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)      # the old scene's last frame during a transition
    cur_copy = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    last_k = -1
    bgs = [make_background(style, s) for s in scenes]
    nfr = int(total * fps)
    narr = narrator_scene(script, style)
    base_bg = make_background(style, {"type": "room"}) if narr else None
    if narr:
        base_bg = shifted_bg(base_bg)
    # mouth / gesture envelope per frame
    amp = np.zeros(nfr)
    if voice_track is not None:
        hop = SR // fps
        for fi in range(nfr):
            seg = voice_track[fi * hop:(fi + 1) * hop]
            amp[fi] = np.sqrt((seg ** 2).mean()) if len(seg) else 0
        amp = np.clip(amp / (np.percentile(amp[amp > 0.005], 90) + 1e-6 if (amp > 0.005).any() else 1), 0, 1)
    elif script.get("lipsync_without_audio"):
        rr = np.random.default_rng(seed)
        for st, d, s in zip(starts, durs, scenes):
            if not s.get("narration"): continue
            f0, f1 = int((st + 0.25) * fps), int((st + d * 0.85) * fps)
            amp[f0:f1] = np.clip(0.55 + 0.45 * np.sin(np.arange(f1 - f0) * 1.7) * rr.uniform(0.4, 1, f1 - f0), 0, 1)
    gesture = np.convolve(amp, np.ones(int(fps * 1.2)) / int(fps * 1.2), "same")
    gesture = np.clip((gesture - 0.25) * 2.5, 0, 1) * (0.5 + 0.5 * np.sin(np.arange(nfr) / fps * 0.9) ** 2)
    for fi in range(nfr):
        gt = fi / fps
        k = int(np.searchsorted(starts, gt, side="right") - 1)
        t = gt - starts[k]; d = durs[k]
        nxt_t = scenes[k + 1].get("type") if k + 1 < len(scenes) else ""
        into_cloud = (scenes[k].get("type") == "tell" and scenes[k].get("part") != "end" and nxt_t not in ("", "end")) or \
                     (nxt_t == "tell" and scenes[k + 1].get("part") == "end")
        from_cloud = k > 0 and ((scenes[k - 1].get("type") == "tell" and scenes[k - 1].get("part") != "end") or
                                (scenes[k].get("type") == "tell" and scenes[k].get("part") == "end"))
        CUT = ("cine", "split", "result") + tuple(ALLEG.TYPES) + tuple(META.TYPES) + tuple(MONOLOOK.TYPES) + tuple(LEGEND.TYPES) + tuple(DRAMA.TYPES) + tuple(HOUSE.TYPES) + tuple(QUAD.TYPES) + tuple(ESCAPE.TYPES) + tuple(PULSE.TYPES)
        cine_cut_in = k > 0 and scenes[k].get("type") in CUT and scenes[k - 1].get("type") in CUT
        cine_cut_out = scenes[k].get("type") in CUT and nxt_t in CUT
        from_cloud = from_cloud or cine_cut_in
        into_cloud = into_cloud or cine_cut_out
        fade = min(1, ease(t / 0.3) if k > 0 and not from_cloud else 1,
                   1 if into_cloud else (ease((d - t) / 0.3) if k < len(scenes) - 1 else 1))
        style.amp = float(amp[fi]); style.gesture = float(gesture[fi]); style.scene_idx = k
        def _m(j):
            sj = scenes[j]
            return sj.get("mood", {"room": "nostalgic", "intro": "smile"}.get(sj.get("type", "room"), "warm"))
        style.prev_mood = _m(k - 1) if k > 0 else None
        style.prev_type = scenes[k - 1].get("type", "room") if k > 0 else ""
        style.is_last = k == len(scenes) - 1
        style.next_type = scenes[k + 1].get("type", "room") if k + 1 < len(scenes) else ""
        style.next_scene = scenes[k + 1] if k + 1 < len(scenes) else None
        style.prev_scene = scenes[k - 1] if k > 0 else None
        if k != last_k:
            if last_k >= 0 and trans[k]:
                surf.flush()
                hc = cairo.Context(held); hc.set_operator(cairo.OPERATOR_SOURCE); hc.set_source_surface(surf); hc.paint()
            last_k = k
        LEGEND.LABEL_A = 1.0
        draw_frame(ctx, bgs[k], vig, scenes[k], t, d, style, gt, total, fade, narr, base_bg)
        VARI.animate_said(ctx, scenes[k], t, d, gt)
        if trans[k] and t < trans[k]["dur"]:
            surf.flush()
            cc = cairo.Context(cur_copy); cc.set_operator(cairo.OPERATOR_SOURCE); cc.set_source_surface(surf); cc.paint()
            VARI.apply(ctx, surf, held, trans[k], t, gt, cur_copy)
        if fmt != "pulse" and script.get("finish", True):
            finish_frame(ctx, surf, snap, style, gt, t, k, scenes, CUT)
        surf.flush()
        proc.stdin.write(bytes(surf.get_data()))
    proc.stdin.close(); proc.wait()
    shutil.rmtree(tmpd, ignore_errors=True)
    intro = durs[0] if script.get("narrator") else 0.0
    a0 = 1 if script.get("narrator") else 0
    a1 = len(durs) - (1 if has_end else 0)
    hits = sorted({h[0] for h in MONOLOOK.ZONE_HITS})
    if hits:
        print("FIGYELEM: szöveg a Shorts gombok alatt (nem látszik telefonon):", "; ".join(hits[:8]))
    used_look = VARI.LOOK
    VARI.set_look(None)
    return dict(path=out_mp4, duration=total, intro=intro, scene_durations=durs[a0:a1], zone_hits=hits, look=used_look,
                timeline=[dict(type=sc.get("type", "room"), set=sc.get("set", ""), dur=round(float(d), 2),
                               words=len(str(sc.get("narration") or "").split()), hook=bool(sc.get("hook")),
                               turn=bool(sc.get("turn")), era=sc.get("era", "")) for sc, d in zip(scenes, durs)],
                end_card=durs[-1] if has_end else 0.0)

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--audio", default="")
    a = ap.parse_args()
    sc = json.load(open(a.script))
    aud = [x or None for x in a.audio.split(",")] if a.audio else None
    print(render(sc, a.out, aud, a.seed))
