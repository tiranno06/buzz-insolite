#!/usr/bin/env bash
# (18/12) Collection COMPLÈTE des emojis animés de Google (Noto Emoji Animation, Lottie, CC BY 4.0), rangée dans la
# Release « dessins » du dépôt : ajoutée à robot/rendu/emoji_animes (le dépôt n'en garde que 88), puis index.json refait.
# Sans accès : on garde les 88 du dépôt (rien ne casse).
set -u
CACHE="$HOME/.cache/buzz-emojis-animes"
mkdir -p "$CACHE"
if [ ! -s "$CACHE/noto-emoji-animes.zip" ]; then
  curl -sSL --retry 3 -m 180 -o "$CACHE/noto-emoji-animes.zip" \
    "https://github.com/${GITHUB_REPOSITORY:-tiranno06/buzz-insolite}/releases/download/dessins/noto-emoji-animes.zip" || rm -f "$CACHE/noto-emoji-animes.zip"
fi
if [ -s "$CACHE/noto-emoji-animes.zip" ]; then
  unzip -qo "$CACHE/noto-emoji-animes.zip" -d robot/rendu/emoji_animes && \
  python3 -c "import os,json; d='robot/rendu/emoji_animes'; json.dump(sorted(f[:-5] for f in os.listdir(d) if f.endswith('.json') and f!='index.json'), open(d+'/index.json','w'))" && \
  echo "emojis animés : $(ls robot/rendu/emoji_animes | grep -c json) fichiers"
else
  echo "emojis animés : collection complète indisponible, les 88 du dépôt sont gardés"
fi
