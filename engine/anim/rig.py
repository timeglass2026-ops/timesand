"""anim.rig: a real 2D character rig - skeleton, forward kinematics, 2-bone IK, poses, and the drawing styles.

Conventions (screen space, y grows downwards; f = facing, +1 looks right, -1 looks left):
  * up-based angle   (torso, head): 0 = straight up,   + = leaning forward (towards facing)
  * down-based angle (limbs):       0 = straight down, + = swinging forward
  * rot   whole-body pitch: + = tips forward (90 = lying face down), - = tips back (-90 = lying on the back)
  * lean  torso relative to the body frame        neck  head relative to the torso
  * l_hip/r_hip  thigh vs body-frame down (+ = knee forward)    l_knee/r_knee  knee flex (>= 0)
  * l_ankle/r_ankle  + = toes pointing down (tiptoe)
  * l_sh/r_sh  upper arm vs torso-down (+ = forward)             l_el/r_el  elbow flex (>= 0)
  "l" is the FAR side (drawn behind the body), "r" the NEAR side (drawn in front).

A pose is a plain dict of those channels plus "x", "y" (pelvis, world) and "f" (facing). Poses blend channel by
channel, so any two actions crossfade without pops.
"""
import math
import sys

import cairo

from .core import D2R, clamp, lerp, mixc, angle_lerp

CHANNELS = ("rot", "lean", "neck", "l_hip", "r_hip", "l_knee", "r_knee", "l_ankle", "r_ankle",
            "l_sh", "r_sh", "l_el", "r_el")
ANGLE_CH = set(CHANNELS)


def P(**kw):
    """a pose with neutral standing defaults"""
    p = dict(rot=0.0, lean=2.0, neck=4.0, l_hip=-3.0, r_hip=4.0, l_knee=4.0, r_knee=3.0, l_ankle=0.0, r_ankle=0.0,
             l_sh=-6.0, r_sh=8.0, l_el=14.0, r_el=10.0)
    p.update(kw)
    return p


def mix(a, b, u):
    out = dict(a)
    for k, vb in b.items():
        va = a.get(k, vb)
        if isinstance(vb, (int, float)) and isinstance(va, (int, float)) and k not in ("f",):
            out[k] = angle_lerp(va, vb, u) if k in ANGLE_CH else va + (vb - va) * u
        elif u >= 0.5:
            out[k] = vb
    return out


def add(base, delta, k=1.0):
    out = dict(base)
    for n, v in delta.items():
        if isinstance(v, (int, float)):
            out[n] = out.get(n, 0.0) + v * k
    return out


# ------------------------------------------------------------------ body
class Body:
    """proportions of one character; h = standing height in world px (feet to top of head)."""

    KINDS = {
        #         head  neck torso thigh shin  foot  uarm farm  limb  torso_w
        "adult": (0.125, 0.020, 0.275, 0.225, 0.220, 0.052, 0.170, 0.160, 0.074, 0.100),
        "old":   (0.125, 0.016, 0.270, 0.220, 0.215, 0.054, 0.168, 0.158, 0.076, 0.112),
        "kid":   (0.165, 0.014, 0.245, 0.200, 0.195, 0.052, 0.150, 0.140, 0.078, 0.100),
        "woman": (0.122, 0.022, 0.275, 0.228, 0.222, 0.048, 0.168, 0.158, 0.066, 0.090),
    }

    def __init__(self, h=320.0, kind="adult"):
        k = self.KINDS.get(kind, self.KINDS["adult"])
        self.h, self.kind = float(h), kind
        (hr, nk, to, th, sh, ft, ua, fa, lw, tw) = k
        self.head_r = hr * h * 0.5 * 1.62       # head is drawn a bit big: reads well at phone size
        self.neck = nk * h
        self.torso = to * h
        self.thigh = th * h
        self.shin = sh * h
        self.foot = ft * h
        self.uarm = ua * h
        self.farm = fa * h
        self.limb_w = lw * h
        self.torso_w = tw * h
        self.ankle_h = self.limb_w * 0.45        # the ankle sits this far above the floor
        self.leg = self.thigh + self.shin

    def stand_y(self, ground):
        """pelvis height when standing straight on the ground"""
        return ground - self.ankle_h - self.leg * 0.985


# ------------------------------------------------------------------ kinematics
def dir_up(a, f):
    r = a * D2R
    return f * math.sin(r), -math.cos(r)


def dir_down(a, f):
    r = a * D2R
    return f * math.sin(r), math.cos(r)


def fk(body, p):
    """joint positions (world) of a pose"""
    f = p.get("f", 1)
    x, y = p.get("x", 0.0), p.get("y", 0.0)
    rot = p["rot"]
    ta = rot + p["lean"]
    ux, uy = dir_up(ta, f)
    J = {"pelvis": (x, y)}
    cx, cy = x + ux * body.torso, y + uy * body.torso
    J["chest"] = (cx, cy)
    ha = ta + p["neck"]
    hx, hy = dir_up(ha, f)
    J["neck"] = (cx + ux * body.neck, cy + uy * body.neck)
    J["head"] = (cx + ux * body.neck + hx * body.head_r * 0.92, cy + uy * body.neck + hy * body.head_r * 0.92)
    J["head_a"] = ha
    sx, sy = cx - ux * body.torso * 0.10, cy - uy * body.torso * 0.10
    J["shoulder"] = (sx, sy)
    for s in ("l", "r"):
        a_ua = p[s + "_sh"] - ta
        ex, ey = dir_down(a_ua, f)
        E = (sx + ex * body.uarm, sy + ey * body.uarm)
        a_fa = a_ua + p[s + "_el"]
        hx2, hy2 = dir_down(a_fa, f)
        J[s + "_elbow"] = E
        J[s + "_hand"] = (E[0] + hx2 * body.farm, E[1] + hy2 * body.farm)
        J[s + "_fa"] = a_fa
        a_th = p[s + "_hip"] - rot
        kx, ky = dir_down(a_th, f)
        K = (x + kx * body.thigh, y + ky * body.thigh)
        a_sh = a_th - p[s + "_knee"]
        ax, ay = dir_down(a_sh, f)
        A = (K[0] + ax * body.shin, K[1] + ay * body.shin)
        a_ft = a_sh + 90 - p[s + "_ankle"]
        tx, ty = dir_down(a_ft, f)
        J[s + "_knee"] = K
        J[s + "_ankle"] = A
        J[s + "_toe"] = (A[0] + tx * body.foot, A[1] + ty * body.foot)
    return J


def _down_angle(dx, dy, f):
    """inverse of dir_down"""
    return math.degrees(math.atan2(dx * f, dy))


def ik2(root, target, a, b, pole):
    """2-bone IK: returns the middle joint. pole = direction the middle joint should bulge towards."""
    rx, ry = root
    tx, ty = target
    dx, dy = tx - rx, ty - ry
    d = math.hypot(dx, dy)
    d = clamp(d, abs(a - b) + 1e-3, a + b - 1e-3)
    if d < 1e-6:
        return (rx + pole[0] * a, ry + pole[1] * a)
    nx, ny = dx / max(1e-9, math.hypot(dx, dy)), dy / max(1e-9, math.hypot(dx, dy))
    ca = clamp((a * a + d * d - b * b) / (2 * a * d), -1.0, 1.0)
    al = math.acos(ca)
    best = None
    for sgn in (1, -1):
        c, s = math.cos(sgn * al), math.sin(sgn * al)
        mx, my = nx * c - ny * s, nx * s + ny * c
        m = (rx + mx * a, ry + my * a)
        score = (m[0] - rx) * pole[0] + (m[1] - ry) * pole[1]
        if best is None or score > best[0]:
            best = (score, m)
    return best[1]


def solve_leg(body, p, side, ankle, foot_abs=None, pole=None):
    """set the leg channels so the ankle reaches `ankle` (knee bends forward). foot_abs: down-based foot angle.
    pole: (x, y) direction the knee should point to (default forward, a little down)"""
    f = p.get("f", 1)
    hip = (p["x"], p["y"])
    rot = p["rot"]
    if pole is None:
        pole = dir_down(90 - rot, f)                  # knees point forward
        pole = (pole[0] * 1.0, pole[1] * 1.0 + 0.15)
    K = ik2(hip, ankle, body.thigh, body.shin, pole)
    a_th = _down_angle(K[0] - hip[0], K[1] - hip[1], f)
    # the real ankle after clamping (target may be out of reach)
    d = math.hypot(ankle[0] - K[0], ankle[1] - K[1])
    a_sh = _down_angle(ankle[0] - K[0], ankle[1] - K[1], f) if d > 1e-6 else a_th
    p[side + "_hip"] = a_th + rot
    p[side + "_knee"] = (a_th - a_sh)
    if foot_abs is not None:
        p[side + "_ankle"] = a_sh + 90 - foot_abs
    return p


