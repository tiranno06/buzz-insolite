"""Le RÉALISATEUR des vidéos « L'Histoire en cartes » (13/12, l'auteur après la 1re vraie vidéo des Mongols : « on reste sur
la carte du monde… j'aurais préféré quelque chose de beaucoup plus vivant : à chaque action, un gros zoom réaliste avec
l'action qui correspond au texte, puis un dézoom où on revoit la carte avec les territoires qui s'agrandissent »).

Deux niveaux de plans qui s'enchaînent :
- la CARTE (histoire.py) : on situe, l'empire grandit, les années défilent ;
- la PLONGÉE (rendu/plongee.js) : à chaque action racontée, la caméra plonge sur le VRAI lieu (vraies coordonnées, vrai
  relief sur GitHub) et montre l'action en 3D façon maquette animée : cavaliers au galop dans la vraie direction, siège,
  bataille, rassemblement, couronnement, mort du chef, partage… puis remonte vers la carte.

1. `PLANS` : le CATALOGUE des plans. Chaque plan = ce que dit le texte (mots), ce qu'on montre, la caméra, le son.
2. `REGLES` : le LIVRE DU RÉALISATEUR (règles numérotées, appliquées à TOUTES les vidéos d'histoire ; « oui » = vérifiée
   par le code et par les tests).
3. `mettre_en_scene(anim, script)` : après les cartes, chaque phrase reçoit son plan (règles + choix de l'auteur sur le
   story-board), son lieu réel, sa direction, son décor ; les plongées sont posées entre les cartes.
4. `resume(anim, script)` : le story-board lisible (site : une ligne par phrase, une image, « ✅ OK » / « ✏️ Changer »).
5. `appliquer_choix(script, reponse)` : les changements de l'auteur (plan d'une phrase, remarque) gardés pour toujours
   dans la vidéo (`script["_plans_auteur"]`).
Rien n'est inventé : un lieu vient du texte, des sources, des données de batailles / villes (GeoNames, Pleiades,
Wikidata) ou du territoire de la carte ; un plan montre une action que la phrase RACONTE.
"""
import copy
import json
import math
import os
import re
import unicodedata

# ------------------------------------------------------------------ 1. LE CATALOGUE DES PLANS
# code → nom (site), ce qu'on voit, mots du texte (racines, sans accents), caméra, son, moment, part de la phrase en plongée
from .cinema import PAS_LA_MER  # noqa: E402

PLANS = {
    "accroche":     dict(nom="Accroche", voit="la charge la plus spectaculaire, droit vers la caméra, puis la caméra s'envole jusqu'à la carte",
                         mots=(), camera="charge", son="galop", moment="jour", part=0.62),
    "chevauchee":   dict(nom="Chevauchée", voit="une colonne de cavaliers au galop dans la VRAIE direction, filmée de côté",
                         mots=(r"galop", r"chevauch", r"fonce", r"se lance", r"part a la conquete", r"marche (sur|vers)", r"avance vers",
                               r"lance (ses|son|une) (armee|troupe|cavalier|offensive)", r"traque", r"poursui", r"(vers|a) l'(ouest|est)\b",
                               r"campagne militaire", r"expedition"),
                         camera="travelling", son="galop", moment="jour", part=0.66),
    "invasion":     dict(nom="Invasion", voit="plusieurs colonnes qui déferlent sur le pays, poussière, villages en flammes au loin",
                         mots=(r"envahi", r"invasion", r"deferl", r"relance(nt)? l'offensive", r"offensive", r"ravag", r"deverse"),
                         camera="survol", son="galop", moment="jour", part=0.66),
    "siege":        dict(nom="Siège", voit="la ville et ses murailles, les catapultes, les flèches enflammées, la ville qui brûle",
                         mots=(r"assieg", r"siege", r"\brase", r"pill", r"saccag", r"incendi", r"brul", r"detrui(t|sent|ra)", r"prend(re|nent)? (d'assaut|la (ville|cite|capitale|forteresse))",
                               r"tomb(e|ent) aux mains", r"capitale .{0,20}tombe", r"s'empare(nt)? de (la (ville|cite|capitale))"),
                         camera="orbite", son="siege", moment="soir", part=0.66),
    "bataille":     dict(nom="Bataille", voit="deux armées face à face, la charge, le choc, la caméra qui tremble",
                         mots=(r"bataille", r"affront" + PAS_LA_MER, r"ecras(e|ent|ant)", r"aneanti", r"defai", r"vainc", r"vainqu", r"combat", r"massacr",
                               r"extermin", r"guerre contre", r"bat (les|l'|le)", r"repouss", r"mise en deroute"),
                         camera="bataille", son="bataille", moment="jour", part=0.66),
    "soumission":   dict(nom="Soumission", voit="l'armée arrive devant la ville, les portes s'ouvrent, le drapeau change de couleur",
                         mots=(r"soumet", r"soumis", r"annex", r"conquier", r"conquis", r"s'empare", r"vassal", r"rend(ent)? les armes",
                               r"capitul", r"se rend\b", r"achev(e|ent) la conquete", r"conquete (totale|de)"),
                         camera="approche", son="galop", moment="jour", part=0.62),
    "rassemblement": dict(nom="Rassemblement", voit="des cavaliers arrivent de partout vers un grand cercle de tentes, bannières levées",
                          mots=(r"unifi", r"rassembl", r"reuni", r"feder", r"allie", r"alliance", r"clans", r"tribus"),
                          camera="descente", son="foule", moment="jour", part=0.62),
    "couronnement": dict(nom="Couronnement", voit="vue d'ensemble : le chef sur une estrade au milieu du camp de yourtes (ou devant la ville et le palais), la foule et l'armée autour, son nom écrit sur lui",
                         mots=(r"devient (le )?([\w\-]+ ){0,2}(khan|empereur|imperatrice|roi|reine|sultan|pharaon|calife|tsar|chef)\b", r"couronn", r"sacre",
                               r"proclam", r"s'empare du pouvoir", r"prend(re)? le pouvoir", r"prend(re)? la tete", r"monte sur le trone",
                               r"succede", r"\belu\b", r"fonde(nt)? (la|une) dynastie", r"herit(e|ier)"),
                         camera="contre_plongee", son="foule", moment="aube", part=0.62),
    "mort":         dict(nom="Mort du chef", voit="vue d'ensemble au crépuscule : la tente du défunt au milieu du camp en deuil, bannière noire, son nom écrit sur la tente",
                         mots=(r"\bmeurt", r"\bmort\b", r"\bmort de", r"s'eteint", r"decede", r"\bdeces", r"tue\b", r"assassin", r"perit", r"succomb",
                               r"rend l'ame", r"disparait brutalement"),
                         camera="lente", son="silence", moment="soir", part=0.66),
    "partage":      dict(nom="Partage", voit="l'empire se fend : des camps aux bannières de couleurs différentes s'éloignent",
                         mots=(r"partag", r"divis", r"morcel", r"eclat", r"brise", r"se dispute", r"scission", r"guerre civile",
                               r"fragment", r"unite (de|du)"),
                         camera="survol_haut", son="vent", moment="soir", part=0.62),
    "fondation":    dict(nom="Fondation", voit="les murailles d'une ville sortent de terre, les maisons apparaissent",
                         mots=(r"fond(e|ent|ation)", r"batit", r"bati\b", r"construi", r"edifi", r"capitale"),
                         camera="orbite", son="vent", moment="jour", part=0.62),
    "traversee":    dict(nom="Traversée", voit="l'armée franchit un fleuve ou des montagnes", mots=(r"travers", r"franchi", r"passe (le|la|les) (fleuve|col|montagne|riviere)"),
                         camera="travelling", son="galop", moment="jour", part=0.62),
    "flotte":       dict(nom="Flotte", voit="des navires sur la mer, voiles gonflées", mots=(r"flotte", r"navire", r"bateau", r"debarqu", r"jonque", r"\bmer\b"),
                         camera="survol", son="vent", moment="jour", part=0.62),
    "enfance":      dict(nom="Enfance / exil", voit="une yourte seule dans la steppe glacée, le camp qui s'éloigne",
                         mots=(r"abandonn", r"exil", r"enfan", r"jeune", r"orphelin", r"chass(e|é)", r"survit", r"pauvre", r"misere"),
                         camera="lente", son="vent", moment="soir", part=0.62),
    "apogee":       dict(nom="Apogée", voit="une armée immense en parade, la caméra monte pour montrer l'immensité",
                         mots=(r"culmin", r"apogee", r"plus vaste", r"plus grand empire", r"sommet de sa puissance", r"millions de (kilometres|km)"),
                         camera="envol", son="foule", moment="jour", part=0.6),
    "chute":        dict(nom="Chute", voit="une ville en ruine qui fume, des drapeaux à terre",
                         mots=(r"chute", r"s'effondr", r"declin", r"fin de l'empire", r"disparait", r"ruine", r"renvers"),
                         camera="lente", son="vent", moment="soir", part=0.62),
    "commerce":     dict(nom="Commerce", voit="une caravane chargée sur la route, des marchands", mots=(r"commerc", r"route de la soie", r"caravan", r"marchand", r"echanges"),
                         camera="travelling", son="vent", moment="jour", part=0.6),
    "revolte":      dict(nom="Révolte", voit="une foule avec des torches face à des soldats", mots=(r"revolt", r"soulev", r"rebell", r"insurg", r"chasse(nt)? les"),
                         camera="approche", son="foule", moment="soir", part=0.62),
    "epidemie":     dict(nom="Épidémie", voit="un village sombre, la fumée, des charrettes", mots=(r"peste", r"epidemi", r"maladie", r"famine"),
                         camera="lente", son="vent", moment="soir", part=0.62),
    "traite":       dict(nom="Traité / paix", voit="deux tentes face à face, deux chefs qui se rencontrent", mots=(r"traite", r"\bpaix\b", r"accord", r"negoci"),
                         camera="approche", son="vent", moment="jour", part=0.6),
    "carte":        dict(nom="Carte seule", voit="la carte : l'empire grandit, les années défilent", mots=(), camera="carte", son="", moment="jour", part=0),
}
# l'ordre de reconnaissance : le plus précis d'abord (une mort l'emporte sur « campagne militaire »)
ORDRE = ("mort", "chute", "couronnement", "partage", "siege", "bataille", "flotte", "traversee", "rassemblement", "fondation", "apogee",
         "revolte", "epidemie", "traite", "commerce", "chute", "invasion", "chevauchee", "soumission", "enfance")
IMPORTANCE = {"accroche": 10, "bataille": 9, "siege": 9, "mort": 8, "couronnement": 7, "partage": 7, "apogee": 7, "invasion": 7,
              "chevauchee": 7, "soumission": 5, "flotte": 6, "chute": 6, "rassemblement": 5, "fondation": 5, "traversee": 5, "revolte": 5,
              "epidemie": 5, "enfance": 4, "traite": 4, "commerce": 3}
FORTS = {"siege", "bataille", "invasion", "chevauchee", "soumission", "accroche", "apogee"}   # plans d'ACTION (rythme rapide)

