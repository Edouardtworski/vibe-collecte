"""Étude ponctuelle (12/12, demande d'Eddy) : sources gratuites d'articles de presse après 1955 pour GeoKiosk.
Lecture seule : ouvre quelques adresses depuis une machine GitHub et note si elles répondent (code, taille, titre, mots trouvés)."""
import re, urllib.request, urllib.parse

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
      "Accept-Language": "fr-FR,fr;q=0.9"}
TESTS = [
    ("Le Temps archives (accueil)", "https://www.letempsarchives.ch/", "archives"),
    ("Le Temps archives (recherche Apollo 1969)", "https://www.letempsarchives.ch/recherche?q=Apollo&from=1969-07-20&to=1969-07-25", "Apollo"),
    ("e-newspaperarchives (recherche Apollo 1969)", "https://www.e-newspaperarchives.ch/?a=q&hs=1&r=1&results=1&txq=Apollo&dafyq=1969&datyq=1969&l=fr", "Apollo"),
    ("e-newspaperarchives (L'Express, 21/7/1969)", "https://www.e-newspaperarchives.ch/?a=cl&cl=CL2.1969.7&sp=EXR&l=fr", "1969"),
    ("BAnQ numérique (accueil)", "https://numerique.banq.qc.ca/", "BAnQ"),
    ("BAnQ (recherche Apollo)", "https://numerique.banq.qc.ca/resultats?q=Apollo%201969", "Apollo"),
    ("Le Monde, archives du 17/5/1968", "https://www.lemonde.fr/archives-du-monde/17-05-1968/", "1968"),
    ("L'Humanité (plan de site)", "https://www.humanite.fr/sitemap.xml", "sitemap"),
    ("Libération (robots)", "https://www.liberation.fr/robots.txt", "Sitemap"),
    ("Libération, archives 1998", "https://www.liberation.fr/archives/1998/07/13/", "1998"),
    ("Les Échos (robots)", "https://www.lesechos.fr/robots.txt", "Sitemap"),
    ("Les Échos, archives 1998", "https://www.lesechos.fr/1998/07/", "1998"),
    ("Le Parisien, archives 12/9/2001", "https://www.leparisien.fr/archives/2001/12-09-2001/", "2001"),
    ("L'Obs (robots)", "https://www.nouvelobs.com/robots.txt", "Sitemap"),
    ("Le Figaro, plan 2005", "https://sitemaps.lefigaro.fr/lefigaro.fr/articles/2005-05.xml", "lefigaro"),
    ("Internet Archive : lemonde.fr le 12/9/2001", "https://archive.org/wayback/available?url=lemonde.fr&timestamp=20010912", "closest"),
    ("Internet Archive : liberation.fr le 22/4/2002", "https://archive.org/wayback/available?url=liberation.fr&timestamp=20020422", "closest"),
    ("INA (recherche Apollo 11)", "https://www.ina.fr/recherche?q=Apollo%2011", "Apollo"),
    ("RTS archives (recherche Apollo)", "https://www.rts.ch/archives/recherche/?q=Apollo", "Apollo"),
    ("Wikinews FR (API)", "https://fr.wikinews.org/w/api.php?action=query&list=allpages&aplimit=5&format=json", "allpages"),
    ("Le Monde diplomatique, 1968", "https://www.monde-diplomatique.fr/1968/05/", "1968"),
    ("eluxemburgensia", "https://eluxemburgensia.lu/", "Luxemb"),
]

print("RAPPORT-DEBUT")
for nom, url, mot in TESTS:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
            corps = r.read(600000).decode("utf-8", "replace")
            t = re.search(r"<title[^>]*>(.*?)</title>", corps, re.S | re.I)
            print(f"OK  {r.status} | {nom} | {len(corps)} car. | « {mot} » × {corps.count(mot)} | {(t.group(1).strip()[:70] if t else corps[:120].strip())!r}")
    except Exception as e:
        print(f"NON | {nom} | {str(e)[:90]}")
print("RAPPORT-FIN")
