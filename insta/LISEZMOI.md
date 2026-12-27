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
- Tâche « STRILLO · Commentaires Instagram » (9 h 37, 12 h 37, 17 h 37, 19 h 37, 21 h 37), PC d'Eddy. Réglage au 27/12 (lu dans la
  tâche, modifiée du 21 au 24/12) : 3 commentaires par passage, **15 par jour au plus** (décision d'Eddy du 22/12 ; 10 avant) ;
  mots en hausse sur 24 h ou sur 6 h, ou très cités, de `cotes.json` (sans drame ni justice ; hommage sobre possible après le décès
  naturel d'une personnalité, sans jamais citer le jeu) ; posts de moins d'1 h d'abord, jamais plus de 18 h, sous des comptes
  OFFICIELS vérifiés seulement (médias français pour au moins la moitié ; clubs, fédérations, événements, cinéma, jeux vidéo,
  marques ; jamais de compte personnel, politique ou de fans) ; navigateur intégré de l'appli Claude, compte @strillo_fr ; ton
  humain, nom du jeu dans 2 commentaires sur 3 sous un média et 1 sur 2 ailleurs ; au début de chaque passage, réponses aux
  personnes qui ont répondu à nos commentaires (5 par jour au plus, 2 par personne et par fil) ; tout est proposé à Eddy et publié
  seulement après son « ok » ; jamais deux fois le même compte dans la journée, arrêt au moindre avertissement d'Instagram.
  Test du 20/12 : sous les posts du Monde (Vance) et de France tv sport (Bleues championnes d'Europe de handball).
  Bilan du 27/12 (79 commentaires en 7 jours) et suite proposée à Eddy : « Plan Instagram », `CLAUDE.md` § 9.
