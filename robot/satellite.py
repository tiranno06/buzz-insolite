"""AVANT / APRÈS vu de l'espace avec de VRAIES images satellite (05/12, choix n° 3 de l'auteur).

Images Sentinel-2 du programme européen Copernicus : libres et gratuites, usage commercial compris, à condition d'écrire
« Contient des données Copernicus Sentinel modifiées (année) ». Elles sont lues sans clé ni compte dans le catalogue public
Earth Search (AWS Open Data) : seul le petit morceau utile (5,4 km × 9,6 km autour du lieu, 10 m par pixel) est téléchargé.

Pour une catastrophe (inondation, feu de forêt, séisme, éruption, glissement de terrain, grosse explosion) : la dernière image
SANS nuages d'avant l'événement et la plus récente d'après. La scène n'est ajoutée que si les deux images sont nettes (moins de
15 % de nuages sur le morceau, pas de bord de passage) ET si un vrai changement se voit ; sinon rien (jamais une image
trompeuse). Les deux images sont rangées DANS le storyboard (rendu sur plusieurs machines, aperçu du site).
"""
import base64
import io
import json
import re
import time
import urllib.request
from datetime import datetime, timedelta, timezone

from .commun import ROBOT_UA

STAC = "https://earth-search.aws.element84.com/v1/search"
LARGEUR, HAUTEUR = 540, 960                 # pixels de 10 m : 5,4 km × 9,6 km (format vertical de TikTok)
NUAGES_MAX = 0.15
CHANGEMENT_MIN = 0.02                       # part de l'image qui doit avoir changé pour que l'avant / après ait un sens
CATASTROPHE = re.compile(r"inond|crue|d[ée]bord|submerg|feux? de for[êe]t|incendie|hectares|br[ûu]l[ée]|s[ée]isme|tremblement|"
                         r"[ée]ruption|volcan|lave|glissement de terrain|coul[ée]e de boue|effondr|explosion|d[ée]vast|ravag|"
                         r"cyclone|ouragan|typhon|tornade|tsunami|flood|wildfire|earthquake|landslide", re.I)
SCL_NUAGES = (3, 8, 9, 10)                  # ombre de nuage, nuages moyens et épais, cirrus (classification Sentinel-2)


