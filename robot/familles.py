"""FAMILLES DE SUJETS et TRAMES DE RÉCIT (28/11, demande de l'auteur : « une liste complète de règles appliquées
automatiquement à toutes les futures vidéos, même des événements totalement différents, avec d'autres scènes, une autre
narration, une autre histoire »).

Avant : le robot ne savait vraiment raconter que les accidents et les catastrophes (reconstitution 3D) ; tout le reste
devenait une carte avec des encadrés. Maintenant, chaque sujet est rangé dans une FAMILLE (accident, crime, sauvetage,
animal, record, science, procès, décision, économie…). Chaque famille a :
  - une TRAME de récit en 5 temps (accroche → contexte → déroulé → conséquences → question), écrite pour l'IA qui rédige ;
  - un TON (drame, neutre, léger, épique) qui choisit l'étiquette en haut de l'écran et la musique ;
  - une RECETTE d'images : reconstitution 3D (événement physique) ou scènes d'explication (échelle, avant / après,
    courbe, objet en vitrine, chiffres, carte) pour les sujets sans action à reconstituer.

La famille vient du texte (`famille_du_texte`), et le type d'événement extrait par l'IA ne la contredit jamais sans
raison : si l'IA dit « autre » ou un type sans rapport avec les mots du texte, ce sont les mots qui l'emportent.
"""
import re

# famille → mots du texte, récit, ton, étiquette, musique, recette d'images ("3d" = reconstitution, "explication" sinon)
# (l'ordre compte : la 1re famille dont les mots apparaissent l'emporte ; les drames physiques d'abord)
FAMILLES = {
    "catastrophe": dict(mots=r"s[ée]isme|tremblement de terre|inond|crue|ouragan|cyclone|tornade|temp[êe]te|typhon|tsunami|"
                             r"[ée]ruption|glissement de terrain|feux? de for[êe]t|incendie de for[êe]t|avalanche|canicule|vigilance",
                        recit="minute", ton="drame", etiquette="ALERTE", humeur="tension", images="3d"),
    "accident": dict(mots=r"accident|collision|carambolage|percut|renvers|crash|s'est [ée]cras|naufrag|chavir|d[ée]raill",
                     recit="minute", ton="drame", etiquette="ACTUALITÉ", humeur="tension", images="3d"),
    "incendie_explosion": dict(mots=r"explos|d[ée]flagration|d[ée]tonation|incendi|en feu|brasier|flammes",
                               recit="minute", ton="drame", etiquette="ACTUALITÉ", humeur="tension", images="3d"),
    "sauvetage": dict(mots=r"sauv[ée]|secouru|rescap|h[ée]ro[sï]|sauvetage|tir[ée] d'affaire|r[ée]chapp",
                      recit="minute", ton="epique", etiquette="SAUVETAGE", humeur="epique", images="3d"),
    "crime": dict(mots=r"braquage|braqu|cambriol|vol[ée]? (?:de|d'|à)|vol\b|voleur|agress|fusillade|attaque au couteau|"
                       r"meurtr|tu[ée] par balle|enl[èe]v|kidnapp|escroc|arnaque|trafic de|dealer|fraude|contrebande|espionn",
                  recit="enquete", ton="drame", etiquette="FAIT DIVERS", humeur="tension", images="3d"),
    # (04/12, vidéo Nvidia classée « insolite » : une audition au Sénat américain) une audition, une commission d'enquête,
    # des élus qui interrogent = JUSTICE / enquête, dans une salle d'audience
    "proces": dict(mots=r"proc[èe]s|tribunal|condamn|jug[ée]|verdict|peine de|prison ferme|cour d'assises|mis en examen|plaid|"
                        r"audition|auditionn|commission d'enqu[êe]te|s[ée]nat(?:eur|rice)?s?\b|congr[èe]s am[ée]ricain|t[ée]moign|sous serment|hearing",
                   recit="enquete", ton="neutre", etiquette="JUSTICE", humeur="tension", images="explication"),
    "disparition": dict(mots=r"dispar|introuvable|avis de recherche|recherches? (?:se poursuiv|pour retrouver|activement)|toujours pas retrouv",
                        recit="enquete", ton="drame", etiquette="ALERTE", humeur="tension", images="explication"),
    "manifestation": dict(mots=r"manifest|cort[èe]ge|[ée]meute|gr[èe]ve|rassemblement|blocage",
                          recit="minute", ton="neutre", etiquette="ACTUALITÉ", humeur="tension", images="3d"),
    "decouverte": dict(mots=r"d[ée]couv|tr[ée]sor|fossile|arch[ée]olog|[ée]pave|vestige|tombe|momie|dinosaure",
                       recit="enquete", ton="neutre", etiquette="DÉCOUVERTE", humeur="tension", images="explication"),
    "science_espace": dict(mots=r"nasa|esa\b|espace|fus[ée]e|plan[èe]te|galaxie|ast[ée]ro[ïi]de|com[èe]te|satellite|"
                                r"t[ée]lescope|scientifi|chercheurs?|[ée]tude|physique|climat|oc[ée]an",
                           recit="explication", ton="neutre", etiquette="SCIENCE", humeur="epique", images="explication"),
    "sante": dict(mots=r"sant[ée]|m[ée]decin|h[ôo]pital|virus|[ée]pid[ée]mie|vaccin|maladie|cancer|patient|traitement",
                  recit="explication", ton="neutre", etiquette="SANTÉ", humeur="neutre", images="explication"),
    "record": dict(mots=r"record|le plus (?:grand|petit|vieux|long|rapide|cher|haut)|la plus (?:grande|petite|vieille|longue|rapide|ch[èe]re|haute)|"
                        r"jamais vu|historique|premi[èe]re fois|guinness|exploit",
                   recit="chiffre_fou", ton="epique", etiquette="RECORD", humeur="epique", images="explication"),
    "sport": dict(mots=r"match|but\b|buts\b|finale|champion|coupe du monde|ligue|joueur|[ée]quipe de|m[ée]daille|jeux olympiques|"
                       r"tournoi|sprint|marathon|football|rugby|tennis|basket|f1|formule 1",
                  recit="minute", ton="epique", etiquette="SPORT", humeur="epique", images="explication"),
    "economie": dict(mots=r"prix|euros?|dollars?|salaire|faillite|bourse|entreprise|licenci|inflation|imp[ôo]t|taxe|milliard",
                     recit="chiffre_fou", ton="neutre", etiquette="ÉCONOMIE", humeur="neutre", images="explication"),
    "decision": dict(mots=r"loi\b|interdi|d[ée]cret|gouvernement|ministre|vote|parlement|r[ée]forme|obligatoire|amende|r[èe]gle",
                     recit="avant_apres", ton="neutre", etiquette="ÇA CHANGE", humeur="neutre", images="explication"),
    "techno": dict(mots=r"intelligence artificielle|\bia\b|robot|appli|smartphone|iphone|internet|cyber|piratage|hacker|"
                        r"r[ée]seau social|tiktok|algorithme|jeu vid[ée]o",
                   recit="explication", ton="neutre", etiquette="TECH", humeur="neutre", images="explication"),
    "animal": dict(mots=r"chien|chat|ours|requin|baleine|dauphin|oiseau|cheval|vache|serpent|crocodile|lion|tigre|singe|"
                         r"loup|renard|animal|animaux|chiot|chaton|pingouin|manchot|aigle|poisson",
                   recit="portrait", ton="leger", etiquette="ANIMAUX", humeur="joie", images="explication"),
    "celebrite": dict(mots=r"star|chanteu|acteur|actrice|influenceu|rappeu|youtubeu|c[ée]l[ée]brit|concert|film|s[ée]rie",
                      recit="portrait", ton="leger", etiquette="PEOPLE", humeur="joie", images="explication"),
    "insolite": dict(mots=r"", recit="portrait", ton="leger", etiquette="INSOLITE", humeur="joie", images="explication"),
}
# un drame (des morts, des victimes) : ton grave quelle que soit la famille (jamais de musique joyeuse sur un deuil)
DRAME = r"\bmorts?\b|\bmortes?\b|tu[ée]s?\b|tu[ée]es\b|d[ée]c[èe]s|d[ée]c[ée]d|victimes?|bless[ée]s? graves?|p[ée]ri|noy[ée]"


