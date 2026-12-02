"""Analyzer (owner 2026-11-30): learn from the posted videos what people watch, where they swipe away, which
scene loses them, what length works, and steer the next videos towards it.

    python3 pipeline/elemzo.py            # fetch (at most every 6 h) + analyze + write the files below
    python3 pipeline/elemzo.py --offline  # analyze only what is already stored

Data: YouTube Analytics API v2 (free). Needs a refresh token with the scopes youtube.upload + youtube.readonly +
yt-analytics.readonly, in secret YT_ANALYTICS_REFRESH_TOKEN (or YT_REFRESH_TOKEN if it already has them).
TikTok / Instagram / Facebook have no free retention API: numbers typed into the dashboard ("kezi" field on a
queue item: {"tiktok": {"views": 1200, "avg_pct": 62, "full_pct": 31}}) are used too.

Writes:
  elemzes/adatok.json     per video: stats, retention curve, loss per scene (the dashboard "Elemzés" tab reads it)
  elemzes/szabalyok.json  rules the script writer and napi.mix_order follow (CLAUDE_FELADAT.md step 0)
  elemzes/jelentes.md     the same in Hungarian words
Rules only move once a video has MIN_VIEWS views (no reacting to noise) and every kind keeps >= 10% share
(we keep exploring)."""
import datetime as dt, json, os, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
OUT = ROOT / "elemzes"
QUEUE = ROOT / "varolista"
MIN_VIEWS = 300
EXPLORE = 0.10
KINDS = ("long", "short", "compare", "ages", "legend", "drama")
TYPE_HU = {"hook": "nyitókép", "tell": "Grandpa mesél", "cine": "történetjelenet", "split": "összehasonlítás",
           "result": "eredménykártya", "host": "Grandpa zárókép", "end": "zárókártya", "ages": "évek-jelenet",
           "race": "verseny", "define": "meghatározás", "big": "nagy szám", "goal": "cél", "text": "szöveges kép"}


def load_items():
    out = []
    for p in sorted(QUEUE.glob("20*.json")):
        try: out.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception: pass
    return out


def yt_id(it):
    u = str((it.get("published") or {}).get("youtube", ""))
    m = re.search(r"(?:shorts/|v=|youtu\.be/)([\w-]{11})", u)
    return m.group(1) if m else None


def kind(it):
    f = it.get("script", {}).get("format") or it.get("format") or ""
    if f == "ages": return "ages"
    if f == "legend": return "legend"
    if f == "drama": return "drama"
    if f in ("summary", "pulse"): return "short"
    if f in ("compare", "allegory", "metaphor", "house") or any(x.get("type") == "split" for x in it.get("script", {}).get("scenes", [])):
        return "compare"
    return "long"


# ---------------------------------------------------------------- fetching
def _token():
    import requests
    rt = os.environ.get("YT_ANALYTICS_REFRESH_TOKEN") or os.environ.get("YT_REFRESH_TOKEN")
    if not (rt and os.environ.get("YT_CLIENT_ID")):
        return None
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": rt, "grant_type": "refresh_token"}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube login error {r.status_code}: {r.text[:200]}")
    return r.json()["access_token"]


def fetch(stats):
    """fills stats[video_key] with YouTube numbers + the retention curve"""
    import requests
    tok = _token()
    if not tok:
        stats["_error"] = "nincs YouTube-kulcs"
        return
    H = {"Authorization": f"Bearer {tok}"}
    today = dt.date.today().isoformat()
    base = "https://youtubeanalytics.googleapis.com/v2/reports"
    errs = []
    for it in load_items():
        vid = yt_id(it)
        if not vid:
            continue
        s = stats.setdefault(it["key"], {})
        s["youtube_id"] = vid
        start = (it.get("posted_at") or it.get("when") or "2026-11-01")[:10]
        try:
            r = requests.get(base, headers=H, timeout=60, params={
                "ids": "channel==MINE", "startDate": start, "endDate": today, "filters": f"video=={vid}",
                "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained"})
            if r.status_code == 200:
                rows = r.json().get("rows") or []
                cols = [c["name"] for c in r.json().get("columnHeaders", [])]
                if rows: s.update(dict(zip(cols, rows[0])))
            else:
                errs.append(f"{vid}: {r.status_code} {r.text[:160]}")
            r = requests.get(base, headers=H, timeout=60, params={
                "ids": "channel==MINE", "startDate": start, "endDate": today, "filters": f"video=={vid}",
                "dimensions": "elapsedVideoTimeRatio", "metrics": "audienceWatchRatio,relativeRetentionPerformance"})
            if r.status_code == 200 and r.json().get("rows"):
                s["curve"] = [[round(a, 3), round(b, 4), round(c, 3)] for a, b, c in r.json()["rows"]]
            elif r.status_code != 200:
                errs.append(f"{vid} görbe: {r.status_code} {r.text[:160]}")
        except Exception as e:
            errs.append(f"{vid}: {e}")
        s["fetched"] = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M")
    stats["_error"] = "; ".join(errs[:5]) if errs else ""


