"""Règles du TEXTE des vidéos des niches (12/12, vidéo des Mongols : racontée dans le désordre — 1272, 1260, 1162… puis 1368
et de nouveau 1227 —, 1re phrase sans verbe, « Wikipédia rappelle que… », la mort de Gengis Khan dite deux fois ; note
100/100 parce qu'aucune règle ne regardait l'ordre de l'histoire).

`problemes(script, articles, format_)` SIGNALE (code, phrase, texte, grave) ; les fautes sont données à la grande IA qui
réécrit le texte ENTIER (recit.py). `remettre_dans_l_ordre` est le dernier recours SANS IA (tri stable par année).
Chaque règle est aussi dans liste_controle (contrôle avant publication) et dans le test `tests/test_recit.py`.
"""
import re
import unicodedata

DETERMINANTS = {"le", "la", "les", "l", "un", "une", "du", "des", "de", "d", "son", "sa", "ses", "au", "aux", "ce", "cet",
                "cette", "ces", "leur", "leurs", "mon", "ma", "mes", "ton", "ta", "tes", "notre", "votre", "quel", "quelle"}
PRONOMS_SUJETS = {"je", "tu", "il", "elle", "on", "nous", "vous", "ils", "elles", "qui", "ce", "c", "cela", "ça", "se", "s", "y", "en"}
# (12/12) une phrase qui parle des SOURCES au lieu de raconter
META = re.compile(r"\b(wikip[ée]dia|selon (les|ces) (articles?|sources?|pages?)|les (articles|sources) (disent|indiquent|"
                  r"rappellent|précisent)|d'après (les|ces) (articles?|sources?)|comme le (rappelle|précise|dit) (l'article|la page))\b", re.I)
EVENEMENTS = {
    "naissance": r"\b(na[iî]t|naquit|est n[ée]e?|naissance)\b",
    "mort": r"\b(meurt|mourut|mort|morte|d[ée]c[èe]de|d[ée]c[èe]s|p[ée]rit|tu[ée]e?\b)",
    "fondation": r"\b(fonde|fond[ée]e?|fondation|cr[ée]e la dynastie)\b",
    "sacre": r"\b(proclam\w*|couronn\w*|sacr[ée]e?\b|devient (empereur|roi|khan|reine))",
    "chute": r"\b(s'effondre|effondrement|chute|dispara[iî]t|prend fin|tombe aux mains)\b",
}
ANNEE_TEXTE = re.compile(r"\b(\d{3,4})\b")
FIN_ACCROCHE = 10


def _plat(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if not unicodedata.combining(c))


def mots(t):
    return re.findall(r"[A-Za-zÀ-ÿ]+", str(t or "").replace("’", "'"))


# (26/12, Lune) « déréglerait », « commencerait » : au conditionnel, bien des verbes manquent dans Lexique ; aucun nom ne finit ainsi
CONDITIONNEL = re.compile(r"(?:er|ir|dr|tr|vr|ur|pr|oir)(?:ait|aient)$")
PAS_CONDITIONNEL = re.compile(r"(?:trait|souverait)s?$")


def au_conditionnel(mot):
    m = str(mot or "").lower()
    return len(m) >= 6 and bool(CONDITIONNEL.search(m)) and not PAS_CONDITIONNEL.search(m)


def a_un_verbe(phrase):
    """Vrai si la phrase a un verbe CONJUGUÉ (Lexique) ; une forme qui est aussi un nom (« règne », « attaque ») ne compte
    pas quand un déterminant la précède (« sous le règne de… »). Sans dictionnaire : on ne juge pas (vrai)."""
    from .phonetique import verbes
    V = verbes()
    if not V:
        return True
    ms = [m.lower() for m in mots(phrase)]
    if any(au_conditionnel(m) for m in ms):
        return True
    for i, m in enumerate(ms):
        if m in V and (len(m) >= 2 or m == "a"):     # (12/12, r3) « a bâti » : « a » seul est un verbe
            avant = ms[i - 1] if i else ""
            if avant in DETERMINANTS and avant not in PRONOMS_SUJETS and m not in ("est", "a", "sont", "ont"):
                # « le / la / les / l' » sont aussi des pronoms (« le proclame », « les attaquent ») : seul un mot qui est
                # AUSSI un nom (« le règne ») est pris pour un nom
                from .phonetique import genre
                if avant in ("le", "la", "les", "l") and not genre(m):
                    return True
                continue                                # « le règne », « une attaque » : un nom
            return True
    # (16/12, vidéo de Rome : « Mais les légionnaires citoyens se ressaisissent… » jugée « sans verbe » puis bloquée : Lexique
    # n'a pas toutes les formes conjuguées) une forme inconnue de Lexique compte comme verbe si elle suit un pronom
    # (« se », « ils », « s' ») ou si une forme voisine du même verbe y est (« ressaisissent » ← « ressaisit »)
    for i, m in enumerate(ms):
        if m in V or len(m) < 4:
            continue
        avant = ms[i - 1] if i else ""
        if avant in PRONOMS_VERBE and re.search(r"(ent|e|es|it|is|ait|aient|ons|ez|a|as|ont|ut|urent|irent|èrent|erent)$", m):
            return True
        if any(f in V for f in formes_voisines(m)):
            return True
    return False


