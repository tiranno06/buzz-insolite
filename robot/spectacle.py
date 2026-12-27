"""(22/12, styles choisis par l'auteur) SCÈNES SPECTACULAIRES plein écran : ce module choisit, sans IA, quelle phrase mérite une
grande scène dessinée par robot/rendu/spectacle.js, et avec quels réglages. Il travaille sur le story-board prêt à dessiner (`sb`),
jamais sur la réalisation gardée (`anim`) : retirer le réglage `video.spectacle` rend donc aussitôt les vidéos d'avant.

- Histoire : la carte devient « la nuit vue de l'espace » (ou « le duel » pour une guerre, voir `carte`), le TUNNEL DU TEMPS amène à
  l'année où le récit commence, et une phrase qui raconte une bataille, une éruption, une traversée ou une ville qui grandit a sa scène.
- Et si : la Lune, le Soleil qui s'éteint, la descente au fond de l'océan, sur la moitié des phrases au plus ; les autres gardent
  leurs schémas, qui expliquent mieux un mécanisme.

Règle d'or (rien d'inventé, « tout ce qui est dit est montré ») : une scène n'est posée que si la PHRASE la nomme ; au moindre doute,
pas de scène. Une scène d'une autre époque ou d'un autre peuple est interdite (fantassins à bouclier, voiliers, maisons à tuiles)."""
import re

from .cinema import PAS_LA_MER, plat
from .histoire import annees_dites

PART_ET_SI = 0.55              # part des phrases d'un « Et si » en grande scène (les autres : schémas)
MAXI = {"bataille": 2, "volcan": 6, "ocean": 4, "ville": 4, "seisme": 1, "galeres": 2, "fouilles": 2, "moulage": 1}
CAMPS = {"rouge": "#d8301f", "bleu": "#1c5fd0", "jaune": "#e0a010", "vert": "#2f9a4a", "violet": "#8a3fd0", "orange": "#e8701a"}
TUNNEL_S = 2.8                 # durée du tunnel du temps, à la fin de la phrase d'introduction
REPERES_TUNNEL = (1969, 1889, 80, -2560)   # Lune, tour Eiffel, Colisée, pyramides (dessinés par spectacle.js)
NOMBRES = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5}


def voulu():
    try:
        from .commun import reglages
        return (reglages().get("video") or {}).get("spectacle", True) is not False
    except Exception:
        return True


# ------------------------------------------------------------------------------------------ la carte : nuit ou duel
GUERRE = re.compile(r"\bguerres?\b|\bcontre\b|\bcampagne\b|\bcroisades?\b|\breconquista\b|\bpuniques?\b|\bbatailles?\b")


def carte(titre, formes_par_carte):
    """« duel » si le sujet est une guerre ET que deux camps (deux couleurs) sont vraiment sur une carte, sinon « espace »."""
    deux = any(len({f.get("couleur") for f in formes}) >= 2 for formes in formes_par_carte)
    return "duel" if deux and GUERRE.search(plat(titre)) else "espace"


# ------------------------------------------------------------------------------------------ Histoire : une phrase → une scène
# fantassins à lance et bouclier : ni avant l'Antiquité, ni après le Moyen Âge, ni chez les peuples de cavaliers ou d'Amérique
AUTRES_ARMEES = re.compile(r"mongol|gengis|tamerlan|timour|\bhuns?\b|attila|steppe|nomade|azteque|\bincas?\b|\bmali\b|\bsonghai|viking|moghol|"
                           r"\bqin\b|\bhan\b|\bchin(e|ois)|japon|samourai|arabe|omeyyade|calife")
BATAILLE = re.compile(r"\bbatailles?\b|\baffront(e|ent)\b" + PAS_LA_MER + r"|\bdefai(t|sent)\b (?!de\b)|\bbat(tent)? (les?|la|l'|[A-Za-z]+ a\b|porus|darius)|\becras(e|ent)\b|"
                      r"\btriomphe(nt)? d|\bmet(tent)? en deroute|\barmees? .{0,40}\b(face|choc|encercl)|\bencercl(e|ent)\b")
