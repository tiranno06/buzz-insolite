"""Réalisateur CINÉMATOGRAPHIQUE des cartes d'histoire (18/12, prompt de ChatGPT validé par l'auteur : « fais exactement tout »).

Priorité 1 : chaque phrase reçoit une INTENTION (découverte, tension, conquête, affrontement, trahison, transformation,
apogée, déclin, destruction, révélation), tirée de ses mots. Chaque scène de carte reçoit une COMPOSITION (plan général,
gros plan, vue aérienne, zoom progressif, travelling, rotation, changement d'échelle, mise au point, parallaxe, transition
morphologique, typographie, montage rapide, pause dramatique) choisie dans la liste de son intention, jamais la même que les
deux scènes d'avant (mémoire des plans), et une TRANSITION d'entrée jamais identique à la précédente. Tout est calculé
d'après le temps de la scène dans moteur.js (`mouvementCamera`) : même image sur chaque machine.

Priorité 2 : SCÈNES HISTORIQUES sur la carte (`sc["evenement"]`), toujours SYMBOLIQUES (jamais une disposition d'armée
inventée) : bataille (deux blocs aux couleurs des camps qui se rapprochent, choc, nuage, vainqueur mis en valeur seulement si
la phrase le dit), siège (anneau pointillé qui se resserre autour de la ville), conquête (la ville prise change de couleur),
couronnement (typographie monumentale du nom et du titre), chute (le territoire se fissure en morceaux qui s'éloignent).
Rien n'est montré sans un lieu connu ni des noms DITS dans la phrase.
"""
import re
import unicodedata

# (26/12, Magellan : « la Victoria affronte les eaux portugaises » → deux épées croisées) affronter la mer n'est pas se battre
PAS_LA_MER = r"(?!\w*\s+(?:les |la |l'|le |des |de |une? )?(?:eaux|mers?|oceans?|vagues|tempetes?|froid|faim|vents|courants))"

INTENTIONS = ("decouverte", "tension", "conquete", "affrontement", "trahison", "transformation", "apogee", "declin",
              "destruction", "revelation")

# mots de la phrase (sans accents, minuscules) → intention ; la 1re qui correspond gagne (les plus fortes d'abord)
MOTS = (
    ("destruction", r"\b(rase|rasent|detrui|incendi|pill|saccag|ravag|massacr|brul|aneanti|reduit en cendres)"),
    ("trahison", r"\b(trahi|assassin|complot|poignard|empoisonn|se retourne contre|renie|deserte)"),
    ("affrontement", r"\b(bataille|ecrase|vainc|vainquent|battu|bat |battent|affront" + PAS_LA_MER + r"|combat|guerre|defait|choc|charge)"),
    ("declin", r"\b(declin|decline|recule|s'affaibli|perd |perdent|epuise|fragment|eclate|se divise|s'effondre|chute|tombe)"),
    ("transformation", r"\b(devient|reforme|instaure|proclam|couronn|sacre|succede|prend (le titre|le pouvoir|la tete)|adopte)"),
    ("conquete", r"\b(conquier|conquiert|conquete|envahi|s'empare|annex|soumet|soumis|etend|franchi|deferl|occupe)"),
    ("apogee", r"\b(apogee|record|plus grand|plus vaste|sommet|a son plus|immense|jamais vu|domine le monde)"),
    ("transformation", r"\b(fonde|change|cree|batit)"),
    ("tension", r"\b(menace|peur|assieg|encercl|resist|redoute|inquiet|tension|rival)"),
    ("revelation", r"\b(mais|pourtant|en realite|secret|decouvr|surprise|personne ne|ignore|veritable)"),
    ("decouverte", r"\b(nait|naissance|debut|commence|premier|premiere|origine|enfant|jeune)"),
)

# compositions préférées de chaque intention (la 1re libre est prise)
COMPOSITIONS = {
    "decouverte": ("aerien", "zoom", "parallaxe", "travelling"),
    "tension": ("mise_au_point", "pause", "zoom", "travelling"),
    "conquete": ("travelling", "echelle", "parallaxe", "zoom"),
    "affrontement": ("montage_rapide", "gros_plan", "zoom", "rotation"),
    "trahison": ("gros_plan", "pause", "mise_au_point", "rotation"),
    "transformation": ("typographie", "morph", "rotation", "zoom"),
    "apogee": ("general", "echelle", "aerien", "rotation"),
    "declin": ("general", "morph", "travelling", "mise_au_point"),
    "destruction": ("montage_rapide", "gros_plan", "pause", "zoom"),
    "revelation": ("pause", "zoom", "mise_au_point", "typographie"),
}
TOUTES = ("general", "gros_plan", "aerien", "zoom", "travelling", "rotation", "echelle", "mise_au_point", "parallaxe",
          "morph", "typographie", "montage_rapide", "pause")
