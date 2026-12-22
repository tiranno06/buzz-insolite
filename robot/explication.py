"""(05/12) MOTION DESIGN PLEIN ÉCRAN comme BASE de la vidéo, pour les sujets SANS action physique.

L'auteur, après l'essai sur la vidéo Nvidia (« oui vas-y ») : en 3D, une audition au Sénat donnait 5 figurines immobiles
pendant 70 s ; en motion design, on COMPREND l'histoire (qui fait quoi, les chiffres, ce qui est interdit, qui accuse qui).
  - procès, économie, décision, techno, science, santé, record, disparition, célébrité → motion design plein écran ;
  - accident, incendie / explosion, catastrophe, sauvetage, crime, manifestation, animal, sport… → la 3D reste (événement
    physique à reconstituer) ; un texte qui raconte un choc, un feu, une explosion garde TOUJOURS la 3D.
Réglage `video.motion_base` (vrai par défaut) pour revenir à la 3D partout.

La vidéo = un fond animé qui vit toute la vidéo + une « planche » par étape du récit (1 à 3 phrases), qui arrive en glissant ;
un chapitre (« 2 · L'audition ») sous le titre ; la question finale par-dessus. Dessin : robot/rendu/explication.js.
Planches : personne (silhouette dessinée — JAMAIS de vraie photo —, nom, rôle, sa vraie phrase, ce qu'elle fait), duree
(horloge qui tourne), lieu (pictogramme + cartes d'infos), contraste (✗ ce qui était dit / ✓ ce qui est vrai), duel (deux
personnes face à face), et les formes du motion design (puce, serveurs, objet, flux, bourse, chiffres, liste).
RIEN N'EST INVENTÉ : chaque chiffre écrit est DIT dans les phrases de sa planche, chaque nom est dans le texte, chaque
citation vient de la phrase, chaque mot d'action vient du texte ; sinon la planche est refusée et remplacée par une planche
sûre tirée des mots (`secours`)."""
import re

from . import ia
from . import motion as MO
from .coherence import question_finale

FAMILLES_3D = {"accident", "incendie_explosion", "catastrophe"}      # (11/12) les seules familles en reconstitution 3D
FAMILLES_MOTION = {"proces", "decision", "economie", "techno", "science_espace", "sante", "record", "disparition", "celebrite"}
PHYSIQUE = re.compile(r"accident|collision|percut|renvers|explos|incendi|en feu|flammes|brasier|s[ée]isme|inond|naufrag|"
                      r"d[ée]raill|crash|s'est [ée]cras|effondr|fusillade|tornade|ouragan|temp[êe]te|[ée]ruption", re.I)
# (06/12, Nvidia r5 faite en 3D à cause de « les démocrates pourraient le RENVERSER dès janvier ») : un mot physique employé au
# sens FIGURÉ ne compte pas. Sens figuré = le mot est suivi ou précédé de ce qui n'est pas un objet physique.
FIGURES = [
    # renverser un gouvernement, un président, la tendance ; « le / la / les renverser » sans véhicule dans la phrase
    (r"renvers", r"renvers\w*\s+(?:le |la |les |l['’]|un |une |ce |cette |son |sa |ses )?(?:gouvernement|r[ée]gime|pouvoir|"
                 r"pr[ée]sident|premier ministre|majorit[ée]|tendance|situation|vapeur|d[ée]cision|vote|jugement|arr[êe]t|"
                 r"verdict|rapport de force|alliance|dirigeant|patron|chef|direction|conseil|ordre)|renversement de (?:situation|"
                 r"tendance|majorit[ée]|alliance|pouvoir|r[ée]gime)|(?:pourrai\w*|veu\w*|tent\w*|cherch\w*|voul\w*|peu\w*|"
                 r"risqu\w*|afin de|pour) (?:le |la |les |l['’])renvers"),
    (r"explos", r"explos\w*\s+(?:des |les |de |du |la |le )?(?:ventes|prix|cours|chiffres?|records?|compteurs?|audiences?|"
                r"bourse|demande|nombre|factures?|co[ûu]ts?|budgets?|b[ée]n[ée]fices?|actions?|valorisation|abonn|vues|"
                r"dettes?|loyers?|tarifs?|commandes?|d[ée]penses?|recettes?|profits?|revenus?|chiffre d['’]affaires)|"
                r"(?:ventes|prix|cours|chiffres?|records?|audiences?|bourse|demande|co[ûu]ts?|b[ée]n[ée]fices?|actions?|"
                r"valorisation|vues|dettes?|loyers?|tarifs?|commandes?|d[ée]penses?|recettes?|profits?|revenus?)\s+(?:\S+\s+){0,3}explos"),
    (r"effondr", r"(?:march[ée]s?|bourse|actions?|cours|titre|ventes|prix|monnaie|devise|euro|dollar|bitcoin|cote|popularit[ée]|"
                 r"audiences?|chiffre|confiance|natalit[ée]|r[ée]gime|empire|syst[èe]me|valeur|valorisation|indice|"
                 r"[ée]conomie|march[ée])\s+(?:\w+\s+){0,2}(?:s['’])?(?:est |se |s['’]|a )?\s*effondr|effondrement (?:des |du |de la |de l['’])"
                 r"(?:march|bours|action|cours|vente|prix|monnaie|confiance|natalit|r[ée]gime|empire|syst|valeur|[ée]conomie)"),
    (r"crash", r"crash (?:boursier|financier|de la bourse|des march|du bitcoin|des cryptos?)|krach"),
    (r"temp[êe]te", r"temp[êe]te (?:politique|m[ée]diatique|diplomatique|financi[èe]re|boursi[èe]re|judiciaire|de critiques|"
                   r"d['’]indignation|sur les r[ée]seaux|dans un verre)"),
    (r"incendi", r"incendiaires?|propos incendi|incendier (?:la toile|les r[ée]seaux)"),
    (r"flammes", r"(?:descendu|descend\w*|mis|met) en flammes|feu et (?:à )?flammes"),
    (r"en feu", r"(?:bourse|march[ée]|r[ée]seaux|toile|salle|public|stade) (?:\w+ )?en feu"),
    (r"[ée]ruption", r"[ée]ruption cutan|[ée]ruption de (?:col[èe]re|joie)"),
    (r"inond", r"inond\w* (?:le march|les r[ée]seaux|la toile|de (?:messages|commentaires|demandes|courriels|plaintes|appels))"),
]
VEHICULE_RENVERSE = (r"voiture|camion|bus|car\b|v[ée]hicule|moto|scooter|v[ée]lo|train|tram|bateau|navire|citerne|tracteur|"
                     r"pi[ée]ton|chauffard|conducteur|automobiliste|tonneau|chaussée|route|autoroute")


def physique(texte):
    """Le mot d'un événement PHYSIQUE (choc, feu, explosion, séisme…) employé au sens propre, phrase par phrase ; None si
    tous les mots trouvés sont au sens figuré (« le renverser dès janvier », « les ventes explosent », « krach »)."""
    for phrase in re.split(r"(?<=[.!?])\s+", str(texte or "")):
        for m in PHYSIQUE.finditer(phrase):
            mot = m.group(0).lower()
            figure = False
            for racine, motif in FIGURES:
                if re.match(racine, mot, re.I) and re.search(motif, phrase, re.I):
                    figure = True
            if mot.startswith("renvers") and not re.search(VEHICULE_RENVERSE, phrase, re.I) and not re.search(
                    r"\bse renvers|s['’]est renvers|renvers[ée]e?s? (?:par|sur)", phrase, re.I):
                figure = True                          # « renverser » sans véhicule ni chute : sens politique
            if not figure:
                return m.group(0)
    return None


JAUNE, ROUGE, VERT, BLEU = "#ffd600", "#e8323f", "#2ecc71", "#3b8cff"
CAMPS = {"contre": ROUGE, "pour": VERT}
PROPRES = ("personne", "duree", "lieu", "contraste", "duel", "trajet", "reseau", "audition", "argent", "document",
           "chronologie", "mot")
NARRATIVES = ("trajet", "reseau", "audition", "argent", "document", "chronologie", "mot")   # (06/12) formes qui RACONTENT
FORMES = PROPRES + ("schema",) + MO.FORMES           # (22/12) « schema » : phénomène DESSINÉ (robot/schemas.py)

CONSIGNE = """Tu es motion designer d'une chaîne TikTok (actualité, histoire, « Et si… ? »). La vidéo n'a PAS de reconstitution 3D : elle est
ENTIÈREMENT en motion design plein écran. RÈGLE PRINCIPALE : TOUT CE QUI EST DIT EST MONTRÉ. Chaque phrase a SA planche
(1 phrase par planche ; 2 seulement si ce sont deux phrases très courtes sur la même chose) et la planche MONTRE ce que la
phrase dit : qui, quoi, où, combien, vers où, avec qui — jamais une silhouette seule, jamais un pictogramme vague.
Couvre TOUTES les phrases sauf la dernière (la question). Choisis la forme qui RACONTE le mieux la phrase, varie les formes :
- "trajet" (quelque chose part de A vers B : contrebande, exportation, détournement, livraison, fuite d'argent) :
  {"depuis": {"nom"}, "vers": {"nom"}, "etape": {"nom"} (escale, facultatif), "quoi" (ce qui voyage, 3 mots), "emoji_quoi",
  "tampon": "CONTREBANDE" (mot du texte, facultatif), "titre" (3 mots du texte)}
- "reseau" (qui est lié à qui : relation, liens, partenaire, soupçon) : {"noeuds": [{"nom", "role"}] (2 à 4),
  "liens": [{"de": 0, "a": 1, "texte": "relation" (mot du texte), "suspect": true|false}], "titre"}
- "audition" (une audition, un interrogatoire, un élu qui parle à un témoin) : {"temoin": {"nom", "role"}, "face": {"nom"
  (ex. « Commissions de la Chambre »), "role"}, "parle": "temoin"|"face", "orateur" (nom de celui qui parle, facultatif),
  "citation" (SA vraie phrase entre guillemets dans le texte, facultatif), "propos" (ce qu'il dit, mots du texte, facultatif),
  "valeur" (durée dite, facultatif), "mention" (« À huis clos », facultatif)}
- "argent" (une somme d'argent) : {"valeur": "53 millions de dollars", "texte" (en quoi, 5 mots), "nom" (qui), "role",
  "points" (1 action courte du texte, facultatif)}
- "document" (rapport, loi, plainte, assignation, accord, dispositif) : {"titre" (le document, mots du texte), "nom" (qui
  l'écrit ou le dépose), "vers" (à qui, facultatif), "lignes" (1 à 3 bouts du texte), "tampon" (mot du texte, facultatif)}
- "chronologie" (plusieurs dates ou étapes dites) : {"etapes": [{"quand" (le repère ÉCRIT : « 1206 », « Après un an »),
  "quoi"}] (2 à 4)}
- "mot" (phrase sans objet à montrer : ses mots forts en très grand, un par un) : {"mots": ["CHAMBRE", "MAGMATIQUE"] (1 ou 2
  mots qui se SUIVENT dans la phrase : une vraie expression, jamais un mot de temps ou de mesure — seconde, minute, jour,
  environ, mètre, millénaire —, jamais un verbe), "emoji", "sous" (5 mots de la phrase)}
- "personne" : {"nom", "role" (qui c'est, 8 mots au plus), "camp": "pour"|"contre"|"neutre", "citation" (SA vraie phrase,
  recopiée du texte, 8 mots au plus, facultatif), "points" (1 ou 2 actions courtes tirées du texte : « Accuse de mensonge »)}
- "duree" : une durée dite (« 11 heures ») : {"nom" (qui), "role", "valeur": "11 heures", "texte": "d'interrogatoire",
  "mention": "À huis clos" (facultatif)}
- "lieu" : {"emoji", "titre" (le lieu, du texte), "cartes": [{"grand": "3 DÉC.", "petit": "jeudi"}] (2 au plus)}
- "contraste" : ce qui était dit / ce qui est vrai : {"lignes": [{"quand", "quoi", "ok": false}, {"quand", "quoi", "ok": true}],
  "conclusion" (3 mots du texte au plus)}
- "duel" : deux camps face à face : {"gens": [{"nom", "role", "plus": true|false}], "titre"}
- "puce" (une puce, un composant) : {"nom", "infos": [{"valeur", "texte"}]} ; "serveurs" (centres de données, IA) : {"infos"}
- "objet" (tout autre objet central) : {"emoji", "nom", "infos": [...]}
- "bourse" : {"nom", "variation": "+2,7 %", "texte"} ; "chiffres" : 1 à 3 chiffres (jamais une date) : {"titre", "infos": [{"valeur", "texte"}]}
- "liste" : 2 à 4 points : {"titre", "points": [{"texte", "ok": true|false}]} — ✓ / ✗ SEULEMENT si la phrase juge vrai / faux.
Chaque planche a aussi "phrases": [numéros] et "chapitre" (celui de la RECETTE donnée avec le texte). RÈGLES : chaque chiffre écrit doit être DIT dans les phrases de la planche ; chaque nom doit
être dans le texte ; rien d'inventé (pas de chiffre, pas de citation, pas d'action que le texte ne dit pas). Un rôle vient du
texte ou de « QUI EST QUI ».
Donne aussi "titre" (titre affiché en haut, 45 signes au plus, le mot le plus fort entre **astérisques**), "lieu_date"
(ex. "WASHINGTON · 3 DÉCEMBRE"), "source" (ex. "Source : Sénat américain, Bloomberg") et "cles" (pour chaque phrase, 1 ou
2 mots importants à surligner : {"0": ["contrebande"]}).
Réponds uniquement en JSON : {"titre": "", "lieu_date": "", "source": "", "cles": {}, "planches": [{"phrases": [0], "forme": "trajet", "chapitre": "La contrebande", ...}]}"""


