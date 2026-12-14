"""ROPE format: Grandpa's OWN success story (owner 2026-12-14: "make ones where these things happened to Grandpa
and that's why he became successful; the videos must keep getting better, they are still not 100%").

Studied 4 owner references (2026-12-14): a red-rope animation (a man on the couch is pulled by a glowing line out
into the rain, everyone has one, most let go, he climbs a cliff, at the top his future self pulls him up), the
conveyor of life (already in ESCAPE), and two minimal glowing essays ("you were born into nothing - somebody has to
be first", one word at a time under the picture, a small chapter pill on top). What we took: FULL-FRAME cinematic
places instead of a small stage, ARTICULATED figures that walk / climb / slip / pull / sit, ONE glowing thread that
carries the whole story, a twist at the top, a seamless return to the first picture. What we never copied: their
characters, their red rope (ours is the brand gold "thread of time"), their lines, their music.

Grandpa tells his own life: young Grandpa wears his flat cap ({"who": "young"}); old Grandpa has cap, beard, cane.

Scene {"type": "rope", "shot": <SHOTS>, "duration": 3.4,
  "line": "But something kept *pulling* me.",   word-by-word narration words at the top (*word* = gold key word)
  "narration": "...",                            what the voice says (the engine reads it)
  "pill": "1968",                                small chapter pill above the words
  "title": ["...", "*...*"], "hook": true,      first scene: big title instead of the line
  "say": "...", "say_at": 0.5,                   Grandpa's speech bubble (chair shots only)
  "stamp": {"text": "FIRED", "sub": "1974", "at": 1.2}   a red stamp slams on (setbacks)
  "counter": {"label": "NIGHTS", "from": 1, "to": 1460, "prefix": "", "suffix": ""}   rolling number
  "tag": "ME, 1968"                              name tag over the hero
  "zoom": [1.0, 1.12]                            slow push-in (zoom from, to)
  "punch": [...], "slogan": [...], "note": "..."

  chair:  Grandpa in his rocking chair, grandchild on the floor. "phone": true, "down_at": 2.0 (puts the phone
          down), "thread_at": 1.0 (the gold thread goes from Grandpa's hand to the child's)
  couch:  1960s living room, TV glow, friends on the couch. "rise_at": 1.0 young Grandpa gets up and follows the thread
  letgo:  night street in the rain, 4 people walk with their threads, "letgo": [0.8, 1.6, 2.4] each one drops it
  desk:   young Grandpa works at night, the window runs day-night-day, papers pile up ("counter" fits here)
  cliff:  rock face in the rain, he climbs, "slip_at": 1.4 he falls and the thread catches him ("stamp" fits here)
  summit: sunset over a sea of clouds; old Grandpa at the top pulls him up ("reveal_at": 1.6 shows the tags)
"""
import math
import cairo
import mono as M
import legend as L
import escape as E

W, H = M.W, M.H
TYPES = ("rope",)
SHOTS = ("chair", "couch", "letgo", "desk", "cliff", "summit", "steps")
GY = 1330                              # ground line of the full-frame pictures (world)
SCREEN_GY, BASE_K = 1470, 1.2          # where the ground lands on screen; the world is shown 1.2x (big figures)
GOLD = M.ACCENT
INK = (0.012, 0.012, 0.016)
ease, ease_out, clamp, back = M.ease, M.ease_out, M.clamp, M.back


def mix(a, b, p):
    return a + (b - a) * p


def hsh(i, k=1.0):
    """stable pseudo random 0..1"""
    v = math.sin(i * 127.1 + k * 311.7) * 43758.5453
    return v - math.floor(v)


# ================================================================ articulated figure
# angles in radians measured from straight DOWN, positive = towards the way the figure faces
POSES = {
    "stand": dict(lean=0.0, head=0.0, sh=-0.12, el=0.15, sh2=0.12, el2=0.2, hip=-0.05, kn=0.05, hip2=0.06, kn2=0.05),
    "slump": dict(lean=0.32, head=0.45, sh=0.1, el=0.05, sh2=0.2, el2=0.1, hip=-0.05, kn=0.15, hip2=0.08, kn2=0.2),
    "sit": dict(lean=-0.08, head=0.1, sh=0.35, el=0.9, sh2=0.5, el2=0.9, hip=1.5, kn=1.5, hip2=1.4, kn2=1.45),
    "type": dict(lean=0.18, head=0.15, sh=0.9, el=0.7, sh2=1.05, el2=0.6, hip=1.5, kn=1.5, hip2=1.4, kn2=1.45),
    "pull": dict(lean=-0.42, head=0.15, sh=1.75, el=0.0, sh2=1.6, el2=0.05, hip=0.55, kn=0.15, hip2=-0.35, kn2=0.2),
    "reach": dict(lean=0.95, head=0.3, sh=0.5, el=0.15, sh2=0.85, el2=0.1, hip=0.15, kn=0.9, hip2=-0.3, kn2=0.6),
    "cheer": dict(lean=-0.05, head=-0.15, sh=2.7, el=0.25, sh2=2.9, el2=0.2, hip=-0.12, kn=0.05, hip2=0.12, kn2=0.05),
    "boost": dict(lean=0.25, head=-0.5, sh=2.6, el=0.5, sh2=2.8, el2=0.4, hip=0.7, kn=1.4, hip2=-0.1, kn2=0.9),
    "kneelreach": dict(lean=0.8, head=0.35, sh=0.45, el=0.1, sh2=0.65, el2=0.05, hip=0.25, kn=1.7, hip2=0.12, kn2=1.6),
    "hang": dict(lean=0.1, head=-0.4, sh=2.75, el=0.1, sh2=2.85, el2=0.05, hip=0.4, kn=0.7, hip2=0.1, kn2=0.4),
    "hold": dict(lean=0.05, head=0.0, sh=0.25, el=0.6, sh2=0.7, el2=0.9, hip=-0.05, kn=0.05, hip2=0.06, kn2=0.05),
}
LIMB = dict(torso=100, neck=30, head=34, up=54, fore=52, thigh=64, shin=62)


def pose_cycle(kind, ph):
    """walk / run / climb / fall cycles; ph in radians"""
    s, c = math.sin(ph), math.cos(ph)
    if kind == "walk":
        return dict(lean=0.08, head=0.05, sh=-0.45 * s, el=0.35, sh2=0.45 * s, el2=0.35,
                    hip=0.5 * s, kn=0.05 + 0.55 * max(0, -c), hip2=-0.5 * s, kn2=0.05 + 0.55 * max(0, c))
    if kind == "trudge":                   # walking into wind and rain, bent forward
        return dict(lean=0.38, head=0.25, sh=-0.3 * s + 0.1, el=0.5, sh2=0.3 * s + 0.6, el2=0.6,
                    hip=0.42 * s, kn=0.1 + 0.5 * max(0, -c), hip2=-0.42 * s, kn2=0.1 + 0.5 * max(0, c))
    if kind == "run":
        return dict(lean=0.3, head=0.1, sh=-0.9 * s, el=1.3, sh2=0.9 * s, el2=1.3,
                    hip=0.85 * s, kn=0.2 + 1.1 * max(0, -c), hip2=-0.85 * s, kn2=0.2 + 1.1 * max(0, c))
    if kind == "back":                     # walking away, head down (the ones who let go)
        return dict(lean=0.2, head=0.5, sh=-0.2 * s, el=0.1, sh2=0.2 * s, el2=0.1,
                    hip=0.32 * s, kn=0.05 + 0.4 * max(0, -c), hip2=-0.32 * s, kn2=0.05 + 0.4 * max(0, c))
    if kind == "climb":                    # facing the wall (forward = the wall), arms reach up in turn
        return dict(lean=0.12, head=-0.35, sh=2.5 + 0.45 * s, el=0.25 - 0.25 * s, sh2=2.5 - 0.45 * s, el2=0.25 + 0.25 * s,
                    hip=0.9 + 0.5 * s, kn=1.3 + 0.4 * s, hip2=0.9 - 0.5 * s, kn2=1.3 - 0.4 * s)
    if kind == "fall":
        return dict(lean=-0.4 + 0.3 * s, head=-0.4, sh=2.2 + 0.8 * s, el=0.6, sh2=1.4 - 0.9 * s, el2=0.8,
                    hip=0.6 + 0.5 * s, kn=0.9, hip2=-0.2 - 0.5 * s, kn2=0.7)
    if kind == "pullc":                    # pulling hand over hand
        p = dict(POSES["pull"]); p["sh"] += 0.35 * s; p["sh2"] -= 0.35 * s; p["el"] = 0.25 + 0.25 * c
        p["lean"] += 0.06 * c
        return p
    return dict(POSES.get(kind, POSES["stand"]))


