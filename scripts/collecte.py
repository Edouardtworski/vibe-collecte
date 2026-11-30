#!/usr/bin/env python3
"""Collecteur STRILLO : titres de presse francophone depuis GDELT, toutes les 15 minutes.

Traduction serveur du script collecte.ps1 (PC d'Eddy), avec la même logique de rattrapage :
on regarde quels quarts d'heure manquent sur la fenêtre glissante, du plus ancien au plus
récent, et on en traite au plus MAX_LOTS par passage.

Stockage (aucune base de données nécessaire à ce stade) : une « release » GitHub nommée
`donnees`, qui contient
  - lots.csv                     : un lot par ligne (ts, articles_fr), l'index de ce qui est fait
  - titres-AAAA-MM-JJ.tsv.gz     : les titres du jour (ts, source, url, titre), un fichier par jour
Les fichiers sont remplacés à chaque passage : pas d'historique git qui gonfle.

Bibliothèque standard Python uniquement ; les échanges avec la release passent par `gh`.
"""
import csv
import gzip
import html
import io
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from collections import defaultdict
from datetime import datetime, timedelta, timezone

RELEASE = os.environ.get("STRILLO_RELEASE", "donnees")
FENETRE_J = int(os.environ.get("STRILLO_FENETRE_JOURS", "30"))
MAX_LOTS = int(os.environ.get("STRILLO_MAX_LOTS", "60"))
# Téléchargement direct sur le stockage Google de GDELT (et non par data.gdeltproject.org) : l'adresse
# habituelle garde en cache pendant jusqu'à 1 h un « 404 » obtenu avant la publication du fichier,
# ce qui faisait manquer des quarts d'heure pourtant publiés (incident du 29-30/11). Ici, un 404 n'est jamais mis en cache.
URL = "https://storage.googleapis.com/download/storage/v1/b/data.gdeltproject.org/o/gdeltv2%2F{ts}.translation.gkg.csv.zip?alt=media"
TITRE_RE = re.compile(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>")
TRAVAIL = tempfile.mkdtemp(prefix="strillo_")


# ---------------------------------------------------------------- release GitHub
def gh(*args, check=True):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check)


def assurer_release():
    if gh("release", "view", RELEASE, check=False).returncode != 0:
        gh("release", "create", RELEASE, "--title", "Données de collecte",
           "--notes", "Titres de presse francophone (GDELT), mis à jour toutes les 15 minutes.")


def telecharger(nom):
    """Récupère un fichier de la release ; None s'il n'existe pas encore."""
    r = gh("release", "download", RELEASE, "-p", nom, "-D", TRAVAIL, "--clobber", check=False)
    chemin = os.path.join(TRAVAIL, nom)
    return chemin if r.returncode == 0 and os.path.exists(chemin) else None


def deposer(chemin):
    gh("release", "upload", RELEASE, chemin, "--clobber")


# ---------------------------------------------------------------- GDELT
def lots_attendus(maintenant):
    """Tous les quarts d'heure de la fenêtre, alignés, sauf les 20 dernières minutes."""
    fin = maintenant - timedelta(minutes=20)
    fin = fin.replace(second=0, microsecond=0, minute=fin.minute - fin.minute % 15)
    debut = fin - timedelta(days=FENETRE_J)
    t, out = debut, []
    while t <= fin:
        out.append(t.strftime("%Y%m%d%H%M%S"))
        t += timedelta(minutes=15)
    return out


