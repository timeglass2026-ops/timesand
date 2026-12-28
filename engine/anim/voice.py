"""anim.voice: Grandpa's narration, made to FLOW.

Owner of this module: the voice thread "Grandpa hangjának tökéletesítése" (from 2026-12-14). film.py uses
lines() (or line()), pause_after() and chain(); see the bottom of this docstring.

FROM 2026-12-23 THE CHANNEL VOICE IS LIFELIKE: preset "oldmoney" (owner pick "2es", no. 2 "Old money úr" of the
lifelike menu) speaks through anim/voice_qwen.py (a Qwen3-TTS clone of the exact menu clip), with the same API and a
clean chain. Everything below describes the Kokoro engine, still used by the other presets and as the fallback when
the lifelike model can't run (no torch / qwen-tts / model files): then the log says "ÉLETHŰ HANG NEM MENT".

Owner 2026-12-14: "Még mindig akadozik a hang, legyen egybecsengő folyamatos beszéd, ne ilyen robotszerű" and "a
hangszín se olyan gangszteres maffiás" -> one continuous, flowing speech in a deep, calm mob-boss voice.
Owner 2026-12-11: "miért recseg" -> never crackle, creak, grit or clipping. Smoky = soft breath, nothing else.

Why it used to be choppy: every line was a separate TTS call, padded, loudness-normalised on its own and placed
with ~1 s of dead air around it. Each line started cold (fresh intonation, new level, new tone).

How it works now:
  * ONE PASS: all the lines of a film are spoken by the model as one text (windows of <= 500 phonemes, split
    only between lines), so the intonation runs on from sentence to sentence. Then the audio is cut back into
    one clip per shot at the model's own pauses, and the gap the model left is reported (`gaps`), so the film
    puts the clips back exactly as spoken (plus a slower, deliberate pause where the preset wants one).
  * PROSODY CONTROLS INSIDE THE MODEL: Kokoro's graph is patched once (kokoro-v1.0-tg.onnx, made from the
    original next to it) so the pitch line can be lowered and widened inside the vocoder (no pitch-shift
    artefacts = no robot) and any phoneme can be slowed down (mood tempo, deliberate punchlines).
  * VOICE = two blends: "prosody" (how he talks: pitch line, rhythm) and "timbre" (what the voice sounds like).
    Kokoro's style vector has one half for each.
  * ONE CHAIN over the whole narration: chest EQ, soft de-ess, close-mic compression, a small dark room
    (convolution, no comb-filter echo), one level. No per-line loudness jumps; the room tail bridges the pauses.

API (film.py):
    got = voice.lines(texts, preset=None, moods=None, cache=None)  # list: float32 24 kHz clip per text (None = silent)
    got.gaps[i]   natural pause after clip i (s), use it instead of pause_after() when present
    got.words[i]  [(word, t0, t1)] inside clip i (s from the clip start) -> word-synced captions
    voice.line(text, preset, mood, speed, cache, seed)              # one clip
    voice.pause_after(text)                                         # gap after a line (looks up the last lines())
    voice.chain(track_24k, preset) -> float32 44.1 kHz, same timing
    voice.sample(text_or_lines, out_wav, preset)                    # listening test
"""
import hashlib
import json
import os
import pickle
import re
import subprocess
import tempfile

import numpy as np

KSR = 24000          # Kokoro sample rate
OUT_SR = 44100
VERSION = 7          # bump when the sound changes (cache keys)
MAX_TOK = 500        # Kokoro context is 510 phonemes; leave room for the pads

