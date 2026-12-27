"""Voix de synthèse gratuite (Piper, voix françaises libres) et instant exact de chaque mot (Whisper, gratuit).

Une phrase = un fichier son, débarrassé de ses silences de début et de fin. Whisper réécoute ensuite chaque phrase pour
savoir quand chaque mot est dit : c'est ce qui permet le surlignage jaune « karaoké » des sous-titres.
"""
import difflib
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request

from .commun import CACHE

VOIX = {"fr_FR-tom-medium": "tom", "fr_FR-siwis-medium": "siwis", "fr_FR-upmc-medium": "upmc", "fr_FR-gilles-low": "gilles"}
# Voix Kokoro (Apache 2.0), bien plus naturelles que Piper (avis de l'auteur, 24/11/2026). Une seule voix française (femme) ;
# les voix d'homme viennent d'autres langues et parlent français : seules celles que Whisper comprend aussi bien que la voix
# française ont été gardées (essai du 24/11 : pm_alex, em_alex, am_fenrir).
KOKORO = {"kokoro-ff_siwis": "femme", "kokoro-pm_alex": "homme (Alex)", "kokoro-em_alex": "homme (Alex 2)",
          "kokoro-am_fenrir": "homme (Fenrir)"}
# Voix choisie par l'auteur le 24/11/2026 : homme français sans accent, Chatterbox Multilingual (MIT) qui imite « Bernard »
# (lecteur LibriVox, domaine public). Tourne dans son propre espace Python (robot/chatterbox_voix.py, CHATTERBOX_PYTHON).
CHATTERBOX = {"chatterbox-bernard": "homme français (Bernard)"}
# voix d'homme PAR DÉFAUT depuis le 28/11 (choix de l'auteur après écoute) : Qwen3-TTS 0.6B (Apache 2.0), même référence ;
# Chatterbox devient la voix d'homme de secours
QWEN = {"qwen-bernard": "homme français (Bernard, Qwen3-TTS)",
        # (04/12, d'après Voicebox, l'atelier de voix libre de jamiepine) voix INVENTÉES décrites par des mots (Qwen3-TTS
        # VoiceDesign, fabriquées une fois : sons/voix/narrateur.wav, narratrice.wav), puis imitées à chaque vidéo
        "qwen-narrateur": "homme (narrateur, voix inventée)",
        # (13/12, choix de l'auteur après écoute de 5 extraits : « le num 3 ») voix ÉPIQUE plus énergique (Qwen3 VoiceDesign 1.7B,
        # outils/voix_energiques.py, sons/voix/narrateur_epique.wav), voix par défaut
        "qwen-epique": "homme (épique, énergique, par défaut)", "qwen-narratrice": "femme (narratrice, voix inventée)",
        # la voix de l'AUTEUR (son propre enregistrement, chiffré dans le dépôt public : sons/voix/auteur.enc + VOIX_CLE)
        "qwen-auteur": "ta propre voix"}
REFERENCES = {"chatterbox-bernard": "bernard.wav", "qwen-bernard": "bernard.wav", "qwen-narrateur": "narrateur.wav", "qwen-epique": "narrateur_epique.wav",
              "qwen-narratrice": "narratrice.wav", "qwen-auteur": "auteur.enc"}
# (12/12, recherche d'outils) Kyutai Pocket TTS : voix d'homme « javert » (CC0), très rapide (robot/pocket_voix.py)
POCKET = {"pocket-javert": "homme (Pocket TTS, très rapide)"}
FEMMES = {"qwen-narratrice", "kokoro-ff_siwis"}           # une voix de femme en panne est remplacée par une voix de femme
# Qwen3-TTS : modèle (réglage video.qwen_modele : "0.6B" rapide, "1.7B" plus fin, ~20 % plus lent sur 4 cœurs, essai du
# 04/12) et CLONAGE COMPLET (04/12, comme Voicebox : la voix de référence ET son texte, x_vector_only_mode=False ; avant :
# seule « l'empreinte » de la voix était prise, voix plus lente et moins ressemblante)
QWEN_MODELES = {"0.6B": "Qwen/Qwen3-TTS-12Hz-0.6B-Base", "1.7B": "Qwen/Qwen3-TTS-12Hz-1.7B-Base"}


def reference(nom_voix, journal=print):
    """(chemin du fichier de voix, texte qu'il dit) de la voix imitée. La voix de l'auteur est déchiffrée à la volée (clé
    VOIX_CLE) ; absente ou illisible = le narrateur inventé."""
    import json
    from .commun import RACINE
    dossier = os.path.join(RACINE, "sons", "voix")
    try:
        textes = json.load(open(os.path.join(dossier, "references.json"), encoding="utf-8"))
    except (OSError, ValueError):
        textes = {}
    fichier = REFERENCES.get(nom_voix, "bernard.wav")
    if fichier == "auteur.enc":
        try:
            from . import voix_auteur
            return voix_auteur.dechiffrer(os.path.join(dossier, fichier))
        except Exception as e:
            journal(f"  ⚠️ ta voix est illisible ({str(e)[:80]}) : voix du narrateur à la place")
            fichier = "narrateur.wav"
    return os.path.join(dossier, fichier), textes.get(fichier, "")
KOKORO_FICHIERS = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
_KOKORO = None


def modele(nom):
    """Chemin du fichier de voix (téléchargé une fois depuis Hugging Face, puis gardé en cache)."""
    nom = nom if nom in VOIX else "fr_FR-tom-medium"
    dossier = os.path.join(CACHE, "voix"); os.makedirs(dossier, exist_ok=True)
    qualite = nom.rsplit("-", 1)[1]
    for ext in (".onnx", ".onnx.json"):
        chemin = os.path.join(dossier, nom + ext)
        if not os.path.exists(chemin):
            url = f"https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/{VOIX[nom]}/{qualite}/{nom}{ext}"
            urllib.request.urlretrieve(url, chemin + ".part"); os.replace(chemin + ".part", chemin)
    return os.path.join(dossier, nom + ".onnx")