def blend(a, b, p):
    return {k: mix(a[k], b[k], p) for k in a}


def figure(ctx, x, y, k, pose, f=1, a=1.0, who="pawn", face=None, gt=0.0, rot=0.0, dim=False, hand_out=None):
    """Black silhouette with a white rim light (our look) and real limbs. (x, y) = hip, feet ~126*k lower when
    standing. Returns joint positions (device independent, before rot) for threads."""
    if a <= 0:
        return {}
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.translate(-x, -y)
    Lm = {n: v * k for n, v in LIMB.items()}
    if who == "child":
        Lm = {n: v * (0.72 if n != "head" else 0.85) for n, v in Lm.items()}

    def pt(o, ang, ln):
        return o[0] + math.sin(ang) * ln * f, o[1] + math.cos(ang) * ln
    hip = (x, y)
    lean = pose["lean"] + (0.16 if who == "old" else 0.0)
    neck = (x + math.sin(lean) * Lm["torso"] * f, y - math.cos(lean) * Lm["torso"])
    sh_o = (mix(hip[0], neck[0], 0.9), mix(hip[1], neck[1], 0.9))
    hang = lean + pose["head"]
    head = (neck[0] + math.sin(hang) * (Lm["neck"] + Lm["head"] * 0.6) * f, neck[1] - math.cos(hang) * (Lm["neck"] + Lm["head"] * 0.6))
    J = {"hip": hip, "neck": neck, "head": head}
    for side, (s_k, e_k) in (("b", ("sh", "el")), ("f", ("sh2", "el2"))):
        ua = lean + pose[s_k]
        elb = pt(sh_o, ua, Lm["up"]); hand = pt(elb, ua + pose[e_k], Lm["fore"])
        J["elb" + side] = elb; J["hand" + side] = hand
    for side, (h_k, n_k) in (("b", ("hip", "kn")), ("f", ("hip2", "kn2"))):
        ta = pose[h_k]
        knee = pt(hip, ta, Lm["thigh"]); foot = pt(knee, ta - pose[n_k], Lm["shin"])
        J["knee" + side] = knee; J["foot" + side] = foot
    if hand_out is not None:               # pin the front hand onto a point (holding a thread)
        J["handf"] = hand_out
    rim = 0.5 if dim else 1.0
    tw = 40 * k if who != "child" else 30 * k
    lw = 17 * k if who != "child" else 13 * k

    def seg(pts, wd, back_=False):
        al = a * (0.55 if back_ else 1.0) * rim
        for extra, ga in ((22, 0.05), (10, 0.12), (4.5, 0.6), (2.6, 1.0)):
            ctx.new_path(); ctx.move_to(*pts[0])
            for p in pts[1:]:
                ctx.line_to(*p)
            ctx.set_line_width(wd + extra); ctx.set_source_rgba(1, 1, 1, ga * al); ctx.stroke()
        ctx.new_path(); ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        ctx.set_line_width(wd); ctx.set_source_rgba(*INK, a); ctx.stroke()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    seg([J["neck"] if False else sh_o, J["elbb"], J["handb"]], lw, True)
    seg([hip, J["kneeb"], J["footb"]], lw * 1.1, True)
    seg([hip, sh_o], tw)
    if who in ("grandma", "grandma_old"):          # her dress: a soft flared skirt over the hips
        def skirt(c):
            c.move_to(hip[0] - 22 * k, hip[1] - 30 * k); c.line_to(hip[0] + 22 * k, hip[1] - 30 * k)
            c.line_to(hip[0] + 46 * k, hip[1] + 52 * k); c.line_to(hip[0] - 46 * k, hip[1] + 52 * k); c.close_path()
        for extra, ga in ((14, 0.08), (5, 0.5), (2.6, 1.0)):
            ctx.new_path(); skirt(ctx); ctx.set_line_width(extra); ctx.set_source_rgba(1, 1, 1, ga * a * rim); ctx.stroke()
        ctx.new_path(); skirt(ctx); ctx.set_source_rgba(*INK, a); ctx.fill()
    hr = Lm["head"]
    for extra, ga in ((22, 0.05), (10, 0.12), (4.5, 0.6), (2.6, 1.0)):
        ctx.new_path(); ctx.arc(head[0], head[1], hr + extra / 2 - 1, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, ga * a * rim * (0.6 if extra > 5 else 1)); ctx.set_line_width(2.6 if extra < 3 else extra / 2); ctx.stroke()
    ctx.new_path(); ctx.arc(head[0], head[1], hr, 0, 2 * math.pi); ctx.set_source_rgba(*INK, a); ctx.fill()
    seg([hip, J["kneef"], J["footf"]], lw * 1.1)
    seg([sh_o, J["elbf"], J["handf"]], lw)
    ctx.restore()
    hk = hr / 40.0
    if who in ("young", "old"):
        _cap(ctx, head[0], head[1], hk, f, a * rim, hang)
    if who in ("grandma", "grandma_old"):
        _bun(ctx, head[0], head[1], hk, f, a * rim, who == "grandma_old")
    if who == "old":
        _beard(ctx, head[0], head[1], hk, f, a * rim)
        cx0 = J["footf"][0] + 36 * k * f            # cane in the front hand's reach
        M.glow_stroke(ctx, lambda c: (c.move_to(cx0, J["footf"][1]), c.line_to(cx0 - 4 * k * f, y - 30 * k)), a * 0.8, 6 * k, (0.9, 0.9, 0.9)) if pose is not None and dim is False and hand_out is None and abs(pose["sh2"]) < 0.9 else None
    if who == "grandma_old":
        M.glow_stroke(ctx, lambda c: (c.new_sub_path(), c.arc(head[0] + 14 * hk * f, head[1] - 2 * hk, 9 * hk, 0, 6.3)), a * rim, 2.4 * hk, (0.95, 0.95, 0.95))
    if face and who not in ("old",):
        M.face(ctx, head[0], head[1], hr, face, gt, a * rim, seed=(x * 0.013) % 1.0)
    ctx.restore()
    return J


def _cap(ctx, hx, hy, k, f, a, ang):
    ctx.save(); ctx.translate(hx, hy); ctx.rotate(ang * f * 0.6); ctx.scale(f, 1)

    def cap(c):
        c.move_to(-44 * k, -8 * k)
        c.curve_to(-40 * k, -52 * k, 36 * k, -56 * k, 44 * k, -14 * k)
        c.curve_to(62 * k, -12 * k, 70 * k, -4 * k, 66 * k, 0)
        c.line_to(-44 * k, -2 * k); c.close_path()
    for wd, al in ((14, 0.10), (6, 0.5), (2.8, 1.0)):
        ctx.new_path(); cap(ctx); ctx.set_source_rgba(1, 1, 1, al * a); ctx.set_line_width(wd); ctx.stroke()
    ctx.new_path(); cap(ctx); ctx.set_source_rgba(*INK, a); ctx.fill()
    ctx.set_source_rgba(0.75, 0.75, 0.78, 0.5 * a); ctx.set_line_width(2.2 * k)
    ctx.move_to(-40 * k, -3 * k); ctx.line_to(62 * k, -1 * k); ctx.stroke()
    ctx.restore()


