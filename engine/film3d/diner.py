"""film3d.diner: two small diners that look at each other across one street.

ext() builds the front seen from the road, inside() the room behind it. Both work in the diner's own space: the big window
is the plane y = 0, the room lies at y < 0, the road at y > 0, the booth stands in the middle of the window."""
import math

from mathutils import Matrix, Vector

import city
import props
import town
from base import Mesh, clamp, empty, flat, glow, lerp, link, material, rnd, text
from city import light

W0, SILL, TOP = 1.62, .80, 2.36            # the window: half width, sill, top
TABLE, SEAT = .74, .455
GAP = 12.2                                 # forty feet from glass to glass
RED = dict(name="LOU'S", vinyl=(.40, .020, .018), neon=(1.0, .10, .05), wall=((.17, .055, .035), (.10, .034, .026)), tile=(.36, .030, .026), paint=(.62, .50, .34))
TEAL = dict(name="MAE'S", vinyl=(.020, .200, .210), neon=(.05, .85, 1.0), wall=((.30, .29, .25), (.22, .21, .18)), tile=(.030, .22, .22), paint=(.52, .56, .46))
OUT = [""]                                 # materials that stand in the open have their own name: only they get snow
CH = lambda: flat("chrome" + OUT[0], (.80, .80, .82), .14, 1.0)


def vinyl(c):
    return flat("vinyl%.3f%s" % (c[1], OUT[0]), c, .30, 0, Coat_Weight=.55, Coat_Roughness=.2)


def checker(name="dinertile", a=(.62, .57, .46), b=(.020, .018, .018), k=2.6):
    def build(n, bs):
        P = n("ShaderNodeTexCoord").outputs["Object"]; q = n("ShaderNodeTexChecker", Vector=P, Scale=k); q.inputs["Color1"].default_value = (*a, 1); q.inputs["Color2"].default_value = (*b, 1); d = n("ShaderNodeTexNoise", Vector=P, Scale=3.0, Detail=5)
        n.put(bs, "Base Color", n.mix(n.ramp(d, [(.35, 0), (.8, .45)]), q.outputs[0], (.10, .075, .05, 1))); n.put(bs, "Roughness", n.ramp(d, [(.3, .16), (.75, .42)])); n.put(bs, "Coat Weight", .3)
    return material(name, build)


def formica(c):
    def build(n, bs):
        P = n("ShaderNodeTexCoord").outputs["Object"]; q = n("ShaderNodeTexVoronoi", Vector=P, Scale=34); n.put(bs, "Base Color", n.mix(n.ramp(q.outputs[0], [(.18, 1), (.26, 0)]), (.66, .60, .48, 1), (*[lerp(.5, v, .6) for v in c], 1))); n.put(bs, "Roughness", .22); n.put(bs, "Coat Weight", .4)
    return material("formica%.3f" % c[1], build)


