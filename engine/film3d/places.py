"""film3d.places: every place of helyek.py, built in Blender.  make(name, n, **options) -> Place

Place: o = its zero point in the world, cam = where the camera may go (x0, x1, y0, y1, z0, z1 from the zero point), ground(x, y) = height of the floor in the world,
rig(at) = lights the people when it is known where they stand, live = things that move by themselves."""
import inspect
import math

from mathutils import Matrix, Quaternion, Vector

import cars
import city
import den
import diner
import furn
import home
import lake
import penz
import props
import town
import yard
from base import *
from city import light
from furn import put
from helyek import PLACES


class Place:
    def __init__(self, name, o=(0, 0, 0), cam=(-2.1, 2.1, -4.6, -1.2, .35, 2.5), ground=None, rig=None, lens=32):
        self.name, self.o, self.cam, self.ground, self.rig, self.lens, self.live = name, Vector(o), cam, ground, rig, lens, {}; self.view, self.move = [], {}

    def at(self, p):
        """a point of the place (its own numbers) in the world"""
        return self.o + Vector(p)


def F():
    import film
    return film


def small():
    return .02 if F().PLAIN else 1.0


def dust(n, box, count=45, size=.0012, col=(1.0, .72, .36), k=.9):
    if not F().PLAIN:
        props.dust(n, box, count, size, col, k)


# ------------------------------------------------------------------ light of a room, by the hour
HOUR = {  # sky (top, middle, low, strength), sun through the window (colour, power), soft light of the window, key light, rim light, air
    "morning": dict(sky=((.16, .27, .50), (.46, .52, .60), (1.0, .82, .60), 1.0), beam=((1.0, .86, .66), 900), win=((.80, .88, 1.0), 46), key=((1.0, .84, .66), 34), rim=((.80, .88, 1.0), 40), air=(.011, (1, .95, .88))),
    "gold": dict(sky=((.10, .15, .32), (.66, .36, .20), (1.0, .50, .16), 1.0), beam=((1.0, .60, .26), 1500), win=((1.0, .66, .36), 34), key=((1.0, .72, .44), 34), rim=((1.0, .56, .26), 60), air=(.015, (1, .82, .60))),
    "dusk": dict(sky=((.020, .040, .085), (.11, .07, .12), (.70, .26, .080), .9), beam=((1.0, .48, .18), 700), win=((.62, .50, 1.0), 26), key=((1.0, .68, .40), 36), rim=((.60, .46, 1.0), 44), air=(.014, (1, .82, .66))),
    "night": dict(sky=((.005, .010, .032), (.016, .030, .078), (.05, .07, .14), 1.3), beam=((.46, .62, 1.0), 260), win=((.42, .58, 1.0), 44), key=((1.0, .68, .40), 38), rim=((.46, .58, 1.0), 40), air=(.014, (.96, .88, .84))),
    "snow": dict(sky=((.14, .19, .32), (.32, .38, .50), (.58, .62, .70), .9), beam=((.72, .84, 1.0), 420), win=((.68, .82, 1.0), 62), key=((1.0, .74, .50), 36), rim=((.66, .80, 1.0), 44), air=(.013, (.94, .96, 1.0))),
    "autumn": dict(sky=((.05, .08, .16), (.24, .20, .22), (.62, .34, .18), .9), beam=((1.0, .62, .32), 700), win=((.80, .74, .80), 34), key=((1.0, .74, .48), 34), rim=((1.0, .60, .34), 44), air=(.013, (1, .88, .74))),
    "cold": dict(sky=((.006, .012, .036), (.020, .036, .090), (.06, .08, .15), 1.3), beam=((.50, .66, 1.0), 520), win=((.46, .62, 1.0), 62), key=((.60, .72, 1.0), 32), rim=((.50, .66, 1.0), 46), air=(.015, (.76, .86, 1.0)))}


def indoor(hour, wins, w=4.8, back=2.0, front=-4.4, h=2.75, at=(0, -.2, .4), key=1.0, beam=1.0, side=1, spot=26, n=1, dusty=True):
    """sky, sun and air of a room; returns the function that lights the people"""
    H = HOUR[hour]; t = small(); city.sky(*H["sky"][:3], H["sky"][3], .5)
    for k, (p, nrm, ww, hh) in enumerate(wins):
        c, e = H["win"]; light("AREA", p + nrm * .16, e * min(1.6, ww * hh) / max(1, len(wins)) ** .5, c, max(ww, hh) * .9 * t, look=p + nrm * 2 + Vector((0, 0, -.5)), name="window")
        c, e = H["beam"]; aim = Vector(at) + Vector((p.x * .25, 0, 0)); d = (p - aim).normalized(); q = p + Vector((d.x * 2.2, d.y * 2.2, 0)) + Vector((0, 0, 2.3)); light("SPOT", q, e * beam * 2.4, c, .05 * t, look=p + (p - q) * .6, spot=spot, blend=.35, name="sunbeam")
    e, c = H["air"]; F().air(e * dict(morning=.45, gold=.55, autumn=.7).get(hour, .85), c, ((-w / 2, front - .2, 0), (w / 2, back - .02, h))); x1 = w / 2 - .25
    if dusty:
        dust(n, ((-w / 2 + .3, -1.8, .3), (w / 2 - .3, back - .3, 2.3)), 55, .0012, tuple(min(1, a + .1) for a in H["air"][1]) if hour in ("cold", "snow", "night") else (1.0, .74, .40))

    def rig(p):
        p = Vector(p); kc, ke = H["key"]; rc, re = H["rim"]; f = lambda x, y, z: Vector((clamp(x, -x1, x1), clamp(y, front, back - .30), clamp(z, .5, h - .25)))
        light("AREA", f(p.x - 1.5 * side, p.y - 2.5, p.z + .95), ke * key, kc, .9 * t, look=p, name="key"); light("AREA", f(p.x + 1.55 * side, p.y + 1.5, p.z + 1.25), re * key, rc, .7 * t, look=p + Vector((0, 0, .1)), name="rim"); light("AREA", f(p.x - 1.7 * side, p.y + 1.5, p.z + 1.1), re * .55 * key, kc, .6 * t, look=p, name="rim2"); light("AREA", f(p.x + 1.8 * side, p.y - 2.2, p.z + .5), ke * .28 * key, rc, 1.0 * t, look=p, name="fill")
    return rig


def outrig(key, rim, kc, rc, side=1):
    return lambda p: F().rig(p, key, rim, kc, rc, side)


# ------------------------------------------------------------------ outside
SHOPS = dict(diner=25, barber=21, bakery=23, bank="BANK", hardware=27, books=29, market=31, theater="THEATER", hotel="HOTEL", pharmacy="PHARMACY")


def shop_x(key):
    """the middle of a shop, known before the street is built"""
    N = town.NAMES; x = -(sum(s["w"] for s in N[:4]) + N[4]["w"] / 2)
    for s in N:
        if (s.get("num") or s["sign"]) == key:
            return x + s["w"] / 2
        x += s["w"]


def foutca(n, ido="dusk", bolt="diner", auto=None, halad=False):
    P = F(); snow = ido == "snow"; day = ido == "morning"; X = shop_x(SHOPS[bolt]); town.CLEAR = (X - 2.9, X + 2.9); M, S = town.street(lit=.35 if day else 1.0, lamps=0.0 if day else 1.0, trees=not snow, skip=tuple(i for i, x in enumerate((-15.5, 23.5, 30.5, 14.0, 26.0, 40.0)) if i in (0, 1, 3) or abs(x - X) < 4.6), leaves=None if snow else (.42, .085, .012)); s = S[SHOPS[bolt]]; o = Vector((s.x, -2.55, 0))
    {"dusk": town.sky_dusk, "morning": town.sky_morning, "night": lambda: (city.sky((.004, .008, .026), (.012, .026, .070), (.07, .07, .13), 1.0, .5), light("AREA", (-9, -14, 12), 900, (.36, .52, 1.0), 5 * small(), look=(1, -2, 1), name="moon")), "snow": town.sky_winter}[ido]()
    P.lit_windows(S, P.evening([25, 27, 29, 23, 21]) if not day else {}); town.snow_all(.97) if snow else None
    if auto:
        c = cars.pickup() if auto == "pickup" else cars.flash_car(auto, (.05, .05, .055) if auto == "sedan" else (.36, .30, .20) if auto == "coupe" else (.85, .42, .05)); c.drive([o.x + 2.7] * n if not halad else [o.x - 5.2 + 10.4 * i / max(1, n - 1) for i in range(n)], y=-6.0 if not halad else -4.9)
    P.main_air(.0042 if not snow else .0035, (1.0, .80, .60) if not snow else (.80, .88, 1.0)); dust(n, ((o.x - 3, -8, .3), (o.x + 3, -1, 4)), 45, .0014) if not snow else None
    return Place("foutca", o, (-4.0, 4.0, -9.5, -1.6, .35, 3.2), town.ground_z(), outrig(*{"dusk": (62, 150, (1.0, .72, .44), (.46, .52, 1.0)), "morning": (40, 120, (1.0, .84, .64), (1.0, .70, .42)), "night": (58, 130, (1.0, .70, .42), (.42, .55, 1.0)), "snow": (62, 150, (1.0, .74, .48), (.46, .62, 1.0))}[ido]), 36)


def kert(n, ido="summer"):
    P = F(); L = dict(summer=dict(), autumn=dict(col=((.050, .046, .018), (.075, .062, .022)), tip=(.22, .17, .060), blades=40000, high=.085, wind=1.3), gold=dict(col=((.050, .090, .018), (.090, .135, .026)), tip=(.34, .38, .060), high=.10, wind=1.2), snow=dict(blades=0))[ido]
    getattr(yard, "sky_" + ido)(1.0); yard.lawn(n, deep=0, **L); yard.oak(n, **dict(summer={}, autumn=dict(leaf=((.20, .055, .010), (.46, .17, .022)), dens=8000, wind=1.6), gold=dict(wind=1.2), snow=dict(dens=0, wind=.6))[ido]); yard.fence(); yard.house(n, lit=dict(summer=1.0, autumn=1.0, gold=.35, snow=.8)[ido])
    yard.far(*dict(summer=(), autumn=(((.050, .034, .022), (.040, .038, .030), (.060, .032, .020)), (.05, .07, .14), .45), gold=(((.030, .040, .020), (.045, .050, .022), (.026, .030, .022)), (.52, .36, .24), .36), snow=(((.10, .11, .13), (.13, .14, .16), (.08, .09, .11)), (.45, .50, .60), .45))[ido])
    if ido == "autumn":
        yard.fallen(620)
    if ido == "snow":
        town.snow_all(.98); yard.snowman((-1.75, 2.2, 0), .92)
    if ido == "summer":
        yard.fireflies(n)
    dens, col = dict(summer=(.006, (1.0, .74, .52)), autumn=(.006, (.70, .80, 1.0)), gold=(.0085, (1.0, .74, .46)), snow=(.010, (.85, .92, 1.0)))[ido]; P.air(dens, col, ((-14, -7, -.4), (14, 24, 9))); dust(n, ((-2, -2, .2), (2.5, 3, 2.4)), 50, .0020) if ido == "gold" else None
    return Place("kert", (-.2, .2, 0), (-3.4, 2.4, -5.2, -1.3, .30, 2.6), None, outrig(*dict(summer=(44, 110, (1.0, .72, .44), (1.0, .55, .28)), autumn=(42, 100, (1.0, .72, .44), (.40, .56, 1.0)), gold=(50, 210, (1.0, .76, .50), (1.0, .62, .26)), snow=(42, 95, (1.0, .82, .62), (.60, .75, 1.0)))[ido]), 32)


