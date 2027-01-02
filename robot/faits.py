"""LES FAITS D'ABORD, LE TEXTE ENSUITE (26/12, l'auteur : « pourquoi il y a autant d'erreurs à chaque fois ? », puis « aucune
intervention de ma part » et « pas d'abandon, seulement des problèmes résolus en essayant de les contourner »).

Avant : l'IA écrivait d'après des pages entières, on vérifiait APRÈS, et elle comblait les trous (Terre qui s'arrête : +70 °C,
-180 °C ; Magellan : la correction niait un fait vrai). Maintenant :
1. `preparer` : une grande IA relève 15 à 24 faits, chacun avec la phrase EXACTE de la source (`preuve`). Le robot vérifie sans
   IA que cette phrase est bien dans la page et que les chiffres du fait y sont ; puis une 2e IA écarte les faits mal résumés.
   Pas assez de faits : autres passages des pages, puis AUTRES pages Wikipédia (jamais un sujet abandonné).
2. L'IA écrit avec cette liste seulement et note le n° du fait de chaque phrase (`fait`).
3. `garantir` : une phrase sans preuve est remplacée par un fait prouvé : l'IA la réécrit d'après un fait pas encore dit ; si elle
   échoue, le robot met lui-même la phrase du fait. La vidéo continue toujours."""
import math
import re

from . import ia
from .fiche import _trouve_nombre, plat, squelette

VOULU = 18
MINIMUM = 12                # en dessous, l'écriture garde aussi les pages entières
MAXIMUM = 26
TOURS = 4
PLACE = 22000               # signes de sources par question

CONSIGNE = """Tu es documentaliste. On te donne des passages de pages Wikipédia sur UN sujet de vidéo. Relève les faits utiles à la
vidéo : les plus étonnants, les plus concrets, et ceux qu'il faut pour comprendre l'histoire du début à la fin.
Pour chaque fait :
- "preuve" : la phrase de la source qui le dit, RECOPIÉE MOT POUR MOT dans sa langue (une seule phrase, jamais résumée ni traduite) ;
- "fait" : ce que dit cette preuve, en UNE phrase française simple de 7 à 16 mots, sujet + verbe conjugué, au présent, compréhensible
  SEULE (nomme la personne ou le lieu, jamais « il » ou « cela »), sans rien ajouter à la preuve ; chiffres et unités identiques ;
- "annee" : l'année où cela se passe (nombre, négatif avant Jésus-Christ), ou null ;
- "lieu" : ville, région ou pays où cela se passe, ou "" ;
- "importance" : 1 à 10.
Un fait par idée, jamais deux fois le même. Un chiffre garde ce qu'il mesure. Ne donne pas un fait que les passages ne disent pas.
Réponds en JSON : {"faits": [{"fait": "...", "preuve": "...", "annee": null, "lieu": "", "importance": 5}]}"""

CONSIGNE_JUGER = """Pour chaque FAIT, compare-le à sa PREUVE (phrase recopiée d'une source) et à son contexte. Le fait est-il dit par la
preuve, avec le même sens, le même chiffre, la même portée ? Sois strict : un sens changé, une cause ajoutée, un chiffre qui
mesure autre chose = "fidele": false. Une traduction ou une phrase plus simple est fidèle.
Réponds en JSON : {"faits": [{"n": numéro, "fidele": true, "raison": "courte"}]}"""

CONSIGNE_PAGES = """On prépare une vidéo et les pages Wikipédia lues ne donnent pas assez de faits. Donne 6 AUTRES pages Wikipédia qui
existent sûrement et qui aident à raconter ce sujet (personnes, lieux, événements, phénomènes scientifiques en jeu).
Réponds en JSON : {"pages": [{"titre": "titre exact de la page", "langue": "fr ou en"}]}"""

CONSIGNE_REMPLACER = """Des phrases d'une vidéo TikTok ne sont pas prouvées par les sources. Remplace chacune par une phrase écrite
d'après UN des faits prouvés proposés pour elle (choisis celui qui s'enchaîne le mieux avec la phrase d'avant et celle d'après).
UNE phrase de 7 à 16 mots, sujet + verbe conjugué, tutoiement si tu t'adresses au spectateur, sans aucun chiffre, nom ou détail absent
du fait, et sans redire une autre phrase de la vidéo. Dans un « Et si… ? », relie le fait au scénario (« aujourd'hui, … » si c'est
l'état normal). La phrase 0 est l'accroche : 10 mots au plus, sans date.
Réponds en JSON : {"phrases": [{"n": numéro de la phrase, "fait": numéro du fait, "ecrit": "..."}]}"""

VIDES = {"dans", "avec", "pour", "plus", "cette", "leur", "sont", "elle", "mais", "tout", "tous", "apres", "avant", "entre", "alors",
         "comme", "sans", "sous", "vers", "chez", "encore", "aussi", "etre", "etait", "fait", "font"}


# ------------------------------------------------------------------ petits outils, sans IA
def _racines(t):
    return {w[:5] for w in re.findall(r"[a-z0-9]+", plat(t)) if (len(w) >= 4 or w.isdigit()) and w not in VIDES}


def _mots(t):
    return re.findall(r"[a-z0-9]+", plat(t))


def plat_mots(t):
    return " ".join(_mots(t))


def _phrases(texte):
    t = re.sub(r"\n=+ ?[^=\n]+ ?=+\n", "\n", str(texte or ""))
    return [p.strip() for p in re.split(r"(?<=[.!?])(?<![ (]av\.)(?<![ (]ap\.)(?<!\b[A-Z]\.)\s+(?=[A-ZÀ-Ý«\"(\d])|\n+", t) if len(p.strip()) > 20]


def retrouver(preuve, articles):
    """La VRAIE phrase de la source qui correspond à la preuve donnée par l'IA : (phrase, contexte, article) ou None. Une preuve
    recopiée à quelques mots près est remplacée par la phrase exacte ; une preuve inventée n'est retrouvée nulle part."""
    cherche = _mots(preuve)
    if len(cherche) < 5:
        return None
    colle, ens = " ".join(cherche), set(cherche)
    meilleur = None
    for a in articles or []:
        ph = _phrases(a.get("texte"))
        for i, p in enumerate(ph):
            m = _mots(p)
            if colle in " ".join(m):
                note = 1.0
            else:
                note = len(ens & set(m)) / len(ens)
            if note >= 0.85 and (meilleur is None or note > meilleur[0]):
                meilleur = (note, p, " ".join(ph[max(0, i - 2):i + 2]), a)
                if note == 1.0:
                    return meilleur[1:]
    return meilleur[1:] if meilleur else None


EN_LETTRES = {w: n for ws, n in (("deux two", 2), ("trois three", 3), ("quatre four", 4), ("cinq five", 5), ("six", 6), ("sept seven", 7),
              ("huit eight", 8), ("neuf nine", 9), ("dix ten", 10), ("onze eleven", 11), ("douze twelve", 12), ("quinze fifteen", 15),
              ("vingt twenty", 20), ("trente thirty", 30), ("quarante forty", 40), ("cinquante fifty", 50), ("soixante sixty", 60),
              ("cent hundred", 100)) for w in ws.split()}


