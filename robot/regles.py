"""Règles vérifiées sur CHAQUE vidéo, avant le dessin puis sur la vidéo finie.

`verifier` les passe toutes ; `reparer` ne corrige QUE les passages fautifs ; tout est ensuite revérifié.
(22/12, n° 9 : 7 vidéos refaites ou bloquées par des alertes FAUSSES) les règles sont rangées en deux classes :
  - FOND : un fait faux, une date fausse, une phrase cassée, une image décalée de la voix → réparé, sinon la vidéo est
    « à vérifier » ;
  - AVIS (`AVIS`) : style, présentation, ou contrôle qui s'est déjà trompé → réparé quand c'est possible, sinon seulement
    SIGNALÉ dans la fiche de la vidéo, jamais bloquant.
"""
import re
import os

from . import commun, controle, ecrire, ia, nombres, protection

AVIS = {
    # contrôles qui se sont trompés sur de vraies vidéos (25 versions relues le 22/12)
    "sans_verbe", "evenement_double", "non_montre", "repetition", "redite", "remplissage", "mot_inconnu_titre",
    # présentation : à améliorer, jamais une raison de retenir la vidéo
    "accroche", "accroche_longue", "accroche_datee", "accroche_sans_article", "hashtags", "titre_decousu",
    "emoji_generique", "emoji_repete", "emoji_deplace", "motion_superposees", "motion_vide", "planche_citation", "planche_role",
    "planche_chiffre", "planches_identiques", "faux_ami", "motif_invente", "question_double", "mention_longue", "caracteres",
}


def bloque(pb):
    """Vrai si ce problème retient la vidéo (règle de FOND)."""
    return pb.get("regle") not in AVIS

MOIS = "janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre"
_VOUS = re.compile(r"\b(vous|votre|vos|imaginez|découvrez|regardez|dites|pensez-vous|saviez-vous)\b", re.I)


class _Vouvoiement:
    """« vous » adressé au spectateur ; les CITATIONS entre guillemets (« merci pour votre soutien ») ne comptent pas."""
    @staticmethod
    def search(t):
        # (04/12, vidéo Nvidia : « ‘Vous avez vendu notre technologie…’ » de la sénatrice pris pour un vouvoiement)
        t = re.sub(r"«[^»]*»|\"[^\"]*\"|“[^”]*”|‘[^’]*’|(?<![A-Za-zÀ-ÿ])'[^']{8,}'(?![A-Za-zÀ-ÿ])", " ", t or "")
        # (05/12, Nvidia : une citation coupée en deux phrases) : la fin d'une citation ouverte avant (« … vous … » sans « au
        # début) et le début d'une citation qui se ferme après (« … sans ») ne comptent pas non plus
        t = re.sub(r"^[^«“]*[»”]|[«“][^»”]*$", " ", t)
        return _VOUS.search(t)


VOUVOIEMENT = _Vouvoiement()


def _texte_articles(articles):
    return " ".join(f"{a.get('titre', '')} {a.get('resume', '')} {a.get('texte', '')}" for a in articles or []).lower()


MOIS_EN = dict(zip("janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
                   "january february march april may june july august september october november december".split()))


def date_dans(date, articles_bas):
    """(27/12, Magellan : « 20 septembre 1519 » jugé absent, alors que Wikipédia écrit « le 10 août 1519, mais doit attendre le 20 septembre »
    et la page anglaise « 20 September 1519 ») la date est écrite telle quelle, en anglais, ou jour et mois avec l'année tout près."""
    if date.lower() in articles_bas:
        return True
    j, mois, an = date.lower().split()
    n, en = re.sub(r"\D", "", j), MOIS_EN.get(mois.replace("aout", "août").replace("fevrier", "février").replace("decembre", "décembre"), mois)
    if re.search(rf"\b{n}(?:st|nd|rd|th)? {en},? {an}\b|\b{en} {n}(?:st|nd|rd|th)?,? {an}\b", articles_bas):
        return True
    # sans année à côté du jour : la dernière année écrite AVANT doit être la bonne (sinon c'est peut-être une autre année)
    for m in re.finditer(rf"(?<!\d){n}(?:er)? {mois}\b(?! \d{{3,4}}\b)|(?<!\d){n} {en}\b(?!,? \d{{3,4}}\b)|\b{en} {n}\b(?!,? \d{{3,4}}\b)", articles_bas):
        annees = re.findall(r"(?<!\d)1\d{3}(?!\d)|(?<!\d)20\d{2}(?!\d)", articles_bas[max(0, m.start() - 600):m.start()])
        if annees and annees[-1] == an:
            return True
    return False


def dates_douteuses(phrase, articles_bas):
    """Dates complètes (« 18 janvier 2025 ») et années (« 2025 ») de la phrase qui n'apparaissent dans AUCUN article."""
    out = []
    for d in re.findall(rf"\b\d{{1,2}}(?:er)? (?:{MOIS}) \d{{4}}\b", phrase, re.I):
        if not date_dans(d, articles_bas):
            out.append(d)
    for an in re.findall(r"\b(?:19|20)\d{2}\b", phrase):
        if an not in articles_bas and not any(an in d for d in out):
            out.append(an)
    return out


# Unités anglo-saxonnes (vidéo des marées du 25/11 : « 2,8 ft », « 20-30 ft », « 2,9 pieds ») → unités françaises
UNITES = {"ft": (0.3048, "m"), "feet": (0.3048, "m"), "foot": (0.3048, "m"), "pieds": (0.3048, "m"), "pied": (0.3048, "m"),
          "mi": (1.609, "km"), "miles": (1.609, "km"), "mile": (1.609, "km"), "lb": (0.4536, "kg"), "lbs": (0.4536, "kg"),
          "livres": (0.4536, "kg"), "inches": (2.54, "cm"), "inch": (2.54, "cm"), "pouces": (2.54, "cm"), "mph": (1.609, "km/h")}