def near_angle(a, ref):
    """a + k*360 closest to ref (so lerping between joint angles never takes the long way round)"""
    return ref + ((a - ref + 180.0) % 360.0) - 180.0


def solve_arm(body, p, side, hand, pole_back=True, pole=None):
    """set the arm channels so the hand reaches `hand`. The elbow bulges towards `pole` (degrees, measured like
    dir_down: 0 = straight down, +90 = forward, -90 = back); default back/down. Hand-to-face moves want pole ~15."""
    f = p.get("f", 1)
    J = fk(body, p)
    S = J["shoulder"]
    ta = p["rot"] + p["lean"]
    if pole is None:
        pole = -70.0 if pole_back else 100.0
    bx, by = dir_down(pole, f)
    E = ik2(S, hand, body.uarm, body.farm, (bx, by))
    a_ua = _down_angle(E[0] - S[0], E[1] - S[1], f)
    a_fa = _down_angle(hand[0] - E[0], hand[1] - E[1], f)
    p[side + "_sh"] = near_angle(a_ua + ta, p.get(side + "_sh", 0.0))
    el = (a_fa - a_ua + 180) % 360 - 180
    p[side + "_el"] = el
    return p


def ground_pose(body, p, ground, feet=("l", "r")):
    """move the pelvis up/down so the lowest foot rests on the ground"""
    J = fk(body, p)
    low = max(max(J[s + "_ankle"][1] + body.ankle_h, J[s + "_toe"][1] + body.ankle_h * 0.6) for s in feet)
    p = dict(p)
    p["y"] = p["y"] + (ground - low)
    return p


def lowest_point(body, p):
    J = fk(body, p)
    pts = [J["head"][1] + body.head_r, J["pelvis"][1] + body.torso_w * 0.5]
    for s in ("l", "r"):
        pts += [J[s + "_ankle"][1] + body.ankle_h, J[s + "_toe"][1] + body.ankle_h * 0.6,
                J[s + "_knee"][1] + body.limb_w * 0.5, J[s + "_hand"][1] + body.limb_w * 0.5,
                J[s + "_elbow"][1] + body.limb_w * 0.5]
    return max(pts)


# ------------------------------------------------------------------ looks
class Look:
    """how a character is painted"""

    def __init__(self, style="pure", fill=(0.95, 0.95, 0.93), line=(0.10, 0.10, 0.12), far=0.80, glow=0.0,
                 glow_col=(1.0, 0.82, 0.45), cap=False, beard=False, cane=False, suit=None, hair=None,
                 skirt=False, hat=None, shades=False, rim=None, face=None, scale_line=1.0, tie=None, edge=None):
        self.outfit = None        # an atelier.Outfit = painted with a body, clothes and light (anim/atelier.py)
        self.style, self.fill, self.line, self.far = style, fill, line, far
        self.glow, self.glow_col = glow, glow_col
        self.cap, self.beard, self.cane, self.suit = cap, beard, cane, suit
        self.hair, self.skirt, self.hat, self.shades = hair, skirt, hat, shades
        self.rim, self.face, self.scale_line, self.tie = rim, face, scale_line, tie
        self.edge = edge or ((0.58, 0.55, 0.52) if suit else line)

    def copy(self, **kw):
        n = Look()
        n.__dict__.update(self.__dict__)
        n.__dict__.update(kw)
        return n


# old money mafia (owner 2026-12-21, from our profile picture): a near-black chalk-stripe three-piece, crisp white
# shirt, black silk tie, gold cufflinks, black tweed flat cap; a warm bronze edge reads like the lamp's rim light
SUIT = (0.078, 0.066, 0.068)
SUIT_EDGE = (0.50, 0.36, 0.23)
GOLD = (1.0, 0.80, 0.38)
TIE = (0.040, 0.036, 0.040)       # black silk tie
LOOKS = {
    # white hero with a dark outline (the look of the reference films, our own drawing)
    "hero": Look("pure"),
    # people in the background: grey, a bit transparent-looking
    "extra": Look("pure", fill=(0.42, 0.42, 0.45), line=(0.07, 0.07, 0.08), far=0.85),
    "dim": Look("pure", fill=(0.27, 0.27, 0.30), line=(0.05, 0.05, 0.06), far=0.85),
    # thin line art (arc_success-like explainer look)
    "line": Look("line", fill=(0.96, 0.96, 0.95), line=(0.96, 0.96, 0.95)),
    # black silhouette with a warm rim (against sunsets)
    "silhouette": Look("sil", fill=(0.02, 0.02, 0.03), line=(0.02, 0.02, 0.03), rim=(1.0, 0.72, 0.42)),
    # young Grandpa: the white hero + his flat cap (the cap is how you know him at every age)
    "young_grandpa": Look("pure", cap=True),
    # Grandpa now (owner 2026-12-14): rich, cool, wise boss - dark suit, flat cap, white beard, gold, cigar
    # owner 2026-12-14: sunglasses (black frame) + expensive gold watch; a gentleman in a three-piece pinstripe suit;
    # his walking cane always in hand ("legyen a papa kezében a sétabotja, mert nem tűnik nagypapának")
    "grandpa": Look("pure", fill=(0.95, 0.94, 0.92), cap=True, beard=True, suit=SUIT, edge=SUIT_EDGE, tie=TIE, shades=True, cane=True),
    "grandpa_cane": Look("pure", fill=(0.95, 0.94, 0.92), cap=True, beard=True, suit=SUIT, edge=SUIT_EDGE, tie=TIE, shades=True,
                         cane=True),
    # both hands busy (e.g. lifting, climbing): no cane
    "grandpa_free": Look("pure", fill=(0.95, 0.94, 0.92), cap=True, beard=True, suit=SUIT, edge=SUIT_EDGE, tie=TIE, shades=True),
    # the same boss without the glasses (a tender moment)
    "grandpa_bare": Look("pure", fill=(0.95, 0.94, 0.92), cap=True, beard=True, suit=SUIT, edge=SUIT_EDGE, tie=TIE, cane=True),
    "kid": Look("pure", fill=(0.96, 0.96, 0.95)),
    "woman": Look("pure", hair="bun"),
    # a little girl you know again in every shot: brown pigtails under a red knitted hat with a white pompom
    "girl": Look("pure", fill=(0.96, 0.96, 0.95), hair="pigtails", hat="bobble"),
}


# ------------------------------------------------------------------ drawing
def _poly(ctx, pts):
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)


def _seg(ctx, pts, w, fill, line, lw):
    """one limb: dark outline stroke, then the fill stroke (rounded ends and joints)"""
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if lw > 0:
        _poly(ctx, pts)
        ctx.set_source_rgb(*line)
        ctx.set_line_width(w + 2 * lw)
        ctx.stroke()
    _poly(ctx, pts)
    ctx.set_source_rgb(*fill)
    ctx.set_line_width(w)
    ctx.stroke()


def _shade(c, k):
    return tuple(v * k for v in c)


