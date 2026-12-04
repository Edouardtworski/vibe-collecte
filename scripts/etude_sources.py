"""Étude ponctuelle (4/12, demande d'Eddy) : d'autres sources pour les médias lus via Google Actualités ?
1. Bluesky : compte du média, nombre de publications avec un lien vers son site en 24 h (comparé à Google Actualités).
2. Mastodon (mastodon.social) : le média a-t-il un compte ?
3. Common Crawl News (CC-NEWS) : retard du dernier fichier publié, et part de nos médias dans ce fichier.
Ne modifie rien."""
import gzip, io, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
from rss import FLUX, lire, items   # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (STRILLO etude)"}
def js(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)

GN = {m: u[3:] for m, us in FLUX.items() for u in us if u.startswith("gn:")}
AUTRES = {"Le Monde": "lemonde.fr", "Le Figaro": "lefigaro.fr", "Libération": "liberation.fr", "franceinfo": "francetvinfo.fr",
          "Le Parisien": "leparisien.fr", "Ouest-France": "ouest-france.fr", "20 Minutes": "20minutes.fr", "BFMTV": "bfmtv.com",
          "Mediapart": "mediapart.fr", "L'Équipe": "lequipe.fr"}
CIBLES = {**GN, **AUTRES}
maintenant = datetime.now(timezone.utc)
print("RAPPORT-DEBUT")
print("== BLUESKY (publications des 24 dernières heures avec un lien vers le site) ==")
G24 = "https://news.google.com/rss/search?q=site:{d}+when:1d&hl=fr&gl=FR&ceid=FR:fr"
tot = 0
for m, d in CIBLES.items():
    racine = d.split(".")[0].replace("-", "")
    try:
        acteurs = js("https://public.api.bsky.app/xrpc/app.bsky.actor.searchActors?" + urllib.parse.urlencode({"q": m, "limit": 8})).get("actors", [])
    except Exception as e:
        print(f"{m:26} recherche KO {e}"); continue
    choix = None
    for a in acteurs:
        h = a.get("handle", "").lower()
        if d in h or racine in h.replace("-", "").replace(".", "") or d in (a.get("description") or "").lower():
            choix = a; break
    if not choix:
        print(f"{m:26} pas de compte Bluesky trouvé ({', '.join(a.get('handle','') for a in acteurs[:3])})"); continue
    n = n_lien = 0; curseur = None; plus_vieux = maintenant
    for _ in range(4):
        q = {"actor": choix["handle"], "limit": 100, "filter": "posts_no_replies"}
        if curseur: q["cursor"] = curseur
        try:
            f = js("https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?" + urllib.parse.urlencode(q))
        except Exception as e:
            print(f"   fil KO {e}"); break
        for it in f.get("feed", []):
            p = it.get("post", {}); r = p.get("record", {})
            t = datetime.fromisoformat(r.get("createdAt", "1970-01-01T00:00:00+00:00").replace("Z", "+00:00"))
            plus_vieux = min(plus_vieux, t)
            if t < maintenant - timedelta(hours=24): continue
            if it.get("reason"): continue                      # partages d'autres comptes
            n += 1
            uri = ((p.get("embed") or {}).get("external") or {}).get("uri", "")
            if d in uri or d in json.dumps(r.get("facets", [])): n_lien += 1
        curseur = f.get("cursor")
        if not curseur or plus_vieux < maintenant - timedelta(hours=24): break
        time.sleep(0.3)
    try:
        g = len(items(lire(G24.format(d=d)))) if m in GN else None
    except Exception:
        g = None
    tot += n_lien
    print(f"{m:26} @{choix['handle']:32} {choix.get('followersCount', '?'):>8} abonnés · 24 h : {n:3} publications, {n_lien:3} avec lien"
          + (f" · Google 24 h : {g}{'+' if g == 100 else ''}" if g is not None else ""))
    time.sleep(0.3)
print(f"Total liens Bluesky 24 h : {tot}")

print("== MASTODON (mastodon.social) ==")
for m, d in list(GN.items())[:12]:
    try:
        r = js("https://mastodon.social/api/v2/search?" + urllib.parse.urlencode({"q": m, "type": "accounts", "limit": 5}))
        c = [a for a in r.get("accounts", []) if d.split(".")[0] in (a.get("url", "") + a.get("acct", "") + a.get("note", "")).lower()]
        print(f"{m:26} " + (f"{c[0]['acct']} · {c[0].get('followers_count')} abonnés · dernier message {c[0].get('last_status_at')}" if c else "aucun compte trouvé"))
    except Exception as e:
        print(f"{m:26} KO {e}")
    time.sleep(0.5)

print("== COMMON CRAWL NEWS ==")
mois = maintenant.strftime("%Y/%m")
try:
    with urllib.request.urlopen(urllib.request.Request(f"https://data.commoncrawl.org/crawl-data/CC-NEWS/{mois}/warc.paths.gz", headers=UA), timeout=60) as r:
        chemins = gzip.decompress(r.read()).decode().split()
    print(f"{len(chemins)} fichiers ce mois-ci ; derniers : {chemins[-3:]}")
    for c in chemins[-6:]:
        t = re.search(r"CC-NEWS-(\d{14})", c)
        if t:
            print(f"   {c.split('/')[-1]} : retard {(maintenant - datetime.strptime(t.group(1), '%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)).total_seconds() / 3600:.1f} h")
    hotes, n, premier, dernier = {}, 0, None, None
    req = urllib.request.Request("https://data.commoncrawl.org/" + chemins[-1], headers=UA)
    with urllib.request.urlopen(req, timeout=600) as r:
        for ligne in gzip.GzipFile(fileobj=r):
            if ligne.startswith(b"WARC-Target-URI:"):
                h = urllib.parse.urlparse(ligne.split(b" ", 1)[1].strip().decode(errors="ignore")).hostname or ""
                hotes[h] = hotes.get(h, 0) + 1; n += 1
            elif ligne.startswith(b"WARC-Date:"):
                v = ligne.split(b" ", 1)[1].strip().decode(); premier = premier or v; dernier = v
    fr = sum(v for h, v in hotes.items() if h.endswith(".fr"))
    print(f"Dernier fichier : {n} pages, du {premier} au {dernier} ; sites en .fr : {fr}")
    for m, d in CIBLES.items():
        v = sum(x for h, x in hotes.items() if h == d or h.endswith("." + d))
        print(f"   {m:26} {v}")
except Exception as e:
    print("Common Crawl KO :", e)
print("RAPPORT-FIN")
