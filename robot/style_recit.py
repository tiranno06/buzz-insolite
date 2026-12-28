"""Le STYLE du récit (26/12, demande de l'auteur) : des vidéos qui ne se ressemblent pas, des mots simples, une idée dite une fois.

1. FAÇONS de raconter : six débuts et enchaînements différents ; la moins utilisée récemment est donnée à l'IA qui écrit.
   Avant, la consigne imposait « Et tout commence par… » puis « Mais », « Sauf que » : Pompéi, Cannes et Magellan avaient le même moule.
2. `problemes` : ce que l'IA doit réécrire (moule déjà entendu, mots savants, phrase trop longue, même idée redite, deux nombres
   pour la même chose). Jamais bloquant : une remarque pour la réécriture, puis `alleger` finit sans IA.
3. `alleger` : une cheville répétée (« Alors », « Sauf que »…) est retirée du début de la phrase, sans IA."""
import re

from .faits import _racines, plat

# ------------------------------------------------------------------ 1. façons de raconter
FACONS = {
    "scene": "Phrase 1 : une SCÈNE précise des sources (qui, où, que fait-il ?), comme si le spectateur y était.",
    "enjeu": "Phrase 1 : l'ENJEU, ce que les personnages ont à gagner ou à perdre dans cette histoire.",
    "chiffre": "Phrase 1 : le CHIFFRE le plus parlant des sources, qui donne tout de suite l'échelle de l'histoire.",
    "personnage": "Phrase 1 : la PERSONNE au cœur de l'histoire et ce qu'elle veut ; on suit ensuite ses choix.",
    "contraste": "Phrase 1 : la situation NORMALE d'avant, calme ou puissante, que la suite va renverser.",
    "enquete": "Phrase 1 : ce qu'on croit souvent, que les sources corrigent ; la suite mène à la vérité comme une enquête.",
}
CHEVILLE = re.compile(r"^(Et tout commence|Tout commence|Mais|Alors|Sauf qu(?:e\b|['’])|Pourtant|Puis|Enfin|Résultat\s*:)[\s,]*", re.I)
MOULE = re.compile(r"^(?:et )?tout commence\b", re.I)


def _recentes(n=10):
    """Les dernières vidéos rangées sur le site (la plus récente d'abord)."""
    try:
        from .commun import lire
        file_ = (lire("file.json") or {}).get("videos") or []
    except Exception:
        return []
    videos = [v for v in file_ if isinstance(v, dict) and v.get("texte") and not v.get("essai")]
    return sorted(videos, key=lambda v: str(v.get("cree_le") or ""), reverse=True)[:n]


def choisir_facon(sujet, recentes=None):
    """La façon la moins récemment utilisée ; à égalité, l'identifiant du sujet décide (jamais de hasard)."""
    import zlib
    vues = [v.get("facon") for v in (_recentes() if recentes is None else recentes) if v.get("facon") in FACONS]
    graine = str(sujet.get("id") or sujet.get("titre") or "")
    return min(FACONS, key=lambda f: (-(vues.index(f) if f in vues else 99), zlib.crc32((graine + f).encode())))


def debuts_deja_dits(recentes=None):
    """Les 2es phrases des dernières vidéos, à ne pas imiter."""
    out = []
    for v in (_recentes() if recentes is None else recentes)[:6]:
        t = [str(x) for x in v.get("texte") or []]
        if len(t) > 3:
            out.append(t[1][:90])
    return out


def consigne(sujet, format_, plan=None):
    """Ce qui est ajouté à la demande d'écriture. `plan` = les faits imposés : on ne promet pas de suivre quelqu'un qui n'y passe qu'une fois."""
    if not sujet.get("facon"):
        sujet["facon"] = choisir_facon(sujet)
    if plan and sujet["facon"] in ("personnage", "enquete", "scene"):       # (28/12, Vikings : « Tu vas suivre Erik le Rouge », cité une seule fois)
        sujet["facon"] = "enjeu" if sujet["facon"] == "personnage" else "contraste"
    if format_ != "histoire":                            # « Et si » : la 2e phrase est l'accroche préparée du sujet
        return ""
    t = f"FAÇON DE RACONTER CETTE VIDÉO : {FACONS[sujet['facon']]}\nJamais « Et tout commence… ». "
    deja = debuts_deja_dits()
    if deja:
        t += "Les dernières vidéos avaient ces 2es phrases, commence autrement : " + " / ".join(f"« {d} »" for d in deja) + ".\n"
    return t.strip()


