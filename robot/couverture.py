"""Couverture DESSINÉE de chaque vidéo (05/12, choix n° 8 de l'auteur).

TikTok (par Buffer) ne prend pas d'image de couverture à part : il prend une IMAGE DE LA VIDÉO (`thumbnailOffset`). On
fabrique donc une vraie couverture — l'image la plus forte de la reconstitution, assombrie en haut et en bas, l'accroche en
très gros (jaune, contour noir), l'étiquette rouge (HISTOIRE, ET SI…) et le logo — et on la colle 0,4 s à la FIN de la
vidéo (après la question). La couverture de TikTok vise cette image ; la même sert de miniature sur le site.
Les textes restent dans les zones libres de TikTok (ni sous la loupe en haut, ni sous les boutons à droite, ni sous la
description en bas).
"""
import os
import re
import subprocess

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from . import montage
from .commun import POLICES

W, H = 1080, 1920
NOIR = os.path.join(POLICES, "Poppins-Black.ttf")
DUREE_S = 0.4
INSTANT_FORT_S = 1.3              # l'accroche rejoue le moment fort de l'événement dès la 1re seconde


def _police(t):
    return ImageFont.truetype(NOIR, t)


def lignes_du_titre(d, texte, largeur, taille_max=150, taille_min=70, lignes_max=3):
    """Coupe l'accroche en 3 lignes au plus, la plus grosse taille qui tient en largeur."""
    mots = montage.affichable(texte).upper().split()
    for t in range(taille_max, taille_min - 1, -6):
        f = _police(t)
        lignes, cour = [], ""
        for m in mots:
            essai = (cour + " " + m).strip()
            if d.textlength(essai, font=f) <= largeur or not cour:
                cour = essai
            else:
                lignes.append(cour); cour = m
        if cour:
            lignes.append(cour)
        if len(lignes) <= lignes_max and all(d.textlength(l, font=f) <= largeur for l in lignes):
            return t, lignes
    return taille_min, lignes


MOTS_MAX = 8


def phrase_finie(t):
    """Le texte se comprend seul : 3 mots au moins, et rien d'attendu après le dernier mot (« LE JOUR OÙ TOUT », « DE LA CITÉ À »)."""
    from .affichage import finir
    t = str(t or "").strip()
    return len(re.findall(r"\w+", t)) >= 3 and finir(t) == t


def titre_couverture(script):
    """(25/12, Cannes : « CHOC » ; 26/12, Pompéi : « POMPÉI : LE JOUR OÙ TOUT », Lune : 13 mots) une phrase ENTIÈRE et courte :
    l'accroche si elle l'est, sinon le titre, sinon la 1re phrase dite ; à défaut, la plus courte qui se comprend."""
    ph = script.get("phrases") or []
    a, t = str(script.get("accroche") or "").strip(), str(script.get("titre") or "").strip()
    p0 = str(ph[0].get("ecrit") or "").strip().rstrip(".") if ph and isinstance(ph[0], dict) else ""
    mots = lambda x: [m.lower() for m in re.findall(r"[\w'’-]+", x)]  # noqa: E731
    coupee = mots(a) and mots(t)[:len(mots(a))] == mots(a) and len(mots(a)) < len(mots(t))      # le début du titre, coupé
    if script.get("format") == "et_si" and t:
        return t                                         # « Et si la Lune disparaissait d'un coup ? » : la meilleure promesse
    choix = [x for x in ([] if coupee else [a]) + [t, p0] if phrase_finie(x)]
    return next((x for x in choix if len(mots(x)) <= MOTS_MAX), None) or (min(choix, key=len) if choix else t or a)


