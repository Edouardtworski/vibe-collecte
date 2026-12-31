#!/usr/bin/env python3
"""Après chaque mise à jour des cours : reventes automatiques, badges et notifications.

  1. exécute les reventes automatiques arrivées à leur seuil (executer_ordres_auto) ;
  2. attribue les badges qui dépendent des cours (verifier_tous_badges) ;
  3. envoie les notifications : revente automatique faite, mot détenu qui bouge de ±10 % en 1 h,
     mot validé par l'administrateur (aux joueurs qui l'avaient cherché ; aussi affiché dans le jeu) ;
  3 bis. mot suivi (★, alerte activée) qui bouge de ±10 % en 1 h ;
  4. la revue de presse (revue.py, 1/12, décision d'Eddy) : une notification par édition (7 h et 18 h 30, heure de Paris)
     et par joueur abonné ; celle du matin donne aussi l'évolution du portefeuille sur 24 h (ancien « brief » de 8 h).

Les clés d'envoi des notifications (VAPID) sont créées ici au premier passage et rangées dans
Supabase (table cles_push, lisible seulement par le serveur) : personne n'a à les manipuler.
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import base64
import json
import os
import re
import sys
import urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase                       # noqa: E402

SUJET = "https://edouardtworski.github.io"   # sans chemin : py_vapid 1.9 refuse une adresse avec un chemin (1/12)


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


def monnaie(x):
    """Textes des notifications : « 250 pts » → « 250 Ⓢ », « points » → « strilli » (décision d'Eddy du 4/12 au soir)."""
    if not x:
        return x
    x = re.sub(r"(\d) pts\b", r"\1 Ⓢ", str(x))
    return re.sub(r"\bpoints\b", "strilli", x)


def revue_du_jour(sb):
    """Notification de la revue de presse (revue.py) : édition du matin (7 h, avec l'évolution du portefeuille,
    remplace le brief de 8 h) et du soir (18 h 30). Une fois par édition et par joueur abonné (type « revue »)."""
    from datetime import datetime, timedelta, timezone
    r = sb.appel("GET", "/rest/v1/revues?select=cle,cree_le,donnees&order=cree_le.desc&limit=1") or []
    if not r:
        return []
    cree = datetime.fromisoformat(r[0]["cree_le"].replace("Z", "+00:00"))
    if datetime.now(timezone.utc) - cree > timedelta(hours=3):
        return []
    d = r[0]["donnees"]
    joueurs = sorted({a["joueur"] for a in toutes(sb, "/rest/v1/abonnements_push?select=joueur&order=joueur")})
    deja = {n["joueur"] for n in sb.appel("GET", "/rest/v1/notifications?select=joueur&type=eq.revue&cree_le=gte."
                                          + urllib.parse.quote(r[0]["cree_le"])) or []}
    joueurs = [j for j in joueurs if j not in deja]
    if not joueurs:
        return []
    noms = [nom(s["titre"]) for s in d.get("essentiel") or []]
    if not noms:
        noms = [nom(s["titre"]) for rb in d.get("rubriques") or [] for s in rb["sujets"]][:3]
    sujets = (", ".join(noms) + "… l'actu en 1 minute.") if noms else "L'actu en 1 minute."
    matin = d.get("edition") == "matin"
    titre_n = "📰 La revue du " + ("matin" if matin else "soir")
    cotes = {}
    if matin:
        cotes = {c["titre"]: c for c in toutes(sb, "/rest/v1/cotes?select=titre,prix,var24h&order=titre")}
    out = []
    for j in joueurs:
        texte = sujets
        if matin:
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
            if pos and hier > 0:
                texte += f" Ton portefeuille : {pct(maint / hier - 1)} en 24 h."
        out.append((j, None, titre_n, texte, "revue", "revue", "revue"))
    return out


# 24/12 (compteurs réparés, supabase/compteurs.sql) : l'alerte ne part que pour une vraie personne (écran touché)
# et dit d'où elle vient, sur quel appareil et jusqu'où elle est allée.
APPAREILS = {"iphone": "iPhone", "android": "Android", "tablette": "tablette", "ordi": "ordinateur"}
VENU = {"insta": "venu d'Instagram", "facebook": "venu de Facebook", "tiktok": "venu de TikTok", "x": "venu de X",
        "whatsapp": "venu de WhatsApp", "linkedin": "venu de LinkedIn", "bluesky": "venu de Bluesky", "threads": "venu de Threads",
        "snapchat": "venu de Snapchat", "google": "venu de Google", "bing": "venu de Bing", "moteur": "venu d'un moteur de recherche",
        "ligue": "venu par une invitation de ligue", "invitation": "venu par un défi GeoKiosk", "partage": "venu par un lien partagé", "autre": "venu d'un autre site"}


# 26/12 (premier écran jouable) : l'écran le plus loin atteint n'est plus un écran de la présentation mais une étape du choix
ETAPES_VISITE = {1: "a vu les trois mots", 2: "a choisi un mot", 3: "a regardé combien investir", 4: "a validé son montant"}
ETAPES_LIGUE = {1: "a vu l'invitation de ligue", 4: "a touché « Rejoindre la ligue »"}


def decrire_visiteur(x):
    """« iPhone, venu d'Instagram, a choisi un mot » ou « …, a vu le formulaire d'inscription » (ce qui est connu seulement)."""
    m = [APPAREILS.get(x.get("appareil") or ""), VENU.get(x.get("source") or "")]
    if x.get("envoi"):
        m.append("a envoyé le formulaire d'inscription" + (" (refusé)" if x.get("erreur") else ""))
    elif x.get("google"):
        m.append("a touché « Continuer avec Google »")
    elif x.get("form"):
        m.append("a vu le formulaire d'inscription")
    else:
        e = max(1, min(x.get("ecran") or 1, 4))
        m.append((ETAPES_LIGUE if x.get("source") == "ligue" else {}).get(e) or ETAPES_VISITE[e])
    return ", ".join(t for t in m if t)


def arrivees(sb):
    """Prévient les admins : un visiteur sans compte est arrivé sur le premier écran ; un nouveau joueur s'est inscrit."""
    r = sb.appel("POST", "/rest/v1/rpc/arrivees_a_signaler", {}) or {}
    admins, sortie = r.get("admins") or [], []
    def heure(t):
        return datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Paris")).strftime("%H:%M")
    v = r.get("visites") or []
    if v:
        if len(v) == 1:
            texte = f"Un visiteur est arrivé à {heure(v[0]['vu_le'])} : {decrire_visiteur(v[0])}. Pas inscrit pour l'instant."
        else:
            texte = (f"{len(v)} visiteurs sont arrivés, sans s'inscrire pour l'instant : "
                     + " ; ".join(decrire_visiteur(x) for x in v[:6]) + ".")
        for a in admins:
            sortie.append((a, None, "👀 Nouveau visiteur", texte[:300], "visite-" + v[-1]["vu_le"], "admin", "_deja"))
    for j in r.get("inscrits") or []:
        if j.get("vu_le"):
            m = max(0, round((datetime.fromisoformat(j["cree_le"].replace("Z", "+00:00"))
                              - datetime.fromisoformat(j["vu_le"].replace("Z", "+00:00"))).total_seconds() / 60))
            quand = f"inscrit {m} min après son arrivée" if m < 120 else "revenu s'inscrire après une première visite"
        else:
            quand = "inscrit sans passer par le premier écran (formulaire direct)"
        for a in admins:
            sortie.append((a, None, "🎉 Nouveau joueur : " + j["pseudo"], quand.capitalize() + ".", "inscrit-" + j["pseudo"], "admin", "_deja"))
    return sortie


def premiers_pas(sb):
    """Premier pas (2/12, décision d'Eddy) : au nouveau joueur abonné aux notifications, à la première mise à jour des
    cours qui suit son tout premier ordre (passé il y a moins de 3 h), une seule fois (type « premier »)."""
    from datetime import datetime, timedelta, timezone
    depuis = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
    recents = {o["joueur"] for o in sb.appel("GET", "/rest/v1/ordres?select=joueur&cree_le=gte." + urllib.parse.quote(depuis)) or []}
    if not recents:
        return []
    abonnes = {a["joueur"] for a in toutes(sb, "/rest/v1/abonnements_push?select=joueur&order=joueur")}
    out = []
    for j in sorted(recents & abonnes):
        premier = sb.appel("GET", f"/rest/v1/ordres?select=cree_le&joueur=eq.{j}&order=cree_le&limit=1") or []
        if not premier or premier[0]["cree_le"] < depuis:
            continue                                   # pas un nouveau joueur
        if sb.appel("GET", f"/rest/v1/notifications?select=id&type=eq.premier&joueur=eq.{j}&limit=1"):
            continue
        pos = sb.appel("GET", f"/rest/v1/positions?select=titre,quantite,investi&quantite=gt.0&joueur=eq.{j}") or []
        g = 0.0
        for p in pos:
            c = sb.appel("GET", "/rest/v1/cotes?select=prix&titre=eq." + urllib.parse.quote(p["titre"])) or []
            if c and c[0].get("prix") is not None:
                g += float(p["quantite"]) * float(c[0]["prix"]) - float(p["investi"] or 0)
        n = int(round(abs(g)))
        texte = ("La première mise à jour est passée : viens voir tes mots." if n < 1 else
                 f"Tes mots ont bougé : {'+' if g >= 0 else '−'}{n:,} pts ! Touche pour voir.".replace(",", " "))
        out.append((j, None, "📈 Tes premiers mots ont bougé" if g >= 0 else "📉 Tes premiers mots ont bougé",
                    texte, "premier", "marche", "premier"))
    return out


def remise_a_zero(sb):
    """Dernier soir d'une saison (31/12, décision d'Eddy « B ») : de 6 h à 2 h avant la fin (18 h - 22 h), une notification
    par joueur abonné (type « remise »), si la saison suivante repart à 10 000."""
    from datetime import timedelta, timezone
    now = datetime.now(timezone.utc)
    s = sb.appel("GET", "/rest/v1/saisons?select=id,fin,mode&cloturee=is.false&order=debut&limit=2") or []
    if len(s) < 2 or s[1]["mode"] != "remise":
        return []
    reste = datetime.fromisoformat(s[0]["fin"].replace("Z", "+00:00")) - now
    if not timedelta(hours=2) <= reste <= timedelta(hours=6):
        return []
    depuis = urllib.parse.quote((now - timedelta(days=2)).isoformat())
    deja = {n["joueur"] for n in sb.appel("GET", f"/rest/v1/notifications?select=joueur&type=eq.remise&cree_le=gte.{depuis}") or []}
    joueurs = sorted({a["joueur"] for a in toutes(sb, "/rest/v1/abonnements_push?select=joueur&order=joueur")} - deja)
    return [(j, None, "🏁 Nouvelle saison ce soir à minuit",
             "Tout le monde repart à 10 000 Ⓢ. Il te reste quelques heures pour finir le mois au mieux.",
             "remise", "ligue", "remise") for j in joueurs]


def main():
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not cle:
        print("Supabase non configuré."); return
    sb = Supabase(url, cle)

    publique, privee = cles(sb)          # créées au premier passage : la page en a besoin pour s'abonner
    faits = sb.appel("POST", "/rest/v1/rpc/executer_ordres_auto", {}) or []
    print(f"Reventes automatiques : {len(faits)}")
    try:                                   # achats programmés (achats.sql, 2/12)
        achats = sb.appel("POST", "/rest/v1/rpc/executer_achats_prog", {}) or []
    except Exception as e:
        achats = []; print("Achats programmés en échec :", e)
    print(f"Achats programmés : {len(achats)}")
    sb.appel("POST", "/rest/v1/rpc/verifier_tous_badges", {})

    messages = []          # (joueur, titre, titre_notif, texte, tag, page[, type])
    for f in faits:
        messages.append((f["joueur"], f["titre"], "⏱ Revente programmée faite" if f.get("mode") == "date" else "⏱ Revente automatique",
                         f"{nom(f['titre'])} revendu à {pct(float(f['perf']))} : {int(round(float(f['montant']))):,} pts récupérés.".replace(",", " "),
                         "auto-" + f["titre"], "portefeuille"))
    for a in achats:
        n, m = nom(a["titre"]), f"{int(round(float(a['montant']))):,}".replace(",", " ")
        if a["etat"] == "fait":
            texte = f"{n} : {m} pts investis au cours de {int(round(float(a.get('prix') or 0))):,}.".replace(",", " ")
            messages.append((a["joueur"], a["titre"], "⏱ Achat programmé fait", texte, "achat-" + a["titre"], "portefeuille"))
        elif a["etat"] == "echec":
            messages.append((a["joueur"], a["titre"], "⏱ Achat programmé non passé", f"{n} : {a.get('note') or 'impossible'}.",
                             "achat-" + a["titre"], "portefeuille"))
        else:
            messages.append((a["joueur"], a["titre"], "⏱ Achat programmé expiré",
                             f"{n} : la condition n'a pas été remplie, tes {m} pts sont de nouveau disponibles.",
                             "achat-" + a["titre"], "portefeuille"))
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
    try:                                   # mots retirés par l'administrateur (retrait.sql, 3/12) : message déjà écrit en base
        retraits = sb.appel("GET", "/rest/v1/notifications?select=id,joueur,titre,texte&type=eq.retire") or []
        for n in retraits:
            messages.append((n["joueur"], n["titre"], "ℹ️ " + nom(n["titre"]) + " retiré du jeu", n["texte"],
                             "retire-" + n["titre"], "portefeuille", "_deja"))
        if retraits:
            sb.appel("PATCH", "/rest/v1/notifications?type=eq.retire&id=in.(" + ",".join(str(n["id"]) for n in retraits) + ")",
                     {"type": "retire_envoye"}, prefer="return=minimal")
    except Exception as e:
        print("Retraits en échec :", e)
    try:                                   # ligues entre amis (ligues.sql, 4/12) : récap du lundi 8 h, puis messages écrits en base
        paris = datetime.now(ZoneInfo("Europe/Paris"))
        if paris.weekday() == 0 and paris.hour >= 8:
            print(f"Récaps de ligue : {sb.appel('POST', '/rest/v1/rpc/recap_ligues', {})}")
        try:                               # durée des ligues (ligues3.sql, 4/12 au soir) : départs, rappel 2 h avant, clôtures
            print(f"Ligues finies : {sb.appel('POST', '/rest/v1/rpc/cloturer_ligues_finies', {})}")
        except Exception as e:
            print("Clôture des ligues en échec :", e)
        try:                               # reventes auto et achats programmés des ligues (ligues_auto.sql, 5/12)
            print(f"Ordres programmés des ligues : {sb.appel('POST', '/rest/v1/rpc/executer_ligues_auto', {})}")
        except Exception as e:
            print("Ordres programmés des ligues en échec :", e)
        TITRES_LG = {"lg_carte": "🎯 Bonus joué contre toi", "lg_arrivee": "👋 Nouveau dans ta ligue",
                     "lg_mois": "🏆 Résultat du mois", "lg_recap": "📋 Récap de la semaine",
                     "lg_debut": "🏁 C'est parti", "lg_rappel": "⏰ Plus que 2 h", "lg_fin": "🏆 Ligue terminée",
                     "lg_relance": "🔁 Ta ligue repart", "lg_auto": "⏱ Ordre programmé",
                     "lg_mention": "💬 On te parle", "lg_chat": "💬 Nouveau message"}   # ligue_mentions.sql (11/12)
        lg = sb.appel("GET", "/rest/v1/notifications?select=id,joueur,titre,texte,type&type=in.(" + ",".join(TITRES_LG) + ")&limit=500") or []
        for n in lg:
            messages.append((n["joueur"], n["titre"], TITRES_LG[n["type"]] + " · " + (n["titre"] or ""), n["texte"],
                             n["type"] + "-" + str(n["id"]), "ligue", "_deja"))
        if lg:
            sb.appel("PATCH", "/rest/v1/notifications?id=in.(" + ",".join(str(n["id"]) for n in lg) + ")",
                     {"type": "lg_envoye"}, prefer="return=minimal")
    except Exception as e:
        print("Ligues en échec :", e)
    try:                                   # GeoKiosk : défi reçu, duel en différé terminé (geokiosk.sql, 6/12) : message écrit en base
        geo = sb.appel("GET", "/rest/v1/notifications?select=id,joueur,titre,texte&type=eq.geo&limit=200") or []
        for n in geo:
            messages.append((n["joueur"], n["titre"], "🌍 GeoKiosk", n["texte"], "geo-" + str(n["id"]), "geo", "_deja"))
        if geo:
            sb.appel("PATCH", "/rest/v1/notifications?id=in.(" + ",".join(str(n["id"]) for n in geo) + ")",
                     {"type": "geo_envoye"}, prefer="return=minimal")
    except Exception as e:
        print("GeoKiosk en échec :", e)
    try:                                   # échanges joueur ↔ équipe (support.sql, 10/12) : réponse de l'admin → joueur ; message d'un joueur → admins
        rep = sb.appel("GET", "/rest/v1/notifications?select=id,joueur,titre,texte&type=eq.support&limit=200") or []
        for n in rep:
            messages.append((n["joueur"], None, "💬 Réponse de l'équipe STRILLO", n["texte"], "support-" + str(n["id"]), "compte", "_deja"))
        if rep:
            sb.appel("PATCH", "/rest/v1/notifications?id=in.(" + ",".join(str(n["id"]) for n in rep) + ")",
                     {"type": "support_envoye"}, prefer="return=minimal")
        nouveaux = sb.appel("POST", "/rest/v1/rpc/messages_a_signaler", {}) or []
        if nouveaux:
            admins = sb.appel("GET", "/rest/v1/joueurs?select=id&admin=is.true") or []
            texte = (f"{nouveaux[0]['pseudo']} : {nouveaux[0]['texte'][:140]}" if len(nouveaux) == 1
                     else f"{len(nouveaux)} messages, dont {nouveaux[-1]['pseudo']} : {nouveaux[-1]['texte'][:100]}")
            for a in admins:
                messages.append((a["id"], None, "💬 Message d'un joueur", texte, "support-admin", "admin", "_deja"))
    except Exception as e:
        print("Échanges avec les joueurs en échec :", e)
    try:                                   # admin : visiteurs de la présentation et nouveaux inscrits (visiteurs.sql, 7/12)
        messages += arrivees(sb)
    except Exception as e:
        print("Arrivées en échec :", e)
    try:
        messages += premiers_pas(sb)
    except Exception as e:
        print("Premier pas en échec :", e)
    try:
        messages += revue_du_jour(sb)
    except Exception as e:                 # la revue ne doit jamais empêcher les autres notifications
        print("Revue de presse en échec :", e)
    try:
        messages += remise_a_zero(sb)
    except Exception as e:
        print("Annonce de la remise à zéro en échec :", e)
    if not messages:
        print("Aucune notification à envoyer."); return

    from pywebpush import webpush, WebPushException
    envoyees = 0
    for joueur, titre, t, texte, tag, page, *typ in messages:
        t, texte = monnaie(t), monnaie(texte)   # 4/12 au soir : la monnaie du jeu = les strilli (Ⓢ)
        ligne = {"joueur": joueur, "titre": titre, "texte": texte}
        if typ:
            ligne["type"] = typ[0]
        if ligne.get("type") != "_deja":   # « _deja » : la ligne existe déjà en base (retrait d'un mot)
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
            except Exception as e:               # une erreur d'envoi ne doit pas bloquer les autres (1/12)
                print(f"  envoi en échec : {str(e)[:120]}")
    print(f"Notifications : {len(messages)} alertes, {envoyees} envois")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                 # ne jamais bloquer la collecte
        print(f"Alertes en échec : {e}", file=sys.stderr)
