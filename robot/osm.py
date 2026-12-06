"""L'ENDROIT EXACT de l'événement d'après OpenStreetMap (30/11, analyse de 21 vidéos des chaînes modèles : bonnequestion.tv et
vudenhaut.fr montrent la vraie route — « D751 », « Bd Jacques-Germain-Soufflot », « A13 » — au niveau de la rue ; nous ne
connaissions que la VILLE, et la carte comme la 3D tombaient au centre-ville, loin de l'accident).

1. On relève dans le texte et les articles les noms de routes et de rues (« Ring Road », « périphérique », « A13 »,
   « D751 », « rue de… », « … Boulevard ») et les lieux plus précis que la ville (« Warraq », « Manhattan Beach »).
2. On lit les tuiles vectorielles OpenStreetMap d'OpenFreeMap (gratuites, sans clé, usage commercial permis ;
   données © OpenStreetMap, ODbL) autour du lieu, couche des noms de routes, et on cherche la route nommée.
3. Le point de cette route le plus proche du lieu précis devient l'endroit de la vidéo, avec la DIRECTION de la route
   (`cap`, en degrés depuis le nord) : le plan de la carte s'y pose et la 3D aligne sa route sur la vraie.
Rien trouvé : on garde le lieu précis (quartier), sinon la ville. Jamais de contournement d'un refus ; tout est gardé en
cache (~/.cache/buzz-osm). Réseau en panne = on continue sans (la vidéo ne s'arrête jamais pour ça).
"""
import gzip
import json
import math
import os
import re
import struct
import unicodedata
import urllib.request

CACHE = os.path.join(os.path.expanduser("~"), ".cache", "buzz-osm")
TILEJSON = "https://tiles.openfreemap.org/planet"
AGENT = {"User-Agent": "buzz-insolite-robot (tuiles OpenFreeMap, attribution OpenStreetMap)"}
_MODELE = None


# ------------------------------------------------------------------ lecture des tuiles vectorielles (format MVT, protobuf)
def _varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1
        r |= (c & 0x7F) << s
        if c < 0x80:
            return r, i
        s += 7


def _champs(b):
    """(numéro, type, valeur) de chaque champ d'un message protobuf."""
    i, n = 0, len(b)
    while i < n:
        cle, i = _varint(b, i)
        num, typ = cle >> 3, cle & 7
        if typ == 0:
            v, i = _varint(b, i)
        elif typ == 2:
            ln, i = _varint(b, i); v = b[i:i + ln]; i += ln
        elif typ == 1:
            v = b[i:i + 8]; i += 8
        elif typ == 5:
            v = b[i:i + 4]; i += 4
        else:
            raise ValueError("protobuf illisible")
        yield num, typ, v


def _paquet(b):
    out, i = [], 0
    while i < len(b):
        v, i = _varint(b, i); out.append(v)
    return out


def _valeur(b):
    for num, typ, v in _champs(b):
        if num == 1:
            return v.decode("utf-8", "replace")
        if num == 2:
            return struct.unpack("<f", v)[0]
        if num == 3:
            return struct.unpack("<d", v)[0]
        if num in (4, 5):
            return v
        if num == 6:
            return (v >> 1) ^ -(v & 1)
        if num == 7:
            return bool(v)
    return None


def lire_tuile(donnees, couches=None):
    """{couche: [{"type": 1|2|3, "props": {...}, "geom": [[(x, y), …], …]}]} — coordonnées 0..1 dans la tuile."""
    if donnees[:2] == b"\x1f\x8b":
        donnees = gzip.decompress(donnees)
    out = {}
    for num, _, couche in _champs(donnees):
        if num != 3:
            continue
        nom, feats, cles, vals, etendue = "", [], [], [], 4096
        for n2, _, v in _champs(couche):
            if n2 == 1:
                nom = v.decode()
            elif n2 == 2:
                feats.append(v)
            elif n2 == 3:
                cles.append(v.decode())
            elif n2 == 4:
                vals.append(_valeur(v))
            elif n2 == 5:
                etendue = v
        if couches and nom not in couches:
            continue
        liste = out.setdefault(nom, [])
        for f in feats:
            tags, typ, geo = [], 0, []
            for n3, _, v in _champs(f):
                if n3 == 2:
                    tags = _paquet(v)
                elif n3 == 3:
                    typ = v
                elif n3 == 4:
                    geo = _paquet(v)
            props = {cles[tags[k]]: vals[tags[k + 1]] for k in range(0, len(tags) - 1, 2)
                     if tags[k] < len(cles) and tags[k + 1] < len(vals)}
            liste.append({"type": typ, "props": props, "geom": _geometrie(geo, etendue)})
    return out


def _geometrie(cmds, etendue):
    lignes, cur, x, y, i = [], [], 0, 0, 0
    while i < len(cmds):
        c = cmds[i]; i += 1
        op, nb = c & 7, c >> 3
        if op in (1, 2):
            for _ in range(nb):
                dx, dy = cmds[i], cmds[i + 1]; i += 2
                x += (dx >> 1) ^ -(dx & 1); y += (dy >> 1) ^ -(dy & 1)
                if op == 1 and cur:
                    lignes.append(cur); cur = []
                cur.append((x / etendue, y / etendue))
        elif op == 7 and cur:
            cur.append(cur[0])
    if cur:
        lignes.append(cur)
    return lignes


