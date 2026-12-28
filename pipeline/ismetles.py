"""Anti-repetition rules (owner 2026-11-30, after a creator's automated channel was demonetized for
"repetitive / inauthentic content", video qEh9j5lMvxs). YouTube looks at the CHANNEL as a whole: same title
shape, same opener, same closing line, same hashtag set and same topic again and again = mass-produced template.

Used by pipeline/minoseg.py (flags) and pipeline/napi.py (automatic rotation of closers and hashtags).
"""
import hashlib, re

# ---- closing lines (end card / result card slogan). Rotated: never one of the last 5 videos' closers.
SLOGANS = [
    ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"],
    ["THE HOURS ARE YOURS.", "*SPEND THEM ON PURPOSE.*"],
    ["THEY WON'T ASK FOREVER.", "*SAY YES TODAY.*"],
    ["SOMEDAY IS NOT A DAY.", "*PICK ONE.*"],
    ["TIME DOESN'T WAIT.", "*NEITHER SHOULD YOU.*"],
    ["THE PHONE CAN WAIT.", "*THEY CAN'T.*"],
    ["PUT IT IN THE CALENDAR.", "*THEN SHOW UP.*"],
    ["SMALL HOURS.", "*BIG LIFE.*"],
    ["ONE EVENING A WEEK", "*CHANGES EVERYTHING.*"],
    ["MAKE TIME", "*BEFORE TIME MAKES YOU.*"],
    ["START SMALL.", "*START TODAY.*"],
    ["EVERY DAY COUNTS.", "*MAKE THIS ONE COUNT.*"],
]
MONEY_SLOGANS = [
    ["START SMALL.", "*START TODAY.*"],
    ["TIME IS THE BIGGEST INTEREST.", "*START EARLY.*"],
    ["PAY YOURSELF FIRST.", "*EVERY MONTH.*"],
    ["SMALL HABITS.", "*BIG YEARS.*"],
]


def slogan_key(s):
    return " ".join(w for x in (s or []) for w in re.sub(r"[^A-Z ]", "", str(x).upper()).split())


def pick_slogan(recent_slogans, seed, money=False):
    """A closer not used by the recent videos, chosen stably by seed (the video's key/title)."""
    used = {slogan_key(s) for s in recent_slogans[-5:]}
    pool = (MONEY_SLOGANS + SLOGANS) if money else SLOGANS
    free = [s for s in pool if slogan_key(s) not in used] or pool
    h = int(hashlib.sha1(str(seed).encode()).hexdigest(), 16)
    return free[h % len(free)]


# ---- title shapes. No shape more than 3 times in any 10, never the same as either of the last 2.
def title_shape(t):
    t = (t or "").strip()
    lo = t.lower()
    if lo.startswith("what if"): return "what_if"
    if t.endswith("?"): return "question"
    if ":" in t: return "colon"
    if " = " in t or "→" in t or " vs" in lo: return "equation"
    if re.search(r"\s[-–—]\s", t): return "dash"
    if re.match(r"^\$?[\d,.]+", t) or re.match(r"^(one|two|three|four|five|six|seven|eight|nine|ten|\d+)\b", lo): return "number"
    if len([s for s in re.split(r"[.!]\s+", t) if s.strip()]) >= 2: return "two_beat"
    return "statement"


TITLE_SHAPES = ["question", "statement", "what_if", "number", "colon", "dash", "two_beat", "equation"]

# ---- topics with fixed shares (out of 20): the queue never clusters on one theme.
TOPICS = {"kids": 4, "partner": 3, "parents_grandparents": 4, "friends": 2, "work_life": 3, "phone": 2, "money": 2}


def topic_of(v):
    t = (v.get("topic") or v.get("script", {}).get("topic") or "").strip()
    if t in TOPICS: return t
    txt = " ".join([v.get("title", ""), v.get("caption", ""), " ".join(v.get("hashtags", []))]).lower()
    for k, words in (("money", "money invest saving dollar $ coffee retire"),
                     ("partner", "wife husband partner marriage date love"),
                     ("parents_grandparents", "grandma grandpa mom mother dad's parents visit recipe"),
                     ("friends", "friend"),
                     ("work_life", "work office overtime boss worklife"),
                     ("kids", "kid son daughter child parenting summer drew"),
                     ("phone", "phone screen scroll")):
        if any(w in txt for w in words.split()): return k
    return "phone"


