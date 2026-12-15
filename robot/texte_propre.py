"""Texte propre avant la voix (06/12, analyse de la vidéo Nvidia r5, 100/100 mais pleine de défauts visibles ; l'auteur : « il
faut que les erreurs que l'on voit ne se répètent plus pour les futures vidéos »).

Appliqué à l'étape « texte » de CHAQUE vidéo, après `coherence.decouper` (principal.fabriquer) :
1. REDITES : un même fait dit deux fois (« il admet sous serment que des puces ont été détournées » puis « Huang a reconnu sous
   serment des détournements de puces ») ; racines des mots + synonymes (admet = reconnaît = avoue), et une grande IA pour
   les cas douteux. La phrase la moins riche part (jamais l'accroche ni la question).
2. CITATIONS : une citation en ANGLAIS est traduite en français (grande IA, mêmes idées, aucun chiffre ni nom nouveau) ;
   « – Sen. » + « Catherine Cortez Masto. » (citation coupée sur l'abréviation) → « », selon Catherine Cortez Masto. »
3. VIE PRIVÉE : une phrase sur la vie privée d'une personne (liaison, santé, orientation, grossesse, addiction, divorce,
   suicide) n'est gardée que si DEUX articles au moins en parlent ; sinon elle est retirée.
4. REMPLISSAGE : phrase sans verbe de 8 mots au plus, sans chiffre ni nom nouveau (« Un délai suspect après l'audition. »,
   « Un montant colossal sous contrôle américain. ») → retirée.
5. DATES : « Mardi 1 décembre » → « Mardi 1er décembre » ; « le deux décembre » → « le 2 décembre ».
Les phrases retirées sont remplacées par des FAITS des articles si la vidéo devient trop courte (revérifiés par une 2e IA)."""
import re
import unicodedata

from . import ia

# ---------------------------------------------------------------------------------------------------------- outils
STOP = set("avec pour dans sous vers chez sans plus moins mais donc comme cette ces son sa ses leur leurs elle elles ils lui "
           "aussi encore tout tous toute toutes être avoir fait faire dont quand alors très bien même après avant entre "
           "contre selon depuis pendant".split())
# même idée, autre mot (« admet » = « reconnaît » = « avoue »)
SYNONYMES = {"admet": "aveu", "admis": "aveu", "admit": "aveu", "recon": "aveu", "avoue": "aveu", "avoua": "aveu",
             "aveux": "aveu", "confe": "aveu", "dérou": "détou", "détou": "détou", "contr": "contr", "fraud": "détou"}


def plat(t):
    return re.sub(r"\s+", " ", str(t or "").replace("’", "'").lower()).strip()


def sans_accent(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if unicodedata.category(c) != "Mn")


# (06/12, Nvidia r6 : « introduites en CONTREBANDE » puis « DÉTOURNÉES vers la Chine » : même fait, non vu) : mots entiers
MOTS_SYNONYMES = {"contrebande": "détou", "clandestinement": "détou", "illégalement": "détou", "smuggled": "détou",
                  "smuggling": "détou", "acheminées": "détou", "acheminés": "détou", "trafic": "détou"}


def racines(t):
    """Racines de 5 lettres des mots porteurs de sens (4 lettres et plus), synonymes ramenés à une même racine ; nombres
    gardés tels quels."""
    out = set()
    for m in re.findall(r"[a-zà-ÿ0-9]{4,}", plat(t)):
        if m in STOP:
            continue
        if m in MOTS_SYNONYMES:
            out.add(MOTS_SYNONYMES[m]); continue
        r = m if m.isdigit() else m[:5]
        out.add(SYNONYMES.get(r, r))
    return out


def _duree_ok(script, sans, duree_min):
    from . import controle
    reste = [q for k, q in enumerate(script.get("phrases") or []) if k not in sans]
    return controle.duree_estimee(reste) >= duree_min


