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


# ---------------------------------------------------------------------------------------------------------------------
# (18/12, demande de l'auteur) VRAIS TRAJETS DES CAMPAGNES MILITAIRES
# outils/campagnes.py → donnees/campagnes.json (Wikidata, CC0) : chaque bataille avec la guerre dont elle fait partie (P361)
# et ses participants (P710). Quand une phrase RACONTE une campagne (envahit, conquiert, marche sur, campagne…), les
# batailles du même groupe (guerre ou participant qui correspond au sujet ou à un nom de la phrase) pendant la période
# de la phrase, rangées par date, donnent le VRAI trajet de l'armée : une ligne qui avance de bataille en bataille.
# Rien n'est inventé : sans 2 batailles réelles et éloignées, aucun trajet.
# ---------------------------------------------------------------------------------------------------------------------
CAMPAGNE = re.compile(r"\b(envah|invasion|invasions|conqu[iêée]|campagne|exp[ée]dition|march\w* sur|marche vers|avanc|"
                      r"d[ée]ferl|galop|traverse|s.empar|ravag|fond(ent)? sur|soumet|soumett|annex|d[ée]vast|"
                      r"pouss\w+ jusqu|lanc\w+ (ses|son|leurs) arm[ée]|franchi)", re.I)
GENERIQUES = {"empire", "royaume", "republique", "guerre", "guerres", "bataille", "batailles", "invasion", "invasions",
              "conquete", "conquetes", "campagne", "campagnes", "dynastie", "kingdom", "republic", "battle", "battles",
              "conquest", "conquests", "dynasty", "first", "second", "third", "premiere", "deuxieme", "troisieme",
              "grande", "grand", "great", "holy", "saint", "romain", "romaine", "empereur", "khan", "civile", "civil",
              "occident", "orient", "western", "eastern", "francais", "france", "allemagne", "nord", "sud", "est",
              "ouest", "contre", "entre", "avec", "dans", "pendant", "apres", "avant", "sous", "leurs", "armee", "armees"}
CREDIT_CAMPAGNES = "Batailles et campagnes : Wikidata (CC0)"
ECART_MIN_KM = 60


def _racines_de(texte, majuscules=False):
    """Racines (5 lettres) des mots utiles d'un texte ; seulement les noms propres si majuscules=True."""
    out = set()
    for m in re.finditer(r"[A-Za-zÀ-ÿ'’-]+", str(texte or "")):
        w = m.group(0).split("'")[-1].split("’")[-1]
        if majuscules and not w[:1].isupper():
            continue
        p = plat(w)
        if len(p) >= 5 and p not in GENERIQUES:
            out.add(p[:5])
    return out


def _km(a, b):
    import math
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(min(1.0, math.sqrt(h)))


def campagne(phrase, annee, annee_fin=None, sujet_textes=(), cadre=None, maxi=8):
    """Trajet réel d'une campagne racontée par la phrase : [{nom, lat, lon, annee}] dans l'ordre des dates, ou []."""
    if not CAMPAGNE.search(str(phrase or "")):
        return []
    try:
        a = int(annee)
        b = int(annee_fin) if annee_fin is not None else a + 10
    except (TypeError, ValueError):
        return []
    b = max(a + 1, min(b, a + 25))
    d = _charger("campagnes.json")
    groupes = d.get("groupes") or {}
    noms_phrase = _racines_de(phrase, majuscules=True)
    sujet = set()
    for t in sujet_textes or ():
        sujet |= _racines_de(t)
    if not (noms_phrase or sujet):
        return []
    du_sujet, de_la_phrase = set(), set()
    for g, (fr, en) in groupes.items():
        lab = _racines_de(f"{fr} {en}")
        if lab & sujet:
            du_sujet.add(g)                          # la guerre / l'État / le chef du SUJET (« guerres d'Alexandre le Grand »)
        elif lab & noms_phrase:
            de_la_phrase.add(g)                      # sinon un nom de la phrase (« invasion mongole de la Pologne »)
    choisis = du_sujet or de_la_phrase
    if not choisis:
        return []
    marge = 0.15
    if cadre:
        x0, y0, x1, y1 = cadre
        mx, my = (x1 - x0) * marge, (y1 - y0) * marge
    pts = []
    for nom, an, lat, lon, gs in d.get("batailles") or []:
        if not (a <= an <= b) or not (choisis & set(gs)):
            continue
        if cadre and not (x0 - mx <= lon <= x1 + mx and y0 - my <= lat <= y1 + my):
            continue
        pts.append(dict(nom=nom[:40], lat=lat, lon=lon, annee=an))
    pts.sort(key=lambda p: p["annee"])
    out = []
    for p in pts:                                    # deux batailles au même endroit = un seul arrêt
        if not out or _km((out[-1]["lat"], out[-1]["lon"]), (p["lat"], p["lon"])) >= 25:
            out.append(p)
    if len(out) > maxi:                              # trop d'arrêts : on garde le début, la fin, et des étapes régulières
        pas = (len(out) - 1) / (maxi - 1)
        out = [out[round(i * pas)] for i in range(maxi)]
    if len(out) < 2 or max(_km((out[0]["lat"], out[0]["lon"]), (p["lat"], p["lon"])) for p in out) < ECART_MIN_KM:
        return []
    return out


