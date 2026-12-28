"""The story engine for the 3D films (owner 2026-12-28: "mindig felkapott történetek menjenek ki, legyen nagyon érzelmes,
mély, erős, elgondolkodtató; a figyelemfelkeltő prompt minden kisfilmben benne legyen; a befektetéses nagyon látványos legyen,
mire képes a pénz és az idő; építsd meg a tökéletes scriptíró motort, ami rálát az elemzéseinkre és látja, miből kell többet írnia").

It does the three things a writer cannot do by feeling:
  terv()      reads our numbers (elemzes/fejlodes.json, ytcsapat.json, varolista) and the week's trends (trendek.json) and
              writes the ORDERS for the next stories: theme, trending motif, opening, story engine, and why.
              -> elemzes/iroterv.json (studio, writer) + elemzes/IRO-MOTOR.md. Runs at the end of elemzo.py.
  problems()  the owner's attention checklist + depth + "can it be built" as hard checks for every story.
  szamol()    the money: the engine computes every investment number, the writer never does it in the head.

CLI: python3 pipeline/iromotor.py terv | ellenoriz FILE... | szamol FILE...   (szamol fills "novekedes"."pontok" in the file)

Honest limits: the numbers so far come from the OLD look; they count 0.35, a 3D film counts 1.0, so real 3D results take over
by themselves. No score here claims to forecast views (our hook score did not follow views, see kivancsisag.py)."""
import datetime as dt, difflib, json, math, os, pathlib, re, statistics, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
STORIES = ROOT / "forgatokonyvek" / "3d"
KIT = ROOT / "engine" / "film3d" / "keszlet.json"
OLD_W, HALF_LIFE, PRIOR = .35, 21.0, 3.0     # weight of an old-look video; days until a result counts half; pull to the average
STOCK = 8                                     # stories that should always wait
WORDS = (58, 65)                              # spoken words of a whole film
SLOTS = 6                                     # orders written ahead
LEGACY = {"20261229-gold-lion.json", "20261230-no-hook.json"}     # written before this engine, already being built

THEMES = {
    "gyerek": "gyerek és szülő ideje", "szulok": "idősödő szülők", "nagyszulo": "nagyszülő és unoka", "testverek": "testvérek",
    "hazassag": "házasság", "barat": "barátság", "munka": "munka vagy család", "idegen": "egy idegen", "penz": "pénz a családban",
    "befektetes": "befektetés: mire képes a pénz és az idő"}
ALIAS = {"ido_gyerek": "gyerek", "penz_csalad": "penz", "penz_szomszed": "penz", "kids": "gyerek", "parents_grandparents": "szulok",
         "partner": "hazassag", "friends": "barat", "work_life": "munka", "money": "penz", "phone": "gyerek"}
OPENINGS = ("titok", "szam", "targy", "tett", "ellentet")
# what the world watches this week, as patterns we can tell in our own way: (regex on titles, themes it fits, how to use it)
MOTIFS = {
    "felnez": (r"look(?:ed|s)? up|phone|screen|scroll|battery", ("gyerek", "testverek", "hazassag", "idegen", "barat"),
               "Everybody looks down, ONE person looks up and sees what the others miss."),
    "anya": (r"\bmoms?\b|\bmother|\bmama\b", ("szulok", "gyerek", "nagyszulo"),
             "A small thing mom did that the child only understands as a grown-up."),
    "apa": (r"\bdads?\b|\bfather", ("szulok", "gyerek", "munka"), "What dad did quietly and never told anybody."),
    "hos": (r"\bsaved?\b|\bgave\b|\bhelped\b|\blast thread|\bstayed\b", ("idegen", "barat", "testverek", "munka"),
            "Someone gives away what they needed themselves; the bill comes back years later."),
    "ket_fele": (r"which (?:mom|dad|one)|\bvs\b|two kinds|who (?:wins|won|escapes|gets)|rich .*poor", ("penz", "befektetes", "munka", "testverek"),
                 "Two people, the same start, one small difference; the gap grows in front of our eyes."),
    "te": (r"\byou\b|\byour\b", ("gyerek", "szulok", "hazassag", "barat"), "The viewer finds themselves in it: a thing everybody has done."),
    "alarc": (r"fake smile|\bpretend|\bhiding\b|\bsecretly?\b", ("hazassag", "szulok", "barat"), "Someone smiles and hides something heavy; we see it before the others do."),
    "penzno": (r"invest|compound|\$ ?\d|million|savings?\b|rich\b", ("befektetes", "penz"), "A small sum and a lot of time; the number is seen growing."),
}