def choisir(script, reglages=None):
    """Vrai si la vidéo est en motion design plein écran (sujet sans action physique)."""
    if script.get("format") == "et_si":             # (12/12) « Et si… ? » : toujours en motion design
        return True
    if reglages is not None and not ((reglages.get("video") or {}).get("motion_base", True)):
        return False
    if script.get("format") in ("semaine", "monde60", "histoire"):
        return False
    phrases = [p["ecrit"] for p in script.get("phrases") or []]
    texte = " ".join(phrases)
    famille = script.get("famille")
    if famille in JUDICIAIRES and part_physique(phrases) <= PART_PHYSIQUE_MAX:
        return True                                 # (06/12, Fort Hood) un récit surtout judiciaire : motion design
    # (11/12, décision de l'auteur) la 3D SEULEMENT là où notre moteur est vraiment bon : accidents, incendies / explosions,
    # catastrophes naturelles, quand le texte raconte l'action. Tout le reste (manifestation, sport, animal, crime, procès,
    # insolite…) est en motion design : la 3D y donnait des figurines immobiles.
    return not (famille in FAMILLES_3D and physique(texte))


# (06/12, Fort Hood : 17 phrases dont 1 seule raconte la fusillade de 2009, le reste = condamnation, appels, Cour suprême ;
# faite en 3D : 4 figurines immobiles dans un champ) : un crime ou un procès raconté SURTOUT par la justice est en motion
# design ; la 3D reste pour un crime dont l'action physique est le cœur du récit
JUDICIAIRES = {"crime", "proces", "disparition"}
PART_PHYSIQUE_MAX = 0.3
ACTION_CRIME = re.compile(r"\b(?:tir[ée]?s?|tire|abat|abattu|poignard|frapp|braqu|fusillade|attaque|course-poursuite|"
                          r"s'enfui|prend la fuite|percut|explos|incendi|en feu|agress|enl[èe]v)", re.I)


def part_physique(phrases):
    """Part des phrases (sans la question) qui racontent une action physique (choc, tir, fuite, feu…)."""
    ph = [p for p in phrases[:-1] if p] if len(phrases) > 1 else list(phrases)
    if not ph:
        return 0.0
    return sum(1 for p in ph if physique(p) or ACTION_CRIME.search(p)) / len(ph)


# ---------------------------------------------------------------- (11/12) RECETTES
# L'auteur : « des vidéos plus fiables, plus qualitatives, qui vont droit au but ». Chaque vidéo suit la MÊME structure en
# 4 temps (chapitres fixes) ; pour chaque temps, la famille du sujet donne un menu court de formes qui marchent. L'IA ne fait
# plus que choisir dans ce menu et remplir les cases avec les faits du texte : moins de liberté = moins de planches ratées,
# et des vidéos qui se ressemblent dans leur construction (le spectateur sait où il est).
TEMPS = ("L'essentiel", "Le contexte", "Les faits", "Le bilan")
ACCROCHE = ("chiffres", "personne", "objet", "argent", "lieu", "mot")
CONTEXTE = ("lieu", "personne", "chronologie", "reseau", "duel", "document")
BILAN = ("chiffres", "contraste", "liste", "argent", "document", "personne", "chronologie")
FAITS = {
    "proces": ("audition", "document", "personne", "duel", "contraste", "duree", "chronologie"),
    "crime": ("chronologie", "lieu", "personne", "document", "trajet", "argent"),
    "disparition": ("lieu", "chronologie", "personne", "liste"),
    "decision": ("document", "duel", "contraste", "liste", "personne", "chiffres"),
    "economie": ("argent", "bourse", "chiffres", "trajet", "duel", "contraste"),
    "techno": ("puce", "serveurs", "objet", "reseau", "trajet", "chiffres"),
    "science_espace": ("objet", "chiffres", "chronologie", "contraste", "liste"),
    "sante": ("chiffres", "objet", "liste", "contraste", "personne"),
    "record": ("chiffres", "argent", "duree", "objet", "contraste"),
    "celebrite": ("personne", "reseau", "argent", "chiffres", "chronologie", "duel"),
    "sport": ("duel", "chiffres", "personne", "chronologie", "liste"),
    "animal": ("objet", "lieu", "chiffres", "personne", "chronologie"),
    "manifestation": ("lieu", "chiffres", "duel", "personne", "chronologie"),
    "sauvetage": ("chronologie", "lieu", "personne", "duree", "chiffres"),
    "decouverte": ("objet", "lieu", "chronologie", "chiffres", "contraste"),
}
FAITS_PAR_DEFAUT = ("objet", "personne", "chiffres", "lieu", "chronologie", "liste")


# (12/12) niche « Et si… ? » : un scénario raconté dans le temps, 4 temps fixes à lui
TEMPS_ET_SI = ("La question", "Tout de suite", "Les jours suivants", "Bien plus tard")
ET_SI_MENUS = (("objet", "mot", "chiffres", "lieu"), ("chronologie", "duree", "chiffres", "objet", "contraste"),
               ("chronologie", "duree", "chiffres", "liste", "lieu", "contraste"),
               ("chronologie", "duree", "contraste", "liste", "chiffres", "objet"))


