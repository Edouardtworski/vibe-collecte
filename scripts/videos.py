#!/usr/bin/env python3
"""Vidéos courtes des médias (2/12/2026, décision d'Eddy : l'onglet « ⚡ Stories » de la revue montre les Shorts YouTube).

À chaque passage de collecte, lit les flux publics YouTube de quelques médias (chaînes trouvées par etude-videos.yml)
et écrit site/videos.json, publié avec la page : les Shorts des 24 dernières heures, 3 par média au plus, du plus récent
au plus ancien. La page les lit avec le lecteur officiel de YouTube (youtube-nocookie), sans les copier, avec le nom
du média. Une chaîne qui interdit la lecture ailleurs est simplement sautée par le lecteur.
Usage : python3 scripts/videos.py site/videos.json
"""
import json
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

CHAINES = [  # (média, identifiant de chaîne YouTube) — choix d'Eddy du 2/12 (Konbini écarté : trop de divertissement)
    ("Brut", "UCSKdvgqdnj72_SLggp7BDTg"), ("Le Parisien", "UCfHn_8-ehdem86fEvlFg-Gw"),
    ("TF1 Info", "UCsrPUA0ZSDCNZC6wyRlR7ZA"), ("Le Figaro", "UCvrNoLkkDgcFrLV2oX8mbEg"),
    ("Le Monde", "UCYpRDnhk5H8h16jpS84uqsA"), ("L'Express", "UCp2kK3DyhpgFOdILF3BBC9A"),
    ("LCI", "UCewhc0fvja891XkpIPGRMxQ"), ("Le Point", "UCQd5LYcykaFeZtjDaP3bNSA"),
    ("France Culture", "UCd5DKToXYTKAQ6khzewww2g"), ("franceinfo", "UCO6K_kkdP-lnSCiO3tPx7WA"),
    ("France Télévisions", "UCh4o9ioiqbUveUrCLP8Wv6A"), ("France 3 Régions", "UC_GxHrDkwwADSaAjmXxqtXA"),
]
DEBUT = time.time()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
      "Accept-Language": "fr-FR,fr;q=0.9"}
A, YT = "{http://www.w3.org/2005/Atom}", "{http://www.youtube.com/xml/schemas/2015}"


PUBLIE = "https://edouardtworski.github.io/vibe-collecte/videos.json"      # la liste du passage d'avant (redirige vers strillo.fr)


def lire(url, essais=3):
    """YouTube répond parfois « 503 » par vagues (30/12) : trois essais, avec une pause."""
    for k in range(essais):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15).read()
        except Exception:
            if k == essais - 1 or time.time() - DEBUT > 60:      # une minute au plus en tout : ne pas retarder la collecte
                raise
            time.sleep(2 * (k + 1))


def main():
    lim = datetime.now(timezone.utc) - timedelta(hours=24)
    out, pannes, muets = [], [], set()
    for media, cid in CHAINES:
        try:
            x = ET.fromstring(lire(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"))
        except Exception as e:
            pannes.append(f"{media} ({e})"); muets.add(media); continue
        n = 0
        for e in x.findall(A + "entry"):
            lien = e.find(A + "link").get("href")
            le = datetime.fromisoformat(e.findtext(A + "published").replace("Z", "+00:00"))
            if "/shorts/" not in lien or le < lim:
                continue
            out.append({"media": media, "id": e.findtext(YT + "videoId"), "titre": e.findtext(A + "title"), "le": le.isoformat()})
            n += 1
            if n >= 3:
                break
    if muets:                              # média muet : on garde ses vidéos déjà publiées, tant qu'elles ont moins de 24 h
        try:
            out += [v for v in json.loads(lire(PUBLIE, 1))["videos"] if v["media"] in muets and datetime.fromisoformat(v["le"]) >= lim]
        except Exception as e:
            print(f"Liste précédente illisible : {e}")
    out.sort(key=lambda v: v["le"], reverse=True)
    json.dump({"maj": datetime.now(timezone.utc).isoformat(), "videos": out}, open(sys.argv[1], "w"), ensure_ascii=False)
    print(f"Vidéos courtes : {len(out)}" + (f" ; en panne : {', '.join(pannes)}" if pannes else ""))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                 # ne jamais bloquer la collecte
        print(f"Vidéos courtes en échec : {e}", file=sys.stderr)