# ------------------------------------------------------------------ what stands on the table
def dish(kind, parent=None):
    """a plate with a dinner on it; 0 steak, 1 cherry pie, 2 burger, 3 pancakes, 4 turkey, 5 eaten"""
    q = Mesh(); ch = flat("china", (.80, .77, .70), .16, 0, Coat_Weight=.5); q.lathe([(.001, .006), (.075, .006), (.082, .010), (.122, .022), (.125, .026), (.119, .026), (.080, .014), (.001, .012)], ch, 40); q.lathe([(.1135, .0215), (.1185, .0255)], flat("platering", (.42, .03, .025), .3), 40); Z = .014
    meat, crust, green, cream, cherry = flat("meat", (.15, .050, .020), .35, 0, Coat_Weight=.4), flat("crust", (.52, .27, .080), .55), flat("peas", (.10, .27, .030), .35), flat("mash", (.78, .68, .44), .5), flat("cherry", (.42, .010, .012), .15, 0, Coat_Weight=.6)
    if kind == 0:
        q.ball((-.025, -.01, Z + .012), (.060, .044, .016), meat, 18, 10); [q.cyl((-.065 + i * .026, -.036, Z + .024), (-.045 + i * .026, .018, Z + .027), .0024, flat("grill", (.03, .012, .008), .6), 6) for i in range(4)]; q.ball((.052, .030, Z + .014), (.034, .030, .022), cream, 16, 10); q.box((.052, .028, Z + .038), (.014, .014, .007), flat("butter", (.86, .62, .12), .3))
        [q.ball((.048 + .026 * math.cos(i * 2.4) * rnd(i) ** .5, -.040 + .022 * math.sin(i * 2.4) * rnd(i) ** .5, Z + .008 + .006 * (i % 3 == 0)), (.0075, .0075, .0075), green, 8, 6) for i in range(26)]
    elif kind == 1:
        a = [math.radians(-26), math.radians(26)]; R = .115; T = [(-.055, 0)] + [(-.055 + R * math.cos(lerp(*a, i / 8)), R * math.sin(lerp(*a, i / 8))) for i in range(9)]
        for z0, z1, m, g in ((Z, Z + .010, crust, 1.0), (Z + .010, Z + .034, cherry, .97), (Z + .034, Z + .044, crust, 1.0)):
            q.loft([[(x * g, y * g, z) for x, y in T] for z in (z0, z1)], m, True, True, False)
        q.ball((.02, .0, Z + .056), (.030, .030, .020), flat("cream", (.86, .82, .72), .5), 16, 10); q.ball((.02, 0, Z + .080), (.012, .012, .012), cherry, 12, 8)
    elif kind == 2:
        q.ball((-.028, 0, Z + .012), (.052, .052, .016), crust, 22, 8); q.cyl((-.028, 0, Z + .018), (-.028, 0, Z + .032), .056, meat, 24); q.cyl((-.028, 0, Z + .032), (-.028, 0, Z + .037), .060, flat("salad", (.20, .42, .05), .5), 18); q.box((-.028, 0, Z + .040), (.092, .092, .004), flat("cheese", (.90, .46, .03), .35)); q.ball((-.028, 0, Z + .042), (.055, .055, .036), crust, 24, 12, None, 0.0)
        [q.box((.060 + .020 * (rnd(i, 1) - .5), (rnd(i, 2) - .5) * .10, Z + .006 + .010 * (i % 4)), (.050, .0075, .0075), flat("fries", (.80, .50, .10), .5), Matrix.Rotation((rnd(i, 3) - .5) * .5, 4, "Z")) for i in range(18)]
    elif kind == 3:
        [q.cyl((.003 * math.sin(i * 2), .003 * math.cos(i * 3), Z + i * .013), (.003 * math.sin(i * 2), .003 * math.cos(i * 3), Z + .011 + i * .013), .068 - .001 * i, crust, 28) for i in range(5)]; q.ball((0, 0, Z + .066), (.050, .046, .004), flat("syrup", (.20, .060, .008), .08, 0, Coat_Weight=.9), 20, 8); q.box((0, 0, Z + .075), (.022, .022, .012), flat("butter", (.86, .62, .12), .3)); [q.cyl((.06 * math.cos(t), .055 * math.sin(t), Z + .064), (.071 * math.cos(t), .069 * math.sin(t), Z + .012), .006, flat("syrup", (.20, .060, .008), .08, 0, Coat_Weight=.9), 8) for t in (.4, 2.2, 4.1)]
    elif kind == 4:
        q.ball((-.022, .005, Z + .022), (.056, .040, .030), flat("roast", (.38, .150, .030), .28, 0, Coat_Weight=.5), 22, 14); q.cyl((.028, .01, Z + .022), (.080, .022, Z + .030), .014, flat("roast", (.38, .150, .030), .28, 0, Coat_Weight=.5), 12, .008); q.ball((.088, .024, Z + .032), (.012, .010, .010), cream, 10, 8); q.ball((.030, -.050, Z + .012), (.030, .024, .018), cream, 16, 10); [q.ball((-.060 + .018 * i, -.052, Z + .010), (.012, .012, .010), cherry, 10, 6) for i in range(3)]
    else:
        q.ball((.02, .02, Z + .002), (.030, .018, .003), flat("sauce", (.25, .06, .02), .2), 14, 6); [q.box(((rnd(i, 1) - .5) * .10, (rnd(i, 2) - .5) * .10, Z + .002), (.007, .005, .004), crust) for i in range(14)]
    return q.obj("dish", parent, .0015, 1)


