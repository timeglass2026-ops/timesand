"""Weekly report (owner 2026-12-11: "így nézzen ki a heti jelentő", sample = the farm's "5. Heti Jelentés" sheet).
Same layout as the sample: one row per week since the channel started, the current week filled in last, then
"Összesen" + "Mindösszesen", a stock/usage block at the bottom, "Egyéb megjegyzés", date + signature.

    python3 pipeline/heti_jelentes.py                 # the last finished week (Monday-Sunday, Hungarian time)
    python3 pipeline/heti_jelentes.py --het 2026-12-07  # the week starting on that Monday
    python3 pipeline/heti_jelentes.py --offline       # no API calls (only stored numbers)

Mapping from the sample (farm -> channel):
  Épület száma -> Csatorna | Telepítés hete -> Indulás hete | Telepített -> Feltöltött videók (YT/FB/TikTok)
  Nevelés hete -> Működés hete | Heti elhullás -> Heti megtekintés | Össz. elhullás -> Össz. megtekintés
  Áll.eü.-i kezelés -> Fejlesztés a héten (ideje / leírása) | Élelmezés eü. várakozási idő -> Tartalék videó
  Fajlagos tak.felh. -> Átl. végignézés % | Átl. súly -> Átl. megtekintés / videó | Aktuális létszám -> Követők
  Takarmány blokk -> videók formátum szerint

Sources: YouTube Analytics (channel views per day, subscribers: exact for every past week), YouTube Data API
(public counters, subscriber count), Facebook Graph API (reel plays, page followers), numbers typed on the dashboard
("kezi"), merged pull requests (what changed). Numbers that no API gives for a past week come from the snapshot this
script stores every week (elemzes/heti/hetek.json); where there is none, the cell shows "—".

Writes docs/jelentes/<week>.ods (the sheet, opens in LibreOffice / Numbers / Excel) + <week>.html (phone view) +
docs/jelentes/index.html, and sends the usual notification (GitHub issue comment -> phone push)."""
import argparse, datetime as dt, html, json, os, pathlib, re, sys, zipfile
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
QUEUE = ROOT / "varolista"
OUTDIR = ROOT / "docs" / "jelentes"
STORE = ROOT / "elemzes" / "heti" / "hetek.json"
HU = ZoneInfo("Europe/Budapest")
ET = ZoneInfo("America/New_York")
START = dt.date(2026, 11, 30)          # Monday of the first posting week (first YouTube post 2026-11-30)
CHANNEL = "Grandpa Knows"
BRAND = "TimeGlass"
PLATFORMS = ("youtube", "facebook", "tiktok")
P_HU = {"youtube": "YouTube", "facebook": "Facebook", "tiktok": "TikTok"}
FORMAT_HU = [("compare", "összehasonlító"), ("mono", "összehasonlító (mono)"), ("house", "két ház"), ("legend", "legenda"),
             ("drama", "dráma"), ("pulse", "pulse"), ("short", "rövid"), ("ages", "évek"), ("long", "hosszú történet")]
DASH = "—"


# ---------------------------------------------------------------- helpers
def load(p, default):
    try: return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except Exception: return default


def week_no(monday):
    return (monday - START).days // 7 + 1


def monday_of(no):
    return START + dt.timedelta(days=7 * (no - 1))


def posted_hu(it):
    """posted_at is New York time (napi.now()); the report weeks are Hungarian Monday-Sunday"""
    s = it.get("posted_at")
    if not s: return None
    try: t = dt.datetime.fromisoformat(s)
    except ValueError: return None
    if t.tzinfo is None: t = t.replace(tzinfo=ET)
    return t.astimezone(HU)


def fmt(n, pct=False):
    if n is None or n == "": return DASH
    if pct: return f"{n:.0f}%".replace(".", ",")
    if isinstance(n, float) and not n.is_integer(): return f"{n:,.1f}".replace(",", " ").replace(".", ",")
    return f"{int(n):,}".replace(",", " ")


def date_range(mon):
    sun = mon + dt.timedelta(days=6)
    return f"{mon:%Y.%m.%d}-{sun:%d}." if mon.month == sun.month else f"{mon:%Y.%m.%d}-{sun:%m.%d}."


