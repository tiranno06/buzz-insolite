"""Noms des territoires des cartes d'histoire EN FRANÇAIS (12/12, vidéo des Mongols : « MONGOL EMPIRE », « GREAT JIN »,
« KHWAREZM » écrits en anglais sur la carte).

Cliopatria et historical-basemaps nomment les territoires en anglais. Ordre :
1. `MANUEL` (noms usuels vérifiés à la main) ;
2. Wikidata (CC0) : la page Wikipédia anglaise du territoire (champ « wiki » de Cliopatria) → son nom français
   (GitHub seulement, un seul appel par vidéo) ;
3. règles de traduction (`par_regles` : « X Empire » → « Empire X », « Kingdom of X » → « Royaume de X »…) ;
4. une grande IA pour les noms restés en anglais (`par_ia`).
`anglais(texte)` repère un mot anglais restant (règle « nom_anglais » de la liste de contrôle).
"""
import json
import os
import re
import urllib.parse
import urllib.request

MANUEL = {
    "Mongol Empire": "Empire mongol", "Great Jin": "Empire Jin", "Jin dynasty": "Empire Jin", "Western Xia": "Xia occidentaux",
    "Khwarezmid Empire": "Empire khwarezmien", "Southern Song": "Song du Sud", "Song dynasty": "Empire Song",
    "Yuan dynasty": "Dynastie Yuan", "Ming dynasty": "Dynastie Ming", "Qing dynasty": "Dynastie Qing",
    "Golden Horde": "Horde d'or", "Ilkhanate": "Ilkhanat", "Chagatai Khanate": "Khanat de Djaghataï",
    "Byzantine Empire": "Empire byzantin", "Holy Roman Empire": "Saint-Empire", "Roman Empire": "Empire romain",
    "Roman Republic": "République romaine", "Kingdom of Numidia": "Royaume de Numidie",
    "Greek City-States": "Cités grecques", "Etruscans": "Étrusques", "Parthian Empire": "Empire parthe", "Ottoman Empire": "Empire ottoman", "Abbasid Caliphate": "Califat abbasside",
    "Umayyad Caliphate": "Califat omeyyade", "Fatimid Caliphate": "Califat fatimide", "Seljuk Empire": "Empire seldjoukide",
    "Sultanate of Rum": "Sultanat de Roum", "Delhi Sultanate": "Sultanat de Delhi", "Mamluk Sultanate": "Sultanat mamelouk",
    "Kievan Rus": "Rus de Kiev", "Kingdom of Hungary": "Royaume de Hongrie", "Kingdom of Poland": "Royaume de Pologne",
    "Kingdom of France": "Royaume de France", "Kingdom of England": "Royaume d'Angleterre", "Goryeo": "Goryeo",
    "Achaemenid Empire": "Empire perse", "Macedonian Empire": "Empire d'Alexandre", "Carthage": "Carthage",
    "Carolingian Empire": "Empire carolingien", "Frankish Kingdom": "Royaume franc", "Aztec Empire": "Empire aztèque",
    "Inca Empire": "Empire inca", "Mughal Empire": "Empire moghol", "Russian Empire": "Empire russe",
    "British Empire": "Empire britannique", "Spanish Empire": "Empire espagnol", "Sasanian Empire": "Empire sassanide",
    "Han dynasty": "Dynastie Han", "Tang dynasty": "Dynastie Tang", "Gupta Empire": "Empire gupta",
    "Maurya Empire": "Empire maurya", "Ancient Egypt": "Égypte antique", "New Kingdom of Egypt": "Nouvel Empire égyptien",
    "Hittite Empire": "Empire hittite", "Assyria": "Assyrie", "Neo-Assyrian Empire": "Empire néo-assyrien", "Babylonia": "Babylonie",
    "Timurid Empire": "Empire timouride", "Safavid Empire": "Empire safavide", "Kara-Khitai": "Kara Khitai",
    "Qara Khitai": "Kara Khitai", "Tibetan Empire": "Empire tibétain", "Japan": "Japon", "Korea": "Corée",
}
ADJECTIFS = {"Mongol": "mongol", "Roman": "romain", "Ottoman": "ottoman", "Byzantine": "byzantin", "Persian": "perse",
             "Chinese": "chinois", "Russian": "russe", "British": "britannique", "Spanish": "espagnol", "French": "français",
             "German": "allemand", "Aztec": "aztèque", "Inca": "inca", "Mughal": "moghol", "Seljuk": "seldjoukide",
             "Timurid": "timouride", "Sasanian": "sassanide", "Achaemenid": "achéménide", "Parthian": "parthe",
             "Hittite": "hittite", "Khmer": "khmer", "Tibetan": "tibétain", "Carolingian": "carolingien", "Frankish": "franc",
             "Portuguese": "portugais", "Dutch": "néerlandais", "Swedish": "suédois", "Austrian": "autrichien",
             "Abbasid": "abbasside", "Umayyad": "omeyyade", "Fatimid": "fatimide", "Ayyubid": "ayyoubide", "Mamluk": "mamelouk",
             "Golden": "d'or", "Great": "grand", "Western": "occidental", "Eastern": "oriental", "Northern": "du Nord",
             "Southern": "du Sud", "Later": "postérieur", "Early": "ancien"}
