"""film3d.actor: our white figures in three dimensions. A figure is posed by channels (hands, feet, lean, head, face); springs give
the weight, inverse kinematics finds elbows and knees, feet stay where they were put down. Everything is baked for every frame.

Own space: x = to the figure's left, y = to its back, z = up; it looks towards -y (the camera) when yaw = 0."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from base import FPS, MATS, Mesh, Nodes, animate, clamp, curve, empty, flat, glow, ink_material, lerp, link, material, noise, rnd, track

INK = .0085
HR = Vector((.232, .220, .245))                       # the head
UA, FA, TH, SH = .255, .250, .345, .340               # upper arm, forearm, thigh, shin
ANK = .085
HIP = .80                                             # standing height of the pelvis
NECK = .475                                           # pelvis to the root of the neck
SHOULDER = Vector((.168, .012, .405))                 # from the pelvis


# ------------------------------------------------------------------ cloth and skin
def cloth(name, col, stripe=None, gap=.021, rough=.78, sheen=.35, tweed=0.0):
    def build(n, bs):
        P = n("ShaderNodeTexCoord").outputs["Generated"]
        w = n("ShaderNodeTexNoise", Vector=P, Scale=9, Detail=5, Roughness=.6)
        c = n.mix(n.ramp(w, [(.3, 0), (.7, 1)]), (*[v * .88 for v in col], 1), (*[min(1, v * 1.08) for v in col], 1))
        a = n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="s")
        if stripe:
            q = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("DIVIDE", a.outputs[2], gap)), .5))
            c = n.mix(n.math("MULTIPLY", n.ramp(q, [(.035, 1), (.075, 0)]), .75), c, (*stripe, 1))
        if tweed:
            f = n("ShaderNodeTexNoise", Vector=n("ShaderNodeTexCoord").outputs["Object"], Scale=150, Detail=2)
            c = n.mix(n.math("MULTIPLY", n.ramp(f, [(.42, 0), (.62, 1)]), tweed), c, (*[min(1, v * 3.2 + .02) for v in col], 1))
            n.put(bs, "Normal", n("ShaderNodeBump", Height=f, Strength=.35, Distance=.004).outputs[0])
        n.put(bs, "Base Color", c); n.put(bs, "Roughness", rough); n.put(bs, "Sheen Weight", sheen); n.put(bs, "Sheen Roughness", .45)
    return material(name, build)


def skin(name="skin", col=(.90, .85, .78)):
    return material(name, None, Base_Color=(*col, 1), Roughness=.48, Subsurface_Weight=.35, Subsurface_Radius=(.05, .022, .012), Subsurface_Scale=.6, Specular_IOR_Level=.35, Coat_Weight=.08)


def hair(name, col, k=1.0):
    def build(n, bs):
        P = n("ShaderNodeTexCoord").outputs["Object"]
        a = n("ShaderNodeTexNoise", Vector=n("ShaderNodeMapping", Vector=P, Scale=(34 * k, 34 * k, 7 * k)).outputs[0], Scale=1.6, Detail=4, Roughness=.6)
        n.put(bs, "Base Color", n.mix(n.ramp(a, [(.34, 0), (.66, 1)]), (*[v * .45 for v in col], 1), (*[min(1, v * 1.35) for v in col], 1))); n.put(bs, "Roughness", .62); n.put(bs, "Sheen Weight", .2)
        n.put(bs, "Normal", n("ShaderNodeBump", Height=a, Strength=.75, Distance=.012).outputs[0])
    return material(name, build)


def strands(name, col):
    """combed-back hair: fine grooves from front to back, a soft shine"""
    def build(n, bs):
        P = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["Object"]); a = n("ShaderNodeTexNoise", Vector=n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", P.outputs[0], 60), Y=n.math("MULTIPLY", P.outputs[1], 4), Z=n.math("MULTIPLY", P.outputs[2], 7)).outputs[0], Scale=1.0, Detail=4, Roughness=.55)
        n.put(bs, "Base Color", n.mix(n.ramp(a, [(.34, 0), (.66, 1)]), (*[v * .5 for v in col], 1), (*[min(1, v * 2.0 + .012) for v in col], 1))); n.put(bs, "Roughness", .44); n.put(bs, "Coat Weight", .22); n.put(bs, "Coat Roughness", .38)
        n.put(bs, "Normal", n("ShaderNodeBump", Height=a, Strength=.65, Distance=.010).outputs[0])
    return material(name, build)


LOOKS = {
    "grandpa": dict(suit=(.034, .031, .040), stripe=(.36, .30, .24), shirt=(.78, .74, .66), tie=(.36, .018, .020), shoe=(.035, .016, .010), beard=(.030, .022, .020), short=True, cap=(.040, .034, .036), shades=True, watch=True, line=(.030, .021, .017)),
    "oldgrandpa": dict(suit=(.034, .031, .040), stripe=(.36, .30, .24), shirt=(.78, .74, .66), tie=(.36, .018, .020), shoe=(.035, .016, .010), beard=(.62, .59, .55), cap=(.040, .034, .036), shades=True, watch=True, line=(.030, .021, .017)),
    "flash": dict(suit=(.060, .230, .400), stripe=None, shirt=(.80, .76, .70), tie=(.85, .42, .03), shoe=(.55, .50, .44), hair=(.030, .018, .012), watch=True, line=(.012, .014, .022)),
    "oldflash": dict(suit=(.060, .165, .270), stripe=None, shirt=(.72, .68, .62), tie=(.55, .27, .03), shoe=(.36, .32, .28), hair=(.42, .40, .39), watch=False, line=(.012, .014, .022)),
    "lady": dict(suit=(.42, .10, .20), stripe=None, shirt=(.70, .64, .56), tie=None, shoe=(.06, .02, .02), bun=(.10, .045, .022), line=(.03, .010, .016), coat=1),
    "worker": dict(suit=(.36, .20, .055), stripe=None, shirt=(.55, .50, .42), tie=None, shoe=(.05, .035, .025), beanie=(.32, .03, .025), line=(.03, .018, .008)),
    "kid": dict(suit=(.10, .26, .12), stripe=None, shirt=(.75, .70, .60), tie=None, shoe=(.50, .05, .04), hair=(.17, .075, .025), line=(.010, .020, .012)),
    "girl": dict(suit=(.62, .34, .045), stripe=None, shirt=(.80, .75, .66), tie=None, shoe=(.36, .020, .018), bun=(.115, .050, .020), tails=(.50, .016, .018), legs=(.78, .74, .66), line=(.034, .016, .006), coat=.62),
    "wintergirl": dict(suit=(.62, .34, .045), stripe=None, shirt=(.46, .020, .020), tie=None, shoe=(.36, .020, .018), bun=(.115, .050, .020), tails=(.50, .016, .018), legs=(.12, .10, .12), line=(.034, .016, .006), coat=.62, hat=(.46, .020, .020)),
    "daughter": dict(suit=(.58, .32, .050), stripe=None, shirt=(.80, .75, .66), tie=None, shoe=(.16, .045, .020), bun=(.115, .050, .020), long=(.50, .016, .018), line=(.034, .016, .006), coat=1, legs=(.055, .045, .050)),
    "brother": dict(suit=(.115, .175, .085), stripe=None, shirt=(.72, .66, .54), tie=(.45, .22, .03), shoe=(.10, .045, .020), beard=(.060, .032, .018), short=True, hair=(.070, .036, .018), watch=False, line=(.020, .022, .012)),
    "boyone": dict(suit=(.36, .020, .020), stripe=None, shirt=(.80, .75, .66), tie=None, shoe=(.05, .03, .02), cap=(.040, .034, .036), line=(.030, .012, .010)),
    "boytwo": dict(suit=(.115, .200, .085), stripe=None, shirt=(.80, .75, .66), tie=None, shoe=(.10, .045, .020), hair=(.090, .042, .020), line=(.012, .020, .008)),
    "midgrandpa": dict(suit=(.034, .031, .040), stripe=(.36, .30, .24), shirt=(.78, .74, .66), tie=(.36, .018, .020), shoe=(.035, .016, .010), beard=(.22, .20, .185), cap=(.040, .034, .036), shades=True, watch=False, line=(.030, .021, .017)),
    "mover": dict(suit=(.105, .125, .150), stripe=None, shirt=(.42, .40, .36), tie=None, shoe=(.05, .035, .025), beanie=(.055, .070, .10), line=(.012, .014, .018)),
    "ladyteal": dict(suit=(.045, .24, .25), stripe=None, shirt=(.70, .64, .56), tie=None, shoe=(.06, .03, .02), bun=(.10, .045, .022), line=(.008, .020, .022), coat=1),
    "ladygold": dict(suit=(.50, .28, .050), stripe=None, shirt=(.72, .66, .56), tie=None, shoe=(.10, .04, .02), bun=(.20, .135, .095), line=(.030, .016, .006), coat=1),
    "ladyold": dict(suit=(.24, .030, .050), stripe=None, shirt=(.78, .72, .62), tie=None, shoe=(.05, .02, .02), bun=(.60, .57, .54), line=(.026, .008, .010), coat=1),
    "fisher": dict(suit=(.135,.110,.060), stripe=None, shirt=(.60,.46,.28), tie=None, shoe=(.055,.032,.018), beard=(.135,.080,.048), short=True, straw=True, line=(.024,.018,.010)),
    "driver": dict(suit=(.10, .10, .12), stripe=None, shirt=(.60, .30, .05), tie=None, shoe=(.03, .03, .03), cap=(.25, .12, .02), line=(.012, .012, .014)),
    # ---- more people for the kit (hats and glasses: _peak, _nurse, _glasses, _apron, _veil)
    "bride": dict(suit=(.78, .75, .70), stripe=None, shirt=(.84, .80, .74), tie=None, shoe=(.70, .66, .60), bun=(.10, .045, .022), veil=(.90, .88, .84), line=(.10, .08, .07), coat=1.18),
    "nurse": dict(suit=(.62, .68, .70), stripe=None, shirt=(.84, .84, .82), tie=None, shoe=(.74, .73, .70), bun=(.165, .075, .030), nurse=(.84, .85, .84), apron=(.82, .82, .80), line=(.05, .06, .07), coat=1),
    "waitress": dict(suit=(.10, .33, .34), stripe=None, shirt=(.84, .80, .72), tie=None, shoe=(.70, .66, .60), bun=(.30, .115, .030), nurse=(.84, .80, .72), apron=(.82, .77, .68), line=(.010, .024, .024), coat=.92),
    "teacher": dict(suit=(.18, .13, .30), stripe=None, shirt=(.78, .72, .62), tie=None, shoe=(.06, .03, .03), bun=(.24, .15, .09), glasses=(.05, .03, .02), line=(.016, .010, .026), coat=1),
    "schoolgirl": dict(suit=(.055, .095, .22), stripe=None, shirt=(.82, .78, .70), tie=(.46, .03, .03), shoe=(.05, .025, .02), bun=(.22, .095, .030), tails=(.50, .016, .018), legs=(.80, .77, .70), line=(.008, .010, .024), coat=.62),
    "smallboy": dict(suit=(.42, .26, .050), stripe=None, shirt=(.80, .75, .66), tie=None, shoe=(.10, .16, .30), hair=(.30, .14, .040), line=(.030, .018, .006)),
    "soldier": dict(suit=(.135, .125, .060), stripe=None, shirt=(.42, .36, .22), tie=(.16, .13, .06), shoe=(.06, .030, .014), hair=(.060, .032, .018), peak=((.135, .125, .060), (.07, .045, .020)), line=(.022, .020, .010)),
    "usher": dict(suit=(.36, .018, .026), stripe=None, shirt=(.82, .78, .70), tie=(.03, .03, .03), shoe=(.03, .02, .02), hair=(.050, .028, .018), peak=((.36, .018, .026), (.90, .56, .16)), line=(.030, .008, .008)),
    "conductor": dict(suit=(.030, .040, .080), stripe=None, shirt=(.80, .77, .70), tie=(.03, .03, .05), shoe=(.03, .02, .02), beard=(.30, .28, .26), short=True, peak=((.030, .040, .080), (.90, .56, .16)), watch=True, line=(.008, .010, .018)),
    "barber": dict(suit=(.64, .62, .57), stripe=None, shirt=(.60, .66, .70), tie=(.05, .10, .22), shoe=(.05, .03, .02), beard=(.080, .040, .018), short=True, hair=(.070, .036, .018), line=(.05, .05, .05)),
    "doctor": dict(suit=(.80, .80, .78), stripe=None, shirt=(.42, .56, .66), tie=(.06, .10, .20), shoe=(.05, .03, .02), hair=(.34, .32, .30), glasses=(.03, .03, .04), line=(.06, .06, .07), coat=.80),
    "boss": dict(suit=(.090, .080, .070), stripe=(.30, .26, .20), shirt=(.82, .80, .74), tie=(.05, .16, .10), shoe=(.03, .018, .012), hair=(.24, .22, .20), watch=True, line=(.016, .014, .012)),
    "farmer": dict(suit=(.075, .125, .24), stripe=None, shirt=(.52, .10, .06), tie=None, shoe=(.11, .055, .025), beard=(.44, .40, .34), short=True, straw=True, line=(.012, .016, .028)),
    "groom": dict(suit=(.022, .022, .028), stripe=None, shirt=(.86, .84, .80), tie=(.80, .76, .70), shoe=(.02, .015, .015), hair=(.045, .024, .014), watch=True, line=(.010, .010, .012)),
    "oldman": dict(suit=(.26, .17, .090), stripe=None, shirt=(.66, .62, .54), tie=(.12, .20, .14), shoe=(.09, .045, .022), hair=(.62, .60, .56), glasses=(.10, .06, .03), line=(.024, .018, .012)),
    "priest": dict(suit=(.018, .018, .022), stripe=None, shirt=(.86, .85, .82), tie=None, shoe=(.02, .015, .015), hair=(.40, .38, .36), glasses=(.05, .04, .03), line=(.008, .008, .010)),
    "cook": dict(suit=(.090, .125, .19), stripe=None, shirt=(.78, .77, .73), tie=(.46, .024, .022), shoe=(.05, .03, .02), beard=(.045, .025, .016), short=True, beanie=(.82, .81, .77), apron=(.80, .78, .72), line=(.012, .016, .026)),
    "coach": dict(suit=(.040, .070, .17), stripe=None, shirt=(.80, .77, .70), tie=None, shoe=(.55, .53, .50), beard=(.24, .22, .20), short=True, cap=(.36, .022, .026), line=(.010, .012, .022)),
    "player": dict(suit=(.72, .69, .62), stripe=(.10, .14, .34), shirt=(.050, .085, .22), tie=None, shoe=(.03, .03, .04), cap=(.050, .085, .22), line=(.05, .05, .06)),
}


# ------------------------------------------------------------------ building the body
def torso_r(z):
    """half width and half depth of the body at height z over the pelvis"""
    k = [(-.17, (.186, .150)), (-.05, (.176, .138)), (.08, (.166, .126)), (.22, (.182, .130)), (.34, (.196, .130)), (.42, (.178, .116)), (.465, (.120, .092)), (.50, (.066, .066))]
    return track([[a, b] for a, b in k], z)


def front(x, z, off=0.0):
    a, b = torso_r(z); u = clamp(abs(x) / a, 0, .98)
    return (x, -(b * (1 - u ** 2.6) ** (1 / 2.6)) - off, z)


def limb_rings(L, prof, n=16, m=30, cap=False):
    """straight tube down from 0 to -L; prof = radius keys over 0..1"""
    out = []
    for j in range(m + 1):
        u = j / m; r = track(prof, u)
        out.append([(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), -L * u) for i in range(n)])
    if cap:                                                                   # a round shoulder
        r = prof[0][1]; out = [[(r * math.cos(a) * math.cos(2 * math.pi * i / n), r * math.cos(a) * math.sin(2 * math.pi * i / n), r * math.sin(a)) for i in range(n)] for a in (1.56, 1.35, 1.1, .8, .5, .25)] + out
    return out


def ik(a, c, l1, l2, pole):
    """joint between a and c, bent towards pole; returns joint, stretch"""
    d = c - a; D = d.length
    if D < 1e-5:
        d, D = Vector((0, 0, -1e-4)), 1e-4
    k = max(1.0, D / ((l1 + l2) * .998)); l1, l2 = l1 * k, l2 * k
    D2 = max(D, abs(l1 - l2) + .02); u = d / D
    x = (l1 * l1 - l2 * l2 + D2 * D2) / (2 * D2); h = math.sqrt(max(0.0, l1 * l1 - x * x))
    p = pole - u * pole.dot(u); p = p.normalized() if p.length > 1e-5 else Vector((0, 0, 1))
    return a + u * x + p * h, k, p


def frame_z(d, side):
    """matrix whose -z runs along d and x along side"""
    z = -d.normalized(); x = (side - z * side.dot(z)).normalized(); y = z.cross(x)
    return Matrix((x, y, z)).transposed()


class Actor:
    def __init__(self, name, look, n, scale=1.0, t0=0.0, hands=("open", "open"), face=True, change=None):
        self.name, self.n, self.k, self.look, self.t0 = name, n, scale, {**LOOKS[look], **(change or {})}, t0
        self.T = np.arange(n) / FPS + t0
        self.ch, self.springs = {}, {}
        self.ground = lambda x, y: 0.0
        self.walks, self.raw = [], {}                                         # raw: a channel given as one value per frame
        self.arm = self._armature()
        self.head, self.hand, self.foot = empty(name + "_head"), {s: empty(name + "_hand" + s) for s in "LR"}, {s: empty(name + "_foot" + s) for s in "LR"}
        self.chest = empty(name + "_chest")
        L = self.look; self.line = ink_material("ink_" + look, L["line"]); self.skin = skin()
        self._dress(); self._head(face); [self._hand(s, h) for s, h in zip("LR", hands)]
        self.seed = sum(map(ord, name)) * .37

    def parts(self):
        """every mesh of this person, the face and the hands too"""
        return {o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(self.name + "_")} | {o for r in (self.head, self.chest, *self.hand.values(), *self.foot.values()) for o in r.children_recursive if o.type == "MESH"}

    def show(self, f):
        """f(i) -> is the person there in picture i"""
        v = [0.0 if f(i) else 1.0 for i in range(self.n)]; [curve(o, "hide_render", 0, v) for o in self.parts()]

    # ---- skeleton
    BONES = ["pelvis", "waist", "chest"] + [a + s for s in "LR" for a in ("ua", "el", "fa", "th", "kn", "sh")]

    def _armature(self):
        a = bpy.data.armatures.new(self.name); o = link(bpy.data.objects.new(self.name, a))
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT")
        for b in self.BONES:
            e = a.edit_bones.new(b); e.head, e.tail = (0, 0, 0), (0, 0, .1)
        bpy.ops.object.mode_set(mode="OBJECT")
        self.rest = a.bones["pelvis"].matrix_local.copy(); self.rest_i = self.rest.inverted()
        return o

    def _skin(self, mesh, name, weights, s=None, ink=True, sub=0):
        o = mesh.obj(self.name + "_" + name); me = o.data; g = {}
        for v in me.vertices:
            for b, w in weights(v.co).items():
                if w > .002:
                    if b not in g:
                        g[b] = o.vertex_groups.new(name=b)
                    g[b].add([v.index], w, "REPLACE")
        if s:
            at = me.attributes.new("s", "FLOAT", "POINT"); at.data.foreach_set("value", [s(v.co) for v in me.vertices])
        m = o.modifiers.new("arm", "ARMATURE"); m.object = self.arm
        if ink:
            w = o.modifiers.new("w", "WELD"); w.merge_threshold = 2e-4
            k = o.modifiers.new("i", "SOLIDIFY"); k.thickness = INK; k.offset = 1; k.use_flip_normals = True; k.use_rim = False
            me.materials.append(self.line); k.material_offset = len(me.materials) - 1
        return o

    @staticmethod
    def _tw(co):
        """body: pelvis, waist, chest share the bend"""
        z = co[2]; u = clamp((z - .02) / .26)
        return {"pelvis": clamp(1 - 2 * u), "waist": 1 - abs(2 * u - 1), "chest": clamp(2 * u - 1)}

    @staticmethod
    def _lw(a, b, c, l1, r):
        def w(co):
            u = clamp((-co[2] - l1 + r) / (2 * r)); u = u * u * (3 - 2 * u)
            return {a: clamp(1 - 2 * u), b: 1 - abs(2 * u - 1), c: clamp(2 * u - 1)}
        return w

    def _dress(self):
        L = self.look; nm = "suit_%.3f_%.3f_%.3f" % L["suit"]; su = cloth(nm, L["suit"], L.get("stripe")); sh = cloth("shirt_%.2f" % L["shirt"][0], L["shirt"], rough=.7); N = 30
        self.suit = su
        zs = [-.17, -.13, -.08, -.02, .04, .10, .16, .22, .28, .34, .38, .42, .445, .465, .485, .50]
        ang = lambda c: math.atan2(c[1], c[0]) * .17
        t = Mesh(); rings = []
        for z in zs:
            a, b = torso_r(z)
            rings.append([(a * math.copysign(abs(math.cos(q)) ** (2 / 2.6), math.cos(q)), b * math.copysign(abs(math.sin(q)) ** (2 / 2.6), math.sin(q)), z) for q in [2 * math.pi * (i + .5) / N for i in range(N)]])
        t.loft(rings, su); self._skin(t, "coat", self._tw, ang)
        # shirt, tie, lapels: patches lying on the front
        pt = lambda w0, w1, z0, z1, off, mt, cx0=0.0, cx1=0.0, m=9, k=7: _patch(w0, w1, z0, z1, off, mt, cx0, cx1, m, k)
        if L.get("tie") is not None or True:
            q = pt(.004, .072, .13, .47, .0045, sh); self._skin(q, "shirt", self._tw, None, False)
        if L.get("tie"):
            tm = flat("tie_%.2f_%.2f" % L["tie"][:2], L["tie"], .38, 0, Coat_Weight=.25); q = pt(.017, .012, .15, .425, .0125, tm); r = pt(.013, .021, .42, .455, .020, tm, m=4); self._skin(q, "tie", self._tw); self._skin(r, "knot", self._tw)
        for s in (-1, 1):
            q = Mesh(); a, b = [], []
            for i in range(11):
                u = i / 10; z = lerp(.12, .47, u); x0 = lerp(.004, .070, u); w = .052 * math.sin(math.pi * min(1, .12 + u * .92)) ** .7 + .004 + (.016 if .72 < u < .84 else 0)
                a.append([front(s * lerp(x0, x0 + w, j / 4), z, .013 - .004 * abs(j / 2 - 1)) for j in range(5)])
            q.loft(a if s > 0 else [r[::-1] for r in a], su, False, False); self._skin(q, "lapel", self._tw, lambda c: 0.0, True)
        b = Mesh(); gold = flat("button", (.62, .40, .14), .3, 1.0)
        for z in (.085, .02):
            p = front(.016, z, .006); b.ball(p, (.0085, .006, .0085), gold, 10, 6)
        self._skin(b, "buttons", self._tw, None, False)
        if L.get("tie") and L.get("beard"):
            q = _patch(.018, .022, .325, .350, .006, sh, .098, .098, 4, 4); self._skin(q, "square", self._tw)
        c = Mesh(); c.lathe([(.082, .440), (.078, .475), (.070, .505)], sh, 24); self._skin(c, "collar", self._tw, None, True)
        nk = Mesh(); nk.cyl((0, 0, .44), (0, 0, .60), .050, self.skin, 18); self._skin(nk, "neck", self._tw, None, False)
        if L.get("coat"):                                                     # a long skirt-like coat
            q = Mesh(); q.loft([[(a * math.cos(2 * math.pi * i / N), b_ * math.sin(2 * math.pi * i / N), z) for i in range(N)] for z, a, b_ in ((-.42 * L["coat"], .235, .200), (-.30 * L["coat"], .215, .182), (-.17 * L["coat"], .192, .156), (-.05, .178, .140))], su, True, False); self._skin(q, "skirt", self._tw, ang)
        if L.get("apron"):                                                    # a white cloth over the front
            q = Mesh(); am = cloth("apron%.2f" % L["apron"][0], L["apron"], rough=.8); K = L.get("coat") or 0; rad = lambda z: track([[-.42 * K, (.243, .208)], [-.17 * K - .001, (.200, .164)], [-.05, (.190, .152)], [.0, (.186, .148)]], z) if K and z < 0 else tuple(v + .011 for v in torso_r(max(-.17, z)))
            for z0, z1, w0, w1 in ((-.36 * K if K else -.17, .05, 1.15, 1.10), (.05, .33, .62, .52)):
                q.loft([[(rad(z)[0] * math.sin(a), -rad(z)[1] * math.cos(a) - .004, z) for a in [lerp(-1, 1, i / 16) * lerp(w0, w1, j / 10) for i in range(17)]] for j, z in ((j, lerp(z0, z1, j / 10)) for j in range(11))], am, False, False)
            self._skin(q, "apron", self._tw, None, True)
        ls = Mesh(); ls.lathe([(.082, -.165), (.13, -.14)], su, 12)
        for s in "LR":
            a = Mesh(); a.loft(limb_rings(UA + FA - .025, [[0, .064], [.12, .064], [.5, .054], [.8, .051], [1, .056]], cap=True), su); w = self._lw("ua" + s, "el" + s, "fa" + s, UA, .062); self._skin(a, "arm" + s, w, lambda c: math.atan2(c[1], c[0]) * .058)
            b = Mesh(); b.cyl((0, 0, -(UA + FA) + .042), (0, 0, -(UA + FA) + .004), .051, sh, 18); self._skin(b, "cuff" + s, w)
            if L.get("watch") and s == "L":
                g = flat("gold", (1.0, .66, .20), .18, 1.0); b = Mesh(); z = -(UA + FA) + .012; b.cyl((0, 0, z - .012), (0, 0, z + .012), .0535, g, 24); b.cyl((0, .046, z), (0, .066, z), .030, g, 24); b.cyl((0, .064, z), (0, .069, z), .024, flat("dial", (.80, .76, .66), .3), 24); self._skin(b, "watch", w)
            lm = cloth("legs%.2f" % L["legs"][0], L["legs"]) if L.get("legs") else su; l = Mesh(); l.loft(limb_rings(TH + SH - .01, [[0, .088], [.2, .086], [.5, .068], [.8, .060], [1, .068]] if not L.get("legs") else [[0, .084], [.2, .080], [.5, .058], [.8, .050], [1, .050]]), lm); w = self._lw("th" + s, "kn" + s, "sh" + s, TH, .085); self._skin(l, "leg" + s, w, lambda c: math.atan2(c[1], c[0]) * .070)
            self._shoe(s)

    def _shoe(self, s):
        """origin at the ankle, sole at -ANK"""
        m = flat("shoe_%.3f" % self.look["shoe"][0], self.look["shoe"], .22, 0, Coat_Weight=.6); so = flat("sole", (.012, .010, .010), .7); q = Mesh(); r = []
        for y, w, h in ((.082, .030, .045), (.070, .050, .085), (.02, .054, .110), (-.03, .054, .098), (-.09, .060, .070), (-.145, .056, .056), (-.180, .036, .038), (-.192, .012, .020)):
            r.append([(w * math.copysign(abs(math.cos(a)) ** .8, math.cos(a)), y, -ANK + .008 + h * (.5 + .5 * math.copysign(abs(math.sin(a)) ** .75, math.sin(a)))) for a in [2 * math.pi * i / 18 for i in range(18)]])
        q.loft(r[::-1], m); o = q.obj(self.name + "_shoe", self.foot[s], ink=INK, ink_mat=self.line)
        k = Mesh(); k.loft([[(x * .93, y * .985, z) for x, y in [(w[0], w[1]) for w in _outline()]] for z in (-ANK, -ANK + .014)], so); k.obj("sole", self.foot[s])

    def laces(self, tied=True):
        """bright laces on both shoes: a bow, or two loose ends"""
        lc = flat("shoelace", (.60, .50, .34), .8)
        for s in "LR":
            q = Mesh()
            for i in range(3):
                y = -.088 + .020 * i; z = -.004 + .012 * i; [q.pipe([(g * .032, y, z - .006), (0, y + .006, z + .006), (-g * .032, y + .012, z)], .0042, lc, 8) for g in (-1, 1)]
            q.ball((0, -.034, .034), (.0115, .0100, .0095), lc, 14, 10)
            for g in (-1, 1):
                if tied:
                    q.pipe([(g * (.034 * (1 - math.cos(u)) + .006 * math.sin(u)), -.034 - .014 * (1 - math.cos(u)), .036 + .024 * math.sin(u) + .008 * math.sin(u / 2)) for u in [2 * math.pi * j / 20 for j in range(21)]], .0050, lc, 8)
                q.pipe([(0, -.034, .034), (g * .034, -.050, .024), (g * .062, -.060, -.012), (g * .076, -.064, -.050)] + ([] if tied else [(g * .104, -.082, -.078), (g * .150, -.104, -.080)]), .0044, lc, 8)
            q.obj(self.name + "_laces" + s, self.foot[s])

    # ---- head
    def _sp(self, u, v, off=0.0, r=None):
        """a point on the head: u to its left, v up (radians), off metres above the skin"""
        d = Vector((math.sin(u) * math.cos(v), -math.cos(u) * math.cos(v), math.sin(v)))
        p = Vector((d.x * HR.x, d.y * HR.y, d.z * HR.z)); nn = Vector((d.x / HR.x, d.y / HR.y, d.z / HR.z)).normalized()
        return p + nn * off

    def _head(self, face):
        L = self.look; H = self.head; h = Mesh(); h.ball((0, 0, 0), HR, self.skin, 48, 32); h.obj(self.name + "_skull", H, ink=INK * 1.15, ink_mat=self.line)
        for s in (-1, 1):
            e = Mesh(); e.ball((s * (HR.x + .004), .012, -.015), (.020, .030, .042), self.skin, 14, 10); e.obj("ear", H, ink=INK, ink_mat=self.line)
        n = Mesh(); n.ball(self._sp(0, -.10, .012), (.026, .030, .024), self.skin, 18, 12); n.obj("nose", H, ink=INK * .7, ink_mat=self.line)
        blk = flat("eye", (.004, .004, .006), .08, 0, Coat_Weight=1.0); wh = glow("spark", (1, .97, .92), 1.6); self.eyes, self.brows = {}, {}
        ik_ = flat("brow%.2f" % (L.get("beard") or L.get("hair") or L.get("bun") or (.03, .02, .02))[0], [v * .8 for v in (L.get("beard") or L.get("hair") or L.get("bun") or (.03, .02, .02))], .6)
        for s, sg in (("L", 1), ("R", -1)):
            if not L.get("shades"):
                o = empty("eye" + s, H, self._sp(sg * .37, .09, -.004)); e = Mesh(); e.ball((0, 0, 0), (.026, .013, .039), blk, 20, 14); e.obj("eye", o)
                w = Mesh(); w.ball((-.008, -.0125, .014), (.0075, .004, .0095), wh, 10, 8); w.obj("spark", o); self.eyes[s] = (o, sg)
            o = empty("brow" + s, H, self._sp(sg * .37, .42 if not L.get("shades") else .335, .010)); b = Mesh(); pts = [(sg * lerp(-.042, .046, i / 8), .010 * (abs(i / 8 - .5) * 2) ** 2, .012 * math.sin(math.pi * i / 8)) for i in range(9)]
            r = [[(p[0], p[1] + (.004 + .006 * math.sin(math.pi * (.15 + .7 * i / 8))) * math.cos(a), p[2] + (.003 + .0085 * math.sin(math.pi * (.15 + .7 * i / 8))) * math.sin(a)) for a in [2 * math.pi * k / 10 for k in range(10)]] for i, p in enumerate(pts)]
            b.loft(r if sg > 0 else [q[::-1] for q in r], ik_); b.obj("brow", o); self.brows[s] = (o, sg)
        self.mouths = []
        if L.get("beard"):
            self._beard(L["beard"])
        self._mouth(bool(L.get("beard")) and not L.get("short"))
        if L.get("cap"):
            self._cap(L["cap"])
        if L.get("straw"):
            h = __import__("lake").straw_hat(self.head); h.location = (0, .012, .082); h.rotation_euler = (-.10, 0, 0)
        if L.get("shades"):
            self._shades()
        if L.get("hair"):
            self._quiff(L["hair"])
        if L.get("beanie"):
            m = cloth("beanie", L["beanie"], rough=.9, tweed=.25); b = Mesh(); b.lathe([(.243, .055), (.258, .06), (.262, .115), (.250, .12), (.246, .15), (.205, .225), (.12, .272), (.001, .285)], m, 36); b.obj("beanie", H, ink=INK, ink_mat=self.line)
        if L.get("bun"):
            m = hair("bunhair", L["bun"]); b = Mesh(); r = []
            for i in range(15):
                v = lerp(.05, math.pi / 2, i / 14); r.append([tuple(self._sp(a, v + (.55 * math.exp(-((a if a < math.pi else a - 2 * math.pi) / .9) ** 2) * (1 - i / 14)) - .75 * (1 - i / 14) * (0.5 - .5 * math.cos(a)), .016)) for a in [2 * math.pi * k / 40 for k in range(40)]])
            b.loft(r, m); b.obj("hair", H, ink=INK, ink_mat=self.line); 
            if L.get("tails"):
                self._tails(m, L["tails"])
            elif L.get("long"):
                self._long(m, L["long"])
            else:
                c = Mesh(); c.ball((0, .07, .285), (.075, .075, .066), m, 20, 14); c.obj("bun", H, ink=INK, ink_mat=self.line)
        if L.get("peak"):
            self._peak(*L["peak"])
        if L.get("nurse"):
            q = Mesh(); m = cloth("nursecap", L["nurse"], rough=.7); r = [[(x * k_, y_ - .015 * (1 - abs(x) / .13), z) for x in [(-.13 + .26 * j / 14) for j in range(15)]] for k_, y_, z in ((1.0, -.120, .205), (1.08, -.128, .262), (.92, -.080, .300), (.80, -.020, .262))]; q.loft(r, m, False, False); o = q.obj("nursecap", H, ink=INK * .8, ink_mat=self.line); d = o.modifiers.new("t", "SOLIDIFY"); d.thickness = .008
        if L.get("glasses"):
            q = Mesh(); m = flat("rims%.2f" % L["glasses"][0], L["glasses"], .3, 0, Coat_Weight=.6)
            for sg in (-1, 1):
                q.pipe([self._sp(sg * .37 + .235 * math.cos(a), .09 + .235 * math.sin(a), .030) for a in [2 * math.pi * i / 28 for i in range(29)]], .0062, m, 8); q.pipe([self._sp(sg * lerp(.60, 1.50, i / 6), .12, .024) for i in range(7)], .0055, m, 6)
            q.pipe([self._sp(lerp(-.135, .135, i / 6), .11 + .05 * math.sin(math.pi * i / 6), .036) for i in range(7)], .0055, m, 6); q.obj("glasses", H)
        if L.get("veil"):
            m = material("veil", None, Base_Color=(*L["veil"], 1), Roughness=.8, Alpha=.42); m.surface_render_method = "BLENDED"; q = Mesh(); q.loft([[((.235 + .10 * u + .016 * math.sin(7 * a + 5 * u)) * math.sin(a), .030 + (.215 + .15 * u) * math.cos(a), .235 - .98 * u + .055 * math.cos(a) * (1 - u)) for a in [lerp(-1.75, 1.75, i / 40) for i in range(41)]] for u in [j / 16 for j in range(17)]], m, False, False); o = q.obj("veil", H); c = Mesh(); fl = flat("veilflower", (.84, .80, .76), .6)
            [c.ball((.235 * math.sin(a), .030 + .215 * math.cos(a) - .02, .250 + .055 * math.cos(a)), (.030, .030, .026), fl, 10, 8) for a in [lerp(-1.75, 1.75, i / 12) for i in range(13)]]; c.obj("veilband", H, ink=INK * .5, ink_mat=self.line)
        if L.get("hat"):
            m = cloth("bobble", L["hat"], rough=.9, tweed=.25); b = Mesh(); b.lathe([(.246, .075), (.264, .08), (.268, .125), (.256, .13), (.250, .16), (.205, .235), (.12, .282), (.001, .295)], m, 36); b.ball((0, .01, .315), (.052, .052, .050), cloth("bobblecream", (.80, .74, .62), rough=.95, tweed=.4), 18, 12); b.obj("hat", H, ink=INK, ink_mat=self.line)

    def _tails(self, m, col):
        """two plaits with ribbons; they swing after the head (bake)"""
        rb = flat("ribbon", col, .45, 0, Coat_Weight=.3); self.tails = []
        for s in (-1, 1):
            r = empty("tail", self.head, (s * (HR.x + .010), .055, .010)); q = Mesh(); q.ball((0, 0, 0), (.036, .036, .032), m, 14, 10); p = [(s * .018 + s * .020 * math.sin(i * .9), .0, -.030 - i * .034) for i in range(6)]
            for i, a in enumerate(p):
                w = .036 - .0028 * i; q.ball(a, (w, w * .95, .027), m, 14, 10)
            q.obj("plait", r, ink=INK * .8, ink_mat=self.line); e = p[-1]; q = Mesh(); q.ball((e[0], 0, e[2] - .026), (.019, .019, .012), rb, 12, 8); q.ball((e[0], 0, e[2] - .060), (.024, .022, .034), m, 12, 8)
            for a in (-1, 1):
                q.ball((e[0] + a * .032, -.012, e[2] - .022), (.030, .010, .019), rb, 12, 8); q.cyl((e[0], -.012, e[2] - .028), (e[0] + a * .026, -.016, e[2] - .070), .006, rb, 6, .010)
            q.obj("bow", r, ink=INK * .5, ink_mat=self.line); self.tails.append((r, s))

    def _long(self, m, col):
        """grown up: the same hair falls to the shoulders under the same ribbon"""
        q = Mesh(); r = []
        for i in range(7):                                                        # the top hugs the head from the ribbon down, so there is no edge
            k = i / 6; ring = []
            for j in range(23):
                a = lerp(-1.92, 1.92, j / 22); ring.append(tuple(self._sp(math.pi - a, lerp(1.02, .10, k) - .10 * (abs(a) / 1.92) ** 2 * (1 - k), lerp(-.004, .030, smooth_step(0, .7, k)) + .006 * math.sin(a * 13) * k)))
            r.append(ring)
        top = r[-1]
        for i in range(1, 10):
            k = i / 9; ring = []
            for j in range(23):
                a = lerp(-1.92, 1.92, j / 22); ed = clamp((abs(a) - 1.25) / .67) ** 2; w = 1 + .05 * math.sin(math.pi * min(1, k * 1.1)) - .10 * max(0, k - .75) * 2 - .12 * ed * smooth_step(.1, .7, k); g = .008 * math.sin(a * 13 + k * 3) * k; t = top[j]
                ring.append((t[0] * w + g * math.sin(a), t[1] * w + g * math.cos(a), t[2] - (.30 - .08 * ed) * k + .012 * math.cos(a * 6) * k))
            r.append(ring)
        q.loft(r, m, False, False); o = q.obj("longhair"); o.parent = self.head; k = o.modifiers.new("t", "SOLIDIFY"); k.thickness = .034; k.offset = -1; b_ = o.modifiers.new("r", "BEVEL"); b_.width = .013; b_.segments = 3; b_.limit_method = "ANGLE"; b_.angle_limit = 1.0; w = o.modifiers.new("i", "SOLIDIFY"); w.thickness = INK; w.offset = 1; w.use_flip_normals = True; w.use_rim = False; o.data.materials.append(self.line); w.material_offset = 1
        rb = flat("ribbon", col, .45, 0, Coat_Weight=.3); q = Mesh(); pts = [tuple(self._sp(s_, v_, .030)) for s_, v_ in [(math.pi / 2, .05 + i * .14) for i in range(11)] + [(-math.pi / 2, .05 + (10 - i) * .14) for i in range(11)]]; q.pipe(pts, .0135, rb, 10); q.obj("band", self.head, ink=INK * .5, ink_mat=self.line)

    def _mouth(self, bearded):
        """one strip of skin with shapes: smile, grin, sad, oh"""
        dark = flat("mouth", (.040, .006, .008), .5); teeth = flat("teeth", (.85, .82, .76), .3); N = 18
        def shape(kind, u, part):
            """u -1..1; returns (x angle, v angle) of the upper (0) and lower (1) edge"""
            w, up, lo, bend = dict(base=(.21, .010, .012, .030), smile=(.30, .012, .014, .110), grin=(.34, .030, .190, .120), sad=(.20, .012, .013, -.085), oh=(.115, .075, .100, .0), talk=(.20, .030, .105, .02))[kind]
            e = max(0.0, 1 - u * u) ** .5; c = -.43 + bend * (u * u - .35)
            return u * w, c + (up * e + .004 if part == 0 else -(lo * e + .004))
        for nm, mt, k0, k1, off in (("mouth", dark, 0.0, 1.0, .0035), ("teeth", teeth, .06, .42, .0055)):
            def pts(kind):
                v = []
                for i in range(N + 1):
                    u = -1 + 2 * i / N; u *= 1 if nm == "mouth" else .90
                    x, a = shape(kind, u, 0); _, b = shape(kind, u, 1)
                    for j in range(5):
                        k = lerp(k0, k1, j / 4); v.append(self._sp(x, lerp(a, b, k), off + (.0 if nm == "mouth" else 0)))
                return v
            m = Mesh(); f = []
            for i in range(N):
                for j in range(4):
                    a = i * 5 + j; f.append((a, a + 1, a + 6, a + 5))
            m.add([tuple(p) for p in pts("base")], f, mt, True); o = m.obj(nm, self.head); o.shape_key_add(name="Basis")
            if nm == "teeth":
                for p, q in zip(o.data.shape_keys.key_blocks["Basis"].data, pts("base")):
                    p.co = q - q.normalized() * .02
            for kind in ("smile", "grin", "sad", "oh", "talk"):
                kb = o.shape_key_add(name=kind); hide = nm == "teeth" and kind in ("smile", "sad", "oh")
                for p, q in zip(kb.data, pts(kind)):
                    p.co = q - q.normalized() * (.02 if hide else 0)
            self.mouths.append(o)
            if bearded:
                o.scale = (.62, 1.03, .62); o.location = (0, -.018, -.055)

    def _beard(self, col):
        m = hair("beard%.2f" % col[0], col); b = Mesh(); rows, cols, r = 16, 44, []; short = bool(self.look.get("short"))
        for j in range(rows + 1):
            k = j / rows; ring = []
            for i in range(cols + 1):
                u = lerp(-1.62, 1.62, i / cols); top = lerp(-.33, .14, clamp((abs(u) - .55) / 1.0) ** 1.2); top = lerp(-.70, top, smooth_step(.30, .62, abs(u))) if short else top; v = lerp(top, -1.32, k)
                body = math.sin(math.pi * min(1, .06 + k * 1.02)) ** .55 if k < .5 else 1.0 * (1 - .25 * (k - .5) * 2)
                thick = (.010 + .046 * body) * (1 - .55 * clamp((abs(u) - .7) / .92)); tuft = .010 * math.sin(u * 15 + 1.4 * math.sin(k * 5)) * body + .006 * math.sin(u * 31 + k * 9) * body
                if short:
                    thick, tuft = thick * .42, tuft * .45
                p = self._sp(u, v, (thick + tuft) if 0 < j else -.004); chin = math.exp(-(u / .55) ** 2) * math.exp(-((k - .62) / .30) ** 2)
                ring.append(tuple(p + Vector((0, -.022, -.040)) * chin * (.35 if short else 1)))
            r.append(ring)
        b.loft([q[::-1] for q in r], m, False, False); b.obj("beard", self.head, ink=INK, ink_mat=self.line)
        self.stache = empty("stache", self.head, self._sp(0, -.285, .020))
        for s in (-1, 1):
            q = Mesh(); rr = []
            for i in range(13):
                u = i / 12; w = (.012 + .020 * math.sin(math.pi * min(1, .18 + .80 * u)) ** .8) * (1 - .86 * u ** 3); x = s * (.002 + .098 * u); y = .034 * u ** 1.7; z = -.012 * math.sin(math.pi * u * .9) - .010 * u + .030 * max(0, u - .72)
                rr.append([(x, y - .010 + w * .72 * math.cos(a), z + w * math.sin(a) * .82) for a in [2 * math.pi * k / 14 for k in range(14)]])
            if short:
                rr = [[(x * .74, y * .8 - .004, z * .62 + .012) for x, y, z in ring] for ring in rr]
            q.loft(rr if s > 0 else [t[::-1] for t in rr], m); q.obj("stache", self.stache, ink=INK * .8, ink_mat=self.line)

    def _cap(self, col):
        m = cloth("tweed%.3f" % col[0], col, tweed=.55, rough=.92); c = Mesh(); N = 44; r = []
        for z, a, dy, tilt in ((.062, .240, .004, 0), (.078, .250, .002, .02), (.110, .276, -.006, .10), (.150, .290, -.016, .16), (.190, .278, -.028, .17), (.222, .230, -.036, .13), (.240, .150, -.040, .08), (.246, .050, -.040, .03), (.247, .002, -.040, 0)):
            r.append([(a * math.cos(t), dy + a * 1.03 * math.sin(t), z + tilt * a * math.sin(t) * .55) for t in [2 * math.pi * i / N for i in range(N)]])
        c.loft(r, m); c.ball((0, -.04, .250), (.016, .016, .009), m, 12, 8); self.cap = empty("cap", self.head); c.obj("cap", self.cap, ink=INK * 1.1, ink_mat=self.line)
        b = Mesh(); up, lo = [], []
        for i in range(25):
            a = lerp(-1.22, 1.22, i / 24); o = .128 * max(0, math.cos(a * 1.18)) ** .7; c_, s_ = math.sin(a), -math.cos(a)
            for lst, dz in ((up, .010), (lo, -.008)):
                lst.append([(c_ * (.226 + o * q), s_ * (.232 + o * q) - .004, .076 + dz - .036 * (q * o / .128) - .020 * q * o / .128 * math.cos(a) + .012 * (1 - abs(a))) for q in (0, .35, .7, 1.0)])
        rr = [a + b_[::-1] for a, b_ in zip(up, lo)]; b.loft(rr[::-1], m, True, True); b.obj("brim", self.cap, ink=INK, ink_mat=self.line)

    def _peak(self, col, band):
        """the cap of a uniform: flat round top, dark visor, a badge"""
        m = cloth("peak%.3f%.3f" % col[:2], col, rough=.8); g = flat("peakband%.2f" % band[0], band, .35, .7 if band[0] > .5 else 0); k = flat("visor", (.010, .010, .012), .10, 0, Coat_Weight=1.0); c = Mesh(); N = 44
        r = [[(a * math.cos(t), dy + a * 1.02 * math.sin(t), z - tl * a * math.sin(t)) for t in [2 * math.pi * i / N for i in range(N)]] for z, a, dy, tl in ((.095, .236, .0, 0), (.165, .243, .0, .02), (.215, .288, -.004, .10), (.236, .290, -.006, .12), (.250, .262, -.006, .12), (.256, .10, -.004, .12), (.257, .002, 0, .12))]; c.loft(r, m); self.cap = empty("cap", self.head); c.obj("cap", self.cap, ink=INK * 1.1, ink_mat=self.line)
        b = Mesh(); b.lathe([(.238, .100), (.246, .102), (.247, .140), (.243, .142)], g, 44); b.ball((0, -.252, .172), (.024, .010, .028), flat("peakbadge", (1.0, .62, .18), .2, 1.0), 14, 10); b.obj("band", self.cap); v = Mesh(); up, lo = [], []
        for i in range(25):
            a = lerp(-1.15, 1.15, i / 24); o = .115 * max(0, math.cos(a * 1.25)) ** .7; x, y = math.sin(a), -math.cos(a); [lst.append([(x * (.236 + o * q), y * (.240 + o * q), .098 + dz - .55 * o * q) for q in (0, .35, .7, 1.0)]) for lst, dz in ((up, .006), (lo, -.006))]
        v.loft([a + b_[::-1] for a, b_ in zip(up, lo)][::-1], k, True, True); v.obj("visor", self.cap, ink=INK * .6, ink_mat=self.line)

    def _shades(self):
        f = flat("shadeframe", (.006, .006, .008), .16, 0, Coat_Weight=1.0)

        def lensmat(n, bs):
            z = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeTexCoord").outputs["Generated"]).outputs[2]
            n.put(bs, "Base Color", n.ramp(z, [(0, (.060, .034, .022, 1)), (.8, (.006, .005, .008, 1))])); n.put(bs, "Roughness", .05); n.put(bs, "Coat Weight", 1.0); n.put(bs, "Specular IOR Level", .9)
        le = material("lens", lensmat); g = self.glasses = empty("glasses", self.head, (0, 0, .018))
        for s in (-1, 1):
            m, q = Mesh(), Mesh(); rim, inn, hub = [], [], []
            for i in range(36):
                a = 2 * math.pi * i / 36; c, d = math.cos(a), math.sin(a); X = math.copysign(abs(c) ** .62, c); Z = math.copysign(abs(d) ** .62, d); w = 1 - .10 * (Z < 0) * abs(Z)
                for lst, k, dy in ((rim, 1.0, 0), (inn, .84, .001)):
                    x, z = s * .088 + .079 * k * X * w, .062 * k * Z; y = -math.sqrt(max(0, 1 - (x / (HR.x * 1.12)) ** 2)) * (HR.y + .022) + dy; lst.append((x, y, z))
            cen = [(s * .088 + (p[0] - s * .088) * .5, p[1] - .004, p[2] * .5) for p in inn]
            back = [(x, y + .016, z) for x, y, z in rim]; R = [back, rim, inn] if s else 0
            m.loft([[(x, y - .004, z) for x, y, z in rim] if k == 1 else ring for k, ring in enumerate([back, rim, inn])], f, True, False); m.obj("rim", g, .002, 2)
            q.loft([inn, cen, [(s * .088, min(p[1] for p in inn) - .003, 0)] * 36], le, True, False); q.obj("lens", g)
            t = Mesh(); pts = [(s * .166, -HR.y * .66 - .012, .022), (s * .205, -HR.y * .45, .020), (s * (HR.x + .012), -.04, .012), (s * (HR.x + .010), .03, .004)]
            for a, b in zip(pts, pts[1:]):
                t.cyl(a, b, .0085, f, 10)
            t.obj("temple", g)
        b = Mesh(); b.cyl((-.016, -HR.y - .022, .018), (.016, -HR.y - .022, .018), .0095, f, 12); b.obj("bridge", g)

    def _quiff(self, col):
        """slicked-back hair with a wave in front"""
        m = strands("quiff%.2f" % col[0], col); b = Mesh(); r = []; N = 44
        for i in range(17):
            k = i / 16; ring = []
            for q in range(N):
                a = 2 * math.pi * q / N; fr = .5 + .5 * math.cos(a); lowv = lerp(-.30, .52, fr ** .55); v = lerp(lowv, math.pi / 2, k)
                wave = .085 * math.exp(-((a if a < math.pi else a - 2 * math.pi) / .75) ** 2) * math.sin(math.pi * min(1, k * 1.25 + .15)); groove = .0065 * math.sin(math.sin(a) * 26) * (1 - k)
                ring.append(tuple(self._sp(a, v, .008 + .022 * math.sin(math.pi * min(1, .15 + k)) + wave + groove)))
            r.append(ring)
        b.loft(r, m); b.obj("quiff", self.head, ink=INK, ink_mat=self.line)

    # ---- hands: origin at the wrist, fingers along -z, palm towards the body's middle (x for the left hand)
    def _hand(self, s, pose="open", mat=None):
        sg = -1 if s == "L" else 1; m = mat or self.skin; q = Mesh(); H = self.hand[s]
        q.ball((0, 0, -.045), (.031, .046, .052), m, 20, 14)
        curl = dict(open=(.25, .30), relaxed=(.55, .7), fist=(1.45, 1.6), hold=(.95, 1.15), pinch=(1.30, 1.55), flat=(.05, .05), pen=(1.0, 1.0))[pose]
        for i, y in enumerate((-.032, -.0, .032)):
            L1, L2 = (.040, .034); base = Vector((0, y, -.080)); a = curl[0] * (1 + .06 * i); fan = (y / .032) * (.16 if pose in ("open", "flat") else .02)
            d1 = Vector((sg * math.sin(a), math.sin(fan) * math.cos(a), -math.cos(a) * math.cos(fan))); p = base + d1 * L1; b = a + curl[1]; d2 = Vector((sg * math.sin(b), math.sin(fan) * math.cos(a), -math.cos(b)))
            pp = p + d2 * L2
            for c in (base, p, pp):
                q.ball(c, (.0165, .0165, .0165), m, 12, 8)
            q.cyl(base, p, .0165, m, 12, cap=False); q.cyl(p, pp, .0165, m, 12, cap=False)
        if pose == "pinch":                                                     # no gap between fingers and palm
            q.ball((sg * .026, .0, -.066), (.030, .044, .030), m, 14, 10); q.ball((sg * .020, -.036, -.056), (.028, .026, .030), m, 14, 10)
        t0, t1 = Vector((sg * .012, -.036, -.030)), Vector((sg * (.030 if pose == "open" else .046), -.066 if pose in ("open", "flat") else -.050, -.066)); t2 = t1 + Vector((sg * .010, -.010 if pose in ("open", "flat") else .016, -.028))
        for a, b in ((t0, t1), (t1, t2)):
            q.cyl(a, b, .0165, m, 12, cap=False); q.ball(b, (.0165, .0165, .0165), m, 12, 8)
        o = q.obj(self.name + "_hand" + s, H); v = o.modifiers.new("r", "REMESH"); v.mode = "VOXEL"; v.voxel_size = .0052; v.use_smooth_shade = True; sm = o.modifiers.new("s", "SMOOTH"); sm.iterations = 4; sm.factor = .5
        k = o.modifiers.new("i", "SOLIDIFY"); k.thickness = INK * .85; k.offset = 1; k.use_flip_normals = True; k.use_rim = False; o.data.materials.append(self.line); k.material_offset = len(o.data.materials) - 1
        o.scale = (1.12, 1.12, 1.12)
        self.handobj = getattr(self, "handobj", {}); self.handobj[s] = o
        return o

    # ------------------------------------------------------------------ acting
    REST = dict(x=0.0, y=0.0, yaw=0.0, hip=(0.0, 0.0, 0.0), hipyaw=0.0, hiproll=0.0, lean=0.03, side=0.0, twist=0.0, head=(0.0, 0.0, 0.0), neck=0.0, handL=(.255, -.045, .02), handR=(-.255, -.045, .02), poleL=(.55, .85, -.2), poleR=(-.55, .85, -.2),
                 wristL=(0.0, 0.0, 0.0), wristR=(0.0, 0.0, 0.0), worldL=0.0, worldR=0.0, wL=(0.0, 0.0, 0.0), wR=(0.0, 0.0, 0.0), footL=(.095, -.01, 0.0), footR=(-.095, .02, 0.0), toeL=.16, toeR=-.16, pitchL=0.0, pitchR=0.0, plant=1.0,
                 smile=0.0, grin=0.0, sad=0.0, oh=0.0, talk=0.0, brow=0.0, frown=0.0, eye=(0.0, 0.0), lid=0.0, breath=1.0, swing=1.0, jump=0.0, kneeL=(.18, -1.0, 0.0), kneeR=(-.18, -1.0, 0.0), alive=1.0)
    SPRING = dict(hip=(2.3, .75), lean=(2.0, .60), side=(1.9, .6), twist=(2.2, .65), head=(2.7, .62), handL=(3.0, .62), handR=(3.0, .62), wristL=(3.4, .55), wristR=(3.4, .55), wL=(5, .8), wR=(5, .8), brow=(5, .6), eye=(9, .8), yaw=(2.0, .85), hipyaw=(2.2, .7), hiproll=(2.0, .7))

    def do(self, ch, *keys, f=None, z=None):
        """keys: (time, value[, ease]); values are numbers or triples"""
        self.ch[ch] = [list(k) for k in keys]
        if f:
            self.springs[ch] = (f, z or .7)
        return self

    def walk(self, t0, t1, path, step=.44, ease=(.18, .18), lift=.085, run=0.0):
        """goes along path [(x, y), ...] between t0 and t1 with feet that stay put"""
        self.walks.append(dict(t0=t0, t1=t1, path=[Vector((p[0], p[1], 0)) for p in path], step=step, ease=ease, lift=lift, run=run)); return self

    def _values(self, ch):
        k = self.ch.get(ch); r = self.REST[ch]
        if ch in self.raw:
            return np.array(self.raw[ch], float)
        if k is None:
            v = np.array([r] * self.n, float)
        else:
            v = np.array([track(k, t) for t in self.T], float)
            sp = self.springs.get(ch, self.SPRING.get(ch))
            if sp:
                v = spring(v, *sp)
        return v

    def bake(self, dry=False):
        """dry: only work out where body and head are (self.out), write nothing"""
        n, T, K = self.n, self.T, self.k; V = {c: self._values(c) for c in self.REST}; S = self.seed; G = self.ground
        X, Y, YAW = V["x"].copy(), V["y"].copy(), V["yaw"].copy(); feet = {s: np.zeros((n, 3)) for s in "LR"}; pitch = {s: V["pitch" + s].copy() for s in "LR"}; fyaw = {s: YAW + V["toe" + s] for s in "LR"}
        bob = np.zeros(n); sway = np.zeros(n); sw = np.zeros(n); going = np.zeros(n)
        for w in self.walks:
            P = w["path"]; seg = [(b - a).length for a, b in zip(P, P[1:])]; D = sum(seg); stride = 2 * w["step"]; cyc = max(1, round(D / stride)); stride = D / cyc

            def at(s):
                s = clamp(s, 0, D)
                for a, b, l in zip(P, P[1:], seg):
                    if s <= l + 1e-9:
                        return a.lerp(b, s / l), math.atan2((b - a).x, -(b - a).y)
                    s -= l
                return P[-1], math.atan2((P[-1] - P[-2]).x, -(P[-1] - P[-2]).y)
            e0, e1 = w["ease"]; w["at"] = at
            for i, t in enumerate(T):
                if t < w["t0"]:
                    continue
                u = clamp((t - w["t0"]) / (w["t1"] - w["t0"])); s = D * _ramp(u, e0, e1); p, h = at(s); X[i], Y[i] = p.x, p.y
                if t <= w["t1"]:
                    YAW[i] = h
                    act = math.sin(math.pi * clamp(u / max(e0, .01) / 1.0) / 2) * math.sin(math.pi * clamp((1 - u) / max(e1, .01)) / 2); going[i] = act
                    ph = s / stride; sw[i] = math.sin(2 * math.pi * ph + .35) * act; bob[i] = -.020 * act * math.cos(4 * math.pi * ph) * (1 + 1.6 * w["run"]); sway[i] = .020 * act * math.sin(2 * math.pi * ph)
                st = .60 - .22 * w["run"]
                for sd, off, sx in (("L", 0.0, 1), ("R", .5, -1)):
                    ph = s / stride + off + .20; c = math.floor(ph); f = ph - c; hw = .078

                    def plant(c):
                        q, h = at((c + st / 2 - off - .20) * stride); q = q + Vector((math.cos(h) * sx * hw, math.sin(h) * sx * hw, 0)); return Vector((q.x, q.y, G(q.x, q.y)))
                    a = plant(c)
                    if f < st:
                        q, pt = a, math.radians(38) * clamp((f / st - .68) / .32) ** 2 * going[i]
                    else:
                        g = (f - st) / (1 - st); b = plant(c + 1); m = g * g * (3 - 2 * g); q = a.lerp(b, m); up = max(b.z - a.z, 0)
                        q.z = lerp(a.z, b.z, clamp(m * 1.6 if up > .02 else m)) + (w["lift"] + .45 * up) * math.sin(math.pi * g) * max(going[i], .25) * (1 + w["run"]); pt = math.radians(lerp(38, -20, clamp(g * 1.5))) * (1 - clamp((g - .8) / .2)) * going[i]
                    feet[sd][i] = q; pitch[sd][i] = pt; fyaw[sd][i] = YAW[i] + V["toe" + sd][i] * .5
        first = min([w["t0"] for w in self.walks], default=1e9); last = max([w["t1"] for w in self.walks], default=-1e9); hold = {}
        YAW = spring(YAW, 2.6, .9) if self.walks else YAW
        self.yaw = YAW; cy, sy = np.cos(YAW), np.sin(YAW)
        for s in "LR":
            f = V["foot" + s]; own = np.stack([X + cy * f[:, 0] * K - sy * f[:, 1] * K, Y + sy * f[:, 0] * K + cy * f[:, 1] * K, np.zeros(n)], 1)
            own[:, 2] = [G(a, b) for a, b in own[:, :2]] + f[:, 2] * K
            if self.walks:                                                    # before the first and after the last walk the feet ease to their own marks
                for i, t in enumerate(T):
                    if t < first:
                        feet[s][i] = own[i] * 0 + feet[s][int(clamp((first - self.t0) * FPS, 0, n - 1))]
                    elif t > last and ("foot" + s) in self.ch:
                        u = clamp((t - last - .02) / .35); u = u * u * (3 - 2 * u); feet[s][i] = feet[s][i] * (1 - u) + own[i] * u + np.array([0, 0, .06 * math.sin(math.pi * u)])
            else:
                feet[s] = own
        gz = (feet["L"][:, 2] + feet["R"][:, 2]) / 2 if self.walks else np.array([G(a, b) for a, b in zip(X, Y)])
        low = np.minimum(feet["L"][:, 2], feet["R"][:, 2]) if self.walks else gz
        gz = spring(gz * .6 + low * .4, 3.0, .95) if self.walks else gz
        BM = {b: ([], [], []) for b in self.BONES}; out = {k: ([], []) for k in ("head", "chest", "HL", "HR", "FL", "FR")}; facev = []; self.pos = dict(head=[], handL=[], handR=[], chest=[])
        al = V["alive"]
        for i in range(n):
            t = T[i]; br = math.sin(t * 1.9 + S) * .5 * V["breath"][i]; nz = lambda f, s, a: a * noise(t * f, S + s) * al[i]
            q0 = Quaternion((0, 0, 1), YAW[i]); hp = V["hip"][i]; idle = nz(.55, 1, .010)
            pel = Vector((X[i], Y[i], gz[i])) + q0 @ (Vector((hp[0] + sway[i] + idle, hp[1], HIP + hp[2] + bob[i] + .003 * br)) * K) + Vector((0, 0, V["jump"][i] - .012 * going[i]))
            qp = q0 @ Quaternion((0, 0, 1), V["hipyaw"][i] + .16 * sw[i]) @ Quaternion((0, 1, 0), V["hiproll"][i] - .03 * sw[i] + nz(.55, 1, .012))
            lean = V["lean"][i] + .010 * br + nz(.7, 3, .010) + .05 * going[i]
            qc = q0 @ Quaternion((0, 0, 1), V["twist"][i] + V["hipyaw"][i] * .5 - .17 * sw[i]) @ Quaternion((0, 1, 0), V["side"][i] - nz(.5, 5, .012)) @ Quaternion((1, 0, 0), lean)
            qw = qp.slerp(qc, .5)
            chest_o = pel + qp @ Vector((0, 0, .08 * K)) + qw @ Vector((0, 0, .14 * K)) - qc @ Vector((0, 0, .22 * K))
            waist_o = pel + qp @ Vector((0, 0, .06 * K)) - qw @ Vector((0, 0, .06 * K))
            self._put(BM["pelvis"], pel, qp.to_matrix(), K); self._put(BM["waist"], (waist_o + pel + chest_o) / 3, qw.to_matrix(), K); self._put(BM["chest"], chest_o, qc.to_matrix(), K * (1 + .006 * br))
            out["chest"][0].append(chest_o); out["chest"][1].append(qc.copy())
            # head: turned in the world of the body, not hanging on the chest
            h = V["head"][i]; ql = q0.slerp(qc, .35)
            qh = ql @ Quaternion((0, 0, 1), h[0] + nz(.6, 7, .035)) @ Quaternion((1, 0, 0), h[1] + nz(.8, 8, .020) + .008 * br) @ Quaternion((0, 1, 0), h[2] + nz(.45, 9, .02))
            nb = chest_o + qc @ Vector((0, .002, NECK * K)); hc = nb + (qc.slerp(qh, .5)) @ Vector((0, -.012 * K, (.115 + V["neck"][i]) * K)) + qh @ Vector((0, -.006, .125 * K))
            out["head"][0].append(hc); out["head"][1].append(qh); self.pos["head"].append(hc.copy()); self.pos["chest"].append(chest_o + qc @ Vector((0, 0, .25 * K)))
            for s, sg in (("L", 1), ("R", -1)):
                so = chest_o + qc @ (Vector((SHOULDER.x * sg, SHOULDER.y, SHOULDER.z)) * K)
                hd = V["hand" + s][i].copy(); hang = clamp(1 - (hd[2] + .02) / .25) * V["swing"][i]
                hd[1] += -.20 * sg * sw[i] * -1 * hang * -1 if False else (.21 * sg * sw[i]) * hang; hd[2] += .045 * abs(sw[i]) * hang + nz(.9, 11 + sg, .004); hd[0] += nz(.6, 13 + sg, .004)
                ta = chest_o + qc @ (Vector(hd) * K); wd = V["world" + s][i]
                if wd > 0:
                    ta = ta.lerp(Vector(V["w" + s][i]), wd)
                pole = qc @ Vector(V["pole" + s][i]); el, k, pp = ik(so, ta, UA * K, FA * K, pole); d1, d2 = el - so, ta - el; sd = d1.cross(pp); sd = sd.normalized() if sd.length > 1e-6 else qc @ Vector((1, 0, 0))
                self._limb(BM, "ua" + s, "el" + s, "fa" + s, so, el, d1, d2, sd, UA, K, k)
                m = frame_z(d2, sd); w = V["wrist" + s][i]; qh_ = m.to_quaternion(); 
                # bring the palm to the inside: x of the hand points to the middle of the body
                inn = qc @ Vector((-sg, 0, 0)); loc = m.transposed() @ inn; tw = math.atan2(loc.y, loc.x) + (math.pi if sg > 0 else 0); tw = (tw + math.pi) % (2 * math.pi) - math.pi
                qh_ = qh_ @ Quaternion((0, 0, 1), tw + w[2]) @ Quaternion((1, 0, 0), w[0]) @ Quaternion((0, 1, 0), w[1])
                out["H" + s][0].append(ta); out["H" + s][1].append(qh_); self.pos["hand" + s].append(ta + qh_ @ Vector((0, 0, -.06)))
                # legs
                ho = pel + qp @ (Vector((sg * .082, 0, -.015)) * K); ff = Vector(feet[s][i]); ff.z += V["jump"][i] * (1.0 if V["jump"][i] > 0 else 0); qf = Quaternion((0, 0, 1), fyaw[s][i]) @ Quaternion((1, 0, 0), pitch[s][i])
                ball = ff + Quaternion((0, 0, 1), fyaw[s][i]) @ (Vector((0, -.085, 0)) * K); an = ball + qf @ (Vector((0, .085, ANK)) * K)
                kn, k, pp = ik(ho, an, TH * K, SH * K, q0 @ Vector(V["knee" + s][i])); d1, d2 = kn - ho, an - kn; sd = d1.cross(pp); sd = sd.normalized() if sd.length > 1e-6 else qp @ Vector((1, 0, 0))
                self._limb(BM, "th" + s, "kn" + s, "sh" + s, ho, kn, d1, d2, sd, TH, K, k); out["F" + s][0].append(an); out["F" + s][1].append(qf)
        self.out = out
        if dry:
            return self
        for b, (l, q, c) in BM.items():
            pb = self.arm.pose.bones[b]; pb.rotation_mode = "QUATERNION"; p = 'pose.bones["%s"].' % b; last = None; qq = []
            for x in q:
                if last is not None and x.dot(last) < 0:
                    x = -x
                qq.append(tuple(x)); last = x
            for nm, arr, m in (("location", l, 3), ("rotation_quaternion", qq, 4), ("scale", c, 3)):
                a = np.array([tuple(v) for v in arr])
                for j in range(m):
                    curve(self.arm, p + nm, j, a[:, j])
        sc = [K] * n
        for k, o in (("head", self.head), ("chest", self.chest), ("HL", self.hand["L"]), ("HR", self.hand["R"]), ("FL", self.foot["L"]), ("FR", self.foot["R"])):
            animate(o, *out[k], sc)
        self._swing_tails(out["head"])
        self._face(V)
        return self

    def _swing_tails(self, head):
        """the plaits hang down whatever the head does and lag behind every move"""
        for r, sg in getattr(self, "tails", []):
            P = [p + q @ Vector((sg * (HR.x + .01), .055, .01)) * self.k for p, q in zip(*head)]; n = len(P); d = Vector((sg * .10, 0, -1)); v = Vector((0, 0, 0)); out = []
            for i in range(n):
                a = (P[min(i + 1, n - 1)] - 2 * P[i] + P[max(i - 1, 0)]) * 3600 if 0 < i < n - 1 else Vector((0, 0, 0)); a = a * min(1, 40 / max(a.length, 1e-6)); q = head[1][i]; rest = (q @ Vector((sg * .16, .02, -1))).lerp(Vector((0, 0, -1)), .72); v += ((rest - d) * 130 - v * 9 - a * 1.1) / 60; d = d + v / 60; d.normalize(); loc = q.inverted() @ d
                if loc.x * sg < .04:
                    loc.x = .04 * sg
                out.append(Vector((0, 0, -1)).rotation_difference(loc))
            animate(r, None, out)

    def _put(self, bag, loc, m3, k, kz=1.0):
        M = Matrix.Translation(loc) @ (m3.to_4x4() @ Matrix.Diagonal((k, k, k * kz, 1))); B = self.rest_i @ M @ self.rest
        a, q, s = B.decompose(); bag[0].append(a); bag[1].append(q); bag[2].append(s)

    def _limb(self, BM, a, b, c, o, j, d1, d2, sd, l1, K, k):
        m1, m2 = frame_z(d1, sd), frame_z(d2, sd); dm = d1.normalized() + d2.normalized(); mm = frame_z(dm if dm.length > .05 else d1, sd); off = Vector((0, 0, l1 * K * k))
        self._put(BM[a], o, m1, K, k); self._put(BM[b], j + mm @ off, mm, K, k); self._put(BM[c], j + m2 @ off, m2, K, k)

    def _face(self, V):
        n, T = self.n, self.T; lid = V["lid"].copy(); t = self.t0 + .6 + 1.6 * rnd(self.seed, 1); k = 0
        while t < T[-1]:                                                       # blinks when nothing else is asked
            i = np.abs(T - t) < .11; lid[i] = np.maximum(lid[i], 1 - (np.abs(T[i] - t) / .11) ** 2 * 1.0); k += 1; t += 1.4 + 2.6 * rnd(self.seed + k, 2)
        for s, (o, sg) in self.eyes.items():
            loc = [self._sp(sg * .37 + V["eye"][i][0] * .16, .09 + V["eye"][i][1] * .14, -.004) for i in range(n)]
            wide = 1 + .22 * np.clip(V["brow"], 0, 1) - .18 * np.clip(V["smile"] + V["grin"], 0, 1); animate(o, loc, None, [(1 + .10 * lid[i], 1, max(.07, wide[i] * (1 - .95 * lid[i]))) for i in range(n)])
        for s, (o, sg) in self.brows.items():
            v = .42 if not self.look.get("shades") else .335
            loc = [self._sp(sg * .37, v + .15 * V["brow"][i] - .06 * abs(V["frown"][i]) - .03 * lid[i], .010) for i in range(n)]
            animate(o, loc, [Quaternion((0, 0, 1), sg * .37) @ Quaternion((0, 1, 0), sg * (-.55 * V["frown"][i])) for i in range(n)])
        for o in self.mouths:
            for kb in ("smile", "grin", "sad", "oh", "talk"):
                curve(o.data.shape_keys, 'key_blocks["%s"].value' % kb, 0, np.clip(V[kb], 0, 1.2))
        if hasattr(self, "stache"):
            up = np.clip(V["smile"] + V["grin"], 0, 1.2); base = self._sp(0, -.285, .020)
            animate(self.stache, [base + Vector((0, 0, .010 * u - .004 * a)) for u, a in zip(up, V["talk"] + V["oh"])], None, [(1 + .12 * u, 1, 1 + .10 * u) for u in up])


def smooth_step(a, b, x):
    u = clamp((x - a) / (b - a)); return u * u * (3 - 2 * u)


def _ramp(u, a, b):
    """0..1 with soft start and stop, steady in the middle"""
    a, b = max(a, 1e-4), max(b, 1e-4); v = 1 / (1 - a / 2 - b / 2)
    if u < a:
        return v * u * u / (2 * a)
    if u > 1 - b:
        w = 1 - u; return 1 - v * w * w / (2 * b)
    return v * (u - a / 2)


def spring(v, f, z, dt=1 / FPS):
    """follows v like a weight on a spring: f in Hz, z damping"""
    w = 2 * math.pi * f; x = v[0].copy() if v.ndim > 1 else float(v[0]); d = x * 0; out = np.empty_like(v)
    for i in range(len(v)):
        for _ in range(2):
            d = d + ((v[i] - x) * w * w - 2 * z * w * d) * dt / 2; x = x + d * dt / 2
        out[i] = x
    return out


def _outline():
    p = [(-.050, .070), (-.054, .0), (-.050, -.04), (-.062, -.10), (-.056, -.15), (-.034, -.186), (0, -.196), (.034, -.186), (.056, -.15), (.062, -.10), (.050, -.04), (.054, .0), (.050, .070), (.030, .086), (-.030, .086)]
    return p


def _patch(w0, w1, z0, z1, off, m, cx0, cx1, rows, cols):
    q = Mesh(); r = []
    for i in range(rows + 1):
        u = i / rows; z = lerp(z0, z1, u); w = lerp(w0, w1, u); c = lerp(cx0, cx1, u); r.append([front(c + lerp(-w, w, j / cols), z, off) for j in range(cols + 1)])
    q.loft(r, m, False, False)
    return q
