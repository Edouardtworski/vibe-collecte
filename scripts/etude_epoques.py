#!/usr/bin/env python3
"""Étude ponctuelle (8/12, demande d'Eddy : GeoKiosk « histoire + géographie + actualité »). Ne touche ni le jeu ni la base.

Combien de manches GeoKiosk jouables obtient-on pour une époque choisie ?
  · gdelt AAAA-MM   : titres de presse française d'un mois passé (GDELT, fichiers « translation », 8 quarts d'heure par jour),
                      même repérage des villes que la partie du jour (geokiosk.analyser) ;
  · gallica AAAA-MM-JJ AAAA-MM-JJ : unes de grands quotidiens numérisés par la BnF (Gallica, texte lu par machine), phrases qui
                      citent une seule ville ; villes ≥ 5 000 hab. en France et Belgique, ≥ 100 000 ailleurs, + anciens noms.
Rapport dans le journal (RAPPORT-DEBUT … RAPPORT-FIN) et fichier etude_<mode>.json (artefact du lancement)."""
import io
import json
import os
import random
import urllib.parse
import re
import sys
import time
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(__file__))
from presse import norm                            # noqa: E402

UA = os.environ.get("UA_ETUDE") or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def lire(url, essais=3, pause=2):
    for e in range(essais):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90) as r:
                return r.read()
        except Exception:
            if e == essais - 1:
                raise
            time.sleep(pause * (e + 1))


# ------------------------------------------------------------------ GDELT : un mois passé
def diag_gdelt(ts):
    """Premier fichier du mois : colonnes d'une ligne française et début de la colonne « extras »."""
    from collecte import URL
    brut = lire(URL.format(ts=ts))
    texte = zipfile.ZipFile(io.BytesIO(brut)).read(zipfile.ZipFile(io.BytesIO(brut)).namelist()[0]).decode("utf-8", "replace")
    lignes = texte.split("\n")
    fr = [l for l in lignes if "srclc:fra" in l]
    print(f"diagnostic {ts} : {len(lignes)} lignes, {len(fr)} en français, {sum('PAGE_TITLE' in l for l in lignes)} avec PAGE_TITLE")
    if fr:
        f = fr[0].split("\t")
        print("  colonnes :", len(f), "| source :", f[3][:60], "| url :", f[4][:100], "| dernière :", f[-1][:200])

def gdelt(mois):
    import geokiosk
    from collecte import lire_lot
    from sources import exclu, etranger
    ref = geokiosk.referentiels()
    a, m = map(int, mois.split("-"))
    d, titres, fichiers, manques, nfr = date(a, m, 1), [], 0, 0, 0
    while d.month == m:
        for h in (6, 8, 10, 12, 14, 16, 18, 20):
            ts = f"{d:%Y%m%d}{h:02d}0000"
            try:
                r = lire_lot(ts)
            except Exception as e:
                r = None; print(ts, "erreur", str(e)[:80])
            if not r:
                manques += 1; continue
            fichiers += 1
            if fichiers == 1:
                diag_gdelt(ts)
            nfr += r[0]
            for _, source, url, titre in r[1]:
                if titre and not exclu(source) and not etranger(source):
                    titres.append((source, titre, url))
        d += timedelta(days=1)
    print(f"{fichiers} fichiers lus, {manques} absents, {nfr} articles en français, {len(titres)} titres français")
    classe = geokiosk.analyser(titres, ref)
    jouables = []
    for e in classe:
        mt = geokiosk.meilleur(e)
        if mt:
            jouables.append(geokiosk.fiche(e, mt, ref))
    pays = Counter(j["pays"] for j in jouables)
    return {"mois": mois, "fichiers": fichiers, "titres": len(titres), "villes_citees": len(classe),
            "jouables_grande_presse": len(jouables), "en_france": sum(1 for j in jouables if j["cc"] == "FR"),
            "pays": pays.most_common(15), "exemples": jouables[:25]}


# ------------------------------------------------------------------ Gallica : unes de quotidiens anciens
JOURNAUX = {"Le Petit Parisien": "cb34419111x", "Le Petit Journal": "cb32895690j", "Le Matin": "cb328123058",
            "Le Figaro": "cb34355551z", "L'Humanité": "cb327877302"}