# prosody / timbre = Kokoro style blends, speed = tempo, pitch = F0 scale inside the vocoder, spread = how far the
# pitch line moves (1 = as the model says, >1 = more lively, <1 = flatter), husk = soft breath layer,
# accent = 0 plain American, 1 a hint of New York (non-rhotic, -in'), 2 + "dese/dose" on the little words,
# pause = extra seconds after a line ending in that mark (on top of the model's own pause).
_BOSS_P = [("am_onyx", 0.5), ("am_michael", 0.5)]                    # how he talks: low, measured
_BOSS_T = [("am_onyx", 0.7), ("bm_george", 0.3)]                     # what he sounds like: deep, dark, chesty
_PAUSE = {".": 0.16, "?": 0.20, "!": 0.10, "…": 0.60, ",": 0.02, ":": 0.10, ";": 0.10}   # Kokoro barely pauses at "…"
PRESETS = {
    # the deep American boss. Low (~77 Hz), slow, calm, a little husky, never shouting.
    "boss": {"prosody": _BOSS_P, "timbre": _BOSS_T, "lang": "en-us", "speed": 0.84, "pitch": 0.78, "spread": 1.5,
             "husk": 0.15, "accent": 0, "pause": _PAUSE},
    # the same boss from the old neighbourhood: a hint of New York ("dat", "dis", non-rhotic, -in')
    "boss_ny": {"prosody": _BOSS_P, "timbre": _BOSS_T, "lang": "en-us", "speed": 0.84, "pitch": 0.78, "spread": 1.5,
                "husk": 0.15, "accent": 2, "pause": _PAUSE},
    # older and heavier: the Don. Slower, smokier, long deliberate pauses (owner: "nem tetszik", 2026-12-15).
    "don": {"prosody": [("am_michael", 0.7), ("bm_george", 0.3)], "timbre": [("am_onyx", 0.8), ("bm_george", 0.2)],
            "lang": "en-us", "speed": 0.82, "pitch": 0.66, "spread": 1.35, "husk": 0.25, "accent": 1,
            "pause": {".": 0.22, "?": 0.25, "!": 0.12, "…": 0.70, ",": 0.04, ":": 0.12, ";": 0.12}},
    # British gangster: calm, cold, deliberate (the owner liked the deep British voice on 2026-12-10)
    "shelby": {"prosody": [("bm_george", 0.55), ("bm_lewis", 0.45)],
               "timbre": [("bm_lewis", 0.45), ("bm_george", 0.35), ("am_onyx", 0.2)],
               "lang": "en-gb", "speed": 0.86, "pitch": 0.70, "spread": 1.35, "husk": 0.10, "accent": 0,
               "pause": _PAUSE},
    # the old clean British grandpa voice (owner pick 2026-12-10), kept for comparison
    "lewis": {"prosody": [("bm_lewis", 1.0)], "timbre": [("bm_lewis", 1.0)], "lang": "en-gb",
              "speed": 0.86, "pitch": 0.96, "spread": 1.0, "husk": 0.0, "accent": 0, "pause": {}},
    # the channel voice 2026-12-15 .. 12-23 (owner pick "5 os mehet az kell nekem", no. 5 "Meleg nagyapa" of the voice
    # menu): warm, deep American grandpa. Now the FALLBACK of "oldmoney" (Kokoro runs everywhere, no torch needed).
    "nagyapa": {"prosody": [("am_michael", 1.0)], "timbre": [("am_michael", 0.5), ("am_onyx", 0.5)],
                "lang": "en-us", "speed": 0.88, "pitch": 0.84, "spread": 1.2, "husk": 0.0, "accent": 0,
                "pause": _PAUSE},
    # HUNGARIAN channel (owner 2026-12-21): Kokoro has no Hungarian -> Piper hu_HU-imre (anim/voice_hu.py), made older
    # and deeper by slowed playback (deep = pitch and formants together); chain() adds the same mic, room and level.
    "nagyapa_hu": {"engine": "piper", "model": "hu_HU-imre-medium", "lang": "hu", "speed": 0.92, "deep": 0.88,
                   "pitch": 1.0, "noise": 0.6, "noise_w": 0.75, "sentence_gap": 0.12, "pause": _PAUSE},
    # THE CHANNEL VOICE (owner pick 2026-12-23 "2es": no. 2 "Old money úr" of the LIFELIKE menu, after "A hang nem
    # jó ... élethű mintákat ami nem ilyen ai szerű"): a rich, elegant old Italian-American gentleman, a retired boss,
    # very deep, smooth, calm. Qwen3-TTS clone of the exact menu clip; see anim/voice_qwen.py.
    "oldmoney": {"engine": "qwen", "model": "Qwen/Qwen3-TTS-12Hz-1.7B-Base", "ref": "hangok/old-money-ur.wav",
                 "ref_text": ("Put the phone down, kid. Forty years ago, I had nothing. Not a dime. One hour a night "
                              "changed everything. You only have one life. Don't miss it."),
                 "clone": "xvec", "fallback": "nagyapa", "chain": "clean",
                 # the menu clip pauses ~0.45-0.65 s between sentences; a calm boss never rushes
                 "pause": {".": 0.14, "?": 0.14, "!": 0.08, "…": 0.20, ":": 0.08, ";": 0.08}},
}
DEFAULT = "oldmoney"          # the owner's pick (2026-12-23); config.json "grandpa_voice" can still override it


def default_preset():
    """the channel's voice: config.json "grandpa_voice" (the owner's pick) if it names a preset, else DEFAULT"""
    try:
        cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "config.json")
        with open(cfg, encoding="utf-8") as f:
            name = json.load(f).get("grandpa_voice")
        if name in PRESETS:
            return name
    except Exception:
        pass
    return DEFAULT

# mood -> (tempo x, gain dB, extra pause s). The boss never rushes: the spread is small so the narration flows.
MOODS = {
    "neutral": (1.00, 0.0, 0.00),
    "hot":     (1.06, 1.5, 0.00),    # snaps
    "gruff":   (1.02, 0.8, 0.00),    # blunt order
    "wry":     (0.97, -0.5, 0.05),   # dry joke, a smirk
    "cold":    (0.94, -1.0, 0.10),   # quiet threat
    "tender":  (0.93, -2.0, 0.10),   # soft, close
    "sad":     (0.90, -3.0, 0.15),
    "slow":    (0.86, 0.0, 0.15),    # the punchline, word by word
}

_E = None
_LAST_GAPS = {}


