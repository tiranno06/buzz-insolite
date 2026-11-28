"""SONS À LA DEMANDE (28/11, choix de l'auteur dans la recherche d'outils : « tout Sons et musique »).

Freesound.org (interface officielle, clé GRATUITE : secret facultatif FREESOUND_API_KEY) : pour un bruit qu'aucun de nos sons
ne couvre (hélicoptère, train, pluie, vagues, avion, klaxon…), on cherche un son sous licence CC0 SEULEMENT (domaine public :
usage commercial permis, aucun crédit obligatoire), de 1 à 30 s, le mieux noté, et on garde son aperçu MP3 haute qualité en
cache (~/.cache/buzz-insolite/freesound) : le même son n'est jamais retéléchargé. Sans clé : rien (les sons du dépôt restent).
(Sonniss GDC : leur site refuse les téléchargements automatiques — 403 —, jamais contourné.)
"""
import json
import os
import re
import urllib.parse
import urllib.request

CACHE = os.path.join(os.environ.get("ROBOT_CACHE", os.path.join(os.path.expanduser("~"), ".cache", "buzz-insolite")), "freesound")
API = "https://freesound.org/apiv2/search/text/"
# ce que chaque objet ou décor fait entendre (requête en anglais, durée maximale)
BRUITS = {"helico": ("helicopter flyby", 20), "avion": ("airplane jet flyby", 20), "train": ("train passing", 20),
          "tgv": ("high speed train passing", 15), "bateau": ("boat engine", 20), "vedette": ("speedboat engine", 15),
          "moto": ("motorcycle pass by", 10), "pluie": ("rain heavy", 30), "mer": ("ocean waves", 30), "plage": ("waves beach", 30),
          "port": ("harbor ambience", 30), "aeroport": ("airport ambience", 30), "gare": ("train station ambience", 30),
          "klaxon": ("car horn", 4), "orage": ("thunder", 10), "vent_fort": ("strong wind storm", 30), "foret": ("forest ambience birds", 30),
          "tribunal": ("courtroom murmur", 20), "interieur": ("room tone indoor", 20), "espace": ("space rumble deep", 20),
          "aigle": ("eagle cry", 5), "loup": ("wolf howl", 8), "oiseau": ("bird chirp", 6), "baleine": ("whale song", 15),
          "cheval_galop": ("horse gallop", 10), "cochon": ("pig grunt", 4), "poussin": ("chick chirp", 4)}


def cle():
    return os.environ.get("FREESOUND_API_KEY", "").strip()


def chercher(requete, duree_max=30, journal=print):
    """Chemin d'un son CC0 pour cette requête (téléchargé une fois), ou None."""
    if not cle():
        return None
    nom = re.sub(r"[^a-z0-9]+", "_", requete.lower()).strip("_")
    fichier = os.path.join(CACHE, nom + ".mp3")
    if os.path.exists(fichier) and os.path.getsize(fichier) > 2000:
        return fichier
    params = {"query": requete, "filter": f'license:"Creative Commons 0" duration:[1 TO {int(duree_max)}]',
              "fields": "id,name,username,license,duration,previews,avg_rating", "sort": "rating_desc", "page_size": "8",
              "token": cle()}
    try:
        with urllib.request.urlopen(API + "?" + urllib.parse.urlencode(params), timeout=20) as r:
            res = json.loads(r.read().decode()).get("results") or []
    except Exception as e:
        journal(f"  Freesound indisponible ({str(e)[:60]})")
        return None
    for s in res:
        if "Creative Commons 0" not in str(s.get("license")) and "zero" not in str(s.get("license")):
            continue                                             # double vérification : CC0 seulement
        url = (s.get("previews") or {}).get("preview-hq-mp3")
        if not url:
            continue
        try:
            os.makedirs(CACHE, exist_ok=True)
            with urllib.request.urlopen(url, timeout=30) as r, open(fichier, "wb") as f:
                f.write(r.read())
            with open(fichier + ".json", "w", encoding="utf-8") as f:     # d'où vient le son (licence gardée)
                json.dump({k: s.get(k) for k in ("id", "name", "username", "license", "duration")}, f, ensure_ascii=False)
            journal(f"  son « {requete} » : Freesound n° {s['id']} de {s.get('username')} (CC0)")
            return fichier
        except Exception:
            continue
    return None


def bruit(nom, journal=print):
    """Son d'un objet ou d'un décor de BRUITS (None sans clé ou sans résultat CC0)."""
    if nom not in BRUITS:
        return None
    return chercher(*BRUITS[nom], journal=journal)