PAS_BATAILLE = re.compile(r"\bactium\b|\bnavales?\b|\bflottes?\b|\bsiege\b|\bassieg|\bnavires?\b|\bsalamine\b|\blepante\b|\bepidemi|\bfamine|"
                          r"\bquerelles?\b|\bguerres? civiles?\b|\brevoltes?\b|\bvilles?\b")
MANOEUVRE = re.compile(r"\bflancs?\b|\bcavalerie\b|\bcentre (romain|adverse|ennemi|carthaginois)|\bailes\b|\bcharge(nt)?\b|\bmelee\b|\benveloppe|\bs.enfonce")
PIEGE = re.compile(r"\bencercl|\bpiege\b|\breferm|\benvelopp|\bprend(re)? en tenaille")
VOLCAN = re.compile(r"\beruptions?\b|\bvolcans?\b|\bvesuve\b|\betna\b|\bcendres?\b|\bpierres? ponces?\b|\bnuees? ardentes?\b|\bla montagne\b|\blave\b")
OCEAN = re.compile(r"\bnavires?\b|\bcaravelles?\b|\bnefs?\b|\bvoiliers?\b|\bnaufrages?\b|\bocean\b|\btempetes?\b|\bequipages?\b|\batlantique\b|"
                   r"\bpacifique\b|\bleve(nt)? l'ancre|\bprend(re|nent)? la mer\b|\ba bord\b")
TEMPETE = re.compile(r"\btempetes?\b|\bnaufrag|\bcoul(e|ent)\b|\bsombr(e|ent)\b|\bperd(u|us|ent)?\b|\bdisparai")
VILLE = re.compile(r"\bvillages?\b|\bbourgades?\b|\bcabanes?\b|\bhabitants\b|\bplus grande ville\b|\bse vide\b|\ben ruines?\b|"
                   r"\b(la|cette) (ville|cite) (grandit|s'etend|s'agrandit|se construit|renait|est reconstruite|est fondee|se depeuple)|\bmaisons?\b|\bimmeubles?\b")
ABIMEE = re.compile(r"\brepar|\bendommag|\bbris(e|ent)\b|\bseisme|\btremblement")   # une ville abîmée n'est pas une ville qui pousse
SEISME = re.compile(r"\bseismes?\b|\btremblements? de terre\b|\bla terre tremble\b|\bsecousses?\b")
GALERES = re.compile(r"\bgaleres?\b|\btriremes?\b|\bquadriremes?\b|\bnavires?\b|\bflottes?\b|\bbateaux?\b")     # Antiquité : à la rame
FOUILLES = re.compile(r"\bfouill|\barcheolog|\bredecouv|\bexhum|\bdegag\w+ .{0,30}\b(ruines?|rues?|site|ville|cite|vestiges?)|"
                      r"\b(emplacement|ruines?|vestiges?) .{0,30}\b(site|ville|cite|decouv|reappar)|\bmet(tent)? au jour\b")
MOULAGE = re.compile(r"\bmoulages?\b|\bplatre\b")
VILLE_TUILES = re.compile(r"\brom(e|ain|ains|aine|aines)\b|\bpompei\b|\bbyzan|\bconstantinople\b|\bathen|\bcarthage\b")


def _nombre_navires(t):
    m = re.search(r"\b(\d+|" + "|".join(NOMBRES) + r")\s+(seule?\s+)?(navires?|caravelles?|nefs?|voiliers?|bateaux?)\b", t)
    if not m:
        return None
    n = NOMBRES.get(m.group(1)) or int(m.group(1))
    return n if 1 <= n <= 5 else None


