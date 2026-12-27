#!/usr/bin/env python3
"""Santé de la collecte : vérifie que GDELT et la veille RSS arrivent bien, et prévient l'administrateur.

Lancé après chaque passage de collecte (collecte.yml) et, à part, toutes les 30 minutes par GitHub
(veille-sante.yml), pour alerter même si la collecte elle-même s'est arrêtée.
Une alerte identique n'est pas répétée avant 3 heures. Elle part en notification sur le téléphone de
l'administrateur (s'il les a activées), en bandeau dans le jeu, et reste visible dans l'écran Admin.
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase                       # noqa: E402

SUJET = "https://edouardtworski.github.io"   # sans chemin : py_vapid 1.9 refuse une adresse avec un chemin (1/12)


def age_min(sb, chemin, champ):
    r = sb.appel("GET", chemin) or []
    if not r or not r[0].get(champ):
        return None
    t = datetime.fromisoformat(r[0][champ].replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - t).total_seconds() / 60


def age_min_val(le):
    t = datetime.fromisoformat(le.replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - t).total_seconds() / 60


def main():
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not cle:
        print("Supabase non configuré."); return
    sb = Supabase(url, cle)
    alertes = []          # (clé, niveau, texte)

    a = age_min(sb, "/rest/v1/presse_lots?select=lot&order=lot.desc&limit=1", "lot")
    if a is not None and a > 60:
        alertes.append(("gdelt-retard", "critique", f"GDELT : aucun nouvel article depuis {a / 60:.1f} h. Les cours ne bougent plus."))
    try:                                  # 4/12 : GDELT muet, cours tenus par la seule veille RSS (presse.py)
        g = (sb.appel("GET", "/rest/v1/sante?select=donnees&source=eq.gdelt&order=le.desc&limit=1") or [{}])[0].get("donnees") or {}
        if (g.get("gdelt_age_min") or 0) > 60:
            alertes.append(("gdelt-muet", "attention", f"GDELT ne publie plus depuis {g['gdelt_age_min'] / 60:.1f} h : les cours avancent "
                                                       "avec la seule veille RSS (secours). GDELT sera rattrapé à son retour."))
    except Exception as e:
        print("état GDELT illisible :", e)
    p = age_min(sb, "/rest/v1/sante?select=le&source=eq.gdelt&order=le.desc&limit=1", "le")
    if p is not None and p > 40:
        alertes.append(("collecte-arretee", "critique", f"La collecte ne tourne plus depuis {round(p)} min (cron-job.org ou GitHub)."))
    lots3h = sb.appel("GET", "/rest/v1/presse_lots?select=lot&volume=gt.0&lot=gt."
                      + datetime.fromtimestamp(datetime.now(timezone.utc).timestamp() - 3 * 3600, timezone.utc).isoformat().replace("+", "%2B")) or []
    if len(lots3h) < 7:
        alertes.append(("gdelt-trous", "attention", f"GDELT : seulement {len(lots3h)} quarts d'heure reçus sur les 3 dernières heures (10 attendus)."))
    r = age_min(sb, "/rest/v1/sante?select=le&source=eq.rss&order=le.desc&limit=1", "le")
    if r is not None and r > 40:
        alertes.append(("rss-arrete", "attention", f"Veille RSS arrêtée depuis {round(r)} min."))
    # 3/12 (décision d'Eddy) : les pannes passagères (un relevé raté, revenu 5 min après) ne comptent plus ;
    # alerte seulement pour un média en panne dans TOUS les relevés de la dernière heure (un relevé toutes les 15 min)
    depuis = datetime.fromtimestamp(datetime.now(timezone.utc).timestamp() - 75 * 60, timezone.utc).isoformat().replace("+", "%2B")
    rel = sb.appel("GET", f"/rest/v1/sante?select=le,donnees&source=eq.rss&le=gt.{depuis}&order=le.asc") or []
    rel = [x for x in rel if "pannes" in (x.get("donnees") or {})]
    if len(rel) >= 4 and age_min_val(rel[0]["le"]) >= 55:
        durables = set(rel[0]["donnees"]["pannes"] or [])
        for x in rel[1:]:
            durables &= set(x["donnees"]["pannes"] or [])
        secours = set(rel[0]["donnees"].get("secours") or [])          # 4/12 : Google Actualités remplacé par Bing
        for x in rel[1:]:
            secours &= set(x["donnees"].get("secours") or [])
        if secours:
            l = sorted(secours)
            alertes.append(("rss-secours", "attention", f"Google Actualités ne répond plus depuis plus d'une heure pour {len(l)} média(s) "
                                                        f"({', '.join(l[:6])}{'…' if len(l) > 6 else ''}) : secours Bing en place, articles "
                                                        "en retard de quelques heures."))
        if durables:
            l = sorted(durables)
            alertes.append(("rss-pannes", "attention", f"Veille RSS : {len(l)} média(s) en panne depuis plus d'une heure ({', '.join(l[:6])}{'…' if len(l) > 6 else ''})."))

    try:                                    # 27/12 : veille internationale allumée → prévenir si elle se tait
        import urllib.request
        with urllib.request.urlopen("https://github.com/Edouardtworski/vibe-collecte/releases/download/sonnette/sonnette.json", timeout=20) as f:
            s = json.load(f)
        m = age_min_val(s["maj"])
        print(f"Veille internationale : dernier relevé il y a {round(m)} min")
        if s.get("actif") and m > 90:
            alertes.append(("sonnette-muette", "attention", f"Veille internationale arrêtée depuis {m / 60:.1f} h (les cours ne sont pas touchés)."))
    except Exception as e:
        print("veille internationale illisible :", str(e)[:100])

    try:                                    # offre gratuite Supabase : 500 Mo (alerte à 400 Mo, décision du 1/12)
        taille = sb.appel("POST", "/rest/v1/rpc/taille_base", {})
        if taille and int(taille) > 400 * 1024 * 1024:
            alertes.append(("base-pleine", "attention", f"Base de données : {int(taille) / 1024 / 1024:.0f} Mo sur 500 Mo (offre gratuite)."))
    except Exception as e:
        print("taille de la base illisible :", e)

    # 4/12 (cas HANDBALL) : vitesse d'une recherche rare dans la presse (normal < 0,5 s ; le délai de l'API est de 8 s)
    import time
    t0 = time.time()
    try:
        sb.appel("GET", "/rest/v1/presse?select=id&texte=like.*%20zqxwvy%20*&limit=1", essais=1)
        lente = time.time() - t0
    except Exception:
        lente = time.time() - t0
    print(f"Recherche test : {lente:.1f} s")
    if lente > 3:
        alertes.append(("base-lente", "attention", f"La base répond lentement : une recherche dans la presse a pris {lente:.0f} s "
                                                   "(normal : moins d'une seconde). Coter un mot peut échouer."))
    # 4/12 : une ligne « base » par jour (taille, grosses tables, ménage) et prévision de la place restante
    try:
        hier = datetime.fromtimestamp(datetime.now(timezone.utc).timestamp() - 20 * 3600, timezone.utc).isoformat().replace("+", "%2B")
        if not sb.appel("GET", f"/rest/v1/sante?select=id&source=eq.base&le=gt.{hier}&limit=1"):
            etat = sb.appel("POST", "/rest/v1/rpc/etat_base", {}) or {}
            taille = int(etat.get("taille") or 0)
            # 7/12 : croissance = médiane des croissances jour après jour (14 jours), pour qu'un gros ajout ponctuel
            # (ex. courbes Google du 6/12, +65 Mo d'un coup) ne fasse pas croire que la base sera pleine demain
            vieux = sb.appel("GET", "/rest/v1/sante?select=le,donnees&source=eq.base&order=le.asc&limit=20") or []
            points = [(age_min_val(v["le"]) / 1440, int(v["donnees"].get("taille") or 0)) for v in vieux if (v["donnees"] or {}).get("taille")]
            points.append((0.0, taille))
            rythmes = sorted((b[1] - a[1]) / (a[0] - b[0]) for a, b in zip(points, points[1:]) if a[0] - b[0] >= 0.5)
            par_jour = jours = None
            if rythmes:
                par_jour = rythmes[len(rythmes) // 2] if len(rythmes) % 2 else (rythmes[len(rythmes) // 2 - 1] + rythmes[len(rythmes) // 2]) / 2
                if par_jour > 0:
                    jours = round((450 * 1024 * 1024 - taille) / par_jour)
            d = {"taille": taille, "tables": etat.get("tables"), "lente": round(lente, 2), "par_jour": par_jour, "jours": jours}
            sb.appel("POST", "/rest/v1/sante", {"source": "base", "donnees": d}, prefer="return=minimal")
            print(f"Base : {taille / 1048576:.0f} Mo, {('+%.1f Mo/jour' % (par_jour / 1048576)) if par_jour else 'croissance inconnue'}, "
                  f"{('pleine dans ~%d jours' % jours) if jours else ''}")
            if jours is not None and jours < 30:
                alertes.append(("base-croissance", "attention", f"Base : {taille / 1048576:.0f} Mo ; au rythme actuel elle atteindra "
                                                                f"450 Mo (offre gratuite 500 Mo) dans environ {jours} jours."))
            for t in etat.get("tables") or []:
                if t["nom"] == "presse" and (t.get("perimees") or 0) > 60000:
                    alertes.append(("presse-menage", "attention", f"Table presse : {t['perimees']} lignes périmées, ménage automatique "
                                                                  "en retard (la base risque de ralentir)."))
    except Exception as e:
        print("état de la base illisible :", e)

    envoyer_alertes(sb, alertes)


def envoyer_alertes(sb, alertes):
    """Envoie aux admins les alertes (cle, niveau, texte) pas déjà envoyées depuis 3 h (aussi utilisé par robot_matin.py)."""
    # pas deux fois la même alerte en 3 h
    recentes = sb.appel("GET", "/rest/v1/sante?select=donnees&source=eq.alerte&le=gt."
                        + datetime.fromtimestamp(datetime.now(timezone.utc).timestamp() - 3 * 3600, timezone.utc).isoformat().replace("+", "%2B")) or []
    deja = {x["donnees"].get("cle") for x in recentes}
    nouvelles = [x for x in alertes if x[0] not in deja]
    print(f"Santé : {len(alertes)} problème(s), {len(nouvelles)} nouvelle(s) alerte(s)")
    if not nouvelles:
        return
    admins = [j["id"] for j in sb.appel("GET", "/rest/v1/joueurs?select=id&admin=eq.true") or []]
    cles = sb.appel("GET", "/rest/v1/cles_push?select=privee&id=eq.1") or []
    for cle_a, niveau, texte in nouvelles:
        print("  " + texte)
        sb.appel("POST", "/rest/v1/sante", {"source": "alerte", "donnees": {"cle": cle_a, "niveau": niveau, "texte": texte}},
                 prefer="return=minimal")
        for j in admins:
            sb.appel("POST", "/rest/v1/notifications", {"joueur": j, "titre": None, "texte": texte, "type": "sante"},
                     prefer="return=minimal")
            if not cles:
                continue
            try:
                from pywebpush import webpush
            except ImportError:
                continue
            for ab in sb.appel("GET", "/rest/v1/abonnements_push?select=endpoint,p256dh,auth&joueur=eq." + j) or []:
                try:
                    webpush({"endpoint": ab["endpoint"], "keys": {"p256dh": ab["p256dh"], "auth": ab["auth"]}},
                            json.dumps({"titre": ("🔴 " if niveau == "critique" else "🟠 ") + "STRILLO · collecte",
                                        "texte": texte, "tag": "sante-" + cle_a, "url": "jouer.html?src=notif#admin"},
                                       ensure_ascii=False),
                            vapid_private_key=cles[0]["privee"], vapid_claims={"sub": SUJET}, ttl=3600)
                except Exception as e:
                    print(f"  envoi refusé : {str(e)[:80]}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Santé en échec : {e}", file=sys.stderr)
