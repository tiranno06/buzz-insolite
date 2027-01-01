"""Écrire une vidéo des niches « comme une discussion avec une grande IA » (12/12, l'auteur : « si je demande moi-même à une
IA de me créer cette vidéo, ce sera bien mieux que le robot »).

Constat sur la vidéo des Mongols (12/12, 100/100 mais racontée dans le désordre, 1re phrase sans verbe, « Wikipédia
rappelle que… ») : le texte passait par une longue CHAÎNE (une IA écrit, une petite IA réécrit des phrases une à une, une
autre en ajoute à la fin, des correcteurs coupent, recollent, retirent) ; aucun maillon ne relisait l'histoire en ENTIER.
Ce module copie ce qui marche quand on parle soi-même à une IA :
1. UNE grande IA écrit TOUTE l'histoire d'un seul coup, en suivant un PLAN clair (5 temps, `PLANS`) ;
2. les vérificateurs (IA d'un autre fournisseur + règles du robot, `chronologie.problemes`) SIGNALENT les fautes, ils ne
   réécrivent jamais une phrase eux-mêmes ;
3. la grande IA réécrit alors le texte ENTIER en tenant compte de toutes les remarques (le récit reste d'un seul tenant) ;
4. un LECTEUR (grande IA) lit la vidéo comme un spectateur exigeant et la note sur 10 ; sous 8, une réécriture de plus.
Seuls les GRANDS modèles écrivent, vérifient et lisent (`ia.demander_json(seulement_grands=True)`) : jamais un petit modèle
qui « corrige » 21 phrases (vidéo des Mongols : ministral-14b).
"""
import json
import re

from . import ia

PLANS = {
    "histoire": ("Les origines", "L'ascension", "Les conquêtes", "L'apogée", "La fin"),
    "et_si": ("La question", "Tout de suite", "Les jours suivants", "Bien plus tard", "Le bilan"),
}

CONSIGNE_HISTOIRE = """Tu es le MEILLEUR narrateur de documentaires d'histoire en français. Tu écris, D'UN SEUL TENANT, la voix
d'une vidéo TikTok de 70 à 85 secondes racontée sur une carte animée (les frontières de l'époque s'affichent pendant que tu
parles). On te donne les sources (pages Wikipédia) et un dossier du sujet.

PLAN IMPOSÉ, en 5 temps (champ "temps" de chaque phrase, de 1 à 5) — garde ces 5 temps, dans cet ordre :
  1 = les origines · 2 = l'ascension · 3 = les grandes conquêtes ou le tournant · 4 = l'apogée · 5 = la fin et l'héritage.
Donne aussi "chapitres" : 5 titres de 1 à 3 mots, un par temps, propres au sujet (« La steppe », « Gengis Khan »,
« Les conquêtes », « L'apogée », « Le déclin »).

RÈGLES (chacune est vérifiée ensuite, une faute = tout le texte à réécrire) :
- Les phrases entre « » de cette consigne montrent un STYLE, sur d'autres sujets : n'en recopie JAMAIS une.
- Phrase 0 = L'ACCROCHE : le fait le plus étonnant du sujet, en 10 mots au plus, phrase COMPLÈTE (sujet + verbe conjugué),
  SANS date (« Un berger de la steppe a bâti le plus grand empire de l'histoire. »). Elle a "temps": 1 et "annee": null.
  Elle doit CHOQUER ou intriguer dès la 1re seconde : un contraste fou, un chiffre énorme, un destin incroyable.
- Phrase 1 = LA PROMESSE, sans date : elle donne envie de rester jusqu'au bout. Suis la FAÇON DE RACONTER donnée avec le
  sujet ; jamais « Et tout commence… » ; "temps": 1, "annee": null.
  (18/12) Cette promesse DOIT être TENUE par la suite du récit (si elle annonce un exilé, on voit cet exilé
  devenir le héros) : une promesse oubliée = faute.
- BOUCLES DE CURIOSITÉ : toutes les 4 à 5 phrases, une phrase AFFIRMATIVE ouvre une attente (« Mais personne ne voit venir
  le coup suivant. », « Sauf qu'un ennemi attend dans l'ombre. ») et la phrase d'après y répond. Jamais un point
  d'interrogation au milieu du récit (une seule question : la dernière).
- Donne aussi "accroches_possibles" : 3 AUTRES accroches pour la phrase 0 (même règles : 10 mots au plus, sans date,
  phrase complète), chacune avec un angle différent : un CONTRASTE fou, un CHIFFRE énorme, un MYSTÈRE.
- RYTHME TIKTOK (l'auteur trouvait les vidéos « trop mornes, on s'endort ») : phrases COURTES et percutantes, verbes
  d'action forts (écrase, rase, fonce, trahit, s'effondre), un rebondissement toutes les 3 phrases : c'est le FAIT qui surprend,
  pas un petit mot (3 phrases au plus commencent par « Mais », « Alors », « Pourtant » ou « Sauf que »), des contrastes, de l'enjeu (qui gagne, qui perd, ce que ça coûte). Jamais de phrase molle ni
  administrative (« laisse un héritage durable de… »). Le spectateur doit sentir la tension monter jusqu'à l'apogée.
- Ensuite le récit est STRICTEMENT dans l'ordre du temps : chaque phrase (sauf la question) a "annee" = l'année de ce qu'elle
  raconte (nombre ; négatif avant Jésus-Christ) ; les années ne reculent JAMAIS d'une phrase à la suivante. Dans le TEXTE
  ("ecrit"), une année avant Jésus-Christ s'écrit « 390 av. J.-C. », JAMAIS « -390 ».
- Aucun GRAND SAUT muet : entre deux phrases qui se suivent, ne saute jamais un tournant majeur de la liste des événements
  marquants (guerre, conquête, chef célèbre) sans au moins une phrase qui le raconte.
- Chaque phrase : UN fait, une phrase complète avec un sujet et un verbe conjugué, 6 à 15 mots, au présent de narration.
  Jamais une liste sans verbe, jamais deux phrases collées, jamais de parenthèses.
- Commence souvent par la date ou un repère (« En 1206, », « Huit ans plus tard, ») et dis OÙ (la carte suit le texte).
- Chaque événement n'est raconté QU'UNE fois (jamais deux fois la mort du héros).
- Ne parle JAMAIS des sources (« Wikipédia rappelle », « selon les historiens » sans nom, « les articles disent ») :
  raconte, comme un narrateur.
- Rien d'inventé : chaque date, chiffre, nom, lieu vient des sources ; chiffres avec leur unité (« 24 millions de km² »).
  Un chiffre garde EXACTEMENT sa portée dans la source : même lieu (l'Italie n'est pas tout l'empire), même époque, et une
  fourchette reste une fourchette (« entre 1 et 2 millions », jamais « 2 millions »).
- Les noms en français usuel (Gengis Khan, Kubilaï Khan, Pékin, Samarcande, Bagdad) ; explique en 3 mots qui est une
  personne la première fois (« son petit-fils Kubilaï »).
- Mots simples, compris à la première écoute par un enfant de 12 ans, phrases qui s'enchaînent, tutoiement quand tu parles au spectateur.
- 13 à 15 phrases en tout, la dernière = la question qui fait débattre + « Dis-le en commentaire ! » ("temps": 5,
  "annee": null). La question porte sur CE sujet, phrase FRANÇAISE complète (« La chute fut-elle brutale ou lente ? », jamais « brutale
  ou transformation lente ») ; tutoiement partout (accroche, question, description).
- Pas plus de la MOITIÉ des phrases qui commencent par « En <année>, » : varie (« Huit ans plus tard, », « Cette année-là, »,
  « Au printemps 336 av. J.-C., », le nom du héros en tête). Une date complète prend « le » : « Le 4 septembre 476, »
  (jamais « En 4 septembre 476 »).
- Une phrase = un fait PRÉCIS des sources ; jamais une phrase imagée vide (« la ville pleure son sang ») ni un fait douteux
  (si deux sources ne s'accordent pas sur une date, prends celle de l'article principal).

Pour chaque phrase : "ecrit" (sous-titres, nombres en chiffres), "voix" (la même, nombres ÉCRITS EN LETTRES), "temps",
"annee", "lieu" (région, ville ou pays où ça se passe, ou ""), "personne" (la personne centrale de la phrase, ou ""),
"ecran" (3 mots au plus pour un chiffre fort, sinon ""), "entite" (titre de la page Wikipédia de ce dont parle la phrase).
Réponds en JSON : {"titre": "6 mots au plus", "accroche": "4 mots au plus, en majuscules", "description": "1 à 2 phrases
avec un émoji", "question": "...", "hashtags": ["4 hashtags du sujet sans #"], "humeur": "epique / tension / emotion",
"zone": "la région du monde", "chapitres": [5 titres], "accroches_possibles": ["...", "...", "..."], "phrases": [...]}"""