def dessiner(fond, accroche, etiquette, sortie):
    """`fond` : image (chemin) ; écrit un PNG 1080 × 1920 dans `sortie`."""
    im = Image.open(fond).convert("RGB")
    r = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.08)
    voile = Image.new("L", (W, H), 0)
    dv = ImageDraw.Draw(voile)
    for y in range(H):                                   # sombre en haut (le titre) et en bas (la description de TikTok)
        a = max(0.0, 1 - y / 1050) * 200 + max(0.0, (y - 1350) / 570) * 170
        dv.line([(0, y), (W, y)], fill=int(min(235, a)))
    im = Image.composite(Image.new("RGB", (W, H), (8, 12, 30)), im, voile)
    d = ImageDraw.Draw(im)
    largeur = W - 2 * montage.MARGE_COTES
    taille, lignes = lignes_du_titre(d, accroche, largeur)
    f = _police(taille)
    haut_ligne = int(taille * 1.08)
    y0 = 430
    # étiquette rouge au-dessus du titre
    e = montage.affichable(etiquette or "HISTOIRE").upper()
    fe = _police(54)
    we = int(d.textlength(e, font=fe)) + 56
    d.rounded_rectangle([montage.MARGE_COTES, y0 - 110, montage.MARGE_COTES + we, y0 - 26], radius=16, fill=montage.ROUGE)
    d.text((montage.MARGE_COTES + 28, y0 - 106), e, font=fe, fill=montage.BLANC)
    ombre = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    do = ImageDraw.Draw(ombre)
    for k, l in enumerate(lignes):
        do.text((montage.MARGE_COTES + 8, y0 + k * haut_ligne + 10), l, font=f, fill=(0, 0, 0, 190))
    im.paste(ombre.filter(ImageFilter.GaussianBlur(10)), (0, 0), ombre.filter(ImageFilter.GaussianBlur(10)))
    for k, l in enumerate(lignes):
        d.text((montage.MARGE_COTES, y0 + k * haut_ligne), l, font=f, fill=montage.JAUNE, stroke_width=max(4, taille // 22),
               stroke_fill=(0, 0, 0))
    logo = montage.logo_rond()
    if logo:
        im.paste(logo, montage.LOGO_XY, logo)
    im.save(sortie)
    return sortie


def image_de(video, instant, sortie):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{instant:.2f}", "-i", video, "-frames:v", "1", "-q:v", "2", sortie],
                   check=True)
    return sortie


