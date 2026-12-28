"""film3d.adat: a film as data (films/NAME.json): reading, timeline, sounds that follow from the data, and the check of the text.  No Blender in here.

Shots are numbered 100 * no + 1, 2, 3 ...  "beats" in a shot makes several short shots out of one (years flying by).  All words of the format: GYARTAS.md"""
import copy
import glob
import json
import math
import os

from helyek import PLACES

HERE = os.path.dirname(os.path.abspath(__file__)); FILMS = os.path.join(HERE, "films"); FPS, LEAD, TAIL = 60, .05, .12
LOOKS = ("grandpa", "midgrandpa", "oldgrandpa", "lady", "ladyteal", "ladygold", "ladyold", "bride", "nurse", "waitress", "teacher", "daughter", "girl", "wintergirl", "schoolgirl", "kid", "boyone", "boytwo", "smallboy", "brother", "flash", "oldflash", "worker", "mover", "driver", "fisher", "soldier", "usher", "conductor",
         "barber", "doctor", "boss", "farmer", "groom", "oldman", "priest", "cook", "coach", "player")
FEEL = ("calm", "happy", "joy", "proud", "tender", "sad", "cry", "shock", "wonder", "angry", "puzzled", "scared", "tired", "firm", "sly", "moved", "hope", "asleep")
HANDS = ("rest", "hips", "crossed", "chin", "mouth", "heart", "up", "open", "behind", "phone", "salute", "read", "lap", "fist", "hat", "table", "pockets", "head", "pray", "arms", "belly")
POSES = ("stand", "sit", "kneel", "crouch", "bed", "edge", "floor", "boss")
KINDS = ("jar", "gift", "cardboard", "shoebox", "book", "frame", "ball", "baseball", "glove", "cup", "phone", "dialphone", "handset", "key", "watch", "flowers", "suitcase", "hat", "cake", "bear", "radio", "recorder", "umbrella", "medal", "wrench", "hammer", "brush", "money", "twenty", "whisky", "plane", "lantern", "baby", "lion", "can",
         "lunchbox", "note", "letter", "card", "ticket", "bill", "list", "photo", "calendar", "sign", "badge", "exam", "log", "plate", "popcorn", "ring", "bat", "cane", "guitar", "blanket", "tv", "coins", "bag", "safe", "tree", "fuse", "shoe", "scrub")
ORDERS = dict(feel=1, look=1, hands=1, walk=2, turn=1, nod=0, shake=0, sigh=0, shrug=0, wave=0, clap=0, laugh=0, sob=0, gasp=0, wipe=0, jump=0, say=0, rise=0, sit=0, down=0, step=2, lean=1, touch=1, hug=1, hold_hands=1, reach=1, write=1, free=0, foot=0, tie=1)
STATES = ("in", "read", "show", "up", "low", "ear", "on", "throw", "drop", "pin")
SIZES = ("close", "medium", "full", "wide", "thing"); MOVES = ("hold", "push", "pull", "rise", "sink", "orbit", "side", "follow")
OVERS = dict(plate=3, count=6, say=4, tag=4, title=3, big=3, strike=3, zzz=3, end=2, flakes=2, name=3, duel=4)
FXS = ("burst", "snow", "rain", "leaves", "dust", "fireflies", "steam", "breath", "flash", "dark", "glow", "petals")
THEMES = ("szulok", "testverek", "hazassag", "gyerek", "nagyszulo", "barat", "munka", "penz", "befektetes", "idegen")


def names(all_=False):
    """films in the folder; the ones that begin with _ are tests"""
    n = sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(FILMS, "*.json"))); return n if all_ else [x for x in n if x[0] != "_"]


def read(name):
    f = json.load(open(os.path.join(FILMS, name + ".json"), encoding="utf8")); f["name"] = name; return f


def number(no):
    """film number -> its data"""
    for n in names(True):
        f = read(n)
        if f.get("no") == no:
            return f
    raise SystemExit("nincs film %d szammal a films mappaban" % no)