WATER = dict(dawn=((.62, .44, .40), (1.0, .82, .62), (1.0, .60, .34)), golden=((.70, .42, .28), (1.0, .76, .50), (1.0, .58, .24)), storm=((.30, .36, .44), (.80, .86, 1.0), (.56, .72, 1.0)))


def _lake(n, ido):
    P = F(); getattr(lake, ido)(); lake.water(n); h, kc, rc = WATER[ido]; lake.shore(h); lake.reeds(n, ((-2.9, 2.6, 46), (3.1, 3.3, 40), (-4.4, 4.6, 40)), col=(.20, .13, .040) if ido == "golden" else (.13, .16, .045)); lake.rain(n) if ido == "storm" else None
    P.air(.0055, h, ((-34, -7, -.2), (34, 60, 12))); P.air(.040, h, ((-34, 3.2, -.1), (34, 40, .75))); dust(n, ((-1.8, -2.5, .1), (1.8, 2, 2.2)), 50, .0016) if ido != "storm" else None; return outrig(34, 110, kc, rc)


def to(n, ido="dawn"):
    r = _lake(n, ido); z = .36; lake.dock(0, -1.30, 7.0, 1.70, z); return Place("to", (0, 0, z), (-3.2, 3.2, -5.0, -2.3, .15, 2.2), lambda x, y: z, r, 32)


def csonak(n, ido="dawn"):
    r = _lake(n, ido); lake.boat(n, 0.0, 0.0, (0, 0)); lake.rings(n, (.9, -.7, 0), (-.25, 1.2, 2.6), .55); return Place("csonak", (0, 0, 0), (-2.4, 2.4, -5.0, -2.2, .35, 2.0), lambda x, y: -.03, r, 32)


def tengerpart(n, ido="golden"):
    P = F(); lake.golden() if ido == "golden" else town.sky_morning() if ido == "morning" else (city.sky((.004, .010, .032), (.016, .034, .090), (.09, .11, .20), 1.2, .5, sun=((.25, 1, .22), (.70, .80, 1.0), 1.6)), light("SUN", (0, 0, 9), .9, (.50, .66, 1.0), .03, look=(-1.6, -6, 5.5), name="moon")); h, kc, rc = WATER["golden" if ido != "night" else "storm"]
    lake.water(n, wave=1.6, y1=120, name="seawater"); sd = city.stone("sand", (.50, .37, .23) if ido != "night" else (.26, .27, .30), 5.0, .35, rough=(.85, 1.0)); q = Mesh(); nx, ny = 60, 26; shore = 3.0
    q.loft([[(lerp(-16, 16, i / nx), lerp(-6, shore + 2.2, j / ny), .04 * noise(lerp(-16, 16, i / nx) * .9, j * .4) + (.0 if lerp(-6, shore + 2.2, j / ny) < 1.6 else -.30 * ((lerp(-6, shore + 2.2, j / ny) - 1.6) / 3.6) ** 1.3)) for i in range(nx + 1)] for j in range(ny + 1)], sd, False, False); o = q.obj("sand"); o.location = (0, 0, .13)
    fm = material("foam", None, Base_Color=(.86, .88, .90, 1), Roughness=.6, Alpha=.75); fm.surface_render_method = "BLENDED"
    for k in range(3):                                                         # three lines of foam that come and go
        f = Mesh(); rows = [[(lerp(-15, 15, i / 120), yy + .16 * math.sin(i * .35 + k * 2) + .07 * math.sin(i * 1.3 + k), .012 + .004 * k) for i in range(121)] for yy in (0, .05 + .05 * k)]; f.loft(rows, fm, False, False); o = f.obj("foam%d" % k); animate(o, [(.05 * math.sin(i / 60 + k), 2.75 + k * .85 + .26 * math.sin(i / 60 * .9 + k * 1.7), .0) for i in range(n)])
    wd = city.wood("pier", (.15, .10, .065), 1.3, .7); p = Mesh(); [p.cyl((5.0 + (j % 2) * 1.6, 5 + j * 1.3, -1), (5.0 + (j % 2) * 1.6, 5 + j * 1.3, 1.45), .10, wd, 12) for j in range(16)]; p.box((5.8, 15, 1.5), (2.3, 21, .14), wd); [p.box((x, 15, 2.25), (.06, 21, .07), wd) for x in (4.75, 6.85)]; [p.cyl((x, 5 + j * 1.6, 1.5), (x, 5 + j * 1.6, 2.3), .035, wd, 8) for x in (4.75, 6.85) for j in range(14)]; p.box((5.8, 24.6, 2.9), (3.4, 2.6, 2.6), flat("pierhouse", (.42, .20, .12), .8)); p.box((5.8, 24.6, 4.3), (3.8, 3.0, .25), flat("pierroof", (.08, .09, .11), .7)); p.obj("pier")
    P.air(.0060, h, ((-34, -7, -.2), (34, 70, 12))); dust(n, ((-2, -2.5, .2), (2, 2, 2.4)), 40, .0016) if ido == "golden" else None
    return Place("tengerpart", (0, 0, .15), (-3.4, 3.4, -5.4, -1.4, .20, 2.4), lambda x, y: .15, outrig(44, 170 if ido != "night" else 110, kc if ido != "night" else (1.0, .72, .46), rc if ido != "night" else (.50, .66, 1.0)), 32)


def _train(n, moves, snow=False):
    """two coaches with lit windows; moves(i) = how far it went"""
    r = empty("train"); q = Mesh(); gm, cm = city.wood("coach", (.055, .110, .070), .5, .22, 0), city.wood("coachcream", (.60, .50, .32), .5, .25, 0); ch = diner.CH(); dk = flat("undercar", (.018, .018, .020), .7)
    for c in range(4):
        X = -6.6 + c * 8.4 - 6; q.box((X, .0, .55), (8.1, 2.5, .95), gm); q.box((X, 0, 2.32), (8.1, 2.5, .42), gm); q.box((X, 0, 1.06), (8.12, 2.52, .05), ch); q.box((X, 0, 2.10), (8.12, 2.52, .05), ch); q.loft([[(X - 4.05, 1.25 * math.cos(a), 2.52 + .42 * math.sin(a)) for a in [math.pi * i / 14 for i in range(15)]], [(X + 4.05, 1.25 * math.cos(a), 2.52 + .42 * math.sin(a)) for a in [math.pi * i / 14 for i in range(15)]]], flat("coachroof", (.10, .11, .12), .5), False, False); q.box((X, 0, -.12), (7.6, 2.1, .4), dk)
        [q.box((X - 4.05 + 8.1 * i / 7, -1.17, 1.58), (.24, .16, 1.06), cm) for i in range(8)]; q.box((X, 1.1, 1.58), (8.1, .1, 1.06), flat("coachin", (.30, .17, .08), .6))
        [q.cyl((X + a, -1.02, -.28), (X + a, -.90, -.28), .40, dk, 24) for a in (-3.0, -2.0, 2.0, 3.0)]
        for i in range(7):
            x = X - 4.05 + 8.1 * (i + .5) / 7; q.box((x, -.62, 1.22), (.62, .5, .62), flat("coachseat", (.24, .030, .028), .9)); q.box((x - .30, -.55, 1.62), (.10, .5, .72), flat("coachseat", (.24, .030, .028), .9))
        g = Mesh(); g.box((X, .9, 1.62), (7.9, .02, .98), glow("coachlight", (1.0, .60, .26), 1.7)); o = g.obj("coachglow", r); o.visible_shadow = False
        for i in (1, 3, 5):
            l = light("AREA", (X - 4.05 + 8.1 * i / 7, -.2, 2.2), 26, (1, .66, .36), .8, look=(X - 4.05 + 8.1 * i / 7, -3, .6), name="coachlamp", shadow=False); l.parent = r
    q.obj("coaches", r, .015, 2); g = Mesh(); [g.box((-6.6 + c * 8.4 - 6, -1.20, 1.58), (8.0, .012, 1.0), city.mats()["glass"]) for c in range(4)]; o = g.obj("coachglass", r); o.visible_shadow = False
    animate(r, [(moves(i), 3.05, -.62) for i in range(n)]); return r


def allomas(n, ido="night", vonat="all"):
    P = F(); snow = ido == "snow"; {"night": lambda: (city.sky((.004, .008, .026), (.014, .026, .070), (.07, .08, .14), 1.0, .5), light("AREA", (-9, -12, 10), 700, (.36, .52, 1.0), 5 * small(), look=(1, 0, 1), name="moon")), "morning": town.sky_morning, "snow": town.sky_winter}[ido]()
    q = Mesh(); pv = city.stone("platform", (.27, .25, .22), 1.0, .25, (1.3, 1.3), cracks=.28); q.box((0, -2.2, -.5), (44, 7.4, 1.0), pv); q.box((0, 1.42, .004), (44, .16, .012), flat("yellowline", (.62, .42, .05), .7)); q.box((0, 12, -1.1), (60, 21, .2), city.stone("ballast", (.10, .095, .09), 6.0, .9)); [q.box((0, y, -.93), (44, .07, .14), flat("rail", (.30, .28, .27), .25, 1.0)) for y in (2.35, 3.75)]; [q.box((-20 + i * .7, 3.05, -.99), (.24, 2.4, .10), city.wood("sleeper", (.07, .045, .03), 1, .9)) for i in range(58)]; q.obj("platform", None, .01)
    M = city.mats(); [town.globe_lamp(M, x, .95, 1.0, abs(x) < 4, .62) for x in (-6.6, -2.6, 3.4, 8.0)]; b = furn.bench(1.5, "walnut"); put(b, (1.58, .60), -12); M = [furn.post((x, -.0 + .95 * 0 + 1.05, 0), 3.4, "green") for x in (-4.6, 5.6)]
    s = empty("stationsign", None, (-1.50, 1.12, 2.45)); z = Mesh(); z.box((0, 0, 0), (1.7, .06, .36), flat("signblue", (.030, .055, .13), .4, 0, Coat_Weight=.4)); z.box((0, -.005, 0), (1.62, .06, .28), flat("signcream", (.70, .62, .44), .5)); [z.cyl((x, 0, .15), (x, 0, 1.0), .012, flat("iron", (.018, .018, .020), .5, .4), 8) for x in (-.7, .7)]; z.obj("sb", s, .006); text("MAPLE GROVE", .185, flat("signink", (.03, .04, .09), .5), .006, s, (0, -.040, -.062), font=town.F("AlfaSlabOne-Regular.ttf")); c = furn.wall_clock((1.05, 1.10, 2.62), 1.35, (9, 2)); [setattr(c, "location", (1.05, 1.10, 2.62))]
    if vonat != "nincs":
        go = (lambda i: 0.0) if vonat == "all" else (lambda i: 1.15 * max(0, i / 60 - .15) ** 2.0); _train(n, go); sm = props.smoke_mat("trainsteam", (.80, .80, .84), .55, .05, 5.0); it = [(-1.2 + j * .16, Vector((-3.2 + 6.4 * rnd(j, 3), 1.75, -.35)), Vector((.25 * (rnd(j, 5) - .5), -.30, .42)), .10, .42 + .25 * rnd(j, 4), 1.9, .36) for j in range(int(n / 60 * 6) + 8)]; props.puffs(n, it, sm, 4.0) if not P.PLAIN else None
    town.hills(snow=snow); town.snow_all(.95) if snow else None; P.air(.0075, (.90, .88, .92) if ido != "morning" else (1.0, .88, .72), ((-24, -7, -.3), (24, 9, 7)))
    return Place("allomas", (0, 0, 0), (-3.6, 3.6, -5.4, -1.4, .35, 2.6), None, outrig(*{"night": (60, 130, (1.0, .72, .44), (.46, .60, 1.0)), "morning": (40, 150, (1.0, .84, .64), (1.0, .72, .44)), "snow": (62, 140, (1.0, .76, .50), (.50, .66, 1.0))}[ido]), 34)


