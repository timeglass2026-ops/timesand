"""Light engine: gives a drawn clip the light of a rendered film without touching the drawing itself.

    python feny.py IN.mp4 OUT.mp4 SCENE [--from S] [--len S] [--split]      SCENE = a name in SCENES or a .json file
    DEV=cuda python feny.py ...                                             same code on an NVIDIA card

The owner's list (2026-12-27), and where it is here:
  procedural noise  noise(): drifting fbm, drives the haze, the light shafts and the ripples
  ambient occlusion ao(): from the depth of the picture, three radii
  HDRI sky          Sky: a small procedural environment picture; it lights the figures through their normals
  soft shadows      shadows(): marches through the depth towards the lamp, softer with distance
  planar reflections mirror(): the wet street / polished floor under a contact line
  subsurface scatt. skin(): red light bleeds under the skin and through the lamp shades
  particles         Particles: dust in the light, rain with splashes, embers; behind and in front of the figures
  volumetric lights shafts(): light smeared away from every lamp, cut by whatever stands in front of it
  motion blur       motion(): along the optical flow, 180 degree shutter
  colour grade      grade(): filmic curve, amber lights, blue-black shadows, bloom, halation, vignette, grain
Depth: Depth Anything V2 small (Apache-2.0), DEPTH=path of its model.onnx.
"""
import json, math, os, subprocess, sys
import cv2, numpy as np, torch, torch.nn.functional as F

DEV = os.environ.get("DEV", "cpu")
DEPTH = os.environ.get("DEPTH", "/tmp/fe/depth.onnx")
T = lambda a: torch.from_numpy(np.ascontiguousarray(a)).to(DEV)
AMBER, COLD = (1.0, .62, .28), (.45, .62, 1.0)

# lights: [x, y, radius (parts of the width/height), colour, strength, kind]; kind "back" = shines from behind the figures (rim
# and air only), "win" = a window outside the picture, a wide beam falling along (dx, dy) given after it; sky: [top, horizon, side glow] colours
SCENES = {
    "den":    dict(lights=[[.02, .29, .10, AMBER, 1.0]], sky=[(.10, .09, .10), (.30, .17, .08), (.5, .25, .1)],
                   haze=.10, dust=110, ao=.55, shadow=.40, skin=.5),
    "office": dict(lights=[[.07, .43, .10, (.80, 1.0, .62), .55], [1.12, .06, .16, COLD, .55, "win", -.75, .8]],
                   sky=[(.12, .17, .28), (.10, .12, .18), (.2, .3, .5)], haze=.08, dust=60, ao=.55, shadow=.35, skin=.45),
    "car":    dict(lights=[[.80, .27, .30, (1.0, .55, .25), .40, "back"]], sky=[(.10, .07, .06), (.55, .25, .10), (.4, .2, .1)],
                   haze=.07, dust=0, ao=.45, shadow=.25, skin=.5),
    "street": dict(lights=[[.14, .54, .07, (1, .72, .40), .75, "back"], [.88, .54, .07, (1, .72, .40), .75, "back"], [.23, .09, .03, AMBER, .6],
                           [.77, .14, .03, AMBER, .6]], sky=[(.10, .15, .28), (.40, .27, .16), (.35, .25, .2)],
                   haze=.16, clouds=.34, dust=0, rain=520, ao=.45, shadow=.2, skin=.4, floor=dict(line=.875, power=.50, rough=9, ripple=5, top=.70)),
    "door":   dict(lights=[[.50, .33, .22, (1, .76, .36), .95, "back"]], sky=[(.04, .04, .07), (.45, .28, .10), (.2, .1, .05)],
                   haze=.14, dust=110, ao=.5, shadow=.35, skin=.4, floor=dict(line=.93, power=.22, rough=8, top=.80)),
    "stage":  dict(lights=[[.52, -.06, .055, (1, .90, .62), .95, "win", -.02, 1.0]], sky=[(.34, .30, .20), (.30, .17, .08), (.2, .1, .06)],
                   haze=.08, dust=120, ao=.45, shadow=.25, skin=.4),
    "glass":  dict(lights=[[.03, .26, .10, AMBER, .8], [.40, .27, .05, AMBER, .3, "back"]], sky=[(.08, .07, .07), (.35, .2, .09), (.4, .2, .1)],
                   haze=.12, dust=60, ao=.4, shadow=.3, skin=.45, floor=dict(line=.86, power=.35, rough=3, ripple=.6, top=.84)),
    "aisle":  dict(lights=[[.90, .20, .05, AMBER, .5, "back"], [.5, -.1, .10, (.7, .78, 1), .5, "win", 0, 1]],
                   sky=[(.12, .14, .22), (.30, .18, .08), (.15, .08, .05)], haze=.12, dust=90, ao=.5, shadow=.25, skin=.4,
                   floor=dict(line=.88, power=.2, rough=8, top=.80)),
    "attic":  dict(lights=[[1.05, -.12, .13, (.80, .88, 1.0), 1.0, "win", -.62, .9]], sky=[(.30, .36, .50), (.16, .12, .09), (.2, .15, .1)],
                   haze=.12, dust=130, ao=.6, shadow=.35, skin=.5),
}