# ------------------------------------------------------------------ tuiles : coordonnées et téléchargement (avec cache)
def tuile_de(lon, lat, z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def vers_lonlat(z, tx, ty, px, py):
    n = 2 ** z
    lon = (tx + px) / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (ty + py) / n))))
    return lon, lat


def _modele():
    global _MODELE
    if _MODELE is None:
        rep = urllib.request.urlopen(urllib.request.Request(TILEJSON, headers=AGENT), timeout=20)
        _MODELE = json.loads(rep.read().decode())["tiles"][0]
    return _MODELE


def telecharger_tuile(z, x, y):
    chemin = os.path.join(CACHE, str(z), str(x), f"{y}.pbf")
    if os.path.exists(chemin):
        return open(chemin, "rb").read()
    url = _modele().replace("{z}", str(z)).replace("{x}", str(x)).replace("{y}", str(y))
    donnees = urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=20).read()
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    open(chemin, "wb").write(donnees)
    return donnees


# ------------------------------------------------------------------ noms de routes et lieux précis dans le texte
def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


ROUTES = re.compile(
    r"\b(Ring Road|[Pp]ériphérique|[Rr]ocade|(?:autoroute |l')?A ?\d{1,3}\b|RN ?\d{1,4}|RD ?\d{1,4}|[ND] ?\d{1,4}\b|"
    r"I-\d{1,3}|Interstate \d{1,3}|US-\d{1,3}|"
    r"(?:rue|avenue|boulevard|bd|route|quai|pont|place|chemin|allée|cours) (?:de la |du |des |de l'|d'|de )?"
    r"[A-ZÉÈ][\w'’-]+(?: [A-ZÉÈ][\w'’-]+){0,3}|"
    r"[A-Z][\w'-]+(?: [A-Z][\w'-]+){0,2} (?:Road|Street|Avenue|Boulevard|Highway|Freeway|Bridge|Drive|Expressway))")
LIEUX = re.compile(r"\b(?:à|près de|quartier de|quartier d'|au niveau de|vers|in|near|at) ([A-Z][\w'’-]+(?: [A-Z][\w'’-]+){0,2})")
GENERIQUES = {"peripherique": ["peripherique", "ring road", "ring", "periferico"], "rocade": ["rocade", "ring road", "beltway"],
              "ring road": ["ring road", "peripherique"]}


# (06/12, Fort Hood : « in October » pris pour un quartier → épingle « October » sur la carte) jamais un mois, un jour, une
# saison ni un mot courant
NON_LIEUX = {"janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre", "novembre",
             "decembre", "january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
             "november", "december", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche", "monday",
             "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "printemps", "ete", "automne", "hiver",
             "spring", "summer", "fall", "autumn", "winter", "the", "this", "that", "these", "those", "his", "her", "their",
             "its", "our", "a", "an", "which", "what", "when", "where", "who", "it", "he", "she", "they", "we", "you", "i",
             "le", "la", "les", "un", "une", "ce", "cette", "son", "sa", "ses", "leur", "il", "elle", "ils", "elles", "noel",
             "christmas", "court", "congress", "senate", "parliament", "today", "tomorrow", "yesterday", "midnight", "noon"}


def lieu_valable(nom):
    """Un nom de lieu possible : aucun de ses mots n'est un mois, un jour, une saison ou un mot courant, ni un nombre."""
    mots = norm(nom).split()
    return bool(mots) and not any(m in NON_LIEUX or m.isdigit() for m in mots)


def candidats(textes):
    """Noms de routes cités (le plus souvent d'abord) et lieux plus précis que la ville."""
    routes, lieux = {}, {}
    for t in textes:
        for m in ROUTES.finditer(t or ""):
            r = re.sub(r"^(?:autoroute |l')", "", m.group(1)).strip()
            r = re.sub(r"^(A|N|D|RN|RD) ?(\d+)$", r"\1\2", r)
            routes[r] = routes.get(r, 0) + 1
        for m in LIEUX.finditer(t or ""):
            if lieu_valable(m.group(1)):
                lieux[m.group(1)] = lieux.get(m.group(1), 0) + 1
    return sorted(routes, key=lambda k: -routes[k]), sorted(lieux, key=lambda k: -lieux[k])


def correspond(route, props):
    """La route citée est-elle cette route d'OpenStreetMap (nom, nom en français / anglais / latin, numéro) ?"""
    r = norm(route)
    noms = {norm(props.get(k, "")) for k in ("name", "name:fr", "name:en", "name:latin", "name_int") if props.get(k)}
    ref = norm(props.get("ref", "")).replace(" ", "")
    if re.fullmatch(r"(a|n|d|rn|rd|i|us|m|e) ?\d+", r):
        return r.replace(" ", "") in {x.replace(" ", "") for x in re.split(r"[;/]", ref) if x} or r.replace(" ", "") == ref
    variantes = GENERIQUES.get(r, [r])
    return any(v and any(v == n or f" {v} " in f" {n} " for n in noms) for v in variantes)


