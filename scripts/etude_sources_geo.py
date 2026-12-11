"""Étude ponctuelle (11/12, demande d'Eddy) : autres sources de contenu pour GeoKiosk (géographie, histoire, actualité).
Lecture seule, rien n'est écrit dans la base : pour chaque source, ce qu'elle donnerait (nombre, exemples, accès).
Rapport imprimé entre RAPPORT-DEBUT et RAPPORT-FIN."""
import json
import re
import sys
import time
import urllib.parse
import urllib.request

UA = "STRILLO-etude/1.0 (https://strillo.fr ; contact@strillo.fr)"
NAV = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def lire(url, json_=False, nav=False, timeout=60, data=None, entetes=None):
    h = {"User-Agent": NAV if nav else UA, "Accept-Language": "fr"}
    h.update(entetes or {})
    req = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        t = r.read().decode("utf-8", "replace")
    return json.loads(t) if json_ else t


def sparql(q, timeout=70):
    u = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q)
    return lire(u, json_=True, timeout=timeout, entetes={"Accept": "application/sparql-results+json"})["results"]["bindings"]


def statut(url, nav=True):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": NAV if nav else UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, len(r.read())
    except urllib.error.HTTPError as e:
        return e.code, 0
    except Exception as e:  # noqa: BLE001
        return type(e).__name__, 0


def titre(s):
    print("\n=== " + s + " ===", flush=True)


def wikidata():
    titre("1. WIKIDATA — événements datés avec coordonnées")
    classes = {
        "Q178561": "bataille", "Q188055": "siège", "Q131569": "traité", "Q2020153": "conférence",
        "Q159821": "Jeux olympiques", "Q2627975": "cérémonie", "Q1656682": "événement", "Q132241": "festival",
        "Q2761147": "rencontre sportive", "Q1079023": "championnat", "Q24634210": "expédition", "Q7278": "parti (fondation)",
        "Q175331": "manifestation", "Q2001676": "exposition universelle", "Q57821": "fortification",
    }
    total = 0
    for q, nom in classes.items():
        req = f"""SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wdt:P31 wd:{q} .
          {{ ?e wdt:P625 ?c }} UNION {{ ?e wdt:P276/wdt:P625 ?c }}
          {{ ?e wdt:P585 ?d }} UNION {{ ?e wdt:P580 ?d }}
          ?a schema:about ?e ; schema:isPartOf <https://fr.wikipedia.org/> . }}"""
        try:
            n = int(sparql(req)[0]["n"]["value"])
            total += n
            print(f"  {nom:24} {n:6} (avec article Wikipédia FR)", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"  {nom:24} échec {type(e).__name__}", flush=True)
        time.sleep(2)
    print(f"  TOTAL (classes testées) ≈ {total}")
    # répartition des batailles et événements par siècle
    req = """SELECT ?s (COUNT(DISTINCT ?e) AS ?n) WHERE { VALUES ?cl { wd:Q178561 wd:Q188055 wd:Q131569 wd:Q2020153 wd:Q159821 wd:Q2001676 }
      ?e wdt:P31 ?cl . { ?e wdt:P625 ?c } UNION { ?e wdt:P276/wdt:P625 ?c }
      { ?e wdt:P585 ?d } UNION { ?e wdt:P580 ?d }
      ?a schema:about ?e ; schema:isPartOf <https://fr.wikipedia.org/> .
      BIND(FLOOR(YEAR(?d)/100)+1 AS ?s) } GROUP BY ?s ORDER BY ?s"""
    try:
        print("  par siècle :", ", ".join(f"{r['s']['value']}e {r['n']['value']}" for r in sparql(req)))
    except Exception as e:  # noqa: BLE001
        print("  par siècle : échec", type(e).__name__)
    req = """SELECT ?e ?l ?d ?lieuL WHERE { ?e wdt:P31 wd:Q178561 ; wdt:P585 ?d ; wdt:P276 ?lieu . ?lieu wdt:P625 ?c .
      ?e rdfs:label ?l FILTER(lang(?l)='fr') ?lieu rdfs:label ?lieuL FILTER(lang(?lieuL)='fr') } LIMIT 8"""
    try:
        for r in sparql(req):
            print(f"  ex. {r['d']['value'][:10]} · {r['l']['value']} · lieu : {r['lieuL']['value']}")
    except Exception as e:  # noqa: BLE001
        print("  exemples : échec", type(e).__name__)