def _bun(ctx, hx, hy, k, f, a, grey=False):
    """Grandma: hair bun at the back of the head (+ a little flower when young)."""
    ctx.save(); ctx.translate(hx, hy); ctx.scale(f, 1)
    bx, by = -30 * k, -26 * k
    col = (0.93, 0.93, 0.92) if grey else (1, 1, 1)
    for wd, al in ((14, 0.10), (6, 0.5), (2.8, 1.0)):
        ctx.new_path(); ctx.arc(bx, by, 17 * k, 0, 6.3); ctx.set_source_rgba(col[0], col[1], col[2], al * a); ctx.set_line_width(wd); ctx.stroke()
    ctx.new_path(); ctx.arc(bx, by, 17 * k, 0, 6.3)
    if grey:
        ctx.set_source_rgba(0.9, 0.9, 0.9, a)
    else:
        ctx.set_source_rgba(*INK, a)
    ctx.fill()
    if not grey:
        for i in range(5):
            an = i * 1.2566
            ctx.arc(bx + 10 * k + math.cos(an) * 6 * k, by - 12 * k + math.sin(an) * 6 * k, 4.5 * k, 0, 6.3)
        ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], a); ctx.fill()
    ctx.restore()


def _beard(ctx, hx, hy, k, f, a):
    ctx.save(); ctx.translate(hx, hy); ctx.scale(f, 1)

    def beard(c):
        c.move_to(4 * k, 10 * k)
        c.curve_to(10 * k, 44 * k, 30 * k, 70 * k, 46 * k, 58 * k)
        c.curve_to(54 * k, 40 * k, 50 * k, 20 * k, 40 * k, 8 * k); c.close_path()
    M.glow_fill(ctx, beard, a, (0.93, 0.93, 0.92), blur=(16, 8, 3))
    ctx.restore()


# ================================================================ the gold thread
def thread(ctx, p0, p1, sag, a, gt, tension=1.0, pulses=True, width=4.0):
    """glowing gold line from p0 to p1; sag = droop in px; tension 1 = taut and humming, 0 = loose and waving."""
    if a <= 0:
        return
    n = 48
    pts = []
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    for i in range(n + 1):
        u = i / n
        x = mix(p0[0], p1[0], u); y = mix(p0[1], p1[1], u) + sag * 4 * u * (1 - u)
        wv = math.sin(u * 9 - gt * 7) * (1 - tension) * 10 * math.sin(u * math.pi) + math.sin(u * 30 - gt * 40) * tension * 1.2 * math.sin(u * math.pi)
        pts.append((x + nx * wv, y + ny * wv))

    def P(c):
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for wd, al in ((width * 7, 0.06), (width * 3, 0.18), (width, 1.0)):
        ctx.new_path(); P(ctx); ctx.set_line_width(wd); ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], al * a); ctx.stroke()
    ctx.new_path(); P(ctx); ctx.set_line_width(width * 0.4); ctx.set_source_rgba(1, 0.97, 0.85, 0.9 * a); ctx.stroke()
    if pulses:                              # light runs along the thread towards the future
        for j in range(4):
            u = ((gt * 0.45 + j / 4) % 1.0)
            i = int(u * n); x, y = pts[i]
            g = cairo.RadialGradient(x, y, 1, x, y, 26)
            g.add_color_stop_rgba(0, 1, 0.95, 0.75, 0.9 * a); g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
            ctx.set_source(g); ctx.arc(x, y, 26, 0, 6.3); ctx.fill()
    ctx.restore()


# ================================================================ places (full frame)
def sky(ctx, top, bottom, mid=None):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top)
    if mid:
        g.add_color_stop_rgb(0.55, *mid)
    g.add_color_stop_rgb(1, *bottom)
    ctx.set_source(g); ctx.paint()


def vignette(ctx, a=0.75):
    g = cairo.RadialGradient(W / 2, H * 0.5, 300, W / 2, H * 0.5, 1250)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, a)
    ctx.set_source(g); ctx.paint()


def glow_spot(ctx, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 1, x, y, r)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], a); g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 6.3); ctx.fill()


def rain(ctx, gt, a=1.0, n=170, wind=0.25, y0=0, y1=H):
    ctx.save(); ctx.set_line_width(2.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(n):
        sp = 1500 + hsh(i, 2) * 900
        x = (hsh(i) * (W + 400) - 200 + gt * sp * wind) % (W + 300) - 150
        y = y0 + ((hsh(i, 3) * (y1 - y0) + gt * sp) % (y1 - y0))
        ln = 26 + 26 * hsh(i, 4)
        ctx.move_to(x, y); ctx.line_to(x - ln * wind, y - ln)
        ctx.set_source_rgba(0.78, 0.84, 1.0, (0.16 + 0.22 * hsh(i, 5)) * a); ctx.stroke()
    ctx.restore()


def splashes(ctx, gt, y, a=1.0):
    ctx.save(); ctx.set_line_width(1.6)
    for i in range(26):
        ph = (gt * 2.2 + hsh(i, 7)) % 1.0
        x = hsh(i, 8) * W
        r = 4 + ph * 22
        ctx.new_path(); ctx.save(); ctx.translate(x, y + 8 + hsh(i, 9) * 50); ctx.scale(1, 0.25); ctx.arc(0, 0, r, 0, 6.3); ctx.restore()
        ctx.set_source_rgba(0.8, 0.85, 1, 0.3 * (1 - ph) * a); ctx.stroke()
    ctx.restore()


def line_art(ctx, fn, a=1.0, lw=3.0, col=(0.82, 0.82, 0.86)):
    M.glow_stroke(ctx, fn, a, lw, col)


def room_bg(ctx, gt, warm=0.0, tv=0.0):
    sky(ctx, (0.035, 0.03, 0.05), (0.02, 0.018, 0.025))
    # back wall panel lines, floor boards
    line_art(ctx, lambda c: (c.move_to(0, GY), c.line_to(W, GY)), 0.55, 2.4)
    ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.05); ctx.set_line_width(1.5)
    for i in range(9):
        x = -200 + i * 190
        ctx.move_to(W / 2 + (x - W / 2) * 0.55, GY); ctx.line_to(x, H)
    ctx.stroke(); ctx.restore()
    # window with moon
    wx, wy, ww, wh = 690, 640, 230, 300
    g = cairo.LinearGradient(0, wy, 0, wy + wh)
    g.add_color_stop_rgb(0, 0.10, 0.10, 0.20); g.add_color_stop_rgb(1, 0.05, 0.05, 0.10)
    ctx.save(); ctx.rectangle(wx, wy, ww, wh); ctx.set_source(g); ctx.fill(); ctx.restore()
    glow_spot(ctx, wx + 160, wy + 80, 60, (0.9, 0.92, 1), 0.5)
    ctx.save(); ctx.arc(wx + 160, wy + 80, 22, 0, 6.3); ctx.set_source_rgba(0.95, 0.95, 1, 0.9); ctx.fill(); ctx.restore()
    line_art(ctx, lambda c: (c.rectangle(wx, wy, ww, wh), c.move_to(wx + ww / 2, wy), c.line_to(wx + ww / 2, wy + wh),
                             c.move_to(wx, wy + wh / 2), c.line_to(wx + ww, wy + wh / 2)), 0.8, 3)
    # picture frame
    line_art(ctx, lambda c: (c.rectangle(170, 720, 150, 120), c.rectangle(186, 736, 118, 88)), 0.45, 2.4)
    # hanging lamp with a warm cone
    lx = 420
    line_art(ctx, lambda c: (c.move_to(lx, 0), c.line_to(lx, 560), c.move_to(lx - 60, 600), c.line_to(lx - 30, 560),
                             c.line_to(lx + 30, 560), c.line_to(lx + 60, 600), c.close_path()), 0.8, 3)
    fl = 0.9 + 0.1 * math.sin(gt * 11) * math.sin(gt * 3.3)
    g = cairo.LinearGradient(0, 600, 0, GY)
    g.add_color_stop_rgba(0, 1, 0.78, 0.42, (0.22 + 0.14 * warm) * fl); g.add_color_stop_rgba(1, 1, 0.78, 0.42, 0.03)
    ctx.save(); ctx.move_to(lx - 60, 600); ctx.line_to(lx + 60, 600); ctx.line_to(lx + 330, GY); ctx.line_to(lx - 330, GY); ctx.close_path()
    ctx.set_source(g); ctx.fill(); ctx.restore()
    glow_spot(ctx, lx, 610, 90, (1, 0.8, 0.45), 0.5 * fl)
    if tv > 0:                              # old TV flicker light from the left
        fl2 = 0.6 + 0.4 * abs(math.sin(gt * 13.0) * math.sin(gt * 4.1 + 1))
        glow_spot(ctx, 120, GY - 160, 520, (0.45, 0.6, 1.0), 0.20 * tv * fl2)


