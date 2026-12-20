"""Étude ponctuelle (20/12, demande d'Eddy : contenus Instagram) : top et flop des mots sur 7 jours.
Lit seulement (cotes + courbes_mini_json par paquets de 150 mots, pause entre deux), n'écrit rien."""
import os, sys, time, json
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase  # noqa: E402

sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
J = int(os.environ.get("JOURS", "7"))
cotes, off = [], 0
while True:
    p = sb.appel("GET", f"/rest/v1/cotes?select=titre,cat,base,mentions24h,sensible&order=titre&limit=1000&offset={off}") or []
    cotes += p; off += 1000
    if len(p) < 1000: break
cotes = [c for c in cotes if not c["sensible"] and c["base"]]
depuis = (datetime.now(timezone.utc) - timedelta(days=J)).isoformat()
cv = {}
for i in range(0, len(cotes), 150):
    ts = [c["titre"] for c in cotes[i:i+150]]
    cv.update(sb.appel("POST", "/rest/v1/rpc/courbes_mini_json", {"ts": ts, "depuis": depuis}) or {})
    time.sleep(0.5)
L = []
for c in cotes:
    v = [x for x in (cv.get(c["titre"]) or []) if x]
    if len(v) < 24: continue
    a, b = float(v[0]), float(c["base"])
    L.append(dict(t=c["titre"].lstrip("$"), cat=c["cat"], a=a, b=b, pct=(b / a - 1) * 100, m=c["mentions24h"] or 0, mx=max(map(float, v)), moy=sum(map(float, v)) / len(v)))
print("RAPPORT-DEBUT")
print(f"{len(L)} mots non sensibles avec une courbe sur {J} jours")
top = sorted([x for x in L if x["b"] >= 300 and x["m"] >= 5], key=lambda x: -x["pct"])[:25]
flop = sorted([x for x in L if x["a"] >= 300], key=lambda x: x["pct"])[:25]
for nom, l in (("TOP (cours actuel >= 300, >= 5 mentions 24 h)", top), ("FLOP (cours il y a 7 j >= 300)", flop)):
    print("\n" + nom)
    for x in l:
        print(f"  {x['pct']:+8.0f} %  {x['t']:<32} {x['cat'] or '':<10} {x['a']:>8.0f} -> {x['b']:>8.0f}  pic {x['mx']:>8.0f}  mentions24h {x['m']}")
print("\nPLUS CHERS (cours moyen sur la periode)")
for x in sorted(L, key=lambda x: -x["moy"])[:15]:
    print(f"  moyenne {x['moy']:>8.0f}  {x['t']:<32} {x['cat'] or '':<10} actuel {x['b']:>8.0f}  pic {x['mx']:>8.0f}")
print("RAPPORT-FIN")
