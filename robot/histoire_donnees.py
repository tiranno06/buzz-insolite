"""Données d'histoire recopiées une fois dans le dépôt (12/12, idées n° 3, 4, 5 de la recherche sur les niches).

- Voies romaines : Itiner-e (CC BY 4.0, outils/voies_romaines.py) → `voies_romaines(cadre, annee, texte)` : tracés à
  poser sur une carte de l'Antiquité romaine (seulement si le texte parle de Rome et que l'année est entre -300 et 600).
- Lieux antiques : Pleiades (CC BY 3.0, outils/lieux_antiques.py) → `lieu_antique(nom)` : coordonnées d'une ville
  antique (Alésia, Carthage, Lutèce…) quand GeoNames ne la connaît pas.
- Batailles : Wikidata (CC0, outils/batailles.py) → `batailles_dites(phrase, annee)` : une bataille RACONTÉE dans la
  phrase (le texte dit « bataille / siège / victoire… » et le lieu de la bataille), à la bonne époque (±40 ans).
Rien n'est inventé : une bataille ou une voie n'apparaît que si la phrase ou le sujet en parle.
"""
import json
import os
import re
import unicodedata

DOSSIER = os.path.join(os.path.dirname(__file__), "donnees")
_CACHE = {}
ROME = re.compile(r"\b(rom(e|ain|aine|ains|aines)|c[ée]sar|auguste|l[ée]gion|gaule|gaulois|carthag|hannibal|"
                  r"trajan|hadrien|n[ée]ron|constantin|byzanc|s[ée]nat romain|pax romana|via )", re.I)
COMBAT = re.compile(r"\b(batailles?|si[èe]ges?|assi[èe]g|combat|affront|d[ée]fai|vainc|vainqu|[ée]cras|victoire|"
                    r"triomph|bat |battu|d[ée]route|massacr|prise? de|prend)", re.I)
CREDIT_VOIES = "Voies romaines : Itiner-e (CC BY 4.0)"
CREDIT_LIEUX = "Lieux antiques : Pleiades (CC BY)"


def _charger(nom):
    if nom not in _CACHE:
        try:
            with open(os.path.join(DOSSIER, nom), encoding="utf-8") as fh:
                _CACHE[nom] = json.load(fh)
        except (OSError, ValueError):
            _CACHE[nom] = {}
    return _CACHE[nom]


def plat(t):
    t = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return " ".join("".join(c if c.isalnum() else " " for c in t).split())


def lieu_antique(nom):
    """{nom, lat, lon} d'un lieu antique (Pleiades), ou None."""
    v = (_charger("lieux_antiques.json").get("lieux") or {}).get(plat(nom))
    if not v:
        return None
    return dict(nom=str(nom).strip(), lat=v[0], lon=v[1], source="pleiades")


def romain(texte, annee):
    try:
        a = int(annee)
    except (TypeError, ValueError):
        return False
    return -300 <= a <= 600 and bool(ROME.search(str(texte or "")))


def voies_romaines(cadre, annee, texte, maxi=900):
    """Tracés des voies romaines dans le cadre [lon0, lat0, lon1, lat1] (grandes voies d'abord)."""
    if not cadre or not romain(texte, annee):
        return []
    x0, y0, x1, y1 = cadre
    dedans = []
    for v in _charger("voies_romaines.json").get("voies") or []:
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in v["c"]):
            dedans.append(v)
    dedans.sort(key=lambda v: v["p"])
    return [dict(c=v["c"], p=v["p"]) for v in dedans[:maxi]]


def _lieu_de(nom):
    """« bataille de Mohi » → « mohi » ; « Battle of the Somme » → « somme »."""
    n = plat(nom)
    m = re.search(r"\b(?:bataille|siege|combat|prise|battle|siege|sack)\s+(?:navale\s+)?(?:de la|de l|des|du|de|d|of the|of)\s+(.+)$", n)
    lieu = (m.group(1) if m else "").strip()
    lieu = re.sub(r"\b\d{3,4}\b", "", lieu).strip()
    return lieu if len(lieu) >= 4 else ""


def batailles_dites(phrase, annee, marge=40):
    """Batailles racontées par la phrase : [{nom, lat, lon, annee}] (Wikidata)."""
    if not COMBAT.search(str(phrase or "")):
        return []
    try:
        a = int(annee)
    except (TypeError, ValueError):
        return []
    p = f" {plat(phrase)} "
    out, vus = [], set()
    for nom, en, an, lat, lon in _charger("batailles.json").get("batailles") or []:
        if abs(an - a) > marge:
            continue
        for lieu in {_lieu_de(nom), _lieu_de(en)} - {""}:
            if f" {lieu} " in p and lieu not in vus:
                vus.add(lieu)
                out.append(dict(nom=nom[:40], lat=lat, lon=lon, annee=an))
                break
    return out[:3]
