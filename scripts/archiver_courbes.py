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


n, t0 = 0, time.time()
with gzip.open(sortie, "wt", encoding="utf-8") as f:
    for source in ("google", "google_jour"):
        titre = heure = None
        while True:
            filt = ""
            if titre is not None:
                filt = f"&or=(titre.gt.{q(titre)},and(titre.eq.{q(titre)},heure.gt.{q(heure)}))"
            page = sb.appel("GET", f"/rest/v1/tendances_courbes?select=titre,heure,valeur&source=eq.{source}{filt}"
                                   f"&order=titre.asc,heure.asc&limit=1000") or []
            for r in page:
                f.write(f"{source}\t{r['titre']}\t{r['heure']}\t{r['valeur']}\n")
            n += len(page)
            if len(page) < 1000:
                break
            titre, heure = page[-1]["titre"], page[-1]["heure"]
            time.sleep(0.3)
            if n % 50000 < 1000:
                print(f"  {n} lignes ({time.time() - t0:.0f} s)", flush=True)
print(f"Courbes copiées : {n} lignes en {time.time() - t0:.0f} s → {sortie}")
