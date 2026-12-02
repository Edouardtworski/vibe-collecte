"""STRILLO · cours publiés en fichier avec la page (1/12/2026, décision d'Eddy : chargement plus rapide).

À chaque passage de collecte, après le recalcul des cours, écrit site/cotes.json (toute la vue `cotes`,
lue par pages de 1 000). La page le lit d'abord (servi par GitHub Pages, sans passer par la base), puis ne
demande à la base que les mots dont l'effet joueurs n'est pas nul (bonus en direct).

2/12 (décision d'Eddy, cas IKEA puis GAD ELMALEH) : champ `grands` = {mot: [nombre de grands médias en 24 h, minute du
comptage]} pour les mots qui peuvent entrer dans « Ça monte » (≥ 3 mentions, en hausse, non sensibles). La page n'y montre
que les mots à ≥ 3 grands médias (rang 1 ou 2, comme le FLASH). Comptage par `pourquoi` (comme flash.py), gardé d'un
passage à l'autre (fichier publié la fois d'avant) : les mots jamais comptés d'abord, puis ceux comptés il y a plus de 3 h ;
80 appels et 120 s au plus par passage pour ménager la base.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presse import Supabase          # noqa: E402
from flash import grands_medias      # noqa: E402

PUBLIE = "https://edouardtworski.github.io/vibe-collecte/cotes.json"
MAX_APPELS, MAX_SECONDES, REVOIR_MIN = 80, 120, 180


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def compter_grands(sb, cotes):
    try:
        with urllib.request.urlopen(PUBLIE, timeout=20) as r:
            avant = json.load(r).get("grands") or {}
    except Exception as e:                      # noqa: BLE001
        print("Comptage précédent illisible :", e); avant = {}
    cand = []
    for c in cotes:
        v = max(num(c.get("var6h")) or 0, num(c.get("var24h")) or 0)
        if not c.get("sensible") and (c.get("mentions24h") or 0) >= 3 and v > 0:
            cand.append((v, c["titre"]))
    cand.sort(reverse=True)
    maintenant = int(time.time() // 60)
    garde = {t: avant[t] for _, t in cand if t in avant}
    a_faire = [t for _, t in cand if t not in garde] + \
              sorted((t for _, t in cand if t in garde and maintenant - garde[t][1] > REVOIR_MIN), key=lambda t: garde[t][1])
    depuis = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    debut, n = time.time(), 0
    for t in a_faire[:MAX_APPELS]:
        if time.time() - debut > MAX_SECONDES:
            break
        try:
            garde[t] = [grands_medias(sb, t, depuis), maintenant]; n += 1
        except Exception as e:                  # noqa: BLE001
            print("pourquoi", t, e)
    print(f"Grands médias : {len(cand)} mots candidats, {n} comptés ({time.time() - debut:.0f} s), "
          f"{sum(1 for x in garde.values() if x[0] >= 3)} à 3 grands médias ou plus, {len(cand) - len(garde)} pas encore comptés")
    return garde


def main(sortie):
    sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    cotes, k = [], 0
    while True:
        page = sb.appel("GET", f"/rest/v1/cotes?select=*&order=titre&limit=1000&offset={k}") or []
        cotes += page
        if len(page) < 1000:
            break
        k += 1000
    try:
        grands = compter_grands(sb, cotes)
    except Exception as e:                      # noqa: BLE001
        print("Comptage des grands médias impossible :", e); grands = None
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump({"genere": datetime.now(timezone.utc).isoformat(), "cotes": cotes, "grands": grands}, f, ensure_ascii=False,
                  separators=(",", ":"))
    print(f"{len(cotes)} cours écrits dans {sortie}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site/cotes.json")
