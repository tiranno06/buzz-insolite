"""L'IA « réalisatrice » du nouveau style (demande de l'auteur du 26/11, d'après curioverse.actu et vudenhaut.fr).

Toutes les images de la vidéo sont FABRIQUÉES (cartes, gros chiffres, frises, reconstitutions 3D, étiquettes) : plus aucune
image ni vidéo d'un autre compte ou média, donc plus de « contenu non original » pour TikTok (nos vidéos restaient à 0 vue).

1. `storyboard(script, articles)` : l'IA lit le texte vérifié et choisit, pour chaque groupe de phrases, la scène à montrer ;
2. `valider(...)` : le robot contrôle tout ce qu'elle propose (types connus, chiffres présents dans le texte ou les articles,
   citations réelles, objets 3D de la bibliothèque, villes trouvées sur la carte) et remplace ce qui ne va pas par une scène
   sûre (chiffre ou mot-clé géant) ; aucune phrase n'est oubliée ;
3. `pour_rendu(...)` : quand la voix est faite, les numéros de phrases deviennent des secondes → storyboard pour
   robot/rendu/rendre.mjs (rendu image par image, 30 images par seconde).
"""
import json
import os
import re
import subprocess

from . import ia
from .commun import RACINE

BASES = ("carte", "3d", "photo", "fond", "explication", "plongee")                    # décors qui restent à l'écran (le moteur pose le reste par-dessus)
TYPES = ("suite", "carte", "chiffre", "frise", "citation", "barres", "3d", "question", "mot", "icone", "document", "calendrier", "personnes", "jauge",
         "echelle", "avant_apres", "courbe", "fond", "fiche", "motion", "explication", "plongee", "globe", "calque")
UNITES_FORTES = ("millions", "million", "milliards", "milliard", "mille", "%", "pour cent")
OBJETS_3D = ("voiture", "camion", "citerne", "bus", "moto", "avion", "helico", "bateau", "train", "batiment", "arbre", "personne",
             "muret", "mur", "cube_eau", "foule", "police", "pompiers", "ambulance", "batiment_officiel",
             # vrais modèles Kenney (CC0) depuis le 27/11
             "taxi", "camionnette", "tracteur", "bulldozer", "barriere_chantier", "cloture_chantier", "benne", "poteau", "panneau_stop", "panneau_danger", "portique", "lampadaire", "pile_pont", "gyrophare_chantier", "usine_batiment", "cheminee", "cuve", "chateau_eau", "eolienne", "panneaux_solaires", "fusee", "satellite", "chien", "chat", "loup", "renard", "cheval", "vache", "mouton", "cochon", "lama", "zebre", "aigle", "oiseau", "poussin", "poisson", "piranha", "baleine", "debris", "plot", "soldat", "vedette", "barque", "voilier", "conteneur", "tgv",
             "wagon_citerne", "palmier", "rocher", "maison", "immeuble", "gratte_ciel", "entrepot",
             "hopital", "banque", "magasin", "residence", "feu_tricolore", "panneau",
             "sur_mesure")                     # (04/12) objet FABRIQUÉ pièce par pièce (reconstitution.pieces_sures)
ACTIONS_3D = ("avancer", "heurter", "changer_voie", "tourner", "se_coucher", "bruler", "exploser", "tomber", "voler", "couler",
              "apparaitre", "disparaitre", "eteindre", "deverser", "freiner", "deraper", "tonneau", "effondrer", "arroser", "fuir",
              "inonder", "trembler", "tempete", "rejoindre", "emmener", "parler")
DECORS = ("autoroute", "route", "ville", "place", "usine", "foret", "mer", "port", "plage", "piste", "voie_ferree", "campagne", "studio", "stade", "montagne", "desert", "riviere", "aeroport", "gare", "tribunal", "interieur", "ferme", "espace")
COULEURS = ("orange", "rouge", "jaune", "bleu", "vert", "violet", "gris")

CONSIGNE = """Tu es le réalisateur d'une vidéo TikTok d'actualité où TOUT est fabriqué en animation, comme les chaînes
curioverse.actu et vudenhaut.fr : la Terre vue du ciel (carte satellite), petites reconstitutions 3D style maquette, avec
des chiffres et étiquettes posés PAR-DESSUS. AUCUNE photo ni vidéo réelle.
PRINCIPE : un DÉCOR reste toujours à l'écran et bouge en continu ("carte" ou "3d") ; les autres scènes (chiffre, icone,
document, calendrier, personnes, frise, barres, citation, mot) s'affichent PAR-DESSUS le dernier décor, qui continue derrière.
Donc : la 1re scène est un DÉCOR (la carte qui zoome sur le lieu, ou la reconstitution 3D) ; change de décor 1 à 3 fois dans
la vidéo (ex. carte du lieu → reconstitution 3D de l'événement → carte du bilan) ; entre deux décors, 1 à 3 encadrés.
Un événement physique (accident, incendie, crash, naufrage, déraillement, tempête sur une route) = une reconstitution "3d"
quand les articles décrivent ce qui s'est passé. Une alerte météo, un pays, une région = "carte" (avec "nuit": true si les
faits se passent la nuit : on voit alors les lumières des villes).
On te donne les phrases numérotées de la voix off (déjà vérifiées) et les faits des articles.
Découpe TOUTES les phrases en SCÈNES qui se suivent (CHAQUE numéro de phrase dans une scène, dans l'ordre, 1 ou 2 phrases par
scène, donc environ autant de scènes que de phrases divisées par 1,5 ;
change d'image souvent : une scène dure 3 à 8 secondes). Types de scènes :
- "carte" (DÉCOR) : {"zone": "france"|"europe"|"monde"|"usa", "nuit": false, "departements": [{"code": "39", "couleur": "orange", "etiquette": "JURA"}],
  "pays": [{"iso": "EGY", "couleur": "rouge", "etiquette": "ÉGYPTE"}], "lieux": ["Saint-Claude"], "effet": "pluie"|"neige"|"orage"|null,
  "fleche": {"de": "Brest", "vers": "Strasbourg"}} — pour situer l'événement, une alerte météo, un trajet ;
- "chiffre" : {"valeur": "31", "unite": "morts", "texte": "selon le ministère"} — UN chiffre clé tiré du texte ;
- "icone" : {"emoji": "🏥", "valeur": "HÔPITAL", "texte": "4 mots au plus"} — un pictogramme géant (UN emoji adapté) ;
- "document" : {"entete": "Décret des talibans", "titre": "PRÉNOMS INTERDITS", "tampon": "OFFICIEL", "texte": "..."} — une loi,
  un décret, un rapport, une plainte, un jugement ;
- "calendrier" : {"jour": "22", "mois": "NOVEMBRE", "annee": "2026", "texte": "..."} — une date clé ;
- "personnes" : {"total": 10, "colores": 3, "texte": "3 femmes sur 10"} — une proportion (« 1 sur 2 », « 3 sur 10 ») ;
- "mot" : {"valeur": "ARRÊTÉ", "emoji": "🚔", "texte": "..."} — 1 à 3 mots forts (2 fois AU PLUS par vidéo) ;
- "frise" : {"etapes": [{"heure": "18 h", "texte": "..."}]} — chronologie (3 étapes au plus) ;
- "citation" : {"texte": "phrase EXACTE prononcée, copiée des articles", "auteur": "qui l'a dite"} ;
- "barres" : {"barres": [{"texte": "Hier", "valeur": 9, "unite": "départements"}, {"texte": "Demain", "valeur": 60}]} ;
- "3d" (DÉCOR) : reconstitution d'un accident ou d'un événement décrit PRÉCISÉMENT par les articles (sinon n'en fais pas) :
  {"decor": "autoroute"|"route"|"ville"|"mer"|"port"|"piste"|"voie_ferree"|"campagne", "moment": "jour"|"soir"|"nuit",
   "objets": [{"id": "camion", "type": "citerne", "voie": 2, "position": 0, "couleur": "#ffffff"}],
   "actions": [{"objet": "camion", "faire": "avancer", "phrase": 3, "duree": 3, "vers_position": 60},
               {"objet": "voiture", "faire": "heurter", "cible": "camion", "phrase": 4, "duree": 1.5},
               {"objet": "camion", "faire": "se_coucher", "phrase": 5}, {"objet": "camion", "faire": "bruler", "phrase": 6}],
   "reperes": [{"objet": "voiture", "texte": "une voiture", "phrase": 4}]}
  types d'objets : voiture, camion, citerne, bus, moto, avion, helico, bateau, train, batiment, arbre, personne, muret, mur,
  foule ({"nombre": 60}), police, pompiers, ambulance, batiment_officiel (ministère, parlement, tribunal), taxi,
  camionnette, tracteur, debris (morceaux après un choc), plot (cône de chantier), soldat, vedette, barque, voilier,
  conteneur, tgv, wagon_citerne, palmier, rocher, maison, immeuble, gratte_ciel ;
  décor "place" = grande place de ville : pour une MANIFESTATION, un rassemblement, une intervention de police, un procès
  (foule + police + batiment_officiel), en illustration ;
  actions : avancer, heurter, changer_voie, tourner, se_coucher, bruler, exploser, tomber, voler, couler, apparaitre, disparaitre ;
  "voie" = numéro de voie (1 à 6), "position" = mètres le long de la route ; "phrase" = numéro de la phrase où l'action commence ;
- "echelle" : {"valeur": "990", "nom": "le volcan", "emoji": "🌋", "reference": "tour_eiffel", "texte": "..."} — pour se
  rendre compte d'une TAILLE, d'un POIDS, d'une SURFACE ou d'une VITESSE dite dans le texte : deux colonnes côte à côte ;
  "reference" PARMI : {REFS} ; "valeur" = la valeur du sujet DANS L'UNITÉ de la référence ;
- "avant_apres" : {"avant": "Ticket à 2,10 €", "apres": "Ticket à 2,50 €", "texte": "..."} — une décision, une loi, un prix,
  des travaux : ce qui était, puis ce qui change (8 mots au plus chacun) ;
- "courbe" : {"points": [["2020", 12], ["2022", 30], ["2024", 45]], "unite": "€", "texte": "..."} — une évolution dans le
  temps (2 à 8 points, tous dans le texte ou les articles) ;
- "question" : {"texte": "la question finale"} — OBLIGATOIRE pour la dernière phrase.
Les DÉCORS doivent occuper la moitié de la vidéo au moins (les encadrés sont des moments courts, pas l'essentiel).
"icone" / "mot" : "valeur" = 1 ou 2 NOMS (jamais un verbe, jamais « d'… » ni « le … ») ; chaque emoji UNE fois par vidéo.
VARIE les scènes (au moins 5 types différents) comme une vraie infographie animée ; un "texte" sous un visuel fait 8 mots
au plus (les sous-titres disent déjà tout). "chiffre" : "unite" reprend EXACTEMENT les mots après le nombre dans la phrase
(« 21,7 millions » → valeur "21,7", unite "millions"). Un "emoji" peut s'ajouter à "chiffre" et "mot".
Chaque scène peut avoir "etiquettes": ["SELON LE PARQUET"] (1 ou 2 étiquettes courtes en MAJUSCULES : qui le dit, le moment).
N'invente RIEN : chiffres, lieux, heures, citations et déroulé viennent du texte ou des articles.
Donne aussi : "titre" (le titre affiché en haut, 45 signes au plus, le mot le plus fort entre **astérisques**), "lieu_date"
(ex. "LE CAIRE · MERCREDI SOIR"), "source" (ex. "Source : parquet égyptien, ministère de la Santé"), et "cles" : pour chaque
numéro de phrase, 1 ou 2 mots importants à surligner dans les sous-titres (copiés tels quels de la phrase).
Réponds uniquement en JSON : {"titre": "", "lieu_date": "", "source": "", "cles": {"0": ["mot"]}, "scenes": [{"phrases": [0, 1], "type": "carte", ...}]}"""


def _refs_texte():
    from .familles import REFERENCES
    return ", ".join(f"{k} ({v['valeur']} {v['unite']})" for k, v in REFERENCES.items())


CONSIGNE = CONSIGNE.replace("{REFS}", _refs_texte())


def _texte_articles(articles):
    return " ".join(f"{a.get('titre', '')} {a.get('texte') or ''}" for a in articles or [])


def _chiffres(t):
    return {c.replace(" ", "").replace(",", ".") for c in re.findall(r"\d[\d  ]*(?:[.,]\d+)?", t or "")}


def storyboard(script, articles, journal=print):
    phrases = "\n".join(f"{i}. {p['ecrit']}" for i, p in enumerate(script["phrases"]))
    faits = _texte_articles(articles)[:9000]
    d, qui = ia.demander_json(CONSIGNE, f"TITRE DU SUJET : {script.get('titre', '')}\nLIEU : {script.get('lieu', '')}\n\nPHRASES :\n{phrases}"
                              f"\n\nARTICLES :\n{faits}", temperature=0.4, max_tokens=5000, journal=journal)
    journal(f"  réalisation proposée par {qui} : {len(d.get('scenes') or [])} scène(s)")
    return d


