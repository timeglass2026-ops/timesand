"""TikTok: uploads each finished video to the creator's TikTok INBOX as a draft (Content Posting API,
scope video.upload, free). TikTok sends a notification in the phone app; the owner adds the caption
(from the dashboard / notify message) and taps Post. Fully automatic public posting is not allowed
for own-account tools by TikTok's rules, so this is the most automatic free route.

Secrets: TIKTOK_CLIENT_KEY (variable), TIKTOK_CLIENT_SECRET (secret).
The refresh token rotates on every use and GitHub secrets cannot be updated from a workflow, so it is
stored ENCRYPTED in tiktok/token.enc (AES-256 via openssl, key = TIKTOK_CLIENT_SECRET).

  python pipeline/tiktok.py connect <code>   # one-time, from the "TikTok összekötés" workflow
  python pipeline/tiktok.py check            # prints OK / HIBA, never a token
"""
import json, math, os, subprocess, sys, urllib.parse, requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(ROOT, "tiktok", "token.enc")
API = "https://open.tiktokapis.com/v2"
REDIRECT = "https://timeglass2026-ops.github.io/timesand/tiktok.html"


def _ssl(args, data):
    env = dict(os.environ, TT_PASS=os.environ["TIKTOK_CLIENT_SECRET"])
    r = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-a", "-A",
                        "-pass", "env:TT_PASS"] + args, input=data, capture_output=True, env=env)
    if r.returncode:
        raise RuntimeError("TikTok token store: " + r.stderr.decode()[:200])
    return r.stdout


def _save(tok):
    os.makedirs(os.path.dirname(STORE), exist_ok=True)
    keep = {k: tok.get(k) for k in ("refresh_token", "open_id", "scope", "refresh_expires_in")}
    with open(STORE, "wb") as f:
        f.write(_ssl([], json.dumps(keep).encode()))


def _load():
    with open(STORE, "rb") as f:
        return json.loads(_ssl(["-d"], f.read().strip()))


def ready():
    return bool(os.environ.get("TIKTOK_CLIENT_KEY") and os.environ.get("TIKTOK_CLIENT_SECRET") and os.path.exists(STORE))


def _token_call(data):
    data = dict(data, client_key=os.environ["TIKTOK_CLIENT_KEY"], client_secret=os.environ["TIKTOK_CLIENT_SECRET"])
    r = requests.post(f"{API}/oauth/token/", data=data,
                      headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=60)
    j = r.json() if r.content else {}
    if r.status_code != 200 or "access_token" not in j:
        raise RuntimeError(f"TikTok login error {r.status_code}: {j.get('error')} {j.get('error_description', '')[:200]}")
    return j


def connect(code):
    j = _token_call({"code": urllib.parse.unquote(code.strip()), "grant_type": "authorization_code",
                     "redirect_uri": REDIRECT})
    _save(j)
    return j.get("scope", "")


def _access():
    j = _token_call({"grant_type": "refresh_token", "refresh_token": _load()["refresh_token"]})
    _save(j)  # refresh token rotates: keep the newest one
    return j["access_token"]


def upload(mp4):
    """Sends the video to the TikTok inbox as a draft. Returns a short status text."""
    tok = _access()
    size = os.path.getsize(mp4)
    MB = 1024 * 1024
    if size <= 64 * MB:
        chunk, count = size, 1
    else:  # 10 MB chunks, the last one takes the remainder (allowed up to 128 MB)
        chunk = 10 * MB
        count = size // chunk
    h = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"}
    r = requests.post(f"{API}/post/publish/inbox/video/init/", headers=h, timeout=60, json={
        "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": count}})
    j = r.json()
    if r.status_code != 200 or j.get("error", {}).get("code") not in (None, "ok"):
        raise RuntimeError(f"TikTok init error {r.status_code}: {json.dumps(j.get('error', j))[:300]}")
    url, pid = j["data"]["upload_url"], j["data"]["publish_id"]
    with open(mp4, "rb") as f:
        for i in range(count):
            start = i * chunk
            end = size - 1 if i == count - 1 else start + chunk - 1
            f.seek(start)
            part = f.read(end - start + 1)
            u = requests.put(url, data=part, timeout=900, headers={
                "Content-Type": "video/mp4", "Content-Length": str(len(part)),
                "Content-Range": f"bytes {start}-{end}/{size}"})
            if u.status_code not in (200, 201, 206):
                raise RuntimeError(f"TikTok upload error {u.status_code}: {u.text[:200]}")
    return f"piszkozat a TikTok appban (értesítés jön, felirat + Közzététel) [{pid}]"


def status(publish_id):
    """What TikTok knows about an upload (PROCESSING_UPLOAD / SEND_TO_USER_INBOX / FAILED + reason)."""
    tok = _access()
    r = requests.post(f"{API}/post/publish/status/fetch/", timeout=60, json={"publish_id": publish_id},
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"})
    j = r.json()
    return json.dumps({"http": r.status_code, "data": j.get("data"), "error": j.get("error")}, ensure_ascii=False)


def check():
    if not (os.environ.get("TIKTOK_CLIENT_KEY") and os.environ.get("TIKTOK_CLIENT_SECRET")):
        return "nincs beállítva"
    if not os.path.exists(STORE):
        return "HIÁNYZIK: még nincs összekötve (TikTok összekötés)"
    try:
        _access()
        return "OK (a kulcsok működnek)"
    except Exception as e:
        return "HIBA: " + str(e)[:160]


if __name__ == "__main__":
    if sys.argv[1:2] == ["connect"]:
        print("TikTok összekötve, engedélyek:", connect(sys.argv[2]))
    elif sys.argv[1:2] == ["status"]:
        print("TikTok feltöltés állapota:", status(sys.argv[2]))
    else:
        print("KULCSTESZT TikTok:", check())
