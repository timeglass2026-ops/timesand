"""The YouTube team (owner 2026-12-27: "Epitsd bele ezt nekünk", the 11-role youtube-agent skill). The roles live in
.claude/skills/youtube-agent; this file does the part of their work that needs no human, on our own numbers:

  yt-retention  where each video loses most people, and which line was heard there (YouTube's real curve)
  yt-edit       the length: seconds per spoken word of our last films -> a word budget for the next script
  yt-package    title check of the videos that still wait for posting
  yt-chapters   a valid chapter list in the description of a long video ("fejezetek" in the item)
  yt-audit      ONE fix for the week, chosen by the numbers

Runs at the end of pipeline/elemzo.py -> elemzes/YT-CSAPAT.md (Hungarian) and elemzes/ytcsapat.json (the writer reads it).
    python3 pipeline/ytcsapat.py                      # rebuild both from the stored numbers
    problems(path, v), advice(path, v)                # used by minoseg.py
"""
import datetime as dt
import json
import os
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
OUT = ROOT / "elemzes"
FROM = "20261228"
MAX_S = 32.0            # CLAUDE_FELADAT.md: films 22-32 s
MIN_WORDS = 45          # engine/anim/film.py refuses less
MIN_VIEWS = 100         # below this one viewer moves the curve by a percent
LATE = 8.0              # the second where "still watching" is read


def _spec(v):
    return v.get("script") or {}


def _shots(v):
    return _spec(v).get("shots") or _spec(v).get("scenes") or []


def _words(v):
    return sum(len(str(s.get("narration") or "").split()) for s in _shots(v))


def _film(v):
    return (v.get("format") or _spec(v).get("format")) in ("film", "rope") and not v.get("long") and _spec(v).get("aspect") != "16:9"


# ---------------------------------------------------------------- yt-retention
def held(curve, dur, t):
    """share of the people who started that is still there at second t. YouTube counts replays too (a Short loops), so the
    raw curve starts above 100%: always divide by its own start."""
    import elemzo
    a0 = elemzo.at(curve, 0)
    return elemzo.at(curve, min(1.0, t / dur)) / a0 if a0 and dur else None


def leak(it, curve, span=2.0):
    """the 2 seconds that lose the most people (not the first second, not the last 3: there the loop starts again)"""
    dur = float(it.get("duration") or 0)
    if not curve or dur < 8:
        return None
    best, t = None, 1.0
    while t + span <= dur - 1:
        d = held(curve, dur, t) - held(curve, dur, t + span)
        if best is None or d > best[0]:
            best = (d, t)
        t += 0.5
    d, t = best
    sh = _shots(it)
    x = next((x for x in it.get("timeline") or [] if x["start"] <= t + span / 2 < x["end"]), None)
    said = str(sh[x["i"]].get("narration") or "").strip() if x and x["i"] < len(sh) else ""
    return dict(at=t, to=t + span, loss=round(d, 3), shot=x and x["i"], set=x and x.get("set"), line=said)


# ---------------------------------------------------------------- yt-edit: how long will it be?
def pace(items, n=10):
    """seconds of finished film per spoken word, from the newest n narrated films (measured, None without data)"""
    rows = [(str(i.get("created") or i.get("key")), float(i["duration"]) / _words(i))
            for i in items if _film(i) and i.get("duration") and _words(i) >= MIN_WORDS]
    rows = [p for _, p in sorted(rows)][-n:]
    return round(statistics.median(rows), 3) if len(rows) >= 3 else None


def budget(p):
    return max(MIN_WORDS, int(MAX_S / p)) if p else None