def _histoire(phrases, titre, annees):
    """{n° de phrase: réglages de sa scène}. `annees` : l'année en cours à chaque phrase (None = pas encore dite)."""
    tout = plat(titre + " " + " ".join(phrases))
    sujet = plat(titre)
    premiere = next((a for a in annees if a is not None), None)
    romain = bool(re.search(r"\brom(e|ains?|aines?)\b", tout))
    etat_navires, taille, erupte, compte, out, calmes, vue_avant = None, None, False, {}, {}, 0, "rouge"
    volcan_sujet = bool(re.search(r"volcan|vesuve|pompei|eruption|krakatoa|santorin|etna", sujet))
    # (25/12, Cannes : l'encerclement, le moment clé, n'était pas montré) dans un sujet « bataille de… », les phrases de l'année de CETTE
    # bataille qui parlent de la manœuvre ou du combat ont leur scène, avant les autres batailles
    m = re.search(r"\bbataille (?:de la |de |du |d')([a-z]{4,})", sujet)
    an = next((annees[k] for k, p in enumerate(phrases) if m and annees_dites(p) and re.search(rf"\b{m.group(1)}\b", plat(p))), None)
    coeur = {k for k, p in enumerate(phrases[:-1]) if an is not None and annees[k] == an and (BATAILLE.search(plat(p)) or MANOEUVRE.search(plat(p)))
             and not re.search(r"\d.{0,20}\b(morts?|perissent|tues?|victimes)\b", plat(p))}
    ailleurs = {k for k in range(len(phrases)) if coeur and k not in coeur}
    restent = lambda k: sum(1 for j in coeur if j > k)   # noqa: E731
    for k, p in enumerate(phrases[:-1]):                 # jamais la question
        t, a = plat(p), annees[k] if annees[k] is not None else premiere
        if a is None:
            continue
        s = None
        if volcan_sujet and a > 1400 and k > 0:              # (25/12, Pompéi 4 : la fin presque vide) la redécouverte
            if MOULAGE.search(t):
                s = dict(style="moulage")
            elif FOUILLES.search(t) and re.search(r"\bpompei\b|\bherculanum\b", tout):
                s = dict(style="fouilles")
        elif -800 <= a <= 1450 and SEISME.search(t) and VILLE_TUILES.search(tout) and not re.search(r"\bdepuis\b|\bapres le\b|\bpeur\b", t):
            s = dict(style="seisme")
        elif -800 <= a <= 500 and k > 0 and GALERES.search(t) and re.search(r"\brom(e|ain|ains|aine|aines)\b|\bpline\b|\bgrec|\bathen|\bcarthag|\bactium\b|\bsalamine\b", tout) \
                and not re.search(r"\bpont\b|\bfleuve\b|\brhin\b|\bdanube\b", t):
            n = _nombre_navires(t)
            s = dict(style="galeres", nombre=n or 4, **({"lueur": 1} if erupte else {}))
        elif VOLCAN.search(t) or (volcan_sujet and re.search(r"\bnuage\b|\bnuees?\b|\bexplos(e|ion)\b|\bpompei\b", t)) or (
                volcan_sujet and erupte and re.search(r"\bperi(t|ssent)\b|\bmeurent\b|\bvictimes?\b", t)):
            explose = bool(re.search(r"\bexplos|\beruptions?\b|\bs['’]eveille\b|\bse reveille\b|\bentre en eruption\b|\bcrache|\bprojet(te|tent)\b|\bcolonne\b|\bjailli", t)) and k > 0
            cendres = bool(re.search(r"\bcendres?\b|\bponces?\b|\bensevel|\brecouv|\bnuees?\b", t))
            phase = "explosion" if explose and not erupte else "cendres" if cendres else "nuage" if erupte or k == 0 or re.search(r"\bnuage\b", t) else "calme"
            if erupte and re.search(r"\d.{0,12}\b(ames|morts?|victimes|corps|personnes|habitants)\b", t):
                continue                                 # un nombre de victimes : le compteur le montre mieux qu'un volcan de plus
            erupte = erupte or (phase != "calme" and k > 0)
            # (23/12, Pompéi : la même ville calme 5 fois, et des toits romains au VIIIe siècle av. J.-C.)
            if phase == "calme" and (a < -100 or calmes >= 2):
                continue
            calmes += phase == "calme"
            s = dict(style="volcan", phase=phase)
            # (25/12, Pompéi 4 : le même volcan rouge 5 fois) quatre vues, choisies par ce que dit la phrase ; jamais deux fois de suite la même
            if phase != "calme" and k > 0:
                vue = "pin" if re.search(r"\bpins?\b|\bparasol\b|\bde loin\b|\bau large\b|\bde l'autre cote de la baie\b", t) else \
                    "pluie" if re.search(r"\bponces?\b|\bpluie\b|\bpleuv|\btomb(e|ent)\b|\bpyroclastes?\b|\blapilli\b|\bmetres?\b.{0,20}\bcendres?\b|\brecouv", t) else \
                    "jour" if phase == "explosion" or re.search(r"\bcolonne\b|\bmatin\b|\bmidi\b|\bjour\b", t) else "rouge"
                if re.search(r"\bnuit\b|\blave\b|\bnuees? ardentes?\b", t):
                    vue = "rouge"
                if vue == vue_avant:
                    vue = {"rouge": "pluie", "pluie": "rouge", "jour": "pluie", "pin": "rouge"}[vue]
                vue_avant = vue
                if vue != "rouge":
                    s["vue"] = vue
            if not re.search(r"\bpompei\b|\bherculanum\b", tout):
                s["sans_ville"] = True
        elif 1400 <= a <= 1850 and OCEAN.search(t):
            dit = _nombre_navires(t)
            avant = etat_navires if etat_navires is not None and (dit or 0) <= etat_navires else dit   # plus de navires = autre départ
            if avant is not None:
                apres = min(avant, dit) if dit is not None else avant
                seul = dit == 1 and re.search(r"\b(seul|dernier)\b", t)
                s = dict(style="ocean", navires=[avant if seul or (dit or 9) < avant else apres, apres])
                etat_navires = apres if k else None          # l'accroche raconte la fin (« un seul navire… ») : le compte part après
            else:                                        # nombre de navires jamais dit : un seul, vu de près
                s = dict(style="ocean", navires=[1, 1])
            s["phase"] = "tempete" if TEMPETE.search(t) else "calme"
            if s["phase"] == "calme":
                s["etat"] = {"aube": [0.45, 1]}
        elif VILLE_TUILES.search(tout) and VILLE.search(t) and not ABIMEE.search(t) and not (volcan_sujet and erupte) and -800 <= a <= 1500:
            vide = bool(re.search(r"\bse vide\b|\bruines?\b|\bse depeuple\b|\babandonn", t))
            petite = bool(re.search(r"\bvillages?\b|\bbourgades?\b|\bcabanes?\b", t))
            grande = bool(re.search(r"\bmillion|\bplus grande ville\b|\b[1-9]\d\d 000\b", t))
            de = taille if taille is not None else (0.03 if petite else 0.35)
            a_ = max(de, 1.0 if grande or vide else 0.30 if petite else min(0.8, de + 0.35))
            s = dict(style="ville", etat={"taille": [1.0 if vide else de, a_], **({"abandon": [0, 1]} if vide else {})})
            if annees[k] is not None and a >= 80 and "rome" in tout and not re.search(r"\bpompei\b|\bconstantinople\b|\bcarthage\b", sujet):
                s["colisee"] = True                      # le Colisée est inauguré en 80
            taille = a_
        elif k > 0 and -800 <= a <= 1500 and annees[k] is not None and (BATAILLE.search(t) or k in coeur) and not PAS_BATAILLE.search(t) and not AUTRES_ARMEES.search(sujet + " " + t):
            s = dict(style="bataille", phase="piege" if PIEGE.search(t) else "face" if re.search(r"\baffront(e|ent)\b|\bfait face\b|\bs'avance|\bmarche(nt)? (sur|vers)", t) else "choc")
            if not PIEGE.search(tout):                   # on ne montre jamais un camp plus nombreux si le texte ne le dit pas
                s["egales"] = True
            if romain and -400 <= a <= 300:
                s["boucliers"] = "longs"                 # le grand bouclier des légions
        if not s:
            continue
        maxi = MAXI[s["style"]] + (2 if s["style"] == "bataille" and "bataille" in sujet else 0)
        if s["style"] == "bataille" and k in ailleurs and restent(k) + compte.get("bataille", 0) >= maxi:
            continue                                     # les places vont d'abord à la bataille du titre
        if compte.get(s["style"], 0) >= maxi:
            continue
        s["plan"] = compte.get(s["style"], 0)
        compte[s["style"]] = s["plan"] + 1
        out[k] = s
    return out


