"""Nombres écrits en lettres, en français (pour que la voix les lise bien) : 378 → « trois cent soixante-dix-huit »."""
import re

UNITES = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix", "onze", "douze", "treize",
          "quatorze", "quinze", "seize"]
DIZAINES = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}


def _moins_de_100(n):
    if n <= 16:
        return UNITES[n]
    if n < 20:
        return "dix-" + UNITES[n - 10]
    d, u = divmod(n, 10)
    if d in (7, 9):                                   # 70-79 = soixante-dix…, 90-99 = quatre-vingt-dix…
        base = "soixante" if d == 7 else "quatre-vingt"
        reste = n - (60 if d == 7 else 80)
        return base + ("-et-" if reste == 11 and d == 7 else "-") + _moins_de_100(reste)
    if d == 8:
        return "quatre-vingts" if u == 0 else "quatre-vingt-" + UNITES[u]
    return DIZAINES[d] + ("" if u == 0 else "-et-un" if u == 1 else "-" + UNITES[u])


def _moins_de_1000(n):
    c, r = divmod(n, 100)
    if c == 0:
        return _moins_de_100(r)
    tete = "cent" if c == 1 else UNITES[c] + " cent" + ("s" if r == 0 else "")
    return tete if r == 0 else tete + " " + _moins_de_100(r)


def en_lettres(n):
    """Entier (jusqu'à 999 999 999 999) en lettres."""
    if n < 0:
        return "moins " + en_lettres(-n)
    if n < 1000:
        return _moins_de_1000(n)
    morceaux = []
    for valeur, nom in ((10**9, "milliard"), (10**6, "million"), (1000, "mille")):
        q, n = divmod(n, valeur)
        if q:
            if nom == "mille":
                morceaux.append("mille" if q == 1 else _moins_de_1000(q).replace("cents", "cent") + " mille")
            else:
                morceaux.append(f"{en_lettres(q)} {nom}{'s' if q > 1 else ''}")
    if n:
        morceaux.append(_moins_de_1000(n))
    return " ".join(morceaux)


def _feminin(mot):
    try:
        from .phonetique import genre
        return genre(mot) == "f"
    except Exception:
        return False


# (12/12, niche « l'Histoire en cartes ») : la voix lisait « Louis XIV », « XIIIe siècle », « 52 av. J.-C. » lettre par
# lettre. Chiffres romains, siècles, ères et intervalles d'années mis en mots AVANT les nombres (les sous-titres gardent
# l'écriture d'origine : seule la voix change).
ROMAINS = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
def romain(s):
    """Valeur d'un chiffre romain bien formé (« XIV » → 14), sinon None."""
    if not s or not re.fullmatch(r"M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", s):
        return None
    n, avant = 0, 0
    for c in reversed(s):
        v = ROMAINS[c]
        n, avant = (n - v, avant) if v < avant else (n + v, v)
    return n or None


def ordinal(n):
    """3 → « troisième », 21 → « vingt-et-unième », 1 → « premier »."""
    if n == 1:
        return "premier"
    mots = en_lettres(n)
    if mots.endswith("s") and (mots.endswith("cents") or mots.endswith("vingts")):
        mots = mots[:-1]                             # deux cents → deux centième
    if mots.endswith("e"):
        mots = mots[:-1]                             # quatre, treize, trente → quatrième, treizième, trentième
    elif mots.endswith("f"):
        mots = mots[:-1] + "v"                       # neuf → neuvième
    elif mots.endswith("q"):
        mots += "u"                                  # cinq → cinquième
    return mots + "ième"


