"""RÉPARATION AUTOMATIQUE de tout problème GRAVE (05/12, exigence de l'auteur après la vidéo Nvidia : « s'il y a un problème
grave, ça aurait dû être réparé sans que je vienne te le dire ! Ça ne doit plus jamais arriver »).

Avant : le rédacteur en chef (dernier regard de l'IA) trouvait une phrase hors sujet, la notait « grave »… et la vidéo partait
au rangement telle quelle. Les règles et l'examen de l'histoire faisaient 2 tours puis abandonnaient.

Maintenant, après le dernier contrôle, étape « réparation » (principal.py) :
  1. chaque problème grave ouvert est traduit en réparation PRÉCISE (`a_reparer`) :
     - le rédacteur en chef donne le NUMÉRO de la phrase fautive et la nature du défaut (texte / image) ;
     - un problème des règles ou de l'histoire est rattaché à sa phrase (uid) quand il en a une ;
  2. texte faux / hors sujet / absurde → la phrase est RÉÉCRITE avec les seuls faits des articles (`corriger_phrase`, contrôlée :
     nombres et noms propres présents dans les articles, une seule vraie phrase) ; impossible → la phrase est RETIRÉE
     (`commun.retirer_phrase`) sauf si elle porte un fait du récit ;
     image fautive (3D) → plan large puis actions de la phrase retirées (`controle.corriger_anime`, sous la garde de l'histoire) ;
     image fautive en motion design → planche de la phrase refaite (`explication.refaire_planches`) ; une phrase réécrite
     a toujours sa planche refaite ; une phrase réécrite qui REDIT un fait déjà dit est refusée (`redite`) → phrase retirée ;
  3. voix des phrases changées refaite, vidéo remontée, puis TOUT est revérifié (règles, histoire, rédacteur en chef) ;
     3 tours au plus ;
  4. s'il reste un défaut grave : la vidéo est REFAITE TOUT DE SUITE en corrigeant (`relancer`, creer.yml « refaire »,
     3 versions au plus), sans attendre la nuit ni l'auteur.
"""
import re
import subprocess

from . import commun, controle, ia, protection

TOURS = 3
# (11/12, « moins de couches ») UNE seule correction automatique : au-delà, la vidéo attend l'auteur (« à vérifier ») au
# lieu d'être refaite 3 ou 4 fois (vidéos refaites jusqu'à 11 fois du 04 au 11/12)
VERSIONS_MAX = 1

CONSIGNE_CORRIGER = """Une phrase d'une vidéo TikTok d'actualité a un défaut GRAVE (fait faux, hors sujet, absurde…). Réécris-la
en UNE phrase simple et vraie, sur le MÊME sujet que la vidéo, avec SEULEMENT des faits présents dans les extraits d'articles
donnés (nombres en chiffres, tutoiement si tu t'adresses au spectateur). La phrase doit apporter un fait NOUVEAU : jamais un
fait déjà dit dans une autre phrase du texte de la vidéo (même avec d'autres mots : « admet la contrebande » = « reconnaît que
des puces ont été détournées »). Si les articles ne permettent pas d'écrire une phrase juste et nouvelle à cet endroit,
réponds "ecrit": "" (la phrase sera simplement retirée, c'est très bien).
Réponds uniquement en JSON : {"ecrit": "...", "fait_nouveau": "le fait que cette phrase est seule à dire"}"""

CONSIGNE_REDITE = """Voici le texte d'une vidéo d'actualité (phrases numérotées) et une phrase CANDIDATE. La candidate dit-elle
un fait NOUVEAU, absent de toutes les autres phrases ? Une reformulation (autres mots, même fait) n'est PAS nouvelle.
Réponds uniquement en JSON : {"nouveau": true|false, "deja_dit_phrase": numéro ou null}"""


def _racines(t):
    return {w[:5] for w in re.findall(r"[a-zà-ÿ0-9]+", (t or "").lower()) if len(w) >= 4}