# ------------------------------------------------------------------------------------------ Et si : le phénomène en grand
def metres(p):
    """La profondeur dite dans la phrase, en mètres (« 10 935 mètres », « 3,8 kilomètres »), ou None."""
    m = re.search(r"(\d{1,3}(?:[\s\u202f\u00a0]\d{3})+|\d+)(?:,(\d+))?\s*(m[èe]tres?|m|kilom[èe]tres?|km)\b(?!\s*(?:/|par|cube|carr|³|²))", str(p))
    if not m:
        return None
    v = float(re.sub(r"\D", "", m.group(1)) + "." + (m.group(2) or "0"))
    v *= 1000 if m.group(3).lower().startswith("k") else 1
    return v if 1 <= v <= 11000 else None


def _limiter(cand, n):
    """Au plus PART_ET_SI des phrases ; les meilleures d'abord (poids), puis dans l'ordre du récit."""
    vus = {}
    for k in sorted(cand):                               # jamais trois fois la même image (la nuit sans Lune : une seule fois)
        cle = repr({x: y for x, y in cand[k][1].items() if x != "etat"}) + repr(sorted((cand[k][1].get("etat") or {}).items())[:1])
        vus[cle] = vus.get(cle, 0) + 1
        if vus[cle] > (1 if "('absente', [1, 1])" in cle else 2):
            cand[k] = None
    cand = {k: v for k, v in cand.items() if v}
    garde = sorted(sorted(cand, key=lambda k: (-cand[k][0], k))[:max(1, int(n * PART_ET_SI))])
    return {k: dict(cand[k][1], plan=j) for j, k in enumerate(garde)}


