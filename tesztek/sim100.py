"""100 simulated producers use TimeGlass for 7-10 days each (fake clock, fake GitHub/YouTube/Meta with failures).
Each persona has its own settings and habits. After every run the invariants are checked.
usage: python sim100.py AUTOMATA_DIR [n_personas] [seed]"""
import contextlib, io, copy, datetime as dt, glob, importlib, json, os, pathlib, random, shutil, sys, traceback, types
from zoneinfo import ZoneInfo

SRC = pathlib.Path(sys.argv[1]).resolve()
N = int(sys.argv[2]) if len(sys.argv) > 2 else 100
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 1
WORK = pathlib.Path(os.environ.get("SIMDIR", "/dev/shm/timesand-sim"))
TZS = ["Europe/Budapest", "Europe/Budapest", "Europe/Budapest", "Europe/London", "America/New_York", "Asia/Tokyo", "Australia/Sydney"]
# owner 2026-12-03: only new-graphics scripts are produced; the stock may be empty, so the models are the fallback
BASE = [json.load(open(p)) for p in sorted((SRC / "forgatokonyvek").glob("*.json"))] or \
       [v if "script" in v else {"title": v["title"], "caption": "c", "hashtags": ["time"], "format": v.get("format"), "script": v}
        for v in (json.load(open(p)) for p in sorted((SRC / "forgatokonyvek" / "minta").glob("*.json")))]
# 2026-12-20: since 12-14 only film/rope (engine/anim) stories are produced (napi.NEW_FORMATS); the minta/ samples
# are all old-look formats and were moved to regi-grafika/ at once, so the sim never made a single video.
# Use the newest real film/rope stories of the queue as stock too (only the story fields, no status).
_KEEP = ("title", "caption", "hashtags", "format", "script", "long_script", "topic", "drop_at", "platform_text", "engine")
_NEW = []
for _p in sorted((SRC / "varolista").glob("20*.json"))[::-1]:
    try:
        _v = json.load(open(_p))
    except Exception:
        continue
    if (_v.get("format") in ("film", "rope")) and isinstance(_v.get("script"), dict) and not _v.get("long"):
        _NEW.append({k: _v[k] for k in _KEEP if k in _v})
    if len(_NEW) >= 8:
        break
BASE = BASE + _NEW

import requests  # patched below


class Resp:
    def __init__(s, code=200, j=None, headers=None, content=b""):
        s.status_code, s._j, s.headers, s.content = code, ({} if j is None else j), headers or {}, content
        s.text = json.dumps(s._j) if j is not None or not content else ""
    def json(s): return s._j
    def raise_for_status(s):
        if s.status_code >= 400: raise requests.HTTPError(f"{s.status_code}")