def _porch(n, ido, x0=-2.6, x1=2.6, y0=-1.15, y1=1.25, rail=True, z=0.0):
    """floor boards, posts and the wall of a wooden house"""
    q = Mesh(); fl = furn.wood("grey", 1.1, .6, 1); k = int((x1 - x0) / .14); [q.box((x0 + (i + .5) * .14, (y0 + y1) / 2, z - .02), (.134, y1 - y0, .04), fl) for i in range(k)]; q.box(((x0 + x1) / 2, y0 + .02, z - .14), (x1 - x0, .05, .22), furn.paint("white")); q.obj("porchfloor", None, .002)
    cb = town.clapboard("porchboards", (.42, .47, .46)); w = Mesh(); return q, cb, w


def veranda(n, ido="dusk"):
    P = F(); {"dusk": yard.sky_summer, "morning": yard.sky_gold, "snow": yard.sky_snow}[ido](); _, cb, w = _porch(n, ido); wins = ((-1.45, 1.45, .84, 1.20), (1.45, 1.45, .84, 1.20)); door_ = (0, 1.06, 1.02, 2.12); y1 = 1.25; furn.wall_with_holes(w, -5, 5, 3.0, [*wins, door_], lambda a, z, da, dz: ((a, y1 + .06, z), (da, .12, dz)), cb); w.obj("housewall")
    lit = glow("roomglow", (1.0, .60, .26), 1.25 if ido != "morning" else .30); g = Mesh(); [g.box((x, y1 + .30, z), (ww, .02, hh), lit) for x, z, ww, hh in wins]; g.obj("roomglow"); [furn.window((x, y1, z), ww, hh, "back", "white", (.60, .46, .28), (1, 1)) for x, z, ww, hh in wins]; put(furn.door("red", glass=True), (0, y1 + .02))
    [furn.post((x, -1.02, 0), 2.75, "white", .065) for x in (-2.45, 2.45)]; r = Mesh(); wh = furn.paint("white"); r.box((0, -1.02, 2.72), (5.3, .16, .18), wh); r.box((0, .10, 2.86), (5.4, 2.6, .08), furn.paint((.36, .44, .44))); [r.box((s * 2.45, .10, z), (.05, 2.1, .06), wh) for s in (-1, 1) for z in (.30, .86)]; [r.box((s * 2.45, -.9 + j * .16, .58), (.035, .035, .54), wh) for s in (-1, 1) for j in range(13)]; r.obj("porchroof", None, .006)
    [put(furn.rocking_chair("oak"), (x, .35), f) for x, f in ((-.78, 28), (.78, -28))]; t = furn.table(.46, .46, .50, "walnut", None, True); put(t, (0, .42)); put(furn.plant(1.1), (-2.05, .95)); put(furn.plant(.9), (2.05, .95)); l = furn.pendant((0, .15, 2.30), 2.82, "red", 46, k=.8)
    yard.lawn(n, deep=0, blades=0 if ido == "snow" else 16000, near=(-3.4, 3.4, -4.4, -1.3)) if False else None; gr = Mesh(); gr.box((0, -4.2, -.30), (30, 6.0, .1), city.stone("yardground", (.050, .085, .022) if ido != "snow" else (.70, .74, .80), 4.0, .7, rough=(.9, 1.0))); gr.obj("ground")
    town.snow_all(.9) if ido == "snow" else None; P.air(.010, (1.0, .82, .62) if ido != "snow" else (.86, .92, 1.0), ((-5, -6, -.3), (5, 1.2, 3))); yard.fireflies(n, ((-2.4, -2.6, .3), (2.4, -1.0, 1.8)), 14) if ido == "dusk" else None
    return Place("veranda", (0, 0, 0), (-2.2, 2.2, -5.2, -1.6, .30, 2.4), None, outrig(*{"dusk": (52, 46, (1.0, .70, .42), (1.0, .56, .28)), "morning": (50, 60, (1.0, .82, .60), (1.0, .66, .36)), "snow": (52, 60, (1.0, .76, .52), (.60, .75, 1.0))}[ido]), 32)


def bejarat(n, ido="snow", nyit=None):
    P = F(); {"snow": yard.sky_autumn, "night": yard.sky_autumn, "dusk": yard.sky_summer}[ido](); snow = ido == "snow"; _, cb, w = _porch(n, ido, -1.5, 1.5, -.55, 1.05); y1 = 1.05; wins = ((-1.62, 1.50, .80, 1.10), (1.62, 1.50, .80, 1.10)); furn.wall_with_holes(w, -5, 5, 5.0, [*wins, (0, 1.06, 1.02, 2.12)], lambda a, z, da, dz: ((a, y1 + .06, z), (da, .12, dz)), cb); w.obj("housewall")
    g = Mesh(); [g.box((x, y1 + .32, z), (ww, .02, hh), glow("roomglow", (1.0, .58, .24), 1.5)) for x, z, ww, hh in wins]; g.obj("roomglow"); [furn.window((x, y1, z), ww, hh, "back", "white", (.62, .30, .16), (1, 1)) for x, z, ww, hh in wins]; d = furn.door("red", glass=False, number=9); put(d, (0, y1 + .02)); leaf = next(c for c in d.children if c.name.startswith("leaf")); hall = Mesh(); hall.box((0, y1 + 1.3, 1.1), (1.6, .05, 2.4), flat("hall", (.55, .36, .18), .8)); hall.box((0, y1 + .7, .0), (1.4, 1.2, .03), furn.wood("oak")); [hall.box((s * .75, y1 + .7, 1.1), (.05, 1.2, 2.4), flat("hall", (.55, .36, .18), .8)) for s in (-1, 1)]; hall.obj("hall"); hl = light("AREA", (0, y1 + .8, 2.1), 0, (1.0, .66, .36), .7, look=(0, -1.2, .6), name="hall")
    if nyit is not None:                                                        # the door opens inwards at this second and the warm light falls out
        u = [smooth(nyit, nyit + .75, i / 60) for i in range(n)]; animate(leaf, None, [Quaternion((0, 0, 1), 1.75 * v) for v in u]); curve(hl.data, "energy", 0, [.01 + 150 * v for v in u])
    r = Mesh(); wh = furn.paint("white"); [r.box((s * 1.30, -.42, 1.25), (.13, .13, 2.5), wh) for s in (-1, 1)]; r.box((0, .28, 2.58), (3.1, 1.75, .14), wh); r.add([(-1.65, -.62, 2.65), (1.65, -.62, 2.65), (0, -.62, 3.35), (-1.65, 1.05, 2.65), (1.65, 1.05, 2.65), (0, 1.05, 3.35)], [(0, 1, 2), (0, 2, 5, 3), (1, 4, 5, 2)], furn.paint((.10, .12, .15))); r.obj("porchroof", None, .006); M = city.mats(); light("POINT", (.0, .15, 2.32), 26, (1, .62, .30), .06, name="lantern"); b = Mesh(); b.lathe([(.05, 2.26), (.075, 2.32), (.05, 2.40), (.02, 2.50)], glow("porchlamp", (1.0, .62, .28), 7), 18, Matrix.Translation((0, .15, 0))); o = b.obj("porchlamp"); o.visible_shadow = False
    m = Mesh(); m.box((0, .52, .012), (.80, .46, .022), city.stone("mat", (.16, .075, .035), 16, .6, rough=(.95, 1.0))); m.obj("mat"); st = Mesh(); [st.box((0, -.72 - .30 * j, -.09 - .15 * j), (2.0, .34, .15), city.stone("stepstone", (.36, .34, .32), 1.2, .2)) for j in range(2)]; st.box((0, -4.5, -.40), (30, 8, .1), city.stone("yardsnow", (.70, .74, .80), 3.0, .5, rough=(.8, 1.0)) if snow else city.stone("yardground", (.040, .060, .020), 4.0, .7, rough=(.9, 1.0))); st.obj("steps", None, .02, 2)
    town.snow_all(.95) if snow else None; props.snow(n, ((-3.2, -2.0, -.3), (3.2, .4, 4.2)), 260, .012, .25, .9, 3.0, 2) if snow and not P.PLAIN else None; P.air(.012, (.90, .90, .96), ((-5, -6, -.4), (5, 1.0, 5)))
    return Place("bejarat", (0, -.05, 0), (-2.2, 2.2, -5.2, -1.5, .25, 2.4), None, outrig(46, 70, (1.0, .74, .48), (.46, .62, 1.0)), 32)


def palya(n, ido="night", tabla="HOME 3  GUEST 3"):
    P = F(); yard.sky_autumn() if ido == "night" else yard.sky_gold(); yard.lawn(n, deep=0, high=.045, blades=52000, near=(-3.6, 3.6, -4.4, 8)); q = Mesh(); dirt = city.stone("infield", (.30, .14, .065), 4.0, .4, rough=(.9, 1.0)); wh = flat("chalkline", (.80, .80, .76), .9); q.lathe([(.001, .058), (1.35, .056), (1.45, .02)], dirt, 48, Matrix.Translation((0, 4.2, 0))); q.box((0, 4.2, .062), (.44, .30, .02), wh); q.obj("mound")
    f = Mesh(); gn = furn.wood("green", 1.0, .5, 2); [f.box((-14 + i * .5, 17, .95), (.48, .06, 1.9), gn) for i in range(57)]; f.box((0, 16.95, 1.95), (28, .10, .10), flat("fencecap", (.62, .46, .07), .6)); f.obj("outfield"); s = empty("scoreboard", None, (0, 16.4, 3.7)); b = Mesh(); b.box((0, 0, 0), (6.4, .25, 2.3), flat("board", (.020, .060, .036), .6)); [b.box((x, .1, -2.5), (.25, .25, 3.0), gn) for x in (-2.4, 2.4)]; [b.box((0, -.14, z), (6.5, .06, .10), flat("fencecap", (.62, .46, .07), .6)) for z in (-1.15, 1.15)]; b.obj("board", s, .02); lt = glow("scorelight", (1.0, .74, .34), 3.0)
    [text(w, .72, lt, .01, s, (0, -.17, .30 - j * 1.0), font=town.F("AlfaSlabOne-Regular.ttf"), bevel=0) for j, w in enumerate(tabla.split("  "))]
    for x in (-9.5, 9.5):                                                       # floodlights
        m = Mesh(); m.cyl((x, 15.5, 0), (x, 15.5, 9), .13, flat("mast", (.18, .19, .20), .5, .5), 10); m.box((x, 15.4, 9.2), (2.3, .15, 1.1), flat("mast", (.18, .19, .20), .5, .5)); m.obj("mast"); g = Mesh(); [g.ball((x - .85 + .57 * i, 15.25, 8.95 + .5 * j), (.21, .08, .21), glow("flood", (1.0, .92, .76), 26 if ido == "night" else 3), 14, 8) for i in range(4) for j in range(2)]; o = g.obj("floods"); o.visible_shadow = False
        light("SPOT", (x, 15.2, 9.1), 5200 if ido == "night" else 300, (1.0, .92, .78), .25 * small(), look=(x * .10, .5, 0), spot=44, blend=.6, name="flood")
    b = furn.bench(1.7, "oak"); put(b, (0, .92), 0); P.air(.0085, (.94, .94, 1.0) if ido == "night" else (1.0, .80, .54), ((-15, -6, -.3), (15, 18, 11)))
    return Place("palya", (0, 0, .02), (-3.4, 3.4, -5.4, -1.4, .30, 2.6), None, outrig(*((50, 150, (1.0, .80, .58), (.80, .88, 1.0)) if ido == "night" else (48, 190, (1.0, .78, .52), (1.0, .64, .30)))), 32)


