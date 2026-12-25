"""(25/12, Pompéi 4 : « 2,8 mètres de cendres », alors que les sources disent « 2,8 m de scories et 1,8 m de cendres ») CE QUE MESURE
CHAQUE CHIFFRE.

Un chiffre peut être dans les sources et la phrase être fausse : il mesurait autre chose. Sans IA, le robot relève chaque
« nombre + unité + de + matière » de la phrase et des sources. Faute seulement si TOUT est réuni (jamais un simple synonyme) :
- les sources attachent ce nombre à une autre matière, jamais à celle de la phrase ;
- et la matière de la phrase a, dans les sources, un AUTRE nombre avec la même unité.
La correction recopie la matière que les sources donnent pour ce nombre."""
import re

from .preuves import _plat

UNITES = {"m": "m", "metre": "m", "metres": "m", "km": "km", "kilometre": "km", "kilometres": "km", "cm": "cm", "centimetre": "cm",
          "centimetres": "cm", "tonne": "t", "tonnes": "t", "kg": "kg", "kilos": "kg", "kilogrammes": "kg", "hectares": "ha", "ha": "ha",
          "litres": "l", "degres": "°", "°c": "°", "km3": "km3", "km³": "km3"}
MESURE = re.compile(r"(?<![\d,.])(\d[\d \u202f\u00a0]*(?:[.,]\d+)?)\s*([A-Za-zÀ-ÿ°³]+)\s+(d['’]|de\s+(?:la\s+|l['’])?|des\s+|du\s+)([a-zà-ÿ-]{3,})")
PAS_MATIERE = {"haut", "hauteur", "long", "longueur", "large", "largeur", "profondeur", "diametre", "altitude", "distance", "plus", "moins", "cote",
               "circonference", "epaisseur", "superficie", "surface", "leur", "cette", "son", "ses", "sur", "chaque", "marche", "route"}


def releve(texte):
    """[(nombre, unité, matière, bout de texte de la matière)]"""
    out = []
    for m in MESURE.finditer(str(texte or "")):
        u = UNITES.get(_plat(m.group(2)))
        nom = _plat(m.group(4))
        if u and nom not in PAS_MATIERE:
            out.append((re.sub(r"[ \u202f\u00a0]", "", m.group(1)).replace(".", ","), u, nom, m.group(3) + m.group(4)))
    return out


def fautes(phrase, articles):
    """[(matière dite, matière des sources, nombre)] : le chiffre mesurait autre chose."""
    dites = releve(phrase)
    if not dites:
        return []
    src = [x for a in articles or [] for x in releve(a.get("texte"))]
    out = []
    for nb, u, nom, bout in dites:
        ici = [x for x in src if x[0] == nb and x[1] == u]
        if ici and not any(x[2][:5] == nom[:5] for x in ici) and any(x[1] == u and x[0] != nb and x[2][:5] == nom[:5] for x in src):
            out.append((bout, ici[0][3], nb))
    return out


def corriger(script, articles, journal=print):
    """Remplace la matière fausse par celle des sources (écran et voix). Renvoie le nombre de phrases corrigées."""
    n = 0
    for i, p in enumerate((script.get("phrases") or [])[:-1]):
        for faux, vrai, nb in fautes(p.get("ecrit"), articles):
            nouveau = str(p["ecrit"]).replace(faux, vrai, 1)
            if nouveau != p["ecrit"]:
                journal(f"  📏 phrase {i} : {nb} ne mesure pas « {faux} » mais « {vrai} » dans les sources : corrigé")
                p["ecrit"] = nouveau
                p.pop("voix", None)
                n += 1
    return n
