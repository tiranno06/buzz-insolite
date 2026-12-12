"""Logos proposés pour la NOUVELLE identité de la chaîne (12/12 : « l'Histoire en cartes » + « Et si… ? »).
Un vrai globe (pays Natural Earth, domaine public, vus d'en haut) aux couleurs de la chaîne (bleu nuit, rouge, jaune).
python outils/logos_niches.py → docs/marque/logo-<nom>.png + docs/marque/logos-niches-apercu.png"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(ICI, "..", "docs", "marque")
NOIR_P = os.path.join(ICI, "..", "polices", "Poppins-Black.ttf")
GRAS = os.path.join(ICI, "..", "polices", "Poppins-Bold.ttf")
T = 1080
NUIT, NUIT2 = (12, 20, 40), (26, 40, 72)
ROUGE, JAUNE, BLANC, NOIR = (232, 50, 63), (255, 214, 0), (255, 255, 255), (10, 12, 20)


def masque_terres(l=2048):
    """Les terres en équirectangulaire (l × l/2) : 1 = terre."""
    with open(os.path.join(ICI, "..", "robot", "rendu", "geo", "pays.geojson"), encoding="utf-8") as f:
        g = json.load(f)
    im = Image.new("L", (l, l // 2), 0)
    d = ImageDraw.Draw(im)
    xy = lambda p: ((p[0] + 180) / 360 * l, (90 - p[1]) / 180 * (l // 2))
    for ft in g["features"]:
        geo = ft["geometry"]
        polys = [geo["coordinates"]] if geo["type"] == "Polygon" else geo["coordinates"]
        for poly in polys:
            d.polygon([xy(p) for p in poly[0]], fill=255)
            for trou in poly[1:]:
                d.polygon([xy(p) for p in trou], fill=0)
    return np.array(im) > 127


TERRES = None


def globe(taille, lon0, lat0, terre, mer, contour=None, grille=None):
    """Image RGBA d'un globe vu d'en haut (projection orthographique), centré sur lon0 / lat0."""
    global TERRES
    if TERRES is None:
        TERRES = masque_terres()
    h, l = TERRES.shape
    r = taille / 2
    y, x = np.mgrid[0:taille, 0:taille]
    X, Y = (x - r + 0.5) / r, (r - y - 0.5) / r
    rho = np.sqrt(X ** 2 + Y ** 2)
    dedans = rho <= 1
    c = np.arcsin(np.clip(rho, 0, 1))
    phi0, l0 = math.radians(lat0), math.radians(lon0)
    with np.errstate(invalid="ignore", divide="ignore"):
        lat = np.arcsin(np.cos(c) * math.sin(phi0) + np.where(rho > 0, Y * np.sin(c) * math.cos(phi0) / rho, 0))
        lon = l0 + np.arctan2(X * np.sin(c), rho * np.cos(c) * math.cos(phi0) - Y * np.sin(c) * math.sin(phi0))
    lon = (np.degrees(lon) + 180) % 360 - 180
    lat = np.degrees(lat)
    px = np.clip(((lon + 180) / 360 * l).astype(int), 0, l - 1)
    py = np.clip(((90 - lat) / 180 * h).astype(int), 0, h - 1)
    est_terre = TERRES[py, px] & dedans
    out = np.zeros((taille, taille, 4), np.uint8)
    out[dedans] = (*mer, 255)
    out[est_terre] = (*terre, 255)
    if grille:                                       # méridiens et parallèles tous les 30°
        g = (np.abs((lat + 90) % 30 - 15) > 14.4) | (np.abs((lon + 180) % 30 - 15) > 14.5)
        out[g & dedans & ~est_terre] = (*grille, 255)
    ombre = np.clip(1.05 - 0.45 * np.sqrt((X + 0.35) ** 2 + (Y - 0.35) ** 2), 0.55, 1.0)   # lumière en haut à gauche
    out[..., :3] = (out[..., :3] * ombre[..., None]).astype(np.uint8)
    im = Image.fromarray(out, "RGBA")
    if contour:
        ImageDraw.Draw(im).ellipse([2, 2, taille - 3, taille - 3], outline=contour, width=max(6, taille // 60))
    return im


def fond():
    im = Image.new("RGB", (T, T))
    d = ImageDraw.Draw(im)
    for yy in range(T):
        a = yy / T
        d.line([(0, yy), (T, yy)], fill=tuple(int(NUIT2[i] * (1 - a) + NUIT[i] * a) for i in range(3)))
    return im


def texte(d, y, t, taille, coul, police=NOIR_P, contour=10):
    f = ImageFont.truetype(police, taille)
    w = d.textlength(t, font=f)
    d.text(((T - w) / 2, y), t, font=f, fill=coul, stroke_width=contour, stroke_fill=NOIR)


def poser(im, g, x, y):
    halo = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([x - 30, y - 30, x + g.width + 30, y + g.height + 30], fill=(255, 214, 0, 70))
    im.paste(halo.filter(ImageFilter.GaussianBlur(40)), (0, 0), halo.filter(ImageFilter.GaussianBlur(40)))
    im.paste(g, (x, y), g)


def logo_carte_blanche():
    im = fond()
    poser(im, globe(560, 30, 35, JAUNE, (30, 70, 140), contour=BLANC, grille=(60, 100, 170)), 260, 110)
    d = ImageDraw.Draw(im)
    texte(d, 690, "CARTE", 170, BLANC, contour=12)
    texte(d, 870, "BLANCHE", 108, JAUNE, contour=10)
    return im


def logo_atlas_fou():
    im = fond()
    poser(im, globe(600, 60, 25, ROUGE, (24, 52, 110), contour=JAUNE, grille=(48, 80, 150)), 240, 90)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(NOIR_P, 300)
    d.text((700, 40), "?", font=f, fill=JAUNE, stroke_width=14, stroke_fill=NOIR)
    texte(d, 700, "L'ATLAS", 150, BLANC, contour=12)
    texte(d, 870, "FOU", 120, JAUNE, contour=10)
    return im


def logo_planete_curieuse():
    im = fond()
    poser(im, globe(620, -20, 20, (70, 200, 120), (30, 80, 170), contour=BLANC, grille=(60, 110, 190)), 230, 90)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(NOIR_P, 420)
    w = d.textlength("?", font=f)
    d.text(((T - w) / 2, 60), "?", font=f, fill=JAUNE, stroke_width=16, stroke_fill=NOIR)
    texte(d, 730, "PLANÈTE", 130, BLANC, contour=11)
    texte(d, 880, "CURIEUSE", 100, JAUNE, contour=9)
    return im


def logo_mappemonde():
    im = Image.new("RGB", (T, T), ROUGE)
    d = ImageDraw.Draw(im)
    poser(im, globe(640, 100, 30, JAUNE, NUIT2, contour=BLANC, grille=(50, 70, 110)), 220, 70)
    d = ImageDraw.Draw(im)
    texte(d, 730, "MAPPEMONDE", 112, BLANC, contour=10)
    texte(d, 870, "EXPRESS", 104, JAUNE, contour=10)
    return im


def loupe(im, cx, cy, r, epaisseur=30):
    """Loupe jaune (la curiosité) : anneau + manche, contour noir."""
    d = ImageDraw.Draw(im)
    ang = math.radians(45)
    x1, y1 = cx + r * math.cos(ang), cy + r * math.sin(ang)
    x2, y2 = cx + (r + r * 0.95) * math.cos(ang), cy + (r + r * 0.95) * math.sin(ang)
    d.line([(x1, y1), (x2, y2)], fill=NOIR, width=epaisseur * 2 + 16)
    d.line([(x1, y1), (x2, y2)], fill=JAUNE, width=epaisseur * 2)
    d.ellipse([cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8], outline=NOIR, width=epaisseur + 16)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=JAUNE, width=epaisseur)


def icone_curieuse_terre(taille=T):
    """Sans texte (icône du site, petite taille) : le globe vu à travers la loupe."""
    im = fond().resize((taille, taille))
    k = taille / T
    g = globe(int(640 * k), 10, 30, (70, 200, 120), (30, 80, 170), grille=(60, 110, 190))
    poser(im, g, int(170 * k), int(150 * k))
    loupe(im, int(490 * k), int(470 * k), int(330 * k), max(8, int(46 * k)))
    return im


def logo_curieuse_terre():
    """Choix de l'auteur du 12/12 : « Curieuse Terre »."""
    im = fond()
    poser(im, globe(560, 10, 30, (70, 200, 120), (30, 80, 170), grille=(60, 110, 190)), 230, 70)
    loupe(im, 510, 350, 300, 40)
    d = ImageDraw.Draw(im)
    texte(d, 730, "CURIEUSE", 150, JAUNE, contour=12)
    texte(d, 890, "TERRE", 120, BLANC, contour=10)
    return im