TRANSITIONS = ("volet", "iris", "zoom", "rideau", "fondu", "flash")
# transition d'entrée préférée selon l'intention
TRANSITION_DE = {"affrontement": "flash", "destruction": "flash", "revelation": "iris", "apogee": "zoom", "declin": "fondu",
                 "conquete": "volet", "transformation": "rideau", "tension": "iris", "trahison": "fondu", "decouverte": "volet"}
MEMOIRE = 2          # une composition n'est jamais reprise dans les 2 scènes d'avant

# repli quand la phrase ne dit rien de net : d'après le code du plan (plans_histoire.plan_de)
PAR_PLAN = {"bataille": "affrontement", "siege": "tension", "invasion": "conquete", "chevauchee": "conquete",
            "soumission": "conquete", "couronnement": "transformation", "fondation": "transformation", "mort": "declin",
            "chute": "declin", "partage": "declin", "apogee": "apogee", "revolte": "affrontement", "epidemie": "destruction",
            "enfance": "decouverte", "accroche": "revelation", "traite": "transformation", "commerce": "decouverte"}

FORCE = ("destruction", "affrontement", "trahison", "revelation", "apogee", "conquete", "declin", "tension",
         "transformation", "decouverte")


def plat(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn").replace("’", "'")


def intention_de(texte, code=None):
    p = " " + plat(texte) + " "
    for nom, motif in MOTS:
        if re.search(motif, p):
            return nom
    return PAR_PLAN.get(code or "", "decouverte")


def intention_de_scene(phrases_textes, codes=()):
    """La plus forte intention parmi les phrases d'une scène."""
    vues = [intention_de(t, c) for t, c in zip(phrases_textes, list(codes) + [None] * len(phrases_textes))]
    return min(vues, key=FORCE.index) if vues else "decouverte"


def choisir(intentions, typo_possible=None):
    """Une composition par scène et une transition, sans répétition (mémoire des 2 scènes d'avant).
    `typo_possible[i]` = la scène i a un nom à écrire en grand (sinon pas de « typographie »)."""
    compos, trans = [], []
    for i, it in enumerate(intentions):
        recentes = compos[-MEMOIRE:]
        candidats = [c for c in COMPOSITIONS.get(it, TOUTES) + TOUTES
                     if c not in recentes and (c != "typographie" or (typo_possible and typo_possible[i]))]
        compos.append(candidats[0] if candidats else "general")
        voulu = TRANSITION_DE.get(it, "volet")
        if trans and trans[-1] == voulu:
            voulu = next(x for x in TRANSITIONS if x != trans[-1] and x != voulu)
        trans.append(voulu)
    return compos, trans


def variete(compos):
    """Part des scènes dont la composition diffère de la scène d'avant (1,0 = jamais deux fois la même de suite)."""
    if len(compos) < 2:
        return 1.0
    return sum(a != b for a, b in zip(compos, compos[1:])) / (len(compos) - 1)


# ------------------------------------------------------------------ PRIORITÉ 2 : scènes historiques symboliques
VAINQUEUR = re.compile(r"(?<!se )\b(ecrase|ecrasent|vainc|vainquent|bat|battent|defait|aneanti|triomphe)\b")


def _peuple(nom):
    """Un nom de PEUPLE ou un groupe (« Mongols », « les Perses ») n'est jamais une ville."""
    n = plat(nom).strip()
    return not n or n.endswith("s") and " " not in n


def _nom_de_ville(texte, lieu, cible):
    """La ville VISÉE : le lieu trouvé (pas le simple centre du territoire), sinon le nom qui suit « cité / ville de »."""
    if lieu and lieu.get("nom") and lieu.get("source") != "territoire de la carte" and not _peuple(lieu["nom"]):
        return lieu["nom"]
    if lieu and lieu.get("source") == "territoire de la carte":
        return ""                                    # (19/12, « ÉGYPTE » posée en Calabre) un nom n'est jamais posé sur un endroit au hasard
    m = re.search(r"\b(?:cite|ville|capitale|forteresse) (?:de |d')([A-ZÀ-Ý][\w\-]+)", texte.replace("’", "'"))
    if m:
        return m.group(1)
    if cible and not _peuple(cible):
        return cible
    return ""


def evenement(code, texte, chef, cible, lieu, annee=None):
    """Scène historique SYMBOLIQUE posée sur la carte, ou None. Rien sans lieu connu (lat / lon), sauf le couronnement
    (simple typographie)."""
    p = plat(texte)
    if code is None and re.search(r"\b(prend le titre|se proclame|est proclame|devient (le )?(grand )?(khan|empereur|roi|reine|calife|sultan))", p):
        code = "couronnement"
    if code == "couronnement" and chef and not _peuple(chef):
        mt = re.search(r"\btitre (?:\w+ )?(?:de |d')([A-ZÀ-Ý][\w\-]+(?: [A-ZÀ-Ý][\w\-]+)*)", texte.replace("’", "'"))
        if mt and plat(mt.group(1)) != plat(chef):          # « il prend le titre de Gengis Khan » : le NOUVEAU nom en grand
            return dict(type="couronnement", personne=mt.group(1)[:22].upper(), titre=str(chef)[:22].upper() + " DEVIENT",
                        annee=annee)
        m = re.search(r"\b(grand khan|khan|empereur|imperatrice|roi|reine|pharaon|calife|sultan|tsar|dictateur|auguste|consul)\b", p)
        titre = {"IMPERATRICE": "IMPÉRATRICE", "GRAND KHAN": "GRAND KHAN"}.get(m.group(1).upper(), m.group(1).upper()) if m else ""
        if not titre and not re.search(r"\b(pouvoir|trone|tete de)\b", p):
            return None
        return dict(type="couronnement", personne=str(chef)[:22].upper(), titre=titre or "AU POUVOIR", annee=annee)
    if not lieu or lieu.get("lat") is None:
        return None
    base = dict(lat=round(lieu["lat"], 3), lon=round(lieu["lon"], 3))
    if code == "bataille" and re.search(r"\bapres (la|cette|sa|leur|une) \w*\s?(defaite|bataille|victoire|deroute)\b", p):
        return None                                       # (25/12, Cannes) la suite d'une bataille n'est pas une bataille
    if re.search(r"\bprepar\w+ (?:\w+ )?(?:une? |la |le |leur )?(?:rebellion|revolte|mutinerie|complot|attaque|bataille|guerre)|\bcomplot", p):
        return None                                       # (27/12, Magellan) une révolte qui se prépare n'est pas encore un combat
    if code in ("bataille", "revolte") or (code == "invasion" and re.search(r"\b(bataille|affront|ecrase|bat )", p)):
        lieu_nom = plat((lieu or {}).get("nom") or "")
        adverse = cible if cible and plat(cible) != lieu_nom else ""      # un lieu n'est jamais un camp
        m = re.search(r"\b(?:l'|les? )(Empire [\w\-]+(?: du [A-ZÀ-Ý][\w\-]+)?|[A-ZÀ-Ý][\w\-]+s)\b", texte.replace("’", "'"))
        if not adverse and m and plat(m.group(1)) != plat(chef or ""):
            adverse = m.group(1)
            du = re.search(r"\bdu ([A-ZÀ-Ý][\w\-]+)$", adverse)       # « Empire perse du Khwarezm » → « Khwarezm »
            adverse = du.group(1) if du else adverse
        gagnant = 0 if (chef and VAINQUEUR.search(p)) else None
        return dict(base, type="bataille", camps=[str(c or "")[:22].upper() for c in (chef, adverse)], vainqueur=gagnant)
    if code == "siege":
        ville = _nom_de_ville(texte, lieu, cible)
        if not ville:
            return None
        return dict(base, type="siege", ville=ville[:24].upper(), pris=bool(re.search(
            r"\b(prend|prise|tombe|capture|s'empare|pill|rase)", p)))
    if code in ("invasion", "soumission", "chevauchee"):
        ville = _nom_de_ville(texte, lieu, cible)
        return dict(base, type="conquete", ville=ville[:24].upper()) if ville else None
    if re.search(r"\bmutin", p):                           # (26/12, Magellan : l'Espagne se fissurait) une mutinerie ne brise pas un empire
        return None
    if code in ("chute", "partage"):
        return dict(base, type="chute")
    return None


def appliquer(anim, script, journal=print):
    """Pose intention + composition + transition sur chaque scène de carte, et la scène historique de sa phrase la plus
    forte. Rejouable (tout est recalculé)."""
    from . import plans_histoire as P
    ph = script.get("phrases") or []
    n = len(ph)
    cartes = [s for s in anim.get("scenes") or [] if s.get("type") == "carte" and not s.get("boucle")]
    if not cartes:
        return anim
    textes = [[ph[k]["ecrit"] for k in s.get("phrases") or [] if k < n] for s in cartes]
    codes = [[P.plan_de(ph[k]["ecrit"], k, n) for k in s.get("phrases") or [] if k < n] for s in cartes]
    intentions = [intention_de_scene(t, c) if t else "decouverte" for t, c in zip(textes, codes)]
    if any(0 in (s.get("phrases") or []) for s in cartes[:1]):
        intentions[0] = "revelation" if intentions[0] == "decouverte" else intentions[0]   # l'accroche ne commence jamais mollement
    avec_planche = {int(k) for sc in anim.get("scenes") or [] if sc.get("type") == "calque"
                    for pl in sc.get("planches") or [] for k in pl.get("phrases") or [] if str(k).isdigit()}
    dernier, evts, typos = "", [], []
    for s, ts in zip(cartes, textes):
        ev = None
        for k in s.get("phrases") or []:
            if k >= n or k == 0 or k == n - 1:
                continue
            t = ph[k]["ecrit"]
            if k in avec_planche:                      # la planche de motion design occupe déjà le centre de l'écran
                dernier = (P.sujet(t, dernier) if hasattr(P, "sujet") else "") or dernier
                continue
            code = P.plan_de(t, k, n)
            if code is None and re.search(r"\b(prend le titre|se proclame|est proclame)", plat(t)):
                code = "couronnement"
            chef = P.sujet(t, dernier) if hasattr(P, "sujet") else ""
            if chef:
                dernier = chef
            try:
                lieu = P.lieu_de_phrase(k, t, s, s.get("annee"))
            except Exception:
                lieu = None
            if code in ("bataille", "revolte") and lieu and not lieu.get("nom"):
                # (25/12, Cannes : les boucliers dessinés au Sahara, au milieu de la carte) lieu pas dit dans la phrase : celui que la
                # carte vient de montrer la même année, sinon pas de bataille sur la carte
                lieu = next((dict(p, nom=p["nom"].lstrip("⚔️ ")) for c in reversed(cartes[:cartes.index(s) + 1]) if c.get("annee") == s.get("annee")
                             for p in c.get("points") or [] if p.get("lat") is not None), None)
            _, cible = P.acteurs(t, code, lieu, dernier)
            e = evenement(code, t, chef, cible, lieu, s.get("annee"))
            if e:
                e["phrase"] = k
                ev = e
                break
        evts.append(ev)
        typos.append(bool(ev and ev.get("type") == "couronnement"))
    compos, trans = choisir(intentions, typos)
    for i, (s, it, c, tr, ev) in enumerate(zip(cartes, intentions, compos, trans, evts)):
        s["intention"] = it
        s["mouvement"] = dict(type=c, sens=1 if i % 2 == 0 else -1, intensite=1.0)
        s["transition"] = tr
        s.pop("evenement", None)
        if ev:
            s["evenement"] = ev                        # le couronnement s'écrit en typographie monumentale (moteur.js)
        if c == "typographie" and not (ev and ev.get("type") == "couronnement"):
            s["mouvement"]["type"] = "zoom"
    try:                                               # (18/12, P3) œuvre d'art ancienne du grand moment de la carte
        from . import illustrations
        illustrations.chercher(anim, script, journal)
    except Exception as e:
        journal(f"  ⚠️ illustrations impossibles : {e}")
    anim["cinema"] = dict(compositions=compos, intentions=intentions, variete=round(variete(compos), 2))
    journal(f"  🎥 réalisation : {len(cartes)} plans, variété {anim['cinema']['variete']:.0%}, "
            f"{sum(1 for e in evts if e)} scènes historiques ({', '.join(sorted({e['type'] for e in evts if e})) or 'aucune'})")
    return anim


# ------------------------------------------------------------------ PRIORITÉ 6 : la voix suit l'intention de la phrase
# facteur sur le réglage « vitesse » (PLUS PETIT = PLUS RAPIDE) ; silence ajouté APRÈS la phrase (respiration dramatique)
DEBIT = {"affrontement": 0.94, "destruction": 0.95, "conquete": 0.96, "tension": 1.0, "decouverte": 1.0,
         "transformation": 1.0, "apogee": 1.02, "declin": 1.04, "trahison": 1.04, "revelation": 1.05}
SILENCE_APRES = {"revelation": 0.35, "destruction": 0.3, "trahison": 0.3, "declin": 0.2}


def debit(texte, premiere=False, derniere=False):
    """Facteur de vitesse de la voix pour une phrase : l'accroche est vive, l'action plus rapide, une révélation posée."""
    if premiere:
        return 0.93
    if derniere:
        return 1.0
    return DEBIT.get(intention_de(texte), 1.0)


def silence_apres(texte, derniere=False):
    return 0.0 if derniere else SILENCE_APRES.get(intention_de(texte), 0.0)