# ------------------------------------------------------------------ model
def _kokoro_dir():
    return os.environ.get("KOKORO_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def patch_model(src, dst):
    """Kokoro v1.0 graph + three optional inputs and one output (defaults = the original model, bit for bit):
    f0_scale [1] (pitch x), f0_spread [1] (pitch line around its mean x), dur_scale [1, n] (per-phoneme length x),
    output "duration" (frames per phoneme, for timings). Needs the `onnx` package."""
    import onnx
    from onnx import TensorProto, helper, numpy_helper
    m = onnx.load(src)
    g = m.graph
    defaults = {"f0_scale": np.array([1.0], np.float32), "f0_spread": np.array([1.0], np.float32),
                "dur_scale": np.ones((1, 1), np.float32)}
    for name, val in defaults.items():
        g.initializer.append(numpy_helper.from_array(val, name))
        g.input.append(helper.make_tensor_value_info(name, TensorProto.FLOAT, [1] if val.ndim == 1 else ["b", "n"]))
    for name, val in {"tg_40": np.array(40.0, np.float32), "tg_1": np.array(1.0, np.float32),
                      "tg_axes": np.array([1], np.int64)}.items():
        g.initializer.append(numpy_helper.from_array(val, name))
    nodes = list(g.node)
    rnd = next(n for n in nodes if n.name == "/encoder/Round")          # durations: (sum of sigmoids) / speed
    dur_nodes = [helper.make_node("Mul", [rnd.input[0], "dur_scale"], ["tg_dur"], name="tg/dur")]
    rnd.input[0] = "tg_dur"
    F0 = "/encoder/Reshape_output_0"                                     # predicted F0 curve (Hz) -> decoder
    users = [n for n in nodes if F0 in n.input]
    if not users:
        raise RuntimeError("F0 tensor not found")
    mk = helper.make_node
    f0_nodes = [
        mk("Greater", [F0, "tg_40"], ["tg_vb"], name="tg/gt"),
        mk("Cast", ["tg_vb"], ["tg_v"], to=TensorProto.FLOAT, name="tg/cast"),
        mk("Mul", [F0, "tg_v"], ["tg_f0v"], name="tg/mulv"),
        mk("ReduceSum", ["tg_f0v", "tg_axes"], ["tg_sum"], keepdims=1, name="tg/sum"),
        mk("ReduceSum", ["tg_v", "tg_axes"], ["tg_cnt"], keepdims=1, name="tg/cnt"),
        mk("Max", ["tg_cnt", "tg_1"], ["tg_cnt1"], name="tg/max"),
        mk("Div", ["tg_sum", "tg_cnt1"], ["tg_mean"], name="tg/mean"),
        mk("Sub", [F0, "tg_mean"], ["tg_dev"], name="tg/dev"),
        mk("Mul", ["tg_dev", "f0_spread"], ["tg_dev2"], name="tg/spread"),
        mk("Add", ["tg_mean", "tg_dev2"], ["tg_f0s"], name="tg/re"),
        mk("Where", ["tg_vb", "tg_f0s", F0], ["tg_f0m"], name="tg/where"),
        mk("Mul", ["tg_f0m", "f0_scale"], ["tg_f0"], name="tg/scale"),
    ]
    for u in users:
        for i, x in enumerate(u.input):
            if x == F0:
                u.input[i] = "tg_f0"
    i_rnd, i_use = nodes.index(rnd), min(nodes.index(u) for u in users)
    out = []
    for i, n in enumerate(nodes):
        if i == i_rnd:
            out.extend(dur_nodes)
        if i == i_use:
            out.extend(f0_nodes)
        out.append(n)
    out.append(mk("Identity", ["/encoder/Cast_output_0"], ["duration"], name="tg/duration"))
    del g.node[:]
    g.node.extend(out)
    g.output.append(helper.make_tensor_value_info("duration", TensorProto.INT64, [1, "n"]))
    onnx.checker.check_model(m)
    tmp = dst + ".tmp"
    onnx.save(m, tmp)
    os.replace(tmp, dst)
    return dst


class _Engine:
    def __init__(self):
        import onnxruntime as rt
        from kokoro_onnx import Kokoro
        d = _kokoro_dir()
        src = os.path.join(d, "kokoro-v1.0.onnx")
        voices = os.path.join(d, "voices-v1.0.bin")
        path, self.patched = src, False
        for cand in (os.path.join(d, "kokoro-v1.0-tg.onnx"),
                     os.path.join(os.path.expanduser("~"), ".cache", "timeglass", "kokoro-v1.0-tg.onnx")):
            try:
                if not os.path.exists(cand):
                    os.makedirs(os.path.dirname(cand), exist_ok=True)
                    patch_model(src, cand)
                path, self.patched = cand, True
                break
            except Exception as e:                       # no onnx package / read-only dir: plain model
                print("kokoro patch kihagyva (%s): %r" % (cand, e))
        so = rt.SessionOptions()
        so.log_severity_level = 3
        so.intra_op_num_threads = max(1, (os.cpu_count() or 2))
        self.sess = rt.InferenceSession(path, so, providers=["CPUExecutionProvider"])
        self.k = Kokoro.from_session(self.sess, voices)
        self.space = self.k.tokenizer.vocab.get(" ")
        self.punct = frozenset(v for c, v in self.k.tokenizer.vocab.items() if c in ".,!?;:…—\"“”()")

    def style(self, p, n):
        """n = phoneme count; Kokoro keeps one style row per length. [:128] = timbre (decoder), [128:] = prosody"""
        v = self.k.voices
        row = max(0, min(n, 510) - 1)
        blend = lambda mix: sum(v[name][row] * float(w) for name, w in mix) / max(1e-6, sum(float(w) for _, w in mix))
        pro = blend(p["prosody"])
        tim = blend(p.get("timbre") or p["prosody"])
        return np.concatenate([tim[:, :128], pro[:, 128:]], axis=1).astype(np.float32)

    def run(self, toks, style, speed, pitch=1.0, spread=1.0, dur=None):
        feed = {"tokens": np.array([[0, *toks, 0]], np.int64), "style": style,
                "speed": np.array([speed], np.float32)}
        if self.patched:
            feed["f0_scale"] = np.array([pitch], np.float32)
            feed["f0_spread"] = np.array([spread], np.float32)
            if dur is not None:
                feed["dur_scale"] = np.asarray(dur, np.float32).reshape(1, -1)
        out = self.sess.run(None, feed)
        a = np.asarray(out[0], np.float32).ravel()
        d = np.asarray(out[1]).ravel() if len(out) > 1 else None
        return a, d


def _engine():
    global _E
    if _E is None:
        _E = _Engine()
    return _E


def preset(p):
    if isinstance(p, dict):
        q = dict(PRESETS[default_preset()]); q.update(p)
        return q
    q = dict(PRESETS.get(p or default_preset(), PRESETS[default_preset()]))
    if "mix" in q and "prosody" not in q:                     # old draft presets
        q["prosody"] = q["timbre"] = q["mix"]
    return q


# ------------------------------------------------------------------ text -> phonemes
_SPOKEN = re.compile(r"[A-Za-z0-9]")
_SPOKEN_ANY = re.compile(r"[^\W_]")                      # any letter or digit (Hungarian too)
_TH = {"ðə": "də", "ðɪ": "dɪ", "ðiː": "diː", "ðæt": "dæt", "ðɪs": "dɪs", "ðɛm": "dɛm", "ðoʊz": "doʊz",
       "ðiːz": "diːz", "ðeɪ": "deɪ", "ðɛɹ": "dɛɹ", "ðɛn": "dɛn", "ðæn": "dæn"}
_V = "aeiouæɑɒɔəɚɛɜɪʊʌɐᵻː"


def accent(ph, level):
    """a hint of the old New York neighbourhood on Kokoro's American phonemes (no new sounds, only well-known
    ones): 1 = drop the r after a vowel (non-rhotic) and -ing -> -in', 2 = also "the/this/that/them" -> "de/dis/
    dat/dem" on the little words."""
    if not level:
        return ph
    words = ph.split(" ")
    out = []
    for w in words:
        core = w.rstrip(".,!?;:…—")
        tail = w[len(core):]
        c = core
        c = c.replace("ɚɹ", "ə").replace("ɚ", "ə")
        c = re.sub(r"(?<=[ɪʊ])ɹ(?=$|[^%s])" % _V, "ə", c)        # "year" jɪɹ -> jɪə
        c = re.sub(r"(?<=[%s])ɹ(?=$|[^%s])" % (_V, _V), "", c)     # "bar" bɑːɹ -> bɑː
        if c.endswith("ɪŋ") and len(c) > 3:
            c = c[:-2] + "ɪn"
        if level >= 2:
            bare = c.replace("ˈ", "").replace("ˌ", "")
            if bare in _TH:
                c = _TH[bare]
        out.append(c + tail)
    return " ".join(out)


def phonemes(text, p):
    e = _engine()
    t = text.replace("...", "…").replace("--", "—").strip()
    ph = e.k.tokenizer.phonemize(t, p["lang"])
    ph = " ".join(ph.replace("...", "…").split())
    if p.get("lang", "en-us") == "en-us":
        ph = accent(ph, int(p.get("accent", 0)))
    return ph


# ------------------------------------------------------------------ audio helpers
def _rms_frames(a, sr=KSR, frame=0.01):
    n = max(1, int(sr * frame))
    m = len(a) // n
    if m == 0:
        return np.zeros(0)
    return np.sqrt((a[:m * n].astype(np.float64).reshape(m, n) ** 2).mean(1) + 1e-12)


def trim(a, sr=KSR, floor_db=-40.0, head=0.02, tail=0.08):
    """cut the TTS silence at both ends; short fades so nothing clicks"""
    if len(a) == 0:
        return a
    env = _rms_frames(a, sr)
    if len(env) == 0:
        return a
    thr = env.max() * 10 ** (floor_db / 20)
    idx = np.nonzero(env > thr)[0]
    if len(idx) == 0:
        return a[:0]
    n = int(sr * 0.01)
    i0 = max(0, idx[0] * n - int(head * sr))
    i1 = min(len(a), (idx[-1] + 1) * n + int(tail * sr))
    return _fade(a[i0:i1].astype(np.float32).copy(), sr)


def _fade(b, sr=KSR, fin=0.006, fout=0.03):
    fi, fo = min(len(b), int(fin * sr)), min(len(b), int(fout * sr))
    if fi:
        b[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    if fo:
        b[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32) ** 1.5
    return b


def husk(x, amt, sr=KSR, seed=1):
    """a soft breath layer: noise with the voice's own spectral envelope (harmonics smoothed away), only in the
    1-8 kHz band and only where he speaks, amt = its level against the voice in that band (0.3 = -10 dB).
    Smooth and steady, so it reads as a husky, smoky close voice, never as crackle or grit."""
    if amt <= 0 or len(x) < 4096:
        return x
    n, hop = 1024, 256
    win = np.hanning(n)
    pad = np.concatenate([np.zeros(n), x.astype(np.float64), np.zeros(n)])
    frames = (len(pad) - n) // hop + 1
    idx = np.arange(n)[None, :] + hop * np.arange(frames)[:, None]
    F = np.fft.rfft(pad[idx] * win, axis=1)
    mag = np.abs(F)
    kk = 15
    c = np.cumsum(np.pad(mag, ((0, 0), (kk // 2 + 1, kk // 2)), mode="edge"), axis=1)
    env = ((c[:, kk:] - c[:, :-kk]) / kk)[:, :mag.shape[1]]          # envelope, harmonics smoothed away
    f = np.fft.rfftfreq(n, 1.0 / sr)
    w = np.clip((f - 900) / 900, 0, 1) * np.clip((8000 - f) / 3000, 0, 1)
    rng = np.random.default_rng(seed)
    N = env * w[None, :] * np.exp(2j * np.pi * rng.random(env.shape))
    # same energy as the voice in the band, frame by frame, times amt
    ev = np.sqrt(np.sum((mag * w[None, :]) ** 2, axis=1) + 1e-12)
    en = np.sqrt(np.sum(np.abs(N) ** 2, axis=1) + 1e-12)
    N *= (ev / en)[:, None]
    y = np.fft.irfft(N, n=n, axis=1) * win
    out = np.zeros(len(pad))
    for i in range(frames):
        out[i * hop:i * hop + n] += y[i]
    out = out[n:n + len(x)] / 1.5                                     # hann^2 overlap-add gain at hop n/4
    return (x + amt * out).astype(np.float32)


# ------------------------------------------------------------------ the narration
class Lines(list):
    """list of clips (float32 24 kHz or None) + .gaps (s after each clip) + .words ([(word, t0, t1)] per clip)"""
    gaps = ()
    words = ()


def _mark(text):
    t = (text or "").rstrip()
    t = t.rstrip("\"'”’)")
    if t.endswith(("...", "…")):
        return "…"
    return t[-1:] if t and t[-1] in ".?!,:;—-" else ""


def _fallback_pause(text):
    m = _mark(text)
    return {"…": 0.55, "?": 0.36, "!": 0.24, ".": 0.30, ":": 0.26, ";": 0.26, "—": 0.06, "-": 0.06}.get(m, 0.12)


def _windows(counts, limit=MAX_TOK):
    """split consecutive lines into windows of <= limit tokens (+1 space between lines), balanced"""
    def pack(L):
        ws, cur, size = [], [], 0
        for i, c in enumerate(counts):
            add = c if not cur else size + 1 + c
            if cur and add > L:
                ws.append(cur); cur, size = [i], c
            else:
                cur.append(i); size = add
        if cur:
            ws.append(cur)
        return ws
    best = pack(limit)
    lo, hi = max(counts) if counts else 1, limit
    while lo < hi:
        mid = (lo + hi) // 2
        if len(pack(mid)) <= len(best):
            hi = mid
        else:
            lo = mid + 1
    return pack(hi)


def _cut(a, ranges, seq, edge, punct, floor_db=-40.0, head=0.02, tail=0.07):
    """where each line's voice starts and ends in the one-pass audio: at the silence the model left between
    two lines (the quiet run between the last sound of one line and the first of the next). Without a silence
    (a sentence running on into the next shot) the cut goes to the quietest 10 ms."""
    fr = int(KSR * 0.01)
    env = _rms_frames(a)
    thr = env.max() * 10 ** (floor_db / 20) if len(env) else 0
    quiet = env <= thr
    n = len(ranges)
    last_snd = []
    for r0, r1 in ranges:
        k = r1 - 1
        while k > r0 and seq[k] in punct:
            k -= 1
        last_snd.append(k)
    starts, ends = [0] * n, [0] * n
    # first onset / last offset
    on = np.nonzero(~quiet)[0]
    starts[0] = max(0, (on[0] if len(on) else 0) * fr - int(head * KSR))
    ends[-1] = min(len(a), ((on[-1] + 1) if len(on) else len(env)) * fr + int(tail * KSR))
    for k in range(n - 1):
        A = max(0, edge(last_snd[k]) // fr - 4)                  # a little before the last sound's nominal end
        B = min(len(env), edge(ranges[k + 1][0]) // fr + 6)     # a little after the next line's first sound starts
        if B <= A + 1:
            c = edge(ranges[k + 1][0])
            ends[k], starts[k + 1] = c, c
            continue
        q = quiet[A:B]
        best, bl, cur, cs = 0, 0, 0, 0
        for j, v in enumerate(q):
            if v:
                if cur == 0:
                    cs = j
                cur += 1
                if cur > best:
                    best, bl = cur, cs
            else:
                cur = 0
        if best >= 3:                                            # a real pause (>= 30 ms)
            s0, s1 = (A + bl) * fr, (A + bl + best) * fr
            mid = (s0 + s1) // 2
            ends[k] = min(mid, s0 + int(tail * KSR))
            starts[k + 1] = max(mid, s1 - int(head * KSR))
        else:                                                    # runs on: cut at the quietest frame
            c = (A + int(np.argmin(env[A:B]))) * fr
            ends[k], starts[k + 1] = c, c
    return list(zip(starts, ends))


def _word_times(text, ph_words, spans):
    """pair the text's words with the phoneme words' time spans (equal counts) or spread them by length"""
    tw = [w for w in re.split(r"\s+", text.strip()) if w]
    if not tw or not spans:
        return []
    if len(tw) == len(spans):
        return [(w, a, b) for w, (a, b) in zip(tw, spans)]
    t0, t1 = spans[0][0], spans[-1][1]
    L = np.array([max(1, len(re.sub(r"\W", "", w))) for w in tw], float)
    edges = t0 + (t1 - t0) * np.concatenate([[0], np.cumsum(L) / L.sum()])
    return [(w, float(edges[i]), float(edges[i + 1])) for i, w in enumerate(tw)]


def lines(texts, preset=None, moods=None, cache=None, seed=0, speed=None):
    """Speak all the lines as ONE narration and give back one clip per line (None where the text is empty).
    The clips, laid back with .gaps between them, are exactly the one-pass speech."""
    p = globals()["preset"](preset)
    texts = [(t or "").strip() for t in texts]
    moods = list(moods or [None] * len(texts))
    moods += [None] * (len(texts) - len(moods))
    if p.get("engine") == "piper":                          # the Hungarian channel (anim/voice_hu.py)
        from . import voice_hu
        q = dict(p, speed=speed or p.get("speed", 0.92))
        clips, gaps, words = voice_hu.lines(texts, q, moods, cache, MOODS, _fallback_pause, _mark, _word_times,
                                            _SPOKEN_ANY)
        return _finish(texts, clips, gaps, words)
    key = None
    if cache:
        key = hashlib.sha1(json.dumps([texts, p, moods, speed, VERSION, seed if p.get("engine") else 0],
                                      sort_keys=True, default=str).encode()).hexdigest()[:16]
        path = os.path.join(cache, "n-%s.pkl" % key)
        if os.path.exists(path):
            try:
                with open(path, "rb") as f:
                    clips, gaps, words = pickle.load(f)
                return _finish(texts, clips, gaps, words)
            except Exception:
                pass
    if p.get("engine") == "qwen":                           # the lifelike voice (anim/voice_qwen.py)
        try:
            from . import voice_qwen
            clips, gaps, words = voice_qwen.lines(texts, p, moods, seed=seed)
        except Exception as ex:
            fb = p.get("fallback") or "nagyapa"
            print("ÉLETHŰ HANG NEM MENT (%r) -> tartalék hang: %s" % (ex, fb), flush=True)
            return lines(texts, preset=fb, moods=moods, cache=cache, seed=seed, speed=speed)
        _save_cache(cache, key, clips, gaps, words)
        return _finish(texts, clips, gaps, words)
    e = _engine()
    spd = float(np.clip(speed or p.get("speed", 0.9), 0.5, 1.6))
    spoken = [i for i, t in enumerate(texts) if _SPOKEN.search(t)]
    phs = {i: phonemes(texts[i], p) for i in spoken}
    toks = {i: e.k.tokenizer.tokenize(phs[i]) for i in spoken}
    spoken = [i for i in spoken if toks[i]]
    clips = [None] * len(texts)
    gaps = [0.0] * len(texts)
    words = [[] for _ in texts]
    if not spoken:
        return _finish(texts, clips, gaps, words)
    wins = _windows([len(toks[i]) for i in spoken])
    spf = None
    for wi, win in enumerate(wins):
        ids = [spoken[j] for j in win]
        seq, ranges, dur = [], [], []
        for k, i in enumerate(ids):
            if k:
                seq.append(e.space); dur.append(1.0)
            tempo = MOODS.get(moods[i] or "neutral", MOODS["neutral"])[0]
            ranges.append((len(seq), len(seq) + len(toks[i])))
            seq.extend(toks[i]); dur.extend([1.0 / tempo] * len(toks[i]))
        style = e.style(p, len(seq))
        a, d = e.run(seq, style, spd, float(p.get("pitch", 1.0)), float(p.get("spread", 1.0)),
                     [1.0] + dur + [1.0])
        a = husk(a, float(p.get("husk", 0.0)), KSR, seed=seed + wi + 1)
        if d is None:                                       # unpatched model: no timings -> one clip per line
            for i in ids:
                b, _ = e.run(toks[i], e.style(p, len(toks[i])), spd)
                clips[i] = trim(husk(b, float(p.get("husk", 0.0)), KSR, seed=seed + i))
                gaps[i] = _fallback_pause(texts[i])
            continue
        frames = np.concatenate([[0], np.cumsum(d)])
        spf = len(a) / max(1, frames[-1])
        edge = lambda tok: int(round(frames[tok + 1] * spf))     # +1: the leading pad token
        bounds = _cut(a, ranges, seq, edge, e.punct)
        for k, i in enumerate(ids):
            s, t = bounds[k]
            clips[i] = _fade(a[s:t].astype(np.float32).copy())
            mood = MOODS.get(moods[i] or "neutral", MOODS["neutral"])
            if mood[1]:
                clips[i] = (clips[i] * 10 ** (mood[1] / 20)).astype(np.float32)
            extra = float(p.get("pause", {}).get(_mark(texts[i]), 0.0)) + mood[2]
            if k + 1 < len(ids):
                gaps[i] = max(0.0, (bounds[k + 1][0] - t) / KSR) + extra
            else:
                gaps[i] = _fallback_pause(texts[i]) + extra
            # word timings: phoneme words between spaces; a word ends with its last sound (not its punctuation,
            # whose length is the pause after it), clamped to the clip
            r0, r1 = ranges[k]
            L = (t - s) / KSR
            spans, w0, wl = [], None, None
            for tk in range(r0, r1 + 1):
                if tk == r1 or seq[tk] == e.space:
                    if w0 is not None:
                        a0 = min(L, max(0.0, (edge(w0) - s) / KSR))          # edge(j) = where token j starts
                        a1 = min(L, max(a0, (edge(wl + 1) - s) / KSR))
                        spans.append((round(a0, 3), round(a1, 3)))
                    w0 = wl = None
                else:
                    if w0 is None:
                        w0 = tk
                    if seq[tk] not in e.punct or wl is None:
                        wl = tk
            words[i] = _word_times(texts[i], None, spans)
    _save_cache(cache, key, clips, gaps, words)
    return _finish(texts, clips, gaps, words)


def _save_cache(cache, key, clips, gaps, words):
    if cache and key:
        try:
            os.makedirs(cache, exist_ok=True)
            with open(os.path.join(cache, "n-%s.pkl" % key), "wb") as f:
                pickle.dump((clips, gaps, words), f)
        except Exception:
            pass


def _finish(texts, clips, gaps, words):
    out = Lines(clips)
    out.gaps, out.words = list(gaps), list(words)
    for t, c, g in zip(texts, clips, gaps):
        if c is not None:
            _LAST_GAPS[t] = g
    return out


def line(text, preset_name=None, mood=None, speed=None, cache=None, seed=0):
    """one line, trimmed, 24 kHz float32 (before the chain)"""
    got = lines([text], preset=preset_name, moods=[mood], cache=cache, seed=seed, speed=speed)
    return got[0] if got[0] is not None else np.zeros(0, np.float32)


def pause_after(text, nxt=None):
    """gap after a line (s): what the last lines() measured for it, else by how the line ends"""
    t = (text or "").strip()
    if not t:
        return 0.0
    if t in _LAST_GAPS:
        return float(_LAST_GAPS[t])
    return _fallback_pause(t) + float(preset(None).get("pause", {}).get(_mark(t), 0.0))


def track(texts, preset=None, moods=None, cache=None, lead=0.3):
    """the narration on its own (no film): clips + gaps on one 24 kHz track"""
    got = lines(texts, preset=preset, moods=moods, cache=cache)
    parts, t = [np.zeros(int(lead * KSR), np.float32)], 0
    for c, g in zip(got, got.gaps):
        if c is None:
            continue
        parts.append(c)
        parts.append(np.zeros(int(g * KSR), np.float32))
    return np.concatenate(parts)


# ------------------------------------------------------------------ the chain
_RB = None


def _has_rubberband():
    global _RB
    if _RB is None:
        try:
            _RB = "rubberband" in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True,
                                                 text=True).stdout
        except Exception:
            _RB = False
    return _RB


def _room(sr, rt60=0.32, seed=3):
    """a small dark room: early reflections + a smooth, dark exponential tail (no comb-filter echo)"""
    rng = np.random.default_rng(seed)
    n = int(sr * rt60 * 1.2)
    t = np.arange(n) / sr
    tail = rng.normal(0, 1, n) * np.exp(-6.91 * t / rt60)
    X = np.fft.rfft(tail)
    f = np.fft.rfftfreq(n, 1 / sr)
    X *= 1 / np.sqrt(1 + (f / 3200.0) ** 4) * np.clip(f / 180.0, 0, 1)      # dark, no boom
    tail = np.fft.irfft(X, n)
    tail *= np.clip(t / 0.012, 0, 1)                                         # pre-delay ~ 12 ms
    ir = tail / (np.sqrt(np.sum(tail ** 2)) + 1e-9)
    for d, g in ((0.0071, 0.35), (0.0113, 0.28), (0.0167, 0.22), (0.0229, 0.16)):
        i = int(d * sr)
        if i < n:
            ir[i] += g
    return ir


def _convolve(x, ir):
    n = len(x) + len(ir) - 1
    N = 1 << int(np.ceil(np.log2(n)))
    return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:len(x)]


def chain(track_24k, preset_name=None, sr=KSR, target_db=-19.0, room=0.13):
    """the whole narration through ONE chain -> float32 at 44.1 kHz, same timing as the input"""
    import soundfile as sf
    p = preset(preset_name)
    x = np.asarray(track_24k, np.float32)
    lead = int(0.25 * sr)
    xp = np.concatenate([np.zeros(lead, np.float32), x, np.zeros(int(0.5 * sr), np.float32)])
    pitch = 1.0 if (_E is not None and _E.patched) else float(p.get("pitch", 1.0))
    pre = ""
    if abs(pitch - 1) > 1e-3:                                   # only without the patched model
        pre = ("rubberband=pitch=%.4f:formant=preserved:transients=smooth:window=long," % pitch if _has_rubberband()
               else "asetrate=%d,aresample=%d,atempo=%.4f," % (int(sr * pitch), sr, 1 / pitch))
    if p.get("chain") == "clean":
        # the lifelike voice already sounds like a real close mic: keep it as the owner heard it in the menu.
        # No colouring EQ, no room; only rumble out, a light de-ess and gentle glue so every word carries on a phone.
        room = min(room, float(p.get("room", 0.0)))
        af = (pre +
              "highpass=f=45:p=2,"
              "deesser=i=0.2:m=0.5:f=0.5:s=o,"
              "acompressor=threshold=0.1:ratio=2:attack=12:release=220:knee=6:makeup=1.3,"
              "aresample=%d" % OUT_SR)
    else:
        af = (pre +
              "highpass=f=55:p=2,"
              "equalizer=f=115:t=q:w=0.9:g=3.5,"        # chest
              "equalizer=f=330:t=q:w=1.2:g=-2.5,"       # less boxy mud
              "equalizer=f=2600:t=q:w=1.2:g=1.5,"       # words stay clear on a phone
              "deesser=i=0.35:m=0.5:f=0.5:s=o,"
              "highshelf=f=7500:g=-3,"                  # dark, smoky top
              "acompressor=threshold=0.08:ratio=3:attack=8:release=160:knee=4:makeup=1.6,"
              "aresample=%d" % OUT_SR)
    fd, tin = tempfile.mkstemp(suffix=".wav"); os.close(fd)
    fd, tout = tempfile.mkstemp(suffix=".wav"); os.close(fd)
    try:
        sf.write(tin, xp, sr, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tin, "-af", af, "-ac", "1", "-c:a", "pcm_f32le",
                        tout], check=True)
        y, _ = sf.read(tout, dtype="float32")
    finally:
        for f in (tin, tout):
            try:
                os.remove(f)
            except OSError:
                pass
    if y.ndim > 1:
        y = y.mean(axis=1)
    y = y.astype(np.float64)
    if room > 0:
        y = y + room * _convolve(y, _room(OUT_SR))
    shift = 0
    if pre.startswith("rubberband"):
        ref = np.abs(np.interp(np.arange(len(y)) * (sr / OUT_SR), np.arange(len(xp)), xp))
        shift = _lag(ref, np.abs(y), OUT_SR)
    i0 = int(round(lead * OUT_SR / sr)) + shift
    n = int(round(len(x) * OUT_SR / sr))
    y = y[max(0, i0):max(0, i0) + n]
    if len(y) < n:
        y = np.concatenate([y, np.zeros(n - len(y))])
    # one level for the whole narration (RMS of the spoken parts), then a soft safety on peaks
    k = int(0.05 * OUT_SR)
    env = np.sqrt(np.convolve(y ** 2, np.ones(k) / k, "same"))
    spoken = env > env.max() * 0.1 if len(env) else env
    rms = float(np.sqrt(np.mean(y[spoken] ** 2))) if np.any(spoken) else 1e-6
    y = y * (10 ** (target_db / 20) / max(rms, 1e-6))
    a = np.abs(y)
    y = np.where(a < 0.7, y, np.sign(y) * (0.7 + 0.25 * np.tanh((a - 0.7) / 0.25)))
    return y.astype(np.float32)


def _lag(a, b, sr, max_s=0.25):
    """samples by which b lags a (envelope cross-correlation)"""
    k = max(1, int(sr * 0.004))
    m = min(len(a), len(b))
    if m < sr // 2:
        return 0
    ea = np.convolve(a[:m], np.ones(k) / k, "same")[::k]
    eb = np.convolve(b[:m], np.ones(k) / k, "same")[::k]
    L = int(max_s * sr / k)
    best, bl = -1e18, 0
    for l in range(-L, L + 1):
        v = float(np.dot(ea[:len(ea) - l], eb[l:])) if l >= 0 else float(np.dot(ea[-l:], eb[:len(eb) + l]))
        if v > best:
            best, bl = v, l
    return bl * k


def sample(text, out_wav, preset_name=None, mood=None, cache=None):
    """listening test: one text or a list of lines -> the full chain -> wav"""
    import soundfile as sf
    texts = [text] if isinstance(text, str) else list(text)
    tr = track(texts, preset=preset_name, moods=[mood] * len(texts), cache=cache)
    y = chain(tr, preset_name)
    sf.write(out_wav, y, OUT_SR)
    return out_wav


if __name__ == "__main__":
    import sys
    sample(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