# pronoms toujours suivis d'un verbe conjugué (« se ressaisissent », « ils fondent », « s'emparent »)
PRONOMS_VERBE = {"se", "s", "ils", "elles", "il", "elle", "on", "nous", "vous", "je", "j", "tu", "me", "m", "te", "t", "lui", "leur", "y", "en"}


def formes_voisines(m):
    """Autres formes conjuguées probables du même verbe (« ressaisissent » → « ressaisit », « ressaisissait »)."""
    out = []
    for fin, autres in (("issent", ("it", "issait", "ira", "is")), ("issaient", ("it", "issent")), ("aient", ("ait", "ent")),
                        ("èrent", ("a", "ait")), ("erent", ("a", "ait")), ("irent", ("it", "issait")), ("urent", ("ut", "ait")),
                        ("ent", ("e", "ait", "a")), ("ait", ("e", "ent")), ("ons", ("ent", "e")), ("ez", ("ent", "e"))):
        if m.endswith(fin) and len(m) - len(fin) >= 3:
            out += [m[:-len(fin)] + a for a in autres]
            break
    return out


# mots qui commencent une phrase SANS déterminant (prépositions, locutions, mois…) même si Lexique les connaît aussi comme noms
SANS_ARTICLE = {"pendant", "durant", "face", "grace", "seul", "seule", "seuls", "seules", "rien", "personne", "ensemble", "faute",
                "suite", "lors", "cause", "chaque", "tout", "toute", "tous", "toutes", "aucun", "aucune", "plusieurs", "certains",
                "certaines", "quelques", "jamais", "ici", "voici", "voila", "bref", "resultat", "bilan", "cap", "direction", "place",
                "janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre", "novembre",
                "decembre", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche", "dieu", "midi", "minuit",
                "avant", "apres", "sous", "contre", "malgre", "depuis", "vers", "hier", "demain", "aujourd", "soudain", "puis",
                "enfin", "alors", "ainsi", "pourtant", "cependant", "dix", "cent", "mille", "million", "millions",
                # (22/12, fausses alertes trouvées par le test des accroches : « Quatre empires… », « Sur cet empire… »,
                # « Napoléon entre… » — le napoléon est aussi une pièce de monnaie)
                "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "onze", "douze", "quinze", "vingt", "trente",
                "quarante", "cinquante", "soixante", "sur", "sans", "avec", "par", "pour", "dans", "chez", "entre", "derriere",
                "devant", "dessous", "selon", "moins", "plus", "peu", "beaucoup", "autant", "tant", "partout", "napoleon",
                "cesar", "auguste", "louis", "charles", "guillaume", "alexandre", "venus", "mercure", "jupiter"}


def article_manquant(phrase):
    """(13/12, Mongols : « Berger de la steppe a bâti l'empire le plus vaste. ») Une phrase qui commence par un NOM COMMUN
    sans déterminant → l'article à ajouter (« Un », « Une », « Des »), sinon « ». Jamais pour un nom propre (mot suivi d'une
    majuscule, mot absent de Lexique), un mois, une préposition, ni une phrase sans verbe (un titre)."""
    from .phonetique import GENRES, charger, genre
    charger()
    if not GENRES:
        return ""
    m = re.match(r"\s*([A-ZÀ-Ý][a-zà-ÿ]+)(\s+)([^\s]+)", str(phrase or ""))
    if not m:
        return ""
    mot, suivant = m.group(1), m.group(3)
    bas = mot.lower()
    if re.match(r"[^,]+,\s*(il|elle|ils|elles|on)\b", str(phrase), re.I):
        return ""                                   # apposition correcte : « Enfant banni, il devient… »
    if bas in DETERMINANTS or bas in PRONOMS_SUJETS or _plat(bas) in SANS_ARTICLE or suivant[:1].isupper() or not re.match(r"[a-zà-ÿ]", suivant):
        return ""
    g = genre(bas)
    nature = _nature(bas)
    if nature != "NOM" or not a_un_verbe(phrase):
        return ""
    pluriel = bas.endswith(("s", "x")) and bas[:-1] in GENRES and bas not in ("fils", "pays", "corps", "temps")
    if pluriel:
        return "Des"
    return "Une" if g == "f" else "Un"


