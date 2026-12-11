"""Étude ponctuelle (11/12, choix d'Eddy après le tableau des 18 idées) : contenus possibles pour GeoKiosk.
Idées retenues : 1, 2, 3, 5, 6, 8, 9, 10, 12, 13, 15, 16, 17, 18. Pour chacune : quantité, qualité, et s'il y a
« quelque chose à lire » après la réponse (début de l'article Wikipédia). Lecture seule, la base du jeu n'est pas lue.
Rapport entre RAPPORT-DEBUT et RAPPORT-FIN."""
import csv
import io
import json
import time
import urllib.parse
import urllib.request
import zipfile

UA = "STRILLO-etude/1.0 (https://strillo.fr ; contact@strillo.fr)"
NAV = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def lire(url, json_=False, nav=False, timeout=60, brut=False):
    h = {"User-Agent": NAV if nav else UA, "Accept-Language": "fr", "Accept": "application/sparql-results+json, */*"}
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
        b = r.read()
    if brut:
        return b
    t = b.decode("utf-8", "replace")
    return json.loads(t) if json_ else t


def sparql(q, timeout=80):
    u = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q)
    time.sleep(1.5)
    return lire(u, json_=True, timeout=timeout)["results"]["bindings"]


def compte(q):
    try:
        return int(sparql(q)[0]["n"]["value"])
    except Exception as e:  # noqa: BLE001
        return f"échec {type(e).__name__}"