CONSIGNE_ET_SI = """Tu es le MEILLEUR vulgarisateur scientifique en français. Tu écris, D'UN SEUL TENANT, la voix d'une vidéo
TikTok « Et si… ? » de 60 à 70 secondes en motion design. On te donne les sources et un dossier du sujet.

PLAN IMPOSÉ, en 5 temps (champ "temps" de chaque phrase, de 1 à 5) : 1 = la question · 2 = tout de suite (secondes,
minutes) · 3 = les jours et mois suivants · 4 = bien plus tard (années, siècles) · 5 = le bilan. Donne "chapitres" : 5
titres de 1 à 3 mots.

RÈGLES (vérifiées ensuite, une faute = tout le texte à réécrire) :
- Phrase 0 = la question du titre telle quelle (« Et si la Lune disparaissait d'un coup ? »).
- Phrase 1 = LE CHOC : un fait VRAI et étonnant des sources, qui donne envie de rester (jamais une généralité comme « la Terre
  changerait beaucoup ») ; si une ACCROCHE PRÉPARÉE est donnée, c'est elle.
- Puis le scénario dans l'ORDRE du temps ; les repères ne reculent jamais. 4 à 6 repères de temps AU PLUS, et seulement
  ceux que les sources permettent : JAMAIS une échelle inventée (« une seconde plus tard… quelques minutes après… après un
  jour… ») avec une conséquence fabriquée pour chaque marche (vidéo de la Lune du 17/12 : « les jours pourraient durer
  vingt-quatre heures », « l'absence de frottement ralentit le ralentissement » — faux et absurde).
- Chaque conséquence s'appuie sur un FAIT PRÉCIS des sources (un chiffre, un mécanisme expliqué) et reste prudente
  (« probablement », « pourrait ») ; si les sources ne disent rien d'une étape, tu ne la racontes pas. Jamais une
  catastrophe inventée pour faire peur, jamais une contradiction (un même phénomène ne peut pas ralentir ET accélérer).
- JAMAIS « selon les scientifiques », « d'après les modèles », « selon les experts » : ça ne prouve rien. Si c'est
  important, nomme QUI (« selon l'Institut d'études géologiques des États-Unis ») ; jamais « Wikipédia dit ».
- Chaque chiffre garde sa portée exacte dans la source (« 1 000 km³ » d'UNE éruption passée n'est pas une prévision).
- Chaque phrase : un fait, sujet + verbe conjugué, 7 à 18 mots ; chaque idée une seule fois (un même phénomène n'est expliqué
  que dans UNE phrase, jamais redit avec d'autres mots).
- MOTS SIMPLES : un enfant de 12 ans comprend à la première écoute. Jamais un mot de cours (« déviation inertielle », « gravité
  effective », « énergie cinétique », « plasticité ») ni une unité de physique (m/s²) : dis ce qu'on verrait ou sentirait.
- 12 à 14 phrases, la dernière = une question au spectateur + « Dis-le en commentaire ! ».
- TUTOIEMENT partout, y compris dans l'accroche, la question et la description (« Imagine », « Penses-tu », jamais
  « Imaginez », « Pensez-vous ») ; la description parle du sujet, jamais de la vidéo (ni « motion design », ni durée).
Pour chaque phrase : "ecrit", "voix" (nombres en lettres), "temps", "annee": null, "lieu", "personne", "ecran", "entite".
Réponds en JSON : {"titre", "accroche", "description", "question", "hashtags", "humeur", "zone", "chapitres", "phrases"}"""