_NATURES = {}


def _nature(mot):
    """Nature grammaticale du mot dans Lexique (NOM, VER, ADJ…), « » si inconnu."""
    if not _NATURES:
        import os
        from .phonetique import CACHE
        try:
            with open(os.path.join(CACHE, "lexique383_genres.tsv"), encoding="utf-8") as f:
                for l in f:
                    c = l.rstrip("\n").split("\t")
                    if len(c) >= 3:
                        _NATURES[c[0]] = c[2]
        except OSError:
            _NATURES[""] = ""
    return _NATURES.get(mot) or ""


def article_oublie(phrase):
    """(27/12, Magellan : « Le 20 septembre 1519, flotte quitte Sanlúcar ») nom commun sans article juste après la date → la phrase
    réparée, sinon « ». Prudent : seulement un nom suivi d'un verbe, jamais « En 1520, personne ne… » ni une apposition."""
    from .phonetique import charger, genre
    charger()
    m = re.match(r"((?:En|Le|Vers|Fin|Début|Dès|Au|À|Après|Pendant|Depuis)\b[^,]{2,45},\s+)([a-zà-ÿ]{4,})\s+([a-zà-ÿ]+)\b(.*)$", str(phrase or ""))
    if not m:
        return ""
    debut, mot, suivant, reste = m.groups()
    if mot in DETERMINANTS or mot in PRONOMS_SUJETS or _plat(mot) in SANS_ARTICLE | {"personne", "rien", "place", "seul", "seuls", "seule", "seules"} \
            or _nature(mot) != "NOM" or suivant in ("et", "ou", "de", "du", "des", "en", "à") or re.search(r",\s*(il|elle|ils|elles|on)\b", reste):
        return ""
    if not a_un_verbe(f"Le {mot} {suivant}."):
        return ""
    pluriel = mot.endswith(("s", "x")) and mot not in ("fils", "pays", "corps", "temps")
    art = "les " if pluriel else "l'" if _plat(mot)[0] in "aeiouy" else "la " if genre(mot) == "f" else "le "
    return f"{debut}{art}{mot} {suivant}{reste}"


def ajouter_articles_oublies(script, journal=print):
    from . import nombres
    n = 0
    for p in (script.get("phrases") or [])[:-1]:
        nouveau = article_oublie(p.get("ecrit"))
        if nouveau:
            journal(f"  📏 article oublié : « {p['ecrit'][:60]} » → « {nouveau[:60]} »")
            p.update(ecrit=nouveau, voix=nombres.dire_les_nombres(nouveau))
            n += 1
    return n


def ajouter_article(script, journal=print):
    """Ajoute l'article oublié au début de l'accroche (« Berger de la steppe… » → « Un berger de la steppe… »)."""
    from . import nombres
    ph = script.get("phrases") or []
    if not ph:
        return 0
    e = str(ph[0].get("ecrit") or "")
    art = article_manquant(e)
    if not art:
        return 0
    nouveau = f"{art} {e[:1].lower()}{e[1:].lstrip()}"
    ph[0].update(ecrit=nouveau, voix=nombres.dire_les_nombres(nouveau))
    journal(f"  📏 accroche sans article : « {e[:40]}… » → « {nouveau[:44]}… »")
    return 1


def collee(phrase):
    """Deux phrases collées sans point (« En 1272 Sous le règne… », « …de gros dégât La maire… »)."""
    return bool(re.search(r"[a-zà-ÿ0-9,]\s+(Sous|Le|La|Les|Dans|Après|Avant|Pendant|Puis|Mais|Alors|Ensuite|Son|Sa|Ses|"
                          r"Cette|Ce|Il|Elle|Ils|Elles|En)\s", str(phrase or "")))


