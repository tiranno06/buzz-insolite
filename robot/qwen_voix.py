"""Voix Qwen3-TTS (0.6B par défaut, 1.7B au choix) (Alibaba Qwen, licence Apache 2.0), dans son propre espace Python.

(28/11, choix de l'auteur dans la recherche d'outils : « tout Voix et phonétique ».) Essai du 28/11 sur 4 cœurs : 5,8 s de voix
en 30 s de calcul (un peu plus rapide que Chatterbox), phrase comprise mot pour mot par Whisper. Il imite la même voix de
référence (sons/voix/bernard.wav, domaine public). Il prend le relais quand Chatterbox est en panne, AVANT la voix de femme
Kokoro : la vidéo garde une voix d'homme.

Ses bibliothèques (transformers 4.57) gêneraient Chatterbox : espace à part ~/venv-qwen, installé par robot/voix.py la
première fois qu'on en a besoin (QWEN_PYTHON pour un autre chemin).

    python robot/qwen_voix.py travail.json        (même format que robot/chatterbox_voix.py)
"""
import json
import os
import sys
import wave


def _liberer():
    """Rend la mémoire après chaque phrase (04/12 : sans cela, +0,4 Go PAR PHRASE et par calcul, jusqu'à remplir la
    machine de GitHub, arrêtée en pleine voix)."""
    import ctypes
    import gc
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except OSError:
        pass


def main():
    import numpy as np
    import torch
    from qwen_tts import Qwen3TTSModel

    travail = json.load(open(sys.argv[1], encoding="utf-8"))
    torch.set_num_threads(int(os.environ.get("CHATTERBOX_COEURS") or max(1, torch.get_num_threads())))
    modele = Qwen3TTSModel.from_pretrained(os.environ.get("QWEN_MODELE", "Qwen/Qwen3-TTS-12Hz-0.6B-Base"),
                                           device_map="cpu", dtype=torch.float32)
    # (04/12, d'après Voicebox) CLONAGE COMPLET : la voix de référence ET le texte qu'elle dit (x_vector_only_mode=False),
    # préparés UNE fois pour toutes les phrases ; sans texte connu, seule l'empreinte de la voix (ancien réglage)
    texte_ref = (travail.get("reference_texte") or "").strip()
    invite = modele.create_voice_clone_prompt(ref_audio=travail["reference"], ref_text=texte_ref,
                                              x_vector_only_mode=False) if texte_ref else None
    for i, p in enumerate(travail["phrases"]):
        sons, sr = _dire(modele, p["texte"], invite, travail["reference"])
        x = np.asarray(sons[0], dtype=np.float32)
        del sons
        with wave.open(p["chemin"], "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(sr))
            w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
        _liberer()
        print(f"phrase {i + 1}/{len(travail['phrases'])}", flush=True)


def _dire(modele, texte, invite, reference):
    if invite is not None:
        return modele.generate_voice_clone(text=texte, language="French", voice_clone_prompt=invite)
    return modele.generate_voice_clone(text=texte, language="French", ref_audio=reference, x_vector_only_mode=True)


if __name__ == "__main__":
    main()