_NOMBRE = r"\d+(?:[.,]\d+)?"
_RE_UNITE = re.compile(rf"\b({_NOMBRE})(?:\s*(?:-|à|to)\s*({_NOMBRE}))?\s*({'|'.join(sorted(UNITES, key=len, reverse=True))})\b", re.I)


def _arrondi(x):
    return f"{x:.0f}" if x >= 5 else f"{x:.1f}".replace(".", ",").replace(",0", "")


def convertir_unites(t):
    """« 20-30 ft » → « 6 à 9 m », « 2,8 ft » → « 0,9 m », « 300 miles » → « 483 km » ; déjà converti dans la phrase
    (« 30 pieds, soit 9 mètres ») : seule la mesure française reste (« 9 mètres », vidéo de l'Arche du 25/11)."""
    t = re.sub(rf"\b{_NOMBRE}(?:\s*(?:-|à)\s*{_NOMBRE})?\s*(?:{'|'.join(UNITES)})\b\s*,?\s*(?:soit|ou|c'est-à-dire|environ)?\s*\(?"
               rf"(?=(?:environ\s+)?{_NOMBRE}\s*(?:m|km|kg|cm|mètres?|kilomètres?|kilos?|kilogrammes?|centimètres?)\b)", "", t or "",
               flags=re.I)
    if "(" not in t:                                          # parenthèse fermante restée seule : « 483 km) » → « 483 km »
        t = re.sub(rf"({_NOMBRE}\s*(?:m|km|kg|cm|mètres?|kilomètres?|kilos?)\b)\)", r"\1", t)
    def rep(m):
        k, u = UNITES[m.group(3).lower()]
        a = float(m.group(1).replace(",", ".")) * k
        if m.group(2):
            b = float(m.group(2).replace(",", ".")) * k
            return f"{_arrondi(a)} à {_arrondi(b)} {u}"
        return f"{_arrondi(a)} {u}"
    return _RE_UNITE.sub(rep, t or "")


