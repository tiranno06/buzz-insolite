# Sons de la chaîne (tous utilisables sur une chaîne payée)
- `woosh.wav`, `dun_dun.wav` : fabriqués par jt-auto (outils_sons/fabriquer_sons.py) à partir de VSCO 2 Community Edition
  (Versilian Studios, licence CC0).
- `ding.wav` : synthèse sonore (trois notes pures, ffmpeg).
- `musique/*.mp3` : boucles instrumentales générées par jt-auto avec ACE-Step (licence Apache 2.0), sans échantillon protégé.
- `voix/bernard.wav` : 14 s de « Cinq semaines en ballon » (Jules Verne) lu par Bernard pour LibriVox (enregistrement du domaine
  public, https://librivox.org). Sert de modèle à la voix d'homme Chatterbox (Resemble AI, licence MIT).
- `musique/*_ov_*.mp3` : musiques sous licence **CC0 (domaine public)**, surtout de **Freesound**, trouvées par **Openverse**
  (moteur de médias libres de la fondation WordPress) : usage commercial et montage permis sans obligation de crédit. Titre,
  auteur, page d'origine, ambiance et tempo de chacune : `musique/catalogue.json` (`robot/musiques.py`, workflow « Musiques libres »).
- `voix/narrateur.wav`, `voix/narratrice.wav` (04/12) : voix INVENTÉES par la chaîne, décrites par des mots (« narrateur
  français, voix grave et chaleureuse… ») et fabriquées par Qwen3-TTS 1.7B VoiceDesign (Alibaba Qwen, Apache 2.0), comme le
  fait l'application Voicebox (MIT) ; elles n'imitent personne. Texte lu dans `voix/references.json`.
- `voix/auteur.enc` (facultatif) : la voix de l'auteur, CHIFFRÉE (clé dans le secret `VOIX_CLE`) : le dépôt est public, une
  voix en clair pourrait être copiée par n'importe qui.
