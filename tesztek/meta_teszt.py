"""A rossz Meta-kulcs végleges hiba (egy próbálkozás), az átmeneti hiba nem (három próbálkozás). Nem megy ki a hálózatra.
Futtatás: python3 tesztek/meta_teszt.py"""
import os, pathlib, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "pipeline"))
os.environ.update(META_PAGE_TOKEN="x", FB_PAGE_ID="1")
import meta, napi, posztolo


class Resp:
    def __init__(s, status, body): s.status_code, s.body, s.text = status, body, str(body)
    def json(s): return s.body


def run(status, body):
    """egy esedékes videó, a YouTube sikerül, a Facebook a megadott hibát adja -> (állapot futásonként, értesítések)"""
    meta.requests = type("R", (), {"post": staticmethod(lambda *a, **k: Resp(status, body))})
    it = {"key": "t-1", "version": 1, "status": "approved", "when": "2000-01-01T00:00:00", "title": "Teszt",
          "caption": "c", "hashtags": [], "platform_text": {"tiktok": "t #fyp", "facebook": "f"}}
    notes, states, uploads = [], [], []
    def publish(i, mp4, p):
        uploads.append(p)
        return "https://youtu.be/x" if p == "youtube" else meta.facebook(mp4, "d", i["title"])
    with tempfile.TemporaryDirectory() as d:
        napi.OUT = pathlib.Path(d); (napi.OUT / "t-1-v1.mp4").write_bytes(b"x")
        napi.items, napi.save_item, napi.write_status, napi.notify = (lambda: [it]), (lambda i: None), (lambda: None), notes.append
        posztolo.enabled, posztolo.publish = (lambda: ["youtube", "facebook"]), publish
        for _ in range(4):
            napi.publish_due(); states.append(it["status"])
    assert uploads.count("youtube") == 1, uploads
    assert len(notes) == 2 and "Kint van" in notes[1], notes
    return states, uploads.count("facebook"), it["errors"]["facebook"]


for code in (190, 200, 10):
    states, tries, err = run(400, {"error": {"message": "Cannot call API", "type": "OAuthException", "code": code}})
    assert states[0] == "posted" and tries == 1 and err["final"], (code, states, tries, err)
for status, body in ((500, {"error": {"code": 2, "is_transient": True}}), (400, {"error": {"code": 4}}), (502, None),
                     (400, {"error": {"code": 200, "is_transient": True}})):
    states, tries, err = run(status, body)
    assert states == ["approved", "approved", "posted", "posted"] and tries == 3 and "final" not in err, (status, body, states)
print("meta_teszt: OK")
