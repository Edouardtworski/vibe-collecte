"""Étude ponctuelle n° 2 (11/12, réponses d'Eddy) : points « à creuser » — presse régionale ancienne (5), photos d'époque
en France (6), événements GDELT (16) — et comptages ratés de la 1re étude (personnes célèbres, JO, Coupes du monde).
Lecture seule, la base du jeu n'est pas lue. Rapport entre RAPPORT-DEBUT et RAPPORT-FIN."""
import csv
import io
import re
import time
import urllib.parse
import zipfile

from etude_contenus_geo import ART, T, compte, exemples, lire, statut


def idee5():
    T("5. Presse régionale ancienne : ce que proposent les sites qui répondent")
    for nom, base in [("Kiosque lorrain", "https://kiosque-lorrain.fr"), ("Rosalis", "https://rosalis.bibliotheque.toulouse.fr"),
                      ("Limédia kiosque", "https://kiosque.limedia.fr"), ("Presse locale ancienne BnF", "https://presselocaleancienne.bnf.fr"),
                      ("Numelyo", "https://numelyo.bm-lyon.fr"), ("Lectura Plus", "https://www.lectura.plus"),
                      ("Mémoire et actualité Rhône-Alpes", "https://www.memoireetactualite.org"),
                      ("Bibliothèque Lyon collections", "https://collections.bm-lyon.fr")]:
        print(f"  {nom} : accueil {statut(base + '/')}")
        try:
            r = lire(base + "/robots.txt", nav=True, timeout=30)
            print("    robots.txt :", " | ".join(x for x in r.split("\n") if x.strip() and not x.startswith("#"))[:260])
        except Exception as e:  # noqa: BLE001
            print("    robots.txt : échec", type(e).__name__)
        try:
            h = lire(base + "/", nav=True, timeout=30)
            mots = [m for m in ("iiif", "oai", "api", "ocr", "plein texte", "texte intégral", "recherche", "gallica", "journaux", "titres de presse") if m in h.lower()]
            ti = re.search(r"<title>(.*?)</title>", h, re.S)
            print("    titre :", (ti.group(1).strip()[:90] if ti else "?"), "· mots repérés :", ", ".join(mots))
        except Exception as e:  # noqa: BLE001
            print("    accueil : échec", type(e).__name__)
        time.sleep(1)


def idee6():
    T("6. Photos d'époque en France — Europeana")
    base = "https://api.europeana.eu/record/v2/search.json?wskey=api2demo&profile=rich&reusability=open&qf=pl_wgs84_pos_lat:*"
    for nom, q in [("France, images 1880-1950", 'TYPE:IMAGE AND YEAR:[1880 TO 1950] AND COUNTRY:france'),
                   ("France, cartes postales", 'TYPE:IMAGE AND YEAR:[1880 TO 1950] AND COUNTRY:france AND (what:"carte postale" OR what:postcard OR "carte postale")'),
                   ("lieu = France (tous pays fournisseurs)", 'TYPE:IMAGE AND YEAR:[1880 TO 1950] AND where:France'),
                   ("Paris", 'TYPE:IMAGE AND YEAR:[1880 TO 1950] AND where:Paris'),
                   ("Lyon", 'TYPE:IMAGE AND YEAR:[1880 TO 1950] AND where:Lyon'),
                   ("photographies en français", 'TYPE:IMAGE AND YEAR:[1880 TO 1950] AND LANGUAGE:fr AND what:photograph*')]:
        try:
            d = lire(base + "&rows=8&query=" + urllib.parse.quote(q), json_=True)
            print(f"  {nom} : {d.get('totalResults')}", flush=True)
            for it in d.get("items", [])[:8]:
                print(f"    ex. {(it.get('year') or ['?'])[0]} · {(it.get('dataProvider') or ['?'])[0][:35]} · {(it.get('title') or [''])[0][:80]}")
        except Exception as e:  # noqa: BLE001
            print(f"  {nom} : échec {type(e).__name__}")
        time.sleep(1)
    T("6 bis. Photos d'époque — Wikimedia Commons (catégories de cartes postales anciennes de France)")
    for cat in ["Old postcards of France", "Postcards of Paris", "Postcards of Lyon", "Old postcards of Marseille",
                "Photochrom pictures of France", "Agence Rol", "Photographs by Eugène Atget"]:
        try:
            d = lire("https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=categoryinfo&titles=" + urllib.parse.quote("Category:" + cat), json_=True)
            ci = next(iter(d["query"]["pages"].values())).get("categoryinfo", {})
            print(f"  {cat:36} fichiers {ci.get('files')} · sous-catégories {ci.get('subcats')}")
        except Exception as e:  # noqa: BLE001
            print(f"  {cat:36} échec {type(e).__name__}")
        time.sleep(1)
    print("  Wikidata — images Commons avec lieu représenté placé et date avant 1950 : (voir comptage)")