STOP = set("the a an and or but of to in on at for with from by is was were be been are it its he she they we i you my his her their our your me him "
           "them us that this these those had have has did do does not no never one all so then than as if when who what why how there here just only "
           "still every out up down into over".split())


def _load(p, default):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def words(t):
    return re.findall(r"[a-z0-9$%']+", str(t or "").lower().replace("’", "'"))


def _stem(w):
    w = w.split("'")[0]
    return re.sub(r"(?:ing|ed|es|s)$", "", w) if len(w) > 4 else w


def content(t):
    return {_stem(w) for w in words(t) if w not in STOP and len(w) > 2}


def alike(a, b):
    a, b = content(a), content(b)
    return len(a & b) / len(a | b) if a and b else 0.0


def theme(v):
    if v.get("novekedes"):
        return "befektetes"
    t = v.get("tema3d") or v.get("tema")
    return t if t in THEMES else ALIAS.get(t) or ALIAS.get(v.get("topic"))


# ---------------------------------------------------------------- what we know: our own videos
def reach(m):
    """views at 48 h. For our first videos that number was guessed from the age and came out far too low (1300 views -> "93"),
    but a Short of ours gets nearly all its views in two days, so there the total is the honest number."""
    if m.get("v48") is None or (m.get("estimate") and (m.get("age_h") or 0) < 36):
        return None
    return m["views"] if m.get("estimate") and (m.get("age_h") or 0) >= 48 else m["v48"]


def results(measured, items, held=None):
    """one row per measured Short: theme, opening, engine ..., index (1.0 = our usual video) and its weight"""
    by, held, rows = {i.get("key"): i for i in items}, held or {}, []
    for m in measured:
        r = reach(m)
        if r is None or (m.get("seconds") or 0) > 100:
            continue
        it, new = by.get(m["key"], {}), m.get("format") == "film3d"
        rows.append(dict(key=m["key"], title=m.get("title"), new=new, reach=r, avg=m.get("avg_pct"), held=held.get(m["key"]),
                         tema=theme(it) or ALIAS.get(m.get("topic")), nyitas=it.get("nyitas") if new else None, motor=it.get("motor") if new else None,
                         w=(1.0 if new else OLD_W) * .5 ** ((m.get("age_h") or 0) / 24 / HALF_LIFE)))
    med = {k: statistics.median([r[k] for r in rows if r[k]] or [1]) or 1 for k in ("reach", "avg", "held")}
    for r in rows:
        s = n = 0.0
        for k, p in (("reach", .5), ("avg", .3), ("held", .2)):         # seen by many, watched to the end, still there at second 8
            if r[k] is not None and (k == "reach" or r[k]):
                s += p * math.log(min(3.0, max(.2, r[k] / med[k]))); n += p
        r["index"] = s / n
    mid = sum(r["w"] * r["index"] for r in rows) / (sum(r["w"] for r in rows) or 1)
    for r in rows:
        r["index"] = round(math.exp(r["index"] - mid), 3)            # 1.0 = our average video
    return rows


def score(rows, field, names):
    """{name: (score, videos, of them 3D)}: weighted average index, pulled to 1.0 while there are few videos"""
    out = {}
    for name in names:
        g = [r for r in rows if r.get(field) == name]
        w = sum(r["w"] for r in g)
        out[name] = (round((sum(r["w"] * r["index"] for r in g) + PRIOR * OLD_W) / (w + PRIOR * OLD_W), 3), len(g), sum(r["new"] for r in g))
    return out


ASKS = r"^(?:want to|wanna|guess|can you|do you|did you|who do you|which one|what would you)\b|\bguess\b"
DATE = r"^(?:it was |in )?(?:nineteen|twenty|19\d\d|20\d\d)\b"


