"""Liste de contrôle COMPLÈTE de la 3D, du motion design, de l'habillage et du texte (06/12, après la vidéo Fort Hood ;
l'auteur : « une multitude de listes complètes de tests et de règles pour qu'il n'y ait plus le moindre problème dans les
créations 3D et motion design »).

Chaque contrôle (`CONTROLES`) a : un code, son domaine, ce qu'il vérifie, la vidéo où le défaut a été vu. Pour chacun :
  - `verifier(script, articles)` le TROUVE sur la vidéo (règle de regles.py : un défaut bloquant restant = « à vérifier ») ;
  - `nettoyer(script, articles)` le RÉPARE quand c'est sûr (rien d'inventé : on coupe, on retire, on reprend un mot du texte) ;
    appelé sur la réalisation juste avant le dessin (`realisateur.pour_rendu`) et par la réparation des règles.
Un contrôle « avis » (bloquant = False) est seulement écrit au journal (la cause est corrigée à la source).

Fort Hood (06/12, 17 phrases, 3D) : famille « animal » (« ours » trouvé dans « toujours »), épingle « October », date
« SAMEDI 6 DÉCEMBRE 202 », titres coupés « PROPOSE D'ABORD DE DIFFU », titres décousus « NOVEMBRE PÉNÈTRE », 📌 trois fois,
🎖️ sur une condamnation à mort, deux animations l'une sur l'autre, juge fédéral debout dans le champ de la fusillade,
homme paralysé qui marche, « Et toi ? » puis « Et toi, … », mention sur 2 lignes par-dessus la source, compteur qui défile
« 29+ », texte noir illisible, « fusillade militaire » pour « firing squad », « pour éviter un scandale » inventé,
#insolite #buzz sur une exécution, commentaires de lecteurs lus comme l'article.
"""
import calendar
import re
import unicodedata

# (code, domaine, ce qui est contrôlé, vu dans, bloquant)
CONTROLES = [
    # ---- motion design (petites animations de coin et planches plein écran)
    ("texte_tronque", "motion", "un mot affiché coupé en plein mot (« DIFFU », « PRÉCIPITATIO ») : complété ou retiré", "Fort Hood, 06/12", True),
    ("titre_decousu", "motion", "un titre fait de mots pris çà et là dans la phrase (« NOVEMBRE PÉNÈTRE ») : remplacé par un "
                                "groupe de mots qui se suivent", "Fort Hood, 06/12", True),
    ("emoji_generique", "motion", "pictogramme passe-partout (📌, 📰, ❓) : remplacé par celui de la phrase, ou aucun", "Fort Hood, 06/12", True),
    ("emoji_repete", "motion", "même pictogramme plus de 2 fois dans la vidéo", "Fort Hood, 06/12", True),
    ("emoji_deplace", "motion", "pictogramme joyeux ou honorifique (🎖️ 🏆 🎉 😀 👍) sur un drame, une condamnation, un deuil",
                                "Fort Hood, 06/12", True),
    ("motion_superposees", "motion", "deux animations au même moment ou qui se suivent du même côté (l'une cache l'autre)",
                                     "Fort Hood, 06/12", True),
    ("motion_vide", "motion", "animation sans titre, sans nom, sans chiffre ni point (un cadre vide)", "Fort Hood, 06/12", True),
    ("etiquette_doublon", "motion", "la même étiquette deux fois dans la même scène", "Fort Hood, 06/12", True),
    ("chiffre_absent", "motion", "chiffre affiché qui n'est dit dans aucune phrase de sa scène", "Nvidia r5, 06/12", True),
    # ---- 3D
    ("repere_incomplet", "3d", "nom d'une personne coupé (« le juge federal Anthony ») ou sans ses accents : nom complet du texte",
                               "Fort Hood, 06/12", True),
    ("personne_absente", "3d", "juge, président, ministre, avocat… debout sur le lieu de l'événement alors qu'il agit ailleurs",
                               "Fort Hood, 06/12", True),
    ("paralyse_marche", "3d", "personne paralysée (le texte le dit) qui marche ou court", "Fort Hood, 06/12", True),
    ("scene_3d_vide", "3d", "reconstitution 3D où presque rien ne se passe (figurines immobiles) : le sujet aurait dû être en "
                            "motion design", "Fort Hood, 06/12", False),
    ("style_inadapte", "3d", "récit surtout judiciaire (moins de 30 % de phrases physiques) fait en 3D", "Fort Hood, 06/12", False),
    # ---- habillage (bandeau du haut, carte, question, mentions)
    ("date_tronquee", "habillage", "lieu et date coupés au milieu d'un nombre (« DÉCEMBRE 202 »)", "Fort Hood, 06/12", True),
    ("jour_faux", "habillage", "jour de la semaine qui ne correspond pas à la date (« SAMEDI 6 DÉCEMBRE 2026 » = dimanche)",
                               "Fort Hood, 06/12", True),
    ("lieu_faux", "habillage", "épingle de carte sur un mois, un jour ou un mot courant (« October »)", "Fort Hood, 06/12", True),
    ("question_double", "habillage", "carte finale « Et toi ? » puis la question qui recommence par « Et toi, »", "Fort Hood, 06/12", True),
    ("mention_longue", "habillage", "mention du bas trop longue pour une ligne (elle chevauchait la source)", "Fort Hood, 06/12", True),
    # ---- texte
    ("faux_ami", "texte", "traduction fausse d'un mot anglais des articles (« firing squad » → « fusillade »)", "Fort Hood, 06/12", True),
    ("motif_invente", "texte", "une raison inventée (« pour éviter un scandale ») absente des articles", "Fort Hood, 06/12", True),
    ("hashtag_leger", "texte", "#insolite, #buzz, #drole sur un drame, un procès ou une exécution", "Fort Hood, 06/12", True),
    ("famille_douteuse", "texte", "famille du sujet que les mots du texte ne soutiennent pas (procès classé « animal »)",
                                  "Fort Hood, 06/12", True),
    ("commentaires_lecteurs", "sources", "commentaires des lecteurs lus comme l'article (« No sympathy for the Devil. Rigo »)",
                                         "Fort Hood, 06/12", True),
]
# ---- À L'ESSAI (06/12, plan « tout intégrer ») : tirés des grandes bases publiques (ConceptNet, ATOMIC, tailles réelles,
# Natural Earth, déontologie de la BBC). Ils SIGNALENT seulement (avis au journal et dans `script["_avis"]`) ; un contrôle
# ne devient bloquant que lorsque l'auteur l'a validé après plusieurs vidéos : Réglages → `controles.valides` (liste de codes).
CONTROLES += [
    ("bon_sens_lieu", "3d", "objet jamais vu dans ce décor par les bases de bon sens (bateau dans le désert, poisson sur "
                            "l'autoroute) : souvent une erreur de décor, parfois l'insolite du jour", "essai 06/12", False),
    ("bon_sens_action", "3d", "action que les bases disent impossible pour cet objet (« un cochon ne vole pas »)", "essai 06/12", False),
    ("taille_irreelle", "3d", "objet fabriqué pièce par pièce plus grand ou plus petit que dans la réalité", "essai 06/12", False),
    ("reconstitution_non_signalee", "habillage", "scène 3D sans la mention « Reconstitution » (BBC, Ofcom : ne pas tromper)",
                                                 "essai 06/12", False),
    ("territoire_dispute", "texte", "territoire disputé (Natural Earth) présenté comme appartenant à un pays : dire "
                                    "« contrôlé par… », « revendiqué par… »", "essai 06/12", False),
    # vidéo finie (qualite_video.py)
    ("epilepsie", "video", "plus de 3 flashs par seconde (IRIS d'Electronic Arts, WCAG 2.3.1, ISO 9241-391)", "essai 06/12", False),
    ("ecran_noir", "video", "plus d'1 s d'écran noir au milieu de la vidéo (ffmpeg blackdetect)", "essai 06/12", False),
    ("lecture_rapide", "habillage", "phrase écrite trop longue pour être lue (plus de 17 signes par seconde)", "essai 06/12", False),
    ("fin_de_ligne", "habillage", "texte affiché qui finit par un petit mot (« LE », « DE »)", "essai 06/12", False),
    ("grammalecte", "texte", "faute d'accord, de confusion ou de typographie trouvée par Grammalecte (« partisan ielle »)",
                             "essai 06/12", False),
]
CODES = {c[0] for c in CONTROLES}
BLOQUANTS = {c[0] for c in CONTROLES if c[4]}
EN_ESSAI = {"bon_sens_lieu", "bon_sens_action", "taille_irreelle", "reconstitution_non_signalee", "territoire_dispute",
            "epilepsie", "ecran_noir", "lecture_rapide", "fin_de_ligne", "grammalecte", "texte_chevauche"}