# ------------------------------------------------------------------ 2. LE LIVRE DU RÉALISATEUR
# (code, règle, vérifiée par le code et les tests)
REGLES = [
    # A. accroche et attention
    ("A1", "Les 3 premières secondes montrent le moment le plus spectaculaire (charge droit vers la caméra), jamais un globe calme.", True),
    ("A2", "L'accroche se termine par un envol de la caméra jusqu'à la carte : on voit tout de suite l'immensité de l'empire.", True),
    ("A3", "La phrase 1 (la promesse) est montrée sur une plongée : on reste dans l'action.", True),
    ("A4", "Quelque chose change à l'écran toutes les 2 à 4 secondes : plongée, remontée, empire qui grandit, année qui défile.", True),
    ("A5", "Jamais deux plongées du même plan de suite : le plan suivant change de caméra (côté, hauteur, mouvement).", True),
    ("A6", "La dernière image rappelle la première (boucle TikTok) : la question s'affiche sur la carte du début.", True),
    ("A7", "Le nom du lieu et l'année s'affichent en grand au début de chaque plongée (« PÉKIN · 1215 »).", True),
    ("A9", "Jamais un plan cloné : chaque plongée est construite pour SA phrase (lieu, personnes, décor, disposition) ; un plan déjà joué revient toujours autrement.", True),
    ("A10", "Plan d'ensemble seulement : on voit le sujet ET tout ce qui l'entoure (camp, ville, armée, paysage) ; aucun plan serré, aucun zoom avant.", True),
    ("B13", "Les personnes et les peuples cités sont nommés dans la scène (étiquette sur le chef, l'armée, la ville) ; jamais une personne écrite comme un lieu.", True),
    ("A8", "Une plongée d'action montre du mouvement dès sa première image (jamais une scène vide qui se met en place).", True),
    # B. vérité
    ("B1", "Chaque plongée a lieu au VRAI endroit : ville citée, bataille connue (Wikidata), lieu antique (Pleiades), sinon le territoire de la carte.", True),
    ("B2", "La direction d'une chevauchée est la vraie : « vers l'ouest » = vers l'ouest (l'est est à droite, comme sur la carte).", True),
    ("B3", "Sans direction dite, l'armée va du lieu précédent vers le lieu de la phrase.", True),
    ("B4", "L'année affichée est celle de la phrase (« Cinq ans plus tard » = l'année d'avant + 5).", True),
    ("B5", "Un plan ne montre qu'une action que la phrase raconte : aucune bataille, aucun incendie inventés.", True),
    ("B6", "Le décor suit le lieu réel : steppe en Mongolie, désert au Gobi ou en Arabie, plaine en Europe, montagne si le vrai relief l'est.", True),
    ("B7", "Le vrai relief du lieu (Terrain Tiles) est posé sous la plongée quand il est connu.", True),
    ("B8", "L'armée de l'histoire porte la couleur de son territoire sur la carte ; l'adversaire une autre couleur.", True),
    ("B9", "Les cavaliers jusqu'à 1870 ; ensuite des soldats à pied et des véhicules (pas de chevaux à l'époque moderne).", True),
    ("B10", "Un siège montre une ville fortifiée ; une ville d'Asie de l'Est a des toits en pagode, ailleurs des toits plats ou en tuiles.", True),
    ("B11", "Un nombre de soldats dit dans la phrase règle la taille de l'armée (proportionnelle, plafonnée pour rester lisible).", True),
    ("B12", "Le moment de la journée suit le récit : la mort au crépuscule, le couronnement à l'aube, le siège le soir (lueur des flammes).", True),
    # C. caméra
    ("C1", "Entrée en plongée : la carte zoome sur le lieu, flash bref, la caméra descend du ciel jusqu'à l'action (1 s).", True),
    ("C2", "Sortie : la caméra remonte, la carte reprend zoomée sur le lieu puis recule, et l'empire grandit.", True),
    ("C3", "Plan d'ensemble (170 à 270 m) : le sujet au milieu de tout ce qui l'entoure, lisible sur un téléphone ; jamais de poussée vers l'avant.", True),
    ("C4", "La caméra regarde vers le nord : la gauche de l'image est l'ouest, comme sur la carte.", True),
    ("C5", "Chevauchée : vue d'ensemble de trois quarts qui suit la colonne.", True),
    ("C6", "Bataille : vue d'ensemble en hauteur sur les deux armées, la caméra tremble au choc.", True),
    ("C7", "Siège : la caméra tourne lentement autour de la ville.", True),
    ("C8", "Couronnement : vue d'ensemble de l'estrade, de la foule et du camp ou de la ville.", True),
    ("C9", "Mort : vue d'ensemble du camp en deuil qui glisse lentement, pas de mouvement brusque.", True),
    ("C10", "Apogée / accroche : la caméra s'envole d'un coup jusqu'au ciel.", True),
    ("C11", "Jamais de caméra sous le sol ni dans une montagne (hauteur au-dessus du relief).", True),
    # D. rythme et durée
    ("D1", "Une plongée dure 2,6 s au moins ; une phrase trop courte reste entière en plongée.", True),
    ("D2", "Une plongée occupe environ les deux tiers de sa phrase, la remontée et la carte le dernier tiers.", True),
    ("D3", "Au plus 80 % des phrases en plongée, réparties sur toute la vidéo (jamais une moitié sans plongée).", True),
    ("D4", "Jamais plus de 5 plongées de suite (chacune finit déjà sur la carte qui montre l'empire).", True),
    ("D5", "La question finale est toujours sur la carte (jamais une plongée).", True),
    ("D6", "Une phrase sans action (contexte, chiffre) reste sur la carte : l'empire grandit ou le chiffre s'affiche.", True),
    # E. son
    ("E1", "Galop sous une chevauchée ou une invasion, tambours et cris sous une bataille ou un siège, crépitement du feu.", True),
    ("E2", "Rumeur de foule sous un rassemblement ou un couronnement, vent sous la mort ou le partage.", True),
    ("E3", "Jamais deux fois le même son à moins de 6 s.", True),
    # F. l'auteur
    ("F1", "Le story-board (une image par phrase) est validé par l'auteur avant le dessin de la vidéo.", True),
    ("F2", "Un plan changé par l'auteur l'emporte toujours sur les règles, et il est gardé si la vidéo est refaite.", True),
    ("F3", "Une remarque de l'auteur sur une phrase est gardée dans la vidéo et écrite au journal.", True),
]


def _plat(t):
    t = unicodedata.normalize("NFKD", str(t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c)).replace("’", "'")


# ------------------------------------------------------------------ le plan de chaque phrase
def plan_de(texte, k=0, n=1):
    """Le plan d'une phrase d'après ce qu'elle RACONTE (règle B5). None = la carte suffit."""
    t = _plat(texte)
    if k == n - 1 and n > 1:
        return None                                  # D5 : la question finale est sur la carte
    for code, motif in PRIORITAIRES:                 # (14/12) un verbe d'action précis passe avant un mot plus vague
        if re.search(motif, t):
            return code
    for code in ORDRE:
        if any(re.search(m, t) for m in PLANS[code]["mots"]):
            return code
    return None


# (14/12, vidéo des Mongols) « Temüjin ÉCRASE ses rivaux » jouait le partage, « ses héritiers GALOPENT » le couronnement,
# « la dynastie Ming CHASSE les Mongols » l'enfance : ces verbes décident avant tout le reste (sauf une mort ou une chute)
PRIORITAIRES = (("mort", r"\bmeurt|s'eteint|\bdecede|\bassassine|\bla mort de\b"),
                ("enfance", r"\b(un|le|cet) (jeune )?enfant\b|\borphelin|\bnai(t|ssent)\b|\bnaissance\b|\bvoit le jour"),
                ("revolte", r"\bchasse(nt)? (definitivement |enfin |a jamais )?(les|l')"),
                ("bataille", r"\becras(e|ent|ant)|\bvainc|aneanti|\bbat (les|ses|l')"),
                ("chevauchee", r"\bgalop|chevauch|\bfonce|\bfond(ent)? sur"),
                # (14/12, 2e vidéo des Mongols) « envahit le Khwarezm, ravageant villes et CARAVANES » était du commerce,
                # « capture Zhongdu » et « lance la première campagne contre les Xia » ne donnaient rien
                ("invasion", r"\benvahi|\bcampagne (militaire )?contre|\blance (une|la|sa|ses) ([\w-]+ ){0,2}(campagne|offensive|armee)"),
                ("siege", r"\bcaptur(e|ent|ant)\b|\bprend(ent)? (d'assaut )?(la ville de )?[a-z]+(,| \(| sous| apres| en\b|\.)"),
                # (15/12, vidéo de Rome : César, Auguste, Trajan, la chute de 1453 ne donnaient aucune planche)
                ("couronnement", r"\btitre d(e |')|\bse proclame (empereur|roi|dictateur|imperator|consul|calife|sultan)|"
                                 r"\bdevient (empereur|roi|reine|dictateur|calife|sultan|pharaon)|\bsacre"),
                ("apogee", r"\betend(ent)? (l'empire|ses frontieres|son territoire|leur territoire|la domination)|"
                           r"\bjusqu'(au|a la|aux|en) [a-z]+ ?[a-z]*\b.*\b(conqu|etend|repouss)|\bapogee"),
                ("fondation", r"\binstaure"),    # « fonde la dynastie » reste un couronnement
                ("chute", r"\btomb(e|er|ent)\b (en|sous|aux mains)|\bs'effondre|\bla chute de|\bdisparait en"))


# ------------------------------------------------------------------ années de chaque phrase (B4)
NOMBRES = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10,
           "onze": 11, "douze": 12, "quinze": 15, "vingt": 20, "trente": 30, "quarante": 40, "cinquante": 50, "cent": 100}


def annees_des_phrases(phrases, annees_cartes=None):
    """L'année racontée dans chaque phrase : dite (« en 1215 »), relative (« cinq ans plus tard », « l'année suivante »),
    sinon celle d'avant (ou celle de la carte). None tant qu'aucune année n'est connue."""
    from .histoire import annees_effectives
    out, courante, source, src = [], None, [], None
    for i, p in enumerate(phrases):
        t = _plat(p.get("ecrit") if isinstance(p, dict) else p)
        dites = annees_effectives(p.get("ecrit") if isinstance(p, dict) else p)
        rel = re.search(r"\b(\d+|" + "|".join(NOMBRES) + r")\s+ans?\s+plus\s+tard", t)
        if dites:
            courante, src = dites[0], "dite"
        elif rel and courante is not None:
            x = rel.group(1)
            courante += int(x) if x.isdigit() else NOMBRES[x]
            src = "dite" if src == "dite" else src
        elif re.search(r"l'annee suivante|un an plus tard", t) and courante is not None:
            courante += 1
        elif courante is None and annees_cartes and i < len(annees_cartes) and isinstance(annees_cartes[i], int):
            courante, src = annees_cartes[i], "carte"
        out.append(courante)
        source.append("dite" if dites else src)
    # (13/12, Mongols) « Et tout commence par un enfant » affichait 1219 (l'année de la carte) avant « En 1162, Temüjin naît » :
    # une année PRISE de la carte (pas dite) ne dépasse jamais la prochaine année dite → pas d'année plutôt qu'une fausse
    prochaine = None
    for i in range(len(out) - 1, -1, -1):
        if source[i] == "dite":
            prochaine = out[i]
        elif out[i] is not None and prochaine is not None and out[i] > prochaine and source[i] == "carte":
            out[i] = None
    return out


