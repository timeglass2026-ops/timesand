"""A telefonos videómásolat tárolása: csak a különbség megy fel, a régi fájl kikerül, és a GitHub időtúllépése
(422 "timed out") után újrapróbálja. Nem megy ki a hálózatra.
Futtatás: python3 tesztek/lejatszo_teszt.py"""
import os, pathlib, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "pipeline"))
os.environ.update(GITHUB_TOKEN="x", GITHUB_REPOSITORY="a/b")
import github


class Resp:
    def __init__(s, status, body): s.status_code, s.body, s.text = status, body, str(body)
    def json(s): return s.body


class Fake:
    """kis GitHub: egy ág, fák és commitok; `slow` darab fa-kérésre időtúllépést ad, `bad` esetén valódi 422 hibát"""
    def __init__(s, files, slow=0, bad=False):
        s.trees, s.commits = {"t0": dict(files)}, {"c0": "t0"}
        s.head, s.slow, s.bad, s.sent = ("c0" if files else None), slow, bad, []

    def get(s, url, **k):
        if "/git/ref/" in url:
            return Resp(200, {"object": {"url": "x/commits/" + s.head}}) if s.head else Resp(404, {})
        last = url.rsplit("/", 1)[1]
        if "/commits/" in url:
            t = s.commits[last]
            return Resp(200, {"tree": {"sha": t, "url": "x/trees/" + t}})
        return Resp(200, {"tree": [{"path": p, "type": "blob", "sha": h} for p, h in s.trees[last].items()]})

    def post(s, url, json=None, **k):
        if url.endswith("/git/blobs"):
            return Resp(201, {"sha": "uj"})
        if url.endswith("/git/trees"):
            s.sent.append(json)
            if s.bad:
                return Resp(422, {"message": "tree.sha is not valid"})
            if s.slow:
                s.slow -= 1
                return Resp(422, {"message": "Sorry, your request timed out."})
            t = dict(s.trees[json["base_tree"]]) if json.get("base_tree") else {}
            for e in json["tree"]:
                if e["sha"] is None:
                    del t[e["path"]]          # a GitHub is hibát ad, ha a törölt fájl nincs a fában
                else:
                    t[e["path"]] = e["sha"]
            s.trees["t1"] = t
            return Resp(201, {"sha": "t1"})
        if url.endswith("/git/commits"):
            assert json["parents"] == []
            s.commits["c1"] = json["tree"]
            return Resp(201, {"sha": "c1"})
        s.head = json["sha"]
        return Resp(201, {})

    def patch(s, url, json=None, **k):
        s.head = json["sha"]
        return Resp(200, {})


def store(fake, keep):
    github.requests = type("R", (), {"get": fake.get, "post": fake.post, "patch": fake.patch, "RequestException": OSError})
    github.time = type("T", (), {"sleep": staticmethod(lambda s: None)})
    with tempfile.NamedTemporaryFile() as f:
        f.write(b"mp4"); f.flush()
        assert github.store_for_player(f.name, "uj.mp4", keep=keep) == "uj"
    return fake.trees[fake.commits[fake.head]]


old = {f"{i}.mp4": f"s{i}" for i in range(100)}
keep = set(old) - {"3.mp4"} | {"uj.mp4"}
f = Fake(old, slow=2)
got = store(f, keep)
assert got == {**{p: h for p, h in old.items() if p != "3.mp4"}, "uj.mp4": "uj"}, got
assert len(f.sent) == 3 and len(f.sent[0]["tree"]) == 2, "csak a különbség mehet fel"
assert store(Fake({**old, "uj.mp4": "regi"}), set(old) | {"uj.mp4"}) == {**old, "uj.mp4": "uj"}   # ugyanaz a név: csere
assert store(Fake({}), {"uj.mp4"}) == {"uj.mp4": "uj"}                    # még nincs ilyen ág
assert store(Fake({"regi.mp4": "r"}), {"uj.mp4"}) == {"uj.mp4": "uj"}     # minden régi kikerül
for fake, tries in ((Fake(old, slow=9), 3), (Fake(old, bad=True), 1)):    # tartós hiba: érthető üzenet, nincs végtelen próba
    try:
        store(fake, keep); raise SystemExit("hibát vártam")
    except RuntimeError as e:
        assert "tree 422" in str(e) and len(fake.sent) == tries
print("lejatszo_teszt: OK")