def _unite_du_texte(valeur, phrase, unite):
    """« 21,7 millions de femmes » : l'unité « millions » ne doit jamais disparaître (vidéo Afghanistan du 27/11 : « 21,70 »)."""
    m = re.search(re.escape(valeur.strip()).replace(r"\,", "[.,]").replace(r"\.", "[.,]") + r"\s+([A-Za-zÀ-ÿ%]+)", phrase or "")
    suivant = (m.group(1) if m else "").lower()
    if suivant in UNITES_FORTES and suivant not in unite.lower():
        return f"{suivant} {unite}".strip()
    return unite


def _lieu(nom, cache):
    from . import carte
    if nom not in cache:
        try:
            cache[nom] = carte.trouver_lieu(nom)
        except Exception:
            cache[nom] = None
    return cache[nom]


def _secours(script, i, j):
    """Scène sûre pour les phrases i..j : le 1er chiffre dit, sinon 1 à 3 mots forts de la phrase."""
    t = " ".join(p["ecrit"] for p in script["phrases"][i:j + 1])
    mois = "janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre"
    m = next((x for x in re.finditer(r"(\d[\d  ]*(?:[.,]\d+)?)\s*(%|mm|km/h|km|kg|m|°C|°|ans|morts|blessés|euros|€|dollars|millions|milliards|personnes|habitants)?", t)
              if not re.match(rf"\s*(?:{mois}|h\b)", t[x.end(1):]) and not (re.fullmatch(r"(19|20)\d\d", x.group(1).strip()) and not x.group(2))), None)
    if m:
        reste = t[m.end():].strip(" ,.").split()
        return dict(type="chiffre", valeur=m.group(1).strip(), unite=m.group(2) or (reste[0] if reste and len(reste[0]) < 12 else ""),
                    texte="")
    tous = re.findall(r"[A-Za-zÀ-ÿ'-]{3,}", t)
    # d'abord les noms propres et sigles (NBC, Instagram, Mario), sinon le plus long mot qui n'est pas un verbe conjugué
    propres = [w for k, w in enumerate(tous) if (w.isupper() and len(w) >= 2) or (k and w[0].isupper())]
    noms = sorted([w for w in tous if len(w) >= 5 and w.lower() not in MOTS_VIDES
                   and not re.search(r"(era|erait|ait|aient|ent|ons|ez|ra|é|és|ée|ées)$", w.lower())], key=len, reverse=True)
    mots = (propres or noms)[:2]
    bas = t.lower()
    emoji = next((e for cles, e in PICTOS if any(re.search(r"(?<![a-zà-ÿ])" + re.escape(c.strip()), bas) for c in cles)), "📰")
    return dict(type="icone", emoji=emoji, valeur=(mots[0] if mots else "").upper(), texte="")


PICTOS = [(("volcan", "supervolcan", "éruption", "magma", "caldeira", "lave"), "🌋"), (("capteur", "surveill", "sismograph"), "📡"),
          (("geyser", "fumerolle", "vapeur"), "♨️"), (("récolte", "agricol", "famine", "culture"), "🌾"),
          (("température", "refroid", "réchauff", "climat"), "🌡️"), (("séisme", "tremblement"), "📳"), (("police", "gendarm", "arrestation", "arrêté par", "arrêtée par", "arrêtés par", "interpell"), "🚔"), (("hôpital", "médec", "santé", "malade", "soin"), "🏥"),
          (("tribunal", "juge", "procès", "condamn", "justice"), "⚖️"), (("pluie", "orage", "inond"), "🌧️"), (("vent", "tempête", "rafale"), "💨"), (("défilé", "parade", "fête", "ballon"), "🎈"), (("neige", "froid", "gel"), "❄️"),
          (("feu", "incendie", "brûl", "flamme"), "🔥"), (("voiture", "route", "accident", "camion"), "🚗"), (("avion", "vol ", "aéroport"), "✈️"),
          (("bateau", "navire", "mer ", "cargo"), "🚢"), (("argent", "euro", "prix", "dollar", "coût"), "💶"), (("école", "élève", "université", "étud"), "🎓"),
          (("femme", "fille"), "👩"), (("enfant", "bébé"), "👶"), (("loi", "décret", "règle", "interdi"), "📜"), (("téléphone", "message", "réseau"), "📱"),
          (("jeu vidéo", "jeux vidéo", "console", "gta"), "🎮"), (("animal", "chien", "chat"), "🐾"), (("guerre", "armée", "soldat", "militaire"), "🪖"),
          (("vote", "élection", "président", "gouvernement"), "🏛️"), (("question", "et toi"), "💬")]


MOTS_VIDES = {"dans", "pour", "avec", "sans", "cette", "comme", "mais", "plus", "très", "tout", "tous", "leur", "elle", "elles",
              "ils", "sont", "était", "être", "avoir", "fait", "aussi", "alors", "encore", "depuis", "quand", "après", "avant"}


def valider(d, script, articles, journal=print):
    """Storyboard propre : toutes les phrases couvertes, dans l'ordre ; ce qui est douteux est remplacé par une scène sûre."""
    n = len(script["phrases"])
    bas = _texte_articles(articles).lower()
    dits = " ".join(p["ecrit"] for p in script["phrases"])
    connus = _chiffres(dits) | _chiffres(bas)
    cache, scenes, couvertes = {}, [], 0
    for sc in d.get("scenes") or []:
        if not isinstance(sc, dict):
            continue
        ph = sorted({int(x) for x in sc.get("phrases") or [] if str(x).lstrip("-").isdigit() and 0 <= int(x) < n})
        ph = [x for x in ph if x >= couvertes]
        if not ph:
            continue
        i, j = couvertes, max(ph)                       # rien n'est sauté : les phrases oubliées vont dans cette scène
        if j - i > 3:                                   # scène trop longue : coupée
            j = i + 2
        sc = dict(sc, phrases=list(range(i, j + 1)))
        t = sc.get("type")
        raison = None
        # (04/12, vidéo Nvidia : « 14 décembre, délai pour répondre aux sénateurs » affiché alors que la voix disait
        # « vendredi », « nouveaux_postes ») : un chiffre ou une date à l'écran est DIT pendant que l'encadré est là
        from .coherence import en_chiffres
        dit_ici = " ".join(script["phrases"][x]["ecrit"] for x in sc["phrases"])
        for cle in ("unite", "valeur", "texte", "jour", "mois"):
            if isinstance(sc.get(cle), str):
                sc[cle] = re.sub(r"\s{2,}", " ", sc[cle].replace("_", " ")).strip()
        if t not in TYPES:
            raison = f"type inconnu « {t} »"
        elif t == "jauge" and not (_chiffres(str(sc.get("valeur"))) <= connus and _chiffres(str(sc.get("valeur")))):
            raison = f"vitesse « {sc.get('valeur')} » absente du texte et des articles"
        elif t in ("chiffre",) and not (_chiffres(str(sc.get("valeur"))) <= connus and _chiffres(str(sc.get("valeur")))):
            raison = f"chiffre « {sc.get('valeur')} » absent du texte et des articles"
        elif t in ("chiffre", "jauge") and not _chiffres(str(sc.get("valeur"))) <= _chiffres(en_chiffres(dit_ici)):
            raison = f"chiffre « {sc.get('valeur')} » jamais dit pendant l'encadré"
        elif t == "calendrier" and not _chiffres(str(sc.get("jour"))) <= _chiffres(dit_ici):
            raison = f"date « {sc.get('jour')} {sc.get('mois', '')} » jamais dite pendant l'encadré"
        elif t == "fiche":
            fiches = [f for f in sc.get("fiches") or [] if isinstance(f, dict) and str(f.get("nom") or "").strip()
                      and str(f["nom"]).split()[-1].lower() in dit_ici.lower()][:3]
            sc["fiches"] = [dict(nom=str(f["nom"])[:40], qui=str(f.get("qui") or "")[:90], emoji=str(f.get("emoji") or "👤")[:8])
                            for f in fiches]
            if not sc["fiches"]:
                raison = "fiche : personne ou mot jamais cité dans la phrase"
        elif t == "citation" and (len(str(sc.get("texte") or "")) < 8 or str(sc.get("texte")).lower().strip(" «»\"") not in bas):
            raison = "citation introuvable dans les articles"
        elif t == "barres" and not all(_chiffres(str(b.get("valeur"))) <= connus for b in sc.get("barres") or [{}]):
            raison = "barres : chiffre inventé"
        elif t == "echelle":                            # la référence vient du robot (familles.REFERENCES), jamais de l'IA
            from . import familles
            ref = familles.REFERENCES.get(str(sc.get("reference") or ""))
            if not (_chiffres(str(sc.get("valeur"))) and _chiffres(str(sc.get("valeur"))) <= connus):
                raison = f"échelle : « {sc.get('valeur')} » absent du texte et des articles"
            elif not ref:
                raison = f"échelle : référence inconnue « {sc.get('reference')} »"
            else:
                sc.update(ref_nom=ref["nom"], ref_valeur=ref["valeur"], ref_emoji=ref["emoji"], unite=ref["unite"])
                v = float(str(sc["valeur"]).replace(",", ".").replace(" ", "").rstrip(".") or 0) if re.match(r"^[\d\s.,]+$", str(sc["valeur"])) else 0
                if v and ref["valeur"]:
                    k = v / ref["valeur"]
                    sc["rapport"] = f"× {k:.0f}" if k >= 1.5 else (f"÷ {1 / k:.0f}" if 0 < k <= 0.67 else "")
        elif t == "avant_apres" and not (str(sc.get("avant") or "").strip() and str(sc.get("apres") or "").strip()):
            raison = "avant / après incomplet"
        elif t == "avant_apres" and not (_chiffres(f"{sc.get('avant')} {sc.get('apres')}") <= connus):
            raison = "avant / après : chiffre inventé"
        elif t == "courbe" and not (len(sc.get("points") or []) >= 2 and all(
                isinstance(q, (list, tuple)) and len(q) >= 2 and _chiffres(str(q[1])) and _chiffres(str(q[1])) <= connus
                for q in sc.get("points") or [])):
            raison = "courbe : points absents ou inventés"
        elif t == "3d":
            # (04/12, reconstitution INTÉGRALE : « tout l'événement, chaque élément ») 24 objets et 40 actions au plus
            from .reconstitution import pieces_sures
            sc["objets"] = [o for o in sc.get("objets") or [] if isinstance(o, dict) and o.get("type") in OBJETS_3D and o.get("id")][:24]
            for o in sc["objets"]:
                if o["type"] == "sur_mesure":
                    o["pieces"] = pieces_sures(o.get("pieces"))
            sc["objets"] = [o for o in sc["objets"] if o["type"] != "sur_mesure" or o["pieces"]]
            ids = {o["id"] for o in sc["objets"]}
            sc["actions"] = [a for a in sc.get("actions") or [] if isinstance(a, dict) and a.get("faire") in ACTIONS_3D
                             and a.get("objet") in ids and (a.get("faire") not in ("heurter", "rejoindre", "emmener")
                                                            or a.get("cible") in ids - {a.get("objet")})][:40]
            sc["decor"] = sc.get("decor") if sc.get("decor") in DECORS else "route"
            if not sc["objets"]:
                raison = "reconstitution sans objet"
        elif t == "carte":
            for cle in ("departements", "pays"):
                sc[cle] = [x if isinstance(x, dict) else {"code" if cle == "departements" else "iso": x} for x in sc.get(cle) or []][:12]
                for x in sc[cle]:
                    x["couleur"] = x.get("couleur") if x.get("couleur") in COULEURS else None
            points = []
            for nom in [x if isinstance(x, str) else (x or {}).get("nom", "") for x in sc.get("lieux") or []][:5]:
                # « Middletown, Iowa » : la ville doit être dans le texte, mais on cherche le nom COMPLET (vidéo de l'Iowa du
                # 27/11 : « Middletown » seul → une autre Middletown, dans le nord-est des États-Unis)
                court = nom.split(",")[0].strip()
                # (29/11, r10 : « Le Caire » absent de « … du Caire » → aucune épingle) le nom est cherché sans son article
                sans_article = re.sub(r"^(?:le|la|les|l['’])\s*", "", court, flags=re.I)
                if court and sans_article.lower() in (dits + " " + bas).lower():
                    l = (_lieu(nom, cache) if court != nom else None) or _lieu(court, cache)
                    if l:
                        points.append(dict(nom=court, lat=l["lat"], lon=l["lon"]))
            sc["points"] = points
            f = sc.get("fleche") or {}
            if isinstance(f, dict) and f.get("de") and f.get("vers"):
                a, b = _lieu(str(f["de"]), cache), _lieu(str(f["vers"]), cache)
                sc["fleches"] = [dict(de=[a["lat"], a["lon"]], vers=[b["lat"], b["lon"]])] if a and b else []
            if not sc["points"]:
                # (04/12, vidéo Nvidia : « Washington D.C. » absent tel quel des articles → pays colorés, AUCUNE épingle, la
                # Terre entière 3 fois) : l'épingle du lieu de la vidéo, même quand un pays est coloré
                l = None
                for nom in ([str(script.get("lieu")).strip(), str(script.get("lieu")).split(",")[0].strip()] if script.get("lieu") else []):
                    l = l or _lieu(nom, cache)
                if l:
                    sc["points"] = [dict(nom=str(script["lieu"]).split(",")[0].strip()[:30], lat=l["lat"], lon=l["lon"])]
                elif not (sc["departements"] or sc["pays"]):
                    raison = "carte sans lieu trouvé"
            if sc.get("effet") not in ("pluie", "neige", "orage"):
                sc["effet"] = None
        elif t in ("calendrier",) and not str(sc.get("jour") or "").strip().isdigit():
            raison = "calendrier sans jour"
        elif t == "calendrier" and not (_chiffres(str(sc.get("jour"))) <= connus):
            raison = "date absente du texte et des articles"
        elif t == "personnes":
            try:
                sc["total"], sc["colores"] = max(2, min(20, int(sc.get("total")))), max(0, min(20, int(sc.get("colores"))))
                sc["colores"] = min(sc["colores"], sc["total"])
            except (TypeError, ValueError):
                raison = "proportion illisible"
        elif t == "icone" and not str(sc.get("emoji") or "").strip():
            raison = "pictogramme sans emoji"
        if t in ("icone", "mot") and re.match(r"(?i)^(d'|l'|de |du |des |le |la |les |un |une |à |au |et )", str(sc.get("valeur") or "")):
            if t == "icone":
                sc["valeur"] = ""                        # « D'ALIMENTER » (27/11) : le pictogramme seul vaut mieux
            else:
                raison = "mot mal choisi"
        if not raison and t == "chiffre":                # unité reprise du texte : « 21,7 » + « millions »
            sc["unite"] = _unite_du_texte(str(sc.get("valeur")), " ".join(script["phrases"][x]["ecrit"] for x in sc["phrases"]),
                                          str(sc.get("unite") or ""))
        for cle in ("emoji", "ref_emoji"):              # 📅 de la police Noto affiche « July 17 » en anglais (28/11)
            if isinstance(sc.get(cle), str):
                sc[cle] = sc[cle].replace("📅", "🗓️").replace("📆", "🗓️")
        for cle, n_ in (("texte", 60), ("valeur", 24), ("titre", 40), ("entete", 40), ("tampon", 14), ("emoji", 8),
                        ("avant", 70), ("apres", 70), ("nom", 18)):
            if isinstance(sc.get(cle), str) and len(sc[cle]) > n_:
                from .affichage import couper_au_mot
                sc[cle] = couper_au_mot(sc[cle], n_) + ("…" if cle == "texte" else "")
        if not raison and t == "mot" and sum(1 for x in scenes if x["type"] == "mot") >= 2:
            raison = "déjà 2 mots seuls"
        if raison:
            journal(f"  réalisation, phrases {i}-{j} : {raison} → scène de secours")
            for x in range(i, j + 1):                    # une scène sûre par phrase
                scenes.append(dict(_secours(script, x, x), phrases=[x], etiquettes=sc.get("etiquettes") if x == i else None))
            couvertes = j + 1
            continue
        scenes.append(sc)
        couvertes = j + 1
    while couvertes < n:                                # phrases restées sans scène : une scène sûre par phrase
        j = couvertes
        scenes.append(dict(_secours(script, couvertes, j), phrases=list(range(couvertes, j + 1))))
        couvertes = j + 1
    der = scenes[-1]                                    # la dernière phrase : toujours la question, seule
    if der["type"] != "question":
        if len(der["phrases"]) > 1:
            der["phrases"] = der["phrases"][:-1]
            scenes.append(dict(type="question", phrases=[n - 1]))
        else:
            der["type"] = "question"
    from .coherence import question_finale             # (29/11, r10 : 3 questions différentes) la carte reprend la question DITE
    scenes[-1]["texte"] = question_finale(script) or script.get("question") or script["phrases"][-1]["ecrit"]
    from .affichage import couper_au_mot                # (06/12, Nvidia r5 : « …après détournements de p ») au mot entier
    titre = couper_au_mot(d.get("titre") or script.get("titre") or "", 60)
    if titre.count("**") != 2:                          # (04/12 : « sur la **contrebandes ») une seule paire, sinon aucune
        titre = re.sub(r"\s{2,}", " ", titre.replace("*", "")).strip()
    if "**" not in titre:
        mots = titre.split()
        if mots:
            k = max(range(len(mots)), key=lambda x: (bool(re.search(r"\d", mots[x])), len(mots[x])))
            mots[k] = f"**{mots[k]}**"; titre = " ".join(mots)
    cles = {}
    for k, v in (d.get("cles") or {}).items():
        if str(k).isdigit() and int(k) < n:
            cles[int(k)] = [str(m) for m in (v if isinstance(v, list) else [v]) if str(m).lower() in script["phrases"][int(k)]["ecrit"].lower()][:2]
    lieu = None
    for nom in [str(script.get("lieu") or "").strip(), str(script.get("lieu") or "").split(",")[0].strip()]:   # nom COMPLET d'abord
        if nom and not lieu:
            l_ = _lieu(nom, cache)
            lieu = dict(nom=nom.split(",")[0].strip(), lat=l_["lat"], lon=l_["lon"]) if l_ else None
    nuit = any(sc.get("nuit") for sc in scenes if sc["type"] == "carte") or bool(
        re.search(r"\b(nuit|soir|soirée|minuit|nocturne)\b", " ".join(p["ecrit"] for p in script["phrases"][:4]).lower()))
    source = d.get("source") or ""                       # (04/12 : « ['Source : Congrès américain', 'MarketWatch'… » à l'écran)
    if isinstance(source, (list, tuple)):
        source = ", ".join(str(x).strip() for x in source if str(x).strip())
    source = re.sub(r"[\[\]'\"]", "", str(source)).strip()
    if source and not source.lower().startswith("source"):
        source = "Source : " + source
    return dict(titre=titre, lieu_date=_lieu_date(d.get("lieu_date")), source=source[:110].rsplit(",", 1)[0] if len(source) > 110 else source,
                cles=cles, scenes=scenes, lieu=lieu, nuit=nuit)