# ---------------------------------------------------------------- analysis
def at(curve, ratio):
    """audience watch ratio at a point of the video (0..1), linear between the API's 1% steps"""
    if not curve: return None
    pts = [(c[0], c[1]) for c in curve]
    if ratio <= pts[0][0]: return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= ratio <= x1:
            return y0 + (y1 - y0) * (ratio - x0) / max(1e-6, x1 - x0)
    return pts[-1][1]


def scene_losses(it, curve):
    tl = it.get("timeline") or []
    dur = float(it.get("duration") or (tl[-1]["end"] if tl else 0) or 0)
    if not (tl and curve and dur): return []
    out = []
    for x in tl:
        a, b = at(curve, x["start"] / dur), at(curve, min(1.0, x["end"] / dur))
        if a is None or b is None: continue
        t = "hook" if x.get("hook") else x.get("type", "")
        out.append(dict(i=x["i"], type=t, set=x.get("set", ""), start=x["start"], end=x["end"],
                        keep_start=round(a, 3), keep_end=round(b, 3), loss=round(max(0.0, a - b), 3),
                        loss_per_s=round(max(0.0, a - b) / max(0.5, x["end"] - x["start"]), 3)))
    return out


def video_record(it, s):
    import ismetles
    curve = s.get("curve") or []
    dur = float(it.get("duration") or 0)
    rec = dict(key=it["key"], title=it.get("title"), kind=kind(it), topic=ismetles.topic_of(it),
               title_shape=ismetles.title_shape(it.get("title")), duration=dur, posted_at=it.get("posted_at") or it.get("when"),
               youtube_id=s.get("youtube_id") or yt_id(it), views=int(s.get("views") or 0), avg_pct=s.get("averageViewPercentage"),
               avg_s=s.get("averageViewDuration"), likes=s.get("likes"), comments=s.get("comments"), shares=s.get("shares"),
               subs=s.get("subscribersGained"), manual=it.get("kezi") or {})
    tt = (it.get("kezi") or {}).get("tiktok") or {}
    if tt:                                   # TikTok numbers typed into the dashboard count too
        rec["tiktok_views"] = int(tt.get("views") or 0)
        rec["views"] += rec["tiktok_views"]
        if rec["avg_pct"] is None and tt.get("avg_pct") is not None: rec["avg_pct"] = tt["avg_pct"]
        if tt.get("full_pct") is not None: rec.setdefault("end_keep", tt["full_pct"] / 100.0)
    if curve and dur:
        rec["hook_keep"] = round(at(curve, min(1.0, 2.0 / dur)), 3)     # still watching after 2 s
        rec["end_keep"] = round(at(curve, 0.97), 3)
        rec["curve"] = [[c[0], c[1]] for c in curve]
        sl = scene_losses(it, curve)
        rec["scenes"] = sl
        if sl:
            w = max(sl[1:] or sl, key=lambda x: x["loss_per_s"])
            rec["worst_scene"] = w
    return rec


def score(r):
    """one number per video: how well it holds people (avg % watched, ending kept, hook kept) x reach"""
    a = (r.get("avg_pct") or 0) / 100.0
    return round(0.5 * a + 0.3 * (r.get("end_keep") or 0) + 0.2 * (r.get("hook_keep") or 0), 3)


def bucket(d):
    return "<15 s" if d < 15 else "15-30 s" if d < 30 else "30-45 s" if d < 45 else "45+ s"


def aggregate(recs, field):
    g = {}
    for r in recs:
        g.setdefault(r.get(field) if field != "len" else bucket(r["duration"]), []).append(r)
    return {k: dict(n=len(v), views=sum(x["views"] for x in v), score=round(sum(score(x) for x in v) / len(v), 3))
            for k, v in g.items() if k}


def rules(recs):
    ok = [r for r in recs if r["views"] >= MIN_VIEWS and (r.get("curve") or r.get("avg_pct") is not None)]
    out = dict(updated=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M UTC"), based_on=len(ok), min_views=MIN_VIEWS,
               kind_weights={"long": 0.15, "short": 0.12, "compare": 0.2, "ages": 0.05, "legend": 0.35, "drama": 0.13}, max_seconds={},
               cut_scene_types=[], hook_rule="", favour_topics=[], avoid_topics=[], notes=[])
    if len(ok) < 3:
        out["notes"].append(f"Még kevés adat: {len(ok)} videó érte el a {MIN_VIEWS} megtekintést. Addig az alap arányok maradnak.")
        return out
    by_kind = aggregate(ok, "kind")
    tot = sum(v["score"] * (1 + v["views"] / 1000) for v in by_kind.values()) or 1
    w = {k: max(EXPLORE, by_kind[k]["score"] * (1 + by_kind[k]["views"] / 1000) / tot) if k in by_kind else EXPLORE for k in KINDS}
    s = sum(w.values()); out["kind_weights"] = {k: round(v / s, 3) for k, v in w.items()}
    # length: per kind, the duration people actually watch (avg seconds) + 25 %, never under 12 s
    for k in KINDS:
        rs = [r for r in ok if r["kind"] == k and r.get("avg_s")]
        if rs:
            out["max_seconds"][k] = max(12, round(1.25 * sum(r["avg_s"] for r in rs) / len(rs)))
    # scene types that lose more than 1.5x the average loss per second
    per = {}
    for r in ok:
        for x in r.get("scenes", []):
            per.setdefault(x["type"], []).append(x["loss_per_s"])
    if per:
        avg = sum(sum(v) for v in per.values()) / max(1, sum(len(v) for v in per.values()))
        out["cut_scene_types"] = sorted([t for t, v in per.items() if len(v) >= 2 and sum(v) / len(v) > 1.5 * avg and t not in ("end",)])
    hk = [r["hook_keep"] for r in ok if r.get("hook_keep") is not None]
    if hk and sum(hk) / len(hk) < 0.7:
        out["hook_rule"] = "Sokan lapoznak el az első 2 másodpercben: erősebb nyitókép kell (szám, ellentét, kérdés az első képkockán, mozgás)."
    tp = aggregate(ok, "topic")
    if len(tp) >= 2:
        srt = sorted(tp.items(), key=lambda kv: -kv[1]["score"])
        out["favour_topics"] = [k for k, _ in srt[:2]]; out["avoid_topics"] = [k for k, v in srt[-1:] if v["n"] >= 2]
    return out


