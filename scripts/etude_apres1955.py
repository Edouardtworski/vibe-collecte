"""Étude ponctuelle (12/12, demande d'Eddy) : sources gratuites d'articles de presse après 1955 pour GeoKiosk.
Lecture seule, depuis une machine GitHub. 2e étape : comment chercher dans Le Temps archives et L'Humanité."""
import re, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
      "Accept-Language": "fr-FR,fr;q=0.9"}


def lire(url, n=400000):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
            return r.status, r.read(n).decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)[:200]


print("RAPPORT-DEBUT")
c, t = lire("https://www.letempsarchives.ch/recherche?q=Apollo&from=1969-07-20&to=1969-07-25")
print("LE TEMPS recherche", c, len(t))
print(re.sub(r"\s+", " ", t)[:2500])
print("scripts:", re.findall(r'<script[^>]+src="([^"]+)"', t)[:15])
print("api:", sorted(set(re.findall(r'["\'](/?(?:api|search|query|solr)[^"\']{0,80})["\']', t)))[:30])
for s in re.findall(r'<script[^>]+src="([^"]+)"', t)[:6]:
    u = s if s.startswith("http") else "https://www.letempsarchives.ch" + (s if s.startswith("/") else "/" + s)
    c2, js = lire(u, 3000000)
    print("JS", u, c2, len(js), sorted(set(re.findall(r'["\'`]((?:https?://[^"\'`]{0,40})?/[a-zA-Z0-9_/.-]*(?:api|search|query|solr|page|article)[a-zA-Z0-9_/.?=&{}$-]{0,60})["\'`]', js)))[:40])
c, t = lire("https://www.humanite.fr/sitemap.xml", 3000000)
locs = re.findall(r"<loc>([^<]+)</loc>", t)
print("HUMANITE plans:", len(locs), locs[:5], locs[-5:])
ann = sorted(set(re.findall(r"(19\d\d|20[01]\d)", " ".join(locs))))
print("années citées:", ann[:60])
if locs:
    c, t = lire(locs[-1], 600000)
    print("dernier plan:", locs[-1], c, re.findall(r"<loc>([^<]+)</loc>", t)[:5], re.findall(r"<lastmod>([^<]+)</lastmod>", t)[:3])
print("RAPPORT-FIN")
