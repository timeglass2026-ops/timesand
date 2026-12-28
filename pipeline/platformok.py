"""Per-platform viewer profiles (owner 2026-12-01: "analyse the content per app and tailor everything to OUR viewers").

Every platform has its own audience, its own swipe behaviour and its own best hours. This file holds:
  PROFILES          what we know about each platform, every line marked as DATA (our own numbers) or PRIOR
                    (an assumption from how the platform works, used until our own numbers say otherwise)
  platform_rules()  turns the numbers of the posted videos into rules per platform (elemzes/szabalyok.json "platforms")
  platform_text()   the caption + hashtags in the shape each platform likes (dashboard copy buttons, cross-posting)

Data sources: YouTube Analytics API (pipeline/elemzo.py) and numbers typed into the dashboard "Elemzés" tab
(item "kezi": {"youtube": {...}, "tiktok": {...}, "facebook": {...}}), because TikTok and Facebook have no free
retention API for us. Instagram is not used (account banned 2026-11-30).
"""
import hashlib, re

PLATFORMS = ("youtube", "tiktok", "facebook")
NAME_HU = {"youtube": "YouTube Shorts", "tiktok": "TikTok", "facebook": "Facebook Reels"}
MIN_VIEWS = 300          # per platform, per video: below this a number is noise