# ------------------------------------------------------------------------------------------------------- 1. redites
CONSIGNE_REDITE = """Voici deux phrases d'une même vidéo d'actualité. La phrase B raconte-t-elle le MÊME fait que la phrase A
(même action, même personne, même chose), même avec d'autres mots ? Un détail nouveau mais secondaire (« contrairement à ses
déclarations de 2025 ») ne fait pas un fait nouveau. Réponds uniquement en JSON : {"meme_fait": true|false, "plus_riche":
"A"|"B"}"""


def redites(script, journal=print):
    """Paires de phrases qui disent le même fait : [(garder, retirer)]. Jamais l'accroche (0) ni la question (dernière)."""
    ph = script.get("phrases") or []
    out, retirees = [], set()
    for j in range(2, len(ph) - 1):
        if j in retirees:
            continue
        rj = racines(ph[j].get("ecrit"))
        for i in range(0, j):                          # (06/12, r6) l'accroche aussi peut être redite plus loin
            if i in retirees or len(rj) < 3:
                continue
            ri = racines(ph[i].get("ecrit"))
            if len(ri) < 3:
                continue
            commun = ri & rj
            part = len(commun) / min(len(ri), len(rj))
            if len(commun) < 3 or part < 0.4:
                continue
            # l'accroche annonce un fait que la suite DÉVELOPPE (r5 : « Huang a reconnu sous serment… contrairement à ses
            # déclarations ») : redite seulement si la phrase d'après n'apporte presque rien de plus (r6 : phrase 13)
            if i == 0 and len(commun) / len(rj) < 0.5:
                continue
            meme, riche = part >= 0.6, ("A" if len(ri) >= len(rj) else "B")
            if not meme:                               # cas douteux : une grande IA tranche
                try:
                    d, _ = ia.demander_json(CONSIGNE_REDITE, f"A : {ph[i].get('ecrit')}\nB : {ph[j].get('ecrit')}",
                                            temperature=0.1, max_tokens=80, journal=lambda *a: None, grand=True)
                    meme = d.get("meme_fait") is True
                    riche = "B" if str(d.get("plus_riche") or "").upper() == "B" else "A"
                except Exception:
                    meme = False
            if meme:
                garder, retirer = (i, j) if riche == "A" or i == 0 else (j, i)   # jamais l'accroche retirée
                out.append((garder, retirer)); retirees.add(retirer)
                if retirer == j:
                    break
    return out


def sans_redites(script, journal=print, duree_min=62.0, articles=None):
    from . import commun
    paires = redites(script, journal)
    from . import protection
    n = 0
    for garder, retirer in sorted(paires, key=lambda p: -p[1]):
        ph = script["phrases"]
        if not protection.peut_retirer(script, retirer, "redite", f"redit la phrase {garder + 1}", articles, journal):
            continue
        journal(f"  📏 texte propre : redite retirée (« {str(ph[retirer].get('ecrit'))[:60]} » redit la phrase {garder})")
        commun.retirer_phrase(script, retirer); n += 1
    return n


# ------------------------------------------------------------------------------------------------------ 2. citations
ANGLAIS = set("the a an of to and is are was were your you our their his her its it this that be been being have has had not "
              "with for on in at by from will would could should can do does did today into coming serious doubt we they "
              "what who how why all no yes my me i us them there here than then just about very".split())
FRANCAIS = set("le la les de des du un une et est sont que qui pas pour dans sur avec nous vous je tu il elle ce cette au aux "
               "mais ou ne se on".split())
CITATION = re.compile(r"[«“\"]\s*([^«»“”\"]{8,400}?)\s*[»”\"]")
ATTRIBUTION = re.compile(r"\s*[–—-]\s*(?:(?:Sen|Rep|Gov|Sgt|Lt|Col|Gen|Mr|Mrs|Ms|Dr|Pres|Amb|Sec)\.?|sénat(?:eur|rice)|"
                         r"représentante?|gouverneure?)?\s*$", re.I)


def en_anglais(citation):
    mots = re.findall(r"[a-zA-Z']+", citation.lower())
    if len(mots) < 3:
        return False
    en = sum(m in ANGLAIS for m in mots)
    fr = sum(m in FRANCAIS for m in mots)
    return en >= 2 and en > 2 * fr and not re.search(r"[éèêàùçâîôû]", citation)


