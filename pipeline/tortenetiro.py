"""Pro storyteller checks (owner 2026-12-15: "a thread that writes very sad, very atmospheric stories like a pro ...
time = very sad, money = spectacular, every story punchy"). CLAUDE_FELADAT 0o is the craft; this file is the gate.

For film/rope scripts named 20261215 or later (older stock is not forced):
  - "tema": "ido" (time) | "penz" (money) | "mindketto" (both) - decides which rules apply,
  - "otlet": the seed id from tortenetek/OTLETBANK.md (or "sajat" for an own idea) so the bank marks it used,
  - PUNCH: shot 1 max 9 words, the last spoken line max 10 words, no preaching,
  - TIME = VERY SAD: a loss line (last time / too late / left / never ...), a sad or crying face on someone,
    a sad atmosphere (rain, cold/silver/rose palette, a dark grade or a dimmed room) and a number running OUT
    (a counter going down or a "... LEFT" / "LAST ..." caption),
  - MONEY = VERY SPECTACULAR: the money storm in 2+ shots, a big number on screen (a counter or $ caption >= 1,000)
    and the "EXAMPLE ... NOT ADVICE" box.
problems(path, v) -> hard problems (minoseg fails), advice(path, v) -> tips printed with the panel tips.
"""
import os, re

FROM = "20261215"
SAD_FACES = {"sad", "cry", "worried", "tired", "scared"}
LOSS = (r"\blast\b|\btoo late\b|\bnever\b|\bleft\b|\bgone\b|\bempty\b|\bmissed\b|\bmiss\b|\bwaited\b|\bwaiting\b|"
        r"\bno more\b|\bonly \w+ (?:more|left)\b|\bstopped (?:asking|calling|waiting)\b|\bwasn'?t there\b|\blater\b")
PREACH = (r"\byou should\b|\bremember to\b|\bit'?s important\b|\bdon'?t forget\b|\bthe moral\b|\blesson is\b|"
          r"\bwe all need\b|\balways remember\b")
SAD_PALETTES = {"cold", "silver", "rose"}
SAD_GRADES = {"storm", "night", "past"}


def _gated(path, v):
    f = v.get("format") or v.get("script", {}).get("format")
    return f in ("film", "rope") and os.path.basename(str(path))[:8] >= FROM


def _words(t):
    return len(re.findall(r"[A-Za-z0-9$']+", str(t or "")))


def _faces(a):
    f = a.get("face")
    if isinstance(f, str):
        return {f}
    if isinstance(f, list):
        return {x[1] for x in f if isinstance(x, (list, tuple)) and len(x) > 1}
    return set()


def _texts(shots):
    for s in shots:
        for t in s.get("text") or []:
            yield t


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None



def flatten(v):
    """a silent film (owner 2026-12-21, no narration) as the checks read it: its captions, bubbles and counters are
    its lines, and each half of a split shot is a shot of its own"""
    sp = v.get("script", {}) if isinstance(v, dict) else {}
    if not sp.get("silent"):
        return v
    shots = []
    for s in sp.get("shots", []):
        words = []
        for t in s.get("text", []):
            for k in ("box", "say", "big", "sub"):
                if t.get(k):
                    words.append(str(t[k]))
            if t.get("counter") or t.get("year"):
                a, b = (t.get("counter") or t.get("year"))[:2]
                words.append("%s %s %s" % (t.get("prefix", ""), b, t.get("suffix", t.get("label", ""))))
        line = " ".join(words)
        for h in (s.get("split") or [s]):
            shots.append(dict(h, narration=line, text=s.get("text", []) if h is s else s.get("text", [])))
    return dict(v, script=dict(sp, shots=shots))


