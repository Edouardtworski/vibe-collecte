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
Une manche = {date, lieu, pays, cc, lat, lon, titre, masque, source, url}."""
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


def gdelt(annee):
    import geokiosk
    from collecte import lire_lot
    from sources import exclu, etranger
    ref = geokiosk.referentiels()
    d, fin, out = date(annee, 1, 1), min(date(annee, 12, 31), date.today() - timedelta(days=1)), []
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


def plans(annee):
    import geokiosk
    from histo_rss import SOURCES, lire_media
    from etude_epoques import titre_page
    ref = geokiosk.referentiels()
    index = ref[0]
    noms = sorted((n.strip() for n in index if len(n.strip()) >= 4), key=len, reverse=True)
    motif = re.compile(r"(?<![a-z])(" + "|".join(re.escape(n) for n in noms) + r")(?![a-z])")
    par_jour = {}
    for media in SOURCES:
        d0 = date(annee, 1, 1)
        while d0.year == annee:                       # mois par mois (un plan de site par jour ou par mois selon le journal)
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


def wiki(debut, fin):
    from etude_epoques import MOIS_FR, WIKI_NET, index_gallica, lire, villes_phrase
    import geokiosk
    idx, ref, out = index_gallica(), geokiosk.referentiels(), []
    for a in range(debut, fin + 1):
        for m in range(1, 13):
            page = f"{MOIS_FR[m - 1].capitalize()} {a}"
            u = "https://fr.wikipedia.org/w/api.php?action=parse&format=json&prop=wikitext&redirects=1&page=" + urllib.parse.quote(page)
            try:
                wt = json.loads(lire(u, essais=2))["parse"]["wikitext"]["*"]
            except Exception:
                continue
            time.sleep(0.3)
            jour = None
            for l in wt.splitlines():
                tete = re.match(r"^=+\s*(\d{1,2})(?:er)?\s", l)
                if tete:
                    jour = int(tete.group(1)); continue
                if not l.startswith("*"):
                    continue
                t = l.lstrip("*: ")
                j0 = re.match(r"(\d{1,2})(?:er)?\s+\w+\s*:\s*", re.sub(r"\[\[|\]\]", "", t))
                for rx, rep in WIKI_NET:
                    t = rx.sub(rep, t)
                t = re.sub(r"^\d{1,2}(?:er)?\s+\w+\s*:\s*", "", t.strip())
                if not 30 <= len(t) <= 240:
                    continue
                if a < 1950:
                    v = villes_phrase(t, idx)
                    if len({x[0]["nom"] for x in v}) != 1:
                        continue
                    lieu, mq = v[0][0], t
                    for _, a0, z in sorted(v, key=lambda q: -q[1]):
                        mq = mq[:a0] + "{X}" + mq[z:]
                    fiche = {"lieu": t[v[0][1]:v[0][2]], "pays": lieu["cc"], "cc": lieu["cc"], "lat": round(lieu["lat"], 4),
                             "lon": round(lieu["lon"], 4)}
                else:
                    tr = geokiosk.trouver(t, ref[0])
                    if len({x[0]["id"] for x in tr}) != 1:
                        continue
                    v0 = tr[0][0]
                    mq = geokiosk.masquer(t, [(x[1], x[2]) for x in tr])
                    fiche = {"lieu": t[tr[0][1]:tr[0][2]], "pays": ref[1].get(v0["cc"], v0["cc"]), "cc": v0["cc"],
                             "lat": v0["lat"], "lon": v0["lon"]}
                dj = int(j0.group(1)) if j0 else jour
                try:
                    dt = date(a, m, dj).isoformat() if dj else f"{a}-{m:02d}"
                except ValueError:
                    dt = f"{a}-{m:02d}"
                out.append(dict(fiche, date=dt, titre=t, masque=mq, source="fr.wikipedia.org",
                                url="https://fr.wikipedia.org/wiki/" + urllib.parse.quote(page.replace(" ", "_"))))
        print(a, len(out), "manches", flush=True)
    return out


def main():
    mode = sys.argv[1]
    if mode == "gdelt":
        ecrire(f"gdelt-{sys.argv[2]}.json.gz", gdelt(int(sys.argv[2])))
    elif mode == "plans":
        ecrire(f"plans-{sys.argv[2]}.json.gz", plans(int(sys.argv[2])))
    elif mode == "wiki":
        ecrire(f"wiki-{sys.argv[2]}-{sys.argv[3]}.json.gz", wiki(int(sys.argv[2]), int(sys.argv[3])))


if __name__ == "__main__":
    main()
