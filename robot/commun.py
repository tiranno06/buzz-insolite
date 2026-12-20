"""Outils partagés : chemins, lecture/écriture des fichiers de données, heure de Paris, journal."""
import re
import datetime
import json
import os
from zoneinfo import ZoneInfo

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.environ.get("ROBOT_DOCS") or os.path.join(RACINE, "docs")   # ROBOT_DOCS : dossier de test
DONNEES = os.path.join(DOCS, "donnees")                      # lues aussi par le site (GitHub Pages)
MINIATURES = os.path.join(DOCS, "miniatures")
SORTIE = os.environ.get("ROBOT_SORTIE") or os.path.join(RACINE, "sortie")   # fichiers de travail (jamais enregistrés)
POLICES = os.path.join(RACINE, "polices")
CACHE = os.environ.get("ROBOT_CACHE") or os.path.expanduser("~/.cache/buzz-insolite")   # voix et modèles téléchargés
PARIS = ZoneInfo("Europe/Paris")
NAVIGATEUR = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0 Safari/537.36")
ROBOT_UA = "buzz-insolite-robot/1.0 (+https://github.com/tiranno06/buzz-insolite)"


def maintenant():
    """Heure de Paris. ROBOT_MAINTENANT (format ISO) permet aux tests de fixer l'heure."""
    fixe = os.environ.get("ROBOT_MAINTENANT")
    if fixe:
        d = datetime.datetime.fromisoformat(fixe)
        return d if d.tzinfo else d.replace(tzinfo=PARIS)
    return datetime.datetime.now(PARIS)


def iso(d=None):
    return (d or maintenant()).isoformat(timespec="seconds")