def draw(ctx, body, p, look=None, glow=None, alpha=1.0, props=None, extra=None):
    """paint the character. glow: optional Glow buffer context to add an emissive halo (look.glow > 0).
    props: dict of hand props {"r": "cigar", "l": "glass"} etc. extra: dict passed to accessory painters."""
    look = look or LOOKS["hero"]
    props = props or {}
    extra = extra or {}
    J = fk(body, p)
    f = p.get("f", 1)
    if look.outfit is not None and look.style == "pure":
        from . import atelier
        atelier.draw(ctx, body, p, J, look, glow, props, extra, sys.modules[__name__])
        if glow is not None and look.glow > 0:
            _halo(glow, body, J, look)
        return J
    if alpha < 1.0:
        ctx.push_group()
    lw = max(1.2, body.limb_w * 0.17 * look.scale_line)
    w = body.limb_w
    tw = body.torso_w
    fill, line = look.fill, look.line
    if look.style == "line":
        w = tw = max(3.0, body.h * 0.017)
        lw = 0.0
    if look.style == "sil":
        lw = 0.0
    farf = _shade(fill, look.far)
    suit = look.suit
    suit_far = _shade(suit, 0.75) if suit else None
    limb_fill = suit or fill
    limb_far = suit_far or farf
    # skin / shoes for suited people
    shoe = (0.06, 0.06, 0.07)

    edge = look.edge
    elw = lw * (0.75 if suit else 1.0)

    def leg(s, col):
        pts = [J["pelvis"], J[s + "_knee"], J[s + "_ankle"]]
        _seg(ctx, pts, w * (1.06 if suit else 1.0), col, edge, elw)
        _seg(ctx, [J[s + "_ankle"], J[s + "_toe"]], w * 0.80, shoe if suit else col, edge if suit else line, elw)

    def arm(s, col, hand_col):
        pts = [J["shoulder"], J[s + "_elbow"], J[s + "_hand"]]
        _seg(ctx, pts, w * (1.04 if suit else 1.0), col, edge, elw)
        if suit or hand_col != col:
            hx, hy = J[s + "_hand"]
            ctx.arc(hx, hy, w * 0.52 + lw, 0, 2 * math.pi); ctx.set_source_rgb(*line); ctx.fill()
            ctx.arc(hx, hy, w * 0.52, 0, 2 * math.pi); ctx.set_source_rgb(*hand_col); ctx.fill()

    # far side
    _prop(ctx, glow, body, J, f, props.get("l"), "l", behind=True, extra=extra)
    arm("l", limb_far, farf)
    leg("l", limb_far)
    seated = (max(J["l_ankle"][1], J["r_ankle"][1]) - J["pelvis"][1]) < body.h * 0.36
    if look.cane and not seated:
        _cane(ctx, glow, body, J, f, extra)
    # torso
    _seg(ctx, [J["pelvis"], J["chest"]], tw, limb_fill, edge, elw)
    if suit:
        _suit_details(ctx, glow, body, J, p, f, look)
    # head
    hx, hy = J["head"]
    r = body.head_r
    if look.style == "line":
        ctx.arc(hx, hy, r * 0.82, 0, 2 * math.pi); ctx.set_source_rgb(*fill); ctx.fill()
    else:
        _seg(ctx, [J["neck"], (J["neck"][0] * 0.5 + hx * 0.5, J["neck"][1] * 0.5 + hy * 0.5)], w * 0.8, fill, line, lw)
        ctx.arc(hx, hy, r + lw, 0, 2 * math.pi); ctx.set_source_rgb(*line); ctx.fill()
        ctx.arc(hx, hy, r, 0, 2 * math.pi); ctx.set_source_rgb(*fill); ctx.fill()
    faced = look.style == "pure" and look.face is not False
    if faced:
        _ear_nose(ctx, body, J, f, look, lw)
    if look.hair:
        _hair(ctx, body, J, f, look)
    if look.beard:
        _beard(ctx, body, J, f, look, lw)
    if faced:
        if isinstance(look.face, str) and "face" not in extra:
            extra = dict(extra, face=expression(look.face))
        _face2(ctx, body, J, f, look, extra, lw)
    if look.cap:
        _cap(ctx, body, J, f, look, lw)
    if look.hat:
        _hat(ctx, body, J, f, look.hat, lw)
    if look.shades:
        _shades(ctx, glow, body, J, f)
    # near side
    leg("r", limb_fill)
    if look.cane and seated:            # seated: the cane is planted in front of his shins, far hand on the knob
        _cane(ctx, glow, body, J, f, dict(extra, cane_front=True))
    hook = extra.get("before_near_arm")
    if hook:
        hook(ctx)
    arm("r", limb_fill, fill)
    if suit and look.style != "line":
        _bling(ctx, glow, body, J, w)
    _prop(ctx, glow, body, J, f, props.get("r"), "r", behind=False, extra=extra)
    if look.style == "sil" and look.rim:
        _rim(ctx, body, J, f, look)
    if alpha < 1.0:
        ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)
    if glow is not None and look.glow > 0:
        _halo(glow, body, J, look)
    return J


def _bling(ctx, glow, body, J, w):
    """the boss details on the near arm: a white shirt cuff, a big gold watch (bezel, champagne dial, linked
    bracelet, a glint that flashes when the wrist turns to the light) and a gold ring"""
    ex, ey = J["r_elbow"]
    hx, hy = J["r_hand"]
    dx, dy = hx - ex, hy - ey
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    # cuff
    cx, cy = hx - ux * w * 0.75, hy - uy * w * 0.75
    hw = w * 0.56
    ctx.move_to(cx + nx * hw - ux * w * 0.12, cy + ny * hw - uy * w * 0.12)
    ctx.line_to(cx - nx * hw - ux * w * 0.12, cy - ny * hw - uy * w * 0.12)
    ctx.line_to(cx - nx * hw + ux * w * 0.14, cy - ny * hw + uy * w * 0.14)
    ctx.line_to(cx + nx * hw + ux * w * 0.14, cy + ny * hw + uy * w * 0.14)
    ctx.close_path(); ctx.set_source_rgb(0.93, 0.91, 0.86); ctx.fill()
    # gold cufflink with a dark onyx stone on the cuff
    lx, ly = cx + nx * w * 0.18 + ux * w * 0.02, cy + ny * w * 0.18 + uy * w * 0.02
    ctx.arc(lx, ly, w * 0.17, 0, 2 * math.pi); ctx.set_source_rgb(*GOLD); ctx.fill()
    ctx.arc(lx, ly, w * 0.10, 0, 2 * math.pi); ctx.set_source_rgb(0.05, 0.04, 0.05); ctx.fill()
    # bracelet: a wide gold band across the wrist with link lines
    wx, wy = hx - ux * w * 1.12, hy - uy * w * 1.12
    hw = w * 0.60
    bw = w * 0.46
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    ctx.move_to(wx + nx * hw, wy + ny * hw); ctx.line_to(wx - nx * hw, wy - ny * hw)
    ctx.set_source_rgb(0.55, 0.38, 0.12); ctx.set_line_width(bw + max(1.5, w * 0.08)); ctx.stroke()
    ctx.move_to(wx + nx * hw, wy + ny * hw); ctx.line_to(wx - nx * hw, wy - ny * hw)
    ctx.set_source_rgb(*GOLD); ctx.set_line_width(bw); ctx.stroke()
    for k in (-0.66, -0.22, 0.22, 0.66):                      # links
        px, py = wx + nx * hw * k, wy + ny * hw * k
        ctx.move_to(px - ux * bw * 0.5, py - uy * bw * 0.5); ctx.line_to(px + ux * bw * 0.5, py + uy * bw * 0.5)
        ctx.set_source_rgba(0.62, 0.44, 0.14, 0.9); ctx.set_line_width(max(1.0, w * 0.05)); ctx.stroke()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    # the case sits on the outside of the wrist: gold bezel, champagne dial, two hands
    fx_, fy_ = wx + nx * w * 0.30, wy + ny * w * 0.30
    R = w * 0.40
    ctx.arc(fx_, fy_, R + max(1.5, w * 0.07), 0, 2 * math.pi); ctx.set_source_rgb(0.45, 0.30, 0.08); ctx.fill()
    ctx.arc(fx_, fy_, R, 0, 2 * math.pi)
    g = cairo.RadialGradient(fx_ - R * 0.3, fy_ - R * 0.3, R * 0.1, fx_, fy_, R)
    g.add_color_stop_rgb(0, 1.0, 0.93, 0.62); g.add_color_stop_rgb(1, 0.86, 0.62, 0.22)
    ctx.set_source(g); ctx.fill()
    ctx.arc(fx_, fy_, R * 0.66, 0, 2 * math.pi); ctx.set_source_rgb(0.97, 0.90, 0.72); ctx.fill()   # dial
    for k in range(12):                                         # hour marks
        a = k * math.pi / 6
        ctx.arc(fx_ + math.cos(a) * R * 0.52, fy_ + math.sin(a) * R * 0.52, max(0.6, R * 0.05), 0, 2 * math.pi)
        ctx.set_source_rgb(0.55, 0.40, 0.14); ctx.fill()
    ctx.move_to(fx_, fy_); ctx.line_to(fx_ + R * 0.42, fy_ - R * 0.12)
    ctx.move_to(fx_, fy_); ctx.line_to(fx_ - R * 0.10, fy_ - R * 0.50)
    ctx.set_source_rgb(0.20, 0.16, 0.10); ctx.set_line_width(max(1.0, R * 0.09)); ctx.stroke()
    # glint: strongest when the forearm points to the upper right light (it flashes as he gestures)
    light = max(0.0, ux * 0.55 - uy * 0.83)
    glint = 0.25 + 0.75 * light ** 3
    ctx.move_to(fx_ - R * 0.45, fy_ - R * 0.05); ctx.line_to(fx_ - R * 0.05, fy_ - R * 0.45)
    ctx.set_source_rgba(1, 1, 1, 0.55 + 0.4 * glint); ctx.set_line_width(max(1.0, R * 0.12)); ctx.stroke()
    # ring
    rx, ry = hx + ux * w * 0.25 + nx * w * 0.2, hy + uy * w * 0.25 + ny * w * 0.2
    ctx.arc(rx, ry, w * 0.18, 0, 2 * math.pi); ctx.set_source_rgb(*GOLD); ctx.fill()
    ctx.arc(rx - w * 0.05, ry - w * 0.05, w * 0.06, 0, 2 * math.pi); ctx.set_source_rgb(1, 0.97, 0.85); ctx.fill()
    if glow is not None:
        glow.arc(fx_, fy_, R * 1.15, 0, 2 * math.pi)
        glow.set_source_rgba(1.0, 0.80, 0.40, 0.08 + 0.17 * glint); glow.fill()
        if glint > 0.75:                                        # a small star flash on the bezel
            k = (glint - 0.75) / 0.25
            sx, sy = fx_ - R * 0.35, fy_ - R * 0.35
            for (ax, ay) in ((1, 0), (0, 1)):
                glow.move_to(sx - ax * R * 1.4 * k, sy - ay * R * 1.4 * k)
                glow.line_to(sx + ax * R * 1.4 * k, sy + ay * R * 1.4 * k)
            glow.set_source_rgba(1, 0.95, 0.8, 0.55 * k); glow.set_line_width(max(1.0, R * 0.10)); glow.stroke()


