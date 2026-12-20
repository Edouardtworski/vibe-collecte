"""Outil (20/12, demande d'Alice pour Instagram) : top des joueurs sur N jours (7 par défaut).
Lecture seule, quelques petites requêtes. Classés : joueurs avec au moins 1 ordre sur la période (comme la saison).
Gain = valeur totale actuelle / valeur totale il y a N jours (table `valeurs`, un point par heure ; à défaut la 1re
valeur de la période). Le journal étant public, n'affiche que le pseudo (déjà public dans le jeu), jamais d'identifiant."""
import os, sys, datetime, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase  # noqa: E402

N = int(os.environ.get("JOURS") or 7)
sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
debut = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=N)).isoformat()
D = urllib.parse.quote(debut)
ords = sb.appel("GET", f"/rest/v1/ordres?cree_le=gte.{D}&select=joueur") or []
actifs = sorted({o["joueur"] for o in ords})
res = []
for j in actifs:
    jo = (sb.appel("GET", f"/rest/v1/joueurs?id=eq.{j}&select=pseudo") or [{}])[0]
    av = sb.appel("GET", f"/rest/v1/valeurs?joueur=eq.{j}&h=lte.{D}&order=h.desc&limit=1&select=h,total") or \
         sb.appel("GET", f"/rest/v1/valeurs?joueur=eq.{j}&h=gte.{D}&order=h&limit=1&select=h,total")
    ap = sb.appel("GET", f"/rest/v1/valeurs?joueur=eq.{j}&order=h.desc&limit=1&select=h,total")
    if not av or not ap or float(av[0]["total"]) <= 0:
        continue
    a, b = float(av[0]["total"]), float(ap[0]["total"])
    nb = sum(1 for o in ords if o["joueur"] == j)
    res.append((b / a - 1, jo.get("pseudo", "?"), a, b, nb))
res.sort(reverse=True)
print("RAPPORT-DEBUT")
print(f"Top des joueurs sur {N} jours ({len(res)} classés : au moins 1 ordre sur la période)")
for i, (p, ps, a, b, nb) in enumerate(res[:5], 1):
    print(f"{i}. {ps} : {p*100:+.1f} %  ({a:,.0f} -> {b:,.0f} strilli, {nb} ordres)".replace(",", " "))
print("RAPPORT-FIN")