def valides():
    """Codes à l'essai que l'auteur a rendus bloquants (Réglages → controles.valides)."""
    try:
        from .commun import reglages
        return set((reglages().get("controles") or {}).get("valides") or []) & EN_ESSAI
    except Exception:
        return set()


def bloquant(code):
    return code in BLOQUANTS or code in valides()


def _plat(t):
    t = unicodedata.normalize("NFD", str(t or "").replace("’", "'").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _mots(t):
    return re.findall(r"[a-zà-ÿ0-9]+", str(t or "").lower().replace("’", "'"))


def _phrases(script):
    return [p.get("ecrit") or "" for p in script.get("phrases") or []]


def _texte_articles(articles):
    return " ".join(str(a.get("texte") or "") + " " + str(a.get("titre") or "") for a in articles or [] if isinstance(a, dict))


# ---------------------------------------------------------------------------------------------- textes affichés
AFFICHES_MOTION = ("titre", "nom", "quoi", "texte", "mot_bloque", "sous", "role", "citation", "valeur", "tampon")


def _scenes(script):
    anim = script.get("animation") if isinstance(script.get("animation"), dict) else {}
    return anim.get("scenes") or [] if isinstance(anim, dict) else []


def _planches(script):
    """Les planches du motion design plein écran (elles écrivent aussi des titres, des noms et des pictogrammes)."""
    return [pl for sc in _scenes(script) if sc.get("type") in ("explication", "calque") for pl in sc.get("planches") or [] if isinstance(pl, dict)]


def _textes_scene(sc):
    """(clé, texte) de tout ce qu'une scène de motion design ÉCRIT (pour les contrôles de mots)."""
    out = [(k, sc.get(k)) for k in AFFICHES_MOTION if isinstance(sc.get(k), str) and sc.get(k)]
    for i in sc.get("infos") or []:
        if isinstance(i, dict):
            out += [("info", i.get("texte"))] if i.get("texte") else []
    for p in sc.get("points") or []:
        if isinstance(p, dict) and p.get("texte"):
            out.append(("point", p["texte"]))
    for k in ("depuis", "vers"):
        if isinstance(sc.get(k), dict) and sc[k].get("nom"):
            out.append((k, sc[k]["nom"]))
    return out


ABREVIATIONS = {"min", "max", "km", "kg", "sec", "env", "etc", "nov", "dec", "oct", "sept", "janv", "fev", "avr", "juil",
                "info", "infos", "pub", "photo", "auto", "moto", "metro", "ado", "ados", "pro", "pros", "expo", "labo",
                "resto", "appli", "app", "ceo", "pdg", "usa", "onu", "otan"}


def mot_tronque(texte, source):
    """Le 1er mot du texte qui est un DÉBUT de mot de la source sans être lui-même un mot de la source (« DIFFU » pour
    « diffuser »). Renvoie (mot coupé, mot entier) ou None. 3 lettres au moins ; un mot entier ailleurs n'est pas coupé."""
    src = set(_mots(_plat(source)))
    from .defauts import _dico
    dico = _dico()
    dico = dico if len(dico) >= 50000 else ()
    for w in _mots(_plat(texte)):
        if len(w) < 3 or w in src or w.isdigit() or w in ABREVIATIONS or w in dico:
            continue
        entiers = sorted({s for s in src if s.startswith(w) and len(s) > len(w)}, key=len)
        if entiers:
            return w, entiers[0]
    return None


def _entier_dans(source, plat_entier):
    """Le mot de la source (avec ses accents) dont la forme sans accent est `plat_entier`."""
    for w in re.findall(r"[A-Za-zÀ-ÿ0-9'’-]+", source or ""):
        if _plat(w) == plat_entier:
            return w
    return plat_entier


def reparer_tronque(texte, source, maxi=28):
    """Complète le mot coupé si le texte tient encore (`maxi` signes), sinon le retire avec ce qui le suit."""
    r = mot_tronque(texte, source)
    if not r:
        return texte
    coupe, entier = r
    m = re.search(r"(?i)\b" + r"".join(re.escape(c) if c.isalnum() else "." for c in coupe) + r"\b", _plat(texte))
    if not m:
        return texte
    debut, fin = m.span()
    vrai = _entier_dans(source, entier)
    if texte[debut:fin].isupper():
        vrai = vrai.upper()
    nouveau = texte[:debut] + vrai + texte[fin:]
    if len(nouveau) <= maxi:
        return nouveau
    from .affichage import couper_au_mot
    return couper_au_mot(texte[:debut].rstrip(), maxi)


MOIS_JOURS = re.compile(r"^(?:janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre|lundi|"
                        r"mardi|mercredi|jeudi|vendredi|samedi|dimanche)$")
PETITS = {"de", "du", "des", "d", "la", "le", "les", "l", "a", "au", "aux", "et", "en", "ou", "par", "pour", "sur", "sous",
          "un", "une", "ce", "ces", "son", "sa", "ses", "leur", "il", "elle", "ils", "elles", "qui", "que", "qu", "se", "s",
          "ne", "pas", "plus", "est", "sont", "a", "ont", "y", "dans", "avec", "vers", "chez", "apres", "avant", "depuis",
          "contre", "entre", "sans", "selon", "lors", "pendant", "comme", "mais", "donc", "car", "puis"}


def titre_decousu(titre, phrase):
    """Vrai si un titre de 2 mots ou plus est fait de mots de la phrase qui ne s'y SUIVENT pas (petits mots mis à part)
    (« NOVEMBRE PÉNÈTRE » pour « Le 5 novembre 2009, il pénètre… »)."""
    t = [w for w in _mots(_plat(titre)) if w not in PETITS]
    if len(t) < 2:
        return False
    p = _mots(_plat(phrase))
    if not all(w in p for w in t):
        return False                      # titre qui n'est pas fait de mots de la phrase : pas ce contrôle
    plein = [w for w in p if w not in PETITS]
    for i in range(len(plein) - len(t) + 1):
        if plein[i:i + len(t)] == t:
            return False
    return True


def groupe_contigu(phrase, n=3):
    """Le premier groupe de mots forts qui se SUIVENT dans la phrase (2 à n mots, sans date, nombre ni petit mot au bout) :
    « il pénètre armé dans le centre » → « PÉNÈTRE ARMÉ »."""
    morceaux = re.split(r"[,.;:!?«»()]", phrase or "")
    seul = ""
    for m in morceaux:
        mots = re.findall(r"[A-Za-zÀ-ÿ'’-]+|\d+", m)
        for i, w in enumerate(mots):
            pw = _plat(w).strip("'")
            if len(pw) < 4 or pw in PETITS or MOIS_JOURS.match(pw) or pw.isdigit():
                continue
            groupe = [w]
            for x in mots[i + 1:i + n]:
                px = _plat(x).strip("'")
                if px.isdigit() or MOIS_JOURS.match(px):
                    break
                groupe.append(x)
            while len(groupe) > 1 and _plat(groupe[-1]).strip("'") in PETITS:
                groupe.pop()
            if len(groupe) >= 2:
                return " ".join(groupe).upper()
            seul = seul or groupe[0].upper()
    return seul


# ---------------------------------------------------------------------------------------------- pictogrammes
GENERIQUES = {"📌", "📰", "❓", "🔲", "▪️", "⬜"}
JOYEUX = {"🎖️", "🎖", "🏅", "🏆", "🥇", "🎉", "🎊", "🥳", "😀", "😃", "😄", "😁", "😂", "🤣", "😊", "👍", "👏", "❤️", "💖",
          "✨", "🌟", "🎁", "🍾", "🥂", "💃", "🕺", "😎", "🤩", "🙌"}
GRAVES = {"crime", "proces", "catastrophe", "accident", "incendie_explosion", "disparition"}
LEGERS = {"insolite", "buzz", "drole", "humour", "lol", "fun", "wtf", "mdr", "trop", "incroyable", "fyp", "viral", "pourtoi"}


def est_grave(script):
    """Drame, procès, condamnation, deuil : ton grave (ni pictogramme joyeux, ni hashtag léger)."""
    from . import familles
    texte = " ".join(_phrases(script) + [str(script.get("titre") or "")])
    return script.get("famille") in GRAVES or familles.est_drame(texte) or bool(
        re.search(r"ex[ée]cut|condamn|peine de mort|perp[ée]tuit|meurtr|assassin|fusillad|attentat", texte, re.I))


def hashtag_leger(h):
    return _plat(str(h or "").lstrip("#")) in LEGERS


def _picto_de(phrase, pris=()):
    from .explication import _picto
    e = _picto(phrase or "")
    return "" if e in GENERIQUES or e in pris else e


def _emoji_grave(phrase):
    if re.search(r"juge|tribunal|cour|justice|proc[èe]s|condamn|peine|appel|ex[ée]cut|sentence|avocat", phrase or "", re.I):
        return "⚖️"
    if re.search(r"pr[ée]sident|gouvern|ministre|s[ée]nat|congr", phrase or "", re.I):
        return "🏛️"
    return ""


# ---------------------------------------------------------------------------------------------- dates
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre", "novembre", "decembre"]
MOIS_EN = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
DATE_COMPLETE = re.compile(r"\b(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\s+(\d{1,2})(?:er)?\s+"
                           r"(janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre)\s+(\d{4})\b")


def date_tronquee(t):
    """« …DÉCEMBRE 202 » : un nombre de 1 à 3 chiffres collé à la fin après un mois (année coupée)."""
    return bool(re.search(r"\b(?:" + "|".join(MOIS) + r")\s+\d{1,3}\s*$", _plat(t)))


def jour_faux(t):
    """(jour écrit, vrai jour) si le jour de la semaine ne correspond pas à la date, sinon None."""
    m = DATE_COMPLETE.search(_plat(t))
    if not m:
        return None
    if int(m.group(4)) < 1583:            # (12/12, Histoire) avant le calendrier grégorien : jour impossible à recalculer
        return None
    try:
        vrai = JOURS[calendar.weekday(int(m.group(4)), MOIS.index(m.group(3)) + 1, int(m.group(2)))]
    except ValueError:
        return None
    return (m.group(1), vrai) if vrai != m.group(1) else None


def _date_dans(textes, an, mois, jour):
    bas = _plat(textes)
    return bool(re.search(rf"\b{jour}(?:er)?\s+{MOIS[mois - 1]}\b", bas) or
                re.search(rf"\b{MOIS_EN[mois - 1]}\s+{jour}(?:st|nd|rd|th)?\b", bas) or
                re.search(rf"\b{jour}(?:st|nd|rd|th)?\s+{MOIS_EN[mois - 1]}\b", bas))


def corriger_date(t, textes=""):
    """Lieu et date propres : année coupée retirée ; jour de la semaine faux → la date de ce jour à ±3 jours si les
    textes la citent, sinon le jour est retiré (jamais une date inventée)."""
    u = str(t or "")
    if date_tronquee(u):
        frag = re.search(r"(\d{1,3})\s*$", u).group(1)
        annees = [a for a in re.findall(r"\b((?:19|20)\d\d)\b", textes or "") if a.startswith(frag)]
        if annees:                                   # l'année coupée est complétée d'après les textes (« 202 » → « 2026 »)
            u = re.sub(r"\d{1,3}\s*$", max(set(annees), key=annees.count), u)
        else:
            u = re.sub(r"\s+\d{1,3}\s*$", "", u).rstrip(" ·,")
    m = DATE_COMPLETE.search(_plat(u))
    if m and jour_faux(u):
        jour_dit, j, mois, an = m.group(1), int(m.group(2)), MOIS.index(m.group(3)) + 1, int(m.group(4))
        import datetime
        base = datetime.date(an, mois, j)
        bonne = None
        for d in (-1, 1, -2, 2, -3, 3):
            x = base + datetime.timedelta(days=d)
            if JOURS[x.weekday()] == jour_dit and _date_dans(textes, x.year, x.month, x.day):
                bonne = x
                break
        a, b = m.span()
        morceau = u[a:b]
        if bonne:
            nouveau = re.sub(r"\b\d{1,2}(?:er)?\b", str(bonne.day) if bonne.day != 1 else "1er", morceau, count=1)
            if bonne.month != mois:
                nouveau = re.sub(r"(?i)" + morceau.split()[2], ["JANVIER", "FÉVRIER", "MARS", "AVRIL", "MAI", "JUIN", "JUILLET",
                                 "AOÛT", "SEPTEMBRE", "OCTOBRE", "NOVEMBRE", "DÉCEMBRE"][bonne.month - 1], nouveau)
        else:
            nouveau = morceau.split(None, 1)[1]          # le jour de la semaine est retiré
        u = u[:a] + nouveau + u[b:]
    return u


# ---------------------------------------------------------------------------------------------- texte
# (anglais des articles, traduction fausse dans le texte, bonne traduction) — (06/12, Fort Hood)
FAUX_AMIS = [
    (r"firing squad", r"\bfusillades?(?: militaires?)?\b", "exécution par peloton"),
    (r"live-?stream\w* (?:the |his )?execution|execution .{0,40}live-?stream", r"\bdiffuser la sentence\b", "diffuser l'exécution"),
    (r"eventually", r"\béventuellement\b", "finalement"),
    (r"actually", r"\bactuellement\b", "en réalité"),
    (r"\bcontrol(?:led)? (?:the )?(?:fire|blaze)", r"\bcontrôl\w* l'incendie\b", "maîtrise l'incendie"),
    (r"\bsensible\b", r"\bsensible\b", "raisonnable"),
    (r"\bcharged with\b", r"\bcharg[ée]e? de\b", "inculpé de"),
    (r"\bevidence\b", r"\b[ée]vidences?\b", "preuves"),
    (r"\bcrime scene\b", r"\bsc[èe]ne de crime\b", "lieu du crime"),
]
MOTIF = re.compile(r"\b(?:pour (?:[ée]viter|ne pas)|afin d['’]?(?:[ée]viter|emp[êe]cher)|par (?:peur|crainte) d['’]?e?|"
                   r"dans le but d['’]?e?)\s+([^,.;!?]{3,60})", re.I)


def faux_amis(phrase, articles_txt):
    """[(mot faux, bonne traduction)] pour une phrase, d'après les mots anglais des articles."""
    out = []
    for anglais, faux, bon in FAUX_AMIS:
        if re.search(anglais, articles_txt, re.I) and re.search(faux, phrase or "", re.I):
            out.append((re.search(faux, phrase, re.I).group(0), bon))
    return out


def motif_invente(phrase, articles_txt):
    """La raison donnée (« pour éviter un scandale ») si ses mots importants ne sont nulle part dans les articles."""
    m = MOTIF.search(phrase or "")
    if not m or not articles_txt.strip():
        return None
    bas = _plat(articles_txt)
    forts = [w for w in _mots(_plat(m.group(1))) if len(w) >= 5 and w not in PETITS]
    if not forts:
        return None
    # racine de 5 lettres (français et anglais : « scandale » / « scandal »)
    if any(w[:5] in bas for w in forts):
        return None
    return m.group(0)


def sans_motif(phrase, motif):
    u = phrase.replace(motif, "")
    u = re.sub(r"\s+([,.;!?])", r"\1", re.sub(r"\s{2,}", " ", u)).strip()
    return re.sub(r",\s*\.$", ".", u)


# ---------------------------------------------------------------------------------------------- noms des personnes
def nom_complet(texte, phrases_txt):
    """« le juge federal Anthony » → « le juge fédéral Anthony Mattivi » : accents repris du texte dit, prénom complété par le
    nom de famille qui le suit dans le texte."""
    u = str(texte or "")
    if not u:
        return u
    mots_src = re.findall(r"[A-Za-zÀ-ÿ'’-]+", phrases_txt)
    accents = {}
    for w in mots_src:
        if _plat(w) != w.lower():
            accents.setdefault(_plat(w), w)

    def accent(m):
        w = m.group(0)
        v = accents.get(w.lower()) if w.lower() == _plat(w) else None
        if not v:
            return w
        return v.upper() if w.isupper() and len(w) > 1 else (v[:1].upper() + v[1:] if w[:1].isupper() else v[:1].lower() + v[1:])
    u = re.sub(r"[A-Za-zÀ-ÿ'’-]+", accent, u)
    dernier = re.search(r"([A-ZÀ-Ý][a-zà-ÿ'’-]+)\s*$", u)
    if dernier:
        suite = re.search(re.escape(dernier.group(1)) + r"\s+([A-ZÀ-Ý][a-zà-ÿ'’-]{2,})", phrases_txt)
        if suite and suite.group(1) not in u and _plat(suite.group(1)) not in PETITS:
            u = u.rstrip() + " " + suite.group(1)
    return u


# ---------------------------------------------------------------------------------------------- contrôle
def _sc_phrase_txt(sc, ph):
    return " ".join(ph[k] for k in sc.get("phrases") or [] if isinstance(k, int) and 0 <= k < len(ph))


def verifier(script, articles=None):
    """Tous les contrôles. Renvoie [{regle, ecran, message, bloquant, …}]."""
    ph = _phrases(script)
    tout = " ".join(ph)
    art = _texte_articles(articles)
    pb = []

    def ajoute(code, ecran, message, **x):
        pb.append(dict(regle=code, ecran=ecran, message=message, bloquant=code in BLOQUANTS, **x))

    scenes = _scenes(script)
    anim = script.get("animation") if isinstance(script.get("animation"), dict) else {}
    motions = [(j, sc) for j, sc in enumerate(scenes) if sc.get("type") == "motion"]
    grave = est_grave(script)
    vus = {}
    for j, sc in motions + [(None, pl) for pl in _planches(script)]:
        k = (sc.get("phrases") or [None])[0]
        src = _sc_phrase_txt(sc, ph) or tout
        for cle, t in _textes_scene(sc):
            r = mot_tronque(t, src + " " + tout)
            if r:
                ajoute("texte_tronque", k, f"animation « {t} » : mot coupé « {r[0]} » (au lieu de « {r[1]} »)", scene=j)
                break
        if sc.get("titre") and titre_decousu(sc["titre"], src):
            ajoute("titre_decousu", k, f"animation « {sc['titre']} » : mots pris çà et là dans la phrase", scene=j)
        e = sc.get("emoji")
        if e in GENERIQUES:
            ajoute("emoji_generique", k, f"pictogramme passe-partout {e}", scene=j)
        if e and grave and e in JOYEUX:
            ajoute("emoji_deplace", k, f"pictogramme {e} sur un sujet grave", scene=j)
        if e:
            vus.setdefault(e, []).append(j)
        if est_vide(sc):
            ajoute("motion_vide", k, "animation sans aucun texte", scene=j)
        from .motion import _nombres, _nombres_dits
        dits = _nombres_dits(src)
        for cle, t in [("titre", sc.get("titre"))] + [("valeur", i.get("valeur")) for i in sc.get("infos") or [] if isinstance(i, dict)]:
            faux = _nombres(t) - dits if t else set()
            if faux and not re.search(r"\b(?:19|20)\d\d\b", str(t)):
                ajoute("chiffre_absent", k, f"animation « {t} » : chiffre {', '.join(sorted(faux))} jamais dit dans sa phrase", scene=j)
                break
    for e, js in vus.items():
        if len(js) > 2:
            ajoute("emoji_repete", None, f"pictogramme {e} {len(js)} fois", scenes=js[2:])
    for (j1, a), (j2, b) in zip(motions, motions[1:]):
        ka, kb = set(a.get("phrases") or []), set(b.get("phrases") or [])
        if ka & kb:
            ajoute("motion_superposees", min(kb), "deux animations sur la même phrase", scene=j2)
        elif any(abs(x - y) == 1 for x in ka for y in kb) and (a.get("cote") or "droite") == (b.get("cote") or "droite"):
            ajoute("motion_superposees", min(kb), "deux animations qui se suivent du même côté", scene=j2)
    for j, sc in enumerate(scenes):
        etq = [(_plat(e if isinstance(e, str) else e.get("texte", ""))) for e in sc.get("etiquettes") or []]
        if len(set(x for x in etq if x)) < len([x for x in etq if x]):
            ajoute("etiquette_doublon", (sc.get("phrases") or [None])[0], "même étiquette deux fois", scene=j)
    # ---- 3D
    from . import physique as P
    k_par = P.phrase_paralysie(ph)
    for j, sc in enumerate(scenes):
        if sc.get("type") != "3d":
            continue
        objets = [o for o in sc.get("objets") or [] if isinstance(o, dict)]
        for r in sc.get("reperes") or []:
            if isinstance(r, dict) and r.get("texte") and nom_complet(r["texte"], tout) != r["texte"]:
                ajoute("repere_incomplet", r.get("phrase"), f"repère « {r['texte']} » : nom incomplet ou sans accents", scene=j)
        if sc.get("decor") not in ("interieur", "tribunal"):
            for o in objets:
                acts = {a.get("faire") for a in sc.get("actions") or [] if isinstance(a, dict) and a.get("objet") == o.get("id")}
                if o.get("type") in P.HUMAINS and P.absent_du_lieu(o) and acts <= {"parler", "apparaitre", "avancer"}:
                    ajoute("personne_absente", None, f"« {o.get('role') or o.get('id')} » n'était pas sur le lieu", scene=j)
        if k_par is not None:
            actions = [a for a in sc.get("actions") or [] if isinstance(a, dict)]
            qui = P.personne_paralysee(objets, actions, ph, k_par) if objets else None
            if qui and any(a.get("objet") == qui and a.get("faire") in P.MARCHE and (sc.get("accroche") or int(a.get("phrase") or 0) >= k_par)
                           for a in actions):
                ajoute("paralyse_marche", k_par, f"« {qui} » est paralysé mais marche", scene=j)
        fortes = [a for a in sc.get("actions") or [] if isinstance(a, dict) and a.get("faire") not in ("parler", "apparaitre", "avancer")]
        if objets and all(o.get("type") in P.HUMAINS + ("batiment",) for o in objets) and not fortes and len(sc.get("phrases") or []) >= 3:
            ajoute("scene_3d_vide", (sc.get("phrases") or [None])[0], "reconstitution où presque rien ne bouge", scene=j)
    if any(sc.get("type") == "3d" for sc in scenes):
        from . import explication as EX
        if script.get("famille") in EX.JUDICIAIRES and EX.part_physique(ph) <= EX.PART_PHYSIQUE_MAX:
            ajoute("style_inadapte", None, f"récit judiciaire ({EX.part_physique(ph):.0%} de phrases physiques) fait en 3D")
    # ---- habillage
    ld = str(anim.get("lieu_date") or "")
    if date_tronquee(ld):
        ajoute("date_tronquee", None, f"lieu et date coupés : « {ld} »")
    jf = jour_faux(ld)
    if jf:
        ajoute("jour_faux", None, f"« {ld} » : ce jour-là est un {jf[1]}, pas un {jf[0]}")
    from .osm import lieu_valable
    reel = anim.get("reel") if isinstance(anim.get("reel"), dict) else None
    if reel and reel.get("nom") and not lieu_valable(reel["nom"]):
        ajoute("lieu_faux", None, f"épingle sur « {reel['nom']} », qui n'est pas un lieu")
    for j, sc in enumerate(scenes):
        if sc.get("type") == "question" and re.match(r"\s*et toi\b", str(sc.get("texte") or ""), re.I) \
                and not (sc.get("titre") and not re.match(r"\s*et toi", sc["titre"], re.I)):
            ajoute("question_double", (sc.get("phrases") or [None])[0], "« Et toi ? » écrit deux fois sur la carte finale", scene=j)
        if len(str(sc.get("mention") or "")) > MENTION_MAX:
            ajoute("mention_longue", None, f"mention de {len(sc['mention'])} signes (une ligne au plus)", scene=j)
    # ---- texte
    if art.strip():
        for i, p in enumerate(ph):
            for faux, bon in faux_amis(p, art):
                ajoute("faux_ami", i, f"écran {i + 1} : « {faux} » est une mauvaise traduction (« {bon} »)", faux=faux, bon=bon)
            mo = motif_invente(p, art)
            if mo and 0 < i < len(ph) - 1:
                ajoute("motif_invente", i, f"écran {i + 1} : raison absente des articles (« {mo} »)", motif=mo)
        for a in articles or []:
            if isinstance(a, dict) and commentaires(a.get("texte")):
                ajoute("commentaires_lecteurs", None, f"article de {a.get('media') or a.get('source') or '?'} : commentaires de lecteurs")
                break
    if grave:
        legers = [h for h in (script.get("hashtags") or []) if hashtag_leger(h)]
        if legers:
            ajoute("hashtag_leger", None, f"hashtag(s) léger(s) sur un sujet grave : {' '.join(legers)}")
    pb += essais(script, scenes, ph)
    from . import familles
    if script.get("famille") and familles.famille_verifiee(script["famille"], script) != script["famille"]:
        ajoute("famille_douteuse", None, f"famille « {script['famille']} » que le texte ne soutient pas "
                                         f"(« {familles.famille_verifiee(script['famille'], script)} » d'après les mots)")
    return pb


MENTION_MAX = 110

# ---------- contrôles à l'essai ----------
# noms des sujets d'objets fabriqués → type de la table des tailles (« barrière » fabriquée = barrière)
NOMS_TAILLES = {"bus": "bus", "camion": "camion", "voiture": "voiture", "maison": "maison", "train": "train", "bateau": "bateau",
                "arbre": "arbre", "poteau": "poteau", "conteneur": "conteneur", "cuve": "cuve", "eolienne": "eolienne",
                "lampadaire": "lampadaire", "panneau": "panneau", "wagon": "wagon_citerne"}
# un territoire disputé « possédé » : appartient à, fait partie de, territoire russe / chinois…, province de
POSSESSION = re.compile(r"\b(?:appartien\w*|fait partie d|font partie d|(?:territoire|province|region|ile|iles) "
                        r"(?:russe|ukrainien\w*|chinois\w*|indien\w*|pakistanais\w*|marocain\w*|israelien\w*|syrien\w*|"
                        r"japonais\w*|britannique\w*|argentin\w*|espagnol\w*|francais\w*|georgien\w*|azerbaidjanais\w*|"
                        r"armenien\w*|serbe\w*|turc\w*|chypriote\w*|palestinien\w*|libanais\w*)\b)")
# noms trop vagues pour dire qu'on parle du territoire (pays entiers, régions voisines, mots courants)
PAS_UN_TERRITOIRE = {"wake", "israel", "belize", "north borneo", "nord-borneo", "malaysia", "scotland", "vojvodina",
                     "greenland", "new caledonia", "nansei-shoto", "fr. guiana", "french guiana", "american samoa",
                     "s. sudan", "south sudan", "dragonja", "dragonja river", "artigas"}
_TERR = []


def territoires():
    """(nom à chercher, nom français, note) des territoires disputés de Natural Earth (sans les noms de pays entiers)."""
    if not _TERR:
        import json
        import os
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "donnees", "territoires_disputes.json"),
                      encoding="utf-8") as f:
                liste = json.load(f).get("territoires") or []
        except (OSError, ValueError):
            liste = []
        pays = {_plat(t.get("controle_par")) for t in liste            # pays qui contrôlent (pas le territoire lui-même)
                if _plat(t.get("controle_par")) not in {_plat(n) for n in (t.get("noms") or []) + [t.get("nom") or ""]}} | {"spain", "morocco", "india", "china", "pakistan", "russia",
                                                               "ukraine", "georgia", "moldova", "kenya", "gabon", "sudan",
                                                               "iran", "azerbaijan", "venezuela", "guyana", "bhutan"}
        for t in liste:
            if not t.get("note") and t.get("nom") not in ("Kosovo", "Gaza", "West Bank", "Ceuta", "Melilla"):
                continue
            for n in set(t.get("noms") or []) | {t.get("nom_fr") or ""}:
                n = n.replace("\ufeff", "").strip()
                if len(n) >= 4 and _plat(n) not in pays and _plat(n) not in PAS_UN_TERRITOIRE and "," not in n:
                    _TERR.append((_plat(n), t.get("nom_fr") or n, t.get("note") or "statut disputé"))
    return _TERR


