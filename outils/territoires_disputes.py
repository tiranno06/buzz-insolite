"""Territoires disputés (06/12, plan « tout intégrer ») : liste tirée de Natural Earth (domaine public, « Admin 0 – disputed
areas », 1:10 m). Natural Earth dessine ce qui est contrôlé dans les faits et note qui revendique chaque territoire.
Usage : python outils/territoires_disputes.py <dossier du shapefile ne_10m_admin_0_disputed_areas> (pyshp nécessaire)
Résultat : robot/donnees/territoires_disputes.json (lu par robot/liste_controle.py)."""
import json
import os
import sys

import shapefile  # pyshp, seulement pour fabriquer la liste

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(ICI, "..", "robot", "donnees", "territoires_disputes.json")


def main(dossier):
    r = shapefile.Reader(os.path.join(dossier, "ne_10m_admin_0_disputed_areas.shp"))
    champs = [f[0] for f in r.fields[1:]]
    vus, liste = set(), []
    for forme, rec in zip(r.shapes(), r.records()):
        d = dict(zip(champs, rec))
        noms = sorted({x for x in (d.get("BRK_NAME"), d.get("NAME_FR"), d.get("NAME"), d.get("NAME_LONG"), d.get("NAME_ALT"))
                       if x and len(x) > 2})
        cle = d.get("BRK_NAME")
        if not cle or cle in vus:
            continue
        vus.add(cle)
        x0, y0, x1, y1 = forme.bbox
        liste.append(dict(nom=cle, nom_fr=d.get("NAME_FR") or cle, noms=noms, note=d.get("NOTE_BRK") or "",
                          controle_par=d.get("ADMIN") or "", centre=[round((x0 + x1) / 2, 3), round((y0 + y1) / 2, 3)]))
    out = {"_source": "Natural Earth 1:10m Admin 0 disputed areas (domaine public, naturalearthdata.com), fabriqué par "
                      "outils/territoires_disputes.py", "territoires": sorted(liste, key=lambda x: x["nom"])}
    with open(SORTIE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(len(liste), "territoires →", SORTIE)


if __name__ == "__main__":
    main(sys.argv[1])
