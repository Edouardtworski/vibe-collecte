"""Liste des lieux connus du jeu (4/12 au soir, décision d'Eddy) → table Supabase `lieux` (supabase/lieux_auto.sql).

Un lieu (pays, région, département, État américain, ville de plus de 20 000 habitants) n'est jamais mis en attente :
il est coté, en « sensible » s'il est lié à un drame. Sources libres, lues par la machine GitHub (lieux.yml) :
  · GeoNames (cities15000, admin1, admin2 France, countryInfo) — https://www.geonames.org, licence CC BY 4.0 ;
  · noms des pays en français (babel / CLDR) ;
  · quelques noms français écrits à la main (États américains, grandes villes étrangères).
Les noms qui sont aussi des mots courants du français (« tours », « orange »…) sont écartés (wordfreq) :
ils restent possibles avec le bouton « C'est un lieu » de l'écran Admin.
Ensuite : liberer_lieux() cote en sensible les lieux déjà en attente.
"""
import io
import os
import sys
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase, norm  # noqa: E402

PAS_LIEUX = ["batman", "jupiter", "hollywood"]   # villes homonymes d'un sujet bien plus connu
GEO = "https://download.geonames.org/export/dump/"
POP_MIN = 20000

FRANCAIS = """Californie; Caroline du Nord; Caroline du Sud; Dakota du Nord; Dakota du Sud; Floride; Géorgie; Hawaï; Louisiane;
Nouveau-Mexique; Pennsylvanie; Virginie; Virginie-Occidentale; Nouvelle-Angleterre; Nouvelle-Écosse; Colombie-Britannique; Terre-Neuve;
Londres; Moscou; Pékin; Varsovie; Bruxelles; Venise; Gênes; Florence; Naples; Turin; Milan; Rome; Cologne; Munich; Francfort; Vienne;
Genève; Anvers; Gand; Bruges; Lisbonne; Séville; Saragosse; Barcelone; Athènes; Le Caire; Alger; Tunis; Rabat; Casablanca; Marrakech;
Le Cap; Jérusalem; Gaza; Cisjordanie; Bagdad; Téhéran; Damas; Beyrouth; Ankara; Istanbul; Kiev; Kyiv; Kharkiv; Odessa; Marioupol;
Saint-Pétersbourg; Pékin; Shanghai; Hong Kong; Tokyo; Séoul; Pyongyang; New Delhi; Bombay; Calcutta; La Nouvelle-Orléans; New York;
Los Angeles; La Havane; Mexico; Bogota; Brasilia; Rio de Janeiro; Sao Paulo; Buenos Aires; Montréal; Québec; Ottawa; Washington;
Groenland; Sibérie; Crimée; Donbass; Tchétchénie; Kurdistan; Sahel; Sahara; Darfour; Corse; Bretagne; Normandie; Alsace; Lorraine;
Provence; Savoie; Haute-Savoie; Pays basque; Guadeloupe; Martinique; Guyane; La Réunion; Mayotte; Nouvelle-Calédonie; Polynésie française;
Tahiti; Saint-Martin; Saint-Barthélemy; Wallis-et-Futuna; Saint-Pierre-et-Miquelon; Île-de-France; Côte d'Azur; Méditerranée"""


def zip_lignes(nom, fichier):
    with urllib.request.urlopen(GEO + nom, timeout=300) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
    return z.read(fichier).decode("utf-8").splitlines()


def texte_lignes(nom):
    with urllib.request.urlopen(GEO + nom, timeout=300) as r:
        return r.read().decode("utf-8").splitlines()


def main():
    noms = set()
    surs = set()        # pays, régions, départements, grandes villes (≥ 200 000 hab., ≥ 50 000 en France) : gardés même si mot courant

    def ajouter(x, sur=False):
        n = norm(x or "")
        if len(n.strip()) >= 3:
            noms.add(n)
            if sur:
                surs.add(n)

    villes = 0
    for l in zip_lignes("cities15000.zip", "cities15000.txt"):
        c = l.split("\t")
        if len(c) < 15 or int(c[14] or 0) < POP_MIN:
            continue
        villes += 1
        grande = int(c[14] or 0) >= (50000 if c[8] == "FR" else 200000)
        ajouter(c[1], grande); ajouter(c[2], grande)
        if int(c[14] or 0) >= 500000:              # grandes villes : noms dans d'autres langues (dont le français)
            for a in c[3].split(","):
                if a and all(ord(ch) < 0x250 for ch in a):
                    ajouter(a, True)
    for l in texte_lignes("admin1CodesASCII.txt"):  # régions, États, provinces du monde
        c = l.split("\t")
        if len(c) >= 3:
            ajouter(c[1], True); ajouter(c[2], True)
    for l in texte_lignes("admin2Codes.txt"):       # départements français seulement
        c = l.split("\t")
        if len(c) >= 3 and c[0].startswith("FR."):
            ajouter(c[1], True); ajouter(c[2], True)
    for l in texte_lignes("countryInfo.txt"):
        if not l.startswith("#"):
            c = l.split("\t")
            if len(c) > 4:
                ajouter(c[4], True)
    try:
        from babel import Locale
        for nom in Locale("fr").territories.values():
            ajouter(nom, True)
    except Exception as e:
        print("babel indisponible :", e)
    for x in FRANCAIS.replace("\n", " ").split(";"):
        ajouter(x.strip(), True)

    # mots courants du français écartés, sauf pays, régions, départements, villes ≥ 200 000 hab. et noms écrits à la main
    try:
        from wordfreq import zipf_frequency
        courants = {n for n in noms if n not in surs and len(n.split()) == 1
                    and zipf_frequency(n.strip(), "fr") >= 3.8}
    except Exception as e:
        print("wordfreq indisponible :", e); courants = set()
    noms -= courants
    noms -= {norm(x) for x in PAS_LIEUX}
    print(f"{villes} villes ≥ {POP_MIN} hab. · {len(noms)} noms gardés · {len(courants)} mots courants écartés")
    print("Écartés (extrait) :", ", ".join(sorted(x.strip() for x in courants)[:80]))
    for essai in ("nebraska", "paris", "berlin", "allemagne", "canada", "bordeaux", "amiens", "londres", "californie", "tours", "orange", "batman", "charlotte"):
        print(f"  {essai} : {'oui' if norm(essai) in noms else 'non'}")

    sb = Supabase(os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"])
    liste = sorted(noms)
    for i in range(0, len(liste), 1000):
        sb.appel("POST", "/rest/v1/lieux?on_conflict=nom", [{"nom": n} for n in liste[i:i + 1000]],
                 prefer="resolution=ignore-duplicates,return=minimal")
    print("Lieux envoyés :", len(liste))
    print("Lieux en attente libérés :", sb.appel("POST", "/rest/v1/rpc/liberer_lieux", {}))


if __name__ == "__main__":
    main()
