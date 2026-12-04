"""TA PROPRE VOIX (04/12, demande de l'auteur après la recherche sur Voicebox : « cloner ma propre voix »).

Le dépôt est PUBLIC : un enregistrement de ta voix en clair pourrait être copié et imité par n'importe qui. Il est donc rangé
CHIFFRÉ (sons/voix/auteur.enc) ; la clé est un secret GitHub (VOIX_CLE), lu seulement par les machines du robot.

Préparer ta voix, sur ton ordinateur ou dans une session Claude, avec ton enregistrement (10 à 20 secondes, une pièce calme,
voix naturelle, sans musique) — un fichier audio (.wav, .mp3, .m4a…) OU un profil exporté par l'application Voicebox
(fichier .zip : ses échantillons et leurs textes sont repris) :

    VOIX_CLE=… python -m robot.voix_auteur mon_enregistrement.m4a      (le texte dit est écrit par Whisper)

Le chiffrement : AES-GCM (bibliothèque « cryptography »), clé de 32 octets tirée de VOIX_CLE par PBKDF2 (300 000 tours).
"""
import base64
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile

SEL = b"buzz-insolite/voix-auteur/v1"


def _cle():
    secret = os.environ.get("VOIX_CLE", "")
    if len(secret) < 12:
        raise RuntimeError("clé VOIX_CLE absente ou trop courte")
    return hashlib.pbkdf2_hmac("sha256", secret.encode(), SEL, 300_000, 32)


def chiffrer(wav, texte, sortie):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    donnees = json.dumps({"texte": texte, "wav": base64.b64encode(open(wav, "rb").read()).decode()}).encode()
    nonce = os.urandom(12)
    open(sortie, "wb").write(b"VXA1" + nonce + AESGCM(_cle()).encrypt(nonce, donnees, None))


def dechiffrer(chemin):
    """(chemin d'un .wav temporaire, texte dit) — l'enregistrement n'existe en clair que le temps de la fabrication."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    brut = open(chemin, "rb").read()
    if brut[:4] != b"VXA1":
        raise RuntimeError("fichier de voix inconnu")
    d = json.loads(AESGCM(_cle()).decrypt(brut[4:16], brut[16:], None))
    f = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    f.write(base64.b64decode(d["wav"])); f.close()
    return f.name, d.get("texte", "")


def depuis_voicebox(zip_chemin, dossier):
    """Profil exporté par Voicebox : samples/… + samples.json {fichier: texte} → un seul enregistrement et son texte (les
    échantillons mis bout à bout, comme Voicebox le fait pour cloner à partir de plusieurs échantillons)."""
    z = zipfile.ZipFile(zip_chemin)
    textes = json.loads(z.read("samples.json"))
    fichiers, morceaux = [], []
    for nom, texte in textes.items():
        chemin = os.path.join(dossier, os.path.basename(nom))
        open(chemin, "wb").write(z.read(f"samples/{nom}"))
        fichiers.append(chemin); morceaux.append(texte.strip())
    liste = os.path.join(dossier, "liste.txt")
    open(liste, "w").write("".join(f"file '{f}'\n" for f in fichiers))
    sortie = os.path.join(dossier, "voicebox.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", liste, "-ar", "24000", "-ac", "1", sortie], check=True)
    return sortie, " ".join(morceaux)


def preparer(entree, sortie="sons/voix/auteur.enc"):
    with tempfile.TemporaryDirectory() as d:
        texte = ""
        if entree.lower().endswith(".zip"):
            entree, texte = depuis_voicebox(entree, d)
        wav = os.path.join(d, "auteur.wav")             # 24 kHz mono, 20 s au plus, silences du début et de la fin coupés
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", entree, "-af",
                        "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                        "highpass=f=70,loudnorm=I=-18", "-t", "20", "-ar", "24000", "-ac", "1", wav], check=True)
        if not texte:
            from faster_whisper import WhisperModel
            import numpy as np
            a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
                                             capture_output=True, check=True).stdout, dtype=np.float32)
            segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(a, language="fr")
            texte = " ".join(s.text.strip() for s in segs)
        chiffrer(wav, texte, sortie)
        print(f"ta voix est prête (chiffrée) : {sortie}\ntexte entendu : {texte}")


if __name__ == "__main__":
    preparer(sys.argv[1], *(sys.argv[2:3]))