def dates_et_romains(t):
    """Siècles, souverains, ères (av. / apr. J.-C.), années négatives et intervalles d'années, dits avec des mots."""
    ere = r"(?:\s*(av(?:ant|\.)?\s*J\.?-?\s?C\.?|apr(?:ès|\.)?\s*J\.?-?\s?C\.?))"
    def dit_ere(x):
        return "avant Jésus-Christ" if x.lower().startswith("av") else "après Jésus-Christ"
    # ordinaux romains : « XIIIe siècle », « IIIe Reich », « Ier », « Ire », « IIe République »
    def ordre(m):
        n = romain(m.group(1))
        if not n or (len(m.group(1)) == 1 and m.group(1) not in "IVX"):   # « Le », « Ce », « De » ne sont pas des nombres
            return m.group(0)
        if m.group(2) in ("er", "re", "ère") and n == 1:
            return "première" if m.group(2) != "er" else "premier"
        return ordinal(n)
    t = re.sub(r"\b([IVXLCDM]+)(er|re|ère|e|ème)\b", ordre, t)
    # souverains et papes : « Louis XIV », « Elizabeth II », « Charles V » (un I / C / D / M / L seul n'est jamais pris)
    def roi(m):
        r = m.group(2)
        n = romain(r)
        if not n or (len(r) == 1 and r not in "VX"):
            return m.group(0)
        return f"{m.group(1)} {en_lettres(n)}"
    t = re.sub(r"\b([A-ZÀ-Ý][a-zà-ÿ]+(?:-[A-ZÀ-Ý][a-zà-ÿ]+)?)\s+([IVXLCDM]{1,6})\b(?![\w'’-])", roi, t)
    # années avec leur ère : « 52 av. J.-C. », « -221 » (année négative en début de groupe)
    t = re.sub(r"(\d[\d\s  ]*)" + ere, lambda m: f"{m.group(1).strip()} {dit_ere(m.group(2))}", t)
    t = re.sub(r"(?<![\w\d])[-−–](\d{2,4})\b(?!\s*(?:°|%|km|m\b))",
               lambda m: f"{m.group(1)} avant Jésus-Christ", t)
    # intervalles d'années : « (1939-1945) », « 1219-1221 » → « de 1939 à 1945 »
    t = re.sub(r"\((\d{3,4})\s*[-–]\s*(\d{3,4})\)", r"(de \1 à \2)", t)
    t = re.sub(r"(?<![\d,])\b(\d{3,4})\s*[-–]\s*(\d{3,4})\b", r"\1 à \2", t)
    # « 1,5 million » → « un million et demi »
    t = re.sub(r"\b(\d+),5\s+(million|milliard)s?\b", lambda m: f"{m.group(1)} {m.group(2)}s et demi"
               if m.group(1) != "1" else f"un {m.group(2)} et demi", t)
    return t


def dire_les_nombres(texte):
    """Remplace dans un texte les nombres écrits en chiffres (« 16 000 », « 3,5 », « 99/100 », « 2027 ») par des mots."""
    def un(m):
        brut = m.group(0)
        entier = re.sub(r"[\s  .]", "", m.group(1))
        mots = en_lettres(int(entier))
        # accord : « 31 victimes » → « trente-et-une », « 31 morts » → « trente-et-un » (genre du nom qui suit, Lexique ;
        # vidéo de Gizeh du 27/11 : « trente-et-une morts » écrit par l'IA)
        if not m.group(2) and mots.endswith("un"):
            suite = re.match(r"\s+([A-Za-zÀ-ÿ'-]+)", m.string[m.end():])
            if suite and _feminin(suite.group(1)):
                mots += "e"
        if m.group(2):
            mots += " virgule " + " ".join(UNITES[int(c)] for c in m.group(2)) if len(m.group(2)) > 2 else \
                " virgule " + en_lettres(int(m.group(2)))
        return mots if brut else brut
    t = dates_et_romains(texte)
    t = re.sub(r"(\d+)\s?/\s?(\d+)", lambda m: f"{m.group(1)} sur {m.group(2)}", t)
    t = re.sub(r"(\d+)\s?%", r"\1 pour cent", t)
    for unite, mot in (("km", "kilomètres"), ("kg", "kilos"), ("m²", "mètres carrés"), ("°C", "degrés"), ("€", "euros"),
                       ("M€", "millions d'euros"), ("cm", "centimètres")):
        t = re.sub(r"(\d)\s?" + re.escape(unite) + r"(?![\w²])", r"\1 " + mot, t)
    t = re.sub(r"(\d{1,3}(?:[\s  .]\d{3})+|\d+)(?:,(\d+))?", un, t)
    return t


