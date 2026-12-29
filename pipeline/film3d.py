"""3D films (owner 2026-12-28: "Nagyon szuper, ezek menjenek, cseréld le az összes videót a stúdióban, ezeket kezdjük el
gyártani, figyeljük meg melyik megy jobban, és az alapján gyártsd le").

The pictures are rendered on the owner's own computer (engine/film3d, Blender), not on GitHub Actions. A finished film
reaches the studio like this:
  1. the film file is committed to the work branch once (one commit), the next commit takes it out again;
  2. varolista/<key>.json comes to main with status "erkezik" and "forras": {"commit", "path", "sha256"};
  3. feldolgoz -> fogad() downloads the file, checks it, stores it on the "videok" release like every other video and books
     the next free slot. The phone copies are made by the usual `napi.py lejatszo` step.

meres() = "which one goes better": every posted 3D film against the other 3D films and against the old look, at the same
age (48 h). Writes elemzes/meres3d.json (studio, writer) and elemzes/3D-MERES.md. Runs at the end of elemzo.py.
CLI: python3 pipeline/film3d.py ellenoriz FILE... (checks 3D scripts) | meres"""
import datetime as dt, hashlib, json, os, pathlib, re, statistics, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FORMAT = "film3d"
STORIES = ROOT / "forgatokonyvek" / "3d"        # stories waiting to be built as 3D films
MAX_TRIES = 6
MIN_FILMS = 5          # no verdict from fewer films: one video can be luck (or bad luck)
OLD_WINDOW = 20        # compared with the last 20 videos of the old look


def is3d(v):
    return (v.get("format") or (v.get("script") or {}).get("format")) == FORMAT


# ---------------------------------------------------------------- a finished film arrives
def fogad(items, save, approve, notify, out):
    """status "erkezik" -> file stored on the release, slot booked. Returns how many films arrived."""
    n = 0
    for it in items:
        if it.get("status") != "erkezik":
            continue
        try:
            _store(it, out)
        except Exception as e:
            tries = it["erkezes_hiba"] = int(it.get("erkezes_hiba") or 0) + 1
            print("3D film nem érkezett meg:", it.get("key"), e)
            if tries >= MAX_TRIES:
                it["status"] = "hibas"
                notify(f"⚠️ **{it.get('title')}**: a kész 3D film nem került be a stúdióba.\n\n`{str(e)[:300]}`")
            save(it)
            continue
        it.pop("erkezes_hiba", None)
        it["status"] = "pending"
        try:
            import platformok
            it["platform_text"] = platformok.all_texts(it)
        except Exception as e:
            print("platform-szöveg kihagyva:", e)
        save(it)
        print("3D film a stúdióban:", it["key"], approve(it) or "nincs szabad időpont")
        n += 1
    return n


def _store(it, out):
    import github
    f = it["forras"]
    if not (re.fullmatch(r"[0-9a-f]{40}", f["commit"]) and re.fullmatch(r"[\w./-]+\.mp4", f["path"]) and ".." not in f["path"]):
        raise ValueError("hibás forrás")
    pathlib.Path(out).mkdir(exist_ok=True)
    mp4 = str(pathlib.Path(out) / f"{it['key']}-v{it['version']}.mp4")
    github.download(f"https://raw.githubusercontent.com/{github.repo()}/{f['commit']}/{f['path']}", mp4)
    got = hashlib.sha256(pathlib.Path(mp4).read_bytes()).hexdigest()
    if got != f["sha256"]:
        os.unlink(mp4)
        raise ValueError("a fájl sérülten érkezett")
    it["video_url"] = github.upload_video(mp4, os.path.basename(mp4))


def csere(items, save, notify, out):
    """a waiting film gets a new file (owner 2026-12-29: new voice in every film that is not out yet):
    "csere": {"version", "commit", "path", "sha256"}. The old file stays in its slot until the new one is stored, so the slot
    is never empty; status and time do not change. Returns how many files were changed."""
    n = 0
    for it in items:
        c = it.get("csere")
        if not c or c.get("hibas"):
            continue
        if it.get("status") not in ("approved", "pending", "ok_req") or it.get("published"):
            it.pop("csere")                                # it is out already: what is out is not touched
            save(it)
            continue
        new = dict(it, version=int(c["version"]), forras={k: c[k] for k in ("commit", "path", "sha256")})
        try:
            _store(new, out)
        except Exception as e:
            c["hiba"] = int(c.get("hiba") or 0) + 1
            print("a csere nem érkezett meg:", it.get("key"), e)
            if c["hiba"] >= MAX_TRIES:
                c["hibas"] = True
                notify(f"⚠️ **{it.get('title')}**: az új változat nem érkezett meg, a régi megy ki.\n\n`{str(e)[:300]}`")
            save(it)
            continue
        it.update(version=new["version"], forras=new["forras"], video_url=new["video_url"])
        for k in ("csere", "video_sha", "save_sha"):       # the phone copies are made again by the "lejatszo" step
            it.pop(k, None)
        save(it)
        print("új változat:", it["key"], "v%d" % it["version"], it.get("when"))
        n += 1
    return n


