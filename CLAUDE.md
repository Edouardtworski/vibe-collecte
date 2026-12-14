# STRILLO — consignes pour toute conversation Claude qui travaille sur ce dépôt

Fichier de référence unique. **À lire en entier avant toute modification.** À tenir à jour dans le
même commit que chaque changement de fonctionnement (règle, formule, flux, tâche, réglage).
Dernière mise à jour : 14/12/2026 (**articles d'époque relus : 257 des archives du Temps (sur 346), 136 de plus sur Gallica (2e et 3e passes) → 464** ; **01net lu par Google Actualités : son site refuse les machines GitHub depuis le 13/12** ; **GeoKiosk : Le Monde diplomatique 1956-1996 ajouté (700 lieux), L'Humanité 1997-2011 et unes archivées 1998-2011 en jeu et en duel ; 1996-1997 vides chez Internet Archive** ; **GeoKiosk 1997-2011 : récolte complète des unes archivées et de L'Humanité lancée, villes-prénoms écartées (« Giuliana, Florence et Hussein », « Paris 2012 »)** ; **duels GeoKiosk : attente par petit « pouls » (`geo_pouls.sql`), salon arrêté au bout de 5 min avec « Toujours là ? »** ; **données sortantes de Supabase allégées : robots en réponses compressées, actu solo GeoKiosk refaite une fois par jour, mots qui montent sans revérifier les mots déjà au jeu** ; **finitions « pro » : strillo.fr tout court mène au jeu (ancienne page de cote d'essai retirée), page « Cette page n'existe pas » STRILLO à la place de celle de GitHub, image d'aperçu des liens 1200 × 630 (`og.png`), lien de l'e-mail « Mot de passe oublié » par strillo.fr** ; signature « · bêta » retirée de l'écran « Partager mon coup » ; **« Continuer avec Google » à l'inscription et à la connexion (bouton officiel de Google, la fenêtre affiche strillo.fr), puis écran « Choisis ton pseudo »** ; **présentation en 4 écrans : le mot qui monte dès le 1er écran, plus de « 10 000 strilli offerts » (ça faisait croire que la suite serait payante), classement en %, lien « Je crée mon compte tout de suite »** ; **GeoKiosk : articles d'époque des archives du Temps (1956-1998), vrais titres 1997-2011 par les unes archivées (Internet Archive) et L'Humanité** ; **Admin › 📈 Visites : clics par source (Instagram, X, WhatsApp, Google…), téléphones, nouveaux, inscriptions selon la 1re visite** (`visites.sql`, `page/visite.js`) ; **fenêtre « Suis-nous sur Instagram » (@strillo_fr) une fois par joueur, lien dans Mon compte** ; **partage : bouton Instagram qui fabrique une image de story** ; **GeoKiosk : 328 articles d'époque retrouvés sur Gallica (105 de plus le 13/12, jusqu'à 1945)** ; **courbe d'une position : achat ancien visible sur le bord gauche** ; **bonus de ligue : un seul de chaque type** (`bonus_unique.sql`) ; **bonus de ligue : plus de double dépense sur 2 appuis** (`bonus_doublon.sql`) ; **mot validé jouable tout de suite** ; récolte GeoKiosk 2012-2019 et 2025 finie ; étude des sources de presse gratuites après 1955 ; **Courbes : la bulle de lecture passe dans une bande au-dessus de la courbe** ; **GeoKiosk : récolte 2012-2019 et 2025 relancée par trimestres** (le 8/12 elle avait dépassé les 6 h d'une machine sans rien garder) ; **GeoKiosk : logo réparé (le « i » prenait le style des lignes de liste)** ; **Marché : « Les + cités » déplacé dans la Recherche, Top · Flop · 6 h / 24 h · Catégories sur une ligne** ; **Admin : renommer un mot en attente, nationalités retirées des noms ajoutés automatiquement** (`renommer.sql`) ; **GeoKiosk : 223 articles d'époque retrouvés sur Gallica, recherche élargie à 17 journaux et à 1789-1955** ; **vérification Google Actualités étendue aux mots ajoutés automatiquement** ; **Mon compte et fiche joueur : même rang que le Classement (celui du mois)** ; **Marché sur téléphone : une seule bulle « Catégories » qui se déplie** ; **vitesse : mesure « Juste après la connexion » séparée** ; **Marché sur téléphone : portefeuille en haut, recherche plus grosse juste en dessous** ; **chats de ligue : supprimer, signaler, modération dans l'Admin, liste des mots bannis modifiable** (`ligue_moderation.sql`) ; **après un ordre lancé depuis le Portefeuille, retour au Portefeuille** ; **chat de ligue : mentions « @pseudo » et notification des nouveaux messages** (`ligue_mentions.sql`) ; **Admin : vitesse chez les joueurs en cartes et en mots simples** ; **GeoKiosk : accueil simplifié — partie du jour + 3 tuiles (actu, histoire, thèmes), puis volet « Comment veux-tu jouer ? »** ; **GeoKiosk : on choisit la partie puis comment la jouer — toute partie en solo, en duel direct ou différé, ou contre le Robot** (`geo_modes.sql`) ; **GeoKiosk : « Ce jour-là », modes à thème (Où est né… ?, anciens noms, patrimoine mondial, sport, tableaux), batailles, traités et révoltes de Wikidata dans les époques, deux époques avant 1700, lien vers les archives de l'INA, une d'il y a 100 ans** ; **écran Santé : ligne Google Actualités / Bing** ; **GeoKiosk : vrai article de la presse de l'époque retrouvé sur Gallica** pour 36 événements (1861-1942), lien direct vers la page et court extrait (`gallica_trouves.json`, `geo_gallica.sql`) ; **GeoKiosk : logo « geoKiosk » (globe à la place du o, épingle sur le i) et baseline « L’actu a une adresse. »** ; époques en cartes qui défilent ; **duels sur une année ou une époque** (`geo_histoire.sql` installé, 4 902 manches chargées par `geo-histoire.yml`) ; lien Wikipédia vers la ligne du jour, page de l'événement seulement pour un vrai événement, personne en « En savoir plus » ; Gallica : la recherche directe est bloquée par la BnF, lien vers le calendrier du journal ; **Admin en onglets** (Santé · Mots · Joueurs · Messages · Ligues) ; **échanges entre l'équipe et chaque joueur** (`support.sql`, installé) ; **photo de profil réparée** (envoi sans « upsert ») ; **temps passé par joueur et par jour** (`temps.sql`) ; mesure de vitesse réparée ; **mesures d'usage enfin enregistrées** : ouvertures, fiches, recherches, partages et vitesse n'étaient jamais envoyés à la base ; étude des connexions par jour et par joueur ; **bandeau noir à la même vitesse partout** : le réglage de vitesse ne se faisait pas si le bandeau était caché au chargement, il défilait alors trop vite selon le téléphone ; **mots de drame : « garde à vue » et « mis en examen » n'étaient plus coupés en mots seuls — « a », « en » comptaient comme drame, des sportifs partaient en attente** ; **GeoKiosk sur sa propre page** strillo.fr/geokiosk, mêmes comptes, sa propre icône ; **GeoKiosk « Voyage dans le temps »** : une année ou une époque, « À lire » après chaque réponse, une Gallica du lendemain en lien, bilan « Ce que tu as appris » ; réserve Histoire de GeoKiosk : GDELT 2020-2025, plans de site 2012-2019, Wikipédia toutes époques ; courbes Google vidées de la base, 248 Mo ; essai Gallica 1914 par le navigateur ; étude GeoKiosk par époque : Gallica bloqué par la BnF, GDELT jouable dès ~2021, maquette ; sujets en tendance sur Wikipédia et Google ajoutés au jeu chaque heure ; résultats de la 1re étude tendances ; copie des courbes Google : lecture plus simple avec réessais, étude reportée à la nuit du 8 au 9/12 ; sauvegarde complétée (ligues, saisons, GeoKiosk…) et relue chaque nuit ; robot du matin qui ouvre le jeu ; prévision de place de la base sur la médiane ; doublons de 48 h vérifiés dans un carnet gardé sur GitHub, plus dans la base ; admin prévenu quand un visiteur ouvre la présentation puis quand un joueur s'inscrit ; synonymes : un mot retiré cède ses expressions, LYCÉENS rattaché à LYCÉE ; GeoKiosk : pas les mêmes villes d'un duel à l'autre ; retirer un mot aussi depuis sa fiche (admin) ; GeoKiosk : écran des règles à la première ouverture ; GeoKiosk ouvert à un testeur choisi par Eddy ; étude tendances : courbes Google sorties de la base dans un fichier, analyse de nuit allégée ; GeoKiosk : titres de la grande presse seulement ; revue : rubrique d'après l'article ; GeoKiosk : lieu mystère retiré, 🤖 Robot en duel au hasard ; **GeoKiosk en essai pour l'admin** (jeu de géographie par les titres de presse), **duels 1 contre 1** façon GeoGuessr (direct / différé, ami par lien, membre de ligue, hasard ; titres du jour, de la semaine, du mois, de l'année) et points jusqu'à 5 000 par titre ; ordre depuis une ligue : aussi dans le général et les autres ligues ; classement de ligue : seulement le nombre de mots ; veille tendances : Bluesky de l'AFP ; Marché : Top en premier, « Les + cités » ; premier pas sans attente ; admin : revivre le parcours d'un nouvel inscrit ; récompenses des ligues : trophées, bonus de champion, emblèmes dorés, podium à partager ; ménage de nuit et rubriques des nouveaux mots allégés ; **ligues ouvertes à tous** ; catégories des mots revues chaque nuit ; veille tendances en essai (Google Trends, YouTube, Reddit, Wikipédia) ; revente auto et achats programmés dans les ligues ; pages légales (mentions, confidentialité, conditions) ; nombre de mots au classement Général ; carte « Active les notifications » sur le Marché ; fausses pubs retirées ; chat général retiré aussi sur ordinateur ; nombre de mots au classement de ligue ; messages de chat horodatés ; ménage de la base la nuit, 2 h-3 h ; rapidité : copie de l'appli et photo du jeu dans le téléphone, ordres immédiats, fiches préchargées, réessais, vitesse mesurée ; « Ça monte » à 2 grands médias ; Admin : section Ligues ; présentation : les ligues entre amis ; ligue : plus de bulle noire, durée sous le nom ; mise à jour de l'appli sans la fermer ; partage sur X et les autres réseaux ; lieux jamais en attente : liste automatique + bouton Admin « C'est un lieu » ; monnaie du jeu = les strilli Ⓢ ; ligues entre amis — portefeuille de ligue en onglet du Portefeuille, même écran d'ordre et même présentation que le général, classement en 3 bulles et fil des amis à 24 h, « cartes » renommées « bonus », plus de palmarès dans les ligues, plus de copie du portefeuille général, durée au choix (week-end, semaine, mois, date libre), étapes 1 et 2 — cartes, récap du lundi, notifications —, visibles pour l'admin et 2 testeurs ; Bluesky en plus de Google pour 9 journaux ; cours tenus par la RSS si GDELT se tait ; secours Bing pour les médias lus via Google ; veille RSS dans l'historique d'un an ; entretien automatique de la base et prévision de place ; Admin : retirer n'importe quel mot ; tuiles Top / Flop vivantes ; Revue limitée à 2 éditions ; e-mails par Brevo ; version école : décisions et maquette ; adresse strillo.fr ; mots auto liés à la justice ou au terrorisme en attente ; groupes de presse comptés comme un seul site ; ajout d'un mot bien visible dans la recherche ; ajout automatique à 6 sites ; revente automatique à une date ; « Ça monte » réservé aux mots vus par ≥ 3 grands médias ; Paris Match, actu.fr et suppléments magazine passés en rang 3 ; achat programmé depuis l'écran d'achat ; Marché allégé + « premier pas » du nouveau joueur ; revue : onglets Lire / Écouter, journaux radio ; FLASH en retard ; bouton La Revue).

---

## 0. Règles de travail (non négociables)

### Avec Eddy
- Eddy (Edouard Tworski) est le porteur du projet. **Débutant technique** : réponses en français,
  courtes, simples, sans jargon, « pas de romans ». Décisions posées en choix multiples quand il y a
  plusieurs options.
- Il voit l'appli sur son téléphone : expliquer ce qu'il verra à l'écran, pas le code.
- Ne jamais lui demander de taper une commande. Lui demander une action seulement quand c'est
  impossible autrement (ex. coller un secret dans GitHub).

### Sécurité
- **La clé secrète Supabase (service_role) n'est jamais donnée à Claude.** Eddy la colle lui-même dans
  les secrets GitHub (`SUPABASE_URL`, `SUPABASE_SERVICE_KEY`). Ne jamais la demander, l'afficher, l'écrire.
- Claude ne tape jamais d'identifiant ni de mot de passe.
- La clé publique Supabase (`page/config.js`) est faite pour être publique.

### Une seule conversation « chantier »
- Plusieurs conversations peuvent exister en parallèle (questions, bugs, analyses). **Une seule
  modifie le jeu** (code, base, tâches) à un moment donné. Les autres lisent, cherchent, proposent.
- Avant de modifier : `git pull`. Après : commit + push tout de suite, message en français.
- Pour une petite correction hors chantier : vérifier dans `git log` que personne n'a touché au même
  fichier dans l'heure, et ne jamais rejouer un fichier SQL entier (seulement la fonction concernée).

### Vocabulaire à l'écran (décisions juridiques)
- On **investit** des points ; le joueur a un **pseudo** (jamais « nom de trader ») ; jamais « mise », « miser », « pari », « parier », « cote » au sens pari.
- Pas de « parts », pas de « frais », pas de « trader » / « trading ».
- Les titres s'affichent **sans le signe $** (il existe en base : `$MACRON` ; l'écran montre `MACRON`).
- **La monnaie du jeu s'appelle les « strilli », symbole Ⓢ** (4/12 au soir, décision d'Eddy ; de l'italien *strillo* = cri, *strilloni* =
  crieurs de journaux). À l'écran : « 10 000 Ⓢ » après un nombre, « strilli » dans les phrases (invariable : « tes strilli ») ; jamais
  « pts » ni « points » pour la monnaie (« points » reste pour les points de pourcentage). Les textes venus de la base (erreurs,
  notifications, annonces) sont convertis par `monnaie()` (page : `dire`, écran d'ordre ; `alertes.py` avant chaque envoi).
  Dans la page, le caractère Ⓢ est remplacé à l'affichage par un **petit S rond vert-jaune** (`.sx`, `logoStrilli` : observe la page
  et remplace chaque Ⓢ, même dans les textes ajoutés plus tard) ; les notifications téléphone gardent le caractère Ⓢ.
- Strilli jamais achetables ni revendables ; jamais de lot de valeur aux gagnants.
- Neutralité : pas de score de tonalité (positif/négatif) ; on cote l'attention médiatique.
- Baseline : « Ne suivez plus l'actualité. Jouez-la. »

### Ne pas régresser
- Toute règle visible par le joueur doit rester expliquée dans l'écran « Comment est calculé ce cours ? »
  (`#e-calcul` dans `page/jouer.html`). Changer une règle = changer ce texte dans le même commit.
- Ne jamais supprimer une fonctionnalité listée en section 5 sans accord explicite d'Eddy.
- Les fichiers SQL sont rejouables mais **dans l'ordre** (section 3.3). Rejouer `univers.sql` seul
  écrase des fonctions corrigées ensuite : il faut alors rejouer `vivant.sql`, `correctifs.sql`, `pression.sql`, puis `rapide.sql`.
- Une correction ponctuelle de données (ex. `reprise_trou.sql`) **n'est pas idempotente** : ne jamais la rejouer.

---

## 1. Le jeu en bref

Jeu gratuit de simulation : chaque joueur reçoit **10 000 points** et les **investit** sur des mots de
l'actualité (personnes publiques, pays, sujets). Le cours d'un mot suit **la place qu'il prend dans la
presse francophone**, plus un petit effet des ordres des joueurs. Classement à la valeur totale.

- Univers ouvert : un joueur tape n'importe quel mot ; s'il n'est pas sur liste noire il est coté
  sur-le-champ (213 mots pré-remplis au départ, `depart.json`).
- Interdits : personnes privées, victimes et mis en cause de faits divers, mineurs, santé d'une personne.
- Bêta familiale en cours (2 joueurs, ~10 attendus). Pas de ligues ni de saisons pendant la bêta.

Adresses :
- Jeu : **https://strillo.fr/jouer.html** (2/12 au soir, domaine acheté par Eddy chez OVHcloud, 3 ans payés ; zone DNS OVH : 4 A
  185.199.108-111.153 + 4 AAAA 2606:50c0:8000-8003::153 + `www` CNAME `edouardtworski.github.io.` ; GitHub Pages → Custom domain
  `strillo.fr`, « Enforce HTTPS » à cocher quand le certificat est émis). L'ancienne adresse
  https://edouardtworski.github.io/vibe-collecte/jouer.html redirige vers la nouvelle (les scripts qui relisent les fichiers publiés
  — `cotes_fichier.py`, `decouverte.py` — gardent l'ancienne adresse et suivent la redirection). Supabase Auth → URL Configuration :
  Site URL `https://strillo.fr/jouer.html` (était `http://localhost:3000` : les liens « mot de passe oublié » ne marchaient pas),
  redirections autorisées `https://strillo.fr/**`, `https://www.strillo.fr/**`, ancienne adresse. Changement d'adresse = chaque joueur
  se reconnecte une fois, réinstalle l'icône et réactive les notifications.
  « Enforce HTTPS » activé par GitHub (3/12).
