#!/usr/bin/env python3
"""Étude : que gagnerait-on à lire les flux RSS des médias en plus de GDELT ?

Relève une liste de flux RSS toutes les 2 minutes pendant DUREE minutes, puis compare
avec les titres captés par GDELT (release « donnees ») sur la même période :
  · volume par média (articles par heure), fréquence de publication ;
  · délai : quand l'article apparaît dans le flux vs quand GDELT le capte ;
  · couverture : part des articles RSS que GDELT n'a jamais vus.
Écrit etude/rapport.json et etude/rapport.md.
"""
import email.utils
import gzip
import json
import os
import re
import statistics
import subprocess
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from presse import norm                          # noqa: E402

FLUX = {
    "Le Monde (en continu)": "https://www.lemonde.fr/rss/en_continu.xml",
    "Le Monde (une)": "https://www.lemonde.fr/rss/une.xml",
    "Le Figaro (flash)": "https://www.lefigaro.fr/rss/figaro_flash-actu.xml",
    "Le Figaro (actualités)": "https://www.lefigaro.fr/rss/figaro_actualites.xml",
    "franceinfo": "https://www.francetvinfo.fr/titres.rss",
    "Libération": "https://www.liberation.fr/arc/outboundfeeds/rss-all/?outputType=xml",
    "20 Minutes": "https://www.20minutes.fr/feeds/rss-une.xml",
    "BFMTV": "https://www.bfmtv.com/rss/news-24-7/",
    "Le Parisien": "https://feeds.leparisien.fr/leparisien/rss",
    "Ouest-France": "https://www.ouest-france.fr/rss/une",
    "L'Équipe": "https://dwh.lequipe.fr/api/edito/rss?path=/",
    "Les Échos": "https://syndication.lesechos.fr/rss/rss_une.xml",
    "France 24": "https://www.france24.com/fr/rss",
    "RFI": "https://www.rfi.fr/fr/rss",
    "Le Point": "https://www.lepoint.fr/rss.xml",
    "L'Express": "https://www.lexpress.fr/arc/outboundfeeds/rss/alaune.xml",
    "L'Obs": "https://www.nouvelobs.com/a-la-une/rss.xml",
    "Mediapart": "https://www.mediapart.fr/articles/feed",
    "La Croix": "https://www.la-croix.com/RSS",
    "HuffPost": "https://www.huffingtonpost.fr/rss/all_headline.xml",
    "Europe 1": "https://www.europe1.fr/rss.xml",
    "RTL": "https://www.rtl.fr/actu/rss",
    "Sud Ouest": "https://www.sudouest.fr/rss.xml",
    "La Dépêche": "https://www.ladepeche.fr/rss.xml",
    "Le Progrès": "https://www.leprogres.fr/rss",
    "Le Dauphiné": "https://www.ledauphine.com/rss",
    "Courrier international": "https://www.courrierinternational.com/feed/all/rss.xml",
    "Marianne": "https://www.marianne.net/rss.xml",
    "Le JDD": "https://www.lejdd.fr/rss.xml",
    "Valeurs actuelles": "https://www.valeursactuelles.com/feeds/rss.xml",
    "Challenges": "https://www.challenges.fr/rss.xml",
    "Numerama": "https://www.numerama.com/feed/",
    "Franceinfo sport": "https://www.francetvinfo.fr/sports.rss",
    "RMC Sport": "https://rmcsport.bfmtv.com/rss/",
}
ENTETES = {"User-Agent": "Mozilla/5.0 (compatible; STRILLO-etude/1.0; +https://edouardtworski.github.io/vibe-collecte/)"}


def lire(url):
    req = urllib.request.Request(url, headers=ENTETES)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def date(txt):
    if not txt:
        return None
    try:
        d = email.utils.parsedate_to_datetime(txt.strip())
    except Exception:
        try:
            d = datetime.fromisoformat(txt.strip().replace("Z", "+00:00"))
        except Exception:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def items(xml):
    racine = ET.fromstring(xml)
    out = []
    for it in racine.iter():
        tag = it.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        enf = {c.tag.split("}")[-1]: c for c in it}
        titre = (enf.get("title").text or "").strip() if enf.get("title") is not None else ""
        lien = ""
        if enf.get("link") is not None:
            lien = enf["link"].text or enf["link"].get("href") or ""
        pub = None
        for k in ("pubDate", "published", "updated", "date"):
            if enf.get(k) is not None and enf[k].text:
                pub = date(enf[k].text); break
        if titre:
            out.append({"titre": re.sub(r"\s+", " ", titre), "lien": lien.strip(), "pub": pub.isoformat() if pub else None})
    return out


def relever(duree_min, pas_s=120):
    vus = {}           # (média, titre normalisé) -> {titre, pub, vu}
    etat = {m: {"ok": 0, "erreurs": 0, "derniere_erreur": None, "taille": 0} for m in FLUX}
    fin = time.time() + duree_min * 60
    tour = 0
    while True:
        tour += 1
        t0 = time.time()
        maintenant = datetime.now(timezone.utc).isoformat()
        for m, url in FLUX.items():
            try:
                its = items(lire(url))
                etat[m]["ok"] += 1; etat[m]["taille"] = len(its)
                for it in its:
                    k = (m, norm(it["titre"]))
                    if k not in vus:
                        vus[k] = {"media": m, "titre": it["titre"], "pub": it["pub"], "vu": maintenant, "tour": tour}
            except Exception as e:
                etat[m]["erreurs"] += 1; etat[m]["derniere_erreur"] = str(e)[:120]
        print(f"tour {tour} : {len(vus)} articles connus ({time.time() - t0:.0f} s)", flush=True)
        if time.time() + pas_s > fin:
            break
        time.sleep(max(0, pas_s - (time.time() - t0)))
    return list(vus.values()), etat


