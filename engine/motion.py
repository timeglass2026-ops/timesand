"""TimeGlass motion: pose-to-pose animation like hand-made explainer stickman videos.

Not sine waves: every action is a set of key poses with easing in and out, anticipation before big moves,
overshoot and settle after them, arms that lag behind the body (follow-through), and a per-person random
phase and tempo so nobody moves in sync like a robot.

Poses use the engine's angles: torso 180 = upright, limbs 0 = straight down, positive = towards the facing
direction. Thigh/shin and upper arm/forearm angles are absolute.
"""
import math

KEYS = ("torso", "head", "lth", "rth", "lsh", "rsh", "lua", "rua", "lfa", "rfa")


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)


def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x); return x ** 3


def spring(x, k=7.0, w=10.0):
    """0 -> 1 with a natural overshoot and settle"""
    if x <= 0: return 0.0
    return 1 - math.exp(-k * x) * math.cos(w * x)


def noise(t, seed=0.0):
    """smooth, never-repeating wobble in about [-1, 1]"""
    return (math.sin(t * 1.13 + seed * 3.1) * 0.5 + math.sin(t * 2.71 + seed * 1.7) * 0.3
            + math.sin(t * 0.47 + seed * 5.3) * 0.2)


def mix(a, b, u):
    return {k: a[k] + (b[k] - a[k]) * u for k in KEYS}


def P(torso=180, head=0, lth=3, rth=-3, lsh=3, rsh=-3, lua=6, rua=-4, lfa=12, rfa=4):
    return dict(torso=torso, head=head, lth=lth, rth=rth, lsh=lsh, rsh=rsh, lua=lua, rua=rua, lfa=lfa, rfa=rfa)


STAND = P()


def keyed(u, keys):
    """keys: [(u, pose, extra_dict)], sorted; smootherstep between neighbours. Returns pose, extras."""
    if u <= keys[0][0]:
        return dict(keys[0][1]), dict(keys[0][2])
    for (u0, p0, e0), (u1, p1, e1) in zip(keys, keys[1:]):
        if u <= u1:
            k = smooth((u - u0) / max(1e-6, u1 - u0))
            ex = {n: e0.get(n, 0.0) + (e1.get(n, 0.0) - e0.get(n, 0.0)) * k for n in set(e0) | set(e1)}
            return mix(p0, p1, k), ex
    return dict(keys[-1][1]), dict(keys[-1][2])


def person_seed(i, who):
    return (i * 0.618 + sum(map(ord, who)) * 0.013) % 1.0


# ------------------------------------------------------------------ locomotion
def walk(ph, s=1.0, heavy=0.0):
    """natural gait: knee flex only in swing, arms lag the legs, double-frequency bob (returns pose, bob)"""
    sn = math.sin(ph)
    def leg(p):
        th = 26 * math.sin(p)
        swing = max(0.0, math.cos(p))                      # leg travelling forward
        flex = 58 * swing ** 1.4 + 6
        return th, th - flex
    lth, lsh = leg(ph); rth, rsh = leg(ph + math.pi)
    lag = 0.45
    lua = -22 * math.sin(ph - lag); rua = -22 * math.sin(ph + math.pi - lag)
    lfa = lua + 14 + 16 * max(0.0, math.sin(ph - lag)); rfa = rua + 14 + 16 * max(0.0, math.sin(ph + math.pi - lag))
    pose = P(torso=175 - 4 * heavy + 1.5 * math.cos(2 * ph), head=4 - 1.5 * math.cos(2 * ph),
             lth=lth, rth=rth, lsh=lsh, rsh=rsh, lua=lua, rua=rua, lfa=lfa, rfa=rfa)
    bob = -7 * s * (0.5 + 0.5 * math.cos(2 * ph))
    return pose, bob


def run(ph, s=1.0):
    def leg(p):
        th = 42 * math.sin(p) + 10
        swing = max(0.0, math.cos(p))
        flex = 110 * swing ** 1.2 + 14
        return th, th - flex
    lth, lsh = leg(ph); rth, rsh = leg(ph + math.pi)
    lag = 0.35
    lua = -48 * math.sin(ph - lag); rua = -48 * math.sin(ph + math.pi - lag)
    pose = P(torso=163 + 2 * math.cos(2 * ph), head=10, lth=lth, rth=rth, lsh=lsh, rsh=rsh,
             lua=lua, rua=rua, lfa=lua + 92, rfa=rua + 92)
    bob = -16 * s * abs(math.cos(ph)) + 4 * s
    return pose, bob


