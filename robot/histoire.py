"""« L'Histoire en cartes » (12/12, 1re niche choisie par l'auteur) : la réalisation d'une vidéo d'histoire.

Le texte (écrit d'après les pages Wikipédia du sujet, format `histoire` d'ecrire.FORMATS) est raconté sur une CARTE DU MONDE
où les VRAIES frontières de chaque époque apparaissent, grandissent et s'effacent (robot/frontieres.py, historical-basemaps).

1. Une IA cartographe lit les phrases et dit, pour chaque passage, l'ANNÉE racontée, les TERRITOIRES à colorer (choisis
   dans la liste des noms de la carte de cette année : jamais un nom inventé), les villes et les flèches (conquêtes,
   trajets). `valider` garde seulement ce qui est sûr : année plausible, nom présent sur la carte de l'époque, ville citée
   dans le texte ou les sources, coordonnées dans la zone.
2. Sans IA : l'année dite dans chaque phrase (sinon celle d'avant) et les territoires dont le nom contient un mot-clé du
   catalogue (« Mongol », « Khanate »…).
3. Le storyboard : une scène carte par passage (même cadre pour toute la vidéo : la caméra ne saute pas), le territoire
   d'avant qui s'efface pendant que celui de l'époque suivante apparaît, l'année affichée en grand (horloge `chrono` du
   moteur), puis la question finale. Aucune frontière d'aujourd'hui dessinée par-dessus.
"""
import difflib
import re

from . import frontieres as F
from . import ia
from .noms_fr import ville as nom_francais

COULEURS = ("rouge", "jaune", "bleu", "vert", "violet", "orange")
SECOURS_COULEURS = ("rouge", "orange", "jaune", "violet")   # sans IA : le sujet en tons chauds, d'une carte à l'autre

CONSIGNE = """Tu es CARTOGRAPHE pour une vidéo TikTok d'histoire. On te donne les phrases numérotées du texte dit, et pour
plusieurs années la LISTE EXACTE des territoires présents sur la carte du monde de cette année-là.
Pour raconter le texte sur la carte, découpe-le en CARTES successives (une carte = 1 ou 2 phrases qui se suivent ; toutes les
phrases sauf la dernière, qui est la question, doivent être couvertes, dans l'ordre). Pour chaque carte :
- "phrases" : les numéros des phrases ;
- "annee" : l'année RACONTÉE dans ces phrases (nombre ; négatif avant Jésus-Christ, ex. -323) ;
- "territoires" : 1 à 4 territoires à colorer, NOMS RECOPIÉS EXACTEMENT de la liste de l'année la plus proche AVANT
  l'année racontée (jamais un nom qui n'y est pas) : {"nom": "...", "couleur": "rouge" (celui dont parle l'histoire) /
  "bleu" (l'adversaire) / "jaune" / "vert" / "violet", "etiquette": "NOM EN FRANÇAIS, 22 signes au plus"} ;
- "villes" : 0 à 3 villes CITÉES dans le texte ou les sources : {"nom": "nom FRANÇAIS, écrit comme dans le texte", "lat": .., "lon": ..} ;
- "fleches" : 0 à 2 mouvements racontés (conquête, trajet, invasion) : {"de": "nom d'une ville", "vers": "nom d'une ville"} ;
- "etiquette" : 3 à 5 mots qui résument la carte (« LA PRISE DE PÉKIN »), seulement des mots du texte.
Rien d'inventé : un territoire, une ville, une flèche, une année doivent venir du texte ou des sources.
Réponds en JSON : {"titre": "titre court de 6 mots au plus avec UN mot entre **", "zone": "le continent ou la région",
"cartes": [...]}"""


def nom_annee(a):
    """Année affichée : « 1206 », « 323 av. J.-C. »."""
    try:
        a = int(a)
    except (TypeError, ValueError):
        return ""
    return f"{-a} av. J.-C." if a < 0 else str(a)


AV_JC = r"(?:av(?:ant|\.)?\s*J\.?-?\s*C\.?|avant\s+notre\s+ère|av\.?\s*n\.?\s*è\.?)"


# (16/12, vidéo de Rome) mots qui annoncent une ANNÉE juste après eux : « en 14 », « dès -264 », « vers l'an 9 »
INTRO_ANNEE = r"(?:\b(?:en|dès|des|vers|depuis|jusqu'en|jusqu’en|année|l'an|l’an|an|in|by|since)\s+)"
MOIS_ANNEE = r"(?:janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre)"
PAS_UNE_ANNEE = r"\s*(000|km|kilom|m\b|mètres|habitants|soldats|hommes|morts|ans\b|%|millions?|milliers?|°|h\b|heures?|jours?|mois|minutes?)"


def annees_negatives_en_clair(t):
    """(16/12, vidéo de Rome : l'IA avait écrit « En -390, … », « Dès -264, … ») une année avant Jésus-Christ s'écrit
    « 390 av. J.-C. » à l'écran comme à la voix ; jamais un signe moins (lu « 390 » après J.-C. par le reste du robot :
    frise « 390 av. J.-C. – 390 », horloge et planches fausses). Seulement après un mot qui annonce une année ou en tête de
    phrase, jamais devant une unité (« -20 °C », « -5 % »)."""
    def rempl(m):
        suite = str(t)[m.end():m.end() + 14].lower()
        if re.match(PAS_UNE_ANNEE, suite):
            return m.group(0)
        return f"{m.group(1)}{int(m.group(2))} av. J.-C."
    return re.sub(rf"((?:^|{INTRO_ANNEE}|\(|,\s))[-−–](\d{{1,4}})\b(?!\s*(?:av|avant)\b)", rempl, str(t or ""), flags=re.I)


# (23/12, Pompéi) « inférieur au VEI six de l'éruption de 1700 av. J.-C. » : l'année d'une COMPARAISON n'est pas celle du récit
# (l'horloge finissait sur « 1700 av. J.-C. » pendant l'éruption de 79)
COMPARAISON = re.compile(r"\b(?:inf[ée]rieur|sup[ée]rieur|comparable|semblable|[ée]quivalent)e?s?\s+(?:à|au|aux)\b", re.I)


def siecle_dit(t):
    """(1re année, dernière année) du 1er siècle cité (« Au VIe s. av. J.-C. » → (-600, -501)), ou None."""
    m = re.search(rf"\b([IVX]+)(?:er|e|ème)\s*(?:si[èe]cle|s\.)\s*({AV_JC})?", str(t or ""))
    if not m:
        return None
    from .nombres import romain
    n = romain(m.group(1))
    if not n or n > 21:
        return None
    # (24/12, Pompéi 3) « avant le VIe siècle, probablement au VIIIe siècle av. J.-C. » : l'ère est dite une seule fois, à la fin
    avant = m.group(2) or re.search(rf"^[^.!?\d]*\b[IVX]+(?:er|e|ème)\s*(?:si[èe]cle|s\.)\s*{AV_JC}", str(t)[m.end():])
    return (-100 * n, -100 * n + 99) if avant else (100 * n - 99, 100 * n)


def annees_dites(t):
    """Les années citées dans une phrase, dans l'ordre (« 1206 », « 323 avant J.-C. », « en 1914 »).
    (16/12, Rome) « En -390 » = 390 av. J.-C. ; « En 14, Auguste… » = l'an 14 (une année de moins de 100 n'est lue qu'après
    un mot qui annonce une année : « en », « dès », « vers », « l'an »…)."""
    out = []
    t = str(t or "")
    compare = COMPARAISON.search(t)
    if compare:
        t = t[:compare.start()]
    for m in re.finditer(rf"(?<![\w,.])([-−–])?(\d{{1,4}})\b\s*({AV_JC})?", t):
        signe, v, av = m.group(1), int(m.group(2)), m.group(3)
        suite = t[m.end():m.end() + 14].lower()
        avant = t[max(0, m.start() - 14):m.start()]
        annonce = bool(re.search(rf"{INTRO_ANNEE}$", avant, re.I)) or not avant.strip()
        # (22/12, Rome empire) « entre 149 et 146 av. J.-C. » : les DEUX années sont avant J.-C. (149 était lu « l'an 149 », et le
        # récit devait raconter en l'an 149 une révolte de l'an 149 avant J.-C.) ; elles descendent (149 > 146)
        plage = None if av or signe else re.match(rf"\s*(?:et|à|au|jusqu['’]en|puis(?:\s+en)?|ou|[-–/])\s*(\d{{1,4}})\s*{AV_JC}", t[m.end():], re.I)
        if av or (plage and v > int(plage.group(1))):
            out.append(-v)
        elif re.match(PAS_UNE_ANNEE, suite):
            continue
        elif signe and annonce and 1 <= v <= 9999:
            out.append(-v)
        elif signe:
            continue
        elif (not annonce and not re.search(rf"(?:{MOIS_ANNEE}|\b(?:entre|et|à|ou|puis|jusqu'à|jusqu’à))\s+$", avant, re.I)
              and re.match(r"\s*[a-zà-ÿ]", suite) and not re.match(r"\s*(?:et|à|au|ou|av|apr|avant|après|ap)\b", suite)):
            continue                                 # (19/12, Rome : « plus de 210 théories » = l'an 210) un nombre suivi d'un nom
        elif 100 <= v <= 2030 or (1 <= v < 100 and re.search(rf"(?:{INTRO_ANNEE}|\b{MOIS_ANNEE}\s+)$", avant, re.I) and re.match(r"\s*[,.:;]|\s+(apr|ap\.|après)", suite)):
            out.append(v)
    return out


