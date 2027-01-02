"""(27/12, l'auteur : « pourquoi à chaque fois il y a de nouveaux problèmes ? ») LE ROBOT DÉCIDE DU PLAN, L'IA ÉCRIT SEULEMENT LES PHRASES.

Avant, l'IA choisissait elle-même quoi raconter et dans quel ordre : elle oubliait le détroit de Magellan, mélangeait les dates, donnait
18 puis 35 survivants ; chaque vidéo avait ses fautes à elle. Ici le robot choisit, d'après les faits PROUVÉS (`faits.py`), une liste de cases :
l'accroche, la 2e phrase, 10 à 12 faits dans l'ordre, la question. L'IA écrit une phrase par case ; `imposer` vérifie chaque phrase contre
SON fait (chiffres, noms, année), fait réécrire les seules phrases fautives, et remet lui-même la phrase du fait si l'IA échoue."""
import re

from . import faits as FT, ia

CASES = {"histoire": 17, "et_si": 12}      # faits racontés (27/12, Mongols : 12 phrases courtes ne font pas 60 s, 4 étaient ajoutées hors du plan)
CASES_MINI = 8              # en dessous, pas de plan : l'écriture libre d'avant
MANQUE_MAX = 3              # phrases du robot admises quand plus aucune IA ne répond
ESSAIS = 2                  # demandes à l'IA pour les seules phrases fautives

CONSIGNE_ORDRE = """Tu prépares le PLAN d'une vidéo « Et si… ? » d'une minute. On te donne des faits prouvés, numérotés. Choisis de 10 à 12 faits
et range-les pour qu'un enfant de 12 ans suive sans effort : d'abord ce que le phénomène fait aujourd'hui, puis ce qui change tout de suite, puis
peu à peu, puis bien plus tard. Chaque fait doit aider à répondre à la question du titre ; jamais deux faits qui disent la même idée ; laisse les
fiches techniques et l'histoire des découvertes. Réponds en JSON : {"ordre": [numéros des faits, dans l'ordre du récit]}"""

CONSIGNE_CHOIX = """Tu prépares le PLAN d'une vidéo TikTok d'histoire d'une minute. On te donne le TITRE, l'ACCROCHE (la première phrase, déjà
écrite) et des faits prouvés, numérotés. Choisis 17 faits (16 au moins si la liste le permet) qui, mis bout à bout, racontent UNE histoire et non une liste de dates : chaque
fait en amène un autre (de là ils repartent, pour se venger, avec cet or…). Ce que l'ACCROCHE promet DOIT être raconté : prends le fait qui le
montre, avec le nom de celui qui l'a fait. Garde les étapes sans lesquelles l'histoire ne se comprend pas, le moment le plus fort et la fin. Jamais
deux faits sur le même événement ; laisse les détails sans suite et ce
qu'un enfant de 12 ans ne comprendrait pas (une bulle du pape, une clause de traité). Range-les dans l'ordre du temps ; un fait sans date va juste après celui qu'il
suit. Pour chaque fait choisi marqué « sans date », donne aussi l'année où il se passe (négative avant Jésus-Christ), si tu en es sûr : elle sert SEULEMENT à le
ranger, elle n'est jamais dite. Réponds en JSON : {"ordre": [numéros des faits], "annees": {"numéro d'un fait sans date": année}}"""

CONSIGNE_DATES = """On te donne des faits d'histoire avec la phrase de la source. Pour chacun, dis QUAND il a eu lieu : l'année (négative avant Jésus-Christ) et le
mois (1 à 12). Ces dates servent seulement à ranger les faits, elles ne seront jamais dites. Si l'année est déjà donnée, garde-la et cherche le mois. Un état
qui dure commence à son début. Tu n'es pas sûr de l'année ou du mois : null, ne devine jamais.
Réponds en JSON : {"dates": [{"n": numéro du fait, "annee": année ou null, "mois": mois ou null}]}"""

CONSIGNE_PHRASES = """Tu corriges QUELQUES phrases d'une vidéo TikTok en français. Pour chaque case demandée, écris UNE phrase qui raconte SON fait et
rien d'autre : 6 à 16 mots, sujet et verbe conjugué, mots simples, présent de narration (conditionnel pour une conséquence imaginée). Aucun
chiffre, nom ou date qui ne soit pas dans le fait. Elle s'enchaîne avec la phrase d'avant et celle d'après, sans les répéter.
Réponds en JSON : {"phrases": [{"case": numéro, "ecrit": "la phrase"}]}"""


# ------------------------------------------------------------------ 1. choisir les faits et leur ordre, sans IA pour l'Histoire
ACCESSION = re.compile(r"\b(?:titre de|nomme|proclame|elu|couronne|sacre|devient (?:khan|roi|reine|empereur|sultan|pape|calife|consul)|accede au|monte sur le trone|fonde l.empire)")


def _meme_evenement(f, g, titre=""):
    from .chronologie import jour_de
    if FT.redite(f["fait"], [g["fait"]], 0.6):
        return True
    a, b = (FT._racines(re.sub(r"\d+", "", x["fait"])) - FT._racines(titre) for x in (f, g))     # « se divise en quatre » en 1260, puis en 1294
    if len(a & b) >= 2 and len(a & b) / min(len(a), len(b)) >= 0.6:
        return True
    if f.get("annee") is not None and f["annee"] == g.get("annee"):
        # (28/12, Napoléon) proclamé en mai puis sacré en décembre 1804 : la règle du récit refuse le second, le plan n'en garde qu'un
        if (a & b or _noms("x " + f["fait"]) & _noms("x " + g["fait"])) and all(ACCESSION.search(FT.plat(x["fait"])) for x in (f, g)):       # « prend le titre » et « est nommé khan », en 1206
            return True
        # (28/12, Vikings) « l'invasion de l'abbaye de Lindisfarne » et « des païens pillent l'église de Lindisfarne », en 793
        if (_noms(f["fait"]) & _noms(g["fait"])) - _noms("x " + titre):
            return True
        a, b = jour_de(f["fait"]), jour_de(g["fait"])
        if a and a == b and re.search(r"\d", f["fait"]) and len(FT._racines(f["fait"]) & FT._racines(g["fait"])) >= 3:
            return True
        # (01/01, Napoléon) le Niémen franchi le 23 juin 1812, puis la frontière franchie le 24
        a, b = _jour(f), _jour(g)
        if a and b and abs(a - b) <= 2 and len(FT._racines(f["fait"]) & FT._racines(g["fait"])) >= 2:
            return True
    return bool(set(FT._compte(f["fait"])) & set(FT._compte(g["fait"])))            # deux bilans (18 puis 35 survivants) : un seul


