#!/usr/bin/env python3
"""Historique « RSS » reconstitué par les plans de site (sitemaps) des grands médias.

Les flux RSS ne gardent que leurs derniers articles ; pour donner aux cours un passé comparable au présent,
on relit les plans de site, qui listent les articles avec leur date. Titre : balise news:title si présente,
sinon reconstruit depuis l'adresse (« slug ») — sans accents ni petits mots, suffisant pour compter un mot.

  histo_rss.py etude                → aperçu de chaque source (nombre d'articles, exemples)
  histo_rss.py extraire DEBUT FIN   → écrit histo/rss-histo-AAAA-MM-JJ.tsv.gz (vu, publié, média, url, titre)
"""
import concurrent.futures as cf
import gzip
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from rss import lire                                 # noqa: E402 (en-têtes de navigateur)

MOIS = ["2026-10", "2026-11"]
# média → (liste d'adresses de plans de site, avec {m} = AAAA-MM ou {j} = AAAA-MM-JJ)
SOURCES = {
    "Le Monde": ["https://www.lemonde.fr/sitemap/articles/{j}.xml"],
    "Le Figaro": ["https://sitemaps.lefigaro.fr/lefigaro.fr/articles/{j}.xml"],
    "franceinfo": ["https://www.franceinfo.fr/sitemap/{m}-article.xml"],
    "La Croix": ["https://www.la-croix.com/feeds/sitemaps/articles/{m}.xml"],
    "La Dépêche": ["https://www.ladepeche.fr/sitemap/sitemap-{m}_1.xml.gz", "https://www.ladepeche.fr/sitemap/sitemap-{m}_2.xml.gz"],
    "BFMTV": ["https://www.bfmtv.com/sitemaps/rubriquesContenus/{m}-0.xml.gz", "https://www.bfmtv.com/sitemaps/rubriquesContenus/{m}-1.xml.gz",
              "https://www.bfmtv.com/sitemaps/rubriquesContenus/{m}-2.xml.gz"],
    "20 Minutes": ["https://www.20minutes.fr/sitemaps/contents-{m}.xml.gz"],
    "01net": ["https://www.01net.com/post-sitemap-{m}.xml"],
    # 30/11 soir : nouveaux médias de la veille RSS dont les plans de site sont lisibles
    "Charente Libre": ["https://www.charentelibre.fr/sitemap/articles-{m}.xml"],
    "La République des Pyrénées": ["https://www.larepubliquedespyrenees.fr/sitemap/articles-{m}.xml"],
    "Gala": ["https://www.gala.fr/sitemaps/articles/{m}.xml"],
    "Télérama": ["https://www.telerama.fr/sitemaps/articles/{j}.php"],
    "Corse-Matin": ["https://www.corsematin.com/sitemap/edito/{sem}.xml"],
    "La Tribune": ["https://www.latribune.fr/sitemaps/edito/{sem}.xml"],
    "La Nouvelle République": ["https://www.lanouvellerepublique.fr/sitemap.xml?part=contentweek&year={an}&week={isosem}"],
    "Paris Match": ["https://www.parismatch.com/sitemaps/articles-{a}.xml"],
}
if os.environ.get("HISTO_MEDIAS"):                # étude ou extraction limitée à quelques médias
    SOURCES = {m: u for m, u in SOURCES.items() if m in os.environ["HISTO_MEDIAS"].split(",")}


def get(u):
    b = lire(u)
    if b[:2] == b"\x1f\x8b":
        b = gzip.decompress(b)
    return b


def quand(x):
    if not x:
        return None
    x = x.strip().replace("Z", "+00:00")
    try:
        d = datetime.fromisoformat(x)
    except ValueError:
        try:
            d = datetime.fromisoformat(x[:10])
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(hour=d.hour or 12, tzinfo=timezone(timedelta(hours=1)))
    return d.astimezone(timezone.utc)