# ---------- small tools ----------
def lum(x): return (x * x.new_tensor([.2126, .7152, .0722]).view(1, 3, 1, 1)).sum(1, keepdim=True)
def size(x, h, w): return F.interpolate(x, (h, w), mode="bilinear", align_corners=False)


def blur(x, r):
    """wide soft blur: shrink, three box passes, grow (cost does not depend on the radius)"""
    h, w = x.shape[-2:]
    k = max(1, int(r / 3))
    y = F.avg_pool2d(x, k, k, ceil_mode=True, count_include_pad=False) if k > 1 else x
    n = max(1, int(round(r / k * .75)))
    for _ in range(3):
        y = F.avg_pool2d(F.pad(y, (n, n, n, n), mode="replicate"), 2 * n + 1, 1)
    return size(y, h, w) if k > 1 else y


class Noise:
    """seamless 3D value noise, a few octaves; at(t) = the slice at time t, drifting"""
    def __init__(s, h, w, seed=3):
        g = torch.Generator().manual_seed(seed)
        s.h, s.w, s.vol = h, w, [torch.rand(1, 1, 16, 10 * 2 ** o, 6 * 2 ** o, generator=g).to(DEV) for o in range(4)]

    def at(s, t, dx=.02, dy=-.012):
        out = 0
        for o, v in enumerate(s.vol):
            z = (t * (.35 + .25 * o)) % 16
            a, f = int(z), z - int(z)
            f = f * f * (3 - 2 * f)
            p = v[:, :, a % 16] * (1 - f) + v[:, :, (a + 1) % 16] * f
            H, W = p.shape[-2:]
            ys = (torch.linspace(0, 1, s.h, device=DEV) * .5 + t * dy * (1 + .5 * o)) % 1 * H
            xs = (torch.linspace(0, 1, s.w, device=DEV) * .5 + t * dx * (1 + .5 * o)) % 1 * W
            y0, x0 = ys.floor().long(), xs.floor().long()
            fy, fx = (ys - y0)[:, None], (xs - x0)[None]
            fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
            q = p[0, 0]
            r = lambda i, j: q[(y0 + i) % H][:, (x0 + j) % W]
            out = out + .5 ** o * ((r(0, 0) * (1 - fx) + r(0, 1) * fx) * (1 - fy) + (r(1, 0) * (1 - fx) + r(1, 1) * fx) * fy)
        return (out / 1.875)[None, None]


