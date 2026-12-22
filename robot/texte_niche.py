"""Retouches SÛRES du texte des niches (17/12, analyse des 5 vidéos du 16-17/12 : Rome, Lune, Yellowstone, Chute de Rome,
Alexandre). Sans IA, sans rien inventer, appliquées à l'étape « texte » (principal.texte_niche) :

- tutoiement partout (« Pensez-vous… ? » dans la question de Yellowstone, « Imaginez une Terre… » sur la couverture de la
  Lune, « Imaginez le supervolcan… » dans la description : jamais réparés en mode rapide → « à vérifier ») ;
- attributions vagues retirées (« selon les scientifiques », « d'après les modèles de Newton », « selon les experts ») :
  elles ne prouvent rien et font croire à une source ;
- « En 4 septembre 476 » → « Le 4 septembre 476 » (une date complète prend « le ») ;
- description sans fabrication (« Le tout en motion-design, en 70-85 secondes », « cette vidéo explore… ») ;
- avis « debut_monotone » : plus de la moitié des phrases commencent par « En <année>, » (Chute de Rome : 13 sur 15) →
  remarque pour la réécriture, jamais bloquante.
"""
import re

# verbe au vouvoiement → tutoiement (irréguliers d'abord)
IRREGULIERS = {
    "pouvez": "peux", "voulez": "veux", "croyez": "crois", "savez": "sais", "avez": "as", "êtes": "es", "faites": "fais",
    "dites": "dis", "connaissez": "connais", "voyez": "vois", "devez": "dois", "prenez": "prends", "allez": "vas",
    "venez": "viens", "lisez": "lis", "écrivez": "écris", "choisissez": "choisis", "réfléchissez": "réfléchis",
    "saviez": "savais", "croyiez": "croyais", "pensiez": "pensais", "auriez": "aurais", "seriez": "serais",
    "feriez": "ferais", "pourriez": "pourrais", "voudriez": "voudrais", "devriez": "devrais", "aimeriez": "aimerais",
    "préféreriez": "préférerais", "survivriez": "survivrais", "iriez": "irais",
}
IMPERATIFS = {"imaginez": "imagine", "découvrez": "découvre", "regardez": "regarde", "dites": "dis", "pensez": "pense",
              "écoutez": "écoute", "attendez": "attends", "suivez": "suis", "abonnez": "abonne", "laissez": "laisse",
              "partagez": "partage", "voyez": "vois", "notez": "note", "retenez": "retiens", "sachez": "sache",
              "observez": "observe", "comparez": "compare", "devinez": "devine", "choisissez": "choisis"}


def _casse(modele, mot):
    return mot[:1].upper() + mot[1:] if modele[:1].isupper() else mot


def _verbe_tu(v):
    lv = v.lower()
    if lv in IRREGULIERS:
        return _casse(v, IRREGULIERS[lv])
    if lv.endswith("riez"):                           # conditionnel : pourriez → pourrais
        return _casse(v, lv[:-4] + "rais")
    if lv.endswith("iez"):                            # imparfait : pensiez → pensais
        return _casse(v, lv[:-3] + "ais")
    if lv.endswith("ez"):                             # présent du 1er groupe : pensez → penses
        return _casse(v, lv[:-2] + "es")
    return v


def _ton(nom):
    """« ton » devant une voyelle ou un nom masculin, « ta » devant un nom féminin (genre de Lexique)."""
    if nom[:1].lower() in "aeéèêiîouyh":
        return "on"
    try:
        from .phonetique import genre
        return "a" if genre(nom.lower()) == "f" else "on"
    except Exception:
        return "on"


def tutoyer(t):
    """« Pensez-vous que… » → « Penses-tu que… » ; « Imaginez » → « Imagine » ; « vous » → « tu / te / toi » ;
    « votre » → « ton », « vos » → « tes ». Les CITATIONS entre guillemets ne sont jamais touchées."""
    if not t:
        return t
    morceaux = re.split(r"(«[^»]*»|“[^”]*”|\"[^\"]*\")", t)
    out = []
    for m in morceaux:
        if m[:1] in "«“\"":
            out.append(m); continue
        m = re.sub(r"\b([A-Za-zÀ-ÿ]+(?:ez|iez|riez|es))-vous\b", lambda x: _verbe_tu(x.group(1)) + "-tu", m)
        m = re.sub(r"\b(" + "|".join(IMPERATIFS) + r")\b(?!-)", lambda x: _casse(x.group(1), IMPERATIFS[x.group(1).lower()]),
                   m, flags=re.I)
        # « vous » sujet suivi d'un verbe en -ez : « vous pensez » → « tu penses »
        m = re.sub(r"\b([Vv])ous ([A-Za-zÀ-ÿ]+(?:ez|iez))\b", lambda x: ("T" if x.group(1) == "V" else "t") + "u "
                   + _verbe_tu(x.group(2)), m)
        m = re.sub(r"\b([Vv])ous (?=[A-Za-zÀ-ÿ])", lambda x: ("T" if x.group(1) == "V" else "t") + "e ", m)   # vous voit → te voit
        m = re.sub(r"\b([Vv])ous\b", lambda x: ("T" if x.group(1) == "V" else "t") + "oi", m)
        m = re.sub(r"\b([Vv])otre (\w+)", lambda x: ("T" if x.group(1) == "V" else "t") + _ton(x.group(2)) + " " + x.group(2), m)
        m = re.sub(r"\b([Vv])otre\b", lambda x: ("T" if x.group(1) == "V" else "t") + "on", m)
        m = re.sub(r"\b([Vv])os\b", lambda x: ("T" if x.group(1) == "V" else "t") + "es", m)
        out.append(m)
    return re.sub(r"\bte ([aeéèêiouyh])", r"t'\1", "".join(out))