def items():
    out = []
    for p in sorted(QUEUE.glob("20*.json")):
        it = load(p, None)
        if it and it.get("published"): out.append(it)
    return out


def fmt_kind(it):
    f = (it.get("script") or {}).get("format") or it.get("format") or ""
    if f in ("quad", "allegory", "metaphor"): f = "compare"
    if f in ("escape", "summary"): f = "short"
    return f if f in dict(FORMAT_HU) else "long"


def yt_id(it):
    m = re.search(r"(?:shorts/|v=|youtu\.be/)([\w-]{11})", str((it.get("published") or {}).get("youtube", "")))
    return m.group(1) if m else None


def fb_id(it):
    m = re.search(r"/reel/(\d+)", str((it.get("published") or {}).get("facebook", "")))
    return m.group(1) if m else None


# ---------------------------------------------------------------- fetching (every call may fail: the report still comes)
def yt_numbers(until):
    """{'days': {date: {views, subs}}, 'subs_now', 'views_90'} from YouTube Analytics + Data API; {} when offline"""
    out = {}
    try:
        import requests, elemzo
        tok = elemzo._token()
        if not tok: return out
        h = {"Authorization": f"Bearer {tok}"}
        r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=h, timeout=60, params={
            "ids": "channel==MINE", "startDate": (START - dt.timedelta(days=3)).isoformat(), "endDate": until.isoformat(),
            "metrics": "views,subscribersGained,subscribersLost,likes", "dimensions": "day", "sort": "day"})
        if r.status_code == 200:
            out["days"] = {row[0]: {"views": row[1], "subs": row[2] - row[3], "likes": row[4]} for row in r.json().get("rows") or []}
        else:
            out["error"] = elemzo.google_reason(r)
        today = dt.date.today()
        r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=h, timeout=60, params={
            "ids": "channel==MINE", "startDate": (today - dt.timedelta(days=90)).isoformat(), "endDate": today.isoformat(),
            "metrics": "views"})
        if r.status_code == 200 and r.json().get("rows"):
            out["views_90"] = r.json()["rows"][0][0]
        r = requests.get("https://www.googleapis.com/youtube/v3/channels", headers=h, timeout=60,
                         params={"part": "statistics", "mine": "true"})
        if r.status_code == 200 and r.json().get("items"):
            st = r.json()["items"][0]["statistics"]
            out["subs_now"] = int(st.get("subscriberCount", 0))
            out["views_now"] = int(st.get("viewCount", 0))
    except Exception as e:
        out["error"] = str(e)[:200]
    return out


def fb_numbers(its):
    """current plays per Facebook reel + page followers; {} without a Page token"""
    out = {"reels": {}}
    tok, page = os.environ.get("META_PAGE_TOKEN"), os.environ.get("FB_PAGE_ID")
    if not tok: return out
    try:
        import requests
        G = "https://graph.facebook.com/" + os.environ.get("META_API_VERSION", "v25.0")
        for it in its:
            vid = fb_id(it)
            if not vid: continue
            try:
                r = requests.get(f"{G}/{vid}/video_insights", params={"metric": "blue_reels_play_count", "access_token": tok}, timeout=30)
                d = (r.json().get("data") or [{}])[0] if r.status_code == 200 else {}
                v = ((d.get("values") or [{}])[0]).get("value")
                if v is not None: out["reels"][it["key"]] = int(v)
            except Exception:
                pass
        if page:
            r = requests.get(f"{G}/{page}", params={"fields": "followers_count,fan_count", "access_token": tok}, timeout=30)
            if r.status_code == 200:
                j = r.json(); out["followers"] = j.get("followers_count", j.get("fan_count"))
    except Exception as e:
        out["error"] = str(e)[:200]
    return out


