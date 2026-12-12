"""(12/12) Outils du rapport intégrés : contrôle des textes qui se chevauchent, juge vidéo (Gemini), juge A / B, voix Pocket,
vidéos SANS sources écrites, globe d'ouverture. Aucun appel réseau ni IA."""
import os
import unittest
from unittest import mock

from robot import chevauchements as CH
from robot import equipe, ia, principal, voix

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def boite(t, x1, y1, x2, y2, bloc="", o="dom"):
    return dict(t=t, x1=x1, y1=y1, x2=x2, y2=y2, bloc=bloc, o=o)


class TestChevauchements(unittest.TestCase):
    def test_deux_textes_l_un_sur_l_autre(self):
        d = CH.analyser([dict(t=3, boites=[boite("L'AVÈNEMENT DE GENGIS KHAN", 60, 300, 700, 360, "a"),
                                           boite("1/5 · Origines", 80, 310, 400, 350, "b")])])
        self.assertEqual([x["type"] for x in d], ["chevauchement"])

    def test_textes_separes_ou_meme_bloc(self):
        self.assertEqual(CH.analyser([dict(t=1, boites=[boite("UN", 60, 300, 300, 360, "a"), boite("DEUX", 60, 400, 300, 460, "b")])]), [])
        self.assertEqual(CH.analyser([dict(t=1, boites=[boite("UN", 60, 300, 300, 360, "titre"),
                                                        boite("DEUX", 80, 310, 300, 360, "titre")])]), [])

    def test_hors_ecran_et_boutons_tiktok(self):
        d = CH.analyser([dict(t=2, boites=[boite("MONGOLIE", 900, 800, 1200, 860, "x")])])
        self.assertEqual({x["type"] for x in d}, {"hors_ecran", "zone_tiktok"})

    def test_un_emoji_seul_n_est_pas_un_texte(self):
        self.assertEqual(CH.analyser([dict(t=1, boites=[boite("🐎", 60, 300, 140, 380, "a", "canvas"),
                                                        boite("EMPIRE", 60, 300, 400, 380, "b")])]), [])


class TestJugeVideo(unittest.TestCase):
    def test_sans_cle_gemini_aucune_ia(self):
        with mock.patch.object(ia, "a_cle", return_value=False):
            with self.assertRaises(ia.AucuneIA):
                ia.regarder_video("consigne", "texte", __file__)

    def test_juge_ab_garde_seulement_un_avis_coherent(self):
        def regard(reponses):
            it = iter(reponses)
            return lambda *a, **k: (dict(meilleure=next(it), raison="x"), "gemini:test")
        with mock.patch.object(ia, "video_legere", side_effect=lambda f, s, hauteur=240: s), \
                mock.patch.object(ia, "regarder_video", side_effect=regard(["B", "A"])):
            self.assertEqual(equipe.comparer_versions("a.mp4", "b.mp4", "/tmp", journal=lambda *_: None), "nouvelle")
        with mock.patch.object(ia, "video_legere", side_effect=lambda f, s, hauteur=240: s), \
                mock.patch.object(ia, "regarder_video", side_effect=regard(["A", "A"])):   # se contredit selon l'ordre
            self.assertIsNone(equipe.comparer_versions("a.mp4", "b.mp4", "/tmp", journal=lambda *_: None))

    def test_juge_indisponible_rien_de_bloque(self):
        with mock.patch.object(ia, "video_legere", side_effect=lambda f, s, hauteur=240: s), \
                mock.patch.object(ia, "regarder_video", side_effect=ia.AucuneIA("non")):
            self.assertIsNone(equipe.comparer_versions("a.mp4", "b.mp4", "/tmp", journal=lambda *_: None))


class TestVoixPocket(unittest.TestCase):
    def test_voix_libre_declaree(self):
        self.assertIn("pocket-javert", voix.POCKET)
        from robot import pocket_voix
        self.assertEqual(set(pocket_voix.VOIX_LIBRES), {"javert", "marius"})   # CC0 seulement (jamais jean / cosette)


class TestVideosSansSources(unittest.TestCase):
    def test_rien_n_est_ecrit_a_l_ecran(self):
        js = open(os.path.join(RACINE, "robot/rendu/moteur.js"), encoding="utf-8").read()
        self.assertIn("SANS_SOURCES = sb.sources_a_l_ecran !== true", js)
        self.assertIn("#source, #mention, .credit { display: none !important; }", js)

    def test_credits_dans_la_description(self):
        sb = dict(scenes=[dict(mention="Frontières : Cliopatria (Seshat, CC BY 4.0) · Fond : Natural Earth"),
                          dict(mention="Reconstitution · plan simplifié · positions approximatives"),
                          dict(credit="Portrait : Wikimedia Commons")])
        c = principal.credits_donnees(sb)
        self.assertEqual(c, ["Frontières : Cliopatria (Seshat, CC BY 4.0)", "Fond : Natural Earth", "Portrait : Wikimedia Commons"])
        from robot import publier
        t = publier.texte(dict(description="Une histoire.", question="Et toi ?", hashtags=["#histoire"], credits=c))
        self.assertIn("Cliopatria", t)


class TestGlobeEtRelief(unittest.TestCase):
    def test_globe_et_fond_presents(self):
        js = open(os.path.join(RACINE, "robot/rendu/moteur.js"), encoding="utf-8").read()
        self.assertIn("TYPES.globe", js)
        self.assertTrue(os.path.exists(os.path.join(RACINE, "robot/rendu/fonds/globe.jpg")))
        self.assertTrue(os.path.exists(os.path.join(RACINE, "robot/rendu/fonds/relief/0/0/0.jpg")))


if __name__ == "__main__":
    unittest.main()
