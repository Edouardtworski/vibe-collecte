#!/usr/bin/env python3
"""Réserve « Histoire » de GeoKiosk (8/12, demande d'Eddy : « le maximum possible, d'aujourd'hui au plus loin possible »).
Ne touche ni le jeu ni la base : fabrique des fichiers de manches déposés dans la release GitHub « histoire ».

  · gdelt AAAA        : titres de presse française de l'année (GDELT, 8 quarts d'heure par jour ; titres présents dès 2020) ;
                        chaque jour, les villes citées par ≥ 2 sites, meilleur titre de la grande presse (comme la réserve des duels)
                        → gdelt-AAAA.json.gz ;
  · plans AAAA        : plans de site des journaux (histo_rss.SOURCES) ; seulement la grande presse et les adresses qui citent une
                        ville ; le vrai titre est relu sur la page de l'article (1 s entre deux pages, 40 par jour au plus)
                        → plans-AAAA.json.gz ;
  · wiki DEBUT FIN    : pages mensuelles de Wikipédia FR (« Septembre 1914 ») de l'année DEBUT à FIN ; un événement = une manche
                        s'il cite un seul lieu → wiki-DEBUT-FIN.json.gz.
Une manche = {date, lieu, pays, cc, lat, lon, titre, masque, source, url} ; Wikipédia ajoute « lire » (page de l'événement)
et « actuel » (nom actuel d'un ancien nom de ville).

  · publier DOSSIER SORTIE : fichiers de la release → SORTIE/index.json + un fichier par époque, publiés avec la page
                            (mots de drame retirés ; avant 1946 seulement les atrocités, la guerre reste de l'histoire)."""
import gzip
import json
import os
import random
import re
import sys
import time
import urllib.parse
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(__file__))
from presse import norm                            # noqa: E402

PAUSE = float(os.environ.get("PAUSE", "1"))


def ecrire(nom, manches):
    with gzip.open(nom, "wt", encoding="utf-8") as f:
        json.dump(manches, f, ensure_ascii=False)
    print(f"{nom} : {len(manches)} manches", flush=True)