ANCIENS = {"petrograd": ("Saint-Pétersbourg", "RU", 59.94, 30.31), "constantinople": ("Istanbul", "TR", 41.01, 28.98),
           "lemberg": ("Lviv", "UA", 49.84, 24.03), "salonique": ("Thessalonique", "GR", 40.64, 22.94),
           "dardanelles": ("Dardanelles", "TR", 40.2, 26.4), "serajevo": ("Sarajevo", "BA", 43.85, 18.36),
           "sarajevo": ("Sarajevo", "BA", 43.85, 18.36), "belgrade": ("Belgrade", "RS", 44.79, 20.45),
           "verdun": ("Verdun", "FR", 49.16, 5.38), "ypres": ("Ypres", "BE", 50.85, 2.88), "liege": ("Liège", "BE", 50.63, 5.57),
           "anvers": ("Anvers", "BE", 51.22, 4.40), "reims": ("Reims", "FR", 49.26, 4.03), "soissons": ("Soissons", "FR", 49.38, 3.32),
           "arras": ("Arras", "FR", 50.29, 2.78), "nancy": ("Nancy", "FR", 48.69, 6.18), "louvain": ("Louvain", "BE", 50.88, 4.70),
           "mulhouse": ("Mulhouse", "FR", 47.75, 7.34), "strasbourg": ("Strasbourg", "FR", 48.57, 7.75),
           "metz": ("Metz", "FR", 49.12, 6.18), "bagdad": ("Bagdad", "IQ", 33.31, 44.36), "varsovie": ("Varsovie", "PL", 52.23, 21.01),
           "przemysl": ("Przemyśl", "PL", 49.78, 22.77), "cracovie": ("Cracovie", "PL", 50.06, 19.94),
           "vienne": ("Vienne", "AT", 48.21, 16.37), "berlin": ("Berlin", "DE", 52.52, 13.40), "londres": ("Londres", "GB", 51.51, -0.13)}


def index_gallica():
    with urllib.request.urlopen("https://download.geonames.org/export/dump/cities5000.zip", timeout=300) as r:
        lignes = zipfile.ZipFile(io.BytesIO(r.read())).read("cities5000.txt").decode("utf-8").splitlines()
    from lieux import FRANCAIS
    noms_fr = {norm(x.strip()) for x in FRANCAIS.replace("\n", " ").split(";")}
    idx = {}
    for l in lignes:
        c = l.split("\t")
        if len(c) < 15:
            continue
        pop, cc = int(c[14] or 0), c[8]
        if not ((cc in ("FR", "BE") and pop >= 5000) or pop >= 100000):
            continue
        v = {"nom": c[1], "cc": cc, "lat": float(c[4]), "lon": float(c[5]), "pop": pop}
        noms = {norm(c[1]), norm(c[2])} | ({norm(a) for a in c[3].split(",") if norm(a) in noms_fr} if pop >= 300000 else set())
        for n in noms:
            n = n.strip()
            if len(n) >= 4 and (n not in idx or idx[n]["pop"] < pop):
                idx[n] = v
    for n, (nom, cc, la, lo) in ANCIENS.items():
        idx[n] = {"nom": nom, "cc": cc, "lat": la, "lon": lo, "pop": 10 ** 7}
    try:                                          # mots courants du français (« Sens », « Tours »…) : pas des villes ici
        from wordfreq import zipf_frequency
        for n in list(idx):
            if n not in ANCIENS and " " not in n and zipf_frequency(n, "fr") >= 3.3:
                del idx[n]
    except Exception as e:
        print("wordfreq indisponible", e)
    return idx


MOT = re.compile(r"[^\W\d_][^\W\d_'’-]*", re.UNICODE)


def villes_phrase(p, idx):
    toks, out, i = list(MOT.finditer(p)), [], 0
    while i < len(toks):
        pris = 0
        for n in (3, 2, 1):
            if i + n <= len(toks) and toks[i].group()[0].isupper():
                cle = norm(" ".join(t.group() for t in toks[i:i + n])).strip()
                if cle in idx:
                    out.append((idx[cle], toks[i].start(), toks[i + n - 1].end())); pris = n; break
        i += pris or 1
    return out


