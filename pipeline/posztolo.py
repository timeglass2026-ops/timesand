"""Publishes one video to every platform that is set up. No paid posting service.
TikTok: free API only allows inbox DRAFTS for own-account tools -> the video lands in the TikTok app,
the owner adds the caption and taps Post (pipeline/tiktok.py)."""
import os


def enabled():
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


def publish(it, mp4, platform):
    text, tags = texts(it)
    import kiadas   # owner 2026-12-09: Full HD, high-bitrate upload copy per platform
    mp4 = kiadas.for_platform(mp4, platform)
    if platform == "youtube":
        import youtube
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