def gdelt(annee, m1=1, m2=12):
    import geokiosk
    from collecte import lire_lot
    from sources import exclu, etranger
    ref = geokiosk.referentiels()
    fin_m = (date(annee, m2, 28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    d, fin, out = date(annee, m1, 1), min(fin_m, date.today() - timedelta(days=1)), []
    while d <= fin:
        titres = []
        for h in (6, 8, 10, 12, 14, 16, 18, 20):
            try:
                r = lire_lot(f"{d:%Y%m%d}{h:02d}0000")
            except Exception:
                r = None
            for _, source, url, titre in (r[1] if r else []):
                if titre and not exclu(source) and not etranger(source):
                    titres.append((source, titre, url))
        jour = [dict(f, date=d.isoformat()) for f in geokiosk.reserve(geokiosk.analyser(titres, ref), ref, d.isoformat())]
        out += jour
        if d.day == 1:
            print(d, len(titres), "titres,", len(out), "manches", flush=True)
        d += timedelta(days=1)
    return out


def plans(annee, m1=1, m2=12):
    import geokiosk
    from histo_rss import SOURCES, lire_media
    from etude_epoques import titre_page
    ref = geokiosk.referentiels()
    index = ref[0]
    noms = sorted((n.strip() for n in index if len(n.strip()) >= 4), key=len, reverse=True)
    motif = re.compile(r"(?<![a-z])(" + "|".join(re.escape(n) for n in noms) + r")(?![a-z])")
    par_jour = {}
    for media in SOURCES:
        d0 = date(annee, m1, 1)
        while d0.year == annee and d0.month <= m2:                       # mois par mois (un plan de site par jour ou par mois selon le journal)
            d1 = (d0.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            try:
                _, art, _ = lire_media(media, d0, d1)
            except Exception:
                art = []
            for d, loc, t in art:
                site = (urllib.parse.urlparse(loc).hostname or "").replace("www.", "")
                if not geokiosk.grande(site):
                    continue
                if motif.search(norm(t)):
                    par_jour.setdefault(d.date(), []).append((site, loc))
            d0 = d1 + timedelta(days=1)
        print(media, sum(len(v) for v in par_jour.values()), "adresses avec une ville", flush=True)
    out = []
    random.seed(annee)
    for j in sorted(par_jour):
        cands = par_jour[j]
        random.shuffle(cands)
        titres = []
        for site, loc in cands[:40]:
            t = titre_page(loc)
            time.sleep(PAUSE)
            if t:
                titres.append((site, t, loc))
        for e in geokiosk.analyser(titres, ref):
            m = geokiosk.meilleur(e)
            if m:
                out.append(dict(geokiosk.fiche(e, m, ref), date=j.isoformat()))
        if j.day == 1:
            print(j, len(out), "manches", flush=True)
    return out



def _choisir(e):
    """Meilleur titre d'une ville, toute source (unes archivées, L'Humanité) : une seule ville dans le titre."""
    ok = [t for t in e["titres"] if t["seul"]]
    return min(ok, key=lambda t: abs(len(t["titre"]) - 95)) if ok else None


def _lire_brut(url, essais=3, delai=6):
    import urllib.request
    UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
          "Accept-Language": "fr-FR,fr;q=0.9"}
    for i in range(essais):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read(3000000), r.headers.get_content_charset()
        except Exception as e:
            if i == essais - 1:
                print("échec", url[:120], str(e)[:80], flush=True)
            time.sleep(delai * (i + 1))
    return b"", None


def _texte(brut, charset):
    m = re.search(rb"charset=[\"']?([A-Za-z0-9_-]+)", brut[:3000])
    for c in (charset, m.group(1).decode() if m else None, "utf-8", "cp1252"):
        if not c:
            continue
        try:
            return brut.decode(c)
        except (LookupError, UnicodeDecodeError):
            continue
    return brut.decode("latin-1", "replace")


# 13/12 (décision d'Eddy) : vrais titres de 1998 à 2011, là où il n'y avait que Wikipédia — pages d'accueil des journaux
# gardées par Internet Archive (une copie par jour et par journal, vers midi) ; titres = textes des liens de la page
UNES = [("lemonde.fr", "www.lemonde.fr"), ("liberation.fr", "www.liberation.fr"), ("lefigaro.fr", "www.lefigaro.fr"),
        ("nouvelobs.com", "www.nouvelobs.com"), ("lexpress.fr", "www.lexpress.fr")]


def wayback(annee, m1=1, m2=12):
    import html as H
    import geokiosk
    ref = geokiosk.referentiels()
    debut, fin = f"{annee}{m1:02d}01", f"{annee}{m2:02d}31"
    par_jour = {}
    for site, hote in UNES:
        brut, _ = _lire_brut(f"http://web.archive.org/cdx/search/cdx?url={hote}/&from={debut}&to={fin}"
                             "&filter=statuscode:200&filter=mimetype:text/html&output=json&fl=timestamp")
        try:
            ts = [r[0] for r in json.loads(brut or b"[]")[1:]]
        except ValueError:
            ts = []
        jour = {}
        for t in ts:                                    # la copie la plus proche de midi, chaque jour
            j = t[:8]
            if j not in jour or abs(int(t[8:12]) - 1200) < abs(int(jour[j][8:12]) - 1200):
                jour[j] = t
        print(site, len(jour), "jours archivés", flush=True)
        for j, t in sorted(jour.items()):
            brut, cs = _lire_brut(f"http://web.archive.org/web/{t}id_/http://{hote}/", essais=2)
            time.sleep(PAUSE)
            if not brut:
                continue
            h = _texte(brut, cs)
            for m in re.finditer(r"<a\b[^>]*?href=[\"']?([^\"' >]+)[^>]*>(.*?)</a>", h, re.S | re.I):
                txt = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
                if 35 <= len(txt) <= 150 and len(txt.split()) >= 5:
                    lien = urllib.parse.urljoin(f"http://{hote}/", m.group(1))
                    par_jour.setdefault(j, []).append((site, txt, f"https://web.archive.org/web/{t}/{lien}"))
    out = []
    for j in sorted(par_jour):
        d = f"{j[:4]}-{j[4:6]}-{j[6:8]}"
        n = 0
        for e in geokiosk.analyser(par_jour[j], ref):
            m = _choisir(e)
            if m and n < 8:
                out.append(dict(geokiosk.fiche(e, m, ref), date=d))
                n += 1
        if j.endswith("01"):
            print(d, len(out), "manches", flush=True)
    return out


def huma(annee, m1=1, m2=12):
    """L'Humanité : plan de site jour par jour (depuis 1997) ; titre relu sur la page de l'article (25 au plus par jour)."""
    import geokiosk
    from etude_epoques import titre_page
    ref = geokiosk.referentiels()
    index = ref[0]
    noms = sorted((n.strip() for n in index if len(n.strip()) >= 4), key=len, reverse=True)
    motif = re.compile(r"(?<![a-z])(" + "|".join(re.escape(n) for n in noms) + r")(?![a-z])")
    out = []
    random.seed(annee * 100 + m1)
    d = date(annee, m1, 1)
    fin = (date(annee, m2, 28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    while d <= fin:
        brut, cs = _lire_brut(f"https://www.humanite.fr/sitemap.xml?yyyy={d.year}&mm={d.month:02d}&dd={d.day:02d}")
        locs = [l.replace("&amp;", "&") for l in re.findall(r"<loc>([^<]+)</loc>", _texte(brut, cs)) if "sitemap.xml" not in l]
        lisibles = [l for l in locs if "-" in l.rsplit("/", 1)[-1]]
        cands = [l for l in lisibles if motif.search(norm(l.rsplit("/", 1)[-1].replace("-", " ")))] if lisibles else locs
        random.shuffle(cands)
        titres = []
        for loc in cands[:25]:
            t = titre_page(loc)
            time.sleep(PAUSE)
            if t:
                titres.append(("humanite.fr", t, loc))
        n = 0
        for e in geokiosk.analyser(titres, ref):
            m = _choisir(e)
            if m and n < 6:
                out.append(dict(geokiosk.fiche(e, m, ref), date=d.isoformat()))
                n += 1
        if d.day == 1:
            print(d, len(locs), "articles au plan,", len(out), "manches", flush=True)
        d += timedelta(days=1)
    return out


def diplo(a1, a2):
    """14/12 (essai, demande d'Eddy) : Le Monde diplomatique, sommaire de chaque numéro mensuel (en ligne depuis 1954) ;
    titres = textes des liens vers les articles du numéro ; date = le 1er du mois (journal mensuel)."""
    import html as H
    import geokiosk
    ref = geokiosk.referentiels()
    out = []
    for a in range(a1, a2 + 1):
        for mo in range(1, 13):
            url = f"https://www.monde-diplomatique.fr/{a}/{mo:02d}/"
            brut, cs = _lire_brut(url, essais=2)
            time.sleep(PAUSE)
            if not brut:
                continue
            h = _texte(brut, cs)
            titres, vus = [], set()
            for m in re.finditer(r"<a\b[^>]*?href=[\"']?([^\"' >]*/%d/%02d/[^\"' >]+)[^>]*>(.*?)</a>" % (a, mo), h, re.S | re.I):
                txt = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
                if 12 <= len(txt) <= 200 and txt not in vus:
                    vus.add(txt)
                    titres.append(("monde-diplomatique.fr", txt, urllib.parse.urljoin(url, m.group(1))))
            n = 0
            for e in geokiosk.analyser(titres, ref):
                mm = _choisir(e)
                if mm and n < 10:
                    out.append(dict(geokiosk.fiche(e, mm, ref), date=f"{a}-{mo:02d}-01"))
                    n += 1
            print(a, mo, len(titres), "titres,", n, "manches", flush=True)
    return out


# 14/12 (décision d'Eddy) : « la une d'il y a 100 ans » en vraie partie — texte de la une du Petit Parisien (14/12/1926 →
# 31/12/1927), lu depuis le navigateur du PC d'Eddy (Gallica, f1.texteBrut), gardé dans etudes/une100-textes.json.gz
# ({jour: {a: ark du numéro, t: texte}}) ; manches = gros titres en capitales qui citent une seule ville, et dépêches
# « TITRE Ville, 9 juin (dép. P. Parisien.) Texte… » quand la ville revient dans le titre ou le texte
ANCIENS = {"tokio": "tokyo", "changhai": "shanghai", "hankeou": "wuhan", "tien tsin": "tianjin", "pekin": "pekin",
           "canton": "guangzhou", "constantinople": "istanbul", "petrograd": "saint petersbourg", "leningrad": "saint petersbourg",
           "nankin": "nanjing", "new york": "new york", "bombay": "mumbai", "smyrne": "izmir", "angora": "ankara",
           "christiania": "oslo", "oslo": "oslo", "batavia": "jakarta", "saigon": "ho chi minh ville", "herlin": "berlin",
           "londres": "londres", "londrès": "londres", "dantzig": "gdansk", "memel": "klaipeda", "reval": "tallinn"}
MOIS_U = "janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre"
CAP = "A-ZÉÈÊÀÂÎÔÛÇËÏ"
TITRE_U = re.compile(r"(?:(?<=\s)|^)((?:[%s][%s'’\-]*[,:!?]?\s+|(?:A|À|DE|ET|LA|LE|LES|EN|DU|DES|AU|AUX|SUR|UN|UNE|D'\S+|L'\S+)\s+){3,18})" % (CAP, CAP))
DEPECHE = re.compile(r"([%s][a-zéèêàâîôûçëïü'\.\-]+(?:[ -](?:[%s][a-zéèêàâîôûçëïü'\-]+|de|la|sur|en|du)){0,3})[,.]\s*(?:\d{1,2}|1er|l\S{0,2})"
                     r"\s*\.?\s*(?:%s)\b\s*[\(\{]?[^)}]{0,45}[)}]?\.?\s+(.{30,320}?[.!?])(?=\s)" % (CAP, CAP, MOIS_U))


TITRES_PERS = {"general", "lord", "marechal", "president", "roi", "reine", "miss", "sir", "lady", "colonel", "capitaine", "docteur", "m",
               "mme", "comte", "duc", "prince", "princesse", "imperatrice", "empereur", "cardinal", "amiral", "mgr", "abbe", "pere", "saint"}


def _lisible(t):
    """Lecture machine assez propre : au moins 3 mots sur 4 sont des mots français connus."""
    from wordfreq import zipf_frequency
    mots = re.findall(r"[^\W\d_]+", t)
    return bool(mots) and sum(1 for m in mots if zipf_frequency(m.lower(), "fr") > 1 or m[:1].isupper()) >= .75 * len(mots)


def _villes_une(texte, index):
    """Villes d'un morceau de texte (capitales ou non) : [(ville, nom, début, fin)], noms anciens compris."""
    toks = list(re.finditer(r"[^\W_]+(?:-[^\W_]+)*", texte))
    out, i = [], 0
    while i < len(toks):
        pris = 0
        for n in (3, 2, 1):
            if i + n > len(toks):
                continue
            cle = norm(" ".join(t.group() for t in toks[i:i + n])).strip()
            cle = ANCIENS.get(cle, cle)
            v = index.get(" " + cle + " ") or index.get(cle)
            avant = norm(texte[max(0, toks[i].start() - 14):toks[i].start()]).split()[-1:] if i else []
            if v and len(cle) >= 4 and (len(cle) >= 5 or v["pop"] >= 250000) and not (avant and avant[0] in TITRES_PERS):
                out.append((v, texte[toks[i].start():toks[i + n - 1].end()], toks[i].start(), toks[i + n - 1].end()))
                pris = n
                break
        i += pris or 1
    return out


def une100(chemin):
    import geokiosk
    ref = geokiosk.referentiels()
    index, pays_fr, continent = ref
    with gzip.open(chemin, "rt", encoding="utf-8") as f:
        unes = json.load(f)
    out = []
    for jour, u in sorted(unes.items()):
        t = re.sub(r"\s+", " ", u["t"])
        vus, n = set(), 0
        cands = []
        for m in DEPECHE.finditer(t):               # dépêches datées : « TITRE Ville, 9 juin (dép.) Texte »
            debut = max(0, m.start() - 140)
            tm = TITRE_U.search(t[debut:m.start()] + " ")
            titre = tm.group(1).strip() if tm else ""
            vl = _villes_une(m.group(1), index)
            if not vl:
                continue
            v = vl[0][0]
            ailleurs = [x for x in _villes_une(titre + " " + m.group(2), index)]
            if not any(x[0]["id"] == v["id"] for x in ailleurs) or any(x[0]["id"] != v["id"] for x in ailleurs):
                continue                           # la ville de la dépêche doit être le sujet (pas Londres qui relaie Bucarest)
            cands.append((v, titre, m.group(2)))
        for m in TITRE_U.finditer(t):               # gros titres en capitales qui ne citent qu'une ville
            titre = m.group(1).strip(" ,:")
            if not (18 <= len(titre) <= 130):
                continue
            vl = _villes_une(titre, index)
            if len({x[0]["id"] for x in vl}) != 1:
                continue
            suite = re.match(r"\s*(.{30,260}?[.!?])(?=\s)", t[m.end():])
            cands.append((vl[0][0], titre, suite.group(1) if suite else ""))
        for v, titre, texte in cands:
            if v["id"] in vus or n >= 6 or norm(v["nom"]).strip() == "paris":
                continue                           # Paris dans un journal parisien : trop facile
            texte = re.split(r"\s[A-Z][a-zé]+[-\s]?[A-Za-z]*, \d{1,2} ", texte)[0]     # pas la dépêche suivante
            if texte and (not _lisible(texte) or sum(1 for c in texte if not (c.isalnum() or c in " ',.-:;!?«»’()")) > .04 * len(texte)):
                texte = ""                         # lecture machine trop bruitée : le gros titre seul
            complet = (titre + " — " + texte).strip(" —") if texte else titre
            trouves = [(x, nom, a, b) for (x, nom, a, b) in _villes_une(complet, index) if x["id"] == v["id"]]
            morceaux = [(a, b) for (_, _, a, b) in trouves]
            if not morceaux or len(complet) < 25:
                continue
            if not _lisible(titre):
                continue
            masque = geokiosk.masquer(complet, morceaux)
            if masque.count("{X}") > 3:
                continue
            vus.add(v["id"])
            n += 1
            nom = trouves[0][1]
            if nom.isupper():
                nom = re.sub(r"\b(De|Du|La|Le|Les|Sur|En|Des)\b", lambda x: x.group().lower(), nom.title())
            out.append({"date": jour, "lieu": nom, "pays": pays_fr.get(v["cc"], v["cc"]), "cc": v["cc"], "lat": v["lat"],
                        "lon": v["lon"], "titre": complet, "masque": masque, "source": "Le Petit Parisien",
                        "url": f"https://gallica.bnf.fr/ark:/12148/{u['a']}/f1.item", "k": "une100", "ark": u["a"]})
        print(jour, n, flush=True)
    return out


ROMAIN = re.compile(r"^[IVXLC]+$")


def _modele(m):
    """Modèle Wikipédia {{…}} → texte lisible (dates, nombres, siècles), sinon rien."""
    morceaux = [x.strip() for x in m.group(1).split("|")]
    nom, pos = morceaux[0].lower(), [x for x in morceaux[1:] if "=" not in x]
    if nom in ("1er", "er", "e", "ème", "re", "ers", "es", "1re"):
        return {"1er": "1er", "1re": "1re"}.get(nom, nom)
    if nom.startswith("date") or nom in ("nombre", "nb", "unité", "unite", "formatnum", "nobr", "citation", "nombre romain", "num"):
        return " ".join(pos)
    if nom in ("lang", "langue") and len(pos) >= 2:
        return pos[-1]
    if nom in ("s", "sp", "siècle", "s-") and pos and ROMAIN.match(pos[0]):
        return pos[0] + "e siècle"
    if ROMAIN.match(morceaux[0]):                  # {{XIX}}e
        return morceaux[0]
    return ""


def deplier(t):
    t = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", t)
    for _ in range(4):                             # modèles imbriqués : du plus intérieur au plus extérieur
        t2 = re.sub(r"\{\{([^{}]*)\}\}", _modele, t)
        if t2 == t:
            break
        t = t2
    return t


LIEN = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]*))?\]\]")
MOIS_RX = r"(janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre)"
PORTEUR = re.compile(r"bataille|traité|traite|pacte|siège|siege|conférence|conference|sommet|accord|élection|election|festival|jeux|"
                     r"exposition|révolution|revolution|insurrection|congrès|congres|armistice|offensive|campagne|guerre|crise|grève|"
                     r"greve|coupe|championnat|tour de|concile|convention|proclamation|fondation|inauguration|incendie|catastrophe|"
                     r"expédition|expedition|libération|liberation|occupation|débarquement|debarquement|procès|proces|loi|"
                     r"constitution|référendum|referendum|visite|voyage|ouverture|création|creation", re.I)