def statut(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": NAV}), timeout=30) as r:
            return r.status, len(r.read())
    except urllib.error.HTTPError as e:
        return e.code, 0
    except Exception as e:  # noqa: BLE001
        return type(e).__name__, 0


def resume(titre_fr):
    """Début de l'article Wikipédia FR (ce que le joueur lirait après sa réponse)."""
    try:
        d = lire("https://fr.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(titre_fr.replace(" ", "_")), json_=True)
        return (d.get("extract") or "")[:220]
    except Exception as e:  # noqa: BLE001
        return f"(échec {type(e).__name__})"


def T(s):
    print("\n=== " + s + " ===", flush=True)


def exemples(q, champs, n_lire=3):
    try:
        rs = sparql(q)
    except Exception as e:  # noqa: BLE001
        print("  exemples : échec", type(e).__name__)
        return
    for i, r in enumerate(rs):
        print("  ex. " + " · ".join(r[c]["value"][:60] for c in champs if c in r))
        if i < n_lire and "art" in r:
            print("      À LIRE : " + resume(urllib.parse.unquote(r["art"]["value"].rsplit("/", 1)[1])))


ART = "?art schema:about ?e ; schema:isPartOf <https://fr.wikipedia.org/> ."
GEO = "{ ?e wdt:P625 ?c } UNION { ?e wdt:P276/wdt:P625 ?c }"


def idee1():
    T("1. Événements historiques (Wikidata), hors batailles")
    cl = {"Q131569": "traité", "Q2001676": "exposition universelle", "Q159821": "Jeux olympiques", "Q2020153": "conférence",
          "Q175331": "manifestation", "Q124734": "révolte / émeute", "Q273120": "soulèvement", "Q1190554": "événement (occurrence)",
          "Q3839081": "catastrophe", "Q8016240": "élection", "Q2223653": "inauguration", "Q1371150": "tremblement (séisme)"}
    for q, nom in cl.items():
        n = compte(f"SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wdt:P31 wd:{q} . {GEO} {{ ?e wdt:P585 ?d }} UNION {{ ?e wdt:P580 ?d }} {ART} }}")
        print(f"  {nom:26} {n}", flush=True)
    n = compte(f"""SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wdt:P31/wdt:P279* wd:Q1656682 ; wdt:P585 ?d . {GEO} {ART}
      FILTER NOT EXISTS {{ ?e wdt:P31/wdt:P279* wd:Q178561 }} }}""")
    print(f"  TOUS événements datés au jour, avec lieu et article FR, sans batailles : {n}")
    exemples(f"""SELECT ?e ?l ?d ?art WHERE {{ ?e wdt:P31 wd:Q131569 ; wdt:P585 ?d ; rdfs:label ?l FILTER(lang(?l)='fr') {GEO} {ART} }} LIMIT 5""",
             ["d", "l"])


def idee2():
    T("2. « Ce jour-là » — éphémérides Wikipédia (12 jours testés)")
    jours = ["1 janvier", "14 février", "1 mai", "6 juin", "14 juillet", "15 août", "11 septembre", "3 octobre",
             "11 novembre", "9 novembre", "11 décembre", "25 décembre"]
    tot = 0
    for j in jours:
        t = j.replace("1 ", "1er ", 1) if j.startswith("1 ") else j
        try:
            d = lire("https://fr.wikipedia.org/w/api.php?action=parse&format=json&prop=wikitext&page=" + urllib.parse.quote(t), json_=True)
            w = d["parse"]["wikitext"]["*"]
            ev = w.split("== Événements ==")[1].split("\n== ")[0] if "== Événements ==" in w else ""
            lignes = [x for x in ev.split("\n") if x.startswith("*")]
            tot += len(lignes)
            print(f"  {t:14} {len(lignes)} événements · ex. {lignes[len(lignes)//2][:110] if lignes else '-'}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"  {t:14} échec {type(e).__name__}")
        time.sleep(1)
    print(f"  moyenne ≈ {tot/len(jours):.0f} par jour (avant tri des lieux)")


def idee5():
    T("5. Presse régionale ancienne numérisée (accès depuis une machine)")
    for nom, u in [("Numelyo (Lyon)", "https://numelyo.bm-lyon.fr/"), ("Numelyo robots", "https://numelyo.bm-lyon.fr/robots.txt"),
                   ("Lectura Plus", "https://www.lectura.plus/Presse/"), ("Lectura robots", "https://www.lectura.plus/robots.txt"),
                   ("Kiosque lorrain", "https://kiosque-lorrain.fr/"), ("Presse locale ancienne BnF", "https://presselocaleancienne.bnf.fr/"),
                   ("Rosalis (Toulouse)", "https://rosalis.bibliotheque.toulouse.fr/"), ("Bibliothèque numérique Bordeaux", "https://selene.bordeaux.fr/"),
                   ("Pireneas", "https://www.pireneas.fr/"), ("Limédia kiosque", "https://kiosque.limedia.fr/"),
                   ("RetroNews", "https://www.retronews.fr/")]:
        print(f"  {nom:32} {statut(u)}", flush=True)
        time.sleep(1)
    try:
        print("  Lectura robots.txt :", lire("https://www.lectura.plus/robots.txt", nav=True)[:300].replace("\n", " | "))
    except Exception as e:  # noqa: BLE001
        print("  Lectura robots.txt : échec", type(e).__name__)


def idee6():
    T("6. Photos d'époque — Europeana, qualité de 30 exemples")
    u = ("https://api.europeana.eu/record/v2/search.json?wskey=api2demo&rows=30&profile=rich&reusability=open"
         "&query=" + urllib.parse.quote("TYPE:IMAGE AND YEAR:[1880 TO 1950] AND (what:postcard OR what:\"carte postale\")")
         + "&qf=pl_wgs84_pos_lat:*")
    try:
        d = lire(u, json_=True)
        print("  total :", d.get("totalResults"))
        bons = 0
        for it in d.get("items", []):
            t = (it.get("title") or [""])[0][:80]
            yr = (it.get("year") or ["?"])[0]
            pays = (it.get("country") or ["?"])[0]
            lieu = (it.get("edmPlaceLabelLangAware", {}) or {}).get("def", [""])[0] if isinstance(it.get("edmPlaceLabelLangAware"), dict) else ""
            if t and yr != "?":
                bons += 1
            print(f"  ex. {yr} · {pays} · {t} · lieu : {lieu[:30]}")
        print(f"  avec titre et année : {bons}/30")
    except Exception as e:  # noqa: BLE001
        print("  échec", type(e).__name__)


def idee8():
    T("8. « Où est né… ? » — personnes célèbres (Wikidata)")
    for seuil in (40, 80, 150):
        n = compte(f"""SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wdt:P31 wd:Q5 ; wdt:P19 ?lieu ; wikibase:sitelinks ?s . ?lieu wdt:P625 ?c .
          {ART} FILTER(?s >= {seuil}) }}""")
        print(f"  célèbres (≥ {seuil} langues Wikipédia) : {n}", flush=True)
    exemples(f"""SELECT ?e ?l ?lieuL ?art WHERE {{ ?e wdt:P31 wd:Q5 ; wdt:P19 ?lieu ; wikibase:sitelinks ?s ; rdfs:label ?l FILTER(lang(?l)='fr')
      ?lieu wdt:P625 ?c ; rdfs:label ?lieuL FILTER(lang(?lieuL)='fr') {ART} FILTER(?s >= 150) }} LIMIT 6""", ["l", "lieuL"])


def idee9():
    T("9. « Où a été peint ce tableau ? » (Wikidata : tableau qui représente un lieu)")
    n = compte(f"""SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wdt:P31 wd:Q3305213 ; wdt:P180 ?lieu . ?lieu wdt:P625 ?c .
      ?lieu wdt:P31/wdt:P279* wd:Q486972 . {ART} }}""")
    print(f"  tableaux avec article FR qui représentent une localité : {n}")
    n2 = compte("""SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE { ?e wdt:P31 wd:Q3305213 ; wdt:P180 ?lieu . ?lieu wdt:P625 ?c .
      ?lieu wdt:P31/wdt:P279* wd:Q486972 . ?e wdt:P18 ?img }""")
    print(f"  … sans exiger d'article FR, mais avec image libre : {n2}")
    exemples(f"""SELECT ?e ?l ?lieuL ?art WHERE {{ ?e wdt:P31 wd:Q3305213 ; wdt:P180 ?lieu ; rdfs:label ?l FILTER(lang(?l)='fr')
      ?lieu wdt:P625 ?c ; rdfs:label ?lieuL FILTER(lang(?lieuL)='fr') . ?lieu wdt:P31/wdt:P279* wd:Q486972 . {ART} }} LIMIT 6""", ["l", "lieuL"])


def idee10():
    T("10. Lieux de tournage — grands films (Wikidata)")
    for seuil in (40, 70):
        n = compte(f"""SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wdt:P31 wd:Q11424 ; wdt:P915 ?lieu ; wikibase:sitelinks ?s .
          ?lieu wdt:P625 ?c . {ART} FILTER(?s >= {seuil}) }}""")
        print(f"  films (≥ {seuil} langues) avec un lieu de tournage placé : {n}", flush=True)
    exemples(f"""SELECT ?e ?l ?lieuL ?art WHERE {{ ?e wdt:P31 wd:Q11424 ; wdt:P915 ?lieu ; wikibase:sitelinks ?s ; rdfs:label ?l FILTER(lang(?l)='fr')
      ?lieu wdt:P625 ?c ; rdfs:label ?lieuL FILTER(lang(?lieuL)='fr') {ART} FILTER(?s >= 70) }} LIMIT 8""", ["l", "lieuL"], 2)


def idee12():
    T("12. Anciens noms de villes (Wikidata : nom officiel avec date de fin)")
    n = compte(f"""SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wdt:P31/wdt:P279* wd:Q515 ; p:P1448 ?st . ?st pq:P582 ?fin .
      ?e wdt:P625 ?c . {ART} }}""")
    print(f"  villes avec un ancien nom officiel daté : {n}")
    exemples(f"""SELECT ?e ?l ?ancien ?fin ?art WHERE {{ ?e wdt:P31/wdt:P279* wd:Q515 ; wikibase:sitelinks ?s ; p:P1448 ?st ; rdfs:label ?l FILTER(lang(?l)='fr')
      ?st ps:P1448 ?ancien ; pq:P582 ?fin . ?e wdt:P625 ?c . {ART} FILTER(?s >= 80) }} LIMIT 8""", ["ancien", "fin", "l"], 2)


def idee13():
    T("13. Sport et histoire")
    for nom, q in [("Jeux olympiques (éditions)", "Q159821"), ("Coupes du monde FIFA", "Q19317"),
                   ("Tours de France (éditions)", "Q33881")]:
        n = compte(f"SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wdt:P31/wdt:P279* wd:{q} . {ART} }}")
        print(f"  {nom:28} {n}", flush=True)
    n = compte(f"""SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wdt:P361/wdt:P31 wd:Q33881 . {{ ?e wdt:P1444 ?l }} UNION {{ ?e wdt:P1427 ?l }} ?l wdt:P625 ?c . {ART} }}""")
    print(f"  étapes du Tour avec ville de départ/arrivée placée : {n}")


def idee15():
    T("15. Patrimoine (UNESCO, Mérimée)")
    print("  UNESCO, avec article FR :", compte(f"SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wdt:P1435 wd:Q9259 ; wdt:P625 ?c . {ART} }}"))
    print("  Mérimée (monuments historiques) avec coordonnées :", compte("SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE { ?e wdt:P380 ?m ; wdt:P625 ?c }"))
    print("  … et avec article FR :", compte(f"SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {{ ?e wdt:P380 ?m ; wdt:P625 ?c . {ART} }}"))
    exemples(f"""SELECT ?e ?l ?art WHERE {{ ?e wdt:P1435 wd:Q9259 ; wdt:P625 ?c ; wikibase:sitelinks ?s ; rdfs:label ?l FILTER(lang(?l)='fr') {ART} FILTER(?s>=60) }} LIMIT 4""", ["l"])


def idee16():
    T("16. Base d'événements GDELT (lieux déjà placés) — dernier fichier")
    try:
        last = lire("http://data.gdeltproject.org/gdeltv2/lastupdate-translation.txt").split("\n")[0].split()[-1]
        z = zipfile.ZipFile(io.BytesIO(lire(last, brut=True)))
        txt = z.read(z.namelist()[0]).decode("utf-8", "replace")
        lignes = list(csv.reader(io.StringIO(txt), delimiter="\t"))
        fr = [l for l in lignes if len(l) > 60 and (".fr/" in l[60] or l[60].split("/")[2:3] and l[60].split("/")[2].endswith(".fr"))]
        place = [l for l in fr if l[56] and l[57]]
        print(f"  fichier {last.rsplit('/',1)[1]} : {len(lignes)} événements, {len(fr)} venant de sites .fr, {len(place)} placés")
        for l in place[:8]:
            print(f"  ex. lieu : {l[52][:45]} ({l[53]}) · {l[60][:80]}")
    except Exception as e:  # noqa: BLE001
        print("  échec", type(e).__name__, e)


def idee17():
    T("17. Portail Actualités de Wikipédia")
    for t in ["Portail:Actualité", "Wikipédia:Actualités", "Portail:Actualité/Décembre 2026", "Décembre 2026"]:
        try:
            d = lire("https://fr.wikipedia.org/w/api.php?action=parse&format=json&prop=wikitext&page=" + urllib.parse.quote(t), json_=True)
            w = d.get("parse", {}).get("wikitext", {}).get("*", "")
            lignes = [x for x in w.split("\n") if x.startswith("*")]
            print(f"  {t:34} {'existe' if w else 'absent'} · {len(lignes)} lignes « * »" + (f" · ex. {lignes[0][:100]}" if lignes else ""), flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"  {t:34} échec {type(e).__name__}")
        time.sleep(1)


def idee18():
    T("18. INA et Lumni (liens « À lire »)")
    for nom, u in [("INA recherche", "https://www.ina.fr/recherche?q=mur%20de%20berlin"), ("INA robots", "https://www.ina.fr/robots.txt"),
                   ("Lumni recherche", "https://www.lumni.fr/recherche?query=mur%20de%20berlin"), ("Lumni robots", "https://www.lumni.fr/robots.txt"),
                   ("INA sitemap", "https://www.ina.fr/sitemap.xml")]:
        print(f"  {nom:20} {statut(u)}", flush=True)
        time.sleep(1)
    print("  Wikidata — éléments avec un identifiant INA (vidéo / personne) :",
          compte("SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE { ?p wdt:P31 wd:Q19847637 ; rdfs:label ?pl FILTER(lang(?pl)='en' && CONTAINS(LCASE(?pl), 'ina')) . ?p wikibase:directClaim ?dc . ?e ?dc ?v }"))


def idee3():
    T("3. « La une d'il y a 100 ans » (Gallica)")
    print("  Gallica refuse les machines GitHub (étude du 11/12) : à faire depuis le navigateur du PC d'Eddy, comme la recherche d'articles.")
    print("  Statut ici :", statut("https://gallica.bnf.fr/services/Issues?ark=ark:/12148/cb34419111x/date&date=1926"))


if __name__ == "__main__":
    print("RAPPORT-DEBUT")
    for f in (idee1, idee2, idee3, idee5, idee6, idee8, idee9, idee10, idee12, idee13, idee15, idee16, idee17, idee18):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            print("  ÉCHEC de la section", f.__name__, type(e).__name__, e)
    print("RAPPORT-FIN")
