"""film3d.home: a small living room that grows old - wallpaper, television and curtains of three times, a mantel with an ugly golden lion"""
import math

from mathutils import Matrix, Quaternion, Vector

import city
import den
import props
import yard
from base import Mesh, animate, clamp, curve, empty, flat, glow, lerp, link, material, rnd, text
from city import light

BACK, HIGH, SIDE = 1.9, 2.62, 2.25
FIRE = .92                                                                      # middle of the chimney
SHELF = 1.17                                                                    # top of the mantel
LION = Vector((FIRE, 1.53, SHELF + .045))
YEARS = ("1961", "1974", "1987")


def paper(k):
    """three wallpapers: leaves of the sixties, rings of the seventies, small flowers of the eighties"""
    A, B, C = (((.20, .27, .19), (.40, .40, .27), (.115, .17, .115)), ((.50, .25, .075), (.62, .40, .16), (.25, .080, .030)), ((.42, .36, .33), (.50, .20, .20), (.36, .31, .30)))[k]

    def build(n, bs):
        P = n("ShaderNodeTexCoord").outputs["Object"]; sep = n("ShaderNodeSeparateXYZ", Vector=P).outputs; sc = (7.0, 5.0, 11.0)[k]; row = n.math("FLOOR", n.math("MULTIPLY", sep[2], sc)); x = n.math("ADD", n.math("MULTIPLY", sep[0], sc), n.math("MULTIPLY", n.math("FLOORED_MODULO", row, 2.0), .5))
        u = n.math("SUBTRACT", n.math("FRACT", x), .5); v = n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", sep[2], sc)), .5); r = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", u, u), n.math("MULTIPLY", v, v)))
        if k == 0:                                                               # a leaf: narrow lens shape
            f = n.math("LESS_THAN", n.math("ADD", n.math("MULTIPLY", n.math("ABSOLUTE", u), 2.4), n.math("MULTIPLY", n.math("ABSOLUTE", v), .9)), .34); g = n.math("LESS_THAN", n.math("ABSOLUTE", u), .012)
        elif k == 1:                                                             # rings in rings
            f = n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", r, .36)), .07); g = n.math("LESS_THAN", r, .16)
        else:
            a = n.math("ARCTAN2", v, u); f = n.math("LESS_THAN", r, n.math("ADD", .13, n.math("MULTIPLY", n.math("COSINE", n.math("MULTIPLY", a, 5.0)), .06))); g = n.math("LESS_THAN", r, .045)
        c = n.mix(g, n.mix(f, (*A, 1), (*B, 1)), (*C, 1)); q = n("ShaderNodeTexNoise", Vector=P, Scale=2.2, Detail=6); n.put(bs, "Base Color", n.mix(n.ramp(q, [(.35, .35), (.65, 0)]), c, (A[0] * .5, A[1] * .45, A[2] * .4, 1))); n.put(bs, "Roughness", .8)
    return material("wallpaper%d" % k, build)


def brick(name="hearthbrick", col=(.30, .115, .075)):
    def build(n, bs):
        P = n("ShaderNodeTexCoord").outputs["Object"]; m = n("ShaderNodeMapping", Vector=P); m.inputs["Rotation"].default_value = (math.pi / 2, 0, 0); b = n("ShaderNodeTexBrick", Vector=m, Scale=1.0); b.inputs["Brick Width"].default_value = .19; b.inputs["Row Height"].default_value = .068; b.inputs["Mortar Size"].default_value = .006; b.inputs["Color1"].default_value = (*col, 1); b.inputs["Color2"].default_value = (*[c * .66 for c in col], 1); b.inputs["Mortar"].default_value = (.36, .32, .27, 1); n.put(bs, "Base Color", b.outputs[0]); n.put(bs, "Roughness", .85); n.put(bs, "Normal", n("ShaderNodeBump", Height=b.outputs[1], Strength=.5, Distance=-.006).outputs[0])
    return material(name, build)


def twenty(parent=None):
    """a twenty dollar note you can read"""
    o = props.bill(parent); ink = flat("billdark", (.05, .16, .07), .75)
    for s in (1, -1):
        for x, k in ((-.055, .026), (.055, .026), (0, .034)):
            text("20", k, ink if x else flat("billlight2", (.62, .74, .52), .7), .0008, o, (x, -k * .36 * s, .0105 * s if x == 0 else .0085 * s), (0 if s > 0 else math.pi, 0, 0), None, .0)
    return o