def _noms(t):
    """Les noms propres d'une phrase, sans son premier mot."""
    return {FT.plat(m) for m in re.findall(r"(?<=[\s'’-])[A-ZÀ-Ý][\wà-ÿ]{3,}", str(t or ""))} - {"empire", "republique", "premier", "royaume", "saint", "grand"}


# (28/12, Vikings : 8 textes refusés) ce qui n'est pas un événement à raconter
DOUTE = re.compile(r"\baura(?:it|ient) pu\b|\b(?:could|might|may) have\b|\bsuggest|peut-être|probablement|\bpossibl[ey]", re.I)
DES_HISTORIENS = re.compile(r"historiograph|\bhistoriens?\b|\bchercheurs?\b|\barchéologues?\b", re.I)
PERIODE = re.compile(r"(?:entre|de) (\d{3,4}) (?:et|à|jusqu'en) (\d{3,4})", re.I)
LONGUE_PERIODE = 60
# (29/12, Tamerlan) « de un à dix-sept millions » de morts devenu « dix-sept millions » : l'estimation la plus haute n'est pas un fait
ESTIME = re.compile(r"\bestimat|\bestim[ée]|jusqu['’]à|\bup to\b|\bas many as\b", re.I)
PRUDENT = re.compile(r"\benviron\b|\bprès de\b|\bpresque\b|jusqu['’]à (?=\d|(?:[a-zé-]+ ){0,3}(?:mille|millions?)\b)|\bestim|\bentre\b|\bplus de\b|\bau moins\b", re.I)
QUANTITE = re.compile(r"\b(?:millions?|milliers?|mille)\b|\d[\d \u202f\xa0]{4,}|\d+ ?%", re.I)
# un même personnage n'a qu'un nom dans la vidéo (la page anglaise dit Timur, la française Tamerlan)
# (01/01, « Tamerlan rejoint Tughlugh Tamerlan ») un nom de famille plus long (Tughlugh Timur, Timur Shah) est celui d'un AUTRE
UN_SEUL_NOM = ((r"Genghis Khan", "Gengis Khan"), (r"(?<!Tughlugh )(?<!Tughluq )(?<!Qutlugh )Timur(?: Lang| Leng)?(?! [A-ZÀ-Ý])", "Tamerlan"), (r"Octavian", "Octave"),
               # (02/01, Reconquista) « Afonso Henriques devient le premier roi », puis « Alphonse Henriques consolide sa couronne »
               (r"(?:Afonso|Alfonso|Alfonse) (?=Henriques|[IVX]+\b)", "Alphonse "), (r"(?:Kublai|Khubilai|Kubilaï|Koubilaï) Khan", "Kubilai Khan"))


# (01/01, Tamerlan) « selon la tradition, Tamerlan AURAIT atteint Riazan » raconté comme un fait sûr
PAS_SUR = re.compile(r"\bselon la (?:tradition|légende)|d['’]après la légende|\b(?:seems?|seemed|appears?|is said|are said|was said|were said) to have\b|\breportedly\b|"
                     r"\ballegedly\b|according to (?:tradition|legend)", re.I)
AURAIT = re.compile(r"\baura(?:it|ient) (?:été |ainsi |alors |même )*([a-zà-ÿ]{4,})", re.I)
SIECLES = re.compile(r"\b(?:du|entre le|depuis le) [IVX]+e\b.{0,12}?\b(?:au|et le) [IVX]+e siècle")


def source_pas_sure(f):
    """La source n'affirme pas ce fait, et le fait ne le dit pas."""
    preuve, fait = f.get("preuve") or "", f["fait"]
    if PAS_SUR.search(fait) or AURAIT.search(fait):
        return False
    return bool(PAS_SUR.search(preuve) or any(FT._racines(m.group(1)) & FT._racines(fait) for m in AURAIT.finditer(preuve)))


def restriction_perdue(f):
    """(01/01, Vikings) « maîtres de la Bretagne, plus précisément de la région de Nantes » : le fait ne garde que « la Bretagne »."""
    m = re.search(r"\b(?:plus précisément|more precisely|more specifically),? ([^.,;()]+)", f.get("preuve") or "", re.I)
    return bool(m and _noms("x " + m.group(1)) and not _noms("x " + m.group(1)) & _noms("x " + f["fait"]))


def hors_recit(f):
    """Pourquoi ce fait n'est pas un événement d'histoire (hypothèse, avis d'historiens, période de plusieurs siècles), ou « »."""
    if DOUTE.search(f"{f['fait']} {f.get('preuve') or ''}"):
        return "hypothèse"
    if QUANTITE.search(f["fait"]) and ESTIME.search(f.get("preuve") or "") and not PRUDENT.search(f["fait"]):
        return "estimation donnée comme sûre"
    if DES_HISTORIENS.search(f["fait"]):
        return "parle des historiens"
    if source_pas_sure(f):
        return "la source n'en est pas sûre"
    if restriction_perdue(f):
        return "la source parle d'un endroit plus précis"
    if SIECLES.search(f["fait"]):                        # (01/01, Reconquista) « du VIIIe au XVe siècle » n'a pas de place dans l'ordre du temps
        return "période trop longue"
    ans = [int(x) for x in re.findall(r"(?<!\d)\d{3,4}(?!\d| (?:hommes|navires|km|morts|ans))", f["fait"])]
    if PERIODE.search(f["fait"]) or re.search(r"jusqu'en \d", f["fait"]):
        if len(ans) >= 2 and max(ans) - min(ans) > LONGUE_PERIODE:
            return "période trop longue"
    return ""


