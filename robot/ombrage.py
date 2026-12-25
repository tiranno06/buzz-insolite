"""Relief ombré sous les frontières des cartes d'histoire (12/12, idée n° 8 de la recherche sur les niches, d'après MapPie).

Hauteurs : Terrain Tiles d'AWS Open Data (Terrarium, déjà utilisées par robot/relief.py ; données publiques, crédit Mapzen).
On assemble les tuiles qui couvrent le cadre de la vidéo (6 tuiles de large au plus), on calcule l'ombre des montagnes
(soleil au nord-ouest, à 45°), et on renvoie une image PNG transparente (ombres sombres, versants éclairés clairs, mer
invisible) posée par moteur.js au-dessus de la Terre vue du ciel : montagnes, plateaux et vallées se lisent d'un coup d'œil.
Téléchargé seulement sur GitHub (ou DONNEES_REELLES=1) : les tests restent sans réseau.
"""
import base64
import io
import math
import os
import urllib.request

from .commun import ROBOT_UA
from .relief import TUILE

LARGEUR_MAX = 6          # tuiles
CREDIT = "Relief : Terrain Tiles (AWS, Mapzen)"


def actif():
    return bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("DONNEES_REELLES"))


def _tuiles(cadre, fin=False):
    lon0, lat0, lon1, lat1 = cadre
    for z in range(9 if fin else 7, 2, -1):
        n = 2 ** z
        x0 = int((lon0 + 180) / 360 * n)
        x1 = int((lon1 + 180) / 360 * n)
        def ty(lat):
            lat = max(-84, min(84, lat))
            return int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
        y0, y1 = ty(lat1), ty(lat0)
        if x1 - x0 + 1 <= LARGEUR_MAX + 2 * fin and y1 - y0 + 1 <= LARGEUR_MAX * 2:
            return z, max(0, x0), min(n - 1, x1), max(0, y0), min(n - 1, y1)
    return None


def ombre(h, pixel_m=1000.0, soleil_az=315.0, soleil_haut=45.0, exageration=12.0):
    """Ombrage classique (Horn) d'une grille de hauteurs numpy → valeurs 0 (ombre) à 1 (éclairé)."""
    import numpy as np
    k = np.ones(3) / 3                                       # léger lissage : on veut les massifs, pas le grain
    h = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 1, h)
    h = np.apply_along_axis(lambda c: np.convolve(c, k, "same"), 0, h)
    gy, gx = np.gradient(h * exageration / pixel_m)
    pente = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(gy, -gx)                               # (lignes vers le sud : soleil au nord-ouest)
    az, alt = math.radians(360 - soleil_az + 90), math.radians(soleil_haut)
    v = np.sin(alt) * np.sin(pente) + np.cos(alt) * np.cos(pente) * np.cos(az - aspect)
    return np.clip(v, 0, 1)


def image(h, terre, pixel_m=1000.0):
    """PNG transparent : ombre sombre, lumière claire, plaine et mer presque invisibles."""
    import numpy as np
    from PIL import Image
    v = ombre(h, pixel_m)
    ecart = v - np.median(v[terre]) if terre.any() else v - 0.7
    alpha = np.clip(np.abs(ecart) * 2.2, 0, 0.75) * terre
    gris = np.where(ecart < 0, 0, 255).astype("uint8")
    rgba = np.dstack([gris, gris, gris, (alpha * 255).astype("uint8")])
    img = Image.fromarray(rgba, "RGBA")
    if img.width > 1024:
        img = img.resize((1024, max(1, round(img.height * 1024 / img.width))))
    tampon = io.BytesIO()
    img.save(tampon, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(tampon.getvalue()).decode()


HAUTEUR_MAX_M = 6500.0


def hauteurs(h, maxi=1024):
    """(22/12, nuit vue de l'espace) les VRAIES hauteurs en image grise : racine de la hauteur (les collines restent fines),
    mer = 0 ; relue par spectacle.js (creerEspace), qui en fait un vrai relief."""
    import numpy as np
    from PIL import Image
    v = np.sqrt(np.clip(h, 0, HAUTEUR_MAX_M) / HAUTEUR_MAX_M) * 255
    img = Image.fromarray(v.astype("uint8"), "L")
    if max(img.size) > maxi:
        k = maxi / max(img.size)
        img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)
    tampon = io.BytesIO()
    img.save(tampon, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(tampon.getvalue()).decode()


def calculer(cadre, lire=None, journal=print, relief=False, fin=False):
    """{data, boite (coordonnées « monde » 0-1 de moteur.js), credit} ou None ; relief=True : les hauteurs (carte de nuit) au
    lieu de l'ombre ; fin=True : gros plan sur une petite région (tuiles plus détaillées)."""
    t = _tuiles(cadre, fin) if cadre else None
    if not t:
        return None
    import numpy as np
    from PIL import Image
    z, x0, x1, y0, y1 = t

    def lire_web(z, x, y):
        req = urllib.request.Request(TUILE.format(z=z, x=x, y=y), headers={"User-Agent": ROBOT_UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            return Image.open(io.BytesIO(r.read())).convert("RGB")
    lire = lire or lire_web
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex:                        # (25/12) tuiles téléchargées ensemble, pas une par une
        tuiles = dict(ex.map(lambda q: (q, lire(z, *q)), [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]))
    lignes = []
    for y in range(y0, y1 + 1):
        ligne = []
        for x in range(x0, x1 + 1):
            px = np.asarray(tuiles[(x, y)], dtype="float32")
            ligne.append(px[..., 0] * 256 + px[..., 1] + px[..., 2] / 256 - 32768)
        lignes.append(np.hstack(ligne))
    h = np.vstack(lignes)
    n = 2 ** z
    journal(f"  ⛰️ relief ombré : {x1 - x0 + 1} × {y1 - y0 + 1} tuiles (niveau {z})")
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y0 + y1 + 1) / 2 / n))))
    pixel_m = 40075016 / (256 * n) * math.cos(math.radians(lat))
    donnees = dict(hauteur=hauteurs(h, 1400 if fin else 1024)) if relief else dict(data=image(h, h > 0, pixel_m))
    return dict(donnees, boite=[x0 / n, y0 / n, (x1 + 1) / n, (y1 + 1) / n], credit=CREDIT)