CONSIGNE_RELIRE = """Tu es VÉRIFICATEUR d'une vidéo d'histoire / de science. On te donne les sources et le texte numéroté.
Tu ne réécris RIEN : tu SIGNALES chaque faute, phrase par phrase :
- "faux" : un fait, une date, un chiffre, un nom ou un lieu qui contredit les sources ou n'y est pas ; un chiffre dont la
  PORTÉE a changé (la source parle de l'Italie, le texte de « tout l'empire » ; la source donne « 1 à 2 millions », le texte
  « 2 millions » ; une estimation présentée comme sûre) est "faux" ; pour CHAQUE chiffre, vérifie ce qu'il MESURE (« 2,8 m de
  scories et 1,8 m de cendres » : « 2,8 m de cendres » est "faux") ;
- "ordre" : une phrase racontée avant un événement qui s'est passé avant elle ; une phrase SANS DATE aussi (« tout commence
  avec une colonie romaine » avant « en 425 av. J.-C. », alors que la ville ne devient colonie qu'en 80 av. J.-C.) ;
- "cassee" : phrase sans verbe, incomplète, deux phrases collées, mot qui n'existe pas ;
- "redite" : un événement déjà raconté ;
- "source" : la phrase parle des sources au lieu de raconter (« Wikipédia rappelle », « selon les scientifiques »,
  « d'après les modèles ») ;
- "invente" : une conséquence, une étape ou un chiffre que les sources ne donnent pas (« Et si » : chaque étape du scénario
  doit venir d'un fait des sources) ;
- "absurde" : une phrase illogique ou contradictoire (« ralentit le ralentissement », un phénomène qui ralentit puis
  accélère sans raison) ;
- "flou" : on ne comprend pas qui fait quoi, ou un nom jamais présenté.
Réponds en JSON : {"problemes": [{"phrase": numéro, "type": "...", "explication": "...", "piste": "ce qu'il faudrait dire"}]}
(liste vide si tout est juste)."""

CONSIGNE_LECTEUR = """Tu es un spectateur TikTok EXIGEANT qui adore l'histoire. On te donne le texte complet d'une vidéo (ce que
dit la voix, phrase par phrase). Lis-le EN ENTIER, comme si tu regardais la vidéo, et juge-le dans son ensemble :
l'accroche donne-t-elle envie de rester DÈS LA 1re SECONDE ? y a-t-il de la tension, des rebondissements, du rythme, ou
est-ce mou, scolaire, ennuyeux (une phrase molle ou administrative = une remarque) ? l'histoire est-elle dans l'ordre, claire, facile à suivre, captivante jusqu'au
bout ? chaque phrase est-elle juste, complète, utile ? un nom arrive-t-il sans qu'on sache qui c'est ? y a-t-il une redite,
une phrase cassée, une phrase qui parle des sources, un mot trop savant pour un enfant de 12 ans ?
(18/12) La PROMESSE de la phrase 1 est-elle TENUE par la suite ? S'il y a des « accroches possibles », laquelle te ferait
le plus rester (0 = celle du texte) ?
Réponds en JSON : {"note": nombre de 0 à 10, "points_forts": ["..."], "a_ameliorer": [{"phrase": numéro ou null,
"remarque": "ce qui ne va pas et comment le dire mieux"}], "promesse_tenue": true ou false, "accroche_choisie": numéro}"""

CONSIGNE_REECRIRE = """
TEXTE À RÉÉCRIRE : voici ta version précédente et TOUTES les remarques des vérificateurs et du lecteur. Réécris le texte
ENTIER (même JSON complet) en corrigeant chaque remarque, sans perdre ce qui était bon, en gardant le plan en 5 temps et
l'ordre du temps. Une remarque qui contredit les sources est ignorée : les sources font foi."""

PLAN_REMPLACE = (("- 13 à 15 phrases en tout, la dernière", "- Autant de phrases que de cases dans le PLAN IMPOSÉ, la dernière"),
                 ("- 12 à 14 phrases, la dernière", "- Autant de phrases que de cases dans le PLAN IMPOSÉ, la dernière"),
                 ("- Commence souvent par la date ou un repère (« En 1206, », « Huit ans plus tard, ») et dis OÙ", "- Dis OÙ"),
                 ("vidéo TikTok de 70 à 85 secondes", "vidéo TikTok d'un peu plus d'une minute"))
NOTE_MIN = 8
TOURS = 3
TOURS_RAPIDE = 2            # (13/12, mode rapide) 2 tours de relecture au plus
BUDGET_RAPIDE_S = 20 * 60   # au-delà, la meilleure version est gardée


def _sources(articles, total=30000):
    from .ecrire import _articles_texte
    return _articles_texte(articles, total)


def consigne(format_, dossier=None):
    """(27/12, Mongols 3 : « 13 à 15 phrases » ET « exactement 18 » dans la même demande, l'IA a refusé d'écrire) avec un plan, une seule règle."""
    if (dossier or {}).get("plan"):
        t = consigne(format_)
        for avant, apres in PLAN_REMPLACE:
            t = t.replace(avant, apres)
        return t
    return CONSIGNE_HISTOIRE if format_ == "histoire" else CONSIGNE_ET_SI


def _entree(sujet, articles, dossier):
    from . import dossier as D
    t = f"SUJET : {sujet.get('titre')}\n"
    if sujet.get("accroche"):                         # (22/12, n° 7) accroche préparée pour ce sujet
        ou = ("la phrase 1, juste après la question" if str(sujet.get("titre") or "").startswith("Et si") else "la phrase 0")
        t += (f"ACCROCHE PRÉPARÉE (à reprendre mot pour mot comme {ou}, sauf si les SOURCES la contredisent) : "
              f"« {sujet['accroche']} »\n")
    from . import style_recit as SR                   # (26/12) des vidéos qui ne se ressemblent pas
    facon = SR.consigne(sujet, "et_si" if str(sujet.get("titre") or "").startswith("Et si") else "histoire", (dossier or {}).get("plan"))
    t += facon + "\n" if facon else ""
    if sujet.get("debut") is not None:
        t += f"PÉRIODE : {sujet.get('debut')} → {sujet.get('fin')}\n"
    from . import faits as FT                         # (26/12) les faits d'abord : l'IA écrit avec la liste des faits prouvés
    prouves, dossier_entier = FT.de(dossier), dossier
    if len(prouves) >= FT.MINIMUM:                    # le dossier résumé par une IA n'est pas prouvé : seulement qui est qui et les mots
        dossier = {k: v for k, v in dossier.items() if k in ("essentiel", "personnes", "termes")}
    if dossier:
        t += "\n" + D.texte_pour_ia(dossier) + "\n"
    if prouves:
        t += "\n" + FT.consigne_ecriture("et_si" if str(sujet.get("titre") or "").startswith("Et si") else "histoire") + "\n"
    from . import plan as PL                          # (27/12) le robot décide du plan, l'IA écrit une phrase par case
    impose = PL.consigne(dossier_entier, "et_si" if str(sujet.get("titre") or "").startswith("Et si") else "histoire")
    t += "\n" + impose + "\n" if impose else ""
    if len(prouves) >= FT.MINIMUM:
        # (28/12, Napoléon : « Confédération du Rhin », « Louis XVIII » dans les mauvaises cases) avec un plan, l'IA ne voit que SES faits
        return t + f"\nSOURCES :\nFAITS PROUVÉS :\n{FT.bloc(PL.faits_du_plan(dossier_entier) or prouves)}"
    from . import squelette as SQ                     # (15/12, E) événements marquants datés : pas de grand saut muet
    sq = SQ.texte_pour_ia(SQ.squelette(sujet, articles, dossier=dossier))
    if sq:
        t += "\n" + sq + "\n"
    return t + "\nSOURCES :\n" + (f"FAITS PROUVÉS :\n{FT.bloc(prouves)}\n\n" if prouves else "") + _sources(articles)