def nombres_absents(phrase, contexte, article=""):
    """Chiffres de la phrase que la preuve (et ses voisines) ne donnent pas ; une ANNÉE peut être dite ailleurs dans la page."""
    from . import fiche
    ctx, page = plat(contexte), plat(article)
    ctx += " " + " ; ".join(str(EN_LETTRES[w]) for w in re.findall(r"[a-z]+", ctx) if w in EN_LETTRES)      # « five ships » = 5 navires
    out = []
    for a in fiche.ANNEE.findall(str(phrase)):
        if 100 <= int(a) <= 2100 and not _trouve_nombre(a, ctx) and not _trouve_nombre(a, page):
            out.append(a)
    for brut, unite in fiche._chiffres(phrase):
        if brut.isdigit() and 100 <= int(brut) <= 2100 and _trouve_nombre(brut, page):
            continue
        if not _trouve_nombre(brut, ctx, unite):
            out.append(f"{brut} {unite}".strip())
    return out


def noms_absents(phrase, articles, contexte=""):
    from . import chronologie as CH
    sq = " ".join(squelette(m) for a in articles or [] for m in re.findall(r"[A-Za-zÀ-ÿ'’-]{4,}", f"{a.get('titre', '')} {a.get('texte', '')}"))
    sq += " " + " ".join(squelette(m) for m in str(contexte).split())
    out = []
    for nom in CH.personnes(phrase):
        mots = [squelette(m) for m in nom.split() if len(m) >= 4]
        if " " in nom and mots and not any(m and m in sq for m in mots):
            out.append(nom)
    return out


def redite(phrase, autres, seuil=0.6):
    a = _racines(phrase)
    return any(len(a) >= 3 and len(b) >= 3 and len(a & b) / min(len(a), len(b)) >= seuil for b in map(_racines, autres))


def portion(sujet, articles, prises, place=PLACE):
    """Les passages pas encore lus qui parlent le plus du sujet (mots clés, chiffres, années de la période), dans leur ordre."""
    cles = _racines(" ".join([str(sujet.get("titre") or "")] + [str(c) for c in sujet.get("cles") or []]))
    d, f = sujet.get("debut"), sujet.get("fin")
    notes = []
    for ia_, a in enumerate(articles or []):
        ph, morceau, rang = _phrases(a.get("texte")), "", 0
        for p in ph + [None]:
            if p is not None:
                morceau += (" " if morceau else "") + p
            if not morceau or (p is not None and len(morceau) < 600):
                continue
            cle = (ia_, rang)
            if cle not in prises:
                note = 2 * len(_racines(morceau) & cles) + min(3, len(re.findall(r"\d+", morceau))) + (6 if rang < 3 else 0)
                if isinstance(d, int) and isinstance(f, int):
                    note += 2 * any(abs(d) <= int(x) <= abs(f) or abs(f) <= int(x) <= abs(d) for x in re.findall(r"\b\d{3,4}\b", morceau))
                notes.append((-note, cle, morceau[:1500]))
            morceau, rang = "", rang + 1
    pris = []
    for _, cle, m in sorted(notes, key=lambda x: x[0]):
        if len(m) + 1 <= place:
            pris.append((cle, m))
            place -= len(m) + 1
        if place < 700:
            break
    pris.sort()
    prises |= {c for c, _ in pris}
    out, dernier = [], None
    for (n, _), m in pris:
        if n != dernier:
            out.append(f"\n[{articles[n].get('titre', '')}]")
            dernier = n
        out.append(m)
    return "\n".join(out).strip()


# ------------------------------------------------------------------ 1. relever les faits
def annee_du_jour(fait, contexte, texte):
    """(27/12, Magellan : « La flotte s'arrête à Tenerife le 26 septembre » sans année, raconté après décembre 1519) l'année d'un fait qui ne
    donne que le jour : celle écrite à côté du jour, ou la dernière écrite avant lui dans la page. None si ce n'est pas sûr."""
    from .regles import MOIS_EN
    m = re.search(r"\b(\d{1,2})(?:er)? (" + "|".join(MOIS_EN) + r")\b(?! \d{3,4})", str(fait).lower())
    if not m or re.search(r"\b1\d{3}\b|\b20\d{2}\b", str(fait)):
        return None
    page, ctx = str(texte).lower(), str(contexte).lower()[:80]
    debut = max(0, page.find(ctx)) if ctx else 0
    en = MOIS_EN[m.group(2)]
    lu = re.search(rf"(?<!\d){m.group(1)}(?:er|st|nd|rd|th)? (?:{m.group(2)}|{en})\b,? ?(\d{{4}})?|\b{en} {m.group(1)}\b,? ?(\d{{4}})?", page[debut:debut + 1700])
    if not lu:
        return None
    if lu.group(1) or lu.group(2):
        return int(lu.group(1) or lu.group(2))
    fin = debut + lu.start()
    avant = re.findall(r"(?<!\d)(?:1\d{3}|20\d{2})(?!\d)", page[max(0, fin - 600):fin])
    return int(avant[-1]) if avant else None


# (30/12, Napoléon) Tilsit et Austerlitz sans année : racontés au mauvais endroit. La date d'un événement qui porte un NOM est écrite ailleurs
EVENEMENTS = {"bataille": "battle", "traité": "treat(?:y|ies)", "siège": "siege", "conférence": "conference", "congrès": "congress", "paix": "peace",
              "incident": "incident", "crise": "crisis"}


def _dates_de(nom, mots, textes):
    """Toutes les dates écrites juste à côté d'un événement nommé : [(année, mois et jour ou None, phrase de la source)]."""
    from .chronologie import jour_de
    from .regles import MOIS_EN
    mois = "|".join(MOIS_EN)
    out = []
    for t in textes:
        for m in re.finditer(rf"\b(?:{mots})s?\b[^.;:\n()]{{0,30}}\b{re.escape(nom)}\b", t, re.I):
            suite = re.match(rf"\s*(?:\(|,|en\b|in\b|on\b|du\b|le\b|of\b|\s)*(?:(\d{{1,2}}(?:er)?)\s+)?(?:({mois})\s+)?(\d{{3,4}})(?!\d|['’]?s\b| ?(?:hommes|men|soldats|troops|km))", t[m.end():m.end() + 60], re.I)
            if suite:
                jour = jour_de(f"{suite.group(1) or ''} {suite.group(2)}") if suite.group(2) else None
                out.append((int(suite.group(3)), jour, t[max(0, m.start() - 20):m.end() + suite.end()].strip()))
                continue
            avant = re.search(rf"(?:(\d{{1,2}}(?:er)?)\s+)?(?:({mois})\s+)?(?<!\d)(\d{{3,4}})\s*[,:]\s*(?:(?:à|a|la|lors|de|pendant|at|the|in)\s+){{0,3}}$", t[max(0, m.start() - 60):m.start()], re.I)
            if avant:                                    # « 2 décembre 1805 : bataille d'Austerlitz »
                jour = jour_de(f"{avant.group(1) or ''} {avant.group(2)}") if avant.group(2) else None
                out.append((int(avant.group(3)), jour, (avant.group(0) + t[m.start():m.end()]).strip()))
    return out


