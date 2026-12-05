"""(05/12) MOTION DESIGN PLEIN ÉCRAN comme BASE de la vidéo, pour les sujets SANS action physique.

L'auteur, après l'essai sur la vidéo Nvidia (« oui vas-y ») : en 3D, une audition au Sénat donnait 5 figurines immobiles
pendant 70 s ; en motion design, on COMPREND l'histoire (qui fait quoi, les chiffres, ce qui est interdit, qui accuse qui).
  - procès, économie, décision, techno, science, santé, record, disparition, célébrité → motion design plein écran ;
  - accident, incendie / explosion, catastrophe, sauvetage, crime, manifestation, animal, sport… → la 3D reste (événement
    physique à reconstituer) ; un texte qui raconte un choc, un feu, une explosion garde TOUJOURS la 3D.
Réglage `video.motion_base` (vrai par défaut) pour revenir à la 3D partout.

La vidéo = un fond animé qui vit toute la vidéo + une « planche » par étape du récit (1 à 3 phrases), qui arrive en glissant ;
un chapitre (« 2 · L'audition ») sous le titre ; la question finale par-dessus. Dessin : robot/rendu/explication.js.
Planches : personne (silhouette dessinée — JAMAIS de vraie photo —, nom, rôle, sa vraie phrase, ce qu'elle fait), duree
(horloge qui tourne), lieu (pictogramme + cartes d'infos), contraste (✗ ce qui était dit / ✓ ce qui est vrai), duel (deux
personnes face à face), et les formes du motion design (puce, serveurs, objet, flux, bourse, chiffres, liste).
RIEN N'EST INVENTÉ : chaque chiffre écrit est DIT dans les phrases de sa planche, chaque nom est dans le texte, chaque
citation vient de la phrase, chaque mot d'action vient du texte ; sinon la planche est refusée et remplacée par une planche
sûre tirée des mots (`secours`)."""
import re

from . import ia
from . import motion as MO
from .coherence import question_finale

FAMILLES_MOTION = {"proces", "decision", "economie", "techno", "science_espace", "sante", "record", "disparition", "celebrite"}
PHYSIQUE = re.compile(r"accident|collision|percut|renvers|explos|incendi|en feu|flammes|brasier|s[ée]isme|inond|naufrag|"
                      r"d[ée]raill|crash|s'est [ée]cras|effondr|fusillade|tornade|ouragan|temp[êe]te|[ée]ruption", re.I)
JAUNE, ROUGE, VERT, BLEU = "#ffd600", "#e8323f", "#2ecc71", "#3b8cff"
CAMPS = {"contre": ROUGE, "pour": VERT}
PROPRES = ("personne", "duree", "lieu", "contraste", "duel")
FORMES = PROPRES + MO.FORMES