def tetoterasz(n, ido="night"):
    P = F(); (city.sky((.006, .010, .034), (.030, .026, .080), (.16, .09, .15), 1.1, .5), light("AREA", (-8, -10, 9), 500, (.38, .50, 1.0), 5 * small(), look=(0, 0, 1), name="moon")) if ido == "night" else lake.golden(.80) if ido == "morning" else P.dusk(1.0)
    q = Mesh(); q.box((0, 0, -.05), (14, 9, .1), city.stone("rooffelt", (.13, .125, .12), 2.2, .3, (1.1, 1.1), cracks=.25)); br = city.brick("parapet", (.24, .085, .055), (.14, .050, .036)); q.box((0, 1.55, .46), (14, .26, .92), br); q.box((0, 1.55, .95), (14, .36, .07), city.stone("coping", (.40, .36, .30), 1.0, .2)); q.obj("roof"); city.far_city(1.0, 26) if ido != "morning" else None
    r2 = lambda j, k: rnd(j * 3.1, k)
    for j in range(16):                                                         # towers with lit windows, near and far
        x = -17 + j * 2.25 + .8 * r2(j, 1); y = 9 + 8 * r2(j, 2); h = .5 + 2.1 * r2(j, 3) if ido == "morning" else 2 + 6.5 * r2(j, 3); w = 1.6 + 1.2 * r2(j, 4); b = Mesh(); b.box((x, y, h / 2 - 3), (w, w, h + 6), flat("tower%d" % (j % 3), ((.030, .028, .045), (.045, .034, .042), (.024, .030, .052))[j % 3], .8)); g = [glow("tw%d" % c, col, 1.6) for c, col in enumerate(((1.0, .62, .26), (1.0, .76, .46), (.70, .82, 1.0)))]
        for a in range(int(w / .34)):
            for c in range(int((h + 2) / .5)):
                if r2(j * 31 + a * 7 + c, 5) < (.10 if ido == "morning" else .34):
                    b.box((x - w / 2 + .2 + a * .34, y - w / 2 - .006, h - .35 - c * .5), (.16, .01, .24), g[int(r2(j + a * 3 + c, 6) * 2.99)])
        b.obj("tower")
    pts = [Vector((-3.6 + 7.2 * i / 40, 1.25, 2.65 - .42 * math.sin(math.pi * ((i / 40 * 2) % 1)))) for i in range(41)]; w = Mesh(); w.pipe(pts, .006, flat("wire", (.02, .02, .02), .6), 6); [w.cyl((x, 1.42, .9), (x, 1.30, 2.70), .030, furn.wood("grey"), 10) for x in (-3.6, 0, 3.6)]; w.obj("string"); b = Mesh(); [b.ball(p + Vector((0, 0, -.055)), (.040, .040, .050), glow("stringbulb", (1.0, .62, .26), 14), 14, 10) for p in pts[1::3]]; o = b.obj("bulbs"); o.visible_shadow = False; [light("POINT", (x, 1.10, 2.30), 14, (1, .62, .28), .08, name="lantern") for x in (-1.9, 0, 1.9)]
    [put(furn.crates((x, .30), 8 * x, 1), (x, .30), 8 * x) for x in (-.62, .62)]; t = Mesh(); t.cyl((-2.75, .75, .95), (-2.75, .75, 2.35), .70, furn.wood("oak", 1.2, .6, 2), 26); t.lathe([(.76, 2.35), (.02, 2.85)], flat("tankroof", (.10, .08, .075), .8), 26, Matrix.Translation((-2.75, .75, 0))); [t.cyl((-2.75 + .5 * a, .75 + .4 * c, 0), (-2.75 + .45 * a, .75 + .36 * c, .98), .035, flat("iron", (.018, .018, .020), .5, .4), 8) for a in (-1, 1) for c in (-1, 1)]; t.obj("tank"); P.air(.0060, (.92, .86, .90), ((-14, -6, 0), (14, 20, 8)))
    return Place("tetoterasz", (0, 0, 0), (-2.8, 2.8, -4.4, -1.4, .30, 2.6), None, outrig(52, 120, (1.0, .72, .44), (.52, .50, 1.0)), 32)


def temeto(n, ido="morning", nev="MOM"):
    P = F(); snow = ido == "snow"; {"morning": yard.sky_gold, "snow": yard.sky_snow, "autumn": yard.sky_autumn}[ido](); yard.lawn(n, deep=0, blades=0 if snow else 46000, col=((.050, .080, .018), (.085, .120, .026)) if ido == "morning" else ((.050, .046, .018), (.075, .062, .022)), tip=(.32, .34, .060) if ido == "morning" else (.22, .17, .06)); yard.oak(n, dens=0 if snow else 9000, swing=False, leaf=((.20, .055, .010), (.46, .17, .022)) if ido != "morning" else ((.030, .062, .012), (.085, .130, .022))); yard.far(tower=False)
    st = city.stone("gravestone", (.40, .39, .37), 2.0, .25); q = Mesh(); rows = []
    for y in (-.075, .075):
        rows.append([(-.36, y, 0), (.36, y, 0), (.36, y, .62), *[(.36 * math.cos(a), y, .62 + .26 * math.sin(a)) for a in [math.pi * i / 14 for i in range(1, 14)]], (-.36, y, .62)])
    q.loft(rows, st, True, True, False); q.box((0, 0, .05), (.92, .34, .10), st); g = q.obj("stone", None, .012, 3); g.location = (0, .60, .03); text(nev, .20 if len(nev) < 7 else 1.25 / len(nev), flat("engraved", (.10, .095, .09), .9), .004, g, (0, -.079, .50), font=town.F("PlayfairDisplay-Black.ttf"), bevel=0)
    for j, (x, y) in enumerate(((-2.4, 3.6), (-.9, 4.6), (2.6, 4.4), (-3.6, 6.0), (.8, 6.4), (4.2, 6.4))):
        o = link(bpy.data.objects.new("stone2", g.data)); o.location = (x, y, .0); o.scale = (.95,) * 3; o.rotation_euler = (0, .04 * (rnd(j, 3) - .5), .2 * (rnd(j, 4) - .5))
    town.snow_all(.96) if snow else yard.fallen(260); P.air(.0085, (1.0, .80, .54) if ido == "morning" else (.85, .92, 1.0), ((-14, -7, -.4), (14, 24, 9))); dust(n, ((-2, -2, .2), (2, 2, 2.2)), 40, .0018) if ido == "morning" else None
    return Place("temeto", (0, 0, .02), (-3.0, 2.4, -5.0, -1.3, .30, 2.4), None, outrig(*((46, 170, (1.0, .80, .56), (1.0, .64, .28)) if ido == "morning" else (44, 95, (1.0, .80, .60), (.56, .72, 1.0)))), 32)


# ------------------------------------------------------------------ his own rooms
def dolgozo(n):
    P = F(); den.room(n); dust(n, ((-1.8, -1.6, .3), (1.8, 1.8, 2.6)), 45, .0012); return Place("dolgozo", (0, 0, 0), (-1.9, 1.9, -3.75, -1.5, .55, 2.3), None, lambda p: P.den_light(1.0), 32)


def nappali(n, korszak=0, ures=False, eso=False, fa=False):
    P = F(); home.room(n, korszak, bare=ures, fire=0 if ures else 1.0, rain=1.0 if eso else 0.0); den.armchair() if not ures else None; put(furn.tree_xmas(n), (-1.62, .72)) if fa else None
    return Place("nappali", (0, 0, 0), (-1.85, 1.85, -4.2, -1.3, .45, 2.3), None, indoor("cold" if eso or ures else "night", (), 4.5, 1.9, -3.4, 2.6, n=n, key=1.15), 32)


def konyha(n, ido="morning", szin="green"):
    wins = furn.shell(4.8, 1.75, -4.3, 2.7, (.52, .42, .26) if szin != "yellow" else (.36, .42, .40), "tile", "red" if szin == "red" else "green" if szin == "green" else (.05, .05, .05), "white", ((-1.05, 1.62, .82, .92),), wains=None, curtain=(.62, .16, .10) if szin != "red" else (.60, .50, .30))
    put(furn.counter(1.95, szin, upper=False), (-1.05, 1.42)); put(furn.stove(), (.72, 1.42)); put(furn.fridge(), (1.92, 1.40)); u = Mesh(); m = furn.paint(szin, .4, .3); u.box((.45, 1.58, 1.98), (1.10, .32, .62), m); [u.box((.45 + s * .275, 1.41, 1.98), (.50, .02, .54), m) for s in (-1, 1)]; u.obj("uppers", None, .008, 2); q = put(furn.pot(1.0), (.53, 1.30, .90)); put(furn.shelf(.62, .62, .2, "white", "jars", 3.0, 2), (-2.02, 1.60, 1.50)) if False else None
    put(furn.table(1.25, .80, .76, "oak", (.66, .60, .48), False), (0, -.05)); [put(furn.chair("oak", .46, (.42, .06, .045)), (x, y), f) for x, y, f in ((-.86, -.02, 90), (.86, -.02, -90), (0, .60, 0))]; furn.pendant((0, -.05, 1.98), 2.7, "red" if szin != "red" else "cream", 60 if ido in ("night", "snow") else 24); furn.wall_clock((-.18, 1.73, 2.05), .95, (7, 10) if ido == "morning" else (6, 0)); furn.picture_frame((-2.36, .2, 1.65), .34, .42, None, "left"); put(furn.plant(.62), (-1.62, 1.45, .90))
    return Place("konyha", (0, 0, 0), (-2.0, 2.0, -4.2, -1.3, .55, 2.35), None, indoor(ido, wins, 4.8, 1.75, -4.3, 2.7, n=n), 32)


