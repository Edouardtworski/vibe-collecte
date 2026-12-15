#!/usr/bin/env python3
"""Envoie les titres de presse au jeu (Supabase) et fait recalculer les cours.

À chaque passage :
  1. demande à Supabase le dernier lot (quart d'heure) qu'il a déjà ;
  2. envoie tous les lots plus récents présents dans donnees/ (au premier passage : les 30 jours) ;
  3. appelle maj_titres() : chaque titre coté avance d'autant de lots (formule F6), et la presse
     de plus de 30 jours est effacée.

Depuis le 30/11/2026, les articles de la veille RSS (32+ grands médias, release « rss ») s'ajoutent
à ceux de GDELT : un article RSS vu à l'instant t entre dans le quart d'heure qui contient t. Un même
article (même titre normalisé, même site) n'est compté qu'une fois sur 48 h, qu'il vienne du RSS ou de
GDELT (GDELT capte souvent plus tard). Les reprises d'une même dépêche par des sites différents comptent
toujours chacune.

Le texte envoyé est le titre de l'article « normalisé » (minuscules, sans accents, mots séparés
par une espace, une espace au début et à la fin), pour chercher un nom en mots entiers.
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY. Sans eux, le script ne fait rien.
"""
import csv
import glob
import gzip
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
DORMANTS_ACTIF = True   # 15/12 : essai à blanc d'abord (supabase/dormants.sql)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sources import exclu                         # noqa: E402  (sites écartés des cours, 1/12)

DATA = "donnees"
RSS_DOSSIER = "rss_dl"
LOT_PAR_ENVOI = 2000
LIGATURES = str.maketrans({"œ": "oe", "æ": "ae", "ß": "ss", "’": " ", "'": " "})


def norm(s):
    s = unicodedata.normalize("NFD", s.lower().translate(LIGATURES))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " " + re.sub(r"[^a-z0-9]+", " ", s).strip() + " "


def domaine(url, media=""):
    h = (urllib.parse.urlparse(url).hostname or "").lower()
    if h.endswith("news.google.com"):             # média lu via Google Actualités : son vrai site
        from rss import DOMAINES_GN
        return DOMAINES_GN.get(media, media)
    if media:                                     # 4/12 : liens courts des comptes Bluesky (l.lepoint.fr, sur.corsematin.com)
        from rss import DOMAINES_GN
        d = DOMAINES_GN.get(media)
        if d and h.endswith("." + d):
            return d
    return h[4:] if h.startswith("www.") else h