# ---------------------------------------------------------------- the Hungarian channel (owner 2026-12-28)
# "Na csináljuk meg a magyar oldalakat yt Facebook TikTok, először csak a yt és a TikTok": the SAME 3D film with the
# Hungarian voice and captions (engine/film3d/hu.py, made on the owner's computer next to the English film) goes to the
# Hungarian channel. It arrives like the English one, inside the same queue item:
#   "hu": {"status": "erkezik", "forras": {"commit", "path", "sha256"}, "title", "description", "question", "hashtags"}
# and goes out once the English film is approved (owner approves once in the studio), at a Hungarian evening time.
HU_TOKEN = "YT_HU_REFRESH_TOKEN"
HU_PLATFORMS = ("youtube",)          # TikTok follows when the Hungarian TikTok account is connected


HU_SLOTS = ("12:15", "19:30")     # owner 2026-12-28: Hungarian videos at Hungarian prime time (lunch + evening, Budapest)


def hu_when(used, now_s, tz, key=""):
    """the next free Hungarian prime-time slot (Budapest 12:15 / 19:30, +-10 min fixed per film), in the queue's time
    zone; one film per slot, never in the past"""
    from zoneinfo import ZoneInfo
    bud = ZoneInfo("Europe/Budapest")
    t0 = dt.datetime.strptime(now_s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=ZoneInfo(tz)).astimezone(bud)
    jit = (int(hashlib.sha1(key.encode()).hexdigest(), 16) % 21) - 10
    used_days = {(u[:10], i) for u, i in used}
    for d in range(60):
        day = (t0 + dt.timedelta(days=d)).date()
        for i, hm in enumerate(HU_SLOTS):
            h, m = map(int, hm.split(":"))
            b = dt.datetime(day.year, day.month, day.day, h, m, tzinfo=bud) + dt.timedelta(minutes=jit)
            if b <= t0 + dt.timedelta(minutes=5) or (day.isoformat(), i) in used_days:
                continue
            used.append((day.isoformat(), i))
            return b.astimezone(ZoneInfo(tz)).strftime("%Y-%m-%dT%H:%M:%S")
    return now_s


def fogad_hu(items, save, out, tz):
    """"hu"."status" "erkezik" -> the Hungarian file on the release, ready to go with the approved English film"""
    import github
    n = 0
    for it in items:
        h = it.get("hu") or {}
        if h.get("status") != "erkezik":
            continue
        try:
            f = h["forras"]
            if not (re.fullmatch(r"[0-9a-f]{40}", f["commit"]) and re.fullmatch(r"[\w./-]+\.mp4", f["path"]) and ".." not in f["path"]):
                raise ValueError("hibás forrás")
            pathlib.Path(out).mkdir(exist_ok=True)
            mp4 = str(pathlib.Path(out) / f"{it['key']}-hu-v{h.get('version', 1)}.mp4")
            github.download(f"https://raw.githubusercontent.com/{github.repo()}/{f['commit']}/{f['path']}", mp4)
            if hashlib.sha256(pathlib.Path(mp4).read_bytes()).hexdigest() != f["sha256"]:
                os.unlink(mp4)
                raise ValueError("a fájl sérülten érkezett")
            h["video_url"] = github.upload_video(mp4, os.path.basename(mp4))
            h["status"] = "kesz"
            h.pop("hiba", None)
            n += 1
        except Exception as e:
            h["hiba"] = int(h.get("hiba") or 0) + 1
            print("magyar film nem érkezett meg:", it.get("key"), e)
            if h["hiba"] >= MAX_TRIES:
                h["status"] = "hibas"
        it["hu"] = h
        save(it)
    return n


def hu_text(it):
    h = it["hu"]
    tags = [t.lstrip("#") for t in (h.get("hashtags") or [])]
    q = (h.get("question") or "").strip()
    text = (h.get("description") or "").strip() + ("\n\n" + q if q else "") + "\n\n" + " ".join("#" + t for t in tags)
    return h.get("title") or it.get("title"), text.strip(), tags