def gyerekszoba(n, ido="night", agyban=False):
    wins = furn.shell(4.4, 1.65, -4.2, 2.6, (.20, .27, .36), "wood", "oak", "white", ((-.62, 1.50, .92, 1.10),), wains="white", curtain=(.70, .56, .26)); put(furn.bed(.98, 1.90, .46, "white", (.46, .055, .045), person=agyban), (.92, .62)); put(furn.shelf(.86, 1.35, .28, "white", "toys", 5.0, 4), (-1.70, 1.46)); furn.rug((-.55, -.55), 1.7, 1.7, ((.52, .34, .08), (.62, .54, .40), (.10, .20, .30)), True)
    ns = furn.table(.42, .38, .50, "white"); put(ns, (.10, 1.28)); furn.table_lamp((.10, 1.30, .50), 16 if ido in ("night", "snow") else 5, (.62, .36, .10)); b = __import__("things").make("bear").o; b.location = (-1.62, 1.42, 1.38); s = Mesh(); gm = glow("starlight", (1.0, .80, .40), 2.0)
    for j in range(9):                                                          # paper stars on threads
        x, y, z = -1.6 + 3.3 * rnd(j, 1), .3 + 1.1 * rnd(j, 2), 1.95 + .4 * rnd(j, 3); p = [((.055 if i % 2 == 0 else .024) * math.sin(math.pi * i / 5), (.055 if i % 2 == 0 else .024) * math.cos(math.pi * i / 5)) for i in range(10)]; s.loft([[(x + a, y + d, z + c) for a, c in p] for d in (-.005, .005)], gm, True, True, False); s.cyl((x, y, z + .05), (x, y, 2.6), .0015, flat("thread", (.5, .5, .5), .8), 4)
    s.obj("stars"); return Place("gyerekszoba", (0, 0, 0), (-1.9, 1.9, -4.1, -1.2, .45, 2.2), None, indoor(ido, wins, 4.4, 1.65, -4.2, 2.6, n=n), 32)


def haloszoba(n, ido="night", agyban=False):
    wins = furn.shell(4.8, 1.75, -4.2, 2.7, (.30, .20, .18), "wood", "walnut", "white", (), ((-.35, 1.50, .90, 1.20),), paper=2, curtain=(.62, .50, .34)); put(furn.bed(1.50, 1.95, .48, "walnut", (.10, .20, .24), person=agyban, foot=.56), (0, .68)); 
    for s in (-1, 1):
        put(furn.table(.44, .40, .52, "walnut"), (s * 1.06, 1.38)); furn.table_lamp((s * 1.08, 1.42, .52), 15 if ido == "night" else 4, (.62, .44, .22), .95)
    furn.picture_frame((0, 1.74, 1.88), .62, .46, None, "back", "gold"); put(furn.shelf(1.0, 1.95, .42, "walnut", "empty", 1.0, 1), (1.95, 1.0), -90) if False else None; furn.rug((0, -.85), 2.6, 1.3); return Place("haloszoba", (0, 0, 0), (-2.0, 2.0, -4.1, -1.2, .45, 2.3), None, indoor(ido, wins, 4.8, 1.75, -4.2, 2.7, n=n), 32)


def padlas(n, ido="gold"):
    P = F(); q = Mesh(); wd = [furn.wood(t, 1.1, .7, 1) for t in ("walnut", "oak", "walnut")]; bk = [furn.wood(t, 1.1, .75, 2) for t in ("walnut", "oak", "walnut")]; W, Y1, Z = 3.0, 2.1, 3.0; R = .46; CZ = 1.78
    for i in range(38):                                                         # gable of boards with a round hole
        x = -W + (i + .5) * 2 * W / 38; top = Z * (1 - abs(x) / W) + .28; h = math.sqrt(max(0, R * R - x * x)) if abs(x) < R else 0
        for a, b in (((0, CZ - h), (CZ + h, top)) if h else ((0, top),)):
            q.box((x, Y1 + .02, (a + b) / 2), (2 * W / 38 - .004, .04, b - a), bk[i % 3])
    for s in (-1, 1):
        for i in range(24):
            u = (i + .5) / 24; q.box((s * W * (1 - u), -1.1, Z * u + .28), (.17, 6.5, .03), wd[i % 3], Matrix.Translation((s * W * (1 - u), -1.1, Z * u + .28)) @ Matrix.Rotation(s * math.atan2(Z, W), 4, "Y") @ Matrix.Translation((-s * W * (1 - u), 1.1, -Z * u - .28)))
    [q.box((-W + (i + .5) * .17, -1.1, -.02), (.165, 6.5, .04), wd[(i * 2) % 3]) for i in range(36)]
    for y in (1.35, -.45, -2.25):
        for s in (-1, 1):
            q.box((s * W / 2, y, Z / 2 + .20), (4.15, .11, .16), wd[0], Matrix.Translation((s * W / 2, y, Z / 2 + .2)) @ Matrix.Rotation(s * math.atan2(Z, W), 4, "Y") @ Matrix.Translation((-s * W / 2, -y, -Z / 2 - .2)))
        q.box((0, y, 2.36), (1.9, .10, .14), wd[1])
    q.obj("attic"); f = Mesh(); fr = furn.paint("cream"); f.pipe([Vector((R * math.cos(a), Y1 - .02, CZ + R * math.sin(a))) for a in [2 * math.pi * i / 40 for i in range(41)]], .040, fr, 10); [f.box((0, Y1, CZ), s, fr) for s in ((2 * R, .03, .035), (.035, .03, 2 * R))]; f.obj("roundwindow")
    furn.boxes_pile((-1.75, 1.35), 3.0, 6, 10); furn.boxes_pile((1.25, 1.45), 8.0, 5, -8); put(furn.chair("oak"), (1.75, .55), -60); put(furn.floor_lamp((0, 0), power=0), (-1.05, 1.62)); t = empty("trunk", None, (0, .35, 0)); m = Mesh(); lt = den.leather("trunk", (.13, .055, .028)); br = den.gold("trunkbrass", (.8, .5, .18), .35); m.box((0, 0, .21), (.86, .50, .42), lt); [m.box((x, 0, .21), (.05, .515, .43), furn.wood("oak")) for x in (-.30, .30)]; m.box((0, -.255, .36), (.10, .02, .09), br); m.obj("trunkbody", t, .018, 3); l = empty("trunklid", t, (0, .25, .42)); m = Mesh(); m.loft([[(x, -.25 + .25 * math.cos(a), .12 * math.sin(a)) for a in [math.pi * i / 12 for i in range(13)]] for x in (-.43, .43)], lt, True, True); m.obj("lidbody", l, .008, 2)
    rig = indoor(ido, [(Vector((0, Y1, CZ)), Vector((0, -1, 0)), .9, .9)], 5.0, 2.0, -4.2, 3.0, (0, -.6, .1), .85, 2.4, spot=20, n=n); dust(n, ((-1.2, -1.2, .3), (1.2, 1.8, 2.2)), 70, .0013); p = Place("padlas", (0, 0, 0), (-1.6, 1.6, -4.0, -1.3, .40, 2.0), None, rig, 32); p.live["lid"] = l; return p


def garazs(n, ido="night"):
    wins = furn.shell(5.2, 2.0, -4.4, 2.8, (.30, .29, .27), "concrete", "grey", "grey", (), ((-.2, 1.65, .80, .80),), beams=3, ceiling=(.16, .13, .10)); put(furn.workbench(2.0), (-.70, 1.42)); put(furn.stool(.62, "red"), (.85, .15)); put(furn.shelf(1.0, 1.95, .36, "pine", "tins", 6.0, 5), (.98, 1.78)); [put(o, a) for o, a in ((furn.barrel(), (2.10, 1.45)),)]; furn.crates((-2.12, 1.55), 6, 1); furn.pendant((-.25, .30, 2.05), 2.8, "green", 80); q = Mesh(); rb = flat("rubber", (.018, .018, .020), .85)
    [q.lathe([(.20, z), (.31, z + .01), (.33, z + .07), (.31, z + .13), (.20, z + .14), (.20, z)], rb, 30, Matrix.Translation((2.05, .55, 0))) for z in (0, .15, .30)]; q.obj("tyres"); return Place("garazs", (0, 0, 0), (-2.2, 2.2, -4.3, -1.3, .40, 2.4), None, indoor(ido, wins, 5.2, 2.0, -4.4, 2.8, n=n), 32)


# ------------------------------------------------------------------ public rooms
def etterem(n, szin="red", ido="night"):
    """the booth of film three: the glass front is behind the table, the other diner shines on the far side of the road"""
    import chairs
    P = F(); snow = ido == "snow"; a, b = diner.RED, diner.TEAL
    if szin == "teal":
        a, b = b, a
    town.sky_winter(.5); r = diner.ext(a, (0, 0, 0), 0, 1.0, "OPEN"); r2 = diner.ext(b, (0, diner.GAP, 0), math.pi, 1.0, "OPEN", 0, ((0, 2),)); diner.road(); diner.neighbours(); M = city.mats(); [town.globe_lamp(M, x, y, .8, True, .55) for x, y in ((-4.6, 1.9), (4.9, diner.GAP - 1.9))]; town.snow_all(1.0) if snow else None; diner.inside(a, r, 1.0, True); diner.inside(b, r2, 1.0, False)
    props.snow(n, ((-6, .6, 0), (6, 11, 6)), 420, .013, .25, .8, 3.0, 2) if snow and not P.PLAIN else None; P.air(.012, (1, .86, .70), ((-3.1, -4.2, 0), (3.1, -.12, 3.0)))

    def rig(p):
        t = small(); p = Vector(p); light("AREA", (p.x - 1.7, p.y - 2.3, 2.05), 26, (1.0, .72, .44), .9 * t, look=p, name="key"); light("AREA", (p.x + 1.9, p.y - 1.6, 2.2), 16, (1.0, .66, .40), .8 * t, look=p, name="rim2")
    return Place("etterem", (0, -.92, 0), (-2.2, 2.2, -2.18, -1.1, .80, 2.3), None, rig, 32)