def article(brut, lieu, pays):
    """Lien de l'événement dans la ligne (bataille, traité…), sinon le premier lien qui n'est ni une date, ni le lieu, ni un pays."""
    ok = []
    for m in LIEN.finditer(brut):
        cible = m.group(1).strip()
        n = norm(cible).strip()
        if (re.fullmatch(r"\d{1,4}", cible) or re.match(r"^\d{1,2}(er)?\s+" + MOIS_RX, cible, re.I)
                or re.match(r"^" + MOIS_RX + r"\s+\d{3,4}$", cible, re.I) or n == norm(lieu).strip() or n in pays
                or ":" in cible):
            continue
        ok.append(cible)
    if not ok:
        return None
    meilleur = next((c for c in ok if PORTEUR.search(c)), ok[0])
    return "https://fr.wikipedia.org/wiki/" + urllib.parse.quote(meilleur.replace(" ", "_"))


def wiki(debut, fin):
    from etude_epoques import MOIS_FR, index_gallica, lire, villes_phrase
    import geokiosk
    idx, ref, out = index_gallica(), geokiosk.referentiels(), []
    pays = {norm(v).strip() for v in ref[1].values()} | {"france", "etats unis", "allemagne", "angleterre", "russie", "urss"}
    for a in range(debut, fin + 1):
        for m in range(1, 13):
            page = f"{MOIS_FR[m - 1].capitalize()} {a}"
            u = "https://fr.wikipedia.org/w/api.php?action=parse&format=json&prop=wikitext&redirects=1&page=" + urllib.parse.quote(page)
            try:
                wt = json.loads(lire(u, essais=2))["parse"]["wikitext"]["*"]
            except Exception:
                continue
            time.sleep(0.3)
            jour, section = None, ""
            for l in wt.splitlines():
                if l.startswith("="):
                    tete = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", deplier(l)).strip("= ").strip()
                    if re.search(r"naissance|décès|deces|mort|nécrolog|necrolog|voir aussi|références|notes|liens", tete, re.I):
                        section = "hors"; continue
                    section = ""
                    j = re.search(r"(?:^|\s)(\d{1,2})(?:er)?\s+" + MOIS_RX, tete, re.I)
                    jour = int(j.group(1)) if j else None
                    continue
                if section == "hors" or not l.startswith("*"):
                    continue
                niveau = len(l) - len(l.lstrip("*"))
                brut = deplier(l.lstrip("*: ").strip())
                t = LIEN.sub(lambda x: x.group(2) or x.group(1), brut)
                t = re.sub(r"'{2,3}|<[^>]+>|\[https?://\S+\s?([^\]]*)\]", lambda x: x.group(1) if x.lastindex else "", t)
                t = re.sub(r"\s+", " ", t).strip()
                j0 = re.match(r"^(\d{1,2})(?:er)?\s+" + MOIS_RX + r"(?:\s+\d{3,4})?\s*[:,–—-]?\s*", t, re.I)
                if j0:
                    t = t[j0.end():]
                    if niveau == 1:
                        jour = int(j0.group(1))
                elif niveau == 1 and not re.match(r"^\d", t):
                    pass                                    # ligne sans date : garde le jour de la section
                t = re.sub(r"^[\s:;,.–—-]+", "", t).strip()
                if t[:1].islower():
                    t = t[0].upper() + t[1:]
                if not 30 <= len(t) <= 240 or re.search(r"\s[.,;:)]|\(\s*\)|\(°|†|\s{2}|\{|\}|\[|\]", t):
                    continue                                # un morceau a disparu (modèle inconnu) : phrase bancale
                if a < 1950:
                    v = villes_phrase(t, idx)
                    if len({x[0]["nom"] for x in v}) != 1:
                        continue
                    lieu, mq = v[0][0], t
                    for _, a0, z in sorted(v, key=lambda q: -q[1]):
                        mq = mq[:a0] + "{X}" + mq[z:]
                    texte = t[v[0][1]:v[0][2]]
                    fiche = {"lieu": texte, "pays": ref[1].get(lieu["cc"], lieu["cc"]), "cc": lieu["cc"],
                             "lat": round(lieu["lat"], 4), "lon": round(lieu["lon"], 4)}
                    if norm(texte).strip() != norm(lieu["nom"]).strip():
                        fiche["actuel"] = lieu["nom"]            # Petrograd → Saint-Pétersbourg
                else:
                    tr = geokiosk.trouver(t, ref[0])
                    if len({x[0]["id"] for x in tr}) != 1:
                        continue
                    v0 = tr[0][0]
                    mq = geokiosk.masquer(t, [(x[1], x[2]) for x in tr])
                    fiche = {"lieu": t[tr[0][1]:tr[0][2]], "pays": ref[1].get(v0["cc"], v0["cc"]), "cc": v0["cc"],
                             "lat": v0["lat"], "lon": v0["lon"]}
                try:
                    dt = date(a, m, jour).isoformat() if jour else f"{a}-{m:02d}"
                except ValueError:
                    dt = f"{a}-{m:02d}"
                mois_url = "https://fr.wikipedia.org/wiki/" + urllib.parse.quote(page.replace(" ", "_"))
                out.append(dict(fiche, date=dt, titre=t, masque=mq, source="fr.wikipedia.org", url=mois_url,
                                lire=article(brut, fiche["lieu"], pays) or mois_url))
        print(a, len(out), "manches", flush=True)
    return out