def wallet(notes=4, parent=None):
    """an open wallet with the notes looking out"""
    r = empty("wallet", parent); L = den.leather("walletleather", (.105, .040, .018)); q = Mesh()
    for s in (-1, 1):
        q.box((0, 0, 0), (.150, .010, .088), L, Matrix.Translation((0, s * .018, .046)) @ Matrix.Rotation(-s * .20, 4, "X"))
    q.box((0, 0, .004), (.150, .034, .008), L); q.obj("wallet", r, .003, 2)
    for j in range(notes):
        b = twenty(r); b.location = (.006 * (j - 1), -.010 + .007 * j, .078 + .006 * (j % 2)); b.rotation_euler = (math.pi / 2 - .08 + .05 * j, 0, .02 * (j - 1))
    return r


def telly(k, on=1.0):
    """the television of its time"""
    r = empty("telly%d" % k); w, h, d = ((.62, .50, .40), (.74, .54, .42), (.70, .56, .44))[k]; z = (.42, .30, .46)[k]; cab = (city.wood("tvwood0", (.24, .10, .040)), flat("tvorange", (.70, .22, .040), .3, 0, Coat_Weight=.5), flat("tvblack", (.030, .030, .034), .45))[k]; q = Mesh(); q.box((0, 0, z + h / 2), (w, d, h), cab)
    sw = w * (.66, .70, .86)[k]; sx = -(w - sw) / 2 + (.04, .04, .05)[k]; q.box((sx, -d / 2 - .004, z + h / 2 + .01), (sw + .03, .012, h - .10), flat("tvrim", (.35, .31, .25), .35, .6)); g = glow("tvscreen", (.30, .52, 1.0), .75 * on + .01); q.box((sx, -d / 2 - .010, z + h / 2 + .01), (sw, .012, h - .13), g)
    for j in range(3):
        q.cyl((w / 2 - .055, -d / 2 - .02, z + h * (.76 - .20 * j)), (w / 2 - .055, -d / 2, z + h * (.76 - .20 * j)), .020, flat("tvknob", (.55, .48, .36), .3, .7), 16)
    if k < 2:
        [q.cyl((x * w * .40, y * d * .36, 0), (x * w * .34, y * d * .30, z), .016, cab, 10, .024) for x in (-1, 1) for y in (-1, 1)]; [q.cyl((0, 0, z + h), (s * .22, .02, z + h + .34), .004, flat("aerial", (.7, .7, .7), .25, 1.0), 6) for s in (-1, 1)]
    else:
        q.box((0, 0, z / 2), (.86, .42, z), city.wood("tvcabinet", (.17, .085, .040))); q.box((0, -.02, z + .04 + h), (.40, .28, .07), flat("video", (.05, .05, .055), .4))
    q.obj("telly", r, .010, 3); return r


def only(objs, on, n):
    """visible only while on(frame)"""
    for o in objs:
        for c in [o, *o.children_recursive]:
            if c.type != "EMPTY":
                curve(c, "hide_render", 0, [0.0 if on(i) else 1.0 for i in range(n)])


