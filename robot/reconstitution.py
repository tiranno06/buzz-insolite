"""Reconstitution 3D PLAN PAR PLAN de l'événement, de A à Z (demande de l'auteur du 27/11 : « reconstitue les scènes
exactement comme elles se sont déroulées, de A à Z, comme les chaînes qu'on a vues »).

Avant : la petite IA donnait 1 ou 2 actions ; le robot complétait avec des mots-clés. Maintenant une IA écrit le SCÉNARIO de
la reconstitution comme un story-board de cinéma : le décor exact (autoroute, usine, port…), chaque véhicule / bâtiment /
personne avec sa place de départ (voie, distance), puis UN PLAN PAR PHRASE : qui fait quoi (avancer, freiner, déraper,
percuter, se renverser, déverser, brûler, exploser, s'effondrer, arroser, fuir…), d'où on le filme (large, de côté, de
face, du dessus, en suivant, de l'intérieur) et l'étiquette à l'écran. Le robot vérifie TOUT :
  - chaque objet, action, décor et angle existe dans la bibliothèque 3D ;
  - chaque action vient d'une phrase qui la raconte (pas d'action sans phrase, phrases dans l'ordre) ;
  - une étiquette ne contient pas de chiffre absent du texte ;
  - les étapes que le texte raconte et que l'IA aurait oubliées sont ajoutées (`gabarits._completer`).
Ce qui n'est pas dit par les articles (la voie exacte, la couleur) reste simple et la vidéo l'annonce : « positions
approximatives ».
"""
import re

from . import ia

OBJETS = ("voiture", "camion", "citerne", "bus", "moto", "camionnette", "taxi", "police", "ambulance", "pompiers", "avion",
          "helico", "bateau", "train", "personne", "foule", "batiment", "entrepot", "immeuble", "maison", "batiment_officiel", "arbre",
          "hopital", "banque", "magasin", "residence", "feu_tricolore", "panneau",
          "muret", "mur", "bulldozer", "barriere_chantier", "cloture_chantier", "benne", "poteau", "panneau_stop", "panneau_danger", "portique", "lampadaire", "pile_pont", "gyrophare_chantier", "usine_batiment", "cheminee", "cuve", "chateau_eau", "eolienne", "panneaux_solaires", "fusee", "satellite", "sur_mesure", "chien", "chat", "loup", "renard", "cheval", "vache", "mouton", "cochon", "lama", "zebre", "aigle", "oiseau", "poussin", "poisson", "piranha", "baleine")
ACTIONS = ("avancer", "freiner", "changer_voie", "deraper", "tonneau", "heurter", "se_coucher", "deverser", "bruler",
           "exploser", "effondrer", "tomber", "voler", "couler", "arroser", "fuir", "apparaitre", "disparaitre",
           "inonder", "trembler", "tempete", "rejoindre", "emmener", "parler")
DECORS = ("autoroute", "route", "ville", "place", "usine", "foret", "mer", "port", "plage", "piste", "voie_ferree", "campagne", "stade", "montagne", "desert", "riviere", "aeroport", "gare", "tribunal", "interieur", "ferme", "espace")
CADRES = ("large", "cote", "face", "dessus", "suivi", "interieur", "maquette")
MOMENTS = ("jour", "soir", "nuit")

