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
- "villes" : 0 à 3 villes CITÉES dans le texte ou les sources : {"nom": "...", "lat": .., "lon": ..} ;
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


def annees_dites(t):
    """Les années citées dans une phrase, dans l'ordre (« 1206 », « 323 avant J.-C. », « en 1914 »)."""
    out = []
    for m in re.finditer(rf"\b(\d{{1,4}})\s*({AV_JC})?", str(t or "")):
        v, av = int(m.group(1)), m.group(2)
        suite = str(t)[m.end():m.end() + 14].lower()
        if av:
            out.append(-v)
        elif 100 <= v <= 2030 and not re.match(r"\s*(000|km|kilom|m\b|mètres|habitants|soldats|hommes|morts|ans\b|%|millions?|milliers?)", suite):
            out.append(v)
    return out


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
        for n in F.noms(annee):
            if c.lower() in n.lower() and n not in out:
                out.append(n)
    return out[:maxi]


def _dans(nom, textes):
    p = _plat(nom)
    return len(p) >= 3 and any(p in _plat(t) for t in textes)


def _ville(v, textes):
    """Une ville citée dans le texte ou les sources ; coordonnées confirmées par GeoNames si possible."""
    if not isinstance(v, dict) or not _dans(v.get("nom"), textes):
        return None
    try:
        lat, lon = float(v.get("lat")), float(v.get("lon"))
    except (TypeError, ValueError):
        lat = lon = None
    try:
        from .carte import _geonames
        g = _geonames(str(v["nom"]))
        if not g:                                    # (12/12) ville antique (Alésia, Carthage…) : Pleiades
            from .histoire_donnees import lieu_antique
            g = lieu_antique(v["nom"])
        if g:
            lat, lon = float(g["lat"]), float(g["lon"])
    except Exception:
        pass
    if lat is None or not (-80 <= lat <= 84 and -180 <= lon <= 180):
        return None
    return dict(nom=str(v["nom"]).strip()[:24], lat=round(lat, 3), lon=round(lon, 3))


def _court(t, n=26):
    from .affichage import couper_au_mot
    return couper_au_mot(re.sub(r"\s+", " ", str(t or "")).strip().upper(), n)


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
        villes = [v for v in (_ville(v, textes) for v in (c.get("villes") or [])[:3]) if v]
        fleches = []
        connues = {_plat(v["nom"]): v for cc in cartes for v in cc["villes"]} | {_plat(v["nom"]): v for v in villes}
        for f in (c.get("fleches") or [])[:2]:
            if isinstance(f, dict):
                a, b = connues.get(_plat(f.get("de"))), connues.get(_plat(f.get("vers")))
                if a and b and a is not b:
                    fleches.append(dict(de=[a["lat"], a["lon"]], vers=[b["lat"], b["lon"]]))
        etiq = str(c.get("etiquette") or "")
        mots = re.findall(r"[a-zà-ÿ]{4,}", _plat(etiq))
        if mots and not all(any(m in _plat(t) for t in textes) for m in mots):
            etiq = ""                                     # étiquette avec des mots inventés : retirée
        prises |= set(ks)
        cartes.append(dict(phrases=ks, annee=annee, carte=carte, territoires=terr, villes=villes, fleches=fleches,
                           etiquette=_court(etiq, 26)))
    cartes.sort(key=lambda c: c["phrases"][0])
    return cartes


def secours(script, sujet=None):
    """Cartes d'après le texte seul : l'année dite (sinon celle d'avant), les territoires des mots-clés du sujet."""
    sujet = sujet or {}
    ph = script["phrases"]
    annee = sujet.get("debut") if isinstance(sujet.get("debut"), int) else None
    cartes = []
    for k in range(len(ph) - 1):
        dites = annees_dites(ph[k]["ecrit"])
        if dites:
            annee = dites[0]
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


RYTHME_MAX_S = 13.0          # (12/12, règle TikTok) quelque chose change à l'écran toutes les 10 à 15 s


def duree_estimee(p):
    return max(1.5, len(str(p.get("ecrit") or "").split()) / 3.5)


def rythmer(cartes, ph):
    """Une carte qui resterait plus de 13 s à l'écran est coupée en deux scènes (la 2e relance la caméra)."""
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


