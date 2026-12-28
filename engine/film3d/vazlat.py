"""vazlat.py : the first draft of a film from a story (forgatokonyvek/3d/*.json, written by the story engine).

  python3 gyart.py NAME vazlat STORY.json     -> films/NAME.json: cast, lines, one or two shots for every line, places, hours, feelings, things, running numbers

It is a draft: every shot is possible and passes the check of the data, but the acting is general.  Then direct it by hand (GYARTAS.md, "Rendezes"):
"???" marks what only a person can write (words on a note, the last words); the check does not let a film through while one is left."""
import json
import os
import re

import adat
from helyek import PLACES

HAND = dict(sad="heart", proud="hips", wonder="open", shock="head", tender="heart", joy="up", puzzled="chin", firm="crossed", tired="belly", cry="mouth", hope="pray", scared="mouth", happy="open", moved="heart", calm="pockets", angry="fist", sly="crossed")
BEFORE = dict(joy="hope", shock="calm", cry="sad", wonder="puzzled", moved="calm", proud="happy", tender="calm", sad="calm", scared="puzzled", happy="calm")      # what the face shows before the feeling comes
PAPER = ("note", "letter", "card", "ticket", "bill", "list", "sign", "calendar", "photo"); BIG = ("suitcase", "cardboard", "gift", "shoebox", "tree", "safe", "bag", "tv", "guitar"); TOPS = ("table", "counter", "desk", "bench", "night", "trunk", "lap", "dash")
GROW = ("ket_halom", "penzhegy", "homokora", "telek", "orlap")


def cast(story):
    """{(role, look): NAME}: one name for every look a role has"""
    out, n = {}, {}
    for l in story["lines"]:
        for role, look in (l.get("kik") or {}).items():
            if (role, look) in out:
                continue
            base = re.sub("[^A-Z0-9]", "", role.upper()); tail = {"oldgrandpa": "_OLD", "midgrandpa": "_MID", "ladyold": "_OLD"}.get(look, ""); name = base + (tail if (base + tail) not in out.values() else tail + str(2 + n.get(base, 0))); n[base] = n.get(base, 0) + 1; out[role, look] = name
    return out


def where(place, m, big=False):
    """places for m people: [{"seat" or "at", "face"}]"""
    P = PLACES[place]; seats = list(P["seats"]); g = P["marks"].get("ground") or P["marks"].get("rug") or (0, -.6, 0); y = P["marks"].get("left", g)[1]
    if place in ("mozi", "csonak", "auto", "etterem", "templom", "to") and m <= len(seats):
        pick = {"mozi": ["s3", "s4", "s2"], "templom": ["pew_mid", "pew_left", "pew_right"]}.get(place, seats); return [dict(seat=s) for s in pick[:m]]
    if place == "dolgozo":
        return [dict(seat="armchair")] + [dict(at=[x, -.95, 0], face=-55 if x > 0 else 55) for x in (.72, -.80)][:m - 1]
    if place == "korhaz":
        return [dict(seat="bed")] + [dict(at=[x, -.62, 0], face=35) for x in (-.55, -1.05)][:m - 1]
    if place == "iroda" and m == 1:
        return [dict(seat="chair")]
    if m == 1:
        return [dict(at="ground" if "ground" in P["marks"] else "rug", face=8)]
    if "left" in P["marks"] and place in GROW:
        return [dict(at="left", face=22), dict(at="right", face=-22)][:m] + [dict(at="ground", face=0)] * (m - 2)
    xs = (-.42, .42) if m == 2 else (-.72, .0, .72); return [dict(at=[round(g[0] * .5 + x, 2), round(y if m == 2 else g[1] + (.18 if x else 0), 2), 0], face=-int(x / abs(x)) * 42 if x else 0) for x in xs[:m]]


def money(story):
    """for the shots with running numbers: a function (share of the time) -> (year, value left, value right)"""
    g = story.get("novekedes") or {}; pts = lambda q: [(p[0], p[2]) for p in q["pontok"]]; both = [pts(g[k]) for k in ("bal", "jobb") if k in g] or ([pts(g)] if g.get("pontok") else [])
    if not both:
        return None

    def at(P, y):
        for (a, x), (b, z) in zip(P, P[1:]):
            if y <= b:
                return x + (z - x) * (y - a) / max(1e-6, b - a)
        return P[-1][1]
    y0, y1 = both[0][0][0], both[0][-1][0]; return dict(at=lambda u: (round(y0 + (y1 - y0) * u), [int(round(at(P, y0 + (y1 - y0) * u), -2 if u < 1 else 0)) for P in both]), max=max(p[-1][1] for p in both), names=[g[k]["nev"] for k in ("bal", "jobb") if k in g])


