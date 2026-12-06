"""STRILLO · veille tendances (5/12/2026, demande d'Eddy) — module d'essai, séparé du jeu.

Toutes les 15 minutes, relève les sujets tendance en France et les range dans la table `tendances` (supabase/tendances.sql) :
  · google    : recherches tendance France (flux RSS public de Google Trends) ;
  · youtube   : vidéos tendance France (API YouTube Data, « mostPopular », secret YOUTUBE_API_KEY ; sans clé : sauté) ;
  · reddit    : r/france et r/popular vu de France (pages publiques .json, sinon flux RSS) ;
  · bluesky   : messages des comptes officiels d'agences (AFP : afp.com) lus par l'API publique de Bluesky (6/12, demande d'Eddy) ;
  · wikipedia : chaque heure, les 50 pages de Wikipédia FR les plus vues (fichiers horaires publics de Wikimedia,
                publiés environ 1 h après l'heure ; ordinateur + mobile additionnés).
Chaque sujet garde l'heure de sa première apparition (Wikipédia : le début de l'heure des consultations).
Ne lit ni n'écrit aucune table du jeu. Rien n'est affiché dans le jeu.

Usage : python3 scripts/tendances.py [MINUTES]  (boucle pendant MINUTES, 0 = un seul relevé)
        python3 scripts/tendances.py histo JOURS  (historique horaire de Wikipédia FR, lancé à la main)
        python3 scripts/tendances.py histo google (tendances Google Trends des 7 derniers jours, avec leur heure de départ)
        python3 scripts/tendances.py histo bluesky (messages Bluesky des 30 derniers jours des comptes suivis)
        python3 scripts/tendances.py histo courbes NB JOURS [DÉCALAGE] (courbe de recherche Google heure par heure des NB mots cotés les plus cités)
"""
import gzip
import urllib.error
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presse import Supabase, norm                 # noqa: E402

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
UA_REDDIT = "linux:fr.strillo.veille:1.0 (veille des tendances, contact@strillo.fr)"
UA_WIKI = "STRILLO-veille/1.0 (https://strillo.fr ; contact@strillo.fr)"

# espaces de noms Wikipédia FR à écarter (pages techniques)
WIKI_NS = ("Spécial:", "Special:", "Fichier:", "Catégorie:", "Portail:", "Wikipédia:", "Aide:", "Modèle:", "Utilisateur:",
           "Discussion", "Projet:", "Média:", "Module:", "Sujet:", "MediaWiki:", "Référence:", "Livre:", "Utilisatrice:")
WIKI_EXCLUS = {"Wikipédia:Accueil_principal", "Main_Page", "-", "Accueil", "Cookie_statement"}


