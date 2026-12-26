"""(22/12, demande n° 6 de l'auteur) SCÈNES DESSINÉES des « Et si… ? » : le phénomène raconté par la phrase est DESSINÉ
(robot/rendu/schemas.js) au lieu de mots en très grand ou d'un pictogramme. Choix d'après les mots de la phrase, SANS IA :
une scène n'est posée que si la phrase raconte vraiment ce phénomène ; sinon la planche habituelle reste."""
import re

# (scène, état, ce que la phrase doit dire, ce qu'elle ne doit pas dire) — texte sans accents, en minuscules ; ordre = priorité
_ECLIPSE = r"(?:obscurci\w*|bloqu\w*|voil\w*|masqu\w*|assombri\w*|filtr\w*|reflech\w*|renvoi\w*|cach\w*|plong\w*)"
REGLES = [
    ("sismo", "calme", r"\b(?:aucun\w*|pas de|sans) (?:signe|risque|indice|preuve)[^.]{0,40}\b(?:eruption|seisme|reveil)|\beruption\b[^.]{0,30}\b(?:pas|improbable|tres faible)", None),
    ("volcan", "effondre", r"\b(?:toit|chambre|caldeira|volcan|sommet)\b[^.]{0,60}\b(?:s'effondr|s'ecroul|s'affaiss)|\b(?:s'effondr|s'ecroul)\w*[^.]{0,50}\b(?:chambre|caldeira|volcan)", None),
    ("coulee", "", r"\b(?:nuees? ardentes?|coulees? (?:pyroclastiques?|de (?:lave|debris|boue)|brulantes?)|pyroclastiques?)", None),
    ("volcan", "pression", r"\b(?:pression|chambre|reservoir|poche)s? (?:magmatiques?|de magma)|\bmagma\b[^.]{0,50}\b(?:monte|remont|accumul|pouss|gonfl)|\bsol\b[^.]{0,30}\b(?:se soulev|gonfl)", None),
    ("avions", "", r"\b(?:avions?|vols|trafic aerien|espace aerien|aeroports?)\b[^.]{0,70}\b(?:cloue|annul|ferm|bloqu|interdi|paralys|immobilis|suspend|a l'arret)|\b(?:cloue|annul|ferm|bloqu|paralys|immobilis)\w*[^.]{0,50}\b(?:avions?|vols|espace aerien|aeroports?)", None),
    ("nuage", "", r"\b(?:nuages?|panache|cendres?|poussieres?|suie|fumees?)\b[^.]{0,70}\b(?:s'etend|recouvr|couvr|se repand|envelopp|se propag|voyag|fait le tour|traverse)", None),
    ("volcan", "eruption", r"\b(?:eruption|explosion|volcan|supervolcan)\b[^.]{0,60}\b(?:proj|eject|crach|expuls|propuls|liber|explos|rejett)|\b(?:proj|eject|crach|expuls)\w*[^.]{0,60}\b(?:cendres|roches|lave|magma)|\b(?:super)?volcan\b[^.]{0,30}\b(?:se reveill|entr\w* en eruption|explos)", None),
    ("ombre", "eteint", r"\bsoleil\b[^.]{0,30}\b(?:s'etei\w*|disparai\w*|s'arret\w*)|\b(?:sans|plus de) (?:lumiere du )?soleil\b", None),
    ("ombre", "", r"\b(?:lumiere|rayonnement|rayons|soleil|ciel)\b[^.]{0,60}\b" + _ECLIPSE + r"|\b" + _ECLIPSE + r"\b[^.]{0,50}\b(?:lumiere|rayonnement|rayons|soleil|ciel)|\bobscurite (?:totale|mondiale|complete)", r"\blune\b|\breflecteur\b"),
    ("nuit", "", r"\bnuits?\b[^.]{0,50}\b(?:sombres?|noires?|obscures?)|\b(?:obscurite|noir) (?:de la nuit|nocturne)", r"\bsoleil\b|\belectri"),
    ("rotation", "", r"\bcess\w* de (?:freiner|ralentir)|\b(?:allongement|ralentissement|freinage)\b[^.]{0,130}\b(?:stopp|cess|s'arret|interromp)", None),
    ("rotation", "libre", r"\b(?:allongement|ralentissement|freinage)\b[^.]{0,130}\b(?:s'attenu|diminu|faibli|s'affaibl)", None),
    ("jour", "", r"\b(?:duree|longueur) (?:de nos |des |du |d'une? )(?:journees?|jours?)\b|\bnos (?:journees|jours) (?:n'|ne |dur|rest)", None),
    ("rotation", "arret", r"\bcentrifuge\b[^.]{0,60}\b(?:disparai|cess|s'annul|s'arret)", None),
    ("lune", "stop", r"\b(?:attraction|gravitation\w*|gravite|force)\b[^.]{0,90}\b(?:s'arret|cess|disparai|s'annul|s'evanoui|s'etei)", r"\bcentrifuge\b"),
    ("maree", "faible", r"\b(?:marees?|marnages?|vives-eaux|mortes-eaux)\b[^.]{0,100}\b(?:diminu|faible|perd|disparai|rédui|redui|s'affaibl|cess|plus basses?|s'arret)|\b(?:diminu|affaibl|redui)\w*[^.]{0,40}\bmarees?\b", r"\bsoleil\b"),
    ("maree", "soleil", r"\bmarees?\b[^.]{0,40}\bsoleil\b|\bsoleil\b[^.]{0,40}\bmarees?\b", None),
    ("maree", "", r"\bmarees? (?:montent|descendent|hautes?|basses?)\b", None),
    ("lune", "disparait", r"\blune\b[^.]{0,40}\b(?:disparai|s'evapor|n'exist|s'eloign|s'effac)", None),
    ("lune", "attraction", r"\blune\b[^.]{0,60}\b(?:attir|tire|stabilis|retien|attraction)|\battraction de la lune", None),
    ("rotation", "arret", r"\b(?:terre|planete|rotation)\b[^.]{0,50}\b(?:s'arret\w*(?: brusquement| net| d'un coup)?(?: de tourner)?|(?:cess|arret)\w* de tourner|s'immobilis)", None),
    ("rotation", "ralentit", r"\bfrottements?\b[^.]{0,80}\brotation\b|\b(?:rotation|jours|journees)\b[^.]{0,60}\b(?:ralenti|frein|allong|stopp|plus long)|\b(?:allongement|ralentissement|frein)\w*[^.]{0,50}\b(?:journees?|jours|rotation|terre)\b", r"\ballongement\b.*\b(?:stopp|cess)|\bcess\w* de (?:freiner|ralentir)"),
    ("axe", "vacille", r"\b(?:axe|inclinaison)\b[^.]{0,80}\b(?:vacill|bascul|oscill|chang|instable|dereg|vari|chancel)|\b(?:dereglement|bascule\w*|oscillation)[^.]{0,30}\baxe\b", None),
    ("axe", "", r"\baxe (?:terrestre|de la terre|de rotation|planetaire)\b", None),
    ("aimant", "inverse", r"\b(?:poles?|champ) magnetiques?\b[^.]{0,60}\b(?:s'invers|bascul|se retourn|permut)|\binversion (?:du champ )?magnetique|\bpole nord\b[^.]{0,40}\bpole sud\b", None),
    ("aimant", "faible", r"\b(?:champ magnetique|bouclier(?: magnetique)?|magnetosphere)\b[^.]{0,60}\b(?:affaibl|faibli|chut|diminu|perd|disparai|s'effondr|ne protege)|\baffaiblissement[^.]{0,30}magnetique", None),
    ("aimant", "", r"\b(?:champ magnetique|magnetosphere|bouclier magnetique)\b|\b(?:tempete|vent|particules?|eruption|ejection)s? (?:solaires?|de masse coronale)\b", None),
    ("ville", "", r"\b(?:electricite|electriques?|courant|lumieres|eclairage|transformateurs?|centrales?)\b[^.]{0,70}\b(?:coup|s'etei|s'arret|panne|disparai|saut|tomb|grill|s'effondr|detrui|hors service|noir)|\b(?:panne|coupure|black-?out|noir total)\b[^.]{0,30}\b(?:electri|courant|geant|general|mondial)?|\b(?:detrui|grill|coup|paralys)\w*[^.]{0,60}\b(?:reseaux? electriques?|electricite|transformateurs)", r"\b(?:atlantique|gulf stream|marins?|ocean\w*)\b"),
    ("reseau", "", r"\b(?:internet|reseaux? (?:mobiles?|informatiques?|telephoniques?|sociaux)|satellites|communications?|telephones?|gps|serveurs?|sites web|messageries?)\b[^.]{0,70}\b(?:coup|s'arret|panne|disparai|hors service|tomb|s'effondr|s'etei|muets?|perd|perturb|inaccessibl|bloqu|paralys|brouill)", None),
    ("mer", "tsunami", r"\b(?:mega-?)?tsunamis?\b|\bvagues? (?:geantes?|de \d+|haute)|\bmur d'eau\b", None),
    ("mer", "vide", r"\b(?:oceans?|mers?|eaux?)\b[^.]{0,50}\b(?:s'evapor|se vid|s'assech|bouill)|\bfond des oceans\b", r"\bboi\w*|\bbuv\w*"),
    ("mer", "monte", r"\b(?:niveau (?:de la mer|des mers|des oceans|marin)|mer|oceans?|eaux?)\b[^.]{0,60}\b(?:mont|elev|gagner|grimp|submerg|envahi|engloutir|noie|noy)|\b(?:submerg|englouti|inond|noy)\w*[^.]{0,60}\b(?:villes?|cotes?|littora|pays|terres|iles?|quartiers)", None),
    ("courant", "arret", r"\b(?:gulf stream|courants? (?:marins?|oceaniques?|chauds?)|amoc|circulation (?:oceanique|thermohaline|atlantique))\b[^.]{0,70}\b(?:s'arret|ralenti|s'effondr|affaibl|cess|stopp|disparai)", None),
    ("courant", "chaud", r"\b(?:gulf stream|courants? (?:marins?|oceaniques?|chauds?)|amoc|circulation (?:oceanique|thermohaline))\b", None),
    ("asteroide", "impact", r"\b(?:asteroide|meteorite|comete|impact|bolide)\b[^.]{0,70}\b(?:percut|frapp|heurt|s'ecras|creus|cratere|explos|liber|touch|souffl)|\b(?:onde de choc|cratere)\b", r"\bvolcan\w*|\beruption|\bmanqu|\bevit"),
    ("asteroide", "fonce", r"\b(?:asteroides?|meteorites?|cometes?)\b", r"\bdinosaures? (?:vivr|surviv|existe)"),
    ("trounoir", "", r"\b(?:trous? noirs?|spaghettifi\w*|horizon des evenements|singularite)\b", None),
    ("vitesse", "", r"\bvitesse de la lumiere\b|\bannees?-lumiere\b", None),
    ("gravite", "nulle", r"\b(?:sans|zero|absence de|plus de) (?:gravite|pesanteur)\b|\b(?:apesanteur|impesanteur|microgravite)\b|\b(?:flott\w*|decoll\w*)[^.]{0,40}\bobjets\b|\bobjets\b[^.]{0,40}\bflott", None),
    ("gravite", "forte", r"\b(?:gravite|pesanteur|poids)\b[^.]{0,50}\b(?:doubl|augment|plus fort|deux fois|ecras|\d+ % de plus)|\bpes\w* deux fois", None),
    ("corps", "reins", r"\breins?\b|\bdeshydrat\w*|\brenale?s?\b", None),
    ("corps", "coeur", r"\b(?:coeur|cardiaques?|arythmies?|tension arterielle)\b", r"\bau coeur d"),
    ("corps", "cerveau", r"\b(?:cerveau|cerebra\w*|hallucin\w*|memoire|neurones?|concentration mentale|somnol\w*)\b", r"\b(?:memoire collective|tubes?)\b"),
    ("air", "perdu", r"\b(?:atmosphere|oxygene|air)\b[^.]{0,60}\b(?:disparai|s'echapp|perd|s'effiloch|s'evanoui|arrach|manqu|s'epuis|se dissip|detrui)|\b(?:sans|plus d') ?(?:atmosphere|air|oxygene)\b|\bcouche d'ozone\b[^.]{0,60}\b(?:detrui|disparai|perd|rong|amput)|\bdetrui\w*[^.]{0,30}\bozone\b", None),
    ("air", "", r"\b(?:atmosphere|couche d'ozone)\b", r"\b(?:cendres|chut|refroidi|rechauff|entr\w+ dans l'atmosphere)\b"),
    ("gel", "", r"\bhiver (?:volcanique|nucleaire|d'impact|permanent|eternel|mondial)|\b(?:gel\w*|glac\w*|neige)\b[^.]{0,50}\b(?:recouvr|envahi|couvr|s'install)|\b(?:oceans?|lacs?|surface|sol)\b[^.]{0,40}\bgel(?:er\w*|e|ent)\b|\bere glaciaire\b", None),
    ("thermo", "baisse", r"\btemperatures?\b[^.]{0,70}\b(?:chut|baiss|tomb|descend|plong|perd|diminu|recul)|\b(?:refroidi\w*|refroidissement)\b", None),
    ("thermo", "deregle", r"\bclimat\w*\b[^.]{0,70}\b(?:chaoti|extrem|dereg|bouscul|instab)|\bdereglements? climatiques?\b", None),
    ("thermo", "hausse", r"\btemperatures?\b[^.]{0,70}\b(?:mont|augment|grimp|depass|hauss|atteind|bond)|\b(?:rechauff\w*|canicules?)\b|\bvariations climatiques\b", None),
    ("plantes", "fane", r"\b(?:plantes?|recoltes?|cultures|vegetation|forets?|vegetaux|photosynthese|fleurs|agriculture|champs|fruits)\b[^.]{0,70}\b(?:meur|mour|disparai|detrui|s'effondr|s'arret|chut|perd|fan|cess|diminu|echou|baiss|rar)|\b(?:detrui|ravag|tu)\w*[^.]{0,60}\b(?:vegetation|recoltes?|cultures|forets?)|\bfamines?\b", None),
    ("plantes", "pousse", r"\b(?:plantes?|vegetation|forets?|nature)\b[^.]{0,50}\b(?:repouss|reprend|envahi|renai|pouss)", None),
    ("foule", "baisse", r"\b(?:population|humanite|habitants|personnes|especes|humains|dinosaures|abeilles|mammouths)\b[^.]{0,60}\b(?:mour|meur|disparai|s'effondr|perdr?\b|chut|decim|s'etein|perir)", None),
    ("foule", "hausse", r"\b(?:population|humanite|habitants)\b[^.]{0,60}\b(?:doubl|augment|passe\w* a|grimp|attei|explos)|\bmilliards (?:d'habitants|d'humains|de personnes)\b", None),
    ("sismo", "secousse", r"\b(?:seismes?|tremblements? de terre|secousses?|magnitude)\b", None),
    ("volcan", "calme", r"\b(?:super)?volcans?\b|\bcaldeira\b", None),
]
# ce qui est écrit sous la scène quand la phrase ne dit pas de chiffre (vrai par construction : la phrase raconte cet état)
LEGENDES = {
    "sismo": "Aucun signe d'éruption", "sismo/secousse": "La terre tremble", "volcan/effondre": "Le toit s'effondre", "coulee": "Nuée brûlante",
    "volcan/pression": "Le magma pousse", "volcan/eruption": "L'éruption", "volcan/calme": "Le volcan dort", "avions": "Avions cloués au sol",
    "nuage": "Le nuage s'étend", "ombre/eteint": "Plus de Soleil", "ombre": "La lumière est bloquée", "nuit": "Des nuits noires",
    "lune/stop": "Plus d'attraction", "lune/disparait": "La Lune disparaît", "lune/attraction": "La Lune attire l'eau",
    "maree/faible": "Les marées s'effondrent", "maree/soleil": "La marée du Soleil", "maree": "La marée", "rotation/arret": "La Terre s'arrête",
    "rotation/ralentit": "La rotation ralentit", "rotation/libre": "Bien moins freinée", "rotation": "Plus rien ne la freine", "axe/vacille": "L'axe vacille", "axe": "L'axe de la Terre",
    "aimant/inverse": "Les pôles s'inversent", "aimant/faible": "Le bouclier faiblit", "aimant": "Le bouclier magnétique", "ville": "Plus de courant",
    "reseau": "Réseau coupé", "mer/tsunami": "La vague géante", "mer/vide": "L'océan se vide", "mer/monte": "La mer monte",
    "courant/arret": "Le courant s'arrête", "courant/chaud": "Le tapis roulant de l'océan", "asteroide/impact": "L'impact",
    "asteroide/fonce": "L'astéroïde approche", "trounoir": "Le trou noir", "vitesse": "Vitesse de la lumière", "gravite/nulle": "Tout flotte",
    "gravite/forte": "Tout pèse plus lourd", "corps/reins": "Les reins", "corps/coeur": "Le cœur", "corps/cerveau": "Le cerveau",
    "air/perdu": "L'air disparaît", "air": "L'atmosphère", "gel": "Le grand froid", "thermo/baisse": "La température chute",
    "jour": "La durée du jour", "thermo/deregle": "Un climat instable", "thermo/hausse": "Le climat se dérègle", "plantes/fane": "Les plantes meurent", "plantes/pousse": "La nature repousse",
    "foule/baisse": "Une population décimée", "foule/hausse": "Toujours plus nombreux",
}
_NEG = re.compile(r"\b(?:ne|aucune?|jamais|pas|sans que|n')\s?(?:\w+\s){0,4}$")
SUR_PLACE = {"mot", "objet", "chiffres", "lieu", "liste", "bourse", "personne", "duree", "chronologie"}      # planches remplacées par une scène


