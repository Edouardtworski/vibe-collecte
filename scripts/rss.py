#!/usr/bin/env python3
"""Veille RSS (mode parallèle) : relève les flux des grands médias toutes les 5 minutes.

Ne touche pas aux cours du jeu : les articles sont seulement rangés, un fichier par jour,
dans la release GitHub « rss » (rss-AAAA-MM-JJ.tsv.gz), pour comparer ensuite avec GDELT.
Colonnes : vu (AAAAMMJJHHMMSS, UTC) · publié (ISO ou vide) · média · adresse · titre.
Un article est compté une fois : même adresse ou même titre normalisé dans la journée.

Usage : rss.py DUREE_MINUTES   (le circuit GitHub relance le script à la fin)
"""
import concurrent.futures as cf
import gzip
import http.cookiejar
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from etude_rss import items                       # noqa: E402  (lecture RSS / Atom)
from presse import norm, Supabase                 # noqa: E402

RELEASE = "rss"
DOSSIER = "rss"
PAS = 300                    # secondes entre deux relevés
DEPOT_TOUS = 3               # dépôt du fichier du jour tous les 3 relevés (15 min)

# plusieurs adresses possibles par média : la première qui répond est gardée
FLUX = {
    "Le Monde": ["https://www.lemonde.fr/rss/en_continu.xml", "https://www.lemonde.fr/rss/une.xml"],
    "Le Figaro": ["https://www.lefigaro.fr/rss/figaro_flash-actu.xml", "https://www.lefigaro.fr/rss/figaro_actualites.xml"],
    "franceinfo": ["https://www.francetvinfo.fr/titres.rss"],
    "franceinfo sport": ["https://www.francetvinfo.fr/sports.rss"],
    "Libération": ["https://www.liberation.fr/arc/outboundfeeds/rss-all/?outputType=xml"],
    "20 Minutes": ["https://www.20minutes.fr/feeds/rss-une.xml"],
    "BFMTV": ["https://www.bfmtv.com/rss/news-24-7/"],
    "Le Parisien": ["https://feeds.leparisien.fr/leparisien/rss"],
    "Ouest-France": ["https://www.ouest-france.fr/rss/une"],
    "L'Équipe": ["https://dwh.lequipe.fr/api/edito/rss?path=/"],
    "Les Échos": ["gn:lesechos.fr"],
    "France 24": ["https://www.france24.com/fr/rss"],
    "RFI": ["https://www.rfi.fr/fr/rss"],
    "Le Point": ["gn:lepoint.fr"],
    "L'Express": ["https://www.lexpress.fr/arc/outboundfeeds/rss/alaune.xml"],
    "L'Obs": ["https://www.nouvelobs.com/a-la-une/rss.xml"],
    "Mediapart": ["https://www.mediapart.fr/articles/feed"],
    "La Croix": ["https://www.la-croix.com/RSS"],
    "HuffPost": ["https://www.huffingtonpost.fr/rss/all_headline.xml"],
    "Europe 1": ["https://www.europe1.fr/rss.xml"],
    "RTL": ["gn:rtl.fr"],
    "Sud Ouest": ["https://www.sudouest.fr/rss.xml", "gn:sudouest.fr"],
    "La Dépêche": ["https://www.ladepeche.fr/rss.xml"],
    "Le Progrès": ["https://www.leprogres.fr/rss"],
    "Le Dauphiné": ["https://www.ledauphine.com/rss"],
    "Courrier international": ["https://www.courrierinternational.com/feed/all/rss.xml"],
    "Marianne": ["https://www.marianne.net/rss.xml"],
    "Le JDD": ["https://www.lejdd.fr/rss.xml"],
    "Valeurs actuelles": ["https://www.valeursactuelles.com/rss.xml", "https://www.valeursactuelles.com/feed"],
    "Challenges": ["https://www.challenges.fr/rss.xml"],
    "Numerama": ["https://www.numerama.com/feed/"],
    "RMC Sport": ["https://rmcsport.bfmtv.com/rss/info/flux-rss/flux-toutes-les-actualites/", "https://rmcsport.bfmtv.com/rss/football/"],
    # ── presse régionale (ajout du 30/11/2026) ──
    "Nice-Matin": ["https://www.nicematin.com/rss"],
    "L'Est Républicain": ["https://www.estrepublicain.fr/rss"],
    "DNA": ["https://www.dna.fr/rss"],
    "Le Républicain Lorrain": ["https://www.republicain-lorrain.fr/rss"],
    "Le Bien Public": ["https://www.bienpublic.com/rss"],
    "Le Journal de Saône-et-Loire": ["https://www.lejsl.com/rss"],
    "Midi Libre": ["https://www.midilibre.fr/rss.xml"],
    "L'Indépendant": ["https://www.lindependant.fr/rss.xml"],
    "ici": ["https://www.francebleu.fr/rss/infos.xml"],
    "France Inter": ["https://www.radiofrance.fr/franceinter/rss"],
    "Lyon Capitale": ["https://www.lyoncapitale.fr/feed/"],
    "actu.fr": ["https://actu.fr/rss.xml"],
    "La Voix du Nord": ["gn:lavoixdunord.fr"],
    "Le Télégramme": ["gn:letelegramme.fr"],
    "La Provence": ["gn:laprovence.com"],
    # ── tech et sciences (ajout du 30/11/2026) ──
    "01net": ["https://www.01net.com/feed/", "gn:01net.com"],   # 14/12 : 01net refuse les machines GitHub (403)
    "Futura": ["https://www.futura-sciences.com/rss/actualites.xml"],
    "Sciences et Avenir": ["https://www.sciencesetavenir.fr/rss.xml"],
    "Frandroid": ["https://www.frandroid.com/feed"],
    "Les Numériques": ["https://www.lesnumeriques.com/rss.xml"],
    "Clubic": ["https://www.clubic.com/feed/news.rss"],
    "ZDNet": ["https://www.zdnet.fr/feeds/rss/actualites/"],
    "Siècle Digital": ["https://siecledigital.fr/feed/"],
    "Journal du Geek": ["https://www.journaldugeek.com/feed/"],
    "Pour la Science": ["https://www.pourlascience.fr/rss.xml"],
    "Le Monde Sciences": ["https://www.lemonde.fr/sciences/rss_full.xml"],
    "Le Monde Pixels": ["https://www.lemonde.fr/pixels/rss_full.xml"],
    "CNRS Le journal": ["https://lejournal.cnrs.fr/rss"],
    "Next": ["https://next.ink/feed/"],
    "Journal du Net": ["https://www.journaldunet.com/rss/"],
    "The Conversation": ["https://theconversation.com/fr/articles.atom"],
    # 30/11 soir (décision d'Eddy : régions manquantes, culture et people, éco / sport / tech / politique)
    "Charente Libre": ["https://www.charentelibre.fr/rss.xml", "https://www.charentelibre.fr/actualite/rss.xml"],
    "La République des Pyrénées": ["https://www.larepubliquedespyrenees.fr/rss.xml"],
    "Le Journal de la Haute-Marne": ["https://www.jhm.fr/rss"],
    "La Montagne": ["gn:lamontagne.fr"],
    "La Nouvelle République": ["gn:lanouvellerepublique.fr"],
    "Corse-Matin": ["gn:corsematin.com"],
    "Var-Matin": ["gn:varmatin.com"],
    "Le Courrier picard": ["gn:courrier-picard.fr"],
    "Paris-Normandie": ["gn:paris-normandie.fr"],
    "L'Union": ["gn:lunion.fr"],
    "Le Berry républicain": ["gn:leberry.fr"],
    "L'Yonne républicaine": ["gn:lyonne.fr"],
    "Le Populaire du Centre": ["gn:lepopulaire.fr"],
    "Le Maine libre": ["gn:lemainelibre.fr"],
    "Presse Océan": ["gn:presseocean.fr"],
    "Télérama": ["https://www.telerama.fr/rss/une.xml"],
    "Paris Match": ["https://www.parismatch.com/rss"],
    "AlloCiné": ["https://www.allocine.fr/rss/news.xml"],
    "Les Inrocks": ["gn:lesinrocks.com"],
    "Première": ["gn:premiere.fr"],
    "Gala": ["gn:gala.fr"],
    "Voici": ["gn:voici.fr"],
    "La Tribune": ["https://www.latribune.fr/feed.xml"],
    "Capital": ["https://feed.prismamediadigital.com/v1/cap/rss"],
    "BFM Business": ["https://www.bfmtv.com/rss/economie/"],
    "Foot Mercato": ["https://www.footmercato.net/flux-rss"],
    "So Foot": ["gn:sofoot.com"],
    "Eurosport": ["gn:eurosport.fr"],
    "Le Monde Informatique": ["https://www.lemondeinformatique.fr/flux-rss/thematique/toutes-les-actualites/rss.xml"],
    "Korben": ["https://korben.info/feed"],
    "L'Usine Digitale": ["gn:usine-digitale.fr"],
    "L'Usine Nouvelle": ["gn:usinenouvelle.com"],
    "Public Sénat": ["https://www.publicsenat.fr/feed"],
    "LCP": ["https://lcp.fr/rss.xml"],
    # 30/11, 3e vague (décision d'Eddy : nationaux manquants, outre-mer, jeux vidéo / auto / conso, environnement, féminins)
    "TF1 Info": ["https://www.tf1info.fr/feeds/rss-une.xml"],
    "L'Humanité": ["https://www.humanite.fr/feed"],
    "L'Opinion": ["https://www.lopinion.fr/index.rss"],
    "France Culture": ["https://www.radiofrance.fr/franceculture/rss"],
    "Le Monde diplomatique": ["https://www.monde-diplomatique.fr/rss/"],
    "La 1ère": ["gn:la1ere.francetvinfo.fr"],
    "Clicanoo": ["https://www.clicanoo.re/rss"],
    "France-Antilles": ["gn:franceantilles.fr"],
    "Outremers360": ["gn:outremers360.com"],
    "Jeuxvideo.com": ["https://www.jeuxvideo.com/rss/rss.xml"],
    "Gamekult": ["https://www.gamekult.com/feed.xml"],
    "Caradisiac": ["https://www.caradisiac.com/rss.xml"],
    "Auto Plus": ["https://www.autoplus.fr/feed"],
    "60 Millions de consommateurs": ["https://www.60millions-mag.com/feed"],
    "Que Choisir": ["gn:quechoisir.org"],
    "Reporterre": ["https://reporterre.net/spip.php?page=backend"],
    "Vert": ["https://vert.eco/feed"],
    "Novethic": ["https://www.novethic.fr/feed"],
    "Elle": ["gn:elle.fr"],
    "Marie Claire": ["gn:marieclaire.fr"],
    "Madame Figaro": ["gn:madame.lefigaro.fr"],
    # 30/11, 23 h : magazines grand public du top d'audience ACPM (choix d'Eddy)
    "Femme Actuelle": ["https://feed.prismamediadigital.com/v1/fac/rss"],
    "Ça m'intéresse": ["https://feed.prismamediadigital.com/v1/cam/rss"],
    "GEO": ["https://feed.prismamediadigital.com/v1/geo/rss"],
    "Science & Vie": ["https://www.science-et-vie.com/feed"],
    "L'Internaute": ["https://www.linternaute.com/actualite/rss/", "https://www.linternaute.com/rss/"],
    "Journal des Femmes": ["https://www.journaldesfemmes.fr/rss/"],
}
# « gn:domaine » : média qui bloque les machines GitHub → ses titres via la recherche Google Actualités
# (articles de ce site publiés dans les 2 dernières heures ; le « - Nom du média » final est retiré).
GN = "https://news.google.com/rss/search?q=site:{d}+when:2h&hl=fr&gl=FR&ceid=FR:fr"
# 4/12 (décision d'Eddy : moins dépendre d'un seul fournisseur) : si Google Actualités ne répond plus pour un média,
# secours automatique par Bing Actualités (« bn:domaine », même recherche par site ; le lien Bing contient la vraie adresse
# de l'article, gardée telle quelle). Testé le 4/12 depuis GitHub : 6 médias sur 7 répondent (pas RTL).
BN = "https://www.bing.com/news/search?q=site%3A{d}&format=rss&setlang=fr-fr&cc=FR&qft=sortbydate%3d%221%22"
# domaine de chaque média passant par Google Actualités (le lien pointe vers news.google.com)
DOMAINES_GN = {m: u[3:] for m, us in FLUX.items() for u in us if u.startswith("gn:")}
# en-têtes de navigateur : certains médias (Sud Ouest, actu.fr…) refusent les robots déclarés
ENTETES = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
           "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.8", "Accept-Language": "fr-FR,fr;q=0.9"}