def lire(url, ua=UA, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Language": "fr-FR,fr;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def nettoie(t):
    return " ".join((t or "").split())


def local(tag):
    return tag.rsplit("}", 1)[-1]


# ───── Google Trends ─────
def google():
    lignes, err = [], None
    for url in ("https://trends.google.com/trending/rss?geo=FR", "https://trends.google.fr/trending/rss?geo=FR"):
        try:
            racine = ET.fromstring(lire(url))
            for i, item in enumerate(racine.iter("item")):
                d = {local(e.tag): (e.text or "") for e in item}
                t = nettoie(d.get("title"))
                if not t:
                    continue
                lignes.append({"sujet": t, "cle": norm(t), "rang": i + 1,
                               "info": {"volume": d.get("approx_traffic"), "publie": d.get("pubDate")}})
            if lignes:
                return lignes, None
        except Exception as e:
            err = f"{url} : {e}"
    return lignes, err


# ───── YouTube ─────
def youtube():
    cle = os.environ.get("YOUTUBE_API_KEY", "")
    if not cle:
        return [], "pas de clé YOUTUBE_API_KEY"
    url = ("https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics&chart=mostPopular&regionCode=FR"
           "&hl=fr&maxResults=50&key=" + urllib.parse.quote(cle))
    try:
        d = json.loads(lire(url))
    except Exception as e:
        return [], f"YouTube : {str(e).replace(cle, '***')}"
    lignes = []
    for i, v in enumerate(d.get("items", [])):
        s, st = v.get("snippet", {}), v.get("statistics", {})
        t = nettoie(s.get("title"))
        if t:
            lignes.append({"sujet": t, "cle": norm(t), "rang": i + 1,
                           "info": {"id": v.get("id"), "chaine": s.get("channelTitle"), "publie": s.get("publishedAt"),
                                    "vues": st.get("viewCount"), "cat": s.get("categoryId")}})
    return lignes, None


# ───── Reddit ─────
# Reddit refuse les pages publiques aux machines GitHub (403 « Blocked », vu le 5/12). Avec une appli Reddit
# (secrets REDDIT_ID et REDDIT_SECRET), on passe par l'API officielle (oauth.reddit.com), acceptée depuis ces machines.
_jeton = {"v": None, "fin": 0}


def jeton_reddit():
    rid, sec = os.environ.get("REDDIT_ID", ""), os.environ.get("REDDIT_SECRET", "")
    if not rid or not sec:
        return None
    if _jeton["v"] and time.time() < _jeton["fin"] - 120:
        return _jeton["v"]
    import base64
    req = urllib.request.Request("https://www.reddit.com/api/v1/access_token", data=b"grant_type=client_credentials",
                                 headers={"User-Agent": UA_REDDIT, "Authorization": "Basic " + base64.b64encode(f"{rid}:{sec}".encode()).decode(),
                                          "Content-Type": "application/x-www-form-urlencoded"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read())
    _jeton["v"], _jeton["fin"] = d.get("access_token"), time.time() + int(d.get("expires_in", 3600))
    return _jeton["v"]


def lire_reddit(chemin):
    jt = jeton_reddit()
    if jt:
        req = urllib.request.Request("https://oauth.reddit.com" + chemin, headers={"User-Agent": UA_REDDIT, "Authorization": "bearer " + jt})
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.read()
    return lire("https://www.reddit.com" + chemin.replace("/hot?", "/hot.json?"), UA_REDDIT)


def reddit():
    lignes, erreurs, vus = [], [], set()
    for nom, url in (("r/france", "/r/france/hot?limit=50&raw_json=1"),
                     ("populaire FR", "/r/popular/hot?geo_filter=FR&limit=50&raw_json=1")):
        try:
            d = json.loads(lire_reddit(url))
            postes = [c.get("data", {}) for c in d.get("data", {}).get("children", [])]
            postes = [{"titre": p.get("title"), "sub": p.get("subreddit_name_prefixed"), "score": p.get("score"),
                       "comm": p.get("num_comments"), "lien": "https://www.reddit.com" + (p.get("permalink") or ""),
                       "epingle": p.get("stickied")} for p in postes]
        except Exception as e:
            try:                                          # secours : flux Atom public
                flux = "https://old.reddit.com" + url.replace("/hot?", "/hot/.rss?")
                racine = ET.fromstring(lire(flux, UA_REDDIT))
                postes = []
                for en in racine.iter():
                    if local(en.tag) != "entry":
                        continue
                    d = {local(x.tag): x for x in en}
                    postes.append({"titre": (d["title"].text if "title" in d else ""), "sub": None, "score": None, "comm": None,
                                   "lien": d["link"].get("href") if "link" in d else None, "epingle": False})
            except Exception as e2:
                erreurs.append(f"{nom} : {e} / RSS : {e2}"); continue
        rang = 0
        for p in postes:
            t = nettoie(p["titre"])
            if not t or p.get("epingle"):
                continue
            rang += 1
            c = norm(t)
            if c in vus:
                continue
            vus.add(c)
            lignes.append({"sujet": t, "cle": c, "rang": rang,
                           "info": {"liste": nom, "sub": p["sub"], "score": p["score"], "comm": p["comm"], "lien": p["lien"]}})
    return lignes, "; ".join(erreurs) or None


# ───── Bluesky (comptes d'agences de presse) ─────
# 6/12 (demande d'Eddy) : l'AFP n'est lisible gratuitement ni sur X (API payante) ni ailleurs ; son compte officiel Bluesky
# (afp.com, « Agence France-Presse », vérifié) publie 10 à 15 messages par jour sur les grandes infos.
BSKY_COMPTES = ("afp.com",)


def bluesky(depuis_h=3, pages=1):
    """Messages (sans réponses ni partages) des comptes BSKY_COMPTES publiés depuis depuis_h heures."""
    lignes, erreurs = [], []
    limite = datetime.now(timezone.utc) - timedelta(hours=depuis_h)
    for compte in BSKY_COMPTES:
        curseur = ""
        for _ in range(pages):
            url = ("https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?filter=posts_no_replies&limit=100&actor="
                   + compte + (f"&cursor={urllib.parse.quote(curseur)}" if curseur else ""))
            try:
                d = json.loads(lire(url))
            except Exception as e:
                erreurs.append(f"{compte} : {e}"); break
            fini = False
            for f in d.get("feed", []):
                if f.get("reason"):                       # partage d'un autre compte
                    continue
                post = f.get("post", {}); rec = post.get("record", {})
                quand = rec.get("createdAt", "")
                try:
                    q = datetime.fromisoformat(quand.replace("Z", "+00:00"))
                except Exception:
                    continue
                if q < limite:
                    fini = True; continue
                t = nettoie(rec.get("text"))
                if not t:
                    continue
                ext = (post.get("embed") or {}).get("external") or {}
                lignes.append({"sujet": t[:300], "cle": norm(t)[:300], "vu": q.isoformat(),
                               "info": {"compte": compte, "uri": post.get("uri"), "lien": ext.get("uri"),
                                        "titre_lien": ext.get("title"), "partages": post.get("repostCount"),
                                        "likes": post.get("likeCount")}})
            curseur = d.get("cursor") or ""
            if fini or not curseur:
                break
            time.sleep(1)
    return lignes, "; ".join(erreurs) or None


# ───── Wikipédia (chaque heure) ─────
def wikipedia(heure):
    """heure : datetime UTC du début de l'heure. Renvoie (lignes, erreur) ; lignes vides + erreur 'pas encore' si non publié."""
    nomf = heure.strftime("pageviews-%Y%m%d-%H0000.gz")
    url = heure.strftime("https://dumps.wikimedia.org/other/pageviews/%Y/%Y-%m/") + nomf
    req = urllib.request.Request(url, headers={"User-Agent": UA_WIKI})
    vues, vu_fr = {}, False
    try:
        with urllib.request.urlopen(req, timeout=300) as r, gzip.GzipFile(fileobj=r) as g:
            for ligne in g:
                dom, _, reste = ligne.partition(b" ")
                if dom in (b"fr", b"fr.m"):
                    vu_fr = True
                    parts = reste.split(b" ")
                    if len(parts) < 2:
                        continue
                    titre, n = parts[0].decode("utf-8", "replace"), int(parts[1] or 0)
                    if titre in WIKI_EXCLUS or titre.startswith(WIKI_NS):
                        continue
                    v = vues.setdefault(titre, [0, 0])
                    v[0 if dom == b"fr" else 1] += n
                elif vu_fr and dom > b"fr.m":
                    break                                 # fichier trié par wiki : inutile de lire la suite
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, "pas encore publié"
        return [], f"Wikipédia {nomf} : {e}"
    except Exception as e:
        return [], f"Wikipédia {nomf} : {e}"
    top = sorted(vues.items(), key=lambda kv: -(kv[1][0] + kv[1][1]))[:50]
    debut = heure.replace(tzinfo=timezone.utc).isoformat()
    lignes = []
    for i, (titre, (ordi, mobile)) in enumerate(top):
        t = urllib.parse.unquote(titre).replace("_", " ")
        lignes.append({"sujet": t, "cle": norm(t), "rang": i + 1, "vu": debut,
                       "info": {"vues": ordi + mobile, "ordinateur": ordi, "mobile": mobile, "heure": debut,
                                "lien": "https://fr.wikipedia.org/wiki/" + titre}})
    return lignes, None


def noter(sb, source, lignes, err):
    try:
        n = sb.appel("POST", "/rest/v1/rpc/noter_tendances", {"p_source": source, "lignes": lignes or [], "p_erreur": err})
        print(f"  {source:9s} : {len(lignes or [])} sujets, {n} nouveaux" + (f" · {err}" if err else ""), flush=True)
    except Exception as e:
        print(f"  {source:9s} : enregistrement impossible : {e}", flush=True)


def releve(sb, wiki_faites):
    print(datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), flush=True)
    for nom, f in (("google", google), ("youtube", youtube), ("reddit", reddit), ("bluesky", bluesky)):
        try:
            lignes, err = f()
        except Exception as e:
            lignes, err = [], str(e)
        if nom == "youtube" and err and err.startswith("pas de clé"):
            print("  youtube   : sauté (pas de clé YOUTUBE_API_KEY)", flush=True)
            continue
        noter(sb, nom, lignes, err)
    # Wikipédia : les heures terminées depuis 3 h au plus, pas encore relevées
    maint = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0, tzinfo=None)
    for k in (3, 2, 1):
        h = maint - timedelta(hours=k)
        if h in wiki_faites:
            continue
        lignes, err = wikipedia(h)
        if lignes is None:                                # pas encore publié : on réessaiera au prochain relevé
            continue
        wiki_faites.add(h)
        noter(sb, "wikipedia", lignes, err)