def _halo(g, body, J, look):
    """emissive copy of the figure for the bloom pass"""
    c = look.glow_col
    g.set_line_cap(cairo.LINE_CAP_ROUND); g.set_line_join(cairo.LINE_JOIN_ROUND)
    for s in ("l", "r"):
        _poly(g, [J["pelvis"], J[s + "_knee"], J[s + "_ankle"]])
        _poly(g, [J["shoulder"], J[s + "_elbow"], J[s + "_hand"]])
    _poly(g, [J["pelvis"], J["chest"]])
    g.set_source_rgba(c[0], c[1], c[2], look.glow)
    g.set_line_width(body.limb_w * 1.6)
    g.stroke()
    g.arc(J["head"][0], J["head"][1], body.head_r * 1.15, 0, 2 * math.pi)
    g.fill()


def _rim(ctx, body, J, f, look):
    ctx.set_source_rgba(*look.rim, 0.85)
    ctx.set_line_width(max(1.5, body.limb_w * 0.12))
    hx, hy = J["head"]
    ctx.arc(hx, hy, body.head_r * 0.98, -math.pi * 0.85 if f > 0 else -math.pi * 0.6, -math.pi * 0.35 if f > 0 else -math.pi * 0.1)
    ctx.stroke()


def _cap(ctx, body, J, f, look, lw):
    """flat cap: rounded crown over the top of the head and a short brim towards the face"""
    hx, hy = J["head"]
    r = body.head_r
    a = J["head_a"] * D2R
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(a * f)
    ctx.scale(f, 1)
    col = (0.085, 0.078, 0.082)     # black tweed (owner 2026-12-21: like the profile picture)
    hi = (0.36, 0.30, 0.26)
    ctx.new_path()
    ctx.move_to(-r * 1.04, -r * 0.18)
    ctx.curve_to(-r * 1.10, -r * 0.95, r * 0.25, -r * 1.32, r * 0.86, -r * 0.62)
    ctx.curve_to(r * 1.20, -r * 0.46, r * 1.42, -r * 0.30, r * 1.50, -r * 0.20)   # brim
    ctx.curve_to(r * 1.38, -r * 0.08, r * 0.95, -r * 0.10, r * 0.55, -r * 0.14)
    ctx.curve_to(r * 0.0, -r * 0.20, -r * 0.6, -r * 0.08, -r * 1.04, -r * 0.18)
    ctx.close_path()
    path = ctx.copy_path()
    ctx.set_source_rgb(*look.line); ctx.set_line_width(lw * 2); ctx.stroke_preserve()
    ctx.set_source_rgb(*col); ctx.fill()
    # herringbone tweed + stitched highlight
    ctx.append_path(path); ctx.clip()
    step = max(2.5, r * 0.13)
    k = -r * 1.6
    while k < r * 1.6:
        zig = 1 if int(k / step) % 2 else -1
        ctx.move_to(k, -r * 1.4); ctx.line_to(k + zig * r * 0.12, -r * 1.2)
        for j in range(1, 12):
            ctx.line_to(k + (zig if j % 2 == 0 else -zig) * r * 0.12 * 0 + zig * r * 0.12 * (j % 2), -r * 1.4 + j * r * 0.12)
        k += step
    ctx.set_source_rgba(0.55, 0.48, 0.42, 0.08); ctx.set_line_width(max(0.7, r * 0.03)); ctx.stroke()
    ctx.move_to(-r * 0.9, -r * 0.62); ctx.curve_to(-r * 0.2, -r * 1.12, r * 0.5, -r * 0.95, r * 0.95, -r * 0.55)
    ctx.set_source_rgba(*hi, 0.9); ctx.set_line_width(r * 0.12); ctx.stroke()
    ctx.restore()


def _beard(ctx, body, J, f, look, lw):
    """short full white beard on the lower front of the head"""
    hx, hy = J["head"]
    r = body.head_r
    a = J["head_a"] * D2R
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(a * f)
    ctx.scale(f, 1)
    ctx.new_path()
    ctx.move_to(-r * 0.10, r * 0.22)
    ctx.curve_to(-r * 0.12, r * 0.70, r * 0.18, r * 1.22, r * 0.58, r * 1.12)
    ctx.curve_to(r * 0.92, r * 1.02, r * 1.08, r * 0.62, r * 1.00, r * 0.30)
    ctx.curve_to(r * 0.80, r * 0.42, r * 0.55, r * 0.46, r * 0.40, r * 0.40)
    ctx.curve_to(r * 0.20, r * 0.34, r * 0.05, r * 0.26, -r * 0.10, r * 0.22)
    ctx.close_path()
    ctx.set_source_rgb(*look.line); ctx.set_line_width(lw * 2); ctx.stroke_preserve()
    ctx.set_source_rgb(0.86, 0.86, 0.88); ctx.fill()
    # moustache
    ctx.move_to(r * 0.55, r * 0.34)
    ctx.curve_to(r * 0.75, r * 0.22, r * 0.98, r * 0.26, r * 1.02, r * 0.42)
    ctx.set_source_rgb(0.70, 0.70, 0.73); ctx.set_line_width(r * 0.16); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    ctx.restore()


def _shades(ctx, glow, body, J, f):
    """boss sunglasses in profile: dark gradient lens in a thick black frame (owner 2026-12-14: "fekete tokkal"),
    black temple to the ear, a glint"""
    hx, hy = J["head"]
    r = body.head_r
    a = J["head_a"] * D2R
    ctx.save()
    ctx.translate(hx, hy); ctx.rotate(a * f); ctx.scale(f, 1)
    frame = (0.03, 0.03, 0.035)
    # temple arm back to the ear (under the cap edge)
    ctx.move_to(r * 0.40, -r * 0.10); ctx.line_to(-r * 0.42, -r * 0.16)
    ctx.set_source_rgb(*frame); ctx.set_line_width(r * 0.10); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    # lens
    ctx.new_path()
    ctx.move_to(r * 0.36, -r * 0.17)
    ctx.line_to(r * 1.07, -r * 0.19)
    ctx.curve_to(r * 1.10, -r * 0.05, r * 1.07, r * 0.10, r * 0.98, r * 0.17)
    ctx.curve_to(r * 0.80, r * 0.27, r * 0.52, r * 0.24, r * 0.42, r * 0.10)
    ctx.curve_to(r * 0.37, r * 0.02, r * 0.35, -r * 0.08, r * 0.36, -r * 0.17)
    ctx.close_path()
    lens = ctx.copy_path()
    g = cairo.LinearGradient(0, -r * 0.2, 0, r * 0.26)
    g.add_color_stop_rgb(0, 0.02, 0.02, 0.03); g.add_color_stop_rgb(1, 0.20, 0.16, 0.22)
    ctx.set_source(g); ctx.fill()
    ctx.append_path(lens)
    ctx.set_source_rgb(*frame); ctx.set_line_width(r * 0.09); ctx.stroke()
    # thick black brow bar with a faint sheen
    ctx.move_to(r * 0.33, -r * 0.18); ctx.line_to(r * 1.10, -r * 0.20)
    ctx.set_source_rgb(*frame); ctx.set_line_width(r * 0.13); ctx.stroke()
    ctx.move_to(r * 0.42, -r * 0.215); ctx.line_to(r * 0.95, -r * 0.23)
    ctx.set_source_rgba(1, 1, 1, 0.22); ctx.set_line_width(r * 0.025); ctx.stroke()
    # glint
    ctx.move_to(r * 0.56, r * 0.12); ctx.line_to(r * 0.80, -r * 0.10)
    ctx.set_source_rgba(1, 1, 1, 0.60); ctx.set_line_width(r * 0.07); ctx.stroke()
    ctx.move_to(r * 0.74, r * 0.14); ctx.line_to(r * 0.86, r * 0.03)
    ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(r * 0.04); ctx.stroke()
    ctx.restore()


