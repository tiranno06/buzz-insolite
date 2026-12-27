"""Dictionnaires de prononciation FRANÇAISE libres (demande de l'auteur du 27/11 : « toute la phonétique des mots du
dictionnaire français »).

- WikiPron (CUNY-CL, données du Wiktionnaire, CC BY-SA) : ~97 000 mots avec leur prononciation EN FRANÇAIS en alphabet
  phonétique, noms propres étrangers compris (« Washington » → w a ʃ i ŋ t ɔ n, « Seattle » → s j a t œ l).
  https://github.com/CUNY-CL/wikipron (fichier data/scrape/tsv/fra_latn_broad.tsv)
- Lexique 3.83 (lexique.org, New & Pallier, CC BY-SA 4.0) : ~142 000 formes du français courant. Sert à reconnaître un mot
  français ordinaire, qu'on ne « corrige » jamais.
Téléchargés une fois puis gardés en cache (~/.cache/buzz-phonetique, mis en cache par les workflows). Hors ligne ou en
panne : dictionnaires vides, et la prononciation revient à eSpeak-NG + IA comme avant.
"""
import io
import os
import re
import urllib.request
import zipfile

CACHE = os.path.expanduser("~/.cache/buzz-phonetique")
WIKIPRON = "https://raw.githubusercontent.com/CUNY-CL/wikipron/master/data/scrape/tsv/fra_latn_broad.tsv"
LEXIQUE = "http://www.lexique.org/databases/Lexique383/Lexique383.zip"
_PRON, _MOTS = None, None

# (28/11, l'auteur : « un dictionnaire de phonétique des langues mondiales principales ») WikiPron dans d'autres langues :
# la VRAIE prononciation d'un nom dans sa langue (« Shenzhen », « Houston », « Würzburg »), donnée à l'IA comme référence et
# convertie en lettres françaises quand l'IA ne répond pas. Téléchargés seulement quand ils servent, puis gardés en cache.
_WP = "https://raw.githubusercontent.com/CUNY-CL/wikipron/master/data/scrape/tsv/"
LANGUES = {"en": "eng_latn_us_broad.tsv", "es": "spa_latn_la_broad.tsv", "de": "deu_latn_broad.tsv", "it": "ita_latn_broad.tsv",
           "pt": "por_latn_bz_broad.tsv", "nl": "nld_latn_broad.tsv", "pl": "pol_latn_broad.tsv", "tr": "tur_latn_broad.tsv",
           "id": "ind_latn_broad.tsv", "ro": "ron_latn_broad.tsv", "sv": "swe_latn_broad.tsv", "vi": "vie_latn_hanoi_narrow.tsv",
           "cs": "ces_latn_narrow.tsv", "hu": "hun_latn_narrow.tsv", "ms": "msa_latn_broad.tsv"}
_LANGUE = {}
MONDE_FICHIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "donnees", "phonetique_monde.json")
_MONDE = None


def monde():
    """Dictionnaire phonétique MONDIAL écrit à la main (robot/donnees/phonetique_monde.json) : {nom: comment le dire}."""
    global _MONDE
    if _MONDE is None:
        import json
        _MONDE = {}
        try:
            with open(MONDE_FICHIER, encoding="utf-8") as f:
                for langue, mots in json.load(f).items():
                    if not langue.startswith("_"):
                        _MONDE.update(mots)
        except Exception:
            pass
    return _MONDE


# (28/11) DICTIONNAIRES COMPLETS : le Wiktionnaire FRANÇAIS entier, toutes langues (Release « dictionnaires », refaite chaque
# mois par dictionnaires.yml) : passe AVANT WikiPron (plus complet : noms propres, lieux, personnes du monde entier).
COMPLETS = "https://github.com/tiranno06/buzz-insolite/releases/download/dictionnaires/phon_{}.tsv.gz"
_COMPLET = {}


def complet(langue):
    """{mot: prononciation} du Wiktionnaire français entier pour cette langue ({} si indisponible)."""
    if langue not in _COMPLET:
        import gzip
        d = {}
        p = os.path.join(CACHE, f"complet_{langue}.tsv.gz")
        if _telecharger(COMPLETS.format(langue), p):
            try:
                with gzip.open(p, "rt", encoding="utf-8") as f:
                    for ligne in f:
                        m, _, api = ligne.rstrip("\n").partition("\t")
                        if m and api:
                            d[m] = api.replace(" ", "").replace(".", "")
            except Exception:
                d = {}
        _COMPLET[langue] = d
    return _COMPLET[langue]