# (19/12, « Comment Rome est devenue un empire » refaite : la carte et l'horloge restaient sur « 27 av. J.-C. » pendant
# « Sous le règne de Trajan, l'Empire atteint sa plus grande extension » et « L'empereur Hadrien fait bâtir… ») : une phrase
# qui nomme un souverain sans dire d'année prend la vraie date de son règne (début ; fin pour l'apogée ou sa mort)
REGNES = {"auguste": (-27, 14), "octave auguste": (-27, 14), "tibere": (14, 37), "caligula": (37, 41), "claude": (41, 54),
          "neron": (54, 68), "vespasien": (69, 79), "titus": (79, 81), "domitien": (81, 96), "nerva": (96, 98), "trajan": (98, 117),
          "hadrien": (117, 138), "antonin le pieux": (138, 161), "marc aurele": (161, 180), "commode": (180, 192),
          "septime severe": (193, 211), "caracalla": (211, 217), "aurelien": (270, 275), "diocletien": (284, 305),
          "constantin": (306, 337), "julien": (361, 363), "theodose": (379, 395), "justinien": (527, 565), "clovis": (481, 511),
          "charlemagne": (768, 814), "attila": (434, 453), "gengis khan": (1206, 1227), "ogedei": (1229, 1241),
          "kubilai khan": (1260, 1294), "kubilai": (1260, 1294), "tamerlan": (1370, 1405), "soliman le magnifique": (1520, 1566),
          "louis xiv": (1643, 1715), "pierre le grand": (1682, 1725), "napoleon": (1804, 1815), "napoleon ier": (1804, 1815),
          "alexandre le grand": (-336, -323), "darius ier": (-522, -486), "xerxes": (-486, -465), "cyrus": (-559, -530),
          "ramses ii": (-1279, -1213), "qin shi huang": (-221, -210)}
TITRE_REGNE = r"(?:sous|regne de|regne d'|l'empereur|empereur|l'imperatrice|le roi|la reine|le khan|le grand khan|le sultan|le calife|le pharaon)"


def annee_implicite(t):
    """L'année d'une phrase SANS date qui nomme un souverain (« Sous le règne de Trajan » → 117 pour l'apogée, sinon le
    début du règne), ou None."""
    if annees_dites(t):
        return None
    p = _plat(t)
    for nom, (debut, fin) in sorted(REGNES.items(), key=lambda x: -len(x[0])):
        if re.search(rf"\b{TITRE_REGNE}\s+(?:(?:le|la) )?(?:\w+ )?{re.escape(nom)}\b", p) or re.search(
                rf"^(?:\w+ ){{0,2}}{re.escape(nom)}\b", p):
            if re.search(r"plus grande|apogee|extension maximale|atteint son|a sa mort|meurt|mort de", p):
                return fin
            return debut
    return None


APOGEES = {"roman empire": 117, "empire romain": 117, "mongol empire": 1279, "empire mongol": 1279, "ottoman": 1683,
           "alexander": -323, "achaemenid": -500, "empire perse": -500, "aztec": 1519, "inca": 1527, "carolingian": 814,
           "napoleon": 1812, "british empire": 1920, "empire britannique": 1920, "han": 100, "tang": 742, "umayyad": 740,
           "abbasid": 850, "macedon": -323}


def apogee_dite(t, sujet=None):
    """Année de l'apogée réelle quand l'accroche parle de l'apogée (« À son apogée… », « à son plus grand »), d'après les
    mots-clés du sujet ou le nom de l'empire dit dans la phrase ; sinon None."""
    p = _plat(t)
    if not re.search(r"apogee|plus grande (etendue|extension)|a son (plus grand|sommet)|au sommet de sa puissance", p):
        return None
    cands = [str(k).lower() for k in (sujet or {}).get("cles") or []] + [p]
    for nom, a in APOGEES.items():
        if any(re.search(rf"(?<![a-z]){re.escape(nom)}", c) for c in cands):
            return a
    return None


def _cle_apogee(t, sujet=None):
    p = _plat(t)
    cands = [str(k).lower() for k in (sujet or {}).get("cles") or []] + [p]
    return next((nom for nom in APOGEES if any(re.search(rf"(?<![a-z]){re.escape(nom)}", c) for c in cands)), "")


def annees_effectives(t):
    """Années dites, sinon l'année du règne du souverain nommé."""
    d = annees_dites(t)
    if d:
        return d
    a = annee_implicite(t)
    return [a] if a is not None else []


def _plat(x):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(x or "").lower()) if not unicodedata.combining(c))


def nom_de_carte(nom, annee):
    """Le nom EXACT du territoire sur la carte de l'année (majuscules, petites fautes de l'IA corrigées), ou None."""
    liste = F.noms(annee)
    if not nom or not liste:
        return None
    exacts = {n.lower(): n for n in liste}
    if str(nom).strip().lower() in exacts:
        return exacts[str(nom).strip().lower()]
    proches = difflib.get_close_matches(str(nom).strip(), liste, n=1, cutoff=0.86)
    return proches[0] if proches else None


def territoires_par_cles(annee, cles, maxi=4):
    """Secours sans IA : les territoires de la carte dont le nom contient un mot-clé du sujet."""
    out = []
    for c in cles or []:
        for n in F.noms(annee):                      # (19/12, chute de Rome : « Hun » prenait « Tuyuhun », au Tibet) début de mot
            if re.search(rf"(?<![a-z]){re.escape(c.lower())}", n.lower()) and n not in out:
                out.append(n)
    return out[:maxi]


def _dans(nom, textes):
    p = _plat(nom)
    return len(p) >= 3 and any(p in _plat(t) for t in textes)


EN_MER = re.compile(r"\b(?:flottes?|navires?|caravelles?|nefs?|voiliers?|galeres?|leve(?:nt)? l'ancre|met(?:tent)? les voiles|traversee|naviguent?|"
                    r"oceans?|pacifique|atlantique|cap (?:de |horn|virgenes)|detroit|eaux|la victoria)\b")


def en_mer(ph, ks):
    """(26/12, Magellan : un cheval galopait vers le cap Virgenes, un trait tout droit traversait l'Afrique) le trajet raconté se fait en
    bateau : sa route n'est pas connue, donc pas de flèche (les vrais trajets connus sont dessinés par « voyage »)."""
    return any(EN_MER.search(_plat(ph[k].get("ecrit")).replace("’", "'")) for k in ks if k < len(ph))


def _ville(v, textes):
    """Une ville citée dans le texte ou les sources ; coordonnées confirmées par GeoNames si possible."""
    if not isinstance(v, dict) or not _dans(v.get("nom"), textes):
        return None
    try:
        lat, lon = float(v.get("lat")), float(v.get("lon"))
    except (TypeError, ValueError):
        lat = lon = None
    g = None
    try:
        from .carte import _geonames
        from .histoire_donnees import lieu_antique
        an = v.get("annee")
        # (19/12, Rome refaite : « Carthage » de GeoNames = une ville des États-Unis) avant l'an 1500, le lieu ANTIQUE
        # (Pleiades) d'abord ; une ville d'aujourd'hui loin de la place donnée par l'IA (homonyme) est refusée
        g = lieu_antique(v["nom"]) if not isinstance(an, int) or an < 1500 else None
        if not g:
            g = _geonames(str(v["nom"]))
            if g and lat is not None and abs(g["lat"] - lat) + abs(g["lon"] - lon) > 25:
                g = None
        if not g:                                    # (12/12) ville antique (Alésia, Carthage…) : Pleiades
            g = lieu_antique(v["nom"])
        if not g:                                    # (18/12) ville du passé datée : OpenHistoricalMap (CC0, GitHub seulement)
            from . import ohm
            g = ohm.lieu(v["nom"], v.get("annee"))
        if g:
            lat, lon = float(g["lat"]), float(g["lon"])
    except Exception:
        pass
    if lat is None or not (-80 <= lat <= 84 and -180 <= lon <= 180):
        return None
    out = dict(nom=nom_francais(v["nom"], textes)[:24], lat=round(lat, 3), lon=round(lon, 3))
    if not g:
        out["_ia"] = True                            # (27/12) place donnée par l'IA seule : vérifiée par lieux.poser
    if g and g.get("source") == "ohm":
        out["source"] = "ohm"                        # crédit « OpenHistoricalMap » dans la description
    return out