def annee(p):
    from .recit import annee_de
    return annee_de(p)


def personnes(t):
    """(12/12, Mongols r3) les PERSONNES citées en entier (« Gengis Khan », « Kubilai Khan ») : avant, chaque mot comptait
    seul et « la mort de Kubilai Khan » passait pour une 2e mort de Gengis Khan (« Khan »), phrase juste retirée."""
    out = set()
    for m in re.finditer(r"[A-ZÀ-Ý][\w'’-]*(?:\s+(?:de |d'|du |von |van |al-|ibn |ben )?[A-ZÀ-Ý][\w'’-]*)*", str(t or "")):
        nom = _plat(m.group(0))
        if len(nom) >= 4 and nom not in {"selon", "apres", "avant", "pendant", "ensuite", "alors", "mais", "cette", "dans",
                                         "en", "le", "la", "les", "un", "une", "son", "sa", "ses", "par", "vers", "sous"}:
            out.add(nom)
    return out


def accroche_nominale(e):
    """(19/12, Rome refaite bloquée à 15/100 : « Du simple village au maître absolu de la Méditerranée. ») une ACCROCHE sans
    verbe est une vraie formule quand elle oppose deux états (« Du … au … », « De … à … ») ou finit par « ! » / « ? » ;
    jamais un bout de phrase (moins de 5 mots, ou qui finit sur un mot qui annonce une suite)."""
    e = str(e or "").strip()
    if len(e.split()) < 5 or re.search(r"\b(de|du|des|à|au|aux|le|la|les|et|ou|un|une)[.!?]?$", e, re.I):
        return False
    return bool(re.match(r"(?i)(du|de la|de l['’]|des|de)\s.+\s(au|à la|à l['’]|aux|à)\s", e) or e.endswith(("!", "?")))


def evenement(phrase):
    t = str(phrase or "").lower()
    return {k for k, r in EVENEMENTS.items() if re.search(r, t)}


# fautes graves pour la RÉÉCRITURE du récit seulement (signalées à l'auteur, jamais bloquantes pour la vidéo)
POUR_LA_REECRITURE = {"texte_long", "trou_majeur", "fourchette_reduite", "trop_de_reperes", "etat_avant_date", "mesure_fausse"}
# (19/12, Yellowstone : « Une seconde plus tard… Au bout d'une heure… Après un jour… Dans une semaine… » — 10 repères de temps
# inventés pour une chronologie que les sources ne donnent pas) un « Et si » a 6 repères de temps au plus
REPERES_TEMPS = re.compile(r"\b(une seconde|une minute|une heure|un jour|une semaine|un mois|un an|une d[ée]cennie|un si[èe]cle|"
                           r"(?:\d+|deux|trois|quatre|cinq|six|dix|cent|mille) (?:secondes|minutes|heures|jours|semaines|mois|ans|"
                           r"si[èe]cles|ann[ée]es))\b(?:\s+plus tard)?", re.I)

REPERES_GARDES = 4           # (20/12, porte « Et si ») repères de temps gardés au plus quand les sources n'en donnent pas
DEBUT_REPERE = re.compile(r"^\s*(?:(?:et|puis|mais|alors)\s+)?(?:(?:au bout|apr[èe]s|dans|en|pendant|d'ici)\s+(?:d'|de\s+)?)?"
                          r"(?:quelques|une|un|les|des|\d+|deux|trois|quatre|cinq|six|dix|cent|mille)?\s*"
                          r"(?:secondes?|minutes?|heures?|jours?|semaines?|mois|ans|ann[ée]es?|d[ée]cennies?|si[èe]cles?)"
                          r"(?:\s+(?:plus tard|apr[èe]s|suivant(?:e)?s?|qui suivent))?\s*,\s*", re.I)


