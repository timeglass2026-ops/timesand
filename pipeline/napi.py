"""Grandpa Says - 0 Ft daily pipeline, controlled from the dashboard (docs/index.html on GitHub Pages).

  python pipeline/napi.py gyart      # daily: take the next scripts from forgatokonyvek/, voice, render, store, wait for approval
  python pipeline/napi.py feldolgoz  # every ~10 min (and right after a dashboard click): book approved videos,
                                     # publish the ones whose time has come
  python pipeline/napi.py modosit    # render the rewritten videos (status "rerender") again
  python pipeline/napi.py lejatszo   # make the missing phone-playable copies for the dashboard
  python pipeline/napi.py proba      # test run: example scripts, nothing stored

Video states (varolista/<key>.json, the dashboard changes them):
  pending -> ok_req (✅) -> approved (time booked) -> posted
  pending -> rejected (❌)      pending -> revise (✏️ + feedback) -> rerender (Claude task) -> pending (new version)
  approved -> pending (↩ undo on the dashboard)

Scripts are written by a scheduled Claude task (subscription, see CLAUDE_FELADAT.md) into forgatokonyvek/,
and change requests are rewritten by the same task. If ANTHROPIC_API_KEY is set, the paid API is used instead.
Settings: config.json (edited on the dashboard), then env vars.
"""
import datetime as dt, glob, json, os, pathlib, random, re, sys, time
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
sys.path.insert(0, str(ROOT / "pipeline"))
OUT = ROOT / "out"
QUEUE = ROOT / "varolista"
HISTORY = ROOT / "tortenetek" / "elozmenyek.json"
SCRIPTS = ROOT / "forgatokonyvek"
API = bool(os.environ.get("ANTHROPIC_API_KEY"))
ON_GITHUB = bool(os.environ.get("GITHUB_REPOSITORY") and os.environ.get("GITHUB_TOKEN"))


def load_json(p, default):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


CFG = load_json(ROOT / "config.json", {})
TZ = CFG.get("timezone") or os.environ.get("TIMEZONE", "Europe/Budapest")
SLOTS = CFG.get("post_times") or [s.strip() for s in os.environ.get("POST_TIMES", "08:00,13:00,19:30").split(",") if s.strip()]
COUNT = int(CFG.get("videos_per_day") or os.environ.get("VIDEOS_PER_DAY", len(SLOTS)))
AUTO = bool(CFG.get("auto_approve", os.environ.get("AUTO_APPROVE", "").lower() in ("1", "true", "igen", "yes")))
VOICE = bool(CFG.get("voice", os.environ.get("VOICE", "on").lower() not in ("off", "false", "nem", "no")))
CLAUDE_RUNS = CFG.get("claude_runs") or os.environ.get("CLAUDE_RUNS", "reggel 4 és délután 4 körül")


# ---------------------------------------------------------------- state
def save_json(p, obj):
    p = pathlib.Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def items():
    return [load_json(p, {}) for p in sorted(glob.glob(str(QUEUE / "20*.json")))]


def save_item(it):
    it["updated"] = now().strftime("%Y-%m-%dT%H:%M:%S")
    save_json(QUEUE / f"{it['key']}.json", it)


def now():
    return dt.datetime.now(ZoneInfo(TZ))


def add_history(title):
    h = load_json(HISTORY, [])
    if any(x.get("title") == title for x in h):  # a new version of the same story is not a new title
        return
    h.append({"date": now().date().isoformat(), "title": title})
    save_json(HISTORY, h)


def notify(text):
    print("ÉRTESÍTÉS:", text)
    if ON_GITHUB:
        import github
        github.notify(text)


INDEX_FIELDS = ("key", "status", "title", "caption", "hashtags", "version", "video_url", "video_sha", "save_sha", "when", "published", "errors",
                "feedback", "last_feedback", "note", "format", "created", "updated", "posted_at", "duration", "platform_text", "drop_at", "long", "thumb_url", "hu",
                "keep_slot")   # the studio shows a re-made video at the posting time it keeps