def problems(path, v):
    if not _gated(path, v):
        return []
    v = flatten(v)
    out = []
    sp = v.get("script", {})
    shots = sp.get("shots", [])
    tema = v.get("tema")
    if tema not in ("ido", "penz", "mindketto"):
        out.append('pro író (0o): set "tema": "ido" (time = very sad) | "penz" (money = very spectacular) | "mindketto"')
    if not v.get("otlet"):
        out.append('pro író (0o): "otlet": the seed id from tortenetek/OTLETBANK.md (or "sajat" for your own idea)')
    spoken = [s for s in shots if str(s.get("narration") or "").strip()]
    if spoken and _words(spoken[0].get("narration")) > 9:
        out.append("punch (0o): shot 1 is the punch - max 9 words")
    if len(spoken) > 2 and _words(spoken[-1].get("narration")) > 10:
        out.append("punch (0o): the last line is the kicker - max 10 words, it must land like a slap")
    allnar = " ".join(str(s.get("narration") or "") for s in shots).lower()
    if re.search(PREACH, allnar):
        out.append("punch (0o): no preaching (you should / remember to / the lesson is ...): show it, Grandpa orders it in 3 words")
    actors = [a for s in shots for a in s.get("actors", [])]
    caps = " ".join(str(t.get("box") or "") + " " + str(t.get("suffix") or "") + " " + str(t.get("prefix") or "")
                    for t in _texts(shots)).upper()
    if tema in ("ido", "mindketto"):
        if not re.search(LOSS, allnar):
            out.append("time = very sad (0o): one line must name the loss (the last time, too late, 9 summers left, never came)")
        if not any(_faces(a) & SAD_FACES for a in actors if not str(a.get("look", "")).startswith("grandpa")):
            out.append('time = very sad (0o): someone must show it - a "sad" / "cry" / "worried" face on the kid, the parent or young Grandpa')
        atm = sp.get("palette") in SAD_PALETTES or any(
            (s.get("set") or {}).get("rain") or s.get("grade") in SAD_GRADES or 0 in ((s.get("set") or {}).get("lamps") or [1])
            for s in shots)
        if not atm:
            out.append('time = very sad (0o): atmosphere - rain on a set, a cold/silver/rose palette, a "storm"/"night"/"past" grade or a dimmed room (lamps 0)')
        down = any(isinstance(t.get("counter"), list) and len(t["counter"]) == 2 and _num(t["counter"][0]) is not None
                   and _num(t["counter"][1]) is not None and _num(t["counter"][0]) > _num(t["counter"][1])
                   for t in _texts(shots))
        if not down and not re.search(r"\bLEFT\b|\bLAST\b", caps):
            out.append('time = very sad (0o): a number running OUT - a counter going down ([52, 9]) or a "... LEFT" / "LAST ..." caption')
    if tema in ("penz", "mindketto"):
        need = 2 if tema == "penz" else 1
        coins = sum(1 for s in shots if (s.get("fx") or {}).get("coins"))
        if coins < need:
            out.append(f"money = very spectacular (0o): the money storm (fx coins) in {need}+ shots (now {coins})")
        big = any(isinstance(t.get("counter"), list) and max((_num(x) or 0) for x in t["counter"]) >= 1000
                  for t in _texts(shots)) or re.search(r"\$\s?\d{1,3}(?:,\d{3})+|\$\s?\d+(?:K|M)\b|\d+ MILLION", caps)
        if not big:
            out.append("money = very spectacular (0o): a BIG number on screen (counter up to 1,000+ or a $74,000 caption)")
        if tema == "penz" and "EXAMPLE" not in caps:
            out.append('money (0o): the small "EXAMPLE. NOT ADVICE." box on the money moment')
    return out


def advice(path, v):
    if not _gated(path, v):
        return []
    v = flatten(v)
    out = []
    shots = v.get("script", {}).get("shots", [])
    allnar = " ".join(str(s.get("narration") or "") for s in shots)
    if not re.search(r"\d|one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|forty|fifty|hundred", allnar.lower()):
        out.append("pro író: give the story one concrete number (the year, the age, the times left)")
    if not any((a.get("props") or {}) for s in shots for a in s.get("actors", []) if not str(a.get("look", "")).startswith("grandpa")):
        out.append("pro író: one concrete object carries the feeling (the ball, the cup, the coat, the phone) - put it in a hand")
    return out