# Posting hours in America/New_York (the audience is American). The YouTube slots are the ones napi.py posts at;
# TikTok and Facebook are posted by hand / by the cross-posting task: use the platform's own scheduler for these hours.
PROFILES = {
    "youtube": {
        "times_et": ["12:30", "16:00", "19:30"],
        "length": {"long": [35, 50], "short": [10, 16], "compare": [16, 24], "ages": [35, 55], "legend": [35, 55], "drama": [35, 55]},
        "hook_s": 1.0,
        "hashtags": [2, 3],
        "facts": [
            ("adat", "Csatorna (2026-12-01 22:43): 1,6 E megtekintés 28 nap alatt, 4 feliratkozó; 95,9% a Shorts-feedből jön, vagyis szinte minden néző idegen, aki lapoz."),
            ("adat", "Átlagosan csak 47% marad ott az első másodpercek után (53% ellapozza). A cél 70% fölött: ez a legnagyobb gyengeségünk."),
            ("adat", "'She shouted: did you see?' (48 mp, érzelmi történet): 1055 megtekintés, 56% maradt, kb. 15 mp az átlagos nézés, 27 lájk, +3 feliratkozó. A legjobb."),
            ("adat", "'Same 2 hours. Two lives.' (25 mp, fekete összehasonlító, idő-téma): 693 megtekintés 4 óra alatt, 45% maradt, kb. 7 mp átlag, 16 lájk, még nő."),
            ("adat", "'Same raise. Two futures.' (25 mp, összehasonlító, pénz-téma): 586 megtekintés, csak 32% maradt, kb. 6 mp átlag, 2 lájk, megállt."),
            ("adat", "'A coffee a day. Or $89,000.' (47 mp, pénz-téma): 1 megtekintés, a YouTube egyáltalán nem mutatta meg senkinek."),
            ("adat", "A nézési idő 22%-a tévén megy: a szövegnek nagynak és rövidnek kell lennie."),
            ("feltételezés", "A pénzes videók nálunk gyengébbek (32% és 1 megtekintés az időtémák 45-56%-ával szemben): a YouTube-közönségünk az érzelmi, családi időtörténetekre jön."),
            ("feltételezés", "Az ember (gyerek, apa) és a veszteség az első képen jobban megfog, mint egy cím fekete háttéren: a She shouted nyitóképe a legjobb mintánk."),
        ],
        "rules": [
            "The payoff (the big number or the emotional turn) must land in the LAST 30% of the video; after it at most 4 s to the end.",
            "No near-black frame between scenes: the next scene starts with its main element already visible.",
            "A new visual event (text, number, figure move) at least every 2.5 s; a scene that only waits loses people.",
            "Title carries the number or the contrast; 2-3 hashtags, #shorts goes into the description.",
            "Hook = a PERSON losing something we all know (a child waiting, a parent on the phone) plus one short line; not a bare title on black.",
            "Time/family topics first: money videos at most 1 in 6 on YouTube until a money video keeps 50%+ of viewers.",
        ],
    },
    "tiktok": {
        "times_et": ["19:00", "21:00"],
        "length": {"long": [28, 45], "short": [9, 15], "compare": [14, 22], "ages": [28, 45], "legend": [28, 45], "drama": [28, 45]},
        "hook_s": 0.7,
        "hashtags": [3, 5],
        "facts": [
            ("adat", "@_timeglass (2026-12-01 22:43): 2 videó, mindkettő 0 megtekintés. Ugyanez a tartalom YouTube-on 693 és 1055 megtekintést hozott: a fiók elosztása a gond, nem a tartalom."),
            ("adat", "A második videó magyar idő szerint 13:27-kor ment ki, ami Amerikában hajnali 7:27: rossz időpont."),
            ("adat", "Az első videó szövege még spam címkéket tartalmaz (#fy #fyp cirill betűs címke, #ai); ma már nem szerkeszthető, holnap igen."),
            ("feltételezés", "Új fióknál a TikTok az első 1 mp-et és a végignézési arányt nézi: rövidebb (15-30 mp) videó könnyebben eléri a 100%-ot."),
            ("feltételezés", "Az amerikai esti órák (ET 19-21, magyar idő szerint hajnali 1-3) a legerősebbek; a TikTok Studio ütemezőjével kell beállítani."),
        ],
        "rules": [
            "Text on screen at frame 0 AND motion inside the first 0.7 s (TikTok viewers decide faster than YouTube's).",
            "Only our own soundtrack (original sound); never a foreign or copyrighted sound.",
            "Caption: one short line + a question; 3-5 specific hashtags + always #fyp (owner 2026-12-03); never #foryou #viral #ai.",
            "1 video a day for the first 2 weeks, then 2; never re-upload the same video twice.",
        ],
    },
    "facebook": {
        "times_et": ["12:30", "20:00"],
        "length": {"long": [40, 60], "short": [12, 18], "compare": [18, 28], "ages": [40, 60], "legend": [40, 60], "drama": [40, 60]},
        "hook_s": 1.5,
        "hashtags": [2, 3],
        "facts": [
            ("adat", "Facebook (2026-12-01 22:43): a videók a 'Time Glass' SZEMÉLYES profilon vannak, nem oldalon; a Business Suite szerint ehhez a fiókhoz nem tartozik oldal."),
            ("adat", "Reels: 'Same 2 hours' 266, 'Her first ride' (She shouted) 43, 'Four dollars a day' 38 megtekintés."),
            ("adat", "Itt fordított a sorrend: a rövid fekete összehasonlító nyert, a hosszú történet gyengébb."),
            ("feltételezés", "A Facebook Reels nézői idősebbek (35-65 év), szülők és nagyszülők; a tiszta, egyetlen képből érthető összehasonlítás itt jobban megy."),
            ("feltételezés", "Pénzt és mérhető nézettséget csak egy Facebook-OLDAL (vagy profi mód) ad; személyes profilon nincs statisztika és bevétel."),
            ("feltételezés", "Facebookon a hozzászólás és a megosztás viszi tovább a videót: a szövegben legyen egy személyes kérdés."),
        ],
        "rules": [
            "Short comparison videos (same people, two choices) first, family stories second; money videos only now and then.",
            "Caption: 2-3 warm sentences + a personal question that invites a comment; 2-3 hashtags.",
            "Longer story cut (45-60 s) is fine here; keep the same hook.",
        ],
    },
}

