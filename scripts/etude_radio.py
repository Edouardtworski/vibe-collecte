#!/usr/bin/env python3
"""Étude ponctuelle (1/12/2026) : quels journaux radio sont publiés en podcast, à quelle heure, quelle durée.
Cherche dans l'annuaire public d'Apple Podcasts (France), lit chaque flux et imprime un rapport
(entre RAPPORT-DEBUT et RAPPORT-FIN). Ne modifie rien. Lancé par etude-radio.yml.
"""
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

RECHERCHES = ["journal France Inter", "journal franceinfo", "franceinfo flash", "journal RTL", "journal Europe 1",
              "journal RFI", "journal en français facile", "journal RCF", "journal Radio Classique", "journal France Culture",
              "journal Sud Radio", "BFM journal", "journal France Bleu ici", "journal de 7h", "journal de 8h", "journal de 18h",
              "le flash info", "journal de 13h", "France 24 journal", "journal Radio Nova", "journal RMC"]
MOTS = re.compile(r"journal|flash|info|actu", re.I)
# variante : RECHERCHES="a;b;c" et AUTEUR="expression" (ex. Radio France seulement)
import os
if os.environ.get("RECHERCHES"):
    RECHERCHES = [x.strip() for x in os.environ["RECHERCHES"].split(";") if x.strip()]
AUTEUR = re.compile(os.environ.get("AUTEUR") or ".", re.I)
UA = {"User-Agent": "Mozilla/5.0 (STRILLO etude)"}
PARIS = ZoneInfo("Europe/Paris")


def lire(url, n=20):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=n).read()


def main():
    vus, lignes = set(), []
    directs = [x.strip() for x in (os.environ.get("FLUX") or "").split(";") if x.strip()]
    for q in ([] if directs else RECHERCHES):
        try:
            r = json.loads(lire("https://itunes.apple.com/search?" + urllib.parse.urlencode(
                {"term": q, "country": "fr", "media": "podcast", "limit": 50})))
        except Exception as e:
            print("recherche en échec", q, e); continue
        for p in r.get("results", []):
            f, nom, aut = p.get("feedUrl"), p.get("collectionName", ""), p.get("artistName", "")
            if not f or f in vus or not MOTS.search(nom) or not (AUTEUR.search(aut) or AUTEUR.search(f)):
                continue
            vus.add(f)
            try:
                x = ET.fromstring(lire(f))
            except Exception as e:
                lignes.append(f"{aut} | {nom} | FLUX ILLISIBLE {e} | {f}"); continue
            items = x.findall("./channel/item")[:8]
            heures, durees, dern, hote = [], [], "", ""
            for it in items:
                d = it.findtext("pubDate")
                try:
                    t = parsedate_to_datetime(d).astimezone(PARIS)
                    heures.append(t.strftime("%a %d %H:%M"))
                    dern = dern or t.strftime("%d/%m %H:%M")
                except Exception:
                    pass
                du = it.findtext("{http://www.itunes.com/dtds/podcast-1.0.dtd}duration") or ""
                durees.append(du)
                enc = it.find("enclosure")
                if enc is not None and not hote:
                    hote = urllib.parse.urlparse(enc.get("url", "")).netloc
            lignes.append(f"{aut} | {nom} | dernier {dern} | {len(x.findall('./channel/item'))} épisodes | heures {', '.join(heures[:6])}"
                          f" | durées {', '.join(durees[:4])} | audio {hote} | {f}")
    for f in directs:
        try:
            x = ET.fromstring(lire(f))
        except Exception as e:
            lignes.append(f"FLUX ILLISIBLE {e} | {f}"); continue
        items = x.findall("./channel/item")
        heures = []
        for it in items[:8]:
            try:
                heures.append(parsedate_to_datetime(it.findtext("pubDate")).astimezone(PARIS).strftime("%a %d %H:%M"))
            except Exception:
                pass
        durees = [(it.findtext("{http://www.itunes.com/dtds/podcast-1.0.dtd}duration") or "") for it in items[:4]]
        titres = [(it.findtext("title") or "")[:50] for it in items[:3]]
        lignes.append(f"{x.findtext('./channel/title')} | {len(items)} épisodes | heures {', '.join(heures)} | durées {', '.join(durees)} | {' / '.join(titres)} | {f}")
    print("RAPPORT-DEBUT")
    for l in sorted(lignes):
        print(l)
    print("RAPPORT-FIN")


if __name__ == "__main__":
    main()
