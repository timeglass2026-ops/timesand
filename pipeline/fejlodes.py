"""Progress log (owner 2026-12-10: "every video must be better, improve after every video").

Runs at the end of pipeline/elemzo.py. For every posted video that is 24 h+ old it compares the video with the 5
before it (views at the same age, share who stayed, average % watched) and writes ONE lesson: better / worse, and
what was different (format, length, title shape, topic, hook). From all lessons it makes the "next video" rules the
script writer must apply (CLAUDE_FELADAT step 0g): every new script names in "fejlesztes" what it does better.

Writes elemzes/fejlodes.json (writer) and elemzes/FEJLODESI-NAPLO.md (owner, Hungarian).
Views at the same age: elemzo.py stores a view history per video (stats[key]["hist"], every 6 h); while a video has
no history yet, views per day since posting is the estimate (marked "becslés").
"""
import datetime as dt, json, pathlib, statistics, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
OUT = ROOT / "elemzes"
AGE_H = 48            # compare every video at this age
MIN_AGE_H = 24        # no lesson before this
WINDOW = 5            # compared with the 5 videos before it
FMT_HU = {"mono": "MONO verseny", "house": "HÁZ", "legend": "LEGENDA", "drama": "DRÁMA", "pulse": "PULSE",
          "quad": "QUAD", "escape": "ESCAPE", "film3d": "3D film"}


def _t(s):
    s = (s or "")[:16].replace(" ", "T")
    try:
        return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M")
    except ValueError:
        return None


def views_at(hist, posted, hours):
    """views at posted+hours, interpolated from the history; None if the history does not reach around it"""
    if not hist or not posted:
        return None
    target = posted + dt.timedelta(hours=hours)
    pts = [(_t(a), b) for a, b in hist if _t(a)]
    before = [p for p in pts if p[0] <= target]
    after = [p for p in pts if p[0] >= target]
    if not after:
        return None
    if not before:
        # first reading after the target: usable only if it was taken soon after (within 12 h)
        a = after[0]
        return a[1] if (a[0] - target) <= dt.timedelta(hours=12) else None
    a, b = before[-1], after[0]
    if a[0] == b[0]:
        return a[1]
    r = (target - a[0]).total_seconds() / (b[0] - a[0]).total_seconds()
    return round(a[1] + r * (b[1] - a[1]))


def measure(rec, item, stats, at):
    posted = _t(rec.get("posted_at"))
    if not posted:
        return None
    age_h = (at - posted).total_seconds() / 3600
    s = stats.get(rec["key"], {})
    v48 = views_at(s.get("hist"), posted, AGE_H)
    est = False
    if v48 is None and not rec["views"] and not s.get("public"):
        pass                 # no number at all yet (statistics not readable): not a real 0
    elif v48 is None:          # estimate: views per day since posting x 2 days (old videos are underestimated)
        v48 = round(rec["views"] / max(1.0, age_h / 24) * (AGE_H / 24)) if age_h >= MIN_AGE_H else None
        est = True
    fmt = (item.get("script", {}).get("format") or item.get("format") or rec.get("kind") or "?")
    return dict(key=rec["key"], title=rec.get("title"), posted_at=rec.get("posted_at"), age_h=round(age_h),
                format=fmt, kind=rec.get("kind"), seconds=round(rec.get("duration") or 0), title_shape=rec.get("title_shape"),
                topic=rec.get("topic"), views=rec["views"], v48=v48, estimate=est,
                stayed=round(100 * rec["hook_keep"]) if rec.get("hook_keep") is not None else None,
                avg_pct=round(rec["avg_pct"]) if rec.get("avg_pct") is not None else None,
                youtube_id=rec.get("youtube_id"))


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def lesson(m, prev):
    """compares one video with the ones before it -> verdict + reasons (Hungarian) + one English writer line"""
    if not prev or m["v48"] is None:
        return dict(verdict="első", reasons=[], writer="")
    mv = med([p["v48"] for p in prev])
    ms = med([p["stayed"] for p in prev])
    ma = med([p["avg_pct"] for p in prev])
    ratio = round(m["v48"] / mv, 2) if mv else None
    reasons, good, bad = [], [], []
    if ratio is not None:
        reasons.append(f"{m['v48']:,} nézés {AGE_H} óra alatt{' (becslés)' if m['estimate'] else ''}, az előző {len(prev)} medián {round(mv):,}: {ratio}x")
        (good if ratio >= 1.2 else bad if ratio <= 0.8 else []).append("reach")
    if m["stayed"] is not None and ms is not None:
        d = m["stayed"] - ms
        reasons.append(f"8 mp-nél még nézte: {m['stayed']}% (előtte medián {round(ms)}%, {d:+.0f})")
        (good if d >= 5 else bad if d <= -5 else []).append("hook")
    if m["avg_pct"] is not None and ma is not None:
        d = m["avg_pct"] - ma
        reasons.append(f"átlag végignézés: {m['avg_pct']}% (előtte {round(ma)}%, {d:+.0f})")
        (good if d >= 5 else bad if d <= -5 else []).append("retention")
    diff = []
    fm = statistics.mode([p["format"] for p in prev])
    if m["format"] != fm:
        diff.append(f"más formátum ({FMT_HU.get(m['format'], m['format'])})")
    ps = med([p["seconds"] for p in prev])
    if ps and abs(m["seconds"] - ps) >= 6:
        diff.append(f"{'rövidebb' if m['seconds'] < ps else 'hosszabb'} ({m['seconds']} mp vs {round(ps)} mp)")
    if m["title_shape"] not in [p["title_shape"] for p in prev]:
        diff.append(f"új címforma ({m['title_shape']})")
    verdict = "jobb" if good and not bad else "rosszabb" if bad and not good else "vegyes" if good and bad else "hasonló"
    if diff:
        reasons.append("ami más volt: " + ", ".join(diff))
    what = f"{m['format']} {m['seconds']} s, title shape {m['title_shape']}, topic {m['topic']}"
    w = {"jobb": f"BETTER than the {len(prev)} before ({', '.join(good)}): {what} - keep what made it work.",
         "rosszabb": f"WORSE than the {len(prev)} before ({', '.join(bad)}): {what} - do not repeat this combination; fix the weak part.",
         "vegyes": f"MIXED ({'+' + ','.join(good)} / {'-' + ','.join(bad)}): {what}.",
         "hasonló": f"Average: {what}."}[verdict]
    return dict(verdict=verdict, ratio=ratio, good=good, bad=bad, reasons=reasons, writer=w)


