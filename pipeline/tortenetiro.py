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

DEEP (owner 2026-12-21: "sadder and much more interesting videos, a very deep message in every one, the investing
ones spectacular"), for film/rope named 20261222 or later (CLAUDE_FELADAT 0q):
  - "mondanivalo": the deep truth in one sentence (8-25 words, no greeting-card cliche),
  - "motor": the story engine (MOTORS), "csavar": the reveal in words + "csavar_shot": the shot where it lands
    (second half, never the last shot, a spoken line) - the reveal must change what the whole story meant,
  - TIME: a wordless beat (a shot with no narration) and the turn late (60%+ of the shots),
  - MONEY: money storm / money_rain in 3+ shots, a year ticker, a counter that ends at 100,000+ or 10x+ its
    start, and a second number for the other side (2+ counters, or a $ caption).
stock_problems(pairs): over the whole film/rope stock from 20261215: one motor max 25% and never in two neighbouring
files, the "next week / later / soon / I let it ring" excuse in max 30% of the stories, one object ("targy") max 2x.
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
DEEP_FROM = "20261222"
MOTORS = {
    "reveal_object": "a thing found late tells the truth (the box of drawings, the unused ticket, the jar)",
    "role_reversal": "the kid now does to Grandpa exactly what Grandpa did to his own father",
    "wrong_winner": "the one who 'won' (money, career) turns out to be the one who lost - or the reverse",
    "secret_sacrifice": "someone paid quietly for years and Grandpa only learns it at the end",
    "other_side": "the same night told again from the one who waited - we finally see what they did",
    "the_math": "a small daily habit, multiplied, becomes a number that hits like a truck",
    "found_letter": "a letter / note / voicemail / diary page read at the end changes everything",
    "last_chance": "a second chance shows up, and this time someone takes it (or misses it again)",
    "inheritance": "what you leave behind: the money, the habit or the hurt, passed to the next one",
    "mirror": "Grandpa sees his younger self in the kid or the kid's father - and stops it in time",
}
CLICHE = (r"time is money|life is short|money can'?t buy|cherish every|family (?:is everything|first)|"
          r"live in the moment|you only live once|time flies|the best things in life|carpe diem|"
          r"tomorrow is not promised|enjoy the little things|money isn'?t everything")
EXCUSE = (r"\bnext (?:week|month|friday|sunday|saturday|spring|summer|year|game|time|weekend)\b|"
          r"(?<!years )(?<!year )\blater\b|\btomorrow\b|\bsoon\b|\bi let it ring\b")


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
    return base_problems(path, v) + deep_problems(path, v)


def base_problems(path, v):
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


def _deep(path, v):
    f = v.get("format") or v.get("script", {}).get("format")
    return f in ("film", "rope") and os.path.basename(str(path))[:8] >= DEEP_FROM


def _counters(shots):
    return [t for t in _texts(shots) if isinstance(t.get("counter"), list) and len(t["counter"]) == 2
            and _num(t["counter"][0]) is not None and _num(t["counter"][1]) is not None]


def deep_problems(path, v):
    """owner 2026-12-21: sadder, much more interesting, a very deep message, spectacular investing (0q)"""
    if not _deep(path, v):
        return []
    out = []
    silent = bool(v.get("script", {}).get("silent"))
    v = flatten(v)
    sp = v.get("script", {})
    shots = sp.get("shots", [])
    n = len(shots)
    m = str(v.get("mondanivalo") or "").strip()
    if not 8 <= _words(m) <= 25:
        out.append('mély (0q): "mondanivalo" = the deep truth of the story in ONE sentence, 8-25 words '
                   '(e.g. "The calls were never for him. They were the only proof I was still his son.")')
    elif re.search(CLICHE, m.lower()):
        out.append("mély (0q): the mondanivalo is a greeting-card cliche - find the truth only THIS story can say")
    if v.get("motor") not in MOTORS:
        out.append('mély (0q): "motor" = the story engine, one of: ' + ", ".join(sorted(MOTORS)))
    cs, ci = str(v.get("csavar") or "").strip(), v.get("csavar_shot")
    if _words(cs) < 6:
        out.append('mély (0q): "csavar" = the reveal in words (6+): what the viewer learns late that changes the whole story')
    if not isinstance(ci, int) or not (n // 2 <= ci <= n - 2):
        out.append(f'mély (0q): "csavar_shot" = index of the reveal shot, in the second half and not the last ({n // 2}..{n - 2})')
    elif not str(shots[ci].get("narration") or "").strip() and not any(t.get("box") for t in shots[ci].get("text") or []):
        out.append("mély (0q): the reveal shot must say it (a line or a caption)")
    tema = v.get("tema")
    if tema in ("ido", "mindketto"):
        if not silent and not any(not str(s.get("narration") or "").strip() for s in shots[1:]):
            out.append('sad (0q): one WORDLESS beat after the hard line (a shot with no narration, "keep": true, 1.8-3 s): the silence hurts more than words')
        t = sp.get("turn")
        if isinstance(t, int) and n and t < round(0.6 * (n - 1)):
            out.append(f"sad (0q): the turn comes too early (shot {t}); let it sting first: turn at shot {round(0.6 * (n - 1))} or later")
    if tema in ("penz", "mindketto"):
        need = 3 if tema == "penz" else 2
        rich = sum(1 for s in shots if (s.get("fx") or {}).get("coins")
                   or any(x.get("name") == "money_rain" for x in s.get("vfx") or []))
        if rich < need:
            out.append(f"money = spectacular (0q): money storm (fx coins) or vfx money_rain in {need}+ shots (now {rich})")
        if not any(t.get("year") for t in _texts(shots)):
            out.append('money = spectacular (0q): a racing year ticker ({"year": [1979, 2026], "size": 86}) - the decades must fly by')
        cs_ = _counters(shots)
        if not any(_num(c["counter"][1]) >= 100000 or (_num(c["counter"][0]) > 0 and _num(c["counter"][1]) >= 10 * _num(c["counter"][0]))
                   for c in cs_):
            out.append("money = spectacular (0q): one counter must END big: 100,000+ or 10x+ where it started (the jaw-drop number)")
        caps = " ".join(str(t.get("box") or "") for t in _texts(shots))
        if len(cs_) < 2 and not re.search(r"\$\s?\d", caps):
            out.append("money = spectacular (0q): show the OTHER side too - a second counter (spent / lost / the boat's value) or a $ caption")
    return out


def stock_problems(pairs):
    """{path: [problems]} over the film/rope stock from 20261215 on: engines, excuses and objects must vary (0q)"""
    rows = []
    for p, v in pairs:
        f = v.get("format") or v.get("script", {}).get("format")
        if f in ("film", "rope") and os.path.basename(str(p))[:8] >= FROM:
            nar = " ".join(str(s.get("narration") or "") for s in v.get("script", {}).get("shots", [])).lower()
            rows.append((os.path.basename(str(p)), p, v, bool(re.search(EXCUSE, nar))))
    rows.sort(key=lambda r: r[0])
    out = {}
    n = len(rows)
    if n < 4:
        return out
    exc = [r for r in rows if r[3]]
    cap = int(0.3 * n)
    for r in exc[:max(0, len(exc) - cap)]:          # the OLDEST excuse stories get rewritten first
        out.setdefault(r[1], []).append(
            f"stock (0q): {len(exc)} of {n} stories turn on the same excuse (next week / later / soon / let it ring), "
            f"max {cap}: rewrite this one on another engine (motor) without that excuse")
    motors = [r[2].get("motor") for r in rows]
    for i, r in enumerate(rows):
        m = r[2].get("motor")
        if not m:
            continue
        if motors.count(m) > max(2, int(0.25 * n)) and motors.index(m) != i:
            out.setdefault(r[1], []).append(f"stock (0q): motor {m} in {motors.count(m)} stories (max {max(2, int(0.25 * n))}): pick another engine")
        elif i and motors[i - 1] == m:
            out.setdefault(r[1], []).append(f"stock (0q): motor {m} twice in a row - the next video must feel different")
    objs = {}
    for r in rows:
        o = str(r[2].get("targy") or "").strip().lower()
        if o:
            objs.setdefault(o, []).append(r)
    for o, rs in objs.items():
        for r in rs[2:]:
            out.setdefault(r[1], []).append(f'stock (0q): the object "{o}" already carries {len(rs) - 1} stories - find a new one')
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