def second_line(videos):
    """what was heard in the 2 seconds that lost the most people, by the kind of line -> [(kind, videos, share lost)]"""
    g = {}
    for v in videos:
        k = v.get("leak") or {}
        s = str(k.get("line") or "").lower()
        if not k or not 2 <= k.get("at", 0) <= 8:
            continue
        kind = "kerdes" if re.search(ASKS, s) else "evszam" if re.search(DATE, s) else "tortenik" if s else "nincs_szoveg"
        g.setdefault(kind, []).append(k["loss"])
    return {k: dict(n=len(x), loss=round(statistics.median(x), 3)) for k, x in g.items()}


# ---------------------------------------------------------------- what the world watches
def heat(trends, before=None):
    """{motif: {"ho": 0..1, "peldak": [title ...], "nezes": views a day}}; yesterday's heat counts too, so one odd day changes little"""
    raw = {}
    for name, (rx, _, _) in MOTIFS.items():
        g = [v for v in trends.get("top", []) if re.search(rx, str(v.get("title", "")).lower())]
        g.sort(key=lambda v: -(v.get("views_per_day") or 0))
        raw[name] = (sum(v.get("views_per_day") or 0 for v in g), g[:3])
    clean = lambda t: re.sub(r"\s*#.*|\s*\|.*", "", str(t or "")).strip()
    top = max([math.log10(1 + s) for s, _ in raw.values()] or [0]) or 1
    out = {}
    for name, (s, g) in raw.items():
        h = math.log10(1 + s) / top if s else 0.0
        if before and name in before:
            h = .7 * h + .3 * before[name].get("ho", h)
        out[name] = dict(ho=round(h, 3), nezes=int(s), peldak=[dict(cim=clean(v.get("title")), url=v.get("url"), nezes=v.get("views")) for v in g])
    return out


# news about famous people, courts and lotteries is no seed for a family story
NEWS = re.compile(r"lotter|jackpot|powerball|\bice\b|arrest|court|lawsuit|settlement|tax|roth|\bira\b|medicare|stock price|nvidia|prince|star\b|actor|"
                  r"singer|celebrity|bollywood|dies|death|killed|opens up|collapsed|disowned|avengers|thanksgiving|senate|governor|update|revenue|bonds|review", re.I)
FAMILY = re.compile(r"\b(?:my|i|we) .*\b(?:dad|father|mom|mother|son|daughter|kids?|wife|husband|brother|sister|grandpa|grandma|friend|neighbor)|"
                    r"\b(?:dad|father|mom|mother|brother|sister|grandpa|grandma|neighbor|janitor|teacher|stranger|waitress)\b.*\b(?:found|left|kept|secret|letter|note|every|years|"
                    r"never|last|gave|paid|saved|waited|box)", re.I)


def seeds(bank, n=12):
    out = []
    for i in bank.get("ideas", []):
        t = re.sub(r"\s+-\s+[^-]{2,40}$", "", str(i.get("cim") or ""))
        if not i.get("felhasznalva") and FAMILY.search(t) and not NEWS.search(t) and all(alike(t, o["cim"]) < .5 for o in out):
            out.append(dict(id=i["id"], cim=t[:160], pont=i.get("pont")))
    return sorted(out, key=lambda x: -(x["pont"] or 0))[:n]


# ---------------------------------------------------------------- the stock
def _said(v):
    return " ".join(str(x.get("say", "")) for x in (v.get("lines") or (v.get("script") or {}).get("lines") or []))


def stories(folder=STORIES):
    return [(p.name, _load(p, {})) for p in sorted(pathlib.Path(folder).glob("*.json"))]


def films(items):
    return sorted((i for i in items if (i.get("format") or (i.get("script") or {}).get("format")) == "film3d"), key=lambda i: str(i.get("key")))


def split(st, made):
    """stories that still wait / [(story, film)] already filmed (the film keeps the story's sentences)"""
    waiting, done = [], []
    for n, v in st:
        f = max(made, key=lambda i: difflib.SequenceMatcher(None, _said(v), _said(i)).ratio(), default=None)
        if f and difflib.SequenceMatcher(None, _said(v), _said(f)).ratio() > .6:
            done.append(((n, v), f))
        else:
            waiting.append((n, v))
    return waiting, done


