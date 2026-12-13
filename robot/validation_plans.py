"""STORY-BOARD À VALIDER PAR L'AUTEUR AVANT LE DESSIN (13/12, demande de l'auteur : « valider les plans d'abord, ensuite
envoyer en vidéo »).

Pour une vidéo des niches (Histoire, Et si… ?) lancée depuis le site, juste avant le dessin :
1. une IMAGE FIXE par phrase est dessinée (au milieu de la plongée ou de la carte de cette phrase, quelques secondes en tout) ;
2. le story-board part sur la branche « avancement » (fichier « planches-av-… ») : pour chaque phrase, son texte, le plan
   choisi par le réalisateur (`plans_histoire.PLANS`), ce qu'on y voit, le lieu, la petite image ;
3. le site montre le story-board : l'auteur garde tout (« ✅ Fabriquer la vidéo ») ou change le plan d'une phrase et écrit
   une remarque (« 🔁 Appliquer mes changements ») ;
4. le robot applique les choix (`plans_histoire.appliquer_choix` puis `mettre_en_scene`), redessine les images et
   republie : autant de tours que l'auteur veut (6 au plus), dans la limite de temps (réglage `video.valider_plans`) ;
5. pas de réponse dans le temps donné = la vidéo est dessinée telle quelle (jamais bloquée).
Les choix de l'auteur restent dans le script (`_plans_auteur`, `_remarques_auteur`) : un « Refaire » les garde.
"""
import base64
import io
import os
import time

TOURS_MAX = 6
LARGEUR = 240                                    # petites images : 15 phrases ≈ 200 Ko sur la branche avancement


def doit_valider(script, origine=None):
    """Seulement les vidéos des niches lancées depuis le site par l'auteur (jamais la création automatique)."""
    origine = os.environ.get("ORIGINE", "") if origine is None else origine
    return (script.get("format") in ("histoire", "et_si") and origine == "site"
            and int(script.get("valider_plans") or 0) > 0 and not script.get("_plans_valides"))


def instants(sb, debuts, n):
    """Un instant par phrase (sauf la question) : au milieu de la plongée qui commence la phrase, sinon au milieu de la phrase."""
    bases = sorted([s for s in sb.get("scenes") or [] if s.get("type") in ("carte", "plongee", "explication", "globe")],
                   key=lambda s: s.get("debut", 0))
    fin_tot = float(sb.get("duree") or (debuts[-1] + 3 if debuts else 3))
    out = []
    for k in range(max(0, n - 1)):
        a = debuts[k]
        b = debuts[k + 1] if k + 1 < len(debuts) else fin_tot
        t = (a + b) / 2
        for i, s in enumerate(bases):
            if s.get("type") == "plongee" and (s.get("phrases") or [None])[0] == k:
                fin = bases[i + 1]["debut"] if i + 1 < len(bases) else b
                t = s["debut"] + 0.55 * max(0.2, min(fin, b) - s["debut"])
                break
        out.append(round(min(max(t, a + 0.05), fin_tot - 0.05), 3))
    return out