class World:
    """Fake internet for one persona."""
    def __init__(w, rnd, fail):
        w.rnd, w.fail = rnd, fail
        w.assets = {}      # name -> {id, created_at, bytes}
        w.comments = []    # (sim time, text)
        w.posts = []       # (platform, title, sim time)
        w.nid = 100
        w.clock = None
        w.pending_ig = {}
        w.issue = None

    def maybe_fail(w, what):
        if w.rnd.random() < w.fail.get(what, 0):
            if w.rnd.random() < 0.5:
                raise requests.ConnectionError(f"simulated network error at {what}")
            return Resp(500 if w.rnd.random() < 0.7 else 429, {"error": f"simulated {what}"})
        return None

    def route(w, method, url, **kw):
        short = url.split("?")[0]
        utc = w.clock.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        # ---- GitHub
        if "api.github.com" in url or "uploads.github.com" in url:
            f = w.maybe_fail("github")
            if f: return f
            if short.endswith("/releases/tags/videok"):
                return Resp(200, {"id": 1, "upload_url": "https://uploads.github.com/repos/x/releases/1/assets{?name}",
                                  "assets": [dict(id=a["id"], name=n, created_at=a["created_at"]) for n, a in list(w.assets.items())[:30]]})
            if short.endswith("/releases/1/assets") and method == "GET":
                al = [dict(id=a["id"], name=n, created_at=a["created_at"]) for n, a in w.assets.items()]
                p = kw.get("params", {}).get("page", 1); pp = kw.get("params", {}).get("per_page", 30)
                return Resp(200, al[(p - 1) * pp: p * pp])
            if "/releases/assets/" in short and method == "DELETE":
                aid = int(short.rsplit("/", 1)[1])
                for n, a in list(w.assets.items()):
                    if a["id"] == aid: del w.assets[n]
                return Resp(204, None)
            if "uploads.github.com" in url:
                n = kw["params"]["name"]
                if n in w.assets: return Resp(422, {"message": "already_exists"})
                data = kw["data"].read() if hasattr(kw["data"], "read") else kw["data"]
                w.nid += 1; w.assets[n] = {"id": w.nid, "created_at": utc, "bytes": data}
                return Resp(201, {"id": w.nid, "name": n, "browser_download_url": f"https://github.com/x/releases/download/videok/{n}"})
            if short.endswith("/issues") and method == "GET":
                return Resp(200, [w.issue] if w.issue else [])
            if short.endswith("/issues") and method == "POST":
                w.issue = {"number": 1, "title": kw["json"]["title"]}; return Resp(201, w.issue)
            if short.endswith("/comments"):
                w.comments.append((w.clock, kw["json"]["body"])); return Resp(201, {"id": 1})
            return Resp(404, {"message": "Not Found " + short})
        if "/releases/download/videok/" in url:
            f = w.maybe_fail("download")
            if f: return f
            n = short.rsplit("/", 1)[1]
            return Resp(200, content=w.assets[n]["bytes"]) if n in w.assets else Resp(404, {"message": "gone"})
        # ---- YouTube
        if "oauth2.googleapis.com" in url:
            return w.maybe_fail("youtube") or Resp(200, {"access_token": "AT"})
        if "upload/youtube" in url:
            return w.maybe_fail("youtube") or Resp(200, headers={"Location": "https://up.example/yt"})
        if "up.example/yt" in url:
            f = w.maybe_fail("youtube")
            if f: return f
            w.posts.append(("youtube", w.cur_title(), w.clock)); return Resp(200, {"id": f"YT{len(w.posts)}"})
        # ---- Meta
        if short.endswith("/IG1/media"):
            f = w.maybe_fail("instagram")
            if f: return f
            w.nid += 1; return Resp(200, {"id": f"C{w.nid}", "uri": f"https://rupload.facebook.com/ig-api-upload/v25.0/C{w.nid}"})
        if "rupload.facebook.com" in url:
            return w.maybe_fail("meta_upload") or Resp(200, {"success": True})
        if "graph.facebook.com" in url and method == "GET" and "/C" in short:
            return Resp(200, {"status_code": "FINISHED" if w.rnd.random() < 0.8 else "IN_PROGRESS"})
        if short.endswith("media_publish"):
            f = w.maybe_fail("instagram")
            if f: return f
            w.posts.append(("instagram", w.cur_title(), w.clock)); return Resp(200, {"id": f"IGM{len(w.posts)}"})
        if "graph.facebook.com" in url and method == "GET":
            return Resp(200, {"permalink": "https://www.instagram.com/reel/x/"})
        if short.endswith("/P1/video_reels"):
            f = w.maybe_fail("facebook")
            if f: return f
            if (kw.get("json") or {}).get("upload_phase") == "start":
                w.nid += 1; return Resp(200, {"video_id": f"V{w.nid}", "upload_url": f"https://rupload.facebook.com/video-upload/v25.0/V{w.nid}"})
            w.posts.append(("facebook", w.cur_title(), w.clock)); return Resp(200, {"success": True})
        return Resp(404, {"error": url})

    def cur_title(w):
        return CURRENT.get("title")


CURRENT = {}
W = None
for m in ("get", "post", "put", "delete"):
    setattr(requests, m, (lambda mm: lambda url, **kw: W.route(mm.upper(), url, **kw))(m))


