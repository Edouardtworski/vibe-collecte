#!/usr/bin/env python3
"""Rattrapage d'un an de presse (GDELT) et courbes longues des titres.

Trois commandes :

  collecter DEBUT FIN
      Télécharge chez GDELT tous les quarts d'heure des jours DEBUT..FIN (AAAA-MM-JJ, inclus),
      garde les titres de presse francophone et écrit un fichier par jour dans archive/ :
      titres-AAAA-MM-JJ.tsv.gz (lot, source, url, titre) — même format que la collecte.

  archiver
      Dépose les fichiers de archive/ dans la release GitHub « archive » (un an de titres),
      et y recopie les jours de la release « donnees » qui n'y sont pas encore.

  courbes [--tous | --nouveaux]
      Rejoue la formule F6 sur toute l'archive pour les titres concernés et envoie à Supabase
      leurs points horaires des mois que Supabase n'a pas encore (les mois déjà présents ne sont
      pas touchés). Le ménage habituel (compacter_courbes) les passe ensuite à un point par jour.
      --tous : tous les titres ; --nouveaux (défaut) : ceux pas encore rattrapés.

Les cours actuels ne changent pas : seul le passé des courbes est ajouté.
"""
import concurrent.futures as cf
import glob
import gzip
import json
import math
import os
import subprocess
import sys
import time
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from collecte import lire_lot                      # noqa: E402  (même lecture que la collecte)
from presse import norm, Supabase                  # noqa: E402
from sources import exclu, groupe                  # noqa: E402

ARCHIVE = "archive"
RELEASE_ARCHIVE = "archive"
D = 0.5 ** (1 / (2.5 * 96))        # mémoire : moitié tous les 2,5 jours (par quart d'heure)
U = 0.99 ** (1 / 96)               # usure du plancher : 1 % par jour


def gh(*args, check=True):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=check)


# ---------------------------------------------------------------- collecter
def collecter(debut, fin):
    os.makedirs(ARCHIVE, exist_ok=True)
    d0, d1 = date.fromisoformat(debut), date.fromisoformat(fin)
    jours = [d0 + timedelta(days=i) for i in range((d1 - d0).days + 1)]
    t0, total = time.time(), 0
    for j in jours:
        lots = [(datetime(j.year, j.month, j.day, tzinfo=timezone.utc) + timedelta(minutes=15 * k)).strftime("%Y%m%d%H%M%S")
                for k in range(96)]
        titres, echecs = [], 0
        with cf.ThreadPoolExecutor(8) as ex:
            for ts, res in zip(lots, ex.map(lire_sur, lots)):
                if res == "echec":
                    echecs += 1
                elif res:
                    titres.extend(res[1])
        titres.sort(key=lambda t: t[0])
        with gzip.open(os.path.join(ARCHIVE, f"titres-{j.isoformat()}.tsv.gz"), "wt", encoding="utf-8") as f:
            for t in titres:
                f.write("\t".join(t) + "\n")
        total += len(titres)
        print(f"{j} : {len(titres)} titres, {echecs} lots en échec ({time.time() - t0:.0f} s)", flush=True)
    print(f"Terminé : {len(jours)} jours, {total} titres en {time.time() - t0:.0f} s")


def lire_sur(ts):
    try:
        return lire_lot(ts)
    except Exception as e:                 # réseau : le lot sera simplement absent
        print(f"  {ts} : {e}", file=sys.stderr)
        return "echec"


# ---------------------------------------------------------------- archiver
def archiver():
    if gh("release", "view", RELEASE_ARCHIVE, check=False).returncode != 0:
        gh("release", "create", RELEASE_ARCHIVE, "--title", "Archive presse (1 an)",
           "--notes", "Titres de presse francophone (GDELT), un fichier par jour, sur un an glissant.")
    deja = set(noms_release(RELEASE_ARCHIVE))
    locaux = sorted(glob.glob(os.path.join(ARCHIVE, "titres-*.tsv.gz")))
    for i in range(0, len(locaux), 20):
        gh("release", "upload", RELEASE_ARCHIVE, *locaux[i:i + 20], "--clobber")
    print(f"Archive : {len(locaux)} jours déposés")
    # jours de la collecte courante pas encore archivés (les jours complets, plus vieux que 2 jours)
    os.makedirs("donnees_copie", exist_ok=True)
    limite = (date.today() - timedelta(days=2)).isoformat()
    noms = [n for n in noms_release("donnees")
            if n.startswith("titres-") and n[7:17] <= limite and n not in deja]
    for n in noms:
        gh("release", "download", "donnees", "-p", n, "-D", "donnees_copie", "--clobber")
    copies = [os.path.join("donnees_copie", n) for n in noms if os.path.exists(os.path.join("donnees_copie", n))]
    for i in range(0, len(copies), 20):
        gh("release", "upload", RELEASE_ARCHIVE, *copies[i:i + 20], "--clobber")
    print(f"Archive : {len(copies)} jours recopiés depuis la collecte")


def noms_release(rel):
    r = gh("api", f"repos/{os.environ['GITHUB_REPOSITORY']}/releases/tags/{rel}", check=False)
    if r.returncode != 0:
        return []
    rid = json.loads(r.stdout)["id"]
    noms, page = [], 1
    while True:
        lot = json.loads(gh("api", f"repos/{os.environ['GITHUB_REPOSITORY']}/releases/{rid}/assets?per_page=100&page={page}").stdout)
        noms += [a["name"] for a in lot]
        if len(lot) < 100:
            return noms
        page += 1


