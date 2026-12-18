"""(06/12) RÈGLE PRINCIPALE de l'auteur, pour la reconstitution 3D COMME pour le motion design :
« tout ce qui est dit doit être reconstruit en 3D ou doit être fait en motion design ».

Vidéo Nvidia r9 (100/100) : 7 planches pour 68 s, figées 10 à 15 s chacune ; la contrebande vers la Chine, les 11 heures,
Alice Huang et l'agence d'espionnage, les 53 millions de dollars, la menace d'assignation… n'étaient JAMAIS montrés.
  - `non_montrees(script)` : les phrases dont rien de PROPRE n'apparaît à l'écran (ni geste, ni objet, ni étiquette dans la
    3D ; ni planche qui montre un nombre, un nom ou un mot fort de la phrase en motion design) ;
  - `montrer(script, ks)` : motion design → la planche de la phrase est refaite (planche sûre qui la montre) ; 3D → une
    petite animation de coin (motion design) qui montre la phrase est posée sur la scène qui continue derrière ;
  - `ecrans_figes(video, script)` : sur la vidéo FINIE, un passage où l'image ne bouge presque plus pendant 4 s ou plus
    (mesuré dans la zone de l'action, sans le titre ni les sous-titres) ; `relancer` y ajoute une nouvelle planche (motion
    design) ou une animation de coin (3D) au milieu de la phrase.
Contrôlé par la règle « non_montre » et la règle « ecran_fige » (regles.py) : graves, réparées, sinon jamais publiée."""
import re
import subprocess

from . import explication as EX
from . import motion as MO

BASES = ("carte", "3d", "photo", "fond", "suite", "question", "explication")
GESTES_VIDES = ("disparaitre",)
FIGE_S = 4.0                         # un écran qui ne bouge presque plus pendant 4 s = figé
SEUIL = {"explication": 3.0, "3d": 1.0}   # écart moyen d'une image à l'autre (1 s) sous lequel l'écran est « figé »
# (mesuré sur la Nvidia r9 : planche figée 1,4 à 2,0 ; planche qui s'anime ou change 4 à 60)


def _chaines(x):
    """Tous les textes d'une scène (récursif)."""
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        return [s for k, v in x.items() if k not in ("type", "forme", "style", "couleur", "bulle", "decor", "moment")
                for s in _chaines(v)]
    if isinstance(x, list):
        return [s for v in x for s in _chaines(v)]
    return []


def _montre_textes(textes, phrase):
    return EX.montre({"forme": "objet", "titre": " ".join(textes)}, phrase)


def _phrase_de(x):
    return int(x["phrase"]) if isinstance(x, dict) and str(x.get("phrase")).lstrip("-").isdigit() else None


def non_montrees(script):
    """Numéros des phrases (sauf la question) dont rien de propre n'est montré à l'écran."""
    anim = script.get("animation")
    ph = script.get("phrases") or []
    n = len(ph)
    if not isinstance(anim, dict) or n < 2:
        return []
    out = []
    if anim.get("style") == "histoire":                 # (12/12) carte de l'Histoire : chaque phrase a sa carte animée
        vues = {k for sc in anim.get("scenes") or [] if (sc.get("type") == "carte"
                and (sc.get("formes") or sc.get("points") or sc.get("fleches") or sc.get("pays")))
                or (sc.get("type") == "plongee" and sc.get("plan")) for k in sc.get("phrases") or []}
        # (13/12, Mongols : 7 phrases jugées « rien de montré » alors qu'elles avaient leur plongée 3D → 1 h 40 de réparation)
        return [k for k in range(n - 1) if k not in vues]
    if anim.get("style") == "explication":
        sc = next((x for x in anim.get("scenes") or [] if x.get("type") == "explication"), None)
        par = {}
        for pl in (sc or {}).get("planches") or []:
            for k in pl.get("phrases") or []:
                par.setdefault(k, []).append(pl)
        for k in range(n - 1):
            if not any(EX.montre(pl, ph[k].get("ecrit") or "") for pl in par.get(k, [])):
                out.append(k)
        return out
    scenes = anim.get("scenes") or []
    for k in range(n - 1):
        t = ph[k].get("ecrit") or ""
        vu = False
        for sc in scenes:
            ks = sc.get("phrases") or []
            if sc.get("type") == "3d":
                gestes = [a for a in sc.get("actions") or [] if _phrase_de(a) == k and a.get("faire") not in GESTES_VIDES]
                marques = [e for e in (sc.get("etiquettes") or []) + (sc.get("reperes") or []) if _phrase_de(e) == k]
                if gestes or any(_montre_textes(_chaines(e), t) for e in marques):
                    vu = True
                elif k in ks and sc.get("accroche") and sc.get("actions"):
                    vu = True
            elif k in ks and sc.get("type") not in BASES:
                if _montre_textes(_chaines(sc), t) or sc.get("type") in ("echelle", "avant_apres", "courbe", "satellite"):
                    vu = True
            elif k in ks and sc.get("type") in ("carte", "photo") and _montre_textes(_chaines(sc), t):
                vu = True
            if vu:
                break
        if not vu:
            out.append(k)
    return out