def _sources_du_texte(script, articles):
    """Les sources pour vérifier CE texte : les faits prouvés d'abord (avec leur phrase exacte), puis les pages."""
    from . import faits as FT
    prouves = FT.de(script.get("_dossier"))
    if (script.get("_dossier") or {}).get("plan"):       # (28/12) chaque phrase vient d'un fait : 24 000 signes de pages épuisaient les juges
        return "FAITS PROUVÉS (phrases exactes des sources, avec ce qui les entoure) :\n" + "\n".join(
            FT.bloc([f]) + (f"\n   autour : {(f.get('contexte') or '')[:400]}" if f["n"] in script["_dossier"]["plan"] else "") for f in prouves)
    return (f"FAITS PROUVÉS (phrases exactes des sources) :\n{FT.bloc(prouves)}\n\n" if prouves else "") + _sources(articles, 24000 if prouves else 30000)


def _texte_numerote(script):
    return "\n".join(f"{i}. [temps {p.get('temps') or '?'} · année {p.get('annee') if p.get('annee') is not None else '—'}] "
                     f"{p.get('ecrit')}" for i, p in enumerate(script.get("phrases") or []))


def _completer(d, format_):
    """Champs propres au récit : temps (1 à 5), année (nombre ou None), chapitres (5 titres)."""
    plan = PLANS.get(format_, PLANS["histoire"])
    ch = [str(x).strip()[:24] for x in (d.get("chapitres") or []) if str(x).strip()]
    d["chapitres"] = (ch + list(plan[len(ch):]))[:5] if len(ch) < 5 else ch[:5]
    dernier = 1
    from .histoire import annees_negatives_en_clair      # (16/12, Rome) « En -390 » → « En 390 av. J.-C. »
    for p in d.get("phrases") or []:
        if isinstance(p, dict):
            for k in ("ecrit", "voix"):
                if p.get(k):
                    p[k] = annees_negatives_en_clair(p[k])
        if isinstance(p, dict):     # l'IA donne parfois « ecrit » seul : la voix lit le même texte (nombres convertis ensuite)
            if not str(p.get("voix") or "").strip() and str(p.get("ecrit") or "").strip():
                p["voix"] = p["ecrit"]
            if not str(p.get("ecrit") or "").strip() and str(p.get("voix") or "").strip():
                p["ecrit"] = p["voix"]
        try:
            t = int(p.get("temps"))
        except (TypeError, ValueError):
            t = dernier
        p["temps"] = min(5, max(dernier, t, 1))
        dernier = p["temps"]
        try:
            a = p.get("annee")
            p["annee"] = int(a) if a is not None and str(a).strip().lstrip("-").isdigit() else None
        except (TypeError, ValueError):
            p["annee"] = None
        for k in ("lieu", "personne"):
            p[k] = str(p.get(k) or "").strip()[:60]
    return d


def pas_pour_ecrire():
    """(31/12, mesuré sur 31 textes) gpt-oss écrit des listes de dates : 19 textes, 5,7/10 en moyenne, aucun accepté du premier coup ; Gemini et Particle :
    12 textes, 7,5/10. Il n'écrit donc plus le récit ; il garde ses demandes pour NOTER les textes des autres."""
    return [f"{f}:{m}" for f in ia.disponibles() for m in ia.modeles(f) if "gpt-oss" in str(m).lower()]


def ecrire(sujet, articles, format_, dossier=None, journal=print):
    """1er jet : UNE grande IA écrit toute l'histoire, plan en 5 temps."""
    from .ecrire import normaliser
    # (21/12, Rome empire : une IA a rendu un récit VIDE → « texte trop court (0 phrases) », tâche plantée) : réponse
    # vide ou trop courte = nouvel essai en écartant ce modèle seulement (3 essais au plus)
    exclure = pas_pour_ecrire()
    for essai in range(3):
        d, qui = ia.demander_json(consigne(format_, dossier), _entree(sujet, articles, dossier), temperature=0.6, max_tokens=9000,
                                  journal=journal, grand=True, seulement_grands=True, exclure=tuple(exclure))
        if len([p for p in (d.get("phrases") or []) if isinstance(p, dict) and str(p.get("texte") or p.get("ecrit") or p.get("voix") or "").strip()]) >= 5:
            break
        journal(f"  ✍️ récit vide ou trop court de {qui} : autre modèle")
        exclure.append(str(qui))
    d["famille"] = "histoire" if format_ == "histoire" else "science"
    if dossier:
        d["_dossier"] = dossier
    script = normaliser(_completer(d, format_), sujet, format_, qui, journal)
    script["_recit"] = {"auteur": qui, "tours": [], "lecture": None, "facon": sujet.get("facon")}
    # (22/12) `normaliser` ne garde que ses propres champs : les autres accroches étaient PERDUES, le lecteur n'en a jamais vu
    script["accroches_possibles"] = [str(a) for a in d.get("accroches_possibles") or [] if str(a).strip()][:3]
    if format_ == "histoire" and sujet.get("accroche") and script["phrases"][0]["ecrit"].rstrip(".!") != sujet["accroche"].rstrip(".!"):
        script["accroches_possibles"] = [sujet["accroche"]] + list(script.get("accroches_possibles") or [])   # le lecteur la voit
    from . import squelette as SQ
    script["_squelette"] = SQ.squelette(sujet, articles, dossier=dossier)
    if script["_squelette"]:
        journal(f"  🦴 squelette : {len(script['_squelette'])} événement(s) marquant(s), dont "
                f"{sum(1 for x in script['_squelette'] if x.get('majeur'))} majeur(s)")
    from . import plan as PL
    PL.imposer(script, journal)
    journal(f"  ✍️ récit écrit d'un seul tenant par {qui} (plan : {' · '.join(script['chapitres'])})")
    return script