def recette(script):
    """Pour chaque phrase (sauf la question) : (chapitre, formes permises). Phrase 0 = l'essentiel (accroche) ; ~20 %
    suivants = le contexte ; le milieu = les faits (menu de la famille) ; les ~20 % de la fin = le bilan."""
    n = max(0, len(script.get("phrases") or []) - 1)
    if script.get("format") == "et_si":             # la question, puis tout de suite / les jours suivants / bien plus tard
        tiers = max(1, round((n - 1) / 3))
        return [(TEMPS_ET_SI[0], ET_SI_MENUS[0]) if k == 0 else
                (TEMPS_ET_SI[min(3, 1 + (k - 1) // tiers)], ET_SI_MENUS[min(3, 1 + (k - 1) // tiers)]) for k in range(n)]
    faits = FAITS.get(script.get("famille"), FAITS_PAR_DEFAUT)
    ctx = max(1, round(n * 0.2))
    fin = max(1, round(n * 0.2)) if n >= 6 else 0
    out = []
    for k in range(n):
        if k == 0:
            out.append((TEMPS[0], ACCROCHE))
        elif k <= ctx:
            out.append((TEMPS[1], CONTEXTE))
        elif fin and k >= n - fin:
            out.append((TEMPS[3], BILAN))
        else:
            out.append((TEMPS[2], faits))
    return out


def forme_permise(forme, k, script, rec=None):
    """La forme est dans le menu du temps de la phrase k, ou la phrase l'impose (une somme → argent, une durée → duree,
    un chiffre → chiffres) : une bonne planche n'est jamais refusée pour une question de menu."""
    rec = rec or recette(script)
    if not 0 <= k < len(rec) or forme in rec[k][1]:
        return True
    t = str(script["phrases"][k].get("ecrit") or "")
    return (forme == "argent" and bool(MONTANT.search(t))) or (forme == "duree" and bool(DUREE.search(t))) \
        or (forme == "chiffres" and bool(re.search(r"\d", t))) or (forme == "personne" and bool(personnes_de(t)))


def texte_recette(script):
    """La recette donnée à l'IA : pour chaque groupe de phrases, son chapitre et ses formes."""
    rec, lignes, debut = recette(script), [], 0
    for k in range(1, len(rec) + 1):
        if k == len(rec) or rec[k] != rec[debut]:
            nums = f"{debut}" if k - 1 == debut else f"{debut} à {k - 1}"
            lignes.append(f"- phrases {nums} → chapitre « {rec[debut][0]} », formes : {', '.join(rec[debut][1])}")
            debut = k
    return ("RECETTE DE LA VIDÉO (obligatoire) : chaque planche prend le chapitre de ses phrases et une forme de SON menu "
            "(une somme d'argent, une durée, un chiffre ou une personne citée peuvent toujours prendre leur forme) :\n"
            + "\n".join(lignes))


def appliquer_recette(planches, script):
    """Chapitres de la recette, dans l'ordre (jamais un chapitre inventé par l'IA)."""
    rec = recette(script)
    for pl in planches:
        k = (pl.get("phrases") or [0])[0]
        if 0 <= k < len(rec):
            pl["chapitre"] = rec[k][0]
    return planches


# ---------------------------------------------------------------- contrôles
def _plat(t):
    return MO._plat(t)


def _mots(t):
    return [w for w in re.findall(r"[a-zà-ÿ0-9']+", _plat(t)) if len(w) >= 4]


def _vient_du(x, source, part=0.75):
    """Les mots de x (4 lettres et plus) viennent de la source (racine de 5 lettres), à `part` au moins."""
    mots = _mots(x)
    if not mots:
        return True
    src = _plat(source)
    ok = sum(1 for w in mots if w[:5] in src)
    return ok >= part * len(mots)


def _textes(pl):
    out = MO._textes(pl)
    out += [pl.get(k) for k in ("role", "citation", "valeur", "mention", "tampon", "conclusion") if pl.get(k)]
    out += [x for x in pl.get("points") or [] if isinstance(x, str)]
    for c in pl.get("cartes") or []:
        if isinstance(c, dict):
            out += [c.get("grand"), c.get("petit")]
    for l in pl.get("lignes") or []:
        if isinstance(l, dict):
            out += [l.get("quand"), l.get("quoi")]
    for g in pl.get("gens") or []:
        if isinstance(g, dict):
            out += [g.get("nom"), g.get("role")]
    # (06/12) formes qui racontent : trajet, réseau, audition, argent, document, chronologie, mots
    for k in ("etape", "temoin", "face"):
        if isinstance(pl.get(k), dict):
            out += [pl[k].get("nom"), pl[k].get("role")]
    if pl.get("forme") in NARRATIVES and isinstance(pl.get("vers"), str):
        out.append(pl["vers"])
    out += [pl.get(k) for k in ("orateur", "propos", "sous", "date") if pl.get(k)]
    for x in pl.get("noeuds") or []:
        if isinstance(x, dict):
            out += [x.get("nom"), x.get("role")]
    out += [l.get("texte") for l in pl.get("liens") or [] if isinstance(l, dict)]
    out += [x for x in pl.get("lignes") or [] if isinstance(x, str)]
    for e in pl.get("etapes") or []:
        if isinstance(e, dict):
            out += [e.get("quand"), e.get("quoi")]
    out += [x for x in pl.get("mots") or [] if isinstance(x, str)]
    return [str(x) for x in out if x]


def textes_affiches(pl):
    """Tout ce qu'une planche écrit à l'écran (pour la cohérence : chiffres du bilan affichés)."""
    return " ".join(_textes(pl))


def _court(x, n):
    """Texte borné à n signes, coupé au MOT entier (« directeur général de Nvidi » faisait croire à un nom inventé)."""
    t = re.sub(r"\s{2,}", " ", str(x or "").replace("**", "")).strip()
    if len(t) > n:
        coupe = t[:n + 1].rsplit(" ", 1)[0]
        t = coupe if len(coupe) >= n // 2 else t[:n]
    # (06/12, r10 : « DÉFENDU JENSEN HUANG EN », « RÉPONSES PLUS FRANCHES QUE ») : jamais un petit mot qui pend à la fin
    for _ in range(3):
        u = re.sub(r"\s+(?:de|du|des|d'|d’|la|le|les|l'|l’|à|au|aux|et|en|ou|par|pour|sur|sous|avec|dans|vers|un|une|ce|ces|"
                   r"son|sa|ses|leur|que|qu'|qui|dont|plus|moins|très|si|ni|mais|car)$", "", t, flags=re.I).rstrip(" ,;:")
        if u == t or len(u.split()) < 1:
            break
        t = u
    return t


PAYS = {"chine": "🇨🇳", "russie": "🇷🇺", "etats-unis": "🇺🇸", "amerique": "🇺🇸", "usa": "🇺🇸", "france": "🇫🇷", "iran": "🇮🇷",
        "ukraine": "🇺🇦", "inde": "🇮🇳", "japon": "🇯🇵", "taiwan": "🇹🇼", "coree du sud": "🇰🇷", "coree du nord": "🇰🇵", "coree": "🇰🇷",
        "israel": "🇮🇱", "europe": "🇪🇺", "union europeenne": "🇪🇺", "allemagne": "🇩🇪", "royaume-uni": "🇬🇧", "angleterre": "🇬🇧",
        "singapour": "🇸🇬", "hong kong": "🇭🇰", "malaisie": "🇲🇾", "vietnam": "🇻🇳", "thailande": "🇹🇭", "indonesie": "🇮🇩",
        "mexique": "🇲🇽", "canada": "🇨🇦", "bresil": "🇧🇷", "argentine": "🇦🇷", "espagne": "🇪🇸", "italie": "🇮🇹", "belgique": "🇧🇪",
        "suisse": "🇨🇭", "turquie": "🇹🇷", "egypte": "🇪🇬", "maroc": "🇲🇦", "algerie": "🇩🇿", "tunisie": "🇹🇳", "liban": "🇱🇧",
        "syrie": "🇸🇾", "irak": "🇮🇶", "arabie saoudite": "🇸🇦", "qatar": "🇶🇦", "emirats arabes unis": "🇦🇪", "dubai": "🇦🇪",
        "pakistan": "🇵🇰", "afghanistan": "🇦🇫", "australie": "🇦🇺", "afrique du sud": "🇿🇦", "nigeria": "🇳🇬", "senegal": "🇸🇳",
        "pologne": "🇵🇱", "pays-bas": "🇳🇱", "portugal": "🇵🇹", "grece": "🇬🇷", "venezuela": "🇻🇪", "colombie": "🇨🇴", "cuba": "🇨🇺"}
PAYS_RE = "|".join(sorted((re.escape(k) for k in PAYS), key=len, reverse=True))


def drapeau(nom):
    """Le drapeau d'un pays nommé (« Chine » → 🇨🇳), sinon ""."""
    t = _plat(nom).strip()
    return PAYS.get(t) or PAYS.get(re.sub(r"^(?:la|le|les|l')\s*", "", t), "")


# ---------------------------------------------------------------- RÈGLE PRINCIPALE (06/12, l'auteur : « tout ce qui est
# dit doit être reconstruit en 3D ou fait en motion design ») : une planche MONTRE sa phrase = elle écrit ou dessine au
# moins un élément PROPRE à cette phrase (un nombre dit, un nom, un mot fort)
VIDES = set(("avec dans pour plus cette leur leurs sont etait etaient avoir etre fait faire tout tous toute elle elles aussi "
             "depuis apres avant entre sous selon comme mais dont encore alors ainsi tres bien meme quand deja chez vers "
             "contre pendant aujourd hier demain toujours jamais plusieurs autre autres question cela celui celle ceux "
             "avait avaient seront serait sera peut peuvent doit doivent devait pourrait pourraient semble nombreux "
             "nombreuses certains certaines quelque quelques notamment egalement desormais encore "
             # (18/12, essais du studio : « POURTANT QUERELLES », « ET » en très grand) : mots de liaison jamais à l'écran
             "pourtant cependant toutefois neanmoins donc ensuite puis enfin aussitot soudain alors").split())
LIAISONS = set("et ou mais donc or ni car si puis alors enfin ensuite pourtant cependant toutefois neanmoins aussitot".split())


def elements(phrase):
    """Ce qu'une phrase DIT de précis : nombres, noms, mots forts (racine de 5 lettres)."""
    noms = {_plat(w) for w in re.findall(r"\b[A-ZÀ-Ý][\wÀ-ÿ-]{2,}", phrase or "") if _plat(w) not in PAS_UN_NOM}
    mots = {w[:5] for w in _mots(phrase) if w not in VIDES and len(w) >= 5} - {n[:5] for n in noms}   # un nom n'est pas un mot fort
    return MO._nombres(phrase), noms, mots


def montre(pl, phrase):
    """Vrai si la planche montre quelque chose de PROPRE à la phrase : un nombre dit, un mot fort ; un nom seul suffit
    seulement pour une phrase qui n'a presque rien d'autre (sinon « Jensen Huang » seul « montrerait » toutes ses phrases)."""
    if pl.get("forme") == "schema":
        from . import schemas as SC
        return SC.montre(pl, phrase)
    aff = textes_affiches(pl)
    nombres, noms, mots = elements(phrase)
    if nombres & MO._nombres(aff):
        return True
    if mots & {w[:5] for w in _mots(aff)}:
        return True
    a = _plat(aff)
    return any(re.search(r"\b" + re.escape(n) + r"\b", a) for n in noms) and len(mots) <= 2


def _nettoyer(pl, forme):
    """Planche propre (champs connus, longueurs bornées) ; les formes du motion design passent par motion._propre."""
    if forme in MO.FORMES:
        out = MO._propre(pl, 0, forme)
        out.pop("phrase", None)
        if forme == "flux" and pl.get("tampon"):
            out["tampon"] = _court(pl["tampon"], 14).upper()
        return out
    if forme == "schema":
        return {k: pl.get(k) or "" for k in ("forme", "scene", "etat", "valeur", "texte")}
    out = dict(forme=forme)
    if forme == "personne":
        out.update(nom=_court(pl.get("nom"), 24), role=_court(pl.get("role"), 60),
                   couleur=CAMPS.get(str(pl.get("camp")), JAUNE),
                   points=[_court(x, 28) for x in (pl.get("points") or []) if isinstance(x, str) and x.strip()][:2],
                   emoji=_court(pl.get("emoji") or emoji_role(pl.get("role")), 8))
        if pl.get("citation"):
            out["citation"] = _court(str(pl["citation"]).strip("«»\"' "), 60)
            out["bulle"] = "#fff"
    elif forme == "duree":
        out.update(nom=_court(pl.get("nom"), 18), role=_court(pl.get("role"), 26), valeur=_court(pl.get("valeur"), 14),
                   texte=_court(pl.get("texte"), 24), mention=_court(pl.get("mention"), 16))
    elif forme == "lieu":
        out.update(emoji=_court(pl.get("emoji") or "🏛️", 8), titre=_court(pl.get("titre"), 32),
                   cartes=[dict(grand=_court(c.get("grand"), 10), petit=_court(c.get("petit"), 22))
                           for c in pl.get("cartes") or [] if isinstance(c, dict) and c.get("grand")][:2])
    elif forme == "contraste":
        out.update(lignes=[dict(quand=_court(l.get("quand"), 22), quoi=_court(l.get("quoi"), 70), ok=l.get("ok") is not False)
                           for l in pl.get("lignes") or [] if isinstance(l, dict) and l.get("quoi")][:2],
                   conclusion=_court(pl.get("conclusion"), 18))
    elif forme == "trajet":
        for c in ("depuis", "vers", "etape"):
            d = pl.get(c) if isinstance(pl.get(c), dict) else ({"nom": pl[c]} if isinstance(pl.get(c), str) else {})
            if d.get("nom"):
                out[c] = dict(nom=_court(d.get("nom"), 20), emoji=drapeau(d.get("nom")) or _court(d.get("emoji") or "", 8) or "🏢")
        out.update(quoi=_court(pl.get("quoi"), 24), emoji_quoi=_court(pl.get("emoji_quoi"), 8), tampon=_court(pl.get("tampon"), 14).upper(),
                   titre=_court(pl.get("titre"), 26))
    elif forme == "reseau":
        noeuds = [dict(nom=_court(x.get("nom"), 34), role=_court(x.get("role"), 30)) for x in pl.get("noeuds") or []
                  if isinstance(x, dict) and x.get("nom")][:4]
        liens = []
        for l in pl.get("liens") or []:
            if isinstance(l, dict) and str(l.get("de")).isdigit() and str(l.get("a")).isdigit():
                a_, b_ = int(l["de"]), int(l["a"])
                if a_ != b_ and a_ < len(noeuds) and b_ < len(noeuds):
                    liens.append(dict(de=a_, a=b_, texte=_court(l.get("texte"), 20), suspect=bool(l.get("suspect"))))
        out.update(noeuds=noeuds, liens=liens[:4], titre=_court(pl.get("titre"), 26))
    elif forme == "audition":
        for c in ("temoin", "face"):
            d = pl.get(c) if isinstance(pl.get(c), dict) else {}
            out[c] = dict(nom=_court(re.sub(r"^(?:des|les|la|le|du|une?)\s+", "", str(d.get("nom") or "")).strip()[:1].upper()
                                     + re.sub(r"^(?:des|les|la|le|du|une?)\s+", "", str(d.get("nom") or "")).strip()[1:], 46),
                          role=_court(d.get("role"), 30))
        out.update(parle="face" if pl.get("parle") == "face" else "temoin", orateur=_court(pl.get("orateur"), 24),
                   role_orateur=_court(pl.get("role_orateur"), 26), propos=_court(pl.get("propos"), 70),
                   valeur=_court(pl.get("valeur"), 14), mention=_court(pl.get("mention"), 18), date=_court(pl.get("date"), 16))
        if pl.get("citation"):
            out["citation"] = _court(str(pl["citation"]).strip("«»\"' "), 96)
    elif forme == "argent":
        out.update(valeur=_court(pl.get("valeur"), 30), texte=_court(pl.get("texte"), 34), nom=_court(pl.get("nom"), 24),
                   role=_court(pl.get("role"), 30), points=[_court(x, 30) for x in pl.get("points") or [] if isinstance(x, str) and x.strip()][:1])
    elif forme == "document":
        out.update(titre=_court(pl.get("titre"), 30), nom=_court(pl.get("nom"), 26),
                   vers=_court(pl.get("vers") if isinstance(pl.get("vers"), str) else (pl.get("vers") or {}).get("nom"), 34),
                   lignes=[_court(x, 44) for x in pl.get("lignes") or [] if isinstance(x, str) and x.strip()][:3],
                   tampon=_court(pl.get("tampon"), 14).upper(), emoji=_court(pl.get("emoji") or "📄", 8))
    elif forme == "chronologie":
        out.update(etapes=[dict(quand=_court(e.get("quand"), 14), quoi=_court(e.get("quoi"), 40)) for e in pl.get("etapes") or []
                           if isinstance(e, dict) and e.get("quand") and e.get("quoi")][:4], titre=_court(pl.get("titre"), 26))
    elif forme == "mot":
        out.update(mots=[_court(x, 16).upper() for x in pl.get("mots") or [] if isinstance(x, str) and x.strip()][:3],
                   emoji=_court(pl.get("emoji"), 8), sous=_court(pl.get("sous"), 74))
    elif forme == "duel":
        out.update(titre=_court(pl.get("titre"), 26),
                   gens=[dict(nom=_court(g.get("nom"), 16), role=_court(g.get("role"), 24), plus=bool(g.get("plus")))
                         for g in pl.get("gens") or [] if isinstance(g, dict) and g.get("nom")][:2])
    return out


def verbe_conjugue(m):
    """(20/12) « PROJETTE », « DÉTECTE » : forme conjuguée d'un verbe (Lexique) qui n'est pas aussi un nom ou un adjectif."""
    from .phonetique import verbes
    from .chronologie import _nature
    w = str(m).lower()
    return w in verbes() and _nature(w) in ("", "VER", "AUX")


def chiffre_a_montrer(texte):
    """(20/12) un chiffre qui compte quelque chose (« 1 000 km³ », « 10 °C », « 3 millions ») — ni une année, ni une date."""
    t = re.sub(r"\b(?:en|dès|vers|depuis|l'an|année)\s+-?\d{3,4}\b|\b\d{1,2}(?:er)?\s+(?:janvier|février|mars|avril|mai|juin|juillet|"
               r"août|septembre|octobre|novembre|décembre)\b|\b(?:1[0-9]|20)\d{2}\b", " ", str(texte), flags=re.I)
    return bool(re.search(r"\d[\d\s\u202f\u00a0]*(?:[.,]\d+)?\s*(?:%|°|km|m\b|kg|t\b|millions?|milliards?|mille|tonnes?|"
                          r"degrés?|ans?\b|jours?|heures?|mètres?|kilomètres?|morts?|personnes?|habitants?|fois)", t, flags=re.I))


def raison_refus(pl, script):
    """None si la planche est sûre, sinon pourquoi elle est refusée."""
    ph = [p["ecrit"] for p in script["phrases"]]
    n = len(ph)
    forme = pl.get("forme")
    nums = pl.get("phrases") or []
    if forme not in FORMES:
        return f"forme inconnue « {forme} »"
    if forme == "schema":                               # posée par le robot, jamais inventée par l'IA
        from . import schemas as SC
        return None if nums and all(isinstance(k, int) and 0 <= k < n - 1 for k in nums) and any(SC.montre(pl, ph[k]) for k in nums) \
            else "scène dessinée sans rapport avec sa phrase"
    if not nums or any(not isinstance(k, int) or not 0 <= k < n - 1 for k in nums):
        return "phrases hors du texte (ou sur la question)"
    ici = " ".join(ph[k] for k in nums)
    tout = " ".join(ph) + " " + str(script.get("titre") or "") + " " + str(script.get("sujet_titre") or "")
    d = script.get("_dossier") or {}
    qui = " ".join(f"{p.get('nom')} {p.get('qui')}" for p in (d.get("personnes") or []) if isinstance(p, dict)) if isinstance(d, dict) else ""
    dits = MO._nombres_dits(ici)
    libres = {str(pl.get(k)) for k in ("titre", "mot_bloque", "tampon", "conclusion", "mention") if pl.get(k)}
    noms = {str(pl.get("nom") or "")} | {str(g.get("nom")) for g in pl.get("gens") or [] if isinstance(g, dict)}
    for x in _textes(pl):
        faux = MO._nombres(x) - dits
        if faux:
            return f"chiffre « {', '.join(sorted(faux))} » jamais dit dans ses phrases"
        if x in libres:                                 # (mots du texte contrôlés à part, souvent en MAJUSCULES)
            continue
        # (Nvidia r4 du 05/12 : « Avertit », « Déclaration » refusés comme « noms ») : hors des champs de NOM, le 1er mot
        # d'un texte a une majuscule parce qu'il commence le texte, ce n'est pas un nom propre
        propres = MO._propres(x) if x in noms else [w for w in MO._propres(x) if not x.lstrip("«»\"' ").startswith(w)]
        nom = next((w for w in propres if len(w) > 2 and not re.search(r"\b" + re.escape(_plat(w)) + r"\b", _plat(tout + " " + qui))), None)
        if nom and x == str(pl.get("nom") or "") and forme != "personne":
            pl["nom"] = ""                              # objet, puce… : le nom inventé est retiré, la planche reste
            continue
        if nom and x in (pl.get("points") or []):
            pl["points"] = [y for y in pl["points"] if y != x]
            continue
        if nom:
            return f"nom « {nom} » absent du texte"
    # (06/12, Nvidia r6) : « citation » qui n'est cité par personne, rôle « ex-président » inventé, « chiffre » sans chiffre
    from . import defauts as DF
    if pl.get("citation") and _vient_du(pl["citation"], ici, 0.8) and not DF._dans_citations(pl["citation"], [ph[k] for k in nums]):
        pl.pop("citation", None); pl.pop("bulle", None)  # mots de la phrase mais cités par PERSONNE : bulle retirée
    # (une citation qui n'est même pas dans la phrase reste refusée plus bas : planche inventée)
    for x in [pl] + [g for g in pl.get("gens") or [] if isinstance(g, dict)]:
        if x.get("role") and DF.ANCIEN.search(x["role"]) and not DF.ANCIEN.search(tout + " " + qui):
            x["role"] = ""                              # le texte ne dit pas « ancien » : rôle retiré
    if forme == "chiffres":
        pl["infos"] = [i for i in pl.get("infos") or [] if not isinstance(i, dict) or re.search(r"\d", str(i.get("valeur") or ""))]
    if forme == "personne":
        if not pl.get("nom") or not re.search(r"\b" + re.escape(_plat(pl["nom"])) + r"\b", _plat(tout)):
            return "personne absente du texte"
        if _plat(str(pl["nom"]).split()[0]) in PAS_UN_NOM:   # (19/12, Yellowstone : « Cinq » (ans plus tard) en personne)
            return f"« {pl['nom']} » n'est pas une personne"
        if pl.get("citation") and not _vient_du(pl["citation"], ici, 0.8):
            return "citation qui n'est pas dans la phrase"
        if pl.get("role") and not _vient_du(pl["role"], tout + " " + qui, 0.7):
            return "rôle inventé"
        pl["points"] = [x for x in pl.get("points") or [] if _vient_du(x, ici, 0.6)]   # action non dite : retirée, la planche reste
    if forme == "duree" and not MO._nombres(pl.get("valeur")):
        return "durée sans chiffre"
    if forme == "lieu" and pl.get("titre") and not _vient_du(pl["titre"], tout, 0.7):
        return "lieu absent du texte"
    if forme == "contraste":
        if len(pl.get("lignes") or []) != 2 or any(not _vient_du(l["quoi"], ici, 0.6) for l in pl["lignes"]):
            return "contraste qui ne vient pas du texte"
        # (19/12, Yellowstone : « ACTUELLEMENT ✗ Éruption prévue / RÉALITÉ ✓ Aucune éruption prévue » pour « aucune éruption
        # n'est prévue ») : un moment (« quand ») est DIT dans la phrase ; « aujourd'hui / avant » n'est permis qu'en face d'un
        # moment dit ; une ligne qui affirme ce que la phrase NIE est inventée
        for l in pl["lignes"]:
            q = str(l.get("quand") or "")
            if q and not _vient_du(q, ici, 0.6) and not re.match(r"(?i)\s*(aujourd|avant|apr[eè]s|maintenant|actuellement|hier)\b", q):
                return f"contraste : moment « {q} » jamais dit"
        neg = re.search(r"\b(aucune?|jamais|ni|pas|plus|sans)\b", _plat(ici))
        for l in pl["lignes"]:
            if neg and not re.search(r"\b(aucune?|jamais|pas|plus|sans|ne|n)\b", _plat(l["quoi"])) and l.get("ok") is False:
                return "contraste qui affirme ce que la phrase nie"
        if pl.get("conclusion") and not _vient_du(pl["conclusion"], tout, 0.6):
            pl["conclusion"] = ""
        # (18/12, Lune : « POUR LE VIVANT » en très grand) : une conclusion porte un vrai mot fort, jamais un bout de phrase
        if pl.get("conclusion") and (not any(_mot_fort(w) for w in re.findall(r"[A-Za-zÀ-ÿ’'-]+", pl["conclusion"]))
                                     or re.match(r"(?i)(?:pour|de|du|des|le|la|les|à|au|aux|en|et|sur|par)\b", pl["conclusion"])):
            pl["conclusion"] = ""
    if forme == "duel" and len(pl.get("gens") or []) != 2:
        return "duel sans deux personnes"
    if forme == "duel":
        for g in pl["gens"]:
            if g.get("role") and not _vient_du(g["role"], tout + " " + qui, 0.7):
                g["role"] = ""                          # rôle que le texte ne dit pas : le nom seul
    # (06/12) formes qui racontent : chaque morceau vient de la phrase, sinon il est retiré (ou la planche refusée)
    if forme == "trajet":
        if not (pl.get("vers") or {}).get("nom"):
            return "trajet sans arrivée"
        if pl.get("tampon") and not _vient_du(pl["tampon"], tout, 0.6):
            pl["tampon"] = ""
        if pl.get("quoi") and not _vient_du(pl["quoi"], ici, 0.6):
            pl["quoi"] = ""
    if forme == "reseau":
        for l in pl.get("liens") or []:
            if l.get("texte") and not _vient_du(l["texte"], ici, 0.6):
                l["texte"] = ""
        if len(pl.get("noeuds") or []) < 2 or not pl.get("liens"):
            return "réseau sans lien"
        for x in pl["noeuds"]:
            if x.get("role") and not _vient_du(x["role"], tout + " " + qui, 0.7):
                x["role"] = ""
            if not _vient_du(x["nom"], tout + " " + qui, 0.75):
                return f"« {x['nom']} » absent du texte"
    if forme == "audition":
        if not (pl["temoin"].get("nom") or pl["face"].get("nom")):
            return "audition sans personne"
        for c in ("temoin", "face"):
            if pl[c].get("nom") and not _vient_du(pl[c]["nom"], tout + " " + qui, 0.75):
                return f"« {pl[c]['nom']} » absent du texte"
            if pl[c].get("role") and not _vient_du(pl[c]["role"], tout + " " + qui, 0.7):
                pl[c]["role"] = ""
        if pl.get("citation") and not (_vient_du(pl["citation"], ici, 0.8) and DF._dans_citations(pl["citation"], [ph[k] for k in nums])):
            pl["citation"] = ""
        for c in ("propos", "mention"):
            if pl.get(c) and not _vient_du(pl[c], ici if c == "propos" else tout, 0.6):
                pl[c] = ""
        if pl.get("valeur") and not MO._nombres(pl["valeur"]):
            pl["valeur"] = ""
    if forme == "argent" and not (MO._nombres(pl.get("valeur")) and re.search(r"dollar|euro|€|\$|livre|yuan|franc|million|milliard",
                                                                               str(pl.get("valeur")), re.I)):
        return "argent sans somme"
    if forme == "argent":
        if pl.get("texte") and not _vient_du(pl["texte"], ici, 0.6):
            pl["texte"] = ""
        pl["points"] = [x for x in pl.get("points") or [] if _vient_du(x, ici, 0.6)]
        if pl.get("role") and not _vient_du(pl["role"], tout + " " + qui, 0.7):
            pl["role"] = ""
    if forme == "document":
        if not pl.get("titre") or not _vient_du(pl["titre"], tout, 0.7):
            return "document qui n'est pas dans le texte"
        pl["lignes"] = [x for x in pl.get("lignes") or [] if _vient_du(x, ici, 0.6)]
        if pl.get("tampon") and not _vient_du(pl["tampon"], tout, 0.6):
            pl["tampon"] = ""
    if forme == "chronologie":
        pl["etapes"] = [e for e in pl.get("etapes") or [] if _vient_du(e["quoi"], ici, 0.6)]
        if len(pl["etapes"]) < 2:
            return "chronologie de moins de 2 étapes"
    if forme == "mot":
        pl["mots"] = [m for m in pl.get("mots") or [] if _vient_du(m, ici, 1.0) and _plat(m) not in CREUX_MOT
                      and _plat(m) not in LIAISONS and _plat(m) not in VIDES and len(_plat(m)) >= 3]
        # (20/12, Yellowstone : « PROJETTE », « DÉTECTE AUCUN » en très grand) jamais un verbe conjugué comme mot géant
        pl["mots"] = [m for m in pl["mots"] if not verbe_conjugue(m)]
        if len(pl["mots"]) == 2 and not _cote_a_cote(pl["mots"], ici):
            pl["mots"] = pl["mots"][:1]               # (17/12) deux mots pris à deux endroits = un seul (le 1er)
        if not pl["mots"]:
            return "mots absents de la phrase"
        if chiffre_a_montrer(ici):                    # (20/12, Yellowstone : « 1 000 km³ » en petit sous « PROJETTE »)
            return "mots alors que la phrase a un chiffre à montrer"
        if pl.get("sous") and not _vient_du(pl["sous"], ici, 0.7):
            pl["sous"] = ""
        if pl.get("sous"):                            # (18/12, Lune : « SI LA LUNE DISPARAISSAIT D ») : jamais un bout de mot
            from .plans_histoire import sans_mot_qui_pend
            pl["sous"] = sous_complet(sans_mot_qui_pend(pl["sous"]), ici)
    if forme == "flux" and not ((pl.get("depuis") or {}).get("nom") and (pl.get("vers") or {}).get("nom")):
        return "flux sans départ ni arrivée"
    if forme == "flux" and pl.get("tampon") and not _vient_du(pl["tampon"], tout, 0.6):
        pl["tampon"] = ""
    if forme in ("chiffres", "serveurs", "puce") and pl.get("infos"):
        pl["infos"] = infos_propres(pl["infos"], ici)
    if forme == "chiffres" and not [i for i in pl.get("infos") or [] if isinstance(i, dict) and i.get("valeur")]:
        return "chiffres sans chiffre"
    if forme == "liste" and len(pl.get("points") or []) < 2:
        return "liste de moins de 2 points"
    if forme == "bourse" and not re.search(r"\d", str(pl.get("variation") or "")):
        return "bourse sans variation"
    return None


def valider(brut, script, journal=print, prises=()):
    """Planches sûres, nettoyées, sans chevauchement, dans l'ordre du récit (`prises` : phrases déjà couvertes)."""
    out, prises = [], set(prises)
    for b in brut or []:
        if not isinstance(b, dict):
            continue
        forme = str(b.get("forme") or "")
        nums = sorted({int(k) for k in b.get("phrases") or [] if str(k).lstrip("-").isdigit()})
        if nums and nums != list(range(nums[0], nums[-1] + 1)):
            nums = [nums[0]]                            # des phrases qui ne se suivent pas : la 1re seulement
        # (06/12, Nvidia r9 : 7 planches pour 68 s, chacune figée 10 à 15 s) : UNE phrase par planche, deux seulement si
        # elles sont courtes (26 mots ensemble)
        if len(nums) > 2:
            nums = nums[:2]
        if len(nums) == 2 and sum(len(str(script["phrases"][k]["ecrit"]).split()) for k in nums if k < len(script["phrases"])) > 26:
            nums = nums[:1]
        if forme not in FORMES:
            journal(f"  🎞️ planche écartée (forme inconnue « {forme} »)")
            continue
        pl = _nettoyer(b, forme)
        pl["phrases"] = nums
        raison = raison_refus(pl, script)
        if not raison and nums and not forme_permise(forme, nums[0], script):
            raison = f"forme « {forme} » hors de la recette de la phrase {nums[0]}"
        if not raison and prises & set(nums):
            raison = "phrases déjà prises"
        if not raison:                                  # RÈGLE PRINCIPALE : la planche montre ce que dit CHACUNE de ses phrases
            vues = [k for k in nums if montre(pl, script["phrases"][k]["ecrit"])]
            if not vues:
                raison = "ne montre pas ce que dit sa phrase"
            elif vues != nums:
                pl["phrases"] = nums = vues[:1]
        if raison:
            journal(f"  🎞️ planche écartée ({raison})")
            continue
        pl["chapitre"] = _court(b.get("chapitre"), 20)
        out.append(pl)
        prises |= set(nums)
    return sorted(out, key=lambda p: p["phrases"][0])


# ---------------------------------------------------------------- planches sûres tirées des mots (sans IA)
DUREE = re.compile(r"\b(\d+(?:[.,]\d+)?)\s+(heures?|minutes?|jours?|semaines?|mois|ans|années?)\b", re.I)
DATE = re.compile(r"\b(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)?\s*(\d{1,2})(?:er)?\s+(janvier|février|mars|avril|mai|juin|juillet|"
                  r"août|septembre|octobre|novembre|décembre)\b", re.I)
NOM_ROLE = re.compile(r"\b([A-ZÀ-Ý][a-zà-ÿ-]+(?:\s+[A-ZÀ-Ý][a-zà-ÿ-]+)+)\s*,\s*([^,.;:«»]{4,70})\s*,")
# (Nvidia r4 du 05/12 : « Le président Donald Trump a… » donnait une planche « 🏛️ DONALD ») : le rôle AVANT le nom complet
ROLES = (r"pr[ée]sidente?|s[ée]nat(?:eur|rice)|ministre|PDG|patronne?|directeur|directrice|juge|procureure?|d[ée]put[ée]e?|"
         r"maire|gouverneure?|porte-parole|cheffe?|fondat(?:eur|rice)|secr[ée]taire|ambassadeur|ambassadrice|avocate?|"
         r"commissaire|candidate?|roi|reine|prince|princesse|pape|dirigeante?|enqu[êe]teur|enqu[êe]trice")
ROLE_NOM = re.compile(r"\b(?i:le|la|l'|du|de la|au|à la)\s*((?:" + ROLES + r")(?:\s+[a-zà-ÿ-]+){0,3}?"
                      r"(?:\s+(?:de|du|des|d')\s*[\wÀ-ÿ-]+){0,2})\s+"
                      r"([A-ZÀ-Ý][a-zà-ÿ-]+(?:\s+[A-ZÀ-Ý][a-zà-ÿ-]+)+)")
NOM_COMPLET = re.compile(r"\b([A-ZÀ-Ý][a-zà-ÿ-]+(?:\s+[A-ZÀ-Ý][a-zà-ÿ-]+)+)")
# mots qui prennent une majuscule en début de phrase ou de citation : jamais un nom à afficher seul
PAS_UN_NOM = set(("le la les l un une des du de au aux si et mais ou donc or ni car malgre selon dans pour par avec sans sous "
                  "sur chez entre vers depuis apres avant pendant quand lorsque alors ainsi aussi meme cette ce ces cet son sa "
                  "ses leur leurs il elle ils elles on nous vous tu je qui que quoi dont ou oui non tout tous toute toutes plus "
                  "moins tres bien deja encore puis enfin ensuite aujourd hier demain lundi mardi mercredi jeudi vendredi "
                  "samedi dimanche a un deux trois quatre cinq six sept huit neuf dix onze douze quinze vingt trente "
                  "quarante cinquante cent mille").split())


def _premier_mot(t):
    m = re.match(r"[\s«»\"'“”(—–-]*([\wÀ-ÿ'-]+)", t)
    return m.group(1) if m else ""


def personnes_de(t):
    """Noms complets (Prénom Nom) de la phrase, sans mot-outil devant (« Malgré Jensen Huang » → « Jensen Huang »)."""
    out = []
    for m in NOM_COMPLET.finditer(t):
        mots = m.group(1).split()
        while mots and _plat(mots[0]) in PAS_UN_NOM:
            mots = mots[1:]
        if len(mots) >= 2:
            out.append(" ".join(mots))
    return out


def nom_valable(w, t):
    """Un mot à majuscule peut être affiché comme NOM d'une planche : pas un mot-outil, pas le 1er mot de la phrase (majuscule
    de début), 3 lettres au moins, et jamais un prénom seul quand la phrase donne le nom complet (« Donald » → « Donald Trump »)."""
    if not w or len(w) < 3 or _plat(w) in PAS_UN_NOM or w == _premier_mot(t):
        return False
    return not any(w in nc.split() and nc != w for nc in personnes_de(t))


def vide(pl):
    """Planche qui ne montre rien de précis (pictogramme seul, sans nom ni chiffre) : jamais laissée seule à l'écran."""
    return pl.get("forme") == "objet" and not pl.get("nom") and not pl.get("infos") and not pl.get("titre")


def _picto(t):
    from .realisateur import PICTOS
    bas = t.lower()
    return next((e for cles, e in PICTOS if any(re.search(r"(?<![a-zà-ÿ])" + re.escape(c.strip()), bas) for c in cles)), "📰")


MONTANT = re.compile(r"\b(\d[\d\s]*(?:[.,]\d+)?)\s*(millions?|milliards?|mille)?\s*(?:de\s+|d')?\s*(dollars|euros|livres|yuans|francs|€|\$)", re.I)
TRAJET = re.compile(r"\b(contrebande|export\w*|import\w*|livr\w*|envoy\w*|exp[ée]di\w*|achemin\w*|d[ée]tourn\w*|transf[ée]r\w*|"
                    r"introdui\w*|vend\w*|fuit\w*|r[ée]fugi\w*|transport\w*)\b", re.I)
VERS_PAYS = re.compile(r"\b(?:en|vers|au|aux|à destination de|à|depuis|de|du|via|par)\s+(?:la |le |les |l')?(" + PAYS_RE + r")\b", re.I)
LIEN = re.compile(r"\b(relations?|liens?|li[ée]e?s?|proches?|associ[ée]e?s?|partenaires?|partenariat|alli[ée]e?s?|complices?)\b", re.I)
AUDITION = re.compile(r"\b(audition|auditionn\w*|t[ée]moign\w*|interrog\w*|commissions?|s[ée]nat|congr[èe]s|parlement|"
                      r"chambre des|comit[ée])", re.I)
ORGANE = re.compile(r"((?:des |les |la |le |du |une? )?(?:commissions?|comit[ée]|S[ée]nat|Congr[èe]s|Parlement|Chambre des [a-zé]+|"
                    r"Assembl[ée]e nationale)(?:\s+(?:de la|du|des|de l')\s*[\wÀ-ÿ'-]+(?:\s+des\s+[\wÀ-ÿ-]+)?)?)")
PAROLE = re.compile(r"\b(a dit|a d[ée]clar[ée]|d[ée]clare|affirme|a affirm[ée]|accuse|a accus[ée]|estime|pr[ée]vient|a pr[ée]venu|"
                    r"a r[ée]pondu|r[ée]pond|assure|a assur[ée]|d[ée]nonce|a d[ée]nonc[ée]|a lanc[ée]|lance|demande|a demand[ée]|"
                    r"a donn[ée] des r[ée]ponses|a reconnu|reconna[iî]t|admet|a admis|avoue|a avou[ée]|juge|a jug[ée]|"
                    r"qualifie|a qualifi[ée]|insiste|a insist[ée]|promet|a promis|r[ée]clame|a r[ée]clam[ée]|s'inqui[èe]te)\b", re.I)
ELUS = re.compile(r"s[ée]nat|d[ée]put|[ée]lu|repr[ée]sentant|parlementaire|commission|comit[ée]|congr", re.I)
DOC_JUSTICE = re.compile(r"\b(assign\w*|plaintes?|mandats?|projets? de loi|d[ée]crets?|inculp\w*|poursuites?|sanctions?)\b", re.I)
DOCUMENT = re.compile(r"\b(rapports?|dossiers?|lois?|d[ée]crets?|lettres?|courriers?|contrats?|accords?|dispositifs?|propositions?|"
                      r"r[èe]glements?|enqu[êe]tes?|plans?|traités?|m[ée]mos?|documents?|textes?)\b", re.I)
VERBES_FIN = re.compile(r"(?:é|ée|és|ées|ait|aient|ent|er|ir|ment)$")


def _morceau(t, debut, n=5):
    """Les n premiers mots de t à partir de `debut`, coupés à la ponctuation, sans petit mot qui pend à la fin."""
    reste = re.split(r"[,.;:!?«»()]", t[debut:], maxsplit=1)[0]
    mots = reste.split()[:n]
    while mots and _plat(mots[-1]).strip("'’") in PAS_UN_NOM | {"d", "l", "qu", "que", "auprès", "aupres"}:
        mots.pop()
    return " ".join(mots).strip()


def _tete_propre(x):
    """« Nvidia en novembre 2023 » → « Nvidia » : un nom propre suivi d'autre chose garde seulement ses mots à majuscule."""
    x = x.strip()
    if x[:1].isupper():
        tete = []
        for w in x.split():
            if w[:1].isupper() or (tete and _plat(w) in ("de", "du", "des", "la")):
                tete.append(w)
            else:
                break
        while tete and not tete[-1][:1].isupper():
            tete.pop()
        return " ".join(tete) or x
    return x


def mots_forts(t, n=2):
    """1 à n mots forts d'une phrase (noms, mots longs qui ne sont ni des verbes conjugués ni des adverbes)."""
    noms = personnes_de(t)
    if noms:
        return [noms[0].split()[-1]][:n] + [w for w in mots_forts_communs(t) if w.lower() not in noms[0].lower()][:n - 1]
    return mots_forts_communs(t)[:n]


# (17/12, Lune et Yellowstone : « SECONDE OCÉANIQUES », « MINUTES STATIONS », « ENVIRON MÈTRE », « MILLÉNAIRES TERRE »,
# « RACCOURCIT SECONDES » : des mots de temps, de mesure ou des verbes collés au hasard) : jamais ces mots en très grand
CREUX_MOT = set(("aucun aucune seconde secondes minute minutes heure heures jour jours journee semaine semaines mois annee annees "
                 "decennie decennies siecle siecles millenaire millenaires million millions milliard milliards environ "
                 "presque legerement probablement progressivement partiellement constamment rapidement lentement "
                 "instantanement soudain soudainement finalement scientifiques modeles experiences chercheurs "
                 "specialistes metre metres kilometre kilometres degre degres premier premiere suivants suivantes "
                 "debut longtemps bientot ensuite plutot vraiment totalement completement entierement").split())
VERBE_MOT = re.compile(r"(?:ent|ait|aient|ira|iront|isse|issent|ifie|ifient|it|ont|ant|er|ir|ment)$")


def _mot_fort(w):
    p = _plat(w)
    return len(p) >= 5 and p not in VIDES and p not in CREUX_MOT and "'" not in w and "’" not in w \
        and not (not w[:1].isupper() and VERBE_MOT.search(p))


def _cote_a_cote(mots, texte):
    ws = [_plat(w) for w in re.findall(r"[A-Za-zÀ-ÿ’'-]+", texte or "")]
    a, b = _plat(mots[0]), _plat(mots[1])
    return any(x == a and y == b for x, y in zip(ws, ws[1:]))


def expression_forte(t):
    """Les 2 mots forts qui se SUIVENT dans la phrase (« marées océaniques », « chambre magmatique », « stations côtières ») ;
    sinon le mot fort le plus long. Jamais deux mots pris à deux endroits de la phrase."""
    ws = re.findall(r"[A-Za-zÀ-ÿ’'-]+", t or "")
    colles = re.findall(r"[A-Za-zÀ-ÿ’'-]+|[,;:.!?«»]", t or "")       # (22/12) jamais par-dessus une virgule : « STABILISATEUR NOTRE »
    for a, b in zip(colles, colles[1:]):
        if _mot_fort(a) and _mot_fort(b) and not a[:1].isupper() and not b[:1].isupper():
            return [a, b]
    seuls = [w for w in ws if _mot_fort(w)]
    return [max(seuls, key=len)] if seuls else []


def mots_forts_communs(t):
    ws = [w for w in re.findall(r"[A-Za-zÀ-ÿ'-]{5,}", t) if _plat(w) not in VIDES and not VERBES_FIN.search(w.lower())
          and "'" not in w and _plat(w) not in CREUX_MOT]
    vus, out = set(), []
    for w in sorted(ws, key=lambda w: -len(w)):
        if _plat(w)[:5] not in vus:
            vus.add(_plat(w)[:5]); out.append(w)
    return sorted(out, key=lambda w: t.find(w))


def _role_de(nom, t, gens, roles_dits):
    """Rôle d'une personne : dit dans la phrase (« Tim Teter, directeur juridique, »), dit ailleurs, sinon le dossier."""
    m = re.search(re.escape(nom) + r"\s*,\s*([^,.;:«»]{4,50})\s*,", t)
    if m:
        return m.group(1).strip()
    m = re.search(r"\b(?:le |la |l')?((?:" + ROLES + r")(?:\s+[a-zà-ÿ-]+){0,2})\s+" + re.escape(nom), t, re.I)
    if m:
        return m.group(1).strip()
    if nom in roles_dits:
        return roles_dits[nom]
    return next((g.get("qui", "") for g in gens if _plat(g["nom"]) == _plat(nom)), "")


EMOJI_ROLES = [(r"s[ée]nat|d[ée]put|[ée]lu|parlement|repr[ée]sentant|congr", "🏛️"), (r"pr[ée]sident|gouvern|ministre|roi|reine", "🏛️"),
               (r"juge|procureur|avocat|tribunal|justice|juridique", "⚖️"), (r"PDG|patron|directeur|directrice|fondat|chef d'entreprise|dirigeant", "💼"),
               (r"porte-parole|journalist", "🎤"), (r"m[ée]decin|chercheu|scientifi|professeur", "🔬"), (r"polic|enqu[êe]t|espion|agent", "🕵️"),
               (r"sportif|joueu|athl[èe]te|entra[iî]neu", "🏅"), (r"chanteu|acteu|actrice|artiste|musicien", "🎬")]


def emoji_role(role):
    return next((e for motif, e in EMOJI_ROLES if re.search(motif, str(role or ""), re.I)), "")


def secours(script):
    """Une planche sûre pour CHAQUE phrase (sauf la question), qui MONTRE ce que la phrase dit (06/12, l'auteur : « tout ce
    qui est dit doit être fait en motion design ») : somme d'argent, trajet vers un pays, réseau de liens, audition, document,
    puce / bourse / serveurs, durée, date, personne et ce qu'elle fait ; sinon ses mots forts en très grand."""
    ph = [p["ecrit"] for p in script["phrases"]]
    n = len(ph)
    decale = dict(script, phrases=[dict(ecrit="")] + list(script["phrases"]))   # (motion.secours saute la 1re phrase)
    mo = {m["phrase"] - 1: m for m in MO.secours(decale)}
    d = script.get("_dossier") or {}
    gens = [p for p in (d.get("personnes") or []) if isinstance(p, dict) and p.get("nom")] if isinstance(d, dict) else []
    from .coherence import UNITES_BILAN, en_chiffres, stat_generale
    familles, roles_dits = {}, {}
    for q in ph:
        for nc in personnes_de(q):
            familles.setdefault(nc.split()[-1], nc)
            m = re.search(re.escape(nc) + r"\s*,\s*([^,.;:«»]{4,50})\s*,", q)
            if m:
                roles_dits.setdefault(nc, m.group(1).strip())
            m = ROLE_NOM.search(q)
            if m and m.group(2) == nc:
                roles_dits.setdefault(nc, m.group(1).strip())
    for g in gens:
        if len(str(g["nom"]).split()) >= 2:
            familles.setdefault(str(g["nom"]).split()[-1], g["nom"])
    # le sujet de la vidéo : le nom propre le plus cité AU MILIEU des phrases (une majuscule de début ne compte pas)
    compte = {}
    for q in ph[:-1] + [str(script.get("titre") or "")]:
        for w in MO._propres(q):
            if q.find(w) > 0 and len(w) > 2 and _plat(w) not in PAS_UN_NOM:
                compte[w] = compte.get(w, 0) + 1
    nom_sujet = max(compte, key=compte.get) if compte else ""
    propres_du_texte = set(compte)
    temoin_principal = [""]
    audition_du_sujet = any(AUDITION.search(q) for q in ph[:-1])

    def nom_complet(w):
        return familles.get(w, w)

    def sujet_de(t, avant):
        """Qui fait l'action de la phrase : le nom en tête, « Il / Elle » = la personne d'avant."""
        if re.match(r"\s*(?:Il|Elle)\b", t):
            return avant or nom_sujet
        complets = personnes_de(t)
        if complets and t.find(complets[0]) < 45:
            return complets[0]
        m = re.match(r"\s*(?:Le |La |L')?([A-ZÀ-Ý][\wÀ-ÿ-]+)\b", t)
        if m and m.group(1) in familles:
            return familles[m.group(1)]
        if m and m.start(1) == 0 and len(m.group(1)) >= 4 and _plat(m.group(1)) not in PAS_UN_NOM | VIDES \
                and not VERBES_FIN.search(m.group(1).lower()) and (m.group(1) in propres_du_texte or len(personnes_de(t)) == 0):
            return m.group(1)                               # « Nvidia devait… », « Megaspeed est devenu… »
        return complets[0] if complets else ""

    out, avant = [], ""
    for k in range(n - 1):
        t = ph[k]
        te = en_chiffres(t)
        bilan = None if stat_generale(t) else re.search(rf"\b(\d{{1,6}})\s+({UNITES_BILAN})\b", te)
        argent, traj, lien = MONTANT.search(t), TRAJET.search(t), LIEN.search(t)
        pays = [m.group(1) for m in VERS_PAYS.finditer(t)]
        du, date = DUREE.search(t), DATE.search(t)
        qui_ = sujet_de(t, avant)
        role_ = _role_de(qui_, t, gens, roles_dits) if qui_ else ""
        action = ""
        if qui_:
            m = re.search(re.escape(qui_.split()[-1]) + r"(?:\s*,[^,]{3,50},)?\s+((?:a |ont |est |sont |avait |n'a |ne )?[a-zà-ÿ'-]+)", t)
            if m:
                action = _morceau(t, m.start(1), 4)
        pl = None
        if bilan:
            pl = dict(forme="chiffres", titre="LE BILAN", infos=[dict(valeur=bilan.group(0), texte="")])
        elif argent:
            somme = re.sub(r"\s+", " ", argent.group(0)).strip()
            texte_ = _morceau(t, argent.end(), 3)
            pl = dict(forme="argent", valeur=somme, texte=texte_ if re.match(r"\s*(?:en|d'|de|pour|dans)\b", texte_) else "",
                      nom=qui_, role=role_, points=[action] if action and _plat(action) not in _plat(somme) and not re.search(r"\d", action) else [])
        elif DOC_JUSTICE.search(t) and not (qui_ and not ORGANE.search(t) and re.search(r"accus|d[ée]non[cç]|reproch", t, re.I)):
            m = DOC_JUSTICE.search(t)
            titre = _morceau(t, m.start(), 3)
            apres = re.sub(r"^\s*(?:\w+\s+)?en justice\s+|^\s*(?:\w+\s+)?contre\s+", "", t[m.end():])
            cible = re.match(r"\s*((?:le |la |les |l'|l’)[^,.;]{3,60}?)(?=\s+(?:pour|afin|sur|car|après|avant)\b|[,.;]|$)", apres)
            org = ORGANE.search(t)
            pl = dict(forme="document", titre=titre, nom=(org.group(1).strip() if org else qui_), emoji="⚖️",
                      vers=cible.group(1).strip() if cible else "",
                      lignes=[x for x in [_morceau(t, t.find(" sur ", m.end()) + 5, 7) if " sur " in t[m.end():] else ""] if x],
                      tampon=next((w.upper() for w in ("menacé", "menace", "urgent", "ouverte", "déposée") if w in t.lower()), ""))
        elif traj and pays:
            vers = pays[-1]
            depuis = next((x for x in pays[:-1]), "") or next((w for w in MO._propres(t) if nom_valable(w, t) and w != vers), nom_sujet)
            quoi = re.search(r"\b(puces?|armes?|drogues?|argent|données|pétrole|gaz|marchandises|technologies?|composants?|"
                             r"semi-conducteurs?|processeurs?|voitures?|migrants?|fonds|capitaux)\b(?:\s+[A-Z][\w-]+)?", t, re.I)
            fort = re.search(r"\b(contrebande|d[ée]tournements?|fraude|trafic|clandestin\w*|ill[ée]gal\w*)\b", t, re.I)
            tete = re.split(r"\s+(?:que|qu'|qu’)\b", t, maxsplit=1)[0]
            pl = dict(forme="trajet", depuis=dict(nom=depuis), vers=dict(nom=vers), quoi=quoi.group(0) if quoi else traj.group(0),
                      emoji_quoi="", tampon=fort.group(1).upper() if fort else "",
                      titre=tete if qui_ and t.find(qui_.split()[-1]) < 5 and len(tete.split()) <= 4 else "")
        elif lien:
            centre = qui_ or avant or nom_sujet
            if centre and centre not in familles.values() and centre in familles:
                centre = familles[centre]
            noeuds = [dict(nom=centre, role=_role_de(centre, t, gens, roles_dits) if centre else "")] if centre else []
            liens = []
            for m in re.finditer(r"\b(relations?|liens?|li[ée]e?s?|proches?|associ[ée]e?s?|partenaires?|partenariat|alli[ée]e?s?)\b"
                                 r"(?:\s+[a-zà-ÿ]+){0,2}?\s+(?:avec|à|de|d'|du)\s+((?:une? |la |le |les |l')?[^,.;]{3,45})", t, re.I):
                cible = m.group(2).strip()
                pn = personnes_de(cible)
                nom_c = pn[0] if pn and cible.startswith(pn[0]) else _tete_propre(re.sub(r"^(?:une?|la|le|les|l')\s*", "", cible))
                nom_c = " ".join(nom_c.split()[:5])
                if not nom_c or any(_plat(nom_c) == _plat(x["nom"]) for x in noeuds):
                    continue
                noeuds.append(dict(nom=nom_c[:1].upper() + nom_c[1:], role=""))
                liens.append(dict(de=len(noeuds) - 2 if len(noeuds) >= 2 else 0, a=len(noeuds) - 1, texte=m.group(1).lower(),
                                  suspect=bool(re.search(r"soup[çc]on|suspect|pr[ée]sum|accus|espion", t[max(0, m.start() - 25):m.end()], re.I))))
            date_ = re.search(r"\b(?:en |depuis )?((?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)\s+\d{4})", t)
            if len(noeuds) >= 2 and liens:
                pl = dict(forme="reseau", noeuds=noeuds, liens=liens, titre=date_.group(1).upper() if date_ else "")
        if pl is None and AUDITION.search(t) and (du or re.search(r"audition|t[ée]moign|interrog", t, re.I)) \
                and not re.search(r"\d\s*%", t):                       # « après l'audition, l'action gagne 2,7 % » = bourse
            org = ORGANE.search(t)
            temoin_principal[0] = temoin_principal[0] or qui_ or avant
            pl = dict(forme="audition", temoin=dict(nom=qui_ or avant, role=role_ or _role_de(qui_ or avant, t, gens, roles_dits)),
                      face=dict(nom=org.group(1).strip() if org else "", role=""), parle="temoin",
                      valeur=du.group(0) if du else "", mention="À huis clos" if "huis clos" in t.lower() else "",
                      date=(f"{date.group(1) or ''} {date.group(2)} {date.group(3)}".strip() if date else ""))
        if pl is None and audition_du_sujet and qui_ and PAROLE.search(t):
            cit = re.search(r"«\s*([^»]{4,})»", t)
            # un élu interroge ; celui qui a un rôle dans l'entreprise (directeur juridique…) est du côté du témoin ;
            # sans rôle dit, dans une audition, celui qui parle et n'est pas le témoin est un élu
            elu = bool(ELUS.search(role_ + " " + t[:max(0, t.find(qui_))])) or (not role_ and _plat(qui_) != _plat(temoin_principal[0]))
            dit = PAROLE.search(t)
            propos = "" if cit else _morceau(t, dit.end(), 9).lstrip(": ").removeprefix("que ").removeprefix("qu'")
            pl = dict(forme="audition", temoin=dict(nom="" if elu else qui_, role="" if elu else role_),
                      face=dict(nom=(qui_ if elu else ""), role=role_ if elu else ""), parle="face" if elu else "temoin",
                      orateur=qui_, role_orateur=role_, citation=cit.group(1).strip() if cit else "", propos=propos)
            if elu:
                pl["temoin"] = dict(nom=temoin_principal[0] if temoin_principal[0] != qui_ else "", role="")
        if pl is None and DOCUMENT.search(t):
            m = DOCUMENT.search(t)
            titre = _morceau(t, m.start(), 3)
            m2 = re.search(r"\b(?:auprès des?|auprès de la|à la|au|aux)\s+([^,.;]{4,45})", t[m.end():])
            jour = re.search(r"\b(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\b", t, re.I)
            pl = dict(forme="document", titre=titre, nom=qui_ or nom_sujet, vers=m2.group(1).strip() if m2 else "", emoji="📄",
                      lignes=[_morceau(t, t.find(" entre ") + 1, 7)] if " entre " in t else [],
                      tampon=jour.group(1).upper() if jour else "")
        if pl is None and k in mo:
            pl = {x: y for x, y in mo[k].items() if x != "phrase"}
            if pl.get("nom") and not re.search(r"\b" + re.escape(_plat(pl["nom"])) + r"\b", _plat(t)):
                sujet = [w for w in MO._propres(str(script.get("titre") or "")) if re.search(r"\b" + re.escape(_plat(w)) + r"\b", _plat(t))]
                pl["nom"] = (sujet or [""])[0]          # (« Scandale », mot du titre, pris pour le nom de la puce)
        if pl is None and chiffre_a_montrer(t):         # (20/12, Yellowstone : « 1 000 km³ », « 10 °C » sous des mots seuls)
            pl = planche_chiffre(t)
        if pl is None and du:
            pl = dict(forme="duree", nom=qui_, role=role_, valeur=du.group(0), texte="")
        if pl is None and qui_ and (action or role_):
            pl = dict(forme="personne", nom=qui_, role=role_, camp="neutre", points=[action] if action else [],
                      emoji=emoji_role(role_))
            cit = re.search(r"«\s*([^»]{4,60})»", t)
            if cit:
                pl["citation"] = cit.group(1).strip()
        if pl is None and date:
            pl = dict(forme="lieu", emoji=_picto(t) if _picto(t) != "📰" else "🗓️", titre="",
                      cartes=[dict(grand=f"{date.group(2)} {date.group(3)[:4].rstrip('.')}.".upper(), petit=(date.group(1) or "").lower())])
        if pl is None:
            pl = planche_mot(t)
        pl = _nettoyer(pl, pl["forme"])
        pl["phrases"] = [k]
        if raison_refus(pl, script) and pl["forme"] == "personne":
            pl = _nettoyer(dict(pl, role=""), "personne")              # rôle douteux : le nom seul
            pl["phrases"] = [k]
        if raison_refus(pl, script) or not montre(pl, t) or (out and identique(out[-1], pl)):
            pl = _nettoyer(planche_mot(t), "mot")      # rien de sûr qui montre la phrase : ses mots forts, en grand
            pl["phrases"] = [k]
        if pl.get("nom") and pl["forme"] in MO.FORMES and " " not in pl["nom"] and not nom_valable(pl["nom"], t):
            pl["nom"] = ""                              # (« Si », « Donald » seuls : jamais affichés)
        if pl["forme"] == "personne" and not pl.get("emoji"):
            pl["emoji"] = emoji_role(pl.get("role"))
        out.append(pl)
        avant = (qui_ if qui_ and len(qui_.split()) >= 2 else avant) or avant
    return out


VERBE_FIN = re.compile(r"(?:rait|raient|ait|aient|ent|era|eront|erait|ir|er)$", re.I)
NOMS_EN_ER = {"hiver", "cancer", "mer", "fer", "hier", "laser", "millier", "milliers", "quartier", "quartiers", "kilomètre",
              "dollars", "habitants"}


def sous_complet(sous, phrase, max_mots=11, max_signes=74):
    """(20/12, Yellowstone : « sous la caldeira ferait monter », « majeure remonte à 640 000 » — le texte sous les mots
    s'arrêtait au milieu d'une idée) : le petit texte va jusqu'à la fin de son idée (virgule ou fin de phrase) ; trop long
    pour cela = pas de petit texte du tout, jamais un bout de phrase."""
    sous, phrase = str(sous or "").strip(), str(phrase or "")
    if not sous:
        return ""
    i = phrase.lower().find(sous.lower())
    if i < 0:
        return sous
    reste = phrase[i + len(sous):]
    if not reste.strip(" .!?…»\"'") or re.match(r"\s*[,;:]", reste):
        return sous
    suite = re.match(r"[^,;:.!?]*", reste).group(0)
    tout_ = (sous + suite).strip()
    return tout_ if len(tout_.split()) <= max_mots and len(tout_) <= max_signes else ""


def infos_propres(infos, phrase):
    """(20/12, Yellowstone : « 8 expulserait », « 2 000 » et « 1 » tout seuls sous « LES CHIFFRES ») : un chiffre affiché
    a toujours ce qu'il compte (« 2 000 km ») ; un verbe collé au nombre est retiré ; un nombre nu dont la phrase ne dit
    pas ce qu'il compte n'est pas affiché."""
    out = []
    for x in infos or []:
        if not isinstance(x, dict) or not str(x.get("valeur") or "").strip():
            continue
        v = str(x["valeur"]).strip()
        m = re.match(r"^([+−-]?\d[\d\s  .,]*)\s*(.*)$", v)
        if m:
            nombre, mot = m.group(1).strip(), m.group(2).strip()
            if mot and " " not in mot and VERBE_FIN.search(mot) and mot.lower() not in NOMS_EN_ER and not mot.endswith("ent%"):
                mot = ""                               # « 8 expulserait » → « 8 »
            if not mot and not str(x.get("texte") or "").strip():
                apres = re.search(re.escape(nombre).replace("\\ ", "[\\s  ]") + r"\s+((?:de\s+|d'|d’)?[a-zà-ÿœ]{3,}(?:\s+[a-zà-ÿœ]{3,})?)",
                                  str(phrase), re.I)
                unite = apres.group(1) if apres else ""
                if unite and VERBE_FIN.search(unite.split()[0]) and unite.split()[0].lower() not in NOMS_EN_ER:
                    unite = ""
                if not unite or len(re.sub(r"\D", "", nombre)) < 1 or nombre in ("1", "0"):
                    continue                           # nombre nu : rien à montrer
                mot = unite.split()[0] if not unite.startswith(("de ", "d'", "d’")) else unite
            x = dict(x, valeur=(nombre + (" " + mot if mot else "")).strip())
        out.append(x)
    return out


NOMBRE_UNITE = re.compile(r"(?<![\d,])-?(?:\d{1,3}(?:[\s\u202f\u00a0]\d{3})+|\d+)(?:[.,]\d+)?\s*(?:%|°\s?C|°|km[²³]?|m[²³]?\b|kg|t\b|"
                          r"millions?|milliards?)?", re.I)


def planche_chiffre(t):
    """(20/12) le chiffre de la phrase en grand compteur, avec ce qu'il compte (« 1 000 km³ » + « de cendres et de roches ») ;
    None si rien de sûr."""
    from .coherence import en_chiffres
    te = en_chiffres(t)
    for m in NOMBRE_UNITE.finditer(te):
        v = m.group(0).strip()
        if not re.search(r"\d", v) or (re.fullmatch(r"(?:1[0-9]|20)\d{2}", v) and not m.group(0).strip().endswith(("%", "C"))):
            continue                                    # jamais une année
        suite = _morceau(te, m.end(), 4)
        info = infos_propres([dict(valeur=v, texte=suite)], te)
        if info:
            if re.search(r"\b(?:chut\w*|baiss\w*|diminu\w*|perd\w*|recul\w*|plong\w*)\s+(?:\w+\s+)?(?:de\s+)?$", te[:m.start()], re.I) \
                    and not info[0]["valeur"].startswith("-"):
                info[0]["valeur"] = "-" + info[0]["valeur"]          # « chuter de 10 °C » → −10 °C
            info[0]["valeur"] = re.sub(r"(?<![\d,.])(\d)(?=(?:\d{3})+(?!\d))", r"\1 ", info[0]["valeur"])   # 1000 → 1 000
            titre = " ".join(w for w in (expression_forte(te) or []) if not verbe_conjugue(w)).upper()
            if titre and all(_plat(w) in _plat(info[0].get("texte") or "") for w in titre.split()):
                titre = ""                                          # (« PERSONNES » au-dessus de « 3 millions de personnes »)
            return dict(forme="chiffres", titre=titre[:26], infos=info[:1])
    return None


def planche_mot(t):
    """Planche sûre : les mots forts de la phrase en très grand, un par un, et un bout de la phrase dessous."""
    noms = personnes_de(t)
    mots = ([noms[0].split()[-1]] if noms else []) or expression_forte(t) \
        or [w for w in mots_forts(t, 2) if _mot_fort(w) and not verbe_conjugue(w)][:1] or [t.split()[0] if t.split() else "…"]
    sous = ""
    if mots:
        i = t.find(mots[-1])
        sous = _morceau(t, i + len(mots[-1]), 5) if i >= 0 else ""
    e = _picto(t)
    return dict(forme="mot", mots=mots, emoji="" if e == "📰" else e, sous=sous)


def identique(a, b):
    """Deux planches qui montrent EXACTEMENT la même chose (même forme, même nom, rien d'autre)."""
    cles = ("forme", "scene", "etat", "nom", "titre", "citation", "emoji", "valeur", "temoin", "face", "orateur", "propos", "noeuds", "depuis",
            "vers", "mots", "variation")                  # (deux auditions de 11 h puis 3 h ne sont pas « identiques »)
    return all(a.get(c) == b.get(c) for c in cles) and str(a.get("infos") or "") == str(b.get("infos") or "") \
        and str(a.get("gens") or "") == str(b.get("gens") or "") and not a.get("infos")


def fusionner_identiques(planches):
    """(11/12) Deux planches VRAIMENT identiques qui se suivent deviennent une seule planche qui couvre leurs phrases (avant :
    la réparation en refaisait une, parfois identique à son tour : vidéos refaites 3 fois pour « planches identiques »)."""
    out = []
    for pl in planches:
        if out and identique(out[-1], pl) and pl.get("phrases") and out[-1].get("phrases"):
            out[-1] = dict(out[-1], phrases=sorted(set(out[-1]["phrases"]) | set(pl["phrases"])))
        else:
            out.append(pl)
    return out


def revalider(anim, script, journal=print):
    """(19/12, Yellowstone « refaite en corrigeant » : les planches de la 1re version — « Cinq » en personne, « ACTUELLEMENT ✗
    Éruption prévue », « RASSURE-TOI. » — étaient gardées telles quelles, jamais recontrôlées) : avant chaque rendu, toute
    planche est rejugée avec les règles du jour ; une planche refusée est remplacée par la planche sûre de sa phrase."""
    import copy as _copy
    for sc in anim.get("scenes") or []:
        if sc.get("type") != "explication" or not sc.get("planches"):
            continue
        gardees = []
        for pl in sc["planches"]:
            essai = _copy.deepcopy(pl)
            r = raison_refus(essai, script) if essai.get("phrases") else None
            if r:
                journal(f"  🎞️ planche revue : {essai.get('forme')} {essai.get('phrases')} écartée ({r})")
                continue
            for c in ("conclusion", "nom", "points", "citation", "role", "tampon", "quoi"):
                if c in pl and essai.get(c) != pl.get(c):
                    pl[c] = essai.get(c)
            if pl.get("forme") == "mot" and not pl.get("emoji"):      # mots seuls : le pictogramme de la phrase s'il existe
                e = _picto(" ".join(script["phrases"][k]["ecrit"] for k in pl.get("phrases") or [] if k < len(script["phrases"])))
                pl["emoji"] = "" if e == "📰" else e
            if re.match(r"(?i)\s*(?:au |à la |a la )?(?:bout|fin|d[ée]but|dans|apr[èe]s)\b", str(pl.get("titre") or "")):
                pl["titre"] = ""                         # (« BOUT D'UN MOIS ») un repère de temps coupé n'est pas un titre
            gardees.append(pl)
        if len(gardees) != len(sc["planches"]):
            sc["planches"] = numeroter(appliquer_recette(couvrir(gardees, script), script))
    return anim


def couvrir(planches, script):
    """Chaque phrase (sauf la question) a sa planche : les trous sont remplis par les planches sûres."""
    n = len(script["phrases"])
    par = {}
    for pl in planches:
        for k in pl["phrases"]:
            par.setdefault(k, []).append(pl)          # (une phrase peut avoir 2 planches : écran figé relancé)
    sures = {pl["phrases"][0]: pl for pl in secours(script)}
    out, vues = [], set()
    for k in range(n - 1):
        les = [pl for pl in par.get(k, []) if montre(pl, script["phrases"][k]["ecrit"])]
        if not les:                                    # RÈGLE PRINCIPALE : tout ce qui est dit est montré
            les = [sures[k]]
        for pl in les:
            if id(pl) not in vues:
                vues.add(id(pl))
                out.append(pl)
    from . import schemas as SC
    return SC.dessiner(sans_vide(out), script)          # (22/12) « Et si » : le phénomène dessiné au lieu des mots


def sans_vide(planches):
    """(Nvidia r4 du 05/12 : 4 planches « 📰 » presque vides) : une planche vide d'une seule phrase rejoint la planche
    d'avant (3 phrases au plus), sinon celle d'après ; seule, elle reste (jamais une phrase sans image)."""
    out = [dict(p) for p in planches]
    i = 0
    while i < len(out):
        p = out[i]
        if vide(p) and len(p["phrases"]) == 1:
            k = p["phrases"][0]
            av = out[i - 1] if i else None
            ap = out[i + 1] if i + 1 < len(out) else None
            if av is not None and not vide(av) and av["phrases"][-1] == k - 1 and len(av["phrases"]) < 3:
                av["phrases"] = av["phrases"] + [k]
                out.pop(i)
                continue
            if ap is not None and not vide(ap) and ap["phrases"][0] == k + 1 and len(ap["phrases"]) < 3:
                ap["phrases"] = [k] + ap["phrases"]
                out.pop(i)
                continue
        i += 1
    return out


def refaire_planches(script, ks, journal=print, remplacements=None):
    """(Nvidia r4 du 05/12 : la réparation a réécrit la phrase sur Trump, mais la planche « 🏛️ DONALD » est restée à l'écran
    sous la nouvelle phrase) : les planches des phrases `ks` (texte changé, image fautive) sont REFAITES d'après le texte
    d'aujourd'hui ; les autres phrases de la même planche la gardent. Vrai si quelque chose a changé."""
    anim = script.get("animation")
    if not isinstance(anim, dict) or anim.get("style") != "explication":
        return False
    sc = next((x for x in anim.get("scenes") or [] if x.get("type") == "explication"), None)
    n = len(script["phrases"])
    ks = {int(k) for k in ks if k is not None and 0 <= int(k) < n - 1}
    if sc is None or not ks:
        return False
    sures = {pl["phrases"][0]: pl for pl in secours(script)}
    sures.update({int(k): v for k, v in (remplacements or {}).items()})       # (13/12) planches voulues par l'auteur
    sans_num = lambda c: re.sub(r"^\d+\s*·\s*", "", str(c or ""))
    gardees = []
    for pl in sc.get("planches") or []:
        reste = [k for k in pl.get("phrases") or [] if isinstance(k, int) and k not in ks and k < n - 1]
        if reste:
            gardees.append(dict(pl, phrases=reste, chapitre=sans_num(pl.get("chapitre"))))
    for k in sorted(ks):
        voisin = next((p for p in gardees if p["phrases"] and abs(p["phrases"][0] - k) <= 1), None)
        gardees.append(dict(sures[k], chapitre=(voisin or {}).get("chapitre", "")))
        journal(f"  🎞️ planche de la phrase {k + 1} refaite ({sures[k]['forme']}"
                + (", demandée par l'auteur)" if k in (remplacements or {}) else ", d'après le nouveau texte)"))
    gardees.sort(key=lambda p: p["phrases"][0])
    sc["planches"] = numeroter(appliquer_recette(fusionner_identiques(bilan_affiche(couvrir(gardees, script), script, journal)), script))
    sc["phrases"] = list(range(n - 1))
    for x in anim["scenes"]:
        if x.get("type") == "question":
            x["phrases"] = [n - 1]
    return True


NOMS_FORMES = {"personne": "Personne qui parle", "duree": "Horloge (durée)", "lieu": "Lieu (pictogramme et cartes)",
               "contraste": "Avant ✗ / après ✓", "duel": "Duel (face à face)", "trajet": "Trajet (A → B)",
               "reseau": "Réseau (qui est lié à qui)", "audition": "Audition (tribune)", "argent": "Argent (compteur)",
               "document": "Document qui s'écrit", "chronologie": "Frise du temps", "mot": "Mots forts en très grand",
               "puce": "Puce électronique", "serveurs": "Serveurs", "objet": "Objet géant (pictogramme 3D)",
               "flux": "Flux (ce qui circule)", "bourse": "Bourse (hausse / baisse)", "chiffres": "Chiffres clés",
               "liste": "Liste", "schema": "Phénomène dessiné"}


def refaire_selon_auteur(script, choix, journal=print):
    """(13/12) STORY-BOARD « ET SI… ? » VALIDÉ PAR L'AUTEUR : `choix` = {phrase: (forme voulue ou "", remarque)}. Une grande
    IA refait SEULEMENT ces planches (même consigne, mêmes contrôles `valider` : rien d'inventé) ; une planche refusée ou
    d'une autre forme que celle demandée = planche sûre de `secours`. Vrai si quelque chose a changé."""
    n = len(script["phrases"])
    choix = {int(k): v for k, v in (choix or {}).items() if str(k).isdigit() and 0 <= int(k) < n - 1}
    if not choix:
        return False
    texte = "\n".join(f"{i}. {p['ecrit']}" for i, p in enumerate(script["phrases"]))
    lignes = "\n".join(f"- phrase {k} : " + (f"forme « {f} » ; " if f else "") + (f"remarque de l'auteur : {r}" if r else "")
                       for k, (f, r) in sorted(choix.items()))
    demande = (f"SUJET : {script.get('titre', '')}\n\nTEXTE DIT :\n{texte}\n\n{texte_recette(script)}\n\n"
               f"L'AUTEUR A REGARDÉ LE STORY-BOARD ET DEMANDE DE REFAIRE CES PLANCHES (une planche par phrase demandée, rien "
               f"d'autre ; respecte la forme demandée ; la remarque dit ce qu'il veut voir, sans rien inventer) :\n{lignes}")
    neuves = {}
    try:
        rr, fournisseur = ia.demander_json(CONSIGNE, demande, temperature=0.3, max_tokens=2500, journal=lambda *a: None, grand=True)
        for pl in valider(rr.get("planches") or [], script, journal):
            ks = [k for k in pl["phrases"] if k in choix]
            if len(ks) == len(pl["phrases"]) and (not choix[ks[0]][0] or pl["forme"] == choix[ks[0]][0]):
                for k in ks:
                    neuves.setdefault(k, dict(pl, phrases=[k], voulue=True))
        journal(f"  🎞️ planches refaites à ta demande : {len(neuves)}/{len(choix)} par l'IA ({fournisseur})")
    except Exception as e:
        journal(f"  🎞️ IA indisponible pour refaire les planches ({str(e)[:60]}) : planches sûres d'après le texte")
    return refaire_planches(script, list(choix), journal, remplacements=neuves)


def bilan_affiche(planches, script, journal=print):
    """Chaque chiffre du bilan (31 morts, 21 blessés…) est écrit sur sa planche (règle de la cohérence)."""
    from .coherence import UNITES_BILAN, compte_utile, en_chiffres, partiel, stat_generale
    ph = [p["ecrit"] for p in script["phrases"]]
    out = []
    for pl in planches:
        ecrit = textes_affiches(pl)
        manquent = []
        for k in pl["phrases"]:
            t = en_chiffres(ph[k])
            for m in ([] if stat_generale(t) else re.finditer(rf"\b(\d{{1,6}})\s+({UNITES_BILAN})\b", t)):
                if compte_utile(m.group(1), m.group(2)) and not partiel(t, m.end()) and m.group(1) not in re.findall(r"\d+", ecrit):
                    manquent.append((k, m.group(0)))
        if not manquent:
            out.append(pl)
            continue
        ks = {k for k, _ in manquent}
        reste = [k for k in pl["phrases"] if k not in ks]
        if reste:
            out.append(dict(pl, phrases=reste))
        for k in sorted(ks):
            out.append(dict(forme="chiffres", titre="LE BILAN", chapitre=pl.get("chapitre", ""), phrases=[k],
                            infos=[dict(valeur=v, texte="") for kk, v in manquent if kk == k][:3]))
        journal(f"  🎞️ bilan affiché : {', '.join(v for _, v in manquent)}")
    return sorted(out, key=lambda p: p["phrases"][0])


def numeroter(planches):
    """« 2 · L'audition » : le numéro avance quand le chapitre change."""
    n, avant = 0, None
    for pl in planches:
        c = pl.get("chapitre") or avant or ""          # sans chapitre : celui de la planche d'avant
        if c and c != avant:
            n += 1
            avant = c
        pl["chapitre"] = f"{n} · {c}" if c else ""
    return planches


# ---------------------------------------------------------------- (06/12) ANIMATION CALÉE SUR LA VOIX
# Nvidia r9 : chaque planche s'animait 1 s à son arrivée puis restait figée 10 à 15 s. Maintenant chaque élément (nom,
# chiffre, flèche, tampon, bulle…) apparaît sur le MOT qui le dit : la planche évolue pendant toute la phrase.
CHAMPS_TEMPS = ("titre", "nom", "role", "citation", "propos", "orateur", "valeur", "variation", "texte", "quoi", "tampon",
                "mention", "conclusion", "sous", "date", "vers", "depuis", "etape", "temoin", "face")
LISTES_TEMPS = ("infos", "points", "lignes", "gens", "cartes", "etapes", "noeuds", "liens", "mots")


def _texte_de(x):
    if isinstance(x, dict):
        return " ".join(str(x.get(k) or "") for k in ("nom", "texte", "valeur", "quoi", "quand", "grand", "petit"))
    return str(x or "")


TEXTE_QUAND = ("lignes", "etapes")
PREMIER_MAX = 0.4     # listes dont le champ « quand » est écrit à l'écran (« Avant », « 1206 »)


def caler(pl, mots, duree):
    """Pose pl["a"] = {champ: seconde depuis le début de la planche} (et item["quand"] dans les listes) : l'instant où la voix
    dit le premier mot fort de chaque élément. `mots` = [{m, d}] en secondes depuis le début de la planche."""
    def quand(txt):
        cles = [w[:5] for w in _mots(txt) if w not in VIDES] + sorted(MO._nombres(txt))
        if not cles:
            return None
        for m in mots:
            w = _plat(m.get("m")).strip(".,;:!?«»\"'’()")
            for c in cles:
                if (c[0].isdigit() and c in w.replace(",", ".")) or (not c[0].isdigit() and w.startswith(c)):
                    return round(min(max(0.0, float(m["d"]) - 0.12), max(0.0, duree - 0.6)), 2)
        return None
    a = {}
    for c in CHAMPS_TEMPS:
        v = pl.get(c)
        if v:
            q = quand(_texte_de(v))
            if q is not None:
                a[c] = q
    for c in LISTES_TEMPS:
        for i, x in enumerate(pl.get(c) or []):
            if c == "liens" and isinstance(x, dict):
                q = quand(x.get("texte") or "")
                noeuds = pl.get("noeuds") or []
                cible = noeuds[x.get("a")]["nom"] if isinstance(x.get("a"), int) and x["a"] < len(noeuds) else ""
                q2 = quand(cible)
                q = q2 if q is None else (q if q2 is None else max(q, q2))
            else:
                q = quand(_texte_de(x))
            if q is None:
                continue
            a[f"{c}.{i}"] = q
            # (jamais « a » : un lien du réseau y garde le n° du nœud visé ; 17/12, Lune et Yellowstone : « 1.34 », « 2.46 »
            # affichés — dans « contraste » et « chronologie », « quand » est un TEXTE dit à l'écran, jamais écrasé)
            if isinstance(x, dict) and c not in TEXTE_QUAND:
                x["quand"] = q
    # (17/12, Lune et Yellowstone : écran vide 1,5 à 3 s au début des planches, en attendant le 1er mot fort) : le 1er
    # élément d'une planche apparaît toujours dans la première demi-seconde
    # (18/12, Lune : « Après plusieurs millions d'années », 3,7 s d'écran vide) : une planche de chiffres ou une liste ne
    # dessine QUE sa liste : son 1er élément apparaît dans la première demi-seconde, même si un titre est daté plus tôt
    if pl.get("forme") in ("chiffres", "liste"):
        c0 = "infos" if pl.get("forme") == "chiffres" else "points"
        if f"{c0}.0" in a and a[f"{c0}.0"] > PREMIER_MAX:
            a[f"{c0}.0"] = PREMIER_MAX
            if isinstance((pl.get(c0) or [None])[0], dict):
                pl[c0][0]["quand"] = PREMIER_MAX
    if a:
        k0 = min(a, key=a.get)
        if a[k0] > PREMIER_MAX:
            a[k0] = PREMIER_MAX
            c0, _, i0 = k0.partition(".")
            if i0.isdigit() and c0 not in TEXTE_QUAND and isinstance(pl.get(c0), list) and int(i0) < len(pl[c0]) \
                    and isinstance(pl[c0][int(i0)], dict):
                pl[c0][int(i0)]["quand"] = PREMIER_MAX
    pl["a"] = a
    pl["duree"] = round(duree, 2)
    return pl


def realiser(script, articles=None, journal=print):
    """Storyboard en motion design plein écran : [explication (toutes les phrases sauf la question), question]."""
    ph = script["phrases"]
    n = len(ph)
    d = script.get("_dossier") or {}
    qui = "\n".join(f"- {p.get('nom')} : {p.get('qui')}" for p in (d.get("personnes") or []) if isinstance(p, dict)) if isinstance(d, dict) else ""
    texte = "\n".join(f"{i}. {p['ecrit']}" for i, p in enumerate(ph))
    r, bonnes = {}, []
    demande = f"SUJET : {script.get('titre', '')}\n\nTEXTE DIT :\n{texte}\n\nQUI EST QUI :\n{qui}\n\n{texte_recette(script)}"
    # (Nvidia r4 du 05/12 : 5 planches proposées pour 16 phrases, 3 refusées → presque tout en planches de secours) :
    # l'IA recommence (2 fois au plus) tant que ses planches valables couvrent moins de 70 % des phrases ; elle reçoit
    # les raisons des refus et les phrases encore libres, ses bonnes planches sont gardées
    for essai in range(3):
        refus = []
        try:
            rr, fournisseur = ia.demander_json(CONSIGNE, demande, temperature=0.3, max_tokens=3500, journal=lambda *a: None, grand=True)
            r = r or rr
            brut = rr.get("planches") or []
            journal(f"  🎞️ motion design plein écran : {len(brut)} planche(s) proposée(s) ({fournisseur})")
        except Exception as e:
            journal(f"  🎞️ motion design plein écran : IA indisponible ({str(e)[:60]}), planches d'après le texte")
            break
        def note(msg):
            journal(msg)
            refus.append(msg.replace("  🎞️ planche écartée ", ""))
        bonnes += valider(brut, script, note, prises={k for p in bonnes for k in p["phrases"]})
        bonnes.sort(key=lambda p: p["phrases"][0])
        couvertes = {k for p in bonnes for k in p["phrases"]}
        libres = [k for k in range(n - 1) if k not in couvertes]
        if len(couvertes) >= 0.7 * (n - 1) or essai == 2:
            break
        journal(f"  🎞️ planches de l'IA : {len(couvertes)}/{n - 1} phrases couvertes, elle recommence pour les autres")
        demande = (f"SUJET : {script.get('titre', '')}\n\nTEXTE DIT :\n{texte}\n\nQUI EST QUI :\n{qui}\n\n"
                   f"{texte_recette(script)}\n\n"
                   f"PLANCHES REFUSÉES (corrige ces erreurs) : {' ; '.join(refus) or 'aucune'}\n"
                   f"Propose des planches UNIQUEMENT pour ces phrases encore sans planche : {libres}. "
                   "Chaque nom affiché doit être un nom propre écrit dans le texte (jamais un verbe ni un mot courant).")
    planches = numeroter(appliquer_recette(fusionner_identiques(bilan_affiche(couvrir(bonnes, script), script, journal)), script))
    journal("  🎞️ planches : " + " · ".join(f"{p['forme']} ({len(p['phrases'])} ph.)" for p in planches))
    titre = str(r.get("titre") or script.get("titre") or "")[:60]
    if titre.count("**") != 2:
        titre = re.sub(r"\s{2,}", " ", titre.replace("*", "")).strip()
    if "**" not in titre and titre.split():
        mots = titre.split()
        i = max(range(len(mots)), key=lambda x: (bool(re.search(r"\d", mots[x])), len(mots[x])))
        mots[i] = f"**{mots[i]}**"
        titre = " ".join(mots)
    cles = {}
    for k, v in (r.get("cles") or {}).items() if isinstance(r.get("cles"), dict) else []:
        if str(k).isdigit() and int(k) < n:
            cles[int(k)] = [str(x) for x in (v if isinstance(v, list) else [v]) if str(x).lower() in ph[int(k)]["ecrit"].lower()][:2]
    source = r.get("source") or ""
    if isinstance(source, (list, tuple)):
        source = ", ".join(str(x).strip() for x in source if str(x).strip())
    source = re.sub(r"[\[\]'\"]", "", str(source)).strip()
    if source and not source.lower().startswith("source"):
        source = "Source : " + source
    return dict(style="explication", famille=script.get("famille", ""), titre=titre, cles=cles, lieu=None, nuit=False,
                lieu_date=_lieu_date(r.get("lieu_date")), source=source[:110],
                scenes=[dict(type="explication", phrases=list(range(n - 1)), planches=planches, etiquettes=[],
                             # (18/12, P4) direction artistique « science » pour les « Et si… ? »
                             **({"palette": "science"} if script.get("format") == "et_si" else {})),
                        dict(type="question", phrases=[n - 1], etiquettes=[],
                              texte=question_finale(script) or script.get("question") or ph[-1]["ecrit"])])


def _lieu_date(x):
    """(06/12, Fort Hood : « …SAMEDI 6 DÉCEMBRE 202 », coupé à 40 signes au milieu de l'année) lieu et date coupés au MOT."""
    from .affichage import couper_au_mot
    return couper_au_mot(str(x or "").upper(), 48)