def diagnostic():
    """Pourquoi Gallica répond 403 : quelques adresses, le début de la réponse."""
    import urllib.error
    for u in ("https://gallica.bnf.fr/services/Issues?ark=ark:/12148/cb34419111x/date&date=1914",
              "https://gallica.bnf.fr/SRU?operation=searchRetrieve&version=1.2&query=dc.title%20all%20%22petit%20parisien%22&maximumRecords=1",
              "https://gallica.bnf.fr/iiif/ark:/12148/bpt6k5640935/manifest.json",
              "https://gallica.bnf.fr/ark:/12148/bpt6k5640935/f1.texteBrut",
              "https://gallica.bnf.fr/accueil/fr/content/accueil-fr"):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA, "Accept": "*/*", "Accept-Language": "fr"}), timeout=60) as r:
                print("OK", r.status, u, r.read(200))
        except urllib.error.HTTPError as e:
            print("ERREUR", e.code, u, dict(e.headers).get("Server"), e.read(300))
        except Exception as e:
            print("ERREUR", u, e)


def gallica(debut, fin):
    diagnostic()
    idx = index_gallica()
    print(len(idx), "noms de lieux")
    d0, d1 = date.fromisoformat(debut), date.fromisoformat(fin)
    jouables, lus, erreurs, phrases_tot = [], 0, Counter(), 0
    for journal, ark in JOURNAUX.items():
        try:
            x = lire(f"https://gallica.bnf.fr/services/Issues?ark=ark:/12148/{ark}/date&date={d0.year}").decode("utf-8", "replace")
        except Exception as e:
            erreurs[f"{journal} : liste des numéros : {str(e)[:60]}"] += 1; continue
        iss = re.findall(r'<issue[^>]*ark="([^"]+)"[^>]*dayOfYear="(\d+)"[^>]*>', x)
        if not iss:
            iss = [(b, None) for b in re.findall(r'ark="(bpt6k[^"]+)"', x)]
            print(journal, "format inattendu :", x[:300])
        for b, doy in iss:
            jour = date(d0.year, 1, 1) + timedelta(days=int(doy) - 1) if doy else None
            if jour and not (d0 <= jour <= d1):
                continue
            time.sleep(1.2)
            try:
                brut = lire(f"https://gallica.bnf.fr/ark:/12148/{b}/f1.texteBrut").decode("utf-8", "replace")
            except Exception as e:
                erreurs[f"{journal} : texte : {str(e)[:50]}"] += 1; continue
            lus += 1
            texte = re.sub(r"<[^>]+>", " ", brut.split("<hr")[-1] if "<hr" in brut else brut)
            texte = re.sub(r"\s+", " ", texte)
            for p in re.split(r"(?<=[.!?])\s+", texte):
                p = p.strip()
                if not (40 <= len(p) <= 220) or sum(ch.isalpha() for ch in p) < .75 * len(p.replace(" ", "")):
                    continue                          # texte trop abîmé par la lecture machine
                phrases_tot += 1
                v = villes_phrase(p, idx)
                if len({x[0]["nom"] for x in v}) != 1:
                    continue
                m = p
                for w, a, z in sorted(v, key=lambda t: -t[1]):
                    m = m[:a] + "{X}" + m[z:]
                jouables.append({"journal": journal, "jour": str(jour), "lieu": v[0][0]["nom"], "cc": v[0][0]["cc"],
                                 "phrase": p, "masque": m, "lien": f"https://gallica.bnf.fr/ark:/12148/{b}/f1.item"})
    par_lieu = Counter(j["lieu"] for j in jouables)
    random.seed(1)
    ex = random.sample(jouables, min(30, len(jouables)))
    return {"periode": f"{debut} → {fin}", "unes_lues": lus, "phrases_lisibles": phrases_tot, "phrases_une_ville": len(jouables),
            "lieux_differents": len(par_lieu), "lieux": par_lieu.most_common(40), "erreurs": dict(erreurs), "exemples": ex}


# ------------------------------------------------------------------ Plans de site des journaux (2010-2020)
REEL = re.compile(r"[A-ZÀ-Ý]|[à-ÿ]")


def titre_page(url):
    """Titre d'un article lu sur sa page (og:title ou <title>), « - Le Monde » final retiré."""
    import html as H
    try:
        h = lire(url, essais=2).decode("utf-8", "replace")[:200000]
    except Exception:
        return ""
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)', h) or re.search(r"<title[^>]*>(.*?)</title>", h, re.S)
    return re.sub(r"\s+[-|–]\s+[^-|–]{2,40}$", "", H.unescape(m.group(1)).strip()) if m else ""