# ------------------------------------------------------------------ actions
CROUCH = P(torso=164, head=10, lth=58, rth=50, lsh=-38, rsh=-44, lua=-40, rua=-48, lfa=-20, rfa=-28)
LAUNCH = P(torso=182, head=-6, lth=-4, rth=-10, lsh=-8, rsh=-16, lua=150, rua=160, lfa=170, rfa=178)
TUCK = P(torso=178, head=-10, lth=40, rth=30, lsh=-30, rsh=-40, lua=165, rua=-165, lfa=178, rfa=-178)
LAND = P(torso=168, head=8, lth=48, rth=42, lsh=-30, rsh=-36, lua=60, rua=-55, lfa=80, rfa=-70)


def jump(t, s, seed, speed=1.0):
    per = 1.15 / speed
    u = ((t + seed * per) % per) / per
    pose, ex = keyed(u, [(0.0, STAND, {"y": 0}), (0.2, CROUCH, {"y": 34}), (0.3, LAUNCH, {"y": -40}),
                         (0.5, TUCK, {"y": -150}), (0.68, LAUNCH, {"y": -40}), (0.76, LAND, {"y": 28}),
                         (1.0, STAND, {"y": 0})])
    y = ex["y"]
    if 0.3 <= u <= 0.76:                                    # real ballistic arc while in the air
        a = (u - 0.26) / 0.5
        y = -170 * 4 * a * (1 - a) + 20
    return pose, y * s


def cheer(t, s, seed, speed=1.0):
    up = spring(t * 2.4)                                    # arms shoot up, overshoot, settle
    beat = 0.5 / speed
    u = ((t + seed * beat) % beat) / beat
    hit = math.exp(-u * 6)                                  # every beat: a little pump
    base = mix(STAND, P(torso=182, head=-12, lth=8, rth=-8, lsh=4, rsh=-14, lua=150, rua=-150, lfa=168, rfa=-168), up)
    base["lua"] += 22 * hit; base["rua"] -= 22 * hit; base["lfa"] += 14 * hit; base["rfa"] -= 14 * hit
    base["head"] -= 8 * hit
    return base, (-22 * hit + 10 * (1 - hit) * 0) * s - 6 * s * (1 - up)