# ---- opener / closer sentences: compare skeletons with names masked.
NAMES = ["Leo", "Tom", "Mia", "Ben", "Lily", "Emma", "Max", "Anna", "Ava", "Noah", "Zoe", "Sam", "Ella", "Jack", "Nora",
         "Owen", "Ruby", "Finn", "Ivy", "Theo", "Lucy", "Eli", "Maya", "Jonah", "Hazel", "Kai", "Rosa", "Milo", "June", "Ezra"]


def skeleton(text):
    t = re.sub(r"\b[A-Z][a-z]+\b", "X", text or "")
    t = re.sub(r"\b(he|she|him|her|his|hers)\b", "p", t.lower())
    return re.findall(r"[a-z]+", t)


def similar(a, b):
    ga = {tuple(a[i:i + 3]) for i in range(len(a) - 2)}
    gb = {tuple(b[i:i + 3]) for i in range(len(b) - 2)}
    return len(ga & gb) / max(1, len(ga | gb))


def tell_lines(v):
    sc = v.get("script", {}).get("scenes", [])
    op = next((x.get("narration", "") for x in sc if x.get("type") == "tell" and x.get("part", "open") == "open"), "")
    en = next((x.get("narration", "") for x in sc if x.get("type") == "tell" and x.get("part") == "end"), "")
    return op, en


def child_name(v):
    op, en = tell_lines(v)
    m = re.match(r"\s*([A-Z][a-z]+)", op) or re.match(r"\s*([A-Z][a-z]+)", en)
    return m.group(1) if m and m.group(1) not in ("Grandpa", "The", "When", "His", "Her") else None


def hashtag_overlap(a, b):
    common = {"shorts", "timeglass", "grandpastories", "grandpaknows", "grandpa"}
    sa = {h.lower().lstrip("#") for h in a} - common
    sb = {h.lower().lstrip("#") for h in b} - common
    return len(sa & sb) / max(1, min(len(sa), len(sb)))


def problems(v, history, ordered=True):
    """history: the videos before this one, oldest first. ordered=False for the stock (forgatokonyvek/), whose posting
    order is decided later by napi.mix_order: then only order-free checks run (sentences, titles)."""
    out = []
    h = [x for x in history if x is not v and x]
    if not ordered:
        return sentence_title_problems(v, h)
    shape = title_shape(v.get("title"))
    last2 = [title_shape(x.get("title")) for x in h[-2:]]
    if shape in last2:
        out.append(f"repetition: title shape '{shape}' same as one of the last 2 videos; use another shape "
                   f"(question / statement / What if... / number + noun / 'Name: subtitle' / dash / two beats / A = B)")
    last10 = [title_shape(x.get("title")) for x in h[-9:]] + [shape]
    if last10.count(shape) > 3:
        out.append(f"repetition: title shape '{shape}' used {last10.count(shape)} times in 10 (max 3)")
    out += sentence_title_problems(v, h[-6:], titles=h)
    tp = topic_of(v)
    if [topic_of(x) for x in h[-2:]].count(tp) >= 2:
        out.append(f"repetition: topic '{tp}' 3 times in a row; set \"topic\" to another direction ({', '.join(TOPICS)})")
    cn = child_name(v)
    if cn and cn in [child_name(x) for x in h[-6:]]:
        out.append(f"repetition: grandchild name {cn} used in the last 6 videos; pick another ({', '.join(NAMES[:12])}, ...)")
    for x in h[-3:]:
        if v.get("hashtags") and x.get("hashtags") and hashtag_overlap(v["hashtags"], x["hashtags"]) >= 0.75:
            out.append("repetition: hashtag set nearly the same as a recent video; mix broad + specific tags")
            break
    sl = v.get("script", {}).get("slogan")
    if sl and slogan_key(sl) in [slogan_key(x.get("script", {}).get("slogan")) for x in h[-5:]]:
        out.append("repetition: closing slogan same as one of the last 5 videos (pick from pipeline/ismetles.py SLOGANS, or leave it out: napi rotates it)")
    return out