def merged_prs(since):
    """[(date, title)] merged pull requests since `since` (what changed in the studio/videos)"""
    tok, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY", "timeglass2026-ops/timesand")
    if not tok: return []
    try:
        import requests
        r = requests.get(f"https://api.github.com/repos/{repo}/pulls", timeout=60,
                         headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"},
                         params={"state": "closed", "sort": "updated", "direction": "desc", "per_page": 100})
        out = []
        for p in r.json() if r.status_code == 200 else []:
            if not p.get("merged_at"): continue
            d = dt.datetime.fromisoformat(p["merged_at"].replace("Z", "+00:00")).astimezone(HU).date()
            if d >= since: out.append((d, re.sub(r"\s+", " ", p.get("title", "")).strip()))
        return sorted(out)
    except Exception:
        return []


# ---------------------------------------------------------------- the numbers
def build(mon, offline=False):
    its = items()
    sun = mon + dt.timedelta(days=6)
    n_cur = week_no(mon)
    store = load(STORE, {"hetek": {}})
    adat = {v["key"]: v for v in load(ROOT / "elemzes" / "adatok.json", {}).get("videos", [])}
    nyers = load(ROOT / "elemzes" / "nyers.json", {})
    yt = {} if offline else yt_numbers(sun)
    fb = {"reels": {}} if offline else fb_numbers(its)
    prs = [] if offline else merged_prs(START)
    days = yt.get("days") or {}

    # current cumulative views per platform (now)
    def yt_views(it):
        s = nyers.get(it["key"]) or {}
        return (s.get("public") or {}).get("views", s.get("views")) or (adat.get(it["key"]) or {}).get("views") or 0

    def manual(it, p):
        k = (it.get("kezi") or {}).get(p) or {}
        if not k: k = ((adat.get(it["key"]) or {}).get("manual") or {}).get(p) or {}
        return k.get("views")

    now_tot = {"youtube": sum(yt_views(it) for it in its if it["published"].get("youtube")), "facebook": 0, "tiktok": None}
    fb_known = False
    for it in its:
        v = fb["reels"].get(it["key"])
        if v is None: v = manual(it, "facebook")
        if v is not None: now_tot["facebook"] += v; fb_known = True
        t = manual(it, "tiktok")
        if t is not None: now_tot["tiktok"] = (now_tot["tiktok"] or 0) + t
    if not fb_known: now_tot["facebook"] = None

    rows = []
    for n in range(1, n_cur + 1):
        m = monday_of(n); s = m + dt.timedelta(days=6)
        wk = [it for it in its if (posted_hu(it) or dt.datetime.min.replace(tzinfo=HU)).date() >= m
              and posted_hu(it).date() <= s]
        up = {p: sum(1 for it in wk if it["published"].get(p)) for p in PLATFORMS}
        snap = store["hetek"].get(str(n), {})
        # weekly views: YouTube from Analytics days (exact), else the difference of two stored snapshots
        dset = [(m + dt.timedelta(days=i)).isoformat() for i in range(7)]
        heti, ossz = {}, {}
        if days and all(d in days for d in dset[:5]):
            heti["youtube"] = sum(days.get(d, {}).get("views", 0) for d in dset)
            ossz["youtube"] = sum(v["views"] for d, v in days.items() if d <= dset[-1])
        prev = store["hetek"].get(str(n - 1), {})
        for p in PLATFORMS:
            if p not in ossz:
                ossz[p] = snap.get("ossz", {}).get(p) if n < n_cur else now_tot.get(p)
            if p not in heti:
                a, b = prev.get("ossz", {}).get(p), ossz.get(p)
                heti[p] = (b - a) if (a is not None and b is not None) else None
            if n == n_cur and heti.get(p) is None and ossz.get(p) is not None and n == 1:
                heti[p] = ossz[p]
        # subscribers: Analytics (exact), else snapshot / now
        subs = None
        if days:
            subs = sum(v["subs"] for d, v in days.items() if d <= dset[-1])
        if subs is None: subs = snap.get("kovetok", {}).get("youtube") if n < n_cur else yt.get("subs_now")
        fbf = snap.get("kovetok", {}).get("facebook") if n < n_cur else fb.get("followers")
        pcts = [adat[it["key"]]["avg_pct"] for it in wk if it["key"] in adat and adat[it["key"]].get("avg_pct")]
        ytv = [yt_views(it) for it in wk if it["published"].get("youtube")]
        wpr = [t for d, t in prs if m <= d <= s]
        rows.append({
            "het": n, "het_tol": m.isoformat(), "feltoltes": up, "heti": heti, "ossz": ossz,
            "fejlesztes_ideje": (f"{min(d for d, _ in prs if m <= d <= s):%m.%d}-{max(d for d, _ in prs if m <= d <= s):%d}"
                                 if wpr else (snap.get("fejlesztes_ideje") or "")),
            "fejlesztes": "; ".join(wpr[:3]) + (f" (+{len(wpr) - 3})" if len(wpr) > 3 else "") if wpr else (snap.get("fejlesztes") or ""),
            "tartalek": snap.get("tartalek") if n < n_cur else None,
            "vegignezes": sum(pcts) / len(pcts) if pcts else None,
            "atlag": sum(ytv) / len(ytv) if ytv else None,
            "kovetok": {"youtube": subs, "facebook": fbf},
            "formatumok": {k: sum(1 for it in wk if fmt_kind(it) == k) for k, _ in FORMAT_HU},
            "videok": [(it.get("title"), yt_views(it)) for it in wk if it["published"].get("youtube")],
        })

    cur = rows[-1]
    q = load(QUEUE / "_index.json", {}).get("videos", [])
    cur["tartalek"] = sum(1 for v in q if v.get("status") in ("approved", "pending"))
    stock = len(list((ROOT / "forgatokonyvek").glob("*.json")))

    # store this week's snapshot (cumulative numbers the APIs cannot give later)
    store["hetek"][str(n_cur)] = {k: cur[k] for k in ("het_tol", "ossz", "kovetok", "tartalek", "fejlesztes", "fejlesztes_ideje")}
    store["hetek"][str(n_cur)]["mentve"] = dt.datetime.now(HU).strftime("%Y-%m-%d %H:%M")
    return {"mon": mon, "sun": sun, "het": n_cur, "rows": rows, "stock": stock, "yt": yt, "fb_err": fb.get("error"),
            "store": store, "now_tot": now_tot}


