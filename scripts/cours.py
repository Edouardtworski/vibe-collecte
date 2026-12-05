#!/usr/bin/env python3
"""Cotation STRILLO, formule F6, recalculée à chaque passage du collecteur.

Prix = max(plancher, 1 000 000 × M / V) × (1 + bonus joueurs)
  - M / V : part du titre dans les titres de presse francophone, avec mémoire progressive
            (chaque article perd la moitié de son poids tous les 2,5 jours) ;
  - plancher : 100 ; sans aucune actu depuis 3 jours, il s'use de 1 % par jour jusqu'à 50 ;
  - bonus joueurs : part des joueurs actifs qui détiennent le titre, plafonnée à +30 %
                    (0 tant qu'il n'y a pas de joueurs).

Entrée : la release « donnees » (lots.csv + titres-AAAA-MM-JJ.tsv.gz), titres.json.
Sortie : site/cours.json, servi par la page publique.
"""
import csv
import glob
import gzip
import json
import os
import re
import subprocess
import time
import unicodedata
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone

RELEASE = os.environ.get("STRILLO_RELEASE", "donnees")
DEMI_VIE_J = 2.5
K = 1_000_000
PLANCHER, PLANCHER_ABSOLU, USURE_J, SILENCE_H = 100.0, 50.0, 0.01, 72
DATA = "donnees"


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " " + re.sub(r"[^a-z0-9]+", " ", s) + " "


def recuperer():
    os.makedirs(DATA, exist_ok=True)
    # 5/12 : un raté passager de GitHub faisait échouer tout le passage (et envoyer un e-mail d'échec) → 3 essais
    for essai in range(3):
        r = subprocess.run(["gh", "release", "download", RELEASE, "-D", DATA, "--clobber",
                            "-p", "lots.csv", "-p", "titres-*.tsv.gz"])
        if r.returncode == 0:
            return
        print(f"Téléchargement des titres raté (essai {essai + 1}), nouvel essai dans {10 * (essai + 1)} s", flush=True)
        time.sleep(10 * (essai + 1))
    raise SystemExit("Téléchargement des titres impossible après 3 essais")


def pousser_supabase(sortie):
    """Envoie le cours presse de chaque titre au jeu (table « cours » de Supabase).
    Ne fait rien tant que les secrets SUPABASE_URL / SUPABASE_SERVICE_KEY ne sont pas posés."""
    url, cle = os.environ.get("SUPABASE_URL", "").rstrip("/"), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not cle:
        print("Supabase non configuré : cours non envoyés au jeu.")
        return
    lignes = [{"titre": t, "cat": s["cat"], "base": s["cours"], "var24h": s["var24h"],
               "mentions24h": s["mentions24h"], "maj": datetime.now(timezone.utc).isoformat()}
              for t, s in sortie.items()]
    entetes = {"apikey": cle, "Content-Type": "application/json",
               "Prefer": "resolution=merge-duplicates,return=minimal"}
    if cle.startswith("eyJ"):                       # ancienne clé « service_role » (JWT)
        entetes["Authorization"] = "Bearer " + cle
    req = urllib.request.Request(url + "/rest/v1/cours?on_conflict=titre",
                                 data=json.dumps(lignes).encode(), headers=entetes, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"Supabase : {len(lignes)} cours envoyés au jeu (HTTP {r.status}).")
    except urllib.error.HTTPError as e:
        print(f"Supabase : échec HTTP {e.code} : {e.read()[:300]!r}")


SOURCES_UNES = {"lemonde.fr": "LE MONDE", "lefigaro.fr": "LE FIGARO", "franceinfo.fr": "FRANCEINFO",
                "francetvinfo.fr": "FRANCEINFO", "liberation.fr": "LIBÉRATION", "leparisien.fr": "LE PARISIEN",
                "lequipe.fr": "L'ÉQUIPE", "lesechos.fr": "LES ÉCHOS", "20minutes.fr": "20 MINUTES",
                "ouest-france.fr": "OUEST-FRANCE", "bfmtv.com": "BFMTV", "lexpress.fr": "L'EXPRESS",
                "lepoint.fr": "LE POINT", "rtl.fr": "RTL", "europe1.fr": "EUROPE 1", "tf1info.fr": "TF1 INFO",
                "huffingtonpost.fr": "HUFFPOST", "courrierinternational.com": "COURRIER INTERNATIONAL",
                "lci.fr": "LCI", "nouvelobs.com": "L'OBS", "latribune.fr": "LA TRIBUNE", "ladepeche.fr": "LA DÉPÊCHE",
                "laprovence.com": "LA PROVENCE", "boursorama.com": "BOURSORAMA"}


