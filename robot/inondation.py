"""« Et si la glace fondait ? » : la carte des côtes noyées, calculée d'après les vraies hauteurs du terrain (12/12, idée n° 11
de la recherche sur les niches).

Hauteurs : Terrain Tiles d'AWS Open Data (Terrarium, comme robot/relief.py). Montées de la mer (ordres de grandeur publiés,
USGS / GIEC, repris par Wikipédia) : glace du Groenland ≈ 7 m, de l'Antarctique ≈ 58 m, toute la glace ≈ 70 m.
- `article(titre)` : ces chiffres donnés aux IA comme un article (rien d'inventé par l'IA) ;
- `chercher(script)` : deux images AVANT / APRÈS d'une région côtière (terres en relief, mer bleue ; APRÈS = tout ce qui
  est plus bas que la nouvelle mer devient de la mer), au même format que l'avant / après satellite (satellite.appliquer
  la pose sur la phrase qui parle des terres submergées ; moteur.js : scène `satellite` avec ses textes AVANT / APRÈS).
Téléchargé seulement sur GitHub (ou DONNEES_REELLES=1).
"""
import base64
import io
import math
import os
import re
import urllib.request

from .commun import ROBOT_UA
from .relief import TUILE

MONTEES = {"groenland": (7, "la glace du Groenland"), "antarctique": (58, "la glace de l'Antarctique"),
           "toute": (70, "toute la glace de la Terre")}
REGION = dict(nom="Pays-Bas, Belgique et nord de la France", z=7, x=(63, 67), y=(41, 44))   # ~ -2° à 9° E, 48° à 54° N
CREDIT = "Hauteurs : Terrain Tiles (AWS, Mapzen) · calcul Curieuse Terre"
GLACE = re.compile(r"glace|banquise|inlandsis|calotte|niveau de la mer|mont[ée]e des eaux|fondai", re.I)


def montee(titre):
    t = str(titre or "").lower()
    if not GLACE.search(t):
        return None
    if "groenland" in t:
        return MONTEES["groenland"]
    if "antarctique" in t:
        return MONTEES["antarctique"]
    return MONTEES["toute"]


def article(titre):
    m = montee(titre)
    if not m:
        return None
    texte = (f"Si {m[1]} fondait, le niveau des océans monterait d'environ {m[0]} mètres (ordre de grandeur publié par l'USGS "
             f"et le GIEC). Pour comparer : glace du Groenland, environ 7 mètres ; glace de l'Antarctique, environ 58 mètres ; "
             f"toute la glace de la Terre, environ 70 mètres. Une fonte complète prendrait des siècles à des millénaires. "
             f"Calcul fait sur les vraies hauteurs du terrain : avec {m[0]} mètres de plus, une grande partie des "
             f"{REGION['nom']} serait sous l'eau.")
    return dict(titre=f"Montée de la mer : {m[1]}", media="Calcul (hauteurs du terrain)", texte=texte, resume=texte[:300],
                lien="https://www.usgs.gov/", officiel=True)


def _lire(z, x, y):
    from PIL import Image
    req = urllib.request.Request(TUILE.format(z=z, x=x, y=y), headers={"User-Agent": ROBOT_UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return Image.open(io.BytesIO(r.read())).convert("RGB")


def hauteurs(region=REGION, lire=None):
    import numpy as np
    lire = lire or _lire
    z = region["z"]
    lignes = []
    for y in range(region["y"][0], region["y"][1] + 1):
        ligne = []
        for x in range(region["x"][0], region["x"][1] + 1):
            px = np.asarray(lire(z, x, y), dtype="float32")
            ligne.append(px[..., 0] * 256 + px[..., 1] + px[..., 2] / 256 - 32768)
        lignes.append(np.hstack(ligne))
    return np.vstack(lignes)


def colorier(h, mer=0.0):
    """Image RGB : mer bleue, terres du vert (plaines) au brun (montagnes), éclairées par un petit ombrage."""
    import numpy as np
    from .ombrage import ombre
    eau = h <= mer
    t = np.clip((h - mer) / 600.0, 0, 1)[..., None]
    plaine, haut = np.array([86, 140, 72], "float32"), np.array([170, 140, 100], "float32")
    terre = plaine * (1 - t) + haut * t
    lum = (0.75 + 0.5 * (ombre(h, 300.0) - 0.7))[..., None]
    terre = np.clip(terre * lum, 0, 255)
    prof = np.clip((mer - h) / 80.0, 0, 1)[..., None]
    bleu = np.array([70, 150, 210], "float32") * (1 - prof) + np.array([18, 52, 110], "float32") * prof
    return np.where(eau[..., None], bleu, terre).astype("uint8")


def _jpeg(rgb):
    from PIL import Image
    img = Image.fromarray(rgb, "RGB")
    if img.width > 1100:
        img = img.resize((1100, round(img.height * 1100 / img.width)))
    b = io.BytesIO()
    img.save(b, "JPEG", quality=84)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def avant_apres(metres, region=REGION, lire=None):
    import numpy as np
    h = hauteurs(region, lire)
    noye = float(np.mean((h > 0) & (h <= metres)) / max(1e-6, np.mean(h > 0)))
    return dict(avant=_jpeg(colorier(h, 0.0)), apres=_jpeg(colorier(h, float(metres))), texte_avant="AVANT · aujourd'hui",
                texte_apres=f"APRÈS · mer + {metres} m", credit=CREDIT, part_noyee=round(noye, 3),
                date_avant="", date_apres="")


def chercher(script, journal=print):
    """Avant / après pour un sujet de glace qui fond (GitHub seulement), sinon None."""
    if not (os.environ.get("GITHUB_ACTIONS") or os.environ.get("DONNEES_REELLES")):
        return None
    m = montee(" ".join(str(script.get(k) or "") for k in ("sujet_titre", "titre")))
    if not m:
        return None
    try:
        d = avant_apres(m[0])
        journal(f"  🌊 côtes noyées : mer + {m[0]} m → {d['part_noyee']:.0%} des terres de la région sous l'eau")
        return d
    except Exception as e:
        journal(f"  🌊 carte des côtes noyées impossible ({str(e)[:80]})")
        return None


def _tuile(lon, lat, z):
    n = 2 ** z
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