CONSIGNE = """Tu es le réalisateur d'une RECONSTITUTION 3D d'un événement RÉEL (fait divers, sauvetage, animal, sport, procès,
découverte, exploit…), comme les reconstitutions des journaux télévisés : on doit voir ce qui s'est VRAIMENT passé, tel quel.
On te donne les phrases numérotées de la vidéo et les articles. Écris le scénario de la reconstitution, de A à Z, PLAN PAR
PLAN, en suivant EXACTEMENT les faits des articles (ordre, qui fait quoi, où). N'invente aucun fait : si un détail n'est pas
dit (voie, couleur), choisis le plus simple. Réponds uniquement en JSON :
{"decor": "autoroute" | "route" | "ville" | "place" | "usine" | "mer" | "port" | "plage" | "piste" | "voie_ferree" | "campagne" |
           "stade" | "montagne" | "desert" | "riviere" | "aeroport" | "gare" | "tribunal" | "interieur" | "ferme" | "espace",
 "moment": "jour" | "soir" | "nuit",
 "objets": [{"id": "citerne", "type": "citerne", "role": "le camion-citerne", "voie": 2, "position": -40}],
 "plans": [{"phrase": 2, "cadre": "suivi", "actions": [{"objet": "citerne", "faire": "avancer", "vers_position": 0}],
            "etiquette": "PÉRIPHÉRIQUE DU CAIRE"}]}
Règles :
- "objets" : TOUT ce qui est PHYSIQUEMENT sur place et joue un rôle (véhicules, bâtiments, personnes, secours) ; jamais une
  personne qui en parle de loin (président, ministre, agence, journaliste). Deux objets ne sont jamais au même endroit. Types : voiture, camion, citerne, bus, moto,
  camionnette, taxi, police, ambulance, pompiers, avion, helico, bateau, train, personne, foule, batiment, entrepot (dépôt,
  hangar, usine), immeuble, maison, hopital, banque, magasin, residence, feu_tricolore, panneau,
  batiment_officiel, arbre, muret, mur, bulldozer (engin qui déblaie), fusee, satellite, barriere_chantier, cloture_chantier, benne, poteau,
  panneau_stop, panneau_danger, portique (autoroute), lampadaire, pile_pont, usine_batiment, cheminee, cuve, chateau_eau, eolienne,
  et les ANIMAUX : chien, chat, loup, renard, cheval, vache,
  mouton, cochon, lama, zebre, aigle, oiseau, poussin, poisson, piranha, baleine. "voie" : 1 à 3 (sens de circulation de la caméra), "position" : mètres le long de la
  route (l'événement se passe vers 0 ; ce qui arrive plus tard part de -80 ou plus loin). Bâtiment, usine : "position" 0.
- "plans" : un plan pour CHAQUE phrase qui raconte l'événement (du début à la fin des faits, dans l'ordre), avec l'action
  que cette phrase raconte. Actions : avancer {vers_position}, freiner {vers_position}, changer_voie {vers_voie}, deraper,
  tonneau, heurter {cible}, se_coucher, deverser (fuite de carburant), bruler, exploser, effondrer, tomber, voler
  {altitude}, couler, arroser {cible} (pompiers), fuir (personnes qui s'enfuient), apparaitre, disparaitre.
  Un véhicule qui percute un autre : "heurter" avec "cible". Les secours qui arrivent : "avancer" vers -20.
- "cadre" : large (vue d'ensemble), cote (au ras du sol, de côté : un choc), face (un véhicule qui se renverse), dessus
  (vu du ciel : une fuite, une foule), suivi (on suit un véhicule qui roule), interieur (vue du conducteur), maquette (vue
  d'en haut, en biais, d'un bâtiment ou d'un quartier).
- "decor" : le VRAI lieu (stade pour un match, tribunal pour un procès, montagne, désert, rivière, aéroport, gare, ferme,
  intérieur = magasin / restaurant / classe / maison, espace = en orbite) ; un animal se montre avec son espèce exacte.
- "etiquette" : 3 à 24 signes en majuscules, un fait de la phrase (« 120 KM/H », « LA FUITE », « 22 H 40 ») ou "".
RECONSTITUTION INTÉGRALE (exigence de l'auteur du 04/12) : TOUT l'événement est construit, chaque élément de la scène et
chaque étape, dans son entièreté :
- le LIEU tel qu'il est : routes et leur sens (une route qui CROISE la voie ferrée à un passage à niveau, un pont, un
  carrefour), rails, barrières, feux, quai, rive, bâtiments réels, végétation ; une route qui croise l'axe principal se
  construit avec un objet "sur_mesure" (une "plaque" longue tournée de 90°) ;
- chaque personne, véhicule, animal, objet dont parlent les faits, à sa vraie place ("z" : mètres sur le côté de l'axe,
  0 = sur l'axe ; "cap" : direction en degrés, 90 = elle traverse l'axe) ;
- chaque geste raconté : "rejoindre" {cible} (aller jusqu'à quelqu'un), "emmener" {cible, vers_position, vers_z} (tirer,
  porter, sortir quelqu'un ou quelque chose d'un endroit : les deux bougent ensemble), "heurter" {cible} (la VRAIE cible
  dite : une barrière, un mur, un arbre — pas un autre véhicule si le texte ne le dit pas), "se_coucher" (tomber au sol),
  "parler" (une personne qui parle, témoigne, accuse, répond, annonce : À LA PHRASE où le texte le dit) ;
- CHAQUE phrase a son plan ET quelque chose qui se passe dans la 3D : la personne dont parle la phrase bouge (parler,
  avancer, rejoindre…) et la caméra va sur elle ; jamais une phrase où rien ne bouge ;
- ce qui n'existe pas dans la liste des types se FABRIQUE : {"id": "barriere_pn", "type": "sur_mesure", "nom": "barrière du
  passage à niveau", "mobile": false, "position": 0, "z": 4, "cap": 0, "pieces": [{"forme": "boite" | "cylindre" | "sphere" |
  "cone" | "plaque", "taille": [longueur, hauteur, largeur], "pos": [x, y, z], "rot": degrés autour de la verticale,
  "couleur": "#rrggbb"}]} (mètres, 2 à 30 pièces, vraies proportions et vraies couleurs : barrière rouge et blanche,
  cabine, échafaudage, brancard, grue, tente, bateau pneumatique, statue…) ;
- un lieu qui n'est PAS celui de l'événement (l'hôpital où on soigne ensuite, un tribunal plus tard) n'est jamais posé dans
  la scène ; ce qui se passe après, ailleurs, n'a pas d'action.
Exemple (sauvetage sur une voie ferrée) : objets "train" (voie 1, -150), "moto" (position 0, z 30, cap -90), "route_pn"
(sur_mesure : plaque grise 7 × 0,05 × 90 tournée de 90°), "barriere_pn" (sur_mesure rouge et blanche, z 5), "victime"
(personne), "sauveteur" (personne, z 25) ; plans : moto avancer vers_position 0 vers_z 5 ; moto heurter barriere_pn ;
victime apparaitre sur les rails puis se_coucher ; sauveteur rejoindre victime ; sauveteur emmener victime vers_z 8 ;
train avancer vers_position 120 (il passe là où était la victime) puis freiner.
Exemple (accident) : objets citerne (voie 2, -40) et voiture (voie 3, -60) ; plans : phrase 2 suivi avancer citerne ;
phrase 3 cote voiture heurter citerne ; phrase 4 face citerne se_coucher ; phrase 5 dessus citerne deverser ; phrase 6
large citerne bruler ; phrase 8 large ambulance avancer vers -20."""