# ------------------------------------------------------------------ recherche de la route nommée autour du lieu
def _distance_m(a, b):
    (lon1, lat1), (lon2, lat2) = a, b
    x = math.radians(lon2 - lon1) * math.cos(math.radians((lat1 + lat2) / 2)); y = math.radians(lat2 - lat1)
    return 6371000 * math.hypot(x, y)


def _plus_proche(segments, ancre):
    """Point de la polyligne le plus proche de l'ancre et cap de la route à cet endroit (degrés depuis le nord)."""
    meilleur = None
    for ligne in segments:
        for a, b in zip(ligne, ligne[1:]):
            kx = math.cos(math.radians(ancre[1]))
            ax, ay, bx, by = (a[0] - ancre[0]) * kx, a[1] - ancre[1], (b[0] - ancre[0]) * kx, b[1] - ancre[1]
            dx, dy = bx - ax, by - ay
            u = max(0.0, min(1.0, -(ax * dx + ay * dy) / (dx * dx + dy * dy))) if dx or dy else 0.0
            p = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
            d = _distance_m(p, ancre)
            if meilleur is None or d < meilleur[0]:
                cap = (math.degrees(math.atan2(dx, dy)) + 360) % 180          # une route n'a pas de sens : 0 à 180°
                meilleur = (d, p, cap)
    return meilleur


def chercher_route(route, ancre, zooms=((12, 1), (14, 1)), telecharger=telecharger_tuile):
    """(distance en m, (lon, lat), cap, nom affiché) du point de la route nommée le plus proche de l'ancre, ou None."""
    for z, rayon in zooms:
        fx, fy = tuile_de(ancre[0], ancre[1], z)
        segments, nom_affiche = [], None
        for tx in range(int(fx) - rayon, int(fx) + rayon + 1):
            for ty in range(int(fy) - rayon, int(fy) + rayon + 1):
                try:
                    t = lire_tuile(telecharger(z, tx, ty), couches={"transportation_name"})
                except Exception:
                    continue
                for f in t.get("transportation_name", []):
                    if f["type"] == 2 and correspond(route, f["props"]):
                        nom_affiche = nom_affiche or f["props"].get("name:fr") or f["props"].get("name:latin") or f["props"].get("name") or route
                        segments += [[vers_lonlat(z, tx, ty, x, y) for x, y in ligne] for ligne in f["geom"]]
        if segments:
            d, p, cap = _plus_proche(segments, ancre)
            return d, p, cap, nom_affiche
    return None


def placer(script, articles=(), journal=print, trouver=None, chercher=chercher_route):
    """Pose `script["animation"]["reel"]` = {lat, lon, cap, nom, precision} (route / quartier) si l'endroit exact est trouvé."""
    anim = script.get("animation") or {}
    ville = anim.get("lieu") if isinstance(anim.get("lieu"), dict) else None
    if not ville or ville.get("lat") is None:
        return None
    if trouver is None:
        from .carte import trouver_lieu as trouver
    textes = [p.get("ecrit", "") for p in script.get("phrases") or []] + [a.get("texte", "")[:6000] for a in articles or []]
    routes, lieux = candidats(textes)
    centre = (float(ville["lon"]), float(ville["lat"]))
    ancre, quartier = centre, None
    for nom in lieux[:5]:                                   # un lieu plus précis que la ville, à moins de 40 km d'elle
        if norm(nom) in norm(ville.get("nom", "")) or not lieu_valable(nom):
            continue
        try:
            q = trouver(f"{nom}, {ville.get('nom', '')}") or trouver(nom)
        except Exception:
            q = None
        if q and _distance_m((float(q["lon"]), float(q["lat"])), centre) < 40000:
            ancre, quartier = (float(q["lon"]), float(q["lat"])), dict(q, nom=nom)
            break
    for route in routes[:4]:
        try:
            r = chercher(route, ancre)
        except Exception as e:
            journal(f"  🗺️ route « {route} » : données OpenStreetMap illisibles ({str(e)[:60]})")
            continue
        if r and r[0] < 25000:
            d, (lon, lat), cap, nom = r
            anim["reel"] = dict(lat=round(lat, 6), lon=round(lon, 6), cap=round(cap, 1), nom=nom, precision="route")
            journal(f"  🗺️ endroit exact : « {nom} » (OpenStreetMap), à {d / 1000:.1f} km de "
                    f"{quartier['nom'] if quartier else ville.get('nom', 'la ville')} — carte et 3D posées sur la vraie route")
            return anim["reel"]
    if quartier:
        anim["reel"] = dict(lat=round(ancre[1], 6), lon=round(ancre[0], 6), nom=quartier["nom"], precision="quartier")
        journal(f"  🗺️ endroit exact : {quartier['nom']} (plus précis que {ville.get('nom', 'la ville')})")
        return anim["reel"]
    return None
