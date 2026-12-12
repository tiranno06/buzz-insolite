"""Alertes OFFICIELLES comme sujets (05/12, choix n° 1 de l'auteur : « être le premier »).

Deux sources publiques, gratuites, sans clé, utilisables pour une chaîne qui gagne de l'argent :
- USGS (service géologique des États-Unis, domaine public) : tous les séismes du monde, quelques minutes après la secousse ;
- GDACS (système d'alerte des Nations unies et de la Commission européenne) : cyclones, inondations, éruptions, feux de forêt,
  séismes, avec un niveau d'alerte (vert, orange, rouge).

Seuls les GROS événements deviennent des sujets (séisme de magnitude 6 au moins, alerte orange ou rouge, séisme ressenti par
des milliers de personnes). Le robot les regarde à chaque relevé du buzz ET toutes les heures (garde) : un séisme qui vient
d'arriver est sur le site avant même de buzzer sur TikTok. Ces sujets passent ensuite les mêmes contrôles que les autres
(3 médias au moins qui en parlent avant de faire la vidéo).
"""
import hashlib
import json
import re
import time
import urllib.request
from datetime import datetime, timezone

from .commun import ROBOT_UA, iso, lire, noter

USGS = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/{}.geojson"
GDACS = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/EVENTS4APP"
HEURES_MAX = 48                      # un événement plus ancien n'est plus « le premier »
MAGNITUDE_MIN = 6.0
RESSENTI_MIN = 2000                  # séisme plus faible mais ressenti par beaucoup de monde (« felt » de l'USGS)
INTERVALLE_S = 55 * 60               # vérification par la garde : une fois par heure

PAYS = {"mexico": "Mexique", "méxico": "Mexique", "japan": "Japon", "indonesia": "Indonésie", "philippines": "Philippines",
        "chile": "Chili", "peru": "Pérou", "turkey": "Turquie", "türkiye": "Turquie", "turkiye": "Turquie", "greece": "Grèce",
        "italy": "Italie", "china": "Chine", "taiwan": "Taïwan", "iran": "Iran", "afghanistan": "Afghanistan",
        "pakistan": "Pakistan", "india": "Inde", "nepal": "Népal", "bangladesh": "Bangladesh", "myanmar": "Birmanie",
        "vietnam": "Vietnam", "viet nam": "Vietnam", "thailand": "Thaïlande", "malaysia": "Malaisie",
        "papua new guinea": "Papouasie-Nouvelle-Guinée", "new zealand": "Nouvelle-Zélande", "australia": "Australie",
        "fiji": "Fidji", "tonga": "Tonga", "vanuatu": "Vanuatu", "solomon islands": "Îles Salomon", "alaska": "Alaska",
        "california": "Californie", "hawaii": "Hawaï", "united states": "États-Unis", "usa": "États-Unis", "canada": "Canada",
        "guatemala": "Guatemala", "el salvador": "Salvador", "nicaragua": "Nicaragua", "costa rica": "Costa Rica",
        "panama": "Panama", "colombia": "Colombie", "ecuador": "Équateur", "bolivia": "Bolivie", "argentina": "Argentine",
        "brazil": "Brésil", "haiti": "Haïti", "cuba": "Cuba", "dominican republic": "République dominicaine",
        "puerto rico": "Porto Rico", "morocco": "Maroc", "algeria": "Algérie", "tunisia": "Tunisie", "libya": "Libye",
        "egypt": "Égypte", "ethiopia": "Éthiopie", "kenya": "Kenya", "somalia": "Somalie", "sudan": "Soudan",
        "nigeria": "Nigeria", "south africa": "Afrique du Sud", "madagascar": "Madagascar", "mozambique": "Mozambique",
        "russia": "Russie", "ukraine": "Ukraine", "spain": "Espagne", "portugal": "Portugal", "france": "France",
        "iceland": "Islande", "norway": "Norvège", "germany": "Allemagne", "romania": "Roumanie", "albania": "Albanie",
        "croatia": "Croatie", "bosnia": "Bosnie", "serbia": "Serbie", "syria": "Syrie", "iraq": "Irak", "yemen": "Yémen",
        "saudi arabia": "Arabie saoudite", "south korea": "Corée du Sud", "north korea": "Corée du Nord",
        "sri lanka": "Sri Lanka", "cambodia": "Cambodge", "laos": "Laos", "tajikistan": "Tadjikistan",
        "kyrgyzstan": "Kirghizistan", "kazakhstan": "Kazakhstan", "uzbekistan": "Ouzbékistan", "mongolia": "Mongolie",
        "honduras": "Honduras", "jamaica": "Jamaïque", "venezuela": "Venezuela", "uruguay": "Uruguay",
        "paraguay": "Paraguay", "reunion": "La Réunion", "mayotte": "Mayotte", "guadeloupe": "Guadeloupe",
        "martinique": "Martinique", "new caledonia": "Nouvelle-Calédonie", "french polynesia": "Polynésie française"}

