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
