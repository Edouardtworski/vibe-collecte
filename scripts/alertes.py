#!/usr/bin/env python3
"""Après chaque mise à jour des cours : reventes automatiques, badges et notifications.

  1. exécute les reventes automatiques arrivées à leur seuil (executer_ordres_auto) ;
  2. attribue les badges qui dépendent des cours (verifier_tous_badges) ;
  3. envoie les notifications : revente automatique faite, mot détenu qui bouge de ±10 % en 1 h,
     mot validé par l'administrateur (aux joueurs qui l'avaient cherché ; aussi affiché dans le jeu).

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
    for a in sb.appel("POST", "/rest/v1/rpc/attente_a_signaler", {}) or []:
        messages.append((a["joueur"], a["titre"], "🛡 Mot à valider : " + nom(a["titre"]),
                         a.get("motif") or "Un joueur a cherché un mot à vérifier.", "attente-" + a["titre"], "admin"))
    for a in sb.appel("POST", "/rest/v1/rpc/mots_valides_a_annoncer", {}) or []:
        messages.append((a["joueur"], a["titre"], "✅ " + nom(a["titre"]) + " est jouable",
                         f"Le mot que tu as cherché a été validé : tu peux maintenant investir sur {nom(a['titre'])}.",
                         "valide-" + a["titre"], "marche", "valide"))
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