def cup(parent=None):
    q = Mesh(); ch = flat("china", (.80, .77, .70), .16, 0, Coat_Weight=.5); q.lathe([(.001, .004), (.024, .004), (.028, .010), (.040, .070), (.043, .078), (.039, .078), (.036, .066), (.001, .066)], ch, 28); q.lathe([(.001, .0665), (.0365, .0665)], flat("coffee", (.050, .018, .008), .06, 0, Coat_Weight=.8), 24); q.pipe([(.038, 0, .062), (.060, 0, .058), (.062, 0, .034), (.034, 0, .022)], .0055, ch, 10); return q.obj("cup", parent)


def shake(parent=None, straws=2):
    """a tall strawberry milkshake"""
    q = Mesh(); g = flat("shakeglass", (.72, .33, .36), .12, 0, Coat_Weight=.9, Subsurface_Weight=.3); q.lathe([(.001, .004), (.046, .004), (.048, .012), (.018, .026), (.018, .040), (.036, .060), (.052, .190), (.054, .200), (.001, .200)], g, 30); cr = flat("cream", (.86, .82, .72), .5)
    [q.ball((0, 0, .205 + .022 * i), (.050 - .013 * i, .050 - .013 * i, .022), cr, 20, 10) for i in range(3)]; q.ball((0, 0, .275), (.014, .014, .014), flat("cherry", (.42, .010, .012), .15, 0, Coat_Weight=.6), 14, 10)
    for s in (-1, 1)[:straws]:
        P = [Vector((s * .012, 0, .16)).lerp(Vector((s * .046, 0, .286)), j / 7) for j in range(8)] + [Vector((s * x, 0, z)) for x, z in ((.053, .294), (.064, .299), (.079, .302), (.094, .304))]     # bent towards the mouth
        for j in range(len(P) - 1):
            q.cyl(P[j], P[j + 1], .0055, flat("straw%d" % (j % 2), ((.75, .04, .035), (.85, .82, .74))[j % 2], .4), 10, None, True)
    return q.obj("shake", parent)


def dollar(parent=None):
    """one bill: green engraving, a round portrait, big ones"""
    q = Mesh(); a = flat("billpaper", (.52, .56, .40), .7); b = flat("billink", (.055, .16, .085), .6); w, h = .165, .070
    rr = [[(lerp(-w / 2, w / 2, i / 10), y, .003 * math.sin(i * .9)) for i in range(11)] for y in (-h / 2, h / 2)]; q.loft(rr, a, False, False); z = .0009
    for s in (1, -1):
        for x0, x1, y0, y1 in ((-.076, .076, .027, .030), (-.076, .076, -.030, -.027), (-.076, -.073, -.030, .030), (.073, .076, -.030, .030)):
            q.box(((x0 + x1) / 2, (y0 + y1) / 2, s * z + .0005), (x1 - x0, y1 - y0, .0004), b)
        q.lathe([(.001, s * (z + .001)), (.021, s * (z + .001)), (.021, s * z)], b, 26); [q.lathe([(.001, s * (z + .001)), (.008, s * (z + .001)), (.008, s * z)], b, 14, Matrix.Translation((x, y, 0))) for x in (-.060, .060) for y in (-.017, .017)]
    o = q.obj("bill", parent); k = o.modifiers.new("t", "SOLIDIFY"); k.thickness = .0008; return o


def set_table(c, parent, y=-.22):
    """napkins, sugar, ketchup, mustard, salt and pepper at the window end"""
    q = Mesh(); ch = CH(); T = lambda x, d=0: Matrix.Translation((x, y + d, TABLE)); q.box((0, y, TABLE + .065), (.115, .085, .13), ch); q.box((0, y - .043, TABLE + .065), (.075, .004, .095), flat("napkin", (.80, .78, .72), .8))
    q.lathe([(.001, 0), (.034, 0), (.036, .01), (.032, .105), (.001, .105)], flat("sugar", (.78, .76, .72), .25, 0, Coat_Weight=.8), 22, T(-.13)); q.lathe([(.033, .105), (.033, .122), (.010, .138), (.001, .139)], ch, 22, T(-.13))
    for x, col in ((.125, (.42, .016, .012)), (.185, (.72, .38, .02))):
        q.lathe([(.001, 0), (.026, 0), (.028, .01), (.028, .10), (.012, .135), (.006, .165), (.001, .166)], flat("squeeze%.2f" % col[1], col, .28, 0, Coat_Weight=.4), 20, T(x))
    for x, col in ((-.205, (.80, .78, .74)), (-.245, (.05, .04, .04))):
        q.lathe([(.001, 0), (.017, 0), (.015, .055), (.001, .055)], flat("shaker%.2f" % col[0], col, .3), 14, T(x, .02)); q.lathe([(.016, .055), (.014, .070), (.001, .074)], ch, 14, T(x, .02))
    return q.obj("condiments", parent)