# ------------------------------------------------------------------ 2. mots simples
# mots de cours que le spectateur ne connaît pas, avec ce qu'on peut dire à la place (donné à l'IA qui réécrit)
SAVANTS = {
    r"inertiel\w*": "l'élan", r"cin[ée]tique": "énergie du mouvement", r"centrifuge": "force qui pousse vers l'extérieur",
    r"gravit[ée] effective": "le poids", r"plasticit[ée]": "la roche qui se déforme", r"radia(?:l|le|ux|les)\b": "tout droit",
    r"renflement": "bosse", r"cycloni\w+": "qui tournent", r"dissip\w+": "faire perdre", r"gyres?\b": "grands tourbillons",
    r"pyroclast\w*": "cendres et pierres brûlantes", r"anthropi\w+": "causé par l'homme", r"m/s[²2]": "dis-le par une comparaison",
    r"tectoni\w+": "mouvement des plaques", r"lithosph\w+": "la croûte de la Terre", r"asth[ée]nosph\w+": "la roche molle en dessous",
    r"stratosph\w+": "la haute atmosphère", r"thermohalin\w*": "les grands courants marins", r"alb[ée]do": "la lumière renvoyée",
    r"obliquit[ée]": "l'inclinaison", r"circumnavigation": "tour du monde", r"h[ée]g[ée]moni\w+": "domination",
    r"thalassocrati\w+": "puissance des mers", r"suzerain\w*": "seigneur", r"photom[ée]tr\w+": "la lumière mesurée",
    r"isostati\w+": "le sol qui remonte", r"cryosph\w+": "les glaces", r"biosph[èe]re": "les êtres vivants",
    r"d[ée]viation": "le fait de tourner", r"g[ée]om[ée]trie": "la forme",
}
LONGUE = {"histoire": 18, "et_si": 20}


def mots_savants(phrase):
    return [(m.group(0), mieux) for motif, mieux in SAVANTS.items() for m in [re.search(rf"\b{motif}", phrase or "", re.I)] if m]


def difficile(phrase, format_="et_si"):
    """Pourquoi la phrase est difficile à suivre à l'oreille, ou « »."""
    e = str(phrase or "")
    s = mots_savants(e)
    if s:
        return "mots de cours, dis-le simplement : " + ", ".join(f"« {m} » ({x})" for m, x in s[:3])
    longs = [m for m in re.findall(r"[A-Za-zÀ-ÿ]+", e) if len(m) >= 11 and m[0].islower()]
    if len(longs) >= 4:
        return "trop de mots longs dans la même phrase : " + ", ".join(longs[:4])
    n = len(re.sub(r"(?<=\d)\s(?=\d)", "", e).split())
    if n > LONGUE.get(format_, 20):
        return f"{n} mots : trop long à l'oreille, garde une seule idée"
    return ""


# ------------------------------------------------------------------ 3. la même idée redite avec d'autres mots
IDEES = {
    "le vent dévié (effet Coriolis)": r"coriolis|\bdevi(?:ation|ee?s?\b)|cyclon|circulation atmospherique|flux d'air|masses? d'air",
    "la forme de la Terre": r"\bspheriqu|\bsphere parfaite|\brenflement|\bbourrelet",
}
COURANTS = {"terre", "monde", "ville", "annee", "siecl", "presq", "homme", "grand", "jours", "terri", "plane", "notre", "votre", "faire",
            "serai", "pourr", "devie", "perd", "effet", "force", "forte", "forme", "seule", "aujou", "actue", "prema", "nouve", "lente",
            "roman", "romai", "missi"}


