"""Étude ponctuelle (dépôt public : pseudos abrégés, aucun identifiant ni e-mail dans le journal) (3/12) : vérifier le classement de la saison en cours. Lit seulement, n'écrit rien.
Pour chaque joueur classé : valeur, départ retenu, % de gain, rang, et de quoi recouper (solde, positions,
1re valeur horaire du mois, jours joués, ordres du mois). Compare avec le classement général."""
import os, sys, json, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase  # noqa: E402

sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
s = sb.appel("POST", "/rest/v1/rpc/saison_courante", {})
sa = sb.appel("GET", f"/rest/v1/saisons?id=eq.{s}&select=*")[0]
print("SAISON", json.dumps(sa, ensure_ascii=False))
D = urllib.parse.quote(sa["debut"])
c = sb.appel("POST", "/rest/v1/rpc/_calcul_saison", {"s": s}) or []
gen = {x.get("jid") or x.get("joueur") or x.get("id"): x for x in (sb.appel("GET", "/rest/v1/classement?select=*") or [])}
print("RAPPORT-DEBUT")
tous = sb.appel("GET", "/rest/v1/joueurs?select=solde") or []
print("SOLDES", sorted(round(float(x["solde"])) for x in tous), "| positions", len(sb.appel("GET", "/rest/v1/positions?quantite=gt.0&select=titre") or []),
      "| reventes auto", len(sb.appel("GET", "/rest/v1/ordres_auto?select=titre") or []), "| resultats 2026-12", len(sb.appel("GET", "/rest/v1/resultats?saison=eq.2026-12&select=rang") or []))
for r in sorted(c, key=lambda x: x["rang"]):
    j = r["jid"]
    jo = sb.appel("GET", f"/rest/v1/joueurs?id=eq.{j}&select=solde,cree_le")[0]
    v1 = sb.appel("GET", f"/rest/v1/valeurs?joueur=eq.{j}&h=gte.{D}&order=h&limit=1&select=*")
    vd = sb.appel("GET", f"/rest/v1/valeurs?joueur=eq.{j}&order=h.desc&limit=1&select=*")
    av = sb.appel("GET", f"/rest/v1/valeurs?joueur=eq.{j}&h=lt.{D}&order=h.desc&limit=1&select=*")
    pres = sb.appel("GET", f"/rest/v1/presences?joueur=eq.{j}&select=*") or []
    od = sb.appel("GET", f"/rest/v1/ordres?joueur=eq.{j}&cree_le=gte.{D}&select=sens,montant,cree_le") or []
    pos = sb.appel("GET", f"/rest/v1/positions?joueur=eq.{j}&quantite=gt.0&select=titre,quantite,investi") or []
    ap = sb.appel("GET", f"/rest/v1/achats_prog?joueur=eq.{j}&statut=eq.attente&select=montant") or []
    print(f"#{r['rang']}/{r['nb']} {r['pseudo'][:3]}…: valeur {r['valeur']} / depart {r['depart']} = {float(r['pct'])*100:.2f} %"
          f" | solde {jo['solde']} | inscrit {jo['cree_le'][:16]} | positions {len(pos)} investi {sum(float(p['investi']) for p in pos):.0f}"
          f" | reserve {sum(float(a['montant']) for a in ap):.0f}")
    print(f"    1re valeur du mois {(v1[0]['h'], v1[0]['total']) if v1 else None}")
    print(f"    derniere valeur avant le 1er {(av[0]['h'], av[0]['total']) if av else None}")
    print(f"    derniere valeur {(vd[0]['h'], vd[0]['total']) if vd else None}")
    print(f"    presences {len(pres)} dernieres {sorted(str(p.get('jour') or p.get('le') or '') for p in pres)[-6:]}")
    print(f"    ordres du mois {len(od)} : achats {sum(float(o['montant']) for o in od if o['sens']!='retirer'):.0f}, ventes {sum(float(o['montant']) for o in od if o['sens']=='retirer'):.0f}")
    for ps in pos:                         # positions qui ont plus que triplé : mot, achats, cours
        t = ps["titre"]; px = sb.appel("POST", "/rest/v1/rpc/prix", {"t": t, "sans": j})
        val = float(ps["quantite"]) * float(px or 0)
        if val > 3 * float(ps["investi"] or 1):
            ach = sb.appel("GET", f"/rest/v1/ordres?joueur=eq.{j}&titre=eq.{urllib.parse.quote(t)}&select=sens,prix,montant,cree_le&order=cree_le") or []
            co = sb.appel("GET", f"/rest/v1/cours?titre=eq.{urllib.parse.quote(t)}&select=*") or [{}]
            ti = sb.appel("GET", f"/rest/v1/titres?titre=eq.{urllib.parse.quote(t)}&select=statut,sensible,auto,cree_le,expressions,plancher") or [{}]
            print(f"    >> {t} : investi {float(ps['investi']):.0f}, vaut {val:.0f} (cours {float(px):.1f})")
            print(f"       ordres {[(o['sens'], round(float(o['prix']),1), round(float(o['montant'])), o['cree_le'][:16]) for o in ach]}")
            print(f"       cours {co[0]}")
            print(f"       titre {ti[0]}")
    g = gen.get(j)
    print(f"    classement general : total {g.get('total') if g else None}, rang {g.get('rang') if g else None}")
# mots qui montent en ce moment (pour repérer les pistes) : actifs, non sensibles, ≥ 5 mentions 24 h
co, o = [], 0
while True:
    page = sb.appel("GET", f"/rest/v1/cotes?select=titre,prix,var1h,var6h,var24h,mentions24h,cat,sensible&mentions24h=gte.5&order=titre&limit=1000&offset={o}") or []
    co += page; o += 1000
    if len(page) < 1000: break
co = [c for c in co if not c.get("sensible") and c.get("var6h") is not None]
f = lambda x: f"{float(x)*100:+.0f}%" if x is not None else "?"
print("MONTENT EN 6 H")
for c in sorted(co, key=lambda c: -float(c["var6h"]))[:20]:
    print(f"  {c['titre']} [{c['cat']}] cours {float(c['prix']):.0f} | 1h {f(c['var1h'])} 6h {f(c['var6h'])} 24h {f(c['var24h'])} | {c['mentions24h']} mentions")
print("PETITS COURS QUI DÉCOLLENT (cours < 400, 6 h et 24 h en hausse)")
for c in sorted([c for c in co if float(c["prix"]) < 400 and float(c["var6h"]) > 0 and float(c["var24h"] or 0) > 0], key=lambda c: -float(c["var24h"]))[:20]:
    print(f"  {c['titre']} [{c['cat']}] cours {float(c['prix']):.0f} | 1h {f(c['var1h'])} 6h {f(c['var6h'])} 24h {f(c['var24h'])} | {c['mentions24h']} mentions")
print("Non classés (aucun ordre ce mois-ci) :", len(gen) - len(c))
print("RAPPORT-FIN")