- **E-mails du jeu (3/12)** : le facteur gratuit de Supabase n'envoie qu'aux membres de l'équipe Supabase (2/h) → « mot de passe
  oublié » ne marchait pas pour les joueurs (cas Nath). Envoi par **Brevo** (compte d'Eddy, offre gratuite 300/jour) : domaine
  strillo.fr authentifié (zone OVH : TXT `brevo-code:…`, CNAME `brevo1._domainkey` / `brevo2._domainkey`, TXT `_dmarc`, SPF avec
  `include:spf.brevo.com`) ; expéditeur `STRILLO <noreply@strillo.fr>` ; Supabase → Auth → SMTP : `smtp-relay.brevo.com:587`,
  identifiant `c67f33001@smtp-brevo.com`, clé SMTP « Supabase2 » collée par Eddy (secret, jamais vu par Claude) ; blocage des IP
  non autorisées **désactivé** pour les clés SMTP (Supabase envoie depuis des IP variables). La clé expire après **90 jours sans
  envoi** : si les e-mails ne partent plus, regarder d'abord là. Modèle « Reset password » traduit en français. `resetPasswordForEmail`
  sans `#compte` dans `redirectTo` (le lien ajoute ses propres `#access_token…`). Le lien de l'e-mail reconnecte le joueur ; à l'arrivée (`PASSWORD_RECOVERY`), écran plein « 🔑 Choisis ton nouveau mot de passe » (`#nmdp`, 2 saisies, « Enregistrer et jouer » → Marché ; 3/12, remarque d'Eddy : « arriver sur Mon compte sans mot de passe » n'était pas clair). strillo.com pris (depuis 2012) ; strillo.net libre (non acheté).
  **contact@strillo.fr** (5/12, demande d'Eddy, pour les comptes X et Instagram du jeu) : redirection OVH (MX Plan, sans boîte, « ne pas conserver de copie ») vers le Gmail d'Eddy ; champs MX de strillo.fr chez OVH (mx1/mx2/mx3.mail.ovh.net). Envoi depuis Gmail « en tant que » `STRILLO <contact@strillo.fr>` par Brevo (`smtp-relay.brevo.com:587`, clé SMTP « Gmail » collée par Eddy) ; Gmail répond avec l'adresse à laquelle le message a été envoyé.
- Page publique de cote (ancienne, 38 titres d'essai) : **retirée le 13/12** (décision d'Eddy) — `page/index.html` renvoie vers `jouer.html` en gardant `?…` et `#…` ; `cours.py` fabrique encore `site/cours.json`, que plus rien n'affiche.
- **Finitions du 13/12** (Eddy partage le jeu en dehors du cercle familial : « traquer tous les petits détails qui font que l'app n'est pas pro ») : `page/404.html` (page « Cette page n'existe pas » aux couleurs du jeu, servie par GitHub Pages pour toute adresse inconnue) ; image d'aperçu `page/og.png` (1200 × 630 : logo, slogan, carte « le mot qui monte » ; balises `og:image` et `twitter:card summary_large_image` dans `jouer.html` et `index.html`) ; **e-mail « Mot de passe oublié »** : modèle Supabase (Auth → Emails → Reset password) au lien `https://strillo.fr/jouer.html?token_hash={{ .TokenHash }}&type=recovery` au lieu de `{{ .ConfirmationURL }}` (adresse technique de la base) ; la page échange le jeton (`verifyOtp`, type `recovery`) puis ouvre l'écran « 🔑 Choisis ton nouveau mot de passe » (`#nmdp`).
- Dépôt : https://github.com/Edouardtworski/vibe-collecte (public, compte GitHub `Edouardtworski`)
- Supabase : projet `strillo`, réf. `kyuryckivpqgoqqwsplv`, offre gratuite. Admin du jeu : edouard.tworski@gmail.com.

---

## 2. Architecture (tout est gratuit)

```
GDELT (fichiers « translation » toutes les 15 min)
   │  scripts/collecte.py  ── release GitHub « donnees » (titres du jour, lots.csv)
   ▼
GitHub Actions  collecte.yml  (déclenché toutes les 15 min)
   │  scripts/presse.py   ── envoie la presse à Supabase, fait avancer la formule F6 de chaque mot
   │  scripts/alertes.py  ── reventes auto, badges, notifications téléphone
   │  scripts/rattrapage.py courbes --nouveaux ── courbe d'un an des nouveaux mots
   │  publie page/ sur GitHub Pages
   ▼
Supabase (PostgreSQL + Auth + Realtime + Storage)  ◄──  page/jouer.html (appli web, installable)

En parallèle :
GitHub Actions rss.yml ── scripts/rss.py ── release « rss » (veille RSS des grands médias, toutes les 5 min)
   └─ lue par presse.py : les articles RSS entrent dans les cours avec ceux de GDELT (sans doublons)
GitHub Actions tendances.yml ── scripts/tendances.py ── table `tendances` (essai, séparé du jeu, § 6 bis)
```

### 2.1 Déclenchement
- **cron-job.org** (compte d'Eddy) lance `collecte.yml` via l'API GitHub à **:00, :15, :30, :45**
  (+ ~30 s). C'est le déclencheur principal (événement `workflow_dispatch`).
- Secours : planning GitHub `7,22,37,52 * * * *` dans `collecte.yml` (GitHub le décale souvent).
- `concurrency: collecte` : jamais deux passages en même temps.
- **Le PC d'Eddy n'est plus nécessaire** (l'ancienne tâche planifiée Windows `collecte.ps1` est arrêtée).
  Il ne sert que quand Claude modifie la base via l'éditeur SQL (section 7).

### 2.2 Étapes de `collecte.yml` (dans l'ordre)
1. Checkout + branche `amorce` (historique du PC, utilisée une seule fois au tout premier passage).
2. `collecte.py` : quarts d'heure manquants sur 30 jours, 60 max par passage.
3. `cours.py` : calcule `site/cours.json` pour l'ancienne page publique, copie `page/*` dans `site/` (téléchargement des titres essayé 3 fois : un raté passager de GitHub faisait échouer tout le passage et envoyait un e-mail d'échec à Eddy, 5/12).
4. `presse.py` : envoi à Supabase (y compris les **lots arrivés en retard**, plus anciens que le dernier lot de
   Supabase : ils sont envoyés, puis **tous les mots** sont marqués `a_recalculer` et recalculés sur 31 jours, 40 par
   passage) + recalcul des cours (par paquets de 20 mots) + **ménage de nuit** (5/12, décision d'Eddy : entre 1 h et 2 h UTC = 2 h-3 h à Paris,
   moment où l'on joue le moins ; vieux articles effacés par 1 000, titres de 7 à 10 jours vidés par 250 (6/12 : chercher depuis le début dépassait le délai), 6 min au plus par passage,
   puis `menage_nuit()` = courbes de plus d'un mois tassées, puis **catégories revues** (`reclasser_lot`, paquets de 3 mots, 150 s au plus
   par passage, `categories.sql`) ; le jour, au passage de :00, rubrique des nouveaux mots « Autres » : 3 au plus, mot par mot (`deviner_cat`, chacun revu au plus toutes les 6 h via `cat_revu`) — 6/12 : `menage_heure()` (20 mots d'un coup) dépassait le délai à chaque heure et n'est plus appelée)
   + pré-remplissage des mots de `depart.json` pas encore cotés.
3 bis. `saisons.py` (continue-on-error) : clôt toute saison finie et pas encore clôturée (`cloturer_ligues` puis `cloturer_saison`, § 5 Saisons).
4 ter. `flash.py` (continue-on-error) : FLASH repéré puis publié 30 min plus tard, un par heure au plus (§ 5).
5 quinquies. `radio.py site/radio.json` et `videos.py site/videos.json` (continue-on-error) : journaux radio de l'onglet
   « 🎧 Écouter » et vidéos courtes des médias de « 📺 Regarder » (§ 5).
5 sexies. `geokiosk.py site/geokiosk.json` (continue-on-error) : partie GeoKiosk du jour (§ 5), fabriquée une fois par jour (heure de Paris) puis recopiée depuis le fichier publié ; installe babel si besoin. Le même passage ajoute les lieux du jour (40 au plus) à la réserve des duels `geo_lieux`. Puis (8/12) les fichiers de la release `histoire` sont téléchargés et rangés par `histoire.py publier` dans `site/histoire/` (`index.json` + un fichier par année ou par époque) pour le « Voyage dans le temps ».
4 bis. `revue.py` (continue-on-error) : **revue de presse**, édition du matin au premier passage après 7 h (Paris), du soir
   après 18 h 30 (§ 5, décision d'Eddy du 1/12 : 7 h gardé, peu d'articles entre 7 h et 8 h) ; `REVUE_FORCER=matin|soir` (entrée `revue_forcer` du lancement à la main) la refait.
5. `alertes.py` (continue-on-error) : `executer_ordres_auto`, `verifier_tous_badges`, notifications.
5 ter. `decouverte.py` (continue-on-error, au passage de :00 seulement) : **mots qui montent** cotés automatiquement (§ 4.4). Puis `decouverte.py tendances site/tendances-vus.json` : **sujets en tendance** ajoutés (§ 4.4).
5 bis. `sante.py` (continue-on-error) : vérifie la santé de la collecte et alerte l'admin (voir § 2.4).
5 quater. `cotes_fichier.py site/cotes.json` (continue-on-error) : **cours publiés en fichier** avec la page (décision d'Eddy
   du 1/12). `toutesCotes()` dans `jouer.html` lit ce fichier, puis seulement les mots à effet joueurs non nul et les mots cotés depuis la fabrication du fichier
   (`titres.cree_le` > `genere`, ou **`titres.valide_le` > `genere`** — 13/12, cas GÉRARD FILOCHE : un mot validé par l'admin, créé avant le fichier, restait introuvable jusqu'au fichier suivant, 15 à 20 min ; 1/12 : un mot tout juste créé restait introuvable jusqu'au passage suivant ; de plus, le
   mot qu'on vient de coter est ajouté aussitôt à la liste) ; si le
   fichier manque ou a plus de 40 min → lecture de la base par pages (`toutesCotesBase`).
   Le fichier porte aussi `grands` (2/12) : {mot: [grands médias en 24 h, minute]} pour les mots candidats à « Ça monte »
   (≥ 3 mentions, en hausse, non sensibles), compté par `pourquoi` comme le FLASH, gardé d'un passage à l'autre (fichier publié
   relu), jamais comptés d'abord puis plus de 3 h ; 80 appels / 120 s au plus par passage. Sans ce champ, pas de filtre.
   Rafraîchissement de la page (1/12, décision d'Eddy : moins de données envoyées par Supabase, limite gratuite 5 Go/mois) :
   `charger` toutes les 2 min (et à chaque mise à jour des cours), rien en arrière-plan, rechargement au retour après > 1 min ;
   fil des ordres 30 s ; chat 60 s (+ temps réel).
6. Courbes d'un an des nouveaux mots (continue-on-error) ; à 02 h UTC, `rattrapage.py archiver`.
7. Relance de la veille RSS si elle ne tourne plus.
8. Publication GitHub Pages (2 essais), **seulement si les scripts de `site/jouer.html` démarrent** (`scripts/verif_page.py`, `node --check` de chaque bloc ; sinon l'ancienne page reste en ligne — 3/12, page cassée 10 min par un commentaire mal placé).

### 2.4 Santé de la collecte et alertes
- `presse.py` écrit une ligne `sante` (source `gdelt`) à chaque passage ; `rss.py` une ligne (source `rss`) toutes
  les 15 min (nouveaux articles, flux en panne) et, toutes les heures, le **recoupement** : part des titres RSS
  (vus depuis plus d'1 h) retrouvés dans les titres GDELT **du jour ou de la veille** (2/12 : avec le jour seul, la mesure tombait
  à 1-2 % chaque matin — GDELT en retard, articles de la veille relus au redémarrage de la veille RSS). Le 30/11 : **~16 %** seulement.
- `scripts/sante.py` (après chaque collecte + `veille-sante.yml`, GitHub, à :11 et :41, indépendant de cron-job.org)
  alerte l'admin si : base > 400 Mo (`taille_base`, offre gratuite 500 Mo ; 225 Mo le 1/12) ; dernier quart d'heure GDELT > 60 min (critique) ; dernier passage de collecte > 40 min
  (critique) ; < 7 quarts d'heure en 3 h ; veille RSS muette > 40 min ; **un média RSS en panne dans tous les relevés de la dernière heure** (3/12, décision d'Eddy : l'ancienne règle « ≥ 8 flux en panne dans le dernier relevé » sonnait pour des pannes passagères de 5 min). **Base lente** (4/12) : chaque contrôle chronomètre une recherche
  rare dans `presse` ; alerte au-delà de 3 s (normal < 0,5 s). **Place** (4/12) : une fois par jour, ligne `base` dans `sante` (taille,
  grosses tables, lignes périmées, dernier ménage, vitesse) et prévision : croissance par jour depuis la plus ancienne ligne `base`
  (14 jours gardés ; 7/12 : **médiane** des croissances jour après jour, un gros ajout ponctuel comme les courbes Google du 6/12 ne fausse plus la prévision), alerte si 450 Mo seront atteints dans moins de 30 jours ; alerte si `presse` a plus de 60 000 lignes périmées. Même alerte pas
  répétée avant 3 h. Envoi : notification téléphone (si activée), bandeau dans le jeu (`mes_annonces`), écran Admin.
- **Robot du matin** (7/12, demande d'Eddy) : `robot.yml` (7 h 41 Paris, aussi à la main) / `scripts/robot_matin.py` ouvre strillo.fr/jouer.html dans un vrai navigateur (Playwright, Chromium, écran de téléphone) comme un nouveau visiteur : aucune erreur de script, présentation ouverte, ses écrans (bouton « Suivant » touché tant qu'il est là, 8 fois au plus ; 13/12 : il en touchait toujours 5 et a échoué quand la présentation est passée à 4 écrans), formulaire d'inscription ; fichiers publiés frais (`cotes.json` < 40 min et > 1 000 mots, `radio.json`, `videos.json`) ; revue du jour (après 8 h) et bandeau lus avec la clé publique (bandeau : 3 essais à 30 s d'écart, un passage de collecte le ralentit parfois au-delà de 3 s, 13/12). Problème → alerte admin (`envoyer_alertes` de `sante.py`, clé `robot-matin`) et workflow en échec. Le robot n'est jamais compté comme visiteur (`navigator.webdriver` dans `noterVisite`).
- Écran Admin → « Santé de la collecte » : voyants, barres par heure sur 24 h (GDELT titres / RSS articles),
  flux en panne, recoupement, **base de données** (taille, Mo par jour, jours restants, recherche test, ménage de la presse ; 4/12), alertes **des dernières 24 h**, les plus anciennes (jusqu'à 3 jours) derrière « Voir plus » (3/12, décision d'Eddy).

### 2.3 Secrets et réglages GitHub
- Secrets : `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` (posés par Eddy).
- GitHub Pages : source = GitHub Actions (environnement `github-pages`).
- Permissions des workflows : `contents: write` (releases), `pages`, `id-token`, `actions: write`.

---

## 3. Données et stockage

### 3.1 Releases GitHub (fichiers, pas de base)
| Release | Contenu | Durée |
|---|---|---|
| `donnees` | `lots.csv` (index : `ts, articles_fr`) + `titres-AAAA-MM-JJ.tsv.gz` (lot, source, url, titre) | fenêtre de collecte 30 j ; fichiers jamais effacés |
| `archive` | un an de titres (`titres-*.tsv.gz`, 364 j rattrapés le 30/11/2026, ~286 Mo) + `complet.txt` | an glissant, complété chaque nuit depuis `donnees` |
| `rss` | `rss-AAAA-MM-JJ.tsv.gz` (vu, publié, média, url, titre) | veille en cours |
| `sauvegardes` | `sauvegarde-AAAA-MM-JJ.json.gz.enc` : tables des joueurs (joueurs, positions, ordres, reventes auto, présences, badges, réactions, messages, signalements, remarques, suivis, valeurs, notifications, abonnements, événements), liste noire, `titres`, `flashs` et comptes Auth ; **chiffré** AES-256 (`openssl enc -d -aes-256-cbc -pbkdf2 -pass` = clé secrète Supabase, qu'Eddy seul détient) car la release est publique ; `sauvegarde.yml` chaque nuit à 3 h 17 UTC (la collecte la relance si la dernière réussie a plus de 26 h : le planning GitHub a sauté celle du 3/12) (2/12 : l'offre gratuite Supabase n'a aucune sauvegarde) ; presse et courbes non copiées (reconstruites depuis l'archive) ; **7/12** (demande d'Eddy) : tables ajoutées — achats programmés, saisons et résultats, toutes les tables des ligues, duels GeoKiosk et testeurs, visiteurs, gros mots, lexique, mots de drame, rubriques, clés des notifications (`cles_push`) — une table illisible fait échouer la sauvegarde ; **relue chaque nuit** : le fichier déposé est re-téléchargé, déchiffré et comparé table par table à la base (`scripts/verifier_sauvegarde.py`, au moins 95 % des lignes, chaque joueur avec son compte) ; échec = e-mail de GitHub | 30 dernières nuits |

`lots.csv` : `articles_fr` = nombre d'articles FR du lot ; **`00` = lot vérifié vide** (vraiment
absent chez GDELT depuis plus de 6 h) ; `0` ancien format, redemandé s'il a moins de 2 jours.

### 3.2 Supabase — tables
- Presse et cours : `presse` (lot, texte normalisé, titre, source, url ; 31 j ; titre/url effacés après 7 j),
  `presse_lots` (lot, volume ; 31 j), `titres` (état F6 de chaque mot : m, v, plancher, dernier_lot,
  dernier_mention, expressions, cat, statut, sensible, motif, rattrape, cree_par), `cours` (base, var24h,
  var1h, var6h, mentions24h, maj), `courbes` (titre, mois, pas 1/24/168 h, `v int[]` = prix × 10),
  `liste_noire`, `rubriques`, `lexique` (catégorisation), `mots_drame` (lexique des drames).
- Joueurs : `joueurs` (solde, pseudo, avatar, masque, admin, jours_bonus), `positions` (quantite,
  bonus_entree…), `ordres`, `ordres_auto` (revente auto haut/bas), `presences` (jours joués),
  `badges`, `reactions`, `messages`, `signalements`, `gros_mots`, `remarques` (retours joueurs),
  `abonnements_push`, `notifications`, `cles_push` (clés VAPID, lisibles par le serveur seulement),
  `evenements` (mesures d'usage).
- Storage : seau `avatars` (public, 2 Mo, jpeg/png/webp, un dossier par joueur).
- Auth : e-mail + mot de passe (`signUp`, `signInWithPassword`, mot de passe oublié).
  **Confirmation d'e-mail non exigée pendant la bêta** (`exige_email()` renvoie false).
- Realtime : `messages` (chat, canal `chat-general`). Le fil des ordres se recharge à chaque mise à jour.
- La limite de l'API (1 000 lignes par réponse) impose de lire les courbes via `courbe_json` / `courbes_mini_json`.

### 3.3 Fichiers SQL — ordre d'application
| Ordre | Fichier | Rôle |
|---|---|---|
| 1 | `schema.sql` | tables de base, `investir`/`retirer` d'origine, vues `classement`/`cotes` |
| — | `cours_auto.sql` | **obsolète** (ancienne cote via pg_cron), annulé par `univers.sql` |
| 2 | `compte.sql` | profil, photo, remarques, suppression de compte, fil des ordres |
| 3 | `joueurs.sql` | fiche joueur, portefeuille masqué |
| 4 | `univers.sql` | presse, F6 (`avancer_titre`), courbes, catégories, `coter`, `pourquoi`, ménage |
| — | `courbes.sql` | migration ponctuelle **faite** (table `historique` supprimée) |
| 5 | `chat.sql` | chat général |
| 6 | `vivant.sql` | effet joueurs, badges, série, revente auto, réactions, notifications |
| 7 | `correctifs.sql` | décisions post-audits du 30/11 (série, bonus non encaissable, mots sensibles, mesures) |
| 8 | `pression.sql` | effet joueurs : aller-retour neutre |
| 9 | `admin.sql` | back-office (joueurs, remarques, modération du chat) + annonce des mots validés |
| 11 | `sante.sql` | table `sante` (une ligne par passage GDELT, par relevé RSS, par alerte), `admin_sante`, `mes_annonces` étendu aux alertes |
| 12 | `revente.sql` | revente automatique : colonne `ordres_auto.mode` (`pct` / `cours` / `pts` / `date`), colonne `quand` (mode `date`, 2/12 : revendre à la première mise à jour après cette heure, avant la fin de la saison), `regler_auto(t, haut, bas, mode, quand)`, `executer_ordres_auto` (renvoie aussi `mode`) |
| 13 | `decouverte.sql` | mots ajoutés automatiquement : colonne `titres.auto`, `coter_auto` (serveur), `admin_auto`, `admin_retirer_auto` |
| 14 | `vitesse.sql` | vue `cotes` : bonus joueurs calculé seulement pour les mots ayant un ordre en 24 h (sinon prix = base) ; `nettoyer_presse` allégé + `menage_heure` (courbes, catégories ; passage de :00 seulement) ; `mots_en_attente(n = 15)` : les 15 plus anciens (champ `total`), la liste entière dépassait le délai de l'API ; `analyser_mot` réécrit (recherche par l'index trigramme expression par expression : ~10 s → 0,2 s pour un mot rare) |
| 15 | `six.sql` | variation sur 6 h : colonne `cours.var6h`, déclencheur `cours_var6h` (sans toucher `avancer_titre`), vue `cotes` avec `var6h` à la fin |
| 16 | `masse.sql` | colonne `titres.en_masse` (mots ajoutés par liste, `decouverte.py liste`) ; `admin_auto` ne montre plus que les mots repérés chaque heure |
| 17 | `taille.sql` | `taille_base()` (serveur seulement) pour l'alerte « base > 400 Mo » de `sante.py` |
| 18 | `rapide.sql` | `avancer_titre` (F6 inchangée) : `mentions24h` tenu à jour sans relire 24 h de presse (0 si aucune mention depuis 24 h, sinon ancienne valeur + nouveaux quarts d'heure − quarts d'heure sortis ; recompte complet après un trou > 24 h ou un recalcul) — remplace la version d'`univers.sql` |
| 19 | `rattacher.sql` | `mots_en_attente` : mots demandés par les joueurs d'abord, champs `joueur` et `proches` ; `admin_rattacher(t, cible)` ; `admin_retirer_attente(t)` |
| 20 | `qualite.sql` | `rang_media(source)` (1 presse de référence, 2 grands médias et grande presse régionale, 3 autres ; 2/12, décision d'Eddy : Paris Match, actu.fr et les suppléments magazine `madame.lefigaro.fr`, `tvmag.lefigaro.fr` en rang 3 — rejouer seulement `rang_media`) ; `pourquoi` et `bandeau` montrent d'abord les articles des 24 h, puis par rang, puis les plus récents (ne change pas les cours) |
| 21 | `suivis.sql` | mots suivis (`suivis`, `suivre`, `alertes_suivis`) ; courbe du portefeuille (`valeurs` : un point par joueur et par heure, `noter_valeurs` appelé par `presse.py`, `ma_courbe`) ; historique reconstitué une fois depuis les ordres et les courbes |
| — | `recaler.sql` | recalage ponctuel des achats après le recalcul des cours du 1/12 (France seulement) : achats encore détenus, écart > 10 % au cours recalculé de leur heure → prix recalculé, parts recalculées, points investis inchangés ; **non appliqué** : aperçu du 2/12 à 7 h (tous les joueurs perdaient de 300 à 3 500 pts), décision d'Eddy « ne rien faire » ; fonction supprimée de la base — **ne pas appliquer** |
| 22 | `revue.sql` | table `revues` (une ligne par édition de la revue de presse, `cle` = `AAAA-MM-JJ-matin` / `-soir`, `donnees` jsonb), lisible par tous |
| 23 | `flash.sql` | table `flashs` (mot repéré, var1h, `detecte_le`, `publie_le`), lisible quand publié |
| 24 | `saisons.sql` | saisons mensuelles : tables `saisons` (id `AAAA-MM`, numero, debut, fin heure de Paris, mode `gain`/`remise`, `cloturee`, `palmares` jsonb) et `resultats` (rang, nb, pct, valeur, depart, palier, meilleure position) ; `saison_courante`, `palier(rang)`, `distinctions()` (paliers de la dernière saison clôturée = avantages du mois), `_calcul_saison` (classés = ≥ 1 ordre dans la saison ; départ = 10 000, ou en mode `gain` la 1re valeur horaire du mois), `classement_saison(s)`, `trophees(j)`, `cloturer_saison(s)` (serveur : résultats, paliers, palmarès, saison suivante créée, **remise à 10 000** si la suivante est en mode `remise` : `ordres_auto` et `positions` vidés, `solde` = 10 000) ; saisons insérées : `2026-12` (n° 0, `gain`), `2027-01` (n° 1, `remise`) |
| 25 | `serie.sql` | `pointer()` sans plafond : +50 pts par jour joué, tout le temps (remplace la version de `correctifs.sql`) |
| 26 | `achats.sql` | **achats programmés** (2/12) : table `achats_prog` (mode `cours` sens `sous`/`dessus` + seuil, ou `moment` + `quand` ; `expire` = 7 jours au plus et fin de la saison en cours ; statut `attente`/`fait`/`annule`/`expire`/`echec`) ; `reserve_achats(uid)` ; `investir_pour(uid, t, montant)` (même corps que `investir` de `correctifs.sql`, **à garder identique**) ; **`investir` redéfini** (refuse de dépenser les points réservés) ; `programmer_achat`, `annuler_achat` (joueur) ; `executer_achats_prog()` (serveur, appelé par `alertes.py`) |
| 27 | `retrait.sql` | **retirer n'importe quel mot coté** (3/12, décision d'Eddy) : `admin_retirer_mot(q, noire, confirmer)` — sans `confirmer` = aperçu (détenteurs, valeur, achats programmés) ; avec : positions revendues au cours (`retirer_pour`), message `notifications.type = 'retire'` à chaque détenteur, achats programmés annulés, reventes auto et suivis effacés, `statut = 'refuse'` (expressions gardées) et, si `noire`, expressions en liste noire ; `mes_annonces` étendu à `retire` / `retire_envoye` (remplace la version de `sante.sql`) |
| 28 | `index_presse.sql` | index trigramme de `presse` sans liste d'attente (`fastupdate = off`, 4/12, cas HANDBALL) ; `vacuum (analyze) presse` à lancer à part |
| 29 | `entretien.sql` | **entretien automatique** (4/12) : ménage automatique plus fréquent (`autovacuum_*_scale_factor` 0,02 sur `presse`, 0,05 sur `titres`, `cours`, `courbes`) ; source `base` dans `sante` ; `etat_base()` (serveur : taille, 8 plus grosses tables, lignes périmées, dernier ménage) ; `admin_sante` renvoie aussi la dernière ligne `base` (remplace la version de `sante.sql`) |
| 30 | `ligues.sql` | **ligues entre amis, étape 1** (4/12) : tables `ligues` (nom, emo, `theme` = clé de `titres.cat` ou null, `porte` `commun`/`ligue`, `code`, `organisateur`), `ligue_membres` (solde du portefeuille de ligue, `copie_le`, `lu`), `ligue_positions`, `ligue_ordres`, `ligue_messages` (joueur null = message du jeu), `ligue_resultats` (palmarès) ; aucune table lisible directement ; `creer_ligue`, `apercu_ligue(code)`, `rejoindre_ligue(code, copie)`, `quitter_ligue`, `regler_ligue` (organisateur), `mes_ligues`, `ligue_detail` (classement du mois via `_scores_ligue(lid, saison)` : commun = `_calcul_saison`, ligue = valeur / 10 000 ; mots des amis il y a 24 h via `_mots_differes`), `ligue_palmares`, `investir_ligue` / `retirer_ligue` (au `prix(t, joueur)`, sans effet sur les cours ni la pression), `recopier_ligue` (7 jours), `envoyer_ligue` / `messages_ligue`, `cloturer_ligues(s)` (serveur, appelé par `saisons.py` **avant** `cloturer_saison` : palmarès, notifications `lg_mois`, puis portefeuilles de ligue remis à 10 000) ; **étape 2** (même jour) : `ligue_cartes` (5 par mois et par ligue, `jouer_carte(lid, carte, cible, t)` ; Double = `q × (prix fin − px0)` ajouté au score, Gel = achats du mot gelé dans la fenêtre retirés du score avec le portefeuille habituel et achat refusé dans un portefeuille de ligue, Bouclier arrête le prochain Gel/Espion, Brouillard cache les mots 7 j, Espion = mots en direct 24 h ; `_bonus_cartes`), `ligue_recaps` + `recap_ligues()` (lundi ≥ 8 h, appelé par `alertes.py` ; titres Le Flair / Le Kamikaze / Le Prudent / La Girouette), notifications `lg_carte`, `lg_arrivee`, `lg_mois`, `lg_recap` (envoyées par `alertes.py` puis passées en `lg_envoye`), `ligues_testeurs` (e-mails des testeurs, ajoutés à la main dans l'éditeur, **jamais dans un fichier du dépôt public**) + `ligues_acces()` ; **4/12 au soir** (décision d'Eddy) : toujours un portefeuille par ligue (`creer_ligue` force `porte = 'ligue'`, les ligues `commun` converties ; le code `commun` reste mais ne sert plus), `aussi_ligues(t, sens, part, lids)` (même ordre en proportion dans les ligues choisies : achat = même part des points dispo de la ligue, vente = même part de la position ; ligues impossibles sautées), `mes_ligues` renvoie aussi `solde`, `mots` et `valeurs` ; **4/12, 19 h 45** (remarque d'Eddy : le pourcentage était trop compliqué) : `ordres_ligues(t, sens, montants jsonb {id ligue: points})` = points choisis ligue par ligue (vente : ≥ valeur de la position = tout) ; `aussi_ligues` reste mais ne sert plus |
| 31 | `ligues2.sql` | portefeuille de ligue présenté comme le général (4/12 au soir) : `ligue_fil(lid)` (coups des amis avec 24 h de retard, sans montants, Brouillard / Espion respectés) ; `ligue_mes_ordres(lid)` (mes ordres du mois dans la ligue), `ma_courbe_ligue(lid, jours)` (valeur reconstituée depuis mes ordres et `prix_a`, depuis le plus récent de début du mois / arrivée / dernière copie ; 1 point par heure sur 7 jours, toutes les 3 h au-delà) |
| 32 | `ligues3.sql` | **durée des ligues** (4/12 au soir, décisions d'Eddy après maquette) : colonnes `ligues.debut`, `fin`, `duree` (`weekend` / `semaine` / `mois` / `libre`), `terminee`, `manche`, `rappel_le`, `depart_annonce` (ligues existantes : jusqu'au 1/1/2027) ; `_dates_ligue(duree, fin)` (week-end créé du lundi au jeudi → vendredi 18 h, sinon tout de suite, fin dimanche 22 h ; semaine = J+7 22 h ; mois = J+30 22 h ; libre = 1 h à 8 semaines) ; `_ligue_ouverte` (ordres et bonus seulement entre départ et fin) ; `creer_ligue(nom, emo, theme, porte, duree, fin)` ; `relancer_ligue(lid, duree, fin)` (organisateur, ligue terminée : même groupe, 10 000 pts, manche + 1) ; `cloturer_ligues_finies()` (serveur, appelé par `alertes.py` à chaque passage : annonce du départ `lg_debut`, rappel 2 h avant la fin `lg_rappel`, clôture = positions revendues au cours de la fin, `ligue_resultats` saison `m<manche>`, `lg_fin`) ; `cloturer_ligues(s)` ne fait plus rien (plus de remise à zéro le 1er) ; redéfinit `_bonus_cartes`, `_scores_ligue`, `_mots_differes`, `apercu_ligue`, `mes_ligues` (+ `debut`, `fin`, `duree`, `terminee`, `final`), `ligue_detail` (+ dates, `resultats`), `investir_ligue`, `retirer_ligue`, `jouer_carte` (5 bonus par ligue), `recap_ligues` (ligues en cours) et les 3 fonctions de `ligues2.sql` avec la fenêtre de la ligue au lieu du mois — **à rejouer après `ligues.sql` / `ligues2.sql`** |
| 33 | `lieux_auto.sql` | **lieux jamais en attente** (4/12) : table `lieux`, `est_lieu(t)`, `admettre` redéfini (remplace la version de `correctifs.sql` — **à rejouer après `correctifs.sql`**), `admin_lieu(t)` (bouton Admin « C'est un lieu »), `liberer_lieux()` (serveur) |
| 34 | `admin_ligues.sql` | `admin_ligues()` (5/12) : chiffres et liste des ligues pour l'écran Admin (lecture seule, sans le texte des chats) |
| 35 | `vitesse_joueurs.sql` | types d'`evenements` étendus (`partage_reseau`, `perf_ouv`, `perf_maj`, `perf_courbe` ; `partage_reseau` était refusé sans bruit depuis le matin) ; `admin_perf()` (5/12) |
| 36 | `nuit.sql` | `menage_heure()` réduit au classement par rubrique ; `menage_nuit()` = `compacter_courbes()`, appelé la nuit par `presse.py` (5/12) |
| 37 | `ouverture_ligues.sql` | `ligues_acces()` = tout joueur connecté (5/12, ligues ouvertes à tous, décision d'Eddy ; remplace la version de `ligues.sql` ; `ligues_testeurs` ne sert plus) |
| 38 | `classement_mots.sql` | `classement_saison` renvoie aussi `nb_mots` (mots détenus en ce moment ; caché si portefeuille masqué, sauf pour soi ; vide pour une saison clôturée) — remplace la version de `saisons.sql` (fonction supprimée puis recréée) (5/12) |
| 39 | `ligues_auto.sql` | **revente auto et achats programmés dans les ligues** (5/12, demande d'Eddy) : tables `ligue_ordres_auto` (mêmes modes que `ordres_auto` : `pct` / `cours` / `pts` / `date`, date avant la fin de la ligue) et `ligue_achats_prog` (comme `achats_prog`, + `ligue` ; `expire` = 7 jours après le départ ou maintenant, jamais après la fin de la ligue) ; `reserve_ligue(lid, uid)` ; `investir_ligue` / `retirer_ligue` redéfinis (corps déplacé dans `_investir_ligue_pour` / `_retirer_ligue_pour`, **à rejouer après `ligues3.sql`** ; l'achat refuse les strilli réservés) ; `regler_auto_ligue`, `programmer_achat_ligue`, `annuler_achat_ligue`, `ligue_autos(lid)` (page) ; `executer_ligues_auto()` (serveur, `alertes.py`) : rien avant le départ ni après la fin, messages `notifications.type = 'lg_auto'` envoyés comme les autres messages de ligue |
| 40 | `tendances.sql` | **veille tendances** (5/12, essai séparé du jeu, § 6 bis) : tables `tendances` (une ligne par source et sujet : `cle` normalisée comme `presse.texte`, `premier`, `dernier`, `vus`, meilleur `rang`, `info` jsonb) `tendances_releves` (un relevé par source : nombre, nouveaux, erreur) et `tendances_courbes` (courbe Google heure par heure d'un mot coté), lisibles par le serveur seulement ; `noter_tendances(source, lignes, erreur)` (serveur) |
| 41 | `categories.sql` | **catégories revues chaque nuit** (5/12, demande d'Eddy, cas AMBRE classé « politique » à sa création le 30/11 alors que tous ses articles parlent de la Star Academy) : colonne `titres.cat_revu` ; `_votes_cat(t)` (mêmes votes que `deviner_cat` d'`univers.sql`, sur les 200 articles les plus récents, une ligne par catégorie avec ses points) ; `reclasser_lot(n)` (serveur : les mots actifs revus le plus anciennement d'abord ; catégorie changée seulement si la nouvelle a ≥ 6 points et ≥ 60 % des points, l'ancienne ≤ 20 %, et la nouvelle n'est pas « Autres » — un premier essai à 50 % avait passé SARKOZY de politique à société à cause de son procès, remis en politique ; ~1,5 s par mot, paquets de 3, ~450 mots par nuit, tous les mots revus en ~8 nuits ; `titres` et `cours`) ; ~35 mots de culture et de télé ajoutés au `lexique` (Star Academy, émission, téléréalité, humoriste, tournée…) ; AMBRE passé en culture. Un mot qui change de catégorie reste détenu dans une ligue à thème mais ne s'y rachète plus (règle existante) |
| 42 | `recompenses.sql` | **récompenses des ligues** (6/12, décision d'Eddy après maquette https://claude.ai/artifact/Knebq8X3iB5AzLaih5Zwhm) : tables `ligue_trophees` (copie figée de chaque résultat de ligue : nom, emblème, rang, `compte` = ≥ 4 classés et ≥ 48 h entre départ et fin) et `bonus_champion` (un par victoire qui compte ; `ligue` / `utilise_le` quand il est joué) remplies par le déclencheur `trophee_ligue` sur `ligue_resultats` (clôture inchangée) + reprise des ligues déjà finies ; `_victoires(j)`, `_seuil_embleme(e)` ; déclencheur `verifier_embleme` sur `ligues` (emblèmes dorés 👑 1 victoire, 🦅 2, 💎 3, 🐉 5) ; `mes_recompenses()` (victoires, bonus à jouer, ligues où il a été joué), `trophees_ligue(j)` (podiums des ligues qui comptent) ; **`jouer_carte` redéfini** (copie de `ligues3.sql`, **à rejouer après**) : 5 bonus + 1 si un bonus de champion est disponible ou déjà joué dans cette manche (il est alors consommé) |
| 43 | `tendances_bluesky.sql` | veille tendances : source `bluesky` ajoutée à la contrainte de `tendances.source` (6/12) |
| 44 | `geokiosk.sql` | **duels GeoKiosk** (6/12 au soir) : `geo_lieux` (réserve : lieu, pays, lat/lon, titre, titre masqué, source ; lisible par le serveur seulement), `geo_duels` (code, mode `direct`/`differe`, période `jour`/`semaine`/`mois`/`annee`, `hasard`, j1, j2, manches = ids de `geo_lieux`, pv1/pv2, `resolues`, statut), `geo_reponses` (une par joueur et manche : `vu_le`, `repondu_le`, position, distance, points) ; `_geo_pts` (5 000 × e^(−d/1 500), 5 000 sous 25 km), `_geo_mult` (×1 aux manches 1-3 puis +0,5), `_geo_resoudre` (règle les manches dont les deux réponses sont connues ou le temps écoulé : 60 s + 5 s de marge, en direct 15 s après la réponse de l'autre) ; page : `geo_acces` (admin ou déjà dans un duel), `geo_creer`, `geo_hasard`, `geo_rejoindre(code)`, `geo_annuler`, `geo_amis` (membres de mes ligues), `geo_manche` (titre masqué de la manche à jouer, jamais la réponse), `geo_repondre`, `geo_etat`, `geo_mes_duels`, `geo_reserve` ; notifications `type = 'geo'` (défi reçu, duel en différé terminé) envoyées par `alertes.py` puis `geo_envoye` |
| 45 | `geo_testeurs.sql` | **testeurs GeoKiosk** (7/12, demande d'Eddy : « pour Maxou et moi uniquement ») : table `geo_testeurs` (joueur ; remplie à la main dans l'éditeur, jamais dans le dépôt public) ; `geo_acces` redéfini (admin, testeur, ou déjà dans un duel) — **à rejouer après `geokiosk.sql`** |
| 46 | `geo_nouveaux.sql` | **pas les mêmes villes d'un duel à l'autre** (7/12, question d'Eddy) : `_geo_tirer2(p, n, a, b)` tire d'abord les villes qu'aucun des deux joueurs n'a eues dans un duel (non annulé), puis complète avec les plus anciennement jouées ; `_geo_tirer` = tirage pour le créateur ; `_geo_retirer(d)` refait le tirage avec les deux joueurs dès que l'adversaire est connu et que personne n'a ouvert de titre (`geo_creer` avec un membre de ligue, `geo_rejoindre`, `geo_hasard`, redéfinis) — **à rejouer après `geokiosk.sql`** |
| 47 | `synonymes_retires.sql` | `admin_synonymes` redéfini (7/12, cas LYCÉE / LYCÉENS) : un mot retiré du jeu (`refuse`) ne bloque plus un synonyme, il lui cède l'expression — **à rejouer après `familles.sql`**. Marche à suivre de l'admin pour fusionner deux mots cotés : retirer le doublon (fiche ou Admin, sans liste noire), puis l'ajouter en synonyme du mot gardé (Admin → Synonymes d'un mot) ; le cours est recalculé tout seul. Fait le 7/12 : LYCÉENS (aucun détenteur) retiré, LYCÉE = lycée, lycées, lycéen(s), lycéenne(s) |
| 48 | `visiteurs.sql` | **admin prévenu des arrivées** (7/12, demande d'Eddy) : table `visiteurs` (identifiant au hasard du téléphone `strillo-visiteur`, aucune donnée personnelle ; `ecran` = écran le plus loin atteint de la présentation ; `inscrit` / `inscrit_le`), colonne `joueurs.signale_le` (joueurs existants marqués) ; `noter_visiteur(id, ecran)` (sans compte, 200 par heure au plus), `noter_inscription(id)` (juste après l'inscription), `arrivees_a_signaler()` (serveur) |
| 49 | `temps.sql` | (**installé le 10/12 à 22 h 35**) **temps passé dans l'appli** (10/12, demande d'Eddy) : table `temps_jour` (joueur, jour de Paris, secondes, envois ; aucune lecture directe) ; `noter_temps(p_sec)` (joueur connecté, 300 s au plus par envoi, 24 h au plus par jour). La page compte par tranches de 15 s quand l'appli est à l'écran et qu'on a touché l'écran dans les 90 s, envoie toutes les 2 min et en quittant l'appli ; lu par `etude_usage.py` |
| 50 | `support.sql` | **échanges équipe ↔ joueur** (10/12, demande d'Eddy : « répondre au joueur, comme un petit chat, pour chaque joueur ») : `remarques` devient le fil de chaque joueur (colonnes `de_admin`, `lu_le`, `signale_le` ; anciennes remarques marquées lues et signalées) ; `ma_conversation()`, `mes_reponses_non_lues()` (joueur) ; `admin_conversations()`, `admin_conversation(j)`, `admin_repondre(j, t)` (admin ; crée une notification `support`) ; `messages_a_signaler()` (serveur) ; `mes_annonces` redéfini avec `support` / `support_envoye` (remplace la version de `retrait.sql`) — **à rejouer après `retrait.sql`** ; **installé le 10/12 à 22 h 35** (avec `temps.sql`) ; la page garde l'ancien formulaire et l'ancienne liste si les fonctions manquent |
| 51 | `geo_histoire.sql` | **duels GeoKiosk sur une année ou une époque** (10/12, décision d'Eddy) : colonnes `geo_lieux.epoque` (null = actu ; `an-2021`, `1914-1918`, `avant-1870`…), `date_txt`, `genre` (presse / wiki), `lire`, `savoir`, `actuel` ; contrainte `geo_duels.periode` élargie aux époques ; `_geo_periode_ok`, `_geo_tirer2` (époque : manches rangées par date ; actu : seulement `epoque` vide), `_geo_nouveau`, `geo_hasard` (au hasard : même période seulement), `geo_manche` (+ `date`), `geo_etat` (+ date et liens), `geo_reserve` (+ `epoques`) redéfinis — **à rejouer après `geokiosk.sql` et `geo_nouveaux.sql`** ; **installé le 10/12 à 23 h 05**, 4 902 manches chargées par `geo-histoire.yml` (à relancer quand la release « histoire » s'enrichit) (`histoire.py charger` : manches publiées → `geo_lieux`, rejouable) |
| 52 | `geo_gallica.sql` | **article de l'époque retrouvé sur Gallica** (11/12) : colonne `geo_lieux.gallica` jsonb ({a: ark du numéro, p: page, j: date, n: journal, m: mot surligné, x: extrait}) remplie par `histoire.py charger` (désormais en fusion : met aussi à jour les liens des manches déjà présentes) ; `geo_etat` redéfini (+ `gallica`) — **à rejouer après `geo_histoire.sql`** ; **installé le 11/12 à 0 h 15**, 36 manches avec article après `geo-histoire.yml` |
| 53 | `sante_voies.sql` | **ligne Google Actualités / Bing de l'écran Santé** (11/12, question d'Eddy) : `admin_sante` renvoie aussi `rss_voies` (dernier relevé RSS : journaux lus via Google `google`, passés sur Bing `bing` = `secours`, comptes Bluesky muets) — remplace la version d'`entretien.sql`, **à rejouer après lui** ; `rss.py` note `google` dans sa ligne de santé ; page : ligne « Google Actualités / Bing » (orange si Bing a pris le relais) |
| 54 | `geo_modes.sql` | **toute partie GeoKiosk en solo ou en 1 contre 1** (11/12, remarque d'Eddy) : contrainte `geo_duels.periode` élargie aux thèmes (`theme-naissances`…) et à « ce jour-là » (`cejour-MM-JJ`) ; `_geo_cejour(ligne, période)` (événement d'histoire daté de ce jour, hors années et thèmes) ; `_geo_periode_ok`, `_geo_tirer2` (ce jour-là : 5 lieux suffisent ; thèmes : ordre au hasard), `geo_reserve` (+ `cejour`) redéfinis ; `geo_robot(mode, période)` = duel contre le 🤖 Robot tout de suite — **à rejouer après `geo_histoire.sql` et `geo_gallica.sql`** ; les thèmes sont chargés dans `geo_lieux` par `histoire.py charger` (époque `theme-…`, jour `0001-01-01` si sans date) |
| 55 | `ligue_mentions.sql` | **chat de ligue : mentions et notifications** (11/12, demande de Negan, décision d'Eddy « C ») : colonne `ligue_membres.chat_notif` ; `envoyer_ligue` redéfini — « @pseudo » d'un membre → notification `lg_mention` ; les autres membres → `lg_chat`, une par ligue toutes les 30 min au plus, jamais à un membre qui a écrit dans la ligue depuis moins de 5 min ; envoyées par `alertes.py` (« 💬 On te parle », « 💬 Nouveau message ») puis `lg_envoye` — **à rejouer après `ligues.sql`** ; **installé le 11/12 à 18 h** |
| 56 | `ligue_moderation.sql` | **modération des chats de ligue** (11/12, décision d'Eddy « les 4 ») : colonne `ligue_messages.masque`, table `ligue_signalements` ; `supprimer_message_ligue(m)` (auteur, organisateur de la ligue ou admin : le message est effacé), `signaler_message_ligue(m)` (membre, pas son propre message ; masqué à 3 signalements, 2 dans une ligue de 4 joueurs ou moins) ; `messages_ligue` redéfini (+ `id`, `masque` avec texte vidé, `sup`, `sig`) ; admin : `admin_moderation_ligues()` (seulement les messages signalés ou masqués), `admin_retablir_message_ligue(m)`, `admin_gros_mots()`, `admin_gros_mot(mot, retirer)` (lettres, chiffres, espaces, tirets, apostrophes ; 2 à 40 caractères) — **à rejouer après `ligues.sql` et `chat.sql`** ; **installé le 11/12 à 18 h 40** (50 mots bannis en base) |
| 57 | `renommer.sql` | **renommer un mot en attente** (12/12, demande d'Eddy, cas BRITANNIQUE ETHEL CATERHAM, mot ajouté automatiquement et mal découpé) : `admin_renommer(t, nouveau)` — l'ancien mot est retiré sans liste noire (motif « Renommé en … »), le nouveau est créé à sa place, **toujours en attente** avec le même motif et le même auteur, puis validé comme les autres ; refusé si un mot proche existe déjà (→ Rattacher) ou si le nom est en liste noire — **à rejouer après `decouverte.sql` et `rattacher.sql`** ; **installé le 12/12 à 8 h 50** |
| 58 | `bonus_doublon.sql` | **un même bonus de ligue ne se joue pas deux fois en même temps** (13/12, cas Negan : 2 appuis sur « Espion » à la même minute, 2 bonus dépensés) : `jouer_carte` redéfini (copie de `recompenses.sql`, **à rejouer après**) — verrou par joueur et par ligue, refus « Ce bonus est déjà en cours » si le même bonus (type, ami, mot) est encore actif ; reprise rejouable : doublons joués à moins de 60 s rendus, message en double retiré ; page : bouton « jouer » grisé dès l'appui ; règle ajoutée dans `#r-ligues` ; **installé le 13/12 à 9 h 30** (1 doublon rendu, celui de Negan) |
| 59 | `bonus_unique.sql` | **un seul bonus de chaque type par ligue** (13/12, décision d'Eddy après le cas Negan : 2 Espions sur 2 amis différents ; ses bonus déjà posés restent) : `jouer_carte` redéfini (copie de `bonus_doublon.sql`, **à rejouer après**) — Double, Brouillard, Bouclier, Espion, Gel : une fois chacun par ligue (par manche) ; rejouer un type déjà joué n'est possible qu'avec le bonus de champion (le 6e), alors consommé ; `mes_bonus_joues(lid)` (types déjà joués, pour griser les boutons : « déjà joué ✓ ») ; règle mise à jour dans `#r-ligues` et dans l'onglet Bonus ; **installé le 13/12 à 9 h 50** (Negan garde ses 4 bonus posés, il lui en reste 1 : Brouillard ou Bouclier) |
| 60 | `visites.sql` | (**installé le 13/12 à 19 h 15**) **visites du site par source** (13/12, demande d'Eddy : « voir le nombre de clics qui viennent d'Insta mais aussi du reste ») : table `visites` (une ligne par arrivée : `visiteur` = identifiant du téléphone de `visiteurs.sql`, `source`, `page` jeu / cote / geo, `connecte` ; aucune lecture directe) ; `noter_visite(id, source, page, connecte)` (sans compte, 3 000 par heure au plus, source = lettres et chiffres, 20 caractères) ; `admin_visites(jours)` (admin : total clics / téléphones / jamais venus avant, par jour avec Instagram, par source, inscriptions selon la source de la 1re visite du téléphone, par page) — **à appliquer après `visiteurs.sql`** |
| 61 | `geo_pouls.sql` | **pouls d'un duel GeoKiosk** (13/12, décision d'Eddy « A », données sortantes) : `geo_pouls(p_duel)` fait le même travail que `geo_etat` côté serveur (`_geo_resoudre`, robot, présence du créateur dans le salon) mais ne renvoie que `statut`, `adv`, `adv_pseudo`, `resolues`, `courante` ; la page (`pouls`, `relire` dans `geokiosk.js`) s'en sert pour toutes ses attentes (salon, réponse de l'adversaire, manche réglée) et ne relit `geo_etat` qu'au changement ; si la fonction manque, la page retombe sur `geo_etat` — à appliquer après `geo_gallica.sql` / `geo_modes.sql` (ne redéfinit rien) |
| 10 | `familles.sql` | familles de mots (`variantes`, `familles`), synonymes admin (`admin_mot`, `admin_synonymes`), `recalculer_titre` ; contient une mise à jour ponctuelle des mots existants (rejouable sans effet : seuls les mots qui changent sont touchés) |
| — | `lieux.sql` | correction ponctuelle **faite** le 2/12 (lieux sortis de la liste noire et de la file d'attente, cotés en sensible) — ne pas rejouer |
| — | `reprise_trou.sql` | correction ponctuelle **faite** le 30/11 — ne jamais rejouer |
| — | `reprise_ordres.sql` | ordres passés pendant le trou de presse recalculés au prix corrigé, **fait** le 30/11 — ne jamais rejouer |

La dernière ligne de `correctifs.sql` (marquage `sensible` de tous les mots) est lourde : la passer par
paquets de 30 mots si l'éditeur dépasse le délai.

---

## 4. Formules (à garder identiques entre SQL, scripts et texte de règles)

### 4.1 Cours presse — formule F6 (`avancer_titre`, `rattrapage.py rejouer`)
Par quart d'heure (lot) : `d = 0,5^(1/240)` (le poids d'un article est divisé par 2 tous les 2,5 jours)
- `m = d·m + n` où **n = nombre de sites distincts** citant le mot dans ce lot
  (un site compte **une fois par mot et par quart d'heure** — empêche les déversements d'archives).
- `v = d·v + V` (V = nombre total de titres du lot).
- `base = max(plancher, 1 000 000 × m / v)`.
- Plancher : 100 ; **+5 par article** quand le mot est cité (plafond 100) ; après 72 h sans mention,
  −1 %/jour jusqu'à 50.
- **Familles de mots** (`variantes`) : un mot seul d'au moins 6 lettres compte aussi pluriel (+s), -ie ↔ -ique(s),
  -al ↔ -aux/-ale(s) ; appliqué à la création (`coter`, `creer_titre`) et une fois aux mots existants (sauf variante
  déjà prise par un autre mot). **Synonymes** modifiables par l'admin (écran Admin → « Synonymes d'un mot »,
  `admin_synonymes`) → recalcul complet du mot sur 31 jours (`recalculer_titre`). Les mots marqués
  `titres.a_recalculer` sont recalculés par `presse.py` (40 par passage ; 120 a saturé la base le 1/12). Courbes de plus de 31 jours : non recalculées.
- **Sites écartés** (décision d'Eddy du 1/12) : `scripts/sources.py` (`EXCLUS`, `exclu(site)`, sous-domaines compris) —
  propagande d'État (Syrie, Chine, Vietnam, Cambodge, Sputnik…), sites douteux (contenus fabriqués ou publicitaires,
  fausses informations : worldtechtoday, francenetinfos, FranceSoir, Breizh-Info, AgoraVox…), pas de l'info (prénoms,
  communiqués, boutiques) ; ~3 % des titres GDELT. Filtrés à la lecture par `presse.py` et `rattrapage.py` ; les fichiers
  bruts GDELT restent complets. Ajouter un site = l'ajouter à `EXCLUS`.
  **France seulement** (décision d'Eddy du 1/12, comme la veille RSS) : `etranger(site)` écarte les extensions de pays
  étrangers (`PAYS` ; outre-mer français gardé) et les sites étrangers en .com/.net/.org (`ETRANGERS` : Afrique, Maghreb,
  Québec, Belgique…). Avec les sites douteux : ~36 % des titres GDELT écartés. Le 1/12, les lignes de ces sites ont été
  effacées de `presse` (31 j), `presse_lots.volume` recompté, et tous les mots marqués `a_recalculer`.
- **Groupes de presse** (2/12, décision d'Eddy, cas EBRA : même article mot pour mot sur 9 sites) : `groupe_media(source, lot)`
  (`rapide.sql`) et `sources.groupe` (`rattrapage.py`, même liste `GROUPES`, à garder identiques) — EBRA, Centre France, Sud
  Ouest, La Dépêche, Nice-Matin, Rossel, Ouest-France : un groupe compte comme **un seul site** par mot et par quart d'heure,
  **seulement pour les quarts d'heure à partir du 2/12/2026 20 h 30 UTC** (décision d'Eddy : ne pas changer les cours déjà acquis,
  même lors d'un recalcul). `pourquoi` ne montre qu'un article par groupe (Le Progrès d'abord pour EBRA). Expliqué dans les règles.
- `mentions24h` = couples (lot, site) distincts sur 24 h. `pourquoi` = 5 articles de 5 sites différents, **presse de référence
  d'abord** (décision d'Eddy du 1/12, `qualite.sql` : 24 h d'abord, puis `rang_media`, puis le plus récent ; idem pour le bandeau).
- var24h / var1h calculées avec `prix_a` sur les courbes ; **var6h** (table `cours`) par le déclencheur `cours_var6h` (`six.sql`).

### 4.2 Effet joueurs (`pression`, `bonus_joueurs`, `echelle_joueurs`, `prix`, `prix_achat`)
- Pression d'un mot = somme, par joueur, de ses ordres des 24 dernières heures, chacun pesant
  `1 → 0` linéairement en 24 h ; plafonnée à ±2 000 par joueur.
- **Aller-retour neutre** : une vente annule d'abord les achats du même joueur encore dans la fenêtre
  (les plus récents d'abord) ; seule la part au-delà pèse.
- `bonus = 10 % × tanh(pression / (3 000 × √(actifs / 2)))` → borné à ±10 %.
- Actifs : compte de plus de 24 h et au moins 3 ordres en 7 jours (+ e-mail confirmé si `exige_email()`).
- Ses propres ordres ne comptent jamais dans le prix qu'on paie ou touche.
- **Bonus non encaissable** : `positions.bonus_entree` (moyenne pondérée) ; à la revente le prix est
  `base × (1 + min(bonus actuel hors soi, bonus d'entrée))`.

### 4.3 Règles d'ordre
- Minimum 10 points ; plusieurs achats sur un même mot possibles ; pas de plafond par mot ;
  pas de vente à découvert ; zéro frais.
- Un mot en `attente` ne peut pas être investi.
- Points réservés par des achats programmés : non dépensables (`investir` les déduit), mais comptés dans la valeur totale.

### 4.4 Admission d'un nouveau mot (`admettre`, `coter`)
- Liste noire → refus. Aucun article en 30 jours → `attente`.
- Part de titres « drame » ≥ 35 % → `attente` ; ≥ 25 % → `sensible` (reste coté).
- 2 mots ou plus, ≤ 5 articles et ≤ 2 sites → `attente` (personne privée possible).
- Validation par l'admin : écran Admin (`mots_en_attente`, `valider_mot`) ; un refus ajoute le mot à la liste noire.
  File : mots **demandés par les joueurs d'abord**, puis les plus anciens (décision d'Eddy du 1/12). **Rattacher** (1/12) :
  un mot en attente peut être rattaché à un mot coté (ex. MICAEL CAINE → CAINE ; propositions = mots cotés dont une
  expression contient l'autre, ou saisie libre) : son expression devient synonyme du mot coté (recalcul seulement si elle
  apporte des articles), le mot en attente passe en `refuse` sans liste noire (`admin_rattacher`).
  **Retirer** (1/12) : mot en attente retiré sans liste noire (faute de frappe, doublon ; `admin_retirer_attente`).
  **Doublons de mots cotés** (5/12, demande d'Eddy) : recherche dans toute la base (un mot de plusieurs mots contenant un mot coté
  seul, même expression sur deux mots, même nom aux accents, espaces et tirets près) → 4 vrais doublons, sans détenteur, fusionnés
  (`admin_retirer_mot` sans liste noire sur le doublon, ses expressions vidées, puis `admin_synonymes` sur le mot gardé) :
  F16 → F-16, HUGO DÉCRYPTE → HUGODÉCRYPTE, LE BON COIN → LEBONCOIN, FRANCK TAPIRO → TAPIRO. Laissés à part (décision d'Eddy) :
  LAGARDE / CHRISTINE LAGARDE, BUFFET / WARREN BUFFET, ALIBABA / ALI BABA (sujets différents).
- **Ajout automatique** (décision d'Eddy du 30/11 : « sans limite ») : `scripts/decouverte.py`, chaque heure, lit les titres
  des 24 h (`presse.titre`), repère les noms propres / sigles en capitales (sans prénoms seuls, médias, départements,
  régions, mots génériques — listes `EXCLUS`, `PRENOMS`), cités par **≥ 6 sites** en 24 h (8 jusqu'au 2/12 ; décision d'Eddy : plus de noms connus cotés d'office) et **≥ 2 ×** leur moyenne de sites
  par jour des 6 jours d'avant ; `coter_auto` (même admission qu'un mot de joueur, `titres.auto = true`, `cree_par` vide).
  **Drame, justice, terrorisme** (2/12, cas SALAH ABDESLAM coté automatiquement pendant son procès ; retiré + liste noire) :
  si ≥ 25 % des titres des 24 h qui citent le nom contiennent un mot de `DRAME_AUTO` (drame, justice, terrorisme), le mot part
  **en attente** de validation (motif « Ajout automatique : N % … »). 3/12 (cas CONSEIL DE L'EUROPE, faux positif, décision d'Eddy) : un titre répété mot pour mot ne compte qu'une fois, et la règle ne vise que les **noms de personnes** (`personne()` : 2 ou 3 mots, sans particule « de / du / la… » ni mot d'institution ou de lieu) ; le reste suit l'admission habituelle (sensible ≥ 25 %, attente ≥ 35 % sur 30 jours).
  **10/12 (cas SOPHIE CHAUVEAU, biathlète en attente à « 40 % de drame »)** : dans `DRAME_JUSTICE` / `DRAME_AUTO`, « garde a vue » et « mis en examen » étaient découpés en mots seuls, donc « a », « en », « mis », « garde », « vue » comptaient comme mots de drame (presque tout titre). Expressions gardées entières (+ « mise en examen ») ; même effet corrigé pour GeoKiosk (titres écartés à tort) et la vérification Google. `revoir-attente.yml` / `decouverte.py revoir [oui]` recalcule la part des mots en attente pour ce motif (presse 30 j) et ouvre ceux sous 25 % (sans « oui » : aperçu).
  Contrôle du 2/12 au soir sur les ~3 000 mots ajoutés depuis le 30/11 (part des titres de 7 jours avec des mots de justice ou de
  terrorisme) : retirés + liste noire NIDAL HASAN, ÉMILIE KÖNIG, LUIGI MANGIONE, MOHAMED AMRA, REDOINE FAID, BEN LADEN (aucun
  détenteur) ; passés en sensible PIERRE PALMADE, HARVEY WEINSTEIN, ALEXANDRE DJOUHRI, RODRIGO DUTERTE.
  **Sujets en tendance** (8/12, décision d'Eddy après la 1re étude tendances) : `decouverte.py tendances`, chaque heure (passage de :00),
  prend les sujets vus en 24 h dans la veille tendances (Wikipédia FR, Google Trends ; § 6 bis) qui ne sont pas dans le jeu (ni une
  expression cotée, ni un nom qui contient un mot coté seul, ni liste noire ; sans listes, dates ni noms de mois, météo, « vs », titres de drame, ni mot seul courant du français (`wordfreq` ≥ 3,5, ex. PRÉSIDENT) ;
  4 mots au plus), cherche chacun dans `presse` (30 j, lecture par id suivant, 40 recherches au plus) et, s'il est cité par
  **≥ 3 sites**, le passe à `coter_auto` (admission habituelle ; nom de personne avec ≥ 25 % de titres drame / justice → attente) ;
  **20 ajouts par heure au plus**. Sujet examiné gardé 3 jours dans `site/tendances-vus.json` (publié avec la page, relu au passage
  suivant). Coût base mesuré avant décision : ~8 Ko par mot, 10 à 30 mots par jour.
  Garde-fou technique : 60 mots par passage. Admin → « Mots ajoutés automatiquement · 7 jours » (sans les ajouts en masse,
  `titres.en_masse`, décision d'Eddy du 1/12) : **Retirer** (statut
  `refuse`, sans liste noire ; impossible si un joueur le détient). Liste ponctuelle validée par l'admin :
  `mots.yml` (à la main) → `decouverte.py liste mots_ajout.json`.
  Le 30/11 : `mots_ajout.json` = 300 noms/sujets les plus cités du mois (GDELT + RSS), ajoutés par ce flux (décision d'Eddy :
  pas de relecture préalable, les douteux partent en attente).
  `coter_auto(x, motif, forcer, sensible)` : `forcer` = mot ancien trié à l'avance sur un an de titres (drame < 35 %,
  ≥ 8 sites) coté même sans article depuis 30 jours ; `sensible` = drame ≥ 25 % sur l'année (champs `forcer`, `drame` du JSON).
  `motif_auto` non vide → le mot part **en attente** avec ce motif (champ `attente` du JSON). Le 30/11 (décision d'Eddy,
  « tri automatique ») : `mots_annee.json` = top 300 de chaque mois sur 12 mois (archive GDELT), 1 557 mots nouveaux ;
  ceux cités ≥ 30 % du temps avec des mots de justice ou de drame (84) partent en attente, les autres sont cotés.
  `mots.yml` a son propre groupe de concurrence (`mots`) et rattrape les courbes d'un an à la fin ; dans la collecte,
  `rattrapage.py courbes --nouveaux` est plafonné à 40 mots par passage (`RATTRAPAGE_MAX`).
  Bilan du 30/11 : 1 336 cotés + 210 en attente ; les 103 noms pré-triés bloqués par la règle « personne privée possible »
  (peu cités ces 30 derniers jours) ont été remis en `actif` à la main ; 108 restent en attente (drame, justice) ;
  5 mots en délai dépassé relancés via `mots_reprise.json`. Le jeu compte ~2 090 mots. Piège : l'API renvoie
  1 000 lignes au plus, `courbes --nouveaux` traite donc 1 000 mots par exécution.
- **Vérification Google Actualités** (décision d'Eddy du 30/11) : `decouverte.py verifier`, à chaque passage de collecte,
  reprend les mots **de joueurs** (`cree_par` non vide, créés depuis moins de 7 jours) en attente pour « Aucun article en
  30 jours » ou « Personne privée possible » : recherche Google Actualités 30 jours (titres qui contiennent le mot).
  ≥ 5 titres, ≥ 3 sites, < 25 % de drame/justice → `actif` + `valide_le` (les joueurs qui l'avaient cherché sont
  prévenus) ; sinon motif « Google Actualités : … » et nouvel essai 24 h plus tard (`titres.verif_google`).
  Ne compte jamais dans le cours. Expliqué dans l'écran des règles.
  **11/12 (cas CAMERON DIAZ, en attente pour « Personne privée possible » avec 4 articles et 2 sites ; décision d'Eddy : oui, « à une seule condition : que cela ne ralentisse rien »)** : la même vérification couvre aussi les mots **ajoutés automatiquement** (`auto`, sans `cree_par`) en attente pour ces deux motifs — jamais ceux en attente pour drame ou justice ; 5 au plus par passage, part de drame comptée avec la liste large `DRAME_AUTO`. Charge inchangée : toujours une seule lecture de 20 lignes de `titres` par passage, Google lu par la machine GitHub, une petite écriture par mot vérifié.
- **Nationalité devant un nom** (12/12, cas BRITANNIQUE ETHEL CATERHAM, décision d'Eddy « C » : corriger la cause et lui donner la main) : `candidats()` retire les nationalités en tête d'un nom (`NATIONALITES` : « la Britannique Ethel Caterham » → ETHEL CATERHAM) ; Admin → Mots : bouton **« ✏️ Renommer »** sous chaque mot en attente (champ + OK, `admin_renommer`, `renommer.sql`) : le mot reste en attente sous son nouveau nom, à valider ensuite.
- `candidats()` (`decouverte.py`) : une séquence de noms ne traverse jamais une ponctuation (« est Breton : Cédric
  Maziller » donnait BRETON CÉDRIC MAZILLER, 1/12) ; « en tête de titre » = premier morceau seulement.
  Un candidat contenant une **initiale** (une seule lettre : « Yann B. », « S&P », « É.-U. ») est écarté (1/12 : YANN B,
  mis en cause dans une affaire de viols, avait été coté automatiquement ; retiré + liste noire ; É U, C B, S P, T N
  retirés). `mots_drame` complété le même jour (pluriels : viols, pédocriminels, meurtres, agressions ; inceste…).
- Mots **sensibles** exclus du FLASH, du top/flop, du gong, du bandeau et des notifications.
- **Lieux jamais en liste noire** (2/12, décision d'Eddy) : une ville, une région ou un pays est un sujet, pas une personne ; un lieu
  lié à un drame est coté en **sensible** (`lieux.sql`, correction ponctuelle : Bétharram et Tumbler Ridge retirés de la liste
  noire et cotés en sensible ; 24 lieux de la file d'attente — Bavière, Mazan, Dnipro, Nicaragua… — cotés en sensible).
  En validation (Admin), un lieu en attente se valide ; ne jamais le refuser (le refus met en liste noire).
  **Lieux jamais en attente** (4/12 au soir, décision d'Eddy, cas NEBRASKA en attente pour 88 % de drame) : `lieux_auto.sql` —
  table `lieux` (noms normalisés comme `titres.expressions`), remplie par `lieux.yml` / `scripts/lieux.py` (GeoNames CC BY : villes
  ≥ 20 000 hab., régions et États du monde, départements français, pays ; noms français des pays par babel ; liste écrite à la main ;
  noms qui sont des mots courants du français écartés par wordfreq, ex. TOURS, ORANGE, sauf pays, régions, départements et villes ≥ 200 000 hab. (≥ 50 000 en France) ; `PAS_LIEUX` : BATMAN, JUPITER, HOLLYWOOD ; ~49 700 noms le 4/12) ; `admettre` : un lieu n'est jamais mis en
  attente pour drame ni pour « personne privée possible » (seulement « aucun article »), il est coté, en sensible si drame ≥ 25 % ;
  `liberer_lieux()` (appelé à la fin de `lieux.py`) cote en sensible les lieux déjà en attente ; Admin → bouton **« 📍 C'est un lieu »**
  sous chaque mot en attente (`admin_lieu` : expressions ajoutées à `lieux`, retirées de la liste noire, mot coté en sensible).
  Règle ajoutée dans l'écran des règles (« Les lieux se jouent toujours »).

### 4.5 Série de jours et badges
- +50 pts par jour joué, **sans plafond** depuis le 2/12 (décision d'Eddy : « on garde les points quotidiens tout le long » ; `serie.sql` remplace `pointer()` de `correctifs.sql`, qui plafonnait à 30 jours payés sur la vie).
  Jour manqué : la série repart à 1, les points restent.
- 9 badges : Baptême, Pionnier, Découvreur, Flair, Gros coup, Sang-froid, Éclectique, Assidu, Cap des 11 000.

### 4.6 Courbes
- Point horaire écrit par `avancer_titre` ; `compacter_courbes` passe les mois de plus de 31 jours à un
  point par jour (par semaine pour les mots dormants) et efface au-delà d'un an.
- Un an d'historique rejoué depuis l'archive (`rattrapage.py courbes`) — **avec la veille RSS** depuis le 4/12 (décision d'Eddy) :
  fichiers `rss-*.tsv.gz` et `rss-histo-*.tsv.gz` de la release `rss` (jamais effacés, donc l'année se remplit au fil du temps),
  rangés comme dans le jeu (`moment_rss`, seulement aux quarts d'heure publiés par GDELT, un même titre + site compté une fois
  sur 48 h, `charger_rss_annee`) ; `completer_courbes` ne remplace
  jamais un point déjà présent ; `titres.rattrape` marque les mots faits.

---

## 5. Fonctionnalités en place (ne pas en perdre)

Écrans de `page/jouer.html` : **accueil** (**13/12, décision d'Eddy après maquette avant / après https://claude.ai/artifact/DLo9gfToHZpqTQTUBVTuKP : 4 écrans** — 1 « Ne suivez plus l'actualité. Jouez-la. » avec la carte « LE MOT QUI MONTE » (le mot du jour et sa courbe, qui étaient sur l'ancien écran 2, retiré ; logo, cours qui défilent et « 10 000 strilli offerts » retirés : jamais de strilli dans la présentation, « offerts » laissait croire que la suite serait payante), 2 la source, 3 la revue, 4 le classement en % de gain (« un classement chaque mois » remplace « +50 Ⓢ par jour joué ») ; lien « Je crée mon compte tout de suite » (`#acc-direct`, `accFermer`) sous Suivant, sauf au dernier écran ; aperçu de lien sans strilli ; alerte admin « écran N sur 4 » ; la description qui suit est l'ancienne version — 5 écrans en surimpression `#accueil`, à la première ouverture
sans compte, mémorisé dans le téléphone `strillo-accueil-vu` ; revoir depuis Mon compte ; vrais chiffres du
moment : mots qui bougent, mot du jour = plus forte hausse 24 h (≥ 3 mentions, non sensible) parmi les **sujets légers**
(sport, culture, tech, économie) dont aucun article récent ne parle de procès, drame ou violence — décision
d'Eddy du 30/11 ; sinon exemple fixe SAINTELYON ; sa courbe 48 h, son dernier article ; **5 écrans** depuis le 2/12 : 4e écran « Ton journal, matin et soir » (décision d'Eddy) = petite animation qui passe toute seule de 📰 Lire (une de la vraie dernière revue : édition, 2 premiers sujets, titre, journal) à 🎧 Écouter (journaux radio, lecteur) puis 📺 Regarder (vidéo verticale), toutes les 3,4 s, noms des médias sans logo ; 5e écran « Le mieux informé gagne » (5/12, demande d'Eddy) : petite animation qui alterne « 🌍 Tout le monde » (classement de tous les joueurs) et « 👨‍👩‍👧 Ma ligue « Famille » » toutes les 3,5 s, texte « Joue contre tout le monde, ou crée ta ligue entre amis, en famille ou entre collègues », case « 📅 ligues d'un week-end à un mois » — écrit avant l'ouverture des ligues à tous, prévue par Eddy le 5 ou le 6/12 ; dernier bouton « Je crée mon compte » → inscription), connexion, marché, recherche, fiche titre, ordre, confirmation,
portefeuille, classement (`#e-ligue`), **chat** (`#e-chat`), mon compte, fiche joueur, admin, calcul (règles), réglages.

- **Marché sur téléphone, ordre du haut** (11/12, demande d'Eddy : « c'est par elle que les gens cherchent ») : sous 1040 px, la carte noire du portefeuille (avec les cartes Ligues / Notifications / premier pas, `.z-carte{order:-1}`) passe au-dessus, puis la barre de recherche, plus grosse (bord foncé, texte 16,5 px), juste au-dessus de Top / Flop ; grand écran inchangé. **Bulle « Catégories »** (11/12 au soir, décision d'Eddy, maquette https://claude.ai/artifact/XzTAqxn8x8BpF2pu2Z7Jgd, choix « A ») : sous 1040 px la rangée des catégories est cachée ; une bulle « Catégories ▾ » (`#m-filtre`, après 6 h / 24 h) la déplie, elle défile au doigt, et se referme dès qu'on choisit ; la bulle affiche alors la catégorie en violet (`#m-filtre.on` ; règle écrite avec `#m-filtre` : avec `.m-filtre` elle était écrasée par la règle de base placée plus bas, la bulle restait un simple lien violet à droite). Carte du portefeuille un peu moins large que la recherche (`#m-carte{margin:0 10px}`). Grand écran : rangée toujours visible.
- **« Les + cités » dans la Recherche** (12/12, décision d'Eddy après maquette https://claude.ai/artifact/UpAzPR6PeqvgXerRXeeyFD, choix « A » : dégager le Marché) : l'onglet « Les + cités » du Marché est retiré ; la liste (10 cours les plus hauts, non sensibles, toutes catégories, rang, barre, variation 24 h, bouton « + », phrase sur la période) s'affiche en tête de l'écran Recherche tant qu'on n'a rien tapé (`majPlusCites`, `#m-plus` dans `#r-tendances`), au-dessus du Top 15 / Flop 15. Sur le Marché il reste Top · Flop, 6 h · 24 h et la bulle « Catégories » sur une seule ligne ; la bulle se déplie comme avant (rangée qui défile). Ce qui est écrit plus bas sur l'onglet « Les + cités » du Marché ne vaut plus.
- **Marché allégé** (2/12, décision d'Eddy après maquette cliquable : un novice était perdu, page chargée) : compte à rebours en petit
  à côté du logo (`#m-maj-t` ; la bande `#majb` reste sur les autres écrans) ; carte du portefeuille sur une ligne (`#m-carte` : valeur,
  % depuis le départ, rang dans la saison sinon au général, série) ; 5 mots (10 sur grand écran ≥ 1040 px) puis « Voir les 10 » / « Voir plus
  de mots <catégorie> » (`plusLoin`, 40 au plus ; Top/Flop : 6 tuiles, 12 sur grand écran, puis 12 ou 30) ; **fil des ordres déplacé dans
  Classement › « ● En direct »** sous 1040 px (`vDirect`, `#l-fil` ; sur grand écran il reste sur le Marché et l'onglet est caché).
- **Premier pas** (2/12, même décision ; **6/12, décision d'Eddy « peur qu'on perde des gens pendant ce temps d'attente » : 2 étapes seulement** — dès le premier achat, écran final « C'est investi ! Tu sais jouer 🎉 » : positions, courbe 24 h du premier mot, principe du jeu, +50 Ⓢ par jour, « Il te reste X Ⓢ : ajoute d'autres mots » (6/12, remarque d'Eddy : pas de « tu peux fermer l'appli », ça pousse à partir), bouton des notifications, « J'ai compris, je joue ! » ; plus d'attente de la mise à jour ni de « Pendant ce temps » ; le résultat arrive par la notification « premier » et le gong ; la description qui suit est l'ancienne version) : tant qu'un joueur n'a passé aucun ordre, la carte du portefeuille est remplacée par une carte
  en 3 étapes (`majPas`, `etapePas`, état dans le téléphone `strillo-pas-<id>` : `e1` → `{maj}` → `bravo` → `fini`) :
  1 · « Choisis des mots qui font l'actu » (10 000 pts à répartir sur autant de mots qu'on veut) avec **3 mots proposés** (`propsPas` :
  hausse 24 h, ≥ 5 mentions, non sensibles, sujets légers d'abord, 3 catégories différentes, sans article de drame ni de justice comme le mot
  du jour de l'accueil ; ligne = titre du meilleur article ; bouton « Investir 500 » → volet `investirVite`) ; 2 · positions prises, points
  2 · l'attente occupée (2/12, décision d'Eddy après maquette « A + B + C ») : positions prises, compte à rebours,
  **A** courbe des 24 h du premier mot (`courbes_mini_json`, les 2 plus fortes hausses en jaune = « la presse en a parlé davantage »),
  **B** « Pendant ce temps » : 🏆 rang (Classement), 📰 revue, ➕ autre mot, cochés au fur et à mesure (`pasMarquer`, gardés dans l'état),
  **C** « 🔔 Préviens-moi quand mes mots bougent » (`activerNotifs`, aussi utilisé par Mon compte) → notification « 📈 Tes premiers mots
  ont bougé » envoyée par `alertes.py` (`premiers_pas` : premier ordre il y a moins de 3 h, abonné, une seule fois, `notifications.type =
  'premier'`, au premier passage qui suit l'ordre) ; 3 · après la mise à jour suivante : ce qu'ont fait les mots + rappel du principe et
  des +50 pts par jour, bouton « J'ai compris, je joue ! » qui termine le parcours (`finirPas`, bandeau « Bravo, tu sais jouer ! »).
  Pendant le parcours : **FLASH masqué**, catégories derrière « Filtrer ▾ » (`#m-filtre`). Un joueur qui a déjà des ordres ne le voit jamais. **Revivre le parcours** (6/12, demande d'Eddy) : lien admin dans Mon compte « 🔄 Revivre le parcours d'un nouvel inscrit » (`k-demo`) : efface sur ce téléphone les mémos d'accueil, de premier pas, des cartes Ligues / Notifications, de la revue lue, de l'onglet du Classement et du Marché, puis note `strillo-demo-nouveau` (heure) : les ordres passés avant ne comptent pas pour le premier pas (`ordresPas`) ; rien ne change sur le compte (portefeuille, ligues, classements) ; la démo s'arrête à la fin du premier pas ; ensuite la carte « Nouveau · Joue l'actu entre amis » s'affiche même si l'admin a déjà des ligues (`strillo-demo-ligues`, effacé par ✕ ou « Découvrir les ligues »).
- Marché : bandeau défilant d'actualité (`bandeau`), compte à rebours de la prochaine mise à jour,
  **FLASH** (1/12, décision d'Eddy : « ça donne beaucoup d'indications aux joueurs » → plus rare et en retard : ≥ +25 % en 1 h,
  ≥ 10 mentions, non sensible, **au moins 3 grands médias en 24 h** (rang 1 ou 2 de `rang_media`, via `pourquoi` ; 2/12, décision d'Eddy après le cas IKEA : lancements de produits relayés par des sites conso ; règle revérifiée au moment de publier ; un FLASH déjà affiché qui ne la passe plus est retiré au passage suivant), repéré par `scripts/flash.py`, publié **30 min plus tard**, **un seul par heure** au plus, table
  `flashs` ; texte « X s'est envolé de +N % en 1 h · il y a 30 min », sur 2 lignes au plus pour qu'un nom long ne cache pas la suite, 3/12), top/flop en 6 h ou 24 h avec
  **catégories** (« Ça monte » et les « Tendances » du grand écran : seulement les mots cités par **au moins 2 grands médias** en 24 h (3 jusqu'au 5/12 ; décision d'Eddy : 3 écartait 123 hausses sur 270, surtout en société, culture, tech ; le FLASH reste à 3),
rang 1 ou 2 de `rang_media`, `grandsOk` ; 2/12, décision d'Eddy après GAD ELMALEH, tendance portée par la seule presse people ;
expliqué dans les règles « En pratique » ; « Ça retombe » inchangé) (Tout, Politique, Monde, Société, Économie, Tech, Sport, Culture, Autres), onglets (décision d'Eddy du
  1/12, comme avant ; **6/12, décision d'Eddy : ordre Top · Flop · « Les + cités », Top ouvert à chaque arrivée** (plus de mémoire `strillo-vue`) ; « Les + cotés » renommé « Les + cités » : on croyait que c'étaient les plus achetés) **« Les + cités »** (ex-« Les + cotés » ; 10 cours les plus hauts, non sensibles, selon la catégorie : rang,
  barre par rapport au 1er, variation 24 h ; phrase sur la période : poids divisé par 2 tous les 2,5 jours ≈ dernière
  semaine) / **Top** (ça monte) / **Flop** (ça retombe) ; pour Top et Flop seulement, choix **6 h / 24 h** (6 h au lieu
  de 1 h pour ne pas trop aider ; le FLASH et les alertes téléphone restent sur 1 h) ; **tuiles « vivantes »** (3/12, décision d'Eddy après maquette, variante B : fond vert pâle pour Top / rouge pâle pour Flop, catégorie en petit, mini-courbe des 24 h, `tuileVive`, `spTuile`, courbes chargées une fois par `chargerMini`) ; mémorisé `strillo-vue` ; recherche
  souple (crée le mot s'il n'existe pas ; message si mot en attente).
- **Recherche** (1/12, décision d'Eddy) : suggestions pendant la frappe (`suggestions`, dès 2 lettres) classées : début du
  nom, début d'un mot, contenu, puis **faute de frappe proche** (`proche` : distance d'édition ≤ 1, ≤ 2 si ≥ 7 lettres,
  inversion comptée 1 ; « micael caine » → MICHAEL CAINE) ; **mot coté contenu dans la recherche** (2/12, cas DAVID LISNARD créé en doublon de LISNARD, retiré le jour même) : chaque mot du nom coté est retrouvé (ou presque, ≥ 5 lettres) dans la recherche → proposé en tête (« emmanuel macron » → MACRON) ; et en validant une recherche sans nom exact, si un tel mot existe, encadré « X existe déjà. C'est lui ? » [Oui, X] [Non, coter « … »] avant toute création ; 6 au plus, triées par cours ; en dessous, **carte en pointillés violets** « X n'est pas encore dans le jeu / Ce n'est aucun de ces mots ? · ＋ Coter « … » maintenant · Gratuit et immédiat » (`.r-neuf`, `#r-coter` ; 2/12, cas DISIZ : l'ancienne ligne grise passait inaperçue, on croyait le mot introuvable ; sauf si le nom exact existe).
- **Brief du matin** : retiré le 1/12 (décision d'Eddy : doublon avec la revue de presse) ; la notification du matin est
  celle de la revue (7 h, avec l'évolution du portefeuille).
- **Revue de presse** (1/12, décision d'Eddy : « comme les vrais médias, une du matin et une du soir » ; 7 h et 18 h 30) : `scripts/revue.py`
  fabrique l'édition (table `revues`, 14 jours gardés). Sujets choisis par la place dans la presse, jamais par le ton :
  score = mentions 24 h × (0,1 + hausse 24 h bornée à 300 %), mots sensibles exclus ; « L'essentiel » = 3 sujets (≥ 10 mentions),
  puis 2 sujets par rubrique (≥ 5 mentions) ; **rubrique décidée par l'histoire retenue, pas par le mot** (6/12 au soir, remarque d'Eddy : un article de foot sur BILBAO sous « Culture ») : `classeur` de `revue.py` vote sur les articles de l'histoire (rubrique dans l'adresse, table `rubriques`, 2 points ; mots du `lexique` dans le titre, 1 point) et garde le résultat s'il a ≥ 3 points et ≥ 40 % des points, sinon la rubrique du mot. **Une seule histoire par sujet** (1/12, remarques d'Eddy : FRANCE en « Sport »,
  MARA = GAYET, BATMAN = CAINE, dépêches identiques) : `articles()` (24 h) prend l'article qui a le plus de voisins (titres
  partageant ≥ 2 mots porteurs hors nom du sujet) ; le sujet n'entre que si cette histoire couvre ≥ 3 sites et ≥ 30 % des
  sites qui en parlent (écarte FRANCE, NOËL, IA…) ; deux sujets qui racontent la même histoire (`meme_histoire`) sont
  regroupés (`aussi` : « JULIE GAYET · MARA ») ; une dépêche reprise mot pour mot (≥ 85 % de mots communs) n'est montrée
  qu'une fois. 90 sujets examinés au plus. Articles : 12 sites au plus, presse de référence d'abord (copie de `rang_media`
  dans `revue.py`, à garder identique).
  Page : **bouton rond « La Revue »** de la barre du bas (4e, après Portefeuille, noir, surélevé ; point rouge tant que la dernière édition
  n'a pas été ouverte, `majPointRevue`, mémorisé `strillo-revue-lue` ; décision d'Eddy : la carte en haut du Marché surchargeait,
  puis l'onglet ressemblait à une rubrique du jeu) → écran `#e-revue` (`vRevue`). **Mise en page de journal** (décision d'Eddy : « plus information que trading,
  plus officielle que jeu ») : police à empattements Newsreader, titre « La Revue de presse », double filet, édition et date,
  onglets des éditions (**les 2 dernières seulement**, 3/12, décision d'Eddy : les archives s'accumulaient), sections « À la une » puis rubriques ; par sujet : surtitre rouge (nom du mot, touche → fiche),
  grand titre du meilleur article, journal en italique, « à lire aussi » ; **ni cours, ni variation, ni bouton « + »** ;
  fin d'édition ❦ + partage WhatsApp ; bandeau des cours, compte à rebours et FLASH masqués sur cet écran (`rv-calme`). **Roue ⚙️** (`revueReglages`) : « Sélection STRILLO » (par défaut) ou « Mes journaux » (liste
  `JOURNAUX`, mémorisé dans le téléphone `strillo-journaux`) ; si aucun journal choisi n'en parle → meilleur article d'un
  autre titre. **Partenaire sponsorisé** prévu (`donnees.partenaire = {s: domaine, nom}`, vide pendant la bêta) : son article
  est toujours ajouté avec le badge jaune « SPONSORISÉ » (obligatoire : publicité reconnaissable) ; ne change jamais ni les
  cours ni le choix des sujets. Notification « 📰 La revue du matin / du soir » par `alertes.py` (`revue_du_jour`, une fois
  par édition et par joueur abonné, `notifications.type = 'revue'`, ouvre `#revue`).
  **« 📺 Regarder »** (2/12, décision d'Eddy, nom choisi le 2/12 au lieu de « Stories » : pas les mêmes infos que la revue → **vidéos courtes des médias**) : 3e bouton du
  sélecteur → plein écran (`ouvrirStories`) : Shorts YouTube des 24 h (`scripts/videos.py`, liste `CHAINES` : Brut, Le Parisien,
  TF1 Info, Le Figaro, Le Monde, L'Express, LCI, Le Point, France Culture, franceinfo, France Télévisions, France 3 Régions (2/12) ; Konbini écarté ; 3 par média au plus,
  du plus récent) → `site/videos.json` publié avec la page ; lecteur officiel YouTube (`youtube-nocookie`, API iframe), nom du
  média, barres de progression, **fil vertical qu'on fait défiler au doigt** (2/12, demande d'Eddy : plus de boutons Précédente / Suivante ; une page par vidéo, aimantée, vignette YouTube pendant le glissement, un seul lecteur posé sur la page affichée, voile transparent : toucher = pause / reprise, ▶ si le téléphone refuse de lancer seul ; flèches du clavier), vidéo suivante à la fin, ✕ ; met en pause la
  radio. Pas d'Instagram (aucun accès autorisé aux stories des autres comptes).
  **Onglets « 📰 Lire » / « 🎧 Écouter » / « 📺 Regarder »** (dans cet ordre, 2/12) (sélecteur en pilule, l'onglet choisi en noir) sous le titre de la revue (1/12, décision d'Eddy, variante 1 : la revue écrite reste
  intacte) : « Écouter » = derniers **journaux radio** publiés en podcast (`scripts/radio.py`, liste `JOURNAUX` : France Inter (flux officiel « Les journaux de France Inter », le plus récent), franceinfo « Le fil info » (flux officiel « L'info en 1 minute », le dernier fil info, 1 min, celui que joue l'appli franceinfo) et « Le 8h30 »
  (pas d'autre flux officiel des flashs franceinfo ; les flux « rss-rf.aerion.me » sont un site tiers, non utilisés),
  HugoDécrypte « Actus et interviews » (flux officiel Acast ; 2/12, demande d'Eddy : l'info des 15-30 ans), 20 Minutes flash,
  RTL, Europe 1 (journal sans météo ni nuit, 20 h en entier), RFI (Journal Monde, français facile), Radio Classique 7 h / 8 h, France Culture 8 h ;
  seulement le **dernier épisode** de chaque journal (moins de 26 h, ≤ 40 min ; 1/12, remarque d'Eddy : la même radio revenait plusieurs fois)) → `site/radio.json` publié avec la page. Filtre Tous / < 5 min / ≥ 5 min. Vignette = **pochette du podcast fournie par la radio dans son flux** (`itunes:image`,
  prévue pour les applis de podcasts ; jamais un logo récupéré ailleurs — 1/12, demande d'Eddy).
  Lecture du **fichier original depuis le serveur de la radio**, sans montage ni publicité autour, nom de la radio + lien
  « chez la radio ↗ » (comme une appli de podcasts ; une radio qui demande le retrait → on retire). **Lecteur** fixe au-dessus
  de la barre du bas (`#lecteur`, `ecouter`), qui reste pendant la navigation ; écran verrouillé via `mediaSession`.
- **Saisons mensuelles** (2/12, décisions d'Eddy, `saisons.sql`, `scripts/saisons.py`) : Classement → onglets **Saison** (par
  défaut, mémorisé `strillo-lvue` ; compte à rebours, règle de la saison, podium, liste en % de gain ; message si on n'a pas encore
  d'ordre dans le mois) / **Général** (valeur totale, l'ancien classement) / **Palmarès** (podium de chaque saison clôturée, mot du
  champion). Paliers : 🥇 1er, 🥈 2e, 🥉 3e, 🏅 top 10, 🎖️ top 50 ; **trophées à vie** (vitrine « MES TROPHÉES » dans Mon compte,
  « SES TROPHÉES » sur la fiche joueur, `trophees`) ; **avantages pendant le mois suivant** (`distinctions`) : titre sous le pseudo
  (`.t-pro`), pseudo et cadre photo or / argent / bronze, couronne 👑 au classement pour le champion, cadre violet pour le top 10
  (classes `mq-*`, classement, compte, fiche ; pas encore dans le fil des ordres ni le chat). **Bilan** plein écran à la première
  ouverture après une clôture (`verifierBilan`, mémorisé `strillo-bilan`) : rang, gain, meilleure position, trophée, avantage,
  « Démarrer <mois> avec 10 000 pts », partage. Saison 0 = décembre 2026 (% de gain depuis le 1er décembre, portefeuilles gardés) ;
  dès janvier 2027, remise à 10 000 le 1er. Règles expliquées dans « Comment sont calculés les cours » (section 4). Portefeuille
  masqué déjà offert à tous pendant la bêta (avantage du champion sans effet pour l'instant).
- **Ligues entre amis — étape 1** (4/12, décisions d'Eddy, maquette v4 ; **ouvertes à tous les joueurs le 5/12 à 14 h 30** (décision d'Eddy ; avant : visibles seulement pour l'admin et pour les membres
  d'une ligue**, `liguesOk`) : la barre du bas garde « Classement » (elle affichait « Ligues » jusqu'au 4/12 au soir, décision d'Eddy : plus clair), onglet **Ligues** en tête du Classement (`vMesLigues` :
  mes ligues, Créer / Rejoindre ; la carte « Saison officielle » a été retirée le 4/12 au soir, la bulle « Général » y mène) ; carte « Nouveau » en haut du Marché pour l'admin sans ligue (`#m-ligues`,
  fermable, `strillo-lg-carte`) + 3 écrans (`decouvrirLigues`) ; création en volet (`creerLigue` : nom, emblème, thème ; **toujours un
  portefeuille propre à la ligue**, décision d'Eddy du 4/12 au soir) ; invitation (`inviterLigue` : code, lien `https://strillo.fr/jouer.html?ligue=CODE`, WhatsApp,
  copier) ; lien ouvert → code gardé (`strillo-ligue-code`) jusqu'à la connexion, puis volet `rejoindreLigue` (**on part toujours de 10 000 pts** : la copie du portefeuille général et le bouton « Recopier » ont été retirés le 4/12 au soir, décision d'Eddy « pas très clair » ; `recopier_ligue` et `_copier_general` restent en base mais ne servent plus) ; écran `#e-lg` (`vLg`) : Classement (carte du mois, carte « 👛 Mon portefeuille de ligue » qui ouvre le Portefeuille sur l'onglet de la ligue, membres → `ficheAmi` = mots d'il y a 24 h sans montants) ; sous chaque pseudo, **nombre de mots détenus en ce moment** (5/12, demande d'Eddy, `nbMots`, champ `nb_mots` de `ligue_detail` : le nombre est en direct pour tout le monde ; 6/12, demande d'Eddy : plus aucun nom de mot sous les pseudos, les mots des amis ne se voient que dans le fil « Ce qu'ont fait tes amis » et la fiche d'un ami ; Brouillard = caché), Chat (`lgChat`, relu toutes les 20 s) ; **plus d'onglet Palmarès dans une ligue** (4/12 au soir, décision d'Eddy ; `ligue_resultats` reste rempli à la clôture, `lgPalmares` n'est plus affiché) ; ⚙️
  `reglagesLigue` (code, inviter, renommer, nouveau code, retirer un membre, quitter en 2 appuis) ; écran d'achat : case
  « Aussi dans mes ligues » (`#o-ligues`, `majAussi`, `ordreAussi` ; 4/12 au soir, décisions d'Eddy : **achat et vente** ; une ligne par ligue = case à cocher + **nombre de points modifiable** (au départ le même montant que l'ordre, dans la limite des points dispo de la ligue ou de la position) + dispo ; ligues impossibles affichées avec la raison ; cases retenues ligue par ligue dans le téléphone `strillo-aussi`, cochées au départ ; plus de pourcentage, jugé trop compliqué) ; règles : bloc « Les ligues entre amis » (`#r-ligues`, visible
  avec les ligues) ; **chat général masqué** (bouton Chat) pour ces joueurs. **Étape 2** (4/12 au soir) : onglet **Bonus · N** (les « cartes » renommées « bonus » à l'écran le 4/12 au soir, décision d'Eddy ; noms internes inchangés : `lgCartes`, `ligue_cartes`, `jouer_carte`) (`lgCartes`,
  `jouerCarte` : choix de l'ami et du mot dans un volet ; Bouclier prêt et Gels reçus affichés), effets ⚡ 🌫️ 🧊 à côté des pseudos,
  « 🌫️ portefeuille caché », « 🕵️ » en direct, petit titre de la semaine sous le pseudo, carte « 📋 Récap de la semaine » en tête du
  classement (8 jours) ; règles complétées (cartes, récap). **Portefeuille** (4/12 au soir, décision d'Eddy : même présentation partout) : onglets « Général » + un par ligue en haut de l'écran Portefeuille (`ongletsPorte`, `vPorteLigue`, mémorisé `strillo-pvue` pour la visite) : carte noire (valeur, % du mois, dispo, rang, **courbe de valeur** 7 J / CE MOIS-CI = `ma_courbe_ligue`, dessin commun `dessinerValeur`), boutons Investir / Voir la ligue, positions dépliables comme au général (nombre d'achats, courbe du mot avec tes achats, détail des achats = `ligue_mes_ordres`, fiche, Renforcer, Vendre). **Achat et vente dans une ligue = même écran d'ordre que le général** (`ordreLigue(t, sens)`, `ordreLig` : nom de la ligue sous le mot, points de la ligue (moins les strilli réservés) ; retour sur l'onglet de la ligue ; 6/12, demande d'Eddy : le bloc devient « Aussi dans le général et mes ligues » = case 🌍 Général (`data-al="g"`, ordre `investir` / `retirer` du général) + les autres ligues (`ordres_ligues`), chaque ligne préremplie avec le montant de l'ordre, dans la limite du portefeuille ; même mémoire des cases `strillo-aussi`, clé `g` pour le général). **Ordres programmés dans les ligues** (5/12, demande d'Eddy, `ligues_auto.sql`) : bouton « ⏱ Programmer cet achat » de l'écran d'ordre aussi dans une ligue (`programmerAchat(t, m, lg)`), bloc de revente auto sous chaque position de ligue (même `blocAuto(p, X)` / `brancherAuto(z, X)` que le général, contexte `XA` : `regler_auto_ligue`, fin = fin de la ligue), rubrique « ⏱ ACHATS PROGRAMMÉS » et « Réservé » dans l'onglet de la ligue (`lgAutos`, `chargerLgAutos`) ; règle dans `#r-ligues`. **Classement avec les ligues** (4/12 au soir, décision d'Eddy : « trop de bulles en haut ») : 3 bulles seulement, **Ligues · Général · Palmarès** — « Général » = le classement du mois (l'ancien onglet Saison, renommé) ; l'ancien classement à la valeur totale est masqué pour les joueurs qui ont les ligues (`vLigue`, `avecL`) et le fil « ● En direct » (ordres de tous les joueurs, en direct) passe **sous le classement Général** (`vSaison`, `#l-fil`, sous 1040 px ; décision d'Eddy du 4/12 au soir) ; les autres joueurs gardent Saison / Général / Palmarès / En direct jusqu'à l'ouverture des ligues à tous. **Récompenses** (6/12, décision d'Eddy, `recompenses.sql`) : ligue terminée → bloc des récompenses (`recompL` : champion = trophée, +1 bonus, emblème doré débloqué ; 2e / 3e = médaille ; ligue trop petite = message) et bouton « 📸 Partager le podium » (`partagerPodium` : image story 1080 × 1920 dessinée dans la page, partage du téléphone avec le fichier, sinon image affichée à enregistrer + texte) ; création de ligue : rangée « RÉSERVÉS AUX CHAMPIONS » (👑 🦅 💎 🐉, verrouillés sous le seuil) ; emblème doré affiché en pastille or (`embL`, `.eor`) dans la liste des ligues, l'en-tête et les onglets du Portefeuille ; onglet Bonus : « 👑 Bonus de champion », jauge à 6 (`lgCartes`, `recomp` = `mes_recompenses`) ; trophées de ligue sur fond doré dans « MES TROPHÉES » et « SES TROPHÉES » (`vitrineLg`) ; règle « Les récompenses » dans `#r-ligues`. **Mentions dans le chat de ligue** (11/12, `ligue_mentions.sql`) : taper « @ » propose les membres en bulles au-dessus du champ (`majAt`, `amisAt`), « @pseudo » ressort en couleur (`avecAt`), le membre visé reçoit une notification, les autres membres aussi (30 min au plus entre deux) ; règle ajoutée dans `#r-ligues`. **Modération du chat de ligue** (11/12, `ligue_moderation.sql`) : bouton « ⋯ » sur chaque message → volet (`actionsMsgLigue`) Supprimer (les siens ; tous pour l'organisateur ; confirmation en 2 appuis) ou Signaler ; message masqué affiché « Message masqué après des signalements » ; Admin → Messages : « Modération des chats de ligue » (`vAdminModLigues` : Rétablir / Supprimer, seulement les messages signalés) et « Mots bannis des chats » (`vAdminGrosMots` : ajouter, toucher un mot pour le retirer) ; l'ancienne liste du chat général ne s'affiche que s'il reste des messages ; règle dans `#r-ligues` ; `ligue_signalements` ajoutée à la sauvegarde. **Fil de la ligue** sous son classement : « CE QU'ONT FAIT TES AMIS · IL Y A 24 H » (`lgFil`, `ligue_fil` : achats et ventes des amis, sans montants, 24 h de retard, Brouillard = caché, Espion = en direct ; 7 jours, 40 lignes ; règle ajoutée dans `#r-ligues`). **Durée** (4/12 au soir, décisions d'Eddy après maquette https://claude.ai/artifact/LMVm1dDWVDuygX2vDwuZXS) : à la création, « DURÉE » Week-end / 1 semaine / 1 mois / Je choisis (date et heure, 8 semaines au plus), date de départ et de fin écrites en clair (`choixDuree`, `datesL` = même calcul que `_dates_ligue`) ; liste des ligues avec l'état (EN COURS · FIN…, COMMENCE…, TERMINÉE · TU AS FINI…, `etiqL`) ; sous le nom de la ligue « N joueurs · <durée> · fin dans… » / « commence dans… » / « terminée » (5/12, décision d'Eddy : la bulle noire « Tu es 1er sur N » répétait le classement, retirée ; carte « Commence dans… » gardée avant le départ) ; ligue terminée = podium et classement final (`lgFinie`), organisateur : « 🔁 Relancer une ligue avec le même groupe » (`relancerLigue`) ; avant le départ et après la fin : pas d'Investir / Renforcer / Vendre, raison affichée dans « Aussi dans mes ligues » ; courbe de ligue 7 J / TOUTE LA LIGUE ; règles mises à jour ; notifications `lg_debut`, `lg_rappel`, `lg_fin`, `lg_relance` (`alertes.py`). Accès pendant l'essai (décision d'Eddy du 4/12) : admin + 2 testeurs choisis
  par Eddy (`ligues_testeurs`) + joueurs invités par lien (`ligues_acces`). **Ouverture à tous le 5/12** (`ouverture_ligues.sql`, `liguesOk = !!moi`) : chat général retiré pour tous, sur téléphone comme sur ordinateur (bouton Chat de la barre du bas, chat au centre du Marché et colonne de droite ≥ 1320 px : `cibleChat` renvoie rien, `body.sans-chat`, plus de `avec-cote`, `chargerChat` ne lit plus rien, `#chat` renvoie au Marché ; 5/12, décision d'Eddy), Classement à 3 bulles pour tous ; au classement Général, sous chaque pseudo : valeur · **nombre de mots détenus en ce moment** (5/12, demande d'Eddy, comme dans les ligues ; `classement_mots.sql`), carte « Nouveau » du Marché pour tout joueur sans ligue, sauf pendant le « premier pas ».
- **GeoKiosk** (6/12, décision d'Eddy : « A » = dans STRILLO, **visible seulement par l'admin** pour l'instant ; maquette https://claude.ai/artifact/HyDJ3xrakhFgk1guRvTC4t) :
  jeu de géographie — un titre de presse dont la ville est cachée, on pose une épingle sur la carte. Accès : Mon compte → « 🌍 GeoKiosk »
  (`#geo`, `k-geo`, `vGeo`, écran plein `#e-geo` hors barre du bas) ; code dans `page/geokiosk.js` (chargé à la demande), carte **MapLibre GL 5.19**
  (jsDelivr) + tuiles **OpenFreeMap** (OpenStreetMap, sans clé), vue globe, **tous les noms de lieux masqués** pendant le jeu (couches `symbol`
  cachées). Partie du jour = `site/geokiosk.json` fabriqué par `scripts/geokiosk.py` : titres `presse` des 24 h sans drame ni justice
  (`DRAME_AUTO`), villes GeoNames cities15000 (≥ 100 000 hab., ≥ 20 000 en France, capitales ; autres noms des villes étrangères : ceux de la liste `FRANCAIS` de `lieux.py`, et pour les villes ≥ 1 million d'habitants ceux d'au moins 5 lettres (Riyad) ; noms qui sont aussi des mots courants dans `EXCLURE` ; un nom suivi de « d'/de/du/des » puis d'une majuscule n'est pas la ville, ex. « Détroit d'Ormuz » ;
  noms ambigus ou mots courants écartés, `EXCLURE` ; nom suivi ou précédé d'un mot en capitale = pas la ville, ex. « Nidal Hassan » ; guerre, frappes, attaques, accidents, épidémies, explosions, enquêtes, catastrophes naturelles écartés aussi, `DRAME_GEO` ; `VERSION` changée = partie du jour refaite), villes les plus citées (≥ 3 sites ; seulement des titres qui ne citent qu'une ville, ex. pas « Atlanta - Boston », et **seulement des titres de la grande presse** (rang 1 de `rang` + grands médias nationaux `NATIONAUX` : 20 Minutes, Le Parisien, BFMTV, TF1 Info, LCI, RTL, Europe 1… ; presse régionale écartée ; 6/12 au soir, décision d'Eddy : « Place du commerce autour de Caen. Brocante, toilettage… » d'un petit site local ne donnait aucun indice ; même règle pour la réserve des duels, titres d'autres sites retirés de `geo_lieux`)),
  2 en France au plus, un lieu par pays ailleurs ; ville et pays masqués dans le titre (`{X}`) ; lieu mystère = 3 titres de 3 sites, à l'étranger d'abord, sinon en France (points × 3 / × 2 / × 1).
  60 s par titre. **Points façon GeoGuessr** (6/12 au soir, décision d'Eddy) : 5 000 × e^(−distance / 1 500 km), 5 000 sous 25 km (100 km ≈ 4 700, 500 km ≈ 3 600, 1 500 km ≈ 1 800) ; plus d'indice ni de points liés au temps ; partie du jour = **5 titres** (`PAR_JOUR`) ; **lieu mystère retiré** (6/12 au soir, décision d'Eddy : « il faut deviner un lieu, c'est tout » ; `MYSTERE = False` dans `geokiosk.py`, ignoré par la page) ; carrés 🎯 ≥ 4 500, 🟩 ≥ 3 500, 🟨 ≥ 2 000, 🟧 ≥ 700, 🟥.
  **Duels 1 contre 1** (6/12 au soir, décisions d'Eddy : « vraiment comme GeoGuessr », plusieurs parties par jour) : accueil GeoKiosk = partie du jour + duel (mode ⚡ En direct / 🕐 En différé ; titres d'aujourd'hui, de la semaine, du mois ou de l'année, période grisée s'il y a moins de 12 lieux) ; adversaire : **ami par lien** (`https://strillo.fr/jouer.html?geo=CODE`, WhatsApp, copier, autres réseaux ; gardé dans `strillo-geo-code` jusqu'à la connexion), **membre de mes ligues** (notification), **au hasard** (rejoint un défi ouvert d'un autre joueur — direct : créateur présent depuis moins de 45 s ; différé : 7 jours — sinon, au bout de 8 s, **🤖 Robot** (6/12 au soir, demande d'Eddy) : joueur fictif `_geo_robot()` (uuid fixe, sans compte ; clés étrangères `j2` / `joueur` retirées), erreur tirée au hasard (25 % < 220 km, 45 % 200-1 500 km, 22 % 1 500-4 000 km, 8 % plus loin), en direct réponse 8 à 43 s après l'ouverture du titre (datée dans le futur, comptée par `_fait`), en différé tout de suite ; pas de notification au robot) ; « MES DUELS » (à toi de jouer, en attente, gagné / perdu). **Attente légère** (13/12, décisions d'Eddy « A » et « B ») : pendant un duel, le téléphone ne demande plus que le petit « pouls » du duel (`geo_pouls`, toutes les 1,5 à 2 s) et ne relit l'état complet qu'au changement ; le salon d'attente arrête de demander au bout de 5 min et affiche « Ton adversaire n'est pas encore arrivé » + bouton « Toujours là ? Continuer d'attendre » (`attendre` dans `salon`). 6 000 points de vie ; à chaque titre le plus loin perd l'écart de points × multiplicateur. **Direct** : salon d'attente, décompte, 12 titres au plus jusqu'à 0 PV, « ⚡ X a répondu · plus que 15 s », réponse de l'adversaire en orange sur la carte, titre suivant 8 s après. **Différé** : 5 titres joués à son rythme, l'épingle de l'adversaire apparaît après chaque réponse s'il a déjà joué ; résultat quand les deux ont fini. Réponses calculées sur le serveur (`supabase/geokiosk.sql`) : la bonne ville n'arrive qu'après avoir répondu. **Réserve** `geo_lieux` : chaque jour par la collecte, et un an rempli d'un coup depuis l'archive GDELT (`geokiosk-reserve.yml`, `geokiosk.py archive|presse`). Accès : l'admin, les testeurs de `geo_testeurs` (7/12 : Maxou, choisi par Eddy) et tout joueur entré dans un duel par lien (`geo_acces` ; lien « GeoKiosk » de Mon compte alors visible, au même endroit que pour l'admin). La « décennie » demandée par Eddy est impossible : les titres commencent fin 2025.
  **Voyage dans le temps** (8/12, décision d'Eddy « allons-y » après la maquette https://claude.ai/artifact/MEpsz3BDNzL9DvSHsEXFin et l'exemple du 4 septembre 1914 ; jeu = moyen de s'informer et d'apprendre) : bloc « VOYAGE DANS LE TEMPS · SOLO · ESSAI » sur l'accueil GeoKiosk (mêmes accès que GeoKiosk), choix **Une année** (2012 → 2025 : vrais titres de presse) ou **L'histoire** (époques : avant 1870, 1870-1913, 1914-1918, 1919-1938, 1939-1945, 1946-1975, 1976-1999, 2000-2011 : phrases des pages mensuelles de Wikipédia) ; période proposée si ≥ 12 lieux ; choix gardé dans `strillo-geo-choix.voy`. Partie = 5 lieux différents tirés au hasard dans le fichier `histoire/<période>.json`, rangés par date (`voyage`, même écran de carte et mêmes points que la partie du jour ; date en rouge au-dessus du titre ; ancien nom affiché « Petrograd (aujourd'hui Saint-Pétersbourg) »). Après chaque réponse, **« À lire »** : presse = lien vers l'article ; Wikipédia = page de l'événement (bataille, traité… repérée dans la ligne, sinon la page du mois) + **« Pour comprendre »** (début de la page, lu par le téléphone du joueur sur l'API publique de Wikipédia) + **la une d'un quotidien du lendemain sur Gallica** (simple lien, rien n'est lu chez la BnF : Le Figaro 1854-1862, Le Petit Journal 1863-1875, Le Petit Parisien 1876 → 16/8/1944 ; adresse `ark:/12148/<journal>/dateAAAAMMJJ`). Bilan **« Ce que tu as appris »** (`bilanVoyage` : date, lieu, phrase en clair, liens ; Rejouer = nouveau tirage) ; rien n'est gardé ni compté. Pas encore de duel sur une époque. Les titres des journaux anciens eux-mêmes (dépêches de Gallica) attendent l'accord de la BnF (e-mail d'Eddy). **Avant ouverture aux joueurs** : ajouter Wikipédia (API) et Gallica à `legal.html`.
  **10/12 (décisions d'Eddy « 1B, 2 oui, 3A, 4C »)** : accueil — années et époques en **cartes qui défilent au doigt** (`.gk-rang` : dates en gros, nom, nombre de lieux ; époques de la plus récente à la plus ancienne) ; **duels sur une époque** : sous « TITRES DE… », rangée « OU UN VOYAGE DANS LE TEMPS » (époques avec ≥ 12 lieux dans `geo_reserve().epoques`), date au-dessus du titre, « À lire » et « Pour comprendre » après chaque manche (`geo_histoire.sql`) ; **liens « À lire »** (cas Trotski : le lien menait à la personne) — lien principal = page du mois Wikipédia ouverte et surlignée sur la ligne de l'événement (`#:~:text=`, `surLigne`), « 🏛️ L'événement » seulement si le lien est un vrai événement (bataille, traité… : champ `r`, `PORTEUR` dans `histoire.py publier`), sinon « 🔎 En savoir plus » (champ `w`) ; **Gallica** : l'ancien lien « une du lendemain » ne parlait pas de l'événement (retiré) ; la recherche Gallica par lien (moteur `services/engine/search/sru` avec journal et dates) est **bloquée par la protection Cloudflare de la BnF** même depuis un téléphone (test d'Eddy) → lien « 🗞️ Le Petit Parisien du 17 janvier 1928 et des jours suivants » vers le numéro du lendemain (`ark:/12148/<journal>/dateAAAAMMJJ`, testé par Eddy : ouvre le bon jour ; flèche → pour les jours suivants, loupe pour chercher), calendrier de l'année (`dateAAAA`) si la date n'est connue qu'au mois ; le mot passé dans l'adresse (`dateAAAA.r=mot`) n'est pas surligné (test d'Eddy) → sous le lien, « Pour trouver l'article : touche « Rechercher » et tape **Trotsky** » + bouton Copier (`motGallica` : nom de la personne ou du sujet, sinon le lieu ; le bouton « Rechercher » de la page Gallica n'est pas bloqué). **Logo** (10/12, choix d'Eddy) : « geoKiosk », globe vert-jaune à la place du « o », épingle rouge en point du « i », K majuscule (`LOGO`, `.gk-logo` dans `geokiosk.js` et `geokiosk.html`) ; baseline **« L’actu a une adresse. »** ; icône = globe + épingle (`geo-192.png`, `geo-512.png`, `geo-apple.png`) ; aperçu des liens `geo-og.png` (1200 × 630, logo + baseline).
  **Article retrouvé dans la presse de l'époque** (10-11/12, décision d'Eddy : « vas-y pour tout le reste, sans attendre la BnF, je veux valider la technique » ; change la règle « à grande échelle seulement avec l'accord de la BnF ») : depuis le navigateur intégré du PC d'Eddy (Gallica répond normalement hors serveurs), pour les 241 événements Wikipédia datés au jour entre 1854 et le 14/8/1944 : `services/Issues` (numéros de l'année du journal) puis `services/ContentSearch?ark=<numéro>&query=<mots>` dans les 4 numéros qui suivent l'événement (mots = nom de la personne ou du sujet, noms propres et mots longs du titre, lieu) ; ~4 s entre deux lectures, arrêt automatique après 4 refus ; ~1 h 10, aucun refus de Gallica. 139 réponses, gardées seulement si le lieu (ou un nom propre précis) et un autre mot de l'événement sont surlignés ensemble, puis relues à la main : **36 retenues** dans `scripts/gallica_trouves.json` (clé `date|lieu|masque[:60]`, extrait corrigé des erreurs de lecture), ex. Trotski → Le Petit Parisien du 19/1/1928 à la une, Stalingrad → 21/11/1942, Botha → 30/8/1919. `histoire.py publier` ajoute le champ `g` à la manche ; la page affiche « 🗞️ Le Petit Parisien du 19 janvier 1928, à la une · Gallica (BnF) » (lien `ark:/12148/<numéro>/f<page>.item.r=<mot>`) et l'extrait entre guillemets, à la place du lien vers le numéro du lendemain ; en duel aussi (`geo_lieux.gallica`). **2e recherche (11/12, plusieurs journaux : Le Temps, Le Petit Parisien, Journal des débats…, événements de 1789 à 1944, article relu page entière, lieu à moins de 700 caractères d'un mot de l'événement)** : arrêtée à 183 événements sur 338 quand le volet du navigateur s'est fermé (résultats gardés dans la mémoire du navigateur, `strillo-gallica2`) ; 103 réponses relues à la main, faux positifs écartés (cours de Bourse, publicités, lieux mal repérés comme « L'Union » soviétique) → `gallica_trouves.json` complété. **3e passage (11/12, 12 h 40 → 13 h 55, tri plus sévère : lieu à moins de 400 caractères d'un nom propre de l'événement)** : arrêté à 37 événements sur 289 (Eddy éteint son PC) ; Gallica refusait ~3 lectures de page sur 10 (`texteBrut`, réponse 429 ; la recherche `ContentSearch` jamais) → lectures de page espacées de 15 s, nouvel essai après 1 min ; 17 réponses, presque toutes déjà trouvées dans un autre journal, 1 ajoutée (pacte germano-danois, Le Temps du 2/6/1939). Résultats gardés dans la mémoire du navigateur (`strillo-gallica2`, 219 événements passés). **Reprise du 11/12 à 18 h** (155 événements restants, ~16 par heure, aucun refus) : à 19 h, 2 articles ajoutés (séisme de San Francisco, Le Petit Parisien du 21/4/1906 ; lancement du Pourquoi pas ? à Saint-Malo, Le Temps du 19/5/1908) → 68 articles. **22 h** : recherche presque finie (149 événements sur 155, aucun refus) ; 12 articles de plus, du Journal des débats de 1822 à 1863 (Chateaubriand ambassadeur à Londres, ordonnances de Saint-Cloud, citadelle d'Anvers, cendres de Kléber à Strasbourg, mariage Hanska à Wiesbaden en présence de Balzac, annexion de Cracovie…) → **80 articles**. Écartés à la relecture : faux résultats, et manches dont le « lieu » est en fait un nom de personne (duc d'Orléans, prince de Joinville, comte de Bondy, comte d'Aberdeen, chapelle Saint-Jérôme) — **22 h 40 : recherche finie** (155 sur 155 ; dernier résultat écarté : « Gambetta » pris pour un lieu). Décision d'Eddy : ces manches sont retirées — `histoire.py` : `TITRE_NOBLE` (« duc d'{X} », « prince de {X} »… écartés par `nom_de_personne`), liste `RETIREES` (jour, lieu) écartée par `publier` ; `charger` passe ces manches en époque `theme-retire` dans `geo_lieux` (plus jamais tirées, les duels déjà joués restent lisibles). Plus rien à chercher sur Gallica pour ces événements ; restent l'accord de la BnF (e-mail d'Eddy) pour un usage à grande échelle et la mention de Gallica dans `legal.html` avant l'ouverture aux joueurs. À refaire pour d'autres événements : même méthode, petits lots, depuis le PC d'Eddy. **4e recherche (11/12, 23 h, décision d'Eddy : « on prend tout ce qu'on peut pour Gallica, c'est un point fort de l'argument »)** : `scripts/gallica_navigateur.js` (à coller dans l'onglet gallica.bnf.fr du navigateur intégré ; `G3.lancer()`, état dans `G3`, reprise automatique grâce à la mémoire du navigateur `strillo-gallica3`) — tous les événements datés au jour de 1814 au 14/8/1944 jamais cherchés (~1 500, surtout les batailles et traités de Wikidata), 2 journaux par époque (Le Petit Parisien, Le Temps, Journal des débats, Le Siècle, Le Constitutionnel, Le Matin), 4 numéros après la date (plus tard avant 1850 : la nouvelle mettait des jours), seulement `Issues` et `ContentSearch` (jamais refusés), ~3 s entre deux lectures, arrêt après 6 refus de suite ; réponse gardée si le lieu et un nom de l'événement sont surlignés dans le même passage ; relecture à la main avant ajout à `gallica_trouves.json`. ~1 min par événement, donc ~20 h : PC d'Eddy allumé, appli Claude ouverte. Rien ne touche la base du jeu. **2e passe (décision d'Eddy, 11/12, 22 h 53 : « tu pousses au max, en dates et en nombre de journaux, pour le moment c'est no limit »)** : `gallica(2)` = `G4` (mémoire `strillo-gallica4`), lancée dans le même onglet, démarre toute seule à la fin de la 1re — tous les événements datés au jour **de mai 1789 à 1955** restés sans réponse, dans d'autres journaux (arks vérifiés le 11/12 : Le Moniteur universel 1789-1901, La Presse 1836-1955, Le Petit Journal, Le Figaro (quotidien depuis 1866, jusqu'en 1955), Le Gaulois, La Croix (→ 1955), Le Journal, L'Humanité (→ 1955), L'Écho de Paris, Paris-soir, L'Ouest-Éclair ; aussi disponibles, pas encore utilisés : L'Intransigeant, Excelsior, L'Action française, L'Auto, Gil Blas, Le XIXe siècle, Le Rappel, La Lanterne, L'Aurore), jusqu'à 4 journaux par événement. Après 1944 les articles sont encore protégés : lien + courte citation seulement (à revoir avec l'accord de la BnF / un avocat avant l'ouverture large). **Point du 12/12, 8 h** : 1re passe à 1 087 événements sur 1 208 (9 h, 9 refus passagers) ; 524 réponses, dont 178 où le lieu et un nom de l'événement sont dans le même passage : relues à la main, **143 articles ajoutés** (traités de Locarno, de Riga, de Turin 1860, pacte Briand-Kellogg, Vimy, Saint-Mihiel, Tobrouk, Mers el-Kébir, sabordage de Toulon, Custoza, Mentana…) → **223 articles** dans `gallica_trouves.json` ; nouvelles entrées en clé courte `date|lieu|` (acceptée par `histoire.py publier` quand la clé complète manque). Restent à relire : les ~350 réponses « larges » (lieu et nom dans des passages différents) et la fin de la passe. **13/12, 14 h 30** : 1re passe finie (1 208 sur 1 208). 2e passe (`G4`) : s'était arrêtée dès sa relance du matin sur 6 refus passagers de Gallica (403 sur la recherche), relancée à 14 h 15 quand Gallica répondait de nouveau (on n'insiste jamais pendant un refus) ; 177 réponses, 27 où le lieu et un nom de l'événement sont dans le même passage, relues à la main : **20 articles ajoutés** (De Paolo à Indianapolis 1925, Grand Prix d'Italie à Monza, accord anglo-polonais d'août 1939, libération de Paris dans Le Figaro du 23/8/1944, Bastogne, Varsovie, Manille, Colmar, Trieste, Nuremberg, Nagasaki…) → **243 articles** ; pour ces articles récents (encore protégés), extrait d'une douzaine de mots au plus. Écartés : résultats sans rapport (Table ronde de Londres, Athènes), presse d'Occupation trop illisible (Anzio). **13/12, 15 h** (accord d'Eddy) : réponses « larges » de la 1re passe relues (169 pas encore couvertes) — gardées seulement quand le passage qui cite le lieu décrit lui-même l'événement (« La défaite d'Adoua n'a été connue qu'à deux heures du matin », « La paix d'Orient est signée, et Lausanne fête l'événement », Verdun le 22/2/1916, Sedan le 16/5/1940, Solférino, Magenta, Rapallo, Westerplatte, guerre d'Espagne…) : **85 articles ajoutés → 328 articles**. Écartés : lieu cité pour autre chose (cours de Bourse, annonces, dépêche d'avant l'événement), manches au lieu douteux. Reste : la suite de la 2e passe (~460 événements, ~1 par minute, PC allumé). **13/12, 23 h** : 2e passe finie (relecture à faire) ; **3e passe** `gallica(3)` = `G5` (mémoire `strillo-gallica5`) : événements datés au jour de 1869 à 1948 sans réponse aux 2 premières passes, dans 7 journaux pas encore utilisés (arks vérifiés le 13/12 : L'Intransigeant, Excelsior, L'Action française, Gil Blas, Le XIXe siècle, Le Rappel, L'Aurore ; L'Auto et La Lanterne refusés), lancée pour démarrer après la fin de « la une d'il y a 100 ans » (`U100`). **14/12** : 2e passe (426 réponses) et 3e passe (444 événements, 15 réponses) finies ; relues à la main (passage qui décrit l'événement), **136 articles ajoutés → 464** dans `gallica_trouves.json` ; extrait = le passage qui cite le lieu, coupé à ~28 mots (12 après 1944), vide si la lecture machine est trop bruitée.
  **Archives Le Temps** (13/12, choix d'Eddy : articles d'époque après 1955, là où Gallica s'arrête) : `scripts/letemps_navigateur.js` (à coller dans l'onglet letempsarchives.ch du navigateur intégré ; `letemps().lancer()`, état dans `LT`, mémoire `strillo-letemps`) — recherche du site `POST /rechercheAjax` (`type=articles`, `qry`, `skip`, `sort`, sans jeton) ; la syntaxe accepte `+mot` (ET) et le champ `id:GDL_AAAA_MM_JJ*` / `id:JDG_…` qui limite aux numéros d'un jour → numéros parus 1 à 4 jours après l'événement (6 avant 1900), lieu + deux autres noms de l'événement (niveau 1) ou lieu + nom de l'événement (niveau 2, relu) ; la une (page 1) d'abord. Le site ne donne pas le texte (l'extrait est une image) : pas de citation, seulement le lien. Ordre : événements de 1956 à 1998, puis les plus anciens sans article Gallica (Gazette de Lausanne depuis 1798, Journal de Genève depuis 1826). Réponses relues → `scripts/letemps_trouves.json` (clé `date|lieu|`, {u: lien de l'article, n: journal, j: date, p: page}), lu par `histoire.py publier` après `gallica_trouves.json` (Gallica d'abord) ; la page affiche « 🗞️ La Gazette de Lausanne du 25 septembre 1957, à la une · Archives Le Temps » (`G.u`), en duel aussi (`geo_lieux.gallica`). 1re recherche lancée le 13/12 à 19 h 50 : 1 928 événements. **14/12** : finie, 346 réponses ; relecture : gardées si la recherche contenait au moins un nom propre ou un mot précis de l'événement (pas seulement « accords », « organisation », « monde », « Paris »…) → **257** dans `letemps_trouves.json` (le site ne donnant pas le texte, la relecture se fait sur les mots cherchés).
  **« La une d'il y a 100 ans » en vraie partie** (13/12, décision d'Eddy) : `scripts/une100_navigateur.js` (onglet gallica.bnf.fr du navigateur intégré ; `une100().lancer()`, état `U100`, mémoire `strillo-une100`) lit le texte de la une du Petit Parisien (`f1.texteBrut`) pour chaque jour du 14/12/1926 au 31/12/1927, une lecture toutes les 15 s, après la fin de la recherche `G4` ; le texte est ensuite repris par Claude, qui y repère les villes et les titres avec les outils de la partie du jour, pour faire une partie « il y a 100 ans » chaque jour (à construire). Presse régionale ancienne : Limédia Kiosque (Lorraine) répond depuis le navigateur (recherche `/recherche/?query=`), mais couvre la même époque que Gallica ; laissée de côté pour l'instant.
  **11/12 (décision d'Eddy après les deux études de contenus : « fais tout, ne te limite pas »)** — récolte `histoire-plus.yml` / `scripts/histoire_plus.py` (Wikidata + début des articles Wikipédia, fichiers `wd-evenements.json.gz` et `wd-themes.json.gz` dans la release `histoire`, rien dans la base) : **événements** (batailles, sièges, traités, révoltes, soulèvements, expositions universelles, manifestations… avec date, lieu placé, article en français et ≥ 6 langues de Wikipédia ; phrase à deviner = les 2 premières phrases de l'article, lieu masqué ; `k = evt`, lien « 🏛️ L'événement » = l'article) rangés dans les époques par `histoire.py publier`, donc aussi dans les duels après `geo-histoire.yml` ; **deux époques ajoutées** : `0001-1499` « Antiquité et Moyen Âge » (affichée « Avant 1500 ») et `1500-1699` « Renaissance et Grand Siècle » ; `avant-1870` affichée « 1700–1869 · Des Lumières au Second Empire » ; **modes à thème** (solo, rangée « PAR THÈME » du Voyage dans le temps, fichiers `histoire/theme-*.json`, 3 000 manches au plus, jamais dans les duels) : 👶 « Où est né… ? » (personnes à ≥ 110 langues de Wikipédia), 🏷️ anciens noms de villes (« Jusqu'en 1920, cette ville s'appelait « Pressburg » »), 🏛️ patrimoine mondial de l'UNESCO, 🚴 sport (étapes du Tour de France : départ donné, arrivée à trouver ; Jeux olympiques) — toujours un article à lire ensuite (« Pour comprendre » + « En savoir plus ») ; films écartés (lieu trop vague), tableaux récoltés mais non publiés (lieux de Wikidata peu fiables : « La Rue Montorgueil » placée à Nancy), attentats écartés, après la réponse la phrase d'origine est montrée pour un événement (`revele`), photos d'époque et événements GDELT abandonnés après étude. **« Ce jour-là »** : carte en tête de l'accueil GeoKiosk « Un 11 décembre, dans l'histoire » = 5 événements d'avant 2012 datés au jour (`histoire/jour-MM-JJ.json`, fabriqués par `publier` : les plus connus d'abord, 5 lieux différents, 2 par époque au plus), même écran et mêmes liens que le voyage ; score du jour gardé dans le téléphone (`strillo-geo-cj`) ; sous la carte, lien « 🗞️ Le Petit Parisien du 11 décembre 1926 · il y a 100 ans » (Gallica, simple lien, jusqu'en 2043). **« À lire »** : pour un événement depuis 1945, lien « 📺 Archives de l'INA · chercher « … » » (recherche du site ina.fr, simple lien) ; le lien Gallica n'est proposé que pour les événements (pas pour les modes à thème). Reste à faire : presse régionale ancienne (Kiosque lorrain, Mémoire et actualité Rhône-Alpes : à tester depuis le PC d'Eddy après la recherche Gallica), une d'il y a 100 ans en vraie manche, page « Décembre 2026 » de Wikipédia pour l'actu du mois.
  **11/12 midi (remarque d'Eddy : « le 1v1 n'est pas une catégorie à part. Toutes les parties peuvent être en solo, ou en 1v1 (direct ou différé) et contre un robot, temporairement pour tester »)** — accueil GeoKiosk refait en deux blocs (`accueil` de `geokiosk.js`) : **« 1 · Choisis ta partie »** (rangées de cartes : L'ACTU — Aujourd'hui, La semaine, Le mois, L'année ; CE JOUR-LÀ + carte « Il y a 100 ans » vers Gallica ; UNE ANNÉE ; L'HISTOIRE ; PAR THÈME ; choix gardé dans `strillo-geo-choix.partie`) puis **« 2 · Comment ? »** : 👤 Solo · ⚡ Duel en direct · 🕐 Duel en différé (`choix.comment`) ; en solo un bouton « Jouer en solo · 5 lieux » ; en duel les adversaires : ami par lien, membre de mes ligues, au hasard, **🤖 Contre le Robot** (`geo_robot`, tout de suite). Solo : Aujourd'hui = la partie du jour (mêmes titres pour tous, bilan gardé) ; semaine / mois / année = 5 titres tirés dans `geo-actu.json` (publié à chaque collecte par `geokiosk.py actu` : réserve des duels des 31 derniers jours en entier, le reste de l'année en échantillon, 2 500 manches au plus) ; ce jour-là, année, époque, thème = fichiers `histoire/*.json`. Duel : période = la partie (`cejour-MM-JJ` pour ce jour-là, `theme-…` pour un thème), possible s'il y a ≥ 12 lieux en réserve (≥ 5 pour ce jour-là), sinon message et boutons grisés. Les blocs séparés « Partie du jour », « Ce jour-là », « Voyage dans le temps » et « Duel 1 contre 1 » n'existent plus.
  **11/12, 13 h (remarque d'Eddy : « ces écrans sont trop fournis et compliqués » ; maquette cliquable des 3 solutions https://claude.ai/artifact/KrwQpkiG3kfDHGCUCVa5kj, choix « A »)** — un écran = une question (`accueil` de `geokiosk.js`, remplace les deux blocs ci-dessus) : accueil = logo, gros bouton « Jouer la partie du jour » (`.gk-jour` ; « Partie du jour faite ✓ » + score ensuite), 3 tuiles (`.gk-tu`) 📰 L'actu · 🏛️ L'histoire · 🎯 Par thème, puis « MES DUELS » seulement s'il y en a ; une tuile ouvre sa liste (`ecran`, bouton « ‹ Retour ») : actu = Aujourd'hui / La semaine / Le mois / L'année ; histoire = « Un 11 décembre » (+ lien « la une du Petit Parisien d'il y a 100 ans »), rangée des années, liste des époques ; thèmes = liste. **Plus de nombre de lieux sous les cartes.** Toucher une partie ouvre un volet du bas (`volet`, `remplir`, `feuille`) « Comment veux-tu jouer ? » : 👤 Solo · ⚔️ Défier un ami · 🤖 Contre le Robot (en direct) ; « Défier un ami » → ⚡ En direct / 🕐 En différé (`choix.comment`), puis lien, membre de mes ligues, au hasard. Boutons grisés avec un message si la partie n'est pas prête (solo) ou s'il n'y a pas assez de lieux (duel). Changer d'écran remonte en haut de la page (`.gk-page`).
  **Page à part** (8/12 au soir, décisions d'Eddy : « mieux à part » ; adresse strillo.fr/geokiosk pour l'instant, un domaine à lui à terme ; mêmes comptes que STRILLO ; un simple lien dans STRILLO ; accès toujours limité à l'admin et aux testeurs) : `page/geokiosk.html` (strillo.fr/geokiosk.html, aussi strillo.fr/geokiosk) = même code de jeu (`geokiosk.js`, `GeoKiosk.ouvrir(el, {code, quitter, lien})`), sa propre icône (`geo-192.png`, `geo-512.png`, `geo-apple.png` : globe vert-jaune et épingle rouge sur bleu nuit) et son manifeste (`geokiosk.webmanifest`, s'installe à part sur le téléphone), aperçu de lien GeoKiosk ; même site donc **même connexion** que STRILLO ; sans connexion : écran « Me connecter » → jouer.html (présentation sautée) puis retour automatique (`strillo-retour` = `geokiosk`, lu par `onAuthStateChange`) ; connecté sans accès (`geo_acces`) : « Bientôt ici ». Dans STRILLO : le lien de Mon compte, `#geo` et les anciens liens `jouer.html?geo=CODE` mènent à `geokiosk.html` ; les nouveaux liens de duel sont `https://strillo.fr/geokiosk.html?geo=CODE` ; le ✕ d'une partie revient à l'accueil GeoKiosk, celui de l'accueil ramène à STRILLO. `collecte.yml` remplace `__VERSION__` aussi dans `site/geokiosk.html`. Domaine : `verif-domaine.yml` (à la main, annuaires officiels RDAP, « LIBRE » / « PRIS » ; pour un nom pris : dates, serveurs de noms, et ce que montre le site). 8/12 : geokiosk.fr, geokiosque.fr, geo-kiosk.fr libres ; geokiosk.com pris depuis 2004 ; marque vérifiée par Eddy à l'INPI.
  **Règles** (7/12, remarque d'Eddy après un duel avec Maxou : « il n'avait aucun contexte ») : écran « Les règles » (`regles`) en 6 cartes (titre et ville cachée, épingle et 60 s, points jusqu'à 5 000, duel à 6 000 PV, direct / différé, astuce) montré **avant tout, à la première ouverture de GeoKiosk** — y compris en arrivant par un lien de duel, avant de rejoindre — mémorisé dans le téléphone (`strillo-geo-regles`, effacé par « Revivre le parcours ») ; bouton « ❓ Règles » sur l'accueil GeoKiosk pour les revoir. **Habillage modernisé** (6/12, remarque d'Eddy « ça fait un peu vieux ») : carte plein écran, titre et boutons dans des cartes flottantes translucides (`.gk-verre`), étape, score du jour et chrono en anneau, accueil et bilan sur fond bleu nuit avec le vert-jaune du jeu ; volet de réponse en encre foncée. Le volet de réponse reste dans la carte (`.gk-carte` sans débordement : il cachait Indice / Valider, 6/12). Résultats de la partie du jour gardés dans le téléphone (`strillo-geo-<jour>`) ; aucun effet sur les strilli ni les cours. **Avant toute ouverture
  aux joueurs** : ajouter OpenFreeMap / OpenStreetMap et jsDelivr (MapLibre) à `legal.html`, classement en base, règles.
- **Mots suivis** (1/12, décision d'Eddy) : étoile ☆/★ sur la fiche (`#t-suivre`), case « 🔔 Me prévenir quand ce mot bouge
  de ±10 % en 1 h » ; rubrique « MOTS SUIVIS ★ » dans le Portefeuille (`vSuivis`) ; 100 au plus ; notification par
  `alertes.py` (`alertes_suivis`, pas pour un mot détenu, déjà couvert).
- **Courbe du portefeuille** (1/12) : dans la carte noire du Portefeuille (`#p-val`, `majCourbePorte`) : valeur totale
  dans le temps (7 J / 1 MOIS / TOUT), **axe vertical gradué**, ligne pointillée « départ 10 000 », point final = valeur actuelle,
  **curseur** au doigt ou à la souris (bulle : date, valeur, écart depuis le départ).
- **Lecture des courbes au doigt** (12/12, remarque d'Eddy : la bulle noire cachait la courbe ; maquette https://claude.ai/artifact/8h8dnrRd4RwVHwfDzojbru, choix « A ») : courbe d'une position (Portefeuille, avec tes achats) et courbe de valeur (Portefeuille général et de ligue) : une bande de 46 px au-dessus du graphique (`bandeCourbe`, `.bande-c`) affiche « Touche la courbe pour lire les valeurs », puis la bulle (date, valeur, %) qui suit le doigt de gauche à droite sans jamais recouvrir la courbe.
- **Achat plus ancien que la courbe** (13/12, demande d'Eddy : sur la courbe 7 jours d'une position, un achat de plus de 7 jours n'avait plus de point) : `graphe` place son point bleu sur le bord gauche à la hauteur de son cours, avec un trait pointillé violet de ce niveau ; l'échelle verticale inclut le cours des achats ; petite phrase d'explication sous la courbe ; la date de chaque achat s'écrit avec le jour (« ven. 4 déc. 13:22 », `heureMsg`) au lieu de « ven. 13:22 » — Portefeuille général et de ligue.
- **Investir en 2 gestes** (1/12) : bouton « + » (`.pinv`, `data-inv`) sur les lignes (Les + cotés, recherche, mots
  suivis…) → volet en bas (`investirVite` : 100 / 500 / 1 000 / 2 000 / Tout, « Voir la fiche complète »).
- Marché sur **grand écran (≥ 1040 px)** : **grande barre de recherche centrée** au-dessus des colonnes (bord
  foncé, plus grande), avec en dessous les **« Tendances »** = 5 plus fortes hausses 24 h non sensibles (≥ 3 mentions),
  cliquables (`majTendances`) — choix « 2 » d'Eddy du 30/11.
- Marché sur **très grand écran (≥ 1320 px)**, décision d'Eddy du 30/11 (« variante D ») : 3 colonnes ;
  le **chat** s'affiche en grand au centre sous « Ça retombe » (déplacé par
  `majOngletFil`, `LARGE`) ; colonne de droite **« À la une »** (6 articles du `bandeau`, cliquables) ;
  les 2 emplacements « PUB FICTIVE · BÊTA » ont été **retirés le 5/12** (décision d'Eddy, avant la v1) ; bandeau FLASH aligné sur le contenu (≥ 1040 px).
  En dessous de 1320 px : chat par le bouton « Chat » de la barre de navigation.
- Autres écrans sur **très grand écran (≥ 1320 px)**, décision d'Eddy du 30/11 : **colonne de droite commune**
  (`#cote-g`, `body.avec-cote`, liste `ECRANS_COTE` : recherche, fiche titre, portefeuille, classement, joueur ;
  **pas** Mon compte, ordre, règles, admin) = chat en direct (le même `#m-chat`, déplacé par `cibleChat`)
  (fausse pub Le Progrès retirée le 5/12). Mises en page sur deux colonnes : **fiche titre** (courbe et
  jauges à gauche ; position, « Pourquoi ça monte » à droite) ; **portefeuille** (positions à gauche ;
  « L'actu de tes mots » = dernier article de chaque mot détenu, `majActuPorte`) ; **classement** (liste à
  gauche, fiche du joueur choisi à droite sans changer de page, `majLigueLarge`).
- Fiche titre : nom trop long → **défile doucement** d'un bout à l'autre au lieu d'être coupé (`defilerNom`, styles `.t-defil`, 2/12 ; perdus par erreur avec les vidéos puis remis le même jour) ; cours, variation, courbe 24 h / 48 h / 1 S / 1 M / 3 M / 1 AN, cases Presse / Joueurs
  (effet en direct) / Détenteurs, « Comment est calculé ce cours ? », « Dans la presse » (articles
  cliquables vers la source).
- **Achats programmés** (2/12, décision d'Eddy après maquette) : écran d'achat (Acheter) → « ⏱ Programmer cet achat : à un cours ou à une date » sous le bouton de confirmation (`#o-prog`, 2/12 : déplacé de la fiche titre à la demande d'Eddy ; reprend le montant saisi ; `programmerAchat`, volet) :
  **🎯 À un cours** (« descend sous » / « dépasse », cours libre ou −10/−5/+5/+10 %) ou **🕐 À un moment** (raccourcis Ce soir 18 h,
  Demain 8 h, Samedi 12 h, Lundi 8 h, ou « 📅 Choisir… » date et heure libres) ; montant 100–2 000 ; **points réservés** dès la programmation
  (disponible = solde − réservé, `moi.reserve` ; la valeur totale les compte toujours) ; 7 jours au plus, jamais après la fin du mois ;
  20 en attente au plus. Exécuté à la première mise à jour où la condition est remplie (prix d'achat du joueur, `prix_achat`), au cours
  du moment ; notification « ⏱ Achat programmé fait / non passé / expiré » (`alertes.py`). Portefeuille → « ⏱ ACHATS PROGRAMMÉS »
  (`vAchatsProg`, bouton Annuler) et « Disponible : X · Réservé : Y ». Expliqué dans les règles (« En pratique »).
- **Retour au Portefeuille après un ordre** (11/12, remarque d'Eddy : « excessivement énervant » de retomber sur le Marché) : un ordre lancé depuis le Portefeuille (Vendre, Renforcer) garde l'onglet Portefeuille allumé sur les écrans d'ordre et de confirmation, et le bouton de la confirmation devient « Retour au portefeuille » (`ordreOrigine`, `#c-retour`, dans `afficher`) ; depuis une fiche ou le Marché : « Retour au marché », comme avant.
- Ordres : achat et vente sur un même écran (champ libre + montants rapides), revente automatique
  (seuil haut/bas, au choix **en %** de l'investi, **au cours du mot** ou **en valeur de la position en pts** — décision d'Eddy du 30/11 ; ou **📅 à une date** — 2/12, décision d'Eddy : raccourcis Ce soir 18 h / Demain 8 h / Samedi 12 h / Lundi 8 h ou date et heure libres, avant la fin du mois, notification « ⏱ Revente programmée faite » ; le Portefeuille affiche « ⏱ revente <date> »), portefeuille dépliable par achat.
- **Barre du bas** (1/12, décision d'Eddy : toujours visible une fois connecté, écrans d'ordre et de confirmation compris) :
  Marché, Classement, Portefeuille, La Revue (bouton rond noir), Chat, Mon compte (`ECRANS_NAV`).
- Social : fil des ordres allégé avec réactions ; **chat = bouton « Chat » de la barre du bas** (pastille rouge des
  messages non lus, écran `#e-chat`, le même `#m-chat` déplacé par `cibleChat`) — décision d'Eddy du 30/11 (« solution 1 »),
  l'onglet Chat à côté du fil des ordres est supprimé ; bouton masqué ≥ 1320 px (chat déjà visible) ; **messages horodatés** dans le chat
  général et les chats de ligue (5/12, demande d'Eddy, `heureMsg` : « 14:32 », « hier 14:32 », « mer. 3 déc. 14:32 ») ; chat général (500 caractères,
  1 message / 5 s, gros mots masqués, signalement → masqué au 3e, admin supprime tout).
- Engagement : **gong** à chaque mise à jour (écran de résultat si quelque chose a changé), série de
  jours, badges, notifications téléphone (revente auto faite, mot détenu à ±10 % en 1 h, mots en
  attente pour l'admin), partage.
- **Rang affiché partout = celui du mois** (11/12, remarque de Kivox : « 12e / 14 » dans Mon compte, « 10e / 12 » au Classement) : Mon compte et la fiche d'un joueur lisaient l'ancien classement à la valeur totale (tous les inscrits) ; ils lisent maintenant le classement de la saison (`saisonRang`, `saisonRang.liste`, joueurs avec au moins 1 ordre dans le mois) — Mon compte : « 10e / 12 · classement du mois » ou « — · pas encore classé ce mois » ; fiche : « 10e du mois » ; règles en bref : « sur le % de gain du mois » ; même bloc : l'ancien « bonus joueurs plafonné à +30 % » corrigé en « effet plafonné à ±10 % » (§ 4.2).
- Compte : pseudo, photo (10/12 : l'envoi avec `upsert: true` était refusé — « new row violates row-level security policy » — car il exige un droit de lecture sur `storage.objects` que `compte.sql` ne donne pas ; envoi sans `upsert`, le nom du fichier étant toujours neuf ; message d'erreur en français), portefeuille masqué (option premium offerte en bêta), remarques à l'admin,
  suppression du compte.
- Admin (Eddy, `jouer.html#admin`, lien aussi dans Mon compte) — **en onglets depuis le 10/12** (décision d'Eddy, « option D » : la liste des mots ajoutés faisait un écran trop long) : barre de bulles collée en haut (`#ad-ong`, `ongletAdmin`, onglet retenu pour la visite `strillo-adt`, « Mots » par défaut) — 🩺 Santé (santé de la collecte, vitesse chez les joueurs) · 🔤 Mots (en attente avec pastille du nombre, ajoutés automatiquement, synonymes, retirer un mot) · 👥 Joueurs (tableau de bord, liste) · 💬 Messages (messages des joueurs avec pastille des non lus, modération) · 🏆 Ligues ; pastilles tenues à jour par `majPastillesAdmin`. Contenu : **santé de la collecte** (§ 2.4), file des mots en attente (Valider / Refuser ; 6/12, remarque d'Eddy « elle se recharge constamment » : l'écran Admin n'est plus redessiné à chaque mise à jour des cours, seulement à l'arrivée (`afficher.entree`, `vAdmin(force)`) ; une décision retire la carte sur place et baisse le compteur (`attenteFini`), la liste se complète quand elle est vide (`vAttente`) ; 8/12 : la page demande 5 mots à la fois, puis 2 si la base dépasse le délai — 15 d'un coup donnaient « canceling statement due to statement timeout »),
  sous chaque mot en attente, **6 titres Google Actualités** (titre, site, date) affichés dans la bulle (demande d'Eddy du
  1/12 : pas de nouvel onglet) — `decouverte.py google_attente site/google-attente.json` à chaque passage de collecte :
  lu par les machines GitHub, 25 nouveaux mots au plus par passage, chaque mot cherché une seule fois (cache = le fichier
  publié la fois d'avant), aucune requête sur la base au-delà de la liste des mots en attente,
  **mots ajoutés automatiquement** (7 jours, Retirer), **« Retirer un mot »** (3/12, n'importe quel mot coté : on le cherche,
  on voit ses détenteurs, puis « Retirer » ou « Retirer + liste noire », confirmation en 2 appuis ; détenteurs revendus au cours,
  prévenus par bandeau et notification « ℹ️ X retiré du jeu » envoyée par `alertes.py` qui passe le type à `retire_envoye` ; règle
  ajoutée dans l'écran des règles ; **7/12, demande d'Eddy : aussi depuis la fiche titre** — cadre pointillé rouge « ADMIN · VISIBLE PAR TOI SEUL » sous la fiche (`#t-admin`, admin seulement), bouton « 🗑️ Retirer ce mot du jeu… » → même panneau (aperçu des détenteurs, Retirer / Retirer + liste noire, confirmation en 2 appuis ; `panneauRetrait`, partagé avec l'Admin), retour au Marché après le retrait),
  tableau de bord (cohortes J1/J7/J30 via `tableau_bord`), **liste des joueurs** (e-mail, inscription, dernière
  visite, jours, ordres, valeur, notifications ; `admin_joueurs`), **remarques des joueurs** (`admin_remarques`),
  **ligues** (5/12, demande d'Eddy, `admin_ligues`, `vAdminLigues`) : en cours / à venir / terminées, joueurs dans une ligue, ordres,
  bonus et messages des 7 jours, durées choisies, bonus joués, liste (organisateur, durée, thème, état, membres et actifs, ordres, bonus,
  messages, dernière activité) ; jamais le texte des chats de ligue,
  **messages des joueurs** (10/12, `support.sql`, remplace « Remarques des joueurs ») : une ligne par joueur (photo, dernier message, pastille rouge des non lus, fils non lus d'abord, `vAdminMessages`) ; toucher → volet du fil (`ouvrirFilAdmin`, bulles `bullesSupport`) avec réponse ; le joueur reçoit la notification « 💬 Réponse de l'équipe STRILLO » (`alertes.py`, type `support` puis `support_envoye`, ouvre Mon compte), un bandeau à l'ouverture suivante et un point rouge sur Mon compte (`majPointCompte`) ; côté joueur, Mon compte → « 💬 ÉCRIRE À L'ÉQUIPE STRILLO » montre le fil au-dessus du formulaire (`chargerFilJoueur`) ; chaque nouveau message d'un joueur → notification « 💬 Message d'un joueur » aux admins (`messages_a_signaler`),
  **modération du chat** (messages signalés ou masqués : Rétablir / Supprimer ; `admin_moderation`,
  `admin_retablir_message`).
- **Arrivées prévenues à l'admin** (7/12, demande d'Eddy, `visiteurs.sql`) : la présentation (`montrerAccueil`, `accMaj`) ouverte sans compte note le téléphone (`noterVisite`, écran atteint) ; l'inscription relie ce téléphone au compte (`noter_inscription`). `alertes.py` (`arrivees`, à chaque passage, donc 15 min de délai au plus) envoie aux admins « 👀 Présentation ouverte » (5 min après l'ouverture, écran atteint sur 5, regroupé s'il y en a plusieurs ; rien si le visiteur s'est déjà inscrit) et « 🎉 Nouveau joueur : pseudo » (inscrit N min après la présentation, ou sans passer par elle).
- **Mot validé → message aux joueurs** qui l'avaient fait entrer ou cherché (7 jours avant la validation) :
  notification téléphone par `alertes.py` (`mots_valides_a_annoncer`, `notifications.type = 'valide'`) et
  bandeau dans le jeu à la prochaine ouverture (`mes_annonces`, `notifications.vu`).
- **Partage sur les réseaux** (5/12, décision d'Eddy : « X très adapté au jeu ») : un seul volet `partager(texte, lien, titre)` pour
  « Partager mon coup », la revue, le bilan de saison, « Inviter des amis » et l'invitation de ligue (bouton « Autres réseaux ») :
  X (en tête), WhatsApp, Facebook, Bluesky, Threads, LinkedIn par leurs liens de partage publics (le joueur valide dans l'appli du
  réseau), Copier, « Autres applis » (partage du téléphone) ; X / Bluesky / Threads reçoivent la 1re ligne (≤ 250 caractères) + lien ;
  textes avec #STRILLO ; mesure `noter('partage_reseau', réseau)`.
  **Bouton Instagram = image de story** (13/12, question d'Eddy « pourquoi pas sur Insta ? », choix « A » : Instagram n'a pas de lien de
  partage et n'accepte ni texte ni lien) : bouton « Instagram » dans le volet (`data-rs-insta`) → image verticale 1080 × 1920 dessinée
  dans la page (`imageStory` : logo, étiquette, texte, grand chiffre, courbe 24 h du mot sans chiffres, baseline, strillo.fr), préparée
  dès l'ouverture du volet, envoyée par le partage du téléphone (le joueur choisit Instagram, TikTok, Snapchat…) ; si le téléphone ne
  sait pas partager un fichier : image affichée à enregistrer (`montrerStory`). Modèle propre pour « Partager mon coup » (achat : cours
  d'achat et courbe ; vente : % et prix) et le bilan de saison (rang, % du mois) ; ailleurs, la 1re ligne du texte.
- **Fenêtre Instagram** (13/12, demande d'Eddy) : compte du jeu **@strillo_fr** (https://www.instagram.com/strillo_fr/). À l'ouverture, 5 s après le chargement, fenêtre « STRILLO est sur Instagram » (`proposerInsta`, `.insta-p`) : bouton « Suivre @strillo_fr » (ouvre Instagram, mesure `partage_reseau` / `insta_suivre`) et « Plus tard » (revient dans 3 jours) ; **une seule fois par téléphone** (`strillo-insta` = `fait`) ; jamais pendant le premier pas (aucun ordre), ni par-dessus le bilan de saison, la présentation ou un volet, ni pour le robot du matin ; effacée par « Revivre le parcours ». Lien permanent dans Mon compte « 📷 Suis-nous sur Instagram » (`#k-insta`).
- **Visites par source** (13/12, demande d'Eddy, début des publications Instagram) : `page/visite.js`, chargé par `jouer.html`, `geokiosk.html` et `index.html`, note chaque arrivée **une fois par session du navigateur** (`strillo-arrivee`) avec sa source : `?src=` dans le lien d'abord (lien de la bio Instagram : **strillo.fr/jouer.html?src=insta** ; `?ligue=` / `?geo=` = `invitation`), sinon navigateur intégré d'une appli (Instagram, Facebook, TikTok, LinkedIn, Snapchat), sinon le site d'où vient le clic (X, Bluesky, Threads, WhatsApp, Google, Bing, autres moteurs, `autre`), sinon `appli` (icône installée) ou `direct` ; robots jamais comptés. Les liens partagés depuis le jeu (`partager`) portent `?src=x|whatsapp|facebook|bluesky|threads|linkedin`, et `partage` pour Copier / Autres applis. Admin → onglet **📈 Visites** (`vAdminVisites`, Aujourd'hui / 7 / 30 jours) : arrivées (clics), téléphones différents, jamais venus avant, ligne Instagram (clics, téléphones, inscrits), barres par source, inscriptions selon la 1re visite, barres par jour avec la part Instagram.
- **Continuer avec Google** (13/12, demande d'Eddy) : bouton officiel de Google (Google Identity Services, rendu avec `color-scheme:light` sur `#g-btn` sinon un cadre blanc entoure le bouton sur le fond sombre ; script `accounts.google.com/gsi/client` chargé seulement sur l'écran de connexion, `brancherGoogle` appelé par `modeAuth`) en tête du formulaire (`#g-zone`, `#g-btn`, « ou avec ton e-mail »), plus la proposition « Continuer en tant que… » de Google (`prompt`, seulement quand la présentation est fermée ; jamais pour le robot du matin) ; la fenêtre de Google affiche **strillo.fr**, pas l'adresse de la base (l'ancienne voie par redirection Supabase l'aurait affichée ; option payante écartée). Le jeton est donné à Supabase par `signInWithIdToken` avec un nonce (`empreinte`). Nouveau compte (créé il y a moins de 3 min) : `noter_inscription`, puis écran plein **« Bienvenue ! Choisis ton pseudo »** (`#gpseudo`, prérempli avec le prénom Google, `maj_profil`) qui revient tant qu'il n'est pas validé (`strillo-gpseudo`) — sans lui le pseudo serait le début de l'adresse Gmail. Réglages : projet Google Cloud **STRILLO** (compte Gmail d'Eddy propriétaire ; **contact@strillo.fr**, compte Google créé le 13/12 sur l'adresse existante, éditeur du projet et adresse affichée aux joueurs), écran de consentement « STRILLO », externe, **en production** (ni logo ni vérification : seulement nom, e-mail, profil), domaine autorisé strillo.fr, liens accueil / confidentialité / conditions ; client OAuth web `706265875353-d5gm9neiv89fejof5f13mdl8nup923b4.apps.googleusercontent.com` (public, `GOOGLE_ID`), origines `https://strillo.fr` et `https://www.strillo.fr`, retour `…supabase.co/auth/v1/callback` ; Supabase → Auth → Providers → Google activé, code secret collé par Eddy (jamais vu par Claude). Google ajouté aux prestataires de `legal.html#confidentialite`.
- **Pages légales** (5/12, demande d'Eddy, éditeur **EMERIS**, SARL au capital de 1 000 €, 216 rue de Saint-Cyr 69009 Lyon, RCS Lyon
  933 597 692, directeur de la publication Edouard Tworski) : `page/legal.html` (publiée avec la page, strillo.fr/legal.html) en 3 parties
  `#mentions` (éditeur, hébergeurs GitHub / Supabase — données en Irlande, eu-west-1 — / OVH, contenus des médias et retrait sur demande),
  `#confidentialite` (données, finalités, sous-traitants Supabase, GitHub, Brevo, Google Fonts, jsDelivr, YouTube ; suppression du
  compte ; sauvegardes 30 jours ; mémoire du téléphone sans pistage ; droits, CNIL), `#conditions` (jeu gratuit, strilli sans valeur,
  aucun lot, 15 ans et plus, règles de conduite, mots interdits et retirés, droit français). Liens : sous le formulaire de connexion
  (« En jouant, tu acceptes… », `.legal-lien`) et en bas de Mon compte. À tenir à jour si les données, les sous-traitants ou les règles
  changent ; à faire relire par un avocat avant toute option payante.
- **Volets du bas** (`.feuille-v .f`, 9/12, cas d'Eddy sur iPhone : le volet « Nouvelle ligue », plus haut que l'écran, ne se faisait pas remonter, haut invisible) : hauteur limitée à l'écran visible (`100dvh` moins la barre du haut) et défilement à l'intérieur du volet, dans `jouer.html` et `geokiosk.html`.
- **Bandeau défilant** : vitesse fixe ~80 pixels par seconde (`ajusterBande`, mesurée à chaque changement d'écran ; 10/12, cas « plus rapide sur iPhone » : l'appel était resté dans un commentaire, la vitesse restait celle par défaut, 70 s pour tout le bandeau, quand il était caché au premier chargement).
- Aperçu de lien (WhatsApp…) : balises `og:` dans `jouer.html` (titre, baseline, logo `icone-512.png`).
- Appli installable : `manifest.webmanifest`, icônes, `sw.js` (notifications, clic → bonne page).
- **Mise à jour sans fermer l'appli** (5/12, demande d'Eddy) : à la publication, `collecte.yml` écrit `site/version.txt` (empreinte de
  `page/*.html` et `page/*.js`, change seulement quand la page change) et remplace `__VERSION__` dans `site/jouer.html` ;
  `verifierVersion` : au retour sur l'appli après > 1 min → rechargement tout seul (sauf radio en cours) ; pendant le jeu, contrôle
  toutes les 2 min → bandeau « ✨ Nouvelle version du jeu · Mettre à jour » (`.maj-v`, ✕ = plus tard).
- **Carte « 🔔 Ne rate rien de ton jeu »** (5/12, demande d'Eddy : plus aucun abonnement aux notifications après le passage à
  strillo.fr, 0 sur 10 joueurs) : en haut du Marché (`#m-notif`, `majCarteNotif`, appelée par `majCarteLigues`) tant que ce téléphone
  n'est pas abonné ; bouton « Activer les notifications » (`activerNotifs`) et « Plus tard » (3 jours, `strillo-notif-plus-tard`) ;
  sur iPhone hors icône : explication pour installer l'appli d'abord ; rien si la permission est refusée ou pendant le « premier pas ».
  Un téléphone déjà abonné est redit au serveur une fois par visite (`abonner_push`, sans rien afficher).
- Mesures : `noter(type, titre)` (ouverture, fiche, notif `?src=notif`, partage, recherche). **10/12** : la table `evenements` était vide depuis le début — la bibliothèque Supabase n'envoie un appel que si on attend sa réponse, et les appels `noter` n'étaient jamais attendus ; chaque appel finit maintenant par `.then(() => {}, () => {})`. **Temps passé** : `temps.sql`, `envoyerTemps` (voir § 3.3, n° 49). Même cause pour la « Vitesse chez les joueurs » (et `mesurer` avait en plus sa ligne `net` dans un commentaire : réparé le 10/12) et les fiches / notifications du tableau de bord Admin, vides jusque-là.
- **Rapidité et fiabilité** (5/12, demande d'Eddy : « la fluidité et la rapidité, comme tous les jeux » ; tout fait le même jour) :
  1. **copie de l'appli dans le téléphone** (`sw.js`, événement `fetch`) : `jouer.html` servi depuis la copie (cache `strillo-page`,
     une seule copie quels que soient `?…` et `#…`) puis mis à jour en arrière-plan ; icônes, `config.js`, bibliothèque Supabase et
     polices gardées (`strillo-lib-1`) ; tout le reste (cours, base, revue…) passe par le réseau. La page vérifie `version.txt`
     1,5 s après l'ouverture et `rechargerNeuf()` remplace la copie avant de recharger ;
  2. **photo du jeu** (`sauverInstantane` après chaque chargement réussi, `restaurerInstantane` à l'ouverture, clé
     `strillo-photo-<id>`, 3 jours au plus, effacée à la déconnexion) : cours, portefeuille, ordres, classement, reventes auto, suivis,
     achats programmés, ligues, `grands` → Marché et Portefeuille affichés tout de suite, puis mis à jour ;
  3. **ordre immédiat** : l'écran de confirmation s'affiche dès l'appui (cours affiché, « ⏳ enregistrement… », Partager grisé) puis
     les chiffres exacts arrivent ; en cas de refus, retour à l'écran d'ordre avec le message (`lireAussi` lit « Aussi dans mes
     ligues » avant de quitter l'écran) ;
  4. **fiches préchargées** (`precharger`) : courbe d'un an et articles des 4 premiers mots affichés au Marché + 2 premières positions,
     6 au plus, l'un après l'autre, pas en mode économie de données ; courbes et articles (`pqCache`) gardés jusqu'à la mise à jour
     des cours suivante (avant : courbes oubliées à chaque rechargement, toutes les 2 min) ; une même courbe n'est jamais demandée deux
     fois en même temps ;
  5. **démarrage** : connexions préparées (`preconnect` base, jsdelivr, polices), polices chargées sans bloquer l'affichage ;
  6. **robustesse** (`fetchSur`, client Supabase) : les **lectures** (GET et RPC de lecture `LECTURES`) sont réessayées 2 fois
     (0,7 s puis 2 s) ; jamais un ordre ; bandeau rouge « 📡 Pas de connexion · l'appli réessaie toute seule » (`.hors`), rechargement
     au retour du réseau ;
  7. **vitesse mesurée chez les joueurs** (`mesurer` → `evenements` : `perf_ouv` photo / réseau, `perf_maj`, `perf_courbe` ; titre
     `ms|détail|réseau`) → Admin « VITESSE CHEZ LES JOUEURS · 7 JOURS » (`admin_perf`, `vAdminPerf` : médiane, 9 fois sur 10, 24 h). **11/12** (remarque d'Eddy : « pas clair ») : une carte par mesure au lieu du tableau, tout en secondes, « En général » (médiane) et « Dans les mauvais cas » (9 fois sur 10) en couleur, phrase de bilan en tête, connexions en clair (4G, 3G, inconnue). **11/12 au soir** (question d'Eddy : « 6 secondes sur une première visite ? ») : « Ouverture sans copie » comptait depuis le chargement de la page, donc aussi le temps passé à taper son mot de passe quand on se connecte pendant la visite ; ces cas sont maintenant mesurés depuis la connexion (`debutSession`, détail `connexion`, carte « 🔑 Juste après la connexion »). Poids d'une première ouverture mesuré le même soir : page 121 Ko, cours 107 Ko (≈ 0,3 s chacun en fibre) — rien de lourd.

---

## 6. Veille RSS — alimente les cours depuis le 30/11/2026 (avec GDELT)

- **Décision d'Eddy du 30/11** : RSS + GDELT, rythme des cours inchangé (15 min). `presse.py` télécharge les
  fichiers `rss-AAAA-MM-JJ.tsv.gz` des jours concernés et ajoute chaque article RSS au quart d'heure qui contient
  son heure de relevé (`vu`), **seulement pour les quarts d'heure déjà publiés par GDELT** (ou marqués vides).
  Site = domaine de l'adresse (comme GDELT). **Doublons** : un même couple (titre normalisé, site) n'est compté
  qu'une fois sur 48 h, quelle que soit la source. **Carnet des doublons** (7/12, demande d'Eddy, après un délai dépassé de cette lecture à 17 h 45) : `presse.py` garde les couples (titre normalisé, site, quart d'heure) des 48 h dans `carnet-48h.tsv.gz` (release `donnees`, ligne `#jusqu` = dernier quart d'heure couvert) ; la base n'est relue que pour les quarts d'heure que le carnet n'a pas (passage interrompu), en entier s'il manque ou date de plus de 48 h, et une fois par nuit (3 h-6 h UTC, après l'injection de nuit) ; lots en retard retirés du carnet avant d'être renvoyés. Les reprises d'une dépêche
  par des sites différents comptent toujours (décision « dépêches reprises : inchangées »).
- **Secours sans GDELT** (4/12, décision d'Eddy : « continuer avec la RSS seule ») : si GDELT n'a rien publié depuis plus
  d'une heure (`age_gdelt`, dernier lot plein de `lots.csv`), `presse.py` envoie les quarts d'heure terminés depuis 20 min avec
  la seule veille RSS (96 au plus par passage) ; ils sont notés dans la ligne `sante` GDELT (`secours`). Quand GDELT les publie,
  ils repartent comme des lots en retard (titres du quart d'heure effacés puis renvoyés GDELT + RSS, doublons retirés, tous les
  mots recalculés) et sont notés `fusionnes`. `gdelt_age_min` dans la ligne de santé ; `sante.py` alerte (« GDELT ne publie
  plus… ») au-delà d'une heure. Avant, les cours se figeaient pendant une panne de GDELT (cas du 29-30/11).
- **Heure retenue d'un article RSS** (`moment_rss`) : heure de relevé, sauf s'il a été relevé plus de 30 min après sa
  publication (nouveau média, redémarrage de la veille, flux qui rattrape) → heure de publication. Évite les faux
  pics du « déversement » (incident du 30/11 : 1 500 articles d'un coup à l'ajout de 31 médias). Ces articles d'un
  quart d'heure déjà passé sont injectés **chaque nuit vers 02 h UTC** par `injecter_histo.py` (étape de
  `collecte.yml`), qui replace aussi ceux déjà rangés au mauvais quart d'heure, puis fait tout recalculer.
  `injecter_histo.py` est **rejouable** : il supprime d'abord les doublons exacts (même quart d'heure, titre
  normalisé, site — un 2e passage du 30/11 avait ré-ajouté ~19 000 anciens articles dont l'adresse avait été
  effacée après 7 jours) et n'ajoute jamais un article déjà présent sous cette forme.

- `rss.yml` tourne ~340 min puis se relance lui-même ; `collecte.yml` le relance s'il est arrêté.
- `scripts/rss.py` relève les flux toutes les 5 min (plusieurs adresses par média, la première qui
  répond est gardée ; cookies acceptés), dédoublonne par adresse ou titre normalisé, dépose le fichier
  du jour toutes les 15 min dans la release `rss`.
- **97 médias** à 22 h le 30/11 : nationaux, **presse régionale** (Nice-Matin, L'Est Républicain, DNA, Midi Libre,
  ici, Lyon Capitale, actu.fr, Charente Libre, La Montagne, La Nouvelle République, Corse-Matin, Var-Matin, Courrier
  picard, Paris-Normandie, L'Union…), **culture/people** (Télérama, Paris Match, AlloCiné, Les Inrocks, Première, Gala,
  Voici), **éco/sport/tech/politique** (La Tribune, Capital, BFM Business, Foot Mercato, So Foot, Eurosport, Le Monde
  Informatique, Korben, L'Usine Digitale, Public Sénat, LCP) et **tech/sciences** (01net, Futura, Next, The Conversation…).
  3e vague (30/11, 22 h 50) → **118 médias** : TF1 Info, L'Humanité, L'Opinion, France Culture, Le Monde diplomatique ;
  outre-mer (La 1ère, Clicanoo, France-Antilles, Outremers360) ; Jeuxvideo.com, Gamekult, Caradisiac, Auto Plus,
  60 Millions de consommateurs, Que Choisir ; Reporterre, Vert, Novethic ; Elle, Marie Claire, Madame Figaro.
  4e ajout (30/11, 23 h, comparaison avec le classement d'audience ACPM de septembre 2026) → **124 médias** : magazines
  grand public Femme Actuelle, Ça m'intéresse, GEO, Science & Vie, L'Internaute, Journal des Femmes. Proposés mais **non
  retenus par Eddy** : CNews (seul site d'info générale du top non suivi), presse télé/people (Télé-Loisirs, Closer…),
  L'argus, Autonews, L'Alsace, Vosges Matin. Écartés d'office : recettes, santé (Doctissimo), petites annonces.
  Pas de presse francophone hors France (choix d'Eddy du 30/11).
- En-têtes de navigateur (certains médias refusent les robots déclarés). Les médias qui bloquent les machines
  GitHub (Les Échos, Le Point, RTL, La Voix du Nord, Le Télégramme, La Provence ; Sud Ouest en secours) passent par
  la **recherche Google Actualités** (`gn:domaine` dans `FLUX`, articles du site des 2 dernières heures, « - Média »
  final retiré) ; `presse.py` rattache ces articles à leur vrai site (`DOMAINES_GN`).
  **Secours Bing Actualités** (4/12, décision d'Eddy : moins dépendre d'un seul fournisseur) : pour chaque média `gn:`, si
  Google ne répond plus, `relever_media` essaie `bn:domaine` (`BN`, recherche par site triée par date ; le lien Bing contient la
  vraie adresse de l'article, extraite par `vraie_adresse`, donc le site est retrouvé normalement). Testé le 4/12 depuis GitHub :
  6 médias sur 7 (pas RTL) ; articles Bing en retard de quelques heures (rangés à leur heure de publication, `moment_rss`).
  La ligne `sante` RSS porte `secours` (médias passés sur Bing) ; `sante.py` alerte si un média y reste plus d'une heure.
  Adresses directes retestées le 4/12 : toujours refusées (403/404) depuis GitHub.
  Bing **en plus** de Google (question d'Eddy du 4/12) : mesuré par `etude_bing.py` — sur 326 articles Bing, presque tous déjà
  donnés par Google (Google sur 2 h ne sature pas, 100 résultats au plus) ; le reste = articles anciens (jusqu'à 2018 pour
  Paris-Normandie) ou pages de rubrique → Bing gardé en secours seulement, et ses articles de plus de 48 h écartés.
  **Bluesky en plus de Google** (4/12, décision d'Eddy après `etude_sources.py`) : `BSKY` (comptes officiels de Le Point, Sud Ouest,
  La Voix du Nord, La Montagne, La Nouvelle République, Corse-Matin, Le Berry, L'Yonne, Le Populaire — chacun publie chaque article
  avec son lien), lus à chaque relevé par `relever_bsky` (API publique sans compte, 50 derniers messages, partages exclus, 3 dernières heures —
  la veille ne recharge que le fichier du jour) ; liens courts (`l.lepoint.fr`, `sur.corsematin.com`) rattachés au site du média par
  `domaine()` de `presse.py` (`DOMAINES_GN`). Mesuré le 4/12 après la mise en route : presque tous ses articles étaient déjà
  donnés par Google dans la journée (2 nouveaux en 30 min) → surtout une **roue de secours** si Google se tait pour ces médias :
  titre et adresse de la carte de lien, « - Média » final retiré. Doublons : adresse, titre normalisé, et **début de titre**
  (60 premiers caractères, clé `debut:`) pour les titres presque identiques. Pannes Bluesky dans `bluesky_ko` (ligne `sante` RSS),
  sans compter comme média en panne. Mastodon (comptes abandonnés) et Common Crawl News (2 h 30 à 10 h de retard, aucun de nos
  médias dans un fichier de 40 000 pages) écartés ; offres gratuites des agrégateurs (NewsData.io 2 000 articles/jour avec 12 h
  de retard, GNews, NewsAPI.org, Webz.io…) trop limitées ou en retard pour le direct.
- Konbini : bloque les machines (403), non ajouté.
- **01net** (14/12) : son flux refuse les machines GitHub (403) depuis le 13/12 → `gn:01net.com` en 2e adresse (Google Actualités, Bing en secours), l'adresse directe reste en premier au cas où elle revienne.
- **Historique RSS** (`histo.yml`, lancé à la main, groupe de concurrence `collecte`) : `scripts/histo_rss.py
  extraire DEBUT FIN` relit les **plans de site** de Le Monde, Le Figaro, franceinfo, La Croix, La Dépêche, BFMTV,
  01net (≈ 1 300 articles/jour ; titre = `news:title` ou reconstruit depuis l'adresse) → `rss-histo-*.tsv.gz`
  (release `rss`) ; `scripts/injecter_histo.py` les injecte, avec les articles de la veille RSS relevés avant la
  bascule, dans les quarts d'heure passés (adresse déjà connue de GDELT ou de Supabase = ignorée ; volume du
  quart d'heure augmenté), puis marque tous les mots `a_recalculer`. 20 Minutes, Le Parisien, Ouest-France,
  L'Équipe, France 24, RFI : plans de site inaccessibles ou sans novembre. Ajoutés le 30/11 au soir : Charente Libre,
  La République des Pyrénées, Gala, Télérama, Corse-Matin, La Tribune, La Nouvelle République, Paris Match (modèles
  `{j}` jour, `{m}` mois, `{sem}` / `{isosem}` semaine, `{a}` année ; `HISTO_MEDIAS=m1,m2` limite à quelques médias).
  Sans plan de site lisible : La Montagne, Var-Matin, Le Berry, L'Yonne, Le Populaire, AlloCiné, Korben, LCP ; bloqués (403) :
  Courrier picard, Paris-Normandie, L'Union, Le Maine libre, Presse Océan, Première, Eurosport. Étude : `histo_rss.py etude`,
  `scripts/etude_sitemaps.py dom1 dom2…`.
- Outils : `scripts/test_flux.py flux_candidats.txt` (une ligne « Média | adresse » ; `UA_NAVIGATEUR=1` pour les
  en-têtes de navigateur) ; `diag.yml` (lancé à la main) teste tous les flux de `rss.py` depuis une machine GitHub.
- Étude ponctuelle (1/12) : `etude-etrangers.yml` / `scripts/etude_etrangers.py` — mots actifs dont la presse française pèse
  peu sur un an (part des mentions venant de sites gardés vs écartés par `sources.py`) ; rapport dans le journal, ne modifie rien.
  Résultat du 1/12 : 310 mots à < 25 % de presse française ; décision d'Eddy : les **120** à moins de 20 articles français
  en un an (+ N É, mot coupé) passés en `refuse` (aucun détenteur). Le jeu compte ~1 970 mots actifs.
- **Flash audio (essai, 1/12)** : `audio.yml` (lancé à la main) / `scripts/flash_audio.py` : texte de la dernière revue (titres +
  « selon tel journal »), lu par **Piper** (voix libres françaises siwis, upmc, tom, gratuites, sur la machine GitHub) →
  MP3 dans la release `audio` (titres coupés « … » lus en dernier ; ffmpeg installé par apt). Rien dans le jeu pour l'instant (décision d'Eddy attendue).
- Étude ponctuelle (1/12) : `etude-radio.yml` / `scripts/etude_radio.py` — journaux radio publiés en podcast (annuaire Apple
  Podcasts France) : heure de mise en ligne, durée, hébergeur ; entrées `recherches` (séparées par ;), `auteur` (filtre) et `flux` (flux à vérifier directement) ;
  rapport dans le journal, ne modifie rien.
- Étude ponctuelle (4/12, demande d'Eddy) : `etude-sources.yml` / `scripts/etude_sources.py` — autres sources possibles pour les médias lus via Google : comptes Bluesky (publications avec lien en 24 h), Mastodon, Common Crawl News (retard, part de nos médias) ; ne modifie rien.
- Étude ponctuelle (4/12) : `etude-bing.yml` / `scripts/etude_bing.py` — pour chaque média lu via Google, titres Bing absents des titres Google des 24 h ; ne modifie rien.
- Étude ponctuelle (4/12, cas TÉLÉTHON : courbe « 1 AN » commençant au 30 octobre) : `etude-courbe.yml` / `scripts/etude_courbe.py` — lignes de courbes d'un mot, et nombre de mots actifs sans historique avant octobre 2026 ; ne modifie rien.
- Étude ponctuelle (4/12, cas HANDBALL : « canceling statement due to statement timeout » en cotant) : `etude-coter.yml` / `scripts/etude_coter.py` — temps des lectures faites par `coter` (compte des articles, `analyser_mot`, taille de `presse`) ; ne modifie rien.
- Étude ponctuelle (10/12, question d'Eddy) : `etude-usage.yml` / `scripts/etude_usage.py` — connexions par jour et par joueur sur N jours (ouvertures de l'appli = `evenements` `ouverture`, jours venus = `presences`, et joueurs venus par jour) ; pseudos abrégés ; ne modifie rien. Résultat du 10/12 (14 jours) : 14 inscrits, 5 à 8 joueurs par jour depuis le 1/12 ; ouvertures pas encore mesurées (voir « Mesures », § 5).
- Étude ponctuelle (3/12) : `etude-saison.yml` / `scripts/etude_saison.py` — vérifie le classement de la saison en cours (`_calcul_saison`) : valeur, départ retenu, % de gain, 1re valeur horaire du mois, jours joués, ordres du mois, rang au général ; pseudos abrégés (journal public) ; ne modifie rien.
- Étude ponctuelle (8/12, idée d'Eddy : GeoKiosk « histoire + géographie + actualité », choisir une époque même lointaine) :
  `etude-epoques.yml` / `scripts/etude_epoques.py` — `gdelt AAAA-MM` : titres français d'un mois passé (fichiers GDELT « translation »,
  8 quarts d'heure par jour, même repérage que `geokiosk.analyser`) ; `gallica DEBUT FIN` : unes de 5 quotidiens numérisés par la BnF
  (Gallica, `services/Issues` puis `f1.texteBrut`, 1,2 s entre deux lectures), phrases citant une seule ville (≥ 5 000 hab. en France
  et Belgique, ≥ 100 000 ailleurs, + anciens noms : Petrograd, Constantinople…) ; rapport dans le journal, fichier `etude_*.json` ;
  ne modifie rien. 1er essai : Gallica répond 403 aux machines GitHub (`services/Issues`) ; diagnostic de quelques adresses Gallica en tête du rapport, en-têtes de navigateur. Gallica est derrière Cloudflare, qui refuse toutes ses adresses (API comprises) aux machines GitHub : accès à demander à la BnF. **Résultats du 8/12** : GDELT **juin 2018 : aucun titre** (les fichiers de 2018 n'ont pas encore de `PAGE_TITLE`) ;
  **juin 2021 : ça marche** (40 603 articles français, 28 960 titres sur 8 quarts d'heure par jour, 321 villes citées, **94 manches jouables**
  en grande presse dont 53 en France ; mêmes défauts de repérage que la partie du jour : « variant Delta », Carrefour, Pas-de-Calais, Grand Paris) →
  « une année » possible à partir de ~2020-2021 (année exacte de départ des titres à vérifier). Pistes ajoutées le 8/12 au soir (demande d'Eddy : « explore les pistes ») : `plans DEBUT FIN` = plans de site des journaux
  (`SOURCES` de `histo_rss.py`) d'une semaine passée, titres réels ou reconstruits depuis l'adresse, 20 vrais titres relus sur la page de
  l'article (`titre_page`) ; `wiki AAAA-MM,…` = pages mensuelles de Wikipédia FR (« Juin 2018 », « Septembre 1914 ») : une ligne
  par événement, lieu unique repéré (villes GeoNames, ou index ancien pour avant 1950). **Résultats** : GDELT **juin 2020 : 148 manches** (titres présents dès 2020 ; 2019 non mesuré) ;
  **plans de site** : adresses d'articles disponibles au moins jusqu'en 2012 (Le Figaro ~400/jour, La Dépêche ~700, 20 Minutes ~200,
  BFMTV, La Croix, Paris Match ; Le Monde, Télérama, 01net en échec), mais le titre n'est le plus souvent que l'adresse (minuscules, sans
  accents) → titre réel relu sur la page de l'article : 19 sur 20 en 2018, 13 sur 20 en 2012 (à faire seulement pour les adresses qui citent
  une ville) ; **Wikipédia** (pages du mois) : 2 à 15 événements jouables par mois (1914, 1870, 1944, 2012, 2018), propres mais peu nombreux.
  Europresse (base payante, extraction interdite sans licence), Bpi (accès sur place) et RetroNews (filiale de la BnF, payante) : pas
  utilisables sans accord. **Essai Gallica depuis le navigateur du PC d'Eddy** (8/12, 18 h, accord d'Eddy ; Gallica répond normalement hors serveurs) : unes du
  Petit Parisien de septembre 1914, une sur trois, 2,5 s entre deux pages : 5 unes lues sur 10 (les autres refusées), ~890 phrases lisibles,
  ~85 citant une seule ville (Petrograd, Bruxelles, Lemberg, Rome, Anvers, Louvain…), soit ~17 par une ; lecture machine bruitée
  (« Les Tousses continuent d'avancer ») ; forme la plus jouable = le **titre suivi de la ligne de lieu et date** de la dépêche
  (« Un navire anglais coule des torpilleurs allemands — Petrograd, 6 septembre »). Usage régulier impossible sans accord de la BnF. Maquette du futur accueil GeoKiosk (Aujourd'hui /
  Une année / L'histoire) : https://claude.ai/artifact/MEpsz3BDNzL9DvSHsEXFin (rien de construit). Droits : presse ancienne libre de droits, mais réutilisation commerciale des fichiers Gallica soumise à redevance.
- **Réserve « Histoire » de GeoKiosk** (8/12, demande d'Eddy : « le maximum possible, d'aujourd'hui au plus loin possible ») :
  `histoire.yml` (à la main, tâches en matrice, 5 à la fois pour laisser des machines à la collecte) / `scripts/histoire.py` → fichiers
  de manches dans la release **`histoire`** (aucune place dans la base) : `gdelt-AAAA.json.gz` (2020 → aujourd'hui, réserve du jour
  comme les duels), `plans-AAAA.json.gz` (2012 → 2019, plans de site + vrai titre relu sur la page, grande presse, 40 pages par jour,
  1 s entre deux), `wiki-DEBUT-FIN.json.gz` (pages mensuelles de Wikipédia, toutes époques) ; manche = {date, lieu, pays, cc, lat,
  lon, titre, masque, source, url}. 1950 → 2011 : Wikipédia seulement (presse encore protégée). **13/12** : récolte par trimestre finie (36 tâches), lieux jouables recomptés avec `publier` : 2025 1 609, 2019 4 952, 2018 5 050, 2017 5 049, 2016 5 000, 2015 5 066, 2014 4 424, 2013 3 758, 2012 3 662 ; duels : chargement lancé le 13/12 à 8 h 30 (accord d'Eddy, « sans ralentir le jeu ni la base ») — `histoire.py charger` envoie désormais par paquets de 200 avec 2 s de pause et s'arrête pendant les 5 premières minutes de chaque quart d'heure (passage de collecte) ; `geo-histoire.yml` peut durer 2 h. Chargement fini à 9 h (réussi, collecte jamais gênée). **12/12** : les tâches `plans 2012…2019` et `gdelt 2025` du 8/12 avaient toutes dépassé les 6 h d'une machine GitHub et n'avaient rien déposé (années 2012-2019 presque vides, 2025 absente) → `histoire.py gdelt|plans AAAA M1 M2` récolte un trimestre (fichier `plans-2019-01-03.json.gz`…), relancé en 36 tâches. **13/12 (décision d'Eddy : « d'autres moyens d'avoir des titres »)** : `histoire.py wayback AAAA [M1 M2]` = pages d'accueil du Monde, de Libération, du Figaro, du Nouvel Obs et de L'Express gardées par Internet Archive (`UNES` ; liste des copies par l'API CDX, la plus proche de midi chaque jour, page brute `id_`) : textes des liens de 35 à 150 caractères → villes repérées comme la partie du jour, 8 manches par jour au plus, toute source (`_choisir` : une seule ville dans le titre), lien = la copie archivée de l'article → `wayback-AAAA.json.gz` ; `histoire.py huma AAAA [M1 M2]` = plan de site de L'Humanité jour par jour (`sitemap.xml?yyyy=&mm=&dd=`, depuis 1997), adresses qui citent une ville (sinon 25 au hasard), titre relu sur la page, 6 manches par jour au plus → `huma-AAAA.json.gz`. `publier` : une manche de presse de 1998 à 2011 va dans son époque **et** dans une carte « Une année » (`an-AAAA`). **13/12 au soir** : essai mars 2005 relu (36 manches L'Humanité, 236 unes) → `personne_presse` écarte, pour la presse d'avant 2012, les villes qui sont aussi des prénoms (`PRENOMS_VILLES` : Florence — Florence Aubenas, otage en 2005 —, Nancy, Victoria…), un lieu suivi d'une année (« Paris 2012 », la candidature olympique) ou pris dans une liste de prénoms (« Giuliana, {X} et Hussein »), et les cas de `nom_de_personne` (« M. {X} » = Bush) ; récolte complète lancée le 13/12 à 23 h : `wayback` 1998-2011 par trimestre (~75 min chacun) et `huma` 1997-2011 par année (~80 min chacune), deux lancements de `histoire.yml` (5 tâches à la fois chacun), puis `geo-histoire.yml` pour les duels. **14/12 (essai, demande d'Eddy : remonter avant 1998)** : `wayback 1996` / `wayback 1997` (Internet Archive garde des pages depuis fin 1996) et `histoire.py diplo A1 A2` = sommaire de chaque numéro du **Monde diplomatique** (`monde-diplomatique.fr/AAAA/MM/`, en ligne depuis 1954, mensuel : date = 1er du mois, 10 manches par numéro au plus) → `diplo-1956-1996.json.gz` ; résultat : Internet Archive n'a que 1 à 3 jours de pages en 1996-1997 (abandonné) ; Le Monde diplomatique : 492 numéros, ~23 000 titres, **700 lieux** ; décision d'Eddy (« oui ») : ajouté au jeu. `publier` : date au mois pour le Diplo (jamais dans « Ce jour-là »), titre « {X} » entre guillemets écarté (« DALLAS », la série) ; pour toutes les manches hors thèmes, lieu en capitales remis en minuscules (« TOULOUSE »), « Saint- Etienne- du-Rouvray » recollé, espaces en trop retirés ; `NON_LIEUX` + golfe, toyota, maison blanche. Relu le 14/12 : récoltes L'Humanité 1997-2011 et unes 1998-2011 finies (années 1998-2011 : de 483 à 3 160 lieux, Paris ~10 %), publiées et chargées pour les duels (`geo-histoire.yml`). Presse avant 1950 : Gallica, petits
  lots depuis le PC d'Eddy, à grande échelle seulement avec l'accord de la BnF. Rien dans le jeu pour l'instant.
  Wikipédia (8/12 au soir) : modèles dépliés (`deplier` : dates, nombres, siècles), phrases bancales écartées (morceau disparu), sections Naissances / Décès sautées, jour repris des titres de section, lien de l'événement gardé (`lire`, `article`), ancien nom de ville (`actuel`). `histoire.py publier` retire les mots de drame et de justice à partir de 1946 (comme la partie du jour) et, avant 1946, seulement les atrocités (`ATROCES` : massacre, pogrom, génocide, rafle, déportation, attentat, exécution, fusillé…) : batailles, traités et sièges restent, c'est l'histoire ; doublons (même phrase masquée, même mois) retirés ; faux lieux écartés (`NON_LIEUX` : Delta, Kennedy, Commonwealth… ; « John F. {X} », « variant {X} » ; pour Wikipédia, `nom_de_personne` : mot en capitale juste avant ou juste après, ex. « Juan Francisco {X} Larraín »). La page tire d'abord les événements datés au jour (seuls ceux-là ont le lien vers la une du lendemain). Point du 8/12, 23 h : la nouvelle récolte Wikipédia est en place (9 événements sur 10 datés au jour) ; mot en capitale juste avant le lieu écarté même en tête de phrase (« Thomas {X} » = Edison), noms composés écartés (« {X}-Belsen ») ; ancien nom expliqué seulement pour une liste de renommages connus (`RENOMMEES` : Petrograd, Constantinople, Lemberg, Philippeville…), sinon GeoNames donnait le nom anglais (Athens, Cairo). Lieux jouables ce soir-là : 2020 → 2024 de 637 à 990 par année ; avant 1870 176, 1870-1913 88, 1914-1918 30, 1919-1938 71, 1939-1945 79, 1946-1975 48, 1976-1999 22, 2000-2011 22 ; plans de site 2012-2019 et GDELT 2025 encore en récolte.
- Étude ponctuelle (11/12, demande d'Eddy : « d'autres méthodes pour apporter du contenu » à GeoKiosk) : `etude-sources-geo.yml` / `scripts/etude_sources_geo.py` — Wikidata (événements datés avec coordonnées, par classe et par siècle), éphémérides Wikipédia, photos anciennes géolocalisées (Wikimedia Commons, Europeana), presse francophone gratuite hors de France (Le Temps Archives, e-newspaperarchives.ch, BAnQ, Belgicapress, eluxemburgensia), vue du ciel (NASA, IGN), patrimoine (UNESCO, Mérimée), INA / Lumni ; lecture seule, rapport dans le journal.
- Étude ponctuelle (11/12, choix d'Eddy dans le tableau des 18 idées : 1, 2, 3, 5, 6, 8, 9, 10, 12, 13, 15, 16, 17, 18 ; écartés : presse étrangère, vue de rue, communes insolites — « trop GeoGuessr, pas notre concept » ; vue du ciel plus tard ; personnes, tableaux, films, anciens noms, patrimoine seulement avec un texte à lire après la réponse) : `etude-contenus-geo.yml` / `scripts/etude_contenus_geo.py` — Wikidata (événements hors batailles, lieux de naissance des personnes célèbres, tableaux d'un lieu, lieux de tournage des grands films, anciens noms de villes, sport, UNESCO / Mérimée) avec le début de l'article Wikipédia en exemple, éphémérides, presse régionale ancienne, photos Europeana, événements GDELT, portail Actualités, INA / Lumni ; lecture seule.
  **Réponses d'Eddy (11/12, 9 h 27)** : retenus 1 (batailles comprises : « ce sont des faits historiques »), 2, 3, 8, 12, 13, 15, 17, 18 ; 9 (tableaux) en complément (272 seulement) ; 10 (films) écarté : lieu trop vague ; à creuser 5, 6, 16 → `scripts/etude_contenus_geo2.py` (même workflow, entrée `partie` = 2 ; comptages refaits : personnes célèbres, JO, Coupes du monde, batailles datées au jour). Résultats de la 1re étude : traités 651, inaugurations 405, révoltes 289, expositions 159 ; éphémérides ~46 événements par jour ; anciens noms 1 013 villes ; Tour de France 810 étapes ; UNESCO 1 172, Mérimée 32 172 avec article ; Europeana : cartes postales surtout d'Estonie et d'Italie.
- Étude ponctuelle (12/12, demande d'Eddy : « une solution gratuite à partir de 1955 », Gallica s'arrêtant là) : `etude-apres1955.yml` / `scripts/etude_apres1955.py` — vérifie depuis GitHub quelles archives gratuites répondent : presse suisse francophone (letempsarchives.ch : Journal de Genève et Gazette de Lausanne jusqu'en 1998 ; e-newspaperarchives.ch : L'Express et L'Impartial jusqu'en 2018), BAnQ (Québec), archives en ligne des journaux français depuis les années 1990 (L'Humanité, Libération, Les Échos, Le Parisien, Le Figaro), Internet Archive, INA, RTS, Wikinews ; lecture seule. Résultats du 12/12 : répondent Le Temps archives (page de recherche à formulaire, à explorer depuis un navigateur), L'Humanité (plan de site jour par jour, au moins depuis 1997), Le Monde diplomatique (pages par mois depuis 1954), Internet Archive, INA, RTS ; refusent les machines GitHub : e-newspaperarchives.ch (403), BAnQ (captcha), Le Monde, Libération (robots interdits par écrit), Les Échos, Le Parisien. Suite prévue (accord d'Eddy) : essai sur 20 événements connus dans Le Temps et L'Humanité, et L'Express / L'Impartial depuis le navigateur du PC d'Eddy. **Essai du 12/12 à 17 h 30 depuis le navigateur du PC** : e-newspaperarchives.ch (L'Express, L'Impartial) reste bloqué par la vérification anti-robot de Cloudflare même depuis le navigateur → abandonné, on ne contourne pas ; **Le Temps archives marche** : recherche par `POST /rechercheAjax` (champs `type=articles`, `qry`, `skip`, `sort`, jeton `_token` de la page), résultats = liens `/page/<GDL|JDG>_AAAA_MM_JJ/<page>/article/<id>/…`, extrait par l'adresse `data-src` (`/extrait/…`) ; 1er essai grossier sur 22 événements de 1957 à 1998 (10 premiers résultats par pertinence, sans filtre de date) : article daté des 6 jours suivants trouvé pour 10 (Apollo 11 à la une de la Gazette de Lausanne du 21/7/1969, Prague 1968, Kennedy, Gagarine, Jean-Paul II, Mitterrand 1981, Tchernobyl, tunnel sous la Manche…) ; à améliorer : filtrer par date, lire l'extrait.
- Étude ponctuelle (2/12) : `etude-videos.yml` / `scripts/etude_videos.py` — vidéos courtes (Shorts) YouTube des médias :
  identifiant de chaîne (nom encodé pour les accents), nombre de vidéos et de Shorts sur 48 h ; rapport dans le journal, ne modifie rien.
- Étude ponctuelle (2/12, cas DISIZ / JUL) : `etude-noms.yml` / `scripts/etude_noms.py` — noms propres d'un an d'archive (sites
  français) absents du jeu, comptés en sites différents (même repérage que `decouverte.py`, sans les noms contenant un mot déjà
  coté) ; puis `scripts/noms_liste.py` : **B1** = ces noms à ≥ 20 sites, nettoyés (formules, siècles, mots courants via
  `wordfreq`) ; **B2** = liste écrite à la main par catégorie (`etudes/noms_connus.txt`), gardée si Google Actualités (30 j)
  donne ≥ 5 titres de ≥ 3 sites, `forcer` (l'admission habituelle décide de l'attente : le drame des titres Google était trop
  large, « la mort de… », prénoms) ; B1 écarte aussi faits divers, prénoms, mots seuls < 30 sites, noms contenus dans un mot
  coté ; `fusion` → `noms_ajout.json` (B2 puis B1). Résultats `noms.json`, `b1.json`, `b2.json`, `noms_ajout.json` dans la release `etudes`
  (`etudes/b2.json` dans le dépôt ; entrée `refaire` = oui pour tout recalculer) ;
  ne modifie rien. L'ajout se fait ensuite par `mots.yml` (fichier validé par Eddy).
  **Ajout fait le 2/12 au soir** (décision d'Eddy) : `mots.yml` avec `etudes/noms_ajout.json` (1 617 noms : 400 B2 + 1 217 B1).
  Champ `public` (dans `decouverte.py liste`) : un nom en attente pour « Personne privée possible » ou « Aucun article » est
  rouvert (nom public déjà vérifié) ; l'attente pour drame reste.
- Étude ponctuelle : `etude-rss.yml` / `scripts/etude_rss.py` (rapport imprimé dans le journal entre
  `RAPPORT-DEBUT` et `RAPPORT-FIN`).
- Recoupement mesuré le 30/11 : GDELT ne captait que ~16 % des titres des grands médias → bascule avancée.

## 6 bis. Veille tendances — essai séparé du jeu (5/12/2026, demande d'Eddy)

- But : mesurer si les **tendances des réseaux** arrivent avant la presse et avant les cours STRILLO. Rien n'est affiché dans le jeu,
  aucune table du jeu n'est lue ni écrite.
- `tendances.yml` (tourne ~340 min puis se relance ; planning GitHub à :17 chaque heure pour le relancer s'il s'est arrêté ;
  groupe de concurrence `tendances`) → `scripts/tendances.py` : relevé à :01, :16, :31, :46 de **Google Trends** (flux RSS
  `trends.google.com/trending/rss?geo=FR` : recherches tendance, volume approximatif), **YouTube** (API YouTube Data
  `videos?chart=mostPopular&regionCode=FR`, 50 vidéos ; **secret `YOUTUBE_API_KEY` à poser par Eddy** — sans lui, YouTube est
  sauté), **Reddit** (`r/france` et `r/popular?geo_filter=FR` ; messages épinglés écartés ; les pages publiques `.json` et RSS sont
  **refusées aux machines GitHub** (403 « Blocked », 5/12) → API officielle `oauth.reddit.com` dès que les secrets **`REDDIT_ID` /
  `REDDIT_SECRET`** (appli Reddit de type « script », à créer par Eddy) sont posés) et, chaque
  heure, **Wikipédia FR** (fichiers horaires publics `dumps.wikimedia.org/other/pageviews/…`, publiés ~1 h après : 50 pages les plus
  vues, ordinateur + mobile, pages techniques écartées ; heure retenue = début de l'heure des consultations).
- **Bluesky de l'AFP** (6/12, demande d'Eddy : le compte X de l'AFP n'est lisible qu'avec l'API payante de X, environ 200 $/mois, et lire X avec un robot est interdit) : source `bluesky` = messages du compte officiel vérifié **afp.com** (« Agence France-Presse », 10 à 15 messages par jour sur les grandes infos, presque sans lien), lus à chaque relevé par l'API publique sans compte (`bluesky()`, `BSKY_COMPTES`, 3 dernières heures, sans réponses ni partages ; heure retenue = heure de publication) ; `histo bluesky` (workflow `tendances-histo.yml`, `jours` = `bluesky`) = ses messages des 30 derniers jours. Ne compte jamais dans les cours.
- **Historique** (5/12, accord d'Eddy) : `tendances-histo.yml` (à la main, entrée `jours`) → `tendances.py histo 30` = Wikipédia FR heure
  par heure sur 30 jours (même période que la presse en base) ; `noter_tendances` garde la plus ancienne apparition (`least`).
  `tendances.py histo google` (même workflow, entrée `jours` = `google`) = liste « Tendances du moment » de Google Trends sur
  **7 jours** avec l'heure de départ de chaque tendance (point d'accès interne `batchexecute` `i0OFE` de trends.google.com, plusieurs variantes de requête essayées, non
  documenté) : **refusé le 5/12 depuis les machines GitHub** (réponse « erreur 7 » pour 7 jours, 48 h et 24 h) — l'historique Google
  n'est donc pas disponible ; seul le relevé en direct (flux RSS) marche.
  **Courbes Google des mots cotés** (5/12, demande d'Eddy) : `tendances.py histo courbes NB JOURS` (même workflow `tendances-histo.yml`, `jours` = `courbes`,
  `mots` = « 300 30 ») = pour les NB mots cotés non sensibles les plus cités, intérêt de recherche Google en France heure par heure
  (0 à 100, relatif à chaque mot), par tranches de 7 jours (points d'accès `explore` + `widgetdata/multiline` de la page Explorer,
  non documentés ; pauses de 8-10 s, arrêt si Google refuse 6 fois de suite) → table `tendances_courbes` (source, titre, heure, valeur).
  Attention pour l'analyse : chaque tranche de 7 jours est remise sur 0-100 par Google, les valeurs ne se comparent qu'à l'intérieur
  d'une tranche (le moment où la courbe démarre reste juste). Testé le 5/12 sur 3 mots : marche (l'accueil répond 429, sans gêne) ;
  lancé la nuit du 5 au 6/12 sur les 250 mots les plus cités, 30 jours (~5 h), puis (demande d'Eddy : 400 mots) les rangs 251 à 400
  à la suite (`mots` = « 150 30 250 » : nombre, jours, décalage ; même groupe de concurrence, donc l'un après l'autre). Reddit : seulement les posts les plus populaires (API, une fois l'appli acceptée) ; YouTube : aucun historique.
- Stockage : table `tendances` (§ 3.3, n° 40), première apparition de chaque sujet par source ; `tendances_releves` pour suivre
  les pannes de chaque source.
- **Premier comparatif (6/12, demande d'Eddy)** : `etude-tendances.yml` / `scripts/etude_tendances.py` (lecture seule) — pour chaque arrivée en tendance (Wikipédia, Google) rattachée à un mot coté : pic de presse (≥ 3 sites dans l'heure et 3 × l'habitude), décollage du cours (+30 % sur l'habitude), décollage des recherches Google (≥ 50 et 3 × l'habitude) ; puis, pour les mots relevés, Google vs presse vs cours sur leur plus gros pic ; et les sujets tendance sans mot coté. Durées réglables au lancement (`minutes_1`, `minutes_2`, 7/12 : ~900 mots relevés, la partie 2 dépassait 55 min). **Analyse du 7/12** (demande d'Eddy, courbes Google arrêtées à 400 Mo de base : ~916 mots heure par heure sur 30 jours, 819 un point par jour sur 1 an). **Incident du 7/12, 9 h 45 → 10 h 15 (Paris)** : l'étude lisait `tendances_courbes` triée par heure (hors clé, ~1 million de lignes) et ses recherches dans `presse` → la base saturée, `presse.py` en délai dépassé (doublons RSS 48 h), **cours figés 30 min** ; l'alerte « GDELT : aucun nouvel article… » était trompeuse (GDELT publiait). Corrigé : `scripts/archiver_courbes.py` copie la table dans `tendances_courbes.tsv.gz` (release `etudes`), lecture dans l'ordre de la clé avec pause ; l'étude lit ce fichier (`COURBES_FICHIER`) et fait une pause de 0,5 s entre deux lectures de `presse` (`PAUSE`) ; rapport déposé dans `etudes` (`rapport_tendances.txt`) ; entrée `exporter` (non = reprendre le fichier). **8/12** : la copie lancée à 7 h 54 (le déclenchement de 4 h est arrivé en retard) a échoué vers 700 000 lignes (une page en délai dépassé, filtre « or » qui ralentissait page après page) ; `archiver_courbes.py` lit désormais la suite du mot en cours puis les mots suivants (deux filtres simples, sans « or »), avec 4 essais par page ; étude reportée à la nuit suivante, aucun effet sur les cours ; puis, à la demande d'Eddy (8/12, 8 h 15 : « lentement pour ne pas ralentir le jeu »), lancée en journée avec l'entrée `pause` (secondes entre deux lectures de la base, copie et étude ; 0,5 par défaut), ici 1,5 s, collecte surveillée. Décisions d'Eddy : étude relancée **la nuit** (vers 4 h) ; **courbes Google sorties de la base** une fois le fichier vérifié (`truncate tendances_courbes` dans l'éditeur SQL, ~−80 Mo ; base à 393 Mo le 7/12). **Ne jamais lancer une étude lourde sur la base en journée.**
- **Résultats de l'étude du 8/12** (lancée à 8 h 13 avec `pause` = 1,5 s, collecte jamais gênée ; copie complète : 1 029 745 lignes, 732 715 `google` + 297 030 `google_jour`, `tendances_courbes.tsv.gz` dans la release `etudes` ; ~1 semaine de données, à confirmer) : les **listes de tendances arrivent après la presse** — Wikipédia (109 cas) : pic de presse ~6 h avant en médiane (73 % des cas), décollage du cours STRILLO ~9 h avant ; Google Trends (191 cas) : presse ~8 h avant (70 %), cours ~19 h avant. **Courbes de recherche Google** des mots cotés (710 mots) vs plus gros pic de presse : médiane −1 h, moitié avant / moitié après (beaucoup d'écarts d'exactement 48 h, sans doute un effet des tranches de 7 jours remises à 0-100 : à vérifier). Cours STRILLO vs pic de presse : même heure en médiane. Usage le plus utile repéré : **sujets tendance sans mot coté** (4 031 Wikipédia, 433 Google), pour proposer des mots à ajouter. Tâche de nuit du 9/12 (`trig_01GdfUrcc6W7vTQ4w63Evigw`) désactivée. **Vidage de `tendances_courbes` fait le 8/12 à 18 h** (1 029 745 lignes, identiques au fichier de la release `etudes`) : base 394 Mo → **248 Mo**.
- **Liste des sujets Wikipédia absents du jeu** (6/12, demande d'Eddy : « fais la liste mais n'ajoute rien ») : `etude-wiki-liste.yml` / `scripts/etude_wiki_liste.py` (lecture seule) — sujets du top 50 Wikipédia sans mot coté, sans listes, dates, titres de drame ni liste noire ; sites de presse en 30 jours et part de drame (`mots_drame`) ; fichier `wiki_liste.csv` déposé dans la release `etudes`. **Ajout décidé par Eddy le 6/12** (« ajoute tout, ce qui est à valider passe par le système ») : `etudes/wiki_ajout.json` = les 664 sujets « jouables » ou à drame (≥ 3 sites de presse en 30 jours ; parenthèses retirées, « Pornographie » écarté) passés par `mots.yml` avec l'admission habituelle (sans `forcer` ni `public` : drame → attente ou sensible, peu d'articles → attente) ; les sujets absents ou presque de la presse ne sont pas ajoutés.
- **Plus de courbes Google** (6/12, demande d'Eddy : « plus de mots, le plus d'historique possible ») : `tendances.py histo courbes` saute les mots déjà relevés ; `histo courbes_jour NB JOURS [DÉCALAGE]` = un point par jour par tranches de 180 jours (source `google_jour`, 1 an) ; arrêt si la base dépasse 400 Mo (rien lancé au-dessus de 380 Mo). Lancés le 6/12 : heure par heure 30 jours jusqu'aux 1 000 mots les plus cités, et un point par jour sur 1 an pour les 1 000 mêmes mots. L'heure par heure n'est pas étendue au-delà de 30 jours : la presse en base ne garde que 31 jours et les courbes STRILLO plus anciennes sont à un point par jour.
- **À faire vers le 22-26/12** : analyse — pour chaque sujet, première apparition sur chaque source, puis dans les articles collectés
  (`presse`, release `rss`, archive GDELT), puis premier mouvement du mot dans STRILLO (`courbes`) → délai moyen « réseaux → presse
  → STRILLO » par source. Ensuite : un petit **moteur de tendances STRILLO** (à définir avec Eddy).

---

## 7. Comment Claude travaille sur ce projet (outils et pièges)

- **Code** : dépôt cloné, commit + push sur `main` (pas de branche). Un push ne relance rien : pour
  publier la page tout de suite, lancer `gh workflow run collecte.yml --ref main`.
- **Contrôle de la fiche** : à chaque push, `controle-fiche.yml` échoue si `supabase/`, `scripts/`,
  `page/`, les workflows, `depart.json` ou `titres.json` changent sans que `CLAUDE.md` change.
  Après chaque push, vérifier : `gh run list --workflow controle-fiche.yml --limit 1`. Croix rouge →
  mettre la fiche à jour (même un simple changement de date « Dernière mise à jour » si rien de
  fonctionnel n'a bougé, en le disant dans le message de commit).
- **GitHub** : GraphQL est bloqué depuis les sessions Claude → utiliser l'API REST
  (`gh api repos/Edouardtworski/vibe-collecte/...`). Télécharger un fichier de release :
  `gh api repos/.../releases/assets/<id> -H "Accept: application/octet-stream"`.
  `gh release download` / `gh release view` ne marchent pas ici (GraphQL), mais marchent dans les workflows.
- **Réseau** : le shell de Claude ne joint pas GDELT ni les médias (proxy). Passer par un workflow
  GitHub, ou par le navigateur intégré de l'appli Claude de bureau d'Eddy.
- **Base Supabase (DDL, fonctions, corrections)** : pas de clé secrète pour Claude. On passe par
  l'éditeur SQL du tableau de bord Supabase, ouvert dans le **navigateur intégré de l'appli Claude de
  bureau d'Eddy** (son PC doit être allumé, appli ouverte, Eddy connecté à Supabase) :
  1. pousser le fichier SQL sur GitHub ;
  2. dans l'onglet de l'éditeur : `fetch` du fichier brut au SHA du commit
     (`https://raw.githubusercontent.com/Edouardtworski/vibe-collecte/<sha>/supabase/<fichier>.sql`),
     puis `monaco.editor.getEditors()[0].setValue(sql)` ;
  3. cliquer Run : `[...document.querySelectorAll('button')].find(b=>/^Run/.test(b.innerText.trim())).click()` ;
  4. boîte « Potential issue detected » : bouton `Run query` (opération destructive) ou
     `Run and enable RLS` (création de table) ;
  5. lire le résultat dans le texte de la page après « Results ». Ajouter une dernière requête avec un
     jeton unique (`select 'x123' as jeton, …`) pour savoir que c'est bien le nouveau résultat.
  5 bis. **Ne jamais ajouter le contrôle `do $$ … raise exception 'INFO %' …` à la fin du fichier qu'on applique** :
     l'éditeur exécute tout dans une seule transaction, l'exception annule tout le fichier (vu le 30/11). Faire le
     contrôle dans une exécution séparée, après.
     De même, un `perform fonction()` suivi d'un `raise exception` dans le même bloc est **annulé** : pour mesurer
     une fonction qui écrit, l'appeler avec un simple `select`, puis contrôler à part.
  6. Requêtes lourdes : par paquets (ex. 30 mots, `limit 30 offset n`) sinon délai dépassé ;
     ne jamais lancer deux paquets en même temps.
- Lecture seule sans le PC : l'API publique (clé publishable) lit `cotes`, `classement`, `bandeau`…
- **Éviter de modifier la base pendant un passage de collecte** (aux :00/:15/:30/:45 + ~2 min) quand la
  modification touche `titres`, `presse` ou `presse_lots`.

---

## 8. Incidents passés (ne pas les réintroduire)

- **Plafond de 1 000 lignes** de l'API : courbes tronquées → fonctions `courbe_json` / `courbes_mini_json`.
  Le 30/11, en passant à ~2 000 mots : `presse.py` ne recalculait que 1 000 mots et la page ne chargeait que 1 000
  cotes → lecture par pages (`presse.py`, `toutesCotes()` dans `jouer.html`). Toute nouvelle lecture d'une liste de
  mots doit être paginée (`limit`/`offset` ou `.range`).
- **Base saturée** (1/12, nuit → 7 h) : après le passage à ~2 090 mots, 124 médias, l'injection d'historique et le
  recalcul complet à 120 mots par passage, la petite base gratuite (NANO) ne répondait plus (page blanche, API en délai
  dépassé, tableau de bord muet). → collecte mise en pause (workflows désactivés), projet redémarré depuis le tableau de
  bord (accord d'Eddy), recalcul ramené à 40 mots par passage.
  Cause principale : les lectures de `presse` par **décalage** (`offset`) — doublons RSS sur 48 h à chaque passage,
  titres 24 h de `decouverte.py`, 30 jours dans `injecter_histo.py` : chaque page relisait tout depuis le début
  (premières erreurs à 4 h 30 UTC sur la lecture des 48 h). → lecture par « id suivant » (`id=gt.<dernier>`).
  **Ne jamais paginer `presse` avec `offset`.**
- **Ménage trop lourd** (30/11, 22 h 45 UTC) : avec ~2 000 mots, `nettoyer_presse` (courbes + catégories) dépassait le
  délai ; l'erreur faisait sauter la ligne de santé → voyant « Collecte » orange alors que les cours avançaient.
  → `menage_heure` séparé, appel protégé (`try`) dans `presse.py`.
- **Revente auto « oubliée »** (1/12) : après rechargement, un réglage existant en mode « cours » ou « pts » était
  renvoyé en mode % (le mode n'était lu que dans le choix fait pendant la visite) → valeur refusée, rien enregistré ;
  en plus, le rafraîchissement de l'écran (chaque minute) effaçait ce qui était en cours de saisie. → mode repris du
  réglage existant (`autos`), saisie gardée dans `brouillonAuto`.
- **Revente auto involontaire** (1/12, LÉON MARCHAND revendu sans qu'Eddy l'ait voulu) : le bloc de revente auto
  s'affichait déjà rempli (+20 % / −15 %) avec un bouton « Activer » juste au-dessus de « Voir la fiche » → un appui
  par erreur suffisait. → bloc fermé par défaut (bouton « ⏱ Programmer une revente automatique », `autoOuvert`),
  cases vides avec exemples en gris, bouton « Annuler ».
- **Page lente pendant chaque mise à jour** (1/12, 4 à 6 s par écran) : `presse.py` occupait la base ~3 min par passage,
  dont 138 s pour `avancer_titre` sur ~1 975 mots (recomptage de `mentions24h` sur 24 h de presse pour chaque mot).
  → `rapide.sql` (0 direct si aucune mention depuis 24 h). Si on rejoue `univers.sql`, rejouer ensuite `rapide.sql`.
- **Collision CSS** du chat (`.msg`, `.corps`) → classes `.cmsg` / `cm-*`.
- **Gong à +0** → garde-fou si rien n'a changé.
- **Filtre « drame » trop large** (termes de justice) → retirés ; seuils 0,25 / 0,35.
- **Exploit multi-comptes** sur l'effet joueurs → bonus non encaissable + joueurs actifs plus stricts.
- **Flash Burkina** (30/11) : un site a déversé 51 vieux articles en un quart d'heure → un site compte
  une fois par mot et par quart d'heure (prix, mentions, « pourquoi », rattrapage).
- **Trou de presse du 29/11 15 h UTC au 30/11 11 h UTC** : GDELT publiait en retard, la collecte marquait
  les lots absents comme vides pour toujours → un lot absent de moins de 6 h est redemandé ; les lots
  marqués vides depuis moins de 2 jours sont revérifiés. Trou récupéré et rejoué (`reprise_trou.sql`) ; les ordres passés pendant le trou ont été recalculés au
  prix corrigé (`reprise_ordres.sql`, parts recalculées, points investis inchangés, reventes ajustées au solde).
- **Aller-retour d'un joueur** qui faisait baisser le mot → `pression.sql`.
- **Notifications muettes** (1/12) : la nouvelle version de `py_vapid` refuse un `sub` VAPID avec un chemin
  (`https://…github.io/vibe-collecte/`) → `SUJET = "https://edouardtworski.github.io"` (`alertes.py`, `sante.py`) ; une erreur
  d'envoi n'arrête plus les autres notifications.
- **Base « Unhealthy »** (1/12, 21 h 44 → 21 h 55, heure de Paris) : plus aucune réponse, sans cause trouvée → projet redémarré
  depuis le tableau de bord (accord d'Eddy).
- **Coter un mot trop long à répondre** (4/12, cas HANDBALL : « canceling statement due to statement timeout ») : `coter` cherche
  aussi la variante « handballs » (`familles`) ; mesuré par `etude-coter.yml` : « handball » 1,4 s, « handballs » > 9 s (délai de
  l'API dépassé), « handballeuse » 1,7 s. Cause : la « liste d'attente » de l'index trigramme (`fastupdate`), relue en entier à
  chaque recherche, et `presse` non nettoyée depuis le 2/12 (24 000 lignes mortes). Page : message clair (`traduire`). **Corrigé le
  4/12 à 13 h** (`index_presse.sql` : `fastupdate = off`, liste vidée, puis `vacuum (analyze) presse`) : « handballs » 0,2 s.
  Effet de bord (4/12, 15 h → 17 h) : `nettoyer_presse` (5 000 lignes modifiées d'un coup) dépassait le délai à chaque passage,
  chaque ligne modifiée étant désormais rangée tout de suite dans l'index → `presse.py` fait le même ménage par petits paquets
  par l'API (3 × 1 000 articles de plus de 31 jours effacés, 4 × 250 titres de plus de 7 jours vidés, 60 s au plus) ; la fonction
  `nettoyer_presse` n'est plus appelée.
  Même jour : les suggestions proposaient 49.3, A-40, WI-FI, AP HP, F-35 pour « handball » (noms cotés sans aucun mot de 3 lettres
  ou plus : tout « correspondait ») → il faut au moins un mot de ≥ 3 lettres.
- **Historique d'un an manquant** (4/12, cas TÉLÉTHON : courbe « 1 AN » commençant au 30 octobre, +9 463 % affichés) :
  117 mots créés le 29/11 (MACRON, LE PEN, LIDL…) étaient marqués `rattrape = true` sans avoir reçu l'année d'archive
  (repéré par `etude-courbe.yml`). Correction `reprise-courbes.yml` / `scripts/reprise_courbes.py` (rejouable, ne touche que les
  mots actifs sans aucun mois avant octobre 2026) : mois d'octobre au plancher effacé (sinon `completer_courbes` ne le complète
  pas : il ne remplace que les mois à un point par heure), `rattrape = false` → la collecte refait leur année, 40 par passage.
- **Données sortantes de Supabase (« Egress ») dépassées** (13/12) : offre gratuite = 5 Go par mois ; le cycle de novembre a dépassé,
  délai de grâce jusqu'au **8/1/2027** (ensuite la base peut répondre 402 = jeu bloqué). Étude des journaux (Logs Explorer, source
  `edge_logs`, 24 h) : ~550 Mo par jour, ~90 % par nos robots (urllib, réponses non compressées) — `decouverte.py` `sites_avant`
  (~4 200 lectures de 5 000 lignes par jour, même pour des mots déjà cotés), `geokiosk.py actu` (un an de `geo_lieux` relu à
  chaque passage), `cotes_fichier.py` (4 934 cours relus à chaque passage). Corrigé (décision d'Eddy « C » : corrections puis offre
  Pro avant l'ouverture large) : `Supabase.appel` demande `Accept-Encoding: gzip` ; `publier_actu` refait `geo-actu.json` une fois
  par jour (date dans `site/geo-actu-jour.txt`, recopie du fichier publié sinon) ; `automatique` saute d'abord les noms que
  `coter_auto` refuserait (même règle : expression d'un mot, tout état, contenue dans le nom ou le contenant ; liste noire).
  Toute nouvelle lecture d'un robot : penser au volume × 96 passages par jour.
- **404 de GDELT mis en cache** (30/11, cause réelle du trou du 29-30/11) : `data.gdeltproject.org` est un cache
  Google qui garde jusqu'à 1 h un 404 obtenu avant la publication d'un fichier (un paramètre `?t=` n'y change rien).
  → `collecte.py` télécharge par l'API de stockage Google (`storage.googleapis.com/download/storage/v1/b/
  data.gdeltproject.org/o/gdeltv2%2F….zip?alt=media`) : 404 jamais mis en cache. Détecté par l'alerte de santé.

---

## 9. Décisions prises et à venir

Pris (bêta) : pas de ligues ni saisons ; chat général unique ; série 50 pts × 30 jours consécutifs ;
pas de confirmation d'e-mail ; bonus joueurs visible mais non encaissable ; mots sensibles en attente +
validation ; plafond par mot : non (liberté joueur) ; pas de remboursement quand un mot trouve peu d'articles (cas RSA-256 / FACTORISATION, 30/11) ; dépêches reprises : inchangées ; plancher progressif.

Décisions d'Eddy du 2/12 après la 2e série d'avis (synthèse dans les documents de référence) :
1. sauvegarde : **export chiffré chaque nuit** (`sauvegarde.yml` / `scripts/sauvegarde.py`, voir § 3.1), pas d'offre payante pour l'instant ;
2. série de jours : **gardée à 50 pts** ; 3. **ligues privées = prochain gros chantier** ; 4. podcasts : **lecteur gardé tel quel** ;
5. bonus joueurs : **gardé à ±10 %**, à revoir à la hausse s'il y a beaucoup de joueurs (il se dilue avec le nombre de joueurs actifs) ;
6. plafond par mot : **non, rien ne change** ; 7. avocat : **plus tard** ; 8. **pas de gel** des nouveautés.

Saisons et ligues (décisions d'Eddy du 2/12 ; **saisons construites le 2/12** (§ 5), ligues pas encore) :
- **Saison officielle = un mois calendaire**, tous les joueurs ; **remise à 10 000 pts le 1er de chaque mois** (positions
  revendues automatiquement au cours du dernier jour, podium figé dans un palmarès ; reventes auto tombent avec les positions,
  mots suivis et badges restent). **1re saison : 1er janvier 2027** (décembre = essai).
- Points de série de jours **comptés dans le mois** en cours (s'ajoutent aux 10 000).
- Récompenses : **trophée et titre sur le profil** (« Champion de janvier »), **avantages pour le plaisir** (couleur de pseudo,
  cadre photo, portefeuille masqué offert) ; **lots de partenaires plus tard, seulement après avis d'avocat** (règle « jamais de
  lot de valeur » maintenue d'ici là).
- **Ligues privées : A puis B.** A = même jeu, même portefeuille, même mois : classement filtré entre amis + chat de ligue
  (code d'invitation). B (plus tard) = ligues à thème avec portefeuille, durée (1 à 8 semaines) et règles propres.
- Ordre : saison d'abord, ligues A ensuite.
- **Ligues privées — décisions du 2/12 au soir** (après questions + maquette cliquable https://claude.ai/artifact/EdmN173kLG2w4NHprHYZ3A ;
  pas encore construit) : création + **lien d'invitation WhatsApp** (code), **classement du mois** de la ligue (% de gain),
  **palmarès + titre de champion**, **plusieurs ligues** par joueur ; portefeuille **au choix à la création** : habituel (commun) ou
  **propre à la ligue** (10 000 pts ; en rejoignant : **partir de zéro** ou **copier son portefeuille général ramené à 10 000 pts**, mêmes
  proportions ; ensuite indépendant ; bouton « Recopier mon portefeuille général » **une fois par semaine** ; case « Aussi dans mes
  ligues » sur l'écran d'achat pour passer le même ordre partout — décision d'Eddy du 2/12, 21 h 20) ; **cartes bonus/malus dès la 1re version, 5 au choix par mois** (repartent le 1er) — ⚡ Double
  (un mot compte double 24 h dans le score de ligue), 🌫️ Brouillard (portefeuille caché 7 j), 🛡️ Bouclier (annule le prochain malus),
  🕵️ Espion (portefeuille d'un ami en direct 24 h), 🧊 Gel (un ami ne peut plus acheter un mot 24 h ; avec le portefeuille habituel :
  achat possible mais **non compté dans le score de ligue**) ; pas de Duel ; les cartes ne changent **que le score de la ligue**
  (jamais les vrais points, le classement général ni les cours) ; **chat de ligue** (cartes jouées annoncées) ; **coups des amis
  visibles avec 24 h de retard** (option A : portefeuilles visibles = mots détenus + % de gain, sans montants ; Brouillard cache aussi
  le différé ; Espion = direct) ; **récap du dimanche soir** (notification) ; **petits titres** hebdo (Le Flair, Le Kamikaze, Le
  Prudent, La Girouette). Pas de « mot de la semaine ».
- **Ligues — décisions du 4/12** (maquette v3, même adresse, parcours 0 à 7 : découvrir, créer, rejoindre, la ligue, investir,
  notifications, règles) : découverte par une carte « Nouveau » en haut du Marché puis 3 écrans (tant qu'on n'est dans aucune ligue) ;
  le créateur est **organisateur** (renommer, retirer un membre, changer le code ; s'il part, le plus ancien membre prend sa place),
  50 joueurs au plus, chacun peut quitter ; **récap le lundi vers 8 h** (au lieu du dimanche soir) ; notifications : carte jouée contre
  soi, ami qui rejoint, résultat du mois. **Emplacement : variante C** (« Classement » devient « Ligues » dans la barre du bas, la
  saison officielle en tête de liste, général et palmarès dedans). **Chat général retiré** (décision d'Eddy du 4/12) : seuls les chats
  de ligue restent (à faire avec la construction des ligues, pas avant). **Ligues à thème** : à la création, thème « toute l'actu » ou
  une catégorie (Politique, Monde, Société, Économie, Tech, Sport, Culture) ; **toute ligue a un portefeuille propre** (4/12 au soir : l'option
  « portefeuille habituel » est retirée ; achats et ventes appliqués aux ligues cochées, points choisis ligue par ligue)
  et on n'y achète que des mots de la catégorie (`titres.cat`) ; un mot qui change de catégorie reste détenu mais ne se rachète plus ;
  « copier mon portefeuille général » ne reprend que les mots du thème. **Étapes 1 et 2 construites le 4/12 au soir**, visibles pour l'admin,
  2 testeurs et les joueurs invités — § 5.
- Trophées par paliers (1er, top 3, top 10, top 50) ; **1 ordre minimum** pour être classé ; saison automatique (aucune inscription) ;
  **saison 0 = décembre 2026** classée sur le % de gain depuis le 1er décembre (décisions du 2/12, 8 h 50).

Après la bêta / à faire :
- historique RSS sur 31 jours par les plans de sites (sitemaps), puis recalcul (section 6) ;
- ligues et saisons (saison officielle de 3 semaines, ligues privées 1–8 semaines), classement par zone ;
- chat général mieux modéré, puis un chat par ligue ;
- **Durée des ligues — décisions du 4/12 au soir** (**construit le 4/12 au soir**, § 5 ; maquette cliquable https://claude.ai/artifact/LMVm1dDWVDuygX2vDwuZXS,
  validée par Eddy) : durée choisie à la création parmi **Week-end, 1 semaine, 1 mois, date libre** (8 semaines au plus) ;
  **à la fin, la ligue s'arrête** (classement figé, champion ; l'organisateur peut relancer avec le même groupe et une nouvelle durée) ;
  **toujours 5 bonus** par ligue, quelle que soit la durée. Retenu (maquette validée) : week-end créé du lundi au jeudi =
  départ vendredi 18 h, fin dimanche 22 h ; on n'investit qu'à partir du départ ; rappel « plus que 2 h » et notification de fin.
- **idée d'Eddy à garder en tête (4/12 au soir, rien de décidé)** : un mode de ligue **« mot exclusif »** où chaque mot ne peut être
  détenu que par **un seul joueur** de la ligue (premier arrivé, à la manière d'un « draft ») ; possible **option payante** de ligue
  (à trancher plus tard) ;
- dossier partenaire média dès les premiers chiffres de bêta (piste notée le 2/12 : **HugoDécrypte**, audience 15-30 ans) ; juriste avant toute monétisation ;
  dépôt INPI de la marque STRILLO et domaines strillo.fr / strillo.net avant l'ouverture large ;
- paiement (Stripe) pour l'option portefeuille masqué ; écrans de fin de saison ;
- version école gratuite (piste Semaine de la presse et des médias, mars 2027) ; **décisions du 2/12 au soir** (maquette cliquable https://claude.ai/artifact/Xz3yHGdhW2EG2PeZrnGiQa,
  pas encore construit) : collège **et** lycée, durée **au choix du prof** (1 à 8 semaines), le prof crée la classe et distribue
  des **codes** (aucun e-mail d'élève), élèves affichés par **prénom + initiale du nom** (choix d'Eddy plutôt que des pseudos
  d'animaux ; données de mineurs → minimales et effacées à la fin de la partie, info des parents, à faire valider par un juriste),
  sujets sensibles toujours masqués, chat coupé ou relu par le prof ; proposé (non tranché) : l'élève explique chaque achat et
  cite sa source, le prof lit les explications. **La Revue de presse gardée** pour les élèves (choix d'Eddy : s'informer par les grands
  médias plutôt que par les réseaux sociaux) : Lire et Écouter, vidéos coupées par défaut et activables par le prof ; idée de « défi du jour » proposé par le prof. SPME mars 2027 : dates et démarche partenaires pas encore publiées par le CLEMI.

Documents de référence (Claude Docs, compte d'Eddy) :
- **Mis à jour chaque jour vers 9 h 30** (5/12, demande d'Eddy) par la tâche programmée « Mise à jour des documents STRILLO » (session à part, lit ce fichier et les commits des dernières 26 h) : présentation complète, dossier complet, liste des médias si besoin.
- Dossier complet : https://claude.ai/artifact/DeVLDi5mEEMRQZpYKYSuTu
- Étude concurrence (Trendio, Word Street, Evolutio, 30/11) et synthèse de la 2e série d'avis (2/12) : **supprimées le 5/12** à la demande d'Eddy (contenu repris dans le dossier complet).
- Présentation complète du jeu (version propre, à jour, pour la critique externe, 2/12) : https://claude.ai/artifact/GiUmT3dvFUY8u8k3gEboVk
- **Liste des médias du jeu** (3/12, demande d'Eddy, à garder et mettre à jour) : https://claude.ai/artifact/7mQKXvHDQLLpKtFyWsL4iP —
  onglet RSS = `FLUX` de `scripts/rss.py` (nom, domaine, « via Google » pour `gn:`) ; onglet GDELT = sites français des 7 derniers
  fichiers `titres-*.tsv.gz` (release `donnees`) après `sources.exclu` / `sources.etranger`, classés par nombre d'articles ;
  rang = `rang()` de `revue.py`. À regénérer (même adresse) après un ajout ou un retrait de média, et de temps en temps pour GDELT.
- Versions pro (3/12, pistes, rien de construit) : fiche « STRILLO pour les rédactions » https://claude.ai/artifact/L3bAUqT9hn1Lj6bVcTaEzJ
  (test gratuit 2 mois avec une rédaction pilote, ex. Le Progrès) ; fiche « Ligue entreprise » https://claude.ai/artifact/MLpcewGzY84vYCcwUHt81B
  (ligue privée payante pour les salariés, après les ligues entre amis ; prix indicatifs 290 € / 690 € par mois).
- Maquettes cliquables : version école https://claude.ai/artifact/Xz3yHGdhW2EG2PeZrnGiQa (celles des ligues privées, EdmN173kLG2w4NHprHYZ3A, et de leur durée, LMVm1dDWVDuygX2vDwuZXS, supprimées le 5/12 à la demande d'Eddy : les ligues sont construites ; les liens cités plus haut ne marchent plus).