def vignette(fichier, largeur=LARGEUR):
    """Petite image JPEG en base64 (« data:… » prêt pour le site)."""
    from PIL import Image
    im = Image.open(fichier).convert("RGB")
    im.thumbnail((largeur, largeur * 2))
    f = io.BytesIO()
    im.save(f, "JPEG", quality=62, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(f.getvalue()).decode()


def est_motion(anim):
    return isinstance(anim, dict) and anim.get("style") == "explication"


def lignes_motion(anim, script):
    """« Et si… ? » (motion design plein écran) : une ligne par phrase = la planche qui la montre."""
    from .explication import NOMS_FORMES
    ph = script["phrases"]
    sc = next((x for x in anim.get("scenes") or [] if x.get("type") == "explication"), {})
    par_k = {}
    for pl in sc.get("planches") or []:
        for k in pl.get("phrases") or []:
            par_k.setdefault(k, pl)
    rem = script.get("_remarques_auteur") or {}
    out = []
    for k, p in enumerate(ph):
        pl = par_k.get(k)
        if k == len(ph) - 1:
            out.append(dict(k=k, texte=p["ecrit"], plan="question", nom="Question finale", voit="la question et « abonne-toi »",
                            lieu="", direction="", remarque=""))
            continue
        voit = " · ".join(str(x) for x in ((pl or {}).get("titre"), (pl or {}).get("nom"), (pl or {}).get("texte"),
                                           (pl or {}).get("valeur")) if x)[:120]
        out.append(dict(k=k, texte=p["ecrit"], plan=(pl or {}).get("forme", "mot"),
                        nom=NOMS_FORMES.get((pl or {}).get("forme"), (pl or {}).get("forme", "")),
                        voit=voit or "ses mots forts", lieu="", direction="", chapitre=(pl or {}).get("chapitre", ""),
                        remarque=str(rem.get(str(k)) or "")))
    return out


def catalogue_motion():
    from .explication import NOMS_FORMES
    return [dict(code=c, nom=n, voit="") for c, n in NOMS_FORMES.items()]


def contenu(script, anim, images, tour, minutes, debut_attente):
    from . import plans_histoire as PH
    if est_motion(anim):
        lignes, cat, regles = lignes_motion(anim, script), catalogue_motion(), 0
    else:
        lignes, cat, regles = PH.resume(anim, script), PH.catalogue(), len(PH.REGLES)
    for L in lignes:
        L["image"] = images.get(L["k"], "")
    return dict(tour=tour, lignes=lignes, catalogue=cat, regles=regles, motion=est_motion(anim),
                minutes=minutes, attente_depuis=debut_attente,
                titre_sujet=script.get("titre", ""), format=script.get("format", ""))


def appliquer(script, reponse, journal=print):
    """Les choix de l'auteur appliqués à la vidéo (Histoire : nouvelle mise en scène ; Et si : planches refaites)."""
    from . import plans_histoire as PH
    anim = script["animation"]
    if not est_motion(anim):
        if not PH.appliquer_choix(script, reponse, journal):
            return False
        PH.mettre_en_scene(anim, script, journal)
        return True
    from . import explication as EX
    formes = {str(k): str(v) for k, v in (reponse.get("plans") or {}).items() if str(k).isdigit() and v in EX.NOMS_FORMES}
    rems = {str(k): str(v).strip()[:300] for k, v in (reponse.get("remarques") or {}).items() if str(k).isdigit() and str(v).strip()}
    deja = script.get("_remarques_auteur") or {}
    rems = {k: v for k, v in rems.items() if deja.get(k) != v}
    if not formes and not rems:
        return False
    script["_remarques_auteur"] = dict(deja, **rems)
    choix = {int(k): (formes.get(k, ""), rems.get(k, "")) for k in set(formes) | set(rems)}
    for k, (f, r) in sorted(choix.items()):
        journal(f"  ✏️ phrase {k} : " + (f"planche « {EX.NOMS_FORMES[f]} » " if f else "") + (f"remarque « {r[:80]} »" if r else ""))
    return EX.refaire_selon_auteur(script, choix, journal)


def boucle(script, refaire_sb, debuts, dossier, journal=print):
    """Déroule la validation. `refaire_sb()` reconstruit le storyboard en secondes depuis `script["animation"]`.
    Renvoie le storyboard final (ou None si rien n'a changé)."""
    from . import avancement, realisateur
    from .commun import iso
    minutes = int(script.get("valider_plans") or 0)
    fin = time.time() + minutes * 60
    n = len(script["phrases"])
    sb, change = refaire_sb(), False
    for tour in range(1, TOURS_MAX + 1):
        reste = int((fin - time.time()) / 60)
        if reste < 2:
            break
        try:
            temps = instants(sb, debuts, n)
            fichiers = realisateur.apercus(sb, temps, os.path.join(dossier, f"planches{tour}"), journal)
            images = {k: vignette(f) for k, f in enumerate(fichiers) if os.path.exists(f)}
        except Exception as e:
            journal(f"  🎬 images du story-board impossibles ({str(e)[:120]}) : story-board sans images")
            images = {}
        depuis = iso()
        doc = contenu(script, script["animation"], images, tour, reste, depuis)
        if not avancement.publier_planches(doc):
            journal("  🎬 story-board non publié : la vidéo est dessinée telle quelle")
            break
        journal(f"  🎬 story-board publié (tour {tour}, {len(images)} images) : en attente de ta validation ({reste} min au plus)")
        r = avancement.attendre_reponse(reste, depuis, journal, relancer=lambda: avancement.publier_planches(doc))
        if not r:
            break
        if r.get("ok"):
            journal("  🎬 story-board validé par l'auteur : dessin de la vidéo")
            break
        if not appliquer(script, r, journal):
            journal("  🎬 rien de changé dans ta réponse : dessin de la vidéo")
            break
        sb, change = refaire_sb(), True
    script["_plans_valides"] = True
    return sb if change else None
