"""Frontières ANNÉE PAR ANNÉE (12/12, idée n° 1 de la recherche, « intègre tout » de l'auteur) : Cliopatria.

Cliopatria (Seshat Global History Databank, https://github.com/Seshat-Global-History-Databank/cliopatria, licence
CC BY 4.0 : usage commercial permis en citant la source, crédit `CREDIT` dans la vidéo) : plus de 1 600 États de
3400 av. J.-C. à 2024, chaque forme avec son année de début et de fin (« Mongol Empire » 1206-1209, 1210-1215, 1216-1219…).
historical-basemaps (robot/frontieres.py) n'a que 54 cartes figées : avec Cliopatria, un empire GRANDIT sous les yeux.

Comme les autres grosses données, le fichier n'est PAS copié dans le dépôt : téléchargé une fois au moment de fabriquer
(47 Mo, cache `~/.cache/buzz-frontieres/cliopatria`, creer.yml), puis gardé ALLÉGÉ (`leger.json`, quelques Mo) pour les
vidéos suivantes.
- `disponible()` : les données sont là (ou téléchargeables) ;
- `noms(a)` : les États présents l'année a (les plus grands d'abord) ;
- `forme(nom, a)` : la géométrie allégée de cet État cette année-là ;
- `etapes(nom, a1, a2)` : les formes successives entre deux années (l'empire qui grandit).
"""
import json
import os
import urllib.request
import zipfile

URL = "https://raw.githubusercontent.com/Seshat-Global-History-Databank/cliopatria/main/cliopatria.geojson.zip"
CREDIT = "Frontières : Cliopatria (Seshat, CC BY 4.0)"
CACHE = os.path.join(os.environ.get("FRONTIERES_DIR") or os.path.expanduser("~/.cache/buzz-frontieres"), "cliopatria")
DEBUT, FIN = -3400, 2024
TOLERANCE = 0.06
_LIGNES = []
_ECHEC = []


def _leger():
    return os.path.join(CACHE, "leger.json")


def _preparer(journal=print):
    """Télécharge le fichier complet et en garde une version allégée (une seule fois)."""
    from .frontieres import alleger
    os.makedirs(CACHE, exist_ok=True)
    zp = os.path.join(CACHE, "cliopatria.geojson.zip")
    if not os.path.exists(zp) or os.path.getsize(zp) < 1_000_000:
        req = urllib.request.Request(URL, headers={"User-Agent": "buzz-insolite (robot de videos)"})
        with urllib.request.urlopen(req, timeout=180) as r, open(zp + ".part", "wb") as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
        os.replace(zp + ".part", zp)
    with zipfile.ZipFile(zp) as z:
        nom = next(n for n in z.namelist() if n.endswith(".geojson"))
        with z.open(nom) as f:
            d = json.load(f)
    lignes = []
    for x in d.get("features") or []:
        p = x.get("properties") or {}
        if p.get("Type") not in ("POLITY", None):
            continue
        g = alleger(x.get("geometry"), TOLERANCE)
        if not g:
            continue
        lignes.append(dict(nom=str(p.get("Name") or "").strip(), de=int(p.get("FromYear")), a=int(p.get("ToYear")),
                           aire=round(float(p.get("Area") or 0)), wiki=str(p.get("Wikipedia") or ""), g=g))
    with open(_leger() + ".part", "w", encoding="utf-8") as f:
        json.dump(lignes, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(_leger() + ".part", _leger())
    try:
        os.remove(zp)                                   # le zip complet n'est plus utile (le cache garde la version allégée)
    except OSError:
        pass
    journal(f"  🗺️ Cliopatria préparée : {len(lignes)} formes d'États (3400 av. J.-C. – 2024)")
    return lignes


def lignes(journal=print):
    """Toutes les formes {nom, de, a, aire, wiki, g} (chargées une fois)."""
    if not _LIGNES and not _ECHEC:
        try:
            if os.path.exists(_leger()):
                with open(_leger(), encoding="utf-8") as f:
                    _LIGNES.extend(json.load(f))
            else:
                _LIGNES.extend(_preparer(journal))
        except Exception as e:
            _ECHEC.append(str(e))
            journal(f"  🗺️ Cliopatria indisponible ({str(e)[:80]}) : cartes historical-basemaps")
    return _LIGNES


def disponible():
    return bool(lignes(lambda *a: None))


def _vivantes(a):
    return [x for x in lignes() if x["de"] <= a <= x["a"]]


def noms(a):
    """Les États présents l'année a, les plus grands d'abord (sans doublon)."""
    try:
        a = int(a)
    except (TypeError, ValueError):
        return []
    out = []
    for x in sorted(_vivantes(a), key=lambda x: -x["aire"]):
        if x["nom"] and x["nom"] not in out:
            out.append(x["nom"])
    return out


def forme(nom, a):
    """Géométrie de l'État `nom` l'année a (la plus grande s'il y a plusieurs lignes), ou None."""
    n = str(nom or "").strip().lower()
    c = [x for x in _vivantes(int(a)) if x["nom"].lower() == n]
    return max(c, key=lambda x: x["aire"])["g"] if c else None


def etapes(nom, a1, a2, maxi=6):
    """Formes successives de l'État entre a1 (exclu) et a2 (inclus) : [(année de début de la forme, géométrie)].
    Au plus `maxi`, réparties régulièrement (un empire qui change 20 fois montre ses grandes étapes)."""
    n = str(nom or "").strip().lower()
    a1, a2 = int(a1), int(a2)
    if a2 <= a1:
        return []
    c = sorted((x for x in lignes() if x["nom"].lower() == n and x["a"] > a1 and x["de"] <= a2), key=lambda x: x["de"])
    c = [x for x in c if x["de"] > a1]
    if len(c) > maxi:
        pas = len(c) / maxi
        c = [c[int(i * pas)] for i in range(maxi - 1)] + [c[-1]]
    return [(x["de"], x["g"]) for x in c]


def par_wiki(titre, a):
    """L'État dont la page Wikipédia (anglaise) est `titre`, présent l'année a (« Mongol_Empire » → « Mongol Empire »)."""
    t = str(titre or "").replace("_", " ").strip().lower()
    for x in _vivantes(int(a)):
        if x["wiki"].replace("_", " ").strip().lower() == t:
            return x["nom"]
    return None


def wiki_de(nom):
    """Titre de la page Wikipédia ANGLAISE d'un territoire (pour trouver son nom français dans Wikidata)."""
    n = str(nom or "").strip().lower()
    for x in lignes() if disponible() else []:
        if x["nom"].lower() == n and x.get("wiki"):
            return x["wiki"]
    return ""