def _cherche(d, mot, exact=False):
    """(06/12, « Tim Teter » lu comme le verbe « téter ») un NOM propre (majuscule) n'est cherché qu'avec sa majuscule :
    jamais remplacé par un mot ordinaire qui s'écrit pareil (« Teter » ≠ « teter », « Ron » ≠ « ron »)."""
    if exact or (mot[:1].isupper() and not mot.isupper()):
        return d.get(mot) or d.get(mot.capitalize()) or ""
    return d.get(mot) or d.get(mot.lower()) or d.get(mot.capitalize()) or ""


def api_langue(mot, langue):
    """Prononciation de référence du mot DANS SA LANGUE (Wiktionnaire complet, sinon WikiPron), « » si inconnue."""
    if langue == "fr":
        return api_fr(mot)
    api = _cherche(complet(langue), mot) if langue else ""
    if not api and langue == "en":                     # (06/12) dictionnaire anglais COMPLET de Carnegie Mellon
        api = cmu_api(mot)
    if api or langue not in LANGUES:
        return api
    if langue not in _LANGUE:
        d = {}
        p = os.path.join(CACHE, "wikipron_" + langue + ".tsv")
        if _telecharger(_WP + LANGUES[langue], p):
            with open(p, encoding="utf-8") as f:
                for ligne in f:
                    m, _, api = ligne.rstrip("\n").partition("\t")
                    if m and api and m not in d:
                        d[m] = api.replace(" ", "")
        _LANGUE[langue] = d
    return _cherche(_LANGUE[langue], mot)


def references(mot, langue=None):
    """[(langue, prononciation)] : français d'abord (comment un Français le dit), puis la langue indiquée, puis l'anglais."""
    out = []
    for l in dict.fromkeys(["fr", langue or "en", "en"]):
        api = api_langue(mot, l) if l else ""
        if api:
            out.append((l, api))
    return out


def _telecharger(url, chemin):
    if os.path.exists(chemin) and os.path.getsize(chemin) > 1000:
        return True
    try:
        os.makedirs(CACHE, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "buzz-insolite"})
        with urllib.request.urlopen(req, timeout=90) as r:
            donnees = r.read()
        if url.endswith(".zip"):                       # on garde : mot, genre des noms (m / f / vide), nature
            with zipfile.ZipFile(io.BytesIO(donnees)) as z:
                nom = next(n for n in z.namelist() if n.endswith("Lexique383.tsv"))
                lignes = z.read(nom).decode("utf-8").splitlines()[1:]
            vus = {}
            for l in lignes:
                c = l.split("\t")
                if len(c) > 7 and c[0]:
                    mot, genre, nature, freq = c[0].lower(), c[4], c[3], float(c[7] or 0) + float(c[6] or 0)
                    if mot not in vus or (nature == "NOM" and (vus[mot][1] != "NOM" or freq > vus[mot][2])):
                        vus[mot] = (genre if nature == "NOM" else "", nature, freq)
            donnees = "\n".join(f"{m}\t{g}\t{n}" for m, (g, n, _) in sorted(vus.items())).encode("utf-8")
        with open(chemin, "wb") as f:
            f.write(donnees)
        return True
    except Exception:
        return False


def charger():
    """(prononciations {mot: [api…]}, mots français courants {mot en minuscules})."""
    global _PRON, _MOTS
    if _PRON is None:
        _PRON, _MOTS = {}, set()
        p = os.path.join(CACHE, "wikipron_fra.tsv")
        if _telecharger(WIKIPRON, p):
            with open(p, encoding="utf-8") as f:
                for ligne in f:
                    mot, _, api = ligne.rstrip("\n").partition("\t")
                    if mot and api:
                        _PRON.setdefault(mot, []).append(api.replace(" ", ""))
        m = os.path.join(CACHE, "lexique383_genres.tsv")
        if _telecharger(LEXIQUE, m):
            with open(m, encoding="utf-8") as f:
                for l in f:
                    c = l.rstrip("\n").split("\t")
                    if c and c[0]:
                        _MOTS.add(c[0]); GENRES[c[0]] = c[1] if len(c) > 1 else ""
    return _PRON, _MOTS


