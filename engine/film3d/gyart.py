"""gyart.py : a film from data to the studio, one step per command.  The whole way is described in GYARTAS.md.

  python3 gyart.py NAME vazlat STORY.json   the first draft of the film from a story of the story engine (vazlat.py); then direct it by hand
  python3 gyart.py NAME ellenor             the text and the data: hibak (must be 0) and jegyzetek
  python3 gyart.py NAME rajz                draws the pictures of notes, letters, tickets ... that the film asks for with "text"
  python3 gyart.py NAME hang                Grandpa says the lines, the dead air goes, the shots get the length of the words (writes the film's file)
  python3 gyart.py NAME terv [SHOT ...]     builds every shot without drawing it and looks for faults: faces, hands, things, what hides what
  python3 gyart.py NAME kep [SHOT[:PIC] ..] one still of every shot, small, in the background; "kep nez" makes the contact sheet
  python3 gyart.py NAME csomag [kint]       what has to go to the computer that draws: the list of files; "kint": they are published, remember that
  python3 gyart.py NAME fogad               joins the pieces of the shots that came back (saved by read_file)
  python3 gyart.py NAME vag                 sound, colours, captions, the film; then the checks and a contact sheet
  python3 gyart.py NAME kesz                the queue item, the commits, the pull request
  python3 gyart.py NAME allapot             what is done and what comes next

Work files: WORK/NAME (WORK = env FILMWORK, else /tmp/film3d)."""
import datetime as dt
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

import adat

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); WORK = os.environ.get("FILMWORK", "/tmp/film3d"); VOICEPY = os.environ.get("VOICEPY", "/tmp/q/bin/python"); OUTBOX = os.environ.get("FILMOUTBOX", "/home/user/film3d"); PUB = os.path.join(HERE, "gep", "kint.json")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()


def work(name, *p):
    d = os.path.join(WORK, name); os.makedirs(d, exist_ok=True); return os.path.join(d, *p)


def say(ok, what):
    print(("OK    " if ok else "HIBA  ") + what); return ok


def text(f, timed=True):
    """timed=False: the lengths come from the voice later, so a film that is still too long on paper is only a note"""
    b, r = adat.check(f); r += [x for x in b if not timed and x.startswith("hossz")]; b = [x for x in b if x not in r]; [print("HIBA  ", x) for x in b]; [print("jegyzet ", x) for x in r]; return say(not b, "szoveg es adatok: %d hiba, %d jegyzet" % (len(b), len(r)))


# ------------------------------------------------------------------ pictures with words
STYLE = dict(note="note", letter="letter", card="card", ticket="ticket", bill="bill", list="list", photo="photo", calendar="calendar", sign="sign", badge="badge", exam="exam", log="log")


def draw(f):
    sys.path.insert(0, os.path.join(HERE, "pics")); import lap; n = 0; d = os.path.join(HERE, "films", "pics"); os.makedirs(d, exist_ok=True); seen = {}
    for k, s, _ in adat.expand(f):
        for h in s.get("things", []):
            if not h.get("text"):
                continue
            key = json.dumps([h["kind"], h.get("style"), h["text"]])
            if seen.setdefault(h["id"], key) != key:
                return say(False, "%s: ket jelenetben mas szoveg van ugyanazon az azonositon; adj neki masik id-t" % h["id"])
            p = os.path.join(d, "%s_%s.jpg" % (f["name"], h["id"])); lap.make(h.get("style") or STYLE.get(h["kind"], "note"), h["text"], p, 1 + sum(map(ord, h["id"])) % 90); n += 1
    return say(True, "rajzolt lapok: %d" % n)


# ------------------------------------------------------------------ voice and length
def voice(f):
    if not os.path.exists(VOICEPY):
        return say(False, "nincs meg a hang programja (%s): sh gep/telepit.sh hang" % VOICEPY)
    q = subprocess.run([VOICEPY, os.path.join(HERE, "beszed.py"), f["name"], work(f["name"])], capture_output=True, text=True); print("\n".join(l for l in q.stdout.splitlines() if l.startswith(("hang", "  "))))
    if q.returncode:
        print(q.stderr[-1500:]); return say(False, "a hang nem keszult el")
    return length(f)


