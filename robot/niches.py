"""Les deux NICHES de la chaîne (12/12, choix de l'auteur après le scan des créateurs TikTok en motion design) :

1. « L'Histoire en cartes » (format `histoire`) : un empire, une guerre, une conquête racontés en ~65 s sur une carte du
   monde où les VRAIES frontières de l'époque s'animent (robot/frontieres.py + robot/histoire.py). Scan du 11/12 : les
   cartes de guerre / d'histoire animées font 558 000 vues en médiane (17 vidéos sur 40 au-dessus d'1 million) et presque
   personne ne le fait en français.
2. « Et si… ? » (format `et_si`) : un scénario scientifique (« Et si la Lune disparaissait ? ») raconté seconde par
   seconde en motion design. Scan : 1,3 à 1,9 million de vues en médiane, ~6 créateurs, aucun en français.

Chaque sujet a ses SOURCES fixes : des pages Wikipédia précises (français, puis anglais), jamais une recherche au hasard.
`prochains(format_, n)` donne les sujets pas encore mis en vidéo (d'après file.json), dans l'ordre du catalogue.
`cles` (histoire) : morceaux des noms de territoires d'historical-basemaps (« Mongol », « Khanate »…), secours quand l'IA
ne répond pas ; `debut` / `fin` : les années racontées.
"""
import hashlib
import json
import os
import re
import unicodedata

from .accroches import ACCROCHES
from .commun import lire

NICHES = ("histoire", "et_si")

