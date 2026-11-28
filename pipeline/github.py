"""GitHub helpers for the workflows (GITHUB_TOKEN + GITHUB_REPOSITORY are set by GitHub Actions).
Videos are stored as assets of one release ("videok"), so the dashboard can play them and the
publisher can download them. Notifications are comments on one issue: the GitHub app pushes them to your phone."""
import datetime as dt, os, requests

API = os.environ.get("GH_API", "https://api.github.com")
TAG = "videok"
import json, pathlib
try:
    _APP = json.loads((pathlib.Path(__file__).resolve().parent.parent / "config.json").read_text(encoding="utf-8")).get("app_name", "Studio")
except Exception:
    _APP = "Studio"
ISSUE_TITLE = f"{_APP} értesítések"


def repo():
    return os.environ["GITHUB_REPOSITORY"]


def _h(extra=None):
    h = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json",
         "X-GitHub-Api-Version": "2022-11-28"}
    h.update(extra or {})
    return h


def _ok(r, what):
    if r.status_code >= 300:
        raise RuntimeError(f"GitHub {what} {r.status_code}: {r.text[:300]}")
    return r.json() if r.text else {}


def panel_url():
    owner, name = repo().split("/")
    return f"https://{owner.lower()}.github.io/{name}/"


def _release():
    r = requests.get(f"{API}/repos/{repo()}/releases/tags/{TAG}", headers=_h(), timeout=60)
    if r.status_code == 200:
        return r.json()
    return _ok(requests.post(f"{API}/repos/{repo()}/releases", headers=_h(), timeout=60, json={
        "tag_name": TAG, "name": "Videók (automatikus tároló)", "body": "A napi videók tárolója. Ne töröld.",
        "prerelease": True}), "create release")


def upload_video(path, name):
    rel = _release()
    for a in rel.get("assets", []):  # same name again (re-run): replace
        if a["name"] == name:
            requests.delete(f"{API}/repos/{repo()}/releases/assets/{a['id']}", headers=_h(), timeout=60)
    up = rel["upload_url"].split("{")[0]
    with open(path, "rb") as f:
        a = _ok(requests.post(up, params={"name": name}, headers=_h({"Content-Type": "video/mp4"}), data=f, timeout=600), "upload")
    return a["browser_download_url"]


def cleanup(days=21):
    """Delete video files older than `days` (posted ones are already on the platforms)."""
    rel = _release(); limit = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    for a in rel.get("assets", []):
        if dt.datetime.fromisoformat(a["created_at"].replace("Z", "+00:00")) < limit:
            requests.delete(f"{API}/repos/{repo()}/releases/assets/{a['id']}", headers=_h(), timeout=60)


def download(url, path):
    r = requests.get(url, timeout=600, allow_redirects=True)
    r.raise_for_status()
    with open(path, "wb") as f:
        f.write(r.content)
    return path


def notify(text):
    """Comment on the notification issue (created on first use). Never fails the run."""
    try:
        r = requests.get(f"{API}/repos/{repo()}/issues", headers=_h(), params={"state": "open", "labels": "ertesites"}, timeout=60)
        issues = [i for i in (r.json() if r.status_code == 200 else []) if i.get("title") == ISSUE_TITLE]
        if issues:
            num = issues[0]["number"]
        else:
            num = _ok(requests.post(f"{API}/repos/{repo()}/issues", headers=_h(), timeout=60, json={
                "title": ISSUE_TITLE, "labels": ["ertesites"],
                "body": f"Ide jönnek az értesítések. Irányítópult: {panel_url()}"}), "create issue")["number"]
        _ok(requests.post(f"{API}/repos/{repo()}/issues/{num}/comments", headers=_h(), timeout=60,
                          json={"body": text + f"\n\n👉 [Irányítópult]({panel_url()})"}), "comment")
    except Exception as e:
        print("értesítés nem ment ki:", e)
