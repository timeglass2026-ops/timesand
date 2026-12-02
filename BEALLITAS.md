# TimeGlass Studio: 0 Ft-os napi videóautomata, beállítás lépésről lépésre

**Költség: 0 Ft.** Csak a meglévő Claude-előfizetésed kell. Minden más ingyenes: a GitHub (itt fut és itt van az irányítópultod), a YouTube és a Meta saját felülete, és a beépített narrátorhang.

## Mit csinál minden nap, magától
1. **Reggel 5–6 óra körül** a rendszer kivesz a tartalékból 3 kész angol „What if…” történetet, és legyártja a 3 gyors, filmszerű videót kellemes férfi narrátorhanggal és felirattal, a végén a „YOU ONLY HAVE ONE LIFE. DON'T MISS IT.” zárókártyával.
2. A videók megjelennek a **saját irányítópultodon (TimeGlass Studio)**, amit telefonon és gépen is megnyithatsz. Mindegyik videó alatt 3 gomb van:
   - ✅ **Mehet**: lefoglalja a következő szabad időpontot (alapból 8:00, 13:00 vagy 19:30)
   - ✏️ **Módosítás**: beírod, mit változtasson (akár magyarul)
   - ❌ **Ne**: az a videó nem megy ki
3. A pultról értesítést kapsz a telefonodra a **GitHub appon** keresztül: amikor új videó vár, amikor valami kikerült, és ha hiba van.
4. A megadott időpontban a rendszer **magától feltölti** a videót YouTube Shortsra, Instagram Reelsre és a Facebook-oldaladra. A linkek megjelennek a pult **Kikerült** fülén.
5. **TikTok:** a pulton van egy ⬇ letöltés és egy 📋 szövegmásolás gomb. Ezekkel 2 koppintás feltenni (lásd lent, miért kézi).
6. **Naponta kétszer egy Claude-feladat** (a Claude-előfizetésedből) új történeteket ír a tartalékba, és elvégzi a kért módosításokat. Az új változat ezután megjelenik a pulton.

A pulton még ezek vannak: **Beütemezve** fül (↩ visszavonással), **Beállítások** (napi darabszám, időpontok, automatikus jóváhagyás, narrátorhang ki/be), és egy **▶ Gyártás** gomb, ha azonnal kérsz új videókat.

**Egy korlát:** egy módosítás nem azonnal készül el, hanem a következő Claude-futáskor, vagyis legfeljebb kb. 12 óra múlva.

Az első beállítás kb. 1,5 óra, és gép kell hozzá. Utána csak a pultot használod.

---

## 1. Fiókok (ha még nincsenek)
- **YouTube-csatorna** a Google-fiókodon.
- **Facebook-oldal** (nem a személyes profilod).
- **Instagram-fiók professzionálisra állítva** (Beállítások → Fióktípus → Alkotói vagy Vállalati), és **összekötve a Facebook-oldallal** (az oldal beállításainál: Kapcsolt fiókok → Instagram).
- **TikTok-fiók.**
- **GitHub-fiók** (lásd 5. lépés).

## 2. YouTube (ingyenes Google API)
Ehhez számítógép kell (böngésző), és egyszer kell megcsinálni.
1. Nyisd meg: https://console.cloud.google.com → fent **Projekt kiválasztása → Új projekt**, név: `timeglass`.
2. Bal menü → **API-k és szolgáltatások → Könyvtár** → keresd: **YouTube Data API v3** → **Engedélyezés**.
3. **OAuth hozzájárulási képernyő** (OAuth consent screen): típus **External**, alkalmazásnév `TimeGlass`, e-mail a sajátod. A **Test users** közé add hozzá a saját Google-fiókodat. A végén nyomd meg a **Publish app / Közzététel** gombot („In production”). Ez azért kell, mert teszt módban a kulcs 7 nap után lejár. Ellenőrzést nem kell kérned, mert csak te használod.
4. **Hitelesítő adatok → Hitelesítő adatok létrehozása → OAuth-ügyfélazonosító**, típus: **Webalkalmazás**. Az *Engedélyezett átirányítási URI* legyen: `https://developers.google.com/oauthplayground`. Mentés után kapsz egy **Client ID**-t és egy **Client secret**-et: ez a `YT_CLIENT_ID` és a `YT_CLIENT_SECRET`.
5. Nyisd meg: https://developers.google.com/oauthplayground → jobb felül a ⚙️ fogaskerék → pipáld be: **Use your own OAuth credentials** → írd be a Client ID-t és a secretet.
6. Bal oldalt a mezőbe írd be: `https://www.googleapis.com/auth/youtube.upload` → **Authorize APIs** → válaszd ki a YouTube-csatornád fiókját. Ha azt írja, hogy *nem ellenőrzött alkalmazás*: **Speciális → Tovább** (ez a saját alkalmazásod).
7. **Exchange authorization code for tokens** → a megjelenő **Refresh token** a `YT_REFRESH_TOKEN`.