FORMES = (("Empire", "Empire"), ("Kingdom", "Royaume"), ("Khanate", "Khanat"), ("Sultanate", "Sultanat"),
          ("Caliphate", "Califat"), ("Republic", "République"), ("Duchy", "Duché"), ("Principality", "Principauté"),
          ("Confederation", "Confédération"), ("Emirate", "Émirat"), ("dynasty", "Dynastie"), ("Dynasty", "Dynastie"),
          ("Horde", "Horde"), ("Tsardom", "Tsarat"), ("City-States", "Cités-États"), ("Kingdoms", "Royaumes"))
# lieux qui s'écrivent autrement en français (« Kingdom of Georgia » → « Royaume de Géorgie »)
LIEUX = {"Spain": "Espagne", "Italy": "Italie", "Ireland": "Irlande", "Wales": "Galles", "Romania": "Roumanie", "Greece": "Grèce",
         "Morocco": "Maroc", "Saxony": "Saxe", "Bavaria": "Bavière", "Prussia": "Prusse", "Leon": "León", "Asturias": "Asturies", "Georgia": "Géorgie", "England": "Angleterre", "Scotland": "Écosse", "Hungary": "Hongrie", "Poland": "Pologne",
         "Bohemia": "Bohême", "Castile": "Castille", "Aragon": "Aragon", "Sicily": "Sicile", "Naples": "Naples",
         "Jerusalem": "Jérusalem", "Armenia": "Arménie", "Cilician Armenia": "Arménie cilicienne", "Delhi": "Delhi",
         "Korea": "Corée", "Vietnam": "Viêt Nam", "Burgundy": "Bourgogne", "Bulgaria": "Bulgarie", "Serbia": "Serbie",
         "Lithuania": "Lituanie", "Sweden": "Suède", "Norway": "Norvège", "Denmark": "Danemark", "Portugal": "Portugal",
         "Granada": "Grenade", "Navarre": "Navarre", "France": "France", "Germany": "Allemagne", "Egypt": "Égypte",
         "Persia": "Perse", "Ethiopia": "Éthiopie", "Mali": "Mali", "Ghana": "Ghana", "Kiev": "Kiev", "Novgorod": "Novgorod",
         "Vladimir": "Vladimir", "Moscow": "Moscou", "Galicia": "Galicie", "Croatia": "Croatie", "Venice": "Venise",
         "Genoa": "Gênes", "Florence": "Florence", "Rum": "Roum", "Trebizond": "Trébizonde", "Nicaea": "Nicée"}
