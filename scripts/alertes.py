#!/usr/bin/env python3
"""Après chaque mise à jour des cours : reventes automatiques, badges et notifications.

  1. exécute les reventes automatiques arrivées à leur seuil (executer_ordres_auto) ;
  2. attribue les badges qui dépendent des cours (verifier_tous_badges) ;
  3. envoie les notifications : revente automatique faite, mot détenu qui bouge de ±10 % en 1 h,
     mot validé par l'administrateur (aux joueurs qui l'avaient cherché ; aussi affiché dans le jeu) ;
  3 bis. mot suivi (★, alerte activée) qui bouge de ±10 % en 1 h ;
  4. le « brief du matin » (1/12, décision d'Eddy) : au premier passage après 8 h (heure de Paris), une notification
     par joueur abonné : évolution de son portefeuille sur 24 h et les 3 sujets qui montent.

Les clés d'envoi des notifications (VAPID) sont créées ici au premier passage et rangées dans
Supabase (table cles_push, lisible seulement par le serveur) : personne n'a à les manipuler.
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import base64
import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase                       # noqa: E402

SUJET = "https://edouardtworski.github.io/vibe-collecte/"


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def cles(sb):
    lu = sb.appel("GET", "/rest/v1/cles_push?select=publique,privee&id=eq.1")
    if lu:
        return lu[0]["publique"], lu[0]["privee"]
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    k = ec.generate_private_key(ec.SECP256R1())
    privee = b64(k.private_numbers().private_value.to_bytes(32, "big"))
    publique = b64(k.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
    sb.appel("POST", "/rest/v1/cles_push", {"id": 1, "publique": publique, "privee": privee},
             prefer="resolution=ignore-duplicates,return=minimal")
    print("Clés de notification créées.")
    lu = sb.appel("GET", "/rest/v1/cles_push?select=publique,privee&id=eq.1")
    return lu[0]["publique"], lu[0]["privee"]


def nom(t):
    return t[1:] if t.startswith("$") else t


def pct(x):
    s = f"{abs(x) * 100:.0f}".replace(".", ",")
    return ("+" if x >= 0 else "−") + s + " %"


def toutes(sb, chemin):
    """Lecture par pages de 1 000 (plafond de l'API)."""
    res, k = [], 0
    while True:
        page = sb.appel("GET", f"{chemin}&limit=1000&offset={k}") or []
        res += page
        if len(page) < 1000:
            return res
        k += 1000


def brief_du_matin(sb):
    """Messages du brief du matin, une seule fois par jour et par joueur abonné (type « brief »)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    maintenant = datetime.now(ZoneInfo("Europe/Paris"))
    if maintenant.hour != 8 and os.environ.get("BRIEF_FORCER") != "1":
        return []
    debut = maintenant.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    joueurs = sorted({a["joueur"] for a in toutes(sb, "/rest/v1/abonnements_push?select=joueur&order=joueur")})
    if not joueurs:
        return []
    deja = {n["joueur"] for n in sb.appel("GET", "/rest/v1/notifications?select=joueur&type=eq.brief&cree_le=gte."
                                          + urllib.parse.quote(debut)) or []}
    joueurs = [j for j in joueurs if j not in deja]
    if not joueurs:
        return []
    cotes = {c["titre"]: c for c in toutes(sb, "/rest/v1/cotes?select=titre,prix,var24h,mentions24h,sensible&order=titre")}
    montent = sorted((c for c in cotes.values() if not c.get("sensible") and (c.get("mentions24h") or 0) >= 5
                      and c.get("var24h") is not None), key=lambda c: -float(c["var24h"]))[:3]
    sujets = ", ".join(nom(c["titre"]) for c in montent)
    out = []
    for j in joueurs:
        pos = sb.appel("GET", f"/rest/v1/positions?select=titre,quantite&quantite=gt.0&joueur=eq.{j}") or []
        solde = (sb.appel("GET", f"/rest/v1/joueurs?select=solde&id=eq.{j}") or [{}])[0].get("solde") or 0
        maint = hier = float(solde)
        for p in pos:
            c = cotes.get(p["titre"])
            if not c or c.get("prix") is None:
                continue
            v = float(p["quantite"]) * float(c["prix"])
            maint += v
            hier += v / (1 + float(c["var24h"] or 0))
        texte = ""
        if pos and hier > 0:
            texte = f"Ton portefeuille : {pct(maint / hier - 1)} en 24 h ({int(round(maint)):,} pts). ".replace(",", " ")
        if sujets:
            texte += f"Ça monte : {sujets}."
        if texte:
            out.append((j, None, "☀️ Ton brief STRILLO", texte.strip(), "brief", "marche", "brief"))
    return out


def main():
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not cle:
        print("Supabase non configuré."); return
    sb = Supabase(url, cle)

    publique, privee = cles(sb)          # créées au premier passage : la page en a besoin pour s'abonner
    faits = sb.appel("POST", "/rest/v1/rpc/executer_ordres_auto", {}) or []
    print(f"Reventes automatiques : {len(faits)}")
    sb.appel("POST", "/rest/v1/rpc/verifier_tous_badges", {})

    messages = []          # (joueur, titre, titre_notif, texte, tag, page[, type])
    for f in faits:
        messages.append((f["joueur"], f["titre"], "⏱ Revente automatique",
                         f"{nom(f['titre'])} revendu à {pct(float(f['perf']))} : {int(round(float(f['montant']))):,} pts récupérés.".replace(",", " "),
                         "auto-" + f["titre"], "portefeuille"))
    for a in sb.appel("POST", "/rest/v1/rpc/alertes_a_envoyer", {}) or []:
        v = float(a["var1h"])
        messages.append((a["joueur"], a["titre"], ("📈 " if v > 0 else "📉 ") + nom(a["titre"]),
                         f"{pct(v)} en 1 h. Tu en détiens : à toi de jouer.", "var-" + a["titre"], "portefeuille"))
    try:                                   # mots suivis avec alerte (suivis.sql, 1/12)
        for a in sb.appel("POST", "/rest/v1/rpc/alertes_suivis", {}) or []:
            v = float(a["var1h"])
            messages.append((a["joueur"], a["titre"], ("📈 " if v > 0 else "📉 ") + "★ " + nom(a["titre"]),
                             f"{pct(v)} en 1 h sur un mot que tu suis.", "var-" + a["titre"], "titre"))
    except Exception as e:
        print("Alertes des mots suivis en échec :", e)
    for a in sb.appel("POST", "/rest/v1/rpc/attente_a_signaler", {}) or []:
        messages.append((a["joueur"], a["titre"], "🛡 Mot à valider : " + nom(a["titre"]),
                         a.get("motif") or "Un joueur a cherché un mot à vérifier.", "attente-" + a["titre"], "admin"))
    for a in sb.appel("POST", "/rest/v1/rpc/mots_valides_a_annoncer", {}) or []:
        messages.append((a["joueur"], a["titre"], "✅ " + nom(a["titre"]) + " est jouable",
                         f"Le mot que tu as cherché a été validé : tu peux maintenant investir sur {nom(a['titre'])}.",
                         "valide-" + a["titre"], "marche", "valide"))
    try:
        messages += brief_du_matin(sb)
    except Exception as e:                 # le brief ne doit jamais empêcher les autres notifications
        print("Brief du matin en échec :", e)
    if not messages:
        print("Aucune notification à envoyer."); return

    from pywebpush import webpush, WebPushException
    envoyees = 0
    for joueur, titre, t, texte, tag, page, *typ in messages:
        ligne = {"joueur": joueur, "titre": titre, "texte": texte}
        if typ:
            ligne["type"] = typ[0]
        sb.appel("POST", "/rest/v1/notifications", ligne, prefer="return=minimal")
        abos = sb.appel("GET", "/rest/v1/abonnements_push?select=endpoint,p256dh,auth&joueur=eq." + joueur) or []
        for ab in abos:
            try:
                webpush({"endpoint": ab["endpoint"], "keys": {"p256dh": ab["p256dh"], "auth": ab["auth"]}},
                        json.dumps({"titre": t, "texte": texte, "tag": tag,
                                    "url": "jouer.html?src=notif#" + page}, ensure_ascii=False),
                        vapid_private_key=privee, vapid_claims={"sub": SUJET}, ttl=3600)
                envoyees += 1
            except WebPushException as e:
                code = getattr(e.response, "status_code", None)
                if code in (404, 410):            # abonnement expiré : on l'oublie
                    sb.appel("DELETE", "/rest/v1/abonnements_push?endpoint=eq." + urllib.parse.quote(ab["endpoint"], safe=""),
                             prefer="return=minimal")
                print(f"  envoi refusé ({code})")
    print(f"Notifications : {len(messages)} alertes, {envoyees} envois")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                 # ne jamais bloquer la collecte
        print(f"Alertes en échec : {e}", file=sys.stderr)