# ---------------------------------------------------------------- the weekly picture
def build(items, stats, today=None):
    rows = []
    for it in items:
        s = stats.get(it.get("key"), {})
        c, dur = s.get("curve"), float(it.get("duration") or 0)
        if it.get("status") != "posted" or it.get("long") or not c or not dur or (s.get("views") or 0) < MIN_VIEWS:
            continue
        rows.append(dict(key=it["key"], title=it.get("title"), posted=str(it.get("posted_at") or "")[:10], seconds=round(dur, 1),
                         views=s["views"], avg_pct=s.get("averageViewPercentage"), avg_s=s.get("averageViewDuration"),
                         held_8s=round(held(c, dur, LATE), 3) if dur > LATE else None, leak=leak(it, c)))
    rows.sort(key=lambda r: r["posted"])
    med = lambda xs: round(statistics.median(xs), 1) if xs else None
    groups = []
    for name, lo, hi in (("26 mp alatt", 0, 26), ("26-31 mp", 26, 31), ("31-36 mp", 31, 36), ("36 mp felett", 36, 999)):
        g = [r for r in rows if lo <= r["seconds"] < hi and r["avg_pct"] is not None]
        if g:
            groups.append(dict(len=name, n=len(g), avg_pct=med([r["avg_pct"] for r in g]), avg_s=med([r["avg_s"] for r in g]),
                               views=med([r["views"] for r in g])))
    p = pace(items)
    waiting = [it for it in items if it.get("status") in ("new", "approved") and not it.get("long")]
    too_long = [dict(key=i["key"], title=i.get("title"), seconds=i["duration"]) for i in waiting if float(i.get("duration") or 0) > MAX_S]
    import kivancsisag
    titles = [dict(key=i["key"], title=i.get("title"), issues=x) for i in waiting
              for x in [kivancsisag.title_problems(i.get("title"))] if x]
    leaks = [r["leak"]["at"] for r in rows if r["leak"]]
    d = dict(updated=(today or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%d %H:%M UTC"), videos=rows, by_length=groups,
             pace=p, word_budget=budget(p), max_seconds=MAX_S, waiting=len(waiting), too_long=too_long, titles=titles,
             leak_at=med(leaks), held_8s=round(statistics.median([r["held_8s"] for r in rows if r["held_8s"]]), 3) if rows else None)
    d["fix"] = one_fix(d)
    return d


def one_fix(d):
    """yt-audit: one fix, the biggest first"""
    if len(d["videos"]) < 5:
        return "Még kevés a mért videó, ezen a héten nincs mit javítani a számok alapján."
    if d["waiting"] and len(d["too_long"]) / d["waiting"] > .3:
        return (f"Túl hosszúak a filmek: a várakozó {d['waiting']} videóból {len(d['too_long'])} hosszabb {MAX_S:.0f} mp-nél. "
                f"Az új filmek legfeljebb {d['word_budget'] or MIN_WORDS} szóból álljanak.")
    if d["held_8s"] and d["held_8s"] < .6:
        return (f"A {LATE:.0f}. mp-ig a nézők {round(100 * (1 - d['held_8s']))}%-a elmegy, a legtöbben a {d['leak_at']:.0f}. mp körül: "
                "a második mondat alatt is történjen valami a képen, ne csak beszéljen.")
    if d["titles"]:
        return f"{len(d['titles'])} várakozó videónak hibás a címe (lent)."
    return "A hossz, a nyitás és a címek rendben: a következő lépés új téma kipróbálása."


def report(d):
    L = ["# YouTube-csapat: heti kép", "", f"Frissítve: {d['updated']}. A saját YouTube-számainkból, automatikusan.", "",
         "## Az egy javítás", "", d["fix"], "", "## Hossz", "", "| hossz | videó | végignézve | nézett mp | nézés (medián) |", "|---|---|---|---|---|"]
    L += [f"| {g['len']} | {g['n']} | {g['avg_pct']:.0f}% | {g['avg_s']:.0f} | {g['views']:.0f} |" for g in d["by_length"]]
    if d["pace"]:
        L += ["", f"Egy kimondott szó most {d['pace']:.2f} mp film, ezért {d['max_seconds']:.0f} mp-be {d['word_budget']} szó fér."]
    if d["too_long"]:
        L += ["", f"Várakozó, {d['max_seconds']:.0f} mp-nél hosszabb videók:"] + [f"- {x['title']} ({x['seconds']:.0f} mp)" for x in d["too_long"]]
    L += ["", "## Hol mennek el", "", "A 2 mp, ami alatt a legtöbben elmennek, és ami közben elhangzik. Legújabb felül.", ""]
    for r in reversed(d["videos"][-20:]):
        k = r["leak"]
        if k:
            L.append(f"- **{r['title']}** ({r['seconds']:.0f} mp): {k['at']:.1f}-{k['to']:.1f} mp, -{round(100 * k['loss'])}%"
                     + (f", „{k['line']}”" if k["line"] else ", beszéd nélkül") + f"; {LATE:.0f} mp-nél még nézi: {round(100 * (r['held_8s'] or 0))}%")
    if d["titles"]:
        L += ["", "## Címek, amiken javítani kell", ""] + [f"- {t['title']}: {'; '.join(t['issues'])}" for t in d["titles"]]
    return "\n".join(L) + "\n"


def main(stats=None):
    import elemzo
    if stats is None:
        p = OUT / "nyers.json"
        stats = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    d = build(elemzo.load_items(), stats)
    (OUT / "ytcsapat.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    (OUT / "YT-CSAPAT.md").write_text(report(d), encoding="utf-8")
    print("YouTube-csapat:", d["fix"])


# ---------------------------------------------------------------- minoseg.py
def _saved_budget():
    try:
        d = json.loads((OUT / "ytcsapat.json").read_text(encoding="utf-8"))
        return d.get("word_budget"), d.get("pace")
    except Exception:
        return None, None


def _length(v):
    b, p = _saved_budget()
    n = _words(v)
    if _film(v) and b and n > b:
        return [f"length: {n} words = about {n * p:.0f} s with today's voice; max {b} words ({MAX_S:.0f} s). People watch about 17 s of "
                "a film whatever its length, so cut lines, do not speed up"]
    return []


def _is_new(path):
    return os.path.basename(str(path)).replace("-", "")[:8] >= FROM


def problems(path, v):
    if not _is_new(path):
        return []
    out = _length(v)
    for x in v.get("fejezetek") or []:
        if not isinstance(x, dict) or not isinstance(x.get("shot"), int) or not str(x.get("cim") or "").strip():
            return out + ['chapters: "fejezetek" = [{"shot": 0, "cim": "3-5 words"}, ...]']
    return out


def advice(path, v):
    out = [] if _is_new(path) else _length(v)
    if v.get("long_script") and not v.get("fejezetek"):
        out.append('chapters: a long video has none: "fejezetek": [{"shot": 0, "cim": "3-5 words"}, ...] (3+, first at shot 0)')
    return out


# ---------------------------------------------------------------- yt-chapters
def chapters(it):
    """description block of a long video, or "" when YouTube would not accept it (needs 0:00 first, 3+, 10 s each)"""
    if not it.get("long"):
        return ""
    start = {x.get("i"): float(x["start"]) for x in it.get("timeline") or [] if x.get("start") is not None}
    rows = sorted((start[c["shot"]], str(c["cim"]).strip()) for c in it.get("fejezetek") or []
                  if isinstance(c, dict) and c.get("shot") in start and str(c.get("cim") or "").strip())
    ends = [t for t, _ in rows[1:]] + [float(it.get("duration") or 0)]
    if len(rows) < 3 or int(rows[0][0]) != 0 or any(int(b) - int(a) < 10 for (a, _), b in zip(rows, ends)):
        return ""
    return "\n".join(f"{int(t) // 60}:{int(t) % 60:02d} {name}" for t, name in rows)


if __name__ == "__main__":
    main()