EPOQUES = [("0001-1499", "Antiquité et Moyen Âge", 1, 1499), ("1500-1699", "Renaissance et Grand Siècle", 1500, 1699),
           ("avant-1870", "Des Lumières au Second Empire", 1700, 1869), ("1870-1913", "De 1870 à la Belle Époque", 1870, 1913),
           ("1914-1918", "La Grande Guerre", 1914, 1918), ("1919-1938", "L'entre-deux-guerres", 1919, 1938),
           ("1939-1945", "La Seconde Guerre mondiale", 1939, 1945), ("1946-1975", "Les Trente Glorieuses", 1946, 1975),
           ("1976-1999", "La fin du XXe siècle", 1976, 1999), ("2000-2011", "Les années 2000", 2000, 2011)]
ATROCES = [" " + x for x in ("massacre", "pogrom", "genocide", "extermination", "rafle", "deport", "lynch", "viol ", "viols ",
                             "attentat", "execution", "execute", "fusille", "pendu", "supplicie", "torture", "charnier")]


NON_LIEUX = {"delta", "kennedy", "commonwealth", "liberation", "carrefour", "lincoln", "omicron", "corona", "edison", "golfe", "toyota", "maison blanche", "la defense", "gilbert", "croix"}
PERSONNE = re.compile(r"(?:\b[A-Z]\.\s*|\b[A-Z][a-zé]+\s+[A-Z]\.\s*)\{X\}|variant \{X\}|Compagnon de la \{X\}")


