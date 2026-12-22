"""Texte propre avant la voix, pour toutes les vidéos : phrases collées séparées, phrase-fleuve coupée là où c'est sûr, Markdown,
nombres à la française, anglicismes ; aide pour les nombres du bilan (`en_chiffres`, `partiel`, `stat_generale`) et la question
finale (une seule, à la fin)."""
import re

UNITES_BILAN = r"morts?|décès|victimes?|blessés?|personnes?|ambulances?|véhicules?|voitures?|maisons?|habitants?|familles?|disparus?"


def compte_utile(n, unite):
    """Un chiffre du bilan à afficher : toujours pour les personnes ; pour les choses (voitures, maisons…) à partir de 3
    (« deux voitures » écrit en lettres n'est pas un bilan)."""
    return int(n) >= 3 or bool(re.match(r"mort|décès|victime|bless|personne|disparu", unite))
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


# ------------------------------------------------------------------------------------------------------------ le texte
def question_finale(script):
    """La question de la carte finale = la DERNIÈRE question dite (sans « Dis-le en commentaire », déjà sur la carte)."""
    ph = script.get("phrases") or []
    q = next((p.get("ecrit") or "" for p in reversed(ph) if "?" in (p.get("ecrit") or "")), "") or script.get("question") or ""
    q = re.sub(r"\s*dis[- ]le (?:nous )?en commentaires?\s*[!.]*\s*$", "", q, flags=re.I).strip()
    return q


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


_ENVIRON = {10: "dizaine", 12: "douzaine", 15: "quinzaine", 20: "vingtaine", 30: "trentaine", 40: "quarantaine", 50: "cinquantaine",
            60: "soixantaine", 100: "centaine"}