def _plat(t):
    import unicodedata
    t = str(t or "").replace("œ", "oe").replace("’", "'").lower()
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def scenes_de(phrase):
    """Toutes les scènes que la phrase raconte, la plus précise d'abord."""
    t, out = _plat(phrase), []
    for scene, etat, oui, non in REGLES:
        m = re.search(oui, t)
        if not m or (non and re.search(non, t)):
            continue
        # « la Terre ne s'arrêterait pas de tourner » : l'état raconté n'arrive pas
        if etat and scene != "sismo" and (_NEG.search(t[:m.start()]) or re.search(r"\bn(?:e |')(?!plus\b)\S+(?: \S+)? (?:pas|jamais)\b", m.group(0) + t[m.end():m.end() + 25])):
            continue
        if (scene, etat) not in out:
            out.append((scene, etat))
    return out


def legende(phrase, scene="", etat=""):
    """(valeur, texte) écrits sous la scène : le chiffre dit et ce qu'il compte ; sinon l'état montré en 2 à 4 mots."""
    from . import explication as X
    pl = X.planche_chiffre(phrase)
    if pl and pl.get("infos"):
        i = pl["infos"][0]
        texte = X._court(i.get("texte"), 34)
        if not texte or X.verbe_conjugue(texte.split()[0]):      # (« 23,44 ° POURRAIT VACILLER »)
            texte = LEGENDES.get(f"{scene}/{etat}") or LEGENDES.get(scene, "")
        return str(i.get("valeur") or "")[:22], texte
    return "", LEGENDES.get(f"{scene}/{etat}") or LEGENDES.get(scene, "")