def famille_du_texte(texte):
    """Famille d'un sujet d'après ses mots. Plus de mots qui correspondent = plus de poids ; à égalité, l'ordre de FAMILLES."""
    t = (texte or "").lower()
    scores = []
    for k, (nom, f) in enumerate(FAMILLES.items()):
        if not f["mots"]:
            continue
        n = len(re.findall(motif(nom), t))
        if n:
            scores.append((n + (0.5 if f["images"] == "3d" else 0), -k, nom))
    return max(scores)[2] if scores else "insolite"


def motif(famille):
    """Mots d'une famille, cherchés au DÉBUT d'un mot (06/12, Fort Hood : « ours » trouvé dans « toujours » et « recours »,
    « lion » dans « million », « chat » dans « achat » → un procès classé « animal »)."""
    m = FAMILLES.get(famille, {}).get("mots") or ""
    return r"\b(?:" + m + ")" if m else r"(?!x)x"


NICHES_FAMILLES = {"histoire": "histoire", "et_si": "science"}


def famille_verifiee(famille_ia, script_ou_sujet):
    """La famille donnée par l'IA n'est gardée que si les mots du texte la soutiennent (ou si le texte ne dit rien de plus
    précis) ; sinon la famille d'après les mots (06/12, Fort Hood : exécution d'un tireur classée « animal » par l'IA)."""
    d = script_ou_sujet or {}
    # (16/12, vidéo de Rome classée « incendie_explosion » à cause de « flammes gauloises » et « brûle Rome ») : une vidéo
    # des niches garde la famille de sa niche, jamais une famille de l'actualité devinée d'après les mots
    if d.get("format") in NICHES_FAMILLES:
        return NICHES_FAMILLES[d["format"]]
    texte = " ".join([str(d.get("titre") or ""), str(d.get("resume") or "")] +
                     [str(p.get("ecrit") or "") for p in d.get("phrases") or [] if isinstance(p, dict)]).lower()
    par_mots = famille_du_texte(texte)
    if famille_ia in FAMILLES and (famille_ia == par_mots or par_mots == "insolite" or re.search(motif(famille_ia), texte)):
        return famille_ia
    return par_mots


def info(famille):
    return FAMILLES.get(famille) or FAMILLES["insolite"]


def est_drame(texte):
    return bool(re.search(DRAME, (texte or "").lower()))


def humeur(famille, texte, humeur_ia=None):
    """Musique : celle de la famille, sauf drame (toujours « emotion » ou « tension ») ; l'IA garde la main si elle est cohérente."""
    f = info(famille)
    if est_drame(texte):
        return humeur_ia if humeur_ia in ("tension", "emotion") else "tension"
    if f["ton"] == "drame":
        return humeur_ia if humeur_ia in ("tension", "emotion", "neutre") else f["humeur"]
    return humeur_ia if humeur_ia in ("neutre", "tension", "joie", "epique", "emotion") else f["humeur"]