def alleger_reperes(script, articles=(), journal=print, garde=REPERES_GARDES):
    """(20/12, Yellowstone refaite : « Une seconde plus tard… Au bout d'une heure… Dans une semaine… » — une chronologie
    minute par minute INVENTÉE, les sources n'en donnent aucune) : au-delà de `garde` phrases qui commencent par un repère
    de temps absent des sources, le repère est retiré du début de la phrase (le fait reste). Renvoie le nombre retiré."""
    if script.get("format") != "et_si":
        return 0
    ph = script.get("phrases") or []
    corpus = " ".join(str(a.get("texte") or "") for a in articles or []).lower()
    vus, n = 0, 0
    for p in ph[1:-1]:
        e = str(p.get("ecrit") or "")
        m = DEBUT_REPERE.match(e)
        if not m:
            continue
        rep = m.group(0).strip(" ,").lower()
        coeur = REPERES_TEMPS.search(rep)
        if coeur and coeur.group(0).lower() in corpus:
            continue                                   # repère donné par les sources : gardé
        vus += 1
        if vus <= garde:
            continue
        reste = e[m.end():].strip()
        if len(reste.split()) < 4:
            continue
        nouveau = reste[0].upper() + reste[1:]
        from . import nombres
        p["ecrit"] = nouveau
        p["voix"] = nombres.dire_les_nombres(nouveau)
        p.pop("_sig", None)
        n += 1
    if n:
        journal(f"  ⏱️ « Et si » : {n} repère(s) de temps inventé(s) retiré(s) du début des phrases ({garde} gardés au plus)")
    return n


_MOTS_NB = {"un": 1, "une": 1, "one": 1, "deux": 2, "two": 2, "trois": 3, "three": 3, "quatre": 4, "four": 4, "cinq": 5,
            "five": 5, "six": 6, "sept": 7, "seven": 7, "huit": 8, "eight": 8, "neuf": 9, "nine": 9, "dix": 10, "ten": 10}


def fourchettes(phrase, articles):
    """(16/12, vidéo de Rome : « un empire comptant 2 millions d'esclaves » alors que la source dit « one to two millions
    slaves » en Italie) : un chiffre du texte qui n'est que le HAUT d'une fourchette des sources → message pour la réécriture."""
    out = []
    bas = " ".join(str(a.get("texte") or "") for a in articles or []).lower()
    if not bas:
        return out
    for m in re.finditer(r"\b(\d{1,3}(?:[,.]\d+)?)\s*(millions?|milliards?|%)", str(phrase or "")):
        n = m.group(1).replace(",", ".")
        try:
            v = float(n)
        except ValueError:
            continue
        mots = [w for w, x in _MOTS_NB.items() if x == v]
        haut = "|".join([re.escape(m.group(1)), re.escape(n)] + mots)
        bas_ = "|".join([r"\d{1,3}(?:[,.]\d+)?"] + list(_MOTS_NB))
        unite = {"%": r"%|pour ?cent|percent"}.get(m.group(2), r"millions?|milliards?|billions?")
        f = re.search(rf"\b({bas_})\s*(?:à|a|to|-|–|ou|or|et)\s*(?:{haut})\s*(?:{unite})", bas)
        if f:
            x = f.group(1)
            lo = _MOTS_NB.get(x)
            if lo is None:
                try:
                    lo = float(x.replace(",", "."))
                except ValueError:
                    continue
            if lo < v:
                out.append(f"« {m.group(0)} » : les sources donnent une fourchette (« {f.group(0)} ») : dis « entre "
                           f"{int(lo) if lo == int(lo) else lo} et {m.group(0)} » et garde le lieu et l'époque exacts de la source")
    return out


ETATS = r"(colonie|capitale|republique|empire|royaume|province|duche|comte|forteresse|protectorat)"
DEVIENT = re.compile(r"\b(?:transform\w+|devien\w+|devenu\w*|fond\w+|proclam\w+|erig\w+|cre\w+|fai(?:t|sant) de|nomm\w+|instaur\w+)\b.{0,60}?\b" + ETATS + r"\b")


def etats_en_avance(ph):
    """(25/12, Pompéi 4 : « tout commence avec une colonie romaine », puis 425 av. J.-C., puis « en 80 av. J.-C., Sylla transforme
    Pompéi en colonie ») [(phrase sans date, phrase datée où cet état commence, état)] : seulement si une phrase datée plus
    ancienne les sépare, donc si l'ordre du récit est sûrement faux. L'accroche n'est pas concernée."""
    out = []
    for j in range(3, len(ph) - 1):
        m, a = DEVIENT.search(_plat(ph[j].get("ecrit"))), annee(ph[j])
        if not m or a is None:
            continue
        for i in range(1, j - 1):
            t = _plat(ph[i].get("ecrit"))
            if annee(ph[i]) is None and re.search(rf"\b(?:une?|la|cette) {m.group(1)}\b", t) and not DEVIENT.search(t) \
                    and any((annee(ph[k]) if annee(ph[k]) is not None else a) < a for k in range(i + 1, j)):
                out.append((i, j, m.group(1)))
    return out


