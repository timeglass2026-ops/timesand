"""Trend watcher (owner 2026-12-10: "always analyse the YouTube Shorts and the famous channels, every video must be
better, improve after every video").

Once a day, with the free YouTube Data API (the same Google key as the uploads, no browser, 0 Ft):
  1. searches the most viewed SHORTS of the last 7 days in our niches (elemzes/trend_beallitas.json -> queries),
  2. reads the newest Shorts of the famous channels we learn from (-> channels) and marks their OUTLIERS
     (a video with 2x+ the channel's own median: that is what worked for them this week),
  3. measures what the winners share (number in the title, question, "who wins", "you", length in seconds)
     and compares it with OUR last videos.

Writes elemzes/trendek.json (the script writer reads it, CLAUDE_FELADAT step 0g) and elemzes/TREND-FIGYELO.md
(Hungarian). We learn SHAPES (hook, length, structure), never copy a title, a story or a picture.

    python3 pipeline/trendfigyelo.py            # at most once per 20 h
    python3 pipeline/trendfigyelo.py --force
Quota: ~100 units per query + a few for channels: about 1,000 of the free 10,000 a day.
"""
import datetime as dt, json, os, pathlib, re, statistics, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
OUT = ROOT / "elemzes"
CONF = OUT / "trend_beallitas.json"
API = "https://www.googleapis.com/youtube/v3/"
MAX_SHORT_S = 180


def now():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def iso_s(d):
    """ISO 8601 duration (PT1M5S) -> seconds"""
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return 0
    dd, h, mi, s = (int(x or 0) for x in m.groups())
    return dd * 86400 + h * 3600 + mi * 60 + s


def features(title, secs):
    t = (title or "").strip()
    lo = t.lower()
    return {
        "number": bool(re.search(r"[\d$€£₹]", t)),
        "question": "?" in t,
        "who_wins": bool(re.search(r"who wins|who (gets|makes|ends|becomes)|which (one|would)|\bvs\.?\b|versus", lo)),
        "you": bool(re.search(r"\byou(r)?\b", lo)),
        "money": bool(re.search(r"[$€£₹]|money|rich|million|invest|salary|broke|debt", lo)),
        "time": bool(re.search(r"\b(time|years?|days?|hours?|minutes?|left|later|parents?|mom|dad|grandpa|grandma)\b", lo)),
        "words": len(t.split()),
        "seconds": secs,
    }


class Api:
    def __init__(self, tok, get=None):
        self.tok = tok
        self.units = 0
        if get is None:
            import requests
            get = requests.get
        self._get = get

    def get(self, path, cost, **params):
        r = self._get(API + path, headers={"Authorization": f"Bearer {self.tok}"}, params=params, timeout=60)
        self.units += cost
        if r.status_code != 200:
            import elemzo
            raise RuntimeError(elemzo.google_reason(r))
        return r.json()

    def videos(self, ids):
        out = []
        for i in range(0, len(ids), 50):
            j = self.get("videos", 1, part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50]), maxResults=50)
            for v in j.get("items", []):
                sn, st = v.get("snippet", {}), v.get("statistics", {})
                secs = iso_s(v.get("contentDetails", {}).get("duration"))
                pub = sn.get("publishedAt", "")[:19]
                try:
                    age_d = max(0.25, (now() - dt.datetime.strptime(pub, "%Y-%m-%dT%H:%M:%S")).total_seconds() / 86400)
                except ValueError:
                    age_d = 1.0
                views = int(st.get("viewCount", 0))
                out.append(dict(id=v["id"], url="https://youtube.com/shorts/" + v["id"], title=sn.get("title", ""),
                                channel=sn.get("channelTitle", ""), published=pub, seconds=secs, views=views,
                                likes=int(st.get("likeCount", 0)), comments=int(st.get("commentCount", 0)),
                                views_per_day=round(views / age_d), f=features(sn.get("title", ""), secs)))
        return out