def titres_gdelt(jours):
    os.makedirs("etude/gdelt", exist_ok=True)
    lignes = []
    for j in jours:
        n = f"titres-{j}.tsv.gz"
        subprocess.run(["gh", "release", "download", "donnees", "-p", n, "-D", "etude/gdelt", "--clobber"],
                       capture_output=True)
        c = os.path.join("etude/gdelt", n)
        if os.path.exists(c):
            with gzip.open(c, "rt", encoding="utf-8") as f:
                for l in f:
                    p = l.rstrip("\n").split("\t")
                    if len(p) >= 4:
                        lignes.append((datetime.strptime(p[0], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc), p[1], norm(p[3])))
    return lignes


def main():
    duree = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    attente = int(sys.argv[2]) if len(sys.argv) > 2 else 35
    debut = datetime.now(timezone.utc)
    articles, etat = relever(duree)
    fin_releve = datetime.now(timezone.utc)
    print(f"Relevé terminé : {len(articles)} articles. Attente de {attente} min que GDELT rattrape…", flush=True)
    time.sleep(attente * 60)

    jours = sorted({(debut - timedelta(days=1)).date().isoformat(), debut.date().isoformat(), fin_releve.date().isoformat()})
    gd = titres_gdelt(jours)
    print(f"GDELT : {len(gd)} titres sur {jours}", flush=True)

    # articles RSS publiés pendant la fenêtre de relevé (hors stock déjà présent au 1er tour)
    fenetre = [a for a in articles if a["tour"] > 1 or (a["pub"] and datetime.fromisoformat(a["pub"]) >= debut)]
    gd_fen = [g for g in gd if debut - timedelta(hours=6) <= g[0] <= fin_releve + timedelta(minutes=attente)]
    for a in fenetre:
        n = norm(a["titre"]).strip()
        cle = n[:60]
        a["gdelt"] = None
        if len(cle) < 12:
            continue
        hits = [g[0] for g in gd_fen if cle in g[2]]
        if hits:
            a["gdelt"] = min(hits).isoformat()

    par_media = {}
    for m in FLUX:
        its = [a for a in fenetre if a["media"] == m]
        couverts = [a for a in its if a["gdelt"]]
        delais_flux = [(datetime.fromisoformat(a["vu"]) - datetime.fromisoformat(a["pub"])).total_seconds() / 60
                       for a in its if a["pub"] and a["tour"] > 1]
        delais_gdelt = [(datetime.fromisoformat(a["gdelt"]) - datetime.fromisoformat(a["pub"] or a["vu"])).total_seconds() / 60
                        for a in couverts]
        par_media[m] = {
            "flux_ok": etat[m]["ok"] > 0, "erreur": etat[m]["derniere_erreur"] if not etat[m]["ok"] else None,
            "articles_dans_le_flux": etat[m]["taille"], "nouveaux_en_1h": len(its),
            "vus_par_gdelt": len(couverts),
            "delai_flux_min": round(statistics.median(delais_flux), 1) if delais_flux else None,
            "delai_gdelt_min": round(statistics.median(delais_gdelt), 1) if delais_gdelt else None,
        }
    tous_couv = [a for a in fenetre if a["gdelt"]]
    dg = [(datetime.fromisoformat(a["gdelt"]) - datetime.fromisoformat(a["pub"] or a["vu"])).total_seconds() / 60 for a in tous_couv]
    df = [(datetime.fromisoformat(a["vu"]) - datetime.fromisoformat(a["pub"])).total_seconds() / 60 for a in fenetre if a["pub"] and a["tour"] > 1]
    gdelt_heure = len([g for g in gd if debut <= g[0] <= fin_releve]) / max(1e-9, (fin_releve - debut).total_seconds() / 3600)
    rapport = {
        "debut": debut.isoformat(), "fin": fin_releve.isoformat(),
        "flux_testes": len(FLUX), "flux_ok": sum(1 for m in FLUX if etat[m]["ok"]),
        "rss_nouveaux_en_fenetre": len(fenetre), "rss_par_heure": round(len(fenetre) / max(1e-9, (fin_releve - debut).total_seconds() / 3600)),
        "gdelt_titres_par_heure": round(gdelt_heure),
        "rss_vus_par_gdelt_pct": round(100 * len(tous_couv) / max(1, len(fenetre)), 1),
        "delai_median_rss_min": round(statistics.median(df), 1) if df else None,
        "delai_median_gdelt_min": round(statistics.median(dg), 1) if dg else None,
        "delai_p90_gdelt_min": round(statistics.quantiles(dg, n=10)[-1], 1) if len(dg) >= 10 else None,
        "medias": par_media,
        "exemples_manques_par_gdelt": [f"{a['media']} : {a['titre']}" for a in fenetre if not a["gdelt"]][:40],
    }
    os.makedirs("etude", exist_ok=True)
    json.dump(rapport, open("etude/rapport.json", "w"), ensure_ascii=False, indent=1)
    json.dump(articles, open("etude/articles.json", "w"), ensure_ascii=False)
    print(json.dumps({k: v for k, v in rapport.items() if k not in ("medias", "exemples_manques_par_gdelt")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