def room(n, era=0, bare=False, fire=1.0, rain=0.0, tv=1.0):
    """era: 0-2 or a function of the frame; bare: everything was carried away, only the paper remembers where the pictures hung"""
    at = era if callable(era) else (lambda i: era); used = sorted({at(i) for i in range(n)}); W0 = BACK; wx, wz, ww, wh_ = -1.30, 1.50, .82, 1.06; wh = flat("trim", (.66, .60, .50), .5)
    for k in used:
        q = Mesh(); m = paper(k)
        for x0, x1, z0, z1 in ((-SIDE, wx - ww / 2, 0, HIGH), (wx + ww / 2, SIDE, 0, HIGH), (wx - ww / 2, wx + ww / 2, 0, wz - wh_ / 2), (wx - ww / 2, wx + ww / 2, wz + wh_ / 2, HIGH)):
            q.box(((x0 + x1) / 2, W0 + .06, (z0 + z1) / 2), (x1 - x0, .12, z1 - z0), m)
        q.box((-SIDE - .05, -.9, HIGH / 2), (.1, 5.8, HIGH), m); q.box((SIDE + .05, -.9, HIGH / 2), (.1, 5.8, HIGH), m); o = q.obj("paperwall%d" % k); cu = Mesh(); cc = ((.55, .44, .22), (.62, .26, .06), (.42, .16, .17))[k]
        for s in (-1, 1):
            a, b = wx + s * ww * .72, wx + s * ww * .34; cu.loft([[(lerp(a, b, i / 18), W0 - .10 + .026 * math.sin(i * 1.9), z) for i in range(19)] for z in (wz + wh_ / 2 + .12, wz - wh_ / 2 - .10)], flat("homecurtain%d" % k, cc, .85), False, False)
        c = cu.obj("curtain%d" % k); tl = [] if bare else [telly(k, tv)]
        for t in tl:
            t.location = (wx - .02, 1.42, 0); t.rotation_euler = (0, 0, .30)
        only([o, *tl] + ([] if bare else [c]), lambda i, k=k: at(i) == k, n) if len(used) > 1 else None
        if bare:
            c.hide_render = True
    f = Mesh(); fl = city.wood("homefloor", (.19, .090, .040), .9, .34); [f.box((-SIDE + .08 + i * .16, -.9, -.02), (.156, 5.8, .04), fl) for i in range(29)]; f.obj("floor", None, .002); t = Mesh(); t.box((0, -.9, HIGH + .05), (4.7, 5.8, .1), flat("homeceiling", (.20, .150, .100), .95)); t.box((0, W0 - .012, .08), (4.5, .03, .16), wh); t.box((0, W0 - .015, HIGH - .04), (4.5, .05, .08), wh)
    for s in (-1, 1):
        t.box((wx + s * ww / 2, W0 - .01, wz), (.07, .08, wh_ + .07), wh); t.box((wx, W0 - .01, wz + s * wh_ / 2), (ww + .07, .08, .07), wh)
    t.box((wx, W0 + .03, wz), (.028, .03, wh_), wh); t.box((wx, W0 + .03, wz), (ww, .03, .028), wh); t.box((wx, W0 - .05, wz - wh_ / 2 - .02), (ww + .2, .14, .03), wh); t.obj("trim", None, .005)
    b = Mesh(); br = brick(); cy, cd = W0 - .14, .28; b.box((FIRE - .46, cy, .58), (.34, cd, 1.16), br); b.box((FIRE + .46, cy, .58), (.34, cd, 1.16), br); b.box((FIRE, cy, .94), (.60, cd, .44), br); b.box((FIRE, W0 - .01, .36), (.60, .02, .72), flat("soot", (.012, .010, .010), .95)); b.box((FIRE, cy + .02, 1.90), (1.10, cd - .08, 1.48), br); b.obj("chimney"); sh = Mesh(); wd = city.wood("mantelwood", (.135, .055, .024), 1.0, .3); sh.box((FIRE, 1.55, SHELF - .035), (1.46, .42, .07), wd); sh.box((FIRE, 1.60, SHELF - .10), (1.34, .30, .06), wd); sh.obj("mantel", None, .010, 3); hs = Mesh(); hs.box((FIRE, 1.36, .02), (1.36, .56, .05), city.stone("hearthstone", (.16, .15, .14), 1.2, .1)); hs.obj("hearth", None, .008)
    if fire:
        lg = Mesh(); bk = flat("logbark", (.060, .030, .016), .95); [lg.cyl((FIRE - .20, 1.68 + .05 * j, .08 + .05 * j), (FIRE + .20, 1.70 - .03 * j, .10 + .04 * j), .036, bk, 12) for j in range(3)]; lg.obj("logs"); em = Mesh(); [em.ball((FIRE - .20 + .40 * rnd(j, 3), 1.66 + .10 * rnd(j, 4), .075 + .02 * rnd(j, 5)), (.022, .020, .014), glow("ember%d" % (j % 3), (1.0, .22 + .10 * (j % 3), .03), 9.0), 8, 6) for j in range(26)]; em.obj("embers")
        fl_ = [1 + .22 * math.sin(i / 60 * 11) + .14 * math.sin(i / 60 * 23 + 1) for i in range(n)]; l = light("POINT", (FIRE, 1.50, .28), 16 * fire, (1.0, .42, .12), .10, name="fire"); curve(l.data, "energy", 0, [16 * fire * v for v in fl_])
    if not bare:
        r = Mesh(); r.box((-.02, -.35, .008), (2.5, 1.9, .016), flat("rugrim", (.10, .030, .026), .95)); r.box((-.02, -.35, .012), (2.3, 1.7, .016), flat("rugmid", (.30, .070, .050), .95)); r.box((-.02, -.35, .016), (1.9, 1.3, .016), flat("ruginner", (.42, .30, .17), .95)); r.obj("rug", None, .004)
        for x, z, w, h in ((-.36, 1.86, .30, .38), (-.02, 1.62, .24, .30), (-.02, 2.02, .24, .20)):          # family pictures
            p = Mesh(); p.box((x, W0 - .02, z), (w, .04, h), wd); p.box((x, W0 - .042, z), (w - .05, .006, h - .05), flat("mount", (.72, .66, .54), .8)); p.ball((x, W0 - .046, z + h * .10), (h * .13, .003, h * .15), flat("pface", (.40, .27, .18), .8), 14, 8); p.ball((x, W0 - .046, z - h * .14), (h * .22, .003, h * .16), flat("pbody", (.10, .09, .11), .8), 14, 8); p.obj("photo", None, .004)
        c = Mesh(); c.lathe([(.001, 0), (.05, 0), (.052, .012), (.030, .03), (.034, .10), (.001, .10)], wd, 24, Matrix.Translation((FIRE - .52, 1.55, SHELF))); c.cyl((FIRE - .52, 1.52, SHELF + .16), (FIRE - .52, 1.575, SHELF + .16), .078, wd, 30); c.cyl((FIRE - .52, 1.515, SHELF + .16), (FIRE - .52, 1.52, SHELF + .16), .064, flat("clockface", (.80, .75, .62), .5), 30); c.box((FIRE - .52, 1.512, SHELF + .185), (.006, .003, .05), flat("hand", (.02, .02, .02))); c.box((FIRE - .505, 1.512, SHELF + .16), (.035, .003, .006), flat("hand", (.02, .02, .02))); [c.lathe([(.001, 0), (.026, 0), (.010, .02), (.010, .12), (.018, .13), (.011, .135), (.011, .24), (.001, .24)], flat("brassy", (.80, .50, .18), .3, 1.0), 16, Matrix.Translation((FIRE + x, 1.55, SHELF))) for x in (.42, .56)]; c.obj("mantelthings")
        L = empty("lamp", None, (1.72, .55, 0)); q = Mesh(); br_ = flat("lampbrass", (.70, .42, .15), .3, 1.0); q.lathe([(.001, 0), (.15, 0), (.14, .02), (.016, .04), (.013, 1.40), (.001, 1.40)], br_, 24); q.obj("foot", L); q = Mesh(); q.lathe([(.23, 1.32), (.15, 1.62)], material("homeshade", None, Base_Color=(.62, .44, .22, 1), Emission_Color=(1, .60, .26, 1), Emission_Strength=1.5, Roughness=.9), 36); o = q.obj("shade", L); o.visible_shadow = False; light("POINT", (1.72, .55, 1.46), 26, (1, .62, .32), .08, name="lamp")
    else:                                                                       # pale squares where the pictures were, nails still in the wall
        p = Mesh(); pale = flat("pale", (.60, .52, .47), .85); [p.box((x, W0 - .003, z), (w, .008, h), pale) for x, z, w, h in ((-.36, 1.86, .30, .38), (-.02, 1.62, .24, .30), (-.02, 2.02, .24, .20))]; [p.cyl((x, W0 - .03, z), (x, W0, z), .004, flat("nail", (.4, .4, .42), .3, 1.0), 6) for x, z in ((-.36, 2.0), (-.02, 1.74), (-.02, 2.09))]; p.obj("ghosts")
    city.sky((.006, .012, .040), (.020, .036, .095), (.06, .08, .16), 1.5, .5)
    if rain:
        d = Mesh(); m = flat("drop", (.60, .72, .95), .05, 0, Emission_Color=(.45, .60, 1.0, 1), Emission_Strength=.5)
        for j in range(170):
            x, z, h = wx - 1.2 + 2.4 * rnd(j, 1), 4.2 * rnd(j, 2), .10 + .08 * rnd(j, 3); d.cyl((x, W0 + .5 + 1.6 * rnd(j, 4), z), (x - .012, W0 + .5 + 1.6 * rnd(j, 4), z + h), .0022, m, 4, cap=False)
        a = d.obj("rain"); b = d.obj("rain2"); animate(a, [(0, 0, -((i / 60 * 6.5) % 4.2)) for i in range(n)]); animate(b, [(0, 0, 4.2 - ((i / 60 * 6.5) % 4.2)) for i in range(n)])


def the_lion(k=.62):
    """the ugly one, on the mantel from the first picture to the last"""
    l = den.lion(k); l.location = LION; l.rotation_euler = (0, 0, -.22); light("SPOT", (FIRE - .30, .55, 2.35), 15, (1, .74, .42), .05, look=(FIRE, 1.5, 1.42), spot=30, blend=.8, name="lionlight"); return l


def hammer(parent=None):
    r = empty("hammer", parent); q = Mesh(); q.lathe([(.001, -.17), (.015, -.17), (.017, -.10), (.012, .02), (.012, .16), (.001, .16)], city.wood("hammerwood", (.42, .22, .085), 2.0, .4), 16); s = flat("hammersteel", (.34, .35, .38), .28, 1.0); q.cyl((-.070, 0, .165), (.030, 0, .165), .021, s, 18); q.cyl((-.088, 0, .165), (-.066, 0, .165), .025, s, 18); q.box((.055, 0, .160), (.06, .034, .012), s, Matrix.Translation((.055, 0, .160)) @ Matrix.Rotation(.35, 4, "Y") @ Matrix.Translation((-.055, 0, -.160))); q.obj("hammer", r, .002); return r