# advice per scene label, used when the retention curve shows people leave in that scene
ADVICE = {
    "hook": "Stronger first frame: a specific number or contrast on screen at 0.0 s, motion within 0.5 s, no slow fade.",
    "tell_open": "Grandpa's intro is too slow: max 2.5 s, start mid-sentence, the grandchild's phone glows from frame 0.",
    "whatif": "The 'What if' beat drags: merge it into the first story scene as a caption, or cut it to 1.5 s.",
    "then": "The back-then scene needs action: a figure moving, a laugh, a new place; never a still room.",
    "today": "The today scene repeats the problem: one shot is enough, make it sharper (one number or one image).",
    "turn": "The turning point is unclear: show the plan (green tag / calendar) BIG and early in the scene.",
    "payoff": "The happy ending scene should show the reward at once (hug, laugh, run), not a slow build.",
    "tell_end": "Ending is too long after the lesson: lesson in one line, calculation counts fast, cut to the slogan.",
    "cards": "Card scene waits too long: cards pop in faster (every 0.4 s) and the counter starts at once.",
    "chart": "Chart scene: start drawing at 0.0 s, finish in 2 s, the final number bigger than anything else.",
    "counters": "Counter scene: one number only, counting fast; a second number makes people leave.",
    "grid": "Calendar grid: fill it in 1.5 s; the difference must be visible in one glance.",
    "lesson": "Closing card holds too long: max 3.5 s, or loop straight back to the hook.",
    "figures": "Figures only stand: give them an action (walk in, cheer, slump) and a line of text.",
    "ages": "The years scene: each age max 3 s, change something visible every time.",
    "scene": "This scene loses people: shorten it and add one new visual event in its first second.",
}
ADVICE_HU = {
    "hook": "erősebb nyitókép: konkrét szám vagy ellentét az első képkockán, mozgás fél másodpercen belül",
    "tell_open": "Grandpa bevezetője túl lassú: max 2,5 mp, a gyerek telefonja már az első képkockán világít",
    "whatif": "a 'What if' kép húzza az időt: rövidebb (1,5 mp) vagy beolvad az első jelenetbe",
    "then": "a régi idős jelenetbe több mozgás kell: futás, nevetés, új helyszín",
    "today": "a mai (sötét) jelenet ismétli a gondot: egy kép elég, élesebben",
    "turn": "a fordulópont nem elég látványos: a terv (zöld címke, naptár) legyen nagy és korán",
    "payoff": "a boldog vég azonnal mutassa a jutalmat (ölelés, nevetés)",
    "tell_end": "a tanulság után túl hosszú a vég: egy sor tanulság, gyors számolás, szlogen",
    "cards": "a kártyás jelenet sokat vár: gyorsabban ugorjanak be a kártyák",
    "chart": "a grafikon rajzolódjon azonnal, 2 mp alatt, a végösszeg legyen a legnagyobb",
    "counters": "egyetlen szám, gyors pörgés; két szám már sok",
    "grid": "a naptárrács 1,5 mp alatt teljen meg",
    "lesson": "a zárókártya túl sokáig áll: max 3,5 mp, vagy vissza a nyitóképhez",
    "figures": "a figurák csak állnak: kapjanak mozdulatot és egy sor szöveget",
    "ages": "az évek-jelenetben minden kor max 3 mp, mindig változzon valami",
    "scene": "rövidebb jelenet, az első másodpercben új látvánnyal",
}

SPAM_TAGS = {"fyp", "fy", "foryou", "foryoupage", "viral", "ai", "shorts", "trending", "xyzbca", "reels", "explore"}


def scene_label(sc, i, n):
    """what a scene does in the story (more useful than its drawing type when people leave)"""
    if i == 0 or sc.get("hook"):
        return "hook"
    t = sc.get("type", "")
    if t == "tell":
        return "tell_end" if sc.get("part") == "end" or i == n - 1 else "tell_open"
    if t == "mono":
        if sc.get("chart"): return "chart"
        if sc.get("counters"): return "counters"
        if sc.get("grid"): return "grid"
        if sc.get("cards"): return "cards"
        if i == n - 1 or sc.get("slogan"): return "lesson"
        return "figures"
    if t in ("result", "end", "host", "goal"):
        return "lesson"
    if t == "ages":
        return "ages"
    if t == "cine":
        if sc.get("turn") or any(a.get("tag") for a in sc.get("actors", [])):
            return "turn"
        if re.match(r"\s*(what if|imagine|picture|suppose)", (sc.get("narration") or "").lower()):
            return "whatif"
        if sc.get("era") == "today":
            return "today"
        return "payoff" if i >= n * 0.7 else "then"
    return "scene"