_CACHE = {}
# (26/12, Magellan : « Seville », « Cape of Good Hope », « Cape Virgenes » sur la carte) villes et caps que l'IA écrit en anglais
VILLES = {"seville": "Séville", "cape of good hope": "Cap de Bonne-Espérance", "cape horn": "Cap Horn", "strait of magellan": "Détroit de Magellan",
          "london": "Londres", "venice": "Venise", "genoa": "Gênes", "milan": "Milan", "naples": "Naples", "turin": "Turin", "lisbon": "Lisbonne",
          "vienna": "Vienne", "warsaw": "Varsovie", "moscow": "Moscou", "athens": "Athènes", "thebes": "Thèbes", "corinth": "Corinthe",
          "alexandria": "Alexandrie", "cairo": "Le Caire", "jerusalem": "Jérusalem", "damascus": "Damas", "aleppo": "Alep", "antioch": "Antioche",
          "baghdad": "Bagdad", "mecca": "La Mecque", "medina": "Médine", "beijing": "Pékin", "peking": "Pékin", "samarkand": "Samarcande",
          "bukhara": "Boukhara", "syracuse": "Syracuse", "pompeii": "Pompéi", "granada": "Grenade", "cordoba": "Cordoue", "barcelona": "Barcelone",
          "havana": "La Havane", "mexico city": "Mexico", "copenhagen": "Copenhague", "brussels": "Bruxelles", "antwerp": "Anvers",
          "cologne": "Cologne", "geneva": "Genève", "trebizond": "Trébizonde", "tangier": "Tanger", "algiers": "Alger", "tunis": "Tunis"}


def ville(nom, textes=()):
    """Nom français d'un lieu de la carte : dictionnaire, « Cape X » → « Cap X », « San X » → le « Saint-X » DIT dans le récit."""
    n = str(nom or "").strip()
    if n.lower() in VILLES:
        return VILLES[n.lower()]
    m = re.match(r"^Cape (?:of )?(.+)$", n)
    if m:
        return "Cap " + m.group(1)
    m = re.match(r"^(?:San|Santa|Santo|St\.?|Saint)[ -]([A-ZÀ-Ý][\w-]{3,})$", n)
    if m:
        for t in textes:
            for dit in re.findall(r"\bSainte?-[A-ZÀ-Ý][\w-]+", str(t or "")):
                if dit.split("-", 1)[1][:4].lower() == m.group(1)[:4].lower():
                    return dit
    return n


def par_regles(nom):
    """« X Empire » → « Empire X » (adjectif en français), « Kingdom of X » → « Royaume de X »… ; None si rien ne s'applique."""
    n = str(nom or "").strip()
    if n in MANUEL:
        return MANUEL[n]
    m = re.match(r"^(Kingdom|Empire|Khanate|Sultanate|Caliphate|Republic|Duchy|Principality|Emirate|Tsardom) of (?:the )?(.+)$", n)
    if m:
        forme = dict(FORMES)[m.group(1)]
        lieu = LIEUX.get(m.group(2), m.group(2))
        de = "d'" if lieu[:1].lower() in "aeiouyéh" else "de "
        return f"{forme} {de}{lieu}"
    for en, fr in FORMES:
        if n.endswith(" " + en):
            base = n[: -len(en) - 1].strip()
            mots = base.split()
            adj = " ".join(ADJECTIFS.get(w, w) for w in mots)
            if fr == "Dynastie":
                return f"Dynastie {base}"
            return f"{fr} {adj}"
    return None


def anglais(texte):
    """Vrai si le nom affiché garde un mot anglais (« MONGOL EMPIRE », « KINGDOM OF X »)."""
    t = str(texte or "").strip()
    return bool(re.search(r"\b(of|the|and|kingdom|khanate|sultanate|caliphate|dynasty|tribes|city-states)\b", t, re.I) or
                re.search(r"\b\w+ empire$", t, re.I))