def length(f):
    import pickle; v = pickle.load(open(work(f["name"], "voice24.pkl"), "rb"))
    if v["T"] != [l["say"] for l in f["lines"]]:
        return say(False, "a mondatok megvaltoztak a hang ota: python3 gyart.py %s hang" % f["name"])
    ch, T = adat.retime(f, [len(a) / 24000 for a in v["a"]], top=f.get("max", 24.0)); adat.save(f); [print("  ", c) for c in ch]; say(T <= 24.02, "a film %.2f mp" % T)
    if T > 24.02:
        print("   rovidits a mondatokon (kevesebb szo), vagy vedd ki a pause / least mezoket")
    [print("   %5.2f  %s" % (s, l["say"])) for s, l in zip(adat.cut_of(f)[1], f["lines"])]; return T <= 24.02


# ------------------------------------------------------------------ plan and stills
def run(cmd, log):
    return subprocess.Popen(cmd, stdout=open(log, "w"), stderr=subprocess.STDOUT, cwd=HERE)


def many(jobs, n=2):
    """[(name, command, log)]: n at a time; yields (name, exit code)"""
    live = []; jobs = list(jobs)
    while jobs or live:
        while jobs and len(live) < n:
            a, c, l = jobs.pop(0); live.append((a, run(c, l), l))
        time.sleep(.5)
        for q in list(live):
            if q[1].poll() is not None:
                live.remove(q); yield q[0], q[1].returncode, q[2]


def tail(log):
    r = [l for l in open(log, errors="replace").read().splitlines() if l.strip() and not l.startswith("Fra")]; return "\n".join("      " + l[:300] for l in r[-6:])


def plan(f, shots):
    import ellenor; E = [k for k, _, _ in adat.expand(f)]; J = {k: j for k, _, j in adat.expand(f)}; want = [k for k in E if not shots or str(k) in shots or str(J[k] + 1) in shots]; bad = 0
    for k, code, log in many([(k, [sys.executable, "film.py", "--shot", str(k), "--frame", "", "--anchors", work(f["name"], "a%d.json" % k)], work(f["name"], "terv%d.log" % k)) for k in want], int(os.environ.get("FILMPROC", 2))):
        if code:
            bad += 1; print("HIBA   %d (%d. jelenet) nem epul fel:\n%s" % (k, J[k] + 1, tail(log))); continue
        b, r = ellenor.layout(json.load(open(work(f["name"], "a%d.json" % k)))["_"], adat.of(k)[1]); bad += len(b); print("%s   %d (%d. jelenet)%s" % ("HIBA" if b else "jo  ", k, J[k] + 1, "".join("\n         " + x for x in b) + "".join("\n         jegyzet: " + x for x in r)), flush=True)
    return say(not bad, "a jelenetek terve: %d hiba" % bad)