def _couvre(d, n):
    return len({int(x) for sc in d.get("scenes") or [] if isinstance(sc, dict) for x in sc.get("phrases") or []
                if str(x).isdigit() and int(x) < n})


def realiser(script, articles, journal=print):
    """Storyboard validé (l'IA, sinon uniquement des scènes sûres). L'IA qui oublie des phrases refait une fois (vidéo
    Macy's du 27/11 : 5 scènes pour 15 phrases)."""
    n = len(script["phrases"])
    try:
        d = storyboard(script, articles, journal)
        if _couvre(d, n) < 0.8 * n:
            journal(f"  réalisation : {_couvre(d, n)} phrase(s) sur {n} placées, l'IA recommence")
            d2 = storyboard(script, articles, journal)
            if _couvre(d2, n) > _couvre(d, n):
                d = d2
    except Exception as e:
        journal(f"  réalisation par l'IA impossible ({str(e)[:100]}) : scènes simples")
        d = {}
    return valider(d, script, articles, journal)


# ------------------------------------------------------------------ numéros de phrases → secondes (après la voix)
def _etiquette(script):
    """Nom de la chaîne (Réglages → Ma chaîne, « CURIEUSE TERRE »), ou « ACTUALITÉ » pour un drame (des morts, des victimes)."""
    from . import ecrire
    from .commun import reglages
    nom = str((reglages().get("chaine") or {}).get("nom") or "Curieuse Terre").upper()
    from . import niches                                 # (12/12) une vidéo d'histoire n'est jamais « ACTUALITÉ » (même avec des morts)
    if script.get("format") in niches.ETIQUETTES and not script.get("etiquette"):
        return niches.ETIQUETTES[script["format"]]
    e = ecrire.etiquette(script, nom)
    return e


def _voie_z(voie, voies=6):
    return round(-voies * 3.6 / 2 + (min(max(int(voie or 1), 1), voies) - 0.5) * 3.6, 2)


# un PLAN par étape de l'événement, comme un vrai montage (bonnequestion.tv, curioverse) : la caméra COUPE vers le bon
# angle juste avant chaque action, puis se rapproche doucement. Positions relatives à l'objet suivi (x, hauteur, z).
# (28/11, l'auteur : « pas vraiment trop rapprochés, un plan assez large sans être trop large ») : le choc est filmé en plan
# MOYEN, un peu plus haut, et la caméra s'approche à peine pendant le plan
PLANS = {"avancer": ([-16, 6, 18], [-11, 4.5, 13]), "heurter": ([-27, 11, 25], [-22, 9, 20]),
         "se_coucher": ([12, 7, 20], [8, 5, 15]), "deverser": ([-6, 24, 16], [-4, 18, 12]), "bruler": ([-28, 15, 30], [-20, 11, 23]),
         "exploser": ([-48, 26, 52], [-40, 22, 44]), "tomber": ([-34, 12, 32], [-24, 8, 24]), "couler": ([-30, 12, 30], [-22, 9, 22]),
         "secours": ([-30, 16, 30], [-22, 12, 22]), "large": ([-55, 42, 52], [-40, 32, 42]),
         # catastrophes (27/11) : de haut pour voir l'eau monter, la ville trembler, le vent dans les arbres
         "inonder": ([-46, 30, 46], [-36, 24, 38]), "trembler": ([-60, 34, 56], [-50, 28, 48]), "effondrer": ([-48, 26, 50], [-40, 22, 42]),
         "tempete": ([-40, 18, 40], [-32, 15, 32]), "fuir": ([-24, 10, 26], [-18, 8, 20]),
         "haut": ([-18, 62, 30], [-14, 54, 26])}                      # vu d'en haut, de loin (feu, secours, après)
# RÈGLES DES PLANS (27/11, l'auteur : « avant, nous avions un plan bien plus large ») : on SITUE d'abord la scène en plan
# large (3 s au moins), on ne se rapproche que pour le choc / l'explosion / la chute (2,2 s au plus, puis retour au large) ;
# feu, fuite, secours et après en plan large ou vu d'en haut ; jamais à moins de 15 m en dehors du moment fort.
PROCHES = ("heurter", "exploser", "tomber", "interieur")
LOINTAINS = ("bruler", "secours", "fuir", "arroser", "deverser")
OUVERTURE, DUREE_PROCHE, DISTANCE_MIN = 3.0, 3.5, 40.0
# (28/11, l'auteur après la r7 : « des micro-changements de plan complètement inutiles », « je ne veux plus de plan serré »)
# un plan dure 3,5 s au moins ; TOUT plan est au moins un plan MOYEN (40 m d'un véhicule, proportionnel pour un petit sujet)
DUREE_MIN_PLAN = 3.5
DUREE_MAX_PLAN = 8.0
COTES = ((1, 1), (-1, 1), (0.35, 1.25), (-1, 0.8))     # côtés successifs des plans larges (x, z) : devant, derrière, de face…
DISTANCE_MIN_PROCHE = 40.0                            # le moment fort aussi : plan moyen, jamais serré (28/11)
SECOURS_3D = ("police", "ambulance", "pompiers")
GRANDS = {"citerne": 1.7, "camion": 1.6, "bus": 1.6, "train": 2.2, "avion": 2.4, "bateau": 2.4, "batiment": 2.0, "immeuble": 2.4, "entrepot": 2.6,
          "foule": 2.0, "personne": 1.4, "baleine": 2.4}
# petits sujets filmés de plus près (28/11 : un chien à 25 m n'était qu'un point) ; la distance aux feux reste garantie par
# le moteur 3D (16 m d'un objet qui brûle)
PETITS = {"personne": 0.45, "chat": 0.25, "poussin": 0.25, "oiseau": 0.3, "poisson": 0.3, "piranha": 0.3, "chien": 0.35, "renard": 0.35,
          "mouton": 0.45, "cochon": 0.45, "loup": 0.45, "aigle": 0.5, "cheval": 0.6, "vache": 0.6, "zebre": 0.6, "lama": 0.6}


# angles choisis par le scénario (reconstitution.py) → plans de la bibliothèque
CADRES = {"large": "large", "cote": "heurter", "face": "se_coucher", "dessus": "deverser", "suivi": "avancer", "maquette": "maquette",
          "interieur": "interieur"}
PLANS_PLUS = {"maquette": ([-48, 52, 48], [-40, 44, 40]), "interieur": ([1.2, 2.1, 0], [1.2, 2.1, 0])}
# (30/11, CONSIGNE DE L'AUTEUR : « garder QUE des plans larges pour la reconstruction 3D ») : tout plan devient un plan large
# (large, vu d'en haut, ou les grands plans de catastrophe / maquette), choc, explosion et accroche compris ; les côtés
# changent d'un plan à l'autre (COTES) pour que la scène vive quand même
PLANS_LARGES_SEULEMENT = True
DEJA_LARGES = ("large", "haut", "maquette", "trembler", "inonder", "effondrer", "tempete", "exploser")