def frise_et_periode(anim, annees):
    """(13/12, Mongols) la frise du bas et « EURASIE · 1162 – 1227 » ne prenaient que les années des CARTES (la dernière carte
    couvrait 1227 → 1370) : elles vont de la 1re à la dernière année RACONTÉE, un repère à chaque nouvelle année."""
    from .histoire import nom_annee
    vues = [a for a in annees if isinstance(a, int)]
    fr = anim.get("frise") if isinstance(anim.get("frise"), dict) else None
    if len(vues) < 2 or max(vues) <= min(vues):
        return anim
    d, f = min(vues), max(vues)
    ancienne = None
    if fr:
        ancienne = " – ".join(dict.fromkeys(x for x in (fr.get("debut_txt"), fr.get("fin_txt")) if x))
        # (16/12, Rome : « 390 av. J.-C. – 390 » gardé de l'ancienne frise) une borne des cartes n'est reprise que si elle reste
        # près des années racontées
        marge = max(50, (f - d) // 4)
        fd, ff = fr.get("debut", d), fr.get("fin", f)
        d = min(d, fd) if isinstance(fd, int) and fd >= d - marge else d
        f = max(f, ff) if isinstance(ff, int) and ff <= f + marge else f
    marques, vu = [], None
    for k, a in enumerate(annees):
        if isinstance(a, int) and a != vu:
            marques.append(dict(annee=a, phrase=k))
            vu = a
    anim["frise"] = dict(debut=d, fin=f, debut_txt=nom_annee(d), fin_txt=nom_annee(f), marques=marques)
    nouvelle = " – ".join(dict.fromkeys(x for x in (nom_annee(d), nom_annee(f)) if x))
    ld = str(anim.get("lieu_date") or "")
    if ancienne and ancienne in ld:
        anim["lieu_date"] = ld.replace(ancienne, nouvelle)
    elif not re.search(r"\d", ld):
        anim["lieu_date"] = " · ".join(x for x in (ld, nouvelle) if x)
    return anim


# ------------------------------------------------------------------ lieux réels (B1), décor (B6), direction (B2, B3)
POINTS_CARDINAUX = {"ouest": 270, "est": 90, "nord": 0, "sud": 180, "nord-ouest": 315, "nord-est": 45, "sud-ouest": 225, "sud-est": 135}


def direction_dite(texte):
    t = _plat(texte)
    m = re.search(r"\bvers (l'|le )?(nord-ouest|nord-est|sud-ouest|sud-est|ouest|est|nord|sud)\b", t) or \
        re.search(r"\ba l'(ouest|est)\b|\bau (nord|sud)\b", t)
    if not m:
        return None
    mot = [g for g in m.groups() if g and g not in ("l'", "le ")][-1]
    return POINTS_CARDINAUX.get(mot)


def cap(a, b):
    """Cap (degrés, 0 = nord, 90 = est) de a vers b (lat, lon)."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    y = math.sin(lo2 - lo1) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    return round((math.degrees(math.atan2(y, x)) + 360) % 360)


def nom_du_cap(c):
    noms = ["LE NORD", "LE NORD-EST", "L'EST", "LE SUD-EST", "LE SUD", "LE SUD-OUEST", "L'OUEST", "LE NORD-OUEST"]
    return noms[int(((c % 360) + 22.5) // 45) % 8]


def biome(lat, lon, texte="", relief=None):
    """Le décor d'après le lieu réel (B6) ; les mots du texte l'emportent (désert, montagne, fleuve…)."""
    t = _plat(texte)
    for mot, b in ((r"desert", "desert"), (r"montagne|himalaya|alpes|col\b", "montagne"), (r"\bmer\b|cote|port\b|flotte|navire", "cote"),
                   (r"foret|taiga", "foret"), (r"neige|hiver|glac", "neige"), (r"steppe", "steppe"), (r"fleuve|riviere", "riviere")):
        if re.search(mot, t):
            return b
    if relief and relief.get("ecart", 0) > 450:
        return "montagne"
    if lat is None or lon is None:
        return "steppe"
    if lat > 62:
        return "neige"
    if 38 <= lat <= 46 and 95 <= lon <= 112:
        return "desert"                              # Gobi
    if (14 <= lat <= 32 and -16 <= lon <= 35) or (14 <= lat <= 31 and 35 <= lon <= 58) or (36 <= lat <= 44 and 55 <= lon <= 66):
        return "desert"                              # Sahara, Arabie, Karakoum
    if 26 <= lat <= 36 and 50 <= lon <= 66:
        return "desert"                              # plateau iranien
    if 40 <= lat <= 56 and 46 <= lon <= 125:
        return "steppe"                              # grande steppe d'Asie centrale et de Mongolie
    if 44 <= lat <= 52 and 28 <= lon <= 46:
        return "steppe"                              # steppe pontique (Kiev, Ukraine)
    if 50 <= lat <= 62:
        return "foret"
    return "plaine"


def asie_est(lat, lon):
    return lat is not None and lon is not None and 18 <= lat <= 50 and 98 <= lon <= 145


# ---------------------------------------------------------------- cultures (14/12, l'auteur : « des bâtiments modernes en 1260 »)
# Chaque maquette est dessinée dans le style de SON époque et de SA culture (robot/rendu/kit.js) : yourtes et cavaliers
# archers pour les Mongols, remparts et toits courbes en Chine, coupoles en Perse, châteaux et chevaliers en Europe…
# Deux cultures par plongée : celle du PEUPLE du récit (l'armée, le chef) et celle du LIEU (la ville, l'adversaire).
CULTURES = ("steppe", "chine", "islam", "europe_medievale", "viking", "antique", "europe_moderne", "amerique", "sahel",
            "moderne")
PEUPLES = [      # mots du titre du sujet → culture du peuple qui agit (le 1er trouvé gagne)
    (r"mongol|gengis|tamerlan|timour|huns?\b|attila|horde|khan", "steppe"),
    (r"viking|normand", "viking"),
    (r"ottoman|califat|omeyyade|abbasside|sultan|perse sassanide|seldjoukide|moghol|mali\b|saladin", "islam"),
    (r"romain|rome|cesar|carthage|alexandre|macedoine|grec|acheme|perse|egypt|pharaon|punique|qin\b|premier empereur", "antique"),
    (r"chine|chinois|han\b|ming|song\b|tang\b", "chine"),
    (r"charlemagne|croisade|cent ans|reconquista|byzantin|constantinople|carolingien", "europe_medievale"),
    (r"napoleon|britannique|espagnol|azteque|inca|conquete de l.ouest|secession|russie|louis xiv|revolution", "europe_moderne"),
    (r"guerre mondiale|urss|berlin|decolonisation|japon|partage de l.afrique|chute des empires", "moderne"),
]


def culture_du_lieu(lat, lon, annee):
    """Culture visible à cet endroit à cette date (bâtiments, habitants)."""
    a = annee if isinstance(annee, int) else 1200
    if lat is None or lon is None:
        return "moderne" if a >= 1870 else "antique" if a < 500 else "europe_medievale" if a < 1500 else "europe_moderne"
    if a >= 1870:
        return "moderne"
    if lon < -30:                                     # Amériques
        return "amerique" if a < 1520 else "europe_moderne"
    if 41 <= lat <= 53 and 87 <= lon <= 120:
        return "steppe"                               # Mongolie (avant la Chine : ses coordonnées touchent l'Asie de l'Est)
    if asie_est(lat, lon):
        return "chine"
    if (40 <= lat <= 56 and 46 <= lon <= 125) or (44 <= lat <= 49 and 28 <= lon <= 46 and a < 1500):
        return "steppe"                               # steppes d'Asie centrale, de Mongolie, steppe pontique
    if lat < 17 and -18 <= lon <= 52:
        return "sahel"                                # Afrique au sud du Sahara (Mali, Songhaï…)
    europe = lat >= 36 and -12 <= lon <= 40
    if europe and not (lon >= 26 and lat < 42.5):
        if lat < 43.5 and lon < 3 and 711 <= a < 1492 and lat < 40.5 + (1492 - a) / 260:
            return "islam"                            # al-Andalus : recule vers le sud au fil de la Reconquista
        if a >= 1400 and lat < 46 and lon >= 18:
            return "islam"                            # Balkans ottomans
        if a < 500:
            return "antique" if lat < 47 else "viking" if lat > 54 else "antique"
        if lat > 54 and 4 <= lon <= 32 and a < 1100:
            return "viking"
        return "europe_medievale" if a < 1500 else "europe_moderne"
    if 5 <= lat <= 43 and -18 <= lon <= 92:           # Afrique du Nord, Proche-Orient, Anatolie, Perse, Inde
        if a < 640:
            return "antique"
        if lon >= 26 and lat >= 36 and a < 1071:
            return "europe_medievale"                 # Anatolie byzantine
        return "islam"
    if lat > 50 and 28 <= lon <= 60:
        return "europe_medievale" if a < 1500 else "europe_moderne"   # Rus' puis Moscovie
    return "antique" if a < 500 else "europe_medievale" if a < 1500 else "europe_moderne"


def peuple_du_sujet(titre, cles=()):
    """Culture du peuple qui AGIT dans le récit (armée, chef), d'après le titre du sujet ; None = celle du lieu."""
    t = _plat(" ".join([titre or ""] + [str(c) for c in (cles or [])]))
    for motif, c in PEUPLES:
        if re.search(motif, t):
            return c
    return None


def cultures_du_plan(peuple, lieu_culture, annee):
    """(nous, eux) : l'armée et le chef du récit ; la ville et l'adversaire du lieu. Après 1870 tout est moderne (B9)."""
    if isinstance(annee, int) and annee >= 1870:
        return "moderne", "moderne"
    nous = peuple or lieu_culture
    if nous == "moderne":
        nous = lieu_culture
    return nous, lieu_culture


def centre(geom):
    """Centre du plus grand anneau d'une forme GeoJSON (lat, lon)."""
    try:
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        anneau = max((p[0] for p in polys if p), key=len)
        return round(sum(y for _, y in anneau) / len(anneau), 3), round(sum(x for x, _ in anneau) / len(anneau), 3)
    except Exception:
        return None


def _nombre_de_soldats(texte):
    t = _plat(texte).replace(" ", " ").replace(" ", "")
    m = re.search(r"(\d{2,7})(soldats|cavaliers|hommes|guerriers|combattants)", t)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d+)(000|mille)(soldats|cavaliers|hommes|guerriers)", t)
    return int(m.group(1)) * 1000 if m else None


def taille_armee(code, texte):
    """B11 : nombre de cavaliers dessinés (lisible : 60 à 420)."""
    n = _nombre_de_soldats(texte)
    base = {"invasion": 320, "apogee": 420, "bataille": 260, "chevauchee": 180, "siege": 160, "soumission": 140,
            "rassemblement": 200, "accroche": 260, "traversee": 140, "couronnement": 140, "partage": 160}.get(code, 120)
    if n:
        base = int(max(60, min(420, 40 * math.log10(max(10, n)) ** 1.6)))
    return base


def _villes_du_texte(texte, villes):
    t = _plat(texte)
    return [v for v in villes if len(_plat(v["nom"])) >= 3 and _plat(v["nom"]).split(" (")[0] in t]


MOT_VILLE = re.compile(r"(?:cit[ée]|ville|capitale|si[èe]ge|prise|chute|sac) (?:de |d')([A-ZÀ-Ý][\w\-]+(?: [A-ZÀ-Ý][\w\-]+)?)|"
                       r"\b(?:à|vers|sur|contre|détruisent|détruit|rasent|rase|assiègent|assiège|prennent|prend|pillent|pille) "
                       r"([A-ZÀ-Ý][\w\-]+)")
PAS_UN_LIEU = {"en", "le", "la", "les", "un", "une", "l'europe", "europe", "asie", "afrique"}


def lieux_nommes(texte):
    """Noms de lieux après « la cité de », « vers », « détruisent »… (majuscule), pour GeoNames / Pleiades."""
    t = unicodedata.normalize("NFC", str(texte or ""))
    out = []
    for m in MOT_VILLE.finditer(t):
        nom = (m.group(1) or m.group(2) or "").strip()
        if nom and nom.lower() not in PAS_UN_LIEU and len(nom) >= 3:
            out.append(nom)
    return out


SEQ_MAJ = re.compile(r"(?<![.!?]\s)(?<!^)\b((?:[A-ZÀ-Ý][\w\-’']+)(?:\s+(?:[A-ZÀ-Ý][\w\-’']+|khan|occidentaux|occidental|khwarazmien|"
                     r"[a-zà-ÿ]+(?:ien|ienne|ois|oise|ais|aise|ique|ale|al|aux)))*)")
MOTS_CREUX = {"Sauf", "Alors", "Mais", "Pourtant", "Puis", "Ensuite", "Enfin", "Son", "Sa", "Ses", "Le", "La", "Les", "Ce", "Cette", "En", "Dis"}


def noms_propres(texte):
    """Suites de mots à majuscule au milieu de la phrase (« Gengis Khan », « Kara-Khitaï », « Empire khwarazmien »)."""
    out = []
    for m in SEQ_MAJ.finditer(str(texte or "")):
        x = m.group(1).strip()
        if x.split()[0] in MOTS_CREUX or len(x) < 3:
            continue
        out.append(x)
    return out


def titre_du_plan(code, texte, lieu, cible=""):
    """A7 : ce qu'on écrit en grand au début de la plongée : le LIEU (la cible nommée, la ville, le territoire retrouvé),
    jamais une personne (13/12, Mongols : « ÖGEDEI » écrit comme un lieu) ; les personnes sont des étiquettes dans la scène."""
    if code in ("accroche", "apogee"):
        return ""
    if cible:
        return cible
    if lieu and lieu.get("source") not in ("territoire de la carte", None, ""):
        return lieu.get("nom") or ""
    return ""


# (13/12) pays cités (« en Chine ») : le centre de la région, quand aucune ville ni aucun territoire n'est retrouvé
PAYS = {"chine": (35.5, 112.0), "perse": (32.5, 53.5), "iran": (32.5, 53.5), "russie": (55.5, 38.0), "inde": (23.0, 79.0),
        "coree": (37.5, 127.5), "japon": (35.5, 136.0), "hongrie": (47.2, 19.4), "pologne": (52.0, 19.5), "egypte": (27.0, 30.5),
        "syrie": (34.8, 38.5), "irak": (33.2, 43.7), "mesopotamie": (33.2, 43.7), "anatolie": (39.0, 33.0), "mongolie": (47.0, 103.0),
        "france": (46.6, 2.5), "gaule": (46.6, 2.5), "italie": (42.8, 12.5), "espagne": (40.2, -3.7), "grece": (39.0, 22.0),
        "angleterre": (52.5, -1.5), "allemagne": (51.0, 10.0), "ukraine": (49.0, 31.5), "afghanistan": (34.0, 66.0),
        "asie centrale": (41.0, 64.0), "transoxiane": (40.5, 65.5), "vietnam": (16.0, 107.0), "birmanie": (21.0, 96.0)}


def pays_dit(texte):
    t = _plat(texte)
    for nom, (lat, lon) in sorted(PAYS.items(), key=lambda x: -len(x[0])):
        if re.search(rf"\b(en|au|aux|du|de la|de l'|d'|l'|la) ?{re.escape(nom)}\b", t):
            return dict(nom=nom.title(), lat=lat, lon=lon, source="pays cité")
    return None


# (13/12, l'auteur : « ce qui est dit doit vraiment être créé ») : qui agit et sur qui, d'après la phrase elle-même
GROUPE = re.compile(r"\b(empire|dynastie|royaume|khanat|sultanat|chine|asie|europe|perse|terres?|territoire|steppe|"
                    r"[a-z]+(iens|iennes?|ois|aises?))\b")   # (16/12, Rome) « Hadrien », « Dioclétien » : des personnes, pas des peuples
DESIGNE = re.compile(r"\b(il|elle|le (redoutable |grand |vieux |jeune |terrible )?(conquerant|khan|empereur|chef|roi|souverain|sultan))\b")