def depuis_adresse(loc):
    """Titre reconstruit depuis le « slug » de l'adresse."""
    chemin = re.sub(r"[?#].*", "", loc).rstrip("/").split("/")[-1]
    chemin = re.sub(r"\.(html?|php|amp)$", "", chemin)
    chemin = re.sub(r"[_-]?(\d{6,}|[a-z]{2}-\d{9,}|VN-\d+)(_\d+)*$", "", chemin)
    mots = [m for m in re.split(r"[-_]+", chemin) if m and not re.fullmatch(r"\d{5,}|[0-9a-f]{12,}", m)]
    return " ".join(mots) if len(mots) >= 3 else ""


def entrees(u):
    r = ET.fromstring(get(u))
    out = []
    for el in r:
        if el.tag.split("}")[-1] != "url":
            continue
        loc, mod, pub, titre = "", None, None, ""
        for c in el.iter():
            t = c.tag.split("}")[-1]
            if t == "loc" and not loc:
                loc = (c.text or "").strip()
            elif t == "lastmod":
                mod = c.text
            elif t == "publication_date":
                pub = c.text
            elif t == "title" and c.tag.startswith("{http://www.google.com/schemas/sitemap-news"):
                titre = (c.text or "").strip()
        d = quand(pub) or quand(mod)
        titre = titre or depuis_adresse(loc)
        if loc and d and titre:
            out.append((d, loc, titre))
    return out


def adresses(modeles, debut, fin):
    out = []
    for m in modeles:
        if "{j}" in m:
            d = debut
            while d <= fin:
                out.append(m.format(j=d.isoformat())); d += timedelta(days=1)
        elif "{sem}" in m or "{isosem}" in m:        # plans de site par semaine (du lundi au dimanche)
            lun = debut - timedelta(days=debut.weekday())
            while lun <= fin:
                dim = lun + timedelta(days=6); a, s, _ = lun.isocalendar()
                out.append(m.format(sem=f"{lun:%d-%m-%Y}-au-{dim:%d-%m-%Y}", an=a, isosem=s)); lun += timedelta(days=7)
        elif "{a}" in m:
            out += [m.format(a=a) for a in range(debut.year, fin.year + 1)]
        else:
            mois = sorted({(debut + timedelta(days=i)).strftime("%Y-%m") for i in range((fin - debut).days + 1)})
            out += [m.format(m=x) for x in mois]
    return out


def lire_media(media, debut, fin):
    res, erreurs = [], 0
    for u in adresses(SOURCES[media], debut, fin):
        try:
            res += entrees(u)
        except Exception:
            erreurs += 1
    t0 = datetime(debut.year, debut.month, debut.day, tzinfo=timezone.utc)
    t1 = datetime(fin.year, fin.month, fin.day, tzinfo=timezone.utc) + timedelta(days=1)
    vus, garde = set(), []
    for d, loc, titre in res:
        if t0 <= d < t1 and loc not in vus:
            vus.add(loc); garde.append((d, loc, titre))
    return media, garde, erreurs


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "etude"
    if cmd == "etude":
        debut, fin = date(2026, 11, 20), date(2026, 11, 29)
    else:
        debut, fin = date.fromisoformat(sys.argv[2]), date.fromisoformat(sys.argv[3])
    par_jour = defaultdict(list)
    with cf.ThreadPoolExecutor(8) as ex:
        for media, art, err in ex.map(lambda m: lire_media(m, debut, fin), SOURCES):
            jours = defaultdict(int)
            for d, loc, titre in art:
                jours[d.date()] += 1
                par_jour[d.date()].append((d.strftime("%Y%m%d%H%M%S"), d.isoformat(), media, loc, titre))
            moy = round(len(art) / max(1, (fin - debut).days + 1))
            print(f"{media:14} {len(art):6} articles ({moy}/jour), {err} plans en échec ; ex : "
                  + " | ".join(t[:60] for _, _, t in art[:3]), flush=True)
    if cmd == "extraire":
        os.makedirs("histo", exist_ok=True)
        for j, lignes in sorted(par_jour.items()):
            with gzip.open(f"histo/rss-histo-{j.isoformat()}.tsv.gz", "wt", encoding="utf-8") as f:
                for l in sorted(lignes):
                    f.write("\t".join(x.replace("\t", " ") for x in l) + "\n")
        print(f"{len(par_jour)} jours écrits")


if __name__ == "__main__":
    main()