def write_status():
    """One summary file the dashboard reads in a single request (it writes the per-video files itself)."""
    from posztolo import enabled
    limit = (now() - dt.timedelta(days=45)).date().isoformat()
    vids = [{k: i[k] for k in INDEX_FIELDS if k in i} for i in items() if i.get("key", "") >= limit]
    stock = SCRIPTS / "3d" if CFG.get("only_3d") else SCRIPTS       # stories waiting to be made
    new = {"stock": len(list(stock.glob("*.json"))), "checked": now().strftime("%Y-%m-%dT%H:%M:%S"),
           "platforms": enabled(), "videos": vids}
    old = load_json(QUEUE / "_index.json", {})
    same = {k: v for k, v in old.items() if k != "checked"} == {k: v for k, v in new.items() if k != "checked"}
    if same and old.get("checked", "") > (now() - dt.timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%S"):
        return  # nothing changed and fresh enough (the studio shows this time as "Háttérfutás: … perce", 6 hours looked like a stall)
    save_json(QUEUE / "_index.json", new)


# ---------------------------------------------------------------- making a video
def make_video(v: dict, name: str, test=False) -> str:
    import grandpa_engine as ge
    OUT.mkdir(exist_ok=True)
    import ismetles
    # owner 2026-12-11: every video opens with Grandpa's bleeped swear line; never one of the last 8 (engine/nyito.py)
    ismetles.rotate_opener(v["script"], [i.get("script", {}) for i in sorted(items(), key=lambda i: i.get("created", ""))
                                         if i.get("status") != "rejected"][-8:], name)
    if v.get("long_script") and isinstance(v["script"].get("opener"), dict):
        v["long_script"].setdefault("opener", v["script"]["opener"])
    if fmt_of(v) in ("film", "rope"):       # owner 2026-12-14: pro animation toolkit; ROPE = Grandpa's own climb with gold threads, same engine (engine/anim): acting characters, camera, edit
        from anim import film as anim_film
        import subprocess
        mp4 = str(OUT / f"{name}.mp4")
        spec = v["long_script"] if v.get("long") and v.get("long_script") else v["script"]   # owner 2026-12-14: long 16:9 film too
        info = anim_film.render(spec, mp4, voice=(not test and VOICE), cache=str(OUT / f"{name}-hang"))
        if v.get("long"):                          # YouTube long video: a still from shot 2 (the What if question) as thumbnail
            v["_thumb"] = str(OUT / f"{name}-thumb.png")
            at = info["timeline"][0]["dur"] + min(2.0, info["timeline"][1]["dur"] * 0.7) if len(info["timeline"]) > 1 else 2.0
            try:
                if spec.get("thumb"):              # owner 2026-12-15: clickbait thumbnail (engine/filmthumb.py)
                    import filmthumb
                    filmthumb.make(spec, v["_thumb"])
                else:
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "%.2f" % at, "-i", mp4, "-frames:v", "1",
                                    v["_thumb"]], check=True, timeout=120)
            except Exception as e:
                print("bélyegkép hiba:", e); v.pop("_thumb", None)
        v["duration"] = round(info["duration"], 1)
        acc = 0.0; tl = []
        for i, x in enumerate(info["timeline"]):
            tl.append(dict(x, i=i, start=round(acc, 2), end=round(acc + x["dur"], 2))); acc += x["dur"]
        v["timeline"] = tl
        if info.get("turn_time") is not None:      # the story's turn: TikTok drop sync (owner 2026-12-14)
            v["turn_time"] = info["turn_time"]
            v["drop_at"] = info["turn_time"]       # same field as ROPE: studio toast + TikTok sound hint
        if not v.get("long"):                      # dailies (owner 2026-12-21: the crew): light, motion, cuts, sound measured
            try:
                import csapat
                v["muszter"] = csapat.muszter(mp4, tl)
                print("muszter:", v["muszter"]["jelentes"] or "rendben")
            except Exception as e:                 # a failed measurement never stops a video
                v.pop("muszter", None); print("muszter kihagyva:", e)
        return mp4
    if fmt_of(v) == "whatif":     # owner 2026-12-11: WHAT IF format (engine/whatif.py); the studio gets the 9:16 Short
        import whatif
        mp4 = str(OUT / f"{name}.mp4")
        long = bool(v.get("long"))
        info = whatif.render(v["script"], mp4, long=long, voice=(not test and VOICE), cache=str(OUT / f"{name}-hang"))
        if long:                                   # YouTube long video: our own thumbnail goes with it
            v["_thumb"] = str(OUT / f"{name}-thumb.png")
            whatif.thumbnail(v["script"], v["_thumb"])
        v["duration"] = info["duration"]
        v["timeline"] = [dict(x, end=round(x["start"] + x["dur"], 2)) for x in info["timeline"]]
        return mp4
    import ismetles
    recent = [i.get("script", {}) for i in sorted(items(), key=lambda i: i.get("created", "")) if i.get("status") != "rejected"][-5:]
    ismetles.rotate_closer(v["script"], recent, name)   # anti-repetition: never the same closing line as the last 5
    ismetles.rotate_host_line(v["script"], recent, name)
    ge.validate(v["script"])  # before spending time on the voice
    audio = None
    op_audio = None
    if not test and VOICE:
        from hang import speak_scenes, speak_opener
        audio = speak_scenes([s.get("narration", "") for s in v["script"]["scenes"]], str(OUT), name)
        op_audio = speak_opener(v["script"].get("opener"), str(OUT), name)
    mp4 = str(OUT / f"{name}.mp4")
    info = ge.render(v["script"], mp4, scene_audio=audio, seed=random.randint(0, 10**6), opener_audio=op_audio)
    v["duration"] = round(info.get("duration", 0), 1)
    if info.get("look"):        # owner 2026-12-10: every video its own sky/places/house/transitions -> remember it
        v["look"] = info["look"]
        if not test:
            import valtozat
            valtozat.remember(info["look"], name)
    v["zone_hits"] = info.get("zone_hits", [])   # text under the platform buttons (should stay empty)
    if info.get("timeline"):                     # for the analyzer: which second shows which scene
        acc = 0.0; tl = []
        for i, x in enumerate(info["timeline"]):
            tl.append(dict(x, i=i, start=round(acc, 2), end=round(acc + x["dur"], 2))); acc += x["dur"]
        v["timeline"] = tl
    return mp4


def key_taken(key, fresh=False):
    """True if varolista/<key>.json exists here or (on GitHub) on the remote main branch.
    Without this, a run that started before a merge could reuse a key the merge just added, and the
    `git pull --rebase -X theirs` save step would overwrite that item and its video (2026-12-01-3)."""
    if (QUEUE / f"{key}.json").exists():
        return True
    if not ON_GITHUB:
        return False
    import subprocess
    try:
        if fresh or not getattr(key_taken, "fetched", False):
            branch = os.environ.get("GITHUB_REF_NAME") or "main"
            subprocess.run(["git", "fetch", "-q", "--depth=1", "origin", branch], cwd=ROOT, timeout=60, check=True, capture_output=True)
            key_taken.fetched = True
        return subprocess.run(["git", "cat-file", "-e", f"FETCH_HEAD:varolista/{key}.json"], cwd=ROOT, capture_output=True).returncode == 0
    except Exception as e:
        print("távoli kulcs-ellenőrzés kihagyva:", e)
        return False


def offer_long(v, key):
    """owner 2026-12-11 ("the long one goes to the studio too"): the 16:9 What if video as its own studio item,
    posted to YouTube as a normal (not Shorts) video with our thumbnail."""
    lv = json.loads(json.dumps(v)); lv["long"] = True
    lv["title"] = v.get("long_title") or (v["title"] + " (Full Story)")   # the Short keeps the short title
    try:
        mp4 = make_video(lv, f"{key}-v1")
        it = dict(lv, key=key, version=1, status="new", created=now().strftime("%Y-%m-%dT%H:%M:%S"))
        thumb = it.pop("_thumb", None)
        if thumb and ON_GITHUB and os.path.exists(thumb):
            import github
            it["thumb_url"] = github.upload_video(thumb, f"{key}-v1-thumb.png", "image/png")
        offer(it, mp4)
        print("kész (hosszú):", key, it["title"], mp4)
    except Exception as e:
        print("hosszú videó hiba:", key, e)
        (QUEUE / f"{key}.json").unlink(missing_ok=True)
        notify(f"⚠️ A hosszú What if videó nem készült el: **{v.get('title')}**\n\n`{str(e)[:300]}`")


def offer(it, mp4):
    """Store the video and put it on the dashboard for approval (or book it right away with auto-approve)."""
    name = f"{it['key']}-v{it['version']}.mp4"
    if ON_GITHUB:
        import github
        it["video_url"] = github.upload_video(mp4, name)
        add_player_copy(it, mp4)
    else:
        it["video_url"] = mp4  # local test
    it["status"] = "pending"
    it.pop("when", None)
    try:                                   # owner 2026-12-01: caption in the shape each platform likes (TikTok/Facebook copy)
        import platformok
        it["platform_text"] = platformok.all_texts(it)
    except Exception as e:
        print("platform-szöveg kihagyva:", e)
    save_item(it)
    if AUTO:
        approve(it)


PLAYER_MAX = 25 * 1024 * 1024  # the GitHub blob API refuses bigger files (422 "input too large", ~40 MB videos 2026-12-02)