OUVREUR = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
choisi = {}                  # média -> adresse qui marche


def lire(url):
    with OUVREUR.open(urllib.request.Request(url, headers=ENTETES), timeout=20) as r:
        return r.read()


def vraie_adresse(lien):
    """Lien Bing Actualités (…/apiclick.aspx?…&url=…) → adresse de l'article chez le média."""
    q = urllib.parse.parse_qs(urllib.parse.urlparse(lien).query)
    return (q.get("url") or [lien])[0]


def relever_media(m):
    urls = [choisi[m]] if m in choisi else FLUX[m] + ["bn:" + u[3:] for u in FLUX[m] if u.startswith("gn:")]
    for u in urls:
        try:
            if u.startswith("bn:"):
                its = items(lire(BN.format(d=u[3:])))
                # 4/12 (etude_bing.py) : Bing renvoie parfois de très vieux articles (2018, 2022) → seulement ceux de 48 h
                limite = (datetime.now(timezone.utc) - timedelta(hours=48)).isoformat()
                its = [it for it in its if it.get("pub") and it["pub"] >= limite]
                for it in its:
                    if it.get("lien"):
                        it["lien"] = vraie_adresse(it["lien"])
            elif u.startswith("gn:"):
                its = items(lire(GN.format(d=u[3:])))
                for it in its:
                    it["titre"] = re.sub(r"\s+-\s+[^-]{2,60}$", "", it["titre"]).strip()
            else:
                its = items(lire(u))
            choisi[m] = u
            return m, its, None
        except Exception as e:
            err = f"{u} : {str(e)[:90]}"
    choisi.pop(m, None)
    return m, [], err