# ---------------------------------------------------------------- the orders
def build(measured, items, videos, trends, bank, st, before=None, at=None):
    import tortenetiro
    made, before = films(items), before or {}
    waiting, done = split(st, made)
    story_of = {f.get("key"): v for (_, v), f in done}
    # what a film item does not say about itself, its story file does
    items = [dict({k: story_of[i["key"]][k] for k in ("motor", "nyitas", "novekedes", "tema", "motivum") if k in story_of[i["key"]]}, **i)
             if i.get("key") in story_of else i for i in items]
    rows = results(measured, items, {v["key"]: v.get("held_8s") for v in videos})
    n3d = sum(r["new"] for r in rows)
    ts = score(rows, "tema", THEMES)
    ts["befektetes"] = ts["befektetes"] if ts["befektetes"][1] else (ts["penz"][0], 0, 0)       # no result yet: the money videos' score
    os_, ms = score(rows, "nyitas", OPENINGS), score(rows, "motor", tortenetiro.MOTORS)
    ho = heat(trends, before.get("motivumok"))
    line = [dict(tema=theme(v), nyitas=v.get("nyitas"), motor=v.get("motor"), motivum=v.get("motivum")) for v in films(items) + [v for _, v in waiting]]
    s, n = ts["befektetes"][0], ts["befektetes"][2]
    every = 4 if n < 3 else 3 if s >= 1.15 else 6 if s < .8 else 4           # the owner wants them: never fewer than every 6th
    near = lambda k, x, d: sum(.5 ** i for i, r in enumerate(reversed(line[-d:])) if r[k] == x)
    orders = []
    for _ in range(SLOTS):
        fit = lambda t: max((ho[m]["ho"] for m, (_, th, _) in MOTIFS.items() if t in th), default=0)
        val = {t: ts[t][0] * (1 + .3 * fit(t)) * (1 + .25 / math.sqrt(1 + ts[t][2])) * .45 ** near("tema", t, 5) for t in THEMES if t != "befektetes"}
        since = next((i for i, r in enumerate(reversed(line)) if r["tema"] == "befektetes"), len(line))
        t = "befektetes" if since >= every - 1 else max(val, key=val.get)
        pick = lambda sc, k, names: max(names, key=lambda x: sc[x][0] * (1 + .25 / math.sqrt(1 + sc[x][2])) * .4 ** near(k, x, 4))
        m = max((m for m in MOTIFS if t in MOTIFS[m][1]), key=lambda m: ho[m]["ho"] * .5 ** near("motivum", m, 4))
        o = dict(tema=t, tema_hu=THEMES[t], motivum=m, minta=MOTIFS[m][2], nyitas=pick(os_, "nyitas", OPENINGS),
                 motor=pick(ms, "motor", list(tortenetiro.MOTORS)), index=ts[t][0], videok=ts[t][1], uj_videok=ts[t][2],
                 peldak=[p["cim"] for p in ho[m]["peldak"]])
        o["miert"] = _why(o, every)
        orders.append(o); line.append({k: o[k] for k in ("tema", "nyitas", "motor", "motivum")})
    r = [x["reach"] for x in rows]
    d = dict(updated=(at or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%d %H:%M UTC"), mert=len(rows), mert_3d=n3d,
             plafon=dict(kozep=round(statistics.median(r)), legjobb=max(r), atment=round(100 * sum(x >= 900 for x in r) / len(r))) if r else None,
             temak=[dict(tema=t, nev=THEMES[t], index=a, videok=b, uj=c) for t, (a, b, c) in sorted(ts.items(), key=lambda x: -x[1][0]) if b],
             motivumok=ho, masodik_mondat=second_line(videos), rendelesek=orders, magok=seeds(bank), keszlet=len(waiting),
             irj=max(0, STOCK - len(waiting)), cel=STOCK, var=[dict(file=n, cim=v.get("title"), tema=theme(v)) for n, v in waiting],
             visszameres=[dict(cim=x["title"], tema=x["tema"], index=x["index"], nezes=x["reach"]) for x in rows if x["new"]])
    return d


def _why(o, every):
    if o["tema"] == "befektetes":
        return f"Minden {every}. film befektetős: ezt kérted, és a számai alapján ritkul vagy sűrűsödik."
    a = (f"a mért {o['videok']} videó {o['index']:.2f}x a szokásosat hozta" if o["videok"] else "még nincs róla mérésünk, ki kell próbálni")
    b = f"; a világban most ez megy: „{o['peldak'][0]}”" if o["peldak"] else ""
    return f"{o['tema_hu'].capitalize()}: {a}{b}."


KIND_HU = {"kerdes": "kérdezte a nézőt (Want to guess...?)", "evszam": "évszámmal indult (Nineteen seventy-six...)",
           "tortenik": "a történetet vitte tovább", "nincs_szoveg": "nem volt beszéd"}


def report(d):
    L = ["# Történetíró motor", "", f"Frissítve: {d['updated']}. {d['mert']} mért rövid videóból, ebből 3D: {d['mert_3d']}."]
    if d["mert_3d"] < 5:
        L += ["", "**Figyelem:** a téma-számok a régi kinézetű videókból jönnek, ezért csak harmad súllyal számítanak. Az 5. mért 3D filmtől a 3D döntenek."]
    if d["plafon"]:
        p = d["plafon"]
        L += ["", f"A középső videónk {p['kozep']} nézést kap, a legjobb {p['legjobb']}-at. A videók {p['atment']}%-a ér el 900-at."]
    L += ["", "## A következő történetek (ebben a sorrendben)", "", f"Vár: {d['keszlet']}, cél: {d['cel']}. Most írni kell: {d['irj']}.", ""]
    for i, o in enumerate(d["rendelesek"], 1):
        L.append(f"{i}. **{o['tema']}** · motivum `{o['motivum']}` · nyitas `{o['nyitas']}` · motor `{o['motor']}`. {o['miert']}\n   - pattern: {o['minta']}")
    L += ["", "## Témák a saját számaink szerint", "", "1.00 = a szokásos videónk (nézés, végignézés és a 8. mp együtt).", "", "| téma | index | videó | ebből 3D |", "|---|---|---|---|"]
    L += [f"| {t['nev']} | {t['index']:.2f} | {t['videok']} | {t['uj']} |" for t in d["temak"]]
    if d["masodik_mondat"]:
        L += ["", "## A 2. mondat, ahol a legtöbben elmennek", ""]
        L += [f"- {KIND_HU[k]}: {round(100 * v['loss'])}% ment el 2 mp alatt ({v['n']} videó)" for k, v in sorted(d["masodik_mondat"].items(), key=lambda x: -x[1]["loss"])]
    L += ["", "## Mi megy most a világban", ""]
    L += [f"- `{m}` ({h['nezes']:,} nézés/nap): " + "; ".join(p["cim"] for p in h["peldak"][:2]) for m, h in sorted(d["motivumok"].items(), key=lambda x: -x[1]["ho"]) if h["peldak"]]
    L += ["", "## Ötletmagok (csak a helyzet, soha nem a valódi ember)", ""] + ([f"- `{s['id']}` {s['cim']}" for s in d["magok"]] or ["Ma nincs jó mag, saját ötlet kell."])
    if d["visszameres"]:
        L += ["", "## Kiment 3D filmek", ""] + [f"- {x['cim']}: {x['nezes']} nézés, index {x['index']:.2f} ({x['tema']})" for x in d["visszameres"]]
    return "\n".join(L) + "\n"


def terv():
    out = ROOT / "elemzes"
    import elemzo
    d = build(_load(out / "fejlodes.json", {}).get("videos", []), elemzo.load_items(), _load(out / "ytcsapat.json", {}).get("videos", []),
              _load(out / "trendek.json", {}), _load(ROOT / "tortenetek" / "otletbank.json", {}), stories(), _load(out / "iroterv.json", {}))
    (out / "iroterv.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "IRO-MOTOR.md").write_text(report(d), encoding="utf-8")
    print("történetíró motor:", d["keszlet"], "történet vár, írni kell:", d["irj"])
    return d


# ---------------------------------------------------------------- the money: computed, never guessed
def value(p, years, rate):
    """(paid in, worth) after `years`: start sum + monthly sum, yearly return `rate`, monthly payments, starts "kesobb" years
    later, stops after "befizet_ev" years"""
    q, paid, worth = (1 + rate) ** (1 / 12), float(p.get("kezdo", 0)), float(p.get("kezdo", 0))
    for m in range(int(round(years * 12))):
        x = float(p.get("havi", 0)) if 0 <= m - 12 * p.get("kesobb", 0) < 12 * p.get("befizet_ev", 10 ** 6) else 0.0
        paid, worth = paid + x, worth * q + x
    return round(paid), 0 if p.get("elkolti") else round(worth)


def points(p, rate, tol, ig, n=6):
    ev = sorted({round(tol + (ig - tol) * i / (n - 1)) for i in range(n)})
    return [[y, *value(p, y - tol, rate)] for y in ev]


def sides(g):
    return [g[k] for k in ("bal", "jobb") if isinstance(g.get(k), dict)] or [g]


def szamol(v):
    g = v["novekedes"]
    for p in sides(g):
        p["pontok"] = points(p, g["hozam"], g["ev_tol"], g["ev_ig"], g.get("lepes", 6))
    return v


UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}


def numbers(t):
    """every number in a sentence, digits or words ("two hundred sixty thousand" -> 260000)"""
    out, tot, cur, on, last = [], 0, 0, False, ""
    for w in re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?|[a-z]+|[,;:.!?]", str(t).lower()) + ["."]:
        digit = w[0].isdigit()
        if on and (digit or w not in UNITS and w not in TENS and w not in ("hundred", "thousand", "million")
                   and not (w == "and" and last in ("hundred", "thousand")) or last[:1].isdigit() and w in {**UNITS, **TENS}):
            out.append(tot + cur); tot, cur, on = 0, 0, False
        if digit:
            cur, on = float(w.replace(",", "")), True
        elif w in UNITS or w in TENS:
            cur, on = cur + UNITS.get(w, TENS.get(w, 0)), True
        elif w == "hundred" and on:
            cur = max(cur, 1) * 100
        elif w in ("thousand", "million") and on:
            tot, cur = tot + max(cur, 1) * (1000 if w == "thousand" else 10 ** 6), 0
        last = w
    return out


def money_problems(v, lines):
    g, out = v["novekedes"], []
    if not isinstance(g, dict) or not all(isinstance(g.get(k), (int, float)) for k in ("hozam", "ev_tol", "ev_ig")):
        return ['money: "novekedes" = {"hozam": 0.07, "ev_tol": 1975, "ev_ig": 2015, "havi": 100} or with "bal"/"jobb" sides, then run szamol']
    if not 0 < g["hozam"] <= .08:
        out.append("money: hozam at most 0.08 a year (we show a careful example, not a lucky stock)")
    if g["ev_ig"] - g["ev_tol"] < 10:
        out.append("money: at least 10 years; time is the hero of the film")
    ok = [float(x) for x in g.get("egyeb", {})]                 # other sums with their explanation: {"312": "6 x 52 weeks"}
    best = 0
    for p in sides(g):
        if p is not g and not p.get("nev"):
            out.append('money: "bal" and "jobb" both need a "nev"')
        if p.get("pontok") != points(p, g["hozam"], g["ev_tol"], g["ev_ig"], g.get("lepes", 6)):
            out.append("money: pontok are missing or not ours: python3 pipeline/iromotor.py szamol FILE")
        for y, a, b in p.get("pontok") or []:
            ok += [a, b]
        if p.get("pontok"):
            best = max(best, p["pontok"][-1][2] / max(1, p["pontok"][-1][1]))
    if not 5 <= g.get("lepes", 6) <= 8:
        out.append("money: 5-8 points")
    if best < 2.5:
        out.append(f"money: the end is only {best:.1f}x of what was paid in; more time or an earlier start, at least 2.5x")
    for i, x in enumerate(lines, 1):
        for n in numbers(x.get("say")):
            if n >= 1000 and not 1900 <= n <= 2060 and not any(abs(n - o) <= .04 * o for o in ok if o):
                out.append(f"money: line {i} says {n:,.0f}, but the numbers do not contain it")
    grow = [x.get("hely") for x in lines if x.get("hely") in GROW]
    if not grow or max(grow.count(h) for h in grow) < 2:
        out.append("money: at least 2 lines in the SAME growing place (" + ", ".join(sorted(GROW)) + "): growth is seen only where it stays")
    if sum(bool(x.get("szamlalo")) for x in lines) < 3:
        out.append('money: a running counter in at least 3 lines: "szamlalo": "ev" | "penz" | "ev+penz"')
    dsc = str(v.get("description", "")).lower()
    if not (re.search(r"\d+ ?%", dsc) and re.search(r"example|assum", dsc) and "not advice" in dsc):
        out.append('money: description names the assumption: "Example with 7% a year, not a promise and not advice."')
    return out


GROW = {"penzhegy", "homokora", "telek", "ket_halom", "orlap"}


# ---------------------------------------------------------------- the owner's checklist, line by line
def problems(name, v):
    if name in LEGACY:
        return []
    import tortenetiro
    lines, out = v.get("lines") or [], []
    if len(lines) < 6:
        return ["story: 6-8 lines"]
    say = [str(x.get("say", "")) for x in lines]
    n = sum(len(x.split()) for x in say)
    if n > WORDS[1] and name >= "20270107":              # the stories before are already voiced; measured on the first 7 voiced stories, 2026-12-28
        out.append(f"length: {n} words, write {WORDS[0]}-{WORDS[1]}: with this voice that fills 24 s")
    # ATTENTION
    if re.search(ASKS, say[1].lower()) or say[1].strip().endswith("?"):
        out.append("attention: line 2 asks the viewer. In our videos that lost the most people (IRO-MOTOR.md): something must HAPPEN there")
    if not lines[1].get("esemeny"):
        out.append('attention: line 2 needs "esemeny" = the new thing that suddenly happens in the picture at seconds 4-6')
    ops = [str(x.get("opens", "")) for x in lines]
    for i, o in enumerate(ops[:-1], 1):
        if len(words(o)) < 3 or not o.strip().endswith("?"):
            out.append(f"attention: line {i}: opens = the question in the viewer's own words, ending with ?")
        if any(alike(o, p) > .7 for p in ops[:i - 1]):
            out.append(f"attention: line {i} opens the same question again; every line answers one and opens a NEW one")
    if any(re.search(ASKS, s.lower()) for s in say[2:]):
        out.append("attention: do not ask the viewer to guess; let the picture make them ask")
    cs, tip = str(v.get("csavar", "")), v.get("tippek") or []
    if not 8 <= len(words(cs)) <= 35:
        out.append('turn: "csavar" = in 8-35 words what the last but one line reveals')
    if len(tip) != 3:
        out.append('turn: "tippek" = the 3 endings a viewer would guess after line 3')
    elif any(alike(cs, t) > .45 for t in tip):
        out.append("turn: one of the 3 guesses is the turn itself: the viewer sees it coming, find another turn")
    if not v.get("vissza") or not 3 <= len(words(v["vissza"])):
        out.append('ending: "vissza" = how the last line and the last picture lead back to line 1')
    # DEPTH
    mag, gon = str(v.get("mag", "")), str(v.get("gondolat", ""))
    if not 8 <= len(words(mag)) <= 28 or re.search(tortenetiro.CLICHE, mag.lower()):
        out.append('depth: "mag" = the one truth of this story in 8-28 words, no greeting card cliche')
    if len(words(gon)) < 5 or not gon.strip().endswith("?"):
        out.append('depth: "gondolat" = the question the viewer asks about their OWN life afterwards, ending with ?')
    if any(re.search(tortenetiro.PREACH + "|" + tortenetiro.CLICHE, s.lower()) for s in say):
        out.append("depth: a line preaches; show it, never say the moral")
    feel = [x.get("erzelem") for x in lines]
    if len(set(feel) - {None}) < 3:
        out.append("feeling: at least 3 different feelings in the film (lines[].erzelem)")
    if feel[-2] == feel[-3]:
        out.append("feeling: the turn must change the feeling of the line before it")
    # TREND
    if v.get("motivum") not in MOTIFS:
        out.append('trend: "motivum" = one of ' + ", ".join(MOTIFS))
    if len(words(v.get("trend"))) < 6:
        out.append('trend: "trend" = what people watch now and how THIS story uses the pattern (never the words or pictures of the video)')
    if v.get("motor") not in tortenetiro.MOTORS:
        out.append('"motor" = one of ' + ", ".join(tortenetiro.MOTORS))
    if v.get("nyitas") not in OPENINGS:
        out.append('"nyitas" = one of ' + ", ".join(OPENINGS))
    if not v.get("targy"):
        out.append('"targy" = the one object of the story')
    if "invented" not in str(v.get("description", "")).lower():
        out.append("description: say that this is an invented story")
    out += kit_problems(v, lines)
    if v.get("novekedes"):
        out += money_problems(v, lines)
    return out


def kit_problems(v, lines, kit=None):
    """only what the 3D engine can build"""
    kit, out = kit or _load(KIT, None), []
    if not kit:
        return out
    if v.get("tema") not in kit["temak"]:
        out.append('kit: "tema" = one of ' + ", ".join(kit["temak"]))
    for i, x in enumerate(lines, 1):
        h = kit["helyszinek"].get(x.get("hely"))
        if not h:
            out.append(f"kit: line {i}: hely '{x.get('hely')}' does not exist"); continue
        ido = h["valasztas"].get("ido")
        if x.get("ido") and x["ido"] not in (ido or []) or ido and not x.get("ido"):
            out.append(f"kit: line {i}: ido at {x['hely']} = " + (", ".join(ido) if ido else "leave it out"))
        kik, tg = x.get("kik") or {}, x.get("targyak") or []
        if len(kik) > 3 or set(kik.values()) - set(kit["szereplok"]):
            out.append(f"kit: line {i}: kik = at most 3 people, {{name: figure}}; unknown: {sorted(set(kik.values()) - set(kit['szereplok']))}")
        if len(tg) > 2 or set(tg) - set(kit["targyak"]):
            out.append(f"kit: line {i}: targyak = at most 2; unknown: {sorted(set(tg) - set(kit['targyak']))}")
        if x.get("erzelem") not in kit["erzelmek"]:
            out.append(f"kit: line {i}: erzelem = one of " + ", ".join(kit["erzelmek"]))
    need = 3 if v.get("novekedes") else 4          # an investment film stays longer in one place: there the growth is seen
    if len({x.get("hely") for x in lines}) < need:
        out.append(f"kit: at least {need} different places in this film")
    return out


def stock_problems(st):
    """over all stories (filmed ones stay in the folder, so nothing is told twice) -> {file: [problem]}"""
    import tortenetiro
    out, seen = {}, []
    for n, v in st:
        e = []
        for m, w in seen:
            if v.get("targy") and v["targy"] == w.get("targy"):
                e.append(f"stock: {m} already uses the object '{v['targy']}'")
            if v.get("csavar") and w.get("csavar") and alike(v["csavar"], w["csavar"]) > .4:
                e.append(f"stock: nearly the same turn as {m}")
            if alike(_said(v)[:60], _said(w)[:60]) > .5:
                e.append(f"stock: opens like {m}")
        for m, w in seen[-1:]:
            if v.get("motor") and v["motor"] == w.get("motor"):
                e.append(f"stock: motor '{v['motor']}' twice in a row ({m})")
            if theme(v) == theme(w) and v.get("nyitas") == w.get("nyitas"):
                e.append(f"stock: same theme and same opening as {m}")
        late = [m for m, w in seen[-4:] if re.search(tortenetiro.EXCUSE, _said(w).lower())]
        if late and re.search(tortenetiro.EXCUSE, _said(v).lower()):
            e.append(f"stock: the 'later / next week' excuse was just used ({late[-1]}); people lose each other in other ways too")
        if e and n not in LEGACY:
            out[n] = e
        seen.append((n, v))
    return out


def check(paths):
    """film3d.py ellenoriz: [(file, problem)] of this engine"""
    st = {pathlib.Path(p).name: _load(p, {}) for p in paths}
    every = dict(stories()); every.update(st)
    stock = stock_problems(sorted(every.items()))
    return [(n, x) for n, v in st.items() for x in problems(n, v) + stock.get(n, [])]


if __name__ == "__main__":
    cmd, files = (sys.argv[1:2] or [""])[0], sys.argv[2:]
    if cmd == "terv":
        terv()
    elif cmd == "szamol":
        for f in files:
            v = szamol(json.loads(pathlib.Path(f).read_text(encoding="utf-8")))
            pathlib.Path(f).write_text(json.dumps(v, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            for p in sides(v["novekedes"]):
                print(p.get("nev", os.path.basename(f)), p["pontok"])
    elif cmd == "ellenoriz":
        import film3d
        sys.exit(film3d.ellenoriz(files))
    else:
        print(__doc__)
