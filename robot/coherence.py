"""COHÉRENCE DE L'HISTOIRE (29/11, l'auteur après Gizeh r10 : « plus on a fait de corrections, plus la cohérence et l'histoire
des événements sont de moins en moins bonnes » ; « que ce régressement ne se reproduise plus sur les futures vidéos »).

Constat : chaque correction réglait UN défaut, mais rien ne vérifiait que la vidéo racontait toujours la MÊME histoire que son
texte. r10 : le bus percutait le camion (le texte : un conducteur de voiture), le bus ne brûlait pas (« les flammes atteignent
des bus »), la voiture coupable roulait à la fin, les ambulances / le bulldozer / la police jamais vus quand on en parle,
un plan de 38 s, aucune épingle sur la carte, aucun chiffre du bilan, 3 questions, « le bilan s'aligne à 31 morts ».

Ce fichier est le dernier mot sur la cohérence, quel que soit le chemin qui a fabriqué la scène (modèle fixe, scénario de
l'IA, IA réalisatrice, critique, règles physiques) :
- `corriger_texte(script)` : avant la voix (une seule question, à la fin ; tournures fautives connues) ;
- `corriger(script)` : sur la reconstitution, AVANT les règles physiques (qui percute = celui que le texte nomme, ce que le
  texte dit brûler brûle, renforts quand le texte en compte plusieurs, la caméra va sur ce dont on parle, chiffres du bilan
  affichés) ;
- `examiner(sb, script)` : sur le storyboard final ; tout écart restant est un problème GRAVE (jamais 100/100).
Le rejeu de Gizeh (tests/test_coherence.py, données réelles de la r10) refait ces contrôles à CHAQUE changement du code :
une régression est vue avant d'arriver sur une vraie vidéo.

CAUSES de la régression corrigées (29/11, voir en bas du fichier) : `contrat` (fiche des faits tirée du texte), `garde` (chaque
correction vérifiée, annulée si elle fait perdre un fait), `note` (jamais moins fidèle que la version précédente),
`faits_du_texte` (un texte refait ne perd aucun fait), rejeux sur 5 familles d'événements + 300 corrections au hasard.
"""
import copy
import re

VEHICULES = ("voiture", "camion", "citerne", "bus", "moto", "camionnette", "taxi", "police", "ambulance", "pompiers", "bulldozer")
# qui percute, d'après les mots de la phrase qui raconte le choc (le 1er trouvé l'emporte)
QUI_PERCUTE = (("voiture", r"\b(?:voiture|automobile|conducteur|conductrice|automobiliste|berline|4x4|suv)\b"),
               ("moto", r"\b(?:moto|motard|scooter)\b"), ("bus", r"\b(?:bus|autocar|car de)\b"),
               ("camion", r"\b(?:camion|poids lourd|semi-remorque)\b"))
CHOC = r"percut|\bheurt(?:e|é|ée|er|ait|ent|ant)\b|collision|a embouti|a foncé"   # (pas « des heurts » d'une manifestation)
FEU = r"flamme|feu\b|embras|br[ûu]l|incendi|calcin"
# ce que le texte cite et que la caméra doit montrer à cette phrase
CITES = (("ambulance", r"ambulance|secours|blessés? (?:sont|ont été) (?:pris|évacu|transport)"),
         ("pompiers", r"pompier|camion[s]? de pompiers|soldats du feu"),
         ("police", r"polic|gendarm|arrêt[ée]|interpell"),
         ("bulldozer", r"bulldozer|engin|d[ée]blay|d[ée]panneuse|grue"))
UNITES_BILAN = r"morts?|décès|victimes?|blessés?|personnes?|ambulances?|véhicules?|voitures?|maisons?|habitants?|familles?|disparus?"


# (29/11, r12 vue par l'auteur dans l'aperçu : « un camion transportant du carburant » → un petit camion de livraison à
# l'écran au lieu du camion-citerne). Un camion qui transporte un liquide ou un gaz EST une citerne, que le mot « citerne »
# soit écrit ou non (texte, titre du sujet, ou vu sur les vraies vidéos).
CITERNE = (r"citerne|tanker|\b(?:transport\w*|charg\w*|rempli\w*|plein)\b[^.]{0,30}\b(?:carburant|essence|gazole|diesel|fioul|"
           r"fuel|kérosène|hydrocarbures?|pétrole|gaz|propane|butane|produits? chimiques?|acide|lait|eau)\b|"
           r"\bcamion\w*[- ](?:de |d['’])?(?:carburant|essence|gaz|pétrole|fuel)\b")


def est_citerne(script):
    """Le camion de l'histoire est-il une CITERNE ? (texte, titre, sujet, ou vu sur les vraies vidéos)"""
    from . import temoins  # noqa: F401  (la fiche visuelle vient de temoins.fusionner)
    t = " ".join([_p(p.get("ecrit")) for p in script.get("phrases") or []] + [_p(script.get("titre")), _p(script.get("sujet_titre"))])
    vus = ((script.get("_visuel") or {}).get("vehicules") or {})
    return bool(re.search(CITERNE, t)) or "citerne" in vus


def compte_utile(n, unite):
    """Un chiffre du bilan à afficher : toujours pour les personnes ; pour les choses (voitures, maisons…) à partir de 3
    (« deux voitures » écrit en lettres n'est pas un bilan)."""
    return int(n) >= 3 or bool(re.match(r"mort|décès|victime|bless|personne|disparu", unite))
# tournures fautives déjà vues (une par ligne : motif → remplacement)
TOURNURES = ((r"\bbilan s['’]aligne à\b", "bilan s'élève à"), (r"\bbilan s['’]établit désormais à\b", "bilan s'élève désormais à"),
             (r"\bs['’]aligne à (\d)", r"s'élève à \1"))
PROTEGES = ("bouchon", "circulation", "trafic")


_LETTRES = None


def en_chiffres(t):
    """Le texte avec les nombres écrits en LETTRES remis en chiffres, pour l'analyse seulement (r11 : « Quarante ambulances »,
    « quinze blessés » n'étaient ni comptés, ni affichés, ni comparés). « un / une » ne sont jamais changés."""
    global _LETTRES
    if _LETTRES is None:
        from .nombres import en_lettres
        d = {}
        for n in range(2, 1001):
            mot = en_lettres(n).lower()
            for v in {mot, mot.replace("-", " "), mot.replace(" et un", "-et-un")}:
                d[v] = n
        _LETTRES = (d, re.compile(r"\b(" + "|".join(sorted(map(re.escape, d), key=len, reverse=True)) + r")\b", re.I))
    d, motif = _LETTRES
    t = re.sub(r"\b(\d{1,3})((?:[ \u202f\u00a0]\d{3})+)\b", lambda m: m.group(1) + re.sub(r"\D", "", m.group(2)), str(t or ""))
    # (r14 : « une quarantaine d'ambulances » jamais affiché « 40 AMBULANCES ») : « une quarantaine » = 40 ; « des dizaines »
    # (vague, pluriel) n'est jamais changé
    inv = {v: k for k, v in _ENVIRON.items()}
    t = re.sub(r"\bune (" + "|".join(inv) + r")\b(?: d['’]| de )?", lambda m: str(inv[m.group(1).lower()]) + " ", t, flags=re.I)
    return motif.sub(lambda m: str(d.get(m.group(1).lower(), m.group(1))), t)


# (r12 : « près de 6 000 personnes ont perdu la vie sur les routes égyptiennes l'an dernier » affiché « 000 PERSONNES » sur la
# reconstitution) : une statistique générale n'est PAS le bilan de l'événement
STAT_GENERALE = r"l['’]an(?:née)? derni[eè]re?|chaque année|par an\b|en moyenne|depuis (?:le début de )?l['’]année|sur les routes \w+ (?:chaque|en un)|dans le monde"


def stat_generale(t):
    return bool(re.search(STAT_GENERALE, _p(t)))


# (Gizeh r15 du 29/11 : « 4 blessés se trouvent dans un état critique » pris pour un 2e bilan → « 21 blessés » retiré et
# « 4 BLESSÉS » affiché) : une PARTIE du bilan (état critique, graves, parmi eux…) n'est ni le bilan ni une contradiction
QUALIFIE = r"\s*(?:graves?|grièvement|gravement|sérieusement|légers?|légèrement)\b"   # (« 3 blessés légers » peut être TOUT le bilan)
SOUS_ENSEMBLE = (r"\s*(?:en urgence absolue|"
                 r"(?:\w+\s+){0,3}(?:dans un état|en état) (?:critique|grave|sérieux|désespéré)|(?:sont |restent )?entre la vie et la mort)")


def partiel(t, fin):
    """Vrai si le chiffre qui finit à la position `fin` de `t` n'est qu'une PARTIE du bilan (« 4 blessés graves »,
    « 4 blessés se trouvent dans un état critique », « dont 4 blessés »)."""
    t = str(t or "")
    debut = t[max(0, fin - 60):fin].lower()
    return bool(re.match(SOUS_ENSEMBLE, t[fin:fin + 60], re.I)) or bool(re.search(r"\b(?:dont|parmi (?:eux|elles|lesquels))\s+\S+\s+\S+$", debut))


def _p(t):
    return en_chiffres(str(t or "")).lower()


def _phrases(script):
    return [_p(p.get("ecrit") or p.get("voix")) for p in script.get("phrases") or []]


def _scenes3d(anim):
    return [sc for sc in (anim or {}).get("scenes") or [] if sc.get("type") == "3d"]


def _scene_de(anim, i):
    """Scène 3D qui « joue » la phrase i (la 3D reste à l'écran sous les scènes « suite »)."""
    s3 = _scenes3d(anim)
    avant = [sc for sc in s3 if min(sc.get("phrases") or [99]) <= i]
    return (avant or s3 or [None])[-1]


