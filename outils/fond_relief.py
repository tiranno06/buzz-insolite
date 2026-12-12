"""Fabrique le fond « relief » des cartes de l'Histoire et la texture du globe d'ouverture (12/12, recherche d'outils).

Source : Natural Earth, « Cross Blended Hypso with Shaded Relief and Water » 1:50m (HYP_50M_SR_W, DOMAINE PUBLIC,
https://www.naturalearthdata.com/downloads/50m-raster-data/50m-cross-blend-hypso/). Image du monde en projection
équirectangulaire (10 800 × 5 400 px) → tuiles Web Mercator (niveaux 0 à 5, 256 px, JPEG) dans robot/rendu/fonds/relief/
et texture du globe (4 096 × 2 048 px) dans robot/rendu/fonds/globe.jpg.

    python outils/fond_relief.py HYP_50M_SR_W.tif
"""
import math
import os
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SORTIE = os.path.join(RACINE, "robot", "rendu", "fonds")


def main(source, zmax=5):
    im = Image.open(source).convert("RGB")
    a = np.asarray(im)
    h, w, _ = a.shape
    os.makedirs(SORTIE, exist_ok=True)
    im.resize((4096, 2048), Image.LANCZOS).save(os.path.join(SORTIE, "globe.jpg"), quality=86)
    for z in range(0, zmax + 1):
        n = 2 ** z
        for ty in range(n):
            py = (ty * 256 + np.arange(256) + 0.5) / (256 * n)            # 0 en haut, 1 en bas (Mercator)
            lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * py))))
            rows = np.clip(((90 - lat) / 180 * h).astype(int), 0, h - 1)
            for tx in range(n):
                px = (tx * 256 + np.arange(256) + 0.5) / (256 * n)
                cols = np.clip((px * w).astype(int), 0, w - 1)
                tuile = a[rows[:, None], cols[None, :]]
                d = os.path.join(SORTIE, "relief", str(z), str(ty))
                os.makedirs(d, exist_ok=True)
                Image.fromarray(tuile).save(os.path.join(d, f"{tx}.jpg"), quality=82)
        print(f"niveau {z} : {n * n} tuiles")


if __name__ == "__main__":
    main(sys.argv[1])