def _jour(f):
    from .chronologie import jour_de
    return f.get("jour") or jour_de(f["fait"])


ENVIRON = re.compile(r"\b(?:environ|about|around|approximately|some|près de|nearly)\s+(\d[\d ,.\u202f\xa0]*\d)", re.I)


def garder_environ(f):
    """« about 90,000 » écrit « 90 000 » dans le fait : la prudence de la source est remise."""
    chiffres = lambda t: re.sub(r"\D", "", t)  # noqa: E731
    if PRUDENT.search(f["fait"]):
        return
    for m in ENVIRON.finditer(f.get("preuve") or ""):
        x = next((x for x in re.finditer(r"\d[\d \u202f\xa0]*\d", f["fait"]) if chiffres(x.group(0)) == chiffres(m.group(1))), None)
        if x and len(chiffres(x.group(0))) > 3:
            f["fait"] = f"{f['fait'][:x.start()]}environ {f['fait'][x.start():]}"
            f["fait"] = f["fait"][0].upper() + f["fait"][1:]
            return


def _suite_inventee(e, f, avant):
    """(30/12, Vikings) « Une flotte ravage Séville », puis « LA flotte remonte la Garonne » : ce n'est pas la même, la source ne le dit pas."""
    m = re.match(r"(?:La |Le |L['’]|Cette |Cet |Ce )([a-zà-ÿ]{4,})", e)
    dit = lambda t: bool(FT._racines(m.group(1)) & FT._racines(t))  # noqa: E731
    return bool(m and FT._racines(m.group(1)) and dit(avant) and not dit(f"{f['fait']} {f.get('preuve') or ''}"))


def _rang(f, annees, datees):
    """L'année qui RANGE un fait : la sienne, sinon celle que l'IA propose (30/12, Rome : César au Rubicon raconté après Actium). Jamais dite ni affichée."""
    if f.get("annee") is not None:
        return f["annee"]
    a = str((annees if isinstance(annees, dict) else {}).get(str(f["n"]), "")).strip()
    return int(a) if re.fullmatch(r"-?\d{1,4}", a) and datees and min(datees) - 100 <= int(a) <= max(datees) + 100 else None


# (31/12, Vikings) « les assaillants ne s'arrêtent pas là et remontent la Garonne » : un lien entre deux faits que la source ne fait pas
LIEN = re.compile(r"ne s['’]arrêt\w+ pas là|\baussitôt\b|dans la foulée|immédiatement|\bcontre-attaque|\ble lendemain\b|\bsans attendre\b", re.I)


def _dater_pour_ranger(pris, sujet, annees, demander=None):
    """(02/01) Ispahan (1387) racontée après Delhi (1398), les Cent-Jours après Waterloo : une question à part pour les seuls faits dont la place n'est pas
    sûre. Complète `annees`, renvoie {n: rang dans l'année, 100 × mois}. Aucune IA libre : l'ordre proposé reste."""
    def douteux(f):
        return f.get("annee") is None or not _jour(f) and any(g is not f and g.get("annee") == f["annee"] for g in pris)
    L, mois = [f for f in pris if douteux(f)], {}
    if not L:
        return mois
    t = f"SUJET : {sujet.get('titre')}\n\n" + "\n".join(
        f"F{f['n']} [{f['annee'] if f.get('annee') is not None else 'sans année'}] {f['fait']} (source : {str(f.get('preuve') or '')[:260]})" for f in L)
    try:
        d, _ = (demander or ia.demander_json)(CONSIGNE_DATES, t, temperature=0.0, max_tokens=2000, journal=lambda *a: None, grand=True)
    except ia.AucuneIA:
        return mois
    connus = {f["n"]: f for f in L}
    for x in (d.get("dates") if isinstance(d, dict) else None) or []:
        f = connus.get(int(re.sub(r"\D", "", str(x.get("n"))) or 0)) if isinstance(x, dict) else None
        if not f or not re.fullmatch(r"-?\d{1,4}", str(x.get("annee"))):
            continue
        if f.get("annee") is None:
            annees[str(f["n"])] = int(x["annee"])
        elif f["annee"] != int(x["annee"]):
            continue                                     # il parle d'autre chose : son mois ne vaut rien
        if re.fullmatch(r"\d{1,2}", str(x.get("mois"))) and 1 <= int(x["mois"]) <= 12:
            mois[f["n"]] = 100 * int(x["mois"]) + 15
    return mois