def _coin(pl, k, phrase=""):
    """Une planche du motion design plein écran → une petite animation de coin (formes de motion.js)."""
    f = pl.get("forme")
    if f in MO.FORMES:
        m = {x: v for x, v in pl.items() if x not in ("phrases", "a", "duree", "chapitre")}
    elif f == "argent":
        m = dict(forme="chiffres", titre=pl.get("nom") or "", infos=[dict(valeur=pl.get("valeur"), texte=pl.get("texte") or "")])
    elif f == "duree":
        m = dict(forme="chiffres", titre=pl.get("nom") or "", infos=[dict(valeur=pl.get("valeur"), texte=pl.get("texte") or "")])
    elif f == "trajet":
        m = dict(forme="flux", titre=pl.get("tampon") or "", depuis=pl.get("depuis") or {"nom": ""}, vers=pl.get("vers") or {"nom": ""},
                 quoi=pl.get("quoi") or "", bloque=False)
    elif f == "reseau" and len(pl.get("noeuds") or []) >= 2:
        l = (pl.get("liens") or [{}])[0]
        m = dict(forme="flux", titre=(l.get("texte") or "").upper(), depuis=dict(nom=pl["noeuds"][l.get("de", 0)]["nom"], emoji="👤"),
                 vers=dict(nom=pl["noeuds"][l.get("a", 1)]["nom"], emoji="👤"), quoi="", bloque=False)
    elif f in ("personne", "audition"):
        qui = pl.get("nom") or pl.get("orateur") or (pl.get("temoin") or {}).get("nom") or ""
        dit = (pl.get("points") or [""])[0] or pl.get("propos") or pl.get("citation") or pl.get("role") or ""
        from .affichage import couper_au_mot           # (06/12, Fort Hood : « propose d'abord de diffu ») au mot entier
        m = dict(forme="objet", emoji=pl.get("emoji") or "🗣️", nom=qui, titre=couper_au_mot(str(dit), 24), infos=[])
    elif f == "document":
        m = dict(forme="objet", emoji=pl.get("emoji") or "📄", nom=pl.get("titre") or "", titre=pl.get("tampon") or "", infos=[])
    elif f == "lieu":
        m = dict(forme="objet", emoji=pl.get("emoji") or "📍", nom=pl.get("titre") or "",
                 infos=[dict(valeur=c.get("grand"), texte=c.get("petit") or "") for c in pl.get("cartes") or []][:2])
    else:                                           # mots forts, chronologie, contraste, duel…
        # (06/12, Fort Hood : « NOVEMBRE PÉNÈTRE », « PEINE NATURE », 📌 trois fois) : un groupe de mots qui SE SUIVENT dans la
        # phrase, et le pictogramme de la phrase (aucun plutôt qu'une punaise passe-partout)
        from .liste_controle import groupe_contigu, GENERIQUES
        mots = pl.get("mots") or [x for x in EX._textes(pl)][:2]
        titre = groupe_contigu(phrase) if phrase else " ".join(mots)
        emoji = pl.get("emoji") if pl.get("emoji") not in GENERIQUES else ""
        from .affichage import couper_au_mot
        m = dict(forme="objet", emoji=emoji or "", nom="", titre=couper_au_mot(titre, 28), infos=[])
    m["phrase"] = k
    return m


def montrer(script, ks, journal=print):
    """Montre les phrases `ks` : planche refaite (motion design plein écran) ou animation de coin posée sur la 3D. Renvoie
    le nombre de phrases traitées."""
    ks = sorted({int(k) for k in ks})
    anim = script.get("animation")
    if not ks or not isinstance(anim, dict) or anim.get("style") == "histoire":
        return 0
    if anim.get("style") == "explication":
        return len(ks) if EX.refaire_planches(script, ks, journal) else 0
    sures = {pl["phrases"][0]: pl for pl in EX.secours(script)}
    ph = [p.get("ecrit") or "" for p in script.get("phrases") or []]
    motions = [_coin(sures[k], k, ph[k] if k < len(ph) else "") for k in ks if k in sures]
    poses = MO.poser(script, motions, lambda *a: None)
    for m in motions:
        journal(f"  👁️ phrase {m['phrase'] + 1} : rien ne la montrait, animation « {m['forme']} » posée (« {m.get('titre') or m.get('nom') or ''} »)")
    return poses