def plans_camera(actions, objets, principal, duree, cadres=None, dense=False, accroche=False, phrases_t=None, decor=None):
    """Découpage en plans : (début, action) → 2 points de caméra ; plan de 1,4 s au moins, sinon le suivant attend.
    `cadres` = [(début, angle du scénario, objet suivi)] : ces plans-là passent avant les plans automatiques."""
    types = {o["id"]: o.get("type") for o in objets}
    feux = {}
    for x in actions:
        if x["faire"] in ("bruler", "exploser"):
            feux[x["objet"]] = min(feux.get(x["objet"], 1e9), x["a"])
    if cadres:
        imposes = sorted((max(0.0, a - 0.1), CADRES.get(c, c), s) for a, c, s in cadres if c in CADRES or c in PLANS)
        # (28/11, Gizeh r8 : angle « de côté » demandé pour le bulldozer qui déblaie → plan de choc rapproché au milieu des
        # épaves) un plan rapproché n'est gardé que si un VRAI moment fort arrive à l'objet filmé à ce moment-là
        def fort_ici(a, suivi):
            return any(x["faire"] in ("heurter", "exploser", "tomber") and suivi in (x.get("objet"), x.get("cible"))
                       and abs(x["a"] - a) <= 3 for x in actions)
        imposes = [(a, "large" if c in PROCHES and not fort_ici(a, s) else c, s) for a, c, s in imposes]
        auto = [x for x in plans_camera(actions, objets, principal, duree)[::2] if all(abs(x["a"] - i[0]) > 1.4 for i in imposes)]
        coupes = sorted(imposes + [(x["a"], x["_cle"], x["suivre"]) for x in auto])
        return _cam(coupes, types, duree, dense, feux, principal, accroche, phrases_t, decor, actions)
    premier = min((x["a"] for x in actions), default=9.0)
    coupes, dernier = ([(0.0, "large", principal)], 0.0) if premier > 1.4 else ([], -9.0)
    force = {"exploser": 9, "heurter": 8, "tomber": 8, "couler": 7, "bruler": 6, "se_coucher": 5, "deverser": 4}
    # à moments presque égaux, le plus fort d'abord (le choc plutôt que le camion qui roule)
    for x in sorted(actions, key=lambda x: (round(x["a"] / 1.4), -force.get(x["faire"], 0), x["a"])):
        if str(x["objet"]).startswith("bouchon") and x["faire"] == "avancer":
            continue                                    # la file qui se forme se voit dans le plan large / du feu
        cle = "secours" if types.get(x["objet"]) in SECOURS_3D and x["faire"] == "avancer" else x["faire"]
        if cle not in PLANS:
            continue
        if str(x["objet"]).startswith("bouchon"):
            cle, suivre = "bruler", principal
        else:
            suivre = x.get("cible") if x["faire"] == "heurter" and x.get("cible") else x["objet"]
        debut = max(0.0, x["a"] - 0.35)
        if debut - dernier < 1.4 or (coupes and coupes[-1][1:] == (cle, suivre)):
            continue
        coupes.append((debut, cle, suivre)); dernier = debut
    coupes.sort(key=lambda c: c[0])
    return _cam(coupes, types, duree, dense, feux, principal, accroche, phrases_t, decor, actions)


def _plans_larges(coupes, principal, accroche=False):
    """Règles des plans : ouverture large, rapproché court sur le seul moment fort, le reste de loin."""
    k, out = 0, []
    for d, c, s_ in coupes:                              # feu, secours, fuite, après : large ou vu d'en haut, en alternance
        if c in LOINTAINS:
            c = ("large", "haut")[k % 2]; k += 1
        out.append((d, c, s_))
    if not accroche:                                     # (l'accroche, elle, est le moment fort lui-même)
        # le choc qui arrive dans les 3 premières secondes garde son rapproché (sinon on ne le voit jamais de près),
        # mais après au moins 1,2 s de plan large qui situe la scène
        proche = next((x for x in out if x[1] in PROCHES and x[0] < OUVERTURE), None)
        debut_proche = [(max(1.2, proche[0]), proche[1], proche[2])] if proche else []
        out = [(0.0, "large", principal)] + debut_proche + [x for x in out if x[0] >= max(OUVERTURE, debut_proche[0][0] + DUREE_PROCHE if debut_proche else 0)]
    plein = []
    for i, (d, c, s_) in enumerate(out):
        if plein and plein[-1][1:] == (c, s_):
            continue
        plein.append((d, c, s_))
        fin = out[i + 1][0] if i + 1 < len(out) else 1e9
        if c in PROCHES and fin - d > DUREE_PROCHE + 0.6:  # retour au plan large après le choc
            plein.append((round(d + DUREE_PROCHE, 2), "large", s_))
    return plein


def _plans_stables(coupes, principal, accroche=False):
    """(28/11) Pas de micro-plans : une coupure à moins de DUREE_MIN_PLAN de la précédente est retirée (le moment fort, lui,
    remplace le plan d'avant) ; jamais deux plans identiques de suite ; l'accroche est UN seul plan."""
    FORTS_ = ("heurter", "exploser", "tomber", "se_coucher", "couler", "effondrer")
    if accroche:
        fort = next((c for c in coupes if c[1] in FORTS_), None)
        return [(0.0, fort[1] if fort else "large", fort[2] if fort else principal)]
    out = []
    for d, c, s_ in sorted(coupes, key=lambda x: x[0]):
        if out and (c, s_) == out[-1][1:]:
            continue
        if out and d - out[-1][0] < DUREE_MIN_PLAN:
            if c in FORTS_ and out[-1][1] not in FORTS_ and (len(out) == 1 or d - out[-2][0] >= DUREE_MIN_PLAN):
                out[-1] = (d if len(out) > 1 else out[-1][0], c, s_)       # le moment fort prend la place du plan trop court
            continue
        out.append((d, c, s_))
    return out or [(0.0, "large", principal)]


LIEUX_FERMES = ("tribunal", "interieur")              # la caméra reste dans la pièce (pas de plan à 40 m)


def _combler(coupes, duree, phrases_t=None):
    """(29/11, Gizeh r10 : UN plan de 38 s — « jamais deux plans identiques de suite » retirait les plans larges successifs,
    pris pourtant de côtés différents) Dernière passe : aucun plan de plus de DUREE_MAX_PLAN ; on coupe au début d'une
    phrase quand c'est possible, sur un angle différent du précédent (large ↔ vu d'en haut), sur le même sujet."""
    out = []
    bornes = [c[0] for c in coupes[1:]] + [duree]
    for (d, c, s_), fin in zip(coupes, bornes):
        out.append((d, c, s_))
        prec, x = c, d
        while fin - x > DUREE_MAX_PLAN:
            cible = x + min(DUREE_MAX_PLAN, max(DUREE_MIN_PLAN, (fin - x) / 2))
            if phrases_t:                                  # sur la parole, si une phrase commence assez près
                p = min(phrases_t, key=lambda t: abs(t - cible))
                if x + DUREE_MIN_PLAN <= p <= min(x + DUREE_MAX_PLAN, fin - DUREE_MIN_PLAN) and abs(p - cible) < 2.5:
                    cible = p
            if fin - cible < DUREE_MIN_PLAN:
                break
            v = "haut" if prec != "haut" else "large"
            out.append((round(cible, 2), v, s_)); prec, x = v, cible
    return out


def _sur_la_parole(coupes, phrases_t, actions):
    """(28/11) Une coupure tombe au DÉBUT de la phrase la plus proche (à 4 s près), jamais au milieu d'un mot ; aucune coupure pendant
    un moment fort (choc, explosion, chute) sauf le plan de ce moment ; et toujours 3,5 s entre deux coupures."""
    forts = [float(a.get("a") or 0) + (float(a.get("d") or 1) if a["faire"] == "heurter" else 0)
             for a in actions or [] if a.get("faire") in ("heurter", "exploser", "tomber", "effondrer")]
    FORTS_ = ("heurter", "exploser", "tomber", "se_coucher", "couler", "effondrer")
    out = []
    for i, (d, c, s_) in enumerate(coupes):
        if i and phrases_t:
            proche = min(phrases_t, key=lambda x: abs(x - d))
            if abs(proche - d) <= 4.0 and c not in FORTS_:
                d = proche
        if i and c not in FORTS_ and any(f - 1.0 < d < f + 1.5 for f in forts):
            continue                                       # on ne coupe pas en plein choc
        if out and d - out[-1][0] < DUREE_MIN_PLAN:
            continue
        out.append((round(d, 2), c, s_))
    return out or coupes[:1]


def _cam(coupes, types, duree, dense=False, feux=None, principal=None, accroche=False, phrases_t=None, decor=None, actions=None):
    # un objet DÉJÀ en feu n'est jamais filmé de près (Gizeh, 27/11 : plans de la fin au ras du brasier, illisibles)
    feux = feux or {}
    coupes = [(d, "bruler" if c in ("avancer", "heurter", "se_coucher", "interieur", "deraper", "tonneau") and s in feux
               and feux[s] < d - 0.5 else c, s) for d, c, s in coupes]
    # (Gizeh r10, 28/11 : 9 s de route vide et sombre en suivant des « techniciens » de nuit) un personnage SECONDAIRE
    # (personne, foule, témoins) n'a jamais un plan pour lui seul : plan large sur le cœur de l'événement, où il apparaît ;
    # sauf si c'est lui le sujet principal (sauvetage, manifestation…)
    coupes = [(d, "large", principal) if principal and s != principal and types.get(s) in ("personne", "foule")
              and types.get(principal) not in ("personne", "foule") else (d, c, s) for d, c, s in coupes]
    if not coupes:                                      # jamais sans caméra (inondation du 27/11 : rendu planté)
        coupes = [(0.0, "large", principal or next(iter(types), None))]
    # on ne suit jamais une voiture de la circulation ni du bouchon (r7 : plan serré sur une petite voiture orange qui
    # traversait la route rouverte) : la caméra reste sur le cœur de l'événement ; plus de vue « intérieur » (plan serré)
    coeur = principal or coupes[0][2]
    coupes = [(d, "large" if c == "interieur" else c,
               coeur if str(s_).startswith(("bouchon", "circulation", "trafic")) else s_) for d, c, s_ in coupes]
    if PLANS_LARGES_SEULEMENT:                          # (30/11) que des plans larges : rapprochés → large / vu d'en haut
        coupes = [(d, c if c in DEJA_LARGES else ("haut" if c in ("deverser", "bruler") else "large"), s_) for d, c, s_ in coupes]
    coupes = _plans_larges(sorted(coupes, key=lambda c: c[0]), principal or coupes[0][2], accroche)
    if feux:                                            # une fois le feu pris, les plans larges restent centrés sur lui
        brasier = min(feux, key=feux.get)               # (Le Caire, 27/11 : plan large sur la police, feu hors de l'image)
        # (30/11, plans larges seulement) un plan large sur les secours ou un engin qui ARRIVE reste centré sur eux
        coupes = [(d, c, brasier if c in ("large", "haut") and d >= feux[brasier]
                   and types.get(s_) not in SECOURS_3D + ("bulldozer",) else s_) for d, c, s_ in coupes]
    # jamais plus de 6 s sur le même plan (Gizeh r2, 27/11 : 16 s figées) : on varie l'angle sur ce qu'on filmait
    variantes, plein, k = ("large", "haut", "large"), [], 0   # (large, vu d'en haut : jamais un rapproché de remplissage)
    for i, (d, c, s_) in enumerate(coupes):
        plein.append((d, c, s_))
        fin = coupes[i + 1][0] if i + 1 < len(coupes) else max(duree, d)
        x, prec = d + DUREE_MAX_PLAN, c
        while fin - x > DUREE_MIN_PLAN:                 # chaque plan de remplissage diffère du précédent (jamais 2 identiques)
            v = variantes[k % 3] if variantes[k % 3] != prec else variantes[(k + 1) % 3]
            if v == prec:
                v = "haut" if prec != "haut" else "large"
            plein.append((round(x, 2), v, s_)); prec = v; k += 1; x += DUREE_MAX_PLAN
    coupes = _plans_stables(plein, principal or coupes[0][2], accroche)
    if not accroche:
        coupes = _sur_la_parole(coupes, phrases_t, actions)
        coupes = _combler(coupes, duree, phrases_t)
    cam, n_large = [], 0
    for k, (debut, cle, suivre) in enumerate(coupes):
        fin = coupes[k + 1][0] - 0.04 if k + 1 < len(coupes) else max(debut + 1.5, duree)
        p0, p1 = PLANS.get(cle) or PLANS_PLUS[cle]
        e = 1.0 if cle == "interieur" else GRANDS.get(types.get(suivre), 1.0)   # un camion-citerne de 12 m : la caméra recule
        if cle != "interieur" and dense:       # usine, ville : on recule et on monte (sinon la caméra entre dans un hangar)
            e *= 1.4
        extra = dict(regard=[30, -0.6, 0]) if cle == "interieur" else {}          # de l'intérieur : on regarde la route devant
        petit = PETITS.get(types.get(suivre)) if cle != "interieur" else None
        if decor in LIEUX_FERMES:                       # salle de 60 × 40 m : on reste dedans, à 12-20 m de l'action
            petit = min(petit or 1.0, 0.4)
        if petit:
            e *= petit
        if cle != "interieur":                          # 15 m au moins hors du moment fort, 25 m pendant
            mini = (DISTANCE_MIN_PROCHE if cle in PROCHES else DISTANCE_MIN) * (petit or 1.0)
            d1 = sum(v * v for v in p1) ** 0.5 * e
            if d1 < mini:
                e *= mini / max(d1, 0.1)
        if decor in LIEUX_FERMES:                       # plafond : jamais plus de 24 m (sinon la caméra sort de la salle)
            e = min(e, 24.0 / max(sum(v * v for v in p0) ** 0.5, 0.1))
        if cle in ("large", "haut"):                    # (Gizeh r3, 28/11 : 50 s sous le même angle) chaque plan large vient
            cote = COTES[n_large % len(COTES)]; n_large += 1   # d'un autre côté de la scène
            p0, p1 = [p0[0] * cote[0], p0[1], p0[2] * cote[1]], [p1[0] * cote[0], p1[1], p1[2] * cote[1]]
        cam.append(dict(a=round(debut, 2), pos=[round(v * e, 1) for v in p0], suivre=suivre, _cle=cle, **extra))
        cam.append(dict(a=round(max(fin, debut + 0.05), 2), pos=[round(v * e, 1) for v in p1], suivre=suivre, _cle=cle, **extra))
    return cam