HISTOIRE = [
    dict(titre="Comment les Mongols ont conquis le plus grand empire de l'histoire", fr=["Empire mongol", "Gengis Khan"],
         en=["Mongol Empire"], debut=1200, fin=1300,
         cles=["Mongol Empire", "Great Khanate", "Golden Horde", "Ilkhanate", "Chagatai Khanate"]),
    dict(titre="Comment Rome est passée d'une ville à un empire", fr=["Empire romain", "République romaine"],
         en=["Roman Empire"], debut=-400, fin=200, cles=["Roman Republic", "Roman Empire"]),
    dict(titre="Alexandre le Grand : le plus grand empire en 11 ans", fr=["Alexandre le Grand", "Empire d'Alexandre le Grand"],
         en=["Wars of Alexander the Great"], debut=-500, fin=-300, cles=["Alexander", "Macedon", "Achaemenid"]),
    dict(titre="La chute de l'Empire romain d'Occident", fr=["Chute de l'Empire romain d'Occident"],
         en=["Fall of the Western Roman Empire"], debut=300, fin=500,
         cles=["Western Roman Empire", "Eastern Roman Empire", "Visigoth", "Ostrogoth", "Vandal", "Hun"]),
    # (22/12) sujets des grandes scènes (robot/spectacle.py) : bataille vue du ciel, volcan, océan, ville qui pousse
    dict(titre="La bataille de Cannes : le piège d'Hannibal", fr=["Bataille de Cannes"], en=["Battle of Cannae"],
         debut=-264, fin=-200, cles=["Carthag", "Roman Republic"]),
    dict(titre="Pompéi : le jour où tout bascule", fr=["Pompéi", "Éruption du Vésuve en 79"],
         en=["Eruption of Mount Vesuvius in 79 AD"], debut=-100, fin=100, cles=["Roman Empire", "Roman Republic"]),
    dict(titre="Magellan : le premier tour du monde", fr=["Fernand de Magellan"], en=["Magellan expedition"],
         debut=1492, fin=1530, cles=["Spain", "Portugal"]),
    dict(titre="Rome : la ville qui pousse, de quelques cabanes à une capitale", fr=["Histoire de Rome", "Rome antique"],
         en=["History of Rome"], debut=-700, fin=500, cles=["Roman Republic", "Roman Empire", "Western Roman Empire"]),
    dict(titre="Christophe Colomb : trois navires vers l'inconnu", fr=["Christophe Colomb"],
         en=["Voyages of Christopher Columbus"], debut=1492, fin=1530, cles=["Spain", "Castil", "Portugal"]),
    dict(titre="La bataille de Marathon", fr=["Bataille de Marathon"], en=["Battle of Marathon"], debut=-500, fin=-400,
         cles=["Achaemenid", "Greek", "Athen"]),
    dict(titre="L'Empire ottoman : 600 ans d'histoire en une minute", fr=["Empire ottoman"], en=["Ottoman Empire"],
         debut=1300, fin=1920, cles=["Ottoman"]),
    dict(titre="Comment l'Empire byzantin a tenu mille ans", fr=["Empire byzantin"], en=["Byzantine Empire"],
         debut=400, fin=1453, cles=["Eastern Roman Empire", "Byzantine"]),
    dict(titre="Charlemagne et l'empire qui a donné la France et l'Allemagne", fr=["Empire carolingien", "Charlemagne"],
         en=["Carolingian Empire"], debut=700, fin=900, cles=["Carolingian", "Francia"]),
    dict(titre="Le califat omeyyade : de l'Espagne à l'Inde en un siècle", fr=["Califat omeyyade"], en=["Umayyad Caliphate"],
         debut=600, fin=800, cles=["Umayyad", "Caliphate"]),
    dict(titre="La Reconquista : 800 ans pour l'Espagne", fr=["Reconquista"], en=["Reconquista"], debut=700, fin=1492,
         cles=["Castil", "Aragon", "Portugal", "Caliphate of Córdoba", "Almohad", "Granada", "Leon", "Navarre"]),
    dict(titre="La guerre de Cent Ans en une minute", fr=["Guerre de Cent Ans"], en=["Hundred Years' War"],
         debut=1300, fin=1500, cles=["France", "England", "Burgundy"]),
    dict(titre="La chute de Constantinople en 1453", fr=["Chute de Constantinople"], en=["Fall of Constantinople"],
         debut=1400, fin=1500, cles=["Byzantine", "Ottoman"]),
    dict(titre="Comment une poignée d'Espagnols a fait tomber l'Empire aztèque", fr=["Conquête de l'Empire aztèque"],
         en=["Spanish conquest of the Aztec Empire"], debut=1492, fin=1530, cles=["Aztec", "New Spain", "Spain"]),
    dict(titre="La chute de l'Empire inca", fr=["Conquête de l'Empire inca"], en=["Spanish conquest of the Inca Empire"],
         debut=1500, fin=1600, cles=["Inca", "Spain", "Peru"]),
    dict(titre="L'Empire espagnol : le soleil ne s'y couchait jamais", fr=["Empire colonial espagnol"], en=["Spanish Empire"],
         debut=1492, fin=1815, cles=["Spain", "New Spain", "Peru", "Granada"]),
    dict(titre="L'Empire britannique : un quart de la planète", fr=["Empire britannique"], en=["British Empire"],
         debut=1600, fin=1960, cles=["British", "United Kingdom", "England"]),
    dict(titre="Napoléon : de la Corse à la moitié de l'Europe", fr=["Premier Empire", "Guerres napoléoniennes"],
         en=["Napoleonic Wars"], debut=1783, fin=1815, cles=["France", "Prussia", "Austria", "Russian Empire"]),
    dict(titre="La campagne de Russie de Napoléon", fr=["Campagne de Russie"], en=["French invasion of Russia"],
         debut=1800, fin=1815, cles=["France", "Russian Empire", "Prussia", "Austria"]),
    dict(titre="Comment la Russie est devenue le plus grand pays du monde", fr=["Expansion territoriale de la Russie"],
         en=["Territorial evolution of Russia"], debut=1500, fin=1914, cles=["Russia", "Muscovy", "Moscow"]),
    dict(titre="La conquête de l'Ouest américain", fr=["Expansion territoriale des États-Unis", "Conquête de l'Ouest"],
         en=["Territorial evolution of the United States"], debut=1783, fin=1900, cles=["United States"]),
    dict(titre="La guerre de Sécession en une minute", fr=["Guerre de Sécession"], en=["American Civil War"],
         debut=1815, fin=1880, cles=["United States", "Confederate"]),
    dict(titre="Le partage de l'Afrique : un continent découpé en 30 ans", fr=["Partage de l'Afrique"],
         en=["Scramble for Africa"], debut=1878, fin=1914,
         cles=["French", "British", "German", "Belgian", "Congo", "Italian", "Portuguese"]),
    dict(titre="La Première Guerre mondiale en une minute", fr=["Première Guerre mondiale"], en=["World War I"],
         debut=1900, fin=1920, cles=["German Empire", "Austro-Hungarian", "France", "Russian Empire", "Ottoman",
                                     "United Kingdom", "Italy", "Serbia"]),
    dict(titre="La chute des empires après 1918", fr=["Conséquences de la Première Guerre mondiale"],
         en=["Aftermath of World War I"], debut=1914, fin=1920,
         cles=["Austro-Hungarian", "Ottoman", "German Empire", "Russian Empire", "Poland", "Czechoslovakia", "Yugoslavia"]),
    dict(titre="La Seconde Guerre mondiale en Europe en une minute", fr=["Seconde Guerre mondiale"], en=["World War II"],
         debut=1930, fin=1945, cles=["Germany", "USSR", "Italy", "France", "United Kingdom", "Poland"]),
    dict(titre="L'Empire du Japon : de l'île au Pacifique", fr=["Empire du Japon"], en=["Empire of Japan"],
         debut=1878, fin=1945, cles=["Japan", "Manchu", "Korea"]),
    dict(titre="L'URSS : naissance et chute d'un géant", fr=["Union des républiques socialistes soviétiques"],
         en=["Soviet Union"], debut=1914, fin=1994, cles=["USSR", "Russian Empire", "Russia"]),
    dict(titre="Le mur de Berlin : comment l'Allemagne a été coupée en deux", fr=["Mur de Berlin", "Partition de l'Allemagne"],
         en=["Berlin Wall"], debut=1938, fin=1994, cles=["Germany"]),
    dict(titre="L'Empire perse des Achéménides", fr=["Empire achéménide"], en=["Achaemenid Empire"],
         debut=-700, fin=-323, cles=["Achaemenid", "Persia", "Media"]),
    dict(titre="Carthage contre Rome : les guerres puniques", fr=["Guerres puniques"], en=["Punic Wars"],
         debut=-323, fin=-100, cles=["Carthag", "Roman Republic"]),
    dict(titre="L'Empire de Tamerlan", fr=["Empire timouride", "Tamerlan"], en=["Timurid Empire"], debut=1300, fin=1500,
         cles=["Timurid", "Chagatai"]),
    dict(titre="Les Vikings : de la Scandinavie à l'Amérique", fr=["Âge des Vikings", "Expansion viking"],
         en=["Viking expansion"], debut=700, fin=1100, cles=["Norway", "Denmark", "Sweden", "Kyivan Rus", "Normandy"]),
    dict(titre="L'Empire du Mali, le plus riche du monde", fr=["Empire du Mali"], en=["Mali Empire"], debut=1200, fin=1500,
         cles=["Mali", "Songhai"]),
    dict(titre="L'Empire moghol en Inde", fr=["Empire moghol"], en=["Mughal Empire"], debut=1500, fin=1815,
         cles=["Mughal"]),
    dict(titre="La Chine unifiée par le premier empereur", fr=["Dynastie Qin", "Qin Shi Huang"], en=["Qin dynasty"],
         debut=-400, fin=-200, cles=["Qin", "Han"]),
    dict(titre="Les croisades en une minute", fr=["Croisades"], en=["Crusades"], debut=1000, fin=1300,
         cles=["Jerusalem", "Byzantine", "Seljuk", "Fatimid", "Ayyubid"]),
    dict(titre="La décolonisation : 50 pays libres en 20 ans", fr=["Décolonisation de l'Afrique"],
         en=["Decolonisation of Africa"], debut=1938, fin=1994, cles=["French", "British", "Belgian", "Portuguese"]),
]