MOTS_LIEU = {"le", "la", "les", "l", "de", "du", "des", "a", "au", "aux", "en", "saint", "sainte", "grand", "grande", "nouvelle",
             "new", "san", "santa", "sao", "port", "fort", "mont", "bad", "la"}


def nom_de_personne(masque):
    """« Juan Francisco {X} Larraín », « général {X} Pétain » : le lieu trouvé est un nom de personne."""
    for m in re.finditer(r"([A-ZÀ-Ý][\w'’.-]*)\s+\{X\}", masque):
        if norm(m.group(1)).strip() not in MOTS_LIEU:
            return True                                   # « Thomas {X} », « Juan Francisco {X} »
    if TITRE_NOBLE.search(masque):
        return True                                       # 11/12 : « duc d'{X} », « prince de {X} », « comte d'{X} »
    return bool(re.search(r"\{X\}\s+[A-ZÀ-Ý][a-zà-ÿ]|\{X\}-[A-ZÀ-Ý]|[A-Za-zà-ÿ]-\{X\}|\{X\} do\b", masque))   # « {X}-Belsen »


# 13/12 (unes archivées, L'Humanité, 1997-2011) : villes qui sont aussi des prénoms, et lieu pris dans une liste de prénoms
# (« Giuliana, {X} et Hussein » = Florence Aubenas) ou suivi d'une année (« Paris 2012 » = la candidature olympique)
PRENOMS_VILLES = {"florence", "nancy", "victoria", "adelaide", "charlotte", "regina", "eugene", "orlando", "lourdes", "valentine"}


def personne_presse(x):
    m = x["masque"]
    if norm(x["lieu"]).strip() in PRENOMS_VILLES:
        return True
    if re.search(r"\{X\}\s+(19|20)\d\d\b", m):
        return True
    if re.search(r"[A-ZÀ-Ý][a-zà-ÿ]+,\s+\{X\}\s+et\s+[A-ZÀ-Ý]|\{X\}\s+et\s+[A-ZÀ-Ý][a-zà-ÿ]+\b(?!\s*[:,.])", m):
        return True
    return nom_de_personne(m)


# 11/12 (relecture Gallica) : le « lieu » est un titre de noblesse, pas une ville
TITRE_NOBLE = re.compile(r"\b(duc|duchesse|prince|princesse|comte|comtesse|marquis|marquise|baron|baronne|vicomte|"
                         r"sire|seigneur|chevalier|Philippe|Louis|Charles|Henri|Jean|Marie|Jeanne|Anne)\s+(de |d['’])\{X\}", re.I)
# manches retirées à la main (jour, lieu) : le lieu est en fait une personne ; aussi sorties de la réserve des duels
RETIREES = {("1830-07-30", "Orléans"), ("1832-11-19", "Bondy"), ("1844-08-06", "Joinville"), ("1844-08-15", "Joinville"),
            ("1852-12-19", "Aberdeen"), ("1861-04-02", "Saint-Jérôme"), ("1869-05-24", "Gambetta")}


