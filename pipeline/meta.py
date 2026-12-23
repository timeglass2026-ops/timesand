"""Instagram Reels + Facebook Page Reels with Meta's free Graph API (your own Meta app, your own Page).
Needs META_PAGE_TOKEN (long-lived Page token), FB_PAGE_ID, IG_USER_ID (see BEALLITAS.md)."""
import os, time, requests

V = os.environ.get("META_API_VERSION", "v25.0")
G = f"https://graph.facebook.com/{V}"


def _tok():
    return os.environ["META_PAGE_TOKEN"]


class PermanentError(RuntimeError):
    """The token or its permissions are wrong: trying again on the next run cannot help, the owner must renew the key."""


def _bad_key(r):
    """Graph API: 190 = invalid/expired token, 102 = session, 10 and 200-299 = missing permission."""
    try:
        e = r.json()["error"]
        code = int(e["code"])
    except Exception:
        return False
    return not e.get("is_transient") and (code in (10, 102, 190) or 200 <= code <= 299)


def _check(r, what):
    if r.status_code >= 300:
        kind = PermanentError if _bad_key(r) else RuntimeError
        raise kind(f"{what} error {r.status_code}: {r.text[:300]}")
    return r.json()


def _rupload(url, mp4):
    size = os.path.getsize(mp4)
    with open(mp4, "rb") as f:
        r = requests.post(url, headers={"Authorization": f"OAuth {_tok()}", "offset": "0", "file_size": str(size),
                                        "Content-Type": "application/octet-stream"}, data=f, timeout=900)
    return _check(r, "Meta upload")


def instagram(mp4, caption):
    ig = os.environ["IG_USER_ID"]
    c = _check(requests.post(f"{G}/{ig}/media", params={"access_token": _tok()},
                             data={"media_type": "REELS", "upload_type": "resumable", "caption": caption[:2200],
                                   "share_to_feed": "true", "is_ai_generated": "true"}, timeout=60), "Instagram container")
    _rupload(c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{V}/{c['id']}", mp4)
    for _ in range(60):  # wait for processing (max ~10 min)
        st = _check(requests.get(f"{G}/{c['id']}", params={"fields": "status_code,status", "access_token": _tok()}, timeout=60), "Instagram status")
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram processing failed: {st.get('status')}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram processing timed out (10 min); the next run tries again")
    p = _check(requests.post(f"{G}/{ig}/media_publish", data={"creation_id": c["id"], "access_token": _tok()}, timeout=60), "Instagram publish")
    try:
        link = requests.get(f"{G}/{p['id']}", params={"fields": "permalink", "access_token": _tok()}, timeout=60).json().get("permalink")
    except Exception:
        link = None
    return link or f"https://www.instagram.com/ (media {p['id']})"


def facebook(mp4, description, title):
    page = os.environ["FB_PAGE_ID"]
    s = _check(requests.post(f"{G}/{page}/video_reels", json={"upload_phase": "start", "access_token": _tok()}, timeout=60), "Facebook start")
    _rupload(s.get("upload_url") or f"https://rupload.facebook.com/video-upload/{V}/{s['video_id']}", mp4)
    _check(requests.post(f"{G}/{page}/video_reels", params={
        "access_token": _tok(), "video_id": s["video_id"], "upload_phase": "finish", "video_state": "PUBLISHED",
        "description": description[:2000], "title": title[:100]}, timeout=120), "Facebook publish")
    return f"https://www.facebook.com/reel/{s['video_id']}"