CONSIGNE_TRADUIRE = """Traduis en français cette citation tirée d'une vidéo d'actualité (fidèlement, naturellement, au plus
près du sens ; sans rien ajouter, sans chiffre ni nom nouveau, 25 mots au plus). Réponds uniquement en JSON :
{"traduction": ""}"""


def noms_seuls(t):
    """« Catherine Cortez Masto. » : 2 à 5 mots, tous avec une majuscule, sans verbe ni ponctuation forte."""
    mots = re.findall(r"[\wÀ-ÿ'’.-]+", str(t or "").strip().rstrip("."))
    return 2 <= len(mots) <= 5 and all(m[:1].isupper() for m in mots) and not re.search(r"[!?:«»]", str(t))


def attributions(script, journal=print):
    """« « … » – Sen. » + « Catherine Cortez Masto. » → « « … », selon Catherine Cortez Masto. » ; « – Sen. Nom » au milieu
    d'une phrase → « , selon Nom »."""
    from . import commun
    ph = script.get("phrases") or []
    n, i = 0, 0
    while i < len(ph) - 1:
        e = ph[i].get("ecrit") or ""
        suivante = ph[i + 1].get("ecrit") or ""
        if ATTRIBUTION.search(e) and re.search(r"[»”\"]", e) and i + 1 < len(ph) - 1 and noms_seuls(suivante):
            nom = suivante.strip().rstrip(".")
            nouveau = ATTRIBUTION.sub("", e).rstrip(" .,") + f", selon {nom}."
            ph[i]["ecrit"] = ph[i]["voix"] = nouveau
            ph[i].pop("duree", None); ph[i].pop("mots", None)
            commun.retirer_phrase(script, i + 1); ph = script["phrases"]
            journal(f"  📏 texte propre : citation recollée à son auteur (« {nouveau[-50:]} »)")
            n += 1
            continue
        u = re.sub(r"([»”\"])\s*[–—-]\s*(?:(?:Sen|Rep|Gov|Mr|Mrs|Ms|Dr)\b\.?\s*)?(?=[A-ZÀ-Ý])", r"\1, selon ", e)
        if u != e:
            ph[i]["ecrit"] = ph[i]["voix"] = u; n += 1
        i += 1
    return n


def citation_complete(cit, articles):
    """(06/12, Nvidia r6 : citation de Tim Scott coupée par l'IA, « …or the cover-up crew » perdu) : la citation telle
    qu'elle est ENTIÈRE dans un article, entre ses guillemets ; sinon la citation telle quelle."""
    c = re.sub(r"\s+", " ", str(cit or "")).strip(" .,…")
    if len(c.split()) < 3:
        return cit
    for a in articles or []:
        t = re.sub(r"\s+", " ", str(a.get("texte") or ""))
        k = t.lower().find(c.lower())
        if k < 0:
            continue
        debut = max(t.rfind(q, max(0, k - 400), k + 1) for q in "“\"«")
        fins = [f for f in (t.find(q, k + len(c)) for q in "”\"»") if 0 <= f <= k + len(c) + 400]
        if debut < 0 or not fins:
            continue
        entiere = t[debut + 1:min(fins)].strip(" ,")
        if len(c) < len(entiere) <= 3 * len(c) + 200 and c.lower() in entiere.lower():
            return entiere
    return cit


