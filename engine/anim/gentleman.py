"""anim.gentleman: Grandpa in his chair, the lively version (same look as anim/rig.py: flat cap, dark glasses, white
beard, pinstripe three-piece, gold watch, cane, cigar).

He sits half turned to the right, towards the child; his head turns freely between the child and the viewer. He is
moved by the springs of anim/alive.py. Units: fractions of his standing height; the hands are measured from the pelvis.

channels   lean slump yaw nod tilt shrug    body and head (yaw 0 = looks at us, 55 = at the child)
           nx ny / fx fy                    the near hand (cigar) / the far hand (cane)
           puff                             0..1 the cigar goes to his lips
           point, open                      0..1 the far hand points / opens, palm up
           cig                              angle of the cigar (degrees, 0 = to the right)
           low                              0..1 the glasses slide down his nose and he looks over them
           drag, blow                       0..1 he draws on the cigar / lets the smoke out
"""
import math

import cairo

from .core import clamp, lerp, smoothstep, noise, rand
from . import fx
from .alive import Act, CHANNELS, LINE, limb, _elbow, _spring

D = math.pi / 180
SUIT = (0.165, 0.140, 0.160)
SUIT_D = (0.105, 0.088, 0.102)
EDGE = (0.055, 0.035, 0.035)
GOLD = (0.95, 0.73, 0.30)
SKIN = (0.955, 0.905, 0.845)
BEARD = (0.965, 0.960, 0.950)

BOSS = dict({k: v for k, v in CHANNELS.items() if k not in ("lx", "ly", "rx", "ry", "x", "up", "dip")},
            lean=(-13.0, 1.1, 0.85, 0.0), yaw=(46.0, 1.35, 0.90, 0.05), nod=(4.0, 1.35, 0.88, 0.06), tilt=(0.0, 1.1, 0.85, 0.10),
            nx=(0.185, 1.5, 0.80, 0.06), ny=(-0.172, 1.5, 0.80, 0.03), fx=(0.292, 1.5, 0.80, 0.08), fy=(-0.128, 1.5, 0.80, 0.05),
            puff=(0.0, 1.35, 0.90, 0.0), point=(0.0, 2.2, 0.85, 0.05), open=(0.0, 2.0, 0.85, 0.08), cig=(-16.0, 1.4, 0.80, 0.10),
            low=(0.0, 2.0, 0.90, 0.0), drag=(0.0, 2.2, 1.0, 0.0), blow=(0.0, 3.0, 1.0, 0.0), foot=(0.0, 1.6, 0.6, 0.0),
            mouth=(0.0, 3.0, 1.0, 0.0))
del BOSS["open"]
BOSS["open"] = (0.0, 2.6, 1.0, 0.04)          # the mouth of the expression tables
BOSS["palm"] = (0.0, 2.0, 0.85, 0.08)


