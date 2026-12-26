"""Montage de la vidéo verticale (1080 × 1920, 30 images/s), validé par l'auteur sur l'essai « 1 an sur Mars » (24/11/2026).

Chaque phrase = un écran : vraie vidéo (nette au milieu, la même floutée derrière), photo (léger zoom) ou écran de texte.
En haut : étiquette « INSOLITE » + gros titre de l'écran. En bas : sous-titres karaoké (3 mots, le mot dit en jaune et un peu
plus gros, calé sur la voix par Whisper), placés au-dessus de la zone où TikTok affiche le pseudo et la description.
"""
import json
import os
import re
import subprocess

from PIL import Image, ImageDraw

from . import sons
from . import voix as V
from .commun import POLICES

W, H, IPS = 1080, 1920, 30
JAUNE, ROUGE, BLANC = (255, 214, 0), (235, 40, 60), (255, 255, 255)
PAUSE, FIN = 0.18, 1.6                  # silence entre deux phrases ; dernier écran un peu plus long
DUREE_VISEE, ALLONGER_FIN_MAX = 61.5, 3.5   # (11/12) une vidéo à qui il manque ≤ 3,5 s garde l'écran final plus longtemps
LOGO = os.path.join(os.path.dirname(POLICES), "docs", "marque", "logo-a.png")   # logo de la chaîne choisi par l'auteur (24/11)
# Zones libres de TikTok (1080×1920) : en haut, la barre « Pour toi » et la loupe (jusqu'à ~160 px) ; à droite, la colonne
# des boutons (x > ~940, de y ~700 à ~1600) ; en bas, le pseudo et la description (y > ~1540). Rien d'important n'y va.
ZONE_HAUT, ZONE_DROITE, ZONE_BAS, MARGE_COTES = 160, 140, 1540, 130
LOGO_TAILLE, LOGO_XY = 130, (W - 60 - 130, 175)      # en haut à droite, SOUS la loupe de TikTok
_logo = []


def logo_de_la_chaine():
    """Logo choisi dans Réglages → Ma chaîne (12/12 : Curieuse Terre ; la 1re couverture des Mongols portait encore l'ancien
    logo « BUZZ »). L'ancien logo A reste en secours."""
    try:
        from .commun import reglages
        nom = os.path.basename(str((reglages().get("chaine") or {}).get("logo") or ""))
    except Exception:
        nom = ""
    chemin = os.path.join(os.path.dirname(LOGO), nom) if nom else ""
    return chemin if chemin and os.path.exists(chemin) else LOGO


def logo_rond():
    """Logo A en petit, rond, avec un liseré blanc (préparé une seule fois)."""
    if not _logo:
        t = LOGO_TAILLE
        chemin = logo_de_la_chaine()
        if not os.path.exists(chemin):
            _logo.append(None); return None
        im = Image.open(chemin).convert("RGBA").resize((t, t), Image.LANCZOS)
        masque = Image.new("L", (t, t), 0); ImageDraw.Draw(masque).ellipse([0, 0, t - 1, t - 1], fill=255)
        rond = Image.new("RGBA", (t + 8, t + 8), (0, 0, 0, 0)); ImageDraw.Draw(rond).ellipse([0, 0, t + 7, t + 7], fill=BLANC)
        rond.paste(im, (4, 4), masque)
        _logo.append(rond)
    return _logo[0]


# Caractères que la police Poppins n'a PAS (vidéo CAN r11 du 25/11 : « 1‑0 » avec un tiret insécable affiché « 1☒0 ») :
# remplacés par leur équivalent simple partout où du texte est dessiné (titres, sous-titres, crédits)
REMPLACER = {"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2212": "-", "\u00ad": ""}


def affichable(t):
    return "".join(REMPLACER.get(c, c) for c in str(t or ""))


def miniature(chemin_video, chemin_jpg, instant=1.0):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(instant), "-i", chemin_video, "-frames:v", "1",
                    "-vf", "scale=360:-2", "-q:v", "4", chemin_jpg], check=True)


def debuts_et_total(ph):
    debuts, t = [], 0.0
    for p in ph:
        debuts.append(t); t += p["duree"] + p.get("_pause", PAUSE)
    return debuts, t + FIN