def problemes(script, articles=(), format_="histoire"):
    """Fautes du texte, phrase par phrase : {phrase, code, texte, grave}."""
    from . import mesures
    from .recit import exemple_recopie
    ph = script.get("phrases") or []
    n = len(ph)
    out = []

    def faute(i, code, texte, grave=True):
        out.append(dict(phrase=i, code=code, texte=texte, grave=grave))

    for i, p in enumerate(ph):
        e = str(p.get("ecrit") or "")
        if i < n - 1 and not a_un_verbe(e) and not (i == 0 and accroche_nominale(e)):
            faute(i, "sans_verbe", "phrase sans verbe conjugué : réécris-la en vraie phrase (sujet + verbe)")
        copie = exemple_recopie(e, script.get("titre"))
        if copie:                                   # une question passe-partout n'est pas fausse : jamais bloquante
            faute(i, "exemple_recopie", f"« {copie} » est un EXEMPLE de la consigne, pas un fait de ce sujet : écris une phrase propre au sujet",
                  grave=i < n - 1 and "coup suivant" not in e)
        if collee(e):
            faute(i, "phrase_collee", "deux phrases collées sans point (majuscule au milieu)")
        if META.search(e):
            faute(i, "parle_des_sources", "la phrase parle des sources (Wikipédia, articles) au lieu de raconter")
        if len(e.split()) > 26:
            faute(i, "trop_longue", f"phrase trop longue ({len(e.split())} mots, 20 au plus)", grave=False)
        if "(" in e:
            faute(i, "parentheses", "parenthèses : la voix ne sait pas les dire", grave=False)
        if re.search(r"(?:^|\b(?:en|dès|vers|depuis|l'an)\s+|,\s)[-−–]\d{1,4}\b(?!\s*(?:°|%|km))", e, re.I):
            faute(i, "annee_negative", "année écrite avec un signe moins (« -390 ») : écris « 390 av. J.-C. »")
    if format_ == "et_si" and n >= 3:
        nb = sum(1 for p in ph[1:-1] if REPERES_TEMPS.search(str(p.get("ecrit") or "")))
        if nb > REPERES_GARDES:
            faute(1, "trop_de_reperes", f"{nb} repères de temps (une seconde, une heure, un jour…) : {REPERES_GARDES} au plus, et seulement "
                  "ceux que les sources donnent ; regroupe les étapes (« dans les jours qui suivent », « des années plus tard »)")
    suivi = bool((script.get("_dossier") or {}).get("plan")) if isinstance(script.get("_dossier"), dict) else False
    if format_ == "histoire" and n >= 3:
        if ANNEE_TEXTE.search(str(ph[0].get("ecrit") or "")) and any(
                100 <= int(x) <= 2030 for x in ANNEE_TEXTE.findall(str(ph[0].get("ecrit") or ""))):
            faute(0, "accroche_datee", "l'accroche contient une date : elle doit donner le fait le plus fou SANS date")
        if article_manquant(ph[0].get("ecrit")):
            faute(0, "accroche_sans_article", "l'accroche commence par un nom sans article (« Berger de… » → « Un berger de… »)")
        if len(str(ph[0].get("ecrit") or "").split()) > FIN_ACCROCHE + 2:
            faute(0, "accroche_longue", f"accroche de {len(str(ph[0].get('ecrit')).split())} mots (10 au plus)")
        plus_tard = None
        # (01/01, Reconquista : 7 fausses fautes à cause d'« au XVe siècle ») l'ordre d'un plan est déjà vérifié, date par date
        for i in range(1, n - 1):
            a = annee(ph[i])
            if a is None or suivi and ph[i].get("fait"):
                continue
            if plus_tard is not None and a < plus_tard[0] - 1:
                faute(i, "annee_recule", f"raconté en {a} APRÈS une phrase de {plus_tard[0]} (phrase {plus_tard[1]}) : "
                                         "l'histoire doit avancer dans le temps")
            if plus_tard is None or a > plus_tard[0]:
                plus_tard = (a, i)
        for i, j, etat in etats_en_avance(ph):
            faute(i, "etat_avant_date", f"« {etat} » est déjà là phrase {i}, mais ne le devient que phrase {j} ({annee(ph[j])}), après des "
                                        "faits plus anciens : décris la situation d'AVANT, ou commence plus tard")
    # le même événement (mort, naissance, fondation, sacre, chute) de la même personne raconté deux fois
    vus = {}
    for i, p in enumerate(ph[:-1]):
        a = annee(p)
        # (01/01, Mongols) « Après la mort de Möngke, Hulagu se retire » : un repère, pas une 2e mort ; l'Empire timouride n'est pas l'Empire moghol
        dit = str(p.get("ecrit") or "") if not suivi else re.sub(r"\b(?:après|avant|depuis|à|dès) (?:la |sa |le |son )(?:mort|naissance|fondation|sacre|couronnement|chute|décès)\b", " ", str(p.get("ecrit") or ""), flags=re.I)
        for ev in evenement(dit):
            for nom in personnes(p.get("ecrit")) - ({"empire", "royaume", "republique", "dynastie", "etat"} if suivi else set()) | ({f"an {a}"} if a is not None and not suivi and ev in ("mort", "naissance") else set()):
                if (ev, nom) in vus and vus[(ev, nom)] != i:
                    faute(i, "evenement_double", f"« {ev} » de {nom.title()} déjà raconté(e) phrase {vus[(ev, nom)]}")
                    break
                vus.setdefault((ev, nom), i)
    if format_ == "histoire":                                # (15/12, E) grand saut dans le temps sans rien en dire
        from . import squelette as SQ
        sq = script.get("_squelette") or (SQ.batailles(articles) + SQ.depuis_sources(articles) if articles else [])
        for i, a, b, sautes in SQ.trous(script, sq):
            # (16/12, Rome : 264 → 32 av. J.-C. sans les guerres puniques ni César) un événement MAJEUR sauté = faute grave
            # pour la réécriture du récit (jamais bloquante pour la publication : elle n'est pas dans regles.RECIT_CODES)
            majeur = any(x.get("majeur") for x in sautes)
            faute(i, "trou_majeur" if majeur else "trou_chronologique",
                  f"saut de {SQ.ecrire_annee(a)} à {SQ.ecrire_annee(b)} sans rien dire de ce qui "
                  "s'est passé entre les deux (" + " ; ".join(f"{SQ.ecrire_annee(x['annee'])} : {x['nom'][:70]}" for x in sautes)
                  + ") : raconte le plus important, ou ajoute une transition", grave=majeur)
    from .controle import DUREE_TEXTE_MAX, duree_estimee
    duree = duree_estimee(ph)
    if n > 8 and duree > DUREE_TEXTE_MAX:                    # (26/12, Terre : 103 s)
        faute(n - 2, "texte_long", f"le texte ENTIER dure environ {duree:.0f} s à voix haute, {DUREE_TEXTE_MAX} s au plus : raccourcis les phrases "
                                   "longues et enlève celles qui répètent une idée")
    for i, p in enumerate(ph[:-1]):                         # (16/12, Rome) « 2 millions d'esclaves » pour « 1 à 2 millions »
        for message in fourchettes(p.get("ecrit"), articles):
            faute(i, "fourchette_reduite", message)
        for faux, vrai, nb in mesures.fautes(p.get("ecrit"), articles):
            faute(i, "mesure_fausse", f"dans les sources, {nb} mesure « {vrai} », pas « {faux} »")
    if articles and format_ in ("histoire", "et_si"):         # (18/12, P9) fiche des faits : chiffre / année introuvable
        from . import fiche as FI
        for lg in FI.construire(script, articles):
            # seuls les chiffres et les années comptent : un nom peut s'écrire autrement (« golfe Persique » / « Persian Gulf »)
            if lg["phrase"] in (n - 1,) or not lg["non_sources"]:
                continue
            quoi = ", ".join(lg["non_sources"])
            faute(lg["phrase"], "fait_non_source", f"introuvable dans les sources : {quoi} (garde seulement ce que les "
                                                   "sources disent, ou écris-le comme elles)", grave=False)
    for f in (script.get("_dates_fausses") or []):           # wikidata.py : date qui contredit Wikidata
        faute(f["phrase"], "date_fausse", f["texte"])
    # une phrase n'a qu'une faute du même code
    vu, propre = set(), []
    for f in out:
        if (f["phrase"], f["code"]) not in vu:
            vu.add((f["phrase"], f["code"])); propre.append(f)
    return propre