def _choix_histoire(faits, sujet, demander=None):
    """Le fil de l'histoire, choisi par une grande IA parmi les faits PROUVÉS. Les dates décident de l'ordre, jamais l'IA. Lève AucuneIA."""
    connus = {f["n"]: f for f in faits}
    t = f"TITRE : {sujet.get('titre')}\nACCROCHE : {sujet.get('accroche') or 'aucune'}\n\nFAITS :\n" + "\n".join(
        f"F{f['n']} [{f['annee'] if f.get('annee') is not None else 'sans date'}{', étape clé' if 'etape' in f else ''}] {f['fait']}"
        # (01/01, Rome) « les habitants de l'Italie deviennent citoyens » rangé après l'an 180 : la source disait « la fin de la République »
        + (f" (source : {str(f.get('preuve') or '')[:260]})" if f.get("annee") is None and f.get("preuve") else "") for f in faits)
    d, _ = (demander or ia.demander_json)(CONSIGNE_CHOIX, t, temperature=0.2, max_tokens=2500, journal=lambda *a: None, grand=True, seulement_grands=True)
    datees = [f["annee"] for f in faits if f.get("annee") is not None]
    groupes, pris, choisis = [], [], []                  # [fait daté, puis les faits sans date qui le suivent]
    for n in dict.fromkeys(int(re.sub(r"\D", "", str(x)) or 0) for x in (d.get("ordre") if isinstance(d, dict) else None) or []):
        f = connus.get(n)
        if f and len(choisis) < CASES["histoire"] and not any(_meme_evenement(f, g, sujet.get("titre") or "") for g in choisis):
            choisis.append(f)
    if not isinstance(d, dict) or not isinstance(d.get("annees"), dict):
        d = dict(d if isinstance(d, dict) else {}, annees={})
    mois = _dater_pour_ranger(choisis, sujet, d["annees"], demander)
    quand = lambda f: dict(f, annee=_rang(f, d["annees"], datees))  # noqa: E731
    jour = lambda f: _jour(f) or mois.get(f["n"])  # noqa: E731
    for f in choisis:                                    # « fonde l'Empire mongol », sans date, et « prend le titre de Gengis Khan », en 1206
        if any(_meme_evenement(quand(f), quand(g), sujet.get("titre") or "") for g in pris):
            continue
        pris.append(f)
        if _rang(f, d.get("annees"), datees) is not None:
            groupes.append([f])
        elif groupes:
            groupes[-1].append(f)
        else:
            pris.pop()                                   # rien avant lui : sa place n'est pas connue
    for nom in FT.promesses(sujet):                      # (01/01, Tamerlan) « de Delhi à Damas » : ce que l'accroche nomme est raconté
        if not any(FT.nomme(f, nom) for f in pris):
            f = max((f for f in faits if f.get("annee") is not None and FT.nomme(f, nom)), key=lambda f: f["importance"], default=None)
            if f:
                pris.append(f)
                groupes.append([f])
    for f in completer(faits, pris, sujet.get("titre") or ""):
        pris.append(f)
        groupes.append([f])
    rang = lambda g: _rang(g[0], d.get("annees"), datees)  # noqa: E731
    groupes.sort(key=rang)            # même année : l'ordre donné par l'IA, sauf quand les deux jours sont connus
    for _ in groupes:
        for i in range(len(groupes) - 1):
            a, b = groupes[i][0], groupes[i + 1][0]
            if rang(groupes[i]) == rang(groupes[i + 1]) and (jour(a) or 0) > (jour(b) or 999999):
                groupes[i], groupes[i + 1] = groupes[i + 1], groupes[i]
    return [f for g in groupes for f in g]


ASSEZ = 16                  # (28/12) moins de cases = moins d'une minute : le robot ajoutait des phrases brutes après l'écriture


def completer(faits, pris, titre="", combien=ASSEZ):
    """Les faits à ajouter pour arriver à `combien`, à une place SÛRE : une année que personne d'autre n'a (Cent-Jours et Waterloo, 1815 : lequel d'abord ?)."""
    out = []
    for f in sorted(faits, key=lambda f: ("etape" not in f, -f["importance"], f["n"])):
        if len(pris) + len(out) >= combien:
            break
        if f.get("annee") is None or f in pris or hors_recit(f) or PERIODE.search(f["fait"]) or any(
                g.get("annee") == f["annee"] or _meme_evenement(f, g, titre) for g in pris + out):
            continue
        out.append(f)
    return out


def _choisir(faits, combien, sujet=""):
    """Les étapes clés d'abord, puis les faits importants, sans redire un événement ni s'attarder sur une seule année."""
    pris, reste = [], sorted(faits, key=lambda f: ("etape" not in f, -f["importance"], f["n"]))
    while reste and len(pris) < combien:
        def valeur(f):
            memes = sum(1 for g in pris if g.get("annee") is not None and g.get("annee") == f.get("annee"))
            return (("etape" in f) * 100 + f["importance"] - 2 * memes, -f["n"])
        f = max(reste, key=valeur)
        reste.remove(f)
        if not any(_meme_evenement(f, g, sujet) for g in pris):
            pris.append(f)
    return pris


def _ordre_et_si(faits, sujet, journal, demander=None):
    connus = {f["n"]: f for f in faits}
    try:
        d, qui = (demander or ia.demander_json)(CONSIGNE_ORDRE, f"TITRE : {sujet.get('titre')}\n\nFAITS :\n" + "\n".join(f"F{f['n']}. {f['fait']}" for f in faits),
                                                temperature=0.2, max_tokens=1500, journal=lambda *a: None, grand=True, seulement_grands=True)
        ordre = [int(re.sub(r"\D", "", str(n)) or 0) for n in d.get("ordre") or []]
    except (ia.AucuneIA, AttributeError):
        ordre = []
    out = []
    for n in dict.fromkeys(ordre):
        if n in connus and not any(_meme_evenement(connus[n], g, sujet.get("titre") or "") for g in out):
            out.append(connus[n])
    if len(out) >= CASES_MINI:
        return out[:CASES["et_si"]]
    journal("  🗒️ plan : pas d'ordre donné par une IA, les faits les plus importants sont gardés")
    return sorted(_choisir(faits, CASES["et_si"], sujet.get("titre") or ""), key=lambda f: f["n"])


VERSION = 8                 # (28/12) un plan fait par une version plus ancienne est refait, avec les mêmes faits prouvés