def sans_l_auteur(script):
    """(27/12, Magellan : les autres IA saturées, gpt-oss a relu et noté 8/10 SON propre texte, plein de fautes) ce qu'il faut écarter
    pour que l'auteur ne se relise jamais : son modèle, chez tous les fournisseurs. Un autre modèle du même fournisseur convient."""
    qui = str((script.get("_recit") or {}).get("auteur") or script.get("auteur_ia") or "")
    if ":" not in qui:
        return ()
    base = lambda m: re.sub(r":free$", "", str(m)).rsplit("/", 1)[-1].lower()  # noqa: E731
    memes = {f"{f}:{m}" for f in ia.disponibles() for m in ia.modeles(f) if base(m) == base(qui.split(":", 1)[1])}
    return tuple(sorted(memes | {qui}))


def relire(script, articles, journal=print):
    """Vérificateur d'un AUTRE fournisseur : liste des fautes (jamais de réécriture)."""
    fourn = str((script.get("_recit") or {}).get("auteur") or script.get("auteur_ia") or ":").split(":")[0]
    autres = sans_l_auteur(script)
    try:
        d, qui = ia.demander_json(CONSIGNE_RELIRE, f"SOURCES :\n{_sources_du_texte(script, articles)}\n\nTEXTE :\n{_texte_numerote(script)}",
                                  temperature=0.1, max_tokens=3000, exclure=(fourn, *autres), journal=lambda *a: None, grand=True,
                                  seulement_grands=True)
    except ia.AucuneIA:
        d = None
        for grands in (True, False):                 # aucun autre fournisseur : un autre modèle, jamais l'auteur lui-même
            try:
                d, qui = ia.demander_json(CONSIGNE_RELIRE, f"SOURCES :\n{_sources_du_texte(script, articles)}\n\nTEXTE :\n{_texte_numerote(script)}",
                                          temperature=0.1, max_tokens=3000, exclure=autres, journal=lambda *a: None, grand=True, seulement_grands=grands)
                break
            except ia.AucuneIA:
                continue
        if d is None:                                # (17/12) texte marqué « non vérifié » : principal.texte_niche attend une IA libre
            journal("  🔎 vérification des faits impossible (aucune IA libre autre que l'auteur) : nouvel essai plus tard")
            return None, []
    return qui, _fautes_de(d, qui, journal)


def _fautes_de(d, qui, journal):
    out = []
    for pb in d.get("problemes") or [] if isinstance(d, dict) else []:
        if isinstance(pb, dict) and str(pb.get("explication") or "").strip():
            out.append(dict(phrase=pb.get("phrase"), type=str(pb.get("type") or "")[:12],
                            explication=str(pb.get("explication"))[:240], piste=str(pb.get("piste") or "")[:240]))
    journal(f"  🔎 vérifié par {qui} : {len(out)} faute(s) signalée(s)")
    return out


def accroches_possibles(script):
    """(18/12, P5 du prompt de ChatGPT) les autres accroches proposées par l'écrivain, gardées si elles suivent les règles
    de l'accroche (10 mots au plus, sans date ni chiffre d'année, phrase complète, pas de question)."""
    from . import chronologie as CH
    out = []
    for a in script.get("accroches_possibles") or []:
        a = re.sub(r"\s+", " ", str(a or "")).strip()
        if not a or a.endswith("?") or len(a.split()) > 10 or re.search(r"\b\d{3,4}\b", a):
            continue
        if not a.endswith((".", "!")):
            a += "."
        try:
            if not CH.a_un_verbe(a):
                continue
        except Exception:
            pass
        if a not in out:
            out.append(a)
    return out[:3]


def changer_accroche(script, nouvelle, journal=print):
    """L'accroche choisie par le lecteur remplace la phrase 0 (sous-titres et voix)."""
    p0 = script["phrases"][0]
    ancienne = p0.get("ecrit")
    p0["ecrit"] = p0["voix"] = nouvelle
    script.setdefault("_recit", {})["accroche_avant"] = ancienne
    script["_accroche_choisie"] = nouvelle
    journal(f"  🎣 accroche choisie par le lecteur : « {nouvelle} » (avant : « {ancienne} »)")


def _texte_accroches(script, alts):
    return ("\n\nAccroches possibles :\n" + "\n".join(f"{i}. {a}" for i, a in enumerate([script["phrases"][0]["ecrit"]] + alts))
            if alts else "")


def lire(script, journal=print):
    """Le LECTEUR : lit tout le texte et le note sur 10."""
    alts = accroches_possibles(script)
    entree = _texte_numerote(script) + _texte_accroches(script, alts)
    try:
        d, qui = ia.demander_json(CONSIGNE_LECTEUR, entree, temperature=0.2, max_tokens=2000, exclure=sans_l_auteur(script),
                                  journal=lambda *a: None, grand=True, seulement_grands=True)
    except ia.AucuneIA:
        journal(f"  📖 lecteur indisponible (aucune grande IA libre : {ia.etat()[:400]})")
        return None
    if texte_pas_recu(d):
        journal(f"  🙈 {qui} n'a pas reçu le texte : réponse ignorée")
        return None
    return _lecture_de(d, qui, alts, journal)


def texte_pas_recu(d):
    """(22/12, Rome empire) l'IA dit elle-même qu'elle n'a pas eu le texte : ni sa note (0/10) ni ses « 0 faute » ne comptent."""
    return bool(re.search(r"\btexte\b[^.\"]{0,60}(?:pas (?:été )?(?:fourni|transmis|donné|reçu)|non fourni|manquant|\babsent)"
                          r"|\baucun texte\b[^.\"]{0,40}(?:fourni|transmis|donné|reçu)",
                          " ".join(str(x.get(k) or "") for c in ("a_ameliorer", "problemes")
                                   for x in ((d.get(c) if isinstance(d, dict) else None) or []) if isinstance(x, dict)
                                   and x.get("phrase") in (None, "", 0) for k in ("remarque", "explication")), re.I))