def _hair(ctx, body, J, f, look):
    hx, hy = J["head"]
    r = body.head_r
    a = J["head_a"] * D2R
    ctx.save()
    ctx.translate(hx, hy); ctx.rotate(a * f); ctx.scale(f, 1)
    col = (0.20, 0.17, 0.16)
    if look.hair == "bun":
        ctx.arc(-r * 0.75, -r * 0.62, r * 0.42, 0, 2 * math.pi); ctx.set_source_rgb(*col); ctx.fill()
    if look.hair == "pigtails":
        ctx.set_source_rgb(0.36, 0.22, 0.15)
        ctx.move_to(-r * 0.62, r * 0.10); ctx.curve_to(-r * 1.5, r * 0.15, -r * 1.75, r * 0.9, -r * 1.35, r * 1.45)
        ctx.curve_to(-r * 1.15, r * 1.0, -r * 0.95, r * 0.75, -r * 0.55, r * 0.65); ctx.close_path(); ctx.fill()
        ctx.arc(-r * 0.92, r * 0.34, r * 0.15, 0, 2 * math.pi); ctx.set_source_rgb(0.86, 0.14, 0.13); ctx.fill()
        ctx.restore()
        return
    ctx.arc(0, 0, r * 1.02, math.pi * 0.95, math.pi * 1.95)
    ctx.curve_to(r * 0.6, -r * 0.4, -r * 0.3, -r * 0.5, -r * 1.0, r * 0.3)
    ctx.close_path(); ctx.set_source_rgb(*col); ctx.fill()
    ctx.restore()


def _hat(ctx, body, J, f, kind, lw):
    hx, hy = J["head"]
    r = body.head_r
    a = J["head_a"] * D2R
    ctx.save()
    ctx.translate(hx, hy); ctx.rotate(a * f); ctx.scale(f, 1)
    if kind == "grad":
        ctx.move_to(-r * 1.4, -r * 0.95); ctx.line_to(0, -r * 1.35); ctx.line_to(r * 1.4, -r * 0.95); ctx.line_to(0, -r * 0.6)
        ctx.close_path(); ctx.set_source_rgb(0.05, 0.05, 0.06); ctx.fill_preserve()
        ctx.set_source_rgb(0.9, 0.9, 0.9); ctx.set_line_width(lw); ctx.stroke()
    elif kind == "hardhat":
        ctx.arc(0, -r * 0.25, r * 1.02, math.pi, 2 * math.pi); ctx.close_path()
        ctx.set_source_rgb(0.95, 0.70, 0.18); ctx.fill()
        ctx.rectangle(-r * 1.15, -r * 0.3, r * 2.5, r * 0.18); ctx.fill()
    elif kind == "bobble":
        line = (0.10, 0.10, 0.12)
        ctx.arc(-r * 0.12, -r * 1.42, r * 0.30, 0, 2 * math.pi)
        ctx.set_source_rgb(0.97, 0.96, 0.94); ctx.fill_preserve(); ctx.set_source_rgb(*line); ctx.set_line_width(lw); ctx.stroke()
        ctx.move_to(-r * 1.06, -r * 0.22); ctx.curve_to(-r * 1.0, -r * 1.05, -r * 0.45, -r * 1.28, -r * 0.05, -r * 1.24)
        ctx.curve_to(r * 0.55, -r * 1.2, r * 1.0, -r * 0.8, r * 1.03, -r * 0.34); ctx.close_path()
        ctx.set_source_rgb(0.86, 0.14, 0.13); ctx.fill_preserve(); ctx.set_source_rgb(*line); ctx.set_line_width(lw); ctx.stroke()
        for k in range(4):                                       # the knit
            kx = -r * 0.62 + k * r * 0.42
            ctx.move_to(kx, -r * 0.48); ctx.curve_to(kx + r * 0.02, -r * 0.8, kx * 0.6, -r * 1.0, kx * 0.45, -r * 1.12)
            ctx.set_source_rgba(0.45, 0.03, 0.04, 0.5); ctx.set_line_width(r * 0.05); ctx.stroke()
        rr(ctx, -r * 1.16, -r * 0.52, r * 2.28, r * 0.34, r * 0.16)
        ctx.set_source_rgb(0.97, 0.96, 0.94); ctx.fill_preserve(); ctx.set_source_rgb(*line); ctx.set_line_width(lw); ctx.stroke()
    ctx.restore()