def player_file(mp4):
    """Small phone-friendly copy for the dashboard player (720p H.264, faststart). The posted video stays full quality.
    Since 2026-12-02 the richer graphics made videos ~45 MB: too big to store for the player, so phones had nothing to play."""
    import posztolo
    if os.path.getsize(mp4) <= PLAYER_MAX:
        return posztolo.platform_copy(mp4, "studio")     # only the full-mix track (2nd track = no-music TikTok audio)
    import subprocess
    out = str(pathlib.Path(mp4).with_suffix("")) + "-lejatszo.mp4"
    try:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                                   capture_output=True, text=True, timeout=60).stdout.strip() or 0)
    except Exception:
        dur = 0.0
    # long 16:9 videos (whatif, 2026-12-11): 480p and a bitrate that keeps 4-9 minutes under the 25 MB blob limit
    vf, crf, mr = ("scale=-2:480:flags=lanczos", "27", f"{max(250, int(20 * 8 * 1024 / max(60.0, dur)) - 110)}k") if dur > 120 \
        else ("scale=720:-2:flags=lanczos", "23", "2500k")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-map", "0:v:0", "-map", "0:a:0", "-vf", vf,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", crf, "-maxrate", mr, "-bufsize", "5000k",
                    "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k" if dur > 120 else "128k",
                    "-movflags", "+faststart", out], check=True, timeout=1800)
    return out


def save_file(mp4):
    """owner 2026-12-21: "if I download the video to my phone, TikTok shows it in bad quality - the download must be very
    good quality too". The "Videó mentése" button used the 720p player copy. This is the phone-save copy instead:
    full 1080x1920, 30 fps (what TikTok plays), x264 slow + tune animation, the highest bitrate that still fits the
    GitHub blob limit (25 MB), TikTok's sound track (no music: the owner adds a trending sound in the app)."""
    import subprocess
    import posztolo, kiadas
    src = posztolo.platform_copy(mp4, "tiktok")
    out = str(pathlib.Path(mp4).with_suffix("")) + "-mentes.mp4"
    try:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                                   capture_output=True, text=True, timeout=60).stdout.strip() or 0)
    except Exception:
        dur = 0.0
    if dur <= 0 or dur > 120:
        return None                    # long 16:9 videos: the full file is on the release page
    kbps = int(min(12000, (PLAYER_MAX * 0.93 * 8 / 1000) / dur - 192))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-map", "0:v:0", "-map", "0:a:0",
                    "-vf", "scale=1080:1920:flags=lanczos,fps=%d" % kiadas.fps(src), "-c:v", "libx264", "-preset", "slow", "-tune", "animation",
                    "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.25)}k", "-bufsize", f"{kbps * 2}k",
                    "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out],
                   check=True, timeout=1800)
    return out if os.path.getsize(out) <= PLAYER_MAX else None


def add_player_copy(it, mp4):
    """Playable copy for the dashboard (iPhone) + the full-quality phone-save copy; posting does not depend on them."""
    import github
    name = f"{it['key']}-v{it['version']}.mp4"
    try:
        it["video_sha"] = github.store_for_player(player_file(mp4), name, keep=player_keep() | {name})
    except Exception as e:
        print("lejátszható másolat kihagyva:", e)
        it.pop("video_sha", None)
    hq = f"{it['key']}-v{it['version']}-hq.mp4"
    try:
        f = save_file(mp4)
        if f:
            it["save_sha"] = github.store_for_player(f, hq, keep=player_keep() | {name, hq})
    except Exception as e:
        print("mentési (HQ) másolat kihagyva:", e)
        it.pop("save_sha", None)


def missing_player():
    """Videos on the dashboard (not rejected/posted) that phones can't play yet: no player copy."""
    return [i for i in items() if i.get("status") in ("pending", "ok_req", "approved", "revise")
            and not (i.get("video_sha") and (i.get("save_sha") or i.get("long")))
            and str(i.get("video_url", "")).startswith("https://")]


def missing_player_hu():
    """Hungarian copies the phone can't play/save yet (owner 2026-12-28: "nem tudom letölteni, elindítani")"""
    return [i for i in items() if i.get("status") != "rejected" and (i.get("hu") or {}).get("status") == "kesz"
            and str(i["hu"].get("video_url", "")).startswith("https://")
            and not (i["hu"].get("video_sha") and i["hu"].get("save_sha")) and not (i["hu"].get("published") or {}).get("youtube")]


