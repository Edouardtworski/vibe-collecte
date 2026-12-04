"""Correction ponctuelle (4/12, cas TÉLÉTHON) : 117 mots créés le 29/11 étaient marqués « rattrapés » sans avoir reçu leur
historique d'un an (courbe commençant au 30 octobre). On efface leur mois d'octobre 2026 (2 points au plancher, sinon il
bloquerait l'ajout de l'historique) et on les remet à rattraper : la collecte refait leur année, 40 mots par passage.
Rejouable : ne touche que les mots actifs sans aucun mois de courbe avant octobre 2026."""
import os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase  # noqa: E402

sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
premier, o = {}, 0
while True:
    page = sb.appel("GET", f"/rest/v1/courbes?select=titre,mois&order=titre,mois&limit=1000&offset={o}") or []
    for c in page:
        premier[c["titre"]] = min(premier.get(c["titre"], "9999"), c["mois"])
    o += 1000
    if len(page) < 1000: break
actifs, o = [], 0
while True:
    page = sb.appel("GET", f"/rest/v1/titres?select=titre,rattrape&statut=eq.actif&order=titre&limit=1000&offset={o}") or []
    actifs += page; o += 1000
    if len(page) < 1000: break
cibles = [t["titre"] for t in actifs if premier.get(t["titre"], "9999") >= "2026-10-01" and t["rattrape"]]
print(f"{len(cibles)} mots à reprendre")
for t in cibles:
    q = urllib.parse.quote(t)
    oct_ = sb.appel("GET", f"/rest/v1/courbes?titre=eq.{q}&mois=eq.2026-10-01&select=pas,v") or []
    if oct_ and all(x is None or x <= 1000 for x in oct_[0]["v"]):      # seulement des points au plancher (≤ 100)
        sb.appel("DELETE", f"/rest/v1/courbes?titre=eq.{q}&mois=eq.2026-10-01", prefer="return=minimal")
    sb.appel("PATCH", f"/rest/v1/titres?titre=eq.{q}", {"rattrape": False}, prefer="return=minimal")
print("Fait : la collecte rattrape ces mots, 40 par passage.")