def _et_si(phrases, titre):
    t0, n = plat(titre), len(phrases) - 1                # la question finale n'est jamais couverte
    cand = {}
    if re.search(r"\blune\b", t0) and re.search(r"disparai|rapproch|tomb|expos|bris|dechir|s'ecras", t0):
        vers = bool(re.search(r"rapproch|tomb|s'ecras", t0))
        rompue = False
        for k, p in enumerate(phrases[:n]):
            t = plat(p)
            a, b = (0.15 + 0.8 * k / n, 0.15 + 0.8 * (k + 1) / n) if vers else (0.0, 0.0)
            if re.search(r"dechir|disloqu|morcel|fragment|\bbris|\broche\b|\banneaux?\b|debris|pulveris", t) or (k == 0 and re.search(r"expos|bris|dechir", t0)):
                cand[k] = (3, dict(style="lune", etat={"approche": [max(b, 0.9) if vers else 0.45] * 2, "dechire": [0.85, 1] if rompue else [0, 1]}))
                rompue = True
            elif rompue:
                continue                                 # une Lune en morceaux ne redevient jamais entière
            elif vers and (k == 0 or re.search(r"\blune\b|\bciel\b|\bmarees?\b|\bvagues?\b|\bcotes?\b|\bmer\b|\bsatellite\b|\borbite\b|kilomet", t)):
                cand[k] = (3 if k == 0 else 2, dict(style="lune", etat={"approche": [a, b]}))
            elif not vers and k == 0:
                cand[k] = (3, dict(style="lune", etat={"absente": [0, 1]}))
            elif not vers and re.search(r"\bnuits?\b|\bobscur|\bsombres?\b", t):
                cand[k] = (2, dict(style="lune", etat={"absente": [1, 1], "vagues": [0.5, 0.3]}))
            elif not vers and re.search(r"\bmarees?\b", t) and not re.search(r"\d|soleil", t):
                cand[k] = (2, dict(style="lune", etat={"absente": [1, 1], "vagues": [0.5, 0.15]}))
    elif re.search(r"\bsoleil\b", t0) and re.search(r"etei|disparai|s'arret", t0):
        gel = 0.0
        for k, p in enumerate(phrases[:n]):
            t = plat(p)
            if k == 0:
                cand[k] = (3, dict(style="soleil", phase="astre", etat={"eclat": [1, 0.02]}))
            elif re.search(r"\b(8|huit) minutes\b|\bderniers? rayons?\b|\bderniere lumiere\b", t):
                cand[k] = (3, dict(style="soleil", phase="jour"))
            elif re.search(r"\bgel|\bglac|\bfroid|\btemperature|°c|\bdegres\b", t):
                cand[k] = (2, dict(style="soleil", phase="gel", etat={"gel": [gel, min(1.0, gel + 0.5)]}))
                gel = min(1.0, gel + 0.5)
            elif not gel and re.search(r"\bnuit\b|\bobscur|\bnoir\b|\betoiles?\b|\btenebres\b", t):
                cand[k] = (2, dict(style="soleil", phase="nuit"))
    elif re.search(r"\bfosse\b|\bmariannes\b|\babyss|\b(fond|profond\w*) .{0,20}(ocean|mer)", t0):
        prof = 0.0
        for k, p in enumerate(phrases[:n]):
            v, t = metres(p), plat(p)
            if v and v >= prof and re.search(r"profond|\bfond|\bdescen|\bdes\b|\ba\b|\bsous\b", t):
                cand[k] = (3, dict(style="descente", mesure=True, etat={"profondeur": [prof, v]}))
                prof = v
            elif k == 0:
                cand[k] = (3, dict(style="descente", etat={"profondeur": [0, 60]}))
                prof = 60.0
            elif re.search(r"\blumiere\b|\bnoir\b|\bobscur|\bdescen|\bpression\b|\bcreatures?\b|\bmeduses?\b|\bsous-marin", t):
                cand[k] = (1, dict(style="descente", etat={"profondeur": [prof, prof]}))
    elif re.search(r"\bvolcans?\b", t0) and "super" not in t0:   # (un supervolcan est une plaine effondrée, pas une montagne)
        faits = False
        for k, p in enumerate(phrases[:n]):
            t = plat(p)
            if re.search(r"\beruption|\bexplos|\bcendres?\b|\bnuage\b|\bvolcan\b|\blave\b", t):
                phase = "cendres" if re.search(r"\bcendres?\b", t) else "nuage" if faits else "explosion"
                cand[k] = (3 if k == 0 else 2, dict(style="volcan", phase=phase, sans_ville=True))
                faits = True
    return _limiter(cand, len(phrases)) if cand else {}


