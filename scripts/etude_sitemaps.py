#!/usr/bin/env python3
"""Étude : les plans de site (sitemaps) des médias permettent-ils de retrouver 31 jours de titres ?
Pour chaque domaine : sitemaps annoncés dans robots.txt, puis aperçu des sous-plans (noms, dates, balises titre)."""
import re
import sys
import gzip
import os
import concurrent.futures as cf
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(__file__))
from rss import lire                                 # noqa: E402 (en-têtes de navigateur)


def get(u):
    b = lire(u)
    if b[:2] == b"\x1f\x8b":
        b = gzip.decompress(b)
    return b


def locs(xml):
    r = ET.fromstring(xml)
    out = []
    for el in r.iter():
        t = el.tag.split("}")[-1]
        if t in ("sitemap", "url"):
            d = {c.tag.split("}")[-1]: (c.text or "").strip() for c in el.iter()}
            out.append(d)
    return r.tag.split("}")[-1], out


def etudier(dom):
    lignes = [f"### {dom}"]
    try:
        rb = get(f"https://www.{dom}/robots.txt").decode("utf-8", "replace")
        sms = re.findall(r"(?im)^sitemap:\s*(\S+)", rb)
    except Exception as e:
        return "\n".join(lignes + [f"  robots.txt : {e}"])
    lignes.append(f"  {len(sms)} sitemaps : " + " | ".join(sms[:8]))
    for sm in sms[:4]:
        try:
            typ, l = locs(get(sm))
            lignes.append(f"  {sm} → {typ}, {len(l)} entrées ; ex : " + " ; ".join((x.get('loc', '')[-70:] + ' ' + x.get('lastmod', '')[:10] + (' [titre: ' + x['title'][:40] + ']' if x.get('title') else '')) for x in l[:3]))
            if typ == "sitemapindex":
                nov = [x for x in l if re.search(r"2026.?11|11.?2026|2026-11|novembre", x.get("loc", "") + x.get("lastmod", ""))]
                lignes.append(f"     sous-plans de nov. 2026 : {len(nov)} ; ex : " + " ; ".join(x['loc'][-70:] for x in nov[:3]))
                cible = (nov or l)[0]["loc"]
                typ2, l2 = locs(get(cible))
                lignes.append(f"     {cible[-70:]} → {len(l2)} articles ; ex : " + " ; ".join((x.get('loc', '')[-80:] + (' [titre: ' + x['title'][:50] + ']' if x.get('title') else '')) for x in l2[:2]))
        except Exception as e:
            lignes.append(f"  {sm} : {str(e)[:80]}")
    return "\n".join(lignes)


doms = sys.argv[1:]
with cf.ThreadPoolExecutor(8) as ex:
    for r in ex.map(etudier, doms):
        print(r, flush=True)
