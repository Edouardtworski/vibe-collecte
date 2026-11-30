#!/usr/bin/env python3
"""Outil : teste une liste d'adresses de flux RSS (réponse, nombre d'articles, date du plus récent).
Usage : test_flux.py fichier.txt   (une ligne par flux : « Média | adresse »)."""
import concurrent.futures as cf
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from rss import lire                               # noqa: E402  (mêmes en-têtes et cookies que la veille)
from etude_rss import items                        # noqa: E402


def tester(ligne):
    m, u = [x.strip() for x in ligne.split("|", 1)]
    try:
        its = items(lire(u))
        pubs = sorted([i["pub"] for i in its if i.get("pub")], reverse=True)
        return f"OK   {m:28} {len(its):4} articles  dernier {pubs[0][:16] if pubs else '?':16}  {u}"
    except Exception as e:
        return f"KO   {m:28} {str(e)[:60]:60}  {u}"


lignes = [l for l in open(sys.argv[1], encoding="utf-8") if "|" in l and not l.startswith("#")]
with cf.ThreadPoolExecutor(12) as ex:
    for r in ex.map(tester, lignes):
        print(r, flush=True)