def _court(t, n=26):
    from .affichage import couper_au_mot
    from .phonetique import avec_accents                  # (16/12, Rome) « L'APOGEE » → « L'APOGÉE »
    return couper_au_mot(avec_accents(re.sub(r"\s+", " ", str(t or "")).strip()).upper(), n)


def etiquette_entiere(t, n=26):
    """(27/12, Magellan : « CINQ NAVIRES, COURSE », « RETOUR DU VICTORIA, SEULS ») trop longue : la 1re idée entière, jamais un bout de la 2e."""
    from .affichage import finir
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    morceaux = re.split(r"\s*[,;:·]\s*", t)
    if len(morceaux) > 1 and len(morceaux[-1].split()) < 2 or len(t) > n:
        t = morceaux[0]
    court = _court(t, n)
    return court if len(court) >= len(t) else finir(court)


def valider(brut, script, sujet=None, articles=(), journal=print):
    """Cartes sûres, dans l'ordre, qui couvrent toutes les phrases sauf la question."""
    ph = script["phrases"]
    n = len(ph)
    textes = [p["ecrit"] for p in ph] + [a.get("texte") or "" for a in articles or []]
    sujet = sujet or {}
    cartes, prises = [], set()
    for c in (brut or {}).get("cartes") or [] if isinstance(brut, dict) else []:
        if not isinstance(c, dict):
            continue
        ks = sorted({int(k) for k in c.get("phrases") or [] if str(k).isdigit() and int(k) < n - 1} - prises)
        if not ks:
            continue
        try:
            annee = int(c.get("annee"))
        except (TypeError, ValueError):
            dites = [a for k in ks for a in annees_dites(ph[k]["ecrit"])]
            annee = dites[0] if dites else None
        if annee is None or not -5000 <= annee <= 2030:
            journal(f"  🗺️ carte écartée (année « {c.get('annee')} » impossible)")
            continue
        carte = F.annee_proche(annee)
        terr = []
        for i, t in enumerate(c.get("territoires") or []):
            t = t if isinstance(t, dict) else {"nom": t}
            vrai = nom_de_carte(t.get("nom"), annee)
            if not vrai:
                journal(f"  🗺️ territoire « {t.get('nom')} » absent de la carte de {nom_annee(carte)} : retiré")
                continue
            if any(x["nom"] == vrai for x in terr):
                continue
            col = t.get("couleur") if t.get("couleur") in COULEURS else COULEURS[len(terr) % len(COULEURS)]
            terr.append(dict(nom=vrai, couleur=col, etiquette=_court(t.get("etiquette") or vrai, 22)))
        if not terr:
            terr = [dict(nom=x, couleur=SECOURS_COULEURS[i % len(SECOURS_COULEURS)], etiquette=_court(x, 22))
                    for i, x in enumerate(territoires_par_cles(annee, sujet.get("cles")))]
        villes = [v for v in (_ville(dict(v, annee=annee) if isinstance(v, dict) else v, textes)
                              for v in (c.get("villes") or [])[:3]) if v]
        fleches = []
        connues = {_plat(v["nom"]): v for cc in cartes for v in cc["villes"]} | {_plat(v["nom"]): v for v in villes}
        for f in [] if en_mer(ph, ks) else (c.get("fleches") or [])[:2]:
            if isinstance(f, dict):
                fr = lambda x: connues.get(_plat(x)) or connues.get(_plat(nom_francais(x, textes)))   # noqa: E731 — l'IA garde parfois le nom anglais
                a, b = fr(f.get("de")), fr(f.get("vers"))
                if a and b and a is not b:
                    fleches.append(dict(de=[a["lat"], a["lon"]], vers=[b["lat"], b["lon"]]))
        etiq = str(c.get("etiquette") or "")
        mots = re.findall(r"[a-zà-ÿ]{4,}", _plat(etiq))
        if mots and not all(any(m in _plat(t) for t in textes) for m in mots):
            etiq = ""                                     # étiquette avec des mots inventés : retirée
        prises |= set(ks)
        cartes.append(dict(phrases=ks, annee=annee, carte=carte, territoires=terr, villes=villes, fleches=fleches,
                           etiquette=etiquette_entiere(etiq)))
    cartes.sort(key=lambda c: c["phrases"][0])
    return cartes


def secours(script, sujet=None):
    """Cartes d'après le texte seul : l'année dite (sinon celle d'avant), les territoires des mots-clés du sujet."""
    sujet = sujet or {}
    ph = script["phrases"]
    annee = None
    cartes = []
    for k in range(len(ph) - 1):
        dites = annees_dites(ph[k]["ecrit"])
        if dites:
            annee = dites[0]
        elif annee is None:                          # (12/12) accroche sans date : l'année de la 1re phrase datée qui suit
            suite = [a for j in range(k + 1, len(ph) - 1) for a in annees_dites(ph[j]["ecrit"])]
            annee = suite[0] if suite else (sujet.get("debut") if isinstance(sujet.get("debut"), int) else None)
        if annee is None:
            continue
        if cartes and cartes[-1]["annee"] == annee and len(cartes[-1]["phrases"]) < 2:
            cartes[-1]["phrases"].append(k)
            continue
        terr = territoires_par_cles(annee, sujet.get("cles"))
        cartes.append(dict(phrases=[k], annee=annee, carte=F.annee_proche(annee), villes=[], fleches=[], etiquette="",
                           territoires=[dict(nom=x, couleur=SECOURS_COULEURS[i % len(SECOURS_COULEURS)], etiquette=_court(x, 22))
                                        for i, x in enumerate(terr)]))
    return cartes


def couvrir(cartes, script, sujet=None):
    """Chaque phrase (sauf la question) a sa carte : une phrase oubliée garde la carte d'avant (ou prend celle d'après)."""
    n = len(script["phrases"])
    cartes = [dict(c, phrases=list(c["phrases"])) for c in cartes if c.get("phrases")]
    if not cartes:
        cartes = secours(script, sujet)
    if not cartes:
        return []
    for k in range(n - 1):
        if any(k in c["phrases"] for c in cartes):
            continue
        avant = [c for c in cartes if c["phrases"][0] < k]
        (avant[-1] if avant else cartes[0])["phrases"].append(k)
    for c in cartes:
        c["phrases"] = sorted(set(c["phrases"]))
    # les phrases d'une carte se suivent (sinon la carte est coupée en deux)
    out = []
    for c in sorted(cartes, key=lambda c: c["phrases"][0]):
        bloc = [c["phrases"][0]]
        for k in c["phrases"][1:]:
            if k == bloc[-1] + 1:
                bloc.append(k)
            else:
                out.append(dict(c, phrases=bloc)); bloc = [k]
        out.append(dict(c, phrases=bloc))
    return sorted(out, key=lambda c: c["phrases"][0])


def pas_d_avenir(cartes, script, journal=print):
    """(16/12, vidéo de Rome : la carte de -27 montrée pendant « en -32, guerres civiles ») une carte ne montre jamais un
    état PLUS TARDIF que l'année dite dans sa phrase : les phrases d'avant l'année de la carte reçoivent leur propre carte,
    à l'année qu'elles disent (territoires gardés s'ils existent à cette date, sinon remplis d'après le sujet)."""
    ph = script["phrases"]
    out = []
    for c in cartes:
        an = c.get("annee") if isinstance(c.get("annee"), int) else c.get("carte")
        if not isinstance(an, int):
            out.append(c); continue
        avant = []
        for k in c["phrases"]:
            dites = annees_effectives(ph[k].get("ecrit") or "") if 0 <= k < len(ph) else []
            if dites and max(dites) < an:
                avant.append((k, max(dites)))
            else:
                break
        if not avant or len(avant) == len(c["phrases"]):
            if avant:                                # toute la carte est « dans le futur » : on la ramène à son année
                a0 = avant[0][1]
                c = dict(c, annee=a0, carte=F.annee_proche(a0))
                journal(f"  🗺️ carte ramenée à {nom_annee(a0)} (l'année dite dans sa phrase)")
            out.append(c); continue
        a0 = avant[0][1]
        try:
            existants = set(F.noms(F.annee_proche(a0)))
        except Exception:
            existants = set()
        terr = [dict(t) for t in c.get("territoires", []) if t.get("nom") in existants]
        out.append(dict(c, phrases=[k for k, _ in avant], annee=a0, carte=F.annee_proche(a0), territoires=terr,
                        fleches=[], etiquette=""))
        out.append(dict(c, phrases=[k for k in c["phrases"] if k not in {k for k, _ in avant}]))
        journal(f"  🗺️ carte de {nom_annee(an)} coupée : {len(avant)} phrase(s) d'avant ({nom_annee(a0)}) ont leur carte")
    return out


