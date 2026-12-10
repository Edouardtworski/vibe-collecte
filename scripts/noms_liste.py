#!/usr/bin/env python3
"""Préparation de l'ajout de noms connus (2/12/2026, décision d'Eddy, cas DISIZ). Ne modifie pas la base.

  noms_liste.py b1 noms.json b1.json         noms d'un an d'archive (etude_noms.py), ≥ 20 sites, nettoyés : formules
                                             (« faut-il », « est-ce »), siècles, mots courants seuls (wordfreq), sigles
                                             courts peu cités ; « attente » si souvent cité avec des mots de drame.
  noms_liste.py b2 etudes/noms_connus.txt b2.json
                                             liste écrite à la main par catégorie, vérifiée sur Google Actualités
                                             (30 jours) : gardé si ≥ 5 titres de ≥ 3 sites le citent ; « attente » si
                                             ≥ 25 % de ces titres parlent de drame ou de justice ; déjà dans le jeu → écarté.
Les fichiers produits ont le format de `decouverte.py liste` ([{"nom", …, "attente"?}]).
"""
import json
import os
import re
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presse import Supabase, norm                                   # noqa: E402

SEUIL_B1 = 20
FORMULES = set("il elle vous on ce nous ils hui quelqu un une faut peut est sont etes avez connaissez dites bonjour week au "
               "qu aujourd rendez trois deux quatre cinq dix cent mille quel quelle voici voila merci adieu je puis ou jusqu".split())
GENERIQUES = set("iban rib api drh cio cse dash spring codex kiss saint pere primate scop dsa dnc rse cnc pnf".split())
ROMAIN = re.compile(r"^(x{0,3})(ix|iv|v?i{0,3})e?$")


def toutes(sb, chemin):
    res, k = [], 0
    while True:
        page = sb.appel("GET", f"{chemin}&limit=1000&offset={k}") or []
        res += page
        if len(page) < 1000:
            return res
        k += 1000


def deja(sb):
    exist = set()
    for t in toutes(sb, "/rest/v1/titres?select=expressions&order=titre"):
        exist.update(t.get("expressions") or [])
    noire = [x["expression"] for x in toutes(sb, "/rest/v1/liste_noire?select=expression&order=expression")]
    longs = [e for e in exist if len(e.strip()) >= 4]

    def present(nc):
        return nc in exist or any(e in nc for e in longs) or any(b in nc or nc in b for b in noire)
    return present


