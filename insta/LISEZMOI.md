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
- Tâches « STRILLO · Commentaires Instagram » (9 h 37, 13 h 37, 18 h 37 : 2 ou 3 commentaires) et « … (soir) » (22 h 07, 0 h 07 : 1
  commentaire), PC d'Eddy : mots en hausse de `cotes.json` (sans drame ni justice), posts de moins de 12 h des médias sur Instagram
  (navigateur intégré de l'appli Claude, compte @strillo_fr), commentaire au ton humain proposé à Eddy, publié seulement après son
  « ok » ; 10 par jour au plus, jamais deux fois le même média dans la journée, arrêt au moindre avertissement d'Instagram.
  Test du 20/12 : sous les posts du Monde (Vance) et de France tv sport (Bleues championnes d'Europe de handball).