TYPES = {"EQ": ("seisme", "Séisme", "earthquake", "🌍"), "TC": ("cyclone", "Cyclone", "cyclone", "🌀"),
         "FL": ("inondation", "Inondations", "flood", "🌊"), "VO": ("eruption", "Éruption volcanique", "volcano", "🌋"),
         "WF": ("feu_de_foret", "Feux de forêt", "wildfire", "🔥")}
NIVEAUX = {"Red": "rouge", "Orange": "orange"}


def _json(url, delai=30):
    req = urllib.request.Request(url, headers={"User-Agent": ROBOT_UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=delai) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def pays_fr(nom):
    """Nom de pays (anglais ou espagnol) → français ; inconnu = laissé tel quel."""
    n = (nom or "").strip()
    return PAYS.get(n.lower(), n)


ETATS = {"CA": "Californie", "AK": "Alaska", "HI": "Hawaï", "NV": "Nevada", "WA": "Washington", "OR": "Oregon",
         "TX": "Texas", "OK": "Oklahoma", "UT": "Utah", "MT": "Montana", "ID": "Idaho", "WY": "Wyoming", "NM": "Nouveau-Mexique",
         "AZ": "Arizona", "B.C.": "Mexique", "PR": "Porto Rico"}


def lieu_usgs(place):
    """« 40 km SSE of San Mateo del Mar, Mexico » → (« San Mateo del Mar », « Mexique », 40)."""
    m = re.match(r"^\s*(?:(\d+)\s*km\s+[NSEW]{1,3}\s+of\s+)?(.+?)\s*$", place or "")
    if not m:
        return "", "", None
    reste = m.group(2)
    if "," in reste:
        ville, pays = [x.strip() for x in reste.rsplit(",", 1)]
    else:
        ville, pays = "", reste.strip()
    if pays.lower().startswith("off the coast of"):
        pays = pays[17:].strip()
    pays = ETATS.get(pays, pays)
    r = re.match(r"^(.+?) region$", pays, re.I)
    if r:
        return "", "région " + ("des " if pays_fr(r.group(1)).lower().endswith("s") else "de ") + pays_fr(r.group(1)), None
    return ville, pays_fr(pays), int(m.group(1)) if m.group(1) else None


def _id(source, ident):
    return "al-" + hashlib.sha1(f"{source} {ident}".encode()).hexdigest()[:8]


def _virgule(x):
    return f"{x:.1f}".replace(".", ",")


def sujet_seisme(f, now=None):
    """Un séisme de l'USGS → sujet du site, ou None s'il est trop faible / trop ancien."""
    now = now or time.time()
    p = f.get("properties") or {}
    mag, quand = p.get("mag"), (p.get("time") or 0) / 1000
    if mag is None or now - quand > HEURES_MAX * 3600 or p.get("type", "earthquake") != "earthquake":
        return None
    alerte = p.get("alert")
    if not (mag >= MAGNITUDE_MIN or alerte in ("orange", "red") or (p.get("felt") or 0) >= RESSENTI_MIN):
        return None
    lon, lat, prof = (f.get("geometry") or {}).get("coordinates") or [None, None, None]
    ville, pays, dist = lieu_usgs(p.get("place"))
    loin = not ville or (prof or 0) > 300               # en pleine mer, ou très profond : rarement des dégâts ni des images
    if loin and mag < 7 and not p.get("tsunami") and alerte not in ("orange", "red"):
        return None
    ou = (f"près de {ville} ({pays})" if ville else f"dans la {pays}" if pays.startswith("région") else
          f"au large ({pays})" if re.search(r"sea|ocean|ridge|rise|islands?", pays, re.I) else f"en {pays}" if pays else "")
    titre = f"Séisme de magnitude {_virgule(mag)} {ou}".strip()
    heure = datetime.fromtimestamp(quand, timezone.utc)
    resume = (f"Un séisme de magnitude {_virgule(mag)} a frappé {ou} le {heure:%d/%m à %H h %M} (heure universelle), "
              f"à {round(prof or 0)} km de profondeur, selon l'USGS."
              + (" Une alerte au tsunami a été émise." if p.get("tsunami") else "")
              + (f" Ressenti par plus de {p['felt']} personnes." if (p.get("felt") or 0) >= 100 else ""))
    note = 3 if mag < 6.5 else 2
    score = round(800 * (2 ** (mag - 6)) * (3 if alerte == "red" else 2 if alerte == "orange" else 1)
                  * (1.5 if p.get("tsunami") else 1) * (1.2 if (p.get("felt") or 0) >= RESSENTI_MIN else 1))
    return {"id": _id("usgs", f.get("id")), "titre": titre, "resume": resume,
            "mots_cles": [m for m in ["séisme", "tremblement de terre", ville, pays] if m],
            "mots_cles_en": [m for m in ["earthquake", "magnitude " + str(mag), ville, (p.get("place") or "").split(",")[-1].strip()] if m],
            "hashtags": ["seisme", "tremblementdeterre", re.sub(r"[^a-z]", "", (pays or "").lower())[:20] or "alerte"],
            "insolite": note, "categorie": "catastrophe", "ville_france": "", "videos": [], "vues": 0, "jaime": 0,
            "commentaires": 0, "score": score, "derniere_vue": now,
            "alerte": {"source": "USGS", "type": "seisme", "url": p.get("url"), "id": f.get("id"), "lat": lat, "lon": lon,
                       "date": heure.isoformat(), "magnitude": mag, "profondeur_km": prof,
                       "niveau": {"red": "rouge", "orange": "orange", "yellow": "jaune", "green": "vert"}.get(alerte or "", ""),
                       "tsunami": bool(p.get("tsunami")), "lieu": ", ".join(x for x in (ville, pays) if x),
                       "detail": p.get("detail")}}


def sujet_gdacs(f, now=None):
    """Une alerte GDACS orange ou rouge (cyclone, inondation, éruption, feu de forêt, séisme) → sujet, ou None."""
    now = now or time.time()
    p = f.get("properties") or {}
    typ = TYPES.get(p.get("eventtype"))
    niveau = NIVEAUX.get(p.get("alertlevel"))
    if not typ or not niveau or str(p.get("iscurrent", "true")).lower() == "false":
        return None
    try:
        debut = datetime.fromisoformat(p.get("fromdate")).replace(tzinfo=timezone.utc).timestamp()
        modif = datetime.fromisoformat(p.get("datemodified") or p.get("todate") or p["fromdate"]).replace(tzinfo=timezone.utc).timestamp()
    except (TypeError, ValueError, KeyError):
        return None
    if now - max(debut, modif) > HEURES_MAX * 3600:
        return None
    lon, lat = ((f.get("geometry") or {}).get("coordinates") or [None, None])[:2]
    pays = pays_fr(p.get("country") or "")
    nom = re.sub(r"^(Tropical Cyclone|Flood|Forest fires?|Volcano|Earthquake)\s+(in\s+)?", "", p.get("eventname") or "",
                 flags=re.I).strip()
    code, mot, mot_en, _ = typ
    ou = f"en {pays}" if pays else ""
    if code == "cyclone" and nom:
        titre = f"Alerte {niveau} : le cyclone {nom.title()} menace {pays or 'les côtes'}"
    elif code == "eruption" and nom:
        titre = f"Alerte {niveau} : éruption du volcan {nom} {ou}".strip()
    else:
        titre = f"Alerte {niveau} : {mot.lower()} {ou}".strip()
    titre = titre[0].upper() + titre[1:]
    sev = (p.get("severitydata") or {}).get("severitytext") or ""
    resume = (f"Le système d'alerte mondial GDACS (Nations unies et Union européenne) a déclenché une alerte {niveau} : "
              f"{mot.lower()} {ou}" + (f" ({sev})" if sev else "") + ".")
    score = round(1500 * (3 if niveau == "rouge" else 1))
    return {"id": _id("gdacs", f"{p.get('eventtype')} {p.get('eventid')}"), "titre": titre, "resume": resume,
            "mots_cles": [m for m in [mot.lower(), nom, pays] if m], "mots_cles_en": [m for m in [mot_en, nom, p.get("country")] if m],
            "hashtags": [re.sub(r"[^a-z]", "", mot.lower().replace("é", "e").replace("ô", "o"))[:20],
                         re.sub(r"[^a-z]", "", pays.lower())[:20] or "alerte"],
            "insolite": 2, "categorie": "catastrophe", "ville_france": "", "videos": [], "vues": 0, "jaime": 0,
            "commentaires": 0, "score": score, "derniere_vue": now,
            "alerte": {"source": "GDACS", "type": code, "url": ((p.get("url") or {}).get("report")), "id": p.get("eventid"),
                       "lat": lat, "lon": lon, "date": p.get("fromdate"), "niveau": niveau, "nom": nom, "lieu": pays,
                       "gravite": sev}}


def article(al, resume=""):
    """Les chiffres officiels de l'alerte, présentés comme une source (jamais comptée comme un média de presse)."""
    lignes = [resume] if resume else []
    if al.get("magnitude") is not None:
        lignes.append(f"Magnitude {al['magnitude']} (USGS), profondeur {round(al.get('profondeur_km') or 0)} km.")
    if al.get("lieu"):
        lignes.append(f"Lieu : {al['lieu']} (latitude {al.get('lat')}, longitude {al.get('lon')}).")
    if al.get("date"):
        lignes.append(f"Date et heure (universelle) : {al['date']}.")
    if al.get("niveau"):
        lignes.append(f"Niveau d'alerte : {al['niveau']}.")
    if al.get("gravite"):
        lignes.append(f"Gravité : {al['gravite']}.")
    if al.get("tsunami"):
        lignes.append("Une alerte au tsunami a été émise.")
    texte = " ".join(lignes)
    return dict(media=f"Alerte officielle {al.get('source', '')}".strip(), titre=resume[:120] or "Alerte officielle",
                lien=al.get("url") or "", resume=texte[:300], texte=texte)


def _proches(a, b, km=300):
    try:
        import math
        la1, lo1, la2, lo2 = map(math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
        d = 2 * 6371 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2
                                           + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))
        return d <= km
    except (TypeError, KeyError, ValueError):
        return False