def latest_item(key):
    """The item as it is on main right now (None off Actions or on error)."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return None
    import subprocess
    try:
        subprocess.run(["git", "fetch", "-q", "--depth=1", "origin", "main"], cwd=ROOT, timeout=60, check=True, capture_output=True)
        r = subprocess.run(["git", "show", f"FETCH_HEAD:varolista/{key}.json"], cwd=ROOT, capture_output=True, text=True, timeout=30)
        return json.loads(r.stdout) if r.returncode == 0 else None
    except Exception as e:
        print("friss elem kihagyva:", e)
        return None


def lejatszo():
    """Backfill player copies for videos that have none (e.g. too big before 2026-12-03). Needs ffmpeg."""
    import github
    OUT.mkdir(exist_ok=True)
    for it in missing_player():
        try:
            mp4 = github.download(it["video_url"], str(OUT / f"{it['key']}-v{it.get('version', 1)}.mp4"))
        except Exception as e:
            print("letöltés kihagyva:", it["key"], e)
            continue
        add_player_copy(it, mp4)
        if it.get("video_sha"):
            fresh = latest_item(it["key"]) or it  # a dashboard click may have landed during the encode: keep it
            if (fresh.get("version") or 1) < (it.get("version") or 1):
                fresh = it                        # this run made the new version, main does not have it yet
            if fresh.get("video_url") == it["video_url"]:
                fresh["video_sha"] = it["video_sha"]
                if it.get("save_sha"):
                    fresh["save_sha"] = it["save_sha"]
                save_item(fresh)
                print("lejátszható másolat kész:", it["key"])
    for it in missing_player_hu():
        h = it["hu"]
        n = f"{it['key']}-hu-v{h.get('version', 1)}"
        try:
            mp4 = github.download(h["video_url"], str(OUT / f"{n}.mp4"))
            keep = player_keep() | {n + ".mp4", n + "-hq.mp4"}
            vs = github.store_for_player(player_file(mp4), n + ".mp4", keep=keep)
            f = save_file(mp4)
            ss = github.store_for_player(f, n + "-hq.mp4", keep=keep) if f else None
        except Exception as e:
            print("magyar lejátszható másolat kihagyva:", it["key"], e)
            continue
        fresh = latest_item(it["key"]) or it
        fh = fresh.get("hu") or {}
        if fh.get("video_url") == h["video_url"]:
            fh["video_sha"] = vs
            if ss:
                fh["save_sha"] = ss
            fresh["hu"] = fh
            save_item(fresh)
            print("magyar lejátszható másolat kész:", it["key"])
    write_status()


def player_keep():
    """Video files the dashboard still shows: everything not rejected from the last 21 days."""
    limit = (now() - dt.timedelta(days=21)).date().isoformat()
    out = set()
    for i in items():
        if i.get("status") != "rejected" and i.get("key", "") >= limit:
            out |= {f"{i['key']}-v{i.get('version', 1)}.mp4", f"{i['key']}-v{i.get('version', 1)}-hq.mp4"}
            if i.get("hu"):                       # the Hungarian copy (owner 2026-12-28)
                n = f"{i['key']}-hu-v{i['hu'].get('version', 1)}"
                out |= {n + ".mp4", n + "-hq.mp4"}
    return out


# ---------------------------------------------------------------- scheduling and publishing
VARY = bool(CFG.get("vary_days"))   # owner 2026-12-09: not robotic -> some days 2 videos, some 3, times shift a few minutes
JITTER = int(CFG.get("jitter_min", 12))
DROP_PCT = int(CFG.get("two_day_pct", 40))
GAP_MIN = 60   # a slot within this many minutes of an already booked video counts as taken


def fnv(s):
    """FNV-1a 32 bit + murmur3 finaliser: same numbers as fnv() in docs/index.html, so the dashboard shows the same slots."""
    h = 0x811C9DC5
    for b in s.encode("utf-8"):
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    h ^= h >> 16; h = (h * 0x85EBCA6B) & 0xFFFFFFFF   # final mix: neighbouring dates must not give near-equal numbers
    h ^= h >> 13; h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    return h ^ (h >> 16)


def day_slots(day):
    """The posting times (HH:MM) of one date (YYYY-MM-DD). Fixed per date, so every run books the same times.
    With vary_days: on about two_day_pct% of days one middle slot is left out (the first and last prime slots stay),
    and every slot moves by -jitter_min..+jitter_min minutes."""
    slots = sorted(SLOTS)
    if not VARY:
        return slots
    if len(slots) >= 3 and fnv(day + "|n") % 100 < DROP_PCT:
        del slots[1 + fnv(day + "|d") % (len(slots) - 2)]
    out = []
    for sl in slots:
        h, m = map(int, sl.split(":"))
        t = h * 60 + m + (fnv(day + "|" + sl) % (2 * JITTER + 1) - JITTER if JITTER > 0 else 0)
        t = min(max(t, 0), 23 * 60 + 59)
        out.append(f"{t // 60:02d}:{t % 60:02d}")
    return sorted(set(out))


def held_slot(it):
    """The slot a video being re-made keeps (mark_refresh keep_slot): it is still booked while it renders."""
    if it.get("status") == "rerender":
        return (it.get("keep_slot") or {}).get("when")
    return None


def booked_whens():
    its = items()
    out = [i["when"] for i in its if i.get("status") in ("approved", "posted") and i.get("when")]
    return out + [w for w in (held_slot(i) for i in its) if w]


def next_slot():
    n = now()
    used = [dt.datetime.strptime(w, "%Y-%m-%dT%H:%M:%S") for w in booked_whens()]
    for day in range(0, 30):
        d = n + dt.timedelta(days=day)
        for sl in day_slots(d.strftime("%Y-%m-%d")):
            h, m = map(int, sl.split(":"))
            t = d.replace(hour=h, minute=m, second=0, microsecond=0)
            naive = t.replace(tzinfo=None)
            if t >= n + dt.timedelta(minutes=5) and not any(abs((naive - u).total_seconds()) < GAP_MIN * 60 for u in used):
                return t.strftime("%Y-%m-%dT%H:%M:%S")
    return None  # every slot of the next 30 days is booked


LONG_DAYS = CFG.get("long_weekdays", [1, 5])   # owner 2026-12-15: long 16:9 videos twice a week (Tue + Sat, channel time)
LONG_TIME = CFG.get("long_time", "20:00")   # owner 2026-12-15: long ones at the main evening prime time


def next_long_slot():
    """A long 16:9 video gets its own track: one per long day at LONG_TIME, the Shorts' slots stay as they are."""
    n = now()
    taken = {i["when"][:10] for i in items() if i.get("long") and i.get("status") in ("approved", "posted") and i.get("when")}
    h, m = map(int, LONG_TIME.split(":"))
    for day in range(0, 60):
        d = n + dt.timedelta(days=day)
        if d.weekday() not in LONG_DAYS:
            continue
        t = d.replace(hour=h, minute=m, second=0, microsecond=0)
        if t >= n + dt.timedelta(minutes=5) and t.strftime("%Y-%m-%d") not in taken:
            return t.strftime("%Y-%m-%dT%H:%M:%S")
    return None


FULL_NOTE = "Nincs szabad időpont a következő 30 napban. Adj meg több időpontot a Beállításokban, vagy várd meg, amíg kikerülnek az előzők."


def approve(it):
    """Book the next free time slot. feldolgoz publishes it when that time comes.
    When the next 30 days are full the item waits as "ok_req" (booked on a later run) instead of crashing the run."""
    when = next_long_slot() if it.get("long") else next_slot()
    if when is None:
        first = it.get("note") != FULL_NOTE
        it["status"], it["note"] = "ok_req", FULL_NOTE
        it.pop("when", None)
        save_item(it)
        if first:
            notify(f"⚠️ **{it.get('title', it.get('key'))}**: {FULL_NOTE}")
        return None
    if it.get("note") == FULL_NOTE:
        it.pop("note")
    it["status"], it["when"] = "approved", when
    save_item(it)
    return it["when"]


