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
import platformok
OUT = ROOT / "elemzes"
QUEUE = ROOT / "varolista"
MIN_VIEWS = 300
EXPLORE = 0.10
KINDS = ("long", "short", "compare", "ages", "legend", "drama", "film", "rope", "film3d")   # 12-14: production = film + rope
TYPE_HU = {"tell_open": "Grandpa bevezető", "tell_end": "Grandpa tanulság", "whatif": "'What if' kép", "then": "régen jelenet",
           "today": "ma jelenet", "turn": "fordulópont", "payoff": "boldog vég", "cards": "kártyák", "chart": "grafikon",
           "counters": "számláló", "grid": "naptárrács", "lesson": "zárókép", "figures": "figurák", "scene": "jelenet",
           "hook": "nyitókép", "tell": "Grandpa mesél", "cine": "történetjelenet", "split": "összehasonlítás",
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
    if f == "escape": return "short"
    if f == "rope": return "rope"
    if f == "film": return "film"
    if f == "film3d": return "film3d"
    if f == "quad": return "compare"
    if f == "legend": return "legend"
    if f == "drama": return "drama"
    if f in ("summary", "pulse"): return "short"
    if f in ("compare", "allegory", "metaphor", "mono", "house") or any(x.get("type") == "split" for x in it.get("script", {}).get("scenes", [])):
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


def google_reason(r):
    """the real reason Google gives for a refused call, in Hungarian with the fix (owner 2026-12-10: the analyzer
    showed only "403" for days, so nobody knew WHAT to fix). Never contains a key."""
    try:
        e = r.json().get("error", {})
        reason = ((e.get("errors") or [{}])[0].get("reason") or e.get("status") or "")
        msg = e.get("message") or ""
    except Exception:
        reason, msg = "", r.text[:200]
    low = (reason + " " + msg).lower()
    if "accessnotconfigured" in low or "service_disabled" in low or "has not been used" in low or "is disabled" in low:
        m = re.search(r"project[ =]?(\d{6,})", msg)
        proj = m.group(1) if m else "698882346692"
        return ("A YouTube Analytics API nincs bekapcsolva a Google-projektben. Bekapcsolás (1 kattintás, Engedélyezés gomb): "
                f"https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com?project={proj}")
    if "insufficient" in low and "scope" in low:
        return ("A YouTube-kulcsnak nincs joga a statisztikához: új YT_ANALYTICS_REFRESH_TOKEN kell a "
                "yt-analytics.readonly + youtube.readonly jogokkal (BEALLITAS.md 2b).")
    if "forbidden" in low or "permission" in low:
        return "A Google megtagadta a statisztikát (" + (reason or str(r.status_code)) + "): " + msg[:160]
    return f"{r.status_code} {reason}: {msg[:160]}".strip()


def token_scopes(tok):
    """which rights the access token really has (names only)"""
    import requests
    try:
        r = requests.get("https://oauth2.googleapis.com/tokeninfo", params={"access_token": tok}, timeout=30)
        return sorted(x.rsplit("/", 1)[-1] for x in (r.json().get("scope") or "").split()) if r.status_code == 200 else []
    except Exception:
        return []


def data_api_stats(tok, stats, items):
    """public counters from the YouTube Data API (views, likes, comments): works even when the Analytics API does
    not, so every posted video gets its views automatically (1 quota unit per 50 videos)"""
    import requests
    ids = {yt_id(it): it["key"] for it in items if yt_id(it)}
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M")
    keys = list(ids)
    for i in range(0, len(keys), 50):
        r = requests.get("https://www.googleapis.com/youtube/v3/videos", headers={"Authorization": f"Bearer {tok}"},
                         params={"part": "statistics", "id": ",".join(keys[i:i + 50]), "maxResults": 50}, timeout=60)
        if r.status_code != 200:
            return google_reason(r)
        for v in r.json().get("items", []):
            s = stats.setdefault(ids[v["id"]], {})
            st = v.get("statistics", {})
            s["public"] = {"views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)),
                           "comments": int(st.get("commentCount", 0)), "at": now}
            # view history: lets the progress log compare every video at the same age (fejlodes.py)
            h = s.setdefault("hist", [])
            if not h or h[-1][1] != s["public"]["views"]:
                h.append([now, s["public"]["views"]])
            del h[:-60]
    return ""


def fetch(stats):
    """fills stats[video_key] with YouTube numbers + the retention curve"""
    import requests
    tok = _token()
    if not tok:
        stats["_error"] = "nincs YouTube-kulcs"
        return
    H = {"Authorization": f"Bearer {tok}"}
    stats["_scopes"] = token_scopes(tok)
    stats["_public_error"] = data_api_stats(tok, stats, load_items())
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
                errs.append(google_reason(r))
            r = requests.get(base, headers=H, timeout=60, params={
                "ids": "channel==MINE", "startDate": start, "endDate": today, "filters": f"video=={vid}",
                "dimensions": "elapsedVideoTimeRatio", "metrics": "audienceWatchRatio,relativeRetentionPerformance"})
            if r.status_code == 200 and r.json().get("rows"):
                s["curve"] = [[round(a, 3), round(b, 4), round(c, 3)] for a, b, c in r.json()["rows"]]
            elif r.status_code != 200:
                errs.append(google_reason(r))
        except Exception as e:
            errs.append(f"{vid}: {e}")
        s["fetched"] = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M")
    uniq = list(dict.fromkeys(errs))
    stats["_error"] = " | ".join(e[:260] for e in uniq[:3])
    if uniq and stats.get("_scopes") and "yt-analytics.readonly" not in stats["_scopes"]:
        stats["_error"] += " (a kulcs jogai most: " + ", ".join(stats["_scopes"]) + ")"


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


def timeline(it):
    """which second shows which scene. Rendered videos store it; older ones get it estimated from the script
    (scene durations scaled to the real video length)."""
    sc = it.get("script", {}).get("scenes", [])
    tl = [dict(x) for x in (it.get("timeline") or [])]
    dur = float(it.get("duration") or 0)
    if not tl and sc and dur:
        tot = sum(float(x.get("duration", 2.5)) for x in sc) or 1
        acc = 0.0
        for i, x in enumerate(sc):
            d = float(x.get("duration", 2.5)) * dur / tot
            tl.append(dict(type=x.get("type", ""), set=x.get("set", ""), hook=bool(x.get("hook")) or i == 0, i=i,
                           start=round(acc, 2), end=round(acc + d, 2), estimated=True)); acc += d
    for x in tl:
        if x["i"] < len(sc):
            x["label"] = platformok.scene_label(sc[x["i"]], x["i"], len(sc))
    return tl


def scene_losses(it, curve):
    tl = timeline(it)
    dur = float(it.get("duration") or (tl[-1]["end"] if tl else 0) or 0)
    if not (tl and curve and dur): return []
    out = []
    for x in tl:
        a, b = at(curve, x["start"] / dur), at(curve, min(1.0, x["end"] / dur))
        if a is None or b is None: continue
        t = "hook" if x.get("hook") else x.get("type", "")
        out.append(dict(i=x["i"], type=t, label=x.get("label", t), set=x.get("set", ""), start=x["start"], end=x["end"],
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
    # owner 2026-12-01: every platform separately (YouTube API + numbers typed on the dashboard / read from the Studios)
    api = dict(s)
    if api.get("views") is None and s.get("public"):     # Analytics refused: the public counter still gives the views
        api["views"] = s["public"]["views"]
        rec["likes"] = rec["likes"] if rec["likes"] is not None else s["public"].get("likes")
        rec["comments"] = rec["comments"] if rec["comments"] is not None else s["public"].get("comments")
    pl = platformok.platform_numbers(rec, api, it.get("kezi") or {})
    rec["platforms"] = pl
    rec["views"] = sum(x["views"] for x in pl.values()) or rec["views"]
    yt = pl.get("youtube") or {}
    for src in [yt] + [pl[p] for p in ("tiktok", "facebook") if p in pl]:
        if rec["avg_pct"] is None and src.get("avg_pct") is not None: rec["avg_pct"] = src["avg_pct"]
        if rec["avg_s"] is None and src.get("avg_s") is not None: rec["avg_s"] = src["avg_s"]
        if src.get("stayed_pct") is not None: rec.setdefault("hook_keep", round(src["stayed_pct"] / 100.0, 3))
        if src.get("full_pct") is not None: rec.setdefault("end_keep", src["full_pct"] / 100.0)
    if yt.get("likes") is not None and rec["likes"] is None: rec["likes"] = yt["likes"]
    if yt.get("subs") is not None and rec["subs"] is None: rec["subs"] = yt["subs"]
    best = yt or next(iter(pl.values()), {})
    rec["stayer_s"] = platformok.stayer_seconds(best, dur) if best else None
    if rec["stayer_s"] and not curve:        # no curve yet: where in the story the viewers who started were when leaving
        left = next((x for x in timeline(it) if x["start"] <= rec["stayer_s"] < x["end"]), None)
        if left: rec["avg_leave_scene"] = dict(i=left["i"], label=left.get("label", ""), start=left["start"], end=left["end"])
    if curve and dur:
        # 2026-12-27: share of the people who started that is still there at 8 s. The old "2 s, capped at 100%" was 100%
        # for every video (audienceWatchRatio counts replays, a Short loops), so it could not tell a good hook from a bad one.
        import ytcsapat
        rec["hook_keep"] = round(min(1.0, ytcsapat.held(curve, dur, ytcsapat.LATE)), 3)
        rec["end_keep"] = round(at(curve, 0.97), 3)
        rec["curve"] = [[c[0], c[1]] for c in curve]
        sl = scene_losses(it, curve)
        rec["scenes"] = sl
        if sl:
            w = max(sl[1:] or sl, key=lambda x: x["loss_per_s"])
            rec["worst_scene"] = w
            # owner 2026-12-01 "when is a better scene needed": every scene that loses clearly more than the
            # video's average gets a concrete fix for the writer
            mean = sum(x["loss_per_s"] for x in sl) / len(sl)
            rec["fix_scenes"] = [dict(x, advice=platformok.ADVICE.get(x["label"], platformok.ADVICE["scene"]))
                                 for x in sl if x["loss_per_s"] > max(0.03, 1.5 * mean) and x["label"] != "lesson"]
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
               kind_weights={"long": 0.05, "short": 0.12, "compare": 0.18, "ages": 0.05, "legend": 0.35, "drama": 0.25,
                             "film": 0.6, "rope": 0.4, "film3d": 1.0}, max_seconds={},
               cut_scene_types=[], hook_rule="", favour_topics=[], avoid_topics=[], notes=[],
               platforms=platformok.platform_rules(recs))
    if len(ok) < 3:
        out["notes"].append(f"Még kevés adat: {len(ok)} videó érte el a {MIN_VIEWS} megtekintést. Addig az alap arányok maradnak.")
        return out
    by_kind = aggregate(ok, "kind")
    tot = sum(v["score"] * (1 + v["views"] / 1000) for v in by_kind.values()) or 1
    # kinds without measured videos keep the owner's default share (e.g. legend 15%, owner 2026-12-11); the data only
    # redistributes the share of the kinds it has actually measured
    base = dict(out["kind_weights"])
    measured = [k for k in KINDS if k in by_kind]
    pool = sum(base.get(k, EXPLORE) for k in measured)
    w = {k: base.get(k, EXPLORE) for k in KINDS}
    for k in measured:
        w[k] = max(EXPLORE * pool, pool * by_kind[k]["score"] * (1 + by_kind[k]["views"] / 1000) / tot)
    # owner 2026-12-11 "what works should go, don't ask": the reach of each kind in the progress log (views at 48 h,
    # elemzes/fejlodes.json from the previous run) pulls its share up or down, max 2x / min 0.5x
    try:
        import statistics
        fj = json.loads((OUT / "fejlodes.json").read_text(encoding="utf-8"))
        ms = [m for m in fj.get("videos", []) if m.get("v48") is not None][-12:]
        allm = statistics.median([m["v48"] for m in ms]) if len(ms) >= 4 else 0
        if allm:
            for k in KINDS:
                vs = [m["v48"] for m in ms if m.get("kind") == k]
                if len(vs) >= 2:
                    f = max(0.5, min(2.0, (statistics.median(vs) / allm) ** 0.5))
                    w[k] = max(EXPLORE * pool, w[k] * f)
                    if abs(f - 1) >= 0.2:
                        out["notes"].append(f"{k}: elérés {round(statistics.median(vs))} nézés/48 óra (medián {round(allm)}) -> arány x{f:.2f}")
    except Exception:
        pass
    s = sum(w.values()); out["kind_weights"] = {k: round(v / s, 3) for k, v in w.items()}
    # length: per kind, the duration people actually watch (avg seconds) + 25 %, never under 12 s
    for k in KINDS:        # owner 2026-12-01: measured on the people who started watching, not on the swipers
        rs = [r["stayer_s"] for r in ok if r["kind"] == k and r.get("stayer_s")]
        if rs:
            out["max_seconds"][k] = max(platformok.MIN_LEN[k], round(1.25 * sum(rs) / len(rs)))
    # scene types that lose more than 1.5x the average loss per second
    per = {}
    for r in ok:
        for x in r.get("scenes", []):
            per.setdefault(x.get("label") or x["type"], []).append(x["loss_per_s"])
    if per:
        avg = sum(sum(v) for v in per.values()) / max(1, sum(len(v) for v in per.values()))
        out["cut_scene_types"] = sorted([t for t, v in per.items() if len(v) >= 2 and sum(v) / len(v) > 1.5 * avg and t not in ("end", "lesson")])
        out["scene_advice"] = {t: platformok.ADVICE.get(t, platformok.ADVICE["scene"]) for t in out["cut_scene_types"]}
    hk = [r["hook_keep"] for r in ok if r.get("hook_keep") is not None]
    if hk and sum(hk) / len(hk) < 0.6:
        out["hook_rule"] = "A nézők nagy része 8 mp-ig elmegy, a legtöbben a 4-6. mp-nél: a nyitókép utáni második mondat alatt is új dolog történjen a képen."
    tp = aggregate(ok, "topic")
    if len(tp) >= 2:
        srt = sorted(tp.items(), key=lambda kv: -kv[1]["score"])
        out["favour_topics"] = [k for k, _ in srt[:2]]; out["avoid_topics"] = [k for k, v in srt[-1:] if v["n"] >= 2]
    return out


def report(recs, rl, err):
    L = ["# Elemzés", "", f"Frissítve: {rl['updated']}", ""]
    if err: L += [f"⚠️ Adatletöltés: {err}", ""]
    L += ["Jelölés: **[adat]** = a saját számaink, **[feltételezés]** = a platform működéséből következtetünk, amíg nincs elég adat.", ""]
    # owner 2026-12-01: per platform first
    L += ["## Platformonként", ""]
    for p, x in (rl.get("platforms") or {}).items():
        L.append(f"### {x['name']} ({x['status']}, {x['videos']} videó, {x['views']} megtekintés)")
        L.append("")
        seen = set()
        for n in x["facts"] + x["notes"]:
            if n["text"] in seen: continue
            seen.add(n["text"]); L.append(f"- [{n['kind']}] {n['text']}")
        L.append("- Posztolás (New York-i idő): " + ", ".join(x["times_et"]))
        L.append("- Hossz: " + ", ".join(f"{k} {v[0]}-{v[1]} mp" for k, v in x["length"].items()))
        L.append("")
    posted = [r for r in recs if r.get("youtube_id") or r.get("platforms")]
    if not posted:
        L.append("Még nincs kikerült videó adattal."); return "\n".join(L)
    srt = sorted(posted, key=lambda r: (-(r["views"] >= MIN_VIEWS), -score(r), -r["views"]))
    L += ["## Videók (legjobbtól)", ""]
    for r in srt:
        w = r.get("worst_scene")
        per = ", ".join(f"{platformok.NAME_HU[p]} {v['views']}" for p, v in (r.get("platforms") or {}).items())
        L.append(f"- **{r['title']}** ({r['kind']}, {r['duration']:.0f} s): {r['views']} megtekintés ({per or 'nincs adat'}), átlag {r.get('avg_pct') or 0:.0f}% "
                 f"végignézve, 8 mp-nél még nézi: {round(100 * (r.get('hook_keep') or 0))}%"
                 + (f"; itt mennek el a legtöbben: {w['i'] + 1}. jelenet ({TYPE_HU.get(w.get('label'), w.get('label') or w['type'])}, {w['start']:.0f}-{w['end']:.0f} s)" if w else ""))
        lv = r.get("avg_leave_scene")
        if lv:
            L.append(f"  - [adat + becslés] aki elkezdte, átlag {r['stayer_s']:.0f} mp-ig nézte, a {lv['i'] + 1}. jelenetnél ({TYPE_HU.get(lv['label'], lv['label'])}, {lv['start']:.0f}-{lv['end']:.0f} s) lapoz tovább")
        for f in r.get("fix_scenes", []):
            L.append(f"  - jobb jelenet kell: {f['i'] + 1}. ({TYPE_HU.get(f['label'], f['label'])}): {platformok.ADVICE_HU.get(f['label'], platformok.ADVICE_HU['scene'])}")
    L += ["", "## Mit tanultunk", ""]
    L += [f"- {n}" for n in rl["notes"]]
    if rl["based_on"] >= 3:
        L.append("- Formátum-arányok a következő videóknál: " + ", ".join(f"{k} {round(100 * v)}%" for k, v in rl["kind_weights"].items()))
        if rl["max_seconds"]: L.append("- Ajánlott maximális hossz: " + ", ".join(f"{k} {v} s" for k, v in rl["max_seconds"].items()))
        if rl["cut_scene_types"]: L.append("- Ezeknél a jelenettípusoknál lépnek le a legtöbben, rövidíteni / izgalmasabbá tenni: " + ", ".join(TYPE_HU.get(t, t) for t in rl["cut_scene_types"]))
        if rl["hook_rule"]: L.append("- " + rl["hook_rule"])
        if rl["favour_topics"]: L.append("- Ezek a témák mennek a legjobban, ezekből több lesz: " + ", ".join(rl["favour_topics"]))
    return "\n".join(L) + "\n"


def short_error(e):
    return (e or "")[:600]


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
    stats["_error"] = short_error(stats.get("_error", ""))
    recs = [video_record(it, stats.get(it["key"], {})) for it in load_items() if it.get("status") == "posted"]
    rl = rules(recs)
    (OUT / "adatok.json").write_text(json.dumps(dict(updated=rl["updated"], error=stats.get("_error", ""), videos=recs,
        by_kind=aggregate(recs, "kind"), by_topic=aggregate(recs, "topic"), by_len=aggregate(recs, "len"),
        by_title=aggregate(recs, "title_shape"), rules=rl), indent=1, ensure_ascii=False))
    (OUT / "szabalyok.json").write_text(json.dumps(rl, indent=1, ensure_ascii=False))
    (OUT / "jelentes.md").write_text(report(recs, rl, stats.get("_error", "")), encoding="utf-8")
    print("elemző kész:", len(recs), "videó,", rl["based_on"], "elég adattal", ("| hiba: " + stats.get("_error", "")) if stats.get("_error") else "")
    # owner 2026-12-10: "get better after every video" -> the progress log compares each new video with the ones before
    try:
        import fejlodes
        fejlodes.main(stats, recs)
    except Exception as e:
        print("fejlődési napló hiba:", e)
    try:                      # owner 2026-12-28: which 3D film goes better, and 3D against the old look
        import film3d
        film3d.meres()
    except Exception as e:
        print("3D mérés hiba:", e)
    try:                      # owner 2026-12-27: the YouTube team's automatic roles (retention, length, titles, one fix)
        import ytcsapat
        ytcsapat.main(stats)
    except Exception as e:
        print("YouTube-csapat hiba:", e)
    try:                      # owner 2026-12-28: the story engine reads all of the above and orders the next stories
        import iromotor
        iromotor.terv()
    except Exception as e:
        print("történetíró motor hiba:", e)


if __name__ == "__main__":
    main("--offline" in sys.argv)