def _chercher(lat, lon, debut, fin, n=8):
    corps = {"collections": ["sentinel-2-l2a"], "intersects": {"type": "Point", "coordinates": [lon, lat]},
             "datetime": f"{debut:%Y-%m-%dT%H:%M:%SZ}/{fin:%Y-%m-%dT%H:%M:%SZ}", "limit": n,
             "query": {"eo:cloud_cover": {"lt": 40}}, "sortby": [{"field": "properties.datetime", "direction": "desc"}]}
    req = urllib.request.Request(STAC, data=json.dumps(corps).encode(), headers={"Content-Type": "application/json",
                                                                                 "User-Agent": ROBOT_UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r).get("features") or []


def _fenetre(href, lat, lon, largeur, hauteur, pas=10):
    """Le morceau de l'image (centré sur le lieu) lu directement dans le fichier en ligne, sans tout télécharger."""
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import Window
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_TIMEOUT="60"):
        with rasterio.open(href) as src:
            xs, ys = transform("EPSG:4326", src.crs, [lon], [lat])
            ligne, col = src.index(xs[0], ys[0])
            k = src.res[0] / pas                         # SCL : 20 m par pixel → fenêtre deux fois plus petite
            w, h = max(1, int(largeur / k)), max(1, int(hauteur / k))
            fen = Window(col - w // 2, ligne - h // 2, w, h)
            return src.read(window=fen, boundless=True, fill_value=0)


def qualite(item, lat, lon):
    """(image RGB, part de nuages, part de vide) d'une image du catalogue sur le morceau voulu."""
    import numpy as np
    rgb = _fenetre(item["assets"]["visual"]["href"], lat, lon, LARGEUR, HAUTEUR)
    vide = float(np.mean(np.all(rgb == 0, axis=0)))
    nuages = 0.0
    scl = (item.get("assets") or {}).get("scl")
    if scl:
        s = _fenetre(scl["href"], lat, lon, LARGEUR, HAUTEUR)[0]
        nuages = float(np.isin(s, SCL_NUAGES).mean())
    return rgb, nuages, vide


def _bonne(items, lat, lon, journal):
    for it in items:
        try:
            rgb, nuages, vide = qualite(it, lat, lon)
        except Exception as e:
            journal(f"  🛰️ image {it.get('id')} illisible : {str(e)[:80]}")
            continue
        if nuages <= NUAGES_MAX and vide <= 0.02:
            return it, rgb
    return None, None


def changement(a, b):
    """Part de l'image où la luminosité a nettement changé (eau, brûlé, effondré…), après égalisation des deux images."""
    import numpy as np
    la, lb = a.mean(axis=0).astype("float32"), b.mean(axis=0).astype("float32")
    la = (la - la.mean()) / (la.std() + 1e-6)
    lb = (lb - lb.mean()) / (lb.std() + 1e-6)
    return float((abs(la - lb) > 1.2).mean())


def _jpeg(rgb, bas, haut):
    import numpy as np
    from PIL import Image
    x = np.clip((rgb.astype("float32") - bas) / max(1.0, haut - bas), 0, 1) ** 0.85
    img = Image.fromarray((x.transpose(1, 2, 0) * 255).astype("uint8"))
    tampon = io.BytesIO()
    img.save(tampon, "JPEG", quality=80, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(tampon.getvalue()).decode()


def avant_apres(lat, lon, date_evenement=None, journal=print, now=None):
    """Les deux images (data URI) ou None. `date_evenement` : datetime (UTC) ; inconnue = il y a un jour et demi."""
    import numpy as np
    now = datetime.fromtimestamp(now or time.time(), timezone.utc)
    quand = date_evenement or (now - timedelta(hours=36))
    if quand.tzinfo is None:
        quand = quand.replace(tzinfo=timezone.utc)
    avant_items = _chercher(lat, lon, quand - timedelta(days=120), quand - timedelta(hours=6))
    apres_items = _chercher(lat, lon, quand + timedelta(hours=1), now)
    if not apres_items:
        journal("  🛰️ pas encore d'image satellite d'après l'événement (un passage tous les 2 à 5 jours)")
        return None
    av, rgb_av = _bonne(avant_items, lat, lon, journal)
    ap, rgb_ap = _bonne(apres_items, lat, lon, journal) if av else (None, None)
    if not av or not ap:
        journal("  🛰️ avant / après impossible : images couvertes de nuages ou incomplètes")
        return None
    part = changement(rgb_av, rgb_ap)
    if part < CHANGEMENT_MIN:
        journal(f"  🛰️ avant / après écarté : rien de visible depuis l'espace ({part:.1%} de l'image a changé)")
        return None
    tout = np.concatenate([rgb_av.reshape(3, -1), rgb_ap.reshape(3, -1)], axis=1)
    bas, haut = float(np.percentile(tout, 1)), float(np.percentile(tout, 99.3))   # même réglage pour les deux : comparables
    d_av, d_ap = av["properties"]["datetime"][:10], ap["properties"]["datetime"][:10]
    journal(f"  🛰️ avant / après Sentinel-2 : {d_av} → {d_ap} ({part:.1%} de l'image a changé)")
    return dict(avant=_jpeg(rgb_av, bas, haut), apres=_jpeg(rgb_ap, bas, haut), date_avant=d_av, date_apres=d_ap,
                changement=round(part, 3),
                credit=f"Contient des données Copernicus Sentinel modifiées ({d_ap[:4]}) · Earth Search")


def date_de(script):
    """Date de l'événement : celle de l'alerte officielle, sinon inconnue (None)."""
    d = (script.get("alerte") or {}).get("date")
    if d:
        try:
            x = datetime.fromisoformat(str(d).replace("Z", "+00:00"))
            return x if x.tzinfo else x.replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    return None


def chercher(script, lieu, journal=print):
    texte = " ".join([script.get("titre", ""), script.get("sujet_titre", "")] + [p.get("ecrit", "") for p in script.get("phrases") or []])
    al = script.get("alerte") or {}
    lat, lon = (al.get("lat"), al.get("lon")) if al.get("lat") is not None else ((lieu or {}).get("lat"), (lieu or {}).get("lon"))
    if lat is None or lon is None or not (al or CATASTROPHE.search(texte)):
        return None
    try:
        return avant_apres(float(lat), float(lon), date_de(script), journal)
    except Exception as e:
        journal(f"  🛰️ avant / après impossible : {str(e)[:100]}")
        return None


APRES_COUP = re.compile(r"d[ée]g[âa]ts|d[ée]bord|d[ée]truit|ravag|d[ée]vast|inond|submerg|br[ûu]l|hectares|effondr|sinistr|bilan|"
                        r"paysage|vu du ciel|images satellite|zone touch[ée]e|quartiers?|village", re.I)


def appliquer(sb, anim, script, debuts, total):
    """Ajoute la scène « avant / après » (plein écran, 4 à 7 s) sur la phrase qui parle des dégâts, sans gêner un encadré.
    Jamais sur l'accroche (phrase 0) ni sur la question finale."""
    d = anim.get("satellite")
    if not d or not debuts:
        return False
    phrases = script.get("phrases") or []
    n = len(phrases)
    autres = [(s["debut"], s["fin"]) for s in sb.get("scenes") or [] if s.get("type") not in ("carte", "3d", "photo", "fond", "suite")]
    candidates = [i for i in range(1, n - 1) if APRES_COUP.search(phrases[i].get("ecrit", ""))] or list(range(max(1, n // 2), n - 1))
    for i in candidates:
        a = debuts[i]
        b = min(a + 7.0, max(a + 4.0, debuts[i + 1] if i + 1 < len(debuts) else total))
        if b > total - 2 or any(x < b and a < y for x, y in autres):
            continue
        sb["scenes"].append(dict(type="satellite", debut=round(a, 3), fin=round(b, 3), avant=d["avant"], apres=d["apres"],
                                 date_avant=d["date_avant"], date_apres=d["date_apres"], credit=d["credit"],
                                 **{k: d[k] for k in ("texte_avant", "texte_apres") if d.get(k)}))
        sb["scenes"].sort(key=lambda s: s["debut"])
        return True
    return False