class Depth:
    """0 = far, 1 = near; scaled once per clip so that it does not flicker"""
    def __init__(s, first):
        import onnxruntime as ort
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
        from mese.sharpen import providers
        s.net = ort.InferenceSession(DEPTH, providers=providers())
        s.name, s.lo, s.hi = s.net.get_inputs()[0].name, None, None
        d = s.raw(first)
        s.lo, s.hi = np.percentile(d, 1), np.percentile(d, 99)

    def raw(s, g):
        x = cv2.resize(g, (294, 518), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32) / 255
        x = ((x - [.485, .456, .406]) / [.229, .224, .225]).astype(np.float32).transpose(2, 0, 1)[None]
        return s.net.run(None, {s.name: x})[0].squeeze().astype(np.float32)

    def __call__(s, g, h, w):
        d = np.clip((s.raw(g) - s.lo) / (s.hi - s.lo + 1e-6), 0, 1)
        guide = cv2.resize(g, (w, h), interpolation=cv2.INTER_AREA)
        d = cv2.ximgproc.guidedFilter(guide, cv2.resize(d, (w, h)), 10, 60.)
        return T(np.clip(d, 0, 1))[None, None]


class Sky:
    """a tiny environment picture (up, horizon, sides): the light that falls on a surface facing (nx, ny)"""
    def __init__(s, cols): s.top, s.hor, s.side = [torch.tensor(c, device=DEV).view(1, 3, 1, 1) for c in cols]

    def light(s, n):
        up, sd = (-n[:, 1:2]).clamp(0, 1), n[:, :1].abs()
        return s.top * up + s.side * sd * (1 - up) + s.hor * .35 * (1 - up) * (1 - sd)


# ---------- the light layers (all at half size) ----------
def normals(d):
    e = blur(d, 5)
    gx = F.pad(e[..., 2:] - e[..., :-2], (1, 1, 0, 0)) * 26
    gy = F.pad(e[..., 2:, :] - e[..., :-2, :], (0, 0, 1, 1)) * 26
    n = torch.cat([-gx, -gy, torch.ones_like(gx)], 1)
    return n / n.norm(dim=1, keepdim=True)


def ao(d):
    o = 0
    for r, k in ((6, .9), (18, .8), (48, .7)):
        o = o + k * ((blur(d, r) - d).clamp(min=0) * 7).clamp(max=1)
    return (o / 1.6).clamp(0, 1)