def sentence_title_problems(v, h, titles=None):
    out = []
    op, en = tell_lines(v)
    for x in h:
        xo, xe = tell_lines(x)
        if op and xo and similar(skeleton(op), skeleton(xo)) >= 0.4:
            out.append(f"repetition: opener sentence has the same shape as '{xo}'; write it a new way")
            break
    for x in h:
        xo, xe = tell_lines(x)
        if en and xe and similar(skeleton(en), skeleton(xe)) >= 0.4:
            out.append(f"repetition: closing lesson sentence has the same shape as '{xe}'; write it a new way")
            break
    t = (v.get("title") or "").lower()
    for x in (titles if titles is not None else h):
        xt = (x.get("title") or "").lower()
        if xt and similar(re.findall(r"[a-z0-9$]+", t), re.findall(r"[a-z0-9$]+", xt)) >= 0.5:
            out.append(f"repetition: title too close to an earlier video '{x.get('title')}'")
            break
    return out


def stock_problems(stock):
    """{path: [problems]} for title shapes that dominate the stock (max 35% each)."""
    out = {}
    shapes = [(p, title_shape(v.get("title"))) for p, v in stock]
    lim = max(2, int(len(shapes) * 0.35))
    for sh in set(x for _, x in shapes):
        ps = [p for p, x in shapes if x == sh]
        for p in ps[lim:]:
            out.setdefault(p, []).append(f"repetition: title shape '{sh}' is {len(ps)} of {len(shapes)} stock titles (max {lim}); retitle with another shape")
    return out


def order_score(v, recent):
    """lower = better next pick after the recent videos (napi.mix_order)."""
    sc = 0
    if title_shape(v.get("title")) in [title_shape(x.get("title")) for x in recent[-2:]]: sc += 2
    if topic_of(v) in [topic_of(x) for x in recent[-2:]]: sc += 2
    if child_name(v) and child_name(v) in [child_name(x) for x in recent[-6:]]: sc += 1
    try:                                  # owner 2026-12-15: the story places always different (pipeline/helyszin.py)
        import helyszin
        sc += helyszin.order_penalty(v, recent)
    except Exception:
        pass
    return sc


# ---- post text: several description layouts, rotated by key (same caption, different structure).
LAYOUTS = [
    "{caption}\n\n{tags}",
    "{caption}\n\n{question}\n\n{tags}",
    "{hook}\n\n{caption}\n\n{tags}",
    "{caption} {question}\n\n{tags}",
    "{caption}\n\n— Grandpa\n\n{tags}",
]
QUESTIONS = ["Who would you call tonight?", "What would you plan for this weekend?", "Who is waiting for your time?",
             "When did you last do this?", "What will you say yes to this week?", "Who taught you this?",
             "What's one hour you'd take back?", "Tag someone who needs to hear this."]