def dater(dossier, articles, journal=print):
    """Donne aux faits l'année (et le jour) que les pages écrivent à côté de l'événement qu'ils nomment. Des pages qui se contredisent = rien."""
    from .chronologie import jour_de
    textes = [str(a.get("texte") or "") for a in articles or []]
    for f in de(dossier):
        fait, an, trouve = f["fait"], f.get("annee"), []
        jour = re.search(r"\b(\d{1,2})(?:er)? ([a-zéû]+)\b(?! \d{3,4})", fait)
        if an is None and jour and jour_de(jour.group(0)):               # « le 6 avril » : écrit ailleurs avec son année
            for t in textes:
                trouve += [(int(m.group(1)), None, m.group(0)) for m in re.finditer(rf"(?<!\d){jour.group(1)}(?:er)? {jour.group(2)} (\d{{3,4}})(?!\d)", t)]
        for fr, en in EVENEMENTS.items() if not trouve else ():
            m = re.search(rf"\b{fr}s?\b((?: (?:de la |de l['’]|du |des |de |d['’]|et |navale |à )*[A-ZÀ-Ý][\wà-ÿ-]+)+)", re.sub(r"(['’]) ", r"\1", fait))
            if m:
                noms = re.findall(r"[A-ZÀ-Ý][\wà-ÿ-]{3,}", m.group(1))
                L = [x for nom in noms for x in _dates_de(nom, f"{fr}|{en}", textes)]
                trouve += L
        annees = {x[0] for x in trouve}
        if an is None and len(annees) == 1:
            f["annee"] = an = annees.pop()
            f["contexte"] = f"{f.get('contexte') or ''} {trouve[0][2]}".strip()[:1800]
            journal(f"  📅 {an} : « {fait} » (« {re.sub(r'\s+', ' ', trouve[0][2])[-90:]} »)")
        jours = {x[1] for x in trouve if x[0] == an and x[1]}
        preuve = str(f.get("preuve") or "")
        dits = {jour_de(x) for x in re.findall(r"\b\d{1,2}(?:er)? [a-zéû]+\b", preuve)} - {None}
        j = jour_de(fait) or (max(jours) if jours and max(jours) // 100 == min(jours) // 100 else None) or (dits.pop() if len(dits) == 1 else None)
        if j and an is not None:
            f["jour"] = j


def etapes(dossier):
    """Les étapes que le récit ne peut pas sauter : [(année ou None, phrase)], d'après la chronologie du dossier et ses points forts."""
    from .histoire import annees_dites
    out = []
    for c in (dossier or {}).get("chronologie") or []:
        if isinstance(c, dict) and str(c.get("fait") or "").strip():
            out.append(((annees_dites(str(c.get("quand") or "")) or [None])[0], str(c["fait"])))
    for p in (dossier or {}).get("points") or []:
        if isinstance(p, dict) and str(p.get("importance") or "").isdigit() and int(p["importance"]) >= 9:
            out.append((None, str(p.get("fait") or "")))
    return out[:12]


def _raconte(fait, annee, etape, sujet=""):
    """Ce fait raconte-t-il cette étape ? (même année si elles sont connues, et un mot fort en commun, autre que ceux du sujet)"""
    an, texte = etape
    if an is not None and annee is not None and an != annee:
        return False
    a, b = (_racines(MEMES_SENS(x)) for x in (texte, fait))
    a = a - _racines(sujet) - COMMUNS_ETAPE
    # (02/01, Mongols) « Tokhta de la Horde d'or envoie 20 000 hommes », sans date, pris pour l'étape « 1391 : Tamerlan bat la Horde d'or »
    return bool(a) and len(a & b) >= max(1, math.ceil(len(a) * (0.6 if an is not None and annee is None else 0.4)))


def MEMES_SENS(t):
    """« meurt », « est tué » = mort ; « quitte », « lève l'ancre » = départ ; « ramène », « revient » = retour."""
    t = plat(t)
    for motif, mot in ((r"\bmeur\w*|\btuee?s?\b", "mort"), (r"\bquitt\w*|\bpart(?:ent|it)?\b|\bleve l.ancre", "depart"),
                       (r"\brevien\w*|\bramen\w*|\brentr\w*", "retour"), (r"\bfranchi\w*|\btravers\w*", "traversee")):
        t = re.sub(motif, mot, t)
    return t


COMMUNS_ETAPE = {"exped", "flott", "voyag", "navir", "premi", "monde", "histo", "decou", "attei", "arriv", "trouv", "reali", "equip", "homme"}


def marquer_les_etapes(faits, dossier, sujet=""):
    """Pose « etape » (numéro) sur le meilleur fait de chaque étape ; renvoie les étapes que rien ne raconte."""
    manque = []
    for n, e in enumerate(etapes(dossier)):
        L = [f for f in faits if _raconte(f["fait"], f.get("annee"), e, sujet)]
        if not L:
            manque.append(e)
        elif not any("etape" in f for f in L):
            f = max(L, key=lambda f: (f["importance"], -len(f["fait"])))
            f["etape"] = n
            # (29/12, Tamerlan) « Shahrukh rétablit l'unité », sans date, recevait 1447, l'année de sa MORT : l'étape vient du résumé d'une IA,
            # son année n'est prise que si elle est écrite autour du fait. Sinon le fait reste sans date (`plan` le range après celui qu'il suit)
            if f.get("annee") is None and annee_ecrite(dict(f, annee=e[0])):
                f["annee"] = e[0]
    return manque


def choisir(faits, maximum):
    """(27/12, Magellan : 6 faits sur 26 pour le même retour de 1522, aucun sur le détroit ni le Pacifique) les étapes clés d'abord, puis
    les plus importants, avec 5 faits au plus pour une même année tant qu'il y a autre chose à raconter."""
    ordre = sorted(faits, key=lambda f: ("etape" not in f, -f["importance"]))
    pris, trop, par_an = [], [], {}
    for f in ordre:
        a = f.get("annee")
        if a is not None and par_an.get(a, 0) >= 5 and "etape" not in f:
            trop.append(f)
            continue
        par_an[a] = par_an.get(a, 0) + 1
        pris.append(f)
    return (pris + trop)[:maximum]


def annee_du_recit(contexte, preuve):
    """L'année dont parle une phrase sans date : la dernière citée AVANT elle, ou la seule de tout le passage ; None si rien n'est sûr."""
    ans = lambda t: [int(a) for a in re.findall(r"(?<![\d.,])(?<!\d )1?\d{3}(?!\d| \d{3}|[.,]\d)|(?<!\d)20\d\d(?!\d)", t)]  # noqa: E731
    avant, tout = ans(contexte.split(preuve)[0]) if preuve in contexte else [], ans(contexte)
    return avant[-1] if avant else tout[0] if len(set(tout)) == 1 else None


def annee_ecrite(f):
    """L'année du fait est-elle écrite dans la source, comme une ANNÉE (« late 1700s » n'est pas 1700) ? Un jour précis a sa propre recherche."""
    from .chronologie import jour_de
    if f.get("annee") is None:
        return False
    return bool(re.search(rf"(?<![\d.,]){abs(f['annee'])}(?!\d|['’]?s\b)", f"{f['fait']} {f.get('preuve') or ''} {f.get('contexte') or ''}")
                or jour_de(f["fait"]))


def _valable(x, articles):
    """Le fait mis au propre avec sa vraie preuve, ou (None, raison)."""
    from . import chronologie as CH
    if not isinstance(x, dict):
        return None, "illisible"
    fait = re.sub(r"\s+", " ", str(x.get("fait") or "")).strip()
    if fait and fait[-1] not in ".!":
        fait += "."
    if not 5 <= len(fait.split()) <= 24 or "?" in fait or not CH.a_un_verbe(fait):
        return None, "phrase incomplète"
    r = retrouver(x.get("preuve"), articles)
    if not r:
        return None, "preuve introuvable dans la source"
    preuve, contexte, art = r
    manque = nombres_absents(fait, contexte, art.get("texte") or "") or noms_absents(fait, articles, contexte)
    if manque:
        return None, "absent de la preuve : " + ", ".join(manque[:3])
    try:
        annee = int(x.get("annee")) if x.get("annee") is not None else None
    except (TypeError, ValueError):
        annee = None
    try:
        imp = max(1, min(10, int(float(x.get("importance") or 5))))
    except (TypeError, ValueError):
        imp = 5
    from .histoire import siecle_dit                     # (27/12, Mongols) « au début du XIIIe siècle » n'est pas l'an 1200
    # (27/12, Mongols 2) « Ögedeï succède à son père » rangé en 1241, l'année de sa mort : une année absente de la phrase de la source est devinée
    if siecle_dit(fait) and str(abs(annee or 0)) not in fait:
        annee = None
    elif annee is not None and not re.search(rf"(?<!\d){abs(annee)}(?!\d)", f"{fait} {preuve}") \
            and annee_du_recit(contexte, preuve) != abs(annee):
        annee = None
    if annee is None and not siecle_dit(fait):
        annee = annee_du_jour(fait, contexte, art.get("texte") or "")
    if annee is not None and not annee_ecrite(dict(fait=fait, preuve=preuve, contexte=contexte, annee=annee)):
        annee = None
    # « estimé à environ 23,5 millions » : le fait ne présente pas une estimation comme une mesure
    m = re.search(r"(?:environ|estimée?s?|près de|approximately|about|around|estimated)\D{0,25}(\d[\d  \u202f.,]*\d|\d)", preuve, re.I)
    if m and not re.search(r"\b(?:environ|près|presque|vers|estim)", fait, re.I) and not re.fullmatch(r"1\d{3}|20\d\d", m.group(1)):
        fait = re.sub(rf"(?<![\d,.]){re.escape(m.group(1))}(?!\d)", "environ " + m.group(1), fait, count=1)
    return dict(fait=fait, preuve=preuve[:500], contexte=contexte[:1500], page=art.get("titre") or "", annee=annee,
                lieu=str(x.get("lieu") or "").strip()[:60], importance=imp), ""


def elargir(sujet, articles, journal=print, demander=None):
    """Pas assez de faits : d'autres pages Wikipédia sont lues (ajoutées aux articles, donc à tous les contrôles suivants)."""
    from . import sources
    connues = {plat(a.get("titre")) for a in articles}
    pages = []
    try:
        d, _ = (demander or ia.demander_json)(CONSIGNE_PAGES, f"SUJET : {sujet.get('titre')}\nPAGES DÉJÀ LUES : " +
                                              ", ".join(str(a.get("titre")) for a in articles), temperature=0.2, max_tokens=800,
                                              journal=lambda *a: None, grand=True)
        pages = [p for p in d.get("pages") or [] if isinstance(p, dict) and str(p.get("titre") or "").strip()][:6]
    except Exception as e:
        journal(f"  🧱 autres pages : IA indisponible ({str(e)[:60]}), recherche Wikipédia")
    n = 0
    for p in pages:
        if plat(p["titre"]) in connues or n >= 4:
            continue
        a = sources.article_wikipedia(str(p["titre"])[:120], "en" if str(p.get("langue")).lower().startswith("en") else "fr", maxi=60000, journal=journal)
        if a and plat(a["titre"]) not in connues:
            articles.append(a)
            connues.add(plat(a["titre"]))
            n += 1
    if not n:
        for a in sources.contexte_wikipedia(re.sub(r"(?i)^et si |\?", "", str(sujet.get("titre") or "")).strip(), n=4, journal=journal):
            if plat(a["titre"]) not in connues:
                articles.append(a)
                connues.add(plat(a["titre"]))
                n += 1
    journal(f"  🧱 pas assez de faits : {n} autre(s) page(s) Wikipédia lue(s)")
    return n


def juger(faits, journal=print, exclure=(), demander=None):
    """2e IA : un fait mal résumé est écarté. Sans IA, les contrôles du robot (preuve exacte, chiffres) suffisent."""
    if not faits:
        return faits
    texte = "\n\n".join(f"{i}. FAIT : {f['fait']}\nPREUVE : {f['preuve']}\nCONTEXTE : {f['contexte'][:500]}" for i, f in enumerate(faits))
    try:
        d, qui = (demander or ia.demander_json)(CONSIGNE_JUGER, texte[:26000], temperature=0.0, max_tokens=2500, exclure=exclure,
                                                journal=lambda *a: None, grand=True)
        faux = {int(x["n"]): str(x.get("raison") or "")[:90] for x in d.get("faits") or [] if isinstance(x, dict)
                and x.get("fidele") is False and str(x.get("n")).isdigit()}
    except Exception as e:
        journal(f"  🧱 2e avis sur les faits impossible ({str(e)[:60]}) : contrôles du robot seulement")
        return faits
    if len(faux) > len(faits) * 0.6:                      # un juge qui refuse presque tout s'est trompé
        journal(f"  🧱 2e avis ignoré : {qui} refuse {len(faux)} faits sur {len(faits)}, tous prouvés mot pour mot")
        return faits
    for i, r in faux.items():
        if i < len(faits):
            journal(f"  🧱 fait écarté ({r}) : « {faits[i]['fait'][:90]} »")
    return [f for i, f in enumerate(faits) if i not in faux]


# (26/12, Magellan : 35, 18 et 5 survivants, tous écrits dans Wikipédia mais qui ne comptent pas les mêmes gens) deux nombres
# différents pour ce qui sonne pareil : le spectateur croit à une erreur
SENS = {"survivants": r"\bsurviv|\brescap|\b(?:hommes|marins|personnes|membres)\b.*\b(?:reviennent|rentrent|parviennent|bouclent|regagnent|terminent|completent)",
        "morts": r"\bmort|\bperi|\bmeur|\btue|\bvictime"}
GENS = r"(?:\s+(?:\w+\s+)?(?:hommes?|marins?|personnes?|membres?|survivants?|rescapes?|morts?|victimes?|legionnaires?|soldats?|habitants?|ames))"

CONSIGNE_ACCORD = """Dans une vidéo, ces paires de faits donnent deux nombres différents. Pour chaque paire : un spectateur qui entend les deux
croira-t-il à une contradiction (même chose comptée, même moment) ? Réponds en JSON : {"paires": [{"n": numéro, "contradiction": true}]}"""


def _compte(fait):
    """{sens: nombre de personnes} dit par une phrase."""
    from .nombres import en_chiffres
    t = plat(en_chiffres(str(fait)))                      # (27/12) « Trente-cinq hommes » était lu 5, « Dix-huit survivants » 8
    t = re.sub(r"(?<![-\w])(" + "|".join(EN_LETTRES) + r")\b(?=" + GENS + ")", lambda m: str(EN_LETTRES[m.group(1)]), t)
    t = re.sub(r"(?<=\d)[\s.](?=\d{3}\b)", "", t)
    m = re.search(r"(?<![\d,])(\d+)" + GENS, t)
    return {s: int(m.group(1)) for s, motif in SENS.items() if re.search(motif, t)} if m else {}


def desaccords(faits):
    """[(a, b, sens)] : deux phrases qui donnent un nombre différent pour la même chose, à la même époque."""
    out, L = [], [(_compte(f.get("fait")), f.get("annee")) for f in faits]
    for b in range(len(L)):
        for a in range(b):
            for s in L[a][0]:
                x, y = L[a][0][s], L[b][0].get(s)
                proches = L[a][1] is None or L[b][1] is None or abs(L[a][1] - L[b][1]) <= 1
                if s == "morts" and L[a][1] != L[b][1]:
                    proches = False                       # deux drames différents ont chacun leur bilan
                if y is not None and x != y and proches:
                    out.append((a, b, s))
    return out


def accorder(faits, journal=print, demander=None):
    """Un seul des deux nombres est gardé (le fait le plus important) ; une IA dit si la paire se contredit vraiment."""
    paires = desaccords(faits)
    if not paires:
        return faits
    try:
        d, _ = (demander or ia.demander_json)(CONSIGNE_ACCORD, "\n".join(f"{n}. « {faits[a]['fait']} » / « {faits[b]['fait']} »" for n, (a, b, _s) in enumerate(paires)),
                                              temperature=0.0, max_tokens=600, journal=lambda *a: None, grand=True)
        non = {int(x["n"]) for x in d.get("paires") or [] if isinstance(x, dict) and x.get("contradiction") is False and str(x.get("n")).isdigit()}
        paires = [p for n, p in enumerate(paires) if n not in non]
    except Exception as e:
        journal(f"  🧱 nombres différents : pas d'avis d'une IA ({str(e)[:50]}), un seul est gardé")
    retires = set()
    for a, b, sens in paires:
        if a in retires or b in retires:
            continue
        x = min((a, b), key=lambda k: faits[k].get("importance") or 0)
        retires.add(x)
        journal(f"  🧱 deux nombres pour la même chose ({sens}) : « {faits[x]['fait']} » écarté, « {faits[b if x == a else a]['fait']} » gardé")
    return [f for k, f in enumerate(faits) if k not in retires]


def passages_de(etapes_, articles, place=9000):
    """Les passages des sources qui parlent de ces étapes (pour une question ciblée à l'IA)."""
    notes = []
    for a in articles or []:
        ph = _phrases(a.get("texte"))
        for i, p in enumerate(ph):
            r = _racines(MEMES_SENS(p))
            note = max((len(r & (_racines(MEMES_SENS(t)) - COMMUNS_ETAPE)) + (1 if an is not None and str(an) in p else 0) for an, t in etapes_), default=0)
            if note >= 2:
                notes.append((note, " ".join(ph[max(0, i - 1):i + 2]), a.get("titre") or ""))
    out, n = [], 0
    for _, p, titre in sorted(notes, key=lambda x: -x[0]):
        if n + len(p) > place:
            break
        out.append(f"[{titre}] {p}")
        n += len(p)
    return "\n\n".join(dict.fromkeys(out))


CONTINENTS = {"asie", "europe", "afrique", "amerique", "mediterranee", "orient", "occident", "terre", "monde", "nord", "sud", "noel", "guerre", "seconde", "premiere"}
PEUPLE = re.compile(r"(?:ains?|iens?|eens?|ais|ois)$")


def promesses(sujet):
    """Les noms propres que l'accroche préparée promet (« de Delhi à Damas »), sans ceux du titre, les continents ni une simple comparaison."""
    from . import plan
    a = re.sub(r"\b(?:avant|après|comme|que) (?:[A-ZÀ-Ý][\wà-ÿ'’-]+ ?)+", "", str(sujet.get("accroche") or ""))
    return sorted(n for n in plan._noms(a) - plan._noms("x " + str(sujet.get("titre") or "")) - CONTINENTS if not PEUPLE.search(n) or n in ("calais", "beauvais"))


def nomme(f, nom):
    return bool(re.search(rf"\b{re.escape(nom)}\b", plat(f["fait"])))


def tenir_la_promesse(sujet, dossier, articles, journal=print, demander=None):
    """(01/01, Tamerlan : « de Delhi à Damas », et Delhi jamais racontée) Cherche le fait qui montre chaque nom de l'accroche.
    Un trajet promis (« de Delhi à Damas ») introuvable dans les sources : l'accroche est retirée (l'IA en écrira une autre) ; un simple décor
    (« un village du Tibre ») ne la retire pas. Renvoie le sujet à utiliser."""
    faits, accroche = de(dossier), str(sujet.get("accroche") or "")
    manque = [n for n in promesses(sujet) if not any(nomme(f, n) and f.get("annee") is not None for f in faits)]
    if not manque or not faits:
        return sujet
    if dossier.get("promesse_cherchee") != accroche:
        blocs, place = [], 9000
        for a in articles or []:
            ph = _phrases(a.get("texte"))
            for i, p in enumerate(ph):
                if any(re.search(rf"\b{re.escape(n)}\b", plat(p)) for n in manque) and place > 0:
                    blocs.append(f"[{a.get('titre') or ''}] " + " ".join(ph[max(0, i - 1):i + 2]))
                    place -= len(blocs[-1])
        if blocs:
            d, qui = (demander or ia.demander_json)(
                CONSIGNE, f"SUJET : {sujet.get('titre')}\nL'ACCROCHE DE LA VIDÉO : {accroche}\nIL MANQUE UN FAIT DATÉ POUR CHACUN DE CES NOMS, cité dans la phrase du fait : "
                f"{', '.join(manque)}\nARTICLES :\n" + "\n\n".join(dict.fromkeys(blocs)), temperature=0.1, max_tokens=3000, journal=lambda *a: None,
                grand=True, seulement_grands=True)
            neufs = []
            for x in (d.get("faits") if isinstance(d, dict) else None) or []:
                f, _ = _valable(x, articles)
                if f and f["annee"] is not None and any(nomme(f, n) for n in manque) and not redite(
                        f["fait"], [g["fait"] for g in faits + neufs if any(nomme(f, n) and nomme(g, n) for n in manque)], 0.75):      # prendre Delhi n'est pas prendre Damas
                    neufs.append(f)
            for f in juger(neufs, journal, (qui.split(":")[0],), demander):
                f["n"] = max(g["n"] for g in dossier["faits"]) + 1
                dossier["faits"].append(f)
                journal(f"  🤝 fait promis par l'accroche : {f['annee']} « {f['fait']} »")
        dossier["promesse_cherchee"] = accroche
        manque = [n for n in manque if not any(nomme(f, n) and f.get("annee") is not None for f in de(dossier))]
    trajet = plat(" ".join(" ".join(m) for m in re.findall(r"\bde l?['’]?([A-ZÀ-Ý][\wà-ÿ-]+) (?:à|jusqu'à) l?['’]?([A-ZÀ-Ý][\wà-ÿ-]+)", accroche)))
    manque = [n for n in manque if n in trajet]
    if not manque:
        return sujet
    journal(f"  🤝 accroche retirée, rien de prouvé sur {', '.join(manque)} : « {accroche} »")
    return dict(sujet, accroche="")


def preparer(sujet, articles, format_, journal=print, demander=None, dossier=None):
    """Liste des faits prouvés, numérotés à partir de 1. Lève AucuneIA si aucune IA n'a pu répondre une seule fois."""
    from . import gemma
    faits, prises, elargi, repondu, derniere, tour = [], set(), False, False, None, 0

    def garder(bruts, qui):
        neufs, refus = [], []
        for x in bruts:
            f, raison = _valable(x, articles)
            if not f:
                refus.append(raison)
            elif not redite(f["fait"], [g["fait"] for g in faits + neufs], 0.75):
                neufs.append(f)
        gardes = juger(neufs, journal, (qui.split(":")[0],), demander)
        faits.extend(gardes)
        journal(f"  🧱 faits prouvés ({qui}) : {len(gardes)} gardé(s), {len(refus)} refusé(s)"
                + (f" ({', '.join(sorted(set(refus))[:3])})" if refus else ""))
    if demander is None:                                  # (26/12) Gemma 4 d'abord, sans clé ni limite : le crédit des autres sert à écrire
        bruts = gemma.relever(sujet, articles, prises, journal)
        if bruts:
            garder(bruts, "gemma")
            repondu = bool(faits)
    while tour < TOURS and len(faits) < VOULU:
        if tour >= 2 and not elargi:
            elargi = True
            elargir(sujet, articles, journal, demander)
        tour += 1
        bloc = portion(sujet, articles, prises)
        if not bloc:
            if elargi:
                break
            continue
        demande = f"SUJET : {sujet.get('titre')}\n" + (f"PÉRIODE : {sujet['debut']} → {sujet.get('fin')}\n" if sujet.get("debut") is not None else "")
        if faits:
            demande += "FAITS DÉJÀ RELEVÉS (n'en redonne aucun) :\n" + "\n".join("- " + f["fait"] for f in faits) + "\n"
        try:
            d, qui = (demander or ia.demander_json)(CONSIGNE, demande + "\nARTICLES :\n" + bloc, temperature=0.1, max_tokens=7000,
                                                    journal=lambda *a: None, grand=True, seulement_grands=True)
        except ia.AucuneIA as e:
            derniere = e
            continue
        repondu = True
        garder((d.get("faits") if isinstance(d, dict) else None) or [], qui)
    if not repondu and derniere:
        raise derniere
    titre = str(sujet.get("titre") or "")
    if format_ == "histoire" and etapes(dossier):
        manque = marquer_les_etapes(faits, dossier, titre)
        bloc_ = passages_de(manque, articles) if manque else ""
        if bloc_:
            try:
                d, qui = (demander or ia.demander_json)(CONSIGNE, f"SUJET : {titre}\nIL MANQUE UN FAIT POUR CHACUNE DE CES ÉTAPES (un fait daté par étape, rien d'autre) :\n"
                                                        + "\n".join(f"- {an or ''} {t}" for an, t in manque) + "\nARTICLES :\n" + bloc_, temperature=0.1, max_tokens=3000,
                                                        journal=lambda *a: None, grand=True, seulement_grands=True)
                garder((d.get("faits") if isinstance(d, dict) else None) or [], qui)
                manque = marquer_les_etapes(faits, dossier, titre)
            except ia.AucuneIA:
                pass
        if manque:
            journal("  🧱 étape(s) sans fait prouvé : " + " ; ".join(t[:60] for _, t in manque))
    faits = accorder(choisir(faits, MAXIMUM), journal, demander)
    if format_ == "histoire":
        faits.sort(key=lambda f: (f["annee"] is None, f["annee"] or 0))
    for n, f in enumerate(faits, 1):
        f["n"] = n
    journal(f"  🧱 {len(faits)} faits prouvés pour écrire « {sujet.get('titre')} »" + ("" if len(faits) >= MINIMUM else " : peu, les pages entières sont données aussi"))
    return faits


# ------------------------------------------------------------------ 2. donner les faits à l'IA qui écrit et à celle qui vérifie
def de(dossier):
    return [f for f in (dossier or {}).get("faits") or [] if isinstance(f, dict) and f.get("fait")] if isinstance(dossier, dict) else []


def bloc(faits, preuves=True):
    return "\n".join(f"F{f['n']}{' (' + str(f['annee']) + ')' if f.get('annee') is not None else ''} : {f['fait']}"
                     + (f" — preuve : « {f['preuve'][:260]} »" if preuves else "") for f in faits)


def consigne_ecriture(format_):
    t = """RÈGLE DES FAITS PROUVÉS (la plus importante) : écris SEULEMENT avec les faits F1, F2… ci-dessous. Chaque phrase a un champ
"fait" : la liste des numéros des faits qu'elle utilise ([3] ou [3, 4]). Aucun chiffre, nom, date, cause ou conséquence qui ne soit
dans ces faits. Une phrase de liaison sans information précise, l'accroche ou la question peut avoir "fait": []. S'il manque une étape
du plan, raconte ce que les faits disent vraiment au lieu de l'inventer."""
    if format_ == "et_si":
        t += """
Le scénario se raconte à partir de ces faits : dis ce que le phénomène fait aujourd'hui, puis ce qui cesserait ou changerait par
conséquence directe, au conditionnel. Jamais un chiffre (température, durée, distance) que les faits ne donnent pas pour ce scénario.
Nomme clairement le phénomène dans chaque phrase (marée, rotation, axe, vent, océan, Soleil, atmosphère, volcan, séisme, plantes,
population, froid, courant marin…) : c'est lui qui est dessiné à l'écran."""
    return t


# ------------------------------------------------------------------ 3. chaque phrase a sa preuve
def numeros(p):
    v = p.get("fait")
    return [int(x) for x in re.findall(r"\d+", str(v))] if v not in (None, "", []) else []


def concrete(phrase):
    """La phrase affirme quelque chose de vérifiable (date, chiffre, nom), pas une simple liaison (« Mais personne ne voit venir… »)."""
    from . import protection
    return bool(protection.faits_de(phrase))


def rattacher(script):
    """Phrase sans numéro de fait : le robot retrouve lui-même le fait qu'elle raconte (mêmes mots, mêmes chiffres)."""
    faits = de(script.get("_dossier"))
    connus = {f["n"] for f in faits}
    for p in (script.get("phrases") or [])[:-1]:
        ns = [n for n in numeros(p) if n in connus]
        if not ns and faits:
            a = _racines(p.get("ecrit"))
            notes = [(len(a & _racines(f["fait"])) / max(1, min(len(a), len(_racines(f["fait"])))), f) for f in faits]
            note, f = max(notes, key=lambda x: x[0])
            if len(a) >= 3 and note >= 0.5 and not nombres_absents(p["ecrit"], f["fait"] + " " + f["contexte"]):
                ns = [f["n"]]
        p["fait"] = ns


def problemes(script):
    """Phrases concrètes sans fait, ou avec un chiffre que leur fait ne donne pas (même forme que `chronologie.problemes`)."""
    faits = {f["n"]: f for f in de(script.get("_dossier"))}
    if len(faits) < MINIMUM:
        return []
    rattacher(script)
    out = []
    ph = script.get("phrases") or []
    for i, p in enumerate(ph[:-1]):
        e = str(p.get("ecrit") or "")
        if (i == 0 and script.get("format") == "et_si") or not concrete(e):
            continue
        ns = numeros(p)
        if not ns:
            if i and re.search(r"\d", e):
                out.append(dict(phrase=i, code="sans_fait", grave=True, texte="aucun fait prouvé ne dit cela : raconte un fait de la liste F1, F2…"))
            continue
        manque = nombres_absents(e, " ".join(f"{faits[n]['fait']} {faits[n]['contexte']} {faits[n].get('annee') or ''}".replace("-", "") for n in ns))
        if manque:
            out.append(dict(phrase=i, code="hors_du_fait", grave=True,
                            texte=f"« {', '.join(manque[:3])} » n'est pas dans le fait F{ns[0]} : « {faits[ns[0]]['fait']} »"))
    for f in etapes_absentes(script)[:4]:                 # (27/12) une étape clé sautée : le récit entier est réécrit avec elle
        i = max(1, min(place_de(script, f), len(ph) - 2))
        out.append(dict(phrase=i, code="etape_absente", grave=True, texte=f"le récit saute une étape importante, raconte-la à sa place : F{f['n']} « {f['fait']} »"))
    return out


def etapes_absentes(script):
    """Les faits « étape » que le récit ne raconte pas (Magellan : ni le détroit, ni le Pacifique)."""
    L = [f for f in de(script.get("_dossier")) if "etape" in f]
    if script.get("format") != "histoire" or not L:
        return []
    E, sujet = etapes(script.get("_dossier")), str(script.get("sujet_titre") or script.get("titre") or "")
    ph = (script.get("phrases") or [])[1:-1]
    out = []
    for f in L:
        e = E[f["etape"]] if f["etape"] < len(E) else (f.get("annee"), f["fait"])
        dit = any(f["n"] in numeros(p) or _raconte(p.get("ecrit"), None, e, sujet) for p in ph)
        if not dit and not redite(f["fait"], [p.get("ecrit") for p in ph]):
            out.append(f)
    return out


def place_de(script, f):
    """La place d'un fait dans l'ordre du temps (année, puis mois et jour quand ils sont dits)."""
    from .chronologie import jour_de
    from .recit import annee_de
    ph = script["phrases"]
    if script.get("format") != "histoire" or f.get("annee") is None:
        return len(ph) - 1
    connus = {x["n"]: x for x in de(script.get("_dossier"))}
    moi, k = f.get("jour") or jour_de(f["fait"]), len(ph) - 1
    for j in range(2, len(ph) - 1):
        a = annee_de(ph[j])      # (31/12, Napoléon : Iéna, 14 octobre, ajoutée après le Blocus de novembre) le jour connu du fait, même s'il n'est pas dit
        jour = jour_de(ph[j].get("ecrit")) or next((connus[n].get("jour") for n in numeros(ph[j]) if n in connus), None)
        if a is not None and (a > f["annee"] or (a == f["annee"] and moi and jour and jour > moi)):
            k = j
            break
    return k


def _inserer(script, k, f):
    from . import commun, controle
    ph = script["phrases"]
    commun.inserer_phrase(script, k, dict(ecrit=f["fait"], voix=controle.nombres.dire_les_nombres(f["fait"]), ecran="", image=ph[0].get("image", ""),
                                          entite="", lieu=f.get("lieu") or "", personne="", annee=f["annee"], temps=ph[k - 1].get("temps") or 1,
                                          fait=[f["n"]], ajout=True))


def ajouter_les_etapes(script, duree, maxi, journal=print):
    """(27/12, Magellan : trop court, complété par une escale à Tenerife alors que le détroit manquait) sans IA : les étapes clés absentes
    entrent dans le récit, à leur date, tant que la vidéo ne devient pas trop longue."""
    n = 0
    for f in etapes_absentes(script):
        if f.get("annee") is None or n >= 4 or duree(script["phrases"] + [dict(ecrit=f["fait"], voix=f["fait"])]) > maxi:
            continue
        _inserer(script, place_de(script, f), f)
        journal(f"  🧱 étape importante oubliée, ajoutée : « {f['fait']} »")
        n += 1
    return n


def libres(script, i=None):
    """Faits prouvés que la vidéo ne raconte pas encore (et qui respectent l'ordre du temps à la place i)."""
    ph = script.get("phrases") or []
    autres = [p.get("ecrit") for k, p in enumerate(ph) if k != i]
    pris = {n for k, p in enumerate(ph) if k != i for n in numeros(p)}
    out = [f for f in de(script.get("_dossier")) if f["n"] not in pris and not redite(f["fait"], autres)]
    if i and script.get("format") == "histoire":
        from .recit import annee_de
        avant = [a for a in (annee_de(p) for p in ph[:i]) if a is not None]
        apres = [a for a in (annee_de(p) for p in ph[i + 1:]) if a is not None]
        out = [f for f in out if f["annee"] is not None and (not avant or f["annee"] >= max(avant)) and (not apres or f["annee"] <= min(apres))]
    return sorted(out, key=lambda f: -f["importance"])


def _poser(script, i, ecrit, fait):
    from . import regles
    p = script["phrases"][i]
    regles._changer(p, ecrit)
    p.update(fait=[fait["n"]], lieu=fait.get("lieu") or "", personne="", entite="", ecran="")
    if script.get("format") == "histoire" and i:
        p["annee"] = fait["annee"]


def conforme(ecrit, fait, script, i, articles):
    """La phrase proposée par l'IA ne dit rien de plus que son fait."""
    from . import chronologie as CH
    e = str(ecrit or "").strip()
    if not 5 <= len(e.split()) <= (12 if i == 0 else 22) or "?" in e or len(re.findall(r"[.!](?:\s|$)", re.sub(r"J\.-C\.", "JC", e))) > 1:
        return False
    if not CH.a_un_verbe(e) or (i == 0 and re.search(r"\b\d{3,4}\b", e)):
        return False
    source = f"{fait['fait']} {fait['contexte']} {abs(fait['annee']) if fait.get('annee') is not None else ''}"
    if nombres_absents(e, source) or noms_absents(e, [], source):
        return False
    return len(_racines(e) & _racines(source)) >= 2 and not redite(e, [p["ecrit"] for k, p in enumerate(script["phrases"]) if k != i])


def suspectes(script):
    """{n° de phrase: raison} : contredites ou absentes des sources, dites fausses par le vérificateur, ou sans fait prouvé."""
    ph = script.get("phrases") or []
    place = {p.get("ecrit"): i for i, p in enumerate(ph[:-1])}
    out = {}
    for f in problemes(script):
        if ph[f["phrase"]].get("ecrit") not in (script.get("_soutenues") or []):
            out[f["phrase"]] = f["texte"]
    for f in script.get("_absentes") or []:
        i = place.get(f.get("texte"))
        if i is not None and concrete(f["texte"]):
            out[i] = f"pas dans les sources ({f.get('raison', '')})"
    for f in script.get("_fautes") or []:
        i = place.get(f.get("texte"))
        if i is not None and f.get("type") in ("faux", "invente", "absurde") and f.get("texte") not in (script.get("_soutenues") or []):
            out[i] = f.get("explication", "")
    for f in script.get("_preuves") or []:
        i = place.get(f.get("texte"))
        if i is not None:
            out[i] = f"contredite par les sources ({f.get('raison', '')})"
    if script.get("format") == "et_si":
        out.pop(0, None)                                 # la question du titre
    return dict(sorted(out.items()))


def remplacer(script, i, journal=print, raison=""):
    """Dernière solution, SANS IA : la phrase i devient la phrase d'un fait prouvé pas encore dit. Vrai si c'est fait."""
    if not 0 < i < len(script["phrases"]) - 1:
        return False
    L = libres(script, i)
    if not L:
        return False
    avant = script["phrases"][i]["ecrit"]
    if script.get("format") == "et_si":                  # le fait le plus proche de ce que disait la phrase
        L.sort(key=lambda f: -len(_racines(avant) & _racines(f["fait"])))
    _poser(script, i, L[0]["fait"], L[0])
    journal(f"  🧱 phrase {i + 1} remplacée par un fait prouvé : « {avant[:80]} » → « {L[0]['fait']} »" + (f" ({raison[:80]})" if raison else ""))
    return True


def garantir(script, articles, journal=print, demander=None):
    """Chaque phrase douteuse devient une phrase prouvée. Renvoie le nombre de phrases changées."""
    if len(de(script.get("_dossier"))) < 3:
        return 0
    mauvaises = suspectes(script)
    if not mauvaises:
        journal("  🧱 toutes les phrases sont prouvées par les sources")
        return 0
    ph, choix = script["phrases"], {}
    for i in mauvaises:
        choix[i] = libres(script, i)[:8]
    reponses = {}
    demandees = [i for i in mauvaises if choix[i]]
    if demandees:
        texte = f"SUJET : {script.get('titre')}\n\nTEXTE DE LA VIDÉO :\n" + "\n".join(f"{k}. {p['ecrit']}" for k, p in enumerate(ph)) + "\n\nÀ REMPLACER :\n"
        texte += "\n\n".join(f"PHRASE {i} ({mauvaises[i][:140]})\nFAITS POSSIBLES :\n{bloc(choix[i])}" for i in demandees)
        try:
            d, _ = (demander or ia.demander_json)(CONSIGNE_REMPLACER, texte, temperature=0.3, max_tokens=2500, journal=lambda *a: None, grand=True)
            reponses = {int(x["n"]): x for x in d.get("phrases") or [] if isinstance(x, dict) and str(x.get("n")).isdigit()}
        except Exception as e:
            journal(f"  🧱 réécriture par l'IA impossible ({str(e)[:60]}) : le robot met lui-même un fait prouvé")
    n, anciens = 0, {i: ph[i]["ecrit"] for i in mauvaises}
    for i in mauvaises:
        x = reponses.get(i) or {}
        num = (re.findall(r"\d+", str(x.get("fait"))) or ["0"])[0]
        fait = next((f for f in libres(script, i) if str(f["n"]) == num), None)
        ecrit = re.sub(r"\s+", " ", str(x.get("ecrit") or "")).strip()
        if ecrit and ecrit[-1] not in ".!":
            ecrit += "."
        if fait and conforme(ecrit, fait, script, i, articles):
            journal(f"  🧱 phrase {i + 1} réécrite d'après un fait prouvé : « {ph[i]['ecrit'][:80]} » → « {ecrit} »")
            _poser(script, i, ecrit, fait)
            n += 1
        elif remplacer(script, i, journal, mauvaises[i]):
            n += 1
        else:
            journal(f"  🧱 phrase {i + 1} : aucun fait libre pour la remplacer (« {ph[i]['ecrit'][:80]} »)")
    partis = [a[:90] for i, a in anciens.items() if ph[i]["ecrit"] != a]      # leurs avis ne concernent plus la vidéo
    script["_avis_texte"] = [a for a in script.get("_avis_texte") or [] if not any(p in a for p in partis)]
    return n


def allonger(script, duree, voulue, journal=print):
    """Texte encore trop court après les essais avec l'IA : des faits prouvés sont insérés à leur place, sans IA."""
    n = 0
    while duree(script["phrases"]) < voulue and n < 5:
        ph = script["phrases"]
        from . import plan as PL                         # jamais un événement que le plan a écarté comme une redite
        dits = PL.faits_du_plan(script.get("_dossier"))
        L = [f for f in libres(script) if not any(PL._meme_evenement(f, g, script.get("titre") or "") for g in dits)
             and (script.get("format") != "histoire" or f["annee"] is not None and not PL.hors_recit(f))]
        if not L:
            break
        if script.get("format") == "histoire" and dits:  # (28/12, Napoléon : les Cent-Jours après Waterloo) d'abord ceux dont la place est sûre
            ajoutes = {n for p in ph if p.get("ajout") for n in numeros(p)}
            L = PL.completer(L, dits + [g for g in de(script.get("_dossier")) if g["n"] in ajoutes], script.get("titre") or "", 99) or (L if duree(ph) < voulue - 5 else [])
            if not L:                                    # (02/01, Mongols) « L'unification des Mongols a eu lieu en 1206 » redisait la phrase d'avant
                break
        f = L[0]
        k = place_de(script, f)
        if script.get("format") != "histoire" and len(ph) > 4:
            k = max(2, min(len(ph) - 1, max(range(1, len(ph) - 1), key=lambda j: len(_racines(ph[j]["ecrit"]) & _racines(f["fait"]))) + 1))
        _inserer(script, k, f)
        journal(f"  🧱 fait prouvé ajouté : « {f['fait']} »")
        n += 1
    return n


def sans_ajout_redit(script, duree, voulue, journal=print):
    """(27/12, Magellan : « Seul le Victoria revient en Espagne. » juste après « Elcano ramène enfin le navire Victoria ») une phrase ajoutée
    pour la durée dont tous les faits sont déjà racontés est retirée, si la vidéo reste assez longue."""
    from . import commun
    n = 0
    for i in range(len(script["phrases"]) - 2, 0, -1):
        ph = script["phrases"]
        a = numeros(ph[i]) if ph[i].get("ajout") else []
        if a and all(any(x in numeros(q) for j, q in enumerate(ph) if j != i) for x in a) and duree(ph[:i] + ph[i + 1:]) >= voulue:
            journal(f"  ✂️ phrase ajoutée déjà dite, retirée : « {ph[i]['ecrit']} »")
            commun.retirer_phrase(script, i)
            n += 1
    return n


def pour_ajout(script):
    """Les faits pas encore dits, présentés comme un article (pour l'IA qui allonge un texte trop court)."""
    L = libres(script)
    return [dict(media="Faits prouvés", titre=script.get("titre") or "", texte="\n".join(f"{f['fait']} ({f['preuve']})" for f in L))] if len(L) >= 3 else []