def mozi(n, szamok=(12, 13, 14, 15, 16), sotet=False):
    """the camera stands where the screen is and looks at the rows; the projector shines over their heads"""
    P = F(); city.sky((.004, .004, .006), (.006, .005, .007), (.008, .006, .006), 1.0, .2); W = 6.4; wall = city.stone("cinemawall", (.13, .020, .022), 3.0, .1); q = Mesh(); q.box((0, 7.0, 1.9), (W + 1, .12, 5.2), wall); [q.box((s * (W / 2 + .4), 1.6, 1.9), (.12, 12, 5.2), wall) for s in (-1, 1)]; q.box((0, 1.6, 4.4), (W + 1, 12, .1), flat("cinemaceiling", (.030, .014, .016), .95)); q.obj("cinema")
    fl = Mesh(); cp = city.stone("cinemacarpet", (.16, .020, .024), 12.0, .5, rough=(.95, 1.0)); fl.box((0, -2.6, -.03), (W + 1, 5.4, .06), cp); [fl.box((0, .35 + j * 1.05, .13 * j - .28), (W + 1, 1.06, .56), cp) for j in range(7)]; fl.obj("floor"); base = None
    for j in range(5):
        for i in range(9):
            x = (i - 4) * .64; num = szamok[i - 2] if j == 0 and 2 <= i <= 6 else None; o = furn.cinema_seat(number=num) if num is not None or base is None else None
            if o is None:
                o = empty("seatcopy"); [setattr(link(bpy.data.objects.new("seatpart", c.data), o), "location", c.location) for c in base.children if c.type == "MESH"]; [[m2 for m2 in [c2.modifiers.new("b", "BEVEL")] if not (setattr(m2, "width", .02) or setattr(m2, "segments", 2))] for c2 in o.children]
            elif num is None:
                base = o
            put(o, (x, .05 + j * 1.05, .13 * j))
    g = Mesh(); [g.lathe([(.05, 0), (.10, .10), (.05, .26)], glow("sconce", (1.0, .52, .22), 3.0), 18, Matrix.Translation((s * (W / 2 + .30), y, 2.05))) for s in (-1, 1) for y in (.4, 3.0, 5.6)]; o = g.obj("sconces"); o.visible_shadow = False; [light("POINT", (s * (W / 2 + .15), y, 2.25), 14, (1, .50, .22), .10, name="lantern") for s in (-1, 1) for y in (.4, 3.0)]
    p = Mesh(); p.box((0, 6.9, 2.85), (.42, .10, .30), glow("booth", (.92, .95, 1.0), 24)); o = p.obj("projector"); o.visible_shadow = False; b = light("SPOT", (0, 6.75, 2.85), 5200, (.84, .90, 1.0), .02, look=(0, -6, 2.2), spot=20, blend=.35, name="beam"); b.data.volume_factor = 2.2; fl_ = [1 + .16 * math.sin(i / 60 * 21) * math.sin(i / 60 * 7.3) + .12 * math.sin(i / 60 * 13 + 1) for i in range(n)]; curve(b.data, "energy", 0, [5200 * v for v in fl_])
    P.air(.012, (1.0, .90, .84), ((-3.5, -4.5, 0), (3.5, 6.8, 4.2))); dust(n, ((-1.5, -1.5, .8), (1.5, 4, 2.6)), 70, .0014, (.80, .88, 1.0))

    def rig(p):                                                                 # what falls back from the screen
        t = small(); p = Vector(p); s = light("AREA", (p.x * .5, p.y - 3.6, 2.0), 46 if not sotet else 26, (.94, .92, 1.0), 1.8 * t, look=p, name="key"); curve(s.data, "energy", 0, [(46 if not sotet else 26) * (1 + (v - 1) * .8) for v in fl_]); light("AREA", (p.x + 1.8, p.y + 1.5, 2.6), 60, (1.0, .50, .26), .8 * t, look=p, name="rim"); light("AREA", (p.x - 1.8, p.y + 1.5, 2.6), 40, (1.0, .50, .26), .8 * t, look=p, name="rim2"); light("AREA", (p.x - 1.7, p.y - 2.0, 1.9), 24, (1.0, .66, .38), .9 * t, look=p, name="fill"); light("AREA", (0, -1.2, 3.4), 60 if not sotet else 44, (1.0, .58, .30), 2.4 * t, look=(0, .3, .6), name="skyfill")
    return Place("mozi", (0, 0, 0), (-2.4, 2.4, -4.4, -1.4, .55, 2.4), None, rig, 34)


def szinpad(n, felirat="SCHOOL PLAY", kozonseg=True):
    P = F(); city.sky((.004, .004, .006), (.006, .005, .008), (.010, .007, .007), 1.0, .2); q = Mesh(); wd = furn.wood("oak", 1.0, .24, 1); [q.box((-3.6 + (i + .5) * .20, .6, -.03), (.195, 4.8, .06), wd) for i in range(36)]; q.box((0, -1.82, -.42), (7.4, .08, .78), furn.wood("walnut", 1.0, .3, 0)); q.box((0, -5, -.85), (12, 6.4, .06), furn.wood("walnut", 1, .5, 1)); q.obj("stage", None, .002)
    furn.curtain_wall(-3.7, 3.7, 2.6, 4.2, .0, (.030, .055, .120), .30); furn.curtain_wall(-3.6, -1.95, -.95, 4.2, 0, (.34, .016, .020), .17); furn.curtain_wall(1.95, 3.6, -.95, 4.2, 0, (.34, .016, .020), .17); furn.curtain_wall(-3.6, 3.6, -1.05, 4.2, 3.02, (.34, .016, .020), .20); g = Mesh(); gd = den.gold("fringe", (.95, .60, .20), .35); g.box((0, -1.12, 3.02), (7.2, .035, .07), gd); g.obj("fringe")
    s = empty("banner", None, (0, 2.42, 2.55)); b = Mesh(); b.box((0, 0, 0), (2.9, .02, .56), props.paper_mat("bannerpaper", (.80, .72, .54))); b.obj("bannerbody", s, .004); text(felirat, min(.34, 2.6 / max(4, len(felirat)) * 1.35), flat("bannerink", (.46, .03, .03), .8), .004, s, (0, -.018, -.11), font=town.F("AlfaSlabOne-Regular.ttf"), bevel=0); st = Mesh(); gm = glow("stagestar", (1.0, .78, .34), 2.4)
    for j in range(12):
        x, z = -2.5 + 5 * rnd(j, 1), 1.75 + 1.7 * rnd(j, 2); p = [((.10 if i % 2 == 0 else .042) * math.sin(math.pi * i / 5), (.10 if i % 2 == 0 else .042) * math.cos(math.pi * i / 5)) for i in range(10)]; st.loft([[(x + a, 2.36 + d, z + c) for a, c in p] for d in (-.01, .01)], gm, True, True, False) if not (abs(x) < 1.6 and 2.2 < z < 2.9) else None
    st.obj("stagestars"); foot = Mesh(); [foot.ball((-2.7 + i * .6, -1.72, .035), (.055, .04, .05), glow("footlight", (1.0, .70, .36), 7), 12, 8) for i in range(10)]; o = foot.obj("footlights"); o.visible_shadow = False
    if kozonseg:                                                                # heads of the first row, dark against the stage
        a = Mesh(); dk = flat("audience", (.030, .020, .026), .9)
        for i in range(7):
            x = -2.1 + i * .70 + .08 * rnd(i, 3); z = -.32 + .10 * rnd(i, 4); a.ball((x, -3.05, z), (.17, .17, .19), dk, 20, 14); a.ball((x, -3.05, z - .42), (.27, .18, .28), dk, 20, 12); a.ball((x + .10, -3.02, z + .12), (.07, .07, .07), dk, 10, 8) if rnd(i, 6) > .6 else None
        a.obj("audience")
    P.air(.022, (1.0, .90, .76), ((-3.6, -3.6, -.8), (3.6, 2.5, 4.2))); dust(n, ((-1.4, -1.0, .3), (1.4, 1.4, 2.8)), 60, .0013)

    def rig(p):
        t = small(); p = Vector(p); l = light("SPOT", (p.x - 1.7, p.y - 3.4, 4.1), 1250, (1.0, .84, .60), .05 * t, look=p + Vector((0, 0, -.4)), spot=26, blend=.25, name="beam"); l.data.volume_factor = 1.6; l = light("SPOT", (p.x + 1.7, p.y + 1.8, 4.1), 700, (1.0, .56, .28), .05 * t, look=p + Vector((0, 0, -.3)), spot=30, blend=.4, name="beam2"); l.data.volume_factor = 1.0; light("AREA", (p.x - 1.6, p.y - 2.4, 1.5), 20, (1.0, .74, .46), .9 * t, look=p, name="key"); light("AREA", (p.x + 1.9, p.y + 1.4, 2.4), 40, (.62, .56, 1.0), .8 * t, look=p, name="rim")
    return Place("szinpad", (0, 0, 0), (-2.4, 2.4, -5.2, -1.4, .30, 2.5), None, rig, 32)


def osztaly(n, ido="morning", tabla=("MY HERO",), szek=False):
    [put(furn.chair("oak", .30, None, .72), (x, -.52), 0) for x in (-.36, .36)] if szek else None
    wins = furn.shell(5.4, 2.2, -4.6, 3.0, (.46, .44, .32), "wood", "oak", "oak", (), ((.55, 1.75, 1.0, 1.35), (-1.0, 1.75, 1.0, 1.35)), wains="green", bars=(1, 2)); tabla = (tabla,) if isinstance(tabla, str) else tabla; furn.blackboard((0, 2.17, 1.58), 2.3, 1.12, tabla, .24 if max(map(len, tabla)) < 12 else 2.5 / max(map(len, tabla)) * 1.1); put(furn.desk(1.25, .60, .76, "walnut"), (-1.55, 1.10), 14); furn.wall_clock((1.62, 2.17, 2.35), .95, (8, 5)); furn.picture_frame((1.72, 2.18, 1.55), .46, .34, "son0.jpg", "back", "oak")
    [put(furn.school_desk(), (x, y), 180) for x in (-.62, .62) for y in (-1.45,)]; [put(furn.school_desk(), (x, y), 180) for x in (-1.9, 1.9) for y in (-1.45, -.35)]; b = Mesh(); [b.box((-1.70 + .02 * i, 1.12, .785 + .045 * i), (.26 - .02 * i, .20, .042), flat("goods%d" % i, c, .55, 0, Coat_Weight=.2)) for i, c in enumerate(((.24, .035, .030), (.050, .11, .075), (.055, .080, .17)))]; b.ball((-1.70, 1.10, .965), (.042, .042, .040), flat("apple", (.50, .020, .018), .2, 0, Coat_Weight=.8), 18, 12); b.obj("books", None, .003, 1)
    return Place("osztaly", (0, 0, 0), (-2.3, 2.3, -4.5, -1.3, .45, 2.5), None, indoor(ido, wins, 5.4, 2.2, -4.6, 3.0, n=n), 32)


def korhaz(n, ido="night", agyban=False):
    wins = furn.shell(4.8, 1.8, -4.3, 2.75, (.36, .44, .44), "tile", (.24, .30, .30), "white", ((-1.15, 1.55, 1.05, 1.15),), wains="teal", blinds=True, ceiling=(.40, .42, .42)); put(furn.bed(.98, 2.0, .56, kind="hospital", cover=(.30, .46, .50), person=agyban), (.45, .55)); put(furn.chair("oak", .46, (.10, .24, .26)), (-.72, .02), 55); put(furn.table(.42, .38, .64, "white"), (1.36, .95)); st = flat("steel", (.42, .43, .45), .3, .9); m = Mesh(); m.cyl((1.62, 1.45, 0), (1.62, 1.45, 1.35), .018, st, 10); m.box((1.62, 1.42, 1.50), (.46, .20, .34), flat("monitor", (.10, .11, .12), .4)); m.cyl((-.32, 1.45, 0), (-.32, 1.45, 1.95), .014, st, 10); m.cyl((-.42, 1.45, 1.95), (-.22, 1.45, 1.95), .010, st, 8); m.ball((-.40, 1.45, 1.75), (.060, .030, .10), flat("drip", (.60, .70, .74), .1, 0, Coat_Weight=1.0), 14, 10); m.obj("hospitalthings", None, .006, 2)
    s = Mesh(); s.box((1.62, 1.315, 1.50), (.38, .004, .26), glow("monitorglow", (.015, .070, .060), 1.0)); s.obj("monitorface"); pt = lambda u: (0.0 if not .42 < u < .60 else (.018 if u < .45 else -.03 if u < .475 else .085 if u < .51 else -.045 if u < .545 else .012)); w = Mesh(); w.pipe([Vector((1.62 - .17 + .34 * i / 90, 1.308, 1.52 + pt((i / 90 * 2) % 1))) for i in range(91)], .0032, glow("pulse", (.20, 1.0, .55), 8), 5); o = w.obj("pulse"); o.visible_shadow = False; animate(o, None, None, [(1, 1, 1 + .5 * max(0, math.sin(i / 60 * 6.6)) ** 8) for i in range(n)]) if False else None; light("POINT", (1.55, 1.15, 1.50), 3, (.25, 1.0, .62), .1, name="lamp"); furn.table_lamp((1.36, .98, .64), 11 if ido == "night" else 3, (.60, .52, .36), .8)
    return Place("korhaz", (0, 0, 0), (-2.0, 2.0, -4.2, -1.3, .55, 2.35), None, indoor(ido, wins, 4.8, 1.8, -4.3, 2.75, n=n), 32)