def search(api, q, days):
    after = (now() - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    j = api.get("search", 100, part="id", q=q + " #shorts", type="video", videoDuration="short", order="viewCount",
                publishedAfter=after, relevanceLanguage="en", regionCode="US", maxResults=15)
    ids = [x["id"]["videoId"] for x in j.get("items", []) if x.get("id", {}).get("videoId")]
    return [v for v in api.videos(ids) if 0 < v["seconds"] <= MAX_SHORT_S]


def channel(api, handle, n=15):
    h = handle.lstrip("@")
    j = api.get("channels", 1, part="contentDetails,snippet,statistics", forHandle=h)
    if not j.get("items"):
        return None
    c = j["items"][0]
    up = c["contentDetails"]["relatedPlaylists"]["uploads"]
    pl = api.get("playlistItems", 1, part="contentDetails", playlistId=up, maxResults=n)
    ids = [x["contentDetails"]["videoId"] for x in pl.get("items", [])]
    vids = [v for v in api.videos(ids) if 0 < v["seconds"] <= MAX_SHORT_S]
    med = statistics.median([v["views"] for v in vids]) if vids else 0
    for v in vids:
        v["x_median"] = round(v["views"] / med, 1) if med else 0
    return dict(handle="@" + h, name=c["snippet"].get("title", h), subs=int(c.get("statistics", {}).get("subscriberCount", 0) or 0),
                median_views=int(med), videos=sorted(vids, key=lambda v: -v["views"]),
                outliers=[v for v in sorted(vids, key=lambda v: -v["x_median"]) if v["x_median"] >= 2.0][:3])


def share(vs, k):
    return round(100 * sum(1 for v in vs if v["f"][k]) / len(vs)) if vs else 0


def patterns(vs):
    """what the top third (by views per day) has more of than the rest"""
    if len(vs) < 6:
        return dict(n=len(vs), top={}, rest={}, lifts=[], median_s=None)
    srt = sorted(vs, key=lambda v: -v["views_per_day"])
    k = max(3, len(srt) // 3)
    top, rest = srt[:k], srt[k:]
    keys = ("number", "question", "who_wins", "you", "money", "time")
    t = {x: share(top, x) for x in keys}
    r = {x: share(rest, x) for x in keys}
    lifts = sorted([(x, t[x] - r[x]) for x in keys], key=lambda z: -z[1])
    return dict(n=len(vs), top=t, rest=r, lifts=[dict(feature=x, diff=d) for x, d in lifts if abs(d) >= 10],
                median_s=round(statistics.median(v["seconds"] for v in top)),
                median_words=round(statistics.median(v["f"]["words"] for v in top)))


FEAT_HU = {"number": "szám a címben", "question": "kérdés a címben", "who_wins": "'ki nyer / melyik' verseny",
           "you": "'you' (második személy)", "money": "pénz-téma", "time": "idő/család-téma"}


def ours():
    """our last posted videos, for the same measures"""
    out = []
    for p in sorted((ROOT / "varolista").glob("20*.json")):
        try:
            it = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if it.get("status") == "posted":
            out.append(dict(title=it.get("title", ""), posted=it.get("posted_at") or it.get("when") or "",
                            f=features(it.get("title", ""), round(float(it.get("duration") or 0)))))
    return sorted(out, key=lambda x: x["posted"])[-10:]


def advice(pat, our):
    """3-5 concrete lines for the next scripts (Hungarian for the owner, English lines for the writer)"""
    hu, en = [], []
    if not pat.get("lifts") and pat.get("median_s") is None:
        return hu, en
    # topic shares stay with OUR data (money is weak for us, fejlodes.py); from the trends we take hook/title shapes
    for l in [l for l in pat["lifts"] if l["feature"] in ("number", "question", "who_wins", "you")][:3]:
        if l["diff"] <= 0:
            continue
        x = l["feature"]
        o = share(our, x)
        if o < pat["top"].get(x, 0):
            hu.append(f"A heti nyertesek {pat['top'][x]}%-ánál van {FEAT_HU[x]}, nálunk {o}%: több kell belőle.")
            en.append(f"This week's top Shorts use '{x}' in {pat['top'][x]}% of titles (ours {o}%): use it more.")
    ms = pat.get("median_s")
    if ms:
        os_ = [v["f"]["seconds"] for v in our if v["f"]["seconds"]]
        om = round(statistics.median(os_)) if os_ else None
        hu.append(f"A nyertesek fele {ms} mp-nél rövidebb" + (f" (a mieink medián {om} mp)." if om else "."))
        en.append(f"Top Shorts median length this week: {ms} s" + (f" (ours: {om} s)" if om else "") +
                  ". If ours are longer, cut, do not pad.")
    if pat.get("median_words"):
        en.append(f"Top titles have about {pat['median_words']} words.")
    return hu, en


def run(api, conf):
    days = int(conf.get("days", 7))
    found, errors = {}, []
    for q in conf.get("queries", []):
        try:
            for v in search(api, q, days):
                v["query"] = q
                found.setdefault(v["id"], v)
        except Exception as e:
            errors.append(f"keresés '{q}': {str(e)[:160]}")
            if "quota" in str(e).lower():
                break
    chans = []
    for h in conf.get("channels", []):
        try:
            c = channel(api, h)
            if c:
                chans.append(c)
            else:
                errors.append(f"csatorna {h}: nem található")
        except Exception as e:
            errors.append(f"csatorna {h}: {str(e)[:160]}")
    vs = sorted(found.values(), key=lambda v: -v["views_per_day"])
    pat = patterns(vs)
    our = ours()
    hu, en = advice(pat, our)
    return dict(updated=now().strftime("%Y-%m-%d %H:%M UTC"), days=days, units=api.units, errors=errors,
                top=vs[:20], patterns=pat, channels=chans, advice_hu=hu, writer_rules=en,
                ours=dict(n=len(our), shares={k: share(our, k) for k in FEAT_HU}))


def report(d):
    L = ["# Trendfigyelő (automatikus, naponta)", "", f"Frissítve: {d['updated']} · az elmúlt {d['days']} nap Shortsai · "
         f"felhasznált YouTube-kvóta: {d['units']} / 10 000", "",
         "Csak a MINTÁT tanuljuk (nyitókép, hossz, szerkezet); címet, történetet, képet soha nem másolunk.", ""]
    if d["errors"]:
        L += ["⚠️ " + e for e in d["errors"][:6]] + [""]
    if d["advice_hu"]:
        L += ["## Mit veszünk át a következő videókba", ""] + [f"- {x}" for x in d["advice_hu"]] + [""]
    p = d["patterns"]
    if p.get("top"):
        L += ["## Mi közös a heti legjobbakban (felső harmad vs. a többi)", "",
              "| jellemző | legjobbak | többi | mi (utolsó 10) |", "|---|---|---|---|"]
        for k in FEAT_HU:
            L.append(f"| {FEAT_HU[k]} | {p['top'][k]}% | {p['rest'][k]}% | {d['ours']['shares'][k]}% |")
        L.append("")
    if d["top"]:
        L += ["## A hét legnézettebb Shortsai a témáinkban", "", "| nézés/nap | nézés | hossz | cím | csatorna |", "|---|---|---|---|---|"]
        for v in d["top"][:15]:
            t = v["title"].replace("|", "/")[:70]
            L.append(f"| {v['views_per_day']:,} | {v['views']:,} | {v['seconds']} s | [{t}]({v['url']}) | {v['channel']} |")
        L.append("")
    if d["channels"]:
        L += ["## Híres csatornák: mi ment náluk a héten", ""]
        for c in d["channels"]:
            L.append(f"- **{c['name']}** ({c['handle']}, {c['subs']:,} feliratkozó, medián {c['median_views']:,} nézés)")
            for v in c["outliers"]:
                L.append(f"  - {v['x_median']}x a saját átlaguk: [{v['title'][:70]}]({v['url']}) – {v['views']:,} nézés, {v['seconds']} s")
            if not c["outliers"]:
                L.append("  - a héten nem volt kiugró videójuk")
        L.append("")
    return "\n".join(L) + "\n"


def main(force=False):
    OUT.mkdir(exist_ok=True)
    jp = OUT / "trendek.json"
    if jp.exists() and not force:
        try:
            last = dt.datetime.strptime(json.loads(jp.read_text())["updated"][:16], "%Y-%m-%d %H:%M")
            if now() - last < dt.timedelta(hours=20):
                print("trendfigyelő: 20 órán belül már futott"); return
        except Exception:
            pass
    import elemzo
    tok = elemzo._token()
    if not tok:
        print("trendfigyelő: nincs YouTube-kulcs"); return
    conf = json.loads(CONF.read_text(encoding="utf-8"))
    d = run(Api(tok), conf)
    jp.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    (OUT / "TREND-FIGYELO.md").write_text(report(d), encoding="utf-8")
    print(f"trendfigyelő kész: {len(d['top'])} felkapott Short, {len(d['channels'])} csatorna, kvóta {d['units']}",
          ("| hibák: " + "; ".join(d["errors"][:3])) if d["errors"] else "")


if __name__ == "__main__":
    main("--force" in sys.argv)
