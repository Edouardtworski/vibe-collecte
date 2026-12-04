"""Étude ponctuelle (4/12, cas TÉLÉTHON : la courbe « 1 AN » commence au 30 octobre). Lit seulement, n'écrit rien.
Pour un mot : ses lignes de courbes (mois, pas, nombre de points) et son état (rattrapé, création). Puis, pour tous les
mots actifs : combien n'ont aucun mois de courbe avant octobre 2026 (historique d'un an manquant)."""
import os, sys, urllib.parse
from collections import defaultdict
sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase  # noqa: E402

sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
MOT = os.environ.get("MOT", "$TÉLÉTHON")
q = urllib.parse.quote(MOT)
print("RAPPORT-DEBUT")
print("titre", sb.appel("GET", f"/rest/v1/titres?titre=eq.{q}&select=titre,statut,rattrape,cree_le,auto,en_masse,expressions"))
for c in sb.appel("GET", f"/rest/v1/courbes?titre=eq.{q}&select=mois,pas,v&order=mois") or []:
    v = [x for x in c["v"] if x is not None]
    print(f"  {c['mois']} pas {c['pas']} : {len(v)} points, de {v[0]/10 if v else '-'} à {v[-1]/10 if v else '-'}, max {max(v)/10 if v else '-'}")
premier, o = {}, 0
while True:
    page = sb.appel("GET", f"/rest/v1/courbes?select=titre,mois&order=titre,mois&limit=1000&offset={o}") or []
    for c in page:
        premier[c["titre"]] = min(premier.get(c["titre"], "9999"), c["mois"])
    o += 1000
    if len(page) < 1000: break
actifs, o = [], 0
while True:
    page = sb.appel("GET", f"/rest/v1/titres?select=titre,rattrape,cree_le&statut=eq.actif&order=titre&limit=1000&offset={o}") or []
    actifs += page; o += 1000
    if len(page) < 1000: break
sans = [t for t in actifs if premier.get(t["titre"], "9999") >= "2026-10-01"]
par = defaultdict(int)
for t in sans: par[t["cree_le"][:10]] += 1
print(f"Mots actifs : {len(actifs)} ; sans historique avant octobre 2026 : {len(sans)} (rattrapés selon la base : {sum(1 for t in sans if t['rattrape'])})")
print("  par jour de création :", dict(sorted(par.items())))
print("  exemples :", [t["titre"] for t in sans[:25]])
print("RAPPORT-FIN")