GENRES = {}


def genre(mot):
    """Genre d'un NOM d'après Lexique 3.83 : « m », « f » ou « » (inconnu). « morts » → m, « victimes » → f."""
    charger()
    m = mot.lower()
    return GENRES.get(m) or GENRES.get(m[:-1] if m.endswith(("s", "x")) else m) or ""


def api_fr(mot):
    """Prononciation française de référence (Wiktionnaire français COMPLET, sinon WikiPron), « » si le mot n'y est pas."""
    api = _cherche(complet("fr"), mot)
    if api:
        return api
    pron, _ = charger()
    v = _cherche(pron, mot)
    return v[0] if v else ""


_SANS_ACCENT = None


def avec_accents(texte):
    """(16/12, vidéo de Rome : étiquettes « L'APOGEE DE L'EMPIRE », « UN EMPIRE PACIFIE », « LE DEFI DE CARTHAGE ») remet les
    accents qu'une IA a oubliés, mot par mot, quand Lexique n'a qu'UNE forme accentuée pour ce mot (« apogee » → « apogée ») ;
    un mot connu tel quel, un nom propre inconnu ou un cas douteux (« pres » : près / prés) ne change pas. Garde la casse."""
    global _SANS_ACCENT
    _, mots = charger()
    if not mots:
        return texte
    if _SANS_ACCENT is None:
        _SANS_ACCENT = {}
        for m in mots:
            p = plat(m)
            if p != m:
                _SANS_ACCENT.setdefault(p, set()).add(m)

    def un(mo):
        w = mo.group(0)
        b = w.lower()
        if b in mots or not b.isascii():
            return w
        choix = _SANS_ACCENT.get(b)
        if not choix or len(choix) != 1:
            return w
        bon = next(iter(choix))
        return bon.upper() if w.isupper() else (bon[0].upper() + bon[1:] if w[0].isupper() else bon)
    return re.sub(r"[A-Za-z]{3,}", un, str(texte or ""))


def mot_courant(mot):
    """Mot français ordinaire (Lexique) : la voix le lit bien, on ne le réécrit jamais."""
    _, mots = charger()
    return mot.lower() in mots


# alphabet phonétique FRANÇAIS → lettres qu'une voix française lit comme il faut (les plus longs d'abord)
_API_FR = [("ɑ̃", "an"), ("ɛ̃", "in"), ("ɔ̃", "on"), ("œ̃", "un"), ("ʃ", "ch"), ("ʒ", "j"), ("ɲ", "gn"), ("ŋ", "ng"), ("ʁ", "r"),
           ("ɥ", "u"), ("ø", "eu"), ("œ", "eu"), ("ə", "e"), ("ɛ", "è"), ("e", "é"), ("ɔ", "o"), ("o", "o"), ("u", "ou"),
           ("y", "u"), ("j", "y"), ("w", "ou"), ("ɡ", "g"), ("ɑ", "a"), ("‿", ""), ("ˈ", ""), ("ˌ", ""), ("ː", ""), (".", "")]


def api_fr_vers_ecrit(api):
    """« w a ʃ i ŋ t ɔ n » → « ouachingtonne » (lisible par la voix française)."""
    api = api.replace(" ", "").replace(".", "")
    api = re.sub(r"y(?=[aɑeɛoɔuə])", "j", api)               # « y » écrit pour « j » devant une voyelle (Netanyahou)
    api = api.replace("ɡj", "ɡ-j")                          # « Pyongyang » : pyong-yang (pas « pyonguyang »)
    sons = sorted(_API_FR, key=lambda x: -len(x[0]))
    out, i = [], 0
    while i < len(api):
        for a, b in sons:
            if api.startswith(a, i):
                out.append(b); i += len(a); break
        else:
            out.append(api[i]); i += 1
    t = "".join(out)
    t = re.sub(r"g(?=[eéèiy])", "gu", t)                       # « g » dur devant e, i
    t = re.sub(r"(?<=[aeiouéèy])s(?=[aeiouéèy])", "ss", t)     # « s » sourd entre deux voyelles
    t = re.sub(r"(?<=[aeiouéèy])c(?=[eéèiy])", "ss", t)
    if api.endswith(("n", "m")) and re.search(r"[aeiouéè][nm]$", t):
        t += t[-1] + "e"                                # « …tɔn » → « …tonne » (sinon la voix dirait un son nasal « on »)
    elif re.search(r"[aeiouyéèï]s$", t):
        t += "se"                                       # (06/12) « alis » → « alisse » : le « s » final est dit
    elif re.search(r"[aeiouyéèïlr](?:[tdpkbfzl]|(?<!n)g)$", t):
        t += "te" if t.endswith("t") else "e"           # « skɔt » → « skotte » (une voix française tairait le « t »)
    return t