def shadows(d, lights, steps=14):
    """1 = in the shadow of something that stands between this point and the lamp"""
    h, w = d.shape[-2:]
    q = size(d, h // 2, w // 2)
    H, W = q.shape[-2:]
    ys, xs = torch.meshgrid(torch.linspace(-1, 1, H, device=DEV), torch.linspace(-1, 1, W, device=DEV), indexing="ij")
    tot, ws = 0, 0
    for x, y, r, c, k, *kind in lights:
        if kind[:1] == ["back"]:
            continue
        lx, ly = x * 2 - 1, y * 2 - 1
        s = torch.zeros_like(q)
        for i in range(1, steps + 1):
            f = .34 * (i / steps) ** 1.4
            g = torch.stack([xs + (lx - xs) * f, ys + (ly - ys) * f], -1)[None]
            hit = ((F.grid_sample(q, g, align_corners=False, padding_mode="border") - q - .05) * 9).clamp(0, 1)
            s = torch.maximum(s, hit * (1 - .75 * i / steps))
        dist = (((xs - lx) * .5625) ** 2 + (ys - ly) ** 2).sqrt()
        a = k * torch.exp(-1.1 * dist)
        tot, ws = tot + s * a, ws + a
    return size(blur(tot / (ws + 1e-4), 5), h, w) if lights and torch.is_tensor(ws) else torch.zeros_like(d)


def shafts(x, d, lights, fog, t, steps=26):
    """light smeared away from each lamp; only what is bright and far enough shines, so figures cut the beam"""
    h, w = x.shape[-2:]
    H, W = h // 2, w // 2
    small = size(x, H, W)
    ys, xs = torch.meshgrid(torch.linspace(-1, 1, H, device=DEV), torch.linspace(-1, 1, W, device=DEV), indexing="ij")
    out = 0
    far = size((1 - d).clamp(0, 1), H, W)
    for lx, ly, r, c, k, *kind in lights:
        px, py = lx * 2 - 1, ly * 2 - 1
        rad = (((xs - px) * .5625) ** 2 + (ys - py) ** 2).sqrt()
        if kind[:1] == ["win"]:                                    # moonlight through a window: a wide beam with soft bars
            dx, dy = kind[1] * .5625, kind[2]
            q = math.hypot(dx, dy); dx, dy = dx / q, dy / q
            along, side = (xs - px) * .5625 * dx + (ys - py) * dy, (xs - px) * .5625 * dy - (ys - py) * dx
            u = side / (r * 2 + .16 * along.clamp(min=0) + 1e-3)
            bars = .62 + .38 * torch.sin(u * 7.5 + .25 * math.sin(t * .4)) * torch.cos(u * 3.1 + 1 + .15 * math.sin(t * .27))
            b = torch.exp(-(u.abs() * 1.05) ** 4) * bars * torch.exp(-.55 * along.clamp(min=0)) * (along > 0)
            out = out + b[None, None] * (.25 + .75 * far) * k * .30 * torch.tensor(c, device=DEV).view(1, 3, 1, 1)
            continue
        near = torch.exp(-(rad / (2.4 * r)) ** 2)[None, None]
        src = ((lum(small) - .30) * 2.0).clamp(0, 1) * near
        acc, wt = 0, 0
        for i in range(steps):
            f = i / steps * .92
            g = torch.stack([xs + (px - xs) * f, ys + (py - ys) * f], -1)[None]
            a = .955 ** i
            acc, wt = acc + a * F.grid_sample(src, g, align_corners=False), wt + a
        fall = torch.exp(-1.5 * rad)[None, None]
        out = out + acc / wt * fall * k * torch.tensor(c, device=DEV).view(1, 3, 1, 1) * 2.6
    out = size(blur(out, 3), h, w)
    return out * (.35 + 1.1 * fog)


def skin(x, power):
    """light travels under the skin: red far, green a little, blue not at all"""
    r, g, b = x[:, :1], x[:, 1:2], x[:, 2:3]
    m = ((r - g) * 9).clamp(0, 1) * ((g - b) * 9 + .25).clamp(0, 1) * ((r - .33) * 4).clamp(0, 1) * ((1.75 - r / (g + .02)) * 4).clamp(0, 1)
    m = blur(m, 3)
    norm = blur(m, 12) + 1e-3
    red, gre = blur(r * m, 12) / norm, blur(g * m, 5) / (blur(m, 5) + 1e-3)
    y = torch.cat([torch.maximum(r, .35 * r + .65 * red), .72 * g + .28 * gre, b], 1)
    y = y * y.new_tensor([1.05, .985, .95]).view(1, 3, 1, 1)
    return x + (y - x) * m * power


def mirror(x, d, fog, fl, t):
    """the picture above the contact line, turned over onto the floor; long and soft like on wet asphalt"""
    h, w = x.shape[-2:]
    L = fl["line"]
    ys = torch.linspace(0, 1, h, device=DEV)
    top = fl.get("top", L)
    rp = fl.get("ripple", 1.5) / h
    wob = (fog[0, 0] - .5) * rp * 14 + torch.sin(ys * 260 + t * 5)[:, None] * rp * .5
    gy = (2 * L - ys)[:, None] + wob
    gx = torch.linspace(0, 1, w, device=DEV)[None] + wob * .8
    g = torch.stack([gx.expand(h, w) * 2 - 1, gy.expand(h, w) * 2 - 1], -1)[None]
    img = F.grid_sample(x, g, align_corners=False, padding_mode="border")
    r = fl.get("rough", 6)
    img = F.avg_pool2d(F.pad(img, (1, 1, 2 * r, 2 * r), mode="replicate"), (4 * r + 1, 3), 1)
    # what is floor: as near as the floor should be at this height (taken from the quiet columns), not nearer
    ramp = torch.quantile(d[0, 0], .35, dim=1, keepdim=True)
    ramp = blur(ramp.expand(h, w)[None, None], 14)
    m = (1 - ((d - ramp).abs() - .10).clamp(0, .12) / .12) * ((ys[:, None] - top) * 14).clamp(0, 1)
    m = blur(m, 3)
    fres = (1.15 - .5 * ((ys[:, None] - top) / (1 - top + 1e-3)).clamp(0, 1))
    return img * m * fres * fl["power"] * (.55 + .9 * fog)


def motion(g, flow, power=.5, n=9):
    """180 degree shutter: every point smeared along its own path"""
    big = float(np.percentile(np.hypot(flow[..., 0], flow[..., 1]), 99.5))
    if big < 2.5:
        return g
    h, w = g.shape[:2]
    f = cv2.resize(cv2.GaussianBlur(flow, (0, 0), 2), (w, h))
    mag = np.hypot(f[..., 0], f[..., 1])
    f *= np.minimum(1, 26 / (mag + 1e-3))[..., None]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    acc = np.zeros((h, w, 3), np.uint16)
    for i in range(n):
        s = (i / (n - 1) - .5) * power
        acc += cv2.remap(g, xx + f[..., 0] * s, yy + f[..., 1] * s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return ((acc + n // 2) // n).astype(np.uint8)


class Particles:
    def __init__(s, sc, h, w, seed=5):
        r = np.random.default_rng(seed)
        s.h, s.w, s.sc = h, w, sc
        n = sc.get("dust", 0)
        s.d = r.random((n, 6))
        m = sc.get("rain", 0)
        s.r = r.random((m, 5))
        s.r[:, 2] = s.r[:, 2] ** 1.6                              # a few near drops, many far ones

    def layers(s, t, depth):
        """(back, front): grey pictures 0..255; back ones go behind the figures"""
        h, w = s.h, s.w
        back, front = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8)
        for x, y, z, a, b, c in s.d:
            px = (x + .035 * math.sin(t * (.25 + .4 * a) + 6.3 * b) + .012 * t * (a - .4)) % 1 * w
            py = (y - .010 * t * (.4 + c) + .02 * math.sin(t * .5 + 6.3 * c)) % 1 * h
            tw = .35 + .65 * (.5 + .5 * math.sin(t * (1 + 2 * b) + 9 * a)) ** 2
            rr = 1.2 + 2.6 * z ** 3
            cv2.circle(front if z > .55 else back, (int(px * 8), int(py * 8)), int(rr * 8), int(190 * tw), -1, cv2.LINE_AA, 3)
        fl = s.sc.get("floor") or {}
        for x, y, z, a, b in s.r:
            v = 1.5 + 1.6 * z
            q = y + v * t
            py, k = q % 1, int(q)
            px = (x + .37 * k * a) % 1
            ln = .022 + .05 * z
            p0 = (int((px + .10 * ln) * w * 8), int((py * 1.1 - ln) * h * 8)); p1 = (int(px * w * 8), int(py * 1.1 * h * 8))
            cv2.line(front if z > .5 else back, p0, p1, int(46 + 74 * z), 1 if z < .75 else 2, cv2.LINE_AA, 3)
            if fl and a > .35:                                     # splash rings on the wet floor
                ph = (t * 2.2 + b * 7) % 1
                c = int(t * 2.2 + b * 7)
                sx = (x * 7.13 + c * .391) % 1; sy = fl["top"] + .03 + (1 - fl["top"]) * ((b * 5.7 + c * .273) % 1)
                R = (5 + 26 * (sy - fl["top"]) / (1 - fl["top"])) * (.25 + ph)
                cv2.ellipse(back, (int(sx * w * 8), int(sy * h * 8)), (int(R * 8), int(R * 2.4)), 0, 0, 360, int(120 * (1 - ph) ** 1.5), 1, cv2.LINE_AA, 3)
        return back, front


def grade(x, t, power=1.0, seed=[0]):
    h, w = x.shape[-2:]
    s = size(x, h // 4, w // 4)
    hot = ((lum(s) - .62) * 2.4).clamp(0, 1) * s
    bloom = blur(hot, 7) * .22 + blur(hot, 26) * .20
    hal = blur(hot[:, :1], 14) * x.new_tensor([.10, .025, .0]).view(1, 3, 1, 1)
    x = x + size(bloom + hal, h, w) * power
    l = lum(x)
    sh, hi = (1 - l * 3.2).clamp(0, 1), ((l - .35) * 1.8).clamp(0, 1)
    x = x + power * (sh * x.new_tensor([-.004, .003, .014]).view(1, 3, 1, 1) + hi * x.new_tensor([.014, .003, -.012]).view(1, 3, 1, 1))
    x = x.clamp(min=0)
    x = x * (1 + .10 * power * (x - .32)) / (1 + .06 * power * (x - .5).clamp(min=0))
    x = torch.where(x > .82, .82 + .18 * torch.tanh((x - .82) / .18), x)              # soft shoulder: lamps never clip
    ys, xs = torch.linspace(-1, 1, h, device=DEV)[:, None], torch.linspace(-1, 1, w, device=DEV)[None]
    x = x * (1 - .20 * power * ((xs * .8) ** 2 + (ys * .85) ** 2).clamp(0, 2) ** 1.4)
    return x


class Light:
    def __init__(s, sc, first, w=1080, h=1920):
        s.sc, s.W, s.H, s.w, s.h = sc, w, h, w // 2, h // 2
        s.depth, s.noise, s.sky, s.par = Depth(first), Noise(s.h // 2, s.w // 2), Sky(sc["sky"]), Particles(sc, h, w)
        s.dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
        s.prev = s.d = None
        rs = np.random.default_rng(1)
        s.grain = [T(cv2.GaussianBlur(rs.normal(0, 1, (h, w)).astype(np.float32), (0, 0), .8))[None, None] for _ in range(4)]
        s.n = 0

    def flow(s, g):
        q = cv2.cvtColor(cv2.resize(g, (270, 480), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        f = np.zeros((480, 270, 2), np.float32) if s.prev is None else s.dis.calc(s.prev, q, None) * 4
        s.prev = q
        if np.percentile(np.hypot(f[..., 0], f[..., 1]), 50) > 22:      # a cut, not a movement
            f[:] = 0
        return f

    @torch.inference_mode()
    def __call__(s, g, t):
        sc = s.sc
        g = motion(g, s.flow(g), sc.get("shutter", .5))
        if s.n % 2 == 0 or s.d is None:
            d = s.depth(g, s.h, s.w)
            s.d = d if s.d is None else .35 * s.d + .65 * d
        s.n += 1
        d = s.d
        X = T(g[..., ::-1]).permute(2, 0, 1)[None].float() / 255
        x = F.avg_pool2d(X, 2)
        fog = size(s.noise.at(t), s.h, s.w)
        fog = ((fog - .30) * 2.4).clamp(0, 1)
        # 1. light on the surfaces: a soft gain map, so that the ink lines and the texture stay sharp
        occ, shd = ao(d), shadows(d, sc["lights"])
        gain = (1 - sc["ao"] * occ) * (1 - sc["shadow"] * shd)
        n = normals(d)
        env = s.sky.light(n)
        lamp = 0
        ys, xs = torch.meshgrid(torch.linspace(0, 1, s.h, device=DEV), torch.linspace(0, 1, s.w, device=DEV), indexing="ij")
        for lx, ly, r, c, k, *kind in sc["lights"]:
            vx, vy = (lx - xs) * .5625, ly - ys
            dist = (vx * vx + vy * vy + .012).sqrt()
            face = ((n[:, :1] * vx + n[:, 1:2] * vy) / dist + .15).clamp(0, 1)
            if kind[:1] == ["back"]:                               # from behind: only the edges and the far things catch it
                face = face * (1 - n[:, 2:3]).clamp(0, 1) * 1.6 * (1 - .5 * d)
            lamp = lamp + face * torch.exp(-(1.1 if kind[:1] == ["win"] else 2.0) * dist) * k * torch.tensor(c, device=DEV).view(1, 3, 1, 1)
        soft = (1.25 - lum(x)).clamp(.35, 1)                        # bright paint has less room to get brighter
        K = gain * (1 + (1.05 * lamp * (1 - .6 * shd) + .55 * env) * soft)
        y = skin(x, sc["skin"])
        add = (y - x)
        if sc.get("floor"):
            add = add + mirror(x, d, fog, sc["floor"], t)
        # 2. light in the air
        far = (1 - d) ** 1.5
        beam = shafts(x, d, sc["lights"], fog, t)
        hz = s.sky.hor * far * fog * sc["haze"]
        if sc.get("clouds"):                                       # the sky itself: rolling cloud, lit from the horizon
            c2 = size(s.noise.at(t * .55 + 40, dx=.05, dy=.004), s.h, s.w)
            c2 = ((c2 - .40) * 3.2).clamp(0, 1) * (1 - ys * 2.6).clamp(0, 1) * ((.16 - d) * 9).clamp(0, 1)
            hz = hz + blur(c2, 4) * sc["clouds"] * (s.sky.top * (1 - ys * 2).clamp(0, 1) * 1.4 + s.sky.hor * (ys * 2.4).clamp(0, 1))
        air = beam * (.12 + .88 * far) + hz
        Y = X * size(K, s.H, s.W) + size(add, s.H, s.W)
        # 3. particles, lit by the beams
        if len(s.par.d) or len(s.par.r):
            b, f = s.par.layers(t, d)
            fig = size(((d - blur(d, 40) * .4 - .30) * 5).clamp(0, 1), s.H, s.W)
            p = T(b)[None, None].float() / 255 * (1 - fig) + T(f)[None, None].float() / 255
            lit = size(blur(air, 10) + .0, s.H, s.W)
            tint = (lit * 4.0 + X.new_tensor([.26, .20, .13]).view(1, 3, 1, 1)) if len(s.par.d) else (lit * 1.5 + X.new_tensor([.26, .30, .38]).view(1, 3, 1, 1))
            Y = Y + p * tint
        air = size(air, s.H, s.W)
        Y = Y + air * (1 - .55 * Y.clamp(0, 1))
        Y = grade(Y, t, sc.get("grade", 1.0))
        Y = Y + s.grain[s.n % 4] * .010
        return (Y[0].clamp(0, 1) * 255 + .5).byte().permute(1, 2, 0).cpu().numpy()[..., ::-1]


def writer(path, w=1080, h=1920, fps=60):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps),
                             "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    opt = lambda k, v: float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else v
    src, out, name = a[:3]
    sc = json.load(open(name)) if name.endswith(".json") else SCENES[name]
    v = cv2.VideoCapture(src)
    fps = v.get(cv2.CAP_PROP_FPS)
    i0, n = int(opt("--from", 0) * fps), int(opt("--len", 1e4) * fps)
    v.set(cv2.CAP_PROP_POS_FRAMES, i0)
    L, W = None, writer(out, fps=int(round(fps)))
    for i in range(n):
        ok, g = v.read()
        if not ok:
            break
        L = L or Light(sc, g)
        W.stdin.write(L(g, (i0 + i) / fps + sc.get("t0", 3.0)).tobytes())
    W.stdin.close(); W.wait()


if __name__ == "__main__":
    main()