def tendances_google_7j(heures=168):
    """Liste « Tendances du moment » de Google Trends sur les dernières heures (168 = 7 jours), avec l'heure de départ de
    chaque tendance. Point d'accès interne de la page trends.google.com/trending (non documenté : peut changer).
    Plusieurs variantes de la requête sont essayées ; la première qui répond est gardée."""
    variantes = []
    for h in (heures, 48, 24):
        for lang in ("fr", "fr-FR", "en-US"):
            for qs in ("?rpcids=i0OFE&source-path=%2Ftrending&hl=fr&rt=c", "?hl=fr"):
                variantes.append((h, lang, qs))
    dernier = ""
    for h, lang, qs in variantes:
        corps = urllib.parse.urlencode({"f.req": json.dumps([[["i0OFE", json.dumps([None, None, "FR", 0, lang, h, 1]), None, "generic"]]])}).encode()
        req = urllib.request.Request("https://trends.google.com/_/TrendsUi/data/batchexecute" + qs, data=corps, method="POST",
                                     headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                brut = r.read().decode("utf-8", "replace")
        except Exception as e:
            dernier = str(e); print(f"  variante {h} h / {lang} / {qs[:20]} : {e}"); continue
        dernier = brut[:300]
        for ligne in brut.splitlines():
            if '"i0OFE"' not in ligne or "wrb.fr" not in ligne:
                continue
            try:
                bloc = json.loads(ligne)
            except Exception:
                continue
            for x in bloc:
                if isinstance(x, list) and len(x) > 2 and x[1] == "i0OFE" and x[2]:
                    print(f"  variante retenue : {h} h / {lang} / {qs}")
                    return json.loads(x[2]), brut
        print(f"  variante {h} h / {lang} / {qs[:20]} : {brut.strip()[-160:]}")
        time.sleep(2)
    return None, dernier


def histo_google(sb):
    try:
        donnees, brut = tendances_google_7j()
    except Exception as e:
        print("Google Trends 7 jours : échec :", e); return
    if not donnees:
        print("Réponse inattendue :", brut[:1500]); return
    liste = donnees[1] if len(donnees) > 1 and isinstance(donnees[1], list) else []
    print(f"{len(liste)} tendances reçues ; exemple brut : {json.dumps(liste[0], ensure_ascii=False)[:700] if liste else '—'}")

    def champ(t, i):
        return t[i] if isinstance(t, list) and len(t) > i else None
    lignes = []
    for i, t in enumerate(liste):
        mot = nettoie(champ(t, 0))
        debut, fin = champ(t, 3), champ(t, 4)
        debut = debut[0] if isinstance(debut, list) and debut else None
        fin = fin[0] if isinstance(fin, list) and fin else None
        if not mot or not debut:
            continue
        vu = datetime.fromtimestamp(int(debut), timezone.utc).isoformat()
        assoc = champ(t, 9)
        lignes.append({"sujet": mot, "cle": norm(mot), "rang": i + 1, "vu": vu,
                       "info": {"volume": champ(t, 6), "hausse": champ(t, 8), "debut": vu,
                                "fin": datetime.fromtimestamp(int(fin), timezone.utc).isoformat() if fin else None,
                                "proches": assoc[:10] if isinstance(assoc, list) else None, "histo": True}})
    for k in range(0, len(lignes), 200):
        noter(sb, "google", lignes[k:k + 200], None)
    print(f"Historique Google Trends : {len(lignes)} tendances sur 7 jours enregistrées.")


# ───── Google Trends : courbe de recherche heure par heure des mots déjà cotés (5/12, demande d'Eddy) ─────
def google_courbes(sb, nb, jours, decalage=0, par_jour=False):
    """Pour les `nb` mots cotés les plus cités, intérêt de recherche Google en France heure par heure sur `jours` jours
    (par tranches de 7 jours : Google ne donne l'heure par heure que sur 7 jours au plus par demande).
    par_jour (6/12) : un point par jour, par tranches de 180 jours (source « google_jour »), pour l'historique long.
    Les mots déjà relevés pour cette source sont sautés ; arrêt si la base approche de sa limite (380 Mo).
    Points d'accès de la page Explorer (non documentés) : explore → jeton → widgetdata/multiline."""
    import http.cookiejar
    pj = http.cookiejar.CookieJar()
    ouvre = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(pj))
    ent = {"User-Agent": UA, "Accept-Language": "fr-FR,fr;q=0.9"}

    def get(url):
        with ouvre.open(urllib.request.Request(url, headers=ent), timeout=40) as r:
            return r.read().decode("utf-8", "replace")
    try:
        get("https://trends.google.com/trends/explore?geo=FR&hl=fr")      # cookie NID
    except Exception as e:
        print("Accueil Google Trends :", e)
    source = "google_jour" if par_jour else "google"

    def taille():
        try:
            return float(sb.appel("POST", "/rest/v1/rpc/taille_base", {}) or 0) / 1e6
        except Exception as e:
            print("taille de la base inconnue :", e); return 0
    mo = taille(); print(f"Base : {mo:.0f} Mo", flush=True)
    if mo > 380:
        print("Base trop pleine : rien n'est lancé."); return
    mots = sb.appel("GET", f"/rest/v1/cotes?select=titre,mentions24h&sensible=eq.false&order=mentions24h.desc&limit={nb}&offset={decalage}") or []
    print(f"{len(mots)} mots à interroger, {jours} jours chacun ({source})", flush=True)
    maint = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0, tzinfo=None)
    pas = timedelta(days=180 if par_jour else 7)
    tranches, h = [], maint - timedelta(days=jours)
    while h < maint:
        f = min(h + pas, maint); tranches.append((h, f)); h = f
    refus, faits = 0, 0
    for n_mot, m in enumerate(mots):
        titre = m["titre"]; mot = titre.lstrip("$").lower()
        if sb.appel("GET", f"/rest/v1/tendances_courbes?select=titre&source=eq.{source}&titre=eq.{urllib.parse.quote(titre)}&limit=1"):
            continue                                     # déjà relevé
        if n_mot % 50 == 49 and taille() > 400:
            print("Base à 400 Mo : arrêt."); break
        points = {}
        for d, f in tranches:
            tps = f"{d:%Y-%m-%d} {f:%Y-%m-%d}" if par_jour else f"{d:%Y-%m-%dT%H} {f:%Y-%m-%dT%H}"
            req = {"comparisonItem": [{"keyword": mot, "geo": "FR", "time": tps}], "category": 0, "property": ""}
            for essai in range(3):
                try:
                    txt = get("https://trends.google.com/trends/api/explore?hl=fr&tz=0&req=" + urllib.parse.quote(json.dumps(req)))
                    w = [x for x in json.loads(txt[txt.index("{"):])["widgets"] if x.get("id") == "TIMESERIES"][0]
                    txt = get("https://trends.google.com/trends/api/widgetdata/multiline?hl=fr&tz=0&req="
                              + urllib.parse.quote(json.dumps(w["request"])) + "&token=" + urllib.parse.quote(w["token"]))
                    for p in json.loads(txt[txt.index("{"):])["default"]["timelineData"]:
                        points[int(p["time"])] = int((p.get("value") or [0])[0])
                    refus = 0
                    break
                except urllib.error.HTTPError as e:
                    if e.code == 429:
                        refus += 1; print(f"  {mot} : trop de demandes (429), pause {60 * (essai + 1)} s", flush=True)
                        time.sleep(60 * (essai + 1)); continue
                    print(f"  {mot} : {e}", flush=True); break
                except Exception as e:
                    print(f"  {mot} : {e}", flush=True); break
            if refus >= 6:
                print("Google refuse trop souvent : arrêt."); return
            time.sleep(8)
        if points:
            lignes = [{"source": source, "titre": titre, "heure": datetime.fromtimestamp(t, timezone.utc).isoformat(), "valeur": v}
                      for t, v in sorted(points.items())]
            for k in range(0, len(lignes), 500):
                sb.appel("POST", "/rest/v1/tendances_courbes?on_conflict=source,titre,heure", lignes[k:k + 500],
                         prefer="resolution=merge-duplicates,return=minimal")
            faits += 1
            print(f"  {mot} : {len(lignes)} points (max à {max(points, key=points.get) and datetime.fromtimestamp(max(points, key=points.get), timezone.utc):%d/%m %H h})", flush=True)
        time.sleep(10)
    print(f"Courbes Google : {faits} mots sur {len(mots)}.")