def idees_redites(script):
    """[(i, j, idée)] : la phrase i redit l'idée déjà expliquée en j (avant). Jamais l'accroche ni la question."""
    ph = [str(p.get("ecrit") or "") for p in script.get("phrases") or []]
    titre = _racines(script.get("titre"))
    out, pris = [], set()
    corps = range(1, len(ph) - 1)
    for idee, motif in IDEES.items():
        ou = [i for i in corps if re.search(motif, plat(ph[i]))]
        if len(ou) >= 2:
            for i in ou[1:]:
                out.append((i, ou[0], idee)); pris.add(i)
    if script.get("format") == "et_si":                  # l'histoire reparle normalement des mêmes gens et des mêmes lieux
        for i in corps:
            for j in range(1, i):
                if i in pris or j in pris:
                    continue
                commun = _racines(ph[i]) & _racines(ph[j]) - titre - COURANTS
                if len({c for c in commun if not c.isdigit()}) >= 3:
                    out.append((i, j, ", ".join(sorted(commun)[:3]))); pris.add(i)
    return sorted(out)


# ------------------------------------------------------------------ ce qui est demandé à la réécriture
def problemes(script, recentes=None):
    """Même forme que `chronologie.problemes`, toujours grave=False."""
    from .faits import desaccords
    ph, fmt = script.get("phrases") or [], script.get("format") or "histoire"
    out = []

    def faute(i, code, texte):
        out.append(dict(phrase=i, code=code, grave=False, texte=texte))
    if len(ph) > 3 and MOULE.match(str(ph[1].get("ecrit") or "")):
        faute(1, "moule", "« Et tout commence… » est dans toutes nos vidéos : raconte ce fait autrement")
    chevilles = {}
    for i, p in enumerate(ph[:-1]):
        e = str(p.get("ecrit") or "")
        m = CHEVILLE.match(e)
        if m:
            chevilles.setdefault(plat(m.group(1))[:5], []).append(i)
        if not (i == 0 and fmt == "et_si") and difficile(e, fmt):
            faute(i, "difficile", difficile(e, fmt))
    if sum(map(len, chevilles.values())) > 4:
        faute(None, "chevilles", "trop de phrases commencent par « Mais », « Alors », « Sauf que », « Pourtant » : 3 au plus, varie les débuts")
    for i, j, idee in idees_redites(script):
        faute(i, "idee_redite", f"redit l'idée de la phrase {j} ({idee}) : remplace-la par un AUTRE fait")
    for a, b, quoi in desaccords([dict(fait=str(p.get("ecrit") or ""), annee=p.get("annee")) for p in ph[:-1]]):
        faute(b, "desaccord", f"donne un autre nombre que la phrase {a} pour la même chose ({quoi}) : garde un seul des deux")
    return out


CONSIGNE_SIMPLE = """Ces phrases d'une vidéo TikTok sont trop savantes ou trop longues à l'oreille. Réécris chacune pour qu'un enfant de 12 ans
la comprenne à la première écoute : même fait, mots de tous les jours, UNE seule idée, 6 à 16 mots, sujet + verbe conjugué. N'ajoute
aucun chiffre, nom ou détail ; un chiffre dans une unité de physique (m/s²) peut disparaître, les autres restent exacts. Garde le
conditionnel (« pourrait ») s'il y est. Réponds en JSON : {"phrases": [{"n": numéro, "ecrit": "..."}]}"""


