"""Idea collector for the pro storyteller (owner 2026-12-15: "build a thread that writes very sad, very atmospheric
stories like a pro, collects ideas from sites it can read; time = very sad, money = spectacular, every story punchy").

Once a day (feldolgozo.yml, after the trend watcher) it reads places where real people talk about TIME and MONEY and
keeps only the IDEA SEEDS, scored for what our channel needs:
  1. YouTube comments under the most watched time/money Shorts (Data API, the same key as the uploads, ~1 unit/video)
     - the "I wish I had..." comments are the saddest true moments on the internet,
  2. Reddit (public JSON, best effort: Reddit sometimes refuses servers) - r/AskOldPeople, r/Parenting, r/Fire ...,
  3. Google News RSS searches - real money twists (the secret millionaire janitor, the lottery that ruined a family).

Every seed gets: tema (ido = time / penz = money), sad score (loss, last time, too late, empty chair...), spectacle
score (big numbers, years, %), engagement, and one-line "angle" hints. The writer (CLAUDE_FELADAT 0o) picks from
tortenetek/OTLETBANK.md, turns ONE seed into an invented Grandpa film (never the real person, never their words,
never a name), and writes the seed's id into the script's "otlet" field; this file marks it used next day.

    python3 pipeline/otletgyujto.py            # at most once per 20 h
    python3 pipeline/otletgyujto.py --force
Output: tortenetek/otletbank.json (rolling, newest + best kept) and tortenetek/OTLETBANK.md (Hungarian, top seeds).
"""
import datetime as dt, glob, hashlib, html, json, math, os, pathlib, re, sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
TORT = ROOT / "tortenetek"
CONF = TORT / "otlet_forrasok.json"
BANK = TORT / "otletbank.json"
REPORT = TORT / "OTLETBANK.md"
UA = "TimeGlassIdeaBot/1.0 (story ideas; contact via github timesand)"

# --- scoring -----------------------------------------------------------------------------------------------------
SAD = [  # (pattern, weight): what makes a time story hurt
    (r"\blast time\b", 3), (r"\bnever (?:got|had|said|told|called|visited|came back)\b", 3), (r"\btoo late\b", 3),
    (r"\bwish i (?:had|could|would)\b", 3), (r"\bregret", 2.5), (r"\bpassed (?:away)?\b", 2.5), (r"\bdied\b", 2),
    (r"\bfuneral\b", 2), (r"\bhospital\b", 1.5), (r"\bempty (?:chair|room|house|seat|bed)\b", 3),
    (r"\bvoice ?mail\b", 3), (r"\bhis chair\b|\bher chair\b", 2), (r"\bmiss (?:him|her|them|you)\b", 2),
    (r"\bgoodbye\b", 1.5), (r"\balone\b", 1.5), (r"\bdidn'?t know (?:it was|that was)\b", 3),
    (r"\bgrew up\b", 1.5), (r"\b(?:dad|father|mom|mother|grandpa|grandma|son|daughter|kids?)\b", 1),
    (r"\b(?:phone|work|overtime|office|busy)\b", 0.8), (r"\b(?:later|next (?:week|time|year)|someday)\b", 1.5),
    (r"\b\d+ (?:visits|sundays|summers|christmases|weekends) left\b", 4), (r"\bcount(?:ing)? down\b", 1.5),
]
SPECTACLE = [  # what makes a money story LOOK big
    (r"\$\s?\d[\d,.]*\s?(?:k|m|million|billion|thousand)?", 2), (r"\b\d[\d,.]*\s?(?:million|billion)\b", 3),
    (r"\b\d+(?:\.\d+)?\s?%", 1.5), (r"\b\d+ years?\b", 1), (r"\bcompound", 2.5), (r"\binvest", 1.5),
    (r"\bretire", 1.5), (r"\bnet worth\b", 2), (r"\bmillionaire\b", 2.5), (r"\bbroke\b", 2), (r"\bdebt\b", 1.5),
    (r"\blottery\b", 2), (r"\bleft (?:a )?fortune\b|\bleft \$", 3), (r"\bsecret(?:ly)?\b", 1.5),
    (r"\bfrom (?:nothing|zero)\b", 2), (r"\bevery (?:day|month|week)\b", 1), (r"\bjanitor|cleaner|waitress|mechanic\b", 1.5),
]
TIME_HINT = r"\b(?:time|hours?|years?|kids?|dad|mom|father|mother|grand(?:pa|ma|parents?)|family|visit|phone|work)\b"
MONEY_HINT = r"\b(?:\$|money|invest\w*|sav\w+|debt|salary|pay|rich|broke|million\w*|stocks?|retire\w*|fortune)\b"
# news noise: draws, listicles, stock tips - no story in them
NOISE = r"winning (?:powerball|mega millions|lottery|lotto)? ?numbers|\bpercentage of\b|\bstock to buy\b|\bbest .* to buy\b|\bprice prediction\b|\bjackpot (?:rises|grows)\b|\bresults for\b"
# what we never build a story on (privacy, harm, monetization)
BLOCK = r"\b(?:suicid\w*|self[- ]harm|abuse\w*|rape|overdose|murder\w*|porn|nsfw|crypto pump|onlyfans)\b"


