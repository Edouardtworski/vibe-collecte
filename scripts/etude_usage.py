"""Étude ponctuelle (10/12, question d'Eddy : connexions par jour et par joueur). Lit seulement, n'écrit rien.
Dépôt public : pseudos abrégés (3 lettres), aucun e-mail ni identifiant dans le journal.
« Ouverture » = l'appli ouverte (ou rechargée) par un joueur connecté (evenements.type = 'ouverture') ;
« jour joué » = table presences (un jour où le joueur est venu)."""
import os, sys, urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase  # noqa: E402

PARIS = ZoneInfo("Europe/Paris")
J = int(os.environ.get("JOURS", "14"))
sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
depuis = datetime.now(timezone.utc) - timedelta(days=J)
jo = {j["id"]: j for j in sb.appel("GET", "/rest/v1/joueurs?select=id,pseudo,cree_le,admin&limit=1000") or []}
ev, dernier = [], 0
while True:
    p = sb.appel("GET", "/rest/v1/evenements?select=id,joueur,cree_le&type=eq.ouverture"
                 f"&cree_le=gte.{urllib.parse.quote(depuis.isoformat())}&id=gt.{dernier}&order=id&limit=1000") or []
    ev += p
    if len(p) < 1000: break
    dernier = p[-1]["id"]
pres = sb.appel("GET", f"/rest/v1/presences?select=joueur,jour&jour=gte.{(depuis.date())}&limit=10000") or []
try:
    tps = sb.appel("GET", f"/rest/v1/temps_jour?select=joueur,jour,secondes&jour=gte.{depuis.date()}&limit=10000") or []
except Exception as e:
    tps = []; print("temps_jour illisible :", str(e)[:120])
def jour(t): return datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(PARIS).date()
par_jour, joueurs_jour = Counter(), defaultdict(set)
par_joueur, jours_joueur, der = Counter(), defaultdict(set), {}
for e in ev:
    d = jour(e["cree_le"]); par_jour[d] += 1; joueurs_jour[d].add(e["joueur"])
    par_joueur[e["joueur"]] += 1; der[e["joueur"]] = max(der.get(e["joueur"], ""), e["cree_le"])
for p in pres:
    jours_joueur[p["joueur"]].add(p["jour"])
def nom(j): x = jo.get(j, {}); return (x.get("pseudo") or "?")[:3] + "…" + (" (admin)" if x.get("admin") else "")
tous = sb.appel("GET", "/rest/v1/evenements?select=type,cree_le&order=id.desc&limit=1000") or []
print("CONTROLE derniers evenements :", Counter(x["type"].split("|")[0] for x in tous).most_common(8), "plus recent", tous[0]["cree_le"] if tous else None)
print("RAPPORT-DEBUT")
print(f"Inscrits : {len(jo)} · joueurs venus en {J} jours : {len(set(par_joueur) | set(jours_joueur))}")
print("\nPAR JOUR : joueurs différents · ouvertures de l'appli · moyenne par joueur")
for d in sorted(par_jour, reverse=True):
    n = len(joueurs_jour[d]); print(f"  {d:%a %d/%m} : {n:2d} joueurs · {par_jour[d]:3d} ouvertures · {par_jour[d]/n:.1f} par joueur")
pj = Counter(p["jour"] for p in pres)
print("\nJOUEURS VENUS PAR JOUR (presences) :", " · ".join(f"{d[8:10]}/{d[5:7]} {n}" for d, n in sorted(pj.items())))
print(f"\nPAR JOUEUR ({J} jours) : jours venus · ouvertures · moyenne par jour venu · dernière ouverture · inscrit le")
for j in sorted(set(par_joueur) | set(jours_joueur) | set(jo), key=lambda x: (-par_joueur[x], -len(jours_joueur[x]))):
    nj = len(jours_joueur[j]); o = par_joueur[j]
    d = der.get(j); d = datetime.fromisoformat(d.replace("Z", "+00:00")).astimezone(PARIS).strftime("%d/%m %H:%M") if d else "—"
    ins = jo.get(j, {}).get("cree_le", "")[:10]
    print(f"  {nom(j):14s} {nj:2d} j · {o:3d} ouv. · {o/nj if nj else 0:4.1f}/j · {d} · {ins}")
if tps:
    tj = defaultdict(dict)
    for x in tps: tj[x["joueur"]][x["jour"]] = x["secondes"]
    print("\nTEMPS PASSÉ (minutes par jour, du plus ancien au plus récent ; total)")
    for j in sorted(tj, key=lambda k: -sum(tj[k].values())):
        print(f"  {nom(j):14s} " + " · ".join(f"{d[8:10]}/{d[5:7]} {v // 60} min" for d, v in sorted(tj[j].items()))
              + f" · total {sum(tj[j].values()) // 60} min")
print("RAPPORT-FIN")