def couch(ctx, x, y, w, a=1.0):
    def P(c):
        M.rrect(c, x - w / 2, y - 150, w, 110, 26)
        M.rrect(c, x - w / 2 - 34, y - 120, 60, 120, 22); M.rrect(c, x + w / 2 - 26, y - 120, 60, 120, 22)
        c.rectangle(x - w / 2 + 10, y - 70, w - 20, 50)
    ctx.save(); P(ctx); ctx.set_source_rgba(0.05, 0.05, 0.06, a); ctx.fill(); ctx.restore()
    line_art(ctx, P, a * 0.9, 3)
    line_art(ctx, lambda c: (c.move_to(x - w / 2 + 20, y - 20), c.line_to(x - w / 2 + 20, y), c.move_to(x + w / 2 - 20, y - 20), c.line_to(x + w / 2 - 20, y)), a, 3)


def old_tv(ctx, x, y, gt, a=1.0):
    def P(c):
        M.rrect(c, x - 90, y - 150, 180, 130, 16)
        c.move_to(x - 60, y - 20); c.line_to(x - 74, y + 40); c.move_to(x + 60, y - 20); c.line_to(x + 74, y + 40)
        c.move_to(x - 20, y - 150); c.line_to(x - 60, y - 220); c.move_to(x + 20, y - 150); c.line_to(x + 70, y - 216)
    fl = 0.6 + 0.4 * abs(math.sin(gt * 13.0) * math.sin(gt * 4.1 + 1))
    ctx.save(); M.rrect(ctx, x - 74, y - 136, 130, 100, 12); ctx.set_source_rgba(0.5 * fl, 0.65 * fl, 1.0 * fl, 0.85 * a); ctx.fill(); ctx.restore()
    line_art(ctx, P, a, 3)


# ================================================================ shots
def _cam(ctx, scene, t, dur):
    z = scene.get("zoom") or [1.0, 1.08]
    zz = mix(z[0], z[1], ease(clamp(t / dur))) * BASE_K
    if scene.get("drop"):
        zz *= 1 + 0.07 * (1 - ease_out(clamp(t / 0.5)))
    ctx.translate(W / 2, SCREEN_GY); ctx.scale(zz, zz); ctx.translate(-W / 2, GY)
    ctx.translate(0, -2 * GY)


def shot_chair(ctx, s, t, dur, gt):
    room_bg(ctx, gt, warm=1.0)
    gx, cx = 300, 730
    ctx.save(); ctx.translate(0, GY - M.FLOOR)
    la, L.LABEL_A = L.LABEL_A, 0.0              # no GRANDPA name label here: it would sit under the Shorts buttons
    L.rocking_grandpa(ctx, gx, 1.25, 1.0, gt, bool(s.get("say")) and t > s.get("say_at", 0.4))
    L.LABEL_A = la
    ctx.restore()
    down = ease(clamp((t - s["down_at"]) / 0.7)) if s.get("down_at") is not None else 0.0
    ctx.save(); ctx.translate(cx, GY); ctx.scale(-1.25, 1.25); ctx.translate(-cx, -M.FLOOR)
    L.sitting_child(ctx, cx, 1.0, 1.0, gt, phone=bool(s.get("phone", True)), down=down)
    ctx.restore()
    if s.get("thread_at") is not None:
        q = ease_out(clamp((t - s["thread_at"]) / 0.9))
        p0 = (gx + 84 * 1.25, GY - 226 * 1.25)
        p1 = (cx - 40 * 1.25, GY - 90 * 1.25)
        pe = (mix(p0[0], p1[0], q), mix(p0[1], p1[1], q))
        thread(ctx, p0, pe, 60 * q, 1.0, gt, tension=0.4)
        if q >= 1:
            glow_spot(ctx, p1[0], p1[1], 120, GOLD, 0.25 + 0.1 * math.sin(gt * 4))


def shot_couch(ctx, s, t, dur, gt):
    room_bg(ctx, gt, tv=1.0)
    old_tv(ctx, 130, GY - 20, gt)
    cxc = 470
    couch(ctx, cxc, GY, 520)
    for i, fx in enumerate((330, 430)):          # friends glued to the TV, their threads lying slack on the floor
        figure(ctx, fx, GY - 96, 0.9, pose_cycle("sit", 0) | {"head": 0.25 + 0.05 * math.sin(gt * 1.3 + i)}, -1, 1.0, "pawn", gt=gt, dim=True)
        thread(ctx, (fx - 10, GY - 120), (fx + 120 + i * 60, GY + 40), 30, 0.28, gt, tension=0.0, pulses=False, width=3)
    door_x = 980
    if s.get("pair"):                            # two broke kids on one couch (Grandpa + Grandma), one thread to the window
        a_who, b_who = s["pair"][:2]
        lean = 0.1 * math.sin(gt * 1.1)
        Ja = figure(ctx, 560, GY - 96, 0.9, POSES["sit"] | {"head": -0.15 + lean, "sh2": 0.9, "el2": 0.6}, 1, 1.0, a_who, gt=gt, face=s.get("face", "worried"))
        Jb = figure(ctx, 650, GY - 96, 0.9, POSES["sit"] | {"head": 0.1 - lean, "sh2": 0.7, "el2": 0.9}, -1, 1.0, b_who, gt=gt, face=s.get("face", "worried"))
        thread(ctx, ((Ja["handf"][0] + Jb["handf"][0]) / 2, (Ja["handf"][1] + Jb["handf"][1]) / 2), (door_x + 120, 800), 80, 1.0, gt, tension=0.7)
        return
    rise = s.get("rise_at")
    if rise is None or t < rise:
        J = figure(ctx, 600, GY - 150, 0.9, POSES["stand"] | {"sh2": 0.3, "el2": 1.6}, 1, 1.0, "young", gt=gt, rot=-math.pi / 2 + 0.08,
                   face=s.get("face", "tired"))
        hp = (600 + 20, GY - 170)
        tug = 0.5 + 0.5 * math.sin(gt * 5)
        thread(ctx, hp, (door_x + 120, 800), 140 - 60 * tug, 1.0, gt, tension=0.6)
    else:
        q = clamp((t - rise) / max(0.6, dur - rise - 0.2))
        u1 = ease(clamp(q / 0.25))                              # sit up, stand
        u2 = clamp((q - 0.25) / 0.75)                           # then walk to the light
        x = mix(600, 860, ease(u2))
        ph = gt * 7
        pose = blend(POSES["sit"], pose_cycle("walk", ph), u1) if u2 <= 0 else pose_cycle("walk", ph)
        y = mix(GY - 96, GY - 126 * 0.9, u1)
        rot = mix(-math.pi / 2 + 0.08, 0, ease(clamp(q / 0.12)))
        J = figure(ctx, x, y, 0.9, pose, 1, 1.0, "young", gt=gt, rot=rot, face=s.get("face2", "worried"))
        hp = J.get("handf", (x, y))
        thread(ctx, (x + 10, y - 60), (door_x + 120, 800), 30, 1.0, gt, tension=1.0)
        glow_spot(ctx, door_x + 60, 820, 300, GOLD, 0.18 * u2)


