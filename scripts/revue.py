#!/usr/bin/env python3
"""La revue de presse STRILLO (1/12/2026, décision d'Eddy) : deux éditions par jour, comme un journal.

  « matin » : au premier passage de collecte après 7 h (heure de Paris) ;
  « soir »  : au premier passage après 18 h 30 (décision d'Eddy du 1/12 : sortie du travail, avant le 20 h).

Choix des sujets (jamais par leur ton, seulement par la place qu'ils prennent dans la presse) :
  score = mentions sur 24 h × (0,1 + hausse sur 24 h, bornée à 300 %) ; mots sensibles exclus.
  « L'essentiel » = les 3 meilleurs (≥ 10 mentions) ; puis 2 sujets par rubrique (≥ 5 mentions).
  Un sujet dont l'article principal est déjà montré pour un autre sujet est sauté (même histoire).
Articles : 12 sites différents au plus par sujet, des 24 dernières heures, une seule histoire par sujet (voir articles()),
presse de référence d'abord (même classement que rang_media de qualite.sql), puis le plus récent.
La page filtre ensuite selon les journaux choisis par le joueur (roue ⚙️).

Rangé dans la table revues (revue.sql) ; éditions de plus de 14 jours effacées.
REVUE_FORCER=matin|soir : refait l'édition du jour tout de suite.
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import os
import re
import sys
import unicodedata
import urllib.parse
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase, norm                 # noqa: E402

RUBRIQUES = [("politique", "Politique"), ("monde", "Monde"), ("entreprises", "Économie"), ("société", "Société"),
             ("tech", "Tech"), ("sport", "Sport"), ("culture", "Culture")]

# même liste que rang_media (supabase/qualite.sql) : à garder identique
RANG1 = ("lemonde.fr lefigaro.fr liberation.fr la-croix.com lesechos.fr francetvinfo.fr franceinfo.fr radiofrance.fr "
         "franceinter.fr franceculture.fr afp.com lepoint.fr lexpress.fr nouvelobs.com mediapart.fr lopinion.fr humanite.fr "
         "courrierinternational.com telerama.fr lequipe.fr challenges.fr latribune.fr rfi.fr france24.com publicsenat.fr lcp.fr "
         "monde-diplomatique.fr theconversation.com arte.tv alternatives-economiques.fr lesinrocks.com sciencesetavenir.fr "
         "reporterre.net").split()
RANG2 = ("20minutes.fr leparisien.fr ouest-france.fr bfmtv.com tf1info.fr lci.fr rtl.fr europe1.fr ladepeche.fr sudouest.fr "
         "lavoixdunord.fr leprogres.fr ledauphine.com nicematin.com laprovence.com letelegramme.fr dna.fr estrepublicain.fr "
         "midilibre.fr lamontagne.fr capital.fr 01net.com futura-sciences.com numerama.com lejdd.fr marianne.net "
         "valeursactuelles.com huffingtonpost.fr lalsace.fr republicain-lorrain.fr charentelibre.fr larepubliquedespyrenees.fr "
         "lanouvellerepublique.fr corsematin.com varmatin.com courrier-picard.fr paris-normandie.fr lunion.fr "
         "la1ere.franceinfo.fr rmc.bfmtv.com lindependant.fr lejsl.com bienpublic.com lest-eclair.fr "
         "centrepresseaveyron.fr lyoncapitale.fr ici.fr francebleu.fr").split()
# 2/12 (décision d'Eddy) : suppléments magazine des grands titres = sites ordinaires (Paris Match et actu.fr aussi, retirés du rang 2)
RANG3 = "madame.lefigaro.fr tvmag.lefigaro.fr".split()


def rang(source):
    d = re.sub(r"^www\.", "", (source or "").lower())
    if any(d == x or d.endswith("." + x) for x in RANG3):
        return 3
    for r, liste in ((1, RANG1), (2, RANG2)):
        if any(d == x or d.endswith("." + x) for x in liste):
            return r
    return 3


def propre(titre):
    """Titre sans le nom du média à la fin (« … - Le Monde »), 140 caractères au plus."""
    t = re.sub(r"\s+[-|–—]\s+[^-|–—]{2,40}$", "", (titre or "").strip())
    return t if len(t) <= 140 else t[:137].rsplit(" ", 1)[0] + "…"


def toutes(sb, chemin):
    res, k = [], 0
    while True:                 # la vue cotes est petite (~2 000 lignes) : décalage permis ici (jamais sur presse)
        page = sb.appel("GET", f"{chemin}&limit=1000&offset={k}") or []
        res += page
        if len(page) < 1000:
            return res
        k += 1000


MOTS_VIDES = set("""avec pour dans sans sous apres avant entre contre chez plus moins tres tout tous toute toutes leur leurs
cette ceux celle celles comme mais donc quand quel quelle quels quelles sont etait etre avoir fait faire selon deux trois
depuis encore aussi deja bien elle elles nous vous notre votre alors ainsi dont vers lors pendant faut peut veut nouveau
nouvelle nouveaux nouvelles premier premiere apres jour jours mois annee heure heures quoi pourquoi comment sera serait
ont aux des les une est qui que sur par pas ses son sur cet""".split())


def mots(texte):
    """Mots porteurs d'un titre : minuscules, sans accents, 4 lettres ou plus (ou une année), sans mots vides."""
    t = unicodedata.normalize("NFD", (texte or "").lower())
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    return {w for w in re.split(r"[^a-z0-9]+", t) if (len(w) >= 4 or (w.isdigit() and len(w) == 4)) and w not in MOTS_VIDES}