def duree(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))


def _kokoro():
    global _KOKORO
    if _KOKORO is None:
        from kokoro_onnx import Kokoro
        dossier = os.path.join(CACHE, "kokoro"); os.makedirs(dossier, exist_ok=True)
        for nom in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
            chemin = os.path.join(dossier, nom)
            if not os.path.exists(chemin):
                urllib.request.urlretrieve(KOKORO_FICHIERS + nom, chemin + ".part"); os.replace(chemin + ".part", chemin)
        _KOKORO = Kokoro(os.path.join(dossier, "kokoro-v1.0.onnx"), os.path.join(dossier, "voices-v1.0.bin"))
    return _KOKORO


def _dire_kokoro(texte, brut, vitesse, nom_voix):
    import wave
    import numpy as np
    son, sr = _kokoro().create(texte, voice=nom_voix.split("-", 1)[1], speed=max(0.8, min(1.4, 0.92 / vitesse)), lang="fr-fr")
    with wave.open(brut, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(son, -1, 1) * 32767).astype(np.int16).tobytes())


_RUBBERBAND = None


def _rubberband():
    """ffmpeg sait-il changer la vitesse avec Rubber Band (bien plus naturel qu'atempo, qui donne un son métallique) ?"""
    global _RUBBERBAND
    if _RUBBERBAND is None:
        try:
            r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True, timeout=20)
            _RUBBERBAND = " rubberband " in r.stdout
        except Exception:
            _RUBBERBAND = False
    return _RUBBERBAND


# finition « studio » de toutes les voix (demande de l'auteur du 27/11 : « que la voix fasse moins robot ») : grondements
# coupés, un peu de chaleur (180 Hz), de présence (3,2 kHz : on comprend mieux), « s » adoucis, niveau régulier
FINITION = ("highpass=f=75,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.2:g=2,"
            "deesser=i=0.25,acompressor=threshold=-21dB:ratio=2.2:attack=8:release=120:makeup=1.4")


def dire(texte, chemin, nom_voix, vitesse=0.80, brut=None):
    """Fabrique la phrase dite, sans blanc au début ni à la fin. Renvoie sa durée. `brut` : son déjà fabriqué (Chatterbox)."""
    tempo = ""
    if brut:
        k = max(0.8, min(1.4, 0.92 / vitesse))          # Chatterbox parle lentement : même rythme que validé
        if nom_voix in QWEN or nom_voix in POCKET:        # Qwen3-TTS parle déjà à un rythme naturel (essai du 28/11)
            k = max(0.9, min(1.25, 0.90 / vitesse))      # (28/11, l'auteur : « accélère un peu »)
        # atempo (découpe dans le temps) : le meilleur pour une voix parlée. Rubber Band (essayé le 27/11) donnait une voix
        # « dans un tunnel » (avis de l'auteur) : il n'est plus utilisé que si VOIX_RUBBERBAND=1
        tempo = (f",rubberband=tempo={k:.3f}:pitchq=quality:transients=crisp:phase=independent:window=short"
                 if os.environ.get("VOIX_RUBBERBAND") == "1" and _rubberband() else f",atempo={k:.3f}")
    else:
        brut = chemin + ".brut.wav"
    if tempo:
        pass                                              # son déjà fabriqué (Chatterbox)
    elif nom_voix in KOKORO:
        _dire_kokoro(texte, brut, vitesse, nom_voix)
    else:
        subprocess.run([sys.executable, "-m", "piper_tts", "-m", modele(nom_voix), "--length-scale", str(vitesse),
                        "--noise-scale", "0.75", "--noise-w", "0.9", "-f", brut], input=texte, text=True, check=True,
                       capture_output=True)
    coupe = "silenceremove=start_periods=1:start_threshold=-45dB"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", brut, "-af", f"{coupe},areverse,{coupe},apad=pad_dur=0.04,areverse{tempo},{FINITION}",
                    "-ar", "44100", chemin], check=True)
    os.remove(brut)
    return duree(chemin)


# phrase comprise par Whisper à moins de 85 % de ses mots = refaite (avant 75 % : des noms mal dits passaient)
SEUIL_COMPRIS = 0.85


def emotion(texte, premiere=False):
    """Intensité de la voix Chatterbox (« exaggeration », amélioration 5 du 25/11) : accroche et phrases qui s'exclament ou
    questionnent plus vivantes ; les explications restent posées (0,5 = la voix choisie par l'auteur)."""
    t = texte.strip()
    if premiere:
        return 0.72
    if t.endswith(("!", "?")):
        return 0.65
    return 0.55


# Mémoire prise par UN calcul de voix (Go), mesurée le 04/12 sur une machine comme celles de GitHub (4 cœurs, 16 Go),
# avec la marge pour le reste du robot. 04/12 : 4 créations sur 5 COUPÉES par GitHub pendant la voix (deux calculs Qwen3
# en même temps + le reste de la fabrication = mémoire pleine, « The runner has received a shutdown signal »).
MEMOIRE_VOIX = {"qwen": 8.0, "chatterbox": 5.0, "pocket": 1.5}      # Qwen3 : pointes de 6 à 7 Go par calcul (mesuré le 04/12)
MEMOIRE_RESTE = 4.0                                   # le robot lui-même, Whisper, le navigateur de la 3D…


def _memoire_dispo_go():
    """Mémoire encore libre de la machine (Go) ; None si on ne sait pas la lire."""
    try:
        with open("/proc/meminfo") as f:
            for ligne in f:
                if ligne.startswith("MemAvailable:"):
                    return int(ligne.split()[1]) / 1024 / 1024
    except OSError:
        pass
    return None