LOGOS = {"curieuse-terre": ("Curieuse Terre", logo_curieuse_terre), "carte-blanche": ("Carte Blanche", logo_carte_blanche), "atlas-fou": ("L'Atlas Fou", logo_atlas_fou),
         "planete-curieuse": ("Planète Curieuse", logo_planete_curieuse), "mappemonde": ("Mappemonde Express", logo_mappemonde)}


def apercu(ims):
    """Planche : chaque logo coupé en rond comme sur TikTok, avec son nom."""
    n = len(ims)
    planche = Image.new("RGB", (n * 400 + 80, 470), (240, 240, 240))
    d = ImageDraw.Draw(planche)
    f = ImageFont.truetype(GRAS, 30)
    for k, (nom, im) in enumerate(ims):
        petit = im.resize((360, 360), Image.LANCZOS)
        m = Image.new("L", (360, 360), 0)
        ImageDraw.Draw(m).ellipse([0, 0, 359, 359], fill=255)
        planche.paste(petit, (40 + k * 400, 30), m)
        t = f"{k + 1}. {nom}"
        w = d.textlength(t, font=f)
        d.text((40 + k * 400 + 180 - w / 2, 410), t, font=f, fill=NOIR)
    return planche


if __name__ == "__main__":
    os.makedirs(SORTIE, exist_ok=True)
    faits = []
    for cle, (nom, fabrique) in LOGOS.items():
        im = fabrique()
        im.save(os.path.join(SORTIE, f"logo-{cle}.png"))
        faits.append((nom, im))
    apercu(faits).save(os.path.join(SORTIE, "logos-niches-apercu.png"))
    # icônes du site (12/12 : « Curieuse Terre ») : globe + loupe, sans texte (illisible en petit)
    site = os.path.join(ICI, "..", "docs")
    ico = icone_curieuse_terre(1024)
    for nom, t in (("logo-192.png", 192), ("logo-512.png", 512), ("logo-apple.png", 180)):
        ico.resize((t, t), Image.LANCZOS).save(os.path.join(site, nom))
    m = Image.new("RGB", (512, 512), NUIT)          # « maskable » : marge de sécurité autour (Android rogne en rond)
    m.paste(ico.resize((410, 410), Image.LANCZOS), (51, 51))
    m.save(os.path.join(site, "logo-512-maskable.png"))
    print("logos :", ", ".join(LOGOS))