# ------------------------------------------------------------------ bruitages des reconstitutions (sons/reconstitution, CC0)
EFFETS = {"choc": ("choc.mp3", 0.85), "explosion": ("explosion.mp3", 1.0), "debris": ("debris.mp3", 0.5),
          "feu": ("feu.mp3", 0.30), "sirene": ("sirene.mp3", 0.22),
          # (28/11) ambiances des décors et cris des animaux, tous CC0 (sons/reconstitution/LICENCES.md)
          "foule": ("foule.mp3", 0.16), "applaudissements": ("applaudissements.mp3", 0.2), "oiseaux": ("oiseaux.mp3", 0.12),
          "riviere": ("riviere.mp3", 0.14), "vent": ("vent.mp3", 0.12), "marteau": ("marteau.mp3", 0.6), "fusee": ("fusee.mp3", 0.6),
          "chien": ("chien.mp3", 0.45), "chat": ("chat.mp3", 0.45), "mouton": ("mouton.mp3", 0.4), "vache": ("vache.mp3", 0.4),
          "cheval": ("cheval.mp3", 0.3), "tambours": ("tambours.mp3", 0.28),
          "impact": ("impact.mp3", 0.55)}   # (18/12) impact grave fabriqué par le robot (scènes historiques, flash)
# ambiance continue de chaque décor (très basse, sous la voix) et cri de chaque animal (une fois, quand il entre en scène)
AMBIANCES = {"stade": "foule", "place": "foule", "campagne": "oiseaux", "ferme": "oiseaux", "foret": "oiseaux",
             "riviere": "riviere", "montagne": "vent", "desert": "vent", "plage": "vent"}
CRIS = {"chien": "chien", "loup": "chien", "renard": "chien", "chat": "chat", "mouton": "mouton", "lama": "mouton",
        "vache": "vache", "cheval": "cheval", "zebre": "cheval"}


def sons_histoire(sb):
    """(12/12, Mongols) cartes d'histoire : tambours de guerre sous une bataille racontée (épingle ⚔️), galop des
    cavaliers quand une flèche de conquête part ; jamais deux fois le même son à moins de 6 s, 6 sons au plus."""
    if not sb.get("histoire") and not any(s.get("histoire") for s in sb.get("scenes") or []):
        return []
    out = []
    # (13/12, règles E1 à E3) son de chaque PLONGÉE : galop, tambours, feu, foule, vent
    SONS_PLANS = {"accroche": ["cheval"], "chevauchee": ["cheval"], "invasion": ["cheval", "feu"], "apogee": ["cheval", "foule"],
                  "traversee": ["cheval", "riviere"], "soumission": ["cheval"], "bataille": ["tambours", "choc"], "siege": ["tambours", "feu"],
                  "rassemblement": ["foule", "cheval"], "couronnement": ["foule"], "revolte": ["foule", "feu"], "mort": ["vent"],
                  "enfance": ["vent"], "partage": ["vent"], "chute": ["feu", "vent"], "epidemie": ["vent"], "flotte": ["vent"],
                  "fondation": ["marteau"], "commerce": ["vent"], "traite": ["vent"]}
    scenes = sb.get("scenes") or []
    for i, sc in enumerate(scenes):
        if sc.get("type") != "plongee":
            continue
        d = float(sc.get("debut") or 0)
        f = next((float(x["debut"]) for x in scenes[i + 1:] if x.get("type") in BASES), float(sb.get("duree") or d + 4))
        for j, son in enumerate(SONS_PLANS.get(sc.get("plan"), [])):
            t = d + 0.15 + (1.7 if son == "choc" else 0.0)
            if son == "choc" and sc.get("plan") == "bataille":
                out.append(dict(son="choc", t=round(d + 1.7, 2)))
            elif t < f - 0.3:
                out.append(dict(son=son, t=round(t, 2), duree=round(min(6.5, f - t), 2)))
    for sc in scenes:
        if sc.get("type") != "carte" or sc.get("boucle"):
            continue
        d, f = float(sc.get("debut") or 0), float(sc.get("fin") or 0)
        if any(p.get("bataille") for p in sc.get("points") or []):
            out.append(dict(son="tambours", t=round(d + 0.3, 2), duree=round(min(7.5, f - d), 2)))
        elif sc.get("fleches"):
            t = d + float(sc["fleches"][0].get("a") or 1.0)
            out.append(dict(son="cheval", t=round(t, 2), duree=round(min(4.0, f - t), 2)))
    # (18/12, P7 du prompt de ChatGPT) chaque scène historique a son son, et une entrée « flash » un impact grave
    SONS_EVT = {"bataille": [("tambours", 0.0, 5.0), ("choc", 1.4, 0)], "siege": [("tambours", 0.0, 5.0), ("impact", 2.8, 0)],
                "conquete": [("cheval", 0.0, 3.5)], "couronnement": [("impact", 0.0, 0), ("foule", 0.2, 3.5)],
                "chute": [("impact", 0.0, 0), ("vent", 0.3, 4.0)]}
    for sc in scenes:
        if sc.get("type") != "carte":
            continue
        d, f = float(sc.get("debut") or 0), float(sc.get("fin") or 0)
        if sc.get("transition") == "flash" and d > 0.5:
            out.append(dict(son="impact", t=round(d, 2)))
        ev = sc.get("evenement") or {}
        for son, dt, du in SONS_EVT.get(ev.get("type"), []):
            if son == "impact" and ev.get("type") == "siege" and not ev.get("pris"):
                continue
            t = d + float(ev.get("a") or 0.4) + dt
            if t < f - 0.2:
                out.append(dict(son=son, t=round(t, 2), **({"duree": round(min(du, f - t), 2)} if du else {})))
    garde = []
    for e in sorted(out, key=lambda e: e["t"]):
        if not any(g["son"] == e["son"] and e["t"] - g["t"] < 6 for g in garde) and e.get("duree", 1) > 0.5:
            garde.append(e)
    return garde[:24]


def evenements_sonores(sb):
    """Instants des sons de la 3D (en secondes depuis le début de la vidéo) : choc à l'impact, explosion + débris qui
    retombent, feu qui crépite tant que la reconstitution est à l'écran, sirène quand les secours arrivent."""
    scenes, total, out = sb["scenes"], sb["duree"], []
    out += sons_histoire(sb)
    for k, sc in enumerate(scenes):
        if sc["type"] != "3d":
            continue
        fin_decor = next((x["debut"] for x in scenes[k + 1:] if x["type"] in BASES), total)   # le décor reste jusqu'au suivant
        types = {o["id"]: o.get("type") for o in sc.get("objets") or []}
        feux = []
        for a in sc.get("actions") or []:
            t = sc["debut"] + float(a.get("a") or 0)
            if t >= fin_decor:
                continue
            if a["faire"] == "heurter":
                out.append(dict(son="choc", t=round(t + float(a.get("d") or 1), 2)))
            elif a["faire"] == "exploser":
                out += [dict(son="explosion", t=round(t, 2)), dict(son="debris", t=round(t + 0.9, 2))]
            elif a["faire"] in ("bruler", "deverser") and not str(a["objet"]).startswith("bouchon"):
                feux.append(t)
            elif a["faire"] == "avancer" and types.get(a["objet"]) in ("police", "ambulance", "pompiers") \
                    and not any(e["son"] == "sirene" and abs(e["t"] - t) < 4 for e in out):
                out.append(dict(son="sirene", t=round(t, 2), duree=round(min(8.0, fin_decor - t), 2)))
        if feux:
            out.append(dict(son="feu", t=round(min(feux), 2), duree=round(fin_decor - min(feux), 2)))
        if sc.get("decor") in AMBIANCES and not sc.get("accroche") and not feux:   # (un brasier couvre les oiseaux)
            out.append(dict(son=AMBIANCES[sc["decor"]], t=round(sc["debut"], 2), duree=round(fin_decor - sc["debut"], 2)))
        cris = set()
        for o in sc.get("objets") or []:
            cri = CRIS.get(o.get("type"))
            if not cri or cri in cris:
                continue
            premier = min([float(a.get("a") or 0) for a in sc.get("actions") or [] if a["objet"] == o["id"]] + [float(o.get("a") or 0.6)])
            t = sc["debut"] + premier + 0.2 + 0.8 * len(cris)          # jamais deux cris en même temps
            if t < fin_decor:
                out.append(dict(son=cri, t=round(t, 2))); cris.add(cri)
        for a in sc.get("actions") or []:
            t = sc["debut"] + float(a.get("a") or 0)
            if t < fin_decor and types.get(a["objet"]) == "fusee" and a["faire"] in ("voler", "avancer"):
                out.append(dict(son="fusee", t=round(t, 2)))
        if sc.get("decor") == "tribunal" and not sc.get("accroche"):
            out.append(dict(son="marteau", t=round(sc["debut"] + 0.4, 2)))
        # (28/11) ce que nos sons ne couvrent pas : cherché à la demande sur Freesound (CC0 seulement, clé gratuite facultative)
        from . import freesound
        if freesound.cle():
            if sc.get("decor") not in AMBIANCES and sc.get("decor") in freesound.BRUITS and not sc.get("accroche"):
                ch = freesound.bruit(sc["decor"])
                if ch:
                    out.append(dict(son="ambiance", chemin=ch, volume=0.12, t=round(sc["debut"], 2), duree=round(fin_decor - sc["debut"], 2)))
            faits = set()
            for o in sc.get("objets") or []:
                t_ = o.get("type")
                if t_ in freesound.BRUITS and t_ not in CRIS and t_ not in faits:
                    ch = freesound.bruit(t_)
                    if ch:
                        premier = min([float(a.get("a") or 0) for a in sc.get("actions") or [] if a["objet"] == o["id"]] + [0.5])
                        t = sc["debut"] + premier
                        if t < fin_decor:
                            out.append(dict(son=t_, chemin=ch, volume=0.35, t=round(t, 2), duree=round(min(8.0, fin_decor - t), 2)))
                            faits.add(t_)
    return [e for e in out if 0 <= e["t"] < total and e.get("duree", 1) > 0.3]


def _ordre_unite(t):
    """« 5 MAGNITUDE » → « MAGNITUDE 5 » (séisme de LA du 30/11), quelle que soit l'étape qui a écrit l'étiquette."""
    from .gabarits import UNITES_AVANT
    m = re.fullmatch(rf"\s*(\d[\d  ]*(?:[.,]\d+)?)\s+((?:{UNITES_AVANT})\.?)\s*", t, re.I)
    return f"{m.group(2)} {m.group(1)}" if m else t


def etiquettes_prioritaires(etiquettes, maxi=3):
    """(29/11, r13 : « 21 BLESSÉS » perdu derrière « FLAMMES NOIR » et « DEGAGER », 3 étiquettes au plus) : les chiffres du
    bilan d'abord ; jamais un verbe seul à l'infinitif (« DÉGAGER ») ni une étiquette en double."""
    vus, bilan, autres = set(), [], []
    for e in etiquettes or []:
        t = str(e if isinstance(e, str) else (e or {}).get("texte", "")).strip()
        if not t or t.upper() in vus or re.fullmatch(r"[A-ZÀ-Ÿa-zà-ÿ]+(?:ER|IR|RE)", t.upper()) and len(t.split()) == 1 \
                and t.upper() not in ("INCENDIE", "CITERNE", "COLÈRE", "MÈRE", "PÈRE", "FRÈRE", "VERRE", "TERRE", "GUERRE", "PIERRE", "LIVRE", "AFFAIRE"):
            continue
        vus.add(t.upper())
        (bilan if re.search(r"\d", t) else autres).append(e)
    return (bilan + autres)[:maxi]


