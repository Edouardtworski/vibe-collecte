#!/usr/bin/env python3
"""La revue de presse STRILLO (1/12/2026, décision d'Eddy) : deux éditions par jour, comme un journal.

  « matin » : au premier passage de collecte après 7 h (heure de Paris) ;
  « soir »  : au premier passage après 18 h 30 (décision d'Eddy du 1/12 : sortie du travail, avant le 20 h).

Choix des sujets (jamais par leur ton, seulement par la place qu'ils prennent dans la presse) :
  score = mentions sur 24 h × (0,1 + hausse sur 24 h, bornée à 300 %) ; mots sensibles exclus.
  « L'essentiel » = les 3 meilleurs (≥ 10 mentions) ; puis 2 sujets par rubrique (≥ 5 mentions).
  Un sujet dont l'article principal est déjà montré pour un autre sujet est sauté (même histoire).
Articles : 12 sites différents au plus par sujet, des 18 dernières heures (36 h si trop peu),
presse de référence d'abord (même classement que rang_media de qualite.sql), puis le plus récent.
La page filtre ensuite selon les journaux choisis par le joueur (roue ⚙️).

Rangé dans la table revues (revue.sql) ; éditions de plus de 14 jours effacées.
REVUE_FORCER=matin|soir : refait l'édition du jour tout de suite.
Secrets requis : SUPABASE_URL, SUPABASE_SERVICE_KEY.
"""
import os
import re
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase                       # noqa: E402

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
         "midilibre.fr lamontagne.fr parismatch.com capital.fr 01net.com futura-sciences.com numerama.com lejdd.fr marianne.net "
         "valeursactuelles.com huffingtonpost.fr lalsace.fr republicain-lorrain.fr charentelibre.fr larepubliquedespyrenees.fr "
         "lanouvellerepublique.fr corsematin.com varmatin.com courrier-picard.fr paris-normandie.fr lunion.fr "
         "la1ere.franceinfo.fr actu.fr rmc.bfmtv.com lindependant.fr lejsl.com bienpublic.com lest-eclair.fr "
         "centrepresseaveyron.fr lyoncapitale.fr ici.fr francebleu.fr").split()


def rang(source):
    d = re.sub(r"^www\.", "", (source or "").lower())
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


def articles(sb, titre, heures):
    ex = (sb.appel("GET", "/rest/v1/titres?select=expressions&titre=eq." + urllib.parse.quote(titre)) or [{}])[0].get("expressions") or []
    if not ex:
        return []
    depuis = (datetime.now(timezone.utc) - timedelta(hours=heures)).isoformat().replace("+", "%2B")
    ou = ",".join('texte.like."*' + re.sub(r'[",()]', " ", e) + '*"' for e in ex[:12])
    lignes = sb.appel("GET", "/rest/v1/presse?select=titre,source,url,lot&titre=not.is.null&lot=gt." + depuis
                      + "&or=(" + urllib.parse.quote(ou, safe='*.,"()=') + ")&order=lot.desc&limit=300") or []
    vus, out = set(), []
    for l in lignes:            # le plus récent de chaque site
        s = (l.get("source") or "").lower().replace("www.", "")
        if not s or s in vus or not l.get("url"):
            continue
        vus.add(s)
        out.append({"t": propre(l["titre"]), "s": s, "u": l["url"], "r": rang(s), "lot": l["lot"]})
    out.sort(key=lambda a: a["r"])     # tri stable : rang, puis le plus récent (déjà dans l'ordre)
    return out[:12]


def fabriquer(sb, cle, edition, jour):
    cotes = toutes(sb, "/rest/v1/cotes?select=titre,cat,prix,var24h,mentions24h,sensible&order=titre")
    cand = []
    for c in cotes:
        m, v = c.get("mentions24h") or 0, c.get("var24h")
        if c.get("sensible") or m < 5 or v is None:
            continue
        cand.append((m * (0.1 + min(max(float(v), 0), 3)), c))
    cand.sort(key=lambda x: -x[0])
    urls, essentiel, rub = set(), [], {k: [] for k, _ in RUBRIQUES}

    def sujet(c):
        arts = articles(sb, c["titre"], 18)
        if len(arts) < 2:
            arts = articles(sb, c["titre"], 36)
        if not arts or arts[0]["u"] in urls:
            return None
        urls.update(a["u"] for a in arts[:2])
        for a in arts:
            a.pop("lot", None)
        return {"titre": c["titre"], "cat": c.get("cat") or "actu", "prix": c.get("prix"),
                "var24h": c.get("var24h"), "mentions24h": c.get("mentions24h"), "articles": arts}

    for _, c in cand:
        if len(essentiel) >= 3:
            break
        if (c.get("mentions24h") or 0) >= 10:
            s = sujet(c)
            if s:
                essentiel.append(s)
    pris = {s["titre"] for s in essentiel}
    for _, c in cand:
        k = c.get("cat")
        if c["titre"] in pris or k not in rub or len(rub[k]) >= 2:
            continue
        s = sujet(c)
        if s:
            rub[k].append(s)
        if all(len(v) >= 2 for v in rub.values()):
            break
    donnees = {"cle": cle, "edition": edition, "jour": jour, "faite": datetime.now(timezone.utc).isoformat(),
               "essentiel": essentiel, "partenaire": None,
               "rubriques": [{"cat": k, "nom": n, "sujets": rub[k]} for k, n in RUBRIQUES if rub[k]]}
    sb.appel("POST", "/rest/v1/revues", {"cle": cle, "donnees": donnees},
             prefer="resolution=merge-duplicates,return=minimal")
    n = len(essentiel) + sum(len(v) for v in rub.values())
    print(f"Revue {cle} : {n} sujets ({', '.join(s['titre'] for s in essentiel)})")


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