def lire_lot(ts):
    """Télécharge un lot GDELT et renvoie (nb_articles_fr, [(ts, source, url, titre), ...])."""
    for essai in range(3):
        try:
            req = urllib.request.Request(URL.format(ts=ts), headers={"Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=90) as r:
                brut = r.read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                # GDELT publie parfois avec retard : un lot récent absent sera redemandé plus tard ;
                # au-delà de 6 h, il est vraiment absent (rare) et on le marque vide
                age = datetime.now(timezone.utc) - datetime.strptime(ts, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
                if age < timedelta(hours=6):
                    raise RuntimeError("pas encore publié chez GDELT")
                return None
            if essai == 2:
                raise
        except Exception:
            if essai == 2:
                raise
        time.sleep(5)
    with zipfile.ZipFile(io.BytesIO(brut)) as z:
        texte = z.read(z.namelist()[0]).decode("utf-8", errors="replace")
    return analyser(ts, texte)


def analyser(ts, texte):
    """Filtre la presse francophone et extrait le titre original de chaque article."""
    n, titres = 0, []
    for ligne in texte.split("\n"):
        if "srclc:fra" not in ligne:
            continue
        n += 1
        f = ligne.split("\t")
        if len(f) <= 26:
            continue
        m = TITRE_RE.search(f[26])
        if not m:
            continue
        titre = re.sub(r"[\t\r\n]+", " ", html.unescape(m.group(1))).strip()
        if len(titre) >= 3:
            titres.append((ts, f[3], f[4], titre))
    return n, titres


# ---------------------------------------------------------------- passage
def amorcer():
    """Premier passage : dépose l'historique déjà collecté sur le PC (branche « amorce »)."""
    dossier = os.environ.get("STRILLO_AMORCE", "amorce")
    if not os.path.isdir(dossier):
        return
    fichiers = sorted(f for f in os.listdir(dossier) if f.endswith((".csv", ".tsv.gz")))
    print(f"Amorce : dépôt de {len(fichiers)} fichiers d'historique")
    for f in fichiers:
        deposer(os.path.join(dossier, f))


def main():
    assurer_release()
    fait = {}
    chemin_lots = telecharger("lots.csv")
    if not chemin_lots:
        amorcer()
        chemin_lots = telecharger("lots.csv")
    if chemin_lots:
        with open(chemin_lots, encoding="utf-8") as f:
            for row in csv.reader(f):
                if row and row[0].isdigit():
                    fait[row[0]] = row[1]

    # un lot marqué vide depuis moins de 2 jours est redemandé : GDELT l'a peut-être publié en retard
    # (le 29-30 novembre, des lots en retard ont été marqués vides à tort)
    recent = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y%m%d%H%M%S")
    manquants = [ts for ts in lots_attendus(datetime.now(timezone.utc))
                 if ts not in fait or (fait[ts].strip() == "0" and ts >= recent)]
    a_faire = manquants[:MAX_LOTS]
    print(f"{len(fait)} lots déjà collectés, {len(manquants)} manquants, {len(a_faire)} traités ce passage")
    if not a_faire:
        return

    par_jour = defaultdict(list)
    erreurs = 0
    for ts in a_faire:
        try:
            res = lire_lot(ts)
        except Exception as e:                      # réseau : on réessaiera au prochain passage
            print(f"  {ts} : échec ({e})", file=sys.stderr)
            erreurs += 1
            continue
        n, titres = res if res else (0, [])
        fait[ts] = str(n) if n else "00"            # « 00 » : vraiment vide (vérifié), pas redemandé
        par_jour[ts[:8]].extend(titres)
        print(f"  {ts} : {n} articles FR, {len(titres)} titres")

    for jour, nouveaux in par_jour.items():
        nom = f"titres-{jour[:4]}-{jour[4:6]}-{jour[6:]}.tsv.gz"
        existant = telecharger(nom)
        lignes = []
        if existant:
            with gzip.open(existant, "rt", encoding="utf-8") as f:
                lignes = [l.rstrip("\n").split("\t") for l in f if l.strip()]
        # si un passage précédent a été interrompu, on remplace proprement les lots retraités
        retraites = {t[0] for t in nouveaux}
        lignes = [l for l in lignes if l[0] not in retraites] + [list(t) for t in nouveaux]
        lignes.sort(key=lambda l: l[0])
        chemin = os.path.join(TRAVAIL, nom)
        with gzip.open(chemin, "wt", encoding="utf-8") as f:
            for l in lignes:
                f.write("\t".join(l) + "\n")
        deposer(chemin)

    chemin = os.path.join(TRAVAIL, "lots.csv")
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ts", "articles_fr"])
        for ts in sorted(fait):
            w.writerow([ts, fait[ts]])
    deposer(chemin)
    print(f"Terminé : {len(a_faire) - erreurs} lots ajoutés, {erreurs} en échec")


if __name__ == "__main__":
    main()
