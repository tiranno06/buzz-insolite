"""(25/12, Pompéi 4 : tout l'Empire romain à l'écran, jamais « Pompéi » ni « Misène » écrits) LES LIEUX DITS DANS LE RÉCIT.

Sans IA : le robot relève les noms propres de chaque phrase, demande à Wikipédia (en français) les coordonnées de leur page, et
garde ceux qui sont de vrais lieux précis (ville, cap, montagne…), jamais un pays ni une région. Avant l'an 1500, le lieu ANTIQUE
(Pleiades) d'abord ; le lieu d'une bataille connue (Wikidata) avant tout (Cannes d'Hannibal n'est pas Cannes de la Côte d'Azur).
Un lieu loin de la région du récit est un homonyme : refusé.

`poser(cartes, script, sujet)` :
- écrit sur chaque carte les lieux que ses phrases NOMMENT ;
- un sujet qui se passe autour d'UNE ville (Pompéi) : la caméra va sur place, de plus en plus près ;
- un grand sujet (un empire) : une phrase qui nomme une ville zoome sur la région de cette ville, sauf si elle raconte une
  conquête ou une étendue (là, tout l'empire doit se voir).
Au moindre doute, pas de nom sur la carte (une épingle au mauvais endroit est pire qu'aucune)."""
import json
import re
import urllib.parse

from .histoire_donnees import plat

NOM = re.compile(r"[A-ZÀ-Ý][\wà-ÿ’'-]*[\wà-ÿ](?:\s+(?:(?:de|du|des|la|le|les)\s+|l['’]|d['’])?[A-ZÀ-Ý][\wà-ÿ-]+)*")
PAS_UN_LIEU = {plat(x) for x in """Le La Les Un Une Des Du De En Et Mais Puis Alors Sauf Depuis Pendant Après Avant Quand Dans Sous Sur Vers Pour Par
 Avec Sans Il Elle Ils Elles On Tu Ce Cette Ces Son Sa Ses Leur Leurs Au Aux À Aujourd'hui Environ Plus Très Tout Toute Tous Imagine
 Pourtant Résultat Or Ainsi Donc Cependant Toutefois Même Seul Seule Seuls Désormais Bilan Car Ni
 Penses-tu Selon Enfin Ensuite Bientôt Soudain Chaque Deux Trois Quatre Cinq Six Sept Huit Neuf Dix Cent Mille Empire République
 Dieu Sénat Nord Sud Est Ouest Orient Occident Moyen Âge Antiquité Renaissance""".split()}
TROP_GRAND = {"country", "adm1st", "adm2nd", "waterbody", "river", "satellite", "camera"}
ETENDUE = re.compile(r"\bempire\b|\bs.etend|\bconqui|\bconquete|\bannex|\bterritoires?\b|\bfrontieres?\b|\bdomin|\bprovinces?\b|\bcontinent")
LOIN = 28.0                    # degrés entre un lieu et la région du récit, au plus
PRES = 4.0                     # un sujet est « local » si tous ses lieux tiennent à moins de 4° de sa ville
MAXI = 4                       # noms par carte
_CACHE = {}
# (27/12, Magellan : « Philippines » écrit comme une ville, car sa page dit « repère » et non « pays ») jamais une pastille de ville
PAYS_DITS = {plat(x) for x in """Philippines France Espagne Portugal Italie Allemagne Angleterre Royaume-Uni Irlande Belgique Pays-Bas Suisse Autriche
Hongrie Pologne Russie Ukraine Roumanie Bulgarie Grèce Turquie Serbie Croatie Suède Norvège Danemark Finlande Islande Maroc Algérie Tunisie Libye Égypte
Soudan Éthiopie Kenya Nigeria Mali Sénégal Congo Angola Mozambique Madagascar Syrie Liban Israël Jordanie Irak Iran Perse Afghanistan Pakistan Inde Chine
Mongolie Corée Japon Vietnam Cambodge Laos Thaïlande Birmanie Malaisie Indonésie Australie Canada États-Unis Mexique Cuba Haïti Guatemala Colombie Venezuela
Pérou Bolivie Chili Argentine Uruguay Paraguay Brésil Équateur Arabie Yémen Oman Arménie Géorgie Kazakhstan Ouzbékistan Moluques Antilles Caraïbes""".split()}
PASSAGE = re.compile(r"^(?:detroit|cap|baie|golfe|port|col|isthme)\b")    # un passage précis, même si sa page le classe « étendue d'eau »