def relever(journal=print, now=None):
    """Toutes les alertes officielles du moment devenues sujets (sans doublon USGS / GDACS pour un même séisme)."""
    sujets = []
    for flux in ("significant_week", "4.5_day", "2.5_day"):
        try:
            for f in _json(USGS.format(flux)).get("features") or []:
                s = sujet_seisme(f, now)
                if s and all(x["id"] != s["id"] for x in sujets):
                    sujets.append(s)
        except Exception as e:
            journal(f"  🚨 USGS ({flux}) illisible : {str(e)[:80]}")
    try:
        for f in _json(GDACS).get("features") or []:
            s = sujet_gdacs(f, now)
            if not s:
                continue
            if s["alerte"]["type"] == "seisme" and any(x["alerte"]["type"] == "seisme" and _proches(x["alerte"], s["alerte"])
                                                       for x in sujets):
                continue                                   # même séisme déjà donné par l'USGS (noms de lieux plus précis)
            if all(x["id"] != s["id"] for x in sujets):
                sujets.append(s)
    except Exception as e:
        journal(f"  🚨 GDACS illisible : {str(e)[:80]}")
    sujets.sort(key=lambda s: -s["score"])
    if sujets:
        journal(f"  🚨 {len(sujets)} alerte(s) officielle(s) : " + " ; ".join(s["titre"] for s in sujets[:4]))
    return sujets[:6]