def unes():
    """Les derniers gros titres des grands médias, pour le bandeau défilant du jeu."""
    fichiers = sorted(glob.glob(os.path.join(DATA, "titres-*.tsv.gz")))[-2:]
    vus, sortie = set(), []
    lignes = []
    for chemin in fichiers:
        with gzip.open(chemin, "rt", encoding="utf-8") as f:
            for ligne in f:
                p = ligne.rstrip("\n").split("\t")
                if len(p) >= 4:
                    dom = p[1].lower().removeprefix("www.")
                    if dom in SOURCES_UNES and p[2].startswith("https://"):
                        lignes.append((p[0], SOURCES_UNES[dom], p[3].strip(), p[2]))
    for lot, src, titre, url in sorted(lignes, reverse=True):
        if src in vus or len(titre) < 25:
            continue
        vus.add(src)
        sortie.append({"source": src, "titre": titre[:110], "url": url})
        if len(sortie) == 10:
            break
    with open("site/unes.json", "w", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False)
    print(f"Bandeau : {len(sortie)} unes.")


def main():
    if os.environ.get("STRILLO_SANS_TELECHARGEMENT") != "1":
        recuperer()
    conf = json.load(open("titres.json", encoding="utf-8"))["titres"]
    # alias en mots entiers : « pape » ne compte pas « papeterie »
    alias = {t: [" " + norm(a).strip() + " " for a in c["alias"]] for t, c in conf.items()}

    # volume d'articles par lot (index des lots collectés)
    lots = {}
    with open(os.path.join(DATA, "lots.csv"), encoding="utf-8") as f:
        for row in csv.reader(f):
            if row and row[0].isdigit():
                lots[row[0]] = 0
    # le volume de référence est le nombre de titres archivés par lot (même base que le comptage)
    comptes = {t: defaultdict(int) for t in conf}
    for chemin in sorted(glob.glob(os.path.join(DATA, "titres-*.tsv.gz"))):
        with gzip.open(chemin, "rt", encoding="utf-8") as f:
            for ligne in f:
                p = ligne.rstrip("\n").split("\t")
                if len(p) < 4 or p[0] not in lots:
                    continue
                lots[p[0]] += 1
                texte = norm(p[3] + " " + p[2])
                for t, als in alias.items():
                    if any(a in texte for a in als):
                        comptes[t][p[0]] += 1

    ts = sorted(k for k, v in lots.items() if v > 0)
    d = 0.5 ** (1 / (DEMI_VIE_J * 96))
    sortie = {}
    for t in conf:
        m = v = 0.0
        plancher, dernier = PLANCHER, None
        horaire = {}
        for k in ts:
            n = comptes[t].get(k, 0)
            m = m * d + n
            v = v * d + lots[k]
            instant = datetime.strptime(k, "%Y%m%d%H%M%S")
            if n:
                dernier, plancher = instant, PLANCHER
            elif dernier is None or instant - dernier > timedelta(hours=SILENCE_H):
                plancher = max(PLANCHER_ABSOLU, plancher * (1 - USURE_J) ** (1 / 96))
            prix = max(plancher, K * m / v if v else 0)
            horaire[k[:10]] = round(prix, 1)          # dernier cours de chaque heure
        heures = sorted(horaire)
        serie = [horaire[h] for h in heures]
        def variation(nb_h):
            if len(serie) <= nb_h:
                return None
            return round(serie[-1] / serie[-1 - nb_h] - 1, 4)
        mentions_24h = sum(c for k, c in comptes[t].items() if k >= ts[-96])
        sortie[t] = {"cat": conf[t]["cat"], "cours": serie[-1], "var24h": variation(24),
                     "var7j": variation(168), "mentions24h": mentions_24h, "serie": serie}

    premiere = datetime.strptime(heures[0], "%Y%m%d%H")
    os.makedirs("site", exist_ok=True)
    with open("site/cours.json", "w", encoding="utf-8") as f:
        json.dump({"maj": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
                   "dernier_lot": ts[-1], "debut": premiere.strftime("%Y-%m-%dT%H:00Z"),
                   "pas": "1h", "titres": sortie}, f, ensure_ascii=False, separators=(",", ":"))
    unes()
    top = sorted(sortie.items(), key=lambda x: -(x[1]["var24h"] or 0))[:5]
    print(f"{len(sortie)} titres cotés sur {len(ts)} lots. Plus fortes hausses 24 h :")
    for t, s in top:
        print(f"  {t:<16} {s['cours']:>8.0f}  {100 * (s['var24h'] or 0):+.0f} %")


if __name__ == "__main__":
    main()
