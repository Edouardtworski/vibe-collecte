#!/usr/bin/env python3
"""Étude ponctuelle (2/12/2026) : vidéos courtes (Shorts) YouTube des médias français, pour l'onglet « ⚡ Stories ».
Pour chaque compte (@nom), trouve l'identifiant de chaîne, lit le flux public YouTube et compte les Shorts des 48 h.
Rapport entre RAPPORT-DEBUT et RAPPORT-FIN. Ne modifie rien. Lancé par etude-videos.yml.
"""
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

COMPTES = (os.environ.get("COMPTES") or
           "lemondefr franceinfo brut HugoDecrypte konbini leparisien lefigaro 20minutesfr BFMTV franceinter "
           "liberation France24_fr TF1INFO mediapart lexpress lepoint lequipe ARTE LCI franceculture "
           "ouestfrance euronewsfr lesechos LeHuffPost RTLFrance europe1 Mouv").split()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
      "Accept-Language": "fr-FR,fr;q=0.9", "Cookie": "CONSENT=YES+1; SOCS=CAI"}
A = "{http://www.w3.org/2005/Atom}"


def lire(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).read().decode("utf-8", "replace")


def main():
    lignes = []
    lim = datetime.now(timezone.utc) - timedelta(hours=48)
    for c in COMPTES:
        try:
            h = lire("https://www.youtube.com/@" + urllib.parse.quote(c))
            m = re.search(r'"(?:externalId|channelId)":"(UC[\w-]{22})"', h) or re.search(r'channel_id=(UC[\w-]{22})', h)
            if not m:
                lignes.append(f"@{c} | chaîne introuvable"); continue
            cid = m.group(1)
            nom = (re.search(r'<meta property="og:title" content="([^"]+)"', h) or [None, c])[1]
            x = ET.fromstring(lire(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"))
            n48 = s48 = 0
            exemples = []
            for e in x.findall(A + "entry"):
                lien = e.find(A + "link").get("href")
                le = datetime.fromisoformat(e.findtext(A + "published").replace("Z", "+00:00"))
                if le < lim:
                    continue
                n48 += 1
                if "/shorts/" in lien:
                    s48 += 1
                    if len(exemples) < 2:
                        exemples.append(e.findtext(A + "title")[:60])
            lignes.append(f"@{c} | {nom} | {cid} | vidéos 48 h : {n48} dont Shorts {s48} | {' / '.join(exemples)}")
        except Exception as e:
            lignes.append(f"@{c} | ERREUR {str(e)[:80]}")
    print("RAPPORT-DEBUT")
    for l in lignes:
        print(l)
    print("RAPPORT-FIN")


if __name__ == "__main__":
    main()
