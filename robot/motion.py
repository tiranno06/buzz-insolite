"""MOTION DESIGN dans toutes les vidéos (05/12, demande de l'auteur après la vidéo Nvidia : « intègre des motion design, par
exemple sur les puces Nvidia et toutes les infos qui vont avec, décrites dans la news et l'événement ; dans toutes les futures
vidéos et futurs événements »).

Une animation (dessinée par robot/rendu/motion.js) EXPLIQUE ce que dit UNE phrase, par-dessus le décor qui continue derrière :
puce, serveurs, objet, flux (A → B, « BLOQUÉ » si c'est interdit), bourse (▲ / ▼), chiffres clés, liste de points.

  1. une IA motion designer propose 2 à 4 animations d'après le texte dit et le dossier du sujet (`proposer`) ;
     sans IA : secours d'après les mots du texte (`secours` : bourse, puce, serveurs, flux, chiffres) ;
  2. le ROBOT contrôle tout (`valider`) : chiffre affiché = chiffre DIT dans la phrase, nom présent dans le texte, forme
     connue, jamais l'accroche ni la question, jamais deux phrases qui se suivent, 4 au plus ;
  3. chaque animation est posée sur sa phrase (`poser`), de préférence là où la 3D ne montre rien de nouveau ; jamais sur un
     encadré déjà là (fiche, chiffre, citation…) ni sur un moment fort de la reconstitution (choc, explosion, feu…).
Rien n'est inventé : une animation ne montre que ce que la phrase dit.
"""
import re

from . import ia

FORMES = ("puce", "serveurs", "objet", "flux", "bourse", "chiffres", "liste")
MAXI = 4
FORTS = {"heurter", "exploser", "bruler", "se_coucher", "effondrer", "deverser", "tomber", "couler", "tonneau", "deraper"}
REMPLACABLES = {"suite", "icone", "mot"}            # une scène qui ne montre rien d'utile laisse sa place à l'animation

CONSIGNE = """Tu es motion designer pour une chaîne TikTok d'actualité. On te donne le texte DIT, phrase par phrase (numérotées),
et le dossier du sujet. Propose 2 à 4 animations de MOTION DESIGN qui EXPLIQUENT le sujet : l'objet central (une puce, un
téléphone, un médicament, une fusée…), les chiffres clés, qui vend / envoie quoi à qui, l'action en bourse, les points clés.
Chaque animation est posée sur UNE phrase qui en parle. Formes :
- "puce" : une puce électronique / un processeur ("nom" = modèle ou marque cité, "infos" = caractéristiques DITES) ;
- "serveurs" : centre de données, intelligence artificielle, calcul ("infos") ;
- "objet" : tout autre objet central ("emoji", "nom", "infos") ;
- "flux" : quelque chose qui va d'un acteur à un autre ("depuis" {nom, emoji}, "vers" {nom, emoji}, "quoi", "emoji_quoi",
  "bloque": true si c'est interdit / bloqué / sanctionné, "mot_bloque" : INTERDIT, BLOQUÉ, SANCTION…) ;
- "bourse" : une action qui monte ou baisse ("nom", "variation" comme "+2,7 %" ou "-4 %", "texte" court) ;
- "chiffres" : 2 ou 3 chiffres clés de la phrase ("infos" : [{"valeur", "texte"}]) ;
- "liste" : 2 à 4 points clés courts de la phrase ("points" : [{"texte", "ok": true / false}]).
RÈGLES : chaque chiffre affiché est DIT dans la phrase choisie ; chaque nom est dans le texte ; jamais la 1re phrase ni la
dernière ; jamais deux animations sur des phrases qui se suivent ; "titre" de 3 à 5 mots ; textes très courts (30 signes) ;
"valeur" = le chiffre et son unité (« 208 milliards »), "texte" = ce qu'il mesure (« transistors »). Varie les formes.
Réponds uniquement en JSON : {"motions": [{"phrase": 4, "forme": "puce", "titre": "...", ...}]}"""