def _lecture_de(d, qui, alts, journal):
    try:
        note = float(d.get("note"))
    except (TypeError, ValueError):
        note = None
    rem = [dict(phrase=x.get("phrase"), remarque=str(x.get("remarque") or "")[:240])
           for x in d.get("a_ameliorer") or [] if isinstance(x, dict) and str(x.get("remarque") or "").strip()]
    if d.get("promesse_tenue") is False:                 # (18/12, P5) promesse de la phrase 1 oubliée = à réécrire
        rem.insert(0, dict(phrase=1, remarque="la promesse de la phrase 1 n'est pas tenue par la suite du récit : "
                                              "raconte ce qu'elle annonce, ou change la promesse"))
    lecture = dict(par=qui, note=note, remarques=rem[:12], forts=[str(x)[:160] for x in d.get("points_forts") or []][:4],
                   promesse_tenue=d.get("promesse_tenue"))
    try:
        choix = int(d.get("accroche_choisie") or 0)
    except (TypeError, ValueError):
        choix = 0
    if alts and 1 <= choix <= len(alts):
        lecture["accroche_nouvelle"] = alts[choix - 1]      # posée après la relecture (les deux tournent en même temps)
    journal(f"  📖 lecteur ({qui}) : {note if note is not None else '?'}/10, {len(rem)} remarque(s)")
    return lecture


ESSAI_REECRITURE_S = 300     # (21/12) temps minimal de CHAQUE essai de réécriture


def modele_rate(erreur):
    """« fournisseur:modèle » cité dans un message d'erreur, même enveloppé (« temps écoulé (openrouter ~x:free : …) »)."""
    m = re.search(r"(?<![\w-])(" + "|".join(map(re.escape, ia.FOURNISSEURS)) + r")\s+([^\s:()]+(?::free)?)", str(erreur))
    return f"{m.group(1)}:{m.group(2)}" if m else None


REECRITURE_S = 480           # (17/12) minutes réservées à une réécriture demandée, même en mode rapide


CONSIGNE_EXAMEN = """Tu fais DEUX lectures du même texte et tu réponds dans UN SEUL JSON.

=== LECTURE 1 ===
""" + CONSIGNE_RELIRE + """

=== LECTURE 2 (oublie les sources, tu es maintenant un spectateur) ===
""" + CONSIGNE_LECTEUR + """

RÉPONSE : un seul objet JSON avec TOUTES les clés des deux lectures : {"problemes": [...], "note": ..., "points_forts": [...],
"a_ameliorer": [...], "promesse_tenue": ..., "accroche_choisie": ...}"""


def _preuves_du_plan(script):
    """(01/01 : « aucune source ne dit que… » alors que le fait est prouvé, mais loin dans les pages) la phrase exacte de la source de chaque phrase."""
    D = script.get("_dossier") if isinstance(script.get("_dossier"), dict) else {}
    if not D.get("plan"):
        return ""
    from .faits import de, numeros
    connus, t = {f["n"]: f for f in de(D)}, []
    for i, p in enumerate(script.get("phrases") or []):
        t += [f"{i}. « {str(connus[n].get('preuve') or '')[:280]} »" for n in numeros(p) if n in connus]
    return ("\n\nPREUVES : la phrase exacte de la source pour chaque phrase du texte (retrouvée par le robot). Compare CHAQUE phrase à SA preuve : la preuve a "
            "raison contre ta mémoire. Signale une portée, un lieu ou un doute de la preuve qui a disparu, et un détail ajouté. La forme française d'un nom "
            "propre est juste (Adwa = Adoua).\n" + "\n".join(t)) if t else ""


def examiner(script, articles, journal=print, porte=False):
    """(22/12, n° 8 : moins d'appels aux IA) Le vérificateur ET le lecteur en UNE seule question (avant : deux, qui renvoyaient
    deux fois le même texte). Une grande IA d'un autre fournisseur que l'auteur d'abord. Renvoie (qui, fautes, lecture) ;
    réponse sans note ou aucune IA = les deux questions séparées, comme avant."""
    fourn = str((script.get("_recit") or {}).get("auteur") or script.get("auteur_ia") or ":").split(":")[0]
    alts = accroches_possibles(script)
    demande = f"SOURCES :\n{_sources_du_texte(script, articles)}\n\nTEXTE :\n{_texte_numerote(script)}" + _preuves_du_plan(script) + _texte_accroches(script, alts)
    aveugles = []
    memes = sans_l_auteur(script)
    for exclure in ((fourn, *memes), (fourn, *memes), memes):
        try:
            d, qui = ia.demander_json(CONSIGNE_EXAMEN, demande, temperature=0.1, max_tokens=4000, exclure=exclure + tuple(aveugles),
                                      journal=lambda *a: None, grand=True, seulement_grands=True)
        except ia.AucuneIA:
            continue
        if texte_pas_recu(d):                        # (22/12) son avis ne vaut rien : une autre IA
            journal(f"  🙈 {qui} n'a pas reçu le texte : réponse ignorée")
            aveugles.append(qui)
            continue
        lecture = _lecture_de(d, qui, alts, journal) if isinstance(d, dict) else None
        if lecture and lecture.get("note") is not None and isinstance(d.get("problemes"), list):
            return qui, _fautes_de(d, qui, journal), lecture
        break                                        # réponse incomplète : les deux questions séparées
    else:
        if porte:                                    # (28/12) personne pour noter : ne pas dépenser 4 autres demandes à chaque essai
            return None, [], None
    qui, faits = relire(script, articles, journal)
    return qui, faits, lire(script, journal)


def exemple_recopie(phrase, sujet=""):
    """(23/12, Pompéi : « Et tout commence par un enfant chassé de sa propre tribu. », l'exemple de la consigne, dit dans la vidéo)
    la phrase d'exemple (6 mots au moins) recopiée telle quelle, ou « ». Jamais pour un sujet mongol : l'exemple y est vrai."""
    if re.search(r"mongol|gengis|tem[uü]jin", str(sujet or ""), re.I):
        return ""
    plat_ = lambda t: " ".join(re.findall(r"[a-z0-9]+", _sans_accent(t)))  # noqa: E731
    p = f" {plat_(phrase)} "
    exemples = [m.strip() for m in re.findall(r"«([^«»]{25,160})»", CONSIGNE_HISTOIRE + CONSIGNE_ET_SI)] + ANCIENS_EXEMPLES
    return next((x for x in exemples if len(plat_(x).split()) >= 6 and "et si" not in plat_(x) and f" {plat_(x)} " in p), "")


