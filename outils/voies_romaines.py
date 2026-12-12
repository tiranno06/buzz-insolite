"""Prépare robot/donnees/voies_romaines.json à partir d'Itiner-e (12/12, idée n° 3 de la recherche sur les niches).

Itiner-e (de Soto, Pažout, Brughmans et al., 2025, Scientific Data) : 14 769 tronçons de voies romaines, licence CC BY 4.0
(usage commercial permis, crédit obligatoire). https://zenodo.org/records/17122148 — fichier itinere_roads.geojson (78 Mo,
projection World Mercator EPSG:3395). On garde chaque tronçon en degrés, allégé (Douglas-Peucker 0,03°, 2 décimales) :
~1 Mo au lieu de 78. Lancer une fois à la main :  python outils/voies_romaines.py chemin/itinere_roads.geojson
"""
import json
import math
import os
import sys

A, E = 6378137.0, 0.0818191908426
SORTIE = os.path.join(os.path.dirname(__file__), "..", "robot", "donnees", "voies_romaines.json")


def degres(x, y):
    """EPSG:3395 (Mercator sur l'ellipsoïde) → lon, lat."""
    lon = math.degrees(x / A)
    t = math.exp(-y / A)
    lat = math.pi / 2 - 2 * math.atan(t)
    for _ in range(8):
        s = E * math.sin(lat)
        lat = math.pi / 2 - 2 * math.atan(t * ((1 - s) / (1 + s)) ** (E / 2))
    return lon, math.degrees(lat)


def alleger(pts, tol):
    if len(pts) < 3:
        return pts
    def dist(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        if dx == dy == 0:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        u = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        return math.hypot(p[0] - a[0] - u * dx, p[1] - a[1] - u * dy)
    garde, pile = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while pile:
        i, j = pile.pop()
        k, dm = None, tol
        for n in range(i + 1, j):
            d = dist(pts[n], pts[i], pts[j])
            if d > dm:
                k, dm = n, d
        if k is not None:
            garde.add(k)
            pile += [(i, k), (k, j)]
    return [pts[n] for n in sorted(garde)]


def main(chemin, tol=0.03):
    d = json.load(open(chemin, encoding="utf-8"))
    voies = []
    for f in d["features"]:
        g, p = f.get("geometry") or {}, f.get("properties") or {}
        lignes = g.get("coordinates") or []
        if g.get("type") == "LineString":
            lignes = [lignes]
        for ligne in lignes:
            pts = alleger([degres(c[0], c[1]) for c in ligne], tol)
            pts = [[round(x, 2), round(y, 2)] for x, y in pts]
            pts = [q for n, q in enumerate(pts) if n == 0 or q != pts[n - 1]]
            if len(pts) >= 2:
                voies.append({"p": 1 if p.get("Type") == "Main Road" else 2, "c": pts})
    out = {"source": "Itiner-e (de Soto et al. 2025), CC BY 4.0, https://zenodo.org/records/17122148",
           "credit": "Voies romaines : Itiner-e (CC BY 4.0)", "voies": voies}
    with open(SORTIE, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print(len(voies), "tronçons,", os.path.getsize(SORTIE) // 1024, "Ko")


if __name__ == "__main__":
    main(sys.argv[1])
