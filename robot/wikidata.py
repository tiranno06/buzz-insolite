"""Dates vérifiées par Wikidata (CC0) pour les vidéos d'histoire (12/12, proposition n° 7 de l'auteur : « chaque date
vérifiée »).

Pour chaque page Wikipédia du sujet et chaque entité citée dans le texte (champs "entite" / "personne" des phrases), on lit
dans Wikidata : naissance (P569), mort (P570), fondation (P571 / P580), fin (P576 / P582), date d'un événement (P585).
Une phrase qui raconte la naissance / la mort / la fondation / la chute d'une entité NOMMÉE dans la phrase avec une autre
année (± 2 ans, ± 6 avec « vers / environ ») est une faute (`chronologie.problemes`, code « date_fausse ») ; avec une seule
année dans la phrase et une date sûre (précision à l'année), elle est corrigée sans IA (`corriger`).
Réseau seulement sur GitHub (ou WIKIDATA=1) ; hors ligne : rien n'est vérifié, rien n'est bloqué.
"""
import json
import os
import re
import unicodedata
import urllib.parse
import urllib.error
import urllib.request

API = "https://www.wikidata.org/w/api.php"
UA = "BuzzInsoliteRobot/1.0 (robot de videos educatives ; depot GitHub buzz-insolite)"
PROPRIETES = {"naissance": ("P569",), "mort": ("P570",), "fondation": ("P571", "P580"), "chute": ("P576", "P582"),
              "evenement": ("P585", "P580")}


def actif():
    v = os.environ.get("WIKIDATA")
    return v == "1" or (v != "0" and bool(os.environ.get("GITHUB_ACTIONS")))


def _plat(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if not unicodedata.combining(c))


def _annee(snak):
    """(année, précision) d'une valeur de temps Wikidata (« +1162-00-00T00:00:00Z », précision 9 = année)."""
    try:
        v = snak["mainsnak"]["datavalue"]["value"]
        t = v["time"]
        a = int(re.match(r"([+-]\d+)-", t).group(1))
        return a, int(v.get("precision") or 0)
    except Exception:
        return None


def lire_api(url):
    """(16/12, Rome du 15/12 : « Wikidata illisible (429 Too Many Requests) », squelette et dates non vérifiés) : 4 essais,
    l'attente demandée par Wikidata (Retry-After) respectée."""
    import time
    for k in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or k == 3:
                raise
            try:
                attente = int((e.headers or {}).get("Retry-After") or 0)
            except (TypeError, ValueError):
                attente = 0
            time.sleep(min(60, max(attente, (8, 20, 40)[k])))


def _lire(titres, lire=None):
    """Entités Wikidata des pages Wikipédia FR (50 au plus par appel)."""
    titres = [t for t in dict.fromkeys(str(x).strip() for x in titres) if t][:50]
    if not titres:
        return {}
    q = urllib.parse.urlencode(dict(action="wbgetentities", sites="frwiki", titles="|".join(titres), props="claims|labels|aliases",
                                    languages="fr|en", format="json"))   # (12/12) « normalize » : 1 seul titre permis
    d = lire(f"{API}?{q}") if lire else lire_api(f"{API}?{q}")
    if d.get("error"):              # (12/12, Mongols r2 : erreur muette → « 0 entité datée » sans explication)
        raise RuntimeError(f"Wikidata : {d['error'].get('info') or d['error']}")
    return d.get("entities") or {}


def faits(titres, lire=None):
    """{nom affichable: {"noms": [noms et alias], "naissance": (année, précision), …}}."""
    out = {}
    try:
        ents = _lire(titres, lire)
    except Exception as e:
        print(f"  📅 Wikidata illisible : {str(e)[:120]}")
        return out
    for e in ents.values():
        if not isinstance(e, dict) or "claims" not in e:
            continue
        lab = (e.get("labels") or {}).get("fr", {}).get("value") or (e.get("labels") or {}).get("en", {}).get("value")
        if not lab:
            continue
        noms = [lab] + [a["value"] for lg in ("fr", "en") for a in (e.get("aliases") or {}).get(lg, [])]
        f = {"noms": list(dict.fromkeys(noms))[:12]}
        for ev, props in PROPRIETES.items():
            for pr in props:
                v = next((x for x in (_annee(s) for s in e["claims"].get(pr) or []) if x), None)
                if v:
                    f[ev] = v
                    break
        if len(f) > 1:
            out[lab] = f
    return out