ECART_PASSE = 4             # (17/12) une carte plus ANCIENNE de plus de 4 ans que l'année dite = carte périmée (476 ≠ 468)


def _territoires_a(annee, anciens, sujet):
    """Territoires d'une carte avancée à `annee` : les mêmes s'ils existent encore, sinon ceux des mots-clés du sujet."""
    terr = []
    for t in anciens or []:
        vrai = nom_de_carte(t.get("nom"), annee)
        if vrai and not any(x["nom"] == vrai for x in terr):
            terr.append(dict(t, nom=vrai))
    for i, x in enumerate(territoires_par_cles(annee, (sujet or {}).get("cles"))):
        if not any(t["nom"] == x for t in terr):
            terr.append(dict(nom=x, couleur=SECOURS_COULEURS[(len(terr)) % len(SECOURS_COULEURS)], etiquette=_court(x, 22)))
    return terr[:4]


def pas_de_passe(cartes, script, sujet=None, journal=print):
    """(17/12, vidéo de la Chute de Rome : la carte de 380 restée à l'écran pendant 395, 405, 410, 450, 476 et 535 — l'empire
    ne rétrécissait jamais, la chute n'était jamais montrée ; et une carte de 323 av. J.-C. dans un récit de 250 à 535) :
    1) une phrase qui dit une année PLUS TARDIVE que sa carte (plus de 4 ans) a sa propre carte à cette année (les
    territoires suivent : mêmes noms s'ils existent encore, sinon ceux des mots-clés du sujet à cette date) ;
    2) une carte dont l'année sort de la période racontée (100 ans de marge) prend l'année de la phrase datée la plus proche.
    Rien n'est inventé : seulement les frontières de l'époque dite."""
    ph = script.get("phrases") or []
    dites = {k: annees_effectives(ph[k].get("ecrit") or "") for k in range(len(ph))}
    toutes = [a for v in dites.values() for a in v]
    out = []
    for c in cartes:
        an = c.get("annee")
        if not isinstance(an, int) or not c.get("phrases"):
            out.append(c); continue
        if toutes and not c.get("accroche") and not (min(toutes) - 100 <= an <= max(toutes) + 100):
            k0 = c["phrases"][0]
            proches = sorted((abs(j - k0), v[0]) for j, v in dites.items() if v)
            a0 = proches[0][1]
            journal(f"  🗺️ carte de {nom_annee(an)} hors de la période racontée : {nom_annee(a0)}")
            c = dict(c, annee=a0, carte=F.annee_proche(a0), territoires=_territoires_a(a0, c.get("territoires"), sujet),
                     fleches=[], etiquette="")
            an = a0
        bloc, cur = [], dict(c, phrases=[])
        for k in c["phrases"]:
            d = max(dites.get(k) or [an]) if dites.get(k) else None
            if d is not None and d > cur["annee"] + ECART_PASSE and cur["phrases"]:
                bloc.append(cur)
                cur = dict(c, phrases=[], annee=d, carte=F.annee_proche(d), villes=[], fleches=[], etiquette="",
                           territoires=_territoires_a(d, cur.get("territoires"), sujet), accroche=False)
                journal(f"  🗺️ carte avancée à {nom_annee(d)} (année dite, la carte de {nom_annee(an)} était périmée)")
            elif d is not None and d > cur["annee"] + ECART_PASSE:
                cur = dict(cur, annee=d, carte=F.annee_proche(d), territoires=_territoires_a(d, cur.get("territoires"), sujet))
                journal(f"  🗺️ carte avancée à {nom_annee(d)} (année dite, la carte de {nom_annee(an)} était périmée)")
            cur["phrases"].append(k)
        bloc.append(cur)
        out.extend(bloc)
    return sorted(out, key=lambda c: c["phrases"][0])


def sans_retour(cartes, script, sujet=None, journal=print):
    """(20/12, Chute de Rome r3 : « 476 » puis « L'autorité centrale s'effondre… » sur une carte de 460) le récit avance dans
    le temps : une carte dont aucune phrase ne dit d'année ne revient jamais avant la carte précédente (l'accroche et la
    question, qui montrent l'ensemble, ne comptent pas)."""
    ph = script.get("phrases") or []
    n = len(ph)
    plus_tard = None
    out = []
    for c in sorted(cartes, key=lambda c: (c.get("phrases") or [0])[0]):
        an, ks = c.get("annee"), c.get("phrases") or []
        if not isinstance(an, int) or c.get("accroche") or not ks or ks[0] == 0 or ks[-1] >= n - 1:
            out.append(c); continue
        datee = any(annees_effectives(ph[k].get("ecrit") or "") for k in ks if k < n)
        if not datee and plus_tard is not None and an < plus_tard - ECART_PASSE:
            journal(f"  🗺️ carte de {nom_annee(an)} après celle de {nom_annee(plus_tard)} : avancée à {nom_annee(plus_tard)}")
            c = dict(c, annee=plus_tard, carte=F.annee_proche(plus_tard), fleches=[], etiquette="",
                     territoires=_territoires_a(plus_tard, c.get("territoires"), sujet))
            an = plus_tard
        plus_tard = an if plus_tard is None else max(plus_tard, an)
        out.append(c)
    return out


def _vide(c):
    return not (c.get("territoires") or c.get("villes") or c.get("fleches") or c.get("pays"))


# (18/12, Mongols du 15/12 : carte sombre et VIDE pendant les phrases 1 et 2 — en 1203, Cliopatria n'a aucun État mongol) :
# une carte encore vide allume la RÉGION du peuple ou du pays nommé dans sa phrase (pays d'aujourd'hui de Natural Earth,
# en voile léger, avec le nom dit) ; rien de nommé = rien d'allumé (jamais inventé)
REGIONS = (
    (r"steppes? mongol|\bmongol", "MNG", "STEPPES MONGOLES"), (r"\bchin(?:e|ois)", "CHN", "CHINE"),
    (r"\bjapon", "JPN", "JAPON"), (r"\bcor[ée]e", "KOR", "CORÉE"), (r"\binde\b|\bindien", "IND", "INDE"),
    (r"\bperse|\biran", "IRN", "PERSE"), (r"\begypt|\b[ée]gypt", "EGY", "ÉGYPTE"), (r"\bgr[eè]c[ei]?|\bgrecs?\b", "GRC", "GRÈCE"),
    (r"\bmac[ée]doin", "GRC", "MACÉDOINE"), (r"\brom(?:e|ain)", "ITA", "ITALIE"), (r"\bgaul", "FRA", "GAULE"),
    (r"\bfranc(?:e|s)\b", "FRA", "FRANCE"), (r"\bespagn|\bib[ée]ri", "ESP", "ESPAGNE"), (r"\banglet|\banglais", "GBR", "ANGLETERRE"),
    (r"\bturc|\bottoman|\banatoli", "TUR", "ANATOLIE"), (r"\brusse|\brus['’]|\brussie", "RUS", "RUSSIE"),
    (r"\barabi|\barabe", "SAU", "ARABIE"), (r"\bscandinav|\bnorv[eè]g|\bviking", "NOR", "SCANDINAVIE"),
    (r"\bmexi|\baztèque|\bazt[eè]que", "MEX", "MEXIQUE"), (r"\bp[ée]rou|\binca", "PER", "PÉROU"),
)


def _sans_accents(x):
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFD", str(x or "").lower()) if unicodedata.category(ch) != "Mn")


def nomme_dans(nom, texte):
    """Le nom (ou un de ses mots de 4 lettres et plus) est écrit dans le texte."""
    n, t = _sans_accents(nom), _sans_accents(texte)
    if not n:
        return False
    return n in t or any(len(w) >= 4 and re.search(rf"\b{re.escape(w)}\b", t) for w in re.findall(r"[\w-]+", n)
                         if w not in ("khan", "roi", "empereur", "grand", "saint"))


def region_dite(texte):
    t = str(texte or "").lower()
    for motif, iso, nom in REGIONS:
        if re.search(motif, t):
            return dict(iso=iso, couleur="rouge", etiquette=nom)
    return None


def _aire_du_sujet(c, sujet):
    """Superficie (km²) des territoires du SUJET sur une carte (mots-clés du sujet ; sinon le 1er territoire de la carte) :
    l'apogée est la carte où l'empire est le plus GRAND, pas celle qui a le plus de territoires."""
    noms = [t.get("nom") for t in c.get("territoires") or [] if t.get("nom")]
    cles = [str(k).lower() for k in (sujet or {}).get("cles") or []]
    du_sujet = [n for n in noms if any(re.search(rf"(?<![a-z]){re.escape(k)}", n.lower()) for k in cles)] or noms[:1]
    if not du_sujet or c.get("annee") is None:
        return 0.0
    try:
        return sum(F.aire_km2(g) for g in F.formes(c["annee"], du_sujet).values())
    except Exception:
        return 0.0


