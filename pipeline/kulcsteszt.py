"""Checks the posting keys WITHOUT posting anything: YouTube token refresh, Meta page token.
Prints only OK / HIBA per platform, never a key. Runs as a step of the dashboard workflow."""
import os, sys, requests
sys.path.insert(0, os.path.dirname(__file__))


def youtube(token_env="YT_REFRESH_TOKEN"):
    if not os.environ.get(token_env):
        return "nincs beállítva"
    miss = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET") if not os.environ.get(k)]
    if miss:
        return "HIÁNYZIK: " + ", ".join(miss)
    try:
        import youtube as yt
        tok = yt._token(token_env)
        try:                                   # which channel the key posts to (needs youtube.readonly)
            r = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                             headers={"Authorization": f"Bearer {tok}"}, timeout=60)
            name = r.json()["items"][0]["snippet"]["title"]
        except Exception:
            name = "?"
        return f"OK ({name})"
    except Exception as e:
        msg = str(e)
        if "invalid_client" in msg: return "HIBA: a Client ID vagy a Client secret rossz"
        if "invalid_grant" in msg: return "HIBA: a refresh token rossz vagy lejárt"
        return "HIBA: " + msg[:120]


def meta():
    t = os.environ.get("META_PAGE_TOKEN")
    if not t:
        return "nincs beállítva"
    r = requests.get("https://graph.facebook.com/v21.0/me", params={"access_token": t, "fields": "id,name"}, timeout=30)
    return "OK (" + r.json().get("name", "?") + ")" if r.status_code == 200 else "HIBA: " + r.json().get("error", {}).get("message", "")[:120]


def analytics():
    """owner 2026-12-10 (learn after every video): can the analyzer read the YouTube statistics? Prints the real
    reason (API switched off / missing right) and the rights of the key by name, never the key."""
    if not (os.environ.get("YT_ANALYTICS_REFRESH_TOKEN") or os.environ.get("YT_REFRESH_TOKEN")):
        return "nincs beállítva"
    try:
        import datetime as dt, elemzo
        tok = elemzo._token()
        sc = elemzo.token_scopes(tok)
        today = dt.date.today()
        r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers={"Authorization": f"Bearer {tok}"},
                         params={"ids": "channel==MINE", "startDate": (today - dt.timedelta(days=7)).isoformat(),
                                 "endDate": today.isoformat(), "metrics": "views"}, timeout=60)
        if r.status_code == 200:
            return "OK (a statisztika olvasható)"
        return "HIBA: " + elemzo.google_reason(r) + (" | jogok: " + ", ".join(sc) if sc else "")
    except Exception as e:
        return "HIBA: " + str(e)[:160]


if __name__ == "__main__":
    res = {"youtube": youtube(), "youtube_hu": youtube("YT_HU_REFRESH_TOKEN")}
    print("KULCSTESZT YouTube:", res["youtube"])
    print("KULCSTESZT YouTube magyar:", res["youtube_hu"])
    import json                                # no key in it, only OK/HIBA + channel name; read by Claude (logs are not)
    with open(os.path.join(os.path.dirname(__file__), "..", "varolista", "_kulcsteszt.json"), "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("KULCSTESZT YouTube-statisztika:", analytics())
    print("KULCSTESZT Facebook/Instagram:", meta())
    import tiktok
    print("KULCSTESZT TikTok:", tiktok.check())