def publish_due():
    from posztolo import enabled, publish
    n = now().strftime("%Y-%m-%dT%H:%M:%S")
    for it in items():
        if it.get("status") != "approved" or it.get("when", "9") > n:
            continue
        mp4 = str(OUT / f"{it['key']}-v{it['version']}.mp4")
        if not os.path.exists(mp4):
            OUT.mkdir(exist_ok=True)
            try:
                import github
                github.download(it["video_url"], mp4)
            except Exception as e:
                er = it.setdefault("errors", {}).setdefault("letöltés", {"tries": 0}); er["tries"] += 1; er["last"] = str(e)[:300]
                save_item(it)
                if er["tries"] == 3:
                    notify(f"⚠️ **{it['title']}**: a videófájl nem tölthető le a tárolóból.\n\n`{er['last']}`")
                continue
            it.get("errors", {}).pop("letöltés", None)
        done = it.setdefault("published", {})
        errors = it.setdefault("errors", {})
        plats = [p for p in enabled() if p == "youtube"] if it.get("long") else enabled()   # long 16:9 = YouTube only
        for p in plats:
            if p in done or errors.get(p, {}).get("tries", 0) >= 3:
                continue
            try:
                done[p] = publish(it, mp4, p)
                errors.pop(p, None)
            except Exception as e:
                er = errors.setdefault(p, {"tries": 0}); er["tries"] += 1; er["last"] = str(e)[:300]
                if type(e).__name__ == "PermanentError":
                    # wrong key: waiting for 2 more runs only delayed the "Kint van" note (and the TikTok caption) by ~100 min
                    er["tries"], er["final"] = 3, True
                    notify(f"⚠️ **{it['title']}**: {p} feltöltés nem sikerült, mert a kulcs jogosultsága nem jó (új kulcs kell).\n\n`{er['last']}`")
                elif er["tries"] >= 3:
                    notify(f"⚠️ **{it['title']}**: {p} feltöltés 3 próbálkozás után sem sikerült.\n\n`{er['last']}`")
            save_item(it)
        if any(p not in done and errors.get(p, {}).get("tries", 0) < 3 for p in plats):
            continue  # try the rest on the next run
        it["status"] = "posted"; it["posted_at"] = n; save_item(it)
        write_status()
        links = "\n".join(f"- {p}: {u}" for p, u in done.items()) or "- (egy platform sincs még beállítva)"
        import platformok
        pt = dict(it.get("platform_text") or platformok.all_texts(it))
        if pt.get("tiktok") and "#fyp" not in pt["tiktok"].lower():   # owner 2026-12-03: always #fyp (older items lack it)
            pt["tiktok"] = pt["tiktok"].rstrip() + " #fyp"
        hu = lambda p: ", ".join(platformok.PROFILES[p]["times_et"])
        tt = ("- TikTok: a videó piszkozatként vár a TikTok appban (értesítés). Másold be ezt a feliratot, és nyomd meg a Közzététel gombot"
              if "tiktok" in done else "- TikTok: töltsd le a pultról, és ütemezd a TikTok Studióban")
        notify(f"🚀 Kint van: **{it['title']}**\n{links}\n{tt} (New York-i {hu('tiktok')}):\n```\n{pt.get('tiktok', '')}\n```"
               f"\n- Facebook (New York-i {hu('facebook')}):\n```\n{pt.get('facebook', '')}\n```")


# ---------------------------------------------------------------- commands
# owner 2026-12-14 18:19 Budapest: "from now on make ONLY this (engine/anim boss-Grandpa graphics), incl. the long
# videos, max effort" + "replace all videos with film + rope, varied, eventful" -> the mix is FILM + ROPE only.
KINDS = ("film", "rope")
# history (kept for the analyzer's notes): 12-03 no more old-look "long" cine stories; 11-29 always mixed
# owner 2026-12-01: + "legend" = Grandpa tells a TRUE story of a remarkable person (engine/legend.py)
# owner 2026-11-30 21:27: "more of these (MONO comparison) videos, fewer stories" -> target shares of the mix
# owner 2026-12-01: + "drama" = silent mini-drama in speech bubbles, Grandpa's own memory (engine/drama.py)
# owner 2026-12-02: "many true stories" (legend) + "many dramas, each a very well-known story and person"
# owner 2026-12-21 "az elemzések alapján csináld a videók felosztását": rope keeps only 29% at the start (worst of all
# kinds), films (two lives / kids) keep 50%+ -> film 80%, rope 20%; the analyzer's weights still lean it further
TARGET = {"film": 0.8, "rope": 0.2}
# owner 2026-12-03: "a stúdióban csak az új grafika kell" -> ONLY the new-graphics engines may be produced.
# Old looks (cine story, compare/split, summary, allegory, metaphor, ages) are archived, never rendered again.
NEW_FORMATS = ("film", "rope", "film3d")        # 12-14: only engine/anim; legend/drama/mono/house/quad/escape/pulse/whatif retired
OLD_DIR = "regi-grafika"
# owner 2026-12-28: "ezek menjenek, cseréld le az összes videót a stúdióban és ezeket kezdjük el gyártani" -> only the 3D
# films (pipeline/film3d.py, rendered on the owner's computer). The old engine renders nothing while this is on.
ONLY_3D = bool(CFG.get("only_3d"))


def fmt_of(v):
    return v.get("format") or v.get("script", {}).get("format") or "story"


def is_new_graphics(v):
    # "engine": "anim" lets another format name (e.g. a What if long film) ride on engine/anim
    return fmt_of(v) in NEW_FORMATS or (v.get("engine") or v.get("script", {}).get("engine")) == "anim"


def archive_old(dry=False, note=None):
    """Hide every not-yet-posted queue item made with the old graphics (status "archived", nothing is deleted,
    the video file stays) and move old-look scripts out of the stock into forgatokonyvek/regi-grafika/."""
    done = []
    for it in items():
        if it.get("status") in ("posted", "archived", "rejected") or is_new_graphics(it):
            continue
        done.append((it["key"], it.get("status"), it.get("title")))
        if dry:
            continue
        it["archived_from"] = it.get("status"); it["status"] = "archived"; it.pop("when", None)
        it["note"] = note or "Régi grafika: archiválva (a tulaj kérése 2026-12-03, csak az új grafika kell a stúdióba)."
        save_item(it)
    moved = []
    for p in sorted(SCRIPTS.glob("*.json")):
        try: v = json.loads(p.read_text(encoding="utf-8"))
        except Exception: continue
        if not is_new_graphics(v):
            moved.append(p.name)
            if not dry:
                (SCRIPTS / OLD_DIR).mkdir(exist_ok=True); p.rename(SCRIPTS / OLD_DIR / p.name)
    if not dry:
        write_status()
    return done, moved


def archive_waiting(note=None):
    """every not-yet-posted video (pending AND approved) -> status "archived" (nothing deleted, the file stays)"""
    done = []
    for it in items():
        if it.get("status") in ("posted", "archived", "rejected"):
            continue
        done.append((it["key"], it.get("status"), it.get("title")))
        it["archived_from"] = it.get("status"); it["status"] = "archived"; it.pop("when", None)
        it["note"] = note or "Lecserélve."
        save_item(it)
    write_status()
    return done


def kind_of(v):
    f = v.get("format") or v.get("script", {}).get("format") or ""
    if f in ("summary", "pulse"): return "short"      # pulse = short beat-cut montage (owner 2026-12-02)
    if f == "legend": return "legend"
    if f == "rope": return "rope"                     # owner 2026-12-14: ROPE (engine/anim + threads), main direction
    if f == "film": return "film"                     # owner 2026-12-14: animated boss-Grandpa film (engine/anim)
    if f == "film3d": return "film3d"                 # owner 2026-12-28: 3D film
    if f == "drama": return "drama"
    if f == "whatif": return "whatif"                 # owner 2026-12-11: What if (Ifverse study)
    if f in ("compare", "allegory", "metaphor", "mono", "house", "quad"): return "compare"
    return "long"


def is_compare(v):
    """a two-lives / who-wins film (our most watched shape)"""
    t = str(v.get("title") or v.get("script", {}).get("title") or "")
    return bool(re.search(r"\b(two|same|who wins|who won|whose|who does|or)\b", t, re.I))


def is_money(v):
    t = json.dumps(v).lower()
    return '"prefix": "$"' in t or "investing" in " ".join(v.get("hashtags", [])).lower() or '"money"' in t