def remplir_vides(cartes, script, sujet=None, journal=print):
    """(12/12, Mongols r3 : « rien de ce qui est dit n'est montré » sur les écrans 1 et 2 — carte de 1162 sans territoire,
    « Khamag Mongol » absent des frontières de l'époque) : 1) une carte vide prend les territoires des mots-clés du sujet
    À SON ANNÉE (données de l'époque, rien d'inventé) ; 2) l'accroche SANS date montre l'empire à son plus grand (la carte
    qui a le plus de territoires) : c'est le fait le plus fort, raconté ensuite."""
    sujet = sujet or {}
    ph = script.get("phrases") or []
    for c in cartes:
        if _vide(c) and c.get("annee") is not None and sujet.get("cles"):
            terr = territoires_par_cles(c["annee"], sujet.get("cles"))
            if terr:
                c["territoires"] = [dict(nom=x, couleur=SECOURS_COULEURS[i % len(SECOURS_COULEURS)], etiquette=_court(x, 22))
                                    for i, x in enumerate(terr)]
                journal(f"  🗺️ carte de {c['annee']} sans territoire : {', '.join(terr[:3])} (mots-clés du sujet)")
        if _vide(c):
            r = next((region_dite(ph[k].get("ecrit")) for k in c.get("phrases") or [] if k < len(ph)
                      and region_dite(ph[k].get("ecrit"))), None)
            if r:
                c["pays"] = [r]
                journal(f"  🗺️ carte de {c.get('annee')} sans territoire : région {r['etiquette']} allumée (nommée dans la phrase)")
    a_apo = apogee_dite(ph[0].get("ecrit") if ph else "", sujet)
    if len(ph) >= 3 and cartes and a_apo is not None:
        # (19/12, « Pourquoi Rome est tombée » : « À son apogée, l'Empire romain allait de l'Arménie à l'Atlantique » montrait
        # l'empire DÉJÀ coupé en deux, en 395) l'accroche qui parle de l'apogée montre la carte de l'apogée réelle
        terr = _territoires_a(a_apo, [], sujet) or [
            dict(nom=x, couleur="rouge", etiquette=_court(x, 22)) for x in territoires_par_cles(
                a_apo, [{"empire romain": "roman empire", "empire mongol": "mongol empire"}.get(k, k)
                        for k in [_cle_apogee(ph[0].get("ecrit"), sujet)] if k])]
        if terr:
            premiere = next((c for c in cartes if 0 in c["phrases"]), None)
            if premiere is not None:
                premiere["phrases"] = [k for k in premiere["phrases"] if k != 0]
                cartes = [c for c in cartes if c["phrases"]]
            cartes.insert(0, dict(phrases=[0], annee=a_apo, carte=F.annee_proche(a_apo), villes=[], fleches=[], etiquette="",
                                  territoires=terr[:1], _suite=False, accroche=True))
            journal(f"  🗺️ accroche : l'apogée réelle ({nom_annee(a_apo)})")
            return sorted(cartes, key=lambda c: c["phrases"][0])
    if len(ph) >= 3 and cartes and not annees_dites(ph[0].get("ecrit") or ""):
        plein = [c for c in cartes if not _vide(c) and 0 not in c["phrases"]]
        if plein:
            apogee = max(plein, key=lambda c: (_aire_du_sujet(c, sujet), len(c.get("territoires") or []), c.get("annee") or 0))
            premiere = next((c for c in cartes if 0 in c["phrases"]), None)
            if premiere is not None and (_vide(premiere) or premiere is not apogee):
                premiere["phrases"] = [k for k in premiere["phrases"] if k != 0]
                cartes = [c for c in cartes if c["phrases"]]
                cartes.insert(0, dict(apogee, phrases=[0], etiquette="", _suite=False, accroche=True))
                journal(f"  🗺️ accroche : l'empire à son plus grand ({apogee.get('annee')})")
    return sorted(cartes, key=lambda c: c["phrases"][0])


RYTHME_MAX_S = 6.5           # (12/12, règle TikTok, resserrée après la vidéo des Mongols : 14 s sur la même carte) une
                             # carte change au moins toutes les 9 s ; la caméra se déplace à chaque carte


def duree_estimee(p):
    return max(1.5, len(str(p.get("ecrit") or "").split()) / 3.5)