def shot_letgo(ctx, s, t, dur, gt):
    sky(ctx, (0.03, 0.035, 0.06), (0.015, 0.015, 0.025), (0.05, 0.05, 0.08))
    scroll = gt * 120
    # far city, street lamps scrolling (parallax)
    ctx.save(); ctx.set_source_rgba(0.06, 0.065, 0.09, 1)
    for i in range(14):
        bx = (i * 130 - scroll * 0.3) % (W + 260) - 130
        bh = 220 + 240 * hsh(i, 11)
        ctx.rectangle(bx, GY - bh - 60, 110, bh + 60)
    ctx.fill(); ctx.restore()
    for i in range(14):
        bx = (i * 130 - scroll * 0.3) % (W + 260) - 130
        bh = 220 + 240 * hsh(i, 11)
        for r in range(int(bh / 50)):
            if hsh(i * 7 + r, 12) > 0.6:
                ctx.rectangle(bx + 20 + 40 * (r % 2), GY - bh - 30 + r * 50, 16, 20)
    ctx.set_source_rgba(1, 0.85, 0.5, 0.25); ctx.fill()
    for i in range(4):
        lx = (i * 330 - scroll) % (W + 330) - 100
        line_art(ctx, lambda c, lx=lx: (c.move_to(lx, GY), c.line_to(lx, 820), c.line_to(lx + 50, 800)), 0.7, 4)
        glow_spot(ctx, lx + 50, 815, 160, (1, 0.85, 0.55), 0.18)
        g = cairo.LinearGradient(0, 815, 0, GY)
        g.add_color_stop_rgba(0, 1, 0.85, 0.55, 0.12); g.add_color_stop_rgba(1, 1, 0.85, 0.55, 0)
        ctx.save(); ctx.move_to(lx + 40, 815); ctx.line_to(lx + 60, 815); ctx.line_to(lx + 160, GY); ctx.line_to(lx - 60, GY); ctx.close_path(); ctx.set_source(g); ctx.fill(); ctx.restore()
    line_art(ctx, lambda c: (c.move_to(0, GY), c.line_to(W, GY)), 0.6, 2.4)
    # wet street reflection
    g = cairo.LinearGradient(0, GY, 0, H)
    g.add_color_stop_rgba(0, 0.6, 0.7, 1, 0.06); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.save(); ctx.rectangle(0, GY, W, H - GY); ctx.set_source(g); ctx.fill(); ctx.restore()
    xs = (180, 360, 540, 720)
    lets = list(s.get("letgo") or [0.8, 1.5, 2.2])
    anchor = (W + 160, 760)
    hero_i = s.get("hero", 3)
    for i, x0 in enumerate(xs):
        hero = i == hero_i
        lt = lets.pop(0) if (not hero and lets) else None
        q = clamp((t - lt) / 0.9) if lt is not None else 0.0
        ph = gt * 6.5 + i * 1.3
        if q <= 0:
            pose = pose_cycle("trudge", ph); f = 1; x = x0 + math.sin(gt * 1.2 + i) * 6
            J = figure(ctx, x, GY - 126 * 0.78, 0.78, pose, f, 1.0, "young" if hero else "pawn", gt=gt,
                       face=("angry" if hero else "tired"))
            thread(ctx, J["handf"], anchor, 20 + 10 * i, 1.0 if hero else 0.85, gt, tension=0.9, pulses=hero)
        else:
            x = x0 - ease(q) * 90
            J = figure(ctx, x, GY - 126 * 0.78, 0.78, pose_cycle("back", ph), -1, 1.0 - 0.45 * q, "pawn", gt=gt, face="sad", dim=True)
            # the dropped thread falls and fades
            hx = J["handb"][0] if "handb" in J else x
            fall = ease_out(clamp(q * 1.3))
            p0 = (mix(x0 + 40, x0 + 120, fall), mix(GY - 140, GY - 4, fall))
            thread(ctx, p0, anchor, mix(30, 260, fall), (1 - q) * 0.9, gt, tension=0.0, pulses=False)
            if q < 0.4:
                glow_spot(ctx, x0 + 40, GY - 140, 80, (1, 0.5, 0.4), 0.4 * (1 - q / 0.4))
    rain(ctx, gt, 1.0, 190, 0.3)
    splashes(ctx, gt, GY)


def shot_desk(ctx, s, t, dur, gt):
    sky(ctx, (0.03, 0.03, 0.045), (0.018, 0.018, 0.024))
    line_art(ctx, lambda c: (c.move_to(0, GY), c.line_to(W, GY)), 0.5, 2.4)
    # window: day -> night -> day, fast (the years go by)
    wx, wy, ww, wh = 140, 610, 300, 340
    cyc = (t / max(0.5, dur)) * s.get("days", 3) * 2 * math.pi
    day = 0.5 - 0.5 * math.cos(cyc)
    top = (mix(0.06, 0.45, day), mix(0.06, 0.62, day), mix(0.14, 0.85, day))
    g = cairo.LinearGradient(0, wy, 0, wy + wh)
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, mix(0.05, 0.85, day), mix(0.05, 0.75, day), mix(0.10, 0.6, day))
    ctx.save(); ctx.rectangle(wx, wy, ww, wh); ctx.set_source(g); ctx.fill()
    ctx.rectangle(wx, wy, ww, wh); ctx.clip()
    bx = wx + ww / 2 + math.cos(cyc - math.pi / 2) * 130; by = wy + wh * 0.75 + math.sin(cyc - math.pi / 2) * 160 * -1
    body = (1, 0.85, 0.4) if day > 0.5 else (0.92, 0.94, 1)
    glow_spot(ctx, bx, by, 70, body, 0.7)
    ctx.arc(bx, by, 22, 0, 6.3); ctx.set_source_rgb(*body); ctx.fill()
    ctx.restore()
    line_art(ctx, lambda c: (c.rectangle(wx, wy, ww, wh), c.move_to(wx + ww / 2, wy), c.line_to(wx + ww / 2, wy + wh),
                             c.move_to(wx, wy + wh / 2), c.line_to(wx + ww, wy + wh / 2)), 0.85, 3)
    glow_spot(ctx, wx + ww / 2, wy + wh / 2, 500, top, 0.10 + 0.12 * day)
    # desk, lamp, typewriter, a growing paper pile
    dx = 640
    line_art(ctx, lambda c: (c.move_to(dx - 200, GY - 170), c.line_to(dx + 220, GY - 170), c.move_to(dx - 180, GY - 170), c.line_to(dx - 180, GY),
                             c.move_to(dx + 200, GY - 170), c.line_to(dx + 200, GY)), 0.9, 4)
    line_art(ctx, lambda c: (c.move_to(dx + 150, GY - 170), c.line_to(dx + 130, GY - 300), c.line_to(dx + 60, GY - 330),
                             c.move_to(dx + 30, GY - 300), c.line_to(dx + 90, GY - 350)), 0.85, 3.5)
    lamp = 1 - day * 0.7
    g = cairo.LinearGradient(0, GY - 330, 0, GY - 170)
    g.add_color_stop_rgba(0, 1, 0.8, 0.45, 0.4 * lamp); g.add_color_stop_rgba(1, 1, 0.8, 0.45, 0.05 * lamp)
    ctx.save(); ctx.move_to(dx + 40, GY - 320); ctx.line_to(dx + 80, GY - 340); ctx.line_to(dx + 30, GY - 170); ctx.line_to(dx - 140, GY - 170); ctx.close_path(); ctx.set_source(g); ctx.fill(); ctx.restore()
    line_art(ctx, lambda c: (M.rrect(c, dx - 40, GY - 230, 130, 58, 10), c.move_to(dx - 10, GY - 230), c.line_to(dx + 0, GY - 262),
                             c.line_to(dx + 60, GY - 262), c.line_to(dx + 70, GY - 230)), 0.9, 3)
    pile = int(mix(1, 14, clamp(t / (dur * 0.9))))
    for i in range(pile):
        line_art(ctx, lambda c, i=i: (c.move_to(dx + 110 + (i % 2) * 6, GY - 176 - i * 9), c.line_to(dx + 190 + (i % 2) * 6, GY - 176 - i * 9)), 0.8, 3)
    tp = dict(POSES["type"]); tp["el"] += 0.15 * math.sin(gt * 22); tp["el2"] += 0.15 * math.sin(gt * 22 + 1.5)
    tp["head"] += 0.08 * math.sin(gt * 1.1)
    J = figure(ctx, dx - 150, GY - 175, 0.92, tp, 1, 1.0, "young", gt=gt, face=s.get("face", "angry"))
    # chair
    line_art(ctx, lambda c: (c.move_to(dx - 240, GY - 160), c.line_to(dx - 120, GY - 160), c.move_to(dx - 230, GY - 160), c.line_to(dx - 250, GY - 360),
                             c.move_to(dx - 225, GY - 160), c.line_to(dx - 225, GY), c.move_to(dx - 135, GY - 160), c.line_to(dx - 135, GY)), 0.8, 3.5)
    thread(ctx, (J["neck"][0] - 20, J["neck"][1] + 20), (wx + ww / 2 + 40, wy + 40), -40, 0.9, gt, tension=1.0)