def iroda(n, ido="night"):
    wins = furn.shell(5.0, 1.9, -4.4, 2.9, (.16, .19, .22), "wood", "walnut", "walnut", ((-.95, 1.60, 1.15, 1.45), (.95, 1.60, 1.15, 1.45)), wains="walnut", bars=(1, 2), blinds=False); put(furn.desk(1.75, .78, .76, "walnut"), (0, -.35), 180); c = put(furn.chair("dark", .46, (.10, .03, .025)), (0, .30)); furn.table_lamp((-.66, -.28, .765), 14, (.05, .26, .16)); put(furn.shelf(.92, 2.1, .32, "walnut", "boxes", 4.0, 6), (-2.0, 1.70)); put(furn.shelf(.92, 2.1, .32, "walnut", "books", 9.0, 6), (2.0, 1.70)); furn.wall_clock((0, 1.88, 2.30), 1.0, (11, 25) if ido == "night" else (5, 0)); q = Mesh(); pw = props.paper_mat("officepaper", (.80, .77, .68)); [q.box((.52 + .012 * rnd(i, 2), -.32 + .012 * rnd(i, 3), .768 + i * .0062), (.21, .29, .005), pw, Matrix.Translation((.52, -.32, 0)) @ Matrix.Rotation(.09 * (rnd(i, 5) - .5), 4, "Z") @ Matrix.Translation((-.52, .32, 0))) for i in range(32)]; q.obj("papers"); city.far_city(1.0 if ido == "night" else .2, 12)
    return Place("iroda", (0, 0, 0), (-2.0, 2.0, -4.3, -1.4, .60, 2.4), None, indoor(ido, wins, 5.0, 1.9, -4.4, 2.9, n=n, at=(0, -.4, .8)), 32)


def templom(n, ido="morning"):
    P = F(); wins = furn.shell(5.6, 3.6, -4.4, 3.9, (.56, .52, .44), "wood", "oak", "walnut", (), ((.9, 1.95, .62, 1.7), (-1.1, 1.95, .62, 1.7)), ((.9, 1.95, .62, 1.7), (-1.1, 1.95, .62, 1.7)), wains="walnut", beams=4, ceiling=(.20, .12, .07), bars=(1, 3)); R = .66; CZ = 2.60; gl = [glow("stained%d" % i, c, 2.6) for i, c in enumerate(((1.0, .20, .10), (1.0, .66, .16), (.12, .36, 1.0), (.14, .72, .34), (.70, .22, .85)))]; g = Mesh(); y = 3.56
    for ring, (r0, r1, k) in enumerate(((.0, .18, 6), (.19, .42, 12), (.43, .66, 12))):
        for i in range(k):
            a0, a1 = 2 * math.pi * i / k + .02, 2 * math.pi * (i + 1) / k - .02; g.add([(r * math.cos(a), y, CZ + r * math.sin(a)) for r, a in ((r0 + .01, a0), (r1 - .01, a0), (r1 - .01, a1), (r0 + .01, a1))], [(0, 1, 2, 3)], gl[(i * (ring + 1) + ring) % 5])
    o = g.obj("rosewindow"); f = Mesh(); ld = flat("lead", (.02, .02, .022), .5, .5); f.lathe([(R + .02, -.02), (R + .08, .0), (R + .08, .04), (R + .02, .05)], furn.wood("walnut"), 44, Matrix.Translation((0, 3.58, CZ)) @ Matrix.Rotation(math.pi / 2, 4, "X")); f.cyl((0, 3.59, CZ), (0, 3.58, CZ), R, ld, 44); f.obj("roseframe")
    for y in (.10, 1.05, -.85):
        for x in (-1.25, 1.25):
            put(furn.pew(1.65, "walnut"), (x, y)) if y > -.5 else None
    furn.rug((0, .6), .85, 6.0, ((.10, .012, .014), (.30, .025, .028), (.36, .035, .035))); a = Mesh(); wd = furn.wood("walnut", 1, .3, 0); a.box((0, 2.75, .48), (1.6, .62, .96), wd); a.box((0, 2.75, .98), (1.8, .76, .05), wd); [a.cyl((x, 2.72, 1.0), (x, 2.72, 1.30), .018, flat("wax", (.80, .72, .58), .5), 12) for x in (-.62, .62)]; a.obj("altar", None, .01, 2); c = Mesh(); [c.lathe([(.001, 0), (.010, .012), (.006, .036), (.0005, .050)], glow("candleflame", (1, .56, .16), 18), 12, Matrix.Translation((x, 2.72, 1.305))) for x in (-.62, .62)]; o = c.obj("cflames"); o.visible_shadow = False; [light("POINT", (x, 2.60, 1.42), 6, (1, .56, .22), .04, name="candle") for x in (-.62, .62)]; b = light("SPOT", (0, 5.2, 5.2), 2600, (1.0, .72, .44), .05, look=(0, -.6, .3), spot=17, blend=.4, name="sunbeam", shadow=False)
    put(furn.plant(.9), (-1.35, 2.9)); put(furn.plant(.9), (1.35, 2.9)); return Place("templom", (0, 0, 0), (-2.2, 2.2, -4.3, -1.3, .50, 2.8), None, indoor(ido, wins, 5.6, 3.6, -4.4, 3.9, n=n, beam=1.3), 32)


def borbely(n, ido="morning"):
    wins = furn.shell(4.8, 1.8, -4.3, 2.8, (.12, .25, .23), "tile", "dark", "white", (), ((-.4, 1.55, 1.3, 1.35),), wains="red"); c = furn.barber_chair("red"); put(c, (0, .12)); furn.mirror((0, 1.77, 1.62), 1.25, 1.0); q = Mesh(); q.box((0, 1.56, .90), (2.3, .42, .05), city.stone("marble", (.52, .50, .47), 1.2, .05, rough=(.1, .25))); q.box((0, 1.60, .45), (2.2, .34, .86), furn.paint("white")); q.obj("barbershelf", None, .01, 2); b = Mesh(); [b.lathe([(.001, 0), (.034, 0), (.036, .10), (.014, .13), (.012, .19), (.018, .20), (.001, .205)], flat("bottle%d" % (i % 4), ((.36, .06, .03), (.05, .20, .24), (.48, .30, .06), (.10, .24, .10))[i % 4], .08, 0, Coat_Weight=1.0), 16, Matrix.Translation((-.98 + i * .15 + (.75 if i > 4 else 0), 1.55, .925))) for i in range(11)]; b.obj("bottles")
    p = empty("barberpole", None, (-1.72, 1.62, 1.30)); s = Mesh(); L = .62
    for k in range(3):
        m = flat("polestripe%d" % k, ((.52, .02, .02), (.80, .78, .72), (.03, .07, .30))[k], .25, 0, Coat_Weight=.8); [s.loft([[(.070 * math.cos(a), .070 * math.sin(a), z) for a in (2 * math.pi * (k + j2) / 3 + z * 9 + d for d in (0, .35, .70, 1.05))] for z in [L * v / 20 for v in range(21)]], m, False, False) for j2 in range(1)]
    o = s.obj("polebody", p); animate(o, None, [Quaternion((0, 0, 1), i / 60 * 1.6) for i in range(n)]); h = Mesh(); [h.ball((0, 0, z), (.085, .085, .06), diner.CH(), 20, 12) for z in (-.02, L + .02)]; h.obj("polecaps", p); furn.wall_clock((1.45, 1.78, 2.05), 1.0, (4, 20)); furn.picture_frame((-1.72, 1.79, 2.30), .34, .26); put(furn.chair("walnut", .46, (.24, .03, .03)), (1.75, .85), -55); return Place("borbely", (0, 0, 0), (-2.0, 2.0, -4.2, -1.3, .55, 2.4), None, indoor(ido, wins, 4.8, 1.8, -4.3, 2.8, n=n), 32)


def bolt(n, ido="gold", felirat="PAWN SHOP", aru="jars"):
    wins = furn.shell(5.0, 2.0, -4.4, 2.9, (.34, .26, .16), "wood", "oak", "walnut", (), ((-.5, 1.55, 1.1, 1.4),), beams=3); [put(furn.shelf(1.18, 2.05, .32, "walnut", f, s, 6), (x, 1.82)) for x, f, s in ((-1.85, aru, 2.0), (-.62, aru, 5.0), (.62, "books" if aru != "books" else "boxes", 7.0), (1.85, aru, 9.0))]; q = Mesh(); m = furn.wood("walnut", 1.0, .3, 0); q.box((0, .0, .46), (2.7, .52, .92), m); q.box((0, -.02, .94), (2.85, .66, .05), m); [q.box((-1.35 + .54 * (i + .5), -.268, .46), (.44, .02, .66), m) for i in range(5)]; q.obj("shopcounter", None, .010, 3)
    t = empty("till", None, (1.02, .02, .965)); br = den.gold("tillbrass", (.80, .50, .18), .3); q = Mesh(); q.box((0, 0, .06), (.40, .34, .12), m); q.box((0, .05, .22), (.38, .24, .24), br); q.box((0, .02, .40), (.30, .12, .14), br); q.box((0, -.045, .40), (.24, .006, .09), flat("tillface", (.80, .75, .60), .5)); [q.cyl((-.13 + .065 * i, -.10 - .03 * j, .13 + .07 * (2 - j)), (-.13 + .065 * i, -.13 - .03 * j, .14 + .07 * (2 - j)), .016, flat("tillkey", (.78, .74, .64), .3), 12) for i in range(5) for j in range(2)]; q.obj("tillbody", t, .012, 3)
    s = empty("shopsign", None, (0, 1.62, 2.52)); b = Mesh(); b.box((0, 0, 0), (2.5, .05, .40), furn.paint("green", .5, .3)); b.obj("signboard", s, .01, 2); felirat = felirat if isinstance(felirat, str) else " ".join(felirat); text(felirat, min(.27, 2.2 / max(4, len(felirat)) * 1.3), den.gold("signgold", (1.0, .64, .22), .3), .012, s, (0, -.035, -.09), font=town.F("AlfaSlabOne-Regular.ttf")); furn.pendant((-.75, -.05, 2.10), 2.9, "green", 46); furn.pendant((.75, -.05, 2.10), 2.9, "green", 46)
    return Place("bolt", (0, 0, 0), (-2.1, 2.1, -4.3, -1.3, .60, 2.4), None, indoor(ido, wins, 5.0, 2.0, -4.4, 2.9, n=n), 32)