ANCIENS_EXEMPLES = ["Et tout commence par un enfant chassé de sa propre tribu."]


def _sans_accent(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")


def reecrire(script, sujet, articles, remarques, format_, journal=print):
    """La grande IA réécrit le texte ENTIER avec toutes les remarques ; None si la réponse est inutilisable."""
    from .ecrire import normaliser
    dite = (script.get("_recit") or {}).get("remarque_auteur")   # (22/12) rappelée à CHAQUE réécriture : l'erreur ne revient pas
    if dite and not any(dite in str(r.get("texte")) for r in remarques):
        remarques = remarques + [dict(phrase="(texte)", texte=f"remarque de l'auteur (à respecter) : {dite}")]
    texte = (_entree(sujet, articles, script.get("_dossier")) + "\n\nTA VERSION PRÉCÉDENTE :\n" +
             json.dumps({"titre": script.get("titre"), "chapitres": script.get("chapitres"),
                         "phrases": [{k: p.get(k) for k in ("ecrit", "temps", "annee", "lieu", "personne", "fait", "case") if k not in ("fait", "case") or p.get(k) is not None}
                                     for p in script["phrases"]]}, ensure_ascii=False) +
             "\n\nREMARQUES :\n" + "\n".join(f"- phrase {r.get('phrase')} : {r.get('texte')}" for r in remarques))
    # (12/12, Mongols r2 : un modèle a répondu un JSON illisible et toute la réécriture était perdue) : 3 essais, en
    # écartant chaque fois le fournisseur qui a raté
    exclure, nouveau, erreur = [], None, ""
    # (17/12, Rome et Yellowstone : « réécriture impossible (temps écoulé) » — la relecture et le lecteur avaient mangé tout le
    # budget ; Yellowstone gardait un texte noté 4/10) : la réécriture demandée a toujours ses propres minutes
    import time
    from . import ia as _ia
    if _ia.ECHEANCE:
        _ia.ECHEANCE = max(_ia.ECHEANCE, time.time() + REECRITURE_S)
    for _ in range(3):
        # (21/12, Rome empire : un 1er essai très lent mangeait les 8 min, les 2 suivants partaient « temps écoulé ») :
        # chaque essai a au moins 5 minutes à lui
        if _ia.ECHEANCE:
            _ia.ECHEANCE = max(_ia.ECHEANCE, time.time() + ESSAI_REECRITURE_S)
        try:
            d, qui = ia.demander_json(consigne(format_, script.get("_dossier")) + CONSIGNE_REECRIRE, texte, temperature=0.4, max_tokens=12000,
                                      journal=journal, grand=True, seulement_grands=True, exclure=tuple(exclure))
            d["famille"] = script.get("famille")
            if script.get("_dossier"):
                d["_dossier"] = script["_dossier"]
            nouveau = normaliser(_completer(d, format_), sujet, format_, qui, lambda *a: None)
            break
        except Exception as e:
            erreur = str(e)
            # (20/12, Rome empire) seul le MODÈLE qui a raté est écarté (avant : tout son fournisseur, et au 3e essai plus
            # aucune IA) ; chaque essai raté est écrit au journal
            qui_rate = modele_rate(erreur)
            if qui_rate and qui_rate not in exclure:
                exclure.append(qui_rate)
            journal(f"  ✍️ essai de réécriture raté : {re.sub(r'\s+', ' ', erreur)[:220]}")
    if nouveau is None:
        journal(f"  ✍️ réécriture impossible ({erreur[:400]}) : version précédente gardée")
        return None
    # (24/12, Pompéi 3 : 100/100 pour un texte jamais relu) une réécriture ne garde NI l'avis du vérificateur NI celui du lecteur
    nouveau["_recit"] = {k: v for k, v in (script.get("_recit") or {}).items() if k not in ("verifie_par", "lecture")}
    if script.get("_squelette"):
        nouveau["_squelette"] = script["_squelette"]
    from . import plan as PL
    PL.imposer(nouveau, journal)
    journal(f"  ✍️ texte entier réécrit par {qui} ({len(remarques)} remarque(s) prises en compte)")
    return nouveau


def _dates(script, sujet, journal):
    """Dates vérifiées dans Wikidata (naissances, morts, fondations…) avant chaque relecture."""
    from . import wikidata
    try:
        wikidata.verifier(script, sujet, journal)
    except Exception as e:  # Wikidata injoignable : la relecture des IA continue
        journal(f"  📅 Wikidata indisponible : {str(e)[:120]}")


FAUTES_GRAVES = ("faux", "ordre", "cassee", "redite", "source", "invente", "absurde")


def _avec_phrase(script, faits):
    """Les fautes signalées, avec le TEXTE de leur phrase (son numéro change quand une autre phrase est ajoutée ou retirée)."""
    ph = script.get("phrases") or []
    return [dict(f, texte=ph[int(f["phrase"])].get("ecrit")) for f in faits or []
            if str(f.get("phrase")).isdigit() and int(f["phrase"]) < len(ph)]


def ameliorer(script, sujet, articles, format_, journal=print, tours=None, budget_s=None):
    """Vérifier → réécrire en entier → lire, jusqu'à ce que tout soit juste (TOURS au plus). Renvoie le meilleur texte."""
    from . import ia
    import time
    ancienne = ia.ECHEANCE
    if budget_s:                    # (16/12, Rome) le budget vaut pour CHAQUE question posée aux IA, pas seulement entre deux tours
        ia.ECHEANCE = time.time() + budget_s + 60
    try:
        return _ameliorer(script, sujet, articles, format_, journal, tours, budget_s)
    finally:
        ia.ECHEANCE = ancienne


def _ameliorer(script, sujet, articles, format_, journal=print, tours=None, budget_s=None):
    from . import chronologie as CH, faits as FT, style_recit as SR
    import time
    meilleur, meilleur_score, debut = script, None, time.time()
    # (22/12) la marque n'était JAMAIS effacée : après UNE réécriture manquée, le « nouvel essai » de principal.texte_niche ne
    # pouvait plus réussir, même avec un texte parfaitement réécrit → création arrêtée « faute d'IA » (Rome empire, 20-21/12)
    (script.get("_recit") or {}).pop("reecriture_manquee", None)
    for tour in range(tours or TOURS):
        if budget_s and tour and time.time() - debut > budget_s:
            journal(f"  ⏱️ mode rapide : {budget_s // 60} min de relecture atteintes, la meilleure version est gardée")
            break
        _dates(script, sujet, journal)
        style = SR.problemes(script)
        regles = CH.problemes(script, articles, format_) + FT.problemes(script) + style
        qui_verif, faits, lecture = examiner(script, articles, journal)
        script.setdefault("_recit", {})["verifie_par"] = qui_verif
        if lecture and lecture.get("accroche_nouvelle"):
            changer_accroche(script, lecture.pop("accroche_nouvelle"), journal)
        script.setdefault("_recit", {})["lecture"] = lecture
        script["_fautes"] = _avec_phrase(script, faits)
        note = (lecture or {}).get("note")
        graves = [p for p in regles if p["grave"]] + [f for f in faits if f["type"] in FAUTES_GRAVES]
        score = (len(graves), 0.5 * len(style) - (note or 0))
        if meilleur_score is None or score < meilleur_score:
            meilleur, meilleur_score = script, score
        script["_recit"].setdefault("tours", []).append(dict(regles=len(regles), fautes=len(faits), note=note))
        # (26/12) mots savants, idée redite, moule déjà entendu : une réécriture au 1er tour, jamais une boucle
        a_lisser = tour == 0 and (tours or TOURS) > 1 and (len(style) >= 2 or any(p["code"] == "desaccord" for p in style))
        if not graves and (note is None or note >= NOTE_MIN) and qui_verif and not a_lisser:
            journal(f"  ✅ récit juste et agréable (tour {tour + 1}, note {note if note is not None else '?'}/10)")
            script["verifie"] = True
            return script
        if not graves and not qui_verif and (note is None or note >= NOTE_MIN):
            break                                    # rien à réécrire, mais personne n'a vérifié : marqué plus bas
        remarques = ([dict(phrase=p["phrase"], texte=p["texte"]) for p in regles] +
                     [dict(phrase=f["phrase"], texte=f"{f['type']} : {f['explication']} {('→ ' + f['piste']) if f['piste'] else ''}") for f in faits] +
                     [dict(phrase=r["phrase"], texte=f"lecteur : {r['remarque']}") for r in (lecture or {}).get("remarques") or []])
        if tour and tour == (tours or TOURS) - 1 and not graves and qui_verif and lecture:
            # (22/12, n° 8) dernier tour, plus aucune faute, seulement une note un peu basse : une réécriture de plus partirait
            # sans être relue par personne (et peut casser un texte juste) → on garde le texte vérifié
            journal(f"  ✅ récit juste (tour {tour + 1}, note {note if note is not None else '?'}/10) : gardé, plus de réécriture")
            script["verifie"] = True
            return script
        journal(f"  ✍️ tour {tour + 1} : {len(regles)} règle(s), {len(faits)} faute(s), note {note if note is not None else '?'}/10 → réécriture")
        nouveau = reecrire(script, sujet, articles, remarques, format_, journal)
        if nouveau is None:
            script.setdefault("_recit", {})["reecriture_manquee"] = True    # (20/12, porte 1) jamais un texte non corrigé
            break
        choisie = script.get("_accroche_choisie")       # (25/12, Cannes : la réécriture avait remplacé l'accroche choisie par une plus faible)
        if choisie and not any(r["phrase"] == 0 for r in remarques) and nouveau.get("phrases"):
            nouveau["phrases"][0].update(ecrit=choisie, voix=choisie)
            nouveau["_accroche_choisie"] = choisie
        script = nouveau
    # dernier tour : la dernière version est jugée elle aussi, la meilleure est gardée
    _dates(script, sujet, journal)
    regles = CH.problemes(script, articles, format_) + FT.problemes(script)
    relu, faits = (script.get("_recit") or {}).get("verifie_par"), script.get("_fautes") or []
    if script is not meilleur and not relu:          # (24/12) réécrite au dernier tour : personne ne l'a encore lue
        relu, faits, lecture = examiner(script, articles, journal)
        script["_recit"].update(verifie_par=relu, lecture=lecture)
        script["_fautes"] = _avec_phrase(script, faits)
    score = (len([p for p in regles if p["grave"]]) + len([f for f in faits if f["type"] in FAUTES_GRAVES]),
             0.5 * len(SR.problemes(script)) - (((script.get("_recit") or {}).get("lecture") or {}).get("note") or 0))
    if meilleur_score is not None and meilleur_score < score:
        journal("  ↩️ la version précédente était meilleure : elle est gardée")
        script = meilleur
    if not (script.get("_recit") or {}).get("verifie_par"):
        script["verifie"] = False                    # règle texte_non_verifie (regles.py)
        journal("  ⚠️ faits jamais vérifiés par une 2e IA : vidéo « à vérifier »")
    else:
        script["verifie"] = True
    return script


def chapitres_du_script(script):
    """Titre du chapitre de chaque phrase (pour l'horloge et la frise)."""
    ch = script.get("chapitres") or PLANS.get(script.get("format"), PLANS["histoire"])
    return [ch[min(len(ch), max(1, int(p.get("temps") or 1))) - 1] for p in script.get("phrases") or []]


def annee_de(p):
    """Année d'une phrase : celle donnée par l'IA, sinon la 1re dite."""
    from .histoire import annees_dites, siecle_dit
    a = annees_dites(p.get("ecrit"))
    # (23/12, Pompéi : « Au VIe s. av. J.-C., les Étrusques… » raconté en pleine éruption de 79) un siècle dit range la phrase
    s = None if a else siecle_dit(p.get("ecrit"))
    if s and not (isinstance(p.get("annee"), int) and s[0] <= p["annee"] <= s[1]):
        return (s[0] + s[1]) // 2
    if isinstance(p.get("annee"), int):
        return p["annee"]
    return a[0] if a else None


def complet(script):
    """(20/12, porte 1 : Chute de Rome, Yellowstone, Rome empire — « lecteur indisponible », « réécriture impossible » : un
    texte écrit par un petit modèle partait tel quel) le récit a été VÉRIFIÉ par une 2e IA, LU par le lecteur, et chaque
    réécriture demandée a bien été faite."""
    r = script.get("_recit") or {}
    return bool(r.get("verifie_par")) and (r.get("lecture") or {}).get("note") is not None and not r.get("reecriture_manquee")


def est_niche(format_):
    return format_ in PLANS