# ------------------------------------------------------------------------------------------ pose dans le story-board
def _couper_dessous(sb, a, b):
    """Une planche ou un globe cachés par la grande scène sont retirés, ou raccourcis s'ils dépassent."""
    garde = []
    for sc in sb["scenes"]:
        if sc["type"] in ("calque", "globe") and sc["debut"] < b - 0.05 and a < sc["fin"] - 0.05:
            if sc["fin"] - b >= 1.5 and sc["type"] == "calque" and len(sc.get("planches") or []) <= 1 and sc["debut"] >= a - 0.05:
                sc = dict(sc, debut=round(b, 3))
            elif a - sc["debut"] >= 1.5:
                sc = dict(sc, fin=round(a, 3))
            else:
                continue
        garde.append(sc)
    sb["scenes"] = garde


def choisir(anim, script):
    """{n° de phrase: scène} pour cette vidéo (vide = on garde le style habituel)."""
    ph = [str(p.get("ecrit") or "") for p in script.get("phrases") or []]
    if len(ph) < 4:
        return {}
    style = (anim or {}).get("style")
    titre = " ".join(str(x or "") for x in (script.get("sujet_titre"), script.get("titre"), (anim or {}).get("titre"))).replace("**", "")
    if style == "histoire":
        if not any(sc.get("espace") for sc in anim.get("scenes") or []):
            return {}                                    # anciennes cartes (relief, parchemin…) : style d'origine
        annees, a = [], None
        for p in ph:
            dites = annees_dites(p)
            a = dites[0] if dites else a
            annees.append(a)
        return _histoire(ph, titre, annees)
    if style == "explication":
        return _et_si(ph, titre)
    return {}


