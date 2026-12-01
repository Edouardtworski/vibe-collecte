#!/usr/bin/env python3
"""Injecte dans le jeu l'historique « RSS » (plans de site, histo/rss-histo-*.tsv.gz) et les articles de la
veille RSS relevés avant la bascule (rss_dl/rss-*.tsv.gz), dans les quarts d'heure passés déjà présents.

  · un article déjà connu (même adresse, venue de GDELT ou déjà envoyée) est ignoré ;
  · chaque article entre dans le quart d'heure de sa date de publication ; le volume du quart d'heure est augmenté ;
  · ensuite tous les mots sont marqués « à recalculer » (presse.py les recalcule sur 31 jours, 40 par passage).
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import glob
import gzip
import os
import re
import sys
import urllib.parse
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase, norm, domaine, iso, moment_rss, lot_de      # noqa: E402


def cle_url(u):
    u = re.sub(r"[?#].*", "", u.strip().lower())
    u = re.sub(r"^https?://(www\.)?", "", u)
    return u.rstrip("/")


def main():
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    sb = Supabase(url, cle)
    borne = datetime.now(timezone.utc) - timedelta(days=30)

    # adresses déjà connues : GDELT (fichiers de collecte) + presse de Supabase (adresses gardées 7 jours)
    connues = set()
    for c in glob.glob("donnees/titres-*.tsv.gz"):
        with gzip.open(c, "rt", encoding="utf-8") as f:
            for l in f:
                p = l.rstrip("\n").split("\t")
                if len(p) >= 3:
                    connues.add(cle_url(p[2]))
    dernier = 0                                   # lecture par « id suivant », jamais par décalage
    while True:
        page = sb.appel("GET", f"/rest/v1/presse?select=id,url&url=not.is.null&order=id&limit=1000&id=gt.{dernier}") or []
        connues |= {cle_url(x["url"]) for x in page if x.get("url")}
        if len(page) < 1000:
            break
        dernier = page[-1]["id"]
    print(f"{len(connues)} adresses déjà connues")

    # quarts d'heure présents dans Supabase et leur volume
    lots, k = {}, 0
    while True:
        page = sb.appel("GET", "/rest/v1/presse_lots?select=lot,volume&order=lot&limit=1000&offset=" + str(k)
                        + "&lot=gt." + urllib.parse.quote(borne.isoformat())) or []
        for x in page:
            lots[datetime.fromisoformat(x["lot"]).strftime("%Y%m%d%H%M%S")] = x["volume"]
        if len(page) < 1000:
            break
        k += 1000
    print(f"{len(lots)} quarts d'heure dans le jeu")

    # 0. doublons exacts (même quart d'heure, même titre normalisé, même site) : on n'en garde qu'un
    #    (les adresses étant effacées après 7 jours, une 2e injection pouvait re-ajouter d'anciens articles)
    existants, doublons, dernier = set(), [], 0
    while True:
        page = sb.appel("GET", "/rest/v1/presse?select=id,lot,texte,source&order=id&limit=1000&id=gt." + str(dernier)
                        + "&lot=gt." + urllib.parse.quote(borne.isoformat())) or []
        for x in page:
            c3 = (datetime.fromisoformat(x["lot"]).strftime("%Y%m%d%H%M%S"), x["texte"], x["source"])
            if c3 in existants:
                doublons.append((x["id"], c3[0]))
            else:
                existants.add(c3)
        if len(page) < 1000:
            break
        dernier = page[-1]["id"]
    if doublons:
        moins = defaultdict(int)
        for i in range(0, len(doublons), 200):
            ids = ",".join(str(d[0]) for d in doublons[i:i + 200])
            sb.appel("DELETE", f"/rest/v1/presse?id=in.({ids})", prefer="return=minimal")
        for _, l in doublons:
            moins[l] += 1
        for l, n in moins.items():
            if l in lots:
                lots[l] = max(0, lots[l] - n)
        maj = [{"lot": iso(l), "volume": lots[l]} for l in moins if l in lots]
        for i in range(0, len(maj), 500):
            sb.appel("POST", "/rest/v1/presse_lots?on_conflict=lot", maj[i:i + 500], prefer="resolution=merge-duplicates,return=minimal")
    print(f"Doublons exacts supprimés : {len(doublons)}")

    # 1. articles RSS déjà en base mais rangés à l'heure de relevé d'un « déversement » : on les retire
    #    (ils seront remis ci-dessous à leur heure de publication)
    a_retirer = defaultdict(list)
    for c in sorted(glob.glob("rss_dl/rss-*.tsv.gz")):
        with gzip.open(c, "rt", encoding="utf-8") as f:
            for l in f:
                p = l.rstrip("\n").split("\t")
                if len(p) < 5 or not p[0].isdigit():
                    continue
                vrai, releve = lot_de(moment_rss(p[0], p[1])), lot_de(datetime.strptime(p[0], "%Y%m%d%H%M%S"))
                if vrai != releve and releve in lots:
                    a_retirer[releve].append(p[3])
    retires = 0
    for lot, urls in a_retirer.items():
        for u in urls:
            r = sb.appel("DELETE", "/rest/v1/presse?lot=eq." + urllib.parse.quote(iso(lot)) + "&url=eq." + urllib.parse.quote(u, safe=""),
                         prefer="return=representation") or []
            retires += len(r)
            lots[lot] = max(0, lots[lot] - len(r))
            if r:
                connues.discard(cle_url(u))
    if retires:
        sb.appel("POST", "/rest/v1/presse_lots?on_conflict=lot", [{"lot": iso(l), "volume": lots[l]} for l in a_retirer],
                 prefer="resolution=merge-duplicates,return=minimal")
    print(f"Articles déversés replacés : {retires} retirés de leur quart d'heure de relevé")

    a_ajouter, deja_vu, hors_lot = defaultdict(list), set(), 0
    for c in sorted(glob.glob("histo/rss-histo-*.tsv.gz")) + sorted(glob.glob("rss_dl/rss-*.tsv.gz")):
        with gzip.open(c, "rt", encoding="utf-8") as f:
            for l in f:
                p = l.rstrip("\n").split("\t")
                if len(p) < 5 or not p[0].isdigit():
                    continue
                cu = cle_url(p[3])
                if not cu or cu in connues or cu in deja_vu:
                    continue
                lot = lot_de(moment_rss(p[0], p[1]) if "rss-histo-" not in c else datetime.strptime(p[0], "%Y%m%d%H%M%S"))
                if lot not in lots:
                    hors_lot += 1
                    continue
                texte, site = norm(p[4]), (domaine(p[3], p[2]) or p[2])[:80]
                if (lot, texte, site) in existants:
                    continue
                deja_vu.add(cu); existants.add((lot, texte, site))
                a_ajouter[lot].append({"lot": iso(lot), "texte": texte, "titre": p[4].strip()[:300],
                                       "source": site, "url": p[3][:500]})
    n = sum(len(v) for v in a_ajouter.values())
    print(f"À ajouter : {n} articles dans {len(a_ajouter)} quarts d'heure ({hors_lot} hors des quarts d'heure du jeu)")
    if not n:
        if retires or doublons:
            sb.appel("PATCH", "/rest/v1/titres?titre=not.is.null", {"a_recalculer": True}, prefer="return=minimal")
        return

    lignes = [x for l in sorted(a_ajouter) for x in a_ajouter[l]]
    for i in range(0, len(lignes), 2000):
        sb.appel("POST", "/rest/v1/presse", lignes[i:i + 2000], prefer="return=minimal")
    maj = [{"lot": iso(l), "volume": lots[l] + len(v)} for l, v in a_ajouter.items()]
    for i in range(0, len(maj), 500):
        sb.appel("POST", "/rest/v1/presse_lots?on_conflict=lot", maj[i:i + 500],
                 prefer="resolution=merge-duplicates,return=minimal")
    sb.appel("PATCH", "/rest/v1/titres?titre=not.is.null", {"a_recalculer": True}, prefer="return=minimal")
    print(f"Injecté : {n} articles ; tous les mots seront recalculés sur 31 jours (40 par passage de collecte).")


if __name__ == "__main__":
    main()