def plans(debut, fin):
    import geokiosk
    from histo_rss import SOURCES, lire_media
    ref = geokiosk.referentiels()
    d0, d1 = date.fromisoformat(debut), date.fromisoformat(fin)
    par_media, titres, vrais, reconstruits = {}, [], 0, []
    for media in SOURCES:
        _, art, err = lire_media(media, d0, d1)
        v = [(loc, t) for _, loc, t in art if REEL.search(t)]
        par_media[media] = {"articles": len(art), "vrais_titres": len(v), "plans_en_echec": err,
                            "exemple": (art[0][2][:90] if art else "")}
        vrais += len(v)
        titres += [((urllib.parse.urlparse(loc).hostname or "").replace("www.", ""), t, loc) for loc, t in v]
        reconstruits += [(media, loc) for _, loc, t in art if not REEL.search(t)][:40]
        print(media, par_media[media], flush=True)
    relus = []
    random.seed(2)
    for media, loc in random.sample(reconstruits, min(20, len(reconstruits))):
        t = titre_page(loc); time.sleep(1)
        relus.append({"media": media, "url": loc, "titre_relu": t})
        print("relu", media, "|", t[:100], flush=True)
    classe = geokiosk.analyser(titres, ref)
    jouables = [geokiosk.fiche(e, m, ref) for e in classe if (m := geokiosk.meilleur(e))]
    return {"periode": f"{debut} → {fin}", "par_media": par_media, "vrais_titres": vrais, "villes_citees": len(classe),
            "jouables_grande_presse": len(jouables), "pages_relues": sum(1 for r in relus if r["titre_relu"]), "relus": relus,
            "exemples": jouables[:25]}


# ------------------------------------------------------------------ Wikipédia : pages « Juin 2018 », « Septembre 1914 »
MOIS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
WIKI_NET = [(re.compile(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]"), r"\1"),
            (re.compile(r"\{\{[^}]*\}\}|<ref[^>]*/>|<ref.*?</ref>|'{2,3}|<[^>]+>"), "")]


def wiki(mois):
    import geokiosk
    a, m = map(int, mois.split("-"))
    page = f"{MOIS_FR[m - 1].capitalize()} {a}"
    u = "https://fr.wikipedia.org/w/api.php?action=parse&format=json&prop=wikitext&redirects=1&page=" + urllib.parse.quote(page)
    wt = json.loads(lire(u))["parse"]["wikitext"]["*"]
    idx = index_gallica() if a < 1950 else None
    ref = None if idx else geokiosk.referentiels()
    lignes, jouables = [], []
    for l in wt.splitlines():
        if not l.startswith("*"):
            continue
        t = l.lstrip("*: ")
        for rx, rep in WIKI_NET:
            t = rx.sub(rep, t)
        t = t.strip()
        if len(t) < 30:
            continue
        lignes.append(t)
        if idx:
            v = villes_phrase(t, idx)
            if len({x[0]["nom"] for x in v}) == 1:
                mq = t
                for w, a0, z in sorted(v, key=lambda q: -q[1]):
                    mq = mq[:a0] + "{X}" + mq[z:]
                jouables.append({"lieu": v[0][0]["nom"], "phrase": t[:220], "masque": mq[:220]})
        else:
            tr = geokiosk.trouver(t, ref[0])
            if len({x[0]["id"] for x in tr}) == 1:
                jouables.append({"lieu": tr[0][0]["nom"], "phrase": t[:220],
                                 "masque": geokiosk.masquer(t, [(x[1], x[2]) for x in tr])[:220]})
    return {"page": page, "lignes": len(lignes), "jouables": len(jouables),
            "lieux": Counter(j["lieu"] for j in jouables).most_common(30), "exemples": jouables[:25]}


def main():
    mode = sys.argv[1]
    if mode == "gdelt":
        r = gdelt(sys.argv[2])
    elif mode == "plans":
        r = plans(sys.argv[2], sys.argv[3])
    elif mode == "wiki":
        r = {"mois": [wiki(x) for x in sys.argv[2].split(",")]}
        r["exemples"] = [e for w in r["mois"] for e in w["exemples"][:10]]
        for w in r["mois"]:
            w.pop("exemples")
    else:
        r = gallica(sys.argv[2], sys.argv[3])
    json.dump(r, open(f"etude_{mode}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("RAPPORT-DEBUT")
    print(json.dumps({k: v for k, v in r.items() if k != "exemples"}, ensure_ascii=False, indent=1))
    for e in r["exemples"][:25]:
        print("·", e.get("masque"), "→", e.get("lieu"), "|", e.get("journal") or e.get("source") or "", e.get("jour", ""))
    print("RAPPORT-FIN")


if __name__ == "__main__":
    main()