# ------------------------------------------------------------------------------------------------------------ le texte
def question_finale(script):
    """La question de la carte finale = la DERNIÈRE question dite (sans « Dis-le en commentaire », déjà sur la carte)."""
    ph = script.get("phrases") or []
    q = next((p.get("ecrit") or "" for p in reversed(ph) if "?" in (p.get("ecrit") or "")), "") or script.get("question") or ""
    q = re.sub(r"\s*dis[- ]le (?:nous )?en commentaires?\s*[!.]*\s*$", "", q, flags=re.I).strip()
    return q


CONSIGNE_SANS_QUESTION = """Cette phrase d'une vidéo est une question posée au public AU MILIEU de la vidéo. Il ne doit
y avoir qu'UNE question, à la fin. Remplace-la par UNE phrase d'information de même longueur, tirée UNIQUEMENT des articles
(un fait précis : témoignage, détail du lieu, conséquence), sans question ni tutoiement, au présent, en français simple.
Réponds uniquement en JSON : {"ecrit": "phrase avec les nombres en chiffres", "voix": "même phrase, nombres en lettres"}"""


# (29/11, r11 : « rappelant un océan d'obsidienne », « Imagine-toi sur l'autoroute… ») : des images inventées, pas des faits
REMPLISSAGE_PROPOSITION = r",\s*(?:rappelant|évoquant|tel(?:le)?s? (?:un|une|des)|comme (?:un|une|des)) [^.,;!?]*"
REMPLISSAGE_PHRASE = r"^\s*(?:imagine|imaginez|imagine-toi|figure-toi|pense à|la scène a été filmée|des images (?:ont circulé|circulent))\b"
BILAN = (("morts", r"morts?|décès|tués?|victimes?|personnes? (?:sont )?(?:mortes|décédées|tuées)"),
         ("blessés", r"blessés?|blessées?"), ("disparus", r"disparus?|disparues?"))


def _sans_remplissage(script, journal, duree_min):
    """Retire les images inventées (comparaisons poétiques, « imagine-toi… ») : une vidéo d'actualité ne dit que des faits."""
    from . import commun, controle, protection
    n = 0
    ph = script.get("phrases") or []
    for i in range(len(ph) - 2, 0, -1):
        e = ph[i].get("ecrit") or ""
        if re.search(REMPLISSAGE_PHRASE, e, re.I):
            reste = [q for j, q in enumerate(ph) if j != i]
            if controle.duree_estimee(reste) >= duree_min and protection.peut_retirer(script, i, "imagination", "phrase d'imagination"):
                commun.retirer_phrase(script, i); ph = script["phrases"]
                journal(f"  📏 cohérence : phrase d'imagination retirée (« {e[:60]} ») : seulement des faits")
                n += 1
                continue
        nouveau = re.sub(REMPLISSAGE_PROPOSITION, "", e, flags=re.I)
        if nouveau != e and len(nouveau.split()) >= 5:
            ph[i]["ecrit"] = nouveau
            ph[i]["voix"] = re.sub(REMPLISSAGE_PROPOSITION, "", ph[i].get("voix") or nouveau, flags=re.I)
            journal(f"  📏 cohérence : comparaison inventée retirée (« {e[len(nouveau) - 1:][:50]} »)")
            n += 1
    return n


MOTS_VIDES = set("le la les un une des du de d l au aux et ou en a à dans sur pour par avec qui que plus ont été est sont son sa ses leur leurs ce cet cette ces".split())


def _mots(t):
    return {m for m in re.findall(r"[a-zà-ÿ0-9]{3,}", _p(t)) if m not in MOTS_VIDES}


def _sans_doublons(script, journal, duree_min, peut_allonger=False):
    """(r13 : « l'impact a déclenché un feu qui a envahi plusieurs véhicules, dont des bus bondés » puis, plus loin, « le feu
    a rapidement envahi plusieurs bus bondés ») : un fait déjà raconté n'est pas redit ; la redite est retirée (si la vidéo
    reste assez longue)."""
    from . import commun, controle, protection
    ph = script.get("phrases") or []
    n = 0
    for i in range(len(ph) - 2, 1, -1):
        a = _mots(ph[i].get("ecrit"))
        if len(a) < 4:
            continue
        for j in range(1, i):
            b = _mots(ph[j].get("ecrit"))
            if b and len(a & b) / len(a) >= 0.6:
                reste = [q for k, q in enumerate(ph) if k != i]
                # (r16 : « Plus de deux douzaines de voitures et motos » dit 2 fois : l'estimation à 3,5 mots/s disait la
                # vidéo trop courte sans elle) : avec des articles, la redite part et des FAITS sont ajoutés ensuite
                if (peut_allonger or controle.duree_estimee(reste) >= duree_min) \
                        and protection.peut_retirer(script, i, "redite", f"redit la phrase {j + 1}", journal=journal):
                    journal(f"  📏 cohérence : redite retirée (« {ph[i].get('ecrit', '')[:60]} » redit la phrase {j})")
                    commun.retirer_phrase(script, i); ph = script["phrases"]; n += 1
                break
    return n


APRES_COLLE = {"à", "de", "du", "des", "en", "vers", "sur", "près", "par", "pour", "depuis", "avec", "chez", "et", "ou", "dans", "sous"}


def _phrases_collees(script, journal):
    """(r16 : « 40 ambulances arrivent pour transporter les blesses Le ministère de la Santé élève son alerte… » : deux phrases
    collées par l'IA, sans point) : un article ou pronom en MAJUSCULE au milieu d'une phrase, après un mot en minuscules qui
    n'est pas une préposition (« à La Réunion », « vers Le Caire » restent), ouvre une nouvelle phrase."""
    n = 0
    # (séisme de LA r1 du 30/11 : « …au milieu de la matinée Samedi à 9h30, la côte… ») : un jour de la semaine en majuscule
    # au milieu d'une phrase ouvre aussi une nouvelle phrase (en français, il s'écrit en minuscules)
    motif = re.compile(r"\b([a-zà-ÿ]+) ((?:Le|La|Les|Un|Une|Des|Il|Elle|Ils|Elles|Selon|Ce|Cette|Ces|Au|Aux"
                       r"|Lundi|Mardi|Mercredi|Jeudi|Vendredi|Samedi|Dimanche) )")
    for p in script.get("phrases") or []:
        for k in ("ecrit", "voix"):
            t = p.get(k) or ""
            nouveau = motif.sub(lambda m: m.group(0) if m.group(1).lower() in APRES_COLLE else f"{m.group(1)}. {m.group(2)}", t)
            if nouveau != t:
                p[k] = nouveau; n += 1
                if k == "ecrit":
                    journal(f"  📏 cohérence : deux phrases collées séparées (« {nouveau[:70]} »)")
    return n


LIENS = {"de", "du", "des", "à", "au", "aux", "par", "pour", "avec", "sur", "dans", "en", "et", "ou", "que", "qui", "a", "est",
         "sont", "ont", "été", "être", "avoir", "le", "la", "les", "l'", "un", "une", "ne", "se", "s'", "sous", "vers", "chez", "dont"}
DIRE = {"reconnaît", "reconnait", "explique", "affirme", "dit", "déclare", "assure", "admet", "annonce", "indique", "précise",
        "ajoute", "estime", "rappelle", "souligne", "raconte", "avoue", "promet", "confirme", "répond", "lance", "écrit"}
DEBUTS = {"le", "la", "les", "des", "un", "une", "ce", "cette", "ces", "il", "elle", "ils", "elles", "selon"}
MOTS_MAX = 32


def sans_markdown(script, journal=print):
    """(04/12, vidéo Nvidia : « **‘Je ne sais pas’ ou ‘Je ne me souviens pas’** » dans les sous-titres et la voix) : les IA
    écrivent parfois en Markdown ; jamais d'astérisques, de soulignés doubles ni d'accents graves dans le texte d'une vidéo."""
    n = 0
    for p in script.get("phrases") or []:
        for k in ("ecrit", "voix", "ecran"):
            v = p.get(k)
            if isinstance(v, str) and re.search(r"\*|__|`", v):
                p[k] = re.sub(r"\s{2,}", " ", re.sub(r"\*+|__+|`+", "", v)).strip(); n += 1
    for k in ("titre", "accroche", "description", "question"):
        v = script.get(k)
        if isinstance(v, str) and re.search(r"\*|__|`", v):
            script[k] = re.sub(r"\s{2,}", " ", re.sub(r"\*+|__+|`+", "", v)).strip(); n += 1
    if n:
        journal(f"  📏 cohérence : {n} texte(s) sans astérisques ni mise en forme")
    return n


OUVRE, FERME = ("«", "“"), ("»", "”")
RELATIFS = {"qui", "que", "qu'", "qu’", "dont", "où", "lequel", "laquelle", "lesquels", "lesquelles", "et", "ou", "ni"}


def dans_citation(mots):
    """(05/12, vidéo Nvidia : « Si. » / « La sécurité nationale… vous pourriez… » : une citation coupée en deux phrases, le
    « vous » de la sénatrice pris ensuite pour un vouvoiement et la vidéo bloquée) : pour chaque k, vrai si une coupe AVANT le
    mot k tomberait entre des guillemets."""
    out, ouverts = [], 0
    for m in mots:
        out.append(ouverts > 0)
        ouverts += sum(m.count(c) for c in OUVRE) - sum(m.count(c) for c in FERME)
        ouverts = max(0, ouverts)
    return out