# anciens noms de villes : seulement ces renommages sont expliqués (« Petrograd (aujourd'hui Saint-Pétersbourg) ») ;
# sinon GeoNames donnerait le nom anglais (Athens, Cairo)
RENOMMEES = {"petrograd": "Saint-Pétersbourg", "leningrad": "Saint-Pétersbourg", "constantinople": "Istanbul",
             "lemberg": "Lviv", "lvov": "Lviv", "stalingrad": "Volgograd", "konigsberg": "Kaliningrad", "dantzig": "Gdańsk",
             "danzig": "Gdańsk", "breslau": "Wrocław", "smyrne": "İzmir", "bombay": "Mumbai", "saigon": "Hô Chi Minh-Ville",
             "batavia": "Jakarta", "leopoldville": "Kinshasa", "elisabethville": "Lubumbashi", "christiania": "Oslo",
             "pressbourg": "Bratislava", "presbourg": "Bratislava", "tsaritsyne": "Volgograd", "edo": "Tokyo",
             "fort-dauphin": "Tôlanaro", "port-etienne": "Nouadhibou", "philippeville": "Skikda", "bone": "Annaba",
             "fort-lamy": "N'Djaména", "tananarive": "Antananarivo", "salisbury": "Harare", "rangoon": "Yangon",
             "pekin": "Pékin", "canton": "Canton", "stanleyville": "Kisangani", "sverdlovsk": "Iekaterinbourg",
             "gorki": "Nijni Novgorod", "kuibychev": "Samara", "tiflis": "Tbilissi", "reval": "Tallinn", "vilna": "Vilnius",
             "kovno": "Kaunas", "memel": "Klaipėda", "fiume": "Rijeka", "pola": "Pula", "laibach": "Ljubljana",
             "agram": "Zagreb", "pest": "Budapest", "bude": "Budapest", "carlsbad": "Karlovy Vary", "reichenberg": "Liberec"}


THEMES = {"naissances": "Où est né… ?", "noms": "Anciens noms de villes", "patrimoine": "Patrimoine mondial",
          "sport": "Sport : Tour de France et JO"}
SOURCES_WIKI = ("fr.wikipedia.org", "wikidata")