def _plat(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")


def _nombres(t):
    from .coherence import en_chiffres
    return {n.replace(" ", "").replace(",", ".").rstrip(".") for n in re.findall(r"\d[\d\s]*(?:[.,]\d+)?", en_chiffres(str(t or "")))}


def _nombres_dits(phrase):
    out = set()
    for n in _nombres(phrase):
        out.add(n)
        if "." in n:
            out.add(n.split(".")[0])
    return out


def _textes(m):
    """Tout ce que l'animation ÉCRIT à l'écran."""
    out = [m.get("titre"), m.get("nom"), m.get("quoi"), m.get("variation"), m.get("texte"), m.get("mot_bloque")]
    for k in ("depuis", "vers"):
        if isinstance(m.get(k), dict):
            out.append(m[k].get("nom"))
    out += [str(i.get("valeur") or "") + " " + str(i.get("texte") or "") for i in m.get("infos") or [] if isinstance(i, dict)]
    out += [str(p.get("texte") or "") for p in m.get("points") or [] if isinstance(p, dict)]
    return [str(x) for x in out if x]


def _propres(t):
    return [w for w in re.findall(r"\b[A-ZÀ-Ý][\wÀ-ÿ-]{1,}", t) if not w.isupper() or len(w) >= 2]


def valider(motions, script, journal=print):
    """Garde les animations sûres (voir le haut du fichier), nettoyées, triées par phrase."""
    ph = [p["ecrit"] for p in script["phrases"]]
    n = len(ph)
    tout = _plat(" ".join(ph) + " " + str(script.get("titre") or "") + " " + str(script.get("sujet_titre") or ""))
    gardes, prises = [], set()
    for m in motions or []:
        if not isinstance(m, dict):
            continue
        k = m.get("phrase")
        k = int(k) if str(k).isdigit() else None
        forme = str(m.get("forme") or "")
        raison = None
        if forme not in FORMES:
            raison = f"forme inconnue « {forme} »"
        elif k is None or not 0 < k < n - 1:
            raison = "jamais l'accroche ni la question"
        elif k in prises or k - 1 in prises or k + 1 in prises:
            raison = "deux animations trop proches"
        if not raison:
            dits = _nombres_dits(ph[k])
            for x in _textes(m):
                faux = _nombres(x) - dits
                if faux:
                    raison = f"chiffre « {', '.join(sorted(faux))} » jamais dit dans la phrase {k + 1}"
                    break
                nom = next((w for w in _propres(x) if len(w) > 2 and not re.search(r"\b" + re.escape(_plat(w)) + r"\b", tout)), None)
                if nom and x is not m.get("titre") and x is not m.get("mot_bloque"):
                    raison = f"nom « {nom} » absent du texte"
                    break
        if not raison:
            if forme == "chiffres" and not [i for i in m.get("infos") or [] if isinstance(i, dict) and i.get("valeur")]:
                raison = "chiffres : aucun chiffre"
            elif forme == "liste" and len([p for p in m.get("points") or [] if isinstance(p, dict) and p.get("texte")]) < 2:
                raison = "liste : 2 points au moins"
            elif forme == "flux" and not ((m.get("depuis") or {}).get("nom") and (m.get("vers") or {}).get("nom")):
                raison = "flux : il faut un départ et une arrivée"
            elif forme == "bourse" and not re.search(r"\d", str(m.get("variation") or "")):
                raison = "bourse : variation absente"
        if raison:
            journal(f"  🎬 animation écartée ({raison})")
            continue
        gardes.append(_propre(m, k, forme))
        prises.add(k)
        if len(gardes) >= MAXI:
            break
    return sorted(gardes, key=lambda x: x["phrase"])


def _court(x, n=30):
    # (06/12, Fort Hood : « PRÉCIPITATIO », « DIFFU ») : toujours coupé au MOT entier
    from .affichage import couper_au_mot
    return couper_au_mot(re.sub(r"\s{2,}", " ", str(x or "").replace("**", "")).strip(), n)


def _propre(m, k, forme):
    out = dict(phrase=k, forme=forme, titre=_court(m.get("titre"), 28).upper())
    if forme in ("puce", "serveurs", "objet", "bourse"):
        out["nom"] = _court(m.get("nom"), 18)
    if forme == "objet":
        out["emoji"] = _court(m.get("emoji") or "📦", 8)
    if forme in ("puce", "serveurs", "objet", "chiffres"):
        out["infos"] = [dict(valeur=_court(i.get("valeur"), 16), texte=_court(i.get("texte"), 40))
                        for i in m.get("infos") or [] if isinstance(i, dict) and (i.get("valeur") or i.get("texte"))][:4 if forme != "chiffres" else 3]
    if forme == "flux":
        for c in ("depuis", "vers"):
            d = m.get(c) or {}
            out[c] = dict(nom=_court(d.get("nom"), 14), emoji=_court(d.get("emoji") or "🏢", 8))
        out.update(quoi=_court(m.get("quoi")), emoji_quoi=_court(m.get("emoji_quoi"), 8), bloque=bool(m.get("bloque")),
                   mot_bloque=_court(m.get("mot_bloque") or "BLOQUÉ", 12).upper())
    if forme == "bourse":
        v = _court(m.get("variation"), 12).replace(".", ",")
        out.update(variation=v if re.match(r"^[+−-]", v) else ("+" + v), texte=_court(m.get("texte"), 60))
    if forme == "liste":
        # (06/12, Nvidia r6 : trois CRITIQUES de sénateurs cochées en vert ✓) : une coche ✓ / ✗ seulement pour une liste
        # qui JUGE (vrai / faux, autorisé / interdit, tenu / pas tenu) ; sinon des points numérotés neutres
        juge = bool(VERDICT.search(" ".join([str(m.get("titre") or "")] + [str(p.get("texte") or "") for p in m.get("points") or [] if isinstance(p, dict)])))
        out["points"] = [dict(texte=_court(p.get("texte"), 40), ok=(p.get("ok") is not False) if juge else None)
                         for p in m.get("points") or [] if isinstance(p, dict) and p.get("texte")][:4]
    return out


VERDICT = re.compile(r"\b(?:vrai|faux|oui|non|autoris|interdit|permis|tenue?s?|r[ée]ussi|[ée]chou|respect|promesses?|"
                     r"pour|contre|avantages?|inconv[ée]nients?|mythes?|r[ée]alit[ée])\b", re.I)


# ---------------------------------------------------------------- secours sans IA : d'après les mots du texte
PUCE = re.compile(r"\b(puces?|processeurs?|semi-?conducteurs?|GPU|chips?|circuits? int[ée]gr[ée]s?)\b", re.I)
SERVEURS = re.compile(r"\b(centres? de donn[ée]es|data ?centers?|serveurs?|supercalculateurs?|intelligence artificielle|IA)\b")
BOURSE = re.compile(r"\b(actions?|bourse|titre|cours|valorisation|Wall Street|Nasdaq|CAC)\b", re.I)
HAUSSE = re.compile(r"\b(hausse|monte|grimpe|bondit|progresse|gagne|s'envole)", re.I)
BAISSE = re.compile(r"\b(baisse|chute|recule|perd|plonge|d[ée]gringole)", re.I)
VERS = re.compile(r"\b(export\w*|vend\w*|livr\w*|envo\w+|exp[ée]di\w*|transf[ée]r\w*)\b.{0,60}?\b(?:à|au|aux|vers|en)\s+(?:la |le |l')?([A-ZÀ-Ý][\wÀ-ÿ-]+)", re.I)
INTERDIT = re.compile(r"\b(interdi|bloqu|restrei|sanction|embargo|suspend)", re.I)
EMOJI_PAYS = {"chine": "🇨🇳", "russie": "🇷🇺", "etats-unis": "🇺🇸", "france": "🇫🇷", "iran": "🇮🇷", "ukraine": "🇺🇦", "inde": "🇮🇳",
              "japon": "🇯🇵", "taiwan": "🇹🇼", "coree": "🇰🇷", "israel": "🇮🇱", "europe": "🇪🇺", "allemagne": "🇩🇪"}


MOIS = re.compile(r"^\s*(janv|f[ée]v|mars|avr|mai|juin|juil|ao[uû]|sept|oct|nov|d[ée]c)", re.I)
PRIORITE = {"puce": 0, "flux": 1, "bourse": 2, "serveurs": 3, "objet": 4, "liste": 5, "chiffres": 6}


def _valeur(a, b):
    return re.sub(r"\s+", " ", (a + " " + (b or "")).strip())


def secours(script):
    """Animations d'après les mots du texte, les plus parlantes d'abord (puce, flux, bourse…, chiffres en dernier)."""
    ph = [p["ecrit"] for p in script["phrases"]]
    n = len(ph)
    out = []
    nom_sujet = next(iter(_propres(str(script.get("titre") or ""))), "")
    for k in range(1, n - 1):
        t = ph[k]
        nombres = [(a.strip(), b) for a, b in re.findall(r"(\d[\d\s]*(?:[.,]\d+)?)\s*(%|milliards?|millions?|[a-zà-ÿ]{3,})?", t)
                   if not MOIS.match(b or "") and not re.fullmatch(r"(19|20)\d\d", a.strip())]
        pct = re.search(r"([+−-]?\s*\d+(?:[.,]\d+)?)\s*%", t)
        propres = [w for w in _propres(t) if w.lower() not in ("le", "la", "les", "un", "une") and t.find(w) > 0] or _propres(t)
        if BOURSE.search(t) and pct:
            v = pct.group(1).replace(" ", "")
            signe = "−" if (BAISSE.search(t) and not v.startswith("+")) else "+"
            out.append(dict(phrase=k, forme="bourse", titre="EN BOURSE", nom=propres[0] if propres else nom_sujet,
                            variation=(v if v[0] in "+−-" else signe + v) + " %"))
        elif PUCE.search(t):
            modele = re.search(r"\b([A-Z]{1,3}\d{2,4}[A-Z]?|Blackwell|Hopper|Rubin)\b", t)
            out.append(dict(phrase=k, forme="puce", titre="LA PUCE" if not modele else f"LA PUCE {modele.group(1)}",
                            nom=(modele.group(1) if modele else nom_sujet)[:10],
                            infos=[dict(valeur=_valeur(a, b), texte="") for a, b in nombres[:2]]))
        elif VERS.search(t) and propres:
            m = VERS.search(t)
            dest = m.group(2)
            depuis = next((w for w in propres if w != dest), nom_sujet)
            out.append(dict(phrase=k, forme="flux", titre="QUI VEND À QUI", depuis=dict(nom=depuis, emoji=EMOJI_PAYS.get(_plat(depuis), "🏢")),
                            vers=dict(nom=dest, emoji=EMOJI_PAYS.get(_plat(dest), "🌍")), quoi=m.group(1).lower(),
                            bloque=bool(INTERDIT.search(t)), mot_bloque="INTERDIT"))
        elif SERVEURS.search(t):
            out.append(dict(phrase=k, forme="serveurs", titre="LA PUISSANCE DE CALCUL",
                            infos=[dict(valeur=_valeur(a, b), texte="") for a, b in nombres[:2]]))
        elif len(nombres) >= 2:
            out.append(dict(phrase=k, forme="chiffres", titre="LES CHIFFRES",
                            infos=[dict(valeur=_valeur(a, b), texte="") for a, b in nombres][:3]))
    return sorted(out, key=lambda m: (PRIORITE[m["forme"]], m["phrase"]))


def proposer(script, journal=print):
    """Animations proposées par l'IA motion designer (secours : d'après les mots), puis contrôlées."""
    d = script.get("_dossier") or {}
    texte = "\n".join(f"{i}. {p['ecrit']}" for i, p in enumerate(script["phrases"]))
    dossier = "\n".join(f"- {x}" for x in (d.get("points_cles") or d.get("essentiel") or [])[:8]) if isinstance(d, dict) else ""
    brut = []
    try:
        r, qui = ia.demander_json(CONSIGNE, f"SUJET : {script.get('titre', '')}\n\nTEXTE DIT :\n{texte}\n\nDOSSIER :\n{dossier}",
                                  temperature=0.3, max_tokens=1800, journal=lambda *a: None)
        brut = r.get("motions") or []
        journal(f"  🎬 motion design : {len(brut)} animation(s) proposée(s) ({qui})")
    except Exception as e:
        journal(f"  🎬 motion design : IA indisponible ({str(e)[:60]}), animations d'après le texte")
    gardes = valider(brut, script, journal)
    if len(gardes) < 2:                                 # pas assez : le secours complète (toujours contrôlé)
        deja = {g["phrase"] for g in gardes}
        gardes += valider([m for m in secours(script) if all(abs(m["phrase"] - x) > 1 for x in deja)], script, lambda *a: None)
        gardes = sorted(gardes, key=lambda x: x["phrase"])[:MAXI]
    return gardes


def poser(script, motions, journal=print):
    """Chaque animation va sur sa phrase. Renvoie le nombre d'animations posées."""
    anim = script.get("animation") or {}
    scenes = anim.get("scenes") or []
    if not scenes:
        return 0
    n = len(script["phrases"])
    forts = {int(a["phrase"]) for sc in scenes if sc.get("type") == "3d" for a in sc.get("actions") or []
             if a.get("faire") in FORTS and str(a.get("phrase")).isdigit()}
    parle = {int(a["phrase"]) for sc in scenes if sc.get("type") == "3d" for a in sc.get("actions") or []
             if a.get("faire") == "parler" and str(a.get("phrase")).isdigit()}
    poses = 0
    for m in motions:
        k = m["phrase"]
        if k in forts or k >= n - 1 or any(sc.get("type") == "motion" and k in (sc.get("phrases") or []) for sc in scenes):
            continue
        i = next((j for j, sc in enumerate(scenes) if k in (sc.get("phrases") or [])), None)
        if i is None:
            continue
        sc = scenes[i]
        scene = dict({x: v for x, v in m.items() if x != "phrase"}, type="motion", phrases=[k])
        if sc.get("type") in REMPLACABLES and sc.get("phrases") == [k]:
            scenes[i] = scene
        elif sc.get("type") in ("3d", "carte", "photo", "fond", "suite") or (sc.get("type") in REMPLACABLES):
            if k in parle and len(motions) > 1 and sc.get("type") == "3d":
                continue                                # quelqu'un parle dans la 3D à cette phrase : on le laisse voir
            j = i + 1                                   # posée PAR-DESSUS, juste après la scène de sa phrase
            while j < len(scenes) and min(scenes[j].get("phrases") or [n]) <= k and scenes[j].get("type") not in ("3d", "carte"):
                j += 1
            scenes.insert(j, scene)
        else:
            continue                                    # un encadré (fiche, chiffre, citation…) est déjà là
        poses += 1
        journal(f"  🎬 phrase {k + 1} : motion design « {m['forme']} » — {m.get('titre') or ''}")
    return poses


def appliquer(script, journal=print):
    if not (script.get("animation") or {}).get("scenes"):
        return 0
    return poser(script, proposer(script, journal), journal)