def territoire_possede(phrase):
    """(nom, note) si la phrase présente un territoire disputé comme appartenant à un pays, sinon None."""
    bas = _plat(phrase)
    if not POSSESSION.search(bas):
        return None
    for n, fr, note in territoires():
        if re.search(r"(?<![a-z])" + re.escape(n) + r"(?![a-z])", bas):
            return fr, note
    return None


def essais(script, scenes, ph):
    """Contrôles à l'essai (bon sens, tailles, mention, territoires) : jamais bloquants tant qu'ils ne sont pas validés."""
    from . import bon_sens as BS
    from . import physique as P
    out = []

    def ajoute(regle, ecran, message, **kw):
        out.append(dict(regle=regle, ecran=ecran, message=message + " (contrôle à l'essai)", bloquant=bloquant(regle), **kw))
    for j, sc in enumerate(scenes):
        if sc.get("type") != "3d":
            continue
        decor, vus = sc.get("decor"), set()
        for o in sc.get("objets") or []:
            if not isinstance(o, dict):
                continue
            t = o.get("type")
            if t in vus:
                continue
            vus.add(t)
            if BS.inhabituel(t, decor):
                ajoute("bon_sens_lieu", None, f"{t} dans le décor « {decor} » : jamais vu ensemble par les bases", scene=j)
            for a in sc.get("actions") or []:
                if isinstance(a, dict) and a.get("objet") == o.get("id") and BS.ne_peut_pas(t, a.get("faire")) \
                        and (P.PEUT.get(a.get("faire")) is None or P.PEUT[a.get("faire")](t)):
                    ajoute("bon_sens_action", a.get("phrase"), f"{t} qui doit « {a.get('faire')} » : impossible d'après les bases", scene=j)
                    break
            if t == "sur_mesure":
                nom = _plat(o.get("nom") or o.get("role") or o.get("id"))
                cle = next((v for k, v in NOMS_TAILLES.items() if re.search(r"\b" + k, nom)), None)
                pieces = [p for p in o.get("pieces") or [] if isinstance(p, dict) and isinstance(p.get("taille"), list)
                          and isinstance(p.get("pos"), list) and len(p["taille"]) == 3 and len(p["pos"]) == 3]
                if cle and pieces:
                    try:
                        xs = [p["pos"][0] - p["taille"][0] / 2 for p in pieces] + [p["pos"][0] + p["taille"][0] / 2 for p in pieces]
                        zs = [p["pos"][2] - p["taille"][2] / 2 for p in pieces] + [p["pos"][2] + p["taille"][2] / 2 for p in pieces]
                        msg = BS.taille_fausse(cle, round(max(max(xs) - min(xs), max(zs) - min(zs)), 1), marge=0.5)
                    except (TypeError, ValueError):
                        msg = None
                    if msg:
                        ajoute("taille_irreelle", None, msg, scene=j)
        if not sc.get("sans_habillage") and sc.get("mention") is not None and "reconstitution" not in _plat(sc.get("mention")):
            ajoute("reconstitution_non_signalee", (sc.get("phrases") or [None])[0], "scène 3D sans la mention « Reconstitution »", scene=j)
    from . import grammalecte_fr as GR
    gc = GR.correcteur()
    for i, p in enumerate(ph):
        for extrait, msg, sugg in (GR.remarques(p, gc) if gc else [])[:2]:
            ajoute("grammalecte", i, f"écran {i + 1} : « {extrait} » — {msg}" + (f" (« {sugg} » ?)" if sugg else ""))
        tp = territoire_possede(p)
        if tp:
            ajoute("territoire_dispute", i, f"écran {i + 1} : « {tp[0]} » est un territoire disputé ({tp[1]}) : "
                                            f"dire « contrôlé par… » ou « revendiqué par… »")
    return out


