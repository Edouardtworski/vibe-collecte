#!/usr/bin/env python3
"""Étude d'acquisition (24/12/2026, demande d'Eddy : « pas de nouveaux joueurs malgré Instagram, analyse complète »).

Lecture seule, petites tables : de la visite à l'inscription puis au jeu.
  - visites par jour et par source (table visites, depuis le 13/12), part des visiteurs jamais connectés ;
  - présentation : écran le plus loin atteint (table visiteurs), inscriptions ;
  - inscrits : premier ordre, jours de présence, retour, ligue, notifications ;
  - activité des joueurs par jour, temps passé, ligues, partages.
Journal public : aucun e-mail, pseudos réduits à 2 lettres, identifiants de téléphone jamais écrits.

  etude_acquisition.py [jours]      (30 par défaut pour les joueurs ; les visites existent depuis le 13/12)
Secrets : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import json
import os
import statistics
import sys
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase                       # noqa: E402

PARIS = ZoneInfo("Europe/Paris")


def d(x):
    return datetime.fromisoformat(x.replace("Z", "+00:00")).astimezone(PARIS)


def tout(sb, table, select, filtre="", cle="id"):
    """Toutes les lignes d'une petite table, par pages de 1 000 (clé croissante)."""
    out, dernier = [], None
    while True:
        suite = f"&{cle}=gt.{urllib.parse.quote(str(dernier))}" if dernier is not None else ""
        page = sb.appel("GET", f"/rest/v1/{table}?select={select}{filtre}{suite}&order={cle}&limit=1000") or []
        out += page
        if len(page) < 1000:
            return out
        dernier = page[-1][cle]


def pct(a, b):
    return f"{round(100 * a / b)} %" if b else "—"


