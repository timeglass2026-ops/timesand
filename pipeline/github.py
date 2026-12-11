"""GitHub helpers for the workflows (GITHUB_TOKEN + GITHUB_REPOSITORY are set by GitHub Actions).
Videos are stored as assets of one release ("videok"), so the dashboard can play them and the
publisher can download them. Notifications are comments on one issue: the GitHub app pushes them to your phone."""
import datetime as dt, os, time, requests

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


def _req(method, url, **kw):
    """GitHub call with 4 tries on network errors, 5xx and rate limits (uploads rewind their file)."""
    for i in range(4):
        try:
            if hasattr(kw.get("data"), "seek"):
                kw["data"].seek(0)
            r = getattr(requests, method)(url, **kw)
            if r.status_code < 500 and r.status_code != 429:
                return r
        except requests.RequestException as e:
            if i == 3:
                raise
        if i < 3:
            time.sleep(3 * (i + 1) ** 2)
    return r


def _ok(r, what):
    if r.status_code >= 300:
        raise RuntimeError(f"GitHub {what} {r.status_code}: {r.text[:300]}")
    return r.json() if r.text else {}


def panel_url():
    owner, name = repo().split("/")
    return f"https://{owner.lower()}.github.io/{name}/"


def _release():
    r = _req("get", f"{API}/repos/{repo()}/releases/tags/{TAG}", headers=_h(), timeout=60)
    if r.status_code != 404:
        return _ok(r, "release")
    return _ok(_req("post", f"{API}/repos/{repo()}/releases", headers=_h(), timeout=60, json={
        "tag_name": TAG, "name": "Videók (automatikus tároló)", "body": "A napi videók tárolója. Ne töröld.",
        "prerelease": True}), "create release")


def _assets(rid):
    out, page = [], 1
    while True:
        r = _req("get", f"{API}/repos/{repo()}/releases/{rid}/assets", headers=_h(), params={"per_page": 100, "page": page}, timeout=60)
        got = _ok(r, "list assets")
        out += got
        if len(got) < 100:
            return out
        page += 1


def upload_video(path, name, ctype="video/mp4"):
    rel = _release()
    for a in _assets(rel["id"]):  # same name again (re-run): replace
        if a["name"] == name:
            _req("delete", f"{API}/repos/{repo()}/releases/assets/{a['id']}", headers=_h(), timeout=60)
    up = rel["upload_url"].split("{")[0]
    for attempt in range(2):
        with open(path, "rb") as f:
            r = _req("post", up, params={"name": name}, headers=_h({"Content-Type": ctype}), data=f, timeout=600)
        if r.status_code == 422 and attempt == 0:  # a retried upload already arrived: replace it
            for a in _assets(rel["id"]):
                if a["name"] == name:
                    _req("delete", f"{API}/repos/{repo()}/releases/assets/{a['id']}", headers=_h(), timeout=60)
            continue
        return _ok(r, "upload")["browser_download_url"]


FILES_BRANCH = "videofajlok"


def store_for_player(path, name, keep=()):
    """Also store the MP4 as a git blob on a separate branch that holds only the videos still needed.
    Release downloads are 'application/octet-stream' attachments, which iPhones refuse to play; the dashboard
    loads this blob through the GitHub API instead and plays it as video/mp4. Returns the blob sha.
    The branch always gets one parentless commit, so old videos don't pile up in the history."""
    import base64
    with open(path, "rb") as f:
        b = _ok(_req("post", f"{API}/repos/{repo()}/git/blobs", headers=_h(), timeout=600,
                     json={"content": base64.b64encode(f.read()).decode(), "encoding": "base64"}), "blob")["sha"]
    entries = []
    r = _req("get", f"{API}/repos/{repo()}/git/ref/heads/{FILES_BRANCH}", headers=_h(), timeout=60)
    exists = r.status_code == 200
    if exists:
        commit = _ok(_req("get", r.json()["object"]["url"], headers=_h(), timeout=60), "commit")
        tree = _ok(_req("get", commit["tree"]["url"], headers=_h(), timeout=60), "tree")
        entries = [{"path": e["path"], "mode": "100644", "type": "blob", "sha": e["sha"]}
                   for e in tree.get("tree", []) if e["type"] == "blob" and e["path"] in set(keep) and e["path"] != name]
    entries.append({"path": name, "mode": "100644", "type": "blob", "sha": b})
    t = _ok(_req("post", f"{API}/repos/{repo()}/git/trees", headers=_h(), timeout=60, json={"tree": entries}), "tree")["sha"]
    c = _ok(_req("post", f"{API}/repos/{repo()}/git/commits", headers=_h(), timeout=60,
                 json={"message": f"Videófájlok a pulthoz ({len(entries)} db)", "tree": t, "parents": []}), "commit")["sha"]
    if exists:
        _ok(_req("patch", f"{API}/repos/{repo()}/git/refs/heads/{FILES_BRANCH}", headers=_h(), timeout=60, json={"sha": c, "force": True}), "ref")
    else:
        _ok(_req("post", f"{API}/repos/{repo()}/git/refs", headers=_h(), timeout=60, json={"ref": f"refs/heads/{FILES_BRANCH}", "sha": c}), "ref")
    return b


def cleanup(days=21, keep=()):
    """Delete video files older than `days`, except the ones still waiting to be posted (`keep`)."""
    rel = dict(_release()); rel["assets"] = _assets(rel["id"]); limit = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    for a in rel.get("assets", []):
        if a["name"] not in keep and dt.datetime.fromisoformat(a["created_at"].replace("Z", "+00:00")) < limit:
            _req("delete", f"{API}/repos/{repo()}/releases/assets/{a['id']}", headers=_h(), timeout=60)


def download(url, path):
    r = _req("get", url, timeout=600, allow_redirects=True)
    r.raise_for_status()
    with open(path, "wb") as f:
        f.write(r.content)
    return path


def notify(text):
    """Comment on the notification issue (created on first use). Never fails the run."""
    try:
        r = _req("get", f"{API}/repos/{repo()}/issues", headers=_h(), params={"state": "open", "labels": "ertesites"}, timeout=60)
        issues = [i for i in _ok(r, "issues") if i.get("title") == ISSUE_TITLE]  # on error: skip, never a second issue
        if issues:
            num = issues[0]["number"]
        else:
            num = _ok(_req("post", f"{API}/repos/{repo()}/issues", headers=_h(), timeout=60, json={
                "title": ISSUE_TITLE, "labels": ["ertesites"],
                "body": f"Ide jönnek az értesítések. Irányítópult: {panel_url()}"}), "create issue")["number"]
        _ok(_req("post", f"{API}/repos/{repo()}/issues/{num}/comments", headers=_h(), timeout=60,
                          json={"body": text + f"\n\n👉 [Irányítópult]({panel_url()})"}), "comment")
    except Exception as e:
        print("értesítés nem ment ki:", e)