def coupe_sure(mots, k):
    """Une coupe avant le mot k laisse deux vraies phrases : jamais dans une citation, jamais avant « qui / que / dont… »,
    jamais si la 2e partie commence par un groupe suivi d'une virgule puis d'un verbe sans sujet (« Des Affaires étrangères,
    a menacé… » : la coupe tombait au milieu de « président de la commission des Affaires étrangères »)."""
    if not 2 <= k <= len(mots) - 2 or dans_citation(mots)[k]:
        return False
    AUX = {"a", "ont", "est", "sont", "était", "étaient", "avait", "avaient", "va", "vont", "sera", "seront", "fut"}
    if mots[k].lower().strip(",") in RELATIFS | AUX:     # « …des Affaires étrangères. | A menacé… » : verbe sans sujet
        return False
    reste = [m.lower().strip(",.;:") for m in mots[k:]]
    rel = next((j for j, m in enumerate(reste) if m in RELATIFS - {"et", "ou", "ni"}), None)
    if rel is not None and not any(m in AUX for m in reste[:rel]):
        return False                                   # « Contrairement à Huang, qui avait répondu… » : pas de verbe à elle
    suite = " ".join(mots[k:k + 8]).lower()
    return not re.match(r"^[^,]{0,60},\s*(?:a|ont|est|sont|avait|avaient|va|vont|sera|a été)\b", suite)


def _point_de_coupe(mots):
    """Où couper une phrase-fleuve : avant un article / pronom qui suit un mot qui n'est PAS un mot de liaison
    (« …l'état d'urgence | le procureur général a ouvert… »), le plus près du milieu ; sinon None."""
    aux = {"a", "ont", "est", "sont", "était", "étaient", "avait", "avaient", "va", "vont", "sera", "seront"}
    cands = [k for k in range(3, len(mots) - 2)
             if mots[k].lower() in DEBUTS and mots[k - 1].lower().strip(",") not in LIENS and not mots[k - 1].endswith((",", ":", "«", "“", "‘"))
             and mots[k - 1].lower() not in DIRE                     # « il reconnaît | des puces… » (vidéo Nvidia du 04/12)
             and not re.search(r"(?:é|ée|és|ées|er|ir|it|is|ait|ent)$", mots[k - 1].lower())     # « a arrêté | le conducteur »
             and any(m.lower() in aux for m in mots[k + 1:k + 5])    # une nouvelle phrase a son verbe juste après
             and coupe_sure(mots, k)]
    return min(cands, key=lambda k: abs(k - len(mots) / 2)) if cands else None


DECIMALE_ANGLAISE = re.compile(r"(?<![\d.,:])(\d{1,3})\.(\d{1,2})(?!\d|\.\d)")


def decimales_francaises(script, journal=print):
    """(séisme de LA r1 du 30/11 : « une réplique de magnitude 3.8 », « 4.5 » repris tels quels des articles anglais) : un
    nombre décimal s'écrit avec une VIRGULE en français (« 3,8 ») ; les milliers (« 6.000 ») et les heures ne sont pas touchés."""
    n = 0
    for p in script.get("phrases") or []:
        for k in ("ecrit", "voix"):
            t = p.get(k) or ""
            nouveau = DECIMALE_ANGLAISE.sub(r"\1,\2", t)
            if nouveau != t:
                p[k] = nouveau; n += 1
                if k == "ecrit":
                    journal(f"  📏 cohérence : virgule décimale (« {nouveau[:70]} »)")
    return n


# (04/12, vidéo du sauvetage de Da Nang) : « Il **rush vers les rails** », « au point kilométrique huit cent soixante-dix-sept
# virgule six cent quarante », « Than Nhon, cinquante-neuf ans, il quitte son scooter » (âge redit + « il » en trop)
ANGLICISMES = ((r"\b(il|elle|on|qui) rush(?:e|es)?\b", r"\1 se rue"), (r"\b(ils|elles|qui) rushent\b", r"\1 se ruent"),
               (r"\b(il|elle|on|qui) check(?:e|es)?\b", r"\1 vérifie"), (r"\ble rush\b", "la ruée"),
               (r"\bfake news\b", "fausses informations"), (r"\bbreaking news\b", "dernière minute"),
               (r"\bchallenge\b", "défi"), (r"\bchallenges\b", "défis"), (r"\bdeal\b", "accord"), (r"\btrend\b", "tendance"),
               (r"\bsponsoris", "parrain"), (r"\bbackstage\b", "coulisses"),
               (r"\b(?:sous|par) (?:une )?(?:subpoena|suborna|sub-poena|subpœna)\b", "par une assignation"),
               # (06/12, Nvidia r5 : « le comité envisage de assignation le conseil ») : « subpoena » VERBE = « assigner en
               # justice » ; participe = « assigné en justice »
               (r"\b(?:de|d['’])\s*(?:subpoena|suborna|assignation)(?:er)?\s+(?=(?:le|la|les|l['’]|son|sa|ses|leur|un|une|des|[A-ZÀ-Ý]))",
                "d'assigner en justice "),
               (r"\b(peut|peuvent|pourrait|pourraient|veut|veulent|va|vont|doit|doivent|menace de|envisage de|compte|"
                r"souhaite|propose de|pour) (?:subpoena|suborna)(?:er)?\b", r"\1 assigner en justice"),
               (r"\b(?:subpoenaed|subpoena[ée]e?s?)\b", "assigné en justice"),
               (r"\b(?:subpoenas|subpoena|suborna)\b", "assignation"), (r"\bhashtag officiel\b", "mot-clé officiel"),
               # (06/12, Nvidia r5 : « interrogé sur sa clé de sécurité ») : « security clearance » = « habilitation de sécurité »
               (r"\bsecurity clearances?\b", "habilitation de sécurité"),
               (r"\b(son|sa|ses|leur|une|l['’]|d['’]) ?(?:clés?|autorisations?|accr[ée]ditations?|certificats?) de s[ée]curit[ée]",
                lambda m: (m.group(1) if m.group(1) not in ("sa", "son") else "son") + (" " if not m.group(1).endswith(("'", "’")) else "") + "habilitation de sécurité"),
               (r"\bchips (IA|d['’]IA|électroniques)\b", r"puces \1"))
JARGON = r",?\s*(?:au|à hauteur du|au niveau du) (?:point kilométrique|PK)\b[^,.;]*"
AGE = r"(?:\d{1,3}|[a-zéèêàâûîôç-]+(?:[- ][a-zéèêàâûîôç]+){0,3}) ans"


def style_propre(script, journal=print, appliquer=True):
    """Anglicismes, jargon (point kilométrique), « Nom, N ans, il » et âge redit : indices des phrases fautives (corrigées
    si `appliquer`). Ni l'accroche ni la question ne changent de sens : seul le mot fautif est remplacé ou retiré."""
    ph = script.get("phrases") or []
    fautives, ages = [], set()
    for i, p in enumerate(ph):
        e = p.get("ecrit") or ""
        nouveau = e
        for motif, rempl in ANGLICISMES:
            nouveau = re.sub(motif, rempl, nouveau, flags=re.I)
        nouveau = re.sub(JARGON, "", nouveau, flags=re.I)
        m = re.match(rf"^((?:[A-ZÀ-Ý][\w'’-]+ ?){{1,3}}), ({AGE}), (?:il|elle) ", nouveau)
        if m:                                          # « Than Nhon, 59 ans, il quitte » → « Than Nhon, 59 ans, quitte »
            nouveau = f"{m.group(1).strip()}, {m.group(2)}, " + nouveau[m.end():]
        m = re.match(rf"^((?:[A-ZÀ-Ý][\w'’-]+ ?){{1,3}}), ({AGE}),\s*", nouveau)
        if m:
            nom = m.group(1).strip().lower()
            if nom in ages:                            # âge déjà dit : pas redit
                nouveau = m.group(1).strip() + " " + nouveau[m.end():]
            ages.add(nom)
        nouveau = re.sub(r"\s{2,}", " ", re.sub(r"\s+([,.])", r"\1", nouveau)).strip()
        if nouveau[:1].islower() and e[:1].isupper():
            nouveau = nouveau[0].upper() + nouveau[1:]
        if nouveau != e:
            fautives.append(i)
            if appliquer:
                journal(f"  📏 cohérence : style corrigé (« {e[:50]} » → « {nouveau[:50]} »)")
                p["ecrit"] = p["voix"] = nouveau
    return fautives


CONSIGNE_ORDRE = """Voici les phrases numérotées d'une vidéo qui raconte un événement réel. La phrase 0 (accroche) et la dernière
(question) restent à leur place. Remets les AUTRES dans l'ordre où les choses se sont PASSÉES (ce qui arrive avant d'abord ; le
bilan, l'hôpital, l'enquête, les réactions et la suite après l'action), sans rien réécrire. Une phrase d'explication reste juste
après ce qu'elle explique. Réponds uniquement en JSON : {"ordre": [numéros dans le nouvel ordre, SANS 0 ni la dernière]}"""

APRES_COUP = r"[àa] l['’]h[ôo]pital|diagnostiqu|repart\w* [àa] \d|retard de \d|distinction|r[ée]compens"
ACTION_FORTE = CHOC + r"|\btire\b|\btir[ée]e? (?:des|hors)|\bsauv[ée]e?\b|arrach|\bplonge|\bsaute\b|\bfonce\b"


def ordre_du_recit(script, journal=print):
    """(04/12, Da Nang : l'hôpital, le bilan des blessures et le train qui « repart à 12h12 » racontés AVANT que le sauveteur
    tire son ami des rails) : une IA remet le récit dans l'ordre des faits ; gardé seulement si c'est le même ensemble de
    phrases et que la moitié au plus a bougé. Sans IA : une phrase d'après-coup placée avant la dernière phrase d'ACTION est
    remise juste après elle."""
    from . import ia
    ph = script.get("phrases") or []
    n = len(ph)
    if n < 5:
        return 0
    milieu = list(range(1, n - 1))
    ordre = None
    try:
        liste = "\n".join(f"{i}. {p.get('ecrit') or ''}" for i, p in enumerate(ph))
        d, qui = ia.demander_json(CONSIGNE_ORDRE, liste, temperature=0.1, max_tokens=600, journal=lambda *a: None, grand=True)
        o = [int(x) for x in (d.get("ordre") or []) if str(x).lstrip("-").isdigit()]
        if sorted(o) == milieu and o != milieu and sum(a != b for a, b in zip(o, milieu)) <= len(milieu) // 2 + 1:
            ordre = o
    except Exception:
        ordre = None
    if ordre is None:                                   # secours sans IA
        actions = [i for i in milieu if re.search(ACTION_FORTE, (ph[i].get("ecrit") or "").lower())]
        if not actions:
            return 0
        der = actions[-1]
        avant = [i for i in milieu if i < der and re.search(APRES_COUP, (ph[i].get("ecrit") or "").lower())]
        if not avant:
            return 0
        reste = [i for i in milieu if i not in avant]
        k = reste.index(der) + 1
        ordre = reste[:k] + avant + reste[k:]
    script["phrases"] = [ph[0]] + [ph[i] for i in ordre] + [ph[-1]]
    bouges = sum(a != b for a, b in zip(ordre, milieu))
    journal(f"  📏 cohérence : récit remis dans l'ordre des faits ({bouges} phrase(s) déplacée(s))")
    return bouges


