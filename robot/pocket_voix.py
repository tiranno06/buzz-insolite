"""Voix Kyutai Pocket TTS (poids CC BY 4.0, français depuis avril 2026), dans son propre espace Python (~/venv-pocket).

(12/12, recherche d'outils demandée par l'auteur) Très rapide sur processeur : 5,8 s de voix en 9 s, chargement compris
(essai du 12/12 sur 4 cœurs). L'imitation d'une voix (clonage) demande un compte Hugging Face (conditions à accepter) : on
prend donc une voix FOURNIE avec le modèle, de licence libre vérifiée :
- « javert » (voix d'homme du projet de dons de voix Unmute, CC0 ; comprise mot pour mot par Whisper à l'essai) ;
- « marius » (CC0) existe aussi, mais Whisper le comprenait mal en français : écarté.
Jamais « jean » (EARS) ni « cosette » (Expresso) : licences NON commerciales.

    python robot/pocket_voix.py travail.json        (même format que robot/chatterbox_voix.py)
"""
import json
import os
import sys

VOIX_LIBRES = {"javert": "CC0 (Unmute, dons de voix)", "marius": "CC0 (Unmute, dons de voix)"}


def main():
    import torch
    from pocket_tts import TTSModel
    from pocket_tts.data.audio import stream_audio_chunks

    travail = json.load(open(sys.argv[1], encoding="utf-8"))
    torch.set_num_threads(int(os.environ.get("CHATTERBOX_COEURS") or max(1, torch.get_num_threads())))
    voix = os.environ.get("POCKET_VOIX", "javert")
    if voix not in VOIX_LIBRES:
        raise SystemExit(f"voix {voix} : licence non vérifiée")
    modele = TTSModel.load_model(language=os.environ.get("POCKET_LANGUE", "french"))
    etat = modele.get_state_for_audio_prompt(voix)
    for p in travail["phrases"]:
        morceaux = modele.generate_audio_stream(model_state=etat, text_to_generate=p["texte"])
        stream_audio_chunks(p["chemin"], morceaux, modele.config.mimi.sample_rate)
        print(f"pocket : {os.path.basename(p['chemin'])}", flush=True)


if __name__ == "__main__":
    main()