def draft(story, name, no):
    who = cast(story); f = dict(no=no, name=name, title=story["title"], caption=story["description"], hashtags=story["hashtags"], question=story["question"], theme=story.get("tema3d") or "szulok", topic="money" if story.get("tema3d") in ("befektetes", "penz") else "time", note=story.get("notes_hu", ""), story=story.get("file"), cast={n: look for (_, look), n in who.items()}, lines=[], shots=[]); M = money(story); L = story["lines"]
    if f["theme"] not in adat.THEMES:
        f["theme"] = "penz" if f["topic"] == "money" else "szulok"
    run = [i for i, l in enumerate(L) if "penz" in (l.get("szamlalo") or "") and l.get("hely") in GROW]; first = run and run[0] == 0; steps = run[1:] if first else run; last = L[-1]
    for i, l in enumerate(L):
        words = len(l["say"].split()); sec = round(max(1.7, words * .33 + .45) + (.7 if l is last else 0), 2); kik = [who[k] for k in (l.get("kik") or {}).items()]; place = l["hely"]; P = PLACES[place]; o = {}; feel = l.get("erzelem") or "calm"
        if l.get("ido") and "ido" in P["mit"]:
            o["ido"] = l["ido"] if l["ido"] in P["mit"]["ido"] else P["mit"]["ido"][0]
        spots = where(place, len(kik)); C = []
        for j, (w, s) in enumerate(zip(kik, spots)):
            other = kik[1 - j] if len(kik) == 2 else kik[0] if j else None; look = other or ("front" if place in ("mozi", "auto") else "camera"); d = [[0, "feel", BEFORE.get(feel, "calm") if j == 0 else "calm"], [0, "look", look], [round(sec * .38, 2), "feel", feel if j == 0 else {"sad": "sad", "cry": "moved", "joy": "joy"}.get(feel, "puzzled" if feel in ("shock", "scared") else "tender")], [round(sec * .45, 2), "hands", HAND.get(feel, "open") if j == 0 else "rest"]]
            if j == 0 and len(kik) == 1 and look != "camera":
                d.append([round(sec * .6, 2), "look", "camera"])
            C.append(dict(who=w, **s, do=d))
        T = []; tops = [m for m in P["marks"] if m.split("_")[0] in TOPS]
        for j, k in enumerate((l.get("targyak") or [])[:2]):
            if k not in adat.KINDS or (place == "asztal" and k == "table"):
                continue
            t = dict(id=k.upper() + ("" if j == 0 or l["targyak"][0] != k else "2"), kind=k)
            if k in PAPER:
                t["id"] += str(i + 1); t["text"] = ["???"]
            if place == "asztal":
                t["path"] = [[0, "on", "table" if j == 0 else [.10, .17, 0], {"deg": 0 if j == 0 else 9}]]
            elif not C or (tops and (j == 1 or k in BIG or k in ("plate", "radio", "lantern", "bucket"))):
                t["path"] = [[0, "on", tops[min(j, len(tops) - 1)] if tops else [.35, -.6, 0]]]
            elif len(C) == 2 and j == 0 and k not in BIG and place not in ("csonak", "auto", "korhaz") + GROW:
                t["path"] = [[0, "in", kik[0]], [round(sec * .4, 2), "in", kik[1], {"d": .4}]]; [C[q].update(at=[round(C[q]["at"][0] * .86, 2)] + C[q]["at"][1:]) for q in (0, 1) if isinstance(C[q].get("at"), list)]
            elif j == 1 and not tops:
                g = P["marks"].get("ground") or (0, -.6, 0); t["path"] = [[0, "on", [round(g[0] + .78, 2), round(g[1] - .10, 2), 0]]]
            else:
                t["path"] = [[0, "in", kik[0]], [round(sec * .35, 2), "show" if k in PAPER else "in", kik[0], {"d": .35}]]
            T.append(t)
        for c in C:                                                              # hands that hold something do not make gestures
            if any(q[1] in adat.STATES and q[1] not in ("on", "drop") and q[2] == c["who"] for t in T for q in t["path"]):
                c["do"] = [q for q in c["do"] if q[1] != "hands"]
        size = "wide" if place in GROW and l.get("szamlalo") else "thing" if not C else "full" if len(C) > 2 or i in (0, len(L) - 1) else ("medium", "medium", "close", "medium")[i % 4] if len(C) == 1 else ("medium", "full")[i % 2]; cam = dict(size=size, move=("push", "orbit", "pull", "side")[i % 4] if size != "wide" else "rise")
        if not C:
            cam["on"] = [T[0]["id"]] if T else []
        if size == "close":
            cam["from"] = 14
        S = dict(sec=sec, place=place, name=l.get("see", "")[:70], **(dict(opts=o) if o else {}), cast=C, things=T, camera=cam, over=[], see=l.get("see", ""))
        if l.get("esemeny"):
            S["see"] += " | " + l["esemeny"]
        if M and i in run:
            a, b = (.93, 1.0) if first and i == 0 else (steps.index(i) / len(steps), (steps.index(i) + 1) / len(steps)); K = [(round(sec * .92 * q / 4, 2), M["at"](a + (b - a) * q / 4)) for q in range(5)]; yr = [K[0][1][0], K[-1][1][0]]
            if place == "ket_halom":
                S["opts"] = dict(S.get("opts", {}), bal=[[t, v[1][0]] for t, v in K], jobb=[[t, v[1][-1]] for t, v in K], csucs=M["max"]); S["over"] = [["duel", 0, sec, [M["names"][0], S["opts"]["bal"]], [M["names"][-1], S["opts"]["jobb"]], {} if first and i == 0 else {"ev": yr}]]
            elif place == "penzhegy":
                S["opts"] = dict(S.get("opts", {}), tol=round(K[0][1][1][0] / M["max"], 3), ig=round(K[-1][1][1][0] / M["max"], 3)); S["over"] = [["count", 0, sec, "WORTH", K[0][1][1][0], K[-1][1][1][0], {"fmt": "$%d", "keys": [[t, v[1][0]] for t, v in K], "ev": yr}]]
        elif M and l.get("szamlalo") == "ev":
            S["over"] = [["count", 0, sec, "YEAR", M["at"](0)[0], M["at"](.25)[0], {"plain": True}]]
        if l is last:
            S["over"] = S["over"] + [["end", round(sec * .5, 2), ["???"]]]
        f["shots"].append(S); f["lines"].append(dict(say=l["say"], shot=len(f["shots"]), **(dict(opens=l["opens"]) if l is not last and l.get("opens") else {}), at=.06 if i else .03))
    return f


def make(name, path):
    s = json.load(open(path, encoding="utf8")); s["file"] = os.path.basename(path); no = max([adat.read(n).get("no", 5) for n in adat.names() if n != name] + [5]) + 1; f = draft(s, name, no); adat.save(f); return f