def report(recs, rl, err):
    L = ["# Elemzés", "", f"Frissítve: {rl['updated']}", ""]
    if err: L += [f"⚠️ Adatletöltés: {err}", ""]
    posted = [r for r in recs if r.get("youtube_id")]
    if not posted:
        L.append("Még nincs YouTube-ra kikerült videó adattal."); return "\n".join(L)
    srt = sorted(posted, key=lambda r: (-(r["views"] >= MIN_VIEWS), -score(r), -r["views"]))
    L += ["## Videók (legjobbtól)", ""]
    for r in srt:
        w = r.get("worst_scene")
        L.append(f"- **{r['title']}** ({r['kind']}, {r['duration']:.0f} s): {r['views']} megtekintés, átlag {r.get('avg_pct') or 0:.0f}% "
                 f"végignézve, 2 mp után marad: {round(100 * (r.get('hook_keep') or 0))}%"
                 + (f"; itt mennek el a legtöbben: {w['i'] + 1}. jelenet ({TYPE_HU.get(w['type'], w['type'])}, {w['start']:.0f}-{w['end']:.0f} s)" if w else ""))
    L += ["", "## Mit tanultunk", ""]
    L += [f"- {n}" for n in rl["notes"]]
    if rl["based_on"] >= 3:
        L.append("- Formátum-arányok a következő videóknál: " + ", ".join(f"{k} {round(100 * v)}%" for k, v in rl["kind_weights"].items()))
        if rl["max_seconds"]: L.append("- Ajánlott maximális hossz: " + ", ".join(f"{k} {v} s" for k, v in rl["max_seconds"].items()))
        if rl["cut_scene_types"]: L.append("- Ezeknél a jelenettípusoknál lépnek le a legtöbben, rövidíteni / izgalmasabbá tenni: " + ", ".join(TYPE_HU.get(t, t) for t in rl["cut_scene_types"]))
        if rl["hook_rule"]: L.append("- " + rl["hook_rule"])
        if rl["favour_topics"]: L.append("- Ezek a témák mennek a legjobban, ezekből több lesz: " + ", ".join(rl["favour_topics"]))
    return "\n".join(L) + "\n"


def main(offline=False):
    OUT.mkdir(exist_ok=True)
    sp = OUT / "nyers.json"
    stats = json.loads(sp.read_text()) if sp.exists() else {}
    last = stats.get("_fetched", "")
    due = not last or dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.datetime.strptime(last, "%Y-%m-%dT%H:%M") > dt.timedelta(hours=6)
    if not offline and due:
        try:
            fetch(stats)
        except Exception as e:
            stats["_error"] = str(e)[:300]
        stats["_fetched"] = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M")
        sp.write_text(json.dumps(stats, indent=1, ensure_ascii=False))
    elif not due and not offline:
        print("elemző: 6 órán belül már futott"); return
    recs = [video_record(it, stats.get(it["key"], {})) for it in load_items() if it.get("status") == "posted"]
    rl = rules(recs)
    (OUT / "adatok.json").write_text(json.dumps(dict(updated=rl["updated"], error=stats.get("_error", ""), videos=recs,
        by_kind=aggregate(recs, "kind"), by_topic=aggregate(recs, "topic"), by_len=aggregate(recs, "len"),
        by_title=aggregate(recs, "title_shape"), rules=rl), indent=1, ensure_ascii=False))
    (OUT / "szabalyok.json").write_text(json.dumps(rl, indent=1, ensure_ascii=False))
    (OUT / "jelentes.md").write_text(report(recs, rl, stats.get("_error", "")), encoding="utf-8")
    print("elemző kész:", len(recs), "videó,", rl["based_on"], "elég adattal", ("| hiba: " + stats.get("_error", "")) if stats.get("_error") else "")


if __name__ == "__main__":
    main("--offline" in sys.argv)
