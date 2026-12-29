"""Magyar Google TTS (Chirp 3 HD) minták. Kulcs: GOOGLE_TTS_KEY környezeti változó."""
import base64, json, os, sys, urllib.request

TEXT = "Az enyém a szomszédom háza. Fogalma sincs róla. Mindenki azt hitte, ő a gazdag."
VOICES = sys.argv[1:] or ["Charon", "Algenib", "Rasalgethi", "Iapetus", "Orus", "Alnilam", "Enceladus", "Fenrir", "Sadaltager", "Schedar"]
key = os.environ["GOOGLE_TTS_KEY"]
os.makedirs("hu_tts", exist_ok=True)
for i, v in enumerate(VOICES, 1):
    body = {"input": {"text": TEXT},
            "voice": {"languageCode": "hu-HU", "name": f"hu-HU-Chirp3-HD-{v}"},
            "audioConfig": {"audioEncoding": "MP3", "speakingRate": 0.9}}
    req = urllib.request.Request(
        "https://texttospeech.googleapis.com/v1/text:synthesize?key=" + key,
        data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        out = json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        print(v, "HIBA", e.code, e.read()[:300]); continue
    with open(f"hu_tts/{i}-{v}.mp3", "wb") as f:
        f.write(base64.b64decode(out["audioContent"]))
    print(v, "ok")
