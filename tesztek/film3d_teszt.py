"""3D films: arrival in the studio, measurement, script check, 60 fps copies. python3 tesztek/film3d_teszt.py"""
import hashlib, os, pathlib, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
import film3d, github, kiadas, napi

tmp = tempfile.mkdtemp(); body = b"film" * 1000; saved, notes = [], []
github.repo = lambda: "a/b"
github.download = lambda url, p: (seen.append(url), pathlib.Path(p).write_bytes(body), p)[2]
github.upload_video = lambda p, name, ctype="video/mp4": "https://x/" + name
seen = []
src = {"commit": "a" * 40, "path": "kesz/f.mp4", "sha256": hashlib.sha256(body).hexdigest()}
new = lambda **k: dict({"key": "k-1", "version": 1, "title": "T", "caption": "c", "hashtags": ["a"], "format": "film3d", "status": "erkezik", "forras": dict(src)}, **k)


def approve(it):
    it["status"], it["when"] = "approved", "2027-01-01T12:30:00"
    return it["when"]


# a good film arrives and gets a slot; others stay untouched
a, other = new(), {"key": "k-2", "status": "approved"}
assert film3d.fogad([a, other], saved.append, approve, notes.append, tmp) == 1
assert a["status"] == "approved" and a["video_url"].endswith("k-1-v1.mp4") and "youtube" in a["platform_text"] and other == {"key": "k-2", "status": "approved"}
assert seen == [f"https://raw.githubusercontent.com/a/b/{'a' * 40}/kesz/f.mp4"]
# a damaged file never goes out; after MAX_TRIES the owner is told once
b = new(forras=dict(src, sha256="0" * 64))
for i in range(film3d.MAX_TRIES + 2):
    film3d.fogad([b], saved.append, approve, notes.append, tmp)
assert b["status"] == "hibas" and "video_url" not in b and len(notes) == 1
# a strange path is refused
c = new(forras=dict(src, path="../x.mp4")); film3d.fogad([c], saved.append, approve, notes.append, tmp)
assert c["status"] == "erkezik" and c["erkezes_hiba"] == 1

# a waiting film gets a new file: same slot, new version, phone copies made again; a damaged file changes nothing; what is out is not touched
w = lambda **k: new(status="approved", when="2027-01-01T12:30:00", video_url="old", video_sha="1", save_sha="2", csere=dict(src, version=2), **k)
d, e, g = w(), w(), w(published={"youtube": "x"}); e["csere"]["sha256"] = "0" * 64; m = len(notes)
assert film3d.csere([d, e, g], saved.append, notes.append, tmp) == 1
assert (d["version"], d["status"], d["when"], d["video_url"]) == (2, "approved", "2027-01-01T12:30:00", "https://x/k-1-v2.mp4") and not {"csere", "video_sha", "save_sha"} & set(d)
for i in range(film3d.MAX_TRIES + 2):
    film3d.csere([e], saved.append, notes.append, tmp)
assert (e["version"], e["video_url"], e["status"]) == (1, "old", "approved") and len(notes) == m + 1
assert g["video_url"] == "old" and "csere" not in g

# measurement: few films -> explore, enough films -> leans to the best theme, ratio to the old look
old = [dict(key=f"o{i}", format="film", title="o", v48=500, stayed=50, avg_pct=45) for i in range(8)]
def films(n): return [dict(key=f"n{i}", format="film3d", title=f"n{i}", v48=2000 if i % 2 else 600, stayed=70, avg_pct=60, title_shape="statement") for i in range(n)]
items = [dict(key=f"n{i}", tema3d="szulok" if i % 2 else "munka", nyitas="titok", helyszin="street") for i in range(9)]
d = film3d.build(old + films(2), items)
assert "Eddig 2 mért" in d["next_hu"][0] and d["compare"]["v48"] == {"uj": 1300, "regi": 500}
d = film3d.build(old + films(6), items)
assert "szulok" in d["next_hu"][0] and "tema3d" in d["next_rules"][0] and any("2.6x" in x for x in d["next_hu"]), d["next_hu"]
assert "| nézés 48 óra alatt | 1300 | 500 |" in film3d.report(d) and film3d.report(film3d.build([], []))

# script rules
ok = dict(title="t", tema3d="szulok", nyitas="szam", helyszin="porch", titles=[1], first_lines=[1], strongest="1", description="Invented story.",
          lines=[dict(say="My father kept one empty chair for nine years.", see="chair", opens="for whom?")] * 6)
assert film3d.script_problems(ok) == []
assert any("line 1" in x for x in film3d.script_problems(dict(ok, lines=[dict(ok["lines"][0], say="Do you know this chair?")] + ok["lines"][1:])))
assert any("at most 10" in x for x in film3d.script_problems(dict(ok, lines=[dict(ok["lines"][0], say="one two three four five six seven eight nine ten eleven")] + ok["lines"][1:])))

# the old engine stays quiet, 3D films count as new graphics and are never re-made by the old engine
assert napi.ONLY_3D and napi.is_new_graphics(a) and napi.kind_of(a) == "film3d"

# 60 fps films go out with 60, others with 30
for r in (60, 30):
    p = os.path.join(tmp, f"{r}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=s=108x192:r={r}:d=0.5", "-f", "lavfi", "-i", "sine=d=0.5", "-pix_fmt", "yuv420p", p], check=True)
    assert kiadas.fps(p) == r and f"fps={r}," in " ".join(kiadas.command(p, "o.mp4", "youtube"))
print("OK")