# (vidéo Nvidia du 05/12 : « …alors qu'il niait tout en nov. 2025. » coupé au point de « nov. » → une phrase « 2025. »
# toute seule, mal dite par la voix, puis « simplifiée » par une petite IA en… une éclipse solaire de 2025) : les mois abrégés
# sont écrits en entier, et jamais une coupe après une abréviation ; un morceau qui n'est pas une phrase reste collé
MOIS_ABREGES = {"janv": "janvier", "févr": "février", "fevr": "février", "fév": "février", "avr": "avril", "juil": "juillet",
                "sept": "septembre", "oct": "octobre", "nov": "novembre", "déc": "décembre", "dec": "décembre"}
_MOIS_ABREGE = re.compile(r"\b(" + "|".join(sorted(MOIS_ABREGES, key=len, reverse=True)) + r")\.(?=\s|$|,)", re.I)
# (06/12, Nvidia r5 : « … today » – Sen. » / « Catherine Cortez Masto. ») abréviations anglaises des titres aussi
ABREVIATIONS = re.compile(r"(?:\b(?:M|Mme|Mlle|Mgr|Dr|Pr|St|Ste|av|apr|J\.-C|etc|cf|vol|n°|p|Sen|Rep|Gov|Sgt|Lt|Col|Gen|Mr|Mrs|"
                          r"Ms|Jr|Sr|Pres|Amb|Sec|Gal|Cdt|Me)|\b[A-Z])\.$")


def mois_en_entier(script, journal=print):
    """« 3 déc. » → « 3 décembre » (texte écrit ET dit). Renvoie le nombre de phrases changées."""
    n = 0
    for p in script.get("phrases") or []:
        for k in ("ecrit", "voix"):
            t = p.get(k) or ""
            u = _MOIS_ABREGE.sub(lambda m: MOIS_ABREGES[m.group(1).lower()], t)
            if u != t:
                p[k] = u
                n += k == "ecrit"
    if n:
        journal(f"  📏 cohérence : mois écrits en entier dans {n} phrase(s)")
    return n


def fragment(t):
    """Un bout de phrase et pas une phrase : aucun vrai mot (« 2025. », « 12 h. »), ou plus de chiffres que de mots. Un mot
    seul (« Incroyable ! », une accroche courte) reste une phrase."""
    mots = re.findall(r"[A-Za-zÀ-ÿ]{3,}", t or "")
    if not mots or len(re.findall(r"\d+", t or "")) > len(mots):
        return True
    # (06/12, Nvidia r5 : « Catherine Cortez Masto. » seule) : 2 à 5 mots tous en majuscule, sans verbe = un nom, pas une phrase
    tous = re.findall(r"[\wÀ-ÿ'’-]+", str(t).strip().rstrip("."))
    return 2 <= len(tous) <= 5 and all(m[:1].isupper() for m in tous) and not re.search(r"[!?:«»“”]", str(t))


def _sans_fragments(morceaux):
    """Recolle un morceau coupé à tort : après une abréviation (« M. », « av. »), ou qui n'est pas une phrase (« 2025. »)."""
    out = []
    for m in morceaux:
        if out and (ABREVIATIONS.search(out[-1]) or fragment(m)):
            out[-1] = out[-1] + " " + m
        else:
            out.append(m)
    if len(out) > 1 and fragment(out[0]):
        out[1] = out[0] + " " + out[1]; out.pop(0)
    return out


def recoller_fragments(script, journal=print):
    """Une « phrase » qui n'en est pas une (« 2025. », « Mardi 1 décembre. ») est recollée à la phrase d'avant (ou d'après
    pour la 1re) : jamais un écran ni une voix pour un bout de phrase. Jamais la question finale."""
    from . import commun
    ph = script.get("phrases") or []
    n, i = 0, 0
    while i < len(ph) - 1 and len(ph) > 2:
        e = (ph[i].get("ecrit") or "").strip()
        if fragment(e):
            j = i - 1 if i > 0 else i + 1
            if j == len(ph) - 1:
                i += 1; continue
            a, b = (ph[j], ph[i]) if j < i else (ph[i], ph[j])
            colle_e = (a.get("ecrit") or "").rstrip(" .") + " " + (b.get("ecrit") or "").strip()
            colle_v = (a.get("voix") or a.get("ecrit") or "").rstrip(" .") + " " + (b.get("voix") or b.get("ecrit") or "").strip()
            journal(f"  📏 cohérence : bout de phrase « {e[:40]} » recollé")
            ph[j]["ecrit"], ph[j]["voix"] = colle_e, colle_v
            ph[j].pop("duree", None); ph[j].pop("mots", None)
            commun.retirer_phrase(script, i)
            n += 1
            i = max(0, i - 1)
            continue
        i += 1
    return n


def decouper(script, journal=print):
    """(Gizeh r18 du 30/11, pourtant 100/100 : « le ministère de la Santé a levé son niveau d'alerte à l'état d'urgence le
    procureur général a ouvert une instruction judiciaire des analyses ADN sont en cours… Le bilan grimpe à 31 morts » : QUATRE
    phrases collées par la vérification, sans point ni majuscule, 14 s d'affilée sous une seule scène) : à la FIN de l'étape
    texte, chaque phrase qui en contient plusieurs est séparée (points), une phrase-fleuve de plus de 32 mots est coupée
    là où une nouvelle phrase commence, et chaque phrase commence par une majuscule. Jamais la dernière (la question)."""
    from . import controle
    # (séisme de LA du 30/11 : « …ni de gros dégât La maire Karen Bass assure… » recollé APRÈS corriger_texte, par la
    # vérification des sources ; sans verbe juste après « La maire », la coupe d'ici ne le voyait pas) : les phrases collées
    # par une majuscule sont d'abord rouvertes par un point
    n = sans_markdown(script, journal)
    n += len(style_propre(script, journal))
    n += _phrases_collees(script, journal)
    n += decimales_francaises(script, journal)
    ph = script.get("phrases") or []
    n += mois_en_entier(script, journal)
    i = 0
    while i < len(ph) - 1:
        p = ph[i]
        e = (p.get("ecrit") or "").strip()
        if e and e[0].islower():
            p["ecrit"] = e = e[0].upper() + e[1:]
            p["voix"] = (p.get("voix") or e)[:1].upper() + (p.get("voix") or e)[1:]
        # (06/12, Nvidia r9 : « …l'équipe de nettoyage. » Tim Teter, directeur juridique, a donné… » restait UNE phrase) : une
        # citation qui se FERME sur un point (« … . » ») est aussi une fin de phrase
        morceaux = _sans_fragments([m for m in re.split(r"(?:(?<=[.!?])|(?<=[.!?] »)|(?<=[.!?]»)|(?<=[.!?]”))\s+(?=[A-ZÀ-Ý0-9«])", e)
                                    if m.strip()])
        if len(morceaux) == 1:
            mots = e.split()
            k = _point_de_coupe(mots) if len(mots) > 12 else None
            if len(mots) <= MOTS_MAX and k is None:
                i += 1; continue
            if k is None:
                nouveaux = controle.couper_en_deux(p)
                if len(nouveaux) == 1:                   # aucune coupe sûre : la phrase reste entière plutôt que cassée
                    i += 1; continue
            else:
                a, b2 = " ".join(mots[:k]).rstrip(",") + ".", " ".join(mots[k:])
                nouveaux = [dict(p, ecrit=a, voix=a), dict(p, ecrit=b2[:1].upper() + b2[1:], voix=b2[:1].upper() + b2[1:], ecran="")]
        else:
            nouveaux = [dict(p, ecrit=m, voix=m, ecran=(p.get("ecran") if k == 0 else "")) for k, m in enumerate(morceaux)]
        for q in nouveaux[1:]:
            q.pop("uid", None)
        ph[i:i + 1] = nouveaux
        journal(f"  📏 cohérence : phrase-fleuve séparée en {len(nouveaux)} (« {e[:60]} »)")
        n += 1                                           # (les morceaux sont revus : un morceau encore trop long est recoupé)
    n += recoller_fragments(script, journal)
    return n


def _bilan_sans_contradiction(script, journal):
    """r11 : « quarante ambulances transportant QUINZE blessés » puis « 21 blessés selon les dernières révisions » : deux
    bilans différents dans la même vidéo. On garde le DERNIER chiffre donné (le plus récent) ; le chiffre périmé est retiré
    des phrases d'avant (« des blessés »)."""
    from . import nombres
    ph = script.get("phrases") or []
    n = 0
    for nom, motif in BILAN:
        vus = []
        for i, p in enumerate(ph[:-1]):
            if stat_generale(p.get("ecrit")):
                continue
            t = en_chiffres(p.get("ecrit") or "")
            for m in re.finditer(rf"\b(\d{{1,6}})\s+(?:{motif})\b", t, re.I):
                if not partiel(t, m.end()) and not re.match(QUALIFIE, t[m.end():], re.I):   # (« 4 blessés graves » ≠ 2e bilan)
                    vus.append((i, int(m.group(1))))
        if len({v for _, v in vus}) < 2:
            continue
        dernier = vus[-1][1]
        for i, v in vus:
            if v == dernier:
                continue
            p = ph[i]
            lettres = nombres.en_lettres(v)
            for k in ("ecrit", "voix"):
                t = p.get(k) or ""
                t = re.sub(rf"\b(?:{v}|{re.escape(lettres)}|{re.escape(lettres.replace('-', ' '))})\s+(?=(?:{motif})\b)", "des ", t, flags=re.I)
                p[k] = t
            journal(f"  📏 cohérence : bilan contradictoire ({v} puis {dernier} {nom}) : le chiffre périmé {v} est retiré")
            n += 1
    return n


