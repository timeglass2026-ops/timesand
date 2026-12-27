"""Offline test of napi.sync_latest: a run that waited in the queue must see the newest main, also when the key test
has just rotated the TikTok token; the new token must survive, other local changes must stop the sync.
    python3 tesztek/szinkron_teszt.py"""
import os, pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "pipeline"))
import napi


def git(cwd, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],
                   cwd=cwd, check=True, capture_output=True)


def case(token=None, item=None):
    """-> (item, token) in the stale checkout after the sync; main has item 'posted' and token 'main-uj'."""
    with tempfile.TemporaryDirectory() as t:
        src, run = pathlib.Path(t, "src"), pathlib.Path(t, "run")
        src.mkdir(); git(src, "init", "-q", "-b", "main")
        for d in ("tiktok", "varolista"):
            (src / d).mkdir()
        tok, it = "tiktok/token.enc", "varolista/a.json"
        (src / tok).write_text("regi"); (src / it).write_text("approved")
        git(src, "add", "."); git(src, "commit", "-qm", "1")
        git(t, "clone", "-q", str(src), str(run))
        git(src, "branch", "mellekag")               # another branch: the state-saving `git pull` must not download it
        (src / tok).write_text("main-uj"); (src / it).write_text("posted")
        git(src, "commit", "-qam", "2")
        if token: (run / tok).write_text(token)
        if item: (run / it).write_text(item)
        (run / "kokoro").mkdir(); (run / "kokoro/m.bin").write_text("x")     # untracked: must not matter
        napi.ROOT = run
        napi.sync_latest()
        git(run, "fetch")
        refs = subprocess.run(["git", "branch", "-r"], cwd=run, capture_output=True, text=True).stdout
        assert "origin/main" in refs and "mellekag" not in refs, "the later git pull must fetch main only"
        slow = subprocess.run(["git", "config", "http.lowSpeedTime"], cwd=run, capture_output=True, text=True).stdout
        assert slow.strip() == "60", "a stalled download must time out"
        return (run / it).read_text(), (run / tok).read_text()


os.environ["GITHUB_ACTIONS"] = "true"
assert case() == ("posted", "main-uj"), "clean checkout must move to main"
assert case(token="most-forgatott") == ("posted", "most-forgatott"), "rotated token: sync AND keep the new token"
assert case(item="helyi") == ("helyi", "regi"), "other local change: no reset"
assert case(token="most-forgatott", item="helyi") == ("helyi", "most-forgatott"), "mixed change: no reset"
print("szinkron_teszt: OK")