def plan_du_lieu(s, anim, debut):
    """(30/11, analyse des chaînes modèles : leurs cartes descendent jusqu'à la RUE) Réglages du plan du vrai lieu (moteur :
    plan.js) d'une scène carte : l'endroit EXACT s'il est connu (`anim["reel"]` : la route / la rue retrouvée dans les données
    OpenStreetMap, robot/osm.py) vu au niveau de la rue, sinon la ville vue d'un peu plus haut (noms des quartiers) ; une carte
    qui arrive après le début (le bilan) commence directement au plan, sans refaire la plongée depuis l'espace."""
    if len(s.get("points") or []) != 1 or s.get("cadrer_zones"):
        return s
    reel = anim.get("reel") if isinstance(anim.get("reel"), dict) else None
    if reel and reel.get("lat") is not None and reel.get("lon") is not None:
        # l'épingle garde le nom de la ville (le nom de la route est écrit par le plan lui-même), sauf pour un quartier
        nom = reel.get("nom") if reel.get("precision") == "quartier" else s["points"][0].get("nom")
        s["points"] = [dict(s["points"][0], lat=reel["lat"], lon=reel["lon"], nom=nom or reel.get("nom"))]
        s["zoom_plan"], s["rotation"] = 16.2, 14
    else:
        s["zoom_plan"] = 13.4
    s["plan_direct"] = debut > 0.5
    return s


def pour_rendu(anim, script, debuts, mots, total, mention_source=""):
    """Storyboard pour rendre.mjs : `debuts` = début de chaque phrase (s), `mots` = [{m, d, f, cle}] de toute la vidéo."""
    from . import affichage, liste_controle            # (06/12) la réalisation elle-même nettoyée (gardée pour les reprises)
    if script.get("animation") is anim:                # (06/12, Fort Hood) liste de contrôle de la 3D et du motion design
        liste_controle.nettoyer(script, None, lambda *_: None)
    else:
        liste_controle.nettoyer(dict(script, animation=anim), None, lambda *_: None)
    affichage.nettoyer(anim, lambda *_: None)
    try:                                               # (19/12) planches d'une vidéo refaite : rejugées avec les règles du jour
        from . import explication as EX
        EX.revalider(anim, script, print)
    except Exception as e:
        print(f"  ⚠️ planches non revues : {e}")
    try:                                               # (20/12, porte 2) story-board contrôlé et réparé sans IA avant le dessin
        from . import verif_storyboard as VS
        script["_storyboard_restant"] = VS.reparer(anim, script, print)
    except Exception as e:
        print(f"  ⚠️ story-board non contrôlé : {e}")
    scenes = []
    # la VRAIE lumière du moment (soleil.py, 28/11) : calculée d'après la date, l'heure et le lieu de l'événement
    if anim.get("lieu") and "soleil" not in anim:
        try:
            from . import soleil
            l_ = anim["lieu"]
            anim["soleil"] = soleil.lumiere(float(l_["lat"]), float(l_["lon"]), " ".join(p["ecrit"] for p in script["phrases"]),
                                            anim.get("date"), anim.get("chrono"))
        except Exception:
            anim["soleil"] = None
    for k, sc in enumerate(anim["scenes"]):
        a = debuts[sc["phrases"][0]]
        b = debuts[sc["phrases"][-1] + 1] if sc["phrases"][-1] + 1 < len(debuts) else total
        if sc.get("debut_part"):                          # (13/12) la carte reprend APRÈS la plongée, au milieu de la phrase
            k0 = sc["phrases"][0]
            a += float(sc["debut_part"]) * max(0.0, (debuts[k0 + 1] if k0 + 1 < len(debuts) else total) - debuts[k0])
        s = {k2: v for k2, v in sc.items() if k2 not in ("phrases", "debut_part", "_copie_remontee", "_remontee")}
        s.update(debut=round(a, 3), fin=round(b, 3))
        quand = lambda x, defaut=0.3: round(max(0.0, debuts[int(x)] - a), 2) if str(x).isdigit() and int(x) < len(debuts) else defaut
        s["etiquettes"] = [dict(texte=_ordre_unite(str(e if isinstance(e, str) else e.get("texte", "")))[:28].upper(),
                                a=quand(e["phrase"]) + 0.2 if isinstance(e, dict) and "phrase" in e else 0.25 + 0.45 * n,
                                style=(e.get("style") if isinstance(e, dict) else None) or ("rouge" if n == 0 and sc["type"] == "carte" else ""))
                           for n, e in enumerate(etiquettes_prioritaires(sc.get("etiquettes"))) if e]
        if anim.get("style") == "histoire":              # (13/12, Mongols) « MORT DE GENGIS KHAN » restait sous 1241 et 1260 :
            for e0, e in zip([x for x in etiquettes_prioritaires(sc.get("etiquettes")) if x], s["etiquettes"]):
                k = e0.get("phrase") if isinstance(e0, dict) else None   # une étiquette de carte s'efface à la fin de SA phrase
                if str(k).isdigit() and int(k) + 1 < len(debuts) and debuts[int(k) + 1] < b - 0.3:
                    e["z"] = round(max(e["a"] + 1.0, debuts[int(k) + 1] - a), 2)
        pt = s.get("portrait")
        if anim.get("style") == "histoire" and isinstance(pt, dict) and str(pt.get("phrase")).isdigit():
            # (16/12, Rome : le portrait de Marc Antoine restait pendant « Octave reçoit le titre d'Auguste ») : le portrait
            # apparaît sur SA phrase et s'efface à la fin de celle-ci
            k = int(pt["phrase"])
            pt = dict(pt, a=quand(k) + 0.2)
            if k + 1 < len(debuts) and debuts[k + 1] < b - 0.3:
                pt["z"] = round(max(pt["a"] + 1.5, debuts[k + 1] - a), 2)
            s["portrait"] = pt
        for cle_t in ("campagne", "voyage", "evenement", "tableau"):   # (18/12) + scène historique et typographie du réalisateur
            cp = s.get(cle_t)
            if isinstance(cp, dict) and str(cp.get("phrase")).isdigit():
                # (18/12) trajet d'une campagne / d'un voyage : il part au début de SA phrase et avance jusqu'à sa fin
                k = int(cp["phrase"])
                fin_k = debuts[k + 1] if k + 1 < len(debuts) else b
                a_cp = quand(k) + 0.25
                s[cle_t] = dict(cp, a=a_cp, duree=round(max(1.6, min(7.0, fin_k - a - a_cp - 0.3)), 2))
                if cle_t in ("evenement", "tableau") and a_cp > max(0.5, (b - a) - 0.8):     # phrase hors de la scène (découpée) : rien plutôt qu'un effet coupé
                    s.pop(cle_t)
        if sc["type"] in ("explication", "calque"):     # (05/12) planches du motion design plein écran : phrases → secondes
            pls = []
            for pl in sc.get("planches") or []:
                ks = [int(k) for k in pl.get("phrases") or [] if str(k).isdigit() and int(k) < len(debuts)]
                if not ks:
                    continue
                fin_pl = debuts[ks[-1] + 1] if ks[-1] + 1 < len(debuts) else total
                pls.append(dict({k2: v for k2, v in pl.items() if k2 != "phrases"}, _ks=ks,
                                debut=round(max(0.0, debuts[ks[0]] - a), 3), fin=round(max(0.0, fin_pl - a), 3)))
            # (06/12) une même phrase partagée par plusieurs planches (relance d'un écran figé) : la phrase est partagée
            # en parts égales, chaque planche a la sienne
            i = 0
            while i < len(pls):
                j = i
                while j + 1 < len(pls) and pls[j + 1]["_ks"] == pls[i]["_ks"]:
                    j += 1
                if j > i:
                    d0, d1 = pls[i]["debut"], pls[j]["fin"]
                    pas = (d1 - d0) / (j - i + 1)
                    for x in range(i, j + 1):
                        pls[x]["debut"], pls[x]["fin"] = round(d0 + pas * (x - i), 3), round(d0 + pas * (x - i + 1), 3)
                i = j + 1
            from . import explication as EX
            for pl in pls:                              # (06/12) chaque élément apparaît sur le mot qui le dit
                pl.pop("_ks", None)
                d0 = a + pl["debut"]
                ici = [dict(m=m.get("m"), d=round(float(m.get("d") or 0) - d0, 2)) for m in mots or []
                       if d0 - 0.05 <= float(m.get("d") or 0) < a + pl["fin"]]
                EX.caler(pl, ici, pl["fin"] - pl["debut"])
            s["planches"] = pls
            s["mention"] = "Motion design" + (f" · d'après {mention_source}" if mention_source else "")
        if sc["type"] == "carte":
            s["departements"] = [dict(x, a=0.4 + 0.25 * n) for n, x in enumerate(sc.get("departements") or [])]
            s["pays"] = [dict(x, a=0.4 + 0.25 * n) for n, x in enumerate(sc.get("pays") or [])]
            s["points"] = [dict(p, a=1.0 + 0.4 * n) for n, p in enumerate(sc.get("points") or [])]
            plan_du_lieu(s, anim, a)
            s["mention"] = "Images : NASA · Carte : Natural Earth, © OpenStreetMap" + (f" · {mention_source}" if mention_source else "")
            s["nuit"] = bool(sc.get("nuit")) or bool(anim.get("nuit"))
            if sc.get("histoire"):                      # (12/12) carte de l'Histoire : frontières de l'époque, crédit
                from . import frontieres
                fond = "Fond : Natural Earth" if sc.get("fond_carte") == "relief" else "Images : NASA"   # (12/12) relief Natural Earth
                s["mention"] = " · ".join([frontieres.credit(), *(sc.get("credits") or []), fond]
                                          + (["Relief : AWS Terrain Tiles"] if anim.get("ombrage") else []))
                if sc.get("lignes"):
                    s["lignes"] = sc["lignes"]
        if sc["type"] == "3d":
            reel = anim.get("reel") if isinstance(anim.get("reel"), dict) else None
            if reel and reel.get("precision") == "route" and sc.get("decor") in ("autoroute", "route", "ville", None):
                s["reel"] = dict(lat=reel["lat"], lon=reel["lon"], cap=reel.get("cap", 0))   # vrais bâtiments autour (osm3d.js)
            sol = anim.get("soleil")
            if sol and sc.get("decor") not in ("tribunal", "interieur", "espace", "studio"):
                s["soleil"] = dict(hauteur=sol["hauteur"], azimut=sol["azimut"])
                if sol.get("sure") or not sc.get("moment"):        # une heure DITE l'emporte sur le moment deviné
                    s["moment"] = sol["moment"]
            voies = 6 if sc.get("decor") == "autoroute" else 2
            objets = []
            for o in sc["objets"]:
                z = float(o["z"]) if "z" in o else (_voie_z(o.get("voie"), voies) if o.get("type") not in ("batiment", "arbre") else 25.0)
                objets.append(dict(o, x=float(o.get("position") or 0), z=z, y=float(o.get("altitude") or 0)))
            actions = []
            for x in sc["actions"]:
                act = dict(x, a=round(quand(x.get("phrase"), 0.2) + float(x.get("retard") or 0), 2), d=float(x.get("duree") or 1.2))
                o = next((o for o in objets if o["id"] == x["objet"]), {})
                if x["faire"] == "emmener" and (x.get("vers_position") is not None or x.get("vers_z") is not None):
                    act["vers"] = [float(x.get("vers_position", o.get("x", 0))),
                                   float(x["vers_z"]) if x.get("vers_z") is not None else o.get("z", 0)]
                elif x["faire"] in ("avancer", "changer_voie", "voler", "tomber") or (x["faire"] in ("freiner", "deraper", "tonneau", "fuir")
                                                                                    and (x.get("vers_position") is not None or x.get("vers_z") is not None)):
                    vx = float(x.get("vers_position", o.get("x", 0) + 40))
                    vz = _voie_z(x.get("vers_voie"), voies) if x.get("vers_voie") else o.get("z", 0)
                    if x.get("vers_z") is not None:          # (04/12) destination sur le côté : traverser, sortir des rails
                        vz = float(x["vers_z"])
                    act["vers"] = [vx, vz] + ([float(x.get("altitude", 0))] if x["faire"] in ("voler", "tomber") else [])
                actions.append(act)
            for o in objets:                                # « apparaitre » : invisible jusqu'à sa phrase (barrières, renforts)
                ap = next((x["a"] for x in actions if x["objet"] == o["id"] and x["faire"] == "apparaitre"), None)
                if ap is not None:
                    o["a"] = ap
            s.update(objets=objets, actions=actions, voies=voies)
            if str(sc.get("rouvert", "")).isdigit():           # route rouverte (règle V8) : la circulation reprend partout
                s["rouvert"] = quand(sc["rouvert"])
            s["reperes"] = [dict(objet=r.get("objet"), texte=str(r.get("texte", ""))[:30], a=quand(r.get("phrase"), 0.4),
                                 **({"fin": round(quand(r["jusqu_a"], total - a) + 1.0, 2)} if str(r.get("jusqu_a", "")).isdigit() else {}))
                            for r in sc.get("reperes") or [] if any(o["id"] == r.get("objet") for o in objets)][:6]
            principal = next((a_["objet"] for a_ in actions if a_["faire"] in ("avancer", "voler", "tomber")), objets[0]["id"])
            forts = ("exploser", "heurter", "bruler", "effondrer", "se_coucher", "tomber", "couler", "deraper", "tonneau")
            cadres = []
            for ph, c in sorted((sc.get("cadres") or {}).items(), key=lambda kv: int(kv[0])):
                if not str(ph).isdigit():
                    continue
                ici = [x for x in actions if str(x.get("phrase")) == str(ph)]
                fort = next((x for f_ in forts for x in ici if x["faire"] == f_), None)   # le moment fort impose son plan
                x = fort or (ici[0] if ici else None)
                suivre = (x.get("cible") if x and x["faire"] == "heurter" else x["objet"]) if x else principal
                cadres.append((quand(ph), fort["faire"] if fort else c, suivre))
            for ph, obj in (sc.get("suivis") or {}).items():   # (29/11) la caméra va sur ce dont la phrase parle
                if str(ph).isdigit() and any(o["id"] == obj for o in objets) and int(ph) < len(debuts):
                    cadres.append((quand(ph), "avancer", obj))
            cadres.sort(key=lambda c: c[0])
            if sc.get("fumee_dense"):
                s["fumee_dense"] = True
            debuts_phrases = [round(x - a, 2) for x in debuts if 0 < x - a < total - a]       # coupes sur la parole
            s["camera"] = plans_camera(actions, objets, principal, total - a, cadres, dense=sc.get("decor") in ("usine", "ville", "port"),
                                       accroche=bool(sc.get("accroche")), phrases_t=debuts_phrases, decor=sc.get("decor"))
            s["mention"] = "Reconstitution · plan simplifié · positions approximatives"   # la source est déjà en bas
        scenes.append(s)
    if scenes and scenes[0]["type"] not in BASES:        # jamais un encadré sur du vide : la carte du lieu dessous
        fin_ = next((x["debut"] for x in scenes if x["type"] in BASES), total)
        lieu = anim.get("lieu")
        if not lieu:                                     # sans lieu : un fond animé, pas une planète vide (28/11)
            from . import familles
            fam = script.get("famille") if script.get("famille") in familles.FAMILLES else familles.famille_de(script)
            scenes.insert(0, dict(type="fond", debut=0, fin=round(fin_, 3), implicite=True, famille=fam))
    if scenes and scenes[0]["type"] not in BASES:
        lieu = anim.get("lieu")
        scenes.insert(0, dict(type="carte", debut=0, fin=round(next((x["debut"] for x in scenes if x["type"] in BASES), total), 3),
                              implicite=True, nuit=bool(anim.get("nuit")),
                              zone="monde" if not lieu else None, points=[dict(lieu, a=1.0)] if lieu else [],
                              depart_zoom=8 if lieu else 1.4, zoom_duree=4.0, marge=6 if lieu else 1.2,
                              mention="Images : NASA (Blue Marble) · Carte © OpenStreetMap"))
        plan_du_lieu(scenes[0], anim, 0)
    sb = dict(ips=30, duree=round(total, 3), titre=anim["titre"], lieu_date=anim["lieu_date"], source=anim["source"],
              etiquette=_etiquette(script), mots=mots, scenes=scenes)
    # horloge des faits et chapitres (d'après bonnequestion.tv) : l'heure s'affiche quand la phrase qui la dit commence
    def _instant(c):                                     # (12/12) année intermédiaire : une fraction de la scène
        a = debuts[c["phrase"]]
        fp = c.get("fin_phrase")
        if isinstance(fp, int) and c.get("f"):
            b = debuts[fp] if fp < len(debuts) else total
            a += float(c["f"]) * max(0.0, b - a)
        return round(a, 3)
    chrono = [dict(a=_instant(c), heure=c["heure"], chapitre=c.get("chapitre") or "", **({"groupe": c["groupe"]} if c.get("groupe") else {}))
              for c in anim.get("chrono") or [] if isinstance(c.get("phrase"), int) and c["phrase"] < len(debuts)]
    if len(chrono) >= 2 or (chrono and anim.get("style") == "histoire"):
        sb["chrono"] = chrono
    if anim.get("style") == "histoire":
        sb["chrono_geant"] = True
        if anim.get("ombrage"):
            sb["ombrage"] = anim["ombrage"]
        fr = anim.get("frise")                           # (12/12) frise du temps : chaque repère à l'instant de sa phrase
        if isinstance(fr, dict) and fr.get("marques"):
            sb["frise"] = dict(fr, marques=[dict(annee=m["annee"], a=round(debuts[m["phrase"]], 3)) for m in fr["marques"]
                                            if isinstance(m.get("phrase"), int) and m["phrase"] < len(debuts)])
            if len(debuts) >= 1:
                sb["frise_fin"] = round(debuts[-1], 3)
    try:                                                 # (12/12) logo de la chaîne (Réglages → Ma chaîne)
        from .commun import reglages
        logo = (reglages().get("chaine") or {}).get("logo") or "logo-a.png"
        if logo != "logo-a.png" and os.path.exists(os.path.join(os.path.dirname(__file__), "..", "docs", "marque", logo)):
            sb["logo"] = f"../../docs/marque/{logo}"
    except Exception:
        pass
    if anim.get("viseur"):
        sb["viseur"] = anim["viseur"]
        h = re.match(r"(\d{1,2})\s*[h:]\s*(\d{2})?", chrono[0]["heure"]) if chrono else None
        if h:
            sb["viseur_heure"] = int(h.group(1)) * 3600 + int(h.group(2) or 0) * 60
    # (05/12, choix n° 2) VRAIES données de l'événement sur la carte : intensité du séisme (USGS), foyers de feu (NASA FIRMS)
    from . import donnees_reelles
    if "donnees_reelles" not in anim and (os.environ.get("GITHUB_ACTIONS") or os.environ.get("DONNEES_REELLES")):
        anim["donnees_reelles"] = donnees_reelles.chercher(script, anim.get("lieu"))
    donnees_reelles.appliquer(sb, anim)
    # (05/12, choix n° 3) AVANT / APRÈS vu de l'espace (vraies images Sentinel-2) sur la phrase qui parle des dégâts
    from . import satellite
    if "satellite" not in anim and (os.environ.get("GITHUB_ACTIONS") or os.environ.get("DONNEES_REELLES")):
        from . import inondation                     # (12/12) « Et si la glace fondait » : côtes noyées calculées
        anim["satellite"] = inondation.chercher(script) or satellite.chercher(script, anim.get("lieu"))
    satellite.appliquer(sb, anim, script, debuts, total)
    # (05/12, choix n° 4) VRAI relief du lieu sous les décors de nature (montagne, forêt, campagne, désert…)
    from . import relief
    if "relief" not in anim and anim.get("lieu") and relief.faut_il(anim, sb):
        anim["relief"] = relief.chercher(anim["lieu"].get("lat"), anim["lieu"].get("lon"))
    relief.appliquer(sb, anim)
    _etiquettes_sans_faute(sb, script)
    from . import affichage                            # (06/12, Nvidia r5) jamais « voix_off », « CEO_Nvidia », « …de p » à l'écran
    affichage.nettoyer(sb, lambda *_: None)
    return sb