FIN_DU_FEU = (r"ma[iî]tris|[ée]teint|rouv(?:re|ert|rir|erture)|reprend|d[ée]blai|d[ée]gag\w* (?:les|des) [ée]paves|"
              r"carcasses|retour à la normale")
DIT_LE_FEU = r"flamm|fum[ée]e|\bfeu\b|brasier|incendie|embras|br[uû]l"


def _feu_a_sa_place(script, journal):
    """(Gizeh r14 du 29/11 : « Des images montrent des colonnes de fumée noire » racontée APRÈS « le périphérique rouvre » :
    la 3D, fidèle à la chronologie, n'avait plus de fumée, et le contrôle l'a signalé) : une phrase qui décrit le feu ou la
    fumée, placée après la fin du feu (extinction, épaves dégagées, route rouverte), est remise juste avant cette fin.
    Jamais l'accroche ni la dernière phrase ; jamais une statistique générale."""
    ph = script.get("phrases") or []
    fin = next((i for i, p in enumerate(ph) if i > 0 and re.search(FIN_DU_FEU, _p(p.get("ecrit")))), None)
    if fin is None:
        return 0
    n = 0
    for i in range(fin + 1, len(ph) - 1):
        e = _p(ph[i].get("ecrit"))
        if re.search(DIT_LE_FEU, e) and not re.search(FIN_DU_FEU, e) and not stat_generale(e) and "?" not in e:
            p = ph.pop(i)
            ph.insert(fin, p)
            journal(f"  📏 cohérence : phrase sur le feu remise avant la fin du feu (« {str(p.get('ecrit'))[:60]} »)")
            fin += 1; n += 1
    return n


def corriger_texte(script, journal=print, duree_min=62.0, articles=None):
    """Avant la voix : tournures fautives connues ; UNE seule question au public, à la fin (r10 : « Qu'aurais-tu fait… ? » au
    milieu, puis « tu en penses quoi ? », puis une 3e question sur la carte)."""
    from . import commun, controle, protection
    n = 0
    for p in script.get("phrases") or []:
        for k in ("ecrit", "voix"):
            for motif, rempl in TOURNURES:
                nouveau = re.sub(motif, rempl, p.get(k) or "", flags=re.I)
                if nouveau != (p.get(k) or ""):
                    p[k] = nouveau; n += 1
    n += ordre_du_recit(script, journal)                # (04/12, Da Nang) le récit dans l'ordre des faits
    ph = script.get("phrases") or []
    n += _sans_remplissage(script, journal, duree_min)
    n += _bilan_sans_contradiction(script, journal)
    n += _phrases_collees(script, journal)
    retirees = _sans_doublons(script, journal, duree_min, peut_allonger=bool(articles))
    n += retirees
    if retirees and articles and controle.duree_estimee(script.get("phrases") or []) < duree_min:
        try:                                            # trop court sans la redite : des faits des articles à la place
            from . import ecrire
            avant = {id(p) for p in script["phrases"]}
            controle.controle_texte_ajout(script, articles, journal)
            nouvelles = [k for k, p in enumerate(script["phrases"]) if id(p) not in avant]
            if nouvelles:
                ecrire.verifier(script, articles, journal, seulement=nouvelles)   # vérifiées par une 2e IA
                journal(f"  📏 cohérence : {len(nouvelles)} phrase(s) de faits ajoutée(s) à la place des redites")
                _sans_doublons(script, journal, duree_min)
        except Exception as ex:
            journal(f"  cohérence : texte non rallongé ({str(ex)[:60]})")
    n += _feu_a_sa_place(script, journal)
    ph = script.get("phrases") or []
    for i in range(len(ph) - 2, 0, -1):                # jamais la 1re (accroche) ni la dernière
        e = ph[i].get("ecrit") or ""
        if "?" in e and re.search(r"\b(?:tu|toi|te|t['’]|ton|ta|tes|vous)\b", e, re.I):
            reste = [q for j, q in enumerate(ph) if j != i]
            if controle.duree_estimee(reste) >= duree_min and protection.peut_retirer(
                    script, i, "question_milieu", "question au milieu de la vidéo", articles, journal):
                commun.retirer_phrase(script, i); n += 1
                journal(f"  📏 cohérence : question au public au milieu de la vidéo retirée (« {e[:60]} »)")
            elif articles:                             # trop court sans elle : une phrase d'INFORMATION à la place
                try:
                    from . import ecrire, ia
                    textes = "\n\n".join(str(a.get("texte") or "")[:2500] for a in articles[:5])
                    d, _ = ia.demander_json(CONSIGNE_SANS_QUESTION, f"PHRASE : {e}\n\nARTICLES :\n{textes}",
                                            temperature=0.3, max_tokens=300, journal=lambda *a: None)
                    nouveau = str(d.get("ecrit") or "").strip()
                    if nouveau and "?" not in nouveau and len(nouveau.split()) >= 5:
                        ph[i].update(ecrit=nouveau, voix=str(d.get("voix") or nouveau).strip())
                        ecrire.verifier(script, articles, journal, seulement=[i])   # vérifiée par une 2e IA
                        n += 1
                        journal(f"  📏 cohérence : question du milieu remplacée par une information (« {nouveau[:60]} »)")
                except Exception as ex:
                    journal(f"  cohérence : question du milieu gardée ({str(ex)[:60]})")
    script["question"] = question_finale(script) or script.get("question")
    return n


# ---------------------------------------------------------------------------------------------- la reconstitution
def _qui_percute(textes):
    """Type du véhicule qui percute d'après le texte (celui qui est nommé autour du mot « percute »), ou None."""
    for t in textes:
        for m in re.finditer(CHOC, t):
            autour = t[max(0, m.start() - 90): m.end() + 30]
            for type_, motif in QUI_PERCUTE:
                if re.search(motif, autour):
                    if type_ == "camion" and re.search(r"percut\w* (?:le|un) camion", autour):
                        continue                      # « percuté le camion » : le camion est la CIBLE
                    if type_ == "bus" and re.search(r"percut\w* (?:le|un) bus", autour):
                        continue
                    return type_
    return None


