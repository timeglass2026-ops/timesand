"""Publishes one video to every platform that is set up. No paid posting service.
TikTok has no free public API for unaudited apps, so it is done by hand from the dashboard (download + copy caption)."""
import os


def enabled():
    p = []
    if os.environ.get("YT_REFRESH_TOKEN"): p.append("youtube")
    if os.environ.get("META_PAGE_TOKEN") and os.environ.get("IG_USER_ID"): p.append("instagram")
    if os.environ.get("META_PAGE_TOKEN") and os.environ.get("FB_PAGE_ID"): p.append("facebook")
    return p


def texts(it):
    """anti-repetition (owner 2026-11-30): the description layout and tag order rotate per video"""
    import ismetles
    return ismetles.post_text(it)


def publish(it, mp4, platform):
    text, tags = texts(it)
    if platform == "youtube":
        import youtube
        return youtube.upload(mp4, f"{it['title']} #shorts", text + " #shorts", [h.lstrip("#") for h in it["hashtags"]])
    if platform == "instagram":
        import meta
        return meta.instagram(mp4, text)
    if platform == "facebook":
        import meta
        return meta.facebook(mp4, text, it["title"])
    raise ValueError(platform)