def noms(phrase):
    """Noms propres d'une phrase, dans l'ordre (le nom entier : « Rio de Janeiro »)."""
    out = []
    for m in NOM.finditer(str(phrase or "")):
        n = re.sub(r"^(?:[LDSNJ]|Qu)['’]", "", m.group(0)).strip()
        mots = n.split()
        while mots and (plat(mots[0]) in PAS_UN_LIEU or not mots[0][0].isupper()):
            mots.pop(0)
        n = " ".join(mots)
        if len(n) >= 3 and n not in out:
            out.append(n)
    return out


def _lire_web(url):
    """Wikipédia répond parfois « trop de demandes » : on attend un peu, quatre essais au plus."""
    import time
    import urllib.error
    from .sources import _ouvrir
    for essai in range(4):
        try:
            return _ouvrir(url)
        except urllib.error.HTTPError as e:
            if e.code != 429 or essai == 3:
                raise
            time.sleep(4 * (essai + 1))


def _wikipedia(liste, lire=None):
    """{nom: (lat, lon)} des noms dont la page Wikipédia est un lieu précis. Une seule question pour 40 noms."""
    demander = [n for n in liste if n not in _CACHE]
    lire = lire or _lire_web
    for i in range(0, len(demander), 40):
        lot = demander[i:i + 40]
        q = urllib.parse.urlencode({"action": "query", "prop": "coordinates|pageprops", "ppprop": "disambiguation", "coprop": "type|dim|globe",
                                    "colimit": "max", "redirects": 1, "titles": "|".join(lot), "format": "json"})
        r = json.loads(lire(f"https://fr.wikipedia.org/w/api.php?{q}"))["query"]
        vers = {x["from"]: x["to"] for cle in ("normalized", "redirects") for x in r.get(cle) or []}
        pages = {p["title"]: p for p in (r.get("pages") or {}).values()}
        for n in lot:
            t = n
            for _ in range(3):
                t = vers.get(t, t)
            p = pages.get(t) or {}
            c = (p.get("coordinates") or [None])[0]
            petit = PASSAGE.match(plat(n)) and float((c or {}).get("dim") or 0) <= 300000
            bon = c and "pageprops" not in p and c.get("globe", "earth") == "earth" and (c.get("type") not in TROP_GRAND or petit)
            # une très grande zone sans nature dite n'est pas un point (mais « Herculanum : ruines, 1 000 km » est une faute de la page)
            # la redirection doit parler du même nom (« Sylla » → autre chose)
            bon = bon and plat(n)[:4] in plat(t) and (c.get("type") or float(c.get("dim") or 0) < 200000)
            _CACHE[n] = (round(c["lat"], 3), round(c["lon"], 3)) if bon else None
    return {n: _CACHE[n] for n in liste if _CACHE.get(n)}


def trouver(phrases, annees, journal=print, lire=None):
    """{nom: {nom, lat, lon}} des lieux sûrs nommés dans les phrases."""
    from . import histoire_donnees as HD
    par_nom = {}
    for k, p in enumerate(phrases):
        for n in noms(p):
            par_nom.setdefault(n, annees[k])
    try:
        wiki = _wikipedia(list(par_nom), lire)
    except Exception as e:
        journal(f"  📍 lieux : Wikipédia illisible ({str(e)[:70]})")
        wiki = {}
    out = {}
    for n, a in par_nom.items():
        bat = (HD.batailles_dites(f"la bataille de {n}", a) or HD.batailles_dites(f"la bataille du lac {n}", a)) if isinstance(a, int) else []
        antique = HD.lieu_antique(n) if isinstance(a, int) and a < 1500 else None
        if bat:
            lat, lon = bat[0]["lat"], bat[0]["lon"]
        elif n in wiki:                              # Wikipédia dit que c'est un lieu ; Pleiades donne sa place antique si c'est le même
            lat, lon = wiki[n]
            if antique and abs(antique["lat"] - lat) + abs(antique["lon"] - lon) < 1.0:
                lat, lon = antique["lat"], antique["lon"]
        else:
            continue
        out[n] = dict(nom=n[:24], lat=round(float(lat), 3), lon=round(float(lon), 3))
    return out


