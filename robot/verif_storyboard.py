"""(20/12, porte 2 — demande de l'auteur : « plus jamais ce genre d'erreur ») Le story-board est contrôlé et réparé SANS IA
juste avant le dessin, pour TOUTES les vidéos dessinées (cartes de l'Histoire, motion design des « Et si », 3D).

Vu sur les vidéos refaites du 19/12 (Chute de Rome, Yellowstone, Rome empire) :
- images décalées d'une phrase sur la voix (des phrases ajoutées APRÈS la réalisation : la carte de la question au milieu) ;
- la carte de la question posée sur un FAIT (« L'Empire d'Occident s'effondre en 476 » sous « Selon toi… ? ») ;
- des scènes qui visent des phrases qui n'existent plus.

Règles (chacune réparée à coup sûr, sinon la vidéo est « à vérifier ») :
1. une scène ne vise que des phrases qui existent ; une scène vide est retirée ;
2. cartes de l'Histoire et motion design : chaque phrase (sauf la question) a son décor ; une phrase oubliée rejoint le
   décor de la phrase d'avant (la même image continue) ;
3. la carte de la question ne couvre QUE la dernière phrase, et seulement si elle pose vraiment la question ;
4. en motion design, les planches ne débordent pas sur la question (la carte de l'Histoire, elle, reste derrière) ;
5. les décors de base se suivent dans l'ordre des phrases.
"""
import re

BASES = ("carte", "3d", "photo", "fond", "explication", "plongee")


def _base(sc):
    return sc.get("type") in BASES


def _est_question(p):
    return "?" in str((p or {}).get("ecrit") or "")


def problemes(anim, script):
    """Liste de textes (vide = story-board juste)."""
    ph = script.get("phrases") or []
    n = len(ph)
    out = []
    scenes = (anim or {}).get("scenes") or []
    if not n or not scenes:
        return out
    couvertes = set()
    for k, sc in enumerate(scenes):
        idx = sc.get("phrases")
        if not isinstance(idx, list):
            continue
        hors = [i for i in idx if not isinstance(i, int) or i < 0 or i >= n]
        if hors:
            out.append(f"scène {k + 1} ({sc.get('type')}) : phrase(s) {hors} qui n'existent pas")
        if _base(sc):
            couvertes |= {i for i in idx if isinstance(i, int)}
        if sc.get("type") == "question":
            if [i for i in idx if isinstance(i, int)] != [n - 1]:
                out.append(f"la carte de la question couvre les phrases {idx} au lieu de la dernière seule ({n - 1})")
            if not _est_question(ph[-1]):
                out.append(f"la carte de la question est posée sur un fait : « {str(ph[-1].get('ecrit'))[:60]} »")
    question = n - 1 if _est_question(ph[-1]) and any(sc.get("type") == "question" for sc in scenes) else None
    # la 3D pose elle-même une carte sous un encadré sans décor (realisateur.pour_rendu, « implicite ») : seuls les styles à
    # décor continu (cartes de l'Histoire, motion design) exigent un décor pour chaque phrase
    continu = (anim or {}).get("style") in ("histoire", "explication")
    manquantes = [i for i in range(n) if i not in couvertes and i != question] if continu else []
    if manquantes:
        out.append(f"phrase(s) {[i + 1 for i in manquantes]} sans image de fond")
    if question is not None and (anim or {}).get("style") == "explication":
        for k, sc in enumerate(scenes):
            if _base(sc) and question in (sc.get("phrases") or []) and len(sc["phrases"]) > 1:
                out.append(f"scène {k + 1} ({sc.get('type')}) déborde sur la question")
    premiers = [min(sc["phrases"]) for sc in scenes if _base(sc) and sc.get("phrases") and not sc.get("accroche")
                and all(isinstance(i, int) for i in sc["phrases"])]
    if any(b < a for a, b in zip(premiers, premiers[1:])) and (anim or {}).get("style") == "explication":
        out.append("décors de base dans le désordre")
    return out