def _sans_accent(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if unicodedata.category(c) != "Mn")


def _etiquettes_sans_faute(sb, script):
    """(28/11, « TRANSPORT DE PÉROLE » dans Gizeh r7) Une étiquette écrite par l'IA n'est gardée que si chacun de ses mots
    est dans le texte de la vidéo (accents mis à part) ou est un mot français connu (Lexique 3.83) ; sinon elle est retirée.
    Les chiffres et les petits mots passent toujours."""
    from . import phonetique
    connus = set()
    for p in script.get("phrases") or []:
        connus |= set(re.findall(r"[a-z]+", _sans_accent(p.get("ecrit") or p.get("voix") or "")))
    connus |= set(re.findall(r"[a-z]+", _sans_accent(script.get("titre") or "")))

    unites = {"km", "h", "m", "kg", "t", "cm", "mm", "s", "min", "l", "ha", "°c", "mw", "kw"}

    def bonne(texte):
        for m in re.findall(r"[^\W\d_]+", str(texte)):
            # (Gizeh r8 : « …DU POIDS LO » : un bout de mot de 2 lettres passait) tout mot de 2 lettres ou plus doit exister
            if len(m) < 2 or m.lower() in unites or _sans_accent(m) in connus or phonetique.mot_courant(m.lower()):
                continue
            return False
        return True
    for sc in sb.get("scenes") or []:
        if isinstance(sc.get("etiquettes"), list):
            sc["etiquettes"] = [e for e in sc["etiquettes"] if not isinstance(e, dict) or bonne(e.get("texte", ""))]


def _rendre_local(fichier, sortie, journal, debut=None, fin=None):
    cmd = ["node", os.path.join(RACINE, "robot", "rendu", "rendre.mjs"), fichier, sortie]
    if debut is not None:
        cmd += ["--debut", f"{debut:.4f}", "--fin", f"{fin:.4f}"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3 * 3600)
    for ligne in (r.stdout or "").splitlines():
        if "terminé" in ligne:
            journal(f"  {ligne}")
    if r.returncode or not os.path.exists(sortie):
        raise RuntimeError(f"rendu animé impossible : {(r.stderr or r.stdout)[-400:]}")
    return sortie


def _gh(*args, timeout=120):
    return subprocess.run(["gh", *args], capture_output=True, text=True, timeout=timeout)


def _rendre_reparti(fichier, sortie, n, duree, journal):
    """(28/11) RENDU RÉPARTI sur n machines GitHub (gratuites : dépôt public) : la vidéo est coupée en n plages égales
    (sur des images entières), dessinées en même temps, puis recollées SANS réencodage."""
    import shutil
    ips = 30
    images = int(round(duree * ips))
    bornes = [round(images * k / n) / ips for k in range(n + 1)]
    dossier = os.path.join(os.path.dirname(sortie) or ".", "rendu-tout")
    os.makedirs(dossier, exist_ok=True)
    try:
        fichiers = _rendre_plages(fichier, list(zip(bornes[:-1], bornes[1:])), dossier, journal, machines=n)
        from . import morceaux
        morceaux.recoller(fichiers, sortie)
        return sortie
    finally:
        shutil.rmtree(dossier, ignore_errors=True)


def _rendre_plages(fichier, plages, dossier, journal, machines=None):
    """(12/12) Dessine des PLAGES de la vidéo [(début, fin) en secondes] et renvoie leurs fichiers. La 1re est dessinée ici ;
    sur GitHub, les autres partent sur d'autres machines (Release temporaire + rendu.yml) ; une plage en retard ou en échec
    est dessinée ici (la vidéo est toujours terminée)."""
    import secrets
    import time
    os.makedirs(dossier, exist_ok=True)
    n = len(plages)
    if machines is None:
        machines = 1
        if n > 1 and os.environ.get("GITHUB_ACTIONS") and os.environ.get("GH_TOKEN") \
                and sum(b - a for a, b in plages[1:]) >= 8:
            libres = places_libres()
            machines = n if libres is None else min(n, libres + 1)
    if machines <= 1 or n == 1:
        return [_rendre_local(fichier, os.path.join(dossier, f"plage-{k}.mp4"), journal, a, b) for k, (a, b) in enumerate(plages)]
    tag = f"rendu-{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}"
    sbj = os.path.join(dossier, "storyboard.json")
    if os.path.abspath(sbj) != os.path.abspath(fichier):
        import shutil
        shutil.copy(fichier, sbj)
    r = _gh("release", "create", tag, sbj, "--prerelease", "--title", "rendu temporaire", "--notes", "morceaux d'un rendu en cours")
    if r.returncode:
        journal(f"  Release temporaire impossible ({r.stderr[-120:]}) : tout est dessiné ici")
        return [_rendre_local(fichier, os.path.join(dossier, f"plage-{k}.mp4"), journal, a, b) for k, (a, b) in enumerate(plages)]
    try:
        for k in range(1, n):
            _gh("workflow", "run", "rendu.yml", "-f", f"etiquette={tag}", "-f", f"morceau={k}",
                "-f", f"debut={plages[k][0]:.4f}", "-f", f"fin={plages[k][1]:.4f}")
        journal(f"  rendu réparti : {n} machine(s) pour {sum(b - a for a, b in plages):.0f} s de vidéo")
        t0 = time.time()
        faits = {0: _rendre_local(fichier, os.path.join(dossier, "morceau-0.mp4"), journal, *plages[0])}
        par_seconde = (time.time() - t0) / max(1.0, plages[0][1] - plages[0][0])
        attente = max(600.0, par_seconde * max(b - a for a, b in plages) * 2.5 + 300)   # (+ installation des machines)
        while time.time() - t0 < attente and len(faits) < n:
            r = _gh("release", "view", tag, "--json", "assets")
            noms = {a["name"] for a in (json.loads(r.stdout).get("assets") if not r.returncode else [])}
            for k in range(1, n):
                if k not in faits and f"morceau-{k}.mp4" in noms:
                    d = _gh("release", "download", tag, "--pattern", f"morceau-{k}.mp4", "--dir", dossier, "--clobber", timeout=600)
                    if not d.returncode and os.path.exists(os.path.join(dossier, f"morceau-{k}.mp4")):
                        faits[k] = os.path.join(dossier, f"morceau-{k}.mp4")
            if len(faits) < n:
                time.sleep(20)
        for k in range(1, n):
            if k not in faits:
                journal(f"  morceau {k} non reçu : dessiné sur cette machine")
                faits[k] = _rendre_local(fichier, os.path.join(dossier, f"morceau-{k}.mp4"), journal, *plages[k])
        journal(f"  rendu réparti terminé en {time.time() - t0:.0f} s")
        return [faits[k] for k in range(n)]
    finally:
        _gh("release", "delete", tag, "--yes", "--cleanup-tag")


