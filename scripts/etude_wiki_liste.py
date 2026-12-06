"""Étude ponctuelle (6/12, demande d'Eddy : « fais la liste mais n'ajoute rien »). Lit seulement, n'écrit rien dans la base.
Sujets du top 50 Wikipédia FR (30 jours, table `tendances`) qui ne correspondent à aucun mot coté, triés, sans les drames :
pour chacun, heures passées dans le top 50, meilleur rang, sites de presse qui l'ont cité en 30 jours (table `presse`) et part
de titres « drame » (même liste `mots_drame` que l'admission d'un mot : ≥ 35 % = attente, ≥ 25 % = sensible).
Écrit wiki_liste.csv (publié comme artefact du lancement) et un résumé dans le journal."""
import csv, os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase, norm  # noqa: E402

sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
MAX = int(os.environ.get("MAX_SUJETS", "2500"))


def tout(chemin):
    out, o = [], 0
    while True:
        page = sb.appel("GET", f"{chemin}&limit=1000&offset={o}") or []
        out += page; o += 1000
        if len(page) < 1000:
            return out


def cle_sujet(s):
    return norm(re.sub(r"\([^)]*\)", " ", s.replace("_", " ")))


tend = tout("/rest/v1/tendances?select=sujet,cle,premier,dernier,rang,vus&source=eq.wikipedia&order=id")
mots = tout("/rest/v1/titres?select=titre,expressions,statut&order=titre")
drame = [d["mot"] for d in tout("/rest/v1/mots_drame?select=mot&order=mot")]
noire = {" " + x["expression"].strip() + " " for x in tout("/rest/v1/liste_noire?select=expression&order=expression")}
par_expr = {}
for m in mots:
    for e in m["expressions"] or []:
        par_expr.setdefault(" " + e.strip() + " ", m)
print(f"{len(tend)} sujets Wikipédia, {len(mots)} mots (tous statuts), {len(drame)} mots de drame, {len(noire)} expressions en liste noire")

# titres qui ne sont pas un sujet à coter (listes, dates, saisons, pages de faits divers…)
ECARTER = re.compile(r"^(liste |listes |chronologie |saison \d|\d{4}( |$)|janvier|fevrier|mars|avril|mai|juin|juillet|aout|"
                     r"septembre|octobre|novembre|decembre|deces en|mort en|portail|annexe)")
DRAME_TITRE = re.compile(r"\b(affaire|attentat|attentats|meurtre|meurtres|assassinat|massacre|fusillade|tuerie|accident|catastrophe|"
                         r"naufrage|crash|disparition|disparus|disparue|viol|viols|enlevement|incendie|effondrement|explosion|"
                         r"seisme|inondations?|noyade|suicide|feminicide|infanticide|pedocriminalite)\b")


def connu(cle):
    if cle in par_expr:
        return par_expr[cle]
    w = cle.split()
    if len(w) <= 4:
        for e, m in par_expr.items():
            n = e.split()
            if (len(n) >= 2 and e in cle) or (len(n) == 1 and len(n[0]) >= 6 and w[-1] == n[0] and len(w) <= 3):
                return m
    return None


cands, ecartes = [], {"déjà dans le jeu": 0, "liste, date, page technique": 0, "drame dans le titre": 0, "liste noire": 0}
for t in tend:
    cle = cle_sujet(t["sujet"])
    if len(cle.strip()) < 3:
        continue
    if connu(cle):
        ecartes["déjà dans le jeu"] += 1; continue
    if ECARTER.search(cle.strip()):
        ecartes["liste, date, page technique"] += 1; continue
    if DRAME_TITRE.search(cle):
        ecartes["drame dans le titre"] += 1; continue
    if cle in noire or any(e in cle for e in noire if len(e.split()) >= 2):
        ecartes["liste noire"] += 1; continue
    cands.append({**t, "cle": cle})
cands.sort(key=lambda t: (-(t["vus"] or 0), t["rang"] or 99))
cands = cands[:MAX]
print("écartés :", ecartes, "; à examiner :", len(cands), flush=True)

# presse des 30 jours : sites qui citent le sujet (texte normalisé) et part de titres de drame
t0 = time.time()
for i, c in enumerate(cands):
    motif = urllib.parse.quote("*" + c["cle"] + "*")
    sites, n, nd, dernier = set(), 0, 0, 0
    try:
        for _ in range(3):
            page = sb.appel("GET", f"/rest/v1/presse?select=id,source,texte&texte=like.{motif}&id=gt.{dernier}&order=id&limit=1000",
                            essais=2) or []
            for r in page:
                sites.add(r["source"]); n += 1
                if any(d in r["texte"] for d in drame):
                    nd += 1
            if len(page) < 1000:
                break
            dernier = page[-1]["id"]
        c["sites"], c["articles"], c["drame"] = len(sites), n, round(100 * nd / n) if n else 0
    except Exception as e:
        c["sites"], c["articles"], c["drame"] = None, None, None
        print("  erreur", c["sujet"], e)
    if i % 200 == 0:
        print(f"  {i}/{len(cands)} ({time.time() - t0:.0f} s)", flush=True)


def avis(c):
    if c["sites"] is None:
        return "à vérifier"
    if c["sites"] == 0:
        return "absent de la presse (30 j)"
    if c["drame"] >= 35:
        return "drame ≥ 35 % : partirait en attente"
    if c["drame"] >= 25:
        return "drame ≥ 25 % : serait sensible"
    if c["sites"] < 3:
        return "peu de presse (< 3 sites)"
    return "jouable"


with open("wiki_liste.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["sujet", "heures_top50", "meilleur_rang", "premiere_fois", "sites_presse_30j", "articles_30j", "drame_pct", "avis"])
    for c in cands:
        w.writerow([c["sujet"], c["vus"], c["rang"], c["premier"][:16].replace("T", " "), c["sites"], c["articles"], c["drame"], avis(c)])

print("RAPPORT-DEBUT")
from collections import Counter  # noqa: E402
print(Counter(avis(c) for c in cands))
print("Jouables, les plus présents dans le top 50 :")
for c in [c for c in cands if avis(c) == "jouable"][:60]:
    print(f"  {c['sujet']} · {c['vus']} h · rang {c['rang']} · {c['sites']} sites")
print("RAPPORT-FIN")
