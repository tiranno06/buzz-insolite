"""Prépare robot/donnees/lieux_antiques.json à partir de Pleiades (12/12, idée n° 4 de la recherche sur les niches).

Pleiades (ISAW, New York University) : répertoire des lieux du monde antique, licence CC BY 3.0 (usage commercial permis,
crédit obligatoire). https://atlantides.org/downloads/pleiades/dumps/ — pleiades-places-latest.csv.gz et
pleiades-names-latest.csv.gz. On garde, pour chaque lieu localisé (villes, forts, ports, sanctuaires…), son nom et ses
noms antiques translittérés → coordonnées. Lancer à la main :  python outils/lieux_antiques.py places.csv.gz names.csv.gz
"""
import csv
import gzip
import json
import os
import sys
import unicodedata

csv.field_size_limit(10 ** 8)
SORTIE = os.path.join(os.path.dirname(__file__), "..", "robot", "donnees", "lieux_antiques.json")
TYPES = {"settlement", "fort", "port", "temple", "sanctuary", "city", "town", "villa", "station", "mine", "bridge",
         "fort-2", "fortress", "acropolis", "oppidum", "battle", "pass", "harbor", "palace", "tumulus", "pyramid"}


def plat(t):
    t = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return " ".join("".join(c if c.isalnum() else " " for c in t).split())


def main(places, names):
    lieux = {}
    with gzip.open(places, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                lat, lon = float(r["reprLat"]), float(r["reprLong"])
            except (TypeError, ValueError):
                continue
            types = set((r.get("featureTypes") or "").replace(" ", "").split(","))
            if not types & TYPES:
                continue
            lieux[r["path"]] = [round(lat, 3), round(lon, 3), r["title"].strip(), r.get("locationPrecision") == "precise"]
    index = {}
    def ajouter(nom, chemin):
        k = plat(nom)
        if len(k) < 3 or chemin not in lieux:
            return
        ancien = index.get(k)
        if ancien is None or (lieux[chemin][3] and not lieux[ancien][3]):
            index[k] = chemin
    for chemin, v in lieux.items():
        ajouter(v[2].split("/")[0], chemin)
    with gzip.open(names, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            for nom in (r.get("nameTransliterated") or "").split(","):
                ajouter(nom, r.get("pid"))
    out = {"source": "Pleiades (ISAW-NYU), CC BY 3.0, https://pleiades.stoa.org",
           "credit": "Lieux antiques : Pleiades (CC BY)",
           "lieux": {k: lieux[c][:3] for k, c in sorted(index.items())}}
    with open(SORTIE, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print(len(out["lieux"]), "noms,", os.path.getsize(SORTIE) // 1024, "Ko")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
