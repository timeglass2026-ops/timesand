"""YouTube Shorts upload with the free YouTube Data API v3 (your own Google Cloud project).
Needs YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (see BEALLITAS.md)."""
import json, os, requests


def _token():
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube login error {r.status_code}: {r.text[:300]}")
    return r.json()["access_token"]


def upload(mp4, title, description, tags, shorts=True, thumb_url=None):
    tok = _token()
    meta = {"snippet": {"title": title[:100], "description": description[:5000], "tags": tags[:15], "categoryId": "22",
                        "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": {"privacyStatus": os.environ.get("YT_PRIVACY", "public"), "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    size = os.path.getsize(mp4)
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)},
                      data=json.dumps(meta), timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube start error {r.status_code}: {r.text[:300]}")
    with open(mp4, "rb") as f:
        r2 = requests.put(r.headers["Location"], headers={"Authorization": f"Bearer {tok}", "Content-Type": "video/mp4"},
                          data=f, timeout=900)
    if r2.status_code not in (200, 201):
        raise RuntimeError(f"YouTube upload error {r2.status_code}: {r2.text[:300]}")
    vid = r2.json()["id"]
    if thumb_url:                     # custom thumbnail (needs a verified channel; the video stays up if this fails)
        try:
            img = requests.get(thumb_url, timeout=120).content
            r3 = requests.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}&uploadType=media",
                               headers={"Authorization": f"Bearer {tok}", "Content-Type": "image/png"}, data=img, timeout=120)
            if r3.status_code != 200:
                print("thumbnail kihagyva:", r3.status_code, r3.text[:200])
        except Exception as e:
            print("thumbnail kihagyva:", e)
    return ("https://youtube.com/shorts/" if shorts else "https://youtu.be/") + vid


def _norm(t):
    import re
    return re.sub(r"[^a-z0-9]+", " ", str(t).lower()).strip()


def find_by_title(title, pages=3):
    """The owner uploads some videos from the phone app (with a trending sound). Find it on the channel by its title,
    scheduled/private ones included (the uploads list shows them to the owner's own token). Returns the Shorts URL or None."""
    tok = _token()
    h = {"Authorization": f"Bearer {tok}"}
    r = requests.get("https://www.googleapis.com/youtube/v3/channels", headers=h,
                     params={"part": "contentDetails", "mine": "true"}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube channel error {r.status_code}: {r.text[:300]}")
    uploads = r.json()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    want, page = _norm(title), None
    for _ in range(pages):
        params = {"part": "snippet", "playlistId": uploads, "maxResults": 50}
        if page:
            params["pageToken"] = page
        r = requests.get("https://www.googleapis.com/youtube/v3/playlistItems", headers=h, params=params, timeout=60)
        if r.status_code != 200:
            raise RuntimeError(f"YouTube list error {r.status_code}: {r.text[:300]}")
        d = r.json()
        for x in d.get("items", []):
            sn = x["snippet"]
            got = _norm(sn.get("title", ""))
            if got and (got == want or (len(want) > 12 and (want in got or got in want))):
                return "https://youtube.com/shorts/" + sn["resourceId"]["videoId"]
        page = d.get("nextPageToken")
        if not page:
            break
    return None
