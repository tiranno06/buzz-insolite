"""Frontières du monde à une ÉPOQUE donnée (12/12, niche « l'Histoire en cartes », choix de l'auteur).

Données : historical-basemaps d'André Ourednik (https://github.com/aourednik/historical-basemaps, licence GPL 3 : usage libre,
commercial compris) — 54 cartes du monde de -123000 à 2010, un fichier GeoJSON par année, chaque territoire avec son NOM
d'époque (« Mongol Empire », « Austro-Hungarian Empire »…). Comme Grammalecte, les fichiers ne sont PAS copiés dans le dépôt :
ils sont téléchargés au moment de fabriquer (cache `~/.cache/buzz-frontieres`, creer.yml) ; crédit dans la vidéo (`CREDIT`).

- `annees()` : les années disponibles ; `annee_proche(a)` : la carte la plus proche (jamais une carte d'après pour un fait
  d'avant, sauf si rien n'existe avant) ;
- `noms(a)` : les noms de territoires de cette carte (donnés à l'IA, qui choisit dedans : jamais un nom inventé) ;
- `formes(a, noms)` : les géométries ALLÉGÉES (quelques centaines de points) à poser dans le storyboard.
"""
import json
import math
import os
import urllib.request

BASE = "https://raw.githubusercontent.com/aourednik/historical-basemaps/master"
CACHE = os.environ.get("FRONTIERES_DIR") or os.path.expanduser("~/.cache/buzz-frontieres")
CREDIT = "Frontières historiques : historical-basemaps (A. Ourednik, GPL 3)"
# années connues (index.json du 12/12) : servent quand l'index ne peut pas être lu
ANNEES = [-123000, -10000, -8000, -5000, -4000, -3000, -2000, -1500, -1000, -700, -500, -400, -323, -300, -200, -100, -1,
          100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1279, 1300, 1400, 1492, 1500, 1530, 1600, 1650,
          1700, 1715, 1783, 1800, 1815, 1878, 1880, 1900, 1914, 1920, 1930, 1938, 1945, 1960, 1994, 2000, 2010]
TOLERANCE = 0.08          # degrés : assez fin pour une carte de continent, ~20 fois plus léger
_INDEX, _FICHIERS = {}, {}
_UTILISES = set()         # sources vraiment utilisées dans la vidéo (pour le crédit)


# (12/12, idée n° 1) Cliopatria (robot/cliopatria.py) = source PRINCIPALE : frontières année par année ; historical-basemaps
# reste en secours (année hors de 3400 av. J.-C. – 2024, ou données indisponibles). Seulement sur GitHub (ou CLIOPATRIA=1) :
# les tests restent sans réseau.
def clio_actif():
    if os.environ.get("CLIOPATRIA") == "0":
        return False
    if not (os.environ.get("GITHUB_ACTIONS") or os.environ.get("CLIOPATRIA") == "1"):
        return False
    from . import cliopatria
    return cliopatria.disponible()


def _clio(a):
    """Vrai si Cliopatria sert pour l'année a."""
    try:
        a = int(a)
    except (TypeError, ValueError):
        return False
    if not clio_actif():
        return False
    from . import cliopatria as C
    return C.DEBUT <= a <= C.FIN and len(C.noms(a)) >= 3


def credit():
    """Crédit des frontières réellement montrées."""
    from .cliopatria import CREDIT as CC
    if _UTILISES == {"cliopatria"}:
        return CC
    if "cliopatria" in _UTILISES:
        return f"{CC} · {CREDIT}"
    return CREDIT


def annees_periode(debut, fin, n=6):
    """n années réparties sur la période (cartes de l'époque proposées à l'IA)."""
    try:
        d, f = int(debut), int(fin)
    except (TypeError, ValueError):
        return []
    if _clio(d) or _clio(f):
        if f <= d:
            return [d]
        return sorted({round(d + (f - d) * i / (n - 1)) for i in range(n)})
    return [a for a in annees() if d <= a <= f]


def _telecharger(nom):
    chemin = os.path.join(CACHE, nom)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    if not os.path.exists(chemin) or os.path.getsize(chemin) < 100:
        req = urllib.request.Request(f"{BASE}/{nom}", headers={"User-Agent": "buzz-insolite (robot de videos)"})
        with urllib.request.urlopen(req, timeout=60) as r, open(chemin + ".part", "wb") as f:
            f.write(r.read())
        os.replace(chemin + ".part", chemin)
    return chemin


def index():
    """{année: {"fichier", "noms"}} (index.json du jeu de données)."""
    if not _INDEX:
        try:
            with open(_telecharger("index.json"), encoding="utf-8") as f:
                d = json.load(f)
            for x in d if isinstance(d, list) else d.get("years") or []:
                _INDEX[int(x["year"])] = {"fichier": x["filename"], "noms": list(x.get("countries") or [])}
        except Exception:
            for a in ANNEES:
                _INDEX[a] = {"fichier": f"world_{'bc' + str(-a) if a < 0 else a}.geojson", "noms": []}
    return _INDEX


def annees():
    return sorted(index())


def annee_proche(a):
    """La carte la plus proche AVANT (ou de) l'année ; s'il n'y en a pas, la première d'après."""
    try:
        a = int(a)
    except (TypeError, ValueError):
        return None
    if _clio(a):                             # Cliopatria : une forme pour CHAQUE année
        return a
    L = annees()
    avant = [x for x in L if x <= a]
    return max(avant) if avant else (L[0] if L else None)


