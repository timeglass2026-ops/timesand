"""TimeGlass storytelling room (user concept 2026-11-29 13:42):
grandpa, an all-black silhouette (clothes, beard, everything), rocks in a rocking chair and tells a story to his
grandchild, who sits on the floor in front of him and looks up. Behind them a big window with the purple-orange
sunset valley. The story opens from a thought cloud over grandpa's head; at the end the picture comes back here and
the grandchild understands the lesson.

    bg = background()                      # once per video
    head = draw(ctx, bg, t, talk, understand)   # every frame, returns grandpa's head (x, y)
"""
import math, random
import cairo

W, H = 1080, 1920
SIL = (0.035, 0.03, 0.04)
FLOOR = 1430
WIN = (90, 330, 900, 1010)          # x, y, w, h of the window
GX, CX = 330, 760                  # grandpa chair centre, child position
GH = 1.18                           # grandpa scale (local units -> px)
CH = 1.05                           # child scale


def _lin(y0, y1, stops):
    g = cairo.LinearGradient(0, y0, 0, y1)
    for o, c in stops:
        g.add_color_stop_rgba(o, *c) if len(c) == 4 else g.add_color_stop_rgb(o, *c)
    return g


def _glow(ctx, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill()


def background():
    """room + window view, without the people (they move)"""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
    # wall: deep purple, warmer near the window
    ctx.set_source(_lin(0, H, [(0, (0.07, 0.04, 0.10)), (0.5, (0.16, 0.08, 0.17)), (1, (0.05, 0.03, 0.06))])); ctx.paint()
    x, y, w, h = WIN
    # window view: sunset sky, sun, valley layers
    ctx.save(); ctx.rectangle(x, y, w, h); ctx.clip()
    hz = y + h * 0.66
    ctx.set_source(_lin(y, hz, [(0, (0.10, 0.06, 0.20)), (0.42, (0.36, 0.13, 0.31)), (0.74, (0.90, 0.40, 0.27)), (0.92, (1, 0.64, 0.34)), (1, (1, 0.82, 0.52))]))
    ctx.rectangle(x, y, w, h); ctx.fill()
    rs = random.Random(4)
    for _ in range(70):
        ctx.set_source_rgba(1, 1, 1, rs.uniform(0.2, 0.7)); ctx.arc(rs.uniform(x, x + w), rs.uniform(y, y + h * 0.3), rs.uniform(0.8, 2.2), 0, 2 * math.pi); ctx.fill()
    sx = x + w * 0.58
    _glow(ctx, sx, hz, w * 0.7, (1, 0.7, 0.4), 0.45)
    _glow(ctx, sx, hz, 260, (1, 0.92, 0.65), 0.7)
    ctx.set_source_rgb(1, 0.92, 0.66); ctx.arc(sx, hz, 120, math.pi, 2 * math.pi); ctx.fill()
    span = y + h - hz
    for yb, amp, ph, c in ((hz, 0.25, 1.0, (0.72, 0.38, 0.38)), (hz + span * 0.3, 0.35, 2.6, (0.50, 0.22, 0.30)),
                           (hz + span * 0.6, 0.35, 0.3, (0.30, 0.12, 0.21))):
        ctx.set_source_rgb(*c); ctx.move_to(x, y + h)
        for xx in range(int(x), int(x + w) + 11, 8):
            ctx.line_to(xx, yb - span * amp * (0.5 + 0.5 * math.sin((xx - x) / w * 7 * (1 + ph * 0.1) + ph)))
        ctx.line_to(x + w, y + h); ctx.close_path(); ctx.fill()
    ctx.restore()
    # warm light spilling into the room
    _glow(ctx, x + w * 0.58, y + h * 0.66, 900, (1, 0.6, 0.35), 0.28)
    # window frame and cross bars (black)
    ctx.set_source_rgb(*SIL); ctx.set_line_width(26); ctx.rectangle(x, y, w, h); ctx.stroke()
    ctx.set_line_width(14); ctx.move_to(x + w / 2, y); ctx.line_to(x + w / 2, y + h); ctx.stroke()
    ctx.move_to(x, y + h * 0.42); ctx.line_to(x + w, y + h * 0.42); ctx.stroke()
    ctx.rectangle(x - 40, y + h + 6, w + 80, 26); ctx.fill()           # sill
    # curtains
    for cx0, d in ((x - 10, 1), (x + w + 10, -1)):
        ctx.move_to(cx0 - d * 60, y - 60); ctx.line_to(cx0 + d * 70, y - 60)
        ctx.curve_to(cx0 + d * 40, y + h * 0.4, cx0 + d * 90, y + h * 0.8, cx0 + d * 50, FLOOR)
        ctx.line_to(cx0 - d * 60, FLOOR); ctx.close_path(); ctx.fill()
    ctx.rectangle(x - 90, y - 76, w + 180, 18); ctx.fill()            # curtain rod
    # floor
    ctx.set_source(_lin(FLOOR, H, [(0, (0.10, 0.05, 0.09)), (1, (0.02, 0.01, 0.02))])); ctx.rectangle(0, FLOOR, W, H - FLOOR); ctx.fill()
    ctx.set_source_rgba(1, 0.7, 0.45, 0.25); ctx.set_line_width(2); ctx.move_to(0, FLOOR); ctx.line_to(W, FLOOR); ctx.stroke()
    # rug
    ctx.save(); ctx.translate(560, FLOOR + 70); ctx.scale(430, 52)
    ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(0.35, 0.12, 0.20, 0.55); ctx.fill()
    surf.flush()
    return surf


def _upper_body(ctx, talk_nod):
    """torso + head (flat cap, big nose, full beard), local units, hip at (0, 0), facing +x"""
    ctx.move_to(-38, 10); ctx.curve_to(-55, -80, -48, -160, -16, -196); ctx.line_to(32, -200)
    ctx.curve_to(58, -160, 54, -80, 44, 10); ctx.close_path(); ctx.fill()
    ctx.save(); ctx.translate(18, -205); ctx.rotate(math.radians(talk_nod)); ctx.translate(-18, 205)
    ctx.rectangle(4, -215, 30, 25); ctx.fill()                                   # neck
    ctx.arc(24, -245, 44, 0, 2 * math.pi); ctx.fill()                            # head
    ctx.move_to(64, -250); ctx.line_to(80, -228); ctx.line_to(62, -224); ctx.close_path(); ctx.fill()    # nose
    ctx.move_to(14, -246); ctx.line_to(68, -224); ctx.curve_to(82, -196, 74, -162, 50, -150); ctx.curve_to(28, -142, 6, -164, -2, -204); ctx.close_path(); ctx.fill()  # beard
    ctx.move_to(-24, -265); ctx.curve_to(-16, -305, 56, -310, 68, -275); ctx.line_to(90, -268); ctx.line_to(66, -259); ctx.line_to(-24, -257); ctx.close_path(); ctx.fill()  # flat cap
    ctx.restore()


def grandpa_rocking(ctx, t, talk=0.0):
    """rocking chair + seated grandpa, all black. Returns the head centre in frame coordinates."""
    rock = math.radians(2.6 * math.sin(t * 1.5))
    k = GH
    ctx.save()
    ctx.translate(GX, FLOOR); ctx.scale(k, k)
    ctx.rotate(rock)
    ctx.set_source_rgb(*SIL); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    # rockers + chair
    ctx.set_line_width(14)
    ctx.move_to(-170, -40); ctx.curve_to(-90, 6, 90, 6, 180, -34); ctx.stroke()
    ctx.set_line_width(12)
    for x0, x1 in ((-80, -86), (95, 100)):
        ctx.move_to(x0, -250); ctx.line_to(x1, -8); ctx.stroke()
    ctx.set_line_width(22); ctx.move_to(-95, -250); ctx.line_to(120, -250); ctx.stroke()           # seat
    ctx.set_line_width(16); ctx.move_to(-92, -250); ctx.line_to(-140, -640); ctx.stroke()          # back post
    ctx.set_line_width(10)
    for yy in (-560, -470, -380):
        bx = -92 + (-140 + 92) * (-yy - 250) / 390.0
        ctx.move_to(bx, yy); ctx.line_to(bx + 26, yy + 4); ctx.stroke()
    ctx.set_line_width(12); ctx.move_to(-110, -390); ctx.line_to(100, -380); ctx.stroke()          # armrest
    ctx.move_to(100, -380); ctx.line_to(104, -250); ctx.stroke()
    # grandpa: legs, upper body, arm
    hip = (-20, -275)
    ctx.set_line_width(46); ctx.move_to(*hip); ctx.line_to(125, -272); ctx.stroke()               # thigh
    ctx.set_line_width(40); ctx.move_to(125, -272); ctx.line_to(140, -30); ctx.stroke()           # shin
    ctx.rectangle(120, -26, 72, 26); ctx.fill()                                                    # shoe
    ctx.save(); ctx.translate(*hip); ctx.rotate(math.radians(8))                                   # slight forward lean
    nod = 2.5 * math.sin(t * 1.2) + 4 * talk
    _upper_body(ctx, nod)
    ctx.restore()
    # arm: resting on the knee, lifts a little while he talks
    g = talk
    sh = (20, -440); el = (55 + 10 * g, -345 - 20 * g); hand = (125 + 25 * g, -295 - 80 * g + 10 * math.sin(t * 4) * g)
    ctx.set_line_width(32); ctx.move_to(*sh); ctx.line_to(*el); ctx.line_to(*hand); ctx.stroke()
    ctx.arc(hand[0] + 8, hand[1], 17, 0, 2 * math.pi); ctx.fill()
    # head position in frame coordinates
    ux, uy = ctx.user_to_device(*_rot((24, -245), math.radians(8), hip))
    ctx.restore()
    return ux, uy


def _rot(p, a, origin):
    x, y = p; c, s = math.cos(a), math.sin(a)
    return origin[0] + x * c - y * s, origin[1] + x * s + y * c


def child_listening(ctx, t, understand=0.0, phone=0.0, phone_down=False):
    """grandchild sitting on the floor, hugging the knees, looking up at grandpa (facing -x). All black.
    understand 0..1: he sits up, lifts his head and a warm light appears over him (he got the lesson).
    phone 0..1: he is looking down at a glowing phone in his hands instead (today's kid); phone_down: the phone lies
    dark on the floor next to him."""
    k = CH
    ctx.save(); ctx.translate(CX, FLOOR); ctx.scale(-k, k)        # facing left
    ctx.set_source_rgb(*SIL); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    breathe = 2 * math.sin(t * 2.0)
    up = understand
    # legs: knees up in front
    ctx.set_line_width(34); ctx.move_to(-10, -30); ctx.line_to(70, -120); ctx.line_to(110, -14); ctx.stroke()
    ctx.rectangle(92, -22, 50, 22); ctx.fill()
    # torso
    ctx.save(); ctx.translate(-10, -30); ctx.rotate(math.radians(-6 + 10 * up))
    ctx.move_to(-38, 0); ctx.curve_to(-50, -70, -40, -140, -14, -165 + breathe); ctx.line_to(22, -168 + breathe)
    ctx.curve_to(44, -140, 42, -70, 34, 0); ctx.close_path(); ctx.fill()
    ctx.rectangle(-8, -190 + breathe, 24, 30); ctx.fill()
    # head tilted up towards grandpa
    tilt = math.radians((-14 - 6 * up) * (1 - phone) + 24 * phone + 3 * math.sin(t * 1.1))
    ctx.save(); ctx.translate(4, -190 + breathe); ctx.rotate(tilt)
    ctx.arc(6, -44, 50, 0, 2 * math.pi); ctx.fill()
    ctx.move_to(52, -48); ctx.line_to(62, -36); ctx.line_to(50, -32); ctx.close_path(); ctx.fill()     # little nose
    for dx, dy in ((-30, -86), (-10, -96), (12, -94)):
        ctx.move_to(dx - 10, dy + 10); ctx.curve_to(dx - 4, dy - 8, dx + 6, dy - 10, dx + 10, dy + 8); ctx.close_path(); ctx.fill()
    head = ctx.user_to_device(6, -44)
    ctx.restore()
    # arms around the knees (or open when he understands, or holding the phone)
    ctx.set_line_width(22)
    if phone > 0.5:
        ctx.move_to(10, -140); ctx.line_to(48, -92); ctx.line_to(88, -128); ctx.stroke()
        ph = ctx.user_to_device(96, -134)
    else:
        ctx.move_to(10, -140); ctx.line_to(60 + 20 * up, -95 - 40 * up); ctx.line_to(95 + 15 * up, -110 - 70 * up); ctx.stroke()
        ph = None
    ctx.restore()
    ctx.restore()
    if ph:
        x, y = ph
        _glow(ctx, x, y - 20, 260, (0.55, 0.75, 1.0), 0.55 * phone)
        ctx.save(); ctx.translate(x, y); ctx.rotate(math.radians(-30))
        ctx.set_source_rgba(0.78, 0.9, 1, phone); ctx.rectangle(-12, -22, 24, 40); ctx.fill(); ctx.restore()
    if phone_down:
        ctx.set_source_rgb(*SIL); ctx.save(); ctx.translate(CX + 150, FLOOR - 6); ctx.scale(1, 0.35)
        ctx.rectangle(-26, -14, 52, 28); ctx.fill(); ctx.restore()
    if up > 0.01:
        _glow(ctx, head[0], head[1] - 120, 140, (1, 0.85, 0.5), 0.55 * up)
        ctx.set_source_rgba(1, 0.92, 0.7, up)
        for i in range(6):
            a = i / 6 * 2 * math.pi + t * 0.8
            r = 70 + 6 * math.sin(t * 5 + i)
            ctx.arc(head[0] + math.cos(a) * r, head[1] - 120 + math.sin(a) * r * 0.5, 4, 0, 2 * math.pi); ctx.fill()
    return head


def draw(ctx, bg, t, talk=0.0, understand=0.0, phone=0.0, phone_down=False):
    ctx.set_source_surface(bg); ctx.paint()
    head = grandpa_rocking(ctx, t, talk)
    child_listening(ctx, t, understand, phone, phone_down)
    return head
