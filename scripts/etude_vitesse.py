"""Étude ponctuelle (14/12, question d'Eddy : d'où viennent les 3,3 s « dans les mauvais cas » de « Cours et portefeuille à jour » ?).
Lit seulement (evenements perf_maj / perf_ouv / perf_courbe des 7 derniers jours), n'écrit rien. Pseudos abrégés.
perf_maj = temps entre l'ouverture de la page et l'arrivée des cours et du portefeuille (une mesure par chargement de page)."""
import os, sys, urllib.parse, statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase  # noqa: E402

PARIS = ZoneInfo("Europe/Paris")
sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
depuis = datetime.now(timezone.utc) - timedelta(days=int(os.environ.get("JOURS", "7")))
jo = {j["id"]: j for j in sb.appel("GET", "/rest/v1/joueurs?select=id,pseudo,admin&limit=1000") or []}
ev, dernier = [], 0
while True:
    p = sb.appel("GET", "/rest/v1/evenements?select=id,joueur,type,titre,cree_le&type=in.(perf_maj,perf_ouv)"
                 f"&cree_le=gte.{urllib.parse.quote(depuis.isoformat())}&id=gt.{dernier}&order=id&limit=1000") or []
    ev += p
    if len(p) < 1000: break
    dernier = p[-1]["id"]

def q(l, f): l = sorted(l); return l[min(len(l) - 1, int(f * len(l)))] if l else 0
def ligne(nom, l): print(f"  {nom:<34} {len(l):>5} mesures · médiane {q(l,.5)/1000:.1f} s · 9 fois sur 10 {q(l,.9)/1000:.1f} s · pire {max(l)/1000 if l else 0:.1f} s")

maj = []
for e in ev:
    if e["type"] != "perf_maj": continue
    ms, det, net = (e["titre"] or "||").split("|")[:3]
    t = datetime.fromisoformat(e["cree_le"].replace("Z", "+00:00"))
    maj.append({"ms": int(ms), "net": net or "inconnu", "t": t, "j": e["joueur"]})
print("RAPPORT-DEBUT")
print(f"Cours et portefeuille à jour : {len(maj)} mesures en 7 jours")
ligne("tout", [m["ms"] for m in maj])
print("\nSelon le moment dans le quart d'heure (la mise à jour des cours commence à :00, :15, :30, :45 et dure ~3 à 6 min) :")
for a, b, nom in ((0, 2, "0-2 min après"), (2, 6, "2-6 min après (base occupée)"), (6, 15, "6-15 min après (base calme)")):
    ligne(nom, [m["ms"] for m in maj if a <= m["t"].minute % 15 < b])
COUPURE = datetime(2026, 12, 15, 16, 0, tzinfo=timezone.utc)   # mots endormis activés (17 h à Paris)
print("\nAvant / après les mots endormis (15/12 à 17 h ; mesures de plus de 60 s écartées) :")
for nom, f in (("avant", lambda m: m["t"] < COUPURE), ("après", lambda m: m["t"] >= COUPURE)):
    l = [m for m in maj if f(m) and m["ms"] <= 60000]
    ligne(nom + " · tout", [m["ms"] for m in l])
    ligne(nom + " · 2-6 min après (mise à jour)", [m["ms"] for m in l if 2 <= m["t"].minute % 15 < 6])
    ligne(nom + " · le reste du temps", [m["ms"] for m in l if not 2 <= m["t"].minute % 15 < 6])
print("\nSelon la connexion :")
par = defaultdict(list)
for m in maj: par[m["net"]].append(m["ms"])
for k, l in sorted(par.items(), key=lambda x: -len(x[1])): ligne(k, l)
print("\nSelon l'heure (Paris) :")
par = defaultdict(list)
for m in maj: par[m["t"].astimezone(PARIS).hour // 3 * 3].append(m["ms"])
for k in sorted(par): ligne(f"{k:02d} h - {k+3:02d} h", par[k])
print("\nSelon le joueur :")
par = defaultdict(list)
for m in maj: par[m["j"]].append(m["ms"])
for k, l in sorted(par.items(), key=lambda x: -len(x[1])):
    x = jo.get(k, {}); ligne((x.get("pseudo") or "?")[:3] + "…" + (" (admin)" if x.get("admin") else ""), l)
lents = sorted(maj, key=lambda m: -m["ms"])[:25]
print("\nLes 25 plus lentes (heure de Paris, minute dans le quart d'heure, connexion) :")
for m in lents:
    t = m["t"].astimezone(PARIS)
    print(f"  {m['ms']/1000:5.1f} s  {t:%d/%m %H:%M}  (+{t.minute % 15} min)  {m['net']}")
print("RAPPORT-FIN")