def _face(ctx, body, J, f, kind, extra):
    hx, hy = J["head"]
    r = body.head_r
    a = J["head_a"] * D2R
    ctx.save()
    ctx.translate(hx, hy); ctx.rotate(a * f); ctx.scale(f, 1)
    blink = extra.get("blink", 0.0)
    ctx.set_source_rgb(0.08, 0.08, 0.10)
    for ex in (0.30, 0.66):
        ctx.save(); ctx.translate(r * ex, -r * 0.05); ctx.scale(1, max(0.12, 1 - blink))
        ctx.arc(0, 0, r * 0.085, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    ctx.set_line_width(r * 0.07); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if kind == "sad":
        ctx.move_to(r * 0.38, r * 0.45); ctx.curve_to(r * 0.5, r * 0.35, r * 0.65, r * 0.35, r * 0.75, r * 0.45)
    elif kind == "happy":
        ctx.move_to(r * 0.36, r * 0.30); ctx.curve_to(r * 0.48, r * 0.50, r * 0.66, r * 0.50, r * 0.78, r * 0.30)
    elif kind == "smirk":
        ctx.move_to(r * 0.40, r * 0.40); ctx.curve_to(r * 0.55, r * 0.42, r * 0.70, r * 0.36, r * 0.80, r * 0.26)
    else:
        ctx.move_to(r * 0.42, r * 0.40); ctx.line_to(r * 0.74, r * 0.40)
    ctx.stroke()
    ctx.restore()


# ------------------------------------------------------------------ faces (owner 2026-12-14: "mimikájuk még életszerűbb")
# A face is a few numbers, blended over time: brow (-1 lowered .. 1 raised), tilt (-1 sad/worried: the front end up ..
# 1 angry: the front end down), smile (-1 frown .. 1 smile), open (mouth 0..1), eye (lid opening, 1 = normal),
# teeth (0/1), asym (a smirk: only the back corner moves). Talking (lip-sync to the voice) and blinking come on top.
EXPRESSIONS = {
    "neutral":   dict(brow=0.0, tilt=0.0, smile=0.0, open=0.0, eye=1.0, teeth=0.0, asym=0.0),
    "smile":     dict(brow=0.15, tilt=0.0, smile=0.75, open=0.0, eye=0.9, teeth=0.0, asym=0.0),
    "grin":      dict(brow=0.2, tilt=0.0, smile=0.95, open=0.32, eye=0.8, teeth=1.0, asym=0.0),
    "laugh":     dict(brow=0.35, tilt=-0.2, smile=1.0, open=0.75, eye=0.45, teeth=1.0, asym=0.0),
    "smirk":     dict(brow=-0.1, tilt=0.2, smile=0.55, open=0.0, eye=0.8, teeth=0.0, asym=1.0),
    "cool":      dict(brow=-0.25, tilt=0.15, smile=0.25, open=0.0, eye=0.62, teeth=0.0, asym=0.6),
    "angry":     dict(brow=-0.9, tilt=1.0, smile=-0.45, open=0.0, eye=0.85, teeth=0.0, asym=0.0),
    "shout":     dict(brow=-0.9, tilt=1.0, smile=-0.3, open=0.85, eye=1.0, teeth=1.0, asym=0.0),
    "sad":       dict(brow=0.2, tilt=-1.0, smile=-0.65, open=0.0, eye=0.7, teeth=0.0, asym=0.0),
    "cry":       dict(brow=0.3, tilt=-1.0, smile=-0.8, open=0.25, eye=0.3, teeth=0.0, asym=0.0),
    "worried":   dict(brow=0.35, tilt=-0.7, smile=-0.25, open=0.0, eye=1.05, teeth=0.0, asym=0.0),
    "surprised": dict(brow=1.0, tilt=-0.2, smile=0.0, open=0.55, eye=1.3, teeth=0.0, asym=0.0),
    "scared":    dict(brow=0.8, tilt=-0.7, smile=-0.35, open=0.4, eye=1.35, teeth=1.0, asym=0.0),
    "focused":   dict(brow=-0.45, tilt=0.35, smile=0.0, open=0.0, eye=0.8, teeth=0.0, asym=0.0),
    "tired":     dict(brow=-0.1, tilt=-0.3, smile=-0.2, open=0.0, eye=0.42, teeth=0.0, asym=0.0),
    "proud":     dict(brow=0.25, tilt=0.0, smile=0.5, open=0.0, eye=0.75, teeth=0.0, asym=0.0),
    "bored":     dict(brow=-0.2, tilt=0.0, smile=-0.1, open=0.0, eye=0.55, teeth=0.0, asym=0.0),
    "hopeful":   dict(brow=0.45, tilt=-0.3, smile=0.35, open=0.0, eye=1.05, teeth=0.0, asym=0.0),
}
FACE_KEYS = ("brow", "tilt", "smile", "open", "eye", "teeth", "asym")


def expression(name_or_dict):
    if isinstance(name_or_dict, dict):
        d = dict(EXPRESSIONS["neutral"]); d.update(name_or_dict)
        return d
    return dict(EXPRESSIONS.get(name_or_dict or "neutral", EXPRESSIONS["neutral"]))


def _ear_nose(ctx, body, J, f, look, lw):
    """profile nose on the front of the head and an ear at the side: the head stops being a ball"""
    hx, hy = J["head"]
    r = body.head_r
    a = J["head_a"] * D2R
    ctx.save()
    ctx.translate(hx, hy); ctx.rotate(a * f); ctx.scale(f, 1)
    fill, line = look.fill, look.line
    # nose: outline first, then the head is filled again over its root so no seam shows, then the nose fill
    def nose():
        ctx.new_path()
        ctx.move_to(r * 0.90, -r * 0.16)
        ctx.curve_to(r * 1.04, -r * 0.04, r * 1.16, r * 0.10, r * 1.12, r * 0.17)
        ctx.curve_to(r * 1.08, r * 0.24, r * 0.98, r * 0.25, r * 0.90, r * 0.22)
        ctx.close_path()
    nose(); ctx.set_source_rgb(*line); ctx.set_line_width(lw * 2); ctx.stroke()
    ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.set_source_rgb(*fill); ctx.fill()
    nose(); ctx.set_source_rgb(*fill); ctx.fill()
    # ear: a small C at the back of the head (an outline only, so it never reads as an eye)
    ex, ey, er = -r * 0.16, r * 0.10, r * 0.15
    ctx.new_path()
    ctx.save(); ctx.translate(ex, ey); ctx.scale(0.75, 1.0)
    ctx.arc(0, 0, er, -math.pi * 0.55, math.pi * 0.55); ctx.restore()
    ctx.set_source_rgba(*line, 0.55); ctx.set_line_width(max(0.9, lw * 0.75)); ctx.stroke()
    ctx.restore()


def _face2(ctx, body, J, f, look, extra, lw):
    """eye, brow, mouth (smile, frown, smirk, open, teeth), the cheek fold; talking and blinking on top.
    Hidden parts are skipped: under sunglasses no eye, under a flat cap no brow."""
    hx, hy = J["head"]
    r = body.head_r
    a = J["head_a"] * D2R
    e = extra.get("face") or EXPRESSIONS["neutral"]
    blink = float(extra.get("blink", 0.0))
    talk = float(extra.get("talk", 0.0))
    ink = (0.09, 0.08, 0.10) if look.fill[0] > 0.6 else _shade(look.line, 0.6)
    ctx.save()
    ctx.translate(hx, hy); ctx.rotate(a * f); ctx.scale(f, 1)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    smile, op, asym = e["smile"], max(e["open"], talk), e["asym"]
    old = bool(look.beard)
    # cheek fold (age line / smile line): from beside the nose down towards the mouth corner
    if old or smile > 0.3:
        k = max(0.0, smile)
        ctx.move_to(r * 0.80, r * 0.12 - r * 0.05 * k)
        ctx.curve_to(r * 0.66, r * 0.22 - r * 0.05 * k, r * 0.60, r * 0.32, r * 0.62, r * 0.44 - r * 0.08 * k)
        ctx.set_source_rgba(*ink, 0.35 if old else 0.25 * k); ctx.set_line_width(max(0.8, r * 0.035)); ctx.stroke()
    # eye (not under sunglasses)
    if not look.shades:
        ex, ey = r * 0.56, -r * 0.03
        ek = float(extra.get("eye_k", 1.0))
        h = r * 0.115 * ek * max(0.0, e["eye"]) * (1 - clamp(blink))
        w = r * (0.10 if ek == 1.0 else 0.092) * min(1.2, ek) * (1 + 0.15 * max(0.0, e["eye"] - 1))
        if h > r * 0.012:
            ctx.save(); ctx.translate(ex, ey); ctx.scale(1.0, h / w)
            ctx.arc(0, 0, w, 0, 2 * math.pi); ctx.restore()
            ctx.set_source_rgb(*ink); ctx.fill()
            ctx.arc(ex + w * 0.35, ey - h * 0.35, max(0.6, r * 0.022), 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.85); ctx.fill()
        else:                                        # closed lid
            ctx.move_to(ex - w, ey); ctx.line_to(ex + w, ey + r * 0.01)
            ctx.set_source_rgb(*ink); ctx.set_line_width(max(0.8, r * 0.035)); ctx.stroke()
        if e["eye"] < 0.8:                           # heavy upper lid: cool, tired, laughing
            ctx.move_to(ex - w * 1.2, ey - h - r * 0.01); ctx.line_to(ex + w * 1.2, ey - h + r * 0.005)
            ctx.set_source_rgba(*ink, 0.9); ctx.set_line_width(max(0.8, r * 0.03)); ctx.stroke()
    # brow (not under a flat cap or hat brim)
    if not look.cap and not look.hat:
        by = -r * 0.24 - r * 0.09 * e["brow"]
        tilt = e["tilt"] * r * 0.08
        bx0, bx1 = r * 0.40, r * 0.74
        ctx.move_to(bx0, by - tilt * 0.6); ctx.line_to(bx1, by + tilt)
        col = (0.85, 0.85, 0.87) if old else ink
        if old:
            ctx.set_source_rgb(*look.line); ctx.set_line_width(r * 0.11); ctx.stroke()
            ctx.move_to(bx0, by - tilt * 0.6); ctx.line_to(bx1, by + tilt)
        ctx.set_source_rgb(*col); ctx.set_line_width(r * (0.085 if old else 0.08)); ctx.stroke()
    # mouth: corners at the back (x 0.60) and the front (x 0.90); lips open by `op`
    my = r * (0.50 if old else 0.42)
    bx, fx_ = r * 0.60, r * 0.90
    lift = -smile * r * 0.10
    bcy = my + lift * (1.0 + 0.6 * asym)              # the back corner carries the smile (and the smirk)
    fcy = my + lift * (0.35 * (1 - asym))
    if op > 0.04:
        gap = r * 0.20 * op
        ctx.move_to(bx, bcy)
        ctx.curve_to(r * 0.70, my - r * 0.02 + lift * 0.3, r * 0.82, my - r * 0.02, fx_, fcy)
        ctx.curve_to(r * 0.84, fcy + gap * 0.9, r * 0.70, my + gap + lift * 0.2, bx, bcy)
        ctx.close_path()
        ctx.set_source_rgb(0.24, 0.05, 0.07); ctx.fill_preserve()
        ctx.set_source_rgb(*ink); ctx.set_line_width(max(0.8, r * 0.035)); ctx.stroke()
        if e["teeth"] > 0.5 and op > 0.15:
            ctx.move_to(bx + r * 0.04, bcy + r * 0.015)
            ctx.line_to(fx_ - r * 0.04, fcy + r * 0.015)
            ctx.set_source_rgb(0.97, 0.96, 0.92); ctx.set_line_width(max(0.8, r * 0.05)); ctx.stroke()
    else:
        ctx.move_to(bx, bcy)
        ctx.curve_to(r * 0.70, my + lift * 0.35, r * 0.80, my + lift * 0.1, fx_, fcy)
        ctx.set_source_rgb(*ink); ctx.set_line_width(max(0.9, r * 0.055)); ctx.stroke()
    ctx.restore()


def _suit_details(ctx, glow, body, J, p, f, look):
    """a gentleman's three-piece suit on the torso: pinstripes, white shirt + collar, silk tie with a gold bar,
    satin peaked lapel, waistcoat with buttons and a gold pocket-watch chain, a white pocket square"""
    px, py = J["pelvis"]
    cx, cy = J["chest"]
    L = math.hypot(cx - px, cy - py) or 1.0
    ux, uy = (cx - px) / L, (cy - py) / L          # up the torso
    nx, ny = f * -uy, f * ux                       # towards the face side
    tw = body.torso_w * 0.5
    T = body.torso

    def at(up, side):
        return cx - ux * T * up + nx * tw * side, cy - uy * T * up + ny * tw * side

    # pinstripes, clipped to the torso stroke
    ctx.save()
    path_w = body.torso_w
    ctx.move_to(*at(-0.25, -1.0)); ctx.line_to(*at(-0.25, 1.0)); ctx.line_to(*at(1.25, 1.0)); ctx.line_to(*at(1.25, -1.0))
    ctx.close_path(); ctx.clip()
    for k in (-0.62, -0.22, 0.18, 0.58):
        a0, a1 = at(-0.2, k), at(1.2, k)
        ctx.move_to(*a0); ctx.line_to(*a1)
    ctx.set_source_rgba(0.82, 0.66, 0.50, 0.24); ctx.set_line_width(max(0.8, path_w * 0.022)); ctx.stroke()
    ctx.restore()
    # waistcoat: a charcoal panel down the front with three buttons
    ctx.move_to(*at(0.0, 0.18)); ctx.line_to(*at(0.0, 0.96)); ctx.line_to(*at(0.86, 0.90)); ctx.line_to(*at(0.92, 0.40))
    ctx.close_path(); ctx.set_source_rgb(0.115, 0.098, 0.10); ctx.fill()
    for k, up in enumerate((0.30, 0.50, 0.70)):
        bx, by = at(up, 0.80)
        ctx.arc(bx, by, max(1.2, tw * 0.055), 0, 2 * math.pi); ctx.set_source_rgb(*_shade(GOLD, 0.7)); ctx.fill()
    # pocket-watch chain from the middle button to the waistcoat pocket
    b0 = at(0.50, 0.80); b1 = at(0.62, 0.28)
    mx, my = (b0[0] + b1[0]) / 2 + ux * T * 0.06, (b0[1] + b1[1]) / 2 + uy * T * 0.06
    ctx.move_to(*b0); ctx.curve_to(mx, my, mx, my, *b1)
    ctx.set_source_rgb(*GOLD); ctx.set_line_width(max(1.0, tw * 0.045)); ctx.stroke()
    # white shirt V + collar points
    ctx.move_to(*at(-0.02, 0.10)); ctx.line_to(*at(-0.02, 0.98)); ctx.line_to(*at(0.34, 0.70)); ctx.close_path()
    ctx.set_source_rgb(0.95, 0.95, 0.94); ctx.fill()
    ctx.move_to(*at(-0.04, 0.40)); ctx.line_to(*at(0.10, 0.66)); ctx.line_to(*at(-0.04, 0.80)); ctx.close_path()
    ctx.set_source_rgb(1.0, 1.0, 1.0); ctx.fill()
    # silk tie: knot + blade, with a gold tie bar
    if look.tie:
        k0, k1 = at(0.02, 0.70), at(0.08, 0.72)
        ctx.move_to(*k0); ctx.line_to(*k1)
        ctx.set_source_rgb(*_shade(look.tie, 0.85)); ctx.set_line_width(tw * 0.22); ctx.stroke()
        ctx.move_to(*at(0.08, 0.68)); ctx.line_to(*at(0.06, 0.80)); ctx.line_to(*at(0.42, 0.80)); ctx.line_to(*at(0.48, 0.72))
        ctx.line_to(*at(0.42, 0.64)); ctx.close_path()
        ctx.set_source_rgb(*look.tie); ctx.fill()
        ctx.move_to(*at(0.12, 0.70)); ctx.line_to(*at(0.40, 0.72))
        ctx.set_source_rgba(1, 1, 1, 0.18); ctx.set_line_width(max(0.8, tw * 0.04)); ctx.stroke()
        ctx.move_to(*at(0.16, 0.74)); ctx.line_to(*at(0.40, 0.75))          # silk sheen down the blade
        ctx.set_source_rgba(1, 0.9, 0.75, 0.14); ctx.set_line_width(max(0.8, tw * 0.05)); ctx.stroke()
    # satin peaked lapel: a lighter band from the collar down to the waistcoat, with the notch
    ctx.move_to(*at(-0.06, 0.08)); ctx.line_to(*at(0.06, 0.30)); ctx.line_to(*at(-0.02, 0.36))   # peak
    ctx.line_to(*at(0.52, 0.52)); ctx.line_to(*at(0.56, 0.40)); ctx.line_to(*at(0.08, 0.14)); ctx.close_path()
    ctx.set_source_rgb(0.15, 0.13, 0.135); ctx.fill_preserve()
    ctx.set_source_rgba(*look.edge, 0.65); ctx.set_line_width(max(1.0, tw * 0.035)); ctx.stroke()
    # white pocket square (folded points) on the breast pocket
    qx, qy = at(0.30, -0.20)
    ctx.move_to(qx - nx * tw * 0.20, qy - ny * tw * 0.20)
    ctx.line_to(qx - nx * tw * 0.08 + ux * tw * 0.30, qy - ny * tw * 0.08 + uy * tw * 0.30)
    ctx.line_to(qx + nx * tw * 0.04 + ux * tw * 0.16, qy + ny * tw * 0.04 + uy * tw * 0.16)
    ctx.line_to(qx + nx * tw * 0.14 + ux * tw * 0.28, qy + ny * tw * 0.14 + uy * tw * 0.28)
    ctx.line_to(qx + nx * tw * 0.24, qy + ny * tw * 0.24)
    ctx.close_path(); ctx.set_source_rgb(0.97, 0.97, 0.96); ctx.fill()


def _cane(ctx, glow, body, J, f, extra):
    """gentleman's walking cane in the far hand: black lacquer, gold knob, gold ring; the tip rests on the ground
    if extra['ground'] is set"""
    hx, hy = J["l_hand"]
    g = extra.get("ground")
    if extra.get("cane_front"):
        kx = max(J["l_knee"][0], J["r_knee"][0]) if f > 0 else min(J["l_knee"][0], J["r_knee"][0])
        tip = (kx + f * body.h * 0.03, g if g is not None else hy + body.h * 0.42)
    else:
        tip = (hx + f * body.h * 0.04, g if g is not None else hy + body.h * 0.42)
    top = (hx, hy - body.limb_w * 0.3)
    lw = body.limb_w * 0.30
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(*top); ctx.line_to(*tip)
    ctx.set_source_rgb(0.02, 0.02, 0.03); ctx.set_line_width(lw + 2.0); ctx.stroke()
    ctx.move_to(*top); ctx.line_to(*tip)
    ctx.set_source_rgb(0.07, 0.06, 0.07); ctx.set_line_width(lw); ctx.stroke()
    ctx.move_to(top[0] + lw * 0.2, top[1]); ctx.line_to(tip[0] + lw * 0.2, tip[1])      # lacquer highlight
    ctx.set_source_rgba(1, 1, 1, 0.16); ctx.set_line_width(max(0.8, lw * 0.22)); ctx.stroke()
    rx, ry = top[0] + (tip[0] - top[0]) * 0.86, top[1] + (tip[1] - top[1]) * 0.86      # gold ferrule ring
    ctx.arc(rx, ry, lw * 0.62, 0, 2 * math.pi); ctx.set_source_rgb(*GOLD); ctx.fill()
    ctx.arc(hx, hy - body.limb_w * 0.35, body.limb_w * 0.40, 0, 2 * math.pi)
    ctx.set_source_rgb(*GOLD); ctx.fill()
    ctx.arc(hx - body.limb_w * 0.12, hy - body.limb_w * 0.48, body.limb_w * 0.12, 0, 2 * math.pi)
    ctx.set_source_rgb(1.0, 0.95, 0.80); ctx.fill()
    if glow is not None:
        glow.arc(hx, hy - body.limb_w * 0.35, body.limb_w * 0.8, 0, 2 * math.pi)
        glow.set_source_rgba(*GOLD, 0.18); glow.fill()


def mouth(body, J, f):
    """where the mouth is (for cigars, puffs, speech)"""
    hx, hy = J["head"]
    r = body.head_r
    a = J["head_a"] * D2R
    lx, ly = r * 0.92, r * 0.36
    c, s = math.cos(a * f), math.sin(a * f)
    return hx + (lx * f) * c - ly * s, hy + (lx * f) * s + ly * c


def _prop(ctx, glow, body, J, f, kind, side, behind, extra):
    if not kind:
        return
    hx, hy = J[side + "_hand"]
    ex, ey = J[side + "_elbow"]
    dx, dy = hx - ex, hy - ey
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    s = body.h / 320.0
    if kind == "phone":
        ctx.save(); ctx.translate(hx + ux * 4 * s, hy + uy * 4 * s); ctx.rotate(math.atan2(uy, ux) - math.pi / 2)
        _rr(ctx, -10 * s, -19 * s, 20 * s, 38 * s, 3.5 * s); ctx.set_source_rgb(0.05, 0.05, 0.06); ctx.fill()
        _rr(ctx, -8 * s, -16.5 * s, 16 * s, 33 * s, 2 * s); ctx.set_source_rgb(0.55, 0.75, 1.0); ctx.fill()
        ctx.restore()
        if glow is not None:
            glow.arc(hx, hy, 30 * s, 0, 2 * math.pi); glow.set_source_rgba(0.40, 0.62, 1.0, 0.26); glow.fill()
    elif kind == "cigar":
        # held between two fingers, pointing forward-up; ember at the far end
        ang = extra.get("cigar_angle", -25.0) * D2R
        cx_, cy_ = hx + f * 4 * s, hy - 3 * s
        tx, ty = cx_ + f * math.cos(ang) * 36 * s, cy_ + math.sin(ang) * 36 * s
        _cigar(ctx, glow, cx_, cy_, tx, ty, s, extra.get("ember", 0.6))
        extra["_cigar_tip"] = (tx, ty)
    elif kind == "cigar_mouth":
        mx, my = mouth(body, J, f)
        tx, ty = mx + f * 30 * s, my + 6 * s
        _cigar(ctx, glow, mx, my, tx, ty, s, extra.get("ember", 0.6))
        extra["_cigar_tip"] = (tx, ty)
    elif kind == "glass":
        ctx.save(); ctx.translate(hx + f * 2 * s, hy - 6 * s)
        ctx.move_to(-9 * s, -14 * s); ctx.line_to(-7 * s, 12 * s); ctx.line_to(7 * s, 12 * s); ctx.line_to(9 * s, -14 * s)
        ctx.set_source_rgba(0.85, 0.88, 0.92, 0.35); ctx.fill_preserve()
        ctx.set_source_rgba(0.9, 0.92, 0.95, 0.9); ctx.set_line_width(1.6 * s); ctx.stroke()
        ctx.rectangle(-7.5 * s, 0, 15 * s, 11 * s); ctx.set_source_rgba(0.95, 0.55, 0.15, 0.85); ctx.fill()
        ctx.restore()
    elif kind == "bottle":
        ctx.save(); ctx.translate(hx + f * 2 * s, hy - 10 * s); ctx.rotate(f * -0.3)
        _rr(ctx, -6 * s, -10 * s, 12 * s, 30 * s, 4 * s); ctx.set_source_rgba(0.22, 0.42, 0.18, 0.95); ctx.fill()
        ctx.rectangle(-2.5 * s, -20 * s, 5 * s, 11 * s); ctx.fill()
        ctx.rectangle(-4 * s, -2 * s, 8 * s, 8 * s); ctx.set_source_rgba(0.9, 0.85, 0.7, 0.8); ctx.fill()
        ctx.restore()
    elif kind == "book":
        ctx.save(); ctx.translate(hx, hy - 4 * s)
        ctx.rectangle(-16 * s, -11 * s, 32 * s, 22 * s); ctx.set_source_rgb(0.75, 0.25, 0.18); ctx.fill()
        ctx.rectangle(-14 * s, -9 * s, 28 * s, 3 * s); ctx.set_source_rgb(0.95, 0.9, 0.8); ctx.fill()
        ctx.restore()
    elif kind == "block":
        gold_block(ctx, glow, hx + f * 6 * s, hy - 6 * s, 30 * s, 1.0)
    elif kind == "cup":
        # a take-away coffee cup: white paper, brown sleeve, dark lid, held upright in the fist
        ctx.save(); ctx.translate(hx + f * 4 * s, hy - 14 * s)
        ctx.move_to(-11 * s, -16 * s); ctx.line_to(11 * s, -16 * s); ctx.line_to(8 * s, 16 * s); ctx.line_to(-8 * s, 16 * s)
        ctx.close_path(); ctx.set_source_rgb(0.95, 0.93, 0.89); ctx.fill_preserve()
        ctx.set_source_rgb(0.10, 0.08, 0.07); ctx.set_line_width(2.2 * s); ctx.stroke()
        ctx.move_to(-10.2 * s, -6 * s); ctx.line_to(10.2 * s, -6 * s); ctx.line_to(9.0 * s, 8 * s); ctx.line_to(-9.0 * s, 8 * s)
        ctx.close_path(); ctx.set_source_rgb(0.55, 0.36, 0.20); ctx.fill()
        _rr(ctx, -13 * s, -21 * s, 26 * s, 6 * s, 2 * s); ctx.set_source_rgb(0.16, 0.13, 0.12); ctx.fill()
        ctx.restore()
    elif kind == "ball":
        # a kid's play ball: red with a white band, dark rim and a highlight, held in the palm
        r = 17 * s
        ctx.save(); ctx.translate(hx + f * 8 * s, hy - 6 * s)
        ctx.arc(0, 0, r + 2 * s, 0, 2 * math.pi); ctx.set_source_rgb(0.10, 0.06, 0.05); ctx.fill()
        ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.set_source_rgb(0.86, 0.18, 0.14); ctx.fill()
        ctx.save(); ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.clip()
        ctx.rectangle(-r, -r * 0.24, 2 * r, r * 0.48); ctx.set_source_rgb(0.97, 0.94, 0.88); ctx.fill()
        ctx.restore()
        ctx.arc(-r * 0.35, -r * 0.4, r * 0.22, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, 0.55); ctx.fill()
        ctx.restore()
    elif kind == "suitcase":
        # an old leather suitcase: brass corners, two straps, a sticker
        ctx.save(); ctx.translate(hx, hy + 6 * s); lw_ = 1.8 * s
        ctx.set_source_rgb(0.12, 0.07, 0.04); ctx.set_line_width(4 * s); ctx.arc(0, 2 * s, 8 * s, math.pi, 2 * math.pi); ctx.stroke()
        _rr(ctx, -40 * s, 2 * s, 80 * s, 54 * s, 6 * s)
        gr = cairo.LinearGradient(0, 2 * s, 0, 56 * s)
        gr.add_color_stop_rgb(0, 0.66, 0.41, 0.21); gr.add_color_stop_rgb(1, 0.38, 0.21, 0.10)
        ctx.set_source(gr); ctx.fill_preserve(); ctx.set_source_rgb(0.12, 0.07, 0.04); ctx.set_line_width(lw_); ctx.stroke()
        for sx_ in (-1, 1):
            ctx.rectangle(sx_ * 23 * s - 4 * s, 2 * s, 8 * s, 54 * s); ctx.set_source_rgb(0.24, 0.12, 0.06); ctx.fill()
            ctx.rectangle(sx_ * 23 * s - 5 * s, 14 * s, 10 * s, 8 * s); ctx.set_source_rgb(0.90, 0.70, 0.30); ctx.fill()
            for y_ in (2, 47):
                _rr(ctx, (sx_ * 35.5 - 4.5) * s, y_ * s, 9 * s, 9 * s, 2.5 * s); ctx.set_source_rgb(0.86, 0.66, 0.28); ctx.fill()
        ctx.arc(2 * s, 32 * s, 8.5 * s, 0, 2 * math.pi); ctx.set_source_rgb(0.80, 0.24, 0.18); ctx.fill()
        ctx.restore()
    elif kind == "briefcase":
        ctx.save(); ctx.translate(hx, hy + 18 * s)
        _rr(ctx, -20 * s, -14 * s, 40 * s, 28 * s, 4 * s); ctx.set_source_rgb(0.28, 0.17, 0.10); ctx.fill()
        ctx.rectangle(-6 * s, -20 * s, 12 * s, 6 * s); ctx.set_source_rgb(0.15, 0.1, 0.06); ctx.fill()
        ctx.restore()


def _cigar(ctx, glow, x0, y0, x1, y1, s, ember):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x0, y0); ctx.line_to(x1, y1)
    ctx.set_source_rgb(0.10, 0.06, 0.04); ctx.set_line_width(11.5 * s); ctx.stroke()
    ctx.move_to(x0, y0); ctx.line_to(x1, y1)
    ctx.set_source_rgb(0.42, 0.25, 0.14); ctx.set_line_width(8.5 * s); ctx.stroke()
    # gold band near the mouth end
    bx, by = lerp(x0, x1, 0.22), lerp(y0, y1, 0.22)
    ctx.arc(bx, by, 3.6 * s, 0, 2 * math.pi); ctx.set_source_rgb(*GOLD); ctx.fill()
    # ash + ember
    ctx.arc(x1, y1, 3.8 * s, 0, 2 * math.pi); ctx.set_source_rgb(0.55, 0.53, 0.52); ctx.fill()
    e = clamp(ember)
    ctx.arc(x1, y1, 2.6 * s, 0, 2 * math.pi); ctx.set_source_rgb(1.0, 0.35 + 0.35 * e, 0.10 + 0.2 * e); ctx.fill()
    if glow is not None:
        glow.arc(x1, y1, (7 + 9 * e) * s, 0, 2 * math.pi)
        glow.set_source_rgba(1.0, 0.36, 0.08, 0.30 + 0.35 * e); glow.fill()