# 4/12 (décision d'Eddy : « en plus de Google ») : comptes Bluesky officiels qui publient chaque article avec son lien
# (mesurés par etude_sources.py : Le Point 51 articles en 24 h contre 30 par Google, Sud Ouest 71, Corse-Matin 47…).
# Lus en plus de Google ; doublons retirés par l'adresse de l'article et par le titre (même début de titre).
BSKY = {"Le Point": "lepoint.fr", "Sud Ouest": "sudouest.fr", "La Voix du Nord": "lavoixdunord.fr",
        "La Montagne": "lamontagne-fr.bsky.social", "La Nouvelle République": "lanouvellerepublique.fr",
        "Corse-Matin": "corse-matin.bsky.social", "Le Berry républicain": "le-berry.bsky.social",
        "L'Yonne républicaine": "lyonnerepublicaine.bsky.social", "Le Populaire du Centre": "le-popu.bsky.social"}
BSKY_FIL = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?actor={h}&limit=50&filter=posts_no_replies"


def relever_bsky(m):
    """Articles publiés par le compte Bluesky du média (3 dernières heures : la veille ne recharge que le fichier du jour,
    une fenêtre plus longue ferait revenir des articles d'hier) : titre et adresse de la carte de lien."""
    import json
    try:
        fil = json.loads(lire(BSKY_FIL.format(h=BSKY[m])))
    except Exception as e:
        return m, [], f"Bluesky {BSKY[m]} : {str(e)[:80]}"
    limite = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
    its = []
    for x in fil.get("feed", []):
        if x.get("reason"):                       # partage d'un autre compte
            continue
        post = x.get("post", {})
        emb = post.get("embed") or {}
        ext = emb.get("external") or (emb.get("media") or {}).get("external") or {}
        quand = (post.get("record") or {}).get("createdAt", "")
        if not ext.get("uri") or not ext.get("title") or quand < limite:
            continue
        titre = re.sub(r"\s+[-|–]\s+[^-|–]{2,40}$", "", ext["title"]).strip()   # « … - Le Point », « … | Sud Ouest »
        its.append({"titre": re.sub(r"\s+", " ", titre), "lien": ext["uri"].split("?")[0], "pub": quand.replace("Z", "+00:00")})
    return m, its, None


