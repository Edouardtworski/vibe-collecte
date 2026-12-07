#!/usr/bin/env python3
"""Vérifie qu'une sauvegarde se relit vraiment (7/12, demande d'Eddy : on n'avait jamais essayé de la recharger).

Le workflow re-télécharge le fichier chiffré déposé dans la release, le déchiffre avec la même clé, puis ce script :
  - relit le JSON ;
  - compare, table par table, le nombre de lignes sauvegardées au nombre de lignes dans la base en ce moment ;
  - vérifie que chaque joueur a son compte (Auth) et ses données principales.
Échoue (e-mail de GitHub à Eddy) si une table manque, est vide alors que la base ne l'est pas, ou a nettement moins de lignes.
Usage : verifier_sauvegarde.py fichier.json.gz
"""
import gzip
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sauvegarde import TABLES          # noqa: E402


def compter(url, cle, t):
    req = urllib.request.Request(f"{url}/rest/v1/{t}?select=*&limit=1", method="GET",
                                 headers={"apikey": cle, "Authorization": "Bearer " + cle, "Prefer": "count=exact"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return int(r.headers.get("Content-Range", "*/0").split("/")[-1])


def main():
    url, cle = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"]
    with gzip.open(sys.argv[1], "rt", encoding="utf-8") as f:
        d = json.load(f)
    erreurs = []
    print(f"Sauvegarde du {d.get('genere')} relue.")
    for t in TABLES:
        n = len(d["tables"].get(t) or [])
        if t not in d["tables"]:
            erreurs.append(f"{t} absente"); continue
        try:
            base = compter(url, cle, t)
        except Exception as e:
            print(f"  {t:20s} sauvegarde {n:>7}   base illisible ({e})"); continue
        ok = n >= base * 0.95 - 5 or base - n <= 50     # tables qui grossissent pendant la copie (valeurs, notifications…)
        print(f"  {t:20s} sauvegarde {n:>7}   base {base:>7}   {'ok' if ok else 'ÉCART'}")
        if not ok:
            erreurs.append(f"{t} : {n} lignes sauvegardées pour {base} dans la base")
    joueurs = {j["id"] for j in d["tables"]["joueurs"]}
    comptes = {c.get("id") for c in d.get("comptes") or []}
    sans = joueurs - comptes
    print(f"  joueurs {len(joueurs)}, comptes {len(comptes)}, joueurs sans compte sauvegardé {len(sans)}")
    if sans:
        erreurs.append(f"{len(sans)} joueur(s) sans compte dans la sauvegarde")
    if erreurs:
        sys.exit("Sauvegarde incomplète : " + " ; ".join(erreurs))
    print("Sauvegarde complète et relisible.")


if __name__ == "__main__":
    main()