def publier(dossier, sortie):
    """Fichiers de la release « histoire » → un fichier par époque (Histoire) et par année (Une année), plus index.json."""
    from decouverte import DRAME_AUTO
    from geokiosk import DRAME_GEO
    os.makedirs(sortie, exist_ok=True)
    groupes, vus = {}, set()
    # 10/12 (décision d'Eddy) : article retrouvé dans la presse de l'époque sur Gallica (scripts/gallica_trouves.json,
    # cherché depuis le navigateur du PC d'Eddy, ContentSearch dans les numéros des jours qui suivent) ; clé = date|lieu|masque[:60]
    try:
        with open(os.path.join(os.path.dirname(__file__), "gallica_trouves.json"), encoding="utf-8") as f:
            trouves = json.load(f)
    except (OSError, ValueError):
        trouves = {}
    # 13/12 : articles des archives du Temps (scripts/letemps_trouves.json, clé « date|lieu| ») quand Gallica n'a rien
    try:
        with open(os.path.join(os.path.dirname(__file__), "letemps_trouves.json"), encoding="utf-8") as f:
            for k, v in json.load(f).items():
                trouves.setdefault(k, v)
    except (OSError, ValueError):
        pass
    try:
        with open(os.path.join(os.path.dirname(__file__), "une100_relu.json"), encoding="utf-8") as f:
            relu100 = json.load(f)
    except (OSError, ValueError):
        relu100 = {}
    for nom in sorted(os.listdir(dossier)):
        if not nom.endswith(".json.gz"):
            continue
        with gzip.open(os.path.join(dossier, nom), "rt", encoding="utf-8") as f:
            manches = json.load(f)
        for x in manches:
            if x.get("classe") == "attaque terroriste" or x.get("theme") == "tableaux":
                continue                                   # 11/12 : attentats écartés ; tableaux : lieux de Wikidata peu fiables
            if x.get("theme") == "sport":
                for c in ("titre", "masque"):
                    x[c] = re.sub(r"départ de (?=[AEIOUYÉÈÎaeiouyéèî])", "départ d'", x[c])
            if x.get("theme") in THEMES:
                # 11/12 (décision d'Eddy) : modes sans époque (personnes, anciens noms, patrimoine, sport, tableaux) ;
                # toujours un article à lire après la réponse (champ w)
                if norm(x["lieu"]).strip() and (x["theme"], x["titre"]) not in vus:
                    vus.add((x["theme"], x["titre"]))
                    groupes.setdefault("theme-" + x["theme"], []).append(
                        {"d": x.get("date", ""), "l": x["lieu"], "p": x.get("pays", ""), "la": x["lat"], "lo": x["lon"],
                         "t": x["titre"], "m": x["masque"], "s": "", "u": x.get("url", ""), "w": x.get("url", ""),
                         "k": x.get("k", "theme"), "n": x.get("n", 0)})
                continue
            try:
                an = int(x["date"][:4])
            except (KeyError, ValueError):
                continue
            if x.get("k") == "une100":              # 14/12 : relues une à une (scripts/une100_relu.json : texte corrigé)
                t_relu = relu100.get(f"{x['date']}|{x['lieu']}")
                if not t_relu:
                    continue
                tete, _, suite = t_relu.partition(" — ")
                x["masque"] = t_relu
                x["titre"] = tete.replace("{X}", x["lieu"].upper() if tete.isupper() else x["lieu"]) + (" — " + suite.replace("{X}", x["lieu"]) if suite else "")
            n = " " + norm(x["titre"]) + " "
            if (an >= 1946 or x.get("k") == "une100") and any(d in n for d in DRAME_AUTO + DRAME_GEO):
                continue
            if an < 1946 and any(d in n for d in ATROCES):
                continue
            # 14/12 : unes archivées, L'Humanité : « TOULOUSE », « Saint- Etienne- du-Rouvray », espaces en trop
            x["lieu"] = re.sub(r"\s*-\s*", "-", x["lieu"]).strip()
            if x["lieu"].isupper():
                x["lieu"] = x["lieu"].title()
            for c in ("titre", "masque"):
                x[c] = re.sub(r"\s{2,}", " ", x[c]).strip()
            if x.get("source") == "monde-diplomatique.fr":
                x["date"] = x["date"][:7]                  # 14/12 : mensuel, date au mois (jamais dans « Ce jour-là »)
                if "« {X} »" in x["masque"] or "«{X}»" in x["masque"]:
                    continue                               # « DALLAS » : une série, un film, pas le lieu
            if (x["date"], x["lieu"]) in RETIREES:
                continue
            if (norm(x["lieu"]).strip() in NON_LIEUX or PERSONNE.search(x["masque"])
                    or (x.get("source") == "fr.wikipedia.org" and nom_de_personne(x["masque"]))):
                continue                                   # « John F. {X} », « variant {X} » : pas un lieu
            if an < 2012 and x.get("source") not in SOURCES_WIKI and x.get("k") != "evt" and personne_presse(x):
                continue                                   # 13/12 : unes archivées, L'Humanité (« Giuliana, {X} et Hussein »)
            if (x["masque"], x["date"][:7]) in vus:
                continue
            vus.add((x["masque"], x["date"][:7]))
            presse = x.get("source") not in SOURCES_WIKI
            evt = x.get("k") == "evt"                      # 11/12 : événement de Wikidata, l'adresse est celle de son article
            cle = f"an-{an}" if an >= 2012 and not evt else next((e[0] for e in EPOQUES if e[2] <= an <= e[3]), None)
            # 13/12 : vrais titres de presse de 1998 à 2011 (unes archivées, L'Humanité) : aussi une carte « Une année »
            an_aussi = f"an-{an}" if presse and 1998 <= an <= 2011 else None
            if not cle:
                continue
            m = {"d": x["date"], "l": x["lieu"], "p": x.get("pays", ""), "la": x["lat"], "lo": x["lon"], "t": x["titre"],
                 "m": x["masque"], "s": x.get("source", ""), "u": x.get("url", "")}
            ancien = RENOMMEES.get(norm(x["lieu"]).strip().replace(" ", "-"), RENOMMEES.get(norm(x["lieu"]).strip()))
            if ancien and ancien != x["lieu"]:
                m["a"] = ancien
            if x.get("lire") and x["lire"] != x.get("url"):
                # 10/12 (remarque d'Eddy, cas Trotski) : la page d'un événement (bataille, traité…) devient « r » ;
                # une personne ou un sujet n'est qu'un lien secondaire « w » (« En savoir plus ») ; le lien principal
                # est la page du mois, ouverte sur la ligne de l'événement (page de jeu)
                cible = urllib.parse.unquote(x["lire"].rsplit("/wiki/", 1)[-1]).replace("_", " ")
                m["r" if PORTEUR.search(cible) else "w"] = x["lire"]
            m["k"] = "presse" if presse else "evt" if evt else "wiki"
            if evt:
                m["r"] = x.get("url", "")
                m["n"] = x.get("n", 0)
            g = trouves.get(f"{x['date']}|{x['lieu']}|{x['masque'][:60]}")
            if not g:                                      # 12/12 : clé courte « date|lieu| » (4e recherche Gallica)
                g = trouves.get(f"{x['date']}|{x['lieu']}|")
            if g:
                m["g"] = g
            if x.get("k") == "une100":              # 14/12 : une du Petit Parisien d'il y a 100 ans, rangée aussi par jour
                m["g"] = {"a": x["ark"], "p": 1, "j": x["date"], "n": "Le Petit Parisien", "m": x["lieu"], "x": ""}
                groupes.setdefault("cent-" + x["date"], []).append(m)
            groupes.setdefault(cle, []).append(m)
            if an_aussi:
                groupes.setdefault(an_aussi, []).append(m)
    # 11/12 (décision d'Eddy) : « Ce jour-là » — pour chaque jour de l'année, 5 événements d'histoire (avant 2012) survenus ce
    # jour-là : les plus connus d'abord (nombre de langues de Wikipédia), 5 lieux différents, 2 par époque au plus
    par_jour = {}
    for cle, lst in groupes.items():
        if cle.startswith(("an-", "theme-", "cent-")):
            continue
        for m in lst:
            if len(m["d"]) == 10:
                par_jour.setdefault(m["d"][5:], []).append((cle, m))
    for mj, lst in par_jour.items():
        lst.sort(key=lambda c: (-(c[1].get("n") or (40 if c[1].get("g") else 12)), c[1]["d"]))
        pris, lieux, par_ep = [], set(), {}
        for passe in (2, 99):
            for cle, m in lst:
                if len(pris) >= 5 or m in pris or norm(m["l"]) in lieux or par_ep.get(cle, 0) >= passe:
                    continue
                pris.append(m)
                lieux.add(norm(m["l"]))
                par_ep[cle] = par_ep.get(cle, 0) + 1
        pris.sort(key=lambda m: m["d"])
        with open(os.path.join(sortie, f"jour-{mj}.json"), "w", encoding="utf-8") as f:
            json.dump(pris, f, ensure_ascii=False, separators=(",", ":"))
    print("ce jour-là :", len(par_jour), "jours,", sum(1 for l in par_jour.values() if len(l) >= 5), "avec 5 événements ou plus", flush=True)
    # 14/12 : « il y a 100 ans » — 5 lieux au moins par jour ; un jour trop pauvre est complété par les unes des jours voisins
    cent = {k: v for k, v in groupes.items() if k.startswith("cent-")}
    tous_cent = sorted((m for v in cent.values() for m in v), key=lambda m: m["d"])
    if tous_cent:                                  # un fichier pour chaque jour, même sans lieu sur sa propre une
        j, fin = date.fromisoformat(tous_cent[0]["d"]) - timedelta(days=3), date.fromisoformat(tous_cent[-1]["d"]) + timedelta(days=3)
        while j <= fin:
            cent.setdefault("cent-" + j.isoformat(), [])
            j += timedelta(days=1)
    for k in list(cent):
        lst = cent[k]
        if len({m["l"] for m in lst}) < 5 and tous_cent:
            ref_j = k[5:]
            for m in sorted(tous_cent, key=lambda m: abs((date.fromisoformat(m["d"]) - date.fromisoformat(ref_j)).days)):
                if len({x["l"] for x in lst}) >= 7:
                    break
                if m not in lst and m["l"] not in {x["l"] for x in lst}:
                    lst.append(m)
        lst.sort(key=lambda m: m["d"])
        with open(os.path.join(sortie, k + ".json"), "w", encoding="utf-8") as f:
            json.dump(lst, f, ensure_ascii=False, separators=(",", ":"))
    print("il y a 100 ans :", len(cent), "jours", flush=True)
    index = []
    for cle, lst in groupes.items():
        if cle.startswith("cent-"):
            continue
        if cle.startswith("theme-"):
            lst.sort(key=lambda m: -(m.get("n") or 0))
            lst[:] = lst[:3000]
            with open(os.path.join(sortie, cle + ".json"), "w", encoding="utf-8") as f:
                json.dump(lst, f, ensure_ascii=False, separators=(",", ":"))
            index.append({"id": cle, "nom": THEMES[cle[6:]], "groupe": "theme", "debut": 0, "n": len(lst), "presse": 0})
            continue
        lst.sort(key=lambda m: m["d"])
        with open(os.path.join(sortie, cle + ".json"), "w", encoding="utf-8") as f:
            json.dump(lst, f, ensure_ascii=False, separators=(",", ":"))
        e = next((e for e in EPOQUES if e[0] == cle), None)
        index.append({"id": cle, "nom": e[1] if e else cle[3:], "groupe": "histoire" if e else "annee",
                      "debut": e[2] if e else int(cle[3:]), "n": len(lst), "presse": sum(1 for m in lst if m["k"] == "presse")})
    index.sort(key=lambda i: -i["debut"])
    with open(os.path.join(sortie, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False)
    print("histoire publiée :", ", ".join(f"{i['id']} {i['n']}" for i in index), flush=True)


def charger(sortie):
    """10/12 (duels sur une époque) : copie les manches publiées (SORTIE/*.json) dans geo_lieux, avec leur époque.
    Rien n'est effacé ; une manche déjà présente (même jour, lieu, titre) est mise à jour (liens, Gallica). Rejouable."""
    from geokiosk import Supabase
    sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    with open(os.path.join(sortie, "index.json"), encoding="utf-8") as f:
        index = json.load(f)
    for jour, lieu in sorted(RETIREES):                    # 11/12 : hors des tirages, sans casser les duels déjà joués
        sb.appel("PATCH", "/rest/v1/geo_lieux?jour=eq." + jour + "&lieu=eq." + urllib.parse.quote(lieu)
                 + "&epoque=not.is.null", {"epoque": "theme-retire"}, prefer="return=minimal")
    # 14/12 : unes d'il y a 100 ans — tout est d'abord sorti des tirages, puis seules les manches relues y reviennent ci-dessous
    sb.appel("PATCH", "/rest/v1/geo_lieux?source=eq." + urllib.parse.quote("Le Petit Parisien") + "&epoque=eq.1919-1938",
             {"epoque": "theme-retire"}, prefer="return=minimal")
    total = 0
    for i in index:
        with open(os.path.join(sortie, i["id"] + ".json"), encoding="utf-8") as f:
            lst = json.load(f)
        lignes, vus = [], set()
        for m in lst:
            d = (m["d"] if len(m["d"]) == 10 else m["d"] + "-01" if len(m["d"]) == 7 else m["d"][:4] + "-01-01" if m["d"]
                 else "0001-01-01")                        # 11/12 : thèmes sans date (patrimoine), aussi en 1 contre 1
            if (d, m["l"], m["t"]) in vus:
                continue
            vus.add((d, m["l"], m["t"]))
            lignes.append({"jour": d, "lieu": m["l"], "pays": m.get("p"), "lat": m["la"], "lon": m["lo"], "titre": m["t"],
                           "masque": m["m"], "source": m.get("s"), "url": m.get("u"), "epoque": i["id"], "date_txt": m["d"],
                           "genre": m.get("k"), "lire": m.get("r"), "savoir": m.get("w"), "actuel": m.get("a"),
                           "gallica": m.get("g")})
        # 13/12 (condition d'Eddy : ne jamais ralentir le jeu ni la base) : petits paquets de 200, 2 s de pause entre deux,
        # et rien pendant un passage de collecte (5 premières minutes de chaque quart d'heure)
        for k in range(0, len(lignes), 200):
            while time.gmtime().tm_min % 15 < 5:
                time.sleep(20)
            sb.appel("POST", "/rest/v1/geo_lieux?on_conflict=jour,lieu,titre", lignes[k:k + 200],
                     prefer="resolution=merge-duplicates,return=minimal")   # 10/12 : met aussi à jour les liens (Gallica)
            time.sleep(2)
        total += len(lignes)
        print(i["id"], len(lignes), "manches envoyées", flush=True)
    print("total", total, flush=True)


def main():
    mode = sys.argv[1]
    # 12/12 : « gdelt 2025 1 3 » = de janvier à mars seulement (une année entière dépassait les 6 h d'une machine GitHub)
    if mode in ("gdelt", "plans", "wayback", "huma"):
        a = int(sys.argv[2])
        m1, m2 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1, 12)
        suffixe = f"-{m1:02d}-{m2:02d}" if (m1, m2) != (1, 12) else ""
        ecrire(f"{mode}-{a}{suffixe}.json.gz", {"gdelt": gdelt, "plans": plans, "wayback": wayback, "huma": huma}[mode](a, m1, m2))
    elif mode == "une100":
        ecrire("une100.json.gz", une100(sys.argv[2]))
    elif mode == "diplo":
        ecrire(f"diplo-{sys.argv[2]}-{sys.argv[3]}.json.gz", diplo(int(sys.argv[2]), int(sys.argv[3])))
    elif mode == "wiki":
        ecrire(f"wiki-{sys.argv[2]}-{sys.argv[3]}.json.gz", wiki(int(sys.argv[2]), int(sys.argv[3])))
    elif mode == "publier":
        publier(sys.argv[2], sys.argv[3])
    elif mode == "charger":
        charger(sys.argv[2])


if __name__ == "__main__":
    main()