def histo_wikipedia(sb, jours):
    """Rejoue l'historique horaire de Wikipédia FR sur N jours (du plus ancien au plus récent)."""
    maint = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0, tzinfo=None)
    h, n = maint - timedelta(days=jours), 0
    while h < maint - timedelta(hours=1):
        t0 = time.time()
        lignes, err = wikipedia(h)
        if lignes is None:
            print(f"{h:%Y-%m-%d %H} h : pas publié", flush=True)
        else:
            noter(sb, "wikipedia", lignes, err); n += 1
            print(f"  ↳ {h:%Y-%m-%d %H} h ({time.time() - t0:.0f} s)", flush=True)
        h += timedelta(hours=1)
        time.sleep(2)
    print(f"Historique Wikipédia : {n} heures rejouées.")


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "histo":
        url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
        if sys.argv[2] in ("courbes", "courbes_jour"):  # histo courbes NB JOURS [DÉCALAGE]
            return google_courbes(Supabase(url, cle), int(sys.argv[3]) if len(sys.argv) > 3 else 300,
                                  int(sys.argv[4]) if len(sys.argv) > 4 else 30, int(sys.argv[5]) if len(sys.argv) > 5 else 0,
                                  par_jour=sys.argv[2] == "courbes_jour")
        if sys.argv[2] == "google":
            return histo_google(Supabase(url, cle))
        if sys.argv[2] == "bluesky":
            lignes, err = bluesky(depuis_h=24 * 30, pages=20)
            return noter(Supabase(url, cle), "bluesky", lignes, err)
        return histo_wikipedia(Supabase(url, cle), int(sys.argv[2]))
    minutes = float(sys.argv[1]) if len(sys.argv) > 1 else 0
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not cle:
        print("Supabase non configuré."); return
    sb = Supabase(url, cle)
    fin, wiki_faites = time.time() + minutes * 60, set()
    while True:
        releve(sb, wiki_faites)
        maintenant = time.time()
        prochain = (int(maintenant // 900) + 1) * 900 + 60   # :01, :16, :31, :46
        if minutes <= 0 or prochain > fin:
            break
        time.sleep(max(1, prochain - maintenant))


if __name__ == "__main__":
    main()
