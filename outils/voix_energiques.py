"""(12/12) Extraits à ÉCOUTER par l'auteur avant de choisir une voix plus énergique (« la voix est trop molle »).

1. Qwen3-TTS 1.7B VoiceDesign (Apache 2.0) invente 3 voix d'homme décrites par des mots et leur fait dire une phrase de
   référence (la future sons/voix/<nom>.wav) ;
2. comme dans une vraie vidéo, Qwen3-TTS 0.6B Base IMITE chaque référence (clonage complet) pour dire 2 phrases des
   Mongols, puis la voix est accélérée comme en production (× 1,2, Rubber Band sinon atempo) ;
3. la voix actuelle (narrateur.wav) dit les mêmes phrases, pour comparer.
À lancer avec le Python de ~/venv-qwen : python outils/voix_energiques.py <dossier_de_sortie>
"""
import gc
import json
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
import torch

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHRASES = ["Un berger mongol, chassé de sa tribu, va bâtir le plus grand empire de l'Histoire.",
           "En 1206, les chefs des steppes le proclament Gengis Khan : le maître de tous les peuples."]
REFERENCE = ("Écoute bien cette histoire, parce qu'elle est complètement folle ! En quelques années seulement, "
             "un seul homme a changé la carte du monde entier. Et la suite va te surprendre.")
VOIX = {
    "energique_conteur": "A French man in his thirties, warm and deep voice, passionate storyteller, lively and fast pace, "
                         "strong emphasis on key words, enthusiastic but natural, like a captivating documentary narrator.",
    "energique_tiktok": "A young French man, bright and punchy voice, very energetic and dynamic, fast rhythm, smiling tone, "
                        "like a popular TikTok creator telling an amazing story to his friends.",
    "energique_epique": "A French man with a powerful, slightly low voice, intense and dramatic, confident and rhythmic, "
                        "builds tension and excitement, like an epic movie trailer narrator but natural.",
}


def accelerer(entree, sortie, tempo=1.2):
    for filtre in (f"rubberband=tempo={tempo}:formant=preserved", f"atempo={tempo}"):
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", entree, "-af", filtre, "-ar", "44100",
                            "-b:a", "160k", sortie], capture_output=True)
        if r.returncode == 0:
            return
    raise RuntimeError(r.stderr.decode()[-300:])


def main(sortie):
    os.makedirs(sortie, exist_ok=True)
    from qwen_tts import Qwen3TTSModel
    refs = {"0_voix_actuelle": (os.path.join(RACINE, "sons/voix/narrateur.wav"),
                                json.load(open(os.path.join(RACINE, "sons/voix/references.json"), encoding="utf-8"))["narrateur.wav"])}
    # 1. voix inventées (une seule fois : elles deviendraient la référence de toutes les vidéos)
    design = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
    for k, (nom, description) in enumerate(VOIX.items(), start=1):
        torch.manual_seed(7)
        wavs, sr = design.generate_voice_design(text=REFERENCE, instruct=description, language="French")
        chemin = os.path.join(sortie, f"reference_{nom}.wav")
        sf.write(chemin, wavs[0], sr)
        refs[f"{k}_{nom}"] = (chemin, REFERENCE)
        print(f"référence fabriquée : {nom}", flush=True)
    del design
    gc.collect()
    # 2. chaque voix dit les phrases des Mongols, comme dans une vraie vidéo
    base = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-Base", device_map="cpu", dtype=torch.float32)
    for nom, (ref, texte_ref) in refs.items():
        torch.manual_seed(7)
        invite = base.create_voice_clone_prompt(ref_audio=ref, ref_text=texte_ref, x_vector_only_mode=False)
        morceaux, sr = [], 24000
        for p in PHRASES:
            wavs, sr = base.generate_voice_clone(text=p, language="French", voice_clone_prompt=invite)
            morceaux += [wavs[0], np.zeros(int(0.12 * sr), dtype=np.float32)]
        brut = os.path.join(sortie, f"{nom}.brut.wav")
        sf.write(brut, np.concatenate(morceaux), sr)
        accelerer(brut, os.path.join(sortie, f"{nom}.mp3"))
        os.remove(brut)
        print(f"extrait fabriqué : {nom}.mp3", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "extraits_voix")