MOTS_TYPE = {"seisme": r"s[ée]isme|tremblement de terre|earthquake|quake|secousse",
             "cyclone": r"cyclone|ouragan|typhon|hurricane|typhoon|temp[êe]te tropicale",
             "inondation": r"inond|crue|flood|d[ée]luge",
             "eruption": r"[ée]ruption|volcan|volcano|lave",
             "feu_de_foret": r"feux? de for[êe]t|incendies?|wildfire|brasier"}


def meme_evenement(s, a):
    """Un sujet du buzz parle-t-il de cette alerte ? (même type d'événement ET même pays / ville / nom)."""
    texte = " ".join([s.get("titre", ""), s.get("resume", ""), *(s.get("mots_cles") or []), *(s.get("mots_cles_en") or [])]).lower()
    al = a.get("alerte") or {}
    if not re.search(MOTS_TYPE.get(al.get("type"), r"$^"), texte):
        return False
    noms = [x.lower() for x in (a.get("mots_cles") or []) + (a.get("mots_cles_en") or [])[2:] + [al.get("nom") or ""]
            if x and len(x) >= 4 and not re.search(MOTS_TYPE.get(al.get("type"), r"$^"), x.lower())]
    return any(n in texte for n in noms)


def ajouter(sujets, alertes, journal=print):
    """Ajoute les alertes aux sujets du site. Un sujet du buzz qui parle du même événement prend l'alerte (badge et
    données officielles) ; une alerte déjà connue garde son statut et sa première date. Renvoie les alertes NOUVELLES."""
    nouvelles = []
    par_id = {s["id"]: s for s in sujets}
    for a in alertes:
        aid = (a.get("alerte") or {}).get("id")
        jumeau = next((s for s in sujets if s["id"] != a["id"] and (s.get("alerte") or {}).get("id") == aid), None) \
            or next((s for s in sujets if s["id"] != a["id"] and not s.get("alerte") and meme_evenement(s, a)), None)
        if jumeau:
            jumeau["alerte"] = a["alerte"]
            jumeau["score"] = max(jumeau.get("score") or 0, a["score"])
            if a["id"] in par_id:                       # l'alerte seule existait déjà : le sujet du buzz la remplace
                vieux = par_id.pop(a["id"])
                if vieux.get("statut", "nouveau") == "nouveau":
                    sujets.remove(vieux)
            continue
        vieux = par_id.get(a["id"])
        if vieux:
            for k in ("titre", "resume", "alerte", "score", "derniere_vue"):
                vieux[k] = a[k]
            continue
        a["statut"], a["vu_le"] = "nouveau", iso()
        sujets.append(a); par_id[a["id"]] = a
        nouvelles.append(a)
    return nouvelles


