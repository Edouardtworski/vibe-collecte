#!/usr/bin/env python3
"""Journaux radio (1/12/2026, décision d'Eddy : onglet « 🎧 Écouter » de la revue, variante 1).

À chaque passage de collecte, lit les flux podcast publics de quelques journaux radio et écrit un petit fichier
publié avec la page (site/radio.json) : le dernier épisode de moins de 26 h de chaque journal.
La page fait écouter le fichier original, depuis le serveur de la radio, sans le modifier, avec le nom de la radio
et un lien « chez la radio » — comme une appli de podcasts. Jamais de montage ni de publicité autour.
Liste trouvée par l'étude etude-radio.yml (1/12). Ajouter un journal = une ligne dans JOURNAUX.
Usage : python3 scripts/radio.py site/radio.json
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

JOURNAUX = [  # (radio, émission, flux[, titres à garder (expression), titres à écarter])
    ("France Inter", "Le journal de France Inter", "https://radiofrance-podcast.net/podcast09/rss_21003.xml"),
    ("franceinfo", "Le fil info", "https://radiofrance-podcast.net/podcast09/podcast_c50cacaa-df76-4e33-9c6c-815caf5ac372.xml", r"fil info"),
    ("franceinfo", "Le 8h30 franceinfo", "https://radiofrance-podcast.net/podcast09/podcast_326affac-ccc2-4e97-956f-59c73541ddb0.xml"),
    ("HugoDécrypte", "Les actus", "https://feeds.acast.com/public/shows/95497e34-ecc2-596a-b910-bb3342918621"),
    ("20 Minutes", "Le flash info", "https://feeds.acast.com/public/shows/69e234ef289eeb2c7b2b4918"),
    ("RTL", "Le journal RTL", "https://feeds.audiomeans.fr/feed/81fdd41c-51e9-4839-b867-7ad5bfe61dea.xml"),
    ("Europe 1", "Le journal d'Europe 1", "https://feeds.audiomeans.fr/feed/44f6a116-20a6-44c4-98c4-b3e1bdd46dce.xml", r"journal", r"m[ée]t[ée]o|nuit"),
    ("Europe 1", "Le journal de 20 h", "https://feeds.audiomeans.fr/feed/702ec00c-a7ff-4e11-b31b-c49c8833ccb7.xml", None, r"partie"),
    ("RFI", "Journal Monde", "https://apis.rfi.fr/products/get_product/fov-rfi-fr-get-journaux-podcast-v2-monde?token_application=975d23b8-7a07-11e8-9f62-005056a90194"),
    ("RFI", "Journal en français facile", "https://apis.fle.rfi.fr/products/get_product/fle_getpodcast_by_nid_author_rfi?token_application=applepodcast_fle&program.entrepriseId=WBMZ39-FLE-FR-20220627"),
    ("Radio Classique", "Le journal de 7 h", "https://feeds.audiomeans.fr/feed/8a49e759-1e2f-4437-bdff-e346204d0290.xml"),
    ("Radio Classique", "Le journal de 8 h", "https://feeds.audiomeans.fr/feed/8b5489bb-7898-42c6-9449-54c06636aa6c.xml"),
    ("France Culture", "Journal de 8 h", "https://radiofrance-podcast.net/podcast09/podcast_ccda2c90-41a8-11e5-9fe0-005056a87c89.xml"),
]
ITUNES = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"
UA = {"User-Agent": "Mozilla/5.0 (STRILLO revue)"}


def secondes(d):
    d = (d or "").strip()
    if not d:
        return None
    if d.isdigit():
        return int(d)
    try:
        s = 0
        for p in d.split(":"):
            s = s * 60 + int(float(p))
        return s
    except ValueError:
        return None


def main():
    limite = datetime.now(timezone.utc) - timedelta(hours=26)
    out, pannes = [], []
    for radio, emission, flux, *filtres in JOURNAUX:
        garder, ecarter = (filtres + [None, None])[:2]
        try:
            x = ET.fromstring(urllib.request.urlopen(urllib.request.Request(flux, headers=UA), timeout=20).read())
        except Exception as e:
            pannes.append(f"{radio} · {emission} ({e})"); continue
        lien_emission = x.findtext("./channel/link") or ""
        # pochette fournie par la radio dans son flux pour les applis de podcasts (itunes:image), jamais un logo pris ailleurs
        im = x.find("./channel/" + ITUNES + "image")
        image = (im.get("href") if im is not None else None) or x.findtext("./channel/image/url") or ""
        n = 0
        for it in x.findall("./channel/item"):
            enc = it.find("enclosure")
            try:
                le = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc)
            except Exception:
                continue
            titre = re.sub(r"\s+", " ", it.findtext("title") or "").strip()
            if enc is None or not enc.get("url") or le < limite:
                continue
            if (garder and not re.search(garder, titre, re.I)) or (ecarter and re.search(ecarter, titre, re.I)):
                continue
            duree = secondes(it.findtext(ITUNES + "duration"))
            if duree and duree > 40 * 60:
                continue
            out.append({"radio": radio, "emission": emission, "titre": emission, "titre_radio": titre,
                        "le": le.isoformat(), "duree": duree, "audio": enc.get("url"),
                        "lien": (it.findtext("link") or lien_emission or "").strip(), "image": image})
            n += 1
            if n >= 1:          # seulement le dernier épisode de chaque journal (1/12, remarque d'Eddy)
                break
    out.sort(key=lambda j: j["le"], reverse=True)
    json.dump({"maj": datetime.now(timezone.utc).isoformat(), "journaux": out}, open(sys.argv[1], "w"), ensure_ascii=False)
    print(f"Journaux radio : {len(out)} épisodes" + (f" ; en panne : {', '.join(pannes)}" if pannes else ""))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                 # ne jamais bloquer la collecte
        print(f"Journaux radio en échec : {e}", file=sys.stderr)
