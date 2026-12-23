"""Écriture du texte de la vidéo par une IA gratuite, puis vérification par une 2e IA d'un autre fournisseur.

Le texte est écrit UNIQUEMENT à partir des articles trouvés (sources.py). Chaque phrase devient un écran de la vidéo :
"voix" (ce que dit la voix, nombres en lettres), "ecrit" (le même texte avec des chiffres, pour les sous-titres),
"ecran" (gros titre ou chiffre à afficher), "image" (ce qu'il faut montrer, en anglais, pour chercher des vidéos libres).
"""
import re

from . import familles, ia, nombres

REGLES_SUJET = """Règles à respecter quel que soit le sujet :
- uniquement des faits présents dans les articles ; si un point n'est pas sûr, ne le dis pas ;
- jamais le nom d'une victime ni d'un mineur ; une personne accusée reste « suspectée » tant qu'elle n'est pas jugée ;
- pas d'insulte, pas de moquerie d'une personne réelle, pas de conseil médical ou financier ;
- ton neutre et étonné, jamais d'opinion politique."""

CONSIGNE_VERIF = """Tu es vérificateur des faits. On te donne des articles de presse et le texte d'une vidéo TikTok.
Juge SEULEMENT les phrases marquées « À JUGER ». Une phrase est BONNE si :
- son fait est confirmé par les articles (même dit autrement) ;
- ou c'est une transition, une accroche, une question au spectateur, ou une explication générale évidente et sans risque
  (« L'A320 est un avion d'Airbus », « Toulouse est la ville de l'aéronautique »).
Contrôle EN PARTICULIER : la FONCTION exacte de chaque personne (président DE QUOI : du pays, d'une fédération, d'un club…),
les dates, les scores, les chiffres, qui a fait quoi, un même chiffre ou score redit dans plusieurs phrases (à retirer
des phrases suivantes), et les phrases qui se contredisent entre elles (ex. « le Maroc a marqué…
mais le Sénégal a gagné » sans explication).
Contrôle aussi les LIEUX : la position d'un lieu reste exactement celle des articles (« au sud-ouest de Manhattan Beach »
ne devient jamais « sous Manhattan Beach » ni « en mer » si les articles ne le disent pas ; séisme de LA du 30/11).
Contrôle aussi la TRADUCTION des mots anglais des articles (faux amis : « security clearance » = « habilitation de
sécurité », jamais « clé de sécurité » ; « to subpoena » = « assigner en justice » ; « chips » = « puces ») et toute citation
laissée en anglais (à traduire en français, fidèlement). (06/12, Fort Hood) « firing squad » = « peloton d'exécution »
(jamais « fusillade ») ; « livestream the execution » = diffuser l'EXÉCUTION (pas « la sentence ») ; « eventually » =
« finalement ». Un territoire disputé (Crimée, Taïwan, Cachemire, Golan…) n'est jamais dit « appartenant » à un pays : « contrôlé
par… », « revendiqué par… ». Une RAISON (« pour éviter un scandale », « afin de… ») que les articles ne donnent pas est à retirer ; une
phrase au passif qui CACHE qui a agi (« le projet est annulé ») nomme l'auteur si les articles le disent (« Trump annule ») ;
chaque mot entre guillemets ou chaque jugement (« barbare ») est attribué à la personne qui l'a VRAIMENT dit.
Une phrase HORS SUJET est à RETIRER (correction "") même si elle est vraie : un article mélange parfois plusieurs actualités
(vidéo Macy's du 27/11 : « une attaque iranienne sur un complexe gazier au Qatar » dans une vidéo sur une parade à New York).
Une phrase est à CORRIGER si un fait est faux, exagéré ou absent des articles : donne alors une CORRECTION fidèle aux articles
(même longueur, même style). Ne retire une phrase (correction "") que si aucune correction honnête n'est possible.
Signale aussi toute phrase qui ne respecte pas ces règles :
""" + REGLES_SUJET + """
Ne signale PAS les phrases bonnes. Réponds uniquement en JSON :
{"problemes": [{"phrase": numéro, "raison": "…", "correction": "phrase corrigée (nombres en chiffres) ou vide pour la retirer"}]}"""


