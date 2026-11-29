"""Hilltop storytelling scene: grandpa and grandchild sit on a hill from behind, at sunset,
grandpa's arm around the child (same figures as the TimeGlass profile picture).
Used by scene type "tell" in grandpa_engine: grandpa starts telling, a thought cloud rises from
his head and grows until the story fills the screen."""
import math, cairo
SIL = (0.035, 0.03, 0.04)
def _gp_paths(ctx):
    # local units: grandpa sitting height 300, origin = seat centre, y up negative
    ctx.fill()
    ctx.move_to(-90,0)
    ctx.curve_to(-88,-28,-70,-44,-66,-72)          # hip -> waist
    ctx.curve_to(-62,-112,-72,-150,-66,-172)       # back side up
    ctx.curve_to(-58,-192,-34,-200,-16,-204)       # sloping shoulder to neck
    ctx.line_to(16,-204)
    ctx.curve_to(34,-200,58,-192,66,-172)
    ctx.curve_to(72,-150,62,-112,66,-72)
    ctx.curve_to(70,-44,88,-28,92,0); ctx.close_path()
    # left arm hanging alongside the body, hand resting on knee
    ctx.fill()
    ctx.move_to(-56,-182); ctx.curve_to(-82,-170,-88,-120,-84,-70)
    ctx.curve_to(-82,-44,-70,-34,-56,-44); ctx.line_to(-56,-182); ctx.close_path()
    # neck
    ctx.fill()
    ctx.rectangle(-15,-222,30,24)
    # head: slightly egg-shaped, set a little low (hunched)
    ctx.fill()
    ctx.new_sub_path(); ctx.save(); ctx.translate(0,-242); ctx.scale(1,1.1); ctx.arc(0,0,32,0,2*math.pi); ctx.restore()
    ctx.fill()
    ctx.new_sub_path(); ctx.arc(-32,-240,6.5,0,2*math.pi); ctx.new_sub_path(); ctx.arc(32,-240,6.5,0,2*math.pi)
    # arm around child: lowered upper arm, elbow down by his side, forearm across the
    # child's back, hand resting on the child's far shoulder
    def bez(p0,p1,p2,p3,t):
        u=1-t; return (u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0], u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1])
    segs=(((54,-178),(78,-170),(92,-146),(98,-114),15,13),   # upper arm, hanging down-out
          ((98,-114),(120,-96),(160,-96),(192,-98),13,11)) # forearm across child's back
    for p0,p1,p2,p3,r0,r1 in segs:
        for i in range(41):
            t=i/40; x,y=bez(p0,p1,p2,p3,t)
            ctx.fill(); ctx.new_sub_path(); ctx.arc(x,y,r0+(r1-r0)*t,0,2*math.pi)
    # hand cupping the far shoulder
    ctx.fill(); ctx.new_sub_path(); ctx.save(); ctx.translate(198,-100); ctx.rotate(-0.5); ctx.scale(1.25,0.85); ctx.arc(0,0,12,0,2*math.pi); ctx.restore()

def _ch_paths(ctx):
    # child, local height 200, slight lean toward grandpa (left)
    ctx.fill()
    ctx.move_to(-44,0); ctx.curve_to(-44,-30,-36,-55,-36,-80); ctx.curve_to(-36,-104,-30,-120,-10,-124)
    ctx.line_to(12,-124); ctx.curve_to(32,-120,38,-104,38,-80); ctx.curve_to(38,-55,44,-30,46,0); ctx.close_path()
    ctx.fill()
    ctx.rectangle(-11,-140,22,22)
    ctx.fill()
    ctx.new_sub_path(); ctx.arc(-4,-164,33,0,2*math.pi)
    ctx.fill()
    ctx.new_sub_path(); ctx.arc(-37,-162,6,0,2*math.pi); ctx.new_sub_path(); ctx.arc(29,-162,6,0,2*math.pi)
    # hair: few soft tufts on top
    ctx.fill()
    for dx,dy in ((-20,-192),(-6,-198),(10,-194)):
        ctx.fill()
        ctx.move_to(dx-8,dy+8); ctx.curve_to(dx-4,dy-6,dx+4,dy-8,dx+8,dy+6); ctx.close_path()

def _draw(ctx,x,base,s,paths,rim,rimdx):
    for pass_ in (0,1):
        ctx.save(); ctx.translate(x,base); ctx.scale(s,s)
        if pass_==0:
            if not rim: ctx.restore(); continue
            ctx.translate(rimdx,-2.2); ctx.set_source_rgba(*rim,0.95)
        else: ctx.set_source_rgb(*SIL)
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING); paths(ctx); ctx.fill(); ctx.restore()

def grandpa_back(ctx,x,base,h,rim=None,rimdx=2.5,straps=None):
    s=h/300.0; _draw(ctx,x,base,s,_gp_paths,rim,rimdx)
    if straps:
        ctx.save(); ctx.translate(x,base); ctx.scale(s,s)
        ctx.set_source_rgba(*straps,0.35); ctx.set_line_width(5); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-30,-200); ctx.curve_to(-20,-168,0,-130,12,-96); ctx.stroke()
        ctx.fill()
        ctx.move_to(30,-200); ctx.curve_to(20,-168,0,-130,-12,-96); ctx.stroke()
        ctx.restore()