ET_SI = [
    dict(titre="Et si la Lune disparaissait ?", fr=["Lune", "Marée"], en=["Moon", "Tide"]),
    dict(titre="Et si le supervolcan de Yellowstone se réveillait ?", fr=["Caldeira de Yellowstone", "Supervolcan"],
         en=["Yellowstone Caldera", "Supervolcano"]),
    dict(titre="Et si la Lune se rapprochait de la Terre ?", fr=["Limite de Roche", "Lune", "Marée"], en=["Roche limit", "Moon"]),
    dict(titre="Et si on descendait au point le plus profond des océans ?", fr=["Fosse des Mariannes", "Challenger Deep"],
         en=["Challenger Deep", "Mariana Trench"]),
    dict(titre="Et si une tempête solaire comme celle de 1859 frappait aujourd'hui ?", fr=["Éruption solaire de 1859"],
         en=["Carrington Event", "Solar storm"]),
    dict(titre="Et si l'astéroïde des dinosaures n'était jamais tombé ?", fr=["Extinction Crétacé-Paléogène", "Chicxulub"],
         en=["Cretaceous–Paleogene extinction event", "Chicxulub crater"]),
    dict(titre="Et si la Terre arrêtait de tourner ?", fr=["Rotation de la Terre", "Force de Coriolis"],
         en=["Earth's rotation"]),
    dict(titre="Et si le champ magnétique de la Terre s'inversait ?", fr=["Inversion du champ magnétique terrestre"],
         en=["Geomagnetic reversal"]),
    dict(titre="Et si toute la glace du Groenland fondait ?", fr=["Inlandsis du Groenland", "Élévation du niveau de la mer"],
         en=["Greenland ice sheet", "Sea level rise"]),
    dict(titre="Et si toute la glace de la Terre fondait ?", fr=["Élévation du niveau de la mer", "Calotte glaciaire"],
         en=["Sea level rise", "Ice sheet"]),
    dict(titre="Et si le Gulf Stream s'arrêtait ?", fr=["Circulation thermohaline", "Gulf Stream"],
         en=["Atlantic meridional overturning circulation"]),
    dict(titre="Et si les abeilles disparaissaient ?", fr=["Syndrome d'effondrement des colonies d'abeilles", "Pollinisation"],
         en=["Colony collapse disorder", "Pollinator decline"]),
    dict(titre="Et si un sursaut gamma touchait la Terre ?", fr=["Sursaut gamma"], en=["Gamma-ray burst"]),
    dict(titre="Et si on tombait dans un trou noir ?", fr=["Trou noir", "Spaghettification"], en=["Black hole", "Spaghettification"]),
    dict(titre="Et si un hiver nucléaire arrivait ?", fr=["Hiver nucléaire"], en=["Nuclear winter"]),
    dict(titre="Et si l'électricité s'arrêtait partout pendant un mois ?", fr=["Panne de courant", "Éruption solaire de 1859"],
         en=["Power outage", "Carrington Event"]),
    dict(titre="Et si on vivait sur Mars ?", fr=["Colonisation de Mars", "Mars (planète)"], en=["Colonization of Mars"]),
    dict(titre="Et si le Soleil s'éteignait ?", fr=["Soleil", "Évolution stellaire"], en=["Sun", "Stellar evolution"]),
    dict(titre="Et si un astéroïde fonçait vers la Terre ?", fr=["Impact cosmique", "Double Asteroid Redirection Test"],
         en=["Impact event", "Double Asteroid Redirection Test"]),
    dict(titre="Et si on creusait un trou à travers la Terre ?", fr=["Structure interne de la Terre", "Forage sg-3 de Kola"],
         en=["Kola Superdeep Borehole", "Structure of Earth"]),
    dict(titre="Et si les océans s'évaporaient ?", fr=["Océan", "Cycle de l'eau"], en=["Ocean", "Water cycle"]),
    dict(titre="Et si on arrêtait de dormir ?", fr=["Privation de sommeil", "Insomnie fatale familiale"],
         en=["Sleep deprivation", "Randy Gardner sleep deprivation experiment"]),
    dict(titre="Et si on vivait sans gravité ?", fr=["Impesanteur", "Effets des vols spatiaux sur le corps humain"],
         en=["Effect of spaceflight on the human body"]),
    dict(titre="Et si un méga-tsunami frappait l'Atlantique ?", fr=["Mégatsunami", "Cumbre Vieja"],
         en=["Megatsunami", "Cumbre Vieja"]),
    dict(titre="Et si la Terre était deux fois plus grosse ?", fr=["Super-Terre", "Gravité de la Terre"],
         en=["Super-Earth", "Gravity of Earth"]),
    dict(titre="Et si Internet s'arrêtait d'un coup ?", fr=["Câble sous-marin", "Internet"], en=["Submarine communications cable"]),
    dict(titre="Et si la population mondiale doublait ?", fr=["Population mondiale", "Surpopulation"],
         en=["World population", "Human overpopulation"]),
    dict(titre="Et si le mammouth revenait ?", fr=["Désextinction", "Mammouth laineux"], en=["De-extinction", "Woolly mammoth"]),
    dict(titre="Et si on buvait de l'eau de mer ?", fr=["Eau de mer", "Déshydratation"], en=["Seawater", "Dehydration"]),
    dict(titre="Et si les dinosaures vivaient encore ?", fr=["Dinosaure", "Oiseau"], en=["Dinosaur", "Origin of birds"]),
    dict(titre="Et si on pouvait voyager à la vitesse de la lumière ?", fr=["Vitesse de la lumière", "Relativité restreinte"],
         en=["Speed of light", "Time dilation"]),
    dict(titre="Et si la Terre n'avait pas d'atmosphère ?", fr=["Atmosphère terrestre", "Effet de serre"],
         en=["Atmosphere of Earth"]),
    dict(titre="Et si un volcan islandais bloquait tous les avions ?", fr=["Éruption de l'Eyjafjöll en 2010"],
         en=["2010 eruptions of Eyjafjallajökull"]),
]