def noms(a):
    if _clio(a):
        from . import cliopatria
        return cliopatria.noms(int(a))
    a = annee_proche(a)
    return list((index().get(a) or {}).get("noms") or []) if a is not None else []


def _fichier(a):
    a = annee_proche(a)
    if a not in _FICHIERS:
        with open(_telecharger("geojson/" + index()[a]["fichier"]), encoding="utf-8") as f:
            _FICHIERS[a] = json.load(f)
    return _FICHIERS[a]


def _alleger(anneau, tol=TOLERANCE):
    """Douglas-Peucker : garde la forme, retire les points inutiles (un territoire = quelques dizaines de points)."""
    if len(anneau) < 5:
        return anneau

    def dist(p, a, b):
        if a == b:
            return math.dist(p, a)
        (x, y), (x1, y1), (x2, y2) = p, a, b
        return abs((y2 - y1) * x - (x2 - x1) * y + x2 * y1 - y2 * x1) / math.hypot(x2 - x1, y2 - y1)
    garde = [False] * len(anneau)
    garde[0] = garde[-1] = True
    pile = [(0, len(anneau) - 1)]
    while pile:
        i, j = pile.pop()
        k, dmax = None, tol
        for m in range(i + 1, j):
            d = dist(anneau[m], anneau[i], anneau[j])
            if d > dmax:
                k, dmax = m, d
        if k is not None:
            garde[k] = True
            pile += [(i, k), (k, j)]
    out = [[round(p[0], 3), round(p[1], 3)] for p, g in zip(anneau, garde) if g]
    return out if len(out) >= 4 else []


def alleger(geometrie, tol=TOLERANCE):
    """Géométrie GeoJSON allégée (petits îlots de moins de 4 points retirés)."""
    if not isinstance(geometrie, dict):
        return None
    polys = [geometrie["coordinates"]] if geometrie.get("type") == "Polygon" else \
        geometrie.get("coordinates") or [] if geometrie.get("type") == "MultiPolygon" else []
    garde = []
    for poly in polys:
        anneaux = [a for a in (_alleger(r, tol) for r in poly) if a]
        if anneaux:
            garde.append(anneaux[:1] + anneaux[1:4])
    if not garde:
        return None
    return {"type": "MultiPolygon", "coordinates": garde}


def formes(a, noms_voulus, tol=TOLERANCE):
    """{nom: géométrie allégée} des territoires demandés (nom exact du jeu de données, sans tenir compte des majuscules)."""
    voulus = {str(n).strip().lower(): str(n).strip() for n in noms_voulus or [] if str(n).strip()}
    out = {}
    if _clio(a):
        from . import cliopatria
        for cle, nom in voulus.items():
            g = cliopatria.forme(nom, int(a))
            if g:
                out[nom] = alleger(g, tol) if tol != cliopatria.TOLERANCE else g
        if out:
            _UTILISES.add("cliopatria")
        return out
    for f in _fichier(a).get("features") or []:
        nom = str((f.get("properties") or {}).get("NAME") or "").strip()
        if nom.lower() in voulus and nom not in out:
            g = alleger(f.get("geometry"), tol)
            if g:
                out[nom] = g
    if out:
        _UTILISES.add("basemaps")
    return out


def etapes(nom, a1, a2, maxi=5):
    """(12/12) Formes successives d'un territoire entre deux cartes (Cliopatria seulement) : l'empire grandit à l'écran."""
    if not _clio(a1) or not _clio(a2):
        return []
    from . import cliopatria
    return cliopatria.etapes(nom, a1, a2, maxi)


def boite(geometries, marge=0.12):
    """[ouest, sud, est, nord] qui contient toutes les géométries (marge en part de la taille)."""
    xs, ys = [], []
    for g in geometries:
        polys = (g or {}).get("coordinates") or []
        if (g or {}).get("type") == "Polygon":           # (12/12) Cliopatria donne aussi des Polygon simples
            polys = [polys]
        for poly in polys:
            for p in poly[0]:
                xs.append(p[0]); ys.append(p[1])
    if not xs:
        return None
    o, e, s, n = min(xs), max(xs), min(ys), max(ys)
    dx, dy = (e - o) * marge + 1, (n - s) * marge + 1
    return [round(max(-180, o - dx), 2), round(max(-80, s - dy), 2), round(min(180, e + dx), 2), round(min(82, n + dy), 2)]


def aire_km2(g):
    """(16/12, vidéo de Rome : l'accroche montrait Rome en 264 av. J.-C. au lieu de son apogée en 117, car l'« empire à son
    plus grand » était la carte qui avait le plus de TERRITOIRES) : superficie approximative d'une géométrie, en km²."""
    import math
    polys = (g or {}).get("coordinates") or []
    if (g or {}).get("type") == "Polygon":
        polys = [polys]
    total = 0.0
    for poly in polys:
        for k, anneau in enumerate(poly or []):
            if len(anneau) < 3:
                continue
            lat0 = sum(p[1] for p in anneau) / len(anneau)
            kx, ky = 111.32 * math.cos(math.radians(lat0)), 110.57
            a = 0.0
            for (x1, y1), (x2, y2) in zip(anneau, anneau[1:] + anneau[:1]):
                a += (x1 * kx) * (y2 * ky) - (x2 * kx) * (y1 * ky)
            total += abs(a) / 2 * (1 if k == 0 else -1)
    return max(0.0, total)

