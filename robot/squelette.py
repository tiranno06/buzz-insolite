"""Squelette des ÉVÉNEMENTS MARQUANTS d'un sujet d'histoire (15/12, proposition E acceptée par l'auteur).

Vidéo de Rome du 15/12 : le texte sautait de 367 à 44 av. J.-C. sans un mot des guerres contre Carthage. Avant d'écrire, le
robot dresse la liste datée des grands événements du sujet, d'après trois sources vérifiables :
1. Wikidata (CC0) : « événements marquants » (P793) des pages du sujet, avec leur date (seulement sur GitHub, `wikidata.actif`) ;
2. les batailles datées de Wikidata (robot/donnees/batailles.json) que les sources NOMMENT, dans la période du sujet ;
3. les phrases DATÉES des pages Wikipédia elles-mêmes (une par époque, celles qui racontent une guerre, une fondation, une
   conquête, une mort, un sacre… d'abord).
La liste est donnée à l'IA qui écrit (`texte_pour_ia`) : « à raconter, ou au moins à relier par une transition ». Puis
`trous` repère, dans le texte écrit, un saut dans le temps qui passe par-dessus des événements marquants sans rien en dire :
remarque pour la réécriture du récit (chronologie.problemes, code « trou_chronologique ») et simple AVIS dans la fiche ; jamais
bloquant (un texte de 60 s ne peut pas tout dire)."""
import json
import os
import re
import urllib.parse
import urllib.request

ICI = os.path.dirname(os.path.abspath(__file__))
MAXI = 15
FORTS = re.compile(r"guerre|bataille|conqu|fond|meurt|mort|assassin|sacr|couronn|empereur|roi |reine|traité|chute|détru|"
                   r"envah|révolte|invasion|prise de|siège|victoire|défaite|proclam|dynastie|république|empire|royaume", re.I)
CACHE = {}


def _phrases(texte):
    texte = re.sub(r"\n=+ ?[^=\n]+ ?=+\n", "\n", str(texte or ""))
    # jamais coupé après « av. », « apr. », « r. » (règne), « env. », « c. » : « En 509 av. J.-C. » reste entier
    morceaux = re.split(r"(?<!\bav\.)(?<!\bapr\.)(?<!\benv\.)(?<!\br\.)(?<!\bc\.)(?<!\bJ\.)(?<=[.!?])\s+(?=[A-ZÀ-Ý«])|\n+", texte)
    return [p.strip() for p in morceaux if 30 <= len(p.strip()) <= 400 and re.match(r"[A-ZÀ-Ý«]", p.strip())]


def _annees(p):
    """Années d'une phrase française ou anglaise (« 100 BC » = -100 ; « AD 212 » = 212)."""
    from .histoire import annees_dites
    p = re.sub(r"\b(\d{1,4})\s*(?:BCE?|B\.C\.)", r"\1 av. J.-C.", p)
    p = re.sub(r"\b(?:AD|A\.D\.)\s*(\d{1,4})", r"\1", p)
    return annees_dites(p)