# « , selon les scientifiques », « d'après les modèles de Newton », « selon les expériences de l'ESRF »
ATTRIBUTION_VAGUE = re.compile(
    r",?\s*(?:selon|d['’]apr[eè]s)\s+(?:les|des|certains|de nombreux|plusieurs)\s+(?:scientifiques|chercheurs|experts|"
    r"sp[ée]cialistes|mod[eè]les(?:\s+(?:climatiques|scientifiques|de\s+[A-ZÀ-Ý][\w'’-]+))?|exp[ée]riences(?:\s+de\s+"
    r"(?:l['’])?[A-ZÀ-Ý][\w'’-]+)?|[ée]tudes|calculs|simulations)\b(?=\s*[,.;!?]|$)", re.I)


def sans_attribution_vague(t):
    if not t:
        return t
    u = ATTRIBUTION_VAGUE.sub("", t)
    u = re.sub(r"\s+([,.])", r"\1", u)
    u = re.sub(r",\s*([.;!?])", r"\1", u).strip()
    if u and not re.search(r"[.!?…]$", u) and re.search(r"[.!?…]$", t or ""):
        u += "."
    return u[:1].upper() + u[1:] if u else u


MOIS = r"(?:janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[ée]cembre)"


def date_avec_le(t):
    """« En 4 septembre 476 » → « Le 4 septembre 476 » ; « en 1er mai 1886 » → « le 1er mai 1886 »."""
    return re.sub(r"\b([Ee])n (\d{1,2}(?:er)? " + MOIS + r")", lambda m: ("L" if m.group(1) == "E" else "l") + "e " + m.group(2),
                  t or "")


FABRICATION = re.compile(r"\b(?:motion[- ]design|en \d+\s*(?:-|à)\s*\d+\s*secondes|\d+\s*secondes|cette vid[ée]o|"
                         r"storyboard|voix off|montage|sc[ée]nario hypoth[ée]tique qui)\b", re.I)


def description_propre(d):
    """Retire de la description les phrases qui parlent de la fabrication de la vidéo."""
    if not d:
        return d
    phrases = re.split(r"(?<=[.!?])\s+", d.strip())
    garde = [p for p in phrases if not FABRICATION.search(p)]
    return " ".join(garde).strip() or phrases[0]


def debut_monotone(phrases):
    """Nombre de phrases qui commencent par « En <année> » ; avis si plus de la moitié (hors accroche et question)."""
    corps = phrases[1:-1] if len(phrases) > 3 else phrases
    n = sum(1 for p in corps if re.match(r"\s*(?:en|vers|dès)\s+(?:l['’]an\s+)?-?\d", p or "", re.I))
    return n if corps and n > len(corps) / 2 else 0


def bien_bornee(e):
    """(19/12, Yellowstone : « aucune éruption de ce type n'est prévue pour l'instant ») majuscule au début, point à la fin."""
    e = str(e or "").strip()
    if not e:
        return e
    m = re.match(r"([«\"'(\s]*)([a-zà-ÿ])", e)
    if m:
        e = m.group(1) + m.group(2).upper() + e[m.end():]
    if not re.search(r"[.!?…»\")]$", e):
        e += "."
    return e


LIGATURES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"}


def sans_ligature_cassee(t):
    """(22/12, Rome : « la dynastie fl avienne ») une lettre double de livre (« ﬂ ») copiée d'une source coupe le mot en deux."""
    t = re.sub(r"([ﬀ-ﬆ]) ?(?=[a-zà-ÿ]{3,})", lambda m: LIGATURES[m.group(1)], str(t or ""))
    t = re.sub("[ﬀ-ﬆ]", lambda m: LIGATURES[m.group(0)], t)
    return re.sub(r"(?<![\w'’])(fl|ffl|ffi) (?=[a-zà-ÿ]{3,})", r"\1", t)


def nettoyer(script, journal=print):
    """Applique toutes les retouches sûres ; renvoie le nombre de corrections."""
    n = 0
    for i, p in enumerate(script.get("phrases") or []):
        e = p.get("ecrit") or ""
        if sans_ligature_cassee(e) != e:
            p["ecrit"] = sans_ligature_cassee(e)
            p.pop("voix", None)
            journal(f"  ✏️ écran {i + 1} : mot coupé recollé")
            n += 1
    for i, p in enumerate(script.get("phrases") or []):
        e = p.get("ecrit") or ""
        u = bien_bornee(date_avec_le(sans_attribution_vague(tutoyer(e)))) if i < len(script.get("phrases") or []) - 1 \
            else date_avec_le(sans_attribution_vague(tutoyer(e)))
        if u and u != e:
            journal(f"  ✏️ écran {i + 1} : « {e[:60]} » → « {u[:60]} »")
            p["ecrit"] = u
            p.pop("voix", None)
            n += 1
    for k in ("question", "accroche", "titre"):
        v = script.get(k)
        if isinstance(v, str) and v:
            u = tutoyer(v)
            if u != v:
                journal(f"  ✏️ {k} : « {v[:60]} » → « {u[:60]} »")
                script[k] = u; n += 1
    d = script.get("description")
    if isinstance(d, str) and d:
        u = description_propre(tutoyer(d))
        if u != d:
            journal("  ✏️ description retouchée (tutoiement, rien sur la fabrication)")
            script["description"] = u; n += 1
    m = debut_monotone([p.get("ecrit") or "" for p in script.get("phrases") or []])
    if m:
        script.setdefault("_avis_texte", []).append(f"{m} phrases commencent par « En <année> » : récit monotone")
    return n
