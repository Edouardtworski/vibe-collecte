> Pour Claude (et toute personne qui reprend le projet) : lire d'abord **[CLAUDE.md](CLAUDE.md)**, la référence complète et à jour.

# STRILLO · Collecte presse FR

Collecteur automatique des titres de la presse francophone, à partir des fichiers publics
[GDELT](https://www.gdeltproject.org/) publiés toutes les 15 minutes.

- **Quand** : toutes les 15 minutes, via GitHub Actions (`.github/workflows/collecte.yml`).
- **Quoi** : pour chaque lot, le nombre d'articles en français et le titre original de chaque article.
- **Où** : dans la release [`donnees`](../../releases/tag/donnees) :
  `lots.csv` (index des lots collectés) et un fichier `titres-AAAA-MM-JJ.tsv.gz` par jour.
- **Rattrapage** : à chaque passage, le script comble les quarts d'heure manquants sur les
  30 derniers jours, du plus ancien au plus récent (60 lots maximum par passage).

Lancer un passage à la main : onglet **Actions** → *STRILLO · Collecte presse FR* → **Run workflow**.