def redite(nouveau, script, i, journal=print):
    """(Nvidia r4 du 05/12 : la réparation a remplacé 2 phrases par « Jensen Huang a reconnu… » : le même aveu dit 3 fois)
    Vrai si la phrase proposée pour la place i redit un fait d'une autre phrase de la vidéo : mots déjà dits (60 % des
    racines), puis jugement d'une grande IA."""
    autres = [p["ecrit"] for k, p in enumerate(script["phrases"]) if k != i]
    a = _racines(nouveau)
    if a and len(a & _racines(" ".join(autres))) / len(a) >= 0.6:
        return True
    for x in autres:                                       # une phrase précise redite (même courte, 4 mots pleins au moins)
        b = _racines(x)
        if len(a) >= 4 and len(b) >= 4 and len(a & b) / min(len(a), len(b)) >= 0.6:
            return True
    try:
        texte = "\n".join(f"{k}. {x}" for k, x in enumerate(autres)) + f"\n\nCANDIDATE : {nouveau}"
        d, _ = ia.demander_json(CONSIGNE_REDITE, texte, temperature=0.0, max_tokens=300, journal=lambda *a: None, grand=True)
        return d.get("nouveau") is False
    except Exception:
        return False

TEXTE = re.compile(r"fait|faux|fausse|erron|absurde|hors.sujet|sans rapport|n'a rien à voir|contradi|incoh[ée]ren.*texte|"
                   r"date|chiffre|nombre|introuvable|invent|phrase|texte|répét|redit|tutoie|vous", re.I)


def _index(script, uid):
    return next((i for i, p in enumerate(script["phrases"]) if p.get("uid") == uid), None)


def a_reparer(script, B):
    """Réparations à faire pour les problèmes GRAVES ouverts : [(nature "texte" | "image", n° de phrase ou None, raison)]."""
    n = len(script["phrases"])
    out = []
    for l in B.restants("grave"):
        details = l.get("details") or []
        if details:                                       # rédacteur en chef : phrase et nature données par l'IA
            for d in details:
                k = d.get("phrase")
                k = int(k) if isinstance(k, (int, float)) or str(k).isdigit() else None
                if k is not None and not 0 <= k < n:
                    k = None
                nature = "image" if str(d.get("nature")) == "image" else "texte"
                out.append((nature, k, str(d.get("explication") or l["probleme"])[:160]))
            continue
        k = _index(script, l.get("ecran")) if l.get("ecran") is not None else None
        if k is None:
            m = re.search(r"[ée]cran (\d+)", l["probleme"])
            k = int(m.group(1)) - 1 if m and 0 < int(m.group(1)) <= n else None
        if l["niveau"] in ("histoire",) and k is None:
            continue                                      # l'histoire se répare par les corrections de la scène (garde)
        nature = "texte" if (l["niveau"] in ("texte", "regles") or TEXTE.search(l["probleme"])) else "image"
        out.append((nature, k, l["probleme"][:160]))
    vus, uniques = set(), []
    for x in out:
        if (x[0], x[1]) not in vus:
            vus.add((x[0], x[1])); uniques.append(x)
    return uniques


def _articles_texte(articles):
    return " ".join((a.get("texte") or a.get("resume") or "") + " " + (a.get("titre") or "") for a in articles or [])


def phrase_sure(nouveau, articles, avant=""):
    """Une phrase réécrite n'est gardée que si c'est une vraie phrase dont les nombres et les noms propres sont dans les
    articles (ou déjà dans l'ancienne phrase pour les noms)."""
    if not nouveau or controle.phrase_absurde(nouveau) or len(re.findall(r"[.!?](?:\s|$)", nouveau.strip())) > 1:
        return False
    src = _articles_texte(articles)
    bas = src.lower()
    for nb in re.findall(r"\d+(?:[.,]\d+)?", nouveau):
        if nb.replace(",", ".") not in src.replace(",", ".") and nb not in src.replace(" ", ""):
            return False
    for nom in re.findall(r"(?<![.!?]\s)(?<!^)\b[A-ZÀ-Ý][a-zà-ÿ]{2,}", nouveau.strip()):
        if nom.lower() not in bas and nom not in avant:
            return False
    from . import defauts                               # (06/12) D : aucun mot qui n'existe pas
    return defauts.retouche_sure(avant or "", nouveau, articles) if avant else not defauts.mots_inconnus(nouveau, articles)


