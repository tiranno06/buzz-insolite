"""(25/12) Une machine de renfort dit SES phrases (voix.yml) : python -m robot.voix_morceau travail.json dossier_des_sons

Mêmes réglages que la machine principale (robot/voix.py) : voix de référence, texte de la référence, modèle ; rien d'autre n'est
installé que l'espace de Qwen3-TTS."""
import json
import os
import subprocess
import sys


def main():
    from .commun import RACINE
    from .voix import reference
    travail, sortie = json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]
    os.makedirs(sortie, exist_ok=True)
    ref, texte = reference(travail["voix"])
    f = sys.argv[1] + ".pret.json"
    with open(f, "w", encoding="utf-8") as fh:
        json.dump({"reference": ref, "reference_texte": texte if travail.get("complet") else "",
                   "phrases": [dict(p, chemin=os.path.join(sortie, os.path.basename(p["chemin"]))) for p in travail["phrases"]]}, fh, ensure_ascii=False)
    n = str(os.cpu_count() or 4)
    env = dict(os.environ, OMP_NUM_THREADS=n, MKL_NUM_THREADS=n, CHATTERBOX_COEURS=n, QWEN_MODELE=travail["modele"],
               HF_HOME=os.path.expanduser("~/.cache/hf-qwen"))
    subprocess.run([os.path.expanduser("~/venv-qwen/bin/python"), os.path.join(RACINE, "robot", "qwen_voix.py"), f], env=env, check=True)


if __name__ == "__main__":
    main()
