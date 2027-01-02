# Historique du projet (24/11 au 22/12/2026)

Journal complet des décisions, analyses et corrections, gardé tel quel. **Ce fichier n'est PAS la règle en vigueur** : il contient
des consignes remplacées depuis (reconstitutions 3D, actualité, extraits de vidéos…) et cite du code retiré le 22/12 (état d'avant :
commit a3e75cf). Les règles d'aujourd'hui sont dans `CLAUDE.md`. Ici, on cherche POURQUOI une règle existe (nom de la vidéo, date).

---

# Buzz Insolite (buzz-insolite)

**LANGUE OBLIGATOIRE : toujours répondre à l'auteur EN FRANÇAIS** (messages, explications, résumés, questions), sans exception, même après une reprise de conversation ou un résumé automatique (exigence de l'auteur du 27/11).

**CONSIGNE PERMANENTE DE L'AUTEUR (28/11) : les vidéos doivent être des RECONSTITUTIONS 3D PARFAITES des vrais événements, tels
qu'ils se sont déroulés.** Pour TOUT sujet (accident, crime, sauvetage, animal, sport, procès, découverte, science…) : la base
de la vidéo est une scène 3D du vrai lieu, des vrais acteurs et du vrai déroulé, fidèle aux articles (rien d'inventé, rien
d'oublié) ; cartes, chiffres, échelles, avant / après ne sont que des COMPLÉMENTS posés par-dessus ou entre deux plans 3D.
Toute nouvelle famille de sujet, tout nouveau décor ou objet sert ce but ; chaque défaut vu sur une vraie vidéo devient une règle.
**DÉCISION DE L'AUTEUR (05/12, après l'essai Nvidia : « oui vas-y »)** : la 3D reste la base des événements PHYSIQUES
(accident, incendie / explosion, catastrophe, sauvetage, crime, manifestation, animal, sport, insolite) ; les sujets SANS
action physique (procès / audition, décision, économie, techno, science, santé, record, disparition, célébrité) sont en
MOTION DESIGN PLEIN ÉCRAN (`robot/explication.py` + `robot/rendu/explication.js`, réglage `video.motion_base`) ; un texte qui
raconte un choc, un feu, une explosion garde toujours la 3D.
**DÉCISION DE L'AUTEUR (11/12, remplace les deux précédentes pour le choix du style) : la 3D SEULEMENT pour les accidents,
incendies / explosions et catastrophes naturelles quand le texte raconte l'action (`explication.FAMILLES_3D`) ; TOUT le reste
(manifestation, sport, animal, crime, sauvetage, procès, insolite…) en MOTION DESIGN plein écran. Vidéos « droit au but » :
13 à 15 phrases (62 à 70 s), accroche de 8 mots au plus.**
**CONSIGNE PERMANENTE DE L'AUTEUR (28/11, après la r7) : JAMAIS de plan serré (plan MOYEN au minimum) et JAMAIS de
micro-changements de plan.** Code du cadreur (`realisateur._plans_stables`, `_sur_la_parole`, `scenes3d.correctionDuPlan`).
**CONSIGNE PERMANENTE DE L'AUTEUR (30/11) : QUE des plans LARGES pour la reconstitution 3D**, choc, explosion et accroche
compris : `realisateur.PLANS_LARGES_SEULEMENT` (vrai) → tout plan devient « large » ou « haut » (vu d'en haut ; feu et fuite),
seuls les grands plans de catastrophe / maquette / explosion restent (`DEJA_LARGES`), 40 m au moins de ce qu'on filme ; les
côtés changent d'un plan à l'autre (`COTES`) ; un plan large sur les secours ou le bulldozer reste centré sur eux (jamais
recentré sur le brasier). Tests : `TestQueDesPlansLarges`.

Robot de vidéos TikTok « Buzz et insolite » : il repère les actualités du monde entier qui buzzent sur TikTok, écrit
une vidéo ORIGINALE sur le sujet (articles de presse + vraies images libres de droits + voix de synthèse) et la publie par Buffer.
Projet frère de `jt-auto` (@petitsdramas) et `grok-tiktok`. Le propriétaire est débutant : tout en français (code,
commentaires, commits, textes du site), explications simples, sans jargon.

## Choix du propriétaire (24/11/2026)
- **Tout gratuit** : GitHub Actions (dépôt public = minutes illimitées), IA gratuites (Mistral, Groq, Gemini, OpenRouter,
  mêmes clés que jt-auto), Piper (voix), Whisper (calage des mots), Pexels / NASA / Wikimedia (images), ffmpeg, Buffer gratuit.
  Ne jamais brancher un service payant.
- **Thème** : buzz et actualité insolite du MONDE ENTIER (demande de l'auteur du 24/11 ; avant : France et Europe). 14 comptes
  internationaux ajoutés (bbcnews, cnn, dailymail, unilad, ladbible, washingtonpost, nytimes, cbsnews, skynews, abcnews, insider,
  aljazeeraenglish, reuters, foxnews ; theguardian illisible) ; l'IA donne titres en français + `mots_cles_en` ; presse en anglais
  (`sources.bing(langue="en")`) et vidéos libres cherchées aussi en anglais ; la vidéo reste en français. Seuils du buzz : ≥ 500 000 vues, ≥ 10 000 j'aime, ≥ 1 000
  commentaires (réglables sur le site). « Rien à éviter » comme sujet, mais les règles légales restent (pas de nom de victime
  ni de mineur, présomption d'innocence, faits vérifiés) : `ecrire.REGLES_SUJET`.
- **Courtes citations des vidéos d'origine** (choix de l'auteur du 25/11, après explication des risques ; remplace « jamais
  la vidéo d'un autre compte ») : `robot/citations.py` + `principal.placer_citations`. Extraits de 10 à 15 s des vidéos
  virales d'origine du sujet (`sujet["videos"]`, les plus vues d'abord, `video.citations_nombre` 5 au plus) : un par vidéo
  d'abord, puis d'autres passages des mêmes vidéos (autorisé par l'auteur le 25/11) sans que l'ensemble repris d'une vidéo
  dépasse la MOITIÉ de sa durée (`PART_TOTALE` ; une vidéo de 24 s = 1 extrait) ; 40 % de la vidéo par extrait au plus
  (10 s au moins ; vidéo de moins de 20 s non citée), moments où l'image bouge le plus, sans chevauchement (`moments`), son d'origine coupé, vidéo montrée en ENTIER (ni recadrée
  ni floutée : logo et encadré du journaliste visibles — l'auteur demandait de les flouter : REFUSÉ, cela cache la source),
  bandeau court « @compte » sous le titre (`calque(source=)`, raccourci à la demande de l'auteur du 25/11), crédit + preuve « courte citation ». Le 1er
  extrait sur l'accroche, les autres répartis ; scène trop courte prolongée par la suivante. Pas jugés par l'IA des
  images (c'est l'événement lui-même) ; gardés par « Refaire » (images). Vidéo entière jamais gardée. Le reste de la
  vidéo : notre texte, notre voix, les images libres.
  **Toutes les sources** (demande de l'auteur du 25/11) : le relevé du buzz garde TOUTES les vidéos lues sur les 28 comptes
  (`buzz.garder_videos_lues` → `docs/donnees/videos_lues.json`, 7 jours, même sous les seuils) ; `citations.videos_du_meme_evenement`
  y prend celles du MÊME événement (2 mots en commun, puis confirmation par l'IA `CONSIGNE_MEME_EVENEMENT` ; sans IA : 3 mots),
  12 vidéos au plus. **Images fixes de l'événement** (`images_fixes`, `video.citations_photos` 3) : tirées des vidéos d'origine
  hors des extraits (les vidéos trop courtes pour un extrait d'abord), montrées en entier avec le bandeau ; placement mêlé
  (2 extraits, 1 image…). Essai CAN : Brut + franceinfo (extraits), HugoDécrypte + 20 Minutes (images fixes).
  **Maximum d'extraits + photos de presse** (demande de l'auteur du 25/11) : `video.citations_nombre` 12 (1 à 15) ; les
  extraits vidéo sont répartis sur toutes les scènes possibles (le 1er en accroche), puis les images fixes meublent les
  scènes restantes : images tirées des vidéos d'origine, puis **photos des articles** (`sources.images_de_page` : og:image,
  twitter:image, grandes photos du corps de l'article ; `citations.photos_presse` : 600 px au moins, sans doublon d'agence
  par empreinte `_empreinte`, confirmées par l'IA qui voit `CONSIGNE_PHOTOS_PRESSE` ; bandeau et crédit « Photo : média »).
  **Sous-titres sur bandeau noir** pendant une citation (style ASS « B », `montage.karaoke`) : les vidéos d'origine ont leurs
  propres sous-titres incrustés au même endroit (vidéo CAN r9 du 25/11 : 12/12 écrans de l'événement — Al Jazeera, BBC,
  franceinfo — mais « sous-titre anglais illisible ») ; ligne des crédits sur fond sombre aussi.
  **Audit de la vidéo CAN r9 (25/11, demandé par l'auteur) et corrections** : hashtags « #c #a #n #2 » (chaîne de l'IA découpée
  en lettres → `ecrire.liste_hashtags`, 3 lettres au moins) ; « président sénégalais » pour le président de la FÉDÉRATION
  laissé par un modèle 20b → `CONSIGNE_VERIF` contrôle fonctions / dates / scores / contradictions, et 2e vérification par
  un autre fournisseur si le 1er est un petit modèle ; « Imaginez… / Dis-le » → tutoiement partout ; contrôle final : 12 tours
  (56 min) et l'accroche d'Al Jazeera remplacée par une photo Wikipédia à cause des sous-titres de la vidéo d'origine → un
  extrait n'est JAMAIS remplacé pour un texte (`CONSIGNE_FINALE` : les textes de la vidéo d'origine font partie de l'image) ;
  7 extraits sur 10 d'Al Jazeera (anglais) → comptes français d'abord (`COMPTES_FR`), 3 extraits par compte au plus
  (`PARCOMPTE_MAX`) ; Brut / BFM / HugoDécrypte refusés une fois par TikTok → 3 essais simples espacés (`telecharger`, jamais
  de contournement) ; même titre jaune sur 2 écrans de suite → affiché une fois.
  Durée : le contrôle final exige 61 s au moins (TikTok paie les vidéos de PLUS d'1 minute ; texte visé 62 s). Durée TikTok : `video.duree_min` 62 s.
- **Style validé sur l'essai « 1 an sur Mars »** : voix Piper « Tom » au départ (remplacée par Kokoro, voir plus bas), pauses de 0,18 s, silences coupés ; vraie vidéo nette au milieu + la même floutée derrière ; étiquette rouge
  « INSOLITE » + gros titre jaune en haut ; sous-titres karaoké Poppins (3 mots, le mot dit en jaune et grossi à 112 %, calé
  sur la voix par Whisper « small ») ; dernier écran « ET TOI ? dis-le en commentaire » ; crédits des images en bas.
- **Publication** : les deux modes au choix (`publication.mode` : « cocher » = le propriétaire coche « À publier » ; « auto » =
  les vidéos aux faits vérifiés vont directement dans la file) ; **2 vidéos par jour** (12:30 et 19:00 par défaut).
  Boutons « Publier maintenant » (Buffer, partage immédiat). Buffer est partagé avec @petitsdramas : le compte TikTok de la
  chaîne doit être écrit dans Réglages → Publication (`publication.compte`).
- Description : texte + question + 4 à 6 hashtags (2 du sujet, 2 des vidéos virales du même sujet, les fixes de la chaîne).

## Ajouts du 24/11/2026 (l'auteur : « ajoute tout »)
- **Voix Kokoro** (`voix.KOKORO`, Apache 2.0, kokoro-onnx, modèle téléchargé une fois depuis les releases GitHub de
  kokoro-onnx) : Piper jugé « très robotique » par l'auteur. Une seule voix française (femme, `kokoro-ff_siwis`) ; 3 voix d'homme
  d'autres langues qui parlent français aussi bien comprises par Whisper (essai du 24/11) : `kokoro-pm_alex`, `kokoro-em_alex`,
  `kokoro-am_fenrir`. Piper reste au choix. Vitesse Kokoro = 0,92 / `video.vitesse`.
- **Voix choisie par l'auteur le 24/11 (après comparaison) : homme français sans accent, Chatterbox Multilingual** (Resemble AI,
  MIT ; `voix.CHATTERBOX` = "chatterbox-bernard", défaut) qui imite sons/voix/bernard.wav (14 s de LibriVox, domaine public).
  Tourne dans son propre espace Python (`robot/chatterbox_voix.py`, ~/venv-chatterbox + modèle Hugging Face en cache dans
  creer.yml, `CHATTERBOX_PYTHON`) : ses bibliothèques gêneraient les autres. ~6 s de calcul par seconde de voix ; accéléré
  ×1,15 (atempo = 0,92 / `video.vitesse`) ; phrase comprise à moins de 75 % par Whisper = refaite une fois ; Chatterbox en
  panne = Kokoro femme pour la vidéo (`voix.preparer`). Kokoro (femme) aimée aussi ; les voix Kokoro d'homme ont un accent
  (refusées par l'auteur).
- **Logo de la chaîne : A** (choix de l'auteur du 24/11, `docs/marque/logo-a.png`, dessiné par `outils/logos.py`) : photo de
  profil TikTok, et en petit (130 px, rond, liseré blanc) en haut à droite de chaque écran des vidéos (`montage.calque`,
  `LOGO_XY`). Nom « Buzz Insolite », bio et conseils : `docs/marque/LISEZMOI.md` et Réglages → 🏪 Ma chaîne.
- **Carte animée** (`robot/carte.py`, `video.carte`) : 2e écran, zoom ×1 → ×4 sur le lieu de l'actu (champ "lieu" de l'IA),
  pays en rouge sombre, épingle ; frontières Natural Earth ; lieu trouvé par Photon puis Nominatim (qui répond 629 aux serveurs
  partagés), sinon "coordonnees" données par l'IA.
- **Bande son** (`robot/sons.py`, `video.musique`, `video.bruitages`) : musique libre (sons/musique, ACE-Step Apache 2.0, humeur
  « neutre / tension / joie » choisie par l'IA) très basse et qui s'efface sous la voix ; TOUS les bruitages COUPÉS par défaut le 24/11 (15 essais écoutés, aucun retenu : `video.bruitages` false) ; woosh entre les écrans COUPÉ (l'auteur ne l'aime pas, 24/11 ;
  `video.transitions`), ding sur les chiffres, « dun dun » sur la réponse d'un vrai / faux (sons/LICENCES.md).
- **Formats** (`ecrire.FORMATS`, entrée `format` de creer.yml) : « buzz », « vrai_faux » (affirmation, compte à rebours, réponse
  VRAI ! / FAUX ! en couleur, champ "reponse" jamais retiré par la vérification), « semaine » (3 meilleurs sujets des 7 jours,
  N°3 → N°1). Création automatique : 1 vidéo sur `creation.formats.vrai_faux` (3) en vrai / faux, « semaine » le dimanche au
  dernier créneau (`publication_auto.format_auto`).
- **Statistiques** (`robot/stats.py`, stats.yml toutes les 3 h, `publication.chaine` = pseudo TikTok de la chaîne) : vues /
  j'aime / commentaires de nos vidéos retrouvées (heure ±3 h + mots de la description), meilleures heures (2 vidéos par heure
  au moins), formats, musiques, hashtags qui marchent → stats.json, onglet 📊 Stats ; `publication.heures_auto` = publier aux
  meilleures heures.

- **Voix proposées sur le site** (demande de l'auteur du 25/11) : seulement les voix non robotiques retenues — Homme
  (`qwen-bernard`, par défaut depuis le 28/11 ; `chatterbox-bernard` avant) et Femme (`kokoro-ff_siwis`). Les autres restent dans le code (secours) mais ne sont
  plus proposées.

## Contrôle qualité en 4 niveaux (demande de l'auteur du 24/11 : « comme l'autre projet », correction du seul passage fautif)
`robot/controle.py` (détail en tête du fichier) : 1. texte (`controle_texte` : faits par la 2e IA + règles, nombres en lettres
`robot/nombres.py`, durée estimée à 3,5 mots/s, seules les phrases fautives réécrites puis revérifiées) ; 2. voix (`voix.preparer` :
Whisper + voix qui traîne, phrase refaite) ; 3. images (`controle_images` : noir / flou mesurés, IA qui voit `ia.regarder_json`
Gemini → Mistral → Groq par paquets de 5 ; écran fautif = nouvelle image, sinon écran de texte) ; 4. vidéo finie
(`controle_video` : format, durée, son, écrans noirs, réécoute Whisper phrase par phrase, IA sur une image de chaque écran ;
`corriger_ecrans` + `montage.monter` qui ne refait que les écrans dont la signature a changé) ; 5. avant publication
(`verifier_et_envoyer`, `Refusee`). Bulletin + note /100 dans `controles` de chaque vidéo ; défaut grave restant = statut
« a_verifier » (jamais publiée automatiquement ; bouton « Publier quand même » = action `publier_force`).

**ZÉRO problème restant (exigence de l'auteur du 24/11)** : chaque problème reste « ouvert » dans le `Bulletin` jusqu'à ce que
la revérification du passage le trouve réglé (`ouvrir` / `fermer`, phrases repérées par `uid`) ; boucles jusqu'à zéro (texte
4 tours, images 5, vidéo finie 4 depuis le 25/11) avec une échelle de solutions dont la dernière marche à coup sûr : image → nouvelle
recherche → thème → écran de texte ; titre → raccourci → retiré ; voix → refaite → phrase simplifiée par l'IA → phrase retirée
(si la vidéo reste ≥ 62 s) ; phrase / accroche trop longue → coupée en deux ; question finale → question type ; vidéo trop
courte → phrases ajoutées, sinon sujet abandonné (LookupError). Note = 100 sans problème restant ; un contrôle impossible
(IA en panne après 3 essais espacés d'1 min) = « a_verifier ».

## Plus jamais une vidéo sans images (analyse de la vidéo des étoiles du 24/11)
Vidéo « Écoutez la naissance des étoiles ! » : 1 écran illustré sur 15, le reste en écrans de texte (fond bleu-violet), et
pourtant 100/100. Causes : l'IA des images rejetait de vraies images de nébuleuse (« ne colle pas à la phrase ») ; après 2
recherches ratées, l'échelle passait à l'écran de texte ; l'écran de texte comptait comme « réglé ». Corrections :
`CONSIGNE_IMAGES` accepte toute vraie image du sujet ou de son domaine ; `nouvelle_image` : recherche de l'IA → vraies vidéos
de l'entité → passages de réserve (`script["_reserve"]`, vidéos du sujet non utilisées) → thème (`entite_sujet`) → vraie image
d'un autre écran à un autre moment (`_image_deja_bonne`) → écran de texte seulement si la vidéo n'a AUCUNE image ;
`part_illustree` : moins de 70 % d'écrans illustrés = problème grave (« à vérifier », jamais 100/100) ; raisons de chaque
écran refusé écrites dans le journal.

- **Analyse des vidéos sans images du 24/11 au soir** (« Malaise… Macron », « Franco… », « Sénégal… », « Macron et l'A320 ») :
  faites par l'ANCIEN code (lancées avant la correction ci-dessus) ; en plus, YouTube refuse les serveurs de GitHub (« Sign in
  to confirm you're not a bot ») et seuls les 8 premiers candidats (tous YouTube) étaient essayés : PeerTube / Internet
  Archive jamais tentés. Corrigé : tous les candidats (10 essais au plus), YouTube écarté pour tout le passage dès son 1er
  refus (`images.YOUTUBE`). **Garanties** : `controle.avant_publication` refuse TOUJOURS (même « Publier quand même ») une
  vidéo avec moins de 70 % d'écrans illustrés (`ecrans_illustres` / `ecrans_total`) ; `principal.reparer_tout_de_suite` la
  refait aussitôt (images) ; la santé de la nuit refait les autres.

- **Analyse des vidéos refaites du 24/11 vers minuit** (« seulement des titres de presse ») : 1) tri par les mots trop faible
  (« can't » = « CAN », « 2025 ») → `_mots_sujet` sans nombres ni petits mots anglais (`MOTS_VIDES_EN`) + **tri des titres par
  une IA** (`filtrer_par_ia`, `CONSIGNE_TRI` : même événement / personne / lieu seulement) ; 2) PeerTube refusait (403) le
  téléchargement par yt-dlp → `telecharger_peertube` : fichier direct de l'API de l'instance, SEUL LE DÉBUT téléchargé puis
  coupé par ffmpeg (47 s de vidéo en 7 s) ; 3) titres de presse comptés comme images et recopiés → `part_illustree` ne les
  compte plus, `_image_deja_bonne` ne reprend qu'une image VALIDÉE par l'IA (`_valide`), vidéo d'abord, jamais un titre ;
  2 titres de presse au plus ; 4) mauvaise page Wikipédia (« Yosemite » pour Franco) → titre de la page vérifié.

## Composition des vidéos (demande de l'auteur du 25/11)
- **Surtout des morceaux de vraies vidéos de 5 à 10 s** : passages de 10 s (`images.PASSAGE`) ; un morceau couvre 1 ou 2
  phrases (`donner_clip` : la phrase suivante reçoit le même morceau avec `suite`, si les 2 phrases font ≤ 10,5 s estimées ;
  `montage.enchainer` fait reprendre la vidéo là où l'écran d'avant s'est arrêté). **Et des images fixes** : 1 écran sur 4
  (écrans 4, 8, 12…) prend la vraie photo Wikipédia de l'entité citée (`images.trouver_photo`), sinon une vidéo.
- **Scènes de 5 à 10 s** (demande de l'auteur du 25/11, remplace le « 1 ou 2 phrases ») : `principal.scenes_de` regroupe
  les phrases qui se suivent (3,5 mots/s) ; une scène = UN média (`donner` : 1re phrase + copies `suite` pour les autres),
  vraie vidéo qui continue (`montage.enchainer`) ou vraie photo (1 scène sur 4) ; `E["scenes"]` gardé pour les reprises.
- **Jamais de doublon** : `controle._image_deja_bonne` ne recopie plus une image ; il fait CONTINUER la scène d'avant (même
  vidéo, la suite) ou prend un passage jamais montré d'une vidéo validée (après tout ce qui a été vu de ce fichier).
- **Toutes les sources** : vidéos du sujet prises à tour de rôle dans chaque source (YouTube CC, PeerTube, Internet Archive,
  Vimeo, Commons), 5 au plus, titres copiés d'une source à l'autre essayés en dernier ; articles : 8 au plus,
  `sources.sans_doublons` (même lien, même titre ou 60 % des mots en commun = copie d'agence : le plus complet gardé),
  chaque article a sa part de place pour l'IA qui écrit (`ecrire._articles_texte`), consigne « rassemble les infos de tous
  les articles sans répéter ».
- **Bug corrigé le 25/11** : depuis l'ajout des vidéos d'entités, la recherche d'image (Wikipédia, Commons) ne se faisait plus
  que pour la DERNIÈRE phrase (boucle cassée) → écrans vides puis titres de presse. Chaque écran a de nouveau sa recherche.
- Site : le bulletin du contrôle qualité est toujours replié (demande de l'auteur du 25/11).

- **Analyse des vidéos refaites du 25/11 (0 vraie image sur 12 à 15 écrans)** : 1) les images trouvées étaient jugées
  « illisibles » sans raison connue (Wikimedia bloque le serveur de la session : pas reproductible ici) → tout fichier
  téléchargé est vérifié aussitôt (`images.lisible` : taille, page HTML, ffprobe) et jamais posé s'il est illisible ; la
  raison exacte est écrite dans le journal (`_image_de` donne l'erreur de ffmpeg) ; 2) Vimeo refuse le téléchargement sans
  compte (« only works when logged-in », même par son lecteur) → seules les vidéos dont l'auteur a permis le téléchargement
  (lien `download` de l'API officielle) sont prises (`fichier`, 300 Mo au plus) ; 3) beaucoup de sujets d'actu n'ont presque
  aucune vidéo libre de l'événement exact.

- **Cause des « image illisible » (25/11)** : la galerie Wikipédia donne souvent des PNG, enregistrés en « .jpg » ; sur les
  machines de GitHub, ffmpeg n'en tirait aucune image (sans message). `images.bonne_extension` renomme chaque fichier selon
  son VRAI contenu (PNG, JPEG, WebP, GIF, WebM, MP4). Cartes, logos, emblèmes, drapeaux, schémas de la galerie Wikipédia
  écartés (ce ne sont pas de vraies photos). YouTube mis de côté après 2 échecs quels qu'ils soient (« Video unavailable »).

- **Suite (25/11)** : même renommés, certains JPEG (CMYK…) restaient indécodables par ffmpeg → `images.photo_standard` rouvre
  CHAQUE photo avec Pillow et la réenregistre en JPEG RGB standard ; `lisible` décode vraiment une image. L'IA des images
  donne un `rapport` (exact / sujet / domaine / aucun) : seule « aucun » est refusée (un A320 en vol pour une phrase sur sa
  chaîne de montage = bon ; des chevaux pour une élève qui fait un malaise = refusé).

- **Fin des écrans vides (25/11)** : le contrôle lit les PHOTOS avec Pillow (`controle._image_de`) — ffmpeg n'en tirait
  rien sur GitHub, même d'un JPEG standard ; résultat : CAN 0 → 11 écrans sur 12, « Macron sauveur » 20/20 avec 3 vraies
  vidéos (PeerTube, Internet Archive). Une IA qui répond par une LISTE au lieu d'un objet faisait planter le contrôle des
  images (3 essais puis mode secours, vidéo « à vérifier ») → `ia._objet` range la liste sous les clés habituelles.

- **Deuxième avis (25/11)** : l'IA des images, enfin disponible, refusait encore de bonnes images (photo d'archive de l'équipe
  du Sénégal, manifestation antifasciste pour Franco) → CAN 11 → 7 écrans illustrés. `CONSIGNE_IMAGES` : archive / autre match /
  autre manifestation du même thème = « sujet » ou « domaine », doute = « domaine ». Avant l'écran de texte, `deuxieme_avis`
  remontre l'image refusée (`_rejetees`, copie `rejeteeNN-k.jpg`) avec une question large (lien même lointain) : gardée =
  `_garde_2e_avis`, plus rejugée, problème fermé.
- **IA qui voit « indisponible » (25/11)** : 3 vidéos sur 4 sans regard de l'IA (5 vidéos à la fois, Gemini en panne).
  4e fournisseur : OpenRouter, modèles gratuits qui voient les images (`_modeles_openrouter(vision=True)`) ; attente
  croissante (1, 2, 3, 4 min) ; la raison exacte est écrite dans le journal et dans le bulletin.

## Vitesse (analyse du 24/11 : vidéo GTA en 99 min, dont 86 min de voix Chatterbox)
- Voix refaite par le contrôle final : la phrase a déjà eu 2 essais à l'étape voix, donc mots simplifiés DÈS le 1er essai,
  phrase retirée au 3e (si la vidéo reste ≥ 62 s) ; avant : jusqu'à 7 essais identiques (~1 min de Chatterbox chacun).
- `CONSIGNE_FINALE` : le texte DANS l'image de fond (article, panneau) n'est pas un chevauchement ; titre déjà retiré et
  toujours un problème = l'image est changée (avant : 7 tours sans fin sur une carte « La presse en parle »).
- Contrôle final arrêté après 70 min de fabrication (2 tours au moins) : problèmes restants dans le bulletin, « à vérifier ».
- File commune : 5 vidéos en même temps au plus (`creation.paralleles`) ; les autres attendent leur tour ; le site affiche
  l'heure de fin prévue de chaque vidéo (`heuresDeFin` : temps restant, ou première place libérée + durée moyenne réelle).

## Barres fantômes (bug du 25/11 : « 11 vidéos en fabrication » pour 4 réelles)
Une fabrication ANNULÉE (ou tuée par GitHub) n'appelait jamais `avancement.finir` : sa barre restait « en_cours » jusqu'à
30 min sur le site. Corrigé : le site ne garde une barre « en cours » que si sa tâche GitHub tourne vraiment
(`tachesActives` : runs in_progress / queued de creer.yml) ; creer.yml a une étape `if: cancelled()` qui marque la barre
« annulee » (`python -m robot.avancement --annuler`), effacée au bout d'1 min.

## Améliorations choisies le 25/11 (liste de 30 : n° 1 à 6, 9, 10, 12, 13, 16, 17, 18, 21, 23, 25, 26, 27)
- **1. Moments forts** (`citations.notes_ia`, `CONSIGNE_MOMENTS`) : l'IA qui voit note 10 images de chaque vidéo d'origine
  (10 = l'action de l'événement, 0 = présentateur, plateau, titre) ; `moments(notes=)` choisit les passages les mieux notés,
  puis les changements de plan ; images fixes prises aux instants les mieux notés.
- **3. Coupes sur les plans** (`vision.scenes` : PySceneDetect, sinon ffmpeg ; `vision.caler_sur_plans`) : un extrait
  commence au début d'un plan et finit à la fin d'un plan (10 s au moins).
- **2. Recadrage sur les visages** (`vision.centre_visages`, OpenCV YuNet ; `montage.centre_cadrage` → `media["cx"]`) : vidéo
  ou photo HORIZONTALE recadrée sur le plus grand visage au lieu du milieu (MediaPipe récent ne détecte plus les visages sans
  modèle à part).
- **4. Photos agrandies** (`vision.agrandir`, OpenCV dnn_superres FSRCNN ×2, 0,3 s) : toute photo de moins de 1000 px, dans
  `images.photo_standard` (Real-ESRGAN demande une carte graphique). OpenCV 4 obligatoire (`opencv-contrib-python-headless<5` :
  OpenCV 5 ne lit plus les modèles .pb). Modèles en cache `~/.cache/buzz-modeles` (creer.yml). PySceneDetect est installé
  SANS ses dépendances (`--no-deps`, creer.yml / essai.yml) : il réclame `opencv-python` (OpenCV 5) qui écrasait l'OpenCV 4
  (essai de la nuit du 25/11 : « agrandissement impossible ») ; Dependabot ignore OpenCV 5. Les tests tournent toujours
  SANS `GITHUB_ACTIONS` (tests.yml, essai de la nuit) : sinon ils tentent d'envoyer sur GitHub (échec sur les PR de Dependabot).

- **5. Voix plus vivante** (`voix.emotion` → « exaggeration » de Chatterbox) : accroche 0,7, phrase qui s'exclame ou
  questionne 0,62, explications 0,5 (la voix choisie). **10. Tous les cœurs** (`voix.processus_voix`, `_chatterbox`) : les
  phrases sont réparties entre plusieurs calculs Chatterbox EN MÊME TEMPS (un par paire de cœurs ; `CHATTERBOX_PROCESSUS`,
  `CHATTERBOX_COEURS`), longues phrases réparties équitablement.
- **6. Orthographe** (`robot/langue.py`, LanguageTool public sans clé) : fautes de frappe évidentes corrigées directement,
  accords / conjugaisons corrigés par l'IA avec les remarques (la 1re suggestion de LanguageTool est parfois fausse) ; noms
  propres jamais touchés ; à la fin de l'étape « texte ».
- **9. Musiques** (`robot/musiques.py`, workflow « Musiques libres » à lancer à la main) : Openverse (API sans clé, licence
  CC0 seulement, surtout Freesound ; FreePD a fermé en 2025), 5 par ambiance, 40 s à 5 min, sans voix ni bruitage
  → `sons/musique/<ambiance>_ov_*.mp3` + `catalogue.json` (auteur, page, tempo mesuré) ; `sons.musique` choisit l'ambiance PUIS le rythme
  (`TEMPOS`) ; 2 ambiances de plus pour l'IA : « epique » et « emotion ».

- **12. uv** (astral-sh/setup-uv) dans tous les workflows : `uv pip install --system …`, pip en secours (`|| pip install …`) ;
  l'espace à part de Chatterbox garde pip (en cache). **13. Contrôle final** : 4 tours au plus (avant 12), et à partir du
  2e tour l'IA ne revoit que les écrans REFAITS (`controle_video(seulement=)`, comparaison des signatures `_sig`).

- **16. Essai de la nuit** (`robot/essai_nuit.py`, essai.yml à 01 h 47 UTC) : tests du code, voix d'homme (1 phrase),
  Whisper, téléchargement TikTok, OpenCV, LanguageTool, IA qui écrit, IA qui voit — sans publier ni ajouter de vidéo ;
  résultat `sante.json` → `essai_nuit` (onglet Santé), panne écrite dans le journal.
- **17. Versions figées** : `requirements.txt` (OpenCV, scenedetect… à la version essayée) + `.github/dependabot.yml`
  (chaque lundi, mises à jour proposées en « pull request », testées par tests.yml avant fusion par l'auteur ; yt-dlp
  toujours en dernière version, exprès).
- **18. Quotas des IA** (`ia.QUOTAS` : appels, refus 429, erreurs, restes annoncés par les en-têtes x-ratelimit) → fiche de
  chaque vidéo (`ia_quotas`) → `sante.quotas_ia` (24 h) → onglet Santé (🟠 = plus de 30 % de refus).

- **21. Tendances Google** (`sources.tendances_google` : flux officiel « Daily Search Trends » FR / US / GB, sans clé ;
  pytrends trop souvent refusé ; `en_tendance` : 2 mots en commun) : un sujet qui monte AUSSI sur Google a son score × 1,5
  et le badge 🔎 sur le site.
- **23. Séries** (`publication_auto.SERIES`, `serie_du_jour`, réglage `creation.series`) : 1re vidéo du lundi = « LE
  CHIFFRE DU LUNDI » (format chiffre), du vendredi = « VRAI OU FAUX DU VENDREDI » ; étiquette rouge à la place
  d'« INSOLITE » (`script["etiquette"]`) et hashtag de la série en tête.
- **25. Vidéos retirées** (`stats.main`) : une vidéo publiée vue en ligne puis disparue de la chaîne = 🚨 dans le journal,
  `retiree_le`, et les comptes cités dedans mis de côté 30 jours pour les extraits (`video.sources_a_risque`,
  `citations.videos_du_meme_evenement`).
- **26. gitleaks 8.30.0** (secrets.yml, empreinte vérifiée, `--redact`, `.gitleaks.toml` : règles habituelles + noms des
  secrets du robot) à chaque envoi ; à la main = tout l'historique (vérifié propre le 25/11).
- **27. Étiquette IA** : déjà en place (Buffer `isAiGenerated`, sinon mention écrite + alerte) ; badge sur le site
  (« 🤖 étiquette IA cochée » / « ⚠️ à cocher »).

- **Refaire le texte garde les extraits** (vidéo CAN r10 du 25/11 : texte corrigé mais extraits BBC / franceinfo perdus,
  remplacés par une statue, des timbres moldaves et des écrans de texte) : `refaire.preparer` (texte) range les extraits de
  l'ancienne version dans `script["_citations_reserve"]` ; `placer_citations` les repose d'abord sur les phrases nouvelles,
  puis complète par de nouveaux extraits (il ne s'arrête plus dès qu'un extrait existe déjà).
- **AUCUN extrait perdu** (exigence de l'auteur du 25/11) : chaque extrait vidéo trouvé est noté (`script["_citations_toutes"]`,
  archivé avec ses fichiers pour « Refaire ») ; étape « extraits » après le contrôle final : `controle.extraits_perdus` (extrait
  trouvé mais plus à l'écran alors qu'un écran montre autre chose) → `reposer_extraits` (écran de texte d'abord, puis titre
  de presse, puis photo / vidéo qui n'est pas de l'événement ; jamais la carte ni la question) → vidéo remontée, revérifiée
  (2 tours). Il en reste = problème GRAVE (« à vérifier ») et `avant_publication` refuse TOUJOURS (même « Publier quand
  même ») ; `extraits_perdus` dans la fiche, badge sur le site.
- **Règles de chaque vidéo** (`robot/regles.py`, étape « regles » après « extraits ») : extraits perdus, écran sans image,
  même passage deux fois, plus d'1 minute, 70 % illustrés, hashtags (3 à 10, mots entiers), tutoiement (citations entre
  guillemets exclues), dates / années présentes dans les articles (sinon corrigées par l'IA, ou l'année douteuse retirée),
  question finale, description. `reparer` ne corrige QUE les passages fautifs (voix refaite pour ces phrases seulement,
  seuls ces écrans remontés), puis TOUT est revérifié (2 tours) ; il reste une règle = grave, `regles_non_respectees`,
  jamais publiée (`avant_publication`), badge 📏 sur le site.
- **Caractères que la police n'a pas** (vidéo CAN r11 du 25/11, 100/100 mais « 1☒0 » sur 4 écrans : tiret insécable U+2011
  écrit par l'IA, absent de Poppins) : `montage.affichable` / `REMPLACER` (tirets ‐ ‑ ‒ − → « - », trait d'union conditionnel
  retiré) à TOUT texte dessiné (titres, sous-titres, crédits), `ecrire.normaliser` nettoie le texte de l'IA à la source,
  règle « caracteres » (regles.py) et rejeu (« 1‑0 » → « 1-0 »).
- **Analyse de la vidéo CAN r12 (25/11, 100/100) et corrections pour les suivantes** : accroche sur un homme de dos sur une
  plage → l'extrait le MIEUX NOTÉ par l'IA ouvre la vidéo (`note_ia` de chaque extrait, `_note_fenetre`) ; extraits d'un même
  compte collés → espacés (`placer_citations`) ; « 1-0 » redit dans 3 phrases et phrase administrative (« cette sanction a
  été prise, invoquant les articles… ») → consignes d'écriture et de vérification (un chiffre dit UNE fois, phrases simples) ;
  accroche « TAS REND LA VICTOIRE » → jamais de sigle dans l'accroche ; question avec tiret insécable → `affichable` sur la
  question et la description ; `categorie` vide → « actualite » par défaut. Non corrigé (choix) : nos sous-titres sur
  bandeau noir peuvent tomber près des sous-titres de la vidéo d'origine (leur place change d'un média à l'autre).
- **Analyse des vidéos du 25/11 après-midi** (CAN r13, Seattle, marées) et nouvelles règles : phrase absurde « 18 7 18 »
  (simplification de l'IA acceptée sans contrôle) → `controle.simplification_valable` / `phrase_absurde` + règle (phrase
  retirée) ; unités anglaises « 2,8 ft », « 20-30 ft », « 2,9 pieds » → règle « unites » (`regles.convertir_unites` :
  pieds, miles, livres, pouces, mph → m, km, kg, cm, km/h, sans IA) ; gros titres en anglais ou hors sujet (« CLOSED BEACHES »,
  « 10 SAILS ») → règle « titre » (`titre_hors_phrase` : chaque mot du titre doit être dans la phrase dite, sinon titre
  retiré) ; accroche « VAGUES MORTELLES EN COASTE » → règle « accroche » (LanguageTool, sinon les 4 premiers mots du titre) ;
  même photo de presse sur 3 écrans de suite → une image FIXE ne couvre qu'une phrase, les suivantes prennent d'autres
  images de l'événement. Vidéo Seattle : excellente (14/14 écrans de l'arrestation). Non corrigé : un nom en titre
  (« BOB FERGUSON ») peut s'afficher sur le visage d'une autre personne de l'extrait.
- **Problème d'une phrase retirée** (vidéo CAN r14 du 25/11 : la règle a retiré « 18 7 18 », mais son problème de voix
  restait ouvert → « à vérifier » à tort) : à la fin de l'étape « regles », tout problème ouvert dont la phrase n'existe plus
  est clos (« phrase retirée »).
- **Rejeu d'une vraie vidéo** (`tests/test_rejeu.py`, données réelles de la CAN r10 dans `tests/donnees/rejeu_can`, sans
  réseau ni IA, ~50 s, à chaque envoi) : les règles trouvent les défauts réels, la réparation ne touche que les passages
  fautifs, refaire le texte ne perd aucun extrait, le montage ne refait que les écrans changés. Il a trouvé dès sa 1re
  exécution 2 vrais défauts : son silencieux qui faisait planter le réglage du volume (`sons.niveau`), image sans crédit
  qui faisait planter le montage. **Toute modification doit garder ce rejeu au vert.**
- **Pas de déguisement en navigateur** (demande de l'auteur du 25/11, refusée) : les téléchargements d'extraits ne se font
  jamais passer pour Chrome quand TikTok refuse (contournement d'une protection anti-robots) ; simples nouveaux essais.

## Crédits des IA vérifiés AVANT chaque création (demande de l'auteur du 25/11, vidéos à 0/100)
Cause : 5 vidéos lancées en même temps à 16 h 30 → Mistral « You need a subscription » (402) à CHAQUE appel (111 essais perdus
par vidéo), OpenRouter « free-models-per-day », Groq et Gemini saturées → textes écrits / vérifiés par de petites IA de secours,
« phrases » qui n'étaient que des nombres (« 74 », « 2 », « 2026 », ajoutées par la réécriture pour allonger le texte), titres
en anglais, vidéos de 45 à 59 s. Corrections :
- `robot/credits.py` : `verifier()` essaie chaque IA (petite question texte, puis petite image) → il faut 2 IA qui écrivent
  (une écrit, une AUTRE vérifie) + 1 IA qui voit, et au plus `MAX_EN_MEME_TEMPS` (2) vidéos en fabrication ; raison lisible
  (abonnement nécessaire, limite du jour, trop de demandes). Job « plan » de creer.yml (clés des IA + GH_TOKEN) : pas bon =
  `mettre_en_attente` (garde.json → `en_attente`, une entrée par vidéo), aucune machine (`if: plan != '[]'`) ; une série
  plus grande que les places libres part en partie, le reste attend. Garde (toutes les 15 min, clés des IA) :
  `relancer_attente` lance la plus ancienne dès que la vérification passe (une par passage) ; créneaux automatiques vérifiés
  aussi. Site : « ⏸️ N création(s) en attente des IA gratuites » dans le cadre d'avancement.
- `ia._mort` : 401 / 402 / 403, « per-day », « billing », « subscription » = fournisseur entier mis de côté pour le passage.
- Phrases ajoutées ou réécrites par l'IA (`controle_texte`, allongement) et texte de l'IA (`ecrire.normaliser`) : jamais une
  phrase absurde (nombre seul), 5 vrais mots au moins pour un ajout.
- Règle « texte_non_verifie » : faits non vérifiés par une 2e IA (IA saturées) = revérifiés, sinon jamais publiée.
- LanguageTool ne touche JAMAIS une citation entre guillemets (« racli » devenu « racle » dans la vidéo GTA).
- Unités : « 30 pieds, soit 9 mètres » → « 9 mètres » (plus « 9 m, soit 9 mètres »).

## Prononciation des voix homme et femme (demande de l'auteur du 25/11, points 1, 2, 3, 4, 6)
`robot/prononciation.py`, appliqué JUSTE avant la voix (Chatterbox et Kokoro, `voix._preparer` ; les sous-titres restent bien
écrits ; la clé de la mémoire des voix suit le texte DIT : un mot corrigé = phrase redite) :
- 4. `mise_en_forme` : M. / Mme / n° / 1er / 2e, %, €, $, km/h, °C, &, vs, etc., heures (18h30) ; sigles épelés à la française
  (« ICE » → « i cé eu ») sauf `COMME_UN_MOT` (NASA, OTAN, FIFA, CAF…) ; chiffres romains laissés.
- 1. dictionnaire `docs/donnees/prononciation.json` (+ `BASE`) : mot → comment le dire ; 3. l'auteur ajoute / retire un
  mot sur le site (Réglages → 🗣️ Prononciation, ordre `prononciation`), ses mots (✍️) passent avant ceux du robot (🤖).
- 2. apprentissage : phrase mal comprise par Whisper (< 75 %) → `candidats` (noms propres, sigles, mots à l'allure
  étrangère, jamais un mot français courant) → `respeller` (IA aidée par 6. eSpeak-NG, déjà installé avec Kokoro :
  espeakng-loader + phonemizer ; secours `ipa_vers_francais`) → phrase redite ; gardé pour les vidéos suivantes
  (`enregistrer_appris`) seulement si la phrase est alors bien comprise.
- Mistral (25/11 au soir) : la nouvelle clé répond encore « You need a subscription » (402) : il faut ACTIVER le plan
  gratuit dans la console Mistral (une nouvelle clé ne suffit pas). Créations : doublons entre attente et santé évités
  (`sante.deja_en_refaire` lit aussi `en_attente`, `mettre_en_attente` sans doublon, refaire d'une vidéo disparue oublié).

## Boutons des vidéos (demande de l'auteur du 25/11 : « comme l'autre projet », jt-auto)
Interrupteurs `boutonsVideo` / `bascule` (classe `.btn.bascule`) : VIDES tant qu'ils ne sont pas activés (« ☐ À publier »,
« ☐ Écarter », « 🚀 Publier maintenant »), COLORÉS seulement une fois activés (« ✅ À publier · n° k dans la file » vert,
« 🛑 Écartée (toucher pour annuler) » rouge, « 📤 Publiée · date » bleu) ; toucher un interrupteur activé l'annule
(`retirer`). Juste après un appui : « ⏳ … » clignotant (`enAttente`, `envoyerBascule`) jusqu'à la confirmation du robot
(site relu à 20, 45, 75 et 120 s ; `oublierAttentes`), retour à l'état d'avant si l'ordre est refusé.

## Avancement en direct (demande de l'auteur du 25/11 : « mis à jour bien plus rapidement »)
Robot : envoi toutes les 5 s au plus (`avancement.INTERVALLE`) + signe de vie toutes les 15 s même au milieu d'une longue
étape (`_lancer_battement`, fil discret : temps écoulé et fin prévue à jour). Site : relecture toutes les 5 s pendant une
fabrication, 30 s sinon (une vidéo lancée ailleurs apparaît seule), 60 s onglet caché ; seuls les fichiers dont l'empreinte
`sha` a changé sont retéléchargés (`avCache`), tâches GitHub relues toutes les 30 s (`avTaches`) ; « mis à jour il y a X s ».

## Avancement de la recherche de sujets (04/12, l'auteur : « je ne sais pas si la recherche s'est lancée »)
Onglet Buzz, sous « Chercher maintenant » (`suivreBuzz`, cadre `#buzz-av`) : le site lit les tâches « Buzz du moment »
(buzz.yml) de GitHub : demandée / en attente d'une machine / en cours (temps écoulé, barre d'après la durée médiane des
dernières recherches, étape en cours, fin prévue) / terminée (nombre de sujets, données rechargées) ou en échec ; relu
toutes les 8 s pendant une recherche, 45 s sinon. Ordre `menage_releases` (commande.yml) : supprime les fichiers vidéo
(Releases v-… et rendu-…) qui ne sont plus sur le site (site remis à zéro le 04/12).

## Créations coupées par GitHub (04/12, l'auteur : « 2 vidéos sur 3 annulées, ça ne doit plus arriver »)
Cause : 4 créations sur 5 arrêtées par GitHub pendant la VOIX (« The runner has received a shutdown signal ») = mémoire
pleine. Mesuré ici (4 cœurs, 16 Go comme GitHub) : deux calculs Qwen3 en même temps montent à 12-14 Go et la machine tue
le calcul. Corrigé : `voix.processus_voix(n, moteur)` ne lance pas plus de calculs que la mémoire libre n'en permet
(`MEMOIRE_VOIX` : Qwen3 8 Go, Chatterbox 5 Go, + `MEMOIRE_RESTE` 4 Go ; Qwen3 = 1 calcul sur 4 cœurs), mémoire rendue après
chaque phrase (`qwen_voix._liberer`), swap de 12 Go dans creer.yml et mémoire utilisée écrite chaque minute dans le journal
de la tâche (« 🧠 »). Et si une machine est quand même coupée : la garde (toutes les 15 min) la retrouve
(`publication_auto.creations_coupees` : tâches creer.yml en échec / annulées des 6 dernières heures ; demande retrouvée par
`demande_de` d'après le titre de la tâche et le nom de la machine « creer (1, id) ») et la REMET DANS LA FILE D'ATTENTE
(`reprendre_coupees` → garde.json « en_attente », partie ensuite une à la fois par `relancer_attente`) ; 2 reprises au plus
par sujet (`REPRISES_MAX`, « reprises » dans garde.json), jamais un sujet déjà mis en vidéo. Sujet écrit à la main : texte
inconnu, pas de reprise. Sujet fusionné par une nouvelle recherche (nouveau titre = nouvel identifiant : la reprise de Nvidia du 04/12 a fini en « Aucun sujet à traiter ») : `buzz.sans_doublons` garde l'ancien identifiant dans « alias », lu par `principal.choisir_sujets` ; sujet disparu sans trace = pas de reprise, un mot dans le journal. Tests : `TestReprisesDesCreationsCoupees`, `TestVoixSelonLaMemoire`.
**File qui s'enchaîne tout de suite** (04/12, l'auteur : « la vidéo en attente ne démarre pas ») : avant, la file n'avançait qu'au
passage de la garde (toutes les 15 min) et d'UNE vidéo par passage. Maintenant `relancer_attente` lance autant de vidéos que
de places libres (`a_lancer`, `credits.places()`, 2 en même temps au plus) et chaque machine de creer.yml relance la garde en
finissant (étape `if: always()`) : la suivante part dès qu'une place se libère. Test : `TestFileDAttente`.

## Plus de sujets en double, un relevé par jour (04/12, l'auteur : « les mêmes sujets en double, triple, quadruple »)
Cause : l'IA du buzz redonnait le même événement sous un autre titre ; l'identifiant vient du titre et les doublons n'étaient
repérés que par 60 % de mots communs. Maintenant : 1) l'IA reçoit les sujets DÉJÀ sur le site (4 derniers jours) et répond
« deja » : le sujet garde son identifiant et son titre (`grouper(connus=)`) ; 2) une même vidéo TikTok dans deux sujets = même
sujet (`meme_evenement`) ; 3) une 2e IA relit toute la liste et regroupe les sujets du même événement (`doublons_par_ia`,
`CONSIGNE_DOUBLONS`) ; le sujet le plus ANCIEN (ou déjà traité) garde son titre, les autres deviennent ses `alias`
(`absorber`). Relevé : une fois par jour à 6 h (Paris), lancé par le métronome ; le cron de buzz.yml (6 h 47) n'est qu'un
secours qui ne fait rien si le relevé du jour est déjà fait (`releve_du_jour_a_faire`). « Chercher maintenant » reste possible.
Tests : `TestBuzz` (doublons, alias, un relevé par jour).

## Nouveau site (04/12, l'auteur : « plus épuré, plus facile, plus moderne », PC et téléphone)
`docs/index.html` : fond bleu nuit, rouge et jaune ; téléphone = 4 onglets en bas (Sujets, Vidéos, Créer, Plus), ordinateur =
colonne à gauche et cartes sur plusieurs colonnes. « Plus » regroupe Publication, Stats, Santé, Journal, Réglages (bouton
« ‹ Plus » pour revenir). Carte d'un sujet : titre, 3 chiffres, « Créer la vidéo » ; résumé, sources et « Ignorer » repliés.
Carte d'une vidéo : grande miniature (note et durée dessus), « ✅ Valider » / « 🔁 À refaire », le reste dans « Plus
d'options ». Créer : boutons 1 à 5, formats en cartes, heure de fin estimée, un grand bouton. Tous les identifiants utilisés
par le code sont gardés. Lecteur TikTok renommé `#lecteur-tt` (il avait le même identifiant que la fenêtre vidéo).

## Liens des vidéos d'origine (24/11 : « vidéo indisponible » sur TikTok)
Les liens étaient bons (34/34 vérifiés) : TikTok affiche « vidéo indisponible » sur téléphone hors de l'appli, sans compte,
ou pour une vidéo supprimée / réservée aux adultes. Le site ouvre maintenant la vidéo dans le LECTEUR OFFICIEL de TikTok
(`player/v1/<id>`, fenêtre `#lecteur`, sans appli ni compte), lien direct « Ouvrir dans TikTok » en secours ;
`buzz.verifier_liens` (chaque relevé, anciens sujets compris) : oEmbed 400/403/404 = `indisponible` (lien retiré), pseudo
de l'auteur corrigé. Une vidéo réservée aux adultes reste impossible à voir sans compte TikTok.

## Vitesse, suite (demande de l'auteur du 24/11)
- Calage des mots : Whisper de **Groq** d'abord (`voix._groq_mots`, whisper-large-v3-turbo, clé GROQ_API_KEY), Whisper local
  si Groq refuse (3 refus = local pour le reste du passage).
- **Mémoire des voix** (`voix.preparer(memoire=)`, dossier `memoire_voix` de la vidéo) : une phrase déjà dite à l'identique ET
  réussie n'est jamais refaite ; une phrase jugée mauvaise est oubliée (`voix.oublier`) avant d'être refaite.
- **Voix et images en même temps** (fil `fil_images` dans `fabriquer`) ; médias pris par les autres vidéos en construction
  écartés (`avancement.publier_medias` / `medias_des_autres`) : jamais deux vidéos avec les mêmes passages.
- **File après le texte** : toutes les machines d'une série démarrent (articles + texte), `attendre_son_tour` (champ `file` :
  attente / active) limite la partie lourde à `creation.paralleles` (5 par défaut) vidéos en même temps.
- Caches GitHub (pip, ffmpeg, voix, Whisper, Chatterbox) : **tout nouvel outil lourd doit avoir son cache** dans creer.yml.

## Qualité, suite (demande de l'auteur du 24/11)
- Son : -14 LUFS en DEUX passages (`sons.niveau`, mesure puis réglage linéaire) ; une seule musique par vidéo (`_musique`).
- **Coupes sur le rythme** : `sons.battements` (tempo par autocorrélation, temps et demi-temps) + `sons.caler_pauses` : le
  silence après chaque phrase (0,08 à 0,45 s, `p["_pause"]`) fait tomber l'écran suivant sur un temps de la musique.
- **Zones libres de TikTok** (`montage.ZONE_*`, `MARGE_COTES`) : logo et étiquette sous la loupe (y ≥ 160), textes à 130 px des
  bords, sous-titres au-dessus de la description (y < 1540), crédits juste sous les sous-titres (visibles : licences CC BY).
- **Accroche** (`principal.accroche`) : le 1er écran prend une vraie vidéo s'il n'en a pas. **Couverture** (`couverture_ms`,
  `thumbnailOffset` de Buffer) : 1er écran avec vraie image + gros titre. **Sources** : « Sources : … » sur le dernier écran
  (`sources_ecran`) et dans la description, avec les crédits des images (`publier.texte`).

## Thèmes, formats, sujets déjà traités (demande de l'auteur du 24/11)
- L'IA du buzz donne `categorie` (faits_divers, animaux, insolite…) et `ville_france` ; stats.json → `categories` ;
  `buzz.facteur_categorie` : score × (vues médianes du thème ÷ vues médianes de la chaîne), entre 0,6 et 1,8.
- Nouveaux formats (`ecrire.FORMATS`) : « chiffre » (le chiffre fou du jour), « monde60 » (4 actus du jour, `sujet_monde60`,
  samedi soir en automatique), « region » (près de chez toi : sujets avec `ville_france` d'abord). `MULTI` = formats à
  plusieurs sujets. Rotation automatique `publication_auto.format_auto` : vrai_faux 1/3, chiffre 1/5, region 1/7.
- `principal.deja_traite` : jamais un sujet mis en vidéo ces 7 derniers jours (même id ou `buzz.meme_sujet`).

## Refaire en corrigeant (demande de l'auteur du 24/11 : « ne pas recréer à l'identique une vidéo qui a un problème »)
`robot/refaire.py` + `principal.refaire_video` (creer.yml : entrées `refaire`, `etape`, `remarque` ; site : « 🔁 Refaire en
corrigeant » sur chaque vidéo). Chaque création range `travail-<id>.tar.gz` dans sa Release (texte complet, articles,
bulletin, `memoire_voix`, images et passages ; images non gardées au-delà de 400 Mo). Étapes : images (écrans du bulletin ou
« écran 3, 5 » de la remarque, sinon tous ; anciennes images INTERDITES via `deja`), voix (phrases signalées simplifiées,
sinon nouvelle prise ; mémoire oubliée), texte (`ecrire.refaire_texte` avec problèmes + remarque, phrases inchangées gardent
voix et image, contrôle des faits refait), tout (version nouvelle, autres images), auto (`etape_auto` d'après le bulletin).
Nouvel id `<id>-r<n>` qui remplace l'ancien dans file.json (ancienne Release supprimée).

## Santé du robot et réparations automatiques (demande de l'auteur du 24/11 : « s'autorépare sans mon aide »)
`robot/sante.py` (sante.yml : chaque nuit 03 h 17 UTC + bouton « 🩺 Vérifier maintenant » ; onglet 🩺 Santé, sante.json) :
IA, sources de vidéos libres, presse, Buffer, comptes TikTok, créations des 24 h, durée moyenne de chaque étape (`durees` de
chaque vidéo). Répare seul : comptes muets 3 contrôles de suite → pause 7 jours (`buzz.en_pause`) ; sujets réservés > 6 h ou en
échec → remis en jeu (échec : une fois) ; vidéos non publiées « à vérifier » ou dont l'IA trouve ≥ 2 images hors sujet sur 8
(`audit_video`) → REFAITES en corrigeant (`gh workflow run creer.yml -f refaire=…`), 2 fois au plus par vidéo, 3 par nuit.

## Vraies images du sujet (demande de l'auteur du 24/11 : « pas de bouts de vidéos au hasard pour meubler »)
Les vidéos des JT et agences (BFM, TF1, AFP…) ne sont JAMAIS reprises (droits, TikTok les reconnaît). À la place :
champ "entite" de chaque phrase (titre de l'article Wikipédia de la personne / du lieu / de l'objet) → `images.wikipedia_media`
(galerie de l'article Wikipédia FR, qui n'accepte que des images libres ; pauses si 429) ; écrans « LA PRESSE EN PARLE »
(`images.carte_presse` : vrai titre + nom du média, 3 au plus, sur les écrans restés sans vraie image) ; NASA / Wikimedia ;
banques d'images génériques (Pixabay, Pexels) COUPÉES (`video.images_generiques` false) ; sinon écran de texte.
L'IA qui contrôle les images refuse une image générique sans rapport réel.

## Sujets riches et vraies vidéos du sujet (demande de l'auteur du 24/11)
- **Seulement des sujets sans problème** : avant de commencer une vidéo, `principal.creer` lit les articles
  (`sources.chercher_large`, jusqu'à 6 articles) et exige `sources.assez_riche` : 3 médias DIFFÉRENTS avec un vrai article
  (≥ 600 caractères, hors Google / Wikipédia / descriptions TikTok) et 5 000 caractères en tout. Sinon le sujet n'est pas
  commencé (statut `sans_source`, « Pas assez d'articles ») et le suivant est pris ; si aucun ne passe, le plus riche est fait
  quand même. Les articles lus sont gardés (étape « articles » déjà faite) et réunis dans UNE vidéo.
- Scan du buzz : `s["medias"]` = nombre de médias qui en parlent (`sources.nombre_de_medias`, Bing) ; moins de 3 = score ÷ 4 ;
  affiché sur la carte du sujet (📰).
- **Vraies vidéos du sujet** (`images.videos_du_sujet`, `SOURCES_VIDEO`) : vidéos publiées par leur auteur sous licence libre
  permettant l'usage commercial et le montage (`licence_ok` : CC BY, CC BY-SA, CC0, domaine public ; jamais NC ni ND) sur
  YouTube (filtre CC + licence relue), PeerTube (Sepia Search), Internet Archive, Vimeo (clé gratuite facultative
  `VIMEO_TOKEN`, filtres CC-BY / CC-BY-SA / CC0) et Wikimedia Commons ; Dailymotion, Rumble, TikTok, Instagram : aucune
  licence libre possible, jamais repris ; au moins 2 mots du sujet
  dans le titre ; télés / agences / médias écartés par le nom (`MEDIAS_INTERDITS`). **Aucun refus pour un logo visible** (choix de l'auteur du
  24/11, après l'avertissement : une vidéo PeerTube « CC BY » de l'essai était un reportage France 24 remis en ligne ; ni
  contrôle des logos sur les vidéos, ni dans le contrôle des images). Découpées en passages de 6 s (`debut`),
  alternés entre vidéos, utilisées en PREMIER sur les écrans, crédit « Vidéo : auteur (source, licence) ».
  Ensuite, pour les écrans restants : vidéos libres de CHAQUE `entite` citée (6 au plus, `entites_faites`, `prefixe`, `deja` :
  jamais deux fois la même vidéo). Photos Wikipédia / Commons seulement en dernier recours (choix de l'auteur du 24/11 : des
  bouts de vraies vidéos collés l'un après l'autre).
- **Jamais repris** : vidéos TikTok et Instagram d'autres comptes (droits de leurs auteurs, contenu « non original » pour
  TikTok), vidéos des médias même citées (la courte citation ne couvre pas une vidéo qui illustre sans analyser). yt-dlp + deno
  installés dans creer.yml. YouTube qui refuse le serveur (429, « Sign in ») = on s'en passe, sans contournement. Les vidéos
  des JT et agences (droits réservés) restent interdites, même si elles sont dans l'article.

## Plusieurs machines en même temps (demande de l'auteur du 24/11)
creer.yml : job « plan » (`principal.planifier` : un sujet + des réserves PAR machine, réservés « en_cours » avec `reserve_le`,
libres de nouveau après 3 h ; réserves non utilisées rendues à la fin de `creer`) puis job « creer » en matrice (une vidéo par
machine, `MACHINE` = n°, `max-parallel` = `creation.paralleles`, 3 par défaut, 1 à 5 ; `fail-fast: false`). Identifiant de
vidéo suffixé par le n° de machine. Avancement : un fichier par machine `av-<run>-<machine>.json` sur la branche « avancement »
(`avancement._pousser` garde ceux des autres machines < 2 h) ; le site affiche une barre par vidéo.

**File d'attente commune** (demande de l'auteur du 24/11) : `avancement.attendre_son_tour` au début de chaque machine (toutes
séries confondues) : au plus `creation.paralleles` vidéos en même temps ; les autres s'inscrivent « en_attente » (heure de la
demande) sur la branche avancement et partent dans l'ordre (revérifié toutes les 30 s) ; machine muette 30 min (en cours) ou
3 min (en attente) = plantée, ignorée ; départ forcé après 200 min (job de 350 min). Le site affiche la file.

**Toujours 5 sujets** (demande de l'auteur du 24/11) : si les seuils en donnent moins, `buzz.relever` complète avec les vidéos
récentes les plus vues juste en dessous (« sous_seuils », score divisé par 2) ; doublons fusionnés (`buzz.sans_doublons`,
`meme_sujet` : 60 % des mots en commun) ; onglet Buzz : « 🏆 Les 5 sujets qui buzzent le plus » toujours visible (statut affiché).

## Analyse des erreurs du 24/11 (demande de l'auteur) et corrections
- Sujet abandonné « 8 phrases vérifiées » : la 2e IA retirait tout ce qui n'était pas mot pour mot dans les articles, et chaque
  revérification de TOUT le texte retirait d'autres phrases → `ecrire.verifier` CORRIGE (retire seulement si impossible),
  accepte transitions / questions / contexte évident, et `seulement=` : après une réécriture, seules les phrases nouvelles
  sont jugées ; 3 allers-retours « compléter puis vérifier » avant d'abandonner (`principal.fabriquer`).
- Plantage du contrôle des images (image d'une vidéo trop courte) → `controle._image_de` lit la 1re image, sinon écran fautif.
- Erreurs absentes du journal du site (effacées par le retour à la version en ligne) → `commun.A_ENVOYER` + `rejouer_journal`
  dans `depot.enregistrer` ; filtre « ⚠️ Problèmes seulement » dans l'onglet Journal.
- Modèles d'IA retirés (404 « does not exist / no longer available ») → `ia._MORTS`, plus réessayés pendant le passage.
- Préventif : Release créée en 3 essais (`depot.publier_release`), enregistrement en 10 essais, barre d'avancement 2 essais.

## Jamais d'abandon (exigence de l'auteur du 24/11 : « une vidéo en construction doit arriver à son terme et être sur le site »)
- Plus aucune LookupError : articles trop maigres → `sources.chercher_large` (autres recherches, contexte Wikipédia, descriptions
  des vidéos TikTok virales) ; texte trop court → contexte Wikipédia ajouté puis phrases ajoutées (5 tours) ; vidéo toujours
  courte → problème ouvert (« à vérifier »), la vidéo va au bout.
- **Étape qui plante = seule cette étape recommence** (demande de l'auteur du 24/11) : `principal.fabriquer` est découpée en
  étapes (`ETAPES` : articles, écriture, texte, voix, images, contrôle des images, montage, contrôle final, rangement) ; ce qui
  est fait est gardé dans `etat` (même identifiant de vidéo, même dossier). Une étape ratée est refaite seule (3 essais, 15 s),
  puis `creer` rappelle `fabriquer` avec le même `etat` (4 tentatives, 20 s ; la 4e en mode secours pour les étapes restantes :
  voix Kokoro, pas de regard de l'IA sur les images). Dans une étape : voix des phrases déjà dites, images déjà trouvées,
  écrans déjà montés et tour du contrôle final gardés ; `reprises` dans la fiche de la vidéo ; IA gratuites saturées → `avec_ia` attend 5 min (90 min max).
- La vidéo est toujours enregistrée sur le site ; un problème restant = statut « a_verifier » (publication automatique bloquée).

## Fonctionnement
- `robot/buzz.py` (buzz.yml, UNE fois par jour à 6 h, heure de Paris, depuis le 04/12) : yt-dlp lit les comptes d'actualité suivis (`buzz.comptes`), garde les vidéos
  au-dessus des seuils, l'IA les regroupe par sujet → `docs/donnees/buzz.json` (statut nouveau / utilise / ignore / sans_source).
- `robot/principal.py` (creer.yml : bouton Créer, série 1-10, sujet du buzz ou sujet libre, création automatique lancée par la
  garde) : `sources.chercher` (flux RSS + Google Actualités, jamais de contournement d'un refus) → `ecrire.ecrire` (IA) →
  `ecrire.verifier` (2e IA d'un AUTRE fournisseur, phrases corrigées ou retirées) → `voix.dire` + `voix.mots_entendus` →
  `images.trouver` (Pexels vidéo → Pixabay vidéo → NASA si sujet d'espace, début au tiers → Wikimedia vidéo (480p transcodée) → Pexels / Pixabay / Wikimedia photo ; 4 s entre deux recherches Wikimedia ; clés Pexels suspendues au 24/11 : `PIXABAY_API_KEY` à la place)
  → `montage.monter` → Release `v-<id>` (adresse publique pour Buffer) → `docs/donnees/file.json` + miniature.
- `robot/publication_auto.py` (garde.yml, toutes les 15 min) : créneaux de publication et de création (valables 3 h).
  **Buffer est appelé UNE seule fois, AVANT `depot.enregistrer`** (qui peut se répéter) : sinon double publication.
- `robot/commande.py` (commande.yml) : ordres du site. `robot/avancement.py` : barre de progression (branche `avancement`).
- Site `docs/index.html` (GitHub Pages, main /docs) : onglets Buzz, Vidéos, Créer, Publication, Journal, Réglages ; clé
  GitHub fine-grained du navigateur (`bi_jeton`, droits Actions + Contents) ; mode démo sans données.
- **Réglages GitHub interdits depuis une session Claude** (proxy) : activer Pages et écrire les secrets se font à la main par
  l'auteur. Secrets : `BUFFER_API_KEY`, `CEREBRAS_API_KEY` / `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID` / `ZAI_API_KEY` (facultatifs), `PEXELS_API_KEY` (facultatif), `PIXABAY_API_KEY`, `MISTRAL_API_KEY`, `GROQ_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `VIMEO_TOKEN` (facultatif), `SAMBANOVA_API_KEY` (facultatif, compte SANS carte bancaire).

## Vidéos invisibles sur le site (25/11 au soir)
3 vidéos fabriquées en même temps (Arche, Trump, GTA) avaient leur Release restée en BROUILLON sur GitHub : fichier
introuvable (404) pour le site et pour Buffer. `depot.publier_release` appelle maintenant `rendre_publique` (vérifie
`isDraft`, sinon `gh release edit --draft=false`, puis le lien de la vidéo doit répondre) ; la santé (`sante.reparer_brouillons`)
rend publiques chaque nuit les Releases restées en brouillon.

## Modèles d'IA de secours (25/11 au soir, demande de l'auteur)
Groq a retiré `llama-4-maverick` (404) et Gemini ne répondait plus : plus aucune IA qui voit. `ia.modeles(fournisseur, vision=)`
lit la liste OFFICIELLE des modèles de chaque fournisseur avec sa clé (`LISTES`, une fois par passage, `_EN_LIGNE`) : modèles
préférés (`FOURNISSEURS[...]["modeles"]`, `VISION`, listes allongées) encore publiés d'abord, puis jusqu'à 4 modèles de secours
du même fournisseur (`_secours_ok` : Gemini « flash », Mistral selon `capabilities.vision`, Groq « llama-4 / vision / -vl »
pour les images ; jamais embed / tts / whisper / guard…). Liste illisible = liste préférée telle quelle. OpenRouter : 8
modèles gratuits. La santé écrit dans son journal les modèles retenus pour chaque IA. Relevé du 25/11 : Groq n'a PLUS aucun
modèle qui voit (llama-4 retirés) ni llama-3.3-70b ; modèles Gemini qui DESSINENT (« -image ») écartés. Limite du jour :
Gemini et Groq la comptent PAR MODÈLE → seul le modèle épuisé est écarté (`_MORTS`) ; OpenRouter (limite commune) et
401 / 402 / 403 / abonnement → fournisseur entier mis de côté. Piège : le 429 de Gemini dit « check your plan and BILLING
details » → ce n'est PAS un abonnement (avant : tout Gemini écarté, plus aucune IA qui voit).

## Publier une vidéo « à vérifier » (25/11 au soir, demande de l'auteur)
- Les vidéos « à vérifier » ont aussi l'interrupteur « ☐ À publier » (`boutonsVideo`) : cochée, elle prend `force` = publiée
  « quand même » à son créneau (`publication_auto` → `verifier_et_envoyer(forcer=)`), la santé ne la refait plus ;
  « retirer » la remet « à vérifier ». Les garanties qui bloquent même « quand même » restent (images, extraits, règles).
- « Publier quand même » refusé pour « description vide » (vidéo de l'arche : la règle n'était pas vérifiée quand la
  description MANQUAIT) → `regles.verifier` reçoit toujours une chaîne ; `controle.description_secours` (titre 👀 + question)
  remplit une description vide au lieu de bloquer.
- Contrôle avant publication : le lien de la vidéo était testé par HEAD (GitHub répond 401 → TOUTES les publications
  refusées) → `controle.lien_en_ligne` lit le début du fichier.

## Audit complet en 4 passes (25/11 au soir, demande de l'auteur)
1. Code (ruff, ESLint du site, actionlint + shellcheck des 12 tâches) ; 2. en ligne (tâches des 24 h, site ouvert à 400 px
et 1300 px dans chaque onglet, chaque vidéo : Release, fichier, miniature, champs ; journal du robot) ; 3. logique
(publication, ordres du site, Buffer, enregistrement, santé, file d'attente) ; 4. tout revérifié (tests, site, tâches).
Trouvé et corrigé :
- **Réveils de GitHub sautés** : garde « toutes les 15 min » partie 3 fois en 24 h, buzz pas depuis 8 h → créneau de 19 h 00
  manqué. **Métronome** (`metronome.yml`) : tourne en continu (5 h 40, se relance seul ; secours chaque heure ; un seul à
  la fois), lance garde (15 min), buzz (2 h), stats (3 h) si leur dernier passage est trop ancien. Les cron restent en secours.
- `buzz.py` : `ecrire` = module d'écriture ET fonction d'enregistrement → `liste_hashtags` plantait, le buzz n'était plus
  regroupé par l'IA (« une vidéo = un sujet ») → module importé sous le nom `redaction`.
- Créations en attente : un « refaire » d'une vidéo que l'auteur a gardée (À publier, publiée, écartée, `force`) est
  oublié ; la santé ne refait plus une vidéo « À publier ».
- Buffer : pas de 2e envoi après une absence de réponse (double publication possible) ; « Publier maintenant » respecte `force`.
- Vérification des crédits : 5 modèles essayés par IA (limite du jour par modèle chez Gemini).
- Site : longs messages d'erreur (onglet Santé) qui débordaient sur téléphone → `overflow-wrap: anywhere`.
- Test `TestTousLesFichiers` : chaque fichier du robot est chargé (un fichier cassé que les autres tests n'utilisent pas
  passait inaperçu).

## NOUVEAU STYLE « 100 % fabriqué » (26/11, demande de l'auteur, d'après curioverse.actu et vudenhaut.fr)
Constat : nos 4 vidéos publiées restaient à 0 vue exactement (TikTok ne les montrait à personne) : elles reprenaient des
extraits d'autres comptes (BBC, franceinfo, Al Jazeera…), logos visibles = « contenu non original ». Les chaînes modèles ne
reprennent AUCUNE image : cartes animées, gros chiffres, étiquettes, reconstitutions 3D style maquette (curioverse : 186
vidéos en 6 semaines, médiane 908 vues ; alertes météo avec carte médiane 30 000, reconstitutions 3D jusqu'à 1,1 million).
30 images/s comme nous : la fluidité vient du mouvement doux permanent, pas du nombre d'images. Choix de l'auteur : TOUT
remplacer (plus aucun extrait), et tout faire (habillage, cartes, chiffres, 3D). Pas une copie exacte de curioverse (nom,
logo, mise en page) : même recette, notre identité (rouge et jaune du logo sur bleu nuit).
- `video.style` = "anime" (défaut ; Réglages → Style des vidéos) ou "classique" (ancien montage). En « anime » :
  pas de recherche d'images, pas de citations, pas de contrôle des images ; étape « images » = `realisation`.
- `robot/realisateur.py` : l'IA réalisatrice découpe les phrases en scènes (`CONSIGNE` : carte, chiffre, mot, frise, citation,
  barres, 3d, question) ; `valider` contrôle TOUT (chiffre présent dans le texte ou les articles, citation copiée des
  articles, objets / actions / décors 3D de la bibliothèque, lieux trouvés par `carte.trouver_lieu`, toutes les phrases
  couvertes dans l'ordre, la dernière = question) sinon scène sûre (`_secours` : 1er chiffre dit, ou mots forts) ;
  `pour_rendu` : numéros de phrases → secondes (voies → z, caméra qui suit l'objet principal, mention « Reconstitution 3D
  · illustration d'après <source> ») ; `rendre` lance `node robot/rendu/rendre.mjs`.
- `montage.monter_anime` : même voix, même musique (calée sur le rythme), même son -14 LUFS ; mots calés (`V.caler`) →
  sous-titres dessinés par la page ; rendu refait seulement si le storyboard change (`_sig_anime`).
- `robot/rendu/` : `page.html` (habillage : pastille BUZZ INSOLITE + lieu/date, gros titre qui rétrécit après l'accroche,
  logo rond, SOUS-TITRES SANS FOND NOIR : mot dit surligné en jaune, mots importants en jaune, mots à venir pâles ;
  mention et source en bas), `moteur.js` (charger / rendre(t) : rien ne dépend de l'horloge ; scènes carte (Mercator,
  départements Licence Ouverte, pays Natural Earth, zoom lent, pluie / neige / orage, flèche, repères), chiffre (compteur),
  frise, citation, question, barres, photo), `scenes3d.js` (Three.js r170 MIT : voiture, camion, citerne, bus, moto, avion,
  hélico, bateau, train, bâtiment, arbre, personne, muret, mur, cube d'eau ; décors autoroute, route, ville, mer, port,
  plage, piste, voie ferrée, campagne, studio ; actions avancer, heurter, changer_voie, tourner, se_coucher, brûler,
  exploser, tomber, voler, couler ; anneau jaune + étiquette qui suivent un objet ; feu et fumée en particules),
  `rendre.mjs` (Chromium sans écran via Playwright 1.63.0 `package.json`, capture JPEG → ffmpeg H.264 CRF 16, 30 i/s,
  morceaux en parallèle = un par paire de cœurs ; ~0,5 s par image sur un cœur). Workflows creer / tests / essai :
  setup-node 22 + `npm install --prefix robot/rendu` + `playwright install --with-deps chromium` (cache ~/.cache/ms-playwright).
- Contrôles adaptés : chaque phrase animée compte comme illustrée (`media.type` = "anime") ; `controle_video(anime=True)` :
  pas d'écrans noirs ni de regard de l'IA sur les images (on les dessine), voix / sous-titres / durée / format contrôlés ;
  refaire « images » = nouvelle réalisation (`animation` effacée), refaire « texte » = nouveau storyboard.
- Polices : Poppins Medium à Black (OFL). Données : `robot/rendu/geo/LICENCES.md`.
- **1re vraie vidéo (27/11, « Afghanistan : les noms des femmes effacés », 68 s, 100/100, 10 min de fabrication dont 6 min 44 de
  rendu)** : trop statique (7 scènes « mot » sur 13 = diapositives), titre sur 3 lignes qui chevauchait l'étiquette,
  « 21,70 » sans « millions », paragraphes en double avec les sous-titres. Corrigé : scènes `icone` (emoji géant Noto Color
  Emoji, police installée par les workflows), `document` (feuille + lignes + tampon), `calendrier` (page qui se retourne),
  `personnes` (proportion « 3 sur 10 ») ; « mot » 2 fois au plus, 5 types différents demandés ; textes sous un visuel ≤ 60
  signes ; `_unite_du_texte` (unité « millions / milliards / % » reprise de la phrase) ; secours = pictogramme selon les mots
  (`PICTOS`) ; titre ajusté sur 2 lignes (`TITRE_MAX`), jamais sous le logo ; étiquettes placées sous le titre.
- **2e vraie vidéo (27/11, « Parade Macy's reportée », 71 s, 100/100)** : manette 🎮 pour NBC (« jeu » dans « jeudi ») →
  pictogrammes par mots ENTIERS ; « PARMI BUZZ », « 5 novembre » 12 s sur des phrases sans rapport → secours = une scène
  par phrase, jamais une date ni une année comme chiffre, noms propres / sigles d'abord ; l'IA n'avait placé que 5 scènes
  pour 15 phrases → elle recommence si moins de 80 % des phrases sont placées (`_couvre`) ; phrases sur une « attaque
  iranienne au Qatar » (article financier mélangeant plusieurs actus) → `CONSIGNE_VERIF` : phrase HORS SUJET retirée même
  si elle est vraie.

## Nouveau style, version 2 : « au niveau de curioverse » (27/11, demande de l'auteur)
Constat après les 2 premières vidéos : nos scènes étaient des DIAPOSITIVES séparées sur fond vide ; chez curioverse et
vudenhaut, un DÉCOR (Terre vue du ciel ou maquette 3D) reste à l'écran et bouge en continu, les chiffres et étiquettes
s'affichent PAR-DESSUS. Refait ainsi :
- **Décor permanent** (`moteur.js`, `BASES` = carte, 3d, photo) : un décor reste jusqu'au décor suivant (`finDecor`) ;
  les encadrés (chiffre, icone, document, calendrier, personnes, frise, barres, citation, mot) passent par-dessus, le décor
  s'assombrit un peu (`voileDecor`) et ses étiquettes s'effacent. Voile sombre doux derrière un encadré (`voile`).
  Dégradés sombres en haut et en bas (`#voiles`) : titre et sous-titres toujours lisibles.
- **Carte satellite de la NASA** (domaine public) : Blue Marble (jour) ou lumières des villes VIIRS (nuit), tuiles GIBS
  EPSG:3857 niveau 8 au plus, servies par `rendre.mjs` (`/tuile/…`, cache `~/.cache/buzz-insolite/tuiles`) et TOUTES
  chargées avant la 1re image (`tuilesVisibles`, zoom au-dessus en secours) ; frontières et départements par-dessus.
  EOX Sentinel-2 cloudless ÉCARTÉ : licence commerciale payante exigée (même les années « CC BY » sont ambiguës).
- `realisateur.py` : consigne « décor + encadrés » (1re scène = décor, 1 à 3 décors, 3D pour un événement physique,
  `nuit`) ; `pour_rendu` ajoute une CARTE DU LIEU implicite sous le 1er encadré (`implicite`, zoom ×8 sur le lieu géocodé
  `anim["lieu"]`, nuit si les 1res phrases parlent de nuit / soir).
- **3D plus vivante** (`scenes3d.js`) : ciel en dégradé, trottoirs, lampadaires avec halo (sans vraies lumières : rendu
  rapide), immeubles variés avec toits, CIRCULATION automatique sur les voies libres (jamais sur la chaussée de l'accident).
- Bug : un lieu seul (un point) était pris pour « rien à montrer » → la carte ne zoomait pas.
- Feu refait (flamme allongée qui vacille, lueur orange au sol, fumée qui monte et s'élargit, véhicule qui noircit).
- **3e vraie vidéo (27/11, « Octogénaire défie la police à Tirana », 79 s, 100/100)** : carte satellite de l'Albanie sous
  tous les encadrés (mieux), mais 11 encadrés sur 14 (pictogrammes ratés « JARED », « D'ALIMENTER », élève 🧑‍🎓 deux fois),
  aucune 3D pour une manifestation, document qui chevauchait les sous-titres, et RENDU DE 26 MIN (filtre CSS
  `brightness` sur le décor : sans carte graphique il doublait le coût de chaque image). Corrigé : voile dessiné une seule
  fois (`voile`, plus de filtre) ; objets 3D `foule` (InstancedMesh, chacun sautille), `police` / `pompiers` / `ambulance`
  (`vehiculeUrgence` : gyrophares qui clignotent), `batiment_officiel` (colonnes, fronton, drapeau qui flotte) ; décor
  `place` (dalles, immeubles autour) ; `userData.anime(t)` appelé à chaque image ; consigne : les décors occupent au moins
  la moitié de la vidéo, « valeur » d'icône = des NOMS, chaque emoji une fois ; valeur commençant par « d' / le / la… » =
  pictogramme seul ; document plus court (640 px).

## Outils gratuits pour faire « exactement » comme curioverse (27/11, demande de l'auteur)
Recherche faite : aucune source publique sur la façon dont curioverse fabrique ses vidéos ; les briques gratuites retenues :
- **Vrais modèles 3D Kenney, CC0** (usage commercial permis) : `robot/rendu/modeles/` (8 Mo, `LISEZMOI.md`), copies
  officielles d'OpenGameArt (kenney.nl refuse le serveur de la session) : Car Kit (voitures, taxi, camionnette, camion,
  POLICE, AMBULANCE, POMPIERS, débris, cônes), City Kit Commercial / Suburban (immeubles, gratte-ciel, maisons), Mini
  Characters (personnes), Watercraft (bateaux, conteneurs), Train Kit, Nature Kit (arbres, palmiers, rochers). Chargés par
  `GLTFLoader` (`vendor/addons`, importmap `three/addons/`) ; `scenes3d.MODELES` : type → variantes, taille réelle (longueur
  ou hauteur), avant du véhicule tourné vers +x ; `prechargerModeles` avant la 1re image ; immeubles et arbres du décor en
  vrais modèles (sauf la nuit : fenêtres allumées dessinées) ; circulation en vrais modèles. Types sans modèle (citerne,
  bus, avion, hélico, grand cargo, foule, bâtiment officiel) gardent leur forme dessinée.
- **Vraies rues et vrais bâtiments du lieu** : OpenStreetMap via l'API Overpass (gratuite, attribution « © OpenStreetMap »)
  — bloqué depuis le réseau de la session (à faire et tester depuis GitHub).
- **Modèles de vidéo FIXES** (`robot/gabarits.py`, réglage `video.realisation` = "gabarit" par défaut, sinon l'IA
  réalisatrice) : l'IA n'EXTRAIT que des faits (`CONSIGNE` : type parmi `TYPES_EVENEMENT`, lieu, nuit, départements, pays,
  acteurs {id, type, rôle}, déroulé {phrase, qui, action, cible}, 3 chiffres, date, titre, source) ; le ROBOT compose
  (`composer`) : carte d'accroche → reconstitution 3D (`_scene_3d` : décor selon le type `DECOR`, acteurs placés sur les
  voies, secours qui arrivent de loin, foule + police + bâtiment officiel pour une manifestation, actions calées sur leur
  phrase, repères « rôle ») → encadrés chiffres / calendrier par-dessus (jamais phrase 1 ni dernière) → scène `suite`
  (rien par-dessus : la 3D réapparaît après un encadré) → carte « LE BILAN » → question. Météo / catastrophe : la carte
  tout du long (départements ou pays colorés, pluie, neige, orage). Contrôlé ensuite par `realisateur.valider` ;
  extraction impossible ou sans lieu → IA réalisatrice. Carte : un lieu précis = on plonge sur la ville, le pays reste
  coloré autour (`cadrer_zones` pour cadrer tout le pays). Ombres des grands pictogrammes retirées (trop lentes).

## Leçons de bonnequestion.tv (27/11, chaîne donnée par l'auteur)
284 vidéos en 7 semaines, médiane 51 000 vues, 102 au-dessus de 100 000 (jet en Floride 2 M, TGV Séville 1,2 M, Bataclan
1,1 M, A13 fermée 1 M). 72 à 116 s. Recette relevée image par image et reprise (sans copier nom, logo ni mise en page) :
- **Accroche = le moment le plus fort, tout de suite** (avion qui tombe, « 8 000 MÈTRES en une minute. »), dans un VISEUR
  (coins de caméra, « ● RECONSTITUTION · lieu · heure qui défile »), puis retour au début du récit. → `gabarits._accroche`
  (copie de la 3D, actions fortes `FORTS` sur la phrase 0, `accroche: true`), `#viseur` de page.html, `sb.viseur` / `viseur_heure`.
- **Horloge + chapitres** sous le titre (« ● 21:40 » + barre en étapes « 1/5 · L'ATTAQUE ») qui avancent avec le récit.
  → l'IA extrait `heures` (gabarits.CONSIGNE) ; `_heures` ne garde qu'une heure VRAIMENT dite dans SA phrase, dans l'ordre,
  2 au moins ; `sb.chrono` ; `#chrono` dans moteur.js. Consigne d'écriture : récit dans l'ordre avec les heures des articles.
- **Vue « maquette » isométrique** (Bataclan : salle, rue, foule vues d'en haut, sans perspective) → `vue: "iso"` dans
  scenes3d.js (caméra orthographique, même angle, zoom lent) pour manifestation, police / justice, incendie, explosion (`VUE_MAQUETTE`).
- **Instruments** : jauge de vitesse (aiguille, zone rouge au-delà de la limite) → type `jauge` (chiffre en km/h ou nœuds).
  Vus aussi (pas encore faits) : altimètre, message radio avec onde sonore, téléphone « appel entrant », compteur 6/11.
- Mention « Reconstitution · plan simplifié · positions approximatives » ; fin « ＋ ABONNE-TOI POUR LA SUITE » sur la question.
- Leurs cartes sont PLATES (terre crème, mer bleu clair, ou plan de rues sombre avec routes jaunes pour l'A13) : nos cartes
  satellite restent (curioverse) ; un plan de rues demanderait OpenStreetMap (Overpass, bloqué ici).
- Sujets : beaucoup de « service » au tutoiement (« Ta carte Revolut refusée ? », « par où passer », « tu as le droit de sortir ? »).

## Reconstitution COMPLÈTE des faits (27/11, l'auteur : « tu ne reconstitues pas entièrement les faits, va bien plus loin »)
- **Chaque étape DITE est montrée** : `gabarits._completer` lit chaque phrase (`MOTS_ACTIONS` : choc, se renverse, fuite de
  carburant, prend feu, explosion, chute, naufrage) et ajoute l'action oubliée par la petite IA ; un 2e véhicule est créé
  pour un choc ; secours (`SECOURS`) qui arrivent à leur phrase ; « 27 véhicules brûlent » / « propage » → **bouchon** de 6
  véhicules qui arrivent derrière puis prennent feu un à un (`_bouchon`, `retard`). Type d'événement déduit du texte si
  l'IA dit « autre » (`type_du_texte`, vidéo de l'Iowa du 27/11 : explosion classée « autre » → pictogrammes sur fond vide) ;
  lieu repris du texte ; IA en panne = recette d'après le texte seul. Explosion / incendie sans véhicule = un bâtiment.
- **Un plan par étape** (`realisateur.plans_camera`, `PLANS`) : la caméra COUPE vers le bon angle juste avant chaque action
  (choc de côté au ras du sol, renversement de face, flaque vue de haut, feu en plan large, secours), le plus fort d'abord
  à moments égaux, plans de 1,4 s au moins, recul selon la taille (`GRANDS`).
- **Effets** (scenes3d.js) : éclair + 28 débris qui volent et retombent + caméra qui tremble au choc ; flaque de carburant
  qui s'étale et brûle sur toute sa surface (`deverser`) ; boule de feu + onde de choc (`exploser`) ; anneaux 3,5 s.
- **Bug corrigé** : la voiture visait la place de DÉPART du camion (il avait avancé) → elle frappait le vide. `etat` calcule
  maintenant où se trouve la cible à l'instant du choc.
- Pendant la 3D, un chiffre devient une ÉTIQUETTE par-dessus (« 27 VÉHICULES ») au lieu d'un encadré qui cachait l'action ;
  la jauge de vitesse reste un encadré. Citerne redessinée (cabine orange, citerne brillante, bandes rouges, losange danger).

## Scénario de reconstitution PLAN PAR PLAN (27/11, l'auteur : « reconstitue exactement comme ça s'est passé, de A à Z »)
`robot/reconstitution.py` : une IA écrit le scénario comme un story-board (décor, moment, objets avec voie / position,
UN PLAN PAR PHRASE : actions, angle `cadre`, étiquette) ; `valider` garde seulement ce que la 3D sait faire (OBJETS, ACTIONS,
DECORS, CADRES), remet les plans dans l'ordre, jamais sur l'accroche ni la question, retire une étiquette au chiffre inventé.
`gabarits._appliquer_scenario` le transforme en acteurs / déroulé / `_cadres` / `_etiquettes` / `_decor`, puis `_completer`
ajoute ce que le texte raconte et que l'IA a oublié. `realisateur.plans_camera(..., cadres)` : les angles du scénario passent
avant les plans automatiques (`CADRES` : large, cote, face, dessus, suivi, interieur = vue du conducteur avec `regard`,
maquette). Nouvelles actions 3D : freiner, deraper (tête-à-queue), tonneau, effondrer, arroser (jets d'eau des pompiers),
fuir (personnes qui courent) ; sans destination, `distance` depuis l'endroit où l'objet se trouve. Nouveau décor `usine`
(hangars, cheminées, cuves, clôture), choisi pour une explosion / un incendie d'usine, d'entrepôt, de dépôt de munitions.
Limite honnête : la précision dépend des articles ; ce qui n'est pas dit reste simple (« positions approximatives »).
Workflows : dépôt apt de Microsoft retiré avant `playwright install --with-deps` (403 le 27/11 : création impossible).

- **Iowa refaite (27/11, 1re version : 55 s d'un immeuble immobile, explosion jamais montrée)** : « détonations » non reconnu ;
  explosion / incendie TOUJOURS montrés (`_completer` : boule de feu à la 1re phrase qui en parle, sinon phrase 2 ; fumée sur
  « nuage / fumée ») ; évacuation → foule qui s'enfuit ; dépôt / usine / munitions → objet `entrepot` (hangar à toit arrondi,
  panneau danger) au centre du décor `usine` ; boule de feu en 9 halos lumineux (jaune, orange, rouge), 40 débris, bâtiment
  qui s'affaisse et noircit ; bâtiments jamais sur la route ; pays coloré en voile léger quand on plonge sur une ville.

- **Iowa r2 (27/11)** : explosion enfin visible, mais tour de bureaux au lieu du dépôt, 2e moitié figée, carte noire et mauvais
  lieu. Corrigé : `_completer` montre aussi l'APRÈS (`APRES` : barrières de terre qui apparaissent, mousse / eau des pompiers,
  drone qui survole, experts qui prélèvent, police qui boucle) ; « Middletown, Iowa » cherché en ENTIER (« Middletown » seul =
  une autre ville) ; « soir » n'est plus la carte de nuit (presque noire au zoom 8) ; dans le décor usine, bâtiment = entrepôt ;
  muret / mur / arbre / taxi du scénario gardés ; vue maquette seulement si le scénario n'a pas choisi ses angles.

## Destruction réaliste (27/11, l'auteur : « le camion est toujours intact » après l'explosion)
`scenes3d.desintegrer` : à l'instant de l'explosion, les vraies pièces de l'objet sont détachées (`scene.attach`) ; les grosses
pièces (> 3 m³, bâtiment > 30 m³) sont cassées en éclats de la même matière ; vitesse vers l'extérieur + vers le haut, rotation,
vol balistique jusqu'au sol (`tSol`), petite glissade, puis immobiles ; le châssis reste (épave noircie qui brûle) ; un bâtiment
perd surtout son haut. Tout dépend de t seulement (état de l'objet recalculé à l'instant de l'explosion) : rendu en morceaux
parallèles identique. Souffle (`etat`, `rayon_souffle` 18 m) : ce qui est proche est repoussé, penche, tremble et prend feu
(petit feu préparé pour chaque véhicule s'il y a une explosion). Choc : l'avant du véhicule qui percute et l'arrière du
percuté s'écrasent (`ecrase`, échelle en longueur).

## Son, ombres et phonétique (27/11, recherche demandée par l'auteur)
- **Bruitages des reconstitutions** (`sons/reconstitution/`, tous CC0 d'OpenGameArt, détail dans `LICENCES.md`) :
  `realisateur.evenements_sonores(sb)` → choc à l'impact, explosion + débris qui retombent, feu qui crépite tant que la 3D
  est à l'écran, sirène à l'arrivée des secours ; `sons.mixer(effets=)` les place à l'instant exact (feu / sirène répétés
  puis effacés). Réglage `video.sons_reconstitution` (vrai par défaut ; différent de `bruitages`, coupés par l'auteur).
- **Ombres portées** (scenes3d.js) : soleil avec ombre douce 2048 px sur 120 m autour de ce qu'on filme ; tout objet solide
  fait et reçoit une ombre (`sc.ombres` false pour couper). Coût mesuré : rendu +30 %.
- **Phonétique** (`robot/phonetique.py`) : WikiPron (Wiktionnaire, CC BY-SA, 97 000 mots prononcés EN FRANÇAIS, noms propres
  étrangers compris) + Lexique 3.83 (CC BY-SA 4.0, 142 000 mots courants), téléchargés une fois (cache
  `~/.cache/buzz-phonetique`, creer.yml). `prononciation.respeller` part de la prononciation française du Wiktionnaire
  (avant : eSpeak anglais) ; `candidats` ne réécrit jamais un mot français courant.
- Caméra : vue du conducteur seulement depuis un véhicule ; décors denses (usine, ville, port) = caméra plus loin et plus
  haute ; étiquettes « PAS_DE_LEAD » (code / anglais) retirées.
- Pistes trouvées, pas encore branchées : three-pinata (MIT, vraie fracture Voronoï), three.quarks (particules), N8AO
  (ombre douce des coins), Quaternius / Poly Pizza (modèles CC0 plus détaillés), Kyutai TTS (CC BY 4.0, français, à
  tester sur processeur), DeepFilterNet (MIT/Apache, nettoyage de voix), dictionnaire MFA français (CC BY 4.0).

- **Iowa r4 (27/11, pire par endroits : images noires, blocs suspendus en l'air)** : le scénario plaçait 4 entrepôts au MÊME
  endroit (débris coincés dans les murs) et mettait le président et l'agence EPA sur place ; la caméra traversait tout ; la
  carte cherchait encore « Middletown » seul. Corrigé : `reconstitution.valider` espace les bâtiments (46 m) et les véhicules
  d'une même voie (9 m), écarte les personnes qui n'étaient pas sur place ; `scenes3d` : rayon de la cible vers la caméra
  (`Raycaster`) → si un objet solide coupe la vue, la caméra se place devant, plus haut (`sc.anti_collision` false pour
  couper) ; `realisateur.valider` cherche le lieu avec son nom COMPLET d'abord.

## Outils gratuits branchés (27/11, « fait le 2 »)
- **Vraie fracture** : three-pinata 2.0.1 (MIT, `vendor/three-pinata.es.js`, importmap `@dgreenheck/three-pinata`) dans
  `scenes3d.fracturer` : une grosse pièce qui explose est découpée en cellules de Voronoï de SA forme (12 éclats, bâtiment
  22), faces de cassure sombres, graine fixe (mêmes éclats dans chaque morceau de rendu) ; échec → éclats en blocs.
- **Feu et fumée en particules** : three.quarks 0.16.0 + quarks.core 0.16.0 (MIT ; les versions ≥ 0.17 exigent Three.js
  r182) dans `robot/rendu/effets.js` : flammes (260 particules, blanc-jaune → orange → rouge sombre), fumée qui gonfle et
  dérive au vent, étincelles. REPRODUCTIBLE : `Math.random` remplacé par une suite fixe (Mulberry32) pendant la simulation,
  rejouée depuis 0 par pas de 1/30 s jusqu'à l'image demandée ; chaque objet qui brûle (incendie, explosion, souffle) a sa
  source (`etat(o, actions, 1e4)` donne l'instant du feu) ; anciennes flammes masquées (`q.quarks`), flaque et lueur gardées.
  Coût mesuré : rendu +40 % sur un passage de feu. `sc.quarks` false pour couper.
- **Modèles Quaternius CC0** (`modeles/quaternius/`, `LICENCE.md`) : bus et car scolaire, feu tricolore, panneaux, hôpital,
  banque, résidences, magasin (types `bus`, `feu_tricolore`, `panneau`, `hopital`, `banque`, `magasin`, `residence`) ; les
  OBJ n'ayant pas de couleurs, elles sont données d'après le nom des pièces (vitres, phares…). Décor « ville » : quartier
  varié et feux tricolores tous les 60 m ; circulation avec de vrais bus.

## Corrections après Gizeh + carte blanche de l'auteur (27/11 au soir)
- **Voix** : la voix lit le texte ÉCRIT converti par le robot (`voix.preparer` : `p["voix"] = p["ecrit"]`) — l'IA avait écrit
  « trente-et-une morts » ; nombres accordés au genre du nom qui suit (`nombres._feminin`, genre des noms de Lexique 3.83,
  `phonetique.genre`, cache `phonetique-v2`) ; « 1,5 million » → « un million et demi » ; « 2-1 » / « 20-30 » → « à » ;
  mots à l'allure anglaise inconnus des dictionnaires réécrits AVANT la 1re prise (`prononciation._anglais`, eSpeak anglais ;
  un nom connu du Wiktionnaire est laissé : la voix le connaît) ; seuil Whisper 75 → 85 % (`voix.SEUIL_COMPRIS`).
- **Voix moins robot** : vitesse changée par Rubber Band (`voix._rubberband`, formants préservés) au lieu d'atempo
  (métallique) ; finition studio `voix.FINITION` (passe-haut 75 Hz, chaleur 180 Hz, présence 3,2 kHz, de-esser, compresseur
  doux) ; Chatterbox cfg_weight 0,4, temperature 0,75, émotion 0,55 / 0,65 / 0,72.
- **3D** : calendrier petit (280 px) à droite sous le logo, sans assombrir la scène ; « citerne » dans le texte = jamais un
  simple camion ; objet DÉJÀ en feu filmé en plan large (`_cam(feux=)`) ; caméra jamais à moins de 2,2 m au-dessus de la
  cible ; toujours la carte du lieu ; fumée plus légère.
- **Catastrophes en 3D** (`gabarits.NATURELS`, `_naturel`) : inondation (eau boueuse qui monte, véhicules qui flottent et
  dérivent, habitants évacués), séisme (secousse, immeubles qui s'effondrent EN TAS — `desintegrer(chute=true)` — avec
  nuage de poussière beige three.quarks), feu de forêt (décor `foret`, 7 arbres qui s'embrasent un à un, pompiers, bombardier
  d'eau), tempête (pluie en biais, arbres qui plient, arbre qui tombe). Reconnues dans le texte (`TYPE_MOTS`) même si l'IA
  dit « catastrophe naturelle » ou « météo ». Plans `inonder`, `trembler`, `effondrer`, `tempete`, `fuir` ; jamais sans
  caméra (`_cam` / `scenes3d`).

## Gizeh r2 et qualité 3D automatique (27/11 au soir)
Défauts vus par l'auteur : camion-citerne qui « s'élève » à 20 m (le scénario lui donnait `voler` sur « la fumée s'élève »),
voiture qui percute le vide (choc raconté À LA FIN, joué après l'incendie), dégâts invisibles. Corrigé pour toutes les vidéos :
- `reconstitution.valider` : `voler` / `tomber` seulement pour avion / hélico ; `gabarits._completer` : un choc raconté APRÈS
  que sa cible s'est renversée / a brûlé / explosé est remis AVANT (`_avant`), et dans la même phrase la cible ne prend feu
  qu'après l'impact (`retard` = durée du choc + 0,3 s) ; « s'effondre » / « chavire » = se renverse.
- Vrais dégâts au choc : `scenes3d.cabosser` enfonce la carrosserie autour du point d'impact (les deux véhicules, géométrie
  clonée, calculé une fois), 40 débris aux couleurs des deux véhicules (`couleursDe`) dont des éclats de vitre.
- Plans jamais figés plus de 6 s (`realisateur._cam` ajoute plan large / vu de dessus / rapproché).
- **IA qui regarde la reconstitution finie** (`controle._regarder_anime`, `CONSIGNE_3D` : objet qui flotte, caméra dans un
  objet, image vide, incohérence avec la phrase, texte qui cache l'action) → `controle.corriger_anime` : 1er tour plan large,
  2e tour actions de la phrase retirées (sauf feu / explosion), puis nouveau rendu ; 2 corrections au plus, le reste au bulletin.
- L'après d'un accident (`APRES`) : police pour l'enquête, engins qui déblaient, circulation qui reprend.

## Équipe de contrôle par IA (27/11, l'auteur : « quadruple contrôle, toute une équipe d'agents IA »)
`robot/equipe.py` (détail en tête) : 7 contrôles en chaîne, chacun par une IA différente de celle qui a fait le travail quand
c'est possible. Nouveaux : **réalisateur critique** (`critique_storyboard`, après la réalisation, AVANT le rendu : un objet
qui vole, une conséquence avant sa cause, une personne absente, un contresens → retrait / déplacement d'action, retrait
d'objet, jamais d'ajout) et **rédacteur en chef** (`redacteur_en_chef`, étape « chef » après les règles : texte + 6 images,
défaut grave → bulletin « grave » → « à vérifier », jamais publiée seule). Agent indisponible = noté « sauté », la
fabrication continue. Noms étrangers de toutes les langues (`prononciation.preparer_etrangers`, avant la 1re prise : l'IA donne
langue + prononciation française, eSpeak-NG 100+ langues en secours). Recherche du 27/11 : VideoScore2 / VBench / T2VQA
(notes automatiques de vidéo) et Florence-2 (MIT, détection d'objets) demandent une carte graphique → non branchés ;
UTMOS (note du naturel d'une voix) : licence du modèle à vérifier avant de le brancher.

## Chocs réalistes (27/11, l'auteur : « dégâts inexistants, débris incohérents avec l'impact »)
`scenes3d.ecraser` : nos modèles ont peu de points → au lieu d'enfoncer la surface, toute la zone côté impact (35 % de la
longueur) est TASSÉE de 60 % en accordéon, froissée, capot relevé (celui qui percute force 1, le percuté 0,55, plus
`cabosser` au point d'impact). Débris : 4 vraies pièces Kenney (debris-bumper, -door, -tire, -plate-a) + 30 éclats de
carrosserie et de vitre, lancés DANS LE SENS DU CHOC, à peine vers le haut, petit vol puis glissade freinée et arrêt sur la
route. Rebond (`etat`) : celui qui percute recule de 1,5 m et pivote, le percuté est poussé d'1 m. L'ancien
raccourcissement global (`scale.x`) est réduit à 3 %.

## Dégâts selon le poids et citerne qui se déchire (27/11, l'auteur : « l'arrière de la citerne doit subir d'énormes dégâts »)
Règle générale pour TOUS les chocs (`scenes3d.MASSES`, tonnes) : le plus léger encaisse le plus (forces `ecraser` selon la racine
du rapport des masses : un camion écrase une voiture, une moto est détruite par un bus). Une CITERNE percutée se déchire
toujours (`dechirer`) : un rayon lancé vers la citerne trouve le vrai point de la tôle (jamais un trou dans le vide ; pas de
point = rien dessiné), trou noir, 9 lambeaux de tôle plats retournés vers l'extérieur, jet de carburant (gouttes rondes) 3 s ;
côté robot (`gabarits._scene_3d`), fuite `deverser` ajoutée juste après l'impact (flaque qui s'enflamme si le texte parle de
feu). Froissure de la tôle cohérente (`ecraser` : même endroit = même déplacement, sinon la tôle se fendait « en étoile »).

## Code de la reconstitution : 40 règles pour TOUS les événements futurs (27/11, demande de l'auteur)
`robot/physique.py` (`REGLES` = la liste numérotée, `appliquer(sc)`, `appliquer_storyboard`) : appliqué à CHAQUE scène 3D
(modèle fixe, scénario de l'IA, IA réalisatrice, accroche) avant le réalisateur critique, puis une 2e fois s'il a corrigé
(`principal`). Corrections SÛRES seulement (retirer l'impossible, remettre la cause avant la conséquence, écarter, remplacer
le choquant), jamais un fait inventé ; chaque correction au journal (« 📐 règle C3 : … »). Familles : P physique (qui peut
voler, couler, fuir, arroser, percuter, fuir un liquide ; bâtiment = s'effondre, véhicule = se renverse), C chronologie (rien
après la destruction, cause avant conséquence, secours / arrosage / fuite après le danger, pas de doublon), E espace
(encombrement réel `TAILLE` des véhicules et bâtiments, rien sur la chaussée, décor du port / voie ferrée / campagne selon
l'objet principal, secours garés à 18 m du feu), L lisibilité (4 débuts d'action par demi-seconde, 3 explosions, 12 grands feux
— limite aussi dans scenes3d.js —, 14 objets, durées 0,6-8 s), V vraisemblance (feu après explosion, fuite avant le feu d'une
citerne, dégâts selon le poids, souffle). Essayé sur Le Caire / Iowa / catastrophes : 0 à 3 corrections justes, rien d'abîmé.
Les 4 règles de DÉCENCE (D1 à D4 : corps, personne qui brûle, personne percutée, arme) ont été RETIRÉES à la demande de
l'auteur (27/11) : 36 règles, 43 depuis le 28/11 (C10, V6, V7, puis C11, V8, V9, E7). Tests : `TestCodeReconstitution`. **Toute nouvelle action ou nouvel objet 3D doit être ajouté à `PEUT` / `TAILLE`.** Toute phrase retirée passe par `commun.retirer_phrase`.

## Plans larges (27/11, l'auteur : « avant, nous avions un plan vidéo bien plus large »)
`realisateur._plans_larges` (toutes les reconstitutions) : ouverture en plan LARGE (3 s, ou 1,2 s si le choc arrive plus tôt),
rapproché seulement pour le choc / l'explosion / la chute / la vue du conducteur (`PROCHES`, 2,2 s au plus puis retour au
large), feu / fuite / secours / fuite de carburant en plan large ou vu d'en haut (`LOINTAINS`, nouveau plan « haut »), jamais
à moins de 15 m hors du moment fort (`DISTANCE_MIN`), plans de remplissage larges ou d'en haut ; une fois le feu pris, les
plans larges restent centrés sur le brasier. L'accroche (moment fort) commence directement sur le choc. Tests : `TestPlansLarges`.
Le moment fort est en plan MOYEN (28/11, l'auteur : « pas trop rapproché, assez large sans l'être trop ») : choc filmé
plus haut et plus loin, jamais à moins de 25 m (`DISTANCE_MIN_PROCHE`, sauf la vue du conducteur).

## Analyse de Gizeh r3 (28/11) et corrections
Vidéo r3 : 50 s sous le même angle, collision jamais montrée, « deux douzaines de voitures » jamais en feu, caméra dans le
brasier. Causes et corrections : 1) `corriger_anime` mélangeait les clés 3 et "3" des cadres → `json.dumps(sort_keys)` plantait
→ 7 reprises (36 min de rendu perdues) et la vidéo publiée était celle d'AVANT correction : clés en texte + `montage._cles_texte` ;
2) le réalisateur critique avait retiré la collision → il ne retire jamais le cœur du récit (choc, feu, explosion,
renversement, fuite) ; `corriger_anime` non plus ; 3) « transportait du carburant » pris pour une fuite (phrase 1, sur une
carte) → motif « deverser » = vraie fuite seulement ; une action racontée pendant une carte / un encadré est jouée à la phrase
3D la plus proche (`_scene_3d`, plus jamais perdue) ; 4) la 1re phrase (« s'est renversé ») est jouée au 1er moment fort ;
5) « douzaines / dizaines / voitures et motos / véhicules en feu » = le bouchon qui brûle ; 6) la voiture du choc ne « repart »
plus quand la circulation reprend (nouvel acteur) ; 7) règle C3 : un choc raconté après le feu / la fuite de sa cible est remis
avant ; 8) plans larges successifs pris de côtés différents (`COTES`) ; 9) « Ring Road » et tout nom anglais de plusieurs mots
dit à l'anglaise en entier (`prononciation._anglais`). Tests : `TestGizehR3`.

## Analyse de Gizeh r4 (28/11) et corrections (l'auteur : « fait de 1 à 4 »)
r4 : choc et brasier enfin montrés, mais 1) accroche « Flammes géantes… » sur une citerne qui roulait (feu à 1,9 s, la carte
arrivait à 2,1 s) → `gabarits._accroche` : la voiture part à 14 m, choc en 0,5 s, renversement 0,5 s, feu ~1,2 s, voisins
et file ensuite ; 2) feu et renversement au même instant (la boule de feu cachait la citerne qui bascule) → règle V7 (feu
une fois couché, +0,8 s) ; 3) « un camion-citerne renverse sur » → `langue.pronominaux` (renverser, écraser, effondrer,
embraser, propager… suivis d'un lieu sans « se ») dans `ecrire.normaliser` et `langue.corriger` ; 4) épaves toujours en
flammes pendant « la route est rouverte » → action `eteindre` (règle V6 : 1re phrase après le dernier feu qui dit maîtrisé /
éteint / carcasses / déblayage / rouvert / circulation reprend ; jamais inventée) : flammes qui baissent en 3 s, fumée légère
12 s, systèmes three.quarks retirés (`lot.deleteSystem` : un débit nul laissait des braises) ; objet touché par le souffle
éteint avec les autres. Aussi : règle C10 (un véhicule accidenté ne repart plus : la voiture « avançait » pendant les aveux
du conducteur), étiquette d'un objet disparu masquée. Tests : `TestGizehR4`.

## Analyse de Gizeh r5 (28/11) et corrections (l'auteur : « fait tout »)
r5 : accroche, choc → renversement → feu, « se renverse » et extinction enfin bons, mais : 1) une foule à pied au milieu de
l'autoroute pendant TOUTE la vidéo (« foule rassemblée » de la phrase 9) → règle C11 (foule, témoins, engins apparaissent à
leur phrase, jamais dans l'accroche ; sauf manifestation) et E3 revue (foule resserrée, rayon 4,5 m, au bord de la route) ;
2) ambulances filmées au milieu des flammes → E5 mesure la place FINALE des véhicules en feu (le bouchon partait de -160 m)
et les secours s'arrêtent 18 m avant le 1er feu ; caméra toujours à 16 m au moins d'un objet qui brûle (`sc.distance_feu`) ;
3) bulldozer jamais vu (c'était une camionnette) → type `bulldozer` (tracteur Kenney jaune + lame), reconnu dans le scénario
(`reconstitution.valider`), règle V8 (il apparaît sur une place libre à côté de l'épave et avance vers elle) ; route
« rouverte » → règle V9 (épaves, foule, engins, secours enlevés ; `sc.rouvert` → la circulation reprend sur toutes les voies ;
flammes et fumée retirées avec l'objet) ; 4) « BUZZ INSOLITE » pour 31 morts (rédacteur en chef : « à vérifier ») →
`ecrire.etiquette` : « ACTUALITÉ » dès que le texte parle de morts / victimes (vidéos animées et classiques) ; 5) « se
renverse » raconté deux fois → consigne d'écriture + règle « repetition » (`regles.repetitions` : même fait dans 2 phrases,
sauf « deuxième / encore / aussi » → phrase réécrite par l'IA, sinon retirée). Bug trouvé : une phrase retirée laissait le
storyboard animé viser des phrases disparues (« list index out of range ») → `commun.retirer_phrase` renumérote tout le
storyboard (règles, contrôle final, vérification). Tests : `TestGizehR5`. 42 règles de reconstitution (C11, V8, V9).

## Outils trouvés par la recherche du 28/11 (choix de l'auteur : 1, 2, 3, 6 + tout 3D, voix, sons, IA, données, 720p, site)
Écartés car payants ou interdits en usage commercial (consigne de l'auteur : « évite-les ») : Open-Meteo (gratuit seulement
non commercial), TRELLIS.2 (carte graphique 24 Go), F5-TTS, Higgs Audio, VibeVoice (non commercial), Zonos (carte graphique).
- **Vraie lumière** (`robot/soleil.py`) : position du soleil (formules NOAA) d'après la date, l'heure DITE et le lieu, fuseau par
  timezonefinder (MIT) ; `realisateur.pour_rendu` → `sc.soleil` (hauteur, azimut) + moment réel si une heure est dite ;
  moteur : soleil à la bonne place, doré quand il est bas, horizon orangé au coucher.
- **Vrais ciels** Poly Haven (CC0, `modeles/ciels/`, 6 JPG légers : jour, jour_clair, couvert, coucher, crepuscule, nuit) choisis
  d'après le soleil réel et la météo (`choixCiel`).
- **Personnages animés** Quaternius Universal Animation Library (CC0, `modeles/humains/mannequin.glb`, 46 animations) : la
  personne marche, sprinte quand elle fuit, tombe et reste au sol (geste unique joué depuis son début), « pose » au choix
  (assis, soigne, parle, pousse, conduit…), couleur selon le rôle (police, pompiers, secours) ; la FOULE = 6 à 16 vrais
  personnages qui discutent puis courent. (La 2e bibliothèque a un autre squelette et pas de marche simple : non utilisée.)
- **Kenney City Kit Roads 2.2 et Industrial 2.0** (CC0) : barrières et clôtures de chantier, bennes, poteaux, panneaux stop et
  danger, portiques d'autoroute (tous les 180 m), lampadaires, piles de pont, bâtiments industriels, cheminées, cuves,
  château d'eau, éoliennes (campagne), panneaux solaires ; tous FIXES (physique.py).

- **Rendu RÉPARTI** (`realisateur._rendre_reparti`, `.github/workflows/rendu.yml`, réglage `video.rendu_machines` 4) : le
  storyboard va dans une Release temporaire `rendu-…`, 3 machines GitHub (gratuites, dépôt public) dessinent chacune leur
  morceau pendant que la machine de création dessine le 1er ; morceaux recollés SANS réencodage (coupes sur des images
  entières : 435 images = 14,5 s × 30, vérifié) ; morceau en retard (temps du 1er × 2,5 + 5 min) ou en échec = dessiné sur
  place ; Release supprimée ensuite ; tout souci = rendu entier sur place comme avant.
- **3D aux 2/3 de la résolution** (`video.echelle_3d` 0,6667, `RENDU.setPixelRatio`) puis agrandie dans la page : textes nets,
  rendu 23 % plus rapide (mesuré : 62 → 48 s).
- **Aperçu 3D en direct sur le site** (`docs/apercu.html`) : le storyboard part sur la branche avancement AVANT le rendu
  (`avancement.publier_storyboard`, fichier `sb-…`), puis est rangé avec la vidéo (`docs/donnees/storyboards/<id>.json`,
  `principal.ranger_apercu`, seuls ceux des vidéos présentes). La page joue la reconstitution dans le navigateur (sans son) :
  CODE du moteur copié dans `docs/rendu/` par `apercu.yml` (`outils/copier_moteur.sh`), modèles / polices / cartes lus sur
  raw.githubusercontent.com à la version de la vidéo (`sb.moteur` = GITHUB_SHA) ; jsDelivr ÉCARTÉ (refuse les dépôts de plus
  de 50 Mo) ; tuiles satellite prises directement chez la NASA (`TUILES_DIRECTES`). Boutons « 👁️ Aperçu 3D » sur la barre
  d'avancement et sur chaque vidéo.
- **Validation en un geste** : en tête de chaque vidéo à valider, « ✅ Valider et publier » (vert, grand) et « 🔁 À refaire »
  (ouvre le formulaire et place le curseur).

## Code du cadreur (28/11, l'auteur après la r7 : « micro-changements de plan inutiles », « plus de plan serré »)
Mesuré sur la r7 : 90 sauts d'image en 60 s (dont 40 en 2 s pendant « la route rouverte »), plans de 1,2 s, plan à 25 m
sur une petite voiture de la circulation. Règles pour TOUTES les reconstitutions :
1. **Plan moyen au minimum** : tout plan, moment fort compris, à 40 m au moins d'un véhicule (`DISTANCE_MIN`,
   `DISTANCE_MIN_PROCHE`), proportionnel pour un petit sujet (`PETITS` : personne ×0,45, chien ×0,35…) ; plus de vue
   « intérieur » du conducteur.
2. **Un plan dure de 3,5 à 8 s** (`DUREE_MIN_PLAN`, `DUREE_MAX_PLAN`, `_plans_stables`) ; le moment fort remplace le plan
   trop court d'avant ; jamais deux plans identiques de suite (remplissage alterné) ; l'accroche = UN seul plan.
3. **On coupe sur la parole** (`_sur_la_parole`) : au début de la phrase la plus proche (4 s près), jamais pendant un choc,
   une explosion ou une chute (sauf le plan de ce moment).
4. **On ne suit que le cœur de l'événement** : jamais une voiture de la circulation, du bouchon ou « la circulation reprend ».
5. **Caméra lissée** : elle suit la position CALCULÉE de l'objet (moyenne sur ±0,6 s, au sol), jamais ses secousses.
6. **Corrections une fois par PLAN** (`correctionDuPlan`, 5 instants du plan, la plus grande gardée) : sortir d'un objet,
   16 m d'un feu, objet de la scène au premier plan → la caméra monte ; mur du décor FIXE entre la caméra et le sujet → on
   tourne autour. Avant, recalculées à chaque image : la caméra sautait dès qu'une voiture passait.
7. **La circulation ne gêne jamais** : une voiture à moins de 25 m de la caméra, dans le champ devant l'action, sur la
   ligne de vue ou sur un véhicule de la scène n'est pas montrée.
8. **Règle des 180°** : tous les angles du même côté de l'action (z > 0), le spectateur ne perd jamais le sens.
9. **Lieu fermé** (tribunal, intérieur) : la caméra reste dans la salle (12 à 24 m de l'action).
Contrôle : `ffmpeg … select='gt(scene,0.12)'` sur la vidéo finie donne les vraies coupures (r7 refaite : une toutes les
4 à 8 s, sur la parole). Tests : `TestPlansLarges`.

## Analyse de Gizeh r6 (28/11, 100/100, plus bloquée) et corrections
Bons : foule au bord, bulldozer sur l'épave, circulation qui reprend, étiquette ACTUALITÉ. Défauts : la caméra se retrouvait
DANS un véhicule (mur jaune pendant l'arrestation : un rayon lancé de l'intérieur ne voit pas les murs ; voiture floue de
la circulation en gros plan) → la caméra est sortie de toute boîte d'objet visible, circulation comprise (scenes3d.js) ;
taches noires de carburant sur la route rouverte → flaques et débris retirés avec leur épave et à `sc.rouvert`.

## Règles pour TOUS les sujets futurs (28/11, l'auteur : « fait tout », puis consigne permanente de la 3D)
- **Familles de sujets** (`robot/familles.py`) : catastrophe, accident, incendie / explosion, sauvetage, crime, procès,
  disparition, manifestation, découverte, science / espace, santé, record, sport, économie, décision, techno, animal,
  célébrité, insolite (par défaut) ; reconnues dans le texte (`famille_du_texte`, plus de mots = plus de poids, les drames
  physiques d'abord) ; le type extrait par l'IA ne l'emporte que s'il colle aux mots (`famille_de`). `script["famille"]`.
- **Trames de récit en 5 temps** (`RECITS` : minute par minute, avant / après, enquête, portrait, chiffre fou, explication)
  ajoutées à la consigne d'écriture (`familles.consigne`, aussi pour « refaire »). Ton de la famille ; un DRAME (morts,
  victimes) : jamais de musique joyeuse (`familles.humeur`), étiquette « ACTUALITÉ » au moins (`familles.etiquette`) ;
  étiquettes SCIENCE, JUSTICE, RECORD, SPORT, ANIMAUX, ÇA CHANGE…
- **Tout sujet est une RECONSTITUTION 3D** (consigne permanente) : `gabarits.realiser` → une famille sans type 3D devient
  le type (`TYPES_EVENEMENT` élargi), décor d'après les LIEUX du texte (`decor_du_texte`, `MOTS_DECOR`, sinon `DECOR_FAMILLE`) →
  scénario plan par plan (`reconstitution.ecrire`, consigne élargie à tout événement réel) ; sans lieu : reconstitution
  sans carte (plus d'abandon).
- **Nouveaux décors** (scenes3d.js `decor`) : stade (pelouse rayée, tribunes pleines, projecteurs), montagne (sommets
  enneigés), désert (dunes), rivière (eau, berges, pont), aéroport (piste, aérogare, tour), gare (quais, voies, verrière),
  tribunal et intérieur (salle à 3 murs, mobilier), ferme (champs, grange, clôture), espace (Terre, étoiles). Objets
  `fusee` (flamme qui vibre) et `satellite`. Règle E7 : dans une salle, tout reste dans la pièce, aucun véhicule ; sur un
  stade, sur le terrain.
- **Animaux 3D ANIMÉS** (Quaternius CC0, `modeles/animaux/*.fbx`, `LICENCE.md`) : chien, chat, loup, renard, cheval,
  vache, mouton, cochon, lama, zèbre, aigle, oiseau, poussin, poisson, piranha, baleine. Gardés en FBX (la conversion en .glb
  abîmait le squelette : animaux réduits à un point) et lus par le FBXLoader de Three.js (vendor/addons, MIT) ; copiés avec
  leur squelette (`SkeletonUtils`), couleurs par partie (`COULEURS_ANIMAUX`), sens vérifié de profil (`A_L_ENVERS` : renard,
  aigle). L'animation suit l'action (`poseAnimal` : repos, marche, course pour une fuite, vol, nage), calculée d'après t
  seulement. Règles : un oiseau vole, un animal peut fuir, une vache ne vole pas ; caméra plus proche des petits sujets
  (`realisateur.PETITS`).
- **Scènes d'explication** = COMPLÉMENTS posés sur la 3D ou entre deux plans (moteur.js) : `echelle` (deux colonnes, la
  référence et sa taille viennent du ROBOT : `familles.REFERENCES`, tour Eiffel, Everest, baleine bleue, TGV…, « × 12 »),
  `avant_apres` (rideau AVANT → APRÈS), `courbe` (évolution point par point), `fond` (fond animé aux couleurs de la famille
  quand il n'y a ni carte ni 3D). Extraites par l'IA (`gabarits.CONSIGNE` : comparaisons, avant_apres, evolutions, citations,
  pictos) et validées (`realisateur.valider` : chiffre absent du texte / référence inconnue = scène refusée). Accroche
  toujours illustrée (chiffre géant ou pictogramme) ; jamais 2 phrases de suite sans visuel ; emoji 📅 (« July 17 » en
  anglais) → 🗓️. Tests : `TestFamillesEtExplications`, `TestReconstitutionPourTousLesSujets`.
- **Son de chaque décor et de chaque animal** (`realisateur.AMBIANCES`, `CRIS`, sons CC0 dans `sons/reconstitution`) :
  foule au stade / sur une place, oiseaux à la campagne, à la ferme, en forêt, rivière, vent en montagne et au désert,
  marteau du juge au tribunal, moteur de la fusée ; aboiement, miaulement, bêlement, meuglement, trot quand l'animal entre
  en scène (jamais deux cris en même temps) ; pas d'oiseaux sur un brasier.
- **Apprendre des résultats** : la fiche de chaque vidéo garde `famille` et `gabarit` ; stats.json → `familles` ;
  `buzz.facteur_famille` : une famille qui fait plus de vues sur NOTRE chaîne passe devant (×0,6 à ×1,8). Courbe de
  rétention : l'auteur envoie la capture de TikTok Studio, on cale les règles sur l'instant où les gens partent.

## PAUSE de l'ancien modèle (27/11, demande de l'auteur)
En attendant que le nouveau style soit validé : `publication.auto` et `creation.auto` = false (reglages.json) ; les 11
vidéos de l'ANCIEN style non publiées sont « écartées » (`ecartee_pause`, réversibles depuis le site) ; la santé de la nuit
ne refait plus aucune vidéo quand la création automatique est coupée. Les 4 vidéos publiées de l'ancien style ont été
supprimées de TikTok par l'auteur (0 vue) : `retiree_le` + `supprimee_par_auteur` (pas d'alerte, comptes non pénalisés).
Pour reprendre : remettre les deux réglages « auto » dans Réglages.

## IA de secours ajoutées (26/11, demande de l'auteur « n'as-tu pas trouvé d'autres IA de secours ? »)
Listes communautaires (awesome-free-llm-apis) relues ; retenues = gratuites, sans carte, usage commercial non interdit :
- **GitHub Models** (`github`) : jeton de la tâche (`GITHUB_MODELS_TOKEN: ${{ github.token }}`, permission `models: read`),
  AUCUNE clé à créer ; voit les images (gpt-4.1-mini, gpt-4o-mini) ; catalogue https://models.github.ai/catalog/models lu
  pour les secours (`supported_input_modalities`) ; limites par modèle et par jour.
- Facultatives, actives dès que l'auteur ajoute la clé gratuite : **Cerebras** (`CEREBRAS_API_KEY`, texte), **Cloudflare
  Workers AI** (`CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`, 10 000 neurones/jour, voit les images), **Z AI**
  (`ZAI_API_KEY`, GLM « flash », voit les images). `ia.a_cle(f)` (clé + n° de compte), `ia.VISION_ORDRE`.
- ÉCARTÉES : Cohere (usage NON commercial), NVIDIA NIM (prototypes seulement, production = licence payante), Kilo Code /
  Requesty (gardent et réutilisent les textes), petits services inconnus.

## Avant d'envoyer
`python -m unittest discover -s tests` (aucun appel réseau ni IA ; ffmpeg nécessaire pour l'essai complet). Essai sans IA :
`SIMULATION=1 python -m robot.principal --libre "Essai"`. ⚠️ Cet essai local écrit dans `docs/donnees` et `docs/miniatures` : `git checkout docs/ && git clean -fd docs/miniatures` AVANT d'envoyer (26/11 : une fausse vidéo d'essai est partie sur le site). Site : servir `docs/` et l'ouvrir à 400 px de large.

## Dictionnaires phonétiques COMPLETS et voix Qwen3 (28/11, l'auteur : « les dictionnaires de phonétique entiers et complets »)
Constat : « Caire » dit « Kaïr » (mot mal APPRIS par le robot, aussi Ring → Rineg, Road → raode, Khaled → Kalde : 9 erreurs
retirées de `docs/donnees/prononciation.json`). Désormais, par ordre de priorité (`prononciation.charger`) :
1. mots de l'auteur (Réglages → Prononciation) ; 2. **dictionnaire mondial écrit à la main** `robot/donnees/phonetique_monde.json`
(330 noms de l'actualité par langue : arabe, turc, russe, ukrainien, chinois, japonais, coréen, hindi, anglais, espagnol,
portugais, allemand, italien… ; écriture identique au nom = « bien lu tel quel », protège d'une erreur d'apprentissage ;
jamais réappris par le robot) ; 3. mots appris par le robot.
**Wiktionnaire français ENTIER** (CC BY-SA 4.0, extrait kaikki.org) : `outils/dictionnaires_phonetiques.py` le lit en continu
(7,5 millions de pages, 235 langues, 5 millions de prononciations, dont 1,7 million en français, noms propres du monde entier :
Caire, Khaled, Shenzhen, Kharkiv, Pyongyang…) → Release « dictionnaires » (`phon_<langue>.tsv.gz`, 28 Mo), refaite chaque
mois par `dictionnaires.yml` ; `phonetique.complet(langue)` passe avant WikiPron ; WikiPron aussi en 15 langues
(`phonetique.LANGUES`, `api_langue`, `references`). L'IA des noms étrangers reçoit ces prononciations de référence
(`_refs_texte`) ; sans IA, la conversion de la prononciation française. Cache creer.yml `phonetique-v3-<mois>`.
Tests : `TestDictionnairesPhonetiques`.
- **Qwen3-TTS 0.6B = VOIX PAR DÉFAUT depuis le 28/11** (choix de l'auteur après écoute des deux ; Apache 2.0,
  `robot/qwen_voix.py`, voix `qwen-bernard`, même voix imitée bernard.wav) : `commun` + `reglages.json` + site (Réglages →
  Voix : Homme Qwen3 / Homme Chatterbox / Femme). Panne → Chatterbox (homme), puis Kokoro (femme) (`voix._preparer`,
  `_tentes`). Espace à part ~/venv-qwen + modèle dans ~/.cache/hf-qwen (`HF_HOME`), en cache dans creer.yml et essai.yml
  (`qwen-v1-py312-0.1.1`) ; installé à la volée sinon (`voix._python_qwen`). Accélérée (`0,90 / vitesse`, demande de
  l'auteur). `VOIX_QWEN=0` pour la couper. Essai de la nuit : Qwen3 puis Chatterbox. Tests : `TestVoixQwenParDefaut`.
- **Sons Freesound** (`robot/freesound.py`, CC0 seulement, clé gratuite facultative `FREESOUND_API_KEY`) et **GDELT**
  (`sources.gdelt`, presse mondiale, 2 appels espacés de 6 s) ajoutés. Écartés : Sonniss (refuse les robots, 403), Stable
  Audio (dépendances incompatibles), IA locale qui voit SmolVLM / Moondream (jugements faux à l'essai).

## Vitesse de fabrication (28/11, l'auteur : « la construction met une éternité », « le maximum de machines », « tous les cœurs »)
Mesuré sur Gizeh r7 (1 h 50) : rendu 3D 42 min + contrôle final 44 min (l'IA regardait la vidéo FINIE, un défaut = toute la
vidéo redessinée). Corrigé :
- **Contrôle final de la 3D gardé + redessin PARTIEL** (idée de l'auteur, 28/11) : l'IA regarde de nouveau la vidéo FINIE ;
  une correction ne redessine que les passages qui changent (`realisateur.rendre_partiel`, appelé par `rendre` quand une
  vidéo existe déjà) : images de l'ancienne et de la nouvelle version toutes les 0,5 s comparées (`image_changee` : le moteur
  est exact, 2 dessins de la même version ne diffèrent que d'un bruit de carte < 0,01 ; une étiquette changée = 0,68 % de
  pixels nets), passages différents ±1 s arrondis aux secondes, vidéo découpée en tranches d'1 s sur ses images-clés
  (`-force_key_frames` à chaque seconde entière dans `rendre.mjs`, `-segment_time_delta` d'une demi-image), tranches
  remplacées, recollées SANS réencodage, nombre d'images vérifié (exact, sinon rendu complet). Durée changée (voix refaite)
  ou plus de 70 % à refaire = rendu complet réparti. Essai Gizeh 20 s : 8 s redessinées en 2 min au lieu de 4 min 30, 600
  images sur 600, seule la carte corrigée change. Le contrôle sur images fixes AVANT le rendu reste (corrige l'essentiel sans
  rien redessiner). Étiquettes de l'IA mal écrites retirées (`_etiquettes_sans_faute`, « TRANSPORT DE PÉROLE » de la r7).
  Tests : `TestRedessinPartiel`.
- **3D contrôlée AVANT le rendu sur images fixes** (`rendre.mjs --images t1,t2…` → `realisateur.apercus`,
  `controle.regarder_3d_avant_rendu`, crochet `avant_rendu` de `montage.monter_anime`) : une image par phrase filmée en 3D
  (16 images en 15 s pour Gizeh), l'IA juge, `corriger_anime` corrige (2 tours), puis la vidéo n'est dessinée qu'UNE fois ;
  `script["_3d_regarde"]` : le contrôle final passe directement aux corrections du 2e niveau. Test : `TestControle3DAvantRendu`.
- **Rendu réparti sur le maximum de machines SANS risque** : `realisateur.places_libres` compte les tâches GitHub en cours
  (limite 20 d'un compte gratuit, marge 2, une création = 2) ; jusqu'à 12 machines (`MACHINES_MAX`, réglage
  `video.rendu_machines` 12) ; au-delà, l'installation (~2-3 min) coûte plus que le dessin. Morceau en retard = dessiné sur
  place (jamais de vidéo cassée).
- **Cœurs** : SwiftShader occupe déjà les 4 cœurs de chaque machine (mesuré : 6 s de feu en 133 s avec 2 ou 4 dessins en
  parallèle) → réglage `--processus` inchangé. Coût mesuré : ~0,74 s par image et par machine sur un passage de feu.

## Analyse de Gizeh r8 (28/11, 34 min de fabrication au lieu de 1 h 50, « à vérifier » 75/100) et corrections
- Carte sans épingle ni zoom : « Le Caire, Égypte » introuvable (Photon / OpenStreetMap refusent souvent GitHub) →
  `carte._geonames` : secours HORS LIGNE GeoNames (villes > 15 000 hab., noms dans toutes les langues, CC BY 4.0) ; ce qui
  suit la virgule doit être la région ou le pays (« Middletown, Iowa » ≠ Middletown du New Jersey → rien plutôt qu'une
  fausse épingle), sinon la plus peuplée.
- Pays en aplat rouge opaque sur le satellite → voile léger (`moteur.js`, 0,10 + 0,16, contour gardé).
- Étiquette « RENVERSEMENT DU POIDS LO » (coupée à 24 signes) → coupure au mot entier (`reconstitution.valider`) et
  `_etiquettes_sans_faute` refuse tout mot de 2 lettres ou plus inconnu (unités km, h… permises).
- Plan rapproché au milieu des épaves sur le bulldozer (angle « côté » du scénario = plan de choc) → un plan rapproché
  imposé n'est gardé que si un vrai choc / explosion / chute arrive à l'objet filmé à ±3 s, sinon plan large
  (`plans_camera`). Tests : `TestCorrectionsGizehR8`.

## Analyse de Gizeh r9 (28/11, 100/100, 62 min) et corrections
Bons : nuit réelle (17 h 40 en novembre au Caire), carte satellite de nuit avec voile léger, choc → feu → secours, 3D
contrôlée avant le rendu (5 défauts vus, 10 plans passés en large), rendu sur 12 machines en 4 min (2 fois).
Défauts : 1) épaves en feu jusqu'à la fin alors que la règle V6 avait placé l'extinction : au contrôle final, l'IA « ne
voyait pas le bulldozer » et `corriger_anime` a RETIRÉ les actions de la phrase (extinction + bulldozer) → jamais retirés :
`eteindre`, `arroser`, et les actions des secours / engins / personnes ; 2) 18 min de redessin partiel de 42 s sur UNE
machine (phrase redite au 2e tour = sous-titres décalés) → redessin partiel seulement pour ≤ max(10 s, 15 % de la vidéo),
sinon rendu complet réparti (~4 min). Tests : `TestCorrectionsGizehR9`.

## Analyse de Gizeh r10 (28/11, 100/100, 20 MIN de fabrication) et correction
Bons : le feu s'éteint (règle V6 gardée), « voie rouverte » propre (V9 : 9 objets enlevés, circulation qui reprend), plans
longs et stables (5 coupures en 69 s), 3D vue avant le rendu, 2 rendus complets sur 12 machines (3 min chacun).
Défaut : 51-60 s, la caméra suivait de petits « techniciens » de nuit → 9 s de route vide et sombre. Règle : un personnage
SECONDAIRE (personne, foule) n'a jamais un plan pour lui seul, plan large sur le cœur de l'événement (sauf s'il est le
sujet principal) (`realisateur._cam`). Test : `TestCorrectionsGizehR10`.

## Cohérence de l'histoire et rejeu de Gizeh (29/11, l'auteur : « plus on corrige, moins l'histoire est précise »)
Scan de la r10 : 21 erreurs (voiture du choc remplacée par une autre, bus jamais en feu, « 40 ambulances » jamais vues,
plan de 38 s, carte sans épingle, chiffres du bilan jamais affichés, question posée au milieu, « bilan s'aligne à »…).
Cause de la régression : chaque correction (physique, critique, contrôle 3D) modifiait la scène SANS revérifier qu'elle
racontait encore le texte. `robot/coherence.py`, appliqué à CHAQUE vidéo :
- `corriger_texte` (étape texte) : tournures fautives, une seule question (à la fin ; une question au milieu est retirée
  ou réécrite en phrase de faits par l'IA), `script["question"]` = la vraie dernière question (`question_finale`).
- `corriger` (après la réalisation, et de nouveau après le réalisateur critique) : qui percute = ce que dit le texte ;
  chaque véhicule cité en feu brûle ; « N ambulances » = des ambulances visibles ; la caméra suit les secours et engins
  cités (`sc.suivis`) ; fumée épaisse si le texte en parle ; chaque chiffre du bilan devient une étiquette (« 21 BLESSÉS »).
- `examiner` (étape regles) : la reconstitution finale est comparée au texte (plan > 9,5 s, mauvais véhicule, épave qui
  repart, feu dit mais pas montré, question pas à la fin, carte sans épingle, chiffre jamais affiché) → problème GRAVE
  (« à vérifier », jamais publiée seule).
Aussi : `realisateur._combler` (jamais un plan de plus de 8 s), épingle trouvée sans l'article (« du Caire »), horloge
cachée sans heure dite, étiquettes écartées et jamais coupées au bord, voitures du bouchon cachées près de la caméra.
**Rejeu** `tests/test_coherence.py` (vraies données de la r10 dans `tests/donnees/rejeu_gizeh`) : les 21 défauts doivent
être trouvés sur l'ancien storyboard et `examiner` doit rendre zéro écart après correction. **Toute modification doit garder
ce rejeu au vert.**
- **Causes de la régression corrigées (29/11, l'auteur : « corrige aussi les causes »)**. Causes : 1) aucune référence
  commune entre les étapes qui modifient la scène ; 2) aucune correction vérifiée après coup ; 3) chaque correctif essayé sur
  la DERNIÈRE vidéo seulement ; 4) une version pouvait être moins fidèle que la précédente sans alerte ; 5) refaire le texte
  pouvait perdre des faits. Remèdes (`coherence.py`, bas du fichier) : **fiche des faits** `contrat` (tirée du texte seul :
  choc, qui percute, explosion, renversement, feu, véhicule cité en feu, secours cités, chiffres, une seule question, épave
  qui ne repart pas) et `verifier` ; **garde** `garde(script, nom, fonction)` autour de CHAQUE correction (règles physiques,
  réalisateur critique, corrections de la 3D avant le rendu et sur la vidéo finie) : fait perdu → réparation, sinon
  correction ANNULÉE en entier (`_conflits`, au journal « 🛡️ ») ; **note d'histoire** (faits montrés / faits) dans la fiche
  de la vidéo (`histoire`), comparée à la version précédente (`_histoire_avant`, rangée par `refaire.preparer`) : moins
  fidèle = grave ; **faits perdus** par un texte refait (`faits_du_texte`) : réécrit une fois en les gardant, sinon grave.
  Tests : `TestToutesLesFamilles` (explosion, accident, inondation, manifestation + Gizeh, sans IA), `TestGardeDesCorrections`
  (300 corrections au hasard ne font perdre aucun fait), `TestVersionsEtTexte` (dont : tout nouveau correcteur de la scène
  dans principal.py doit passer par la garde). **Toute nouvelle étape qui modifie la scène passe par `coherence.garde`.**
- **Rien d'inventé, tout vérifié dans la presse (29/11, PRIORITÉ de l'auteur : « reconstruction précise, faits bien réels »,
  pour toutes les vidéos)** : `coherence.inventions` / `retirer_inventions` (un événement montré — explosion, choc,
  renversement, feu, effondrement, naufrage — que le texte ne raconte nulle part est retiré ; compté par `verifier`, donc
  la garde refuse toute correction qui en ajoute un) ; `coherence.non_sources` / `sourcer_texte` (étape texte : chaque fait
  de la fiche — chiffres du bilan, choc, feu, explosion, renversement, qui percute — doit se retrouver dans au moins un
  article, français ou anglais ; sinon la phrase est revérifiée par une 2e IA contre les articles ; reste sans source =
  GRAVE à l'étape regles, jamais publiée seule). Tests : `TestRienDInventeToutSource`.
- **Témoins visuels (29/11, l'auteur : « tenir compte des articles ET des vidéos de ces événements, dans les articles ou tout
  autre média »)** : `robot/temoins.py`, étape réalisation. Vidéos TikTok de l'événement publiées par les médias suivis
  (`citations.videos_du_meme_evenement`, 5 au plus), vidéos intégrées aux articles (`videos_de_page` : og:video, <video>,
  <source> ; 60 premières secondes), photos des articles (`citations.photos_presse`) → 4 images par vidéo regardées par l'IA
  qui voit (`CONSIGNE` : seulement le VISIBLE : moment, météo, route et voies, terre-plein, immeubles, véhicules type /
  couleur / état, feu, fumée, foule) → `fusionner` (un détail vu sur 2 images au moins ET majoritaire) → `script["_visuel"]`
  (gardé au refaire). Emploi : pseudo-article « ce que montrent les vidéos et photos » donné aux IA de la reconstitution
  (`texte_pour_ia`, JAMAIS au texte dit) ; `appliquer` pose les détails vus dans la 3D (moment si aucune heure dite, pluie,
  brouillard, voies, terre-plein, immeubles, couleurs des véhicules, fumée noire) — jamais un événement ; `confirme` : un fait
  vu compte comme sourcé (`coherence.non_sources`). Les vidéos ne sont JAMAIS montrées (style 100 % fabriqué) : référence
  seulement. Fiche de la vidéo : `temoins` {images, vu}. Tests : `TestTemoinsVisuels`.
  **Plus d'images, plus de détails (29/11, l'auteur : « bien plus de 4 images par vidéo »)** : 16 images par vidéo
  (`IMAGES_PAR_VIDEO`, `_instants` : le milieu de CHAQUE plan détecté par `vision.scenes`, complété par des instants réguliers,
  0,6 s d'écart au moins ; images presque identiques écartées par empreinte), 120 images regardées au plus (`IMAGES_MAXI`,
  `_repartir` : à tour de rôle dans chaque source, aucune oubliée). La consigne relève aussi : phase avant / pendant / après,
  éclairage public, glissières, pont / échangeur, hauteur des immeubles, sol, végétation, NOMBRE de chaque véhicule, côté des
  dégâts, position sur la route, où brûle le feu, hauteur des flammes, sens de la fumée, flaque, débris, taille de la foule,
  travail des secours, repères lisibles (enseignes, panneaux). `fusionner` : nombres médians, repères vus 2 fois, ce qu'on voit
  par phase. La fiche visuelle est aussi la RÉFÉRENCE du contrôle de la 3D (`controle._regarder_anime` : un écart flagrant
  avec les vraies vidéos = défaut « incohérence »). Tests : `TestTemoinsDetailles`.
  **Seulement l'événement PRÉCIS + reconstitutions des autres en inspiration (29/11, l'auteur)** : chaque vidéo (TikTok,
  article) et chaque photo est d'abord VÉRIFIÉE (`verifier_groupes`, `CONSIGNE_VERIF` : 4 images + son texte, comparés à
  `evenement_de` = titre, lieu, récit du texte) : seules « oui » + « images_reelles » deviennent témoins ; « non » / « doute » /
  plateau / carte écartés (journal « 👁️ écartées » avec la raison ; IA indisponible = doute = écartée) ; puis `ecarter_intrus`
  retire une source qui contredit toutes les autres (autre moment ET autre lieu). Les RECONSTITUTIONS 3D d'autres rédactions
  (« oui » + « reconstitution_3d », ou comptes `buzz.COMPTES_RECONSTITUTION` : curioverse.actu, bonnequestion.tv,
  vudenhaut.fr, relevés par le buzz pour référence SEULEMENT — jamais des sujets, jamais cités : `videos_du_meme_evenement(
  reconstitutions=False)` par défaut) : 24 images analysées plan par plan (`inspirer`, `CONSIGNE_INSPIRATION` : vue, ce qui est
  montré, objets, positions, actions, étiquettes, effets) → `script["_visuel"]["inspiration"]` → pseudo-article
  `inspiration_pour_ia` donné à l'IA du scénario (même mise en place, positions, trajectoires, ordre et angles des plans, avec
  NOS modèles, sans copier graphismes ni textes, sans événement que notre texte ne raconte pas). Tests :
  `TestEvenementPreciseEtReconstitutions`.

## Analyse de Gizeh r11 (29/11, 26 min, « à vérifier » 65/100 — le rédacteur en chef a bloqué) et corrections
Bons : 14 sources réelles vérifiées (161 images, 94 de l'événement), détails vus appliqués (nuit, citerne blanche, fumée noire,
couleurs des secours), fiche des faits 11/11, chaque fait sourcé, règles et histoire « ✅ ». Défauts → règles pour TOUTES les
vidéos : 1) « Le parquet arrêté le conducteur » (LanguageTool proposait « arrêté » avant « arrête ») → `langue.meilleure_suggestion`
(la plus proche sans accents, même fin de mot) ; 2) « quinze blessés » puis « 21 blessés » → `coherence._bilan_sans_contradiction`
(le DERNIER chiffre est gardé, le périmé devient « des blessés ») ; 3) nombres écrits en LETTRES ignorés (« Quarante ambulances »
sans renforts) → `coherence.en_chiffres` pour toute l'analyse (jamais « un / une ») ; chiffres de CHOSES affichés à partir de 3
(`compte_utile`) ; 4) « bascule » non reconnu → renversement retiré comme « inventé » → `RENVERSE` élargi (bascule, couché, sur le
flanc / le toit) et un événement VU sur les vraies vidéos n'est jamais « inventé » ; 5) « rappelant un océan d'obsidienne »,
« Imagine-toi… » → `_sans_remplissage` (comparaison retirée, phrase d'imagination retirée) ; 6) caméra sur les pompiers au lieu du
bulldozer qui retire l'épave → `suivis` : celui qui AGIT à la phrase d'abord ; 7) 0 reconstitution analysée alors que 4 vidéos du
Caire existaient (coupées par la limite) → places RÉSERVÉES (`temoins.RECONSTITUTIONS_MAXI` 4, `citations` : 10 candidates à part).
Tests : `TestCorrectionsR11`.
- **r12 bloquée plus d'une heure (29/11)** sur les témoins visuels : un regard raté de l'IA qui voit essayait TOUS les modèles
  de tous les fournisseurs (pauses de 15 s, 180 s d'attente chacun), une soixantaine de regards à la suite. Corrigé :
  `ia.regarder_json(delai=)` (plus d'autre modèle après le délai), `temoins` : 90 s par regard (`DELAI_REGARD`), 3 regards
  ratés de suite = IA saturée → arrêt (`Arret`), budget de 12 min en tout (`BUDGET_S`, téléchargements arrêtés à mi-budget),
  regards par 3 en même temps (`_en_parallele`), durée au journal (« 👁️ témoins visuels faits en … min »). Les témoins aident
  la 3D mais ne retiennent JAMAIS la vidéo. Tests : `TestTemoinsNeBloquentJamais`.
- **Camion de carburant = camion-citerne (29/11, l'auteur dans l'aperçu de la r12 : « un petit véhicule normal se renverse au
  lieu du camion-citerne »)** : le texte disait « un camion transportant du carburant » (sans le mot « citerne ») → petit camion
  de livraison Kenney (9 m). `coherence.est_citerne` (texte, titre du sujet `script["sujet_titre"]`, ou citerne VUE sur les vraies
  vidéos ; `CITERNE` : transporte / chargé de carburant, essence, gaz, pétrole, produits chimiques…, « camion de carburant »,
  tanker) → `corriger` change le camion principal en citerne dans TOUTES les scènes (circulation et bouchon jamais touchés),
  `gabarits` aussi, et le fait « type:citerne » est dans la fiche des faits (la garde refuse toute correction qui le défait).
  Tests : `TestCamionDeCarburant`.

## Analyse de Gizeh r12 (29/11, 31 min, « à vérifier » 55/100) et corrections
Bons : témoins en 8,6 min (15 sources, 105 images de l'événement), reconstitution de @curioverse.actu analysée (30 plans),
fiche des faits 10/10. Défauts → règles : 1) petit camion au lieu de la citerne (« camion transportant du carburant ») → voir
« Camion de carburant = camion-citerne » ; 2) **Gemini et Groq mis de côté pour TOUTE la fabrication** à cause d'une limite
À LA MINUTE (Groq écrit « billing » dans son message par minute, Gemini « quota ») → extraction des faits, scénario 3D,
réalisateur critique et contrôles de la 3D partis en secours (« recette d'après le texte seul ») : `ia.limite_minute` (« per
minute », TPM / RPM, « retry in 41 s » = passager, jamais du jour), corps des erreurs lu sur 2 500 signes, regards des témoins
par 2 (`EN_PARALLELE`) ; 3) « 6 000 personnes » affiché « 000 PERSONNES » et une statistique nationale prise pour le bilan →
`en_chiffres` lit les milliers, `stat_generale` (l'an dernier, chaque année, par an…) exclue du bilan ; 4) « le nouveau texte
a perdu 15 blessés » alors que ce chiffre périmé avait été retiré exprès → `faits_du_texte` ne garde que le DERNIER chiffre de
chaque bilan. Tests : `TestCorrectionsR12`.

## Analyse de Gizeh r13 (29/11, 20 min, « à vérifier » 40/100) et corrections
Bons : enfin le CAMION-CITERNE (noir, comme sur les vraies vidéos), 14 sources réelles (115 images de l'événement, le plateau
de TF1 écarté), reconstitution de @curioverse.actu analysée (30 plans), extraction des faits ET scénario par une vraie IA
(plus de secours), 40 ambulances en renforts, fiche des faits 13/13. Défauts → règles : 1) « 21 BLESSÉS » perdu (3 étiquettes
au plus, prises par « FLAMMES NOIR », « DEGAGER ») → `realisateur.etiquettes_prioritaires` (bilan d'abord, jamais un verbe
seul à l'infinitif, pas de doublon) ; 2) « 40 ambulances » introuvable alors que l'article disait « une quarantaine » /
« forty » → `coherence.nombre_ecrit` (lettres FR + anglais, « une quarantaine », « about 40ε ») ; 3) phrases AJOUTÉES pour
allonger posées à la fin (les ambulances arrivaient après la réouverture de la route) → l'IA donne « apres » et
`controle.place_ajout` les remet à leur place dans le récit ; 4) « le feu a rapidement envahi plusieurs bus bondés » redit
plus loin → `coherence._sans_doublons` (60 % des mots déjà dits = redite retirée) ; « La scène a été filmée… » = remplissage ;
5) le dernier écran (question + « abonne-toi ») était jugé comme une reconstitution (« encadré jaune qui cache la scène ») →
jamais regardé par le contrôle 3D. Tests : `TestCorrectionsR13`.

## Analyse de Gizeh r14 (29/11, 26 min, 90/100, « à vérifier ») et corrections
Bons : citerne noire percutée par la voiture, renversement → fuite → feu → bus et bouchon en feu, étiquettes 24 VOITURES ET
MOTOS / 31 MORTS / 21 BLESSÉS, fiche des faits 14/14, chaque fait sourcé, rendu sur 12 machines (7 min 40). Défauts → règles :
1) **seul problème restant = une voix jamais refaite** : au contrôle final, quand la 3D n'avait rien à corriger, la boucle
s'arrêtait AVANT de refaire la phrase mal prononcée → les autres problèmes (voix…) sont toujours corrigés (`corrige_3d`) ;
2) « Un bulldozer dégage les épaves calcinées » joué pendant que le feu s'éteignait (flammes qui cachaient le bulldozer) →
règle V6 : une phrase de l'APRÈS (épaves calcinées, déblaiement, route rouverte) suppose le feu éteint → extinction pendant la
phrase d'avant (si elle ne parle plus du feu) ; 3) police arrêtée à 64 m pour l'arrestation (E5 comptait les feux ÉTEINTS) →
seul un feu encore allumé à l'arrivée compte ; 4) « Des images montrent des colonnes de fumée noire » racontée après la
réouverture (la 3D, sans feu, était jugée fausse) → `coherence._feu_a_sa_place` la remet avant la fin du feu ; 5) « une
quarantaine d'ambulances » jamais affiché → `en_chiffres` : « une quarantaine » = 40 (« des dizaines » jamais changé) ;
6) étiquettes d'objets HORS champ ramenées au bord et superposées → cachées (scenes3d.js). Tests : `TestCorrectionsR14`.

## Analyse de Gizeh r15 (29/11, 69 MIN, « à vérifier » 40/100) et corrections
Bons : feu maîtrisé avant le bulldozer (V6), 40 AMBULANCES affichées (4 ambulances en renfort), fiche des faits 16/16, route
rouverte propre (V9). Défauts → règles pour TOUTES les vidéos : 1) **la même phrase (« Mostafa Madbouly ») refaite 4 fois, une
fois par tour, et toute la 3D redessinée à chaque fois (4 × 7 min)** → l'échelle de la voix (nouvelle prise → mots simplifiés →
phrase retirée) se fait EN ENTIER dans `corriger_ecrans`, sans redessiner (Whisper juge chaque prise) ; 6 prises au plus
(`prises`), puis laissée au bulletin ; la phrase est retirée si la vidéo garde 62 s d'après les durées RÉELLES (`_duree_sans` ;
l'estimation disait < 62 s pour 71 s), jamais une phrase qui porte un fait (`coherence.phrase_essentielle`) ; 2) « 4 blessés dans
un état critique » pris pour un 2e bilan → « 21 blessés » RETIRÉ du texte et « 4 BLESSÉS » affiché → `coherence.partiel` (état
critique, entre la vie et la mort, dont / parmi eux ; « graves / légers » seulement pour la contradiction) : une partie du bilan
n'est ni le bilan ni une contradiction ; 3) rédacteur en chef : « 25 novembre 2026 est dans le futur » → `ia.date_du_jour()`
ajoutée à la consigne de CHAQUE IA ; 4) carte satellite de jour jugée « incohérente » pour un drame de nuit → `CONSIGNE_3D` : une
carte est toujours une image de jour. Non corrigé (extérieur) : « aucune 2e IA disponible » (Mistral 402, OpenRouter limite du
jour, GitHub Models en panne, Groq `llama-3.1-8b-instant` retiré) → règle « faits non vérifiés ». Tests : `TestCorrectionsR15`.

## Analyse de Gizeh r16 (30/11, 54 min, « à vérifier » 75/100) et corrections
Bons : IA remises à zéro → texte écrit par Groq, vérifié par Gemini ET OpenRouter (plus de « faits non vérifiés »), rédacteur
en chef sans « date dans le futur », 31 MORTS / 21 BLESSÉS / 40 AMBULANCES affichés, fiche des faits 14/14, voix refaite sans
rendu par essai (2 phrases au 1er tour, réglées). Seul problème restant : « le nouveau texte a perdu 31 morts ». Défauts →
règles : 1) « 31 personnes périssent » ≠ « 31 morts » pour `faits_du_texte` → personnes + verbe de mort (périssent, ont péri,
perdent la vie…) = morts, nombres en lettres lus ; 2) « Plus de deux douzaines de voitures et motos » dit 2 fois (l'estimation à
3,5 mots/s disait la vidéo trop courte sans la redite : 59,7 s estimées pour 66,7 s réelles) → avec des articles, la redite est
retirée et des FAITS des articles ajoutés à sa place (`controle_texte_ajout`, revérifiés par une 2e IA) ; 3) « …les blesses Le
ministère de la Santé élève… » (deux phrases collées sans point) → `coherence._phrases_collees` (article / pronom en majuscule
après un mot en minuscules, sauf après une préposition : « à La Réunion »). Durée : 3 rendus complets (voix redite au contrôle
final, puis redite retirée par les règles) ; un rendu complet = ~7 min. Tests : `TestCorrectionsR16`.

## Analyse de Gizeh r17 (30/11, 67 min, « à vérifier » 90/100) et corrections
Bons : « 31 morts » plus jamais « perdu », texte vérifié par Gemini et Groq, 31 MORTS / 21 BLESSÉS / 40 AMBULANCES, fiche des
faits 13/13 ; une voix ratée n'est plus redessinée au-delà de 6 prises. Défauts → règles pour TOUTES les vidéos : 1) **bulldozer
invisible, feu jamais éteint** : « Un bulldozer retire l'épave CALCINÉE d'une voiture » mettait le feu à la voiture À CETTE
phrase (`coherence.corriger`, « calciné » = feu) → une phrase de l'APRÈS (épave, carcasse, retire, dégage, rouvert, rétabli,
maîtrisé…) fait brûler l'objet à la 1re phrase du feu ; et « la circulation est progressivement rétablie » n'était pas lue par
V6 → `physique.EXTINCTION` accepte jusqu'à 3 mots entre « circulation / trafic » et « reprend / rétablie » ; 2) **même phrase
refaite 6 fois pour rien** (« …Caire à Warraq près de Gizeh brûle » : Whisper écrit « Warak », « Guizé ») → `voix.ressemblance`
compare au SON (`_son` : qu/k, gu/g, h muet, lettres doublées, finales muettes) ; un mot entendu qui sonne comme l'écrit compte
comme compris (une vraie erreur reste refusée, essai : 0,80 < 0,85) ; 3) « Gizeh → Jizé » : l'IA des noms étrangers renvoyait
un nom NON demandé (Gizeh, déjà « Guizé » dans le dictionnaire mondial) → `preparer_etrangers` ne garde que les noms demandés.
Tests : `TestCorrectionsR17`.

## Analyse de Gizeh r18 (30/11, 30 min, 100/100) et correction
Bons : 1 seul rendu complet (4 min sur 12 machines), voix jugée au son (plus aucune phrase refaite pour rien), feu éteint à la
phrase d'avant le bulldozer (V6), bulldozer jaune visible sur l'épave, route rouverte propre, 31 MORTS / 21 BLESSÉS /
40 AMBULANCES, fiche des faits 13/13, texte vérifié par Gemini et Groq. Défaut vu malgré 100/100 : une PHRASE-FLEUVE de 4
phrases collées sans point ni majuscule (« le ministère de la Santé a levé… l'état d'urgence le procureur général a ouvert…
des analyses ADN sont en cours… Le bilan grimpe à 31 morts », 14 s sous une seule scène) → `coherence.decouper`, à la FIN de
l'étape texte (après la vérification des sources, qui l'avait produite) : phrases séparées aux points, phrase de plus de 12 mots
coupée avant un article / pronom qui suit un nom (pas un mot de liaison ni un participe) et dont le verbe suit de près
(« urgence | le procureur général a… »), plus de 32 mots = coupée de toute façon, majuscule au début. Tests : `TestCorrectionsR18`.

## Séisme de Los Angeles (30/11, magnitude 5, 1re vidéo après Gizeh) : premières corrections
Défauts vus sur l'aperçu → règles pour TOUTES les vidéos : 1) **destruction inventée** : « pas de gros dégât, une cheminée
effondrée » mais deux immeubles s'effondraient et la foule fuyait (`gabarits._naturel` les ajoutait toujours) → un immeuble ne
s'effondre que si le texte dit qu'un BÂTIMENT s'est effondré (et jamais avec « pas de gros dégât », `SANS_DEGATS`), la foule ne
fuit que si le texte dit fuite / évacuation, l'arbre de la tempête ne tombe que si c'est dit (`_phrase_si` : jamais de phrase
par défaut) ; 2) « 5 MAGNITUDE » → « MAGNITUDE 5 » (`gabarits.chiffre_et_unite`, `UNITES_AVANT` : magnitude, niveau,
catégorie, alerte… ; `realisateur._ordre_unite` pour toute étiquette) ; 3) « …ni de gros dégât La maire Karen Bass assure… »
recollé APRÈS `corriger_texte` (par la vérification des sources) → `decouper` relance `_phrases_collees` avant de couper.
Tests : `TestSeismeLosAngeles`, `TestSeismeLosAngelesTexte`.
- **Vidéo finie du séisme (30/11, 67 s, 50/100, « à vérifier »)** → règles : 1) « une raffinerie a craché des flammes » jamais
  montré (« le feu est montré » manquant) → un FEU raconté pendant une catastrophe naturelle brûle sur un bâtiment à l'écart, à
  sa phrase (`gabarits.FEU_SECONDAIRE`, `site_en_feu` : entrepôt pour raffinerie / usine, maison, sinon immeuble ; jamais si
  « aucun incendie ») ; 2) le « vol Delta » qui interrompt son atterrissage roulait dans une rue → règle P12 (`physique`) : hors
  aéroport / piste, un avion est EN VOL (60 m au moins), « avancer » devient « voler » (avion accidenté laissé tel quel) ;
  3) « texte un peu court (55 s) » resté GRAVE alors que le contrôle final avait ajouté 2 phrases (vidéo de 67 s) → à l'étape
  règles, la durée RÉELLE (≥ 61 s) clôt les problèmes de texte trop court. 43 → 44 règles de reconstitution.
  Tests : `TestSeismeLosAngelesFini`.
- **Séisme de LA r1 (30/11, 66 s, 75/100)** : bons : plus d'effondrement ni de fuite inventés, avion Delta EN VOL (P12),
  « texte court » clos, plans larges, fiche des faits 3/3. Défauts → règles : 1) « …au milieu de la matinée Samedi à 9h30, la
  côte… » (accroche collée à la phrase suivante) → `_phrases_collees` : un JOUR de la semaine en majuscule au milieu d'une phrase
  ouvre une nouvelle phrase ; 2) « magnitude 3.8 », « 4.5 » (point anglais) → `coherence.decimales_francaises` (dans `decouper`) :
  virgule décimale, milliers « 6.000 » et heures intacts ; 3) rédacteur en chef (grave) : « l'épicentre se situe en mer, sous
  Manhattan Beach » alors que les articles disaient « au sud-ouest de Manhattan Beach » → `CONSIGNE_VERIF` contrôle aussi la
  POSITION exacte des lieux. Tests : `TestSeismeLosAngelesR1`.
- **Séisme de LA r2 (30/11, 62 s, 100/100)** : texte propre (virgules, accroche séparée, épicentre exact). Défaut : l'action
  « voler » de l'avion SANS altitude visait l'altitude 0 → l'avion descendait se poser dans la rue → P12 : un avion hors
  aéroport qui vole garde 60 m au moins ; `CONSIGNE_3D` : un avion / hélico / oiseau en vol n'est jamais « flotte ».

## Voix « comme Voicebox » (04/12, demande de l'auteur : recherche sur Voicebox, jamiepine/voicebox, MIT)
Voicebox est un ATELIER de voix pour ordinateur (Tauri + serveur FastAPI, 234 bibliothèques) autour des MÊMES moteurs que nous
(Qwen3-TTS, Chatterbox, Kokoro ; ses autres moteurs : LuxTTS et Chatterbox Turbo anglais seulement, TADA 3B trop lourd pour
4 cœurs, OmniVoice NON commercial). On n'installe donc pas l'application sur les machines GitHub : on reprend ses RÉGLAGES.
- **Clonage complet** (`qwen_voix.py`, réglage `video.qwen_clonage` "complet") : la voix de référence ET le texte qu'elle dit
  (`sons/voix/references.json`), `x_vector_only_mode=False`, invite préparée une fois pour toutes les phrases (avant : seule
  l'empreinte de la voix). Essai du 04/12 (3 phrases du séisme) : rythme naturel (15,3 s au lieu de 19,4 s), compris mot pour
  mot par Whisper ; ~1,4 fois plus lent (135 s de calcul au lieu de 94 s sur 4 cœurs).
- **Grand modèle** 1.7B au choix (`video.qwen_modele`, Réglages → Finesse de la voix) : 161 s pour 16 s de voix (~20 % de plus).
- **Voix inventées** décrites par des mots (Qwen3-TTS 1.7B VoiceDesign, fabriquées UNE fois le 04/12, puis clonées à chaque
  vidéo pour rester identiques) : `qwen-narrateur` (homme, ~100 Hz) et `qwen-narratrice` (femme) ; une voix de femme en panne
  est remplacée par une voix de femme (`voix.FEMMES`).
- **Ta propre voix** (`qwen-auteur`) : `robot/voix_auteur.py` prend un enregistrement (10-20 s) ou un profil exporté par
  Voicebox (.zip : échantillons + textes, mis bout à bout), le CHIFFRE (AES-GCM, clé tirée du secret `VOIX_CLE`) dans
  `sons/voix/auteur.enc` : jamais la voix en clair dans le dépôt public ; sans clé = le narrateur. Tests : `TestVoixVoicebox`.
- **VOIX PAR DÉFAUT depuis le 04/12 : `qwen-narrateur`** (choix de l'auteur après écoute des 5 extraits : « numéro 5 »).

## Cartes du VRAI lieu (30/11, analyse de 21 vidéos de curioverse.actu, bonnequestion.tv et vudenhaut.fr) — premier jet
Constat : leurs cartes descendent jusqu'à la RUE (vraies rues, noms des rues, bâtiments, vraies photos aériennes IGN / Esri) ;
les nôtres s'arrêtaient sur une image NASA floue à l'échelle d'un pays (50 % de la vidéo du séisme). Fait :
- `robot/rendu/plan.js` : MapLibre GL + tuiles OpenStreetMap d'OpenFreeMap ; mode « plan » (bleu nuit, rues claires, noms
  des rues, bâtiments en relief) partout, mode « photo » (photo aérienne IGN en France, USGS aux États-Unis) ; chaque image
  attend que toutes les tuiles soient dessinées (`rendre(t)` peut renvoyer une promesse). Scène carte (`moteur.js`) : plongée
  satellite puis bascule sur le plan, caméra inclinée qui tourne lentement ; une carte qui arrive tard commence au plan
  (`plan_direct`) ; le nom de l'épingle n'est pas écrit deux fois ; échec du plan = ancienne carte.
- `robot/osm.py` : l'ENDROIT EXACT — noms de routes du texte et des articles (« Ring Road », « A13 », « D751 », « rue … »),
  lieu plus précis que la ville (« Warraq »), route retrouvée dans les tuiles vectorielles (lecture MVT écrite à la main) →
  `animation["reel"]` {lat, lon, cap} ; `realisateur.plan_du_lieu` : zoom 16,2 sur la vraie route, sinon 13,4 sur la ville.
- **Vrais bâtiments et vraies rues dans la 3D** (04/12, `robot/rendu/osm3d.js`) : quand `reel` est une route
  (`realisateur.pour_rendu` → `sc.reel`), tuiles vectorielles OpenFreeMap au niveau 14 (au-delà : tuiles VIDES) lues dans la
  page (lecture MVT en JS), tout tourné pour que la vraie route suive l'axe x ; bâtiments extrudés à leur hauteur OSM avec
  fenêtres (allumées la nuit, `texFenetres`), rues voisines en ruban, rien à moins de la chaussée + 3 m ; quartier mal
  cartographié (moins de 12 bâtiments à 150 m : Warraq au Caire n'en a qu'1) = nos immeubles dessinés.
- **Nuits lisibles** (04/12, A) : ciel, brume et lumières de nuit éclaircies (« début de soirée » bleu des chaînes modèles),
  exposition 1,45 la nuit (`scene.userData.exposition`), sol visible, voile du bas de page plus court ; circulation 9 véhicules
  par voie libre (`sc.densite`).
- **Vraies matières** (04/12, B) : photos de surfaces Poly Haven CC0 (`robot/rendu/modeles/matieres/`, 512 px) : grain
  d'asphalte sous les marquages (`texRoute`), béton au sol des villes, herbe le long des routes (`texMatiere`, `chargerMatieres`).
- **Validation du scénario par l'auteur** (04/12, E, facultative : Réglages → « Valider le scénario 3D avant le dessin »,
  `video.valider_scenario` 0 / 15 / 30 min) : juste avant le dessin (`montage.monter_anime`), le robot publie l'aperçu et
  attend (`avancement.attendre_validation`) ; la barre d'avancement du site montre « ✅ C'est bon, dessine » / « ✏️ Corriger… »
  (ordre `valider_scenario` → fichier `ok-<machine>` sur la branche avancement, ignoré comme barre) ; une remarque passe au
  réalisateur critique (`equipe.critique_storyboard(remarque=)`) SOUS GARDE ; sans réponse = dessin quand même.
- Modèles 3D plus détaillés (D) : vérifié le 04/12 — Poly Pizza refuse le serveur (403), Sketchfab demande un compte ; les
  chaînes modèles utilisent elles aussi des modèles simples : l'écart venait de la lumière, des matières, de la densité et du
  vrai lieu (faits ci-dessus). Essai réel sur une vidéo complète à faire.


## Profondeur du sujet (04/12, vidéo Nvidia jugée « assez nulle » : « aller bien plus profond dans tout ce qui est dit »)
Leçons pour TOUTES les vidéos : 1) **dossier du sujet** (`robot/dossier.py`, étape « écriture », formats à un sujet) : une
grande IA lit tous les articles et en tire l'essentiel, le pourquoi, les personnes (qui est qui), les mots à expliquer, le
contexte, la chronologie, les points clés notés, les vraies citations, la suite ; l'écriture le reçoit (`D.consigne` : sujet
riche = 75 à 95 s, 18 à 24 phrases) ; à l'étape texte `DS.completer` (2 tours) ajoute à leur place les points clés oubliés,
explique les personnes et les mots, puis une 2e IA revérifie les phrases nouvelles ; 2) **grands modèles d'abord** pour le
texte, le dossier et la vérification (`ia.GRANDS`, `demander_json(grand=True)`) ; 3) **fiches d'explication** sur la 3D
(`gabarits._dossier`, scène `fiche` de moteur.js) : « QUI EST QUI ? » à la 1re phrase qui cite chaque personne, « LE MOT »,
vraies citations, frise de la chronologie ; 4) **salle d'audience** (règle E8 de physique.py, décor tribunal refait :
estrade, pupitre, table du témoin, public) ; famille « procès » pour une audition au Sénat / commission d'enquête ;
5) phrase coupée (« dirige Nvidia depuis. ») = règle `phrase_coupee` ; plus jamais de Markdown (`coherence.sans_markdown`) ;
jamais de coupe après « : » ni après un verbe de parole ; un chiffre affiché doit être DIT dans sa phrase
(`realisateur.valider`) ; épingle toujours posée ; « LE BILAN » seulement s'il y a un bilan. Tests : `TestProfondeurNvidia`.

## Reconstitution INTÉGRALE (04-05/12, vidéo du sauvetage sur les rails de Da Nang : « rien ne va », puis « tout doit être créé même si ce n'est pas un modèle en mémoire »)
Défauts de la vidéo : pas de passage à niveau, DEUX motos qui se percutent (le texte disait « percute la barrière » :
`_completer` créait toujours un 2e véhicule), sauveteur qui ne bouge jamais, hôpital posé sur les rails, texte dans le désordre
(hôpital et train qui « repart à 12h12 » AVANT le sauvetage), « freinage » et « côtes » dits deux fois, « **gras** », « rush »,
« point kilométrique huit cent soixante-dix-sept virgule six cent quarante », « Than Nhon, cinquante-neuf ans, il… ». Règles
pour TOUTES les vidéos :
- **Objets FABRIQUÉS** : type `sur_mesure` (scénario de l'IA) = objet construit pièce par pièce (boîte, cylindre, sphère, cône,
  plaque ; taille réelle, position, rotation, couleur), 30 pièces au plus, bornées (`reconstitution.pieces_sures`) ;
  `FABRIQUES.sur_mesure` dans scenes3d.js. La consigne demande de fabriquer TOUT ce que la bibliothèque n'a pas (barrière,
  passage à niveau, quai, échafaudage…), avec `z` (place sur le côté) et `cap`.
- **Gestes** `rejoindre` (aller jusqu'à quelqu'un) et `emmener` (le porteur va à `vers`, l'autre suit à 0,9 m) ; cible
  obligatoire (règle P11) ; dans `PEUT`, `DUREES`, `ACTIONS_3D`.
- **Relecture du scénario** (`reconstitution.relire`) par une AUTRE IA : ce qui manque du lieu, des acteurs, des gestes, les
  erreurs (mauvaise cible, lieu d'après) → scénario complet, gardé seulement s'il est valable et ne perd aucune phrase jouée.
  Scénario complet = `_scenario_complet` : plus d'ajouts automatiques qui le contrediraient ; 24 objets, 40 actions.
- **Cible du choc = celle du texte** (`gabarits.obstacle_dit`, `_cible_du_choc`, `_cibles_reelles`) : barrière (fabriquée),
  glissière, mur, arbre, poteau, pilier ; un autre véhicule seulement s'il est NOMMÉ ou si le texte dit « collision » ; sinon
  rien n'est inventé (« perd le contrôle » seul = dérapage).
- Règle **E9** (physique) : un lieu d'APRÈS (hôpital) n'est jamais posé dans la scène s'il n'y joue aucun rôle ; E2 : un
  bâtiment sans place est posé à côté des voies (z = -26). 46 règles (48 depuis le 06/12 : E10, P13).
- **Texte** (`coherence`) : `ordre_du_recit` (une IA remet le récit dans l'ordre des faits, même ensemble de phrases, la moitié
  au plus déplacée ; sans IA, une phrase d'après-coup — hôpital, diagnostic, départ, distinction — placée avant la dernière
  action forte est remise après elle) ; `style_propre` (anglicismes en verbe : « il rush » → « il se rue » ; jargon « point
  kilométrique » retiré ; « Nom, N ans, il » → sans « il » ; âge déjà dit = pas redit), appelé par `decouper` ; règle
  « repetition » : freinage et côtes cassées dits deux fois. Tests : `TestReconstitutionIntegrale`, `TestTexteDaNang`.

## Journal du 05/12 : vidéo Nvidia refusée à la publication, bouton « Publier maintenant » direct
- Cause du refus (« écran 17 : vous au lieu de tu ») : une CITATION de sénateur coupée en deux phrases (« Si. » / « La sécurité
  nationale… vous pourriez… ») par `decouper` / `couper_en_deux` ; le « vous » de la 2e moitié n'avait plus son « ouvrant.
  Aussi « président de la commission. / Des Affaires étrangères, a menacé » et « …Huang. / Qui avait répondu… ». Corrigé :
  `coherence.coupe_sure` (jamais dans une citation `dans_citation`, jamais avant un relatif ou un verbe sans sujet, jamais une
  2e partie dont le seul verbe est après « qui ») utilisée par `_point_de_coupe` et `controle.couper_en_deux` (aucune coupe
  sûre = phrase gardée entière) ; `VOUVOIEMENT` ignore une fin / un début de citation ; anglicisme « sous subpoena » →
  « par une assignation ». **Patch des vieux blocages** : `controle.regles_encore` relit les règles de texte notées à la
  fabrication avec le code du jour avant de refuser (un faux blocage corrigé depuis ne retient plus la vidéo).
- Site : sur une vidéo à valider, « 🚀 Publier maintenant » (envoi direct, 2 appuis ; « quand même » pour une vidéo à
  vérifier), « 🕒 Mettre dans la file », « 🔁 À refaire » ; « 🗑️ Supprimer la vidéo » visible sur chaque carte.
  Tests : `TestCoupesSuresNvidia`.

## Ménage automatique (05/12, choix n° 9 de l'auteur)
`sante.menage_automatique` (chaque nuit, sante.yml) : Releases `v-…` / `rendu-…` absentes du site depuis 36 h supprimées
(`ORPHELINE_H`) ; archive de travail `travail-<id>.tar.gz` effacée pour les vidéos publiées (ou écartées) depuis 30 jours
(`ARCHIVE_JOURS`, `archive_effacee_le` dans la fiche) ; le fichier vidéo reste (lien TikTok / Buffer). « Refaire » une
vieille vidéo repart alors de zéro (archive absente = étape « tout »). Test : `TestMenageAutomatique`.

## Vraies données officielles (05/12, choix 1, 2, 3, 4 et 8 de l'auteur)
- **1. Alertes officielles comme sujets** (`robot/alertes.py`, réglage `buzz.alertes` vrai) : séismes de l'USGS (flux
  significant / 4.5 / 2.5 : magnitude 6 au moins, ou alerte orange / rouge, ou ressenti par 2 000 personnes ; 48 h au plus ;
  en pleine mer ou à plus de 300 km de profondeur = seulement si magnitude 7, tsunami ou alerte) et alertes ORANGE / ROUGE
  du GDACS (cyclones, inondations, volcans, feux) → sujets « 🚨 Alerte officielle » sur le site, titres en français (`PAYS`,
  `ETATS`, `lieu_usgs`). Un sujet du buzz qui parle du même événement (`meme_evenement` : même type + même lieu) prend
  l'alerte au lieu d'un doublon. Relevé avec le buzz et chaque heure par la garde (`verifier_si_temps`). L'alerte devient un
  article officiel (`alertes.article`, jamais compté comme « média » pour la richesse) et `script["alerte"]`.
- **2. Vraies données sur la carte** (`robot/donnees_reelles.py`) : séisme = épicentre (ondes rouges) + courbes d'INTENSITÉ
  RESSENTIE de la ShakeMap de l'USGS ; feu de forêt = foyers vus par satellite (NASA FIRMS, VIIRS NOAA-20, 7 jours, 120 km),
  qui apparaissent dans l'ordre où ils ont été vus. La 1re carte reste alors à l'échelle de la région. Dessin : `moteur.js`
  (scène carte, `sc.donnees`).
- **3. Avant / après vu de l'espace** (`robot/satellite.py`, scène `satellite` de moteur.js) : vraies images Sentinel-2
  (Copernicus, catalogue Earth Search sans clé, rasterio lit seulement le morceau utile : 5,4 × 9,6 km à 10 m), dernière
  image sans nuages d'avant et la plus récente d'après ; gardé seulement si les deux sont nettes (< 15 % de nuages) ET si un
  vrai changement se voit (`CHANGEMENT_MIN`) ; rideau jaune qui glisse AVANT → APRÈS avec les dates, crédit « Contient des
  données Copernicus Sentinel modifiées ». Posé 4 à 7 s sur la phrase des dégâts, jamais sur l'accroche ni sur un encadré.
  Images rangées DANS le storyboard (rendu réparti, aperçu du site).
- **4. Vrai relief** (`robot/relief.py`, `scenes3d.poserRelief`) : Terrain Tiles d'AWS Open Data (Terrarium, z13), grille
  65 × 65 sur 1,6 km pour les décors montagne, forêt, campagne, ferme, désert, rivière ; bande de l'action (|z| < 45 m) plate,
  creux laissés au sol du décor, arbres / rochers remontés sur le terrain, brouillard éloigné ; terrain presque plat (< 12 m)
  = rien. Les sommets inventés de la montagne disparaissent quand le vrai relief dépasse 40 m.
- **8. Couverture dessinée** (`robot/couverture.py`, étape rangement, réglage `video.couverture_dessinee` vrai) : image
  PROPRE de la reconstitution au moment le plus fort (`sans_habillage` dans le storyboard : sans titre, sous-titres, logo ni
  étiquettes), accroche en très gros (jaune, contour noir, 3 lignes au plus), étiquette rouge, logo ; collée 0,4 s à la FIN
  de la vidéo et `couverture_ms` pointe dessus (TikTok ne prend qu'une image de la vidéo) ; même image en miniature du site.
- Ces téléchargements ne se font que sur GitHub (`GITHUB_ACTIONS`) ou avec `DONNEES_REELLES=1`, une seule fois par vidéo
  (rangés dans `script["animation"]`) : les tests restent sans réseau. Tests : `tests/test_vraies_donnees.py`.

## Analyse de la vidéo Nvidia r1 (05/12, 75/100 malgré une phrase sur l'ÉCLIPSE au milieu du sujet) et corrections
Chaîne de la faute : `decouper` coupait « …en nov. 2025. » au point de « nov. » → phrase orpheline « 2025. » → Whisper la
comprenait mal → `corriger_ecrans` la faisait simplifier par une IA → `simplification_valable` acceptait TOUT (aucun mot de
4 lettres à garder) → une petite IA a répondu 3 phrases sur une éclipse ; le rédacteur en chef l'a vue (grave) mais rien ne
la réparait, et la note restait 100 − 25 = 75. Règles pour TOUTES les vidéos :
1) jamais de coupe après une abréviation, mois abrégés écrits en entier (`coherence.mois_en_entier`), morceau orphelin
(`fragment` : moins de 2 vrais mots, ou plus de chiffres que de mots) recollé à sa voisine (`recoller_fragments`, à la fin de
`decouper`) ; 2) `controle.simplification_valable(avant, apres, articles)` refuse : original sans vrai mot, moins d'1/3 des mots
gardés, plus long, plus d'une phrase, nombres ou noms propres nouveaux, mots nouveaux absents des articles ; 3) règle
« hors_sujet » (`regles.hors_sujet`, seulement avec des articles) : phrase dont les noms propres et les mots sont absents des
articles, du titre et des autres phrases → retirée (`commun.retirer_phrase`) ; 4) un défaut GRAVE restant = note 49 au plus
(`Bulletin.note`).
3D figée (5 figurines qui apparaissent, puis rien pendant 70 s) → `robot/mise_en_scene.py` (`jouer_chaque_phrase`, après la
critique, SOUS GARDE, puis règles physiques) : à chaque phrase d'une scène 3D, la personne citée (nom, ou rôle sans le nom de
l'entreprise) qui dit / accuse / répond / prévient… fait le geste `parler` (animation « parle » + anneau jaune qui pulse), la
caméra va sur elle (`suivis`), son nom « nom · rôle » s'affiche pendant SES phrases seulement (`jusqu_a` → `fin` du repère) ;
jamais si un autre nom propre est le sujet (« Brian Mast a qualifié la réponse de Huang ») ; pictogramme / mot posé sur une
phrase jouée retiré, fiche « QUI EST QUI » gardée sans assombrir (`sans_voile`). Phrases restées sans rien de nouveau : au
journal (« 🎭 »). `parler` ajouté à PEUT, DUREES, ACTIONS, consigne du scénario (« CHAQUE phrase a son plan ET quelque chose
qui se passe »). Tests : `tests/test_nvidia_r1.py`.

## Réparation AUTOMATIQUE des défauts graves (05/12, l'auteur : « un problème grave aurait dû être réparé sans que je vienne te le dire, ça ne doit plus jamais arriver »)
`robot/reparation.py`, étape « reparation » de `principal.fabriquer` (après « chef », avant le rangement) : chaque problème
GRAVE ouvert devient une réparation précise (`a_reparer` : le rédacteur en chef donne maintenant le NUMÉRO de la phrase et la
nature texte / image dans `details` ; règles et histoire rattachées par l'uid ou « écran N ») ; texte → phrase RÉÉCRITE avec
les seuls faits des articles (`corriger_phrase`, contrôlée par `phrase_sure` : une seule phrase, nombres et noms propres dans
les articles), sinon RETIRÉE (`commun.retirer_phrase`, jamais l'accroche ni la question, une phrase qui porte un fait
seulement au 2e tour) ; image 3D → `controle.corriger_anime` sous `coherence.garde` ; voix refaite, vidéo remontée, puis TOUT
revérifié (règles, histoire, rédacteur en chef), 3 tours. Il reste un grave → la vidéo est REFAITE AUSSITÔT
(`reparation.relancer` : creer.yml refaire, étape auto, `origine=reparation`, après `creer` et après chaque refaire),
3 versions au plus (-r3), puis une alerte au journal. `refaire.etape_auto` : défaut de texte du chef ou des règles = « texte ».

## MOTION DESIGN dans toutes les vidéos (05/12, l'auteur : « intègre des motion design, par ex. sur les puces Nvidia et toutes les infos de la news »)
`robot/motion.py` (après la mise en scène, SOUS GARDE) + `robot/rendu/motion.js` (scène `motion`, dessinée par-dessus le
décor qui continue derrière, image = f(t)). Formes : `puce` (circuit, broches dorées, cœurs qui s'allument en vague, signaux
sur les pistes, nom gravé), `serveurs` (baies qui clignotent), `objet` (emoji + anneaux + scanner), `flux` (A → B, tampon
« INTERDIT » si bloqué), `bourse` (▲/▼ et pourcentage qui défile, jamais de courbe inventée), `chiffres` (1 chiffre = grand
anneau ; 2-3 = tuiles), `liste` (✓ / ✗). Une IA motion designer propose 2 à 4 animations (texte dit + dossier du sujet) ;
`valider` : chiffre affiché DIT dans sa phrase, nom présent dans le texte (mot entier), jamais l'accroche / la question / deux
phrases qui se suivent ; secours sans IA d'après les mots (`secours` : puce, flux, bourse, serveurs, chiffres, dates
écartées). `poser` : remplace une scène suite / icône / mot d'une seule phrase, sinon s'ajoute par-dessus ; jamais sur un
encadré (fiche, citation…) ni sur un moment fort (choc, explosion, feu…). Contrôle 3D : un panneau de motion design n'est
jamais un défaut « texte ». **PETIT et FONDU dans la scène** (05/12, l'auteur : « couvrir les 3/4 de l'écran, c'est stupide », « supprimer le fond bleuté ») : forme réduite (`VIGNETTE`) dans un coin (450 px de large, sous le titre, à droite ; `sc.cote` « gauche » possible), AUCUN fond ni cadre, ombre portée douce sur chaque trait et chaque texte (`fondu`), infos en lignes sous la forme, la 3D jamais assombrie (motion exclu de `voileDecor`). Tests : `tests/test_reparation_motion.py`.

## Motion design plein écran pour les sujets sans action physique (05/12, l'auteur après l'essai Nvidia : « oui vas-y »)
Essai sur la vidéo Nvidia (5 figurines immobiles pendant 70 s en 3D) → en motion design, on comprend l'histoire. `robot/explication.py` :
`choisir` (famille dans `FAMILLES_MOTION`, aucun choc / feu / explosion dans le texte, pas les formats à plusieurs sujets,
`video.motion_base` vrai) → `realiser` (une IA découpe le récit en PLANCHES de 1 à 3 phrases, `CONSIGNE`) → `valider` (rien
d'inventé : chaque chiffre DIT dans les phrases de sa planche, noms dans le texte ou le dossier « qui est qui », citation
recopiée de la phrase, actions et rôles tirés du texte, textes coupés au mot entier `_court`) → `couvrir` (phrase sans planche
= planche sûre de `secours` : chiffre du bilan, forme du motion design, durée, date, personne « Nom, rôle, », pictogramme) →
`bilan_affiche` (chaque chiffre du bilan écrit) → `numeroter` (chapitres « 2 · L'audition »). Storyboard = [explication
(toutes les phrases sauf la question, `planches`), question] ; témoins visuels, scénario 3D, règles physiques, critique, mise en
scène et motion design en coin sont SAUTÉS. `realisateur.pour_rendu` met les planches en secondes ; `coherence.textes_affiches`
compte ce qu'elles écrivent. Dessin (`explication.js`, type de BASE) : fond qui vit toute la vidéo (halos rouge / jaune / bleu,
trame qui glisse, poussière), planche qui arrive en glissant et repart à gauche, pastille rouge du chapitre ; planches
`personne` (silhouette DESSINÉE, jamais de vraie photo ; camp pour = vert, contre = rouge ; bulle de sa vraie phrase qui s'écrit ;
actions en pastilles), `duree` (horloge qui tourne), `lieu` (pictogramme + 2 cartes), `contraste` (✗ / ✓), `duel`, et les formes
de motion.js en grand (puce, serveurs, objet, flux avec `tampon`, bourse, chiffres, liste). Rendu : ~2 min pour 80 s (pas de 3D).
Tests : `tests/test_explication.py`.

## Jamais de doublon de vidéo (05/12, l'auteur : « tous les doublons doivent être supprimés à chaque fois qu'une vidéo est recréée »)
Cause : deux fabrications de la même vidéo (annulation prise pour une machine coupée, relance automatique) donnaient deux
« -r2 ». Remèdes : `principal.versions_remplacees` — une vidéo refaite remplace TOUTES les versions du même sujet (et toute
copie au même identifiant), fichiers vidéo (Releases) et miniatures compris ; une version déjà PUBLIÉE est gardée (sauf si
c'est elle qu'on refait). Chaque nuit, `sante.supprimer_doublons` retire ceux qui resteraient (version la plus récente
gardée). `publication_auto.deja_relancee` : une création annulée puis relancée n'est jamais reprise une 2e fois.

## Analyse de la vidéo Nvidia r4 (05/12, 49/100 « à vérifier ») et corrections (l'auteur : « 1.2.3.4.5 »)
Chaîne de la faute : le rédacteur en chef était un PETIT modèle (pixtral-12b) qui a jugé « grave » une phrase juste (« Trump
n'est plus président en décembre 2026 ») → la réparation l'a remplacée par une REDITE (« Jensen Huang a reconnu… », 3 fois le
même aveu) et la planche « 🏛️ DONALD » est restée sous la nouvelle phrase → nouveau défaut grave que la réparation ne savait
pas corriger (seulement la 3D) → 72 min de réparation pour rien, limite de 3 versions atteinte. Règles pour TOUTES les vidéos :
1) **rédacteur en chef** (`equipe.redacteur_en_chef`) : grands modèles qui voient d'abord (`ia.regarder_json(grand=True)`,
`ia.petit_modele`) ; chaque image est donnée avec SA phrase (« image 5 : pendant la phrase 12 », `_image_citee` retrouve la
phrase d'une « cinquième image ») ; un défaut grave d'un petit modèle n'est gardé que si un 2e regard d'un GRAND modèle
(autre fournisseur) le retrouve, sinon mineur ; un défaut grave de TEXTE est vérifié avec les articles par une grande IA
(`confirmer`, `CONSIGNE_CONFIRMER` : les articles sont la vérité du jour, jamais la mémoire de l'IA) ; motion design = normal.
2) **réparation des planches** (`explication.refaire_planches`) : une phrase réécrite a toujours sa planche refaite ; un défaut
d'image en motion design refait la planche de la phrase (`reparation.appliquer`).
3) **pas de redite** (`reparation.redite`) : la phrase de remplacement reçoit tout le texte de la vidéo ; une phrase qui redit un
fait (racines déjà dites, puis jugement d'une grande IA, `CONSIGNE_REDITE`) est refusée → la phrase fautive est retirée.
4) **planches de secours** : rôle avant le nom (« le président Donald Trump » → planche personne, `ROLE_NOM`), nom complet de
la phrase (`personnes_de`), jamais un prénom seul ni un mot-outil (« Si », « Malgré » : `nom_valable`, `PAS_UN_NOM`) ; planche
vide (📰 sans nom) = rattachée à sa voisine (`sans_vide`) ; nom inventé d'un objet / action non dite d'une personne = retiré
sans refuser la planche ; l'IA des planches recommence (2 fois au plus, raisons des refus + phrases libres) tant qu'elle
couvre moins de 70 % des phrases. Tests : `tests/test_nvidia_r4.py`.

## Analyse de la vidéo Nvidia r5 (06/12, 100/100 mais pleine de défauts visibles) : corrections pour TOUTES les vidéos
L'auteur : « il faut que les erreurs que l'on voit ne se répètent plus pour les futures vidéos ». Chaque défaut est corrigé
À LA SOURCE et vérifié par une RÈGLE (regles.py) : il en reste un = grave, réparé, sinon jamais publiée.
1. **Sens figuré ≠ événement physique** : r5 faite en 3D (un personnage seul sur un sol orange 90 s) à cause de « les
   démocrates pourraient le RENVERSER » → `explication.physique` (phrase par phrase, `FIGURES` : renverser un gouvernement /
   « le renverser » sans véhicule, ventes / prix qui explosent, action qui s'effondre, krach, tempête politique, propos
   incendiaires…) ; un vrai accident, une vraie explosion restent en 3D.
2-7. **Texte propre** (`robot/texte_propre.py`, étape texte après `coherence.decouper`) : REDITES (racines + synonymes admet
   = reconnaît = avoue, grande IA pour les cas douteux ; la phrase la moins riche part, jamais l'accroche) ; CITATIONS en
   anglais traduites par une grande IA (sinon règle « citation_anglaise » → réécrite ou retirée) ; « – Sen. » +
   « Catherine Cortez Masto. » → « …», selon Catherine Cortez Masto. » (abréviations Sen., Rep., Gov.… jamais une fin de
   phrase ; un nom seul n'est pas une phrase : `coherence.fragment`) ; VIE PRIVÉE (liaison, santé, orientation, grossesse,
   addiction, divorce, suicide) gardée seulement si 2 articles au moins en parlent (FR ou EN) ; REMPLISSAGE (phrase sans
   verbe de 8 mots au plus, sans chiffre ni nom nouveau : « Un délai suspect après l'audition. ») retiré ; dates « 1er
   décembre », « le 2 décembre » ; faits des articles ajoutés si la vidéo devient trop courte. Faux amis
   (`coherence.ANGLICISMES`) : « subpoena » verbe = « assigner en justice » (« envisage de assignation » corrigé),
   « security clearance » / « clé de sécurité » = « habilitation de sécurité », « chips IA » = « puces IA » ; la consigne de
   vérification des faits les contrôle aussi. Titre / description / question passés aux mêmes corrections.
8. **Hashtags** : un hashtag doit se découper en mots du sujet, mots courants ou mots du dictionnaire dont la racine est dans
   le texte (`texte_propre.hashtags_propres`, Lexique) : « #souponsexterieures » retiré, hashtags fixes en complément.
9. **Écran propre** (`robot/affichage.py`, sur le storyboard FINAL de chaque vidéo dans `realisateur.pour_rendu`, et sur la
   réalisation) : jamais un identifiant à l'écran (« voix_off », « CEO_Nvidia », « Catherine_Cortez_Masto » → espaces) ;
   « narrateur / voix off » n'est jamais un personnage de la scène (retiré avec ses gestes et étiquettes ; aussi dans
   `reconstitution.valider`) ; texte coupé au MOT entier sans petit mot qui pend (`couper_au_mot`, titre « …de p » →
   « …après détournements ») ; étiquettes de la 3D déplacées de l'autre côté pendant une petite animation de coin
   (`zones_motion`, scenes3d.js) ; animation « flux » en coin : ce qui circule est écrit SOUS la forme (motion.js).
   Règle « affichage » : un texte technique ou coupé restant = grave. Tests : `tests/test_nvidia_r5.py`.

## Corriger sans abîmer (06/12, l'auteur : « pour une erreur corrigée, 3 erreurs viennent s'ajouter, j'en ai marre »)
Causes : « refaire » relançait TOUT chez les IA (nouveau texte, nouvelles planches) ; 6 correcteurs automatiques n'étaient pas
vérifiés (LanguageTool : « partisanielle » → « partisan ielle ») ; chaque correctif ne visait que la dernière vidéo ; rien ne
comparait la nouvelle version à l'ancienne. Remèdes, pour TOUTES les vidéos :
- **A. « corriger »** (`refaire.ETAPES_REFAIRE`, choisi par `etape_auto` pour toute vidéo du nouveau style) : le script ENTIER
  est gardé (texte, planches, animation, titre, voix de l'ancienne version `voix_forcee`) ; `defauts.corriger` ne corrige que
  les défauts de la liste, phrase par phrase ; le texte ne repasse pas par l'écriture ; la mémoire des voix reprend les
  phrases inchangées.
- **B. liste des défauts déjà vus** (`robot/defauts.py`, `CATALOGUE` : chaque règle avec la vidéo où elle a été vue),
  contrôlée sur chaque vidéo par `regles.verifier`. Nouvelles règles de la r6 : `titre_accusateur` (accusation grave
  présentée comme un fait : « Espionnage en Chine »), `mot_inconnu` (mot absent des dictionnaires et des articles, actif
  seulement si le dictionnaire est chargé), `contexte` (« réintégration » sans le départ d'avant), `planche_citation`
  (citation que personne ne dit), `planche_role` (« ex-président » inventé), `planche_chiffre` (chiffre clé sans chiffre),
  `planches_identiques` (deux fois la même planche de suite). Hashtag accusateur retiré aussi.
- **C. jamais pire** : étape « comparaison » de `principal.fabriquer` (vidéo corrigée) : un défaut absent de l'ancienne
  version (clé = règle + `uid` de la phrase, `defauts.cle`) fait revenir l'ancienne phrase (`defauts.revenir`) ; s'il en
  reste, ou plus de graves qu'avant, `E["pire"]` → `refaire_video` GARDE l'ancienne vidéo (nouvelle Release supprimée).
- **D. retouches vérifiées** (`defauts.retouche_sure` : pas de nombre, de nom ni de mot nouveau absent des dictionnaires /
  articles) dans `langue.corriger`, `ecrire.verifier` et `reparation.phrase_sure`.
Autres corrections de la r6 : planche « personne » sans fausse citation ni « ex- » inventé (`explication.raison_refus`),
secours sans deux planches identiques de suite (`explication.identique`, nom de famille → planche personne), duel sans
barres, pastilles sous la bulle, une date ne défile jamais comme un compteur, liste sans ✓ / ✗ quand rien n'est jugé
(`motion.VERDICT`), citation anglaise complétée d'après l'article avant traduction (`texte_propre.citation_complete`),
contrôle final du motion design avec sa propre consigne (`controle.CONSIGNE_MOTION`, `est_motion` ; correction = planche
refaite). Rejeu : `tests/test_defauts_r6.py` (vraies données dans `tests/donnees/rejeu_nvidia_r6`). **Toute modification doit
garder ce rejeu au vert.**
- **Phonétique, dictionnaires d'abord** : `phonetique.nom_en_francais` (dictionnaire mondial → Wiktionnaire FR complet →
  CMUdict, l'anglais complet, 135 000 mots et noms, BSD, `robot/donnees/LICENCES-dictionnaires.md` → Wiktionnaire anglais) ;
  l'IA seulement pour les noms qu'aucun dictionnaire ne connaît, réponse gardée si une voix française sait la lire
  (`prononciation._lisible`) ; un nom avec majuscule n'est jamais pris pour un mot ordinaire (« Teter » ≠ « téter »).
  Cache creer.yml `phonetique-v4`.

## RÈGLE PRINCIPALE : tout ce qui est dit est MONTRÉ (06/12, l'auteur après la vidéo Nvidia r9 : « tout ce qui est dit doit être reconstruit en 3D ou fait en motion design »)
Nvidia r9 (100/100) : 7 planches pour 68 s, figées 10 à 15 s ; contrebande, 11 heures, Alice Huang, 53 M$, assignation jamais
montrés ; Nvidia illustré par 📰 ; ✓ sur Tim Teter. Valable pour la 3D ET le motion design, pour TOUTES les vidéos :
- `explication.montre(planche, phrase)` : une planche montre la phrase si elle affiche un nombre dit ou un MOT FORT de la phrase
  (racine de 5 lettres, hors mots creux `VIDES` et noms) ; un nom seul ne suffit que pour une phrase presque vide. `valider`
  refuse une planche qui ne montre aucune de ses phrases, `couvrir` la remplace par la planche sûre.
- **Une planche par phrase** (2 si très courtes, 26 mots au plus) ; consigne de l'IA réécrite (« TOUT CE QUI EST DIT EST MONTRÉ »).
- **Nouvelles planches qui racontent** (`explication.js`) : `trajet` (A → pays avec drapeau, objets qui voyagent, tampon
  CONTREBANDE), `reseau` (qui est lié à qui, lien suspect rouge « ? »), `audition` (tribune d'élus, témoin, bulle de la vraie
  phrase, horloge de la durée, À HUIS CLOS), `argent` (billets, compteur de la somme), `document` (feuille qui s'écrit, DE / À,
  tampon), `chronologie`, `mot` (mots forts surlignés). Le secours sans IA (`secours`) les choisit d'après le texte (bilan →
  argent → justice → trajet → réseau → audition → élu qui parle → document → formes du motion design → durée → personne →
  date → mots) ; « Il / Elle » = la personne d'avant ; deux planches de suite jamais identiques (`identique` compare tout).
- **Calé sur la voix** (`explication.caler`, `realisateur.pour_rendu`) : chaque morceau d'une planche apparaît quand son mot est
  dit (`pl["a"]`, aussi dans motion.js) ; caméra qui avance et dérive, 4 transitions (glisse, zoom, monte, rideau), éclair.
- `robot/tout_montre.py` : `non_montrees` (phrase sans planche qui la montre ; en 3D : ni geste, ni étiquette, ni encadré) →
  `montrer` (planche refaite ; en 3D animation de coin posée, appliqué aussi d'office après le motion design, SOUS GARDE) ;
  `ecrans_figes` sur la vidéo FINIE (ffmpeg, zone de l'action y 430-1230, écart < 3,0 en motion design / < 1,0 en 3D pendant
  4 s ou plus ; r9 : 4 passages figés, nouvelle version : 0) → `relancer` (2e image au milieu de la phrase).
  Règles « non_montre » et « ecran_fige » (`regles.verifier(video=)`) : graves, réparées, sinon jamais publiée.
- Petits défauts : coupe de phrase après une citation fermée (« … nettoyage. » Tim Teter… ») ; ✓ / ✗ seulement sur un mot
  entier (« pour » ≠ « pourrait ») ; « 1er décembre ». Tests : `tests/test_tout_montre.py`.

## Phonétique de TOUS les noms du monde (06/12, l'auteur après la Nvidia : « plus jamais ce problème », « un paquet complet d'absolument tout »)
Cause des noms chinois mal dits : les dictionnaires rangent ces noms dans leur écriture d'origine (caractères, kana, hangeul),
jamais en pinyin → « Zheng », « Xu », « Cao » prenaient la prononciation ANGLAISE de CMUdict (« zèng », « zou », « kaou »).
- **Tables officielles de transcription** (`robot/romanisations.py`) : les ~410 syllabes du pinyin (TOUT nom chinois),
  Hepburn (japonais), romanisation coréenne (+ McCune-Reischauer « Kim Jong-un ») → écriture française (« Zheng » →
  « Djeung », « Xu » → « Chu », « Xiaoping » → « Chiao-pinng », « Huang » → « Ouang », « Fukushima » → « Foukouchima »).
  Un mot déjà connu d'un dictionnaire (« Alice », « Lee ») exige un indice fort (nom chinois courant, x / q / zh, contexte).
  Ordre de `phonetique.nom_en_francais(mot, texte)` : dictionnaire mondial → Wiktionnaire FR → tables asiatiques → CMUdict
  → Wiktionnaire anglais → **noms du monde** ; le texte de la vidéo est passé (`preparer_etrangers` → `nom_par_dictionnaire`).
- **Paquet complet** (`outils/dictionnaires_phonetiques.py`, `dictionnaires.yml` chaque mois, 330 min au plus) : Wiktionnaire
  FRANÇAIS entier + Wiktionnaire ANGLAIS entier (~10 millions de pages, ~4 000 langues, CC BY-SA 4.0, kaikki.org) →
  `phon_<langue>.tsv.gz` (900 langues au plus : limite de 1 000 fichiers par Release) et `noms_monde.tsv.gz` (chaque nom propre
  en lettres latines de toutes les langues, ET l'écriture latine officielle des noms écrits en russe, arabe, japonais, coréen,
  hindi, grec, géorgien… avec leur prononciation d'origine ; clé sans accents `phonetique.plat`) ; prononciation étrangère →
  écriture française par `phonetique.ipa_monde_vers_ecrit`. Cache creer.yml `phonetique-v5`. eSpeak-NG reste le dernier secours.
  Tests : `tests/test_romanisations.py`.

## Titres des sujets TOUJOURS en français (06/12, l'auteur : « les titres sont en anglais au lieu de français »)
Cause : l'IA du regroupement n'a pas répondu au relevé du 06/12 → « une vidéo = un sujet » avec la description TikTok brute
comme titre (« JUST IN: The U.S. Supreme Court… »), et un titre déjà affiché ne changeait plus (`fusionner`). Corrigé :
`buzz.titres_en_francais` (après le regroupement ET sur tous les sujets nouveaux du site) retitre en français par l'IA tout
titre brut (`titre_brut`) ou étranger (`etranger` : mots anglais courants) ; sans IA, `nettoyer_titre` (sans « JUST IN »,
émojis, hashtags) et nouvel essai au relevé suivant ; `fusionner` remplace un ancien titre brut. Tests : `tests/test_titres_francais.py`.

## Barre d'avancement = toute la vidéo (06/12, l'auteur : « le pourcentage de fin de la création totale, pas celui de l'étape »)
Le pourcentage est la part du TEMPS de toute la fabrication déjà faite (`avancement.calculer`) : chaque étape (`ORDRE`) pèse sa
durée moyenne réelle (`sante.json` → `durees` ; le contrôle final pèse plus de la moitié), sinon `POIDS_DEFAUT` ; dans une étape,
avance selon ce qu'elle annonce (`progres_etape(nom, fraction)` : phrase k/nb, écran k/nb, tour) ou le temps passé dedans (95 %
au plus) ; voix et images (en même temps) comptent pour la plus longue des deux ; étape déjà faite (reprise, correction) ou
sautée = poids nul. `principal.fabriquer` annonce chaque étape avec `nom=` et `etape_finie`. Site : « N % de la vidéo ».
Tests : `tests/test_avancement_total.py`.

## Analyse de la vidéo Fort Hood (06/12) et LISTE DE CONTRÔLE complète (l'auteur : « plus le moindre problème dans les créations 3D et motion design »)
Vidéo : exécution du tireur de Fort Hood. Défauts vus : sujet classé « animal » (« ours » dans « toujours », « lion » dans
« million »), épingle posée sur « October », « DÉCEMBRE 202 » et « SAMEDI 6 DÉCEMBRE » (un dimanche), titres coupés
(« PRÉCIPITATIO », « DIFFU ») ou décousus (« NOVEMBRE PÉNÈTRE »), 📌 passe-partout, 🎖️ sur un condamné à mort, même
pictogramme partout, deux animations l'une sur l'autre, juge debout sur la base militaire, tireur paralysé qui marche, « le juge
federal Anthony », « Et toi » écrit deux fois, mention du bas sur 2 lignes, « firing squad » traduit « fusillade », raison
inventée (« pour éviter un scandale »), #insolite sur un drame, commentaires des lecteurs pris pour l'article, récit judiciaire
fait en 3D (figurines immobiles), compteur qui fait défiler « 2 magistrats ». Corrigé À LA SOURCE et contrôlé :
- **`robot/liste_controle.py`** : `CONTROLES` = 24 contrôles (texte_tronque, titre_decousu, emoji_generique, emoji_repete,
  emoji_deplace, motion_superposees, motion_vide, etiquette_doublon, chiffre_absent, repere_incomplet, personne_absente,
  paralyse_marche, scene_3d_vide, style_inadapte, date_tronquee, jour_faux, lieu_faux, question_double, mention_longue,
  faux_ami, motif_invente, hashtag_leger, famille_douteuse, commentaires_lecteurs) ; `verifier` (dans `regles.verifier`,
  bloquants au catalogue `defauts.CATALOGUE`) ; `nettoyer` répare sans rien inventer (étape texte de `principal`, et
  `realisateur.pour_rendu` sur le storyboard final). **Tout nouveau défaut vu = un contrôle ici + son exemple dans le test.**
- Sources : mots des familles au début d'un mot (`familles.motif`), famille de l'IA revérifiée (`famille_verifiee`) ; jamais un
  mois / jour pour un lieu (`osm.lieu_valable`) ; commentaires des lecteurs retirés (`sources.sans_commentaires`) ; récit
  surtout judiciaire (moins de 30 % de phrases physiques) = motion design (`explication.choisir`) ; titres coupés au mot
  (`motion._court`, `tout_montre._coin`, `auMot` dans moteur.js / motion.js / explication.js) ; pas de hashtag léger sur un
  drame (`ecrire.hashtags`) ; consignes d'écriture (faux amis, raison jamais inventée).
- Règles physiques **E10** (juge, ministre, avocat… absent du lieu de l'événement) et **P13** (personne paralysée ne marche
  plus) : 48 règles.
- Dessin : petit nombre (12 au plus) affiché sans défilement, texte des listes toujours blanc, « Et toi » une seule fois,
  mention sur une ligne (`ajusterMention`), fenêtres éteintes le jour.
- Test `tests/test_liste_controle.py` : un exemple minimal par contrôle (trouvé, puis réparé), rejeu de la vraie vidéo
  (`tests/donnees/rejeu_fort_hood` : 16 défauts trouvés, zéro bloquant après réparation, réparer deux fois ne change rien),
  dessin vérifié avec node. **Toute modification doit garder ce rejeu au vert.**

## Bases publiques de règles et de tests (06/12, plan « tout intégrer », l'auteur : « Vas-y, lance le plan »)
Après une recherche des banques de règles et de tests existantes. **Règle de sécurité : tout nouveau contrôle commence « à
l'essai »** (`liste_controle.EN_ESSAI`) : il SIGNALE seulement (avis dans `script["_avis"]`, gardé dans la fiche), jamais
bloquant ; il devient bloquant quand l'auteur l'a validé après plusieurs vidéos (réglage `controles.valides` = liste de codes,
lu par `liste_controle.valides()` / `bloquant(code)`).
- **A. Données recopiées une fois** (rien téléchargé pendant la fabrication) : `robot/donnees/bon_sens.json` (ConceptNet 5.7
  CC BY-SA 4.0 + ATOMIC 2020 CC BY 4.0, par `outils/bon_sens.py` : ce que chaque objet peut / ne peut pas faire, ses décors
  habituels) lu par `robot/bon_sens.py` (`inhabituel` : seulement les objets de `JUGES`, décors `PARTOUT` / `VOISINS` jamais
  signalés) ; `tailles_reelles.json` (tailles habituelles, Wikipédia ; Wikidata essayé, sans tailles pour des classes
  générales) ; `territoires_disputes.json` (Natural Earth, domaine public, 98 territoires, par `outils/territoires_disputes.py`) ;
  `robot/listes_de_reference.py` : `LOIS` (erreurs physiques des bancs d'essai VideoPhy-2, PhyGenBench, Physics-IQ, VBench-2.0)
  ajoutées à `controle.CONSIGNE_3D` et à `equipe.CONSIGNE_REALISATEUR` ; `DEONTOLOGIE` (BBC, Ofcom, Charte de Munich, Charte de
  Paris sur l'IA) ajoutée au réalisateur critique et au rédacteur en chef ; territoires disputés dans `ecrire.CONSIGNE` /
  `CONSIGNE_VERIF` (« contrôlé par… », « revendiqué par… », jamais « territoire russe »).
- **Contrôles à l'essai** (`liste_controle.essais`, `robot/qualite_video.py`, `robot/grammalecte_fr.py`) : `bon_sens_lieu`,
  `bon_sens_action`, `taille_irreelle` (objet `sur_mesure` hors des tailles réelles, ±50 %), `reconstitution_non_signalee`,
  `territoire_dispute`, `epilepsie` (IRIS d'Electronic Arts, portage Python MIT `iris-pse-detection` 1.1.2, WCAG 2.3.1 /
  ISO 9241-391, installé `--no-deps` dans creer.yml : il réclame opencv-python 5 ; son dossier « Results/ » va dans un dossier
  temporaire), `ecran_noir` (ffmpeg blackdetect), `lecture_rapide` (plus de 26 signes/s avec la voix : nos sous-titres suivent la
  voix, ~22 mesurés), `fin_de_ligne` (texte affiché qui finit par « LE », « DE »…), `grammalecte` (Grammalecte 2.3.0, GPL 3,
  téléchargé par creer.yml dans `~/.cache/buzz-grammalecte`, jamais copié dans le dépôt ; espaces insécables, apostrophes et
  exposants ignorés ; a trouvé « partisan ielle » et « 2,7% » dans Nvidia r6). Sur les rejeux (Nvidia r6, Fort Hood, Gizeh) :
  3 avis au plus par vidéo.
- **B. Tests** (`tests/test_references_publiques.py`) : **images de référence du moteur** (`tests/donnees/references_3d` : vraie
  reconstitution figée sans carte, 8 instants comparés ; écart moyen > 6 OU plus de 0,6 % de pixels nettement différents = le
  dessin a changé ; nuit au lieu de jour → 24, sous-titres disparus → 1,1 à 1,8 % ; changement VOULU :
  `REFAIRE_REFERENCES=1 python -m unittest tests.test_references_publiques`, puis regarder les images) ; **validateur officiel
  Khronos** (`gltf-validator` dans `robot/rendu/package.json`, `outils/valider_modeles.mjs`) : 6 modèles Nature Kit corrigés
  (nœud enfant déclaré racine, dessin inchangé), les 123 modèles sans erreur ; **tests au hasard** : 2 000 scènes 3D (aucun
  plantage, aucune action impossible, stable au 4e passage — a trouvé : règle V8 qui plaçait un bulldozer « près de l'épave »
  … lui-même, et se rejouait à chaque passage) et 300 textes pour `liste_controle.nettoyer` (2e passage sans changement).
- **Essayés puis ÉCARTÉS** : UTMOS (dépend de fairseq, abandonné, ne s'installe plus en Python 3.12) ; UTMOSv2 (MIT, torch
  ~1 Go) : repère une voix robotisée (0,6 / 5) et un son qui n'est pas une voix (1,2) mais presque pas une voix très abîmée
  (3,0 contre 3,2 pour la voix humaine) — Whisper fait déjà mieux ; à revoir pour un contrôle hebdomadaire. AlignScore
  (anglais seulement, transformers < 5, 2 Go) : article français → « 31 morts » vrai 0,36 contre fait inventé 0,33 ; article
  anglais → tout à ~0 : inutilisable. Plus tard : C2PA (preuve d'origine du fichier). Jamais : NHTSA, modèles VBench /
  VideoScore (carte graphique), Prose Storyboard Language.

## Analyse du journal du 11/12 (l'auteur : « le robot GitHub s'est arrêté en cours de création »)
AUCUNE machine de GitHub ne s'était arrêtée : les 20 tâches « en échec » du 08 au 11/12 étaient toutes des « Refaire » dont la
correction avait été REFUSÉE (« version PIRE, l'ancienne est gardée ») ; `refaire_video` renvoyait None → `SystemExit(1)` →
la garde (`creations_coupees`) croyait la machine coupée et relançait 2 fois la même correction (1 h 30 chacune, même
résultat), puis « arrêtée 3 fois » au journal. Corrigé : `principal.GARDEE` (correction refusée ou vidéo introuvable = la
tâche finit en SUCCÈS ; seule une vraie panne, 4 tentatives ratées, finit en échec). Causes des corrections « pires » :
1) `defauts.planches_fautives` comparait seulement forme / nom / titre → deux planches « mot » DIFFÉRENTES passaient pour
« identiques », la réparation en refaisait une autre… → même comparaison complète que la fabrication (`explication.identique`) ;
deux planches vraiment identiques sont FUSIONNÉES (`explication.fusionner_identiques`, dans `refaire_planches`) ;
2) nos propres hashtags de séries (#vraioufauxduvendredi, #lechiffredulundi) jugés « mal écrits » → `texte_propre.nos_hashtags`
(séries + hashtags fixes des réglages, jamais jugés) ; 3) « Vrai ou faux ? … » (1re phrase VOULUE du format) comptée comme
2e question par `coherence.examiner` → ignorée ; 4) vidéo de 58 à 61,5 s (Mbappé, 60,7 s) que la réparation n'arrivait pas à
allonger → `montage.monter_anime` laisse l'écran final (« Et toi ? ») plus longtemps (`DUREE_VISEE` 61,5 s,
`ALLONGER_FIN_MAX` 3,5 s). Et un vrai plantage : `KeyError 'duree'` à l'étape règles (Cannabis et MrBeast abandonnés les 09 et
10/12 : phrase ajoutée par une règle, ou numéros décalés par une phrase retirée, sans voix) → toute phrase sans voix est dite
avant le montage. Tests : `tests/test_journal_11_12.py`.
- **Publication refusée (11/12, l'auteur : « quand je veux publier les vidéos, il ne veut pas »)**. Causes : 1) `publication.auto`
  coupé depuis la pause du 27/11 → aucun créneau de publication, les vidéos cochées « À publier » attendaient pour toujours
  (« Lune » cochée le 08/12) → `publication_auto.main` : une vidéo COCHÉE part au prochain créneau même si « auto » est coupé
  (« auto » ne concerne plus que l'ajout automatique à la file) ; 2) blocages venus des règles FAUSSES corrigées le même jour
  (planches identiques, « Vrai ou faux ? » compté comme question, hashtags de nos séries) → `controle.regles_encore` les relit
  avec le code d'aujourd'hui (`coherence.questions_ok`, `texte_propre.nos_hashtags`, `planches_identiques_encore` sur le
  storyboard rangé, durée réelle) ; 3) « Publier quand même » bloqué par des règles de PRÉSENTATION → `controle.PRESENTATION`
  (durée, planches, questions, hashtags, rien de montré, chiffre pas affiché…) ne bloque plus une publication forcée, ni une
  vidéo de 20 à 58 s ; les règles de FOND (fait introuvable dans les articles, accusation, vie privée, faits non vérifiés, hors
  sujet, extraits perdus, moins de 70 % d'images) bloquent toujours. Tests : `TestPublication` (`tests/test_journal_11_12.py`).

## Vidéos plus fiables, plus qualitatives, droit au but (11/12, l'auteur : « fais tout »)
Constat sur les 23 vidéos du 04 au 11/12 : 6 à 90/100 ou plus, 15 sous 60, une vidéo sur deux refaite (jusqu'à 11 versions),
**1 seule publiable du premier coup sur 23 (4 %)**. Cause : trop de couches (une quinzaine d'IA et de correcteurs qui modifient
le travail du précédent) et une IA libre de tout inventer (scènes, chapitres). Changements :
1. **3D réservée** aux familles `accident`, `incendie_explosion`, `catastrophe` quand l'action est racontée
   (`explication.FAMILLES_3D`, `choisir`) ; le reste en motion design.
2. **Recettes du motion design** (`explication.recette`, `TEMPS`, `FAITS`, `texte_recette`, `forme_permise`,
   `appliquer_recette`) : 4 temps fixes (« L'essentiel » = phrase 0, « Le contexte » ~20 %, « Les faits », « Le bilan » ~20 %
   de la fin), un menu court de formes par temps et par famille ; l'IA choisit dans le menu et remplit les cases ; une forme
   hors menu est refusée (sauf somme → argent, durée → duree, chiffre → chiffres, personne citée → personne) ; chapitres
   toujours ceux de la recette, aussi pour les planches refaites.
3. **Droit au but** : `ecrire.CONSIGNE` (« DROIT AU BUT », 13 à 15 phrases, accroche de 8 mots au plus), `dossier.consigne`
   (plus de « sujet riche » à 18-24 phrases), `dossier.POINTS_A_COUVRIR` 5, `AJOUTS_MAX` 3, `PHRASES_MAX` 16.
4. **Moins de couches** : UNE seule correction automatique (`reparation.VERSIONS_MAX` 1, `sante.REPARATIONS_PAR_VIDEO` 1,
   une vidéo « -rN » n'est plus refaite seule la nuit : elle attend l'auteur).
5. **Mesure de la fiabilité** : `sante.premier_coup` (vidéos des 7 jours publiables du 1er coup : jamais refaites, note ≥ 90,
   aucune règle non respectée) dans `sante.json` (`premier_coup`) et le résumé de la santé ; objectif 80 %
   (`OBJECTIF_PREMIER_COUP`). **Banc d'essai** : les vraies vidéos rejouées avec la recette (`TestBancDEssai`).
Tests : `tests/test_recettes.py`.

## NOUVELLES NICHES : « L'Histoire en cartes » et « Et si… ? » (12/12, choix de l'auteur après le scan TikTok)
Scan du 11/12 (~54 comptes de motion design) : cartes d'histoire / de guerre animées = 558 000 vues en médiane (17 vidéos sur
40 au-dessus d'1 million), « Et si… ? » = 1,3 à 1,9 million, presque personne en français. L'auteur garde la chaîne actuelle
(peu de vidéos publiées) et la fait passer à ces deux niches ; l'actualité reste possible à la main.
- **Catalogue** `robot/niches.py` : `HISTOIRE` (36 sujets) et `ET_SI` (30), chacun avec ses pages Wikipédia précises (FR puis EN,
  `sources.article_wikipedia`, nom de robot clair `UA_WIKI` ; Wikipédia refuse le serveur de la session (429), marche sur GitHub)
  et, pour l'histoire, la période (`debut`, `fin`) et les mots-clés des territoires (`cles`, secours sans IA). `prochains` =
  sujets pas encore en vidéo (file.json `sujet_id`, une vidéo écartée libère le sujet) ; `du_texte` = sujet écrit à la main ;
  `docs/donnees/niches.json` = catalogue du site (`python -m robot.niches` après tout changement ; test qui le vérifie).
- **Robot** (`principal`) : formats `histoire` et `et_si` (`NICHES`) : sujets du catalogue (un différent par machine dans
  `planifier`), pas de contrôle de richesse de la presse, articles = pages Wikipédia, pas de citations ni de vidéos libres ;
  étiquette « HISTOIRE » / « ET SI… ? » (`niches.ETIQUETTES`) ; hashtags de la niche au lieu de #insolite #actu #buzz
  (`ecrire.HASHTAGS_NICHES`, jamais jugés mal écrits). Écriture : `ecrire.FORMATS` (histoire : récit dans l'ordre, date et lieu
  en tête de phrase ; et_si : la question, puis repères de temps, chaque conséquence appuyée sur un fait des sources et
  prudente) ; vérification d'un « Et si » : `VERIF_ET_SI` (une conséquence hypothétique tirée des sources n'est pas une erreur).
- **Frontières de l'époque** `robot/frontieres.py` : historical-basemaps d'A. Ourednik (GPL 3, usage commercial permis, PAS copié
  dans le dépôt : téléchargé au moment de fabriquer, cache `~/.cache/buzz-frontieres` dans creer.yml, crédit `CREDIT` dans la
  vidéo), 54 cartes du monde de -123000 à 2010 ; `annee_proche` (la carte d'avant, jamais d'après), `noms(annee)`, `formes`
  (géométries allégées par Douglas-Peucker, ~10 Ko pour 4 khanats mongols), `boite`.
- **Réalisation** `robot/histoire.py` (style `histoire`) : une IA cartographe découpe le texte en cartes (année racontée,
  1 à 4 territoires RECOPIÉS de la liste de la carte de l'époque, villes citées, flèches de conquête) ; `valider` : nom absent
  de la carte = retiré (petite faute corrigée par difflib), ville absente du texte et des sources = retirée (coordonnées de
  GeoNames si connues), étiquette aux mots inventés retirée ; sans IA (`secours`) : l'année dite dans chaque phrase et les
  territoires des mots-clés ; `couvrir` : chaque phrase a sa carte. Storyboard : scènes carte (`formes` de l'année,
  `formes_avant` qui s'effacent, un seul `cadre` pour toute la vidéo, `frontieres_actuelles: false`, `plan: false`, satellite
  Blue Marble), l'année en TRÈS gros (`sb.chrono_geant`, `#chrono.geant`), puis la question. Jamais en 3D ni en motion design ;
  pas de regard de l'IA sur la vidéo finie (les frontières viennent des données) ; `tout_montre` : une phrase est montrée si sa
  carte a des territoires, des villes ou des flèches.
- **« Et si… ? »** : toujours en motion design (`explication.choisir`, même si `motion_base` est coupé), recette à 4 temps
  `TEMPS_ET_SI` (La question · Tout de suite · Les jours suivants · Bien plus tard) et ses menus `ET_SI_MENUS`.
- **Création automatique** : réglage `creation.niches` (vide = actualité ; `["histoire", "et_si"]` = à tour de rôle,
  `publication_auto.format_auto`) ; site : Réglages → « Thème des vidéos créées toutes seules ».
- **Identité** : réglage `chaine` {nom, logo} (Réglages → 🏪 Ma chaîne) ; le logo choisi est posé en haut à droite des vidéos
  (`sb.logo`). 4 propositions (`outils/logos_niches.py` : vrai globe Natural Earth vu d'en haut) : Carte Blanche, L'Atlas Fou,
  Planète Curieuse, Mappemonde Express (`docs/marque/LISEZMOI.md` : bios, commentaire épinglé). En attente du choix de l'auteur.
- Site : Créer → cartes « 🗺️ L'Histoire en cartes » et « 🤔 Et si… ? » avec la liste des prochains sujets (déjà faits barrés,
  un bouton « Créer » par sujet), « Écrire mon propre sujet » dans la niche choisie. Tests : `tests/test_niches.py`.

## GRAND NETTOYAGE : fin de l'actualité, la chaîne repart à zéro avec ses deux niches (12/12, demande de l'auteur)
Supprimés : les 23 vidéos de l'ancien thème (file.json vide, miniatures, storyboards de l'aperçu ; fichiers vidéo des Releases
`v-…` / `rendu-…` effacés par l'ordre `menage_releases` de commande.yml — une session Claude ne peut pas supprimer de Release),
les sujets du buzz (buzz.json, videos_lues.json), les statistiques, le journal, la file d'attente et les reprises (garde.json),
la création « region » qui tournait (annulée). Réglages : `buzz.actif` false (nouveau : `buzz.actif()` → plus aucun relevé ni
alerte officielle, le métronome lance encore buzz.yml qui ne fait rien), `buzz.alertes` false, `creation.niches`
["histoire", "et_si"], séries et formats de l'actualité à 0, `video.citations` false, hashtag fixe #apprendresurtiktok ;
`creation.auto` false EN ATTENDANT la 1re vidéo d'essai validée par l'auteur. `publication_auto.reprendre_coupees` ne reprend
jamais une création d'un format hors des niches. Site : onglet Sujets = les deux catalogues (`rendreNiches`, `#niches-vue`,
l'ancien contenu buzz gardé caché dans `#buzz-ancien` pour ses identifiants), Créer = seulement les deux niches (histoire par
défaut), Réglages sans la détection du buzz ni les formats de l'actualité (gardés cachés), nom de la chaîne du réglage
`chaine.nom` dans l'en-tête. Le code de l'actualité reste dans le robot (secours), il n'est plus proposé.

## Nom de la chaîne : « Curieuse Terre » (12/12, choix de l'auteur)
« Terre Curieuse » était déjà pris sur TikTok. Logo `docs/marque/logo-curieuse-terre.png` (globe vert et bleu Natural Earth +
loupe jaune, `outils/logos_niches.py` : `logo_curieuse_terre`, `icone_curieuse_terre`), icônes du site `docs/logo-*.png`
(même globe sans texte). Réglage `chaine` = {nom « Curieuse Terre », logo `logo-curieuse-terre.png`} (reglages.json et
`commun.REGLAGES_DEFAUT`) : logo en haut à droite des vidéos, nom dans l'en-tête du site, manifeste, onglet Ma chaîne. Pastille
des vidéos = nom de la chaîne en majuscules (`realisateur._etiquette`, plus « BUZZ INSOLITE ») sauf étiquette de la niche
(HISTOIRE, ET SI… ?) ou d'un drame. Bio, pseudos à essayer et commentaire épinglé : `docs/marque/LISEZMOI.md`.

## Tout le robot adapté aux deux niches (12/12, l'auteur : « adapter tous nos outils, toutes les IA et absolument tout le reste »)
- **Voix des dates et chiffres romains** (`nombres.dates_et_romains`, au début de `dire_les_nombres`) : « Louis XIV » → « Louis
  quatorze », « XIIIe siècle » → « treizième siècle », « Napoléon Ier » → « premier », « 52 av. J.-C. » → « avant Jésus-Christ »,
  « -221 » → « 221 avant Jésus-Christ » (jamais devant °C, %, km), « (1939-1945) » → « de 1939 à 1945 » ; « Le », « De »,
  « Vitamine C » intacts (une lettre seule n'est un chiffre romain que si c'est I, V ou X). Les sous-titres restent écrits.
- **Noms historiques** : section « histoire » de `robot/donnees/phonetique_monde.json` (Gengis Kane, Témoudjine, Khorezme,
  Ténotchtitlane, Peurl Arbeur, Tchik-chouloub… ; Charlemagne, Samarcande… gardés tels quels).
- **Chaque IA sait ce qu'est la vidéo** : `niches.contexte(format)` → `ia.CONTEXTE` (posé au début de `principal.fabriquer`),
  ajouté au message système de CHAQUE appel (`demander_json`, `regarder_json`) : pas d'actualité, Wikipédia = la référence,
  dates anciennes / frontières approximatives / chiffres estimés / conséquences hypothétiques = normaux. Consignes du
  rédacteur en chef, du motion design, du dossier, de la voix… ne disent plus « actualité » seulement. Dossier du sujet aussi
  pour les niches (`ecrire`).
- **Règles de l'actualité sautées pour l'histoire** : vie privée (`texte_propre.vie_privee`), titre qui « accuse »
  (« l'assassinat de César » est un fait) ; jour de la semaine jamais recalculé avant 1583 (`liste_controle.jour_faux`).
- **Musique** : histoire = épique, « Et si » = suspense quand l'IA dit « neutre » (`ecrire.normaliser`).
- **Couverture** (`couverture.instant_fort`) : histoire = la carte qui montre le plus de territoires ; « Et si » = la 2e planche.
- **Santé et essai de la nuit** : buzz coupé (`buzz.actif()` faux) → Wikipédia FR / EN et frontières de l'époque essayées
  (`sante.verifier_sources_niches`, `essai_nuit`) au lieu de la presse, des vidéos libres et des comptes TikTok ; site : carte
  « Comptes TikTok » cachée. Tests : `tests/test_niches_adaptation.py`.

## Outils trouvés par la recherche sur les deux niches (12/12, l'auteur : « intègre tout ce que tu as trouvé »)
Toutes les données ont une licence qui permet l'usage commercial (vérifiée) ; crédits dans la mention du bas de la vidéo.
- **Frontières année par année** (`robot/cliopatria.py`, Cliopatria du Seshat, CC BY 4.0, 3400 av. J.-C. – 2024) : source
  PRINCIPALE de `frontieres.py` (`clio_actif`, `annee_proche` = l'année exacte, `noms`, `formes`, `annees_periode`, `credit()`),
  historical-basemaps en secours. Téléchargée sur GitHub seulement (ou `CLIOPATRIA=1`), allégée dans `~/.cache/buzz-frontieres/
  cliopatria/leger.json` (cache creer.yml `frontieres-v2-cliopatria`). **L'empire GRANDIT pendant la scène** : `F.etapes` →
  `formes[].etapes` (forme de chaque année entre deux cartes, sur les 80 premiers % de la scène, fondu dans moteur.js) et
  l'ANNÉE DÉFILE (entrées de `chrono` avec `fin_phrase` + `f`, même `groupe` = même barre de chapitre ; `realisateur._instant`).
- **Voies romaines** (Itiner-e, CC BY 4.0, `outils/voies_romaines.py` → `robot/donnees/voies_romaines.json`, 624 Ko) : fil doré
  sous les territoires (`sc.lignes`) si le texte parle de Rome et que l'année est entre -300 et 600 (`histoire_donnees`).
- **Lieux antiques** (Pleiades, CC BY 3.0, `outils/lieux_antiques.py` → `lieux_antiques.json`, 30 000 noms) : Alésia,
  Carthage, Lutèce… trouvées quand GeoNames ne les connaît pas (`histoire._ville`).
- **Batailles** (Wikidata, CC0, `outils/batailles.py` → `batailles.json`, 8 816 batailles datées et localisées) : épingle ⚔️
  (`.repere.bataille`) seulement pour une bataille RACONTÉE (mot de combat + lieu de la bataille dans la phrase, ±40 ans).
- **Relief ombré** (`robot/ombrage.py`, Terrain Tiles AWS) : une image transparente pour toute la vidéo (`sb.ombrage`),
  montagnes éclairées du nord-ouest, sous les frontières.
- **Style « vieux parchemin »** au choix (Réglages → Cartes de l'Histoire, `video.carte_style`) : terres beiges, mer
  gris-vert, trait d'encre, bords bruns.
- **Étiquettes qui ne se chevauchent plus** (moteur.js, `placer`) : villes et territoires poussés vers le bas si la place est prise.
- **Règles TikTok** : quelque chose change toutes les 13 s au plus (`histoire.rythmer` coupe une carte trop longue, la
  caméra relance) ; **boucle** : la question s'affiche sur la PREMIÈRE carte (`boucle`), la fin ressemble au début.
- **« Ce jour-là »** (site, onglet Sujets) : les événements du jour lus par le navigateur sur l'API Wikipédia, anniversaires
  ronds (25, 50, 100 ans) en tête ⭐, bouton « Créer » = sujet d'histoire écrit.
- **Côtes noyées** (`robot/inondation.py`) : « Et si la glace fondait ? » (Groenland 7 m, toute la glace 70 m) → avant / après
  calculé sur les vraies hauteurs (Pays-Bas, Belgique, nord de la France), posé par `satellite.appliquer` avec ses textes
  (`texte_avant` / `texte_apres`) ; chiffres donnés aux IA comme un article. Nouveau sujet « Et si toute la glace de la Terre fondait ? ».
- **Impact d'astéroïde** (`robot/impact.py`, formules de Collins, Melosh & Marcus 2005) : énergie, cratère, boule de feu,
  magnitude, souffle → pseudo-article donné aux IA (`niches.articles`) pour les sujets d'astéroïde / météorite.
- **Musique classique du domaine public** (`musiques.CLASSIQUE`, enregistrements Musopen sur Wikimedia Commons, licence relue
  fichier par fichier `licence_libre` : domaine public ou CC0 seulement) : workflow « Musiques libres » ; l'Histoire la
  choisit d'abord (`sons.musique(classique=True)`). Commons refuse le serveur de la session (429) : à lancer sur GitHub.
- **Écartés** : population urbaine historique de la NASA / SEDAC (licence non indiquée, site injoignable) ;
  OpenHistoricalMap (CC0 mais carte très incomplète hors Europe ; Cliopatria couvre tout le monde, année par année).
Tests : `tests/test_niches_outils.py`.

## 1re vidéo des Mongols (12/12, 100/100 mais mauvaise) : écriture « comme une discussion » et règles du récit (l'auteur : « intègre toutes les propositions », « mieux vaut copier ce qui marche quand tu parles à une IA »)
Défauts de la vidéo (run 48979078727, 91 s, 3 h de fabrication) : récit dans le désordre (1272 → 1260 → 1162 … 1368 → 1227,
mort de Gengis Khan racontée deux fois), 1re phrase cassée sans verbe, « Wikipédia rappelle que… », période « 1272 – 1227 »,
« MONGOL EMPIRE » en anglais, ancien logo « BUZZ » sur la couverture, bande grise en bas (l'Antarctique), « Empire » appris en
« Êmpire » par la voix, carte redessinée 4 fois (25 min chacune, sur UNE machine). Causes : de PETITS modèles qui réécrivaient
phrase par phrase (téléphone arabe), l'étape « profondeur » qui ajoutait des phrases n'importe où, des règles qui ne voyaient
pas l'ordre des dates. Pour TOUTES les vidéos des niches :
- **Écriture comme une discussion** (`robot/recit.py`) : UNE grande IA (`ia.demander_json(seulement_grands=True)`,
  `ia.PETIT_TEXTE` écarte les petits modèles, gemini-2.5-pro en tête de `GRANDS`) écrit TOUT le récit selon un plan en 5 temps
  (`PLANS` : chapitres, année, lieu, personne de chaque phrase ; 14 à 17 phrases ; accroche de 10 mots au plus SANS date) ;
  une IA d'un AUTRE fournisseur SIGNALE les fautes (`relire`, jamais de réécriture), un lecteur exigeant note sur 10 (`lire`),
  puis la grande IA réécrit le texte ENTIER avec toutes les remarques (`reecrire`) ; 3 tours au plus, la meilleure version
  gardée (`NOTE_MIN` 8). Les dates sont vérifiées dans Wikidata à chaque tour (`robot/wikidata.py` : naissance, mort,
  fondation, fin, date d'un événement ; ±2 ans, ±6 avec « vers » ; une seule année fausse = remplacée). `principal.texte_niche`
  remplace pour les niches les réécritures phrase par phrase (profondeur, contrôle du texte).
- **Règles du récit** (`robot/chronologie.py`, `regles.regles_du_recit`, BLOQUANTES, au catalogue `defauts.CATALOGUE`) :
  `sans_verbe` (Lexique 3.83 : formes conjuguées, cache `phonetique-v6` ; « le règne » = nom, « le proclame » = verbe),
  `phrase_collee`, `parle_des_sources`, `accroche_datee`, `accroche_longue`, `annee_recule`, `evenement_double` (même
  naissance / mort / fondation deux fois), `date_fausse`, `nom_anglais` (étiquette de carte, réparée par `noms_fr.traduire`),
  `periode_a_l_envers`. `remettre_dans_l_ordre` trie le récit par années (l'accroche reste en tête, la question à la fin).
  Réparation d'une phrase (`reparation.corriger_phrase`) : grands modèles seulement, refusée si elle casse l'ordre
  (`_chronologie_sure`). Rédacteur en chef : année affichée ≠ année dite, nom anglais = GRAVE.
- **Carte** (`histoire.storyboard`, moteur.js) : noms en FRANÇAIS (`robot/noms_fr.py` : table, Wikidata enwiki → frwiki,
  règles « Kingdom of Georgia » → « Royaume de Géorgie », grande IA), caméra qui voyage de lieu en lieu (`cadre_avant`, recul
  à mi-chemin), carte inclinée 16°, relief et lueur des territoires, Antarctique masqué, cavalier 🐎 sur les flèches,
  compteur des superficies (« 24 millions de km² ≈ 2,4 fois l'Europe »), portraits du domaine public (`robot/portraits.py`,
  Wikipédia → Commons, licence relue, 3 au plus), frise du temps en bas, chapitres dans l'horloge, période min – max, grain
  et vignette ; rythme 9 s au plus. Pas de règle « image figée » pour les cartes (`tout_montre.ecrans_figes`). Toute vidéo
  (pas seulement la 3D) est dessinée sur plusieurs machines (`realisateur.rendre`). Étiquette HISTOIRE / ET SI… ?, jamais
  ACTUALITÉ ; logo de la couverture = celui des réglages (`montage.logo_de_la_chaine`).
- **Son** : pause de 0,7 s à chaque changement de chapitre (`sons.PAUSE_CHAPITRE`) ; tambours de guerre FABRIQUÉS par le
  robot (`sons/reconstitution/tambours.mp3`, synthèse ffmpeg) sous une bataille racontée, galop sous une flèche de conquête
  (`realisateur.sons_histoire`) ; 52 noms de l'histoire mongole dans `phonetique_monde.json` ; la voix n'apprend plus jamais
  un mot français courant ni une élision (« Empire », « L'Ilkhanat » retirés de prononciation.json).
- Non fait : une musique différente par chapitre.
Rejeu : `tests/test_recit.py` (vrai texte dans `tests/donnees/rejeu_mongols` : refusé par les règles ; la bonne version
passe ; boucle d'écriture simulée). **Toute modification doit garder ce rejeu au vert.**

## UNE PHRASE = UN MORCEAU DE VIDÉO (12/12, idée de l'auteur : « les IA corrigent sans altérer tout le reste de la vidéo »)
Avant : une phrase corrigée qui durait 1 s de plus décalait TOUT ce qui suit → toute la fin était redessinée (7 à 25 min).
`robot/morceaux.py`, pour toutes les vidéos dessinées (3D, motion design, cartes) :
- chaque phrase commence pile sur une image (`aligner`, dans `montage.monter_anime` : pause allongée de moins d'1/30 s,
  silences au 1/100 000 s) ; `sb["coupes_images"]` (début de chaque phrase) et `sb["uids"]` (phrase de chaque morceau) ;
- rendre.mjs pose une image-clé au début de chaque phrase ; après un rendu complet, `decouper` range la vidéo en un morceau
  par phrase (`anime.mp4.morceaux/` + `morceaux.json`, sans réencoder, nombre d'images vérifié) ;
- après une correction (`realisateur.rendre` → `corriger`), chaque morceau est comparé à l'ancien morceau de la MÊME phrase
  (même uid, même nombre d'images ; images de contrôle tous les 15 images, `image_changee`) : identique = repris tel quel
  même s'il a glissé dans le temps ; seuls les autres sont redessinés (`realisateur._rendre_plages` : sur plusieurs machines
  si possible) ; tout est recollé sans réencoder, sinon rendu complet comme avant ;
- moteur.js : la lente dérive de la carte va à vitesse FIXE (5 % en 8 s), jamais selon la durée de la scène (sinon une
  phrase allongée changeait toutes les images de sa scène) ; le fondu au début d'un morceau dépend de la phrase d'avant :
  il est redessiné si elle change (normal) ;
- les morceaux et leur storyboard vont dans l'archive de travail (`refaire.archiver`) : « Refaire » ne redessine que les
  phrases qui changent. Essai réel (carte des Mongols, 6 s) : point ajouté sur la 3e phrase = 1 morceau sur 3 redessiné ;
  2e phrase allongée de 0,5 s = la 1re reprise telle quelle. Tests : `tests/test_morceaux.py`.
- **2e fabrication des Mongols (12/12, run 49002244798, arrêtée à l'étape voix)** → corrigé pour toutes les vidéos :
  1) « Hongrie → ^((haspiré))\ongri » (prononciation tirée du Wiktionnaire mal convertie) faisait PLANTER la voix (`re.sub`
  lisait « \o » comme un code) : remplacement par une fonction, toute prononciation illisible ignorée (`_lisible`), et un nom
  qui a sa page dans le Wiktionnaire FRANÇAIS (Pologne, Hongrie, Transoxiane) n'est jamais réécrit ; 2) « quatre ulus » devenu
  « quatre plus » par LanguageTool → un mot écrit tel quel dans les sources n'est jamais « corrigé » (`langue.corriger(articles)`) ;
  3) réécriture du récit perdue sur une réponse illisible → 3 essais en écartant le fournisseur raté, 12 000 jetons ;
  4) Wikidata muet (« 0 entité ») : `normalize=1` n'est permis qu'avec UN titre → retiré, toute erreur écrite au journal.
- **3e fabrication des Mongols (12/12, run 49006459275, 2 h 32, 49/100) : un texte JUSTE bloqué par des règles fausses** →
  corrigé pour toutes les vidéos : 1) « Un berger mongol a bâti l'empire » jugé « sans verbe » (« a » seul, 1 lettre, était
  ignoré) ; 2) « la mort de Kubilai Khan » prise pour une 2e mort de Gengis Khan et « Kubilai Khan proclame la dynastie Yuan »
  pour un 2e sacre (chaque mot du nom comptait seul : « Khan ») → `chronologie.personnes` (le nom ENTIER) ; deux phrases justes
  avaient été retirées ; 3) « sécurise », « méritocratique » pris pour des mots inventés → la règle `mot_inconnu` consulte aussi
  le Wiktionnaire français complet (6 lettres et plus ; « ielle » reste refusé), et retirer le morceau qui porte le mot n'est
  permis que si le reste garde un verbe (« En 1270, sous Kubilai Khan, stimulant le commerce. » cassée) ; 4) carte de 1162 sans
  territoire (« Khamag Mongol » absent des frontières) → `histoire.remplir_vides` : territoires des mots-clés du sujet à
  l'année de la carte, et l'accroche SANS date montre l'empire à son plus grand ; 5) retirer UNE phrase faisait redessiner 10
  morceaux sur 13 (un repère par carte sur la frise du temps, dessiné sur TOUTES les images) → repères retirés, la frise ne
  dépend plus que du curseur. Aussi vu : les grandes IA avaient atteint leur limite du jour (réécriture du récit impossible,
  cartographe sur un petit modèle) ; une relance annulée À LA MAIN doit être marquée `annulee_par_auteur` dans garde.json
  AUSSITÔT, sinon la garde la relance (2 fois ce soir). Tests : `TestMongolsR3` (`tests/test_recit.py`).

## Vidéos plus VIVANTES, voix plus rapide, accroche plus forte (12/12, l'auteur : « je m'endors », « la voix est trop molle », « pas assez hook »)
- **Voix** : le réglage `video.vitesse` était à 1,1 alors que PLUS PETIT = PLUS RAPIDE (Qwen3 : atempo = 0,90 / vitesse) →
  la voix était RALENTIE de 10 %. Maintenant 0,75 (atempo 1,2) dans reglages.json, `commun` et le site ; silence entre deux
  phrases 0,12 s (avant 0,18 ; `sons.caler_pauses`), avant un chapitre 0,4 s (avant 0,7).
- **Cartes de l'Histoire** (moteur.js, tout calculé d'après t : morceaux par phrase intacts) : coup de zoom à chaque carte
  et poussée de 14 % en 8 s, caméra qui flotte et TREMBLE à une bataille ; frontières qui respirent + pointillés qui défilent
  + reflet qui balaie le territoire ; CAVALIERS (🐎 avant 1870, 🪖 ensuite) qui chevauchent dans chaque territoire avec leur
  poussière ; flèches avec pointe, traits qui coulent et 3 cavaliers ; bataille = éclair, flammes 🔥 qui dansent, fumée qui
  monte ; ondes sur les villes ; nuages et leur ombre qui passent ; poussière dorée ; reflet de lumière à chaque carte ;
  une carte change toutes les 6,5 s au plus (`histoire.RYTHME_MAX_S`). ⚠️ Un émoji dessiné sur le canvas prend l'opacité de
  `fillStyle` : toujours `cx.fillStyle = "#fff"` avant (cavaliers invisibles au 1er essai).
- **Motion design** (explication.js) : coup de zoom à l'entrée de chaque planche, petit battement à chaque élément qui
  apparaît sur la voix, poussée plus forte, dérive plus ample, fond 2 fois plus rapide, 110 particules, traits de lumière.
- **Accroche** (`recit.CONSIGNE_HISTOIRE`) : phrase 0 qui CHOQUE, phrase 1 = la PROMESSE sans date, rythme TikTok (phrases de
  6 à 15 mots, verbes d'action, un rebondissement toutes les 3 phrases, jamais de phrase molle) ; le lecteur note aussi
  l'ennui.
- **Aucun doublon de sujet (12/12, l'auteur : « les nouvelles vidéos doivent remplacer les anciennes »)** : deux vidéos des
  Mongols restaient sur le site (une 1re fabrication et une nouvelle, identifiants différents : seule la base « -rN » était
  comparée). Maintenant une vidéo nouvelle OU refaite remplace toute autre vidéo NON PUBLIÉE du même `sujet_id`
  (`principal.versions_remplacees`, aussi à la création dans `creer`, fichier vidéo et miniature supprimés) ; la santé de la
  nuit regroupe par sujet (`sante.cle_sujet`, la plus récente gardée). Test : `TestPasDeDoublon`.

## GitHub Models retiré (12/12, recherche d'outils demandée par l'auteur)
GitHub Models a FERMÉ le 30/07/2026 : retiré de `ia.ORDRE`, `VISION_ORDRE`, `GRANDS` et des workflows (`GITHUB_MODELS_TOKEN`) ;
sa fiche reste dans `FOURNISSEURS` mais n'est plus jamais appelée. Rapport complet de la recherche (outils gratuits pour
l'image, l'animation, les cartes, le son, la voix, les agents IA) : `reports/` de la session, résumé donné à l'auteur.

## Outils du rapport intégrés, 100 % gratuits (12/12, l'auteur : « intègre tout », « reste à 100 % gratuit »)
- **Juge qui regarde la VIDÉO entière** (son compris) : `ia.regarder_video` (API Gemini gratuite, vidéo allégée en 360p 6 i/s
  par `ia.video_legere`, 18 Mo au plus) ; le rédacteur en chef regarde d'abord la vidéo finie (`equipe.regarder_video_finie`,
  grille oui / non `GRILLE` : accroche, voix = image, lisible, vivant, voix claire, son, fin), sinon les images fixes comme avant.
  **Juge A / B** (`equipe.comparer_versions`) : une vidéo corrigée est comparée à l'ancienne dans les DEUX ordres ; avis gardé
  seulement s'il est le même (étape comparaison de `principal`). **Vidéo piège** (`equipe.video_piege`, essai de la nuit) : 4 s
  d'écran noir et deux textes l'un sur l'autre ; un juge qui la laisse passer est mis de côté (`essai_nuit.juge_video_fiable`).
- **Textes qui se chevauchent, sans IA** (`robot/chevauchements.py`, `rendre.mjs --boites`) : boîtes de tous les textes
  (page + canvas) à quelques instants → chevauchement, hors de l'écran, sous les boutons de TikTok ; règle « texte_chevauche »
  À L'ESSAI. Étiquettes de la carte placées à la FIN de l'image (après le titre et l'horloge) et gardées dans l'écran.
- **Voix Pocket TTS** (Kyutai, poids CC BY 4.0, `robot/pocket_voix.py`, voix `pocket-javert`, CC0) au choix dans Réglages ;
  installée à la demande (~/venv-pocket). Voix jean / cosette écartées (non commerciales). Non fait : la voix de référence
  « énergique » Qwen 1.7B (modèle de 4 Go, à faire sur GitHub si l'auteur le demande).
- **Emojis en 3D** Fluent Emoji 3D (Microsoft, MIT, `robot/rendu/emoji3d/`, 3 391 images) partout où un emoji est dessiné
  (`emoji3d.js`) ; **titre animé mot par mot** ; **rideau en diagonale** entre deux cartes de l'Histoire.
- **Fond « atlas en relief »** Natural Earth (domaine public, `outils/fond_relief.py` → `robot/rendu/fonds/relief/`, z0-5) par
  défaut pour l'Histoire (Réglages → Cartes : relief / satellite / parchemin, `video.carte_style`).
- **Globe d'ouverture** (`TYPES.globe` de moteur.js, `fonds/globe.jpg`) : la Terre tourne jusqu'à la région puis s'efface sur
  la 1re carte (2,6 s) ; réglage `video.globe_ouverture` (vrai par défaut). Projection calculée sur Canvas, sans carte graphique.
- Son : la musique baissait déjà sous la voix (sidechaincompress de `sons.mixer`) ; woosh entre les écrans laissé coupé
  (l'auteur ne l'aime pas). 3D : postprocessing / N8AO non branchés (les deux niches n'ont plus de 3D).
- GitHub Models retiré (fermé le 30/07/2026). Tests : `tests/test_outils_rapport.py`.

## Vidéos « clean » : AUCUNE source écrite sur la vidéo (12/12, demande de l'auteur)
Ni « Sources : … », ni mention du bas (« Frontières : Cliopatria… · Fond : Natural Earth »), ni crédit de photo à l'écran
(`moteur.js` : `SANS_SOURCES`, `#source`, `#mention`, `.credit` cachés ; `sb.sources_a_l_ecran = true` pour les remontrer ;
`montage` classique sans « Sources : » au dernier écran). Les crédits EXIGÉS par les licences (CC BY : Cliopatria, Pleiades,
Itiner-e, portraits…) partent dans la DESCRIPTION TikTok (`principal.credits_donnees` → `credits` de la fiche →
`publier.texte` « 🎞️ Crédits : … »).

## Voix ÉPIQUE par défaut (13/12, choix de l'auteur après écoute de 5 extraits : « le num 3 »)
L'auteur trouvait la voix « trop molle ». `outils/voix_energiques.py` + workflow « Extraits de voix à écouter »
(`voix-essai.yml`, à la main) : Qwen3-TTS 1.7B VoiceDesign invente 3 voix d'homme énergiques (conteur, TikTok, épique),
puis Qwen3 0.6B les imite sur 2 phrases des Mongols comme dans une vraie vidéo (+ voix actuelle et Pocket pour comparer) ;
extraits en artefact de la tâche. Choisie : **`qwen-epique`** (référence `sons/voix/narrateur_epique.wav` + son texte dans
`references.json`), voix par défaut (`commun`, `reglages.json`, site, essai de la nuit). Le narrateur posé reste au choix.

## Réalisateur des vidéos d'histoire : plongées 3D sur l'action + story-board à valider (13/12, l'auteur : « à chaque action, un gros zoom réaliste », « valider les plans d'abord », « fait tout »)
Constat sur la vidéo des Mongols du 13/12 (85 s, 49/100) : presque toute la vidéo sur la carte du monde, année bloquée à 1210
pendant « cinq ans plus tard ». Pour TOUTES les vidéos d'histoire :
- **Le réalisateur** (`robot/plans_histoire.py`) : catalogue de 21 PLANS (`PLANS` : accroche, chevauchée, invasion, siège,
  bataille, soumission, rassemblement, couronnement, mort du chef, partage, fondation, traversée, flotte, enfance, apogée,
  chute, commerce, révolte, épidémie, traité, carte), chacun avec ce qu'on voit, les mots qui le déclenchent (`plan_de`,
  `ORDRE`), sa caméra, son son et son importance ; **livre de 43 règles** (`REGLES`, codes A accroche, B fidélité aux faits,
  C transitions, D rythme, E son, F auteur) : accroche = charge de cavalerie droit vers la caméra puis envol jusqu'à la carte
  (A1, A2), jamais plus de 5 plongées de suite (D4), 80 % des phrases au plus (D3), une plongée trop courte (< 2,6 s) couvre
  toute sa phrase (D1), la question reste sur la carte (D5), l'année de chaque phrase (« cinq ans plus tard » → 1215,
  `annees_des_phrases`, B4 corrige l'horloge), le VRAI lieu (`lieu_de_phrase` : ville de la carte → bataille racontée →
  GeoNames / Pleiades → territoire nommé de l'époque `lieu_par_territoire` → centre du territoire), la direction dite
  (« vers l'ouest » → les cavaliers galopent vers la gauche de l'écran, carton rouge « ← VERS L'OUEST »), le décor d'après
  le lieu (`biome` : steppe, désert, plaine, forêt, montagne, neige, côte, rivière ; vrai relief sur GitHub), armée moderne
  après 1870. `mettre_en_scene` découpe chaque carte autour des plongées : la carte zoome ×16 sur le lieu (`plonge_fin`),
  la plongée joue l'action, puis la carte reprend ZOOMÉE sur le lieu et recule (`_remontee`, `cadre_avant`) pendant que le
  territoire grandit ; elle repart TOUJOURS des cartes d'origine (`anim["_avant_plongees"]`) : rejouable autant de fois que
  l'auteur change d'avis. Le globe d'ouverture disparaît quand il y a une accroche.
- **Plongées 3D** (`robot/rendu/plongee.js`, scène de BASE `plongee`) : terrain du biome (bruit aplati près de l'action, vrai
  relief mêlé, eau), armées en instances (cheval + cavalier + jambes au galop, lances, bannières, poussière), ville fortifiée
  (murs, créneaux, tours à toit de pagode en Asie de l'Est, 140 maisons, palais, porte qui s'ouvre, incendies), yourtes,
  campement, catapultes, volées de flèches, navires ; une caméra par plan (charge, envol, travelling de 3/4 avant,
  survol, orbite, approche, bataille qui tremble au choc, descente, contre-plongée) qui descend du ciel au début et remonte
  à la fin ; carton du lieu (nom, année, direction). Sons des plans (`realisateur.sons_histoire` : galop, tambours + choc,
  feu, foule, vent, rivière, marteau ; 24 sons au plus). `realisateur.pour_rendu` : `debut_part` (la carte reprend au
  milieu de la phrase).
- **Story-board à valider** (`robot/validation_plans.py`, réglage `video.valider_plans` en minutes, Réglages → « Story-board à
  valider » ; **COUPÉ par défaut depuis le 13/12, choix de l'auteur : `valider_plans` 0 = la vidéo se fabrique sans attendre**) : seulement les vidéos des niches lancées DEPUIS LE SITE (`ORIGINE=site`, creer.yml), jamais la création
  automatique. Juste avant le dessin (`montage.monter_anime`) : une image fixe par phrase (`instants` : au milieu de la
  plongée, sinon de la phrase), petites vignettes JPEG (240 px) + le plan de chaque phrase → fichier `planches-av-…` de la
  branche avancement (`avancement.publier_planches`, republié toutes les 80 min) ; la barre d'avancement montre « 🎬 À toi :
  voir et valider le story-board » → fenêtre `#planches` du site (image, texte, plan, liste des plans, remarque) →
  « ✅ Fabriquer la vidéo » ou « 🔁 Appliquer mes changements » (ordre `valider_scenario` avec `plans` / `remarques`,
  `avancement.attendre_reponse` n'accepte qu'une réponse postérieure au story-board). Histoire : `plans_histoire.appliquer_choix`
  (« rester sur la carte », un autre plan, une remarque qui nomme un plan : « je veux voir le siège ») puis nouvelle mise en
  scène ; « Et si… ? » : `explication.refaire_selon_auteur` (une grande IA refait SEULEMENT les planches demandées, mêmes
  contrôles, sinon planche sûre ; `NOMS_FORMES` = noms lisibles des animations). 6 tours au plus ; sans réponse = dessin tel
  quel. Les choix restent dans le script (`_plans_auteur`, `_remarques_auteur`). Tests : `tests/test_plans_histoire.py`
  (vrai texte des Mongols dans `tests/donnees/rejeu_mongols_plans`, chaque plan dessiné par node).

## Vidéo des Mongols du 13/12 (3 h 52, « à vérifier ») : les plongées 3D comptent comme MONTRÉES
La règle « rien de ce qui est dit n'est montré » (`tout_montre.non_montrees`, style histoire) ne comptait que les cartes avec
territoires : 7 phrases jouées par une plongée 3D jugées « non montrées » → 1 h 40 de réparation inutile, puis « à vérifier ».
Corrigé : une scène `plongee` avec un `plan` montre ses phrases ; `controle.ecran_montre_encore` relit le storyboard rangé
(phrase k au milieu de `coupes_images`) et lève ce faux blocage sur les vidéos déjà faites. Test : `TestPlongeesMontrees`.

## Plans fidèles à la phrase, jamais clonés, toujours d'ensemble (13/12, l'auteur après la vidéo des Mongols : « des plans clonés », « ce qui est dit doit vraiment être créé », « aucun zoom, un plan global du sujet et de tout ce qui l'entoure »)
Défauts de la vidéo : « Ögedei prend la tête de l'empire » joué en SIÈGE (« prend la »), « la dynastie Yuan s'effondre » joué
comme le couronnement de Kubilaï (même plan copié), « GENGIS KHAN », « ÖGEDEI », « DIVISÉ EN QUATRE » écrits comme des LIEUX
(étiquette de la carte reprise), caméras à 34-42 m qui poussaient vers l'avant. Règles pour TOUTES les vidéos d'histoire
(`robot/plans_histoire.py`, `robot/rendu/plongee.js`) :
- **Bon plan** : siège seulement pour « prendre d'assaut / prendre la ville » ; couronnement = « devient khan / empereur »,
  « prend la tête », « fonde la dynastie », « succède »… ; la chute passe AVANT le couronnement (`ORDRE`).
- **Qui et quoi, d'après la phrase** (`acteurs`) : le chef (nom dit, ou le chef d'avant pour « il / le conquérant ») et la
  cible (ville, pays, peuple, « Dynastie Yuan ») → `chef` / `cible` de la plongée, écrits DANS la scène sur ce qu'ils désignent
  (`etiquette` de plongee.js : jaune sur le chef / l'armée, rouge sur la ville / l'adversaire) ; règle B13.
- **Jamais une personne comme lieu** : le lieu de secours (territoire de la carte) n'a plus de nom ; le carton n'écrit qu'un vrai
  lieu ou la cible (`titre_du_plan`) ; pays cités « en Chine » (`PAYS`, `pays_dit`) ; territoire nommé cherché à ±5 ans.
- **Décor selon la phrase** (`composition`) : couronnement dans un camp de yourtes (kurultaï) ou devant la ville / le palais
  (dynastie, capitale, Chine) ; siège qui brûle seulement si pillage / incendie dit ; mort au milieu du camp en deuil (et
  l'armée si « campagne ») ; chute = ville en ruine qui fume, le nom de la dynastie sur sa ville.
- **Jamais de clone** (règle A9) : un plan déjà joué AILLEURS dans la vidéo revient avec une autre `variante` (autre côté de la
  caméra, autre disposition : graines + 13 × variante) ; `signature` / `clones` : deux plongées identiques sont interdites.
- **Plans d'ensemble** (règle A10, `LARGES` de plongee.js) : 170 à 270 m (×0,62 pour une estrade ou une tente), distance
  CONSTANTE, simple glissement latéral, plus aucune poussée vers l'avant ni contre-plongée au ras du sol ; la caméra vise le
  milieu entre la ville et l'armée ; descente d'entrée adoucie.
- Choix D3 / D4 : une phrase qui nomme quelqu'un ou quelque chose compte plus (Djébé n'est plus oublié).
Tests : `TestPlansFidelesSansClone` (`tests/test_plans_histoire.py`).

## MODE RAPIDE par défaut (13/12, l'auteur : « pourquoi est-ce si lent ? », choix n° 1)
Vidéo des Mongols : 3 h 50 dont 1 h 23 de relecture / réécriture du texte par les IA et 2 h 03 de réparations automatiques,
pour ~25 min de vrai travail. Réglage `video.rapide` (vrai par défaut, `principal.mode_rapide`) : récit relu et réécrit
2 tours au plus et 20 min au plus (`recit.TOURS_RAPIDE`, `BUDGET_RAPIDE_S`, la meilleure version gardée) ; étape
« reparation » sautée (un défaut grave reste SIGNALÉ dans le bulletin, vidéo « à vérifier ») ; `reparation.relancer` ne
refait jamais une vidéo toute seule. Mettre `rapide` à false pour revenir à l'ancien fonctionnement. Tests : `tests/test_mode_rapide.py`.

## « MOTION 3D » pour l'Histoire : maquettes illustrées sur la vraie carte (13/12, l'auteur : « repasser sur ce style-là »)
Les plongées en vraie 3D (plongee.js) sont remplacées par des TABLEAUX en motion design (`robot/rendu/tableau.js`,
`creerTableau`) : la carte satellite autour du VRAI lieu (NASA Blue Marble) est couchée en perspective (vue de 3/4, horizon
dans la brume, carte dessinée par bandes en Canvas 2D) et des figurines illustrées en relief (Fluent Emoji 3D, MIT : 🏇 🏰 🏯
⛺ 🤴 👑 🔥 💥 ⛵ 🐪…) jouent l'action de la phrase, avec ombre au sol, galop qui sautille, fanions de la couleur de chaque
armée, poussière, volées de flèches, feu et fumée, éclats au choc. Une recette par plan (accroche, chevauchée, invasion,
siège, bataille, soumission, rassemblement, couronnement, mort, chute, partage, fondation, apogée, traversée, flotte,
enfance, commerce, révolte, épidémie, traité) ; même choix de plan, mêmes acteurs, même composition, même variante que
`plans_histoire.py` (rien n'a changé côté « quoi montrer »). Plan d'ensemble FIXE (A10) : la caméra glisse de côté, jamais
de zoom ; nord vers l'horizon, est à droite (C4). Étiquettes jaune (chef) / rouge (cible), carton du lieu, flash d'entrée.
Sans carte graphique : 20 images fixes (une par plan) en 8 s, démarrage compris. Réglage `video.histoire_rendu` : « motion » (défaut) ou « 3d »
(`plans_histoire.rendu_histoire` → `sc.rendu`, `TYPES.plongee` de moteur.js). Emojis préchargés (`EMOJIS_TABLEAU`).
⚠️ Les Fluent Emoji regardent vers la GAUCHE : une figurine qui va vers l'est est retournée (`flip`). Tests : `TestMotion3D`.

## Bibliothèques de dessins libres copiées EN ENTIER (13/12, l'auteur : « télécharge entièrement et complètement toutes ces bibliothèques »)
`outils/bibliotheques_dessins.py` + workflow « Bibliothèques de dessins libres » (`dessins.yml`, à la main et chaque mois) :
game-icons (CC BY 3.0), Fluent Emoji complet (MIT), Noto Emoji (Apache), Twemoji (CC BY 4.0), OpenMoji (CC BY-SA 4.0),
milsymbol (MIT), personnages DiceBear CC0 (Open Peeps…), flag-icons (MIT), Maki / Temaki (CC0), packs Kenney copiés sur
OpenGameArt (CC0 ; kenney.nl jamais aspiré : page « noai »), polices d'histoire (OFL : Cinzel, IM Fell, EB Garamond,
Uncial Antiqua, MedievalSharp, Pirata One…), TOUS les jeux d'icônes d'Iconify à licence commerciale (licence de chaque jeu
dans `_licences.json` ; NC, GPL, inconnues écartées), emojis ANIMÉS de Google en Lottie (CC BY 4.0). Un zip par
bibliothèque dans la Release « dessins » + `catalogue.json` (licence, crédit à écrire, sources, taille). Exclus : unDraw,
LottieFiles, SVG Repo, meubles WappenWiki d'Armoria (NC), Openclipart (serveur muet). Crédit dans la description TikTok
pour toute bibliothèque CC BY utilisée. Recherche complète (outils, licences, exclus) : rapport « Motion design des cartes
historiques » (session du 13/12).

## Recherche « Motion 3D » intégrée (13/12, l'auteur : « intègre tout ça »)
- **Dessins historiques** game-icons.net (CC BY 3.0, `robot/rendu/dessins/` : 36 silhouettes choisies, auteurs dans
  `LICENCE.md`) : catapulte, trébuchet, baliste, tour de siège, bélier, galère / drakkar / caravelle (selon l'année),
  château de pierre, pagode, rempart, trône, couronne impériale, cercueil, parchemin, étendards… « Moulinette de style »
  (`tableau.piece`) : chaque silhouette devient une pièce de maquette (couleur de la palette `TEINTES`, épaisseur, contour,
  reflet), faite une fois ; dessin absent = l'emoji reste. Boulets en arc (`pierres`). Crédit « Dessins : game-icons.net
  (CC BY 3.0) » posé sur chaque scène (`credit`) → description TikTok (`principal.credits_donnees`).
- **Morphing des empires** : flubber (MIT, `vendor/flubber.min.js`) : d'une étape à la suivante, la plus grande partie du
  territoire se transforme en 0,9 s (`moteur.morphe`, `grandAnneau`) au lieu d'un fondu ; `sc.morphe = false` pour couper.
- **Blocs d'unités** : milsymbol (MIT, `vendor/milsymbol.js`) : symbole OTAN de cavalerie à la couleur de l'armée au départ
  de chaque flèche de conquête (`f._bloc`).
- **Police Cinzel** (OFL, `polices/Cinzel.ttf`) pour le nom du lieu des maquettes ; **étalonnage chaud + grain** fabriqués
  dans tableau.js (aucune licence) ; mer et zones dessinées SOUS les figurines (`R.sol`).
- **Zones sûres de TikTok** : la plus stricte des guides (173 px à droite) pour le contrôle `chevauchements` (à l'essai) et
  les étiquettes des maquettes. Tests : `TestRechercheMotion3D`.
- Pas encore branchés (rapport) : OpenHistoricalMap, ORBIS, emojis animés de Google (lecteur Lottie image par image à
  mesurer), trajets de campagnes reconstruits avec les batailles Wikidata.

## 1re vidéo des Mongols en Motion 3D (13/12, 75 s, 100/100, 53 min) : défauts vus et corrigés pour toutes les vidéos d'histoire
Bons : maquettes sur la vraie carte (campement, cercueil, trône, Pékin, chameaux), noms sur le chef. Défauts → règles :
1) frise du bas et « EURASIE · 1162 – 1227 » alors que le récit allait jusqu'en 1370 (seules les années des CARTES comptaient)
→ `plans_histoire.frise_et_periode` : de la 1re à la dernière année RACONTÉE, un repère par nouvelle année ; 2) « MORT DE
GENGIS KHAN » restée affichée en 1241 et 1260 → une étiquette de carte ne suit que le morceau de SA phrase (`mettre_en_scene`)
et s'efface à la fin de sa phrase (`e.z` de `realisateur.pour_rendu`, `d._z` dans moteur.js) ; 3) voile rouge plein écran quand
la carte reprend zoomée sur le lieu (ou plonge vers la maquette) → plus la caméra est près, plus l'aplat du territoire
s'efface (`aplat` de moteur.js, frontière gardée) ; 4) « Berger de la steppe a bâti… » → `chronologie.article_manquant` /
`ajouter_article` (étape texte, Lexique : nom commun en tête sans déterminant → Un / Une / Des ; jamais un nom propre, un
mois, une préposition, ni « Enfant banni, il… ») + règle grave `accroche_sans_article` ; 5) « 1219 » sur la maquette du bébé
AVANT « En 1162, Temüjin naît » → une année prise de la carte (pas dite) ne dépasse jamais la prochaine année dite
(`annees_des_phrases`). Tests : `TestDefautsMongols1312`.

## Figurines d'ÉPOQUE dans les maquettes de l'Histoire (14/12, l'auteur : « des bâtiments modernes en 1260 », « des personnages normaux au lieu de cavaliers mongols »)
Les emojis modernes des maquettes « Motion 3D » (garde à bonnet de poil, tente de camping, maison rose, pagode japonaise,
prince et bébé de dessin animé, moutons, microbe, drapeau blanc, poignée de main…) sont remplacés par des figurines DESSINÉES
par le code (`robot/rendu/kit.js`, aucune licence) dans le style de la CULTURE et de l'ÉPOQUE : `figure(culture, nom, v, an,
couleur)` → cavalier, fantassin, personne, insurgé, agenouillé, chef, chef à cheval, enfant, bébé, cheval, tente, grande tente,
maison, ville, rempart, ruine, étendard, bateau, trône, insigne, catafalque, brasero, coffre, ballot, échafaudage, table, malade,
décor (touffe, arbre, sapin, rocher, roseau, dune, montagne). 10 cultures (`CULTURES`) : steppe (yourtes, archers à cheval à
bonnet de fourrure sur poneys, étendards tug à queues de cheval, sacre sur le feutre blanc avec les 9 étendards blancs), chine
(rempart de briques grises, porte à pavillon et toits courbes, casques à houppe, guandao, jonques), islam (maisons de terre,
coupoles turquoise et minarets, turbans, cimeterres, pavillons ronds), europe_medievale (château, colombages, chevaliers à
lance et caparaçon, pavillons rayés), viking (longues maisons au toit de gazon, casques sans cornes, drakkars), antique
(temple, domus, légionnaires à scutum, aigle, galères, laurier), europe_moderne (palais, maisons de pierre, tricorne avant 1790
puis shako, fusils, galions, canons), amerique (pyramide à degrés, plumes, macuahuitl, porteurs : ni chevaux ni chameaux avant
1520), sahel (mosquée de terre à pieux, cases rondes), moderne (après 1870 : soldats à pied, casques, immeubles, vapeurs).
Deux cultures par plongée (`plans_histoire`) : `culture` = le PEUPLE du récit (`peuple_du_sujet` d'après le titre du sujet,
gardé dans `script["_peuple"]`) pour l'armée, le chef, le camp ; `culture_lieu` = le LIEU à l'année dite (`culture_du_lieu` :
Mongolie, steppes, Chine, Perse, al-Andalus qui recule, Balkans ottomans, Anatolie byzantine, Rus', Amériques, Sahel…) pour la
ville, les habitants et l'adversaire ; après 1870 tout est moderne (B9). Pékin assiégé par les Mongols = cavaliers mongols
devant un rempart chinois. Couronne flottante seulement pour les cultures qui en ont (Europe, Rome : laurier, Chine : sceau,
steppe : tug d'or). Emojis gardés : 🐫 / 🐪, 🔥, 💥, ✨, 🚢. Tests : `TestFiguresDEpoque`, `TestFiguresDEpoqueDessinees`
(`tests/test_plans_histoire.py`). **Toute nouvelle maquette utilise `K(culture, nom)` de tableau.js, jamais un emoji d'objet
ou de personne.**

## L'Histoire en CARTE + MOTION DESIGN, plus aucune reconstitution (14/12, l'auteur : « uniquement du motion design, sans aucune reconstitution 3D »)
Pourquoi : les 5 défauts de la vidéo des Mongols du 14/12 venaient TOUS des maquettes (le robot devait deviner pour chaque
phrase une scène, un lieu, deux peuples, une époque, des bâtiments : chaque devinette pouvait être fausse). Réglage
`video.histoire_rendu` = **"planches"** (défaut ; « motion » = maquettes, « 3d » = plongées, gardés au choix, code intact).
- `plans_histoire.poser_planches` (appelé par `mettre_en_scene`) : la CARTE de l'époque reste à l'écran toute la vidéo (l'empire
  grandit, les années défilent, flèches, compteur) ; sur une phrase sur deux AU PLUS, une scène « calque » (type NON-base :
  la carte continue derrière) pose UNE planche de motion design par-dessus, avec un voile sombre au centre seulement
  (`voileCalque` d'explication.js, `TYPES.calque` de moteur.js). Jamais sur l'accroche ni la question, jamais deux phrases de
  suite, jamais sur la phrase dont le chiffre est déjà au compteur de la carte ; les plus importantes d'abord (personne,
  chiffre, plans d'action). Rejouable (choix de l'auteur) : anciennes planches et plongées retirées.
- `planche_de` : tout vient de LA PHRASE, rien à deviner : **chiffres** (« quatre royaumes » → « 4 ROYAUMES », le chiffre seul,
  `nombre_dit`, jamais une année ni le compteur), **personne** (couronnement, mort, enfance, fondation : nom, ce qu'il fait
  `_apres`, année, 👑 / 🕯️ ; médaillon doré gravé de ses INITIALES (Cinzel), ou le VRAI portrait d'époque de `portraits.py`,
  qui quitte alors le coin de la carte ; jamais une silhouette moderne), **lieu** (bataille ⚔️, siège 🏰, chevauchée 🐎,
  soumission 🛡️, révolte 🔥, flotte ⛵… : la cible, l'année, l'action). Rien de sûr = PAS de planche (la carte suffit :
  plus jamais de mots en vrac) ; une planche qui ne montre rien de la phrase (`explication.montre`) = pas de planche.
- **Sujet de la phrase** (`sujet`, `sans_debut`) : un nom propre en tête (après « En 1206, lors d'un qurultay, »), « son général
  Djebé », « le jeune Gengis Khan », « il / le terrible conquérant » = la personne d'avant ; jamais une ville (« ses cavaliers
  rasent Samarcande » puis « le conquérant meurt » faisait mourir Samarcande).
- **Choix du plan** (`PRIORITAIRES`, pour tous les rendus) : « écrase / vainc / anéantit » = bataille (« rivaux » ne veut
  plus dire partage), « galopent / foncent / fond sur » = chevauchée, « chasse les Mongols » = révolte, « un enfant » =
  enfance, avant les mots plus vagues.
- Défaut n° 1 du 14/12 (superficie « 14,4 millions ») : FAUX défaut, l'image avait été prise pendant que le compteur montait
  vers 23,5 millions.
Tests : `TestCartePlanches` (`tests/test_plans_histoire.py`, vrai texte du 14/12) ; les tests des maquettes demandent
`histoire_rendu = "motion"` (`_MAQUETTES`).
- **2e vidéo des Mongols en carte + planches (14/12) : seulement 2 planches** → reconnus pour toutes les vidéos d'histoire
  (`PRIORITAIRES`) : naissance (« naît », « voit le jour ») = enfance ; « envahit », « campagne contre », « lance la
  campagne » = invasion (« caravanes » n'en fait plus du commerce) ; « capture Zhongdu », « prend Pékin » = siège ; sujet
  avec apposition (« Ögedei, son troisième fils, devient… ») ; « le qurultay proclame Temüjin grand khan » → rôle « grand
  khan… » (jamais le nom redit). Test : `TestCartePlanchesR2`.

## IA épuisées : la création s'arrête au lieu d'attendre des heures (14/12, vidéo des Mongols bloquée 1 h 45 à « Écriture du texte »)
Avant : sans IA (limites du jour), `principal.avec_ia` attendait 90 min, puis l'étape recommençait 3 fois et la création
4 fois (jusqu'à la fin des 350 min de la tâche). Maintenant : 15 min d'attente au plus (`ATTENTE_IA_MIN` : une limite à la
minute passe en quelques minutes), puis `IAEpuisees` → ni nouvel essai de l'étape ni reprise ; barre d'avancement et
journal : « IA gratuites épuisées pour aujourd'hui… à relancer demain » ; la tâche finit SANS échec (`IA_EPUISEES`) pour que
la garde ne la relance pas (une refaite garde l'ancienne vidéo). Tests : `TestIAEpuisees` (`tests/test_mode_rapide.py`).


## Vidéo « De la cité à l'Empire romain » (15/12, 62 s, 80/100, 2 h 23) : défauts vus et corrigés pour toutes les vidéos
Bons : carte de l'époque, voies romaines, portraits de César et Trajan, texte relu par Wikidata. Défauts → règles :
1) **3 phrases datées RETIRÉES pour une voix jugée mauvaise à tort** (« En 31 av. J.-C., … Actium », « En 27 av. J.-C., …
Auguste », « 100 av. J.-C. ») : Whisper écrit « 367 avant J.-C. » ou « -367 », ce qui ne ressemblait ni au texte écrit ni au
texte dit → « le nouveau maître instaure le principat » sans dire qui, 60 min de prises de voix pour rien. `voix.compris`
(partout où la voix est jugée) convertit aussi ce qu'a écrit Whisper comme la voix (`nombres.dire_les_nombres`) avant de
comparer ; et dans les niches, une phrase qui porte une date ou un nom propre n'est JAMAIS retirée pour la voix
(`controle.porte_le_recit`) ; 2) **accroche « DE LA CITÉ À »** : « rome » relu en minuscules pris pour une faute par
LanguageTool → une correction qui ne change que la majuscule n'est pas une faute ; accroche de secours = le titre entier ou
coupé au mot sans petit mot qui pend (`regles.accroche_de_secours`) ; 3) **« la mort de Marc Aurèle » retirée comme « hors
sujet »** (absent des 12 000 premiers signes de la page Wikipédia) → dans les niches, un nom absent ne suffit plus, il faut
que presque aucun mot ne parle du sujet ; le dossier entier compte comme référence ; 4) **noms de la carte** : « Kingdom of
Numidia » → « Jugurtha », « Greek City-States » → « Polis » → une traduction doit garder la NATURE du territoire
(`noms_fr.meme_nature` : royaume, empire, cités, république…) ; 5) **une seule planche** pour 14 phrases : « En 44 av. J.-C., »
et « Au IIe siècle, » cachaient le sujet (`DEBUT_PHRASE`) ; nouveaux plans reconnus (titre d'Auguste, se proclame dictateur =
couronnement ; assassiné / la mort de = mort ; instaure = fondation ; étend l'Empire jusqu'au = apogée ; tomber en = chute),
lieu de la bataille après « à » (Actium, pas Marc Antoine), « un million de résidents », rôle sans mot qui pend
(`sans_mot_qui_pend`) ; 6) **noms sous les boutons de TikTok** (« PARTHES, RIVAUX », « bataille d'Actium », portrait de César) :
bornes de `placer` corrigées pour la carte agrandie de 16 %, portrait décalé ; 7) **redessin de 62 s sur UNE machine
(26 min)** : morceaux voisins réunis en plages de 12 s au plus (`morceaux.PLAGE_MAX_S`) → répartis sur plusieurs machines ;
8) catégorie « actualite » → le format de la niche. Tests : `tests/test_rome.py`.

## Moins d'erreurs pour tout le système (15/12, propositions A à H acceptées par l'auteur : « tout faire à part I et J »)
Constat sur les vidéos des Mongols et de Rome : des contrôles qui se trompent RETIRAIENT de bonnes phrases (Actium, Auguste,
Marc Aurèle) ; la vidéo devenait pire que sans contrôle. Pour TOUTES les vidéos :
- **A. Phrases du récit protégées** (`robot/protection.py`, `protegee`) : niches = date, chiffre ou nom propre
  (`controle.porte_le_recit`) ; actualité = fait essentiel (`coherence.phrase_essentielle`).
- **B. Deux preuves pour retirer** (`protection.peut_retirer` / `retirer`) : TOUT retrait pour une faute passe par là (règles
  hors sujet, répétition, redite, remplissage, phrase coupée, mot inconnu, citation anglaise ; cohérence ; texte propre ;
  vérification des faits `ecrire.verifier` ; réparation du rédacteur en chef). Phrase protégée = une grande IA confirme avec
  les sources (`confirmer`, `CONSIGNE`), sinon elle est GARDÉE et signalée (`script["_protections"]` → fiche `protections`,
  site « 🛡️ Phrase gardée »). Redite : 2e preuve sans IA si toutes ses dates / chiffres / noms sont dits ailleurs
  (`n_apporte_rien`). Toujours permis : vie privée, phrase absurde, markdown, bout de phrase, « imagine-toi » (`TOUJOURS`).
  Un problème refusé par la 2e preuve devient un simple avis (`protection.filtrer`, fin de `regles.verifier`) : il ne bloque
  plus. Recoller deux morceaux (`fragment`, attributions) n'est pas un retrait. **Tout nouveau retrait de phrase passe par
  `protection.retirer` ou `peut_retirer`.**
- **C. Indice donné à Whisper** (`voix.vocabulaire` → `mots_entendus(chemin, attendu)`, champ `prompt` de Groq,
  `initial_prompt` local) : seulement les noms propres et les dates TELS QU'ÉCRITS (« 31 av. J.-C, Octave, Marc Antoine,
  Actium »), jamais la phrase entière (Whisper pourrait recopier le texte attendu même si la voix se trompe).
- **D. Créations après la remise à zéro des IA** (`credits.prochaine_remise` = prochain 9 h 05 à Paris, minuit du Pacifique pour
  Gemini) : limite du JOUR vue à la vérification (`limite_du_jour`) ou IA épuisées en cours de fabrication
  (`principal.remettre_apres_remise`, création et refaire) = remise dans garde.json « en_attente » avec `pas_avant` ;
  `relancer_attente` n'en lance aucune avant l'heure (`credits.pret`) ; 2 reprises au plus (`REPRISES_IA_MAX`, compte dans
  « origine » : « ia_epuisees N »). Créneau automatique de création 07:15 → 09:15.
- **E. Squelette des événements marquants** (`robot/squelette.py`) : Wikidata P793 (sur GitHub), batailles datées que les sources
  nomment, phrases datées de Wikipédia (une par époque, les plus fortes, français d'abord ; « 100 BC » lu -100, jamais coupé
  après « av. ») → donné à l'IA qui écrit (`recit._entree`, `script["_squelette"]`) ; `squelette.trous` (saut de plus de 40 ans
  et 12 % de la période qui passe par-dessus un événement non dit) → remarque NON bloquante « trou_chronologique » pour la
  réécriture (`chronologie.problemes`).
- **F. Page Wikipédia entière** : `sources.article_wikipedia` garde 60 000 signes (anglais 30 000) ; `ecrire.extrait` réduit un long
  article section par section (chaque « == Section == » garde son début) dans `_articles_texte` (écriture, récit 30 000 signes,
  dossier, ajouts de faits) ; `hors_sujet` et les dates voient la page entière.
- **G. Banc d'essai** `tests/test_banc_histoire.py` : les vrais textes de Rome (version complète, articles dans
  `tests/donnees/rejeu_rome`) et des Mongols (13/12) passent par tous les nettoyages et toutes les règles sans IA : aucune date
  ni aucun nom du récit perdu. **Toute modification doit garder ce banc au vert.**
- **H. Fausses alertes** (`docs/donnees/fausses_alertes.json`) : bouton « ✋ Fausse alerte » sur chaque problème du bulletin
  (ordre `fausse_alerte`, code du contrôle gardé dans la ligne `code`) + fausses alertes trouvées par la 2e preuve (fiche
  `fausses_alertes`, rassemblées chaque nuit par `sante.compter_fausses_alertes`) ; 3 en 30 jours = contrôle en simple avis
  (`protection.desactive`, `en_avis` → onglet Santé « ✋ Contrôles passés en simple avis », bouton « 🔁 Remettre » = ordre
  `controle_remettre`). Jamais pour les retraits légaux (`TOUJOURS`).
Tests : `tests/test_banc_histoire.py`.

## Vidéo de Rome du 16/12 (90 s, 49/100, « à vérifier », 2 h 34) : défauts vus et règles pour toutes les vidéos d'histoire
La 1re fabrication du 15/12 s'était arrêtée à l'écriture (IA saturées UN MOMENT, présentées à tort comme « épuisées pour
aujourd'hui ») ; reprise toute seule le 16/12 (proposition D). Défauts de la vidéo → règles :
1. **Années « -390 », « -32 », « En 14 »** écrites par l'IA : lues +390, ou pas lues → frise « 390 av. J.-C. – 390 », horloge
   « 264 » pendant Octave. `histoire.annees_dites` lit le signe moins et les années de moins de 100 après « en / dès / vers /
   l'an » ; `annees_negatives_en_clair` (écriture et étape texte) → « 390 av. J.-C. » ; consigne du récit ; règle grave
   `annee_negative`. Horloge « 390 / av. J.-C. » sur deux étages (moteur.js `.pile`, plus jamais sur 3 lignes).
2. **Frise et horloge contrôlées** (`regles.frise_et_horloge`) : `frise_fausse` (bornes ≠ 1re et dernière année racontées),
   `annee_affichee` (l'horloge d'une phrase datée doit montrer son année) ; `plans_histoire._corriger_chrono(phrases=)`
   remplace un défilement qui passe sur une année dite sans la montrer.
3. **« se ressaisissent » jugé « sans verbe »** (absent de Lexique : cause des 49/100) → `chronologie.a_un_verbe` accepte un
   pronom (se, nous…) + une terminaison de verbe, ou une forme voisine connue.
4. **Famille « incendie »** pour une vidéo d'histoire (« flammes », « brûle ») → `familles.NICHES_FAMILLES` : une niche garde
   sa famille.
5. **Accroche sur la carte de -264** (au lieu de l'apogée) → `remplir_vides` choisit l'empire le plus GRAND en km²
   (`frontieres.aire_km2`, `histoire._aire_du_sujet`).
6. **IA** : Groq refusait le récit trop long (413) → `ia.texte_trop_long` raccourcit les sources et réessaie ; réponse coupée
   (`IncompleteRead`) réessayée ; une question a une limite de temps (`DELAI_QUESTION` 10 min, `ia.ECHEANCE` pour tout le récit) ;
   « épuisées pour aujourd'hui » seulement si chaque IA a vraiment montré sa limite DU JOUR (`ia.JOUR_VU`,
   `epuisees_pour_la_journee`), sinon nouvel essai dans 1 h (`credits.dans_minutes`, `principal.message_ia`).
   Wikipédia et Wikidata : 5 et 4 essais sur 429 / 503 (`sources.article_wikipedia`, `wikidata.lire_api`) ; page anglaise 60 000 signes.
7. **Trou de 264 à 32 av. J.-C.** (guerres puniques, César jamais dits) → squelette nourri par la chronologie du DOSSIER
   (`squelette.depuis_dossier`, événements majeurs, rangés par `importance`) ; sauter un événement majeur = `trou_majeur`,
   envoyé à la réécriture (`CH.POUR_LA_REECRITURE`, `script["_avis_texte"]`).
8. **« 2 millions d'esclaves » dans tout l'empire** (source : « un à deux millions » en Italie) → `chronologie.fourchettes`
   (`fourchette_reduite`, pour la réécriture) ; consignes d'écriture et de relecture : portée et fourchette exactes.
9. **Étiquettes sans accents** (« L'APOGEE ») → `phonetique.avec_accents` dans `histoire._court`.
10. **Planches « 🗺️ Trajan », « 🧱 Hadrien »** (personnes prises pour des lieux, « Hadrien » pris pour un peuple en « -ien »)
   → `plans_histoire.est_personne`, GROUPE seulement au pluriel ; deux personnes sans lieu = « Octave contre Marc Antoine ».
11. **Portrait de Marc Antoine resté sous Octave** → un portrait ne reste que pendant SA phrase (`phrase`, `z`).
12. **Étiquettes l'une sur l'autre** (« Rome » / « TRAJAN », « FORTIFICATIONS » / « HADRIEN ») → `placer` (moteur.js) évite
   le portrait et le compteur ; **« Rome » écrit deux fois** (ville + territoire) → `histoire.sans_doublon_de_nom`.
13. **« LA FONDATION DE L'EMPIRE » pendant les guerres civiles** → `histoire.phrase_de_l_etiquette` (phrase de la carte qui
   partage le plus de mots, sinon rien) ; **carte de -27 pendant « en -32 »** → `histoire.pas_d_avenir` (une carte ne montre
   jamais un état plus tardif que l'année dite : les phrases d'avant ont leur carte).
Tests : `tests/test_rome_r2.py`.

## Les 5 vidéos du 16-17/12 analysées une à une (Rome, Lune, Yellowstone, Chute de Rome, Alexandre) : règles pour toutes les vidéos
Défauts vus image par image et dans les textes → corrigés à la source, tests `tests/test_videos_17_12.py` :
1. **Carte périmée** (Chute de Rome : la carte de 380 restée de 395 à 535, l'empire ne rétrécissait jamais ; carte de
   323 av. J.-C. dans un récit de 250 à 535) → `histoire.pas_de_passe` (après `pas_d_avenir`) : une phrase qui dit une année
   plus tardive que sa carte (plus de 4 ans, `ECART_PASSE`) a sa carte à cette année, territoires suivis (mêmes noms s'ils
   existent, sinon mots-clés du sujet : Wisigoths, Vandales…) ; carte hors de la période racontée (100 ans de marge) = année
   de la phrase datée la plus proche.
2. **Mauvaise personne** (Alexandre : « il succède à Philippe » faisait de PHILIPPE le chef, puis « il siège Tyr », « il meurt
   à Babylone » sur un médaillon Philippe ; Rome : « AUGUSTE — couronne Octave du titre suprême ») → `sans_debut` lit
   « En été 336 av. J.-C., », « Le 4 septembre 476, » ; couronnement sans sujet : seulement après un verbe qui DONNE (offre,
   confère…) ou « couronne / proclame / sacre X », jamais le prédécesseur (« succède à », « hérite ») ; « titre suprême d'Auguste ».
3. **Planches d'histoire** : une planche n'écrit que l'année DITE dans sa phrase (« 272 AV. » sur Carthage) ; légende qui
   commence par « de / du » retirée (« DE BRENNUS PILLENT ») ; année jamais coupée avant « J.-C. » (explication.js).
4. **« Et si » : minutages affichés** (« 2.46 », « 1.34 ») → `explication.caler` n'écrase plus le champ « quand » des listes
   `lignes` / `etapes` (`TEXTE_QUAND`, c'est un texte) ; le dessin n'écrit qu'un « quand » texte. **« 1 / 000 KM³ »** → motion.js
   garde « 1 000 » entier et réduit la police si besoin.
5. **Mots en vrac en très grand** (« SECONDE OCÉANIQUES », « MINUTES STATIONS », « ENVIRON MÈTRE », « RACCOURCIT SECONDES ») →
   `explication.CREUX_MOT` (temps, mesures, adverbes, « scientifiques ») jamais en grand ; `expression_forte` : deux mots qui se
   SUIVENT (« chambre magmatique ») ; deux mots de l'IA pris à deux endroits = un seul (`_cote_a_cote`) ; mots plus petits
   (marge pour le coup de zoom : plus de mots coupés au bord) ; le 1er élément d'une planche apparaît dans la 1re demi-seconde
   (`PREMIER_MAX`, plus d'écran vide 1,5 à 3 s).
6. **« 2 questions »** (Lune 49/100, Yellowstone 15/100) : la 1re phrase « Et si… ? » n'est plus comptée (`coherence`).
7. **Retouches sûres du texte des niches** (`robot/texte_niche.py`, étape texte) : tutoiement partout, citations exceptées
   (« Pensez-vous » → « Penses-tu », « Imaginez » → « Imagine », couverture et description comprises) ; attributions vagues
   retirées (« selon les scientifiques », « d'après les modèles de Newton ») ; « En 4 septembre 476 » → « Le 4 septembre 476 » ;
   description sans la fabrication (« Le tout en motion-design, en 70-85 secondes ») ; avis si plus de la moitié des phrases
   commencent par « En <année> ».
8. **Faits jamais vérifiés** (Lune, Alexandre, Chute : « vérification impossible » puis « récit juste ») → `recit.relire` :
   dernier essai avec tous les modèles ; sinon `verifie = False` (règle `texte_non_verifie`, « à vérifier ») ; la réécriture
   demandée a toujours 8 min à elle (`REECRITURE_S` ; Rome et Yellowstone : « réécriture impossible (temps écoulé) », texte noté
   4/10 gardé). Vérificateur : nouveaux types « invente » et « absurde » (graves).
9. **Consignes** : « Et si » 60-70 s, 12 à 14 phrases, 4 à 6 repères de temps au plus et seulement ceux des sources (Lune : échelle
   seconde → million d'années avec des conséquences inventées : « les jours pourraient durer vingt-quatre heures »), jamais
   « selon les scientifiques », tutoiement ; Histoire 13 à 15 phrases, pas plus de la moitié en « En <année>, », question en
   français correct, jamais de phrase imagée vide (« la ville pleure son sang »).
10. Couverture « Et si » : une planche qui DESSINE, jamais une planche de mots, sans le chapitre (`window.SANS_HABILLAGE`) ;
    contrôle final : « motion design : … » au lieu de « 3D : … » pour une planche.
Non corrigé (hors du code) : Alexandre dessiné sur UNE machine en 34 min (« machines GitHub libres : 0 », deux vidéos en même
temps) ; portraits introuvables (Wikipédia saturée) ; vidéos très lourdes (80 à 246 Mo).

## Vrais trajets des campagnes, ORBIS, OpenHistoricalMap, emojis animés, IA de fin 2026 (18/12, demande de l'auteur)
- **Trajets des campagnes** (`outils/campagnes.py` → `robot/donnees/campagnes.json`, Wikidata CC0 : 7 523 batailles, la guerre
  dont elles font partie P361 et leurs participants P710 ; années avant J.-C. corrigées : Wikidata compte l'an 0) :
  `histoire_donnees.campagne(phrase, annee, annee_fin, sujet, cadre)` — une phrase qui RACONTE une campagne (envahit, conquiert,
  franchit, déferle…) prend les batailles du groupe du SUJET (« guerres d'Alexandre le Grand », « Empire mongol »), sinon d'un
  nom de la phrase, entre l'année dite et la prochaine année dite (25 ans au plus), dans le cadre, rangées par date, 8 arrêts
  au plus ; moins de 2 batailles réelles ou moins de 60 km = rien. Dessin (moteur.js, `sc.campagne`) : ligne rouge qui avance
  de bataille en bataille, ⚔️ + année à chaque arrêt (jamais deux fois la même année), 🐎 (🪖 après 1870) au bout ; la caméra
  voyage jusqu'au trajet (`cadre_campagne`) ; jamais sur l'accroche ; aucune planche par-dessus (`poser_planches`, `trajets`) ;
  temps calé sur SA phrase (`realisateur.pour_rendu`). Données pauvres pour certains sujets (Mongols en Asie centrale) : rien.
- **ORBIS** (Stanford, CC BY 3.0, `outils/orbis.py` → `robot/donnees/orbis.json` : 623 lieux, 1 033 liaisons route / côte /
  haute mer / fleuve avec leur DURÉE en jours ; attention, dans ORBIS « x » = latitude) : `routes_maritimes` (lignes de
  navigation en pointillés bleus, `p: 3`, sous les voies d'Itiner-e, Rome de -300 à 600) ; `voyage(phrase)` : « de Brindes à
  Alexandrie » + un verbe de déplacement → chemin le plus RAPIDE (Dijkstra sur les jours, noms français → latins `LATIN`) →
  `sc.voyage` : ligne jaune, ⛵ sur l'eau, 🐎 sur la route, « ≈ 14 JOURS » à l'arrivée.
- **OpenHistoricalMap** (CC0, `robot/ohm.py`) : ville du passé introuvable dans GeoNames et Pleiades → API Overpass d'OHM,
  le lieu qui EXISTAIT à l'année dite d'abord (start_date / end_date) ; GitHub seulement (ou `OHM=1`), cache
  `~/.cache/buzz-ohm` (creer.yml) ; le site renvoie une page de protection Cloudflare à la session Claude (18/12) : réponse non
  JSON = on s'en passe (2 refus = coupé pour le passage), jamais de contournement.
- **Emojis animés** (Noto Emoji Animation de Google, Lottie, CC BY 4.0) : `robot/rendu/emoji_animes/` (88 emojis du code ; la
  collection entière, 882, est ajoutée sur GitHub par `outils/emojis_animes.sh` depuis la Release « dessins », dans creer.yml
  ET rendu.yml pour que toutes les machines dessinent pareil) ; lecteur lottie-web 5.12.2 (MIT, `vendor/lottie_canvas.min.js`) ;
  `emoji3d.prechargerAnimes`, `imageAnimee` (goToAndStop à l'image exacte de t : rendu en morceaux identique, vérifié),
  `animerEmojisDeLaPage` ; ordre : animé > Fluent 3D > police ; `sb.emojis_animes = false` pour couper. Crédit ajouté à la
  description seulement si un emoji animé est dans la vidéo (`principal.emojis_animes_dans`). `credits_donnees` lit aussi
  `credits` de chaque scène (les voies romaines n'étaient jamais créditées). Aperçu du site : `kit.js` ajouté à la copie.
- **IA gratuites de fin 2026** (recherche du 18/12, rapport « IA gratuites décembre 2026 ») : Groq a retiré Llama 3.x / 4,
  Kimi K2, Qwen3-32B → gpt-oss-120b, qwen3.8-27b (voit les images), minimax-m2.7 ; Gemini 2.5 déprécié → modèles 3.x / 4 gratuits
  (gemini-4-hydrogen en tête pour REGARDER la vidéo) ; Mistral n'a plus d'offre gratuite (402) → dernier de `ORDRE` ; Pixtral
  retiré ; grands modèles gratuits d'OpenRouter dans `GRANDS`. Le robot lit toujours la liste officielle de chaque fournisseur :
  un nom qui n'existe pas est sauté. Tests : `tests/test_campagnes_orbis.py`.

## OVHcloud et SambaNova, petits secours gratuits (18/12, l'auteur : « ajoute OVH et SambaNova »)
- **OVHcloud AI Endpoints** (`ia.FOURNISSEURS["ovh"]`, entreprise française, données « ni stockées ni partagées ») : appelé
  **SANS CLÉ** = gratuit (2 demandes par minute et par modèle, par adresse de machine). AVEC une clé, chaque mot est FACTURÉ
  (prix dans sa liste de modèles) : `ia.entetes` n'envoie JAMAIS de clé à OVH. Actif seulement sur les machines GitHub
  (`GITHUB_ACTIONS`, ou `OVH_IA=1`), jamais pendant les tests ; `OVH_IA=0` le coupe. Texte : gpt-oss-120b, Qwen3.5-397B-A17B
  (grand), DeepSeek V4.1 Flash, Qwen3.8-27B, Llama 3.3 70B, Mistral Small 3.2, Gemma 4 ; images : Qwen2.5-VL-72B, Qwen3-VL-30B.
  Le 18/12, la session Claude recevait « API rate limit exceeded » (429) à chaque appel (adresse partagée) : pas encore vu
  répondre ; sur GitHub, chaque machine a sa propre adresse.
- **SambaNova** (`SAMBANOVA_API_KEY`, secret facultatif, dans les 6 tâches qui appellent les IA) : gratuit tant qu'AUCUNE
  carte n'est liée au compte ; gpt-oss-120b et gemma-4-31B-it, 20 demandes par JOUR et par modèle (limite du jour comptée
  par modèle). Conditions d'usage commercial non lues dans le détail.
- Les deux sont des **petits secours** (`ia.secours_seulement`) : ni comptés ni essayés par `credits.verifier` (elle passe
  toutes les 15 min et viderait SambaNova), ni comptés comme « IA encore libres » par `epuisees_pour_la_journee`. Placés
  avant Mistral dans `ORDRE`, OVH dans `VISION_ORDRE`, leurs gpt-oss-120b / Qwen3.5-397B dans `GRANDS`. `PETIT_TEXTE` ne prend
  plus « -A17B » (paramètres actifs) pour la taille d'un modèle. Tests : `tests/test_ovh_sambanova.py`.

## Vidéo des Mongols du 15/12 (95 s, 40/100) analysée le 18/12 : règles pour toutes les vidéos d'histoire
Déjà réglés par le code d'aujourd'hui : hashtag mal écrit (#gengkiskhan), planche « 4 KHANATS » qui arrivait après 4,6 s de
carte sombre (`PREMIER_MAX`). Rejouée avec le code du 18/12, il restait :
1. **Carte vide** (phrases 1-2, 1203 : Cliopatria n'a aucun État mongol) → `histoire.region_dite` / `REGIONS` : une carte encore
   vide après `remplir_vides` allume la RÉGION du peuple ou du pays NOMMÉ dans sa phrase (pays d'aujourd'hui de Natural Earth,
   `sc["pays"]`, voile léger, « STEPPES MONGOLES ») ; rien de nommé = rien d'allumé ; `_vide` et `tout_montre.non_montrees`
   comptent `pays`.
2. **« ⚔️ Temüjin » écrit comme un LIEU** → sans lieu dit, une planche dont le titre est le SUJET de la phrase (un nom qui n'est
   ni un lieu ni un peuple, `_chef_seul`) devient la planche de cette PERSONNE.
3. **Légende « bat ses anciens alliés parmi »** → `sans_mot_qui_pend` sur la légende des planches de lieu.
4. **🏰 (château de conte) sur Pékin** → `emoji_du_plan` : siège = ⚔️, ou 🔥 si pillage / incendie / rasé est dit.
5. **👑 sur Ögedei** → couronne seulement pour les peuples qui en portaient (`SANS_COURONNE` : steppe, islam, amérique, sahel,
   viking ; peuple d'après `script["_peuple"]` ou le titre du sujet).
6. **« 4 KHANATS » deux fois** → jamais deux planches identiques (`_signature_planche`).
7. **Portrait de Hülegü sur « les Mongols rasent Bagdad »** → un portrait seulement si sa personne est NOMMÉE dans la phrase
   (`histoire.nomme_dans`, aussi dans `portraits.chercher`).
Tests : `tests/test_mongols_15_12.py` (vraies données dans `tests/donnees/rejeu_mongols_15_12`).
Descriptif complet du projet pour une autre IA (demande de l'auteur du 18/12) : donné à l'auteur, hors du dépôt.

## STUDIO DOCUMENTAIRE (18/12, prompt de ChatGPT, l'auteur : « fais exactement tout ce que ChatGPT t'a dit, ignore mes anciennes règles »)
Le prompt passe AVANT les anciennes décisions de style quand elles se contredisent (gros plans, montage rapide, scènes sur la
carte…). Contraintes gardées : 100 % gratuit, licences commerciales, sans carte graphique, rien d'inventé, aucune source à
l'écran, étiquette IA, jamais de publication automatique pendant les essais, chaque défaut = une règle + un test.
- **P1 Réalisateur cinématographique** (`robot/cinema.py` + `robot/rendu/cinema.js`, appelé à la fin de
  `plans_histoire.mettre_en_scene` dans tous les modes, `_cinema`) : chaque carte reçoit une INTENTION tirée de ses phrases
  (`intention_de` : découverte, tension, conquête, affrontement, trahison, transformation, apogée, déclin, destruction,
  révélation ; repli d'après le plan `PAR_PLAN`), une COMPOSITION (`COMPOSITIONS` : plan général, gros plan, vue aérienne,
  zoom, travelling, rotation, changement d'échelle, mise au point, parallaxe, morph, typographie, montage rapide, pause)
  jamais reprise des 2 cartes d'avant (`MEMOIRE`), et une TRANSITION d'entrée (volet, iris, zoom, rideau, fondu, flash)
  jamais la même que la précédente. Moteur : `mouvementCamera(sc, t)` (vitesse FIXE : t / 6 s, jamais la durée de la scène ;
  effacé pendant `plonge_fin`), rotation dans la transformation de la couche, `transitionEntree`, flash et voile dramatique
  (`finitionCinema`). `anim["cinema"]` = compositions + `variete` (part des plans différents du précédent).
- **P2 Scènes historiques SYMBOLIQUES sur la carte** (`cinema.evenement` → `sc["evenement"]`, calé sur SA phrase par
  `realisateur.pour_rendu`, dessiné par `dessinerEvenement`) : bataille (deux blocs aux couleurs des camps, symbole de
  cavalerie, choc + poussière ; vainqueur mis en valeur SEULEMENT si la phrase le dit ; un lieu n'est jamais un camp :
  « Empire perse du Khwarezm » → KHWAREZM), siège (anneau pointillé qui se resserre, la ville tombe si « prend / pille /
  rase » ; un PEUPLE n'est jamais une ville), conquête (la ville prise passe à la couleur du conquérant), couronnement
  (typographie monumentale Cinzel : « il prend le titre de Gengis Khan » → GENGIS KHAN, « TEMÜJIN DEVIENT »), chute (le
  territoire se fissure). Rien sans lieu connu (sauf le couronnement) ; jamais sur une phrase qui a déjà sa planche de
  motion design. Tests : `tests/test_cinema.py` (vrai texte des Mongols du 15/12, chaque composition dessinée par node,
  même instant = même image).
- **P3 Œuvres d'art anciennes** (`robot/illustrations.py`, appelé par `cinema.appliquer`) : pour chaque scène historique
  (3 au plus), un tableau / une gravure / une miniature de Wikimedia Commons, gardé seulement si : domaine public ou CC0,
  vraie ŒUVRE (`OEUVRE`, jamais une photo `PHOTO`), son titre ou sa description nomme un nom DIT dans la phrase (`squelette` :
  « Bagdad » ↔ « Baghdad », « Mongols » ↔ « Mongol »), date de création connue (`annee_oeuvre`). Rangé dans
  `script["_illustrations"]` (une seule recherche), posé en `sc["tableau"]` → cadre doré qui flotte à gauche, lent zoom
  (Ken Burns), « Vision d'artiste · 1850 » (jamais présenté comme une image de l'époque) ; auteur, date et licence dans la
  description TikTok (`principal.credits_donnees`). Réseau seulement sur GitHub (ou `ILLUSTRATIONS=1`).
- **P4 Direction artistique par niche** : les « Et si… ? » ont la palette « science » (`explication.js` `PALETTES` : bleu
  nuit, cyan, papier millimétré de laboratoire, orbites qui tournent ; `sc.palette`, posé par `explication.realiser` pour le
  format et_si) ; l'Histoire garde l'or, le parchemin et Cinzel.
- **P5 Accroches** (`recit.py`) : l'écrivain donne 3 autres accroches (contraste, chiffre, mystère : `accroches_possibles`,
  mêmes règles que l'accroche) ; le lecteur choisit la meilleure (`accroche_choisie` → `changer_accroche`) et dit si la
  PROMESSE de la phrase 1 est tenue (sinon remarque pour la réécriture) ; consigne : boucles de curiosité (une phrase
  affirmative ouvre une attente, la suivante y répond, jamais de « ? » au milieu).
- **P6 Voix qui suit l'intention** (`cinema.debit` dans `voix._debit`, `VOIX_DEBIT=0` pour couper) : accroche et action plus
  vives (×0,93 à 0,96 du réglage vitesse), révélation / déclin / trahison plus posés (×1,04-1,05) ; respiration dramatique
  après une révélation, une destruction, une trahison (`cinema.silence_apres` dans `sons.caler_pauses`, +0,2 à 0,35 s).
- **P7 Son des grands moments** (`realisateur.sons_histoire`) : chaque scène historique a ses sons (bataille : tambours +
  choc ; siège : tambours + impact si la ville tombe ; conquête : galop ; couronnement : impact + foule ; chute : impact +
  vent) et chaque entrée « flash » un impact grave (`sons/reconstitution/impact.mp3`, FABRIQUÉ par le robot, sans licence).
- **P8 Vitesse** : le vérificateur et le lecteur du récit lisent EN MÊME TEMPS (`recit._ameliorer`, deux fils) ; l'accroche
  choisie est posée après les deux.
- **P9 Fiche des faits** : déjà faite par le squelette (`squelette.py` : événements datés de Wikidata, du dossier, des
  sources), le dossier du sujet et la vérification des dates par Wikidata (`recit._dates`).
- **P10 Grille par niche** (`equipe.GRILLE_NICHES`, `consigne_video(format)`) : le juge de la vidéo finie répond aussi à
  des questions propres à la niche (Histoire : année visible et juste, carte lisible, plans variés, œuvre datée ; Et si :
  conséquences prudentes, animations qui expliquent).
- **P11 Faisabilité des sujets** (`niches.faisabilite`, 0 à 100 : batailles datées de la période, territoires suivis, pages
  sources, durée de la période) : `niches.prochains` prend les sujets les mieux documentés d'abord.
Tests : `tests/test_cinema.py` (`TestStudioSuite`).
- **P7 Musique qui évolue** (`sons.plan_musical`, `musiques_du_recit`, `_filtres_musique`, branché dans `montage.monter_anime`,
  réglage de script `musique_chapitres` vrai) : histoire et « Et si » ont une ambiance par grand chapitre (« temps » du récit),
  choisie d'après l'intention dominante de ses phrases (`HUMEUR_INTENTION` : affrontement / conquête / destruction / apogée =
  épique, tension / trahison = tension, déclin / révélation = émotion, sinon l'humeur de la vidéo), 14 s au moins par morceau,
  3 ambiances au plus, jamais deux fois la même de suite, fondus enchaînés de 1,5 s, même ambiance = même morceau ; les choix
  sont gardés (`script["_musiques"]`) : une correction ne change pas la musique. Toujours sous la voix (sidechain).
- **P9 Fiche des faits** (`robot/fiche.py`, étape texte des niches → `script["_fiche"]`) : par phrase, années, chiffres et
  personnes, et ce qui se retrouve dans les sources (pages Wikipédia, dossier, squelette ; « 6 000 » = « 6,000 » = « 6000 »).
  Une année ou un chiffre introuvable = remarque « fait_non_source » pour la réécriture du récit (`chronologie.problemes`,
  jamais bloquante : pas dans `regles.RECIT_CODES`) ; journal « 🗂️ fiche des faits : 25/26 retrouvés ». Vraie vidéo de Rome :
  rien de signalé. Tests : `tests/test_studio_fin.py`.
- **Vidéos d'essai du 18/12** (Mongols 76 s, 1 h 12 de fabrication ; Lune 83 s, 1 h 35 ; 100/100 toutes les deux) : carte,
  années, campagnes, portraits, palette « science », musique par chapitre réussis. Défauts → règles pour toutes les vidéos :
  1) les deux vidéos marquées « à publier » TOUTES SEULES (mode « auto » alors que `publication.auto` est coupé) →
  `principal` : auto coupé = mode « cocher », jamais dans la file sans l'auteur ; 2) mot de liaison en très grand (« ET »,
  « POURTANT QUERELLES ») → `explication.LIAISONS` / `VIDES` (planche « mot », mots forts), planche de lieu sans nom = pas de
  planche (`plans_histoire.planche_de`) ; 3) « SI LA LUNE DISPARAISSAIT D » → `sans_mot_qui_pend` (aussi « d'un », « l'une »)
  sur le « sous » des planches « mot » ; 4) 🚔 pour « s'arrêterait » → PICTOS : « arrestation », « arrêté par » seulement ;
  5) 3,7 s d'écran vide (planche de chiffres) → le 1er chiffre / point d'une liste apparaît dans la 1re demi-seconde ;
  6) conclusion « POUR LE VIVANT » géante sur les sous-titres → plus petite, plus haut, et jamais un bout de phrase sans mot
  fort ; 7) « GRAVITATIONNELLE » sous les boutons de TikTok → mot géant ≤ 680 px ; 8) armées dessinées en rectangle barré
  (symbole OTAN) qui ressemblait à une ENVELOPPE → écu aux épées croisées (`cinema.js` `bloc`) ; 9) « PÉKIN » + « Pékin » →
  le repère du même nom se tait pendant la scène historique ; 10) « HONGRIE », « CHINOIS » coupés au bord → noms de la carte
  dans la zone sûre (60 px à gauche, 190 px à droite) ; 11) 💔 animé qui se recollait en ❤️ → `emoji3d.ANIMATION_TROMPEUSE`
  (image fixe) ; 12) couverture sur la planche « 4 ÉTATS » → `couverture.instant_fort` évite les planches, la question et
  le globe ; 13) flash d'entrée trop blanc (0,75 → 0,45). Tests : `TestEssais18_12` (`tests/test_studio_fin.py`, storyboard
  réel `tests/donnees/storyboard_mongols_18_12.json`). Vitesse : l'étape texte (relecture du récit, ~27 min) et le montage
  (~28 min pour la Lune) restent les plus longues.

## Barre « préparation » sur le site (18/12, l'auteur : « j'ai relancé des vidéos, aucune barre, je ne sais pas si c'est pris en compte »)
Entre l'appui sur « Refaire » / « Créer » et le début de la fabrication, la machine vérifie les IA (job « plan », jusqu'à
5-10 min) puis installe ses outils : aucune barre n'existait encore (le message « Commande envoyée » disparaissait au bout de
5 min ou au rechargement de la page). Maintenant `suivre` montre chaque tâche creer.yml en cours ou en attente SANS barre
d'avancement (`tachesActives` garde `details` : titre, état, heure) : « 🛠️ Préparation de la machine » / « Demande reçue, en
attente d'une machine GitHub », avec le titre (« Refaire … (tout) ») et depuis combien de minutes ; relu toutes les 5 s ; le
compteur dit aussi « N en préparation » et compte la file d'attente de garde.json.

## Annulée à la main = jamais relancée (19/12, l'auteur : « oui », après 2 relances par la garde de vidéos qu'il avait annulées)
`publication_auto.creations_coupees` prenait TOUTE tâche creer.yml annulée pour une machine coupée par GitHub et la remettait
dans la file. Quand une personne annule, GitHub écrit « The run was canceled by @<nom> » dans les annotations du job ; une
coupure (mémoire pleine, « shutdown signal ») ne l'écrit pas → `annulee_par_quelqu_un` / `annulation_humaine` : annulée par
quelqu'un = jamais reprise (annotations illisibles = reprise comme avant). Plus besoin de marquer `annulee_par_auteur` à la main.
Aussi : `KeyError 'voix'` à l'étape texte des niches (phrase ajoutée par la réécriture du récit, pas encore de version dite ;
Yellowstone refaite 2 fois pour rien le 19/12) → `controle._dit` (voix, sinon texte écrit) dans `duree_estimee` et les
contrôles de phrases. Tests : `tests/test_annulation_main.py`.

## Les 3 vidéos refaites du 18-19/12 analysées image par image (Rome tombée, Yellowstone, Rome empire) : règles pour toutes les vidéos
Faits vérifiés un à un dans les sources, images regardées phrase par phrase. Défauts → règles (tests `tests/test_refaites_19_12.py`) :
1. **Faits faux passés malgré la relecture** (« insignes envoyés au Sénat de l'Orient » : c'était à l'empereur Zénon ;
   « 36 000 atmosphères » sous Yellowstone : chiffre d'une expérience EN LABORATOIRE) → `robot/preuves.py` : chaque phrase est
   confrontée aux 2 PASSAGES des sources qui partagent le plus de mots et de chiffres avec elle (choisis sans IA), une grande
   IA juge soutenue / contredite (aussi : chiffre sorti de son contexte, exagération) / absente ; correction sûre appliquée
   (une phrase, aucun nombre ni nom absent des sources), sinon règle grave `fait_contredit`. Étape texte des niches ET
   « refaire en corrigeant ». Sans IA : rien de jugé.
2. **« 210 théories » pris pour l'an 210** (frise « 210 – 535 », horloge) → `histoire.annees_dites` : un nombre suivi d'un nom,
   sans « en / dès / le 4 septembre / entre » devant, n'est pas une année.
3. **« 4 SEPTEMBRE », « 18 JUILLET », « 192 PLONGE », « 2 SIÈCLES » en gros compteur** → `plans_histoire.nombre_dit` : jamais
   une date, une année dite ni une durée.
4. **Éventail de lignes vers le golfe de Guinée** : ORBIS avait 49 lieux à (0, 0) et 28 îles grecques à latitude / longitude
   inversées → `outils/orbis.py` `reparer` (lieux à 0,0 retirés ; inversion confirmée par Pleiades ou îles de l'Égée tombées
   dans le désert d'Arabie), `robot/donnees/orbis.json` refait (574 lieux).
5. **Carthage posée aux États-Unis** (GeoNames) → Pleiades d'abord pour l'Antiquité (`plans_histoire._chercher_lieu`,
   `histoire._ville` avant 1500), lieu à plus de 2 500 km de la carte refusé (`_proche`).
6. **Action posée sur le mauvais lieu** (siège « ROME » pour « Rome rase Carthage », « ROME » pour la Gaule, « ÉGYPTE » en
   Calabre) → `plans_histoire.cible_du_verbe` (nom après « rase / prend / arrache le contrôle de… », sujet d'un passif
   « l'Égypte est annexée ») passe avant tout autre nom ; jamais un nom posé sur le simple centre d'un territoire
   (`cinema._nom_de_ville`).
7. **Noms faux sur la carte** (« EMPIRE D'OCCIDENT » sur l'empire d'Orient en 476, « EMPIRE ROMAIN » en 50 av. J.-C.) →
   `histoire.etiquette_juste` : nom de l'IA sans mot commun avec le vrai nom = traduction ; Rome avant 27 av. J.-C. =
   « RÉPUBLIQUE ROMAINE » ; « OCCIDENT » à l'est de la Grèce inversé.
8. **Carte et horloge bloquées à 27 av. J.-C. pendant Trajan et Hadrien** → `histoire.annee_implicite` / `annees_effectives`
   (`REGNES` : souverain nommé sans année = début du règne, fin pour l'apogée ou la mort), utilisées par `pas_de_passe`,
   `pas_d_avenir` et `annees_des_phrases`.
9. **Accroche « À son apogée » sur l'empire déjà coupé en deux (395)** → `histoire.apogee_dite` (`APOGEES` : Empire romain 117,
   Mongols 1279…) : la carte de l'apogée réelle.
10. **« Hun » prenait « Tuyuhun »** (carte de 535 élargie jusqu'au Tibet) → mots-clés en début de mot.
11. **Médaillon « TI » pour Théodose Ier** → `plans_histoire.initiales` sans numéro de règne ni petit mot.
12. **Sous-titres coupés dans « av. | J.-C. »** → `moteur.js groupes` : jamais de coupe après une abréviation ni avant « J.-C. ».
13. **Trois fausses alertes ont bloqué « Rome empire » (15/100)** : « chute de la royauté » prise pour la chute de la
    République (`wikidata._lie` : l'événement doit porter sur CETTE entité) ; accroche nominale « Du simple village au maître
    absolu… » jugée sans verbe (`chronologie.accroche_nominale`) ; « le nouveau texte a perdu l'incendie » (`coherence.
    faits_du_texte` : faits de reconstitution, vides pour l'histoire et les « Et si »).
14. **Yellowstone** : 5 planches de mots seuls, « Cinq » (ans plus tard) en PERSONNE, « ACTUELLEMENT ✗ Éruption prévue /
    RÉALITÉ ✓ » + « RASSURE-TOI. » inventés, titre « BOUT D'UN MOIS », phrase « aucune éruption… » sans majuscule ni point,
    10 repères de temps inventés (« Une seconde plus tard… Dans une décennie… ») → `explication.raison_refus` (nombre jamais
    une personne ; contraste : moment jamais dit = refusé), `explication.revalider` : **les planches d'une vidéo refaite sont
    rejugées avec les règles du jour à chaque rendu** (`realisateur.pour_rendu` ; avant, « refaire en corrigeant » gardait
    les vieilles fautes) et reçoivent le pictogramme du sujet (PICTOS : volcan, capteurs, vapeur, récoltes, température…) ;
    `texte_niche.bien_bornee` + règle grave `phrase_mal_bornee` ; « Et si » : 6 repères de temps au plus
    (`chronologie.trop_de_reperes`, envoyé à la réécriture du récit).

## Audit complet du 19/12 (l'auteur : « check-up et audit complet du site, du code et du projet »)
4 passes : 1) code (ruff erreurs réelles, `node --check` + ESLint du moteur et du site, actionlint + shellcheck des 17
tâches, 821 tests) : aucune erreur réelle ; 2) en ligne (tâches GitHub des 3 derniers jours, 6 vidéos du site = 6 Releases
+ miniatures + story-boards, site ouvert à 400 et 1300 px dans chaque onglet sans erreur) ; 3) logique et réglages
(reglages.json comparé à `commun.REGLAGES_DEFAUT`, secrets, limites de temps) ; 4) données (130 JSON valides, licences,
gitleaks sur tout l'historique : 1 375 commits, aucune vraie clé). Trouvé et corrigé :
- **3 « Refaire » envoyés ensemble se bloquaient l'un l'autre** (chacun voyait les 2 autres « en fabrication ») et étaient
  repoussés au LENDEMAIN 9 h 05 → `credits.en_fabrication(avant=GITHUB_RUN_ID)` (seules les tâches lancées avant comptent) ;
  attente jusqu'à la remise à zéro seulement si ce sont les IA qui manquent (« IA qui » dans la raison), jamais faute de place.
- **Voix ralentie depuis le 12/12** : reglages.json avait `video.vitesse` 1,1 (le 0,75 décidé le 12/12 n'y avait jamais été
  écrit) → voix à ×0,9 au lieu de ×1,2. Remis à 0,75.
- **Essai de la nuit** : ses tests écrivaient de fausses miniatures / story-boards dans docs/ et il les envoyait sur le site
  (8 miniatures orphelines) → docs/ remis comme avant après les tests ; `sante.retirer_orphelins` (chaque nuit) retire toute
  miniature ou story-board sans vidéo.
- Statistiques : le site montrait encore « @buzz.insolite, relevé le 12/12 » (aucune vidéo publiée sur le nouveau compte) →
  remises à zéro quand le compte change. Santé : une IA facultative sans clé n'est plus « en panne ».
- gitleaks (tout l'historique) prenait 2 NOMS de cache de creer.yml pour des clés → `.gitleaks.toml` en `[[allowlists]]`,
  ligne « key: nom-en-minuscules » des tâches ignorée (une vraie clé y reste trouvée).
- apercu.yml sans limite de temps (6 h par défaut) → 20 min. `robot/rendu/fonds/LICENCE.md` (Natural Earth, domaine public).
Non corrigé (à décider par l'auteur) : 9 mises à jour Dependabot ouvertes depuis le 25/11 (tests verts) ; SambaNova répond
« PAYMENT_METHOD_REQUIRED » (402) : inutilisable sans carte, ne jamais en ajouter ; vidéos lourdes (70 à 220 Mo, CRF 16).
Tests : `tests/test_audit_19_12.py`.

## Les 9 mises à jour de Dependabot acceptées (19/12, demande de l'auteur)
Faites à la main sur le code du jour (les branches de Dependabot dataient du 25/11 au 07/12 et ne fusionnaient plus) :
actions `checkout` v7, `setup-python` v7, `setup-node` v7, `cache` v6, `astral-sh/setup-uv` v7 (Node 24, corrections de
sécurité) dans les 16 tâches qui les utilisent ; Pillow ≥ 13, cryptography ≥ 51.0.1, piper-tts 1.9.2, rasterio 1.5.2
(requirements.txt). Piper a changé de nom : `python -m piper_tts` (voix.dire ; l'ancien `-m piper` est déprécié).
Vérifié ici avec les nouvelles versions : 825 tests, photo CMYK → JPEG standard, texte Poppins, chiffrement / déchiffrement
de la voix de l'auteur, vraie image Sentinel-2 lue en ligne, voix Piper dite, aucun avertissement de dépréciation ;
puis sur GitHub : tests, gitleaks, essai de la nuit.

## Les « 3 portes » contre les erreurs (20/12, l'auteur après les 3 vidéos refaites du 19/12 : « plus jamais ce genre d'erreur »)
Chute de Rome 0/100, Yellowstone 30/100, Rome empire 45/100. Causes : 1) « Refaire » réécrivait le texte des niches par
l'ANCIEN chemin de l'actualité (`ecrire.refaire_texte`), avec un petit modèle (gemini-flash-lite) ; le lecteur et la
réécriture « indisponibles » laissaient passer ce texte tel quel ; 2) vidéo trop courte (50 et 56 s) → phrases ajoutées au
contrôle final APRÈS la réalisation, sans décaler le story-board → toutes les images décalées d'une phrase sur la voix (la
carte de la question au milieu) ; 3) la question n'était qu'une carte posée sur le dernier FAIT, puis la règle collait
« ? Dis-le en commentaire ! » au bout du fait ; 4) images du contrôle final prises au milieu des compteurs → faux défauts et
écrans redessinés ; phrases datées redites 6 fois (60 min, 13 morceaux sur 14 redessinés). Pour TOUTES les vidéos :
- **Porte 1, texte verrouillé** : `recit.complet` (vérifié par une 2e IA, lu par le lecteur, réécriture faite) sinon nouvel
  essai, puis `IAEpuisees` (repart après 9 h 05) — jamais un texte non relu ; « Refaire » d'une niche = `recit.reecrire` /
  `recit.ecrire` ; `principal.verrouiller_texte` (fin de l'étape texte) : question = phrase à elle, la dernière
  (`commun.question_a_la_fin`, `VRAIE_QUESTION` distingue une vraie question d'un fait collé), faits ajoutés AVANT les images
  si l'estimation < 60 s (`DUREE_TEXTE_MIN`), histoire remise dans l'ordre, repères de temps inventés allégés
  (`chronologie.alleger_reperes`, 4 au plus hors sources), `_texte_gele`. Toute insertion après coup passe par
  `commun.inserer_phrase` (storyboard décalé, la phrase nouvelle garde l'image d'avant) ; la règle « question_finale » ajoute la
  question, elle ne colle plus rien. Message sans IA : « aucun modèle libre en ce moment… » (plus « aucune clé »).
- **Porte 2, story-board vérifié sans IA** (`robot/verif_storyboard.py`, au début de `realisateur.pour_rendu`) : scènes qui
  visent des phrases disparues retirées, chaque phrase a un décor (sinon celui d'avant), la carte de la question ne couvre que
  la question, planches qui ne débordent pas sur la question ; ce qui reste = règle grave « storyboard ».
- **Porte 3, contrôle final** : vidéo dessinée regardée à la FIN de chaque phrase (animations finies) ; voix des niches :
  2 prises au plus, puis signalée « moyen » (souvent Whisper qui écrit mal une date ou un nom ancien).
- **Planches « Et si »** : petit texte jamais coupé (`explication.sous_complet` : jusqu'à la fin de l'idée, sinon rien) ;
  chiffre toujours avec ce qu'il compte (`infos_propres` : « 8 expulserait » → retiré, « 2 000 » → « 2 000 tremblements ») ;
  compteurs finis 0,5 s avant la fin de leur planche (`finCompte` d'explication.js, `finC` de motion.js).
Banc d'essai : `tests/test_portes_20_12.py` (vrais textes dans `tests/donnees/rejeu_refaites_20_12`). **À garder au vert.**
- **Yellowstone refaite avec les 3 portes (20/12, 54 s, 49/100)** : texte lu et corrigé par une grande IA (8,5/10), images
  calées sur la voix, question à la fin — mais encore : 1) la règle « répétition » a retiré une redite APRÈS la voix (62 → 54 s)
  et l'ajout de faits avait rendu 0 phrase → `verrouiller_texte` traite les redites AVANT la durée (`regles.repetitions` /
  `reparer`), 3 essais d'ajout, `controle_texte_ajout` accepte un ajout sans « voix » et écrit au journal une réponse sans
  « ajouts » ; 2) 5 planches sur 11 de mots seuls, dont des VERBES (« PROJETTE », « DÉTECTE AUCUN ») et « 1 000 km³ » en petit →
  `explication.verbe_conjugue` (jamais un verbe en mot géant), planche « mot » refusée si la phrase a un chiffre à montrer
  (`chiffre_a_montrer`), secours `planche_chiffre` (« 1 000 km³ de cendres », « chuter de 10 °C » → −10 °C) ; 3) petit texte
  encore en train de s'écrire à la fin de la planche (« SE RÉVEILLAI ») → il finit 0,5 s avant la fin (explication.js) ;
  4) sous-titres « 1 | 000 km³ » → jamais de coupe au milieu d'un nombre (`groupes`, moteur.js) ; 5) musique « joie » sur une
  superéruption → `sons.CATASTROPHE` : jamais joyeux dans les niches quand le texte parle d'éruption, destruction, morts…
  (ecrire, `plan_musical`, `monter_anime`). Tests : `TestYellowstoneR3` (`tests/test_portes_20_12.py`).
- **Chute de Rome refaite avec les 3 portes (20/12, 66 s, 49/100)** : texte réécrit 2 fois par une grande IA (6,5 → 8,5/10), 2 faits
  ajoutés AVANT les images, cartes et années justes, empire qui se divise puis tombe. Défauts : 1) « frise 100 – 535 alors que le
  récit va de 376 à 535 » — FAUX défaut, Trajan (vers 117) est raconté → `regles.frise_et_horloge` compte les années des règnes
  nommés (`annees_effectives`) ; 2) accroche « EMPIRE GEANT » → `verrouiller_texte` remet les accents de l'accroche et du titre
  (`phonetique.avec_accents`), la règle « accroche » essaie d'abord les accents ; 3) horloge 476 puis 460 → `histoire.sans_retour`
  (une carte sans année dite ne revient jamais avant la précédente) ; 4) médaillon « L » pour « L'autorité centrale »
  → `plans_histoire.nom_commun_elide` ; 5) titre coupé « La chute de l' / Empire » → `marques` (moteur.js) colle le mot élidé au
  mot surligné. Tests : `TestChuteDeRomeR3`.

## IA saturées à la minute : les autres d'abord (20/12, Rome empire arrêtée 3 fois « faute d'IA »)
Les IA n'étaient PAS épuisées : chaque refus « trop de demandes à la minute » (429 passager, 503) faisait attendre puis réessayer
le MÊME modèle, modèle après modèle (4 modèles Gemini, Groq, OpenRouter), jusqu'à la fin des 10 min permises ; OVH, libre, n'a
jamais été appelé (0 appel). `ia.demander_json` : 1er tour, un fournisseur saturé est laissé pour la fin et on passe AUSSITÔT au
suivant ; 2e tour, seulement les saturés, après une pause de 20 s, avec les attentes habituelles. Une limite du JOUR ou un
modèle retiré ne change pas (modèle suivant). Test : `tests/test_ia_saturees.py`.
- **Suite (20/12, 4e arrêt de Rome empire, toujours « aucun modèle libre » sans qu'aucun modèle soit essayé)** : le refus
  « requête trop longue » de Groq (413) finit par « Upgrade to Dev Tier… /settings/billing » → `_mort` le prenait pour un
  abonnement manquant et mettait Groq de côté pour TOUTE la fabrication (juste après qu'il avait écrit le récit). Un 413 ne
  met plus rien de côté (`ia._trop_long`) ; la réponse demandée est plafonnée à la limite donnée (réécriture : 12 000 jetons
  > 8 000 par minute chez Groq). Chaque mise de côté garde sa raison (`ia.RAISONS`, `ia.etat()`), écrite dans le message
  « aucun modèle libre » et dans le journal (lecteur, réécriture). Tests : `TestGroqTropLong`.
- **5e arrêt (20/12) : OVH n'avait JAMAIS été appelé sur GitHub** : creer.yml pose `SIMULATION: 0` et ia.py testait
  `not os.environ.get("SIMULATION")` (« 0 » = texte non vide = vrai) → OVH coupé ET la liste officielle des modèles jamais lue
  (modèles préférés retirés essayés tels quels, ex. gemini-2.5-flash 404). `ia.simulation()` : seul SIMULATION=1 compte (comme
  `commun.simulation`). Groq « Failed to validate JSON » (400 : il refuse SA PROPRE réponse, à chaque essai) = nouvel essai SANS le mode JSON du
  fournisseur (`_appel(json_libre=True)`, le JSON est retrouvé dans le texte par `lire_json`) ; un refaire dont la
  réécriture du texte n'a aucune IA (`refaire.preparer`) passe par `avec_ia` puis la file d'attente (avant : tâche plantée).
  Tests : `TestSimulationZero`, `TestJsonMalFormeGroq`, `TestRefaireSansIA`.
- **6e arrêt (20/12, Groq et OVH enfin appelés : récit écrit par OVH Llama 3.3 70B, lu par Groq)** : la réécriture disait
  « aucun modèle libre » sans essayer aucun modèle : chaque essai raté écartait TOUT le fournisseur (`recit.reecrire`) et au
  3e essai il ne restait rien → seul le MODÈLE raté est écarté (`exclure` accepte « fournisseur:modèle »,
  `ia.ordre_des_essais`), chaque essai raté est écrit au journal ; `ia.etat()` sur une seule ligne (les erreurs de Gemini, sur
  plusieurs lignes, coupaient le journal). Test : `TestReecritureEcarteUnModele`.
- **Arrêts du 21/12 au matin (journal enfin complet)** : Groq refusait « tokens per minute : Limit 8000, Used 6379, Requested
  7928, try again in 47 s » (une réécriture prend presque toute sa minute) ; le robot ne patientait que 10 puis 20 s →
  `ia.attente_conseillee` (« try again in … », en-tête Retry-After) : le robot attend le temps DEMANDÉ (75 s au plus, dans le
  temps permis), aussi pour la pause avant le 2e tour. Refus écrits en entier sur une ligne (`ia._court`). Test :
  `TestAttenteConseillee`.
- **Récit vide (21/12, Rome empire plantée à 11 h 30 : « texte trop court (0 phrases) »)** : une IA saturée a rendu un récit
  vide → `recit.ecrire` refait l'essai en écartant CE modèle (3 essais au plus) au lieu de planter. Test : `TestRecitVide`.
- **Réécriture sans temps (21/12, 2e arrêt de Rome empire)** : OpenRouter donnait « ~recursive/flint-latest:free », un AIGUILLEUR
  (alias « ~ »), très lent et sans JSON, qui mangeait les 8 min ; le message « temps écoulé (openrouter …) » empêchait de l'écarter
  (`mots[0]` = « temps ») → aiguilleurs « ~ » jamais pris (`ia._modeles_openrouter`), modèle raté retrouvé n'importe où dans
  l'erreur (`recit.modele_rate`), chaque essai de réécriture a 5 min au moins (`ESSAI_REECRITURE_S`). Test : `TestReecritureModeleEnveloppe`.
- **3e arrêt du 21/12 (Rome empire, 15 h 11)** : un AUTRE aiguilleur d'OpenRouter, « recursive/flint-v1.1:free » (sans « ~ »),
  a encore mangé les 10 min de la question → `ia.aiguilleur` (`AIGUILLEURS` : « ~ », « recursive/ », « openrouter/ », et tout nom
  avec « flint ») : jamais pris. Ce jour-là, les IA étaient aussi vraiment pleines (Groq : 100 demandes du jour atteintes pour
  gpt-oss-120b, Gemini : quota) : la garde relance plus tard. Test : `TestReecritureModeleEnveloppe`.

## Moins d'appels aux IA, fabrication plus courte, vidéos plus légères (22/12, choix n° 8, 10, 11 de l'auteur)
- **8. IA** : vérificateur et lecteur du récit en UNE question (`recit.examiner`, les deux séparées en secours) ; les grands modèles
  gardés pour les grandes questions (`ia.ordre_des_essais`) ; la vérification des crédits s'arrête dès qu'elle a 3 IA qui écrivent
  et 1 qui voit ; pas de création sans GRANDE IA libre ; récit mis de côté 7 jours quand les IA s'arrêtent
  (`robot/brouillon.py`, `docs/donnees/brouillons/`) : la reprise repart de lui. Cause des arrêts de Rome empire trouvée :
  `reecriture_manquee` n'était jamais effacée, donc le nouvel essai ne pouvait pas réussir.
- **10. Vitesse** : étape `avant_dessin` (règles vérifiées avec les vraies durées de voix, AVANT de dessiner ; faits ajoutés si
  moins de 61 s) ; images regardées avant le dessin, plus revues ensuite ; dans les niches, une voix n'est jamais refaite après
  le dessin (3 prises avant, la meilleure gardée). Tests : `python outils/tests_rapides.py 4` (4 processus, copies à part).
- **11. Poids** : fin de fabrication en H.264 medium CRF 22, 9 Mbit/s au plus (`couverture.ENCODAGE`) : 2 à 3 fois plus léger, sans
  différence visible. Tests : `tests/test_moins_d_appels.py`.

## Phénomènes DESSINÉS des « Et si… ? » et accroches préparées (22/12, choix n° 6 et 7 de l'auteur)
- **6. Forme « schema »** : `robot/schemas.py` choisit la scène d'après les mots de la phrase, SANS IA (`REGLES`, ordre = priorité, négations
  écartées) ; `robot/rendu/schemas.js` la dessine (25 scènes : Lune, marée, axe, rotation, volcan en coupe, coulée, nuage, ombre,
  thermomètre, gel, mer, ville, réseau, foule, plantes, astéroïde, sismographe, trou noir, champ magnétique, air, avions, gravité,
  courant, corps, vitesse, nuit). Elle remplace les planches mot / objet / chiffres / lieu / liste, jamais une planche demandée par
  l'auteur (`voulue`). La même scène ne revient que 3 phrases plus loin et avec un chiffre. Légende fixe par état (`LEGENDES`) ou le
  chiffre dit. La Terre tourne vers l'EST (vers la droite). Nouvelle scène = dessin + règle + légende + exemple dans `tests/test_schemas.py`.
- **7. `robot/accroches.py`** : une accroche écrite pour chacun des 67 sujets (histoire : phrase 0 ; « Et si » : phrase 1, « le choc »), donnée à
  l'écrivain et montrée au lecteur ; affichée 🎣 sur le site. Défaut trouvé : `normaliser` jetait les `accroches_possibles` de l'IA. Nouveau
  sujet = nouvelle accroche + `python -m robot.niches`. Tests : `tests/test_accroches.py`.

## Grand tri du 22/12 (choix n° 9, 12 et 13 de l'auteur)
- **13. Ancien thème retiré** (il ne servait plus depuis le 12/12) : relevé du buzz, alertes officielles, extraits et témoins visuels, images
  libres, presse, reconstitutions 3D des faits divers et leurs règles physiques, formats « vrai ou faux », « semaine », « chiffre »,
  « région », séries, parties cachées du site, buzz.yml, analyser.yml (il lisait d'autres profils TikTok en se faisant passer pour
  Chrome : contraire à nos règles). Robot : 33 013 → 21 958 lignes ; site : 1 334 → 1 140. État d'avant : commit a3e75cf
  (`git show a3e75cf:robot/buzz.py`). Gardés : styles « 3d » et « maquettes » de l'Histoire. Les statistiques et les sources ne se
  font plus passer pour un navigateur : TikTok peut refuser plus souvent.
- **9. Contrôles triés** : sur 25 versions de vidéos relues, 3 vidéos sur 6 étaient bonnes du premier coup et beaucoup de blocages
  venaient de contrôles qui se trompaient (sans_verbe, evenement_double, non_montre, « 2 questions », frise, « a perdu l'incendie »).
  `regles.AVIS` ne bloque plus. Trouvé au passage : le choix « Cartes de l'Histoire » du site n'était jamais enregistré par le robot.
- **12. CLAUDE.md** : 2 739 lignes contradictoires → règles en vigueur seulement ; tout l'ancien texte est ci-dessus.

## Texte coupé avant d'être jugé (22/12, « Rome empire » arrêtée après une heure)
- Groq limite chaque demande (8 000 jetons). Depuis le 16/12, une demande trop longue était raccourcie par la FIN ; or le texte de la
  vidéo est après les sources : Groq jugeait sans texte (« le texte de la vidéo n'a pas été fourni », 0/10, « 0 faute »). Les
  « vérifié par groq » du 16 au 22/12 avec de longues sources ne valent donc rien. Corrigé dans `ia.texte_trop_long`.
- « Entre 149 et 146 av. J.-C. » était lu « l'an 149 » : fausse faute grave « trou de 117 à 192 », donc une réécriture inutile. Corrigé
  dans `histoire.annees_dites`. Le journal dit maintenant pourquoi chaque IA refuse une réécriture. Tests : `tests/test_texte_pas_coupe.py`.
- Relecture à la main d'Alexandre, des Mongols et de la Lune (notées 100) : des erreurs de faits dans chacune (Babylone en 330 au lieu de 331,
  Kubilaï « frère » d'Ögödei, marées du Soleil oubliées). Les trois sont refaites (« texte ») avec ces erreurs en remarque. Trouvé
  au passage : la remarque était perdue quand la création attendait les IA.

## Grandes scènes spectaculaires (22/12, choix de l'auteur sur maquettes)
L'auteur trouvait les styles trop sages (« plus spectaculaires et qui tiendraient en haleine »). Après trois pages de maquettes, il a gardé :
- Histoire : la nuit vue de l'espace, le duel (guerres), la bataille vue du ciel, la ville qui pousse, le volcan, seuls sur l'océan, le tunnel
  du temps ; Et si : la Lune qui se déchire, le Soleil qui s'éteint, la descente. Refusés : empire de feu, orage rouge, marbre, blocs, chute.
- La règle « Histoire : AUCUNE reconstitution 3D » (13/12) est donc remplacée : la carte et les grandes scènes sont dessinées en relief par
  des programmes WebGL2 (`robot/rendu/shaders.js`, 540 × 960 agrandis, textes nets). Les vraies données restent : frontières Cliopatria, hauteurs
  Terrain Tiles (`ombrage.hauteurs`), côtes Natural Earth ; les noms, trajets et épingles suivent la même caméra.
- Le choix (`robot/spectacle.py`) est fait sans IA et mis à l'épreuve sur les vraies phrases des vidéos du 16 au 18/12 (`tests/test_spectacle.py`).
- Mesuré sur 4 cœurs, 2 navigateurs : carte à plat 0,2 s par image, nuit de l'espace 0,5 s, bataille 0,3 s, ville / volcan 1,0 à 1,3 s, océan
  jusqu'à 2 s (mesure faite pendant que les tests tournaient). Une vidéo d'environ 2 000 images : 17 min de calcul au moins, à diviser par le nombre de machines.
- Une scène plein écran cache la carte : la carte n'est alors pas dessinée. Le tunnel remplace le globe d'ouverture et retarde l'année
  du haut de l'écran (jamais deux années à la fois).
- Huit sujets ajoutés au catalogue pour ces scènes (Cannes, Pompéi, Magellan, Rome la ville, Colomb, Marathon ; Lune qui se rapproche, fosse des Mariannes).
- Première vraie vidéo d'essai (Pompéi, 22/12) : arrêtée après 1 h 30, quotas gratuits presque vides (Groq 100 demandes sur 100, Gemini
  « quota dépassé »). Le récit avait été écrit par Llama 3.3 70B : 10 phrases, « fondée par les Romains » (faux). Brouillon retiré, reprise
  le 23/12 à 9 h 05. « scaledown/toolcall:free » (OpenRouter), qui ne sait que choisir un outil, est écarté (`ia.SANS_TEXTE`).
- Pompéi arrêtée une 2e fois (23/12, 9 h 53, crédits neufs) : Gemini surchargé (503) et Groq qui refusait sa propre réponse, VIDE : gpt-oss
  réfléchit dans la même place que sa réponse (3 600 au plus à cause des 8 000 par minute). Déduit du journal, pas mesuré : la prochaine
  création le confirmera. Réflexion courte demandée quand la place est comptée.
- Pompéi finie (23/12, 62 s, 1 h de fabrication ; plus aucune réponse vide de Groq). Images réussies, texte mauvais (note 49/100, « à vérifier »).
  Corrigé à la source (`tests/test_pompei_23_12.py`) : « VIe s. av. J.-C. » en pleine éruption (siècles lus, phrase ajoutée rangée seule) ;
  « 24 octobre 79 » non lu ; horloge à « 1700 av. J.-C. » (année d'une comparaison) ; planche « 100 QUARANTE » (nombres en lettres) ; Empire
  romain étiqueté « CENDRES » ; volcan calme pendant l'éruption ; ville qui pousse après le séisme ; « Pompei » / « Pompéi ». Reste ouvert :
  un chiffre des sources attribué à la mauvaise chose (temple de « 142 mètres ») n'est vu par aucun contrôle.
- Pompéi, 2e version (23/12, 73,7 s, 79 min, 49/100). Dates, année affichée, nombres, noms de la carte : corrigés pour de bon. Nouveaux défauts,
  corrigés à la source (`test_deuxieme_version`) : l'IA avait RECOPIÉ l'exemple de notre consigne (« un enfant chassé de sa propre tribu ») ;
  une phrase contredite par les sources (« colonie romaine » en 290 av. J.-C.) restait dans le texte ; la même ville calme 5 fois, avec des toits
  romains au VIIIe siècle av. J.-C. ; volcan calme sur « le Vésuve s'éveille ». Reste ouvert : les 2,8 m sont des PONCES tombées du ciel, pas les
  coulées (la vérification a changé le mauvais mot) ; « Plinius » au lieu de Pline le Jeune ; Saint-Empire affiché en 1763.
- Pompéi, 3e version (24/12, 66 s, 67 min, notée 100/100 À TORT). Cause : le texte réécrit au DERNIER tour gardait le tampon « vérifié » et la note de
  la version d'avant ; personne ne l'avait relu (« Sulla crée Pompéi », nuée « en forme d'aiguille » au lieu d'un pin). Corrigé : une réécriture perd
  ces deux avis, la dernière est relue, sinon la porte 1 attend ; un fait dit faux ou inventé est retiré si une 2e IA confirme ; les phrases
  ajoutées pour la durée sont vérifiées aussi. Et : « VIe siècle… VIIIe siècle av. J.-C. » lu après J.-C. ; « Aujourd'hui » avant 1763 ;
  médaillon « SAUF » ; « Plinius » ; « SAINT-EMPIRE ROMAIN » deux fois ; ville qui pousse après l'éruption ; « deux mètres huit ».
- Pompéi, 4e version (25/12, 64,6 s, 46 min, 90/100) : la dernière réécriture a bien été relue (Gemini). Récit dans l'ordre, faits justes sauf :
  « tout commence avec une colonie romaine » avant les Samnites de 425 av. J.-C. (la colonie date de 80 av. J.-C.), et 2,8 m de « cendres » (ce sont
  des ponces ; 1,8 m de cendres). Les 2 dernières fautes du relecteur n'étaient montrées à personne : elles vont dans les avis (`fautes_restantes`).
- Dix améliorations choisies par l'auteur (25/12, `tests/test_ameliorations_25_12.py`) après Pompéi 4 : zoom sur le lieu et villes écrites (`lieux.py`) ;
  volcan en quatre vues, séisme, galères, fouilles, moulage, fin qui revient à la 1re image ; ce que mesure un chiffre (`mesures.py`, « 2,8 » était
  coupé en « 2 » et « 8 ») ; état raconté avant sa date ; voix sur plusieurs machines, dessin partagé à travail égal, 9 tâches fantômes du 7/12
  qui prenaient des places ignorées. Code de l'actualité retiré : familles de faits divers, contrôle « famille_douteuse », données de séismes et
  de feux sur la carte, consignes qui parlaient de presse. Page Wikipédia d'Herculanum : taille fausse (1 000 km), d'où la règle sur `dim`.
- « Et si la Lune » perdue le 25/12 : la vérification des IA attendait 3 min chaque IA muette et dépassait les 10 min permises. Désormais 30 s par
  question, 2 modèles muets au plus par fournisseur (`credits._essayer`), 20 min permises.
- Cannes (25/12, 62,2 s, 37 min au lieu de 46 pour Pompéi, 90/100 ; voix sur 3 machines : 366 s, dessin et montage, sur 12 machines : 462 s). Faits et dates justes. Défauts, corrigés
  à la source (`tests/test_cannes_25_12.py`) : question dite DEUX fois (« est-elle » pas reconnu comme une question) ; l'encerclement, moment clé, pas
  montré ; pastilles « ROME » et « CARTHAGE » en mer (milieu du territoire) ; boucliers de la bataille au Sahara (milieu de la carte) et sur « après la
  défaite » ; « prépare une double enveloppe qui va » coupé ; couverture « CHOC » ; l'accroche choisie par le lecteur perdue à la réécriture.
- Lune (26/12, 66 s, 90/100, 50 min : IA saturées ; voix sur 3 machines 426 s, dessin 214 s). Défauts, corrigés à la source (`tests/test_lune_26_12.py`) :
  « 23,44 °C » (« 23,44° commencerait » : le « c » du mot lu comme Celsius, et « OMMENCERAIT » amputé) ; verbes au conditionnel absents de Lexique
  (« déréglerait » : fausse alerte « sans verbe », `chronologie.au_conditionnel`) ; mots géants (« GRAVITATIONNELLE ») au lieu de dessins : règles de
  `schemas.py` élargies, scène « jour » (horloge) et climat instable ; « 1 % » avec un anneau plein ; texte trop court comblé par la gravité de la Lune
  d'aujourd'hui (`controle.hors_du_scenario`). Un tiers « corrigé » en 40 % : les sources disent 40 % de la marée LUNAIRE (consigne de `preuves.py`).
- Magellan (26/12, 66 s, 49/100, 43 min dont dessin 1 014 s) et « Et si la Terre arrêtait de tourner ? » (26/12, 103 s, 49/100, 47 min). Défauts, corrigés
  à la source (`tests/test_magellan_terre_26_12.py`) : la vérification a remplacé un fait VRAI par son contraire (« exécute le chef rebelle » → « ne fait pas
  exécuter », alors que Quesada a été exécuté) parce que les passages n'en parlaient pas ; corrections posées sans point final ; durée estimée sur le champ
  « voix » de l'IA au lieu du texte lu → 5 phrases ajoutées à un texte déjà assez long ; « +70 °C », « 0,034 m/s² » jugés « retrouvés » (70 et 0 écrits
  ailleurs) : même unité exigée ; « gyres » devenu « gares » ; « ROYAUME DE SPAIN », « Seville », « San Julian » ; épées pour « affronte les eaux »,
  Espagne fissurée par une mutinerie, cheval et trait droit pour un trajet en mer ; « À », « CHAUFFE » en géant, silhouette « OCÉANS », Lune barrée pour la
  force centrifuge ; accents noirs hors du surligneur ; chiffres écrits avec des espaces fines jamais montrés en compteur (`motion._nombres`).
  Reste : « Séville » le 6 septembre 1522 (les sources disent Sanlúcar), les pages de la Terre qui ne parlent pas d'un arrêt, donc peu de matière sûre.

## 26/12 (soir) — Les faits d'abord, plus d'intervention, plus d'abandon
L'auteur : « pourquoi il y a autant d'erreurs à chaque fois ? », puis « je ne veux aucune intervention de ma part », puis « pas d'abandon,
seulement des problèmes résolus en essayant de les contourner ». Une pause de relecture et le tri des sujets avaient été proposés : REFUSÉS.
- Cause : l'IA écrivait d'après des pages entières, on vérifiait après (Terre : « +70 °C » inventé ; Magellan : la correction niait un fait vrai).
- `robot/faits.py` : faits prouvés avec la phrase exacte de la source, écriture avec ces faits seulement, phrase douteuse remplacée par un fait
  prouvé (IA, sinon le robot), texte trop court allongé avec des faits prouvés, sans IA.
- Le vérificateur (`preuves.py`) doit citer l'extrait qui contredit la phrase ; extrait introuvable = reproche ignoré.
- Réparation automatique des défauts graves remise en marche (coupée le 13/12 par le mode rapide), bornée à 2 tours puis une refaite.
- « Et si » : l'IA doit nommer le phénomène dans chaque phrase, pour qu'il soit dessiné au lieu d'un mot géant.

## Gemma 4 relève les faits (26/12, demande de l'auteur : « ajoute Gemma 4 »)
Les grandes IA gratuites sont épuisées après ~3 vidéos par jour (Magellan mis en attente). Gemma 4 26B-A4B (Google, Apache 2.0) tourne
sur les machines GitHub, sans carte graphique, clé ni limite. Essai sur Magellan (4 cœurs, 16 Go) : 7 faits prouvés sur 8, le 8e refusé
par le robot ; ~4 mots-machine écrits par seconde, 13,9 Go de mémoire (donc jamais sur la machine qui fabrique). Récit écrit par elle :
pas assez bon (« le premier homme accompli »), elle ne fait que relever les faits. `robot/gemma.py` répartit 6 lectures de 6 000 signes
sur 3 machines (`gemma.yml`) ; chaque fait passe par `faits._valable` puis par la 2e IA. Modèle figé, empreinte SHA-256 vérifiée,
12,7 Go téléchargés à chaque fois (trop gros pour la réserve de GitHub). Essai à la main : tâche « Faits relevés par Gemma 4 »,
etiquette « essai » (`tests/donnees/gemma_essai.json`).

## OVH limité aux demandes très courtes (26/12, demande de l'auteur)
Constat en cherchant de nouvelles IA sans clé : OVH, appelé sans clé, refuse maintenant plus de 1 000 signes, consigne comprise
(« Prompt too long, max size allowed for unauthenticated users is 1000 characters » ; essai réel : 1 320 refusés, 820 acceptés).
Nos récits font ~20 000 signes : chaque appel était perdu. `max_signes=950` dans la fiche d'OVH, `ia.assez_court` l'écarte des
demandes plus longues (texte et images), les autres IA passent comme avant. Proposé et pas demandé par l'auteur : retirer Nemotron
(conditions d'essai de NVIDIA). Écartées pendant la recherche : Kilo, LLM7, Pollinations (clé exigée), AI Horde, gpt-oss-20b et
Qwen4 sur la machine.

## 26/12 (soir) : dix améliorations choisies par l'auteur après relecture des 5 dernières vidéos
Mesures de départ, sur les vraies vidéos, et ce qui a été fait (tests : `tests/test_style_26_12.py`) :
- Textes sous les boutons de TikTok (Terre 14 instants, Lune 9, Cannes 1) : seulement signalés. Chaque planche est mesurée au milieu et à la fin, puis
  réduite et glissée à gauche. Remesuré : 0. « ROME » écrit à travers « HANNIBAL » : noms de la carte cachés sous une planche. Police de
  secours sous l'horloge (Terre) : toutes les polices sont chargées avant la 1re image.
- Couverture « POMPÉI : LE JOUR OÙ TOUT » : le titre était coupé à 30 signes ; Lune : 13 mots. Phrase entière et courte, sinon le titre.
- Magellan, deux phrases sans point : dernière retouche de la porte 1. « … qui va », « DE FUSIONNER », « Création d'immenses » : `affichage.finir`.
- 35, 18 et 5 survivants (Magellan), tous dans Wikipédia : une IA dit si deux nombres se contredisent ; sans IA, le plus important est gardé.
- « Et tout commence… » dans les 3 vidéos d'histoire : c'était écrit dans la consigne. Six façons de raconter, la moins récente d'abord.
- « déviation inertielle », « plasticité terrestre » ; effet Coriolis expliqué 4 fois de suite (Terre) : `style_recit.difficile`, `idees_redites`.
- Voix : de 0,86 à 1,28 fois la vitesse normale dans Cannes ; après réglage 0,91 à 1,10 (atempo, 0,82 à 1,22 au plus).
- Volume presque plat (LRA 1,5 à 1,9) : 0,6 s de silence avant les 2 moments forts, musique 6 à 10 dB plus forte dans ce silence, voix +1,2 dB.
- Non retenu par l'auteur : écrire deux textes et garder le meilleur (trop de crédit d'IA).

## 27/12 : Magellan attendait alors que des IA pouvaient être libres
À 9 h 05 Gemini ne répondait pas ; la vérification abandonnait après deux modèles muets, sans essayer `gemini-3.6-flash` (qui avait servi la
veille quand les autres étaient saturés). Tous les GRANDS modèles sont maintenant essayés, et le journal de la garde dit pourquoi
chacun est écarté (`credits.REFUS_GRANDS`).
Ce journal a montré la vraie cause au passage suivant : `gpt-oss-120b` de Groq était LIBRE. La question d'essai (20 mots-machine, « mode
JSON ») était trop courte pour une IA qui réfléchit avant de répondre : « Failed to validate JSON », compté comme un refus. Question
posée maintenant sans ce mode et avec 300 mots-machine.

## 27/12 : la nouvelle vidéo de Magellan (49/100), chaque défaut corrigé à la source (`tests/test_magellan_27_12.py`)
- Fausse alerte grave : le juge a vu « 1594 » (une année qui défile dans le tunnel du temps) et la vidéo a été refaite pour rien. La consigne
  l'explique, aucune image n'est prise dans le tunnel, et `equipe.annee_du_tunnel` écarte ce reproche.
- Couverture : « 1978 » du tunnel sous le titre. Elle montre maintenant la grande scène de l'accroche (les navires).
- « 20 septembre 1519 » et « 1er avril 1520 » perdaient leur année : ces dates étaient dans les sources, en anglais ou avec l'année un peu
  avant (`regles.date_dans`).
- « San Julián → damara Dju-liènne » : « San » était pris pour une langue d'Afrique, « Julián » lu à l'anglaise. Le nom entier est cherché d'abord.
- San Julián 400 km trop au sud (place inventée par l'IA), « Philippines » écrit comme une ville, « Détroit de Magellan » au bord des Philippines.
- Voilier de plaisance et ferry pour des navires de 1520 : plus de planche de bateau, la scène d'océan ou la carte suffit.
- « CINQ NAVIRES, COURSE », « RETOUR DU VICTORIA, SEULS », « meurt lors d'un combat aux îles » : une idée entière ou rien.
- Boucliers de combat à Séville pour une révolte seulement « préparée » en mer ; « Seul le Victoria revient » ajouté juste après la même idée.

## 27/12 : « Refaire » de Magellan rejeté, l'année de Colomb était celle de l'ancienne phrase
La phrase 2 a été remplacée par un fait prouvé (« … des îles des Caraïbes en octobre 1492 ») alors que les images étaient déjà faites :
l'horloge restait sur 1505 et la frise sur « 1505 – 1522 ». Aucune réparation ne savait corriger cela, la vidéo a été redessinée deux fois
(2 h 30) puis rejetée. `plans_histoire.accorder_annees` remet l'horloge et la frise d'accord avec les phrases datées avant chaque
montage, sans IA. Les années devinées ailleurs ne bougent pas (tout recalculer remettait le départ de 1519 en 1518). Limite : les
frontières de la carte restent celles de l'ancienne année pour cette phrase.

## 27/12 : 2e Magellan du jour, 100/100 avec un mauvais texte (`tests/test_magellan_100_27_12.py`)
Aucun défaut signalé, et pourtant :
- **le texte a été relu par l'IA qui l'avait écrit** : Gemini avait donné 4/10 au premier jet ; à la réécriture, toutes les autres étaient
  saturées, gpt-oss s'est donné 8/10 et 0 faute. `recit.sans_l_auteur` : jamais le même modèle, même chez un autre fournisseur ;
  personne d'autre = la création attend (chemin déjà prévu par `recit.complet`).
- **ni détroit ni Pacifique** : sur 26 faits, 6 racontaient le retour de 1522 et aucun la découverte du détroit, pourtant dans la chronologie
  du dossier. Étapes clés (`faits.etapes`), question ciblée, règle `etape_absente`, ajout à sa date sans IA.
- « Le 26 septembre » (Tenerife) après « Fin décembre 1519 » : l'année du fait est retrouvée dans la page (`faits.annee_du_jour`) et les
  phrases d'une même année se rangent par mois (`chronologie.jour_de`).
- « flotte quitte Sanlúcar » : `chronologie.article_oublie`.
- 18 puis 35 survivants : « Trente-cinq » était lu 5 et « Dix-huit » 8 par `faits._compte`.
- « 1 500 » coupé en deux lignes (`voix.mots_affiches`) ; San Julián absent de la carte (« Puerto San Julián ») ; le même navire 5 fois
  (4 au plus) ; chapitre « Petition » sans accent.

## 27/12 (soir) : le plan fixé par le robot, la porte et la réserve de textes
L'auteur : « Pourquoi à chaque fois il y a de nouveaux problèmes qui se présentent ? » Constat : l'IA choisissait elle-même quoi raconter, donc
chaque texte avait ses fautes à lui ; chaque défaut n'était découvert qu'après une vidéo entière ; et la note 100/100 voulait dire « aucun
défaut connu », pas « bon texte ». Les 5 points acceptés : plan fixé par le robot (`plan.py`), textes préparés à l'avance et porte à 8/10 par une
autre IA (`textes.py`, `textes.yml`), essai sur 10 sujets en texte seul, aucune nouveauté avant 9 bons textes sur 10 du premier coup.
Essai du plan sur le texte de Magellan : « 22 » et « Diogo Barbosa », absents de leur fait, repérés aussitôt.

**1er essai de la réserve (Mongols, refusé à 7/10 par une autre IA, puis plus aucune IA libre ; rien de dessiné)** : « début du XIIIe siècle » compté
comme l'an 1200 puis 1250 (fondation racontée après 1241) ; « se divise en quatre » en 1260 et en 1294 ; quatre phrases ajoutées hors du plan pour
atteindre 60 s, sans numéro de fait, donc jamais corrigées (« pour en faire sa capitale ») ; Ögedeï et Kublai jamais présentés ; cinq relectures
pour un seul texte. Corrigé dans `faits._valable`, `plan.py`, `principal.texte_niche`.

**2e essai (Mongols, 6, 6 puis 7/10, refusé)** : l'ordre et les redites venaient de deux années DEVINÉES (« Ögedeï succède à son père » en 1241, fondation en
1227) ; surtout, les anciennes réparations abîmaient un texte conforme à son plan : accroche préparée remplacée par « Tu vas voir l'empire contigu »,
phrase devenue « ... », « En 1205 » inventé, division en quatre rajoutée. Elles sont sautées quand il y a un plan. Quinze phrases « En 12xx, … »
d'affilée et des queues de phrase inventées (« , ouvrant le Nord ») : `sans_date`, `nettoyer`. OpenRouter a une limite du JOUR pour ses modèles gratuits.

**3e essai (Mongols, aucun texte)** : gpt-oss a refusé d'écrire (« I can't complete the request ») ; la demande se contredisait (« 13 à 15 phrases » dans la
consigne, « exactement 18 » dans le plan) : `recit.PLAN_REMPLACE`. Son refus, cité dans l'erreur 400, était pris pour « modèle supprimé » : plus
jamais rappelé du passage (`ia._mort` ignore `failed_generation`).

**28/12, bilan de la nuit : 0 texte accepté.** Les Vikings notés 6, 7, 6, 4, 5, 6, 4,5, 4, 6,5, 6 et 6,5/10 par trois IA différentes, toujours avec les mêmes reproches,
venus du CHOIX des faits : l'accroche promet l'Amérique, mais « Leif Erikson atteint l'Amérique » (prouvé, sans date) était écarté car le plan ne prenait que
les faits datés ; Lindisfarne raconté deux fois ; l'hypothèse des Açores donnée comme sûre ; « Les historiens fixent l'âge viking ». Corrigé dans
`plan._choix_histoire`, `hors_recit`, `_meme_evenement`. Aussi : « Tu vas suivre Erik le Rouge » (cité une fois), « Sauf que » et « Pourtant » sans raison ; une
mauvaise note oubliée quand les IA s'arrêtaient (le bilan disait « 0 jugé ») ; 8 dossiers commencés à la fois, plus d'IA pour en finir un ; un essai sans juge
dépensait 5 demandes au lieu de 3.

**28/12 au soir** : 1er texte accepté par la porte (Vikings, 8/10 du premier jet avec le nouveau plan), mais refusé à la relecture à la main : « ils fondent [la Russie] » après
les colons d'Islande, « et achève leur ère » absent des sources (`plan.nommer`, `plan.nettoyer`). Napoléon 7 puis 5/10 : plan trop court complété APRÈS l'écriture
par des phrases brutes, Cent-Jours après Waterloo (`plan.completer`, avant l'écriture, seulement à une place sûre) ; proclamation et sacre ; 7 phrases brutes faute d'IA ;
phrase d'ambiance inventée (retirée) ; accroche préparée réécrite par l'IA. La demande de note ne contient plus que les faits : 30 000 signes au plus avant, 12 000 après.

**29/12** : deux textes acceptés à 8/10 (Tamerlan, Empire espagnol), refusés tous les deux à la relecture à la main. Les fautes venaient du ROBOT, et le juge les croyait prouvées :
« Shahrukh rétablit l'unité » daté de 1447 (l'année de sa mort, prise à une étape voisine), « late 1700s » lu 1700, « d'un à dix-sept millions » de morts devenu dix-sept millions ;
aussi Timur et Tamerlan dans la même vidéo, une bulle du pape incompréhensible pour un enfant. Corrigé : `faits.annee_ecrite`, `plan.ESTIME`, `plan.UN_SEUL_NOM`.
Reconquista : trop de faits écartés, plus de plan, écriture libre (`ecartes` remis à zéro). Juge qui contredit la source de mémoire (« pas à Berlin ») :
`textes._tout_est_dans_le_fait`.

**30/12** : Napoléon (5/10 trois fois) et le partage de l'Afrique (6/10) : la 2e phrase, libre, racontait déjà une case (« empereur le 18 mai 1804 », puis « consul en 1799 ») ; le juge
criait à la redite et au désordre, et le robot jetait les étapes clés au lieu de cette phrase. Le correctif du 29/12 avait aussi retiré les années de Tilsit et d'Austerlitz, racontés au
mauvais endroit : `faits.dater` les retrouve dans les pages, avec la preuve. Nombres en lettres enfin comparés à la source (« quatre-vingt-mille » pour 90 000), « about 90,000 » garde
« environ ». Vikings accepté à 8/10 mais refusé à la relecture : « La flotte remonte la Garonne » laissait croire que c'était celle de Séville (`plan._suite_inventee`).

**31/12** : mesure sur 31 textes : écrits par gpt-oss, 5,7/10 en moyenne au premier jugement et jamais 8 (19 textes) ; par Gemini ou Particle, 7,5/10 (12 textes, notés souvent par
gpt-oss, plus indulgent : l'écart réel est un peu plus petit, mais la relecture à la main dit la même chose). gpt-oss avait écrit 11 des 13 textes du jour et ne pouvait plus noter : attente
sans fin. Il ne fait plus que noter. Aussi : 2e phrase libre supprimée (elle résumait la suite), ancien tri par année qui déplaçait les cases du plan coupé, faits sans date rangés
par une année jamais dite (César au Rubicon après Actium), faits ajoutés à leur jour, liens inventés (« ne s'arrêtent pas là »). Empire espagnol et Vikings, acceptés à 8/10, refusés
à la relecture : « bulle papale », superficie maximale racontée en 1580 ; « capitule partiellement » pour un roi qui a arrêté les Vikings, « banni d'Islande pour découvrir le Groenland ».

**01/01/2027** : cinq textes acceptés par la porte (Espagne 9/10, Rome, Vikings, Mongols et Tamerlan 8/10), dont Rome, Vikings et Espagne dès le premier jugement. À la relecture à la main,
quatre sont refusés ; seul l'Empire espagnol est gardé (petite réserve : Charles Quint appelé empereur dès 1516). Fautes : « Tughlugh Tamerlan » (le remplacement Timur → Tamerlan touchait un autre
nom), Riazan, L'Anse aux Meadows et la Sicile sûrs alors que la source dit « aurait » ou « seems to have », Bretagne au lieu de la région de Nantes, Delhi promise et jamais racontée, citoyens
romains rangés après l'an 180 (l'IA qui range ne voyait pas la source des faits sans date : elle la voit). Fausses alertes retirées : 7 fautes « raconté APRÈS 1450 » pour « au XVe siècle »
(Reconquista), « après la mort de Möngke » compté comme une 2e mort, Adoua / Fachoda « faux », question finale « inventée ».

**02/01/2027** : règles v7 : 5 textes sur 7 acceptés du premier coup par la porte (8/10), mais un seul (Vikings) gardé à la relecture à la main. Les faits sont justes, c'est leur ORDRE qui ne l'est
pas : Cent-Jours après Waterloo (même année, mois inconnu), Ispahan (1387, sans date dans la source) après Delhi (1398). `plan._dater_pour_ranger` pose la question à part. Aussi : phrases trop
courtes, complétées par des faits bruts hors du plan (« L'unification des Mongols a eu lieu en 1206 ») : longueur demandée dans la consigne, ajout seulement si sa place est sûre ; Tokhta pris pour
une étape clé ; « officiellement » pour « traditionnellement » ; un roi portugais avec deux noms ; la Chine refusée 5 fois pour une fausse « 2e mort » (on cache la mort de l'empereur).