def construire(sujet, dossier, format_, journal=print, demander=None, exiger=False):
    """`exiger` : sans IA libre pour choisir le fil de l'histoire, lève AucuneIA (la réserve attend) au lieu de prendre les faits importants.
    Range `dossier["plan"]` = numéros des faits à raconter, dans l'ordre ; [] si les faits sont trop peu nombreux."""
    L = FT.de(dossier)
    if format_ != "histoire":
        L = [f for f in L if f["n"] not in (dossier.get("ecartes") or [])]
    if format_ == "histoire":
        tous = L
        L = [f for f in L if f["n"] not in (dossier.get("ecartes") or []) and not hors_recit(f)]
        for f in tous:                                   # aussi pour les faits rangés avant le 29/12
            for ancien, nom in UN_SEUL_NOM:
                f["fait"] = re.sub(rf"\b{ancien}\b", nom, f["fait"])
            if 1516 <= (f.get("annee") or 0) <= 1558:
                f["fait"] = re.sub(r"\bCharles V\b", "Charles Quint", f["fait"])
            garder_environ(f)
            f["fait"] = re.sub(r"\bde environ\b", "d'environ", f["fait"])
            if f.get("annee") is not None and not FT.annee_ecrite(f):
                f["annee"] = None
        for f in L:                                      # « occupé entre 980 et 1020 » se raconte après un départ de 982
            m = PERIODE.search(f["fait"])
            if m and f.get("annee") == int(m.group(1)) < int(m.group(2)):
                f["annee"] = int(m.group(2))
            if m and f.get("annee") == int(m.group(2)) and not f.get("jour"):
                f["jour"] = 1231                         # (01/01, Napoléon) « de 1792 à 1815 » se dit après Waterloo
        dates, pris = [f for f in L if f.get("annee") is not None], []
        if len(dates) >= CASES_MINI:
            try:
                pris = _choix_histoire(L, sujet, demander)
            except ia.AucuneIA:
                if exiger:
                    raise
            if len(pris) < CASES_MINI + 2:
                pris = _choisir(dates, CASES["histoire"], sujet.get("titre") or "")
                pris.sort(key=lambda f: (f["annee"], _jour(f) or 0, f["n"]))
    else:
        pris = _ordre_et_si(L, sujet, journal, demander) if len(L) >= CASES_MINI else []
    if len(pris) < CASES_MINI:
        if format_ == "histoire" and dossier.get("ecartes"):       # (29/12, Reconquista) à force d'écarter, plus de plan du tout : écriture libre, bien pire
            dossier["ecartes"] = []
            return construire(sujet, dossier, format_, journal, demander, exiger)
        pris = []
    dossier["plan"], dossier["plan_v"] = [f["n"] for f in pris], VERSION
    dossier["accroche"] = str(sujet.get("accroche") or "").strip()
    journal(f"  🗒️ plan fixé par le robot : {len(pris)} étapes" + (" (trop peu de faits : écriture libre)" if not pris else ""))
    for k, f in enumerate(pris, 2):
        journal(f"     {k}. {f.get('annee') or ''} {f['fait']}".rstrip())
    return dossier["plan"]


def faits_du_plan(dossier):
    connus = {f["n"]: f for f in FT.de(dossier)}
    return [connus[n] for n in (dossier or {}).get("plan") or [] if n in connus]