def appliquer(sb, anim, script, debuts, total, journal=print):
    """Pose les grandes scènes dans `sb` ; renvoie leur nombre."""
    if not voulu() or not debuts or not sb.get("scenes"):
        return 0
    choix = choisir(anim, script)
    fin = lambda k: debuts[k + 1] if k + 1 < len(debuts) else total   # noqa: E731
    pris = [(s["debut"], s["fin"]) for s in sb["scenes"] if s.get("type") in ("satellite", "question")]
    n = 0
    for k, s in sorted(choix.items()):
        a, b = debuts[k], fin(k)
        if b - a < 1.2 or any(x < b - 0.05 and a < y - 0.05 for x, y in pris):
            continue
        _couper_dessous(sb, a, b)
        coul = list(dict.fromkeys(f.get("couleur") for sc in sb["scenes"] if sc.get("type") == "carte" and sc["debut"] <= a < sc["fin"]
                                  for f in sc.get("formes") or [] if f.get("couleur")))
        coul = [CAMPS[c] for c in coul if c in CAMPS]
        if s["style"] == "bataille" and len(coul) >= 2:
            s = dict(s, couleurs=coul[:2])               # les camps gardent leurs couleurs de la carte
        sb["scenes"].append(dict(s, type="spectacle", debut=round(a, 3), fin=round(b, 3), sans_voile=True, etiquettes=[]))
        n += 1
    n += _tunnel(sb, anim, script, debuts, choix)
    n += _boucle(sb, debuts, total)
    sb["scenes"].sort(key=lambda s: (s["debut"], s.get("type") == "question"))
    if n:
        journal(f"  🎬 {n} grande(s) scène(s) : " + ", ".join(dict.fromkeys(s["style"] for s in sb["scenes"] if s["type"] == "spectacle")))
    return n


def _boucle(sb, debuts, total):
    """(25/12, les 15 dernières secondes presque vides) la question est posée sur la PREMIÈRE grande scène : la caméra y revient, et la
    dernière image est exactement la première de la vidéo (TikTok la relance sans coupure visible)."""
    q = next((s for s in sb["scenes"] if s.get("type") == "question"), None)
    s0 = next((s for s in sb["scenes"] if s.get("type") == "spectacle" and s["debut"] < 0.05), None)
    if not q or not s0 or q["debut"] < debuts[-1] - 0.05 or total - q["debut"] < 1.5 or s0["style"] == "temps":
        return 0
    sb["scenes"].append(dict(s0, debut=q["debut"], fin=round(total, 3), boucle=round(s0["fin"] - s0["debut"], 3)))
    return 1


def _tunnel(sb, anim, script, debuts, choix):
    """L'accroche, puis le TUNNEL DU TEMPS à la fin de la 2e phrase : il s'arrête sur l'année où le récit commence, à l'instant où
    la voix la dit. Seulement si cette 2e phrase n'a ni date ni scène à elle, et si l'on croise au moins deux repères."""
    ph = script.get("phrases") or []
    if anim.get("style") != "histoire" or not any(sc.get("espace") for sc in anim.get("scenes") or []) or len(ph) < 5 or 1 in choix:
        return 0
    if annees_dites(ph[0].get("ecrit") or "") or annees_dites(ph[1].get("ecrit") or ""):
        return 0
    dites = annees_dites(ph[2].get("ecrit") or "")
    b = debuts[2]
    if not dites or sum(r > dites[0] for r in REPERES_TUNNEL) < 2 or b - debuts[1] < 2.4:
        return 0
    a = round(max(debuts[1] + 0.6, b - TUNNEL_S), 3)
    _couper_dessous(sb, a, b)
    sb["scenes"].append(dict(type="spectacle", style="temps", debut=a, fin=round(b, 3), depart=2026, arrivee=dites[0], sans_voile=True, etiquettes=[]))
    for c in sb.get("chrono") or []:                     # l'année en haut attend la fin du tunnel (jamais deux années à la fois)
        if a - 5 < c["a"] < b:
            c["a"] = round(b, 3)
    return 1
