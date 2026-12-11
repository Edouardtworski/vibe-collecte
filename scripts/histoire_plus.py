#!/usr/bin/env python3
"""Réserve GeoKiosk, suite (11/12, décision d'Eddy : « fais tout, ne te limite pas » après les deux études de contenus).
Ne touche ni le jeu ni la base : fabrique deux fichiers déposés dans la release « histoire », lus par histoire.py publier.

  · wd-evenements.json.gz : événements de Wikidata (batailles, sièges, traités, révoltes, expositions…) avec une date, un lieu
    placé et un article Wikipédia en français ; la phrase à deviner = début de l'article, lieu masqué ; rangés dans les époques ;
  · wd-themes.json.gz : modes sans époque — « Où est né… ? » (personnes très connues), anciens noms de villes, patrimoine
    mondial, sport (étapes du Tour de France, Jeux olympiques), tableaux d'un lieu. Chaque manche a un article à lire ensuite.
Une manche = {date, lieu, pays, lat, lon, titre, masque, source: « wikidata », url (article), k, n (langues de Wikipédia),
theme (modes sans époque)}."""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from histoire import ecrire                        # noqa: E402
from presse import norm                            # noqa: E402

UA = "STRILLO-GeoKiosk/1.0 (https://strillo.fr ; contact@strillo.fr)"
FR = "schema:isPartOf <https://fr.wikipedia.org/>"