def ephemerides():
    titre("2. WIKIPÉDIA — éphémérides « Ce jour-là »")
    tot, ex = 0, []
    for jour in ["11_décembre", "4_septembre", "14_juillet"]:
        try:
            t = lire("https://fr.wikipedia.org/w/index.php?action=raw&title=" + urllib.parse.quote(jour))
        except Exception as e:  # noqa: BLE001
            print("  ", jour, "échec", type(e).__name__)
            continue
        m = re.search(r"==\s*Événements\s*==(.*?)\n==\s*[^=]", t, re.S)
        bloc = m.group(1) if m else ""
        lignes = [x for x in bloc.splitlines() if x.startswith("*")]
        tot += len(lignes)
        ex += [re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", x)[:110] for x in lignes[:2]]
        print(f"  {jour.replace('_', ' ')} : {len(lignes)} événements listés", flush=True)
        time.sleep(1)
    print(f"  ≈ {tot // 3} par jour × 366 jours ≈ {tot // 3 * 366} lignes (lieu repérable dans ~1 sur 3 d'après la récolte des mois)")
    for x in ex:
        print("  ex.", x)


def commons():
    titre("3. WIKIMEDIA COMMONS — photos anciennes géolocalisées")
    for annee in [1900, 1920, 1940]:
        cat = f"Category:{annee} photographs"
        try:
            j = lire("https://commons.wikimedia.org/w/api.php?action=query&format=json&list=categorymembers&cmlimit=500"
                     "&cmtype=file&cmtitle=" + urllib.parse.quote(cat), json_=True)
            fichiers = [m["title"] for m in j["query"]["categorymembers"]]
            if not fichiers:
                cat = f"Category:Photographs taken in {annee}"
                j = lire("https://commons.wikimedia.org/w/api.php?action=query&format=json&list=categorymembers&cmlimit=500"
                         "&cmtype=file&cmtitle=" + urllib.parse.quote(cat), json_=True)
                fichiers = [m["title"] for m in j["query"]["categorymembers"]]
            geo = 0
            for i in range(0, min(len(fichiers), 200), 50):
                lot = "|".join(fichiers[i:i + 50])
                k = lire("https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=coordinates&titles="
                         + urllib.parse.quote(lot), json_=True)
                geo += sum(1 for p in k["query"]["pages"].values() if p.get("coordinates"))
                time.sleep(1)
            print(f"  {cat} : {len(fichiers)}+ fichiers lus, {geo} géolocalisés sur les {min(len(fichiers), 200)} premiers", flush=True)
        except Exception as e:  # noqa: BLE001
            print("  ", annee, "échec", type(e).__name__)
    # recherche plus large : photos géolocalisées d'avant 1950 (moteur de recherche Commons)
    try:
        j = lire("https://commons.wikimedia.org/w/api.php?action=query&format=json&list=search&srnamespace=6&srlimit=1"
                 "&srsearch=" + urllib.parse.quote('hasdata:coordinates incategory:"Old photographs of cities"'), json_=True)
        print("  « Old photographs of cities » géolocalisées :", j["query"]["searchinfo"]["totalhits"])
    except Exception as e:  # noqa: BLE001
        print("  recherche : échec", type(e).__name__)
    try:
        j = lire("https://commons.wikimedia.org/w/api.php?action=query&format=json&list=search&srnamespace=6&srlimit=1"
                 "&srsearch=" + urllib.parse.quote('hasdata:coordinates "carte postale"'), json_=True)
        print("  « carte postale » géolocalisées :", j["query"]["searchinfo"]["totalhits"])
    except Exception as e:  # noqa: BLE001
        print("  recherche cartes postales : échec", type(e).__name__)


def europeana():
    titre("4. EUROPEANA — images anciennes libres avec coordonnées")
    base = "https://api.europeana.eu/record/v2/search.json?wskey=api2demo&rows=3&profile=minimal"
    for q, nom in [("carte postale", "cartes postales"), ("photographie", "photographies"), ("*", "tout")]:
        u = (base + "&query=" + urllib.parse.quote(q) + "&reusability=open&qf=TYPE:IMAGE"
             + "&qf=" + urllib.parse.quote("YEAR:[1850 TO 1960]") + "&qf=" + urllib.parse.quote("pl_wgs84_pos_lat:[-90 TO 90]"))
        try:
            j = lire(u, json_=True)
            ex = "; ".join((it.get("title") or [""])[0][:60] for it in j.get("items", [])[:3])
            print(f"  {nom:16} {j.get('totalResults')} (libres, 1850-1960, géolocalisées) · ex. {ex}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"  {nom:16} échec {type(e).__name__}")
        time.sleep(1)


def presse_etrangere():
    titre("5. PRESSE FRANCOPHONE GRATUITE HORS DE FRANCE (après 1944 compris)")
    for nom, u in [
        ("Le Temps Archives (Journal de Genève, Gazette de Lausanne)", "https://www.letempsarchives.ch/"),
        ("Le Temps Archives — page d'un numéro", "https://www.letempsarchives.ch/page/JDG_1969_07_21/1"),
        ("e-newspaperarchives.ch (presse suisse)", "https://www.e-newspaperarchives.ch/?a=q&hs=1&r=1&results=1&txq=Apollo&e=-------fr-20--1--img-txIN--------0-----"),
        ("BAnQ numérique (Québec)", "https://numerique.banq.qc.ca/"),
        ("BAnQ recherche « Apollo »", "https://numerique.banq.qc.ca/rechercher?q=Apollo"),
        ("Belgicapress (KBR, Belgique)", "https://www.belgicapress.be/"),
        ("Luxembourg eluxemburgensia", "https://www.eluxemburgensia.lu/"),
        ("Chronicling America (États-Unis, anglais)", "https://chroniclingamerica.loc.gov/search/pages/results/?andtext=Lindbergh&date1=1927&date2=1927&dateFilterType=yearRange&format=json&rows=1"),
    ]:
        s, n = statut(u)
        print(f"  {nom:60} → {s} ({n} octets)", flush=True)
        time.sleep(1)
    for nom, u in [("Le Temps Archives", "https://www.letempsarchives.ch/robots.txt"), ("BAnQ", "https://numerique.banq.qc.ca/robots.txt"),
                   ("Belgicapress", "https://www.belgicapress.be/robots.txt")]:
        try:
            t = lire(u, nav=True, timeout=30)
            print(f"  robots.txt {nom} : " + " | ".join(l.strip() for l in t.splitlines() if l.strip()[:8] in ("Disallow", "User-age", "Crawl-de"))[:300])
        except Exception as e:  # noqa: BLE001
            print(f"  robots.txt {nom} : {type(e).__name__}")


def nasa():
    titre("6. VUE DU CIEL — NASA Earth Observatory « Image of the Day »")
    for u in ["https://earthobservatory.nasa.gov/feeds/image-of-the-day.rss", "https://science.nasa.gov/earth/earth-observatory/feed/"]:
        try:
            t = lire(u, nav=True)
            items = re.findall(r"<item>.*?<title>(.*?)</title>", t, re.S)
            print(f"  {u} : {len(items)} images dans le flux · ex. " + " ; ".join(i.strip()[:50] for i in items[:4]), flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"  {u} : {type(e).__name__}")
    s, n = statut("https://remonterletemps.ign.fr/")
    print(f"  IGN Remonter le temps : {s}")
    s, n = statut("https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetCapabilities")
    print(f"  IGN Géoplateforme (photos aériennes anciennes, service ouvert) : {s} ({n} octets)")


def patrimoine():
    titre("7. PATRIMOINE — UNESCO et monuments historiques (Mérimée)")
    try:
        t = lire("https://whc.unesco.org/fr/list/xml/", nav=True)
        n = len(re.findall(r"<row>", t))
        coord = len(re.findall(r"<latitude>[-0-9.]+</latitude>", t))
        print(f"  UNESCO patrimoine mondial : {n} sites, {coord} avec coordonnées")
    except Exception as e:  # noqa: BLE001
        print("  UNESCO :", type(e).__name__)
    for ds in ["liste-des-immeubles-proteges-au-titre-des-monuments-historiques", "immeubles-proteges-au-titre-des-monuments-historiques"]:
        try:
            j = lire(f"https://data.culture.gouv.fr/api/explore/v2.1/catalog/datasets/{ds}/records?limit=2", json_=True)
            print(f"  Mérimée ({ds}) : {j.get('total_count')} monuments · champs : {', '.join(list(j['results'][0].keys())[:12])}")
            break
        except Exception as e:  # noqa: BLE001
            print(f"  Mérimée ({ds}) : {type(e).__name__}")


def ina():
    titre("8. ARCHIVES AUDIOVISUELLES — INA, Lumni")
    for nom, u in [("INA (ina.fr)", "https://www.ina.fr/"), ("INA Jalons", "https://fresques.ina.fr/jalons/accueil"),
                   ("Lumni", "https://www.lumni.fr/")]:
        s, n = statut(u)
        print(f"  {nom:22} → {s}")
    print("  (pas d'API ouverte connue : liens « À lire / à voir » seulement)")


def gallica_images():
    titre("9. GALLICA — cartes postales et photographies (indication)")
    s, n = statut("https://gallica.bnf.fr/services/engine/search/sru?operation=searchRetrieve&version=1.2&query=" +
                  urllib.parse.quote('(dc.type all "image") and (gallica all "carte postale")'))
    print(f"  Recherche Gallica depuis une machine GitHub : {s} (attendu : refus, à faire depuis le PC d'Eddy)")


if __name__ == "__main__":
    print("RAPPORT-DEBUT", flush=True)
    for f in [wikidata, ephemerides, commons, europeana, presse_etrangere, nasa, patrimoine, ina, gallica_images]:
        try:
            f()
        except Exception as e:  # noqa: BLE001
            print("  section en échec :", type(e).__name__, e)
    print("\nRAPPORT-FIN", flush=True)
    sys.exit(0)