def lire(nom, defaut=None):
    try:
        with open(os.path.join(DONNEES, nom), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def ecrire(nom, contenu):
    os.makedirs(DONNEES, exist_ok=True)
    chemin = os.path.join(DONNEES, nom)
    with open(chemin + ".tmp", "w", encoding="utf-8") as f:
        json.dump(contenu, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(chemin + ".tmp", chemin)


REGLAGES_DEFAUT = {
    "buzz": {
        "comptes": ["hugodecrypte", "brutofficiel", "franceinfo", "leparisien", "20minutesfrance", "euronewsfr", "bfmtv",
                    "lemondefr", "konbini", "tf1info", "loopsider", "ouestfrance", "lefigaro", "le.huffpost",
                    # actu du monde entier (demande de l'auteur du 24/11) : comptes internationaux lus par yt-dlp (essai du 24/11)
                    "bbcnews", "cnn", "dailymail", "unilad", "ladbible", "washingtonpost", "nytimes", "cbsnews", "skynews",
                    "abcnews", "insider", "aljazeeraenglish", "reuters", "foxnews"],
        "vues_min": 500000, "jaime_min": 10000, "commentaires_min": 1000,
        "heures": 72,                                 # âge maximum d'une vidéo virale prise en compte
        "sujets_max": 5,                              # (05/12) seulement le top 5 des nouveaux sujets dans la liste
        "alertes": True,                              # (05/12) alertes officielles USGS / GDACS comme sujets
        "actif": True,                                # (12/12) faux = plus aucun relevé de l'actualité (chaîne passée aux niches)
    },
    "video": {"style": "anime", "voix": "qwen-epique", "qwen_modele": "0.6B", "qwen_clonage": "complet", "valider_scenario": 0, "valider_plans": 0, "rapide": True, "histoire_rendu": "planches", "vitesse": 0.75, "duree_min": 62, "musique": True, "bruitages": False, "transitions": False, "carte": True,
              "images_generiques": False,
              "citations": True, "citations_nombre": 12, "citations_photos": 6,
              "rendu_machines": 12,        # (28/11) rendu 3D réparti sur N machines GitHub (au plus : les places libres) (1 = tout sur la même machine)
              "echelle_3d": 0.6667,
              "carte_style": "relief"},  # (12/12) cartes de l'Histoire : « relief » (Natural Earth), « satellite » ou « parchemin »       # 3D calculée aux 2/3 de la résolution puis agrandie (textes toujours nets)  # courtes citations des vidéos d'origine (25/11)           # banques d'images (Pixabay…) : coupées, seulement les vrais sujets
    "publication": {"mode": "cocher",                 # cocher = tu coches « À publier » ; auto = tout part sans toi
                    "auto": True, "heures": ["12:30", "19:00"], "compte": "",
                    "chaine": "",                     # pseudo TikTok de la chaîne (statistiques)
                    "heures_auto": False},            # heures choisies par les statistiques quand elles sont connues
    "creation": {"auto": False, "series": True, "par_jour": 2, "heures": ["09:15", "16:15"],
                 "paralleles": 5,                     # machines GitHub qui fabriquent en même temps (1 à 5)
                 "formats": {"vrai_faux": 3, "semaine": True, "chiffre": 5, "region": 7, "monde60": True},
                 # (12/12) niches de la chaîne : la création automatique fait ces formats à tour de rôle (vide = l'actualité)
                 "niches": []},   # 1 vidéo sur 3 en « Vrai ou faux ? » (0 = jamais) ; semaine le dimanche
    "hashtags": {"fixes": ["#insolite", "#actu", "#buzz"], "nombre": 6},
    "chaine": {"nom": "Curieuse Terre", "logo": "logo-curieuse-terre.png"},   # (12/12) nom et logo de la chaîne (docs/marque/)
}


def reglages():
    """Réglages du site, complétés par les valeurs par défaut (un réglage ajouté plus tard ne manque jamais)."""
    R = lire("reglages.json") or {}
    for k, v in REGLAGES_DEFAUT.items():
        R.setdefault(k, {})
        for k2, v2 in v.items():
            R[k].setdefault(k2, v2)
    return R


A_ENVOYER = []          # lignes du journal pas encore enregistrées dans le dépôt (rejouées par depot.enregistrer)


def noter(texte, niveau="info"):
    """Ajoute une ligne au journal affiché sur le site (200 dernières gardées). La ligne est aussi gardée en mémoire jusqu'au
    prochain enregistrement : sans cela, une erreur notée hors d'un enregistrement était effacée quand le robot repartait de
    la version en ligne (les sujets abandonnés n'apparaissaient jamais sur le site)."""
    e = {"date": iso(), "niveau": niveau, "texte": texte}
    A_ENVOYER.append(e)
    rejouer_journal()
    print(f"[{niveau}] {texte}", flush=True)


def rejouer_journal():
    """Remet dans journal.json les lignes en attente qui n'y sont pas (après un retour à la version en ligne)."""
    j = lire("journal.json", {"evenements": []})
    presentes = {(x["date"], x["texte"]) for x in j["evenements"]}
    manquantes = [e for e in A_ENVOYER if (e["date"], e["texte"]) not in presentes]
    if manquantes:
        j["evenements"] = sorted(manquantes + j["evenements"], key=lambda x: x["date"], reverse=True)[:200]
        ecrire("journal.json", j)


def simulation():
    return os.environ.get("SIMULATION", "0") == "1"


def _decaler(x, i):
    """Numéros de phrases d'un storyboard après le retrait de la phrase i (ce qui s'y passait passe à la phrase d'avant)."""
    nv = lambda v: v if v < i else (v - 1 if v > i else max(0, i - 1))
    if isinstance(x, list):
        return [_decaler(v, i) for v in x]
    if not isinstance(x, dict):
        return x
    if x and all(str(k).isdigit() for k in x):                   # cadres, mots clés… rangés par numéro de phrase
        return {type(k)(nv(int(k))): _decaler(v, i) for k, v in x.items() if int(k) != i}
    out = {}
    for k, v in x.items():
        if k in ("phrase", "rouvert") and isinstance(v, int) and not isinstance(v, bool):
            out[k] = nv(v)
        elif k in ("phrase", "rouvert") and isinstance(v, str) and v.isdigit():
            out[k] = str(nv(int(v)))
        elif k == "phrases" and isinstance(v, list) and all(isinstance(n, int) for n in v):
            out[k] = [n - (n > i) for n in v if n != i]
        else:
            out[k] = _decaler(v, i)
    return out


def _inserer(x, i):
    """Numéros de phrases d'un storyboard après l'INSERTION d'une phrase à la place i : tout ce qui suit avance d'un cran, et
    la nouvelle phrase rejoint la scène de la phrase d'avant (la même image continue pendant qu'elle est dite)."""
    nv = lambda v: v if v < i else v + 1
    if isinstance(x, list):
        return [_inserer(v, i) for v in x]
    if not isinstance(x, dict):
        return x
    if x and all(str(k).isdigit() for k in x):
        return {type(k)(nv(int(k))): _inserer(v, i) for k, v in x.items()}
    out = {}
    for k, v in x.items():
        if k in ("phrase", "rouvert") and isinstance(v, int) and not isinstance(v, bool):
            out[k] = nv(v)
        elif k in ("phrase", "rouvert") and isinstance(v, str) and v.isdigit():
            out[k] = str(nv(int(v)))
        elif k == "phrases" and isinstance(v, list) and all(isinstance(n, int) for n in v):
            nouv = [nv(n) for n in v]
            if i - 1 in v:
                nouv.append(i)
            out[k] = sorted(set(nouv))
        else:
            out[k] = _inserer(v, i)
    return out


def inserer_phrase(script, i, phrase):
    """(20/12, porte 1 : Chute de Rome et Yellowstone, images décalées d'une phrase sur la voix pendant toute la fin) : insère
    une phrase ET décale le storyboard animé. Avant, une phrase ajoutée après la réalisation (vidéo trop courte) poussait
    toutes les suivantes d'un cran sans que les scènes suivent : la carte de la question apparaissait au milieu."""
    ph = script["phrases"]
    i = max(0, min(len(ph), int(i)))
    ph.insert(i, phrase)
    anim = script.get("animation")
    if isinstance(anim, dict) and anim.get("scenes"):
        script["animation"] = _inserer(anim, i)
        script.pop("_sig_anime", None)
    return i


GLUE = re.compile(r"\s*\?\s*Dis-le en commentaire\s*!?\s*$")
VRAIE_QUESTION = re.compile(r"\b(?:tu|toi|ton|ta|tes|vous|quel(?:le)?s?|qui|que|quoi|comment|pourquoi|combien|o[ùu]|est-ce|lequel|"
                            r"laquelle)\b|-tu\b|-t-il\b|-t-elle\b|^(?:et si|si tu)\b", re.I)


def question_a_la_fin(script, defaut="Et toi, tu en penses quoi ? Dis-le en commentaire !"):
    """(20/12, porte 1 : Rome empire, la question « Selon toi, quel empereur… » n'était QU'UNE carte posée sur la dernière
    phrase du récit — la voix disait « L'Empire d'Occident s'effondre en 476 » sous la question, puis la règle a collé
    « ? Dis-le en commentaire ! » au bout du fait) : la question est TOUJOURS une phrase à elle, la dernière. Renvoie vrai
    si elle a été ajoutée."""
    ph = script.get("phrases") or []
    fin = str(ph[-1].get("ecrit") or "").strip() if ph else ""
    colle = bool(GLUE.search(fin)) and not VRAIE_QUESTION.search(GLUE.sub("", fin))
    if fin and "?" in fin and not colle:
        return False
    if colle:                                          # ancienne réparation : « fait ? Dis-le en commentaire ! » → fait.
        ph[-1]["ecrit"] = GLUE.sub(".", fin)
        ph[-1]["voix"] = GLUE.sub(".", str(ph[-1].get("voix") or fin))
    q = str(script.get("question") or "").strip()
    if not q.endswith("?") or any(q == str(p.get("ecrit") or "").strip() for p in ph):
        q = defaut if not q.endswith("?") else q
    from . import nombres
    inserer_phrase(script, len(ph), dict(voix=nombres.dire_les_nombres(q), ecrit=q, ecran="",
                                         image=(ph[-1].get("image", "") if ph else "")))
    script["question"] = q
    for sc in (script.get("animation") or {}).get("scenes") or []:
        if sc.get("type") == "question" and isinstance(sc.get("phrases"), list):
            sc["phrases"] = [len(ph) - 1]                # la carte de la question ne couvre QUE la question
    return True


def retirer_phrase(script, i):
    """Retire la phrase i ET la retire du storyboard animé (sinon il visait des phrases qui n'existent plus : plantage
    « list index out of range » au montage, essai du 28/11)."""
    script["phrases"].pop(i)
    anim = script.get("animation")
    if isinstance(anim, dict):
        anim = _decaler(anim, i)
        anim["scenes"] = [sc for sc in anim.get("scenes") or [] if not isinstance(sc.get("phrases"), list) or sc["phrases"]]
        script["animation"] = anim
