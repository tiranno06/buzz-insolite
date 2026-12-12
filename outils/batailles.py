"""Prépare robot/donnees/batailles.json depuis Wikidata (12/12, idée n° 5 de la recherche sur les niches).

Wikidata : CC0 (domaine public). Requête SPARQL officielle (query.wikidata.org) : toutes les batailles (Q178561 et ses
sous-classes) qui ont des coordonnées (P625) et une date (P585 ou P580), avec leur nom français et anglais.
Lancer à la main :  python outils/batailles.py   (ou avec un CSV déjà téléchargé en argument)
"""
import csv
import json
import os
import re
import sys
import urllib.parse
import urllib.request

SORTIE = os.path.join(os.path.dirname(__file__), "..", "robot", "donnees", "batailles.json")
REQUETE = """SELECT ?b ?fr ?en ?coord ?date WHERE { ?b wdt:P31/wdt:P279* wd:Q178561 ; wdt:P625 ?coord ; wdt:P585|wdt:P580 ?date .
 OPTIONAL { ?b rdfs:label ?fr FILTER(lang(?fr)="fr") } OPTIONAL { ?b rdfs:label ?en FILTER(lang(?en)="en") } }"""


def telecharger():
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": REQUETE})
    req = urllib.request.Request(url, headers={"Accept": "text/csv", "User-Agent": "CurieuseTerreRobot/1.0 (preparation de donnees)"})
    return urllib.request.urlopen(req, timeout=120).read().decode("utf-8")


def main(chemin=None):
    texte = open(chemin, encoding="utf-8").read() if chemin else telecharger()
    vues = {}
    for r in csv.DictReader(texte.splitlines()):
        m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", r.get("coord") or "")
        a = re.match(r"(-?\d+)-", r.get("date") or "")
        nom = (r.get("fr") or r.get("en") or "").strip()
        if not (m and a and nom) or nom.startswith("Q"):
            continue
        qid = r["b"].rsplit("/", 1)[-1]
        if qid in vues:
            continue
        vues[qid] = [nom, (r.get("en") or "").strip(), int(a.group(1)), round(float(m.group(2)), 3), round(float(m.group(1)), 3)]
    out = {"source": "Wikidata (CC0), requête SPARQL des batailles datées et localisées",
           "batailles": sorted(vues.values(), key=lambda b: b[2])}
    with open(SORTIE, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print(len(vues), "batailles,", os.path.getsize(SORTIE) // 1024, "Ko")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