def gh(*a, check=False):
    return subprocess.run(["gh", *a], capture_output=True, text=True, check=check)


def fichier(jour):
    return os.path.join(DOSSIER, f"rss-{jour}.tsv.gz")


def charger(jour, lignes, vus):
    if jour in lignes:
        return
    lignes[jour] = []
    gh("release", "download", RELEASE, "-p", os.path.basename(fichier(jour)), "-D", DOSSIER, "--clobber")
    if os.path.exists(fichier(jour)):
        with gzip.open(fichier(jour), "rt", encoding="utf-8") as f:
            for l in f:
                p = l.rstrip("\n").split("\t")
                if len(p) == 5:
                    lignes[jour].append(p)
                    vus.add(p[3]); vus.add(norm(p[4]))
                    if len(norm(p[4]).strip()) >= 40:
                        vus.add("debut:" + norm(p[4]).strip()[:60])


def deposer(jour, lignes):
    with gzip.open(fichier(jour), "wt", encoding="utf-8") as f:
        for p in lignes[jour]:
            f.write("\t".join(p) + "\n")
    r = gh("release", "upload", RELEASE, fichier(jour), "--clobber")
    if r.returncode:
        print(f"  dépôt en échec : {r.stderr[:200]}", flush=True)


def supabase():
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    return Supabase(url, cle) if url and cle else None


