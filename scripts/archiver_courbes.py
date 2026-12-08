"""Copie la table tendances_courbes (courbes Google des mots cotés, étude des tendances) dans un fichier, pour la sortir de la base.
7/12, décision d'Eddy : la base était à 393 Mo sur 500 Mo, surtout à cause de ces courbes ; l'analyse lit désormais le fichier.
Lecture douce : dans l'ordre de la clé (source, titre, heure), 1 000 lignes par page, petite pause entre les pages — jamais de
tri sur une autre colonne (le 7/12, une lecture triée par heure a bloqué les cours du jeu pendant 30 min).
Usage : python3 scripts/archiver_courbes.py SORTIE.tsv.gz  → lignes « source\ttitre\theure\tvaleur », nombre de lignes affiché.
Ne modifie rien dans la base (le vidage de la table se fait à part, une fois le fichier vérifié)."""
import gzip, os, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from presse import Supabase  # noqa: E402

sb = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
sortie = sys.argv[1]


def q(v):
    """valeur entre guillemets pour un filtre « or » (les mots cotés contiennent points, virgules, apostrophes…)"""
    return urllib.parse.quote('"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"')


def lire(chemin):
    """lecture avec 4 essais (8/12 : une page a dépassé le délai de la base vers 700 000 lignes)"""
    for essai in range(4):
        try:
            return sb.appel("GET", chemin) or []
        except Exception as e:
            if essai == 3:
                raise
            print(f"  page refusée ({str(e)[:80]}), nouvel essai dans {20 * (essai + 1)} s", flush=True)
            time.sleep(20 * (essai + 1))


# 8/12 : deux lectures simples au lieu d'un filtre « or » (qui empêchait la base d'aller droit à la bonne ligne
# et ralentissait page après page) : d'abord la suite du mot en cours (titre = T, heure > H), puis les mots suivants (titre > T).
n, t0 = 0, time.time()
with gzip.open(sortie, "wt", encoding="utf-8") as f:
    for source in ("google", "google_jour"):
        titre = heure = None
        while True:
            base = f"/rest/v1/tendances_courbes?select=titre,heure,valeur&source=eq.{source}"
            if titre is None:
                page = lire(base + "&order=titre.asc,heure.asc&limit=1000")
            else:
                page = lire(base + f"&titre=eq.{urllib.parse.quote(titre)}&heure=gt.{urllib.parse.quote(heure)}"
                                   "&order=heure.asc&limit=1000")
                if not page:
                    page = lire(base + f"&titre=gt.{urllib.parse.quote(titre)}&order=titre.asc,heure.asc&limit=1000")
            if not page:
                break
            for r in page:
                f.write(f"{source}\t{r['titre']}\t{r['heure']}\t{r['valeur']}\n")
            n += len(page)
            titre, heure = page[-1]["titre"], page[-1]["heure"]
            time.sleep(float(os.environ.get("PAUSE_COPIE") or 0.3))
            if n % 50000 < 1000:
                print(f"  {n} lignes ({time.time() - t0:.0f} s)", flush=True)
print(f"Courbes copiées : {n} lignes en {time.time() - t0:.0f} s → {sortie}")