def mix_order(paths, n):
    import ismetles
    """Order the stock so the dashboard always gets a mix (owner 2026-11-29 22:58): long story -> short -> comparison,
    repeating, and mostly TIME videos (at most 1 money video in every 4)."""
    vids = []
    for p in paths:
        try: vids.append((p, json.loads(p.read_text(encoding="utf-8"))))
        except Exception: vids.append((p, {}))
    recent = sorted(items(), key=lambda i: i.get("created", ""))[-8:]
    learned = {}
    try:
        rl = json.loads((ROOT / "elemzes" / "szabalyok.json").read_text(encoding="utf-8"))
        if rl.get("based_on", 0) >= 3:
            w = dict(rl.get("kind_weights", {})); w["long"] = w.get("long", 0) + w.pop("ages", 0)
            for k in KINDS:                              # new formats: explore until the analyzer measures them
                w.setdefault(k, TARGET[k])
            # the analyzer's measured weights x the owner's split (geometric mean): data leans, never flips the plan
            gm = {k: (max(0.0, float(w.get(k, 0))) * TARGET.get(k, 0)) ** 0.5 for k in KINDS}
            learned = {k: v / (sum(gm.values()) or 1.0) for k, v in gm.items()}
    except Exception:
        pass
    seen = list(recent)
    last = kind_of(recent[-1]) if recent else "compare"
    money_recent = sum(1 for i in recent[-5:] if is_money(i))   # owner 2026-12-01 data: money keeps fewer viewers -> 1 in 6
    out, left = [], list(vids)
    while left:
        seen = list(recent) + [vv for p0 in out for pp, vv in vids if pp == p0]
        hist0 = [kind_of(x) for x in seen[-8:]]
        want = max(KINDS, key=lambda k: (TARGET[k] - hist0.count(k) / max(1, len(hist0)), k != last))
        if learned:                      # the analyzer found what people watch: lean towards it (elemzes/szabalyok.json)
            hist = [kind_of(x) for x in seen[-10:]]
            want = max(KINDS, key=lambda k: learned.get(k, TARGET.get(k, 0)) - (hist.count(k) / max(1, len(hist))))
        pool = [x for x in left if kind_of(x[1]) == want] or left
        if want == "film":               # owner 2026-12-21 split: two-lives comparisons ~half of the films (top views)
            cmp_hist = [is_compare(x) for x in seen[-6:] if kind_of(x) == "film"]
            if cmp_hist.count(True) <= cmp_hist.count(False):
                pool = [x for x in pool if is_compare(x[1])] or pool
        time_pool = [x for x in pool if not is_money(x[1])]
        pool = (time_pool or pool) if money_recent >= 1 or len(time_pool) else pool
        # anti-repetition (owner 2026-11-30): not the same title shape / topic / grandchild as the last videos
        seen = list(recent) + [vv for p0 in out for pp, vv in vids if pp == p0]
        pick = min(pool, key=lambda x: (ismetles.order_score(x[1], seen), pool.index(x)))
        if is_money(pick[1]): money_recent = 5          # next five: time videos (viewer data 2026-12-01)
        else: money_recent = max(0, money_recent - 1)
        out.append(pick[0]); left.remove(pick); last = kind_of(pick[1])
    return out


def take_scripts(n):
    """Next n scripts from forgatokonyvek/ (oldest first) as (path, video). A file is deleted only after its
    video is made (see gyart), so a failed run loses nothing. Broken files are moved to forgatokonyvek/hibas/."""
    import grandpa_engine as ge
    out = []
    order = mix_order(sorted(SCRIPTS.glob("*.json")), n)
    def _first(p):                         # "elsobbseg": true = the owner asked for it now (e.g. new format samples)
        try: return 0 if json.loads(p.read_text(encoding="utf-8")).get("elsobbseg") else 1
        except Exception: return 1
    order = sorted(order, key=_first)      # stable: the mix order stays among the rest
    for p in order:
        if len(out) >= n:
            break
        try:
            v = json.loads(p.read_text(encoding="utf-8"))
            if not is_new_graphics(v):      # owner 2026-12-03: only the new graphics go into the studio
                print("régi grafika, félretéve:", p.name, fmt_of(v))
                (SCRIPTS / OLD_DIR).mkdir(exist_ok=True); p.rename(SCRIPTS / OLD_DIR / p.name)
                continue
            for k in ("title", "caption", "hashtags", "script"):
                if k not in v:
                    raise ValueError(f"missing {k}")
            if fmt_of(v) == "whatif":
                import whatif
                e = whatif.validate(v["script"], [])
                if e:
                    raise ValueError("; ".join(e))
            elif fmt_of(v) in ("film", "rope"):
                from anim import film as anim_film
                e = anim_film.validate(v["script"])
                if v.get("long_script"):              # the 16:9 long film of the same story
                    e += ["long: " + x for x in anim_film.validate(v["long_script"])]
                if e:
                    raise ValueError("; ".join(e))
            else:
                ge.validate(v["script"])
            out.append((p, v))
            try:
                from minoseg import problems
                for x in problems(v):
                    print("minőség:", p.name, x)
            except Exception:
                pass
        except Exception as e:
            print("hibás forgatókönyv félretéve:", p.name, e)
            (SCRIPTS / "hibas").mkdir(exist_ok=True); p.rename(SCRIPTS / "hibas" / p.name)
            notify(f"⚠️ Hibás forgatókönyv félretéve: `{p.name}` ({str(e)[:200]}). A Claude-feladat pótolja.")
    if len(out) < n and API:
        from forgatokonyv import write_stories
        out += [(None, v) for v in write_stories(n - len(out), [h["title"] for h in load_json(HISTORY, [])]) if is_new_graphics(v)]
    left = len(list(SCRIPTS.glob("*.json"))) - sum(1 for p, _ in out if p)
    if left < 2 * n:
        notify(f"ℹ️ Már csak {left} történet van tartalékban. A Claude-feladat a következő futáskor újakat ír."
               if left else "⚠️ Elfogytak a történetek. Szólj Claude-nak, vagy várd meg a Claude-feladat következő futását.")
    return out


SWAP_FILE = QUEUE / "_csere.json"     # owner 2026-12-14: "cseréld le az összes videót" (film + rope only)