def publish_hu(items, save, notify, now_s, tz, out):
    """post the Hungarian copies that are due (only after the English film was approved by the owner)"""
    if not os.environ.get(HU_TOKEN):
        return 0
    import github
    import youtube
    n = 0
    from zoneinfo import ZoneInfo
    bud = ZoneInfo("Europe/Budapest")
    def slot(w):                          # (Budapest day, slot index) of a set Hungarian time
        b = dt.datetime.strptime(w[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=ZoneInfo(tz)).astimezone(bud)
        return (b.date().isoformat(), 0 if b.hour < 16 else 1)
    used = [slot(i["hu"]["when"]) for i in items if (i.get("hu") or {}).get("when")]
    for it in sorted(items, key=lambda i: i.get("when") or ""):
        h = it.get("hu") or {}
        if h.get("status") != "kesz" or it.get("status") not in ("approved", "posted") or not it.get("when"):
            continue
        if h.get("varj"):                 # owner looks at the Hungarian version first (12-29), Claude clears it on his OK
            continue
        if not h.get("when"):
            h["when"] = hu_when(used, now_s, tz, it.get("key", ""))
            it["hu"] = h; save(it)
        if h["when"] > now_s:
            continue
        done, errs = h.setdefault("published", {}), h.setdefault("errors", {})
        mp4 = str(pathlib.Path(out) / f"{it['key']}-hu-v{h.get('version', 1)}.mp4")
        title = h.get("title") or it.get("title")
        for p in HU_PLATFORMS:
            if p in done or errs.get(p, {}).get("tries", 0) >= 3:
                continue
            try:
                if not os.path.exists(mp4):
                    pathlib.Path(out).mkdir(exist_ok=True)
                    github.download(h["video_url"], mp4)
                title, text, tags = hu_text(it)
                import kiadas
                done[p] = youtube.upload(kiadas.for_platform(mp4, "youtube"), title, text + " #shorts", tags,
                                         token_env=HU_TOKEN, lang="hu")
                errs.pop(p, None); n += 1
                notify(f"🇭🇺 Kint van magyarul: **{title}**\n- {p}: {done[p]}")
            except Exception as e:
                er = errs.setdefault(p, {"tries": 0}); er["tries"] += 1; er["last"] = str(e)[:300]
                if er["tries"] >= 3:
                    notify(f"⚠️ **{title}**: a magyar {p} feltöltés nem sikerült.\n\n`{er['last']}`")
        it["hu"] = h
        save(it)
    return n


# ---------------------------------------------------------------- which one goes better
FIELDS = (("tema3d", "Téma"), ("nyitas", "Nyitás"), ("helyszin", "Fő helyszín"), ("title_shape", "Címforma"))


def _med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 1) if xs else None