def dance(t, s, seed, speed=1.0):
    beat = 0.46 / speed
    tb = t + seed * 2 * beat
    n = int(tb // beat); u = (tb % beat) / beat
    A = P(torso=188, head=10, lth=22, rth=-6, lsh=-6, rsh=-6, lua=120, rua=-30, lfa=170, rfa=40, )
    B = P(torso=172, head=-10, lth=6, rth=-22, lsh=6, rsh=6, lua=30, rua=-120, lfa=-40, rfa=-170)
    a, b = (A, B) if n % 2 == 0 else (B, A)
    k = smooth(u / 0.45)                                    # snap into the pose, then hold (pose-to-pose)
    pose = mix(a, b, k)
    bounce = math.exp(-u * 7)
    return pose, (-24 * smooth(min(1, u * 2)) * (1 - u) + 10 * bounce) * s, 16 * math.sin((n + k) * math.pi) * s


def laugh(t, s, seed):
    per = 1.6
    u = ((t + seed * per) % per) / per
    burst = math.sin(clamp(u / 0.75) * math.pi) ** 0.7
    shake = math.sin(t * 31 + seed * 9) * burst
    pose = P(torso=188 - 26 * burst * (0.5 + 0.5 * math.sin(u * 2)), head=-22 * burst + 4 * shake,
             lth=4, rth=-6, lsh=4, rsh=-6, lua=22 + 10 * burst, rua=60 + 50 * burst, lfa=100, rfa=96 + 60 * burst)
    pose["torso"] += 3 * shake
    return pose, -6 * burst * s * abs(shake)


def throw(t, s, seed, catch=False, speed=1.0):
    per = 1.3 / speed
    u = ((t + (0.5 if catch else 0.0) * per) % per) / per
    if not catch:
        pose, _ = keyed(u, [(0.0, P(), {}), (0.28, P(torso=170, head=6, lth=-14, rth=20, lsh=-14, rsh=10, lua=20, rua=-120, lfa=40, rfa=-160), {}),
                            (0.38, P(torso=188, head=-6, lth=24, rth=-10, lsh=10, rsh=-30, lua=-20, rua=130, lfa=0, rfa=120), {}),
                            (0.55, P(torso=184, head=-4, lth=18, rth=-10, lsh=8, rsh=-24, lua=-10, rua=90, lfa=10, rfa=70), {}),
                            (1.0, P(), {})])
    else:
        pose, _ = keyed(u, [(0.0, P(), {}), (0.6, P(torso=178, lua=40, rua=70, lfa=90, rfa=110), {}),
                            (0.78, P(torso=176, lth=16, rth=-10, lsh=-10, rsh=-26, lua=60, rua=86, lfa=110, rfa=128), {}),
                            (0.9, P(torso=170, lth=30, rth=20, lsh=-20, rsh=-24, lua=40, rua=50, lfa=80, rfa=90), {}),
                            (1.0, P(), {})])
    return pose


def idle(t, s, seed, base=None):
    """alive standing: breathing, weight shift, small head looks, relaxed arms that sway with the body"""
    p = dict(base or STAND)
    sh = noise(t * 0.6, seed)
    p["torso"] += 1.6 * math.sin(t * 1.7 + seed * 6) + 1.2 * sh
    p["head"] += 5 * noise(t * 0.35, seed + 2)
    p["lth"] += 3 * sh; p["rth"] += 3 * sh; p["lsh"] += 2 * sh; p["rsh"] += 2 * sh
    p["lua"] += 3 * noise(t * 0.9, seed + 4); p["rua"] += 3 * noise(t * 0.9, seed + 5)
    p["lfa"] = p["lua"] + (p["lfa"] - (base or STAND)["lua"]) + 4 * noise(t, seed + 6)
    p["rfa"] = p["rua"] + (p["rfa"] - (base or STAND)["rua"]) + 4 * noise(t, seed + 7)
    return p, 1.5 * s * math.sin(t * 1.7 + seed * 6), 3 * s * sh


def settle_in(t, pose_from, pose_to, dur=0.45):
    """first moments of a shot: arrive in the pose with a spring, not already frozen in it"""
    return mix(pose_from, pose_to, clamp(spring(t / dur * 0.9, 6, 9)))


# ------------------------------------------------------------------ more activities (owner 2026-11-29 23:26:
# "every video: different events, different places")
def _sway(t, seed, a=1.0):
    return a * math.sin(t * 1.6 + seed * 6) + 0.6 * a * noise(t * 0.5, seed)


def wave(t, s, seed, speed=1.0):
    up = spring(t * 2.2)
    w = math.sin(t * 9 * speed + seed * 3)
    p = mix(STAND, P(torso=182, head=4, lua=4, rua=150, lfa=10, rfa=170), up)
    p["rfa"] += 26 * w * up
    p["torso"] += _sway(t, seed)
    return p, -4 * s * max(0.0, w) * up


def clap(t, s, seed, speed=1.0):
    per = 0.42 / speed
    u = ((t + seed * per) % per) / per
    hit = math.exp(-u * 8)
    p = P(torso=184, head=6, lua=70, rua=70, lfa=110 - 34 * hit, rfa=150 + 34 * hit)
    return p, -10 * s * hit


def hug(t, s, seed, speed=1.0):
    k = spring(t * 1.6)
    p = mix(STAND, P(torso=172, head=-10, lth=8, rth=-6, lua=80, rua=96, lfa=150, rfa=160), k)
    p["torso"] += 2.5 * math.sin(t * 2.0 + seed) * k               # rocking together
    return p, 0.0


def point(t, s, seed, speed=1.0):
    k = spring(t * 2.0)
    p = mix(STAND, P(torso=176, head=8, lua=4, rua=112, lfa=10, rfa=118), k)
    p["rua"] += 3 * math.sin(t * 2.5 + seed)
    return p, 0.0


def read(t, s, seed, speed=1.0):
    p = P(torso=176, head=-20, lua=34, rua=30, lfa=118, rfa=112)
    flip = max(0.0, math.sin(t * 0.9 + seed * 4)) ** 12           # now and then a page turns
    p["rfa"] += 30 * flip; p["head"] += 2 * noise(t * 0.4, seed)
    return p, 0.0


def fish(t, s, seed, speed=1.0):
    bite = max(0.0, math.sin(t * 0.8 + seed * 2)) ** 10
    p = P(torso=176, head=-2, lua=60, rua=66, lfa=118 + 18 * bite, rfa=124 + 18 * bite)
    p["torso"] += _sway(t, seed, 1.2)
    return p, 0.0


def guitar(t, s, seed, speed=1.0):
    strum = math.sin(t * 8 * speed + seed * 5)
    p = P(torso=178, head=-8 + 4 * math.sin(t * 2), lua=40, rua=22, lfa=104, rfa=70 + 20 * strum)
    return p, -3 * s * abs(math.sin(t * 4 * speed))


def kite_fly(t, s, seed, speed=1.0):
    tug = math.sin(t * 2.1 + seed * 3)
    p = P(torso=186, head=18, lth=8, rth=-10, lua=20, rua=146 + 8 * tug, lfa=40, rfa=160 + 10 * tug)
    return p, 0.0


def dig(t, s, seed, speed=1.0):
    per = 1.4 / speed
    u = ((t + seed * per) % per) / per
    pose, _ = keyed(u, [(0.0, P(torso=176, head=-10, lua=40, rua=60, lfa=40, rfa=60), {}),
                        (0.35, P(torso=150, head=-24, lth=24, rth=-4, lua=30, rua=40, lfa=20, rfa=30), {}),
                        (0.6, P(torso=166, head=-14, lth=10, rth=-4, lua=70, rua=90, lfa=100, rfa=110), {}),
                        (1.0, P(torso=176, head=-10, lua=40, rua=60, lfa=40, rfa=60), {})])
    return pose, 0.0


def cook(t, s, seed, speed=1.0):
    st = math.sin(t * 5 * speed + seed)
    p = P(torso=172, head=-16, lua=40, rua=54 + 6 * st, lfa=90, rfa=100 + 14 * math.cos(t * 5 * speed + seed))
    p["torso"] += _sway(t, seed, 0.8)
    return p, 0.0


def paint(t, s, seed, speed=1.0):
    br = math.sin(t * 3.2 * speed + seed * 2)
    p = P(torso=178, head=-4, lua=10, rua=84 + 16 * br, lfa=40, rfa=120 + 20 * br)
    return p, 0.0


def skate(ph, s=1.0):
    g = math.sin(ph)
    p = P(torso=166, head=-6, lth=18 + 20 * g, rth=-8 - 20 * g, lsh=10 + 14 * g, rsh=-20 - 10 * g,
          lua=-30 + 50 * g, rua=30 - 50 * g, lfa=-10 + 60 * g, rfa=50 - 60 * g)
    return p, -8 * s * abs(math.cos(ph))


def bike(ph, s=1.0):
    a = math.sin(ph); b = math.cos(ph)
    p = P(torso=158, head=-8, lth=70 + 30 * a, rth=70 - 30 * a, lsh=10 + 30 * b, rsh=10 - 30 * b,
          lua=58, rua=58, lfa=88, rfa=88)
    return p, 0.0


SIT_GROUND = P(torso=172, head=-2, lth=84, rth=80, lsh=70, rsh=66, lua=-20, rua=24, lfa=-6, rfa=70)


def sit_ground(t, s, seed, speed=1.0):
    p = dict(SIT_GROUND)
    p["torso"] += _sway(t, seed, 1.2)
    p["head"] += 6 * noise(t * 0.4, seed)
    return p, 0.0


def blow(t, s, seed, speed=1.0):
    """leans in and blows out the candles"""
    per = 2.6
    u = ((t + seed) % per) / per
    k = math.sin(clamp(u / 0.7) * math.pi)
    p = P(torso=176 - 22 * k, head=-12 * k, lua=10, rua=-10, lfa=60, rfa=40)
    return p, 0.0
