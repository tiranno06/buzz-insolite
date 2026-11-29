"""REJEU DE GIZEH (29/11, l'auteur : « plus on a fait de corrections, moins l'histoire est cohérente… que ça ne se reproduise
plus »). Les VRAIES données de la vidéo r10 (texte, durées de la voix, reconstitution produite) sont rejouées avec le code du
jour : la reconstitution doit raconter EXACTEMENT le texte (robot/coherence.py). Une correction future qui casse l'histoire
fait échouer ce test AVANT d'arriver sur une vraie vidéo. Sans réseau ni IA. Toute modification doit garder ce rejeu au vert.
"""
import copy
import json
import os
import re
import unittest
from unittest import mock

ICI = os.path.dirname(os.path.abspath(__file__))


def _script():
    with open(os.path.join(ICI, "donnees", "rejeu_gizeh", "script.json"), encoding="utf-8") as f:
        return json.load(f)


def _fabriquer(script):
    """Même chaîne que le robot pour une reconstitution : texte → validation → cohérence → règles physiques → storyboard."""
    from robot import carte, coherence, ia, montage, physique, realisateur
    rien = lambda *a, **k: None
    faux_ia = lambda *a, **k: ({"ecrit": "Les témoins décrivent une scène de cauchemar sur le périphérique.",
                                "voix": "Les témoins décrivent une scène de cauchemar sur le périphérique."}, "essai")
    with mock.patch.object(ia, "demander_json", side_effect=faux_ia), \
            mock.patch("robot.ecrire.verifier", side_effect=lambda s, *a, **k: s):
        coherence.corriger_texte(script, rien, articles=[{"texte": "article"}])
    for p in script["phrases"]:
        p.setdefault("duree", 3.5); p.setdefault("_pause", 0.18)
    with mock.patch.object(carte, "trouver_lieu", lambda nom, secours=None: {"lat": 30.06, "lon": 31.25, "nom": nom.split(",")[0], "genre": "ville"}):
        script["animation"] = realisateur.valider(script["animation"], script, [], rien)
    coherence.corriger(script, rien)
    physique.appliquer_storyboard(script["animation"], script, rien)
    debuts, total = montage.debuts_et_total(script["phrases"])
    return realisateur.pour_rendu(copy.deepcopy(script["animation"]), script, debuts, [], total, "")


class TestRejeuGizeh(unittest.TestCase):

    def test_l_ancien_storyboard_avait_bien_les_defauts(self):
        """Le détecteur voit les vrais défauts de la r10 (sinon ce test ne protégerait de rien)."""
        from robot import coherence, montage, realisateur
        s = _script()
        debuts, total = montage.debuts_et_total(s["phrases"])
        ecarts = " | ".join(coherence.examiner(realisateur.pour_rendu(copy.deepcopy(s["animation"]), s, debuts, [], total, ""), s))
        for attendu in ("bus qui percute", "bus brûle", "questions", "épingle", "31 morts"):
            self.assertIn(attendu, ecarts)

    def test_la_reconstitution_raconte_le_texte(self):
        from robot import coherence
        s = _script()
        sb = _fabriquer(s)
        self.assertEqual(coherence.examiner(sb, s), [])

    def test_details_de_l_histoire(self):
        s = _script()
        sb = _fabriquer(s)
        s3 = [sc for sc in sb["scenes"] if sc["type"] == "3d"]
        types = {o["id"]: o["type"] for sc in s3 for o in sc["objets"]}
        actions = [a for sc in s3 for a in sc["actions"]]
        self.assertTrue(all(types[a["objet"]] == "voiture" for a in actions if a["faire"] == "heurter"))   # c'est la voiture
        self.assertTrue(any(types[a["objet"]] == "bus" and a["faire"] == "bruler" for a in actions))        # le bus brûle
        self.assertGreaterEqual(sum(1 for t in types.values() if t == "ambulance"), 3)                   # « 40 ambulances »
        carte = next(sc for sc in sb["scenes"] if sc["type"] == "carte")
        self.assertTrue(carte["points"])                                                               # épingle sur Le Caire
        affiches = " ".join(e.get("texte", "") for sc in sb["scenes"] for e in sc.get("etiquettes") or [])
        for n in ("31", "21", "40"):
            self.assertIn(n, affiches)                                                                 # bilan affiché
        for sc in s3:                                                                                  # aucun plan > 8 s
            if sc.get("accroche"):
                continue
            debuts = [c["a"] for c in sc["camera"][::2]] + [sc["fin"] - sc["debut"]]
            self.assertLessEqual(max(b - a for a, b in zip(debuts, debuts[1:])), 9.5)
        suivis = {c["suivre"] for sc in s3 for c in sc["camera"]}
        self.assertTrue({"ambulance", "police"} & suivis)                                              # on montre les secours
        questions = [p["ecrit"] for p in s["phrases"] if "?" in p["ecrit"]]
        self.assertEqual(len(questions), 1)                                                            # une seule question
        q = next(sc for sc in sb["scenes"] if sc["type"] == "question")
        self.assertIn(q["texte"].rstrip(" ?!.").lower()[:20], questions[0].lower())                    # la même, à l'écran
        self.assertFalse(re.search(r"s'aligne à", " ".join(p["ecrit"] for p in s["phrases"])))         # « s'élève à »
        self.assertTrue(any(sc.get("fumee_dense") for sc in s3))                                        # fumée noire