def group_best(ms, field, min_n=2):
    g = {}
    for m in ms:
        if m["v48"] is not None:
            g.setdefault(m[field], []).append(m["v48"])
    g = {k: (statistics.median(v), len(v)) for k, v in g.items() if len(v) >= min_n and k}
    if len(g) < 2:
        return None, None
    srt = sorted(g.items(), key=lambda kv: -kv[1][0])
    return srt[0], srt[-1]


def next_rules(ms):
    """concrete rules for the next scripts from the last 12 measured videos"""
    hu, en = [], []
    recent = [m for m in ms if m["v48"] is not None][-12:]
    if len(recent) < 3:
        hu.append("Még kevés mért videó: a következőknél kísérletezünk (formátum, hossz, címforma), hogy legyen mihez mérni.")
        en.append("Too few measured videos yet: vary format, length and title shape so the next ones can be compared.")
        return hu, en
    for field, name_hu, name_en in (("format", "formátum", "format"), ("title_shape", "címforma", "title shape"),
                                    ("topic", "téma", "topic")):
        best, worst = group_best(recent, field)
        if best and best[0] != worst[0] and best[1][0] >= 1.3 * max(1, worst[1][0]):
            hu.append(f"Legjobb {name_hu} mostanában: {FMT_HU.get(best[0], best[0])} (medián {round(best[1][0]):,} nézés/48 óra, {best[1][1]} videó); "
                      f"leggyengébb: {FMT_HU.get(worst[0], worst[0])} ({round(worst[1][0]):,}).")
            en.append(f"Best {name_en} lately: {best[0]} (median {round(best[1][0])} views at 48 h, n={best[1][1]}); "
                      f"weakest: {worst[0]} ({round(worst[1][0])}). Write more {best[0]}, and when you write {worst[0]}, change its hook and length.")
    short = [m["v48"] for m in recent if m["seconds"] and m["seconds"] <= 30]
    long_ = [m["v48"] for m in recent if m["seconds"] and m["seconds"] > 30]
    if len(short) >= 2 and len(long_) >= 2:
        a, b = statistics.median(short), statistics.median(long_)
        if max(a, b) >= 1.3 * max(1, min(a, b)):
            win = "30 mp alatti" if a > b else "30 mp feletti"
            hu.append(f"A {win} videók mennek jobban mostanában ({round(max(a, b)):,} vs {round(min(a, b)):,} nézés/48 óra).")
            en.append(f"Videos {'<= 30 s' if a > b else '> 30 s'} do better lately ({round(max(a, b))} vs {round(min(a, b))} views at 48 h).")
    st = [m for m in recent if m["stayed"] is not None]
    if len(st) >= 3:
        top = max(st, key=lambda m: m["stayed"])
        hu.append(f"Legerősebb nyitókép: '{top['title']}' ({top['stayed']}% még nézte 8 mp-nél): ennek a nyitásmódját vigyük tovább.")
        en.append(f"Strongest hook so far: '{top['title']}' ({top['stayed']}% still watching at 8 s) - reuse its hook SHAPE (not its words).")
    last = ms[-1] if ms else None
    if last and last.get("lesson", {}).get("verdict") == "rosszabb":
        en.append("The LAST video under-performed: " + last["lesson"]["writer"])
        hu.append(f"Az utolsó videó ('{last['title']}') gyengébb lett: a következőnél ezt a kombinációt kerüljük.")
    return hu, en