CATALOGUE = {"histoire": HISTOIRE, "et_si": ET_SI}
ETIQUETTES = {"histoire": "HISTOIRE", "et_si": "ET SI… ?"}


def empreinte(titre):
    """Empreinte stable d'un titre, d'après ses mots."""
    bas = "".join(c for c in unicodedata.normalize("NFD", str(titre or "").lower()) if unicodedata.category(c) != "Mn")
    return hashlib.sha1(" ".join(sorted(set(re.findall(r"[a-z0-9]{4,}", bas)))[:8]).encode()).hexdigest()[:10]


def identifiant(format_, s):
    return f"{format_}-" + empreinte(s["titre"])


def deja_faits():
    """Identifiants de sujets des niches déjà mis en vidéo (une vidéo écartée libère son sujet)."""
    return {v.get("sujet_id") for v in (lire("file.json") or {}).get("videos") or []
            if v.get("statut") != "ecartee" and str(v.get("sujet_id") or "").startswith(NICHES)}


def sujet(format_, s):
    """Le sujet tel que le robot l'utilise (comme un sujet du buzz)."""
    return dict(id=identifiant(format_, s), titre=s["titre"], resume=s["titre"], mots_cles=[], hashtags=[], videos=[],
                niche=format_, wiki_fr=list(s.get("fr") or []), wiki_en=list(s.get("en") or []),
                debut=s.get("debut"), fin=s.get("fin"), cles=list(s.get("cles") or []),
                accroche=ACCROCHES.get(s["titre"], ""))