def auto(n, ido="night", megy=True):
    """the front seats seen through the windscreen; the world runs away behind the rear window"""
    P = F(); {"night": lambda: city.sky((.005, .010, .032), (.016, .030, .078), (.05, .07, .14), 1.2, .5), "dusk": lambda: P.dusk(1.0), "snow": lambda: city.sky((.05, .08, .16), (.16, .21, .32), (.34, .40, .52), .9, .6), "rain": lambda: city.sky((.010, .016, .036), (.030, .045, .085), (.08, .10, .15), 1.1, .8)}[ido]()
    lt = den.leather("carseat", (.20, .065, .030)); dk = flat("carbody", (.030, .045, .060), .25, .4, Coat_Weight=1.0); inn = furn.paint((.17, .135, .10), .7, 0); q = Mesh()
    q.box((0, .16, .26), (1.55, .62, .28), lt); q.box((0, .46, .68), (1.55, .18, .66), lt); [q.box((0, -.10 + .13 * i, .405), (1.50, .115, .035), lt) for i in range(5)]; q.obj("seat", None, .035, 4); b = Mesh(); [b.box((s * .90, .15, .42), (.10, 1.9, .84), dk) for s in (-1, 1)]; [b.box((s * .845, .15, .46), (.02, 1.8, .66), inn) for s in (-1, 1)]; [b.box((s * .88, -.62, 1.22), (.055, .06, .92), dk, Matrix.Translation((s * .88, -.62, 1.22)) @ Matrix.Rotation(-.30, 4, "X") @ Matrix.Translation((-s * .88, .62, -1.22))) for s in (-1, 1)]; [b.box((s * .88, .62, 1.25), (.09, .16, .95), dk) for s in (-1, 1)]; b.box((0, .12, 1.72), (1.86, 1.45, .06), dk); b.box((0, .12, 1.685), (1.75, 1.40, .02), inn); b.box((0, 1.02, .52), (1.86, .10, .80), dk); b.box((0, -.70, .58), (1.80, .34, .46), dk); b.box((0, -.62, .83), (1.72, .26, .05), furn.wood("walnut", 1, .15, 0)); b.obj("carbody", None, .025, 4)
    w = empty("wheel", None, (.38, -.46, .82), (math.radians(62), 0, 0)); r = Mesh(); bk = flat("bakelite", (.55, .50, .40), .2, 0, Coat_Weight=1.0); r.pipe([Vector((.185 * math.cos(a), .185 * math.sin(a), 0)) for a in [2 * math.pi * i / 40 for i in range(41)]], .013, bk, 10); [r.cyl((0, 0, -.02), (.18 * math.cos(a), .18 * math.sin(a), 0), .009, diner.CH(), 8) for a in (math.radians(d) for d in (90, 210, 330))]; r.ball((0, 0, -.01), (.045, .045, .02), diner.CH(), 16, 8); r.obj("rim", w); animate(w, None, [Quaternion((1, 0, 0), math.radians(62)) @ Quaternion((0, 0, 1), .06 * math.sin(i / 60 * 1.7) * megy) for i in range(n)]); m = Mesh(); m.box((0, -.42, 1.52), (.26, .02, .075), flat("mirrorglass", (.55, .58, .58), .03, 1.0)); m.obj("carmirror", None, .012, 3)
    body = __import__("cars").paint("carfront", (.035, .095, .090) if ido != "dusk" else (.20, .030, .028)); ch = diner.CH(); h = Mesh(); arc = lambda y, z, w, up: [(w * (-1 + 2 * i / 24), y, z + up * (1 - (-1 + 2 * i / 24) ** 2) - (.05 if i in (0, 24) else 0)) for i in range(25)]
    h.loft([arc(-.86, .76, .93, .05), arc(-1.25, .75, .92, .06), arc(-1.62, .70, .90, .07), arc(-1.80, .62, .87, .06), arc(-1.86, .50, .85, .02), arc(-1.87, .10, .85, .0)], body, False, False); h.obj("hood", None, 0, 0)
    f = Mesh(); f.box((0, -1.885, .43), (.98, .05, .26), flat("grilledark", (.012, .012, .014), .5)); [f.box((0, -1.915, .33 + .05 * i), (.94, .03, .016), ch) for i in range(5)]; [f.box((s * .49, -1.91, .43), (.03, .05, .28), ch) for s in (-1, 1)]; [f.box((0, -1.91, z), (1.0, .05, .025), ch) for z in (.295, .565)]; f.box((0, -1.95, .14), (1.80, .10, .13), ch); [f.box((s * .42, -2.0, .15), (.09, .08, .22), ch) for s in (-1, 1)]; f.box((0, -1.98, .02), (.34, .012, .16), flat("plate", (.62, .56, .36), .4)); [f.lathe([(.135, 0), (.165, .02), (.165, .07), (.135, .09)], ch, 32, Matrix.Translation((s * .68, -1.86, .46)) @ Matrix.Rotation(math.radians(90), 4, "X")) for s in (-1, 1)]; f.obj("carfront", None, .006, 2)
    hl = Mesh(); [hl.ball((s * .68, -1.90, .46), (.135, .05, .135), glow("headlamp", (1.0, .86, .58), 7 if ido in ("night", "rain") else 3.5), 24, 14) for s in (-1, 1)]; hl.obj("headlamps").visible_shadow = False; [light("SPOT", (s * .68, -2.05, .46), 90, (1.0, .84, .56), .1, look=(s * .9, -6, .10), spot=52, name="lamp") for s in (-1, 1)]
    g = Mesh(); g.box((0, 6, -.45), (30, 14, .02), flat("carroad", (.05, .05, .055), .5)); g.obj("ground")
    for j in range(8):                                                          # lamps and trees that stay behind
        p = empty("passing"); z = Mesh(); s = 1 if j % 2 else -1; z.cyl((s * 3.0, 0, -.4), (s * 3.0, 0, 3.0), .05, flat("mast", (.05, .05, .06), .6), 8); z.ball((s * 2.75, 0, 3.0), (.15, .15, .12), glow("roadlamp", (1.0, .66, .32), 20 if ido != "snow" else 6), 12, 8); [z.ball((s * (4.3 + .3 * k), .9 * k, .7 + .5 * k), (.8, .7, .9), flat("roadtree", (.012, .020, .016), .9), 12, 8) for k in range(3)]; zo = z.obj("passingbody", p); tav = [(j * 2.6 + i / 60 * 9.5) % 20.8 for i in range(n)] if megy else []; ug = [i for i in range(1, len(tav)) if tav[i] < tav[i - 1]]; [(setattr(zo, "hide_render", i in ug), zo.keyframe_insert("hide_render", frame=i)) for q in ug for i in (q - 1, q, q + 1)]; animate(p, [(0, 2.5 + ((j * 2.6 + (i / 60 * 9.5 if megy else 0)) % 20.8), 0) for i in range(n)])
    P.air(.010, (.92, .92, 1.0), ((-3, -4.0, 0), (3, 3, 3)))

    def rig(p):
        t = small(); p = Vector(p); light("AREA", (p.x * .3 - .9, -2.2, 1.5), 25, (1.0, .72, .46) if ido != "snow" else (.86, .92, 1.0), .7 * t, look=(p.x, .05, 1.15), name="key"); light("AREA", (0, -.50, .95), 3.0, (.52, .72, 1.0), .4 * t, look=(p.x, .1, 1.1), name="fill"); light("AREA", (.9, 1.6, 1.6), 26, (.50, .64, 1.0), .6 * t, look=(p.x, .1, 1.15), name="rim"); s = light("AREA", (0, -1.6, 2.6), 1, (1.0, .70, .38), .5 * t, look=(p.x, .1, 1.0), name="key"); curve(s.data, "energy", 0, [22 * (max(0, math.sin(i / 60 * 9.5 / 2.6 * math.pi)) ** 6 if megy else 0) + .1 for i in range(n)])
    return Place("auto", (0, 0, 0), (-1.3, 1.3, -4.4, -2.45, .85, 1.75), lambda x, y: -.02, rig, 34)


def asztal(n, ido="lamp"):
    """only a table top, for things that are read from above; z = 0 is the wood"""
    P = F(); q = Mesh(); q.box((0, .1, -.03), (3.2, 2.2, .06), furn.wood("walnut", 1.0, .22, 0)); q.obj("tabletop", None, .01); c = Mesh(); c.lathe([(.001, .001), (.36, .001), (.37, .003), (.36, .005), (.001, .005)], city.stone("doily", (.60, .52, .38), 22, .5, rough=(.9, 1.0)), 60, Matrix.Translation((.72, .62, 0))); c.obj("doily"); city.sky((.010, .008, .010), (.030, .018, .014), (.06, .03, .02), 1.0, .2); K = dict(lamp=((1, .72, .42), (1, .84, .64), 15), cold=((.55, .70, 1.0), (.70, .80, 1.0), 17), morning=((1.0, .82, .58), (.84, .90, 1.0), 20))[ido]; t = small()
    light("AREA", (-.85, .80, 1.05), K[2], K[0], .40 * t, look=(0, 0, .05), name="key"); light("AREA", (.15, -.85, 1.20), K[2] * .62, K[1], .60 * t, look=(0, 0, .05), name="fill"); light("SPOT", (-1.3, 1.5, 1.6), K[2] * 5, K[0], .04 * t, look=(.05, .05, 0), spot=34, blend=.5, name="lampcone"); dust(n, ((-.5, -.3, .05), (.5, .6, .6)), 40, .0006); return Place("asztal", (0, 0, 0), (-.5, .5, -1.0, -.02, .30, 1.5), None, None, 40)


# ------------------------------------------------------------------ money and time, larger than life (built in penz.py)
def _large(name, d):
    p = Place(name, d["o"], d["cam"], d.get("ground"), d["rig"], d["lens"]); p.view, p.move = [Vector(v) for v in d["view"]], d.get("move", {}); return p


def homokora(n, tol=1.0, ig=0.0, anyag="homok"):
    return _large("homokora", penz.homokora(n, tol, ig, anyag))


def penzhegy(n, tol=0.0, ig=1.0, anyag="arany"):
    return _large("penzhegy", penz.penzhegy(n, tol, ig, anyag))


def telek(n, szintek=((0, 0), (.8, 1), (1.6, 2), (2.4, 3), (3.2, 4)), ido="morning"):
    return _large("telek", penz.telek(n, szintek, ido))


def ket_halom(n, bal=((0, 1000), (3, 4000)), jobb=((0, 1000), (3, 90000)), anyag="bankjegy", csucs=None):
    return _large("ket_halom", penz.ket_halom(n, bal, jobb, anyag, csucs))


def orlap(n, ora=12.0, korok=3.0):
    return _large("orlap", penz.orlap(n, ora, korok))


def make(name, n, **o):
    """build a place; wrong names and choices are told, not guessed"""
    if name not in PLACES:
        raise SystemExit("nincs ilyen helyszin: %r. Vannak: %s" % (name, ", ".join(PLACES)))
    f = globals()[name]; ok = [p for p in inspect.signature(f).parameters if p != "n"]; bad = [k for k in o if k not in ok]
    if "agyban" in bad:                                                       # the kit tells every place when somebody lies in bed
        bad.remove("agyban"); o.pop("agyban")
    if bad:
        raise SystemExit("%s: nincs ilyen valasztas: %s. Vannak: %s" % (name, ", ".join(bad), ", ".join("%s=%s" % (k, "/".join(map(str, v))) for k, v in PLACES[name]["mit"].items()) or "semmi"))
    if o.get("ido") and "ido" in PLACES[name]["mit"] and o["ido"] not in PLACES[name]["mit"]["ido"]:
        raise SystemExit("%s: nincs ilyen napszak: %r. Vannak: %s" % (name, o["ido"], ", ".join(PLACES[name]["mit"]["ido"])))
    return f(n, **{k: (tuple(v) if isinstance(v, list) else v) for k, v in o.items()})
