"""Prépare robot/donnees/orbis.json (18/12, demande de l'auteur : « ajoute ORBIS »).

ORBIS v2, modèle du réseau de transport de l'Empire romain (Meeks, Scheidel, Weiland, Arcenas, Stanford, 2014) :
tables des lieux et des liaisons (route, mer côtière, haute mer, fleuve), avec la distance et la DURÉE du trajet en jours.
Licence : Creative Commons Attribution 3.0 (CC BY 3.0) — crédit dans la description TikTok.
Source : https://purl.stanford.edu/mn425tz9757 (fichiers orbis_nodes_0514.csv et orbis_edges_0514.csv).
Lancer à la main :  python outils/orbis.py   (ou avec le dossier des deux CSV déjà téléchargés)
"""
import csv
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
    out = {"source": "ORBIS v2, Stanford (Meeks, Scheidel, Weiland, Arcenas 2014), CC BY 3.0",
           "lieux": lieux, "liaisons": liaisons}
    with open(SORTIE, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print(len(lieux), "lieux,", len(liaisons), "liaisons,", os.path.getsize(SORTIE) // 1024, "Ko")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