def temps_de(k, combien):
    """Le chapitre (1 à 5) de la case k sur `combien` faits."""
    return min(5, 1 + (5 * k) // max(1, combien))


# ------------------------------------------------------------------ 2. ce qui est demandé à l'IA
def consigne(dossier, format_):
    L = faits_du_plan(dossier)
    if not L:
        return ""
    fin = len(L) + 2
    combien = fin if format_ == "histoire" else fin + 1
    t = [f"PLAN IMPOSÉ PAR LE ROBOT (il passe avant tout autre plan) : exactement {combien} phrases, UNE par case, dans cet ordre. Chaque phrase a le champ "
         "\"case\" (son numéro). N'ajoute, ne retire, ne déplace AUCUNE case ; chaque phrase raconte SON fait, sans les chiffres, noms ou dates d'une autre case.",
         "case 0 : " + ("l'accroche" if format_ == "histoire" else "la question du titre, mot pour mot"),
         # (31/12) la 2e phrase libre (« Les Vikings pillent, attaquent et fondent… ») était critiquée dans presque tous les textes : elle résumait la suite
         "il n'y a PAS de case 1 : après l'accroche, la case 2 entre tout de suite dans l'histoire, sans résumer la suite"
         if format_ == "histoire" else "case 1 : le choc : l'accroche préparée, ou un fait vrai et étonnant de la liste"]
    if format_ == "histoire":                            # (02/01) des phrases de 8 mots : texte trop court, complété par des faits bruts hors du plan
        mots = int((62 - 1.6 - 0.18 * combien) * 3.5)
        t.append(f"LONGUEUR : {mots} à {mots + 25} mots EN TOUT, soit {round(mots / combien)} à 15 mots par phrase")
    if dossier.get("accroche"):
        t[1 if format_ == "histoire" else 2] = f"case {0 if format_ == 'histoire' else 1} : mot pour mot « {dossier['accroche']} »"
    gens, vus = [x for x in dossier.get("personnes") or [] if isinstance(x, dict) and x.get("nom") and x.get("qui")], set()
    for k, f in enumerate(L, 2):
        date = f" (année {f['annee']})" if f.get("annee") is not None else ""
        t.append(f"case {k}{date} [temps {temps_de(k - 2, len(L))}] : F{f['n']} « {f['fait']} »")
        if format_ == "histoire" and sans_date(k, f):
            t[-1] += " — SANS dire l'année (elle s'affiche à l'écran) : commence par le héros ou l'action"
        for x in gens:                                   # (27/12, « Kublai tombe du ciel », « Ögedeï jamais présenté »)
            nom = FT.plat(x["nom"].split()[0])
            if nom not in vus and re.search(rf"\b{re.escape(nom)}", FT.plat(f["fait"])):
                vus.add(nom)
                t[-1] += f" — 1re fois que {x['nom']} apparaît, dis qui c'est en 2 à 4 mots de français correct, sans adjectif flatteur, d'après ceci ({re.sub(r'[^\w\s,.’()-]', ' ', x['qui']).strip()})"
    t.append(f"case {fin} : la question au spectateur + « Dis-le en commentaire ! » Elle porte sur un choix ou un événement raconté dans les cases, nommé clairement")
    t.append("Donne vie à chaque fait (verbe fort, enjeu, lien avec la phrase d'avant) au lieu de le recopier. N'ajoute "
             "jamais une conséquence qui n'est pas dans le fait, ni une queue de phrase (« , bouleversant le monde », « , ouvrant le Nord »). La date n'est dite que si elle change ou si le "
             "jour compte. « Pourtant », « Sauf que », « Alors » seulement si la phrase d'avant le justifie ; jamais « ils » pour un peuple qui n'est pas dans "
             "la phrase d'avant ; n'exagère pas un verbe (naviguer n'est pas dominer) ; "
             "un fait donné comme une hypothèse reste une hypothèse ; un personnage est présenté en 3 mots la première fois.")
    return "\n".join(t)


def sans_date(k, f):
    """Une case sur deux ne dit pas l'année : quinze phrases « En 1206, … En 1209, … » endorment. Une date complète est toujours dite."""
    from .chronologie import jour_de
    return k % 2 == 1 and not jour_de(f["fait"])


ORNEMENT = re.compile(r"\s(?:officiellement|fièrement|soudain(?:ement)?|durement|sans (?:aucune )?pitié|avec (?:une )?(?:immense|grande|farouche) [a-zà-ÿ]+)\b", re.I)
QUEUE = re.compile(r",\s+(?:en\s+)?(?!pendant|avant|devant|durant|cependant|maintenant|autant|pourtant)[a-zà-ÿ]{3,}ant\b[^,.!]*(?=[.!]$)")


def nettoyer(e, k, f, format_):
    """Sans IA : la queue de phrase inventée et l'année de trop sont retirées."""
    from . import chronologie as CH
    e = re.sub(r"\s+", " ", str(e or "")).strip()
    m = re.match(r"(?:Sauf qu(?:e |['’])|Pourtant,? |Alors,? )(?=\S)", e)         # (28/12, Vikings) « Sauf que L'Anse aux Meadows est occupée »
    if m and CH.a_un_verbe(e[m.end():]):
        e = e[m.end()].upper() + e[m.end() + 1:]
    m = QUEUE.search(e)
    if m and not re.search(rf"\b{re.escape(re.search(r'[a-zà-ÿ]{3,}ant', m.group(0)).group(0))}", f["fait"]):
        court = e[:m.start()] + e[m.end():]
        e = court if CH.a_un_verbe(court) else e
    # (28/12, Vikings) « Strongbow s'empare de Dublin et achève leur ère » : la 2e moitié n'est pas dans la source
    m = re.search(r"\s+et\s+(?=[^,]*$)", e)
    if m and format_ == "histoire":
        debut, suite = e[:m.start()] + ".", e[m.end():]
        source = FT._racines(FT.MEMES_SENS(f"{f['fait']} {f.get('contexte') or ''}"))
        if CH.a_un_verbe(debut) and CH.a_un_verbe(suite) and re.match(r"(?:s['’]|se |y |en |l['’]|le |la |les )?[a-zà-ÿ]+(?:e|ent|t|d|s)\b", suite) \
                and not FT._racines(FT.MEMES_SENS(suite)) & source and len(debut.split()) >= 5:
            e = debut
    if format_ == "histoire":                            # (02/01) « commence OFFICIELLEMENT en 509 » quand la source dit « traditionnellement »
        for m in reversed(list(ORNEMENT.finditer(e))):
            if not FT._racines(m.group(0)) & FT._racines(f"{f['fait']} {f.get('preuve') or ''}"):
                court = re.sub(r"\s+([.,])", r"\1", re.sub(r"\s+", " ", e[:m.start()] + " " + e[m.end():])).strip()
                e = court if len(court.split()) >= 5 and CH.a_un_verbe(court) else e
    if format_ == "histoire" and sans_date(k, f):
        court = re.sub(r"^(?:Mais |Et )?[Ee]n (?:l'an )?\d{3,4}(?: av\. J\.-C\.)?, ", "", e)
        if len(court.split()) >= 5:
            e = court[0].upper() + court[1:]
    return e


def retablir(script, journal=print):
    """Après toutes les retouches : une phrase du plan qui ne correspond plus à son fait reprend sa version vérifiée."""
    from . import nombres
    connus = {f["n"]: f for f in faits_du_plan(script.get("_dossier"))}
    for p in (script.get("phrases") or [])[1:-1]:
        f = next((connus[n] for n in FT.numeros(p) if n in connus), None)
        if f and p.get("sure") and p.get("ecrit") != p["sure"] and (r := defaut(p.get("ecrit"), f, script.get("format"))):
            journal(f"  🗒️ retouche annulée ({r[:60]}) : « {p.get('ecrit')} » → « {p['sure']} »")
            p.update(ecrit=p["sure"], voix=nombres.dire_les_nombres(p["sure"]))


# ------------------------------------------------------------------ 3. chaque phrase contre son fait
def defaut(ecrit, fait, format_="histoire"):
    """Pourquoi cette phrase ne convient pas à sa case, ou « »."""
    from . import chronologie as CH, nombres
    from .histoire import annees_dites
    e = str(ecrit or "").strip()
    mots = len(re.sub(r"(?<=\d)\s(?=\d)", "", e).split())
    if mots < 4 or not CH.a_un_verbe(e):
        return "phrase incomplète (il faut un sujet et un verbe conjugué)"
    if mots > 22:
        return f"{mots} mots : trop long, 16 au plus"
    if "?" in e:
        return "pas de question au milieu du récit"
    if len(re.findall(r"[.!](?:\s|$)", re.sub(r"J\.-C\.", "JC", e))) > 1:
        return "plusieurs phrases dans une case"
    if CH.collee(e):
        return "deux phrases collées"
    if format_ == "histoire" and (m := LIEN.search(e)) and m.group(0).lower() not in f"{fait['fait']} {fait.get('preuve') or ''}".lower():
        return f"« {m.group(0)} » invente un lien avec la phrase d'avant"
    if DOUTE.search(fait["fait"]) and not re.search(r"\b\w+rai(?:t|ent)\b|peut-être|sans doute|probablement|possible", e):
        return "ce fait est une hypothèse : garde « aurait » ou « peut-être »"
    if PRUDENT.search(fait["fait"]) and QUANTITE.search(fait["fait"]) and QUANTITE.search(e) and not PRUDENT.search(e):
        return "le nombre est une estimation : garde « environ » ou « jusqu'à »"
    an = fait.get("annee")
    source = f"{fait['fait']} {fait['contexte']} {abs(an) if an is not None else ''}"
    dites = annees_dites(e)
    if an is not None and dites and an not in dites:
        return f"mauvaise année : ce fait se passe en {an}"
    manque = FT.nombres_absents(nombres.en_chiffres(e.replace("\u2011", "-")), nombres.en_chiffres(source)) + FT.noms_absents(e, [], source)
    if manque:
        return f"« {', '.join(manque[:3])} » n'est pas dans ce fait"
    if len(FT._racines(FT.MEMES_SENS(e)) & FT._racines(FT.MEMES_SENS(source))) < 2:
        return "la phrase ne raconte pas ce fait"
    return ""


def _par_case(phrases, L):
    """{case: phrase} : par le champ « case », sinon par le numéro du fait."""
    out, n = {}, len(L) + 2
    for p in phrases[1:-1]:
        k = re.sub(r"\D", "", str(p.get("case") if p.get("case") is not None else ""))
        k = int(k) if k else next((j for j, f in enumerate(L, 2) if f["n"] in FT.numeros(p)), None)
        if k is not None and 1 <= k < n and k not in out:
            out[k] = p
    return out


def _demander_phrases(script, manque, L, cases, journal, demander=None):
    """Une seule question pour toutes les cases fautives : {case: phrase}."""
    ordre = [cases.get(k, {}).get("ecrit") or L[k - 2]["fait"] for k in range(2, len(L) + 2)]
    t = f"TITRE : {script.get('titre')}\n\nTEXTE ACTUEL :\n" + "\n".join(f"case {k}. {e}" for k, e in enumerate(ordre, 2)) + "\n\nCASES À ÉCRIRE :\n"
    for k, raison in sorted(manque.items()):
        f = L[k - 2]
        t += f"- case {k} ({raison}) ; année {f.get('annee') if f.get('annee') is not None else '—'} ; FAIT : {f['fait']}\n  SOURCE : {f['contexte'][:500]}\n"
    try:
        d, _ = (demander or ia.demander_json)(CONSIGNE_PHRASES, t, temperature=0.4, max_tokens=2500, journal=lambda *a: None, grand=True, seulement_grands=True)
        return {int(p["case"]): re.sub(r"\s+", " ", str(p.get("ecrit") or "")).strip() for p in d.get("phrases") or []
                if isinstance(p, dict) and str(p.get("case")).isdigit()}
    except ia.AucuneIA:
        if len(manque) > MANQUE_MAX:                     # (28/12, Napoléon) 7 phrases brutes d'affilée ne font pas un récit : on attend une IA
            raise
        return {}


def _juste_au_bord(e, genre, script):
    """Une nouvelle accroche, 2e phrase ou question : courte, complète, sans chiffre ni nom étranger aux faits."""
    from . import chronologie as CH
    from .histoire import annees_dites
    n, connu = len(e.split()), " ".join(f"{f['fait']} {f['contexte']}" for f in FT.de(script.get("_dossier"))) + f" {script.get('titre')}"
    if FT.nombres_absents(e, connu) or FT.noms_absents(e, [], connu):
        return False
    if genre == "question":
        return e.count("?") == 1 and e.rstrip().endswith("Dis-le en commentaire !") and n <= 24
    return CH.a_un_verbe(e) and "?" not in e and not annees_dites(e) and 4 <= n <= (10 if genre == "accroche" else 16)


BORDS = {"accroche": "l'ACCROCHE : 10 mots au plus, sans date, le fait le plus étonnant",
         "promesse": "la 2e PHRASE : 16 mots au plus, sans date, elle annonce ce que la suite raconte vraiment",
         "question": "la QUESTION finale : une seule question, sur CE sujet, qui donne envie de répondre, puis « Dis-le en commentaire ! »"}


def _fait_proche(p, faits):
    """Le fait dont une phrase ajoutée sans numéro parle sûrement (même année et un mot commun, ou deux mots communs)."""
    from .histoire import annees_dites
    a, ans = FT._racines(p.get("ecrit")), annees_dites(p.get("ecrit"))
    notes = [(len(a & FT._racines(f["fait"])) + 2 * (f.get("annee") in ans), f["n"], f) for f in faits]
    note, _, f = max(notes, key=lambda x: (x[0], -x[1])) if notes else (0, 0, None)
    return f if note >= 3 else None


def corriger(script, reproches, journal=print, demander=None):
    """(porte du texte) Réécrit SUR PLACE les seules phrases critiquées, chacune d'après son fait. `reproches` = {n° de phrase: (grave, raison)}.
    Une phrase gravement critiquée que l'IA ne sait pas corriger devient la phrase de son fait. Renvoie le nombre de phrases changées."""
    from . import nombres
    ph, connus = script.get("phrases") or [], {f["n"]: f for f in FT.de(script.get("_dossier"))}
    fmt, taches, accroche = script.get("format"), {}, (script.get("_dossier") or {}).get("accroche") or None
    for i, (grave, raison) in reproches.items():
        if not 0 <= i < len(ph) or (i == 0 and fmt == "et_si") or ph[i].get("ecrit") == accroche:      # ni la question du titre ni l'accroche préparée ne changent
            continue
        f = next((connus[n] for n in FT.numeros(ph[i]) if n in connus), None)
        if not f and 1 < i < len(ph) - 1:
            f = _fait_proche(ph[i], list(connus.values()))
        if i == 1 and ph[i].get("case") == 1:
            f = None
        genre = "question" if i == len(ph) - 1 else "accroche" if i == 0 else "promesse" if i == 1 and not f else ""
        if f or genre:
            taches[i] = (grave, raison, None if genre else f, genre)
    if not taches:
        return 0
    t = f"TITRE : {script.get('titre')}\n\nTEXTE ACTUEL :\n" + "\n".join(f"case {k}. {p.get('ecrit')}" for k, p in enumerate(ph)) + "\n\nCASES À RÉÉCRIRE :\n"
    for i, (_, raison, f, genre) in sorted(taches.items()):
        t += f"- case {i}, reproche : {raison[:240]}\n  " + (f"FAIT : {f['fait']}\n  SOURCE : {f['contexte'][:500]}\n" if f else BORDS[genre] + "\n")
    try:
        d, _ = (demander or ia.demander_json)(CONSIGNE_PHRASES, t, temperature=0.4, max_tokens=2500, journal=lambda *a: None, grand=True, seulement_grands=True)
        neuves = {int(p["case"]): re.sub(r"\s+", " ", str(p.get("ecrit") or "")).strip() for p in d.get("phrases") or []
                  if isinstance(p, dict) and str(p.get("case")).isdigit()}
    except ia.AucuneIA:
        neuves = {}
    n = 0
    for i, (grave, raison, f, genre) in taches.items():
        e = neuves.get(i) or ""
        bon = bool(e) and e != ph[i].get("ecrit") and (_juste_au_bord(e, genre, script) if genre else not defaut(e, f, fmt))
        if not bon and grave and f and ph[i].get("ecrit") != f["fait"]:
            e, bon = f["fait"], True
        if bon:
            journal(f"  🗒️ phrase {i + 1} corrigée ({raison[:70]}) : « {ph[i].get('ecrit')} » → « {e} »")
            ph[i].update(ecrit=e, voix=nombres.dire_les_nombres(e), ecran="")
            if f:
                ph[i].update(fait=[f["n"]], sure=e)
            if genre == "question":
                script["question"] = e.replace("Dis-le en commentaire !", "").strip()
            n += 1
    return n


def nommer(e, f, avant=None):
    """(28/12, Vikings) Après « des colons norvégiens s'installent en Islande », « ils fondent deux États » parle des mauvaises personnes :
    le peuple du fait est nommé, sauf si le fait d'avant avait déjà le même sujet."""
    m = re.match(r"(Les [A-ZÀ-Ý][\wà-ÿ-]+)\s", f["fait"])
    if not m or (avant and avant["fait"].startswith(m.group(1))) or m.group(1)[4:] in e:
        return e
    return re.sub(r"(^|, )([Ii]ls|[Ee]lles)(?= )", lambda x: x.group(1) + (m.group(1) if x.group(2)[0].isupper() else "les" + m.group(1)[3:]), e, count=1)


def imposer(script, journal=print, demander=None):
    """Remet le texte de l'IA dans les cases du plan.
    Renvoie le nombre de phrases que le robot a dû écrire lui-même (la phrase du fait, mot pour mot)."""
    from . import nombres
    L, ph = faits_du_plan(script.get("_dossier")), script.get("phrases") or []
    if not L or len(ph) < 3:
        return 0
    fmt = script.get("format")
    cases, manque = _par_case(ph, L), {}
    for k, f in enumerate(L, 2):
        p = cases.get(k)
        raison = "phrase absente" if p is None else defaut(p.get("ecrit"), f, script.get("format"))
        if raison:
            manque[k] = raison
        if p is not None:
            propre = nettoyer(p.get("ecrit"), k, f, fmt)
            if propre != p.get("ecrit"):
                p.update(ecrit=propre, voix=nombres.dire_les_nombres(propre))
    for _ in range(ESSAIS):
        if not manque:
            break
        for k, e in _demander_phrases(script, manque, L, cases, journal, demander).items():
            e = nettoyer(e, k, L[k - 2], fmt) if k in manque and e else e
            if k in manque and e and not (r := defaut(e, L[k - 2], script.get("format"))):
                journal(f"  🗒️ case {k} réécrite ({manque.pop(k)[:70]}) : « {e} »")
                cases[k] = dict(cases.get(k) or {}, ecrit=e, voix=nombres.dire_les_nombres(e))
            elif k in manque and e:
                manque[k] = r
    robot = 0
    for k, raison in manque.items():
        e = L[k - 2]["fait"]
        cases[k] = dict(cases.get(k) or {}, ecrit=e, voix=nombres.dire_les_nombres(e))
        journal(f"  🗒️ case {k} ({raison[:70]}) : la phrase du fait est mise telle quelle")
        robot += 1
    corps = []
    for k, f in enumerate(L, 2):
        p = cases[k]
        propre = nommer(p["ecrit"], f, L[k - 3] if k > 2 else None) if fmt == "histoire" else p["ecrit"]
        if fmt == "histoire" and k > 2 and _suite_inventee(propre, f, cases[k - 1]["ecrit"]):
            propre = f["fait"]
        if propre != p["ecrit"]:
            p.update(ecrit=propre, voix=nombres.dire_les_nombres(propre))
        p.update(case=k, fait=[f["n"]], sure=p["ecrit"], annee=f.get("annee") if script.get("format") == "histoire" else None, temps=temps_de(k - 2, len(L)))
        p["lieu"] = p.get("lieu") or f.get("lieu") or ""
        for c in ("ecran", "entite", "personne"):
            p.setdefault(c, "")
        p.setdefault("image", ph[0].get("image", ""))
        corps.append(p)
    ph[0].update(case=0)
    deux = [cases[1]] if 1 in cases and fmt != "histoire" else []
    accroche = (script.get("_dossier") or {}).get("accroche")
    if accroche:                                         # l'accroche préparée du sujet, jamais réécrite par une IA
        if fmt == "histoire":
            ph[0].update(ecrit=accroche, voix=nombres.dire_les_nombres(accroche))
        else:
            deux = [dict(deux[0] if deux else dict(ph[0], case=1, temps=1), ecrit=accroche, voix=nombres.dire_les_nombres(accroche))]
    script["phrases"] = [ph[0]] + deux + corps + [ph[-1]]
    return robot
