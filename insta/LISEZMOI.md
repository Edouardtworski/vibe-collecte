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
- **28/12 à midi, plan refait avec Eddy (remplace la ligne du dessus pour le Chrome)** : ce sont les commentaires qui amènent du monde sur le profil, pas les publications
  (`CLAUDE.md` § 9). Tâche des commentaires : à chaque passage **3 réponses à de vraies personnes et 2 commentaires**, réponses seulement sous les médias que le compte suit
  (noms exacts dans le texte de la tâche) ou d'autres médias sérieux ; 25 par jour au plus. Les deux tâches « Mot du soir » sont arrêtées ; jusqu'au 1/1 la proposition du
  soir vient de la conversation chantier. Une publication = une image ou un carrousel au format 4:5, le compte officiel du nom du jour identifié dans l'image (c'est ce qui a
  fait les 1 000 vues du 13/12, par l'onglet « Identifié(e) » de la personne), 3 mots-dièse au plus en minuscules, pas d'emoji, un appel à s'abonner. Pas de story, pas de vidéo.
- **Tâche « STRILLO · Réponses rapides Instagram »** (28/12, demande d'Eddy), PC d'Eddy, 8, 10, 11, 13, 14, 15, 16, 18, 20 et 22 h 37 : seulement les réponses à ceux qui nous écrivent ;
  aux autres heures, la tâche des commentaires s'en charge. Rien à répondre = aucun message. « ok » d'Eddy avant de publier ; comprise dans les 25 par jour.
  **Depuis le 28/12 au soir (choix « B » d'Eddy)** : chaque heure à la minute 22, de 8 h 22 à 22 h 22 ; répond SEULE aux messages simples et aimables (sujet léger, première réponse à la personne,
  6 par jour au plus, compte rendu à Eddy après) ; « ok » d'Eddy pour le reste (question ou critique sur le jeu, ironie, désaccord, média ou marque, au moindre doute). À 9, 12, 17, 19 et 21 h, ce
  reste est laissé à la tâche des commentaires, qui passe un quart d'heure après et garde l'« ok » pour tout.
- **Trois rendez-vous (28/12, choix d'Eddy, à partir du 2/1)** : `python3 insta/rendez_vous.py contenu.json dossier` dessine les carrousels ; clés du json : `pourquoi` (4 images ; lundi, mardi, mercredi,
  vendredi, dimanche), `devine` (3 images ; samedi), `siecle` (3 images ; jeudi, textes dans `etudes/une100-textes.json.gz` et `scripts/une100_relu.json`). Modèle : `rendez_vous_exemples.json`. Vérifier chaque
  fait et reprendre la courbe le jour même. Regarder toutes les images avant de les proposer : un texte trop long passe sous le bas de page. La clé `oubli` (« On n'en parle plus ») n'est pas utilisée.

## Publier depuis le navigateur intégré (première vraie publication le 28/12 à 19 h 40 : ISS, 4 images)

Le navigateur intégré de l'appli Claude (là où Eddy est connecté à Instagram sous @strillo_fr) n'a pas d'outil pour joindre un fichier, et une page d'Instagram ne peut rien
aller chercher ailleurs. Les fichiers passent donc d'un onglet à l'autre, sans jamais transiter par le texte de la conversation :

1. **Poser les fichiers sur la branche `insta-out`** du dépôt (branche à part, sans workflow : rien ne se lance) : dans un dossier vide, `git init -b insta-out`, copier les
   images, `git commit`, `git remote add origin https://github.com/Edouardtworski/vibe-collecte`, `git push -f origin insta-out`. Noter le SHA et le `sha256sum` de chaque fichier.
2. **Onglet à soi sur `https://strillo.fr/version.txt`** (un simple texte : aucune visite n'est comptée). En javascript : `fetch` de
   `https://raw.githubusercontent.com/Edouardtworski/vibe-collecte/<SHA>/<fichier>` → base64 → `location.href = 'https://www.instagram.com/robots.txt#v1|nom|type|base64|nom|type|base64…'`.
   Rester sous 1,5 Mo par voyage (une adresse ne dépasse pas 2 Mo) ; au-delà, plusieurs voyages.
3. **Sur `robots.txt`** (même origine qu'Instagram, mais hors de l'appli) : lire `location.hash`, décoder, comparer les SHA-256, ranger les fichiers dans IndexedDB
   (base `strillo_pont`, magasin `fichiers`, clé `nom`), puis `history.replaceState` pour retirer le texte de l'adresse.
4. **Sur `https://www.instagram.com/strillo_fr/`** : cliquer `svg[aria-label="Publication"]` ; dans la fenêtre, donner les fichiers d'IndexedDB au champ
   `input[type=file]` (`DataTransfer`, `input.files = dt.files`, événement `change` avec `bubbles`) ; bouton « Sélectionner un format » → « 4:5 » (sinon l'image est coupée au carré) ;
   « Suivant » deux fois ; légende ; cliquer sur la photo pour identifier le compte ; « Partager » **une seule fois, après l'« ok » d'Eddy du jour** ; vérifier sur le profil ;
   `indexedDB.deleteDatabase('strillo_pont')`. Pour abandonner : croix « Fermer » puis « Abandonner ».

À savoir : `window.open` n'ouvre pas de nouvel onglet dans ce navigateur (il fait naviguer l'onglet en cours) ; le nombre d'images d'un carrousel sur le site est à vérifier
avant la rétro (10 ou 20) ; pas de story ni de sondage depuis un ordinateur ; une vidéo de quelques Mo demanderait plusieurs voyages (pas essayé).

**Première vraie publication (28/12, `instagram.com/p/DhgKvUbEfti/`, 4 images, @iss identifié)** : la marche à suivre a marché du premier coup. À retenir : identifier le compte **avant** d'écrire la
légende (la liste des mots-dièse recouvre ensuite le bas de la fenêtre) ; la légende se colle d'un coup (événement `paste` avec un `DataTransfer` sur le champ `contenteditable`, les retours à la ligne sont
gardés) ; juste après l'arrivée sur `robots.txt`, le premier appel javascript peut être refusé car l'onglet a changé de site : refaire le même appel une fois ; « mention IA » laissée coupée (images dessinées,
pas réalistes) ; fin = « Votre publication a été partagée », puis compter les publications sur le profil.

## Vidéo « Pourquoi tout le monde en parle » (essai du 29/12/2026, demande d'Eddy)
`python3 insta/film.py insta/film_iss.json dossier` : 1080 × 1920, 29 s, en 20 s de calcul ; deux fichiers, `iss_sans_son.mp4` et
`iss_avec_son.mp4` (musique et bruitages fabriqués par le script, donc libres de droits). Ajouter `0,5,12` à la fin : seulement des images
de contrôle à ces secondes. Le dessin sous chaque date (`panne`) et la première scène (`station`) sont propres à l'ISS : à redessiner pour
chaque sujet. Rien n'est publié ; la publication d'une vidéo depuis le navigateur intégré n'a pas encore été essayée.
**Avec une voix** (29/12) : `python3 insta/film.py contenu.json dossier calage.json` ; calage = `{"fichier": enregistrement, "T": débuts des 6 scènes
puis fin, "F": débuts des 4 faits, "morceaux": [[début, fin, instant dans la vidéo], …]}` ; la musique baisse sous la voix. **Les enregistrements
d'Eddy et toute copie de sa voix ne vont jamais dans ce dépôt ni dans une release (publics)** : ils restent dans l'espace de travail de Claude.
Choix d'Eddy : voix copiée (étiquette « Contenu IA » à cocher à la publication), relue par transcription et écoutée par lui avant son « ok ».
**Voix copiée, logiciel retenu (29/12, 20 h 35)** : Chatterbox Multilingual V3 (licence MIT, français), installé dans l'espace de travail
(`/home/claude/kit/voix` : `cb.py`, `serie.py`, `monter3.py` ; modèles repris de huggingface.co, autorisé par Eddy dans ses réglages). Le ton
vient des 10 premières secondes de l'extrait de référence (Eddy y parle avec l'énergie voulue). ~40 s de calcul par phrase, trois prises par
phrase, la meilleure choisie par retranscription et ressemblance ; phrases courtes plus fragiles : les reformuler. Mots difficiles écrits comme
ils se disent (« clé Allène », nombres en lettres).
**Prononciation** (remarque d'Eddy, 20 h 38 : « vingt et un » se dit « vinte et un ») : `insta/prononciation.json`, à appliquer aux textes avant
la voix (20 seul et 80 à 99 : ne pas toucher, le t ne s'y entend pas) et à compléter à chaque remarque. La retranscription ne voit pas ces fautes : comparer
aussi à un vrai enregistrement d'Eddy quand il existe (`compare.py`).

**Publier une vidéo (première fois le 29/12 à 21 h 13, `reel/Dhi6IduyCtF`)** : même chemin que les images, avec trois différences. 1. La voix d'Eddy ne va jamais en clair dans le
dépôt public : fichier chiffré (AES-GCM, clé gardée dans l'espace de travail et donnée seulement à l'onglet), déposé sur `insta-out`, branche vidée juste après. 2. 4 Mo = quatre voyages d'1 Mo
(`v2|numéro|base64`), rangés `part0…3` dans IndexedDB, recollés, SHA-256 vérifié. 3. Dans Instagram : « OK » à l'annonce des reels, format « 9:16 », « Suivant » (couverture = première image), « Suivant », légende,
cliquer à côté pour fermer la liste des mots-dièse, **activer « Ajouter une mention IA »**, « Partager », attendre « Votre reel a été partagé » (~30 s). Pas la peine de réencoder : 4 Mo passent.

## Formats courts (`film_court.py`)

`python3 insta/film_court.py contenu.json dossier [arrets | calage_voix.json]`. Trois genres (champ `genre`) : `devine`, `trois`, `jeu`.
Seuls le contenu et la voix changent. Toujours de vraies courbes (`courbes_mini_json`) et des faits vérifiés le jour même ; dans `devine`, `coupe` = dernier point montré avant la réponse.
Voix : pas de sigle épelé en début de phrase (« Tégévé » passe, « A P L » non), éviter Mâcon (entendu « Macron »), deux ou trois prises par phrase, une seule tâche lourde à la fois (mémoire).