⚠️ **Korlát:** a Google szabálya szerint egy új, még nem ellenőrzött API-projektből feltöltött videók **privátként** jelennek meg. Hogy nyilvánosak legyenek, ki kell tölteni az ingyenes YouTube API-ellenőrzési (audit) űrlapot: https://support.google.com/youtube/contact/yt_api_form. Ez pár hétig is eltarthat. Addig a videók privátként kerülnek fel, és a YouTube Studióban egy kattintással nyilvánossá teheted őket.

## 2b. Elemző kulcs (hol lapoznak el a nézők) – 5 perc
A posztoló kulcs csak feltölteni tud, a statisztikát nem látja (ezért írt az elemző 403-at). Egy MÁSODIK kulcs kell:
1. https://console.cloud.google.com → ugyanaz a projekt → **API-k és szolgáltatások → Könyvtár** → keresd: **YouTube Analytics API** → **Engedélyezés**.
2. https://developers.google.com/oauthplayground → ⚙️ → **Use your own OAuth credentials** (ugyanaz a Client ID és secret).
3. Bal oldalt a mezőbe írd be EGYSZERRE ezt a hármat, szóközzel elválasztva:
   `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/yt-analytics.readonly`
   → **Authorize APIs** → a timeglass2026 fiók → mindhárom engedélyt pipáld be.
4. **Exchange authorization code for tokens** → a **Refresh token**-t mentsd el a GitHubon ÚJ titokként: **Settings → Secrets and variables → Actions → New repository secret**, név: `YT_ANALYTICS_REFRESH_TOKEN`.
5. Kész: a következő futásnál (max. 6 óra) az Elemzés fülön megjelenik a nézési görbe, és jelenetenként látszik, hol kell jobb jelenet.
Amíg ez nincs meg, a számokat a pult Elemzés fülén kézzel is be lehet írni (megtekintés, „ottmaradt %”, átlag %), vagy Claude kiolvassa a Studióból.