def recoupement(jour, lignes):
    """Part des titres RSS (vus depuis plus d'une heure) que GDELT a aussi captés, aujourd'hui ou la veille
    (2/12 : le matin, la mesure du jour seul tombait à 1-2 % : GDELT en retard, et articles de la veille relus
    au redémarrage de la veille RSS)."""
    gdelt = set()
    veille = (datetime.fromisoformat(jour) - timedelta(days=1)).date().isoformat()
    for j in (veille, jour):
        nom = f"titres-{j}.tsv.gz"
        gh("release", "download", "donnees", "-p", nom, "-D", DOSSIER, "--clobber")
        chemin = os.path.join(DOSSIER, nom)
        if os.path.exists(chemin):
            with gzip.open(chemin, "rt", encoding="utf-8") as f:
                gdelt |= {norm(l.rstrip("\n").split("\t")[3]) for l in f if l.count("\t") >= 3}
    if not gdelt:
        return None
    limite = (datetime.now(timezone.utc).timestamp() - 3600)
    vieux = [p for p in lignes if datetime.strptime(p[0], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).timestamp() < limite]
    if not vieux:
        return None
    trouves = sum(1 for p in vieux if norm(p[4]) in gdelt)
    return {"rss": len(vieux), "trouves": trouves, "pct": round(100 * trouves / len(vieux))}


def main():
    duree = int(sys.argv[1]) if len(sys.argv) > 1 else 345
    os.makedirs(DOSSIER, exist_ok=True)
    if gh("release", "view", RELEASE).returncode:
        gh("release", "create", RELEASE, "--title", "Veille RSS",
           "--notes", "Titres des flux RSS des grands médias, relevés toutes les 5 minutes (mode parallèle, hors cours du jeu).")
    lignes, vus, modifies = {}, set(), set()
    sb, depuis_sante, pannes_vues = supabase(), 0, []
    fin, tour = time.time() + duree * 60, 0
    while True:
        tour += 1
        t0 = time.time()
        maintenant = datetime.now(timezone.utc)
        jour, vu = maintenant.date().isoformat(), maintenant.strftime("%Y%m%d%H%M%S")
        charger(jour, lignes, vus)
        nouveaux, pannes, bsky_ko = 0, [], []
        with cf.ThreadPoolExecutor(8) as ex:
            releves = list(ex.map(relever_media, FLUX)) + [("bsky:" + m, its, err) for m, its, err in ex.map(relever_bsky, BSKY)]
            for m, its, err in releves:
                if err:
                    (bsky_ko if m.startswith("bsky:") else pannes).append(err)
                m = m[5:] if m.startswith("bsky:") else m
                for it in its:
                    n = norm(it["titre"])
                    debut = "debut:" + n.strip()[:60] if len(n.strip()) >= 40 else None   # 4/12 : titres presque identiques
                    if len(n.strip()) < 8 or n in vus or (it["lien"] and it["lien"] in vus) or (debut and debut in vus):
                        continue
                    vus.add(n)
                    if debut:
                        vus.add(debut)
                    if it["lien"]:
                        vus.add(it["lien"])
                    lignes[jour].append([vu, it["pub"] or "", m, it["lien"].replace("\t", " "), it["titre"].replace("\t", " ")])
                    nouveaux += 1
        if nouveaux:
            modifies.add(jour)
        depuis_sante += nouveaux
        pannes_vues = [e.split(" : ")[0] for e in pannes]
        print(f"{vu} : +{nouveaux} articles ({len(lignes[jour])} aujourd'hui), {len(pannes)} flux en panne", flush=True)
        if tour == 1 and pannes:
            print("  pannes : " + " | ".join(pannes), flush=True)
        derniere = time.time() + PAS > fin
        if tour % DEPOT_TOUS == 0 or derniere:
            for j in sorted(modifies):
                deposer(j, lignes)
            modifies.clear()
            if sb:                                   # santé, toutes les 15 min (recoupement GDELT toutes les heures)
                try:
                    d = {"nouveaux": depuis_sante, "articles_jour": len(lignes[jour]), "pannes": [m for m in FLUX if m not in choisi],
                         "secours": [m for m, u in choisi.items() if u.startswith("bn:")],
                         "google": [m for m, u in choisi.items() if u.startswith("gn:")],   # 11/12 : ligne Google / Bing de l'écran Santé
                         "bluesky_ko": [e.split(" : ")[0] for e in bsky_ko]}
                    if tour % (DEPOT_TOUS * 4) == 0:
                        rc = recoupement(jour, lignes[jour])
                        if rc:
                            d["recoupement"] = rc
                    sb.appel("POST", "/rest/v1/sante", {"source": "rss", "donnees": d}, prefer="return=minimal")
                    depuis_sante = 0
                except Exception as e:
                    print(f"  santé non enregistrée : {e}", flush=True)
        if derniere:
            break
        time.sleep(max(0, PAS - (time.time() - t0)))


if __name__ == "__main__":
    main()