def jour_de(texte):
    """« 26 septembre » → 926, « Fin décembre » → 1228, « En avril » → 415 ; None si aucun mois n'est dit."""
    m = re.search(r"(?:\b(\d{1,2})(?:er)?\s+|\b(debut|fin)\s+)?\b(" + "|".join(MOIS_ORDRE) + r")\b", _plat(texte))
    if not m:
        return None
    return 100 * (MOIS_ORDRE.index(m.group(3)) + 1) + (int(m.group(1)) if m.group(1) else {"debut": 3, "fin": 28}.get(m.group(2), 15))


MOIS_ORDRE = "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre".split()


def remettre_dans_l_ordre(script, journal=print):
    """Dernier recours sans IA : les phrases (sauf l'accroche et la question) triées par année, en gardant l'ordre du texte
    à année égale ; une phrase sans année suit la phrase d'avant. Renvoie le nombre de phrases déplacées."""
    ph = script.get("phrases") or []
    n = len(ph)
    if n < 5 or (script.get("_dossier") or {}).get("plan") and any(p.get("sure") for p in ph):
        return 0                                         # (31/12, Reconquista : cases 12 et 13 passées avant la 10) le plan a déjà fixé l'ordre
    blocs, cle, seuls = [], None, []
    for i in range(1, n - 1):
        a = annee(ph[i])
        # (24/12, Pompéi 3 : « Aujourd'hui, le site accueille… » avant « En 1763… ») aujourd'hui = la fin du récit
        if re.match(r"\s*(?:aujourd['’]hui|de nos jours)\b", str(ph[i].get("ecrit") or ""), re.I):
            a = 3000
        # (23/12, Pompéi) une phrase AJOUTÉE après coup part seule : « Mais la cendre s'accumule… » suivait l'éruption, et serait
        # partie au VIe siècle av. J.-C. avec la phrase glissée juste avant elle
        if a is not None and ph[i].get("ajout") and blocs:
            seuls.append([a, i, [ph[i]]])
        elif a is not None or not blocs:
            cle = a if a is not None else (cle if cle is not None else -10 ** 6)
            blocs.append([cle, i, [ph[i]]])
        else:
            blocs[-1][2].append(ph[i])
    blocs = sorted(blocs + seuls, key=lambda b: b[1])
    tri = sorted(blocs, key=lambda b: (b[0], b[1]))
    # (27/12, Magellan : Tenerife « le 26 septembre » raconté après « Fin décembre 1519 ») dans une même année, les phrases qui
    # disent leur mois se rangent entre elles ; celles qui ne le disent pas gardent leur place
    for an in {b[0] for b in tri}:
        places = [k for k, b in enumerate(tri) if b[0] == an and jour_de(b[2][0].get("ecrit"))]
        for k, b in zip(places, sorted((tri[k] for k in places), key=lambda b: (jour_de(b[2][0].get("ecrit")), b[1]))):
            tri[k] = b
    if [p for b in tri for p in b[2]] == ph[1:-1]:
        return 0
    script["phrases"] = [ph[0]] + [p for b in tri for p in b[2]] + [ph[-1]]
    bouges = sum(1 for x, y in zip(tri, blocs) if x[1] != y[1])
    journal(f"  📅 récit remis dans l'ordre des années ({bouges} passage(s) déplacé(s))")
    return bouges


def retirer_meta(script, journal=print):
    """« Wikipédia rappelle que « … » » → la citation seule, ou la phrase sans sa formule."""
    from . import nombres
    n = 0
    for p in script.get("phrases") or []:
        e = str(p.get("ecrit") or "")
        if not META.search(e):
            continue
        m = re.search(r"[«\"]\s*(.+?)\s*[»\"]", e)
        nouveau = m.group(1) if m else re.sub(r"^\s*(" + META.pattern + r")[^,]*,\s*", "", e, flags=re.I)
        nouveau = nouveau[:1].upper() + nouveau[1:]
        if not nouveau.endswith((".", "!", "?")):
            nouveau += "."
        if nouveau != e and len(nouveau.split()) >= 5:
            p.update(ecrit=nouveau, voix=nombres.dire_les_nombres(nouveau)); n += 1
    if n:
        journal(f"  📏 {n} phrase(s) qui parlaient des sources : formule retirée")
    return n