def _num(x):
    try:
        return None if x in (None, "") else float(x)
    except (TypeError, ValueError):
        return None


def platform_numbers(rec, api, manual):
    """rec: the analyzer record; api: YouTube Analytics numbers; manual: item["kezi"] typed on the dashboard.
    Returns {platform: {views, avg_pct, avg_s, stayed_pct, full_pct, source}} for the platforms that have numbers."""
    out = {}
    yt = dict(manual.get("youtube") or {})
    if api.get("views") is not None:
        yt.update({k: v for k, v in {"views": api.get("views"), "avg_pct": api.get("averageViewPercentage"),
                   "avg_s": api.get("averageViewDuration")}.items() if v is not None})
        yt["source"] = "api"
    for p, d in (("youtube", yt), ("tiktok", manual.get("tiktok") or {}), ("facebook", manual.get("facebook") or {})):
        v = _num(d.get("views"))
        if v is None:
            continue
        x = {"views": int(v), "source": d.get("source") or "kézi"}
        for k in ("avg_pct", "avg_s", "stayed_pct", "full_pct"):
            if _num(d.get(k)) is not None:
                x[k] = _num(d.get(k))
        if "avg_s" not in x and x.get("avg_pct") is not None and rec.get("duration"):
            x["avg_s"] = round(rec["duration"] * x["avg_pct"] / 100.0, 1)
        out[p] = x
    return out


MIN_LEN = {"long": 30, "short": 9, "compare": 15, "ages": 30, "legend": 30, "drama": 30, "film": 20, "rope": 20, "film3d": 15}


def stayer_seconds(x, dur):
    """Shorts/Reels average view time is dragged down by everyone who swiped away in the first second. Divided by the
    share who stayed, it is how long the people who DID start watching kept watching (capped at the video length)."""
    a, st = x.get("avg_s"), x.get("stayed_pct")
    if not a:
        return None
    if st and st > 5:
        a = a / (st / 100.0)
    return round(min(dur or a, a), 1)