def booth(c, parent):
    """two benches and a table in front of the window; people sit at x = -.80 and x = .80 and face each other"""
    v, ch, dk = vinyl(c["vinyl"]), CH(), flat("boothbase", (.030, .024, .022), .5); q = Mesh(); Y0, Y1 = -1.12, -.06; ym, yw = (Y0 + Y1) / 2, Y1 - Y0; cr = flat("piping%.2f" % c["vinyl"][0], [min(1, a * .4 + .42) for a in c["vinyl"]], .35)
    for s in (-1, 1):
        q.box((s * .84, ym, .15), (.56, yw, .30), dk); q.box((s * .84, ym, .305), (.60, yw + .02, .025), ch); K = 7
        for j in range(K):                                                     # channels, like an old car seat
            y = Y0 + (j + .5) * yw / K; r = yw / K / 2
            rr = [[(x, y + r * .99 * math.cos(a), SEAT - .055 + .050 * math.sin(a) ** .6 * d) for a in [math.pi * i / 8 for i in range(9)]] for x, d in ((s * .55, .55), (s * .575, 1), (s * .80, 1.02), (s * 1.08, .95))]; q.loft(rr if s < 0 else rr[::-1], v, False, False)
            rr = [[(s * (1.05 + .05 * t) - s * .055 * math.sin(a) ** .6 * d, y + r * .99 * math.cos(a), SEAT - .03 + .72 * t) for a in [math.pi * i / 8 for i in range(9)]] for t, d in ((0, 1), (.5, 1.05), (.92, 1), (1.0, .4))]; q.loft(rr[::-1] if s < 0 else rr, v, False, False)
        q.box((s * .82, ym, SEAT - .10), (.54, yw, .11), v); q.box((s * 1.13, ym, .58), (.10, yw + .02, 1.16), v); q.cyl((s * 1.11, Y0 - .012, 1.165), (s * 1.11, Y1 + .01, 1.165), .040, cr, 14); q.box((s * 1.13, Y0 - .02, .58), (.13, .03, 1.16), v); q.box((s * 1.13, Y0 - .037, .58), (.05, .008, 1.10), ch)
    q.obj("booth", parent, .006, 2); t = Mesh(); f = formica(c["vinyl"]); t.box((0, ym + .02, TABLE - .02), (.98, yw - .10, .040), f); t.obj("tabletop", parent, .012, 3); e = Mesh()
    for z in (-.034, -.022, -.010):
        for a, b in (((-.495, Y0 + .065), (.495, Y0 + .065)), ((-.495, Y0 + .065), (-.495, Y1 - .025)), ((.495, Y0 + .065), (.495, Y1 - .025))):
            e.cyl((*a, TABLE + z), (*b, TABLE + z), .0062, ch, 8)
    e.cyl((0, ym, .02), (0, ym, TABLE - .04), .040, ch, 20); e.lathe([(.001, 0), (.24, 0), (.235, .018), (.06, .045), (.04, .07)], ch, 30, Matrix.Translation((0, ym, .001))); e.obj("tableedge", parent)


def pendant(x, y, z, c, parent, on=1.0):
    """an enamel shade on a wire"""
    q = Mesh(); T = Matrix.Translation((x, y, z)); q.lathe([(.205, 0), (.200, .012), (.130, .085), (.055, .125), (.045, .170), (.001, .172)], vinyl(c["vinyl"]), 34, T); q.cyl((x, y, z + .17), (x, y, 3.0), .006, flat("wireblack", (.012, .012, .012), .5), 6); q.obj("shade", parent); q = Mesh(); q.lathe([(.198, .004), (.126, .080), (.050, .118), (.001, .120)], flat("shadein", (.82, .74, .58), .5, 0, Emission_Color=(1, .62, .28, 1), Emission_Strength=1.1 * on), 34, T); q.ball((x, y, z + .045), (.042, .042, .050), glow("dinerbulb%.1f" % on, (1, .62, .28), 9 * on + .02), 18, 12); o = q.obj("shadelight", parent); o.visible_shadow = False


