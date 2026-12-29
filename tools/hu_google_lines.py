"""Hungarian film lines with Google Chirp 3 HD (owner pick 12-29: no. 7 "Enceladus"), one mp3 per line.
FREE ONLY (owner 12-29): a monthly character counter (tools/google_tts_szamlalo.json) stops at 900,000 characters
(the free tier is 1,000,000/month for Chirp 3 HD). Key: GOOGLE_TTS_KEY.
usage: python tools/hu_google_lines.py OUTDIR STORY.json [STORY.json ...]"""
import base64, datetime, json, os, sys, urllib.request

LIMIT = 900_000
VOICE = "hu-HU-Chirp3-HD-Enceladus"
CNT = os.path.join(os.path.dirname(__file__), "google_tts_szamlalo.json")
out, stories = sys.argv[1], sys.argv[2:]
month = datetime.date.today().strftime("%Y-%m")
c = json.load(open(CNT)) if os.path.exists(CNT) else {}
if c.get("month") != month:
    c = {"month": month, "chars": 0}
jobs = []
for s in stories:
    hu = json.load(open(s, encoding="utf-8"))
    name = os.path.basename(s)[:-5]
    for i, l in enumerate(hu["lines"]):
        jobs.append((name, i, l if isinstance(l, str) else l.get("say", "")))
need = sum(len(t) for _, _, t in jobs)
if c["chars"] + need > LIMIT:
    sys.exit(f"LEÁLLÍTVA: a havi ingyenes keret elfogyna ({c['chars']} + {need} > {LIMIT} karakter)")
key = os.environ["GOOGLE_TTS_KEY"]
os.makedirs(out, exist_ok=True)
for name, i, t in jobs:
    body = {"input": {"text": t}, "voice": {"languageCode": "hu-HU", "name": VOICE},
            "audioConfig": {"audioEncoding": "MP3", "sampleRateHertz": 24000}}
    req = urllib.request.Request("https://texttospeech.googleapis.com/v1/text:synthesize?key=" + key,
                                 data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    a = json.load(urllib.request.urlopen(req, timeout=60))["audioContent"]
    open(os.path.join(out, f"{name}__{i}.mp3"), "wb").write(base64.b64decode(a))
    c["chars"] += len(t)
    json.dump(c, open(CNT, "w"), indent=1)
print("kész:", len(jobs), "sor,", need, "karakter; e havi összes:", c["chars"])