def acteurs(texte, code, lieu, dernier_chef=""):
    """(chef, cible) : la personne ou le peuple qui agit (étiquette sur le chef, l'armée ou le défunt) et ce qu'il vise
    (étiquette sur la ville, le pays ou l'armée d'en face). Rien d'inventé : seulement des noms DITS dans la phrase, ou le
    chef de la phrase d'avant quand la phrase le désigne (« il », « le conquérant »)."""
    noms = noms_propres(texte)
    ln = _plat((lieu or {}).get("nom", ""))
    chef, cible = "", ""
    if lieu and lieu.get("source") not in ("territoire de la carte", None, "") and lieu.get("nom"):
        cible = lieu["nom"]
    for n_ in noms:
        pn = _plat(n_)
        if ln and (pn in ln or ln in pn):
            continue
        if pn in ("empire", "dynastie", "royaume", "et", "mais", "pourtant", "en", "le", "la", "les", "son", "sa"):
            continue
        if GROUPE.search(pn) and not pn.endswith("khan") and chef:
            cible = cible or n_
            continue
        if not chef:
            chef = n_
        elif not cible:
            cible = n_
    if not chef and dernier_chef and code in ("mort", "couronnement", "chevauchee", "invasion", "bataille") and DESIGNE.search(_plat(texte)):
        chef = dernier_chef
    m = re.search(r"\bdynastie ([A-ZÀ-Ý][\w\-]+)", texte)
    if m and _plat(cible) == _plat(m.group(1)):
        cible = "Dynastie " + m.group(1)
    if m and _plat(chef) == _plat(m.group(1)):
        chef = "Dynastie " + m.group(1)
    if code in ("couronnement", "mort", "partage") and cible and not lieu:
        cible = ""
    return chef, cible


def _court(x, n=22):
    x = str(x or "").strip().upper()
    if len(x) <= n:
        return x
    return x[:n].rsplit(" ", 1)[0]


def composition(code, texte, lieu):
    """Ce que la scène montre EN PLUS du plan, d'après les mots de la phrase (règle B5 : rien d'inventé)."""
    t = _plat(texte)
    c = {}
    if code == "couronnement":
        ville = re.search(r"dynastie|capitale|palais|trone|empereur|chine|\bcour\b", t) or (lieu or {}).get("source") == "ville de la carte"
        c["decor"] = "ville" if ville else "camp"
        c["defile"] = bool(re.search(r"armee|troupes|soldats|guerriers|reorganis", t))
    elif code == "siege":
        c["feu"] = bool(re.search(r"pill|saccag|incendi|brul|\brase|detrui|flamme", t))
    elif code == "chute":
        c["ruine"] = True
    elif code == "mort":
        c["campagne"] = bool(re.search(r"campagne|guerre|siege|bataille|expedition", t))
    elif code == "invasion":
        c["feu"] = bool(re.search(r"ravag|pill|brul|incendi|detrui|massacr|devast", t))
    return c


def signature(pl):
    """Ce qui rend une plongée unique : deux plongées de même signature = un plan CLONÉ (interdit, règle A9)."""
    L = pl.get("lieu") or {}
    return (pl.get("plan"), pl.get("variante", 0), round(float(L.get("lat", 0)), 1), round(float(L.get("lon", 0)), 1),
            _plat(pl.get("chef")), _plat(pl.get("cible")), json.dumps(pl.get("composition") or {}, sort_keys=True))


def _chercher_lieu(nom):
    """(19/12, Rome refaite : « Carthage » posée aux États-Unis par GeoNames, l'arc partait de Rome vers l'Atlantique) le
    lieu ANTIQUE (Pleiades) d'abord, la ville d'aujourd'hui (GeoNames) ensuite."""
    try:
        from .histoire_donnees import lieu_antique
        g = lieu_antique(nom)
        if not g:
            from .carte import _geonames
            g = _geonames(nom)
        if g:
            return dict(nom=nom, lat=round(float(g["lat"]), 3), lon=round(float(g["lon"]), 3))
    except Exception:
        return None
    return None


VIDES_TERR = {"empire", "royaume", "des", "du", "de", "la", "le", "les", "d", "l", "puissant", "grand", "principaute", "kingdom", "of", "the",
              "sultanat", "khanat", "dynastie"}
TRAD = {"meridionale": "southern", "meridional": "southern", "septentrional": "northern", "occidentaux": "western", "occidental": "western", "occidentale": "western", "orientaux": "eastern", "oriental": "eastern",
        "sud": "southern", "nord": "northern"}


def _jetons(t):
    return [TRAD.get(x, x) for x in re.split(r"[^a-z0-9]+", _plat(t)) if len(x) >= 3 and x not in VIDES_TERR]


def lieu_par_territoire(cible, annee):
    """B1 : la cible nommée (« Empire khwarazmien », « Xia occidentaux ») retrouvée parmi les territoires de la carte de
    l'époque (« Khwarezmid Empire », « Western Xia ») : le centre de sa vraie forme."""
    import difflib
    from . import frontieres as F
    jt = _jetons(cible)
    if not jt or not isinstance(annee, int):
        return None
    try:
        a = F.annee_proche(annee)
        meilleur, score = None, 0.0
        for nom in F.noms(a):
            jc = _jetons(nom)
            if not jc:
                continue
            s_ = sum(max(difflib.SequenceMatcher(None, x, y).ratio() for y in jc) for x in jt) / len(jt)
            if s_ > score:
                meilleur, score = nom, s_
        if meilleur and score >= 0.74:
            g = F.formes(a, [meilleur]).get(meilleur)
            c = centre(g) if g else None
            if c:
                return dict(nom=cible, lat=c[0], lon=c[1], source=f"territoire {meilleur} ({a})")
    except Exception:
        return None
    return None


VERBE_CIBLE = re.compile(r"\b(?:rase|rasent|prend|prennent|assi[eè]ge|assi[eè]gent|conqui[eè]r(?:t|ent)|pille|pillent|d[ée]truit|"
                         r"d[ée]truisent|annexe|annexent|envahit|envahissent|soumet|soumettent|s'empare de|s'emparent de|"
                         r"arrache|arrachent|occupe|occupent|attaque|attaquent|menace|menacent|r[ée]sistent|saccage|saccagent)\b"
                         r"[^.;]{0,40}?\b(?:de |d'|du |la |le |les |l')?([A-ZÀ-Ý][\w\-]+(?: [A-ZÀ-Ý][\w\-]+)?)")
PASSIF_CIBLE = re.compile(r"\b(?:l'|la |le |les )?([A-ZÀ-Ý][\w\-]+)(?: \w+)? (?:est|sont|tombe|tombent) (?:\w+ )?(?:annex[ée]e?s?|"
                          r"conquise?s?|pris(?:e|es)?|ras[ée]e?s?|pill[ée]e?s?|soumise?s?|d[ée]truite?s?|envahie?s?|occup[ée]e?s?|"
                          r"assi[ée]g[ée]e?s?)\b")


def cible_du_verbe(texte):
    """(19/12, vidéos de Rome refaites : siège marqué « ROME » sur « Rome rase Carthage », conquête « ROME » sur « arrache le
    contrôle de la Gaule à Rome », « ÉGYPTE » posée en Calabre) ce que l'action VISE : le nom qui suit le verbe (« rase
    Carthage », « arrache le contrôle de la Gaule ») ou le sujet d'une tournure passive (« l'Égypte est annexée »)."""
    t = str(texte or "").replace("’", "'")
    m = PASSIF_CIBLE.search(t)
    if m and m.group(1) not in MOTS_CREUX:
        return m.group(1)
    m = VERBE_CIBLE.search(t)
    if m and m.group(1).split()[0] not in MOTS_CREUX:
        return m.group(1)
    return ""


def _proche(g, sc_carte, maxi_km=2500):
    """Un lieu trouvé loin de la carte de la phrase (homonyme d'un autre continent) est refusé."""
    cadre = (sc_carte or {}).get("cadre")
    if not g or not cadre or len(cadre) != 4:
        return bool(g)
    lon_c, lat_c = (cadre[0] + cadre[2]) / 2, (cadre[1] + cadre[3]) / 2
    demi = max(abs(cadre[2] - cadre[0]), abs(cadre[3] - cadre[1])) * 111 / 2
    d = math.hypot((g["lon"] - lon_c) * 111 * math.cos(math.radians(lat_c)), (g["lat"] - lat_c) * 111)
    return d <= max(maxi_km, demi * 1.5)


def lieu_de_phrase(k, texte, sc_carte, annee, chercher=_chercher_lieu):
    """B1 : le vrai lieu de l'action de la phrase k. Renvoie dict(nom, lat, lon, source)."""
    vise = cible_du_verbe(texte)
    if vise:                                         # (19/12) ce que l'action vise passe avant tout autre nom de la phrase
        villes = [p for p in (sc_carte or {}).get("points") or [] if p.get("lat") is not None]
        for v in _villes_du_texte(vise, villes):
            return dict(nom=v["nom"].lstrip("⚔️ ").strip(), lat=v["lat"], lon=v["lon"], source="ville de la carte")
        g = chercher(vise) if chercher else None
        if g and _proche(g, sc_carte):
            return dict(g, source="GeoNames / Pleiades")
        P_ = PAYS.get(_plat(vise))
        if P_:
            return dict(nom=vise, lat=P_[0], lon=P_[1], source="pays cité")
        for a_ in ((annee, annee + 5, annee - 5) if isinstance(annee, int) else (annee,)):
            L = lieu_par_territoire(vise, a_)
            if L:
                return L
    villes = [p for p in (sc_carte or {}).get("points") or [] if p.get("lat") is not None]
    for v in _villes_du_texte(texte, villes):
        return dict(nom=v["nom"].lstrip("⚔️ ").strip(), lat=v["lat"], lon=v["lon"], source="ville de la carte")
    try:
        from . import histoire_donnees as HD
        for b in HD.batailles_dites(texte, annee if isinstance(annee, int) else 0):
            return dict(nom=b["nom"], lat=b["lat"], lon=b["lon"], source="bataille (Wikidata)")
    except Exception:
        pass
    for nom in lieux_nommes(texte):
        g = chercher(nom) if chercher else None
        if g and _proche(g, sc_carte):
            return dict(g, source="GeoNames / Pleiades")
    noms = noms_propres(texte)
    for nom in reversed(noms):                       # la cible nommée parmi les territoires de l'époque (± 5 ans : un
        for a_ in ((annee, annee + 5, annee - 5) if isinstance(annee, int) else (annee,)):   # royaume né l'année même)
            L = lieu_par_territoire(nom, a_)
            if L:
                return L
    P = pays_dit(texte)
    if P:
        return P
    formes = (sc_carte or {}).get("formes") or []
    if formes:
        c = centre(formes[0].get("geometry") or {})
        if c:                                        # (13/12) jamais l'étiquette de la carte (« GENGIS KHAN ») comme nom de lieu
            return dict(nom="", lat=c[0], lon=c[1], source="territoire de la carte")
    return None


# ------------------------------------------------------------------ 3. LA MISE EN SCÈNE
def _carte_de_phrase(scenes, k):
    for sc in scenes:
        if sc.get("type") == "carte" and not sc.get("boucle") and k in sc.get("phrases", []):
            return sc
    return None


def _boite_autour(lat, lon, r=1.2):
    return [round(lon - r, 3), round(lat - r * 0.75, 3), round(lon + r, 3), round(lat + r * 0.75, 3)]


def choisir_plans(script, anim=None):
    """{k: code} : le plan de chaque phrase (règles + choix de l'auteur, règles A1, D3, D4, D5, F2)."""
    ph = script["phrases"]
    n = len(ph)
    auteur = {int(k): v for k, v in (script.get("_plans_auteur") or {}).items() if str(k).isdigit()}
    plans = {}
    for k, p in enumerate(ph):
        if k == n - 1 and n > 1:
            continue
        code = "accroche" if k == 0 else plan_de(p["ecrit"], k, n)
        if code:
            plans[k] = code
    def imp(k):                                      # (13/12, Djébé oublié) une phrase qui nomme un acteur ou un lieu compte plus
        return IMPORTANCE.get(plans[k], 5) + (2 if noms_propres(ph[k]["ecrit"]) else 0)
    # D4 : jamais plus de 5 plongées de suite (chacune finit déjà sur la carte) : dans la série, on retire la moins importante
    while True:
        series, k = [], 0
        while k < n:
            if k in plans:
                j = k
                while j + 1 < n and j + 1 in plans:
                    j += 1
                series.append(list(range(k, j + 1)))
                k = j + 1
            else:
                k += 1
        longue = next((x for x in series if len(x) > 5), None)
        if not longue:
            break
        fenetre = [x for x in longue[:6] if x not in auteur and x != 0]
        if not fenetre:
            break
        del plans[min(fenetre, key=lambda x: (imp(x), -x))]
    # D3 : 80 % des phrases au plus ; on retire d'abord une plongée calme entourée de deux plongées (jamais un trou de la
    # moitié de la vidéo sans plongée, Mongols du 13/12)
    maxi = max(1, int(0.8 * (n - 1)))
    while len(plans) > maxi:
        cands = [k for k in plans if k not in auteur and k != 0]
        if not cands:
            break
        voisins = lambda k: (k - 1 in plans) + (k + 1 in plans)
        k = max(cands, key=lambda k: (voisins(k), -imp(k), k))
        del plans[k]
    # A3 : la promesse (phrase 1) reste dans l'action si elle n'a rien
    if n > 3 and 1 not in plans and 1 not in auteur:
        plans[1] = "chevauchee" if re.search(r"conqu|empire|armee|cavalier|guerr", _plat(ph[1]["ecrit"])) else plans.get(1)
        if plans[1] is None:
            del plans[1]
    for k, code in auteur.items():                   # F2 : le choix de l'auteur l'emporte toujours
        if 0 <= k < n - (1 if n > 1 else 0):
            if code == "carte":
                plans.pop(k, None)
            elif code in PLANS:
                plans[k] = code
    return plans