def cadre_campagne(pts, large_min=14.0, haut_min=10.0, marge=0.3):
    """Cadre [lon0, lat0, lon1, lat1] autour d'un trajet, assez large pour voir le pays autour."""
    xs, ys = [p["lon"] for p in pts], [p["lat"] for p in pts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    w = max(large_min, (max(xs) - min(xs)) * (1 + 2 * marge))
    h = max(haut_min, (max(ys) - min(ys)) * (1 + 2 * marge))
    return [round(cx - w / 2, 2), round(max(-60.0, cy - h / 2), 2), round(cx + w / 2, 2), round(min(78.0, cy + h / 2), 2)]


# ---------------------------------------------------------------------------------------------------------------------
# (18/12, demande de l'auteur) ORBIS (Stanford, CC BY 3.0 ; outils/orbis.py → donnees/orbis.json) : le réseau de
# transport de l'Empire romain (routes, mer côtière, haute mer, fleuves) avec la DURÉE de chaque liaison en jours.
# - `routes_maritimes(cadre, annee, texte)` : les lignes de navigation romaines (sous les voies d'Itiner-e) ;
# - `voyage(phrase, annee, texte)` : une phrase qui va D'UN lieu À un autre (« de Rome à Alexandrie ») → le chemin le
#   plus rapide du réseau et sa durée (« ≈ 14 jours »), calculés et jamais inventés.
# ---------------------------------------------------------------------------------------------------------------------
CREDIT_ORBIS = "Routes et durées : ORBIS, Stanford (CC BY 3.0)"
# noms français des grandes villes du réseau (ORBIS les donne en latin)
LATIN = {"rome": "Roma", "londres": "Londinium", "paris": "Lutetia", "lutece": "Lutetia", "alexandrie": "Alexandria",
         "carthage": "Carthago", "athenes": "Athenae", "constantinople": "Constantinopolis", "byzance": "Byzantium",
         "antioche": "Antiochia", "jerusalem": "Hierusalem", "marseille": "Massilia", "lyon": "Lugdunum",
         "lugdunum": "Lugdunum", "milan": "Mediolanum", "ravenne": "Ravenna", "brindes": "Brundisium",
         "brindisi": "Brundisium", "naples": "Neapolis", "syracuse": "Syracusae", "tarragone": "Tarraco",
         "cadix": "Gades", "corinthe": "Corinthus", "ephese": "Ephesus", "pergame": "Pergamum", "treves": "Augusta Treverorum",
         "cologne": "Colonia Agrippina", "narbonne": "Narbo", "bordeaux": "Burdigala", "tolede": "Toletum",
         "carthagene": "Carthago Nova", "thessalonique": "Thessalonica", "tyr": "Tyrus", "sidon": "Sidon", "damas": "Damascus",
         "aquilee": "Aquileia", "ostie": "Ostia", "pouzzoles": "Puteoli", "arles": "Arelate", "nimes": "Nemausus",
         "vienne": "Vienna", "cesaree": "Caesarea", "gaza": "Gaza", "petra": "Petra", "palmyre": "Palmyra",
         "nicomedie": "Nicomedia", "nicee": "Nicaea", "sardes": "Sardis", "smyrne": "Smyrna", "rhodes": "Rhodos",
         "cnossos": "Cnossus", "gortyne": "Gortyna", "cyrene": "Cyrene", "leptis magna": "Lepcis Magna", "utique": "Utica",
         "hippone": "Hippo Regius", "cordoue": "Corduba", "seville": "Hispalis", "merida": "Emerita Augusta",
         "saragosse": "Caesaraugusta", "lisbonne": "Olisipo", "york": "Eburacum", "chester": "Deva", "mayence": "Mogontiacum",
         "strasbourg": "Argentorate", "vérone": "Verona", "verone": "Verona", "genes": "Genua", "pise": "Pisae",
         "messine": "Messana", "palerme": "Panormus", "memphis": "Memphis", "thebes": "Thebae", "ancyre": "Ancyra",
         "ankara": "Ancyra", "trapezonte": "Trapezus", "sinope": "Sinope", "belgrade": "Singidunum", "sirmium": "Sirmium",
         "dyrrachium": "Dyrrhachium", "durres": "Dyrrhachium", "salone": "Salona", "split": "Salona", "aleria": "Aleria"}
VOYAGE = re.compile(r"\b(de|depuis|d')\s*([A-ZÀ-Ý][\w'’-]+(?:\s+[A-ZÀ-Ý][\w'’-]+)?)[^.]{0,60}?\b(?:à|a|jusqu'à|jusqu’à|vers|pour)\s+"
                    r"([A-ZÀ-Ý][\w'’-]+(?:\s+[A-ZÀ-Ý][\w'’-]+)?)")
DEPLACEMENT = re.compile(r"\b(voyag|navigu|rejoin|march|travers|rallie|gagn|rentr|retourn|part\w*|embarqu|fuit|fuient|"
                         r"traj|achemin|transport|envoi|rapport|r[ée]gn\w+ de|s'enfui|se rend|arriv)", re.I)


def _orbis():
    d = _charger("orbis.json")
    if "_index" not in d and d.get("lieux"):
        idx = {}
        for i, (nom, lon, lat) in d["lieux"].items():
            idx.setdefault(plat(re.sub(r"\(.*?\)", "", nom)), i)
        d["_index"] = idx
    return d


def lieu_orbis(nom):
    """Identifiant ORBIS d'un lieu nommé en français ou en latin, ou None."""
    d = _orbis()
    if not d.get("lieux"):
        return None
    p = plat(nom)
    latin = LATIN.get(p)
    return d["_index"].get(plat(latin)) if latin else d["_index"].get(p)


def chemin_orbis(a, b):
    """Chemin le plus RAPIDE (en jours) entre deux lieux ORBIS : (liste des identifiants, jours, km, types) ou None."""
    import heapq
    d = _orbis()
    voisins = {}
    for x, y, t, km, j in d.get("liaisons") or []:
        voisins.setdefault(x, []).append((y, j, km, t))
        if t != "fleuve":
            voisins.setdefault(y, []).append((x, j, km, t))
    meil, file = {a: (0.0, 0.0, None, None)}, [(0.0, a)]
    while file:
        j0, x = heapq.heappop(file)
        if x == b:
            break
        if j0 > meil[x][0]:
            continue
        for y, j, km, t in voisins.get(x, ()):
            nj = j0 + j
            if y not in meil or nj < meil[y][0]:
                meil[y] = (nj, meil[x][1] + km, x, t)
                heapq.heappush(file, (nj, y))
    if b not in meil:
        return None
    ids, types, x = [b], [], b
    while meil[x][2] is not None:
        types.append(meil[x][3])
        x = meil[x][2]
        ids.append(x)
    return ids[::-1], meil[b][0], meil[b][1], types[::-1]


def voyage(phrase, annee, texte=""):
    """Trajet romain raconté par la phrase (« de Rome à Alexandrie ») : {pts, types, jours, km, de, vers} ou None."""
    if not romain(f"{texte} {phrase}", annee) or not DEPLACEMENT.search(str(phrase or "")):
        return None
    for m in VOYAGE.finditer(str(phrase or "")):
        de, vers = m.group(2), m.group(3)
        a, b = lieu_orbis(de), lieu_orbis(vers)
        if not a:                                    # « de Jules César à… » : seulement deux LIEUX du réseau
            a = lieu_orbis(de.split()[0])
        if not b:
            b = lieu_orbis(vers.split()[0])
        if not (a and b) or a == b:
            continue
        r = chemin_orbis(a, b)
        if not r or r[1] < 0.5:
            continue
        ids, jours, km, types = r
        lieux = _orbis()["lieux"]
        return dict(pts=[[lieux[i][1], lieux[i][2]] for i in ids], types=types, jours=round(jours, 1), km=round(km),
                    de=de.strip(), vers=vers.strip())
    return None


def routes_maritimes(cadre, annee, texte, maxi=400):
    """Lignes de navigation de l'Empire romain (mer côtière et haute mer) dans le cadre : [{c: [[lon, lat], …], p: 3}]."""
    if not cadre or not romain(texte, annee):
        return []
    d = _orbis()
    x0, y0, x1, y1 = cadre
    out = []
    for a, b, t, km, j in d.get("liaisons") or []:
        if t not in ("cote", "mer"):
            continue
        A, B = d["lieux"][a], d["lieux"][b]
        if any(x0 <= p[1] <= x1 and y0 <= p[2] <= y1 for p in (A, B)):
            out.append(dict(c=[[A[1], A[2]], [B[1], B[2]]], p=3))
    return out[:maxi]