def depuis_sources(articles, debut=None, fin=None):
    """[(année, résumé court, source)] tirés des phrases datées des sources (une par tranche de temps, les plus fortes)."""
    trouves = []
    for a in articles or []:
        for p in _phrases(a.get("texte") or a.get("resume")):
            ans = _annees(p)
            if not ans:
                continue
            an = ans[0]
            if (debut is not None and an < debut - 50) or (fin is not None and an > fin + 50):
                continue
            if not re.search(r"(?<=\s)[A-ZÀ-Ý][\w'’-]{2,}", p):
                continue
            fr = (a.get("media") or "Wikipédia") == "Wikipédia"
            trouves.append((an, p, a.get("media") or "Wikipédia", (bool(FORTS.search(p)), fr)))
    if not trouves:
        return []
    trouves.sort(key=lambda x: x[0])
    a0, a1 = trouves[0][0], trouves[-1][0]
    pas = max(1, (a1 - a0) / MAXI)
    tranches = {}
    for an, p, m, fort in trouves:
        k = int((an - a0) // pas)
        if k not in tranches or fort > tranches[k][3]:
            tranches[k] = (an, p, m, fort)
    return [dict(annee=an, nom=_court(p), source=m) for an, p, m, _ in sorted(tranches.values())]


def _court(p, n=110):
    p = re.sub(r"\s+", " ", p).strip()
    return p if len(p) <= n else p[:n].rsplit(" ", 1)[0] + "…"


def batailles(articles, debut=None, fin=None):
    """Batailles datées (Wikidata) dont le nom français est écrit dans les sources, dans la période du sujet."""
    try:
        with open(os.path.join(ICI, "donnees", "batailles.json"), encoding="utf-8") as f:
            liste = json.load(f).get("batailles") or []
    except Exception:
        return []
    bas = " ".join(str(a.get("texte") or "") for a in articles or []).lower()
    out = []
    for nom, _en, an, _lat, _lon in liste:
        if not isinstance(an, int) or (debut is not None and an < debut - 20) or (fin is not None and an > fin + 20):
            continue
        n = str(nom).lower()
        if len(n) >= 12 and n in bas:
            out.append(dict(annee=an, nom=str(nom)[0].upper() + str(nom)[1:], source="Wikidata"))
    return out


def depuis_wikidata(titres, lire=None):
    """Événements marquants (P793) des pages du sujet, avec leur date (P585 / P580). [] si Wikidata est hors d'atteinte."""
    from . import wikidata as W
    if not titres or (lire is None and not W.actif()):
        return []
    try:
        ents = W._lire(list(titres)[:10], lire)
        ids = []
        for e in ents.values():
            for c in ((e or {}).get("claims") or {}).get("P793") or []:
                v = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value") or {}
                if v.get("id"):
                    ids.append(v["id"])
        if not ids:
            return []
        q = urllib.parse.urlencode(dict(action="wbgetentities", ids="|".join(dict.fromkeys(ids[:40])), props="claims|labels",
                                        languages="fr|en", format="json"))
        if lire:
            d = lire(f"{W.API}?{q}")
        else:
            req = urllib.request.Request(f"{W.API}?{q}", headers={"User-Agent": W.UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.loads(r.read().decode("utf-8"))
        out = []
        for e in (d.get("entities") or {}).values():
            lab = ((e.get("labels") or {}).get("fr") or (e.get("labels") or {}).get("en") or {}).get("value")
            an = None
            for pr in ("P585", "P580", "P571"):
                an = next((x[0] for x in (W._annee(s) for s in (e.get("claims") or {}).get(pr) or []) if x), None)
                if an is not None:
                    break
            if lab and an is not None:
                out.append(dict(annee=an, nom=lab, source="Wikidata"))
        return out
    except Exception as e:
        print(f"  🦴 squelette : Wikidata illisible ({str(e)[:80]})")
        return []


def squelette(sujet, articles, lire=None):
    """Liste datée (15 au plus) des événements marquants du sujet, triée par année, sans doublon d'année proche."""
    cle = (str((sujet or {}).get("titre")), len(articles or []), sum(len(str(a.get("texte") or "")) for a in articles or []))
    if cle in CACHE and lire is None:
        return CACHE[cle]
    debut, fin = (sujet or {}).get("debut"), (sujet or {}).get("fin")
    tous = (depuis_wikidata((sujet or {}).get("wiki_fr") or [], lire) + batailles(articles, debut, fin) +
            depuis_sources(articles, debut, fin))
    tous.sort(key=lambda x: (x["annee"], x["source"] != "Wikidata"))
    out = []
    for x in tous:                                         # deux dates à 2 ans près = le même événement (Wikidata gardé)
        k = next((k for k, y in enumerate(out) if abs(x["annee"] - y["annee"]) <= 2), None)
        if k is None:
            out.append(x)
        elif x["source"] == "Wikidata" and out[k]["source"] != "Wikidata":
            out[k] = x
    if len(out) > MAXI:                                    # garder les plus répartis dans le temps (Wikidata d'abord)
        pas = len(out) / MAXI
        out = [out[int(k * pas)] for k in range(MAXI)]
    CACHE[cle] = out
    return out


def ecrire_annee(a):
    return f"{-a} av. J.-C." if a < 0 else str(a)


def texte_pour_ia(sq):
    if not sq:
        return ""
    lignes = "\n".join(f"- {ecrire_annee(x['annee'])} : {x['nom']}" for x in sq)
    return ("ÉVÉNEMENTS MARQUANTS DU SUJET (Wikidata et Wikipédia) : raconte les plus importants ; ceux que tu ne racontes pas, "
            "relie-les au moins par une transition (« pendant deux siècles de guerres contre Carthage… ») : jamais un grand saut "
            "dans le temps sans rien dire de ce qui s'est passé entre les deux.\n" + lignes)


def trous(script, sq):
    """[(phrase, année d'avant, année d'après, [événements sautés])] : un saut dans le temps plus grand que 40 ans et 12 % de la
    période racontée, qui passe par-dessus au moins un événement marquant dont le texte ne dit rien."""
    from .recit import annee_de
    ph = script.get("phrases") or []
    datees = [(i, annee_de(p)) for i, p in enumerate(ph[1:-1], start=1)]
    datees = [(i, a) for i, a in datees if a is not None]
    if len(datees) < 2 or not sq:
        return []
    duree = max(a for _, a in datees) - min(a for _, a in datees)
    seuil = max(40, 0.12 * duree)
    texte = " ".join(str(p.get("ecrit") or "") for p in ph).lower()
    out = []
    for (i0, a), (i1, b) in zip(datees, datees[1:]):
        if b - a <= seuil:
            continue
        sautes = [x for x in sq if a + 2 < x["annee"] < b - 2 and not _dit(x["nom"], texte)]
        if sautes:
            out.append((i1, a, b, sautes[:3]))
    return out


def _dit(nom, texte):
    """L'événement est-il déjà évoqué ? (un de ses noms propres de 5 lettres ou plus est dans le texte)"""
    noms = [m.lower() for m in re.findall(r"[A-ZÀ-Ý][\w'’-]{4,}", str(nom)) if m.lower() not in COMMUNS]
    return any(n in texte for n in noms)


# mots qui commencent souvent le nom d'un événement sans en être le nom propre (« Guerres puniques », « Bataille d'Actium »)
COMMUNS = set("guerre guerres bataille batailles empire royaume traité traités siège prise fondation chute mort révolte "
              "dynastie république invasion conquête conquêtes campagne paix crise sacre couronnement règne after among "
              "during the many after before when while since according".split())