def citations_en_francais(script, journal=print, articles=None):
    """Chaque citation en anglais est traduite en français par une grande IA ; impossible = phrase notée dans
    `script["_citations_anglaises"]` (règle « citation_anglaise » : réécrite par la réparation)."""
    restent = []
    n = 0
    for i, p in enumerate(script.get("phrases") or []):
        for m in list(CITATION.finditer(p.get("ecrit") or "")):
            cit = m.group(1)
            if not en_anglais(cit):
                continue
            entiere = citation_complete(cit, articles)
            if entiere != cit:
                journal(f"  📏 texte propre : citation complétée d'après l'article (« …{entiere[-40:]} »)")
                cit = entiere
            trad = ""
            try:
                d, _ = ia.demander_json(CONSIGNE_TRADUIRE, cit, temperature=0.2, max_tokens=200,
                                        journal=lambda *a: None, grand=True)
                trad = str(d.get("traduction") or "").strip().strip("«»“”\" ")
            except Exception:
                pass
            nouveaux = set(re.findall(r"\d+", trad)) - set(re.findall(r"\d+", cit))
            if not trad or en_anglais(trad) or nouveaux or len(trad.split()) > 2 * len(cit.split()) + 6:
                restent.append(i)
                continue
            for k in ("ecrit", "voix"):
                t = p.get(k) or ""
                p[k] = t.replace(m.group(0), f"« {trad} »") if m.group(0) in t else t.replace(cit, trad)
            p.pop("duree", None); p.pop("mots", None)
            journal(f"  📏 texte propre : citation traduite (« {cit[:40]} » → « {trad[:40]} »)")
            n += 1
    script["_citations_anglaises"] = sorted(set(restent))
    if restent:
        journal(f"  ⚠️ citation(s) encore en anglais (phrases {', '.join(map(str, sorted(set(restent))))}) : à réécrire")
    return n


def citations_anglaises(script):
    """Phrases (numéros) qui portent encore une citation en anglais (contrôle des règles)."""
    return [i for i, p in enumerate(script.get("phrases") or [])
            if any(en_anglais(m.group(1)) for m in CITATION.finditer(p.get("ecrit") or ""))]


# ---------------------------------------------------------------------------------------------------- 3. vie privée
# (motif qui REPÈRE la phrase en français, motif qui CONFIRME dans un article français ou anglais)
VIE_PRIVEE = {
    "liaison": (r"adult[èe]r|extra-?conjugal|ma[îi]tresse|\bamante?\b|infid[èe]l|liaison (?:extra|amoureuse|secr[èe]te)|tromp\w* (?:sa|son) (?:femme|mari|[ée]pou)",
                r"adult[èe]r|extra-?conjugal|ma[îi]tresse|\bamante?\b|infid[èe]l|\bliaison\b|extramarital|\baffair\b|mistress|cheated on|infidel"),
    "sante": (r"(?:souffr\w*|atteinte?|diagnostiqu\w*|soign\w* pour|son|sa) (?:\w+ ){0,2}(?:cancer|maladie|s[ée]ropositi|sida|d[ée]pression|alzheimer|parkinson|tumeur|burn-?out)",
              r"cancer|maladie|malade|s[ée]ropositi|\bvih\b|sida|d[ée]pression|alzheimer|parkinson|tumeur|burn-?out|illness|disease|\bhiv\b|depression|tumou?r"),
    "orientation": (r"homosexu|\bgay\b|lesbienne|bisexu|transgenre|coming.out",
                    r"homosexu|\bgay\b|lesbi|bisexu|transgen|coming.out|came out"),
    "grossesse": (r"\benceinte\b|fausse couche|avortement|sa grossesse",
                  r"enceinte|grossesse|fausse couche|avortement|pregnan|miscarriage|abortion"),
    "addiction": (r"alcoolique|alcoolisme|toxicoman|(?:sa|son) (?:addiction|d[ée]pendance)|accro (?:à|aux) (?:la drogue|l'alcool)",
                  r"alcool|toxicoman|addiction|d[ée]pendance|alcoholi|addict"),
    "divorce": (r"\bdivorc|s[ée]par[ée]e? de (?:sa femme|son mari|son [ée]pou)",
                r"divorc|s[ée]par[ée]|separat"),
    "suicide": (r"suicid", r"suicid"),
}