def moment_rss(vu, pub):
    """Heure retenue pour un article RSS : son heure de publication s'il a été relevé plus de 30 min après
    (rattrapage d'un flux, nouveau média, redémarrage de la veille), sinon l'heure de relevé.
    Évite qu'un flux qui « déverse » ses 100 derniers articles d'un coup crée un faux pic."""
    v = datetime.strptime(vu, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    try:
        p = datetime.fromisoformat(pub.replace("Z", "+00:00")) if pub else None
        if p is not None and p.tzinfo is None:
            p = p.replace(tzinfo=timezone.utc)
    except ValueError:
        p = None
    if p is not None and v - timedelta(days=31) < p < v - timedelta(minutes=30):
        return p.astimezone(timezone.utc)
    return v


def lot_de(t):
    return t.replace(minute=t.minute - t.minute % 15, second=0, microsecond=0).strftime("%Y%m%d%H%M%S")


def charger_rss(jours):
    """Articles de la veille RSS des jours donnés : {lot: [(texte, titre, site, url)]}, rangés à leur heure
    retenue (moment_rss). Ceux d'un quart d'heure déjà passé sont ajoutés chaque nuit par injecter_histo.py."""
    os.makedirs(RSS_DOSSIER, exist_ok=True)
    par_lot = defaultdict(list)
    for j in jours:
        nom = f"rss-{j}.tsv.gz"
        subprocess.run(["gh", "release", "download", "rss", "-p", nom, "-D", RSS_DOSSIER, "--clobber"],
                       capture_output=True, text=True)
        chemin = os.path.join(RSS_DOSSIER, nom)
        if not os.path.exists(chemin):
            continue
        with gzip.open(chemin, "rt", encoding="utf-8") as f:
            for ligne in f:
                p = ligne.rstrip("\n").split("\t")
                if len(p) < 5 or not p[0].isdigit() or not p[4].strip():
                    continue
                lot = lot_de(moment_rss(p[0], p[1]))
                site = domaine(p[3], p[2]) or p[2]
                par_lot[lot].append((norm(p[4]), p[4].strip()[:300], site[:80], p[3][:500]))
    return par_lot


CARNET = "carnet-48h.tsv.gz"   # 7/12 : articles déjà envoyés sur 48 h, gardés dans la release « donnees »


def lire_carnet():
    """Carnet des doublons (7/12, demande d'Eddy : la base ne relit plus 48 h de presse à chaque passage).
    Renvoie (entrées {(texte, site): lot iso}, couvert_jusqu_a (iso), construit_le (datetime)) ou (None, None, None)."""
    os.makedirs(RSS_DOSSIER, exist_ok=True)
    chemin = os.path.join(RSS_DOSSIER, CARNET)
    r = subprocess.run(["gh", "release", "download", "donnees", "-p", CARNET, "-D", RSS_DOSSIER, "--clobber"],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(chemin):
        return None, None, None
    try:
        entrees, jusqu, construit = {}, None, None
        with gzip.open(chemin, "rt", encoding="utf-8") as f:
            for ligne in f:
                p = ligne.rstrip("\n").split("\t")
                if p[0] == "#jusqu":
                    jusqu, construit = p[1], datetime.fromisoformat(p[2])
                elif len(p) == 3:
                    entrees[(p[1], p[2])] = p[0]
        return (entrees, jusqu, construit) if jusqu else (None, None, None)
    except Exception as e:
        print(f"Carnet des doublons illisible : {e}")
        return None, None, None


def ecrire_carnet(entrees, jusqu, construit):
    os.makedirs(RSS_DOSSIER, exist_ok=True)
    chemin = os.path.join(RSS_DOSSIER, CARNET)
    limite = (datetime.now(timezone.utc) - timedelta(hours=49)).isoformat()
    with gzip.open(chemin, "wt", encoding="utf-8") as f:
        f.write(f"#jusqu\t{jusqu}\t{construit.isoformat()}\n")
        for (t, s), l in entrees.items():
            if datetime.fromisoformat(l) > datetime.fromisoformat(limite):
                f.write(f"{l}\t{t}\t{s}\n")
    r = subprocess.run(["gh", "release", "upload", "donnees", chemin, "--clobber"], capture_output=True, text=True)
    if r.returncode != 0:
        print(f"Carnet des doublons non enregistré : {r.stderr.strip()[:200]}")


def iso(lot):
    return datetime.strptime(lot, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).isoformat()


class Supabase:
    def __init__(self, url, cle):
        self.url, self.cle = url.rstrip("/"), cle

    def appel(self, methode, chemin, corps=None, prefer=None, essais=3):
        # 13/12 (étude des données sortantes) : réponses compressées, 5 à 8 fois plus légères (urllib ne le demande pas seul)
        entetes = {"apikey": self.cle, "Content-Type": "application/json", "Accept-Encoding": "gzip"}
        if self.cle.startswith("eyJ"):
            entetes["Authorization"] = "Bearer " + self.cle
        if prefer:
            entetes["Prefer"] = prefer
        data = None if corps is None else json.dumps(corps).encode()
        for i in range(essais):
            req = urllib.request.Request(self.url + chemin, data=data, headers=entetes, method=methode)
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    brut = r.read()
                    if r.headers.get("Content-Encoding", "").lower() == "gzip":
                        brut = gzip.decompress(brut)
                    txt = brut.decode()
                    return json.loads(txt) if txt.strip() else None
            except urllib.error.HTTPError as e:
                msg = e.read()
                if e.headers.get("Content-Encoding", "").lower() == "gzip":
                    try:
                        msg = gzip.decompress(msg)
                    except OSError:
                        pass
                msg = msg[:400]
                if e.code < 500 or i == essais - 1:
                    raise RuntimeError(f"Supabase {methode} {chemin} : HTTP {e.code} {msg!r}")
            except urllib.error.URLError as e:
                if i == essais - 1:
                    raise
            time.sleep(3 * (i + 1))


def main():
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not cle:
        print("Supabase non configuré : titres de presse non envoyés au jeu.")
        return
    sb = Supabase(url, cle)

    dernier = sb.appel("GET", "/rest/v1/presse_lots?select=lot&order=lot.desc&limit=1")
    depuis = dernier[0]["lot"] if dernier else None
    depuis_cle = datetime.fromisoformat(depuis).strftime("%Y%m%d%H%M%S") if depuis else "0"
    print(f"Supabase a la presse jusqu'au lot {depuis or '(aucun)'}")

    lots_connus, pleins = set(), set()
    with open(os.path.join(DATA, "lots.csv"), encoding="utf-8") as f:
        for row in csv.reader(f):
            if row and row[0].isdigit():
                lots_connus.add(row[0])
                if len(row) > 1 and row[1].strip() not in ("", "0", "00"):
                    pleins.add(row[0])

    # lots arrivés en retard chez GDELT (plus anciens que le dernier lot de Supabase, jamais envoyés) :
    # on les envoie aussi, puis tous les mots sont recalculés sur 31 jours (colonne a_recalculer)
    borne = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y%m%d%H%M%S")
    presents, k = set(), 0
    while depuis:
        page = sb.appel("GET", "/rest/v1/presse_lots?select=lot&order=lot&limit=1000&offset=" + str(k)
                        + "&lot=gt." + urllib.parse.quote(iso(borne))) or []
        presents |= {datetime.fromisoformat(x["lot"]).strftime("%Y%m%d%H%M%S") for x in page}
        if len(page) < 1000:
            break
        k += 1000
    en_retard = sorted(l for l in pleins if borne < l < depuis_cle and l not in presents) if depuis else []
    if en_retard:
        print(f"Lots en retard à rattraper : {len(en_retard)} ({en_retard[0]} … {en_retard[-1]})")
    # 4/12 (décision d'Eddy) : SECOURS SANS GDELT. Si GDELT n'a rien publié depuis plus d'une heure, les quarts d'heure
    # terminés depuis 20 min partent avec la seule veille RSS (les cours continuent de bouger). Ces quarts d'heure sont notés
    # dans la ligne de santé (« secours ») ; quand GDELT les publie enfin, ils repartent comme des lots en retard : leurs
    # titres RSS sont effacés puis renvoyés avec ceux de GDELT (doublons retirés), et tous les mots sont recalculés.
    maintenant = datetime.now(timezone.utc)
    dernier_gdelt = max(pleins) if pleins else None
    age_gdelt = round((maintenant - datetime.strptime(dernier_gdelt, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc))
                      .total_seconds() / 60) if dernier_gdelt else None
    en_secours = set()
    try:
        trois_j = urllib.parse.quote((maintenant - timedelta(days=3)).isoformat())
        notes = sb.appel("GET", f"/rest/v1/sante?select=donnees&source=eq.gdelt&le=gt.{trois_j}") or []
        en_secours = set().union(*[set(n["donnees"].get("secours") or []) for n in notes]) \
            - set().union(*[set(n["donnees"].get("fusionnes") or []) for n in notes])
    except Exception as e:
        print(f"Quarts d'heure de secours illisibles : {e}")
    fusion = sorted(l for l in en_secours if l in pleins and l > borne)
    if fusion:
        print(f"GDELT est revenu : {len(fusion)} quart(s) d'heure de secours complétés ({fusion[0]} … {fusion[-1]})")
        en_retard = sorted(set(en_retard) | set(fusion))
    secours_neufs = []
    if depuis and age_gdelt is not None and age_gdelt > 60:
        q = datetime.strptime(max([depuis_cle] + sorted(lots_connus)[-1:]), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc) + timedelta(minutes=15)
        while q + timedelta(minutes=35) <= maintenant and len(secours_neufs) < 96:
            secours_neufs.append(q.strftime("%Y%m%d%H%M%S")); q += timedelta(minutes=15)
        lots_connus |= set(secours_neufs)
        print(f"GDELT muet depuis {age_gdelt} min : {len(secours_neufs)} quart(s) d'heure envoyés avec la seule veille RSS")
    retard = set(en_retard)
    premier_jour = min([depuis_cle] + en_retard)[:8]

    textes = defaultdict(list)
    for chemin in sorted(glob.glob(os.path.join(DATA, "titres-*.tsv.gz"))):
        jour = os.path.basename(chemin)[7:17].replace("-", "")
        if jour < premier_jour:
            continue
        with gzip.open(chemin, "rt", encoding="utf-8") as f:
            for ligne in f:
                p = ligne.rstrip("\n").split("\t")
                if len(p) >= 4 and p[0] in lots_connus and (p[0] > depuis_cle or p[0] in retard) and not exclu(p[1]):
                    textes[p[0]].append((norm(p[3]), p[3].strip()[:300], p[1][:80], p[2][:500]))
    for l in en_retard:                         # restes d'un envoi interrompu
        sb.appel("DELETE", "/rest/v1/presse?lot=eq." + urllib.parse.quote(iso(l)), prefer="return=minimal")

    # ajout des articles RSS : seulement dans les quarts d'heure déjà publiés par GDELT (ou marqués vides)
    a_envoyer = {l for l in lots_connus if l > depuis_cle} | retard
    if a_envoyer:
        jours = sorted({datetime.strptime(l, "%Y%m%d%H%M%S").date().isoformat() for l in a_envoyer})
        rss = charger_rss(jours)
        n_rss = 0
        for l in a_envoyer:
            if rss.get(l):
                textes[l].extend(rss[l]); n_rss += len(rss[l])
        print(f"Veille RSS : {n_rss} articles ajoutés aux quarts d'heure à envoyer")
        # un même article (titre normalisé + site) ne compte qu'une fois sur 48 h, quelle que soit la source
        # lecture par « id suivant » (jamais par décalage : avec ~40 000 lignes en 48 h, le décalage relisait
        # tout à chaque page et a saturé la base le 1/12)
        # 7/12 : d'abord le carnet gardé sur GitHub (aucune lecture de la base) ; la base n'est relue que pour
        # les quarts d'heure que le carnet n'a pas encore, ou en entier une fois par nuit (articles injectés la nuit)
        maintenant_u = datetime.now(timezone.utc)
        limite_dt = maintenant_u - timedelta(hours=48)
        carnet, jusqu, construit = lire_carnet()
        nuit = 3 <= maintenant_u.hour < 6
        if carnet is not None and (datetime.fromisoformat(jusqu) < limite_dt
                                   or (nuit and maintenant_u - construit > timedelta(hours=20))):
            carnet = None                       # trop vieux, ou reconstruction de la nuit
        if carnet is None:
            carnet, depart_lecture, construit = {}, limite_dt.isoformat(), maintenant_u
            print("Carnet des doublons : reconstruit depuis la base (48 h)")
        else:
            depart_lecture = jusqu
        if retard:                              # lots effacés puis renvoyés : leurs anciennes lignes ne comptent plus
            r_dt = {datetime.fromisoformat(iso(l)) for l in retard}
            carnet = {k_: v_ for k_, v_ in carnet.items() if datetime.fromisoformat(v_) not in r_dt}
        dernier, lus = 0, 0
        if depuis and datetime.fromisoformat(depart_lecture) < datetime.fromisoformat(depuis):
            debut_q = urllib.parse.quote(depart_lecture)
            while True:
                page = sb.appel("GET", f"/rest/v1/presse?select=id,lot,texte,source&order=id&limit=1000&id=gt.{dernier}&lot=gt.{debut_q}"
                                    + "&lot=lte." + urllib.parse.quote(depuis)) or []
                for x in page:
                    carnet[(x["texte"], x["source"])] = x["lot"]
                lus += len(page)
                if len(page) < 1000:
                    break
                dernier = page[-1]["id"]
        print(f"Carnet des doublons : {len(carnet)} articles sur 48 h ({lus} relus dans la base)")
        deja = {k_ for k_, v_ in carnet.items() if datetime.fromisoformat(v_) > limite_dt}
        retires = 0
        for l in sorted(textes):
            garde = []
            for x in textes[l]:
                cle_x = (x[0], x[2])
                if cle_x in deja:
                    retires += 1
                    continue
                deja.add(cle_x); garde.append(x)
            textes[l] = garde
        print(f"Doublons retirés (même titre, même site, 48 h) : {retires}")
        for l in [l for l in textes if not textes[l]]:
            del textes[l]

    nouveaux = sorted(textes)
    if not nouveaux:
        print("Aucun nouveau lot à envoyer.")
    else:
        # efface d'éventuels restes d'un passage interrompu (titres envoyés, lot pas encore déclaré)
        sb.appel("DELETE", "/rest/v1/presse?lot=gt." + (urllib.parse.quote(depuis) if depuis else "1970-01-01T00:00:00Z"),
                 prefer="return=minimal")
    lignes, n_lignes = [], 0
    for i, lot in enumerate(nouveaux):
        lignes += [{"lot": iso(lot), "texte": t, "titre": ti, "source": so, "url": u} for t, ti, so, u in textes[lot]]
        if len(lignes) >= LOT_PAR_ENVOI or i == len(nouveaux) - 1:
            sb.appel("POST", "/rest/v1/presse", lignes, prefer="return=minimal")
            n_lignes += len(lignes)
            lignes = []
    # les lots ne sont déclarés qu'une fois tous leurs titres envoyés
    for i in range(0, len(nouveaux), 500):
        tranche = nouveaux[i:i + 500]
        sb.appel("POST", "/rest/v1/presse_lots?on_conflict=lot",
                 [{"lot": iso(l), "volume": len(textes[l])} for l in tranche],
                 prefer="resolution=merge-duplicates,return=minimal")
    if nouveaux:
        print(f"Envoyé au jeu : {len(nouveaux)} lots, {n_lignes} titres de presse.")
    if a_envoyer:                               # carnet mis à jour avec ce qui vient d'être envoyé
        try:
            for lot in nouveaux:
                for t, _ti, so, _u in textes[lot]:
                    carnet[(t, so)] = iso(lot)
            fin = max([iso(l) for l in nouveaux] + ([depuis] if depuis else []), key=datetime.fromisoformat)
            ecrire_carnet(carnet, fin, construit)
        except Exception as e:
            print(f"Carnet des doublons en échec : {e}")
    if any(l in retard for l in nouveaux):
        sb.appel("PATCH", "/rest/v1/titres?titre=not.is.null", {"a_recalculer": True}, prefer="return=minimal")
        print("Lots en retard envoyés : tous les mots seront recalculés sur 31 jours.")

    # mots dont les expressions ont changé (familles, synonymes) : recalcul complet, quelques-uns par passage
    try:
        for t in sb.appel("GET", "/rest/v1/titres?select=titre&a_recalculer=eq.true&limit=40") or []:
            sb.appel("POST", "/rest/v1/rpc/recalculer_titre", {"t": t["titre"]}, essais=1)
            print(f"Recalculé : {t['titre']}")
    except Exception as e:
        print(f"Recalcul en échec : {e}")

    # recalcul des cours : un titre à la fois pour rester sous les délais de Supabase
    titres, k = [], 0                            # l'API renvoie 1 000 lignes au plus : lecture par pages
    while True:
        page = sb.appel("GET", f"/rest/v1/titres?select=titre&statut=neq.refuse&order=titre&limit=1000&offset={k}") or []
        titres += page
        if len(page) < 1000:
            break
        k += 1000
    t0 = time.time()
    noms = [t["titre"] for t in titres]
    # Mots « endormis » (15/12, décision d'Eddy, supabase/dormants.sql) : pas cités depuis 24 h, cours au plancher, ni détenus,
    # ni suivis, ni visés par un ordre automatique ou récent → recalculés seulement au passage de l'heure pile (le calcul
    # rattrape les quarts d'heure manqués). DORMANTS_ACTIF = False : essai « à blanc » (on mesure, on recalcule tout).
    try:
        t_d = time.time()
        r_d = sb.appel("POST", "/rest/v1/rpc/titres_a_avancer", {}, essais=1) or {}
        liste_d = r_d.get("liste") or []
        pile = datetime.now(timezone.utc).minute < 15
        print(f"Mots endormis : {r_d.get('dormants')} sur {len(noms)} (tri en {time.time() - t_d:.1f} s)"
              + ("" if DORMANTS_ACTIF else " — à blanc, tout est recalculé") + (" — heure pile, tout est recalculé" if pile else ""))
        if DORMANTS_ACTIF and not pile and liste_d and len(liste_d) <= len(noms):
            noms = liste_d
    except Exception as e:
        print(f"Tri des mots endormis en échec ({e}) : tout est recalculé")
    for i in range(0, len(noms), 20):            # par paquets de 20, sous le délai de Supabase
        paquet = noms[i:i + 20]
        try:
            sb.appel("POST", "/rest/v1/rpc/avancer_plusieurs", {"ts": paquet}, essais=1)
        except Exception as e:
            print(f"paquet {i // 20} : {e} ; reprise titre par titre")
            for t in paquet:
                sb.appel("POST", "/rest/v1/rpc/avancer_titre", {"t": t})
    print(f"{len(noms)} titres recalculés sur {len(titres)} en {time.time() - t0:.0f} s.")
    # ménage (5/12, demande d'Eddy) : la nuit seulement, entre 1 h et 2 h UTC (2 h-3 h à Paris, le moment où l'on joue le
    # moins) : vieux articles effacés, titres de plus de 7 jours vidés, courbes de plus d'un mois tassées. Rien de tout ça ne
    # change les cours ni ce que voient les joueurs. Le jour : seulement le classement des mots par rubrique, chaque heure.
    # Une erreur ici ne doit jamais empêcher la ligne de santé ni la suite.
    nuit = datetime.now(timezone.utc).hour == 1
    try:
      if nuit:
          # 4/12 : nettoyer_presse (5 000 lignes d'un coup) dépasse le délai depuis que l'index de recherche n'a plus de liste
          # d'attente (index_presse.sql : chaque ligne modifiée est rangée tout de suite) → même ménage, par petits paquets
          t_m = time.time()
          vieux = urllib.parse.quote((datetime.now(timezone.utc) - timedelta(days=31)).isoformat())
          sept = urllib.parse.quote((datetime.now(timezone.utc) - timedelta(days=7)).isoformat())
          n_eff = n_vid = 0
          for _ in range(20):                      # articles de plus de 31 jours : effacés (≈ 10 000 par jour)
              ids = [x["id"] for x in sb.appel("GET", f"/rest/v1/presse?select=id&lot=lt.{vieux}&limit=1000", essais=1) or []]
              if not ids or time.time() - t_m > 240:
                  break
              sb.appel("DELETE", "/rest/v1/presse?id=in.(" + ",".join(map(str, ids)) + ")", prefer="return=minimal", essais=1)
              n_eff += len(ids)
          sb.appel("DELETE", f"/rest/v1/presse_lots?lot=lt.{vieux}", prefer="return=minimal", essais=1)
          # 6/12 : seulement les articles de 7 à 10 jours (les plus vieux sont déjà vidés, et effacés à 31 jours) ; chercher depuis
          # le début dépassait le délai de la base une nuit sur deux
          dix = urllib.parse.quote((datetime.now(timezone.utc) - timedelta(days=10)).isoformat())
          for _ in range(60):                      # titres et adresses de plus de 7 jours : vidés (le texte normalisé reste)
              ids = [x["id"] for x in sb.appel("GET", f"/rest/v1/presse?select=id&lot=gt.{dix}&lot=lt.{sept}&titre=not.is.null&limit=250", essais=1) or []]
              if not ids or time.time() - t_m > 360:
                  break
              sb.appel("PATCH", "/rest/v1/presse?id=in.(" + ",".join(map(str, ids)) + ")", {"titre": None, "url": None},
                       prefer="return=minimal", essais=1)
              n_vid += len(ids)
          print(f"Ménage : {n_eff} vieux articles effacés, {n_vid} titres vidés en {time.time() - t_m:.0f} s")
          sb.appel("POST", "/rest/v1/rpc/menage_nuit", {}, essais=1)   # courbes de plus d'un mois : un point par jour
      if nuit:
          # 5/12 (demande d'Eddy, cas AMBRE) : catégories revues la nuit, à tour de rôle, par paquets de 3 mots,
          # 150 s au plus par passage (categories.sql : ne change que si le résultat est net)
          t_c, n_c, chg = time.time(), 0, []
          while time.time() - t_c < 150:
              try:
                  r = sb.appel("POST", "/rest/v1/rpc/reclasser_lot", {"n": 3}, essais=1) or {}
              except Exception as e:
                  print(f"Catégories : {e}"); break
              n_c += r.get("vus", 0); chg += r.get("changes", [])
              if not r.get("vus"):
                  break
          print(f"Catégories revues : {n_c} mots, {len(chg)} changés en {time.time() - t_c:.0f} s"
                + "".join(f"\n  {c['titre']} : {c['avant']} → {c['apres']}" for c in chg[:40]))
      if datetime.now(timezone.utc).minute < 15:
          # 6/12 : menage_heure (20 mots d'un coup) dépassait le délai à chaque heure → mêmes calculs (deviner_cat), mot par mot,
          # 3 nouveaux mots « Autres » au plus par heure, chacun revu au plus toutes les 6 h (cat_revu)
          t_r = time.time()
          quatorze = urllib.parse.quote((datetime.now(timezone.utc) - timedelta(days=14)).isoformat())
          six_h = urllib.parse.quote((datetime.now(timezone.utc) - timedelta(hours=6)).isoformat())
          neufs = sb.appel("GET", f"/rest/v1/titres?select=titre&cat=eq.actu&statut=eq.actif&cree_le=gt.{quatorze}"
                           f"&or=(cat_revu.is.null,cat_revu.lt.{six_h})&order=cree_le.desc&limit=3", essais=1) or []
          for x in neufs:
              if time.time() - t_r > 30:
                  break
              t = urllib.parse.quote(x["titre"])
              try:
                  c = sb.appel("POST", "/rest/v1/rpc/deviner_cat", {"t": x["titre"]}, essais=1)
              except Exception as e:
                  print(f"Rubrique de {x['titre']} : {e}"); c = None
              champs = {"cat_revu": datetime.now(timezone.utc).isoformat()}
              if c and c != "actu":
                  champs["cat"] = c
                  sb.appel("PATCH", f"/rest/v1/cours?titre=eq.{t}", {"cat": c}, prefer="return=minimal", essais=1)
                  print(f"Rubrique : {x['titre']} → {c}")
              sb.appel("PATCH", f"/rest/v1/titres?titre=eq.{t}", champs, prefer="return=minimal", essais=1)
    except Exception as e:
        print(f"Ménage en échec (sans conséquence sur les cours) : {e}")
    try:                                    # courbe du portefeuille : un point par joueur et par heure (suivis.sql)
        sb.appel("POST", "/rest/v1/rpc/noter_valeurs", {}, essais=1)
    except Exception as e:
        print(f"Valeurs des portefeuilles non notées : {e}")

    # santé : une ligne par passage (lue par l'écran Admin et par scripts/sante.py)
    try:
        sb.appel("POST", "/rest/v1/sante", {"source": "gdelt", "donnees": {
            "lots_envoyes": len(nouveaux), "titres": n_lignes, "dernier_lot": iso(nouveaux[-1]) if nouveaux else depuis,
            "duree_s": round(time.time() - t0), "gdelt_age_min": age_gdelt,
            "secours": [l for l in secours_neufs if l in textes], "fusionnes": [l for l in fusion if l in textes]}},
            prefer="return=minimal")
        sb.appel("POST", "/rest/v1/rpc/nettoyer_sante", {})
    except Exception as e:
        print(f"Santé non enregistrée : {e}")

    # pré-remplissage : titres de depart.json pas encore cotés
    if os.path.exists("depart.json"):
        connus = {t["titre"] for t in titres}
        depart = json.load(open("depart.json", encoding="utf-8"))["titres"]
        a_creer = [d for d in depart if d["titre"] not in connus]
        for d in a_creer[:400]:
            try:
                sb.appel("POST", "/rest/v1/rpc/creer_titre", d)
            except RuntimeError as e:
                print(f"  {d['titre']} : {e}")
        if a_creer:
            print(f"Pré-remplissage : {min(len(a_creer), 400)} titres créés.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                 # le jeu ne doit jamais bloquer la collecte
        print(f"Envoi au jeu en échec : {e}", file=sys.stderr)