def _cite(nom, phrase):
    p = _plat(phrase)
    n = _plat(nom)
    if len(n) < 4:
        return False
    return bool(re.search(r"(?<![a-z])" + re.escape(n) + r"(?![a-z])", p))


def _lie(ev, nom, phrase):
    """(19/12, Rome refaite : « la République romaine naît après la chute de la royauté » jugée fausse : « chute de la
    République : Wikidata donne -27 ») l'événement doit porter sur CETTE entité : « chute / mort / fondation de X » →
    X seulement ; un verbe (« naît », « meurt », « s'effondre ») → l'entité dite juste avant lui."""
    from .chronologie import EVENEMENTS
    t = str(phrase or "")
    n = _plat(nom)
    lies = False
    for m in re.finditer(EVENEMENTS[ev], t.lower()):
        apres = t[m.end():m.end() + 45]
        de = re.match(r"\s+(?:de|du|des|d['’])\s*(?:la |l['’]|le |les )?(.{0,35})", apres, re.I)
        if de and re.match(r"(chute|mort|fondation|naissance|effondrement|d[ée]c[èe]s)", m.group(0)):
            if n and n[:6] in _plat(de.group(1)):
                lies = True
            continue
        if n and n in _plat(t[max(0, m.start() - 70):m.start()]):
            lies = True
    return lies


def dates_fausses(script, base):
    """Fautes de date : [{phrase, texte, juste, dite}]."""
    from .chronologie import evenement
    from .histoire import annees_dites
    out = []
    ph = script.get("phrases") or []
    for i, p in enumerate(ph[:-1]):
        e = str(p.get("ecrit") or "")
        dites = annees_dites(e)
        if not dites:
            continue
        evs = evenement(e)
        if "sacre" in evs:
            evs = evs - {"sacre"}
        if not evs:
            continue
        vers = bool(re.search(r"\b(vers|environ|autour de|aux alentours)\b", e.lower()))
        for nom, f in base.items():
            if not any(_cite(n, e) for n in f["noms"]):
                continue
            for ev in evs:
                if not any(_lie(ev, n, e) for n in f["noms"] if _cite(n, e)):
                    continue
                v = f.get(ev)
                if not v or v[1] < 9:                          # date connue à l'année près seulement
                    continue
                juste = v[0]
                if not any(abs(a - juste) <= (6 if vers else 2) for a in dites):
                    out.append(dict(phrase=i, juste=juste, dite=dites[0],
                                    texte=f"{ev} de {nom} : Wikidata donne {juste}, la phrase dit {dites[0]}"))
    return out


def verifier(script, sujet=None, journal=print, lire=None):
    """Lit Wikidata (pages du sujet + entités citées) et range les fautes dans script["_dates_fausses"]."""
    if lire is None and not actif():
        return []
    titres = list((sujet or {}).get("wiki_fr") or [])
    for p in script.get("phrases") or []:
        for k in ("entite", "personne"):
            if p.get(k):
                titres.append(p[k])
    base = faits(titres, lire)
    script["_wikidata"] = {k: {kk: vv for kk, vv in v.items() if kk != "noms"} for k, v in base.items()}
    fautes = dates_fausses(script, base)
    script["_dates_fausses"] = fautes
    journal(f"  📅 Wikidata : {len(base)} entité(s) datée(s), {len(fautes)} date(s) fausse(s)"
            + (" : " + " ; ".join(f["texte"] for f in fautes[:3]) if fautes else ""))
    return fautes


def corriger(script, journal=print):
    """Une phrase avec UNE seule année fausse : l'année de Wikidata la remplace (voix comprise)."""
    from . import nombres
    from .histoire import annees_dites
    n = 0
    for f in script.get("_dates_fausses") or []:
        p = (script.get("phrases") or [None] * (f["phrase"] + 1))[f["phrase"]]
        if not p or len(annees_dites(p.get("ecrit"))) != 1:
            continue
        nouveau = re.sub(rf"\b{f['dite']}\b", str(f["juste"]), str(p["ecrit"]), count=1)
        if nouveau != p["ecrit"]:
            p.update(ecrit=nouveau, voix=nombres.dire_les_nombres(nouveau)); n += 1
            journal(f"  📅 date corrigée d'après Wikidata (phrase {f['phrase']}) : {f['dite']} → {f['juste']}")
    if n:
        script["_dates_fausses"] = [f for f in script.get("_dates_fausses") or []
                                    if len(annees_dites(script["phrases"][f["phrase"]]["ecrit"])) != 1]
    return n