def storyboard(cartes, script, titre="", zone="", source=""):
    """La réalisation (même forme que les autres : realisateur.pour_rendu la met en secondes)."""
    ph = script["phrases"]
    n = len(ph)
    cartes = rythmer(cartes, ph)
    geos = {}
    for c in cartes:
        noms = [t["nom"] for t in c["territoires"]]
        try:
            g = F.formes(c["carte"], noms)
        except Exception:
            g = {}
        c["_geo"] = [(t, g[t["nom"]]) for t in c["territoires"] if t["nom"] in g]
        for t, gg in c["_geo"]:
            geos[(c["carte"], t["nom"])] = gg
    # (12/12, Cliopatria) l'empire GRANDIT pendant la scène : formes des années entre la carte d'avant et celle-ci
    precedente = None
    for c in cartes:
        c["_etapes"] = {}
        if precedente is not None and c["carte"] != precedente:
            for t, _ in c["_geo"]:
                try:
                    et = F.etapes(t["nom"], precedente, c["carte"])
                except Exception:
                    et = []
                if len(et) >= 2:
                    c["_etapes"][t["nom"]] = et
        precedente = c["carte"]
    tout = [gg for c in cartes for _, gg in c["_geo"]] + [g for c in cartes for et in c["_etapes"].values() for _, g in et]
    cadre = F.boite(tout) if tout else None
    pts = [v for c in cartes for v in c["villes"]]
    if cadre and pts:
        cadre = [min(cadre[0], min(v["lon"] for v in pts) - 2), min(cadre[1], min(v["lat"] for v in pts) - 2),
                 max(cadre[2], max(v["lon"] for v in pts) + 2), max(cadre[3], max(v["lat"] for v in pts) + 2)]
    try:                                             # (12/12) Réglages → style des cartes : satellite ou vieux parchemin
        from .commun import reglages
        style = (reglages().get("video") or {}).get("carte_style") or "satellite"
    except Exception:
        style = "satellite"
    scenes, avant = [], []
    for i, c in enumerate(cartes):
        premiere = i == 0
        formes = [dict(geometry=gg, couleur=t["couleur"], etiquette=t["etiquette"], a=(0.6 if premiere else 0.2) + 0.2 * j)
                  for j, (t, gg) in enumerate(c["_geo"])]
        for f, (t, _) in zip(formes, c["_geo"]):
            et = c["_etapes"].get(t["nom"])
            if et:                                   # étapes réparties sur les 80 premiers % de la scène
                f["etapes"] = [dict(f=round(0.8 * k / (len(et) - 1), 3), annee=a, geometry=g) for k, (a, g) in enumerate(et)]
        sc = dict(type="carte", phrases=c["phrases"], histoire=True, annee=c["annee"], annee_carte=c["carte"],
                  formes=formes, formes_avant=[dict(geometry=f["geometry"], couleur=f["couleur"]) for f in avant],
                  points=[dict(v) for v in c["villes"]], fleches=[dict(f, a=1.0 + 0.4 * j, duree=1.8) for j, f in enumerate(c["fleches"])],
                  frontieres_actuelles=False, plan=False, cadrer_zones=True, satellite=style != "parchemin",
                  parchemin=style == "parchemin", nuit=False,
                  depart_zoom=2.0 if premiere else 1.06, zoom_duree=2.6 if premiere else 1.2, marge=1.08,
                  etiquettes=[dict(texte=c["etiquette"], phrase=c["phrases"][0])] if c.get("etiquette") else [])
        if cadre:
            sc["cadre"] = cadre
        # (12/12) batailles RACONTÉES dans la scène (Wikidata, CC0) : épingle ⚔️ à leur vrai lieu
        from . import histoire_donnees as HD
        deja = {_plat(v["nom"]) for v in sc["points"]}
        for k in c["phrases"]:
            for b in HD.batailles_dites(ph[k]["ecrit"], c["annee"]):
                if _plat(b["nom"]) not in deja and len(sc["points"]) < 5:
                    deja.add(_plat(b["nom"]))
                    sc["points"].append(dict(nom="⚔️ " + b["nom"][:28], lat=b["lat"], lon=b["lon"], bataille=True))
        # (12/12) Antiquité romaine : le réseau des voies romaines (Itiner-e, CC BY 4.0) sous les territoires
        if cadre:
            texte_tout = " ".join(p["ecrit"] for p in ph) + " " + str(titre or script.get("titre") or "")
            voies = HD.voies_romaines(cadre, c["annee"], texte_tout)
            if voies:
                sc["lignes"] = voies
                sc["credits"] = [HD.CREDIT_VOIES]
        scenes.append(sc)
        avant = formes
    for sc0, c in zip(scenes, cartes):              # la suite d'une carte coupée : rien ne réapparaît, la caméra relance
        if c.get("_suite"):
            sc0["formes_avant"] = []
            sc0["fleches"] = []
            sc0["depart_zoom"], sc0["zoom_duree"] = 1.12, 3.0
            for f in sc0["formes"]:
                f["a"] = 0.0
                f.pop("etapes", None)
    # (12/12, règle TikTok de la boucle) la question s'affiche sur la PREMIÈRE carte : la dernière image ressemble à la
    # première, la vidéo repart sans coupure visible
    if scenes:
        boucle = {k: v for k, v in scenes[0].items() if k not in ("formes_avant", "fleches", "etiquettes", "points")}
        boucle.update(phrases=[n - 1], boucle=True, depart_zoom=scenes[0].get("depart_zoom", 2.0), zoom_duree=600.0,
                      formes=[{**{k: v for k, v in f.items() if k != "etapes"}, "a": 0.0} for f in scenes[0]["formes"]],
                      formes_avant=[dict(geometry=f["geometry"], couleur=f["couleur"]) for f in avant], points=[], fleches=[], etiquettes=[])
        scenes.append(boucle)
    question = script.get("question") or ph[-1]["ecrit"]
    scenes.append(dict(type="question", phrases=[n - 1], etiquettes=[], texte=question))
    chrono, vu = [], None
    for c in cartes:
        a = nom_annee(c["annee"])
        etapes_annees = sorted({e["annee"] for f in next((sc["formes"] for sc in scenes if sc.get("phrases") == c["phrases"]), [])
                                for e in f.get("etapes") or []})
        if len(etapes_annees) >= 3 and a:              # l'année défile avec l'empire qui grandit (même barre de chapitre)
            k = len(etapes_annees) - 1
            for j, x in enumerate(etapes_annees[:-1]):
                nx = nom_annee(x)
                if nx and nx != vu:
                    chrono.append(dict(phrase=c["phrases"][0], fin_phrase=c["phrases"][-1] + 1, f=round(0.8 * j / k, 3),
                                       heure=nx, groupe=a))
                    vu = nx
        if a and a != vu:
            chrono.append(dict(phrase=c["phrases"][0], heure=a, chapitre="", groupe=a,
                               **({"fin_phrase": c["phrases"][-1] + 1, "f": 0.8} if len(etapes_annees) >= 3 else {})))
            vu = a
    t = str(titre or script.get("titre") or "")[:60]
    if "**" not in t and t.split():
        mots = t.split()
        j = max(range(len(mots)), key=lambda x: len(mots[x]))
        mots[j] = f"**{mots[j]}**"
        t = " ".join(mots)
    periode = " – ".join(dict.fromkeys(x for x in (nom_annee(cartes[0]["annee"]), nom_annee(cartes[-1]["annee"])) if x)) if cartes else ""
    from .affichage import couper_au_mot
    ombre = None
    try:                                             # (12/12) relief ombré sous les frontières (GitHub seulement)
        from . import ombrage
        if cadre and ombrage.actif():
            ombre = ombrage.calculer(cadre)
    except Exception as e:
        print(f"  ⛰️ relief ombré impossible ({str(e)[:80]})")
    return dict(style="histoire", famille="histoire", titre=t, lieu=None, nuit=False, chrono=chrono, cles={}, ombrage=ombre,
                lieu_date=couper_au_mot(" · ".join(x for x in (str(zone or "").upper(), periode) if x), 48),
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
    noms = [a.get("media") for a in articles or [] if a.get("media")]
    source = "Sources : " + ", ".join(dict.fromkeys(noms)) if noms else ""
    anim = storyboard(cartes, script, (brut or {}).get("titre") if isinstance(brut, dict) else "",
                      (brut or {}).get("zone") if isinstance(brut, dict) else "", source)
    journal("  🗺️ cartes : " + " · ".join(f"{nom_annee(c['annee'])} ({len(c['phrases'])} ph., "
                                          f"{', '.join(t['nom'] for t in c['territoires'][:3]) or 'aucun territoire'})" for c in cartes))
    return anim