# ---------------------------------------------------------------- courbes
def lire_titres_presse(dossiers):
    """{jour: chemin}, l'archive passant après la collecte en cas de doublon."""
    fichiers = {}
    for d in dossiers:
        for c in glob.glob(os.path.join(d, "titres-*.tsv.gz")):
            fichiers[os.path.basename(c)] = c
    return [fichiers[k] for k in sorted(fichiers)]


def rejouer(titres, fichiers):
    """Rejoue F6 pour chaque titre ; renvoie {titre: {heure_utc: prix}} (dernier prix de chaque heure)."""
    import ahocorasick
    par_expr = defaultdict(set)
    for i, t in enumerate(titres):
        for e in t["expressions"]:
            par_expr[e].add(i)
    auto = ahocorasick.Automaton()
    for e, ids in par_expr.items():
        auto.add_word(e, tuple(ids))
    auto.make_automaton()

    n_t = len(titres)
    m = [0.0] * n_t; v = [0.0] * n_t; pl = [100.0] * n_t
    dern = [None] * n_t
    debut = None
    pts = [dict() for _ in range(n_t)]

    def lots():
        lot, vol, hits, vus_lot = None, 0, None, set()
        for c in fichiers:
            with gzip.open(c, "rt", encoding="utf-8") as f:
                for ligne in f:
                    p = ligne.rstrip("\n").split("\t")
                    if len(p) < 4 or exclu(p[1]):
                        continue
                    if p[0] != lot:
                        if lot is not None:
                            yield lot, vol, hits
                        lot, vol, hits, vus_lot = p[0], 0, defaultdict(int), set()
                    vol += 1
                    trouves = set()
                    for _, ids in auto.iter(norm(p[3])):
                        trouves.update(ids)
                    g = groupe(p[1], p[0])       # 2/12 : un groupe de presse = un site
                    for i in trouves:            # une source compte une seule fois par quart d'heure
                        if (i, g) not in vus_lot:
                            vus_lot.add((i, g)); hits[i] += 1
        if lot is not None:
            yield lot, vol, hits

    for lot, vol, hits in lots():
        t = datetime.strptime(lot, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
        if debut is None:
            debut = t
        heure = t.replace(minute=0, second=0)
        for i in range(n_t):
            n = hits.get(i, 0)
            m[i] = m[i] * D + n
            v[i] = v[i] * D + vol
            if n > 0:
                dern[i] = t; pl[i] = 100.0
            elif t - (dern[i] or debut) > timedelta(hours=72):
                pl[i] = max(50.0, pl[i] * U)
            px = max(pl[i], 1_000_000 * m[i] / v[i] if v[i] > 0 else 0)
            pts[i][heure] = px
    return {titres[i]["titre"]: pts[i] for i in range(n_t)}, debut


def courbes(mode):
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not cle:
        print("Supabase non configuré."); return
    sb = Supabase(url, cle)
    filtre = "" if mode == "--tous" else "&rattrape=eq.false"
    if mode != "--tous" and "complet.txt" not in noms_release(RELEASE_ARCHIVE):
        print("Archive d'un an pas encore complète : rien à faire."); return
    titres = sb.appel("GET", "/rest/v1/titres?select=titre,expressions" + filtre + "&order=titre")
    plafond = int(os.environ.get("RATTRAPAGE_MAX", "0") or 0)      # collecte : quelques mots par passage seulement
    if titres and plafond:
        titres = titres[:plafond]
    if not titres:
        print("Aucun titre à rattraper."); return
    print(f"{len(titres)} titres à rattraper")

    # archive (un an) + collecte courante (les derniers jours)
    for rel, dos in ((RELEASE_ARCHIVE, "archive_dl"), ("donnees", "donnees_dl")):
        os.makedirs(dos, exist_ok=True)
        gh("release", "download", rel, "-p", "titres-*.tsv.gz", "-D", dos, "--clobber", check=False)
    fichiers = lire_titres_presse(["donnees_dl", "archive_dl"])
    un_an = (date.today() - timedelta(days=366)).isoformat()
    fichiers = [c for c in fichiers if os.path.basename(c)[7:17] >= un_an]
    print(f"{len(fichiers)} jours de presse à rejouer")
    t0 = time.time()
    res, debut = rejouer(titres, fichiers)
    print(f"Formule rejouée en {time.time() - t0:.0f} s depuis {debut}")

    # envoi : les points déjà présents dans Supabase gardent la priorité (completer_courbes)
    for t in titres:
        nom = t["titre"]
        par_mois = defaultdict(dict)
        for h, px in res[nom].items():
            par_mois[date(h.year, h.month, 1)][h] = px
        lignes = []
        for mois, pts in sorted(par_mois.items()):
            debut_mois = datetime(mois.year, mois.month, 1, tzinfo=timezone.utc)
            n = max(int((h - debut_mois).total_seconds() // 3600) for h in pts) + 1
            vals = [None] * n
            for h, px in pts.items():
                vals[int((h - debut_mois).total_seconds() // 3600)] = int(round(px * 10))
            lignes.append({"mois": mois.isoformat(), "v": vals})
        n = sb.appel("POST", "/rest/v1/rpc/completer_courbes", {"t": nom, "lignes": lignes}) if lignes else 0
        print(f"  {nom} : {len(lignes)} mois rejoués, {n} complétés")
    n = sb.appel("POST", "/rest/v1/rpc/compacter_courbes", {})
    print(f"Ménage : {n} mois passés à un point par jour")


def quote(s):
    import urllib.parse
    return urllib.parse.quote(s, safe="")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "collecter":
        collecter(sys.argv[2], sys.argv[3])
    elif cmd == "archiver":
        archiver()
    elif cmd == "courbes":
        courbes(sys.argv[2] if len(sys.argv) > 2 else "--nouveaux")
    else:
        print(__doc__)