def corriger_phrase(script, i, raison, articles, journal=print, exclure=()):
    from . import regles
    p = script["phrases"][i]
    video = "\n".join(f"{k}. {q['ecrit']}" for k, q in enumerate(script["phrases"]) if k != i)
    texte = (f"SUJET : {script.get('titre', '')}\nPHRASE FAUTIVE (n° {i}) : {p['ecrit']}\nDÉFAUT : {raison}\n"
             f"PHRASE D'AVANT : {script['phrases'][i - 1]['ecrit'] if i else ''}\n"
             f"LES AUTRES PHRASES DE LA VIDÉO (à ne jamais redire) :\n{video}\n"
             f"ARTICLES : {regles._contexte(articles, p['ecrit'] + ' ' + script.get('titre', ''), 2500)}")
    from . import recit
    niche = recit.est_niche(script.get("format"))
    consigne = CONSIGNE_CORRIGER
    if niche:   # (12/12, Mongols) : la phrase réparée garde l'ordre des faits et ne cite jamais ses sources
        consigne += ("\nVIDÉO D'HISTOIRE / « ET SI » : la phrase reste à SA place dans l'ordre des dates (jamais une année "
                     "plus ancienne que la phrase d'avant), une seule information, un verbe conjugué, jamais « Wikipédia "
                     "rappelle / selon les sources ».")
    try:
        # niches : seulement les GRANDS modèles (la 1re vidéo des Mongols a été abîmée par de petites réécritures)
        d, qui = ia.demander_json(consigne, texte, temperature=0.2, exclure=exclure, journal=lambda *a: None,
                                  grand=niche, seulement_grands=niche)
    except Exception:
        return ""
    nouveau = str(d.get("ecrit") or "").strip()
    if not phrase_sure(nouveau, articles, p["ecrit"]):
        return ""
    if niche and not _chronologie_sure(script, i, nouveau):
        journal(f"  🔧 phrase proposée refusée : elle casse l'ordre des faits ou une règle du récit (« {nouveau[:70]} »)")
        return ""
    if redite(nouveau, script, i, journal):
        journal(f"  🔧 phrase proposée refusée : elle redit un fait déjà dit (« {nouveau[:70]} »)")
        return ""
    return nouveau


def _chronologie_sure(script, i, nouveau):
    """La phrase réécrite n'ajoute aucun défaut grave du récit (année qui recule, phrase sans verbe, source citée…)."""
    import copy
    from . import chronologie as CH
    essai = copy.deepcopy({k: v for k, v in script.items() if k in ("phrases", "format", "accroche", "_dates_fausses")})
    essai["phrases"][i] = dict(essai["phrases"][i], ecrit=nouveau, annee=None)
    def graves(sc):
        return {(f["code"], f["phrase"]) for f in CH.problemes(sc, [], sc.get("format")) if f["grave"]}
    return not (graves(essai) - graves(script))


