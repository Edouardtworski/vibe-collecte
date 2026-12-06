#!/usr/bin/env python3
"""GeoKiosk (6/12/2026, essai réservé à l'admin, décision d'Eddy) : la partie du jour → site/geokiosk.json.

Chaque jour (heure de Paris), 6 titres de presse des dernières 24 h qui citent une ville, plus un « lieu mystère »
avec 3 titres. Le joueur doit placer la ville cachée sur une carte. Rien ne change dans les cours.

  · titres : table `presse` (24 h), sans les titres de drame, de justice ou de terrorisme (liste DRAME_AUTO de decouverte.py) ;
  · villes : GeoNames cities15000 (CC BY 4.0) — villes ≥ 100 000 habitants, ≥ 20 000 en France, et les capitales ;
    noms dans d'autres langues (dont le français : Londres, Pékin) pour les villes ≥ 300 000 habitants ;
  · un nom suivi d'un autre mot en capitale (« Florence Foresti ») n'est pas pris pour la ville ;
  · choix : les villes citées par le plus de sites, 2 en France au plus, un seul lieu par pays ailleurs ;
  · pays en français : babel (installé par l'étape du workflow si besoin).
La partie ne change pas dans la journée : si le fichier publié (strillo.fr/geokiosk.json) est déjà celui du jour, il est recopié.
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import io
import json
import os
import re
import sys
import urllib.request
import zipfile
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase, norm                 # noqa: E402
from decouverte import DRAME_AUTO, iso            # noqa: E402
from revue import rang                            # noqa: E402
from lieux import FRANCAIS                        # noqa: E402

PUBLIE = "https://strillo.fr/geokiosk.json"
VERSION = 5          # changer ce numéro refait la partie du jour au passage suivant (après une correction des règles)
GEO = "https://download.geonames.org/export/dump/"
CONTINENTS = {"EU": "Europe", "AS": "Asie", "AF": "Afrique", "NA": "Amérique du Nord", "SA": "Amérique du Sud",
              "OC": "Océanie", "AN": "Antarctique"}
# noms de villes qui sont surtout des mots courants ou des prénoms en tête de titre
EXCLURE = {norm(x) for x in "Tours;Sens;Orange;Aire;Bar;Gap;Victoria;Nancy;Laval;Agen;Saint-Denis;Saint-Paul;"
                            "Saint-Pierre;Cambridge;Hamilton;Columbia;Lincoln;Vienne;Valence;Détroit;Vin;Sale;Male;Split;Mobile;Bath;"
                            "Reading;Nation;Marina;Medina;Mesa;Gold Coast;Phoenix;Victoria;Santa;Bello".split(";")}   # Vienne, Valence : ville française ou étrangère ?
FR_MAX, PAR_JOUR, SITES_MIN = 2, 6, 3
ARTICLES = {"le", "la", "les", "l", "a", "au", "aux", "de", "du", "des", "en", "a", "grand", "greater", "nord", "sud", "est", "ouest"}
# en plus des mots de drame et de justice de decouverte.py : guerre, frappes, maladies (un jeu reste un jeu)
DRAME_GEO = [" " + x + " " for x in ("frappent attaque attaques tues tuees blesse blesses blessee blessees execution execute fusille frappe frappes "
             "bombardement bombardements missile missiles drone drones explosion otage otages guerre massacre epidemie "
             "diphterie cholera seisme inondations incendie accident crash naufrage").split()]
NOMS_FR = {norm(x.strip()) for x in FRANCAIS.replace("\n", " ").split(";")}
MOT = re.compile(r"[^\W_]+", re.UNICODE)


def jour_paris():
    return datetime.now(ZoneInfo("Europe/Paris")).strftime("%Y-%m-%d")


def lire_publie():
    try:
        with urllib.request.urlopen(PUBLIE + "?t=" + datetime.now().strftime("%H%M"), timeout=20) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None


def lire_titres(sb, depuis):
    out, dernier = [], 0                          # lecture par « id suivant », jamais par décalage
    while True:
        page = sb.appel("GET", f"/rest/v1/presse?select=id,source,titre,url&titre=not.is.null&lot=gt.{iso(depuis)}"
                               f"&order=id&limit=1000&id=gt.{dernier}") or []
        out += [(x["source"], x["titre"], x.get("url") or "") for x in page]
        if len(page) < 1000:
            return out
        dernier = page[-1]["id"]


def villes():
    """{nom normalisé: ville} — une seule ville par nom (la française si elle existe, sinon la plus peuplée)."""
    with urllib.request.urlopen(GEO + "cities15000.zip", timeout=300) as r:
        lignes = zipfile.ZipFile(io.BytesIO(r.read())).read("cities15000.txt").decode("utf-8").splitlines()
    cand = defaultdict(list)
    for l in lignes:
        c = l.split("\t")
        if len(c) < 15:
            continue
        pop, cc, code = int(c[14] or 0), c[8], c[7]
        if not (pop >= 100000 or (cc == "FR" and pop >= 20000) or code == "PPLC"):
            continue
        v = {"id": c[0], "nom": c[1], "lat": round(float(c[4]), 4), "lon": round(float(c[5]), 4), "cc": cc, "pop": pop}
        for n in {norm(c[1]), norm(c[2])}:
            cand[n].append((v, True))
        if pop >= 300000:                          # autres noms : les noms français écrits à la main (Londres, Pékin)
            for a in c[3].split(","):                # et, pour les villes ≥ 1 million, les autres noms d'au moins 5 lettres (Riyad)
                if norm(a) in NOMS_FR or (pop >= 1000000 and len(norm(a).strip()) >= 5 and all(ord(ch) < 0x250 for ch in a)):
                    cand[norm(a)].append((v, False))
    index = {}
    for n, liste in cand.items():
        if len(n.strip()) < 3 or n in EXCLURE:
            continue
        fr = [v for v, prim in liste if prim and v["cc"] == "FR"]
        if fr:
            f = max(fr, key=lambda v: v["pop"])
            if any(v["cc"] != "FR" and v["pop"] > 20 * f["pop"] for v, _ in liste):
                continue                           # petite ville française homonyme d'une grande ville étrangère
            index[n] = f; continue
        tri = sorted({v["id"]: v for v, _ in liste}.values(), key=lambda v: -v["pop"])
        if len(tri) > 1 and tri[1]["pop"] >= .5 * tri[0]["pop"] and tri[1]["cc"] != tri[0]["cc"]:
            continue                               # nom ambigu (deux grandes villes de pays différents)
        index[n] = tri[0]
    return index


def trouver(titre, index):
    """Villes citées dans un titre : [(ville, début, fin)] (le nom doit commencer par une majuscule)."""
    toks = list(MOT.finditer(titre))
    out, i = [], 0
    while i < len(toks):
        pris = 0
        for n in (4, 3, 2, 1):
            if i + n > len(toks):
                continue
            cle = norm(" ".join(t.group() for t in toks[i:i + n]))
            v = index.get(cle)
            if not v or not toks[i].group()[0].isupper():
                continue
            suite = toks[i + n].group() if i + n < len(toks) else ""
            colle = i + n < len(toks) and titre[toks[i + n - 1].end():toks[i + n].start()].strip() in ("", "-")
            if suite[:1].isupper() and colle:      # « Florence Foresti », « Lyon Capitale » : pas la ville
                continue
            apres = titre[toks[i + n - 1].end():toks[i + n - 1].end() + 8]
            if re.match(r"\s+(d[’']|de |du |des )\s*[A-ZÀ-Ý]", apres):
                continue                           # « Détroit d'Ormuz », « Golfe du Mexique » : pas la ville
            avant = toks[i - 1].group() if i else ""
            if avant[:1].isupper() and titre[toks[i - 1].end():toks[i].start()] in (" ", "-") and norm(avant).strip() not in ARTICLES:
                continue                           # « Nidal Hassan » : un nom de personne
            out.append((v, toks[i].start(), toks[i + n - 1].end())); pris = n; break
        i += pris or 1
    return out


def masquer(titre, morceaux):
    fus = []                                       # morceaux qui se chevauchent (« Monaco » ville et pays) : un seul cache
    for a, b in sorted(morceaux):
        if fus and a <= fus[-1][1]:
            fus[-1][1] = max(fus[-1][1], b)
        else:
            fus.append([a, b])
    for a, b in reversed(fus):
        titre = titre[:a] + "{X}" + titre[b:]
    return titre


def propre(t):
    return re.sub(r"\s+[-|–—]\s+[^-|–—]{2,40}$", "", (t or "").strip())


def fabriquer(sb, jour):
    from babel import Locale
    pays_fr = Locale("fr").territories
    with urllib.request.urlopen(GEO + "countryInfo.txt", timeout=120) as r:
        continent = {c[0]: c[8] for c in (l.split("\t") for l in r.read().decode().splitlines() if not l.startswith("#")) if len(c) > 8}
    index = villes()
    titres = lire_titres(sb, datetime.now(timezone.utc) - timedelta(hours=24))
    print(f"{len(index)} noms de villes, {len(titres)} titres en 24 h")
    par_ville, vus = defaultdict(lambda: {"sites": set(), "titres": []}), set()
    for source, titre, url in titres:
        t = propre(titre)
        cle = (norm(t), source)
        if cle in vus or not (35 <= len(t) <= 150):
            continue
        vus.add(cle)
        if any(d in norm(t) for d in DRAME_AUTO + DRAME_GEO):
            continue
        trouves = trouver(t, index)
        ids = {v["id"] for v, _, _ in trouves}
        for v, a, b in trouves:
            pays = pays_fr.get(v["cc"], "")
            cache = [(x, y) for w, x, y in trouves if w["id"] == v["id"]]
            if pays:                               # le pays du lieu est caché aussi (« Sénégal : … Dakar »)
                for m in re.finditer(r"(?<![^\W_])" + re.escape(pays) + r"(?![^\W_])", t):
                    cache.append((m.start(), m.end()))
            e = par_ville[v["id"]]
            e["v"] = v; e["sites"].add(source)
            e["titres"].append({"titre": t, "masque": masquer(t, cache), "source": source, "url": url, "rang": rang(source),
                                "nom": t[a:b], "seul": len(ids) == 1 and len(cache) <= 2})
    classe = sorted(par_ville.values(), key=lambda e: -len(e["sites"]))

    def fiche(e, titre):
        v = e["v"]
        return {"lieu": titre["nom"], "pays": pays_fr.get(v["cc"], v["cc"]),
                "continent": CONTINENTS.get(continent.get(v["cc"], ""), ""), "lat": v["lat"], "lon": v["lon"], "pop": v["pop"],
                "titre": titre["titre"], "masque": titre["masque"], "source": titre["source"], "url": titre["url"],
                "sites": len(e["sites"])}

    def meilleur(e):
        ok = [t for t in e["titres"] if t["seul"]] or e["titres"]
        return min(ok, key=lambda t: (t["rang"], abs(len(t["titre"]) - 95)))

    etapes, pays_pris, fr = [], set(), 0
    for mini in (SITES_MIN, 2):
        for e in classe:
            v = e["v"]
            if len(etapes) >= PAR_JOUR or len(e["sites"]) < mini or v["id"] in {x["id"] for x, _ in etapes}:
                continue
            if v["cc"] == "FR":
                if fr >= FR_MAX:
                    continue
                fr += 1
            elif v["cc"] in pays_pris:
                continue
            pays_pris.add(v["cc"]); etapes.append((v, e))
    mystere = None
    for e in [x for x in classe if x["v"]["cc"] != "FR"] + [x for x in classe if x["v"]["cc"] == "FR"]:   # l'étranger d'abord
        v = e["v"]
        if v["id"] in {x["id"] for x, _ in etapes}:
            continue
        un, srcs = [], set()
        for t in sorted(e["titres"], key=lambda t: (not t["seul"], -t["rang"], -len(t["titre"]))):
            if t["source"] not in srcs:
                un.append(t); srcs.add(t["source"])
        if len(un) >= 3:
            mystere = fiche(e, un[2])
            mystere["pistes"] = [{k: t[k] for k in ("titre", "masque", "source", "url")} for t in un[:3]]
            break
    return {"v": VERSION, "jour": jour, "cree": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "etapes": [fiche(e, meilleur(e)) for _, e in etapes], "mystere": mystere}


def main():
    sortie = sys.argv[1] if len(sys.argv) > 1 else "geokiosk.json"
    jour = jour_paris()
    ancien = lire_publie()
    if ancien and ancien.get("jour") == jour and ancien.get("etapes") and ancien.get("v") == VERSION:
        json.dump(ancien, open(sortie, "w"), ensure_ascii=False); print("Partie du jour déjà prête."); return
    try:
        import babel  # noqa: F401
    except ImportError:
        print("babel manquant"); sys.exit(3)
    url, cle = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_KEY")
    if not url or not cle:
        print("Supabase non configuré.")
        if ancien:
            json.dump(ancien, open(sortie, "w"), ensure_ascii=False)
        return
    try:
        partie = fabriquer(Supabase(url, cle), jour)
    except Exception as e:
        print("Erreur :", e)
        if ancien:
            json.dump(ancien, open(sortie, "w"), ensure_ascii=False)
        raise
    json.dump(partie, open(sortie, "w"), ensure_ascii=False)
    for x in partie["etapes"]:
        print(f"· {x['lieu']} ({x['pays']}, {x['sites']} sites) — {x['masque']}")
    if partie["mystere"]:
        print("⭐", partie["mystere"]["lieu"], "—", " | ".join(p["masque"] for p in partie["mystere"]["pistes"]))


if __name__ == "__main__":
    main()