# (28/11, l'auteur : « active le maximum de machines possible sans créer aucun problème ») GitHub accepte 20 tâches en même
# temps pour un compte gratuit ; d'autres tournent déjà (métronome, garde, autres vidéos) : le robot les compte et ne prend que
# les places LIBRES, avec une marge de 2. Au-delà de 12 machines, chacune passerait plus de temps à s'installer (~2-3 min)
# qu'à dessiner. Les cœurs : le moteur 3D (SwiftShader) occupe déjà les 4 cœurs de chaque machine (mesuré : même temps avec 2
# ou 4 dessins en parallèle).
LIMITE_GITHUB, MARGE_MACHINES, MACHINES_MAX = 20, 2, 12


def places_libres():
    """Nombre de machines GitHub encore libres (None si inconnu). Une création de vidéo en cours compte pour 2 (sa machine et
    ses morceaux), les autres tâches pour 1."""
    occupees = 0
    for statut in ("in_progress", "queued"):
        r = _gh("run", "list", "--status", statut, "--limit", "100", "--json", "workflowName", timeout=60)
        if r.returncode:
            return None
        try:
            occupees += sum(2 if "créer" in (x.get("workflowName") or "").lower() or "creer" in (x.get("workflowName") or "").lower()
                            else 1 for x in json.loads(r.stdout or "[]"))
        except ValueError:
            return None
    return max(0, LIMITE_GITHUB - MARGE_MACHINES - occupees)


def apercus(sb, temps, dossier, journal=print):
    """(28/11) IMAGES FIXES de la reconstitution aux instants demandés, sans dessiner la vidéo : quelques secondes au lieu
    de plusieurs minutes. Sert au contrôle de la 3D par l'IA AVANT le rendu complet. Renvoie la liste des fichiers."""
    from .commun import reglages
    sb = dict(sb, echelle_3d=float(reglages()["video"].get("echelle_3d") or 0.6667))
    os.makedirs(dossier, exist_ok=True)
    fichier = os.path.join(dossier, "storyboard.json")
    with open(fichier, "w", encoding="utf-8") as f:
        json.dump(sb, f, ensure_ascii=False)
    r = subprocess.run(["node", os.path.join(RACINE, "robot", "rendu", "rendre.mjs"), fichier, dossier,
                        "--images", ",".join(f"{t:.3f}" for t in temps)], capture_output=True, text=True, timeout=1800)
    if r.returncode:
        raise RuntimeError(f"images fixes impossibles : {(r.stderr or r.stdout)[-300:]}")
    for ligne in (r.stdout or "").splitlines():
        if "terminées" in ligne:
            journal(f"  {ligne}")
    return [os.path.join(dossier, f"img{k:02d}.jpg") for k in range(len(temps))]


def _images_cles(video):
    """Instants (s) des images-clés d'une vidéo (là où on peut la couper sans réencoder)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-skip_frame", "nokey", "-show_entries",
                        "frame=pts_time", "-of", "csv=p=0", video], capture_output=True, text=True, timeout=300)
    out = set()
    for x in r.stdout.split():
        try:
            out.add(round(float(x.strip(",")), 2))
        except ValueError:
            pass
    return out


def _nb_images(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", video], capture_output=True, text=True, timeout=300)
    return int((r.stdout.strip() or "0").split(",")[0] or 0)


def image_changee(a, b):
    """Deux images de la reconstitution diffèrent-elles VRAIMENT ? Mesuré le 28/11 sur Gizeh : deux dessins de la même
    version diffèrent au plus de 0,01 en moyenne et d'aucun pixel net (petit bruit de la carte satellite) ; une étiquette
    changée = 0,68 % des pixels nettement différents. Seuils : 0,01 % de pixels nets ou 0,03 de moyenne."""
    try:
        from PIL import Image, ImageChops
        d = ImageChops.difference(Image.open(a).convert("L"), Image.open(b).convert("L")).histogram()
    except Exception:
        return True                                                    # image illusible : on redessine, par prudence
    n = sum(d) or 1
    moyenne = sum(i * c for i, c in enumerate(d)) / n
    nets = sum(d[41:]) / n
    return nets > 0.0001 or moyenne > 0.03


def rendre_partiel(ancien_json, sb, video, sortie, journal=print, pas=0.5):
    """(28/11, idée de l'auteur) Après une correction, ne redessine QUE les passages qui changent vraiment.
    Le moteur est exact au pixel près (même storyboard = même image) : on compare, toutes les `pas` secondes, l'image de
    l'ancienne et de la nouvelle version ; les passages différents (±1 s de marge, arrondis aux secondes entières où sont
    les images-clés) sont redessinés et recollés SANS réencoder le reste. Renvoie sortie, ou None = rendu complet."""
    import shutil
    import tempfile
    ips = 30
    with open(ancien_json, encoding="utf-8") as f:
        ancien = json.load(f)
    duree = float(sb.get("duree") or 0)
    if abs(float(ancien.get("duree") or 0) - duree) > 1 / ips or duree < 4:
        return None                                                    # durée changée (voix refaite) : tout a bougé
    cles = _images_cles(video)
    if not {1.0, 2.0, 3.0} <= cles:
        return None                                                    # vidéo d'avant le 28/11 (sans image-clé par seconde)
    temps = [round(k * pas, 3) for k in range(int(duree / pas) + 1) if k * pas < duree - 1 / ips]
    tmp = tempfile.mkdtemp(prefix="partiel-", dir=os.path.dirname(sortie) or None)
    try:
        fichiers = [apercus(x, temps, os.path.join(tmp, nom), journal=lambda *a: None)
                    for nom, x in (("ancien", ancien), ("nouveau", sb))]
        changes = [t for t, a, b in zip(temps, *fichiers) if image_changee(a, b)]
        if not changes:
            shutil.copy(video, sortie)
            journal("  correction sans effet visible : vidéo gardée telle quelle")
            return sortie
        fenetres = []
        for t in changes:                                              # passages à redessiner (secondes entières)
            a, b = max(0, int(t - pas - 1)), min(int(duree) + 1, int(t + pas + 1) + 1)
            if fenetres and a <= fenetres[-1][1]:
                fenetres[-1][1] = max(fenetres[-1][1], b)
            else:
                fenetres.append([a, b])
        fenetres = [(a, min(b, duree)) for a, b in fenetres]
        refait = sum(b - a for a, b in fenetres)
        # (Gizeh r9, 28/11 : 42 s redessinées sur UNE machine = 18 min, quand 12 machines font toute la vidéo en 4 min) le
        # redessin partiel se fait sur cette machine : il ne vaut que pour un court passage, sinon rendu complet réparti
        if refait > max(10.0, 0.15 * duree):
            journal(f"  {refait:.0f} s à redessiner : rendu complet sur toutes les machines (plus rapide)")
            return None
        nouveau_json = os.path.join(tmp, "nouveau.json")
        with open(nouveau_json, "w", encoding="utf-8") as f:
            json.dump(sb, f, ensure_ascii=False)
        # la vidéo actuelle est découpée en tranches d'1 s, pile sur ses images-clés (sans réencoder) ; les tranches des
        # passages corrigés sont remplacées par le nouveau dessin
        tranches = os.path.join(tmp, "tranches")
        os.makedirs(tranches)
        bornes = ",".join(str(k) for k in range(1, int(duree) + (0 if duree == int(duree) else 1)))
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-map", "0:v", "-c", "copy", "-f", "segment",
                            "-segment_times", bornes, "-segment_time_delta", f"{0.5 / ips:.4f}", "-reset_timestamps", "1", os.path.join(tranches, "t%04d.mp4")],
                           capture_output=True, text=True)
        noms = sorted(os.listdir(tranches))
        if r.returncode or len(noms) != int(-(-duree // 1)):
            journal("  découpage de la vidéo impossible : rendu complet")
            return None
        liste, k = [], 0
        for a, b in fenetres:
            liste += [f"file '{os.path.join(tranches, n)}'\n" for n in noms[k:int(a)]]
            seg = os.path.join(tmp, f"passage{int(a)}.mp4")
            _rendre_local(nouveau_json, seg, journal, a, b)
            liste.append(f"file '{os.path.abspath(seg)}'\n")
            k = int(-(-b // 1))
        liste += [f"file '{os.path.join(tranches, n)}'\n" for n in noms[k:]]
        lst = os.path.join(tmp, "liste.txt")
        with open(lst, "w", encoding="utf-8") as f:
            f.writelines(liste)
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                            "-movflags", "+faststart", sortie], capture_output=True, text=True)
        attendu = int(round(duree * ips))
        if r.returncode or _nb_images(sortie) != attendu:
            journal("  recollage des passages corrigés impossible : rendu complet")
            return None
        journal(f"  correction : {refait:.0f} s redessinées sur {duree:.0f} s ("
                + ", ".join(f"{a:.0f}-{b:.0f} s" for a, b in fenetres) + "), le reste gardé")
        return sortie
    except Exception as e:
        journal(f"  redessin partiel impossible ({str(e)[:100]}) : rendu complet")
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def rendre(sb, sortie, journal=print):
    """Lance le rendu (Chromium + ffmpeg) ; vidéo SANS son, 30 images par seconde. Sur GitHub, réparti sur plusieurs
    machines (réglage video.rendu_machines) ; en cas de souci, tout est dessiné sur cette machine."""
    from .commun import reglages
    V_ = reglages()["video"]
    sb = dict(sb, echelle_3d=float(V_.get("echelle_3d") or 0.6667))
    fichier = sortie + ".json"
    from . import morceaux
    # (12/12, idée de l'auteur) UNE PHRASE = UN MORCEAU : après une correction, seuls les morceaux (phrases) qui changent
    # sont redessinés, les autres sont repris tels quels, même si leur phrase a glissé dans le temps
    if sb.get("coupes_images") and os.path.exists(fichier) and os.path.isdir(morceaux.dossier_de(sortie)):
        try:
            fait = morceaux.corriger(fichier, sb, sortie, lambda f, pl, d: _rendre_plages(f, pl, d, journal),
                                     lambda s_, t, d: apercus(s_, t, d, journal=lambda *a: None), image_changee, journal)
        except Exception as e:
            journal(f"  ✂️ correction par morceaux impossible ({str(e)[:120]}) : rendu complet")
            fait = None
        if fait:
            with open(fichier, "w", encoding="utf-8") as f:
                json.dump(sb, f, ensure_ascii=False)
            return sortie
    # (28/11) vidéo déjà dessinée (correction du contrôle final) : seuls les passages qui changent sont redessinés
    elif os.path.exists(sortie) and os.path.exists(fichier):
        provisoire = sortie + ".partiel.mp4"
        if rendre_partiel(fichier, sb, sortie, provisoire, journal):
            os.replace(provisoire, sortie)
            with open(fichier, "w", encoding="utf-8") as f:
                json.dump(sb, f, ensure_ascii=False)
            return sortie
    with open(fichier, "w", encoding="utf-8") as f:
        json.dump(sb, f, ensure_ascii=False)
    n = max(1, min(MACHINES_MAX, int(V_.get("rendu_machines") or 1)))
    duree = float(sb.get("duree") or 0)
    if n > 1 and os.environ.get("GITHUB_ACTIONS"):
        libres = places_libres()
        if libres is not None:
            journal(f"  machines GitHub libres : {libres} (sur {LIMITE_GITHUB} au plus pour un compte gratuit)")
            n = max(1, min(n, libres + 1))                              # (+1 : cette machine dessine aussi)
    # (12/12, Mongols : 4 rendus de cartes de 25 min chacun sur UNE machine) : toute vidéo est répartie, pas seulement la 3D
    # (cartes, motion design : le dessin ne dépend que de t, chaque morceau est identique d'une machine à l'autre)
    fait = None
    if n > 1 and duree >= 20 and os.environ.get("GITHUB_ACTIONS") and os.environ.get("GH_TOKEN"):
        try:
            fait = _rendre_reparti(fichier, sortie, n, duree, journal)
        except Exception as e:                                         # secours : tout ici, comme avant
            journal(f"  rendu réparti impossible ({str(e)[:120]}) : rendu sur cette machine")
    if not fait:
        fait = _rendre_local(fichier, sortie, journal)
    if sb.get("coupes_images") is not None:
        morceaux.decouper(sortie, sb, journal)                         # un morceau par phrase, pour les corrections
    return fait


def _lieu_date(x):
    """(06/12, Fort Hood : « …SAMEDI 6 DÉCEMBRE 202 », coupé à 40 signes au milieu de l'année) lieu et date coupés au MOT."""
    from .affichage import couper_au_mot
    return couper_au_mot(str(x or "").upper(), 48)