# sons qui n'existent PAS en français : une « prononciation française » qui en contient est en fait anglaise (« Biden » :
# /ˈbaɪdən/ dans le Wiktionnaire français) → on prend alors le dictionnaire anglais
NON_FRANCAIS = re.compile(r"[ɪæʌɹθðʊɒɝɜˈ]|aɪ|eɪ|oʊ")


def nom_en_francais(mot, texte=""):
    """(06/12) Comment une voix FRANÇAISE doit écrire ce nom pour le dire comme un journaliste français, d'après les
    DICTIONNAIRES COMPLETS (jamais deviné) : 1. dictionnaire mondial écrit à la main ; 2. Wiktionnaire français entier (comment
    les Français le prononcent) ; 3. CMUdict, l'anglais complet (135 000 mots et noms) ; 4. Wiktionnaire anglais. « » si le
    nom n'est dans aucun (l'IA décide alors)."""
    if mot in monde():
        return monde()[mot]
    fr = api_fr(mot)
    if fr and not NON_FRANCAIS.search(fr):
        return api_fr_vers_ecrit(fr)
    # (06/12) noms chinois / coréens / japonais en lettres latines : tables OFFICIELLES de transcription (pinyin complet,
    # Hepburn, romanisation coréenne) AVANT l'anglais (« Zheng » n'est plus « zèng », ni « Xu » « zou »)
    from . import romanisations
    asie = romanisations.transcrire(mot, texte, connu=bool(cmu_phonemes(mot) or mot_courant(mot)))
    if asie:
        return asie
    # (27/12, Magellan : « Julián » lu à l'anglaise, « Dju-liènne ») une lettre qui n'existe pas en anglais : jamais le dictionnaire anglais
    en = "" if re.search(r"[áíóúñãõçşğłćčšžřě]", mot, re.I) else anglais_vers_francais(mot)
    if en:
        return en
    api = _cherche(complet("en"), mot, exact=True)
    if api:
        from .prononciation import ipa_vers_francais
        return ipa_vers_francais(api)
    trouve = noms_monde().get(plat(mot))                # (06/12) noms de TOUTES les langues (Wiktionnaires FR + EN entiers)
    if trouve:
        return ipa_monde_vers_ecrit(trouve[1], trouve[0])
    return ""


def groupe_du_monde(groupe):
    """(27/12, « San Julián → damara Dju-liènne ») un nom de plusieurs mots connu en entier se dit d'un bloc ; « » sinon."""
    t = noms_monde().get(plat(groupe)) if " " in groupe else None
    if not t:
        return ""
    sons = re.sub(r"\s+", " ", t[1]).strip().split(" ")
    return " ".join(ipa_monde_vers_ecrit(x, t[0]) for x in sons) if len(sons) == len(groupe.split()) else ""


# ------------------------------------------------------------------ (06/12) noms du MONDE ENTIER
# L'auteur : « un paquet complet d'absolument tout, pour tout ce qui est phonétique de tous les mots et noms ».
# noms_monde.tsv.gz (Release « dictionnaires », outils/dictionnaires_phonetiques.py) : chaque nom propre en lettres latines
# des Wiktionnaires français ET anglais entiers (~4 000 langues), et l'écriture latine officielle des noms écrits en russe,
# arabe, japonais, coréen, hindi, grec, géorgien… (« Kharkiv », « Wałęsa », « Erdoğan »), avec leur prononciation d'origine.
NOMS_MONDE = "https://github.com/tiranno06/buzz-insolite/releases/download/dictionnaires/noms_monde.tsv.gz"
_NOMS_MONDE = None