def expand(f):
    """[(number of the shot, shot as data, index of the author's shot)]"""
    out = []
    for j, s in enumerate(f["shots"]):
        if not s.get("beats"):
            out.append((s, j)); continue
        for m, b in enumerate(s["beats"]):
            q = {k: copy.deepcopy(v) for k, v in s.items() if k != "beats"}; q["opts"] = {**q.get("opts", {}), **b.get("opts", {})}
            for k in ("place", "sec", "camera", "cast", "things", "over", "sound", "fx"):
                if k in b:
                    q[k] = b[k]
            if "place" in b and "opts" not in b:
                q["opts"] = {}
            for c in q.get("cast", []):
                c["look"] = b.get("looks", {}).get(c["who"], c.get("look")) or None
            q["beat"] = m; out.append((q, j))
    return [(100 * f["no"] + i + 1, s, j) for i, (s, j) in enumerate(out)]


def of(k):
    f = number(k // 100); return f, next(s for q, s, _ in expand(f) if q == k)


def frames(s):
    return int(round((LEAD + s["sec"] + TAIL) * FPS))


def cut_of(f):
    """-> SHOTS, STARTS for cut.py"""
    E = expand(f); shots = [(k, LEAD, round(s["sec"] * FPS) / FPS, 1) for k, s, _ in E]; t, first = 0.0, {}
    for (k, _, d, _), (_, _, j) in zip(shots, E):
        first.setdefault(j + 1, t); t += round(d * FPS) / FPS
    return shots, [round(first[l["shot"]] + l.get("at", .03), 3) for l in f["lines"]]


def look_of(f, s, c):
    v = c.get("look") or f["cast"][c["who"]]; return dict(v) if isinstance(v, dict) else dict(look=v)


# ------------------------------------------------------------------ what is heard because of what is seen
def walk_steps(o, k=1.0):
    """seconds at which the feet touch the ground"""
    t, pts, t1 = o[0], o[2], o[3]; run = o[4] if len(o) > 4 and isinstance(o[4], (int, float)) else 0.0
    if isinstance(pts, str) or (pts and isinstance(pts[0], (int, float))):
        pts = [pts]
    L = 1.0 * len(pts) if any(isinstance(p, str) for p in pts) else sum(math.dist(a[:2], b[:2]) for a, b in zip([(0, 0)] + pts, pts)); m = max(2, int(round((t1 - t) / (.50 if not run else .31)))); return [t + (t1 - t) * (i + .6) / m for i in range(m)]


def heard(f, s):
    """[(name, second, loudness, side)] that follow from the orders and the things of a shot"""
    out = []; st = "step_" + PLACES[s["place"]]["step"]
    for c in s.get("cast", []):
        for o in c.get("do", []):
            t, what = o[0], o[1]
            if what == "walk":
                out += [(st, x, .8, -.15 + .3 * (i % 2)) for i, x in enumerate(walk_steps(o))]
            elif what == "jump":
                out.append((st, t + .36, 1.3, 0))
            elif what in ("sit", "down"):
                out.append(("cloth", t + .5, 1, 0)); out.append(("thud", t + .75, .35, 0))
            elif what in ("rise", "hug", "turn"):
                out.append(("cloth", t + .1, .8, 0))
            elif what in ("sigh", "gasp", "sob"):
                out.append(("breath", t + .05, 1, 0))
            elif what == "clap":
                out.append(("claps", t + .2, 1, 0))
            elif what == "write":
                out.append(("write", t + .3, 1, 0))
    for h in s.get("things", []):
        snd = SOUND.get(h["kind"], "paper"); p = h.get("path", [])
        for j, q in enumerate(p):
            if j == 0 and q[0] <= 0:
                continue
            d = q[3].get("d", .4) if len(q) > 3 and isinstance(q[3], dict) else .4; out.append((snd, q[0] + (d - .04 if q[1] in ("on", "drop") else 0), 1.0 if q[1] in ("on", "drop") else .7, 0))
        for q in h.get("do", []):
            if q[1] in ("open", "out", "grow", "pull", "tie", "untie"):
                out.append((dict(open="metal" if h["kind"] == "safe" else "lid", out="breath", grow="magic", pull="metal", tie="cloth", untie="cloth")[q[1]], q[0], 1, 0))
    for o in s.get("over", []):
        if o[0] == "say":
            out.append(("pop", o[1], .6, 0))
        elif o[0] == "big":
            out += [("boom", o[1], 1, 0), ("whoosh", o[1] - .10, .8, 0)]
        elif o[0] == "strike":
            out.append(("scribble", o[1] + .1, 1, 0))
        elif o[0] == "end":
            out.append(("chime", o[1], 1, 0))
    for x in s.get("fx", []):
        if x[0] == "burst":
            out += [("flutter", x[1], 1, 0), ("whoosh", x[1] - .05, 1, 0)]
        elif x[0] == "flash":
            out.append(("thunder" if len(x) > 2 and x[2] == "storm" else "camera", x[1], 1, 0))
        elif x[0] == "breath":
            out.append(("breath", x[2], .6, 0))
    return out


SOUND = dict(jar="glass", gift="wood", cardboard="wood", shoebox="wood", ball="thud", baseball="thud", glove="cloth", cup="clink", phone="click", dialphone="ring", handset="click", key="keys", watch="tick", flowers="leaves", suitcase="wood", hat="cloth", cake="clink", bear="cloth", radio="click", recorder="click", umbrella="cloth",
             fuse="metal", shoe="cloth", scrub="scribble", coins="coin", bag="coin", safe="metal", tree="leaves", medal="coin", wrench="metal", hammer="metal", brush="scribble", whisky="clink", plane="metal", lantern="clink", baby="cloth", lion="metal", can="coin", lunchbox="metal", plate="clink", popcorn="leaves", ring="coin", bat="wood", cane="wood", guitar="wood", blanket="cloth", tv="click")
SOUNDS = ("paper", "glass", "wood", "thud", "cloth", "clink", "click", "ring", "keys", "tick", "leaves", "coin", "metal", "scribble", "step_wood", "step_stone", "step_grass", "step_sand", "step_tile", "step_carpet", "crunch", "breath", "claps", "cheer", "write", "lid", "pop", "boom", "whoosh", "chime", "flutter", "thunder", "camera",
          "bell", "doorbell", "knock", "door", "creak", "snore", "smash", "splash", "blub", "engine", "horn", "train", "projector", "heart", "bat", "applause", "magic", "laugh", "drum", "phone_ring", "monitor", "siren", "wind", "shutter", "cash")


# ------------------------------------------------------------------ the check of the text
def check(f):
    """-> (faults that stop the film, remarks)"""
    bad, note = [], []; w = bad.append
    for k in ("no", "title", "caption", "hashtags", "question", "theme", "cast", "lines", "shots"):
        if not f.get(k):
            w("hianyzik: %s" % k)
    if bad:
        return bad, note
    if not isinstance(f["no"], int) or f["no"] < 6:
        w("no: egesz szam, 6-tol felfele")
    if [n for n in names() if n != f.get("name") and read(n).get("no") == f["no"]]:
        w("a %d szam mar foglalt" % f["no"])
    if f["theme"] not in THEMES:
        w("theme: %s" % ", ".join(THEMES))
    if "invented" not in f["caption"].lower():
        w("caption: legyen benne, hogy kitalalt tortenet (invented story)")
    if len(f["title"]) > 60:
        w("title: legfeljebb 60 betu")
    for who, v in f["cast"].items():
        lk = v.get("look") if isinstance(v, dict) else v
        if lk not in LOOKS:
            w("cast %s: nincs ilyen szereplo-kinezet: %r. Vannak: %s" % (who, lk, ", ".join(LOOKS)))
    L = f["lines"]
    if not 6 <= len(L) <= 8:
        w("lines: 6-8 mondat kell, most %d" % len(L))
    for i, l in enumerate(L):
        n = len(l["say"].split())
        if n > 10:
            w("line %d: %d szo, legfeljebb 10" % (i + 1, n))
        if not 1 <= l.get("shot", 0) <= len(f["shots"]):
            w("line %d: nincs ilyen jelenet: %r" % (i + 1, l.get("shot")))
        if not l.get("opens") and i < len(L) - 1:
            note.append("line %d: nincs beirva, milyen kerdest nyit (opens)" % (i + 1))
    if L[0]["say"].rstrip().endswith("?") or L[0]["say"].lower().startswith(("hi", "hello", "today", "let me", "do you", "have you", "imagine")):
        w("line 1: furcsa teny kell az elejere, nem kerdes vagy koszones")
    if "???" in json.dumps(f["shots"]):
        w("meg ki kell tolteni a ??? helyeket (feliratok, zaro szavak)")
    if bad:
        return bad, note
    E = expand(f); tot = sum(s["sec"] for _, s, _ in E)
    if tot > 24.02:
        w("hossz: %.1f mp, legfeljebb 24" % tot)
    if tot < 17:
        note.append("hossz: csak %.1f mp" % tot)
    ps = []
    for k, s, j in E:
        a = "shot %d" % (j + 1) + ("/%d" % (s["beat"] + 1) if "beat" in s else ""); P = PLACES.get(s.get("place"))
        if not P:
            w("%s: nincs ilyen helyszin: %r. Vannak: %s" % (a, s.get("place"), ", ".join(PLACES))); continue
        ps.append(s["place"])
        for o, v in s.get("opts", {}).items():
            if o not in P["mit"]:
                w("%s: a(z) %s helyszinnek nincs ilyen valasztasa: %s (vannak: %s)" % (a, s["place"], o, ", ".join(P["mit"]) or "nincs"))
            elif o in ("ido", "bolt", "auto", "vonat", "szin", "aru", "anyag") and v not in P["mit"][o]:
                w("%s: %s = %r nem jo, lehet: %s" % (a, o, v, ", ".join(map(str, P["mit"][o]))))
        who, ids = [c["who"] for c in s.get("cast", [])], [h["id"] for h in s.get("things", [])]; all_ = set(who) | set(ids) | set(P["marks"]) | set(P["seats"])
        if len(set(who)) < len(who) or len(set(ids)) < len(ids) or set(who) & set(ids):
            w("%s: ket azonos nev" % a)
        ok = lambda x: isinstance(x, (list, tuple)) or x in all_
        for c in s.get("cast", []):
            b = "%s %s" % (a, c["who"])
            if c["who"] not in f["cast"]:
                w("%s: nincs a cast listaban" % b)
            if c.get("look") and c["look"] not in LOOKS:
                w("%s: nincs ilyen kinezet: %r" % (b, c["look"]))
            if c.get("seat") and c["seat"] not in P["seats"]:
                w("%s: nincs ilyen ules: %r (vannak: %s)" % (b, c["seat"], ", ".join(P["seats"]) or "nincs"))
            if c.get("pose") and c["pose"] not in POSES:
                w("%s: pose lehet: %s" % (b, ", ".join(POSES)))
            if isinstance(c.get("at"), str) and c["at"] not in P["marks"]:
                w("%s: nincs ilyen pont: %r (vannak: %s)" % (b, c["at"], ", ".join(P["marks"])))
            if not c.get("seat") and c.get("at") is None:
                w("%s: hol van? at vagy seat kell" % b)
            for o in c.get("do", []):
                if len(o) < 2 or o[1] not in ORDERS:
                    w("%s: ismeretlen utasitas %r (vannak: %s)" % (b, o, ", ".join(ORDERS))); continue
                if len(o) < 2 + ORDERS[o[1]]:
                    w("%s: hianyos utasitas %r" % (b, o)); continue
                if o[0] > s["sec"]:
                    w("%s: %r a jelenet vege utan van" % (b, o))
                if o[1] == "feel" and o[2] not in FEEL:
                    w("%s: feel lehet: %s" % (b, ", ".join(FEEL)))
                if o[1] == "hands" and o[2] not in HANDS:
                    w("%s: hands lehet: %s" % (b, ", ".join(HANDS)))
                if o[1] in ("touch", "hug", "hold_hands", "tie") and o[2] not in who:
                    w("%s: %s kit? %r nincs a jelenetben" % (b, o[1], o[2]))
                if o[1] in ("look", "reach", "write") and not (ok(o[2]) or o[2] in ("front", "down", "up", "left", "right", "away", "camera")):
                    w("%s: %s hova? %r nincs a jelenetben" % (b, o[1], o[2]))
            if len(c.get("do", [])) < 2:
                note.append("%s: alig csinal valamit (%d utasitas)" % (b, len(c.get("do", []))))
        for h in s.get("things", []):
            b = "%s %s" % (a, h["id"])
            if h.get("kind") not in KINDS:
                w("%s: nincs ilyen targy: %r (vannak: %s)" % (b, h.get("kind"), ", ".join(KINDS)))
            for q in h.get("path", []):
                if q[1] not in STATES:
                    w("%s: az allapot lehet: %s" % (b, ", ".join(STATES)))
                elif q[1] in ("in", "read", "show", "up", "low", "ear", "pin") and q[2] not in who:
                    w("%s: %r nincs a jelenetben" % (b, q[2]))
                elif q[1] == "throw" and not (isinstance(q[2], list) or q[2] in who or q[2] in P["marks"]):
                    w("%s: kinek vagy hova dobja? %r" % (b, q[2]))
                elif q[1] in ("on", "drop") and not (isinstance(q[2], list) or q[2] in P["marks"]):
                    w("%s: hova? %r (pontok: %s)" % (b, q[2], ", ".join(P["marks"])))
            if not h.get("path"):
                w("%s: hol van? path kell" % b)
        c = s.get("camera", {})
        if c.get("size", "medium") not in SIZES or c.get("move", "push") not in MOVES:
            w("%s: camera size: %s, move: %s" % (a, ", ".join(SIZES), ", ".join(MOVES)))
        for x in c.get("on", []) + ([c["shoulder"]] if c.get("shoulder") else []):
            if x not in all_:
                w("%s: camera: %r nincs a jelenetben" % (a, x))
        for o in s.get("over", []):
            if o[0] not in OVERS or len(o) < OVERS[o[0]]:
                w("%s: felirat rossz: %r (vannak: %s)" % (a, o, ", ".join(OVERS)))
            elif o[0] in ("say", "tag", "zzz") and o[3] not in who:
                w("%s: %s: %r nincs a jelenetben" % (a, o[0], o[3]))
        for o in s.get("sound", []):
            if o[0] not in SOUNDS:
                w("%s: nincs ilyen hang: %r (vannak: %s)" % (a, o[0], ", ".join(SOUNDS)))
        for o in s.get("fx", []):
            if o[0] not in FXS:
                w("%s: nincs ilyen hatas: %r (vannak: %s)" % (a, o[0], ", ".join(FXS)))
        if s["sec"] > 5.0:
            note.append("%s: %.1f mp hosszu egyetlen kamerabol" % (a, s["sec"]))
    if len(set(ps)) < (3 if set(ps) & {"ket_halom", "penzhegy", "telek", "homokora", "orlap"} else 4):
        note.append("csak %d kulonbozo helyszin, legalabb 4 kell a filmszeru hatashoz" % len(set(ps)))
    n = 0.0; b = []
    for _, s, _ in E:
        n += s["sec"]; b.append(n)
    if not [x for x in b if 3.4 <= x <= 6.2]:
        note.append("a 4-6. masodpercben nincs vagas: itt megy el a legtobb nezo, legyen valami uj")
    if not any("grandpa" in str(v) for v in f["cast"].values()):
        note.append("nincs Grandpa a filmben")
    sizes = [s.get("camera", {}).get("size", "medium") for _, s, _ in E if "beat" not in s]
    if any(x == y == z for x, y, z in zip(sizes, sizes[1:], sizes[2:])):
        note.append("harom egyforma kameraallas egymas utan (%s)" % ", ".join(sizes))
    return bad, note


# ------------------------------------------------------------------ the length of the shots from the length of the spoken lines
def busy(s):
    """until when something still happens in a shot"""
    t = [0.6]
    for c in s.get("cast", []):
        for o in c.get("do", []):
            t.append(o[3] if o[1] == "walk" and len(o) > 3 else o[0] + .45)
    for h in s.get("things", []):
        t += [q[0] + (q[3].get("d", .4) if len(q) > 3 and isinstance(q[3], dict) else .4) + .15 for q in h.get("path", []) if q[0] > 0]
    t += [o[1] + .7 for o in s.get("over", []) if isinstance(o[1], (int, float))] + [x[1] + .6 for x in s.get("fx", []) if x[0] in ("burst", "flash")]
    return max(t)


def retime(f, dur, gap=.12, slack=.35, top=24.0, tail=.60):
    """makes every shot as long as its words and its action need, and sets when each line begins; dur = seconds of the spoken lines -> what was changed"""
    S, L = f["shots"], f["lines"]; old = [sum(b["sec"] for b in s["beats"]) if s.get("beats") else s["sec"] for s in S]; new, least = list(old), [max(busy(s), s.get("least", 0)) if not s.get("beats") else .32 * len(s["beats"]) for s in S]; first = {}
    for i, l in enumerate(L):
        first.setdefault(l["shot"] - 1, i)
    marks = sorted(first) + [len(S)]; spans = []
    for a, b in zip(marks, marks[1:]):                                        # from the shot in which lines begin to the next one of that kind
        idx = [i for i, l in enumerate(L) if l["shot"] - 1 == a]; t = .03 if a == 0 else .06
        for m, i in enumerate(idx):
            t = max(t, L[i].get("wait", 0)); L[i]["at"] = round(t, 2); t += dur[i] + gap + (L[i].get("pause", 0))
        need = t - gap + (.10 if b < len(S) else tail) - (.06 if b < len(S) else 0); have = sum(max(o, q) for o, q in zip(old[a:b], least[a:b])); floor_ = max(need, sum(least[a:b])); spans.append([a, b, floor_, max(floor_, min(have, floor_ + slack))])
    head = marks[0] if marks else 0; lead = sum(old[:head]); over = lead + sum(q[3] for q in spans) - top
    if lead + sum(q[2] for q in spans) > top and (tail > .4 or gap > .08):      # only a little too long: a shorter end, then shorter breaths between the lines
        return retime(f, dur, gap if tail > .4 else .08, slack, top, .4)
    if over > 0:
        soft = sum(q[3] - q[2] for q in spans); r = min(1.0, over / soft) if soft > 0 else 0
        for q in spans:
            q[3] -= (q[3] - q[2]) * r
    for a, b, _, w in spans:
        base = [max(o, q) for o, q in zip(old[a:b], least[a:b])]; k = w / sum(base)
        if k < 1 and any(o * k < q for o, q in zip(base, least[a:b])):         # shorten only where nothing is cut off
            free = [o - q for o, q in zip(base, least[a:b])]; r = (sum(base) - w) / max(1e-6, sum(free)); base = [o - e * r for o, e in zip(base, free)]; k = 1
        for j, o in zip(range(a, b), base):
            new[j] = o * k
    out = []
    for j, (s, o, v) in enumerate(zip(S, old, new)):
        v = round(round(v * FPS) / FPS, 3)
        if s.get("beats"):
            for b in s["beats"]:
                b["sec"] = round(round(b["sec"] * v / o * FPS) / FPS, 3)
        else:
            s["sec"] = v
        if abs(v - o) > .02:
            out.append("%d. jelenet %.2f -> %.2f mp" % (j + 1, o, v))
    return out, sum(new)


def save(f):
    """writes a film back, one idea in a line"""
    J = lambda v: json.dumps(v, ensure_ascii=False); q = {k: v for k, v in f.items() if k != "name"}; out = []
    for k, v in q.items():
        if k == "lines":
            out.append(' "lines": [\n' + ",\n".join("  " + J(l) for l in v) + "\n ]")
        elif k == "shots":
            rows = []
            for s in v:
                r = []
                for a, b in s.items():
                    if a in ("cast", "things", "beats") and len(b) > 0:
                        r.append('   "%s": [\n' % a + ",\n".join("     " + J(c) for c in b) + "]")
                    elif a in ("place", "opts") and r:
                        r[-1] += ', "%s": %s' % (a, J(b))
                    else:
                        r.append('   "%s": %s' % (a, J(b)))
                rows.append("  {\n" + ",\n".join(r) + "}")
            out.append(' "shots": [\n' + ",\n".join(rows) + "\n ]")
        else:
            out.append(' "%s": %s' % (k, J(v)))
    open(os.path.join(FILMS, f["name"] + ".json"), "w", encoding="utf8").write("{\n" + ",\n".join(out) + "\n}\n")


def kit_list():
    """everything the kit can show, for whoever writes the stories (keszlet.json is this)"""
    return dict(szereplok={k: HU.get(k, "") for k in LOOKS}, helyszinek={k: dict(leiras=v["hu"], valasztas={a: b[0] if a in ("tol", "ig", "szintek", "bal", "jobb", "csucs", "szamok", "felirat", "tabla", "nev", "ora", "korok") else list(b) for a, b in v["mit"].items()}, ulesek=list(v["seats"]), pontok=list(v["marks"])) for k, v in PLACES.items()},
                targyak=list(KINDS), erzelmek=list(FEEL), kezek=list(HANDS), testtartas=list(POSES), utasitasok=list(ORDERS), targy_allapot=list(STATES), kepkivagas=list(SIZES), kameramozgas=list(MOVES), feliratok=list(OVERS), hatasok=list(FXS), hangok=list(SOUNDS), temak=list(THEMES))


HU = dict(grandpa="fiatal nagypapa, sapka, napszemüveg, fekete szakáll, csíkos öltöny", midgrandpa="nagypapa 45-50 évesen, őszülő", oldgrandpa="nagypapa ma, ősz szakáll", lady="fiatal nő, barna konty, bordó kabát", ladyteal="nő türkiz kabátban", ladygold="nő mustár kabátban", ladyold="idős nő, ősz konty", bride="menyasszony fátyollal", nurse="nővér", waitress="pincérnő", teacher="tanárnő szemüveggel", daughter="felnőtt lány, hajpánt",
          girl="kislány", wintergirl="kislány téli ruhában", schoolgirl="iskolás lány copfokkal", kid="kisfiú sapkában", boyone="kisfiú 1", boytwo="kisfiú 2", smallboy="óvodás fiú", brother="testvér, szakáll", flash="hivalkodó szomszéd", oldflash="hivalkodó szomszéd idősen", worker="munkás", mover="költöztető", driver="sofőr", fisher="horgász", soldier="katona", usher="mozis jegyszedő", conductor="kalauz",
          barber="borbély", doctor="orvos", boss="főnök öltönyben", farmer="gazda szalmakalapban", groom="vőlegény", oldman="idős férfi szemüveggel", priest="lelkész", cook="szakács", coach="edző", player="baseballjátékos")


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["keszlet"]:
        json.dump(kit_list(), open(os.path.join(HERE, "keszlet.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1); print("keszlet.json kesz"); sys.exit()
    for n in sys.argv[1:] or names():
        b, r = check(read(n)); print("%s: %s" % (n, "RENDBEN" if not b else "HIBAS")); [print("  HIBA ", x) for x in b]; [print("  jegyzet ", x) for x in r]
