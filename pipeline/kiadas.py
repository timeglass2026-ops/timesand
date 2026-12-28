"""Full HD (and better) upload copies, one per platform (owner 2026-12-09: "very bad quality, Full HD everywhere").

The rendered master is a clean 1080x1920 file, but flat dark graphics compress to only ~2 Mbit/s, and every
platform re-encodes again: low-bitrate sources come out blocky / banded in the dark gradients.
So before each upload we make a high-bitrate copy that the platforms treat as a high-quality source:
- YouTube: upscaled to 1440x2560 (2K). YouTube then also builds its 1440p VP9/AV1 streams, which have a much
  higher bitrate; phones playing 1080p get a visibly sharper picture.
- Facebook / Instagram Reels: 1080x1920 at ~12 Mbit/s (above that Meta just compresses harder).
- TikTok: 1080x1920 at ~15 Mbit/s (same as the hand-made "-HQ.mp4" files).
Landscape (16:9 long) sources keep 16:9: YouTube 2560x1440, others 1920x1080; over 2 min max 16 Mbit/s.
All: H.264 High, 30 fps (60 when the film itself has 60: the 3D films, 2026-12-28), 1 s keyframes, BT.709, AAC 320k 48 kHz, faststart.
If ffmpeg is missing or fails, the master is uploaded unchanged (never blocks a post)."""
import os
import shutil
import subprocess

PROFILES = {
    "youtube":   {"w": 1440, "h": 2560, "rate": 24},
    "facebook":  {"w": 1080, "h": 1920, "rate": 12},
    "instagram": {"w": 1080, "h": 1920, "rate": 12},
    "tiktok":    {"w": 1080, "h": 1920, "rate": 15},
}


def _ffmpeg():
    if shutil.which("ffmpeg"):
        return True
    if os.environ.get("GITHUB_ACTIONS"):   # the light publishing job does not install it up front
        subprocess.run("sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg", shell=True, timeout=600)
    return bool(shutil.which("ffmpeg"))


def probe(src):
    """(width, height, seconds) of the source; (1080, 1920, 60) if ffprobe can't tell."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", src],
                           capture_output=True, text=True, timeout=60).stdout.split()
        return int(r[0]), int(r[1]), float(r[2])
    except Exception:
        return 1080, 1920, 60.0


def fps(src):
    """60 for a film made with 60 pictures a second (owner 2026-12-27: smooth motion), else 30"""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate",
                            "-of", "default=nw=1:nk=1", src], capture_output=True, text=True, timeout=60).stdout.strip()
        a, b = r.split("/")
        return 60 if float(a) / float(b) > 45 else 30
    except Exception:
        return 30


def command(src, out, platform):
    p = dict(PROFILES[platform])
    r = p["rate"]
    w, h, secs = probe(src)
    preset, f = "slow", fps(src)
    if w > h:   # 16:9 long video (WHAT IF --long, 2026-12-11): same quality, landscape frame
        p["w"], p["h"] = p["h"], p["w"]
    if secs > 120:   # long videos: keep the file and the encode time sane on the 2-core runner
        r = min(r, 16)
        preset = "medium"
    return ["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-map", "0:v:0", "-map", "0:a:0",
            "-vf", f"scale={p['w']}:{p['h']}:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709,fps={f},format=yuv420p",
            "-c:v", "libx264", "-preset", preset, "-profile:v", "high", "-level", "5.1",
            "-b:v", f"{r}M", "-minrate", f"{int(r * 0.8)}M", "-maxrate", f"{int(r * 1.25)}M", "-bufsize", f"{r * 2}M",
            "-x264-params", "aq-mode=3:aq-strength=1.0:deblock=-1,-1",
            "-g", str(f), "-keyint_min", str(f), "-sc_threshold", "0", "-bf", "2",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", out]


def for_platform(mp4, platform):
    """Path of the upload copy for this platform (made once, reused by retries)."""
    if platform not in PROFILES:
        return mp4
    out = f"{os.path.splitext(mp4)[0]}-{platform}-hd.mp4"
    if os.path.exists(out) and os.path.getsize(out) > 0 and os.path.getmtime(out) >= os.path.getmtime(mp4):
        return out
    try:
        if not _ffmpeg():
            print("ffmpeg nincs: az eredeti fájl megy fel", platform)
            return mp4
        subprocess.run(command(mp4, out + ".tmp.mp4", platform), check=True, timeout=1800)
        os.replace(out + ".tmp.mp4", out)
        print(f"{platform} HD másolat: {os.path.getsize(out) / 1e6:.1f} MB")
        return out
    except Exception as e:
        print("HD másolat kihagyva:", platform, e)
        return mp4