def plat(t):
    """Clé de recherche : minuscules, sans accents (« Wałęsa » → « walesa »), comme dans noms_monde.tsv.gz."""
    import unicodedata
    t = unicodedata.normalize("NFD", t.replace("ł", "l").replace("Ł", "L").replace("ø", "o").replace("đ", "d"))
    return "".join(c for c in t if unicodedata.category(c) != "Mn").lower()


def noms_monde():
    """{clé latine: (langue, prononciation)} ; {} hors ligne. Lu une seule fois, seulement si un nom manque ailleurs."""
    global _NOMS_MONDE
    if _NOMS_MONDE is None:
        import gzip
        _NOMS_MONDE = {}
        p = os.path.join(CACHE, "noms_monde.tsv.gz")
        if _telecharger(NOMS_MONDE, p):
            try:
                with gzip.open(p, "rt", encoding="utf-8") as f:
                    for ligne in f:
                        k, langue, api = (ligne.rstrip("\n").split("\t") + ["", ""])[:3]
                        if k and api:
                            _NOMS_MONDE[k] = (langue, api)
            except Exception:
                _NOMS_MONDE = {}
    return _NOMS_MONDE


# sons des autres langues rapprochés de ce qu'un Français dirait (avant la table française)
_MONDE_VERS_FR = [("t͡ʃ", "ʃ"), ("d͡ʒ", "dʒ"), ("t͡s", "ts"), ("d͡z", "dz"), ("d͡ʑ", "dʒ"), ("t͡ɕ", "tʃ"), ("ʋ", "v"),
                  ("ɾ", "ʁ"), ("r", "ʁ"), ("ɽ", "ʁ"), ("ɻ", "ʁ"), ("ɹ", "ʁ"), ("ɫ", "l"), ("ɭ", "l"), ("ʎ", "lj"), ("ʑ", "ʒ"),
                  ("ɕ", "ʃ"), ("ʂ", "ʃ"), ("ʐ", "ʒ"), ("ɟ", "ɡ"), ("ɦ", ""), ("h", ""), ("ʈ", "t"), ("ɖ", "d"), ("ɳ", "n"),
                  ("ɐ", "a"), ("ä", "a"), ("ɘ", "ə"), ("ɵ", "ø"), ("ɤ", "ə"), ("ʉ", "u"), ("ɞ", "œ"), ("ɒ", "ɔ"), ("ʏ", "y"),
                  ("ɪ", "i"), ("ʊ", "u"), ("ɯ", "u"), ("ɨ", "i"), ("æ", "a"), ("ʌ", "œ"), ("ɜ", "œ"), ("x", "k"), ("χ", "ʁ"),
                  ("ɣ", "ʁ"), ("ħ", ""), ("ʕ", ""), ("ʔ", ""), ("ʰ", ""), ("ʲ", ""), ("ʷ", ""), ("ɸ", "f"), ("β", "b"),
                  ("θ", "s"), ("ð", "z"), ("ç", "ʃ"), ("ʝ", "j"), ("c", "k"), ("q", "k"), ("ɰ", ""), ("ʍ", "w"), ("ɬ", "l")]


def ipa_monde_vers_ecrit(api, langue=""):
    """Prononciation d'une langue étrangère (alphabet phonétique) → écriture qu'une voix FRANÇAISE lit correctement."""
    import unicodedata
    api = re.split(r"[,~/]", api)[0]
    api = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹˥˦˧˨˩()\[\]\-]", "", api)               # tons, parenthèses
    api = "".join(c for c in unicodedata.normalize("NFD", api)
                  if not unicodedata.category(c) == "Mn" or c in "\u0303\u0361")   # accents phonétiques retirés (nasale gardée)
    if langue == "es":                                   # la « jota » se dit comme un r français, « ŋ » de liaison comme un n
        api = api.replace("x", "ʁ").replace("χ", "ʁ").replace("h", "ʁ").replace("ŋ", "n")
    for a, b in _MONDE_VERS_FR:
        api = api.replace(a, b)
    api = api.replace("\u0361", "")
    return api_fr_vers_ecrit(api)