def rendu_histoire():
    """(14/12, l'auteur : « uniquement du motion design, sans aucune reconstitution ») « planches » (défaut) = la carte reste et
    des planches de motion design se posent dessus ; « motion » = maquettes illustrées (tableau.js) ; « 3d » = plongées 3D."""
    try:
        from .commun import reglages
        v = (reglages().get("video") or {}).get("histoire_rendu")
        return v if v in ("3d", "motion") else "planches"
    except Exception:
        return "planches"


def mettre_en_scene(anim, script, journal=print, sujet=None, relief_reel=None):
    """Pose les plongées entre les cartes. `anim` = storyboard de histoire.storyboard (modifié et renvoyé)."""
    if not isinstance(anim, dict) or anim.get("style") != "histoire" or script.get("_sans_plongees"):
        return anim
    ph = script["phrases"]
    n = len(ph)
    # F2 : une 2e mise en scène (choix de l'auteur) repart TOUJOURS des cartes d'origine (découpées par la 1re, globe retiré)
    if anim.get("_avant_plongees"):
        anim["scenes"] = copy.deepcopy(anim["_avant_plongees"])
    else:
        anim["_avant_plongees"] = copy.deepcopy(anim["scenes"])
    scenes = [s for s in anim["scenes"] if s.get("type") != "plongee"]
    for s in scenes:                                 # une 2e mise en scène (choix de l'auteur) repart des cartes d'origine
        for cle in ("debut_part", "plonge_fin", "_remontee"):
            s.pop(cle, None)
    scenes = [s for s in scenes if not s.get("_copie_remontee")]
    cartes = [s for s in scenes if s.get("type") == "carte" and not s.get("boucle")]
    if not cartes:
        return anim
    annees_cartes = [None] * n
    for sc in cartes:
        for k in sc.get("phrases") or []:
            if k < n:
                annees_cartes[k] = sc.get("annee")
    annees = annees_des_phrases(ph, annees_cartes)
    frise_et_periode(anim, annees)
    if rendu_histoire() == "planches":
        _corriger_chrono(anim, annees, ph)
        return _cinema(poser_planches(anim, script, annees, journal), script, journal)
    plans = choisir_plans(script, anim)
    if sujet or not script.get("_peuple"):           # le peuple du récit est gardé (une 2e mise en scène n'a pas le sujet)
        script["_peuple"] = peuple_du_sujet(script.get("sujet_titre") or (sujet or {}).get("titre") or script.get("titre") or "",
                                            (sujet or {}).get("cles") or ()) or ""
    peuple = script.get("_peuple") or None
    remarques = {int(k): v for k, v in (script.get("_remarques_auteur") or {}).items() if str(k).isdigit()}
    try:
        from .commun import reglages
        relief_ok = relief_reel if relief_reel is not None else bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("DONNEES_REELLES"))
        _ = reglages
    except Exception:
        relief_ok = False
    plongees, precedent, dernier_plan, deja, dernier_chef = {}, None, None, {}, ""
    principal = cartes[0]
    for k in sorted(plans):
        code = plans[k]
        texte = ph[k]["ecrit"]
        sc_c = _carte_de_phrase(scenes, k) or principal
        if code == "accroche":                       # A1 : le cœur de l'empire (la carte où l'histoire commence)
            lieu = None
            sc_c = next((c for c in cartes if (c.get("phrases") or [0])[0] > 0), sc_c)
            f0 = (sc_c.get("formes") or [{}])[0]
            c = centre(f0.get("geometry") or {}) if f0 else None
            if c:
                lieu = dict(nom="", lat=c[0], lon=c[1], source="territoire de la carte")
        else:
            lieu = lieu_de_phrase(k, texte, sc_c, annees[k])
        if not lieu:
            journal(f"  🎬 phrase {k} : aucun lieu sûr → reste sur la carte")
            continue
        couleur = ((sc_c.get("formes") or [{}])[0] or {}).get("couleur") or "rouge"
        d = direction_dite(texte)
        if d is None and precedent and code in ("chevauchee", "invasion", "traversee", "soumission", "siege", "bataille"):
            if abs(precedent["lat"] - lieu["lat"]) + abs(precedent["lon"] - lieu["lon"]) > 0.5:
                d = cap((precedent["lat"], precedent["lon"]), (lieu["lat"], lieu["lon"]))
        annee = annees[k]
        moderne = isinstance(annee, int) and annee >= 1870          # B9
        relief = None
        if relief_ok:
            try:
                from . import relief as R
                relief = R.chercher(lieu["lat"], lieu["lon"], journal=lambda *a: None)
            except Exception:
                relief = None
        # A5 / A9 (13/12) : un plan déjà joué ailleurs dans la vidéo = une AUTRE variante (côté, disposition, caméra)
        variante = deja.get(code, 0)
        deja[code] = variante + 1
        dernier_plan = (code, k, variante)
        P = PLANS[code]
        from .histoire import nom_annee
        chef, cible = acteurs(texte, code, lieu, dernier_chef)
        if chef and not GROUPE.search(_plat(chef)):
            dernier_chef = chef
        compo = composition(code, texte, lieu)
        titre_lieu = titre_du_plan(code, texte, lieu, cible).upper()[:22]
        plongees[k] = dict(
            type="plongee", phrases=[k], plan=code, variante=variante, camera=P["camera"],
            lieu=dict(nom=lieu.get("nom") or "", lat=lieu["lat"], lon=lieu["lon"], source=lieu.get("source", "")),
            biome=biome(lieu["lat"], lieu["lon"], texte, relief), relief=relief, cap=d,
            direction=(f"VERS {nom_du_cap(d)}" if d is not None and code in ("chevauchee", "invasion", "traversee") else ""),
            moment=P["moment"], couleur=couleur, adversaire="bleu" if couleur != "bleu" else "jaune",
            armee=taille_armee(code, texte), moderne=moderne, asie_est=asie_est(lieu["lat"], lieu["lon"]),
            titre_lieu="" if code == "accroche" else titre_lieu,
            annee="" if code == "accroche" or not isinstance(annee, int) else nom_annee(annee),
            part=P["part"], remarque=remarques.get(k, ""), sans_voile=True,
            chef=_court(chef), cible=_court(cible) if _plat(cible) != _plat(titre_lieu) else "", composition=compo,
            rendu=rendu_histoire())
        plongees[k]["culture"], plongees[k]["culture_lieu"] = cultures_du_plan(
            peuple, culture_du_lieu(lieu["lat"], lieu["lon"], annee if isinstance(annee, int) else None), annee)
        if not isinstance(annee, int):                # accroche sans date : l'époque du récit
            ans = [a for a in annees if isinstance(a, int)]
            if ans:
                plongees[k]["culture"], plongees[k]["culture_lieu"] = cultures_du_plan(
                    peuple, culture_du_lieu(lieu["lat"], lieu["lon"], ans[0]), ans[0])
        plongees[k]["an"] = annee if isinstance(annee, int) else next((a for a in annees if isinstance(a, int)), None)
        if plongees[k]["rendu"] == "motion":        # (13/12) dessins game-icons.net : crédit exigé (CC BY 3.0) → description TikTok
            plongees[k]["credit"] = "Dessins : game-icons.net (CC BY 3.0)"
        while signature(plongees[k]) in {signature(x) for j, x in plongees.items() if j != k}:
            plongees[k]["variante"] += 1                             # A9 : jamais un plan cloné
        precedent = lieu
    if not plongees:
        return anim
    # ---- placement dans le temps : la plongée prend le début de SA phrase, la carte reprend après (remontée, C2)
    nouvelles = []
    for sc in scenes:
        if sc.get("type") != "carte" or sc.get("boucle"):
            nouvelles.append(sc)
            continue
        ks = list(sc.get("phrases") or [])
        morceaux, debut = [], 0
        for j, k in enumerate(ks):
            if k in plongees:
                if j > debut:
                    morceaux.append(("carte", ks[debut:j], None))
                morceaux.append(("plongee", [k], plongees[k]))
                debut = j
        morceaux.append(("carte", ks[debut:], None))
        premiere_carte = True
        for genre, kk, pl in morceaux:
            if genre == "plongee":
                nouvelles.append(pl)
                continue
            if not kk:
                continue
            k0 = kk[0]
            c = copy.deepcopy(sc)
            c["phrases"] = kk
            if isinstance(c.get("etiquettes"), list):  # (13/12) une étiquette reste sur le morceau de SA phrase
                c["etiquettes"] = [e for e in c["etiquettes"] if not isinstance(e, dict) or e.get("phrase") in kk]
            if not (premiere_carte and k0 == ks[0] and k0 not in plongees):
                if k0 in plongees:
                    c["debut_part"] = plongees[k0]["part"]
                if not (premiere_carte and k0 == ks[0]):
                    c["_copie_remontee"] = True
                    c["formes_avant"] = []
                    for f in c.get("formes") or []:
                        f["a"] = 0.0
                    c["fleches"] = [] if k0 not in plongees else c.get("fleches", [])
                if k0 in plongees:                   # C2 : la carte reprend zoomée sur le lieu, puis recule
                    L = plongees[k0]["lieu"]
                    c["cadre_avant"] = _boite_autour(L["lat"], L["lon"])
                    c["_remontee"] = True
                    c["zoom_duree"] = 1.6
                    if not premiere_carte or k0 != ks[0]:
                        for f in c.get("formes") or []:
                            f.pop("etapes", None)
            premiere_carte = False
            nouvelles.append(c)
    # C1 : la carte juste avant une plongée zoome sur le lieu à sa fin
    for i, sc in enumerate(nouvelles):
        if sc.get("type") == "carte" and not sc.get("boucle"):
            suivante = next((x for x in nouvelles[i + 1:] if x.get("type") in ("carte", "plongee")), None)
            if suivante and suivante.get("type") == "plongee":
                sc["plonge_fin"] = dict(lat=suivante["lieu"]["lat"], lon=suivante["lieu"]["lon"])
    # D1 : une phrase trop courte reste entière en plongée (part = 1 → la carte reprend à la phrase suivante)
    for sc in nouvelles:
        if sc.get("type") == "plongee":
            k = sc["phrases"][0]
            if sc["plan"] == "accroche":
                sc["part"] = round(max(0.5, min(0.7, 1 - 1.3 / max(2.0, duree_phrase(ph[k])))), 3)   # A2 : 1,3 s de carte au moins
                for c in nouvelles:
                    if c.get("type") == "carte" and (c.get("phrases") or [None])[0] == k and c.get("debut_part"):
                        c["debut_part"] = sc["part"]
                continue
            if duree_phrase(ph[k]) * sc["part"] < 2.6:
                sc["part"] = 1.0
                for c in nouvelles:
                    if c.get("type") == "carte" and c.get("phrases") == [k] and c.get("debut_part"):
                        c["_vide"] = True
                    elif c.get("type") == "carte" and (c.get("phrases") or [None])[0] == k and c.get("debut_part"):
                        c["phrases"] = c["phrases"][1:]
                        c.pop("debut_part", None)
    nouvelles = [c for c in nouvelles if not c.get("_vide") and (c.get("type") != "carte" or c.get("phrases"))]
    # une plongée qui couvre TOUTE sa phrase (part = 1) : la carte suivante reprend zoomée sur le lieu
    for i, sc in enumerate(nouvelles):
        if sc.get("type") == "plongee":
            suivante = next((x for x in nouvelles[i + 1:] if x.get("type") in ("carte", "plongee")), None)
            if suivante and suivante.get("type") == "carte" and not suivante.get("_remontee"):
                L = sc["lieu"]
                suivante["cadre_avant"] = _boite_autour(L["lat"], L["lon"])
                suivante["_remontee"] = True
    # A1 : l'accroche remplace le globe
    if 0 in plongees:
        nouvelles = [s for s in nouvelles if s.get("type") != "globe"]
    # B4 : l'année de chaque phrase sur l'horloge (« cinq ans plus tard » → 1215)
    _corriger_chrono(anim, annees, ph)
    anim["scenes"] = nouvelles
    anim["plans"] = {str(k): plans[k] for k in plongees}
    anim["regles_realisateur"] = len(REGLES)
    journal("  🎬 réalisateur : " + " · ".join(f"{k}:{PLANS[plongees[k]['plan']]['nom']}"
                                              + (f" ({plongees[k]['lieu']['nom']})" if plongees[k]['lieu']['nom'] else "")
                                              for k in sorted(plongees)))
    return _cinema(anim, script, journal)