def frame(c, parent, col=None):
    """the window itself, seen from both sides"""
    q = Mesh(); ch = CH(); col = ch; g = Mesh(); g.add([(-W0, .02, SILL), (W0, .02, SILL), (W0, .02, TOP), (-W0, .02, TOP)], [(0, 1, 2, 3)], city.mats()["glass"]); o = g.obj("dinerglass", parent); o.visible_shadow = False
    for z in (SILL, TOP):
        q.box((0, .02, z), (W0 * 2 + .10, .12, .055), col)
    for x in (-W0, -.92, .92, W0):
        q.box((x, .02, (SILL + TOP) / 2), (.045, .09, TOP - SILL), col)
    q.box((0, -.09, SILL + .01), (W0 * 2, .20, .035), flat("sillwood", (.62, .56, .44), .4)); q.obj("dinerframe", parent, .006, 2)


def door(c, parent, x=2.62, sign="OPEN", swing=0.0):
    """glass door with a bell and a card in it"""
    r = empty("door", parent, (x - .46, .02, 0), (0, 0, swing)); q = Mesh(); ch = CH(); m = vinyl(c["vinyl"])
    for a, b, z0, z1 in ((0, .10, .02, 2.24), (.82, .92, .02, 2.24), (0, .92, .02, .42), (0, .92, 2.12, 2.24)):
        q.box(((a + b) / 2, 0, (z0 + z1) / 2), (b - a, .05, z1 - z0), m)
    q.box((.46, 0, .20), (.70, .06, .20), ch); q.cyl((.12, -.06, 1.05), (.80, -.06, 1.05), .014, ch, 10); q.cyl((.12, .06, 1.05), (.80, .06, 1.05), .014, ch, 10); q.obj("doorleaf", r, .006, 2); g = Mesh(); g.add([(.10, 0, .42), (.82, 0, .42), (.82, 0, 2.12), (.10, 0, 2.12)], [(0, 1, 2, 3)], city.mats()["glass"]); o = g.obj("doorglass", r); o.visible_shadow = False
    if sign:
        cl = sign == "CLOSED"; s = empty("card", r, (.46, .035, 1.58), (0, .05, math.pi)); s.scale = (1.35,) * 3; q = Mesh(); q.box((0, 0, 0), (.40, .012, .17), flat("card%d" % cl, (.50, .020, .016) if cl else (.030, .20, .075), .45)); q.box((0, -.002, 0), (.38, .012, .15), flat("cardin%d" % cl, (.80, .76, .66), .5)); q.cyl((-.10, 0, .085), (0, 0, .17), .003, ch, 6); q.cyl((.10, 0, .085), (0, 0, .17), .003, ch, 6); q.obj("cardboard", s); text(sign, .098, flat("cardtext%d" % cl, (.50, .020, .016) if cl else (.030, .20, .075), .5), .004, s, (0, -.009, -.034), font=town.F("AlfaSlabOne-Regular.ttf"), bevel=0)
    b = Mesh(); b.lathe([(.040, 0), (.034, .012), (.020, .040), (.012, .055), (.001, .056)], flat("bellbrass", (.85, .52, .16), .2, 1.0), 20, Matrix.Translation((x - .10, -.12, 2.34))); b.pipe([(x - .10, -.12, 2.40), (x - .10, -.12, 2.46), (x - .10, -.02, 2.47)], .006, ch, 8); b.obj("bell", parent); return r


