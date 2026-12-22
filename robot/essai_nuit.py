"""Essai complet de chaque nuit (amélioration 16 du 25/11) : chaque maillon de la fabrication est essayé pour de vrai,
SANS publier ni ajouter de vidéo sur le site, pour qu'une panne soit trouvée avant les vraies vidéos.

Maillons essayés : tests du code (montage complet compris), voix d'homme (Qwen3 et Chatterbox, 1 phrase), calage des mots
(Whisper), sources des niches (Wikipédia, frontières de l'époque), orthographe (LanguageTool), IA qui écrit, IA qui voit. Résultat : sante.json → « essai_nuit » (onglet Santé) ; une panne est écrite dans le journal.
"""
import os
import subprocess
import sys
import tempfile
import time

from . import depot
from .commun import RACINE, ecrire, iso, lire, noter


def _essai(nom, fonction):
    t = time.time()
    try:
        detail = fonction() or "ok"
        return {"nom": nom, "ok": True, "detail": str(detail)[:120], "duree_s": round(time.time() - t, 1)}
    except Exception as e:
        return {"nom": nom, "ok": False, "detail": str(e)[:160], "duree_s": round(time.time() - t, 1)}


def main():
    from . import frontieres, ia, langue, sources, voix
    d = tempfile.mkdtemp()
    res = []

    def tests():
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_ACTIONS"}   # les tests n'envoient jamais rien sur GitHub
        try:
            r = subprocess.run([sys.executable, "outils/tests_rapides.py", "4"], cwd=RACINE, capture_output=True,
                               text=True, timeout=1200, env=env)
        finally:
            # (audit du 19/12) les tests écrivent dans docs/ (fausses miniatures et story-boards) : l'essai de la nuit les
            # envoyait ensuite sur le site avec son résultat (8 miniatures orphelines en 8 nuits) → docs/ remis comme avant
            subprocess.run(["git", "checkout", "--", "docs"], cwd=RACINE, capture_output=True)
            subprocess.run(["git", "clean", "-fdq", "docs"], cwd=RACINE, capture_output=True)
        fin = (r.stderr or "").strip().splitlines()[-3:]
        if r.returncode:
            raise RuntimeError(" ".join(fin))
        return " ".join(fin)
    res.append(_essai("Tests du code (montage compris)", tests))

    wav = os.path.join(d, "voix.wav")

    def voix_homme():
        voix._chatterbox(["Bonsoir, ceci est l'essai de la nuit."], [wav], [0.5], moteur="qwen", nom_voix="qwen-epique")
        return f"{voix.duree(wav):.1f} s de voix"

    def voix_secours():
        w2 = os.path.join(d, "voix2.wav")
        voix._chatterbox(["Bonsoir, ceci est l'essai de la nuit."], [w2], [0.5])
        return f"{voix.duree(w2):.1f} s de voix"
    res.append(_essai("Voix d'homme (Qwen3, par défaut)", voix_homme))
    res.append(_essai("Voix d'homme de secours (Chatterbox)", voix_secours))
    res.append(_essai("Calage des mots (Whisper)", lambda: f"{len(voix.mots_entendus(wav))} mots entendus"))

    def sources_niches():
        a = sources.article_wikipedia("Empire mongol", "fr", maxi=2000, journal=lambda *x: None)
        if not a:
            raise RuntimeError("Wikipédia ne répond pas")
        return f"Wikipédia lue ; {len(frontieres.noms(1279))} territoires sur la carte de 1279"
    res.append(_essai("Sources des niches (Wikipédia, frontières de l'époque)", sources_niches))
    image = os.path.join(d, "image.jpg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=640x360", "-frames:v", "1", image], check=False)
    res.append(_essai("Orthographe (LanguageTool)", lambda: f"{len(langue.verifier_texte('Les joueur sont rentrés.'))} faute(s) vue(s)"))
    res.append(_essai("IA qui écrit", lambda: ia.demander_json('Réponds en JSON : {"ok": true}', "Essai, réponds en json.",
                                                               max_tokens=200, journal=lambda *a: None)[1]))
    res.append(_essai("IA qui voit", lambda: ia.regarder_json('Réponds en JSON : {"images": [{"n": 1, "decris": "…"}]}',
                                                              "Décris l'image en 3 mots.", [image], journal=lambda *a: None)[1]))
    from . import equipe                                  # (12/12) le juge qui regarde les vidéos voit-il une vidéo piège ?
    fiable = {}

    def piege():
        fiable["v"] = equipe.juge_fiable(d, journal=lambda *a: None)
        if fiable["v"] is False:
            raise RuntimeError("le juge a laissé passer la vidéo piège : rédacteur en chef sur images fixes demain")
        return "défaut vu" if fiable["v"] else "juge indisponible"
    res.append(_essai("Juge des vidéos (vidéo piège)", piege))
    pannes = [r["nom"] for r in res if not r["ok"]]
    E = {"le": iso(), "resultats": res, "ok": not pannes, "juge_video_fiable": fiable.get("v")}
    for r in res:
        print(("✅ " if r["ok"] else "❌ ") + f"{r['nom']} : {r['detail']} ({r['duree_s']} s)", flush=True)

    def appliquer():
        S = lire("sante.json") or {}
        S["essai_nuit"] = E
        ecrire("sante.json", S)
        noter("🧪 Essai de la nuit : " + ("tout fonctionne" if not pannes else "en panne : " + ", ".join(pannes)),
              "info" if not pannes else "erreur")
    depot.enregistrer(appliquer, "Essai de la nuit")
    return 0 if not pannes else 1


if __name__ == "__main__":
    sys.exit(main())