def _score(text, table):
    t = text.lower()
    return round(sum(w * min(3, len(re.findall(p, t))) for p, w in table), 1)


def classify(text, hint=None):
    t = text.lower()
    tm, mn = len(re.findall(TIME_HINT, t)), len(re.findall(MONEY_HINT, t))
    if hint in ("ido", "penz") and (tm if hint == "ido" else mn):
        return hint
    if mn and tm and min(mn, tm) * 2 >= max(mn, tm):
        return "mindketto"
    return "penz" if mn > tm else "ido"


def angles(tema, text):
    """one-line hints how the seed becomes a Grandpa film (the writer chooses, these only point the way)"""
    t = text.lower()
    out = []
    if tema in ("ido", "mindketto"):
        if re.search(r"last time|didn'?t know", t):
            out.append("az utolsó alkalom, amiről senki nem tudta, hogy az utolsó")
        if re.search(r"later|next (?:week|time)|someday", t):
            out.append("a 'majd később', ami soha nem jött el")
        if re.search(r"phone|work|overtime|busy|office", t):
            out.append("a telefon/munka nyer, a szeretett ember vár - visszaszámláló (... LEFT)")
        if re.search(r"chair|room|house|voice ?mail", t):
            out.append("egy tárgy marad utána (üres szék, hangposta, kabát)")
        out.append("Grandpa saját emléke: ő volt az, aki elkésett - a fordulat: a gyerek most még nem késik el")
    if tema in ("penz", "mindketto"):
        if re.search(r"compound|invest|year", t):
            out.append("évszámláló + pénzeső: kicsi összeg, évtizedek, hatalmas végszám")
        if re.search(r"janitor|cleaner|secret|waitress|mechanic", t):
            out.append("a csendes ember, akiről senki nem hitte - a végén kiderül a szám")
        if re.search(r"lottery|broke|debt", t):
            out.append("a hirtelen pénz elfolyik - két élet ugyanonnan, az egyik eltűnik")
        out.append("két ember ugyanazzal a fizetéssel, EGY szokás különbség, a szakadék láthatóan nő")
    return out[:3]