def gold_block(ctx, glow, x, y, size, a=1.0, crack=0.0):
    """the glowing gold 'hour' block (one step of the staircase)"""
    s = size
    ctx.save()
    ctx.translate(x, y)
    _rr(ctx, -s * 0.5, -s * 0.5, s, s, s * 0.12)
    lg = cairo.LinearGradient(0, -s * 0.5, 0, s * 0.5)
    lg.add_color_stop_rgba(0, 1.0, 0.90, 0.60, a)
    lg.add_color_stop_rgba(1, 0.95, 0.62, 0.20, a)
    ctx.set_source(lg); ctx.fill_preserve()
    ctx.set_source_rgba(1, 0.97, 0.85, 0.9 * a); ctx.set_line_width(max(1, s * 0.05)); ctx.stroke()
    if crack > 0:
        ctx.move_to(-s * 0.1, -s * 0.5); ctx.line_to(s * 0.05, -s * 0.1); ctx.line_to(-s * 0.08, s * 0.15); ctx.line_to(s * 0.1, s * 0.5)
        ctx.set_source_rgba(0.25, 0.12, 0.04, crack * a); ctx.set_line_width(max(1, s * 0.06)); ctx.stroke()
    ctx.restore()
    if glow is not None:
        glow.save(); glow.translate(x, y)
        _rr(glow, -s * 0.62, -s * 0.62, s * 1.24, s * 1.24, s * 0.2)
        glow.set_source_rgba(1.0, 0.72, 0.30, 0.65 * a); glow.fill(); glow.restore()


def _rr(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


rr = _rr