def vie_privee(script, articles):
    """Phrases sur la vie privée NON confirmées par deux articles au moins : [(phrase, sujet)].
    (12/12) Niche « L'Histoire en cartes » : des personnages morts depuis des siècles, racontés par l'encyclopédie ; la
    santé de Louis XIV ou la mort de Cléopâtre ne sont pas de la vie privée."""
    if script.get("format") == "histoire":
        return []
    textes = {}
    for a in articles or []:
        cle = str(a.get("media") or a.get("source") or a.get("url") or len(textes))
        textes[cle] = textes.get(cle, "") + " " + plat(f"{a.get('titre', '')} {a.get('texte', '')}")
    out = []
    for i, p in enumerate((script.get("phrases") or [])[:-1]):
        e = plat(p.get("ecrit"))
        for nom, (repere, confirme) in VIE_PRIVEE.items():
            if re.search(repere, e) and sum(1 for t in textes.values() if re.search(confirme, t)) < 2:
                out.append((i, nom))
                break
    return out


def sans_vie_privee_douteuse(script, articles, journal=print):
    from . import commun
    douteuses = vie_privee(script, articles)
    for i, nom in sorted(douteuses, reverse=True):
        if i == 0:
            continue
        journal(f"  📏 texte propre : vie privée ({nom}) confirmée par moins de 2 articles, phrase retirée "
                f"(« {str(script['phrases'][i].get('ecrit'))[:60]} »)")
        commun.retirer_phrase(script, i)
    return len(douteuses)


# ---------------------------------------------------------------------------------------------------- 4. remplissage
DETERMINANTS = {"un", "une", "le", "la", "les", "des", "du", "ce", "cet", "cette", "ces", "quel", "quelle", "encore", "toujours",
                "de", "l'", "d'", "son", "sa", "ses"}
PREPOSITIONS = {"sous", "sur", "après", "avant", "avec", "dans", "pour", "par", "vers", "chez", "entre", "sans", "contre", "à", "au",
                "aux", "en", "et", "ou", "très", "plus", "moins", "si"}
VERBES = re.compile(r"\b(?:est|sont|a|ont|était|étaient|avait|avaient|sera|seront|fut|va|vont|fait|font|dit|disent|peut|"
                    r"peuvent|doit|doivent|reste|restent|devient|semble|sert|servent|vient|arrive|tombe|coûte|montre|change|"
                    r"compte|touche|concerne|vise|pèse|dure|signe|marque|explique|confirme|annonce|révèle|cible|bloque|"
                    r"menace|risque|attend|suit|prend|met|tient|passe|donne|demande|accuse|refuse|admet|avoue)\b|"
                    r"\b[a-zà-ÿ]{3,}(?:ent|ait|aient|ons|ez|èrent|ira|era|ront)\b|\b[a-zà-ÿ]{3,}(?:é|ée|és|ées)\b|\b(?:il|elle|on|ils|elles|c'|ça|je|tu|nous)\b")


def remplissage(t, autres=""):
    """Phrase de remplissage : sans verbe, 8 mots au plus, commence par un déterminant, sans chiffre, et sans nom propre
    que le reste du texte ne dit pas."""
    e = plat(t).rstrip(".!")
    mots = e.split()
    if not mots or len(mots) > 8 or mots[0] not in DETERMINANTS or re.search(r"\d|\?|\bqu(?:e|i|')", e) or VERBES.search(e):
        return False
    # un mot en -e / -es / -ent juste après un nom (pas après une préposition ni un déterminant) est sans doute un verbe :
    # « Le robot fonctionne », « Le robot vérifie… » ; « sous contrôle américain » n'en a pas
    for k in range(2, len(mots)):
        if re.search(r"[a-zà-ÿ]{2,}(?:e|es|ent)$", mots[k]) and mots[k - 1] not in DETERMINANTS | PREPOSITIONS:
            return False
    noms = re.findall(r"\b[A-ZÀ-Ý][\w'-]+", str(t))[1:]
    return all(n.lower() in plat(autres) for n in noms)


