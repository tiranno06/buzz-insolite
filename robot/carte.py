"""Position d'une ville : GeoNames (villes de plus de 15 000 habitants, noms dans toutes les langues, CC BY 4.0), hors ligne après
le 1er téléchargement (gardé en cache)."""
import json
import os
import urllib.parse
import urllib.request


from .commun import CACHE, ROBOT_UA


def _cache(nom):
    os.makedirs(CACHE, exist_ok=True)
    return os.path.join(CACHE, nom)


GEONAMES = "https://download.geonames.org/export/dump/cities15000.zip"
_VILLES = None


def _sans_accent(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if unicodedata.category(c) != "Mn").strip()


def _geonames_lire(nom_fichier, url, interieur=None):
    fichier = _cache(nom_fichier)
    if not os.path.exists(fichier):
        import io
        import zipfile
        req = urllib.request.Request(url, headers={"User-Agent": ROBOT_UA})
        donnees = urllib.request.urlopen(req, timeout=120).read()
        if interieur:
            with zipfile.ZipFile(io.BytesIO(donnees)) as z:
                donnees = z.read(interieur)
        with open(fichier + ".part", "wb") as f:
            f.write(donnees)
        os.replace(fichier + ".part", fichier)
    with open(fichier, encoding="utf-8") as f:
        return [l.rstrip("\n").split("\t") for l in f if not l.startswith("#")]


def _geonames(lieu):
    """(28/11, Gizeh r8 : « Le Caire, Égypte » introuvable, Photon et OpenStreetMap refusent souvent les machines de GitHub)
    SECOURS HORS LIGNE : GeoNames, toutes les villes de plus de 15 000 habitants avec leurs noms dans toutes les langues
    (CC BY 4.0, usage commercial permis, téléchargé une fois). Ce qui suit la virgule (« Iowa », « Égypte ») doit être la
    région ou le pays de la ville, sinon rien (une épingle au mauvais endroit est pire qu'aucune) ; sans précision, la ville
    la plus peuplée qui porte ce nom."""
    global _VILLES
    if _VILLES is None:
        _VILLES = {}
        try:
            base = "https://download.geonames.org/export/dump/"
            regions = {c[0]: c[1] for c in _geonames_lire("geonames_regions.txt", base + "admin1CodesASCII.txt") if len(c) > 1}
            pays = {c[0]: (c[4], c[1]) for c in _geonames_lire("geonames_pays.txt", base + "countryInfo.txt") if len(c) > 4}
            try:                                             # noms FRANÇAIS des pays (carte du robot)
                fr = {f["properties"]["iso"]: f["properties"]["nom"] for f in json.load(open(os.path.join(
                    os.path.dirname(os.path.abspath(__file__)), "rendu", "geo", "pays.geojson"), encoding="utf-8"))["features"]}
            except Exception:
                fr = {}
            for c in _geonames_lire("geonames_villes.txt", GEONAMES, "cities15000.txt"):
                if len(c) < 15:
                    continue
                en, iso3 = pays.get(c[8], ("", ""))
                lieux = {_sans_accent(x) for x in (regions.get(f"{c[8]}.{c[10]}", ""), en, fr.get(iso3, ""), c[8]) if x}
                v = (float(c[4]), float(c[5]), int(c[14] or 0), lieux)
                for n in {c[1], c[2], *c[3].split(",")}:
                    k = _sans_accent(n)
                    if k:
                        _VILLES.setdefault(k, []).append(v)
        except Exception:
            _VILLES = {}
    morceaux = [m.strip() for m in lieu.split(",")]
    nom, precision = _sans_accent(morceaux[0]), [_sans_accent(m) for m in morceaux[1:] if m]
    for k in (nom, nom.removeprefix("le ").removeprefix("la ").removeprefix("les ").removeprefix("l'")):
        candidats = [v for v in _VILLES.get(k, []) if all(any(p == l or f" {p} " in f" {l} " for l in v[3]) for p in precision)]
        if candidats:
            lat, lon, _, _ = max(candidats, key=lambda v: v[2])
            return dict(lat=lat, lon=lon, nom=morceaux[0], genre="ville")
    return None