CONSIGNE = """Tu es motion designer d'une chaîne TikTok d'actualité. La vidéo n'a PAS de reconstitution 3D : elle est
ENTIÈREMENT en motion design plein écran. Découpe le texte dit en PLANCHES : une planche = une étape du récit (1 à 3 phrases
qui se suivent), qui montre ce qui compte dans ces phrases. Couvre TOUTES les phrases sauf la dernière (la question).
Formes possibles (choisis la plus parlante, varie les formes, jamais 3 fois la même de suite) :
- "personne" : {"nom", "role" (qui c'est, 8 mots au plus), "camp": "pour"|"contre"|"neutre", "citation" (SA vraie phrase,
  recopiée du texte, 8 mots au plus, facultatif), "points" (1 ou 2 actions courtes tirées du texte : « Accuse de mensonge »)}
- "duree" : une durée dite (« 11 heures ») : {"nom" (qui, facultatif), "role", "valeur": "11 heures", "texte": "d'interrogatoire",
  "mention": "À huis clos" (facultatif, mot du texte)}
- "lieu" : {"emoji" (🏛️ ⚖️ 🏥 🏭 🏫…), "titre" (le lieu, du texte), "cartes": [{"grand": "3 DÉC.", "petit": "jeudi"}] (2 au plus)}
- "contraste" : ce qui était dit / ce qui est vrai : {"lignes": [{"quand": "Novembre", "quoi": "…", "ok": false},
  {"quand": "Sous serment", "quoi": "…", "ok": true}], "conclusion": "Il admet" (3 mots du texte au plus)}
- "duel" : deux personnes face à face : {"gens": [{"nom", "role", "plus": true|false}], "titre": "Réponses franches"}
- "puce" (une puce, un composant) : {"nom", "infos": [{"valeur", "texte"}]}
- "serveurs" (centres de données, IA) : {"infos": [...]}
- "objet" (tout autre objet central) : {"emoji", "nom", "infos": [...]}
- "flux" (quelque chose va de A à B) : {"depuis": {"nom", "emoji"}, "vers": {"nom", "emoji"}, "quoi", "emoji_quoi",
  "bloque": true|false, "mot_bloque": "INTERDIT", "tampon": "CONTREBANDE" (facultatif, mot du texte)}
- "bourse" : {"nom", "variation": "+2,7 %", "texte"}
- "chiffres" : 1 à 3 chiffres clés : {"titre", "infos": [{"valeur": "31 morts", "texte": "…"}]}
- "liste" : 2 à 4 points : {"titre", "points": [{"texte", "ok": true|false}]}
Chaque planche a aussi "phrases": [numéros] et "chapitre" (2 mots, ex. « L'audition », « La riposte » ; même chapitre pour
les planches d'une même étape). RÈGLES : chaque chiffre écrit doit être DIT dans les phrases de la planche ; chaque nom doit
être dans le texte ; rien d'inventé (pas de chiffre, pas de citation, pas d'action que le texte ne dit pas).
Donne aussi "titre" (titre affiché en haut, 45 signes au plus, le mot le plus fort entre **astérisques**), "lieu_date"
(ex. "WASHINGTON · 3 DÉCEMBRE"), "source" (ex. "Source : Sénat américain, Bloomberg") et "cles" (pour chaque phrase, 1 ou
2 mots importants à surligner : {"0": ["contrebande"]}).
Réponds uniquement en JSON : {"titre": "", "lieu_date": "", "source": "", "cles": {}, "planches": [{"phrases": [0], "forme": "flux", "chapitre": "La contrebande", ...}]}"""


def choisir(script, reglages=None):
    """Vrai si la vidéo est en motion design plein écran (sujet sans action physique)."""
    if reglages is not None and not ((reglages.get("video") or {}).get("motion_base", True)):
        return False
    if script.get("format") in ("semaine", "monde60"):
        return False
    texte = " ".join(p["ecrit"] for p in script.get("phrases") or [])
    if PHYSIQUE.search(texte):                      # un choc, un feu, une explosion racontés : la 3D les montre
        return False
    return script.get("famille") in FAMILLES_MOTION


# ---------------------------------------------------------------- contrôles
def _plat(t):
    return MO._plat(t)


def _mots(t):
    return [w for w in re.findall(r"[a-zà-ÿ0-9']+", _plat(t)) if len(w) >= 4]


def _vient_du(x, source, part=0.75):
    """Les mots de x (4 lettres et plus) viennent de la source (racine de 5 lettres), à `part` au moins."""
    mots = _mots(x)
    if not mots:
        return True
    src = _plat(source)
    ok = sum(1 for w in mots if w[:5] in src)
    return ok >= part * len(mots)


def _textes(pl):
    out = MO._textes(pl)
    out += [pl.get(k) for k in ("role", "citation", "valeur", "mention", "tampon", "conclusion") if pl.get(k)]
    out += [x for x in pl.get("points") or [] if isinstance(x, str)]
    for c in pl.get("cartes") or []:
        if isinstance(c, dict):
            out += [c.get("grand"), c.get("petit")]
    for l in pl.get("lignes") or []:
        if isinstance(l, dict):
            out += [l.get("quand"), l.get("quoi")]
    for g in pl.get("gens") or []:
        if isinstance(g, dict):
            out += [g.get("nom"), g.get("role")]
    return [str(x) for x in out if x]


def textes_affiches(pl):
    """Tout ce qu'une planche écrit à l'écran (pour la cohérence : chiffres du bilan affichés)."""
    return " ".join(_textes(pl))


