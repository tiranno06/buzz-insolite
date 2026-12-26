"""(26/12) Sur une machine de renfort (gemma.yml) : python robot/gemma_machine.py modele.gguf travail.json reponse.json

Répond à chaque demande avec Gemma 4 (llama.cpp, sans carte graphique). Un récit trop long ou trop lent est gardé tel qu'il est :
`gemma.objets` relit les faits complets d'une réponse coupée."""
import json
import os
import sys
import time

DUREE = 15 * 60             # toutes les demandes ensemble
MOTS = 1300                 # mots-machine par réponse


def main():
    from llama_cpp import Llama
    modele, travail, sortie = sys.argv[1:4]
    with open(travail, encoding="utf-8") as fh:
        demandes = json.load(fh)
    fin, reponses = time.time() + DUREE, []
    ia = Llama(modele, n_ctx=8192, n_threads=os.cpu_count() or 4, n_batch=512, verbose=False)
    for i, d in enumerate(demandes, 1):
        t, texte = time.time(), ""
        if t < fin:
            for c in ia.create_chat_completion([{"role": "system", "content": d["consigne"]}, {"role": "user", "content": d["texte"]}],
                                               temperature=0.1, max_tokens=MOTS, stream=True):
                texte += c["choices"][0]["delta"].get("content") or ""
                if time.time() > fin:
                    break
        print(f"demande {i} : {len(texte)} signes en {time.time() - t:.0f} s", flush=True)
        reponses.append(texte)
        with open(sortie, "w", encoding="utf-8") as fh:
            json.dump(reponses, fh, ensure_ascii=False)


if __name__ == "__main__":
    main()