def corriger(script, journal=print):
    """Rend la reconstitution fidèle au texte (avant les règles physiques, qui passent ensuite). Renvoie les corrections."""
    anim = script.get("animation") or {}
    retirer_inventions(script, journal)              # 0. rien d'inventé (29/11)
    if est_citerne(script):                          # 0 bis. le camion qui transporte du carburant EST une citerne
        for sc in _scenes3d(anim):
            if any(o.get("type") == "citerne" for o in sc.get("objets") or []):
                continue
            principal = next((o for o in sc.get("objets") or [] if o.get("type") in ("camion", "camionnette")
                              and not str(o.get("id")).startswith(PROTEGES)), None)
            if principal:
                principal["type"] = "citerne"; principal.pop("couleur", None)
                journal(f"  📏 cohérence : « {principal['id']} » devient un camion-citerne (le texte parle d'un camion de carburant)")
    textes = _phrases(script)
    faits = []
    n = len(textes)
    # 1. QUI PERCUTE : celui que le texte nomme (r10 : « bus heurter citerne » alors que le texte accuse un conducteur)
    attendu = _qui_percute(textes)
    for sc in _scenes3d(anim):
        objets = sc.setdefault("objets", [])
        types = {o.get("id"): o.get("type") for o in objets}
        for a in sc.get("actions") or []:
            if a.get("faire") != "heurter" or not attendu:
                continue
            if types.get(a.get("objet")) in (attendu, "taxi" if attendu == "voiture" else attendu):
                continue
            bon = next((o for o in objets if o.get("type") == attendu and o.get("id") != a.get("cible")
                        and not str(o.get("id")).startswith(PROTEGES)), None)
            if not bon:                                # créé à la place de l'ancien (même voie, même position de départ)
                ancien = next((o for o in objets if o.get("id") == a.get("objet")), {})
                bon = {k: v for k, v in ancien.items() if k in ("voie", "position", "x", "z", "sens")}
                bon.update(id=f"{attendu}_choc", type=attendu, role=f"la {attendu} qui percute" if attendu in ("voiture", "moto") else "")
                objets.append(bon)
            faits.append(f"choc : {types.get(a.get('objet'))} → {attendu} (le texte nomme {attendu})")
            a["objet"] = bon["id"]
            types[bon["id"]] = attendu
    # 2. CE QUE LE TEXTE DIT BRÛLER BRÛLE (r10 : « les flammes atteignent des bus » et le bus restait intact)
    # (Gizeh r17 du 30/11 : « Un bulldozer retire l'épave CALCINÉE d'une voiture » mettait le feu à la voiture À CETTE
    # phrase : les flammes cachaient le bulldozer et le feu n'était jamais éteint) : une phrase de l'APRÈS parle d'un feu
    # PASSÉ → l'objet brûle à la 1re phrase du feu, jamais pendant l'après
    apres = r"[ée]paves?|carcasses?|retir|d[ée]gag|d[ée]blai|bulldozer|rouv|r[ée]tabli|ma[îi]tris|[ée]teint"
    premier_feu = next((k for k, t in enumerate(textes[1:n - 1], start=1) if re.search(FEU, t) and not re.search(apres, t)), None)
    for i, t in enumerate(textes[1:n - 1], start=1):
        if not re.search(FEU, t):
            continue
        if re.search(apres, t):
            if premier_feu is None or premier_feu > i:
                continue
            i = premier_feu
        sc = _scene_de(anim, i)
        if not sc:
            continue
        for mot, type_ in ((r"\bbus\b|autocar", "bus"), (r"\bmotos?\b", "moto"), (r"\bvoitures?\b", "voiture"), (r"\bcamions?\b", "camion")):
            if not re.search(mot, t):
                continue
            k = 0
            for o in sc.get("objets") or []:
                if o.get("type") != type_ or str(o.get("id")).startswith(PROTEGES):
                    continue
                if any(a.get("objet") == o["id"] and a.get("faire") in ("bruler", "exploser") for a in sc.get("actions") or []):
                    continue
                sc.setdefault("actions", []).append(dict(objet=o["id"], faire="bruler", phrase=i, duree=1.0, retard=0.4 + 0.5 * k))
                faits.append(f"feu : « {o['id']} » brûle à la phrase {i} (le texte le dit)"); k += 1
    # 3. RENFORTS : « 40 ambulances » = plusieurs ambulances à l'écran (4 au plus), arrivées une à une
    for i, t in enumerate(textes[1:n - 1], start=1):
        for type_, motif in (("ambulance", r"(\d+)\s+ambulances"), ("pompiers", r"(\d+)\s+(?:camions de pompiers|véhicules de pompiers)"),
                             ("police", r"(\d+)\s+(?:voitures|véhicules) de police")):
            m = re.search(motif, t)
            sc = _scene_de(anim, i) if m else None
            if not sc:
                continue
            existants = [o for o in sc.get("objets") or [] if o.get("type") == type_]
            if not existants:
                continue
            modele = existants[0]
            act = next((a for a in sc.get("actions") or [] if a.get("objet") == modele["id"] and a.get("faire") == "avancer"), None)
            for k in range(len(existants), min(4, int(m.group(1)))):
                nouveau = dict(modele, id=f"{modele['id']}{k + 1}", position=float(modele.get("position") or -80) - 14 * k)
                sc["objets"].append(nouveau)
                if act:
                    sc["actions"].append(dict(act, objet=nouveau["id"], retard=float(act.get("retard") or 0) + 0.7 * k,
                                              vers_position=float(act.get("vers_position") or -40) - 11 * k))
                faits.append(f"renfort : {nouveau['id']} ({m.group(0)})")
    # 4. LA CAMÉRA VA SUR CE DONT ON PARLE (r10 : ambulances, bulldozer, police minuscules ou hors champ)
    for i, t in enumerate(textes[1:n - 1], start=1):
        sc = _scene_de(anim, i)
        if not sc:
            continue
        enleves = {a.get("objet") for a in sc.get("actions") or [] if a.get("faire") == "disparaitre"
                   and int(a.get("phrase") if str(a.get("phrase")).isdigit() else 99) <= i}
        cites = [o for type_, motif in CITES if re.search(motif, t)
                 for o in sc.get("objets") or [] if o.get("type") == type_ and o.get("id") not in enleves]
        agit = {a.get("objet") for a in sc.get("actions") or [] if str(a.get("phrase")) == str(i) and a.get("faire") != "disparaitre"}
        cites.sort(key=lambda o: o.get("id") not in agit)     # celui qui agit à cette phrase d'abord, puis l'ordre de CITES
        if cites:
            sc.setdefault("suivis", {})[str(i)] = cites[0]["id"]
            faits.append(f"caméra : phrase {i} → {cites[0]['id']}")
    # 4 bis. « colonnes de fumée noire » : la fumée devient épaisse et sombre (r10 : presque invisible)
    for i, t in enumerate(textes[1:n - 1], start=1):
        if re.search(r"fum[ée]e noire|colonnes? de fum[ée]e|panache|nuage (?:noir|de fum[ée]e)|fum[ée]e (?:épaisse|dense)", t):
            sc = _scene_de(anim, i)
            if sc and not sc.get("fumee_dense"):
                sc["fumee_dense"] = True; faits.append("fumée épaisse et noire (le texte la décrit)")
    # 5. LE BILAN EN CHIFFRES (r10 : 31 morts, 21 blessés, 40 ambulances jamais affichés)
    vus = {re.sub(r"\D", "", str(e.get("texte") or "")) for sc in anim.get("scenes") or [] for e in sc.get("etiquettes") or []
           if isinstance(e, dict)}
    vus |= {re.sub(r"\D", "", str(sc.get("valeur") or "")) for sc in anim.get("scenes") or []}
    for i, t in enumerate(textes[1:n - 1], start=1):
        for m in ([] if stat_generale(t) else re.finditer(rf"\b(\d{{1,6}})\s+({UNITES_BILAN})\b(?:\s+(?:sont|ont été|sont mortes|ont péri)?\s*(blessée?s?|tuée?s?|mortes?|disparue?s?|évacuée?s?))?", t)):
            if m.group(1) in vus or not compte_utile(m.group(1), m.group(2)) or partiel(t, m.end(2)):
                continue
            mot = m.group(3) or m.group(2)
            mot = {"blessées": "blessés", "blessée": "blessé", "tuées": "tués", "mortes": "morts"}.get(mot, mot)
            sc = next((s for s in anim.get("scenes") or [] if i in (s.get("phrases") or []) and s.get("type") in ("3d", "suite", "carte")), None)
            if not sc:
                continue
            sc.setdefault("etiquettes", []).append(dict(texte=f"{m.group(1)} {mot.upper()}", phrase=i, style="rouge" if re.match(r"mort|décès|victime|tué", mot) else ""))
            vus.add(m.group(1)); faits.append(f"chiffre affiché : {m.group(0)}")
    for f in faits:
        journal(f"  📏 cohérence : {f}")
    return faits


# ----------------------------------------------------------------------------------------- l'examen du storyboard final
def textes_affiches(scenes):
    """Tout ce qui est ÉCRIT à l'écran : étiquettes, valeurs des encadrés et (05/12) planches du motion design plein écran."""
    from .explication import textes_affiches as planche
    out = [str(e.get("texte") or "") for sc in scenes for e in sc.get("etiquettes") or [] if isinstance(e, dict)]
    out += [str(sc.get("valeur") or "") for sc in scenes]
    out += [planche(pl) for sc in scenes for pl in sc.get("planches") or [] if isinstance(pl, dict)]
    return " ".join(out)


def examiner(sb, script, duree_max_plan=9.5):
    """Écarts entre le storyboard FINAL et le texte. [] = la vidéo raconte la même histoire que son texte."""
    pbs = []
    textes = _phrases(script)
    n = len(textes)
    scenes = sb.get("scenes") or []
    tous_objets, actions = {}, []
    for sc in scenes:
        if sc.get("type") != "3d":
            continue
        for o in sc.get("objets") or []:
            tous_objets[o["id"]] = o.get("type")
        if not sc.get("accroche"):                     # l'accroche rejoue le moment fort à l'avance : hors chronologie
            actions += [dict(a, _t=float(sc.get("debut") or 0) + float(a.get("a") or 0)) for a in sc.get("actions") or []]
        cam = sc.get("camera") or []
        debuts = [float(c["a"]) for c in cam[::2]]
        if not sc.get("accroche"):
            fin = float(sc.get("fin") or 0) - float(sc.get("debut") or 0)
            bornes = debuts + [fin]
            long = max((b - a for a, b in zip(bornes, bornes[1:])), default=0)
            if long > duree_max_plan:
                pbs.append(f"plan de {long:.0f} s sans coupure (8 s au plus)")
    attendu = _qui_percute(textes)
    for a in actions:
        if a.get("faire") == "heurter" and attendu and tous_objets.get(a.get("objet")) not in (attendu, "taxi"):
            pbs.append(f"c'est {tous_objets.get(a.get('objet'))} qui percute, le texte dit {attendu}")
    for a in actions:                                   # un véhicule accidenté ne repart jamais
        if a.get("faire") == "avancer":
            casse = [b["_t"] for b in actions if b.get("objet") == a.get("objet") and b.get("faire") in
                     ("heurter", "bruler", "exploser", "se_coucher") and b["_t"] < a["_t"] - 0.5]
            cible = [b["_t"] for b in actions if b.get("cible") == a.get("objet") and b["_t"] < a["_t"] - 0.5]
            if (casse or cible) and not str(a.get("objet")).startswith(PROTEGES):
                pbs.append(f"« {a.get('objet')} » repart après l'accident")
    for i, t in enumerate(textes[1:n - 1], start=1):
        if re.search(FEU, t) and re.search(r"\bbus\b", t) and any(v == "bus" for v in tous_objets.values()):
            if not any(tous_objets.get(a.get("objet")) == "bus" and a.get("faire") in ("bruler", "exploser") for a in actions):
                pbs.append("le texte dit que le bus brûle, il ne brûle pas")
                break
    questions = questions_au_public(textes)
    if not questions_ok(textes):
        pbs.append(f"{len(questions)} questions dans la vidéo (une seule, à la fin)")
    for sc in scenes:
        if sc.get("type") == "carte" and not sc.get("points") and not sc.get("cadrer_zones") and (script.get("lieu") or sc.get("lieux")):
            pbs.append("carte sans épingle sur le lieu")
    if sb.get("viseur_heure") is None and any(sc.get("accroche") for sc in scenes):
        pass                                            # (l'horloge est cachée sans heure connue)
    affiches = textes_affiches(scenes)
    for i, t in enumerate(textes[1:n - 1], start=1):
        for m in ([] if stat_generale(t) else re.finditer(rf"\b(\d{{1,6}})\s+({UNITES_BILAN})\b", t)):
            if compte_utile(m.group(1), m.group(2)) and not partiel(t, m.end()) and m.group(1) not in re.findall(r"\d+", affiches):
                pbs.append(f"chiffre du bilan jamais affiché : {m.group(0)}")
    return list(dict.fromkeys(pbs))