def _ecart(a, b):
    return max(abs(a["lat"] - b["lat"]), abs(a["lon"] - b["lon"]))


def _boite(pts, large):
    lo, la = [p["lon"] for p in pts], [p["lat"] for p in pts]
    cx, cy = (min(lo) + max(lo)) / 2, (min(la) + max(la)) / 2
    w = max(large, (max(lo) - min(lo)) * 1.5, (max(la) - min(la)) * 1.9)
    return [round(cx - w / 2, 3), round(cy - w * 0.36, 3), round(cx + w / 2, 3), round(cy + w * 0.36, 3)]


def _dedans(geometry, lat, lon, marge=0.25):
    """Le lieu est-il dans ce territoire (contours grossiers : à un quart de degré près) ?"""
    polys = {"Polygon": [geometry.get("coordinates")], "MultiPolygon": geometry.get("coordinates")}.get(geometry.get("type")) or []
    for dx, dy in ((0, 0), (marge, 0), (-marge, 0), (0, marge), (0, -marge)):
        x, y, dans = lon + dx, lat + dy, False
        for poly in polys:
            for anneau in poly:
                for (x0, y0, *_), (x1, y1, *_) in zip(anneau, anneau[1:]):
                    if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
                        dans = not dans
        if dans:
            return True
    return False


def voyage(avant, cadre, k=1.6):
    """D'où part la caméra avant un gros plan : jamais de si loin que la carte serait floue à l'arrivée."""
    (a0, b0, a1, b1), (c0, d0, c1, d1) = avant, cadre
    w, wa, cx, cy = c1 - c0, a1 - a0, (c0 + c1) / 2, (d0 + d1) / 2
    if w / k <= wa <= w * k and abs((a0 + a1) / 2 - cx) <= w and abs((b0 + b1) / 2 - cy) <= w:
        return avant
    h = (d1 - d0) * k / 2
    return [round(cx - w * k / 2, 3), round(cy - h, 3), round(cx + w * k / 2, 3), round(cy + h, 3)]


def _proches(lieux):
    """Sans les homonymes : un lieu loin de tous les autres est retiré (avec deux lieux, on ne sait pas lequel : la région tranche)."""
    if len(lieux) < 3:
        return lieux
    return {n: v for n, v in lieux.items() if sum(_ecart(v, w) <= LOIN for m, w in lieux.items() if m != n) >= (len(lieux) - 1) / 3}


def _verifier_places_ia(cartes, script, lieux, journal, lire=None):
    """(27/12, Magellan : San Julián posé 400 km trop au sud) une place que seule l'IA donnait est prise sur Wikipédia (par le nom complet que
    la phrase connaît, « Puerto San Julián ») ; Wikipédia ne la connaît pas : elle n'est pas écrite. Un pays n'est jamais une ville."""
    douteux = {v["nom"] for c in cartes for v in c.get("villes") or [] if v.get("_ia")}
    noms_ = {n: n for n in douteux | {n for p in script.get("phrases") or [] for n in noms(str(p.get("ecrit") or ""))} if n not in lieux}
    for n in list(noms_):
        for p in script.get("phrases") or []:
            e = str(p.get("entite") or "")
            if e != n and re.search(rf"\b{re.escape(plat(n))}$", plat(e)) and PASSAGE.match(plat(e).replace("puerto", "port")) and n in str(p.get("ecrit") or ""):
                noms_[n] = e
            # (27/12) « au port de San Julián » : la page s'appelle « Puerto San Julián »
            if noms_[n] == n and re.search(rf"\bport (?:de |d')?{re.escape(plat(n))}\b", plat(str(p.get("ecrit") or ""))):
                noms_[n] = f"Puerto {n}"
    try:
        wiki = _wikipedia(list(dict.fromkeys(e for n, e in noms_.items() if n in douteux or e != n)), lire)
    except Exception:
        return                                       # Wikipédia muet : on garde ce qu'on a
    for n, e in noms_.items():
        if e != n and wiki.get(e):
            lieux[n] = dict(nom=n[:24], lat=wiki[e][0], lon=wiki[e][1])
    for c in cartes:
        garde = []
        for v in c.get("villes") or []:
            if v.get("_ia") and plat(v["nom"]) not in PAYS_DITS:
                sur = lieux.get(v["nom"]) or (dict(lat=wiki[v["nom"]][0], lon=wiki[v["nom"]][1]) if wiki.get(v["nom"]) else None)
                if not sur:
                    journal(f"  📍 « {v['nom']} » : place inconnue de Wikipédia, pas écrite")
                    continue
                v = dict(nom=v["nom"], lat=sur["lat"], lon=sur["lon"])
            if plat(v["nom"]) not in PAYS_DITS:
                garde.append(v)
        c["villes"] = garde


