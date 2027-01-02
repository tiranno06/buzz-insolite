# Curieuse Terre (dépôt buzz-insolite)

**LANGUE OBLIGATOIRE : toujours répondre à l'auteur EN FRANÇAIS** (messages, explications, résumés, questions), sans exception, même
après une reprise de conversation ou un résumé automatique. L'auteur est débutant : phrases simples, pas de jargon. Le code, les
commentaires, les commits et les textes du site sont aussi en français.

Robot qui fabrique tout seul, gratuitement, des vidéos TikTok verticales (1080 × 1920, 30 images/s, 62 à 75 s) pour la chaîne
« Curieuse Terre », sur les machines de GitHub Actions. Deux thèmes (« niches ») seulement :
- 🗺️ **L'Histoire en cartes** (`histoire`) : la carte aux vraies frontières de l'époque reste à l'écran, l'année défile ;
- 🤔 **Et si… ?** (`et_si`) : un scénario scientifique en motion design plein écran.

Ce fichier contient SEULEMENT les règles en vigueur. Le pourquoi et l'histoire de chaque règle sont dans `HISTORIQUE.md` (à consulter
avec une recherche ; il contient aussi des consignes périmées). **Toute modification met à jour ce fichier** : on remplace la règle
concernée, on n'empile pas ; le récit de ce qui s'est passé va dans `HISTORIQUE.md`.

## Règles que l'on ne franchit jamais
- **100 % gratuit** : aucun service payant, aucune carte bancaire (SambaNova en demande une : inutilisable ; OVH est appelé SANS clé,
  car avec une clé il facture). Outils, données et musiques : seulement des licences qui permettent l'usage commercial.