def queue_swap():
    """One-shot at the start of a production run: varolista/_csere.json ({"count": 6}) archives every waiting
    video that is not engine/anim (pending AND approved, their slots free up), moves old-format stock scripts to
    forgatokonyvek/regi-grafika/, and makes this run produce "count" new films at once so the studio refills
    in the same run. The file is removed afterwards. Returns how many videos this run should make."""
    if not SWAP_FILE.exists():
        return COUNT
    cfg = load_json(SWAP_FILE, {})
    if cfg.get("all"):       # owner 2026-12-21: replace EVERY waiting video (new office + places), not only old looks
        done = archive_waiting(note=cfg.get("note") or "Lecserélve: új iroda, új helyszínek (a tulaj kérése 2026-12-21).")
        moved = []
    else:
        done, moved = archive_old(note="Lecserélve az új grafikára (a tulaj kérése 2026-12-14: csak film + rope).")
    SWAP_FILE.unlink(missing_ok=True)
    n = max(COUNT, int(cfg.get("count", COUNT)))
    notify(f"🔁 Várólista-csere: {len(done)} régi grafikás videó archiválva, {len(moved)} régi forgatókönyv félretéve. "
           f"Most {n} új film készül (csak az új grafika).")
    return n


def gyart(test=False):
    if not test:
        sync_latest()
    if ONLY_3D and not test:
        print("csak 3D film készül, és azt a tulaj gépe számolja: itt nincs mit gyártani")
        write_status()
        return
    today = now().date().isoformat()
    if test:
        examples = [load_json(p, {}) for p in sorted((ROOT / "engine" / "examples").glob("hourglass*.json"))]
        videos = [(None, {"title": e.get("title", "Example"), "caption": "Test caption.", "hashtags": ["test"], "script": e}) for e in examples][:COUNT]
    else:
        videos = take_scripts(queue_swap())
    made, n = [], 0
    for src, v in videos:
        n += 1
        key = f"{today}-{n}"
        while key_taken(key):  # second run on the same day, or an item added meanwhile
            n += 1; key = f"{today}-{n}"
        try:
            mp4 = make_video(v, f"{key}-v1", test)
            print("kész:", key, v["title"], mp4)
            if test:
                continue
            if key_taken(key, fresh=True):  # rendering takes long: someone may have taken the key meanwhile
                old = key
                while key_taken(key):
                    n += 1; key = f"{today}-{n}"
                moved = str(OUT / f"{key}-v1.mp4"); os.replace(mp4, moved); mp4 = moved
                print("kulcs foglalt lett közben:", old, "->", key)
            it = dict(v, key=key, version=1, status="new", created=now().strftime("%Y-%m-%dT%H:%M:%S"))
            offer(it, mp4)
            if ((fmt_of(v) == "whatif" and v["script"].get("long_video", True)) or (fmt_of(v) == "film" and v.get("long_script"))) \
                    and not v.get("long"):
                n += 1; lkey = f"{today}-{n}"
                while key_taken(lkey, fresh=True):
                    n += 1; lkey = f"{today}-{n}"
                offer_long(v, lkey)
        except Exception as e:
            print("hiba:", key, e)
            if not test:
                (QUEUE / f"{key}.json").unlink(missing_ok=True)
                notify(f"⚠️ Nem sikerült legyártani: **{v.get('title')}**. A történet a tartalékban marad, a következő futás újra próbálja.\n\n`{str(e)[:300]}`")
            continue
        add_history(v["title"]); made.append(it["title"])
        if src:
            src.unlink(missing_ok=True)
    if made and not test:
        notify(("✅ Automatikusan beütemezve" if AUTO else "🎬 Jóváhagyásra vár") + f" ({len(made)}): " + ", ".join(f"**{t}**" for t in made))
        if ON_GITHUB:
            import github
            try:
                github.cleanup(keep={f"{i['key']}-v{i.get('version', 1)}.mp4" for i in items() if i.get("status") not in ("posted", "rejected")})
            except Exception as e:
                print("takarítás kihagyva:", e)
    if not test:
        write_status()


TOKEN_FILE = "tiktok/token.enc"


def sync_latest():
    """GitHub Actions queues runs (concurrency group) but each one checks out the commit it was STARTED on.
    A run that waited behind another one therefore saw old state: on 2026-12-02 22:25 two runs booked two videos
    for the same slot (2026-12-05 19:30). Before touching the queue, move to the newest main (only on Actions,
    only with a clean working tree)."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    import subprocess
    run = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
    try:
        # The "Állapot mentése" step after us runs a plain `git pull`. In the shallow checkout that downloaded every
        # branch with its whole history (1,6 GB, ~50 s in EVERY run), and on 2026-12-25 14:40 it stalled for 62 minutes
        # while every other run waited behind it. Only main is needed, and a stalled connection must fail (the step retries).
        run("config", "remote.origin.fetch", "+refs/heads/main:refs/remotes/origin/main")
        run("config", "http.lowSpeedLimit", "1000")   # bytes/s
        run("config", "http.lowSpeedTime", "60")      # s
        # untracked files (e.g. the kokoro/ voice model cache the workflow downloads) are not a local change:
        # reset --hard leaves them alone, and counting them made every production run skip this sync
        dirty = [l[3:].strip('"') for l in run("status", "--porcelain", "--untracked-files=no").stdout.splitlines()]
        # the key test before this step rotates the TikTok token, so tiktok/token.enc is ALWAYS changed here. That made
        # every feldolgozo run skip the sync (2026-12-21: 3 films rendered twice, one video announced twice). The new
        # token is the only valid one, so it is carried over the reset; any other change still stops the sync.
        if any(p != TOKEN_FILE for p in dirty):
            print("friss állapot kihagyva: van helyi változás:", ", ".join(dirty)[:200])
            return
        token = (ROOT / TOKEN_FILE).read_bytes() if dirty and (ROOT / TOKEN_FILE).exists() else None
        f = run("fetch", "--depth=1", "origin", "main")
        if f.returncode == 0:
            try:
                ok = run("reset", "--hard", "FETCH_HEAD").returncode == 0
            finally:
                if token:
                    (ROOT / TOKEN_FILE).parent.mkdir(exist_ok=True)
                    (ROOT / TOKEN_FILE).write_bytes(token)
        if f.returncode == 0 and ok:
            print("friss állapot:", run("log", "-1", "--format=%h %s").stdout.strip())
        else:
            print("friss állapot kihagyva:", (f.stderr or "")[:200])
    except Exception as e:
        print("friss állapot kihagyva:", e)


def fix_double_bookings():
    """Two approved videos on the same slot would go out together and leave another slot empty.
    The one approved first keeps the slot, the others get the next free one."""
    seen = {w for w in (held_slot(i) for i in items()) if w}   # 2026-12-23: a re-made video keeps its slot
    for it in sorted((i for i in items() if i.get("status") == "approved" and i.get("when")),
                     key=lambda i: (i["when"], i.get("updated", ""), i["key"])):
        if it["when"] not in seen:
            seen.add(it["when"])
            continue
        old = it["when"]
        print("dupla foglalás:", it["key"], old, "->", approve(it) or "nincs szabad időpont")


def feldolgoz():
    """Applies the dashboard's clicks and publishes what is due. Light: needs only `requests`."""
    sync_latest()
    fix_double_bookings()
    import film3d
    film3d.fogad(items(), save_item, approve if AUTO else (lambda it: "jóváhagyásra vár"), notify, OUT)
    film3d.csere(items(), save_item, notify, OUT)         # a new file for a film that waits for its slot
    film3d.fogad_hu(items(), save_item, OUT, TZ)          # the Hungarian copy of a 3D film (engine/film3d/hu.py)
    full = False   # calendar full for this run: the ones that already wait need no new search (and no re-save) each
    for it in items():
        if it.get("status") == "ok_req":
            if full and it.get("note") == FULL_NOTE and not it.get("long"):
                continue
            when = approve(it)
            full = full or (when is None and not it.get("long"))
            print("beütemezve:", it["key"], when or "nincs szabad időpont")
    try:
        publish_due()
    except Exception as e:
        notify(f"⚠️ Közzétételi hiba: `{str(e)[:300]}`")
    try:                                                   # the Hungarian channel (owner 2026-12-28)
        film3d.publish_hu(items(), save_item, notify, now().strftime("%Y-%m-%dT%H:%M:%S"), TZ, OUT)
    except Exception as e:
        notify(f"⚠️ Magyar közzétételi hiba: `{str(e)[:300]}`")
    if mark_refresh():
        write_status()
    write_status()
    need = any((i.get("status") == "rerender" and fmt_of(i) != "film3d") or (API and i.get("status") == "revise") for i in items())
    need_player = ON_GITHUB and bool(missing_player() or missing_player_hu())
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"need_render={'true' if need else 'false'}\n")
            f.write(f"need_player={'true' if need_player else 'false'}\n")
    print("módosítandó:", need)