# ---------------------------------------------------------------- écrans figés sur la vidéo finie
def mesures(video, ips=2):
    """Écart moyen entre chaque image et celle d'1 s avant, dans la zone de l'action (y 430 à 1230). [(seconde, écart)]."""
    import numpy as np
    w, h = 135, 100
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={ips},crop=1080:800:0:430,scale={w}:{h},format=gray",
                        "-f", "rawvideo", "-"], capture_output=True, timeout=600)
    f = np.frombuffer(r.stdout, np.uint8)
    if not f.size:
        return []
    f = f[: f.size // (w * h) * (w * h)].reshape(-1, h, w).astype(float)
    return [(i / ips, float(np.abs(f[i] - f[i - ips]).mean())) for i in range(ips, len(f))]


def passages_figes(ecarts, seuil, fin=None, duree=FIGE_S):
    """[(début, fin)] des passages où l'écart reste sous le seuil pendant `duree` secondes ou plus."""
    out, debut = [], None
    for t, e in list(ecarts) + [(float("inf"), float("inf"))]:
        if fin is not None and t > fin:
            e = float("inf")
        if e < seuil and debut is None:
            debut = t - 1.0                         # l'écart compare à l'image d'1 s avant
        elif e >= seuil and debut is not None:
            if min(t, fin or t) - debut >= duree:
                out.append((round(debut, 1), round(min(t, fin or t), 1)))
            debut = None
    return out


def ecrans_figes(video, script, journal=print):
    """Phrases (sauf la question) pendant lesquelles l'écran reste figé 4 s ou plus. [(phrase, début, fin)]."""
    from .montage import debuts_et_total
    ph = script.get("phrases") or []
    if len(ph) < 2 or not all("duree" in p for p in ph):
        return []
    # (12/12, Mongols) une carte d'histoire bouge lentement (zoom, empire qui grandit) : la mesure la croyait figée, la
    # réparation retirait une phrase et redessinait toute la vidéo (25 min). Le rythme y est déjà garanti par
    # histoire.rythmer (quelque chose change toutes les 9 s au plus).
    if (script.get("animation") or {}).get("style") == "histoire":
        return []
    style = "explication" if (script.get("animation") or {}).get("style") == "explication" else "3d"
    try:
        ecarts = mesures(video)
    except Exception as e:
        journal(f"  ⚠️ écrans figés : mesure impossible ({str(e)[:60]})")
        return []
    debuts, _ = debuts_et_total(ph)
    out = []
    for a, b in passages_figes(ecarts, SEUIL[style], fin=debuts[-1]):
        milieu = (a + b) / 2
        k = max(i for i, d in enumerate(debuts) if d <= milieu)
        if k < len(ph) - 1:
            out.append((k, a, b))
    return out


def relancer(script, ks, journal=print):
    """Écran figé pendant les phrases `ks` : une nouvelle image au milieu de la phrase (planche de plus en motion design,
    animation de coin en 3D). Renvoie le nombre de phrases relancées."""
    anim = script.get("animation")
    if not isinstance(anim, dict):
        return 0
    ks = sorted({int(k) for k in ks})
    if anim.get("style") == "histoire":
        return 0
    if anim.get("style") != "explication":
        return montrer(script, ks, journal)
    sc = next((x for x in anim.get("scenes") or [] if x.get("type") == "explication"), None)
    if sc is None:
        return 0
    ph = script["phrases"]
    faites = 0
    longues = [k for k in ks if any(k in (pl.get("phrases") or []) and len(pl.get("phrases") or []) > 1 for pl in sc.get("planches") or [])]
    if longues:                                     # une planche de 2 phrases : chaque phrase reçoit la sienne
        faites += len(longues) if EX.refaire_planches(script, longues, journal) else 0
    for k in [k for k in ks if k not in longues]:
        les_siennes = [pl for pl in sc["planches"] if pl.get("phrases") == [k]]
        if len(les_siennes) >= 3:
            continue
        deja = {m for pl in les_siennes for m in pl.get("mots") or []}
        t = ph[k].get("ecrit") or ""
        nouv = EX.planche_mot(t)
        nouv["mots"] = [m for m in EX.mots_forts_communs(t) if m.upper() not in deja][:2] or nouv["mots"]
        nouv = EX._nettoyer(nouv, "mot")
        nouv.update(phrases=[k], chapitre=(les_siennes[-1] if les_siennes else {}).get("chapitre", ""))
        i = max(i for i, pl in enumerate(sc["planches"]) if (pl.get("phrases") or [-1])[0] <= k)
        sc["planches"].insert(i + 1, nouv)
        faites += 1
        journal(f"  👁️ phrase {k + 1} : écran figé, une 2e image au milieu de la phrase ({', '.join(nouv['mots'])})")
    return faites
