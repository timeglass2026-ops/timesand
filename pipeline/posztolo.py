"""Publishes one video to every platform that is set up. No paid posting service.
TikTok: free API only allows inbox DRAFTS for own-account tools -> the video lands in the TikTok app,
the owner adds the caption and taps Post (pipeline/tiktok.py)."""
import json, os, pathlib

CONFIG = pathlib.Path(__file__).resolve().parent.parent / "config.json"


def manual():
    """Owner 2026-12-11: "ütemezd be előre, és én teszek alájuk zenét". Trending sounds are copyrighted and can only be
    added inside the platform's own app, and YouTube can't add one to a Short after upload. So these platforms are NOT
    auto-posted: the studio gives the owner a no-music file + title/description + time, the owner uploads it from the
    phone app with a trending sound and schedules it there. config.json "kezi_zene" lists them."""
    try:
        return list(json.loads(CONFIG.read_text()).get("kezi_zene", []))
    except Exception:
        return []


def enabled():
    """Platforms the pipeline posts to by itself (the owner's manual ones left out)."""
    m = set(manual())
    return [p for p in configured() if p not in m]


def configured():
    p = []
    if os.environ.get("YT_REFRESH_TOKEN"): p.append("youtube")
    if os.environ.get("META_PAGE_TOKEN") and os.environ.get("IG_USER_ID"): p.append("instagram")
    if os.environ.get("META_PAGE_TOKEN") and os.environ.get("FB_PAGE_ID"): p.append("facebook")
    import tiktok
    if tiktok.ready(): p.append("tiktok")
    return p


def texts(it):
    """anti-repetition (owner 2026-11-30): the description layout and tag order rotate per video"""
    import ismetles
    return ismetles.post_text(it)


def audio_streams(mp4):
    import subprocess
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                            "-of", "csv=p=0", mp4], capture_output=True, text=True, timeout=60)
        return len([x for x in r.stdout.split() if x.strip()])
    except Exception:
        return 1


def platform_copy(mp4, platform):
    """Videos carry 2 audio tracks: 1 = full mix, 2 = voice + sound effects WITHOUT music.
    Owner 2026-12-10: on TikTok the owner adds the music, so the TikTok copy gets track 2;
    every other platform gets only track 1 (no confusing second track). Old single-track videos go as they are."""
    import subprocess
    if audio_streams(mp4) < 2:
        if platform == "tiktok":
            print("TikTok: ez a videó még régi (egy hangsáv), zenével megy")
        return mp4
    a = "0:a:1" if platform == "tiktok" else "0:a:0"
    out = mp4[:-4] + ("-tiktok.mp4" if platform == "tiktok" else "-1sav.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-map", "0:v", "-map", a, "-c", "copy",
                    "-disposition:a:0", "default", "-movflags", "+faststart", out], check=True, timeout=300)
    return out


def nomusic_copy(mp4):
    """Full-quality copy with only the voice + sound-effects track (for the owner's own trending sound).
    None for old single-track videos: their music can't be taken out."""
    import subprocess
    if audio_streams(mp4) < 2:
        return None
    out = mp4[:-4] + "-zene-nelkul.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-map", "0:v", "-map", "0:a:1", "-c", "copy",
                    "-disposition:a:0", "default", "-movflags", "+faststart", out], check=True, timeout=300)
    return out


def youtube_text(it):
    """Title + description exactly as the automatic YouTube upload used them (the owner copies these in the app)."""
    text, _ = texts(it)
    return {"title": it["title"][:100], "description": (text + " #shorts")[:5000]}


def publish(it, mp4, platform):
    text, tags = texts(it)
    mp4 = platform_copy(mp4, platform)
    if platform == "youtube":
        import youtube
        if it.get("long"):            # 16:9 What if video (2026-12-11): normal video + our thumbnail, no #shorts
            return youtube.upload(mp4, it["title"], text, [h.lstrip("#") for h in it["hashtags"]],
                                  shorts=False, thumb_url=it.get("thumb_url"))
        return youtube.upload(mp4, it["title"], text + " #shorts", [h.lstrip("#") for h in it["hashtags"]])
    if platform == "instagram":
        import meta
        return meta.instagram(mp4, text)
    if platform == "facebook":
        import meta
        return meta.facebook(mp4, text, it["title"])
    if platform == "tiktok":
        import tiktok
        return tiktok.upload(mp4)
    raise ValueError(platform)


if __name__ == "__main__":   # python pipeline/posztolo.py tiktok video.mp4 -> video-tiktok.mp4 (no music, for manual upload)
    import sys
    print(nomusic_copy(sys.argv[2]) if sys.argv[1] == "zenetlen" else platform_copy(sys.argv[2], sys.argv[1]))
