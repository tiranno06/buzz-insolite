"""Prépare robot/donnees/orbis.json (18/12, demande de l'auteur : « ajoute ORBIS »).

ORBIS v2, modèle du réseau de transport de l'Empire romain (Meeks, Scheidel, Weiland, Arcenas, Stanford, 2014) :
tables des lieux et des liaisons (route, mer côtière, haute mer, fleuve), avec la distance et la DURÉE du trajet en jours.
Licence : Creative Commons Attribution 3.0 (CC BY 3.0) — crédit dans la description TikTok.
Source : https://purl.stanford.edu/mn425tz9757 (fichiers orbis_nodes_0514.csv et orbis_edges_0514.csv).
Lancer à la main :  python outils/orbis.py   (ou avec le dossier des deux CSV déjà téléchargés)
"""
import csv
import re
import io
import json
import os
import sys
import urllib.request

SORTIE = os.path.join(os.path.dirname(__file__), "..", "robot", "donnees", "orbis.json")
URL = "https://stacks.stanford.edu/file/mn425tz9757/"
TYPES = {"road": "route", "coastal": "cote", "slowcoast": "cote", "overseas": "mer", "slowover": "mer", "ferry": "mer",
         "upstream": "fleuve", "downstream": "fleuve", "fastup": "fleuve", "fastdown": "fleuve"}


def lire(dossier, nom):
    if dossier:
        return open(os.path.join(dossier, nom), encoding="utf-8").read()
    req = urllib.request.Request(URL + nom, headers={"User-Agent": "CurieuseTerreRobot/1.0 (preparation de donnees)"})
    return urllib.request.urlopen(req, timeout=120).read().decode("utf-8")


def _km(a, b):
    import math
    la1, lo1, la2, lo2 = map(math.radians, (a[1], a[0], b[1], b[0]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(min(1, math.sqrt(h)))


def _cle(nom):
    import unicodedata
    n = "".join(c for c in unicodedata.normalize("NFD", str(nom).lower()) if not unicodedata.combining(c))
    return re.sub(r"[^a-z ]", "", n).strip()


def reparer(lieux, liaisons, reference=None):
    """(19/12, vidéos de Rome refaites : des lignes de navigation en éventail partaient vers le golfe de Guinée) la table
    d'ORBIS a des lieux SANS coordonnées (0, 0 : Paphos, Myra, Patara…) et des lieux dont latitude et longitude sont
    inversées (Naxos, Milet, Imbros, Raphia…). Lieux à (0, 0) retirés avec leurs liaisons ; un lieu est remis à l'endroit
    seulement si le lieu antique du même nom dans Pleiades (`reference` : nom → (lat, lon)) le confirme : inversé à moins
    de 60 km, et plus de 200 km tel quel. Un lieu inconnu de Pleiades n'est jamais touché."""
    lieux = {k: v for k, v in lieux.items() if abs(v[1]) > 0.01 or abs(v[2]) > 0.01}
    liaisons = [l for l in liaisons if l[0] in lieux and l[1] in lieux]
    for k, v in list(lieux.items()):
        ref = (reference or {}).get(_cle(v[0]))
        if not ref:
            continue
        tel = _km((v[1], v[2]), (ref[1], ref[0]))
        inv = _km((v[2], v[1]), (ref[1], ref[0]))
        if inv < 60 and tel > 200:
            lieux[k] = [v[0], v[2], v[1]]
    # îles de la mer Égée absentes de Pleiades sous ce nom (Icaros, Thera, Andros…) : inversées, elles tombaient en plein
    # désert d'Arabie, où ORBIS n'a aucun port ; remises à l'endroit, elles retombent dans la mer Égée
    mer = {x for a, b, t, km, j in liaisons if t in ("cote", "mer") for x in (a, b)}
    for k in mer:
        n, lon, lat = lieux[k]
        if 33 <= lon <= 41 and 22 <= lat <= 30 and 22 <= lat <= 28.5 and 35 <= lon <= 41:
            lieux[k] = [n, lat, lon]
    return lieux, liaisons


def reference_pleiades(chemin=os.path.join(os.path.dirname(__file__), "..", "robot", "donnees", "lieux_antiques.json")):
    try:
        d = json.load(open(chemin, encoding="utf-8"))["lieux"]
    except (OSError, ValueError, KeyError):
        return {}
    out = {}
    for cle, (lat, lon, nom) in d.items():
        out.setdefault(_cle(cle), (lat, lon))
        out.setdefault(_cle(nom), (lat, lon))
    return out


def main(dossier=None):
    lieux = {}
    for r in csv.DictReader(io.StringIO(lire(dossier, "orbis_nodes_0514.csv"))):
        if not (r.get("x") and r.get("y")):
            continue
        # attention : dans ORBIS, « x » est la LATITUDE et « y » la longitude
        lieux[r["id"]] = [r["label"].strip(), round(float(r["y"]), 3), round(float(r["x"]), 3)]
    liaisons, vues = [], set()
    for r in csv.DictReader(io.StringIO(lire(dossier, "orbis_edges_0514.csv"))):
        a, b, t = r["source"], r["target"], TYPES.get(r["type"])
        if a not in lieux or b not in lieux or not t:
            continue
        cle = (min(a, b), max(a, b), t)
        if cle in vues and t != "fleuve":
            continue
        vues.add(cle)
        liaisons.append([a, b, t, round(float(r["km"]), 1), round(float(r["days"]), 2)])
    lieux, liaisons = reparer(lieux, liaisons, reference_pleiades())
    out = {"source": "ORBIS v2, Stanford (Meeks, Scheidel, Weiland, Arcenas 2014), CC BY 3.0",
           "lieux": lieux, "liaisons": liaisons}
    with open(SORTIE, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print(len(lieux), "lieux,", len(liaisons), "liaisons,", os.path.getsize(SORTIE) // 1024, "Ko")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