# ===================================================================================== LES CAUSES DE LA RÉGRESSION (29/11)
# L'auteur : « corrige aussi les causes de ce régressement ». Causes trouvées dans l'historique r3 → r10 :
#  1. aucune référence commune : chaque étape (modèle fixe, scénario de l'IA, règles physiques, critique, contrôle 3D)
#     modifiait la scène selon SA logique, sans savoir ce que le texte affirme ;
#  2. aucune correction n'était VÉRIFIÉE après coup : une règle qui retirait un choc ou un feu « passait » ;
#  3. chaque correctif était essayé sur la DERNIÈRE vidéo seulement (Gizeh) : il cassait autre chose ailleurs ;
#  4. une nouvelle version pouvait être moins fidèle que la précédente sans que personne ne le voie ;
#  5. refaire le texte pouvait perdre des faits (chiffres du bilan, choc, incendie) des versions d'avant.
# Remèdes : la FICHE DES FAITS (`contrat`), la GARDE de chaque correction (`garde` : vérifiée, sinon annulée), la NOTE
# d'histoire comparée à la version précédente (`note`), les faits perdus par un texte refait (`faits_du_texte`), et des rejeux
# sur plusieurs familles d'événements dans tests/test_coherence.py (une correction doit tenir sur TOUS, pas sur un seul).

EXPLOSION = r"explos|d[ée]flagration|d[ée]tonation"
RENVERSE = r"se renvers|s['’]est renvers|renvers[ée]e?s? sur|bascul|couch[ée]e?s? sur|chavir|fait un tonneau|fait des tonneaux|sur le flanc|sur le toit"   # (r11 : « bascule » oublié)
CASSE = ("heurter", "bruler", "exploser", "se_coucher", "tonneau", "effondrer", "couler", "desintegrer")


def _actions_jouees(anim):
    """(scène, action) des scènes 3D hors accroche (l'accroche rejoue le moment fort en avance : hors chronologie)."""
    return [(sc, a) for sc in _scenes3d(anim) if not sc.get("accroche") for a in sc.get("actions") or []]


def _num(x, defaut=99):
    try:
        return int(x)
    except (TypeError, ValueError):
        return defaut


def questions_au_public(textes):
    """Numéros des phrases qui posent une question. (11/12) « Vrai ou faux ? … » est la question VOULUE du format vrai / faux
    (1re phrase) : jamais comptée (Netanyahou : refaite 4 fois puis refusée à la publication pour « 2 questions »)."""
    # (17/12, Lune 49/100 et Yellowstone 15/100 : « Et si la Lune disparaissait ? », la question VOULUE du format « Et si »,
    # comptée comme une 2e question) : la 1re phrase « Et si… ? » n'est jamais comptée non plus
    return [i for i, t in enumerate(textes) if "?" in str(t or "") and not re.match(r"\s*vrai ou faux\b", str(t), re.I)
            and not (i == 0 and re.match(r"\s*et si\b", str(t), re.I))]


def questions_ok(textes):
    """Une seule question au public, à la fin (ou aucune)."""
    q = questions_au_public(textes)
    return len(q) <= 1 and (not q or q[-1] == len(textes) - 1)


def contrat(script):
    """La FICHE DES FAITS : ce que le TEXTE affirme et que la reconstitution doit montrer. Tirée du texte seul (la seule
    source de vérité) ; chaque fait = {cle, phrase, quoi}. Les faits « 3D » ne valent que si la vidéo a une scène 3D."""
    textes = _phrases(script)
    n, faits = len(textes), []
    a3d = bool(_scenes3d(script.get("animation")))
    def ajouter(cle, i, quoi):
        if cle not in {f["cle"] for f in faits}:
            faits.append(dict(cle=cle, phrase=i, quoi=quoi))
    for i, t in enumerate(textes[1:n - 1], start=1):
        if a3d and re.search(CHOC, t):
            ajouter("choc", i, "le choc est montré")
            qui = _qui_percute([t])
            if qui:
                ajouter("percute:" + qui, i, f"c'est {'la' if qui in ('voiture', 'moto') else 'le'} {qui} qui percute")
        if a3d and re.search(EXPLOSION, t):
            ajouter("explosion", i, "l'explosion est montrée")
        if a3d and re.search(RENVERSE, t):
            ajouter("renverse", i, "le véhicule se renverse")
        if a3d and re.search(FEU, t) and not re.search(r"\b(?:sans|aucun|pas d['e]) (?:feu|incendie|flamme)", t):
            ajouter("feu", i, "le feu est montré")
            for mot, type_ in ((r"\bbus\b|autocar", "bus"), (r"\bmotos?\b", "moto"), (r"\bvoitures?\b", "voiture")):
                if re.search(mot, t):
                    ajouter("brule:" + type_, i, f"{type_} en feu (le texte le dit)")
        if a3d:
            for type_, motif in CITES:
                if type_ != "bulldozer" and re.search(motif, t):
                    ajouter("vu:" + type_, i, f"{type_} visible quand on en parle")
        for m in ([] if stat_generale(t) else re.finditer(rf"\b(\d{{1,6}})\s+({UNITES_BILAN})\b", t)):
            if compte_utile(m.group(1), m.group(2)) and not partiel(t, m.end()):
                ajouter("chiffre:" + m.group(1), i, f"« {m.group(0)} » affiché")
    if a3d and est_citerne(script):
        ajouter("type:citerne", None, "le camion est un camion-citerne")
    if a3d:
        ajouter("pas_de_retour", None, "un véhicule accidenté ne repart jamais")
    ajouter("question", n - 1, "une seule question, à la fin")
    return faits


def verifier(script, anim=None):
    """Faits de la fiche que la reconstitution NE montre PAS (liste de textes ; [] = fidèle). Travaille sur la scène
    (numéros de phrases), à toute étape : c'est le juge de chaque correction (`garde`)."""
    anim = script.get("animation") if anim is None else anim
    textes = _phrases(script)
    jouees = _actions_jouees(anim)
    types = {o.get("id"): o.get("type") for sc in _scenes3d(anim) for o in sc.get("objets") or []}
    faites = {a.get("faire") for _, a in jouees}
    affiches = textes_affiches((anim or {}).get("scenes") or [])
    nombres = set(re.findall(r"\d+", affiches))
    manque = []
    for f in contrat(dict(script, animation=anim)):
        c = f["cle"]
        ok = True
        if c == "choc":
            ok = "heurter" in faites
        elif c.startswith("percute:"):
            t = c.split(":")[1]
            ok = all(types.get(a.get("objet")) in (t, "taxi" if t == "voiture" else t) for _, a in jouees if a.get("faire") == "heurter")
        elif c == "explosion":
            ok = "exploser" in faites
        elif c == "renverse":
            ok = bool(faites & {"se_coucher", "tonneau"})
        elif c == "feu":
            ok = bool(faites & {"bruler", "exploser"}) or any(a.get("faire") == "deverser" and a.get("feu") for _, a in jouees)
        elif c.startswith("brule:"):
            t = c.split(":")[1]
            if t in types.values():                     # (seulement si ce véhicule est dans la scène)
                ok = any(types.get(a.get("objet")) == t and a.get("faire") in ("bruler", "exploser") for _, a in jouees)
        elif c.startswith("vu:"):
            t = c.split(":")[1]
            if t in ("ambulance", "pompiers", "police") and any(v in ("ambulance", "pompiers", "police", "bulldozer") for v in types.values()):
                ok = t in types.values()
        elif c.startswith("chiffre:"):
            ok = c.split(":")[1] in nombres
        elif c == "type:citerne":
            ok = all(any(o.get("type") == "citerne" for o in sc.get("objets") or []) for sc in _scenes3d(anim))
        elif c == "question":
            ok = questions_ok(textes)
        elif c == "pas_de_retour":
            for sc, a in jouees:
                if a.get("faire") != "avancer" or str(a.get("objet")).startswith(PROTEGES):
                    continue
                ph = _num(a.get("phrase"))
                if any((b.get("objet") == a.get("objet") and b.get("faire") in CASSE or b.get("cible") == a.get("objet"))
                       and _num(b.get("phrase")) < ph for s2, b in jouees if s2 is sc):
                    ok = False
                    break
        if not ok:
            manque.append(f["quoi"] + (f" (phrase {f['phrase']})" if f.get("phrase") is not None else ""))
    for faire, objet in inventions(script, anim):        # rien d'inventé : un événement que le texte ne raconte pas
        manque.append(f"« {faire} » de « {objet} » montré alors que le texte ne le raconte pas")
    return manque


def garde(script, nom, fonction, journal=print):
    """Toute correction de la scène passe par ici : on note ce que la scène montre AVANT, on corrige, on revérifie. Un fait
    du texte perdu par la correction = la cohérence essaie de le remettre ; s'il manque toujours, la correction ENTIÈRE est
    annulée (la scène revient à son état d'avant) et notée dans `script["_conflits"]`. Renvoie le résultat de la correction
    (0 si elle a été annulée)."""
    anim = script.get("animation")
    if not anim:
        return fonction()
    avant, e0 = copy.deepcopy(anim), set(verifier(script))
    res = fonction()
    nouveaux = set(verifier(script)) - e0
    if nouveaux:
        corriger(script, lambda *a: None)
        nouveaux = set(verifier(script)) - e0
    if not nouveaux:
        return res
    anim.clear(); anim.update(avant)                   # même objet : les autres étapes le gardent en main
    if script.get("animation") is not anim:
        script["animation"] = anim
    msg = f"{nom} annulé : il cassait l'histoire ({' ; '.join(sorted(nouveaux))})"
    journal(f"  🛡️ {msg}")
    script.setdefault("_conflits", []).append(msg)
    return 0


def note(script, anim=None):
    """Note d'histoire : faits de la fiche montrés / faits de la fiche (comparée d'une version à l'autre)."""
    faits = contrat(dict(script, animation=script.get("animation") if anim is None else anim))
    manque = verifier(script, anim)
    inv = inventions(script, anim)
    return dict(faits=len(faits) + len(inv), montres=len(faits) + len(inv) - len(manque), manque=manque)


