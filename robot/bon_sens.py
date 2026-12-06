"""Bon sens tiré des grandes bases ouvertes (06/12, plan « tout intégrer », point A).

- `donnees/bon_sens.json` : extrait de ConceptNet 5.7 (CC BY-SA 4.0) et d'ATOMIC 2020 (CC BY 4.0), fabriqué UNE fois par
  `outils/bon_sens.py` : pour chacun de nos objets, ce qu'il peut / ne peut pas faire et les décors où on le trouve.
- `donnees/tailles_reelles.json` : tailles habituelles (min, max) de nos objets, véhicules, animaux et bâtiments.

Ces bases ne servent qu'à SIGNALER (jamais à modifier une scène) : l'actualité insolite est faite de ce qui n'est pas
habituel (une vache sur l'autoroute). Les avis vont dans le bulletin et le journal ; un contrôle ne devient bloquant
qu'après avoir été validé sur plusieurs vidéos (`liste_controle.EN_ESSAI`)."""
import json
import os

ICI = os.path.dirname(os.path.abspath(__file__))
_CACHE = {}

POIDS_MIN = 2          # un fait de bon sens est pris en compte à partir de 2 témoignages (ConceptNet + ATOMIC)
# décors « partout » : on peut y trouver presque n'importe quoi (jamais signalés)
PARTOUT = {"studio", "place", "ville"}
# décors voisins : un objet connu dans l'un est normal dans l'autre
VOISINS = {"autoroute": {"route"}, "route": {"autoroute", "campagne", "montagne", "foret", "desert", "ferme"}, "port": {"mer", "riviere"}, "mer": {"port", "plage"},
           "plage": {"mer"}, "riviere": {"port", "campagne"}, "ferme": {"campagne"}, "campagne": {"ferme", "route", "foret"},
           "aeroport": {"piste"}, "piste": {"aeroport"}, "gare": {"voie_ferree"}, "voie_ferree": {"gare", "campagne"},
           "foret": {"campagne", "montagne"}, "montagne": {"foret", "campagne"}, "usine": {"ville"}, "ville": {"usine", "route", "gare", "port"}, "interieur": {"tribunal"},
           "tribunal": {"interieur"}}


def _lire(nom):
    if nom not in _CACHE:
        try:
            with open(os.path.join(ICI, "donnees", nom), encoding="utf-8") as f:
                _CACHE[nom] = json.load(f)
        except (OSError, ValueError):
            _CACHE[nom] = {}
    return _CACHE[nom]


def objet(t):
    return (_lire("bon_sens.json").get("objets") or {}).get(t) or {}


def ne_peut_pas(t, action):
    """Vrai si les bases disent clairement que ce type d'objet ne fait pas cette action (« un cochon ne vole pas »)."""
    o = objet(t)
    return (o.get("ne_peut_pas") or {}).get(action, 0) >= POIDS_MIN and (o.get("peut") or {}).get(action, 0) < POIDS_MIN


def lieux(t):
    return {d for d, p in (objet(t).get("lieux") or {}).items() if p >= POIDS_MIN}


# seuls les objets dont la place compte VRAIMENT sont jugés (un bateau dans le désert, un poisson sur la route) ; une personne,
# un chien, un chat vont partout ; ce qui vole passe au-dessus de tout (« un chien sur la plage » n'est pas une erreur)
JUGES = ("voiture", "camion", "citerne", "bus", "moto", "camionnette", "taxi", "train", "bateau", "poisson", "piranha", "baleine", "hopital", "banque", "magasin", "immeuble", "maison", "entrepot")


def inhabituel(t, decor):
    """Vrai si cet objet n'est jamais vu dans ce décor par les bases ALORS qu'on lui connaît au moins 2 décors habituels.
    Un objet sans décor connu, un décor « partout » ou voisin d'un décor connu n'est jamais inhabituel."""
    if t not in JUGES or not decor or decor in PARTOUT:
        return False
    connus = lieux(t) - {"ciel", "zoo"}
    if len(connus) < 2:
        return False
    proches = set(connus)
    for d in connus:
        proches |= VOISINS.get(d, set())
    return decor not in proches


def taille_reelle(t):
    return (_lire("tailles_reelles.json").get("tailles") or {}).get(t)


def taille_fausse(t, mesure_m, marge=0.15):
    """Message si une taille (m) sort des tailles habituelles de plus de 15 %, sinon None."""
    r = taille_reelle(t)
    if not r or not mesure_m:
        return None
    if mesure_m < r["min"] * (1 - marge) or mesure_m > r["max"] * (1 + marge):
        return f"{t} de {mesure_m:g} m (habituel : {r['min']:g} à {r['max']:g} m)"
    return None
