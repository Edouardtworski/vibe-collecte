"""STRILLO · cours publiés en fichier avec la page (1/12/2026, décision d'Eddy : chargement plus rapide).

À chaque passage de collecte, après le recalcul des cours, écrit site/cotes.json (toute la vue `cotes`,
lue par pages de 1 000). La page le lit d'abord (servi par GitHub Pages, sans passer par la base), puis ne
demande à la base que les mots dont l'effet joueurs n'est pas nul (bonus en direct).
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presse import Supabase          # noqa: E402


def main(sortie):
    sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    cotes, k = [], 0
    while True:
        page = sb.appel("GET", f"/rest/v1/cotes?select=*&order=titre&limit=1000&offset={k}") or []
        cotes += page
        if len(page) < 1000:
            break
        k += 1000
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump({"genere": datetime.now(timezone.utc).isoformat(), "cotes": cotes}, f, ensure_ascii=False,
                  separators=(",", ":"))
    print(f"{len(cotes)} cours écrits dans {sortie}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site/cotes.json")