# ------------------------------------------------------------------ (06/12) anglais COMPLET : CMUdict
# L'auteur : « plein de noms ont une phonétique anglaise et en français ils sont très mal dits, il faudrait le dictionnaire
# complet ». CMUdict (Carnegie Mellon, licence BSD : usage commercial permis avec la mention) : 135 000 mots ET noms anglais
# (prénoms, noms de famille, villes, marques : Teter, Wyden, Khanna, Newsom, Nvidia…), en phonèmes ARPAbet. On en tire
# l'écriture qu'une voix FRANÇAISE lit comme un journaliste français prononce le nom (« Teter » → « titeur »).
CMU_URL = "https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict"
_CMU = None


def cmu():
    """{mot en minuscules: [phonèmes ARPAbet]} (1re prononciation), {} hors ligne."""
    global _CMU
    if _CMU is None:
        _CMU = {}
        p = os.path.join(CACHE, "cmudict.dict")
        if _telecharger(CMU_URL, p):
            with open(p, encoding="utf-8", errors="ignore") as f:
                for ligne in f:
                    mot, _, ph = ligne.split("#")[0].strip().partition(" ")
                    if mot and ph and "(" not in mot:
                        _CMU.setdefault(mot, ph.split())
    return _CMU


def cmu_phonemes(mot):
    """Phonèmes d'un mot anglais ; mot composé absent (« Megaspeed ») = ses deux morceaux (« mega » + « speed »)."""
    d = cmu()
    m = mot.lower().strip("'’")
    if m in d:
        return d[m]
    for k in range(len(m) - 3, 2, -1):                 # coupe la plus équilibrée d'abord : morceaux de 3 lettres au moins
        a, b = m[:k], m[k:]
        if len(b) >= 3 and a in d and b in d:
            return d[a] + ["|"] + d[b]
    return []


_ARPA_API = {"AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ", "EH": "ɛ", "ER": "ɝ", "EY": "eɪ", "IH": "ɪ",
             "IY": "i", "OW": "oʊ", "OY": "ɔɪ", "UH": "ʊ", "UW": "u", "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f",
             "G": "ɡ", "HH": "h", "JH": "dʒ", "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "ɹ", "S": "s",
             "SH": "ʃ", "T": "t", "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ"}


def cmu_api(mot):
    """Prononciation CMUdict en alphabet phonétique (référence donnée à l'IA), « » si absent."""
    ph = cmu_phonemes(mot)
    return "".join(_ARPA_API.get(re.sub(r"\d", "", x), "") for x in ph)


# ARPAbet → lettres françaises. Voyelles selon l'accent : « AH0 » (voyelle muette anglaise) = « e », accentuée = « eu »
_VOY = {"AA": "a", "AE": "a", "AH": "eu", "AO": "o", "AW": "aou", "AY": "aï", "EH": "è", "ER": "eur", "EY": "éï", "IH": "i",
        "IY": "i", "OW": "o", "OY": "oï", "UH": "ou", "UW": "ou"}
_CONS = {"B": "b", "CH": "tch", "D": "d", "DH": "z", "F": "f", "G": "g", "HH": "", "JH": "dj", "K": "k", "L": "l", "M": "m",
         "N": "n", "NG": "ng", "P": "p", "R": "r", "S": "s", "SH": "ch", "T": "t", "TH": "t", "V": "v", "W": "ou", "Y": "y",
         "Z": "z", "ZH": "j"}
_VOYELLES_FR = "aeiouyéèêàâîïôûü"


