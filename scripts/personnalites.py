#!/usr/bin/env python3
"""Personnalités publiques déjà connues (23/12/2026, décision d'Eddy « A », cas Clint Eastwood).

Un nom est-il celui d'une personnalité publique connue AVANT l'actualité du jour ? Sert à deux choses :
  - la règle « décès » (decouverte.py) : une personnalité connue qui meurt n'est plus mise en attente parce que les titres
    contiennent « mort » ou « décès » ;
  - la veille internationale (sonnette.py) : seuls des noms de personnalités connues peuvent entrer dans le jeu par elle.

« Connue » = le nom a sa page Wikipédia depuis plus de 30 jours, ce n'est pas une page d'homonymie, et Wikidata dit que
c'est une personne (« être humain », Q5). Une victime ou un mis en cause de fait divers n'a pas de page ancienne à son nom.

Tout est lu sur les API publiques de Wikipédia et de Wikidata par la machine GitHub : rien dans la base du jeu, rien
d'affiché aux joueurs. Si Wikipédia ne répond pas, on ne sait pas : la règle ne s'applique pas (on reste prudent).

  personnalites.py "Clint Eastwood" [en|fr]     affiche la fiche trouvée (essai à la main)
"""
import json
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

UA = "STRILLO-veille/1.0 (https://strillo.fr ; contact@strillo.fr)"
ANCIENNETE_J = 30
_memo = {}


class Panne(Exception):
    """Wikipédia ou Wikidata ne répond pas : on ne sait pas."""


def _json(url, essais=2):
    err = None
    for i in range(essais):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:                        # réseau, délai, réponse illisible
            err = e
        time.sleep(2 * (i + 1))
    raise Panne(str(err)[:120])


def fiche(nom, langue="fr"):
    """Page Wikipédia du nom, cherchée « au plus proche » (majuscules ignorées, redirections suivies).
    → {titre, qid, homonymie, cree 'AAAA-MM-JJ', langues, fr (titre de la page française)} ; None s'il n'y a pas de page."""
    cle = (langue, " ".join(nom.lower().split()))
    if cle in _memo:
        return _memo[cle]
    url = (f"https://{langue}.wikipedia.org/w/api.php?format=json&formatversion=2&action=query&redirects=1"
           "&generator=search&gsrwhat=nearmatch&gsrlimit=1&gsrsearch=" + urllib.parse.quote(nom.strip())
           + "&prop=pageprops|langlinks|revisions&ppprop=wikibase_item|disambiguation&lllimit=500"
             "&rvdir=newer&rvlimit=1&rvprop=timestamp")
    pages = ((_json(url) or {}).get("query") or {}).get("pages") or []
    f = None
    if pages:
        p = pages[0]
        pp, ll = p.get("pageprops") or {}, p.get("langlinks") or []
        fr = p.get("title") if langue == "fr" else next((x.get("title") for x in ll if x.get("lang") == "fr"), None)
        rev = ((p.get("revisions") or [{}])[0].get("timestamp") or "")[:10]
        f = {"titre": p.get("title"), "qid": pp.get("wikibase_item"), "homonymie": "disambiguation" in pp,
             "cree": rev, "langues": len(ll) + 1, "fr": fr}
    _memo[cle] = f
    return f


def humain(qid):
    """Wikidata : l'élément est-il une personne (nature « être humain », Q5) ?"""
    if not qid:
        return False
    if ("P31", qid) in _memo:
        return _memo[("P31", qid)]
    d = _json("https://www.wikidata.org/w/api.php?format=json&action=wbgetclaims&property=P31&entity=" + qid) or {}
    ok = any((((c.get("mainsnak") or {}).get("datavalue") or {}).get("value") or {}).get("id") == "Q5"
             for c in (d.get("claims") or {}).get("P31", []))
    _memo[("P31", qid)] = ok
    return ok


def vues(titre, langue="fr", jours=30):
    """Vues par jour de la page (médiane sur `jours` jours, sans les 2 derniers : le pic du jour ne compte pas)."""
    fin = datetime.now(timezone.utc) - timedelta(days=2)
    debut = fin - timedelta(days=jours)
    url = (f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{langue}.wikipedia/all-access/user/"
           + urllib.parse.quote(titre.replace(" ", "_"), safe="") + f"/daily/{debut:%Y%m%d}/{fin:%Y%m%d}")
    v = [x.get("views", 0) for x in (_json(url) or {}).get("items", [])]
    return int(statistics.median(v)) if v else 0


def raison(f):
    """Pourquoi la fiche n'est pas celle d'une personnalité connue (None si elle l'est). Peut lever Panne."""
    if not f:
        return "pas de page"
    if f["homonymie"]:
        return "homonymie"
    if not f["qid"] or not f["cree"]:
        return "page incomplète"
    if f["cree"] > (datetime.now(timezone.utc) - timedelta(days=ANCIENNETE_J)).date().isoformat():
        return "page trop récente"
    if not humain(f["qid"]):
        return "pas une personne"
    return None


def connue(nom, langue="fr"):
    """Fiche de la personnalité si le nom est celui d'une personnalité publique déjà connue, sinon None.
    Si Wikipédia ne répond pas : None aussi (prudence), avec une ligne dans le journal."""
    try:
        f = fiche(nom, langue)
        return f if raison(f) is None else None
    except Panne as e:
        print(f"  Wikipédia injoignable pour « {nom} » ({e}) : règle non appliquée", flush=True)
        return None


def nom_fr(f):
    """Nom à utiliser dans le jeu : titre de la page française, sans la précision entre parenthèses."""
    return re.sub(r"\s*\([^)]*\)\s*$", "", (f or {}).get("fr") or "").strip()


if __name__ == "__main__":
    n, lg = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "fr")
    fi = fiche(n, lg)
    print("fiche   :", fi)
    print("verdict :", raison(fi) or "personnalité connue")
    if fi and fi.get("fr"):
        print("vues/jour (page française) :", vues(fi["fr"]))
