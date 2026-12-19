"""Audit complet du 19/12 : défauts trouvés et corrigés."""
import json
import unittest
from unittest import mock

from robot import credits


class TestDemandesEnsemble(unittest.TestCase):
    """3 « Refaire » envoyés ensemble se voyaient l'un l'autre et étaient TOUS mis en attente jusqu'au lendemain."""

    def _gh(self, ids):
        r = mock.Mock(stdout=json.dumps([{"databaseId": i} for i in ids]))
        return mock.patch("subprocess.run", side_effect=[r, mock.Mock(stdout="[]")])

    def test_seules_les_taches_d_avant_comptent(self):
        with self._gh([101, 102, 103]):
            self.assertEqual(credits.en_fabrication(avant=101), 0)
        with self._gh([101, 102, 103]):
            self.assertEqual(credits.en_fabrication(avant=103), 2)
        with self._gh([101, 102, 103]):
            self.assertEqual(credits.en_fabrication(), 3)

    def test_faute_de_place_pas_d_attente_au_lendemain(self):
        detail = {"gemini": {"ecrit": False, "raison": "limite du jour atteinte"}, "groq": {"ecrit": True, "raison": ""}}
        G = {"x": 1}
        with mock.patch("robot.depot.enregistrer", side_effect=lambda f, m: f()), \
                mock.patch("robot.credits.lire", return_value=G), mock.patch("robot.commun.ecrire"), \
                mock.patch("robot.commun.noter"):
            credits.mettre_en_attente({"refaire": "x"}, "déjà 2 vidéo(s) en fabrication", detail)
        self.assertNotIn("pas_avant", G["en_attente"][0])
        G2 = {"x": 1}
        with mock.patch("robot.depot.enregistrer", side_effect=lambda f, m: f()), \
                mock.patch("robot.credits.lire", return_value=G2), mock.patch("robot.commun.ecrire"), \
                mock.patch("robot.commun.noter"):
            credits.mettre_en_attente({"refaire": "y"}, "1 IA qui écrit disponible (il en faut 2)", detail)
        self.assertIn("pas_avant", G2["en_attente"][0])


if __name__ == "__main__":
    unittest.main()


class TestOrphelins(unittest.TestCase):
    def test_miniatures_et_storyboards_sans_video_retires(self):
        import os
        import tempfile
        from robot import sante
        d = tempfile.mkdtemp()
        mini, sb = os.path.join(d, "miniatures"), os.path.join(d, "donnees", "storyboards")
        os.makedirs(mini); os.makedirs(sb)
        for n in ("a.jpg", "essai.jpg", ".gitkeep"):
            open(os.path.join(mini, n), "w").close()
        for n in ("a.json", "essai.json"):
            open(os.path.join(sb, n), "w").close()
        with mock.patch("robot.commun.DOCS", d), mock.patch("robot.commun.MINIATURES", mini):
            r = sante.retirer_orphelins([{"id": "a"}])
        self.assertEqual(sorted(r), ["essai.jpg", "essai.json"])
        self.assertEqual(sorted(os.listdir(mini)), [".gitkeep", "a.jpg"])


class TestEssaiDeLaNuitPropre(unittest.TestCase):
    def test_docs_remis_apres_les_tests(self):
        src = open("robot/essai_nuit.py", encoding="utf-8").read()
        self.assertIn('"git", "checkout", "--", "docs"', src)
        self.assertIn('"git", "clean", "-fdq", "docs"', src)