## 3. Instagram + Facebook (saját Meta-alkalmazás, ingyenes)
1. Nyisd meg: https://developers.facebook.com → **Saját alkalmazások → Alkalmazás létrehozása**. Típusnak válaszd a **Vállalati (Business)** típust, név: `TimeGlass`.
2. Az alkalmazás maradhat **fejlesztői módban**. Mivel te vagy az adminja, és a saját oldaladra posztolsz, nem kell Meta-ellenőrzés.
3. Nyisd meg az **Eszközök → Graph API Explorer** oldalt: https://developers.facebook.com/tools/explorer
   - Jobb oldalt válaszd ki a `TimeGlass` alkalmazást.
   - **Add permissions**: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`, `business_management`
   - **Generate Access Token** → engedélyezd az oldaladat és az Instagram-fiókodat.
4. Tedd hosszú lejáratúvá: kattints a token melletti ⓘ ikonra → **Open in Access Token Tool** → **Extend Access Token**. Másold ki az új tokent, és tedd vissza az Explorerbe.
5. Az Explorerben futtasd ezt: `me/accounts` → **Submit**. Az oldalad sorában:
   - az `id` a `FB_PAGE_ID`
   - az `access_token` a `META_PAGE_TOKEN` (ez nem jár le)
6. Futtasd ezt (a számot cseréld az oldal id-jára): `123456789?fields=instagram_business_account` → a kapott `id` az `IG_USER_ID`.

## 4. TikTok (kézi, 2 koppintás)
A TikTok ingyen csak privát videót enged feltölteni, amíg egy hosszadalmas ellenőrzésen át nem megy az alkalmazás. Ezért a pult **Beütemezve** és **Kikerült** fülén ott van minden, ami kell:
1. **⬇ Videó letöltése**, és mentsd a galériába.
2. **📋 Szöveg másolása**
3. TikTok app → **+** → válaszd ki a videót → illeszd be a szöveget → kapcsold be az **AI által generált tartalom** kapcsolót → **Közzététel**.

## 5. GitHub (itt fut minden, és itt van az irányítópult, ingyen)
1. ✅ Kész: a tároló megvan (`timeglass2026-ops/timesand`, nyilvános), és a fájlokat Claude feltöltötte.
2. A tároló beállításai: https://github.com/timeglass2026-ops/timesand/settings
3. Ha nem tudod, hol van valami: a tároló oldalán fent a **Settings** fül (fogaskerék).
4. **Settings → Secrets and variables → Actions → Secrets** fül, *New repository secret*:
   - `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`
   - `META_PAGE_TOKEN`
   
   Ugyanott a **Variables** fülön, *New repository variable*: `FB_PAGE_ID`, `IG_USER_ID`
5. **Settings → Actions → General → Workflow permissions**: válaszd a **Read and write permissions** lehetőséget → Save.
6. **Actions** fül → kapcsold be a workflow-kat, ha kéri.
7. **Az irányítópult bekapcsolása:** https://github.com/timeglass2026-ops/timesand/settings/pages → **Build and deployment → Source: Deploy from a branch**, Branch: `main`, mappa: **`/docs`** (nem `/(root)`!) → Save. 2–5 perc múlva a pult itt lesz: https://timeglass2026-ops.github.io/timesand/ Ezt mentsd el a telefonod kezdőképernyőjére (Megosztás → Főképernyőhöz adás).

Amelyik platform kulcsát nem adod meg, oda egyszerűen nem tölt fel. Így akár egy platformmal is el lehet indulni.

## 6. Belépés a pultra és értesítések
1. **Kulcs a pulthoz** (egyszer kell, eszközönként):
   GitHub → jobb felül a profilképed → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**
   - Repository access: **Only select repositories** → `timesand`
   - Permissions: **Contents: Read and write**, **Actions: Read and write**
   - Expiration: 1 év → Generate → másold ki, és illeszd be a pult belépő oldalán.
2. **Értesítés a telefonodra:** telepítsd a **GitHub** appot, lépj be, és a tárolódnál nyomd meg a **Watch → All Activity** gombot. Az app beállításainál engedélyezd az értesítéseket. A rendszer minden fontos eseménynél ír egy megjegyzést a „TimeGlass Studio értesítések” bejegyzéshez, és erről push-értesítést kapsz.

## 7. Claude összekötése (új történetek és módosítások)
✅ Kész. A GitHub össze van kötve a Claude-dal, és be van állítva a napi kétszeri **Claude-feladat** (3:43 és 15:43). A `CLAUDE_FELADAT.md` alapján:
   - elvégzi a pulton kért módosításokat
   - a tartalékot mindig feltölti 21 történetre (napi 3 videónál ez 1 hétre elég)
   - minden futása egy új szálként látszik a Claude-projektben

Az induló 9 történet (3 nap) már benne van a `forgatokonyvek` mappában, így az automata a Claude-feladat nélkül is azonnal tud indulni.

## 8. Első próba
1. Nyisd meg a pultot → **▶ Gyártás** (kétszer koppints).
2. Kb. 15–30 perc múlva megjelennek a videók a **Jóváhagyásra vár** fülön. Az első futás tovább tart, mert letölti az ingyenes hangot.
3. Nyomd meg a ✅ **Mehet** gombot. Pár percen belül megkapja az időpontot, és akkor ki is kerül.

## Ha valami nem megy
- **„Nincs pultom” / 404 a pult címén:** a Pages nincs bekapcsolva, vagy a mappa `/(root)` maradt `/docs` helyett (5/7. lépés). Bekapcsolás után 2–5 perc.
- **A belépésnél hibát ír:** a tároló mezőbe írhatod így is: `timeglass2026-ops/timesand` vagy a teljes GitHub-linket. A kulcsnál ellenőrizd, hogy a timesand tárolóhoz szól, és Contents + Actions joga *Read and write*.
- **Egy gomb után nem frissül azonnal:** a gombnyomás azonnal mentődik, a háttérfolyamat 1–10 percen belül dolgozza fel. Ha a kulcsnak nincs Actions joga, max. 10 perc.
- **Nem jöttek reggel videók:** nézd meg a GitHub appban az ⚠️ értesítést, vagy a tároló **Actions** fülét. Ha üres a tartalék, a Claude-feladat a következő futásnál pótolja.
- **Hiba esetén** a GitHub appban értesítést kapsz egy linkkel. Másold be ide a szálba, és kijavítom.

## Hasznos tudnivalók
- **Ha nem nyomsz gombot:** a videó vár, nem megy ki magától. A Beállításokban bekapcsolhatod az automatikus jóváhagyást.
- **AI-jelölés:** a rendszer YouTube-on és Instagramon AI-tartalomként jelöli a videókat. TikTokon kapcsold be kézzel.
- **A stílus követi a videógyártót:** a Claude-feladat mindig az aktuális stílusleírás szerint ír (`engine/SCRIPT_FORMAT.md`, „STANDARD CONCEPT”), így ha stílust váltasz, az új történetek magától igazodnak.
- **A régi videófájlok** 21 nap után törlődnek a tárolóból. A platformokon természetesen megmaradnak.