def appliquer(script, reparations, articles, tour, journal=print):
    """Répare. Renvoie (phrases dont le texte a changé, la scène 3D a-t-elle changé, une phrase a-t-elle été retirée)."""
    from . import coherence, regles
    textes, scene, retiree = set(), False, False
    ph = script["phrases"]
    from . import explication
    motion = (script.get("animation") or {}).get("style") == "explication"
    for nature, k, raison in reparations:
        if retiree:
            break                                          # indices décalés : le tour suivant recalcule tout
        if nature == "image" and k is not None and motion:
            # (Nvidia r4 du 05/12 : planche « DONALD » jamais réparée, la réparation ne savait corriger que la 3D) :
            # la planche de motion design de la phrase est refaite d'après son texte
            scene |= explication.refaire_planches(script, {k}, journal)
            continue
        if nature == "image" and k is not None and script.get("animation"):
            scene |= bool(coherence.garde(script, f"réparation de l'image de la phrase {k + 1}", lambda k=k, raison=raison:
                                          controle.corriger_anime(script, {k: (raison, "anime")}, tour, journal), journal))
            continue
        if k is None:
            if nature == "texte":                          # défaut de texte sans phrase : la phrase hors sujet est cherchée
                hs = regles.hors_sujet(ph, articles, script) if articles else []
                if hs:
                    k = hs[0]
            if k is None:
                journal(f"  🔧 « {raison[:80]} » : aucune phrase précise, revérification complète")
                continue
        nouveau = corriger_phrase(script, k, raison, articles, journal) if articles else ""
        if nouveau and nouveau != ph[k]["ecrit"]:
            journal(f"  🔧 phrase {k + 1} corrigée : « {ph[k]['ecrit'][:70]} » → « {nouveau[:70]} »")
            regles._changer(ph[k], nouveau)
            textes.add(k)
            if motion:                                     # la planche suit le nouveau texte (jamais l'ancienne image)
                scene |= explication.refaire_planches(script, {k}, journal)
        elif 0 < k < len(ph) - 1 and (not coherence.phrase_essentielle(ph[k]["ecrit"]) or tour >= 1) \
                and protection.peut_retirer(script, k, "chef", raison, articles, journal):
            journal(f"  🔧 phrase {k + 1} retirée ({raison[:60]}) : « {ph[k]['ecrit'][:70]} »")
            commun.retirer_phrase(script, k)
            retiree = True
        else:
            journal(f"  🔧 phrase {k + 1} : aucune correction sûre trouvée ({raison[:60]})")
    return textes, scene, retiree


def fermer_pour_reverifier(B):
    """Avant de tout revérifier : les problèmes des règles et de l'histoire sont clos (ils se rouvrent s'ils sont toujours là)."""
    for l in B.ouverts():
        if l["niveau"] in ("regles", "histoire") or l.get("ecran") == "redacteur_en_chef":
            l.update(corrige=True, solution="réparé automatiquement")


def version(vid):
    m = re.search(r"-r(\d+)$", vid or "")
    return int(m.group(1)) if m else 0


def relancer(v, journal=print):
    """Il reste un défaut grave après les réparations : la vidéo est REFAITE TOUT DE SUITE (sans attendre la nuit)."""
    from . import depot
    graves = [l["probleme"] for l in (v.get("controles") or {}).get("lignes") or [] if not l.get("corrige") and l.get("gravite") == "grave"]
    if not graves or v.get("essai") or not depot.en_ligne():
        return False
    if commun.reglages()["video"].get("rapide", True):     # (13/12) mode rapide : signalé, jamais refait tout seul
        journal("  ⏩ mode rapide : défaut grave signalé, la vidéo n'est pas refaite toute seule")
        return False
    if version(v["id"]) >= VERSIONS_MAX:
        commun.noter(f"🚨 « {v['titre']} » : défaut grave toujours là après {VERSIONS_MAX} versions refaites seules — "
                     f"{graves[0][:120]}", "erreur")
        return False
    remarque = "Réparation automatique d'un défaut grave : " + " ; ".join(g[:90] for g in graves[:3])
    r = subprocess.run(["gh", "workflow", "run", "creer.yml", "-f", f"refaire={v['id']}", "-f", "etape=auto",
                        "-f", f"remarque={remarque[:400]}", "-f", "origine=reparation"], capture_output=True, text=True)
    journal(f"  🔧 défaut grave restant : la vidéo est refaite tout de suite ({remarque[:120]})" if r.returncode == 0 else
            f"  réparation non lancée ({r.stderr[-120:]}) : la santé du robot la refera cette nuit")
    return r.returncode == 0
