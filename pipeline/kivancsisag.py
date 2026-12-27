"""Curiosity checks (owner 2026-12-27, two reference videos: "use every word they say so that our videos get more views").

For film/rope scripts named 20261228 or later:

OPEN LOOPS (@seo.bros: "Every line answered something and gave you something to wonder about. You didn't scroll."):
  "hurkok": [{"nyit": 0, "kerdes": "why was the seat empty?", "zar": 7}, ...]
  nyit = the shot whose line makes the viewer ask, kerdes = the question in the viewer's own words, zar = the shot
  that answers it. The big question opens in shot 0 and is answered near the end; whenever one closes, another is
  still open; no stretch of the film goes by without a new question.
HOOK (@contentlab.cc: 21 formulas and a score for the first line): "horog": one of HOROG; hookscore() only finds vague or slow lines, it forecasts nothing.
TITLE (same video: truncation, duplication, vagueness): cut off on a phone, the same as the first line, empty words.
DEAD AIR (same video): dead_air(words) lists the silences of a finished voice track that are too long.

problems(path, v) = hard problems for minoseg.py, advice(path, v) = tips.
    python pipeline/kivancsisag.py FILE.json ...        prints both
"""
import json
import os
import re
import sys

FROM = "20261228"

# our own 21 opening shapes, each with an example in Grandpa's voice; rotate them (never the same twice in a row)
HOROG = {
    "ures_hely": "someone is missing where they should be: One seat stayed empty.",
    "utolso": "the last time, before anyone knew it was the last: That was our last phone call.",
    "ket_elet": "two people, one start, two ends: Same pay. One of them died broke.",
    "titok": "somebody hid something: My wife kept a box I never asked about.",
    "tul_keso": "the door just closed: I got there eleven minutes late.",
    "furcsa_targy": "an object that does not fit: He kept a lunch bill for forty years.",
    "szam_utes": "a number that hurts: Nine summers. That's all you get.",
    "kisebb_nyer": "the small one beats the big one: The janitor left eight million dollars.",
    "vallomas": "Grandpa admits it: I missed it. On purpose.",
    "tiltas": "he forbids it, no reason yet: Never sell your father's watch.",
    "kerdes_gyerek": "a child asks what no one can answer: Dad, do you live at work?",
    "megszakitas": "the story starts in the middle: So I left the car running.",
    "ellentmondas": "it cannot be true, and it is: The richest day cost me nothing.",
    "ara_volt": "what it really cost: That signature cost me a daughter.",
    "fogadas": "a bet: He bet me one dollar I would quit.",
    "level": "words found late: She wrote it down the night I left.",
    "ismetlodes": "it happens again: Then my son did it to me again.",
    "ora": "a clock is running: Curtain up in six minutes.",
    "elvitte": "something was taken away: They sold the house with her piano in it.",
    "senki_se": "nobody noticed: Nobody asked why he stopped coming.",
    "mi_lett_volna": "the other road: What if I had said no?",
}
VAGUE = (r"\b(?:things?|stuff|something|amazing|incredible|unbelievable|life[- ]changing|secrets?|tips?|the truth|"
         r"everything|important|lessons?|journey|must[- ]see|you won'?t believe)\b")
SLOW = (r"^(?:well|hello|hi|hey|today|in this|welcome|let me|once upon|there (?:was|is|are)|this is a story|when i was)\b")
GAP = (r"\bempty\b|\blast\b|\bnever\b|\bnobody\b|\bno one\b|\bstopped\b|\bmissing\b|\bmissed\b|\bgone\b|\blate\b|\bonly\b|"
       r"\bbefore\b|\bwhy\b|\bwho\b|\bwhat\b|\bhow\b|\bhid(?:den)?\b|\bkept\b|\bleft\b|\blied\b|\bwrong\b|\bcost\b|\buntil\b|"
       r"\bexcept\b|\bbut\b|\bsold\b|\bbroke\b|\bagain\b|\binstead\b|\bquit\b|\ball you get\b|\bin \w+ minutes\b|\?")
PERSON = (r"\b(?:i|he|she|they|we|you|me|us|him|her|my|his|their|your|our|mine|wife|son|daughter|father|mother|dad|mom|"
          r"brother|sister|boy|girl|kid|kids|boss|friend|neighbou?r|janitor|grandson|granddaughter|grandpa)\b")
NUM = (r"\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|sixty|hundred|"
       r"thousand|million)\b")
TITLE_MAX = 55                      # a longer title is cut off under a Short on a phone (rule of thumb, not a YouTube number)


def _gated(path, v):
    f = v.get("format") or v.get("script", {}).get("format")
    return f in ("film", "rope") and os.path.basename(str(path)).replace("-", "")[:8] >= FROM


def _words(t):
    return re.findall(r"[a-z0-9$']+", str(t or "").lower())