def idee16():
    T("16. Événements GDELT (lieux déjà placés)")
    try:
        try:
            lu = lire("https://storage.googleapis.com/data.gdeltproject.org/gdeltv2/lastupdate-translation.txt")
        except Exception:  # noqa: BLE001
            lu = lire("http://data.gdeltproject.org/gdeltv2/lastupdate-translation.txt")
        nom = [x.split()[-1] for x in lu.split("\n") if "export" in x][0].rsplit("/", 1)[1]
        u = "https://storage.googleapis.com/download/storage/v1/b/data.gdeltproject.org/o/" + urllib.parse.quote("gdeltv2/" + nom, safe="") + "?alt=media"
        z = zipfile.ZipFile(io.BytesIO(lire(u, brut=True)))
        lignes = list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode("utf-8", "replace")), delimiter="\t"))
        def site(l):
            try:
                return l[60].split("/")[2]
            except Exception:  # noqa: BLE001
                return ""
        fr = [l for l in lignes if len(l) > 60 and site(l).endswith(".fr")]
        place = [l for l in fr if l[56] and l[57]]
        ville = [l for l in place if l[51] in ("3", "4")]
        print(f"  fichier {nom} : {len(lignes)} événements ; {len(fr)} de sites .fr ; {len(place)} placés ; {len(ville)} placés à la ville")
        vus = set()
        for l in ville:
            if l[60] in vus:
                continue
            vus.add(l[60])
            print(f"  ex. {l[52][:40]} · {l[60][:95]}")
            if len(vus) >= 12:
                break
        print(f"  articles .fr distincts placés à la ville : {len({l[60] for l in ville})}")
    except Exception as e:  # noqa: BLE001
        print("  échec", type(e).__name__, e)


def comptages():
    T("8 bis. Personnes célèbres avec lieu de naissance (comptage refait)")
    for s in (150, 100, 70):
        print(f"  ≥ {s} langues :", compte(f"SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wikibase:sitelinks ?s . FILTER(?s >= {s}) ?e wdt:P31 wd:Q5 ; wdt:P19 ?l . }}"), flush=True)
    T("13 bis. Jeux olympiques et Coupes du monde (comptage refait)")
    print("  JO (été + hiver) avec ville :", compte("SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE { VALUES ?c { wd:Q159821 wd:Q82414 } ?e wdt:P31 ?c ; wdt:P276 ?l . ?l wdt:P625 ?g }"))
    print("  Coupes du monde de football (éditions) :", compte("SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE { ?e wdt:P3450 wd:Q19317 }"))
    print("  finales de Coupe du monde avec stade placé :", compte("SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE { ?e wdt:P31 wd:Q1366722 ; wdt:P276 ?l . ?l wdt:P625 ?g }"))
    exemples("""SELECT ?l ?lieuL WHERE { VALUES ?c { wd:Q159821 wd:Q82414 } ?e wdt:P31 ?c ; wdt:P276 ?lieu ; rdfs:label ?l FILTER(lang(?l)='fr')
      ?lieu wdt:P625 ?g ; rdfs:label ?lieuL FILTER(lang(?lieuL)='fr') } LIMIT 6""", ["l", "lieuL"], 0)
    T("1 bis. Batailles et sièges datés au jour (Eddy : à garder)")
    print("  batailles + sièges avec jour précis, lieu et article FR :", compte(f"""SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ VALUES ?c {{ wd:Q178561 wd:Q188055 }} ?e wdt:P31 ?c ; p:P585/psv:P585 ?dv . ?dv wikibase:timePrecision ?p FILTER(?p >= 11)
      {{ ?e wdt:P625 ?g }} UNION {{ ?e wdt:P276/wdt:P625 ?g }} {ART} }}"""))


if __name__ == "__main__":
    print("RAPPORT-DEBUT")
    for f in (idee5, idee6, idee16, comptages):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            print("  ÉCHEC", f.__name__, type(e).__name__, e)
    print("RAPPORT-FIN")