def reparer(anim, script, journal=print):
    """Répare ce qui peut l'être sans rien inventer ; renvoie les problèmes qui restent."""
    ph = script.get("phrases") or []
    n = len(ph)
    if not anim or not n or not anim.get("scenes"):
        return []
    avant = problemes(anim, script)
    if not avant:
        return []
    scenes = anim["scenes"]
    for sc in scenes:                                    # 1. phrases qui n'existent pas
        if isinstance(sc.get("phrases"), list):
            sc["phrases"] = sorted({i for i in sc["phrases"] if isinstance(i, int) and 0 <= i < n})
    scenes[:] = [sc for sc in scenes if not isinstance(sc.get("phrases"), list) or sc["phrases"]]
    q = n - 1 if _est_question(ph[-1]) else None
    for sc in scenes:                                    # 3. la question ne couvre que la question
        if sc.get("type") == "question":
            sc["phrases"] = [q] if q is not None else []
            if q is not None:
                sc["texte"] = sc.get("texte") or ph[-1].get("ecrit")
                if "question" in sc:
                    sc["question"] = ph[-1].get("ecrit")
    scenes[:] = [sc for sc in scenes if not (sc.get("type") == "question" and not sc.get("phrases"))]
    if q is not None and not any(sc.get("type") == "question" for sc in scenes):
        scenes.append(dict(type="question", phrases=[q], texte=ph[-1].get("ecrit")))
    if anim.get("style") == "explication" and q is not None:   # 4. les planches ne débordent pas sur la question
        for sc in scenes:
            if _base(sc) and q in sc.get("phrases", []) and len(sc["phrases"]) > 1:
                sc["phrases"] = [i for i in sc["phrases"] if i != q]
    couvertes = {i for sc in scenes if _base(sc) for i in sc.get("phrases") or []}
    for i in (range(n) if anim.get("style") in ("histoire", "explication") else []):   # 2. phrase sans décor : celui d'avant
        if i in couvertes or (i == q and any(sc.get("type") == "question" for sc in scenes)):
            continue
        hote = None
        for sc in scenes:
            if _base(sc) and sc.get("phrases") and max(sc["phrases"]) < i and (hote is None or max(sc["phrases"]) > max(hote["phrases"])):
                hote = sc
        if hote is None:
            hote = next((sc for sc in scenes if _base(sc) and sc.get("phrases")), None)
        if hote is not None:
            hote["phrases"] = sorted(set(hote["phrases"]) | {i})
            couvertes.add(i)
    reste = problemes(anim, script)
    for x in avant:
        if x not in reste:
            journal(f"  🧩 story-board réparé : {x}")
    for x in reste:
        journal(f"  🧩 story-board : {x} (non réparé)")
    return reste


def nombres_affiches_non_dits(anim, script):
    """Nombres écrits par une planche, absents de TOUTES les phrases qu'elle couvre (contrôle, pour les règles)."""
    ph = script.get("phrases") or []
    out = []
    for sc in (anim or {}).get("scenes") or []:
        for pl in sc.get("planches") or []:
            if not isinstance(pl, dict):
                continue
            idx = [i for i in pl.get("phrases") or sc.get("phrases") or [] if isinstance(i, int) and i < len(ph)]
            dit = " ".join(str(ph[i].get("ecrit") or "") for i in idx)
            dits = {re.sub(r"\D", "", x) for x in re.findall(r"\d[\d  .,]*", dit)}
            for k in ("chiffre", "valeur", "nombre"):
                v = str(pl.get(k) or "")
                chiffres = re.sub(r"\D", "", v)
                if chiffres and len(chiffres) >= 2 and chiffres not in dits and not any(chiffres in d for d in dits):
                    out.append(f"planche « {str(pl.get('titre') or pl.get('forme') or '')[:30]} » : {v} jamais dit")
    return out