def hookscore(line):
    """(0..10, what is missing): how hard the first line pulls"""
    t, w = str(line or "").strip().lower(), _words(line)
    s, miss = 0, []
    for ok, pts, what in (
            (2 <= len(w) <= 9, 2, "2-9 words"),
            (re.search(GAP, t), 3, "a gap: something is missing, late, hidden or unexplained"),
            (re.search(PERSON, t), 1, "a person"),
            (re.search(NUM, t), 1, "a number"),
            (not re.search(SLOW, t), 1, "no slow start (well, today, when I was ...)"),
            (not re.search(VAGUE, t), 1, "no vague words"),
            (w and max(len(x) for x in w) <= 9, 1, "plain short words")):
        if ok:
            s += pts
        else:
            miss.append(what)
    return s, miss


def title_problems(title, first=""):
    out, t = [], str(title or "").strip()
    if len(t) > TITLE_MAX:
        out.append(f"title: {len(t)} characters, a phone cuts it at about {TITLE_MAX}: '{t[:TITLE_MAX].rsplit(' ', 1)[0]}...'")
    m = re.search(VAGUE, t.lower())
    if m:
        out.append(f"title: '{m.group(0)}' is vague, name the real object, person or number")
    a, b = set(_words(t)), set(_words(first))
    if len(b) > 2 and len(a & b) / len(a | b) > .7:
        out.append("title: says the same as the first line; the title asks, the first line must add something new")
    return out


def loop_problems(v):
    shots = v.get("script", {}).get("shots", [])
    n = len(shots)
    said = [i for i, s in enumerate(shots) if str(s.get("narration") or "").strip() or s.get("text")]
    loops = v.get("hurkok")
    if not isinstance(loops, list) or not loops:
        return ['curiosity: "hurkok" = the questions the film keeps open: '
                '[{"nyit": shot, "kerdes": "what the viewer asks?", "zar": shot}, ...]']
    out, ok = [], []
    for k, h in enumerate(loops):
        a, b = h.get("nyit"), h.get("zar")
        if not (isinstance(a, int) and isinstance(b, int) and 0 <= a < b < n):
            out.append(f"curiosity: loop {k + 1}: nyit < zar, both shot numbers 0..{n - 1}")
        elif len(_words(h.get("kerdes"))) < 3 or not str(h["kerdes"]).strip().endswith("?"):
            out.append(f"curiosity: loop {k + 1}: kerdes = the question in the viewer's own words, ending with ?")
        else:
            ok.append((a, b, str(h["kerdes"])))
    if out:
        return out
    late = round(.7 * (n - 1))
    if not any(a == 0 and b >= late for a, b, _ in ok):
        out.append(f"curiosity: the big question opens in shot 0 and is answered in shot {late} or later")
    last = max(b for _, b, _ in ok)
    for a, b, q in ok:
        if b < last and not any(x <= b < y for x, y, _ in ok):
            out.append(f"curiosity: after shot {b} ('{q}' is answered) nothing is open: open the next question first")
    marks = sorted({a for a, _, _ in ok}) + [last]
    for p, q in zip(marks, marks[1:]):
        if sum(p < i < q for i in said) > 2:
            out.append(f"curiosity: no new question between shots {p} and {q}: every line answers one and opens another")
    need = max(3, round(len(said) / 3))
    if len(ok) < need:
        out.append(f"curiosity: {need}+ open questions for a film of {len(said)} lines (now {len(ok)})")
    return out


def _spoken(v):
    return [str(s["narration"]).strip() for s in v.get("script", {}).get("shots", []) if str(s.get("narration") or "").strip()]


def problems(path, v):
    if not _gated(path, v):
        return []
    first = (_spoken(v) or [""])[0]
    out = loop_problems(v)
    if v.get("horog") not in HOROG:
        out.append('hook: "horog" = the opening shape, one of: ' + ", ".join(HOROG))
    return out + title_problems(v.get("title") or v.get("script", {}).get("title"), first)


def advice(path, v):
    if not _gated(path, v):
        return []
    out, first = [], (_spoken(v) or [""])[0]
    if first and hookscore(first)[0] < 7:
        # only a tip: on our own 24 narrated videos (2026-12-27) the score did not follow views (rank correlation 0.16)
        # or the share watched (0.02)
        out.append(f"hook: '{first}' may be vague or slow; missing: " + "; ".join(hookscore(first)[1]))
    flat = [x for x in _spoken(v)[1:-1] if not re.search(GAP, x.lower())]
    return out + [f"curiosity: '{x}' only tells; end it so that the viewer needs the next line" for x in flat[:3]]


def stock_problems(pairs):
    """the same opening shape never twice in a row"""
    rows = sorted((os.path.basename(str(p)), p, v.get("horog")) for p, v in pairs if _gated(p, v))
    return {b[1]: [f"hook: {b[2]} twice in a row, pick another opening shape"]
            for a, b in zip(rows, rows[1:]) if b[2] and a[2] == b[2]}


def dead_air(words, end=None, limit=1.6):
    """words: [(word, start, end)] of the finished voice; [(from, to)] of the silences that are too long"""
    out, t = [], 0.0
    for _, a, b in words:
        if a - t > limit:
            out.append((round(t, 2), round(a, 2)))
        t = max(t, b)
    if end is not None and end - t > limit + .8:
        out.append((round(t, 2), round(end, 2)))
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        with open(p, encoding="utf-8") as f:
            v = json.load(f)
        for x in problems(p, v):
            print("HIBA  ", p, x)
        for x in advice(p, v):
            print("tanács", p, x)