# ---------------------------------------------------------------- the sheet (same layout as the sample)
NCOL = 20
COL_W = [3.0, 2.2, 1.9, 1.9, 1.9, 1.9, 1.7, 2.0, 2.0, 2.0, 2.2, 2.2, 2.2, 1.7, 6.5, 1.9, 2.0, 2.0, 2.2, 2.2]  # cm


def grid(r):
    """the sheet as rows of cells: (text, colspan, style); style in head/title/sub/cell/num/bold/note/sign"""
    mon, sun, n = r["mon"], r["sun"], r["het"]
    G = []
    G.append([("", 4, "plain"), (f"{n}. Heti Jelentés", 10, "title"), ("", 6, "plain")])
    G.append([("", 7, "plain"), (date_range(mon), 6, "sub"), ("", 7, "plain")])
    G.append([("Csatorna neve, márka:", 3, "label"), (CHANNEL, 3, "bold"), (BRAND + " Studio", 4, "plain"),
              ("Platformok:", 3, "label"), ("YouTube Shorts, Facebook Reels, TikTok", 7, "bold")])
    G.append([("", NCOL, "plain")])
    G.append([("Csatorna", 1, "head"), ("Indulás hete", 1, "head"), ("Feltöltött videók", 4, "head"), ("Működés hete", 1, "head"),
              ("Heti megtekintés", 3, "head"), ("Össz. megtekintés", 3, "head"), ("Fejlesztés a héten", 2, "head"),
              ("Tartalék videó (db)", 1, "head"), ("Átl. végig-nézés", 1, "head"), ("Átl. megt. / videó", 1, "head"),
              ("Aktuális követők", 2, "head")])
    G.append([("", 1, "head"), ("", 1, "head"), ("YouTube", 1, "head"), ("Facebook", 1, "head"), ("TikTok", 1, "head"),
              ("összesen", 1, "head"), ("", 1, "head"), ("YouTube", 1, "head"), ("Facebook", 1, "head"), ("TikTok", 1, "head"),
              ("YouTube", 1, "head"), ("Facebook", 1, "head"), ("TikTok", 1, "head"), ("ideje", 1, "head"),
              ("leírása", 1, "head"), ("", 1, "head"), ("", 1, "head"), ("", 1, "head"), ("YouTube", 1, "head"), ("Facebook", 1, "head")])
    rows = r["rows"]
    total_rows = max(len(rows) + 3, 8)
    for i in range(total_rows):
        if i < len(rows):
            w = rows[i]
            up = w["feltoltes"]
            G.append([(CHANNEL if i == 0 else "", 1, "cell"),
                      (f"{START.isocalendar()[1]}. hét" if i == 0 else "", 1, "cell"),
                      *[(fmt(up[p]), 1, "num") for p in PLATFORMS], (fmt(sum(up.values())), 1, "num"),
                      (f"{w['het']}.", 1, "num"),
                      *[(fmt(w["heti"].get(p)), 1, "num") for p in PLATFORMS],
                      *[(fmt(w["ossz"].get(p)), 1, "num") for p in PLATFORMS],
                      (w["fejlesztes_ideje"], 1, "cell"), (w["fejlesztes"], 1, "small"),
                      (fmt(w["tartalek"]), 1, "num"), (fmt(w["vegignezes"], pct=True) if w["vegignezes"] else DASH, 1, "num"),
                      (fmt(round(w["atlag"])) if w["atlag"] else DASH, 1, "num"),
                      (fmt(w["kovetok"]["youtube"]), 1, "num"), (fmt(w["kovetok"]["facebook"]), 1, "num")])
        else:
            G.append([("", 6, "cellrow")] if False else [("", 1, "cell")] * 6 + [(f"{i + 1}.", 1, "num")] + [("", 1, "cell")] * 13)
    cur = rows[-1]
    up_all = {p: sum(w["feltoltes"][p] for w in rows) for p in PLATFORMS}
    heti_all = {p: (sum(w["heti"][p] for w in rows if w["heti"].get(p) is not None)
                    if any(w["heti"].get(p) is not None for w in rows) else None) for p in PLATFORMS}
    G.append([("Összesen:", 2, "bold"), *[(fmt(up_all[p]), 1, "numb") for p in PLATFORMS],
              (fmt(sum(up_all.values())), 1, "numb"), ("", 1, "numb"),
              *[(fmt(cur["heti"].get(p)), 1, "numb") for p in PLATFORMS],
              *[(fmt(cur["ossz"].get(p)), 1, "numb") for p in PLATFORMS],
              ("", 2, "numb"), (fmt(cur["tartalek"]), 1, "numb"), ("", 1, "numb"), ("", 1, "numb"),
              (fmt(cur["kovetok"]["youtube"]), 1, "numb"), (fmt(cur["kovetok"]["facebook"]), 1, "numb")])
    tot_views = sum(v for v in cur["ossz"].values() if v)
    tot_f = sum(v for v in cur["kovetok"].values() if v) if any(v is not None for v in cur["kovetok"].values()) else None
    G.append([("Mindösszesen:", 2, "bold"), (fmt(sum(up_all.values())), 4, "numb"), (DASH, 1, "numb"),
              (fmt(sum(v for v in cur["heti"].values() if v)), 3, "numb"), (fmt(tot_views), 3, "numb"),
              (DASH, 2, "numb"), (DASH, 1, "numb"), (DASH, 1, "numb"), (DASH, 1, "numb"), (fmt(tot_f), 2, "numb")])
    G.append([("", NCOL, "plain")])
    # bottom block (sample: takarmány készlet / felhasznált takarmány + egyéb megjegyzés)
    note = notes(r)
    G.append([(f"Tartalék forgatókönyv: {r['stock']} db", 6, "plain"), ("", 2, "plain"), ("Egyéb megjegyzés:", 12, "label")])
    G.append([("Videók a héten formátum szerint:", 6, "plain"), ("", 2, "plain"), (note[0] if note else "", 12, "small" if note else "plain")])
    used = [(hu, cur["formatumok"].get(k, 0)) for k, hu in FORMAT_HU if cur["formatumok"].get(k)]
    if not used: used = [("nem került ki videó", 0)]
    for j, (hu, c) in enumerate(used):
        G.append([("", 2, "plain"), (f"{c} db {hu}" if c else hu, 4, "plain"), ("", 2, "plain"),
                  (note[j + 1] if j + 1 < len(note) else "", 12, "small" if j + 1 < len(note) else "plain")])
    rest = note[len(used) + 1:]
    for t in rest:
        G.append([("", 8, "plain"), (t, 12, "small")])
    G.append([("Összesen:", 2, "bold"), (f"{sum(cur['feltoltes'].values())} feltöltés ({cur['feltoltes']['youtube']} videó)", 4, "plain"),
              ("", 14, "plain")])
    G.append([("", NCOL, "plain")])
    G.append([("", 3, "plain"), ("Dátum", 2, "label"), (f"{dt.datetime.now(HU):%Y. %m. %d.}", 3, "plain"), ("", 4, "plain"),
              (BRAND + " Studio (automatikus)", 5, "sign"), ("", 3, "plain")])
    G.append([("", 12, "plain"), ("aláírás", 5, "note"), ("", 3, "plain")])
    G.append([("", NCOL, "plain")])
    G.append([("Heti megtekintés: a hétfő-vasárnap (magyar idő) alatt kapott megtekintések; YouTube a YouTube Analytics napi "
               "adataiból, a többi az előző heti mentéshez képest. Össz. megtekintés: a hét végéig összesen. Átl. végignézés: a héten "
               "kitett videók átlagos végignézési aránya. TikTok: a videók piszkozatként mennek fel, a megtekintés a stúdióba beírt "
               "számokból jön. „—” = erre a hétre nincs adat.", NCOL, "note")])
    return G