# ------------------------------------------------------------------ 3 bis. CARTE + PLANCHES (14/12, choix de l'auteur)
# Plus aucune reconstitution : la carte de l'époque reste à l'écran (l'empire grandit, les années défilent) et, sur une
# phrase sur deux au plus, une planche de motion design se pose PAR-DESSUS (scène « calque ») : la personne, le chiffre,
# la bataille ou les mots forts DE LA PHRASE. Tout ce qui est écrit vient de la phrase (rien à deviner : ni décor, ni
# peuple, ni bâtiment). Jamais sur l'accroche ni sur la question, jamais deux phrases de suite, jamais sur la phrase dont
# le chiffre s'affiche déjà sur la carte (compteur).
EMOJI_PLAN = {"bataille": "⚔️", "siege": "🏰", "invasion": "🏹", "chevauchee": "🐎", "soumission": "🛡️", "traversee": "🧭",
              "flotte": "", "commerce": "🐫", "revolte": "🔥", "epidemie": "☠️", "traite": "📜", "partage": "💔",
              "chute": "💥", "apogee": "🗺️", "fondation": "🧱", "rassemblement": "🚩"}
PERSONNE_PLAN = {"couronnement": "👑", "mort": "🕯️", "enfance": "", "fondation": "🧱"}
NOMBRE_NOM = re.compile(r"\b(\d[\d\s.]*|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|douze|quinze|vingt|cent|mille)\s+"
                        r"((?:[a-zà-ÿ]+ ){0,1}[a-zà-ÿ]{4,})", re.I)
ADJECTIFS = {"grands", "grandes", "petits", "petites", "nouveaux", "nouvelles", "vastes", "puissants", "puissantes", "anciens",
             "anciennes", "premiers", "premieres", "derniers", "dernieres", "autres"}
PAS_UNE_CHOSE = re.compile(r"^(ans?|années?|plus|fois|jours?|mois|siecles?|siècles?|décennies?|janvier|février|fevrier|mars|avril|mai|"
                           r"juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre)\b", re.I)


# (15/12, Rome : « En 44 av. J.-C., Jules César… » et « Au IIe siècle, … » : la date n'était pas retirée → aucun sujet
# trouvé, plus aucune planche sur César, Octave, Marc Aurèle)
DEBUT_PHRASE = re.compile(r"^(?:(?:av|apr)\.?\s*J\.?-?C\.?[\s,]*|(?:avant|apr[eè]s)\s+J[ée]sus-Christ[\s,]*|"
                          r"[IVXLC]+(?:e|er|[eè]me)\s+si[eè]cle(?:\s+(?:av|apr)\.?\s*J\.?-?C\.?)?[\s,]*|(?:en|vers|d[eè]s|au|aux|le(?=\s+\d)|puis|mais|pourtant|alors|enfin|ensuite|et|or|cinq|dix|deux|trois|quelques|"
                          r"[ée]t[ée]|hiver|printemps|automne|d[ée]but|fin|ans|ann[ée]es|plus|tard|ao[uû]t|[a-zéû]+bre|janvier|f[ée]vrier|mars|avril|mai|juin|juillet|\d+)\b[\s,]*|"
                          r"(?:lors|apr[eè]s|avec|dans|sous|face|pendant|durant|selon|malgr[eé]|[aà] la mort)\b[^,]{0,40},\s*)", re.I)
TITRES_PROCHES = (r"(?:son|sa|ses|leur) (?:fid[eè]le |jeune |vieux |grand )?(?:g[ée]n[ée]ral|petit-fils|fils|fille|fr[eè]re|"
                  r"[ée]pouse|h[ée]ritier|successeur|alli[ée]|neveu|oncle|p[eè]re|m[eè]re)")
GROUPE_SUJET = re.compile(r"^(?:il|elle|ils|elles|(?:le|la|les|l'|ses|son|sa|leur|leurs|ce|cette|ces|des|un|une) ?(?:(?:jeune|grand|"
                          r"grande|vieux|terrible|redoutable|nouveau|nouvelle|fid[eè]le|petit-fils|g[ée]n[ée]ral|puissant|vaste|"
                          r"quatre|trois|deux|cinq) )*[\w’-]+(?: (?:[A-ZÀ-Ý][\w'’-]+|mongol|mongols|rivaux|ottoman|romain|nomades?))*)\s+")


def sans_debut(texte):
    """« En 1206, lors d'un grand qurultay, il devient… » → « il devient… » (dates, liaisons et compléments retirés)."""
    t = re.sub(r"^\s*Sauf qu(?:e\s+|['’])", "", texte.strip())   # (24/12) médaillon « SAUF » de la personne « Sauf que Pline… »
    for _ in range(12):
        u = DEBUT_PHRASE.sub("", t, count=1)
        if u == t:
            break
        t = u
    return t


def nom_commun_elide(nom):
    """(20/12, Chute de Rome : « L'autorité centrale s'effondre » → médaillon « L » de la personne « L'autorité ») un mot
    élidé (« L'autorité », « L'armée », « D'immenses ») suivi d'un nom commun connu n'est pas un nom de personne."""
    m = re.match(r"^[LlDd]['’](\w+)", str(nom or ""))
    if not m:
        return False
    from .chronologie import _nature
    return _nature(m.group(1).lower()) in ("NOM", "ADJ", "VER")


def sujet(texte, dernier=""):
    """(14/12, vidéo des Mongols : « ses cavaliers rasent Samarcande » faisait de Samarcande le « chef » qui meurt ensuite)
    La PERSONNE sujet de la phrase : un nom propre en tête (après « En 1206, », « Puis »…), « son général Djébé »,
    « le jeune Gengis Khan », ou « il / le conquérant » = la personne d'avant. Sinon rien (un groupe, une armée, une ville
    ne sont pas une personne)."""
    t = sans_debut(texte)
    t = t[:1].lower() + t[1:] if t[:3].lower() in ("son", "sa ", "ses", "leu", "le ", "la ") else t
    nom = r"([A-ZÀ-Ý][\w\-’']+(?:\s+(?:[A-ZÀ-Ý][\w\-’']+|khan))*)"
    m = re.match(TITRES_PROCHES + r"\s+" + nom, t) or re.match(r"(?:le|la) (?:jeune|grand|vieux|futur|redoutable|terrible) " + nom, t) \
        or re.match(r"(?:[Ll]a )?[Mm]ort (?:de |d['’])" + nom, t)        # (15/12) « la mort de Marc Aurèle clôt… »
    if m:
        return m.group(1)
    m = re.match(nom + r"(?:,\s+(?:son|sa|leur|le|la|l'|un|une)\b[^,]{2,40},)?\s+(?=[a-zà-ÿ])", t)
    if m and not GROUPE.search(_plat(m.group(1))) and _plat(m.group(1)).split()[0] not in (
            "le", "la", "les", "l'", "un", "une", "des", "ses", "son", "sa", "il", "elle", "ils", "ce", "cette", "mais", "et") \
            and not nom_commun_elide(m.group(1)):
        return m.group(1)
    if re.match(r"(?:il|elle)\b|(?:le|la) (?:redoutable |grand |vieux |jeune |terrible |nouveau )?(?:conqu[ée]rant|khan|empereur|"
                r"chef|roi|souverain|sultan|reine|imp[ée]ratrice|ma[iî]tre|dictateur)\b", t, re.I):
        return dernier
    return ""


def _apres(texte, chef):
    """Ce que fait le sujet (« Temüjin écrase ses rivaux et soumet les tribus » → « écrase ses rivaux et soumet les tribus »)."""
    from . import explication as EX
    t = sans_debut(texte)
    if chef and t.startswith(chef):
        reste = re.sub(r"^,\s+[^,]{2,40},", "", t[len(chef):])      # « Ögedei, son troisième fils, devient… »
    else:
        m = re.match(TITRES_PROCHES + r"\s+[A-ZÀ-Ý][\w\-’']+(?:\s+(?:[A-ZÀ-Ý][\w\-’']+|khan))*\s+", t[:1].lower() + t[1:]) \
            or re.match(r"(?:le|la) (?:jeune|grand|vieux|futur) [A-ZÀ-Ý][\w\-’']+(?:\s+[A-ZÀ-Ý][\w\-’']+)*\s+", t) \
            or GROUPE_SUJET.match(t[:1].lower() + t[1:])
        reste = t[m.end():] if m else t
    if chef and chef in reste:                        # « le qurultay proclame Temüjin grand khan » → « grand khan »
        apres = reste.split(chef, 1)[1].strip(" ,")
        reste = apres if len(apres.split()) >= 2 else reste
    x = EX._morceau(reste, 0, 7)
    if " et " in x and len(x.split(" et ", 1)[1].split()) < 3 and len(x.split()) < len(reste.split(" et ")[0].split()) + 4:
        x = x.split(" et ", 1)[0]
    return x.strip()


ROMAINS = re.compile(r"^(?:ier|ire|i{1,3}|iv|vi{0,3}|ix|xi{0,3}|xiv|xv|xvi{0,3}|er|e|le|la|de|du|d|l|von|van|al|ibn|ben)$", re.I)


def initiales(nom):
    """(19/12, « Théodose Ier » gravé « TI ») les initiales d'un nom, sans numéro de règne (Ier, II, XIV) ni petit mot
    (« le Grand » → « AG » pour Alexandre le Grand)."""
    mots = [w for w in re.split(r"[\s\-]+", str(nom or "").strip()) if w and not ROMAINS.match(w)]
    return "".join(w[0] for w in mots[:2]).upper()


def nombre_dit(texte):
    """« quatre royaumes rivaux » → « 4 ROYAUMES » ; jamais une année, une durée ni le chiffre du compteur de la carte."""
    from .histoire import compteur_de
    if compteur_de(texte):
        return ""
    m = re.search(r"\b(\d+(?:[.,]\d+)?|un|une|deux|trois|quatre|cinq|dix|cent)\s+(millions?|milliards?)\s+d(?:e |['’])"
                  r"([a-zà-ÿ]{4,})", texte, re.I)
    if m:                                            # (15/12, Rome : « un million de résidents ») → « 1 MILLION DE RÉSIDENTS »
        n = m.group(1).lower()
        v = NOMBRES.get(n) or n
        unite = m.group(2).lower().rstrip("s") + ("s" if str(v) not in ("1",) else "")
        return f"{v} {unite} de {m.group(3)}".upper().replace("DE A", "D'A").replace("DE H", "D'H")
    # (19/12, Rome refaites : « 4 SEPTEMBRE », « 18 JUILLET », « 192 PLONGE », « 2 SIÈCLES » en gros compteur) une date, une
    # année dite ou une durée n'est jamais une quantité de choses
    from .histoire import annees_dites
    annees = {abs(a) for a in annees_dites(texte)}
    for m in NOMBRE_NOM.finditer(texte):
        n, nom = m.group(1).strip(), m.group(2)
        if PAS_UNE_CHOSE.search(nom):
            continue
        if n[0].isdigit() and int(re.sub(r"\D", "", n) or 0) in annees:
            continue
        v = NOMBRES.get(n.lower()) if not n[0].isdigit() else int(re.sub(r"\D", "", n) or 0)
        if not v or (n[0].isdigit() and 1000 <= v <= 2100 and len(re.sub(r"\D", "", n)) == 4):
            continue
        mots = nom.split()
        tete = mots[1] if len(mots) > 1 and _plat(mots[0]) in ADJECTIFS else mots[0]
        if PAS_UNE_CHOSE.search(tete):
            continue
        return f"{v} {tete}".upper()
    return ""


def sans_mot_qui_pend(t):
    """(15/12, Rome : « se proclame dictateur à vie avant d'être ») : un rôle ne finit jamais sur un mot qui annonce une suite."""
    t = str(t or "").strip(" ,;:")
    for _ in range(4):
        u = re.sub(r"\s+(?:avant|apr[eè]s|pour|sans|de|du|des|d['’](?:[eê]tre|avoir)|à|au|aux|et|ou|puis|par|en|le|la|les|"
                   r"un|une|son|sa|ses|qui|que|dont|cet|cette|ce|d['’]une?|l['’]une?)$", "", t, flags=re.I).strip(" ,;:")
        if u == t:
            break
        t = u
    return t


