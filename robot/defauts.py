"""LES DÉFAUTS DÉJÀ VUS ne reviennent jamais, et une vidéo corrigée n'est jamais pire que l'ancienne (06/12).

L'auteur, après la r6 de Nvidia : « pourquoi à chaque correction, encore plus d'erreurs sont créées ? Pour une erreur corrigée,
3 erreurs s'ajoutent. J'aimerais juste corriger les défauts. »

Causes trouvées :
  1. « refaire » redemandait aux IA un texte, des planches et un titre NEUFS : chaque version était un nouveau tirage, avec
     ses propres erreurs (r6 : « ex-président », titre « Espionnage » qui accuse la mauvaise personne) ;
  2. six correcteurs automatiques touchaient au texte sans que personne ne vérifie leur travail (« partisanielle » →
     « partisan ielle ») ;
  3. chaque défaut vu était corrigé dans le code de la dernière vidéo seulement ;
  4. rien n'empêchait une version d'être moins bonne que la précédente.

Remèdes, pour TOUTES les vidéos :
  A. CORRIGER = garder (`refaire` étape « corriger », choisie par défaut) : la vidéo est reprise TELLE QUELLE (texte, voix,
     planches, titre) ; seuls les passages fautifs de la liste ci-dessous changent (`corriger`) ; aucune IA ne réécrit le
     reste. « tout » ne sert plus que si l'auteur le demande.
  B. LA LISTE DES DÉFAUTS DÉJÀ VUS (`CATALOGUE`) : chaque défaut que l'auteur a vu est un contrôle de `regles.verifier`,
     passé sur chaque vidéo et sur les vraies vidéos d'avant (tests de rejeu). Un défaut déjà vu ne repasse plus.
  C. JAMAIS PIRE (`comparer`) : avant de remplacer une vidéo, les défauts des deux versions sont comparés ; un défaut
     NOUVEAU sur une phrase changée → l'ancienne phrase revient ; s'il en reste un, l'ancienne vidéo est gardée.
  D. RETOUCHES VÉRIFIÉES (`retouche_sure`) : une phrase changée par un correcteur automatique (orthographe, vérification,
     réparation) doit garder ses nombres et ses noms et n'employer que des mots qui existent ; sinon l'ancienne revient.
"""
import re
import unicodedata

