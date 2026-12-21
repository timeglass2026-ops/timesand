"""Helyszín-változatosság (owner 2026-12-15 12:28 UTC): "ahol mesél a nagypapa az maradhat mindig ugyan az a helyszín
de a történetekben meg az összehasonlító videókban mindig más legyen a helyszín mindig változatos legyen"
= Grandpa may always tell it from the same place (his den), but the places of the stories and of the comparison
videos must always be different, always varied.

A FILM / ROPE shot with the boss Grandpa in it (look grandpa*) is the narration frame: its set does not count. Every
other shot is the story, and its set is a story place. Before 2026-12-15 nine films in a row told their stories in the
same four places (apartment, office, street, stairs); engine/anim/places.py added six more (park, home, diner,
hospital, beach, station), each with a time of day and a season.

Rules (pipeline/minoseg.py, for film/rope scripts written after the request; napi.py orders the stock by them too):
1. A story with 3+ story shots happens in at least 2 places.
2. Its main place (the place with the most story shots; ROPE: not counting its stairs, the climb metaphor) is not
   the main place of any of the last 3 videos in the studio, nor of another script in the stock.
3. At least one story place that neither of the last 2 videos used: every video shows the viewer somewhere new.
"""
import json
import os
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NARRATION = "den"                 # Grandpa's own room: the same every time (the brand)
CUTOFF = "20261215-13"            # scripts written after the owner's request (file names start YYYYMMDD-HHMM)
STORY_SETS = ("park", "home", "diner", "hospital", "beach", "station",       # new 2026-12-15 (anim/places.py)
              "apartment", "office", "street", "bar", "stairs")
NEW_SETS = STORY_SETS[:6]


def _fmt(v):
    return v.get("format") or v.get("script", {}).get("format")


def _set_name(sh):
    s = sh.get("set", "den")
    if isinstance(s, dict):
        n = str(s.get("name", "den"))
        return n + ":" + str(s.get("kind", "cars")) if n == "lot" else n     # BIZ: each business is its own place
    return str(s)


def is_narration(sh):
    """a shot with the boss Grandpa (present day): the frame, wherever it is"""
    return any(str(a.get("look", "")).startswith("grandpa") for a in sh.get("actors", []) if isinstance(a, dict))


def story_places(v):
    """the story places of a video, one per story shot, in film order"""
    if isinstance(v, dict) and v.get("script", {}).get("silent"):
        import tortenetiro                      # silent films: each half of a split shot is a story place
        v = tortenetiro.flatten(v)
    s = v.get("script", v) if isinstance(v, dict) else {}
    return [_set_name(sh) for sh in s.get("shots", []) if isinstance(sh, dict) and not is_narration(sh)]


def main_place(v):
    """the place where most of the story happens (ROPE: its stairs are the climb metaphor, the real places count)"""
    pl = story_places(v)
    if _fmt(v) == "rope" and any(p != "stairs" for p in pl):
        pl = [p for p in pl if p != "stairs"]
    if not pl:
        return None
    c = Counter(pl)
    best = max(c.values())
    return next(p for p in pl if c[p] == best)


def recent_videos(n=4, root=ROOT):
    """the last n film/rope videos of the studio queue (rejected and archived ones left out), oldest first"""
    out = []
    for p in (Path(root) / "varolista").glob("*.json"):
        if p.name.startswith("_"):
            continue
        try:
            v = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if v.get("status") in ("rejected", "archived") or _fmt(v) not in ("film", "rope"):
            continue
        out.append(v)
    out.sort(key=lambda v: (v.get("created", ""), v.get("key", "")))
    return out[-n:]


def problems(path, v, others=(), recent=None):
    """place-variety problems of one stock script (others = the rest of the stock)"""
    if os.path.basename(str(path))[:11] < CUTOFF or _fmt(v) not in ("film", "rope"):
        return []
    out = []
    pl = story_places(v)
    if len(pl) >= 3 and len(set(pl)) < 2:
        out.append("places (owner 2026-12-15: the story places always varied): all %d story shots are in the %s; tell "
                   "it in 2+ places (%s)" % (len(pl), pl[0], ", ".join(STORY_SETS)))
    recent = recent_videos() if recent is None else list(recent)
    mp = main_place(v)
    if mp:
        for x in recent[-3:]:
            if main_place(x) == mp:
                out.append("places: the story mostly happens in the %s, like \"%s\" (one of the last 3 videos in the "
                           "studio); move it to another place (new: %s)" % (mp, x.get("title"), ", ".join(NEW_SETS)))
                break
        for o in others:
            if o is v or not isinstance(o, dict) or _fmt(o) not in ("film", "rope") or o.get("title") == v.get("title"):
                continue
            if main_place(o) == mp:
                out.append("places: same main story place (%s) as the stock script \"%s\"; every script in the stock "
                           "needs its own" % (mp, o.get("title")))
                break
    if pl and recent:
        seen = set(p for x in recent[-2:] for p in story_places(x))
        if not set(pl) - seen:
            out.append("places: every story place here (%s) was in the last 2 videos too; add at least one place the "
                       "viewer has not just seen" % ", ".join(sorted(set(pl))))
    return out


def order_penalty(v, recent):
    """napi.mix_order: higher = worse next pick after the recent videos (same places again)"""
    if _fmt(v) not in ("film", "rope"):
        return 0
    sc = 0
    mp = main_place(v)
    if mp and mp in [main_place(x) for x in recent[-2:] if _fmt(x) in ("film", "rope")]:
        sc += 2
    pl = set(story_places(v))
    seen = set(p for x in recent[-2:] if _fmt(x) in ("film", "rope") for p in story_places(x))
    if pl and not pl - seen:
        sc += 1
    return sc