def role_entier(action, n=40):
    """(25/12, Cannes : « HANNIBAL, prépare une double enveloppe qui va ») trop long : coupé AVANT la partie qui ne tient pas."""
    from . import explication as EX
    court = sans_mot_qui_pend(EX._court(action, n))
    if len(court) >= len(str(action or "").strip(" .,;:!")):
        return court
    suite = str(action).strip()[len(court):].lstrip()
    if suite[:1].isupper():                          # (27/12, « meurt lors d'un combat aux îles » [Philippines]) le nom propre est coupé
        court = re.sub(r"\s+(?:à|aux?|en|dans|sur|vers|de|du|des|d['’])\s*(?:(?!\b(?:à|aux?|en|dans|sur|vers|de|du|des)\b).)*$", "", court) or court
    return sans_mot_qui_pend(re.split(r"\s+(?:qui|que|dont|où|tandis|pendant|afin|pour|avant|après|en \w+ant)\b|\s*[,;:]", court)[0]) or court


def est_personne(nom, texte=""):
    """Un nom de personne (« Marc Antoine », « son rival Brutus ») plutôt qu'un lieu ou un peuple : précédé d'un mot de
    parenté ou de fonction, ou fait de prénoms / noms sans article et absent des lieux connus (GeoNames, Pleiades)."""
    nom = str(nom or "").strip()
    if not nom or GROUPE.search(_plat(nom)):
        return False
    mots_ = [w for w in re.split(r"[\s-]+", nom) if w.lower() not in ("de", "d", "du", "le", "la", "von", "van", "al", "ibn", "ben")]
    if not mots_ or not all(w[:1].isupper() for w in mots_) or (texte and nom not in str(texte)):
        return False                                   # (16/12) « Pourtant ville » (mots en vrac) n'est pas une personne
    if re.search(r"\b(?:rival|fils|fille|frère|père|mère|général|empereur|impératrice|roi|reine|consul|chef|neveu|oncle|"
                 r"épouse|mari|successeur|lieutenant|allié|ennemi|pharaon|sultan|khan|tsar|calife|pape|dictateur)\s+(?:de\s+)?"
                 + re.escape(nom), str(texte or ""), re.I):
        return True
    try:
        from .histoire import _ville
        premier = _plat(nom.split()[0])
        return (_ville(nom, []) is None and len(nom.split()) >= 2 and premier not in
                {"grande", "grand", "haute", "haut", "basse", "bas", "nouvelle", "nouveau", "petite", "petit", "saint", "sainte",
                 "mont", "golfe", "mer", "royaume", "empire", "republique", "cite", "iles", "ile"})
    except Exception:
        return False


# (18/12, vidéo des Mongols du 15/12 : 👑 sur Ögedei, 🏰 château de conte de fées sur Pékin) : la couronne seulement pour
# les peuples qui en portaient ; plus jamais le château de conte (🏰) — un siège = ⚔️, ou 🔥 s'il y a pillage / incendie
SANS_COURONNE = {"steppe", "islam", "amerique", "sahel", "viking"}
PILLAGE = re.compile(r"\b(pill|incendi|br[uû]l|ras[ea]|rasent|d[ée]vast|saccag|ravag)", re.I)


def emoji_du_plan(code, texte, peuple=None):
    if code == "siege":
        return "🔥" if PILLAGE.search(texte) else "⚔️"
    if code == "couronnement" and peuple in SANS_COURONNE:
        return ""
    return PERSONNE_PLAN.get(code) if code in PERSONNE_PLAN else EMOJI_PLAN.get(code, "")


def planche_de(k, texte, code, annee, chef, cible, peuple=None):
    """La planche d'une phrase (forme connue de explication.js / motion.js), tout tiré de la phrase."""
    from . import explication as EX
    from .histoire import nom_annee
    from .histoire import annees_dites
    # (17/12, Rome : « 272 AV. » sur la planche de Carthage, phrase sans date — l'année de la carte d'avant) : une planche
    # n'écrit que l'année DITE dans sa phrase
    an = nom_annee(annee) if isinstance(annee, int) and annee in annees_dites(texte) else ""
    nb = nombre_dit(texte)
    if code == "flotte" and not nb:                  # (27/12, Magellan) voilier de plaisance et ferry en 1520 : la carte ou l'océan suffit
        return None
    action = _apres(texte, chef)
    if re.match(r"(?:de|du|des|d['’]|à|au|aux|et|ou|par|en)\b", action or "", re.I):
        action = ""                                  # (17/12) « DE BRENNUS PILLENT », « DU CAP BON ÉCHOUE » : morceau coupé
    titre_recu = re.search(r"\btitre(?:\s+(?:supr[eê]me|imp[ée]rial|honorifique|de prince|d[ée]finitif))?\s+d(?:e |['’])"
                           r"([A-ZÀ-Ý][\w’'-]+)", texte)        # (17/12) « du titre suprême d'Auguste »
    if code == "couronnement" and titre_recu and chef and titre_recu.group(1) not in chef:
        x = titre_recu.group(1)                      # (15/12) « reçoit le titre d'Auguste » (pas « offre à Octave… »)
        action = f"reçoit le titre {'d’' if x[0] in 'AEIOUÉÈÂÎYH' else 'de '}{x}"
    if nb:                                           # le chiffre seul : la phrase est déjà dans les sous-titres
        pl = dict(forme="chiffres", infos=[dict(valeur=nb, texte="")])
    elif code in PERSONNE_PLAN and chef and not GROUPE.search(_plat(chef)):
        pl = dict(forme="personne", nom=chef, role=role_entier(action), points=[an] if an else [],
                  couleur="#9aa3b5" if code == "mort" else None, emoji=emoji_du_plan(code, texte, peuple) or None,
                  initiales=initiales(chef))
    elif code in EMOJI_PLAN:
        # (15/12, Rome : « Octave écrase Marc Antoine et Cléopâtre à Actium » titrée « Marc Antoine ») : pour une bataille,
        # un siège ou une conquête, le LIEU dit après « à / près de / jusqu'au » passe avant l'adversaire
        lieu = re.findall(r"\b(?:à|près d['’]|près de|jusqu['’](?:au|à|aux))\s+"
                          r"((?:(?:golfe|mont|fleuve|mer|lac|détroit|désert) )?(?:le |la )?[A-ZÀ-Ý][\w’'-]+(?:\s+[A-ZÀ-Ý][\w’'-]+)*)",
                          texte)
        tete = re.match(r"((?:L['’]|Le |La |Les )?[A-ZÀ-Ý][\w’'-]+)", sans_debut(texte))   # « L'Empire survivra… »
        titre = (lieu[-1] if lieu and code in ("bataille", "siege", "invasion", "apogee", "soumission") else "") \
            or cible or chef or (tete.group(1) if tete and code == "chute" else "")
        if not titre:                                # (18/12, Mongols : « 💔 POURTANT QUERELLES ») : sans nom, pas de planche
            return None
        # (16/12, Rome : « En 31 av. J.-C., Octave écrase la flotte de son rival Marc Antoine » → planche « ⚔️ Marc Antoine »,
        # une PERSONNE écrite comme un lieu) : sans lieu dit, une bataille entre deux personnes = « Octave contre Marc Antoine »
        if not lieu and chef and cible and titre == cible and code in ("bataille", "invasion", "soumission", "siege") \
                and est_personne(cible, texte):
            titre = f"{chef} contre {cible}"
        elif not lieu and (est_personne(titre, texte) or _chef_seul(titre, chef)) and len(str(titre).split()) <= 3:
            # (18/12, Mongols du 15/12 : « ⚔️ Temüjin » écrit comme un LIEU pour « Temüjin bat ses anciens alliés ») : une
            # bataille sans lieu dit, menée par une personne, = la planche de cette personne
            # (16/12, Rome : « 🗺️ Trajan », « 🧱 Hadrien » : une PERSONNE sur une planche de lieu) → la planche de la personne
            pl = dict(forme="personne", nom=titre, role=role_entier(_apres(texte, titre) or action),
                      points=[an] if an else [], emoji=emoji_du_plan(code, texte, peuple),
                      initiales=initiales(titre))
            pl = {c: v for c, v in pl.items() if v not in (None, "", [])}
            pl["phrases"] = [k]
            return pl if EX.montre(pl, texte) else None
        # (18/12, Mongols du 15/12 : « bat ses anciens alliés PARMI ») : jamais de petit mot qui pend à la fin
        pl = dict(forme="lieu", emoji=emoji_du_plan(code, texte, peuple), titre=EX._court(titre, 32),
                  cartes=[dict(grand=an, petit=sans_mot_qui_pend(EX._court(action or " ".join(EX.mots_forts(texte, 2)), 30)))]
                  if an else [])
    else:                                            # (14/12) rien de sûr à montrer : la carte suffit (jamais de mots en vrac)
        return None
    pl = {c: v for c, v in pl.items() if v not in (None, "", [])}
    if pl.get("forme") == "chiffres":
        pl["infos"] = [dict(valeur=nb, texte="")]
    pl["phrases"] = [k]
    if not EX.montre(pl, texte):                     # règle principale : la planche montre CE QUI EST DIT
        return None
    return pl


def _chef_seul(titre, chef):
    """Le titre de la planche est le SUJET de la phrase (« Temüjin bat… »), un seul nom qui n'est ni un lieu ni un peuple."""
    if not titre or titre != chef or GROUPE.search(_plat(chef)) or not str(chef)[:1].isupper():
        return False
    try:
        from .histoire import _ville
        return _ville(chef, []) is None
    except Exception:
        return False


def _signature_planche(pl):
    return json.dumps({c: v for c, v in pl.items() if c not in ("phrases", "portrait", "a", "duree", "debut", "fin")},
                      sort_keys=True, ensure_ascii=False).upper()


def _portrait_de(nom, portraits):
    """Le portrait d'époque (portraits.py) de cette personne, s'il a été trouvé : (clé de phrase, portrait) ou (None, None)."""
    pn = _plat(nom)
    for cle, pt in (portraits or {}).items():
        q = _plat((pt or {}).get("nom", ""))
        if pt.get("data") and q and (q == pn or (len(pn) > 4 and (pn in q or q in pn))):
            return cle, pt
    return None, None


def _cinema(anim, script, journal=print):
    """(18/12) Réalisateur cinématographique : intention, composition, transition et scène historique de chaque carte."""
    try:
        from . import cinema
        return cinema.appliquer(anim, script, journal)
    except Exception as e:                           # jamais une vidéo perdue pour un effet de caméra
        journal(f"  ⚠️ réalisation cinéma impossible : {e}")
        return anim