def sans_remplissage(script, journal=print):
    from . import commun, protection
    ph = script.get("phrases") or []
    n = 0
    for i in range(len(ph) - 2, 0, -1):
        autres = " ".join(q.get("ecrit") or "" for k, q in enumerate(ph) if k != i)
        if remplissage(ph[i].get("ecrit"), autres) and protection.peut_retirer(script, i, "remplissage", "phrase sans verbe ni fait"):
            journal(f"  📏 texte propre : phrase de remplissage retirée (« {ph[i].get('ecrit')} »)")
            commun.retirer_phrase(script, i); ph = script["phrases"]; n += 1
    return n


# -------------------------------------------------------------------------------------------------------- 5. dates
MOIS = "janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre"
JOURS_LETTRES = {"premier": "1er", "deux": "2", "trois": "3", "quatre": "4", "cinq": "5", "six": "6", "sept": "7", "huit": "8",
                 "neuf": "9", "dix": "10", "onze": "11", "douze": "12", "treize": "13", "quatorze": "14", "quinze": "15",
                 "seize": "16", "dix-sept": "17", "dix-huit": "18", "dix-neuf": "19", "vingt": "20", "vingt et un": "21",
                 "vingt-et-un": "21", "vingt-deux": "22", "vingt-trois": "23", "vingt-quatre": "24", "vingt-cinq": "25",
                 "vingt-six": "26", "vingt-sept": "27", "vingt-huit": "28", "vingt-neuf": "29", "trente": "30",
                 "trente et un": "31", "trente-et-un": "31"}


def dates_propres(script, journal=print):
    """« 1 décembre » → « 1er décembre » ; « le deux décembre » → « le 2 décembre » (texte ÉCRIT : la voix lit les chiffres)."""
    n = 0
    lettres = "|".join(sorted(map(re.escape, JOURS_LETTRES), key=len, reverse=True))
    for p in script.get("phrases") or []:
        for k in ("ecrit", "voix"):
            t = p.get(k) or ""
            u = re.sub(rf"\b1\s+({MOIS})\b", r"1er \1", t, flags=re.I)
            u = re.sub(rf"\b({lettres})\s+({MOIS})\b", lambda m: f"{JOURS_LETTRES[m.group(1).lower()]} {m.group(2)}", u, flags=re.I)
            if u != t:
                p[k] = u; n += k == "ecrit"
    if n:
        journal(f"  📏 texte propre : {n} date(s) écrite(s) en chiffres (« 1er décembre »)")
    return n


# ---------------------------------------------------------------------------------------------------- hashtags
def mots_connus():
    try:
        from . import phonetique
        _, mots = phonetique.charger()
        return {sans_accent(m).lower() for m in mots if len(m) >= 2}
    except Exception:
        return set()


COURANTS = {"actu", "actualite", "buzz", "insolite", "info", "infos", "news", "monde", "france", "tech", "ia", "usa", "justice",
            "politique", "economie", "science", "sport", "faits", "divers", "meteo", "sante", "animaux", "record", "chine",
            "europe", "international", "alerte", "urgent", "enquete", "scandale", "histoire", "incroyable", "video"}


def hashtag_valable(h, permis, dico):
    """Un hashtag se découpe en morceaux connus : mots du sujet (titre, texte, noms propres), mots courants des hashtags, ou
    mots du dictionnaire dont la racine est dans le texte (« auditionsenat » = audition + sénat). « souponsexterieures »
    (« soupçons » mal écrit, « extérieures » jamais dit) ne passe pas. Sans dictionnaire : toujours valable."""
    if not dico:
        return True
    mot = sans_accent(h.lstrip("#")).lower()
    racines_ = {m[:5] for m in permis if len(m) >= 4}

    def connu(x):
        return x in permis or x in COURANTS or x.isdigit() or (len(x) >= 4 and x in dico and x[:5] in racines_)
    ok = [True] + [False] * len(mot)
    for j in range(1, len(mot) + 1):
        for i in range(max(0, j - 25), j):
            if ok[i] and (j - i >= 2 or mot[i:j].isdigit()) and connu(mot[i:j]):
                ok[j] = True; break
    return ok[-1]