# ------------------------------------------------------------------ the front
def ext(c, at=(0, 0, 0), rot=0.0, lit=1.0, sign="OPEN", swing=0.0, up=((0, 1),)):
    """the house on the road: brick, awning, neon, flats above. Snow can fall on it: call town.snow_all before inside()"""
    OUT[0] = "out"; r = empty("diner", None, at, (0, 0, rot)); M = city.mats(); wl = city.brick("db%.2f" % c["wall"][0][0], *c["wall"]); tr = city.stone("dtrim%.2f" % c["wall"][0][0], (.50, .43, .33), 1.3, .2); q = Mesh(); X = 3.4; H = 6.7; tl = flat("etile%.2f" % c["tile"][0], c["tile"], .22, 0, Coat_Weight=.5)
    for x0, x1, z0, z1, m in ((-X, -W0, 0, 3.0, wl), (W0, 2.10, 0, 3.0, wl), (3.14, X, 0, 3.0, wl), (-W0, W0, TOP, 3.0, wl), (2.10, 3.14, 2.30, 3.0, wl)):
        q.box(((x0 + x1) / 2, .02, (z0 + z1) / 2), (x1 - x0, .22, z1 - z0), m)
    q.box((0, .04, SILL / 2), (2 * W0, .20, SILL), tl); [q.box((0, .145, z), (2 * W0 + .02, .012, .030), CH()) for z in (.22, .36, .50)]
    zs = [3.0, 3.95, 5.55, H]; cols = [-2.2, 0, 2.2]
    for z0, z1 in zip(zs, zs[1:]):
        a = -X
        for x in (cols if z0 == 3.95 else []) + [X + .5]:
            b = min(X, x - .5); q.box(((a + b) / 2, .02, (z0 + z1) / 2), (b - a, .22, z1 - z0), wl); a = x + .5
    for d, z, h in ((.10, H - .30, .12), (.22, H - .18, .10), (.38, H - .08, .14)):
        q.box((0, .02 + d / 2, z), (2 * X + d, .22 + d, h), tr)
    q.box((0, -2.4, H - .1), (2 * X, 4.8, .12), M["roof"]); [q.box((s * (X - .11), -2.4, H / 2 + 1.5), (.22, 4.8, H - 3.0), wl) for s in (-1, 1)]
    for i, x in enumerate(cols):                                                # flats upstairs
        q.box((x, .15, 3.90), (1.24, .20, .10), tr); q.box((x, .13, 5.63), (1.20, .14, .18), tr); f = Mesh(); fr = flat("dsash", (.60, .55, .46), .5)
        for a, b, d, e in ((x - .47, 4.75, .06, 1.6), (x + .47, 4.75, .06, 1.6), (x, 3.98, 1.0, .06), (x, 4.75, 1.0, .055), (x, 5.52, 1.0, .06)):
            f.box((a, .0, b), (d, .07, e), fr)
        f.obj("dsash", r); w = Mesh(); on = (0, i) in up; w.add([(x + .5, -.05, 3.95), (x - .5, -.05, 3.95), (x - .5, -.05, 5.55), (x + .5, -.05, 5.55)], [(0, 1, 2, 3)], glow("dflat1", (1.0, .55, .22), 1.5) if on else flat("dflat0", (.010, .012, .022), .08, 0, Coat_Weight=.6)); w.obj("dpane", r); cu = Mesh(); [cu.loft([[(x + s * lerp(.47, .20, j / 10), -.035 + .014 * math.sin(j * 2.1), z) for j in range(11)] for z in (5.52, 3.98)], town.blind("litcurtain", (.50, .42, .33)), False, False) for s in (-1, 1)]; o = cu.obj("dcurtain", r); o["lit"] = 1.0 if on else 0.0
    q.obj("dinerwall", r, .008, 2); frame(c, r); door(c, r, 2.62, sign, swing)
    aw = Mesh(); a, b = flat("dawn%.2f" % c["vinyl"][0], [min(1, v * 1.2) for v in c["vinyl"]], .85, 0, Sheen_Weight=.3), flat("dawnw", (.74, .68, .56), .85, 0, Sheen_Weight=.3); K = 24
    for k in range(K):
        x0, x1 = lerp(-2.0, 2.0, k / K), lerp(-2.0, 2.0, (k + 1) / K); m = a if k % 4 < 2 else b; rr = [[(x1, lerp(.13, 1.02, v), lerp(3.02, 2.52, v) - .04 * math.sin(math.pi * v)), (x0, lerp(.13, 1.02, v), lerp(3.02, 2.52, v) - .04 * math.sin(math.pi * v))] for v in [j / 5 for j in range(6)]]; aw.loft(rr, m, False, False); aw.add([(x1, 1.02, 2.52), (x0, 1.02, 2.52), (x0, 1.024, 2.36), ((x0 + x1) / 2, 1.024, 2.33), (x1, 1.024, 2.36)], [(0, 1, 2, 3, 4)], m)
    o = aw.obj("dawning", r); k = o.modifiers.new("t", "SOLIDIFY"); k.thickness = .010
    s = empty("sign", r, (0, .16, 3.50), (0, 0, math.pi)); q = Mesh(); q.box((0, 0, 0), (5.6, .10, .78), flat("signboard", (.022, .018, .020), .4)); q.box((0, -.03, .40), (5.7, .16, .05), CH()); q.box((0, -.03, -.40), (5.7, .16, .05), CH()); q.obj("signboard", s, .006, 2); tube = glow("neon%.2f" % c["neon"][0], c["neon"], 7.0 * lit + .04) if lit else flat("neonoff", (.20, .18, .18), .3)
    text(c["name"] + " DINER", .60, tube, .018, s, (0, -.075, -.20), font=town.F("Limelight-Regular.ttf"), bevel=.006)
    for z in (.31, -.31):
        q = Mesh(); q.cyl((-2.66, -.075, z), (2.66, -.075, z), .013, tube, 10); q.obj("neonline", s)
    if lit:
        light("AREA", (at[0], at[1] + math.cos(rot) * .75, 3.35), 26 * lit, c["neon"], 2.4, look=(at[0], at[1] + math.cos(rot) * 3.0, .4), name="neonglow")
    OUT[0] = ""; return r