def notes(r):
    cur, out = r["rows"][-1], []
    vids = sorted(cur["videok"], key=lambda x: -x[1])
    if vids:
        out.append(f"Legjobb videó a héten: „{vids[0][0]}” ({fmt(vids[0][1])} megtekintés).")
        if len(vids) > 1: out.append(f"Leggyengébb: „{vids[-1][0]}” ({fmt(vids[-1][1])}).")
    prev = r["rows"][-2] if len(r["rows"]) > 1 else None
    a, b = (prev or {}).get("heti", {}).get("youtube"), cur["heti"].get("youtube")
    if a and b is not None:
        out.append(f"YouTube az előző héthez képest: {'+' if b >= a else ''}{(b - a) / a * 100:.0f}%.")
    subs = cur["kovetok"].get("youtube")
    v90 = r["yt"].get("views_90")
    if subs is not None or v90 is not None:
        out.append("YouTube partnerprogram (bevételhez): " + (f"{fmt(subs)} / 1 000 feliratkozó" if subs is not None else "")
                   + (f", {fmt(v90)} / 10 000 000 Shorts-megtekintés 90 nap alatt." if v90 is not None else "."))
    if r["yt"].get("error"): out.append("YouTube-adat hiba: " + r["yt"]["error"][:150])
    return out