def cliff_shape(c, top_y, x_edge):
    c.move_to(x_edge, H + 200); c.line_to(x_edge, top_y + 120)
    c.line_to(x_edge - 14, top_y + 60); c.line_to(x_edge + 6, top_y); c.line_to(W + 50, top_y); c.line_to(W + 50, H + 200); c.close_path()


def shot_cliff(ctx, s, t, dur, gt):
    sky(ctx, (0.04, 0.04, 0.07), (0.02, 0.02, 0.03), (0.06, 0.055, 0.09))
    # lightning flash now and then
    flash = max(0.0, 1 - abs(((gt * 0.7) % 3.1) - 1.2) * 6) if s.get("lightning", True) else 0
    if flash > 0:
        ctx.set_source_rgba(0.8, 0.85, 1, 0.10 * flash); ctx.paint()
    scroll = ease(clamp(t / dur)) * 260                       # camera tilts up while he climbs
    ctx.save(); ctx.translate(0, scroll)
    x_edge = 600
    # rock face with strata
    ctx.save(); ctx.new_path()
    ctx.move_to(x_edge, H + 400)
    for i in range(30):
        yy = H + 400 - i * 90
        ctx.line_to(x_edge + 18 * math.sin(i * 1.7) + 10 * hsh(i, 21), yy)
    ctx.line_to(W + 60, H + 400 - 29 * 90); ctx.line_to(W + 60, H + 400); ctx.close_path()
    g = cairo.LinearGradient(x_edge, 0, W, 0)
    g.add_color_stop_rgb(0, 0.20, 0.20, 0.24); g.add_color_stop_rgb(0.35, 0.10, 0.10, 0.12); g.add_color_stop_rgb(1, 0.04, 0.04, 0.05)
    ctx.set_source(g); ctx.fill_preserve(); ctx.set_source_rgba(1, 1, 1, 0.85); ctx.set_line_width(3); ctx.stroke(); ctx.restore()
    ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.16); ctx.set_line_width(2.4)
    for i in range(22):
        yy = H + 300 - i * 110; xx = x_edge + 60 + hsh(i, 22) * 300
        ctx.move_to(xx, yy); ctx.line_to(xx + 80 + 60 * hsh(i, 23), yy - 30); ctx.line_to(xx + 150, yy - 10)
    ctx.stroke(); ctx.restore()
    # climber
    slip = s.get("slip_at")
    climb_h = mix(0, 360, ease(clamp(t / dur)))
    drop = 0.0; falling = 0.0
    if slip is not None and t > slip:
        q = clamp((t - slip) / 0.55)
        drop = 170 * ease_out(q); falling = 1 - clamp((t - slip - 0.55) / 0.5)
        climb_h = mix(0, 360, ease(clamp(slip / dur))) + mix(0, 110, ease(clamp((t - slip - 0.9) / max(0.3, dur - slip - 0.9))))
    hx = x_edge - 46
    hy = 1240 - climb_h * 0.8 + drop
    ph = gt * 5.5 if not falling else gt * 18
    pose = blend(pose_cycle("climb", ph), pose_cycle("fall", ph), falling * 0.9)
    J = figure(ctx, hx - 20, hy, 1.05, pose, 1, 1.0, "young", gt=gt, face=("shock" if falling > 0.2 else s.get("face", "angry")))
    top_anchor = (x_edge + 10, -400)
    thread(ctx, J["handf"], top_anchor, 0, 1.0, gt, tension=1.0)
    if falling > 0:
        glow_spot(ctx, J["handf"][0], J["handf"][1], 140, GOLD, 0.5 * falling)
        for i in range(8):                                    # rocks falling
            fy = hy + 40 + ((t - slip) * 900 + i * 60) % 700
            ctx.save(); ctx.translate(hx + (hsh(i, 31) - 0.5) * 120, fy); ctx.rotate(gt * 4 + i)
            ctx.rectangle(-8, -6, 16, 12); ctx.set_source_rgba(1, 1, 1, 0.6 * falling); ctx.fill(); ctx.restore()
    ctx.restore()
    rain(ctx, gt, 1.0, 210, 0.35)


def clouds(ctx, y, gt, col_top, col_bot, a=1.0, speed=10, seed=0):
    ctx.save(); ctx.new_path()
    for i in range(16):
        x = (i * 90 + gt * speed + seed * 37) % (W + 220) - 110
        r = 70 + 50 * hsh(i, 41 + seed)
        ctx.new_sub_path(); ctx.arc(x, y + 20 * hsh(i, 42 + seed), r, 0, 6.3)
    ctx.rectangle(-50, y + 20, W + 100, H - y)
    g = cairo.LinearGradient(0, y - 120, 0, y + 200)
    g.add_color_stop_rgba(0, col_top[0], col_top[1], col_top[2], a); g.add_color_stop_rgba(1, col_bot[0], col_bot[1], col_bot[2], a)
    ctx.set_source(g); ctx.fill(); ctx.restore()


def shot_summit(ctx, s, t, dur, gt):
    # our sunset palette: purple night -> orange -> gold
    sky(ctx, (0.10, 0.05, 0.16), (0.98, 0.62, 0.30), (0.55, 0.22, 0.30))
    for i in range(70):                                         # stars in the purple
        x, y = hsh(i, 51) * W, hsh(i, 52) * 700
        tw_ = 0.5 + 0.5 * math.sin(gt * 2 + i)
        ctx.arc(x, y, 1.2 + hsh(i, 53) * 1.6, 0, 6.3); ctx.set_source_rgba(1, 1, 1, 0.4 * tw_ * (1 - y / 900)); ctx.fill()
    sx, sy = 330, 1180
    glow_spot(ctx, sx, sy, 520, (1, 0.75, 0.4), 0.55)
    ctx.arc(sx, sy, 120, 0, 6.3); ctx.set_source_rgba(1, 0.88, 0.6, 0.9); ctx.fill()
    for i in range(5):                                           # soft bokeh
        bx, by = 200 + hsh(i, 54) * 700, 900 + hsh(i, 55) * 300
        glow_spot(ctx, bx, by, 60 + 60 * hsh(i, 56), (1, 0.85, 0.6), 0.12)
    clouds(ctx, 1240, gt, (0.98, 0.70, 0.48), (0.55, 0.30, 0.35), 0.9, 8, 0)
    clouds(ctx, 1330, gt, (0.75, 0.42, 0.40), (0.25, 0.12, 0.20), 1.0, 14, 3)
    # the summit (right), black rock with a rim of light
    top_y = 1150; x_edge = 560
    ctx.save(); ctx.new_path(); cliff_shape(ctx, top_y, x_edge); ctx.set_source_rgb(*INK); ctx.fill_preserve()
    ctx.set_source_rgba(1, 0.85, 0.6, 0.9); ctx.set_line_width(3); ctx.stroke(); ctx.restore()
    reveal = s.get("reveal_at", 1.6)
    up = ease(clamp(t / max(0.8, reveal)))                       # young one climbs over the edge
    # old Grandpa pulls hand over hand
    ox = 820
    pull_pose = pose_cycle("pullc", gt * 5) if up < 1 else blend(pose_cycle("pullc", gt * 5), POSES["stand"], ease(clamp((t - reveal) / 0.5)))
    Jo = figure(ctx, ox, top_y - 126 * 0.9, 0.9, pull_pose, -1, 1.0, "old", gt=gt)
    yx = mix(x_edge - 50, 660, ease(clamp((up - 0.6) / 0.4)))
    yy = mix(top_y + 160, top_y - 126 * 0.86, ease(up))
    if up < 0.7:
        ypose = pose_cycle("climb", gt * 6)
    else:
        ypose = blend(pose_cycle("climb", gt * 6), POSES["stand"] if t < reveal + 0.3 else POSES["cheer"], ease(clamp((up - 0.7) / 0.3)))
    Jy = figure(ctx, yx, yy, 0.86, ypose, 1, 1.0, "young", gt=gt, face="happy" if up >= 1 else "angry")
    if up < 1:
        thread(ctx, Jy["handf"], Jo["handf"], 0, 1.0, gt, tension=1.0)
    else:
        thread(ctx, Jy["handf"], Jo["handf"], 70, 1.0, gt, tension=0.3)
    ra = ease(clamp((t - reveal) / 0.4))
    if ra > 0:
        E.pill(ctx, s.get("tag_old", "ME, TODAY"), ox, top_y - 330, ra, 24, GOLD)
        E.pill(ctx, s.get("tag", "ME, 1968"), yx, top_y - 330, ra, 24)