class Gentleman:
    def __init__(self, act, h=850.0, seat=(320.0, 1290.0), talk=None, blinks=(), floor=1500.0, shades=True):
        self.act, self.h, self.seat, self.talk, self.blinks, self.floor, self.shades = act, float(h), seat, talk, blinks, floor, shades
        # the mouth and the jaw follow the voice
        self.r = 0.128 * h

    @staticmethod
    def acting(keys, dur, seed=0.0):
        return Act(keys, dur, seed=seed, channels=BOSS)

    # ------------------------------------------------------------ joints
    def joints(self, t):
        p = self.act.pose(t)
        h, r = self.h, self.r
        px, py = self.seat
        a = p["lean"] * D
        tl = 0.295 * h * (1 - 0.10 * p["slump"] + 0.012 * p["breath"])
        ux, uy = math.sin(a), -math.cos(a)
        cx, cy = px + ux * tl, py + uy * tl
        J = {"p": p, "pelvis": (px, py), "chest": (cx, cy), "u": (ux, uy), "n": (-uy, ux), "tl": tl}
        ha = (p["lean"] * 0.35 + p["tilt"]) * D
        J["ha"] = ha
        J["head"] = (cx + math.sin(ha) * r * 0.98 + math.sin(p["yaw"] * D) * r * 0.16 + p["slump"] * r * .22,
                     cy - math.cos(ha) * r * 0.98 + p["slump"] * r * 0.22 + max(0.0, p["nod"]) / 90 * r * 0.45)
        # the near arm: its elbow lies on the armrest, the forearm swings up from there to the lips
        sx, sy = self._at(J, 0.88 - 0.10 * p["slump"] + .07 * p["shrug"], -0.060)
        mx, my, _ = self._on(J, 4, 37)
        q = clamp(p["puff"], 0, 1.05)
        L = 0.105 * h
        ca = lerp(p["cig"], -14.0, q) * D
        rest = (px + p["nx"] * h, py + p["ny"] * h)
        lips = (mx + math.cos(-14 * D) * h * .040, my + math.sin(-14 * D) * h * .040 + r * .02)
        hx, hy = lerp(rest[0], lips[0], q), lerp(rest[1], lips[1], q) + math.sin(math.pi * clamp(q)) * r * .25
        E, H_ = _elbow((sx, sy), (hx, hy), 0.168 * h, 0.158 * h, 1)
        J["nsh"], J["nel"], J["nha"], J["ca"] = (sx, sy), E, H_, ca
        sx, sy = self._at(J, 0.86 - 0.10 * p["slump"] + .07 * p["shrug"], 0.074)
        fx_, fy = px + p["fx"] * h, py + p["fy"] * h
        E, H_ = _elbow((sx, sy), (fx_, fy), 0.160 * h, 0.152 * h, 1)
        J["fsh"], J["fel"], J["fha"] = (sx, sy), E, H_
        J["tip"] = (J["nha"][0] + math.cos(ca) * L * .98, J["nha"][1] + math.sin(ca) * L * .98)
        J["mouth"] = (mx, my)
        return J

    def _at(self, J, up, side):
        """a point on the torso: up 0..1 from the hips to the collar, side in heights (+ = towards the child)"""
        (px, py), (ux, uy), (nx, ny) = J["pelvis"], J["u"], J["n"]
        return px + ux * J["tl"] * up + nx * side * self.h, py + uy * J["tl"] * up + ny * side * self.h

    def _on(self, J, lon, lat, R=1.0):
        """a point on (or R times off) the round head"""
        p, r = J["p"], self.r
        lo, la = (lon + p["yaw"]) * D, (lat + p["nod"] * 0.75) * D
        x, y = r * R * math.sin(lo) * math.cos(la), r * R * math.sin(la)
        c, s = math.cos(J["ha"]), math.sin(J["ha"])
        return J["head"][0] + x * c - y * s, J["head"][1] + x * s + y * c, math.cos(lo) * math.cos(la)

    # ------------------------------------------------------------ parts
    def _legs(self, c, J, t):
        h = self.h
        px, py = J["pelvis"]
        w = 0.088 * h
        bob = J["p"]["foot"] * .02 * h + .006 * h * math.sin(t * 1.5)

        def shoe(x, y, rot, s=1.0):
            c.save(); c.translate(x, y); c.rotate(rot); c.scale(h * s, h * s)
            c.move_to(-.030, -.030); c.curve_to(.02, -.040, .035, -.028, .060, -.012); c.curve_to(.095, -.004, .100, .022, .088, .028)
            c.line_to(-.034, .028); c.curve_to(-.044, .01, -.040, -.02, -.030, -.030); c.close_path()
            g = cairo.LinearGradient(0, -.04, 0, .03); g.add_color_stop_rgb(0, .34, .19, .13); g.add_color_stop_rgb(1, .10, .05, .04)
            c.set_source(g); c.fill_preserve(); c.set_source_rgb(*EDGE); c.set_line_width(.011); c.stroke()
            c.move_to(.030, -.018); c.curve_to(.055, -.010, .070, -.004, .080, .004); c.set_source_rgba(1, .85, .65, .55); c.set_line_width(.007); c.stroke()
            c.restore()
        kx, ky = px + .222 * h, py - .012 * h
        shoe(px + .235 * h, self.floor - .028 * h, 0)
        limb(c, [(px + .02 * h, py), (kx, ky), (px + .225 * h, self.floor - .060 * h)], w, SUIT_D, EDGE, .75, .12)
        k2, a2 = (px + .255 * h, py - .058 * h), (px + .345 * h, py + .098 * h + bob)
        shoe(a2[0] + .010 * h, a2[1] + .034 * h, .42 + bob / h * 6)
        limb(c, [a2, (a2[0] + .003 * h, a2[1] + .010 * h), (a2[0] + .008 * h, a2[1] + .020 * h)], w * .62, (.52, .12, .13), EDGE, .75, .16)
        limb(c, [(px + .03 * h, py - .015 * h), k2, a2], w, SUIT, EDGE, .68, .12)
        for o in (-.22, .12):                                                  # the crease and the pinstripes
            c.move_to(px + .05 * h, py - .02 * h + o * w); c.line_to(k2[0] - .02 * h, k2[1] + o * w)
            c.curve_to(k2[0] + .01 * h, k2[1] + o * w, k2[0] + .02 * h - o * w * .5, k2[1] + .01 * h, k2[0] + .028 * h - o * w, k2[1] + .035 * h); c.line_to(a2[0] - o * w * .9, a2[1])
        c.set_source_rgba(.85, .74, .66, .22); c.set_line_width(.0035 * h); c.stroke()

    def _torso(self, c, J, t):
        h, at = self.h, lambda u, s: self._at(J, u, s)
        p = J["p"]
        be = .004 * p["breath"]

        def path():
            c.move_to(*at(-.10, -.085)); c.curve_to(*at(.25, -.112 - be), *at(.70, -.102), *at(.92, -.086))
            c.curve_to(*at(1.03, -.066), *at(1.05, -.03), *at(1.06, .01)); c.curve_to(*at(1.04, .05), *at(1.00, .078), *at(.90, .090))
            c.curve_to(*at(.65, .112 + be), *at(.25, .128 + be), *at(-.10, .100)); c.close_path()
        path(); c.set_source_rgb(*EDGE); c.set_line_width(.022 * h); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
        path(); a, b = at(.5, -.11), at(.5, .12)
        g = cairo.LinearGradient(*a, *b); g.add_color_stop_rgb(0, *[v * 1.25 for v in SUIT]); g.add_color_stop_rgb(.6, *SUIT); g.add_color_stop_rgb(1, *SUIT_D)
        c.set_source(g); c.fill()
        c.save(); path(); c.clip()
        for i in range(-6, 8):
            s = i * .019
            c.move_to(*at(-.1, s * 1.15)); c.curve_to(*at(.3, s * 1.25), *at(.7, s * 1.1), *at(1.05, s * .95))
        c.set_source_rgba(.86, .74, .66, .20); c.set_line_width(.0034 * h); c.stroke()
        # waistcoat
        c.move_to(*at(-.1, .005)); c.line_to(*at(.62, .004)); c.line_to(*at(.98, .010)); c.line_to(*at(.98, .060)); c.line_to(*at(.62, .085)); c.line_to(*at(-.1, .092)); c.close_path()
        c.set_source_rgb(.235, .175, .165); c.fill()
        # shirt, collar, tie
        c.move_to(*at(.50, .046)); c.line_to(*at(1.06, -.012)); c.line_to(*at(1.06, .072)); c.close_path(); c.set_source_rgb(.955, .94, .91); c.fill()
        c.move_to(*at(.98, .026)); c.line_to(*at(.90, .028)); c.line_to(*at(.60, .034)); c.line_to(*at(.53, .046)); c.line_to(*at(.60, .058)); c.line_to(*at(.90, .046)); c.line_to(*at(.98, .050)); c.close_path()
        c.set_source_rgb(.56, .085, .10); c.fill_preserve(); c.set_source_rgb(*EDGE); c.set_line_width(.005 * h); c.stroke()
        c.move_to(*at(.885, .031)); c.line_to(*at(.63, .041)); c.set_source_rgba(1, .7, .6, .35); c.set_line_width(.005 * h); c.stroke()
        c.move_to(*at(.72, .031)); c.line_to(*at(.71, .056)); c.set_source_rgb(*GOLD); c.set_line_width(.007 * h); c.stroke()
        # lapels
        for pts in (((1.06, -.020), (.99, -.062), (.80, -.052), (.82, -.030), (.50, .040), (.56, .030), (1.00, .004)),
                    ((1.06, .070), (.98, .092), (.80, .092), (.82, .082), (.50, .052), (.60, .062), (1.00, .060))):
            c.move_to(*at(*pts[0])); [c.line_to(*at(*q)) for q in pts[1:]]; c.close_path()
            c.set_source_rgb(.225, .19, .215); c.fill_preserve(); c.set_source_rgba(*EDGE, .9); c.set_line_width(.0055 * h); c.stroke()
        for u in (.40, .27, .14):
            x, y = at(u, .050); c.arc(x, y, .0066 * h, 0, 7); c.set_source_rgb(*GOLD); c.fill()
        a, b = at(.27, .050), at(.32, -.006)
        sw = .010 * h * math.sin(t * 1.3)
        c.move_to(*a); c.curve_to(a[0] - .01 * h + sw, a[1] + .040 * h, b[0] + .01 * h + sw, b[1] + .045 * h, *b); c.set_source_rgb(*GOLD); c.set_line_width(.0052 * h); c.stroke()
        # pocket square
        c.move_to(*at(.70, -.074)); c.line_to(*at(.80, -.070)); c.line_to(*at(.755, -.058)); c.line_to(*at(.81, -.050)); c.line_to(*at(.70, -.038)); c.close_path(); c.set_source_rgb(.72, .12, .13); c.fill()
        c.restore()

    def _hand(self, c, x, y, ang, s, point=0.0, palm=0.0, grip=1.0, flip=1):
        """a mitten with real fingers: curled round something, pointing, or open"""
        c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s * flip)
        fing = []
        for i in range(4):
            v = (-.42 + .28 * i)
            curl = grip if i else grip * (1 - point)
            curl = curl * (1 - palm)
            ln = (.62 + (.12 if i in (1, 2) else 0)) * (1 - .62 * curl) + (.35 * point if i == 0 else 0)
            fing.append((v, ln, (v * .55) * palm))
        th = (.02, -.46, -.30 - 1.1 * palm - .2 * point)
        for grow, col in ((.115, LINE), (0, SKIN)):
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgb(*col)
            for v, ln, sp in fing:
                c.move_to(.30, v); c.line_to(.42 + ln * math.cos(sp), v + ln * math.sin(sp)); c.set_line_width(.27 + 2 * grow); c.stroke()
            c.move_to(th[0], th[1] + .15); c.line_to(th[0] + .50 * math.cos(th[2]), th[1] + .50 * math.sin(th[2])); c.set_line_width(.29 + 2 * grow); c.stroke()
            c.save(); c.scale(.56 + grow, .60 + grow); c.arc(0, 0, 1, 0, 7); c.restore(); c.fill()
        for v, ln, sp in fing[:-1]:
            c.move_to(.34, v + .14); c.line_to(.40 + ln * .8, v + .14 + sp * ln * .8)
        c.set_source_rgba(.45, .28, .22, .55); c.set_line_width(.05); c.stroke()
        c.restore()

    def _arm(self, c, g, sh, el, ha, w, watch=False, fill=SUIT):
        h = self.h
        limb(c, [sh, el, ha], w, fill, EDGE, .66, .12)
        a = math.atan2(ha[1] - el[1], ha[0] - el[0])
        c.save(); c.translate(*ha); c.rotate(a)
        c.rectangle(-.032 * h, -w * .53, .034 * h, w * 1.06); c.set_source_rgb(.96, .945, .92); c.fill_preserve(); c.set_source_rgb(*EDGE); c.set_line_width(.007 * h); c.stroke()
        if watch:
            c.rectangle(-.060 * h, -w * .55, .022 * h, w * 1.1); c.set_source_rgb(.80, .56, .18); c.fill_preserve(); c.set_source_rgb(*EDGE); c.set_line_width(.006 * h); c.stroke()
            c.arc(-.049 * h, -w * .12, .029 * h, 0, 7); c.set_source_rgb(*GOLD); c.fill_preserve(); c.set_source_rgb(*EDGE); c.stroke()
            c.arc(-.049 * h, -w * .12, .021 * h, 0, 7); c.set_source_rgb(.98, .95, .86); c.fill()
            for q in (-1.2, .5):
                c.move_to(-.049 * h, -w * .12); c.line_to(-.049 * h + .015 * h * math.cos(q), -w * .12 + .015 * h * math.sin(q))
            c.set_source_rgb(.15, .1, .1); c.set_line_width(.0045 * h); c.stroke()
        c.restore()
        return a

    def _cigar(self, c, g, J, t):
        h = self.h
        (x, y), a, p = J["nha"], J["ca"], J["p"]
        c.save(); c.translate(x, y); c.rotate(a)
        w = .021 * h
        x0, x1 = -.034 * h, .098 * h
        for grow, col in ((.008 * h, LINE), (0, (.44, .255, .14))):
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(x0, 0); c.line_to(x1, 0); c.set_source_rgb(*col); c.set_line_width(w + grow); c.stroke()
        c.move_to(x0, -w * .22); c.line_to(x1, -w * .22); c.set_source_rgba(.80, .56, .36, .7); c.set_line_width(w * .22); c.stroke()
        c.rectangle(.030 * h, -w * .5, .016 * h, w); c.set_source_rgb(.72, .10, .10); c.fill(); c.rectangle(.028 * h, -w * .5, .004 * h, w); c.rectangle(.044 * h, -w * .5, .004 * h, w); c.set_source_rgb(*GOLD); c.fill()
        e = clamp(.34 + .10 * noise(t * 2.1, 3.0) + .75 * p["drag"])
        c.rectangle(x1 - .004 * h, -w * .48, .016 * h, w * .96); c.set_source_rgb(.60, .57, .55); c.fill()
        c.rectangle(x1 - .009 * h, -w * .5, .009 * h, w); c.set_source_rgb(1, .30 + .45 * e, .08 + .25 * e); c.fill()
        c.restore()
        tx, ty = J["tip"]
        fx.glow_dot(g, tx, ty, (.030 + .055 * e) * h, (1, .45, .14), .30 + .50 * e)
        if p["drag"] > .03:                                                    # the ember lights his face
            fx.room_light(c, tx, ty, .20 * h, (1, .42, .14), .30 * p["drag"])

    # ------------------------------------------------------------ the head
    def _head(self, c, J, t):
        p, r = J["p"], self.r
        hx, hy = J["head"]
        on = lambda lon, lat, R=1.0: self._on(J, lon, lat, R)
        lw = r * .075
        talk = max(self.talk(t) if self.talk else 0.0, .55 * p["blow"] * .6)
        jaw = talk * r * .13
        ha = J["ha"]
        # ears first
        for s in (-1, 1):
            x, y, f = on(s * 96, 6)
            if f > -.55:
                c.save(); c.translate(x, y); c.rotate(ha); c.scale(max(.35, 1 - abs(f) * .4), 1)
                c.save(); c.scale(r * .15, r * .23); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgb(*[v * .93 for v in SKIN]); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(lw); c.stroke(); c.restore()
        c.arc(hx, hy, r + lw * .5, 0, 7)
        gr = cairo.RadialGradient(hx - r * .3, hy - r * .4, r * .2, hx, hy, r * 1.1)
        gr.add_color_stop_rgb(0, .995, .955, .90); gr.add_color_stop_rgb(.7, *SKIN); gr.add_color_stop_rgb(1, .80, .71, .66)
        c.set_source(gr); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(lw); c.stroke()

        def pt(lon, lat, R=1.0, dy=0.0):
            """clamped to the visible half of the head, so the beard wraps round it"""
            lo = lon + p["yaw"]
            lon = clamp(lo, -91, 91) - p["yaw"]
            x, y, _ = on(lon, lat, R)
            return x, y + dy
        # the beard: sideburns, cheeks and a full round end that hangs with the jaw
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        top = [pt(lon, lat) for lon, lat in ((-92, -6), (-78, 10), (-58, 19), (-34, 20), (-15, 17), (0, 21), (15, 17), (34, 20), (58, 19), (78, 10), (92, -6))]
        nx_ = math.sin(p["yaw"] * D)
        chin = (hx + nx_ * r * .62 - math.sin(ha) * r * 1.35, hy + r * 1.50 + jaw + max(0, p["nod"]) / 90 * r * .4)
        low_l, low_r = pt(-95, 38, 1.05, jaw * .3), pt(95, 38, 1.05, jaw * .3)

        def beard():
            c.move_to(*top[0])
            for i in range(1, len(top) - 1):
                m = ((top[i][0] + top[i + 1][0]) / 2, (top[i][1] + top[i + 1][1]) / 2)
                q = top[i]; pr = c.get_current_point()
                c.curve_to(lerp(pr[0], q[0], .66), lerp(pr[1], q[1], .66), lerp(m[0], q[0], .66), lerp(m[1], q[1], .66), *m)
            c.line_to(*top[-1])
            c.curve_to(lerp(top[-1][0], low_r[0], .5) + r * .05, lerp(top[-1][1], low_r[1], .5), low_r[0], low_r[1], lerp(low_r[0], chin[0], .30), lerp(low_r[1], chin[1], .52))
            c.curve_to(lerp(low_r[0], chin[0], .50), lerp(low_r[1], chin[1], .86), chin[0] + r * .28, chin[1], chin[0], chin[1])
            c.curve_to(chin[0] - r * .28, chin[1], lerp(low_l[0], chin[0], .50), lerp(low_l[1], chin[1], .86), lerp(low_l[0], chin[0], .30), lerp(low_l[1], chin[1], .52))
            c.curve_to(low_l[0], low_l[1], lerp(top[0][0], low_l[0], .5) - r * .05, lerp(top[0][1], low_l[1], .5), *top[0]); c.close_path()
        beard()
        bg = cairo.LinearGradient(hx, hy, hx + r * .3, chin[1]); bg.add_color_stop_rgb(0, 1, .995, .985); bg.add_color_stop_rgb(.6, *BEARD); bg.add_color_stop_rgb(1, .80, .78, .80)
        c.set_source(bg); c.fill()
        c.move_to(*top[-1])
        c.curve_to(lerp(top[-1][0], low_r[0], .5) + r * .05, lerp(top[-1][1], low_r[1], .5), low_r[0], low_r[1], lerp(low_r[0], chin[0], .30), lerp(low_r[1], chin[1], .52))
        c.curve_to(lerp(low_r[0], chin[0], .50), lerp(low_r[1], chin[1], .86), chin[0] + r * .28, chin[1], chin[0], chin[1])
        c.curve_to(chin[0] - r * .28, chin[1], lerp(low_l[0], chin[0], .50), lerp(low_l[1], chin[1], .86), lerp(low_l[0], chin[0], .30), lerp(low_l[1], chin[1], .52))
        c.curve_to(low_l[0], low_l[1], lerp(top[0][0], low_l[0], .5) - r * .05, lerp(top[0][1], low_l[1], .5), *top[0])
        c.set_source_rgb(*LINE); c.set_line_width(lw * .9); c.stroke()
        c.move_to(*top[0]); [c.line_to(*q) for q in top[1:]]; c.set_source_rgba(.62, .52, .48, .55); c.set_line_width(r * .035); c.stroke()
        c.save(); beard(); c.clip(); c.set_line_cap(cairo.LINE_CAP_ROUND)       # strands
        for i in range(-6, 7):
            a, b = pt(i * 13, 40, 1.0, jaw), (chin[0] + i * r * .055, chin[1] - r * .10 - abs(i) * r * .045)
            c.move_to(*a); c.curve_to(a[0], lerp(a[1], b[1], .5), b[0], lerp(a[1], b[1], .5), *b)
        c.set_source_rgba(.55, .53, .57, .38); c.set_line_width(r * .026); c.stroke(); c.restore()
        # mouth under the moustache
        ms = [pt(lon, 33 - p["smile"] * 5 * (abs(lon) / 15) ** 2) for lon in (-15, -7, 0, 7, 15)]
        op = r * (.02 + .24 * talk + .10 * p["blow"])
        c.move_to(*ms[0]); [c.line_to(*q) for q in ms[1:]]
        c.curve_to(ms[3][0], ms[3][1] + op * 1.2, ms[1][0], ms[1][1] + op * 1.2, *ms[0]); c.close_path()
        c.set_source_rgb(.30, .07, .08); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(r * .04); c.stroke()
        # moustache
        for s in (-1, 1):
            a, b, e_ = pt(0, 20), pt(s * 15, 21), pt(s * 33, 31 - 7 * p["smile"])
            m = pt(s * 16, 34 - 2 * p["smile"]); z = pt(0, 30)
            c.move_to(*a); c.curve_to(*pt(s * 8, 15), *b, *e_); c.curve_to(*pt(s * 25, 35), *m, *z); c.close_path()
            c.set_source_rgb(.985, .98, .97); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(r * .045); c.stroke()
        # nose
        x, y, f = on(0, 9, 1.05)
        side = nx_
        c.save(); c.translate(x + side * r * .05, y); c.rotate(ha)
        c.save(); c.scale(r * (.155 + .03 * abs(side)), r * .135); c.arc(0, 0, 1, 0, 7); c.restore()
        c.set_source_rgb(.965, .815, .745); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(r * .05); c.stroke()
        c.arc(-r * .04, -r * .045, r * .035, 0, 7); c.set_source_rgba(1, 1, 1, .6); c.fill(); c.restore()
        for s in (-1, 1):                                                      # cheek
            x, y, f = on(s * 46, 13)
            if f > .15:
                fxr = cairo.RadialGradient(x, y, 0, x, y, r * .24); fxr.add_color_stop_rgba(0, .95, .45, .38, .30 * f); fxr.add_color_stop_rgba(1, .95, .45, .38, 0)
                c.set_source(fxr); c.arc(x, y, r * .24, 0, 7); c.fill()
        self._eyes(c, J, t, on)
        self._cap(c, J, on)
        self._brows = None

    def _eyes(self, c, J, t, on):
        p, r, ha = J["p"], self.r, J["ha"]
        low = p["low"] if self.shades else 1.0
        blink = 0.0
        for tb in self.blinks:
            tb, d = tb if isinstance(tb, (tuple, list)) else (tb, .20)
            if tb <= t < tb + d:
                blink = 1 - abs(2 * (t - tb) / d - 1) ** 2.4
        if low > .05:
            for s in (-1, 1):
                x, y, f = on(s * 22 + p["gx"] * .4, -4 + p["gy"] * .4)
                if f <= .12:
                    continue
                c.save(); c.translate(x, y); c.rotate(ha); c.scale(clamp(f * 1.05, .2, 1), 1)
                eh = r * .13 * p["eye"] * (1 - blink); ew = r * .092
                if eh > r * .025:
                    c.save(); c.scale(ew, eh); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgb(.10, .08, .10); c.fill()
                    c.arc(ew * .35, -eh * .35, r * .032, 0, 7); c.set_source_rgb(1, 1, 1); c.fill()
                c.move_to(-ew * 1.5, -eh * .8 + r * .015); c.curve_to(-ew * .5, -eh * 1.1, ew * .5, -eh * 1.1, ew * 1.5, -eh * .8 + r * .02); c.set_source_rgb(*LINE); c.set_line_width(r * .045); c.stroke()
                c.move_to(-ew * 1.2, r * .17); c.curve_to(-ew * .4, r * .21, ew * .4, r * .21, ew * 1.2, r * .17); c.set_source_rgba(.45, .28, .24, .45); c.set_line_width(r * .03); c.stroke()
                c.restore()
        for s in (-1, 1):                                                      # bushy white brows (they peek out over the frames)
            x, y, f = on(s * 23, -17 - 5 * p["brow"])
            if f > .12:
                c.save(); c.translate(x, y); c.rotate(ha); c.scale(clamp(f * 1.05, .2, 1), 1)
                a, b = (-s * r * .17, p["slant"] * r * .09), (s * r * .19, -p["slant"] * r * .06)
                for wd, col in ((.155, LINE), (.095, (.97, .965, .96))):
                    c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(*a); c.curve_to(a[0] * .4, a[1] - r * .05, b[0] * .4, b[1] - r * .06, *b); c.set_source_rgb(*col); c.set_line_width(r * wd); c.stroke()
                c.restore()
        if not self.shades:
            return
        dlat = 15 * p["low"]
        # temples to the ears
        for s in (-1, 1):
            a, b = on(s * 40, -4 + dlat), on(s * 90, -5 + dlat * .3)
            if a[2] > -.05:
                c.move_to(a[0], a[1]); c.line_to(b[0], b[1]); c.set_source_rgb(.05, .04, .05); c.set_line_width(r * .085); c.stroke()
        a, b = on(-9, -5 + dlat, 1.05), on(9, -5 + dlat, 1.05)
        c.move_to(a[0], a[1]); c.curve_to(a[0], a[1] - r * .06, b[0], b[1] - r * .06, b[0], b[1]); c.set_source_rgb(.05, .04, .05); c.set_line_width(r * .075); c.stroke()
        for s in (-1, 1):
            x, y, f = on(s * 25, -2 + dlat, 1.03)
            if f < .06:
                continue
            c.save(); c.translate(x, y); c.rotate(ha); c.scale(clamp(f * 1.08, .14, 1.05), 1)
            w, hh = r * .345, r * .255

            def lens(k):
                c.move_to(-w * k, -hh * k); c.line_to(w * k, -hh * k)
                c.curve_to(w * k * 1.05, hh * k * .5, w * k * .75, hh * k * 1.05, 0, hh * k); c.curve_to(-w * k * .75, hh * k * 1.05, -w * k * 1.05, hh * k * .5, -w * k, -hh * k); c.close_path()
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            lens(1); c.set_source_rgb(.045, .035, .045); c.fill_preserve(); c.set_line_width(r * .06); c.stroke()
            lens(.86); lg = cairo.LinearGradient(0, -hh, 0, hh); lg.add_color_stop_rgb(0, .10, .08, .11); lg.add_color_stop_rgb(1, .27, .17, .15); c.set_source(lg); c.fill()
            c.save(); lens(.86); c.clip()                                      # the room slides over the glass as he turns
            q = (-p["yaw"] / 42.0 + .35) * w
            for o, wd, al in ((0, .20, .62), (.34, .08, .40)):
                c.move_to(q + (o - .2) * w, hh); c.line_to(q + (o + .28) * w, -hh); c.line_to(q + (o + .28 + wd * 1.6) * w, -hh); c.line_to(q + (o - .2 + wd * 1.6) * w, hh); c.close_path()
                c.set_source_rgba(1, .86, .68, al); c.fill()
            c.restore(); c.restore()

    def _cap(self, c, J, on):
        p, r, ha = J["p"], self.r, J["ha"]
        hx, hy = J["head"]
        lw = r * .075
        yaw = p["yaw"]
        TW, TW_D = (.285, .225, .20), (.16, .12, .115)
        band = []
        for i in range(25):
            lo = -92 + 184 * i / 24.0
            x, y, _ = on(lo - yaw, -21 - 3 * math.cos(lo * D), 1.05)
            band.append((x, y))
        c.save()
        cs, sn = math.cos(ha), math.sin(ha)
        loc = lambda x, y: (hx + x * r * cs - y * r * sn, hy + x * r * sn + y * r * cs)
        f = math.sin(yaw * D)
        nod = p["nod"] / 90.0

        def dome():
            c.move_to(*band[0])
            c.curve_to(*loc(-1.30 + .08 * f, -.60 + nod * .3), *loc(-1.06 - .02 * f, -1.18 + nod * .3 - .02 * f), *loc(-.20 + .10 * f, -1.22 + nod * .35))
            c.curve_to(*loc(.72 + .34 * f, -1.24 + nod * .35 + .10 * max(0, f)), *loc(1.22 + .16 * f, -.74 + nod * .5), *band[-1])
            for q in reversed(band):
                c.line_to(*q)
            c.close_path()
        dome(); g = cairo.LinearGradient(*loc(-.6, -1.2), *loc(.5, -.2)); g.add_color_stop_rgb(0, .40, .32, .28); g.add_color_stop_rgb(.5, *TW); g.add_color_stop_rgb(1, *TW_D)
        c.set_source(g); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(lw * 1.2); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
        c.save(); dome(); c.clip()
        for i in range(-14, 15):                                               # tweed
            for d_ in (-1, 1):
                c.move_to(*loc(i * .15 - d_ * .5 - f * .3, -1.4)); c.line_to(*loc(i * .15 + d_ * .5 - f * .3, -.1))
        c.set_source_rgba(.85, .70, .55, .10); c.set_line_width(r * .02); c.stroke()
        for lo in (-58, 0, 58):                                                # the panels meet at the button
            x = math.sin((lo + yaw) * D)
            if math.cos((lo + yaw) * D) > -.1:
                c.move_to(*loc(x * 1.02, -.30)); c.curve_to(*loc(x * 1.08, -.75), *loc(x * .6 + .02, -1.10), *loc(.02 + .10 * f, -1.19 + nod * .35))
        c.set_source_rgba(.05, .03, .03, .55); c.set_line_width(r * .032); c.stroke()
        c.move_to(*loc(-.95, -.78)); c.curve_to(*loc(-.7, -1.12), *loc(-.3, -1.16), *loc(.1, -1.14)); c.set_source_rgba(1, .85, .66, .35); c.set_line_width(r * .05); c.stroke()
        c.restore()
        # the peak: a stiff crescent that comes towards wherever he looks
        inner, outer = [], []
        for i in range(21):
            lo = -66 + 132 * i / 20.0
            k = math.cos(lo * 90 / 66 * D) ** .7
            wl = lo + yaw
            y0 = -21 + p["nod"] * .75 * 0
            x, y, z = on(lo, -20, 1.05)
            if math.cos(wl * D) < -.25:
                continue
            inner.append((x, y))
            X, Y, _ = on(lo, -20, 1.05 + .50 * k)
            outer.append((X, y + r * (.13 * k + .17 * k * max(0, math.cos(wl * D)) + .30 * k * max(0, nod))))
        if len(inner) > 3:
            c.move_to(*inner[0]); [c.line_to(*q) for q in inner[1:]]; [c.line_to(*q) for q in reversed(outer)]; c.close_path()
            c.set_source_rgb(*TW_D); c.fill_preserve(); c.set_source_rgb(*LINE); c.set_line_width(lw); c.stroke()
            c.move_to(*outer[2]); [c.line_to(*q) for q in outer[3:-2]]; c.set_source_rgba(1, .82, .62, .30); c.set_line_width(r * .035); c.stroke()
        c.restore()

    # ------------------------------------------------------------ everything in order
    def draw_body(self, c, g, t, J):
        self._legs(c, J, t)
        self._torso(c, J, t)

    def draw_cane(self, c, g, t, J):
        h = self.h
        px, py = J["pelvis"]
        x0, y0, x1, y1 = px + .300 * h, py - .108 * h, px + .345 * h, self.floor - .004 * h
        for w, col in ((.026, EDGE), (.017, (.20, .11, .08))):
            c.set_line_cap(cairo.LINE_CAP_ROUND); c.move_to(x0, y0); c.line_to(x1, y1); c.set_source_rgb(*col); c.set_line_width(w * h); c.stroke()
        c.move_to(x0 - .003 * h, y0 + .02 * h); c.line_to(x1 - .003 * h, y1 - .02 * h); c.set_source_rgba(1, .7, .45, .30); c.set_line_width(.0035 * h); c.stroke()
        c.arc(x0 - .001 * h, y0 - .004 * h, .021 * h, 0, 7); gr = cairo.RadialGradient(x0 - .008 * h, y0 - .012 * h, 0, x0, y0, .024 * h); gr.add_color_stop_rgb(0, 1, .94, .66); gr.add_color_stop_rgb(1, .72, .46, .12)
        c.set_source(gr); c.fill_preserve(); c.set_source_rgb(*EDGE); c.set_line_width(.006 * h); c.stroke()

    def draw_far(self, c, g, t, J):
        p, h = J["p"], self.h
        a = self._arm(c, g, J["fsh"], J["fel"], J["fha"], .070 * h, fill=SUIT_D)
        x, y = J["fha"]
        self._hand(c, x + .020 * h * math.cos(a), y + .020 * h * math.sin(a), a + .75 * (1 - p["point"]) * (1 - p["palm"]) - .5 * p["palm"], .046 * h, clamp(p["point"]), clamp(p["palm"]))

    def draw_near(self, c, g, t, J):
        h = self.h
        a = self._arm(c, g, J["nsh"], J["nel"], J["nha"], .078 * h, watch=True)
        q = clamp(J["p"]["puff"])
        self._cigar(c, g, J, t)
        x, y = J["nha"]
        self._hand(c, x + .012 * h * math.cos(a), y + .012 * h * math.sin(a), a + .15, .046 * h, 0, 0, .75)