def _num(x, defaut=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return defaut


def _chiffres(t):
    return set(re.findall(r"\d+", str(t)))


FORMES = ("boite", "cylindre", "sphere", "cone", "plaque")
PIECES_MAX = 30


def _couleur(c):
    c = str(c or "").strip()
    return c if re.fullmatch(r"#[0-9a-fA-F]{6}", c) else "#9aa0a6"


def pieces_sures(pieces):
    """Pièces d'un objet FABRIQUÉ (04/12, « tout doit être créé même si ce n'est pas un modèle en mémoire ») : formes simples
    connues, tailles réelles bornées (5 cm à 300 m), position autour de l'objet (60 m au plus), couleur #rrggbb."""
    out = []
    for p in pieces if isinstance(pieces, list) else []:
        if not isinstance(p, dict) or p.get("forme") not in FORMES:
            continue
        t = p.get("taille") if isinstance(p.get("taille"), list) else []
        t = [max(0.05, min(300.0, _num(v, 1.0))) for v in (t + [1, 1, 1])[:3]]
        pos = p.get("pos") if isinstance(p.get("pos"), list) else []
        pos = [max(-60.0, min(60.0, _num(v, 0.0))) for v in (pos + [0, 0, 0])[:3]]
        out.append(dict(forme=p["forme"], taille=[round(v, 2) for v in t], pos=[round(v, 2) for v in pos],
                        rot=round(_num(p.get("rot"), 0.0) % 360, 1), couleur=_couleur(p.get("couleur"))))
        if len(out) >= PIECES_MAX:
            break
    return out


def taille_sur_mesure(pieces):
    """Encombrement au sol (m) d'un objet fabriqué : la plus grande étendue de ses pièces."""
    if not pieces:
        return 2.0
    xs = [p["pos"][0] - p["taille"][0] / 2 for p in pieces] + [p["pos"][0] + p["taille"][0] / 2 for p in pieces]
    zs = [p["pos"][2] - p["taille"][2] / 2 for p in pieces] + [p["pos"][2] + p["taille"][2] / 2 for p in pieces]
    return round(max(max(xs) - min(xs), max(zs) - min(zs), 0.3), 2)


def valider(d, script, journal=print):
    """Scénario propre et sûr, ou None s'il n'en reste rien d'utilisable."""
    if not isinstance(d, dict):
        return None
    n = len(script["phrases"])
    dits = [p["ecrit"] for p in script["phrases"]]
    connus = _chiffres(" ".join(dits))
    objets, vus = [], set()
    for o in d.get("objets") or []:
        if not isinstance(o, dict) or o.get("type") not in OBJETS or not o.get("id") or str(o["id"]) in vus:
            continue
        vus.add(str(o["id"]))
        from . import affichage                          # (06/12, Nvidia r5) la voix qui raconte n'est pas un personnage
        if affichage.est_narrateur(o):
            continue
        if re.search(r"bulldozer|pelleteuse|engin|d[ée]blai|grue", f"{o['id']} {o.get('role') or ''}".lower()) and o["type"] in (
                "camion", "camionnette", "voiture"):
            o["type"] = "bulldozer"                     # (Gizeh r5 du 28/11 : le « bulldozer » était une camionnette)
        x = dict(id=str(o["id"])[:20], type=o["type"], role=affichage.couper_au_mot(affichage.sans_identifiant(str(o.get("role") or o.get("nom") or "")), 28),
                 voie=int(min(3, max(1, _num(o.get("voie"), 1)))), position=max(-400.0, min(200.0, _num(o.get("position"), 0))))
        if _num(o.get("z")) is not None:                  # place libre sur le côté (04/12 : passage à niveau, berge, quai…)
            x["z"] = max(-150.0, min(150.0, _num(o["z"])))
        if _num(o.get("cap")) is not None:
            x["cap"] = _num(o["cap"]) % 360
        if o["type"] == "sur_mesure":                     # (04/12) ce que la bibliothèque n'a pas est FABRIQUÉ pièce par pièce
            pieces = pieces_sures(o.get("pieces"))
            if not pieces:
                journal(f"  reconstitution : « {x['id']} » sur mesure sans pièce utilisable → retiré")
                vus.discard(str(o["id"]))
                continue
            x.update(pieces=pieces, mobile=bool(o.get("mobile")), nom=str(o.get("nom") or x["role"] or x["id"])[:40])
        objets.append(x)
    # ni les personnes qui ne sont PAS sur place (président qui « salue », agence qui annonce : Iowa du 27/11)…
    objets = [o for o in objets if not (o["type"] in ("personne", "foule") and re.search(
        r"pr[ée]sident|ministre|gouvernement|agence|porte-parole|epa\b|trump|biden|macron|maire|pr[ée]fet|journalist|t[ée]l[ée]spect",
        f"{o['id']} {o['role']}".lower()))]
    # … ni deux objets au même endroit (4 entrepôts empilés à la position 0, Iowa du 27/11 : débris coincés dans les murs)
    BATI = ("batiment", "entrepot", "immeuble", "maison", "batiment_officiel", "hopital", "banque", "magasin", "residence")
    batis, voies = [], {}
    for o in objets:
        if o["type"] in BATI:                           # bâtiments côte à côte, 46 m d'écart
            while any(abs(o["position"] - x) < 46 for x in batis):
                o["position"] += 46
            batis.append(o["position"])
        elif o["type"] not in ("personne", "foule", "arbre", "muret", "mur", "sur_mesure") and "z" not in o:   # véhicules : l'un derrière l'autre sur leur voie
            prises = voies.setdefault(o["voie"], [])
            while any(abs(o["position"] - x) < 9 for x in prises):
                o["position"] -= 11
            prises.append(o["position"])
    if not objets:
        return None
    ids = {o["id"] for o in objets}
    plans, derniere = [], 0
    for p in sorted([p for p in d.get("plans") or [] if isinstance(p, dict)], key=lambda p: _num(p.get("phrase"), 99)):
        ph = int(_num(p.get("phrase"), -1))
        if not 1 <= ph < n - 1 or ph < derniere:            # ni l'accroche (gérée à part), ni la question, et dans l'ordre
            continue
        acts = []
        for a in p.get("actions") or []:
            if not isinstance(a, dict) or a.get("faire") not in ACTIONS or a.get("objet") not in ids:
                continue
            if a["faire"] in ("heurter", "arroser", "rejoindre", "emmener") and a.get("cible") not in ids - {a["objet"]}:
                continue
            typ_o = next((o["type"] for o in objets if o["id"] == a["objet"]), "")
            if a["faire"] in ("voler", "tomber") and typ_o not in ("avion", "helico", "aigle", "oiseau", "fusee", "satellite"):
                journal(f"  reconstitution, phrase {ph} : « {typ_o} » ne vole pas → action retirée")
                continue                                # (Gizeh, 27/11 : « la fumée s'élève » → le camion-citerne montait à 20 m)
            x = dict(objet=a["objet"], faire=a["faire"], phrase=ph)
            for cle in ("vers_position", "altitude"):
                if _num(a.get(cle)) is not None:
                    x[cle] = max(-400.0, min(200.0, _num(a[cle])))
            if _num(a.get("vers_z")) is not None:
                x["vers_z"] = max(-150.0, min(150.0, _num(a["vers_z"])))
            if a.get("vers_voie") is not None:
                x["vers_voie"] = int(min(3, max(1, _num(a.get("vers_voie"), 1))))
            if a.get("cible"):
                x["cible"] = a["cible"]
            acts.append(x)
        etiq = re.sub(r"\s+", " ", re.sub(r"[^\w' /:.,%-]", "", str(p.get("etiquette") or "").replace("_", " "))).strip().upper()
        if len(etiq) > 24:                          # (Gizeh r8 : « RENVERSEMENT DU POIDS LO ») jamais un mot coupé
            etiq = re.sub(r"\s+(DU|DE|DES|LA|LE|LES|D'|L'|AU|AUX|ET|EN|A|À)$", "", etiq[:25].rsplit(" ", 1)[0]).strip()
        if etiq and (not re.search(r"[AEIOUYÀÂÉÈÊËÎÏÔÙÛ]", etiq) or re.search(r"\b[A-Z]{2,}_", etiq)):
            etiq = ""                                   # (« PAS_DE_LEAD », Iowa du 27/11 : étiquette en anglais / code)
        if etiq and not _chiffres(etiq) <= connus:
            journal(f"  reconstitution, phrase {ph} : étiquette « {etiq} » avec un chiffre inventé → retirée")
            etiq = ""
        cadre = p.get("cadre") if p.get("cadre") in CADRES else None
        types = {o["id"]: o["type"] for o in objets}
        if cadre == "interieur" and not any(types.get(a["objet"]) in ("voiture", "camion", "citerne", "bus", "camionnette", "taxi", "train", "moto")
                                            for a in acts):
            cadre = "suivi"                             # vue du conducteur : seulement depuis un véhicule (drone de l'Iowa, 27/11)
        if acts or etiq:
            plans.append(dict(phrase=ph, actions=acts, cadre=cadre, etiquette=etiq))
            derniere = ph
    if not any(p["actions"] for p in plans):
        return None
    return dict(decor=d.get("decor") if d.get("decor") in DECORS else None, moment=d.get("moment") if d.get("moment") in MOMENTS else None,
                objets=objets, plans=plans)


CONSIGNE_INTEGRALE = """Tu RELIS le scénario d'une reconstitution 3D d'un événement RÉEL, face au texte de la vidéo et aux
articles. La reconstitution doit montrer TOUT l'événement, dans son entièreté. Cherche :
1) les éléments du LIEU qui manquent (route qui croise, passage à niveau, barrière, pont, quai, rive, bâtiment cité…) ;
2) chaque personne, véhicule, animal ou objet SUR PLACE dont parlent les faits et qui n'est pas dans "objets" ;
3) chaque geste raconté qui n'est pas joué (quelqu'un court vers, tire, porte, sort, soigne, tombe, saute, freine…) ;
4) les ERREURS : mauvaise cible d'un choc, objet au mauvais endroit (sur les rails, sur la route), lieu d'APRÈS posé dans la
   scène (hôpital, tribunal), action inventée, ordre faux.
Puis rends le scénario COMPLET et CORRIGÉ, au même format que celui reçu (mêmes clés "decor", "moment", "objets", "plans"),
avec les objets "sur_mesure" fabriqués pièce par pièce pour ce qui n'existe pas dans les types. N'invente AUCUN fait.
Réponds uniquement en JSON : {"manques": ["ce qui manquait ou était faux, en quelques mots"], "decor": …, "moment": …,
"objets": […], "plans": […]}"""


def _resume(r):
    return {"decor": r.get("decor"), "moment": r.get("moment"), "objets": r["objets"],
            "plans": [dict(phrase=p["phrase"], cadre=p.get("cadre"), etiquette=p.get("etiquette") or "",
                           actions=[{k: v for k, v in a.items() if k != "phrase"} for a in p["actions"]]) for p in r["plans"]]}


def relire(r, script, articles, journal=print, auteur=""):
    """2e passe (04/12, vidéo du sauvetage de Da Nang : pas de passage à niveau, deux motos qui se percutent au lieu de la
    barrière, le sauveteur qui ne bouge jamais, l'hôpital posé sur les rails) : une autre IA liste ce qui manque ou ce qui
    est faux et rend le scénario complet. Gardé seulement s'il est valable et ne perd aucune phrase jouée."""
    import json
    phrases = "\n".join(f"{i}. {p['ecrit']}" for i, p in enumerate(script["phrases"]))
    faits = " ".join(f"{a.get('titre', '')} {a.get('texte') or ''}" for a in articles or [])[:7000]
    question = f"PHRASES :\n{phrases}\n\nSCÉNARIO :\n{json.dumps(_resume(r), ensure_ascii=False)}\n\nARTICLES :\n{faits}"
    d = None
    for exclure in ((auteur.split(":")[0],) if auteur else (), ()):      # une AUTRE IA que l'auteur, sinon la même
        try:
            d, qui = ia.demander_json(CONSIGNE_INTEGRALE, question, temperature=0.2, max_tokens=9000, journal=journal,
                                      grand=True, exclure=exclure)
            break
        except Exception as e:
            erreur = str(e)[:80]
    if d is None:
        journal(f"  relecture du scénario impossible ({erreur})")
        return r
    nouveau = valider(d, script, journal)
    joues = lambda x: {p["phrase"] for p in x["plans"] if p["actions"]}
    if not nouveau or not joues(r) <= joues(nouveau) | {0}:
        journal(f"  relecture du scénario par {qui} : version moins complète, la 1re est gardée")
        return r
    m = [str(x)[:80] for x in d.get("manques") or [] if str(x).strip()][:8]
    ajoutes = [o["id"] for o in nouveau["objets"] if o["id"] not in {x["id"] for x in r["objets"]}]
    journal(f"  🧩 relecture du scénario par {qui} : {len(m)} manque(s) corrigé(s)" + (f" ({' ; '.join(m)})" if m else "")
            + (f" · ajoutés : {', '.join(ajoutes)}" if ajoutes else ""))
    return nouveau


def ecrire(script, articles, journal=print):
    """Scénario de reconstitution validé, ou None (IA indisponible, rien d'utilisable)."""
    phrases = "\n".join(f"{i}. {p['ecrit']}" for i, p in enumerate(script["phrases"]))
    faits = " ".join(f"{a.get('titre', '')} {a.get('texte') or ''}" for a in articles or [])[:7000]
    try:
        d, qui = ia.demander_json(CONSIGNE, f"PHRASES :\n{phrases}\n\nARTICLES :\n{faits}", temperature=0.3, max_tokens=9000, journal=journal, grand=True)
    except Exception as e:
        journal(f"  scénario de reconstitution impossible ({str(e)[:80]})")
        return None
    r = valider(d, script, journal)
    if r:
        r = relire(r, script, articles, journal, auteur=qui)
        journal(f"  scénario de reconstitution par {qui} : décor {r['decor']} · {len(r['objets'])} objet(s) · "
                f"{len(r['plans'])} plan(s) · {sum(len(p['actions']) for p in r['plans'])} action(s)")
    else:
        journal(f"  scénario de reconstitution de {qui} inutilisable : recette automatique")
    return r
