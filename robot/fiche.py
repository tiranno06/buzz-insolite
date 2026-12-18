"""Fiche des faits des vidéos des niches (18/12, P9 du prompt du studio documentaire).

Une ligne par phrase : l'année dite, les personnes nommées, les chiffres écrits, et pour chacun s'il se retrouve dans les
sources (pages Wikipédia, dossier, squelette Wikidata). Rangée dans `script["_fiche"]` (fiche de la vidéo → site), elle sert :
- à la réécriture du récit : un chiffre ou une année introuvable dans les sources est signalé (`chronologie.problemes`,
  code « fait_non_source », jamais bloquant pour la publication : une source peut écrire « cinq ans plus tard ») ;
- à l'auteur : `resume` donne la part des faits retrouvés.
Rien n'est retiré ni réécrit ici : la fiche ne fait que regarder.
"""
import re
import unicodedata

ANNEE = re.compile(r"\b(\d{3,4})\b(?!\s*(?:km|m\b|%|°|kg|millions?|milliards?|000))")
NOMBRE = re.compile(r"\b(\d[\d\s  ]*(?:[,.]\d+)?)\s*(millions?|milliards?|km²|km|%|hommes|soldats|morts|cavaliers|navires)?",
                    re.I)


def plat(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def squelette(mot):
    """Écriture réduite pour retrouver un nom écrit autrement (Bagdad / Baghdad, Temüjin / Temujin, Mongols / Mongol)."""
    m = re.sub(r"[^a-z]", "", plat(mot)).replace("h", "")
    m = re.sub(r"(.)\1+", r"\1", m)
    return m[:-1] if m.endswith("s") else m


def _texte_sources(script, articles):
    morceaux = []
    for a in articles or []:
        morceaux.append(a.get("texte") or a.get("contenu") or "" if isinstance(a, dict) else str(a))
        if isinstance(a, dict):
            morceaux.append(a.get("titre") or "")
    dossier = script.get("dossier") or script.get("_dossier")
    if dossier:
        morceaux.append(str(dossier))
    for e in script.get("_squelette") or []:
        if isinstance(e, dict):
            morceaux.append(f"{e.get('annee', '')} {e.get('nom', '')}")
    brut = " ".join(morceaux)
    return brut, plat(brut)


def _chiffres(texte):
    out = []
    for m in NOMBRE.finditer(str(texte or "")):
        brut = re.sub(r"[\s  ]", "", m.group(1)).replace(",", ".")
        try:
            v = float(brut)
        except ValueError:
            continue
        if v < 2:
            continue
        out.append((brut, m.group(2) or ""))
    return out


def _trouve_nombre(brut, sources_plat):
    entier = brut.split(".")[0]
    variantes = {brut, brut.replace(".", ","), entier}
    if len(entier) > 3:                                 # 6000 → « 6 000 », « 6,000 », « 6.000 »
        groupes = re.sub(r"(\d)(?=(\d{3})+$)", r"\1 ", entier)
        variantes |= {groupes, groupes.replace(" ", ","), groupes.replace(" ", "."), groupes.replace(" ", " ")}
    return any(re.search(r"(?<![\d])" + re.escape(v) + r"(?![\d])", sources_plat) for v in variantes if v)


def ligne(phrase, sources_plat, sources_sq=None):
    from . import chronologie as CH
    e = str(phrase.get("ecrit") or phrase.get("texte") or "")
    annees = [int(a) for a in ANNEE.findall(e) if 100 <= int(a) <= 2100]
    chiffres = [c for c in _chiffres(e) if not (c[0].isdigit() and int(c[0]) in annees)]
    premier = plat(e.split()[0]) if e.split() else ""
    personnes = sorted(n for n in CH.personnes(e) if " " in n or n != premier.strip(",.;:"))
    absents = []
    for a in annees:
        if not _trouve_nombre(str(a), sources_plat):
            absents.append(str(a))
    for brut, unite in chiffres:
        if not _trouve_nombre(brut, sources_plat):
            absents.append(f"{brut} {unite}".strip())
    noms_absents = []
    if sources_sq is not None:
        for nom in personnes:
            mots = [squelette(m) for m in nom.split() if len(m) >= 4]
            if mots and not any(m and m in sources_sq for m in mots):
                noms_absents.append(nom)
    return dict(annees=annees, chiffres=[f"{b} {u}".strip() for b, u in chiffres], personnes=personnes,
                non_sources=absents, noms_non_sources=noms_absents)


def construire(script, articles=()):
    """Liste des lignes (une par phrase). [] sans sources (rien à comparer)."""
    brut, sp = _texte_sources(script, articles)
    if len(sp) < 200:
        return []
    sq = " ".join(squelette(m) for m in re.findall(r"[A-Za-zÀ-ÿ'’-]{4,}", brut))
    out = []
    for i, p in enumerate(script.get("phrases") or []):
        lg = ligne(p, sp, sq)
        lg["phrase"] = i
        out.append(lg)
    return out


def ranger(script, articles=(), journal=print):
    fiche = construire(script, articles)
    script["_fiche"] = fiche
    r = resume(fiche)
    if r["faits"]:
        journal(f"  🗂️ fiche des faits : {r['retrouves']}/{r['faits']} retrouvés dans les sources"
                + (f" (introuvables : {', '.join(r['absents'][:5])})" if r["absents"] else ""))
    return fiche


def resume(fiche):
    faits = sum(len(l["annees"]) + len(l["chiffres"]) + len(l["personnes"]) for l in fiche)
    absents = [x for l in fiche for x in l["non_sources"] + l["noms_non_sources"]]
    return dict(faits=faits, retrouves=faits - len(absents), absents=absents)