def tous(format_):
    return [sujet(format_, s) for s in CATALOGUE.get(format_) or []]


def trouver(format_, ident):
    return next((s for s in tous(format_) if s["id"] == ident), None)


_BATAILLES = None


def faisabilite(s):
    """(18/12, P11 du prompt de ChatGPT) note de 0 à 100 : un sujet bien documenté donne une meilleure vidéo, plus vite.
    Histoire : batailles datées de la période (Wikidata), territoires suivis sur la carte, pages sources, période ni trop
    courte ni trop longue. « Et si » : pages sources et mots-clés. Rien n'est téléchargé : données déjà dans le dépôt."""
    global _BATAILLES
    pages = len(s.get("wiki_fr") or s.get("fr") or []) + len(s.get("wiki_en") or s.get("en") or [])
    note = min(30, 10 * pages)
    if s.get("format") == "histoire" or s.get("debut") is not None:
        if _BATAILLES is None:
            try:
                with open(os.path.join(os.path.dirname(__file__), "donnees", "batailles.json"), encoding="utf-8") as fh:
                    _BATAILLES = [b[2] for b in json.load(fh)["batailles"]]
            except (OSError, ValueError, KeyError):
                _BATAILLES = []
        d, f = s.get("debut"), s.get("fin")
        if isinstance(d, int) and isinstance(f, int):
            n = sum(1 for a in _BATAILLES if d <= a <= f)
            note += min(35, n // 4)
            duree = f - d
            note += 15 if 30 <= duree <= 800 else 5
        note += min(20, 5 * len(s.get("cles") or []))
    else:
        note += 35 + min(35, 7 * len(s.get("cles") or s.get("mots") or []))
    return int(min(100, note))


def prochains(format_, n=1, exclus=()):
    """Les `n` prochains sujets pas encore faits : les plus FAISABLES d'abord (P11), puis l'ordre du catalogue ; tout fait =
    on recommence au début."""
    faits = deja_faits() | set(exclus)
    L = [s for s in tous(format_) if s["id"] not in faits]
    if not L:
        L = [s for s in tous(format_) if s["id"] not in set(exclus)]
    L = sorted(L, key=lambda s: -faisabilite(s))           # tri stable : à note égale, l'ordre du catalogue
    return L[:max(1, n)]


def du_texte(format_, libre):
    """Un sujet écrit à la main par l'auteur dans une niche (« La guerre de Troie ») : le titre sert de page Wikipédia."""
    t = re.sub(r"\s+", " ", str(libre or "")).strip()[:90]
    return dict(sujet(format_, dict(titre=t, fr=[t], en=[])), libre=True)


def articles(s, journal=print):
    """Les pages Wikipédia du sujet (français d'abord, anglais ensuite) : les sources de la vidéo."""
    from . import sources
    out = []
    for t in s.get("wiki_fr") or []:
        a = sources.article_wikipedia(t, "fr", journal=journal)
        if a:
            out.append(a)
    for t in s.get("wiki_en") or []:
        a = sources.article_wikipedia(t, "en", maxi=60000, journal=journal)
        if a:
            out.append(a)
    if not out:                                           # page introuvable : recherche Wikipédia sur le titre
        out = sources.contexte_wikipedia(s["titre"], n=3, journal=journal)
    # (12/12) vrais chiffres calculés, donnés à l'IA comme un article (jamais inventés par elle)
    from . import impact, inondation
    for calcul in (impact.article(s["titre"]), inondation.article(s["titre"])):
        if calcul:
            out.append(calcul)
            journal(f"  🧮 {calcul['titre']}")
    return out


def pour_le_site():
    """Le catalogue tel que le site l'affiche (Créer → « L'Histoire en cartes » / « Et si… ? ») : docs/donnees/niches.json."""
    return {f: [dict(id=s["id"], titre=s["titre"], accroche=s["accroche"]) for s in tous(f)] for f in NICHES}


if __name__ == "__main__":                                   # python -m robot.niches : met à jour docs/donnees/niches.json
    from .commun import ecrire
    ecrire("niches.json", pour_le_site())
    print({f: len(v) for f, v in pour_le_site().items()})


# (12/12) ce que la vidéo EST, donné à CHAQUE IA de la fabrication (ia.CONTEXTE, posé par principal.fabriquer) : sans lui,
# l'écrivain, le vérificateur, le rédacteur en chef et les contrôles jugeaient une vidéo d'histoire comme une actualité
# (« date dans le passé », « chiffre non confirmé par la presse », « frontières fausses »).
CONTEXTE = {
    "histoire": """

CETTE VIDÉO N'EST PAS UNE ACTUALITÉ : c'est « L'Histoire en cartes » (chaîne Curieuse Terre), un épisode d'HISTOIRE raconté sur
une carte animée. Les sources sont des pages d'encyclopédie (Wikipédia), pas des articles de presse : elles sont la référence,
jamais ta mémoire. NORMAL dans ce format : dates anciennes (« 52 av. J.-C. », « XIIIe siècle »), noms anciens de lieux et de
peuples (Perse, Gaule, Byzance, Khwarezm), frontières DESSINÉES d'après une base de données historique (donc approximatives),
image satellite d'aujourd'hui sous ces frontières, année affichée en très gros. Les chiffres anciens (armées, morts, surfaces)
varient selon les historiens : une estimation des sources dite avec « environ » ou « selon les historiens » n'est pas une erreur.
Une guerre ou un massacre se raconte sans détail sanglant.""",
    "et_si": """

CETTE VIDÉO N'EST PAS UNE ACTUALITÉ : c'est « Et si… ? » (chaîne Curieuse Terre), un SCÉNARIO scientifique imaginaire raconté
dans le temps, en motion design. Les sources sont des pages d'encyclopédie (Wikipédia) : elles sont la référence. NORMAL dans ce
format : conditionnel, conséquences hypothétiques prudentes qui découlent d'un fait des sources (« probablement », « selon les
scientifiques »), échelles de temps énormes (« dans un million d'années »), dessins simples. Un DÉFAUT = un fait scientifique
faux (chiffre, loi physique, date), une catastrophe inventée sans appui dans les sources, ou un scénario présenté comme une
vraie nouvelle.""",
}


def contexte(format_):
    """Texte ajouté à la consigne de chaque IA pour une vidéo de cette niche ("" hors des niches)."""
    return CONTEXTE.get(format_ or "", "")
