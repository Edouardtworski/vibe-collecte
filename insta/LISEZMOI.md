# Visuels Instagram (tâches programmées)

- `fin_strillo.mp4` : carton de fin STRILLO (2,4 s, 720×1280, 24 i/s, AAC 48 kHz stéréo), repris de la vidéo « le crieur ».
  À coller après chaque vidéo Gemini (même format) avec ffmpeg concat.
- Tâche du matin « STRILLO · Vidéos Insta du jour » (7 h 52, PC d'Eddy) : 1 à 2 vidéos + 2 photos dans Gemini
  (profil Chrome « STRILLO », extension Claude, téléchargements dans `Téléchargements\STRILLO insta` sans question),
  carton ajouté, brouillons Gmail pour Alice (un par vidéo, un pour les photos : le connecteur Gmail refuse plus d'environ 7 Mo
  par envoi) ; Eddy appuie sur Envoyer (ou répond « ok »). Les réponses d'Alice guident la création : réponse à un mail de vidéo =
  vidéos, à un mail de photos = photos ; elle peut aussi proposer les thèmes du lendemain, traités en priorité.
- Tâche du dimanche « STRILLO · Top, flop et plus chers de la semaine » (8 h 47) : `etude-semaine.yml`, brouillon Gmail pour Alice ; ses réponses à ce mail règlent le contenu et la forme des listes ;
  si elle joint un modèle graphique (PNG, JPG, PDF ou SVG, pas Canva / Figma / .psd), le plus récent est rempli chaque dimanche
  avec les vrais mots et chiffres (une image par liste, jointe au brouillon).
- `top_flop.py` : refait les 3 visuels « Top & flop » d'Alice (1080 × 1350 : couverture « RÉCAP <MOIS> », top, flop) d'après
  son modèle du 20/12 (polices libres Archivo, Archivo Black, IBM Plex Mono, téléchargées au premier lancement ; logo découpé
  dans son visuel « top », que la tâche reprend dans Gmail). Fonds : photos faites dans Gemini (sans vraie personne) liées au
  n° 1 du top et du flop, floutées par le script. Usage : `python3 top_flop.py donnees.json dossier` (voir l'en-tête du fichier).
- Tâche « STRILLO · Demandes d'Alice » (7 h 23, 9 h 23, 12 h 23, 15 h 23, 18 h 23, 21 h 23, 23 h 23, PC d'Eddy) : lit les nouveaux mails d'Alice
  (ses deux adresses ; mails traités marqués du libellé Gmail « STRILLO traité »), fait les visuels demandés (Gemini, `top_flop.py`,
  `etude-joueurs-semaine.yml` pour le top des joueurs), prépare une réponse en brouillon et prévient Eddy (« ok » = envoi).
- 20/12, décision d'Eddy : les trois tâches envoient DIRECTEMENT à Alice (toujours sur son Gmail, jamais sur son adresse pro, où un
  envoi du 20/12 n'est pas arrivé) et préviennent Eddy après ; elles n'écrivent à personne d'autre.
- Tâche « STRILLO · Commentaires Instagram » (9 h 37, 12 h 37, 17 h 37, 19 h 37, 21 h 37), PC d'Eddy. Réglage du 27/12 après-midi (décisions
  d'Eddy, plan Instagram, `CLAUDE.md` § 9) : à chaque passage 3 commentaires et 2 réponses à des lecteurs, **25 par jour au plus tout compris**
  (35 seulement après le bilan du 3/1, avec son accord) ; réponses à ceux qui nous écrivent d'abord ; nom du jeu dans un commentaire sur quatre
  au plus, jamais la même phrase, jamais dans une réponse à un lecteur ; posts de moins de 30 min d'abord, jamais plus de 18 h ; comptes OFFICIELS
  vérifiés seulement (médias pour au moins la moitié ; jamais de compte personnel, politique ou de fans), jamais deux commentaires sous le même
  compte dans la journée ; au premier passage, page « Statut du compte » regardée ; tout est proposé à Eddy et publié seulement après son « ok » ;
  arrêt au moindre avertissement. Le jeu y est ouvert avec `?equipe=1`.
- **Kit quotidien (27/12)** : `soir.py` + `dessin.py`, lancés par `.github/workflows/insta.yml` (release `insta`). Aucun besoin du PC d'Eddy.
  - `duel` : deux mots légers de la revue du matin, de deux rubriques différentes → `duel_story.png` (place libre sous la question pour
    l'autocollant Sondage) et `duel.json` (cours de départ). Tâche « STRILLO · Duel du matin », 7 h 19, envoi direct à Alice.
  - `soir` : le mot qui monte → `soir_image.png` (1080 × 1350), `soir_video.mp4` (1080 × 1920, 9 s, sans son : le crieur, la courbe et le titre de
    presse, le vrai écran du jeu), `resultat_story.png` (duel du matin). Tâche « STRILLO · Mot du soir », 18 h 34, envoi direct à Alice ; premier envoi le 28/12.
  - Mot imposé : `gh workflow run insta.yml -f mode=soir -f mot="LE MOT"` (duel : `mot` et `mot2`). La tâche relit le choix et le change s'il est mauvais.
  - Le crieur est un personnage dessiné (`dessin.py`, fonction `crieur`) : pas d'étiquette « Contenu IA ». Elle reste obligatoire sur les scènes du matin.
- `retro_2026.py` : les trois publications de fin d'année (29, 30, 31/12). Entrée : cours rejoués sur la release `archive` (voir l'en-tête).
- La tâche du matin (scènes IA) est réactivée le 27/12 après-midi (décision d'Eddy « les deux »). Celle du dimanche (top / flop) reste en pause, à voir avec lui.
- **28/12** : duel, envois à Alice et scènes IA du matin en pause ; le mot du soir est publié par Claude dans le Chrome « STRILLO » après l'« ok » d'Eddy (`CLAUDE.md` § 9).