class Smoke:
    """the thread of smoke from the tip of a cigar (tip(t) -> x, y) and what he breathes out"""

    def __init__(self, tip, mouth=None, puffs=(), seed=0.0):
        self.tip, self.mouth, self.puffs, self.seed = tip, mouth, puffs, seed      # puffs: [(t0, length, dx, dy)]

    def thread(self, c, t, h, a=1.0):
        c.set_line_cap(cairo.LINE_CAP_BUTT); c.set_line_join(cairo.LINE_JOIN_ROUND)
        for s in range(2):
            L, R, K = [], [], []
            pts = []
            for i in range(60):
                age = i * .055
                x, y = self.tip(t - age)
                x1, y1 = self.tip(t - age - .05)
                k = age / 3.3
                sw = (noise(t * .55 - age * .95, self.seed + s * 7) * .080 + noise(t * .9 - age * 1.9, self.seed + 3 + s) * .030) * h * k ** 1.1
                fast = math.hypot(x - x1, y - y1) / .05 / h                  # a hand on the move tears the thread
                pts.append((x + sw + (s - .5) * .016 * h * k, y - (.200 * age - .010 * age * age) * h, k, 1 / (1 + (fast * 7) ** 2)))
            for i in range(len(pts) - 1):                                      # one ribbon of quads: no beads at the joints
                (x0, y0, k0, f0), (x1, y1, k1, f1) = pts[i], pts[i + 1]
                d = math.hypot(x1 - x0, y1 - y0) or 1
                nx, ny = -(y1 - y0) / d, (x1 - x0) / d
                w0, w1 = h * (.003 + .020 * k0), h * (.003 + .020 * k1)
                c.set_antialias(cairo.ANTIALIAS_NONE)
                c.move_to(x0 + nx * w0, y0 + ny * w0); c.line_to(x1 + nx * w1, y1 + ny * w1); c.line_to(x1 - nx * w1, y1 - ny * w1); c.line_to(x0 - nx * w0, y0 - ny * w0); c.close_path()
                c.set_source_rgba(.93, .90, .90, a * .34 * (1 - k0) ** 1.2 * min(1, i / 5) * f0); c.fill()
        c.set_antialias(cairo.ANTIALIAS_DEFAULT)

    def cloud(self, c, t, h):
        for t0, ln, dx, dy in self.puffs:
            for i in range(46):
                te = t0 + ln * i / 46.0
                age = t - te
                if age <= 0 or age > 3.4:
                    continue
                x, y = self.mouth(te)
                q = 1 - math.exp(-age * 1.7)
                sp = (rand(i, 4) - .5) * .34
                X = x + (dx + sp * abs(dy) * .8) * h * q * (.75 + .5 * rand(i, 5)) + .03 * h * noise(age * .8 + i, 2)
                Y = y + (dy + sp * abs(dx) * .8) * h * q * (.75 + .5 * rand(i, 6)) - .035 * h * age * age * .5
                R = h * (.014 + .085 * q + .02 * age)
                al = .30 * min(1, age * 9) * (1 - age / 3.4) ** 1.5
                g = cairo.RadialGradient(X, Y, 0, X, Y, R); g.add_color_stop_rgba(0, .95, .92, .91, al); g.add_color_stop_rgba(.5, .92, .88, .88, al * .55); g.add_color_stop_rgba(1, .9, .86, .86, 0)
                c.set_source(g); c.arc(X, Y, R, 0, 7); c.fill()