def planche(phrase, k, prises=None):
    """La planche dessinée de la phrase, ou None (rien de sûr, ou scènes déjà montrées dans la vidéo). `prises` : {(scène, état) :
    phrase où elle a été montrée} ; elle ne revient que 3 phrases plus loin au moins, et avec un CHIFFRE à montrer."""
    prises = prises or {}
    for scene, etat in scenes_de(phrase):
        valeur, texte = legende(phrase, scene, etat)
        if (scene, etat) in prises and not (valeur and k - prises[(scene, etat)] >= 3):
            continue
        return dict(forme="schema", scene=scene, etat=etat, valeur=valeur, texte=texte, phrases=[k])
    return None


def montre(pl, phrase):
    return (pl.get("scene"), pl.get("etat") or "") in scenes_de(phrase)


def dessiner(planches, script):
    """Remplace les écrans de mots, d'objet ou de chiffre par la scène du phénomène ; jamais deux fois la même scène dans
    la vidéo ; une planche demandée par l'auteur (« voulue ») n'est jamais remplacée."""
    if script.get("format") != "et_si":
        return planches
    from . import explication as X
    ph, prises, out = script["phrases"], {}, []
    for pl in planches:
        ks = pl.get("phrases") or []
        if pl.get("voulue") or not ks or pl.get("forme") not in SUR_PLACE | {"schema"}:
            out.append(pl)
            continue
        for k in ks:
            n = planche(ph[k]["ecrit"], k, prises) if 0 <= k < len(ph) - 1 else None
            if n:
                prises[(n["scene"], n["etat"])] = k
                out.append(dict(n, chapitre=pl.get("chapitre", "")))
            elif pl.get("forme") == "schema":            # scène déjà montrée et rien d'autre : planche sûre habituelle
                out.append(dict(X._nettoyer(X.planche_chiffre(ph[k]["ecrit"]) or X.planche_mot(ph[k]["ecrit"]),
                                            "chiffres" if X.planche_chiffre(ph[k]["ecrit"]) else "mot"),
                                phrases=[k], chapitre=pl.get("chapitre", "")))
            elif out and out[-1].get("_src") == id(pl):
                out[-1]["phrases"] = out[-1]["phrases"] + [k]
            else:
                out.append(dict(pl, phrases=[k], _src=id(pl)))
    for pl in out:
        pl.pop("_src", None)
    return out
