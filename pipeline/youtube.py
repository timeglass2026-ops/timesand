"""YouTube Shorts upload with the free YouTube Data API v3 (your own Google Cloud project).
Needs YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (see BEALLITAS.md)."""
import json, os, requests


def _token(token_env="YT_REFRESH_TOKEN"):
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ[token_env], "grant_type": "refresh_token"}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube login error {r.status_code}: {r.text[:300]}")
    return r.json()["access_token"]


def upload(mp4, title, description, tags, shorts=True, thumb_url=None, token_env="YT_REFRESH_TOKEN", lang="en"):
    """token_env = which channel: YT_REFRESH_TOKEN (Grandpa Knows) or YT_HU_REFRESH_TOKEN (the Hungarian channel)"""
    tok = _token(token_env)
    meta = {"snippet": {"title": title[:100], "description": description[:5000], "tags": tags[:15], "categoryId": "22",
                        "defaultLanguage": lang, "defaultAudioLanguage": lang},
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