def lire(url, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/sparql-results+json, application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def sparql(q, essais=3):
    for k in range(essais):
        try:
            time.sleep(2)
            return lire("https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q))["results"]["bindings"]
        except Exception as e:  # noqa: BLE001
            print(f"    requête : essai {k + 1} raté ({type(e).__name__})", flush=True)
            time.sleep(15 * (k + 1))
    return None


def v(r, c):
    return r[c]["value"] if c in r else ""


def point(wkt):
    m = re.match(r"Point\(([-0-9.eE]+) ([-0-9.eE]+)\)", wkt or "")
    return (round(float(m.group(2)), 4), round(float(m.group(1)), 4)) if m else None


def jour(d, prec):
    """Date Wikidata → AAAA-MM-JJ, AAAA-MM ou AAAA selon la précision ; rien avant l'an 1."""
    m = re.match(r"^(\d{4})-(\d\d)-(\d\d)", d or "")
    if not m or int(m.group(1)) < 1:
        return ""
    p = int(prec or 9)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if p >= 11 else f"{m.group(1)}-{m.group(2)}" if p == 10 else m.group(1) if p == 9 else ""


def extraits(titres):
    """Début de l'article Wikipédia (2 phrases) pour chaque titre, 20 par appel."""
    out, titres = {}, sorted(set(titres))
    for k in range(0, len(titres), 20):
        lot = titres[k:k + 20]
        u = ("https://fr.wikipedia.org/w/api.php?action=query&format=json&prop=extracts&exintro=1&explaintext=1&exsentences=2"
             "&exlimit=20&redirects=1&titles=" + urllib.parse.quote("|".join(lot)))
        try:
            d = lire(u, 60).get("query", {})
        except Exception as e:  # noqa: BLE001
            print("    extraits : lot raté", type(e).__name__, flush=True)
            time.sleep(5)
            continue
        vers = {x["from"]: x["to"] for x in d.get("normalized", []) + d.get("redirects", [])}
        pages = {p.get("title"): (p.get("extract") or "").strip() for p in d.get("pages", {}).values()}
        for t in lot:
            c = vers.get(t, t)
            c = vers.get(c, c)
            if pages.get(c):
                out[t] = pages[c]
        time.sleep(0.3)
        if k % 1000 == 0:
            print(f"    extraits {k}/{len(titres)}", flush=True)
    return out


def court(x, n=260):
    x = re.sub(r"\s+", " ", re.sub(r"\[[^\]]{0,12}\]", "", x or "")).strip()
    x = re.sub(r"\s*\((?:[^()]|\([^()]*\))*\)", "", x) if len(x) > n else x     # trop long : sans les parenthèses
    if len(x) <= n:
        return x
    c = x[:n]
    p = max(c.rfind(". "), c.rfind(" ; "))
    return c[:p + 1] if p > 120 else c[:c.rfind(" ")] + "…"


def masquer(texte, *noms):
    m = texte
    for nom in sorted({n for n in noms if n and len(n) >= 3}, key=len, reverse=True):
        m = re.sub(r"(?<![\w{])" + re.escape(nom) + r"(?![\w}])", "{X}", m, flags=re.I)
    return m


def titre_art(u):
    return urllib.parse.unquote(u.rsplit("/wiki/", 1)[-1]).replace("_", " ")


PREFIXE = re.compile(r"^(?:première |premier |seconde |deuxième |troisième |[0-9]+e |[0-9]+re )?(?:bataille|siège|siege|traité|traite|paix|"
                     r"prise|sac|combat|combats|capitulation|révolte|revolte|soulèvement|insurrection|émeutes?|exposition universelle|"
                     r"exposition internationale|exposition|conférence|congrès|convention|accords?|armistice|édit|pacte|trêve|"
                     r"bataille navale|défense|libération|chute|incendie|massacre|raid|opération|offensive|débarquement)\s+"
                     r"(?:navale?\s+)?(?:de la |de l['’]|du |des |de |d['’]|sur |à |au |aux )", re.I)

CLASSES = ["Q178561", "Q188055", "Q131569", "Q625298", "Q124734", "Q273120", "Q2001676", "Q175331", "Q2223653", "Q1261499",
           "Q13418847", "Q2020153"]


def evenements(seuil=6):
    lignes, vus = [], set()
    noms = {}
    r = sparql("SELECT ?c ?l WHERE { VALUES ?c { " + " ".join("wd:" + c for c in CLASSES) + " } ?c rdfs:label ?l FILTER(lang(?l)='fr') }")
    for x in r or []:
        noms[v(x, "c").rsplit("/", 1)[-1]] = v(x, "l")
    for cl in CLASSES:
        q = f"""SELECT ?e ?art ?nom ?s ?d ?prec ?lieuL ?c1 ?c2 ?paysL ?paysE WHERE {{
          ?e wdt:P31 wd:{cl} ; wikibase:sitelinks ?s . FILTER(?s >= {seuil})
          ?art schema:about ?e ; {FR} ; schema:name ?nom .
          {{ ?e p:P585/psv:P585 ?dv }} UNION {{ ?e p:P580/psv:P580 ?dv }}
          ?dv wikibase:timeValue ?d ; wikibase:timePrecision ?prec .
          OPTIONAL {{ ?e wdt:P625 ?c1 }}
          OPTIONAL {{ ?e wdt:P17 ?pe . ?pe rdfs:label ?paysE FILTER(lang(?paysE)='fr') }}
          OPTIONAL {{ ?e wdt:P276 ?lieu . ?lieu rdfs:label ?lieuL FILTER(lang(?lieuL)='fr')
                     OPTIONAL {{ ?lieu wdt:P625 ?c2 }}
                     OPTIONAL {{ ?lieu wdt:P17 ?p . ?p rdfs:label ?paysL FILTER(lang(?paysL)='fr') }} }} }}"""
        r = sparql(q)
        n0 = len(lignes)
        for x in r or []:
            e = v(x, "e")
            pt = point(v(x, "c1")) or point(v(x, "c2"))
            d = jour(v(x, "d"), v(x, "prec"))
            if e in vus or not pt or not d:
                continue
            vus.add(e)
            nom = v(x, "nom")
            lieu = v(x, "lieuL") or re.sub(r"\s*\(.*\)$", "", PREFIXE.sub("", nom)).strip()
            if not lieu or lieu[:1].islower() or len(lieu) > 40:
                continue
            lignes.append({"date": d, "lieu": lieu, "pays": v(x, "paysL") or v(x, "paysE"), "lat": pt[0], "lon": pt[1], "nom": nom,
                           "url": v(x, "art"), "n": int(v(x, "s") or 0), "k": "evt", "classe": noms.get(cl, cl), "source": "wikidata"})
        print(f"  {noms.get(cl, cl):32} {cl:10} {'échec' if r is None else len(lignes) - n0}", flush=True)
    ex = extraits([titre_art(x["url"]) for x in lignes])
    out = []
    for x in lignes:
        nom = x.pop("nom")
        t = court(ex.get(titre_art(x["url"])) or "")
        if len(t) < 50:
            t = nom[:1].upper() + nom[1:] + "."
        court_lieu = re.sub(r"\s*\(.*\)$", "", x["lieu"])
        x["titre"] = t
        x["masque"] = masquer(t, x["lieu"], court_lieu, re.sub(r"\s*\(.*\)$", "", PREFIXE.sub("", nom)).strip())
        out.append(x)
    par = {}
    for x in out:
        par[x["classe"]] = par.get(x["classe"], 0) + 1
    print("  événements :", len(out), par, flush=True)
    for x in out[:6] + out[len(out) // 2:len(out) // 2 + 6]:
        print("   ex.", x["date"], "·", x["lieu"], "·", x["pays"], "·", x["masque"][:150], flush=True)
    return out


def naissances():
    r = None
    for seuil in (110, 140, 180):
        q = f"""SELECT ?e ?art ?nom ?s ?d ?prec ?lieuL ?c ?paysL ?desc WHERE {{
          hint:Query hint:optimizer "None" .
          ?e wikibase:sitelinks ?s . hint:Prior hint:rangeSafe true . FILTER(?s >= {seuil})
          ?e wdt:P31 wd:Q5 ; wdt:P19 ?lieu .
          ?e p:P569/psv:P569 ?dv . ?dv wikibase:timeValue ?d ; wikibase:timePrecision ?prec .
          ?lieu wdt:P625 ?c ; rdfs:label ?lieuL FILTER(lang(?lieuL)='fr')
          OPTIONAL {{ ?lieu wdt:P17 ?p . ?p rdfs:label ?paysL FILTER(lang(?paysL)='fr') }}
          ?art schema:about ?e ; {FR} ; schema:name ?nom .
          OPTIONAL {{ ?e schema:description ?desc FILTER(lang(?desc)='fr') }} }}"""
        r = sparql(q, 2)
        print(f"  personnes ≥ {seuil} langues :", "échec" if r is None else len(r), flush=True)
        if r:
            break
    out, vus = [], set()
    for x in r or []:
        pt, d = point(v(x, "c")), jour(v(x, "d"), v(x, "prec"))
        nom = re.sub(r"\s*\(.*\)$", "", v(x, "nom"))
        if v(x, "e") in vus or not pt or not d:
            continue
        vus.add(v(x, "e"))
        desc = v(x, "desc")
        t = f"Où est né(e) {nom}" + (f", {desc}" if desc and len(desc) < 90 else "") + " ?"
        out.append({"date": d, "lieu": v(x, "lieuL"), "pays": v(x, "paysL"), "lat": pt[0], "lon": pt[1], "titre": t,
                    "masque": masquer(t, v(x, "lieuL")), "source": "wikidata", "url": v(x, "art"), "n": int(v(x, "s") or 0),
                    "k": "naissance", "theme": "naissances"})
    return out


LATIN = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿĀ-ž' .\-]+$")


def anciens_noms():
    q = f"""SELECT ?e ?art ?nom ?s ?ancien ?fin ?c ?paysL WHERE {{
      ?e p:P1448 ?st . ?st ps:P1448 ?ancien ; pq:P582 ?fin .
      ?e wdt:P31/wdt:P279* wd:Q515 ; wdt:P625 ?c ; wikibase:sitelinks ?s . FILTER(?s >= 30)
      OPTIONAL {{ ?e wdt:P17 ?p . ?p rdfs:label ?paysL FILTER(lang(?paysL)='fr') }}
      ?art schema:about ?e ; {FR} ; schema:name ?nom . }}"""
    r = sparql(q)
    out, vus = [], set()
    for x in r or []:
        pt = point(v(x, "c"))
        nom, ancien, an = re.sub(r"\s*\(.*\)$", "", v(x, "nom")), v(x, "ancien").strip(), v(x, "fin")[:4]
        na, nn = norm(ancien).strip(), norm(nom).strip()
        if not pt or not LATIN.match(ancien) or not an.isdigit() or int(an) < 1 or na == nn or na in nn or nn in na or (v(x, "e"), na) in vus:
            continue
        vus.add((v(x, "e"), na))
        t = f"Jusqu'en {int(an)}, cette ville s'appelait « {ancien} ». Où est-elle ?"
        out.append({"date": an, "lieu": nom, "pays": v(x, "paysL"), "lat": pt[0], "lon": pt[1], "titre": t, "masque": t,
                    "source": "wikidata", "url": v(x, "art"), "n": int(v(x, "s") or 0), "k": "nom", "theme": "noms"})
    print("  anciens noms :", "échec" if r is None else len(out), flush=True)
    return out


def patrimoine():
    q = f"""SELECT ?e ?art ?nom ?s ?c ?paysL ?desc WHERE {{
      ?e wdt:P1435 wd:Q9259 ; wdt:P625 ?c ; wikibase:sitelinks ?s .
      OPTIONAL {{ ?e wdt:P17 ?p . ?p rdfs:label ?paysL FILTER(lang(?paysL)='fr') }}
      ?art schema:about ?e ; {FR} ; schema:name ?nom .
      OPTIONAL {{ ?e schema:description ?desc FILTER(lang(?desc)='fr') }} }}"""
    r = sparql(q)
    out, vus = [], set()
    for x in r or []:
        pt = point(v(x, "c"))
        if not pt or v(x, "e") in vus:
            continue
        vus.add(v(x, "e"))
        nom, desc, pays = re.sub(r"\s*\(.*\)$", "", v(x, "nom")), v(x, "desc"), v(x, "paysL")
        t = f"Patrimoine mondial de l'UNESCO : {nom}" + (f" — {desc}" if desc and len(desc) < 100 else "") + ". Où est-ce ?"
        out.append({"date": "", "lieu": nom, "pays": pays, "lat": pt[0], "lon": pt[1], "titre": t, "masque": masquer(t, pays),
                    "source": "wikidata", "url": v(x, "art"), "n": int(v(x, "s") or 0), "k": "patrimoine", "theme": "patrimoine"})
    print("  patrimoine mondial :", "échec" if r is None else len(out), flush=True)
    return out


def sport():
    out, vus = [], set()
    q = f"""SELECT ?e ?art ?nom ?s ?d ?prec ?arrL ?c ?depL ?paysL WHERE {{
      ?e wdt:P361 ?tour . ?tour wdt:P31 wd:Q33881 . ?e wdt:P1444 ?arr ; wikibase:sitelinks ?s .
      ?arr wdt:P625 ?c ; rdfs:label ?arrL FILTER(lang(?arrL)='fr')
      OPTIONAL {{ ?arr wdt:P17 ?p . ?p rdfs:label ?paysL FILTER(lang(?paysL)='fr') }}
      OPTIONAL {{ ?e wdt:P1427 ?dep . ?dep rdfs:label ?depL FILTER(lang(?depL)='fr') }}
      OPTIONAL {{ ?e p:P585/psv:P585 ?dv . ?dv wikibase:timeValue ?d ; wikibase:timePrecision ?prec }}
      ?art schema:about ?e ; {FR} ; schema:name ?nom . }}"""
    r = sparql(q)
    for x in r or []:
        pt = point(v(x, "c"))
        if not pt or v(x, "e") in vus:
            continue
        vus.add(v(x, "e"))
        nom, dep, arr = v(x, "nom"), v(x, "depL"), v(x, "arrL")
        an = re.search(r"(19|20)\d\d", nom)
        t = f"{nom[:1].upper() + nom[1:]} : " + (f"départ de {dep}, " if dep and dep != arr else "") + f"arrivée à {arr}. Où est l'arrivée ?"
        out.append({"date": jour(v(x, "d"), v(x, "prec")) or (an.group(0) if an else ""), "lieu": arr, "pays": v(x, "paysL"),
                    "lat": pt[0], "lon": pt[1], "titre": t, "masque": t.replace(f"arrivée à {arr}", "arrivée à {X}"),
                    "source": "wikidata", "url": v(x, "art"), "n": int(v(x, "s") or 0), "k": "sport", "theme": "sport"})
    print("  étapes du Tour de France :", "échec" if r is None else len(out), flush=True)
    n0 = len(out)
    q = f"""SELECT DISTINCT ?e ?art ?nom ?s ?lieuL ?c ?paysL WHERE {{
      VALUES ?cl {{ wd:Q159821 wd:Q82414 }} {{ ?e wdt:P31 ?cl }} UNION {{ ?e wdt:P3450 ?cl }}
      ?e wikibase:sitelinks ?s ; (wdt:P276|wdt:P131) ?lieu . ?lieu wdt:P625 ?c ; rdfs:label ?lieuL FILTER(lang(?lieuL)='fr')
      ?lieu wdt:P31/wdt:P279* wd:Q515 .
      OPTIONAL {{ ?lieu wdt:P17 ?p . ?p rdfs:label ?paysL FILTER(lang(?paysL)='fr') }}
      ?art schema:about ?e ; {FR} ; schema:name ?nom . }}"""
    r = sparql(q)
    for x in r or []:
        pt, nom = point(v(x, "c")), v(x, "nom")
        an = re.search(r"(18|19|20)\d\d", nom)
        if not pt or v(x, "e") in vus or not an:
            continue
        vus.add(v(x, "e"))
        t = f"{nom[:1].upper() + nom[1:]} : dans quelle ville ?"
        out.append({"date": an.group(0), "lieu": v(x, "lieuL"), "pays": v(x, "paysL"), "lat": pt[0], "lon": pt[1], "titre": t,
                    "masque": masquer(t, v(x, "lieuL")), "source": "wikidata", "url": v(x, "art"), "n": int(v(x, "s") or 0),
                    "k": "sport", "theme": "sport"})
    print("  Jeux olympiques :", "échec" if r is None else len(out) - n0, flush=True)
    return out


def tableaux():
    q = f"""SELECT ?e ?art ?nom ?s ?d ?lieuL ?c ?paysL ?auteurL WHERE {{
      ?e wdt:P31 wd:Q3305213 ; wdt:P180 ?lieu ; wikibase:sitelinks ?s .
      ?lieu wdt:P625 ?c ; rdfs:label ?lieuL FILTER(lang(?lieuL)='fr') . ?lieu wdt:P31/wdt:P279* wd:Q486972 .
      OPTIONAL {{ ?lieu wdt:P17 ?p . ?p rdfs:label ?paysL FILTER(lang(?paysL)='fr') }}
      OPTIONAL {{ ?e wdt:P170 ?a . ?a rdfs:label ?auteurL FILTER(lang(?auteurL)='fr') }}
      ?e wdt:P571 ?d .
      ?art schema:about ?e ; {FR} ; schema:name ?nom . }}"""
    r = sparql(q)
    out, vus = [], set()
    for x in r or []:
        pt, an = point(v(x, "c")), v(x, "d")[:4]
        if not pt or v(x, "e") in vus or not an.isdigit():
            continue
        vus.add(v(x, "e"))
        nom = re.sub(r"\s*\(.*\)$", "", v(x, "nom"))
        t = f"« {nom} »" + (f", {v(x, 'auteurL')}" if v(x, "auteurL") else "") + f", {int(an)}. Quel lieu ce tableau montre-t-il ?"
        out.append({"date": an, "lieu": v(x, "lieuL"), "pays": v(x, "paysL"), "lat": pt[0], "lon": pt[1], "titre": t,
                    "masque": masquer(t, v(x, "lieuL")), "source": "wikidata", "url": v(x, "art"), "n": int(v(x, "s") or 0),
                    "k": "tableau", "theme": "tableaux"})
    print("  tableaux datés d'un lieu :", "échec" if r is None else len(out), flush=True)
    return out


def main():
    quoi = sys.argv[1] if len(sys.argv) > 1 else "tout"
    if quoi in ("tout", "evenements"):
        ev = evenements()
        if ev:
            ecrire("wd-evenements.json.gz", ev)
    if quoi in ("tout", "themes"):
        th = []
        for f in (naissances, anciens_noms, patrimoine, sport, tableaux):
            try:
                lot = f()
            except Exception as e:  # noqa: BLE001
                print("  ÉCHEC", f.__name__, type(e).__name__, e, flush=True)
                lot = []
            for x in lot[:3]:
                print("   ex.", x["date"], "·", x["lieu"], "·", x["pays"], "·", x["masque"][:140], flush=True)
            th += lot
        if th:
            ecrire("wd-themes.json.gz", th)


if __name__ == "__main__":
    main()
