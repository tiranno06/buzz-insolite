"""VRAI relief du lieu dans la reconstitution 3D (05/12, choix n° 4 de l'auteur).

Les hauteurs viennent des « Terrain Tiles » d'AWS Open Data (Mapzen, format Terrarium : la hauteur est codée dans la couleur
de chaque pixel ; sources publiques SRTM, GMTED, 3DEP… ; libres, usage commercial compris, crédit « Terrain Tiles : Mapzen,
AWS Open Data »). Pour un décor de nature (montagne, forêt, campagne, ferme, désert, rivière), une grille de 65 × 65 hauteurs
couvre 1,6 km autour du lieu ; le moteur 3D en fait un sol qui monte et descend comme le vrai terrain. La bande où se joue
l'action (la route, le sentier) reste plate : jamais un véhicule qui flotte ou s'enfonce. Un terrain presque plat (moins de
12 m d'écart) n'ajoute rien : pas de relief.
"""
import io
import math
import os
import urllib.request

from .commun import ROBOT_UA

TUILE = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
ZOOM = 13                        # ~19 m par pixel à l'équateur : bien assez pour une grille de 25 m
TAILLE_M = 1600                  # côté du carré couvert (mètres), comme le sol de la scène 3D
N = 65                           # points par côté (64 carreaux de 25 m)
ECART_MIN = 12.0                 # en dessous : terrain plat, rien n'est ajouté
DECORS = ("montagne", "foret", "campagne", "ferme", "desert", "riviere")
CREDIT = "Relief : Terrain Tiles (Mapzen, AWS Open Data)"


def _tuile_xy(lat, lon, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def _lire_tuile(z, x, y, cache):
    cle = (z, x, y)
    if cle not in cache:
        from PIL import Image
        req = urllib.request.Request(TUILE.format(z=z, x=x, y=y), headers={"User-Agent": ROBOT_UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            img = Image.open(io.BytesIO(r.read())).convert("RGB")
        cache[cle] = img.load()
    return cache[cle]


def hauteur_terrarium(rouge, vert, bleu):
    """La hauteur (mètres) codée dans un pixel Terrarium."""
    return rouge * 256 + vert + bleu / 256 - 32768


def grille(lat, lon, lire=None):
    """Grille N × N des hauteurs (mètres, ligne 0 = nord) autour du lieu. `lire(z, x, y)` → pixels (pour les tests)."""
    cache = {}
    lire = lire or (lambda z, x, y: _lire_tuile(z, x, y, cache))
    m_lat = 111320.0
    m_lon = 111320.0 * max(0.05, math.cos(math.radians(lat)))
    out = []
    for i in range(N):
        dz = (i / (N - 1) - 0.5) * TAILLE_M          # nord → sud
        ligne = []
        for j in range(N):
            dx = (j / (N - 1) - 0.5) * TAILLE_M      # ouest → est
            fx, fy = _tuile_xy(lat - dz / m_lat, lon + dx / m_lon, ZOOM)
            tx, ty = int(fx), int(fy)
            px = lire(ZOOM, tx, ty)
            u, v = min(255, int((fx - tx) * 256)), min(255, int((fy - ty) * 256))
            ligne.append(hauteur_terrarium(*px[u, v][:3]))
        out.append(ligne)
    return out


def preparer(h):
    """Hauteurs relatives au centre (l'action est à 0 m), arrondies au demi-mètre. None si le terrain est presque plat."""
    plat = [x for l in h for x in l]
    if max(plat) - min(plat) < ECART_MIN:
        return None
    c = h[N // 2][N // 2]
    return dict(taille=TAILLE_M, n=N, h=[round((x - c) * 2) / 2 for l in h for x in l],
                ecart=round(max(plat) - min(plat)), credit=CREDIT)


def chercher(lat, lon, journal=print):
    if lat is None or lon is None:
        return None
    try:
        r = preparer(grille(float(lat), float(lon)))
        journal(f"  ⛰️ vrai relief : {r['ecart']} m d'écart sur 1,6 km" if r else "  ⛰️ terrain presque plat : pas de relief")
        return r
    except Exception as e:
        journal(f"  ⛰️ relief impossible : {str(e)[:100]}")
        return None


def appliquer(sb, anim, scenes_3d=None):
    """Pose le relief rangé dans `anim["relief"]` sur chaque scène 3D d'un décor de nature."""
    r = anim.get("relief")
    if not r:
        return 0
    n = 0
    for s in sb.get("scenes") or []:
        if s.get("type") in ("3d", "suite") and s.get("decor") in DECORS and not s.get("reel"):
            s["relief"] = r
            if CREDIT not in (s.get("mention") or ""):
                s["mention"] = ((s.get("mention") or "") + " · " + CREDIT).strip(" ·")
            n += 1
    return n


def faut_il(anim, sb):
    return any(s.get("type") == "3d" and s.get("decor") in DECORS for s in sb.get("scenes") or []) and bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("DONNEES_REELLES"))