def _articles_texte(articles, total=16000):
    """Tous les articles, chacun avec sa part de place (avant : les premiers prenaient tout et les autres étaient coupés)."""
    part = max(1200, total // max(1, len(articles)))
    return "\n\n".join(f"[{a['media']}] {a['titre']}\n{extrait(a.get('texte') or a.get('resume') or '', part)}"
                       for a in articles)[:total]


SECTION = re.compile(r"\n+(=+) ?([^=\n]+?) ?=+\n+")


def extrait(texte, part):
    """(15/12, proposition F) Le texte d'un article réduit à `part` signes SANS perdre la fin : une longue page Wikipédia est
    découpée en sections (« == La République == ») et CHAQUE section garde son début (avant : seul le début de la page était
    lu ; la vidéo de Rome ne voyait rien après 367 av. J.-C. et la mort de Marc Aurèle paraissait « hors sujet »)."""
    texte = str(texte or "")
    if len(texte) <= part:
        return texte
    morceaux = SECTION.split(texte)
    intro, sections = morceaux[0], []
    for k in range(1, len(morceaux) - 2, 3):
        corps = morceaux[k + 2].strip()
        if len(corps) >= 150:
            sections.append((morceaux[k + 1].strip(), corps))
    if not sections:
        return _coupe(texte, part)
    reste = part - min(len(intro), part // 5)
    chacun = max(250, reste // len(sections) - 20)
    out = [_coupe(intro, part // 5)] if intro.strip() else []
    for titre, corps in sections:
        out.append(f"## {titre}\n{_coupe(corps, chacun)}")
    return "\n".join(out)[:part]


def _coupe(t, n):
    """Les n premiers signes, coupés à la fin d'une phrase."""
    t = t.strip()
    if len(t) <= n:
        return t
    b = t[:n]
    p = max(b.rfind(". "), b.rfind(".\n"))
    return b[:p + 1] if p > n // 3 else b


def nettoyer_hashtag(h):
    return re.sub(r"[^\wÀ-ÿ]", "", str(h)).lower()


def liste_hashtags(x):
    """L'IA donne parfois les hashtags en UNE chaîne (« #can2025 #senegal ») : une liste de mots, jamais de lettres seules
    (bug de la vidéo CAN du 25/11 : « #c #a #n #2 »)."""
    if isinstance(x, str):
        x = re.split(r"[\s,;#]+", x)
    return [t for t in (nettoyer_hashtag(h) for h in x or []) if len(t) >= 3]


# (12/12) un scénario « Et si… ? » : les conséquences HYPOTHÉTIQUES qui découlent d'un fait des sources sont permises
VERIF_ET_SI = """
ATTENTION, FORMAT « ET SI… ? » : la vidéo raconte un scénario IMAGINAIRE. Une conséquence hypothétique n'est PAS une erreur
si elle découle directement d'un fait des sources et reste prudente (« probablement », « selon les scientifiques ») ; corrige
seulement un FAIT faux (chiffre, nom, date, loi physique) ou une conséquence qui contredit les sources."""


def normaliser(d, sujet, format_, qui, journal=print):
    """Texte de l'IA mis au propre (champs de chaque phrase, réponse d'un vrai / faux, humeur, hashtags)."""
    from .montage import affichable                         # tirets que la police n'a pas (« 1‑0 » → « 1-0 »)
    for p in d.get("phrases") or []:
        for k in ("voix", "ecrit", "ecran"):
            if isinstance(p.get(k), str):
                p[k] = affichable(p[k])
    for k in ("titre", "accroche", "description", "question"):
        if isinstance(d.get(k), str):
            d[k] = affichable(d[k])
    from .coherence import sans_markdown                     # (04/12) jamais d'astérisques Markdown à l'écran ni dans la voix
    sans_markdown(d, lambda *a: None)
    from .controle import phrase_absurde                     # jamais une « phrase » qui n'est qu'un nombre (25/11)
    phrases = [p for p in d.get("phrases") or [] if isinstance(p, dict) and str(p.get("voix") or "").strip()
               and (not phrase_absurde(str(p.get("ecrit") or p["voix"])) or "?" in str(p.get("ecrit") or ""))]
    if len(phrases) < 8:
        raise ValueError(f"texte trop court ({len(phrases)} phrases)")
    from .langue import pronominaux                          # « le camion renverse sur » → « se renverse » (28/11)
    for p in phrases:
        p["voix"] = pronominaux(str(p["voix"]).strip())
        p["ecrit"] = nombres.en_chiffres(pronominaux(str(p.get("ecrit") or p["voix"]).strip()))
        p["ecran"] = str(p.get("ecran") or "").strip()[:24]
        p["image"] = str(p.get("image") or sujet["titre"]).strip()[:60]
        p["entite"] = str(p.get("entite") or "").strip()[:80]
    d["phrases"] = phrases
    d["format"] = format_
    texte_dit = " ".join(p["ecrit"] for p in phrases)
    d["famille"] = familles.famille_verifiee(d.get("famille"), d)
    d["humeur"] = familles.humeur(d["famille"], texte_dit, d.get("humeur"))   # jamais de musique joyeuse sur un drame
    if format_ in ("histoire", "et_si") and d["humeur"] == "neutre":   # (12/12) niches : épopée historique, suspense du « Et si »
        d["humeur"] = "epique" if format_ == "histoire" else "tension"
    if format_ in ("histoire", "et_si") and d["humeur"] == "joie":
        from .sons import CATASTROPHE                  # (20/12, Yellowstone : musique joyeuse sur une superéruption)
        if CATASTROPHE.search(texte_dit):
            d["humeur"] = "tension"
    d["auteur_ia"] = qui
    d["hashtags"] = liste_hashtags(d.get("hashtags"))
    journal(f"  texte écrit par {qui} : {len(phrases)} phrases")
    return d


def verifier(script, articles, journal=print, seulement=None):
    """2e avis par une IA d'un autre fournisseur. Les phrases non confirmées sont CORRIGÉES (retirées seulement si aucune
    correction n'est possible). `seulement` : numéros des phrases à juger (les autres, déjà vérifiées, ne bougent plus)."""
    from . import nombres
    fourn = script.get("auteur_ia", ":").split(":")[0]
    a_juger = set(range(len(script["phrases"]))) if seulement is None else set(seulement)
    if not a_juger:
        return script
    lignes = "\n".join(f"{i}. {'[À JUGER] ' if i in a_juger else ''}{p['ecrit']}" for i, p in enumerate(script["phrases"]))
    try:
        d, qui = ia.demander_json(CONSIGNE_VERIF + (VERIF_ET_SI if script.get("format") == "et_si" else ""), f"ARTICLES :\n{_articles_texte(articles)}\n\nTEXTE :\n{lignes}",
                                  temperature=0.1, exclure=(fourn,), journal=journal, grand=True)
    except ia.AucuneIA:
        journal("  aucune 2e IA disponible : texte non vérifié")
        script["verifie"] = False
        return script
    retirees = corrigees = 0
    for pb in sorted(d.get("problemes") or [], key=lambda x: -int(x.get("phrase", -1) if str(x.get("phrase", "")).isdigit() else -1)):
        try:
            i = int(pb.get("phrase"))
        except (TypeError, ValueError):
            continue
        if not 0 <= i < len(script["phrases"]) or i not in a_juger:
            continue
        corr = str(pb.get("correction") or "").strip()
        if corr and i != len(script["phrases"]) - 1:
            from . import defauts                       # (06/12) D : une correction qui invente un mot ou un nombre est refusée
            if articles and not defauts.retouche_sure(script["phrases"][i]["ecrit"], corr, articles):
                journal(f"  correction de la phrase {i + 1} refusée (mot ou nombre absent des articles) : « {corr[:60]} »")
                continue
            script["phrases"][i].update(voix=nombres.dire_les_nombres(corr), ecrit=corr); corrigees += 1
        elif i not in (0, len(script["phrases"]) - 1):
            from . import protection                    # (15/12, B) une phrase du récit : 2e preuve avant de la retirer
            if protection.retirer(script, i, "verification", str(pb.get("raison") or ""), articles, journal):
                retirees += 1
    script["verifie"] = True
    avant = script.get("verification") or {"corrigees": 0, "retirees": 0, "problemes": []}
    script["verification"] = {"par": qui, "corrigees": avant["corrigees"] + corrigees, "retirees": avant["retirees"] + retirees,
                              "problemes": (avant["problemes"] + [str(p.get("raison", ""))[:160] for p in d.get("problemes") or []])[:10]}
    journal(f"  vérifié par {qui} : {corrigees} phrase(s) corrigée(s), {retirees} retirée(s)")
    if any(x in qui for x in ("20b", "14b", "8b", "7b", "lite", "mini", "small", "instant", "nemo")) and not script.get("_verif_double"):
        # petit modèle (vidéo CAN du 25/11 : « président sénégalais » pour le président de la FÉDÉRATION, laissé passer
        # par un modèle 20b) : 2e vérification par un autre fournisseur
        script["_verif_double"] = True
        auteur = script.get("auteur_ia", "")
        script["auteur_ia"] = qui
        try:
            script = verifier(script, articles, journal, seulement)
        finally:
            script["auteur_ia"] = auteur
    return script


HASHTAGS_NICHES = {"histoire": ("histoire", "carte", "apprendresurtiktok"), "et_si": ("etsi", "science", "apprendresurtiktok")}


def hashtags(script, sujet, R):
    """4 à 6 hashtags : sujet, ceux des vidéos virales du même sujet, puis ceux de la chaîne."""
    nb = int(R["hashtags"].get("nombre", 6))
    tags = liste_hashtags(script.get("hashtags"))[:2]
    tags += [h for h in liste_hashtags(sujet.get("hashtags_viraux")) if h not in ("fyp", "pourtoi", "foryou", "viral")][:2]
    tags += liste_hashtags(sujet.get("hashtags"))
    fixes = [nettoyer_hashtag(h) for h in R["hashtags"].get("fixes") or []]
    if script.get("format") in HASHTAGS_NICHES:   # (12/12) niches : leurs propres hashtags, jamais #actu / #buzz
        fixes = list(HASHTAGS_NICHES[script["format"]])
    from .liste_controle import hashtag_leger, est_grave
    if est_grave(script):                     # (06/12, Fort Hood : #insolite #buzz sur une exécution) jamais sur un drame
        fixes = [f for f in fixes if not hashtag_leger(f)]
        tags = [t for t in tags if not hashtag_leger(t)]
    garde = []
    for t in tags:
        if t and t not in garde and t not in fixes and len(garde) < nb - len(fixes[:2]):
            garde.append(t)
    # (06/12, Nvidia r5 : « #souponsexterieures ») un hashtag mal écrit est retiré, les hashtags fixes de la chaîne complètent
    from .texte_propre import hashtags_propres
    garde = [h.lstrip("#") for h in hashtags_propres(["#" + t for t in garde], script, lambda *_: None)]
    garde += [f for f in fixes if f not in garde][:max(0, nb - len(garde))]
    return ["#" + t for t in garde[:nb]]