# ------------------------------------------------------------------ the room
def inside(c, r, lit=1.0, real=True, clock=.0):
    """everything behind the glass; real: with its own lamps (the diner the camera is in), otherwise one lamp does it"""
    M = city.mats(); X, D, H = 3.18, 4.7, 3.0; ch = CH(); pt = city.stone("dpaint%.2f" % c["paint"][0], c["paint"], .6, .05); tl = flat("dtile%.2f" % c["tile"][0], c["tile"], .22, 0, Coat_Weight=.5); q = Mesh(); fl = Mesh(); fl.box((0, -D / 2, -.02), (2 * X, D, .04), checker()); fl.obj("dinerfloor", r); q.box((0, -D / 2, H + .02), (2 * X, D, .04), flat("dceil", (.46, .40, .30), .8))
    for s in (-1, 1):
        q.box((s * (X + .03), -D / 2, H / 2), (.06, D, H), pt); q.box((s * X, -D / 2, .55), (.03, D, 1.10), tl); [q.box((s * (X - .018), -D / 2, z), (.012, D, .028), ch) for z in (1.10, 1.02)]
    q.box((0, -D - .03, H / 2), (2 * X, .06, H), pt); [q.box((x, -.10, 1.5), (w, .04, 3.0), pt) for x, w in ((-2.42, 1.52), (1.86, .46), (3.16, .06))]; q.box((0, -.10, .39), (2 * W0, .04, .78), tl); q.box((0, -.10, 2.70), (2 * W0, .04, .60), pt); q.box((2.62, -.10, 2.66), (1.10, .04, .66), pt)
    q.box((-.2, -3.55, .50), (5.0, .55, 1.00), tl); q.box((-.2, -3.50, 1.02), (5.1, .70, .05), formica(c["vinyl"])); [q.box((-.2, -3.26, z), (5.0, .012, .035), ch) for z in (.30, .50, .70)]      # the counter
    for i in range(6):
        x = -2.3 + i * .82; q.lathe([(.001, 0), (.16, 0), (.15, .02), (.035, .05), (.032, .66), (.12, .68), (.001, .68)], ch, 20, Matrix.Translation((x, -2.82, 0))); q.lathe([(.001, .68), (.175, .68), (.185, .71), (.175, .75), (.001, .765)], vinyl(c["vinyl"]), 24, Matrix.Translation((x, -2.82, 0)))
    for z in (1.45, 1.85):                                                      # shelves with cups, pies and bottles
        q.box((-.2, -4.55, z), (4.6, .28, .03), M["step"] if False else ch); x = -2.35; k = 0
        while x < 1.95:
            town.ware(q, ("DINER", "BAKERY")[k % 2] if k % 3 else "DINER", x, -4.55, z + .02, k * 3.7 + z * 9 + c["paint"][0]); x += .30 + .10 * rnd(k, 4); k += 1
    q.obj("dinerroom", r, .005, 1); b = Mesh(); b.box((1.0, -4.66, 2.45), (1.9, .04, .62), flat("menub", (.018, .030, .026), .8)); wt = flat("chalk", (.72, .72, .66), .9)
    for i in range(5):
        b.box((.55 - .07 * (i % 2), -4.63, 2.64 - i * .10), (.62 - .14 * (i % 2), .004, .022), wt); b.box((1.62, -4.63, 2.64 - i * .10), (.20, .004, .022), wt)
    b.obj("menuboard", r); k = Mesh(); k.lathe([(.001, 0), (.24, 0), (.25, .02), (.25, .05), (.22, .05), (.22, .035), (.001, .035)], ch, 40, Matrix.Translation((-1.9, -4.68, 2.42)) @ Matrix.Rotation(-math.pi / 2, 4, "X")); k.lathe([(.001, .030), (.222, .030)], flat("clockface", (.80, .76, .66), .5), 40, Matrix.Translation((-1.9, -4.69, 2.42)) @ Matrix.Rotation(-math.pi / 2, 4, "X")); k.obj("clock", r)
    booth(c, r); set_table(c, r); pendant(0, -.62, 1.98, c, r, lit)
    for x in (-1.9, 1.9):
        pendant(x, -2.6, 2.20, c, r, lit)
    w = lambda x, y, z: r.matrix_world @ Vector((x, y, z)); import bpy; bpy.context.view_layer.update()
    if lit and real:
        light("SPOT", w(0, -.62, 2.00), 60 * lit, (1, .66, .34), .10, look=w(0, -.62, 0), spot=128, blend=.7, name="pend"); light("AREA", w(0, -2.6, 2.9), 46 * lit, (1, .70, .42), 1.8, look=w(0, -2.0, 0), name="ceil"); light("AREA", w(0, -4.0, 2.75), 26 * lit, (1, .66, .38), 1.6, look=w(0, -4.4, 1.2), name="counter", shadow=False)
    elif lit:
        light("AREA", w(0, -1.9, 2.85), 170 * lit, (1, .70, .42), 1.6, look=w(0, -1.2, 0), name="otherroom", shadow=False); light("SPOT", w(0, -.30, 2.30), 260 * lit, (1, .72, .44), .3, look=w(-.45, -.70, .9), spot=120, blend=.8, name="otherbooth", shadow=False)