def build(measured, items, at=None):
    """measured = fejlodes.json "videos" (every posted video at 48 h), items = the queue files (theme, opening, place)"""
    by = {i.get("key"): i for i in items}
    new, old = [], []
    for m in measured:
        if m.get("format") != FORMAT:
            old.append(m)
            continue
        it = by.get(m["key"], {})
        import iromotor
        row = dict(m, **{k: it.get(k) for k, _ in FIELDS if it.get(k)})
        new.append(dict(row, tema3d=iromotor.theme(it) or row.get("tema3d")))      # one name per theme, old and new ones
    old = [m for m in old if m.get("v48") is not None][-OLD_WINDOW:]
    cmp_ = {k: dict(uj=_med([m.get(k) for m in new]), regi=_med([m.get(k) for m in old])) for k in ("v48", "stayed", "avg_pct")}
    ready = [m for m in new if m.get("v48") is not None]
    rank = sorted(ready, key=lambda m: -m["v48"])
    groups = {}
    for k, _ in FIELDS:
        g = {}
        for m in ready:
            if m.get(k):
                g.setdefault(m[k], []).append(m["v48"])
        groups[k] = sorted(([a, _med(b), len(b)] for a, b in g.items()), key=lambda x: -x[1])
    hu, en = [], []
    if len(ready) < MIN_FILMS:
        hu.append(f"Eddig {len(ready)} mért 3D film van. {MIN_FILMS} film után mondok ítéletet, addig minden film más témát és más nyitást próbál.")
        en.append(f"Only {len(ready)} measured 3D films: every next film tries ANOTHER theme and ANOTHER kind of opening (explore).")
    else:
        for k, name in FIELDS:
            g = [x for x in groups[k] if x[2] >= 2] or groups[k]
            if len(g) >= 2 and g[0][1] >= 1.3 * max(1, g[-1][1]):
                hu.append(f"{name}: legjobb a(z) {g[0][0]} ({g[0][1]:.0f} nézés 48 óra alatt), leggyengébb a(z) {g[-1][0]} ({g[-1][1]:.0f}).")
                en.append(f"{k}: make 2 of the next 3 films '{g[0][0]}' (median {g[0][1]:.0f} views at 48 h), rest '{g[-1][0]}' ({g[-1][1]:.0f}).")
        a, b = cmp_["v48"]["uj"], cmp_["v48"]["regi"]
        if a and b:
            hu.append(f"A 3D filmek {a / b:.1f}x annyi nézést hoznak 48 óra alatt, mint a régi kinézet ({a:.0f} a {b:.0f} helyett).")
        hu = hu or ["A 3D filmek között még nincs nagy különbség."]
    return dict(updated=(at or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%d %H:%M UTC"), min_films=MIN_FILMS, films=rank,
                waiting=[dict(title=m.get("title"), age_h=m.get("age_h")) for m in new if m.get("v48") is None],
                compare=cmp_, old_n=len(old), groups=groups, next_hu=hu, next_rules=en)


def report(d):
    val = lambda x, s="": "még nincs" if x is None else f"{x:.0f}{s}"
    L = ["# 3D filmek mérése", "", f"Frissítve: {d['updated']}. Minden videót 48 órásan mérünk, így egyforma az összehasonlítás.", "",
         "| | 3D filmek | régi kinézet (utolsó %d) |" % d["old_n"], "|---|---|---|"]
    for k, n, s in (("v48", "nézés 48 óra alatt", ""), ("stayed", "8 mp-nél még nézi", "%"), ("avg_pct", "átlagosan végignézve", "%")):
        L.append(f"| {n} | {val(d['compare'][k]['uj'], s)} | {val(d['compare'][k]['regi'], s)} |")
    L += ["", "## Mit csinál a következő film", ""] + [f"- {x}" for x in d["next_hu"]] + ["", "## 3D filmek sorrendben", ""]
    L += [f"{i + 1}. **{m['title']}**: {m['v48']} nézés 48 óra alatt, 8 mp-nél még nézi {val(m.get('stayed'), '%')}, végignézve {val(m.get('avg_pct'), '%')}"
          for i, m in enumerate(d["films"])] or ["Még nincs 24 óránál idősebb 3D film."]
    return "\n".join(L) + "\n"


def meres(measured=None, items=None):
    out = ROOT / "elemzes"
    if measured is None:
        measured = json.loads((out / "fejlodes.json").read_text(encoding="utf-8")).get("videos", [])
    if items is None:
        import elemzo
        items = elemzo.load_items()
    d = build(measured, items)
    (out / "meres3d.json").write_text(json.dumps(d, indent=1, ensure_ascii=False))
    (out / "3D-MERES.md").write_text(report(d), encoding="utf-8")
    print("3D mérés:", len(d["films"]), "film")
    return d


# ---------------------------------------------------------------- script check (the owner's own prompt, 2026-12-27)
MAX_S, PACE = 24.0, 2.8          # Grandpa's voice: words per second with pauses, measured on the first film (67 words in 24 s)
GREETING = re.compile(r"^(hi|hey|hello|welcome|today|let me|listen|kid,|did you|do you|have you|what if)\b", re.I)


def script_problems(v):
    e = []
    lines = v.get("lines") or []
    if not 6 <= len(lines) <= 8:
        e.append(f"6-8 lines, not {len(lines)}")
    for i, x in enumerate(lines):
        w = len(re.findall(r"[\w$%'’,.-]*\w[\w%'’-]*", x["say"]))
        if w > 10:
            e.append(f"line {i + 1}: {w} words, at most 10")
        for k in ("see", "opens"):
            if not x.get(k):
                e.append(f"line {i + 1}: \"{k}\" missing (what the viewer sees / which question opens)")
    words = sum(len(x["say"].split()) for x in lines)
    if words / PACE > MAX_S:
        e.append(f"{words} words are about {words / PACE:.0f} s, at most {MAX_S:.0f} s")
    if lines and (GREETING.search(lines[0]["say"]) or lines[0]["say"].rstrip().endswith("?")):
        e.append("line 1 must be one concrete, strange fact (no greeting, no question)")
    if not (v.get("tema3d") or v.get("tema")):
        e.append("\"tema\" missing")
    for k in ("title", "nyitas", "helyszin", "titles", "first_lines", "strongest", "description"):
        if not v.get(k):
            e.append(f"\"{k}\" missing")
    if re.search(r"\b(fuck|shit|damn|bitch|ass)\b", " ".join(x["say"] for x in lines[:2]), re.I):
        e.append("no swearing at the start")
    return e


def ellenoriz(paths):
    """the length rules here + the story engine's checks (attention, depth, trend, kit, money, stock); 0 = all good"""
    import iromotor
    bad = [(os.path.basename(p), x) for p in paths for x in script_problems(json.loads(pathlib.Path(p).read_text(encoding="utf-8")))]
    bad += iromotor.check(paths)
    for n, x in sorted(bad):
        print(n + ":", x)
    print("hibák:", len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "pipeline"))
    if sys.argv[1:2] == ["ellenoriz"]:
        sys.exit(ellenoriz(sys.argv[2:]))
    elif sys.argv[1:2] == ["meres"]:
        meres()
    else:
        print(__doc__)