def post_text(it):
    key = str(it.get("key") or it.get("title"))
    h = int(hashlib.sha1(key.encode()).hexdigest(), 16)
    tags = it.get("hashtags", [])
    tags = tags[h % len(tags):] + tags[:h % len(tags)] if tags else []
    tag_txt = " ".join("#" + t.lstrip("#").replace(" ", "") for t in tags)
    lay = LAYOUTS[h % len(LAYOUTS)]
    return lay.format(caption=it.get("caption", ""), tags=tag_txt, question=it.get("question") or QUESTIONS[(h // 7) % len(QUESTIONS)],
                      hook=it.get("title", "")).strip(), tag_txt


def script_slogan(script):
    if script.get("slogan"): return script["slogan"]
    for x in script.get("scenes", []):
        if x.get("slogan"): return x["slogan"]
    return ["YOU ONLY HAVE ONE LIFE.", "*DON'T MISS IT.*"]


def rotate_closer(script, recent_scripts, seed):
    """Give the video a closing line no recent video used (owner 2026-11-30). Every slogan in the script
    (top level, result/goal/m_end scenes) becomes the same new line. "slogan_fixed": true keeps a hand-written one."""
    if script.get("slogan_fixed"): return script_slogan(script)
    money = '"prefix": "$"' in str(script).replace("'", '"') or script.get("topic") == "money"
    new = pick_slogan([script_slogan(s) for s in recent_scripts], seed, money)
    script["slogan"] = new
    for x in script.get("scenes", []):
        if "slogan" in x: x["slogan"] = new
    return new


# Grandpa's closing line in the host shot of short / comparison videos (when the script has no "host_line")
HOST_LINES = {
    "time": [["PLAN THE TIME", "*THAT MATTERS, KIDDO.*"], ["WRITE THEM IN FIRST,", "*THE REST CAN WAIT.*"],
             ["I WISH SOMEONE", "*HAD TOLD ME THIS.*"], ["PICK ONE EVENING.", "*KEEP IT FOR THEM.*"],
             ["THE CALENDAR NEVER LIES,", "*KIDDO.*"], ["ASK ME HOW I KNOW.", "*I MISSED SOME.*"]],
    "summary": [["SMALL HOURS ADD UP,", "*KIDDO.*"], ["DO THE MATH ONCE.", "*THEN DECIDE.*"],
                ["NUMBERS DON'T LIE,", "*BUT THEY CAN CHANGE.*"], ["COUNT THEM NOW,", "*NOT LATER.*"]],
    "money": [["START SMALL.", "*START TODAY, KIDDO.*"], ["I STARTED LATE.", "*DON'T COPY ME.*"],
              ["TIME DOES THE HEAVY", "*LIFTING, KIDDO.*"], ["A LITTLE, OFTEN.", "*THAT'S THE SECRET.*"]],
}


def rotate_host_line(script, recent_scripts, seed):
    if script.get("host_line") or script.get("format", "story") == "story": return script.get("host_line")
    money = '"prefix": "$"' in str(script).replace("'", '"') or script.get("topic") == "money"
    pool = HOST_LINES["money" if money else ("summary" if script.get("format") == "summary" else "time")]
    used = {slogan_key(s.get("host_line")) for s in recent_scripts[-4:]}
    free = [x for x in pool if slogan_key(x) not in used] or pool
    script["host_line"] = free[int(hashlib.sha1(str(seed).encode()).hexdigest(), 16) % len(free)]
    return script["host_line"]


def rotate_opener(script, recent_scripts, seed):
    """owner 2026-12-11: every video opens with Grandpa's bleeped swear line (engine/nyito.py). Never the same line or the
    same swear word as the last videos (anti-repetition). A writer's own opener stays unless it repeats a recent line."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
    import nyito
    op = script.get("opener")
    if not nyito.ENABLED:                 # owner 2026-12-23: no swearing at the start any more
        if op:
            script["opener"] = False
        return None
    if op is False:
        return None
    if script.get("format") not in nyito.FORMATS and not op:
        return None
    used = [nyito.line_text(s["opener"]) for s in recent_scripts if isinstance(s.get("opener"), dict)]
    last_words = [nyito.mask(s["opener"].get("word", "")).lower().strip(".,!?'") for s in recent_scripts[-2:]
                  if isinstance(s.get("opener"), dict)]
    if isinstance(op, dict) and op.get("word") and nyito.line_text(op) not in used and nyito.clean_parts(op):
        op["word"] = nyito.mask(op["word"])
        return op
    pool = [l for l in nyito.LINES if nyito.line_text(l) not in used
            and nyito.mask(l["word"]).lower().strip(".,!?'") not in last_words]
    held = op.get("kid") if isinstance(op, dict) else None       # what the child holds belongs to the story, keep it
    script["opener"] = nyito.pick(script, used + [nyito.line_text(l) for l in nyito.LINES if l not in pool], str(seed))
    if held:
        script["opener"] = dict(script["opener"], kid=held)
    return script["opener"]