# ---------------------------------------------------------------- ODS writer (no extra package needed)
STYLES = {  # name: (bold, size pt, align, border, wrap, italic)
    "plain": (False, 10, "start", False, False, False), "label": (False, 10, "start", False, False, False),
    "title": (True, 16, "center", False, False, False), "sub": (True, 12, "center", False, False, False),
    "head": (True, 9, "center", True, True, False), "cell": (False, 10, "center", True, True, False),
    "num": (False, 10, "center", True, False, False), "numb": (True, 10, "center", True, False, False),
    "bold": (True, 10, "start", False, False, False), "small": (False, 8, "start", True, True, False),
    "note": (False, 8, "start", False, True, True), "sign": (True, 10, "center", False, False, False),
}


def ods_bytes(G, title):
    x = html.escape
    st = []
    for n, (b, size, al, border, wrap, it) in STYLES.items():
        st.append(f'<style:style style:name="s_{n}" style:family="table-cell"><style:table-cell-properties '
                  f'fo:border="{"0.5pt solid #000000" if border else "none"}" style:vertical-align="middle" '
                  f'fo:wrap-option="{"wrap" if wrap else "no-wrap"}"/><style:paragraph-properties fo:text-align="{al}"/>'
                  f'<style:text-properties fo:font-size="{size}pt"{" fo:font-weight=\"bold\"" if b else ""}'
                  f'{" fo:font-style=\"italic\"" if it else ""} style:font-name="Liberation Sans"/></style:style>')
    for i, w in enumerate(COL_W):
        st.append(f'<style:style style:name="co{i}" style:family="table-column"><style:table-column-properties style:column-width="{w}cm"/></style:style>')
    st.append('<style:style style:name="ro" style:family="table-row"><style:table-row-properties style:use-optimal-row-height="true"/></style:style>')
    rows = []
    for row in G:
        cells = []
        for text, span, s in row:
            sp = f' table:number-columns-spanned="{span}"' if span > 1 else ""
            val = ""
            if text:
                num = text.replace(" ", "")
                if s in ("num", "numb") and re.fullmatch(r"-?\d+", num):
                    val = f' office:value-type="float" office:value="{num}"'
                else:
                    val = ' office:value-type="string"'
            cells.append(f'<table:table-cell table:style-name="s_{s}"{sp}{val}>' + (f"<text:p>{x(text)}</text:p>" if text else "") + "</table:table-cell>")
            if span > 1: cells.append(f'<table:covered-table-cell table:number-columns-repeated="{span - 1}" table:style-name="s_{s}"/>')
        rows.append('<table:table-row table:style-name="ro">' + "".join(cells) + "</table:table-row>")
    cols = "".join(f'<table:table-column table:style-name="co{i}"/>' for i in range(NCOL))
    content = ('<?xml version="1.0" encoding="UTF-8"?><office:document-content '
               'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
               'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
               'xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" office:version="1.2">'
               '<office:font-face-decls><style:font-face style:name="Liberation Sans" svg:font-family="&apos;Liberation Sans&apos;" '
               'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0"/></office:font-face-decls>'
               f'<office:automatic-styles>{"".join(st)}</office:automatic-styles><office:body><office:spreadsheet>'
               f'<table:table table:name="{x(title)}">{cols}{"".join(rows)}</table:table></office:spreadsheet></office:body></office:document-content>')
    page = ('<?xml version="1.0" encoding="UTF-8"?><office:document-styles xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" '
            'office:version="1.2"><office:automatic-styles><style:page-layout style:name="pm1"><style:page-layout-properties '
            'fo:page-width="29.7cm" fo:page-height="21cm" style:print-orientation="landscape" fo:margin="1cm" style:scale-to-X="1" style:scale-to-Y="1"/>'
            '</style:page-layout></office:automatic-styles><office:master-styles><style:master-page style:name="Default" '
            'style:page-layout-name="pm1"/></office:master-styles></office:document-styles>')
    manifest = ('<?xml version="1.0" encoding="UTF-8"?><manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">'
                '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.spreadsheet"/>'
                '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
                '<manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/></manifest:manifest>')
    import io
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/vnd.oasis.opendocument.spreadsheet", compress_type=zipfile.ZIP_STORED)
        z.writestr("content.xml", content, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("styles.xml", page, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("META-INF/manifest.xml", manifest, compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def html_page(G, title, ods_name):
    x = html.escape
    css = {"title": "font-size:22px;font-weight:700;text-align:center", "sub": "font-size:15px;font-weight:700;text-align:center",
           "head": "font-weight:700;text-align:center;border:1px solid #000;font-size:11px;background:#f3f3f3",
           "cell": "text-align:center;border:1px solid #000", "num": "text-align:center;border:1px solid #000",
           "numb": "text-align:center;border:1px solid #000;font-weight:700", "bold": "font-weight:700",
           "small": "border:1px solid #000;font-size:11px", "note": "font-size:11px;font-style:italic;color:#444",
           "sign": "font-weight:700;text-align:center;border-bottom:1px dotted #000", "plain": "", "label": ""}
    trs = []
    for row in G:
        tds = "".join(f'<td colspan="{span}" style="{css.get(s, "")}">{x(text)}</td>' for text, span, s in row)
        trs.append(f"<tr>{tds}</tr>")
    cols = "".join(f'<col style="width:{w * 38:.0f}px">' for w in COL_W)
    return (f'<!DOCTYPE html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{x(title)}</title><style>body{{font-family:-apple-system,Helvetica,Arial,sans-serif;margin:12px;color:#000;background:#fff}}'
            'table{border-collapse:collapse;table-layout:fixed}td{padding:4px 5px;font-size:12px;vertical-align:middle;word-wrap:break-word}'
            '.wrap{overflow-x:auto;-webkit-overflow-scrolling:touch}.bar{margin:0 0 10px;font-size:14px}a{color:#0a58ca}</style></head><body>'
            f'<p class="bar"><a href="./">← Összes jelentés</a> · <a href="{x(ods_name)}" download>Letöltés táblázatként (.ods)</a></p>'
            f'<div class="wrap"><table>{cols}{"".join(trs)}</table></div></body></html>')


def index_page():
    files = sorted(OUTDIR.glob("*-het-*.html"), reverse=True)
    li = "".join(f'<li><a href="{f.name}">{html.escape(f.stem.replace("-het-", ". hét – ").replace("-", "."))}</a> · '
                 f'<a href="{f.stem}.ods" download>.ods</a></li>' for f in files)
    (OUTDIR / "index.html").write_text(
        '<!DOCTYPE html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Heti jelentések</title><style>body{font-family:-apple-system,Helvetica,Arial,sans-serif;margin:20px}li{margin:10px 0;font-size:17px}</style>'
        f'</head><body><h1>Heti jelentések – {CHANNEL}</h1><ul>{li}</ul></body></html>', encoding="utf-8")


def pages_url():
    owner, _, name = os.environ.get("GITHUB_REPOSITORY", "timeglass2026-ops/timesand").partition("/")
    return f"https://{owner}.github.io/{name}/jelentes/"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--het", help="a hét hétfője, pl. 2026-12-07 (alap: az utolsó lezárt hét)")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--no-notify", action="store_true", help="az értesítést a workflow küldi a mentés után")
    a = ap.parse_args()
    today = dt.datetime.now(HU).date()
    mon = dt.date.fromisoformat(a.het) if a.het else today - dt.timedelta(days=today.weekday() + 7)
    mon -= dt.timedelta(days=mon.weekday())
    if mon < START: mon = START
    r = build(mon, offline=a.offline)
    G = grid(r)
    name = f"{r['het']:02d}-het-{mon.isoformat()}"
    title = f"{r['het']}. Heti Jelentés {date_range(mon)}"
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / f"{name}.ods").write_bytes(ods_bytes(G, f"{r['het']}. hét"))
    (OUTDIR / f"{name}.html").write_text(html_page(G, title, f"{name}.ods"), encoding="utf-8")
    index_page()
    STORE.parent.mkdir(parents=True, exist_ok=True)
    STORE.write_text(json.dumps(r["store"], ensure_ascii=False, indent=1), encoding="utf-8")
    cur = r["rows"][-1]
    msg = (f"📋 Elkészült a **{title}**\n"
           f"Feltöltés: {sum(cur['feltoltes'].values())} ({', '.join(f'{P_HU[p]} {cur['feltoltes'][p]}' for p in PLATFORMS)})\n"
           f"Heti megtekintés: " + ", ".join(f"{P_HU[p]} {fmt(cur['heti'].get(p))}" for p in PLATFORMS) + "\n"
           f"YouTube-feliratkozók: {fmt(cur['kovetok']['youtube'])}\n\n"
           f"Megnyitás: {pages_url()}{name}.html\nTáblázat (.ods): {pages_url()}{name}.ods")
    print(msg)
    (STORE.parent / "utolso-ertesites.txt").write_text(msg, encoding="utf-8")
    if not a.no_notify and not a.offline:
        try:
            import github
            github.notify(msg)
        except Exception as e:
            print("értesítés hiba:", e)


if __name__ == "__main__":
    main()