def lire_auth(chemin):
    """Réglages et comptes de la connexion (Auth). Les e-mails ne sont jamais écrits dans le journal."""
    url, cle = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"]
    req = urllib.request.Request(url + chemin, headers={"apikey": cle, "Authorization": "Bearer " + cle})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    jours = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
    maintenant = datetime.now(timezone.utc)
    depuis = urllib.parse.quote((maintenant - timedelta(days=jours)).isoformat())

    visites = tout(sb, "visites", "id,le,visiteur,source,page,connecte")
    # 24/12 (compteurs réparés, compteurs.sql) : « a touché l'écran », appareil, appli, étapes de l'inscription ;
    # une ligne à l'écran 0 = arrivée sans présentation (elle n'est pas une ouverture de présentation)
    try:
        tous_visiteurs = tout(sb, "visiteurs", "id,vu_le,ecran,inscrit,inscrit_le,touche,appareil,appli,etapes")
    except Exception:
        tous_visiteurs = tout(sb, "visiteurs", "id,vu_le,ecran,inscrit,inscrit_le")
    visiteurs = [v for v in tous_visiteurs if (v.get("ecran") or 0) >= 1]
    joueurs = sb.appel("GET", "/rest/v1/joueurs?select=id,pseudo,cree_le,admin&order=cree_le&limit=1000") or []
    ordres = tout(sb, "ordres", "id,joueur,cree_le,sens,montant")
    presences = sb.appel("GET", f"/rest/v1/presences?select=joueur,jour&jour=gte.{(maintenant - timedelta(days=jours)).date()}&limit=5000") or []
    temps = sb.appel("GET", f"/rest/v1/temps_jour?select=joueur,jour,secondes&jour=gte.{(maintenant - timedelta(days=14)).date()}&limit=5000") or []
    membres = sb.appel("GET", "/rest/v1/ligue_membres?select=ligue,joueur&limit=5000") or []
    ligues = sb.appel("GET", "/rest/v1/ligues?select=id,cree_le,debut,fin,terminee,duree&limit=1000") or []
    lordres = tout(sb, "ligue_ordres", "id,joueur,cree_le")
    push = sb.appel("GET", "/rest/v1/abonnements_push?select=joueur&limit=2000") or []
    evts = sb.appel("GET", f"/rest/v1/evenements?select=type,titre,cree_le,joueur&cree_le=gt.{depuis}"
                           "&type=in.(partage,partage_reseau)&order=id.desc&limit=1000") or []

    admins = {j["id"] for j in joueurs if j.get("admin")}
    print("RAPPORT-DEBUT")
    print(f"Étude d'acquisition · {maintenant.astimezone(PARIS):%d/%m/%Y %H:%M} (Paris) · {len(joueurs)} joueurs inscrits, "
          f"{len(visites)} arrivées notées depuis le {d(visites[0]['le']):%d/%m}" if visites else "aucune visite notée")

    # ───── A. visites par jour ─────
    connus = {v["visiteur"] for v in visites if v["connecte"] and v["visiteur"]}          # téléphones de joueurs
    inscrits_tel = {v["id"] for v in visiteurs if v.get("inscrit")}
    premier = {}
    for v in visites:
        if v["visiteur"]:
            premier.setdefault(v["visiteur"], v)
    par_jour = defaultdict(list)
    for v in visites:
        par_jour[d(v["le"]).date()].append(v)
    print("\nA. ARRIVÉES PAR JOUR — arrivées · téléphones · dont jamais connectés (visiteurs à convaincre) · nouveaux ce jour-là · sources des visiteurs à convaincre")
    for j in sorted(par_jour):
        l = par_jour[j]
        tels = {v["visiteur"] for v in l if v["visiteur"]}
        prosp = tels - connus - inscrits_tel
        neufs = {t for t in prosp if d(premier[t]["le"]).date() == j}
        src = Counter(premier[t]["source"] for t in neufs)
        print(f"  {j:%a %d/%m} · {len(l):3d} · {len(tels):3d} · {len(prosp):3d} · {len(neufs):3d} · " + ", ".join(f"{s} {n}" for s, n in src.most_common()))

    # ───── B. visiteurs à convaincre, par source de la 1re visite ─────
    prospects = {t for t in premier if t not in connus and t not in inscrits_tel}
    vis = {v["id"]: v for v in visiteurs}
    jours_vus = defaultdict(set)
    nb_arr = Counter()
    for v in visites:
        if v["visiteur"]:
            jours_vus[v["visiteur"]].add(d(v["le"]).date())
            nb_arr[v["visiteur"]] += 1
    print(f"\nB. VISITEURS JAMAIS CONNECTÉS, PAR SOURCE DE LEUR 1re VISITE ({len(prospects)} téléphones) — téléphones · ont vu la présentation · "
          "écran 1 seulement · écran 2 · écran 3 · écran 4 ou + · revenus un autre jour")
    par_src = defaultdict(list)
    for t in prospects:
        par_src[premier[t]["source"]].append(t)
    for s, l in sorted(par_src.items(), key=lambda kv: -len(kv[1])):
        e = Counter(min(vis[t]["ecran"], 4) for t in l if t in vis)
        vus = sum(e.values())
        rev = sum(1 for t in l if len(jours_vus[t]) > 1)
        print(f"  {s:11s} · {len(l):3d} · {vus:3d} · {e[1]:3d} · {e[2]:3d} · {e[3]:3d} · {e[4]:3d} · {rev:3d}")
    pages = Counter((premier[t]["page"]) for t in prospects)
    print("  page d'arrivée des visiteurs jamais connectés : " + ", ".join(f"{p} {n}" for p, n in pages.most_common()))
    sans_prez = [t for t in prospects if t not in vis and premier[t]["page"] == "jeu"]
    print(f"  arrivés sur le jeu sans que la présentation soit notée : {len(sans_prez)} (présentation déjà vue sur ce téléphone, page quittée avant, ou blocage)")

    # ───── C. présentation ─────
    print(f"\nC. PRÉSENTATION ({len(visiteurs)} ouvertures notées depuis le {d(min(v['vu_le'] for v in visiteurs)):%d/%m}) — par période : "
          "ouvertures · écran 1 seulement · 2 · 3 · 4 ou + · inscrits" if visiteurs else "\nC. PRÉSENTATION : aucune ouverture notée")
    coupe = datetime(2026, 12, 13, 21, 0, tzinfo=PARIS)                 # passage à 4 écrans
    for nom, f in (("avant le 13/12 au soir (5 écrans)", lambda v: d(v["vu_le"]) < coupe),
                   ("depuis le 13/12 au soir (4 écrans)", lambda v: d(v["vu_le"]) >= coupe),
                   ("7 derniers jours", lambda v: d(v["vu_le"]) >= maintenant.astimezone(PARIS) - timedelta(days=7))):
        l = [v for v in visiteurs if f(v)]
        e = Counter(min(v["ecran"], 4) for v in l)
        print(f"  {nom:36s} · {len(l):3d} · {e[1]:3d} ({pct(e[1], len(l))}) · {e[2]:3d} · {e[3]:3d} · {e[4]:3d} · {sum(1 for v in l if v.get('inscrit')):3d}")
    delais = [(d(v["inscrit_le"]) - d(v["vu_le"])).total_seconds() / 60 for v in visiteurs if v.get("inscrit_le")]
    if delais:
        print(f"  délai entre l'ouverture de la présentation et l'inscription : médiane {statistics.median(delais):.0f} min "
              f"(de {min(delais):.0f} à {max(delais):.0f} min, {len(delais)} cas)")
    par_j = defaultdict(list)
    for v in visiteurs:
        par_j[d(v["vu_le"]).date()].append(v)
    print("  par jour (14 derniers) — ouvertures · écran max de chacun · inscrits :")
    for j in sorted(par_j)[-14:]:
        l = par_j[j]
        print(f"    {j:%a %d/%m} · {len(l):2d} · {''.join(str(min(v['ecran'], 9)) for v in sorted(l, key=lambda v: v['vu_le']))} · {sum(1 for v in l if v.get('inscrit'))}")
    heures = Counter(d(v["vu_le"]).hour for v in visiteurs if not v.get("inscrit"))
    print("  heure d'ouverture (visiteurs non inscrits) : " + " ".join(f"{h}h:{heures[h]}" for h in sorted(heures)))

    # ───── D. inscrits ─────
    ord_j = defaultdict(list)
    for o in ordres:
        ord_j[o["joueur"]].append(d(o["cree_le"]))
    lord_j = Counter(o["joueur"] for o in lordres)
    pres = defaultdict(set)
    for p in presences:
        pres[p["joueur"]].add(p["jour"])
    en_ligue = Counter(m["joueur"] for m in membres)
    abonnes = {p["joueur"] for p in push}
    source_j = {}
    for v in visiteurs:
        if v.get("inscrit") and v["id"] in premier:
            source_j[v["inscrit"]] = premier[v["id"]]["source"]
    auj = maintenant.astimezone(PARIS).date()
    print(f"\nD. LES {len(joueurs)} INSCRITS — inscription · source de la 1re visite (si connue) · délai du 1er ordre · ordres (général + ligues) · "
          f"jours de présence sur {jours} j · dernière présence · ligues · notifications")
    par_sem = Counter()
    for j in joueurs:
        c = d(j["cree_le"])
        par_sem[c.strftime("%G-S%V")] += 1
        o = sorted(ord_j.get(j["id"], []))
        delai = "aucun ordre" if not o else (f"{(o[0] - c).total_seconds() / 60:.0f} min" if (o[0] - c).total_seconds() < 7200
                                             else f"{(o[0] - c).total_seconds() / 3600:.0f} h")
        pj = sorted(pres.get(j["id"], []))
        der = (auj - datetime.fromisoformat(pj[-1]).date()).days if pj else None
        print(f"  {j['pseudo'][:2]}…{' (admin)' if j['id'] in admins else '':8s} · {c:%d/%m} · {source_j.get(j['id'], '?'):10s} · {delai:12s} · "
              f"{len(o):3d} + {lord_j.get(j['id'], 0):3d} · {len(pj):2d} j · {'aujourd’hui' if der == 0 else ('il y a ' + str(der) + ' j') if der is not None else 'pas vue'} · "
              f"{en_ligue.get(j['id'], 0)} · {'oui' if j['id'] in abonnes else 'non'}")
    print("  inscriptions par semaine : " + ", ".join(f"{s} {n}" for s, n in sorted(par_sem.items())))
    sans = [j for j in joueurs if not ord_j.get(j["id"])]
    print(f"  inscrits sans aucun ordre : {len(sans)} sur {len(joueurs)}")

    # ───── E. activité ─────
    print("\nE. ACTIVITÉ PAR JOUR (21 derniers jours) — joueurs venus · ordres (général) · ordres (ligues) · temps moyen par joueur venu")
    actifs = defaultdict(set)
    for p in presences:
        actifs[p["jour"]].add(p["joueur"])
    oj = Counter(x.date().isoformat() for l in ord_j.values() for x in l)
    lj = Counter(d(o["cree_le"]).date().isoformat() for o in lordres)
    tj = defaultdict(list)
    for t in temps:
        tj[t["jour"]].append(t["secondes"])
    for k in range(20, -1, -1):
        j = (auj - timedelta(days=k)).isoformat()
        t = f"{statistics.mean(tj[j]) / 60:.0f} min ({len(tj[j])} mesurés)" if tj.get(j) else "—"
        print(f"  {datetime.fromisoformat(j):%a %d/%m} · {len(actifs.get(j, ())):2d} · {oj.get(j, 0):3d} · {lj.get(j, 0):3d} · {t}")
    sept = {p for k in range(7) for p in actifs.get((auj - timedelta(days=k)).isoformat(), ())}
    print(f"  joueurs venus au moins une fois en 7 jours : {len(sept)} sur {len(joueurs)} · en 3 jours : "
          f"{len({p for k in range(3) for p in actifs.get((auj - timedelta(days=k)).isoformat(), ())})}")
    jours7 = Counter(p for k in range(7) for p in actifs.get((auj - timedelta(days=k)).isoformat(), ()))
    print("  nombre de jours venus sur les 7 derniers, par joueur actif : " + " ".join(str(n) for n in sorted(jours7.values(), reverse=True)))

    # ───── F. ligues, invitations, partages ─────
    print(f"\nF. LIGUES ET BOUCHE-À-OREILLE — {len(ligues)} ligues créées, {len({m['joueur'] for m in membres})} joueurs dans au moins une ligue, "
          f"{len(membres)} places occupées")
    tailles = Counter(m["ligue"] for m in membres)
    print("  taille des ligues : " + " ".join(str(n) for n in sorted(tailles.values(), reverse=True)))
    en_cours = [l for l in ligues if not l.get("terminee")]
    print(f"  ligues en cours ou à venir : {len(en_cours)} · créées dans les 7 derniers jours : "
          f"{sum(1 for l in ligues if d(l['cree_le']) > maintenant.astimezone(PARIS) - timedelta(days=7))}")
    inv = [v for v in visites if v["source"] == "invitation"]
    print(f"  arrivées par un lien d'invitation (ligue ou duel) : {len(inv)}, dont {sum(1 for v in inv if not v['connecte'])} non connectées")
    partages = Counter((e["titre"] or "?") for e in evts if e["type"] == "partage_reseau")
    print(f"  partages depuis le jeu ({jours} j) : " + (", ".join(f"{k} {n}" for k, n in partages.most_common()) or "aucun")
          + f" · bouton « Partager mon coup » : {sum(1 for e in evts if e['type'] == 'partage')}")
    src_tot = Counter(v["source"] for v in visites if not v["connecte"])
    print("  toutes les arrivées non connectées par source : " + ", ".join(f"{s} {n}" for s, n in src_tot.most_common()))
    print(f"  abonnés aux notifications : {len(abonnes)} joueurs sur {len(joueurs)}")

    # ───── H. détail : qui sont les visiteurs jamais connectés ? (aucun identifiant écrit) ─────
    print("\nH. CHRONOLOGIE DES VISITEURS JAMAIS CONNECTÉS — 1re arrivée (Paris) · source · page · arrivées · jours · écran atteint · "
          "délai depuis l'ouverture de présentation précédente (d'un autre visiteur)")
    ouvertures = sorted((d(v["vu_le"]), v["id"]) for v in visiteurs)
    for t in sorted(prospects, key=lambda t: premier[t]["le"]):
        v0 = premier[t]
        quand = d(v0["le"])
        avant = [o for o in ouvertures if o[0] < quand and o[1] != t]
        ecart = (quand - avant[-1][0]).total_seconds() / 60 if avant else None
        ecart = "—" if ecart is None else (f"{ecart:.0f} min" if ecart < 180 else f"{ecart / 60:.0f} h")
        e = vis[t]["ecran"] if t in vis else "pas de présentation"
        print(f"  {quand:%a %d/%m %H:%M} · {v0['source']:10s} · {v0['page']:4s} · {nb_arr[t]:2d} · {len(jours_vus[t])} j · {e} · {ecart}")
    for nom, f in (("direct", lambda s: s == "direct"), ("notif", lambda s: s == "notif"), ("insta", lambda s: s == "insta")):
        h = Counter(d(premier[t]["le"]).hour for t in prospects if f(premier[t]["source"]))
        print(f"  heures des 1res arrivées « {nom} » : " + " ".join(f"{k}h:{h[k]}" for k in sorted(h)))
    croise = Counter((v["source"], "connecté" if v["connecte"] else "non connecté") for v in visites)
    print("  toutes les arrivées, source × connecté : " + ", ".join(f"{s} {c} {n}" for (s, c), n in sorted(croise.items(), key=lambda kv: -kv[1])))
    tel_joueurs = Counter()
    for t in connus | inscrits_tel:
        tel_joueurs[len(jours_vus[t])] += 1
    print(f"  téléphones de joueurs (déjà connectés au moins une fois) : {len(connus | inscrits_tel)} pour {len(joueurs)} joueurs")

    # ───── I. notifications : sur quels appareils ? ─────
    print("\nI. ABONNEMENTS AUX NOTIFICATIONS — par joueur : service de chaque appareil abonné (date)")
    try:
        abos = sb.appel("GET", "/rest/v1/abonnements_push?select=joueur,endpoint,cree_le&order=cree_le&limit=500") or []
        noms = {j["id"]: j["pseudo"][:2] + "…" + (" (admin)" if j["id"] in admins else "") for j in joueurs}
        par = defaultdict(list)
        for a in abos:
            hote = urllib.parse.urlparse(a["endpoint"]).hostname or "?"
            service = ("Apple (iPhone, iPad ou Mac Safari)" if "apple" in hote else "Google (Chrome ou Android)" if "google" in hote
                       else "Mozilla (Firefox)" if "mozilla" in hote else "Microsoft (Edge)" if "windows" in hote else hote)
            par[a["joueur"]].append(f"{service} depuis le {d(a['cree_le']):%d/%m}")
        for j, l in par.items():
            print(f"  {noms.get(j, '?')} : " + " ; ".join(l))
    except Exception as e:
        print(f"  illisible : {str(e)[:120]}")

    # ───── J. arrivées par une notification : quelle notification venait de partir, et à qui ? ─────
    print("\nJ. ARRIVÉES PAR UNE NOTIFICATION — heure · connecté ou non · notifications parties dans l'heure d'avant (joueur · titre)")
    try:
        debut_n = urllib.parse.quote(min(v["le"] for v in visites)) if visites else depuis
        notifs = tout(sb, "notifications", "id,joueur,titre,cree_le", f"&cree_le=gt.{debut_n}")
        noms = {j["id"]: j["pseudo"][:2] + "…" for j in joueurs}
        cumul = Counter()
        for v in sorted((v for v in visites if v["source"] == "notif"), key=lambda v: v["le"]):
            q = d(v["le"])
            pres = [n for n in notifs if 0 <= (q - d(n["cree_le"])).total_seconds() <= 3600 and n["joueur"] in abonnes]
            qui = sorted({noms.get(n["joueur"], "?") for n in pres})
            if not v["connecte"]:
                for x in qui:
                    cumul[x] += 1
            print(f"  {q:%a %d/%m %H:%M} · {'connecté    ' if v['connecte'] else 'NON connecté'} · "
                  + (" ; ".join(f"{noms.get(n['joueur'], '?')} {(n['titre'] or '')[:34]}" for n in pres[-4:]) or "aucune (alerte de l'admin, non gardée en base ?)"))
        print("  joueurs abonnés ayant reçu une notification dans l'heure avant une arrivée NON connectée : "
              + ", ".join(f"{k} {n}" for k, n in cumul.most_common()))
    except Exception as e:
        print(f"  illisible : {str(e)[:160]}")

    # ───── K. arrivée NON connectée par une notification : quel joueur ouvre le jeu au même moment ? ─────
    print("\nK. ARRIVÉES NON CONNECTÉES PAR UNE NOTIFICATION — joueurs qui ouvrent le jeu entre 2 min avant et 6 min après")
    try:
        ev = tout(sb, "evenements", "id,joueur,type,cree_le", f"&type=in.(ouverture,notif)&cree_le=gt.{debut_n}")
        noms = {j["id"]: j["pseudo"][:2] + "…" for j in joueurs}
        total = Counter()
        for v in sorted((v for v in visites if v["source"] == "notif" and not v["connecte"]), key=lambda v: v["le"]):
            q = d(v["le"])
            pres = [(round((d(e["cree_le"]) - q).total_seconds()), noms.get(e["joueur"], "?"), e["type"]) for e in ev
                    if -120 <= (d(e["cree_le"]) - q).total_seconds() <= 360]
            for x in {p[1] for p in pres}:
                total[x] += 1
            print(f"  {q:%a %d/%m %H:%M:%S} · " + (" ; ".join(f"{n} {t} {s:+d} s" for s, n, t in sorted(pres)[:6]) or "personne"))
        print("  total par joueur : " + (", ".join(f"{k} {n}" for k, n in total.most_common()) or "—"))
    except Exception as e:
        print(f"  illisible : {str(e)[:160]}")

    # ───── G. l'inscription marche-t-elle ? (réglages et comptes, sans aucun e-mail) ─────
    # ───── L. depuis la réparation des compteurs : vraies personnes, appareils, étapes de l'inscription ─────
    mesures = [v for v in tous_visiteurs if "touche" in v]
    debut = min((v["vu_le"] for v in mesures if v.get("touche")), default=None)
    if debut:
        l = [v for v in mesures if v["vu_le"] >= debut and not (v.get("etapes") or {}).get("joueur")]
        vrais = [v for v in l if v.get("touche") or v.get("inscrit")]
        et = lambda k: sum(1 for v in vrais if (v.get("etapes") or {}).get(k))
        print(f"\nL. COMPTEURS RÉPARÉS (depuis le {d(debut):%d/%m %H:%M}) — {len(l)} téléphones sans compte : {len(vrais)} vraies personnes "
              f"(ont touché l'écran), {len(l) - len(vrais)} passages sans toucher (robots probables)")
        print("  appareils : " + (", ".join(f"{a or 'inconnu'} {n}" for a, n in Counter(v.get("appareil") for v in vrais).most_common()) or "—")
              + " · dans une appli : " + (", ".join(f"{a} {n}" for a, n in Counter(v.get("appli") for v in vrais if v.get("appli")).most_common()) or "aucune"))
        print(f"  présentation ouverte {sum(1 for v in vrais if v['ecran'] >= 1)} · au-delà du 1er écran {sum(1 for v in vrais if v['ecran'] >= 2)} · "
              f"dernier écran {sum(1 for v in vrais if v['ecran'] >= 4)} · formulaire vu {et('form')} · bouton Google {et('google')} · "
              f"formulaire envoyé {et('envoi')} · refus {et('erreur')} · comptes créés {sum(1 for v in vrais if v.get('inscrit'))}")
        refus = Counter((v.get("etapes") or {}).get("erreur") for v in vrais if (v.get("etapes") or {}).get("erreur") and not v.get("inscrit"))
        if refus:
            print("  refus : " + ", ".join(f"{k} {n}" for k, n in refus.most_common()))
        srcs = Counter(premier[v["id"]]["source"] if v["id"] in premier else "inconnue" for v in vrais)
        print("  source de la 1re visite : " + (", ".join(f"{k} {n}" for k, n in srcs.most_common()) or "—"))
    else:
        print("\nL. COMPTEURS RÉPARÉS : aucune vraie personne notée pour l'instant (ou compteurs.sql pas encore installé)")

    print("\nG. INSCRIPTION — réglages de la connexion et comptes")
    try:
        r = lire_auth("/auth/v1/settings")
        ext = r.get("external") or {}
        print(f"  inscriptions fermées : {r.get('disable_signup')} · compte actif sans confirmer l'e-mail : {r.get('mailer_autoconfirm')} · "
              f"e-mail : {ext.get('email')} · Google : {ext.get('google')} · téléphone : {ext.get('phone')}")
    except Exception as e:
        print(f"  réglages illisibles : {str(e)[:120]}")
    try:
        r = lire_auth("/auth/v1/admin/users?page=1&per_page=1000")
        comptes = r.get("users", r) if isinstance(r, dict) else r
        ids_j = {j["id"] for j in joueurs}
        voie = Counter()
        for u in comptes:
            f = sorted((u.get("app_metadata") or {}).get("providers") or [(u.get("app_metadata") or {}).get("provider") or "?"])
            voie["+".join(f)] += 1
        non_conf = [u for u in comptes if not (u.get("email_confirmed_at") or u.get("confirmed_at"))]
        jamais = [u for u in comptes if not u.get("last_sign_in_at")]
        sans_joueur = [u for u in comptes if u["id"] not in ids_j]
        print(f"  {len(comptes)} comptes · par voie : " + ", ".join(f"{k} {n}" for k, n in voie.most_common())
              + f" · e-mail jamais confirmé : {len(non_conf)} · jamais connectés : {len(jamais)} · comptes sans fiche joueur : {len(sans_joueur)}")
        for u in sorted(comptes, key=lambda u: u["created_at"])[-12:]:
            v = "+".join(sorted((u.get("app_metadata") or {}).get("providers") or ["?"]))
            der = u.get("last_sign_in_at")
            print(f"    créé le {d(u['created_at']):%d/%m %H:%M} · {v:12s} · confirmé : {'oui' if (u.get('email_confirmed_at') or u.get('confirmed_at')) else 'NON'} · "
                  f"dernière connexion : {d(der).strftime('%d/%m') if der else 'jamais'} · fiche joueur : {'oui' if u['id'] in ids_j else 'NON'}")
    except Exception as e:
        print(f"  comptes illisibles : {str(e)[:120]}")
    print("RAPPORT-FIN")


if __name__ == "__main__":
    main()
