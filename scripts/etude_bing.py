"""Étude ponctuelle (4/12) : Bing Actualités apporterait-il des articles que Google Actualités ne donne pas, pour les
médias lus via Google (« gn: ») ? Compare, par média, les titres normalisés de Bing avec ceux de Google sur 24 h.
Ne modifie rien."""
import os, sys, re, time
sys.path.insert(0, os.path.dirname(__file__))
from rss import FLUX, BN, lire, items, vraie_adresse   # noqa: E402
from presse import norm                                  # noqa: E402

G24 = "https://news.google.com/rss/search?q=site:{d}+when:1d&hl=fr&gl=FR&ceid=FR:fr"
print("RAPPORT-DEBUT")
tot_b = tot_nouv = 0
for m, us in FLUX.items():
    for u in us:
        if not u.startswith("gn:"):
            continue
        d = u[3:]
        try:
            g = items(lire(G24.format(d=d)))
            gt = {norm(re.sub(r"\s+-\s+[^-]{2,60}$", "", i["titre"])) for i in g}
        except Exception as e:
            print(f"{m:26} Google KO {e}"); continue
        try:
            b = items(lire(BN.format(d=d)))
        except Exception as e:
            print(f"{m:26} Bing KO {e}"); continue
        nouv = [i for i in b if norm(i["titre"]) not in gt]
        proches = [i for i in nouv if any(norm(i["titre"])[:40] == x[:40] for x in gt)]
        tot_b += len(b); tot_nouv += len(nouv)
        print(f"{m:26} Google 24 h : {len(g):3}  Bing : {len(b):2}  absents de Google : {len(nouv):2} (dont {len(proches)} au titre presque identique)")
        for i in nouv[:3]:
            print(f"      + {i['titre'][:90]}  [{(i.get('pub') or '')[:16]}]")
        time.sleep(1)
print(f"TOTAL Bing {tot_b}, absents de Google {tot_nouv}")
print("RAPPORT-FIN")
