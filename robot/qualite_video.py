"""Contrôles de la VIDÉO FINIE tirés des références publiques (06/12, plan « tout intégrer », point C).

1. ÉPILEPSIE (`epilepsie`) : IRIS d'Electronic Arts (portage Python iris-pse-detection 1.1.2, licence MIT), qui applique les
   règles du W3C (WCAG 2.3.1) et de la norme ISO 9241-391 : pas plus de 3 flashs lumineux ou rouges par seconde. Nos
   explosions, gyrophares et éclairs peuvent en faire. Installé SANS ses dépendances (il réclame opencv-python 5, qui
   remplacerait notre OpenCV 4) ; absent = contrôle sauté.
2. ÉCRANS NOIRS (`ecran_noir`) : filtre `blackdetect` de ffmpeg, plus d'1 s de noir ailleurs qu'au tout début / à la fin.
3. SOUS-TITRES (`lecture_rapide`, `fin_de_ligne`) d'après les règles de sous-titrage des grandes chaînes (BBC, Netflix :
   environ 17 signes par seconde au plus pour un adulte ; jamais un article ou une préposition seul en fin de ligne) :
   phrase dite plus vite qu'on ne peut la lire, titre affiché qui finit par « LE », « DE », « À »…

Tout est en mode « signale seulement » (`liste_controle.EN_ESSAI`) : avis dans la fiche de la vidéo, jamais bloquant tant que
l'auteur ne l'a pas validé (Réglages → controles.valides)."""
import os
import re
import subprocess

SIGNES_PAR_SECONDE = 17          # vitesse de lecture d'un adulte (sous-titres BBC / Netflix)
MARGE_LECTURE = 0.5              # secondes de lecture en plus (le mot reste à l'écran après la voix)
# nos sous-titres suivent la voix mot à mot (karaoké) : la phrase entière se lit donc au rythme de la voix, déjà accélérée
# (~22 signes par seconde mesurés sur Nvidia r6 et Fort Hood). On ne signale que la voix NETTEMENT trop rapide.
LECTURE_MAX = 26
NOIR_MIN = 1.0                   # secondes de noir signalées
PETITS_MOTS = {"le", "la", "les", "l", "un", "une", "des", "de", "du", "d", "a", "à", "au", "aux", "et", "ou", "en", "sur",
               "par", "pour", "avec", "dans", "sans", "son", "sa", "ses", "ce", "cette", "qui", "que"}


def epilepsie(video):
    """[(code, message)] d'après IRIS ; [] si tout va bien ou si IRIS n'est pas installé."""
    try:
        from iris_pse_detection import Configuration, VideoAnalyser
    except Exception:
        return []
    import contextlib
    import io
    import logging
    try:
        logging.getLogger("iris_pse_detection").setLevel(logging.ERROR)
        import tempfile
        conf = Configuration()
        with tempfile.TemporaryDirectory() as dossier:      # IRIS crée un dossier « Results/ » : jamais dans le dépôt
            conf.results_path = dossier + os.sep
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                r = VideoAnalyser(conf).analyse_video(os.path.abspath(video))
    except Exception:
        return []
    nom = getattr(r.overall_result, "name", str(r.overall_result))
    if nom in ("Pass", "PassWithWarning"):
        return []
    lum, rouge = r.total_luminance_incidents.total_failed_frames, r.total_red_incidents.total_failed_frames
    return [("epilepsie", f"risque pour les personnes épileptiques (IRIS : {nom}, {lum} image(s) de flashs lumineux, "
                          f"{rouge} de flashs rouges)")]


def noirs(video, total=None):
    """[(début, fin)] des passages noirs de plus de NOIR_MIN s (hors première et dernière demi-seconde)."""
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-vf", f"blackdetect=d={NOIR_MIN}:pix_th=0.08",
                            "-an", "-f", "null", "-"], capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.SubprocessError):
        return []
    out = []
    for a, b in re.findall(r"black_start:([\d.]+)\s+black_end:([\d.]+)", r.stderr):
        a, b = float(a), float(b)
        if a < 0.5 or (total and b > total - 0.5):
            continue
        out.append((a, b))
    return out


def lecture_rapide(phrases):
    """[(i, signes par seconde)] des phrases écrites trop longues pour le temps où elles restent à l'écran."""
    out = []
    for i, p in enumerate(phrases or []):
        t, d = str(p.get("ecrit") or ""), p.get("duree")
        if not t or not isinstance(d, (int, float)) or d <= 0:
            continue
        vitesse = len(t) / (d + MARGE_LECTURE)
        if vitesse > LECTURE_MAX:
            out.append((i, round(vitesse, 1)))
    return out


def fin_de_ligne(texte):
    """Vrai si un texte affiché finit par un petit mot (« ACCIDENT SUR LE ») : ligne coupée au mauvais endroit."""
    mots = re.findall(r"[a-zàâäéèêëîïôöùûüç]+", str(texte or "").lower())
    return len(mots) >= 2 and mots[-1] in PETITS_MOTS


def verifier(video, script):
    """[{regle, ecran, message}] des contrôles de la vidéo finie."""
    pb = []
    for code, msg in epilepsie(video):
        pb.append(dict(regle=code, ecran=None, message=msg + " (contrôle à l'essai)"))
    for a, b in noirs(video):
        pb.append(dict(regle="ecran_noir", ecran=None, message=f"écran noir de {a:.1f} à {b:.1f} s (contrôle à l'essai)"))
    pb += textes(script)
    return pb


def textes(script):
    """Contrôles des textes (sans la vidéo) : vitesse de lecture et petit mot en fin de titre."""
    from .liste_controle import _scenes
    pb = []
    for i, v in lecture_rapide(script.get("phrases")):
        pb.append(dict(regle="lecture_rapide", ecran=i, message=f"écran {i + 1} : {v} signes par seconde à lire "
                                                                 f"(au plus {LECTURE_MAX} avec la voix) (contrôle à l'essai)"))
    vus = set()
    for sc in _scenes(script):
        for cle in ("titre", "texte", "valeur"):
            t = sc.get(cle)
            if isinstance(t, str) and t not in vus and fin_de_ligne(t) and "?" not in t:
                vus.add(t)
                pb.append(dict(regle="fin_de_ligne", ecran=(sc.get("phrases") or [None])[0],
                               message=f"texte affiché qui finit par un petit mot : « {t} » (contrôle à l'essai)"))
    return pb