_MOT_NB = (r"(?:z[ée]ro|une?|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|quatorze|quinze|seize|vingts?|trente|"
           r"quarante|cinquante|soixante|cents?|mille)")
_SUITE_NB = re.compile(rf"\b{_MOT_NB}(?:(?:\s+et\s+|-et-|[\s-]+){_MOT_NB})*(?:\s+virgule\s+{_MOT_NB}(?:[\s-]+{_MOT_NB})*)?\b", re.I)


def _valeurs():
    if not _VALEURS:
        for n in list(range(0, 1000)) + [1000 * k for k in range(1, 1000)]:
            _VALEURS[_cle_nb(en_lettres(n))] = n
    return _VALEURS


_VALEURS = {}


def _cle_nb(t):
    t = re.sub(r"\bune\b", "un", re.sub(r"[\s-]+", " ", str(t).lower()).replace("zero", "zéro"))
    return re.sub(r"\bet ", "", re.sub(r"\b(cent|vingt)s\b", r"\1", t)).strip()


def _lire_nb(t):
    """Valeur d'un nombre écrit en mots (« cent quarante-deux » → 142), ou None s'il n'est pas correct."""
    V, k = _valeurs(), _cle_nb(t)
    if k in V:
        return V[k]
    if " mille " in f" {k}":
        gauche, _, droite = k.rpartition("mille ")
        g = 1 if not gauche.strip() else V.get(gauche.strip())
        d = V.get(droite.strip())
        if g and d and d < 1000 and g < 1000:
            return 1000 * g + d
    return None


def en_chiffres(texte):
    """(23/12, Pompéi : « cent quarante-deux mètres » donnait la planche « 100 QUARANTE », et « deux virgule huit mètres »
    s'affichait en lettres) l'inverse de `dire_les_nombres`, pour le texte à l'ÉCRAN : « 142 mètres », « 2,8 mètres ».
    Un nombre d'un seul mot (« cinq navires », « mille ») reste en lettres ; au moindre doute, rien ne change."""
    def un(m):
        brut = m.group(0)
        if len(re.findall(_MOT_NB, brut, re.I)) < 2 or re.search(r"\bmille\s+et\b", brut, re.I):
            return brut
        entier, _, dec = re.sub(r"\s+virgule\s+", "|", brut, flags=re.I).partition("|")
        v = _lire_nb(entier)
        if v is None:
            return brut
        if dec:
            zeros = re.match(r"(?:z[ée]ro[\s-]+)*", dec, re.I).group(0)
            d = _lire_nb(dec[len(zeros):])
            return brut if d is None else f"{v},{'0' * len(re.findall('z', zeros, re.I))}{d}"
        avant = m.string[max(0, m.start() - 14):m.start()]
        est_annee = re.search(r"\b(?:en|dès|vers|depuis|an|janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|"
                              r"novembre|décembre)\s+$", avant, re.I) or re.match(r"\s*(?:avant|après|av\.|apr\.)", m.string[m.end():], re.I)
        return str(v) if v < 1000 or est_annee else f"{v:,}".replace(",", " ")
    # (24/12, Pompéi 3) « deux mètres huit de cendres » → « 2,8 mètres »
    t = re.sub(rf"\b({_MOT_NB}(?:[\s-]+{_MOT_NB})*) (mètres?) ({_MOT_NB}(?:-{_MOT_NB})*)\b(?=\s+(?:de|d['’])|\s*[,.;!?]|$)",
               lambda m: f"{_lire_nb(m.group(1))},{_lire_nb(m.group(3))} {m.group(2)}"
               if _lire_nb(m.group(1)) is not None and 0 < (_lire_nb(m.group(3)) or 0) < 100 else m.group(0), str(texte or ""), flags=re.I)
    return _SUITE_NB.sub(un, t)