def poser_planches(anim, script, annees, journal=print):
    """Pose les scènes « calque » (planches sur la carte). Rejouable : les anciennes planches et plongées sont retirées."""
    ph = script["phrases"]
    n = len(ph)
    if anim.get("_avant_plongees"):                  # une vidéo faite avec des plongées repart de ses cartes d'origine
        anim["scenes"] = copy.deepcopy(anim.pop("_avant_plongees"))
    scenes = [s for s in anim["scenes"] if s.get("type") not in ("plongee", "calque") and not s.get("_copie_remontee")]
    for s in scenes:
        for cle in ("debut_part", "plonge_fin", "_remontee"):
            s.pop(cle, None)
    from .histoire import compteur_de
    auteur = {int(k): v for k, v in (script.get("_plans_auteur") or {}).items() if str(k).isdigit()}
    trajets = {int((s.get(c) or {}).get("phrase", -1)) for s in scenes for c in ("campagne", "voyage") if isinstance(s.get(c), dict)}
    peuple = script.get("_peuple") or peuple_du_sujet(script.get("sujet_titre") or script.get("titre") or "") or None
    cand, dernier_chef, faits = [], "", {}
    for k in range(1, n - 1):
        texte = ph[k]["ecrit"]
        code = plan_de(texte, k, n)
        chef = sujet(texte, dernier_chef)
        _, cible = acteurs(texte, code, None, "")
        if not cible or _plat(cible) == _plat(chef):
            autres = [x for x in noms_propres(texte) if _plat(x) != _plat(chef) and _plat(x) not in _plat(chef)
                      and _plat(x).split()[0] not in ("en", "puis", "mais", "pourtant", "alors", "et")]
            cible = autres[-1] if autres else ""
        if code == "couronnement" and not chef:     # (15/12) « le Sénat offre à Octave le titre d'Auguste » → Octave
            # (17/12, Alexandre : « il succède À Philippe » faisait de PHILIPPE le chef, puis « il siège Tyr », « il meurt à
            # Babylone » = Philippe) : seulement après un verbe qui DONNE (offre, confère…) ; « couronne / proclame / sacre X »
            # → X ; jamais le prédécesseur (« succède à », « hérite de »)
            m = re.search(r"\b(?:offre|offrent|conf[eè]re|conf[eè]rent|accorde|accordent|d[ée]cerne|d[ée]cernent|donne|donnent|"
                          r"remet|remettent)\b[^.]{0,30}?\bà ([A-ZÀ-Ý][\w’'-]+(?:\s+[A-ZÀ-Ý][\w’'-]+)*)", texte) \
                or re.search(r"\b(?:couronne|couronnent|proclame|proclament|sacre|sacrent|nomme|nomment|[ée]lit|[ée]lisent)\s+"
                             r"([A-ZÀ-Ý][\w’'-]+(?:\s+[A-ZÀ-Ý][\w’'-]+)*)", texte)
            pronom = re.match(r"(?:il|elle)\b", sans_debut(texte), re.I)
            chef = (m.group(1) if m else "") or ("" if pronom or re.search(r"\bsucc[eè]d|\bh[ée]rit", texte) else cible) \
                or (dernier_chef if pronom else "")
        if chef:
            dernier_chef = chef
        if auteur.get(k) == "carte" or compteur_de(texte) or k in trajets:
            continue                                 # (18/12) le trajet d'une campagne se lit sur la carte : rien par-dessus
        pl = planche_de(k, texte, code, annees[k] if k < len(annees) else None, chef, cible, peuple)
        if not pl:
            continue
        if pl["forme"] == "personne":                # le vrai portrait dans le médaillon ; il quitte alors le coin de la carte
            cle, pt = _portrait_de(pl["nom"], script.get("_portraits"))
            if pt:
                pl["portrait"] = pt["data"]
                pl.pop("initiales", None)
        faits[k] = pl
        imp = IMPORTANCE.get(code, 2) + (3 if pl["forme"] in ("personne", "chiffres") else 0) + (5 if auteur.get(k) else 0)
        cand.append((imp, k))
    pris = set()
    maxi = max(1, (n - 2) // 2)
    for _, k in sorted(cand, key=lambda x: (-x[0], x[1])):
        if len(pris) >= maxi:
            break
        if k - 1 in pris or k + 1 in pris:
            continue
        # (18/12, Mongols du 15/12 : « 4 KHANATS » deux fois, phrases 10 et 13) : jamais deux fois la même planche
        if any(_signature_planche(faits[k]) == _signature_planche(faits[j]) for j in pris):
            continue
        pris.add(k)
    calques = [dict(type="calque", phrases=[k], planches=[faits[k]], sans_voile=True) for k in sorted(pris)]
    montres = {_plat(faits[k]["nom"]) for k in pris if faits[k].get("portrait")}
    for s in scenes:                                 # pas deux fois le même portrait (coin de la carte + planche)
        if isinstance(s.get("portrait"), dict) and _plat(s["portrait"].get("nom", "")) in montres:
            s.pop("portrait", None)
    sortie = []
    for s in scenes:
        sortie.append(s)
    for c in calques:                                # chaque planche juste après la scène de sa phrase
        k = c["phrases"][0]
        i = max((j for j, s in enumerate(sortie) if (s.get("phrases") or [99])[0] <= k), default=len(sortie) - 1)
        sortie.insert(i + 1, c)
    anim["scenes"] = sortie
    anim["plans"] = {str(k): faits[k]["forme"] for k in sorted(pris)}
    anim["regles_realisateur"] = len(REGLES)
    journal("  🎬 planches sur la carte : " + (" · ".join(f"{k}:{faits[k]['forme']}" for k in sorted(pris)) or "aucune"))
    return anim


def duree_phrase(p):
    if p.get("duree"):
        return float(p["duree"])
    return max(1.5, len(str(p.get("ecrit") or "").split()) / 3.2)


def _corriger_chrono(anim, annees, phrases=None):
    from .histoire import nom_annee, annees_dites
    chrono = anim.get("chrono") or []
    # (16/12, vidéo de Rome : l'année DÉFILAIT de 31 à 27 av. J.-C. pendant « en 32 av. J.-C., … », et de 127 à 192 pendant
    # « en 180, … ») : un défilement qui passe sur une phrase DATÉE sans montrer son année est remplacé par l'année de chaque
    # phrase (une horloge juste vaut mieux qu'une animation fausse)
    if phrases:
        dites = [(annees_dites(p.get("ecrit") if isinstance(p, dict) else p) or [None])[0] for p in phrases]
        groupes = {}
        for c in chrono:
            if isinstance(c.get("fin_phrase"), int) and isinstance(c.get("phrase"), int):
                groupes.setdefault((c["phrase"], c["fin_phrase"]), []).append(c)
        faux = set()
        for (p0, p1), cs in groupes.items():
            vals = {str(c.get("heure") or "") for c in cs}
            if any(isinstance(dites[k], int) and nom_annee(dites[k]) not in vals
                   for k in range(p0, min(p1, len(dites) - 1) + 1) if k < len(dites)):
                faux.add((p0, p1))
        if faux:
            chrono = [c for c in chrono if (c.get("phrase"), c.get("fin_phrase")) not in faux]
            for (p0, p1) in faux:
                modele = groupes[(p0, p1)][0]
                for k in range(p0, p1 + 1):
                    a = dites[k] if k < len(dites) and isinstance(dites[k], int) else (annees[k] if k < len(annees) else None)
                    if isinstance(a, int) and not any(c.get("phrase") == k for c in chrono):
                        chrono.append(dict(phrase=k, heure=nom_annee(a), chapitre=modele.get("chapitre", ""),
                                           groupe=modele.get("groupe") or nom_annee(a)))
            chrono.sort(key=lambda c: (c.get("phrase") if isinstance(c.get("phrase"), int) else 10 ** 6, c.get("f") or 0))
    par_phrase = {}
    for c in chrono:
        par_phrase.setdefault(c.get("phrase"), []).append(c)
    affichee = None
    out = []
    dites_ = [(annees_dites(p.get("ecrit") if isinstance(p, dict) else p) or [None])[0] for p in phrases] if phrases else []
    for k in range(len(annees)):
        for c in par_phrase.get(k, []):
            # (16/12, Rome) une année fixe qui contredit l'année DITE dans la phrase (« 264 » pendant « en 31 av. J.-C. »)
            if k < len(dites_) and isinstance(dites_[k], int) and c.get("fin_phrase") is None and c.get("f") is None \
                    and c.get("heure") != nom_annee(dites_[k]):
                c = dict(c, heure=nom_annee(dites_[k]))
            out.append(c)
            affichee = c.get("heure")
        a = nom_annee(annees[k]) if isinstance(annees[k], int) else None
        if a and affichee and a != affichee and k not in par_phrase:
            prec = out[-1] if out else {}
            out.append(dict(phrase=k, heure=a, chapitre=prec.get("chapitre", ""), groupe=prec.get("groupe") or a))
            affichee = a
    for c in chrono:                                 # ce qui n'avait pas de phrase connue reste
        if c.get("phrase") not in range(len(annees)):
            out.append(c)
    anim["chrono"] = out


def accorder_annees(anim, script):
    """(27/12, Magellan refait : « Christophe Colomb découvre des îles des Caraïbes en octobre 1492 » posé APRÈS les images,
    sous l'année 1505 et la frise « 1505 – 1522 ») une phrase changée après les images garde l'horloge et la frise justes.
    Seules les phrases DATÉES mal servies bougent : une année devinée ailleurs (« Le 20 septembre » sous 1519) est gardée.
    Renvoie les phrases corrigées."""
    from .histoire import annees_dites, annees_effectives, nom_annee
    if not isinstance(anim, dict) or anim.get("style") != "histoire" or not anim.get("chrono"):
        return []
    ph = script.get("phrases") or []
    dites = {}
    for k, p in enumerate(ph[1:-1], 1):
        a, b = annees_dites(p.get("ecrit"))[:1], annees_effectives(p.get("ecrit"))[:1]
        if a and a == b and isinstance(a[0], int):
            dites[k] = a[0]
    chrono = [dict(c) for c in anim["chrono"] if isinstance(c, dict)]
    def couvre(c, k):
        d, f = c.get("phrase"), c.get("fin_phrase")
        return isinstance(d, int) and (d <= k <= f if isinstance(f, int) else d == k)
    corrigees, affichee = [], None
    for k in range(len(ph)):
        ici = [c for c in chrono if couvre(c, k)]
        if k in dites:
            an = nom_annee(dites[k])
            if an not in ([str(c.get("heure")) for c in ici] if ici else [affichee]):
                modele = (ici or [c for c in chrono if isinstance(c.get("phrase"), int) and c["phrase"] < k][-1:] or chrono[:1])[0]
                garde = []
                for c in chrono:                     # un défilement qui passe sur la phrase s'arrête avant elle
                    if not couvre(c, k):
                        garde.append(c)
                    elif isinstance(c.get("fin_phrase"), int) and c["phrase"] < k and c is ici[-1]:
                        garde.append({x: v for x, v in c.items() if x not in ("fin_phrase", "f")})
                ici = [dict(phrase=k, heure=an, chapitre=modele.get("chapitre", ""), groupe=modele.get("groupe") or an)]
                chrono = sorted(garde + ici, key=lambda c: (c.get("phrase") if isinstance(c.get("phrase"), int) else 10 ** 6, c.get("f") or 0))
                corrigees.append(k)
        if ici:
            affichee = str(ici[-1].get("heure"))
    if corrigees:
        anim["chrono"] = chrono
    fr = anim.get("frise")
    if isinstance(fr, dict) and isinstance(fr.get("debut"), int) and isinstance(fr.get("fin"), int) and dites:
        marques = [m for m in fr.get("marques") or [] if m.get("phrase") not in corrigees]
        marques += [dict(annee=dites[k], phrase=k) for k in corrigees]
        d, f = min(fr["debut"], *dites.values()), max(fr["fin"], *dites.values())
        if corrigees or (d, f) != (fr["debut"], fr["fin"]):
            avant = f"{fr.get('debut_txt')} – {fr.get('fin_txt')}"
            anim["frise"] = dict(fr, debut=d, fin=f, debut_txt=nom_annee(d), fin_txt=nom_annee(f),
                                 marques=sorted(marques, key=lambda m: m.get("phrase") if isinstance(m.get("phrase"), int) else 10 ** 6))
            anim["lieu_date"] = str(anim.get("lieu_date") or "").replace(avant, f"{nom_annee(d)} – {nom_annee(f)}")
    return corrigees


# ------------------------------------------------------------------ 4. LE STORY-BOARD LISIBLE (site)
def resume(anim, script):
    """Une ligne par phrase : texte, plan, ce qu'on voit, lieu, remarque de l'auteur."""
    ph = script["phrases"]
    pl = {}
    for sc in (anim or {}).get("scenes") or []:
        if sc.get("type") == "plongee":
            pl[sc["phrases"][0]] = sc
    out = []
    for k, p in enumerate(ph):
        sc = pl.get(k)
        code = sc["plan"] if sc else ("question" if k == len(ph) - 1 else "carte")
        P = PLANS.get(code) or dict(nom="Question finale", voit="la question sur la carte du début (la vidéo repart en boucle)")
        out.append(dict(k=k, texte=p["ecrit"], plan=code, nom=P["nom"], voit=P["voit"],
                        lieu=(sc or {}).get("lieu", {}).get("nom", "") if sc else "",
                        direction=(sc or {}).get("direction", "") if sc else "",
                        remarque=((script.get("_remarques_auteur") or {}).get(str(k)) or "")))
    return out


def catalogue():
    """Pour le site : les plans qu'on peut choisir."""
    return [dict(code=c, nom=P["nom"], voit=P["voit"]) for c, P in PLANS.items() if c != "accroche"]


# ------------------------------------------------------------------ 5. LES CHOIX DE L'AUTEUR
def appliquer_choix(script, reponse, journal=print):
    """Réponse du site : {"plans": {"3": "siege"}, "remarques": {"5": "plus de cavaliers"}}. Renvoie True si quelque chose
    change (F2, F3)."""
    change = False
    if not isinstance(reponse, dict):
        return False
    pa = dict(script.get("_plans_auteur") or {})
    for k, code in (reponse.get("plans") or {}).items():
        if str(k).isdigit() and (code in PLANS or code == "carte") and pa.get(str(k)) != code:
            pa[str(k)] = code
            change = True
            journal(f"  ✏️ phrase {k} : plan « {PLANS.get(code, {}).get('nom', code)} » choisi par l'auteur")
    re_ = dict(script.get("_remarques_auteur") or {})
    for k, txt in (reponse.get("remarques") or {}).items():
        txt = str(txt or "").strip()[:300]
        if str(k).isdigit() and txt and re_.get(str(k)) != txt:
            re_[str(k)] = txt
            change = True
            journal(f"  ✏️ phrase {k} : remarque de l'auteur « {txt[:80]} »")
            pa.setdefault(str(k), _plan_de_remarque(txt) or pa.get(str(k)) or "")
            if not pa[str(k)]:
                pa.pop(str(k))
    script["_plans_auteur"] = pa
    script["_remarques_auteur"] = re_
    return change


def _plan_de_remarque(txt):
    """« je veux voir le siège » → siege ; « reste sur la carte » → carte."""
    t = _plat(txt)
    if re.search(r"\bcarte\b", t) and re.search(r"reste|seule|juste|que la", t):
        return "carte"
    for code in ORDRE:
        if any(re.search(m, t) for m in PLANS[code]["mots"]):
            return code
    return None
