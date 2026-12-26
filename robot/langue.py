"""Orthographe et grammaire des sous-titres (amélioration 6 du 25/11) : LanguageTool (service public gratuit, sans clé).

Les fautes de frappe évidentes (une seule correction proposée, mot sans majuscule) sont corrigées directement ; les autres
(accords, conjugaisons…) sont corrigées par l'IA, à qui on donne les remarques de LanguageTool (sa 1re suggestion n'est pas
toujours la bonne : « Les joueur » → « Le joueur »). Les noms propres ne sont jamais touchés. Service injoignable = rien
n'est changé (la vidéo se fait quand même).
"""
import json
import re
import urllib.parse
import urllib.request

from . import ia, nombres

URL = "https://api.languagetool.org/v2/check"
CATEGORIES = {"TYPOS", "GRAMMAR", "AGREEMENT", "CONFUSED_WORDS", "VERB_CONJUGATION"}

CONSIGNE = """Corrige SEULEMENT les fautes d'orthographe et de grammaire signalées dans cette phrase de sous-titre (accords,
conjugaison, mot mal écrit), sans changer le sens, le style ni les noms propres. Réponds uniquement en JSON :
{"ecrit": "phrase corrigée"}"""


def verifier_texte(texte, langue="fr"):
    data = urllib.parse.urlencode({"text": texte, "language": langue, "level": "default"}).encode()
    req = urllib.request.Request(URL, data=data, headers={"User-Agent": "buzz-insolite-robot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read()).get("matches") or []


# verbes qui, employés SANS complément (suivis d'un lieu : « sur », « dans »…), sont pronominaux : « le camion renverse sur
# le périphérique » → « le camion SE renverse » (vidéo de Gizeh r4 du 28/11 : LanguageTool ne l'a pas vu)
PRONOMINAUX = r"renvers|retourn|[ée]cras|effondr|embras|enflamm|propag|d[ée]vers|abatt|encastr"
_MOT_AVANT = r"(?:se|s'|s’|me|m'|te|t'|nous|vous|le|la|les|l'|l’|lui|leur|en|y|un|une|des|du|de|d'|d’|au|aux)"


def pronominaux(ecrit):
    """Ajoute « se » / « s' » devant ces verbes quand il manque. Renvoie la phrase (inchangée si rien à faire)."""
    def rep(m):
        avant, verbe = m.group(1), m.group(2)
        if re.fullmatch(_MOT_AVANT, avant.lower().strip()):
            return m.group(0)                                   # déjà pronominal, ou c'est un nom (« une couche sur »)
        se = "s'" if verbe[:1].lower() in "aeéèêiouy" else "se "
        return f"{avant}{se}{verbe}"
    motif = rf"(\b[\w'’-]+\s+)((?:{PRONOMINAUX})(?:e|ent)\b)(?=\s+(?:sur|dans|au|aux|à|en|contre|près|sous|devant|derrière)\b)"
    return re.sub(motif, rep, ecrit, flags=re.I)


def _sans_accents(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def _distance(a, b):
    ligne = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prec, ligne[0] = ligne[0], i
        for j, y in enumerate(b, 1):
            prec, ligne[j] = ligne[j], min(ligne[j] + 1, ligne[j - 1] + 1, prec + (x != y))
    return ligne[-1]


def meilleure_suggestion(mot, reps):
    """La suggestion la plus PROCHE du mot tapé (r11 : « arreste » → LanguageTool proposait « arrêté » en 1er, ce qui donnait
    « Le parquet arrêté le conducteur » ; la bonne est « arrête »). Lettres sans accents d'abord, puis la fin du mot (é ≠ e :
    un verbe conjugué ne devient pas un participe), puis le rang de LanguageTool. Aucune proche (2 lettres d'écart au plus) :
    None (l'IA décide avec la phrase entière)."""
    if not reps:
        return None
    base = _sans_accents(mot)
    notes = []
    for rang, r in enumerate(reps[:6]):
        d = _distance(base, _sans_accents(r))
        fin = (r[-1:].lower() != mot[-1:].lower())
        notes.append((d, fin, len(r) != len(mot) - 1 and len(r) != len(mot), rang, r))
    d, fin, _, _, r = min(notes)
    # (26/12, Terre : « gyres », mot juste, devenu « gares ») une lettre REMPLACÉE par une autre donne un autre mot : l'IA décide avec
    # la phrase entière. Seuls un accent, une lettre en trop ou oubliée, deux lettres inversées sont corrigés tout seuls
    if d and len(_sans_accents(r)) == len(base) and sorted(_sans_accents(r)) != sorted(base):
        return None
    return r if d <= 2 and not (fin and len(reps) > 1 and d > 0 and mot[-1:].lower() in "e" and r[-1:].lower() == "é") else None


def corriger(script, journal=print, articles=None):
    """Relit les sous-titres de toutes les phrases (une seule demande) et corrige. Renvoie le nombre de phrases corrigées.
    `articles` : (12/12, Mongols : « quatre ulus » devenu « quatre plus ») un mot écrit tel quel dans les sources (terme
    historique, mot étranger) n'est JAMAIS « corrigé »."""
    sources = " ".join(str(a.get("texte") or a.get("resume") or "") + " " + str(a.get("titre") or "")
                       for a in articles or []).lower()
    ph = script["phrases"]
    for p in ph:                                            # verbes pronominaux sans « se » (sans réseau, avant LanguageTool)
        avant = p.get("ecrit") or ""
        apres = pronominaux(avant)
        if apres != avant:
            p["ecrit"] = apres
            if p.get("voix") == avant:
                p["voix"] = apres
            journal(f"  orthographe : « {avant[:50]} » → « {apres[:50]} »")
    textes = [p.get("ecrit") or "" for p in ph]
    tout, debuts, pos = "", [], 0
    for t in textes:
        debuts.append(pos); tout += t + "\n"; pos += len(t) + 1
    try:
        fautes = verifier_texte(tout[:19000])
    except Exception as e:
        journal(f"  orthographe : LanguageTool injoignable ({str(e)[:60]}), texte non relu")
        return 0
    par_phrase = {}
    for f in fautes:
        if (f.get("rule", {}).get("category", {}).get("id") or "") not in CATEGORIES:
            continue
        i = max(k for k, d in enumerate(debuts) if d <= f["offset"])
        par_phrase.setdefault(i, []).append(f)
    corrigees = 0
    for i, liste in sorted(par_phrase.items()):
        p, ecrit = ph[i], textes[i]
        reste = []
        citations_ = [(m.start(), m.end()) for m in re.finditer(r"«[^»]*»|\"[^\"]*\"", ecrit)]
        for f in sorted(liste, key=lambda f: -f["offset"]):          # de la fin vers le début : les positions restent justes
            a = f["offset"] - debuts[i]; b = a + f["length"]
            mot = ecrit[a:b]
            if any(x <= a < y for x, y in citations_):
                continue                                      # CITATION entre guillemets : jamais touchée (« racli » 25/11)
            if mot.strip() and sources and re.search(rf"(?<![\wÀ-ÿ]){re.escape(mot.strip().lower())}(?![\wÀ-ÿ])", sources):
                continue                                      # mot des sources (« ulus », « kurultai ») : jamais touché
            reps = [r["value"] for r in f.get("replacements") or []]
            if f["rule"]["category"]["id"] == "TYPOS":
                if mot[:1].isupper() or not reps:
                    continue                                          # nom propre (Gueye, Mané…) : jamais touché
                meilleure = meilleure_suggestion(mot, reps)
                if meilleure:
                    ecrit = ecrit[:a] + meilleure + ecrit[b:]
                    continue
            reste.append(f"« {mot} » : {f.get('message', '')} (suggestions : {', '.join(reps[:3])})")
        if reste:
            try:
                d, _ = ia.demander_json(CONSIGNE, f"PHRASE : {ecrit}\nREMARQUES :\n" + "\n".join(reste), temperature=0.1,
                                        journal=journal)
                if str(d.get("ecrit") or "").strip():
                    ecrit = str(d["ecrit"]).strip()
            except Exception:
                pass
        if ecrit != textes[i]:
            from . import defauts                       # (06/12) D : « partisanielle » → « partisan ielle » refusé
            if not defauts.retouche_sure(textes[i], ecrit):
                journal(f"  orthographe, écran {i + 1} : correction refusée (mot inconnu ou nombre nouveau) « {ecrit[:60]} »")
                continue
            journal(f"  orthographe, écran {i + 1} : « {textes[i]} » → « {ecrit} »")
            p["ecrit"] = ecrit
            p["voix"] = nombres.dire_les_nombres(ecrit)
            corrigees += 1
    return corrigees