REFRESH_FILE = QUEUE / "_frissites.json"     # owner 2026-12-10: re-make the waiting videos in the new look


def mark_refresh():
    """One-shot: varolista/_frissites.json ({"keys": [...]} or {"all": true}) puts every waiting new-graphics
    video (pending/approved, not posted) back to "rerender" with the same story; approved ones KEEP their time
    slot (keep_slot), so posting never stops while the new versions are made. The file is removed afterwards."""
    if not REFRESH_FILE.exists():
        return 0
    try:
        req = json.loads(REFRESH_FILE.read_text(encoding="utf-8"))
    except Exception:
        req = {"all": True}
    keys = set(req.get("keys") or [])
    n = 0
    for it in items():
        if it.get("status") not in ("pending", "approved", "ok_req") or not is_new_graphics(it) or fmt_of(it) in ("pulse", "film3d"):
            continue
        if keys and it["key"] not in keys:
            continue
        if it.get("status") in ("approved", "ok_req"):     # the owner already said yes: the new look keeps it
            it["keep_slot"] = {"status": it["status"], "when": it.get("when")}
        it["status"] = "rerender"
        it["feedback"] = req.get("why", "Új látvány: más helyszín, átmenetek, gondolatfelhők, animált mesélés.")
        save_item(it); n += 1
    REFRESH_FILE.unlink()
    print("újragyártásra jelölve:", n)
    return n


MODOSIT_BUDGET = 60 * 60     # seconds; the job has 90 min, the rest waits for the next run (status stays rerender)
RENDER_MIN = 25              # minutes one narrated film takes on the runner (11-23 measured 2026-12-23)


def slot_soon(before=15):
    """A video's posting time that would pass while the next film renders (None = free to render).
    Posting waits for the whole run (one concurrency group), so a long re-make made posts up to an hour late.
    Slots older than `before` minutes don't count: a post stuck on an error must not stop the re-makes."""
    n = now().replace(tzinfo=None)
    lo, hi = ((n + dt.timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M:%S") for m in (-before, RENDER_MIN))
    return min((i["when"] for i in items() if i.get("status") == "approved" and lo <= (i.get("when") or "") <= hi), default=None)


def modosit():
    t_start = time.time()
    # the owner's own change requests (no slot) first, then the video whose posting time comes first
    for it in sorted(items(), key=lambda i: (held_slot(i) or "", i["key"])):
        st = it.get("status")
        if st != "rerender" and not (st == "revise" and API):
            continue
        if time.time() - t_start > MODOSIT_BUDGET:
            print("időkeret elfogyott, a többi a következő futásban")
            break
        soon = slot_soon()
        if soon:
            print("közzététel jön:", soon, "- az újragyártás a következő futásban folytatódik")
            break
        if st == "revise" and API:
            from forgatokonyv import revise_story
            base = {k: it[k] for k in ("title", "caption", "hashtags", "script")}
            try:
                it.update(revise_story(base, it["feedback"])); st = "rerender"
            except Exception as e:
                it["status"] = "pending"; it["note"] = f"Nem sikerült átírni: {e}"; save_item(it)
                continue
        if st != "rerender" or fmt_of(it) == "film3d":     # a 3D film is re-made on the owner's computer
            continue
        try:
            nxt = dict(it, version=it["version"] + 1, last_feedback=it.get("feedback"))
            nxt.pop("feedback", None); nxt.pop("render_tries", None)
            keep = nxt.pop("keep_slot", None)
            mp4 = make_video(nxt, f"{nxt['key']}-v{nxt['version']}")
            offer(nxt, mp4)
            fresh = latest_item(nxt["key"]) or {}        # a dashboard "ok" may have landed while it rendered
            if fresh.get("status") in ("ok_req", "approved") and fresh.get("version") == it.get("version") and not keep:
                keep = {"status": fresh["status"], "when": fresh.get("when")}
            if keep and nxt.get("status") == "pending":   # same story, new look: keeps the owner's yes (and its slot)
                nxt["status"] = keep["status"]
                if keep.get("when"):
                    nxt["when"] = keep["when"]
                save_item(nxt)
            it = nxt
            if keep:
                print("új látvány kész:", it["key"], it["version"])
                add_history(it["title"])
                continue
        except Exception as e:
            tries = it.get("render_tries", 0) + 1
            print("újragyártás hiba:", it["key"], e)
            if tries >= 3:  # give up: back to the dashboard with the old video
                it.update(status="pending", note=f"Az új változatot 3 próbálkozás után sem sikerült elkészíteni: {str(e)[:200]}")
                it.pop("render_tries", None)
                notify(f"⚠️ **{it['title']}**: az új változat nem készült el, a régi vár jóváhagyásra.\n\n`{str(e)[:300]}`")
            else:
                it["render_tries"] = tries
            save_item(it)
            continue
        add_history(it["title"])
        notify(f"✏️ Elkészült az új változat: **{it['title']}** (v{it['version']})")
        print("új változat:", it["key"], it["version"])
    write_status()  # the dashboard must see the new versions now, not after the next run


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "proba"
    {"gyart": gyart, "feldolgoz": feldolgoz, "figyel": feldolgoz, "modosit": modosit, "lejatszo": lejatszo,
     "archival": lambda: print(*archive_old(), sep="\n"), "proba": lambda: gyart(test=True)}[cmd]()