def arpabet_vers_francais(phonemes, mot=""):
    """Phonèmes CMUdict → écriture lue juste par une voix française (« T IY1 T ER0 » → « titeur », « JH EH1 N S AH0 N » →
    « djènnseunne », « S K AA1 T » → « skotte »). `mot` (orthographe anglaise) départage le « a » américain (« Scott »,
    « Ron » : « o » comme le disent les Français)."""
    out = []
    morceaux = [[]]
    for x in phonemes:
        if x == "|":
            morceaux.append([]); continue
        morceaux[-1].append(x)
    ecrit = mot.lower()
    for ph in morceaux:
        sons = []
        for k, x in enumerate(ph):
            base, accent = re.sub(r"\d", "", x), re.sub(r"\D", "", x)
            if base in _VOY:
                v = _VOY[base]
                if base == "AA" and "o" in ecrit and "a" not in ecrit:
                    v = "o"                                   # Scott, Ron, Tom : « o » à la française
                if base == "AH" and accent == "0":
                    v = "a" if k == len(ph) - 1 else "eu"   # « Khanna » → « kana », « Ferguson » → « feurgueusseunne »
                if base == "EY" and k == len(ph) - 1:
                    v = "é"                                   # « Highway » → « aïoué »
                if base == "ER" and accent == "0" and k < len(ph) - 1:
                    v = "eur"
                sons.append(("v", v))
            elif base in _CONS:
                sons.append(("c", _CONS[base]))
        t = ""
        for k, (genre, s) in enumerate(sons):
            suite = sons[k + 1] if k + 1 < len(sons) else None
            if genre == "c" and s in ("n", "m") and t and t[-1] in _VOYELLES_FR:
                s = s + s if suite is None or suite[0] == "c" else s     # « èn » + consonne / fin : jamais une voyelle nasale
            if genre == "c" and s == "s" and t and t[-1] in _VOYELLES_FR and suite and suite[0] == "v":
                s = "ss"                                      # « s » sourd entre deux voyelles
            if genre == "c" and s == "g" and suite and suite[0] == "v" and suite[1][:1] in "eéèiy":
                s = "gu"                                      # « g » dur
            if genre == "v" and s in ("eu", "e") and t.endswith(("ou",)):
                pass
            if genre == "v" and t and t[-1] in _VOYELLES_FR and s[:1] in "iu" and not t.endswith("ou"):
                s = "ï" + s[1:] if s[:1] == "i" else s      # deux voyelles qui se suivent : chacune se dit
            t += s
        if sons and sons[-1][0] == "c" and re.search(r"[aeiouyéèï]s$", t):
            t += "se"                                         # « s » final dit et sourd (« aleusse », jamais « alèze »)
        elif sons and sons[-1][0] == "c" and re.search(r"(?:[dtspkzxbvfl]|(?<!n)g|nn|mm)$", t):
            t += "e"                                          # consonne finale DITE (« treumpe », « maste »)
        if t.endswith("nn") or t.endswith("mm"):
            t += "e"
        out.append(t)
    return "-".join(x for x in out if x)


def anglais_vers_francais(mot):
    """Écriture française d'un mot / nom anglais d'après CMUdict, « » s'il n'y est pas."""
    ph = cmu_phonemes(mot)
    return arpabet_vers_francais(ph, mot) if ph else ""


# (12/12, vidéo des Mongols : « En 1272 Sous le règne de Kubilai Khan… à partir de 1260. », phrase SANS verbe, passée
# partout) : les formes CONJUGUÉES du français (Lexique 3.83, colonne « infover » : indicatif, subjonctif, conditionnel,
# impératif ; jamais l'infinitif ni le participe seul) pour savoir si une phrase a un verbe
VERBES_FICHIER = os.path.join(CACHE, "lexique383_verbes.txt")
_VERBES = None


def verbes():
    """Ensemble des formes verbales conjuguées (minuscules). Vide si Lexique est injoignable."""
    global _VERBES
    if _VERBES is not None:
        return _VERBES
    _VERBES = set()
    if not (os.path.exists(VERBES_FICHIER) and os.path.getsize(VERBES_FICHIER) > 1000):
        try:
            os.makedirs(CACHE, exist_ok=True)
            req = urllib.request.Request(LEXIQUE, headers={"User-Agent": "buzz-insolite"})
            with urllib.request.urlopen(req, timeout=120) as r:
                donnees = r.read()
            with zipfile.ZipFile(io.BytesIO(donnees)) as z:
                nom = next(n for n in z.namelist() if n.endswith("Lexique383.tsv") and "MACOSX" not in n)
                lignes = z.read(nom).decode("utf-8").splitlines()[1:]
            formes = set()
            for l in lignes:
                c = l.split("\t")
                if len(c) > 10 and c[3] in ("VER", "AUX") and re.search(r"\b(ind|sub|cnd|imp):", c[10]):
                    formes.add(c[0].lower())
            with open(VERBES_FICHIER, "w", encoding="utf-8") as f:
                f.write("\n".join(sorted(formes)))
        except Exception:
            return _VERBES
    with open(VERBES_FICHIER, encoding="utf-8") as f:
        _VERBES = {l.strip() for l in f if l.strip()}
    return _VERBES