def platform_rules(recs):
    """per platform: status, totals, what the numbers say, and the rules the writer follows there"""
    out = {}
    for p in PLATFORMS:
        prof = PROFILES[p]
        rows = [(r, r.get("platforms", {}).get(p)) for r in recs]
        rows = [(r, x) for r, x in rows if x]
        ok = [(r, x) for r, x in rows if x["views"] >= MIN_VIEWS]
        total = sum(x["views"] for _, x in rows)
        notes = []
        length = {k: list(v) for k, v in prof["length"].items()}
        if not rows:
            status = "nincs adat"
        elif len(ok) < 3:
            status = "kevés adat"
        else:
            status = "adat"
        # what the numbers say, even with few videos (shown, but only 3+ videos move the rules)
        best = sorted(rows, key=lambda rx: -rx[1]["views"])
        if best and best[0][1]["views"] > 0:
            r, x = best[0]
            notes.append(("adat", f"Legtöbb megtekintés: '{r['title']}' ({r['kind']}, {r['duration']:.0f} mp), {x['views']}."))
        for r, x in rows:
            if x.get("avg_pct") is not None and x["views"] >= 100:
                left = r["duration"] * x["avg_pct"] / 100.0
                notes.append(("adat", f"'{r['title']}': átlag {x['avg_pct']:.0f}% végignézve, vagyis kb. {left:.0f} mp után mennek el."))
            if x.get("stayed_pct") is not None and x["stayed_pct"] < 60:
                notes.append(("adat", f"'{r['title']}': csak {x['stayed_pct']:.0f}% maradt az első másodpercek után, gyenge a nyitókép."))
        if p == "tiktok" and rows and total == 0:
            notes.append(("adat", "Minden TikTok-videó 0 megtekintésen: ez fiókszintű elosztási gond, nem a tartalomé."))
        if status == "adat":
            for k in ("long", "short", "compare", "ages", "legend", "drama"):
                ks = [stayer_seconds(x, r["duration"]) for r, x in ok if r["kind"] == k and x.get("avg_s")]
                ks = [v for v in ks if v]
                if ks:
                    watched = sum(ks) / len(ks)
                    hi = max(MIN_LEN[k], round(1.25 * watched))
                    length[k] = [min(length[k][0], hi, MIN_LEN[k]), hi]
                    notes.append(("adat", f"{k}: aki elkezdte, átlag {watched:.0f} mp-ig nézte, ezért max. {hi} mp."))
            hk = [x["stayed_pct"] for _, x in ok if x.get("stayed_pct") is not None]
            if hk and sum(hk) / len(hk) < 65:
                notes.append(("adat", "Átlagosan sokan lapoznak el az elején: minden videónál erősebb nyitókép."))
        out[p] = dict(name=NAME_HU[p], status=status, videos=len(rows), views=total, times_et=prof["times_et"],
                      length=length, hook_s=prof["hook_s"], hashtags=prof["hashtags"], rules=prof["rules"],
                      notes=[{"kind": k, "text": t} for k, t in notes], facts=[{"kind": k, "text": t} for k, t in prof["facts"]])
    return out


def _tags(it, n):
    tags = [re.sub(r"[^\w]", "", str(t).lstrip("#")) for t in it.get("hashtags", [])]
    tags = [t for t in tags if t and t.lower() not in SPAM_TAGS]
    return " ".join("#" + t for t in tags[:n])


QUESTIONS = ["When did you last do this?", "Who would you call tonight?", "What would you do with that hour?",
             "Who is waiting for you to look up?", "What will you say yes to this week?", "Who taught you this?"]


def platform_text(it, platform):
    """caption in the shape each platform likes. YouTube keeps the rotating layout of ismetles.post_text."""
    h = int(hashlib.sha1(str(it.get("key") or it.get("title")).encode()).hexdigest(), 16)
    cap = (it.get("caption") or "").strip()
    q = QUESTIONS[h % len(QUESTIONS)]
    sc = it.get("script", {})
    if (it.get("format") or sc.get("format")) in ("mono", "compare", "allegory", "metaphor", "house", "quad"):
        q = ("Which one are you?", "Be honest: which one are you?", "Which side are you on tonight?")[h % 3]
    q = it.get("question") or q              # a film may bring its own question that fits its story (3D films, 2026-12-28)
    if platform == "tiktok":                 # short: the title (it carries the number/contrast) + one question
        return f"{it.get('title', '').strip()} {q}\n\n{_tags(it, 4)} #fyp".strip()   # owner 2026-12-03: always #fyp on TikTok
    if platform == "facebook":
        return f"{it.get('title', '')}\n\n{cap}\n\n{q}\n\n{_tags(it, 3)}".strip()
    import ismetles
    return ismetles.post_text(it)[0]


def all_texts(it):
    out = {}
    for p in PLATFORMS:
        try:
            out[p] = platform_text(it, p)
        except Exception:
            pass
    if it.get("drop_at") is not None:       # owner 2026-12-14: TikTok trending sound, the drop lands on the turn
        d = float(it["drop_at"])
        out["tiktok_zene"] = (f"ZENE (TikTok): válassz egy felkapott hangot, aminek van dropja, és a TikTok hangvágójában "
                              f"úgy állítsd a kezdést, hogy a drop {int(d // 60)}:{d % 60:04.1f}-nél szóljon (itt jön a fordulat).")
    return out
