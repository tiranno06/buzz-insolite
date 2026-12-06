"""Table de BON SENS des objets et des actions de la 3D (06/12, plan « tout intégrer », point A).

Lit UNE fois deux grandes bases ouvertes et n'en garde que ce qui concerne NOS objets, NOS actions et NOS décors :
- ConceptNet 5.7 (CC BY-SA 4.0, https://conceptnet.io) : « X peut / ne peut pas faire Y », « X se trouve à Y » ;
- ATOMIC 2020 (CC BY 4.0, Allen Institute for AI) : « X peut faire Y », « X se trouve à Y », « ceci arrive avant / après cela ».
Résultat : `robot/donnees/bon_sens.json` (quelques dizaines de Ko), lu par `robot/bon_sens.py`. Rien n'est téléchargé pendant
la fabrication des vidéos.

Usage : python outils/bon_sens.py <conceptnet-assertions-5.7.0.csv.gz> <dossier des parquet d'ATOMIC 2020>
(ConceptNet : https://s3.amazonaws.com/conceptnet/downloads/2019/edges/conceptnet-assertions-5.7.0.csv.gz ;
 ATOMIC 2020 : https://huggingface.co/datasets/Estwld/atomic2020-origin)
"""
import csv
import glob
import gzip
import json
import os
import re
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(ICI, "..", "robot", "donnees", "bon_sens.json")

# nos types d'objets → leurs noms en anglais dans les bases
OBJETS = {
    "voiture": ["car", "automobile"], "taxi": ["taxi", "cab"], "moto": ["motorcycle", "motorbike"],
    "camion": ["truck", "lorry"], "citerne": ["tanker", "tank truck", "tanker truck"], "camionnette": ["van"],
    "bus": ["bus"], "police": ["police car"], "ambulance": ["ambulance"], "pompiers": ["fire truck", "fire engine"],
    "bulldozer": ["bulldozer"], "train": ["train"], "avion": ["airplane", "plane", "aeroplane", "jet"],
    "helico": ["helicopter"], "bateau": ["boat", "ship"], "fusee": ["rocket"], "satellite": ["satellite"],
    "batiment": ["building"], "entrepot": ["warehouse"], "immeuble": ["apartment building", "skyscraper"],
    "maison": ["house"], "hopital": ["hospital"], "banque": ["bank"], "magasin": ["store", "shop"],
    "arbre": ["tree"], "panneau": ["sign", "road sign"], "feu_tricolore": ["traffic light"], "mur": ["wall"],
    "personne": ["person", "human", "man", "woman"], "foule": ["crowd"],
    "chien": ["dog"], "chat": ["cat"], "loup": ["wolf"], "renard": ["fox"], "cheval": ["horse"], "vache": ["cow"],
    "mouton": ["sheep"], "cochon": ["pig"], "lama": ["llama"], "zebre": ["zebra"], "aigle": ["eagle"],
    "oiseau": ["bird"], "poussin": ["chick", "chicken"], "poisson": ["fish"], "piranha": ["piranha"], "baleine": ["whale"],
}
# nos actions → verbes anglais (début de la phrase de la base)
ACTIONS = {
    "voler": ["fly"], "tomber": ["fall"], "couler": ["sink"], "fuir": ["flee", "run away", "escape"],
    "arroser": ["spray water", "put out fire", "extinguish"], "freiner": ["brake"], "deraper": ["skid", "slide"],
    "avancer": ["move", "drive", "go", "travel", "walk", "roll"], "heurter": ["crash", "collide", "hit"],
    "deverser": ["leak", "spill"], "effondrer": ["collapse", "fall down"], "se_coucher": ["overturn", "tip over", "roll over", "fall over"],
    "bruler": ["burn", "catch fire"], "exploser": ["explode", "blow up"], "parler": ["talk", "speak"], "nager": ["swim"],
}
# lieux anglais → nos décors
LIEUX = {
    "road": ["route", "autoroute", "ville"], "highway": ["autoroute"], "freeway": ["autoroute"], "street": ["ville", "route", "place"],
    "city": ["ville", "place"], "town": ["ville", "place"], "parking lot": ["ville"], "garage": ["ville", "interieur"],
    "sea": ["mer", "port"], "ocean": ["mer"], "water": ["mer", "riviere", "port"], "harbor": ["port"], "harbour": ["port"],
    "port": ["port"], "beach": ["plage"], "lake": ["riviere"], "river": ["riviere"], "pond": ["riviere", "ferme"],
    "airport": ["aeroport", "piste"], "runway": ["piste", "aeroport"], "sky": ["ciel"], "air": ["ciel"],
    "farm": ["ferme", "campagne"], "barn": ["ferme"], "field": ["campagne", "ferme"], "pasture": ["ferme", "campagne"],
    "meadow": ["campagne"], "countryside": ["campagne"], "forest": ["foret"], "woods": ["foret"], "jungle": ["foret"],
    "mountain": ["montagne"], "desert": ["desert"], "courtroom": ["tribunal"], "court": ["tribunal"], "courthouse": ["tribunal"],
    "house": ["interieur", "ville"], "home": ["interieur"], "office": ["interieur", "ville"], "building": ["ville", "interieur"],
    "stadium": ["stade"], "station": ["gare"], "train station": ["gare"], "railway": ["voie_ferree", "gare"],
    "track": ["voie_ferree"], "space": ["espace"], "orbit": ["espace"], "factory": ["usine"], "zoo": ["zoo"], "park": ["ville", "campagne"],
}
# événements (chronologie) : mots anglais → nos actions ou nos moments
EVENEMENTS = {
    "heurter": ["crash", "collide", "collision", "accident", "hit"], "bruler": ["fire", "burn", "blaze"],
    "exploser": ["explode", "explosion", "blast"], "se_coucher": ["overturn", "roll over", "flip"],
    "deverser": ["leak", "spill"], "effondrer": ["collapse"], "arroser": ["extinguish", "put out the fire", "firefighter"],
    "secours": ["ambulance", "paramedic", "rescue", "call 911", "call the police", "police arrive"],
    "hopital": ["hospital"], "enquete": ["investigat", "arrest", "court", "trial"], "fuir": ["flee", "evacuat", "run away"],
}