def build(stats, recs, items, at=None):
    at = at or dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    by_key = {it.get("key"): it for it in items}
    ms = []
    for r in sorted(recs, key=lambda r: r.get("posted_at") or ""):
        m = measure(r, by_key.get(r["key"], {}), stats, at)
        if m and m["age_h"] >= MIN_AGE_H:
            ms.append(m)
    for i, m in enumerate(ms):
        m["lesson"] = lesson(m, [p for p in ms[max(0, i - WINDOW):i] if p["v48"] is not None])
    hu, en = next_rules(ms)
    best = max((m for m in ms if m["v48"] is not None), key=lambda m: m["v48"], default=None)
    return dict(updated=at.strftime("%Y-%m-%d %H:%M UTC"), compare_at_hours=AGE_H, videos=ms, next_hu=hu, next_rules=en,
                best=best and dict(title=best["title"], v48=best["v48"], format=best["format"]),
                last=ms[-1] if ms else None,
                trend=[m["lesson"]["verdict"] for m in ms[-10:]])


def report(d):
    L = ["# Fejlődési napló", "", f"Frissítve: {d['updated']}. Minden videót ugyanannyi idősen ({d['compare_at_hours']} óra) "
         "mérünk az előző 5-höz. Ebből jön, mit csinál jobban a következő.", ""]
    if d["next_hu"]:
        L += ["## A következő videóknál", ""] + [f"- {x}" for x in d["next_hu"]] + [""]
    if d["trend"]:
        icon = {"jobb": "▲", "rosszabb": "▼", "vegyes": "◆", "hasonló": "•", "első": "•"}
        L += ["Az utolsó 10 videó iránya: " + " ".join(icon.get(v, "•") for v in d["trend"]), ""]
    L += ["## Videónként (legújabb elöl)", ""]
    for m in reversed(d["videos"]):
        ls = m["lesson"]
        L.append(f"- **{m['title']}** ({FMT_HU.get(m['format'], m['format'])}, {m['seconds']} mp, {m['age_h']} órás): {ls['verdict'].upper()}")
        L += [f"  - {x}" for x in ls.get("reasons", [])]
    if not d["videos"]:
        L.append("Még nincs 24 óránál idősebb, mért videó.")
    return "\n".join(L) + "\n"


def main(stats, recs):
    import elemzo
    d = build(stats, recs, elemzo.load_items())
    OUT.mkdir(exist_ok=True)
    (OUT / "fejlodes.json").write_text(json.dumps(d, indent=1, ensure_ascii=False))
    (OUT / "FEJLODESI-NAPLO.md").write_text(report(d), encoding="utf-8")
    print(f"fejlődési napló: {len(d['videos'])} videó, irány: {' '.join(d['trend'])}")


RULES_FROM = "20261211"


def script_problems(name, v):
    """owner 2026-12-10: every new script must say what it does better than the last videos. Scripts named from
    RULES_FROM on need "fejlesztes": one line naming the lesson (elemzes/fejlodes.json next_rules / the last video's
    lesson) or the trend (elemzes/trendek.json writer_rules) it applies."""
    import os, re as _re
    m = _re.search(r"(20\d{6})", os.path.basename(str(name)))
    if not m or m.group(1) < RULES_FROM:
        return []
    f = (v.get("fejlesztes") or "").strip()
    if len(f) < 25:
        return ["fejlesztes: missing - one line on what this video does better than the last ones (a lesson from "
                "elemzes/fejlodes.json or a trend from elemzes/trendek.json), e.g. 'hook: rolling number on frame 0 "
                "like our best hook (70% stayed); 24 s instead of 41 s'"]
    return []