def road(trees=True):
    """the street between them: two pavements, forty feet from glass to glass; y = 0 is our window"""
    M = city.mats(); pv = town.paving("dpaving"); q = Mesh(); q.box((0, 1.45, -.10), (60, 2.7, .20), pv); q.box((0, GAP - 1.45, -.10), (60, 2.7, .20), pv); q.obj("dwalk"); c = Mesh(); [c.box((-30 + (i + .5) * 1.8, y, -.08), (1.785, .24, .19), M["curb"]) for y in (2.9, GAP - 2.9) for i in range(33)]; c.obj("dcurb", None, .02, 2); a = Mesh(); a.box((0, GAP / 2, -.20), (60, GAP - 5.6, .12), city.asphalt()); a.obj("droad")
    ln = Mesh(); [ln.box((-29 + i * 2.4, GAP / 2, -.137), (1.3, .11, .006), flat("dline", (.60, .42, .06), .8)) for i in range(25)]; ln.obj("dlines")


def neighbours(seed=0.0):
    """houses left and right of both diners"""
    out = []
    for y, rot in ((GAP, 0), (0, math.pi)):
        for x, sp in ((-7.0, dict(sign="BARBER", wall="brick", col=((.12, .070, .050), (.075, .046, .036)), scol=(.05, .10, .16), awning=None, uplit=((0, 1),))), (7.2, dict(sign="SHOES", wall="wood", col=((.30, .33, .30),) * 2, win="flat", scol=(.16, .05, .03), uplit=((0, 0),))), (-14.2, dict(sign="BOOKS", col=((.20, .12, .07), (.13, .08, .05)), lit=.0, floors=2)), (14.4, dict(sign="BAKERY", col=((.24, .20, .14), (.18, .15, .10)), lit=.0))):
            s = town.Shop(sp, x); s.root.location = (x if rot == 0 else -x, y, 0); s.root.rotation_euler = (0, 0, rot); out.append(s)
    return out