def verifier_si_temps(journal=print, force=False):
    """Appelée par la garde (toutes les 15 min) : une fois par heure, les nouvelles alertes officielles vont sur le site."""
    from . import depot
    from .buzz import garder_top
    from .commun import ecrire, reglages
    B = lire("buzz.json") or {}
    if not force and time.time() - float(B.get("alertes_maj") or 0) < INTERVALLE_S:
        return []
    if not (reglages().get("buzz") or {}).get("alertes", True) or (reglages().get("buzz") or {}).get("actif") is False:
        return []
    alertes = relever(journal)
    resultat = {"nouvelles": []}

    def appliquer():
        B = lire("buzz.json") or {"sujets": []}
        sujets = B.setdefault("sujets", [])
        resultat["nouvelles"] = ajouter(sujets, json.loads(json.dumps(alertes)), journal)
        B["sujets"] = garder_top(sorted(sujets, key=lambda s: -(s.get("score") or 0)),
                                 int((reglages().get("buzz") or {}).get("sujets_max", 5)))
        B["alertes_maj"] = time.time()
        ecrire("buzz.json", B)
        gardees = {s["id"] for s in B["sujets"]}
        for a in resultat["nouvelles"]:
            if a["id"] in gardees:
                noter(f"🚨 Alerte officielle ({a['alerte']['source']}) : « {a['titre']} » ajoutée aux sujets.", "attention")
    depot.enregistrer(appliquer, "Alertes officielles")
    return resultat["nouvelles"]


if __name__ == "__main__":
    for s in relever():
        print(s["score"], s["titre"], "|", s["resume"])