# ---------------------------------------------------------------------------------------- B. la liste des défauts vus
# (règle de regles.verifier, ce que c'est, vidéo où l'auteur l'a vu). Toute nouvelle règle s'ajoute ICI et dans regles.py.
CATALOGUE = [
    # (12/12, 1re vidéo des Mongols « L'Histoire en cartes ») règles du récit des niches (chronologie.py, regles.regles_du_recit)
    ("annee_recule", "les années reculent : le récit n'est pas dans l'ordre des faits", "Mongols, 12/12 (1272 → 1260 → 1162)"),
    ("sans_verbe", "phrase sans verbe conjugué", "Mongols, 12/12 (1re phrase cassée)"),
    ("phrase_collee", "deux phrases collées sans point", "Mongols, 12/12"),
    ("parle_des_sources", "la vidéo parle de ses sources (« Wikipédia rappelle »)", "Mongols, 12/12"),
    ("evenement_double", "le même événement raconté deux fois", "Mongols, 12/12 (mort de Gengis Khan deux fois)"),
    ("accroche_datee", "accroche qui commence par une date", "Mongols, 12/12"),
    ("accroche_longue", "accroche de plus de 12 mots", "Mongols, 12/12"),
    ("accroche_sans_article", "accroche qui commence par un nom sans article", "Mongols, 13/12 (« Berger de la steppe… »)"),
    ("date_fausse", "date contraire à Wikidata", "Mongols, 12/12"),
    ("nom_anglais", "territoire écrit en anglais sur la carte", "Mongols, 12/12 (« MONGOL EMPIRE »)"),
    ("periode_a_l_envers", "période affichée à l'envers", "Mongols, 12/12 (« 1272 – 1227 »)"),
    ("annee_negative", "année avant J.-C. écrite avec un signe moins", "Rome, 16/12 (« En -390, Brennus… »)"),
    ("frise_fausse", "frise ou période qui ne va pas de la 1re à la dernière année racontée", "Rome, 16/12 (« 390 av. J.-C. – 390 »)"),
    ("annee_affichee", "année affichée par l'horloge différente de l'année dite", "Rome, 16/12 (« 31 av. J.-C. » pour « en -32 »)"),
    ("extraits_perdus", "extrait de l'événement trouvé mais plus à l'écran", "CAN r10, 25/11"),
    ("ecran_vide", "écran sans image", "vidéos des étoiles, 24/11"),
    ("doublon", "même passage vidéo deux fois", "25/11"),
    ("duree", "vidéo d'1 minute ou moins", "24/11"),
    ("illustration", "moins de 70 % d'écrans illustrés", "24/11"),
    ("hashtags", "hashtags découpés, mal écrits ou inventés", "CAN r9 « #c #a #n », Nvidia r5 « #souponsexterieures »"),
    ("tutoiement", "« vous » au lieu de « tu »", "Nvidia, 05/12"),
    ("date", "date absente des articles", "25/11"),
    ("repetition", "même événement raconté deux fois", "Gizeh r5, Da Nang"),
    ("phrase_coupee", "phrase qui finit sur « depuis. », « : »", "Nvidia, 04/12"),
    ("markdown", "astérisques de mise en forme à l'écran (« **53 millions** »)", "Nvidia r7, 06/12"),
    ("hors_sujet", "phrase sur un autre sujet (éclipse)", "Nvidia r1, 05/12"),
    ("phrase_absurde", "« 18 7 18 », nombre seul", "CAN r13, 25/11"),
    ("unites", "pieds, miles, livres", "Seattle, 25/11"),
    ("titre", "gros titre absent de la phrase dite", "CLOSED BEACHES, 25/11"),
    ("accroche", "accroche mal écrite", "COASTE, 25/11"),
    ("texte_non_verifie", "faits non vérifiés par une 2e IA", "25/11"),
    ("caracteres", "caractère que la police n'a pas (1☒0)", "CAN r11, 25/11"),
    ("citation_anglaise", "citation laissée en anglais", "Nvidia r5, 06/12"),
    ("redite", "même fait dit deux fois avec d'autres mots", "Nvidia r5 et r6, 06/12"),
    ("vie_privee", "vie privée confirmée par moins de 2 articles", "Nvidia r5, 06/12"),
    ("remplissage", "phrase sans fait (« Un délai suspect. »)", "Nvidia r5, 06/12"),
    ("affichage", "« voix_off », mot coupé « de p » à l'écran", "Nvidia r5, 06/12"),
    ("question_finale", "pas de question à la fin", "24/11"),
    ("storyboard", "story-board faux : images décalées de la voix, question posée sur un fait, phrase sans image", "Chute de Rome, Yellowstone, Rome empire, 19/12"),
    ("description", "description vide", "arche, 25/11"),
    # ---- ajoutés le 06/12 après la r6
    ("titre_accusateur", "titre / hashtag qui présente une accusation grave comme un fait, ou l'attribue à la mauvaise "
                         "personne (« PDG NVIDIA : Espionnage en Chine »)", "Nvidia r6, 06/12"),
    ("mot_inconnu", "mot qui n'existe pas (« partisanielle », « partisan ielle »)", "Nvidia r6, 06/12"),
    ("contexte", "« réintégration » sans dire qu'il était parti avant", "Nvidia r6, 06/12"),
    ("planche_citation", "fausse citation entre guillemets sur une planche (« Admet contrebande de puces »)", "Nvidia r6, 06/12"),
    ("planche_role", "rôle inventé sur une planche (« Donald Trump, ex-président »)", "Nvidia r6, 06/12"),
    ("planche_chiffre", "« chiffre clé » sans chiffre (« vendredi »)", "Nvidia r6, 06/12"),
    ("planches_identiques", "deux planches identiques de suite (« LA PUCE NVIDIA » × 2)", "Nvidia r6, 06/12"),
    # ---- ajoutés le 06/12 après la vidéo Fort Hood : la liste de contrôle complète (liste_controle.CONTROLES)
    ("texte_tronque", "mot affiché coupé en plein mot (« PROPOSE D'ABORD DE DIFFU »)", "Fort Hood, 06/12"),
    ("titre_decousu", "titre fait de mots pris çà et là (« NOVEMBRE PÉNÈTRE »)", "Fort Hood, 06/12"),
    ("emoji_generique", "pictogramme passe-partout 📌", "Fort Hood, 06/12"),
    ("emoji_repete", "même pictogramme plus de 2 fois", "Fort Hood, 06/12"),
    ("emoji_deplace", "🎖️ sur une condamnation à mort", "Fort Hood, 06/12"),
    ("motion_superposees", "deux animations l'une sur l'autre", "Fort Hood, 06/12"),
    ("motion_vide", "animation sans aucun texte", "Fort Hood, 06/12"),
    ("etiquette_doublon", "même étiquette deux fois dans une scène", "Fort Hood, 06/12"),
    ("chiffre_absent", "chiffre affiché jamais dit dans sa phrase", "Nvidia r5, 06/12"),
    ("repere_incomplet", "« le juge federal Anthony » (nom coupé, sans accents)", "Fort Hood, 06/12"),
    ("personne_absente", "juge fédéral debout sur le lieu de la fusillade", "Fort Hood, 06/12"),
    ("paralyse_marche", "homme paralysé à vie qui marche", "Fort Hood, 06/12"),
    ("date_tronquee", "« SAMEDI 6 DÉCEMBRE 202 »", "Fort Hood, 06/12"),
    ("jour_faux", "« SAMEDI 6 DÉCEMBRE 2026 » (un dimanche)", "Fort Hood, 06/12"),
    ("lieu_faux", "épingle « October » sur la carte", "Fort Hood, 06/12"),
    ("question_double", "« Et toi ? » puis « Et toi, … » sur la carte finale", "Fort Hood, 06/12"),
    ("mention_longue", "mention du bas sur 2 lignes, par-dessus la source", "Fort Hood, 06/12"),
    ("faux_ami", "« firing squad » traduit « fusillade »", "Fort Hood, 06/12"),
    ("motif_invente", "« pour éviter un scandale » absent des articles", "Fort Hood, 06/12"),
    ("hashtag_leger", "#insolite #buzz sur une exécution", "Fort Hood, 06/12"),
    ("famille_douteuse", "procès classé « animal » (« ours » dans « toujours »)", "Fort Hood, 06/12"),
    ("commentaires_lecteurs", "commentaires des lecteurs lus comme l'article", "Fort Hood, 06/12"),
]