def _concept(uri):
    """/c/en/fire_truck/n → « fire truck »"""
    m = re.match(r"/c/en/([^/]+)", uri)
    return m.group(1).replace("_", " ") if m else None


def _action(phrase):
    p = " " + phrase.lower().strip() + " "
    for a, verbes in ACTIONS.items():
        for v in sorted(verbes, key=len, reverse=True):
            if re.match(r"\s(?:" + re.escape(v) + r")(?:s|es|ed|ing)?\b", p):
                return a
    return None


def _lieu(phrase):
    p = phrase.lower().strip()
    p = re.sub(r"^(?:a|an|the|on|in|at)\s+", "", p)
    return LIEUX.get(p)


def _singulier(nom):
    for fin, rem in (("ies", "y"), ("ches", "ch"), ("shes", "sh"), ("xes", "x"), ("ses", "s"), ("s", "")):
        if nom.endswith(fin) and len(nom) > len(fin) + 2 and not nom.endswith("ss"):
            return nom[: -len(fin)] + rem
    return nom


def _types_de(nom):
    nom = (nom or "").strip()
    return [t for t, noms in OBJETS.items() if nom in noms or _singulier(nom) in noms]


def lire_conceptnet(chemin, table):
    garde = {"/r/CapableOf": "peut", "/r/NotCapableOf": "ne_peut_pas", "/r/AtLocation": "lieux"}
    with gzip.open(chemin, "rt", encoding="utf-8") as f:
        for ligne in csv.reader(f, delimiter="\t"):
            if len(ligne) < 5 or ligne[1] not in garde or not ligne[2].startswith("/c/en/"):
                continue
            types = _types_de(_concept(ligne[2]))
            if not types:
                continue
            fin = _concept(ligne[3])
            if not fin:
                continue
            poids = json.loads(ligne[4]).get("weight", 1.0)
            _ajouter(table, types, garde[ligne[1]], fin, poids, "conceptnet")


def lire_atomic(dossier, table, chronologie):
    import pyarrow.parquet as pq
    garde = {"CapableOf": "peut", "AtLocation": "lieux"}
    for chemin in sorted(glob.glob(os.path.join(dossier, "*.parquet"))):
        for r in pq.read_table(chemin).to_pylist():
            rel, tete = r["relation"], (r["event"] or "").lower()
            if rel in garde:
                types = _types_de(tete)
                for fin in r["tail"] or []:
                    if fin and fin != "none":
                        _ajouter(table, types, garde[rel], fin, 1.0, "atomic")
            elif rel in ("isBefore", "isAfter", "Causes"):
                a = _evenement(tete)
                for fin in r["tail"] or []:
                    b = _evenement(fin or "")
                    if a and b and a != b:
                        avant, apres = (a, b) if rel in ("isBefore", "Causes") else (b, a)
                        cle = f"{avant}>{apres}"
                        chronologie[cle] = chronologie.get(cle, 0) + 1


def _evenement(phrase):
    p = phrase.lower()
    for e, mots in EVENEMENTS.items():
        if any(re.search(r"\b" + re.escape(m), p) for m in mots):
            return e
    return None


def _ajouter(table, types, rel, fin, poids, base):
    for t in types:
        o = table.setdefault(t, {"peut": {}, "ne_peut_pas": {}, "lieux": {}})
        if rel == "lieux":
            for d in _lieu(fin) or []:
                o["lieux"][d] = round(o["lieux"].get(d, 0) + poids, 2)
        elif len(fin.split()) <= 3:          # « fly same way birds do » : trop long, sens douteux
            a = _action(fin)
            if a:
                o[rel][a] = round(o[rel].get(a, 0) + poids, 2)


def main(conceptnet, atomic):
    table, chronologie = {}, {}
    lire_conceptnet(conceptnet, table)
    lire_atomic(atomic, table, chronologie)
    sortie = {
        "_licence": "Extrait de ConceptNet 5.7 (CC BY-SA 4.0, conceptnet.io) et d'ATOMIC 2020 (CC BY 4.0, Allen Institute "
                    "for AI). Redistribué sous CC BY-SA 4.0. Fabriqué par outils/bon_sens.py.",
        "objets": {t: {k: dict(sorted(v.items(), key=lambda x: -x[1])) for k, v in o.items()} for t, o in sorted(table.items())},
        # « A>B » : A arrive avant B (nombre de témoignages d'ATOMIC) ; gardé à partir de 2 témoignages
        "chronologie": {k: n for k, n in sorted(chronologie.items(), key=lambda x: -x[1]) if n >= 2},
    }
    with open(SORTIE, "w", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False, indent=1, sort_keys=False)
    print(f"{len(sortie['objets'])} objets, {len(sortie['chronologie'])} règles d'ordre → {SORTIE}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
