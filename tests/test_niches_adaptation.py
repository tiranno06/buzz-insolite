"""(12/12) Tout le robot adapté aux deux niches (« L'Histoire en cartes », « Et si… ? ») : voix des dates et des chiffres
romains, noms historiques, contexte donné à chaque IA, règles de l'actualité qui ne s'appliquent pas à l'histoire,
couverture, santé et essai de la nuit."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from robot import ia, nombres, niches, couverture, texte_propre, liste_controle  # noqa: E402


class TestVoixDesDates(unittest.TestCase):
    def dit(self, t):
        return nombres.dates_et_romains(t)

    def test_souverains_et_siecles(self):
        self.assertIn("Louis quatorze", self.dit("Louis XIV règne."))
        self.assertIn("treizième siècle", self.dit("Au XIIIe siècle."))
        self.assertIn("Napoléon premier", self.dit("Napoléon Ier"))
        self.assertIn("troisième Reich", self.dit("Le IIIe Reich"))

    def test_mots_ordinaires_intacts(self):
        for t in ("Le roi", "Ce jour-là", "De Gaulle", "Vitamine C", "La Chine"):
            self.assertEqual(self.dit(t), t)

    def test_ere_et_annees_negatives(self):
        self.assertIn("avant Jésus-Christ", self.dit("En 52 av. J.-C., César"))
        self.assertIn("221 avant Jésus-Christ", self.dit("En -221, Qin unifie la Chine."))
        self.assertNotIn("Jésus", self.dit("Il fait -5 °C."))

    def test_periodes(self):
        self.assertIn("de 1939 à 1945", self.dit("La guerre (1939-1945)"))
        self.assertIn("1219 à 1221", self.dit("de 1219-1221"))

    def test_ordinal(self):
        self.assertEqual(nombres.ordinal(1), "premier")
        self.assertEqual(nombres.ordinal(13), "treizième")
        self.assertEqual(nombres.ordinal(9), "neuvième")
        self.assertEqual(nombres.romain("XIV"), 14)

    def test_chaine_complete(self):
        t = nombres.dire_les_nombres("Louis XIV meurt en 1715.")
        self.assertIn("quatorze", t)
        self.assertNotIn("XIV", t)


class TestNomsHistoriques(unittest.TestCase):
    def test_section_histoire(self):
        d = json.loads(open(os.path.join(os.path.dirname(__file__), "..", "robot", "donnees", "phonetique_monde.json")).read())
        h = d["histoire"]
        self.assertEqual(h["Gengis Khan"], "Gengis Kane")
        self.assertEqual(h["Charlemagne"], "Charlemagne")


class TestContexteDesIA(unittest.TestCase):
    def test_contexte_par_niche(self):
        self.assertIn("Wikipédia", niches.contexte("histoire"))
        self.assertIn("hypoth", niches.contexte("et_si").lower())
        self.assertEqual(niches.contexte("buzz"), "")

    def test_message_systeme(self):
        self.assertTrue(hasattr(ia, "CONTEXTE"))


class TestReglesDeLActualite(unittest.TestCase):
    def test_vie_privee_sautee_pour_l_histoire(self):
        script = dict(format="histoire", phrases=[dict(ecrit="Accroche."), dict(ecrit="Louis XIV souffre de la maladie de la pierre."),
                                                  dict(ecrit="Et toi ?")])
        self.assertEqual(texte_propre.vie_privee(script, []), [])
        self.assertTrue(texte_propre.vie_privee(dict(script, format="buzz"), []))

    def test_jour_faux_avant_1583(self):
        self.assertIsNone(liste_controle.jour_faux("Le samedi 14 octobre 1066, Guillaume gagne à Hastings."))
        self.assertTrue(liste_controle.jour_faux("Le samedi 14 octobre 2026, Guillaume gagne."))


class TestCouverture(unittest.TestCase):
    def test_carte_la_plus_remplie(self):
        sb = dict(scenes=[dict(type="carte", debut=0, fin=5, formes=[1]), dict(type="carte", debut=5, fin=15, formes=[1, 2, 3]),
                          dict(type="question", debut=15, fin=18)])
        self.assertAlmostEqual(couverture.instant_fort(sb), 10.0)

    def test_planche_du_motion_design(self):
        sb = dict(scenes=[dict(type="explication", debut=0.5, fin=60, planches=[dict(debut=0, fin=4), dict(debut=4, fin=9)])])
        self.assertAlmostEqual(couverture.instant_fort(sb), 0.5 + 5.6)


class TestSanteEtEssai(unittest.TestCase):
    def test_sources_des_niches_quand_le_buzz_est_coupe(self):
        from robot import sante
        from unittest import mock
        with mock.patch("robot.buzz.actif", return_value=False), \
                mock.patch("robot.sante.verifier_sources_niches", return_value=["niches"]) as v:
            self.assertEqual(sante.verifier_sources(), ["niches"])
            v.assert_called_once()


if __name__ == "__main__":
    unittest.main()
