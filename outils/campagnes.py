"""Prépare robot/donnees/campagnes.json depuis Wikidata (18/12, « vrais trajets des campagnes militaires »).

Wikidata : CC0 (domaine public). Trois requêtes SPARQL officielles (query.wikidata.org) :
1. toutes les batailles datées et localisées (comme outils/batailles.py) ;
2. la GUERRE / la CAMPAGNE dont chaque bataille fait partie (P361 « partie de ») ;
3. les PARTICIPANTS de chaque bataille (P710 : États, peuples, chefs).
Une campagne = les batailles d'un même groupe (guerre ou participant), rangées par date : leur suite de lieux est le
vrai trajet de l'armée. Lancer à la main :  python outils/campagnes.py   (ou avec un dossier de CSV déjà téléchargés)
"""
import csv
import json
import os
import re
import sys
import urllib.parse
import urllib.request

SORTIE = os.path.join(os.path.dirname(__file__), "..", "robot", "donnees", "campagnes.json")
UA = "CurieuseTerreRobot/1.0 (preparation de donnees)"
BASE = """SELECT ?b ?fr ?en ?coord ?date WHERE { ?b wdt:P31/wdt:P279* wd:Q178561 ; wdt:P625 ?coord ; wdt:P585|wdt:P580 ?date .
 OPTIONAL { ?b rdfs:label ?fr FILTER(lang(?fr)="fr") } OPTIONAL { ?b rdfs:label ?en FILTER(lang(?en)="en") } }"""
PARTIE = """SELECT ?b ?g ?gfr ?gen WHERE { ?b wdt:P31/wdt:P279* wd:Q178561 ; wdt:P625 ?c ; wdt:P361 ?g .
 OPTIONAL { ?g rdfs:label ?gfr FILTER(lang(?gfr)="fr") } OPTIONAL { ?g rdfs:label ?gen FILTER(lang(?gen)="en") } }"""
PARTICIPANTS = """SELECT ?b ?g ?gfr ?gen WHERE { ?b wdt:P31/wdt:P279* wd:Q178561 ; wdt:P625 ?c ; wdt:P710 ?g .
 OPTIONAL { ?g rdfs:label ?gfr FILTER(lang(?gfr)="fr") } OPTIONAL { ?g rdfs:label ?gen FILTER(lang(?gen)="en") } }"""


def requete(q):
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q})
    req = urllib.request.Request(url, headers={"Accept": "text/csv", "User-Agent": UA})
    return urllib.request.urlopen(req, timeout=180).read().decode("utf-8")


def qid(url):
    return (url or "").rsplit("/", 1)[-1]


def main(dossier=None):
    lire = (lambda n, q: open(os.path.join(dossier, n), encoding="utf-8").read()) if dossier else (lambda n, q: requete(q))
    batailles = {}
    for r in csv.DictReader(lire("base.csv", BASE).splitlines()):
        m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", r.get("coord") or "")
        a = re.match(r"(-?\d+)-", r.get("date") or "")
        nom = (r.get("fr") or r.get("en") or "").strip()
        if not (m and a and nom) or nom.startswith("Q") or qid(r["b"]) in batailles:
            continue
        an = int(a.group(1))
        an = an - 1 if an <= 0 else an               # Wikidata compte les années avant J.-C. à partir de 0 (an 0 = 1 av. J.-C.)
        batailles[qid(r["b"])] = [nom, an, round(float(m.group(2)), 3), round(float(m.group(1)), 3), set()]
    groupes = {}
    for fichier, q in (("partof.csv", PARTIE), ("part.csv", PARTICIPANTS)):
        for r in csv.DictReader(lire(fichier, q).splitlines()):
            b, g = qid(r["b"]), qid(r["g"])
            fr, en = (r.get("gfr") or "").strip(), (r.get("gen") or "").strip()
            if b not in batailles or not (fr or en) or (fr or en).startswith("Q"):
                continue
            groupes.setdefault(g, [fr, en])
            batailles[b][4].add(g)
    # un groupe n'est une campagne que s'il a 2 batailles au moins
    compte = {}
    for v in batailles.values():
        for g in v[4]:
            compte[g] = compte.get(g, 0) + 1
    utiles = {g for g, n in compte.items() if n >= 2}
    sortie = [[v[0], v[1], v[2], v[3], sorted(v[4] & utiles)] for v in batailles.values() if v[4] & utiles]
    sortie.sort(key=lambda v: v[1])
    out = {"source": "Wikidata (CC0) : batailles, guerre dont elles font partie (P361), participants (P710)",
           "groupes": {g: groupes[g] for g in sorted(utiles)}, "batailles": sortie}
    with open(SORTIE, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print(len(sortie), "batailles dans", len(utiles), "campagnes,", os.path.getsize(SORTIE) // 1024, "Ko")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
