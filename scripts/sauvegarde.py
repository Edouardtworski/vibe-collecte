#!/usr/bin/env python3
"""Sauvegarde des données des joueurs (2/12/2026, décision d'Eddy : l'offre gratuite Supabase n'a aucune sauvegarde).

Chaque nuit (sauvegarde.yml) : copie des tables des joueurs et des décisions d'administration, plus la liste des comptes
(Auth), dans un fichier JSON compressé. Le fichier est chiffré par le workflow (mot de passe = SUPABASE_SERVICE_KEY,
seul Eddy l'a) avant d'être déposé dans la release publique « sauvegardes ». La presse et les courbes ne sont pas copiées :
elles se reconstruisent depuis l'archive GitHub. Ne prend aucune place dans la base (lecture seule).
Usage : sauvegarde.py fichier.json.gz
"""
import gzip
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

TABLES = ["joueurs", "positions", "ordres", "ordres_auto", "presences", "badges", "reactions", "messages",
          "signalements", "remarques", "suivis", "valeurs", "notifications", "abonnements_push", "evenements",
          "liste_noire", "titres", "flashs",
          # 7/12 : ajoutées (ligues, saisons, achats programmés, GeoKiosk, visiteurs, réglages de modération, clés des notifications)
          "achats_prog", "saisons", "resultats", "ligues", "ligue_membres", "ligue_positions", "ligue_ordres", "ligue_messages", "ligue_signalements",
          "ligue_resultats", "ligue_cartes", "ligue_recaps", "ligue_trophees", "bonus_champion", "ligue_ordres_auto",
          "ligue_achats_prog", "ligues_testeurs", "geo_duels", "geo_reponses", "geo_testeurs", "visiteurs",
          "gros_mots", "lexique", "mots_drame", "rubriques", "cles_push"]


def lire(url, cle, chemin):
    req = urllib.request.Request(url + chemin, headers={"apikey": cle, "Authorization": "Bearer " + cle})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    url, cle = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"]
    out = {"genere": datetime.now(timezone.utc).isoformat(), "tables": {}}
    for t in TABLES:
        lignes, k = [], 0
        try:
            while True:
                page = lire(url, cle, f"/rest/v1/{t}?select=*&limit=1000&offset={k}")
                lignes += page
                if len(page) < 1000:
                    break
                k += 1000
            out["tables"][t] = lignes
            print(f"{t} : {len(lignes)} lignes")
        except Exception as e:
            print(f"{t} : ERREUR {e}")
    comptes, p = [], 1
    try:
        while True:
            r = lire(url, cle, f"/auth/v1/admin/users?page={p}&per_page=1000")
            u = r.get("users", r) if isinstance(r, dict) else r
            comptes += u
            if len(u) < 1000:
                break
            p += 1
        print(f"comptes : {len(comptes)}")
    except Exception as e:
        print(f"comptes : ERREUR {e}")
    out["comptes"] = comptes
    with gzip.open(sys.argv[1], "wt", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, default=str)
    if not out["tables"].get("joueurs"):
        sys.exit("Sauvegarde vide : table joueurs illisible.")
    manquantes = [t for t in TABLES if t not in out["tables"]]
    if manquantes:                         # 7/12 : une table illisible fait échouer la sauvegarde (e-mail d'échec de GitHub)
        sys.exit("Tables non sauvegardées : " + ", ".join(manquantes))


if __name__ == "__main__":
    main()
