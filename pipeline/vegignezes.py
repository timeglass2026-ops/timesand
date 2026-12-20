"""WATCH TO THE END rules (owner 2026-12-03: "10,000 YouTube views this week; much more interesting videos, people
must be forced to watch to the end").

Why (our numbers + the 2026 Shorts guides):
- Our winner "10 minutes at bedtime. Who wins?" (25 s MONO race, a question + two labelled sides on frame 0):
  953 views in 13 h, 54% stayed. Our flop "He said next weekend." (38 s plain statement): 25% stayed.
- 100% of our YouTube viewers are new and the biggest group is male 13-17: they decide in about 2 s.
- Shorts guides (vidIQ, OpusClip, Virvid 2026): the full hook within 2-2.5 s, a new picture every 2-3 s, open the loop
  and close it only at the end, a mid-video re-hook, 20-40 s, an ending that loops back into the start.

Every check says WHY. Scripts named from RULES_FROM on (forgatokonyvek/YYYYMMDD-...) and new studio items (key from
RULES_FROM on) must pass; older ones only get the advice printed.

    from vegignezes import end_problems
    hard, advice = end_problems(path_or_key, item)
"""
import os
import re

RULES_FROM = "20261203"

# max seconds per format: the length people actually finish (winner 25 s; legends were 50-60 s)
MAX_S = {"mono": 30, "house": 36, "quad": 30, "escape": 36, "legend": 42, "drama": 42, "pulse": 30, "summary": 16, "ages": 45, "metaphor": 32,
         "allegory": 32, "compare": 22, "whatif": 62}
OPEN_LOOP = re.compile(r"\b(watch|wait|guess|look at|until|who wins|which one|which house|the last|ending|then this|"
                       r"count)\b|\?", re.I)
FAMOUS_TIME = re.compile(r"\b(\d+|one|two|three|four|five|ten)\b", re.I)


def fmt(v):
    s = v.get("script", v)
    return v.get("format") or s.get("format") or "long"


def scene_len(x):
    """the real length: a narrated scene lasts as long as the voice (about 2.9 words a second + 0.5 s; measured on
    the Kokoro narrator 2026-12-03), even if "duration" says less."""
    d = float(x.get("duration", 2.5))
    words = len((x.get("narration") or "").split())
    return max(d, words / 2.9 + 0.5) if words else d


def total(sc):
    return sum(scene_len(x) for x in sc)


def hook_text(h):
    parts = list(h.get("title") or []) + [l.get("text", "") for l in h.get("lines", [])]
    parts.append(h.get("narration") or "")
    if h.get("stamp"):
        parts.append(h["stamp"].get("text", ""))
    return " ".join(parts)


def frame0_event(h):
    """something on screen at 0.0 that is not just words: a rolling number, a stamp, a counter, a labelled pair."""
    if any(float(c.get("at", 1)) <= 0.2 for c in h.get("counters", [])):
        return True
    if h.get("stamp") and float(h["stamp"].get("at", 1)) <= 0.2:
        return True
    if h.get("type") == "house" and (h.get("left", {}).get("num") or h.get("right", {}).get("num")):
        return True
    if h.get("type") == "escape" and (h.get("week") or h.get("chart") or h.get("days")):
        return True
    if h.get("type") == "quad" and sum(1 for p in h.get("panels", []) if p.get("label")) >= 2:
        return True
    if h.get("type") == "pulse" and h.get("counter"):
        return True
    if any(isinstance(f, dict) and isinstance(f.get("tag"), dict) and f["tag"].get("from") not in (None, f["tag"].get("to")) and float(f["tag"].get("at", 0)) <= 0.2
           for f in h.get("figures", [])):          # whatif: the number above YOUR head rolls from frame 0
        return True
    labels = [f for f in h.get("figures", []) if f.get("label")]
    return len(labels) >= 2


def rehook(x):
    """a mid-video re-hook: a punch word, a stamp, a lead flip / dimmed loser, a shake, a 'but/then' turn."""
    if x.get("punch") or x.get("stamp") or x.get("shake") or x.get("lead") == "right":
        return True
    if x.get("dim_at") is not None or x.get("winner") is not None or any(p.get("stamp") for p in x.get("panels", [])):
        return True
    if any((x.get(k) or {}).get("elder") is False for k in ("left", "right")):
        return True
    if any(f.get("dim") for f in x.get("figures", [])):
        return True
    t = " ".join([x.get("narration") or "", x.get("caption") or ""] + list(x.get("title") or []))
    return bool(re.search(r"\b(but|then|until|flips?|suddenly|plot twist)\b", t, re.I))


def short_view(sc):
    """WHAT IF: one script holds the long 16:9 video and the Short; the Short is what is posted and checked."""
    return [dict(x, narration=x.get("short_narration", x.get("narration", ""))) for x in sc
            if x.get("short") is not False and x.get("only") != "long"]


def end_problems(name, v):
    s = v.get("script", v)
    sc = s.get("scenes", [])
    f = fmt(v)
    if f == "whatif":
        sc = short_view(sc)
    out = []
    if not sc:
        return [], []
    tot = total(sc)
    mx = MAX_S.get(f)
    if mx and tot > mx:
        out.append(f"end: {f} is {tot:.0f} s, keep it under {mx} s (our winner was 25 s; a 38-60 s video loses most viewers before the payoff)")
    h = sc[0]
    if float(h.get("duration", 2.5)) > 3.4:
        out.append("end: the hook scene max 3.4 s (the whole hook must land in about 2.5 s)")
    if not frame0_event(h):
        out.append("end: frame 0 needs a moving number / stamp / two labelled sides (the winner had 2 labelled dads + a question)")
    ht = hook_text(h)
    if f in ("mono", "house", "quad", "compare", "allegory", "metaphor") and "?" not in ht and not re.search(r"\d", ht):
        out.append("end: comparison hook = a QUESTION ('WHO WINS?') or a number on frame 0 (statement hooks kept 25%)")
    if f == "legend" and not re.search(r"\d|fired|failed|trash|bankrupt|rejected|broke|no\b|never|nobody|stolen|took", ht, re.I):
        out.append("end: legend hook = the twist first (fired / rejected / threw it away / a shocking number), not the birth")
    # a re-hook between 30% and 75% of the runtime
    acc = 0.0; mid = False
    for x in sc:
        start = acc; acc += scene_len(x)
        if 0.3 * tot <= start <= 0.75 * tot and rehook(x):
            mid = True
    if not mid:
        out.append("end: add a re-hook in the middle (punch word, stamp, lead flip, 'BUT...'): people leave at 6-15 s when nothing turns")
    long_scenes = [i + 1 for i, x in enumerate(sc[1:-1], 1) if scene_len(x) > 4.6]
    if long_scenes:
        out.append(f"end: scenes {long_scenes} are over 4.6 s: a new picture every 2-4 s")
    if not OPEN_LOOP.search(v.get("caption", "") + " " + v.get("title", "")):
        out.append("end: title or caption must open a loop ('Watch year 3...', 'Who wins?', 'Wait for the last part')")
    last = sc[-1]
    if not (last.get("slogan") or last.get("punch") or last.get("title")):
        out.append("end: the last scene answers the hook in big words (then the slogan), so the replay loops")
    nm = os.path.basename(str(name or ""))
    key = re.sub(r"\D", "", nm)[:8]
    if key and key >= RULES_FROM:
        return out, []
    return [], out