def shot_steps(ctx, s, t, dur, gt):
    """Two people climb giant steps out of a grey crowd: one boosts, the other pulls up (owner ref 2026-12-14
    'make this, but with Grandma'). "pair": ["young", "grandma"], "steps": [0, 2] which steps this scene climbs,
    "home_at": a lit little house waits at the top, "rain": true, "crowd": true"""
    sky(ctx, (0.03, 0.03, 0.05), (0.015, 0.015, 0.02), (0.05, 0.045, 0.07))
    sw, sh_ = 300, 255
    x0, y0 = 150, GY
    st = s.get("steps", [0, 1])
    n_cl = max(1, st[1] - st[0])
    prog = clamp(t / (dur * 0.92)) * n_cl
    k_i = min(n_cl - 1, int(prog)); u = prog - k_i
    if t >= dur * 0.92:
        k_i, u = n_cl - 1, 1.0
    base_step = st[0] + k_i
    stf = mix(st[0], st[1], ease(clamp(t / dur)))
    cam_x = max(0.0, x0 + stf * sw - 330)
    cam_y = max(0.0, stf * sh_ - 60)
    ctx.save(); ctx.translate(-cam_x, cam_y)
    def top(kk):
        return x0 + kk * sw, y0 - kk * sh_
    # the crowd that stays at the bottom
    if s.get("crowd", True):
        for i in range(26):
            cx = -300 + i * 52 + (i % 2) * 20; cy = GY + 30 + (i % 3) * 30
            figure(ctx, cx, cy - 126 * 0.62, 0.62, pose_cycle("stand", 0) | {"head": -0.3 + 0.1 * math.sin(gt + i)}, 1 if i % 4 else -1, 0.8, "pawn", gt=gt, dim=True)
    for kk in range(0, 8):
        bx, by = top(kk)
        g = cairo.LinearGradient(bx, by, bx + sw, by + sh_ * 3)
        g.add_color_stop_rgb(0, 0.17, 0.17, 0.2); g.add_color_stop_rgb(1, 0.05, 0.05, 0.06)
        ctx.save(); ctx.rectangle(bx + sw * 0.0, by, sw * 8, sh_ * 8); ctx.set_source(g); ctx.fill(); ctx.restore()
        line_art(ctx, lambda c, bx=bx, by=by: (c.move_to(bx, by + sh_), c.line_to(bx, by), c.line_to(bx + sw, by)), 0.9, 3)
        # glowing edge strip like a lit stair nose
        ctx.save(); ctx.rectangle(bx + 10, by + 10, sw - 30, 6); ctx.set_source_rgba(1, 0.92, 0.75, 0.7); ctx.fill(); ctx.restore()
        glow_spot(ctx, bx + sw / 2, by + 14, 130, (1, 0.9, 0.7), 0.10)
    if s.get("home_at") is not None:
        ha = ease(clamp((t - s["home_at"]) / 0.8))
        hx, hy = top(st[1] + 1)
        hx += 60
        glow_spot(ctx, hx + 60, hy - 90, 420, (1, 0.8, 0.45), 0.35 * ha)
        line_art(ctx, lambda c: (c.move_to(hx - 40, hy), c.line_to(hx - 40, hy - 150), c.line_to(hx + 60, hy - 240), c.line_to(hx + 160, hy - 150),
                                 c.line_to(hx + 160, hy)), ha, 4, (1, 0.9, 0.7))
        ctx.save(); ctx.rectangle(hx - 10, hy - 120, 50, 50); ctx.rectangle(hx + 80, hy - 120, 50, 50)
        ctx.set_source_rgba(1, 0.8, 0.45, 0.9 * ha); ctx.fill(); ctx.restore()
    a_who, b_who = (s.get("pair") or ["young", "grandma"])[:2]
    k = 1.12
    sx, sy = top(base_step)
    nx, ny = top(base_step + 1)
    if u < 0.5:                         # A boosts, B climbs up A's hands
        q = ease(u / 0.5)
        Ja = figure(ctx, nx - 70, sy - 126 * k * 0.8, k, POSES["boost"], 1, 1.0, a_who, gt=gt, face="angry")
        bx_ = mix(nx - 40, nx + 50, q); by_ = mix(sy - 126 * k - 60, ny - 126 * k, q)
        pose = blend(pose_cycle("climb", gt * 7), POSES["stand"], ease(clamp((q - 0.75) / 0.25)))
        figure(ctx, bx_, by_, k, pose, 1, 1.0, b_who, gt=gt, face="angry")
    else:                               # B kneels on top and pulls A up
        q = ease((u - 0.5) / 0.5)
        Jb = figure(ctx, nx + 70, ny - 66 * k, k, POSES["kneelreach"], -1, 1.0, b_who, gt=gt, face="happy" if q > 0.9 else "angry")
        ax_ = mix(nx - 40, nx + 170, ease(clamp((q - 0.55) / 0.45))); ay_ = mix(sy - 126 * k - 20, ny - 126 * k, q)
        pose = blend(POSES["hang"], POSES["stand"], ease(clamp((q - 0.6) / 0.4)))
        Ja = figure(ctx, ax_, ay_, k, pose, 1, 1.0, a_who, gt=gt, face="angry")
        thread(ctx, Jb["handf"], Ja["handf"], 10, 0.9, gt, tension=1.0, pulses=False, width=3)
    ctx.restore()
    if s.get("rain"):
        rain(ctx, gt, 0.9, 170, 0.28)


DRAW = {"steps": shot_steps, "chair": shot_chair, "couch": shot_couch, "letgo": shot_letgo, "desk": shot_desk, "cliff": shot_cliff, "summit": shot_summit}


# ================================================================ overlays
def karaoke(ctx, line, t, dur, a=1.0):
    """words light up while they are said; *a few words* = the gold key phrase (spans may cover several words)."""
    if not line:
        return
    toks, on_span = [], False
    for wd in line.split(" "):
        st = wd.startswith("*"); en = wd.rstrip(".,!?:;'\"").endswith("*") or wd.endswith("*")
        if st:
            on_span = True
        toks.append((wd.replace("*", ""), on_span))
        if en and on_span:
            on_span = False
    ctx.save(); ctx.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    size, ksize, maxw = 48, 64, 900
    sp = 14
    lines = [[]]; wcur = 0
    for wd, key in toks:
        ctx.set_font_size(ksize if key else size)
        ww = ctx.text_extents(wd).x_advance
        if wcur + ww > maxw and lines[-1]:
            lines.append([]); wcur = 0
        lines[-1].append((wd, ww, ksize if key else size, key)); wcur += ww + sp
    y = 300; n = len(toks); i = 0; speed = max(0.6, dur * 0.7)
    for ln in lines:
        tw = sum(w for _, w, _, _ in ln) + sp * (len(ln) - 1)
        x = W / 2 - tw / 2; lh = max(z for _, _, z, _ in ln)
        for wd, ww, z, key in ln:
            on = clamp((t - 0.1 - i / n * speed) / 0.15)
            ctx.set_font_size(z); ctx.move_to(x, y + lh * 0.8)
            if key:
                ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], a * (0.25 + 0.75 * on))
            else:
                c = 0.42 + 0.58 * on; ctx.set_source_rgba(c, c, c, a)
            ctx.show_text(wd)
            if key and on > 0:
                ctx.rectangle(x, y + lh * 0.95, (ww + (sp if wd != ln[-1][0] else 0)) * on, 5); ctx.set_source_rgba(GOLD[0], GOLD[1], GOLD[2], a); ctx.fill()
            x += ww + sp; i += 1
        y += lh * 1.15
    ctx.restore()