def poser(cartes, script, sujet=None, journal=print, lire=None):
    """Écrit les lieux nommés sur les cartes et règle leur cadre (`_zoom`). Renvoie le nombre de lieux écrits."""
    ph = [str(p.get("ecrit") or "") for p in script.get("phrases") or []]
    annees = [None] * len(ph)
    for c in cartes:
        for k in c["phrases"]:
            annees[k] = c.get("annee")
    lieux = _proches(trouver(ph[:-1], annees[:-1], journal, lire))
    _verifier_places_ia(cartes, script, lieux, journal, lire)
    titre = plat(f"{(sujet or {}).get('titre') or ''} {script.get('sujet_titre') or ''}")
    foyer = next((v for n, v in lieux.items() if re.search(rf"\b{re.escape(plat(n))}\b", titre)), None)
    dits = [v for k, p in enumerate(ph[:-1]) for n, v in lieux.items() if n in noms(p)]
    local = bool(foyer) and sum(_ecart(foyer, v) <= PRES for v in dits) >= max(3, 0.7 * len(dits)) and not ETENDUE.search(titre)
    nb = 0
    for i, c in enumerate(cartes):
        ici = [v for k in c["phrases"] for n, v in lieux.items() if n in noms(ph[k])]
        if local:
            ici = [v for v in ici if _ecart(foyer, v) <= PRES] or [foyer]
            if foyer not in ici:
                ici = ici + [foyer]
        else:
            region = c.get("_cadre") if c.get("_geo") else None          # hors de la région coloriée : un homonyme
            if region:
                ici = [v for v in ici if region[0] - 12 <= v["lon"] <= region[2] + 12 and region[1] - 12 <= v["lat"] <= region[3] + 12]
        c["villes"] = list(c.get("villes") or [])
        deja = {plat(v["nom"]) for v in c.get("villes") or []}
        for v in ici:
            if plat(v["nom"]) not in deja and plat(v["nom"]) not in PAYS_DITS and len(c["villes"]) < MAXI:
                deja.add(plat(v["nom"]))
                c["villes"].append(dict(v))
                nb += 1
        texte = plat(" ".join(ph[k] for k in c["phrases"]))
        if local:                                     # de plus en plus près, sans jamais deux fois le même cadre de suite
            c["_zoom"] = _boite(ici, 13.0 if i <= 1 else (0.9, 1.4, 0.7)[i % 3])
            c["_local"] = i > 1
            if c["_local"]:                           # de tout près, seul compte le territoire où se trouve la ville
                c["_geo"] = [(t, g) for t, g in c.get("_geo") or [] if _dedans(g, foyer["lat"], foyer["lon"])][:1]
        elif i and ici and not ETENDUE.search(texte):
            c["_zoom"] = _boite(ici, 16.0)
        elif i > 1 and cartes[i - 1].get("_zoom") and cartes[i - 1].get("_sur") and c.get("annee") == cartes[i - 1].get("annee") \
                and not ETENDUE.search(texte):
            # (25/12, Cannes : à la phrase d'après, la caméra repartait sur toute la Méditerranée) même année, aucun autre lieu dit :
            # le récit est toujours au même endroit, la caméra y reste et s'approche encore un peu
            ici = cartes[i - 1]["_sur"]
            c["_zoom"] = _boite(ici, 16.0 if cartes[i - 1]["_zoom"][2] - cartes[i - 1]["_zoom"][0] < 15 else 11.0)
            c["villes"] += [dict(v) for v in ici if plat(v["nom"]) not in deja and plat(v["nom"]) not in PAYS_DITS]
        if c.get("_zoom") and ici:
            c["_sur"] = ici
    if nb:
        journal(f"  📍 lieux écrits sur les cartes : {', '.join(dict.fromkeys(v['nom'] for c in cartes for v in c.get('villes') or []))}"
                + (f" (sujet local autour de {foyer['nom']})" if local else ""))
    return nb