def articles(sb, titre):
    """Articles d'un sujet qui racontent UNE même histoire (1/12, décision d'Eddy) :
    - histoire = l'article qui a le plus de « voisins » (titres partageant au moins 2 mots porteurs, hors nom du sujet) ;
    - le sujet n'entre dans la revue que si cette histoire couvre au moins 3 sites et 30 % des sites qui en parlent
      (écarte les mots trop généraux comme FRANCE, PARIS, NOËL, dont les articles parlent de tout) ;
    - un article par site, et une dépêche reprise mot pour mot par plusieurs journaux n'est montrée qu'une fois.
    Renvoie (articles, mots de l'histoire) ou ([], set())."""
    ex = (sb.appel("GET", "/rest/v1/titres?select=expressions&titre=eq." + urllib.parse.quote(titre)) or [{}])[0].get("expressions") or []
    if not ex:
        return [], set()
    depuis = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat().replace("+", "%2B")
    ou = ",".join('texte.like."*' + re.sub(r'[",()]', " ", e) + '*"' for e in ex[:12])
    lignes = sb.appel("GET", "/rest/v1/presse?select=titre,source,url,lot&titre=not.is.null&lot=gt." + depuis
                      + "&or=(" + urllib.parse.quote(ou, safe='*.,"()=') + ")&order=lot.desc&limit=300") or []
    du_sujet = set().union(*(mots(e) for e in ex)) | mots(titre)
    arts = []
    for l in lignes:
        s = (l.get("source") or "").lower().replace("www.", "")
        if not s or not l.get("url"):
            continue
        tous = mots(l["titre"])
        arts.append({"t": propre(l["titre"]), "s": s, "u": l["url"], "r": rang(s), "lot": l["lot"],
                     "m": tous, "h": tous - du_sujet})
    sites = {a["s"] for a in arts}
    if len(sites) < 3:
        return [], set()
    meilleur, groupe = None, []
    for i, a in enumerate(arts):
        if len(a["h"]) < 2:
            continue
        v = [b for b in arts if b is a or len(a["h"] & b["h"]) >= 2]
        n = len({b["s"] for b in v})
        if meilleur is None or n > meilleur or (n == meilleur and a["r"] < groupe[0]["r"]):
            meilleur, groupe = n, [a] + [b for b in v if b is not a]
    if not meilleur or meilleur < 3 or meilleur < 0.3 * len(sites):
        return [], set()
    choisis, vus = [], set()
    for a in sorted(groupe, key=lambda a: (a["r"], -datetime.fromisoformat(a["lot"].replace("Z", "+00:00")).timestamp())):
        if a["s"] in vus:
            continue
        if any(len(a["m"] & c["m"]) >= 0.85 * max(1, len(a["m"] | c["m"])) for c in choisis):
            continue            # même dépêche reprise mot pour mot
        vus.add(a["s"])
        choisis.append(a)
        if len(choisis) >= 12:
            break
    compte = {}
    for a in choisis[:5]:
        for w in a["m"]:
            compte[w] = compte.get(w, 0) + 1
    histoire = {w for w, n in compte.items() if n >= 2} or choisis[0]["m"]
    return [{"t": a["t"], "s": a["s"], "u": a["u"], "r": a["r"]} for a in choisis], histoire


def meme_histoire(h1, h2):
    commun = len(h1 & h2)
    return commun >= 2 and commun >= 0.5 * min(len(h1), len(h2))


def classeur(sb):
    """Rubrique d'une HISTOIRE d'après ses propres articles (6/12, remarque d'Eddy : un article de foot sous « Culture » parce que le
    mot BILBAO était rangé en culture). Mêmes indices que _votes_cat (categories.sql) : rubrique dans l'adresse de l'article
    (table rubriques, 2 points) et mots du lexique dans le titre (1 point par rubrique). Rubrique de l'histoire si elle a ≥ 3 points
    et ≥ 40 % des points ; sinon None (on garde la rubrique du mot)."""
    rubr = {r["mot"]: r["cat"] for r in (toutes(sb, "/rest/v1/rubriques?select=mot,cat&order=mot") or [])}
    lex = [(r["mot"], r["cat"]) for r in (toutes(sb, "/rest/v1/lexique?select=mot,cat&order=mot") or [])]

    def cat(arts):
        pts = {}
        for a in arts:
            u = re.sub(r"^https?://", "", (a.get("u") or "").lower()).split("?")[0]
            for tok in re.split(r"[/.]", u):
                if tok in rubr:
                    pts[rubr[tok]] = pts.get(rubr[tok], 0) + 2
                    break
            t = norm(a.get("t") or "")
            for c in {c for m, c in lex if m in t}:
                pts[c] = pts.get(c, 0) + 1
        if not pts:
            return None
        k, v = max(pts.items(), key=lambda x: x[1])
        return k if v >= 3 and v >= 0.4 * sum(pts.values()) else None
    return cat