# ------------------------------------------------------------------ nouveau style « 100 % fabriqué » (demande de l'auteur du 26/11)
def monter_anime(script, dossier, sortie, suivi=None, avant_rendu=None, dessiner=True):
    """Vidéo entièrement dessinée (robot/rendu : cartes, chiffres, 3D, sous-titres sans fond noir) + la même voix, la même
    musique et le même réglage du son que le montage classique. Le rendu (le plus long) n'est refait que si l'image change
    (texte, scènes ou calage des mots). Renvoie la durée de la vidéo.
    `dessiner=False` (22/12) : calcule seulement le story-board et la durée (vérification avant le dessin)."""
    from . import realisateur
    if script.get("format") in ("histoire", "et_si") and script.get("humeur") == "joie" \
            and sons.CATASTROPHE.search(" ".join(str(p.get("ecrit") or "") for p in script["phrases"])):
        script["humeur"] = "tension"; script.pop("_musique", None); script.pop("_musiques", None)   # (20/12, Yellowstone)
    ph = script["phrases"]
    if script.get("musique", True) and not script.get("_musique"):
        script["_musique"] = sons.musique(script.get("humeur", "neutre"), classique=script.get("format") == "histoire") or ""
    sons.caler_pauses(ph, sons.battements(script["_musique"]) if script.get("_musique") else [], PAUSE)
    debuts, total = debuts_et_total(ph)
    # (11/12) vidéo de 58 à 61,5 s : l'écran final (« Et toi ? ») reste un peu plus longtemps au lieu d'ajouter des phrases
    # (Mbappé, 60,7 s : la réparation n'arrivait pas à allonger le texte, vidéo refaite 3 fois pour rien). TikTok ne paie que
    # les vidéos de PLUS d'1 minute ; le contrôle exige 61 s.
    manque = DUREE_VISEE - total
    if ph and 0 < manque <= ALLONGER_FIN_MAX:
        ph[-1]["_pause"] = round(ph[-1]["_pause"] + manque, 3)
    # (12/12, idée de l'auteur) UNE PHRASE = UN MORCEAU : chaque phrase commence pile sur une image (robot/morceaux.py)
    from . import morceaux
    morceaux.aligner(ph)
    debuts, total = debuts_et_total(ph)
    silences = {}
    for p in ph:
        cle = f"{p['_pause']:.5f}"
        if cle not in silences:
            silences[cle] = os.path.join(dossier, f"pause{cle}.wav")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", cle,
                            silences[cle]], check=True)
    with open(os.path.join(dossier, "voix.txt"), "w") as f:
        for p in ph:
            f.write(f"file '{p['son']}'\nfile '{silences[format(p['_pause'], '.5f')]}'\n")
    voix = os.path.join(dossier, "voix.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(dossier, "voix.txt"), voix], check=True)
    anim = script["animation"]
    mots = []
    for i, p in enumerate(ph):
        aff = V.mots_affiches(affichable(p["ecrit"])); tm = V.caler(aff, p["mots"], p["duree"])
        cles = {V.norm(x) for c in (anim.get("cles") or {}).get(i, anim.get("cles", {}).get(str(i), [])) for x in str(c).split()}
        for k, m in enumerate(aff):
            mots.append(dict(m=m, d=round(debuts[i] + tm[k][0], 3), f=round(debuts[i] + tm[k][1], 3),
                             cle=V.norm(m) in cles or bool(re.search(r"\d", m))))
    sb = realisateur.pour_rendu(anim, script, debuts, mots, total, script.get("source_courte", ""))
    # (28/11) VITESSE : la 3D est contrôlée par l'IA sur des IMAGES FIXES avant le rendu (2 tours de corrections au plus),
    # puis la vidéo n'est dessinée qu'UNE fois. Avant : vidéo entière, IA, correction, vidéo entière redessinée (Gizeh r7 :
    # 42 min de rendu + 44 min de contrôle final)
    if not dessiner:
        script["_storyboard"] = sb
        return total
    if avant_rendu:
        for tour in range(2):
            if not avant_rendu(sb, debuts, tour):
                break
            anim = script["animation"]
            sb = realisateur.pour_rendu(anim, script, debuts, mots, total, script.get("source_courte", ""))
        script["_3d_regarde"] = True
    # (12/12, recherche d'outils) textes qui se chevauchent, sortent de l'écran ou passent sous les boutons de TikTok :
    # relevés SANS IA dans le moteur (boîtes de chaque texte au milieu de chaque phrase), gardés pour les règles
    try:
        from . import chevauchements as CH
        from .commun import RACINE as _R
        rel = CH.relever(sb, CH.instants(sb, debuts), os.path.join(dossier, "boites"), _R)
        for _ in range(2):                                # (26/12) réparé tout de suite, puis mesuré de nouveau
            n = CH.resserrer(sb, rel)
            if not n:
                break
            print(f"  🔲 {n} planche(s) trop large(s) : réduite(s) pour rester à gauche des boutons de TikTok")
            rel = CH.relever(sb, CH.instants(sb, debuts), os.path.join(dossier, "boites"), _R)
        script["_chevauchements"] = [dict(d, phrase=CH.phrase_a(d["t"], debuts)) for d in CH.analyser(rel)]
        for d in script["_chevauchements"]:
            print(f"  🔲 {d['detail']} (à {d['t']:.1f} s)")
    except Exception as e:
        print(f"  🔲 boîtes des textes non relevées ({str(e)[:100]})")
    # (13/12) STORY-BOARD À VALIDER (niches lancées depuis le site) : une image par phrase sur le site, l'auteur change les
    # plans ou écrit une remarque, le réalisateur refait la mise en scène ; pas de réponse = dessin tel quel
    try:
        from . import validation_plans as VP
        if VP.doit_valider(script):
            nouveau = VP.boucle(script, lambda: realisateur.pour_rendu(script["animation"], script, debuts, mots, total,
                                                                      script.get("source_courte", "")), debuts, dossier, print)
            if nouveau:
                sb = nouveau
    except Exception as e:
        print(f"  🎬 story-board à valider : impossible ({str(e)[:120]}), dessin tel quel")
    # (28/11) APERÇU EN DIRECT sur le site : le storyboard part tout de suite (avant le rendu) ; le site le fait jouer dans
    # le navigateur avec le même moteur 3D, à la version exacte du code (GITHUB_SHA)
    sb["moteur"] = os.environ.get("GITHUB_SHA", "main")
    script["_storyboard"] = sb
    try:
        from . import avancement
        avancement.publier_storyboard(sb)
    except Exception as e:
        print(f"  (aperçu / validation : {str(e)[:80]})")
    sb["coupes_images"] = morceaux.coupes(debuts)               # une image-clé au début de chaque phrase
    sb["uids"] = [p.get("uid", i) for i, p in enumerate(ph)]     # le morceau suit SA phrase, même si elle glisse
    images = os.path.join(dossier, "anime.mp4")
    def _cles_texte(x):                               # clés mêlées (3 et "3") : json ne sait pas les trier
        if isinstance(x, dict):
            return {str(k): _cles_texte(v) for k, v in x.items()}
        return [_cles_texte(v) for v in x] if isinstance(x, list) else x
    signature = json.dumps(_cles_texte(sb), sort_keys=True, ensure_ascii=False, default=str)
    if script.get("_sig_anime") != signature or not os.path.exists(images):
        realisateur.rendre(sb, images)
        script["_sig_anime"] = signature
        script["_ecrans_refaits"] = len(ph)
    else:
        script["_ecrans_refaits"] = 0
    if suivi:
        suivi(len(ph), len(ph))
    musique_ = (script.get("_musique") or False) if script.get("musique", True) else False
    if musique_ and script.get("format") in ("histoire", "et_si") and script.get("musique_chapitres", True):
        try:                                       # (18/12, P7) une ambiance par grand chapitre
            segs = sons.musiques_du_recit(ph, debuts, total, script.get("humeur", "neutre"), script.get("format", ""),
                                          script.get("_musiques"))
            if len(segs) > 1:
                segs[0]["fichier"] = script["_musique"] if segs[0]["humeur"] == script.get("humeur") else segs[0]["fichier"]
                script["_musiques"] = segs
                musique_ = segs
                print("  🎼 musique : " + " → ".join(f"{m['humeur']} ({m['debut']:.0f} s)" for m in segs))
        except Exception as e:
            print(f"  (musique par chapitre impossible : {str(e)[:80]})")
    bande = sons.mixer(voix, ph, debuts, total, script.get("humeur", "neutre"), os.path.join(dossier, "bande.wav"),
                       musique_, script.get("format", ""),
                       script.get("bruitages", True), script.get("transitions", False),
                       effets=realisateur.evenements_sonores(sb) if script.get("sons_reconstitution", True) else ())
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", images, "-i", bande, "-map", "0:v", "-map", "1:a", "-t", f"{total:.3f}",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", sortie], check=True)
    return total