def stamp(ctx, st, t):
    q = clamp((t - st.get("at", 1.0)) / 0.25)
    if q <= 0:
        return
    sc = mix(2.2, 1.0, ease_out(q)); a = q
    cx, cy = st.get("x", 540), st.get("y", 1560 if False else 1000)
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(-0.12); ctx.scale(sc, sc)
    ctx.select_font_face(M.DISPLAY, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); ctx.set_font_size(86)
    txt = st["text"].upper(); e = ctx.text_extents(txt)
    w = e.width + 70
    if st.get("sub"):
        ctx.save(); ctx.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(34)
        w = max(w, ctx.text_extents(st["sub"]).width + 70); ctx.restore()
    h = 130 if not st.get("sub") else 170
    red = (0.95, 0.30, 0.28)
    ctx.set_source_rgba(0.02, 0.02, 0.02, 0.75 * a); M.rrect(ctx, -w / 2, -h / 2, w, h, 14); ctx.fill()
    ctx.set_source_rgba(*red, a); ctx.set_line_width(7); M.rrect(ctx, -w / 2, -h / 2, w, h, 14); ctx.stroke()
    ctx.move_to(-e.width / 2 - e.x_bearing, (-10 if st.get("sub") else 30)); ctx.show_text(txt)
    if st.get("sub"):
        ctx.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(34)
        e2 = ctx.text_extents(st["sub"]); ctx.move_to(-e2.width / 2 - e2.x_bearing, 56); ctx.show_text(st["sub"])
    ctx.restore()


def counter(ctx, c, t, dur):
    q = ease_out(clamp((t - 0.2) / (dur * 0.75)))
    v = mix(float(c.get("from", 0)), float(c.get("to", 100)), q)
    M.label(ctx, c.get("label", ""), 760, 700, 24, 0.9, M.SOFT)
    M.display(ctx, M.fmt_num(v, c.get("prefix", ""), c.get("suffix", "")), 760, 790, 84, 1.0, maxw=380)


def draw(ctx, scene, t, dur, style, gt):
    ctx.set_source_rgb(0, 0, 0); ctx.paint()
    sh = scene.get("shot", "chair")
    ctx.save(); _cam(ctx, scene, t, dur)
    DRAW.get(sh, shot_chair)(ctx, scene, t, dur, gt)
    ctx.restore()
    if scene.get("drop"):                   # the turn lands on the music drop: white flash + a camera punch
        fq = clamp(t / 0.35)
        if fq < 1:
            ctx.set_source_rgba(1, 0.95, 0.85, 0.55 * (1 - fq) ** 2); ctx.paint()
    vignette(ctx, 0.7)
    # dark band behind the words so they always read
    g = cairo.LinearGradient(0, 150, 0, 640)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.55); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g); ctx.rectangle(0, 0, W, 640); ctx.fill()
    if scene.get("pill"):
        E.pill(ctx, scene["pill"], W / 2, 236, ease(clamp(t / 0.3)), 22)
    if scene.get("title"):
        for i, ln in enumerate(scene["title"]):
            M.display(ctx, ln, W / 2, 380 + i * 92, 78, 1.0 if scene.get("hook") else ease(t / 0.4), maxw=980)
    elif scene.get("line") and not scene.get("punch"):
        karaoke(ctx, scene["line"], t, dur, 1.0)
    if scene.get("punch"):
        for i, ln in enumerate(scene["punch"]):
            a = ease((t - scene.get("punch_at", 0.3) - i * 0.7) / 0.45)
            if a > 0:
                M.display(ctx, ln, W / 2, 360 + i * 80, 62, a, maxw=980)
    if scene.get("slogan"):
        sa = ease((t - scene.get("slogan_at", 1.4)) / 0.5); n = len(scene.get("punch") or [])
        for i, ln in enumerate(scene["slogan"]):
            if sa > 0:
                M.display(ctx, ln, W / 2, 380 + n * 80 + 40 + i * 70, 56, sa, maxw=940)
    if scene.get("counter"):
        counter(ctx, scene["counter"], t, dur)
    if scene.get("stamp"):
        stamp(ctx, scene["stamp"], t)
    if scene.get("tag") and sh not in ("summit",):
        E.pill(ctx, scene["tag"], 540, 600, ease(clamp((t - 0.3) / 0.3)), 22, GOLD)
    if scene.get("say"):
        M.say_bubble(ctx, scene["say"], 120, 900, ease((t - scene.get("say_at", 0.4)) / 0.35))
    if scene.get("note"):
        M.note(ctx, scene["note"], 0.8)


def sfx_events(scene, dur, first=False):
    ev = [(0.02, "boom", 0.5)] if scene.get("hook") else []
    if scene.get("drop"):
        ev.append((0.0, "boom", 0.55))
    sh = scene.get("shot", "chair")
    if sh in ("letgo", "cliff"):
        ev.append((0.05, "rise", 0.12))
    if sh == "letgo":
        ev += [(x + 0.1, "whoosh", 0.22) for x in (scene.get("letgo") or [])]
        ev += [(0.1 + i * 0.5, "step", 0.1) for i in range(int(dur / 0.5))]
    if sh == "couch" and scene.get("rise_at") is not None:
        ev.append((scene["rise_at"], "whoosh", 0.25))
    if sh == "desk":
        ev += [(0.1 + i * 0.12, "tick", 0.06) for i in range(int(dur / 0.12))]
    if sh == "cliff":
        ev += [(0.2 + i * 0.45, "step", 0.12) for i in range(int(dur / 0.45))]
        if scene.get("slip_at") is not None:
            ev += [(scene["slip_at"], "whoosh", 0.35), (scene["slip_at"] + 0.55, "boom", 0.35)]
    if sh == "steps":
        st = scene.get("steps", [0, 1]); n = max(1, st[1] - st[0])
        ev += [((i + 0.5) * dur * 0.92 / n, "whoosh", 0.18) for i in range(n)] + [((i + 0.98) * dur * 0.92 / n, "step", 0.25) for i in range(n)]
    if sh == "summit":
        ev += [(0.3, "rise", 0.25), (scene.get("reveal_at", 1.6), "chime", 0.45), (scene.get("reveal_at", 1.6) + 0.05, "sparkle", 0.35)]
    if sh == "chair" and scene.get("thread_at") is not None:
        ev.append((scene["thread_at"], "sparkle", 0.35))
    if scene.get("stamp"):
        ev.append((scene["stamp"].get("at", 1.0) + 0.2, "boom", 0.4))
    if scene.get("counter"):
        ev.append((0.2, "rise", 0.2))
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
        if s.get("shot", "chair") not in SHOTS: errs.append(p + "rope shot, one of " + ", ".join(SHOTS))
        if len(s.get("say", "")) > 60: errs.append(p + "rope say max 60 chars")
        if len(s.get("line", "")) > 90: errs.append(p + "rope line max 90 chars")
        if s.get("say") and s.get("shot", "chair") != "chair": errs.append(p + "rope say only in chair shots (Grandpa is there)")
        for kk in ("say", "line"):
            if E._bad(s.get(kk, "")): errs.append(p + "rope %s: swear words must be masked (sh*t, d*mn, h*ll)" % kk)