def child_back(ctx,x,base,h,rim=None,rimdx=2.5):
    s=h/200.0; _draw(ctx,x,base,s,_ch_paths,rim,rimdx)


import random

RIM = (1, 0.78, 0.45)
# layout for 1080x1920
HZ, SEAT, FH = 1060, 1520, 540
FX = 540 - 30 * FH / 118
SUNX = 640


def _lin(y0, y1, stops):
    g = cairo.LinearGradient(0, y0, 0, y1)
    for o, c in stops:
        g.add_color_stop_rgb(o, *c)
    return g


def _glow(ctx, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()


def head_pos():
    """grandpa's head centre in frame coordinates"""
    s = FH / 300.0
    return FX, SEAT + 6 * FH / 118 - 242 * s


def background(W=1080, H=1920):
    """everything but the moving birds, drawn once per video"""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
    hz, seat, fh, fx, sunx = HZ, SEAT, FH, FX, SUNX
    ctx.set_source(_lin(0, hz, [(0, (0.06, 0.04, 0.13)), (0.45, (0.30, 0.12, 0.30)), (0.75, (0.85, 0.36, 0.30)), (0.92, (1, 0.62, 0.32)), (1, (1, 0.82, 0.52))]))
    ctx.rectangle(0, 0, W, hz + 5); ctx.fill()
    rs = random.Random(4)
    for _ in range(int(W * hz / 5000)):
        ctx.set_source_rgba(1, 1, 1, rs.uniform(0.2, 0.8)); ctx.arc(rs.uniform(0, W), rs.uniform(0, hz * 0.45), rs.uniform(0.8, 2.6), 0, 2 * math.pi); ctx.fill()
    sr = fh * 0.33
    _glow(ctx, sunx, hz, max(W, H) * 0.45, (1, 0.7, 0.4), 0.5)
    _glow(ctx, sunx, hz, sr * 2.6, (1, 0.92, 0.65), 0.7)
    ctx.set_source_rgb(1, 0.92, 0.66); ctx.arc(sunx, hz, sr, math.pi, 2 * math.pi); ctx.fill()
    span = seat - hz
    layers = ((hz, 0.10, 1.0, (0.72, 0.38, 0.38)), (hz + span * 0.18, 0.16, 2.6, (0.50, 0.22, 0.30)),
              (hz + span * 0.40, 0.18, 0.3, (0.30, 0.12, 0.21)), (hz + span * 0.62, 0.16, 4.0, (0.17, 0.07, 0.13)))
    for yb, amp, ph, c in layers:
        ctx.set_source_rgb(*c); ctx.move_to(0, H)
        for xx in range(0, W + 11, 8):
            ctx.line_to(xx, yb - span * amp * (0.5 + 0.5 * math.sin(xx / W * 9 * (1 + ph * 0.1) + ph)))
        ctx.line_to(W, H); ctx.close_path(); ctx.fill()

    def hillpath():
        ctx.move_to(0, H); ctx.line_to(0, seat + fh * 0.35)
        ctx.curve_to(fx - fh * 1.2, seat + fh * 0.02, fx - fh * 0.3, seat - fh * 0.06, fx + fh * 0.2, seat - fh * 0.05)
        ctx.curve_to(fx + fh * 0.9, seat - fh * 0.04, W - fh * 0.4, seat + fh * 0.2, W, seat + fh * 0.42); ctx.line_to(W, H); ctx.close_path()
    hillpath(); ctx.set_source_rgb(*SIL); ctx.fill()
    hillpath(); ctx.set_source_rgba(*RIM, 0.35); ctx.set_line_width(max(1.5, fh * 0.006)); ctx.stroke()
    rg = random.Random(5); ctx.set_source_rgb(*SIL); ctx.set_line_width(max(1.2, fh * 0.005))
    for i in range(60):
        gx = rg.uniform(fx - fh * 1.4, fx + fh * 1.2); t = (gx - fx) / fh
        gy = seat - fh * 0.05 + fh * 0.12 * t * t
        for k in range(3):
            ctx.move_to(gx, gy + 2); ctx.line_to(gx + rg.uniform(-1, 1) * fh * 0.02, gy - rg.uniform(0.02, 0.05) * fh); ctx.stroke()
    r = fh / 118; gs = fh / 300; cs = fh * 0.56 / 200
    child_back(ctx, fx + 150 * gs + 22 * cs, seat + 6 * r, fh * 0.56, rim=RIM)
    grandpa_back(ctx, fx, seat + 6 * r, fh, rim=RIM, straps=RIM)
    surf.flush()
    return surf


def birds(ctx, gt):
    ctx.set_source_rgb(*SIL); ctx.set_line_width(4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    rb = random.Random(9); bs = FH * 0.03
    for i in range(4):
        bx = SUNX + rb.uniform(-FH * 0.9, FH * 0.4) + gt * 14 * (1 + i * 0.2); by = HZ - FH * rb.uniform(0.55, 0.95)
        fl = math.sin(gt * 7 + i * 1.7) * 0.5
        ctx.move_to(bx - bs, by - bs * (0.5 + fl)); ctx.line_to(bx, by); ctx.line_to(bx + bs, by - bs * (0.5 + fl)); ctx.stroke()