def nos_hashtags(script=None):
    """Hashtags de la CHAÎNE (séries « #vraioufauxduvendredi », « #lechiffredulundi », hashtags fixes des réglages) : choisis
    par nous, jamais jugés « mal écrits » (11/12 : Netanyahou et « Le chiffre fou » refaites 3 fois chacune pour ça)."""
    out = set()
    try:
        from .publication_auto import SERIES
        out |= {t for _, _, t in SERIES.values()}
    except Exception:
        pass
    try:
        from .commun import reglages
        out |= {str(h).lstrip("#") for h in (reglages().get("hashtags") or {}).get("fixes") or []}
        from .ecrire import HASHTAGS_NICHES
        out |= {h for v in HASHTAGS_NICHES.values() for h in v}
    except Exception:
        pass
    if script and script.get("serie_hashtag"):
        out.add(str(script["serie_hashtag"]).lstrip("#"))
    return {sans_accent(h).lower() for h in out if h}


def hashtags_propres(hashtags, script, journal=print, dico=None):
    """Retire les hashtags mal écrits (mots inventés ou fautes) ; les mots du titre et du texte (noms propres) sont permis."""
    dico = mots_connus() if dico is None else dico
    if sum(len(str(p.get("ecrit") or "").split()) for p in script.get("phrases") or []) < 40:
        return list(hashtags or [])                    # pas assez de texte pour juger
    texte = " ".join([str(script.get("titre") or ""), str(script.get("sujet_titre") or "")]
                     + [str(p.get("ecrit") or "") for p in script.get("phrases") or []])
    permis = {sans_accent(m).lower() for m in re.findall(r"[\wÀ-ÿ]{2,}", texte)}
    from .defauts import hashtag_accusateur             # (06/12, r6 : « #nvidiaespionnage » accuse l'entreprise)
    nos = nos_hashtags(script)                          # (11/12) nos propres hashtags ne sont jamais « mal écrits »
    garde = [h for h in hashtags or [] if sans_accent(str(h).lstrip("#")).lower() in nos
             or (hashtag_valable(h, permis, dico) and not hashtag_accusateur(h))]
    retires = [h for h in hashtags or [] if h not in garde]
    if retires:
        journal(f"  📏 texte propre : hashtag(s) mal écrit(s) retiré(s) : {' '.join(retires)}")
    return garde


# -------------------------------------------------------------------------------------------------------- tout
def appliquer(script, articles=None, journal=print, duree_min=62.0):
    """Toutes les corrections, puis des faits des articles si la vidéo est devenue trop courte. Renvoie le nombre de
    corrections."""
    from . import controle
    from .coherence import ANGLICISMES
    n = dates_propres(script, journal)
    for k in ("titre", "description", "question", "accroche"):      # (« Un scandale de chips IA » dans la description)
        v = script.get(k)
        if isinstance(v, str):
            u = v
            for motif, rempl in ANGLICISMES:
                u = re.sub(motif, rempl, u, flags=re.I)
            if u != v:
                script[k] = u; n += 1
    n += attributions(script, journal)
    n += citations_en_francais(script, journal, articles)
    retirees = sans_redites(script, journal, duree_min, articles)
    retirees += sans_vie_privee_douteuse(script, articles, journal) if articles else 0
    retirees += sans_remplissage(script, journal)
    n += retirees
    if retirees and articles and controle.duree_estimee(script.get("phrases") or []) < duree_min:
        try:                                            # trop court : des FAITS des articles, revérifiés par une 2e IA
            from . import ecrire
            avant = {id(p) for p in script["phrases"]}
            controle.controle_texte_ajout(script, articles, journal)
            nouvelles = [k for k, p in enumerate(script["phrases"]) if id(p) not in avant]
            if nouvelles:
                ecrire.verifier(script, articles, journal, seulement=nouvelles)
                journal(f"  📏 texte propre : {len(nouvelles)} phrase(s) de faits ajoutée(s) à la place")
                sans_redites(script, journal, duree_min)
                dates_propres(script, journal)
        except Exception as ex:
            journal(f"  texte propre : texte non rallongé ({str(ex)[:60]})")
    return n