def stills(f, a):
    d = work(f["name"], "kep"); os.makedirs(d, exist_ok=True)
    if a[:1] == ["nez"]:
        return sheet(f)
    if a[:1] == ["dolgozik"]:                                                  # inside the background worker
        E = adat.expand(f); J = {k: j for k, _, j in E}; want = []
        for k, s, j in E:
            q = [x for x in a[1:] if x.split(":")[0] in (str(k), str(j + 1))]
            if a[1:] and not q:
                continue
            for x in q or [""]:
                i = int(x.split(":")[1]) if ":" in x else int(adat.frames(s) * .55); want.append((k, min(i, adat.frames(s) - 1)))
        for (k, i), code, log in many([((k, i), [sys.executable, "film.py", "--shot", str(k), "--frame", str(i), "--out", os.path.join(d, "p"), "--w", "405", "--h", "720", "--samples", "6", "--fast", "--anchors", work(f["name"], "a%d.json" % k)], work(f["name"], "kep%d.log" % k)) for k, i in want], int(os.environ.get("FILMPROC", 2))):
            print("kesz %d:%d" % (k, i) if not code else "HIBA %d\n%s" % (k, tail(log)), flush=True)
        print("VEGE", flush=True); return True
    log = work(f["name"], "kep.log"); subprocess.Popen([sys.executable, os.path.abspath(__file__), f["name"], "kep", "dolgozik", *a], stdout=open(log, "w"), stderr=subprocess.STDOUT, cwd=HERE, start_new_session=True); n = len(a) or len(adat.expand(f)); print("a hatterben rajzol: %d kep, kb. %d perc; naplo: %s; utana: python3 gyart.py %s kep nez" % (n, 1 + n * 50 // 60, log, f["name"])); return True


def sheet(f, files=None, out=None, cols=5):
    from PIL import Image
    import ellenor; files = files or sorted(glob.glob(work(f["name"], "kep", "p_*.jpg"))); bad = 0
    if not files:
        return say(False, "meg nincs kep")
    for p in files if out is None else []:
        k = int(os.path.basename(p).split("_")[1]); a = work(f["name"], "a%d.json" % k)
        if os.path.exists(a):
            r = json.load(open(a))["_"]; b = ellenor.layout(r, adat.of(k)[1])[0]; c, l = ellenor.lit(p, r); bad += len(b) + len(c); print("%s   %s %s%s" % ("HIBA" if b or c else "jo  ", os.path.basename(p), l, "".join("\n         " + x for x in b + c)))
    out = out or work(f["name"], "kepek.jpg"); w, h = 405, 720; S = Image.new("RGB", (w * cols, h * -(-len(files) // cols)))
    for i, p in enumerate(files):
        S.paste(Image.open(p).convert("RGB").resize((w, h)), (w * (i % cols), h * (i // cols)))
    S.save(out, quality=88); print("nezd meg:", out); return say(not bad, "kepek: %d hiba" % bad)


# ------------------------------------------------------------------ to the computer that draws and back
def package(f, a):
    """compares what the drawing needs with what was published last (gep/kint.json)"""
    need = sorted(p for p in glob.glob(os.path.join(HERE, "*.py")) if not os.path.basename(p)[:1] == "s" or not os.path.basename(p)[1:-3].isdigit()); need += glob.glob(os.path.join(HERE, "fonts", "*.ttf")) + glob.glob(os.path.join(HERE, "pics", "*.jpg")) + [os.path.join(HERE, "films", f["name"] + ".json")] + glob.glob(os.path.join(HERE, "films", "pics", f["name"] + "_*.jpg")); skip = ("gyart.py", "beszed.py", "ellenor.py", "comp.py", "hang.py", "item.py", "hu.py"); need = [p for p in need if os.path.basename(p) not in skip]
    for k, _, _ in adat.expand(f):
        p = work(f["name"], "s%d.py" % k); open(p, "w").write('import os\nimport sys\n\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nimport film\n\nfilm.build(%d)\n' % k); need.append(p)
    known = json.load(open(PUB)) if os.path.exists(PUB) else {}; new = []
    for p in need:
        r = os.path.relpath(p, HERE); r = os.path.basename(p) if r.startswith("..") else r; h = sha(p)
        if known.get(r) != h:
            q = os.path.join(OUTBOX, r); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copy(p, q); new.append((r, q, h))
    if a[:1] == ["kint"]:
        known.update({r: h for r, _, h in new}); json.dump(known, open(PUB, "w"), indent=0, sort_keys=True); return say(True, "megjegyezve: %d fajl kint van" % len(new))
    print("publish_files files:"); print(json.dumps([{"as": "film3d/" + r, "path": q} for r, q, _ in new])); print("\na gepnek (sums):"); print(";".join("%s=%s" % (r, h[:8]) for r, _, h in new)); print("\njelenetek (elso-utolso kep):"); print(";".join("s%d:%d-%d" % (k, max(0, round(x * 60) - 0), min(adat.frames(s) - 1, round((x + d) * 60) + 2)) for (k, x, d, _), (_, s, _) in zip(adat.cut_of(f)[0], adat.expand(f)))); return say(True, "%d fajl valtozott; feltoltes utan: python3 gyart.py %s csomag kint" % (len(new), f["name"]))


def receive(f):
    """pieces sNN_00.mp4 ... and sNN.json, saved by the artifact tool under any name, are found by their sha256"""
    R = glob.glob(os.environ.get("FILMINBOX", "/tmp/claude-tool-results/*/") + "*blob*"); idx = os.path.join(WORK, "sha.json"); os.makedirs(WORK, exist_ok=True); H = json.load(open(idx)) if os.path.exists(idx) else {}
    for p in R:
        if p not in H:
            H[p] = sha(p)
    json.dump(H, open(idx, "w")); by = {v: k for k, v in H.items() if os.path.exists(k)}; J = {}; out = work(f["name"], "clips"); os.makedirs(out, exist_ok=True); miss = []
    for p in sorted((p for p in R if p.endswith(".json") or p.endswith(".txt")), key=os.path.getmtime):
        try:
            q = json.load(open(p))
        except Exception:
            continue
        if isinstance(q, dict) and "pieces" in q:
            J[q["shot"]] = q
    import ellenor; bad = 0
    for k, _, _ in adat.expand(f):
        q = J.get("s%d" % k)
        if not q or any(x["sha256"] not in by for x in q["pieces"]):
            miss.append("s%d%s" % (k, "" if not q else " (hianyzik: %s)" % ", ".join(x["name"] for x in q["pieces"] if x["sha256"] not in by))); continue
        o = os.path.join(out, "s%d.mp4" % k); m = o[:-4] + ".json"; tag = [x["sha256"] for x in q["pieces"]]
        if not (os.path.exists(m) and json.load(open(m)).get("tag") == tag):
            l = work(f["name"], "l.txt"); open(l, "w").write("".join("file '%s'\n" % by[x["sha256"]] for x in q["pieces"])); subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", l, "-c", "copy", o], check=True); json.dump(dict(first=q["first"], step=q["step"], tag=tag), open(m, "w")); [os.remove(x) for x in glob.glob(work(f["name"], "film.mp4.parts", "p%02d.mp4" % [k_ for k_, _, _ in adat.expand(f)].index(k)))]
        b, i = ellenor.clip(o); bad += len(b); print("s%d %s %s" % (k, i, "OK" if not b else "HIBA: " + " | ".join(b)))
    return say(not miss and not bad, "klipek: %d hianyzik%s" % (len(miss), ": " + ", ".join(miss) if miss else ""))


# ------------------------------------------------------------------ the film
def compose(f):
    n = f["name"]; e = {**os.environ, "FILM": n, "ANIM": os.environ.get("ANIM", os.path.join(HERE, ".."))}; w = work(n, "hang.wav"); v = work(n, "voice24.pkl"); an = work(n, "an"); os.makedirs(an, exist_ok=True)
    for k, _, _ in adat.expand(f):
        a = work(n, "a%d.json" % k)
        if not os.path.exists(a):
            return say(False, "hianyzik a(z) %d terve: python3 gyart.py %s terv" % (k, n))
        shutil.copy(a, os.path.join(an, "a%d.json" % k))
    if not os.path.exists(w) or os.path.getmtime(w) < max(os.path.getmtime(v), os.path.getmtime(os.path.join(adat.FILMS, n + ".json"))):
        subprocess.run([sys.executable, "hang.py", v, w], cwd=HERE, env=e, check=True)
    out = work(n, "film.mp4"); subprocess.run([sys.executable, "comp.py", work(n, "clips"), an, v, w, out], cwd=HERE, env=e, check=True); return film(f)


def film(f):
    n = f["name"]; out = work(n, "film.mp4"); q = subprocess.run([sys.executable, "ellenor.py", "film", out, n], cwd=HERE, capture_output=True, text=True); print(q.stdout[-900:], q.stderr[-500:]); d = work(n, "lap"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); T = sum(s["sec"] for _, s, _ in adat.expand(f)); N = 20
    for i in range(N):
        subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.2f" % (T * (i + .5) / N), "-i", out, "-frames:v", "1", "-vf", "scale=405:720", "-q:v", "3", os.path.join(d, "%02d.jpg" % i)], check=True)
    sheet(f, sorted(glob.glob(os.path.join(d, "*.jpg"))), work(n, "film.jpg")); return say(q.returncode == 0, "kesz film: " + out)


def item(f, commit, path, key):
    from zoneinfo import ZoneInfo
    E = adat.expand(f); S, L = adat.cut_of(f); t, tl = 0.0, []; now = dt.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%dT%H:%M:%S"); turn = f["lines"][-2]["shot"] - 1
    for i, ((k, s, j), (_, _, d, _)) in enumerate(zip(E, S)):
        tl.append(dict(type="film3d", name=s.get("name") or s["place"], label=s.get("name") or s["place"], set=s["place"], dur=d, hook=i == 0, turn=j == turn, i=i, start=round(t, 2), end=round(t + d, 2))); t += d
    money = f["theme"] in ("penz", "befektetes")
    return dict(title=f["title"], caption=f["caption"], hashtags=f["hashtags"], topic=f.get("topic", "money" if money else "time"), format="film3d", tema="penz" if money else "csalad", tema3d=f["theme"], nyitas=f.get("nyitas", "allitas"), helyszin=f.get("helyszin") or adat.PLACES[E[0][1]["place"]]["hu"].split(",")[0], question=f["question"], note=f.get("note", "Kitalált történet."), script=dict(format="film3d", title=f["title"], lines=[dict(t=round(a, 2), say=l["say"]) for a, l in zip(L, f["lines"])], duration=round(t, 1), timeline=tl, turn_time=L[-2], drop_at=L[-2], film=f["name"]),
                key=key, version=1, status="erkezik", created=now, updated=now, forras=dict(commit=commit, path=path, sha256=sha(work(f["name"], "film.mp4"))))


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def deliver(f):
    """film file in one commit, the queue item that points to it in the next, pull request, merge, start the processor"""
    T = os.environ.get("COMMIT_TRAILER", ""); B = os.environ.get("PR_TRAILER", ""); R = "repos/timeglass2026-ops/timesand"
    if not T or not B:
        return say(False, "add meg a COMMIT_TRAILER es PR_TRAILER valtozot (a commit es a pull request zaro sorai)")
    from zoneinfo import ZoneInfo
    git("fetch", "-q", "origin", "+main:refs/remotes/origin/main"); br = git("rev-parse", "--abbrev-ref", "HEAD"); day = dt.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d"); used = [os.path.basename(p)[:-5] for p in git("ls-tree", "-r", "--name-only", "origin/main", "varolista").split("\n")] + [os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "varolista", "*.json"))]; key = f.get("key") or next("%s-%d" % (day, i) for i in range(1, 40) if "%s-%d" % (day, i) not in used); mp4 = "kesz/%s-v1.mp4" % key
    if br in ("main", "HEAD"):
        return say(False, "elobb a sajat agra kell allni")
    git("add", "-A", "engine", "forgatokonyvek")
    if git("diff", "--cached", "--name-only"):
        git("commit", "-q", "-m", "3D: %s adatai\n\n%s" % (f["name"], T))
    git("rebase", "-q", "origin/main"); os.makedirs(os.path.join(ROOT, "kesz"), exist_ok=True); shutil.copy(work(f["name"], "film.mp4"), os.path.join(ROOT, mp4)); git("add", "-f", mp4); git("commit", "-q", "-m", "3D film fájlja: %s\n\n%s" % (f["title"], T)); git("push", "-q", "--force-with-lease", "origin", "HEAD:" + br); A = git("rev-parse", "HEAD"); git("rm", "-q", mp4); p = os.path.join(ROOT, "varolista", key + ".json"); open(p, "w", encoding="utf8").write(json.dumps(item(f, A, mp4, key), indent=1, ensure_ascii=False)); git("add", p); git("commit", "-q", "-m", "3D film a várólistára: %s\n\n%s" % (f["title"], T)); git("push", "-q", "origin", "HEAD:" + br); H = git("rev-parse", "HEAD")
    gh = lambda *a: subprocess.run(["gh", "api", *a], check=True, capture_output=True, text=True).stdout.strip()
    n = gh("-X", "POST", R + "/pulls", "-f", "title=3D film: " + f["title"], "-f", "head=" + br, "-f", "base=main", "-f", "body=Új 3D film a várólistára: %s\n\n%s\n\n%s" % (key, f["caption"], B), "-q", ".number")
    for _ in range(8):
        if gh(R + "/pulls/" + n, "-q", ".mergeable") == "true":
            break
        time.sleep(3)
    gh("-X", "PUT", R + "/pulls/%s/merge" % n, "-f", "merge_method=squash", "-f", "sha=" + H); gh("-X", "POST", R + "/actions/workflows/feldolgozo.yml/dispatches", "-f", "ref=main"); git("fetch", "-q", "origin", "+main:refs/remotes/origin/main"); git("reset", "-q", "--hard", "origin/main"); git("push", "-q", "--force-with-lease", "origin", "HEAD:" + br); return say(True, "kint van a varolistan: %s (pull request %s)" % (key, n))


def state(f):
    n = f["name"]; E = [k for k, _, _ in adat.expand(f)]; q = [("ellenor", not adat.check(f)[0]), ("rajz", all(os.path.exists(os.path.join(HERE, "films", "pics", "%s_%s.jpg" % (n, h["id"]))) for _, s, _ in adat.expand(f) for h in s.get("things", []) if h.get("text"))), ("hang", os.path.exists(work(n, "voice24.pkl"))), ("terv", all(os.path.exists(work(n, "a%d.json" % k)) for k in E)), ("kep", os.path.exists(work(n, "kepek.jpg"))), ("fogad", all(os.path.exists(work(n, "clips", "s%d.mp4" % k)) for k in E)), ("vag", os.path.exists(work(n, "film.mp4")))]
    [print("%-8s %s" % (a, "kesz" if b else "-")) for a, b in q]; print("kovetkezik:", next((a for a, b in q if not b), "kesz")); return True


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    if sys.argv[2] == "vazlat":
        import vazlat; p = os.path.join(HERE, "films", sys.argv[1] + ".json")
        if os.path.exists(p) and "ujra" not in sys.argv:
            sys.exit("mar van ilyen film: %s  (felulirni: ujra)" % p)
        q = sys.argv[3]; f = vazlat.make(sys.argv[1], q if os.path.exists(q) else os.path.join(ROOT, "forgatokonyvek", "3d", q + ("" if q.endswith(".json") else ".json"))); print("vazlat: films/%s.json, %d. film, %d jelenet" % (sys.argv[1], f["no"], len(f["shots"]))); sys.exit(0 if text(adat.read(sys.argv[1])) else 1)
    f = adat.read(sys.argv[1]); a = sys.argv[3:]; ok = dict(ellenor=lambda: text(f), rajz=lambda: draw(f), hang=lambda: text(f, False) and voice(f), ido=lambda: length(f), terv=lambda: text(f) and plan(f, a), kep=lambda: stills(f, a), csomag=lambda: text(f) and package(f, a), fogad=lambda: receive(f), vag=lambda: compose(f), film=lambda: film(f), kesz=lambda: deliver(f), allapot=lambda: state(f))[sys.argv[2]](); sys.exit(0 if ok else 1)