def _plat(t):
    t = unicodedata.normalize("NFD", str(t or "").replace("’", "'").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# ------------------------------------------------------------------- titre, description, hashtags qui accusent à tort
# accusations GRAVES : jamais affirmées comme un fait dans un titre, sauf « soupçons de », « accusé de », « affaire »…
ACCUSATIONS = r"espion(?:nage|ne|s)?|meurtr\w*|assassin\w*|viol(?:s|eur|eurs)?|terroris\w*|trahison|traitre|p[ée]dophil\w*|" \
              r"p[ée]docrimin\w*|escroc\w*|corrompu\w*|corruption|blanchiment|kidnapp\w*|enl[eè]vement"
QUALIFIE = re.compile(r"soup[çc]on|accus|pr[ée]sum|suspect|enqu[êe]te|affaire|selon|all[ée]gu|pr[ée]tendu|\?|«|accusation", re.I)


def titre_accusateur(titre):
    """Vrai si le titre affirme une accusation grave (espionnage, meurtre, viol…) sans « soupçons de », « affaire »,
    « accusé de », point d'interrogation…"""
    t = str(titre or "")
    return bool(re.search(rf"\b(?:{ACCUSATIONS})\b", t, re.I)) and not QUALIFIE.search(t)


def hashtag_accusateur(h):
    """« #nvidiaespionnage » : un nom collé à une accusation grave (le hashtag seul « #espionnage » reste permis)."""
    m = re.search(rf"(?:{ACCUSATIONS})", h.lower().lstrip("#"))
    return bool(m) and len(h.lstrip("#")) - len(m.group(0)) >= 3


CONSIGNE_TITRE = """Le titre de cette vidéo TikTok d'actualité présente une accusation grave comme un fait, ou l'attribue à la
mauvaise personne. Écris un NOUVEAU titre court (60 signes au plus), exact d'après le texte de la vidéo et les extraits
d'articles : un soupçon reste un soupçon (« soupçons d'espionnage », « accusée de »), et il vise la bonne personne. Pas de
mot inventé, pas de Markdown, pas de parenthèses. Réponds uniquement en JSON : {"titre": "..."}"""


def reparer_titre(script, articles, journal=print):
    from . import ia, regles
    texte = "\n".join(p["ecrit"] for p in script["phrases"])
    for _ in range(2):
        try:
            d, _q = ia.demander_json(CONSIGNE_TITRE, f"TITRE ACTUEL : {script.get('titre')}\nTEXTE :\n{texte}\nARTICLES : "
                                     f"{regles._contexte(articles, texte, 2000)}", temperature=0.3, journal=lambda *a: None, grand=True)
            t = str(d.get("titre") or "").strip().strip("*")
        except Exception:
            t = ""
        if t and len(t) <= 70 and not titre_accusateur(t) and not mots_inconnus(t, articles):
            journal(f"  🏷️ titre corrigé : « {script.get('titre')} » → « {t} »")
            script["titre"] = t
            return True
    # sûr, sans IA : le titre du sujet s'il est juste, sinon la partie du titre qui n'accuse pas
    for t in (script.get("sujet_titre"), re.split(r"\s*[:–—-]\s*", str(script.get("titre") or ""))[0]):
        if t and not titre_accusateur(t) and len(t) >= 8:
            journal(f"  🏷️ titre corrigé (sans IA) : « {script.get('titre')} » → « {t} »")
            script["titre"] = t
            return True
    return False


# ------------------------------------------------------------------------------------------- mots qui n'existent pas
def _dico():
    from . import phonetique
    _, mots = phonetique.charger()
    return mots


def _anglais_connu(w):
    """Mot anglais connu de CMUdict (« hashtags », « streaming ») : jamais « inventé ». Sans CMUdict : rien n'est refusé."""
    try:
        from . import phonetique
        c = phonetique.cmu()
    except Exception:
        return True
    if not c:
        return True
    return w in c or (w.endswith("s") and w[:-1] in c)


def mots_inconnus(texte, articles=None, dico=None):
    """Mots en minuscules (4 lettres et plus, hors citations) qu'aucun dictionnaire ne connaît et qu'aucun article
    n'emploie : « partisanielle », « ielle ». [] si le dictionnaire n'est pas disponible (rien n'est jamais refusé à tort)."""
    complet = {}
    if dico is None:
        dico = _dico()
        try:                                             # (12/12, Mongols r3) « sécurise », « méritocratique » : absents de
            from . import phonetique                     # Lexique, connus du Wiktionnaire français COMPLET (formes conjuguées,
            complet = phonetique.complet("fr") or {}     # mots rares) ; seulement pour 6 lettres et plus (« ielle » reste refusé)
        except Exception:
            complet = {}
    if len(dico) < 50000:
        return []
    from .texte_propre import CITATION
    t = CITATION.sub(" ", str(texte or ""))
    src = _plat(" ".join((a.get("texte") or "") + " " + (a.get("titre") or "") for a in articles or []))
    out = []
    for m in re.finditer(r"(?<![\wÀ-ÿ'’-])([a-zà-ÿœæ]+(?:-[a-zà-ÿœæ]+)*)(?![\wÀ-ÿ])", t):
        w = m.group(1)
        morceaux = w.split("-")
        if all(x in dico or len(x) < 4 or re.search(r"\b" + re.escape(_plat(x)) + r"\b", src) for x in morceaux):
            continue
        if w in dico or (w.endswith("s") and w[:-1] in dico):
            continue
        if len(w) >= 6 and (w in complet or w.lower() in complet):
            continue
        if _anglais_connu(w):                            # (« hashtags » : absent de Lexique, mot anglais courant)
            continue
        if len(w) < 4:
            continue
        out.append(w)
    return list(dict.fromkeys(out))


# ---------------------------------------------------------------- contexte : « réintégration » sans le départ d'avant
RETOUR = re.compile(r"r[ée]int[ée]gr\w*|reinstat\w*|de retour (?:à la t[êe]te|au pouvoir|à son poste)|revenu à la t[êe]te|"
                    r"retrouve son poste|reprend (?:la t[êe]te|son poste)", re.I)
DEPART = re.compile(r"d[ée]mission\w*|limog\w*|[ée]vinc\w*|[ée]cart[ée]\w*|suspendu\w*|renvoy\w*|quitt\w*|d[ée]part|chass[ée]\w*|"
                    r"destitu\w*|r[ée]voqu\w*|lic[ée]nci\w*|parti\b", re.I)


def contexte_manquant(script):
    """Phrases qui parlent d'un RETOUR (réintégration) alors qu'aucune phrase d'avant ne dit le départ : [indice]."""
    ph = script.get("phrases") or []
    return [i for i, p in enumerate(ph[:-1]) if RETOUR.search(p.get("ecrit") or "")
            and not any(DEPART.search(q.get("ecrit") or "") for q in ph[:i + 1])]


# ------------------------------------------------------------------------------------------------ planches fautives
def _planches(script):
    anim = script.get("animation")
    if not isinstance(anim, dict):
        return []
    sc = next((x for x in anim.get("scenes") or [] if x.get("type") == "explication"), None)
    return (sc or {}).get("planches") or []


ANCIEN = re.compile(r"\b(?:ex|ancien(?:ne)?|former|feu)\b[\s‑-]*", re.I)


def _dans_citations(cit, phrases):
    from .texte_propre import CITATION
    vraies = " ".join(m.group(1) for p in phrases for m in CITATION.finditer(p or ""))
    mots = [w for w in re.findall(r"[a-zà-ÿ0-9']{4,}", _plat(cit))]
    return bool(vraies) and sum(1 for w in mots if w[:5] in _plat(vraies)) >= 0.8 * max(1, len(mots))


def planches_fautives(script, articles=None):
    """[(règle, indice de la planche, phrase, message)] : fausse citation, rôle « ex- » inventé, chiffre clé sans chiffre,
    deux planches identiques de suite."""
    ph = [p.get("ecrit") or "" for p in script.get("phrases") or []]
    src = _plat(" ".join(ph) + " " + " ".join((a.get("texte") or "") for a in articles or []))
    d = script.get("_dossier") or {}
    src += " " + _plat(" ".join(f"{p.get('nom')} {p.get('qui')}" for p in (d.get("personnes") or []) if isinstance(p, dict))
                       if isinstance(d, dict) else "")
    out, avant = [], None
    for k, pl in enumerate(_planches(script)):
        nums = [n for n in pl.get("phrases") or [] if isinstance(n, int) and n < len(ph)]
        k0 = nums[0] if nums else None
        if pl.get("citation") and not _dans_citations(pl["citation"], [ph[n] for n in nums]):
            out.append(("planche_citation", k, k0, f"fausse citation « {pl['citation']} » (aucune phrase ne la cite)"))
        roles = [pl.get("role")] + [g.get("role") for g in pl.get("gens") or [] if isinstance(g, dict)]
        for r in roles:
            if r and ANCIEN.search(r) and not re.search(r"\b(?:ex|ancien(?:ne)?|former)\b[\s‑-]*" + re.escape(_plat(ANCIEN.sub("", r)).split(",")[0].split()[0])
                                                        if _plat(ANCIEN.sub("", r)).split() else "$^", src):
                out.append(("planche_role", k, k0, f"rôle inventé « {r} »"))
        for i in pl.get("infos") or []:
            if pl.get("forme") == "chiffres" and isinstance(i, dict) and i.get("valeur") and not re.search(r"\d", str(i["valeur"])):
                out.append(("planche_chiffre", k, k0, f"chiffre clé sans chiffre « {i['valeur']} »"))
        # (11/12) même comparaison COMPLÈTE que la fabrication (`explication.identique` : forme, nom, titre, mots, emoji,
        # valeur…). Avant : seuls forme / nom / titre → deux planches « mot » DIFFÉRENTES (sans nom ni titre) passaient pour
        # identiques, la réparation refaisait une autre planche « mot »… et la vidéo était refaite 3 fois pour rien
        from .explication import identique
        if avant is not None and identique(avant, pl):
            out.append(("planches_identiques", k, k0, "deux planches identiques de suite"))
        avant = pl
    return out


def reparer_planches(script, fautes, journal=print):
    """Réparation SÛRE des planches (sans IA) : fausse citation et rôle inventé retirés, « chiffre » sans chiffre retiré,
    planche en double refaite d'après sa phrase. Vrai si quelque chose a changé."""
    from . import explication
    planches = _planches(script)
    change, refaire = False, set()
    for regle, k, k0, _ in fautes:
        if k >= len(planches):
            continue
        pl = planches[k]
        if regle == "planche_citation":
            pl.pop("citation", None); pl.pop("bulle", None); change = True
        elif regle == "planche_role":
            for x in [pl] + [g for g in pl.get("gens") or [] if isinstance(g, dict)]:
                if x.get("role") and ANCIEN.search(x["role"]):
                    x["role"] = ""; change = True
        elif regle == "planche_chiffre":
            pl["infos"] = [i for i in pl.get("infos") or [] if re.search(r"\d", str(i.get("valeur") or ""))]
            if not pl["infos"] and k0 is not None:
                refaire.update(pl.get("phrases") or [])
            change = True
        elif regle == "planches_identiques" and k0 is not None:
            refaire.update(pl.get("phrases") or [])
    if refaire:
        change |= explication.refaire_planches(script, refaire, journal)
    if change:
        journal(f"  🎞️ planche(s) réparée(s) : " + " ; ".join(m for _, _, _, m in fautes)[:200])
    return change


# -------------------------------------------------------------------------- D. retouches automatiques vérifiées
def _nombres(t):
    return set(re.findall(r"\d+(?:[.,]\d+)?", str(t or "")))


def _noms(t):
    t = str(t or "").strip()
    return {w for w in re.findall(r"(?<![.!?]\s)(?<!^)\b[A-ZÀ-Ý][\wÀ-ÿ-]{2,}", t)}


def retouche_sure(avant, apres, articles=None, dico=None):
    """Une phrase retouchée par un correcteur automatique est gardée seulement si : ses nombres sont ceux d'avant (ou des
    articles), ses noms sont ceux d'avant (ou des articles), et chaque mot NOUVEAU existe (dictionnaire ou articles)."""
    if not apres or not str(apres).strip():
        return False
    src = " ".join((a.get("texte") or "") + " " + (a.get("titre") or "") for a in articles or [])
    for nb in _nombres(apres) - _nombres(avant):
        if nb.replace(",", ".") not in src.replace(",", "."):
            return False
    for nom in _noms(apres) - _noms(avant):
        if nom.lower() not in src.lower() and nom.lower() not in str(avant).lower():
            return False
    nouveaux = set(mots_inconnus(apres, articles, dico)) - set(mots_inconnus(avant, articles, dico))
    return not nouveaux


# -------------------------------------------------------------------------------- C. comparer deux versions
def cle(pb, script):
    """Clé STABLE d'un défaut (la règle + la phrase concernée, par son numéro fixe `uid`, sinon son texte) : comparable d'une
    version à l'autre (une phrase corrigée garde son uid : un défaut qui y reste n'est pas « nouveau »)."""
    i = pb.get("ecran")
    ph = script.get("phrases") or []
    if isinstance(i, int) and 0 <= i < len(ph):
        quoi = f"uid{ph[i]['uid']}" if ph[i].get("uid") is not None else _plat(ph[i].get("ecrit"))[:80]
    else:
        quoi = pb.get("champ") or ""
    return f"{pb['regle']}|{quoi}"


def examiner(script, articles, hashtags=None, duree=None):
    """Tous les défauts connus de la vidéo : [{regle, ecran, message, cle}]."""
    from . import regles
    pbs = regles.verifier(script, articles, hashtags, duree, script.get("description"), script.get("question"))
    for p in pbs:
        p["cle"] = cle(p, script)
    return pbs


def nouveaux(avant_cles, script, articles, hashtags=None, duree=None):
    """Défauts de la nouvelle version qui n'existaient pas dans l'ancienne."""
    return [p for p in examiner(script, articles, hashtags, duree) if p["cle"] not in set(avant_cles)]


def photo(script):
    """Ce qu'il faut garder de l'ancienne version pour pouvoir y revenir : {uid: texte} et les champs."""
    return dict(phrases={p.get("uid"): dict(ecrit=p.get("ecrit"), voix=p.get("voix")) for p in script.get("phrases") or []},
                titre=script.get("titre"), description=script.get("description"))


def revenir(script, pbs, ancienne, journal=print):
    """Pour chaque défaut NOUVEAU posé sur une phrase CHANGÉE : l'ancienne phrase revient. Renvoie les indices remis."""
    from . import regles
    remis = set()
    for pb in pbs:
        i = pb.get("ecran")
        if not isinstance(i, int) or not 0 <= i < len(script["phrases"]):
            continue
        p = script["phrases"][i]
        vieux = (ancienne.get("phrases") or {}).get(p.get("uid")) or (ancienne.get("phrases") or {}).get(str(p.get("uid")))
        if vieux and vieux.get("ecrit") and vieux["ecrit"] != p.get("ecrit"):
            journal(f"  ↩️ phrase {i + 1} : la correction a créé un défaut ({pb['message'][:60]}) → l'ancienne phrase revient")
            regles._changer(p, vieux["ecrit"])
            remis.add(i)
    return remis


# ------------------------------------------------------------------------------- A. corriger SEULEMENT ce qui est faux
TEXTE = {"mot_inconnu", "contexte"}
PLANCHES = {"planche_citation", "planche_role", "planche_chiffre", "planches_identiques"}


def corriger(script, articles, R, journal=print, sujet=None, hashtags=None):
    """Correction CIBLÉE d'une vidéo gardée telle quelle : seuls les défauts de la liste sont corrigés, phrase par phrase.
    Renvoie (phrases dont le texte a changé, l'image a-t-elle changé, une phrase a-t-elle été retirée)."""
    from . import regles
    textes, image, retiree = set(), False, False
    for tour in range(4):
        pbs = examiner(script, articles, hashtags)
        if not pbs:
            break
        journal(f"  🎯 correction ciblée (tour {tour + 1}) : " + " ; ".join(p["message"][:70] for p in pbs[:8]))
        avant = [p.get("ecrit") for p in script["phrases"]]
        t, im, ch = regles.reparer(script, pbs, articles, R, journal, sujet)
        if -1 in im and len(script["phrases"]) != len(avant):
            retiree = True
            textes = set()                                 # indices décalés : on compare aux textes de l'ancienne version
        textes |= {k for k in t if k >= 0}
        image |= bool(im)
        if not t and not im and not ch and len(script["phrases"]) == len(avant):
            break
    # phrases changées = celles dont le texte n'est plus celui d'avant (par uid)
    return textes, image, retiree