def _court(x, n):
    """Texte borné à n signes, coupé au MOT entier (« directeur général de Nvidi » faisait croire à un nom inventé)."""
    t = re.sub(r"\s{2,}", " ", str(x or "").replace("**", "")).strip()
    if len(t) <= n:
        return t
    coupe = t[:n + 1].rsplit(" ", 1)[0]
    return re.sub(r"\s+(?:de|du|des|d'|la|le|les|l'|à|au|aux|et|en)$", "", coupe if len(coupe) >= n // 2 else t[:n]).rstrip(" ,;:")


def _nettoyer(pl, forme):
    """Planche propre (champs connus, longueurs bornées) ; les formes du motion design passent par motion._propre."""
    if forme in MO.FORMES:
        out = MO._propre(pl, 0, forme)
        out.pop("phrase", None)
        if forme == "flux" and pl.get("tampon"):
            out["tampon"] = _court(pl["tampon"], 14).upper()
        return out
    out = dict(forme=forme)
    if forme == "personne":
        out.update(nom=_court(pl.get("nom"), 24), role=_court(pl.get("role"), 60),
                   couleur=CAMPS.get(str(pl.get("camp")), JAUNE),
                   points=[_court(x, 28) for x in (pl.get("points") or []) if isinstance(x, str) and x.strip()][:2])
        if pl.get("citation"):
            out["citation"] = _court(str(pl["citation"]).strip("«»\"' "), 60)
            out["bulle"] = "#fff"
    elif forme == "duree":
        out.update(nom=_court(pl.get("nom"), 18), role=_court(pl.get("role"), 26), valeur=_court(pl.get("valeur"), 14),
                   texte=_court(pl.get("texte"), 24), mention=_court(pl.get("mention"), 16))
    elif forme == "lieu":
        out.update(emoji=_court(pl.get("emoji") or "🏛️", 8), titre=_court(pl.get("titre"), 32),
                   cartes=[dict(grand=_court(c.get("grand"), 10), petit=_court(c.get("petit"), 22))
                           for c in pl.get("cartes") or [] if isinstance(c, dict) and c.get("grand")][:2])
    elif forme == "contraste":
        out.update(lignes=[dict(quand=_court(l.get("quand"), 22), quoi=_court(l.get("quoi"), 70), ok=l.get("ok") is not False)
                           for l in pl.get("lignes") or [] if isinstance(l, dict) and l.get("quoi")][:2],
                   conclusion=_court(pl.get("conclusion"), 18))
    elif forme == "duel":
        out.update(titre=_court(pl.get("titre"), 26),
                   gens=[dict(nom=_court(g.get("nom"), 16), role=_court(g.get("role"), 24), plus=bool(g.get("plus")))
                         for g in pl.get("gens") or [] if isinstance(g, dict) and g.get("nom")][:2])
    return out


def raison_refus(pl, script):
    """None si la planche est sûre, sinon pourquoi elle est refusée."""
    ph = [p["ecrit"] for p in script["phrases"]]
    n = len(ph)
    forme = pl.get("forme")
    nums = pl.get("phrases") or []
    if forme not in FORMES:
        return f"forme inconnue « {forme} »"
    if not nums or any(not isinstance(k, int) or not 0 <= k < n - 1 for k in nums):
        return "phrases hors du texte (ou sur la question)"
    ici = " ".join(ph[k] for k in nums)
    tout = " ".join(ph) + " " + str(script.get("titre") or "") + " " + str(script.get("sujet_titre") or "")
    d = script.get("_dossier") or {}
    qui = " ".join(f"{p.get('nom')} {p.get('qui')}" for p in (d.get("personnes") or []) if isinstance(p, dict)) if isinstance(d, dict) else ""
    dits = MO._nombres_dits(ici)
    libres = {str(pl.get(k)) for k in ("titre", "mot_bloque", "tampon", "conclusion", "mention") if pl.get(k)}
    for x in _textes(pl):
        faux = MO._nombres(x) - dits
        if faux:
            return f"chiffre « {', '.join(sorted(faux))} » jamais dit dans ses phrases"
        if x in libres:                                 # (mots du texte contrôlés à part, souvent en MAJUSCULES)
            continue
        nom = next((w for w in MO._propres(x) if len(w) > 2 and not re.search(r"\b" + re.escape(_plat(w)) + r"\b", _plat(tout + " " + qui))), None)
        if nom:
            return f"nom « {nom} » absent du texte"
    if forme == "personne":
        if not pl.get("nom") or not re.search(r"\b" + re.escape(_plat(pl["nom"])) + r"\b", _plat(tout)):
            return "personne absente du texte"
        if pl.get("citation") and not _vient_du(pl["citation"], ici, 0.8):
            return "citation qui n'est pas dans la phrase"
        if pl.get("role") and not _vient_du(pl["role"], tout + " " + qui, 0.7):
            return "rôle inventé"
        if any(not _vient_du(x, ici, 0.6) for x in pl.get("points") or []):
            return "action que la phrase ne dit pas"
    if forme == "duree" and not MO._nombres(pl.get("valeur")):
        return "durée sans chiffre"
    if forme == "lieu" and pl.get("titre") and not _vient_du(pl["titre"], tout, 0.7):
        return "lieu absent du texte"
    if forme == "contraste":
        if len(pl.get("lignes") or []) != 2 or any(not _vient_du(l["quoi"], ici, 0.6) for l in pl["lignes"]):
            return "contraste qui ne vient pas du texte"
        if pl.get("conclusion") and not _vient_du(pl["conclusion"], tout, 0.6):
            pl["conclusion"] = ""
    if forme == "duel" and len(pl.get("gens") or []) != 2:
        return "duel sans deux personnes"
    if forme == "flux" and not ((pl.get("depuis") or {}).get("nom") and (pl.get("vers") or {}).get("nom")):
        return "flux sans départ ni arrivée"
    if forme == "flux" and pl.get("tampon") and not _vient_du(pl["tampon"], tout, 0.6):
        pl["tampon"] = ""
    if forme == "chiffres" and not [i for i in pl.get("infos") or [] if isinstance(i, dict) and i.get("valeur")]:
        return "chiffres sans chiffre"
    if forme == "liste" and len(pl.get("points") or []) < 2:
        return "liste de moins de 2 points"
    if forme == "bourse" and not re.search(r"\d", str(pl.get("variation") or "")):
        return "bourse sans variation"
    return None


def valider(brut, script, journal=print):
    """Planches sûres, nettoyées, sans chevauchement, dans l'ordre du récit."""
    out, prises = [], set()
    for b in brut or []:
        if not isinstance(b, dict):
            continue
        forme = str(b.get("forme") or "")
        nums = sorted({int(k) for k in b.get("phrases") or [] if str(k).lstrip("-").isdigit()})
        if nums and nums != list(range(nums[0], nums[-1] + 1)):
            nums = [nums[0]]                            # des phrases qui ne se suivent pas : la 1re seulement
        if len(nums) > 3:
            nums = nums[:3]
        if forme not in FORMES:
            journal(f"  🎞️ planche écartée (forme inconnue « {forme} »)")
            continue
        pl = _nettoyer(b, forme)
        pl["phrases"] = nums
        raison = raison_refus(pl, script)
        if not raison and prises & set(nums):
            raison = "phrases déjà prises"
        if raison:
            journal(f"  🎞️ planche écartée ({raison})")
            continue
        pl["chapitre"] = _court(b.get("chapitre"), 20)
        out.append(pl)
        prises |= set(nums)
    return sorted(out, key=lambda p: p["phrases"][0])


# ---------------------------------------------------------------- planches sûres tirées des mots (sans IA)
DUREE = re.compile(r"\b(\d+(?:[.,]\d+)?)\s+(heures?|minutes?|jours?|semaines?|mois|ans|années?)\b", re.I)
DATE = re.compile(r"\b(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)?\s*(\d{1,2})\s+(janvier|février|mars|avril|mai|juin|juillet|"
                  r"août|septembre|octobre|novembre|décembre)\b", re.I)
NOM_ROLE = re.compile(r"\b([A-ZÀ-Ý][a-zà-ÿ-]+(?:\s+[A-ZÀ-Ý][a-zà-ÿ-]+)+)\s*,\s*([^,.;:«»]{4,70})\s*,")


def _picto(t):
    from .realisateur import PICTOS
    bas = t.lower()
    return next((e for cles, e in PICTOS if any(re.search(r"(?<![a-zà-ÿ])" + re.escape(c.strip()), bas) for c in cles)), "📰")


def secours(script):
    """Une planche sûre pour chaque phrase (sauf la question), tirée des mots du texte."""
    ph = [p["ecrit"] for p in script["phrases"]]
    n = len(ph)
    decale = dict(script, phrases=[dict(ecrit="")] + list(script["phrases"]))   # (motion.secours saute la 1re phrase)
    mo = {m["phrase"] - 1: m for m in MO.secours(decale)}
    d = script.get("_dossier") or {}
    gens = [p for p in (d.get("personnes") or []) if isinstance(p, dict) and p.get("nom")] if isinstance(d, dict) else []
    from .coherence import UNITES_BILAN, en_chiffres, stat_generale
    out = []
    for k in range(n - 1):
        t = ph[k]
        bilan = None if stat_generale(t) else re.search(rf"\b(\d{{1,6}})\s+({UNITES_BILAN})\b", en_chiffres(t))
        m = NOM_ROLE.search(t)
        connu = next((g for g in gens if re.search(r"\b" + re.escape(_plat(g["nom"])) + r"\b", _plat(t))), None)
        du, date = DUREE.search(t), DATE.search(t)
        qui_ = m.group(1) if m else (connu["nom"] if connu else "")
        role_ = m.group(2).strip() if m else (connu.get("qui", "") if connu else "")
        propres = [w for w in MO._propres(t) if t.find(w) > 0 and w.lower() not in ("le", "la", "les", "un", "une")]
        if bilan:
            pl = dict(forme="chiffres", titre="LE BILAN", infos=[dict(valeur=bilan.group(0), texte="")])
        elif k in mo:
            pl = {x: y for x, y in mo[k].items() if x != "phrase"}
            if pl.get("nom") and not re.search(r"\b" + re.escape(_plat(pl["nom"])) + r"\b", _plat(t)):
                sujet = [w for w in MO._propres(str(script.get("titre") or "")) if re.search(r"\b" + re.escape(_plat(w)) + r"\b", _plat(t))]
                pl["nom"] = (sujet or [""])[0]          # (« Scandale », mot du titre, pris pour le nom de la puce)
        elif du:
            pl = dict(forme="duree", nom=qui_, role=role_, valeur=du.group(0), texte="")
        elif date:
            pl = dict(forme="lieu", emoji=_picto(t) if _picto(t) != "📰" else "🗓️", titre="",
                      cartes=[dict(grand=f"{date.group(2)} {date.group(3)[:4].rstrip('.')}.".upper(), petit=(date.group(1) or "").lower())])
        elif m:
            pl = dict(forme="personne", nom=m.group(1), role=m.group(2).strip(), camp="neutre")
        elif connu:
            pl = dict(forme="personne", nom=connu["nom"], role=connu.get("qui", ""), camp="neutre")
        else:
            pl = dict(forme="objet", emoji=_picto(t), nom=propres[0] if propres else "", infos=[])
        pl = _nettoyer(pl, pl["forme"])
        pl["phrases"] = [k]
        if raison_refus(pl, script):
            pl = dict(forme="objet", emoji=_picto(t), nom="", infos=[], titre="", phrases=[k])
        out.append(pl)
    return out


def couvrir(planches, script):
    """Chaque phrase (sauf la question) a sa planche : les trous sont remplis par les planches sûres."""
    n = len(script["phrases"])
    par = {}
    for pl in planches:
        for k in pl["phrases"]:
            par[k] = pl
    sures = {pl["phrases"][0]: pl for pl in secours(script)}
    out, vues = [], set()
    for k in range(n - 1):
        pl = par.get(k) or sures[k]
        if id(pl) not in vues:
            vues.add(id(pl))
            out.append(pl)
    return out


def bilan_affiche(planches, script, journal=print):
    """Chaque chiffre du bilan (31 morts, 21 blessés…) est écrit sur sa planche (règle de la cohérence)."""
    from .coherence import UNITES_BILAN, compte_utile, en_chiffres, partiel, stat_generale
    ph = [p["ecrit"] for p in script["phrases"]]
    out = []
    for pl in planches:
        ecrit = textes_affiches(pl)
        manquent = []
        for k in pl["phrases"]:
            t = en_chiffres(ph[k])
            for m in ([] if stat_generale(t) else re.finditer(rf"\b(\d{{1,6}})\s+({UNITES_BILAN})\b", t)):
                if compte_utile(m.group(1), m.group(2)) and not partiel(t, m.end()) and m.group(1) not in re.findall(r"\d+", ecrit):
                    manquent.append((k, m.group(0)))
        if not manquent:
            out.append(pl)
            continue
        ks = {k for k, _ in manquent}
        reste = [k for k in pl["phrases"] if k not in ks]
        if reste:
            out.append(dict(pl, phrases=reste))
        for k in sorted(ks):
            out.append(dict(forme="chiffres", titre="LE BILAN", chapitre=pl.get("chapitre", ""), phrases=[k],
                            infos=[dict(valeur=v, texte="") for kk, v in manquent if kk == k][:3]))
        journal(f"  🎞️ bilan affiché : {', '.join(v for _, v in manquent)}")
    return sorted(out, key=lambda p: p["phrases"][0])


def numeroter(planches):
    """« 2 · L'audition » : le numéro avance quand le chapitre change."""
    n, avant = 0, None
    for pl in planches:
        c = pl.get("chapitre") or avant or ""          # sans chapitre : celui de la planche d'avant
        if c and c != avant:
            n += 1
            avant = c
        pl["chapitre"] = f"{n} · {c}" if c else ""
    return planches


def realiser(script, articles=None, journal=print):
    """Storyboard en motion design plein écran : [explication (toutes les phrases sauf la question), question]."""
    ph = script["phrases"]
    n = len(ph)
    d = script.get("_dossier") or {}
    qui = "\n".join(f"- {p.get('nom')} : {p.get('qui')}" for p in (d.get("personnes") or []) if isinstance(p, dict)) if isinstance(d, dict) else ""
    texte = "\n".join(f"{i}. {p['ecrit']}" for i, p in enumerate(ph))
    brut, r = [], {}
    try:
        r, fournisseur = ia.demander_json(CONSIGNE, f"SUJET : {script.get('titre', '')}\n\nTEXTE DIT :\n{texte}\n\nQUI EST QUI :\n{qui}",
                                          temperature=0.3, max_tokens=3500, journal=lambda *a: None, grand=True)
        brut = r.get("planches") or []
        journal(f"  🎞️ motion design plein écran : {len(brut)} planche(s) proposée(s) ({fournisseur})")
    except Exception as e:
        journal(f"  🎞️ motion design plein écran : IA indisponible ({str(e)[:60]}), planches d'après le texte")
    planches = numeroter(bilan_affiche(couvrir(valider(brut, script, journal), script), script, journal))
    journal("  🎞️ planches : " + " · ".join(f"{p['forme']} ({len(p['phrases'])} ph.)" for p in planches))
    titre = str(r.get("titre") or script.get("titre") or "")[:60]
    if titre.count("**") != 2:
        titre = re.sub(r"\s{2,}", " ", titre.replace("*", "")).strip()
    if "**" not in titre and titre.split():
        mots = titre.split()
        i = max(range(len(mots)), key=lambda x: (bool(re.search(r"\d", mots[x])), len(mots[x])))
        mots[i] = f"**{mots[i]}**"
        titre = " ".join(mots)
    cles = {}
    for k, v in (r.get("cles") or {}).items() if isinstance(r.get("cles"), dict) else []:
        if str(k).isdigit() and int(k) < n:
            cles[int(k)] = [str(x) for x in (v if isinstance(v, list) else [v]) if str(x).lower() in ph[int(k)]["ecrit"].lower()][:2]
    source = r.get("source") or ""
    if isinstance(source, (list, tuple)):
        source = ", ".join(str(x).strip() for x in source if str(x).strip())
    source = re.sub(r"[\[\]'\"]", "", str(source)).strip()
    if source and not source.lower().startswith("source"):
        source = "Source : " + source
    return dict(style="explication", famille=script.get("famille", ""), titre=titre, cles=cles, lieu=None, nuit=False,
                lieu_date=str(r.get("lieu_date") or "")[:40].upper(), source=source[:110],
                scenes=[dict(type="explication", phrases=list(range(n - 1)), planches=planches, etiquettes=[]),
                        dict(type="question", phrases=[n - 1], etiquettes=[],
                              texte=question_finale(script) or script.get("question") or ph[-1]["ecrit"])])