def simplifier(script, journal=print, demander=None):
    """Les phrases encore difficiles après la réécriture sont dites plus simplement (une seule question). La nouvelle phrase n'est
    prise que si elle est plus simple, complète et n'invente ni chiffre ni nom ; les preuves la relisent ensuite."""
    from . import chronologie as CH, ia
    ph, fmt = script.get("phrases") or [], script.get("format") or "histoire"
    a_dire = [(i, difficile(p.get("ecrit"), fmt)) for i, p in enumerate(ph[:-1]) if not (i == 0 and fmt == "et_si")]
    a_dire = [(i, r) for i, r in a_dire if r][:8]
    if not a_dire:
        return 0
    try:
        d, _ = (demander or ia.demander_json)(CONSIGNE_SIMPLE, f"SUJET : {script.get('titre')}\n" + "\n".join(
            f"{i}. {ph[i]['ecrit']} [{r}]" for i, r in a_dire), temperature=0.3, max_tokens=1500, journal=lambda *a: None, grand=True)
        rep = {int(x["n"]): re.sub(r"\s+", " ", str(x.get("ecrit") or "")).strip() for x in d.get("phrases") or []
               if isinstance(x, dict) and str(x.get("n")).isdigit()}
    except Exception as e:
        journal(f"  🧒 phrases difficiles : aucune IA pour les simplifier ({str(e)[:60]})")
        return 0
    n = 0
    for i, _r in a_dire:
        avant, e = str(ph[i]["ecrit"]), rep.get(i) or ""
        if e and e[-1] not in ".!":
            e += "."
        if not 5 <= len(e.split()) <= 20 or "?" in e or difficile(e, fmt) or not CH.a_un_verbe(e):
            continue
        chiffres = lambda t: set(re.findall(r"\d+(?:[.,]\d+)?", re.sub(r"(?<=\d)\s(?=\d{3})", "", t)))  # noqa: E731
        noms = lambda t: set(re.findall(r"(?<=[\s'’])[A-ZÀ-Ý][\w-]{2,}", t))  # noqa: E731
        perdu = {} if re.search(r"m/s[²2]", avant) else chiffres(avant) - chiffres(e)
        if chiffres(e) - chiffres(avant) or perdu or noms(e) - noms(" " + avant):
            continue
        if fmt == "et_si" and re.search(r"rai(?:t|ent)\b", avant) and not re.search(r"rai(?:t|ent)\b", e):
            continue                                     # « pourrait » devenu une certitude
        ph[i]["ecrit"] = e
        ph[i].pop("voix", None)
        journal(f"  🧒 plus simple : « {avant[:80]} » → « {e} »")
        n += 1
    return n


def sans_redite(script, articles=None, journal=print):
    """Une idée encore expliquée deux fois laisse la place à un fait prouvé pas encore dit, sinon elle est retirée."""
    from . import faits, protection
    n, vues = 0, set()
    for _ in range(6):
        r = next(((i, j, x) for i, j, x in idees_redites(script) if script["phrases"][i]["ecrit"] not in vues), None)
        if not r:
            break
        i, j, idee = r
        vues.add(script["phrases"][i]["ecrit"])
        if faits.remplacer(script, i, journal, f"redit l'idée de la phrase {j + 1} : {idee}"):
            vues.add(script["phrases"][i]["ecrit"])
            n += 1
        elif len(script["phrases"]) > 11 and protection.retirer(script, i, "redite", f"idée déjà dite : {idee}", articles, journal):
            journal(f"  ✂️ idée déjà dite retirée ({idee})")
            n += 1
    return n


# ------------------------------------------------------------------ dernières retouches, sans IA
SUITE_SURE = re.compile(r"(?:l[ea]s?|l['’]|une?|des?|il|elles?|ils|en|son|sa|ses|leurs?|ce|cette|dans|depuis)(?:\s|(?<=['’]))|[A-ZÀ-Ý]")


def alleger(script, journal=print):
    """Chaque cheville sert une fois (« Mais » : deux) ; répétée, elle est retirée et la phrase reste entière."""
    vus, n = {}, 0
    for i, p in enumerate((script.get("phrases") or [])[1:-1], 1):
        e = str(p.get("ecrit") or "")
        m = CHEVILLE.match(e)
        if not m or MOULE.match(e):
            continue
        cle = plat(m.group(1))[:5]
        vus[cle] = vus.get(cle, 0) + 1
        reste = e[m.end():]
        if vus[cle] <= (2 if cle == "mais" else 1) or not SUITE_SURE.match(reste):
            continue
        p["ecrit"] = reste[0].upper() + reste[1:]
        p.pop("voix", None)
        journal(f"  ✏️ écran {i + 1} : « {m.group(1)} » déjà dit, retiré")
        n += 1
    return n