def fabriquer(sb, cle, edition, jour):
    cat_histoire = classeur(sb)
    cotes = toutes(sb, "/rest/v1/cotes?select=titre,cat,prix,var24h,mentions24h,sensible&order=titre")
    cand = []
    for c in cotes:
        m, v = c.get("mentions24h") or 0, c.get("var24h")
        if c.get("sensible") or m < 5 or v is None:
            continue
        cand.append((m * (0.1 + min(max(float(v), 0), 3)), c))
    cand.sort(key=lambda x: -x[0])
    urls, essentiel, rub, choisis, essais = set(), [], {k: [] for k, _ in RUBRIQUES}, [], [0]

    def sujet(c):
        """None si le sujet est écarté ; « fusion » s'il raconte la même histoire qu'un sujet déjà retenu."""
        if essais[0] >= 90:             # garde-fou : pas plus de 90 sujets examinés
            return None
        essais[0] += 1
        arts, histoire = articles(sb, c["titre"])
        if not arts or arts[0]["u"] in urls:
            return None
        for s in choisis:               # même histoire qu'un sujet déjà retenu → un seul sujet, deux noms
            if meme_histoire(histoire, s["_h"]):
                if c["titre"] not in s["aussi"] and len(s["aussi"]) < 2:
                    s["aussi"].append(c["titre"])
                return "fusion"
        urls.update(a["u"] for a in arts[:2])
        s = {"titre": c["titre"], "aussi": [], "cat": cat_histoire(arts) or c.get("cat") or "actu", "prix": c.get("prix"),
             "var24h": c.get("var24h"), "mentions24h": c.get("mentions24h"), "articles": arts, "_h": histoire}
        choisis.append(s)
        return s

    for _, c in cand:
        if len(essentiel) >= 3:
            break
        if (c.get("mentions24h") or 0) >= 10:
            s = sujet(c)
            if isinstance(s, dict):
                essentiel.append(s)
    vus = {s["titre"] for s in choisis}
    for _, c in cand:
        k = c.get("cat")
        if c["titre"] in vus or k not in rub or all(len(v) >= 2 for v in rub.values()):
            continue
        s = sujet(c)
        if isinstance(s, dict):
            k = s["cat"] if s["cat"] in rub else k      # la rubrique de l'histoire, pas celle du mot
            if len(rub[k]) < 2:
                rub[k].append(s)
            else:
                choisis.remove(s)
        if all(len(v) >= 2 for v in rub.values()) or essais[0] >= 90:
            break
    for s in choisis:
        s.pop("_h", None)
    donnees = {"cle": cle, "edition": edition, "jour": jour, "faite": datetime.now(timezone.utc).isoformat(),
               "essentiel": essentiel, "partenaire": None,
               "rubriques": [{"cat": k, "nom": n, "sujets": rub[k]} for k, n in RUBRIQUES if rub[k]]}
    sb.appel("POST", "/rest/v1/revues", {"cle": cle, "donnees": donnees},
             prefer="resolution=merge-duplicates,return=minimal")
    n = len(essentiel) + sum(len(v) for v in rub.values())
    print(f"Revue {cle} : {n} sujets, {essais[0]} examinés")
    for s in choisis:
        print(f"  {s['cat']:<12} {s['titre']}{' + ' + ', '.join(s['aussi']) if s['aussi'] else ''} · {len(s['articles'])} articles")


def main():
    url, cle = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not cle:
        print("Supabase non configuré."); return
    sb = Supabase(url, cle)
    maintenant = datetime.now(ZoneInfo("Europe/Paris"))
    forcer = os.environ.get("REVUE_FORCER", "")
    edition = forcer or ("soir" if (maintenant.hour, maintenant.minute) >= (18, 30) else "matin" if maintenant.hour >= 7 else "")
    if not edition:
        return
    jour = maintenant.date().isoformat()
    cle_ed = f"{jour}-{edition}"
    if not forcer and sb.appel("GET", "/rest/v1/revues?select=cle&cle=eq." + cle_ed):
        return
    fabriquer(sb, cle_ed, edition, jour)
    vieux = (maintenant.date() - timedelta(days=14)).isoformat()
    sb.appel("DELETE", "/rest/v1/revues?cle=lt." + vieux, prefer="return=minimal")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                 # ne jamais bloquer la collecte
        print(f"Revue en échec : {e}", file=sys.stderr)