def b1(entree, sortie):
    from wordfreq import zipf_frequency
    from decouverte import PRENOMS
    sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    exist = set()
    for t in toutes(sb, "/rest/v1/titres?select=expressions&order=titre"):
        exist.update(t.get("expressions") or [])
    res, ecart = [], []
    for r in json.load(open(entree, encoding="utf-8")):
        if r["sites"] < SEUIL_B1:
            continue
        toks = r["nom"].split()
        pourquoi = None
        nc = " " + r["nom"] + " "
        if any(t in FORMULES for t in toks) or r["nom"] in GENERIQUES:
            pourquoi = "formule"
        elif toks[0] in ("affaire", "proces", "mort", "deces", "meurtre"):
            pourquoi = "fait divers"
        elif any(nc in e for e in exist):
            pourquoi = "déjà dans le jeu sous un nom plus long"
        elif all(t in PRENOMS for t in toks):
            pourquoi = "prénom(s)"
        elif len(toks) == 1 and r["sites"] < 30:
            pourquoi = "mot seul peu cité"
        elif any(ROMAIN.match(t) or re.match(r"^[a-z]?\d+[a-z]?$", t) for t in toks):
            pourquoi = "siècle / code"
        elif len(toks) == 1 and zipf_frequency(toks[0], "fr") >= 3.6:
            pourquoi = "mot courant"
        elif len(toks) == 1 and len(toks[0]) <= 3 and r["sites"] < 30:
            pourquoi = "sigle court peu cité"
        if pourquoi:
            ecart.append((pourquoi, r["nom"]))
            continue
        x = {"nom": r["nom"], "sites": r["sites"], "drame": r["drame"]}
        if r["drame"] >= 0.3:
            x["attente"] = f"Souvent cité avec des mots de justice ou de drame ({round(r['drame'] * 100)} % des titres sur l'année)"
        res.append(x)
    json.dump(res, open(sortie, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"B1 : {len(res)} noms gardés ({sum(1 for x in res if 'attente' in x)} en attente), {len(ecart)} écartés")
    for k in ("formule", "fait divers", "déjà dans le jeu sous un nom plus long", "prénom(s)", "mot seul peu cité",
              "siècle / code", "mot courant", "sigle court peu cité"):
        l = [n for p, n in ecart if p == k]
        print(f"  écartés « {k} » : {len(l)} — ex. {', '.join(l[:25])}")
    print("B1-LISTE")
    for x in res:
        print(f"  {x['sites']:4d} · {x['drame']:.2f} · {x['nom']}{'  [attente]' if 'attente' in x else ''}")


def b2(entree, sortie):
    from rss import lire
    from etude_rss import items
    from decouverte import GOOGLE, DRAME_JUSTICE
    sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    present = deja(sb)
    cat, noms = "", []
    for l in open(entree, encoding="utf-8"):
        l = l.strip()
        if l.startswith("## "):
            cat = l[3:]
        elif l and not l.startswith("#"):
            noms.append((cat, l))
    res, bilan = [], {"deja": [], "peu": [], "erreur": []}
    vus = set()
    for cat, nom in noms:
        nc = norm(nom)
        if nc in vus:
            continue
        vus.add(nc)
        if present(nc):
            bilan["deja"].append(nom); continue
        try:
            its = items(lire(GOOGLE.format(q=urllib.parse.quote(nom))))
        except Exception as e:
            bilan["erreur"].append(nom); print(f"  {nom} : Google injoignable ({str(e)[:60]})"); time.sleep(5); continue
        bons = []
        for it in its:
            t = it["titre"]; site = t.rsplit(" - ", 1)[-1] if " - " in t else "?"
            nt = norm(t.rsplit(" - ", 1)[0] if " - " in t else t)
            if nc in nt:
                bons.append((nt, site))
        sites = {s for _, s in bons}
        drame = sum(1 for nt, _ in bons if any(d in " " + nt + " " for d in DRAME_JUSTICE)) / len(bons) if bons else 0
        if len(bons) >= 5 and len(sites) >= 3:
            # l'admission habituelle (articles de notre base, mots de drame) décide de l'attente : le drame mesuré sur les
            # titres Google est trop large (« la mort de… », hommages, prénoms courants) — gardé pour information
            res.append({"nom": nom, "cat": cat, "titres": len(bons), "sites": len(sites), "drame_google": round(drame, 2),
                        "forcer": True})
        else:
            bilan["peu"].append(f"{nom} ({len(bons)}/{len(sites)})")
        time.sleep(1)
    json.dump(res, open(sortie, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"B2 : {len(noms)} noms écrits, {len(res)} gardés ({sum(1 for x in res if 'attente' in x)} en attente), "
          f"{len(bilan['deja'])} déjà dans le jeu, {len(bilan['peu'])} trop peu cités ce mois-ci, {len(bilan['erreur'])} erreurs")
    print("  déjà dans le jeu :", ", ".join(bilan["deja"]))
    print("  trop peu cités :", ", ".join(bilan["peu"]))
    print("B2-LISTE")
    for x in res:
        print(f"  {x['cat'][:22]:22s} · {x['titres']:3d} titres · {x['sites']:3d} sites · {x['nom']}")


def fusion(f1, f2, sortie):
    """B2 d'abord (vérifiés sur Google), puis B1 sans les noms déjà présents (même nom, ou contenu dans un nom de B2)."""
    l2, l1 = json.load(open(f2, encoding="utf-8")), json.load(open(f1, encoding="utf-8"))
    pris = {norm(x["nom"]) for x in l2}
    res = list(l2)
    for x in l1:
        n = norm(x["nom"])
        if n in pris or any(n in p or p in n for p in pris):
            continue
        pris.add(n); res.append(x)
    json.dump(res, open(sortie, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Fusion : {len(res)} noms ({len(l2)} de B2, {len(res) - len(l2)} de B1)")


if __name__ == "__main__":
    if sys.argv[1] == "fusion":
        fusion(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        {"b1": b1, "b2": b2}[sys.argv[1]](sys.argv[2], sys.argv[3])