def _sans_accents(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", (t or "").lower()) if unicodedata.category(c) != "Mn")


_PETITS = set("""cette elles leurs aussi alors avant apres après depuis entre encore toute toutes autres comme selon
quand plus moins tres très avoir etre être fait faire sont était etait peut veut doit dans pour avec sans sous vers chez
leur notre votre quelle quelque chose aujourd'hui demain hier toujours jamais vraiment beaucoup""".split())


def hors_sujet(ph, articles, script=None):
    """(Vidéo Nvidia du 05/12 : « En deux mille vingt-cinq, on va avoir une éclipse totale du soleil… » au milieu d'une
    affaire de puces de contrebande, laissée à 75/100) : indices des phrases qui ne parlent PAS du sujet. Une phrase est hors
    sujet quand la PLUPART de ses noms propres (2 au moins : « Texas, Oklahoma, Canada ») ne se retrouvent ni dans les articles
    ni dans le reste du texte, ou quand aucun ne s'y trouve et que peu de ses mots importants y sont, ou quand presque aucun
    de ses mots importants (5 lettres au moins) n'y est (moins de 20 %). Jamais l'accroche ni la question finale."""
    script = script or {}
    autour = " ".join([_texte_articles(articles), str(script.get("titre") or ""), str(script.get("sujet_titre") or ""),
                       str((script.get("_dossier") or {}).get("essentiel") or "")])
    if script.get("_dossier"):
        import json as _json
        autour += " " + _json.dumps(script["_dossier"], ensure_ascii=False)
    niche = script.get("format") in ("histoire", "et_si")
    out = []
    for i in range(1, len(ph) - 1):
        e = ph[i].get("ecrit") or ""
        reste = " ".join(q.get("ecrit") or "" for k, q in enumerate(ph) if k != i)
        base = _sans_accents((autour + " " + reste).lower())
        noms = {_sans_accents(m.lower()) for m in re.findall(r"(?<!^)(?<![.!?] )\b[A-ZÀ-Ý][a-zà-ÿ]{2,}", e)}
        mots = {_sans_accents(m.lower()) for m in re.findall(r"[A-Za-zÀ-ÿ]{5,}", e)} - _PETITS
        if not mots:
            continue
        absents = sum(1 for m in noms if m not in base)
        part = sum(1 for m in mots if m[:6] in base) / len(mots)
        if niche:
            # (15/12, Rome : « Pourtant, en 180, la mort de Marc Aurèle clôt brutalement cet âge d'or » retirée : Marc
            # Aurèle n'était pas dans les 12 000 premiers signes de la page Wikipédia) : dans les niches, le récit raconte
            # un grand sujet dont les pages ne sont lues qu'en partie ; un nom absent ne suffit pas, il faut que PRESQUE
            # aucun mot de la phrase ne parle du sujet
            if part < 0.15 and (not noms or absents == len(noms)):
                out.append(i)
        elif (noms and absents == len(noms) and part < 0.35) or (absents >= 2 and absents > len(noms) / 2) or part < 0.2:
            out.append(i)
    return out


from .liste_controle import CODES as LC_CODES


RECIT_CODES = {"exemple_recopie", "fait_contredit", "phrase_mal_bornee", "sans_verbe", "phrase_collee", "parle_des_sources", "accroche_datee", "accroche_longue", "annee_recule",
               "evenement_double", "date_fausse", "nom_anglais", "periode_a_l_envers",
               "accroche_sans_article", "annee_negative", "frise_fausse", "annee_affichee"}


def frise_et_horloge(script):
    """(16/12, vidéo de Rome : frise « 390 av. J.-C. – 390 », horloge « 31 av. J.-C. » pendant « en -32 », « 264 » pendant
    la fondation de l'Empire) : la frise va de la 1re à la dernière année RACONTÉE, et pendant chaque phrase datée l'horloge
    montre l'année DITE."""
    from .histoire import annees_dites, annees_effectives, nom_annee
    anim = script.get("animation") or {}
    ph = script.get("phrases") or []
    dites = [(annees_dites(p.get("ecrit")) or [None])[0] for p in ph]
    # (20/12, Chute de Rome : « Sous le règne de Trajan au IIe siècle » fait partie du récit : la frise qui part de 100 était
    # juste et la règle la disait fausse → 49/100) les années des règnes nommés comptent aussi
    vues = [a for p in ph for a in (annees_effectives(p.get("ecrit"))[:1]) if isinstance(a, int)]
    out = []
    fr = anim.get("frise") if isinstance(anim.get("frise"), dict) else None
    if fr and len(vues) >= 2 and isinstance(fr.get("debut"), int) and isinstance(fr.get("fin"), int):
        marge = max(50, (max(vues) - min(vues)) // 4)
        if fr["debut"] > min(vues) or fr["fin"] < max(vues) or fr["debut"] < min(vues) - marge or fr["fin"] > max(vues) + marge:
            out.append(dict(regle="frise_fausse", ecran=None, message=f"frise du bas « {fr.get('debut_txt')} – {fr.get('fin_txt')} » "
                            f"alors que le récit va de {nom_annee(min(vues))} à {nom_annee(max(vues))}"))
    chrono = [c for c in anim.get("chrono") or [] if isinstance(c, dict)]
    for k, a in enumerate(dites):
        if a is None or k == 0 or k == len(ph) - 1:
            continue
        vals = [str(c.get("heure") or "") for c in chrono
                if c.get("phrase") == k or (isinstance(c.get("fin_phrase"), int) and isinstance(c.get("phrase"), int)
                                            and c["phrase"] <= k <= c["fin_phrase"])]
        if vals and nom_annee(a) not in vals:
            out.append(dict(regle="annee_affichee", ecran=k, message=f"écran {k + 1} : l'horloge montre « {vals[-1]} » "
                            f"alors que la phrase dit {nom_annee(a)}"))
    return out


def lisibilite_texte(script):
    """(19/12, Yellowstone : « aucune éruption de ce type n'est prévue pour l'instant » sans majuscule ni point) une phrase
    commence par une majuscule et finit par une ponctuation."""
    out = []
    ph = script.get("phrases") or []
    for k, p in enumerate(ph[:-1]):
        e = str(p.get("ecrit") or "").strip()
        if e and (re.match(r"[«\"'(]?[a-zà-ÿ]", e) or not re.search(r"[.!?…»\")]$", e)):
            out.append(dict(regle="phrase_mal_bornee", ecran=k, message=f"écran {k + 1} : phrase sans majuscule au début ou sans point à la fin"))
    return out


def regles_du_recit(script, articles=()):
    """Règles des vidéos d'histoire / « Et si » (chronologie.py + étiquettes de la carte)."""
    from . import recit
    fmt = script.get("format")
    if not recit.est_niche(fmt):
        return []
    from . import chronologie as CH
    out = []
    for f in CH.problemes(script, articles, fmt):
        if f["grave"] and f["code"] in RECIT_CODES:
            out.append(dict(regle=f["code"], ecran=f["phrase"], message=f"écran {f['phrase'] + 1} : {f['texte']}"))
    for f in script.get("_preuves") or []:            # (19/12) phrase contredite par le passage de ses sources
        k = f.get("phrase")
        # (23/12) retrouvée par son TEXTE : une phrase ajoutée ou retirée avant elle change son numéro, la faute se perdait
        k = next((j for j, q in enumerate(script.get("phrases") or []) if q.get("ecrit") == f.get("texte")), None)
        if k is not None:
            out.append(dict(regle="fait_contredit", ecran=k, message=f"écran {k + 1} : fait contredit par les sources ({f.get('raison', '')})"))
    out += lisibilite_texte(script)
    anim = script.get("animation") or {}
    if anim.get("style") == "histoire":
        from . import noms_fr
        vus = set()
        for sc in anim.get("scenes") or []:
            for fo in sc.get("formes") or []:
                e = str(fo.get("etiquette") or "")
                if e and e not in vus and noms_fr.anglais(e):
                    vus.add(e)
                    out.append(dict(regle="nom_anglais", ecran=None, message=f"territoire écrit en anglais : « {e} »"))
        out += frise_et_horloge(script)
        per = anim.get("periode") or []
        if isinstance(per, (list, tuple)) and len(per) == 2 and all(isinstance(x, int) for x in per) and per[0] > per[1]:
            out.append(dict(regle="periode_a_l_envers", ecran=None, message=f"période affichée à l'envers : {per[0]} – {per[1]}"))
    return out


def verifier(script, articles, hashtags=None, duree=None, description=None, question=None, video=None):
    """Toutes les règles sur la vidéo entière. Renvoie [{regle, ecran (indice ou None), message}] ; [] = tout est bon
    (`bloque(pb)` dit si le problème retient la vidéo). `video` : la vidéo finie (règle « écran figé »)."""
    from . import affichage, defauts as DF, liste_controle as LC, texte_propre as TP, tout_montre as TM
    from .montage import REMPLACER
    ph = script["phrases"]
    pb = []

    def ajoute(regle, i, message, **plus):
        pb.append(dict(regle=regle, ecran=i, message=(f"écran {i + 1} : " if isinstance(i, int) else "") + message, **plus))
    ecrit = [p.get("ecrit") or "" for p in ph]
    # ---- ce qui est dit est montré, à temps
    for i in TM.non_montrees(script):
        ajoute("non_montre", i, "rien de ce qui est dit n'est montré à l'écran")
    if video and os.path.exists(video):
        for i, a, b in TM.ecrans_figes(video, script):
            ajoute("ecran_fige", i, f"image figée de {a:.0f} à {b:.0f} s")
    for x in script.get("_storyboard_restant") or []:      # (20/12, porte 2) story-board que le contrôle n'a pas su réparer
        ajoute("storyboard", None, f"story-board : {x}")
    if duree is not None and duree < 61:
        ajoute("duree", None, f"vidéo de {duree:.0f} s : il faut PLUS d'1 minute")
    # ---- les faits
    bas = _texte_articles(articles)
    if bas.strip():
        for i, t in enumerate(ecrit):
            douteuses = dates_douteuses(t, bas)
            if douteuses:
                ajoute("date", i, f"date absente des sources ({', '.join(douteuses)})", dates=douteuses)
        for i in hors_sujet(ph, articles, script):
            ajoute("hors_sujet", i, f"phrase HORS SUJET (« {ecrit[i][:50]} »)")
    if script.get("verifie") is False:                     # aucune 2e IA n'a pu vérifier les faits (IA saturées)
        ajoute("texte_non_verifie", None, "faits non vérifiés par une 2e IA")
    pb += regles_du_recit(script, articles)                # ordre des dates, frise, horloge, preuves dans les sources…
    # ---- le texte
    for i, t in enumerate(ecrit):
        if VOUVOIEMENT.search(t):
            ajoute("tutoiement", i, "« vous » au lieu de « tu »")
        if re.search(r"\*|__|`", t):
            ajoute("markdown", i, "astérisques de mise en forme à l'écran")
        if i < len(ph) - 1 and phrase_coupee(t):
            ajoute("phrase_coupee", i, f"phrase coupée (« {t[-40:]} »)")
        if controle.phrase_absurde(t):
            ajoute("phrase_absurde", i, f"phrase absurde (« {t[:30]} »)")
        if _RE_UNITE.search(t):
            ajoute("unites", i, "unité anglaise (pieds, miles…)")
        if any(c in REMPLACER for c in t):
            ajoute("caracteres", i, "caractère que la police n'affiche pas")
        mal = DF.mots_inconnus(t, articles)
        if mal:
            ajoute("mot_inconnu", i, f"mot qui n'existe pas ({', '.join(mal[:3])})", mots=mal)
        if 0 < i < len(ph) - 1 and TP.remplissage(t, " ".join(x for k, x in enumerate(ecrit) if k != i)):
            ajoute("remplissage", i, f"phrase de remplissage (« {t} »)")
    for nom, t in (("question", question), ("description", description)):
        if t and VOUVOIEMENT.search(t):
            ajoute("tutoiement", None, f"{nom} : « vous » au lieu de « tu »", champ=nom)
    for i, j in repetitions(ph):
        ajoute("repetition", i, f"redit le fait de l'écran {j + 1} (« {ecrit[i][:40]} »)", avant=j)
    for garder, retirer in TP.redites(script, lambda *_: None):
        ajoute("redite", retirer, f"même fait que l'écran {garder + 1} (« {ecrit[retirer][:40]} »)", avant=garder)
    for i in TP.citations_anglaises(script):
        ajoute("citation_anglaise", i, "citation laissée en anglais")
    if not ecrit or ("?" not in ecrit[-1] and "commentaire" not in ecrit[-1].lower()):
        ajoute("question_finale", len(ph) - 1, "la dernière phrase ne pose pas de question")
    # ---- titre, accroche, description, hashtags
    if script.get("accroche") and _accroche_fautive(script["accroche"], script.get("titre", "")):
        ajoute("accroche", None, f"accroche mal écrite : « {script['accroche']} »")
    mal = DF.mots_inconnus(script.get("titre"), articles)
    if mal:
        ajoute("mot_inconnu_titre", None, f"titre : mot qui n'existe pas ({', '.join(mal[:3])})", mots=mal)
    if description is not None and not str(description).strip():
        ajoute("description", None, "description vide")
    if hashtags is not None:
        bons = TP.hashtags_propres(hashtags, script, lambda *_: None) if hashtags else []
        if [h for h in hashtags if h not in bons or not re.fullmatch(r"#[\wÀ-ÿ]{3,}", h)] or not 3 <= len(hashtags) <= 10 \
                or len(set(hashtags)) != len(hashtags):
            ajoute("hashtags", None, f"hashtags incorrects : {' '.join(hashtags)}")
    # ---- les images
    if isinstance(script.get("animation"), dict):
        restes = affichage.defauts(script["animation"])
        if restes:
            ajoute("affichage", None, f"texte technique ou coupé à l'écran : {', '.join(map(str, restes[:3]))}")
    for regle, k, k0, msg in DF.planches_fautives(script, articles):
        ajoute(regle, k0, f"planche {k + 1} : {msg}", planche=k)
    autres = LC.verifier(script, articles)
    if video and os.path.exists(video):                    # épilepsie, images noires, sous-titres trop rapides
        from . import qualite_video as QV
        autres += QV.verifier(video, script)
    autres += [dict(regle="texte_chevauche", ecran=d.get("phrase"), message=f"à {d['t']:.1f} s : {d['detail']}")
               for d in script.get("_chevauchements") or []]
    avis = []
    for x in autres:                                       # contrôles « à l'essai » : signalés seulement
        x = {k: v for k, v in x.items() if k != "bloquant"}
        if LC.bloquant(x["regle"]):
            pb.append(x)
        else:
            avis.append(x["message"])
    pb, muets_ = protection.filtrer(script, pb)            # problèmes refusés par la 2e preuve = simples avis
    script["_avis"] = sorted(set(avis + muets_) | set(script.get("_avis_texte") or []))
    return pb


CONSIGNE_TUTOIEMENT = """Réécris cette phrase d'une vidéo TikTok en TUTOYANT le spectateur (« tu », « imagine », « et toi ? »),
sans changer le sens ni les faits, même longueur. Réponds uniquement en JSON : {"ecrit": "phrase (nombres en chiffres)"}"""

CONSIGNE_REPETITION = """Cette phrase d'une vidéo TikTok redit un fait déjà raconté dans une phrase précédente (donnée aussi).
Réécris-la pour qu'elle ne garde QUE ce qu'elle apporte de nouveau (lieu, détail, conséquence), sans redire le fait déjà dit
ni réutiliser son verbe. Même sens, faits inchangés, phrase simple au présent, 8 mots au moins. Réponds uniquement en JSON :
{"ecrit": "phrase (nombres en chiffres)"}"""

# un même événement raconté deux fois (Gizeh r5 du 28/11 : « se renverse à Warraq. » puis « Le camion se renverse
# directement sur cette voie rapide ») ; « une deuxième explosion », « encore » = un nouveau fait, pas une répétition
FAITS = (r"renvers", r"explos", r"effondr", r"percut", r"chavir", r"prend(?:s|nent)? feu|s'enflamm|s'embras", r"d[ée]raill",
         r"s'[ée]cras", r"\bcoul(?:e|ent)\b", r"\bfrein(?:e|ent|age)\b", r"c[ôo]tes? (?:fractur|cass)")   # (Da Nang, 04/12)
NOUVEAU_FAIT = r"deuxi[èe]me|seconde?|nouvelle?|autres?|encore|[àa] (?:son|leur) tour|aussi|[ée]galement|puis"


def repetitions(ph):
    """Indices des phrases (ni l'accroche, ni la question finale) qui redisent un fait d'une phrase d'avant : [(i, j)]."""
    out = []
    for i in range(2, len(ph) - 1):
        t = (ph[i].get("ecrit") or "").lower()
        if re.search(NOUVEAU_FAIT, t):
            continue
        for motif in FAITS:
            if not re.search(motif, t):
                continue
            j = next((j for j in range(1, i) if re.search(motif, (ph[j].get("ecrit") or "").lower())), None)
            if j is not None:
                out.append((i, j)); break
    return out


CONSIGNE_DATE = """Cette phrase d'une vidéo TikTok contient une date qui n'apparaît dans aucun article. Corrige-la d'après les
extraits d'articles donnés (la date exacte qu'ils citent). Si les articles ne donnent pas la date, retire seulement la date
douteuse. Ne change rien d'autre. Réponds uniquement en JSON : {"ecrit": "phrase corrigée (nombres en chiffres)"}"""


def _contexte(articles, phrase, n=1500):
    """Passages des articles qui parlent de la même chose que la phrase (mots en commun), pour corriger une date."""
    mots = {m for m in re.findall(r"\w{5,}", phrase.lower())}
    morceaux = []
    for a in articles or []:
        for bout in re.split(r"(?<=[.!?])\s+", a.get("texte") or a.get("resume") or ""):
            if len(mots & set(re.findall(r"\w{5,}", bout.lower()))) >= 2:
                morceaux.append(bout)
    return " ".join(morceaux)[:n]


def _sans_date(phrase, douteuses):
    """Dernier recours sûr : la date douteuse est retirée (« le 18 janvier 2025 » → « le 18 janvier ») ; le petit mot qui
    l'introduit part avec elle (04/12, vidéo Nvidia : « dirige Nvidia depuis 1993. » → « dirige Nvidia depuis. »)."""
    for d in douteuses:
        if re.fullmatch(r"(?:19|20)\d{2}", d):
            phrase = re.sub(rf"\s*\b(?:(?:depuis|en|dès|jusqu'en|avant|après|de|à partir de)\s+)?(?:l'année\s+)?{d}\b", "", phrase, flags=re.I)
        else:
            phrase = phrase.replace(d, re.sub(r"\s+\d{4}$", "", d))
    return re.sub(r"\s{2,}", " ", phrase).replace(" ,", ",").strip()


def reparer(script, problemes, articles, R, journal=print, sujet=None):
    """Corrige SEULEMENT les passages fautifs. Renvoie (phrases dont le TEXTE a changé → voix à refaire, écrans dont l'IMAGE
    a changé, champs changés {"hashtags", "question", "description"})."""
    ph = script["phrases"]
    textes, images_, champs = set(), set(), set()
    from . import tout_montre as TM
    a_montrer = sorted({x["ecran"] for x in problemes if x["regle"] == "non_montre" and x.get("ecran") is not None})
    if a_montrer and TM.montrer(script, a_montrer, journal):
        images_.add(-1)
    figes = sorted({x["ecran"] for x in problemes if x["regle"] == "ecran_fige" and x.get("ecran") is not None})
    if figes and TM.relancer(script, figes, journal):
        images_.add(-1)
    for pb in problemes:
        r, i = pb["regle"], pb.get("ecran")
        if r == "tutoiement" and i is not None:
            nouveau = _demander(CONSIGNE_TUTOIEMENT, ph[i]["ecrit"], journal)
            if nouveau and not VOUVOIEMENT.search(nouveau):
                _changer(ph[i], nouveau); textes.add(i)
        elif r == "tutoiement" and pb.get("champ"):
            nouveau = _demander(CONSIGNE_TUTOIEMENT, script.get(pb["champ"]) or "", journal)
            if nouveau and not VOUVOIEMENT.search(nouveau):
                script[pb["champ"]] = nouveau; champs.add(pb["champ"])
        elif r == "date" and i is not None:
            texte = f"PHRASE : {ph[i]['ecrit']}\nDATE DOUTEUSE : {', '.join(pb['dates'])}\nARTICLES : {_contexte(articles, ph[i]['ecrit'])}"
            nouveau = _demander(CONSIGNE_DATE, texte, journal)
            if not nouveau or dates_douteuses(nouveau, _texte_articles(articles)):
                nouveau = _sans_date(ph[i]["ecrit"], pb["dates"])          # sûr : la date douteuse est retirée
            if nouveau != ph[i]["ecrit"]:
                journal(f"  règle « date », écran {i + 1} : « {ph[i]['ecrit']} » → « {nouveau} »")
                _changer(ph[i], nouveau); textes.add(i)
        elif r == "markdown" and i is not None:
            _changer(ph[i], ph[i]["ecrit"]); textes.add(i)
        elif r == "phrase_coupee" and i is not None:
            texte = f"PHRASE : {ph[i]['ecrit']}\nARTICLES : {_contexte(articles, ph[i]['ecrit'])}"
            nouveau = _demander(CONSIGNE_COUPEE, texte, journal)
            if not nouveau or phrase_coupee(nouveau) or controle.phrase_absurde(nouveau):
                nouveau = _FIN_COUPEE.sub("", ph[i]["ecrit"].strip().strip(".")).strip(" ,;:") + "."   # sûr : la fin coupée part
            if 0 < i < len(ph) - 1 and (controle.phrase_absurde(nouveau) or len(nouveau.split()) < 4) \
                    and protection.peut_retirer(script, i, "phrase_coupee", pb.get("message", ""), articles, journal):
                journal(f"  règle « phrase coupée » : écran {i + 1} retiré (« {ph[i].get('ecrit', '')[:40]} »)")
                commun.retirer_phrase(script, i)
                return textes, images_ | {-1}, champs
            journal(f"  règle « phrase coupée », écran {i + 1} : « {ph[i]['ecrit']} » → « {nouveau} »")
            _changer(ph[i], nouveau); textes.add(i)
        elif r == "hors_sujet" and i is not None and 0 < i < len(ph) - 1:
            # (Nvidia du 05/12) une phrase qui parle d'autre chose est RETIRÉE (jamais réécrite : on ne sait pas d'où elle vient)
            # (15/12, B) une phrase du récit ne part qu'avec une 2e preuve
            if not protection.peut_retirer(script, i, "hors_sujet", pb.get("message", ""), articles, journal):
                continue
            journal(f"  règle « hors sujet » : écran {i + 1} retiré (« {ph[i].get('ecrit', '')[:60]} »)")
            commun.retirer_phrase(script, i)
            return textes, images_ | {-1}, champs
        elif r == "phrase_absurde" and i is not None and 0 < i < len(ph) - 1:
            # la phrase est retirée (le reste de la vidéo ne bouge pas) ; écran remonté : la durée est revérifiée ensuite
            journal(f"  règle « phrase absurde » : écran {i + 1} retiré (« {ph[i].get('ecrit', '')[:40]} »)")
            commun.retirer_phrase(script, i)
            return textes, images_ | {-1}, champs              # indices décalés : on revérifie tout au tour suivant
        elif r == "repetition" and i is not None and 0 < i < len(ph) - 1:
            j = pb.get("avant") if isinstance(pb.get("avant"), int) and pb["avant"] < len(ph) else max(0, i - 1)
            nouveau = _demander(CONSIGNE_REPETITION, f"PHRASE D'AVANT : {ph[j]['ecrit']}\nPHRASE À RÉÉCRIRE : {ph[i]['ecrit']}", journal)
            if nouveau and len(nouveau.split()) >= 6 and (i, j) not in repetitions(ph[:i] + [dict(ph[i], ecrit=nouveau)] + ph[i + 1:]) \
                    and not controle.phrase_absurde(nouveau):
                journal(f"  règle « répétition », écran {i + 1} : « {ph[i]['ecrit']} » → « {nouveau} »")
                _changer(ph[i], nouveau); textes.add(i)
            elif protection.peut_retirer(script, i, "repetition", pb.get("message", ""), articles, journal):
                journal(f"  règle « répétition » : écran {i + 1} retiré (« {ph[i].get('ecrit', '')[:40]} »)")
                commun.retirer_phrase(script, i)
                return textes, images_ | {-1}, champs
        elif r == "unites" and i is not None:
            nouveau = convertir_unites(ph[i]["ecrit"])
            if nouveau != ph[i]["ecrit"]:
                journal(f"  règle « unités », écran {i + 1} : « {ph[i]['ecrit']} » → « {nouveau} »")
                _changer(ph[i], nouveau); textes.add(i)
        elif r == "accroche":
            from .phonetique import avec_accents       # (20/12, Chute de Rome : « EMPIRE GEANT » : seul l'accent manquait)
            corrigee = avec_accents(script["accroche"])
            script["accroche"] = corrigee if corrigee != script["accroche"] and not _accroche_fautive(corrigee, script.get("titre", "")) \
                else accroche_de_secours(script.get("titre"))
            champs.add("accroche")
        elif r == "texte_non_verifie":                       # nouvel essai de vérification des faits
            avant = [p.get("ecrit") for p in ph]
            ecrire.verifier(script, articles, journal)
            if len(ph) != len(avant):
                return textes | set(range(len(ph))), images_ | {-1}, champs
            textes |= {k for k, p in enumerate(ph) if p.get("ecrit") != avant[k]}
            for k in textes:
                _changer(ph[k], ph[k]["ecrit"])
        elif r == "caracteres" and i is not None:            # remplacés à l'affichage aussi : seul l'écran est refait
            from .montage import affichable
            for k in ("ecrit", "ecran"):
                if ph[i].get(k):
                    ph[i][k] = affichable(ph[i][k])
            ph[i].pop("_sig", None); images_.add(i)
        elif r == "question_finale":
            # (20/12, Rome empire) jamais « fait ? Dis-le en commentaire ! » : la question est une phrase à elle, à la fin
            commun.question_a_la_fin(script)
            journal(f"  règle « question finale » : question ajoutée en dernière phrase (« {ph[-1]['ecrit'][:50]} »)")
            return textes | {len(ph) - 1}, images_ | {-1}, champs
        elif r == "description":
            script["description"] = f"{script.get('titre', '')} 👀".strip(); champs.add("description")
        elif r == "citation_anglaise" and i is not None:
            from . import texte_propre as TP
            TP.citations_en_francais(script, journal, articles)
            if i in TP.citations_anglaises(script) and 0 < i < len(ph) - 1 \
                    and protection.peut_retirer(script, i, "citation_anglaise", pb.get("message", ""), articles, journal):
                journal(f"  règle « citation en anglais » : écran {i + 1} retiré (« {ph[i].get('ecrit', '')[:40]} »)")
                commun.retirer_phrase(script, i)
                return textes, images_ | {-1}, champs
            _changer(ph[i], ph[i]["ecrit"]); textes.add(i)
        elif r in ("redite", "remplissage") and i is not None and 0 < i < len(ph) - 1:
            if controle._duree_sans(ph, i) < 61:
                continue                                  # trop court sans elle : la réparation la remplace par un fait
            if not protection.peut_retirer(script, i, r, pb.get("message", ""), articles, journal):
                continue
            journal(f"  règle « {r} » : écran {i + 1} retiré (« {ph[i].get('ecrit', '')[:50]} »)")
            commun.retirer_phrase(script, i)
            return textes, images_ | {-1}, champs              # indices décalés : tout est revérifié au tour suivant
        elif r == "affichage":
            from . import affichage
            affichage.nettoyer(script["animation"], journal)
            images_.add(-1)
        elif r == "nom_anglais":
            # (12/12, Mongols) étiquette de la carte en anglais : traduite (manuel → Wikidata → règles → grande IA)
            from . import noms_fr
            formes = [fo for sc in (script.get("animation") or {}).get("scenes") or [] for fo in sc.get("formes") or []]
            fr = noms_fr.traduire(sorted({str(fo.get("etiquette")) for fo in formes if noms_fr.anglais(fo.get("etiquette"))}),
                                  journal=journal)
            for fo in formes:
                if fo.get("etiquette") in fr:
                    fo["etiquette"] = fr[fo["etiquette"]][:22]
            images_.add(-1)
        elif r == "hashtags":
            champs.add("hashtags")                              # recalculés par l'appelant (ecrire.hashtags, déjà corrigé)
        elif r in LC_CODES:
            # (06/12, Fort Hood) toute la liste de contrôle est réparée d'un coup (rien d'inventé), puis tout est revérifié
            from . import liste_controle as LC
            n, changes = LC.nettoyer(script, articles, journal)
            textes |= changes
            if n:
                images_.add(-1)
            return textes, images_, champs
        # ---- (06/12, Nvidia r6)
        elif r == "mot_inconnu" and i is not None:
            nouveau = _sans_mot_inconnu(script, i, pb.get("mots") or [], articles, journal)
            if nouveau is None and 0 < i < len(ph) - 1 and not _essentielle(ph[i]["ecrit"]) \
                    and protection.peut_retirer(script, i, "mot_inconnu", pb.get("message", ""), articles, journal):
                journal(f"  règle « mot inconnu » : écran {i + 1} retiré (« {ph[i].get('ecrit', '')[:50]} »)")
                commun.retirer_phrase(script, i)
                return textes, images_ | {-1}, champs
            if nouveau:
                journal(f"  règle « mot inconnu », écran {i + 1} : « {ph[i]['ecrit']} » → « {nouveau} »")
                _changer(ph[i], nouveau); textes.add(i); _planche_suit(script, i, images_, journal)
        elif r == "mot_inconnu_titre":
            if script.get("sujet_titre") and script["sujet_titre"] != script.get("titre"):   # le titre du sujet, sans faute
                script["titre"] = str(script["sujet_titre"])[:70]
                champs.add("titre"); images_.add(-1)            # le titre est écrit à l'écran : la vidéo est remontée
        elif r in ("planche_citation", "planche_role", "planche_chiffre", "planches_identiques"):
            from . import defauts as DF
            fautes = [(x["regle"], x["planche"], x.get("ecran"), x["message"]) for x in problemes
                      if x["regle"] in ("planche_citation", "planche_role", "planche_chiffre", "planches_identiques")]
            if DF.reparer_planches(script, fautes, journal):
                images_.add(-1)
            return textes, images_, champs                      # toutes les planches réparées d'un coup : on revérifie
    return textes, images_, champs


def _essentielle(t):
    from . import controle
    return controle.porte_le_recit({}, t)


def _planche_suit(script, i, images_, journal):
    """Une phrase réécrite garde une planche qui dit la même chose qu'elle (motion design plein écran)."""
    from . import explication
    if (script.get("animation") or {}).get("style") == "explication" and explication.refaire_planches(script, {i}, journal):
        images_.add(-1)


def _sans_mot_inconnu(script, i, mots, articles, journal):
    """Phrase sans le mot qui n'existe pas : réécrite par l'IA (contrôlée), sinon le morceau de phrase qui le porte est
    retiré (« …de Huang, créant une fracture partisan ielle. » → « …de Huang. »). None = rien de sûr."""
    from . import defauts as DF, reparation
    p = script["phrases"][i]
    if articles:
        nouveau = reparation.corriger_phrase(script, i, f"le mot « {mots[0]} » n'existe pas en français : écris la phrase avec "
                                             f"des mots qui existent, même sens", articles, journal)
        if nouveau and not DF.mots_inconnus(nouveau, articles):
            return nouveau
    morceaux = re.split(r"(?<=[^\d]),\s+", p["ecrit"].rstrip(" .!"))
    garde = [m for m in morceaux if not any(re.search(r"\b" + re.escape(w) + r"\b", m) for w in mots)]
    if garde and garde != morceaux and len(" ".join(garde).split()) >= 5:
        # (12/12, Mongols r3) « En 1270, sous Kubilai Khan, stimulant le commerce. » : le morceau retiré portait le VERBE →
        # phrase cassée, bloquée ensuite par « sans verbe ». Le reste doit encore être une vraie phrase.
        from . import chronologie
        reste = ", ".join(garde).rstrip(" ,") + "."
        if chronologie.a_un_verbe(reste) and not phrase_coupee(reste):
            return reste
    return None


def accroche_de_secours(titre):
    """(15/12, Rome : « DE LA CITÉ À » : les 4 premiers mots du titre, coupés sur « à ») : le titre ENTIER s'il est court,
    sinon coupé au mot entier, sans petit mot qui pend à la fin."""
    from .affichage import couper_au_mot, finir
    t = " ".join(str(titre or "").split())
    if len(t) > 45 and len(t.split(" : ")[0].split()) >= 3:
        t = t.split(" : ")[0]                            # « De la cité à l'empire : comment Rome… »
    return (t if len(t) <= 45 else finir(couper_au_mot(t, 45))).upper()      # (26/12, « POMPÉI : LE JOUR OÙ TOUT »)


def _accroche_fautive(accroche, titre=""):
    """Accroche avec une faute (« VAGUES MORTELLES EN COASTE », 25/11) : relue par LanguageTool en minuscules ; un mot
    du titre de la vidéo n'est jamais compté comme faute. Service injoignable = pas de faute signalée."""
    try:
        from . import langue
        fautes = langue.verifier_texte(accroche.lower())
    except Exception:
        return False
    titre_bas = _sans_accents(titre)
    for f in fautes:
        mot = accroche.lower()[f["offset"]:f["offset"] + f["length"]]
        # (15/12, Rome : « rome conquiert le monde » → « rome » pris pour une faute : un nom propre relu en minuscules) :
        # un mot dont la correction ne change que la MAJUSCULE n'est pas une faute
        if any(str(r.get("value", "")).lower() == mot for r in f.get("replacements") or []):
            continue
        if f.get("rule", {}).get("category", {}).get("id") == "TYPOS" and _sans_accents(mot) not in titre_bas:
            return True
    return False


# (04/12, vidéo Nvidia : « Jensen Huang, 63 ans, dirige Nvidia depuis. », « Jeudi 3 décembre, il reconnaît :. ») une phrase
# ne finit jamais sur un mot qui annonce une suite
_FIN_COUPEE = re.compile(r"(?:\b(?:depuis|de|du|des|à|au|aux|pour|avec|sur|dans|par|en|et|ou|mais|que|qui|dont|le|la|les|un|une|"
                         r"son|sa|ses|leur|leurs|ce|cette|car|donc|vers|chez|entre|sans|sous|selon)|[:;,])\s*[.!?…]*\s*$", re.I)


def phrase_coupee(t):
    t = (t or "").strip().strip("»\"”’ ")
    return bool(t) and bool(_FIN_COUPEE.search(t))


CONSIGNE_COUPEE = """Cette phrase d'une vidéo TikTok est COUPÉE (elle finit sur un mot qui annonce une suite). Complète-la ou
réécris-la en une phrase entière et correcte, avec SEULEMENT les faits des extraits d'articles donnés (ou retire la fin
coupée si les articles ne disent rien). Réponds uniquement en JSON : {"ecrit": "phrase entière (nombres en chiffres)"}"""


def _changer(p, ecrit):
    ecrit = re.sub(r"\s{2,}", " ", re.sub(r"\*+|__+|`+", "", ecrit)).strip()   # (06/12, r7) jamais de Markdown
    p["ecrit"] = ecrit
    p["voix"] = nombres.dire_les_nombres(ecrit)
    for k in ("mots", "duree", "_sig"):
        p.pop(k, None)


def _demander(consigne, texte, journal):
    try:
        d, _ = ia.demander_json(consigne, texte, temperature=0.2, journal=journal)
        return str(d.get("ecrit") or "").strip()
    except Exception:
        return ""