- **Aucun secret** (clé, mot de passe) dans un fichier ou un journal : le dépôt est PUBLIC. Secrets GitHub : `BUFFER_API_KEY`,
  `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `MISTRAL_API_KEY` ; facultatifs : `CEREBRAS_API_KEY`,
  `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`, `ZAI_API_KEY`, `SAMBANOVA_API_KEY`, `VOIX_CLE`.
- **Rien d'inventé** : chaque fait, date et chiffre vient des sources (pages Wikipédia, Wikidata) ; les conséquences d'un « Et si »
  restent prudentes et appuyées sur les sources. Sans vérification par une 2e IA, la vidéo est « à vérifier ».
- **100 % fabriqué** : jamais la vidéo d'un autre compte ni d'un média (TikTok ne montrait nos vidéos à personne). Seules images
  extérieures : portraits et œuvres d'art anciennes du domaine public ou CC0, montrés comme « Vision d'artiste · année ».
- **Jamais se faire passer pour un navigateur** ni contourner un site qui refuse les robots : on s'en passe.
- **Vidéo « clean »** : aucune source ni crédit écrit sur la vidéo ; les crédits exigés par les licences vont dans la description
  (`principal.credits_donnees`). L'étiquette « contenu IA » de TikTok est toujours cochée.
- **Pas de publication sans l'auteur** : pour l'instant `publication.auto` et `creation.auto` sont coupés.
- Une vidéo refaite ou nouvelle remplace les autres du même sujet (jamais de doublon) ; une vidéo déjà publiée est gardée.
- Une création annulée à la main n'est jamais relancée.

## Ce que l'auteur veut voir dans une vidéo
- **Tout ce qui est dit est montré** ; une carte change toutes les 6,5 s au plus ; jamais un écran vide ou figé.
- Accroche forte (10 mots au plus, sans date) qui tient sa promesse ; phrases de 6 à 15 mots, 13 à 15 phrases (« Et si » : 12 à 14) ;
  **mots compris par un enfant de 12 ans, une idée expliquée une seule fois, et des vidéos qui ne se ressemblent pas** (`style_recit.py` : six
  façons de raconter à tour de rôle, champ `facon` ; jamais « Et tout commence… » ; 3 chevilles « Mais / Alors / Sauf que » au plus) ;
  tutoiement ; UNE question, à la fin, dans sa propre phrase : « … ? Dis-le en commentaire ! ».
- Récit dans l'ordre du temps (un siècle dit compte aussi ; l'année d'une comparaison ne compte pas) ; un fait dit une seule fois ; dans une même année, l'ordre des mois ; à l'écran,
  les nombres de plusieurs mots en chiffres (`nombres.en_chiffres`) ; jamais « selon Wikipédia » ni « selon les scientifiques ».
- **Histoire** : la carte est « la nuit vue de l'espace » (vraies frontières, vrai relief), ou « le duel » pour une guerre ; planches de
  motion design par-dessus ; grandes scènes plein écran quand la phrase les nomme (voir plus bas) ; noms en français ; année affichée = année dite,
  même si la phrase change après les images (`plans_histoire.accorder_annees`) ;
  carte jamais en avance ni en retard sur le récit ; une planche sur deux phrases au plus ; rien de deviné : si la phrase ne donne
  rien de sûr à écrire, pas de planche. Pas d'habits, d'objets ni de couronnes d'une autre époque ou d'un autre peuple.
- **Lieux** (`robot/lieux.py`) : la carte zoome sur le lieu du récit et écrit les villes citées (coordonnées Wikipédia, Wikidata, Pleiades ; un pays ou un
  homonyme n'est jamais un point ; une place donnée par l'IA seule est vérifiée sur Wikipédia, sinon pas écrite ; un lieu hors du cadre non plus) ; une conquête ou une étendue garde la carte entière. Même année et aucun autre lieu dit : la caméra reste sur place.
  Le nom d'un territoire n'a pas de pastille de ville (`histoire.place_du_nom`). Un combat sans lieu connu n'est pas dessiné sur la carte.
  Un trajet en mer dont la route n'est pas connue : pas de flèche (`histoire.en_mer`). Noms français : `noms_fr.ville`.
- **Et si** : le phénomène est DESSINÉ (`robot/schemas.py` + `rendu/schemas.js`), pas des mots géants ; 6 repères de temps au plus.
  Une phrase ajoutée pour la durée raconte une conséquence du scénario (`controle.hors_du_scenario`), jamais une fiche technique.
- **Grandes scènes** (`robot/spectacle.py` choisit, `robot/rendu/spectacle.js` dessine) : bataille, volcan (4 vues : rouge, jour, pluie de
  pierres, pin), séisme, galères, fouilles, moulage, océan, ville qui pousse, tunnel du temps (Histoire) ; Lune, Soleil qui s'éteint, descente au fond de l'océan (Et si, 55 % des phrases au plus). Une scène n'est posée QUE si la
  phrase la nomme et si l'époque et le peuple conviennent (pas de fantassins chez les Mongols, pas de voiliers avant 1400, pas de Colisée
  avant l'an 80, encerclement seulement s'il est dit) ; jamais deux fois la même caméra ; la bataille du TITRE passe avant les autres ; sous la question, la vidéo revient à sa 1re image. Styles refusés par l'auteur : empire de feu, orage
  rouge, marbre, blocs, chute. Réglages : `video.spectacle`, `video.carte_style` (`espace` par défaut).
- Textes jamais coupés, ni sous les boutons de TikTok (marge droite de 173 à 190 px), ni l'un sur l'autre : planches mesurées avant le dessin
  et resserrées toutes seules (`chevauchements.resserrer`) ; noms de la carte cachés sous une planche ; un texte affiché est une idée
  entière, sinon rien (`affichage.finir`). Couverture : une phrase entière et courte (`couverture.titre_couverture`) sur la grande scène de l'accroche,
  jamais sur le tunnel du temps, dont les années qui défilent sont normales (`equipe.annee_du_tunnel`).
- Voix `qwen-epique` (vitesse 0,75 : plus PETIT = plus RAPIDE) ; même vitesse d'une phrase à l'autre (`voix.regler_debit`) ; musique discrète qui suit les
  chapitres et monte dans le silence avant les 2 moments forts (`sons.moments_forts`) ; ni bruitages « ding » ni woosh.

## Comment une vidéo se fabrique (`robot/principal.py`, une étape ratée est refaite seule)
1. **Sujet** : catalogue `niches.py` (accroches préparées dans `accroches.py`) ; après un changement, lancer `python -m robot.niches`.
   Un sujet écrit à la main est accepté.
2. **Crédits des IA** (`credits.py`) avant de commencer ; sinon la création attend dans `garde.json` (« en_attente ») ; IA épuisées
   pour la journée = reprise après 9 h 05 (heure de Paris), à partir du brouillon gardé 7 jours (`brouillon.py`).
3. **Articles** (`sources.py`) : pages Wikipédia entières ; `squelette.py` (événements marquants), `dossier.py`, `impact.py`, `inondation.py`.
   **Les faits d'abord** (`faits.py`) : 12 à 26 faits, chacun avec la phrase EXACTE de la source (retrouvée sans IA, chiffres compris) ; deux nombres
   pour la même chose = un seul gardé (`faits.accorder`) ; trop peu de faits = d'autres passages, puis d'autres pages Wikipédia sont lues. Les **étapes clés** du sujet
   (`faits.etapes`, chronologie du dossier) ont chacune leur fait, cherché exprès s'il manque ; le récit qui en saute une est réécrit, sinon
   le robot l'ajoute à sa date (`faits.ajouter_les_etapes`) ; 5 faits au plus pour une même année. **Gemma 4** (`gemma.py`, `gemma.yml`, 3 machines à part, sans clé
   ni limite) les relève d'abord, ~15 min ; elle n'écrit JAMAIS le récit (pas assez bonne) ; absente ou en retard, les autres IA font tout. L'IA écrit avec cette liste, chaque phrase porte le n° de son fait.
4. **Texte** (`recit.py`) : UNE grande IA écrit tout, jamais gpt-oss (5,7/10 en moyenne : `recit.pas_pour_ecrire`), qui note seulement ; une IA d'un autre fournisseur signale les fautes et note (à défaut un autre
   modèle, JAMAIS l'auteur lui-même, `recit.sans_l_auteur` : sinon la création attend) ; la grande IA réécrit
   le texte entier. Le style ne provoque
   qu'UNE réécriture (`style_recit.problemes`, jamais grave), puis `simplifier`, `sans_redite` et `alleger` finissent. Puis `chronologie.py`, `wikidata.py`, `fiche.py`, `preuves.py`, `texte_niche.py`, `langue.py`.
   `mesures.py` : un chiffre garde ce qu'il MESURE dans les sources ; `chronologie.etats_en_avance` : pas de « colonie » avant sa fondation.
   `preuves.py` : un fait dont les sources ne parlent pas est signalé (« à relire »), jamais remplacé par son contraire ni retiré ;
   un reproche dont l'extrait cité n'est pas dans les sources est ignoré. Puis `principal.prouver` → `faits.garantir` : une phrase
   douteuse est réécrite d'après un fait prouvé pas encore dit ; si l'IA échoue, le robot met lui-même la phrase du fait.
   Phrase recopiée d'un exemple de la consigne, ou contredite par les sources : retirée (`principal.retirer_les_fausses`).
   Durée : on compte le texte ÉCRIT (`controle.duree_estimee`) ; ajout de phrases sous 60 s, arrêt à 64 s ; au-delà de 75 s, la grande IA raccourcit.
   **Porte 1** `principal.verrouiller_texte` : après elle, le texte ne bouge plus ; jamais un texte non relu : une réécriture
   perd l'avis et la note de la version d'avant, et doit être relue (`recit._ameliorer`).
   **Le plan** (`plan.py`) : 8 à 17 faits prouvés (12 pour « Et si ») ; une grande IA choisit les numéros qui forment UNE histoire et tiennent la promesse de l'accroche, le robot
   impose l'ordre des dates (jamais une année absente de la source ; un fait sans date suit celui qu'il prolonge) et écarte hypothèses, avis d'historiens périodes de plus de 60 ans et estimations données comme sûres (`hors_recit`) ; une année n'est gardée que si elle est ÉCRITE autour du fait (`faits.annee_ecrite`) ou à côté de l'événement qu'il nomme dans une autre page (`faits.dater`) ; un fait sans date est rangé d'après l'année donnée par l'IA, jamais dite (`plan._rang` ; une question à part, `plan._dater_pour_ranger`, date les faits dont la place n'est pas sûre : sans date, ou même année qu'un autre) ; après l'accroche, le récit commence tout de suite (pas de 2e phrase libre) ; l'IA écrit UNE phrase par case ; `imposer`
   compare chaque phrase à son fait (chiffre, nom, année), fait réécrire les fautives, sinon met la phrase du fait (3 au plus sans IA : au-delà, le texte attend).
   L'accroche préparée est posée mot pour mot ; une case sur deux ne dit pas l'année. Avec un plan, `prouver`, Wikidata et les ajouts par IA sont SAUTÉS (ils
   abîmaient des phrases justes) et `retablir` annule une retouche qui trahit le fait. Un fait critiqué par la porte est écarté du plan suivant (`ecartes`), sauf une étape clé. Changer la façon de faire le plan = augmenter `plan.VERSION` (les textes pas encore acceptés sont refaits). Un fait dont la source doute (« aurait », « selon la tradition ») ou précise le lieu (« plus précisément ») sans que le fait le garde est hors récit (`source_pas_sure`, `restriction_perdue`). Chaque nom promis par l'accroche a son fait (`faits.tenir_la_promesse`), cherché exprès ; un trajet introuvable (« de Delhi à Damas ») retire l'accroche. Le juge reçoit la phrase exacte de la source de chaque phrase (`recit._preuves_du_plan`).
   **La porte du texte** (`textes.py`) : le texte FINI est noté par une autre IA que l'auteur ; sous 8/10 ou avec une faute grave, il est corrigé puis rejugé,
   ensuite réécrit de zéro (avec un plan, c'est la SEULE relecture : `recit.ameliorer` est sauté) ; **aucune voix ni image sans texte accepté**. **La réserve** : `textes.yml` (toutes les 2 h, jamais pendant une vidéo) garde
   10 textes d'avance dans `docs/donnees/textes/`, 3 sujets commencés à la fois au plus ; `premier_coup` mesure la qualité (`textes.bilan`, et `textes.bilan_version` pour les règles actuelles seulement).
   Tant que 9 textes sur 10 ne sont pas bons du premier coup (relus aussi à la main), aucune nouveauté et pas de vidéo complète lancée par Claude.
5. **Voix** (`voix.py`, `qwen_voix.py` ; secours Chatterbox puis Kokoro) : prononciation (`prononciation.py`, `phonetique.py`,
   `romanisations.py`, dictionnaires d'abord), réécoute par Whisper, 3 prises au plus, jamais refaite après le dessin ;
   phrases réparties sur 3 machines (`voix.yml`, `voix_morceau.py`), et tout est dit ici si elles ne répondent pas.
6. **Réalisation** : `histoire.py` + `plans_histoire.py` + `cinema.py` (histoire), `explication.py` + `schemas.py` (Et si) ; les grandes
   scènes sont posées en dernier, sur le story-board prêt à dessiner seulement (`realisateur.pour_rendu` → `spectacle.appliquer`).
   **Porte 2** `verif_storyboard.py` : image décalée de la voix, phrase sans image… réparé sans IA.
7. **Avant le dessin** : règles vérifiées avec les vraies durées, images fixes regardées par l'IA.
8. **Dessin** (`realisateur.py`, `robot/rendu/`) : Chromium sans écran, image = fonction du temps SEULEMENT (jamais l'horloge ni
   `Math.random`), réparti sur 12 machines au plus (`rendu.yml`), à travail égal (`realisateur.COUT_SCENE`). **Une phrase = un morceau de vidéo** (`morceaux.py`) :
   une correction ne redessine que ses phrases.
9. **Montage et son** (`montage.py`, `sons.py` : -14 LUFS), **contrôle final** (`controle.py`, `equipe.py`), couverture, rangement
   dans une Release `v-<id>`, fiche dans `docs/donnees/file.json`.

**Aucune intervention de l'auteur, jamais d'abandon** (26/12) : un problème se CONTOURNE. Défaut grave après le montage : réparé tout seul
(`reparation.py`, 2 tours avec `video.rapide`), puis la vidéo est refaite une fois. IA épuisées : la création repart toute seule (14 fois au plus) ;
panne : nouvel essai 1 h après (2 fois). Ne jamais ajouter d'étape qui attend l'auteur.

## Contrôles (`robot/regles.py`)
- **FOND** (fait faux, date fausse, phrase cassée, image décalée, durée, texte non vérifié…) : réparé, sinon « à vérifier ».
- **AVIS** (`regles.AVIS` : présentation, ou contrôle qui s'est déjà trompé) : signalé, ne bloque JAMAIS. Un nouveau contrôle commence
  toujours là ou « à l'essai » (`liste_controle.EN_ESSAI`), et ne passe en FOND que s'il ne s'est jamais trompé sur les vraies vidéos.
- **Retirer une phrase** : uniquement par `protection.retirer` / `peut_retirer` (une phrase avec une date, un chiffre ou un nom demande une
  2e preuve). Ajouter / retirer : toujours `commun.inserer_phrase` / `commun.retirer_phrase` (ils décalent le story-board).
- La remarque de l'auteur (« Refaire ») est rappelée à chaque réécriture et gardée si la création attend les IA.
- « Refaire » garde tout et ne corrige que les passages fautifs (`refaire.py`, `defauts.py`) ; pire que l'ancienne = l'ancienne reste.
- Bouton « ✋ Fausse alerte » du site : 3 en 30 jours et le contrôle devient un simple avis.
- **Un défaut vu sur une vraie vidéo = une correction à la source + un test avec le vrai texte**, pas une couche de contrôle de plus.

## IA gratuites (`robot/ia.py`)
- Liste officielle des modèles lue à chaque passage ; grands modèles (`GRANDS`) pour écrire et vérifier ; vérificateur ≠ auteur.
- OVH (sans clé) refuse plus de 1 000 signes, consigne comprise : il ne reçoit que les demandes très courtes (`max_signes`, `ia.assez_court`).
- Fournisseur saturé à la minute : on passe au suivant puis on revient ; limite du jour : modèle mis de côté ; ne jamais
  confondre les deux (messages « billing » de Groq et Gemini). Jamais de modèle « aiguilleur » ni de modèle qui ne sait
  pas écrire (`ia.aiguilleur`).
- Demande trop longue pour un modèle : ce sont les SOURCES qui rétrécissent (`ia.sources_utiles`), jamais le texte à juger. Dans une
  demande, les sources sont suivies de « TEXTE : » ou « TA VERSION PRÉCÉDENTE : » (`SUITE_DES_SOURCES`). Une IA qui dit n'avoir pas
  reçu le texte est ignorée (`recit.texte_pas_recu`).
- Groq, `gpt-oss`, réponse plafonnée : réflexion courte (`reasoning_effort: low`, `ia.PLACE_COMPTEE`), sinon la réponse revient vide.
- Pour savoir si on simule : `ia.simulation()` / `commun.simulation()` (GitHub pose `SIMULATION=0`).

## Données et licences
Cliopatria (CC BY 4.0, frontières par année ; secours historical-basemaps, GPL 3, jamais copié dans le dépôt), Natural Earth, NASA, Terrain Tiles,
GeoNames, Pleiades, Itiner-e, ORBIS, OpenHistoricalMap, Wikidata ; dessins game-icons (CC BY 3.0), Fluent Emoji (MIT), Noto animés
(CC BY 4.0) ; musiques CC0 / domaine public. Les fichiers `LICENCE*.md` à côté des données font foi. Données refaites par `outils/*.py`.
Dictionnaires et bibliothèques de dessins : Releases « dictionnaires » et « dessins » (tâches mensuelles).

## Site et tâches
- Site : `docs/index.html` (GitHub Pages, une seule page, téléphone d'abord). Onglets : Sujets, Vidéos, Créer, Plus. Les boutons
  lancent `commande.yml` (`robot/commande.py`) ou `creer.yml`. Un réglage ajouté au site doit aussi l'être dans `commande.appliquer_reglages`.
- L'aperçu animé (`docs/apercu.html`, `docs/rendu/`) est recopié par `apercu.yml` : ne pas modifier `docs/rendu/` à la main.
- Tâches : `creer`, `rendu`, `voix`, `gemma`, `textes`, `garde` (15 min), `metronome` (relance les autres, GitHub saute des horaires), `stats`, `sante` et `essai` (nuit),
  `tests`, `secrets` (gitleaks), `commande`, `apercu`, et à la main `musiques`, `voix-essai`.
- Buffer est appelé UNE fois, AVANT `depot.enregistrer` (qui peut se répéter) : sinon double publication.
- Cartes « 3d » et « maquettes » (`video.histoire_rendu`) : gardées en réserve à la demande de l'auteur, `planches` est le style en service.
- Impossible depuis une session Claude : écrire les secrets, activer Pages, supprimer une Release ou pousser une étiquette ;
  Wikipédia et Commons y répondent souvent 429 (cela marche sur GitHub). GitHub : `gh api` (REST) seulement.

## Avant d'envoyer
1. `python outils/tests_rapides.py 4` (~3 min, sans réseau ni IA) : TOUT doit passer, surtout les vraies vidéos rejouées
   (`test_banc_histoire`, `test_portes_20_12`, `test_recit`, `test_defauts_r6`, `test_liste_controle`, `test_tri_controles`).
   Changement voulu du dessin : `REFAIRE_REFERENCES=1 python -m unittest tests.test_references_publiques`, puis regarder les images.
2. `ruff check --select F,E9 robot tests` ; site ouvert à 400 et 1300 px sans erreur.
3. Essai complet sans IA : `SIMULATION=1 python -m robot.principal --format et_si --libre "Essai"`, puis OBLIGATOIREMENT
   `git checkout docs/ && git clean -fd docs/miniatures docs/donnees` (sinon une fausse vidéo part sur le site).
4. Commit en français, `git add` des seuls fichiers voulus, envoi sur `main` ; pas de pull request sauf demande.