def duree(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


# (22/12, n° 11 : vidéos de 70 à 220 Mo) réglage du fichier FINAL mesuré sur la Lune et les Mongols : 2 à 3 fois plus léger que
# « veryfast, CRF 17 », sans différence visible (ressemblance 0,983 contre 0,988) ; 9 Mbit/s au plus. Le dessin de
# travail (rendre.mjs, CRF 16) ne change pas : c'est la copie finale qui est allégée, une seule fois.
ENCODAGE = ["-c:v", "libx264", "-preset", "medium", "-crf", "22", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p"]


def alleger(video):
    """Même vidéo, plus légère (quand la couverture n'a pas pu être collée, qui le fait déjà)."""
    tmp = video + ".leger.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, *ENCODAGE, "-c:a", "copy", "-movflags", "+faststart", tmp], check=True)
    if os.path.getsize(tmp) < os.path.getsize(video):
        os.replace(tmp, video)
    else:
        os.remove(tmp)


def ajouter(video, png, duree_s=DUREE_S):
    """Colle la couverture `duree_s` secondes à la fin de la vidéo (son prolongé par du silence). Renvoie l'instant (ms) de
    la couverture dans la nouvelle vidéo."""
    d0 = duree(video)
    tmp = video + ".couv.mp4"
    filtre = (f"[1:v]scale={W}:{H},setsar=1,fps=30,format=yuv420p,trim=duration={duree_s}[c];"
              f"[0:v]fps=30,format=yuv420p,setsar=1[v];[v][c]concat=n=2:v=1:a=0[vv];[0:a]apad=pad_dur={duree_s}[aa]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-loop", "1", "-t", str(duree_s + 0.2), "-i", png,
                    "-filter_complex", filtre, "-map", "[vv]", "-map", "[aa]", *ENCODAGE, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, video)
    return int((d0 + duree_s / 2) * 1000)


def instant_fort(sb):
    """Le moment le plus fort de la reconstitution : l'accroche (moment fort rejoué), sinon la 1re scène 3D."""
    scenes = (sb or {}).get("scenes") or []
    acc = next((s for s in scenes if s.get("type") == "3d" and s.get("accroche")), None)
    if acc:
        return min(acc["fin"] - 0.2, acc["debut"] + INSTANT_FORT_S)
    grande = next((s for s in scenes if s.get("type") == "spectacle" and s.get("style") != "temps" and s.get("debut", 0) < 0.05), None)
    if grande and any(s.get("type") == "carte" for s in scenes):
        return min(grande["fin"] - 0.2, grande["debut"] + INSTANT_FORT_S)      # la grande scène de l'accroche (navires, bataille, volcan)
    s3d = next((s for s in scenes if s.get("type") == "3d"), None)
    if s3d:
        return min(s3d["fin"] - 0.2, s3d["debut"] + 2.5)
    # (12/12, niche « L'Histoire en cartes ») : la carte qui montre le plus de territoires, en son milieu (frontières posées)
    cartes = [s for s in scenes if s.get("type") == "carte" and s.get("formes") and s.get("fin", 0) > s.get("debut", 0)]
    if cartes:
        # (18/12, vidéo d'essai des Mongols : la couverture tombait sur la planche « 4 ÉTATS », « LE PLUS GRAND EMPIRE » écrit
        # par-dessus) : jamais pendant une planche de motion design posée sur la carte (scène « calque »), ni la question
        caches = [(s.get("debut", 0), s.get("fin", 0)) for s in scenes if s.get("type") in ("calque", "question", "globe")
                  or s.get("style") == "temps"]           # (27/12, Magellan : « 1978 » du tunnel du temps sous le titre)

        def libre(t):
            return not any(a - 0.2 <= t <= b + 0.2 for a, b in caches)

        for c in sorted(cartes, key=lambda s: (-len(s.get("formes") or []), s.get("debut", 0))):
            a, b = c["debut"] + 0.8, c["fin"] - 0.2
            essais = [min(b, (c["debut"] + c["fin"]) / 2)] + [a + k * (b - a) / 8 for k in range(9)] if b > a else []
            t = next((x for x in essais if libre(x)), None)
            if t is not None:
                return t
        c = max(cartes, key=lambda s: (len(s.get("formes") or []), -s.get("debut", 0)))
        return min(c["fin"] - 0.2, (c["debut"] + c["fin"]) / 2)
    # (12/12, « Et si… ? » en motion design) : la 2e planche bien posée (la 1re = l'accroche, souvent un seul mot)
    for s in scenes:
        pl = [p for p in (s.get("planches") or []) if p.get("fin", 0) > p.get("debut", 0)]
        if s.get("type") == "explication" and pl:
            # (17/12, Lune : la couverture montrait « SECONDE OCÉANIQUES » en très grand sous l'accroche) : une planche qui
            # DESSINE (pictogramme, objet, lieu, chiffre) plutôt qu'une planche de mots
            dessin = [p for p in pl[1:] + pl[:1] if p.get("forme") not in ("mot", "liste", "contraste", "document")
                      and (p.get("emoji") or p.get("forme") in ("objet", "lieu", "chiffres", "puce", "serveurs", "trajet"))]
            p = dessin[0] if dessin else (pl[1] if len(pl) > 1 else pl[0])   # datées depuis le début de leur scène
            return s.get("debut", 0) + min(p["fin"] - 0.2, p["debut"] + 1.6)
    return INSTANT_FORT_S


def fond_propre(sb, dossier, journal=print):
    """Image de la reconstitution SANS habillage (ni titre, ni sous-titres, ni logo) au moment le plus fort."""
    from . import realisateur
    d = os.path.join(dossier, "couverture")
    return realisateur.apercus(dict(sb, sans_habillage=True), [instant_fort(sb)], d, journal)[0]


def fabriquer(video, script, etiquette, dossier, journal=print):
    """Couverture dessinée + collée à la fin. Renvoie (instant ms, chemin du PNG) ou (None, None) si impossible."""
    try:
        fond = None
        if script.get("_storyboard"):
            try:
                fond = fond_propre(script["_storyboard"], dossier, journal)
            except Exception as e:
                journal(f"  🖼️ image propre impossible ({str(e)[:80]}) : image de la vidéo")
        fond = fond or image_de(video, INSTANT_FORT_S, os.path.join(dossier, "couverture_fond.jpg"))
        png = dessiner(fond, titre_couverture(script), etiquette, os.path.join(dossier, "couverture.png"))
        ms = ajouter(video, png)
        journal(f"  🖼️ couverture dessinée ajoutée (TikTok la prendra à {ms / 1000:.1f} s)")
        return ms, png
    except Exception as e:
        journal(f"  🖼️ couverture dessinée impossible ({str(e)[:100]}) : image de la vidéo à la place")
        return None, None


def miniature(png, sortie):
    im = Image.open(png).convert("RGB").resize((360, 640), Image.LANCZOS)
    im.save(sortie, quality=82)
    return sortie