def seed(source, url, title, body, engagement, hint=None, extra=None):
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", f"{title}. {body}"))).strip()
    if len(text) < 40 or re.search(BLOCK, text.lower()) or re.search(NOISE, text.lower()):
        return None
    tema = classify(text, hint)
    sad, spec = _score(text, SAD), _score(text, SPECTACLE)
    fit = sad if tema == "ido" else spec if tema == "penz" else (sad + spec) * 0.6
    if fit < 2:                                   # nothing sad or big in it: not a seed for us
        return None
    score = round(fit * 2 + math.log10(1 + max(0, engagement)) * 3, 1)
    sid = hashlib.sha1((url + title[:80]).encode()).hexdigest()[:10]
    d = dict(id=sid, source=source, url=url, tema=tema, cim=title[:140].strip(), kivonat=text[:420],
             szomoru=sad, latvanyos=spec, engagement=int(engagement), pont=score, szog=angles(tema, text),
             talalt=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"))
    d.update(extra or {})
    return d


# --- sources -----------------------------------------------------------------------------------------------------
def _get(url, params=None, headers=None, get=None, timeout=30):
    if get is None:
        import requests
        get = requests.get
    h = {"User-Agent": UA}
    h.update(headers or {})
    return get(url, params=params, headers=h, timeout=timeout)


def youtube_comments(conf, get=None, tok=None, trends=None):
    """top comments (by relevance) under the most viewed time/money Shorts: trend watcher's list + own searches"""
    out, errs, units = [], [], 0
    if not tok:
        return out, ["youtube: nincs kulcs"], 0
    API = "https://www.googleapis.com/youtube/v3/"
    hdr = {"Authorization": f"Bearer {tok}"}
    ids = []
    if not conf.get("youtube_comments", True):
        return out, [], 0
    for v in (trends or {}).get("top", []):
        f = v.get("f", {})
        if (f.get("time") or f.get("money")) and v.get("comments", 0) >= 20 and v.get("id") not in ids:
            ids.append((v["id"], v.get("title", "")))
        if len(ids) >= conf.get("youtube_comment_videos_from_trends", 6):
            break
    for q in (conf.get("youtube_comment_queries", []) if conf.get("youtube_comments", True) else []):
        try:
            r = _get(API + "search", dict(part="snippet", q=q, type="video", order="viewCount", maxResults=2,
                                          relevanceLanguage="en"), hdr, get)
            units += 100
            if r.status_code != 200:
                errs.append(f"youtube search {q}: {r.status_code}"); continue
            for it in r.json().get("items", []):
                vid = it.get("id", {}).get("videoId")
                if vid and vid not in [i for i, _ in ids]:
                    ids.append((vid, it.get("snippet", {}).get("title", "")))
        except Exception as e:
            errs.append(f"youtube search {q}: {e}")
    for vid, vtitle in ids:
        if any("403" in e and "comments" in e for e in errs):
            errs.append("youtube kommentek: a kulcs nem olvashat kommentet (403, youtube.force-ssl jogosultság kell) - kihagyva")
            break
        try:
            r = _get(API + "commentThreads", dict(part="snippet", videoId=vid, order="relevance", textFormat="plainText",
                                                  maxResults=conf.get("comments_per_video", 25)), hdr, get)
            units += 1
            if r.status_code != 200:
                errs.append(f"youtube comments {vid}: {r.status_code}"); continue
            for it in r.json().get("items", []):
                c = it.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
                txt = c.get("textDisplay") or c.get("textOriginal") or ""
                if len(txt.split()) < 8:
                    continue
                s = seed("youtube-komment", f"https://youtube.com/shorts/{vid}", txt[:120], txt,
                         int(c.get("likeCount", 0)), extra={"video": vtitle[:90]})
                if s:
                    out.append(s)
        except Exception as e:
            errs.append(f"youtube comments {vid}: {e}")
    return out, errs, units


def reddit(conf, get=None):
    out, errs = [], []
    for r_ in conf.get("reddit", []):
        sub = r_["sub"]
        try:
            r = _get(f"https://www.reddit.com/r/{sub}/top.json", dict(t="week", limit=40), get=get)
            if r.status_code != 200:
                r = _get(f"https://old.reddit.com/r/{sub}/top.json", dict(t="week", limit=40), get=get)
            if r.status_code != 200:
                rss = _get(f"https://www.reddit.com/r/{sub}/top/.rss", dict(t="week", limit=40), get=get)
                if rss.status_code != 200:
                    errs.append(f"reddit r/{sub}: {r.status_code}"); continue
                ns = {"a": "http://www.w3.org/2005/Atom"}
                root = ET.fromstring(rss.content if hasattr(rss, "content") else rss.text.encode())
                for i, e in enumerate(root.findall("a:entry", ns)):
                    link = e.find("a:link", ns)
                    s = seed("reddit r/" + sub, link.get("href") if link is not None else "", e.findtext("a:title", "", ns),
                             (e.findtext("a:content", "", ns) or "")[:1500], max(1, 200 - 5 * i), r_.get("tema"))
                    if s:
                        out.append(s)
                continue
            for ch in r.json().get("data", {}).get("children", []):
                p = ch.get("data", {})
                if p.get("over_18") or p.get("stickied"):
                    continue
                s = seed("reddit r/" + sub, "https://www.reddit.com" + p.get("permalink", ""), p.get("title", ""),
                         (p.get("selftext") or "")[:1500], int(p.get("score", 0)) + 3 * int(p.get("num_comments", 0)),
                         r_.get("tema"))
                if s:
                    out.append(s)
        except Exception as e:
            errs.append(f"reddit r/{sub}: {e}")
    return out, errs


def news(conf, get=None):
    out, errs = [], []
    for n in conf.get("news_queries", []):
        try:
            r = _get("https://news.google.com/rss/search", dict(q=n["q"] + " when:30d", hl="en-US", gl="US",
                                                                  ceid="US:en"), get=get)
            if r.status_code != 200:
                errs.append(f"news {n['q']}: {r.status_code}"); continue
            root = ET.fromstring(r.content if hasattr(r, "content") else r.text.encode())
            for i, it in enumerate(root.iter("item")):
                if i >= 12:
                    break
                s = seed("hír", it.findtext("link") or "", it.findtext("title") or "", it.findtext("description") or "",
                         max(1, 60 - 5 * i), n.get("tema"))   # Google's order = relevance; no public counts
                if s:
                    out.append(s)
        except Exception as e:
            errs.append(f"news {n['q']}: {e}")
    return out, errs


# --- bank --------------------------------------------------------------------------------------------------------
def used_ids():
    ids = set()
    for p in glob.glob(str(ROOT / "forgatokonyvek" / "**" / "*.json"), recursive=True) + \
             glob.glob(str(ROOT / "varolista" / "*.json")):
        try:
            v = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        o = v.get("otlet") if isinstance(v, dict) else None
        for x in (o if isinstance(o, list) else [o]):
            if isinstance(x, str) and re.fullmatch(r"[0-9a-f]{10}", x):
                ids.add(x)
    return ids


def merge(old, new, keep=400, used=None):
    by = {x["id"]: x for x in old if not re.search(NOISE, (x.get("kivonat") or "").lower())}
    for x in new:
        if x["id"] in by:
            x["talalt"] = by[x["id"]].get("talalt", x["talalt"])
        by[x["id"]] = x
    used = used or set()
    for x in by.values():
        x["felhasznalva"] = x["id"] in used or x.get("felhasznalva", False)
    today = dt.date.today()

    def rank(x):
        try:
            age = (today - dt.date.fromisoformat(x["talalt"])).days
        except Exception:
            age = 30
        return x["pont"] * (0.5 ** (age / 21))     # fresh ideas first, a good one lives ~3 weeks
    return sorted(by.values(), key=rank, reverse=True)[:keep]


def report(bank, errs):
    L = ["# ÖTLETBANK - a profi történetíró nyersanyaga", "",
         f"Frissítve: {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC · {len(bank)} ötlet · "
         f"felhasználatlan: {sum(1 for x in bank if not x.get('felhasznalva'))}", "",
         "Az író (CLAUDE_FELADAT 0o) innen választ: EGY magot vesz, kitalált Grandpa-filmmé alakítja (soha nem a valódi "
         "embert, a szavait vagy a nevét), és a mag `id`-ját beírja a forgatókönyv `\"otlet\"` mezőjébe.", ""]
    for tema, cim in (("ido", "IDŐ - nagyon szomorú"), ("penz", "PÉNZ - nagyon látványos"), ("mindketto", "IDŐ + PÉNZ")):
        xs = [x for x in bank if x["tema"] == tema and not x.get("felhasznalva")][:12]
        L += [f"## {cim}", ""]
        if not xs:
            L += ["- (még nincs)", ""]
        for x in xs:
            L.append(f"- `{x['id']}` **{x['pont']}** (szomorú {x['szomoru']}, látványos {x['latvanyos']}, "
                     f"{x['source']}): {x['kivonat'][:220]}")
            for a in x.get("szog", []):
                L.append(f"  - szög: {a}")
        L.append("")
    if errs:
        L += ["## Hibák (nem baj, a többi forrás ment)", ""] + [f"- {e}" for e in errs[:15]]
    return "\n".join(L) + "\n"


def collect(conf, get=None, tok=None, trends=None):
    allx, errs = [], []
    yt, e1, units = youtube_comments(conf, get, tok, trends)
    rd, e2 = reddit(conf, get)
    nw, e3 = news(conf, get)
    allx = yt + rd + nw
    return allx, e1 + e2 + e3, units


def main(force=False):
    if BANK.exists() and not force:
        try:
            last = dt.datetime.strptime(json.loads(BANK.read_text())["updated"][:16], "%Y-%m-%d %H:%M")
            if dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - last < dt.timedelta(hours=20):
                print("ötletgyűjtő: 20 órán belül már futott"); return
        except Exception:
            pass
    conf = json.loads(CONF.read_text(encoding="utf-8"))
    tok = None
    try:
        import elemzo
        tok = elemzo._token()
    except Exception as e:
        print("ötletgyűjtő: YouTube-kulcs nélkül megy tovább:", str(e)[:120])
    trends = None
    tp = ROOT / "elemzes" / "trendek.json"
    if tp.exists():
        try:
            trends = json.loads(tp.read_text())
        except Exception:
            pass
    new, errs, units = collect(conf, tok=tok, trends=trends)
    old = json.loads(BANK.read_text()).get("ideas", []) if BANK.exists() else []
    bank = merge(old, new, conf.get("keep", 400), used_ids())
    BANK.write_text(json.dumps(dict(updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                                    units=units, errors=errs, ideas=bank), indent=1, ensure_ascii=False))
    REPORT.write_text(report(bank, errs), encoding="utf-8")
    print(f"ötletgyűjtő kész: {len(new)} új mag, bank {len(bank)}, YouTube-kvóta {units}",
          ("| hibák: " + "; ".join(errs[:3])) if errs else "")


if __name__ == "__main__":
    main("--force" in sys.argv)