def phrase_essentielle(t):
    """Vrai si la phrase porte un fait du récit (choc, feu, explosion, renversement, chiffre du bilan) : elle n'est jamais
    retirée pour une voix ratée (r15)."""
    t = _p(t)
    return bool(re.search("|".join((CHOC, FEU, EXPLOSION, RENVERSE)), t)) or \
        bool(re.search(rf"\b\d{{1,6}}\s+(?:{UNITES_BILAN})\b", t) and not stat_generale(t))


def faits_du_texte(script):
    """Les faits ESSENTIELS d'un texte, pour voir ce qu'un texte refait aurait perdu : chiffres du bilan et événements.
    (19/12, « Comment Rome est devenue un empire » refaite, bloquée « le nouveau texte a perdu l'incendie ») ces faits sont
    ceux d'une RECONSTITUTION d'accident ; une vidéo d'histoire ou un « Et si » n'en a pas (son récit est gardé par les
    règles du récit et la fiche des faits)."""
    if str(script.get("format") or "") in ("histoire", "et_si"):
        return set()
    t = " ".join(_phrases(script)[:-1])
    derniers = {}
    for phrase in _phrases(script)[:-1]:
        if stat_generale(phrase):
            continue
        phrase = en_chiffres(phrase)
        # (r16 : « 31 personnes périssent » = « 31 morts » ; avant, « le nouveau texte a perdu 31 morts » → « à vérifier »)
        for m in re.finditer(r"\b(\d{1,6})\s+(morts?|décès|tués?|victimes?|blessés?|disparus?|personnes?)\b(?:\s+\S+){0,2}?\s*"
                             r"(périssent|ont péri|meurent|sont mortes|sont décédées|perdent la vie|ont perdu la vie|"
                             r"sont tuées|ont été tuées|sont blessées|ont été blessées|sont portées disparues)?", phrase):
            unite, verbe = m.group(2), m.group(3) or ""
            if partiel(phrase, m.end(2)):                    # (r15 : « 4 blessés dans un état critique » ≠ le bilan)
                continue
            if re.match(r"mort|décès|tué|victime", unite) or re.match(r"pér|meur|.*mort|.*décéd|.*vie|.*tué", verbe):
                nom = "morts"
            elif unite.startswith("bless") or "bless" in verbe:
                nom = "blessés"
            elif unite.startswith("disparu") or "dispar" in verbe:
                nom = "disparus"
            else:
                continue                                       # (« 6 personnes » sans verbe : pas un bilan)
            derniers[nom] = f"{m.group(1)} {nom}"
    faits = {f"« {v} »" for v in derniers.values()}
    for nom, motif in (("le choc", CHOC), ("l'incendie", FEU), ("l'explosion", EXPLOSION), ("le renversement", RENVERSE)):
        if re.search(motif, t):
            faits.add(nom)
    return faits



# ======================================================== RIEN D'INVENTÉ, TOUT VÉRIFIÉ DANS LA PRESSE (29/11, priorité de l'auteur)
# L'auteur : « la vidéo doit être une reconstruction PRÉCISE des événements et les faits doivent être bien RÉELS ». Deux
# protections de plus, pour toutes les vidéos :
#  - `inventions` : un événement montré dans la scène (explosion, choc, renversement, feu, effondrement, naufrage) que le
#    texte ne raconte NULLE PART est inventé → retiré (`retirer_inventions`, au début de `corriger`) et compté par `verifier`
#    (une correction qui en ajoute un est donc annulée par la garde) ;
#  - `non_sources` : chaque fait de la fiche (chiffre du bilan, choc, feu, explosion, renversement, qui percute) doit se
#    retrouver dans au moins un article (français ou anglais) ; sinon la phrase est revérifiée par une 2e IA contre les
#    articles, et ce qui reste sans source est un problème GRAVE (jamais publié seul).
INVENTE = {            # action de la scène → mots du texte qui la justifient
    "exploser": EXPLOSION,
    "heurter": CHOC,
    "se_coucher": RENVERSE + r"|renvers|chavir|tonneau|couch[ée]",
    "tonneau": RENVERSE + r"|renvers|tonneau",
    "bruler": FEU + "|" + EXPLOSION,
    "effondrer": r"effondr|[ée]croul|d[ée]trui|ras[ée]|s[ée]isme|tremblement de terre|ruine|décombres",
    "couler": r"coul[ée]|sombr|naufrag|chavir|englouti",
}
SOURCE = {             # fait de la fiche → mots attendus dans les ARTICLES (français ou anglais)
    "choc": CHOC + r"|crash|collid|collision|hit |rammed|struck|smash",
    "explosion": EXPLOSION + r"|blast|exploded|explosion|detonat",
    "renverse": RENVERSE + r"|renvers|overturn|flipped|rolled over|capsiz|toppl",
    "feu": FEU + r"|fire|blaze|flame|burn|ablaze|inferno",
    "percute:voiture": r"voiture|automobil|conducteur|car\b|driver|vehicle",
    "percute:moto": r"moto|scooter|motorcycl|motorbike",
    "percute:bus": r"\bbus\b|autocar|coach",
    "percute:camion": r"camion|poids lourd|truck|lorry",
}


def _texte(script):
    return " ".join(_phrases(script)[:-1])


def inventions(script, anim=None):
    """(action, objet) des événements montrés que le texte ne raconte nulle part."""
    anim = script.get("animation") if anim is None else anim
    t = _texte(script)
    hors = []
    from . import temoins
    vu = {"se_coucher": "renverse", "tonneau": "renverse", "bruler": "feu", "heurter": "choc"}
    for sc in _scenes3d(anim):
        for a in sc.get("actions") or []:
            motif = INVENTE.get(a.get("faire"))
            if motif and not re.search(motif, t) and not temoins.confirme(script.get("_visuel"), vu.get(a.get("faire"), "")):
                hors.append((a.get("faire"), a.get("objet")))
    return list(dict.fromkeys(hors))


def retirer_inventions(script, journal=print):
    """Retire de la scène les événements que le texte ne raconte pas (rien d'inventé). Renvoie le nombre retiré."""
    hors = set(inventions(script))
    n = 0
    for sc in _scenes3d(script.get("animation")):
        avant = len(sc.get("actions") or [])
        sc["actions"] = [a for a in sc.get("actions") or [] if (a.get("faire"), a.get("objet")) not in hors]
        n += avant - len(sc["actions"])
    for faire, objet in sorted(hors, key=str):
        journal(f"  📏 cohérence : « {faire} » de « {objet} » retiré (le texte ne raconte pas cet événement : rien d'inventé)")
    return n


def _articles_texte(articles):
    return " ".join(f"{a.get('titre') or ''} {a.get('texte') or ''}" for a in articles or []).lower()


_EN = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_DIZ_EN = {20: "twenty", 30: "thirty", 40: "forty", 50: "fifty", 60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety"}
_ENVIRON = {10: "dizaine", 12: "douzaine", 15: "quinzaine", 20: "vingtaine", 30: "trentaine", 40: "quarantaine", 50: "cinquantaine",
            60: "soixantaine", 100: "centaine"}


def nombre_ecrit(n):
    """Les façons dont un article peut écrire ce nombre (r13 : « 40 ambulances » introuvable, l'article disait « une
    quarantaine d'ambulances » / « forty ambulances ») : en lettres français et anglais, et « une quarantaine » (environ)."""
    from .nombres import en_lettres
    formes = {en_lettres(n).lower(), en_lettres(n).lower().replace("-", " ")}
    if n < 20:
        formes.add(_EN[n])
    elif n < 100:
        d, u = divmod(n, 10)
        formes.add(_DIZ_EN[d * 10] + (f"-{_EN[u]}" if u else ""))
    if n in _ENVIRON:
        formes |= {_ENVIRON[n], f"about {n}", f"around {n}", f"some {n}", f"près de {n}", f"environ {n}"}
    if n == 12:
        formes.add("dozen")
    return {f for f in formes if len(f) >= 3}


def non_sources(script, articles):
    """Faits de la fiche introuvables dans les articles : [(phrase, quoi)]. Sans articles lisibles : rien à juger ([])."""
    art = _articles_texte(articles)
    if len(art) < 300:
        return []
    manque = []
    for f in contrat(script):
        c = f["cle"]
        if c.startswith("chiffre:"):
            n = c.split(":")[1]
            ok = re.search(rf"(?<![\d,.]){n}(?![\d])", art) or re.search(rf"(?<![\d,.]){n}(?![\d])", art.replace(" ", "").replace(" ", ""))
            ok = ok or any(m in art for m in nombre_ecrit(int(n)))
        elif c in SOURCE:
            from . import temoins                     # (29/11) un fait VU sur les vidéos / photos de l'événement est sourcé
            ok = re.search(SOURCE[c], art) or temoins.confirme(script.get("_visuel"), c)
        else:
            continue
        if not ok:
            manque.append((f.get("phrase"), f["quoi"]))
    return manque


def sourcer_texte(script, articles, journal=print):
    """Étape texte : les phrases dont un fait est introuvable dans les articles sont revérifiées par une 2e IA contre les
    articles (corrigées ou retirées). Renvoie les faits toujours sans source (gardés dans `script["_non_sources"]`)."""
    manque = non_sources(script, articles)
    phrases = sorted({i for i, _ in manque if isinstance(i, int)})
    if phrases:
        journal("  🔎 faits introuvables dans les articles : " + " ; ".join(q for _, q in manque) + " — phrases revérifiées")
        try:
            from . import ecrire
            ecrire.verifier(script, articles, journal, seulement=phrases)
        except Exception as e:
            journal(f"  revérification impossible ({str(e)[:60]})")
        manque = non_sources(script, articles)
    script["_non_sources"] = [q for _, q in manque]
    if manque:
        journal("  ⚠️ faits toujours sans source : " + " ; ".join(script["_non_sources"]))
    else:
        journal("  ✅ chaque fait de la vidéo se retrouve dans les articles")
    return script["_non_sources"]