def commentaires(texte):
    """Vrai si un texte d'article contient la section des commentaires des lecteurs."""
    from .sources import DEBUT_COMMENTAIRES
    return any(DEBUT_COMMENTAIRES.search(l) for l in str(texte or "").split("\n"))


# ---------------------------------------------------------------------------------------------- réparations sûres
STRUCTURE = {"type", "forme", "phrases", "phrase", "chapitre", "couleur", "cote", "a", "debut", "fin", "emoji", "camp",
             "transition", "implicite", "sans_voile"}


def est_vide(sc):
    """Animation ou planche qui n'écrit rien : aucun texte, nom, chiffre ni point (seulement sa forme et son pictogramme)."""
    def texte(v):
        if isinstance(v, str):
            return bool(v.strip())
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return True
        if isinstance(v, dict):
            return any(texte(x) for c, x in v.items() if c not in ("emoji", "couleur"))
        if isinstance(v, list):
            return any(texte(x) for x in v)
        return False
    return not any(texte(v) for c, v in sc.items() if c not in STRUCTURE)


def nettoyer(script, articles=None, journal=print):
    """Répare tout ce qui peut l'être sans rien inventer. Renvoie (nombre de corrections, phrases dont le TEXTE a changé)."""
    ph = _phrases(script)
    tout = " ".join(ph)
    art = _texte_articles(articles)
    faits, textes = [], set()
    anim = script.get("animation") if isinstance(script.get("animation"), dict) else None
    scenes = _scenes(script)
    grave = est_grave(script)
    from .affichage import couper_au_mot
    # ---- sources : commentaires des lecteurs retirés
    from .sources import sans_commentaires
    for a in articles or []:
        if isinstance(a, dict) and commentaires(a.get("texte")):
            a["texte"] = "\n".join(sans_commentaires(str(a["texte"]).split("\n")))
            faits.append(f"commentaires de lecteurs retirés ({a.get('media') or '?'})")
    # ---- texte : faux amis, raisons inventées
    if art.strip():
        for i, p in enumerate(script.get("phrases") or []):
            e = p.get("ecrit") or ""
            u = e
            for faux, bon in faux_amis(u, art):
                u = re.sub(re.escape(faux), bon if faux[:1].islower() else bon[:1].upper() + bon[1:], u, count=1)
            mo = motif_invente(u, art) if 0 < i < len(ph) - 1 else None
            if mo:
                u = sans_motif(u, mo)
            if u != e:
                faits.append(f"écran {i + 1} : « {e[:50]} » → « {u[:50]} »")
                p["ecrit"] = u
                p.pop("voix", None)
                textes.add(i)
        ph = _phrases(script)
        tout = " ".join(ph)
    # ---- hashtags et famille
    if grave and script.get("hashtags"):
        h = [x for x in script["hashtags"] if not hashtag_leger(x)]
        if h != script["hashtags"]:
            faits.append("hashtags légers retirés d'un sujet grave"); script["hashtags"] = h
    from . import familles
    if script.get("famille"):
        f = familles.famille_verifiee(script["famille"], script)
        if f != script["famille"]:
            faits.append(f"famille « {script['famille']} » → « {f} »"); script["famille"] = f
    if anim is None:
        _journal(journal, faits)
        return len(faits), textes
    # ---- habillage
    ld = str(anim.get("lieu_date") or "")
    nouveau = corriger_date(couper_au_mot(ld, 48), tout + " " + art)
    if nouveau != ld:
        faits.append(f"lieu et date « {ld} » → « {nouveau} »"); anim["lieu_date"] = nouveau
    from .osm import lieu_valable
    reel = anim.get("reel") if isinstance(anim.get("reel"), dict) else None
    if reel and reel.get("nom") and not lieu_valable(reel["nom"]):
        faits.append(f"épingle « {reel['nom']} » retirée (ce n'est pas un lieu)"); anim.pop("reel", None)
        for sc in scenes:
            for pt in sc.get("points") or []:
                if isinstance(pt, dict) and pt.get("nom") == reel["nom"]:
                    pt["nom"] = (anim.get("lieu") or {}).get("nom") if isinstance(anim.get("lieu"), dict) else ""
            sc.pop("reel", None)
    for sc in scenes:
        if sc.get("type") == "question" and isinstance(sc.get("texte"), str) and re.match(r"\s*et toi\b", sc["texte"], re.I) \
                and not (sc.get("titre") and not re.match(r"\s*et toi", sc["titre"], re.I)):
            q = re.sub(r"^\s*et toi\s*[,?!:…-]*\s*", "", sc["texte"], flags=re.I)
            if q:
                sc["texte"] = q[:1].upper() + q[1:]; faits.append("« Et toi » écrit une seule fois sur la carte finale")
        if len(str(sc.get("mention") or "")) > MENTION_MAX:
            morceaux = [m.strip() for m in sc["mention"].split("·")]
            while len(" · ".join(morceaux)) > MENTION_MAX and len(morceaux) > 1:
                # les crédits (licences) restent ; les précisions de forme partent d'abord
                k = next((i for i, m in enumerate(morceaux) if re.search(r"plan simplifi|approximati|illustration", m, re.I)), None)
                morceaux.pop(k if k is not None else 0)
            sc["mention"] = " · ".join(morceaux); faits.append("mention du bas raccourcie à une ligne")
    # ---- 3D : noms complets, personnes absentes, paralysé (les règles physiques le font aussi : ici pour toute réalisation)
    from . import physique as P
    k_par = P.phrase_paralysie(ph)
    for sc in scenes:
        if sc.get("type") != "3d":
            continue
        for r in sc.get("reperes") or []:
            if isinstance(r, dict) and r.get("texte"):
                n = nom_complet(r["texte"], tout)
                if n != r["texte"]:
                    faits.append(f"repère « {r['texte']} » → « {n} »"); r["texte"] = n
        for o in sc.get("objets") or []:
            if isinstance(o, dict) and isinstance(o.get("role"), str) and o["role"]:
                n = nom_complet(o["role"], tout)
                if n != o["role"]:
                    o["role"] = n
        objets = [o for o in sc.get("objets") or [] if isinstance(o, dict)]
        actions = [a for a in sc.get("actions") or [] if isinstance(a, dict)]
        if sc.get("decor") not in ("interieur", "tribunal"):
            for o in list(objets):
                acts = {a.get("faire") for a in actions if a.get("objet") == o.get("id")}
                if o.get("type") in P.HUMAINS and P.absent_du_lieu(o) and acts <= {"parler", "apparaitre", "avancer"}:
                    objets.remove(o)
                    actions = [a for a in actions if a.get("objet") != o.get("id") and a.get("cible") != o.get("id")]
                    sc["reperes"] = [r for r in sc.get("reperes") or [] if not (isinstance(r, dict) and r.get("objet") == o.get("id"))]
                    faits.append(f"« {o.get('role') or o.get('id')} » retiré de la scène (il n'était pas sur le lieu)")
        if k_par is not None and objets:
            qui = P.personne_paralysee(objets, actions, ph, k_par)
            avant = len(actions)
            actions = [a for a in actions if not (a.get("objet") == qui and a.get("faire") in P.MARCHE
                                                  and (sc.get("accroche") or int(a.get("phrase") or 0) >= k_par))]
            if len(actions) < avant:
                faits.append(f"« {qui} » est paralysé : il ne marche plus")
        sc["objets"], sc["actions"] = objets, actions
    # ---- motion design
    motions = [sc for sc in scenes if sc.get("type") == "motion"]
    emojis_pris = []
    for sc in motions + _planches(script):
        k = (sc.get("phrases") or [0])[0]
        src = _sc_phrase_txt(sc, ph) or tout
        for cle in AFFICHES_MOTION:
            v = sc.get(cle)
            if isinstance(v, str) and v:
                u = reparer_tronque(v, src + " " + tout, 28 if cle == "titre" else 40)
                if cle == "titre":
                    u = couper_au_mot(u, 28)
                if u != v:
                    faits.append(f"« {v} » → « {u} »"); sc[cle] = u
        if sc.get("titre") and titre_decousu(sc["titre"], src):
            g = groupe_contigu(src)
            faits.append(f"titre « {sc['titre']} » → « {g} »"); sc["titre"] = g
        # chiffre jamais dit dans sa phrase : l'info qui le porte est retirée (jamais remplacée par un autre chiffre)
        if sc.get("type") == "motion" and isinstance(sc.get("infos"), list):
            from .motion import _nombres, _nombres_dits
            dits = _nombres_dits(src)
            garde_i = [i for i in sc["infos"] if not (isinstance(i, dict) and i.get("valeur")
                                                      and (_nombres(i["valeur"]) - dits)
                                                      and not re.search(r"\b(?:19|20)\d\d\b", str(i["valeur"])))]
            if len(garde_i) != len(sc["infos"]):
                faits.append(f"chiffre jamais dit retiré (phrase {k + 1})"); sc["infos"] = garde_i
        e = sc.get("emoji")
        if e and (e in GENERIQUES or (grave and e in JOYEUX) or emojis_pris.count(e) >= 2):
            nv = (_emoji_grave(src) if grave and e in JOYEUX else "") or _picto_de(src, emojis_pris if emojis_pris.count(_picto_de(src)) >= 2 else ())
            if nv in JOYEUX and grave:
                nv = ""
            faits.append(f"pictogramme {e} → {nv or 'aucun'}"); sc["emoji"] = nv; e = nv
        if e:
            emojis_pris.append(e)
    # deux animations sur la même phrase : la 2e part ; deux qui se suivent : de part et d'autre de l'écran
    garde, cote = [], "droite"
    for sc in scenes:
        if sc.get("type") != "motion":
            garde.append(sc); continue
        prec = next((g for g in reversed(garde) if g.get("type") == "motion"), None)
        if est_vide(sc):
            faits.append("animation vide retirée"); continue
        if prec and set(prec.get("phrases") or []) & set(sc.get("phrases") or []):
            faits.append(f"2e animation sur la phrase {(sc.get('phrases') or [0])[0] + 1} retirée"); continue
        if prec and any(abs(x - y) == 1 for x in prec.get("phrases") or [] for y in sc.get("phrases") or []):
            if (prec.get("cote") or "droite") == (sc.get("cote") or "droite"):
                sc["cote"] = "gauche" if (prec.get("cote") or "droite") == "droite" else "droite"
                faits.append(f"animation de la phrase {(sc.get('phrases') or [0])[0] + 1} posée de l'autre côté")
        garde.append(sc)
    if len(garde) != len(scenes):
        anim["scenes"] = garde
    for sc in anim.get("scenes") or []:
        etq, vus_ = [], set()
        for e in sc.get("etiquettes") or []:
            cle = _plat(e if isinstance(e, str) else (e or {}).get("texte", ""))
            if cle and cle in vus_:
                faits.append("étiquette en double retirée"); continue
            vus_.add(cle); etq.append(e)
        if sc.get("etiquettes"):
            sc["etiquettes"] = etq
    _journal(journal, faits)
    return len(faits), textes


def _journal(journal, faits):
    for f in faits[:12]:
        journal(f"  ✅ liste de contrôle : {f}")
    if len(faits) > 12:
        journal(f"  ✅ liste de contrôle : … et {len(faits) - 12} autre(s) correction(s)")
