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
import unicodedata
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
    subprocess.run(["gh", "release", "download", RELEASE, "-D", DATA, "--clobber",
                    "-p", "lots.csv", "-p", "titres-*.tsv.gz"], check=True)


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
    top = sorted(sortie.items(), key=lambda x: -(x[1]["var24h"] or 0))[:5]
    print(f"{len(sortie)} titres cotés sur {len(ts)} lots. Plus fortes hausses 24 h :")
    for t, s in top:
        print(f"  {t:<16} {s['cours']:>8.0f}  {100 * (s['var24h'] or 0):+.0f} %")


if __name__ == "__main__":
    main()
