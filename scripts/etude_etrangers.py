"""STRILLO · étude ponctuelle (1/12/2026) : mots cotés surtout grâce à la presse étrangère ou aux sites écartés.

Lit un an de titres GDELT (releases « archive » + « donnees »), compte pour chaque mot actif ses mentions
(un site par quart d'heure) venant de sites gardés (France) et de sites écartés (scripts/sources.py),
et imprime entre RAPPORT-DEBUT / RAPPORT-FIN les mots dont la presse française pèse peu. Ne modifie rien.
"""
import glob
import gzip
import json
import os
import subprocess
import sys
import urllib.parse
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presse import norm, Supabase          # noqa: E402
from sources import exclu                  # noqa: E402


def main():
    import ahocorasick
    sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    titres, k = [], 0
    while True:
        page = sb.appel("GET", "/rest/v1/titres?select=titre,expressions,auto,cree_par&statut=eq.actif&order=titre"
                        f"&limit=1000&offset={k}") or []
        titres += page
        if len(page) < 1000:
            break
        k += 1000
    pos = defaultdict(int)
    k = 0
    while True:
        page = sb.appel("GET", f"/rest/v1/positions?select=titre&quantite=gt.0&order=titre&limit=1000&offset={k}") or []
        for x in page:
            pos[x["titre"]] += 1
        if len(page) < 1000:
            break
        k += 1000
    auto = ahocorasick.Automaton()
    par_exp = defaultdict(set)
    for i, t in enumerate(titres):
        for e in t["expressions"] or []:
            par_exp[e].add(i)
    for e, ids in par_exp.items():
        auto.add_word(e, ids)
    auto.make_automaton()
    for rel, dos in (("archive", "archive_dl"), ("donnees", "donnees_dl")):
        os.makedirs(dos, exist_ok=True)
        subprocess.run(["gh", "release", "download", rel, "-p", "titres-*.tsv.gz", "-D", dos, "--clobber"], check=False)
    fr, et = defaultdict(set), defaultdict(set)
    vus_jours = set()
    for c in sorted(glob.glob("donnees_dl/titres-*.tsv.gz")) + sorted(glob.glob("archive_dl/titres-*.tsv.gz")):
        j = os.path.basename(c)
        if j in vus_jours:
            continue
        vus_jours.add(j)
        with gzip.open(c, "rt", encoding="utf-8") as f:
            for ligne in f:
                p = ligne.rstrip("\n").split("\t")
                if len(p) < 4:
                    continue
                trouves = set()
                for _, ids in auto.iter(norm(p[3])):
                    trouves |= ids
                if not trouves:
                    continue
                cible = et if exclu(p[1]) else fr
                for i in trouves:
                    cible[i].add((p[0], p[1]))
    lignes = []
    for i, t in enumerate(titres):
        a, b = len(fr[i]), len(et[i])
        if a + b == 0:
            continue
        part = a / (a + b)
        if part < 0.25 or a < 5:
            lignes.append({"titre": t["titre"], "fr": a, "ecartes": b, "part_fr": round(part, 2),
                           "auto": t["auto"], "joueur": bool(t["cree_par"]), "detenteurs": pos.get(t["titre"], 0)})
    lignes.sort(key=lambda x: (x["part_fr"], x["fr"]))
    print("RAPPORT-DEBUT")
    print(json.dumps({"jours": len(vus_jours), "mots": len(titres), "liste": lignes}, ensure_ascii=False))
    print("RAPPORT-FIN")


if __name__ == "__main__":
    main()