def _wikidata(titres_en, lire=None):
    """{titre wikipédia anglais: nom français} par les liens de Wikidata (50 au plus)."""
    titres = [t for t in dict.fromkeys(str(x).replace("_", " ").strip() for x in titres_en) if t][:50]
    if not titres:
        return {}
    q = urllib.parse.urlencode(dict(action="wbgetentities", sites="enwiki", titles="|".join(titres), props="labels|sitelinks",
                                    languages="fr", sitefilter="frwiki|enwiki", format="json"))   # (12/12) « normalize » : 1 seul titre permis
    url = f"https://www.wikidata.org/w/api.php?{q}"
    if lire:
        d = lire(url)
    else:
        req = urllib.request.Request(url, headers={"User-Agent": "BuzzInsoliteRobot/1.0 (robot de videos educatives)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode("utf-8"))
    out = {}
    for e in (d.get("entities") or {}).values():
        if not isinstance(e, dict):
            continue
        en = ((e.get("sitelinks") or {}).get("enwiki") or {}).get("title")
        fr = ((e.get("sitelinks") or {}).get("frwiki") or {}).get("title") or ((e.get("labels") or {}).get("fr") or {}).get("value")
        if en and fr:
            out[en] = re.sub(r"\s*\(.*\)$", "", fr)            # « Empire mongol (1206-1368) » → « Empire mongol »
    return out


# (15/12, Rome : « Kingdom of Numidia » → « Jugurtha » (la page Wikipédia du territoire menait à son roi), « Greek
# City-States » → « Polis ») : un nom qui dit la NATURE du territoire (royaume, empire, cités…) doit la garder en français
NATURES = ((r"\bkingdoms?\b", r"royaume"), (r"\bempire\b", r"empire"), (r"\bcity-states?\b|\bcities\b", r"cit[ée]"),
           (r"\brepublic\b", r"r[ée]publique"), (r"\bcaliphate\b", r"califat"), (r"\bsultanate\b", r"sultanat"),
           (r"\bkhanate\b", r"khanat"), (r"\bdynasty\b", r"dynastie|empire"), (r"\bduchy\b", r"duch[ée]"),
           (r"\bprincipality\b", r"principaut[ée]"), (r"\bconfederation\b|\bleague\b", r"conf[ée]d[ée]ration|ligue"),
           (r"\btribes?\b", r"tribu|peuple|s$"))


def meme_nature(nom, fr):
    """Vrai si la traduction garde la nature du territoire dite dans le nom anglais (ou si le nom n'en dit aucune)."""
    for en, fr_motif in NATURES:
        if re.search(en, str(nom), re.I):
            return bool(re.search(fr_motif, str(fr), re.I))
    return True


def traduire(noms, wikis=None, journal=print, lire=None, avec_ia=True):
    """{nom anglais: nom français} pour une liste de noms de territoires. `wikis` : {nom: titre wikipédia anglais}."""
    out = {n: _CACHE[n] for n in noms if n in _CACHE}
    reste = [n for n in noms if n not in out]
    man = {k.lower(): v for k, v in MANUEL.items()}           # « MONGOL EMPIRE » comme « Mongol Empire »
    for n in list(reste):
        if str(n).lower() in man:
            out[n] = man[str(n).lower()]; reste.remove(n)
    wikis = wikis or {}
    if reste and (lire or os.environ.get("GITHUB_ACTIONS") or os.environ.get("WIKIDATA") == "1"):
        try:
            wd = _wikidata([wikis.get(n) or n for n in reste], lire)
            for n in list(reste):
                fr = wd.get((wikis.get(n) or n).replace("_", " "))
                if fr and not anglais(fr) and meme_nature(n, fr):
                    out[n] = fr; reste.remove(n)
        except Exception as e:
            journal(f"  🌐 Wikidata injoignable pour les noms ({str(e)[:60]})")
    for n in list(reste):
        r = par_regles(n)
        if r and not anglais(r):
            out[n] = r; reste.remove(n)
    if reste and avec_ia:
        try:
            from . import ia
            d, qui = ia.demander_json("Traduis ces noms de territoires historiques en leur nom FRANÇAIS usuel (celui des livres "
                                      "d'histoire et de Wikipédia en français). Réponds en JSON {\"noms\": {\"nom anglais\": \"nom français\"}}.",
                                      "\n".join(reste), temperature=0.1, max_tokens=1500, journal=lambda *a: None, grand=True)
            for n, fr in ((d or {}).get("noms") or {}).items():
                if n in reste and isinstance(fr, str) and fr.strip() and not anglais(fr) and meme_nature(n, fr):
                    out[n] = fr.strip()[:40]; reste.remove(n)
        except Exception:
            pass
    for n in reste:                                           # rien trouvé : le nom tel quel (signalé par la règle)
        out[n] = n
    _CACHE.update(out)
    return out