def load(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def save(p, o):
    pathlib.Path(p).write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")


class Persona:
    def __init__(s, i):
        s.i = i
        s.rnd = random.Random(SEED * 1000 + i)
        r = s.rnd
        s.tz = r.choice(TZS)
        n = r.choice([1, 2, 3, 3, 3, 4, 5, 6])
        slots = sorted({f"{r.randint(6, 22):02d}:{r.choice(['00', '15', '30', '45'])}" for _ in range(r.randint(1, 6))})
        if r.random() < 0.1: slots = sorted(set(slots + ["02:30"]))  # inside the spring DST gap in Europe
        s.cfg = {"app_name": "TimeGlass Studio", "channel_name": "Grandpa Knows", "videos_per_day": n, "post_times": slots,
                 "auto_approve": r.random() < 0.2, "voice": r.random() < 0.8, "timezone": s.tz, "claude_runs": "x"}
        s.platform_keys = r.choice([{}, {"yt"}, {"yt", "meta"}, {"yt", "meta"}, {"yt", "meta"}, {"meta"}])
        s.fail = {k: r.choice([0, 0, 0.02, 0.05, 0.15, 0.4]) for k in ("github", "download", "youtube", "instagram", "facebook", "meta_upload")}
        s.render_fail = r.choice([0, 0, 0, 0.05, 0.2])
        s.habit = r.choice(["eager", "eager", "slow", "picky", "editor", "absent", "chaos"])
        s.stock = r.choice([0, 3, 9, 9, 21, 30])
        s.broken = r.random() < 0.3
        s.claude = r.random() < 0.9          # the scheduled Claude task runs
        s.dispatch = r.random() < 0.7        # PAT has Actions permission
        s.days = r.randint(7, 10)
        y = r.choice([2026, 2027])
        s.start = dt.datetime(y, 1, 1, 0, 0, tzinfo=ZoneInfo("UTC")) + dt.timedelta(days=r.randint(0, 364), minutes=r.choice([0, 7, 33]))
        if r.random() < 0.25:  # DST change weeks
            s.start = r.choice([dt.datetime(2027, 3, 25, tzinfo=ZoneInfo("UTC")), dt.datetime(2026, 10, 21, tzinfo=ZoneInfo("UTC")),
                                dt.datetime(2027, 4, 1, tzinfo=ZoneInfo("UTC")), dt.datetime(2026, 3, 5, tzinfo=ZoneInfo("UTC"))])

    def describe(s):
        return (f"#{s.i:03d} {s.habit:6s} tz={s.tz:16s} n={s.cfg['videos_per_day']} slots={','.join(s.cfg['post_times'])} "
                f"auto={s.cfg['auto_approve']} keys={sorted(s.platform_keys)} stock={s.stock} claude={s.claude} start={s.start.date()}")


def run(p: Persona):
    global W
    if WORK.exists(): shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    for d in ("pipeline", "engine", "tortenetek"):
        shutil.copytree(SRC / d, WORK / d, ignore=shutil.ignore_patterns("examples", "__pycache__"))
    (WORK / "varolista").mkdir(); (WORK / "forgatokonyvek").mkdir()
    save(WORK / "tortenetek" / "elozmenyek.json", [])
    save(WORK / "config.json", p.cfg)
    r = p.rnd
    counter = [0]
    issued = {}  # title -> source file

    def new_story(broken=False):
        counter[0] += 1
        v = copy.deepcopy(r.choice(BASE)); v["title"] = f"P{p.i}-story-{counter[0]}"
        if "long_title" in v: v["long_title"] = v["title"] + "-long"
        if broken:
            kind = r.choice(["noscript", "badscene", "garbage"])
            if kind == "noscript": v.pop("script")
            elif kind == "badscene":
                sc = v["script"]
                key = "scenes" if sc.get("scenes") else "shots" if sc.get("shots") else None
                if key: sc[key][0]["type"] = "nonsense"
                else: sc["scenes"] = [{"type": "nonsense"}]
            else:
                name = f"20000101-{counter[0]:04d}-garbage.json"; (WORK / "forgatokonyvek" / name).write_text("{not json"); return
        name = (W.clock.strftime("%Y%m%d-%H%M") if W and W.clock else "20000101-0000") + f"-{counter[0]:03d}-s.json"
        save(WORK / "forgatokonyvek" / name, v)
        if not broken: issued[v["title"]] = name

    W = World(r, p.fail)
    W.clock = p.start.astimezone(ZoneInfo(p.tz))
    for _ in range(p.stock): new_story(p.broken and r.random() < 0.15)

    env = {"GITHUB_REPOSITORY": "timeglass2026-ops/timesand", "GITHUB_TOKEN": "T"}
    if "yt" in p.platform_keys: env.update(YT_CLIENT_ID="c", YT_CLIENT_SECRET="s", YT_REFRESH_TOKEN="r")
    if "meta" in p.platform_keys: env.update(META_PAGE_TOKEN="pt", FB_PAGE_ID="P1", IG_USER_ID="IG1")
    for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN", "META_PAGE_TOKEN", "FB_PAGE_ID", "IG_USER_ID", "ANTHROPIC_API_KEY", "ELEVENLABS_API_KEY", "GITHUB_OUTPUT"):
        os.environ.pop(k, None)
    os.environ.update(env)
    sys.path[:] = [str(WORK / "pipeline"), str(WORK / "engine")] + [x for x in sys.path if "timesand-sim" not in x]
    for m in ("napi", "github", "posztolo", "youtube", "meta", "hang", "grandpa_engine", "cine", "front_grandpa", "grandpa_voice", "whatif"):
        sys.modules.pop(m, None)
    for m in [m for m in sys.modules if m == "anim" or m.startswith("anim.")]:
        sys.modules.pop(m, None)
    import grandpa_engine as ge, hang, github, meta
    meta.time = types.SimpleNamespace(sleep=lambda s: None); github.time = types.SimpleNamespace(sleep=lambda s: None)

    def fake_render(script, out, scene_audio=None, seed=0, fps=30):
        if r.random() < p.render_fail: raise RuntimeError("simulated render crash")
        pathlib.Path(out).write_bytes(b"MP4" + os.urandom(8)); return {"duration": 33.3}
    ge.render = fake_render
    import whatif                       # 2026-12-11: What if Short + long 16:9 video (own renderer)

    def fake_whatif(script, out, long=True, fps=30, cache=None, voice=True):
        if r.random() < p.render_fail: raise RuntimeError("simulated render crash")
        pathlib.Path(out).write_bytes(b"MP4" + os.urandom(8))
        return {"duration": 380.0 if long else 52.0, "scenes": 3, "timeline": [{"i": 0, "start": 0.0, "dur": 1.0, "say": ""}]}
    whatif.render = fake_whatif
    whatif.thumbnail = lambda script, out: pathlib.Path(out).write_bytes(b"PNG")
    hang.speak_scenes = lambda narr, folder, key: [None] * len(narr)
    from anim import film as anim_film   # 2026-12-14: films (engine/anim) are stubbed too, a real render takes minutes

    def fake_film(spec, out, voice=True, cache=None, **k):
        if r.random() < p.render_fail: raise RuntimeError("simulated render crash")
        pathlib.Path(out).write_bytes(b"MP4" + os.urandom(8))
        long = spec.get("aspect") == "16:9"
        return {"duration": 300.0 if long else 40.0, "timeline": [{"dur": 2.0}, {"dur": 3.0}], "turn_time": 20.0}
    anim_film.render = fake_film

    class FakeDT(dt.datetime):
        @classmethod
        def now(cls, tz=None): return W.clock.astimezone(tz) if tz else W.clock.replace(tzinfo=None)
    github.dt = types.SimpleNamespace(datetime=FakeDT, timezone=dt.timezone, timedelta=dt.timedelta)

    problems, log = [], []
    approved_by_user = {}  # key -> sim time of approval click (or auto)
    rejected = set()
    crashes = []

    def fresh_napi():
        sys.modules.pop("napi", None)
        import napi
        napi.now = lambda: W.clock.astimezone(ZoneInfo(napi.TZ))
        orig_publish = sys.modules.get("posztolo") or importlib.import_module("posztolo")
        if not getattr(orig_publish, "_wrapped", False):
            pub = orig_publish.publish
            def wrapped(it, mp4, platform):
                CURRENT["title"] = it["title"]; CURRENT["key"] = it["key"]
                if it["key"] in rejected: problems.append(f"publishing a rejected video {it['key']}")
                if not p.cfg["auto_approve"] and it["key"] not in approved_by_user:
                    problems.append(f"publishing {it['key']} that the user never approved")
                return pub(it, mp4, platform)
            orig_publish.publish = wrapped; orig_publish._wrapped = True
        return napi

    def wf(cmd):
        """one workflow run = one fresh process"""
        napi = fresh_napi()
        try:
          with contextlib.redirect_stdout(io.StringIO()):
            {"gyart": napi.gyart, "feldolgoz": napi.feldolgoz, "modosit": napi.modosit}[cmd]()
        except Exception as e:
            crashes.append(f"{cmd} @ {W.clock}: {type(e).__name__}: {e}\n" + traceback.format_exc(limit=4))
        return napi

    def items():
        return [load(x) for x in sorted(glob.glob(str(WORK / "varolista" / "20*.json")))]

    def click(it, change):
        path = WORK / "varolista" / f"{it['key']}.json"
        d = load(path)
        n = change(d)
        if not n: return False
        n["updated"] = W.clock.astimezone(ZoneInfo(p.tz)).strftime("%Y-%m-%dT%H:%M:%S")
        save(path, n)
        if p.dispatch:
            wf("feldolgoz"); after_feldolgoz()
        return True

    def after_feldolgoz():
        if any(i.get("status") == "rerender" for i in items()):
            wf("modosit")

    def user_turn():
        h = p.habit
        if h == "absent" and r.random() < 0.9: return
        act_p = {"eager": 0.8, "slow": 0.15, "picky": 0.5, "editor": 0.5, "absent": 0.3, "chaos": 0.6}[h]
        for it in items():
            if r.random() > act_p: continue
            st = it.get("status")
            if st == "pending":
                roll = r.random()
                choice = {"eager": [0.9, 0.95], "slow": [0.8, 0.9], "picky": [0.5, 0.8], "editor": [0.4, 0.55],
                          "absent": [0.8, 0.9], "chaos": [0.35, 0.6]}[h]
                if roll < choice[0]:
                    if click(it, lambda d: dict(d, status="ok_req") if d["status"] == "pending" else None):
                        approved_by_user[it["key"]] = W.clock
                elif roll < choice[1]:
                    if click(it, lambda d: dict(d, status="rejected") if d["status"] == "pending" else None):
                        rejected.add(it["key"])
                else:
                    fb = r.choice(["legyen boldogabb a vége", "rövidebb legyen", "más zene", "😀 emoji \"idézőjel\" és\nújsor"])
                    click(it, lambda d: dict(d, status="revise", feedback=fb) if d["status"] == "pending" else None)
            elif st in ("approved", "rejected", "revise") and (h == "chaos" and r.random() < 0.3 or r.random() < 0.03):
                def undo(d):
                    if d["status"] not in ("approved", "rejected", "revise"): return None
                    n = dict(d, status="pending"); n.pop("when", None); n.pop("feedback", None); return n
                if click(it, undo):
                    approved_by_user.pop(it["key"], None); rejected.discard(it["key"])
        if h == "chaos" and r.random() < 0.05:  # settings change
            p.cfg["post_times"] = sorted({f"{r.randint(0, 23):02d}:{r.choice(['00', '30'])}" for _ in range(r.randint(1, 6))})
            p.cfg["videos_per_day"] = r.randint(1, 6)
            save(WORK / "config.json", p.cfg)
        if h in ("chaos", "eager") and r.random() < 0.01:  # ▶ Gyártás button
            wf("gyart")

    def claude_task():
        for it in items():
            if it.get("status") == "revise":
                it["status"] = "rerender"; it["caption"] = it["caption"] + " (revised)"
                save(WORK / "varolista" / f"{it['key']}.json", it)
        while len(list((WORK / "forgatokonyvek").glob("*.json"))) < 21:
            new_story(p.broken and r.random() < 0.05)

    end = W.clock + dt.timedelta(days=p.days)
    tick = dt.timedelta(minutes=10)
    while W.clock < end:
        utc = W.clock.astimezone(dt.timezone.utc)
        loc = W.clock.astimezone(ZoneInfo("Europe/Budapest"))
        if utc.hour == 4 and utc.minute < 10:
            wf("gyart")
        if p.claude and loc.hour in (3, 15) and 40 <= loc.minute < 50:
            claude_task()
        if r.random() < 0.85:  # GitHub sometimes skips a scheduled run
            wf("feldolgoz"); after_feldolgoz()
        lh = W.clock.astimezone(ZoneInfo(p.tz)).hour
        if 7 <= lh <= 23 and r.random() < 0.08:
            user_turn()
        check(p, W, items(), approved_by_user, rejected, problems, issued, final=False)
        W.clock = (W.clock + tick + dt.timedelta(seconds=r.randint(0, 240))).astimezone(ZoneInfo(p.tz))
    # let pending publications finish: 2 more days of background runs, failures off
    W.fail = {}
    for _ in range(2 * 144):
        W.clock += tick
        wf("feldolgoz"); after_feldolgoz()   # the final check must follow a run, not a clock step (else a slot due in the last 10 min looks 'never posted')
    check(p, W, items(), approved_by_user, rejected, problems, issued, final=True)
    return problems, crashes


def check(p, W, its, approved_by_user, rejected, problems, issued, final):
    seen = {}
    for it in its:
        st = it.get("status")
        if st in ("approved", "posted"):
            w = it.get("when")
            if not w: problems.append(f"{it['key']} {st} without time")
            elif w in seen: problems.append(f"double booking {w}: {seen[w]} and {it['key']}")
            else: seen[w] = it["key"]
        if st not in ("new", "pending", "ok_req", "approved", "posted", "rejected", "revise", "rerender", "archived"):
            problems.append(f"{it['key']} unknown status {st}")
        if st == "new": problems.append(f"{it['key']} stuck in 'new'")
        if st in ("pending", "ok_req", "approved", "revise", "rerender"):
            name = f"{it['key']}-v{it['version']}.mp4"
            if name not in W.assets and st != "rerender":
                problems.append(f"{it['key']} ({st}) lost its video file {name}")
    # duplicates per platform
    cnt = {}
    for plat, title, t in W.posts:
        cnt[(plat, title)] = cnt.get((plat, title), 0) + 1
    for k, c in cnt.items():
        if c > 1: problems.append(f"posted {c}x: {k}")
    if final:
        import posztolo
        en = posztolo.enabled()
        nowl = W.clock.astimezone(ZoneInfo(p.tz)).strftime("%Y-%m-%dT%H:%M:%S")
        for it in its:
            if it.get("status") == "approved" and it.get("when", "9") < nowl:
                problems.append(f"{it['key']} approved for {it['when']} but never posted (errors={it.get('errors')})")
            if it.get("status") == "posted":
                for pl in ([x for x in en if x == "youtube"] if it.get("long") else en):   # long 16:9 = YouTube only
                    if pl not in it.get("published", {}) and it.get("errors", {}).get(pl, {}).get("tries", 0) < 3:
                        problems.append(f"{it['key']} posted but {pl} missing")
            if it.get("status") == "ok_req" and not str(it.get("note", "")).startswith("Nincs szabad időpont"):
                problems.append(f"{it['key']} still ok_req at the end")
        # posted only after its time
        for it in its:
            if it.get("status") == "posted" and it.get("posted_at", "") < it.get("when", ""):
                problems.append(f"{it['key']} posted at {it['posted_at']} before its slot {it['when']}")
        # no story lost: every issued story is in the stock, in hibas/ or became a video
        titles = {it["title"] for it in its}
        stock = set()
        for x in glob.glob(str(WORK / "forgatokonyvek" / "*.json")) + glob.glob(str(WORK / "forgatokonyvek" / "*" / "*.json")):
            try: stock.add(load(x).get("title"))
            except Exception: pass
        for t in issued:
            if t not in titles and t not in stock:
                problems.append(f"story lost: {t}")
        # one title -> one video
        tt = [it["title"] for it in its]
        for t in set(tt):
            if tt.count(t) > 1: problems.append(f"story used twice: {t}")
        # index consistent
        ix = load(WORK / "varolista" / "_index.json")
        ixs = {v["key"]: v["status"] for v in ix["videos"]}
        for it in its:
            if it["key"] in ixs and ixs[it["key"]] != it["status"]:
                problems.append(f"index says {it['key']}={ixs[it['key']]} but file says {it['status']}")
        per_day = {}
        for t, _ in W.comments:
            per_day[t.date()] = per_day.get(t.date(), 0) + 1
        if per_day and max(per_day.values()) > 25:
            problems.append(f"notification spam: {max(per_day.values())} in one day")


if __name__ == "__main__":
    res = []
    START = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    for i in range(START, N):
        p = Persona(i)
        probs, crashes = run(p)
        uniq = sorted(set(probs))
        posts = len(W.posts); vids = len(glob.glob(str(WORK / "varolista" / "20*.json")))
        status = "OK " if not uniq and not crashes else "BAJ"
        print(f"{status} {p.describe()} videos={vids} posts={posts} notes={len(W.comments)}", flush=True)
        for u in uniq[:6]: print("     -", u)
        for c in crashes[:2]: print("     CRASH", c)
        res.append((p, uniq, crashes))
    bad = [x for x in res if x[1] or x[2]]
    print(f"\n{len(res) - len(bad)}/{len(res)} persona OK")