def processus_voix(nb_phrases, moteur="chatterbox", coeurs=None):
    """Nombre de calculs de voix EN MÊME TEMPS (amélioration 10 : tous les cœurs) : un par paire de cœurs, 2 au moins sur une
    machine de 4 cœurs ; jamais plus que de phrases, ET jamais plus que la mémoire libre n'en permet (04/12). Réglable par
    CHATTERBOX_PROCESSUS."""
    n = int(os.environ.get("CHATTERBOX_PROCESSUS") or max(1, (coeurs or os.cpu_count() or 2) // 2))
    libre = _memoire_dispo_go()
    if libre is not None and not os.environ.get("CHATTERBOX_PROCESSUS"):
        n = min(n, int((libre - MEMOIRE_RESTE) // MEMOIRE_VOIX.get(moteur, 5.0)))
    return max(1, min(n, nb_phrases))


def _python_qwen(journal=print):
    """Python de l'espace à part de Qwen3-TTS, installé la 1re fois qu'il sert (5 min environ, seulement si Chatterbox est
    en panne : pas de place prise dans les caches de GitHub le reste du temps)."""
    py = os.environ.get("QWEN_PYTHON") or os.path.expanduser("~/venv-qwen/bin/python")
    if os.path.exists(py):
        return py
    dossier = os.path.dirname(os.path.dirname(py))
    journal("  installation de la voix de secours Qwen3-TTS (une fois)…")
    subprocess.run([sys.executable, "-m", "venv", dossier], check=True)
    pip = [os.path.join(dossier, "bin", "pip"), "install", "-q"]
    subprocess.run(pip + ["torch==2.6.0", "torchaudio==2.6.0", "--index-url", "https://download.pytorch.org/whl/cpu"],
                   check=True, timeout=1500)
    subprocess.run(pip + ["qwen-tts==0.1.1", "soundfile"], check=True, timeout=1500)
    return py


def _python_pocket(journal=print):
    """Python de l'espace à part de Pocket TTS (installé la 1re fois qu'il sert, ~2 min ; en cache dans creer.yml)."""
    py = os.environ.get("POCKET_PYTHON") or os.path.expanduser("~/venv-pocket/bin/python")
    if os.path.exists(py):
        return py
    dossier = os.path.dirname(os.path.dirname(py))
    journal("  installation de la voix Pocket TTS (une fois)…")
    subprocess.run([sys.executable, "-m", "venv", dossier], check=True)
    pip = [os.path.join(dossier, "bin", "pip"), "install", "-q"]
    subprocess.run(pip + ["torch", "--index-url", "https://download.pytorch.org/whl/cpu"], check=True, timeout=1500)
    subprocess.run(pip + ["pocket-tts==4.0.1"], check=True, timeout=1500)
    return py


VOIX_MACHINES, VOIX_MIN = 3, 9          # machines au plus (celle-ci comprise) ; en dessous de 9 phrases, tout ici


def _voix_repartie(textes, bruts, emotions, nom_voix, journal):
    """(25/12, « accélérer la fabrication » : la voix prenait 10 min) Une partie des phrases est dite par d'autres machines GitHub
    (voix.yml, Release temporaire), même modèle et même voix de référence. Renvoie True si toutes les phrases sont là ; ce qui manque
    est dit ici. Jamais pour la voix de l'auteur (elle reste chiffrée sur cette machine)."""
    import json
    import secrets
    import shutil
    import tempfile
    import time
    if len(textes) < VOIX_MIN or not (os.environ.get("GITHUB_ACTIONS") and os.environ.get("GH_TOKEN")) or os.environ.get("VOIX_LOCALE"):
        return False
    from . import realisateur as R
    try:
        libres = R.places_libres()
    except Exception:
        libres = 0
    n = min(VOIX_MACHINES, (libres or 0) + 1)
    if n < 2:
        return False
    # les autres machines mettent ~1 min 30 à s'installer : celle-ci dit 3 phrases de plus ; longues phrases réparties équitablement
    charge, groupes = [-3.0 * sum(map(len, textes)) / len(textes)] + [0.0] * (n - 1), [[] for _ in range(n)]
    for i in sorted(range(len(textes)), key=lambda i: -len(textes[i])):
        k = min(range(n), key=lambda k: charge[k])
        groupes[k].append(i)
        charge[k] += len(textes[i])
    tag, d, t0 = f"voix-{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}", tempfile.mkdtemp(prefix="voix-"), time.time()
    complet = _reglage("qwen_clonage", "complet") == "complet"
    cree = False
    try:
        fichiers = []
        for k in range(1, n):
            f = os.path.join(d, f"travail-{k}.json")
            with open(f, "w", encoding="utf-8") as fh:
                json.dump({"voix": nom_voix, "complet": complet, "modele": QWEN_MODELES.get(_reglage("qwen_modele", "0.6B"), QWEN_MODELES["0.6B"]),
                           "phrases": [{"texte": textes[i], "chemin": f"phrase-{i}.wav", "emotion": emotions[i]} for i in groupes[k]]}, fh, ensure_ascii=False)
            fichiers.append(f)
        if R._gh("release", "create", tag, *fichiers, "--prerelease", "--title", "voix temporaire", "--notes", "phrases d'une vidéo en cours").returncode:
            return False
        cree = True
        partis = [k for k in range(1, n) if not R._gh("workflow", "run", "voix.yml", "-f", f"etiquette={tag}", "-f", f"morceau={k}").returncode]
        journal(f"  🗣️ voix répartie sur {len(partis) + 1} machines ({len(textes)} phrases)")
        os.environ["VOIX_LOCALE"] = "1"
        ici = groupes[0] + [i for k in range(1, n) if k not in partis for i in groupes[k]]
        _chatterbox([textes[i] for i in ici], [bruts[i] for i in ici], [emotions[i] for i in ici], "qwen", journal, nom_voix)
        mien, recus = time.time() - t0, set(ici)
        while partis and time.time() - t0 < mien + 240:
            for k in list(partis):
                if not R._gh("release", "download", tag, "--pattern", f"voix-{k}.zip", "--dir", d, "--clobber", timeout=300).returncode:
                    sous = os.path.join(d, str(k))
                    shutil.unpack_archive(os.path.join(d, f"voix-{k}.zip"), sous)
                    for i in groupes[k]:
                        if os.path.exists(os.path.join(sous, f"phrase-{i}.wav")):
                            shutil.copy(os.path.join(sous, f"phrase-{i}.wav"), bruts[i])
                            recus.add(i)
                    partis.remove(k)
            if partis:
                time.sleep(8)
        reste = [i for i in range(len(textes)) if i not in recus]
        if reste:
            journal(f"  🗣️ {len(reste)} phrase(s) non reçue(s) : dites ici")
            _chatterbox([textes[i] for i in reste], [bruts[i] for i in reste], [emotions[i] for i in reste], "qwen", journal, nom_voix)
        journal(f"  🗣️ voix répartie terminée en {time.time() - t0:.0f} s")
        return True
    except Exception as e:
        journal(f"  🗣️ voix répartie impossible ({str(e)[:100]}) : tout est dit ici")
        return False
    finally:
        os.environ.pop("VOIX_LOCALE", None)
        shutil.rmtree(d, ignore_errors=True)
        if cree:
            R._gh("release", "delete", tag, "--yes", "--cleanup-tag")


def _chatterbox(textes, bruts, emotions=None, moteur="chatterbox", journal=print, nom_voix=None):
    """Fabrique toutes les phrases avec Chatterbox (ou Qwen3-TTS, moteur="qwen", même voix de référence). Les phrases sont réparties entre plusieurs calculs qui tournent EN MÊME
    TEMPS (chacun charge le modèle une fois et prend sa part des cœurs du processeur)."""
    import json
    from .commun import RACINE
    emotions = emotions or [0.5] * len(textes)
    if moteur == "qwen" and nom_voix != "qwen-auteur" and _voix_repartie(textes, bruts, emotions, nom_voix, journal):
        return
    n = processus_voix(len(textes), moteur)
    coeurs = max(1, (os.cpu_count() or 2) // n)
    journal(f"  voix {moteur} : {n} calcul(s) en même temps, {coeurs} cœur(s) chacun"
            + (f", {_memoire_dispo_go():.1f} Go de mémoire libre" if _memoire_dispo_go() is not None else ""))
    ordre = sorted(range(len(textes)), key=lambda i: -len(textes[i]))   # longues phrases réparties équitablement
    groupes = [ordre[k::n] for k in range(n)]
    if moteur == "qwen":
        py, script = _python_qwen(journal), "qwen_voix.py"
    elif moteur == "pocket":
        py, script = _python_pocket(journal), "pocket_voix.py"
    else:
        py, script = os.environ.get("CHATTERBOX_PYTHON") or os.path.expanduser("~/venv-chatterbox/bin/python"), "chatterbox_voix.py"
    procs = []
    ref, ref_texte = reference(nom_voix if moteur == "qwen" else "chatterbox-bernard", journal) if moteur != "pocket" else ("", "")
    for k, g in enumerate(groupes):
        travail = bruts[0] + f".travail{k}.json"
        with open(travail, "w", encoding="utf-8") as f:
            json.dump({"reference": ref, "reference_texte": ref_texte if moteur == "qwen" and _reglage("qwen_clonage", "complet") == "complet" else "",
                       "phrases": [{"texte": textes[i], "chemin": bruts[i], "emotion": emotions[i]} for i in g]},
                      f, ensure_ascii=False)
        env = dict(os.environ, OMP_NUM_THREADS=str(coeurs), MKL_NUM_THREADS=str(coeurs), CHATTERBOX_COEURS=str(coeurs))
        if moteur == "pocket":
            env["POCKET_VOIX"] = nom_voix.split("-", 1)[1] if nom_voix and "-" in nom_voix else "javert"
        if moteur == "qwen":                          # modèle de Qwen3 dans son propre cache (creer.yml)
            env["HF_HOME"] = os.environ.get("QWEN_HF_HOME") or os.path.expanduser("~/.cache/hf-qwen")
            env.setdefault("QWEN_MODELE", QWEN_MODELES.get(_reglage("qwen_modele", "0.6B"), QWEN_MODELES["0.6B"]))
        procs.append(subprocess.Popen([py, os.path.join(RACINE, "robot", script), travail], env=env))
    erreurs = []
    for p in procs:
        try:
            if p.wait(timeout=3600) != 0:
                erreurs.append(p.returncode)
        except subprocess.TimeoutExpired:
            p.kill(); erreurs.append("trop long")
    if erreurs:
        raise RuntimeError(f"{moteur} : {len(erreurs)} calcul(s) en échec ({erreurs})")


def _reglage(cle, defaut):
    """Réglage de la voix (docs/donnees/reglages.json, partie « video »), sans jamais bloquer."""
    try:
        from .commun import reglages
        return (reglages().get("video") or {}).get(cle, defaut)
    except Exception:
        return defaut


def _son(mot):
    """Écriture « au son » d'un mot, pour comparer ce qui est DIT et non l'orthographe (r17 du 30/11 : « Warraq » entendu
    « Warak », « Gizeh » entendu « Guizé » : la phrase était jugée mal prononcée 6 fois de suite, la 3D redessinée pour rien)."""
    import unicodedata
    m = "".join(c for c in unicodedata.normalize("NFD", mot.lower()) if unicodedata.category(c) != "Mn")
    for a, b in (("qu", "k"), ("q", "k"), ("ck", "k"), ("ch", "ch"), ("ph", "f"), ("gu", "g"), ("c", "k"), ("w", "ou"),
                 ("y", "i"), ("eau", "o"), ("au", "o"), ("ai", "e"), ("ei", "e"), ("ou", "u"), ("h", "")):
        m = m.replace(a, b)
    m = re.sub(r"(.)\1+", r"\1", m)                         # lettres doublées
    return re.sub(r"(?<=.)[estdx]$", "", m) or m              # finales muettes


def ressemblance(texte, entendus):
    """Part des mots du texte retrouvés dans ce que Whisper a entendu (1 = tout est compris). Un mot entendu qui SONNE
    comme le mot écrit (nom étranger écrit autrement par Whisper) compte comme compris."""
    A = [norm(m) for m in texte.split() if norm(m)]; E = [norm(m) for m, _, _ in entendus if norm(m)]
    if not A:
        return 1.0
    sons = {a: _son(a) for a in A}
    proches = []
    for e in E:
        if e in sons:
            proches.append(e); continue
        se = _son(e)
        meilleur = max(A, key=lambda a: difflib.SequenceMatcher(None, sons[a], se).ratio())
        proches.append(meilleur if len(meilleur) >= 4 and difflib.SequenceMatcher(None, sons[meilleur], se).ratio() >= 0.75 else e)
    return difflib.SequenceMatcher(None, A, proches, autojunk=False).ratio()


def compris(p, mots=None):
    """Part de la phrase comprise par Whisper. (15/12, vidéo de Rome : « Dès 367 av. J.-C. » entendu « 367 avant J.-C. »
    ne ressemblait ni au texte écrit ni au texte dit → 3 phrases datées retirées pour une « mauvaise voix » qui était bonne,
    l'histoire trouée : Actium et Auguste disparus.) Ce qu'a écrit Whisper est aussi converti comme la voix (nombres, dates,
    « av. J.-C. ») avant de comparer."""
    mots = p.get("mots") if mots is None else mots
    mots = list(mots or [])
    texte_v = p["voix"]; texte_e = p.get("ecrit") or texte_v
    r = max(ressemblance(texte_v, mots), ressemblance(texte_e, mots))
    if r < 1 and mots:
        try:
            from . import nombres
            dits = nombres.dire_les_nombres(" ".join(str(m[0]) for m in mots)).split()
            r = max(r, ressemblance(texte_v, [(w, 0, 0) for w in dits]),
                    ressemblance(nombres.dire_les_nombres(texte_e), [(w, 0, 0) for w in dits]))
        except Exception:
            pass
    return r


def _cle_voix(texte, nom_voix, vitesse):
    import hashlib
    from .prononciation import pour_voix                   # un mot mieux prononcé = voix refaite (clé différente)
    return hashlib.sha1(f"{nom_voix}|{float(vitesse):.3f}|{pour_voix(texte).strip()}".encode()).hexdigest()[:20]


def depuis_memoire(p, nom_voix, vitesse, memoire):
    """Phrase déjà dite à l'identique ET réussie (même voix, même vitesse) : reprise telle quelle, jamais recalculée."""
    import json
    import shutil
    if not memoire:
        return False
    base = os.path.join(memoire, _cle_voix(p["voix"], nom_voix, vitesse))
    if not (os.path.exists(base + ".wav") and os.path.exists(base + ".json")):
        return False
    with open(base + ".json", encoding="utf-8") as f:
        d = json.load(f)
    shutil.copyfile(base + ".wav", p["son"])
    p["duree"], p["mots"], p["_voix_defaut"] = d["duree"], [tuple(m) for m in d["mots"]], ""
    return True


def oublier(p, nom_voix, vitesse, memoire):
    """Phrase jugée mauvaise par le contrôle final : sa voix en mémoire est effacée (sinon on la reprendrait à l'identique)."""
    if memoire:
        base = os.path.join(memoire, _cle_voix(p["voix"], nom_voix, vitesse))
        for ext in (".wav", ".json"):
            if os.path.exists(base + ext):
                os.remove(base + ext)


def en_memoire(p, nom_voix, vitesse, memoire):
    import json
    import shutil
    if not memoire or p.get("_voix_defaut") or not p.get("mots"):
        return
    os.makedirs(memoire, exist_ok=True)
    base = os.path.join(memoire, _cle_voix(p["voix"], nom_voix, vitesse))
    shutil.copyfile(p["son"], base + ".wav")
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump({"duree": p["duree"], "mots": p["mots"], "texte": p["voix"]}, f, ensure_ascii=False)


# ------------------------------------------------------------------ même vitesse d'une phrase à l'autre
ECART, ACCELERE, RALENTI = 0.07, 1.22, 0.82          # écart toléré ; réglage le plus fort, sans abîmer la voix


def syllabes(texte):
    """Syllabes dites (nombres en lettres), « e » muet de fin de mot non compté."""
    from . import nombres
    n = 0
    for m in re.findall(r"[a-zà-ÿœæ]+", nombres.dire_les_nombres(str(texte or "")).lower()):
        k = len(re.findall(r"[aeiouyàâäéèêëîïôöûüùœæ]+", m))
        if k > 1 and re.search(r"[^aeiouyéèêàâîôû](?:e|es)$", m):
            k -= 1
        n += k
    return n


def temps_parle(wav):
    """Secondes où la voix parle vraiment (les respirations au milieu de la phrase ne comptent pas)."""
    import wave
    import numpy as np
    with wave.open(wav) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float)[::w.getnchannels()]
        h = max(1, int(w.getframerate() * 0.02))
    a = a[:len(a) // h * h].reshape(-1, h)
    if not len(a):
        return 0.0
    e = np.sqrt((a ** 2).mean(axis=1)) + 1
    return float((e > e.max() * 10 ** (-32 / 20)).sum() * 0.02)


def facteurs_de_debit(debits, voulu=None):
    """(26/12 : dans une même vidéo, des phrases allaient de 0,8 à 1,3 fois la vitesse normale) par quel facteur accélérer chaque
    phrase pour qu'elle rejoigne la vitesse de la vidéo ; 1 = rien à faire. Un petit écart est gardé : la voix reste vivante."""
    bons = sorted(d for d in debits if d)
    if not voulu and len(bons) < 5:
        return [1.0] * len(debits), None
    voulu = voulu or bons[len(bons) // 2]
    out = []
    for d in debits:
        r = d / voulu if d else 1.0
        cible = min(1 + ECART, max(1 - ECART, r))
        out.append(round(min(ACCELERE, max(RALENTI, cible / r)), 3) if abs(cible - r) > 0.01 else 1.0)
    return out, voulu


def regler_debit(phrases, journal=print, memoire=None):
    """La même vitesse pour toute la vidéo. La vitesse de référence est rangée avec les voix (`memoire`) : une phrase refaite plus
    tard, seule, est réglée sur les autres. Les voix en mémoire ne sont pas touchées (jamais réglées deux fois)."""
    import json
    f = os.path.join(memoire, "debit.txt") if memoire else ""
    voulu = None
    if len(phrases) < 8 and f and os.path.exists(f):
        with open(f, encoding="utf-8") as fh:
            voulu = float(json.load(fh))
    debits = []
    for p in phrases:
        t, n = temps_parle(p["son"]), syllabes(p.get("ecrit") or p.get("voix"))
        debits.append(n / t if t > 0.6 and n >= 6 and not p.get("_voix_defaut") else 0)
    facteurs, voulu = facteurs_de_debit(debits, voulu)
    if f and voulu and len(phrases) >= 8:
        os.makedirs(memoire, exist_ok=True)
        with open(f, "w", encoding="utf-8") as fh:
            json.dump(round(voulu, 3), fh)
    n = 0
    for p, k in zip(phrases, facteurs):
        if k == 1.0:
            continue
        regle = p["son"] + ".debit.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", p["son"], "-af", f"atempo={k:.3f}", "-ar", "44100", "-c:a", "pcm_s16le", regle], check=True)
        os.replace(regle, p["son"])
        avant, p["duree"] = p["duree"], duree(p["son"])
        r = p["duree"] / avant if avant else 1.0
        p["mots"] = [(m[0], round(m[1] * r, 3), round(m[2] * r, 3)) for m in p.get("mots") or []]
        n += 1
    if n:
        journal(f"  🗣️ vitesse de la voix : {n} phrase(s) réglée(s) sur la vitesse des autres")
    return n


def preparer(phrases, nom_voix, vitesse, journal=print, suivi=None, memoire=None):
    """`memoire` : dossier des voix déjà réussies (même texte, même voix) : jamais refaites (demande de l'auteur du 24/11)."""
    # la voix lit le texte ÉCRIT (celui des sous-titres), converti par le robot (nombres accordés, sigles, unités) : la
    # version « à dire » de l'IA se trompait (« trente-et-une morts », vidéo de Gizeh du 27/11)
    for p in phrases:
        if p.get("ecrit") and not p.get("_voix_ia_gardee"):
            p["voix"] = p["ecrit"]
    try:                                                # noms étrangers (toutes langues) prononcés à la française d'emblée
        from . import prononciation as PR
        PR.preparer_etrangers([p["voix"] for p in phrases], journal)
    except Exception as e:
        journal(f"  noms étrangers : préparation impossible ({str(e)[:60]})")
    gardees = [p for p in phrases if depuis_memoire(p, nom_voix, vitesse, memoire)]
    if gardees:
        journal(f"  {len(gardees)} phrase(s) déjà dite(s) à l'identique : voix reprise sans la refaire")
    reste = [p for p in phrases if p not in gardees]
    if reste:
        nom_voix = _preparer(reste, nom_voix, vitesse, journal, suivi)
        for p in reste:
            en_memoire(p, nom_voix, vitesse, memoire)
    try:
        regler_debit(phrases, journal, memoire)
    except Exception as e:                               # une voix pas réglée vaut mieux que pas de voix
        journal(f"  🗣️ vitesse de la voix non réglée ({str(e)[:80]})")
    return nom_voix


PRISES = 3                    # (22/12, n° 10) toutes les prises se font AVANT le dessin (avant : 2 ici, puis d'autres après)


def _meilleure_prise(p, compris, essai):
    """(22/12) La MEILLEURE prise est gardée (avant : toujours la dernière, même moins bonne que la première)."""
    note = (not p["_voix_defaut"], compris)
    garde = p["son"] + ".meilleure.wav"
    if essai == 0 or note >= p.get("_prise", {}).get("note", (False, -1)):
        shutil.copyfile(p["son"], garde)
        p["_prise"] = dict(note=note, duree=p["duree"], mots=p["mots"], defaut=p["_voix_defaut"])
    else:
        shutil.copyfile(garde, p["son"])
        p["duree"], p["mots"], p["_voix_defaut"] = p["_prise"]["duree"], p["_prise"]["mots"], p["_prise"]["defaut"]


def _debit(p, i, n):
    """(18/12, P6 du prompt de ChatGPT) débit de chaque phrase selon son intention (robot/cinema.py) ; VOIX_DEBIT=0 le coupe."""
    if os.environ.get("VOIX_DEBIT") == "0":
        return 1.0
    try:
        from . import cinema
        return cinema.debit(p.get("ecrit") or p.get("voix") or "", premiere=p.get("_premiere", i == 0), derniere=i == n - 1 and n > 1)
    except Exception:
        return 1.0


def _preparer(phrases, nom_voix, vitesse, journal=print, suivi=None, _tentes=()):
    """Voix de toutes les phrases : p["son"] doit être donné ; remplit p["duree"] et p["mots"].
    Chatterbox (un peu au hasard d'un essai à l'autre) : une phrase mal comprise par Whisper (< 75 % des mots) est refaite
    une fois. Si Chatterbox est en panne, la voix Kokoro (femme) prend le relais pour toute la vidéo."""
    from . import prononciation as PR
    essayes = {}                                            # mot → écriture phonétique essayée (point 2 : apprentissage)
    if nom_voix in CHATTERBOX or nom_voix in QWEN or nom_voix in POCKET:
        moteur = "qwen" if nom_voix in QWEN else "pocket" if nom_voix in POCKET else "chatterbox"
        a_faire = list(range(len(phrases)))
        for essai in range(PRISES):
            bruts = [phrases[i]["son"] + f".cb{essai}.wav" for i in a_faire]
            try:
                _chatterbox([PR.pour_voix(phrases[i]["voix"]) for i in a_faire], bruts,
                            [emotion(phrases[i]["voix"], phrases[i].get("_premiere", False)) for i in a_faire],
                            moteur=moteur, journal=journal, nom_voix=nom_voix)
            except Exception as e:
                # (28/11) l'autre voix d'homme d'abord (Qwen3 par défaut ↔ Chatterbox, même voix imitée), puis Kokoro femme
                tentes = tuple(_tentes) + (nom_voix,)
                if nom_voix in FEMMES:                        # (04/12) une voix de femme garde une voix de femme
                    journal(f"  ⚠️ voix {nom_voix} en panne ({str(e)[:120]}) : voix Kokoro (femme) à la place")
                    return _preparer(phrases, "kokoro-ff_siwis", vitesse, journal, suivi, tentes)
                autre = "chatterbox-bernard" if moteur == "qwen" else "qwen-narrateur" if moteur == "pocket" else "qwen-bernard"
                if autre not in tentes and not (autre in QWEN and os.environ.get("VOIX_QWEN", "1") == "0"):
                    journal(f"  ⚠️ voix {moteur} en panne ({str(e)[:120]}) : voix d'homme de secours {autre}")
                    return _preparer(phrases, autre, vitesse, journal, suivi, tentes)
                journal(f"  ⚠️ voix {moteur} en panne ({str(e)[:120]}) : voix Kokoro à la place")
                return _preparer(phrases, "kokoro-ff_siwis", vitesse, journal, suivi, tentes)
            refaire = []
            for i, b in zip(a_faire, bruts):
                p = phrases[i]
                p["duree"] = dire(p["voix"], p["son"], nom_voix, vitesse * _debit(p, i, len(phrases)), brut=b)
                p["mots"] = mots_entendus(p["son"], p.get("ecrit") or p.get("voix"))
                # Whisper écrit « 31 » quand la voix dit « trente et un » : on compare aux deux versions du texte
                compris = compris_de(p)
                bafouille = p["duree"] > 0.7 * len(p["voix"].split()) + 1.5      # voix qui traîne ou répète
                p["_voix_defaut"] = ("mots mal prononcés" if compris < SEUIL_COMPRIS else "voix qui traîne" if bafouille else "")
                _meilleure_prise(p, compris, essai)
                if p["_voix_defaut"]:
                    refaire.append(i)
                if suivi:
                    suivi(len([q for q in phrases if "mots" in q]), len(phrases))
            if essai == 1:
                _garder_appris(phrases, essayes, journal)
            if not refaire:
                break
            if essai == 0:
                _essayer_mots(phrases, refaire, essayes, journal)
            journal(f"  {len(refaire)} phrase(s) mal prononcée(s) : refaite(s)" if essai < PRISES - 1 else
                    f"  {len(refaire)} phrase(s) encore imparfaite(s) : la meilleure des {PRISES} prises est gardée")
            a_faire = refaire
        for p in phrases:
            p.pop("_prise", None)
            try:
                os.remove(p["son"] + ".meilleure.wav")
            except OSError:
                pass
        return nom_voix
    a_faire = list(range(len(phrases)))                    # Kokoro (voix de femme) : même apprentissage
    for essai in range(2):
        refaire = []
        for k in a_faire:
            p = phrases[k]
            p["duree"] = dire(PR.pour_voix(p["voix"]), p["son"], nom_voix, vitesse * _debit(p, k, len(phrases)))
            p["mots"] = mots_entendus(p["son"], p.get("ecrit") or p.get("voix"))
            compris = compris_de(p)
            if compris < SEUIL_COMPRIS and PR.candidats(p.get("ecrit") or p["voix"], p["mots"]):
                refaire.append(k)
            if suivi:
                suivi(len([q for q in phrases if "mots" in q]), len(phrases))
        if essai == 1:
            _garder_appris(phrases, essayes, journal)
        if not refaire or essai == 1:
            break
        _essayer_mots(phrases, refaire, essayes, journal)
        if not essayes:
            break
        a_faire = refaire
    return nom_voix


def _essayer_mots(phrases, indices, essayes, journal):
    """Point 2 : mots que Whisper n'a pas retrouvés → écriture phonétique (IA + eSpeak-NG), essayée au prochain passage."""
    from . import prononciation as PR
    dico = PR.charger()
    for i in indices:
        p = phrases[i]
        for mot in PR.candidats(p.get("ecrit") or p["voix"], p.get("mots")):
            if mot in essayes or mot in dico:
                continue
            dire = PR.respeller(mot, p.get("ecrit") or p["voix"], journal)
            if dire:
                PR.apprendre(mot, dire); essayes[mot] = dire
                journal(f"  🗣️ « {mot} » mal compris : essai avec « {dire} »")


def _garder_appris(phrases, essayes, journal):
    """Les écritures essayées qui ont rendu la phrase compréhensible sont gardées pour les vidéos suivantes."""
    from . import prononciation as PR
    valides = {}
    for mot, dire in essayes.items():
        concernees = [p for p in phrases if mot in (p.get("ecrit") or p["voix"]) and p.get("mots") is not None]
        if concernees and all(compris(p) >= 0.75
                              for p in concernees):
            valides[mot] = dire
        else:
            PR.APPRIS.pop(mot, None)
    try:
        PR.enregistrer_appris(valides, journal)
    except Exception as e:
        journal(f"  prononciation non enregistrée ({str(e)[:60]})")


# ------------------------------------------------------------------ instants des mots
_MODELE = None


def _whisper():
    global _MODELE
    if _MODELE is None:
        from faster_whisper import WhisperModel
        _MODELE = WhisperModel("small", device="cpu", compute_type="int8", download_root=os.path.join(CACHE, "whisper"))
    return _MODELE


def norm(m):
    m = "".join(c for c in unicodedata.normalize("NFD", m.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", m)


GROQ_WHISPER = {"refus": 0}


_PETITS = set("en au aux le la les un une des il elle ils elles on son sa ses leur leurs ce cet cette ces de du dans sur "
               "pour par avec mais et ou puis alors quand après avant sous dès depuis tu ton ta tes et si".split())


def vocabulaire(texte, n=200):
    """(15/12, proposition C) Les mots difficiles d'une phrase, donnés à Whisper comme indice (« prompt ») : noms propres,
    dates et nombres tels qu'ils sont ÉCRITS (« Actium, Octave, 31 av. J.-C. »). Whisper les écrit alors correctement au lieu
    de « Actioum » ou « -31 » (vidéo de Rome : 3 phrases justes refaites 6 fois puis retirées). Jamais la phrase entière :
    Whisper pourrait recopier le texte attendu même si la voix se trompe."""
    t = str(texte or "")
    out = []
    for m in re.finditer(r"\b\d[\d\s.,]*(?:\s*(?:av\.|apr\.)\s*J\.-C\.|\s*(?:avant|après) Jésus-Christ)?|"
                         r"(?:^|(?<=[\s'’(«-]))[A-ZÀ-Ý][\w'’-]{1,}(?:\s+[A-ZÀ-Ý][\w'’-]+)*|\b[IVX]{2,}e siècle", t):
        mot = m.group(0).strip(" ,.")
        if mot.split()[0].lower() in _PETITS and len(mot.split()) == 1:
            continue
        if mot and mot not in out:
            out.append(mot)
    return ", ".join(out)[:n]


def _groq_mots(chemin, indice=""):
    """Whisper de Groq (gratuit, clé GROQ_API_KEY déjà utilisée par les IA) : quelques secondes au lieu de plusieurs minutes
    sur le processeur de GitHub. None si indisponible (quota, panne) : Whisper local prend le relais."""
    import json
    import time
    import uuid
    cle = os.environ.get("GROQ_API_KEY")
    if not cle or GROQ_WHISPER["refus"] >= 3:
        return None
    son = subprocess.check_output(["ffmpeg", "-v", "error", "-i", chemin, "-ac", "1", "-ar", "16000", "-f", "flac", "-"])
    borne = uuid.uuid4().hex
    champs = [("model", "whisper-large-v3-turbo"), ("language", "fr"), ("response_format", "verbose_json"),
              ("timestamp_granularities[]", "word"), ("temperature", "0")]
    if indice:
        champs.append(("prompt", indice))
    corps = b"".join(f"--{borne}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in champs)
    corps += (f"--{borne}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"voix.flac\"\r\n"
              "Content-Type: audio/flac\r\n\r\n").encode() + son + f"\r\n--{borne}--\r\n".encode()
    for essai in range(2):
        try:
            req = urllib.request.Request("https://api.groq.com/openai/v1/audio/transcriptions", data=corps, method="POST",
                                         headers={"Authorization": f"Bearer {cle}", "User-Agent": "buzz-insolite-robot",
                                                  "Content-Type": f"multipart/form-data; boundary={borne}"})
            d = json.loads(urllib.request.urlopen(req, timeout=60).read())
            return [(str(w["word"]).strip(), float(w["start"]), float(w["end"])) for w in d.get("words") or []]
        except urllib.error.HTTPError as e:
            if e.code == 429 and essai == 0:
                time.sleep(8); continue
            GROQ_WHISPER["refus"] += 1
            return None
        except Exception:
            GROQ_WHISPER["refus"] += 1
            return None
    return None


def mots_entendus(chemin, attendu=None):
    """[(mot, début, fin)] réellement prononcés dans le fichier : Whisper de Groq d'abord (rapide), sinon Whisper local.
    `attendu` : texte écrit de la phrase ; seuls ses noms propres et ses dates sont donnés comme indice (`vocabulaire`)."""
    indice = vocabulaire(attendu) if attendu else ""
    mots = _groq_mots(chemin, indice)
    if mots is not None and (mots or os.path.getsize(chemin) < 20000):
        return mots
    import numpy as np
    brut = subprocess.check_output(["ffmpeg", "-v", "error", "-i", chemin, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"])
    segs, _ = _whisper().transcribe(np.frombuffer(brut, np.float32), language="fr", word_timestamps=True, beam_size=5,
                                    initial_prompt=indice or None)
    return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]


def mots_affiches(texte):
    """Mots des sous-titres ; « : », « ? », « ! » restent collés au mot d'avant."""
    out = []
    for m in texte.replace(" m²", " m²").split():
        if out and not norm(m):
            out[-1] += " " + m
        elif out and re.fullmatch(r"\d{3}[.,]?", m) and re.fullmatch(r"\d{1,3}(?:\u00a0\d{3})*", out[-1]):
            out[-1] += "\u00a0" + m                      # (27/12) « 1 500 » coupé en deux lignes : un seul mot
        else:
            out.append(m)
    return out


def caler(affiches, entendus, d_phrase):
    """(début, fin) de chaque mot affiché, rapproché des mots entendus (« 378 » affiché = « trois cent… » entendu)."""
    A = [norm(m) for m in affiches]; E = [norm(m) for m, _, _ in entendus]
    t = [None] * len(affiches)
    for op, a0, a1, e0, e1 in difflib.SequenceMatcher(None, A, E, autojunk=False).get_opcodes():
        if op == "equal":
            for k in range(a1 - a0):
                t[a0 + k] = (entendus[e0 + k][1], entendus[e0 + k][2])
        elif op == "replace" or (op == "delete" and entendus):
            d0 = entendus[e0][1] if e0 < len(entendus) else entendus[-1][2]
            d1 = entendus[e1 - 1][2] if e1 > e0 else d0
            n = sum(len(affiches[k]) for k in range(a0, a1)) or 1; x = d0
            for k in range(a0, a1):
                y = x + (d1 - d0) * len(affiches[k]) / n; t[k] = (x, y); x = y
    for k in range(len(t)):                              # mots restés sans heure : entre leurs voisins
        if t[k] is None:
            av = t[k - 1][1] if k and t[k - 1] else 0.0
            ap = next((t[j][0] for j in range(k + 1, len(t)) if t[j]), d_phrase)
            t[k] = (av, max(av, ap))
    return t


compris_de = compris