def rythmer(cartes, ph):
    """Une carte qui resterait plus de 9 s à l'écran est coupée en deux scènes (la 2e relance la caméra)."""
    out = []
    for c in cartes:
        bloc = list(c["phrases"])
        while len(bloc) >= 2 and sum(duree_estimee(ph[k]) for k in bloc) > RYTHME_MAX_S:
            m = max(1, len(bloc) // 2)
            out.append(dict(c, phrases=bloc[:m]))
            c = dict(c, etiquette="", _suite=True)
            bloc = bloc[m:]
        out.append(dict(c, phrases=bloc))
    return out


# (12/12, proposition n° 15) chiffres racontés : compteur qui grimpe + comparaison CALCULÉE (jamais inventée)
UNITES = (("millions? de km[²2]|millions? de kilomètres carrés", 1e6, "km²"), ("km[²2]|kilomètres carrés", 1, "km²"),
          ("millions? d'habitants", 1e6, "habitants"), ("millions? de (soldats|cavaliers|guerriers|hommes)", 1e6, "soldats"),
          ("(soldats|cavaliers|guerriers|hommes)", 1, "soldats"), ("habitants", 1, "habitants"), ("km\\b|kilomètres", 1, "km"))
REFERENCES_KM2 = (("l'Europe", 10.18e6), ("la France", 0.552e6), ("les États-Unis", 9.83e6), ("l'Australie", 7.69e6))


def compteur_de(phrase):
    """{valeur, unite, texte, comparaison} pour un chiffre fort dit dans la phrase, sinon None."""
    t = str(phrase or "").replace("\u202f", " ").replace("\xa0", " ")
    for motif, mult, unite in UNITES:
        m = re.search(r"(\d+(?:[ .]\d{3})*(?:,\d+)?)\s*(" + motif + r")", t, re.I)
        if not m:
            continue
        brut = m.group(1).replace(" ", "").replace(".", "").replace(",", ".")
        try:
            v = float(brut) * mult
        except ValueError:
            continue
        if v < 1000 and unite != "km²":
            continue
        comp = ""
        if unite == "km²" and v >= 1e6:              # l'Europe pour un empire, la France pour un plus petit pays
            nom, aire = REFERENCES_KM2[0] if v >= 5e6 else REFERENCES_KM2[1]
            k = v / aire
            if k >= 1.5:
                comp = f"≈ {round(k)} fois {nom}" if k >= 9.5 else f"≈ {str(round(k, 1)).replace('.', ',')} fois {nom}"
        return dict(valeur=v, unite=unite, texte=m.group(0).strip(), comparaison=comp)
    return None


def _cadre_de(c):
    """Cadre (ouest, sud, est, nord) d'une carte : ses territoires, leurs étapes et ses villes, 14° au moins de large,
    jamais plus au sud que 50° S (vidéo des Mongols : l'Antarctique en bande grise en bas de chaque image)."""
    geos = [g for _, g in c.get("_geo") or []] + [g for et in (c.get("_etapes") or {}).values() for _, g in et]
    b = F.boite(geos) if geos else None
    pts = c.get("villes") or []
    if pts:
        lo = [v["lon"] for v in pts]; la = [v["lat"] for v in pts]
        b = [min(lo) - 2, min(la) - 2, max(lo) + 2, max(la) + 2] if not b else \
            [min(b[0], min(lo) - 2), min(b[1], min(la) - 2), max(b[2], max(lo) + 2), max(b[3], max(la) + 2)]
    if not b:
        return None
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    w, h = max(14.0, b[2] - b[0]), max(10.0, b[3] - b[1])
    b = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
    b[1] = max(b[1], -50.0)
    b[3] = min(b[3], 78.0)
    return [round(x, 2) for x in b]


def franciser(cartes, journal=print):
    """Étiquettes des territoires en FRANÇAIS (noms_fr : manuel → Wikidata → règles → grande IA)."""
    from . import noms_fr
    noms = sorted({t["nom"] for c in cartes for t in c["territoires"]})
    if not noms:
        return {}
    wikis = {}
    try:
        from . import cliopatria
        wikis = {n: cliopatria.wiki_de(n) for n in noms}
    except Exception:
        pass
    fr = noms_fr.traduire(noms, wikis, journal)
    for c in cartes:
        for t in c["territoires"]:
            e = t.get("etiquette") or ""
            t["fr"] = fr.get(t["nom"], t["nom"])
            if not e or noms_fr.anglais(e) or e.strip().upper() == t["nom"].strip().upper():
                t["etiquette"] = _court(fr.get(t["nom"], t["nom"]), 22)
    journal("  🇫🇷 noms des territoires : " + ", ".join(f"{n} → {fr[n]}" for n in noms[:6]))
    return fr


GENERIQUES = {"empire", "royaume", "republique", "cite", "cites", "etat", "etats", "de", "du", "des", "la", "le", "les", "l", "d",
              "grand", "grande", "occident", "orient", "romain", "romaine", "sultanat", "khanat", "califat", "dynastie"}


def place_du_nom(etiquette, geometry, annee):
    """(25/12, Cannes : une pastille de ville « ROME » en pleine mer, « CARTHAGE » en Sardaigne) où écrire le nom d'un territoire : sur
    la vraie ville s'il porte le nom de sa ville (avec la pastille), sinon au milieu de son plus grand morceau, SANS pastille."""
    from .histoire_donnees import lieu_antique
    from .lieux import _dedans
    from .plans_histoire import centre
    v = lieu_antique(etiquette) if etiquette and isinstance(annee, int) and annee < 600 else None
    if v and _dedans(geometry, v["lat"], v["lon"], 0.6):
        return dict(place=[round(v["lon"], 3), round(v["lat"], 3)], ville=True)
    c = centre(geometry)
    return dict(place=[c[1], c[0]]) if c else {}


def etiquette_juste(t, geometry, annee):
    """(19/12, « Pourquoi Rome est tombée » refaite : en 476, l'empire d'ORIENT étiqueté « EMPIRE D'OCCIDENT » ; en 50 av. J.-C.
    la République étiquetée « EMPIRE ROMAIN ») le nom écrit sur un territoire doit être le sien :
    1. un nom donné par l'IA qui ne partage aucun mot propre avec le vrai nom du territoire est remplacé par la traduction ;
    2. Rome avant 27 av. J.-C. = « RÉPUBLIQUE ROMAINE » ;
    3. « OCCIDENT » sur une forme centrée à l'est de la Grèce (ou « ORIENT » à l'ouest de l'Italie) est inversé."""
    from .plans_histoire import centre
    e = str(t.get("etiquette") or "")
    vrai = str(t.get("fr") or t.get("nom") or "")
    propres = lambda x: {w for w in re.split(r"[^a-z]+", _plat(x)) if len(w) >= 3 and w not in GENERIQUES}
    ref = {w[:3] for w in propres(vrai) | propres(t.get("nom") or "")}
    if e and vrai and propres(vrai) and not ({w[:3] for w in propres(e)} & ref):
        e = _court(vrai, 22)
    # (23/12, Pompéi : l'Empire romain étiqueté « CENDRES », « ÉRUPTION », « LE VÉSUVE ») son vrai nom n'a que des mots
    # « génériques » (empire, romain) : la règle d'avant ne le regardait pas
    elif e and vrai and propres(e) and re.search(r"\brom(?:e|ain|aine|an)\b", _plat(f"{vrai} {t.get('nom')}")) and not any(w.startswith("rom") for w in propres(e)):
        e = _court(vrai, 22)
    p = _plat(e or vrai)
    if isinstance(annee, int) and annee < -27 and re.search(r"\bempire romain\b|\broman empire\b", p):
        e = "RÉPUBLIQUE ROMAINE"
    c = centre(geometry) if geometry else None
    if c and e:
        lon = c[1]
        if "OCCIDENT" in e.upper() and lon > 20:
            e = e.upper().replace("OCCIDENT", "ORIENT")
        elif "ORIENT" in e.upper() and "ORIENTAL" not in e.upper() and lon < 12:
            e = e.upper().replace("ORIENT", "OCCIDENT")
        elif isinstance(annee, int) and annee >= 395 and _plat(e) in ("empire romain", "roman empire") and lon > 20:
            e = "EMPIRE D'ORIENT"
    return e or _court(vrai, 22)


def _globe_voulu():
    try:
        from .commun import reglages
        return (reglages().get("video") or {}).get("globe_ouverture", True) is not False
    except Exception:
        return True


def _racines(t, n=4):
    return {m[:n] for m in re.findall(r"[a-z]{4,}", _plat(t))} - {"dans", "pour", "avec", "sous", "plus", "tout", "toute"}


def phrase_de_l_etiquette(etiq, ks, ph):
    """(16/12, vidéo de Rome : « LA FONDATION DE L'EMPIRE » affichée pendant « en -32, guerres civiles ») l'étiquette d'une
    carte va sur la phrase de la carte qui partage le plus de mots avec elle ; aucune = l'étiquette n'est pas affichée."""
    r = _racines(etiq)
    if not r:
        return None
    best, score = None, 0
    for k in ks:
        if 0 <= k < len(ph):
            sc = len(r & _racines(ph[k].get("ecrit") or ""))
            if sc > score:
                best, score = k, sc
    return best


def dans_le_cadre(villes, cadre):
    """(27/12, Magellan : « Détroit de Magellan » écrit au bord de la carte des Philippines) un lieu hors du cadre n'est pas écrit."""
    if not cadre:
        return villes
    x0, y0, x1, y1 = cadre
    dx, dy = (x1 - x0) * 0.25, (y1 - y0)             # l'écran est plus haut que large : il montre plus au nord et au sud
    return [v for v in villes if x0 - dx <= v["lon"] <= x1 + dx and y0 - dy <= v["lat"] <= y1 + dy]


def sans_doublon_de_nom(formes, points):
    """(16/12, vidéo de Rome : « Rome » (la ville) et « ROME » (le territoire) l'un sous l'autre) un territoire qui porte
    le nom d'une ville affichée perd son étiquette."""
    villes = {_plat(v.get("nom")) for v in points}
    for f in formes:
        if _plat(f.get("etiquette")) in villes:
            f["etiquette"] = ""
        elif f.get("etiquette"):                     # (24/12) « SAINT-EMPIRE ROMAIN » écrit deux fois l'un sous l'autre
            villes.add(_plat(f["etiquette"]))
    return formes


def storyboard(cartes, script, titre="", zone="", source="", sujet=None):
    """La réalisation (même forme que les autres : realisateur.pour_rendu la met en secondes)."""
    ph = script["phrases"]
    n = len(ph)
    cartes = rythmer(cartes, ph)
    from . import recit
    chapitres = recit.chapitres_du_script(script) if script.get("chapitres") else [""] * n
    for c in cartes:
        noms = [t["nom"] for t in c["territoires"]]
        try:
            g = F.formes(c["carte"], noms)
        except Exception:
            g = {}
        c["_geo"] = [(t, g[t["nom"]]) for t in c["territoires"] if t["nom"] in g]
    # (12/12, Cliopatria) l'empire GRANDIT, VITE (1,5 à 2 s, comme un compteur) au début de la carte : avant, sur 80 % de la
    # scène, l'année défilait encore (« 1236 ») pendant que la voix disait « en 1271 »
    precedente = None
    for c in cartes:
        c["_etapes"] = {}
        if precedente is not None and c["carte"] > precedente and not c.get("_suite"):
            for t, _ in c["_geo"]:
                try:
                    et = F.etapes(t["nom"], precedente, c["carte"])
                except Exception:
                    et = []
                if len(et) >= 2:
                    c["_etapes"][t["nom"]] = et
        precedente = c["carte"]
        c["_cadre"] = _cadre_de(c)
    try:                                             # (25/12) villes DITES écrites sur la carte, caméra au plus près du récit
        from . import lieux, ombrage
        if ombrage.actif():
            lieux.poser(cartes, script, sujet)
    except Exception as e:
        print(f"  📍 lieux impossibles ({str(e)[:80]})")
    tout = [gg for c in cartes for _, gg in c["_geo"]]
    cadre_tout = F.boite(tout) if tout else None
    if cadre_tout:
        cadre_tout = [cadre_tout[0], max(cadre_tout[1], -50.0), cadre_tout[2], min(cadre_tout[3], 78.0)]
    try:                                             # (12/12) Réglages → style des cartes : satellite ou vieux parchemin
        from .commun import reglages
        style = (reglages().get("video") or {}).get("carte_style") or "espace"
    except Exception:
        style = "relief"                             # (12/12) relief en couleurs de Natural Earth par défaut
    espace = None                                    # (22/12) la nuit vue de l'espace, ou le duel pour une guerre
    if style == "espace":
        from .spectacle import carte as carte_spectacle
        espace = carte_spectacle(" ".join(str(x or "") for x in ((sujet or {}).get("titre"), titre, script.get("titre"))),
                                 [[t for t, _ in c["_geo"]] for c in cartes])
    PART_CROISSANCE = 0.3
    scenes, avant, cadre_avant = [], [], None
    for i, c in enumerate(cartes):
        premiere = i == 0
        formes = [dict(geometry=gg, couleur=t["couleur"], etiquette="" if c.get("_local") else etiquette_juste(t, gg, c.get("annee")),
                       a=(0.6 if premiere else 0.15) + 0.2 * j)
                  for j, (t, gg) in enumerate(c["_geo"])]
        for f, (t, _) in zip(formes, c["_geo"]):
            f.update(place_du_nom(f["etiquette"], f["geometry"], c["annee"]))
            et = c["_etapes"].get(t["nom"])
            if et:
                f["etapes"] = [dict(f=round(PART_CROISSANCE * k / (len(et) - 1), 3), annee=a, geometry=g) for k, (a, g) in enumerate(et)]
        cadre = c["_cadre"] or cadre_tout
        if premiere and cadre_tout:
            cadre = cadre_tout                       # l'accroche montre tout l'empire, puis la caméra va où l'histoire commence
        cadre = c.get("_zoom") or cadre
        if c.get("_zoom"):                           # pays dont le milieu est hors du cadre : son nom resterait collé au bord
            for f in formes:
                x, y = f.get("place") or (None, None)
                if x is not None and not (cadre[0] < x < cadre[2] and cadre[1] < y < cadre[3]):
                    f["etiquette"] = ""
        sc = dict(type="carte", phrases=c["phrases"], histoire=True, annee=c["annee"], annee_carte=c["carte"],
                  formes=formes, formes_avant=[dict(geometry=f["geometry"], couleur=f["couleur"]) for f in avant],
                  points=[{x: y for x, y in v.items() if x != "_ia"} for v in dans_le_cadre(c["villes"], c.get("_zoom"))], fleches=[dict(f, a=1.0 + 0.4 * j, duree=1.8, cavalier=not isinstance(c["annee"], int) or c["annee"] < 1870) for j, f in enumerate(c["fleches"])],
                  frontieres_actuelles=False, plan=False, cadrer_zones=True, satellite=style not in ("parchemin", "espace"),
                  parchemin=style == "parchemin", nuit=False, inclinaison=0 if espace else 16, **({"espace": espace} if espace else {}),
                  fond_carte="relief" if style == "relief" else "satellite",
                  depart_zoom=1.7 if premiere else 1.0, zoom_duree=2.4 if premiere else 1.6, marge=1.12,
                  etiquettes=[])
        if c.get("pays") and not formes:
            sc["pays"] = [dict(x) for x in c["pays"]]
        k_et = phrase_de_l_etiquette(c.get("etiquette") or "", c["phrases"], ph)
        if k_et is not None:
            sc["etiquettes"] = [dict(texte=c["etiquette"], phrase=k_et)]
        sans_doublon_de_nom(sc["formes"], sc["points"])
        if any(v.get("source") == "ohm" for v in sc["points"]):
            from .ohm import CREDIT as CREDIT_OHM
            sc.setdefault("credits", []).append(CREDIT_OHM)
        if cadre:
            sc["cadre"] = cadre
        if cadre_avant and cadre and cadre_avant != cadre:
            sc["cadre_avant"] = cadre_avant          # (12/12, proposition n° 10) la caméra VOYAGE d'une carte à l'autre
            if c.get("_zoom") or cartes[i - 1].get("_zoom"):
                from .lieux import voyage
                sc["cadre_avant"] = voyage(cadre_avant, cadre)
        if c.get("_local"):
            sc["relief_local"] = True
        cadre_avant = cadre or cadre_avant
        # (12/12) batailles RACONTÉES dans la scène (Wikidata, CC0) : épingle ⚔️ à leur vrai lieu
        from . import histoire_donnees as HD
        deja = {_plat(v["nom"]) for v in sc["points"]}
        for k in c["phrases"]:
            for b in HD.batailles_dites(ph[k]["ecrit"], c["annee"]):
                if _plat(b["nom"]) not in deja and len(sc["points"]) < 5:
                    deja.add(_plat(b["nom"]))
                    # (25/12) « Zama » puis « bataille de Zama » l'un sous l'autre : un seul nom, celui de la bataille
                    sc["points"] = [v for v in sc["points"] if v.get("bataille") or not re.search(rf"\b{re.escape(_plat(v['nom']))}$", _plat(b["nom"]))]
                    sc["points"].append(dict(nom="⚔️ " + b["nom"][:28], lat=b["lat"], lon=b["lon"], bataille=True))
        # (18/12, demande de l'auteur) VRAI TRAJET de la campagne racontée : les batailles réelles (Wikidata) du même
        # conflit, dans l'ordre des dates, reliées par une ligne qui avance de bataille en bataille
        if isinstance(c["annee"], int) and not sc.get("campagne"):
            mots_sujet = [str(x) for x in ((sujet or {}).get("fr") or []) + ((sujet or {}).get("en") or [])]
            mots_sujet += [str((sujet or {}).get("titre") or script.get("sujet_titre") or "")]
            for k in c["phrases"]:
                if k == 0:
                    continue                         # jamais sur l'accroche
                a_k = (annees_dites(ph[k]["ecrit"]) or [c["annee"]])[0]
                suiv = [x for j in range(k + 1, len(ph)) for x in annees_dites(ph[j]["ecrit"]) if x > a_k]
                trajet = HD.campagne(ph[k]["ecrit"], a_k, suiv[0] if suiv else a_k + 10, mots_sujet, cadre)
                if trajet:
                    sc["campagne"] = dict(pts=trajet, phrase=k, moderne=a_k >= 1870)
                    sc.setdefault("credits", []).append(HD.CREDIT_CAMPAGNES)
                    # la caméra VOYAGE jusqu'au trajet (vu de loin, il ne mesurait que quelques centimètres)
                    boite = HD.cadre_campagne(trajet)
                    if cadre and boite != cadre:
                        sc["cadre_avant"] = sc.get("cadre_avant") or cadre
                        sc["cadre"] = cadre_avant = boite
                    break
        if cadre:
            texte_tout = " ".join(p["ecrit"] for p in ph) + " " + str(titre or script.get("titre") or "")
            voies = HD.voies_romaines(cadre, c["annee"], texte_tout)
            if voies:
                sc["lignes"] = voies
                sc.setdefault("credits", []).append(HD.CREDIT_VOIES)
            mer = HD.routes_maritimes(cadre, c["annee"], texte_tout)   # (18/12) lignes de navigation romaines (ORBIS)
            if mer:
                sc["lignes"] = mer + (sc.get("lignes") or [])
                sc.setdefault("credits", []).append(HD.CREDIT_ORBIS)
            for k in c["phrases"]:                   # (18/12) un VOYAGE raconté : chemin le plus rapide et sa durée (ORBIS)
                if k == 0 or sc.get("campagne", {}).get("phrase") == k:
                    continue
                v = HD.voyage(ph[k]["ecrit"], (annees_dites(ph[k]["ecrit"]) or [c["annee"]])[0], texte_tout)
                if v:
                    sc["voyage"] = dict(v, phrase=k)
                    if not sc.get("campagne"):           # la caméra va jusqu'au voyage
                        boite = HD.cadre_campagne([dict(lon=x, lat=y) for x, y in v["pts"]])
                        if boite != cadre:
                            sc["cadre_avant"] = sc.get("cadre_avant") or cadre
                            sc["cadre"] = cadre_avant = boite
                    if HD.CREDIT_ORBIS not in sc.setdefault("credits", []):
                        sc["credits"].append(HD.CREDIT_ORBIS)
                    break
        # chiffre fort de la carte : compteur + comparaison calculée
        for k in c["phrases"]:
            cp = compteur_de(ph[k]["ecrit"])
            if cp:
                sc["compteur"] = dict(cp, a=0.6)
                break
        # (12/12, proposition n° 12) portrait d'époque (domaine public) de la personne citée pour la 1re fois
        for k in c["phrases"]:
            pt = (script.get("_portraits") or {}).get(str(k))
            # (18/12, Mongols du 15/12 : portrait de Hülegü sur « les Mongols prennent Bagdad ») : un portrait seulement si
            # sa personne est NOMMÉE dans la phrase
            if pt and not nomme_dans(pt.get("nom"), ph[k].get("ecrit")):
                continue
            if pt:
                sc["portrait"] = dict(pt, a=0.5, phrase=k)
                sc.setdefault("credits", []).append(pt.get("credit") or "Portraits : Wikimedia Commons (domaine public)")
                break
        scenes.append(sc)
        avant = formes
    for sc0, c in zip(scenes, cartes):              # la suite d'une carte coupée : rien ne réapparaît, la caméra relance
        if c.get("_suite"):
            sc0["formes_avant"] = []
            sc0["fleches"] = []
            sc0["depart_zoom"], sc0["zoom_duree"] = 1.1, 3.0
            sc0.pop("cadre_avant", None)
            for f in sc0["formes"]:
                f["a"] = 0.0
                f.pop("etapes", None)
    # (12/12, règle TikTok de la boucle) la question s'affiche sur la PREMIÈRE carte : la dernière image ressemble à la
    # première, la vidéo repart sans coupure visible
    if scenes:
        boucle = {k: v for k, v in scenes[0].items() if k not in ("formes_avant", "fleches", "etiquettes", "points", "compteur",
                                                                 "portrait", "cadre_avant")}
        boucle.update(phrases=[n - 1], boucle=True, depart_zoom=1.0, zoom_duree=600.0,
                      formes=[{**{k: v for k, v in f.items() if k != "etapes"}, "a": 0.0} for f in scenes[0]["formes"]],
                      formes_avant=[dict(geometry=f["geometry"], couleur=f["couleur"]) for f in avant], points=[], fleches=[], etiquettes=[])
        if cadre_avant and scenes[0].get("cadre") and cadre_avant != scenes[0]["cadre"]:
            boucle["cadre_avant"] = cadre_avant
            if any(c.get("_zoom") for c in cartes):
                from .lieux import voyage
                boucle["cadre_avant"] = voyage(cadre_avant, boucle["cadre"])
            boucle["zoom_duree"] = 1.8
        scenes.append(boucle)
    question = script.get("question") or ph[-1]["ecrit"]
    scenes.append(dict(type="question", phrases=[n - 1], etiquettes=[], texte=question))
    # (12/12, idée n° 9 du rapport) GLOBE D'OUVERTURE : la Terre tourne jusqu'à la région, puis s'efface sur la 1re carte (ajouté
    # après les cartes, juste avant la question qui reste la dernière : dessiné par-dessus les cartes)
    if scenes[0].get("cadre") and _globe_voulu() and not espace:   # vue de l'espace : la courbure de la Terre y est déjà
        c0 = scenes[0]["cadre"]
        scenes.insert(len(scenes) - 1, dict(type="globe", phrases=[scenes[0]["phrases"][0]], lon=round((c0[0] + c0[2]) / 2, 2),
                              lat=round(max(-60.0, min(70.0, (c0[1] + c0[3]) / 2)), 2), duree_globe=2.6, sans_voile=True))
    # horloge : l'année DITE (celle de la carte), avec le chapitre du plan en 5 temps ; quand l'empire grandit, les années
    # défilent très vite (même chapitre) et s'arrêtent sur l'année dite
    chrono, vu = [], None
    for c in cartes:
        a = nom_annee(c["annee"])
        if c["phrases"][0] == 0 and not annees_dites(ph[0]["ecrit"]):
            continue                                 # (12/12) l'accroche sans date n'affiche pas d'année (jamais une année qui recule)
        chap = chapitres[c["phrases"][0]] if c["phrases"][0] < len(chapitres) else ""
        etapes_annees = sorted({e["annee"] for f in next((sc["formes"] for sc in scenes if sc.get("phrases") == c["phrases"]), [])
                                for e in f.get("etapes") or [] if e["annee"] < c["annee"]})
        if len(etapes_annees) >= 2 and a:
            k = len(etapes_annees)
            for j, x in enumerate(etapes_annees):
                nx = nom_annee(x)
                if nx and nx != vu:
                    chrono.append(dict(phrase=c["phrases"][0], fin_phrase=c["phrases"][-1] + 1, f=round(PART_CROISSANCE * j / k, 3),
                                       heure=nx, chapitre=chap, groupe=chap or a))
                    vu = nx
            chrono.append(dict(phrase=c["phrases"][0], fin_phrase=c["phrases"][-1] + 1, f=PART_CROISSANCE, heure=a,
                               chapitre=chap, groupe=chap or a))
            vu = a
        elif a and a != vu:
            chrono.append(dict(phrase=c["phrases"][0], heure=a, chapitre=chap, groupe=chap or a))
            vu = a
    t = str(titre or script.get("titre") or "")[:60]
    if "**" not in t and t.split():
        mots = t.split()
        j = max(range(len(mots)), key=lambda x: len(mots[x]))
        mots[j] = f"**{mots[j]}**"
        t = " ".join(mots)
    ans = [c["annee"] for c in cartes if isinstance(c.get("annee"), int)]
    periode = " – ".join(dict.fromkeys(x for x in (nom_annee(min(ans)), nom_annee(max(ans))) if x)) if ans else ""
    from .affichage import couper_au_mot
    ombre = ombre_locale = None
    try:                                             # (12/12) relief ombré sous les frontières (GitHub seulement)
        from . import ombrage
        if cadre_tout and ombrage.actif():
            ombre = ombrage.calculer(cadre_tout, relief=bool(espace))
        proches = [c["_zoom"] for c in cartes if c.get("_local")]
        if espace and proches and ombrage.actif():   # gros plans : un relief plus fin autour de la ville du récit
            cx, cy = sum(b[0] + b[2] for b in proches) / 2 / len(proches), sum(b[1] + b[3] for b in proches) / 2 / len(proches)
            ombre_locale = ombrage.calculer([cx - 2.2, cy - 1.8, cx + 2.2, cy + 1.8], relief=True, fin=True)
    except Exception as e:
        print(f"  ⛰️ relief ombré impossible ({str(e)[:80]})")
    # (12/12, proposition n° 16) frise du temps en bas : de la 1re à la dernière année, un repère par carte
    frise = None
    if len(ans) >= 2 and max(ans) > min(ans):
        frise = dict(debut=min(ans), fin=max(ans), debut_txt=nom_annee(min(ans)), fin_txt=nom_annee(max(ans)),
                     marques=[dict(annee=c["annee"], phrase=c["phrases"][0]) for c in cartes if not c.get("_suite")])
    return dict(style="histoire", famille="histoire", titre=t, lieu=None, nuit=False, chrono=chrono, cles={}, ombrage=ombre, **({"ombrage_local": ombre_locale} if ombre_locale else {}),
                frise=frise, lieu_date=couper_au_mot(" · ".join(x for x in (str(zone or "").upper(), periode) if x), 48),
                source=source[:110], scenes=scenes)


def _noms_pour_ia(script, sujet):
    """Les années utiles (dites dans le texte, et celles de la période du sujet) avec leurs noms de territoires."""
    dites = {F.annee_proche(a) for p in script["phrases"] for a in annees_dites(p["ecrit"])} - {None}
    d, f = sujet.get("debut"), sujet.get("fin")
    if isinstance(d, int) and isinstance(f, int):
        dites |= set(F.annees_periode(d, f))
    annees = sorted(dites)[:9]
    return "\n".join(f"ANNÉE {nom_annee(a)} : " + " | ".join(F.noms(a)[:260]) for a in annees)


def realiser(script, articles=(), journal=print, sujet=None):
    """Storyboard « Histoire en cartes »."""
    sujet = sujet or {}
    ph = script["phrases"]
    texte = "\n".join(f"{i}. {p['ecrit']}" for i, p in enumerate(ph))
    brut, cartes = {}, []
    try:
        listes = _noms_pour_ia(script, sujet)
        brut, qui = ia.demander_json(CONSIGNE, f"SUJET : {sujet.get('titre') or script.get('titre')}\n\nTEXTE DIT :\n{texte}\n\n"
                                     f"TERRITOIRES DE CHAQUE CARTE :\n{listes}", temperature=0.2, max_tokens=3500,
                                     journal=lambda *a: None, grand=True)
        cartes = valider(brut, script, sujet, articles, journal)
        journal(f"  🗺️ cartographe ({qui}) : {len(cartes)} carte(s) sûres")
    except Exception as e:
        journal(f"  🗺️ cartographe indisponible ({str(e)[:80]}) : cartes d'après les années du texte")
    cartes = couvrir(cartes, script, sujet)
    cartes = pas_d_avenir(cartes, script, journal)
    cartes = pas_de_passe(cartes, script, sujet, journal)
    cartes = sans_retour(cartes, script, sujet, journal)
    cartes = remplir_vides(cartes, script, sujet, journal)
    try:
        franciser(cartes, journal)
    except Exception as e:
        journal(f"  🇫🇷 noms en français impossibles ({str(e)[:80]})")
    try:                                             # (12/12) portraits d'époque du domaine public
        from . import portraits
        portraits.chercher(script, sujet, journal)
    except Exception as e:
        journal(f"  🖼️ portraits impossibles ({str(e)[:80]})")
    noms = [a.get("media") for a in articles or [] if a.get("media")]
    source = "Sources : " + ", ".join(dict.fromkeys(noms)) if noms else ""
    anim = storyboard(cartes, script, (brut or {}).get("titre") if isinstance(brut, dict) else "",
                      (brut or {}).get("zone") if isinstance(brut, dict) else "", source, sujet=sujet)
    try:                                             # (13/12) le RÉALISATEUR : plongées sur l'action entre les cartes
        from . import plans_histoire
        anim = plans_histoire.mettre_en_scene(anim, script, journal, sujet)
    except Exception as e:
        journal(f"  🎬 plongées impossibles ({str(e)[:120]}) : cartes seules")
    journal("  🗺️ cartes : " + " · ".join(f"{nom_annee(c['annee'])} ({len(c['phrases'])} ph., "
                                          f"{', '.join(t['nom'] for t in c['territoires'][:3]) or 'aucun territoire'})" for c in cartes))
    return anim
